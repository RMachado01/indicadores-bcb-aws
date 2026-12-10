"""
Ponto de entrada do pipeline: extrai -> guarda bruto -> transforma ->
guarda tratado -> gera relatório.

Exemplos:
    python run_pipeline.py                                   # tudo na pasta local "dados/"
    python run_pipeline.py --destino s3 --bucket meu-bucket  # tudo no Amazon S3
    python run_pipeline.py --desde 2015-01-01                # período maior
"""

import argparse
import io
import json
import logging
from datetime import date
from pathlib import Path

import pandas as pd

from src.config import (
    DATA_INICIAL_PADRAO,
    PASTA_BRUTO,
    PASTA_RELATORIO,
    PASTA_TRATADO,
    SERIES,
)
from src.extract import baixar_serie
from src.report import gerar_grafico, gerar_texto
from src.storage import criar_armazenamento
from src.transform import montar_tabela_mensal, registros_para_df

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")

CHAVE_TABELA = f"{PASTA_TRATADO}/indicadores_mensais/indicadores_mensais.parquet"


def executar(armazenamento, inicio: date, fim: date, pasta_relatorio: str | None = "relatorio") -> pd.DataFrame:
    """
    Roda o pipeline inteiro e devolve a tabela final.

    `armazenamento` pode ser local ou S3 (veja src/storage.py).
    `pasta_relatorio` é uma cópia local do relatório, pra ficar visível no
    GitHub. Passe None pra não gravar essa cópia.
    """
    hoje = date.today().isoformat()
    series = {}

    # 1) EXTRAÇÃO + camada BRUTO
    for codigo, nome in SERIES.items():
        registros = baixar_serie(codigo, inicio, fim)
        destino = armazenamento.salvar(
            f"{PASTA_BRUTO}/{nome}/{hoje}.json",
            json.dumps(registros, ensure_ascii=False).encode("utf-8"),
        )
        log.info("%s: %d registros salvos em %s", nome, len(registros), destino)
        series[nome] = registros_para_df(registros)

    # 2) TRANSFORMAÇÃO + camada TRATADO (Parquet: formato colunar, menor e
    #    mais rápido de consultar que CSV, padrão em data lake)
    tabela = montar_tabela_mensal(series)
    buffer = io.BytesIO()
    tabela.to_parquet(buffer, index=False)
    destino = armazenamento.salvar(CHAVE_TABELA, buffer.getvalue())
    log.info("Tabela mensal com %d meses salva em %s", len(tabela), destino)

    # 3) RELATÓRIO
    grafico = gerar_grafico(tabela)
    texto = gerar_texto(tabela)
    armazenamento.salvar(f"{PASTA_RELATORIO}/grafico.png", grafico)
    armazenamento.salvar(f"{PASTA_RELATORIO}/relatorio.md", texto.encode("utf-8"))
    if pasta_relatorio:
        pasta = Path(pasta_relatorio)
        pasta.mkdir(exist_ok=True)
        (pasta / "grafico.png").write_bytes(grafico)
        (pasta / "README.md").write_text(texto, encoding="utf-8")
        log.info("Relatório copiado para %s/", pasta)

    return tabela


def main():
    parser = argparse.ArgumentParser(description="Pipeline de indicadores do Banco Central")
    parser.add_argument("--destino", choices=["local", "s3"], default="local")
    parser.add_argument("--bucket", help="nome do bucket S3 (só com --destino s3)")
    parser.add_argument("--desde", default=DATA_INICIAL_PADRAO, help="data inicial AAAA-MM-DD")
    args = parser.parse_args()

    armazenamento = criar_armazenamento(args.destino, args.bucket)
    executar(armazenamento, date.fromisoformat(args.desde), date.today())


if __name__ == "__main__":
    main()
