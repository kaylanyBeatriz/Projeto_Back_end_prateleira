"""Rotas HTTP de produtos."""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencias import obter_hoje
from app.regras.validade import StatusValidade
from app.schemas import ProdutoEntrada, ProdutoResposta
from app.servicos import produtos as servico

router = APIRouter(prefix="/produtos", tags=["Produtos"])


@router.get("", response_model=List[ProdutoResposta], summary="Lista produtos com filtros")
def listar(
    categoria_id: Optional[int] = Query(None, description="Filtra por categoria"),
    status_validade: Optional[StatusValidade] = Query(None, alias="status", description="Filtra por status"),
    busca: Optional[str] = Query(None, max_length=100, description="Parte do nome ou EAN completo"),
    db: Session = Depends(get_db),
    hoje: date = Depends(obter_hoje),
):
    return servico.listar_respostas(db, hoje, categoria_id, status_validade, busca)


@router.post(
    "", response_model=ProdutoResposta, status_code=status.HTTP_201_CREATED, summary="Cadastra um produto"
)
def criar(dados: ProdutoEntrada, db: Session = Depends(get_db), hoje: date = Depends(obter_hoje)):
    return servico.para_resposta(servico.criar(db, dados), hoje)


@router.get("/ean/{codigo_barras}", response_model=ProdutoResposta, summary="Busca pelo código de barras")
def obter_por_ean(codigo_barras: str, db: Session = Depends(get_db), hoje: date = Depends(obter_hoje)):
    return servico.para_resposta(servico.obter_por_ean(db, codigo_barras), hoje)


@router.get("/{produto_id}", response_model=ProdutoResposta, summary="Detalha um produto")
def obter(produto_id: int, db: Session = Depends(get_db), hoje: date = Depends(obter_hoje)):
    return servico.para_resposta(servico.obter(db, produto_id), hoje)


@router.put("/{produto_id}", response_model=ProdutoResposta, summary="Atualiza todos os dados de um produto")
def atualizar(
    produto_id: int,
    dados: ProdutoEntrada,
    db: Session = Depends(get_db),
    hoje: date = Depends(obter_hoje),
):
    return servico.para_resposta(servico.atualizar(db, produto_id, dados), hoje)


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove um produto")
def remover(produto_id: int, db: Session = Depends(get_db)):
    servico.remover(db, produto_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
