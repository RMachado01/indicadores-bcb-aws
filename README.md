# Indicadores do Banco Central com Python e AWS S3

[![CI](https://github.com/RMachado01/indicadores-bcb-aws/actions/workflows/ci.yml/badge.svg)](https://github.com/RMachado01/indicadores-bcb-aws/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Amazon S3](https://img.shields.io/badge/Amazon%20S3-569A31?logo=amazons3&logoColor=white)

Pipeline de dados que baixa **Selic, inflação (IPCA) e dólar** da API pública
do Banco Central, organiza em camadas num **data lake no Amazon S3** (bruto e
tratado, em Parquet) e gera um relatório com gráfico e números calculados
automaticamente.

A pergunta que o relatório responde: **quanto os juros rendem acima da
inflação (juro real) e como isso mudou ao longo dos anos?**

➡️ **[Ver o relatório mais recente](relatorio/)** (atualizado todo mês pelo GitHub Actions)

## Como funciona

```text
API do Banco Central (SGS)
   │  src/extract.py     baixa as 3 séries, em pedaços, com nova tentativa se falhar
   ▼
bruto/      JSON exatamente como veio da API (um arquivo por série e por dia de execução)
   │  src/transform.py   limpa, agrupa por mês e calcula IPCA 12 meses e juro real
   ▼
tratado/    tabela mensal em Parquet (pronta pra pandas, Athena ou Power BI)
   │  src/report.py      gráfico + texto em Markdown
   ▼
relatorio/  grafico.png e relatorio.md
```

As três camadas ficam no mesmo "bucket". Esse bucket pode ser:

- **uma pasta local** (`dados/`): pra rodar e testar sem conta na AWS;
- **um bucket do Amazon S3**: o mesmo código, trocando só um parâmetro.

Quem decide é `src/storage.py`, que tem duas classes com os mesmos métodos
(`salvar` e `ler`). O resto do pipeline não sabe onde está gravando.

## Rodando

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt

python run_pipeline.py                                    # grava em dados/
python run_pipeline.py --destino s3 --bucket meu-bucket   # grava no S3
python run_pipeline.py --desde 2015-01-01                 # período maior
```

Pra usar o S3 você precisa de uma conta AWS e credenciais configuradas. O
passo a passo (usuário IAM com permissão mínima, bucket, Athena) está em
**[docs/aws.md](docs/aws.md)**.

## Testes

```bash
pip install -r requirements-dev.txt
pytest -v
```

Os testes usam o **moto**, que simula o S3 em memória. Assim o CI roda o
pipeline inteiro de ponta a ponta sem conta AWS e sem custo. Eles cobrem:

- conversão da data brasileira e do valor que a API manda como texto;
- inflação acumulada em 12 meses (multiplicando, não somando);
- cálculo do juro real;
- quebra de períodos longos em vários pedidos à API e nova tentativa quando ela falha;
- gravação e leitura no S3 e o pipeline completo.

## Decisões de projeto

- **Camada bruta guardada sem mexer:** se a limpeza tiver um erro, dá pra
  corrigir e reprocessar sem baixar tudo de novo, e fica o histórico do que a
  API devolveu em cada dia.
- **Parquet na camada tratada:** formato colunar, menor que CSV e lido direto
  por pandas, Amazon Athena e Power BI.
- **Juro real pela fórmula de Fisher** (`(1 + Selic) / (1 + IPCA 12m) - 1`)
  em vez de só subtrair, que é a conta usada no mercado.
- **Selic do fim do mês e dólar médio do mês:** a Selic é uma meta que muda
  em datas do Copom, então vale a que estava em vigor no fim do mês; o dólar
  oscila todo dia, então a média representa melhor o mês.
- **Credenciais fora do código:** o `boto3` pega do `aws configure` ou da
  role da AWS. Nenhuma chave fica no repositório.
- **Pedidos de até 5 anos à API:** o Banco Central limita o período por
  consulta nas séries diárias.

## Conceitos de AWS usados

| Conceito | Onde aparece |
| --- | --- |
| Amazon S3 (buckets, objetos, chaves) | `src/storage.py` e as camadas bruto/tratado |
| IAM e menor privilégio | política em [docs/aws.md](docs/aws.md) só com Get/Put/List no bucket |
| SDK da AWS (`boto3`) | `ArmazenamentoS3` |
| Amazon Athena (SQL sobre o S3) | exemplo em [docs/aws.md](docs/aws.md) |

## Estrutura

```text
run_pipeline.py         orquestra tudo (linha de comando)
src/config.py           séries, URL da API e nomes das pastas
src/extract.py          download da API do Banco Central
src/transform.py        limpeza e tabela mensal
src/storage.py          armazenamento local ou S3
src/report.py           gráfico e texto do relatório
tests/                  testes com pytest e moto
docs/aws.md             configuração da AWS passo a passo
relatorio/              último relatório gerado
.github/workflows/      CI e atualização mensal do relatório
```

## Fonte dos dados

[Banco Central do Brasil — SGS](https://www3.bcb.gov.br/sgspub): séries 432
(meta Selic), 433 (IPCA mensal) e 1 (dólar comercial, venda).
