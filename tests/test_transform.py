import pandas as pd
import pytest

from src.transform import acumular_12_meses, montar_tabela_mensal, registros_para_df


def test_converte_data_brasileira_e_valor_em_texto():
    df = registros_para_df([{"data": "31/01/2024", "valor": "11.75"}])
    assert df.loc[0, "data"] == pd.Timestamp("2024-01-31")
    assert df.loc[0, "valor"] == 11.75


def test_descarta_linhas_invalidas_e_duplicadas():
    df = registros_para_df(
        [
            {"data": "01/02/2024", "valor": "1.0"},
            {"data": "01/02/2024", "valor": "1.0"},   # duplicada
            {"data": "data ruim", "valor": "2.0"},    # data inválida
            {"data": "02/02/2024", "valor": ""},      # valor vazio
        ]
    )
    assert len(df) == 1


def test_inflacao_acumula_multiplicando_e_nao_somando():
    # 1% por mês durante 12 meses = 1,01^12 - 1 = 12,68% (somando daria 12%)
    acumulado = acumular_12_meses(pd.Series([1.0] * 12))
    assert acumulado.iloc[-1] == pytest.approx(12.6825, abs=1e-4)
    # antes de completar 12 meses não tem como calcular
    assert acumulado.iloc[:11].isna().all()


def test_tabela_mensal(registros_falsos):
    series = {nome: registros_para_df(r) for nome, r in registros_falsos.items()}
    tabela = montar_tabela_mensal(series)

    assert len(tabela) == 24  # 24 meses
    dez_2024 = tabela.iloc[-1]
    assert dez_2024["selic_aa"] == 10.5
    assert dez_2024["dolar_medio"] == 5.5
    # 0,5% ao mês por 12 meses: 1,005^12 - 1 = 6,1678%
    assert dez_2024["ipca_12m"] == pytest.approx(6.1678, abs=1e-3)
    # juro real: 1,105 / 1,061678 - 1 = 4,0805%
    assert dez_2024["juro_real_aa"] == pytest.approx(4.0805, abs=1e-3)
