// Menu de um canto dos Cantos Ativos. Lê as teclas seguradas no clique (e ao passar o ponteiro ou apertar a
// tecla, para mostrar o símbolo antes do nome, como no Mac). Usa o "kcm" do módulo (macbook-cantos).
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import org.kde.kirigami 2.20 as Kirigami

QQC2.ComboBox {
    id: menu
    property string canto: ""
    property var cantos: ({})
    property var acoes: []
    // Qt → teclas do Mac: com o keyd, ⌘ chega como Control; ⌃ como Meta
    function teclas(m) {
        var r = []
        if (m & Qt.MetaModifier) r.push("ctrl")
        if (m & Qt.AltModifier) r.push("opt")
        if (m & Qt.ShiftModifier) r.push("shift")
        if (m & Qt.ControlModifier) r.push("cmd")
        return r
    }
    function simbolos(lista) {
        var s = { ctrl: "⌃", opt: "⌥", shift: "⇧", cmd: "⌘" }, r = ""
        for (var i = 0; i < lista.length; i++) r += s[lista[i]]
        return r
    }
    readonly property var atual: cantos[canto] || ({ acao: "-", mod: [], rotulo: "–" })
    property var segurando: []
    width: Kirigami.Units.gridUnit * 12
    enabled: !kcm.ocupado
    model: acoes
    textRole: "nome"
    displayText: atual.rotulo || "–"
    currentIndex: {
        for (var i = 0; i < acoes.length; i++) if (acoes[i].id === atual.acao) return i
        return acoes.length - 1
    }
    function escolher(i, mods) {
        var a = acoes[i]
        var args = ["definir", canto, a.id]
        var t = teclas(mods)
        if (t.length && a.id !== "-") args.push("--mod", t.join(","))
        kcm.executar(args)
        popup.close()
    }
    delegate: QQC2.ItemDelegate {
        id: item
        width: menu.popup.width - (menu.popup.leftPadding + menu.popup.rightPadding)
        readonly property bool separado: modelData.id === "-"
        highlighted: area.containsMouse
        contentItem: RowLayout {
            QQC2.Label {
                text: (modelData.id !== "-" && menu.segurando.length ? simbolos(menu.segurando) + " " : "") + modelData.nome
                color: item.highlighted ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
                Layout.fillWidth: true
            }
            Kirigami.Icon {
                source: "checkmark"
                visible: index === menu.currentIndex
                color: item.highlighted ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Kirigami.Units.iconSizes.small
            }
        }
        Rectangle {       // a linha antes do "–", como no Mac
            visible: item.separado
            anchors { left: parent.left; right: parent.right; top: parent.top }
            height: 1
            color: Kirigami.Theme.textColor
            opacity: 0.15
        }
        // O próprio clique diz quais teclas estão seguradas; ao mover o ponteiro, o símbolo já aparece
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            onClicked: function(m) { menu.escolher(index, m.modifiers | kcm.modificadores()) }
        }
    }
    popup.onOpened: segurando = teclas(kcm.modificadores())
    // enquanto o menu está aberto, o símbolo acompanha as teclas seguradas (como no Mac)
    Timer {
        interval: 120; repeat: true
        running: menu.popup.visible
        onTriggered: menu.segurando = menu.teclas(kcm.modificadores())
    }
}
