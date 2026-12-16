# 📜 CHANGELOG — Histórico Oficial de Versões e Entregas

Este documento mantém o histórico público, auditável e imutável de todas as versões e atualizações do **HC-UTI Manager** (Hospital das Clínicas da UFPE / EBSERH / SETISD).

> 🚨 **REGRA DE GOVERNANÇA (OBRIGATÓRIA):**
> Toda e qualquer nova versão ou alteração no código do sistema — **por menor que seja (Minor, Patch, Bugfix, Refatoração de UI ou Ajuste de Segurança)** — DEVE obrigatoriamente registrar uma nova entrada neste arquivo `CHANGELOG.md` e atualizar o timestamp em `src/version.py` e `docs/projeto_inicial/SPEC.md`.

---

## [Unreleased]

### A Fazer / Em Planejamento
- Propostas de melhorias contínuas registradas via OpenSpec (`openspec/changes/`).

## [1.8.4] - 2026-12-16 08:00

### Melhorado (Changed) & Interface (Painel de Leitos)
- **Exibição Visual de "Bloqueio Administrativo" nos Leitos**:
  - Propagado o campo `status_detalhado` (já fornecido pela API `/api/leitos` a partir do censo AGHU) para o componente `BedCard.vue` em `Home.vue`.
  - Leitos com status detalhado `BLOQUEIO ADMINISTRATIVO` no AGHU agora exibem o selo visual **`Bloqueio Administrativo`** no card (substituindo o selo verde `Disponível` quando sem reserva, ou como etiqueta secundária abaixo de `Reservado` quando houver reserva ativa).
  - Adicionada indicação informativa **`Bloqueio Administrativo`** nos modais de seleção de leito (`Reservar Leito` em `Solicitacoes.vue` e `Mudar Leito` em `Home.vue`).
  - **Garantia de Não-Impacto:** Ajuste estritamente visual no frontend — nenhuma regra de reserva, SQL, indicador operacional ou banco de dados foi modificado.

---

## [1.8.3] - 2026-12-14 14:55

### Corrigido (Fixed) & Integração AGHU
- **Alinhamento da Data e Hora da Cirurgia ao Mapa Cirúrgico Oficial do AGHU (`obter_cirurgia_aghu.sql`)**:
  - Substituída a leitura de `cir.dthr_inicio_cirg` (horário real de início da cirurgia, sujeito a valores nulos ou datas desatualizadas após remarcações no AGHU, como identificado no prontuário `22374987`) pela data oficial do mapa cirúrgico (`cir.data`) e pelo horário previsto (`COALESCE(cir.dthr_prev_inicio, cir.dthr_inicio_cirg)`).
  - Atualizada a cláusula `ORDER BY` para priorizar a proximidade temporal com base em `DATE(cir.data)` em relação a `CURRENT_DATE` e desempate por `COALESCE(cir.dthr_prev_inicio, cir.data) ASC`, espelhando fielmente a tela "Lista de Cirurgias" do AGHU.
  - **Garantia de Não-Impacto:** Ajuste restrito à consulta `SELECT` de leitura do AGHU — nenhuma tabela, migração, registro histórico ou cálculo de indicadores operacionais foi alterado.
- **Testes Automatizados**:
  - Adicionado teste `tests/test_aghu_cirurgia_query.py` validando a integridade da consulta SQL.

---

## [1.8.2] - 2026-12-03 09:05

### Melhorado (Changed) & Monitoramento (`/api/health`)
- **Status de Saúde Fidedigno para o AGHU (`healthy` / `degraded` / `unhealthy`)**:
  - O endpoint `GET /api/health` agora avalia a conectividade do banco PostgreSQL do AGHU (`aghu_postgres`) em conjunto com a flag `MOCK_BEDS`:
    - Retorna `"status": "unhealthy"` (**HTTP 503**) quando o banco local (`app_db`) falha ou não está inicializado.
    - Retorna `"status": "degraded"` (**HTTP 503**) quando `app_db` está conectado, mas `aghu_postgres` falha ou não está configurado em operação real (`MOCK_BEDS=false`), evitando falsos positivos em painéis de monitoramento.
    - Mantém `"status": "healthy"` (**HTTP 200**) quando ambos estão conectados (ou quando `MOCK_BEDS=true` em desenvolvimento offline).
