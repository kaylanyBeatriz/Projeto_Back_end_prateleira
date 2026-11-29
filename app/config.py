"""Configurações centrais da aplicação.

Os números das regras de negócio ficam aqui, num só lugar, para que possam
ser ajustados sem mexer na lógica (e para facilitar a explicação na apresentação).
"""
import os

# Banco de dados: SQLite em arquivo local. Pode ser trocado pela variável de ambiente.
DATABASE_URL = os.getenv("PRATELEIRA_DB_URL", "sqlite:///./prateleira.db")

# ---------- Validade ----------
# Até quantos dias antes do vencimento o produto fica em "atenção" e em "crítico".
DIAS_ALERTA_VALIDADE = 7
DIAS_CRITICO_VALIDADE = 3

# Promoção anti-desperdício: (dias até vencer no máximo, % de desconto).
# Ordenado do mais urgente para o menos urgente: a primeira faixa que servir vale.
FAIXAS_DESCONTO = (
    (1, 50),
    (3, 30),
    (7, 15),
)

# ---------- Reposição ----------
# Quantos dias de histórico de saídas usamos para calcular o consumo médio.
JANELA_CONSUMO_DIAS = 30
# Alerta de reposição quando o estoque dura esta quantidade de dias ou menos.
DIAS_ALERTA_REPOSICAO = 7
# A sugestão de compra cobre esta quantidade de dias de consumo (+ estoque mínimo).
# Duas semanas: suficiente para perecíveis e sempre acima do limite de alerta.
DIAS_COBERTURA_COMPRA = 14
