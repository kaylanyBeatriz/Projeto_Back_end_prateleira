"""Erros de domínio.

Os serviços lançam estes erros sem saber nada de HTTP; um único handler em
``app/main.py`` converte cada um no status HTTP correspondente.
"""


class ErroDeDominio(Exception):
    """Base de todos os erros esperados da aplicação."""

    status_code = 400

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem


class NaoEncontradoError(ErroDeDominio):
    """O recurso pedido na URL não existe (HTTP 404)."""

    status_code = 404


class ConflitoError(ErroDeDominio):
    """A operação conflita com dados existentes, ex.: nome duplicado (HTTP 409)."""

    status_code = 409


class RegraDeNegocioError(ErroDeDominio):
    """Os dados são válidos no formato, mas violam uma regra de negócio (HTTP 422)."""

    status_code = 422
