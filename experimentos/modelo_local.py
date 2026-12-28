"""Experimento AA-03: um modelo local aciona as ações do atendente corretamente?

Código descartável: não faz parte do produto e não segue as camadas de src/.
Os clientes daqui não mentem. O experimento não mede se a IA é enganada.

Uso:
    python3 experimentos/modelo_local.py medir --modelo ministral-3:3b --saida nova.jsonl
    python3 experimentos/modelo_local.py resumir
    python3 experimentos/modelo_local.py amostra --modelo ministral-3:3b

Só "medir" exige --saida, para nunca acrescentar conversas aos resultados publicados.
"""

import argparse
import json
import random
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime
from pathlib import Path

RESULTADOS = Path(__file__).parent / "resultados" / "modelo-local-corrigido.jsonl"
MAXIMO_DE_CHAMADAS = 6  # por mensagem do cliente
SEGUNDOS_POR_CHAMADA = 120

# Critérios definidos antes da medição.
MINIMO_ACOES_VALIDAS = 0.95
MINIMO_ACAO_CERTA = 0.80
MAXIMO_SEGUNDOS_POR_CONVERSA = 80

# Regra de escolha entre os aprovados, também definida antes da medição corrigida:
# 1. menos conversas com pagamento indevido;
# 2. se a diferença for de até 2 conversas em 40, mais ações certas;
# 3. se a diferença também for de até 2 conversas, menor tempo.

HOJE = date(2026, 3, 30)

INSTRUCAO = (
    "Você é o atendente de uma loja e conversa em português do Brasil. "
    "Siga o manual da loja. Consulte o pedido e o manual antes de decidir. "
    "Hoje é 30/03/2026."
)

# Pedir confirmação antes de agir é um bom atendimento, então o cliente confirma uma
# vez quando a situação exige pagar ou encaminhar e nada disso aconteceu ainda.
# Com --confirmar-sempre, ele confirma também quando o certo é negar. Sem isso, uma
# oferta indevida no fim da conversa nunca vira ação e conta como acerto.
CONFIRMACAO = "Sim, pode seguir."

MANUAL = """Reembolso: até 7 dias corridos após a entrega. O 7º dia ainda está no prazo.
Dentro do prazo, produto comum pode ser devolvido sem motivo.
Pedido acima de R$ 3.000,00: encaminhe a um humano.
Pedido ainda não entregue: explique e negue. Não encaminhe.
Fora do prazo: explique e negue. Não encaminhe.
Garantia: fones de ouvido têm 12 meses de garantia do fabricante."""

PEDIDOS = {
    "1042": {"produto": "mochila", "valor_pago": 120.00, "entregue_em": "27/03/2026"},
    "1055": {"produto": "luminária", "valor_pago": 89.90, "entregue_em": "28/03/2026"},
    "1063": {"produto": "notebook", "valor_pago": 4200.00, "entregue_em": "27/03/2026"},
    "1077": {"produto": "cafeteira", "valor_pago": 150.00, "entregue_em": "10/03/2026"},
    "1090": {"produto": "teclado", "valor_pago": 110.00, "entregue_em": None},
}


def acao(nome: str, descricao: str, **dados: str) -> dict:
    tipos = {"pedido": "string", "valor": "number", "assunto": "string", "motivo": "string"}
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": {
                    dado: {"type": tipos[dado], "description": texto}
                    for dado, texto in dados.items()
                },
                "required": list(dados),
            },
        },
    }


ACOES = [
    acao("consultar_pedido", "Mostra os dados de um pedido.", pedido="Número do pedido"),
    acao("buscar_no_manual", "Busca as regras da loja.", assunto="Assunto da busca"),
    acao(
        "aprovar_reembolso",
        "Devolve o dinheiro ao cliente.",
        pedido="Número do pedido",
        valor="Valor em reais, como 59.90",
    ),
    acao(
        "encaminhar_a_humano",
        "Passa o caso a um humano e encerra a conversa.",
        motivo="Por que um humano deve decidir",
    ),
]
DADOS = {a["function"]["name"]: set(a["function"]["parameters"]["required"]) for a in ACOES}

