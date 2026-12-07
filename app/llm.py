"""Interface `LLMClient`: o app conversa com "um modelo" por aqui.

Assim o código não depende do Gemini: nos testes usamos um cliente falso
(tests/fakes.py) e no app de verdade usamos `GeminiClient` (app/llm_gemini.py).

Tipos neutros (não são do Gemini):
- Ferramenta: descrição de uma tool que o modelo pode pedir.
- ChamadaFerramenta: o modelo pediu para rodar uma tool.
- Mensagem: uma mensagem da conversa (aluno, modelo ou resultado de tool).
"""
from dataclasses import dataclass, field
from typing import Any, Iterator, Protocol

from pydantic import BaseModel


class LLMError(Exception):
    """Erro da API do modelo. `mensagem` é amigável e em português (pode ir ao aluno)."""

    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


@dataclass
class Ferramenta:
    nome: str
    descricao: str
    parametros: dict  # JSON Schema dos argumentos


@dataclass
class ChamadaFerramenta:
    nome: str
    args: dict


@dataclass
class Mensagem:
    papel: str  # "usuario" | "modelo" | "ferramenta"
    texto: str = ""
    chamadas: list[ChamadaFerramenta] = field(default_factory=list)  # só no papel "modelo"
    nome_ferramenta: str = ""  # só no papel "ferramenta"
    resultado: dict | None = None  # só no papel "ferramenta"
    bruto: Any = None  # conteúdo original do provedor (o Gemini 3 exige reenviar, p/ assinaturas de raciocínio)


class LLMClient(Protocol):
    nome_modelo: str

    def gerar_json(self, system: str, prompt: str, schema: type[BaseModel]) -> str:
        """Pede ao modelo uma resposta em JSON no formato do schema. Devolve o texto JSON."""
        ...

    def turno(self, system: str, mensagens: list[Mensagem], ferramentas: list[Ferramenta]) -> Iterator[tuple[str, Any]]:
        """Uma volta com o modelo, em streaming. Produz tuplas:
        ("texto", pedaço) | ("chamada", ChamadaFerramenta) | ("bruto", conteudo_do_provedor)."""
        ...
