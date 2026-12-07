"""Cliente falso (fake) para testes: nunca chama a API real.

O "roteiro" diz o que o modelo falso faz em cada volta. Cada volta é uma lista
de itens: `str` (texto) ou `ChamadaFerramenta` (pedido de tool).
"""
from app.llm import ChamadaFerramenta, LLMError


class FakeLLMClient:
    def __init__(self, nome_modelo="fake", roteiro=None, jsons=None):
        self.nome_modelo = nome_modelo
        self.roteiro = list(roteiro or [])  # uma lista por volta
        self.jsons = list(jsons or [])  # uma resposta por chamada de gerar_json
        self.recebido_json = []  # (system, prompt) de cada gerar_json
        self.recebido_turnos = []  # (system, mensagens) de cada volta

    def gerar_json(self, system, prompt, schema):
        self.recebido_json.append((system, prompt))
        item = self.jsons.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def turno(self, system, mensagens, ferramentas):
        self.recebido_turnos.append((system, list(mensagens)))
        if not self.roteiro:
            raise LLMError("fake sem roteiro")
        volta = self.roteiro.pop(0)
        if isinstance(volta, Exception):
            raise volta
        for item in volta:
            if isinstance(item, ChamadaFerramenta):
                yield "chamada", item
            else:
                yield "texto", item
        yield "bruto", None


def chamada(nome, **args):
    return ChamadaFerramenta(nome, args)