- **Cálculo de `active_users` por Janela Deslizante de 15 Minutos**:
  - Substituída a consulta antiga à tabela `refresh_tokens` (que só contabilizava sessões com `remember_me=true` por até 7 dias) por um rastreador em memória no `AuthHandler` (`src/auth/auth.py`) baseado em `time.monotonic()`.
  - Atualização automática a cada requisição autenticada validada em `decode_token` e no `POST /api/login`, remoção imediata no `POST /api/logout` quando o usuário é identificável, e limpeza automática de entradas inativas após 15 minutos.
- **Testes Automatizados**:
  - Adicionada suíte `tests/test_health_and_active_users.py` cobrindo os cenários de saúde e janela deslizante de usuários ativos.

---

## [1.8.1] - 2026-11-04 15:35

### Corrigido (Fixed) & Integração AGHU
- **Filtragem de Cirurgias por Unidade Funcional Cirúrgica (`unf_seq`)**:
  - Restrição da consulta de cirurgias no AGHU (`agh.mbc_cirurgias`) para unidades funcionais estritamente cirúrgicas e intervencionistas autorizadas (`unf_seq = ANY(:unf_seqs)`), eliminando a importação indevida de procedimentos diagnósticos e ambulatoriais (ex.: Endoscopia, `unf_seq = 155`).
  - Mapeamento dinâmico por setor solicitante e tipo de solicitação:
    - **Bloco Cirúrgico (BC / Cirúrgico)**: Unidade funcional `28` (`BLOCO CIRURGICO`).
    - **Centro Obstétrico (COB / Obstétrico)**: Unidade funcional `20` (`CENTRO OBSTETRICO`).
    - **Hemodinâmica (HEM / Hemodinâmica)**: Unidades funcionais `47` (`HEMODINAMICA - PDT`) e `233` (`HEMODINAMICA AMBULATORIO`).
    - **Administração / UTI / Padrão Amplo**: Unidades cirúrgicas válidas `[28, 20, 47, 233]`.
  - Preservação da proximidade cronológica natural de procedimentos cirúrgicos (`AGND` ou `RZDA`), garantindo que cirurgias recém-concluídas no Bloco que demandem transferência imediata para a UTI continuem sendo localizadas normalmente, com exclusão estrita baseada nas unidades funcionais autorizadas.
  - Atualização do endpoint `GET /api/solicitacoes/consultar-aghu/{prontuario}` para receber o parâmetro opcional `tipo` e sincronização do formulário no frontend (`Solicitacoes.vue`).

---

## [1.8.0] - 2026-10-27 10:05

### Adicionado (Added) & Fluxo Operacional
- **Permissão do Motivo "Falta de vaga de UTI" para Solicitantes**: Disponibilização do motivo "Falta de vaga de UTI" na seleção geral de cancelamento de solicitações de leito para os setores solicitantes (Bloco Cirúrgico - BC, Centro Obstétrico - COB e Hemodinâmica - HEM), permitindo que os próprios solicitantes justifiquem a suspensão cirúrgica por indisponibilidade prévia de vaga sem depender da equipe da UTI e garantindo indicadores estatísticos mais fiéis no BI.

### Alterado (Changed) & Identidade Visual
- **Reposicionamento de Marca para "Reserva UTI"**: Atualização formal do nome institucional da aplicação de **HC-UTI Manager** para **Reserva UTI**, refletindo a proposta central de agendamento e reserva de leitos intensivos entre o Bloco Cirúrgico e a UTI.
- **Frontend e Telas**:
  - Aba do navegador (`<title>`) atualizada para `Reserva UTI (HC-UFPE)`.
  - Título e subtítulo da tela de Login (`Login.vue`) atualizados para `Reserva UTI` e *Sistema de Gestão e Reserva de Leitos de UTI do Hospital das Clínicas da UFPE*.
  - Topo do menu lateral (`SidebarNav.vue`) atualizado para exibir `Reserva UTI`.
  - Store reativa de versão (`version.ts`) atualizada com fallback `APP_NAME = ref('Reserva UTI')`.
  - Mensagens de diálogo em `AdminConfig.vue` atualizadas.
