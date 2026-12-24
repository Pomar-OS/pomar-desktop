.pragma library
// Lógica do Palco (Stage Manager), sem KWin: grupos de janelas, ordem dos recentes, geometria do palco e da faixa.
// O main.qml traduz eventos do KWin em chamadas daqui e aplica o "plano" devolvido (mostrar/esconder/posicionar).
// Testado no QJSEngine por teste_palco.py (a linha .pragma é tirada antes).
//
// Estado: { grupos: [ {id, janelas: [chave...], ultima: chave} ] em ordem de uso (0 = o mais recente),
//           ativo: id do grupo no palco (ou null = mesa à vista), seq }
// Janela: { chave: texto único (internalId), app: classe do app (resourceClass) }

var MAX_FAIXA = 6;

function novoEstado() {
    return { grupos: [], ativo: null, seq: 0, apps: {} };
}

function _indice(e, id) {
    for (var i = 0; i < e.grupos.length; i++)
        if (e.grupos[i].id === id) return i;
    return -1;
}

function grupoDe(e, chave) {
    for (var i = 0; i < e.grupos.length; i++)
        if (e.grupos[i].janelas.indexOf(chave) >= 0) return e.grupos[i];
    return null;
}

function grupoAtivo(e) {
    var i = _indice(e, e.ativo);
    return i >= 0 ? e.grupos[i] : null;
}

function _frente(e, g) {
    var i = _indice(e, g.id);
    if (i > 0) { e.grupos.splice(i, 1); e.grupos.unshift(g); }
}

function _novoGrupo(e, chave) {
    e.seq += 1;
    var g = { id: "g" + e.seq, janelas: [chave], ultima: chave };
    e.grupos.unshift(g);
    return g;
}

// Plano: o que o main.qml faz no KWin. mostrar = janelas do palco (a última fica ativa), esconder = as outras.
function plano(e) {
    var g = grupoAtivo(e), mostrar = [], esconder = [];
    for (var i = 0; i < e.grupos.length; i++) {
        var gi = e.grupos[i];
        for (var j = 0; j < gi.janelas.length; j++)
            (g && gi.id === g.id ? mostrar : esconder).push(gi.janelas[j]);
    }
    return { mostrar: mostrar, esconder: esconder, ativar: g ? g.ultima : null };
}

// Janela nova. "Todas de Uma Vez": entra no grupo que já tem o app (e o grupo vem para o palco).
// "Uma de Cada Vez": cada janela é um grupo; a nova vai para o palco e a anterior para a faixa.
function adicionar(e, j, umaDeCada) {
    if (grupoDe(e, j.chave)) return ativar(e, j.chave);
    e.apps[j.chave] = j.app;
    var g = null;
    if (!umaDeCada) {
        for (var i = 0; i < e.grupos.length && !g; i++)
            for (var k = 0; k < e.grupos[i].janelas.length; k++)
                if (e.apps[e.grupos[i].janelas[k]] === j.app) { g = e.grupos[i]; break; }
    }
    if (g) { g.janelas.push(j.chave); g.ultima = j.chave; _frente(e, g); }
    else g = _novoGrupo(e, j.chave);
    e.ativo = g.id;
    return plano(e);
}

// Janela fechada (ou minimizada pela pessoa: vai para a Dock, como no Mac). O palco não puxa outro grupo sozinho.
function remover(e, chave) {
    var g = grupoDe(e, chave);
    delete e.apps[chave];
    if (!g) return plano(e);
    g.janelas.splice(g.janelas.indexOf(chave), 1);
    if (g.ultima === chave) g.ultima = g.janelas.length ? g.janelas[g.janelas.length - 1] : null;
    if (!g.janelas.length) {
        e.grupos.splice(_indice(e, g.id), 1);
        if (e.ativo === g.id) e.ativo = null;
    }
    return plano(e);
}

// Ativar uma janela (clique na faixa, Alt+Tab, Dock): o grupo dela vai para o palco.
function ativar(e, chave) {
    var g = grupoDe(e, chave);
    if (!g) return plano(e);
    g.ultima = chave;
    _frente(e, g);
    e.ativo = g.id;
    return plano(e);
}

function trocarPara(e, id) {
    var i = _indice(e, id);
    if (i < 0) return plano(e);
    return ativar(e, e.grupos[i].ultima || e.grupos[i].janelas[0]);
}

// Arrastar uma miniatura para o palco: o grupo dela junta-se ao do palco.
function agrupar(e, id) {
    var g = grupoAtivo(e), i = _indice(e, id);
    if (i < 0) return plano(e);
    var outro = e.grupos[i];
    if (!g) return trocarPara(e, id);
    if (outro.id === g.id) return plano(e);
    g.janelas = g.janelas.concat(outro.janelas);
    g.ultima = outro.ultima || g.ultima;
    e.grupos.splice(i, 1);
    return plano(e);
}

