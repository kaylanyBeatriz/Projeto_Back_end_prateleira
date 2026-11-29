"""Casos de uso de movimentações (entradas e saídas de estoque)."""
from datetime import date
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.excecoes import RegraDeNegocioError
from app.models import Movimentacao, Produto
from app.schemas import MovimentacaoEntrada, TipoMovimentacao


def registrar(db: Session, dados: MovimentacaoEntrada, hoje: date) -> Movimentacao:
    """Registra a movimentação e atualiza a quantidade do produto na mesma transação."""
    produto = db.get(Produto, dados.produto_id)
    if produto is None:
        raise RegraDeNegocioError(f"Produto {dados.produto_id} não existe")

    data = dados.data or hoje
    if data > hoje:
        raise RegraDeNegocioError("A data da movimentação não pode estar no futuro")

    if dados.tipo == TipoMovimentacao.SAIDA:
        if dados.quantidade > produto.quantidade:
            raise RegraDeNegocioError(
                f"Estoque insuficiente: há {produto.quantidade} unidade(s) de '{produto.nome}'"
            )
        produto.quantidade -= dados.quantidade
    else:
        produto.quantidade += dados.quantidade

    movimentacao = Movimentacao(
        produto_id=produto.id,
        tipo=dados.tipo.value,
        quantidade=dados.quantidade,
        data=data,
        observacao=dados.observacao,
    )
    db.add(movimentacao)
    db.commit()
    db.refresh(movimentacao)
    return movimentacao


def listar(db: Session, produto_id: Optional[int] = None) -> List[Movimentacao]:
    """Histórico, do mais recente para o mais antigo."""
    consulta = select(Movimentacao).order_by(Movimentacao.data.desc(), Movimentacao.id.desc())
    if produto_id is not None:
        consulta = consulta.where(Movimentacao.produto_id == produto_id)
    return list(db.scalars(consulta))
