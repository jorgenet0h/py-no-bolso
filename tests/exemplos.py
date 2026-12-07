"""Dados de exemplo usados nos testes."""
import json

EXERCICIO = {
    "titulo": "Soma de dois números",
    "enunciado": "Leia dois inteiros (um por linha) e imprima a soma.",
    "dificuldade": "facil",
    "blocos": ["b = int(input())", "a = int(input())", "print(a + b)"],
    "solucao": "a = int(input())\nb = int(input())\nprint(a + b)",
    "testes": [
        {"entrada": "1\n2", "saida_esperada": "3"},
        {"entrada": "10\n-4", "saida_esperada": "6"},
    ],
}
EXERCICIO_JSON = json.dumps(EXERCICIO)
CODIGO_CERTO = "a = int(input())\nb = int(input())\nprint(a + b)"
CODIGO_ERRADO = "a = int(input())\nb = int(input())\nprint(a - b)"
