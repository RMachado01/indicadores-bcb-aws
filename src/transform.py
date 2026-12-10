"""
TRANSFORMAÇÃO: pega o JSON bruto de cada série e monta UMA tabela mensal
limpa, com uma linha por mês e uma coluna por indicador.

Colunas da tabela final:
    mes            primeiro dia do mês (ex.: 2024-03-01)
    selic_aa       meta da Selic vigente no último dia do mês (% ao ano)
    ipca_mes       inflação do mês (%)
    ipca_12m       inflação acumulada nos últimos 12 meses (%)
    juro_real_aa   quanto a Selic rende ACIMA da inflação (% ao ano)
    dolar_medio    média da cotação do dólar no mês (R$)
"""

import pandas as pd


def registros_para_df(registros: list[dict]) -> pd.DataFrame:
    """
    Converte a lista da API num DataFrame com tipos certos.

    - "02/01/2024" vira data de verdade (dayfirst = dia vem primeiro)
    - "11.75" vira número
    - linha com data ou valor inválido é descartada (errors="coerce" transforma
      o que não dá pra converter em vazio, e o dropna tira os vazios)
    """
    df = pd.DataFrame(registros, columns=["data", "valor"])
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y", errors="coerce")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df = df.dropna().drop_duplicates(subset="data")
    return df.sort_values("data").reset_index(drop=True)


def _por_mes(df: pd.DataFrame, como: str) -> pd.Series:
    """
    Agrupa uma série diária por mês.
    como="last" -> último valor do mês; como="mean" -> média do mês.
    O índice vira o primeiro dia de cada mês.
    """
    mensal = df.set_index("data")["valor"].resample("MS").agg(como)
    return mensal.dropna()


def acumular_12_meses(ipca_mes: pd.Series) -> pd.Series:
    """
    Inflação acumulada em 12 meses.

    Inflação não se soma, se MULTIPLICA (juros compostos):
    se foi 1% num mês e 1% no outro, o acumulado é 1,01 x 1,01 - 1 = 2,01%.
    O rolling(12) olha sempre os 12 últimos meses; os 11 primeiros meses da
    série ficam vazios porque ainda não têm 12 meses de histórico.
    """
    fatores = 1 + ipca_mes / 100
    return (fatores.rolling(12).apply(lambda janela: janela.prod(), raw=True) - 1) * 100


def montar_tabela_mensal(series: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Recebe {"selic": df, "ipca": df, "dolar": df} e devolve a tabela final."""
    selic = _por_mes(series["selic"], "last")
    dolar = _por_mes(series["dolar"], "mean")
    ipca = _por_mes(series["ipca"], "last")  # já é mensal, 1 valor por mês

    tabela = pd.DataFrame(
        {
            "selic_aa": selic,
            "ipca_mes": ipca,
            "ipca_12m": acumular_12_meses(ipca),
            "dolar_medio": dolar,
        }
    )

    # Juro real (fórmula de Fisher): desconta a inflação do juro.
    # Ex.: Selic 10% e inflação 4% -> 1,10 / 1,04 - 1 = 5,77% de juro real.
    tabela["juro_real_aa"] = (
        (1 + tabela["selic_aa"] / 100) / (1 + tabela["ipca_12m"] / 100) - 1
    ) * 100

    tabela = tabela.round(4)
    tabela.index.name = "mes"
    tabela = tabela.reset_index()
    # Guarda o mês como DATA (sem hora): no Parquet vira o tipo date, que o
    # Amazon Athena lê direto como DATE.
    tabela["mes"] = tabela["mes"].dt.date
    colunas = ["mes", "selic_aa", "ipca_mes", "ipca_12m", "juro_real_aa", "dolar_medio"]
    return tabela[colunas]
