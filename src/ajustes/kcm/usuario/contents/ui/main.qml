// "Foto do Usuário" como no macOS: a foto e o nome no alto; abaixo, imagens prontas, Câmera e Escolher Arquivo…
// Fotos da câmera e de arquivos passam pelo recorte em círculo (arrastar e zoom), como no Mac.
// A lógica fica em /usr/local/bin/macbook-usuario.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import QtQuick.Dialogs 1.3 as Dialogs
import QtGraphicalEffects 1.15
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz
    readonly property var e: kcm.estado
    property string mensagem: ""
    property int versao: 0          // muda a cada foto nova (a imagem é sempre ~/.face)

    function url(c) { return c ? "file://" + encodeURI(c).replace(/#/g, "%23").replace(/\?/g, "%3F") : "" }

    Connections {
        target: kcm
        function onErro(texto) { raiz.mensagem = texto; aviso.visible = true }
        function onEstadoMudou() { raiz.versao++ }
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

        // ------------------------------------------------ a foto e o nome (no meio, como no alto dos Ajustes do Mac)
        Item {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            implicitHeight: topo.implicitHeight
            Column {
                id: topo
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: Kirigami.Units.smallSpacing
                Foto {
                    anchors.horizontalCenter: parent.horizontalCenter
                    lado: Kirigami.Units.gridUnit * 6
                    fonte: raiz.e.foto ? raiz.url(raiz.e.foto) + "?v=" + raiz.versao : ""
                    letra: (raiz.e.nome || "?").charAt(0).toUpperCase()
                    clicavel: true
                    dica: "Escolher Arquivo…"
                    onEscolhida: arquivo.open()
                }
                Kirigami.Heading {
                    anchors.horizontalCenter: parent.horizontalCenter
                    level: 1
                    text: raiz.e.nome || ""
                }
                QQC2.Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    opacity: 0.6
                    text: raiz.e.login || ""
                }
            }
        }

        // ------------------------------------------------ escolher
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: escolha.implicitHeight + Kirigami.Units.largeSpacing * 2
            radius: 12
            color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.05)

            ColumnLayout {
                id: escolha
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: Kirigami.Units.largeSpacing }
                spacing: Kirigami.Units.largeSpacing

                RowLayout {
                    Layout.fillWidth: true
                    Kirigami.Heading { level: 4; text: "Sugestões"; Layout.fillWidth: true }
                    QQC2.Button {
                        text: "Câmera"
                        icon.name: "camera-photo"
                        enabled: raiz.e.camera === true
                        QQC2.ToolTip.visible: hovered && !enabled
                        QQC2.ToolTip.text: "Nenhuma câmera encontrada"
                        onClicked: camera.open()
                    }
                    QQC2.Button {
                        text: "Escolher Arquivo…"
                        icon.name: "document-open"
                        onClicked: arquivo.open()
                    }
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.largeSpacing
                    Repeater {
                        model: raiz.e.avatares || []
                        delegate: Foto {
                            lado: Kirigami.Units.gridUnit * 4
                            fonte: raiz.url(modelData.caminho)
                            clicavel: true
                            dica: modelData.nome
                            onEscolhida: kcm.executar(["avatar", modelData.id])
                        }
                    }
                }
            }
        }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.6
            font: Kirigami.Theme.smallFont
            text: "A foto aparece na tela de login, na tela de bloqueio e no alto dos Ajustes."
        }
    }

    // ------------------------------------------------ peças
    // Foto redonda (ou a inicial do nome, num círculo cinza, se ainda não houver foto)
    component Foto: Item {
        id: f
        property real lado: 64
        property string fonte: ""
        property string letra: ""
        property bool clicavel: false
        property string dica: ""
        signal escolhida()
        implicitWidth: lado; implicitHeight: lado
        width: lado; height: lado
        Rectangle {
            id: mascara
            anchors.fill: parent
            radius: width / 2
            visible: false
        }
        Image {
            id: img
            anchors.fill: parent
            source: f.fonte
            sourceSize.width: f.lado * 2
            fillMode: Image.PreserveAspectCrop
            cache: false
            asynchronous: true
            visible: false
        }
        OpacityMask { anchors.fill: parent; source: img; maskSource: mascara; visible: img.status === Image.Ready }
        Rectangle {
            anchors.fill: parent
            radius: width / 2
            visible: img.status !== Image.Ready
            gradient: Gradient {
                GradientStop { position: 0; color: "#b8bcc4" }
                GradientStop { position: 1; color: "#8e939c" }
            }
            QQC2.Label { anchors.centerIn: parent; text: f.letra; color: "white"; font.pixelSize: f.lado * 0.42; font.weight: Font.Medium }
        }
        Rectangle {     // anel de seleção ao passar o ponteiro
            anchors.fill: parent
            anchors.margins: -3
            radius: width / 2
            color: "transparent"
            border.width: 3
            border.color: Kirigami.Theme.highlightColor
            visible: f.clicavel && area.containsMouse
        }
        MouseArea {
            id: area
            anchors.fill: parent
            enabled: f.clicavel
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: f.escolhida()
        }
        QQC2.ToolTip.visible: f.dica !== "" && area.containsMouse
        QQC2.ToolTip.text: f.dica
    }

    Dialogs.FileDialog {
        id: arquivo
        title: "Escolher uma foto"
        folder: shortcuts.pictures
        nameFilters: ["Imagens (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.heic)", "Todos os arquivos (*)"]
        onAccepted: recorte.abrir(kcm.urlParaCaminho(fileUrl))
    }

    // Câmera (QtMultimedia num arquivo à parte: se o módulo faltar, só este botão deixa de funcionar)
    QQC2.Dialog {
        id: camera
        title: "Câmera"
        modal: true
        anchors.centerIn: parent
        width: Kirigami.Units.gridUnit * 24
        height: Kirigami.Units.gridUnit * 22
        standardButtons: QQC2.Dialog.Cancel
        onOpened: carregador.active = true
        onClosed: carregador.active = false
        contentItem: Loader {
            id: carregador
            active: false
            source: "Camera.qml"
            onLoaded: item.pasta = kcm.pastaTemporaria()
            Connections {
                target: carregador.item
                function onTirada(caminho) { camera.close(); recorte.abrir(caminho) }
            }
        }
    }

    // Recorte: arrastar a foto dentro do círculo e o zoom embaixo
    QQC2.Dialog {
        id: recorte
        property string caminho: ""
        title: "Ajustar a foto"
        modal: true
        anchors.centerIn: parent
        width: Kirigami.Units.gridUnit * 22
        standardButtons: QQC2.Dialog.Cancel | QQC2.Dialog.Save
        function abrir(c) { caminho = c; zoom.value = 1; open() }

        readonly property real v: Kirigami.Units.gridUnit * 14     // lado do círculo
        readonly property real iw: foto.implicitWidth
        readonly property real ih: foto.implicitHeight
        readonly property real base: iw > 0 && ih > 0 ? v / Math.min(iw, ih) : 1
        readonly property real escala: base * zoom.value
        property real escalaAntes: 1
        onEscalaChanged: {          // amplia a partir do centro do círculo
            if (escalaAntes > 0 && foto.status === Image.Ready) {
                var k = escala / escalaAntes, c = v / 2
                foto.x = c - (c - foto.x) * k
                foto.y = c - (c - foto.y) * k
                foto.prender()
            }
            escalaAntes = escala
        }

        onAccepted: {
            if (!caminho || iw <= 0) return
            var s = escala
            var x = -foto.x / s, y = -foto.y / s, lado = v / s
            kcm.executar(["definir", caminho, "--recorte", [x.toFixed(1), y.toFixed(1), lado.toFixed(1)].join(",")])
        }

        contentItem: ColumnLayout {
            spacing: Kirigami.Units.largeSpacing
            Item {
                id: janela
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: recorte.v
                Layout.preferredHeight: recorte.v
                clip: true
                Image {
                    id: foto
                    source: recorte.caminho ? raiz.url(recorte.caminho) : ""
                    autoTransform: true
                    width: implicitWidth * recorte.escala
                    height: implicitHeight * recorte.escala
                    function prender() {
                        x = Math.min(0, Math.max(recorte.v - width, x))
                        y = Math.min(0, Math.max(recorte.v - height, y))
                    }
                    onStatusChanged: if (status === Image.Ready) { x = (recorte.v - width) / 2; y = (recorte.v - height) / 2 }
                    onWidthChanged: prender()
                }
                // escurece fora do círculo, como no Mac
                Canvas {
                    anchors.fill: parent
                    onPaint: {
                        var c = getContext("2d")
                        c.reset()
                        c.fillStyle = "rgba(0,0,0,0.55)"
                        c.beginPath()
                        c.rect(0, 0, width, height)
                        c.arc(width / 2, height / 2, width / 2 - 1, 0, 2 * Math.PI, true)
                        c.fill()
                        c.strokeStyle = "rgba(255,255,255,0.9)"
                        c.lineWidth = 2
                        c.beginPath()
                        c.arc(width / 2, height / 2, width / 2 - 1, 0, 2 * Math.PI)
                        c.stroke()
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    property point inicio
                    property point pos0
                    onPressed: { inicio = Qt.point(mouse.x, mouse.y); pos0 = Qt.point(foto.x, foto.y) }
                    onPositionChanged: { foto.x = pos0.x + mouse.x - inicio.x; foto.y = pos0.y + mouse.y - inicio.y; foto.prender() }
                    onWheel: zoom.value = Math.max(zoom.from, Math.min(zoom.to, zoom.value + wheel.angleDelta.y / 1200))
                }
            }
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                Kirigami.Icon { source: "zoom-out"; Layout.preferredWidth: 16; Layout.preferredHeight: 16 }
                QQC2.Slider {
                    id: zoom
                    from: 1; to: 4; value: 1
                    Layout.preferredWidth: recorte.v - 40
                }
                Kirigami.Icon { source: "zoom-in"; Layout.preferredWidth: 16; Layout.preferredHeight: 16 }
            }
        }
    }
}
