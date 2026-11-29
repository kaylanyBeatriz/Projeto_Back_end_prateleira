"""Popula o banco com dados de demonstração (ótimo para a apresentação).

Uso:  python -m app.seed

ATENÇÃO: apaga os dados existentes. As datas são relativas a hoje, então sempre
haverá produtos vencendo, em promoção e precisando de reposição.
"""
import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import Categoria, Movimentacao, Produto
from app.regras.ean import calcular_digito_verificador

CATEGORIAS = ["Hortifruti", "Laticínios", "Padaria", "Carnes", "Mercearia", "Bebidas", "Limpeza"]

# (nome, categoria, preço, quantidade, estoque mínimo, dias até vencer, vendas/dia)
PRODUTOS = [
    ("Banana prata (kg)", "Hortifruti", 6.99, 18, 10, 2, 6),
    ("Tomate italiano (kg)", "Hortifruti", 8.49, 25, 8, 4, 4),
    ("Alface crespa", "Hortifruti", 3.29, 12, 6, 1, 5),
    ("Leite integral 1 L", "Laticínios", 5.49, 60, 24, 9, 8),
    ("Iogurte natural 170 g", "Laticínios", 3.89, 30, 12, 3, 3),
    ("Queijo muçarela (kg)", "Laticínios", 44.90, 8, 5, 6, 1),
    ("Pão francês (kg)", "Padaria", 15.90, 10, 8, 0, 7),
    ("Bolo de fubá", "Padaria", 18.50, 4, 2, -1, 1),
    ("Peito de frango (kg)", "Carnes", 19.90, 20, 10, 5, 3),
    ("Carne moída (kg)", "Carnes", 39.90, 6, 8, 3, 2),
    ("Arroz branco 5 kg", "Mercearia", 27.90, 40, 15, 240, 2),
    ("Feijão carioca 1 kg", "Mercearia", 8.99, 9, 15, 180, 3),
    ("Café torrado 500 g", "Mercearia", 19.90, 22, 10, 150, 2),
    ("Água mineral 1,5 L", "Bebidas", 2.99, 80, 30, 300, 9),
    ("Suco de laranja 1 L", "Bebidas", 9.99, 14, 6, 12, 2),
    ("Detergente 500 ml", "Limpeza", 2.79, 35, 12, 400, 1),
]

DIAS_DE_HISTORICO = 30


def gerar_ean(sequencial: int) -> str:
    """EAN-13 válido com prefixo 789 (Brasil)."""
    base = f"789{sequencial:09d}"
    return base + str(calcular_digito_verificador(base))


def popular(db: Session, hoje: date, semente: int = 42) -> None:
    """Insere categorias, produtos e 30 dias de histórico de vendas."""
    sorteio = random.Random(semente)  # semente fixa: mesmos dados a cada execução
    categorias = {nome: Categoria(nome=nome) for nome in CATEGORIAS}
    db.add_all(categorias.values())

    for i, (nome, categoria, preco, qtd, minimo, dias_validade, vendas_dia) in enumerate(PRODUTOS, 1):
        produto = Produto(
            nome=nome,
            codigo_barras=gerar_ean(i),
            categoria=categorias[categoria],
            preco=preco,
            quantidade=qtd,
            estoque_minimo=minimo,
            data_validade=hoje + timedelta(days=dias_validade),
        )
        db.add(produto)

        saidas = [
            Movimentacao(
                tipo="saida",
                quantidade=max(1, vendas_dia + sorteio.randint(-1, 1)),
                data=hoje - timedelta(days=dia),
                observacao="Vendas do dia",
            )
            for dia in range(DIAS_DE_HISTORICO - 1, -1, -1)
        ]
        # Entrada inicial coerente: o que foi vendido + o que sobrou hoje.
        entrada = Movimentacao(
            tipo="entrada",
            quantidade=qtd + sum(s.quantidade for s in saidas),
            data=hoje - timedelta(days=DIAS_DE_HISTORICO),
            observacao="Recebimento do fornecedor",
        )
        produto.movimentacoes = [entrada, *saidas]

    db.commit()


def main() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        popular(db, date.today())
    print(f"Banco populado: {len(CATEGORIAS)} categorias e {len(PRODUTOS)} produtos.")


if __name__ == "__main__":  # pragma: no cover
    main()
