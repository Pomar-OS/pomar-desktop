// KWin 5.27 falso para os testes do script (teste_janelas.py). Carregado antes do main.js.
// Duas telas: a do MacBook (com barra e Dock) e um monitor à direita.
var registros = {}, dbus = [], temporizadores = [], chamadas = [], enviadas = [];
var CONFIG = typeof CONFIG === "undefined" ? {} : CONFIG;

function readConfig(k, d) { return Object.prototype.hasOwnProperty.call(CONFIG, k) ? CONFIG[k] : d; }
function registerShortcut(nome, texto, tecla, f) { registros[nome] = { texto: texto, tecla: tecla, f: f }; }
function callDBus() { dbus.push(Array.prototype.slice.call(arguments)); }
function print() {}

var KWin = { MaximizeArea: 2, ScreenArea: 7 };

function Sinal() {
    var l = [];
    return {
        connect: function (f) { l.push(f); },
        emit: function () { var a = arguments; l.slice().forEach(function (f) { f.apply(null, a); }); }
    };
}

function QTimer() {
    this.timeout = Sinal(); this.ativo = false; this.singleShot = false; this.interval = 0;
    temporizadores.push(this);
}
QTimer.prototype.start = function () { this.ativo = true; };
QTimer.prototype.stop = function () { this.ativo = false; };
QTimer.prototype.disparar = function () { if (this.singleShot) this.ativo = false; this.timeout.emit(); };

var TELAS = [
    { geo: { x: 0, y: 0, width: 1280, height: 800 }, area: { x: 0, y: 26, width: 1280, height: 708 } },
    { geo: { x: 1280, y: 0, width: 1920, height: 1080 }, area: { x: 1280, y: 0, width: 1920, height: 1080 } }
];

function copia(g) { return { x: g.x, y: g.y, width: g.width, height: g.height }; }

var REL = {
    esquerda: [0, 0, .5, 1], direita: [.5, 0, .5, 1], cima: [0, 0, 1, .5], baixo: [0, .5, 1, .5],
    "sup-esq": [0, 0, .5, .5], "sup-dir": [.5, 0, .5, .5], "inf-esq": [0, .5, .5, .5], "inf-dir": [.5, .5, .5, .5]
};

function TileRapido(modo, tela) {
    var r = REL[modo];
    this.modo = modo; this.tela = tela; this._padding = 0;
    this.relativeGeometry = { x: r[0], y: r[1], width: r[2], height: r[3] };
    this.parent = { toString: function () { return "KWin::QuickRootTile(0x1)"; } };
    this.janelas = [];
}
TileRapido.prototype.geometria = function () {
    var a = TELAS[this.tela].area, r = this.relativeGeometry, p = this._padding;
    return { x: a.x + r.x * a.width + p, y: a.y + r.y * a.height + p,
             width: r.width * a.width - 2 * p, height: r.height * a.height - 2 * p };
};
Object.defineProperty(TileRapido.prototype, "padding", {
    get: function () { return this._padding; },
    set: function (v) {
        this._padding = v;
        var t = this;
        this.janelas.forEach(function (w) { w.frameGeometry = t.geometria(); });
    }
});
var tiles = {};
function tileDe(modo, tela) {
    var k = modo + tela;
    if (!tiles[k]) tiles[k] = new TileRapido(modo, tela);
    return tiles[k];
}

var proximoId = 1;
function Janela(nome, g, extra) {
    this.caption = nome; this.frameGeometry = copia(g); this.internalId = "{" + (proximoId++) + "}";
    this.stackingOrder = proximoId; this.normalWindow = true; this.desktopWindow = false; this.deleted = false;
    this.minimized = false; this.onAllDesktops = false; this.desktop = 1; this.screen = 0; this.tile = null;
    this.fullScreen = false; this.resizeable = true; this.maximizable = true; this.noBorder = false;
    this.livre = null; this.modoKWin = "";
    this.tileChanged = Sinal(); this.clientFinishUserMovedResized = Sinal(); this.clientStartUserMovedResized = Sinal();
    for (var k in (extra || {})) this[k] = extra[k];
}
Janela.prototype.setMaximize = function (v, h) {
    chamadas.push("max:" + this.caption + ":" + v + h);
    if (v && h) { this.livre = copia(this.frameGeometry); this.frameGeometry = copia(TELAS[this.screen].area); }
    else if (this.livre) { this.frameGeometry = this.livre; this.livre = null; }
    workspace.clientMaximizeSet.emit(this, h, v);
};
Janela.prototype.encaixe = function (modo) {     // o que o KWin faz num encaixe rápido (e no arrastar)
    if (this.tile) { var i = this.tile.janelas.indexOf(this); if (i >= 0) this.tile.janelas.splice(i, 1); }
    this.modoKWin = modo;
    if (!modo) { this.tile = null; if (this.livre) { this.frameGeometry = this.livre; this.livre = null; } }
    else {
        if (!this.tile) this.livre = copia(this.frameGeometry);
        this.tile = tileDe(modo, this.screen); this.tile.janelas.push(this);
        this.frameGeometry = this.tile.geometria();
    }
    this.tileChanged.emit();
};

