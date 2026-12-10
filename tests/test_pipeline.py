"""Teste de ponta a ponta: roda o pipeline inteiro contra um S3 simulado."""

import io
from datetime import date

import boto3
import pandas as pd
from moto import mock_aws

import run_pipeline
from src.config import SERIES
from src.storage import ArmazenamentoS3


@mock_aws
def test_pipeline_completo_no_s3(monkeypatch, tmp_path, registros_falsos):
    # A API de verdade é trocada pelos dados de teste
    codigo_para_nome = SERIES
    monkeypatch.setattr(
        run_pipeline, "baixar_serie",
        lambda codigo, inicio, fim: registros_falsos[codigo_para_nome[codigo]],
    )

    cliente = boto3.client("s3", region_name="us-east-1")
    cliente.create_bucket(Bucket="indicadores-teste")
    arm = ArmazenamentoS3("indicadores-teste", cliente=cliente)

    tabela = run_pipeline.executar(
        arm, date(2023, 1, 1), date(2024, 12, 31), pasta_relatorio=tmp_path / "relatorio"
    )

    # o que ficou no bucket
    chaves = {o["Key"] for o in cliente.list_objects_v2(Bucket="indicadores-teste")["Contents"]}
    assert any(c.startswith("bruto/selic/") for c in chaves)
    assert run_pipeline.CHAVE_TABELA in chaves
    assert "relatorio/grafico.png" in chaves

    # o Parquet salvo no S3 é igual à tabela devolvida
    salvo = pd.read_parquet(io.BytesIO(arm.ler(run_pipeline.CHAVE_TABELA)))
    assert len(salvo) == len(tabela) == 24

    # e o relatório traz números calculados, no formato brasileiro
    texto = (tmp_path / "relatorio" / "README.md").read_text(encoding="utf-8")
    assert "dez/2024" in texto
    assert "10,50% a.a." in texto
