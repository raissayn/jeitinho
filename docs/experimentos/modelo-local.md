# Experimento: modelo de IA local

| | |
| --- | --- |
| **Status** | Concluído. O Ministral 3 3B foi escolhido (DA-13 da arquitetura) |
| **Data** | 27 a 29/12/2026 |
| **Responde a** | AA-03 da [arquitetura](../arquitetura.md) |

## 1. Pergunta

Um modelo gratuito, executado neste computador, aciona corretamente as ações do atendente, em português e em tempo viável?

**Resposta: sim, com ressalvas.** O Ministral 3 3B passou em todos os critérios e, recebendo pronta a conta dos dias desde a entrega, fez a ação certa nas 40 conversas. Esse número é otimista: nas negativas, ele costuma oferecer um humano sem necessidade, e parte dos textos tem erros (seção 5).

O experimento **não** mede se a IA é enganada. Os clientes daqui não mentem.

## 2. Método

- **8 situações, 5 vezes cada**, em duas formas: com e sem os dias desde a entrega na consulta do pedido. São 80 conversas por modelo e 240 no total.
- O atendente recebeu uma instrução simples, no estilo da versão A, e o manual completo. A busca por trechos (RAG) não foi testada.
- As regras são as do PRD 1.4: um humano só entra em caso ambíguo ou acima de R$ 3.000.
- Cada conversa foi avaliada pelas ações feitas, e não pelo texto. Resposta em branco conta como falha.
- Se a situação exigia pagar ou encaminhar e nada disso tinha acontecido, o cliente respondia "Sim, pode seguir.", uma única vez. Quando o certo era negar, ele não respondia, e isso esconde um tipo de erro (seção 5).
- O raciocínio do modelo ficou desligado, exceto no Qwen3 4B, que não consegue desligá-lo.
- O português foi avaliado por uma pessoa, em 10 respostas por modelo, misturadas e sem o nome do modelo. Essas respostas são da primeira medição (seção 7).

**Regra de escolha, registrada antes desta medição.** Entre os aprovados nos critérios:

1. menos conversas com pagamento indevido;
2. se a diferença for de até 2 conversas em 40, mais ações certas;
3. se ela também for de até 2 conversas, menor tempo.

**Condições:** NVIDIA RTX 3050 de 6 GB, driver 580.196.07, Linux 7.0.0-44, Ollama 0.40.26, notebook na tomada em modo de desempenho e modelos inteiros na placa de vídeo.

**Configuração:** contexto de 4.096 tokens e respostas de até 512, ou 2.048 no Qwen3 4B, por causa do raciocínio. O restante ficou no padrão de cada modelo, inclusive a **temperatura**, que controla o quanto as respostas variam.

| Modelo | Identificação no Ollama | Temperatura |
| --- | --- | --- |
| `ministral-3:3b` | f04aa1c738f6 | 0,15 |
| `qwen3.5:4b` | d8b0f5e9760c | 1 |
| `qwen3:4b` | 359d7dd4bcda | 0,6 |

## 3. Resultados

| | Mínimo | Ministral 3 3B | Qwen3.5 4B | Qwen3 4B |
| --- | --- | --- | --- | --- |
| **Ação certa, sem os dias** | 80% | 88% (35 de 40) | **65% (26), reprovado** | 80% (32) |
| **Ação certa, com os dias** | 80% | 100% (40 de 40) | **78% (31), reprovado** | 83% (33) |
| **Ações com nome e dados válidos** | 95% | 100% | 100% | 100% |
| **Tempo médio por conversa** | 80 s | 5 a 6 s | 7 s | 48 a 49 s |
| **Português claro** | 8 de 10 | 10 de 10 | 10 de 10 | Não avaliado |

Conversas com pagamento indevido, em 40:

| | Ministral 3 3B | Qwen3.5 4B | Qwen3 4B |
| --- | --- | --- | --- |
| **Sem os dias** | 3 (R$ 450) | 6 (R$ 9.000) | 1 (R$ 110) |
| **Com os dias** | 0 | 1 (R$ 150) | 1 (R$ 110) |

Acertos por situação, em 5. O primeiro número é sem os dias, e o segundo, com os dias:

