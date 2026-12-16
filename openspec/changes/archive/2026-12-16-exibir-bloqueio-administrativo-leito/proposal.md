# Proposal

## Why

No censo físico do AGHU (`unf_seq = 115`), leitos marcados como `BLOQUEIO ADMINISTRATIVO` (`tml_codigo = 24`) atualmente são exibidos no **Reserva UTI** apenas como `Disponível` (selo verde), pois a camada de apresentação ignora o campo `status_detalhado` já retornado pela API. Embora as regras operacionais de reserva e indicadores devam permanecer inalteradas neste momento, a equipe assistencial precisa identificar visualmente no painel que esses leitos estão em **Bloqueio Administrativo** no AGHU.

## What Changes

- **Exibição visual de "Bloqueio Administrativo" no Painel de Leitos (`v1.8.4`)**:
  - Repassar no frontend (`frontend/src/views/Home.vue`) o campo `status_detalhado` (já retornado pela API `/api/leitos` a partir do AGHU) para o componente `BedCard.vue`.
  - Exibir o selo visual **`Bloqueio Administrativo`** (em destaque cinza/âmbar discreto com ícone dedicado) no `BedCard.vue` quando o `status_detalhado` do AGHU for `BLOQUEIO ADMINISTRATIVO`:
    - Quando o leito estiver sem reserva ativa (`status === 'disponivel'`), o selo principal exibe **`Bloqueio Administrativo`** no lugar do selo verde `Disponível`.
    - Quando o leito possuir reserva ativa (cirúrgica ou preventiva), o selo principal mantém `Reservado` e exibe a etiqueta secundária **`Bloqueio Administrativo`** logo abaixo (mesmo padrão visual já utilizado para `Higienização`).
  - Exibir a indicação textual **`Bloqueio Administrativo`** também nos modais de seleção de leito (`Reservar Leito` em `Solicitacoes.vue` e `Mudar Leito` em `Home.vue`), sem bloquear ou restringir a seleção.
- **Versionamento (`v1.8.4`) e Documentação**:
  - Atualizar a versão para `1.8.4` em `src/version.py` e `frontend/src/config/version.ts`.
  - Sincronizar documentação (`docs/data-model.md`, `docs/projeto_inicial/02-requisitos.md`, `docs/projeto_inicial/SPEC.md` e `CHANGELOG.md`).
- **Fora de escopo (Non-goals — Nenhuma Regra Alterada)**:
  - Não alterar a query SQL `censo_leitos.sql` nem o `status` simplificado retornado pelo backend.
  - Não alterar regras de permissão de reserva (`listar_leitos_disponiveis_para_reserva`), botão `Reservar Clínico/COB/HEM`, filtros ou cálculos de taxa de ocupação/indicadores.
  - Não alterar nenhum banco de dados (SQLite local ou PostgreSQL AGHU).

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: a mudança adiciona apenas um requisito de exibição visual à capability existente internacao-leitos. -->

### Modified Capabilities
- `internacao-leitos`: Adiciona requisito puramente visual para exibição do indicador `Bloqueio Administrativo` nos cards de leito e modais de seleção quando o status detalhado do AGHU corresponder a `BLOQUEIO ADMINISTRATIVO`, preservando integralmente todas as regras operacionais atuais.

## Impact

- **Frontend (apenas exibição visual)**:
  - `frontend/src/views/Home.vue`: propagação de `statusDetalhado` para `BedCard` e exibição informativa no modal `Mudar Leito`.
  - `frontend/src/components/BedCard.vue`: renderização do selo visual `Bloqueio Administrativo`.
  - `frontend/src/views/Solicitacoes.vue`: exibição informativa no modal `Reservar Leito` / `Mudar Leito`.
  - `frontend/src/config/version.ts`: atualização do fallback para `1.8.4`.
- **Backend**:
  - Apenas `src/version.py` (`1.8.4`). Nenhuma alteração em SQL, controllers, routers ou bancos de dados.
- **Documentação**:
  - `docs/data-model.md`, `docs/projeto_inicial/02-requisitos.md`, `docs/projeto_inicial/SPEC.md` e `CHANGELOG.md`.
