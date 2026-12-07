"""Aplicação FastAPI: serve a página única, a API e o streaming (SSE)."""
import json
import logging
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

from .agent import corrigir
from .config import MAX_CODIGO, carregar_config
from .db import Banco
from .exercicios import gerar_exercicio
from .ferramentas import Contexto
from .llm import LLMClient, LLMError
from .schemas import PedidoCorrecao, PedidoExercicio

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("python_no_bolso")
STATIC = Path(__file__).parent / "static"


def _sse(evento: str, dados: dict) -> str:
    """Formata uma mensagem Server-Sent Events (SSE): o navegador recebe aos pedaços."""
    return f"event: {evento}\ndata: {json.dumps(dados, ensure_ascii=False)}\n\n"


def create_app(llm_factory: Callable[[], LLMClient] | None = None, db_path: str | None = None) -> FastAPI:
    """`llm_factory` permite trocar o modelo (os testes passam um cliente falso)."""
    cfg = carregar_config()
    db = Banco(db_path or cfg.db_path)
    cache: dict = {}

    def obter_llm() -> LLMClient:
        if llm_factory:
            return llm_factory()
        if "llm" not in cache:  # só cria (e exige a chave) quando alguém usa a IA
            from .llm_gemini import GeminiClient
            cache["llm"] = GeminiClient(cfg.api_key, cfg.modelo)
        return cache["llm"]

    app = FastAPI(title="Python no bolso")

    @app.exception_handler(RequestValidationError)
    async def _validacao(_: Request, __: RequestValidationError):
        return JSONResponse(status_code=422, content={
            "detail": "Pedido inválido. Confira o tema (2 a 40 letras) e a dificuldade (facil, medio ou dificil)."})

    @app.exception_handler(LLMError)
    async def _erro_llm(_: Request, e: LLMError):
        return JSONResponse(status_code=503, content={"detail": e.mensagem})

    @app.get("/saude")
    def saude():
        return {"status": "ok"}

    @app.get("/")
    def pagina():
        return FileResponse(STATIC / "index.html")

    def _publico(eid: int, tema: str, ex) -> dict:
        """O que o aluno vê: SEM a solução e sem todos os testes."""
        return {"id": eid, "tema": tema, "titulo": ex.titulo, "enunciado": ex.enunciado,
                "dificuldade": ex.dificuldade, "blocos": ex.blocos,
                "exemplo": ex.testes[0].model_dump()}

    @app.post("/api/exercicios")
    def criar_exercicio(pedido: PedidoExercicio):
        ex = gerar_exercicio(obter_llm(), pedido.tema.strip(), pedido.dificuldade)
        eid = db.salvar_exercicio(pedido.tema.strip(), ex)
        return _publico(eid, pedido.tema.strip(), ex)

    @app.get("/api/exercicios/{eid}")
    def ver_exercicio(eid: int):
        achado = db.obter_exercicio(eid)
        if not achado:
            raise HTTPException(404, "Exercício não encontrado.")
        return _publico(eid, *achado)

    @app.post("/api/exercicios/{eid}/corrigir")
    def corrigir_exercicio(eid: int, pedido: PedidoCorrecao):
        codigo = pedido.codigo
        if not codigo.strip():
            raise HTTPException(422, "Escreva ou monte algum código antes de corrigir.")
        if len(codigo) > MAX_CODIGO:
            raise HTTPException(422, f"O código passa de {MAX_CODIGO:,} caracteres. Envie um código menor.".replace(",", "."))
        achado = db.obter_exercicio(eid)
        if not achado:
            raise HTTPException(404, "Exercício não encontrado.")
        tema, ex = achado
        llm = obter_llm()
        ctx = Contexto(db=db, exercicio_id=eid, tema=tema, exercicio=ex)

        def fluxo():
            try:
                for ev in corrigir(llm, ctx, codigo):
                    if ev.tipo == "fim":
                        db.salvar_tentativa(eid, tema, codigo, ev.dados["passou"], ev.dados["resumo"])
                    yield _sse(ev.tipo, ev.dados)
            except LLMError as e:
                log.warning("Correção interrompida: %s", e.mensagem)
                yield _sse("erro", {"mensagem": e.mensagem})
            except Exception:  # noqa: BLE001  (o servidor não pode cair)
                log.exception("Erro inesperado na correção")
                yield _sse("erro", {"mensagem": "Algo deu errado na correção. Tente de novo."})

        return StreamingResponse(fluxo(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    return app


app = create_app()
