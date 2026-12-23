"""Script de configuração do Orca (ver orca.yaml): prepara uma worktree nova para a esteira.

Copia do projeto principal os bancos de data/ e as permissões locais do Claude Code. Não instala
dependências: as worktrees usam o mesmo Python do projeto principal. Os bancos originais são abertos
em modo somente leitura, e o que já existe na worktree não é sobrescrito. O .env nunca é copiado: o
token do Discord é de produção.

O Orca informa as pastas em ORCA_ROOT_PATH (projeto principal) e ORCA_WORKTREE_PATH (worktree).
"""

import os
import shutil
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

PERMISSOES_LOCAIS = Path(".claude/settings.local.json")


def ler_pasta(variavel):
    valor = os.environ.get(variavel)
    if not valor:
        sys.exit(f"[worktree] ERRO: a variável {variavel} não foi definida. Rode este script pelo Orca.")
    pasta = Path(valor).resolve()
    if not pasta.is_dir():
        sys.exit(f"[worktree] ERRO: a pasta de {variavel} não existe: {pasta}")
    return pasta


def copiar_banco(origem, destino):
    # Copia para um arquivo parcial antes, para uma falha no meio não deixar um banco incompleto.
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    parcial.unlink(missing_ok=True)
    with closing(sqlite3.connect(f"{origem.as_uri()}?mode=ro", uri=True)) as leitura:
        with closing(sqlite3.connect(parcial)) as copia:
            leitura.backup(copia)
    parcial.replace(destino)


def copiar_bancos(raiz, worktree):
    origens = sorted((raiz / "data").rglob("*.db"))
    if not origens:
        print("[worktree] AVISO: nenhum banco encontrado em data/ do projeto principal.")
    for origem in origens:
        relativo = origem.relative_to(raiz)
        destino = worktree / relativo
        if destino.exists():
            print(f"[worktree] Já existe, mantido: {relativo}")
            continue
        copiar_banco(origem, destino)
        print(f"[worktree] Banco copiado: {relativo}")


def copiar_permissoes(raiz, worktree):
    origem, destino = raiz / PERMISSOES_LOCAIS, worktree / PERMISSOES_LOCAIS
    if not origem.exists() or destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(origem, destino)
    print(f"[worktree] Permissões copiadas: {PERMISSOES_LOCAIS}")


def main():
    raiz, worktree = ler_pasta("ORCA_ROOT_PATH"), ler_pasta("ORCA_WORKTREE_PATH")
    if raiz == worktree:
        sys.exit("[worktree] ERRO: a worktree é o próprio projeto principal. Nada foi feito.")

    copiar_bancos(raiz, worktree)
    copiar_permissoes(raiz, worktree)
    print("[worktree] Pronto. O .env não foi copiado (token de produção): não rode o bot aqui.")


if __name__ == "__main__":
    main()
