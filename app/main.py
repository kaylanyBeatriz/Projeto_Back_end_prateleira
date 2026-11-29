"""Ponto de entrada da aplicação Prateleira.

Rode com:  uvicorn app.main:app --reload
- Site:          http://127.0.0.1:8000/
- Documentação:  http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.excecoes import ErroDeDominio
from app.rotas import categorias, inteligencia, movimentacoes, produtos

PASTA_STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    """Cria as tabelas ao iniciar (se ainda não existirem)."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Prateleira API",
    description="Controle de produtos para mercados, com promoção anti-desperdício "
    "e previsão de reposição de estoque.",
    version="1.0.0",
    lifespan=ciclo_de_vida,
)


@app.exception_handler(ErroDeDominio)
async def tratar_erro_de_dominio(_: Request, erro: ErroDeDominio) -> JSONResponse:
    """Converte qualquer erro de domínio no status HTTP correspondente."""
    return JSONResponse(status_code=erro.status_code, content={"detail": erro.mensagem})


for modulo in (categorias, produtos, movimentacoes, inteligencia):
    app.include_router(modulo.router, prefix="/api")

app.mount("/static", StaticFiles(directory=PASTA_STATIC), name="static")


@app.get("/", include_in_schema=False)
def pagina_inicial() -> FileResponse:
    """Entrega a interface web (que consome a própria API)."""
    return FileResponse(PASTA_STATIC / "index.html")
