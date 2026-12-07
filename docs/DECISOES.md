# DECISÕES (dúvidas pequenas e diferenças da documentação)

- **Modelo padrão:** `gemini-3.5-flash-lite`. Conferido na página oficial de modelos do Google AI Studio em 2026-12-07: estável, grátis, com function calling e structured output. Pode trocar com `GEMINI_MODEL` no `.env`.
- **Branch `main`** tem só `.gitignore` e `.env.example` (primeiro commit), para o PR ter diferença. O trabalho fica em `feat/s11-llm`.
- **Servidor só em 127.0.0.1 por padrão:** o app executa código do aluno; abrir para a rede é escolha consciente (`HOST=0.0.0.0`). Para usar do celular na mesma rede Wi-Fi, use essa variável.
