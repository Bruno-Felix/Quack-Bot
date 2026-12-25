import asyncio
import os
import time

from aiohttp import web


def _int_env(nome, padrao):
    try:
        return int(os.getenv(nome) or padrao)
    except ValueError:
        return padrao


CACHE_SEGUNDOS = _int_env("SITE_CACHE_SECONDS", 60)
LIMITE_POR_MINUTO = _int_env("SITE_LIMITE_POR_MINUTO", 60)
JANELA_SEGUNDOS = 60
MAX_ENTRADAS = 1000


class Cache:
    """Cache em memória com validade.

    Um lock por chave garante que vários acessos simultâneos à mesma página
    gerem uma única consulta ao banco.
    """

    def __init__(self, segundos=CACHE_SEGUNDOS):
        self.segundos = segundos
        self.valores = {}
        self.locks = {}

    async def obter(self, chave, produtor):
        agora = time.monotonic()
        item = self.valores.get(chave)
        if item and item[0] > agora:
            return item[1]

        lock = self.locks.setdefault(chave, asyncio.Lock())
        async with lock:
            item = self.valores.get(chave)
            if item and item[0] > time.monotonic():
                return item[1]

            valor = await produtor()

            # Resultados vazios (jogo ou jogador inexistente) não são guardados,
            # para que IDs aleatórios não encham a memória.
            if valor is not None and self.segundos > 0:
                self._limpar()
                self.valores[chave] = (time.monotonic() + self.segundos, valor)

        self.locks.pop(chave, None)
        return valor

    def _limpar(self):
        if len(self.valores) < MAX_ENTRADAS:
            return

        agora = time.monotonic()
        for chave in [c for c, (expira, _) in self.valores.items() if expira <= agora]:
            del self.valores[chave]

        if len(self.valores) >= MAX_ENTRADAS:
            self.valores.clear()


def ip_do_cliente(request):
    # Atrás do proxy da Square Cloud, request.remote é o IP do proxy.
    # O último valor do X-Forwarded-For é o que o proxy mais próximo adicionou,
    # então não pode ser forjado pelo cliente.
    encaminhado = request.headers.get("X-Forwarded-For")
    if encaminhado:
        return encaminhado.split(",")[-1].strip()
    return request.remote or "desconhecido"


def criar_limitador(resposta_limite, limite=LIMITE_POR_MINUTO):
    """Middleware do limite por IP.

    Acima do limite, responde com `resposta_limite(request)` mais o `Retry-After`.
    """
    acessos = {}

    @web.middleware
    async def limitar_acessos(request, handler):
        if limite <= 0:
            return await handler(request)

        agora = time.monotonic()
        ip = ip_do_cliente(request)
        inicio, contagem = acessos.get(ip, (agora, 0))

        if agora - inicio >= JANELA_SEGUNDOS:
            inicio, contagem = agora, 0

        contagem += 1
        acessos[ip] = (inicio, contagem)

        if len(acessos) > 10000:
            for chave in [c for c, (i, _) in acessos.items() if agora - i >= JANELA_SEGUNDOS]:
                del acessos[chave]

        if contagem > limite:
            espera = max(1, int(JANELA_SEGUNDOS - (agora - inicio)))
            resposta = resposta_limite(request)
            resposta.headers["Retry-After"] = str(espera)
            return resposta

        return await handler(request)

    return limitar_acessos
