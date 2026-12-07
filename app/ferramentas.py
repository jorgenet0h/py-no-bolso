"""As duas ferramentas (tools) que o modelo pode pedir, e o código Python que as executa.

  rodar_testes(codigo, exercicio_id)  -> roda o código contra os testes do exercício
  buscar_historico(tema)              -> últimas tentativas daquele tema no banco

Segurança: o modelo NÃO escolhe qual exercício corrigir. Se ele pedir outro
`exercicio_id` (ex.: por causa de uma injeção de prompt), usamos o do contexto.
"""
import json
import logging
from dataclasses import dataclass, field

from .config import MAX_CODIGO
from .db import Banco
from .llm import Ferramenta
from .prompts import embrulhar_dado
from .sandbox import rodar_testes_codigo
from .schemas import ExercicioGerado

log = logging.getLogger("python_no_bolso.ferramentas")


@dataclass
class Contexto:
    """O que as ferramentas podem usar. Criado pelo servidor, não pelo modelo."""
    db: Banco
    exercicio_id: int
    tema: str
    exercicio: ExercicioGerado
    ultimo_resultado: dict | None = None  # guarda o último resultado de rodar_testes
    ultimo_codigo: str | None = None  # código que gerou esse resultado
    execucoes: list[tuple[str, dict]] = field(default_factory=list)  # (ferramenta, args) efetivamente executados


FERRAMENTAS = [
    Ferramenta(
        nome="rodar_testes",
        descricao="Roda o código Python do aluno contra os testes do exercício atual e devolve o que passou e o que falhou.",
        parametros={
            "type": "object",
            "properties": {
                "codigo": {"type": "string", "description": "Código Python completo do aluno."},
                "exercicio_id": {"type": "integer", "description": "Id do exercício atual."},
            },
            "required": ["codigo", "exercicio_id"],
        },
    ),
    Ferramenta(
        nome="buscar_historico",
        descricao="Devolve as últimas tentativas do aluno em um tema (ex.: 'loops').",
        parametros={
            "type": "object",
            "properties": {"tema": {"type": "string", "description": "Tema do exercício."}},
            "required": ["tema"],
        },
    ),
]


def _rodar_testes(args: dict, ctx: Contexto) -> dict:
    codigo = args.get("codigo")
    if not isinstance(codigo, str) or not codigo.strip():
        return {"erro": "argumento 'codigo' ausente ou vazio"}
    if len(codigo) > MAX_CODIGO:
        return {"erro": f"código acima de {MAX_CODIGO} caracteres"}
    aviso = ""
    if args.get("exercicio_id") != ctx.exercicio_id:
        aviso = "exercicio_id ignorado: só o exercício atual pode ser corrigido"
        log.warning("Modelo pediu exercicio_id=%r; usando o atual (%s)", args.get("exercicio_id"), ctx.exercicio_id)
    ctx.execucoes.append(("rodar_testes", {"exercicio_id": ctx.exercicio_id}))
    res = rodar_testes_codigo(codigo, ctx.exercicio.testes)
    ctx.ultimo_resultado = res
    ctx.ultimo_codigo = codigo
    saida = {
        "passou_tudo": res["passou_tudo"], "passaram": res["passaram"], "total": res["total"],
        "detalhes": embrulhar_dado("RESULTADO_DOS_TESTES", json.dumps(res["casos"], ensure_ascii=False)),
    }
    if aviso:
        saida["aviso"] = aviso
    return saida


def _buscar_historico(args: dict, ctx: Contexto) -> dict:
    tema = args.get("tema")
    if not isinstance(tema, str) or not tema.strip():
        return {"erro": "argumento 'tema' ausente"}
    ctx.execucoes.append(("buscar_historico", {"tema": tema}))
    tentativas = ctx.db.ultimas_tentativas(tema[:40])
    return {"tentativas": embrulhar_dado("HISTORICO", json.dumps(tentativas, ensure_ascii=False))}


EXECUTORES = {"rodar_testes": _rodar_testes, "buscar_historico": _buscar_historico}


def executar_ferramenta(nome: str, args: dict, ctx: Contexto) -> dict:
    """Executa a função Python correspondente à ferramenta pedida. Nunca levanta erro."""
    fn = EXECUTORES.get(nome)
    if fn is None:
        return {"erro": f"ferramenta desconhecida: {nome}"}
    try:
        return fn(args or {}, ctx)
    except Exception as e:  # noqa: BLE001
        log.exception("Erro na ferramenta %s", nome)
        return {"erro": f"falha ao executar {nome}: {type(e).__name__}"}
