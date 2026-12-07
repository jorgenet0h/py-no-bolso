import pytest

from app.agent import LimiteDeVoltas, corrigir
from app.config import MAX_VOLTAS
from app.llm import LLMError
from tests.exemplos import CODIGO_CERTO, CODIGO_ERRADO
from tests.fakes import FakeLLMClient, chamada


def rodar(llm, ctx, codigo):
    return list(corrigir(llm, ctx, codigo))


def test_sem_tool_call_responde_direto(ctx):
    llm = FakeLLMClient(roteiro=[["Olá, ", "tudo certo."]])
    eventos = rodar(llm, ctx, CODIGO_CERTO)
    assert [e.tipo for e in eventos] == ["texto", "texto", "fim"]
    assert eventos[-1].dados["voltas"] == 1
    assert ctx.execucoes == []


def test_com_tool_call_executa_devolve_e_responde(ctx):
    llm = FakeLLMClient(roteiro=[
        [chamada("rodar_testes", codigo=CODIGO_ERRADO, exercicio_id=ctx.exercicio_id)],
        ["Seu código subtrai; a tarefa pede somar."],
    ])
    eventos = rodar(llm, ctx, CODIGO_ERRADO)
    assert [e.tipo for e in eventos] == ["ferramenta", "texto", "fim"]
    assert eventos[0].dados["nome"] == "rodar_testes" and eventos[0].dados["ok"]
    assert eventos[-1].dados == {"voltas": 2, "passou": False, "resumo": "passou 0 de 2 testes"}
    # o resultado da tool foi devolvido ao modelo na 2ª volta
    ultima = llm.recebido_turnos[1][1][-1]
    assert ultima.papel == "ferramenta" and ultima.resultado["passaram"] == 0


def test_duas_ferramentas_em_sequencia(ctx):
    llm = FakeLLMClient(roteiro=[
        [chamada("rodar_testes", codigo=CODIGO_CERTO, exercicio_id=ctx.exercicio_id)],
        [chamada("buscar_historico", tema="loops")],
        ["Parabéns!"],
    ])
    eventos = rodar(llm, ctx, CODIGO_CERTO)
    assert [e.tipo for e in eventos] == ["ferramenta", "ferramenta", "texto", "fim"]
    assert eventos[-1].dados["passou"] is True and eventos[-1].dados["voltas"] == 3


def test_limite_de_voltas(ctx):
    pede = [chamada("buscar_historico", tema="loops")]
    llm = FakeLLMClient(roteiro=[list(pede) for _ in range(MAX_VOLTAS + 3)])
    gen = corrigir(llm, ctx, CODIGO_CERTO)
    with pytest.raises(LimiteDeVoltas) as e:
        list(gen)
    assert "5 voltas" in e.value.mensagem
    assert len(llm.recebido_turnos) == MAX_VOLTAS == 5


def test_ferramenta_desconhecida_nao_derruba(ctx):
    llm = FakeLLMClient(roteiro=[[chamada("apagar_tudo")], ["ok"]])
    eventos = rodar(llm, ctx, CODIGO_CERTO)
    assert eventos[0].dados["ok"] is False and eventos[-1].tipo == "fim"


def test_resposta_vazia_vira_erro_claro(ctx):
    llm = FakeLLMClient(roteiro=[[]])
    with pytest.raises(LLMError):
        rodar(llm, ctx, CODIGO_CERTO)


def test_resultado_final_usa_o_codigo_do_aluno_mesmo_se_modelo_rodar_outro(ctx):
    # modelo (enganado) roda um código certo, mas o aluno enviou o errado
    llm = FakeLLMClient(roteiro=[
        [chamada("rodar_testes", codigo=CODIGO_CERTO, exercicio_id=ctx.exercicio_id)], ["ok"]])
    eventos = rodar(llm, ctx, CODIGO_ERRADO)
    assert eventos[-1].dados["passou"] is False
