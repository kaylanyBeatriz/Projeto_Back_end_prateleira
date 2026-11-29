"""Rotas HTTP de categorias."""
from typing import List

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Categoria
from app.schemas import CategoriaEntrada, CategoriaResposta
from app.servicos import categorias as servico

router = APIRouter(prefix="/categorias", tags=["Categorias"])


def _resposta(categoria: Categoria) -> CategoriaResposta:
    return CategoriaResposta(
        id=categoria.id, nome=categoria.nome, total_produtos=len(categoria.produtos)
    )


@router.get("", response_model=List[CategoriaResposta], summary="Lista as categorias")
def listar(db: Session = Depends(get_db)):
    return [_resposta(c) for c in servico.listar(db)]


@router.post(
    "", response_model=CategoriaResposta, status_code=status.HTTP_201_CREATED, summary="Cria uma categoria"
)
def criar(dados: CategoriaEntrada, db: Session = Depends(get_db)):
    return _resposta(servico.criar(db, dados))


@router.get("/{categoria_id}", response_model=CategoriaResposta, summary="Detalha uma categoria")
def obter(categoria_id: int, db: Session = Depends(get_db)):
    return _resposta(servico.obter(db, categoria_id))


@router.put("/{categoria_id}", response_model=CategoriaResposta, summary="Renomeia uma categoria")
def atualizar(categoria_id: int, dados: CategoriaEntrada, db: Session = Depends(get_db)):
    return _resposta(servico.atualizar(db, categoria_id, dados))


@router.delete(
    "/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove uma categoria sem produtos"
)
def remover(categoria_id: int, db: Session = Depends(get_db)):
    servico.remover(db, categoria_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
