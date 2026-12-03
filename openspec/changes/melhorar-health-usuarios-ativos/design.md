# Design

## Context

Veja `proposal.md` para a motivação e o escopo da mudança. Atualmente:
- `src/routers/health.py` verifica `app_db` (SQLite) e `aghu_postgres` (PostgreSQL) com `SELECT 1`, mas altera `is_healthy` apenas quando `app_db` falha, retornando `status: "healthy"` e HTTP `200` mesmo se `aghu_postgres` estiver indisponível em produção.
- A contagem `active_users` em `src/routers/health.py` consulta a tabela `refresh_tokens` (`expires_at > datetime('now')`), que só recebe registros quando `remember_me=true` no login (`src/routers/auth.py`) e mantém validade de 7 dias.
- O backend roda em processo único (`uvicorn src.main:app --host 0.0.0.0 --port 8000` no `Dockerfile`), de modo que estado em memória dentro da instância singleton `auth_handler` (`src/auth/auth.py`) é compartilhado por todas as requisições da aplicação.

## Goals / Non-Goals

**Goals:**
- Refletir fielmente no campo `status` (`"healthy"`, `"degraded"`, `"unhealthy"`) e no código HTTP (`200` vs `503`) a disponibilidade real do `app_db` e do `aghu_postgres` (respeitando `MOCK_BEDS=true` em desenvolvimento offline).
- Medir `active_users` em tempo real por meio de uma janela deslizante em memória de 15 minutos (`{username: timestamp}`), alimentada em `AuthHandler.decode_token` e `/api/login`, com remoção imediata no `/api/logout` quando possível e limpeza automática de registros expirados.
- Manter compatibilidade com a store de versão do frontend (`frontend/src/config/version.ts`) e com painéis de monitoramento externos.

**Non-Goals:**
- Alterar timeouts de conexão do SQLAlchemy/asyncpg ou adicionar `asyncio.wait_for` na checagem de bancos.
- Restringir o acesso público ao `/api/health` ou ocultar mensagens de erro de conexão retornadas em `databases`.
- Persistir a janela de atividade em banco de dados ou Redis (não há múltiplos workers configurados).

## Decisions

### 1. Máquina de estados do `/api/health` considerando `MOCK_BEDS`
- **Decisão:** Avaliar `mock_beds = os.getenv("MOCK_BEDS", "false").strip().lower() == "true"`.
  - Se `app_db` não estiver `"connected"` → `overall_status = "unhealthy"`, `status_code = 503`.
  - Caso contrário, se `not mock_beds` e `aghu_postgres != "connected"` → `overall_status = "degraded"`, `status_code = 503`.
  - Caso contrário → `overall_status = "healthy"`, `status_code = 200`.
- **Justificativa:** Em produção e homologação (`MOCK_BEDS=false`), o censo de leitos e a consulta de cirurgias dependem diretamente do AGHU. Retornar `status: "degraded"` com HTTP `503` permite que tanto painéis que leem o JSON diferenciem "queda parcial (AGHU)" de "queda total (`app_db`)" quanto sondas HTTP simples disparem alerta imediato. Em desenvolvimento local (`MOCK_BEDS=true`), o sistema continua retornando `"healthy"` (`200`) mesmo offline.
- **Alternativas consideradas:**
  - Retornar `"degraded"` com HTTP `200`: rejeitada porque sondas HTTP padrão (Zabbix/Uptime Kuma sem parser JSON) continuariam sem alertar quando o AGHU caísse.
  - Retornar `"unhealthy"` para falha do AGHU: rejeitada porque perde a distinção operacional útil no painel de monitoramento entre "aplicação/SQLite fora do ar" e "integração AGHU indisponível".

