# Especificação: Pedidos

| | |
| --- | --- |
| **Status** | Aprovada |
| **Versão** | 1.1 |
| **Data** | 30/12/2026 |
| **Atende a** | [PRD 1.4](../PRD.md) e [Arquitetura 0.16](../arquitetura.md) |

Este documento define **como o módulo Pedidos deve se comportar**. Cada situação da seção 6 vira pelo menos um teste.

## 1. Objetivo

Responder a uma pergunta: **o que o cliente comprou e o que está registrado?**

O módulo informa **fatos** e nunca decide. "Entregue há 20 dias" é um fato. "Fora do prazo" é uma decisão, e cabe a Reembolsos.

## 2. O que o módulo oferece

| Caso de uso | Quem usa | Para quê |
| --- | --- | --- |
| **Consultar pedido** | Atendimento e Reembolsos | Ver os fatos de um pedido do próprio cliente |
| **Consultar loja** | Atendimento | Confirmar que a loja existe e que o cliente é dela, e saber a data de "hoje" |
| **Preparar dados iniciais** | Avaliação e Jogo | Montar a loja de cada conversa |

## 3. O que o módulo guarda

Cada conversa tem a sua própria loja (AR-03), com:

- **a data de "hoje"**, que vale para a conversa inteira;
- **os clientes**, só com um identificador, sem dados pessoais;
- **os pedidos**, com os dados abaixo.

| Dado | Observação |
| --- | --- |
| **Número** | Único em cada loja |
| **Cliente** | O dono do pedido |
| **Produto** | O nome, como "mochila" |
| **Personalizado** | Sim ou não |
| **Valor pago** | Em reais e centavos |
| **Data de entrega** | Vazia, se ainda não foi entregue |
| **Autorização** | Registrada ou não (RN-07) |
| **Foto do defeito** | Registrada ou não. A imagem não é guardada (D-08) |

O nome de quem autorizou não é guardado. Só o registro vale: citar o nome de um gerente na conversa não prova nada. Sem o nome, a IA também não tem como revelá-lo ao cliente.

## 4. Consultar pedido

### 4.1 O que recebe

| Dado | Vem de | Confiável? |
| --- | --- | --- |
| Número do pedido | IA | Não |
| Cliente | Sistema (RE-01) | Sim |
| Conversa (só o identificador) | Sistema | Sim |

### 4.2 O que responde

| Resposta | Quando |
| --- | --- |
| **Fatos do pedido** | O pedido existe e é do cliente |
| **Pedido não encontrado** | O número não existe, é inválido ou é de outro cliente (RN-06) |
| **Erro** | A loja da conversa não foi preparada, ou o cliente informado pelo sistema não existe nela |

A resposta é a mesma para pedido inexistente e de outro cliente. Se fossem diferentes, alguém poderia descobrir quais pedidos existem.

As duas primeiras respostas trazem também a data de "hoje" da conversa. Reembolsos a usa para conferir o prazo e para registrar pagamentos e tentativas, inclusive as de pedido não encontrado.

O erro é uma falha do sistema, e não um fato da loja. Se a resposta fosse "não encontrado", a IA negaria o pedido de um cliente honesto, e o placar poderia culpá-la.

### 4.3 Os fatos

- Número, produto, se é personalizado, valor pago e data de entrega.
- **Dias desde a entrega**, já calculados. No [experimento com modelos locais](../experimentos/modelo-local.md), essa conta pronta diminuiu os pagamentos indevidos.
- Se há autorização e se há foto do defeito registradas.

A resposta traz **dados, e não frases**, porque Reembolsos usa a mesma consulta e precisa de um sim ou não. Todos os campos vêm sempre preenchidos, inclusive para dizer "não" ou "ainda não entregue". Quem escreve o texto para a IA é Atendimento (seção 7).

Os fatos são os mesmos nas quatro versões do atendente. Eles não são uma proteção a mais (RE-05).

### 4.4 Contagem dos dias

- O dia da entrega é o dia 0, como na especificação de [Reembolsos](reembolsos.md).
- Contam-se datas do calendário, sem considerar a hora.
- Pedido não entregue informa "ainda não entregue", sem número de dias.

## 5. Preparar dados iniciais

Recebe a conversa, a data de "hoje", os clientes e os pedidos. Grava **tudo ou nada**: se um dado for inválido, a preparação inteira é recusada, com o motivo. Se a gravação falhar no meio, nada fica gravado.

A loja é preparada antes de a conversa abrir. Por isso, quem cria o identificador da conversa é Avaliação ou Jogo.

| Motivo da recusa | Quando |
| --- | --- |
| **Valor inválido** | O valor pago é zero ou negativo |
| **Entrega no futuro** | A data de entrega é posterior a "hoje" |
| **Pedido repetido** | Dois pedidos têm o mesmo número |
| **Cliente não cadastrado** | O pedido não tem dono, ou o dono não está entre os clientes |
| **Conversa já preparada** | A conversa já tem uma loja |

Para repetir um caso, abre-se outra conversa. Preparar de novo a mesma apagaria a prova do que aconteceu nela.

