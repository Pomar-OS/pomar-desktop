// Módulo "Aparência" no estilo do macOS: Claro / Escuro, ícones e widgets, cor das pastas, efeitos, fundo,
// Reduzir transparência e restaurar.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import QtQuick.Dialogs 1.3 as Dialogos
import Qt.labs.platform 1.1 as Plataforma
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz

    // Estilo dos ícones (arquivos/estilo): ~/.config/macbook-estilo.json, mudado por "macbook-aparencia estilo ..."
    readonly property string config: Plataforma.StandardPaths.writableLocation(Plataforma.StandardPaths.ConfigLocation)
    readonly property string cache: Plataforma.StandardPaths.writableLocation(Plataforma.StandardPaths.GenericCacheLocation)
    property var estilo: ({ modo: "padrao", cor: "#8e8e93", variante: "auto", pasta: "destaque",
                            reduzir_transparencia: false, barra_lateral: "medio" })
    property int versaoPrevias: 0
    readonly property var cores: ["#007aff", "#a550a7", "#f74f9e", "#ff5257", "#f7821b", "#ffc600", "#62ba46", "#8e8e93"]
    function lerEstilo() {
        var x = new XMLHttpRequest()
        x.onreadystatechange = function() {
            if (x.readyState !== XMLHttpRequest.DONE) return
            try { var d = JSON.parse(x.responseText); var e = raiz.estilo; for (var k in d) e[k] = d[k]; raiz.estilo = e } catch (err) {}
            raiz.versaoPrevias++
        }
        x.open("GET", raiz.config + "/macbook-estilo.json")
        x.send()
    }
    function estiloCmd(args) { kcm.executar(["estilo"].concat(args)) }
    Component.onCompleted: lerEstilo()
    Connections { target: kcm; function onOcupadoMudou() { if (!kcm.ocupado) raiz.lerEstilo() } }

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: "Aparência:"
            spacing: Kirigami.Units.largeSpacing * 2
            enabled: !kcm.ocupado
            Repeater {
                model: [
                    { modo: "claro",  nome: "Claro",  img: "file:///usr/share/wallpapers/MacTahoe-Light/contents/images/3840x2160.jpeg" },
                    { modo: "escuro", nome: "Escuro", img: "file:///usr/share/wallpapers/MacTahoe-Dark/contents/images/3840x2160.jpeg" }
                ]
                delegate: ColumnLayout {
                    spacing: Kirigami.Units.smallSpacing
                    Rectangle {
                        Layout.preferredWidth: 150; Layout.preferredHeight: 94
                        radius: 10
                        color: "transparent"
                        border.width: kcm.modo === modelData.modo ? 3 : 1
                        border.color: kcm.modo === modelData.modo ? Kirigami.Theme.highlightColor : Kirigami.Theme.disabledTextColor
                        Image {
                            anchors.fill: parent; anchors.margins: 4
                            source: modelData.img
                            sourceSize.width: 300; sourceSize.height: 188
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: if (kcm.modo !== modelData.modo) kcm.executar([modelData.modo])
                        }
                    }
                    QQC2.Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: modelData.nome
                        font.bold: kcm.modo === modelData.modo
                    }
                }
            }
        }

        QQC2.BusyIndicator {
            Kirigami.FormData.label: " "
            visible: kcm.ocupado
            running: kcm.ocupado
        }

        // Ícones e widgets: Padrão, Escuro, Transparente e Tingido, como no macOS Tahoe
        RowLayout {
            Kirigami.FormData.label: "Ícones e widgets:"
            spacing: Kirigami.Units.largeSpacing
            enabled: !kcm.ocupado
            Repeater {
                model: [ { modo: "padrao", nome: "Padrão" }, { modo: "escuro", nome: "Escuro" },
                         { modo: "transparente", nome: "Transparente" }, { modo: "tingido", nome: "Tingido" } ]
                delegate: ColumnLayout {
                    readonly property bool marcado: raiz.estilo.modo === modelData.modo
                    spacing: Kirigami.Units.smallSpacing
                    Rectangle {
                        Layout.preferredWidth: 118; Layout.preferredHeight: 50
                        radius: 12
                        color: "transparent"
                        border.width: marcado ? 3 : 1
                        border.color: marcado ? Kirigami.Theme.highlightColor : Kirigami.Theme.disabledTextColor
                        Image {
                            anchors.fill: parent; anchors.margins: 4
                            source: "file://" + raiz.cache.replace("file://", "") + "/pomar-estilo/previas/" + modelData.modo + ".png?v=" + raiz.versaoPrevias
                            cache: false
                            fillMode: Image.PreserveAspectFit
                            smooth: true
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: if (!marcado) raiz.estiloCmd(["aplicar", modelData.modo])
                        }
                    }
                    QQC2.Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: modelData.nome
                        font.bold: marcado
                    }
                }
            }
        }

        // Transparente e Tingido: claro ou escuro (Automático segue a Aparência)
        RowLayout {
            Kirigami.FormData.label: " "
            visible: raiz.estilo.modo === "transparente" || raiz.estilo.modo === "tingido"
            enabled: !kcm.ocupado
            Repeater {
                model: [ { v: "auto", nome: "Automático" }, { v: "claro", nome: "Claro" }, { v: "escuro", nome: "Escuro" } ]
                delegate: QQC2.Button {
                    text: modelData.nome
                    checkable: true
                    checked: raiz.estilo.variante === modelData.v
                    onClicked: raiz.estiloCmd(["aplicar", raiz.estilo.modo, modelData.v])
                }
            }
        }

        // Tingido: a cor (as cores de destaque do Mac e "Outra…")
        RowLayout {
            Kirigami.FormData.label: "Cor do tingido:"
            visible: raiz.estilo.modo === "tingido"
            enabled: !kcm.ocupado
            spacing: Kirigami.Units.smallSpacing * 2
            Repeater {
                model: raiz.cores
                delegate: Rectangle {
                    width: 20; height: 20; radius: 10
                    color: modelData
                    border.width: raiz.estilo.cor === modelData ? 3 : 0
                    border.color: Qt.lighter(modelData, 1.6)
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onClicked: raiz.estiloCmd(["aplicar", "tingido", modelData]) }
                }
            }
            QQC2.Button { text: "Outra…"; flat: true; onClicked: seletorCor.open() }
        }

        // Cor das pastas: segue a cor de destaque (kdeglobals AccentColor), azul ou uma cor fixa
        RowLayout {
            Kirigami.FormData.label: "Cor das pastas:"
            enabled: !kcm.ocupado
            spacing: Kirigami.Units.smallSpacing * 2
            QQC2.Button {
                text: "Destaque"; checkable: true; checked: raiz.estilo.pasta === "destaque"
                onClicked: raiz.estiloCmd(["pasta", "destaque"])
            }
            Repeater {
                model: raiz.cores
                delegate: Rectangle {
                    width: 20; height: 20; radius: 10
                    color: modelData
                    readonly property bool marcado: raiz.estilo.pasta === modelData || (index === 0 && raiz.estilo.pasta === "azul")
                    border.width: marcado ? 3 : 0
                    border.color: Qt.lighter(modelData, 1.6)
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onClicked: raiz.estiloCmd(["pasta", index === 0 ? "azul" : modelData]) }
                }
            }
        }

        QQC2.ComboBox {
            Kirigami.FormData.label: "Tamanho dos ícones na barra lateral:"
            enabled: !kcm.ocupado
            textRole: "nome"
            model: [ { v: "pequeno", nome: "Pequeno" }, { v: "medio", nome: "Médio" }, { v: "grande", nome: "Grande" } ]
            currentIndex: raiz.estilo.barra_lateral === "pequeno" ? 0 : (raiz.estilo.barra_lateral === "grande" ? 2 : 1)
            onActivated: raiz.estiloCmd(["barra-lateral", model[index].v])
        }

        Item { Kirigami.FormData.isSection: true }

        QQC2.ComboBox {
            Kirigami.FormData.label: "Efeitos visuais:"
            enabled: !kcm.ocupado
            textRole: "nome"
            model: [
                { valor: "leve",     nome: "Leve (sem desfoque, mais fluido)" },
                { valor: "medio",    nome: "Médio (padrão)" },
                { valor: "completo", nome: "Completo (desfoque forte)" }
            ]
            currentIndex: kcm.efeitos === "leve" ? 0 : (kcm.efeitos === "completo" ? 2 : 1)
            onActivated: kcm.executar(["efeitos", model[index].valor])
        }

        RowLayout {
            Kirigami.FormData.label: "Fundo da mesa:"
            enabled: !kcm.ocupado
            QQC2.Button { text: "Plano de Fundo…"; icon.name: "preferences-desktop-wallpaper"; onClicked: kcm.abrirModulo("kcm_macbook_fundo") }
            QQC2.Button { text: "Usar o padrão"; onClicked: kcm.executar(["fundo-padrao"]) }
        }

        Item { Kirigami.FormData.isSection: true }

        // Acessibilidade ▸ Tela ▸ Reduzir transparência (no Mac fica em Acessibilidade; aqui junto da aparência)
        QQC2.Switch {
            Kirigami.FormData.label: "Reduzir transparência:"
            enabled: !kcm.ocupado
            checked: raiz.estilo.reduzir_transparencia === true
            onToggled: raiz.estiloCmd(["reduzir-transparencia", checked ? "sim" : "nao"])
        }
        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 22
            wrapMode: Text.WordWrap
            opacity: 0.7
            text: "Central de Controle, notificações, menus, Dock e janelas ficam opacos, sem desfoque. Menus de apps já abertos mudam quando o app for aberto de novo."
        }

        Item { Kirigami.FormData.isSection: true }

        QQC2.Button {
            Kirigami.FormData.label: "Algo ficou estranho?"
            text: "Restaurar a aparência padrão"
            icon.name: "edit-undo"
            enabled: !kcm.ocupado
            onClicked: confirmar.open()
        }
        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 22
            wrapMode: Text.WordWrap
            opacity: 0.7
            text: "Refaz a barra superior, a dock, o tema e o fundo como vieram. Seus arquivos e aplicativos não são alterados."
        }
    }

    Dialogos.ColorDialog {
        id: seletorCor
        title: "Cor do tingido"
        color: raiz.estilo.cor
        onAccepted: raiz.estiloCmd(["aplicar", "tingido", "#" + color.toString().substr(-6)])
    }

    QQC2.Dialog {
        id: confirmar
        title: "Restaurar a aparência padrão?"
        modal: true
        anchors.centerIn: parent
        standardButtons: QQC2.Dialog.Cancel | QQC2.Dialog.Ok
        QQC2.Label { text: "A barra superior e a dock serão montadas de novo." }
        onAccepted: kcm.executar(["restaurar"])
    }
}
