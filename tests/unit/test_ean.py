"""Testes da validação de EAN-13."""
import pytest

from app.regras.ean import calcular_digito_verificador, ean13_valido
from app.seed import gerar_ean


def test_calcula_digito_verificador_de_exemplo_conhecido():
    # Exemplo clássico de EAN-13 (4006381333931).
    assert calcular_digito_verificador("400638133393") == 1


def test_digito_zero_quando_soma_ja_e_multiplo_de_10():
    assert calcular_digito_verificador("000000000000") == 0


@pytest.mark.parametrize("entrada", ["", "12345678901", "1234567890123", "40063813339A"])
def test_digito_verificador_recusa_entrada_que_nao_tem_12_digitos(entrada):
    with pytest.raises(ValueError):
        calcular_digito_verificador(entrada)


def test_ean_valido():
    assert ean13_valido("4006381333931") is True


@pytest.mark.parametrize(
    "codigo",
    [
        "4006381333932",  # dígito verificador errado
        "400638133393",  # 12 dígitos
        "40063813339310",  # 14 dígitos
        "400638133393X",  # letra
        "4006381 33931",  # espaço
        "²²²²²²²²²²²²²",  # dígitos Unicode que não são 0-9
        "",
    ],
)
def test_ean_invalido(codigo):
    assert ean13_valido(codigo) is False


@pytest.mark.parametrize("sequencial", [1, 2, 99, 123456789])
def test_eans_gerados_pelo_seed_sao_validos(sequencial):
    codigo = gerar_ean(sequencial)
    assert codigo.startswith("789")
    assert ean13_valido(codigo)
