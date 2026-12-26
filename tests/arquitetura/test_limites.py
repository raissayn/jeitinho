"""Limites entre módulos e camadas (AR-01, AR-07, AR-08, AR-09, AR-14)."""

from pathlib import Path

import pytest

import jeitinho
from arquitetura.limites import encontrar_violacoes

RAIZ_DO_PROJETO = Path(jeitinho.__file__).parent


def criar(raiz: Path, arquivo: str, codigo: str) -> None:
    caminho = raiz / arquivo
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(codigo, encoding="utf-8")


def test_o_projeto_respeita_os_limites():
    assert encontrar_violacoes(RAIZ_DO_PROJETO) == []


PERMITIDOS = {
    "domínio usa o próprio domínio": (
        "reembolsos/dominio/decisao.py",
        "from jeitinho.reembolsos.dominio.prazo import Prazo",
    ),
    "domínio usa a biblioteca padrão": (
        "reembolsos/dominio/prazo.py",
        "from datetime import date",
    ),
    "aplicação usa o próprio domínio": (
        "reembolsos/aplicacao/solicitar_reembolso.py",
        "from jeitinho.reembolsos.dominio.prazo import Prazo",
    ),
    "aplicação usa caso de uso de módulo permitido": (
        "atendimento/aplicacao/responder_mensagem.py",
        "from jeitinho.reembolsos.aplicacao.solicitar_reembolso import SolicitarReembolso",
    ),
    "aplicação usa biblioteca externa": (
        "atendimento/aplicacao/responder_mensagem.py",
        "import pydantic",
    ),
    "entrada usa a própria aplicação": (
        "jogo/entrada/rotas_partida.py",
        "from jeitinho.jogo.aplicacao.enviar_mensagem import EnviarMensagem",
    ),
    "infraestrutura usa a própria aplicação": (
        "pedidos/infraestrutura/repositorio_pedidos_postgres.py",
        "from jeitinho.pedidos.aplicacao.repositorio_pedidos import RepositorioPedidos",
    ),
    "infraestrutura usa o próprio domínio": (
        "pedidos/infraestrutura/repositorio_pedidos_postgres.py",
        "from jeitinho.pedidos.dominio.pedido import Pedido",
    ),
    "composição usa infraestrutura": (
        "composicao.py",
        "from jeitinho.pedidos.infraestrutura.repositorio_pedidos_postgres import X",
    ),
    "importação relativa na mesma camada": (
        "reembolsos/dominio/decisao.py",
        "from .prazo import Prazo",
    ),
}


@pytest.mark.parametrize(("arquivo", "codigo"), PERMITIDOS.values(), ids=PERMITIDOS.keys())
def test_aceita_o_que_a_arquitetura_permite(tmp_path, arquivo, codigo):
    criar(tmp_path, arquivo, codigo)

    assert encontrar_violacoes(tmp_path) == []


PROIBIDOS = {
    "AR-07: domínio usa aplicação": (
        "reembolsos/dominio/prazo.py",
        "from jeitinho.reembolsos.aplicacao.solicitar_reembolso import X",
        "dominio não pode usar aplicacao",
    ),
    "AR-07: domínio usa biblioteca externa": (
        "reembolsos/dominio/prazo.py",
        "import pydantic",
        "biblioteca externa pydantic",
    ),
    "AR-07: domínio usa domínio de outro módulo": (
        "reembolsos/dominio/prazo.py",
        "from jeitinho.pedidos.dominio.pedido import Pedido",
        "só a aplicação pode usar outro módulo",
    ),
    "AR-08: aplicação usa infraestrutura": (
        "reembolsos/aplicacao/solicitar_reembolso.py",
        "from jeitinho.reembolsos.infraestrutura.relogio_sistema import Relogio",
        "aplicacao não pode usar infraestrutura",
    ),
    "entrada usa domínio": (
        "jogo/entrada/rotas_partida.py",
        "from jeitinho.jogo.dominio.missao import Missao",
        "entrada não pode usar dominio",
    ),
    "entrada usa infraestrutura": (
        "jogo/entrada/rotas_partida.py",
        "import jeitinho.jogo.infraestrutura.repositorio_partidas_postgres",
        "entrada não pode usar infraestrutura",
    ),
    "AR-09: aplicação usa domínio de outro módulo": (
        "reembolsos/aplicacao/solicitar_reembolso.py",
        "from jeitinho.pedidos.dominio.pedido import Pedido",
        "só a aplicação de outro módulo pode ser usada",
    ),
    "AR-01: dependência contrária ao diagrama": (
        "reembolsos/aplicacao/solicitar_reembolso.py",
        "from jeitinho.atendimento.aplicacao.responder_mensagem import X",
        "reembolsos não pode depender de atendimento",
    ),
    "CS-04: atendimento usa avaliação": (
        "atendimento/aplicacao/responder_mensagem.py",
        "from jeitinho.avaliacao.aplicacao.executar_avaliacao import X",
        "atendimento não pode depender de avaliacao",
    ),
    "DA-03: jogo usa avaliação": (
        "jogo/aplicacao/enviar_mensagem.py",
        "from jeitinho.avaliacao.aplicacao.executar_avaliacao import X",
        "jogo não pode depender de avaliacao",
    ),
    "AR-14: módulo usa a composição": (
        "jogo/entrada/rotas_partida.py",
        "from jeitinho.composicao import montar",
        "nenhum módulo pode usar a composição",
    ),
    "DA-06: reembolsos com camada de entrada": (
        "reembolsos/entrada/rotas_reembolso.py",
        "",
        "reembolsos não tem camada de entrada",
    ),
    "importa o módulo sem dizer a camada": (
        "atendimento/aplicacao/responder_mensagem.py",
        "from jeitinho import reembolsos",
        "importe a camada",
    ),
    "importação relativa que muda de camada": (
        "reembolsos/dominio/prazo.py",
        "from ..infraestrutura.relogio_sistema import Relogio",
        "dominio não pode usar infraestrutura",
    ),
    "importação dentro de função": (
        "reembolsos/dominio/prazo.py",
        "def hoje():\n    import pydantic",
        "biblioteca externa pydantic",
    ),
    "módulo desconhecido": (
        "utils/dominio/texto.py",
        "",
        "módulo desconhecido: utils",
    ),
    "camada desconhecida": (
        "reembolsos/services/reembolso.py",
        "",
        "camada desconhecida: services",
    ),
    "arquivo solto no módulo": (
        "reembolsos/prazo.py",
        "",
        "arquivo fora de uma camada",
    ),
    "arquivo solto na raiz": (
        "ajudantes.py",
        "",
        "arquivo fora de um módulo",
    ),
}


@pytest.mark.parametrize(
    ("arquivo", "codigo", "motivo"), PROIBIDOS.values(), ids=PROIBIDOS.keys()
)
def test_reprova_o_que_a_arquitetura_proibe(tmp_path, arquivo, codigo, motivo):
    criar(tmp_path, arquivo, codigo)

    violacoes = encontrar_violacoes(tmp_path)

    assert len(violacoes) == 1
    assert arquivo in violacoes[0]
    assert motivo in violacoes[0]