- **Backend & APIs**:
  - `src/version.py`: `APP_NAME = "Reserva UTI"` e `SYSTEM_TITLE = "Gestão e Reserva de Leitos UTI"`.
  - Swagger UI (`/docs`) e endpoint de monitoramento (`/api/health`) passam a responder oficialmente com o nome `Reserva UTI`.
  - Mensagens de retorno de bloqueio de acesso não cadastrado em `src/routers/auth.py` padronizadas.
- **Documentação viva (SDD)**: Cadernos de especificação em `docs/projeto_inicial/` e `README.md` sincronizados.

---

## [1.7.4] - 2026-09-30 16:30

### Adicionado (Added) & Monitoramento
- **Métrica de Usuários Ativos no Health Check (`/api/health`)**: Adicionada consulta assíncrona resiliente ao banco SQLite local para contar o total de usuários distintos com sessões/tokens válidos (`SELECT COUNT(DISTINCT user_id) FROM refresh_tokens WHERE expires_at > datetime('now')`).
- **Exposição para Grafana / Zabbix**: O payload JSON de `/api/health` agora retorna a propriedade `"active_users"` permitindo dashboards de monitoramento de acessos concorrentes em tempo real.

---

## [1.7.3] - 2026-09-23 14:33

### Adicionado (Added) & Segurança (Framework SETISD)
- **Default-Private Router Pattern (`altas.py`)**: Aplicação da dependência global de autenticação JWT `dependencies=[Depends(auth_handler.decode_token)]` no `APIRouter` de solicitações de alta.
- **Tabela Unificada de Auditoria Imutável (`audit_logs`)**: Criação da entidade `AuditLog` (`src/models/audit_log.py`) e do helper `registrar_auditoria()` (`src/utils/audit_helper.py`) armazenando estados imutáveis (`SEGURANCA`, `NEGOCIO_CLINICO`, `CONFIGURACAO`) com captura do endereço IP de origem (`ip_origem`), além dos payloads JSON `estado_anterior` e `estado_novo`.
- **Auditoria Automática de Operações Clínicas (`HistoricoProvider`)**: Integração automática no `HistoricoProvider.registrar()` para que todas as ações da UTI, Bloco Cirúrgico e NIR (solicitação de alta, reservas, cancelamentos, swaps, bloqueio clínico e passagens de caso) gravem simultaneamente registros na tabela `audit_logs` sob a categoria `NEGOCIO_CLINICO`.
- **Auditoria de Gestão de Usuários (`admin.py`)**: Registro automático de eventos de `SEGURANCA` para atribuição (`ATRIBUIR_PERFIL_USUARIO`) e exclusão (`EXCLUIR_PERFIL_USUARIO`) de perfis em `AdminConfig.vue`.
- **Central de Configurações e Boot Seguro (`src/config.py`)**: Validação automatizada no boot do servidor via Pydantic Settings que impede a inicialização em ambiente de produção se `SECRET_KEY` for fraca ou faltarem variáveis no arquivo `.env`.
- **Documentação de Segredos**: Criação do guia `docs/SECRETS_E_CONFIGURACOES.md`.
- **Bump de Versão SSOT**: Versão atualizada para `1.7.3` em `src/version.py`, `frontend/package.json` e `frontend/src/config/version.ts`.

---

## [1.7.2] - 2026-09-22

### Adicionado (Added) & Ajustado (Adjusted)
- **Pílula Visual de Higienização em Leitos Reservados**: Quando um leito possui qualquer tipo de reserva ativa (Reserva de Cirurgia `proximoPaciente` ou Reserva Preventiva da UTI `bloqueadoClinico`), mas seu status físico no censo do AGHU permanece em `Limpeza` / `Higienização`, o badge principal de status é preservado e uma pílula amarela de status (`bg-amber-50 text-amber-700 border-amber-200/80 shadow-sm`) com o ícone de atualização/setas circulares (`ArrowPathIcon`) e o texto `Higienização` é exibida logo abaixo.
- **Simulação em Homologação**: Injeção condicional no leito `UTI-02` no ambiente de desenvolvimento e homologação para validação da UI pelo usuário.
- **Bump de Versão SSOT**: Versão atualizada para `1.7.2` em `src/version.py`, `frontend/package.json` e `frontend/src/config/version.ts`.

