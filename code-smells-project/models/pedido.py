class Pedido:
    def __init__(self, row):
        self.id = row["id"]
        self.usuario_id = row["usuario_id"]
        self.status = row["status"]
        self.total = row["total"]
        self.criado_em = row["criado_em"]
        self.itens = []

    def to_dict(self):
        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "status": self.status,
            "total": self.total,
            "criado_em": self.criado_em,
            "itens": self.itens,
        }
