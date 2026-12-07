"""Banco SQLite (arquivo local): guarda exercícios e tentativas."""
import json
import sqlite3
from contextlib import contextmanager

from .schemas import ExercicioGerado

SCHEMA = """
CREATE TABLE IF NOT EXISTS exercicios (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tema TEXT NOT NULL, dificuldade TEXT NOT NULL,
  dados TEXT NOT NULL, criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS tentativas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  exercicio_id INTEGER NOT NULL REFERENCES exercicios(id),
  tema TEXT NOT NULL, codigo TEXT NOT NULL, passou INTEGER NOT NULL,
  resumo TEXT NOT NULL DEFAULT '', criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


class Banco:
    def __init__(self, caminho: str):
        self.caminho = caminho
        with self._con() as con:
            con.executescript(SCHEMA)

    @contextmanager
    def _con(self):
        con = sqlite3.connect(self.caminho)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def salvar_exercicio(self, tema: str, ex: ExercicioGerado) -> int:
        with self._con() as con:
            cur = con.execute(
                "INSERT INTO exercicios (tema, dificuldade, dados) VALUES (?,?,?)",
                (tema, ex.dificuldade, ex.model_dump_json()),
            )
            return cur.lastrowid

    def obter_exercicio(self, exercicio_id: int) -> tuple[str, ExercicioGerado] | None:
        """Devolve (tema, exercício) ou None."""
        with self._con() as con:
            row = con.execute("SELECT tema, dados FROM exercicios WHERE id=?", (exercicio_id,)).fetchone()
        if not row:
            return None
        return row["tema"], ExercicioGerado.model_validate(json.loads(row["dados"]))

    def salvar_tentativa(self, exercicio_id: int, tema: str, codigo: str, passou: bool, resumo: str = "") -> int:
        with self._con() as con:
            cur = con.execute(
                "INSERT INTO tentativas (exercicio_id, tema, codigo, passou, resumo) VALUES (?,?,?,?,?)",
                (exercicio_id, tema, codigo, int(passou), resumo[:500]),
            )
            return cur.lastrowid

    def ultimas_tentativas(self, tema: str, limite: int = 5) -> list[dict]:
        """Últimas tentativas de um tema (sem o código, só o resultado)."""
        with self._con() as con:
            rows = con.execute(
                "SELECT exercicio_id, passou, resumo, criado_em FROM tentativas WHERE tema=? ORDER BY id DESC LIMIT ?",
                (tema, limite),
            ).fetchall()
        return [{**dict(r), "passou": bool(r["passou"])} for r in rows]
