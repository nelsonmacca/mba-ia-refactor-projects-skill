class Produto:
    def __init__(self, row):
        self.id = row["id"]
        self.nome = row["nome"]
        self.descricao = row["descricao"]
        self.preco = row["preco"]
        self.estoque = row["estoque"]
        self.categoria = row["categoria"]
        self.ativo = row["ativo"]
        self.criado_em = row["criado_em"]

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
            "preco": self.preco,
            "estoque": self.estoque,
            "categoria": self.categoria,
            "ativo": self.ativo,
            "criado_em": self.criado_em,
        }
