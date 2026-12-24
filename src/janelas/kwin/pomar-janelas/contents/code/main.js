// Janelas lado a lado como no macOS Sequoia/Tahoe (script do KWin 5.27, X11).
// - Metades e quartos pelo encaixe rápido do próprio KWin (o mesmo do arrastar até a borda): soltar a
//   janela fora do encaixe devolve o tamanho de antes, como no Mac.
// - "Janelas encaixadas têm margens": a margem vira o "padding" dos encaixes rápidos.
// - Preencher, Centralizar e Retornar ao Tamanho Anterior pela geometria calculada aqui.
// - Menu do botão verde: parar o ponteiro sobre o botão abre o menu (macbook-janelas, por D-Bus);
//   a escolha volta na resposta da chamada e é aplicada à janela do botão.
// - Atalhos: o keyd entrega Control+Option+tecla como Meta+Ctrl+Alt+tecla (tecla que o MacBook não tem),
//   assim não colide com Cmd+Option (que chega como Ctrl+Alt).
// As funções puras (geometria, alvo do ponteiro) são testadas por teste_janelas.py com um KWin falso.

var SERVICO = "br.pomar.Janelas";

function cfg() {
    return {
        margens: readConfig("Margens", true) === true || readConfig("Margens", true) === "true",
        margem: Number(readConfig("Margem", 6)),
        menu: readConfig("MenuVerde", true) === true || readConfig("MenuVerde", true) === "true",
        botaoX: Number(readConfig("BotaoX", 68)),      // canto do botão verde dentro da moldura
        botaoY: Number(readConfig("BotaoY", 10)),
        botaoLado: Number(readConfig("BotaoLado", 16)),
        atraso: Number(readConfig("Atraso", 400))      // ms parado sobre o botão até abrir o menu
    };
}
var C = cfg();

// ---------------------------------------------------------------- geometria (funções puras)
function ret(x, y, w, h) { return { x: Math.round(x), y: Math.round(y), width: Math.round(w), height: Math.round(h) }; }

function dentro(p, r) { return p.x >= r.x && p.y >= r.y && p.x < r.x + r.width && p.y < r.y + r.height; }

// Preencher: a área útil (sem barra e Dock), com a margem nas quatro bordas se ligada
function preencher(area, margem) {
    var m = margem || 0;
    return ret(area.x + m, area.y + m, area.width - 2 * m, area.height - 2 * m);
}

// Centralizar: mesmo tamanho (limitado à área), no meio da área útil
function centralizar(area, atual) {
    var w = Math.min(atual.width, area.width), h = Math.min(atual.height, area.height);
    return ret(area.x + (area.width - w) / 2, area.y + (area.height - h) / 2, w, h);
}

// Modo de um encaixe rápido pela geometria relativa (0..1) do tile do KWin
function modoDoTile(rel) {
    if (!rel) return "";
    var e = rel.x < 0.01, d = rel.x + rel.width > 0.99, c = rel.y < 0.01, b = rel.y + rel.height > 0.99;
    if (e && d && c && b) return "";
    if (c && b) return e ? "esquerda" : (d ? "direita" : "");
    if (e && d) return c ? "cima" : (b ? "baixo" : "");
    if (c && e) return "sup-esq";
    if (c && d) return "sup-dir";
    if (b && e) return "inf-esq";
    if (b && d) return "inf-dir";
    return "";
}

// O botão verde (o terceiro à esquerda: fechar, minimizar, maximizar) dentro da moldura da janela
function retBotao(frame, c) {
    return ret(frame.x + c.botaoX, frame.y + c.botaoY, c.botaoLado, c.botaoLado);
}

function visivel(w, desktop) {
    return !w.minimized && !w.deleted && (w.onAllDesktops || w.desktop === desktop || w.desktop === -1);
}

// A janela mais à frente sob o ponteiro (painéis e Dock contam: cobrem as de baixo)
function janelaSob(p, lista, desktop) {
    var melhor = null;
    for (var i = 0; i < lista.length; i++) {
        var w = lista[i];
        if (w.desktopWindow || !visivel(w, desktop) || !dentro(p, w.frameGeometry)) continue;
        if (!melhor || w.stackingOrder > melhor.stackingOrder) melhor = w;
    }
    return melhor;
}

