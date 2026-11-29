"""Testes de API: CRUD de categorias."""


def test_cria_categoria(cliente):
    resposta = cliente.post("/api/categorias", json={"nome": "  Hortifruti  "})
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["nome"] == "Hortifruti"  # espaços extras removidos
    assert corpo["total_produtos"] == 0
    assert isinstance(corpo["id"], int)


def test_nao_permite_nome_duplicado_mesmo_com_maiusculas(cliente, categoria):
    resposta = cliente.post("/api/categorias", json={"nome": "LATICÍNIOS"})
    assert resposta.status_code == 409
    assert "Já existe" in resposta.json()["detail"]


def test_valida_tamanho_do_nome(cliente):
    assert cliente.post("/api/categorias", json={"nome": "A"}).status_code == 422
    assert cliente.post("/api/categorias", json={"nome": "x" * 51}).status_code == 422
    assert cliente.post("/api/categorias", json={}).status_code == 422


def test_recusa_campos_desconhecidos(cliente):
    resposta = cliente.post("/api/categorias", json={"nome": "Bebidas", "cor": "azul"})
    assert resposta.status_code == 422


def test_lista_em_ordem_alfabetica_com_total_de_produtos(cliente, categoria, criar_produto):
    cliente.post("/api/categorias", json={"nome": "Bebidas"})
    criar_produto()
    criar_produto()

    corpo = cliente.get("/api/categorias").json()
    assert [c["nome"] for c in corpo] == ["Bebidas", "Laticínios"]
    assert [c["total_produtos"] for c in corpo] == [0, 2]


def test_detalha_categoria(cliente, categoria):
    resposta = cliente.get(f"/api/categorias/{categoria['id']}")
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Laticínios"


def test_detalhe_de_categoria_inexistente_retorna_404(cliente):
    resposta = cliente.get("/api/categorias/999")
    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Categoria 999 não encontrada"}


def test_renomeia_categoria(cliente, categoria):
    resposta = cliente.put(f"/api/categorias/{categoria['id']}", json={"nome": "Frios e laticínios"})
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Frios e laticínios"


def test_renomear_para_o_mesmo_nome_e_permitido(cliente, categoria):
    resposta = cliente.put(f"/api/categorias/{categoria['id']}", json={"nome": "laticínios"})
    assert resposta.status_code == 200


def test_renomear_para_nome_de_outra_categoria_retorna_409(cliente, categoria):
    outra = cliente.post("/api/categorias", json={"nome": "Bebidas"}).json()
    resposta = cliente.put(f"/api/categorias/{outra['id']}", json={"nome": "Laticínios"})
    assert resposta.status_code == 409


def test_renomear_categoria_inexistente_retorna_404(cliente):
    assert cliente.put("/api/categorias/999", json={"nome": "Bebidas"}).status_code == 404


def test_remove_categoria_vazia(cliente, categoria):
    resposta = cliente.delete(f"/api/categorias/{categoria['id']}")
    assert resposta.status_code == 204
    assert resposta.content == b""
    assert cliente.get(f"/api/categorias/{categoria['id']}").status_code == 404


def test_nao_remove_categoria_com_produtos(cliente, categoria, criar_produto):
    criar_produto()
    resposta = cliente.delete(f"/api/categorias/{categoria['id']}")
    assert resposta.status_code == 409
    assert "possui 1 produto(s)" in resposta.json()["detail"]


def test_remover_categoria_inexistente_retorna_404(cliente):
    assert cliente.delete("/api/categorias/999").status_code == 404