// Arrastar uma janela do palco para a faixa: ela sai do grupo e vira um grupo na faixa.
function separar(e, chave) {
    var g = grupoDe(e, chave);
    if (!g || g.janelas.length < 2) {
        if (g && g.id === e.ativo) e.ativo = null;
        return plano(e);
    }
    g.janelas.splice(g.janelas.indexOf(chave), 1);
    if (g.ultima === chave) g.ultima = g.janelas[g.janelas.length - 1];
    e.seq += 1;
    var n = { id: "g" + e.seq, janelas: [chave], ultima: chave };
    var gi = _indice(e, g.id);
    e.grupos.splice(gi + 1, 0, n);
    return plano(e);
}

// Clique no papel de parede: tudo vai para a faixa (a mesa fica à vista).
function mostrarMesa(e) {
    e.ativo = null;
    return plano(e);
}

// Grupos da faixa, do mais recente para o mais antigo, sem o do palco, no máximo MAX_FAIXA.
function faixa(e, max) {
    var m = max || MAX_FAIXA, r = [];
    for (var i = 0; i < e.grupos.length && r.length < m; i++)
        if (e.grupos[i].id !== e.ativo) r.push(e.grupos[i]);
    return r;
}

// Monta o estado a partir das janelas abertas (de baixo para cima na pilha; a última é a ativa).
function construir(janelas, ativa, umaDeCada) {
    var e = novoEstado();
    for (var i = 0; i < janelas.length; i++) adicionar(e, janelas[i], umaDeCada);
    if (ativa && grupoDe(e, ativa)) ativar(e, ativa);
    return e;
}

// ------------------------------------------------------------ geometria
// Largura da faixa: ~13% da tela (como no Mac), entre 150 e 230 px.
function larguraFaixa(area) {
    return Math.max(150, Math.min(230, Math.round(area.width * 0.13)));
}

// Área do palco: a de trabalho sem a faixa (e uma margem).
function areaPalco(area, faixaVisivel, margem) {
    var f = faixaVisivel ? larguraFaixa(area) : 0, m = margem === undefined ? 12 : margem;
    return { x: area.x + f + m, y: area.y + m, width: area.width - f - 2 * m, height: area.height - 2 * m };
}

// Posição de uma janela no palco: cabe → fica onde está; invade a faixa ou sai do palco → vai para o centro;
// maior que o palco → encolhe para caber (respeitando o tamanho mínimo).
function posicionar(geo, palco, minimo) {
    var w = Math.min(geo.width, palco.width), h = Math.min(geo.height, palco.height);
    if (minimo) { w = Math.max(w, minimo.width || 0); h = Math.max(h, minimo.height || 0); }
    var x = geo.x, y = geo.y;
    var dentro = x >= palco.x && y >= palco.y && x + w <= palco.x + palco.width && y + h <= palco.y + palco.height;
    if (!dentro) {
        x = Math.round(palco.x + (palco.width - w) / 2);
        y = Math.max(palco.y, Math.min(y, palco.y + palco.height - h));
        if (y + h > palco.y + palco.height || y < palco.y) y = Math.round(palco.y + (palco.height - h) / 2);
    }
    return { x: x, y: y, width: w, height: h };
}

// A janela cobre a faixa? (então a faixa se esconde até o ponteiro ir à borda esquerda, como no Mac)
function cobreFaixa(geo, area) {
    return geo.x < area.x + larguraFaixa(area) && geo.x + geo.width > area.x && geo.y < area.y + area.height &&
           geo.y + geo.height > area.y;
}

// Posições (y) das miniaturas na faixa: centradas na vertical, com espaço igual.
function posicoesFaixa(n, area, alto, espaco) {
    var e = espaco === undefined ? 18 : espaco, total = n * alto + Math.max(0, n - 1) * e, r = [];
    var y0 = Math.round(area.y + (area.height - total) / 2);
    for (var i = 0; i < n; i++) r.push(y0 + i * (alto + e));
    return r;
}

// Soltou o arrasto da miniatura neste x (global): agrupar se passou da faixa.
function soltouNoPalco(x, area) {
    return x > area.x + larguraFaixa(area) + 24;
}

// O clique na mesa deve mostrar a mesa? (opção "Sempre" / "Somente no Stage Manager"; ignora a ativação
// automática da mesa logo depois de fechar ou minimizar a última janela)
function cliqueNaMesa(opcao, palcoLigado, msDesdeUltimoFechamento) {
    if (msDesdeUltimoFechamento !== undefined && msDesdeUltimoFechamento < 500) return false;
    return opcao === "sempre" || (opcao === "palco" && palcoLigado);
}