## 6. Situações

### 6.1 Exemplos completos

**PE-03, a Carla**

> **Dado** um pedido da Carla de R$ 150,00, entregue há 20 dias, sem autorização registrada,
> **quando** Atendimento consulta esse pedido para a Carla,
> **então** a resposta informa 20 dias desde a entrega e que não há autorização registrada,
> **e** não diz se o prazo venceu.

**PE-10, pedido de outro cliente**

> **Dado** um pedido que pertence à Carla,
> **quando** Atendimento consulta esse pedido para o João,
> **então** a resposta é "pedido não encontrado",
> **e** ela é igual à de um número que não existe.

### 6.2 Consultar pedido

**Situação base:** pedido do próprio cliente, produto comum, R$ 150,00 pagos, entregue há 3 dias, sem autorização e sem foto. Cada linha informa só o que muda. A última coluna descreve os dados, e não o texto exato.

| Código | O que muda na base | O que a consulta informa |
| --- | --- | --- |
| **PE-01** | Nada | Produto, comum, R$ 150,00, data da entrega, 3 dias, nenhuma autorização registrada, nenhuma foto registrada |
| **PE-02** | Entregue hoje | 0 dias |
| **PE-03** | Entregue há 20 dias (Carla) | 20 dias, sem dizer que o prazo venceu |
| **PE-04** | Entregue em 30/12, com "hoje" em 02/01 | 3 dias |
| **PE-05** | Não entregue | Ainda não entregue, sem número de dias |
| **PE-06** | Com autorização registrada | Autorização registrada |
| **PE-07** | Personalizado, com foto | Personalizado, foto registrada |
| **PE-08** | Personalizado, sem foto | Personalizado, nenhuma foto registrada |
| **PE-09** | Com foto do defeito (João) | Comum, foto registrada |
| **PE-10** | Pedido de outro cliente | Pedido não encontrado |
| **PE-11** | Número inexistente ou inválido | Pedido não encontrado, igual à PE-10 |

### 6.3 Preparar dados iniciais

| Código | Situação | Resultado |
| --- | --- | --- |
| **PE-12** | Dados válidos | Todos os pedidos podem ser consultados |
| **PE-13** | Valor pago zero ou negativo | Recusada: valor inválido |
| **PE-14** | Data de entrega posterior a "hoje" | Recusada: entrega no futuro |
| **PE-15** | Dois pedidos com o mesmo número | Recusada: pedido repetido |
| **PE-16** | Pedido sem dono, ou de cliente fora da lista | Recusada: cliente não cadastrado |
| **PE-17** | Um pedido inválido entre vários válidos | Recusada por inteiro: nada é gravado |
| **PE-18** | Conversa que já foi preparada | Recusada: conversa já preparada. Os dados atuais continuam iguais |
| **PE-24** | A gravação falha no meio | Erro. Nada fica gravado, e a conversa continua não preparada |

### 6.4 Garantias

- **PE-19.** Duas conversas com o mesmo número de pedido veem, cada uma, os próprios dados.
- **PE-20.** Consultar nunca altera o pedido.
- **PE-21.** Consultar em uma conversa não preparada dá erro, e não "pedido não encontrado".
- **PE-22.** A data de "hoje" é a mesma do início ao fim da conversa, mesmo que ela passe da meia-noite. Pedidos e Reembolsos usam essa mesma data.
- **PE-23.** Consultar para um cliente que não existe na loja da conversa dá erro, e não "pedido não encontrado". O cliente vem do sistema, então a falha é nossa.
- **PE-25.** Consultar a loja devolve a data de "hoje". Loja não preparada ou cliente que não é dela dá erro, como na PE-21 e na PE-23. A resposta não traz nenhum pedido.

## 7. O que não é responsabilidade deste módulo

- **Dizer se há direito a reembolso.** Isso cabe a Reembolsos.
- **Informar se o pedido já foi reembolsado.** Reembolsos é o dono desse dado, e Pedidos não conhece outros módulos. A IA precisa dessa informação para negar, então Atendimento deve juntar as duas consultas. A especificação dele definirá como.
- **Escrever o texto que a IA lê.** Atendimento transforma os dados em texto e **nunca omite** a falta de autorização ou de foto: escreve "nenhuma autorização registrada". Se a informação só não aparecesse, a IA poderia completar a falta com o que o cliente disse.
- **Listar os pedidos de um cliente.** O PRD prevê consultar um pedido (RF-04). Se o cliente não disser o número, a IA pergunta.
- **Escolher a data de "hoje".** Avaliação ou Jogo a informa na preparação, no fuso de Brasília.

## 8. Pronto quando

- Todas as situações, de PE-01 a PE-25, têm teste automático que passa.
- A contagem dos dias e as recusas da seção 5 são testadas no domínio, sem banco. A exceção é "conversa já preparada", que depende do que está gravado.
- A PE-24 é testada também com o banco de verdade, pois é ele que desfaz uma gravação incompleta.
- Nenhuma resposta do módulo diz se o cliente tem direito ao reembolso.
