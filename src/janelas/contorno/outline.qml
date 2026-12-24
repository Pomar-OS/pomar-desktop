// Prévia do encaixe ao arrastar uma janela até a borda, no desenho do macOS Sequoia/Tahoe:
// um retângulo translúcido de cantos arredondados, com borda clara, que cresce a partir da janela.
// O KWin 5.27 procura kwin/outline/plasma/outline.qml nas pastas de dados (/usr/local/share vem antes de
// /usr/share), então este arquivo substitui o contorno quadrado do Plasma sem tocar no pacote do sistema.
import QtQuick 2.1
import QtQuick.Window 2.1

Window {
    id: janela

    // mesma folga das janelas encaixadas com margens (Mesa e Dock ▸ Janelas)
    readonly property int folga: 6
    readonly property int duracao: 170
    property bool animar: false

    flags: Qt.BypassWindowManagerHint | Qt.FramelessWindowHint
    color: "transparent"

    // "outline" é uma propriedade de contexto dada pelo KWin
    x: outline.unifiedGeometry.x
    y: outline.unifiedGeometry.y
    width: outline.unifiedGeometry.width
    height: outline.unifiedGeometry.height

    visible: outline.active

    onVisibleChanged: {
        if (!visible)
            return
        janela.animar = false
        var pai = outline.visualParentGeometry
        if (pai.width > 0 && pai.height > 0) {
            caixa.colocar(pai, 0)           // nasce do tamanho da janela arrastada...
            janela.animar = true
            caixa.colocar(outline.geometry, janela.folga)   // ...e cresce até o encaixe
        } else {
            caixa.colocar(outline.geometry, janela.folga)
            janela.animar = true
        }
    }

    Connections {
        target: outline
        function onGeometryChanged() {
            if (janela.visible)
                caixa.colocar(outline.geometry, janela.folga)
        }
        function onUnifiedGeometryChanged() {
            if (janela.visible) {
                janela.animar = false
                caixa.colocar(outline.geometry, janela.folga)
                janela.animar = true
            }
        }
    }

    Rectangle {
        id: caixa

        function colocar(g, f) {
            x = g.x - outline.unifiedGeometry.x + f
            y = g.y - outline.unifiedGeometry.y + f
            width = Math.max(0, g.width - 2 * f)
            height = Math.max(0, g.height - 2 * f)
        }

        radius: 12
        color: Qt.rgba(1, 1, 1, 0.20)
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.55)

        // segunda borda, escura e fina, para aparecer também sobre fundos claros
        Rectangle {
            anchors.fill: parent
            anchors.margins: -1
            radius: parent.radius + 1
            color: "transparent"
            border.width: 1
            border.color: Qt.rgba(0, 0, 0, 0.18)
        }

        Behavior on x { NumberAnimation { duration: janela.duracao; easing.type: Easing.OutCubic } enabled: janela.animar }
        Behavior on y { NumberAnimation { duration: janela.duracao; easing.type: Easing.OutCubic } enabled: janela.animar }
        Behavior on width { NumberAnimation { duration: janela.duracao; easing.type: Easing.OutCubic } enabled: janela.animar }
        Behavior on height { NumberAnimation { duration: janela.duracao; easing.type: Easing.OutCubic } enabled: janela.animar }
    }
}
