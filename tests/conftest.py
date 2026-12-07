import pytest

from app.db import Banco
from app.ferramentas import Contexto
from app.schemas import ExercicioGerado
from tests.exemplos import EXERCICIO


@pytest.fixture
def ctx(tmp_path):
    db = Banco(str(tmp_path / "t.db"))
    ex = ExercicioGerado.model_validate(EXERCICIO)
    return Contexto(db=db, exercicio_id=db.salvar_exercicio("loops", ex), tema="loops", exercicio=ex)
