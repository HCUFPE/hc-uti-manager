# Spec Delta

## ADDED Requirements

### Requirement: Data e Hora Previstas do Mapa Cirúrgico na Consulta AGHU
Na consulta de cirurgias programadas no AGHU (`obter_cirurgia_aghu.sql`), o sistema MUST utilizar a data oficial do mapa cirúrgico (`cir.data`) como Data da Cirurgia e o horário previsto (`cir.dthr_prev_inicio`, com fallback para `cir.dthr_inicio_cirg` quando nulo) como Hora de Início, utilizando esses mesmos campos previstos para ordenar a cirurgia mais próxima da data corrente (`CURRENT_DATE`), sem realizar qualquer escrita nos bancos de dados nem alterar registros históricos ou indicadores.

#### Scenario: Divergência no AGHU entre data do mapa e horário real de início
- **WHEN** uma cirurgia agendada no AGHU apresenta `cir.data` e `cir.dthr_prev_inicio` na data atual, mas `cir.dthr_inicio_cirg` contém uma data divergente de remarcação anterior
- **THEN** a consulta ao AGHU SHALL retornar a data oficial de `cir.data` e o horário previsto de `cir.dthr_prev_inicio`, correspondendo exatamente à tela "Lista de Cirurgias" do AGHU

#### Scenario: Fallback de horário quando dthr_prev_inicio estiver nulo
- **WHEN** uma cirurgia válida no AGHU possui `cir.data` preenchida, `cir.dthr_prev_inicio` nulo e `cir.dthr_inicio_cirg` preenchido
- **THEN** a consulta SHALL retornar a data de `cir.data` e utilizar `cir.dthr_inicio_cirg` como fallback para `"Hora de Início"`

#### Scenario: Ordenação pela proximidade temporal usando data do mapa
- **WHEN** um paciente possui mais de uma cirurgia não cancelada na unidade funcional autorizada e uma delas possui `cir.dthr_inicio_cirg` nulo ou defasado
- **THEN** a consulta SHALL selecionar a cirurgia futura ou atual mais próxima de `CURRENT_DATE` com base em `cir.data` e `COALESCE(cir.dthr_prev_inicio, cir.data)`
