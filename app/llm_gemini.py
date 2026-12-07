"""Implementação do LLMClient com o Google Gemini (SDK oficial `google-genai`)."""
import logging
from typing import Any, Iterator

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from .llm import ChamadaFerramenta, Ferramenta, LLMError, Mensagem

log = logging.getLogger("python_no_bolso.gemini")
TIMEOUT_MS = 60_000


def _traduzir_erro(e: Exception) -> LLMError:
    """Converte erros do SDK em mensagens amigáveis. Nunca inclui a chave."""
    codigo = getattr(e, "code", None)
    if codigo == 429:
        return LLMError("A cota gratuita do modelo acabou por agora. Espere um pouco e tente de novo.")
    if codigo in (401, 403):
        return LLMError("A chave da API foi recusada. Confira a GEMINI_API_KEY no arquivo .env.")
    if codigo == 400:
        return LLMError("O modelo recusou o pedido (requisição inválida). Tente outro tema.")
    if codigo is not None and codigo >= 500:
        return LLMError("O serviço do modelo está instável. Tente de novo em instantes.")
    if "timeout" in type(e).__name__.lower() or "timed out" in str(e).lower():
        return LLMError("O modelo demorou demais para responder. Tente de novo.")
    return LLMError("Não consegui falar com o modelo agora. Tente de novo.")


class GeminiClient:
    def __init__(self, api_key: str, modelo: str):
        if not api_key:
            raise LLMError("Falta a GEMINI_API_KEY. Coloque sua chave no arquivo .env.")
        self.nome_modelo = modelo
        self._client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))

    # --- structured output -------------------------------------------------
    def gerar_json(self, system: str, prompt: str, schema: type[BaseModel]) -> str:
        try:
            resp = self._client.models.generate_content(
                model=self.nome_modelo,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    response_schema=schema,  # o SDK converte o Pydantic em schema
                ),
            )
            return resp.text or ""
        except Exception as e:  # noqa: BLE001
            log.warning("Erro do Gemini em gerar_json: %s", type(e).__name__)
            raise _traduzir_erro(e) from e

    # --- uma volta do agente (streaming + tools) ---------------------------
    def turno(self, system: str, mensagens: list[Mensagem], ferramentas: list[Ferramenta]) -> Iterator[tuple[str, Any]]:
        config = types.GenerateContentConfig(
            system_instruction=system,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=f.nome, description=f.descricao, parameters_json_schema=f.parametros)
                for f in ferramentas
            ])],
            # Nós mesmos executamos as tools (loop explícito em app/agent.py)
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        partes_modelo: list[types.Part] = []
        try:
            for chunk in self._client.models.generate_content_stream(
                model=self.nome_modelo, contents=self._para_contents(mensagens), config=config
            ):
                if not chunk.candidates or not chunk.candidates[0].content:
                    continue
                for parte in chunk.candidates[0].content.parts or []:
                    partes_modelo.append(parte)
                    if parte.function_call:
                        yield "chamada", ChamadaFerramenta(parte.function_call.name, dict(parte.function_call.args or {}))
                    elif parte.text and not parte.thought:
                        yield "texto", parte.text
        except Exception as e:  # noqa: BLE001
            log.warning("Erro do Gemini em turno: %s", type(e).__name__)
            raise _traduzir_erro(e) from e
        yield "bruto", types.Content(role="model", parts=partes_modelo)

    @staticmethod
    def _para_contents(mensagens: list[Mensagem]) -> list[types.Content]:
        contents: list[types.Content] = []
        for m in mensagens:
            if m.papel == "usuario":
                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=m.texto)]))
            elif m.papel == "modelo":
                if m.bruto is not None:
                    contents.append(m.bruto)
                else:
                    partes = [types.Part.from_text(text=m.texto)] if m.texto else []
                    partes += [types.Part.from_function_call(name=c.nome, args=c.args) for c in m.chamadas]
                    contents.append(types.Content(role="model", parts=partes))
            else:  # ferramenta: respostas seguidas vão juntas num só Content
                parte = types.Part.from_function_response(name=m.nome_ferramenta, response=m.resultado or {})
                if contents and contents[-1].role == "user" and contents[-1].parts and contents[-1].parts[0].function_response:
                    contents[-1].parts.append(parte)
                else:
                    contents.append(types.Content(role="user", parts=[parte]))
        return contents
