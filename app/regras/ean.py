"""Validação de códigos de barras EAN-13 (padrão usado nos produtos do Brasil).

O 13º dígito é um dígito verificador calculado a partir dos 12 primeiros.
Se alguém digitar um número errado, a conta não fecha e o cadastro é recusado.
"""


def _somente_digitos(texto: str) -> bool:
    # isascii() evita aceitar dígitos "exóticos" do Unicode, como "²".
    return texto.isascii() and texto.isdigit()


def calcular_digito_verificador(doze_digitos: str) -> int:
    """Calcula o dígito verificador de um EAN-13.

    Os dígitos em posição par (1ª, 3ª, ...) têm peso 1 e os de posição ímpar
    (2ª, 4ª, ...) têm peso 3. O dígito é o que falta para a soma chegar ao
    próximo múltiplo de 10.

    >>> calcular_digito_verificador("400638133393")
    1
    """
    if len(doze_digitos) != 12 or not _somente_digitos(doze_digitos):
        raise ValueError("informe exatamente 12 dígitos")
    soma = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(doze_digitos))
    return (10 - soma % 10) % 10


def ean13_valido(codigo: str) -> bool:
    """Indica se ``codigo`` é um EAN-13 com dígito verificador correto."""
    if len(codigo) != 13 or not _somente_digitos(codigo):
        return False
    return calcular_digito_verificador(codigo[:12]) == int(codigo[12])
