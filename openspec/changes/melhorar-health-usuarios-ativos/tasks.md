# Tasks

## 1. Janela Deslizante de Atividade de Usuários (15 min)

- [x] 1.1 Implementar em `src/auth/auth.py` o dicionário em memória `_active_users: dict[str, float]` com `time.monotonic()`, constante `ACTIVE_USER_WINDOW_SECONDS = 15 * 60` e os métodos `register_user_activity(username)`, `remove_user_activity(username)` e `get_active_users_count(window_seconds)` com limpeza automática (lazy) de registros expirados; atualizar `decode_token` para registrar a atividade após validação bem-sucedida do JWT (e no modo `AUTH_ENABLED=false`) e verificar via teste unitário com `.\.venv\Scripts\python.exe` que usuários distintos são contados uma única vez e expiram após 15 minutos.
- [x] 1.2 Atualizar `src/routers/auth.py` para chamar `auth_handler.register_user_activity(user["username"])` no `POST /api/login` e `auth_handler.remove_user_activity(...)` no `POST /api/logout` (extraindo opcionalmente o `username` do header `Authorization` ou do `refresh_token` antes de invalidá-lo, sem quebrar logout anônimo); verificar via teste automatizado de login/logout que o usuário entra na contagem imediatamente após logar e é removido ao efetuar logout.

## 2. Status Fidedigno e Contagem Real no `/api/health`

- [x] 2.1 Atualizar `src/routers/health.py` para: (a) avaliar `MOCK_BEDS` e definir `status` como `"unhealthy"` (HTTP 503) quando `app_db` falhar/não estiver inicializado, `"degraded"` (HTTP 503) quando `app_db` estiver conectado e `aghu_postgres != "connected"` com `MOCK_BEDS=false`, e `"healthy"` (HTTP 200) quando `app_db` e `aghu_postgres` estiverem conectados (ou `MOCK_BEDS=true`); e (b) substituir a consulta SQL em `refresh_tokens` pela chamada `auth_handler.get_active_users_count()` mantendo fallback seguro para `0` em caso de erro.
- [x] 2.2 Criar e executar testes automatizados cobrindo os cenários do `/api/health` (`healthy` com ambos os bancos OK, `healthy` com `MOCK_BEDS=true` offline, `degraded`/503 com falha no AGHU e `MOCK_BEDS=false`, `unhealthy`/503 com falha no `app_db`, e cálculo de `active_users` na janela de 15 min) executando `.\.venv\Scripts\python.exe -m pytest` e confirmando 100% de aprovação.

## 3. Versionamento e Sincronização da Documentação

- [x] 3.1 Incrementar a versão e data de atualização em `src/version.py` (e fallback em `frontend/src/config/version.ts` se aplicável) e verificar que `GET /api/health` retorna a nova versão corretamente.
- [x] 3.2 Sincronizar a documentação do projeto conforme `.agents/AGENTS.md`: atualizar `docs/projeto_inicial/02-requisitos.md` (`RF019`), `docs/projeto_inicial/05-interfaces.md` (seção E com status `"healthy" | "degraded" | "unhealthy"` e `active_users`), `docs/projeto_inicial/SPEC.md` e registrar a nova versão no `CHANGELOG.md`, conferindo a consistência final entre código e especificação.
