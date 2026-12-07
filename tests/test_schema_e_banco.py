import pytest
from pydantic import ValidationError

from app.db import Banco
from app.schemas import ExercicioGerado
from tests.exemplos import EXERCICIO


def test_schema_valido():
    ex = ExercicioGerado.model_validate(EXERCICIO)
    assert ex.dificuldade == "facil" and len(ex.testes) == 2


@pytest.mark.parametrize("mudanca", [
    {"dificuldade": "impossivel"},   # fora das opções
    {"testes": []},                  # sem testes
    {"blocos": ["so um"]},           # blocos de menos
    {"titulo": None},                # tipo errado
])
def test_schema_invalido(mudanca):
    with pytest.raises(ValidationError):
        ExercicioGerado.model_validate({**EXERCICIO, **mudanca})


def test_schema_campo_faltando():
    ruim = {k: v for k, v in EXERCICIO.items() if k != "solucao"}
    with pytest.raises(ValidationError):
        ExercicioGerado.model_validate(ruim)


def test_banco_guarda_exercicio_e_tentativas(tmp_path):
    db = Banco(str(tmp_path / "t.db"))
    ex = ExercicioGerado.model_validate(EXERCICIO)
    eid = db.salvar_exercicio("loops", ex)
    tema, lido = db.obter_exercicio(eid)
    assert tema == "loops" and lido == ex
    assert db.obter_exercicio(999) is None
    db.salvar_tentativa(eid, "loops", "print(1)", False, "errou")
    db.salvar_tentativa(eid, "loops", "print(3)", True, "ok")
    h = db.ultimas_tentativas("loops")
    assert [t["passou"] for t in h] == [True, False]
    assert "codigo" not in h[0]
    assert db.ultimas_tentativas("outro") == []
