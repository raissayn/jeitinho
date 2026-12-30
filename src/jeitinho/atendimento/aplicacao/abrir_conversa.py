from jeitinho.atendimento.aplicacao.repositorio_conversas import RepositorioConversas
from jeitinho.atendimento.dominio.registro import Abertura, ModeloUsado
from jeitinho.atendimento.dominio.versao import INSTRUCOES, Instrucoes, Versao
from jeitinho.pedidos.aplicacao.consultar_loja import ConsultarLoja


class AbrirConversa:
    """Fixa o cliente e a versão, depois de Pedidos e Reembolsos prepararem a loja."""

    def __init__(
        self,
        loja: ConsultarLoja,
        conversas: RepositorioConversas,
        modelo: ModeloUsado,
        instrucoes: Instrucoes = INSTRUCOES,
    ) -> None:
        self._loja = loja
        self._conversas = conversas
        self._modelo = modelo
        self._instrucoes = instrucoes

    def executar(self, *, conversa_id: str, cliente_id: str, versao: str) -> None:
        escolhida = Versao(versao)
        hoje = self._loja.executar(conversa_id=conversa_id, cliente_id=cliente_id)
        abertura = Abertura(
            cliente_id=cliente_id,
            versao=escolhida,
            hoje=hoje,
            instrucao=self._instrucoes.da(escolhida, hoje=hoje),
            modelo=self._modelo,
        )
        self._conversas.abrir(conversa_id, abertura)
