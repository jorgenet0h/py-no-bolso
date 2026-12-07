"""Configuração do app. Lê variáveis de ambiente (e do arquivo .env).

A chave GEMINI_API_KEY só é lida aqui e entregue ao cliente do Gemini.
Ela nunca é impressa em log nem enviada em resposta.
"""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Modelo gratuito e estável (conferido na documentação oficial; ver docs/DECISOES.md)
MODELO_PADRAO = "gemini-3.5-flash-lite"
MAX_CODIGO = 5000  # limite de caracteres do código do aluno
MAX_VOLTAS = 5  # limite de voltas do loop do agente
TIMEOUT_CODIGO_S = 3  # tempo máximo para rodar o código do aluno


@dataclass(frozen=True)
class Config:
    api_key: str
    modelo: str
    db_path: str


def carregar_config() -> Config:
    load_dotenv()  # lê o .env, se existir (não sobrescreve variáveis já definidas)
    return Config(
        api_key=os.environ.get("GEMINI_API_KEY", ""),
        modelo=os.environ.get("GEMINI_MODEL") or MODELO_PADRAO,
        db_path=os.environ.get("DB_PATH", "python_no_bolso.db"),
    )
