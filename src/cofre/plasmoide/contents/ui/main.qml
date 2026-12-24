// Ícone do cofre de senhas (Bitwarden) na barra superior. Projeto MacBook A1286.
// O Bitwarden manda o ícone da bandeja como imagem colorida pronta, que o Plasma não recolore; este escudo é
// desenhado na cor do texto do tema (preto no claro, branco no escuro), como os outros ícones da barra.
// O ícone original, com o menu completo, fica na setinha da bandeja.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import org.kde.plasma.plasmoid 2.0
import org.kde.plasma.core 2.0 as PlasmaCore

Item {
    id: raiz
    property bool rodando: true
    Plasmoid.preferredRepresentation: Plasmoid.compactRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.toolTipMainText: "Bitwarden"
    Plasmoid.toolTipSubText: rodando ? "Cofre de senhas" : "Cofre de senhas (fechado; clique para abrir)"

    readonly property string app: "/opt/Bitwarden/bitwarden"

    PlasmaCore.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: disconnectSource(sourceName)
    }
    // o Bitwarden aberto? (sem ele, o escudo fica apagado)
    PlasmaCore.DataSource {
        id: vigia
        engine: "executable"
        interval: 5000
        connectedSources: ["pgrep -x bitwarden-app >/dev/null; echo $?"]
        onNewData: raiz.rodando = (data.stdout.trim() === "0")
    }

    function abrir() { exec.connectSource(app) }   // já aberto: o Bitwarden só mostra a janela
    function acaoAbrir() { abrir() }
    function acaoSair() { exec.connectSource("pkill -x bitwarden-app") }

    Component.onCompleted: {
        Plasmoid.setAction("abrir", "Abrir o Bitwarden", "bitwarden")
        Plasmoid.setAction("sair", "Sair do Bitwarden", "application-exit")
    }

    Plasmoid.compactRepresentation: MouseArea {
        id: botao
        acceptedButtons: Qt.LeftButton | Qt.RightButton   // como no Mac: o direito faz o mesmo que o esquerdo
        Layout.minimumWidth: PlasmaCore.Units.gridUnit * 1.3
        Layout.preferredWidth: PlasmaCore.Units.gridUnit * 1.3
        hoverEnabled: true
        onClicked: raiz.abrir()

        Rectangle {
            anchors.fill: parent
            anchors.topMargin: 2; anchors.bottomMargin: 2
            radius: 5
            color: PlasmaCore.Theme.textColor
            opacity: botao.pressed ? 0.18 : (botao.containsMouse ? 0.08 : 0)
        }
        Canvas {
            id: escudo
            width: 14; height: 16
            anchors.centerIn: parent
            opacity: raiz.rodando ? 1 : 0.45
            property color cor: PlasmaCore.Theme.textColor
            onCorChanged: requestPaint()
            onPaint: {
                var c = getContext("2d")
                c.reset()
                // contorno do escudo (como o do Bitwarden), com a metade direita preenchida
                c.beginPath()
                c.moveTo(1.2, 1.4); c.lineTo(12.8, 1.4); c.lineTo(12.8, 8.2)
                c.bezierCurveTo(12.8, 11.6, 9.8, 13.8, 7, 15)
                c.bezierCurveTo(4.2, 13.8, 1.2, 11.6, 1.2, 8.2)
                c.closePath()
                c.lineWidth = 1.4; c.lineJoin = "round"
                c.strokeStyle = cor; c.stroke()
                c.beginPath()
                c.moveTo(7, 3.4); c.lineTo(10.8, 3.4); c.lineTo(10.8, 8.1)
                c.bezierCurveTo(10.8, 10.4, 8.9, 12, 7, 12.9)
                c.closePath()
                c.fillStyle = cor; c.fill()
            }
        }
    }
}
