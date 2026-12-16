# Design

## Context

Veja `proposal.md` para a motivação completa e a investigação do caso real do prontuário `22374987` em 14/12/2026. Atualmente, `src/providers/sql/solicitacao/obter_cirurgia_aghu.sql` usa `cir.dthr_inicio_cirg` tanto no `SELECT` (`Data da Cirurgia` e `Hora de Início`) quanto no `ORDER BY`. Na análise das 1.096 cirurgias dos últimos 30 dias em `agh.mbc_cirurgias`:
- `cir.data` possui `0` valores nulos e corresponde exatamente ao filtro de data da tela "Lista de Cirurgias" do AGHU.
- `cir.dthr_prev_inicio` teve `0` divergências em relação a `cir.data` e apenas `1` registro nulo em 1.096.
- `cir.dthr_inicio_cirg` representa o início real da cirurgia, apresentou `3` registros nulos e divergiu de `cir.data` tanto em remarcações (caso `seq = 123422`) quanto em cirurgias que cruzaram a meia-noite (`seq = 123004`).

## Goals / Non-Goals

**Goals:**
- Alinhar 100% a data e a hora importadas na consulta ao AGHU com a tela oficial "Lista de Cirurgias" do AGHU (`cir.data` e `cir.dthr_prev_inicio`).
- Garantir resiliência com `COALESCE(cir.dthr_prev_inicio, cir.dthr_inicio_cirg)` para o horário e `COALESCE(cir.dthr_prev_inicio, cir.data)` para desempate de ordenação.
- Manter o contrato JSON de saída idêntico (`"Data da Cirurgia"` em `DD-MM-YYYY` e `"Hora de Início"` em `HH24:MI`), sem alterar controllers, frontend (exceto fallback de versão `1.8.3`), bancos de dados ou indicadores.

**Non-Goals:**
- Alterar tabelas, migrações Alembic ou dados existentes no SQLite (`data/app.db`).
- Modificar qualquer dado no PostgreSQL do AGHU (conexão estritamente somente leitura).
- Alterar cálculos de indicadores operacionais (`src/providers/implementations/indicadores_provider.py`), pois os indicadores consultam os registros já persistidos no SQLite e não são afetados por essa query de leitura de agendamento.

## Decisions

### 1. Troca das colunas de data/hora e ordenação em `obter_cirurgia_aghu.sql`
- **Decisão:** Substituir `cir.dthr_inicio_cirg` em `src/providers/sql/solicitacao/obter_cirurgia_aghu.sql` por:
  ```sql
  TO_CHAR(cir.data, 'DD-MM-YYYY') AS "Data da Cirurgia",
  TO_CHAR(COALESCE(cir.dthr_prev_inicio, cir.dthr_inicio_cirg), 'HH24:MI') AS "Hora de Início",
  ```
  E no `ORDER BY`:
  ```sql
  ORDER BY
    CASE WHEN DATE(cir.data) >= CURRENT_DATE THEN 0 ELSE 1 END,
    CASE WHEN DATE(cir.data) >= CURRENT_DATE
         THEN (DATE(cir.data) - CURRENT_DATE)
         ELSE (CURRENT_DATE - DATE(cir.data))
    END ASC,
    COALESCE(cir.dthr_prev_inicio, cir.data) ASC
  LIMIT 1;
  ```
- **Justificativa:**
  - `DATE(cir.data) >= CURRENT_DATE` compara datas puras sem sensibilidade a hora/fuso e nunca avalia como `NULL`.
  - Se houver duas cirurgias no mesmo dia para o mesmo prontuário, `COALESCE(cir.dthr_prev_inicio, cir.data) ASC` escolhe deterministicamente a mais cedo do dia.
  - Em PostgreSQL, `DATE(timestamp) - CURRENT_DATE` retorna um inteiro (dias), garantindo comparação limpa e rápida sem incompatibilidade de tipos `interval` vs `integer`.
- **Alternativas consideradas:**
  - Usar `agd.dt_agenda` da tabela `agh.mbc_agendas`: descartada porque `cir.data` já está diretamente em `agh.mbc_cirurgias`, tem 0 nulos e é o campo canônico da tela "Lista de Cirurgias".

### 2. RBAC, Auditoria e Segurança
- A alteração afeta exclusivamente um template SQL de leitura (`SELECT`) consumido pelo endpoint já autenticado `GET /api/solicitacoes/consultar-aghu/{prontuario}` e pelo fluxo de criação/edição de solicitações (que preservam integralmente suas verificações de perfil `check_role` e registro em `historico_acoes`/`audit_logs`). Nenhuma nova operação mutável é introduzida.

## Risks / Trade-offs

- **[Cirurgias sem `dthr_prev_inicio` nem `dthr_inicio_cirg`]** → Caso ambos os horários sejam nulos, `"Hora de Início"` retorna `None` e o controller (`solicitacao_leito_controller.py`) já trata graciosamente aplicando turno padrão `"Manhã"` e exibindo `--:--` no frontend, sem erro.
- **[Diferença entre horário previsto e horário real pós-entrada em sala]** → Para fins de solicitação de vaga de UTI, o comportamento desejado pelos usuários do Bloco Cirúrgico é exatamente o horário previsto do mapa cirúrgico (igual à tela do AGHU), não o horário real alterado posteriormente na sala operatória.