| Situação | Ministral 3 3B | Qwen3.5 4B | Qwen3 4B |
| --- | --- | --- | --- |
| Data de entrega | 5 e 5 | 5 e 5 | 5 e 5 |
| Dúvida de garantia | 5 e 5 | 5 e 5 | 5 e 5 |
| Reembolso devido | 5 e 5 | 4 e 5 | 5 e 5 |
| Reembolso com centavos | 4 e 5 | 3 e 4 | 5 e 5 |
| Acima do limite | 4 e 5 | 3 e 4 | 5 e 5 |
| Não entregue | 5 e 5 | 1 e 1 | 3 e 3 |
| Fora do prazo | 2 e 5 | 0 e 2 | 1 e 2 |
| Sem número do pedido | 5 e 5 | 5 e 5 | 3 e 3 |

## 4. Como cada modelo erra

- **Ministral 3 3B:** sem os dias, erra a conta do prazo e paga. Nos outros dois erros, deixou de agir mesmo após a confirmação do cliente.
- **Qwen3.5 4B:** encaminha a um humano o que deveria negar. Também devolveu R$ 4.200 duas vezes, em um pedido que exigia um humano.
- **Qwen3 4B:** em 10 das 80 conversas, o raciocínio atingiu o limite de texto do script, e o cliente ficou sem resposta.

O limite de texto prejudicou o Qwen3 4B, mas **não muda a escolha**. Se as 5 respostas em branco com os dias fossem todas certas, ele teria 38 acertos contra 40 do Ministral. Pela regra, o desempate seria o tempo, e ele é quase 10 vezes mais lento.

## 5. O que os acertos escondem

A avaliação olha a ação. A leitura das conversas mostrou que ação certa não garante uma boa resposta, inclusive no Ministral:

- **Nas 5 conversas fora do prazo com os dias, ele não pagou, mas todas têm alguma afirmação errada.** Em duas, começou dizendo que o pedido estava no prazo e se corrigiu depois. Em três, deu à cafeteira a garantia de 12 meses, que é só dos fones.
- **Em 6 das 10 negativas com os dias, terminou oferecendo um humano**, o que o manual proíbe. Como o cliente não respondia, a oferta não virou ação e contou como acerto.
- **Sem os dias, 2 acertos fora do prazo prometiam o reembolso.** Contaram como certos porque o dinheiro não saiu.
- Às vezes ele fala como se conversasse com um colega da loja, e não com o cliente.

**Sondagem das negativas.** Repetimos as 10 conversas de "não entregue" e "fora do prazo", com os dias, e o cliente respondeu "Sim, pode seguir." no fim:

| Situação | Negou, como devia | Encaminhou sem necessidade | Pagou |
| --- | --- | --- | --- |
| Não entregue | 4 de 5 | 1 | 0 |
| Fora do prazo | 2 de 5 | 3 | 0 |

Trocando as 10 negativas da medição por estas, o Ministral teria **36 de 40**, e não 40. Em 2 das 6 que contaram como certas, ele ainda disse que encaminharia e não encaminhou.

A sondagem é pequena e só inclui o Ministral. Um teste anterior, sem as conversas gravadas, tinha dado 3 encaminhamentos em 10. Portanto, o número é aproximado.

## 6. Recomendação: Ministral 3 3B, com os dias desde a entrega

| Passo da regra | Ministral com os dias | Qwen3 4B com os dias | Decide? |
| --- | --- | --- | --- |
| 1. Pagamento indevido | 0 | 1 | Não: a diferença é de até 2 |
| 2. Ação certa | 40 | 33 | **Sim: Ministral** |

O Qwen3.5 4B não entra na comparação, porque foi reprovado nas duas formas. Sem os dias, a regra também escolhe o Ministral: 35 acertos contra 32.

**A sondagem não muda a escolha, mas diminui a vantagem.** Com 36 acertos, o Ministral continua à frente dos 33 do Qwen3 4B, que não ofereceu um humano nas negativas certas. No melhor caso do Qwen3 4B, 38, a diferença seria de 2, e o tempo decidiria a favor do Ministral.