---

## [1.7.1] - 2026-09-17

### Corrigido (Fixed) & Ajustado (Adjusted)
- **Supressão de Toast Fantasma no Redirecionamento 401**: Ajustado o tratamento de exceção em `Home.vue` (`loadLeitos`) para ignorar erros HTTP `401 Unauthorized` ou quando o usuário não estiver autenticado. Isso impede que o alerta vermelho "Falha ao carregar leitos. Verifique a conexao." seja exibido indevidamente sobre a tela de login durante o redirecionamento automático de sessão expirada.
- **Duração do Token de Acesso ("Lembrar de Mim")**: Ajustado em `src/routers/auth.py` para que credenciais que marquem a opção "Lembrar de mim" no login emitam token JWT válido por **7 dias** (168 horas), mantendo **24 horas** no login padrão sem a opção marcada.
- **Bump de Versão SSOT**: Versão atualizada para `1.7.1` em `src/version.py` e `frontend/package.json`.

---

## [1.7.0] - 2026-09-15

### Adicionado (Added) & Segurança
- **Security Headers HTTP**: Adição de middleware global `@app.middleware("http")` em `src/main.py` injetando os cabeçalhos `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Cache-Control: no-store, no-cache` e `Pragma: no-cache` para total alinhamento com o Framework SETISD.
- **Proteção Estrita na Consulta de Leitos**: Exigência de autenticação JWT (`Depends(auth_handler.decode_token)`) nas rotas `GET /api/leitos` e `GET /api/leitos/disponiveis` para bloquear acessos anônimos (retornando `401 Unauthorized`).
- **SSOT de Versão**: Centralização da versão e identidade do sistema no backend (`src/version.py`) consumida dinamicamente pelo Swagger e pela store reativa no frontend (`frontend/src/config/version.ts`).
- **Endpoint de Telemetria (`GET /api/health`)**: Exposição de dados institucionais, versão e status de conexão dos bancos `app_db` (SQLite) e `aghu_postgres` (PostgreSQL).
- **Validação de Usuários no AD**: Remodelação da interface `AdminConfig.vue` com consulta e pré-validação no Active Directory corporativo Ebserh antes de salvar perfis no banco local.

### Removido (Removed)
- Expurgo do comentário legado de versão do topo de `src/main.py`.

---

## [1.6.1] - 2026-09-01

### Adicionado (Added)
- **Alertas Sonoros de Admissão Concluída (NIR)**: Som melódico sintetizado via Web Audio API (escala C-E-G) acionado dinamicamente para o grupo NIR ao confirmar a admissão no AGHU.
- **Especialidade nas Altas**: Exibição da especialidade clínica do paciente na aba de solicitações de alta médica (`Altas.vue`).

---

## [1.6.0] - 2026-08-26

### Adicionado (Added)
- **Passagem de Caso Clínica Obrigatória**: Modal de preenchimento obrigatório de informações anestésico-cirúrgicas no Bloco Cirúrgico e modal de Checkpoint visual na UTI antes de liberar o transporte do paciente.
- **Modo TV**: Interface otimizada em tela cheia com auto-scroll contínuo para exibição em monitores de parede nos plantões de regulação.
- **Controle Global de Som**: Alternância Mute/Unmute no topo da interface.

### Corrigido (Fixed)
- **Trava de Concorrência**: Implementação de `double-checked locking` no banco de dados para evitar registros duplicados em execuções concorrentes de autolimpeza de leitos.

---

## [1.5.0] - 2026-08-17

### Adicionado (Added)
- **Reserva Preventiva (Clínico/COB/HEM)**: Funcionalidade para reservar leitos preventivamente para demandas clínicas urgentes, com autolimpeza via censo do AGHU e transferência automática em caso de swap de leitos.
- **Substituição de Leitos Reservados**: Permite a troca (swap) entre leitos mesmo quando um dos leitos possui reserva física ativa.

---

## [1.4.12] - 2026-08-15

### Adicionado (Added)
- **Métrica de Tempo de Encaminhamento**: Exibição no dashboard do tempo médio entre a liberação do encaminhamento pelo Bloco Cirúrgico e a admissão na UTI.
- **Acesso Ampliado**: Liberação de navegação nas telas de Indicadores e Histórico para todos os perfis autenticados.

