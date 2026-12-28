"""Caminhos centralizados dos bancos SQLite (usado pelo bot e pelo site).

Os bancos do Quack Bet ficam todos em data/quack_bet/, um arquivo por ano e
competição, com o padrão:

    quack_bet_{ano}_{competicao}[_{sufixo}].db

Exemplos: quack_bet_2026_br.db, quack_bet_2026_br_tierlist.db, quack_bet_2026_copa.db.
Aniversário e guess ficam em data/aniversario/ e data/guess/.

Este módulo não importa nada de src/ para não gerar import circular.
"""
import re
import sqlite3
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_DADOS = RAIZ_PROJETO / "data"

PASTA_QUACK_BET = PASTA_DADOS / "quack_bet"
PASTA_ANIVERSARIO = PASTA_DADOS / "aniversario"
PASTA_GUESS = PASTA_DADOS / "guess"

COMPETICAO_BRASILEIRAO = "br"
COMPETICAO_COPA = "copa"
SUFIXO_TIERLIST = "tierlist"

# Temporada ativa do Quack Bet: o bot abre quack_bet_{ano}_br.db (criado vazio no
# start, se não existir); os bancos dos anos anteriores ficam intactos no disco.
TEMPORADA_QUACK_BET = 2027
# Única temporada da tierlist com escrita (votação e sincronização); as outras ficam só leitura.
TEMPORADA_TIERLIST = 2027
TEMPORADA_COPA = 2026

ARQUIVO_ANIVERSARIO_DB = "aniversario_bobo.db"
ARQUIVO_GUESS_DB = "game_guess.db"

CAMINHO_ANIVERSARIO = PASTA_ANIVERSARIO / ARQUIVO_ANIVERSARIO_DB
CAMINHO_GUESS = PASTA_GUESS / ARQUIVO_GUESS_DB

_PASTAS = (PASTA_QUACK_BET, PASTA_ANIVERSARIO, PASTA_GUESS)


def nome_banco(ano, competicao, sufixo=None):
    """Nome do arquivo: quack_bet_{ano}_{competicao}[_{sufixo}].db"""
    partes = ["quack_bet", str(int(ano)), competicao]
    if sufixo:
        partes.append(sufixo)
    return "_".join(partes) + ".db"


def caminho_banco(ano, competicao, sufixo=None):
    return PASTA_QUACK_BET / nome_banco(ano, competicao, sufixo)


def caminho_brasileirao(ano):
    return caminho_banco(ano, COMPETICAO_BRASILEIRAO)


def caminho_tierlist(ano):
    return caminho_banco(ano, COMPETICAO_BRASILEIRAO, SUFIXO_TIERLIST)


def caminho_copa(ano):
    return caminho_banco(ano, COMPETICAO_COPA)


CAMINHO_QUACK_BET = caminho_brasileirao(TEMPORADA_QUACK_BET)
CAMINHO_COPA = caminho_copa(TEMPORADA_COPA)
# Cópia dos jogos adiados que o bot apaga (um JSON por linha), ao lado do banco ativo.
CAMINHO_PALPITES_APAGADOS = CAMINHO_QUACK_BET.with_name(f"{CAMINHO_QUACK_BET.stem}_palpites_apagados.jsonl")


def uri_somente_leitura(caminho):
    return Path(caminho).as_uri() + "?mode=ro"


def conectar_somente_leitura(caminho):
    """Conexão SQLite somente leitura (nunca cria nem altera o arquivo).

    Levanta sqlite3.OperationalError se o arquivo não existir.
    """
    return sqlite3.connect(uri_somente_leitura(caminho), uri=True)


def uri_escrita_sem_criar(caminho):
    return Path(caminho).as_uri() + "?mode=rw"


def conectar_sem_criar(caminho):
    """Conexão SQLite com escrita que nunca cria o arquivo.

    Levanta sqlite3.OperationalError se o arquivo não existir.
    """
    return sqlite3.connect(uri_escrita_sem_criar(caminho), uri=True)


def preparar_pastas():
    for pasta in _PASTAS:
        pasta.mkdir(parents=True, exist_ok=True)


_PADRAO_BR_ANTIGO = re.compile(r"^quack_bet_br_(\d{4})\.db$")


def _bancos_esperados(raiz):
    """(caminho antigo, caminho novo) de cada banco que mudou de nome ou de pasta."""
    antigos_dados = raiz / "data"
    esperados = []

    # Nomes antigos do Brasileirão: na raiz e em data/quack_bet/
    for pasta in (raiz, antigos_dados / "quack_bet"):
        if not pasta.is_dir():
            continue
        for arquivo in sorted(pasta.glob("quack_bet_br_*.db")):
            achado = _PADRAO_BR_ANTIGO.match(arquivo.name)
            if achado:
                esperados.append((arquivo, caminho_brasileirao(achado.group(1))))

    esperados += [
        (raiz / "quack_bet_copa.db", caminho_banco(2026, COMPETICAO_COPA)),
        (antigos_dados / "copa" / "quack_bet_copa.db", caminho_banco(2026, COMPETICAO_COPA)),
        (raiz / "quack_tierlist.db", caminho_tierlist(2026)),
        (antigos_dados / "tierlist" / "quack_tierlist.db", caminho_tierlist(2026)),
        (raiz / ARQUIVO_ANIVERSARIO_DB, CAMINHO_ANIVERSARIO),
        (raiz / ARQUIVO_GUESS_DB, CAMINHO_GUESS),
    ]
    return esperados


def _tamanho(caminho):
    return f"{caminho.stat().st_size / 1024:.1f} KB"


def avisar_bancos_fora_de_data():
    """Avisa no log bancos com nome ou local antigo (nunca abre, copia ou move arquivos)."""
    raizes = [RAIZ_PROJETO]
    cwd = Path.cwd().resolve()
    if cwd != RAIZ_PROJETO:
        raizes.append(cwd)

    for raiz in raizes:
        for antigo, novo in _bancos_esperados(raiz):
            if not antigo.exists():
                continue
            if not novo.exists():
                print(
                    f"[bancos] AVISO: {antigo} usa o nome/local antigo e não existe {novo}. "
                    f"O bot vai usar um banco NOVO e vazio em {novo}. "
                    "Pare o bot e renomeie/mova o arquivo para o nome novo."
                )
            else:
                print(
                    f"[bancos] AVISO: {antigo.name} existe no local antigo "
                    f"({antigo}, {_tamanho(antigo)}) e no novo ({novo}, {_tamanho(novo)}). "
                    "O bot usa o novo; confira qual é o certo."
                )
