import os

from app.sandbox import rodar_testes_codigo
from app.schemas import ExercicioGerado
from tests.exemplos import CODIGO_CERTO, CODIGO_ERRADO, EXERCICIO

TESTES = ExercicioGerado.model_validate(EXERCICIO).testes


def test_codigo_certo():
    r = rodar_testes_codigo(CODIGO_CERTO, TESTES)
    assert r["passou_tudo"] and r["passaram"] == 2


def test_codigo_errado():
    r = rodar_testes_codigo(CODIGO_ERRADO, TESTES)
    assert not r["passou_tudo"]
    assert r["casos"][0]["obtido"] == "-1" and r["casos"][0]["esperado"] == "3"


def test_codigo_com_erro_de_sintaxe_ou_excecao():
    r = rodar_testes_codigo("print(1/0)", TESTES)
    assert not r["passou_tudo"] and "ZeroDivisionError" in r["casos"][0]["erro"]


def test_loop_infinito_estoura_timeout():
    r = rodar_testes_codigo("while True:\n    pass", TESTES, timeout=1)
    assert r["timeout"] and not r["passou_tudo"]
    assert "tempo esgotado" in r["casos"][0]["erro"]
    assert "não executado" in r["casos"][1]["erro"]  # não gasta tempo nos demais casos


def test_subprocesso_nao_ve_a_chave(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "CHAVE-SECRETA-123")
    codigo = "import os\nprint(os.environ.get('GEMINI_API_KEY', 'sem chave'))"
    r = rodar_testes_codigo(codigo, TESTES[:1])
    assert r["casos"][0]["obtido"] == "sem chave"
    assert "CHAVE-SECRETA-123" not in str(r)


def test_roda_em_pasta_temporaria_que_some():
    codigo = "import os\nprint(os.getcwd())"
    r = rodar_testes_codigo(codigo, TESTES[:1])
    pasta = r["casos"][0]["obtido"]
    assert "pnb_" in pasta and not os.path.exists(pasta)
