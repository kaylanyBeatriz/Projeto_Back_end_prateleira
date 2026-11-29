"""Rotas HTTP de movimentações de estoque.

Movimentações não têm PUT nem DELETE de propósito: são o histórico do estoque.
Para corrigir um lançamento errado, registra-se uma movimentação inversa.
"""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencias import obter_hoje
from app.schemas import MovimentacaoEntrada, MovimentacaoResposta
from app.servicos import movimentacoes as servico

router = APIRouter(prefix="/movimentacoes", tags=["Movimentações"])


@router.get("", response_model=List[MovimentacaoResposta], summary="Histórico de movimentações")
def listar(
    produto_id: Optional[int] = Query(None, description="Filtra por produto"),
    db: Session = Depends(get_db),
):
    return servico.listar(db, produto_id)


@router.post(
    "",
    response_model=MovimentacaoResposta,
    status_code=status.HTTP_201_CREATED,
    summary="Registra entrada ou saída de estoque",
)
def registrar(dados: MovimentacaoEntrada, db: Session = Depends(get_db), hoje: date = Depends(obter_hoje)):
    return servico.registrar(db, dados, hoje)
