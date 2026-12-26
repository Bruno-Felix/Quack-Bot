"""Hook PreToolUse do guardião de dados (vale para a sessão principal e para todos os subagentes).

Garante que nenhum dado seja alterado sem confirmação explícita do usuário:

- Edit/Write direto em arquivo de banco (.db, .sqlite...)          -> deny
- Edit/Write que muda linhas sensíveis em código                   -> ask
  (schema, nome do arquivo de banco, regra de pontuação, DELETE/DROP)
  (documentação .md e arquivos em pastas temporárias são liberados)
- Bash/PowerShell que apaga, move ou escreve em um .db do projeto
  ou na pasta data/                                              -> ask
  (vale o alvo do comando, ver alvos_comando.py; pastas temporárias são liberadas)
- git clean com -x (apagaria os .db, que são ignorados pelo git)   -> ask

Lê o JSON do evento no stdin e responde com JSON no stdout (permissionDecision).
"""

import json
import os
import re
import sys

from alvos_comando import INCERTO, analisar, normalizar, separar_heredocs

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

# Comandos de shell e código que alteram arquivos ou dados.
PADRAO_SQL_ESCRITA = re.compile(
    r"\b(UPDATE\s+\w+\s+SET|DELETE\s+FROM|INSERT\s+(OR\s+\w+\s+)?INTO|REPLACE\s+INTO|"
    r"DROP\s+TABLE|ALTER\s+TABLE|CREATE\s+TABLE|VACUUM)\b",
    re.I,
)
PADRAO_CAMINHO_DB = re.compile(r"[^\s'\"<>|;&()]*\.(db|sqlite3?)\b", re.I)
PADRAO_GIT_CLEAN_X = re.compile(r"\bgit\s+clean\b[^;&|]*\s-\w*x", re.I)

PADRAO_ALVO_DB = re.compile(r"\.(db|sqlite3?)(-journal|-wal|-shm)?$", re.I)
# data/ de qualquer cópia do projeto (principal ou worktree). src/data/ tem só JSONs.
PADRAO_PASTA_DATA = re.compile(r"/quack-bot(/[^/]+)?(?<!/src)/data(/|$)", re.I)
PADRAO_BANCO_NO_CODIGO = re.compile(r"\bdata[/\\]+[^'\"\n]*\.(db|sqlite3?)\b|quack-bot[^'\"\n]*\.(db|sqlite3?)\b", re.I)
PADRAO_ARQUIVO_NO_CODIGO = re.compile(
    r"\b(os\.(remove|unlink|rename|replace|truncate)|shutil\.(move|rmtree|copy\w*)|\.unlink\(|\.write_bytes\()")
PADRAO_CODIGO_NA_LINHA = re.compile(r"\s-c\s+(['\"])(.*?)(?<!\\)\1", re.S)

MARCAS_TEMPORARIAS = ("/temp/", "/tmp/", "/scratchpad/", "/chat-scratch/")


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

    if caminho.lower().endswith(".md"):  # documentação não muda dados
        return
    if caminho_temporario(caminho):  # script de teste: só importa se mexer num banco do projeto
        verificar_codigo(entrada.get("new_string") or entrada.get("content") or "")
        return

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
    caminho = os.path.normpath(caminho).replace("\\", "/").lower() + "/"
    return any(marca in caminho for marca in MARCAS_TEMPORARIAS)


def alvo_de_dados(alvo, raiz):
    """O alvo é um banco fora das pastas temporárias, a pasta data/ ou uma pasta que a contém?"""
    if caminho_temporario(alvo):
        return False
    data = raiz + "/data"
    if alvo.endswith("/*"):
        alvo = alvo[:-2]
    return bool(PADRAO_ALVO_DB.search(alvo) or PADRAO_PASTA_DATA.search(alvo)
                or alvo == data or data.startswith(alvo.rstrip("/") + "/"))


def cita_banco_do_projeto(texto):
    return any(not caminho_temporario(m.group(0)) for m in PADRAO_CAMINHO_DB.finditer(texto))


def verificar_codigo(codigo):
    """Código fora do projeto (python -c, heredoc, script temporário): só importa se citar um banco do projeto."""
    if not PADRAO_BANCO_NO_CODIGO.search(codigo):
        return
    if PADRAO_SQL_ESCRITA.search(codigo):
        responder("ask", "O código executa SQL de escrita/estrutura em um banco .db do projeto.")
    if PADRAO_ARQUIVO_NO_CODIGO.search(codigo):
        responder("ask", "O código apaga, move ou sobrescreve um banco .db do projeto.")


def verificar_comando(comando, pasta_atual, raiz):
    if PADRAO_GIT_CLEAN_X.search(comando):
        responder("ask", "git clean com -x apaga arquivos ignorados, incluindo os bancos .db.")

    texto, heredocs = separar_heredocs(comando)
    raiz = normalizar(raiz, "")
    for acao, alvo, origens in analisar(comando, pasta_atual):
        # Alvo desconhecido (variável, saída de outro comando): na dúvida, pergunta se houver banco no comando.
        perigoso = cita_banco_do_projeto(texto) if alvo.startswith(INCERTO) else alvo_de_dados(alvo, raiz)
        if acao == "sqlite":
            if perigoso and PADRAO_SQL_ESCRITA.search(comando):
                responder("ask", "O comando executa SQL de escrita/estrutura em um banco .db do projeto.")
        elif acao == "copia":
            leva_banco = any(PADRAO_ALVO_DB.search(o) for o in origens) and not caminho_temporario(alvo)
            # Copiar arquivos para a raiz do projeto não troca nenhum banco, a menos que um deles seja um banco.
            if leva_banco or (perigoso and not raiz.startswith(alvo)):
                responder("ask", "O comando copia algo por cima de um banco .db do projeto.")
        elif perigoso:
            responder("ask", "O comando apaga, move ou sobrescreve um banco .db do projeto.")

    for codigo in heredocs + [m.group(2) for m in PADRAO_CODIGO_NA_LINHA.finditer(texto)]:
        verificar_codigo(codigo)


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
        pasta_atual = evento.get("cwd") or os.getcwd()
        comando = entrada.get("command", "")
        try:
            verificar_comando(comando, pasta_atual, os.environ.get("CLAUDE_PROJECT_DIR") or pasta_atual)
        except Exception as erro:  # um hook que falha deixaria o comando passar
            if cita_banco_do_projeto(comando):
                responder("ask", f"Não consegui analisar o comando ({erro!r}) e ele menciona um banco .db.")


if __name__ == "__main__":
    main()
