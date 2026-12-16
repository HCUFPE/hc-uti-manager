# Spec Delta

## MODIFIED Requirements

### Requirement: Endpoint de Monitoramento e Saúde (/api/health)
O sistema MUST disponibilizar um endpoint REST HTTP `GET /api/health` público que verifique a conectividade ativa dos bancos de dados configurados (`app_db` e `aghu_postgres`), forneça metadados de versão, identidade organizacional e timestamp UTC da aplicação, e reflita no campo `status` e no código HTTP a saúde real tanto do banco local quanto do AGHU quando em operação real (`MOCK_BEDS=false`).

#### Scenario: Consulta de saúde com todos os bancos saudáveis
- **WHEN** uma sonda de monitoramento ou o cliente frontend realiza uma requisição `GET /api/health` e ambos `app_db` e `aghu_postgres` respondem à checagem `SELECT 1`
- **THEN** o sistema SHALL responder com status code HTTP 200 OK e JSON contendo `status: "healthy"`, versão oficial, metadados institucionais e `databases` com ambos `"connected"`

#### Scenario: Consulta de saúde em modo mock offline (desenvolvimento)
- **WHEN** `MOCK_BEDS` está configurado como `true`, `app_db` responde à checagem `SELECT 1` e `aghu_postgres` está indisponível ou não configurado
- **THEN** o sistema SHALL responder com status code HTTP 200 OK e JSON contendo `status: "healthy"`, preservando em `databases.aghu_postgres` o estado real da conexão

#### Scenario: Falha no banco AGHU em ambiente real (MOCK_BEDS=false)
- **WHEN** `MOCK_BEDS` é `false`, `app_db` está conectado, mas `aghu_postgres` falha na checagem `SELECT 1` ou não está configurado
- **THEN** o sistema SHALL registrar o estado de erro ou não configurado em `databases.aghu_postgres`
- **THEN** o sistema SHALL responder com status code HTTP 503 SERVICE UNAVAILABLE e JSON contendo `status: "degraded"`

#### Scenario: Falha no banco de dados local essencial
- **WHEN** o banco de dados principal `app_db` estiver inacessível, não inicializado ou falhar ao executar a checagem
- **THEN** o sistema SHALL registrar o erro no dicionário de bancos
- **THEN** o sistema SHALL responder com status code HTTP 503 SERVICE UNAVAILABLE e JSON contendo `status: "unhealthy"`
