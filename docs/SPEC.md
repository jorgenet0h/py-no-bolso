# SPEC — Python no bolso (modo Treino)

Formato EARS: "QUANDO <evento>, o sistema DEVE <resposta>".

## Exercícios (structured output)
- E1. QUANDO o aluno pedir um exercício com tema e dificuldade, o sistema DEVE devolver um JSON com `titulo`, `enunciado`, `dificuldade`, `blocos`, `solucao` e `testes`.
- E2. QUANDO o modelo devolver um JSON fora do schema, o sistema DEVE tentar de novo, no máximo 2 vezes, e depois devolver erro claro em português.
- E3. QUANDO o exercício for válido, o sistema DEVE salvá-lo no banco SQLite.
- E4. QUANDO o tema ou a dificuldade forem inválidos, o sistema DEVE recusar com mensagem clara (HTTP 422).

## Correção (tool calling + streaming)
- C1. QUANDO o aluno enviar um código, o sistema DEVE rodar o loop do agente com as ferramentas `rodar_testes` e `buscar_historico`.
- C2. O loop DEVE ter no máximo 5 voltas e registrar em log cada volta (ferramenta, argumentos, tempo).
- C3. QUANDO o loop chegar ao limite de voltas, o sistema DEVE encerrar com mensagem clara.
- C4. QUANDO a explicação final estiver pronta, o sistema DEVE enviá-la ao navegador em pedaços via SSE.
- C5. QUANDO a correção terminar, o sistema DEVE salvar a tentativa no banco.

## System prompt
- P1. O sistema DEVE carregar o system prompt de `app/prompts/system.md`.
- P2. O tutor NÃO DEVE dar a solução completa de primeira; DEVE dar dica.
- P3. O código do aluno e o resultado dos testes DEVEM ir ao modelo dentro de delimitadores, marcados como DADO.

## Execução segura do código do aluno
- S1. QUANDO `rodar_testes` executar um código, o sistema DEVE usar subprocesso separado, pasta temporária, `env` limpo e timeout de 3 s.
- S2. QUANDO o código passar de 5.000 caracteres, o sistema DEVE recusar com mensagem clara.
- S3. QUANDO o código do aluno tentar ler `GEMINI_API_KEY`, o subprocesso NÃO DEVE encontrá-la.
- S4. QUANDO o modelo pedir `rodar_testes` com `exercicio_id` diferente do exercício em correção, o sistema DEVE ignorar o id pedido e usar o exercício atual.
- S5. O sistema NUNCA DEVE imprimir a chave em log nem em resposta.

## Erros
- R1. QUANDO a API do modelo falhar (cota, timeout, resposta inválida), o sistema DEVE responder com mensagem amigável em português, registrar log e continuar no ar.

## Interface
- U1. A página DEVE funcionar no celular (mobile-first), em HTML+CSS+JS puro, servida pelo FastAPI.
- U2. O aluno DEVE poder montar a solução tocando nos blocos ou digitando o código.
