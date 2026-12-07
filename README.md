# Python no bolso 🐍📱

Treine lógica em Python pelo celular, sem abrir editor. Modo **Treino**:
1. escolha tema e dificuldade (ex.: loops, listas, condicionais) e a IA gera um exercício;
2. toque nos **blocos** de código embaralhados para montar a solução (ou digite);
3. clique em **Corrigir**: os testes rodam e o tutor explica o erro palavra por palavra (streaming).

Atividade S11 da especialização em IA: app com API de modelo, com streaming, system prompt, structured output e tool calling.

## Como rodar em 3 passos
1. Pegue uma chave grátis em [Google AI Studio](https://aistudio.google.com/apikey).
2. Rode **um comando**: `./start.sh` (Linux/Mac/Git Bash) ou `.\start.ps1` (Windows PowerShell). Na primeira vez ele cria o `.env`.
3. Coloque a chave em `GEMINI_API_KEY=` no `.env`, rode o comando de novo e abra http://localhost:8000.

> Para usar do celular na mesma rede Wi-Fi: `HOST=0.0.0.0 ./start.sh` e abra `http://IP-DO-PC:8000`. Por padrão o servidor só aceita este computador.

## Mapa dos 4 requisitos da S11
| Requisito (em inglês, com explicação) | Onde está | Teste |
|---|---|---|
| **System prompt** (instrução fixa que define o papel do modelo) | `app/prompts/system.md`, carregado em `app/prompts.py` | `tests/test_system_prompt.py` |
| **Structured output** (a IA devolve JSON no formato combinado) | `app/schemas.py` + `app/exercicios.py` (+ `llm_gemini.py`: `response_schema`) | `tests/test_schema_e_banco.py`, `tests/test_exercicios.py` |
| **Tool calling** (a IA pede para o nosso código executar uma função) | `app/ferramentas.py` (`rodar_testes`, `buscar_historico`) + loop em `app/agent.py` | `tests/test_agent.py`, `tests/test_rodar_testes.py` |
| **Streaming** (a resposta aparece aos poucos) | `app/llm_gemini.py` (`turno`) + SSE em `app/main.py` + `app/static/index.html` | `tests/test_api_streaming.py` |

Outros: loop do agente explícito em `app/agent.py`; segurança em `tests/test_prompt_injection.py`; eval em `tests/test_eval_troca_de_modelo.py`.

## Como testar
```
python -m venv .venv && .venv/Scripts/activate   # (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
pytest -q
```
Os testes **não chamam a API real** (usam um cliente falso), então não precisam de chave.

## Segurança (leia)
- O código que você envia é **executado** pelo `rodar_testes`: em subprocesso separado, pasta temporária, timeout de 3 s e sem variáveis de ambiente (a chave não é enviada).
- Isso serve para **uso local e pessoal**. Esse código ainda enxerga seus arquivos e sua rede. **Para publicar na internet seria preciso um sandbox de verdade (container)**.
- Texto do aluno e saída dos testes vão ao modelo dentro de delimitadores marcados como dado (proteção contra *prompt injection*, quando alguém esconde ordens no texto).
- Limite de 5.000 caracteres no código. Erros da API viram mensagens amigáveis.

## Documentos
`docs/SPEC.md` (requisitos), `docs/TASKS.md` (tarefas), `docs/DECISOES.md` (decisões), `CLAUDE.md` (contexto para o Claude).
