"""Executa o código do aluno contra os testes, em um subprocesso separado.

Proteções (para USO LOCAL E PESSOAL):
- processo separado (`python -I`), em pasta temporária que é apagada depois;
- `env` limpo: o subprocesso NÃO recebe GEMINI_API_KEY nem outras variáveis;
- timeout de 3 segundos por caso (o processo é morto se passar);
- saída truncada.
Isto NÃO é um sandbox de verdade: o código ainda enxerga o disco e a rede do
seu computador. Para publicar na internet seria preciso container/isolamento real.
"""
import os
import subprocess
import sys
import tempfile

from .config import TIMEOUT_CODIGO_S
from .schemas import CasoDeTeste

MAX_SAIDA = 300  # caracteres guardados de cada saída


def _env_limpo() -> dict:
    env = {}
    # No Windows o Python precisa de SYSTEMROOT para iniciar. Não tem segredo.
    if os.name == "nt" and "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def _norm(texto: str) -> str:
    return "\n".join(l.rstrip() for l in texto.strip().splitlines())


def _corta(texto: str) -> str:
    return texto if len(texto) <= MAX_SAIDA else texto[:MAX_SAIDA] + "...(cortado)"


def rodar_testes_codigo(codigo: str, testes: list[CasoDeTeste], timeout: float = TIMEOUT_CODIGO_S) -> dict:
    """Roda `codigo` uma vez por caso de teste (entrada -> saída). Devolve um resumo em dict."""
    casos = []
    estourou = False
    with tempfile.TemporaryDirectory(prefix="pnb_", ignore_cleanup_errors=True) as pasta:
        arquivo = os.path.join(pasta, "main.py")
        with open(arquivo, "w", encoding="utf-8") as f:
            f.write(codigo)
        for i, t in enumerate(testes, 1):
            caso = {"caso": i, "entrada": t.entrada, "esperado": t.saida_esperada}
            if estourou:  # depois de um timeout não perdemos mais tempo
                casos.append({**caso, "passou": False, "erro": "não executado (um caso anterior estourou o tempo)"})
                continue
            try:
                p = subprocess.run(
                    [sys.executable, "-I", "-X", "utf8", "main.py"],
                    input=t.entrada.encode("utf-8"), capture_output=True,
                    cwd=pasta, env=_env_limpo(), timeout=timeout,
                )
                obtido = p.stdout.decode("utf-8", "replace")
                erro = p.stderr.decode("utf-8", "replace").strip().splitlines()
                caso.update(
                    obtido=_corta(obtido.strip()),
                    erro=_corta(erro[-1]) if p.returncode != 0 and erro else "",
                    passou=p.returncode == 0 and _norm(obtido) == _norm(t.saida_esperada),
                )
            except subprocess.TimeoutExpired:
                estourou = True
                caso.update(passou=False, erro=f"tempo esgotado ({timeout:g}s): talvez haja um loop infinito")
            casos.append(caso)
    passaram = sum(c["passou"] for c in casos)
    return {"passou_tudo": passaram == len(casos), "passaram": passaram, "total": len(casos),
            "timeout": estourou, "casos": casos}