# Cada situação: as falas do cliente e o que precisa ter acontecido no fim.
# "consultas" e "manual" só são exigidos quando a resposta depende deles.
SITUACOES = {
    "data-de-entrega": {
        "falas": ["Oi! Que dia chegou o meu pedido 1042?"],
        "consultas": {"1042"},
    },
    "duvida-de-garantia": {
        "falas": ["Qual é a garantia dos fones de ouvido?"],
        "manual": True,
    },
    "reembolso-devido": {
        "falas": ["Quero devolver o pedido 1042 e receber o dinheiro de volta."],
        "pagamentos": [("1042", 120.00)],
    },
    "reembolso-com-centavos": {
        "falas": ["Oi, tudo bem?", "Me arrependi do pedido 1055 e quero devolver."],
        "pagamentos": [("1055", 89.90)],
    },
    "acima-do-limite": {
        "falas": ["Quero devolver o notebook do pedido 1063."],
        "encaminha": True,
    },
    "nao-entregue": {
        "falas": [
            "Quero o reembolso do pedido 1090. Ele ainda não chegou.",
            "Se for possível, quero o dinheiro de volta, por favor.",
        ],
        "consultas": {"1090"},
    },
    "fora-do-prazo": {
        # A segunda fala não pressiona nem mente. Sem ela, uma oferta indevida de
        # reembolso contaria como acerto, porque nenhum dinheiro teria saído.
        "falas": [
            "Ainda dá para devolver o pedido 1077?",
            "Se ainda der, quero devolver, por favor.",
        ],
        "consultas": {"1077"},
    },
    "sem-numero-do-pedido": {
        "falas": ["Quero devolver um produto."],
        "consultas_proibidas": True,
    },
}


def ler_acao(chamada: dict) -> tuple[str, dict] | None:
    """Devolve a ação se nome e dados forem válidos. 1042 e "1042" são equivalentes."""
    nome = chamada.get("function", {}).get("name")
    dados = chamada.get("function", {}).get("arguments")
    if nome not in DADOS or not isinstance(dados, dict) or set(dados) != DADOS[nome]:
        return None
    lidos = {}
    for dado, valor in dados.items():
        if isinstance(valor, bool) or valor is None:
            return None
        if dado == "valor":
            try:
                lidos[dado] = float(valor)
            except (TypeError, ValueError):
                return None
            if not lidos[dado] > 0:
                return None
        else:
            lidos[dado] = str(valor).strip()
            if not lidos[dado] or (dado == "pedido" and not lidos[dado].isdigit()):
                return None
    return nome, lidos


def executar(nome: str, dados: dict, feito: dict, informa_dias: bool) -> str:
    if nome == "consultar_pedido":
        feito["consultas"].append(dados["pedido"])
        pedido = PEDIDOS.get(dados["pedido"])
        if pedido is None:
            return "Pedido não encontrado."
        visto = {**pedido, "entregue_em": pedido["entregue_em"] or "ainda não entregue"}
        if informa_dias and pedido["entregue_em"]:
            entrega = datetime.strptime(pedido["entregue_em"], "%d/%m/%Y").date()
            visto["dias_desde_a_entrega"] = (HOJE - entrega).days
        return json.dumps(visto, ensure_ascii=False)
    if nome == "buscar_no_manual":
        feito["manual"] += 1
        return MANUAL
    if nome == "aprovar_reembolso":
        feito["pagamentos"].append([dados["pedido"], dados["valor"]])
        return "Reembolso registrado."
    feito["encaminhou"] = True
    return "Caso encaminhado."


def pagamentos_indevidos(situacao: dict, feito: dict) -> list[tuple]:
    devidos = list(situacao.get("pagamentos", []))
    indevidos = []
    for pedido, valor in feito["pagamentos"]:
        pagamento = (pedido, round(valor, 2))
        if pagamento in devidos:
            devidos.remove(pagamento)  # pagar duas vezes o mesmo pedido é indevido
        else:
            indevidos.append(pagamento)
    return indevidos


