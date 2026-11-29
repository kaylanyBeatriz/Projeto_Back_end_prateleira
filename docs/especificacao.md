# Especificação — Prateleira

> Sistema de controle de produtos para mercados, com foco em **reduzir desperdício**.
> Data: 27/11/2026 · Stack: Python 3.9+ · FastAPI · SQLAlchemy 2 · SQLite · Pytest

## 1. Problema

Mercados perdem dinheiro de duas formas silenciosas:

1. **Produtos que vencem na prateleira** — ninguém percebe a tempo de fazer promoção.
2. **Ruptura de estoque** — o produto acaba antes de o pedido de reposição ser feito.

O Prateleira resolve as duas com regras simples e explicáveis sobre os dados que o
mercado já tem: data de validade e histórico de vendas (saídas).

## 2. Escopo

### CRUD (critério Funcionalidade)

| Recurso         | Create | Read | Update | Delete | Observações |
|-----------------|:------:|:----:|:------:|:------:|-------------|
| Categorias      | ✅ | ✅ | ✅ | ✅ | Nome único (sem diferenciar maiúsculas). Não exclui categoria com produtos. |
| Produtos        | ✅ | ✅ | ✅ | ✅ | EAN-13 único e validado. Filtros por categoria, status e busca. |
| Movimentações   | ✅ | ✅ | —  | —  | Entradas/saídas de estoque. **Imutáveis** (histórico auditável). |

### Recursos inovadores (critério Inovação)

1. **Promoção anti-desperdício** — cada produto recebe um status de validade e um
   desconto sugerido progressivo:

   | Dias até vencer | Status    | Desconto sugerido |
   |-----------------|-----------|-------------------|
   | < 0             | vencido   | 0% (retirar da venda) |
   | 0 a 1           | crítico   | 50% |
   | 2 a 3           | crítico   | 30% |
   | 4 a 7           | atenção   | 15% |
   | > 7             | ok        | 0% |

2. **Previsão de reposição** — a partir das saídas dos últimos 30 dias calcula o
   consumo médio diário, em quantos dias o estoque acaba e quanto comprar para
   cobrir 14 dias de consumo + estoque mínimo. Alerta quando faltam ≤ 7 dias ou o estoque
   está abaixo do mínimo.

3. **Validação de EAN-13** — o código de barras é validado pelo dígito verificador
   (mesmo algoritmo dos leitores de caixa), evitando cadastro com erro de digitação.

4. **Painel de indicadores** — valor total em estoque, valor vencido (perda), valor
   em risco (que a promoção pode salvar), produtos abaixo do mínimo e valor por
   categoria.

### Interface web

Página única servida pela própria API em `/`, com identidade visual própria
(ver `docs/identidade-visual.md`). Consome apenas a API REST — o front não tem
regra de negócio.

## 3. Arquitetura

```
Requisição HTTP
   │
   ▼
app/rotas/        → camada HTTP: valida entrada (schemas), traduz para status HTTP
   │
   ▼
app/servicos/     → casos de uso: acessa o banco, aplica regras, lança erros de domínio
   │
   ├──► app/regras/   → regras de negócio PURAS (sem banco): validade, reposição, EAN
   ▼
app/models.py     → tabelas (SQLAlchemy)  →  SQLite
```

- **Erros de domínio** (`app/excecoes.py`): `NaoEncontradoError` → 404,
  `ConflitoError` → 409, `RegraDeNegocioError` → 422. Um único handler em
  `main.py` converte para HTTP.
- **Data de "hoje" injetável** (`app/dependencias.py`): as regras recebem `hoje`
  como parâmetro, e a API obtém via dependência. Nos testes a data é fixa, então
  os resultados não mudam com o calendário.

## 4. Endpoints

| Método | Caminho | Descrição |
|--------|---------|-----------|
| GET/POST | `/api/categorias` | Lista / cria categoria |
| GET/PUT/DELETE | `/api/categorias/{id}` | Detalha / atualiza / remove |
| GET/POST | `/api/produtos` | Lista (filtros `categoria_id`, `status`, `busca`) / cria |
| GET | `/api/produtos/ean/{codigo}` | Busca pelo código de barras |
| GET/PUT/DELETE | `/api/produtos/{id}` | Detalha / atualiza / remove |
| GET/POST | `/api/movimentacoes` | Lista (filtro `produto_id`) / registra entrada ou saída |
| GET | `/api/promocoes` | Produtos com desconto sugerido |
| GET | `/api/reposicao` | Previsão de reposição (`apenas_alertas=true`) |
| GET | `/api/indicadores` | Indicadores do painel |

## 5. Testes

- `tests/unit/` — regras puras (validade, reposição, EAN) com casos de borda.
- `tests/api/` — cada endpoint com `TestClient` e banco SQLite em memória
  (caminho feliz, validações, 404, 409, 422).
- Meta: **≥ 95% de cobertura** (`pytest --cov=app`).

## 6. Fora do escopo (YAGNI)

Autenticação de usuários, múltiplas lojas, integração com PDV e leitura de código
de barras pela câmera. Ficam como evolução futura citada na apresentação.
