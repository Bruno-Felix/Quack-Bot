"""Hook PreToolUse do guardião de dados (vale para a sessão principal e para todos os subagentes).

Garante que nenhum dado seja alterado sem confirmação explícita do usuário:

- Edit/Write direto em arquivo de banco (.db, .sqlite...)          -> deny
- Edit/Write que muda linhas sensíveis em código                   -> ask
  (schema, nome do arquivo de banco, regra de pontuação, DELETE/DROP)
- Bash/PowerShell que apaga, move ou escreve em um .db do projeto  -> ask
  (cópias em pastas temporárias/scratchpad são liberadas)
- git clean com -x (apagaria os .db, que são ignorados pelo git)   -> ask

Lê o JSON do evento no stdin e responde com JSON no stdout (permissionDecision).
"""

import json
import os
import re
import sys

EXTENSOES_BANCO = (".db", ".sqlite", ".sqlite3", ".db-journal", ".db-wal", ".db-shm")

# Linhas de código que mexem na estrutura ou no significado dos dados.
PADROES_SENSIVEIS = [
    (re.compile(r"\b(CREATE|ALTER|DROP)\s+TABLE\b", re.I), "schema de tabela"),
    (re.compile(r"\bDELETE\s+FROM\b", re.I), "DELETE de dados"),
    (re.compile(r"\b\w*_DB\s*=\s*['\"][^'\"]*\.db['\"]"), "nome do arquivo de banco"),
    # Nome do banco montado por partes em src/utils/bancos.py (quack_bet_{ano}_{competicao}[_{sufixo}].db):
    # trocar qualquer uma delas troca o arquivo que o bot abre (ex.: a virada de temporada).
    (re.compile(r"\bTEMPORADA_(QUACK_BET|TIERLIST|COPA)\s*=(?!=)"), "temporada ativa de banco"),
    (re.compile(r"\b(COMPETICAO_\w+|SUFIXO_TIERLIST|PASTA_QUACK_BET)\s*=(?!=)"), "nome/pasta do banco"),
    (re.compile(r"\bpartes\s*=\s*\[\s*['\"]quack_bet['\"]"), "padrão do nome do arquivo de banco"),
    (re.compile(r"\bFAIXAS_POR_TEMPORADA\b"), "regra de pontuação"),
]

# Comandos de shell que alteram arquivos ou dados.
PADRAO_ARQUIVO = re.compile(
    r"(^|[\s;&|(])(rm|del|erase|mv|move|ren|rename|Remove-Item|Move-Item|Rename-Item|"
    r"Clear-Content|Set-Content|Out-File|truncate)\b",
    re.I,
)
PADRAO_SQL_ESCRITA = re.compile(
    r"\b(UPDATE\s+\w+\s+SET|DELETE\s+FROM|INSERT\s+(OR\s+\w+\s+)?INTO|REPLACE\s+INTO|"
    r"DROP\s+TABLE|ALTER\s+TABLE|CREATE\s+TABLE|VACUUM)\b",
    re.I,
)
PADRAO_COPIA = re.compile(r"(^|[\s;&|(])(cp|copy|Copy-Item|xcopy|robocopy)\b", re.I)
PADRAO_REDIRECIONA_DB =re.compile(r">>?\s*\S*\.db\b", re.I)
PADRAO_CAMINHO_DB = re.compile(r"[^\s'\"<>|;&()]*\.(db|sqlite3?)\b", re.I)
PADRAO_GIT_CLEAN_X = re.compile(r"\bgit\s+clean\b[^;&|]*\s-\w*x", re.I)

MARCAS_TEMPORARIAS = ("\\temp\\", "/temp/", "/tmp/", "scratchpad", "\\tmp\\")


def responder(decisao, motivo):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decisao,
            "permissionDecisionReason": f"[Guardião de dados] {motivo}",
        }
    }))
    sys.exit(0)


def linhas_sensiveis(texto):
    achadas = set()
    for linha in (texto or "").splitlines():
        for padrao, descricao in PADROES_SENSIVEIS:
            if padrao.search(linha):
                achadas.add((descricao, linha.strip()))
    return achadas


def ler_arquivo(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            return arquivo.read()
    except OSError:
        return ""


def verificar_edicao(nome_ferramenta, entrada):
    caminho = entrada.get("file_path") or ""
    if caminho.lower().endswith(EXTENSOES_BANCO):
        responder("deny", f"Escrita direta em arquivo de banco bloqueada: {caminho}")

    if nome_ferramenta == "Edit":
        antes, depois = entrada.get("old_string", ""), entrada.get("new_string", "")
    else:
        antes, depois = ler_arquivo(caminho), entrada.get("content", "")

    diferenca = linhas_sensiveis(antes) ^ linhas_sensiveis(depois)
    if diferenca:
        tipos = sorted({descricao for descricao, _ in diferenca})
        responder("ask", f"A edição em {os.path.basename(caminho)} muda {', '.join(tipos)}. "
                         "Confirme que isso foi pedido e aprovado.")


def caminho_temporario(caminho):
    caminho = caminho.lower()
    return any(marca in caminho for marca in MARCAS_TEMPORARIAS)


def verificar_comando(comando):
    if PADRAO_GIT_CLEAN_X.search(comando):
        responder("ask", "git clean com -x apaga arquivos ignorados, incluindo os bancos .db.")

    caminhos_db = [m.group(0) for m in PADRAO_CAMINHO_DB.finditer(comando)]
    if not caminhos_db or all(caminho_temporario(c) for c in caminhos_db):
        return

    if PADRAO_ARQUIVO.search(comando) or PADRAO_REDIRECIONA_DB.search(comando):
        responder("ask", "O comando apaga, move ou sobrescreve um banco .db do projeto.")
    # Copiar o banco para uma pasta temporária é livre; copiar algo POR CIMA de um banco do projeto, não.
    if PADRAO_COPIA.search(comando) and not caminho_temporario(caminhos_db[-1]):
        responder("ask", "O comando copia algo por cima de um banco .db do projeto.")
    if PADRAO_SQL_ESCRITA.search(comando):
        responder("ask", "O comando executa SQL de escrita/estrutura em um banco .db do projeto.")


def main():
    bruto = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    try:
        evento = json.loads(bruto)
    except ValueError:
        if ".db" in bruto:
            responder("ask", "Não consegui ler o evento do hook e ele menciona um banco .db.")
        return

    nome_ferramenta = evento.get("tool_name", "")
    entrada = evento.get("tool_input") or {}

    if nome_ferramenta in ("Edit", "Write"):
        verificar_edicao(nome_ferramenta, entrada)
    elif nome_ferramenta in ("Bash", "PowerShell"):
        verificar_comando(entrada.get("command", ""))


if __name__ == "__main__":
    main()
