"""Descobre o que um comando de shell altera, para o guardião de dados avaliar o alvo e não o texto todo.

Entende o suficiente de Bash e PowerShell: variáveis simples, "cd", "for", heredoc, "bash -c", $(...) e
redirecionamento. Não executa nada. Quando não consegue saber o alvo, devolve INCERTO, e o guardião pergunta.
"""

import os
import re

INCERTO = "<incerto>"
TEMP = "c:/temp"

APAGAR = {"rm", "del", "erase", "rmdir", "rd", "unlink", "shred", "truncate", "remove-item", "clear-content",
          "set-content", "add-content", "out-file", "tee", "tee-object"}
MOVER = {"mv", "move", "ren", "rename", "move-item", "rename-item"}
COPIAR = {"cp", "copy", "copy-item", "xcopy", "robocopy", "install", "rsync"}
PREFIXOS = {"sudo", "env", "command", "exec", "time", "nohup", "do", "then", "else", "if", "while", "until", "!",
            "{", "&"}
INTERPRETADORES = {"bash", "sh", "eval", "powershell", "pwsh", "cmd"}

PADRAO_HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?)(?:\n[ \t]*\2[ \t]*(?=\n|$|\))|\Z)", re.S)
PADRAO_ATRIBUICAO = re.compile(r"^\$?(\w+)\s*=\s*(.*)$", re.S)
PADRAO_VARIAVEL = re.compile(r"\$\{?(?:env:)?(\w+)\}?", re.I)
PADRAO_SUBSTITUICAO = re.compile(r"\$\(((?:[^()]|\([^()]*\))*)\)|`([^`]*)`")
PADRAO_CYGPATH = re.compile(r"^\s*cygpath\s+(?:-\w+\s+)*(.+?)\s*$", re.S)


def separar_heredocs(comando):
    """Devolve (comando sem o corpo dos heredocs, lista de corpos)."""
    corpos = []

    def guardar(achado):
        corpos.append(achado.group(4))
        return achado.group(3) + "\n"

    return PADRAO_HEREDOC.sub(guardar, comando), corpos


def fim_substituicao(comando, inicio):
    """Posição logo depois do ")" que fecha o "$(" em inicio."""
    fim, nivel = inicio + 2, 1
    while fim < len(comando) and nivel:
        nivel += {"(": 1, ")": -1}.get(comando[fim], 0)
        fim += 1
    return fim


def dividir(comando):
    """Divide em comandos simples. Cada um é (palavras, redirecionamentos, recebe de um pipe)."""
    comandos, palavras, destinos = [], [], []
    atual, aspas, tem_palavra, redireciona, pipe = "", None, False, False, False
    i = 0

    def fechar_palavra():
        nonlocal atual, tem_palavra, redireciona
        if tem_palavra:
            (destinos if redireciona else palavras).append(atual)
            redireciona = False
        atual, tem_palavra = "", False

    def fechar_comando(proximo_recebe_pipe=False):
        nonlocal palavras, destinos, pipe, redireciona
        fechar_palavra()
        if palavras or destinos:
            comandos.append((palavras, destinos, pipe))
        palavras, destinos, pipe, redireciona = [], [], proximo_recebe_pipe, False

    while i < len(comando):
        c = comando[i]
        if aspas:
            if c == aspas:
                aspas = None
            elif aspas == '"' and comando.startswith("$(", i):
                fim = fim_substituicao(comando, i)
                atual += comando[i:fim]
                i = fim
                continue
            else:
                atual += c
        elif c in "'\"":
            aspas, tem_palavra = c, True
        elif comando.startswith("$(", i):
            fim = fim_substituicao(comando, i)
            atual, tem_palavra = atual + comando[i:fim], True
            i = fim
            continue
        elif c == "\\" and comando[i + 1:i + 2] == "\n":
            i += 1
        elif c == "#" and not tem_palavra:
            while i < len(comando) and comando[i] != "\n":
                i += 1
            continue
        elif c == ">":
            if atual.isdigit():
                atual, tem_palavra = "", False
            fechar_palavra()
            while comando[i + 1:i + 2] in (">", "|"):
                i += 1
            if comando[i + 1:i + 2] == "&":
                i += 2
            else:
                redireciona = True
        elif c == "|":
            dobrado = comando[i + 1:i + 2] == "|"
            fechar_comando(not dobrado)
            i += dobrado
        elif c in ";\n()" or c == "&":
            fechar_comando()
        elif c.isspace():
            fechar_palavra()
        else:
            atual, tem_palavra = atual + c, True
        i += 1
    fechar_comando()
    return comandos


def expandir(texto, variaveis):
    """Troca variáveis e substituições conhecidas pelo valor. O que não se sabe vira INCERTO."""
    def substituir(achado):
        interno = achado.group(1) or achado.group(2) or ""
        if re.match(r"\s*mktemp\b", interno):
            return TEMP + "/mktemp"
        if re.match(r"\s*pwd\s*$", interno):
            return variaveis.get("PWD", INCERTO)
        cygpath = PADRAO_CYGPATH.match(interno)
        return expandir(cygpath.group(1).strip("'\""), variaveis) if cygpath else INCERTO

    anterior = None
    while anterior != texto:
        anterior, texto = texto, PADRAO_SUBSTITUICAO.sub(substituir, texto)
    # Uma variável de "for" guarda vários valores, um por linha: devolve uma linha para cada combinação.
    achado = PADRAO_VARIAVEL.search(texto)
    if not achado:
        return texto
    antes, depois = texto[:achado.start()], expandir(texto[achado.end():], variaveis)
    valores = variaveis.get(achado.group(1).upper(), INCERTO).split("\n")
    return "\n".join(antes + valor + fim for valor in valores for fim in depois.split("\n"))


