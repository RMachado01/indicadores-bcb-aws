"""
Dados de TESTE (inventados) no mesmo formato que a API do Banco Central
devolve. Servem só pra conferir que o código faz a conta certa; não são
números reais.
"""

from datetime import date, timedelta

import pytest


def _dias(inicio: date, fim: date):
    d = inicio
    while d <= fim:
        yield d
        d += timedelta(days=1)


def serie_diaria(inicio: date, fim: date, valor_por_dia) -> list[dict]:
    return [
        {"data": d.strftime("%d/%m/%Y"), "valor": f"{valor_por_dia(d):.4f}"}
        for d in _dias(inicio, fim)
    ]


def serie_mensal(meses: int, valor: float) -> list[dict]:
    # IPCA: um registro por mês, sempre no dia 01, começando em jan/2023
    return [
        {"data": date(2023 + m // 12, m % 12 + 1, 1).strftime("%d/%m/%Y"), "valor": f"{valor}"}
        for m in range(meses)
    ]


@pytest.fixture
def registros_falsos():
    """24 meses (2023-2024) de Selic, IPCA e dólar inventados."""
    inicio, fim = date(2023, 1, 1), date(2024, 12, 31)
    return {
        # Selic 13,75% em 2023 e 10,5% em 2024
        "selic": serie_diaria(inicio, fim, lambda d: 13.75 if d.year == 2023 else 10.5),
        # IPCA de 0,5% todo mês
        "ipca": serie_mensal(24, 0.5),
        # dólar a R$ 5,00 em 2023 e R$ 5,50 em 2024
        "dolar": serie_diaria(inicio, fim, lambda d: 5.0 if d.year == 2023 else 5.5),
    }
