// "Barra de Menus" como no macOS Tahoe: os itens da barra, ocultar a barra automaticamente e o relógio.
// A lógica fica em /usr/local/bin/macbook-barra (scripts do Plasma); kcm.executar([...]) chama o programa.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz
    readonly property var e: kcm.estado
    readonly property var itens: e.itens || ({})
    readonly property var rel: e.relogio || ({})
    property string mensagem: ""
    property date agora: new Date()

    readonly property var dias: ["dom.", "seg.", "ter.", "qua.", "qui.", "sex.", "sáb."]
    readonly property var meses: ["jan.", "fev.", "mar.", "abr.", "mai.", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
    function dois(n) { return ("0" + n).slice(-2) }
    // a mesma conta do relógio da barra (notificacoes/plasmoide), para a prévia
    function textoRelogio() {
        var d = agora, p = []
        if (rel["dia-semana"] !== false) p.push(dias[d.getDay()])
        if (rel.data !== "nunca") p.push(d.getDate() + " " + meses[d.getMonth()])
        var t = p.join(" ")
        if (rel.estilo === "analogico") return t
        var h = d.getHours(), ampm = ""
        if (rel["24h"] === false) { ampm = h < 12 ? " AM" : " PM"; h = h % 12 || 12 }
        var hora = (rel["24h"] === false ? String(h) : dois(h)) + ":" + dois(d.getMinutes())
                 + (rel.segundos ? ":" + dois(d.getSeconds()) : "") + (rel["24h"] === false && rel.ampm !== false ? ampm : "")
        return t + (t ? "  " : "") + hora
    }
    function url(c) { return c ? "file://" + encodeURI(c).replace(/#/g, "%23").replace(/\?/g, "%3F") : "" }

    Timer { interval: 1000; running: true; repeat: true; onTriggered: raiz.agora = new Date() }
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

        // ------------------------------------------------ cabeçalho com a barra em miniatura
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing
            Rectangle {
                Layout.preferredWidth: Kirigami.Units.gridUnit * 2.6
                Layout.preferredHeight: Layout.preferredWidth
                Layout.alignment: Qt.AlignTop
                radius: width * 0.24
                gradient: Gradient {
                    GradientStop { position: 0; color: "#5ac8fa" }
                    GradientStop { position: 1; color: "#0a84ff" }
                }
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * 0.62; height: width * 0.7; radius: 3
                    color: "transparent"; border.color: "white"; border.width: 2
                    Rectangle { width: parent.width; height: 5; color: "white"; radius: 2 }
                }
            }
            ColumnLayout {
                spacing: 2
                Kirigami.Heading { level: 2; text: "Barra de Menus" }
                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.7
                    text: "Escolha o que aparece na barra de menus e como o relógio é mostrado."
                }
            }
        }

        // prévia: o fundo, a barra e os itens ligados (da direita para a esquerda, como no Mac)
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 3.2
            radius: 12
            clip: true
            color: "#2b3a67"
            Image {
                anchors.fill: parent
                source: raiz.url(raiz.e.fundo)
                sourceSize.width: 800
                fillMode: Image.PreserveAspectCrop
                verticalAlignment: Image.AlignTop
                asynchronous: true
            }
            Rectangle {
                id: miniBarra
                anchors { left: parent.left; right: parent.right; top: parent.top }
                height: 26
                color: Qt.rgba(1, 1, 1, 0.55)
                RowLayout {
                    anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                    spacing: 12
                    Repeater {
                        model: [{ k: "bateria", i: "battery-080" }, { k: "teclado", i: "input-keyboard" },
                                { k: "bluetooth", i: "network-bluetooth" }, { k: "som", i: "audio-volume-high" },
                                { k: "wifi", i: "network-wireless" }, { k: "farol", i: "search" }]
                        delegate: RowLayout {
                            visible: raiz.itens[modelData.k] === true && (modelData.k !== "bateria" || raiz.e.tem_bateria)
                            spacing: 3
                            QQC2.Label {
                                visible: modelData.k === "bateria" && raiz.e.porcentagem === true
                                text: "80%"; color: "#1c1c1e"; font.pixelSize: 12
                            }
                            Kirigami.Icon { source: modelData.i; Layout.preferredWidth: 16; Layout.preferredHeight: 16; color: "#1c1c1e"; isMask: true }
                        }
                    }
                    Column {    // Central de Controle: os dois interruptores, como o ícone da barra
                        visible: raiz.itens.central === true
                        spacing: 2
                        Repeater {
                            model: [true, false]
                            delegate: Rectangle {
                                width: 15; height: 6.5; radius: height / 2
                                color: "transparent"; border.width: 1.3; border.color: "#1c1c1e"
                                Rectangle {
                                    width: 4.2; height: 4.2; radius: 2.1; color: "#1c1c1e"
                                    anchors.verticalCenter: parent.verticalCenter
                                    x: modelData ? parent.width - width - 1.2 : 1.2
                                }
                            }
                        }
                    }
                    Row {
                        visible: raiz.itens.relogio === true
                        spacing: 5
                        QQC2.Label { text: raiz.textoRelogio(); color: "#1c1c1e"; font.pixelSize: 13; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                        Rectangle {     // mostrador do analógico
                            visible: raiz.rel.estilo === "analogico"
                            width: 14; height: 14; radius: 7; color: "transparent"; border.color: "#1c1c1e"; border.width: 1.3
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }
                }
            }
        }

        // ------------------------------------------------ itens
        Kirigami.FormLayout {
            Layout.fillWidth: true

            Item { Kirigami.FormData.isSection: true; Kirigami.FormData.label: "Itens da Barra de Menus" }

            Item1 { Kirigami.FormData.label: "Wi-Fi:"; chave: "wifi" }
            Item1 { Kirigami.FormData.label: "Bluetooth:"; chave: "bluetooth" }
            Item1 { Kirigami.FormData.label: "Som:"; chave: "som" }
            RowLayout {
                Kirigami.FormData.label: "Bateria:"
                QQC2.Switch {
                    checked: raiz.itens.bateria === true
                    enabled: !kcm.ocupado
                    onToggled: kcm.executar(["item", "bateria", checked ? "sim" : "nao"])
                }
                QQC2.CheckBox {
                    text: "Mostrar Porcentagem"
                    enabled: raiz.itens.bateria === true && !kcm.ocupado
                    checked: raiz.e.porcentagem === true
                    onToggled: kcm.executar(["porcentagem", checked ? "sim" : "nao"])
                }
                QQC2.Label { visible: !raiz.e.tem_bateria; text: "(sem bateria neste computador)"; opacity: 0.6 }
            }
            Item1 { Kirigami.FormData.label: "Menu de Entrada (teclado):"; chave: "teclado" }
            Item1 { Kirigami.FormData.label: ((raiz.e.nomes || {}).farol || "Farol") + ":"; chave: "farol" }
            Item1 { Kirigami.FormData.label: "Central de Controle:"; chave: "central" }
            Item1 { Kirigami.FormData.label: "Relógio:"; chave: "relogio" }

            QQC2.ComboBox {
                Kirigami.FormData.label: "Ocultar e mostrar a barra de menus automaticamente:"
                enabled: !kcm.ocupado
                Layout.preferredWidth: Kirigami.Units.gridUnit * 10
                textRole: "t"
                model: [{ v: "sempre", t: "Sempre" }, { v: "tela-cheia", t: "Em Tela Cheia" }, { v: "nunca", t: "Nunca" }]
                currentIndex: Math.max(0, ["sempre", "tela-cheia", "nunca"].indexOf(raiz.e.ocultar))
                onActivated: kcm.executar(["ocultar", model[index].v])
            }

            // ------------------------------------------------ relógio
            Item { Kirigami.FormData.isSection: true; Kirigami.FormData.label: "Opções do Relógio" }

            RowLayout {
                Kirigami.FormData.label: "Estilo:"
                enabled: !kcm.ocupado
                QQC2.RadioButton { text: "Digital"; checked: raiz.rel.estilo !== "analogico"; onClicked: kcm.executar(["relogio", "estilo", "digital"]) }
                QQC2.RadioButton { text: "Analógico"; checked: raiz.rel.estilo === "analogico"; onClicked: kcm.executar(["relogio", "estilo", "analogico"]) }
            }
            QQC2.ComboBox {
                Kirigami.FormData.label: "Mostrar a data:"
                enabled: !kcm.ocupado
                Layout.preferredWidth: Kirigami.Units.gridUnit * 10
                textRole: "t"
                model: [{ v: "quando-couber", t: "Quando Couber" }, { v: "sempre", t: "Sempre" }, { v: "nunca", t: "Nunca" }]
                currentIndex: Math.max(0, ["quando-couber", "sempre", "nunca"].indexOf(raiz.rel.data))
                onActivated: kcm.executar(["relogio", "data", model[index].v])
            }
            Opcao { Kirigami.FormData.label: "Hora:"; chave: "dia-semana"; text: "Mostrar o dia da semana" }
            Opcao { chave: "24h"; text: "Usar relógio de 24 horas"; enabled: raiz.rel.estilo !== "analogico" && !kcm.ocupado }
            Opcao { chave: "ampm"; text: "Mostrar AM/PM"; enabled: raiz.rel["24h"] === false && raiz.rel.estilo !== "analogico" && !kcm.ocupado }
            Opcao { chave: "segundos"; text: "Mostrar os segundos"; enabled: raiz.rel.estilo !== "analogico" && !kcm.ocupado }
            Opcao { chave: "piscar"; text: "Piscar os separadores"; enabled: raiz.rel.estilo !== "analogico" && !kcm.ocupado }
        }

        RowLayout {
            Layout.fillWidth: true
            Item { Layout.fillWidth: true }
            QQC2.Button { text: "Restaurar Padrão"; enabled: !kcm.ocupado; onClicked: kcm.executar(["padrao"]) }
        }
    }

    component Item1: QQC2.Switch {
        property string chave: ""
        checked: raiz.itens[chave] === true
        enabled: !kcm.ocupado
        onToggled: kcm.executar(["item", chave, checked ? "sim" : "nao"])
    }
    component Opcao: QQC2.CheckBox {
        property string chave: ""
        checked: raiz.rel[chave] === true
        enabled: !kcm.ocupado
        onToggled: kcm.executar(["relogio", chave, checked ? "sim" : "nao"])
    }
}
