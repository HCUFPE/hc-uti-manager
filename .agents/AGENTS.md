# Regras do Projeto - HC UTI Manager

## Contexto Técnico e Arquitetura do Sistema

1. **Visão Geral e Domínio:**
   * Sistema de **Gestão e Reserva de Leitos de UTI (Reserva UTI)** do **Hospital das Clínicas da UFPE (HC-UFPE / EBSERH)** — SETISD.
   * Gerencia o fluxo de solicitações de vagas de UTI (Cirúrgico, Obstétrico, Hemodinâmica e Clínico), reserva de leitos, passagem de caso estruturada no pós-operatório, liberação de encaminhamento pela UTI, solicitações de alta, alertas e indicadores operacionais.

2. **Stack Tecnológica e Estrutura de Pastas:**
   * **Backend (`src/`):** Python 3.10+ com **FastAPI**, SQLAlchemy 2.0 (assíncrono), Alembic (`alembic/`), autenticação Active Directory via `ldap3` (puro Python, compatível com Windows e Linux) + JWT (`PyJWT`).
     * `src/main.py`: Ponto de entrada FastAPI, ciclo de vida (`lifespan`), pools de banco e tarefas em background (fechamento diário de taxa de ocupação).
     * `src/routers/`: Endpoints REST (`/api/leitos`, `/api/solicitacoes`, `/api/altas`, `/api/alertas`, `/api/indicadores`, `/api/historico`, `/api/auth`, `/api/admin`, `/api/health`).
     * `src/controllers/`: Regras de negócio (ex.: fila dinâmica de prioridades `P1..Pn`, troca/mesclagem de prontuários, remanejamento/swap de leitos).
     * `src/providers/`: Acesso a dados separado entre `banco_aghu/` (leitura PostgreSQL) e provedores locais (SQLite).
     * `src/models/`: Modelos SQLAlchemy (`SolicitacaoLeito`, `LeitoEstado`, `SolicitacaoAlta`, `HistoricoAcao`, `HistoricoOcupacao`, `UsuarioPerfil`, `RefreshToken`, `AuditLog`) e schemas Pydantic (`PassagemCasoSchema`).
   * **Frontend (`frontend/src/`):** **Vue 3** (Composition API + `<script setup lang="ts">`), TypeScript, Vite, Pinia (`stores/auth.ts`), Vue Router e Tailwind CSS. Build de produção é gerado em `src/static/dist/`.

3. **Arquitetura Híbrida de Banco de Dados:**
   * **SQLite Local (`SQLITE_DSN` -> `data/app.db`):** Banco de escrita/leitura da aplicação para estados de leitos, reservas, solicitações, passagem de caso, altas, perfis de usuários, alertas e histórico/auditoria.
   * **PostgreSQL AGHU (`POSTGRES_DSN` -> `10.34.0.92:5432/dbaghu`, usuário `ugen_uti`):** Banco corporativo **somente leitura** para consulta em tempo real do censo físico de leitos da UTI e cirurgias agendadas/pacientes (`agh.ain_leitos`, `agh.aip_pacientes`, `agh.mbc_cirurgias`, etc.).
   * **Variável `MOCK_BEDS`:** `true` no `.env` local (permite desenvolvimento offline sem acesso ao AGHU); obrigatoriamente `false` nas VMs de Homologação e Produção.

4. **Perfis de Acesso (RBAC):**
   * **UTI:** `UTI`, `UTI-Admin` (gerenciam leitos, reservam vagas, liberam encaminhamento, solicitam altas, cancelam reservas ou solicitações pendentes por falta de vaga/ocupação prévia).
   * **Solicitantes:** `BC` / `BC-Admin` (Bloco Cirúrgico -> tipo `Cirurgico`), `COB` / `COB-Admin` (Centro Obstétrico -> tipo `Obstetrico`), `HEM` / `HEM-Admin` (Hemodinâmica -> tipo `HEM`). Criam/editam/cancelam solicitações do próprio setor e preenchem a Passagem de Caso ao finalizar cirurgia.
   * **Global / Visualização:** `Administrador` (acesso total) e `Comum` (somente visualização).

