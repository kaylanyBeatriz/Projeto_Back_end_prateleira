"""Testes da interface web e da documentação automática."""
import pytest


def test_pagina_inicial_entrega_o_site(cliente):
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/html")
    assert "Prateleira" in resposta.text


@pytest.mark.parametrize(
    "caminho", ["/static/css/estilo.css", "/static/js/app.js", "/static/img/logo.svg"]
)
def test_arquivos_estaticos(cliente, caminho):
    assert cliente.get(caminho).status_code == 200


def test_documentacao_swagger_disponivel(cliente):
    assert cliente.get("/docs").status_code == 200


def test_openapi_lista_todos_os_recursos(cliente):
    caminhos = cliente.get("/openapi.json").json()["paths"]
    for esperado in [
        "/api/categorias",
        "/api/categorias/{categoria_id}",
        "/api/produtos",
        "/api/produtos/{produto_id}",
        "/api/produtos/ean/{codigo_barras}",
        "/api/movimentacoes",
        "/api/promocoes",
        "/api/reposicao",
        "/api/indicadores",
    ]:
        assert esperado in caminhos