function temBotaoVerde(w) {
    return !!w && w.normalWindow && !w.noBorder && !w.fullScreen && w.resizeable !== false && w.maximizable !== false;
}

function sobBotaoVerde(p, lista, desktop, c) {
    var w = janelaSob(p, lista, desktop);
    if (!temBotaoVerde(w)) return null;
    return dentro(p, retBotao(w.frameGeometry, c)) ? w : null;
}

// Outras janelas para "Organizar": as mais recentes (mais à frente) da mesma tela e mesa
function outras(w, lista, desktop) {
    var r = [];
    for (var i = 0; i < lista.length; i++) {
        var o = lista[i];
        if (o === w || !o.normalWindow || !visivel(o, desktop) || o.screen !== w.screen || o.resizeable === false) continue;
        r.push(o);
    }
    r.sort(function (a, b) { return b.stackingOrder - a.stackingOrder; });
    return r;
}

// ---------------------------------------------------------------- estado por janela
var anterior = {};     // geometria livre antes da primeira ação (para "Retornar ao Tamanho Anterior")
var maximizada = {};

function id(w) { return String(w.internalId); }

function area(w) { return workspace.clientArea(KWin.MaximizeArea, w); }

function ehRapido(t) { return !!t && !!t.parent && String(t.parent).indexOf("QuickRootTile") >= 0; }

function modoAtual(w) { return ehRapido(w.tile) ? modoDoTile(w.tile.relativeGeometry) : ""; }

var SLOT = {
    "esquerda": "slotWindowQuickTileLeft", "direita": "slotWindowQuickTileRight",
    "cima": "slotWindowQuickTileTop", "baixo": "slotWindowQuickTileBottom",
    "sup-esq": "slotWindowQuickTileTopLeft", "sup-dir": "slotWindowQuickTileTopRight",
    "inf-esq": "slotWindowQuickTileBottomLeft", "inf-dir": "slotWindowQuickTileBottomRight"
};

// Os encaixes do KWin agem na janela ativa, e no X11 a troca de janela ativa só vale quando o X confirma o
// foco. Por isso cada ação espera a janela dela ficar ativa (fila), com um limite para não travar.
var fila = [], esperando = null;
var espera = new QTimer();
espera.singleShot = true;
espera.interval = 600;
espera.timeout.connect(function () { if (esperando) { fila.shift(); esperando = null; proxima(); } });

function proxima() {
    while (fila.length && !esperando) {
        var t = fila[0];
        if (t.w.deleted) { fila.shift(); continue; }
        if (workspace.activeClient === t.w) { fila.shift(); t.fn(); continue; }
        esperando = t;
        espera.start();
        workspace.activeClient = t.w;
    }
}

function comAtiva(w, fn) {
    fila.push({ w: w, fn: fn });
    if (!esperando) proxima();
}

workspace.clientActivated.connect(function (c) {
    if (esperando && c === esperando.w) { espera.stop(); esperando = null; proxima(); }
});

// Tira do encaixe ou da maximização (o KWin devolve a geometria de antes). A janela já está ativa.
// O "tile" da janela pode ficar velho em relação ao modo interno do KWin (então o primeiro atalho encaixa
// em vez de soltar): se continuar encaixada, repete.
function soltar(w) {
    var m = modoAtual(w);
    if (m && workspace.activeClient === w) {     // os encaixes agem na ativa: nunca em outra janela
        workspace[SLOT[m]]();
        if (modoAtual(w) === m) workspace[SLOT[m]]();
        return true;
    }
    if (maximizada[id(w)]) { w.setMaximize(false, false); return true; }
    return false;
}

function guardar(w) {
    if (!modoAtual(w) && !maximizada[id(w)] && !anterior[id(w)]) {
        var g = w.frameGeometry;
        anterior[id(w)] = ret(g.x, g.y, g.width, g.height);
    }
}

