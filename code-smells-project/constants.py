CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]

STATUS_PEDIDO = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]

# (faturamento_minimo, taxa_desconto)
DESCONTO_TIERS = [
    (10000, 0.10),
    (5000, 0.05),
    (1000, 0.02),
]

NOME_MIN_LEN = 2
NOME_MAX_LEN = 200
