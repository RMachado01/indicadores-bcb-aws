"""
Configurações do pipeline, num lugar só.

As séries vêm do SGS (Sistema Gerenciador de Séries Temporais) do Banco
Central. Cada série tem um código numérico; dá pra procurar outras em
https://www3.bcb.gov.br/sgspub
"""

# Código no SGS -> nome curto que a gente usa no resto do código
SERIES = {
    432: "selic",   # Meta da Selic definida pelo Copom (% ao ano), valor diário
    433: "ipca",    # IPCA: inflação do mês (% no mês), valor mensal
    1: "dolar",     # Dólar comercial, cotação de venda (R$), valor diário
}

# Endereço da API. O {codigo} é trocado pelo número da série.
URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"

# Data inicial padrão da coleta (o usuário pode mudar com --desde)
DATA_INICIAL_PADRAO = "2019-01-01"

# Onde cada camada fica dentro do "bucket" (no S3 ou na pasta local)
PASTA_BRUTO = "bruto"        # JSON exatamente como a API devolveu
PASTA_TRATADO = "tratado"    # tabela limpa em Parquet, pronta pra análise
PASTA_RELATORIO = "relatorio"
