# Jeitinho

Atendente de IA de uma loja fictícia que pode aprovar reembolsos. O projeto mede quais proteções impedem que ele seja enganado.

## Antes de mudar algo

- O projeto segue SDD: leia a especificação antes de escrever código.
- Fontes da verdade, nesta ordem: `docs/PRD.md`, `docs/arquitetura.md` e `docs/especificacoes/`.
- Siga a skill `workflow` em toda mudança e a skill `nomenclatura` ao criar ou renomear arquivos.

## Sempre

- Responda em português e explique o porquê das decisões: o projeto também serve para aprender.
- Custo zero: nada pode exigir serviço pago, inclusive o uso de IA (RE-12).
- Não inclua atribuição ao Claude em commits ou PRs.
- O README fala só do produto e do objetivo, sem detalhes técnicos.

## Comandos

```bash
uv sync                       # instala as dependências
docker compose up -d --wait   # liga o banco de dados, na porta 5433
uv run pytest                 # executa os testes e verifica os limites da arquitetura
```

Sem o banco ligado, os testes dele são pulados. Antes de um PR, nenhum teste pode ser pulado.
