// "Night Shift" como no macOS (Telas ▸ Night Shift…): Programar, Ativar Até Amanhã e a Temperatura.
// A lógica fica em /usr/local/bin/macbook-night-shift (sobre o Night Color do KWin).
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz
    readonly property var e: kcm.estado
    property string mensagem: ""

    // cor aproximada de uma temperatura (para a amostra ao lado do controle)
    function corDe(k) {
        var t = (6500 - k) / 4000      // 0 neutro … 1 bem quente
        return Qt.rgba(1, 1 - 0.28 * t, 1 - 0.72 * t, 1)
    }
    function kelvin(v) { return Math.round((5800 - 32 * v) / 100) * 100 }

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
                Layout.alignment: Qt.AlignTop
                radius: width * 0.24
                gradient: Gradient {
                    GradientStop { position: 0; color: "#ffb340" }
                    GradientStop { position: 1; color: "#ff7a00" }
                }
                Canvas {    // sol pela metade (o símbolo do Night Shift)
                    anchors.fill: parent
                    onPaint: {
                        var c = getContext("2d"), w = width, h = height, cx = w / 2, cy = h / 2, r = w * 0.16
                        c.reset()
                        c.strokeStyle = "white"; c.fillStyle = "white"; c.lineWidth = w * 0.06; c.lineCap = "round"
                        c.beginPath(); c.arc(cx, cy, r, 0, 2 * Math.PI); c.stroke()
                        c.beginPath(); c.arc(cx, cy, r, -Math.PI / 2, Math.PI / 2); c.closePath(); c.fill()
                        for (var i = 0; i < 8; i++) {
                            var a = i * Math.PI / 4
                            c.beginPath()
                            c.moveTo(cx + Math.cos(a) * r * 1.6, cy + Math.sin(a) * r * 1.6)
                            c.lineTo(cx + Math.cos(a) * r * 2.2, cy + Math.sin(a) * r * 2.2)
                            c.stroke()
                        }
                    }
                }
            }
            ColumnLayout {
                spacing: 2
                Kirigami.Heading { level: 2; text: "Night Shift" }
                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.7
                    text: "O Night Shift muda automaticamente as cores da tela para a parte mais quente do espectro "
                        + "após o anoitecer. Isso pode ajudar você a dormir melhor."
                }
            }
        }

        // ------------------------------------------------ as opções, num cartão
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: forma.implicitHeight + Kirigami.Units.largeSpacing * 2
            radius: 12
            color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.05)

            Kirigami.FormLayout {
                id: forma
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: Kirigami.Units.largeSpacing }

                RowLayout {
                    Kirigami.FormData.label: "Programar:"
                    QQC2.ComboBox {
                        id: programa
                        enabled: !kcm.ocupado
                        Layout.preferredWidth: Kirigami.Units.gridUnit * 14
                        textRole: "t"
                        model: [{ v: "desligado", t: "Desligado" }, { v: "personalizado", t: "Personalizado" },
                                { v: "sol", t: "Do Pôr do Sol ao Nascer do Sol" }]
                        currentIndex: Math.max(0, ["desligado", "personalizado", "sol"].indexOf(raiz.e.programar))
                        onActivated: kcm.executar(["programar", model[index].v])
                    }
                }

                RowLayout {
                    Kirigami.FormData.label: " "
                    visible: raiz.e.programar === "personalizado"
                    QQC2.Label { text: "de" }
                    CampoHora { id: de; valor: raiz.e.de || "22:00"; onMudou: kcm.executar(["programar", "personalizado", "--de", texto]) }
                    QQC2.Label { text: "a" }
                    CampoHora { valor: raiz.e.ate || "07:00"; onMudou: kcm.executar(["programar", "personalizado", "--ate", texto]) }
                }

                QQC2.Label {
                    Kirigami.FormData.label: " "
                    visible: raiz.e.programar === "sol"
                    opacity: 0.7
                    text: raiz.e.sol ? "Pôr do sol às " + raiz.e.sol.por + " · nascer do sol às " + raiz.e.sol.nascer
                                       + (raiz.e.lugar ? " (" + raiz.e.lugar + ")" : "")
                                     : (raiz.e.descricao || "")
                }

                QQC2.CheckBox {
                    Kirigami.FormData.label: "Manual:"
                    text: raiz.e.rotulo_manual || "Ativar Até Amanhã"
                    checked: raiz.e.ligado === true
                    enabled: !kcm.ocupado
                    onToggled: kcm.executar(["ativar", checked ? "sim" : "nao"])
                }

                QQC2.Label {
                    Kirigami.FormData.label: " "
                    visible: text !== ""
                    opacity: 0.6
                    font: Kirigami.Theme.smallFont
                    text: raiz.e.descricao && raiz.e.programar !== "sol" ? raiz.e.descricao
                        : (raiz.e.ligado && raiz.e.programar === "sol" ? raiz.e.descricao : "")
                }

                Item { Kirigami.FormData.isSection: true }

                RowLayout {
                    Kirigami.FormData.label: "Temperatura da Cor:"
                    spacing: Kirigami.Units.smallSpacing
                    QQC2.Label { text: "Menos Quente"; opacity: 0.7 }
                    QQC2.Slider {
                        id: temp
                        Layout.preferredWidth: Kirigami.Units.gridUnit * 12
                        from: 0; to: 100; stepSize: 1
                        value: Number(raiz.e.temperatura !== undefined ? raiz.e.temperatura : 50)
                        // arrastando: prévia na tela (o KWin mostra por alguns segundos); ao soltar, grava
                        onMoved: atraso.restart()
                        onPressedChanged: if (!pressed) { atraso.stop(); kcm.executar(["temperatura", String(Math.round(value))]) }
                        Timer {
                            id: atraso
                            interval: 90
                            onTriggered: kcm.soltar(["previa", String(Math.round(temp.value))])
                        }
                    }
                    QQC2.Label { text: "Mais Quente"; opacity: 0.7 }
                    Rectangle {
                        Layout.preferredWidth: Kirigami.Units.gridUnit * 1.2
                        Layout.preferredHeight: Layout.preferredWidth
                        Layout.leftMargin: Kirigami.Units.smallSpacing
                        radius: width / 2
                        color: raiz.corDe(raiz.kelvin(temp.value))
                        border.color: Qt.rgba(0, 0, 0, 0.2)
                        QQC2.ToolTip.visible: amostra.containsMouse
                        QQC2.ToolTip.text: raiz.kelvin(temp.value) + " K"
                        MouseArea { id: amostra; anchors.fill: parent; hoverEnabled: true }
                    }
                }
            }
        }
    }

    // Campo de hora HH:MM, que só aplica ao terminar de editar
    component CampoHora: QQC2.TextField {
        id: campo
        property string valor: ""
        signal mudou(string texto)
        text: valor
        inputMask: "99:99"
        horizontalAlignment: Text.AlignHCenter
        Layout.preferredWidth: Kirigami.Units.gridUnit * 4
        enabled: !kcm.ocupado
        validator: RegularExpressionValidator { regularExpression: /([01]\d|2[0-3]):[0-5]\d/ }
        onEditingFinished: if (acceptableInput && text !== valor) mudou(text)
    }
}
