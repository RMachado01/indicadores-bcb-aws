from datetime import date

import pytest
import requests

from src import extract


class RespostaFalsa:
    def __init__(self, dados):
        self.dados = dados

    def raise_for_status(self):
        pass

    def json(self):
        return self.dados


def test_periodo_longo_vira_varios_pedidos(monkeypatch):
    pedidos = []

    def get_falso(url, params, timeout):
        pedidos.append(params)
        return RespostaFalsa([{"data": params["dataInicial"], "valor": "1"}])

    monkeypatch.setattr(extract.requests, "get", get_falso)
    registros = extract.baixar_serie(432, date(2015, 1, 1), date(2024, 12, 31))

    # 10 anos em pedaços de 5 anos = 2 pedidos, sem buraco entre eles
    assert [(p["dataInicial"], p["dataFinal"]) for p in pedidos] == [
        ("01/01/2015", "31/12/2019"),
        ("01/01/2020", "31/12/2024"),
    ]
    assert len(registros) == 2


def test_tenta_de_novo_quando_a_api_falha(monkeypatch):
    chamadas = {"n": 0}

    def get_instavel(url, params, timeout):
        chamadas["n"] += 1
        if chamadas["n"] == 1:
            raise requests.ConnectionError("API fora do ar")
        return RespostaFalsa([])

    monkeypatch.setattr(extract.requests, "get", get_instavel)
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)  # não esperar no teste

    extract.baixar_serie(433, date(2024, 1, 1), date(2024, 6, 30))
    assert chamadas["n"] == 2


def test_desiste_depois_de_3_falhas(monkeypatch):
    def get_quebrado(url, params, timeout):
        raise requests.ConnectionError("API fora do ar")

    monkeypatch.setattr(extract.requests, "get", get_quebrado)
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)

    with pytest.raises(requests.ConnectionError):
        extract.baixar_serie(1, date(2024, 1, 1), date(2024, 1, 31))
