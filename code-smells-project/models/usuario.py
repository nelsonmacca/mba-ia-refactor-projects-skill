class Usuario:
    def __init__(self, row):
        self.id = row["id"]
        self.nome = row["nome"]
        self.email = row["email"]
        self.senha = row["senha"]  # bcrypt hash — never returned in responses
        self.tipo = row["tipo"]
        self.criado_em = row["criado_em"]

    def to_public_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "email": self.email,
            "tipo": self.tipo,
            "criado_em": self.criado_em,
        }
