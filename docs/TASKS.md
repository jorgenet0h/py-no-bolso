# TASKS — um commit por tarefa

| # | Tarefa | Pronto quando |
|---|--------|---------------|
| 1 | SPEC, TASKS, DECISOES | arquivos em `docs/` |
| 2 | Esqueleto FastAPI, config, `requirements.txt`, `start.sh`/`start.ps1` | `GET /saude` responde 200 |
| 3 | Schema Pydantic do exercício + banco SQLite | testes de schema válido/inválido passam |
| 4 | `LLMClient` + cliente falso + Gemini | interface com 2 implementações; fake nos testes |
| 5 | System prompt (`app/prompts/system.md`) | carregado pelo código; teste confere |
| 6 | Geração de exercício com retry (máx. 2) | testes: válido, inválido→retry, esgotou→erro |
| 7 | Ferramentas `rodar_testes` e `buscar_historico` + sandbox simples | testes: certo, errado, timeout, env limpo |
| 8 | Loop do agente `app/agent.py` | testes: com/sem tool call, limite de 5 voltas |
| 9 | Endpoints + streaming SSE | teste do stream recebe vários pedaços |
| 10 | Testes de prompt injection + eval de troca de modelo | ≥3 injeções; eval passa |
| 11 | Front-end (página única) | abre no celular, blocos + digitar + stream |
| 12 | CLAUDE.md, README, CI | `pytest` no GitHub Actions |
| 13 | Teste real com a chave | 1 exercício + 1 correção com stream (precisa da chave) |
