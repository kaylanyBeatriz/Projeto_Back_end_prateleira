"""Testes de API: CRUD de produtos, filtros e campos calculados."""
import pytest

from app.seed import gerar_ean
from tests.apoio import dia


def corpo_produto(categoria_id, **campos):
    dados = {
        "nome": "Iogurte natural",
        "codigo_barras": gerar_ean(500),
        "categoria_id": categoria_id,
        "preco": 3.89,
        "quantidade": 10,
        "estoque_minimo": 4,
        "data_validade": dia(20),
    }
    dados.update(campos)
    return dados


# ------------------------------------------------------------------ Criação


def test_cria_produto_com_campos_calculados(cliente, categoria):
    resposta = cliente.post("/api/produtos", json=corpo_produto(categoria["id"], data_validade=dia(2)))
    assert resposta.status_code == 201
    produto = resposta.json()
    assert produto["categoria_nome"] == "Laticínios"
    assert produto["dias_para_vencer"] == 2
    assert produto["status_validade"] == "critico"
    assert produto["desconto_sugerido"] == 30
    assert produto["preco_promocional"] == 2.72  # 3,89 - 30%
    assert produto["abaixo_do_minimo"] is False


def test_preco_e_arredondado_em_centavos(cliente, categoria):
    resposta = cliente.post("/api/produtos", json=corpo_produto(categoria["id"], preco=4.999))
    assert resposta.json()["preco"] == 5.0


def test_produto_abaixo_do_minimo(criar_produto):
    assert criar_produto(quantidade=2, estoque_minimo=5)["abaixo_do_minimo"] is True


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("nome", "A"),
        ("preco", 0),
        ("preco", -1),
        ("quantidade", -1),
        ("estoque_minimo", -5),
        ("categoria_id", 0),
        ("data_validade", "31/12/2026"),
        ("codigo_barras", "123"),
    ],
)
def test_valida_formato_dos_campos(cliente, categoria, campo, valor):
    corpo = corpo_produto(categoria["id"])
    corpo[campo] = valor
    resposta = cliente.post("/api/produtos", json=corpo)
    assert resposta.status_code == 422


def test_recusa_ean_com_digito_verificador_errado(cliente, categoria):
    ean = gerar_ean(500)
    errado = ean[:-1] + str((int(ean[-1]) + 1) % 10)
    resposta = cliente.post("/api/produtos", json=corpo_produto(categoria["id"], codigo_barras=errado))
    assert resposta.status_code == 422
    assert "código de barras inválido" in resposta.text


def test_recusa_ean_duplicado(cliente, categoria):
    cliente.post("/api/produtos", json=corpo_produto(categoria["id"]))
    resposta = cliente.post("/api/produtos", json=corpo_produto(categoria["id"], nome="Outro"))
    assert resposta.status_code == 409
    assert "já está cadastrado" in resposta.json()["detail"]


def test_recusa_categoria_inexistente(cliente, categoria):
    resposta = cliente.post("/api/produtos", json=corpo_produto(999))
    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Categoria 999 não existe"


# ------------------------------------------------------------------- Leitura


def test_detalha_produto(cliente, criar_produto):
    produto = criar_produto(nome="Manteiga")
    resposta = cliente.get(f"/api/produtos/{produto['id']}")
    assert resposta.status_code == 200
    assert resposta.json() == produto


def test_produto_inexistente_retorna_404(cliente):
    resposta = cliente.get("/api/produtos/999")
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Produto 999 não encontrado"


def test_busca_por_codigo_de_barras(cliente, criar_produto):
    produto = criar_produto()
    resposta = cliente.get(f"/api/produtos/ean/{produto['codigo_barras']}")
    assert resposta.status_code == 200
    assert resposta.json()["id"] == produto["id"]


def test_busca_por_codigo_de_barras_inexistente(cliente):
    assert cliente.get(f"/api/produtos/ean/{gerar_ean(1)}").status_code == 404


def test_lista_ordenada_pelo_vencimento(cliente, criar_produto):
    criar_produto(nome="Vence depois", data_validade=dia(40))
    criar_produto(nome="Vence antes", data_validade=dia(1))
    nomes = [p["nome"] for p in cliente.get("/api/produtos").json()]
    assert nomes == ["Vence antes", "Vence depois"]


