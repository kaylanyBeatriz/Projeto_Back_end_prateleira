"""Rotas HTTP dos recursos inovadores."""
from datetime import date
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencias import obter_hoje
from app.schemas import IndicadoresResposta, PrevisaoReposicaoResposta, ProdutoResposta
from app.servicos import inteligencia as servico

router = APIRouter(tags=["Inteligência"])


@router.get(
    "/promocoes",
    response_model=List[ProdutoResposta],
    summary="Promoção anti-desperdício",
    description="Produtos perto de vencer, com desconto sugerido de acordo com os dias restantes.",
)
def promocoes(db: Session = Depends(get_db), hoje: date = Depends(obter_hoje)):
    return servico.promocoes(db, hoje)


@router.get(
    "/reposicao",
    response_model=List[PrevisaoReposicaoResposta],
    summary="Previsão de reposição",
    description="Estima em quantos dias cada produto acaba, com base nas saídas dos últimos 30 dias.",
)
def reposicao(
    apenas_alertas: bool = Query(False, description="Mostra só os que precisam de reposição"),
    db: Session = Depends(get_db),
    hoje: date = Depends(obter_hoje),
):
    return servico.reposicao(db, hoje, apenas_alertas)


@router.get("/indicadores", response_model=IndicadoresResposta, summary="Indicadores do painel")
def indicadores(db: Session = Depends(get_db), hoje: date = Depends(obter_hoje)):
    return servico.indicadores(db, hoje)
