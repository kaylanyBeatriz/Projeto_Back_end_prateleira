"""Modelos do banco de dados: cada classe é uma tabela."""
from datetime import date
from typing import List, Optional

from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Categoria(Base):
    """Agrupa produtos (ex.: Hortifruti, Laticínios)."""

    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(50), unique=True)

    produtos: Mapped[List["Produto"]] = relationship(back_populates="categoria")


class Produto(Base):
    """Item vendido pelo mercado."""

    __tablename__ = "produtos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    codigo_barras: Mapped[str] = mapped_column(String(13), unique=True, index=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id"))
    preco: Mapped[float] = mapped_column(Float)
    quantidade: Mapped[int] = mapped_column(Integer, default=0)
    estoque_minimo: Mapped[int] = mapped_column(Integer, default=0)
    data_validade: Mapped[date] = mapped_column(Date)

    categoria: Mapped[Categoria] = relationship(back_populates="produtos")
    # Ao excluir o produto, o histórico dele vai junto (não faz sentido sem o produto).
    movimentacoes: Mapped[List["Movimentacao"]] = relationship(
        back_populates="produto", cascade="all, delete-orphan"
    )


class Movimentacao(Base):
    """Entrada (compra/recebimento) ou saída (venda/perda) de estoque.

    É um registro de histórico: depois de criado não é alterado nem apagado,
    o que garante a rastreabilidade do estoque.
    """

    __tablename__ = "movimentacoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produtos.id", ondelete="CASCADE"))
    tipo: Mapped[str] = mapped_column(String(10))  # "entrada" ou "saida"
    quantidade: Mapped[int] = mapped_column(Integer)
    data: Mapped[date] = mapped_column(Date)
    observacao: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    produto: Mapped[Produto] = relationship(back_populates="movimentacoes")