def normalizar(caminho, pasta_atual):
    """Caminho absoluto, em minúsculas e com "/", sem consultar o disco."""
    caminho = caminho.strip("'\"").replace("\\", "/")
    caminho = re.sub(r"^/([a-zA-Z])(?=/|$)", r"\1:", caminho)
    caminho = re.sub(r"^/tmp(?=/|$)", TEMP, caminho)
    if caminho.startswith(INCERTO):
        return caminho.lower()
    if not re.match(r"^([a-zA-Z]:|/|~)", caminho):
        caminho = pasta_atual + "/" + caminho
    return os.path.normpath(caminho).replace("\\", "/").lower()


def argumentos(palavras):
    return [p for p in palavras if not p.startswith("-") and not re.fullmatch(r"/[a-zA-Z]", p)]


def valor_opcao(palavras, *opcoes):
    for i, palavra in enumerate(palavras[:-1]):
        if palavra.lower() in opcoes:
            return palavras[i + 1]
    return None


def analisar(comando, pasta_atual, variaveis=None):
    """Lista as alterações do comando: [(ação, alvo absoluto, origens)].

    Ações: "apaga", "copia", "redireciona" e "sqlite" (alvo aberto pela linha de comando do sqlite3).
    """
    pasta = normalizar(pasta_atual, "")
    # Uma cópia por chamada: o que muda dentro de um "bash -c" não vale fora dele.
    variaveis = {"TEMP": TEMP, "TMP": TEMP, "TMPDIR": TEMP, **(variaveis or {}), "PWD": pasta}
    texto, _ = separar_heredocs(comando)
    achados, origem_pipe = [], []

    def absolutos(palavra):
        return [normalizar(p, pasta) for p in palavra.split("\n")]

    def registrar(acao, palavra, origens=()):
        achados.extend((acao, alvo, list(origens)) for alvo in absolutos(palavra))

    for palavras, destinos, recebe_pipe in dividir(texto):
        for palavra in palavras + destinos:
            for achado in PADRAO_SUBSTITUICAO.finditer(palavra):
                achados += analisar(achado.group(1) or achado.group(2) or "", pasta, variaveis)

        while palavras and palavras[0].lower() in PREFIXOS:
            palavras = palavras[1:]
        if palavras[:1] == ["export"]:
            palavras = palavras[1:]

        # Atribuições: VAR=valor (Bash) e $var = valor (PowerShell).
        if len(palavras) >= 3 and palavras[0].startswith("$") and palavras[1] == "=":
            palavras = [f"{palavras[0]}={' '.join(palavras[2:])}"]
        while palavras and PADRAO_ATRIBUICAO.match(palavras[0]):
            nome, valor = PADRAO_ATRIBUICAO.match(palavras[0]).groups()
            variaveis[nome.upper()] = expandir(valor, variaveis)
            palavras = palavras[1:]

        if len(palavras) >= 3 and palavras[0] == "for" and palavras[2] == "in":
            variaveis[palavras[1].upper()] = "\n".join(expandir(p, variaveis) for p in palavras[3:])
            continue

        palavras = [expandir(p, variaveis) for p in palavras]
        for destino in destinos:
            registrar("redireciona", expandir(destino, variaveis))
        if not palavras:
            continue

        nome = re.sub(r"\.exe$", "", palavras[0].replace("\\", "/").split("/")[-1].lower())
        resto = palavras[1:]

        if nome in ("cd", "pushd", "set-location"):
            if argumentos(resto):
                pasta = absolutos(argumentos(resto)[0])[0]
                variaveis["PWD"] = pasta
        elif nome in INTERPRETADORES:
            achados += analisar(" ".join(argumentos(resto)), pasta, variaveis)
        elif nome == "xargs":
            executado = [p for p in resto if p.lower() in APAGAR | MOVER | COPIAR]
            if executado:
                for palavra in origem_pipe or [INCERTO]:
                    registrar("apaga", palavra)
        elif nome == "find":
            if "-delete" in resto or any(p.lower() in APAGAR | MOVER for p in resto):
                filtro = valor_opcao(resto, "-name", "-iname", "-path")
                for raiz in [p for p in resto[:1] if not p.startswith("-")] or ["."]:
                    registrar("apaga", f"{raiz}/{filtro}" if filtro else raiz)
        elif nome in APAGAR:
            alvos = argumentos(resto)
            if not alvos and recebe_pipe:
                alvos = origem_pipe or [INCERTO]
            for alvo in alvos:
                registrar("apaga", alvo)
        elif nome in MOVER:
            for alvo in argumentos(resto):
                registrar("apaga", alvo)
        elif nome in COPIAR:
            destino = valor_opcao(resto, "-destination", "-t")
            alvos = argumentos(resto)
            if destino is None and alvos:
                destino = alvos[-1]
            if destino:
                origens = [o for p in alvos if p != destino for o in absolutos(p)]
                registrar("copia", destino, origens)
        elif nome == "dd":
            for palavra in resto:
                if palavra.startswith("of="):
                    registrar("apaga", palavra[3:])
        elif nome == "sqlite3" and argumentos(resto):
            registrar("sqlite", argumentos(resto)[0])

        origem_pipe = argumentos(resto)
    return achados
