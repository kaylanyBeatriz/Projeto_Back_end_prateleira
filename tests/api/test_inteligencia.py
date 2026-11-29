"""Testes de API: promoções, reposição e indicadores."""
import pytest

from tests.apoio import dia

# --------------------------------------------------------------- Promoções


def test_promocoes_lista_so_produtos_com_desconto_e_em_estoque(cliente, criar_produto):
    criar_produto(nome="Vence amanhã", data_validade=dia(1))
    criar_produto(nome="Vence em 5 dias", data_validade=dia(5))
    criar_produto(nome="Longe de vencer", data_validade=dia(30))
    criar_produto(nome="Já venceu", data_validade=dia(-1))
    criar_produto(nome="Sem estoque", data_validade=dia(1), quantidade=0)

    promocoes = cliente.get("/api/promocoes").json()
    assert [(p["nome"], p["desconto_sugerido"]) for p in promocoes] == [
        ("Vence amanhã", 50),
        ("Vence em 5 dias", 15),
    ]


def test_promocoes_vazias(cliente):
    assert cliente.get("/api/promocoes").json() == []


# --------------------------------------------------------------- Reposição


def registrar_vendas(movimentar, produto_id, por_dia, dias=30):
    for d in range(dias):
        assert movimentar(produto_id, "saida", por_dia, data=dia(-d)).status_code == 201


def test_reposicao_preve_fim_do_estoque_pelas_vendas(cliente, criar_produto, movimentar):
    # Começa com 70; vende 2 por dia por 30 dias = sobram 10, que duram 5 dias.
    produto = criar_produto(quantidade=70, estoque_minimo=4)
    registrar_vendas(movimentar, produto["id"], por_dia=2)

    [previsao] = cliente.get("/api/reposicao").json()
    assert previsao["quantidade"] == 10
    assert previsao["consumo_medio_diario"] == 2
    assert previsao["dias_restantes"] == 5
    assert previsao["data_estimada_fim"] == dia(5)
    assert previsao["precisa_repor"] is True
    assert previsao["quantidade_sugerida"] == 22
    assert previsao["categoria_nome"] == "Laticínios"


def test_entradas_nao_contam_como_consumo(cliente, criar_produto, movimentar):
    produto = criar_produto(quantidade=10)
    movimentar(produto["id"], "entrada", 500)
    [previsao] = cliente.get("/api/reposicao").json()
    assert previsao["consumo_medio_diario"] == 0
    assert previsao["dias_restantes"] is None


def test_reposicao_ordena_por_urgencia_e_filtra_alertas(cliente, criar_produto, movimentar):
    folgado = criar_produto(nome="Folgado", quantidade=500)
    urgente = criar_produto(nome="Urgente", quantidade=31)
    criar_produto(nome="Abaixo do mínimo sem vendas", quantidade=1, estoque_minimo=5)
    registrar_vendas(movimentar, folgado["id"], por_dia=1)
    registrar_vendas(movimentar, urgente["id"], por_dia=1)  # sobra 1: acaba em 1 dia

    todos = [p["nome"] for p in cliente.get("/api/reposicao").json()]
    assert todos == ["Urgente", "Abaixo do mínimo sem vendas", "Folgado"]

    alertas = cliente.get("/api/reposicao", params={"apenas_alertas": True}).json()
    assert [p["nome"] for p in alertas] == ["Urgente", "Abaixo do mínimo sem vendas"]


# -------------------------------------------------------------- Indicadores


def test_indicadores_sem_produtos(cliente):
    corpo = cliente.get("/api/indicadores").json()
    assert corpo["total_produtos"] == 0
    assert corpo["valor_estoque"] == 0
    assert corpo["por_categoria"] == []


def test_indicadores_consolidam_o_estoque(cliente, criar_produto):
    bebidas = cliente.post("/api/categorias", json={"nome": "Bebidas"}).json()
    criar_produto(preco=10.0, quantidade=5, data_validade=dia(-2))  # vencido: 50
    criar_produto(preco=4.0, quantidade=10, data_validade=dia(2))  # promoção: 40
    criar_produto(preco=2.5, quantidade=2, estoque_minimo=5, data_validade=dia(90))  # abaixo do mínimo: 5
    criar_produto(preco=100.0, quantidade=0, estoque_minimo=0, data_validade=dia(-5))  # vencido, sem estoque
    criar_produto(preco=3.0, quantidade=100, categoria_id=bebidas["id"])  # 300

    corpo = cliente.get("/api/indicadores").json()
    assert corpo["total_produtos"] == 5
    assert corpo["total_itens"] == 117
    assert corpo["valor_estoque"] == pytest.approx(395.0)
    assert corpo["produtos_vencidos"] == 1
    assert corpo["valor_vencido"] == pytest.approx(50.0)
    assert corpo["produtos_em_promocao"] == 1
    assert corpo["valor_em_risco"] == pytest.approx(40.0)
    assert corpo["produtos_abaixo_minimo"] == 1
    assert corpo["por_categoria"] == [
        {"categoria": "Bebidas", "produtos": 1, "itens": 100, "valor": 300.0},
        {"categoria": "Laticínios", "produtos": 4, "itens": 17, "valor": 95.0},
    ]
