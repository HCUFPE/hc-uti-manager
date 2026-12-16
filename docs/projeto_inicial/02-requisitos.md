# Especificação de Requisitos — Reserva UTI (HC-UTI Manager)

Este documento detalha os requisitos funcionais (RF) e requisitos não funcionais (RNF) do sistema **Reserva UTI** (originalmente HC-UTI Manager), garantindo o mapeamento de sua entrega técnica.

---

## 1. Requisitos Funcionais (RF)

| ID | Título | Descrição | Nível de Importância |
| :--- | :--- | :--- | :--- |
| **RF001** | Autenticação Híbrida | Login integrado via LDAP/Active Directory corporativo (Ebserh) com fallback automático para Mock offline em desenvolvimento. | Essencial |
| **RF002** | Integração AGHU | Importação e sincronização em tempo real de pacientes e cirurgias agendadas a partir do banco de dados oficial (PostgreSQL), utilizando a data oficial do mapa cirúrgico (`cir.data`) e o horário previsto (`cir.dthr_prev_inicio`, com fallback para `cir.dthr_inicio_cirg`) para espelhar fielmente a tela "Lista de Cirurgias" do AGHU. | Essencial |
| **RF003** | Criação e Priorização de Solicitações | Permitir a criação de solicitações de vagas na UTI (importando dados de cirurgias do AGHU) e a definição ou reordenação manual das prioridades clínicas de atendimento (P1 a P10) na fila. | Essencial |
| **RF004** | Censo de Leitos (Bed Cards) | Painel visual dinâmico com cards para cada leito da UTI (mostrando ocupante atual, alta solicitada, próxima reserva e etiqueta visual de `Bloqueio Administrativo` quando sinalizado no AGHU). | Essencial |
| **RF005** | Reserva de Leitos | Vinculação de uma solicitação de vaga pendente a um leito físico disponível, atualizando o status para "Reservado". | Essencial |
| **RF006** | Troca de Pacientes (Swap) | Substituição de um paciente na fila por outro, transferindo a reserva física e cancelando a solicitação antiga para evitar duplicidades. | Essencial |
| **RF007** | Regulação de Destinos (NIR) | Gestão de pacientes de alta da UTI, permitindo ao NIR definir e registrar o leito de enfermaria de destino (liberando a vaga na UTI). | Essencial |
| **RF008** | Alertas em Tempo Real | Geração de alertas visuais/sonoros para o painel (altas pendentes, novas solicitações do dia, reservas e cancelamentos do solicitante). | Essencial |
| **RF009** | Histórico de Auditoria | Log cronológico inalterável de todas as ações de usuários (ação, operador, detalhes, prontuário e timestamp). | Essencial |
| **RF010** | KPIs e Indicadores | Dashboard com taxas de ocupação, total de admissões e segmentação de cancelamentos (separando os provocados pela UTI dos causados pelo Bloco). | Desejável |
| **RF011** | Reserva Preventiva (Clínico/COB/HEM) | Permitir o bloqueio preventivo de leitos de UTI (incluindo leitos em limpeza ou com alta solicitada) para demandas clínicas, preservando o bloqueio no swap de leitos, autolimpando via censo e isolando estatísticas do BI. | Essencial |
| **RF012** | Passagem de Caso | Exigir que o Bloco Cirúrgico insira obrigatoriamente observações clínicas ao finalizar cirurgias, exibindo um modal obrigatório de checkpoint na UTI antes de liberar o transporte do paciente, suportando auditoria retrospectiva e controle atômico de concorrência. | Essencial |
| **RF013** | Alertas de Admissão Concluída e Áudio Sintetizado (NIR) | Notificação visual em verde esmeralda e melodia sintetizada via Web Audio API direcionada ao NIR quando a admissão de um paciente é confirmada pelo censo do AGHU. | Essencial |
| **RF014** | Exibição de Especialidade nas Altas | Exibição destacada da especialidade médica clínica do paciente na listagem de solicitações de alta para facilitar o direcionamento pelo NIR. | Essencial |
| **RF015** | Gestão de Perfis de Usuários (RBAC) | Gerenciamento de permissões e atrelamento de papéis (UTI, NIR, BC, COB, HEM, Admin) via consulta e validação antecipada no Active Directory Ebserh. | Essencial |
| **RF016** | Modo TV de Exibição Contínua | Interface otimizada em tela cheia com ocultação de menus para exibição em monitores de parede nos plantões de regulação e UTI. | Desejável |
| **RF017** | Auditoria Retrospectiva de Passagem de Caso | Modal de visualização detalhada da passagem de caso clínica acessível a partir do histórico de auditoria (`Historico.vue`). | Essencial |
| **RF018** | Controle Global de Áudio (Mute/Unmute) | Alternância do som dos alertas do sistema no topo da interface com persistência do estado no painel global. | Desejável |
| **RF019** | Endpoint de Telemetria e Monitoramento (/api/health) | Exposição de endpoint REST de verificação ativa de saúde do servidor e dos bancos de dados (`app_db` e `aghu_postgres`) com estados `healthy` (HTTP 200), `degraded` (HTTP 503 quando AGHU falhar em `MOCK_BEDS=false`) e `unhealthy` (HTTP 503 quando `app_db` falhar), versão oficial, metadados institucionais e contagem real de `active_users` via janela deslizante de 15 minutos em memória. | Essencial |
| **RF020** | Autorização Híbrida Estrita (AD + Banco Local) | Bloqueio automático de login (HTTP 403) para usuários autenticados no AD mas não cadastrados previamente na gestão de perfis local, com expurgo do perfil Comum. | Essencial |
| **RF021** | Middleware de Cabeçalhos de Segurança HTTP (Security Headers) | Injeção automática de cabeçalhos HTTP de segurança (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Cache-Control: no-store`, `Pragma: no-cache`) em todas as respostas da API REST para impedir cache de dados sensíveis e ataques XSS/Clickjacking. | Essencial |
| **RF022** | Proteção Estrita de Autenticação na Consulta de Leitos | Bloqueio obrigatório de requisições anônimas/não autenticadas (HTTP 401 Unauthorized) para a listagem e censo de leitos (`GET /api/leitos` e `GET /api/leitos/disponiveis`). | Essencial |
| **RF023** | Tabela Unificada de Auditoria Imutável (AuditLog) | Registro estruturado imutável de todas as ações (`SEGURANCA`, `NEGOCIO_CLINICO`, `CONFIGURACAO`) armazenando IP de origem (`ip_origem`), operador, detalhes e estado anterior e novo em JSON na tabela `audit_logs`. | Essencial |
| **RF024** | Central de Configurações e Boot Seguro | Validação rigorosa de variáveis de ambiente e rejeição de boot com segredos fracos em ambiente de produção via `src/config.py`. | Essencial |
| **RF025** | Motivo Falta de Vaga pelos Solicitantes | Permitir que os setores solicitantes (Bloco Cirúrgico, COB e Hemodinâmica) e Administradores selecionem o motivo "Falta de vaga de UTI" ao cancelar suas solicitações de leito. | Essencial |
| **RF026** | Filtragem de Cirurgias por Unidade Funcional | Restringir a busca de cirurgias no AGHU exclusivamente a unidades funcionais cirúrgicas e intervencionistas válidas (BC: 28, COB: 20, HEM: 47/233), preservando a proximidade cronológica natural e eliminando procedimentos diagnósticos ambulatoriais como Endoscopia (155). | Essencial |

---

## 2. Requisitos Não Funcionais (RNF)

| ID | Categoria | Descrição |
| :--- | :--- | :--- |
| **RNF001** | Arquitetura | Arquitetura desacoplada em camadas utilizando Injeção de Dependências no FastAPI (Roteador -> Controller -> Provedor). |
| **RNF002** | Banco de Dados Híbrido | Operação simultânea com PostgreSQL (leitura remota do AGHU) e SQLite (gravação rápida de estado local e auditoria). |
| **RNF003** | Concorrência | Proteção de concorrência e condições de corrida no motor de alertas utilizando Lock assíncrono (`asyncio.Lock`). |
| **RNF004** | Segurança de Sessão | Autenticação baseada em Access Token (JWT em memória) e Refresh Token (armazenado em cookie seguro `HttpOnly`). |
| **RNF005** | Resiliência e Infra | Deploy via Podman Compose gerenciado como serviço systemd de inicialização automática na VM. |
| **RNF006** | Manutenibilidade | Rotinas automáticas de backup diário rotativo do banco SQLite e limpeza de logs do journald/Podman. |
| **RNF007** | Fonte Única da Verdade (SSOT) | Centralização de versão e identidade no backend (`src/version.py`) consumida dinamicamente pelo Swagger e pela store reativa do frontend. |
| **RNF008** | Segurança HTTP | Conformidade total com o padrão oficial do Framework SETISD para cabeçalhos de segurança HTTP e bloqueio de cache de dados hospitalares em terminais públicos. |
| **RNF009** | Default-Private Router Pattern | Proteção global no nível do APIRouter para todos os roteadores de negócio do backend (ex: `altas.py`), garantindo que nenhum endpoint fique acidentalmente desprotegido sem autenticação. |

---

## 3. Detalhamento SDD (CARE)

Abaixo está o detalhamento estruturado de requisitos operacionais críticos do sistema:

### [CARE-RF006] Troca de Pacientes (Mesclagem Inteligente)
*   **Context (Contexto):** O Bloco Cirúrgico edita uma solicitação e altera o prontuário para um novo paciente.
*   **Action (Ação):** O sistema verifica se o paciente de destino já possui solicitação activa. Se possuir, cancela a solicitação de origem e mescla o estado (se houver reserva ativa de leito, transfere os dados da reserva física para a solicitação preexistente).
*   **Result (Resultado):** O censo local de leitos e o histórico de auditoria refletem a substituição sem criar registros duplicados ou leitos fantasmas.
*   **Evaluation (Avaliação):** Validação de integridade nos logs gerados no histórico de ações.

### [CARE-RF011] Reserva Preventiva e Swap de Leitos Clínicos
*   **Context (Contexto):** A UTI precisa reservar um leito preventivamente para demandas clínicas de urgência de setores como Clínico/COB/HEM.
*   **Action (Ação):** O sistema permite o bloqueio do leito (mesmo em limpeza ou alta solicitada). Se esse leito for alvo de um swap (remanejamento de paciente com leito reservado), o bloqueio clínico preventivo é transferido automaticamente para o leito original que ficou vago. O censo físico do AGHU limpa automaticamente a reserva se detectar ocupação por outro prontuário.
*   **Result (Resultado):** O leito fica bloqueado para novas cirurgias do Bloco, mantendo-se persistente e dinâmico conforme remanejamentos.
*   **Evaluation (Avaliação):** Validação nos logs de auditoria e exclusão nos indicadores estatísticos de BI.

### [CARE-RF012] Passagem de Caso Clínica, Checkpoint e Concorrência Atômica
*   **Context (Contexto):** O Bloco finalizou a cirurgia de um paciente grave e precisa passar o caso clínico para o plantão da UTI, enquanto a UTI precisa dar o ciente e auditar as informações retrospectivamente.
*   **Action (Ação):** O sistema exige o preenchimento de dados clínicos e estruturados pelo Bloco. A liberação de encaminhamento pela UTI envia a versão avaliada da passagem de caso para comparação concorrente no backend. O SQLite executa UPDATEs atômicos sob cláusula de concorrência (`WHERE status = 0`), e a tela de histórico de ações disponibiliza um botão ("Ver Passagem") para visualização detalhada do caso.
*   **Result (Resultado):** Passagem de plantão digitalizada e segura que impede a liberação baseada em dados desatualizados, garantindo ciência real das informações e auditoria retrospectiva para a UTI.
*   **Evaluation (Avaliação):** Validação das restrições atômicas de concorrência, exibição do modal de visualização retrospectiva de passagem de caso no histórico, e tratamento de pacientes antigos sem passagem de caso salva.

### [CARE-RNF003] Proteção de Concorrência de Alertas
*   **Context (Contexto):** Múltiplos componentes do frontend disparam requisições paralelas para `/api/alertas/gerar` no milissegundo de carregamento da tela.
*   **Action (Ação):** Implementar um semáforo de concorrência com `asyncio.Lock()` no ciclo de execução do `AlertaController.gerar_alertas()`.
*   **Result (Resultado):** As requisições rodam de forma estritamente sequencial. A segunda requisição lê o banco após o commit da primeira e identifica que o alerta já existe, impedindo duplicidades.
*   **Evaluation (Avaliação):** Zeramento de alertas com mesmo timestamp de criação e IDs duplicados para o mesmo evento de histórico.

### [CARE-RF013] Alerta de Admissão Concluída e Áudio Sintetizado (NIR)
*   **Context (Contexto):** O censo do AGHU confirma que o paciente encaminhado pela UTI deu entrada física no leito.
*   **Action (Ação):** O `AlertaController` gera um alerta de tipo `admissao_concluida` direcionado especificamente ao NIR. O frontend detecta o alerta e aciona a Web Audio API tocando a melodia suave ascendente (Dó-Mi-Sol com notas prolongadas), formatando o card com borda e badge verde esmeralda.
*   **Result (Resultado):** O regulação é notificada de forma visual e sonora não estressante sobre o encerramento do processo de alocação de leito.
*   **Evaluation (Avaliação):** Verificação de renderização do card esmeralda na tela `Alertas.vue` e ausência de travamentos ou sobreposição no áudio global.

### [CARE-RF014] Exibição de Especialidade nas Solicitações de Alta
*   **Context (Contexto):** O NIR precisa visualizar a listagem de solicitações de alta da UTI para encaminhar os pacientes aos leitos de enfermaria adequados.
*   **Action (Ação):** O frontend (`Altas.vue`) renderiza a especialidade médica do paciente (extraída do cadastro do AGHU ou payload de alta) como uma badge visual destacada antes da data e hora da solicitação.
*   **Result (Resultado):** O regulador identifica imediatamente a especialidade clínica do paciente sem ter que abrir o prontuário completo, agilizando a regulação do leito de enfermaria.
*   **Evaluation (Avaliação):** Renderização correta da badge de especialidade na tela de Solicitações de Alta.

### [CARE-RF015] Gestão Centralizada de Perfis (RBAC)
*   **Context (Contexto):** Administradores gerais e de setor necessitam gerenciar permissões operacionais de usuários do AD.
*   **Action (Ação):** A tela `AdminConfig.vue` consulta atributos do usuário via AD LDAP (`/api/admin/ad-search/{username}`) e persiste o perfil na tabela `usuarios_perfis`. Administradores setoriais possuem escopo restrito ao seu próprio departamento.
*   **Result (Resultado):** Gestão segura de autorização e privilégios operacionais.
*   **Evaluation (Avaliação):** Validação de rotas protegidas em `admin.py` e renderização de perfis na UI.

### [CARE-RF016] Modo TV para Exibição Contínua em Monitores de Plantão
*   **Context (Contexto):** As equipes de plantão necessitam monitorar o censo e alertas em telas de parede sem intervenção manual.
*   **Action (Ação):** O acionamento do Modo TV (`uiStore.isTvMode`) expande a aplicação para tela cheia e ativa a rolagem dinâmica automática.
*   **Result (Resultado):** Visualização panorâmica e contínua dos leitos da UTI.
*   **Evaluation (Avaliação):** Verificação de expansão de tela e ocultação da barra lateral de navegação.

### [CARE-RF017] Auditoria Retrospectiva da Passagem de Caso
*   **Context (Contexto):** A equipe médica ou auditores necessitam consultar observações clínicas de transferências antigas.
*   **Action (Ação):** O frontend (`Historico.vue`) identifica logs de histórico com payload de passagem de caso e disponibiliza o botão "Ver Passagem" para renderização do modal estruturado.
*   **Result (Resultado):** Rastreabilidade clínica completa retrospectiva.
*   **Evaluation (Avaliação):** Exibição correta dos dados no modal a partir de logs históricos do SQLite.

### [CARE-RF018] Controle Global de Silenciamento de Áudio (Mute/Unmute)
*   **Context (Contexto):** O operador necessita silenciar temporariamente os alertas sonoros do sistema no plantão.
*   **Action (Ação):** Botão flutuante no cabeçalho permite alternar o estado de áudio (`uiStore.isMuted`).
*   **Result (Resultado):** Interrupção de todos os sinais sonoros emitidos pela Web Audio API.
*   **Evaluation (Avaliação):** Validação de silenciamento dos alertas sonoros.

### [CARE-RF019] Gestão de Sessão JWT e Expiração Silenciosa de Redirecionamento
*   **Context (Contexto):** O usuário acessa o sistema com ou sem a opção "Lembrar de mim", ou a sessão expira enquanto a página está aberta.
*   **Action (Ação):** No login, a opção "Lembrar de mim" emite token JWT com validade de 7 dias (168h), enquanto o acesso padrão possui validade de 24h. Em caso de expiração (erro 401), a transição para `/login` é silenciosa no frontend sem emissão de alertas indevidos de falha de conexão.
*   **Result (Resultado):** Experiência de login fluida sem falsos alertas de queda de rede e sessões duradouras para usuários autorizados.
*   **Evaluation (Avaliação):** Teste de redirecionamento de 401 e verificação da validade do token JWT emitido pelo backend.

### [CARE-RF020] Sinalização de Higienização Física em Leito Reservado
*   **Context (Contexto):** O leito possui reserva ativa (seja Reserva de Cirurgia `proximoPaciente` ou Reserva Preventiva da UTI `bloqueadoClinico`), mas no censo físico do AGHU seu status permanece em `Higienização` / `Limpeza`.
*   **Action (Ação):** O leito mantém seu badge principal de status (ex: `Reservado`) e exibe uma pílula visual amarela de status (`bg-amber-50 text-amber-700 border-amber-200/80 shadow-sm`) com o ícone de atualização/setas circulares (`ArrowPathIcon`) e o texto `Higienização` posicionada logo abaixo do badge principal.
*   **Result (Resultado):** Clareza visual padronizada para a equipe de plantão sobre o processo de limpeza/higienização física em andamento para qualquer tipo de leito reservado.
*   **Evaluation (Avaliação):** Validação da renderização da pílula de higienização amarela nos cards dos leitos com reserva ativa e status de limpeza no AGHU.

### [CARE-RF025] Cancelamento de Solicitação por Falta de Vaga de UTI pelos Solicitantes
*   **Context (Contexto):** O setor solicitante (Bloco Cirúrgico, COB ou Hemodinâmica) precisa suspender a cirurgia ou cancelar a solicitação ao constatar antecipadamente a indisponibilidade de leitos na UTI.
*   **Action (Ação):** O modal de cancelamento de solicitações no frontend (`Solicitacoes.vue`) disponibiliza a opção "Falta de vaga de UTI" para os solicitantes. O backend processa o cancelamento atribuindo o motivo e registrando o operador do solicitante no histórico de auditoria.
*   **Result (Resultado):** O solicitante consegue registrar fielmente a causa do cancelamento sem depender da UTI ou utilizar motivos genéricos incorretos, alimentando com precisão os relatórios de indicadores do BI.
*   **Evaluation (Avaliação):** Verificação da presença da opção no dropdown para perfis BC/COB/HEM e auditoria no histórico e indicadores.

### [CARE-RF026] Filtragem Estrita de Cirurgias por Unidade Funcional no AGHU
*   **Context (Contexto):** Pacientes realizam exames diagnósticos/ambulatoriais (ex.: Endoscopia, unidade funcional 155) no mesmo dia ou dias antes de procedimentos cirúrgicos reais (ex.: Bloco Cirúrgico, unidade 28). Ao inserir uma nova solicitação de leito, a consulta ao AGHU trazia o exame diagnóstico em vez da cirurgia programada.
*   **Action (Ação):** A consulta SQL em `agh.mbc_cirurgias` filtra obrigatoriamente `cir.unf_seq = ANY(:unf_seqs)` mapeando dinamicamente a unidade com base no tipo solicitado ou perfil (BC: `[28]`, COB: `[20]`, HEM: `[47, 233]`, default: `[28, 20, 47, 233]`), preservando a proximidade cronológica natural para cirurgias agendadas (`AGND`) e recém-realizadas (`RZDA`).
*   **Result (Resultado):** A solicitação importa com precisão cirúrgica a data, hora, especialidade e procedimento principal corretos para a reserva de leito de UTI, permitindo que cirurgias recém-concluídas que necessitem de leito de UTI sejam localizadas sem interferência de exames diagnósticos.
*   **Evaluation (Avaliação):** Teste de consulta com o prontuário `22433189` retornando a cirurgia agendada de Bloco Cirúrgico (06/11/2026) e ignorando a endoscopia realizada (27/10/2026).