"""Casos de uso de produtos."""
from datetime import date
from typing import List, Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.excecoes import ConflitoError, NaoEncontradoError, RegraDeNegocioError
from app.models import Categoria, Produto
from app.regras.validade import (
    StatusValidade,
    calcular_status,
    desconto_sugerido,
    dias_para_vencer,
    preco_promocional,
)
from app.schemas import ProdutoEntrada, ProdutoResposta


def para_resposta(produto: Produto, hoje: date) -> ProdutoResposta:
    """Monta a resposta do produto já com os campos calculados pelas regras."""
    desconto = desconto_sugerido(produto.data_validade, hoje)
    return ProdutoResposta(
        id=produto.id,
        nome=produto.nome,
        codigo_barras=produto.codigo_barras,
        categoria_id=produto.categoria_id,
        categoria_nome=produto.categoria.nome,
        preco=produto.preco,
        quantidade=produto.quantidade,
        estoque_minimo=produto.estoque_minimo,
        data_validade=produto.data_validade,
        status_validade=calcular_status(produto.data_validade, hoje),
        dias_para_vencer=dias_para_vencer(produto.data_validade, hoje),
        desconto_sugerido=desconto,
        preco_promocional=preco_promocional(produto.preco, desconto),
        abaixo_do_minimo=produto.quantidade < produto.estoque_minimo,
    )


def listar(
    db: Session, categoria_id: Optional[int] = None, busca: Optional[str] = None
) -> List[Produto]:
    """Lista produtos (os que vencem primeiro aparecem antes)."""
    consulta = (
        select(Produto)
        # Carrega categoria e histórico junto, evitando uma consulta por produto.
        .options(selectinload(Produto.categoria), selectinload(Produto.movimentacoes))
        .order_by(Produto.data_validade, Produto.nome)
    )
    if categoria_id is not None:
        consulta = consulta.where(Produto.categoria_id == categoria_id)
    if busca:
        consulta = consulta.where(
            or_(Produto.nome.ilike(f"%{busca}%"), Produto.codigo_barras == busca)
        )
    return list(db.scalars(consulta))


def listar_respostas(
    db: Session,
    hoje: date,
    categoria_id: Optional[int] = None,
    status: Optional[StatusValidade] = None,
    busca: Optional[str] = None,
) -> List[ProdutoResposta]:
    """Lista já convertida em resposta. O status é calculado, por isso filtramos aqui."""
    respostas = [para_resposta(p, hoje) for p in listar(db, categoria_id, busca)]
    if status is not None:
        respostas = [r for r in respostas if r.status_validade == status]
    return respostas


def obter(db: Session, produto_id: int) -> Produto:
    produto = db.get(Produto, produto_id)
    if produto is None:
        raise NaoEncontradoError(f"Produto {produto_id} não encontrado")
    return produto


def obter_por_ean(db: Session, codigo_barras: str) -> Produto:
    produto = db.scalars(select(Produto).where(Produto.codigo_barras == codigo_barras)).first()
    if produto is None:
        raise NaoEncontradoError(f"Nenhum produto com o código de barras {codigo_barras}")
    return produto


def _validar_referencias(db: Session, dados: ProdutoEntrada, ignorar_id: Optional[int] = None) -> None:
    """Confere se a categoria existe e se o código de barras não está em uso."""
    if db.get(Categoria, dados.categoria_id) is None:
        raise RegraDeNegocioError(f"Categoria {dados.categoria_id} não existe")

    consulta = select(Produto).where(Produto.codigo_barras == dados.codigo_barras)
    if ignorar_id is not None:
        consulta = consulta.where(Produto.id != ignorar_id)
    if db.scalars(consulta).first() is not None:
        raise ConflitoError(f"O código de barras {dados.codigo_barras} já está cadastrado")


def criar(db: Session, dados: ProdutoEntrada) -> Produto:
    _validar_referencias(db, dados)
    produto = Produto(**dados.model_dump())
    db.add(produto)
    db.commit()
    db.refresh(produto)
    return produto


def atualizar(db: Session, produto_id: int, dados: ProdutoEntrada) -> Produto:
    produto = obter(db, produto_id)
    _validar_referencias(db, dados, ignorar_id=produto_id)
    for campo, valor in dados.model_dump().items():
        setattr(produto, campo, valor)
    db.commit()
    db.refresh(produto)
    return produto


def remover(db: Session, produto_id: int) -> None:
    db.delete(obter(db, produto_id))
    db.commit()