function encaixar(w, modo) {
    if (modoAtual(w) === modo || workspace.activeClient !== w) return;   // repetir não faz nada, como no Mac
    guardar(w);
    soltar(w);                              // senão o KWin combinaria os modos (esquerda + cima = quarto)
    workspace[SLOT[modo]]();
    aplicarMargem(w);
}

function definir(w, g) { w.frameGeometry = g; }

var acoes = {
    preencher: function (w) {
        if (!C.margens) { if (modoAtual(w)) soltar(w); w.setMaximize(true, true); return; }
        guardar(w); soltar(w);
        definir(w, preencher(area(w), C.margem));
    },
    centralizar: function (w) {         // como no Mac: o tamanho atual, no meio da tela
        var g = w.frameGeometry;
        guardar(w); soltar(w);
        definir(w, centralizar(area(w), g));
    },
    retornar: function (w) {
        if (soltar(w)) { delete anterior[id(w)]; return; }
        var a = anterior[id(w)];
        if (a) { definir(w, a); delete anterior[id(w)]; }
    },
    "tela-cheia": function (w) { w.fullScreen = !w.fullScreen; }
};

var ORGANIZAR = {
    "org-esq-dir": ["esquerda", "direita"], "org-dir-esq": ["direita", "esquerda"],
    "org-cima-baixo": ["cima", "baixo"], "org-baixo-cima": ["baixo", "cima"],
    "org-quartos": ["sup-esq", "sup-dir", "inf-esq", "inf-dir"]
};

// Organizar: a janela vai para o primeiro lugar; as mais recentes da mesma tela ocupam os outros.
// A janela escolhida é a última a ser encaixada, para terminar ativa.
function organizar(w, modos) {
    var lista = [w].concat(outras(w, workspace.clientList(), workspace.currentDesktop));
    for (var i = modos.length - 1; i >= 0; i--) {
        if (lista[i]) (function (o, m) { comAtiva(o, function () { encaixar(o, m); }); })(lista[i], modos[i]);
    }
}

function executar(nome, w) {
    if (!w || !nome) return;
    if (ORGANIZAR[nome]) { organizar(w, ORGANIZAR[nome]); return; }
    if (nome.indexOf("tela:") === 0) { workspace.sendClientToScreen(w, Number(nome.substring(5))); return; }
    if (SLOT[nome]) { comAtiva(w, function () { encaixar(w, nome); }); return; }
    if (acoes[nome]) comAtiva(w, function () { acoes[nome](w); });
}

// ---------------------------------------------------------------- margens nos encaixes
function aplicarMargem(w) {
    var t = w.tile;
    if (!ehRapido(t)) return;               // os encaixes do editor (Meta+T) têm o próprio espaçamento
    var quer = C.margens ? C.margem : 0;
    if (t.padding !== quer) t.padding = quer;
}

function vigiar(w) {
    if (!w || !w.normalWindow) return;
    w.tileChanged.connect(function () { aplicarMargem(w); });
    // movida ou redimensionada à mão: a geometria livre passa a ser a nova
    w.clientFinishUserMovedResized.connect(function () { movendo = false; if (!modoAtual(w)) delete anterior[id(w)]; });
    w.clientStartUserMovedResized.connect(function () { movendo = true; });
    aplicarMargem(w);
}

// ---------------------------------------------------------------- menu do botão verde
var movendo = false, menuAberto = false, esperarSair = false;

function telas() {
    var r = [];
    for (var i = 0; i < workspace.numScreens; i++) {
        var g = workspace.clientArea(KWin.ScreenArea, i, workspace.currentDesktop);
        r.push({ x: g.x, y: g.y, width: g.width, height: g.height });
    }
    return r;
}

function infoMenu(w) {
    var b = retBotao(w.frameGeometry, C);
    return {
        botao: b, tela: w.screen, telas: telas(), telaCheia: !!w.fullScreen,
        modo: modoAtual(w), voltar: !!(modoAtual(w) || maximizada[id(w)] || anterior[id(w)]),
        janelas: outras(w, workspace.clientList(), workspace.currentDesktop).length + 1
    };
}

