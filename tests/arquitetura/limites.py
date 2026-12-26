"""Verifica se o código respeita os módulos e as camadas de docs/arquitetura.md.

Lê as importações de cada arquivo, sem executá-lo. Se a arquitetura mudar, as
tabelas abaixo mudam junto.
"""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

PACOTE = "jeitinho"
COMPOSICAO = "composicao"

# Seção 1.1: de quais módulos cada módulo pode depender.
DEPENDENCIAS = {
    "pedidos": set(),
    "reembolsos": {"pedidos"},
    "atendimento": {"pedidos", "reembolsos"},
    "avaliacao": {"pedidos", "reembolsos", "atendimento"},
    "jogo": {"pedidos", "reembolsos", "atendimento"},
}

# Seção 8.2: o que cada camada pode usar dentro do próprio módulo.
CAMADAS = {
    "dominio": {"dominio"},
    "aplicacao": {"aplicacao", "dominio"},
    "entrada": {"entrada", "aplicacao"},
    "infraestrutura": {"infraestrutura", "aplicacao", "dominio"},
}

# DA-06: só estes módulos são acionados de fora.
MODULOS_COM_ENTRADA = {"avaliacao", "jogo"}


def encontrar_violacoes(raiz: Path) -> list[str]:
    violacoes = []
    for arquivo in sorted(raiz.rglob("*.py")):
        caminho = arquivo.relative_to(raiz)
        motivos = dict.fromkeys(_motivos(arquivo, caminho))
        violacoes += [f"{caminho.as_posix()}: {motivo}" for motivo in motivos]
    return violacoes


def _motivos(arquivo: Path, caminho: Path) -> Iterator[str]:
    if caminho.as_posix() in {"__init__.py", f"{COMPOSICAO}.py"}:
        return

    problema = _problema_de_lugar(caminho)
    if problema:
        yield problema
        return

    modulo, camada = caminho.parts[:2]
    for importado in _importacoes(arquivo, caminho):
        motivo = _problema_de_importacao(modulo, camada, importado)
        if motivo:
            yield motivo


def _problema_de_lugar(caminho: Path) -> str | None:
    partes = caminho.parts
    if len(partes) == 1:
        return "arquivo fora de um módulo"
    if partes[0] not in DEPENDENCIAS:
        return f"módulo desconhecido: {partes[0]}"
    if len(partes) == 2:
        return "arquivo fora de uma camada"
    if partes[1] not in CAMADAS:
        return f"camada desconhecida: {partes[1]}"
    if partes[1] == "entrada" and partes[0] not in MODULOS_COM_ENTRADA:
        return f"{partes[0]} não tem camada de entrada"
    return None


def _importacoes(arquivo: Path, caminho: Path) -> Iterator[list[str]]:
    pasta = [PACOTE, *caminho.parent.parts]
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            for nome in no.names:
                yield nome.name.split(".")
        elif isinstance(no, ast.ImportFrom):
            # "from ..x" sobe uma pasta para cada ponto além do primeiro.
            origem = pasta[: len(pasta) - no.level + 1] if no.level else []
            origem += no.module.split(".") if no.module else []
            for nome in no.names:
                yield [*origem, nome.name]


def _problema_de_importacao(modulo: str, camada: str, importado: list[str]) -> str | None:
    if importado[0] != PACOTE:
        externa = importado[0] not in sys.stdlib_module_names
        if camada == "dominio" and externa:
            return f"dominio não pode usar a biblioteca externa {importado[0]}"
        return None

    if importado[1:2] == [COMPOSICAO]:
        return "nenhum módulo pode usar a composição"
    if len(importado) < 3 or importado[2] not in CAMADAS:
        return f"importe a camada de que precisa, e não {'.'.join(importado)}"

    outro_modulo, outra_camada = importado[1:3]
    if outro_modulo == modulo:
        if outra_camada not in CAMADAS[camada]:
            return f"{camada} não pode usar {outra_camada}"
        return None

    if camada != "aplicacao":
        return "só a aplicação pode usar outro módulo"
    if outro_modulo not in DEPENDENCIAS[modulo]:
        return f"{modulo} não pode depender de {outro_modulo}"
    if outra_camada != "aplicacao":
        return "só a aplicação de outro módulo pode ser usada"
    return None
