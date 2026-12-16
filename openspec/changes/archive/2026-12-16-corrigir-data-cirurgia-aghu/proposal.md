# Proposal

## Why

Na consulta de cirurgias agendadas no banco PostgreSQL do AGHU (`src/providers/sql/solicitacao/obter_cirurgia_aghu.sql`), o Reserva UTI lia `cir.dthr_inicio_cirg` (horário real de início da cirurgia) para preencher **Data da Cirurgia**, **Hora de Início** e ordenar a cirurgia mais próxima. Em casos de remarcação no AGHU (como ocorrido em 14/12/2026 com o prontuário `22374987`, cuja coluna `dthr_inicio_cirg` ficou presa em `17/12/2026` enquanto a tela do AGHU exibia `14/12/2026 07:00`) ou quando `dthr_inicio_cirg` é nulo ou cruza a meia-noite, o sistema importava uma data divergente do mapa cirúrgico oficial.

## What Changes

- **Correção da consulta somente leitura ao AGHU (`src/providers/sql/solicitacao/obter_cirurgia_aghu.sql`)**:
  - Passar a extrair `"Data da Cirurgia"` de `cir.data` (data oficial do mapa cirúrgico no AGHU, nunca nula e 100% aderente à tela "Lista de Cirurgias").
  - Passar a extrair `"Hora de Início"` de `COALESCE(cir.dthr_prev_inicio, cir.dthr_inicio_cirg)` (horário previsto do mapa cirúrgico, com fallback seguro para `dthr_inicio_cirg` caso `dthr_prev_inicio` seja nulo).
  - Atualizar a cláusula `ORDER BY` para ordenar por `cir.data` e `COALESCE(cir.dthr_prev_inicio, cir.data)` em relação a `CURRENT_DATE`, eliminando distorções quando `dthr_inicio_cirg` estiver nulo ou desatualizado.
- **Versionamento (`v1.8.3`) e Documentação**:
  - Incrementar versão para `1.8.3` em `src/version.py` e fallback em `frontend/src/config/version.ts`.
  - Sincronizar documentação (`docs/projeto_inicial/02-requisitos.md`, `docs/projeto_inicial/05-interfaces.md`, `docs/projeto_inicial/SPEC.md` e `CHANGELOG.md`).
- **Garantias de Não-Impacto (Non-goals)**:
  - Nenhuma alteração de schema, migração ou escrita nos bancos de dados (SQLite local `data/app.db` ou PostgreSQL AGHU `dbaghu`).
  - Nenhum impacto em indicadores operacionais, solicitações históricas ou auditorias já registradas.

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability: a correção refina o comportamento da integração já coberta por solicitacao-leitos. -->

### Modified Capabilities
- `solicitacao-leitos`: Adiciona requisito normativo para que a data e o horário importados do AGHU reflitam os campos previstos do mapa cirúrgico (`cir.data` e `cir.dthr_prev_inicio` com fallback para `cir.dthr_inicio_cirg`), alinhando o sistema à tela oficial do AGHU.

## Impact

- **Backend (somente consulta SQL de leitura)**:
  - `src/providers/sql/solicitacao/obter_cirurgia_aghu.sql`
  - `src/version.py` (`1.8.3`)
- **Frontend (apenas fallback de versão)**:
  - `frontend/src/config/version.ts` (`1.8.3`)
- **Testes**:
  - `tests/test_aghu_cirurgia_query.py` (validação do SQL e do comportamento de ordenação/fallback).
- **Documentação**:
  - `docs/projeto_inicial/02-requisitos.md`, `docs/projeto_inicial/05-interfaces.md`, `docs/projeto_inicial/SPEC.md` e `CHANGELOG.md`.
- **Banco de Dados e Indicadores**:
  - **Zero impacto** no banco SQLite local (`app.db`), no banco PostgreSQL do AGHU (estritamente somente leitura) e nos cálculos de indicadores ou dados históricos anteriores.
