# Como testar sem tocar no Discord nem nos bancos reais

O projeto não tem testes automatizados. Este guia carrega os Cogs e abre o site numa cópia temporária do projeto.

## Cuidados

- **Nunca rode nem importe `main.py`.** Ele chama `bot.run` ao ser importado: conecta o bot real e sincroniza os comandos.
- **Mudar o diretório de trabalho não protege os bancos.** `src/utils/bancos.py` calcula os caminhos pela pasta do próprio código (`RAIZ_PROJETO`). Importar um módulo do projeto usa os bancos do projeto, de onde quer que o script rode.
- **Carregar os Cogs grava nos bancos.** Cria os da temporada ativa, se não existirem, e zera as tentativas do guess.
- **Copie o projeto inteiro**, com `data/`, sem `.git` (numa worktree, aponta para o repositório real) nem `.env` (token de produção).
- **Pare o bot local antes**, para não copiar um banco no meio de uma gravação.

Este guia vale no lugar das instruções de `.claude/agents/testador.md` que protegem os bancos pelo diretório de trabalho.

## Script

Salve como `testar_bot.py` **fora do projeto** e rode com as dependências do `requirements.txt` instaladas:

```
python testar_bot.py "C:/caminho/do/Quack-Bot"
python testar_bot.py "C:/caminho/do/Quack-Bot" --abrir-site
```

Com `--abrir-site`, o site fica no ar até você apertar Enter.

