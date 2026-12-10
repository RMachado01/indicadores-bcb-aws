"""
EXTRAÇÃO: baixa as séries da API pública do Banco Central (não precisa de
token nem cadastro).

A API devolve uma lista de dicionários assim:
    [{"data": "02/01/2024", "valor": "11.75"}, ...]

Repare que a data vem no formato brasileiro e o valor vem como TEXTO.
Aqui a gente NÃO trata nada: o JSON é guardado do jeito que veio (camada
"bruto"). A limpeza fica pro transform.py. Assim, se a limpeza tiver um bug,
dá pra corrigir e reprocessar sem baixar tudo de novo.
"""

import time
from datetime import date

import requests

from src.config import URL_SGS

# A API do BC não aceita pedir mais de 10 anos de uma série diária de uma vez.
# Por segurança, a gente pede em pedaços de no máximo 5 anos.
ANOS_POR_PEDIDO = 5


def _janelas(inicio: date, fim: date):
    """Quebra o período em pedaços de até ANOS_POR_PEDIDO anos."""
    atual = inicio
    while atual <= fim:
        # fim do pedaço = mesma data, X anos depois, menos 1 dia (sem passar do fim)
        proximo = date(atual.year + ANOS_POR_PEDIDO, atual.month, 1)
        fim_janela = min(fim, date.fromordinal(proximo.toordinal() - 1))
        yield atual, fim_janela
        atual = date.fromordinal(fim_janela.toordinal() + 1)


def baixar_serie(codigo: int, inicio: date, fim: date, tentativas: int = 3) -> list[dict]:
    """
    Baixa uma série inteira do SGS entre `inicio` e `fim`.

    Se a API falhar (ela às vezes fica lenta), tenta de novo algumas vezes,
    esperando um pouco mais a cada tentativa.
    """
    registros = []
    for ini, fi in _janelas(inicio, fim):
        parametros = {
            "formato": "json",
            "dataInicial": ini.strftime("%d/%m/%Y"),
            "dataFinal": fi.strftime("%d/%m/%Y"),
        }
        for tentativa in range(1, tentativas + 1):
            try:
                resposta = requests.get(
                    URL_SGS.format(codigo=codigo), params=parametros, timeout=30
                )
                resposta.raise_for_status()  # dá erro se o status não for 2xx
                registros.extend(resposta.json())
                break
            except requests.RequestException:
                if tentativa == tentativas:
                    raise  # desistiu: deixa o erro aparecer pra quem chamou
                time.sleep(2 * tentativa)  # espera 2s, depois 4s...
    return registros
