"""Testes de API: entradas e saídas de estoque."""
import pytest

from tests.apoio import HOJE, dia


def quantidade_atual(cliente, produto_id):
    return cliente.get(f"/api/produtos/{produto_id}").json()["quantidade"]


def test_entrada_aumenta_o_estoque(cliente, criar_produto, movimentar):
    produto = criar_produto(quantidade=10)
    resposta = movimentar(produto["id"], "entrada", 15, observacao="Fornecedor")
    assert resposta.status_code == 201
    assert resposta.json()["tipo"] == "entrada"
    assert resposta.json()["observacao"] == "Fornecedor"
    assert quantidade_atual(cliente, produto["id"]) == 25


def test_saida_diminui_o_estoque(cliente, criar_produto, movimentar):
    produto = criar_produto(quantidade=10)
    assert movimentar(produto["id"], "saida", 4).status_code == 201
    assert quantidade_atual(cliente, produto["id"]) == 6


def test_saida_de_todo_o_estoque_e_permitida(cliente, criar_produto, movimentar):
    produto = criar_produto(quantidade=3)
    assert movimentar(produto["id"], "saida", 3).status_code == 201
    assert quantidade_atual(cliente, produto["id"]) == 0


def test_saida_maior_que_o_estoque_e_recusada_sem_alterar_nada(cliente, criar_produto, movimentar):
    produto = criar_produto(nome="Iogurte", quantidade=3)
    resposta = movimentar(produto["id"], "saida", 4)
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Estoque insuficiente: há 3 unidade(s) de 'Iogurte'"
    assert quantidade_atual(cliente, produto["id"]) == 3
    assert cliente.get("/api/movimentacoes").json() == []


def test_data_padrao_e_hoje(criar_produto, movimentar):
    produto = criar_produto()
    assert movimentar(produto["id"], "entrada", 1).json()["data"] == HOJE.isoformat()


def test_aceita_data_retroativa(criar_produto, movimentar):
    produto = criar_produto()
    assert movimentar(produto["id"], "saida", 1, data=dia(-3)).json()["data"] == dia(-3)


def test_recusa_data_futura(criar_produto, movimentar):
    produto = criar_produto()
    resposta = movimentar(produto["id"], "entrada", 1, data=dia(1))
    assert resposta.status_code == 422
    assert "futuro" in resposta.json()["detail"]


def test_recusa_produto_inexistente(movimentar):
    resposta = movimentar(999, "entrada", 1)
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Produto 999 não existe"


@pytest.mark.parametrize(
    "tipo, quantidade",
    [("entrada", 0), ("saida", -2), ("devolucao", 1)],
)
def test_valida_tipo_e_quantidade(criar_produto, movimentar, tipo, quantidade):
    produto = criar_produto()
    assert movimentar(produto["id"], tipo, quantidade).status_code == 422


def test_lista_historico_do_mais_recente_e_filtra_por_produto(cliente, criar_produto, movimentar):
    leite = criar_produto(nome="Leite")
    queijo = criar_produto(nome="Queijo")
    movimentar(leite["id"], "saida", 1, data=dia(-5))
    movimentar(leite["id"], "saida", 2, data=dia(-1))
    movimentar(queijo["id"], "entrada", 3)

    todas = cliente.get("/api/movimentacoes").json()
    assert [m["quantidade"] for m in todas] == [3, 2, 1]

    do_leite = cliente.get("/api/movimentacoes", params={"produto_id": leite["id"]}).json()
    assert [m["data"] for m in do_leite] == [dia(-1), dia(-5)]


def test_movimentacoes_nao_podem_ser_editadas_nem_apagadas(cliente, criar_produto, movimentar):
    produto = criar_produto()
    movimentacao = movimentar(produto["id"], "entrada", 1).json()
    assert cliente.put(f"/api/movimentacoes/{movimentacao['id']}", json={}).status_code in (404, 405)
    assert cliente.delete(f"/api/movimentacoes/{movimentacao['id']}").status_code in (404, 405)
