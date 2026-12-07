"""Schemas (formato dos dados) validados com Pydantic.

O modelo de IA devolve um exercício em JSON; este schema diz o que é válido.
"""
from typing import Literal

from pydantic import BaseModel, Field

Dificuldade = Literal["facil", "medio", "dificil"]


class CasoDeTeste(BaseModel):
    entrada: str = Field(description="Texto enviado ao programa pela entrada padrão (input()). Pode ser vazio.")
    saida_esperada: str = Field(description="Texto que o programa deve imprimir (print).")


class ExercicioGerado(BaseModel):
    """Exercício como o modelo deve devolver (structured output)."""

    titulo: str = Field(min_length=3, max_length=100)
    enunciado: str = Field(min_length=10, max_length=1500)
    dificuldade: Dificuldade
    blocos: list[str] = Field(min_length=2, max_length=15, description="Linhas de código da solução, embaralhadas.")
    solucao: str = Field(min_length=1, max_length=3000)
    testes: list[CasoDeTeste] = Field(min_length=1, max_length=8)


class PedidoExercicio(BaseModel):
    tema: str = Field(min_length=2, max_length=40)
    dificuldade: Dificuldade


class PedidoCorrecao(BaseModel):
    codigo: str  # tamanho conferido no endpoint (mensagem em português)
