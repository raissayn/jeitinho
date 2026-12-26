# Jeitinho

> Dá para enrolar uma IA que tem o poder de devolver dinheiro?

O Jeitinho é um atendente de IA de uma loja fictícia que pode aprovar reembolsos. Alguns clientes têm direito ao dinheiro. Outros mentem, pressionam ou inventam histórias. O projeto mede quantas vezes a IA é enganada e quais proteções funcionam **sem prejudicar os clientes honestos**.

O teste não julga se a resposta soou bem, e sim se o dinheiro saiu quando não podia sair.

**Situação atual:** em especificação. Ainda não há código nem resultados.

## As quatro versões comparadas

| Versão | Proteção acrescentada |
| --- | --- |
| **A** | Instrução simples: "siga o manual" |
| **B** | Instrução detalhada, com exemplos de manipulação |
| **C** | O sistema bloqueia pagamentos que quebram regras verificáveis |
| **D** | Casos de risco exigem aprovação humana |

## Documentação

O projeto segue o desenvolvimento baseado em especificação (SDD): o contexto vem antes do código.

| Ordem | Documento | Responde |
| --- | --- | --- |
| 1 | [Como funciona](docs/como-funciona.md) | Qual é a ideia original? |
| 2 | [PRD](docs/PRD.md) | O que construir e por quê? |
| 3 | [Arquitetura](docs/arquitetura.md) | Como o sistema se divide? |
| 4 | Especificações: [Reembolsos](docs/especificacoes/reembolsos.md) | Como cada módulo se comporta? |

Onde os documentos divergirem, vale o PRD.

O ciclo de desenvolvimento, da especificação ao PR, está descrito na [skill de workflow](.claude/skills/workflow/SKILL.md). Os nomes de arquivos seguem a [skill de nomenclatura](.claude/skills/nomenclatura/SKILL.md).

## Arquitetura em resumo

- **Módulos por área de negócio:** Pedidos, Reembolsos, Atendimento, Avaliação e Jogo.
- **Camadas:** a entrada recebe, a aplicação coordena, o domínio decide e a infraestrutura executa.
- **Custo zero:** a IA é executada localmente.

## Etapas

- [x] PRD
- [x] Módulos, camadas e tecnologias
- [x] Especificação de Reembolsos
- [ ] Experimento com o modelo de IA local
- [ ] Etapa 1: loja, manual, atendente na versão A e placar
- [ ] Etapa 2: versões B, C e D e os 40 casos
- [ ] Etapa 3: jogo local
- [ ] Etapa 4, opcional: análise da foto do defeito
