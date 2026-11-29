"""Schemas (Pydantic): contratos de entrada e saída da API.

A validação de formato (tamanhos, valores mínimos, EAN) acontece aqui, antes de
os dados chegarem aos serviços. Se algo estiver errado, o FastAPI responde 422.
"""
from datetime import date
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.regras.ean import ean13_valido
from app.regras.validade import StatusValidade


class TipoMovimentacao(str, Enum):
    ENTRADA = "entrada"
    SAIDA = "saida"


class _Entrada(BaseModel):
    """Base dos schemas de entrada: tira espaços extras e recusa campos desconhecidos."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


# --------------------------------------------------------------------- Categorias


class CategoriaEntrada(_Entrada):
    nome: str = Field(..., min_length=2, max_length=50, examples=["Hortifruti"])


class CategoriaResposta(BaseModel):
    id: int
    nome: str
    total_produtos: int


# ----------------------------------------------------------------------- Produtos


class ProdutoEntrada(_Entrada):
    """Dados para criar ou atualizar (substituição completa) um produto."""

    nome: str = Field(..., min_length=2, max_length=100, examples=["Leite integral 1 L"])
    codigo_barras: str = Field(
        ...,
        examples=["7891000100103"],
        description="EAN-13: 13 dígitos com dígito verificador válido",
    )
    categoria_id: int = Field(..., gt=0)
    preco: float = Field(..., gt=0, le=100_000, examples=[5.49])
    quantidade: int = Field(..., ge=0, le=1_000_000, examples=[24])
    estoque_minimo: int = Field(0, ge=0, le=1_000_000, examples=[10])
    data_validade: date

    @field_validator("codigo_barras")
    @classmethod
    def validar_ean(cls, valor: str) -> str:
        if not ean13_valido(valor):
            raise ValueError("código de barras inválido: use um EAN-13 com dígito verificador correto")
        return valor

    @field_validator("preco")
    @classmethod
    def arredondar_preco(cls, valor: float) -> float:
        return round(valor, 2)


class ProdutoResposta(BaseModel):
    """Produto com os campos calculados pelas regras de validade e estoque."""

    id: int
    nome: str
    codigo_barras: str
    categoria_id: int
    categoria_nome: str
    preco: float
    quantidade: int
    estoque_minimo: int
    data_validade: date
    status_validade: StatusValidade
    dias_para_vencer: int
    desconto_sugerido: int = Field(..., description="Percentual de desconto anti-desperdício")
    preco_promocional: float
    abaixo_do_minimo: bool


# ------------------------------------------------------------------ Movimentações


class MovimentacaoEntrada(_Entrada):
    produto_id: int = Field(..., gt=0)
    tipo: TipoMovimentacao
    quantidade: int = Field(..., gt=0, le=1_000_000)
    data: Optional[date] = Field(None, description="Se omitida, usa a data de hoje")
    observacao: Optional[str] = Field(None, max_length=200, examples=["Venda balcão"])


class MovimentacaoResposta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    produto_id: int
    tipo: TipoMovimentacao
    quantidade: int
    data: date
    observacao: Optional[str]


# --------------------------------------------------------------------- Inteligência


class PrevisaoReposicaoResposta(BaseModel):
    produto_id: int
    nome: str
    categoria_nome: str
    quantidade: int
    estoque_minimo: int
    consumo_medio_diario: float
    dias_restantes: Optional[float]
    data_estimada_fim: Optional[date]
    precisa_repor: bool
    quantidade_sugerida: int


class IndicadorCategoria(BaseModel):
    categoria: str
    produtos: int
    itens: int
    valor: float


class IndicadoresResposta(BaseModel):
    total_produtos: int
    total_itens: int
    valor_estoque: float
    produtos_vencidos: int
    valor_vencido: float = Field(..., description="Valor parado em produtos vencidos (perda)")
    produtos_em_promocao: int
    valor_em_risco: float = Field(..., description="Valor que a promoção anti-desperdício pode salvar")
    produtos_abaixo_minimo: int
    por_categoria: List[IndicadorCategoria]
