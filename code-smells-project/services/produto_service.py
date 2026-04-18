import logging

from constants import CATEGORIAS_VALIDAS, NOME_MIN_LEN, NOME_MAX_LEN
import repositories.produto_repository as produto_repo

logger = logging.getLogger(__name__)


def listar(page=1, per_page=50):
    return produto_repo.get_todos(page, per_page)


def buscar(termo="", categoria=None, preco_min=None, preco_max=None, page=1, per_page=50):
    return produto_repo.buscar(termo, categoria, preco_min, preco_max, page, per_page)


def obter(produto_id):
    return produto_repo.get_por_id(produto_id)


def criar(dados):
    _validar(dados)
    produto_id = produto_repo.criar(
        dados["nome"],
        dados.get("descricao", ""),
        dados["preco"],
        dados["estoque"],
        dados.get("categoria", "geral"),
    )
    logger.info("Produto criado: id=%s nome=%r", produto_id, dados["nome"])
    return produto_id


def atualizar(produto_id, dados):
    if not produto_repo.get_por_id(produto_id):
        raise LookupError("Produto não encontrado")
    _validar(dados)
    produto_repo.atualizar(
        produto_id,
        dados["nome"],
        dados.get("descricao", ""),
        dados["preco"],
        dados["estoque"],
        dados.get("categoria", "geral"),
    )


def deletar(produto_id):
    if not produto_repo.get_por_id(produto_id):
        raise LookupError("Produto não encontrado")
    produto_repo.deletar(produto_id)
    logger.info("Produto deletado: id=%s", produto_id)


def _validar(dados):
    if not dados:
        raise ValueError("Dados inválidos")
    nome = dados.get("nome", "")
    preco = dados.get("preco")
    estoque = dados.get("estoque")
    categoria = dados.get("categoria", "geral")

    if not nome:
        raise ValueError("Nome é obrigatório")
    if preco is None:
        raise ValueError("Preço é obrigatório")
    if estoque is None:
        raise ValueError("Estoque é obrigatório")
    if len(nome) < NOME_MIN_LEN:
        raise ValueError("Nome muito curto")
    if len(nome) > NOME_MAX_LEN:
        raise ValueError("Nome muito longo")
    if preco < 0:
        raise ValueError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValueError("Estoque não pode ser negativo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValueError(f"Categoria inválida. Válidas: {CATEGORIAS_VALIDAS}")
