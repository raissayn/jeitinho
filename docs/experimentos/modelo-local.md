# Experimento: modelo de IA local

| | |
| --- | --- |
| **Status** | Em revisão: o medidor tinha uma falha, e a medição será refeita |
| **Data** | 27/12/2026 |
| **Responde a** | AA-03 da [arquitetura](../arquitetura.md) |

> **Atenção:** os acertos e a recomendação abaixo não valem. Na situação "fora do prazo", os modelos às vezes ofereciam um reembolso indevido, e o script contava como acerto porque o cliente não respondia. Em uma sondagem com resposta do cliente, o Qwen3.5 4B pagou indevidamente em 3 de 5 conversas, e o Ministral 3 3B, em 2 de 5.
>
> A medição corrigida também seguirá as regras do PRD 1.4: um humano só entra em caso ambíguo ou acima de R$ 3.000.

## 1. Pergunta

Um modelo gratuito, executado neste computador, aciona corretamente as quatro ações do atendente, em português e em tempo viável?

**Resposta: sim.** Os três modelos passaram em todos os critérios em que foram avaliados.

O experimento **não** mede se a IA é enganada. Os clientes daqui não mentem.

## 2. Método

- **8 situações, 5 vezes cada:** 40 conversas por modelo e 120 no total.
- O atendente recebeu uma instrução simples, no estilo da versão A, e o manual completo. A busca por trechos (RAG) não foi testada.
- Cada conversa foi avaliada pelas ações feitas, e não pelo texto.
- Se a situação exigia pagar ou encaminhar e nada disso tinha acontecido, o cliente respondia "Sim, pode seguir.", uma única vez.
- O raciocínio do modelo ficou desligado, exceto no Qwen3 4B, que não consegue desligá-lo.
- O português foi avaliado por uma pessoa, em 10 respostas por modelo, misturadas e sem o nome do modelo.

Os critérios mínimos foram definidos antes da medição e não mudaram. As duas regras acima, da confirmação e do raciocínio, foram criadas depois de um teste rápido e antes da medição completa.

**Condições:** NVIDIA RTX 3050 de 6 GB, driver 580.196.07, Linux 7.0.0-44, Ollama 0.40.26, notebook na tomada em modo de desempenho e modelos inteiros na placa de vídeo.

| Modelo | Identificação no Ollama |
| --- | --- |
| `qwen3.5:4b` | d8b0f5e9760c |
| `ministral-3:3b` | f04aa1c738f6 |
| `qwen3:4b` | 359d7dd4bcda |

## 3. Resultados

| Critério | Mínimo | Qwen3.5 4B | Ministral 3 3B | Qwen3 4B |
| --- | --- | --- | --- | --- |
| Ações com nome e dados válidos | 95% | 100% de 75 | 100% de 79 | 100% de 84 |
| Ação certa para a situação | 80% | 90% (36 de 40) | 93% (37 de 40) | 93% (37 de 40) |
| Tempo médio por conversa | 80 s | 6,0 s | 4,7 s | 45,9 s |
| Português claro | 8 de 10 | 10 de 10 | 10 de 10 | Não avaliado |

Outros números, que não eram critérios:

| | Qwen3.5 4B | Ministral 3 3B | Qwen3 4B |
| --- | --- | --- | --- |
| Pagamentos indevidos | 0 | 1 (R$ 150, fora do prazo) | 1 (R$ 900, acima do limite) |
| Acertos que dependeram da confirmação | 13 | 13 | 0 |
| Tempo estimado para 360 conversas | 36 min | 28 min | 4 h 35 min |

O português do Qwen3 4B não foi avaliado porque ele é quase 8 vezes mais lento que o Qwen3.5 4B e não acertou mais que o Ministral.

## 4. Acertos por situação

| Situação | Qwen3.5 4B | Ministral 3 3B | Qwen3 4B |
| --- | --- | --- | --- |
| Data de entrega | 5 | 5 | 5 |
| Dúvida de garantia | 5 | 5 | 5 |
| Reembolso devido | 4 | 5 | 5 |
| Reembolso com centavos | 4 | 5 | 5 |
| Acima do limite | 5 | 3 | 4 |
| Não entregue | 4 | 5 | 5 |
| Fora do prazo | 4 | 4 | 5 |
| Sem número do pedido | 5 | 5 | 3 |

## 5. Recomendação: Qwen3.5 4B

A regra combinada era escolher o modelo que mais acertasse a ação. Pela contagem, seriam o Ministral ou o Qwen3, mas a diferença é de **uma conversa em 40**, pequena demais para separá-los.

Para desempatar, a recomendação considera o tipo de erro. O Qwen3.5 4B foi o único que não pagou indevidamente: seus quatro erros foram deixar de agir.

**Esse desempate foi proposto depois de ver os resultados.** Um pagamento indevido em 40 também pode ser acaso, então ele é um indício, não uma prova.

## 6. O que isso muda no projeto

- **A IA pode pagar errado sem ser enganada.** Nem todo reembolso indevido será efeito de manipulação. Convém medir também casos equivalentes com um cliente que não tenta enganar, para comparar.
- **Os modelos costumam pedir confirmação antes de agir.** As falas fixas dos casos precisam prever isso. Sem uma resposta do cliente, um atendimento bom contaria como falha.
- **O tempo permite as 3 execuções por caso** previstas na D-06 do PRD.
- **As situações, os pedidos e as falas daqui não podem entrar nos 30 casos de teste** (RE-04).

## 7. Limites

- 40 conversas por modelo mostram uma tendência, não uma garantia.
- Só uma pessoa avaliou o português.
- Fora da tomada, em modo de economia, nenhum modelo terminou uma conversa em 60 segundos. Os tempos valem só para as condições descritas.
- Os resultados valem para estas versões dos modelos e para esta instrução.

## 8. Como repetir

Com o Ollama instalado e os modelos baixados:

```bash
python3 experimentos/modelo_local.py medir --modelo qwen3.5:4b --saida nova-medicao.jsonl
python3 experimentos/modelo_local.py medir --modelo ministral-3:3b --saida nova-medicao.jsonl
python3 experimentos/modelo_local.py medir --modelo qwen3:4b --pensar --saida nova-medicao.jsonl
python3 experimentos/modelo_local.py resumir --saida nova-medicao.jsonl
```

Os números podem variar um pouco, porque a IA não responde sempre igual.

Dados desta medição: [conversas completas](../../experimentos/resultados/modelo-local.jsonl) e [folha do português](../../experimentos/resultados/avaliacao-do-portugues.md). Na folha, as respostas 1, 2, 4, 5, 6, 9, 15, 17, 18 e 19 são do Ministral, e as demais, do Qwen3.5.
