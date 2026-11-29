<p align="center">
  <img src="app/static/img/logo.svg" width="88" alt="Logo Prateleira">
</p>

<h1 align="center">Prateleira</h1>
<p align="center"><strong>Estoque fresco, zero desperdício.</strong><br>
Controle de produtos para mercados, com promoção anti-desperdício e previsão de reposição.</p>

---

## O problema

Mercados perdem dinheiro de duas formas silenciosas: **produtos que vencem na prateleira**
sem ninguém perceber a tempo, e **ruptura de estoque** (o produto acaba antes de o pedido
ser feito). O Prateleira usa dados que o mercado já tem — validade e histórico de vendas —
para avisar antes que isso aconteça.

## Funcionalidades

| | Recurso | O que faz |
|---|---|---|
| 🧾 | **CRUD de categorias** | Criar, listar, renomear e excluir (não exclui se houver produtos). |
| 📦 | **CRUD de produtos** | Cadastro completo com filtros por categoria, status de validade e busca por nome/EAN. |
| 🔁 | **Movimentações** | Entradas e saídas de estoque; histórico imutável (auditável). Saída maior que o estoque é recusada. |
| 🏷️ | **Promoção anti-desperdício** | Desconto sugerido automático: 7 dias → 15%, 3 dias → 30%, 1 dia → 50%. |
| 📈 | **Previsão de reposição** | Consumo médio dos últimos 30 dias → em quantos dias acaba e quanto comprar. |
| ✅ | **Validação de EAN-13** | Confere o dígito verificador do código de barras, como o leitor do caixa. |
| 📊 | **Painel de indicadores** | Valor em estoque, valor vencido (perda), valor em risco e valor por categoria. |
| 🖥️ | **Site** | Interface web com identidade visual própria, servida pela própria API. |

## Como rodar

Pré-requisito: **Python 3.9 ou superior**.

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed              # (opcional) dados de demonstração
uvicorn app.main:app --reload
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload
```

Depois abra:

- **Site:** http://127.0.0.1:8000/
- **Documentação interativa da API (Swagger):** http://127.0.0.1:8000/docs

> `python -m app.seed` **apaga** o banco e cria 7 categorias, 16 produtos e 30 dias de
> histórico de vendas. As datas são relativas a hoje, então sempre haverá produtos em
> promoção e precisando de reposição — ideal para a apresentação.

## Testes

```bash
pytest                       # roda os 130 testes
pytest --cov=app             # com relatório de cobertura (100%)
pytest --cov=app --cov-report=html   # relatório navegável em htmlcov/index.html
```

| Pasta | O que testa |
|---|---|
| `tests/unit/` | Regras puras (validade, desconto, reposição, EAN), com casos de borda, e o script de seed. |
| `tests/api/` | Cada endpoint via `TestClient`: caminho feliz, validações (422), não encontrado (404) e conflitos (409). |

Cada teste usa um **banco SQLite novo em memória** e uma **data de "hoje" fixa**, então os
resultados não dependem do dia em que rodam nem de testes anteriores.

## Arquitetura

```
app/
├── main.py            # cria o FastAPI, registra rotas, trata erros, serve o site
├── config.py          # números das regras de negócio (faixas de desconto, janelas...)
├── database.py        # conexão SQLAlchemy
├── models.py          # tabelas: Categoria, Produto, Movimentacao
├── schemas.py         # contratos de entrada/saída (validação com Pydantic)
├── excecoes.py        # erros de domínio → 404 / 409 / 422
├── dependencias.py    # data de "hoje" injetável
├── regras/            # REGRAS PURAS (sem banco): validade, reposição, EAN
├── servicos/          # casos de uso: banco + regras
├── rotas/             # camada HTTP (endpoints)
├── seed.py            # dados de demonstração
└── static/            # site: index.html, css/, js/, img/
```

Fluxo de uma requisição: **rota** (valida o formato) → **serviço** (busca no banco e aplica
as regras) → **regras** (cálculo puro) → resposta. Os serviços não sabem nada de HTTP: lançam
`NaoEncontradoError`, `ConflitoError` ou `RegraDeNegocioError`, e um único handler em
`main.py` transforma cada um no status HTTP certo.

### Decisões técnicas (para a apresentação)

| Decisão | Por quê |
|---|---|
| **FastAPI** | Validação automática com Pydantic e documentação Swagger gerada sozinha. |
| **SQLite + SQLAlchemy** | Zero instalação; o ORM permite trocar por PostgreSQL só mudando `PRATELEIRA_DB_URL`. |
| **Regras puras em `app/regras/`** | Sem banco nem HTTP: fáceis de entender, explicar e testar. |
| **"Hoje" como dependência** | Testes determinísticos — o resultado não muda com o calendário. |
| **Movimentações imutáveis** | Histórico confiável; correção é feita com uma movimentação inversa. |
| **Status e descontos calculados, não salvos** | Mudam todo dia; salvar exigiria uma rotina diária para atualizar. |
| **Front sem regra de negócio** | O site só exibe o que a API calcula; a API é a fonte da verdade. |

## Endpoints

| Método | Caminho | Descrição |
|---|---|---|
| GET / POST | `/api/categorias` | Lista / cria |
| GET / PUT / DELETE | `/api/categorias/{id}` | Detalha / renomeia / remove |
| GET / POST | `/api/produtos` | Lista (`categoria_id`, `status`, `busca`) / cria |
| GET | `/api/produtos/ean/{codigo}` | Busca pelo código de barras |
| GET / PUT / DELETE | `/api/produtos/{id}` | Detalha / atualiza / remove |
| GET / POST | `/api/movimentacoes` | Histórico (`produto_id`) / registra entrada ou saída |
| GET | `/api/promocoes` | Produtos com desconto anti-desperdício |
| GET | `/api/reposicao` | Previsão de reposição (`apenas_alertas=true`) |
| GET | `/api/indicadores` | Indicadores do painel |

## Documentos do projeto

- [Especificação](docs/especificacao.md)
- [Identidade visual](docs/identidade-visual.md)
- [Roteiro da apresentação](docs/roteiro-apresentacao.md)
- [Modelo de ata de reunião](docs/modelos/ata-reuniao.md)
- [Relatório de impeditivos](docs/modelos/relatorio-impeditivos.md)

## Próximos passos (evolução)

Login e perfis de usuário · leitura do código de barras pela câmera · várias lojas ·
integração com o PDV para registrar vendas automaticamente · sugestão de compra que
considere o prazo de validade do lote.