---

## [1.4.10] - 2026-08-12

### Melhores (Changed)
- **Auditoria de Alertas**: Registro do usuário específico que visualizou e deu ciência no popover de alertas.

---

## [1.4.9] - 2026-08-10

### Corrigido (Fixed)
- **Alertas do NIR**: Ajustes no fluxo de popover e notificações do Núcleo Interno de Regulação.

---

## [1.4.8] - 2026-08-08

### Melhores (Changed)
- **Tela de Login**: Inclusão de marcas d'água corporativas (HC-UFPE / Ebserh), suporte a acentuação e mensagens de erro amigáveis.

---

## [1.4.7] - 2026-08-05

### Corrigido (Fixed)
- **Histórico de Auditoria**: Ajuste no registro de detalhes de prontuários em alterações de reservas.

---

## [1.4.6] - 2026-08-02

### Adicionado (Added)
- **Reatribuição de Destino pelo NIR**: Permite ao regulador do NIR alterar o leito de enfermaria de destino de altas a qualquer momento antes da saída física.

---

## [1.4.5] - 2026-07-30

### Corrigido (Fixed)
- **Conclusão de Solicitações**: Correção no fluxo de encerramento automático quando o censo do AGHU detecta ocupação.

---

## [1.4.4] - 2026-07-27

### Adicionado (Added)
- **Alerta UTI -> Cirurgia**: Notificação temporária quando uma solicitação da fila é criada para um paciente que já ocupa leito na UTI.

---

## [1.4.3] - 2026-07-24

### Adicionado (Added)
- **Alerta Sonoro do NIR**: Bipe sonoro configurável para pendências de regulação de leitos.

---

## [1.4.2] - 2026-07-20

### Corrigido (Fixed)
- **Filtros do Histórico**: Correção no agrupamento de sub-tipos de ação ao filtrar por altas e destinos de leito.

---

## [1.4.1] - 2026-07-18

### Corrigido (Fixed)
- **Pesquisa no Histórico**: Ajuste na busca por palavra-chave e ordenação cronológica das ações.

---

## [1.4.0] - 2026-07-15

### Adicionado (Added)
- **Validação de Cirurgia Agendada**: Bloqueio de novas solicitações para pacientes sem cirurgia futura agendada no AGHU.
- **Motivos de Cancelamento**: Reajuste nos motivos automatizados de expiração e cancelamento de solicitações.

---

## [1.3.0] - 2026-07-10

### Adicionado (Added)
- **Métrica de Higienização**: Indicador de tempo médio de higienização de leitos a partir dos extratos do AGHU.
- **Prevenção de Duplicidades**: Bloqueio contra solicitações de alta duplicadas para o mesmo prontuário.
- **Novo Motivo de Cancelamento**: Inclusão formal da opção "Paciente já na UTI".

---

## [1.2.0] - 2026-06-28

### Adicionado (Added)
- **Seleção Inteligente de Cirurgias**: Ordenação no banco PostgreSQL para selecionar a cirurgia agendada mais próxima (`obter_cirurgia_aghu.sql`).
- **Edição de Prontuário**: Opção para cancelar ou manter a solicitação antiga pendente ao editar o prontuário.

---

## [1.1.0] - 2026-06-15

### Adicionado (Added)
- **Login Case-Insensitive**: Suporte para ignorar maiúsculas/minúsculas na autenticação LDAP do Active Directory.
- **Sinais Sonoros da UTI**: Bipes sonoros em loop para solicitações de prioridade urgente.

---

## [1.0.2] - 2026-06-05

### Adicionado (Added)
- **Gráficos e KPIs**: Visualização de distribuição por especialidade e razões de cancelamento no dashboard.

---

## [1.0.1] - 2026-06-02

### Melhores (Changed)
- **Fila Dinâmica P1 a P10**: Ajuste no algoritmo de pontuação e priorização manual da fila de leitos.

---

## [1.0.0] - 2026-06-01

### Release Inicial
- Sistema base **HC UTI Manager** entregue e implantado (FastAPI + Vue 3 + AGHU + Podman + Nginx + Systemd).
