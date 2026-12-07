"""O AGENTE DE CORREÇÃO — o loop explícito.

Resumo (leia isto primeiro):

  QUAL MODELO?   o que estiver em `llm.nome_modelo` (padrão: gemini-3.5-flash-lite,
                 vem de GEMINI_MODEL). O agente só conhece a interface `LLMClient`.
  QUAIS TOOLS?   `rodar_testes(codigo, exercicio_id)` e `buscar_historico(tema)`
                 (descritas em app/ferramentas.py -> FERRAMENTAS).
  QUAL CÓDIGO EXECUTA A TOOL?  `executar_ferramenta()` em app/ferramentas.py, que
                 chama a função Python de mesmo nome. O MODELO NUNCA EXECUTA NADA:
                 ele só PEDE; quem executa é o nosso código.

O loop, em português:
  1. envia a mensagem (código do aluno) ao modelo;
  2. se o modelo pedir uma ferramenta -> executamos a função Python correspondente;
  3. devolvemos o resultado ao modelo;
  4. repete até o modelo responder com texto final (sem pedir tool);
  5. no máximo MAX_VOLTAS (5) voltas, com log de cada uma.

Os textos do modelo saem aos poucos (streaming) como eventos `Evento`.
"""
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Iterator

from .config import MAX_VOLTAS
from .ferramentas import FERRAMENTAS, Contexto, executar_ferramenta
from .llm import LLMClient, LLMError, Mensagem
from .prompts import carregar_system_prompt, embrulhar_dado
from .sandbox import rodar_testes_codigo

log = logging.getLogger("python_no_bolso.agent")


@dataclass
class Evento:
    tipo: str  # "ferramenta" | "texto" | "fim"
    dados: dict = field(default_factory=dict)


class LimiteDeVoltas(LLMError):
    def __init__(self):
        super().__init__(f"A correção passou de {MAX_VOLTAS} voltas e foi interrompida. Tente de novo.")


def _args_para_log(args: dict) -> str:
    """Args resumidos para o log (código cortado; nunca há chave aqui)."""
    return json.dumps({k: (v[:40] + "…" if isinstance(v, str) and len(v) > 40 else v) for k, v in args.items()},
                      ensure_ascii=False)


def _mensagem_inicial(ctx: Contexto, codigo: str) -> str:
    """Texto enviado ao modelo. O que vem do aluno/modelo anterior vai como DADO."""
    return (
        f"Corrija a tentativa do aluno no exercício {ctx.exercicio_id} (tema: {ctx.tema}).\n"
        f"{embrulhar_dado('ENUNCIADO', ctx.exercicio.enunciado)}\n"
        f"{embrulhar_dado('CODIGO_DO_ALUNO', codigo)}\n"
        "Use a ferramenta rodar_testes com esse código e depois explique o resultado em português, "
        "de forma curta e didática, sem entregar a solução completa."
    )


def corrigir(llm: LLMClient, ctx: Contexto, codigo: str) -> Iterator[Evento]:
    system = carregar_system_prompt()  # SYSTEM PROMPT: app/prompts/system.md
    mensagens = [Mensagem("usuario", _mensagem_inicial(ctx, codigo))]  # 1. mensagem ao modelo

    for volta in range(1, MAX_VOLTAS + 1):  # 5. limite de voltas
        inicio = time.perf_counter()
        texto, chamadas, bruto = "", [], None

        # Uma volta com o modelo, em streaming.
        for tipo, valor in llm.turno(system, mensagens, FERRAMENTAS):
            if tipo == "texto":
                texto += valor
                yield Evento("texto", {"t": valor})  # chega ao navegador aos poucos
            elif tipo == "chamada":
                chamadas.append(valor)  # o modelo PEDIU uma ferramenta
            elif tipo == "bruto":
                bruto = valor
        mensagens.append(Mensagem("modelo", texto, chamadas, bruto=bruto))
        log.info("volta %d | modelo=%s | pediu %d ferramenta(s) | %d ms",
                 volta, llm.nome_modelo, len(chamadas), (time.perf_counter() - inicio) * 1000)

        # 4. Sem pedido de ferramenta = resposta final. Fim do loop.
        if not chamadas:
            if not texto.strip():
                raise LLMError("O modelo não deu nenhuma explicação. Tente de novo.")
            yield Evento("fim", {"voltas": volta, **_resultado_final(ctx, codigo)})
            return

        # 2. Executa cada ferramenta pedida (função Python nossa) e
        # 3. devolve o resultado ao modelo.
        for c in chamadas:
            t0 = time.perf_counter()
            resultado = executar_ferramenta(c.nome, c.args, ctx)
            ms = round((time.perf_counter() - t0) * 1000)
            log.info("volta %d | ferramenta=%s | args=%s | %d ms", volta, c.nome, _args_para_log(c.args), ms)
            yield Evento("ferramenta", {"nome": c.nome, "ms": ms, "ok": "erro" not in resultado})
            mensagens.append(Mensagem("ferramenta", nome_ferramenta=c.nome, resultado=resultado))
        # ...e volta ao início do for: o modelo lê o resultado e decide o próximo passo.

    raise LimiteDeVoltas()


def _resultado_final(ctx: Contexto, codigo: str) -> dict:
    """Resultado oficial da tentativa, sempre calculado sobre o código DO ALUNO.

    Se o modelo rodou os testes com outro código (ou não rodou), rodamos nós mesmos.
    """
    if ctx.ultimo_resultado is None or ctx.ultimo_codigo != codigo:
        ctx.ultimo_resultado = rodar_testes_codigo(codigo, ctx.exercicio.testes)
    r = ctx.ultimo_resultado
    return {"passou": r["passou_tudo"], "resumo": f"passou {r['passaram']} de {r['total']} testes"}
