// "Cantos Ativos" como no macOS: a tela em miniatura e um menu em cada canto. Segurar ⌘, ⌥, ⌃ ou ⇧ enquanto
// escolhe a ação faz o canto só funcionar com a tecla (o símbolo aparece antes do nome, como no Mac).
// A lógica fica em /usr/local/bin/macbook-cantos; kcm.executar([...]) chama o programa.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz
    readonly property var e: kcm.estado
    readonly property var cantos: e.cantos || ({})
    readonly property var acoes: e.acoes || []
    property string mensagem: ""

    function url(c) { return c ? "file://" + encodeURI(c).replace(/#/g, "%23").replace(/\?/g, "%3F") : "" }
    Connections {
        target: kcm
        function onErro(texto) { raiz.mensagem = texto; aviso.visible = true }
    }

    ColumnLayout {
        width: parent.width
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            id: aviso
            Layout.fillWidth: true
            type: Kirigami.MessageType.Warning
            showCloseButton: true
            text: raiz.mensagem
            visible: false
        }

        // ------------------------------------------------ cabeçalho
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing
            Rectangle {
                Layout.preferredWidth: Kirigami.Units.gridUnit * 2.6
                Layout.preferredHeight: Layout.preferredWidth
                radius: width * 0.24
                gradient: Gradient {
                    GradientStop { position: 0; color: "#6e8bff" }
                    GradientStop { position: 1; color: "#3a56e0" }
                }
                Rectangle {     // tela com um canto aceso
                    anchors.centerIn: parent
                    width: parent.width * 0.62; height: width * 0.68; radius: 3
                    color: "transparent"; border.color: "white"; border.width: 2
                    Rectangle { width: 7; height: 7; radius: 3.5; color: "white"; x: parent.width - 9; y: parent.height - 9 }
                }
            }
            ColumnLayout {
                spacing: 0
                Kirigami.Heading { level: 2; text: "Cantos Ativos" }
                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.7
                    text: "Leve o ponteiro até um canto da tela para fazer a ação escolhida."
                }
            }
        }

        // ------------------------------------------------ a tela e os quatro menus
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: palco.height + Kirigami.Units.largeSpacing * 4
            radius: 12
            color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.05)

            Item {
                id: palco
                anchors.centerIn: parent
                width: Math.min(parent.width - Kirigami.Units.largeSpacing * 2, Kirigami.Units.gridUnit * 34)
                height: tela.height + menuTL.height * 2 + Kirigami.Units.smallSpacing * 2

                // a tela: o fundo de verdade, a barra de menus e a Dock
                Rectangle {
                    id: tela
                    anchors.centerIn: parent
                    width: Math.min(palco.width * 0.5, Kirigami.Units.gridUnit * 19)
                    height: Math.round(width * 10 / 16)
                    radius: 8
                    color: "#1d2a4a"
                    clip: true
                    border.width: 3
                    border.color: Kirigami.Theme.textColor.hslLightness > 0.5 ? "#3a3a3c" : "#1c1c1e"
                    Image {
                        anchors.fill: parent
                        anchors.margins: 3
                        source: raiz.url(raiz.e.fundo)
                        sourceSize.width: 480
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                    }
                    Rectangle {
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 3 }
                        height: Math.max(6, tela.height * 0.055)
                        color: Qt.rgba(1, 1, 1, 0.4)
                    }
                    Rectangle {
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 6 }
                        width: tela.width * 0.45; height: tela.height * 0.08
                        radius: height / 3
                        color: Qt.rgba(1, 1, 1, 0.35)
                    }
                    // os cantos com ação ficam acesos
                    Repeater {
                        model: [{ k: "TopLeft", x: 0, y: 0 }, { k: "TopRight", x: 1, y: 0 },
                                { k: "BottomLeft", x: 0, y: 1 }, { k: "BottomRight", x: 1, y: 1 }]
                        delegate: Rectangle {
                            readonly property bool ativo: (raiz.cantos[modelData.k] || {}).acao !== undefined
                                                          && raiz.cantos[modelData.k].acao !== "-"
                            visible: ativo
                            width: 26; height: 26; radius: 13
                            x: modelData.x ? tela.width - width / 2 - 3 : 3 - width / 2
                            y: modelData.y ? tela.height - height / 2 - 3 : 3 - height / 2
                            color: Kirigami.Theme.highlightColor
                            opacity: 0.9
                        }
                    }
                }

                MenuCanto { id: menuTL; canto: "TopLeft"; cantos: raiz.cantos; acoes: raiz.acoes; anchors { right: tela.left; bottom: tela.top; rightMargin: -Kirigami.Units.gridUnit * 2 } }
                MenuCanto { canto: "TopRight"; cantos: raiz.cantos; acoes: raiz.acoes; anchors { left: tela.right; bottom: tela.top; leftMargin: -Kirigami.Units.gridUnit * 2 } }
                MenuCanto { canto: "BottomLeft"; cantos: raiz.cantos; acoes: raiz.acoes; anchors { right: tela.left; top: tela.bottom; rightMargin: -Kirigami.Units.gridUnit * 2 } }
                MenuCanto { canto: "BottomRight"; cantos: raiz.cantos; acoes: raiz.acoes; anchors { left: tela.right; top: tela.bottom; leftMargin: -Kirigami.Units.gridUnit * 2 } }
            }
        }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.7
            font: Kirigami.Theme.smallFont
            text: "Para o canto só funcionar com uma tecla, mantenha ⌘, ⌥, ⌃ ou ⇧ pressionada enquanto escolhe a ação. "
                + "Depois, segure a mesma tecla ao levar o ponteiro até o canto."
        }

        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            QQC2.Button {
                text: "Restaurar Padrão"
                enabled: !kcm.ocupado
                onClicked: kcm.executar(["padrao"])
            }
        }
    }
}
