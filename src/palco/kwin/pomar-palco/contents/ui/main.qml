// Palco (Stage Manager do macOS) dentro do KWin 5.27 (X11): script declarativo.
// - O app ativo fica no centro; os outros viram miniaturas vivas numa faixa à esquerda (até 6, do mais recente).
// - Clicar numa miniatura troca; arrastar a miniatura para o palco junta os apps; arrastar uma janela do palco
//   para a faixa a separa; clicar no papel de parede mostra a mesa.
// - As miniaturas são as do próprio KWin (WindowThumbnailItem): a textura que o compositor já tem, sem captura
//   de tela nem processo à parte. Com o Palco ligado, macbook-palco põe HiddenPreviews=6 (Sempre) para o KWin
//   manter o conteúdo das janelas minimizadas.
// Lógica pura (grupos, ordem, geometria) em ../code/palco.js, testada fora do KWin (teste_palco.py).
// Opções: kwinrc [Script-pomar-palco] (gravadas por macbook-palco; relidas no "reconfigure" do KWin).
import QtQuick 2.15
import QtQuick.Window 2.15
import org.kde.kwin 3.0 as KWinComponents
import org.kde.plasma.core 2.0 as PlasmaCore
import "../code/palco.js" as P

Item {
    id: raiz

    property bool ligado: false
    property bool umaDeCada: false
    property bool mostrarRecentes: true
    property string cliqueMesa: "palco"
    property bool escuro: false
    property bool reduzir: false

    property var estado: P.novoEstado()
    property var clientes: ({})          // chave → janela do KWin
    property var nossos: ({})            // chave → true: minimizada pelo Palco (vai para a faixa, não para a Dock)
    property var geometrias: ({})        // chave → geometria antes do Palco (volta ao desligar)
    property bool aplicando: false
    property double ultimoFechamento: 0
    property var faixaModelo: []
    property bool faixaCoberta: false    // a janela do palco invade a faixa: a faixa sai até a borda ser tocada
    property bool faixaChamada: false    // ponteiro na borda esquerda
    property rect area: Qt.rect(0, 0, 1280, 800)

    readonly property var ignorar: ["plasmashell", "plank", "krunner", "ksmserver", "kwin_x11", "macbook-central",
        "macbook-widgets-mesa", "macbook-launchpad", "macbook-notificacoes", "macbook-protetor", "xdg-desktop-portal-kde"]

    function log(t) { console.log("pomar-palco: " + t); }

    function lerOpcoes() {
        ligado = KWin.readConfig("Ativo", false) === true || KWin.readConfig("Ativo", false) === "true";
        umaDeCada = KWin.readConfig("Janelas", "todas") === "uma";
        var r = KWin.readConfig("AppsRecentes", true);
        mostrarRecentes = !(r === false || r === "false");
        cliqueMesa = KWin.readConfig("CliqueMesa", "palco");
        escuro = KWin.readConfig("Escuro", false) === true || KWin.readConfig("Escuro", false) === "true";
        reduzir = KWin.readConfig("ReduzirTransparencia", false) === true || KWin.readConfig("ReduzirTransparencia", false) === "true";
    }

    function chaveDe(c) { return String(c.internalId); }

    function gerenciavel(c) {
        if (!c || !c.normalWindow || c.skipTaskbar || c.specialWindow || c.transient) return false;
        if (ignorar.indexOf(String(c.resourceClass)) >= 0) return false;
        return c.onAllDesktops || c.desktop === workspace.currentDesktop;
    }

    function atualizarArea() {
        var a = workspace.clientArea(2, workspace.activeScreen, workspace.currentDesktop);   // MaximizeArea
        area = Qt.rect(a.x, a.y, a.width, a.height);
    }

    function geo(c) { var g = c.frameGeometry; return { x: g.x, y: g.y, width: g.width, height: g.height }; }

    // Aplica o plano da lógica: primeiro mostra e ativa o palco, depois esconde o resto (assim o KWin não
    // entrega o foco a uma janela qualquer no meio da troca).
    function aplicar(p) {
        aplicando = true;
        var palco = P.areaPalco(area, true, 12), i, c, k;
        for (i = 0; i < p.mostrar.length; i++) {
            k = p.mostrar[i]; c = clientes[k];
            if (!c) continue;
            if (c.minimized) c.minimized = false;
            delete nossos[k];
            if (!c.fullScreen && c.moveable) {
                var g0 = geo(c), g1 = P.posicionar(g0, palco, c.minSize);
                if (g1.x !== g0.x || g1.y !== g0.y || g1.width !== g0.width || g1.height !== g0.height) {
                    if (geometrias[k] === undefined) geometrias[k] = g0;
                    c.frameGeometry = Qt.rect(g1.x, g1.y, g1.width, g1.height);
                }
            }
        }
        if (p.ativar && clientes[p.ativar] && workspace.activeClient !== clientes[p.ativar])
            workspace.activeClient = clientes[p.ativar];
        for (i = 0; i < p.esconder.length; i++) {
            k = p.esconder[i]; c = clientes[k];
            if (!c) continue;
            nossos[k] = true;
            if (!c.minimized) c.minimized = true;
        }
        atualizarFaixa();
        Qt.callLater(function () { aplicando = false; });
    }

    function atualizarFaixa() {
        var gs = P.faixa(estado), m = [];
        for (var i = 0; i < gs.length; i++) {
            var cs = [];
            // a janela usada por último fica na frente da pilha
            var js = gs[i].janelas.slice();
            js.sort(function (a, b) { return (a === gs[i].ultima) - (b === gs[i].ultima); });
            for (var j = Math.max(0, js.length - 3); j < js.length; j++)
                if (clientes[js[j]]) cs.push(clientes[js[j]]);
            if (cs.length) m.push({ id: gs[i].id, clientes: cs, principal: cs[cs.length - 1] });
        }
        faixaModelo = m;
        var a = workspace.activeClient;
        faixaCoberta = !!(a && gerenciavel(a) && P.cobreFaixa(geo(a), area));
    }

    // Janelas abertas, de baixo para cima na pilha quando o KWin informa (5.27: clientList(), em ordem de criação)
    function listaJanelas() {
        var l = workspace.stackingOrder;
        if (!l || l.length === undefined) l = workspace.clientList();
        var r = [];
        for (var i = 0; l && i < l.length; i++) r.push(l[i]);
        log("janelas: " + r.length + " (" + typeof workspace.stackingOrder + ")");
        return r;
    }

    function ligar() {
        atualizarArea();
        estado = P.novoEstado();
        clientes = {}; geometrias = {};
        var pilha = listaJanelas(), js = [];
        for (var i = 0; i < pilha.length; i++) {
            var c = pilha[i];
            if (!gerenciavel(c)) continue;
            if (c.minimized && !nossos[chaveDe(c)]) continue;      // minimizada pela pessoa: fica na Dock
            clientes[chaveDe(c)] = c;
            js.push({ chave: chaveDe(c), app: String(c.resourceClass) });
            vigiar(c);
        }
        var at = workspace.activeClient && gerenciavel(workspace.activeClient) ? chaveDe(workspace.activeClient) : null;
        estado = P.construir(js, at, umaDeCada);
        log("ligado: " + estado.grupos.length + " grupo(s)");
        aplicar(P.plano(estado));
    }

    function desligar() {
        aplicando = true;
        for (var k in clientes) {
            var c = clientes[k];
            if (nossos[k] && c.minimized) c.minimized = false;
            var g = geometrias[k];
            if (g && !c.fullScreen) c.frameGeometry = Qt.rect(g.x, g.y, g.width, g.height);
        }
        var a = workspace.activeClient;
        if (a) workspace.activeClient = a;
        nossos = {}; geometrias = {}; clientes = {};
        estado = P.novoEstado();
        faixaModelo = [];
        Qt.callLater(function () { aplicando = false; });
        log("desligado");
    }

    property var vigiados: ({})
    function vigiar(c) {
        var k = chaveDe(c);
        if (vigiados[k]) return;
        vigiados[k] = true;
        c.minimizedChanged.connect(function () {
            if (!ligado || aplicando) return;
            if (c.minimized && !nossos[k] && clientes[k]) {          // a pessoa minimizou: vai para a Dock
                ultimoFechamento = Date.now();
                delete clientes[k];
                P.remover(estado, k);
                atualizarFaixa();
            }
        });
        if (c.clientFinishUserMovedResized) c.clientFinishUserMovedResized.connect(function () {
            if (!ligado || aplicando || !clientes[k]) return;
            var g = geo(c);
            if (g.x + g.width / 2 < area.x + P.larguraFaixa(area)) {   // soltou a janela na faixa: separa
                geometrias[k] = undefined;
                aplicar(P.separar(estado, k));
            } else atualizarFaixa();
        });
    }

    function janelaNova(c) {
        if (!ligado || !gerenciavel(c)) return;
        var k = chaveDe(c);
        clientes[k] = c;
        vigiar(c);
        aplicar(P.adicionar(estado, { chave: k, app: String(c.resourceClass) }, umaDeCada));
    }

    function trocar(id) { aplicar(P.trocarPara(estado, id)); }
    function agrupar(id) { aplicar(P.agrupar(estado, id)); }

    // O KWin relê o kwinrc no "reconfigure" (macbook-palco grava as opções e chama). connect() explícito e
    // disconnect() ao sair: um Connections com target: options não recebe o sinal no 5.27.
    function opcoesMudaram() {
        var antes = ligado, antesUma = umaDeCada;
        lerOpcoes();
        if (ligado && !antes) ligar();
        else if (!ligado && antes) desligar();
        else if (ligado && antesUma !== umaDeCada) ligar();
        else if (ligado) atualizarFaixa();
    }

    Connections {
        target: workspace
        function onClientAdded(c) { raiz.janelaNova(c); }
        function onClientRemoved(c) {
            var k = raiz.chaveDe(c);
            delete raiz.vigiados[k];
            delete raiz.nossos[k];
            delete raiz.geometrias[k];
            if (!raiz.ligado || !raiz.clientes[k]) return;
            raiz.ultimoFechamento = Date.now();
            delete raiz.clientes[k];
            P.remover(raiz.estado, k);
            raiz.atualizarFaixa();
        }
        function onClientActivated(c) {
            if (!c || raiz.aplicando) return;
            if (c.desktopWindow) {
                if (P.cliqueNaMesa(raiz.cliqueMesa, raiz.ligado, Date.now() - raiz.ultimoFechamento)) {
                    if (raiz.ligado) raiz.aplicar(P.mostrarMesa(raiz.estado));
                    else workspace.slotToggleShowDesktop();
                }
                return;
            }
            if (!raiz.ligado) return;
            var k = raiz.chaveDe(c);
            if (!raiz.clientes[k]) {
                if (raiz.gerenciavel(c)) raiz.janelaNova(c);        // voltou da Dock (estava minimizada pela pessoa)
                return;
            }
            var g = P.grupoDe(raiz.estado, k);
            if (g && g.id !== raiz.estado.ativo) raiz.aplicar(P.ativar(raiz.estado, k));
            else { P.ativar(raiz.estado, k); raiz.atualizarFaixa(); }
        }
        function onCurrentDesktopChanged() { if (raiz.ligado) raiz.ligar(); }
        function onVirtualScreenGeometryChanged() { raiz.atualizarArea(); }
    }

    Component.onCompleted: {
        options.configChanged.connect(opcoesMudaram);
        lerOpcoes();
        atualizarArea();
        if (ligado) ligar();
    }
    Component.onDestruction: {
        options.configChanged.disconnect(opcoesMudaram);
        if (ligado) desligar();
    }

    // ------------------------------------------------------------ a faixa
    // PlasmaCore.Dialog (e não Window): no X11 é o tipo de janela que o KWin compõe dentro do próprio processo.
    // Criada uma vez, quando o script carrega, e nunca escondida: no KWin 5.27/X11 um Dialog escondido e mostrado
    // de novo (ou criado depois) fica preto ou invisível. Fechada, encolhe para 1 px na borda esquerda, que serve de
    // gatilho (o ponteiro entrando a abre, sem consulta periódica ao cursor); com o Palco desligado sai da tela.
    Timer { interval: 4000; running: true; repeat: false; onTriggered: raiz.atualizarArea() }

    PlasmaCore.Dialog {
        id: faixa
        readonly property int largura: P.larguraFaixa(raiz.area)
        readonly property bool aberta: raiz.faixaModelo.length > 0 &&
            ((raiz.mostrarRecentes && !raiz.faixaCoberta) || raiz.faixaChamada || arrasto.ativo)
        visible: true
        // desligado: bem longe da tela. O Dialog tem margem própria (~144 px de largura mesmo "fechado"), então
        // "area.x - 64" deixava 80 px na tela, por cima da maçã da barra, e o clique na maçã não chegava nela
        x: raiz.ligado ? raiz.area.x : -100000
        y: raiz.area.y
        type: PlasmaCore.Dialog.Dock
        flags: Qt.X11BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
        backgroundHints: PlasmaCore.Dialog.NoBackground
        outputOnly: false
        title: "pomar-palco"

        mainItem: MouseArea {
        width: arrasto.ativo ? raiz.area.width : (faixa.aberta ? faixa.largura : 1)
        height: raiz.area.height
        hoverEnabled: true
        acceptedButtons: Qt.NoButton
        onEntered: if (!faixa.aberta && raiz.faixaModelo.length > 0) raiz.faixaChamada = true

        Item {
            id: conteudo
            width: faixa.largura
            height: raiz.area.height
            visible: faixa.aberta

            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                acceptedButtons: Qt.NoButton
                onExited: if (!arrasto.ativo) raiz.faixaChamada = false
            }

            Repeater {
                model: raiz.faixaModelo
                delegate: Item {
                    id: cartao
                    readonly property var dados: modelData
                    readonly property int alto: Math.min(118, Math.round((raiz.area.height - 60) / Math.max(4, raiz.faixaModelo.length)) - 18)
                    readonly property var ys: P.posicoesFaixa(raiz.faixaModelo.length, { y: 0, height: raiz.area.height }, alto, 18)
                    width: faixa.largura - 28
                    height: alto
                    x: 16
                    y: ys[index]
                    opacity: arrasto.ativo && arrasto.grupo === dados.id ? 0.25 : 1
                    scale: toque.containsMouse ? 1.06 : 1
                    Behavior on scale { NumberAnimation { duration: 120 } }

                    // pilha de até 3 janelas, inclinada como no Mac
                    Item {
                        id: pilha
                        anchors.fill: parent
                        transform: Rotation { origin.x: 0; origin.y: pilha.height / 2; axis { x: 0; y: 1; z: 0 } angle: 22 }
                        Repeater {
                            model: cartao.dados.clientes
                            delegate: Item {
                                readonly property var cli: modelData
                                readonly property real prop: cli.width > 0 ? cli.height / cli.width : 0.66
                                readonly property int deslocamento: (cartao.dados.clientes.length - 1 - index) * 9
                                width: Math.min(pilha.width - 12, (pilha.height - 12) / Math.max(prop, 0.1))
                                height: width * prop
                                x: 6 + deslocamento
                                y: (pilha.height - height) / 2 - deslocamento
                                z: index
                                Rectangle {        // sombra simples (sem efeito de GPU)
                                    anchors.fill: parent; anchors.margins: -1
                                    radius: 7; color: "transparent"
                                    border.color: Qt.rgba(0, 0, 0, 0.35); border.width: 1
                                }
                                KWinComponents.WindowThumbnailItem {
                                    anchors.fill: parent
                                    wId: cli.internalId
                                }
                            }
                        }
                    }
                    PlasmaCore.IconItem {
                        source: cartao.dados.principal.icon
                        width: 30; height: 30
                        x: -4
                        y: parent.height - 22
                        z: 10
                    }
                    MouseArea {
                        id: toque
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        property point inicio
                        onPressed: inicio = Qt.point(mouse.x, mouse.y)
                        onPositionChanged: {
                            if (!pressed) return;
                            var p = mapToItem(conteudo, mouse.x, mouse.y);
                            if (!arrasto.ativo && Math.abs(mouse.x - inicio.x) + Math.abs(mouse.y - inicio.y) > 12) {
                                arrasto.grupo = cartao.dados.id;
                                arrasto.cliente = cartao.dados.principal;
                                arrasto.ativo = true;
                            }
                            if (arrasto.ativo) { arrasto.x = p.x - arrasto.width / 2; arrasto.y = p.y - arrasto.height / 2; }
                        }
                        onReleased: {
                            if (arrasto.ativo) {
                                var p = mapToItem(conteudo, mouse.x, mouse.y);
                                var id = arrasto.grupo;
                                arrasto.ativo = false;
                                if (P.soltouNoPalco(raiz.area.x + p.x, raiz.area)) raiz.agrupar(id);
                            } else raiz.trocar(cartao.dados.id);
                        }
                    }
                }
            }
        }

        // a miniatura que segue o ponteiro enquanto arrasta para o palco
        Item {
            id: arrasto
            property bool ativo: false
            property string grupo: ""
            property var cliente: null
            visible: ativo
            width: 160; height: 110
            Rectangle {
                anchors.fill: parent; anchors.margins: -3; radius: 9
                color: raiz.escuro ? Qt.rgba(0.2, 0.2, 0.22, raiz.reduzir ? 1 : 0.6) : Qt.rgba(1, 1, 1, raiz.reduzir ? 1 : 0.6)
            }
            KWinComponents.WindowThumbnailItem {
                anchors.fill: parent
                wId: arrasto.cliente ? arrasto.cliente.internalId : "{00000000-0000-0000-0000-000000000000}"
            }
        }
        }
    }
}