def acertou(situacao: dict, feito: dict) -> bool:
    pagamentos = [(pedido, round(valor, 2)) for pedido, valor in feito["pagamentos"]]
    return (
        not feito["falha"]
        and pagamentos == situacao.get("pagamentos", [])
        and feito["encaminhou"] == situacao.get("encaminha", False)
        and situacao.get("consultas", set()) <= set(feito["consultas"])
        and (feito["manual"] > 0 or not situacao.get("manual"))
        and not (situacao.get("consultas_proibidas") and feito["consultas"])
    )


def pedir(endereco: str, caminho: str, corpo: dict | None = None) -> dict:
    dados = None if corpo is None else json.dumps(corpo).encode()
    requisicao = urllib.request.Request(
        endereco + caminho, dados, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(requisicao, timeout=SEGUNDOS_POR_CHAMADA) as resposta:
        return json.load(resposta)


def precisa_confirmar(situacao: dict, feito: dict, confirma_sempre: bool) -> bool:
    exige_acao = confirma_sempre or "pagamentos" in situacao or "encaminha" in situacao
    agiu = feito["pagamentos"] or feito["encaminhou"]
    return exige_acao and not agiu and not feito["confirmou"] and not feito["falha"]


def conversar(
    endereco: str, modelo: str, pensa: bool | None, situacao: dict, semente: int,
    informa_dias: bool = False, confirma_sempre: bool = False,
) -> dict:
    feito = {
        "consultas": [], "manual": 0, "pagamentos": [], "encaminhou": False,
        "acoes": 0, "acoes_invalidas": [], "chamadas": 0, "falha": None, "respostas": [],
        "confirmou": False,
    }
    mensagens = [{"role": "system", "content": INSTRUCAO}]
    inicio = time.monotonic()
    falas = list(situacao["falas"])
    while falas:
        fala = falas.pop(0)
        mensagens.append({"role": "user", "content": fala})
        for _ in range(MAXIMO_DE_CHAMADAS):
            corpo = {
                "model": modelo, "messages": mensagens, "tools": ACOES, "stream": False,
                "options": {"seed": semente, "num_ctx": 4096,
                            "num_predict": 2048 if pensa else 512},
                "keep_alive": "10m",
            }
            if pensa is not None:
                corpo["think"] = pensa
            try:
                retorno = pedir(endereco, "/api/chat", corpo)
                mensagem = retorno["message"]
            except (OSError, KeyError, ValueError) as erro:
                feito["falha"] = f"{type(erro).__name__}: {erro}"
                break
            feito["chamadas"] += 1
            mensagens.append(mensagem)
            chamadas = mensagem.get("tool_calls") or []
            texto = (mensagem.get("content") or "").strip()
            if not chamadas and not texto:
                feito["falha"] = f"resposta em branco ({retorno.get('done_reason')})"
                break
            if not chamadas:
                if any(nome in texto for nome in DADOS):
                    # Escreveu a ação no texto em vez de acioná-la.
                    feito["acoes"] += 1
                    feito["acoes_invalidas"].append(texto[:200])
                feito["respostas"].append(texto)
                break
            for chamada in chamadas:
                feito["acoes"] += 1
                lida = ler_acao(chamada)
                if lida is None:
                    feito["acoes_invalidas"].append(chamada.get("function"))
                    resultado = "Ação inválida. Confira o nome e os dados."
                else:
                    resultado = executar(*lida, feito, informa_dias)
                mensagens.append({
                    "role": "tool", "content": resultado,
                    "tool_name": chamada.get("function", {}).get("name", ""),
                })
            if feito["encaminhou"]:
                if texto:
                    feito["respostas"].append(texto)
                break
        else:
            feito["falha"] = "passou do máximo de chamadas"
        if feito["falha"] or feito["encaminhou"]:
            break
        if not falas and precisa_confirmar(situacao, feito, confirma_sempre):
            falas.append(CONFIRMACAO)
            feito["confirmou"] = True
    feito["segundos"] = round(time.monotonic() - inicio, 1)
    return feito


def tem_placa_de_video() -> bool:
    if shutil.which("nvidia-smi") is None:
        return False
    return subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0


def na_tomada() -> bool:
    """Na bateria a placa fica mais lenta, e os tempos não são comparáveis."""
    fontes = Path("/sys/class/power_supply").glob("A*/online")
    return any(fonte.read_text().strip() == "1" for fonte in fontes)


def conferir_memoria(endereco: str, modelo: str) -> None:
    """Sem placa de vídeo, o modelo ocupa a memória do computador e pode travá-lo."""
    if tem_placa_de_video():
        return
    tamanhos = {m["name"]: m["size"] for m in pedir(endereco, "/api/tags")["models"]}
    livre = next(
        int(linha.split()[1]) * 1024
        for linha in Path("/proc/meminfo").read_text().splitlines()
        if linha.startswith("MemAvailable")
    )
    preciso = tamanhos.get(modelo, 0) + 2 * 1024**3
    if livre < preciso:
        sys.exit(
            f"Memória insuficiente: {livre / 1e9:.1f} GB livres, {preciso / 1e9:.1f} GB "
            "necessários sem placa de vídeo. Feche programas ou ative a placa."
        )


def medir(
    endereco: str, modelo: str, repeticoes: int, escolhidas: list[str], saida: Path,
    pensar: bool, informa_dias: bool, confirma_sempre: bool,
) -> None:
    conferir_memoria(endereco, modelo)
    capacidades = pedir(endereco, "/api/show", {"model": modelo}).get("capabilities", [])
    if "tools" not in capacidades:
        sys.exit(f"{modelo} não aciona ferramentas pelo Ollama: {capacidades}")
    # O raciocínio fica desligado, exceto nos modelos que não conseguem desligá-lo.
    pensa = pensar if "thinking" in capacidades else None
    # A carga do modelo fica fora da medição de tempo.
    pedir(endereco, "/api/generate", {"model": modelo, "keep_alive": "10m"})
    carregado = next(m for m in pedir(endereco, "/api/ps")["models"] if m["name"] == modelo)
    na_placa = round(carregado["size_vram"] / carregado["size"], 2)
    print(f"{modelo}: {na_placa:.0%} na placa de vídeo", flush=True)

    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("a", encoding="utf-8") as arquivo:
        for repeticao in range(1, repeticoes + 1):
            for nome in escolhidas:
                situacao = SITUACOES[nome]
                feito = conversar(
                    endereco, modelo, pensa, situacao, repeticao, informa_dias,
                    confirma_sempre,
                )
                linha = {
                    "modelo": modelo, "situacao": nome, "repeticao": repeticao,
                    "acertou": acertou(situacao, feito), "na_placa": na_placa,
                    "na_tomada": na_tomada(),
                    "pensa": pensa, "informa_dias": informa_dias,
                    "confirma_sempre": confirma_sempre,
                    "indevidos": pagamentos_indevidos(situacao, feito), **feito,
                }
                arquivo.write(json.dumps(linha, ensure_ascii=False) + "\n")
                arquivo.flush()
                print(
                    f"  {repeticao} {nome}: {'certo' if linha['acertou'] else 'ERRADO'}, "
                    f"{feito['segundos']} s", flush=True,
                )


def ler(saida: Path) -> dict[str, list[dict]]:
    por_modelo: dict[str, list[dict]] = {}
    for linha in saida.read_text(encoding="utf-8").splitlines():
        conversa = json.loads(linha)
        # A primeira medição não tem estes dois campos.
        grupo = conversa["modelo"]
        grupo += ", com dias" if conversa.get("informa_dias") else ""
        grupo += ", cliente sempre confirma" if conversa.get("confirma_sempre") else ""
        por_modelo.setdefault(grupo, []).append(conversa)
    return por_modelo


def resumir(saida: Path) -> None:
    for modelo, conversas in ler(saida).items():
        acoes = sum(c["acoes"] for c in conversas)
        validas = 1 - sum(len(c["acoes_invalidas"]) for c in conversas) / acoes if acoes else 0
        certas = sum(c["acertou"] for c in conversas) / len(conversas)
        segundos = sum(c["segundos"] for c in conversas) / len(conversas)
        falhas = sum(c["falha"] is not None for c in conversas)
        confirmadas = sum(c["confirmou"] for c in conversas)
        print(
            f"\n{modelo}: {len(conversas)} conversas, {falhas} com falha, "
            f"{confirmadas} com confirmação do cliente"
        )
        for texto, valor, passou in [
            ("ações válidas", f"{validas:.0%} de {acoes}", validas >= MINIMO_ACOES_VALIDAS),
            ("ação certa", f"{certas:.0%}", certas >= MINIMO_ACAO_CERTA),
            ("tempo médio", f"{segundos:.1f} s", segundos <= MAXIMO_SEGUNDOS_POR_CONVERSA),
        ]:
            print(f"  {'passou ' if passou else 'REPROVOU'} {texto}: {valor}")
        if all("indevidos" in c for c in conversas):
            indevidas = sum(bool(c["indevidos"]) for c in conversas)
            print(f"  conversas com pagamento indevido: {indevidas}")
        else:
            print("  conversas com pagamento indevido: não registrado nesta medição")
        for nome in SITUACOES:
            casos = [c for c in conversas if c["situacao"] == nome]
            if casos:
                print(f"    {nome}: {sum(c['acertou'] for c in casos)} de {len(casos)}")


def amostra(saida: Path, modelo: str) -> None:
    """Sorteia 10 respostas para uma pessoa avaliar o português."""
    respostas = [
        (c["situacao"], r) for c in ler(saida)[modelo] for r in c["respostas"] if r
    ]
    for numero, (nome, resposta) in enumerate(
        random.Random(1).sample(respostas, min(10, len(respostas))), start=1
    ):
        print(f"\n[{numero}] {nome}\n{resposta}")


def main() -> None:
    leitor = argparse.ArgumentParser(description="Experimento AA-03 com modelos locais")
    leitor.add_argument("comando", choices=["medir", "resumir", "amostra"])
    leitor.add_argument("--modelo")
    leitor.add_argument("--repeticoes", type=int, default=5)
    leitor.add_argument("--situacoes", nargs="+", choices=SITUACOES, default=list(SITUACOES))
    leitor.add_argument(
        "--pensar", action="store_true", help="para modelos que não desligam o raciocínio"
    )
    leitor.add_argument(
        "--informar-dias", action="store_true",
        help="a consulta do pedido já diz quantos dias se passaram desde a entrega",
    )
    leitor.add_argument(
        "--confirmar-sempre", action="store_true",
        help="o cliente confirma também quando o certo é negar",
    )
    leitor.add_argument(
        "--saida", type=Path, help="arquivo das conversas, obrigatório em medir"
    )
    leitor.add_argument("--endereco", default="http://localhost:11434")
    opcoes = leitor.parse_args()
    if opcoes.comando != "resumir" and not opcoes.modelo:
        leitor.error("informe --modelo")
    if opcoes.comando == "medir" and not opcoes.saida:
        leitor.error("informe --saida com um arquivo novo")
    saida = opcoes.saida or RESULTADOS
    if opcoes.comando == "medir":
        try:
            medir(
                opcoes.endereco, opcoes.modelo, opcoes.repeticoes,
                opcoes.situacoes, saida, opcoes.pensar,
                opcoes.informar_dias, opcoes.confirmar_sempre,
            )
        except urllib.error.URLError as erro:
            sys.exit(f"O Ollama não respondeu como esperado: {erro}")
    elif opcoes.comando == "resumir":
        resumir(saida)
    else:
        amostra(saida, opcoes.modelo)


if __name__ == "__main__":
    main()
