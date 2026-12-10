# Rodando com o Amazon S3

Passo a passo pra rodar o pipeline gravando num bucket S3 de verdade.
O volume de dados é de poucos KB, então o custo fica em centavos (ou zero,
dependendo do nível gratuito da sua conta). Mesmo assim, crie um alerta de
gastos no **Billing > Budgets** antes de começar: é boa prática em qualquer
conta AWS.

## 1. Criar um usuário IAM só pra isso (nunca use o usuário root)

No console: **IAM > Users > Create user**. Depois, em **Permissions**, crie
uma política que só deixa ler e gravar NESSE bucket (princípio do menor
privilégio). Troque `NOME-DO-BUCKET` pelo nome que você vai usar:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::NOME-DO-BUCKET/*"
    },
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::NOME-DO-BUCKET"
    }
  ]
}
```

Repare que a primeira regra aponta pros objetos (`/*`) e a segunda pro
bucket em si. Ler e gravar arquivo é permissão de objeto; listar o que tem
dentro é permissão do bucket.

Gere uma chave de acesso pra esse usuário e configure no computador:

```bash
aws configure
# AWS Access Key ID: ...
# AWS Secret Access Key: ...
# Default region name: sa-east-1
```

A chave fica salva em `~/.aws/credentials`, fora do projeto. Nunca coloque
chave de acesso no código nem faça commit dela.

## 2. Criar o bucket

O nome do bucket é único no mundo inteiro, então use algo seu:

```bash
aws s3 mb s3://NOME-DO-BUCKET --region sa-east-1
```

Bucket novo já vem com o acesso público bloqueado. Deixe assim.

## 3. Rodar

```bash
python run_pipeline.py --destino s3 --bucket NOME-DO-BUCKET
aws s3 ls s3://NOME-DO-BUCKET --recursive
```

Você deve ver algo assim:

```text
bruto/dolar/2026-12-10.json
bruto/ipca/2026-12-10.json
bruto/selic/2026-12-10.json
relatorio/grafico.png
relatorio/relatorio.md
tratado/indicadores_mensais/indicadores_mensais.parquet
```

## 4. (Opcional) Consultar com SQL no Amazon Athena

O Athena roda SQL direto em cima dos arquivos do S3, sem subir banco. É por
isso que a tabela tratada fica numa pasta só dela: o Athena lê a pasta
inteira como se fosse uma tabela.

No console do Athena, configure antes uma pasta pros resultados das consultas
(**Settings > Query result location**). Depois:

```sql
CREATE EXTERNAL TABLE indicadores_mensais (
  mes          date,
  selic_aa     double,
  ipca_mes     double,
  ipca_12m     double,
  juro_real_aa double,
  dolar_medio  double
)
STORED AS PARQUET
LOCATION 's3://NOME-DO-BUCKET/tratado/indicadores_mensais/';

-- Meses em que a Selic ficou abaixo da inflação
SELECT mes, selic_aa, ipca_12m, juro_real_aa
FROM indicadores_mensais
WHERE juro_real_aa < 0
ORDER BY mes;
```

O Athena cobra pelo volume lido em cada consulta. Com um arquivo desse
tamanho, é praticamente zero.

## Próximos passos possíveis

- Agendar o pipeline na própria AWS (Lambda ou ECS + EventBridge) em vez do
  GitHub Actions.
- Particionar a camada bruta por ano (`bruto/selic/ano=2026/...`) se o volume
  crescer.
