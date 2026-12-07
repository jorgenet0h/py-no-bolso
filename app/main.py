"""Aplicação FastAPI: serve a página única e a API."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

STATIC = Path(__file__).parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(title="Python no bolso")

    @app.get("/saude")
    def saude():
        return {"status": "ok"}

    @app.get("/")
    def pagina():
        return FileResponse(STATIC / "index.html")

    return app


app = create_app()