5. **Ambiente de Desenvolvimento Local (Windows) e Ambientes Linux (VMs):**
   * **Execução Python no Windows:** Sempre utilizar o executável do ambiente virtual `.\.venv\Scripts\python.exe` (nunca `python` puro, devido ao alias da Microsoft Store no Windows).
   * **VMs (Podman + Systemd `hc-uti.service` em `/var/app/hc-uti-manager`):**
     * **Homologação:** `10.34.0.151` (`VM_HOST_HOMOLOGACAO` no `.env`).
     * **Produção:** `10.34.0.192` (`VM_HOST` no `.env` — domínio `https://reservauti.hc-ufpe.ebserh`).
     * **Containers em Produção/Homologação:** `hc-uti-backend` (FastAPI na porta 8000) e `hc-uti-nginx` (Proxy reverso HTTP/HTTPS nas portas 80/443 com certificados em `/var/app/hc-uti-manager/nginx/ssl/server.crt` e `server.key`).
     * **Scripts úteis em `scratch/`:** `deploy_production.py`, `deploy_ssl_prod.py`, `check_prod_health.py`.

---

## Sincronização de Documentação e Requisitos (Spec-Driven Development)

1. **Análise de Impacto de Novas Funcionalidades:**
   * Sempre que for solicitada a criação de uma nova funcionalidade, nova tela, nova API ou mudança em regras de negócio, o agente **DEVE** obrigatoriamente abrir e analisar os arquivos de especificação de concepção localizados na pasta [docs/projeto_inicial/](./docs/projeto_inicial/), o [README.md](./README.md) principal e os documentos de desenvolvimento de `/docs/` (como `SETUP.md`, `data-model.md` e `ARCHITECTURE.md`) antes de fazer qualquer alteração no código.

2. **Arquivos Críticos a Revisar e Atualizar:**
   * **Requisitos:** [02-requisitos.md](./docs/projeto_inicial/02-requisitos.md) — Adicionar ou atualizar requisitos funcionais (RF) ou não funcionais (RNF).
   * **Casos de Uso:** [03-casos-uso.md](./docs/projeto_inicial/03-casos-uso.md) — Adicionar novos fluxos de usuários ou diagramas Mermaid de fluxo de dados.
   * **Modelo de Dados:** [04-modelo-dados.md](./docs/projeto_inicial/04-modelo-dados.md) — Atualizar entidades, relacionamentos ou payloads JSON do banco.
   * **Interfaces & APIs:** [05-interfaces.md](./docs/projeto_inicial/05-interfaces.md) — Documentar novos endpoints REST, parâmetros e contratos de payload.
   * **Histórico de Versões:** [CHANGELOG.md](./CHANGELOG.md) — Registrar obrigatoriamente toda nova versão (Major, Minor ou Patch/Bugfix) por menor que seja.
   * **Metas e Progresso:** [SPEC.md](./docs/projeto_inicial/SPEC.md) — Manter o Task Breakdown e metas sincronizados.
   * **Manuais e Guias de Desenvolvimento:**
     * [docs/SETUP.md](./docs/SETUP.md) — Manter atualizadas as rotinas e comandos de deploy, backup e configuração do ambiente.
     * [docs/data-model.md](./docs/data-model.md) — Sincronizar qualquer novo campo de reatividade de UI do frontend ou payloads de API.
     * [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — Atualizar regras de segurança e novos fluxos de dados arquiteturais.

3. **Fluxo de Trabalho:**
   * O agente deve propor as atualizações nas especificações em conjunto com o plano de implementação do código, garantindo que o repositório mantenha a verdade da especificação sincronizada com a verdade do código executável.