var focoAtrasado = false, focoPendente = [], focoNegado = false;
var workspace = {
    _ativa: null, clientes: [], currentDesktop: 1, numScreens: 2, cursorPos: { x: 0, y: 0 },
    clientAdded: Sinal(), clientRemoved: Sinal(), clientActivated: Sinal(), clientMaximizeSet: Sinal(),
    clientList: function () { return this.clientes.slice(); },
    clientArea: function (op, alvo) {
        var i = typeof alvo === "number" ? alvo : alvo.screen;
        return copia(op === KWin.MaximizeArea ? TELAS[i].area : TELAS[i].geo);
    },
    sendClientToScreen: function (w, n) { enviadas.push([w.caption, n]); w.screen = n; }
};
Object.defineProperty(workspace, "activeClient", {
    get: function () { return this._ativa; },
    set: function (w) {
        if (focoNegado) return;
        var ws = this;
        var confirmar = function () { ws._ativa = w; ws.clientActivated.emit(w); };
        if (focoAtrasado) focoPendente.push(confirmar); else confirmar();
    }
});
function confirmarFoco() { var l = focoPendente; focoPendente = []; l.forEach(function (f) { f(); }); }

function slotEncaixe(modo) {
    return function () {
        var w = workspace._ativa;
        chamadas.push("tile:" + (w ? w.caption : "-") + ":" + modo);
        if (!w) return;
        var atual = w.modoKWin;                   // o modo interno do KWin (o "tile" pode estar velho)
        // como no KWin: repetir solta; metade + metade perpendicular vira quarto
        var junta = { "esquerda+cima": "sup-esq", "cima+esquerda": "sup-esq", "esquerda+baixo": "inf-esq",
                      "baixo+esquerda": "inf-esq", "direita+cima": "sup-dir", "cima+direita": "sup-dir",
                      "direita+baixo": "inf-dir", "baixo+direita": "inf-dir" }[atual + "+" + modo];
        w.encaixe(atual === modo ? "" : (junta || modo));
    };
}
workspace.slotWindowQuickTileLeft = slotEncaixe("esquerda");
workspace.slotWindowQuickTileRight = slotEncaixe("direita");
workspace.slotWindowQuickTileTop = slotEncaixe("cima");
workspace.slotWindowQuickTileBottom = slotEncaixe("baixo");
workspace.slotWindowQuickTileTopLeft = slotEncaixe("sup-esq");
workspace.slotWindowQuickTileTopRight = slotEncaixe("sup-dir");
workspace.slotWindowQuickTileBottomLeft = slotEncaixe("inf-esq");
workspace.slotWindowQuickTileBottomRight = slotEncaixe("inf-dir");

function nova(nome, g, extra) {
    var w = new Janela(nome, g, extra);
    workspace.clientes.push(w);
    return w;
}

// ---------------------------------------------------------------- asserções
function igual(a, b, msg) {
    var ja = JSON.stringify(a), jb = JSON.stringify(b);
    if (ja !== jb) throw new Error((msg || "diferente") + ": " + ja + " != " + jb);
}
function verdade(v, msg) { if (!v) throw new Error(msg || "falso"); }
function geo(w) { return copia(w.frameGeometry); }
function timerDe(ms) { for (var i = 0; i < temporizadores.length; i++) if (temporizadores[i].interval === ms) return temporizadores[i]; }
