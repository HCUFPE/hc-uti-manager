# Tasks

## 1. Exibição Visual de "Bloqueio Administrativo" no Frontend

- [x] 1.1 Atualizar `frontend/src/views/Home.vue` para incluir `statusDetalhado?: string` no tipo `Leito`, repassar `statusDetalhado: l.status_detalhado || undefined` em `loadLeitos()` para `BedCard` e exibir a indicação `"Bloqueio Administrativo"` no modal `"Mudar Leito"` quando `leito.status_detalhado` indicar bloqueio administrativo (sem alterar `leito.status`, filtros ou regras de seleção); verificar compilação TypeScript com `npm run build` em `frontend/`.
- [x] 1.2 Atualizar `frontend/src/components/BedCard.vue` para receber a prop opcional `statusDetalhado?: string`, criar a computed `isBloqueioAdministrativo` e exibir o selo visual `"Bloqueio Administrativo"` no lugar do selo verde `"Disponível"` quando o leito estiver sem reserva (ou como etiqueta secundária abaixo de `"Reservado"` quando houver reserva), preservando todos os botões e regras intactos; verificar build com `npm run build` em `frontend/`.
- [x] 1.3 Atualizar `frontend/src/views/Solicitacoes.vue` para exibir a indicação visual `"Bloqueio Administrativo"` no modal `"Reservar Leito"` / `"Mudar Leito"` quando `leito.status_detalhado` corresponder a `"BLOQUEIO ADMINISTRATIVO"` (mantendo o leito selecionável); verificar build limpo com `npm run build` em `frontend/`.

## 2. Versionamento (`v1.8.4`) e Sincronização da Documentação

- [x] 2.1 Atualizar a versão para `1.8.4` e data de atualização em `src/version.py` e no fallback de `frontend/src/config/version.ts`, e executar `.\.venv\Scripts\python.exe -m pytest -v` e `npm run build` em `frontend/` confirmando 100% de aprovação sem erros.
- [x] 2.2 Sincronizar a documentação do projeto conforme `.agents/AGENTS.md`: atualizar `docs/data-model.md` (campo `status_detalhado` / `statusDetalhado`), `docs/projeto_inicial/02-requisitos.md`, `docs/projeto_inicial/SPEC.md` (`TASK-024`) e registrar a versão `1.8.4` no `CHANGELOG.md`, conferindo consistência entre código e especificação.
