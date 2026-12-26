---
name: workflow
description: Ciclo de desenvolvimento do projeto Jeitinho, da especificação ao PR. Use sempre que uma tarefa for criar ou mudar código, testes, especificações, PRD ou arquitetura deste repositório, corrigir um erro, fazer commit ou abrir PR, mesmo que a pessoa não cite o workflow. Não use para perguntas, explicações ou leitura.
---

# Workflow do Jeitinho

O contexto vem antes do código. Cada mudança começa em uma regra escrita e termina em um PR que mostra como ela foi verificada.

Há **duas paradas obrigatórias**: após o plano (etapa 2) e antes de abrir o PR (etapa 6). Em cada uma, apresente o resultado, faça uma pergunta e espere a resposta. A aprovação vale só para aquela parada e aquela tarefa.

Se o plano já foi aprovado na conversa, não repita a parada 1. **Aprovar o plano nunca autoriza o PR:** a parada 2 acontece sempre, depois das verificações.

## 1. Entender a tarefa

1. Leia os trechos do `docs/PRD.md`, da `docs/arquitetura.md` e da especificação do módulo que a tarefa envolve.
2. Identifique o tipo:

| Tipo | Exige especificação antes? |
| --- | --- |
| **Comportamento novo ou alterado** | Sim, em `docs/especificacoes/<modulo>.md` |
| **Correção** de algo que já está especificado | Não. Cite a situação existente, como `RB-03` |
| **Documentação ou configuração** | Não |
| **Experimento** para responder a uma pergunta | Não, mas o código é descartável e não vai para `src/` |

Se faltar a especificação, não escreva código. Proponha escrevê-la como uma tarefa própria, com seu PR.

Se a tarefa contradiz um documento, mostre a contradição e pergunte. A ordem de correção é PRD, arquitetura, especificação e código.

## 2. Planejar e parar

Apresente um plano curto:

- objetivo, em uma frase;
- regras, decisões e situações atendidas (`RN-01`, `D-03`, `RB-04`);
- módulos e camadas afetados;
- testes que serão escritos;
- nome da branch;
- o que fica de fora.

Em mudanças sem efeito no comportamento, como corrigir um texto, o plano pode ser uma única frase. A parada continua.

**Parada 1:** pergunte se o plano está aprovado. Antes disso, não altere arquivos.

## 3. Criar a branch

Uma branch por tarefa, a partir da `main` atualizada:

```bash
git status --short
git switch main
git pull --ff-only
git switch -c <tipo>/<descricao-curta>
```

Se houver mudanças não salvas em commit, pergunte o que fazer com elas. Não as descarte.

| Tipo | Uso | Exemplo |
| --- | --- | --- |
| `feat` | Comportamento novo | `feat/prazo-de-reembolso` |
| `fix` | Correção | `fix/contagem-do-prazo` |
| `docs` | Documentação e especificação | `docs/especificacao-pedidos` |
| `test` | Só testes | `test/limites-de-valor` |
| `refactor` | Reorganização sem mudar comportamento | `refactor/regras-de-prazo` |
| `chore` | Configuração e ferramentas | `chore/configura-pytest` |

## 4. Testar e construir

Ao criar, mover ou renomear arquivos, siga a skill `nomenclatura`.

**Domínio e aplicação: o teste vem primeiro.**

1. Escreva o teste de uma situação, com o código dela no nome ou na descrição.
2. Execute e confirme que ele falha **pelo motivo esperado**, e não por erro de digitação ou importação.
3. Escreva o mínimo de código para ele passar.
4. Melhore o código com os testes passando.

**Entrada e infraestrutura:** o teste pode vir depois, mas entra no mesmo PR.

**Correções, em qualquer camada:** primeiro um teste que reproduz o erro.

Regras dos testes:

- Os testes obrigatórios nunca chamam a IA de verdade. Use uma IA simulada, inclusive uma que sempre tenta pagar.
- Os poucos **testes de conexão** com a IA real (arquitetura, seção 8.6) ficam separados e só são executados quando a tarefa muda essa conexão.
- A data de hoje é sempre fixa (AR-11).
- Os 30 casos de teste da Avaliação nunca são usados para ajustar o atendente (RE-04).
- Nada pode exigir serviço pago (RE-12).

**Commits:** pequenos, um assunto por vez, com os testes passando. Formato:

```text
<tipo>: <o que muda, no presente> (<códigos atendidos>)

feat: bloqueia reembolso fora do prazo (RN-01, RB-03)
```

Não inclua `Co-Authored-By` nem outra atribuição ao Claude em commits ou PRs.

## 5. Verificar antes do PR

Primeiro, confira se está tudo em commits e traga para a branch o que mudou na `main`, para verificar o código como ele ficará depois do merge:

```bash
git status --short
git fetch
git merge origin/main
```

Se houver conflito em uma regra ou decisão, pare e pergunte qual versão vale.

As três verificações são obrigatórias. **Se uma falhar, não abra o PR:** corrija e repita todas.

### 5.1 Testes automáticos

Execute **todos** os testes obrigatórios do projeto, não só os da tarefa:

```bash
uv run pytest
```

Se a tarefa mudou a conexão com a IA, execute também os testes de conexão.

