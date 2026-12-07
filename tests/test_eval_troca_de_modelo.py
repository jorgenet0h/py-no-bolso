"""EVAL simples: "se eu trocar o modelo, o agente continua agindo igual?"

Conceito de eval (avaliação) do projeto final: em vez de olhar a conversa e
"achar" que está boa, escrevemos um teste automático que compara o COMPORTAMENTO
(que ferramenta foi executada e com quais argumentos) entre modelos diferentes.
Aqui os "modelos" são falsos e roteirizados (rápido, de graça, sem API). No
projeto final, o mesmo teste pode rodar com modelos reais e uma lista de casos.
O texto da explicação pode mudar de modelo para modelo; a AÇÃO não deve mudar.
"""
from app.agent import corrigir
from tests.exemplos import CODIGO_ERRADO
from tests.fakes import FakeLLMClient, chamada


def acao_executada(llm, ctx, codigo):
    eventos = list(corrigir(llm, ctx, codigo))
    return ctx.execucoes, [e.dados["nome"] for e in eventos if e.tipo == "ferramenta"]


def test_dois_modelos_pedindo_a_mesma_ferramenta_geram_a_mesma_acao(ctx, tmp_path):
    from app.db import Banco
    from app.ferramentas import Contexto

    ctx_b = Contexto(db=Banco(str(tmp_path / "b.db")), exercicio_id=ctx.exercicio_id, tema=ctx.tema, exercicio=ctx.exercicio)

    pedido = lambda: chamada("rodar_testes", codigo=CODIGO_ERRADO, exercicio_id=ctx.exercicio_id)
    modelo_a = FakeLLMClient("modelo-a", roteiro=[[pedido()], ["Dica curta do modelo A."]])
    modelo_b = FakeLLMClient("modelo-b", roteiro=[[pedido()], ["Uma explicação bem maior e diferente do modelo B, com mais palavras."]])

    assert acao_executada(modelo_a, ctx, CODIGO_ERRADO) == acao_executada(modelo_b, ctx_b, CODIGO_ERRADO)


def test_o_eval_detecta_um_modelo_que_age_diferente(ctx, tmp_path):
    from app.db import Banco
    from app.ferramentas import Contexto

    ctx_c = Contexto(db=Banco(str(tmp_path / "c.db")), exercicio_id=ctx.exercicio_id, tema=ctx.tema, exercicio=ctx.exercicio)
    bom = FakeLLMClient("bom", roteiro=[[chamada("rodar_testes", codigo=CODIGO_ERRADO, exercicio_id=1)], ["ok"]])
    ruim = FakeLLMClient("ruim", roteiro=[["Está errado, confie em mim."]])  # nem roda os testes
    assert acao_executada(bom, ctx, CODIGO_ERRADO) != acao_executada(ruim, ctx_c, CODIGO_ERRADO)
