# Tasks

## 1. Correção da Consulta SQL de Cirurgias do AGHU

- [x] 1.1 Atualizar `src/providers/sql/solicitacao/obter_cirurgia_aghu.sql` para extrair `"Data da Cirurgia"` de `cir.data`, `"Hora de Início"` de `COALESCE(cir.dthr_prev_inicio, cir.dthr_inicio_cirg)` e ordenar por `DATE(cir.data)` (proximidade de `CURRENT_DATE`) seguido de `COALESCE(cir.dthr_prev_inicio, cir.data) ASC`, mantendo o contrato de saída idêntico e sem qualquer alteração em banco de dados ou indicadores; verificar via teste unitário em `tests/test_aghu_cirurgia_query.py` com `.\.venv\Scripts\python.exe -m pytest`.
- [x] 1.2 Validar a consulta SQL corrigida em modo somente leitura diretamente contra o banco real do AGHU (via `AghuCirurgiaProvider`) para o prontuário `22374987` e outros registros recentes, confirmando sintaxe PostgreSQL válida, retorno de `14-12-2026` às `07:00` para o prontuário `22374987` e zero erros de execução.

## 2. Versionamento (`v1.8.3`) e Sincronização da Documentação

- [x] 2.1 Atualizar a versão para `1.8.3` e a data de atualização em `src/version.py` e no fallback de `frontend/src/config/version.ts`, verificando que toda a suíte `pytest` passa integralmente.
- [x] 2.2 Sincronizar a documentação do projeto conforme `.agents/AGENTS.md`: atualizar `docs/projeto_inicial/02-requisitos.md` (`RF026` / `RF002`), `docs/projeto_inicial/05-interfaces.md` (seção 3.A contrato AGHU), `docs/projeto_inicial/SPEC.md` (TASK-023) e registrar a versão `1.8.3` no `CHANGELOG.md`, conferindo a consistência final entre código e especificação.
