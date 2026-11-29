/**
 * Prateleira — interface web.
 *
 * Este arquivo só consome a API REST (/api/...). Nenhuma regra de negócio fica
 * aqui: status de validade, descontos e previsões já chegam prontos do back-end.
 */

const API = "/api";
const $ = (seletor, raiz = document) => raiz.querySelector(seletor);

// ============================================================== Utilitários

const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const numero = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });

const ROTULO_STATUS = { ok: "Em dia", atencao: "Atenção", critico: "Crítico", vencido: "Vencido" };

const NOME_CAMPO = {
  nome: "Nome",
  codigo_barras: "Código de barras",
  categoria_id: "Categoria",
  preco: "Preço",
  quantidade: "Quantidade",
  estoque_minimo: "Estoque mínimo",
  data_validade: "Validade",
  observacao: "Observação",
};

/** Escapa texto antes de colocar em HTML (evita injeção de código). */
function esc(texto) {
  const mapa = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  return String(texto ?? "").replace(/[&<>"']/g, (c) => mapa[c]);
}

function dataBR(iso) {
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}

function textoDias(dias) {
  if (dias < -1) return `venceu há ${-dias} dias`;
  if (dias === -1) return "venceu ontem";
  if (dias === 0) return "vence hoje";
  if (dias === 1) return "vence amanhã";
  return `vence em ${dias} dias`;
}

const chip = (status) => `<span class="chip chip--${status}">${ROTULO_STATUS[status]}</span>`;

/** Chama a API e devolve o JSON; em caso de erro lança Error com a mensagem do back-end. */
async function api(caminho, opcoes = {}) {
  const resposta = await fetch(API + caminho, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
  if (resposta.status === 204) return null;
  const corpo = await resposta.json().catch(() => null);
  if (!resposta.ok) throw new Error(mensagemDeErro(corpo, resposta.status));
  return corpo;
}

const enviar = (caminho, metodo, dados) => api(caminho, { method: metodo, body: JSON.stringify(dados) });

function mensagemDeErro(corpo, status) {
  const detalhe = corpo?.detail;
  if (typeof detalhe === "string") return detalhe;
  if (Array.isArray(detalhe)) {
    // Erros de validação do FastAPI: [{loc: [..., "campo"], msg: "..."}]
    return detalhe
      .map((e) => {
        const campo = e.loc?.[e.loc.length - 1];
        const mensagem = String(e.msg).replace(/^Value error, /, "");
        return NOME_CAMPO[campo] ? `${NOME_CAMPO[campo]}: ${mensagem}` : mensagem;
      })
      .join(" · ");
  }
  return `Erro inesperado (${status})`;
}

function aviso(mensagem, erro = false) {
  const el = document.createElement("div");
  el.className = erro ? "aviso aviso--erro" : "aviso";
  el.textContent = mensagem;
  $("#avisos").append(el);
  setTimeout(() => el.remove(), 4500);
}

function mostrarErro(elemento, mensagem) {
  elemento.textContent = mensagem;
  elemento.hidden = !mensagem;
}

// ============================================================== Navegação

const SECOES = {
  painel: carregarPainel,
  produtos: carregarProdutos,
  promocoes: carregarPromocoes,
  reposicao: carregarReposicao,
  categorias: carregarCategorias,
};

function navegar() {
  const pedida = location.hash.slice(1);
  const aba = pedida in SECOES ? pedida : "painel";
  document.querySelectorAll(".secao").forEach((s) => (s.hidden = s.id !== `secao-${aba}`));
  document.querySelectorAll(".abas a").forEach((a) => {
    if (a.dataset.aba === aba) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  window.scrollTo(0, 0);
  SECOES[aba]().catch((e) => aviso(e.message, true));
}

// ============================================================== Categorias (cache)

let categorias = [];

async function atualizarCategorias() {
  categorias = await api("/categorias");
  const opcoes = categorias.map((c) => `<option value="${c.id}">${esc(c.nome)}</option>`).join("");
  const filtro = $("#filtro-categoria");
  const selecionada = filtro.value;
  filtro.innerHTML = `<option value="">Todas as categorias</option>${opcoes}`;
  filtro.value = selecionada;
  $("#produto-categoria").innerHTML = opcoes;
}

// ============================================================== Painel

function kpi(rotulo, valor, detalhe, variante = "") {
  return `
    <div class="kpi ${variante ? `kpi--${variante}` : ""}">
      <div class="kpi__rotulo">${rotulo}</div>
      <div class="kpi__valor">${valor}</div>
      <div class="kpi__detalhe">${detalhe}</div>
    </div>`;
}

const itemVazio = (texto) => `<li class="vazio">${texto}</li>`;

async function carregarPainel() {
  const [ind, produtos, repor] = await Promise.all([
    api("/indicadores"),
    api("/produtos"),
    api("/reposicao?apenas_alertas=true"),
  ]);

  const hoje = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" });
  $("#data-hoje").textContent = hoje;

  $("#kpis").innerHTML = [
    kpi("Valor em estoque", moeda.format(ind.valor_estoque), `${ind.total_itens} itens · ${ind.total_produtos} produtos`),
    kpi("Em risco — promover", moeda.format(ind.valor_em_risco), `${ind.produtos_em_promocao} produto(s) perto de vencer`, "alerta"),
    kpi("Vencido — perda", moeda.format(ind.valor_vencido), `${ind.produtos_vencidos} produto(s) para retirar`, "perigo"),
    kpi("Abaixo do mínimo", ind.produtos_abaixo_minimo, "produto(s) para repor", ind.produtos_abaixo_minimo ? "alerta" : ""),
  ].join("");

  // A API já devolve os produtos ordenados pelo vencimento.
  const vencendo = produtos.filter((p) => p.quantidade > 0 && p.status_validade !== "ok").slice(0, 6);
  $("#lista-vencendo").innerHTML = vencendo.length
    ? vencendo
        .map(
          (p) => `
      <li>
        <div><div class="item__nome">${esc(p.nome)}</div>
          <div class="item__meta">${textoDias(p.dias_para_vencer)} · ${p.quantidade} un.</div></div>
        ${p.desconto_sugerido ? `<span class="chip chip--critico">−${p.desconto_sugerido}%</span>` : chip(p.status_validade)}
      </li>`
        )
        .join("")
    : itemVazio("Nada perto de vencer. 🎉");

  $("#lista-repor").innerHTML = repor.length
    ? repor
        .slice(0, 6)
        .map(
          (p) => `
      <li>
        <div><div class="item__nome">${esc(p.nome)}</div>
          <div class="item__meta">${p.dias_restantes === null ? "abaixo do mínimo" : `acaba em ${numero.format(p.dias_restantes)} dia(s)`} · ${p.quantidade} un.</div></div>
        <strong>comprar ${p.quantidade_sugerida}</strong>
      </li>`
        )
        .join("")
    : itemVazio("Estoque em dia.");

  const maior = Math.max(1, ...ind.por_categoria.map((c) => c.valor));
  $("#barras-categoria").innerHTML = ind.por_categoria.length
    ? ind.por_categoria
        .map(
          (c) => `
      <div class="barra">
        <span>${esc(c.categoria)}</span>
        <div class="barra__trilho"><div class="barra__preenchimento" style="width:${(c.valor / maior) * 100}%"></div></div>
        <span class="barra__valor">${moeda.format(c.valor)}</span>
      </div>`
        )
        .join("")
    : `<p class="apoio">Cadastre produtos para ver os valores por categoria.</p>`;
}

// ============================================================== Produtos

let produtosPorId = new Map();

async function carregarProdutos() {
  await atualizarCategorias();
  const filtros = [...new FormData($("#filtros"))].filter(([, valor]) => valor);
  const produtos = await api(`/produtos?${new URLSearchParams(filtros)}`);
  produtosPorId = new Map(produtos.map((p) => [p.id, p]));

  $("#tabela-produtos").innerHTML = produtos.length
    ? produtos.map(linhaProduto).join("")
    : `<tr><td colspan="6" class="vazio">Nenhum produto encontrado.</td></tr>`;
}

function linhaProduto(p) {
  const preco = p.desconto_sugerido
    ? `<span class="preco-antigo">${moeda.format(p.preco)}</span><span class="preco-promo">${moeda.format(p.preco_promocional)}</span>`
    : moeda.format(p.preco);
  const estoque = p.abaixo_do_minimo ? `<span class="alerta-texto">${p.quantidade}</span>` : p.quantidade;
  return `
    <tr>
      <td><div class="item__nome">${esc(p.nome)}</div><div class="item__meta">EAN ${esc(p.codigo_barras)}</div></td>
      <td>${esc(p.categoria_nome)}</td>
      <td class="num">${preco}</td>
      <td class="num">${estoque} <span class="item__meta">/ mín. ${p.estoque_minimo}</span></td>
      <td>${chip(p.status_validade)}<div class="item__meta">${dataBR(p.data_validade)} · ${textoDias(p.dias_para_vencer)}</div></td>
      <td><div class="acoes">
        <button class="botao botao--pequeno" type="button" data-acao="movimentar" data-id="${p.id}">Estoque</button>
        <button class="botao botao--pequeno" type="button" data-acao="editar" data-id="${p.id}">Editar</button>
        <button class="botao botao--pequeno botao--perigo" type="button" data-acao="excluir" data-id="${p.id}">Excluir</button>
      </div></td>
    </tr>`;
}

async function excluirProduto(produto) {
  const ok = confirm(`Excluir "${produto.nome}"? O histórico de movimentações também será apagado.`);
  if (!ok) return;
  await api(`/produtos/${produto.id}`, { method: "DELETE" });
  aviso("Produto excluído.");
  await carregarProdutos();
}

// ----- Formulário de produto (criar e editar)

const CAMPOS_PRODUTO = ["nome", "codigo_barras", "categoria_id", "preco", "data_validade", "quantidade", "estoque_minimo"];
let produtoEmEdicao = null;

async function abrirFormProduto(produto = null) {
  await atualizarCategorias();
  if (!categorias.length) {
    aviso("Cadastre uma categoria antes de criar produtos.", true);
    location.hash = "#categorias";
    return;
  }
  produtoEmEdicao = produto;
  const form = $("#form-produto");
  form.reset();
  $("#titulo-produto").textContent = produto ? "Editar produto" : "Novo produto";
  if (produto) CAMPOS_PRODUTO.forEach((campo) => (form.elements[campo].value = produto[campo]));
  mostrarErro($("#erro-produto"), "");
  $("#dialogo-produto").showModal();
}

async function salvarProduto(form) {
  const dados = Object.fromEntries(new FormData(form));
  dados.categoria_id = Number(dados.categoria_id);
  dados.preco = Number(dados.preco);
  dados.quantidade = Number.parseInt(dados.quantidade, 10);
  dados.estoque_minimo = Number.parseInt(dados.estoque_minimo, 10);

  if (produtoEmEdicao) await enviar(`/produtos/${produtoEmEdicao.id}`, "PUT", dados);
  else await enviar("/produtos", "POST", dados);

  aviso(produtoEmEdicao ? "Produto atualizado." : "Produto cadastrado.");
}

// ----- Movimentação de estoque

let produtoMovimentado = null;

async function abrirMovimentacao(produto) {
  produtoMovimentado = produto;
  $("#form-movimentacao").reset();
  $("#titulo-mov").textContent = `${produto.nome} · ${produto.quantidade} em estoque`;
  mostrarErro($("#erro-mov"), "");
  const historico = await api(`/movimentacoes?produto_id=${produto.id}`);
  $("#historico-mov").innerHTML = historico.length
    ? historico
        .slice(0, 10)
        .map(
          (m) => `
      <li>
        <span class="${m.tipo}">${m.tipo === "entrada" ? "+" : "−"}${m.quantidade}</span>
        <span>${esc(m.observacao || (m.tipo === "entrada" ? "Entrada" : "Saída"))}</span>
        <span class="item__meta">${dataBR(m.data)}</span>
      </li>`
        )
        .join("")
    : itemVazio("Sem movimentações ainda.");
  $("#dialogo-movimentacao").showModal();
}

async function salvarMovimentacao(form) {
  const dados = Object.fromEntries(new FormData(form));
  await enviar("/movimentacoes", "POST", {
    produto_id: produtoMovimentado.id,
    tipo: dados.tipo,
    quantidade: Number.parseInt(dados.quantidade, 10),
    observacao: dados.observacao || null,
  });
  aviso(dados.tipo === "entrada" ? "Entrada registrada." : "Saída registrada.");
}

/**
 * Liga um <form method="dialog"> ao seu salvamento: o botão "salvar" valida e
 * chama a API; se der erro, a mensagem aparece no próprio diálogo.
 */
function ligarDialogo(form, erroEl, salvar) {
  form.addEventListener("submit", async (evento) => {
    if (evento.submitter?.value !== "salvar") return; // cancelar: deixa fechar
    evento.preventDefault();
    if (!form.reportValidity()) return;
    try {
      await salvar(form);
      form.closest("dialog").close();
      await carregarProdutos();
    } catch (erro) {
      mostrarErro(erroEl, erro.message);
    }
  });
}

// ============================================================== Promoções

async function carregarPromocoes() {
  const promocoes = await api("/promocoes");
  $("#grade-promocoes").innerHTML = promocoes.length
    ? promocoes
        .map(
          (p) => `
      <article class="etiqueta etiqueta--${p.desconto_sugerido}">
        <span class="etiqueta__desconto">−${p.desconto_sugerido}%</span>
        <p class="etiqueta__nome">${esc(p.nome)}</p>
        <span class="item__meta">${esc(p.categoria_nome)}</span>
        <div class="etiqueta__precos">
          <span class="etiqueta__novo">${moeda.format(p.preco_promocional)}</span>
          <span class="etiqueta__antigo">${moeda.format(p.preco)}</span>
        </div>
        <div class="etiqueta__rodape"><span>${textoDias(p.dias_para_vencer)}</span><span>${p.quantidade} un.</span></div>
      </article>`
        )
        .join("")
    : `<p class="vazio-grande">Nenhum produto perto de vencer. Nada a promover hoje.</p>`;
}

// ============================================================== Reposição

async function carregarReposicao() {
  const apenasAlertas = $("#apenas-alertas").checked;
  const itens = await api(`/reposicao?apenas_alertas=${apenasAlertas}`);
  $("#tabela-reposicao").innerHTML = itens.length
    ? itens
        .map((p) => {
          const acaba =
            p.dias_restantes === null
              ? `<span class="item__meta">sem vendas recentes</span>`
              : `${numero.format(p.dias_restantes)} dia(s)<div class="item__meta">${dataBR(p.data_estimada_fim)}</div>`;
          return `
        <tr>
          <td><div class="item__nome">${esc(p.nome)}</div><div class="item__meta">${esc(p.categoria_nome)}</div></td>
          <td class="num">${p.quantidade < p.estoque_minimo ? `<span class="alerta-texto">${p.quantidade}</span>` : p.quantidade}
            <span class="item__meta">/ mín. ${p.estoque_minimo}</span></td>
          <td class="num">${numero.format(p.consumo_medio_diario)}</td>
          <td>${p.precisa_repor ? '<span class="chip chip--critico">Repor</span> ' : ""}${acaba}</td>
          <td class="num">${p.precisa_repor ? `<strong>${p.quantidade_sugerida} un.</strong>` : "—"}</td>
        </tr>`;
        })
        .join("")
    : `<tr><td colspan="5" class="vazio">Nenhum produto precisa de reposição agora.</td></tr>`;
}

// ============================================================== Categorias

async function carregarCategorias() {
  await atualizarCategorias();
  $("#lista-categorias").innerHTML = categorias.length
    ? categorias
        .map(
          (c) => `
      <li>
        <span class="nome">${esc(c.nome)}</span>
        <span class="contagem">${c.total_produtos} produto(s)</span>
        <button class="botao botao--pequeno" type="button" data-acao="renomear" data-id="${c.id}">Renomear</button>
        <button class="botao botao--pequeno botao--perigo" type="button" data-acao="excluir" data-id="${c.id}">Excluir</button>
      </li>`
        )
        .join("")
    : `<li class="vazio-grande">Nenhuma categoria. Comece criando uma acima.</li>`;
}

async function acaoCategoria(acao, categoria) {
  if (acao === "renomear") {
    const nome = prompt("Novo nome da categoria:", categoria.nome);
    if (!nome || nome.trim() === categoria.nome) return;
    await enviar(`/categorias/${categoria.id}`, "PUT", { nome });
    aviso("Categoria renomeada.");
  } else if (acao === "excluir") {
    if (!confirm(`Excluir a categoria "${categoria.nome}"?`)) return;
    await api(`/categorias/${categoria.id}`, { method: "DELETE" });
    aviso("Categoria excluída.");
  }
  await carregarCategorias();
}

// ============================================================== Eventos

function aoClicarEm(seletor, tratador) {
  $(seletor).addEventListener("click", (evento) => {
    const botao = evento.target.closest("button[data-acao]");
    if (botao) tratador(botao.dataset.acao, Number(botao.dataset.id)).catch((e) => aviso(e.message, true));
  });
}

function iniciar() {
  window.addEventListener("hashchange", navegar);

  $("#novo-produto").addEventListener("click", () => abrirFormProduto().catch((e) => aviso(e.message, true)));

  aoClicarEm("#tabela-produtos", async (acao, id) => {
    const produto = produtosPorId.get(id);
    if (acao === "editar") await abrirFormProduto(produto);
    if (acao === "movimentar") await abrirMovimentacao(produto);
    if (acao === "excluir") await excluirProduto(produto);
  });

  aoClicarEm("#lista-categorias", (acao, id) => acaoCategoria(acao, categorias.find((c) => c.id === id)));

  // Filtros: selects atualizam na hora; a busca espera o usuário parar de digitar.
  const filtros = $("#filtros");
  let espera;
  filtros.addEventListener("submit", (e) => e.preventDefault());
  filtros.addEventListener("change", () => carregarProdutos().catch((e) => aviso(e.message, true)));
  filtros.addEventListener("input", (e) => {
    if (e.target.name !== "busca") return;
    clearTimeout(espera);
    espera = setTimeout(() => carregarProdutos().catch((err) => aviso(err.message, true)), 250);
  });

  $("#apenas-alertas").addEventListener("change", () => carregarReposicao().catch((e) => aviso(e.message, true)));

  $("#form-categoria").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const form = evento.target;
    try {
      await enviar("/categorias", "POST", { nome: form.elements.nome.value });
      form.reset();
      aviso("Categoria criada.");
      await carregarCategorias();
    } catch (erro) {
      aviso(erro.message, true);
    }
  });

  ligarDialogo($("#form-produto"), $("#erro-produto"), salvarProduto);
  ligarDialogo($("#form-movimentacao"), $("#erro-mov"), salvarMovimentacao);

  navegar();
}

iniciar();
