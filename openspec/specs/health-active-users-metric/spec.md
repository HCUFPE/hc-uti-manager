# health-active-users-metric Specification

## Purpose
TBD - created by archiving change v1-7-4-health-active-users. Update Purpose after archive.
## Requirements
### Requirement: Métrica de Usuários Ativos no Health Check
O endpoint `/api/health` MUST incluir no payload JSON de resposta a quantidade de usuários distintos ativos na janela deslizante dos últimos 15 minutos (`active_users`), contabilizando qualquer usuário autenticado que tenha realizado requisição válida recentemente, independentemente de ter marcado "Lembrar-me" no login.

#### Scenario: Consulta de status de saúde com métrica de usuários ativos
- **WHEN** usuários distintos realizam requisições autenticadas válidas (ou login bem-sucedido) dentro dos últimos 15 minutos e uma requisição `GET /api/health` é enviada
- **THEN** o backend SHALL retornar no campo `"active_users"` o número inteiro exato de usuários distintos com última atividade há no máximo 15 minutos

#### Scenario: Múltiplas requisições ou sessões do mesmo usuário
- **WHEN** o mesmo usuário realiza diversas requisições autenticadas consecutivas ou acessa por múltiplas abas/dispositivos na janela de 15 minutos
- **THEN** o sistema SHALL atualizar apenas o timestamp mais recente desse usuário e contabilizá-lo como 1 único usuário em `active_users`

#### Scenario: Expiração automática após 15 minutos de inatividade
- **WHEN** um usuário fica mais de 15 minutos sem realizar nenhuma requisição autenticada e uma requisição `GET /api/health` é executada
- **THEN** esse usuário SHALL deixar de ser contabilizado em `active_users` e seu registro expirado SHALL ser removido da memória

#### Scenario: Remoção imediata no logout explícito
- **WHEN** um usuário executa logout explícito em `/api/logout` e sua identidade está disponível na requisição
- **THEN** o usuário SHALL ser removido imediatamente do conjunto de usuários ativos, refletindo a redução na próxima consulta a `/api/health`

#### Scenario: Tratamento de exceção no cálculo de usuários ativos
- **WHEN** ocorre uma falha inesperada no cálculo de usuários ativos
- **THEN** o endpoint `/api/health` SHALL não quebrar e retornar `"active_users": 0`, mantendo o status de saúde da aplicação

