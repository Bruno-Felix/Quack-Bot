"""Hook PreToolUse usado no frontmatter dos subagentes da esteira.

Limita onde cada agente pode escrever (Edit/Write). Os caminhos são relativos à raiz do projeto
e usam fnmatch ("*" também casa "/").

Uso:
    restringir_escrita.py --permitir "src/*" "commands/*" --bloquear "src/site/*" [--fora-do-projeto]

--fora-do-projeto libera escrita fora da pasta do projeto (scratchpad/temp), usada pelo testador.
"""

import argparse
import fnmatch
import json
import os
import sys


def responder_negado(motivo):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"[Esteira] {motivo}",
        }
    }))
    sys.exit(0)


def normalizar(caminho):
    return os.path.normcase(os.path.abspath(caminho)).replace("\\", "/")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--permitir", nargs="*", default=[])
    parser.add_argument("--bloquear", nargs="*", default=[])
    parser.add_argument("--fora-do-projeto", action="store_true")
    args = parser.parse_args()

    evento = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    if evento.get("tool_name") not in ("Edit", "Write", "NotebookEdit"):
        return

    entrada = evento.get("tool_input") or {}
    caminho = entrada.get("file_path") or entrada.get("notebook_path") or ""
    if not caminho:
        return

    raiz = os.environ.get("CLAUDE_PROJECT_DIR") or evento.get("cwd") or os.getcwd()
    raiz_norm, caminho_norm = normalizar(raiz), normalizar(os.path.join(raiz, caminho))

    if not caminho_norm.startswith(raiz_norm + "/"):
        if args.fora_do_projeto:
            return
        responder_negado(f"Este agente não pode escrever fora do projeto: {caminho}")

    relativo = caminho_norm[len(raiz_norm) + 1:]
    bloqueado = any(fnmatch.fnmatch(relativo, normalizar_padrao(p)) for p in args.bloquear)
    permitido = any(fnmatch.fnmatch(relativo, normalizar_padrao(p)) for p in args.permitir)

    if bloqueado or not permitido:
        responder_negado(
            f"Este agente não pode escrever em {relativo}. "
            f"Permitido: {', '.join(args.permitir) or 'nada no projeto'}"
            + (f"; bloqueado: {', '.join(args.bloquear)}" if args.bloquear else "")
            + ". Se a mudança for necessária, registre em 'Fora do escopo' ou devolva ao orquestrador."
        )


def normalizar_padrao(padrao):
    return os.path.normcase(padrao).replace("\\", "/")


if __name__ == "__main__":
    main()
