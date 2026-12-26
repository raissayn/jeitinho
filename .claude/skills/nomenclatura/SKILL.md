---
name: nomenclatura
description: Padrão de nomes de arquivos e pastas do projeto Jeitinho. Use sempre que for criar, mover, renomear ou revisar um arquivo ou uma pasta deste repositório, inclusive código, testes, documentos e especificações, mesmo que a pessoa não peça um padrão.
---

# Nomenclatura do Jeitinho

O nome de um arquivo deve dizer o que ele contém. O caminho deve dizer a que módulo e camada ele pertence.

## Regras gerais

1. **Português**, em minúsculas, sem acento, cedilha ou espaço.
2. **O nome descreve o conteúdo.** Não use nomes vagos (`utils`, `helpers`, `comum`, `geral`, `coisas`) nem de versão (`novo`, `final`, `v2`). O histórico fica no Git.
3. **Um conceito, um nome.** Use os termos do PRD e do vocabulário da arquitetura (seção 4). Se o termo é "solicitação", não crie "requisição".
4. **Sem repetir o caminho.** Em `reembolsos/dominio/`, use `prazo.py`, e não `reembolsos_dominio_prazo.py`.
5. **Sem abreviar**, exceto siglas conhecidas, como `ia` e `api`.
6. **Um assunto por arquivo.** Se o nome precisa de "e", provavelmente são dois arquivos.

## Separador

| Onde | Separador | Exemplo |
| --- | --- | --- |
| Python, arquivos e pastas | `_` | `solicitar_reembolso.py` |
| Todo o resto | `-` | `como-funciona.md` |

Python não importa do jeito normal um arquivo com hífen no nome.

## Padrão por tipo

| Tipo | Padrão | Exemplo |
| --- | --- | --- |
| **Documento** | Assunto | `docs/arquitetura.md` |
| **Especificação** | Nome do módulo | `docs/especificacoes/reembolsos.md` |
| **Skill** | Assunto da skill | `.claude/skills/nomenclatura/SKILL.md` |
| **Pasta de módulo** | Nome do módulo na arquitetura | `src/jeitinho/reembolsos/` |
| **Pasta de camada** | `entrada`, `aplicacao`, `dominio` ou `infraestrutura` | `reembolsos/dominio/` |
| **Domínio** | Substantivo: o conceito | `dominio/prazo.py` |
| **Caso de uso** | Verbo no infinitivo e objeto: a ação | `aplicacao/solicitar_reembolso.py` |
| **Contrato** | O que a aplicação precisa, sem citar ferramenta | `aplicacao/repositorio_reembolsos.py` |
| **Infraestrutura** | Nome do contrato e da ferramenta | `infraestrutura/repositorio_reembolsos_postgres.py` |
| **Entrada** | `rotas_` ou `comando_` e o assunto | `entrada/rotas_partida.py` |
| **Teste** | `test_` e o nome do arquivo testado, na mesma divisão de pastas | `tests/reembolsos/dominio/test_prazo.py` |
| **Teste do projeto todo** | `test_` e o que verifica, em uma pasta com o assunto | `tests/arquitetura/test_limites.py` |
| **Composição** | Nome único, na raiz do pacote | `src/jeitinho/composicao.py` |

O prefixo `test_` fica em inglês porque é assim que o pytest encontra os testes.

O nome revela a camada: um **conceito** é domínio, uma **ação** é aplicação e uma **ferramenta** é infraestrutura. Se for difícil nomear, o arquivo pode estar na camada errada ou ter mais de um assunto.

## Exceções

Mantenha os nomes exigidos por ferramentas ou por convenção, como `README.md`, `PRD.md`, `SKILL.md`, `CLAUDE.md`, `Dockerfile`, `pyproject.toml`, `conftest.py`, `__init__.py` e arquivos iniciados por ponto. Pastas exigidas por ferramentas também ficam como são: `docs`, `src`, `tests`, `.claude/skills` e `.github/workflows`.

## Ao criar um arquivo

1. Escolha o módulo e depois a camada.
2. Encontre o padrão na tabela.
3. Confira se já existe um arquivo sobre o mesmo assunto.
4. Se nenhum padrão servir, proponha um à pessoa e, se ela aceitar, acrescente-o a esta skill.

## Ao renomear

Use `git mv` e atualize as referências em código, testes e documentos no mesmo commit. Confirme com uma busca pelo nome antigo. Renomear arquivos que a tarefa não envolve exige uma tarefa própria.

## Conferir

Lista nomes com maiúscula, acento ou espaço, fora as exceções:

```bash
git -c core.quotepath=false ls-files --cached --others --exclude-standard | LC_ALL=C grep -E '[^a-z0-9_./-]' | grep -vE '(^|/)(README|PRD|SKILL|CLAUDE)\.md$|(^|/)Dockerfile$'
```

Sem resultado, está certo. O comando não avalia clareza, vocabulário nem separador: isso exige leitura.

## Fora desta skill

Nomes de classes, funções e variáveis. Os arquivos dos casos de teste terão o padrão definido na especificação de Avaliação.
