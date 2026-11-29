"""Casos de uso de categorias."""
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.excecoes import ConflitoError, NaoEncontradoError
from app.models import Categoria
from app.schemas import CategoriaEntrada


def listar(db: Session) -> List[Categoria]:
    return list(db.scalars(select(Categoria).order_by(Categoria.nome)))


def obter(db: Session, categoria_id: int) -> Categoria:
    categoria = db.get(Categoria, categoria_id)
    if categoria is None:
        raise NaoEncontradoError(f"Categoria {categoria_id} não encontrada")
    return categoria


def _garantir_nome_unico(db: Session, nome: str, ignorar_id: Optional[int] = None) -> None:
    """Impede duas categorias com o mesmo nome, sem diferenciar maiúsculas."""
    consulta = select(Categoria).where(func.lower(Categoria.nome) == nome.lower())
    if ignorar_id is not None:
        consulta = consulta.where(Categoria.id != ignorar_id)
    if db.scalars(consulta).first() is not None:
        raise ConflitoError(f"Já existe uma categoria chamada '{nome}'")


def criar(db: Session, dados: CategoriaEntrada) -> Categoria:
    _garantir_nome_unico(db, dados.nome)
    categoria = Categoria(nome=dados.nome)
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


def atualizar(db: Session, categoria_id: int, dados: CategoriaEntrada) -> Categoria:
    categoria = obter(db, categoria_id)
    _garantir_nome_unico(db, dados.nome, ignorar_id=categoria_id)
    categoria.nome = dados.nome
    db.commit()
    db.refresh(categoria)
    return categoria


def remover(db: Session, categoria_id: int) -> None:
    categoria = obter(db, categoria_id)
    if categoria.produtos:
        raise ConflitoError(
            f"A categoria '{categoria.nome}' possui {len(categoria.produtos)} produto(s); "
            "mova ou exclua os produtos antes"
        )
    db.delete(categoria)
    db.commit()