```python
"""Carrega os Cogs e abre o site numa cópia temporária do projeto, sem login no Discord."""
import argparse
import asyncio
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

NOME_NA_COPIA = "_testar_bot.py"
FORA_DA_COPIA = (".git", ".env", ".venv", "venv", "env", "__pycache__", "backup_bancos")
VARIAVEIS_REMOVIDAS = ("DISCORD_TOKEN", "PYTHONPATH")
PAGINAS = (
    "/", "/jogos", "/projecao", "/projecao/votos",
    "/2026", "/2026/jogos", "/2026/projecao",
    "/copa", "/copa/jogos",
)


def porta_livre():
    with socket.socket() as conexao:
        conexao.bind(("127.0.0.1", 0))
        return conexao.getsockname()[1]


def hashes_dos_bancos(projeto):
    arquivos = [a for a in (projeto / "data").rglob("*") if a.is_file()]
    arquivos += projeto.glob("*.db")
    return {
        str(a.relative_to(projeto)): hashlib.sha256(a.read_bytes()).hexdigest()
        for a in sorted(arquivos)
    }


# ---------- No projeto original: copia, chama o teste e compara os bancos ----------

def testar_em_copia(projeto, abrir_site):
    if not (projeto / "src" / "utils" / "bancos.py").is_file():
        sys.exit(f"ERRO: {projeto} não é a pasta do Quack Bot.")

    antes = hashes_dos_bancos(projeto)
    if not antes:
        sys.exit(f"ERRO: nenhum banco em {projeto / 'data'}.")

    temporaria = Path(tempfile.mkdtemp(prefix="quack_teste_")).resolve()
    try:
        copia = temporaria / "Quack-Bot"
        shutil.copytree(projeto, copia, ignore=shutil.ignore_patterns(*FORA_DA_COPIA))
        shutil.copyfile(__file__, copia / NOME_NA_COPIA)
        print(f"Cópia: {copia}")

        ambiente = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_REMOVIDAS}
        ambiente.update(
            PYTHONUTF8="1",
            SITE_PORT=str(porta_livre()),
            SITE_CACHE_SECONDS="0",
            SITE_LIMITE_POR_MINUTO="0",
        )
        comando = [sys.executable, NOME_NA_COPIA, str(projeto), "--na-copia"]
        if abrir_site:
            comando.append("--abrir-site")
        codigo = subprocess.run(comando, cwd=copia, env=ambiente).returncode
    finally:
        shutil.rmtree(temporaria, ignore_errors=True)

    depois = hashes_dos_bancos(projeto)
    alterados = sorted(a for a in antes.keys() | depois.keys() if antes.get(a) != depois.get(a))
    if alterados:
        print("FALHOU: bancos do projeto alterados: " + ", ".join(alterados))
    else:
        print(f"OK: {len(antes)} arquivos de banco do projeto com o mesmo hash.")

    passou = codigo == 0 and not alterados
    print("RESULTADO: " + ("PASSOU" if passou else "FALHOU"))
    return 0 if passou else 1


# ---------- Dentro da cópia ----------

def conferir_copia(original):
    from src.utils import bancos

    raiz = Path(__file__).resolve().parent
    if bancos.RAIZ_PROJETO != raiz or raiz == original:
        sys.exit(f"ERRO: os bancos apontam para {bancos.RAIZ_PROJETO}, fora da cópia.")
    if (raiz / ".env").exists() or (raiz / ".git").exists():
        sys.exit("ERRO: a cópia não pode ter .env nem .git.")

    bancos.preparar_pastas()
    print(f"OK: bancos.RAIZ_PROJETO = {bancos.RAIZ_PROJETO}")


async def testar_cogs():
    import discord
    from discord.ext import commands

    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
    # "async with" prepara o bot sem conectar. Nunca chame run, start, login nem tree.sync.
    async with bot:
        for arquivo in sorted(Path("commands").glob("*.py")):
            print(f"- {arquivo.stem}")
            await bot.load_extension(f"commands.{arquivo.stem}")

        await asyncio.sleep(1)  # deixa terminar o que os Cogs iniciam na carga
        if bot.get_cog("Site").runner is None:
            raise RuntimeError("o Cog Site não conseguiu abrir a porta")

        barras = sorted(c.name for c in bot.tree.get_commands())
        prefixo = sorted(c.name for c in bot.commands if c.name != "help")
        print(f"OK: {len(bot.extensions)} Cogs carregados")
        print(f"{len(barras)} comandos slash: {', '.join(barras)}")
        print(f"{len(prefixo)} comandos com !: {', '.join(prefixo)}")


async def testar_site(abrir_site):
    from aiohttp import ClientSession, web
    from src.site.rotas import criar_app

    bot_falso = SimpleNamespace(guilds=[])
    porta = porta_livre()
    endereco = f"http://127.0.0.1:{porta}"
    runner = web.AppRunner(criar_app(bot_falso))
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", porta).start()

        falhas = []
        async with ClientSession() as sessao:
            for pagina in PAGINAS:
                async with sessao.get(endereco + pagina) as resposta:
                    await resposta.read()
                    print(f"{resposta.status} {pagina}")
                    if resposta.status != 200:
                        falhas.append(pagina)
        if falhas:
            raise RuntimeError("páginas com erro: " + ", ".join(falhas))
        print(f"OK: {len(PAGINAS)} páginas do site")

        if abrir_site:
            print(f"Site em {endereco}. Aperte Enter para encerrar.", flush=True)
            await asyncio.to_thread(sys.stdin.readline)
    finally:
        await runner.cleanup()


async def testar(abrir_site):
    await testar_cogs()
    await testar_site(abrir_site)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projeto", type=Path)
    parser.add_argument("--abrir-site", action="store_true")
    parser.add_argument("--na-copia", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    projeto = args.projeto.resolve()

    if args.na_copia:
        conferir_copia(projeto)
        asyncio.run(testar(args.abrir_site))
        return 0
    return testar_em_copia(projeto, args.abrir_site)


if __name__ == "__main__":
    sys.exit(main())
```

## O que o script confere

1. `bancos.RAIZ_PROJETO` é a pasta da cópia. Se não for, ele para antes de carregar os Cogs.
2. Todos os Cogs de `commands/` carregam sem login.
3. As páginas principais do site respondem 200, com um bot falso (`guilds=[]`). Os jogadores aparecem como "Usuário desconhecido".
4. Os bancos do projeto têm o mesmo hash antes e depois, e nenhum foi criado.

No fim, a cópia é apagada e a última linha é `RESULTADO: PASSOU` ou `RESULTADO: FALHOU`.

- As páginas de 2026 e da Copa precisam dos bancos em `data/`.
- O Cog do site abre a porta em todas as interfaces. Se o firewall do Windows perguntar, pode recusar.
- Para testar uma regra, acrescente as chamadas em `testar()`, que só roda dentro da cópia.

## O que fica sem testar

Envio de mensagens, reações, permissões e sincronização de comandos no Discord, a ESPN a partir da Square Cloud, o agendador e os bancos de produção.
