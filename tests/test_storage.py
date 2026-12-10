import boto3
import pytest
from moto import mock_aws

from src.storage import ArmazenamentoLocal, ArmazenamentoS3, criar_armazenamento


def test_local_salva_e_le(tmp_path):
    arm = ArmazenamentoLocal(tmp_path)
    arm.salvar("bruto/selic/teste.json", b"[]")
    assert arm.ler("bruto/selic/teste.json") == b"[]"


@mock_aws  # tudo que usa boto3 aqui dentro fala com um S3 falso, em memória
def test_s3_salva_e_le():
    cliente = boto3.client("s3", region_name="us-east-1")
    cliente.create_bucket(Bucket="bucket-teste")

    arm = ArmazenamentoS3("bucket-teste", cliente=cliente)
    destino = arm.salvar("tratado/x.parquet", b"conteudo")

    assert destino == "s3://bucket-teste/tratado/x.parquet"
    assert arm.ler("tratado/x.parquet") == b"conteudo"


def test_s3_sem_bucket_da_erro_claro():
    with pytest.raises(ValueError, match="bucket"):
        criar_armazenamento("s3")


def test_destino_invalido():
    with pytest.raises(ValueError):
        criar_armazenamento("ftp")
