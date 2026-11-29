# Roteiro da apresentação (≈ 10 minutos)

> Antes de começar: `python -m app.seed` e `uvicorn app.main:app` — abra o site e o `/docs`
> em abas separadas. Deixe um terminal pronto para rodar `pytest --cov=app`.

| Tempo | Parte | O que mostrar | Critério |
|---|---|---|---|
| 1 min | **Problema** | Mercados perdem com produto vencido e com ruptura de estoque. | Inovação |
| 2 min | **Demo do CRUD** | Aba *Categorias*: criar uma. Aba *Produtos*: cadastrar com EAN errado (mostra o erro), corrigir, editar, excluir. | Funcionalidade |
| 2 min | **Inovação** | *Promoções*: etiquetas com desconto progressivo. *Estoque*: registrar uma saída e ver a *Reposição* mudar. *Painel*: valor em risco x valor vencido. | Inovação |
| 1 min | **API** | No `/docs`, executar `GET /api/reposicao?apenas_alertas=true`. | Funcionalidade |
| 2 min | **Código** | Mostrar `app/regras/validade.py` (regra pura e simples) e o caminho rota → serviço → regra. | Qualidade |
| 1 min | **Testes** | Rodar `pytest --cov=app`: 130 testes, 100% de cobertura. Mostrar um teste de borda (`test_validade.py`). | Testes |
| 1 min | **Decisões e próximos passos** | Tabela "Decisões técnicas" do README e "Próximos passos". | Apresentação |

## Perguntas prováveis (e respostas curtas)

- **Por que o status não é salvo no banco?** Porque muda todo dia sem ninguém editar o
  produto. Calculando na hora, está sempre certo.
- **Por que movimentação não tem editar/excluir?** É histórico. Para corrigir, registra-se
  uma movimentação inversa — como no extrato bancário.
- **Como os testes não quebram com a data?** A data de "hoje" é uma dependência; nos
  testes ela é fixa (`tests/apoio.py`).
- **E se o produto não tiver vendas?** Não há previsão de dias (`dias_restantes = null`);
  só alerta se estiver abaixo do estoque mínimo.
- **Por que 15/30/50%?** São parâmetros em `app/config.py`; o mercado pode ajustar sem
  mexer na lógica.
