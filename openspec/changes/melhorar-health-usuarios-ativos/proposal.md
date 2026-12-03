# Proposal

## Why

O painel de monitoramento de sistemas do HC-UFPE consome `GET /api/health` para acompanhar a disponibilidade e o uso em tempo real do **Reserva UTI**. Hoje, o endpoint apresenta duas distorções que comprometem a confiabilidade do monitoramento: (1) quando o banco PostgreSQL do AGHU falha ou tem a credencial expirada em produção, o campo `status` permanece `"healthy"` com HTTP 200, gerando falso positivo de saúde; e (2) a métrica `active_users` consulta a tabela `refresh_tokens` (validade de 7 dias e preenchida apenas quando `remember_me=true`), deixando de fora usuários logados sem "Lembrar-me" e superestimando usuários inativos que fecharam o navegador.

## What Changes

- **Status de saúde fidedigno com verificação do AGHU (`/api/health`)**:
  - Introduzir o estado `"degraded"` (com HTTP `503 Service Unavailable`) quando o banco local `app_db` estiver conectado, mas o banco `aghu_postgres` estiver indisponível ou não configurado em ambientes com `MOCK_BEDS=false` (Homologação/Produção).
  - Manter `"unhealthy"` (HTTP `503`) quando o banco principal `app_db` falhar ou não estiver inicializado.
  - Manter `"healthy"` (HTTP `200`) quando `app_db` estiver conectado e `aghu_postgres` estiver conectado (ou quando `MOCK_BEDS=true` em desenvolvimento local offline).
- **Cálculo de `active_users` por janela deslizante de atividade (15 minutos)**:
  - Substituir a consulta SQL na tabela `refresh_tokens` por um rastreador em memória `{username: timestamp}` no `AuthHandler` (`src/auth/auth.py`).
  - Atualizar automaticamente o timestamp do usuário a cada requisição autenticada validada em `decode_token` (e no login bem-sucedido), removendo-o imediatamente no logout quando identificável.
  - Em `/api/health`, expurgar entradas com inatividade superior a 15 minutos e retornar a contagem real de usuários distintos ativos na janela (`agora - timestamp <= 15 min`).
- **Fora de escopo (Non-goals)**:
  - Não alterar timeouts de conexão de banco nem restringir a visibilidade pública ou mensagens de erro do `/api/health`.

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: as mudanças evoluem duas capabilities já catalogadas em openspec/specs/. -->

### Modified Capabilities
- `health-check-versioning`: Passa a diferenciar os estados `"healthy"`, `"degraded"` e `"unhealthy"` considerando a conectividade do `aghu_postgres` quando `MOCK_BEDS=false`, retornando HTTP 503 em cenários degradados ou não saudáveis.
- `health-active-users-metric`: Altera a regra de cálculo de `active_users` de tokens na tabela `refresh_tokens` para contagem em memória de usuários distintos com requisição autenticada nos últimos 15 minutos.

## Impact

- **Backend**:
  - `src/auth/auth.py` (`AuthHandler`): dicionário em memória de atividade por usuário, atualização no `decode_token` e métodos auxiliares de registro, remoção e contagem com expurgo.
  - `src/routers/auth.py`: registro de atividade no `/api/login` e remoção opcional da atividade no `/api/logout`.
  - `src/routers/health.py`: avaliação de `MOCK_BEDS` e status do `aghu_postgres` para retornar `"healthy"` / `"degraded"` / `"unhealthy"` (HTTP 200/503) e leitura de `active_users` via `auth_handler`.
  - `src/version.py`: incremento de versão e data da última atualização.
- **Documentação do Projeto (conforme `.agents/AGENTS.md`)**:
  - `docs/projeto_inicial/02-requisitos.md` (atualização do `RF019`).
  - `docs/projeto_inicial/05-interfaces.md` (atualização da seção E — contrato JSON de `/api/health`, incluindo `active_users` e status `degraded`).
  - `docs/projeto_inicial/SPEC.md` (atualização do progresso/metas).
  - `CHANGELOG.md` (registro obrigatório da nova versão).
- **Sistemas Externos / Monitoramento**:
  - Painéis de monitoramento (ex.: painel interno SETISD, Uptime Kuma, Zabbix) passarão a detectar automaticamente quedas do AGHU tanto pelo status HTTP `503` quanto pelo campo `"status": "degraded"`, e verão a quantidade real de usuários ativos nos últimos 15 minutos em `active_users`.
