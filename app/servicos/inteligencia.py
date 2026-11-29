"""Recursos inovadores: promoções anti-desperdício, previsão de reposição e indicadores.

Este módulo só combina dados do banco com as regras puras de ``app/regras``.
"""
import math
from collections import defaultdict
from datetime import date
from typing import Dict, Iterable, List

from sqlalchemy.orm import Session

from app.regras.reposicao import prever_reposicao
from app.regras.validade import StatusValidade
from app.schemas import (
    IndicadorCategoria,
    IndicadoresResposta,
    PrevisaoReposicaoResposta,
    ProdutoResposta,
    TipoMovimentacao,
)
from app.servicos import produtos as servico_produtos


def _valor(itens: Iterable[ProdutoResposta]) -> float:
    """Valor em reais (preço de venda x quantidade)."""
    return round(sum(i.preco * i.quantidade for i in itens), 2)


def promocoes(db: Session, hoje: date) -> List[ProdutoResposta]:
    """Produtos em estoque com desconto sugerido, do que vence primeiro ao último."""
    respostas = servico_produtos.listar_respostas(db, hoje)
    em_promocao = [r for r in respostas if r.desconto_sugerido > 0 and r.quantidade > 0]
    return sorted(em_promocao, key=lambda r: (r.dias_para_vencer, r.nome))


def reposicao(db: Session, hoje: date, apenas_alertas: bool = False) -> List[PrevisaoReposicaoResposta]:
    """Previsão de reposição para cada produto; os mais urgentes primeiro."""
    previsoes = []
    for produto in servico_produtos.listar(db):
        saidas = [
            (m.data, m.quantidade)
            for m in produto.movimentacoes
            if m.tipo == TipoMovimentacao.SAIDA.value
        ]
        previsao = prever_reposicao(produto.quantidade, produto.estoque_minimo, saidas, hoje)
        if apenas_alertas and not previsao.precisa_repor:
            continue
        previsoes.append(
            PrevisaoReposicaoResposta(
                produto_id=produto.id,
                nome=produto.nome,
                categoria_nome=produto.categoria.nome,
                quantidade=produto.quantidade,
                estoque_minimo=produto.estoque_minimo,
                consumo_medio_diario=previsao.consumo_medio_diario,
                dias_restantes=previsao.dias_restantes,
                data_estimada_fim=previsao.data_estimada_fim,
                precisa_repor=previsao.precisa_repor,
                quantidade_sugerida=previsao.quantidade_sugerida,
            )
        )

    def urgencia(p: PrevisaoReposicaoResposta):
        dias = p.dias_restantes if p.dias_restantes is not None else math.inf
        return (not p.precisa_repor, dias, p.nome)

    return sorted(previsoes, key=urgencia)


def indicadores(db: Session, hoje: date) -> IndicadoresResposta:
    """Números do painel: quanto vale o estoque, quanto está em risco e o que falta."""
    respostas = servico_produtos.listar_respostas(db, hoje)
    em_estoque = [r for r in respostas if r.quantidade > 0]
    vencidos = [r for r in em_estoque if r.status_validade == StatusValidade.VENCIDO]
    em_promocao = [r for r in em_estoque if r.desconto_sugerido > 0]

    por_categoria: Dict[str, List[ProdutoResposta]] = defaultdict(list)
    for r in respostas:
        por_categoria[r.categoria_nome].append(r)

    categorias = [
        IndicadorCategoria(
            categoria=nome,
            produtos=len(itens),
            itens=sum(i.quantidade for i in itens),
            valor=_valor(itens),
        )
        for nome, itens in por_categoria.items()
    ]
    categorias.sort(key=lambda c: (-c.valor, c.categoria))

    return IndicadoresResposta(
        total_produtos=len(respostas),
        total_itens=sum(r.quantidade for r in respostas),
        valor_estoque=_valor(respostas),
        produtos_vencidos=len(vencidos),
        valor_vencido=_valor(vencidos),
        produtos_em_promocao=len(em_promocao),
        valor_em_risco=_valor(em_promocao),
        produtos_abaixo_minimo=sum(1 for r in respostas if r.abaixo_do_minimo),
        por_categoria=categorias,
    )
