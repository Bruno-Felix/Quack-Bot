"""Formatação de datas para exibição, usada pelo bot e pelo site."""
from datetime import datetime


def formatar_data(valor, horario_confirmado=True):
    """'2027-01-27 16:00:00' → '27/01/2027 16:00', ou '27/01/2027 · horário a definir'.

    Valor fora desse formato volta como veio, e vazio vira '-'.
    """
    try:
        data = datetime.strptime(valor, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return valor or "-"

    dia = data.strftime("%d/%m/%Y")
    if not horario_confirmado:
        return f"{dia} · horário a definir"

    return f"{dia} {data.strftime('%H:%M')}"