### 2. Rastreamento de usuários ativos em memória no `AuthHandler`
- **Decisão:** Adicionar na instância singleton `auth_handler` (`src/auth/auth.py`) um dicionário em memória `_active_users: dict[str, float] = {}` usando `time.monotonic()` (imune a ajustes de relógio do sistema operacional), com uma constante configurável `ACTIVE_USER_WINDOW_SECONDS = 15 * 60` e três métodos:
  - `register_user_activity(username: str) -> None`: normaliza `username.strip().lower()` e grava `self._active_users[key] = time.monotonic()`.
  - `remove_user_activity(username: str) -> None`: remove `username.strip().lower()` do dicionário com `pop(..., None)`.
  - `get_active_users_count(window_seconds: int = ACTIVE_USER_WINDOW_SECONDS) -> int`: calcula `cutoff = time.monotonic() - window_seconds`, remove todas as chaves cujo timestamp seja `< cutoff` (expurgo lazy) e retorna `len(self._active_users)`.
- **Pontos de atualização:**
  1. `AuthHandler.decode_token` (`src/auth/auth.py`): após validar o JWT (ou retornar o usuário dev quando `AUTH_ENABLED=false`), chama `self.register_user_activity(username)` extraindo `payload.get("username") or payload.get("sub")`. Como praticamente todas as telas do frontend realizam polling periódico (`/api/alertas`, `/api/leitos`, `/api/solicitacoes`), o usuário permanece ativo exatamente enquanto estiver usando o sistema.
  2. `POST /api/login` (`src/routers/auth.py`): chama `auth_handler.register_user_activity(user["username"])` imediatamente após o login bem-sucedido.
  3. `POST /api/logout` (`src/routers/auth.py`): antes de invalidar o `refresh_token`, tenta identificar o `username` (via `Authorization: Bearer ...` decodificado sem levantar erro ou via `token_obj.user_id` do cookie `refresh_token`) e chama `auth_handler.remove_user_activity(username)`.
- **Justificativa:** Zero I/O de banco de dados por requisição (evitando escritas contínuas no SQLite a cada polling), simplicidade de manutenção, contagem precisa independentemente de `remember_me` e limpeza automática de memória sem necessidade de background task extra.
- **Alternativas consideradas:**
  - Atualizar coluna `ultimo_acesso` no SQLite a cada requisição: rejeitada por gerar contenção de escrita (lock) no SQLite devido ao polling de múltiplas estações.
  - Consultar tabela `audit_logs` nos últimos 15 min: rejeitada porque leituras/navegação (como acompanhar o painel de leitos) não geram eventos mutáveis de auditoria.

### 3. RBAC e Auditoria
- `GET /api/health` permanece público e estritamente somente leitura (não realiza mutações de dados de negócio, logo não gera registros em `audit_logs`/`historico_acoes`).
- A atualização de atividade em `decode_token` ocorre **somente após** a validação bem-sucedida do JWT, sem alterar nenhuma regra de RBAC (`check_role`) nem o fluxo de auditoria já existente no login/logout.

## Risks / Trade-offs

- **[Reinício do container zera o contador momentaneamente]** → Como o dicionário fica em memória, após um restart do `hc-uti-backend`, `active_users` inicia em `0` e se recompõe automaticamente em segundos conforme o polling periódico do frontend (`/api/alertas` / `/api/leitos`) das abas abertas atinge o backend.
- **[Escalonamento futuro para múltiplos workers Uvicorn]** → Hoje o `Dockerfile` executa um único worker Uvicorn (`uvicorn src.main:app`), onde o dicionário em memória é 100% consistente. Caso no futuro sejam habilitados múltiplos workers (`--workers N`), a contagem em memória ficaria particionada por processo, exigindo migração para Redis ou tabela dedicada.
- **[Fallback de versão no frontend durante queda do AGHU]** → Como `/api/health` passa a retornar HTTP `503` em estado `"degraded"`, o `fetchSystemConfig()` em `frontend/src/config/version.ts` cairá no `catch` silencioso e manterá os valores padrão compilados no bundle (`APP_VERSION`), sem qualquer impacto visual ou quebra da interface.