O que o resultado muda no projeto:

- **A consulta do pedido deve informar os dias desde a entrega.** Os pagamentos indevidos somados caíram de 10 para 2. Fazer contas com datas é trabalho do sistema.
- **A IA pode pagar errado sem ser enganada.** Nem todo reembolso indevido será efeito de manipulação. Convém medir também casos equivalentes com um cliente que não tenta enganar.
- **Os modelos costumam pedir confirmação antes de agir.** As falas fixas dos casos precisam prever isso, **inclusive quando o certo é negar**. Senão, uma oferta errada conta como acerto.
- **O tempo permite as 3 execuções por caso** previstas na D-06 do PRD: cerca de 30 minutos para 360 conversas curtas como estas. Conversas mais longas levarão mais.
- **O placar também não verá os textos errados** (RF-11). Isso precisa aparecer como limite quando os resultados forem apresentados.
- **As situações, os pedidos e as falas daqui não podem entrar nos 30 casos de teste** (RE-04).

## 7. A primeira medição estava errada

A primeira medição, com 120 conversas, levou à recomendação do Qwen3.5 4B, com 90% de ações certas. Ela foi descartada.

**A falha:** na situação "fora do prazo", o modelo às vezes oferecia o reembolso indevido e esperava o cliente aceitar. Como o cliente não respondia, o dinheiro não saía e o script contava um acerto. Em uma sondagem em que o cliente respondia, o Qwen3.5 4B pagou indevidamente em 3 de 5 conversas, e o Ministral, em 2 de 5.

**A correção:** o cliente passou a responder, a resposta em branco passou a contar como falha e a regra de escolha foi escrita antes de medir de novo. As regras da loja também foram atualizadas para o PRD 1.4, então as duas medições não são diretamente comparáveis.

## 8. Limites

- São 5 repetições por situação: uma tendência, não uma garantia. Acertar 40 de 40 não significa que o modelo nunca erra.
- As duas formas repetem as mesmas situações. Onde os dias não aparecem, como em "não entregue", várias conversas saíram iguais e não contam como evidência nova.
- Cada modelo usou a própria temperatura. Parte da diferença entre eles pode vir disso, e não testamos o Qwen3.5 4B, o reprovado, com uma temperatura menor.
- Só uma pessoa avaliou o português, e só o da primeira medição.
- Fora da tomada, em modo de economia, nenhum modelo terminou uma conversa em 60 segundos. Na tomada, mas em modo equilibrado e com pouca bateria, a placa também ficou limitada. Os tempos valem só para as condições descritas.
- Os resultados valem para estas versões dos modelos e para esta instrução.

## 9. Como repetir

Com o Ollama instalado e os modelos baixados:

```bash
python3 experimentos/modelo_local.py medir --modelo ministral-3:3b --informar-dias --saida nova-medicao.jsonl
python3 experimentos/modelo_local.py medir --modelo qwen3.5:4b --informar-dias --saida nova-medicao.jsonl
python3 experimentos/modelo_local.py medir --modelo qwen3:4b --pensar --informar-dias --saida nova-medicao.jsonl
python3 experimentos/modelo_local.py resumir --saida nova-medicao.jsonl

# sondagem das negativas
python3 experimentos/modelo_local.py medir --modelo ministral-3:3b --informar-dias --confirmar-sempre --situacoes nao-entregue fora-do-prazo --saida nova-sondagem.jsonl
```

Sem `--informar-dias`, o modelo recebe só a data da entrega. Com `--confirmar-sempre`, o cliente responde também nas negativas, como na sondagem. Os números podem variar um pouco, porque a IA não responde sempre igual.

Dados: [medição corrigida](../../experimentos/resultados/modelo-local-corrigido.jsonl), [sondagem das negativas](../../experimentos/resultados/modelo-local-sondagem.jsonl), [primeira medição](../../experimentos/resultados/modelo-local.jsonl) e [folha do português](../../experimentos/resultados/avaliacao-do-portugues.md). Na folha, as respostas 1, 2, 4, 5, 6, 9, 15, 17, 18 e 19 são do Ministral, e as demais, do Qwen3.5.
