# Design

## Context

Veja `proposal.md` para a motivação. A consulta SQL existente (`src/providers/sql/leito/censo_leitos.sql`, linha 66) já seleciona `st.status_desc as status_detalhado` diretamente de `agh.ain_tipos_mvto_leito.descricao`, e `LeitosController.listar_leitos()` já expõe esse campo em `GET /api/leitos` e `GET /api/leitos/disponiveis` sem necessidade de qualquer ajuste no backend.

Atualmente, `frontend/src/views/Home.vue` não mapeia `l.status_detalhado` para o objeto `Leito` passado ao `BedCard.vue`, fazendo com que leitos com `BLOQUEIO ADMINISTRATIVO` (`tml_codigo = 24`) sejam exibidos apenas como `Disponível`.

## Goals / Non-Goals

**Goals:**
- Exibir visualmente o selo **`Bloqueio Administrativo`** no `BedCard.vue` sempre que `status_detalhado` do AGHU for `BLOQUEIO ADMINISTRATIVO`.
- Exibir a indicação textual **`Bloqueio Administrativo`** nos modais de seleção de leito (`Reservar Leito` e `Mudar Leito`) em `Solicitacoes.vue` e `Home.vue`.
- Manter 100% intactas as regras de negócio, permissões de reserva, filtros de leitos disponíveis, ações nos cards e indicadores operacionais.

**Non-Goals:**
- Alterar `censo_leitos.sql`, `leitos_controller.py`, `solicitacao_leito_controller.py` ou `indicadores_provider.py`.
- Bloquear reservas ou remover leitos em `BLOQUEIO ADMINISTRATIVO` da listagem de disponíveis.
- Alterar o comportamento de outros códigos de movimento do AGHU (como `DESATIVADO`, `MANUTENCAO` ou `PRECAUÇÃO`), que ficam preservados para eventual decisão futura de regra de negócio.

## Decisions

### 1. Reuso do campo `status_detalhado` já existente na API
- **Decisão:** Propagar `statusDetalhado: l.status_detalhado || undefined` no mapeamento de `Home.vue` (`loadLeitos`) para o componente `BedCard.vue`, criando a computed `isBloqueioAdministrativo` (`(props.statusDetalhado || '').trim().toUpperCase().includes('BLOQUEIO ADMINISTRATIVO')`).
- **Justificativa:** Evita qualquer mudança em SQL, endpoints ou contratos de backend, zerando o risco de efeitos colaterais em indicadores, histórico ou validações de reserva.
- **Alternativas consideradas:**
  - Criar um novo valor de `status` no SQL (`BLOQUEIO_ADMINISTRATIVO`): descartada porque alteraria contadores (`overviewCards`), filtros, regras de disponibilidade em `listar_leitos_disponiveis_para_reserva` e visibilidade do botão `Reservar Clínico/COB/HEM`, violando o requisito explícito de não alterar regras agora.

### 2. Apresentação visual no `BedCard.vue` e nos modais
- **Decisão:**
  - No `BedCard.vue` (canto superior direito dos selos):
    - Quando `isBloqueioAdministrativo && !bloqueadoClinico && !proximoPaciente && status === 'disponivel'`, exibir o selo **`Bloqueio Administrativo`** (estilo `bg-slate-100 text-slate-700 border-slate-300` com ícone `LockClosedIcon` ou `NoSymbolIcon`) no lugar de `StatusBadge` verde `Disponível`.
    - Quando `isBloqueioAdministrativo && (bloqueadoClinico || proximoPaciente)`, manter o `StatusBadge` principal (`Reservado`) e exibir abaixo a etiqueta secundária **`Bloqueio Administrativo`** (seguindo exatamente o mesmo padrão visual já aplicado para a etiqueta secundária `Higienização`).
  - Nos modais de seleção de leito (`Solicitacoes.vue` e `Home.vue`), exibir `Bloqueio Administrativo` em destaque discreto (`text-slate-600 font-medium`) quando `leito.status_detalhado` corresponder a `BLOQUEIO ADMINISTRATIVO` e o leito não tiver reserva ativa.
- **Justificativa:** Garante leitura imediata pela equipe assistencial (inclusive no Modo TV) sem confundir leitos livres reais (`Disponível` verde) com leitos sob bloqueio administrativo, preservando todos os fluxos operacionais existentes.

### 3. RBAC e Auditoria
- Mudança estritamente de visualização no frontend (somente leitura); não introduz nem modifica nenhuma operação mutável, controle de acesso (`RBAC`) ou registro de auditoria (`historico_acoes` / `audit_logs`).

## Risks / Trade-offs

- **[Contador "Leitos Disponíveis" no Resumo dos Leitos continua somando esses leitos]** → Comportamento intencional por requisito ("não modificar regras agora"); caso futuramente decida-se separá-los dos disponíveis e bloquear reservas, bastará evoluir o mapeamento em `censo_leitos.sql` e `leitos_controller.py`.
- **[Largura do selo "Bloqueio Administrativo" no Modo TV]** → Utilizar `text-xs` / `whitespace-nowrap` ou quebra limpa dentro do bloco de selos para não deformar o grid de até 8 colunas no Modo TV.
