"""Hook PermissionRequest: aprova sozinho a edição da documentação que fica dentro de .claude/.

O Claude Code protege a pasta .claude/ inteira e pergunta a cada edição, mesmo com Edit e Write liberados
nas configurações. Este hook responde "allow" só para os .md de documentação e do registro da esteira.
Agentes, hooks, skills e configurações continuam perguntando.
"""

import json
import os
import sys

PASTAS_LIBERADAS = (".claude/rules", ".claude/esteira/execucoes")


def normalizar(caminho):
    return os.path.normcase(os.path.realpath(caminho))


def documentacao_liberada(caminho, raiz):
    caminho = normalizar(os.path.join(raiz, caminho))
    pastas = {normalizar(os.path.join(raiz, pasta)) for pasta in PASTAS_LIBERADAS}
    return caminho.endswith(".md") and os.path.dirname(caminho) in pastas


def main():
    evento = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    if evento.get("tool_name") not in ("Edit", "Write"):
        return

    caminho = (evento.get("tool_input") or {}).get("file_path") or ""
    raiz = os.environ.get("CLAUDE_PROJECT_DIR") or evento.get("cwd") or os.getcwd()
    if caminho and documentacao_liberada(caminho, raiz):
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {"behavior": "allow"},
            }
        }))


if __name__ == "__main__":
    main()
