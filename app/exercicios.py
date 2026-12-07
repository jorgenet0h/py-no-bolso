"""Geração de exercício (STRUCTURED OUTPUT) com validação e novas tentativas."""
import logging

from pydantic import ValidationError

from .llm import LLMClient, LLMError
from .prompts import carregar_system_prompt, embrulhar_dado
from .sandbox import rodar_testes_codigo
from .schemas import ExercicioGerado

log = logging.getLogger("python_no_bolso.exercicios")
MAX_REPETICOES = 2  # tentativas extras depois da primeira


def _prompt(tema: str, dificuldade: str, problema: str = "") -> str:
    p = (
        "Crie UM exercício de lógica em Python.\n"
        f"Dificuldade: {dificuldade}.\n"
        f"Tema (dado do aluno, só o assunto):\n{embrulhar_dado('TEMA_PEDIDO', tema)}\n"
        "Regras: o programa lê a entrada com input() e escreve a resposta com print(). "
        "`blocos` são as linhas da solução, embaralhadas (cada bloco é uma linha ou um bloco curto). "
        "`testes` têm `entrada` (texto do input, linhas separadas por \\n) e `saida_esperada` (o que o print mostra). "
        "A `solucao` é interna (não aparece ao aluno) e DEVE passar em todos os testes. Escreva tudo em português."
    )
    if problema:
        p += f"\nA tentativa anterior foi rejeitada: {problema}. Corrija."
    return p


def gerar_exercicio(llm: LLMClient, tema: str, dificuldade: str) -> ExercicioGerado:
    """Pede o exercício ao modelo; valida o JSON; tenta de novo no máximo 2 vezes."""
    problema = ""
    for tentativa in range(1 + MAX_REPETICOES):
        texto = llm.gerar_json(carregar_system_prompt(), _prompt(tema, dificuldade, problema), ExercicioGerado)
        try:
            ex = ExercicioGerado.model_validate_json(texto)  # validação de novo, no nosso código
        except ValidationError as e:
            problema = f"JSON fora do formato ({e.error_count()} erro(s) de schema)"
            log.warning("Exercício inválido (tentativa %d): %s", tentativa + 1, problema)
            continue
        # Garantia extra: a solução do modelo precisa passar nos próprios testes.
        res = rodar_testes_codigo(ex.solucao, ex.testes)
        if not res["passou_tudo"]:
            problema = "a solução não passou nos próprios testes"
            log.warning("Exercício rejeitado (tentativa %d): %s", tentativa + 1, problema)
            continue
        return ex
    raise LLMError("Não consegui gerar um exercício válido agora. Tente de novo ou mude o tema.")
