# Python no bolso — contexto para o Claude

App de treino de lógica em Python para usar no celular. Modo atual: **Treino** (gera exercício, aluno monta/digita o código, o modelo corrige explicando em streaming).

## Como rodar
- `./start.sh` (ou `.\start.ps1` no Windows): cria o venv, instala e sobe em http://localhost:8000.
- Precisa de `GEMINI_API_KEY` no `.env` (copiado de `.env.example`). Modelo em `GEMINI_MODEL` (padrão `gemini-3.5-flash-lite`).

## Testes
- `pytest -q` (rodar dentro do `.venv`).
- **Regra: nunca chamar a API real nos testes.** Use `tests/fakes.py::FakeLLMClient`.

## Mapa do código
- `app/llm.py` interface `LLMClient`; `app/llm_gemini.py` Gemini; `tests/fakes.py` falso.
- `app/agent.py` loop do agente (máx. 5 voltas, log por volta). `app/ferramentas.py` as tools. `app/sandbox.py` roda o código do aluno.
- `app/exercicios.py` structured output + retry. `app/prompts/system.md` system prompt. `app/main.py` API + SSE.
- Requisitos: `docs/SPEC.md`. Tarefas: `docs/TASKS.md`. Decisões: `docs/DECISOES.md`.

## Regras
- Segredos: `.env` nunca vai para o Git; nunca imprimir a chave em log nem resposta.
- Código do aluno e saída dos testes vão ao modelo sempre dentro de `embrulhar_dado(...)` (dado, não instrução).
- `exercicio_id` pedido pelo modelo é ignorado: só o exercício atual é corrigido.
- Estilo: Python 3.11+, type hints, comentários e mensagens ao usuário em português simples.
- Commits pequenos, em português, um por tarefa.