var seguranca = new QTimer();       // se o serviço não responder, o menu não fica "aberto" para sempre
seguranca.singleShot = true;
seguranca.interval = 30000;
seguranca.timeout.connect(function () { menuAberto = false; });

function abrirMenu(w) {
    menuAberto = true;
    seguranca.start();
    callDBus(SERVICO, "/Janelas", SERVICO, "Mostrar", JSON.stringify(infoMenu(w)), function (escolha) {
        menuAberto = false;
        esperarSair = true;
        seguranca.stop();
        if (escolha) executar(String(escolha), w);
    });
}

// O KWin 5.27 no X11 não avisa os movimentos do ponteiro aos scripts: uma leitura a cada 200 ms
// (consulta barata ao X). Parado sobre o botão pelo tempo de "Atraso", abre o menu.
var INTERVALO = 200, sobre = 0;
function amostra() {
    if (!C.menu || menuAberto || movendo) { sobre = 0; return; }
    var w = sobBotaoVerde(workspace.cursorPos, workspace.clientList(), workspace.currentDesktop, C);
    if (!w) { sobre = 0; esperarSair = false; return; }
    sobre += INTERVALO;
    if (!esperarSair && sobre >= C.atraso) { sobre = 0; abrirMenu(w); }   // depois de fechar, só reabre ao sair e voltar
}
var ponteiro = new QTimer();
ponteiro.interval = INTERVALO;
ponteiro.timeout.connect(amostra);
if (C.menu) ponteiro.start();

// ---------------------------------------------------------------- atalhos (Control+Option no MacBook)
function atalho(nome, texto, tecla, acao) {
    registerShortcut("Pomar " + nome, "Janela: " + texto, tecla, function () {
        var w = workspace.activeClient;
        if (w && w.normalWindow) executar(acao, w);
    });
}
atalho("Preencher", "Preencher", "Meta+Ctrl+Alt+F", "preencher");
atalho("Centralizar", "Centralizar", "Meta+Ctrl+Alt+C", "centralizar");
atalho("Retornar", "Retornar ao Tamanho Anterior", "Meta+Ctrl+Alt+R", "retornar");
atalho("Esquerda", "Metade Esquerda", "Meta+Ctrl+Alt+Left", "esquerda");
atalho("Direita", "Metade Direita", "Meta+Ctrl+Alt+Right", "direita");
atalho("Superior", "Metade Superior", "Meta+Ctrl+Alt+Up", "cima");
atalho("Inferior", "Metade Inferior", "Meta+Ctrl+Alt+Down", "baixo");
atalho("Organizar Esquerda e Direita", "Organizar: Esquerda e Direita", "Meta+Ctrl+Alt+Shift+Left", "org-esq-dir");
atalho("Organizar Direita e Esquerda", "Organizar: Direita e Esquerda", "Meta+Ctrl+Alt+Shift+Right", "org-dir-esq");
atalho("Organizar Superior e Inferior", "Organizar: Superior e Inferior", "Meta+Ctrl+Alt+Shift+Up", "org-cima-baixo");
atalho("Organizar Inferior e Superior", "Organizar: Inferior e Superior", "Meta+Ctrl+Alt+Shift+Down", "org-baixo-cima");

// ---------------------------------------------------------------- início
workspace.clientMaximizeSet.connect(function (w, h, v) { maximizada[id(w)] = !!(h && v); });
workspace.clientAdded.connect(vigiar);
workspace.clientRemoved.connect(function (w) { delete anterior[id(w)]; delete maximizada[id(w)]; });
(function () {
    var l = workspace.clientList();
    for (var i = 0; i < l.length; i++) vigiar(l[i]);
})();

// Acorda o serviço do menu (ativação por D-Bus) para o primeiro menu abrir sem demora
var acordar = new QTimer();
acordar.singleShot = true;
acordar.interval = 20000;
acordar.timeout.connect(function () { if (C.menu) callDBus(SERVICO, "/Janelas", SERVICO, "Ping"); });
acordar.start();
