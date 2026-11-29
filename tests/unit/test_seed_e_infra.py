"""Testes do script de dados de demonstração e da infraestrutura (banco, ciclo de vida)."""
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import inspect, select

from app import database, main, seed
from app.dependencias import obter_hoje
from app.models import Categoria, Movimentacao, Produto
from app.regras.ean import ean13_valido
from app.servicos import inteligencia
from tests.apoio import HOJE


def test_popular_cria_dados_coerentes(fabrica_sessao):
    with fabrica_sessao() as db:
        seed.popular(db, HOJE)
        produtos = list(db.scalars(select(Produto)))

        assert len(list(db.scalars(select(Categoria)))) == len(seed.CATEGORIAS)
        assert len(produtos) == len(seed.PRODUTOS)
        assert all(ean13_valido(p.codigo_barras) for p in produtos)

        # O histórico fecha com o estoque atual: entradas - saídas = quantidade.
        for produto in produtos:
            saldo = sum(
                m.quantidade if m.tipo == "entrada" else -m.quantidade for m in produto.movimentacoes
            )
            assert saldo == produto.quantidade

        # Os dados de demonstração exercitam os recursos inovadores.
        assert inteligencia.promocoes(db, HOJE)
        assert inteligencia.reposicao(db, HOJE, apenas_alertas=True)
        assert inteligencia.indicadores(db, HOJE).produtos_vencidos >= 1


def test_popular_e_deterministico(motor, fabrica_sessao):
    def quantidades_vendidas():
        with fabrica_sessao() as db:
            seed.popular(db, HOJE)
            valores = [m.quantidade for m in db.scalars(select(Movimentacao).order_by(Movimentacao.id))]
        database.Base.metadata.drop_all(motor)
        database.Base.metadata.create_all(motor)
        return valores

    assert quantidades_vendidas() == quantidades_vendidas()


def test_main_do_seed_recria_o_banco(monkeypatch, motor, fabrica_sessao, capsys):
    monkeypatch.setattr(seed, "engine", motor)
    monkeypatch.setattr(seed, "SessionLocal", fabrica_sessao)
    seed.main()
    seed.main()  # rodar duas vezes não duplica dados
    with fabrica_sessao() as db:
        assert len(list(db.scalars(select(Produto)))) == len(seed.PRODUTOS)
    assert "Banco populado" in capsys.readouterr().out


def test_ciclo_de_vida_cria_as_tabelas(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool

    motor_vazio = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    monkeypatch.setattr(main, "engine", motor_vazio)
    with TestClient(main.app):  # o "with" dispara o ciclo de vida
        pass
    assert {"categorias", "produtos", "movimentacoes"} <= set(inspect(motor_vazio).get_table_names())


def test_get_db_abre_e_fecha_sessao(monkeypatch, fabrica_sessao):
    monkeypatch.setattr(database, "SessionLocal", fabrica_sessao)
    gerador = database.get_db()
    sessao = next(gerador)
    assert sessao.is_active
    gerador.close()


def test_obter_hoje_usa_a_data_atual():
    assert obter_hoje() == date.today()
