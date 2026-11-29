"""Testes da previsão de reposição."""
from datetime import date, timedelta

from app.regras.reposicao import consumo_medio_diario, prever_reposicao

HOJE = date(2026, 3, 10)


def ha(dias: int) -> date:
    return HOJE - timedelta(days=dias)


def vendas_diarias(quantidade_por_dia: int, dias: int = 30):
    return [(ha(d), quantidade_por_dia) for d in range(dias)]


class TestConsumoMedio:
    def test_media_das_saidas_na_janela(self):
        assert consumo_medio_diario(vendas_diarias(2), HOJE) == 2

    def test_ignora_saidas_fora_da_janela(self):
        saidas = [(ha(0), 30), (ha(30), 1000), (ha(45), 1000)]  # 30 dias atrás já fica fora
        assert consumo_medio_diario(saidas, HOJE) == 1

    def test_ignora_saidas_com_data_futura(self):
        assert consumo_medio_diario([(HOJE + timedelta(days=1), 300)], HOJE) == 0

    def test_janela_personalizada(self):
        saidas = [(ha(0), 7), (ha(6), 7), (ha(7), 100)]
        assert consumo_medio_diario(saidas, HOJE, janela_dias=7) == 2

    def test_sem_saidas(self):
        assert consumo_medio_diario([], HOJE) == 0


class TestPrevisao:
    def test_sem_consumo_e_acima_do_minimo_nao_precisa_repor(self):
        p = prever_reposicao(quantidade=50, estoque_minimo=10, saidas=[], hoje=HOJE)
        assert p.consumo_medio_diario == 0
        assert p.dias_restantes is None
        assert p.data_estimada_fim is None
        assert p.precisa_repor is False
        assert p.quantidade_sugerida == 0

    def test_sem_consumo_mas_abaixo_do_minimo_sugere_completar_o_minimo(self):
        p = prever_reposicao(quantidade=3, estoque_minimo=10, saidas=[], hoje=HOJE)
        assert p.precisa_repor is True
        assert p.quantidade_sugerida == 7

    def test_estoque_igual_ao_minimo_nao_e_abaixo(self):
        p = prever_reposicao(quantidade=10, estoque_minimo=10, saidas=[], hoje=HOJE)
        assert p.precisa_repor is False

    def test_estoque_acaba_em_poucos_dias(self):
        # 2 por dia e 10 em estoque: acaba em 5 dias (<= 7, então alerta).
        p = prever_reposicao(quantidade=10, estoque_minimo=4, saidas=vendas_diarias(2), hoje=HOJE)
        assert p.consumo_medio_diario == 2
        assert p.dias_restantes == 5
        assert p.data_estimada_fim == HOJE + timedelta(days=5)
        assert p.precisa_repor is True
        # cobre 14 dias (28) + mínimo (4) - estoque atual (10)
        assert p.quantidade_sugerida == 22

    def test_limite_de_alerta_de_sete_dias(self):
        p = prever_reposicao(quantidade=14, estoque_minimo=0, saidas=vendas_diarias(2), hoje=HOJE)
        assert p.dias_restantes == 7
        assert p.precisa_repor is True

    def test_estoque_folgado_nao_precisa_repor(self):
        p = prever_reposicao(quantidade=100, estoque_minimo=10, saidas=vendas_diarias(2), hoje=HOJE)
        assert p.dias_restantes == 50
        assert p.precisa_repor is False
        assert p.quantidade_sugerida == 0

    def test_estoque_zerado_com_consumo(self):
        p = prever_reposicao(quantidade=0, estoque_minimo=0, saidas=vendas_diarias(1), hoje=HOJE)
        assert p.dias_restantes == 0
        assert p.data_estimada_fim == HOJE
        assert p.quantidade_sugerida == 14

    def test_dias_restantes_arredondados_e_data_pelo_dia_inteiro(self):
        # 1/3 por dia (10 em 30 dias) e 5 em estoque: 15 dias.
        saidas = [(ha(d), 1) for d in range(0, 30, 3)]
        p = prever_reposicao(quantidade=5, estoque_minimo=0, saidas=saidas, hoje=HOJE)
        assert p.consumo_medio_diario == 0.33
        assert p.dias_restantes == 15.0
        assert p.data_estimada_fim == HOJE + timedelta(days=15)
