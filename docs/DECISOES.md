# DECISÕES (dúvidas pequenas e diferenças da documentação)

- **Modelo padrão:** `gemini-3.5-flash-lite`. Conferido na página oficial de modelos do Google AI Studio em 2026-12-07: estável, grátis, com function calling e structured output. Pode trocar com `GEMINI_MODEL` no `.env`.
- **Branch `main`** tem só `.gitignore` e `.env.example` (primeiro commit), para o PR ter diferença. O trabalho fica em `feat/s11-llm`.
- **Servidor só em 127.0.0.1 por padrão:** o app executa código do aluno; abrir para a rede é escolha consciente (`HOST=0.0.0.0`). Para usar do celular na mesma rede Wi-Fi, use essa variável.

## Teste real com o Gemini (2026-12-07, modelo gemini-3.5-flash-lite, chave gratuita)
- Geração de exercício (structured output) funcionou de primeira, nos temas `loops` e `listas`; a solução do modelo passou nos próprios testes.
- Correção com tool calling + streaming funcionou: volta 1 = o modelo pediu `rodar_testes`; volta 2 = explicação em 4 pedaços via SSE. Sem erro de cota.
- Código com mais de 5.000 caracteres foi recusado com mensagem clara; a chave não apareceu em resposta nem em log.
- Observação: o log `AFC is enabled...` vem do SDK em `generate_content` (sem tools). É inofensivo; nas chamadas com tools a chamada automática está desligada de propósito.
- Limitação vista: nos `blocos`, o modelo às vezes tira a indentação (ex.: `print(...)` dentro de um `for` vem sem espaços). Para o projeto final: pedir blocos com indentação preservada ou ter um botão de indentar.
