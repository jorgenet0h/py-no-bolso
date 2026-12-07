import json

import pytest
from fastapi.testclient import TestClient

from app.llm import LLMError
from app.main import create_app
from tests.exemplos import CODIGO_CERTO, CODIGO_ERRADO, EXERCICIO_JSON
from tests.fakes import FakeLLMClient, chamada


def montar(tmp_path, llm):
    return TestClient(create_app(llm_factory=lambda: llm, db_path=str(tmp_path / "api.db")))


def parse_sse(texto):
    eventos = []
    for bloco in texto.strip().split("\n\n"):
        linhas = bloco.splitlines()
        eventos.append((linhas[0].removeprefix("event: "), json.loads(linhas[1].removeprefix("data: "))))
    return eventos


def criar(client):
    r = client.post("/api/exercicios", json={"tema": "somas", "dificuldade": "facil"})
    assert r.status_code == 200
    return r.json()


def test_criar_exercicio_nao_mostra_a_solucao(tmp_path):
    c = montar(tmp_path, FakeLLMClient(jsons=[EXERCICIO_JSON]))
    ex = criar(c)
    assert ex["id"] == 1 and len(ex["blocos"]) == 3 and "solucao" not in ex
    assert c.get("/api/exercicios/1").json()["titulo"] == ex["titulo"]
    assert c.get("/api/exercicios/99").status_code == 404


def test_tema_ou_dificuldade_invalidos(tmp_path):
    c = montar(tmp_path, FakeLLMClient())
    for corpo in [{"tema": "x", "dificuldade": "facil"}, {"tema": "loops", "dificuldade": "ultra"}]:
        r = c.post("/api/exercicios", json=corpo)
        assert r.status_code == 422 and "Pedido inválido" in r.json()["detail"]


def test_streaming_chega_em_pedacos(tmp_path):
    llm = FakeLLMClient(jsons=[EXERCICIO_JSON], roteiro=[
        [chamada("rodar_testes", codigo=CODIGO_ERRADO, exercicio_id=1)],
        ["Você ", "usou ", "menos ", "em vez de mais."],
    ])
    c = montar(tmp_path, llm)
    criar(c)
    with c.stream("POST", "/api/exercicios/1/corrigir", json={"codigo": CODIGO_ERRADO}) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        pedacos = list(r.iter_text())
    eventos = parse_sse("".join(pedacos))
    tipos = [t for t, _ in eventos]
    assert tipos == ["ferramenta", "texto", "texto", "texto", "texto", "fim"]
    assert "".join(d["t"] for t, d in eventos if t == "texto") == "Você usou menos em vez de mais."
    assert eventos[-1][1]["passou"] is False


def test_tentativa_e_salva_e_aparece_no_historico(tmp_path):
    llm = FakeLLMClient(jsons=[EXERCICIO_JSON], roteiro=[
        ["ok"], [chamada("buscar_historico", tema="somas")], ["fim"]])
    c = montar(tmp_path, llm)
    criar(c)
    c.post("/api/exercicios/1/corrigir", json={"codigo": CODIGO_CERTO})
    c.post("/api/exercicios/1/corrigir", json={"codigo": CODIGO_CERTO})
    ultima = llm.recebido_turnos[-1][1][-1]
    assert ultima.nome_ferramenta == "buscar_historico" and '"passou": true' in ultima.resultado["tentativas"]


def test_codigo_grande_demais_e_recusado(tmp_path):
    c = montar(tmp_path, FakeLLMClient(jsons=[EXERCICIO_JSON]))
    criar(c)
    r = c.post("/api/exercicios/1/corrigir", json={"codigo": "x" * 5001})
    assert r.status_code == 422 and "5.000 caracteres" in r.json()["detail"]
    r = c.post("/api/exercicios/1/corrigir", json={"codigo": "   "})
    assert r.status_code == 422


def test_erro_da_api_vira_evento_amigavel_e_servidor_continua(tmp_path):
    llm = FakeLLMClient(jsons=[EXERCICIO_JSON], roteiro=[LLMError("A cota gratuita do modelo acabou por agora.")])
    c = montar(tmp_path, llm)
    criar(c)
    r = c.post("/api/exercicios/1/corrigir", json={"codigo": CODIGO_CERTO})
    assert parse_sse(r.text) == [("erro", {"mensagem": "A cota gratuita do modelo acabou por agora."})]
    assert c.get("/saude").status_code == 200


def test_erro_inesperado_nao_derruba(tmp_path):
    llm = FakeLLMClient(jsons=[EXERCICIO_JSON], roteiro=[RuntimeError("bug")])
    c = montar(tmp_path, llm)
    criar(c)
    r = c.post("/api/exercicios/1/corrigir", json={"codigo": CODIGO_CERTO})
    assert parse_sse(r.text)[0][0] == "erro" and "Algo deu errado" in r.text
    assert c.get("/saude").status_code == 200


def test_geracao_com_erro_da_api_devolve_503_amigavel(tmp_path):
    c = montar(tmp_path, FakeLLMClient(jsons=[LLMError("O modelo demorou demais para responder.")]))
    r = c.post("/api/exercicios", json={"tema": "somas", "dificuldade": "facil"})
    assert r.status_code == 503 and "demorou demais" in r.json()["detail"]


def test_sem_chave_da_mensagem_clara(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("app.config.load_dotenv", lambda: None)
    c = TestClient(create_app(db_path=str(tmp_path / "x.db")))
    r = c.post("/api/exercicios", json={"tema": "somas", "dificuldade": "facil"})
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]
