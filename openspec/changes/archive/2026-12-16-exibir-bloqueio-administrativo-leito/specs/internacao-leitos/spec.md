# Spec Delta

## ADDED Requirements

### Requirement: Exibição Visual de Bloqueio Administrativo no Leito
Quando o campo `status_detalhado` proveniente do censo do AGHU indicar `BLOQUEIO ADMINISTRATIVO`, o frontend MUST exibir visualmente o rótulo `Bloqueio Administrativo` no card do leito no Painel de Leitos e como indicação informativa nos modais de seleção de leito, mantendo inalteradas todas as regras atuais de disponibilidade, reserva, bloqueio clínico e indicadores operacionais.

#### Scenario: Card de leito sem reserva com Bloqueio Administrativo no AGHU
- **WHEN** a API `/api/leitos` retorna um leito com `status` disponível e `status_detalhado` igual a `"BLOQUEIO ADMINISTRATIVO"` sem reserva ativa
- **THEN** o card do leito SHALL exibir o selo visual `"Bloqueio Administrativo"` no lugar do selo verde `"Disponível"`
- **THEN** todas as ações e regras operacionais do leito SHALL permanecer inalteradas

#### Scenario: Card de leito reservado com Bloqueio Administrativo no AGHU
- **WHEN** um leito com `status_detalhado` igual a `"BLOQUEIO ADMINISTRATIVO"` possui uma reserva cirúrgica ou reserva preventiva ativa
- **THEN** o card SHALL manter o selo principal `"Reservado"` e exibir abaixo a etiqueta secundária `"Bloqueio Administrativo"`

#### Scenario: Indicação visual nos modais de reserva e remanejamento
- **WHEN** o usuário da UTI abre o modal de `"Reservar Leito"` ou `"Mudar Leito"` e existe um leito listado com `status_detalhado` igual a `"BLOQUEIO ADMINISTRATIVO"`
- **THEN** o item do leito no modal SHALL exibir a indicação `"Bloqueio Administrativo"` sem impedir sua seleção
