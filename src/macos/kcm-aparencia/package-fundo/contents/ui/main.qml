// Módulo "Plano de Fundo" no estilo do macOS: prévia da mesa no alto, opções da escolha atual e, abaixo, as
// seções com miniaturas (Dinâmicos, Paisagens, Terra, Abstratos, Cores e as pastas de fotos).
// A lógica fica em /usr/local/bin/macbook-fundo; kcm.executar([...]) chama o programa.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import QtQuick.Dialogs 1.3 as Dialogs
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz

    readonly property var est: kcm.estado
    readonly property var cat: kcm.catalogo
    readonly property var cfg: est.config || ({})
    readonly property var listaTelas: est.telas || []
    readonly property bool todas: cfg.todas_as_telas !== false
    property int telaSel: 0
    readonly property var daTela: (est.por_tela || {})[String(todas ? 0 : telaSel)] || ({})
    readonly property var escolha: daTela.escolha || ({})
    readonly property var desenho: daTela.desenho || ({})
    readonly property int lado: Kirigami.Units.gridUnit * 7      // largura de uma miniatura
    readonly property int altura: Math.round(lado * 10 / 16)
    property string mensagem: ""

    function alvo(args) {
        var a = args.slice()
        if (!todas && telaSel > 0) a.push("--tela", String(telaSel))
        return a
    }
    function aplicar(args) { kcm.executar(alvo(["aplicar"].concat(args))) }
    function opcao(chave, valor) { kcm.executar(alvo(["opcoes", "--" + chave, valor])) }
    function url(c) { return c ? "file://" + encodeURI(c).replace(/#/g, "%23").replace(/\?/g, "%3F") : "" }
    function selecionado(item) {
        var e = escolha
        if (item.tipo === "pacote") return e.tipo === "pacote" && e.id === item.id
        if (item.tipo === "categoria") return e.tipo === "categoria" && e.categoria === item.categoria
        if (item.tipo === "cor") return e.tipo === "cor" && e.cor === item.cor
        if (item.tipo === "arquivo") return e.tipo === "arquivo" && e.caminho === item.caminho
        if (item.tipo === "pasta") return e.tipo === "pasta" && e.caminho === item.caminho
        return false
    }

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

        // ------------------------------------------------ prévia da mesa e opções
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: topo.implicitHeight + Kirigami.Units.largeSpacing * 2
            radius: 12
            color: Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.05)

            RowLayout {
                id: topo
                anchors.fill: parent
                anchors.margins: Kirigami.Units.largeSpacing
                spacing: Kirigami.Units.largeSpacing * 2

                // A tela em miniatura: fundo, barra de menus e Dock
                Rectangle {
                    id: previa
                    Layout.preferredWidth: Kirigami.Units.gridUnit * 15
                    Layout.preferredHeight: Math.round(width * 10 / 16)
                    Layout.alignment: Qt.AlignTop
                    radius: 8
                    clip: true
                    color: desenho.plugin === "org.kde.color" ? desenho.cor : (desenho.cor_lateral || "#000")
                    border.width: 1
                    border.color: Qt.rgba(0, 0, 0, 0.25)
                    Image {
                        id: imgPrevia
                        anchors.fill: parent
                        anchors.margins: 1
                        visible: desenho.plugin !== "org.kde.color"
                        source: visible ? url(desenho.imagem) : ""
                        sourceSize.width: 480
                        asynchronous: true
                        fillMode: ({ "ajustar": Image.PreserveAspectFit, "esticar": Image.Stretch,
                                     "centralizar": Image.Pad, "lado-a-lado": Image.Tile })[desenho.ajuste]
                                  || Image.PreserveAspectCrop
                    }
                    Rectangle {   // barra de menus
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
                        height: Math.max(6, previa.height * 0.055)
                        color: Qt.rgba(1, 1, 1, 0.35)
                    }
                    Rectangle {   // Dock
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 5 }
                        width: previa.width * 0.5; height: previa.height * 0.09
                        radius: height / 3
                        color: Qt.rgba(1, 1, 1, 0.35)
                        border.color: Qt.rgba(1, 1, 1, 0.5)
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    spacing: Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        level: 2
                        text: daTela.nome || "Plano de Fundo"
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    QQC2.Label {
                        visible: text !== ""
                        opacity: 0.7
                        Layout.fillWidth: true
                        elide: Text.ElideMiddle
                        text: escolha.tipo === "pasta" ? (desenho.item ? "Agora: " + desenho.item : "")
                            : escolha.tipo === "pacote" && escolha.aparencia === "dinamico"
                              ? "Muda ao longo do dia, com a posição do sol" + (est.lugar && est.lugar.nome ? " em " + est.lugar.nome : "")
                            : escolha.tipo === "cor" ? desenho.cor || "" : ""
                    }

                    GridLayout {
                        columns: 2
                        columnSpacing: Kirigami.Units.largeSpacing
                        rowSpacing: Kirigami.Units.smallSpacing
                        Layout.topMargin: Kirigami.Units.smallSpacing

                        // Aparência (pacotes do sistema)
                        QQC2.Label {
                            visible: comboAparencia.visible
                            text: "Aparência:"
                            Layout.alignment: Qt.AlignRight
                        }
                        QQC2.ComboBox {
                            id: comboAparencia
                            visible: escolha.tipo === "pacote" || escolha.tipo === "categoria"
                            enabled: !kcm.ocupado
                            Layout.preferredWidth: Kirigami.Units.gridUnit * 12
                            textRole: "nome"
                            readonly property bool dinamico: {
                                var ss = cat.secoes || []
                                for (var i = 0; i < ss.length; i++)
                                    for (var j = 0; j < ss[i].itens.length; j++)
                                        if (ss[i].itens[j].id === escolha.id) return ss[i].itens[j].dinamico
                                return false
                            }
                            model: (dinamico ? [{ v: "automatico", nome: "Automático" }, { v: "dinamico", nome: "Dinâmico" }]
                                             : [{ v: "automatico", nome: "Automático" }])
                                   .concat([{ v: "claro", nome: "Claro (estático)" }, { v: "escuro", nome: "Escuro (estático)" }])
                            currentIndex: {
                                for (var i = 0; i < model.length; i++) if (model[i].v === (escolha.aparencia || "automatico")) return i
                                return 0
                            }
                            onActivated: opcao("aparencia", model[index].v)
                        }

                        // Ajuste à tela (fotos e pastas)
                        QQC2.Label {
                            visible: comboAjuste.visible
                            text: "Ajuste:"
                            Layout.alignment: Qt.AlignRight
                        }
                        RowLayout {
                            visible: comboAjuste.visible
                            QQC2.ComboBox {
                                id: comboAjuste
                                visible: escolha.tipo === "arquivo" || escolha.tipo === "pasta"
                                enabled: !kcm.ocupado
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 12
                                textRole: "nome"
                                model: cat.ajustes || []
                                currentIndex: {
                                    for (var i = 0; i < model.length; i++) if (model[i].valor === (escolha.ajuste || "preencher")) return i
                                    return 0
                                }
                                onActivated: opcao("ajuste", model[index].valor)
                            }
                            QQC2.Button {    // cor das laterais em Ajustar e Centralizar
                                visible: escolha.ajuste === "ajustar" || escolha.ajuste === "centralizar"
                                implicitWidth: implicitHeight
                                QQC2.ToolTip.text: "Cor das laterais"
                                QQC2.ToolTip.visible: hovered
                                contentItem: Rectangle {
                                    radius: 4
                                    color: escolha.cor_lateral || "#000000"
                                    border.color: Kirigami.Theme.disabledTextColor
                                }
                                onClicked: { seletorCor.paraLateral = true; seletorCor.color = escolha.cor_lateral || "#000000"; seletorCor.open() }
                            }
                        }

                        // Trocar imagem (pastas e categorias)
                        QQC2.Label {
                            visible: comboTrocar.visible
                            text: "Trocar imagem:"
                            Layout.alignment: Qt.AlignRight
                        }
                        QQC2.ComboBox {
                            id: comboTrocar
                            visible: escolha.tipo === "pasta" || escolha.tipo === "categoria"
                            enabled: !kcm.ocupado
                            Layout.preferredWidth: Kirigami.Units.gridUnit * 12
                            textRole: "nome"
                            model: cat.trocas || []
                            currentIndex: {
                                for (var i = 0; i < model.length; i++) if (model[i].valor === String(escolha.trocar)) return i
                                return -1
                            }
                            onActivated: opcao("trocar", model[index].valor)
                        }
                        Item { visible: aleatorio.visible; width: 1; height: 1 }
                        QQC2.CheckBox {
                            id: aleatorio
                            visible: comboTrocar.visible
                            enabled: !kcm.ocupado
                            text: "Ordem aleatória"
                            checked: escolha.aleatorio === true
                            onToggled: kcm.executar(alvo(["opcoes", checked ? "--aleatorio" : "--sem-aleatorio"]))
                        }
                    }

                    Item { Layout.fillHeight: true }

                    QQC2.Switch {
                        text: "Mostrar em todas as telas"
                        visible: listaTelas.length > 1 || !todas
                        checked: todas
                        enabled: !kcm.ocupado
                        onToggled: { telaSel = 0; kcm.executar(["todas-as-telas", checked ? "sim" : "nao"]) }
                    }
                    RowLayout {   // qual tela recebe a escolha, quando cada uma tem a sua
                        visible: !todas && listaTelas.length > 1
                        QQC2.Label { text: "Tela:" }
                        Repeater {
                            model: listaTelas
                            QQC2.Button {
                                text: "Tela " + (modelData.indice + 1) + " (" + modelData.largura + "×" + modelData.altura + ")"
                                checkable: true
                                checked: telaSel === modelData.indice
                                onClicked: telaSel = modelData.indice
                            }
                        }
                    }
                }
            }
        }

        // ------------------------------------------------ seções de miniaturas
        Repeater {
            model: cat.secoes || []
            delegate: Secao {
                titulo: modelData.nome
                itens: (modelData.alternar ? [{ tipo: "categoria", categoria: modelData.id, nome: "Alternar " + modelData.nome }] : [])
                       .concat(modelData.itens)
            }
        }

        Secao {
            titulo: "Cores"
            tudo: true          // poucas: sempre todas, com o "+" da cor personalizada no fim
            itens: (cat.cores || []).map(function (c) { return { tipo: "cor", cor: c.cor, nome: c.nome } })
                   .concat((cat.cores_personalizadas || []).map(function (c) { return { tipo: "cor", cor: c, nome: "Cor personalizada " + c } }))
                   .concat([{ tipo: "nova-cor", nome: "Cor personalizada…" }])
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.largeSpacing
            Kirigami.Heading { level: 3; text: "Fotos"; Layout.fillWidth: true }
            QQC2.Button {
                text: "Adicionar Pasta…"
                icon.name: "folder-new"
                onClicked: seletorPasta.open()
            }
        }
        QQC2.Label {
            visible: (cat.pastas || []).length === 0
            opacity: 0.7
            text: "Adicione uma pasta para usar as suas fotos como plano de fundo."
        }
        Repeater {
            model: cat.pastas || []
            delegate: Secao {
                titulo: modelData.nome
                subtitulo: modelData.total + (modelData.total === 1 ? " imagem" : " imagens")
                pasta: modelData.caminho
                total: modelData.total
                itens: [{ tipo: "pasta", caminho: modelData.caminho, nome: "Usar a Pasta Toda (troca de imagem)" }].concat(modelData.itens)
            }
        }
        Item { height: Kirigami.Units.largeSpacing }
    }

    // ------------------------------------------------ uma seção: título, "Mostrar Tudo" e a grade
    component Secao: ColumnLayout {
        id: secao
        property string titulo
        property string subtitulo: ""
        property string pasta: ""
        property int total: 0
        property var itens: []
        property bool tudo: false
        readonly property int colunas: Math.max(1, Math.floor((width + grade.spacing) / (raiz.lado + grade.spacing)))
        readonly property int limite: colunas * 2
        Layout.fillWidth: true
        Layout.topMargin: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.fillWidth: true
            Kirigami.Heading { level: 3; text: secao.titulo }
            QQC2.Label { text: secao.subtitulo; opacity: 0.6; visible: text !== "" }
            Item { Layout.fillWidth: true }
            QQC2.ToolButton {
                visible: secao.pasta !== ""
                icon.name: "list-remove"
                QQC2.ToolTip.text: "Remover esta pasta da lista (as fotos não são apagadas)"
                QQC2.ToolTip.visible: hovered
                onClicked: kcm.executar(["pasta-remover", secao.pasta], true)
            }
            QQC2.Button {
                flat: true
                visible: secao.itens.length > secao.limite && secao.titulo !== "Cores"
                text: secao.tudo ? "Mostrar Menos" : "Mostrar Tudo (" + (secao.total || secao.itens.length) + ")"
                onClicked: secao.tudo = !secao.tudo
            }
        }
        Flow {
            id: grade
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing
            Repeater {
                model: secao.tudo ? secao.itens : secao.itens.slice(0, secao.limite)
                delegate: Miniatura { item: modelData }
            }
        }
    }

    // ------------------------------------------------ uma miniatura clicável
    component Miniatura: Item {
        id: mini
        property var item
        readonly property bool marcada: raiz.selecionado(item)
        width: raiz.lado
        height: raiz.altura

        Rectangle {   // contorno azul da escolha atual, como no macOS
            anchors.fill: parent
            anchors.margins: -4
            radius: 11
            color: "transparent"
            border.width: 3
            border.color: Kirigami.Theme.highlightColor
            visible: mini.marcada
        }
        Rectangle {
            id: cartao
            anchors.fill: parent
            radius: 8
            clip: true
            color: mini.item.tipo === "cor" ? mini.item.cor
                 : Qt.rgba(Kirigami.Theme.textColor.r, Kirigami.Theme.textColor.g, Kirigami.Theme.textColor.b, 0.08)
            border.width: 1
            border.color: Qt.rgba(0, 0, 0, 0.18)
            Image {
                anchors.fill: parent
                anchors.margins: 1
                visible: mini.item.tipo === "pacote" || mini.item.tipo === "arquivo"
                source: !visible ? "" : raiz.url(mini.item.miniatura || mini.item.caminho)
                sourceSize.width: raiz.lado * 2
                sourceSize.height: raiz.altura * 2
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                smooth: true
            }
            Kirigami.Icon {
                anchors.centerIn: parent
                width: Kirigami.Units.iconSizes.medium; height: width
                visible: mini.item.tipo === "categoria" || mini.item.tipo === "pasta" || mini.item.tipo === "nova-cor"
                source: mini.item.tipo === "nova-cor" ? "list-add" : (mini.item.tipo === "pasta" ? "folder-pictures" : "media-playlist-shuffle")
            }
            Rectangle {   // selo do dinâmico
                visible: mini.item.dinamico === true
                anchors { right: parent.right; bottom: parent.bottom; margins: 5 }
                width: Kirigami.Units.iconSizes.small + 6; height: width; radius: width / 2
                color: Qt.rgba(0, 0, 0, 0.45)
                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.small; height: width
                    source: "weather-few-clouds"
                    color: "white"
                    isMask: true
                }
            }
        }
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            enabled: !kcm.ocupado
            onClicked: {
                var it = mini.item
                if (it.tipo === "nova-cor") { seletorCor.paraLateral = false; seletorCor.color = "#1d4f91"; seletorCor.open(); return }
                if (mini.marcada) return
                if (it.tipo === "pacote") raiz.aplicar([it.id])
                else if (it.tipo === "categoria") raiz.aplicar(["categoria:" + it.categoria])
                else if (it.tipo === "cor") raiz.aplicar(["cor:" + it.cor])
                else if (it.tipo === "arquivo") raiz.aplicar([it.caminho])
                else if (it.tipo === "pasta") raiz.aplicar(["pasta:" + it.caminho])
            }
        }
        QQC2.ToolTip.text: mini.item.nome + (mini.item.autor ? "\n" + mini.item.autor + (mini.item.licenca ? " · " + mini.item.licenca : "") : "")
        QQC2.ToolTip.visible: area.containsMouse
        QQC2.ToolTip.delay: 600
    }

    Dialogs.ColorDialog {
        id: seletorCor
        property bool paraLateral: false
        title: paraLateral ? "Cor das laterais" : "Cor personalizada"
        onAccepted: {
            var c = String(color).slice(0, 7)
            if (paraLateral) raiz.opcao("cor-lateral", c)
            else raiz.aplicar(["cor:" + c])
        }
    }

    Dialogs.FileDialog {
        id: seletorPasta
        title: "Adicionar pasta de fotos"
        selectFolder: true
        folder: shortcuts.pictures
        onAccepted: kcm.executar(["pasta-adicionar", kcm.urlParaCaminho(fileUrl)], true)
    }
}
