"""
RELATÓRIO: lê a tabela tratada e gera
  - um gráfico (PNG) com Selic, inflação, juro real e dólar
  - um texto em Markdown com os números calculados na hora

Nada aqui é escrito "na mão": se os dados mudarem, o texto muda junto.
"""

import io

import matplotlib

matplotlib.use("Agg")  # gera imagem sem precisar abrir janela (roda em servidor)
import matplotlib.pyplot as plt
import pandas as pd

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _num(valor: float, casas: int = 2) -> str:
    """Formata número no padrão brasileiro: 1234.5 -> '1.234,50'."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _mes(data) -> str:
    """2024-03-01 -> 'mar/2024'."""
    return f"{MESES[data.month - 1]}/{data.year}"


def gerar_grafico(tabela: pd.DataFrame) -> bytes:
    """Devolve o PNG em bytes (assim dá pra salvar local ou mandar pro S3)."""
    t = tabela.copy()
    t["mes"] = pd.to_datetime(t["mes"])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    ax1.plot(t["mes"], t["selic_aa"], label="Selic (% a.a.)", linewidth=2)
    ax1.plot(t["mes"], t["ipca_12m"], label="IPCA acumulado 12 meses (%)", linewidth=2)
    ax1.plot(t["mes"], t["juro_real_aa"], label="Juro real (% a.a.)", linestyle="--")
    ax1.axhline(0, color="gray", linewidth=0.8)
    ax1.set_title("Juros e inflação no Brasil")
    ax1.legend(loc="upper left")
    ax1.grid(alpha=0.3)

    ax2.plot(t["mes"], t["dolar_medio"], color="tab:green", linewidth=2)
    ax2.set_title("Dólar comercial (média do mês, R$)")
    ax2.grid(alpha=0.3)

    fig.text(0.99, 0.01, "Fonte: Banco Central do Brasil (SGS)", ha="right", fontsize=8)
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=120)
    plt.close(fig)
    return buffer.getvalue()


def gerar_texto(tabela: pd.DataFrame) -> str:
    """Monta o relatório em Markdown com os principais números do período."""
    # Só usa meses em que TODOS os indicadores existem
    completa = tabela.dropna().reset_index(drop=True)
    if completa.empty:
        return "# Indicadores econômicos\n\nSem dados suficientes para o relatório.\n"

    primeiro, ultimo = completa.iloc[0], completa.iloc[-1]
    selic_max = completa.loc[completa["selic_aa"].idxmax()]
    selic_min = completa.loc[completa["selic_aa"].idxmin()]
    ipca_max = completa.loc[completa["ipca_12m"].idxmax()]
    meses_juro_negativo = int((completa["juro_real_aa"] < 0).sum())
    variacao_dolar = (ultimo["dolar_medio"] / primeiro["dolar_medio"] - 1) * 100

    return f"""# Indicadores econômicos ({_mes(primeiro['mes'])} a {_mes(ultimo['mes'])})

![Gráfico](grafico.png)

## Retrato do último mês ({_mes(ultimo['mes'])})

| Indicador | Valor |
| --- | --- |
| Selic | {_num(ultimo['selic_aa'])}% a.a. |
| IPCA acumulado em 12 meses | {_num(ultimo['ipca_12m'])}% |
| Juro real | {_num(ultimo['juro_real_aa'])}% a.a. |
| Dólar (média do mês) | R$ {_num(ultimo['dolar_medio'], 4)} |

## O que o período mostra

- **Selic:** foi de {_num(selic_min['selic_aa'])}% ({_mes(selic_min['mes'])}, a mínima) a {_num(selic_max['selic_aa'])}% ({_mes(selic_max['mes'])}, a máxima).
- **Inflação:** o pico do IPCA em 12 meses foi {_num(ipca_max['ipca_12m'])}%, em {_mes(ipca_max['mes'])}.
- **Juro real negativo** (Selic abaixo da inflação) em {meses_juro_negativo} de {len(completa)} meses.
- **Dólar:** variação de {_num(variacao_dolar, 1)}% entre {_mes(primeiro['mes'])} e {_mes(ultimo['mes'])}.

_Gerado automaticamente pelo pipeline. Fonte: Banco Central do Brasil, SGS (séries 432, 433 e 1)._
"""