def test_filtra_por_categoria(cliente, criar_produto):
    bebidas = cliente.post("/api/categorias", json={"nome": "Bebidas"}).json()
    criar_produto(nome="Leite")
    criar_produto(nome="Suco", categoria_id=bebidas["id"])
    resposta = cliente.get("/api/produtos", params={"categoria_id": bebidas["id"]})
    assert [p["nome"] for p in resposta.json()] == ["Suco"]


def test_filtra_por_status(cliente, criar_produto):
    criar_produto(nome="Vencido", data_validade=dia(-1))
    criar_produto(nome="Em dia", data_validade=dia(60))
    resposta = cliente.get("/api/produtos", params={"status": "vencido"})
    assert [p["nome"] for p in resposta.json()] == ["Vencido"]


def test_filtro_de_status_invalido_retorna_422(cliente):
    assert cliente.get("/api/produtos", params={"status": "estragado"}).status_code == 422


def test_busca_por_parte_do_nome_sem_diferenciar_maiusculas(cliente, criar_produto):
    criar_produto(nome="Queijo minas")
    criar_produto(nome="Leite")
    resposta = cliente.get("/api/produtos", params={"busca": "QUEIJO"})
    assert [p["nome"] for p in resposta.json()] == ["Queijo minas"]


def test_busca_pelo_ean_completo(cliente, criar_produto):
    alvo = criar_produto(nome="Alvo")
    criar_produto(nome="Outro")
    resposta = cliente.get("/api/produtos", params={"busca": alvo["codigo_barras"]})
    assert [p["nome"] for p in resposta.json()] == ["Alvo"]


# ---------------------------------------------------------------- Atualização


def test_atualiza_produto(cliente, categoria, criar_produto):
    produto = criar_produto()
    novos = corpo_produto(
        categoria["id"], nome="Leite desnatado", codigo_barras=produto["codigo_barras"], preco=6.10
    )
    resposta = cliente.put(f"/api/produtos/{produto['id']}", json=novos)
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Leite desnatado"
    assert resposta.json()["preco"] == 6.10


def test_atualizacao_troca_categoria_e_reflete_no_nome(cliente, criar_produto, categoria):
    bebidas = cliente.post("/api/categorias", json={"nome": "Bebidas"}).json()
    produto = criar_produto()
    novos = corpo_produto(bebidas["id"], codigo_barras=produto["codigo_barras"])
    resposta = cliente.put(f"/api/produtos/{produto['id']}", json=novos)
    assert resposta.json()["categoria_nome"] == "Bebidas"


def test_atualizar_para_ean_de_outro_produto_retorna_409(cliente, categoria, criar_produto):
    primeiro = criar_produto()
    segundo = criar_produto()
    corpo = corpo_produto(categoria["id"], codigo_barras=primeiro["codigo_barras"])
    assert cliente.put(f"/api/produtos/{segundo['id']}", json=corpo).status_code == 409


def test_atualizar_produto_inexistente_retorna_404(cliente, categoria):
    assert cliente.put("/api/produtos/999", json=corpo_produto(categoria["id"])).status_code == 404


def test_atualizar_com_dados_invalidos_retorna_422(cliente, categoria, criar_produto):
    produto = criar_produto()
    corpo = corpo_produto(categoria["id"], preco=-3)
    assert cliente.put(f"/api/produtos/{produto['id']}", json=corpo).status_code == 422


# ------------------------------------------------------------------- Remoção


def test_remove_produto_e_seu_historico(cliente, criar_produto, movimentar):
    produto = criar_produto()
    movimentar(produto["id"], "saida", 2)

    resposta = cliente.delete(f"/api/produtos/{produto['id']}")
    assert resposta.status_code == 204
    assert cliente.get(f"/api/produtos/{produto['id']}").status_code == 404
    assert cliente.get("/api/movimentacoes", params={"produto_id": produto["id"]}).json() == []


def test_remover_produto_inexistente_retorna_404(cliente):
    assert cliente.delete("/api/produtos/999").status_code == 404
