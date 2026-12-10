"""
ARMAZENAMENTO: onde os arquivos do pipeline ficam guardados.

São duas opções com os MESMOS métodos (salvar e ler):
  - ArmazenamentoLocal: grava numa pasta do computador (bom pra testar)
  - ArmazenamentoS3:    grava num bucket do Amazon S3

O resto do código não sabe (nem precisa saber) qual dos dois está em uso.
Isso é o que deixa trocar de "local" pra "nuvem" mudando só um parâmetro.

Nos dois casos o arquivo é identificado por uma "chave", tipo
"tratado/indicadores_mensais.parquet". No S3 a chave é o nome do objeto;
no modo local ela vira um caminho dentro da pasta.
"""

from pathlib import Path

import boto3


class ArmazenamentoLocal:
    def __init__(self, pasta: str = "dados"):
        self.pasta = Path(pasta)

    def salvar(self, chave: str, conteudo: bytes) -> str:
        caminho = self.pasta / chave
        caminho.parent.mkdir(parents=True, exist_ok=True)  # cria as subpastas
        caminho.write_bytes(conteudo)
        return str(caminho)

    def ler(self, chave: str) -> bytes:
        return (self.pasta / chave).read_bytes()


class ArmazenamentoS3:
    def __init__(self, bucket: str, cliente=None):
        self.bucket = bucket
        # O boto3 pega as credenciais sozinho: do "aws configure", de
        # variáveis de ambiente ou da função (role) quando roda dentro da AWS.
        # Nunca coloque chave de acesso direto no código.
        self.s3 = cliente or boto3.client("s3")

    def salvar(self, chave: str, conteudo: bytes) -> str:
        self.s3.put_object(Bucket=self.bucket, Key=chave, Body=conteudo)
        return f"s3://{self.bucket}/{chave}"

    def ler(self, chave: str) -> bytes:
        objeto = self.s3.get_object(Bucket=self.bucket, Key=chave)
        return objeto["Body"].read()


def criar_armazenamento(destino: str, bucket: str | None = None):
    """Escolhe o armazenamento a partir do que veio na linha de comando."""
    if destino == "local":
        return ArmazenamentoLocal()
    if destino == "s3":
        if not bucket:
            raise ValueError("Para usar o S3, informe o nome do bucket (--bucket).")
        return ArmazenamentoS3(bucket)
    raise ValueError(f"Destino desconhecido: {destino!r} (use 'local' ou 's3').")