### 5.2 Limites da arquitetura

O comando de 5.1 já inclui esta verificação, em `tests/arquitetura/`. Confirme que ela foi executada. Ela confere se:

- o domínio não importa outras camadas nem bibliotecas externas (AR-07);
- a aplicação não importa a infraestrutura (AR-08);
- um módulo só usa os casos de uso de outro (AR-09);
- as dependências entre módulos seguem o diagrama da seção 1.1 da arquitetura;
- só a composição liga a infraestrutura à aplicação (AR-14).

Se um limite mudar, a arquitetura e as tabelas de `tests/arquitetura/limites.py` mudam no mesmo PR. Não altere as tabelas só para o teste passar.

### 5.3 Revisão do próprio código

Releia a mudança inteira com `git diff origin/main...HEAD` e confira:

- [ ] Cada situação prometida no plano tem teste e comportamento iguais aos da especificação.
- [ ] Os limites exatos foram testados, como 7 e 8 dias.
- [ ] Cada camada alterada cumpre só o seu papel, conforme a tabela abaixo.
- [ ] O que vem da IA é tratado como não confiável (AR-05, AR-10).
- [ ] Em caso de falha, o dinheiro não sai.
- [ ] Os nomes de arquivos e pastas seguem a skill `nomenclatura`.
- [ ] Não há senha, dado pessoal, código morto ou mudança fora do plano.
- [ ] Os documentos continuam verdadeiros. O README fala só do produto e do objetivo, sem detalhes técnicos, e sua "Situação atual" está em dia.

**Papel de cada camada** (arquitetura, seção 8.1). Responda só sobre as camadas que a tarefa alterou. Um "não" precisa ser corrigido antes do PR.

| Camada | Pergunta | Sinal de problema |
| --- | --- | --- |
| **Entrada** (controlador) | Ela só recebe, confere o formato, chama um caso de uso e responde? | Compara prazo ou valor, ou acessa o banco |
| **Aplicação** (caso de uso) | Ela só coordena os passos e deixa a decisão para o domínio? | Tem um `if` com regra de negócio, como "mais de 7 dias", ou cita o nome de uma ferramenta |
| **Domínio** | Ele decide só com os dados que recebe? | Lê o relógio, busca dados, grava ou chama a IA |
| **Infraestrutura** | Ela só executa o que o contrato pede? | Decide se um pagamento pode sair, ou esconde uma falha em vez de informá-la |

Na dúvida sobre onde algo deve ficar, use as perguntas da seção 8.5 da arquitetura.

### Quando uma verificação não se aplica ou não existe

- **Mudança só de documentação:** 5.1 e 5.2 não se aplicam. Confira se os nomes seguem a skill `nomenclatura`, se os códigos citados existem, se os links funcionam e se os documentos não se contradizem.
- **Mudança com código, mas ferramenta ainda não configurada:** configurá-la vem antes, em uma tarefa `chore`. Não pule a verificação.
- **Experimento:** 5.1 e 5.2 não se aplicam. Registre a pergunta, como foi testado e a resposta.

Diga sempre o que foi executado, o que não se aplica e por quê. Nunca informe como feita uma verificação que não foi executada.

### Quando um teste falha

- Não apague, ignore nem afrouxe um teste para ele passar.
- Se o teste contradiz a especificação, corrija o teste e explique.
- Se a especificação parece errada, pare e pergunte.

## 6. Parar antes do PR

Apresente:

- o que mudou, em poucas linhas;
- o resultado de cada verificação da etapa 5;
- decisões tomadas durante o trabalho e pontos para revisar;
- o título do PR.

**Parada 2:** pergunte se pode enviar a branch e abrir o PR. Antes disso, não execute `git push`.

## 7. Abrir o PR

Envie a branch e abra o PR para a `main`:

```markdown
## O que muda

## Por que
Regras, decisões e situações atendidas.

## Como foi verificado
Resultado de cada verificação e o que não se aplica.

## Pontos para revisar
```

### Se a pessoa pedir mudanças no PR

1. Se o pedido muda uma regra ou o plano, confirme o entendimento antes de alterar.
2. Faça novos commits na mesma branch. Não reescreva os que já foram enviados.
3. Repita a etapa 5 inteira.
4. Envie os commits, atualize a descrição do PR se ela deixou de ser verdadeira e diga o que mudou.

O pedido de mudança já autoriza enviar esses commits ao mesmo PR.

### Merge

O merge é feito pela pessoa, no GitHub. Não faça o merge, a menos que ela peça para aquele PR.

## 8. Encerrar

Depois de confirmar que o PR foi aceito:

```bash
git switch main
git pull --ff-only
git branch -d <branch>
```

O `-d` se recusa a apagar commits que não estão na `main`. Isso também acontece quando o merge junta os commits em um só (*squash*). Nesse caso, confirme com `gh pr view` que o PR foi aceito e que não há commits posteriores a ele, e peça autorização antes de usar `-D`.

## Ensinar durante o caminho

Este projeto também serve para aprender. Em cada parada, explique em poucas linhas **um** conceito que a tarefa usou e por que ele importa. Quando couber, proponha um exercício curto ligado à mudança.
