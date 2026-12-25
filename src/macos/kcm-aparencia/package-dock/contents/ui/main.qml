// "Mesa e Dock" nas Configurações. O nome da grade de apps vem do pacote de marca ativo (arquivos/marca/).
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz
    property var e: kcm.estado
    // grade de apps: o nome do pacote de marca (atual/nomes), senão o do Pomar
    property string deLaunchpad: "dos Apps"
    // Stage Manager: o nome vem da marca (chave stagemanager), senão o do Pomar
    property string nomePalco: "Palco"
    // a seção só aparece com o pacote arquivos/palco instalado (macbook-dock estado traz as linhas palco-*)
    readonly property bool temPalco: raiz.e["palco-ligado"] !== undefined
    function lerMarca(arquivos) {
        if (arquivos.length === 0) return
        var x = new XMLHttpRequest()
        x.onreadystatechange = function() {
            if (x.readyState !== XMLHttpRequest.DONE) return
            var t = {}, linhas = (x.responseText || "").split("\n")
            for (var i = 0; i < linhas.length; i++) {
                var l = linhas[i].trim(), j = l.indexOf("=")
                if (l !== "" && l[0] !== "#" && j > 0) t[l.substring(0, j).trim()] = l.substring(j + 1).trim()
            }
            if (t.stagemanager) raiz.nomePalco = t.stagemanager
            if (t.launchpad) {   // launchpad.genero=m|f|mp|fp: "do Launchpad", "dos Apps"
                var g = t["launchpad.genero"] || "m"
                raiz.deLaunchpad = (g[0] === "f" ? "da" : "do") + (g[1] === "p" ? "s " : " ") + t.launchpad
            }
            lerMarca(arquivos.slice(1))
        }
        x.open("GET", arquivos[0])
        x.send()
    }
    Component.onCompleted: lerMarca(["file:///usr/local/share/pomar/marca/pomar/nomes",
                                     "file:///usr/local/share/pomar/marca/atual/nomes"])

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: "Tamanho:"
            QQC2.Label { text: "Pequeno"; opacity: 0.7 }
            QQC2.Slider {
                id: tamanho
                Layout.preferredWidth: Kirigami.Units.gridUnit * 14
                from: 32; to: 96; stepSize: 4
                value: Number(raiz.e["tamanho"] || 48)
                onPressedChanged: if (!pressed) kcm.definir("tamanho", Math.round(value))
            }
            QQC2.Label { text: "Grande"; opacity: 0.7 }
        }

        RowLayout {
            Kirigami.FormData.label: "Ampliação:"
            QQC2.Switch {
                id: amp
                checked: raiz.e["ampliacao"] === "true"
                onToggled: kcm.definir("ampliacao", checked ? "sim" : "nao")
            }
            QQC2.Label { text: "Pequena"; opacity: amp.checked ? 0.7 : 0.3 }
            QQC2.Slider {
                enabled: amp.checked
                Layout.preferredWidth: Kirigami.Units.gridUnit * 10
                from: 110; to: 200; stepSize: 10
                value: Number(raiz.e["ampliacao-nivel"] || 150)
                onPressedChanged: if (!pressed) kcm.definir("ampliacao-nivel", Math.round(value))
            }
            QQC2.Label { text: "Grande"; opacity: amp.checked ? 0.7 : 0.3 }
        }

        RowLayout {
            Kirigami.FormData.label: "Posição na tela:"
            Repeater {
                model: [{ v: "left", t: "Esquerda" }, { v: "bottom", t: "Embaixo" }, { v: "right", t: "Direita" }]
                delegate: QQC2.Button {
                    text: modelData.t
                    checkable: true
                    checked: raiz.e["posicao"] === modelData.v
                    onClicked: kcm.definir("posicao", modelData.v)
                }
            }
        }

        QQC2.ComboBox {
            Kirigami.FormData.label: "Minimizar janelas com:"
            textRole: "t"
            model: [{ v: "genio", t: "Efeito Gênio" }, { v: "escala", t: "Efeito Escala" }]
            currentIndex: raiz.e["efeito"] === "escala" ? 1 : 0
            onActivated: kcm.definir("efeito", model[index].v)
        }

        // Dock do Pomar (plank-reloaded com recursos-macos.patch): ~/.config/pomar-dock.conf, vale na hora
        QQC2.Switch {
            Kirigami.FormData.label: " "
            text: "Minimizar janelas no ícone do app"
            checked: raiz.e["minimizar-icone"] !== "false"
            onToggled: kcm.definir("minimizar-icone", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            Kirigami.FormData.label: " "
            text: "Ocultar e mostrar a Dock automaticamente"
            checked: raiz.e["ocultar"] === "true"
            onToggled: kcm.definir("ocultar", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            Kirigami.FormData.label: " "
            text: "Animar ao abrir apps"
            checked: raiz.e["animar"] !== "false"
            onToggled: kcm.definir("animar", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            Kirigami.FormData.label: " "
            text: "Mostrar indicadores de apps abertos"
            checked: raiz.e["indicadores"] !== "false"
            onToggled: kcm.definir("indicadores", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            Kirigami.FormData.label: " "
            text: "Mostrar apps sugeridos e recentes na Dock"
            checked: raiz.e["recentes"] !== "false"
            onToggled: kcm.definir("recentes", checked ? "sim" : "nao")
        }

        // Widgets (pacote arquivos/widgets-mesa: macbook-widgets-mesa)
        Item {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Widgets"
        }

        QQC2.CheckBox {
            Kirigami.FormData.label: "Mostrar widgets:"
            text: "Na Mesa"
            checked: raiz.e["widgets-mostrar-mesa"] !== "false"
            onToggled: kcm.definir("widgets-mostrar-mesa", checked ? "sim" : "nao")
        }

        QQC2.CheckBox {
            text: "No " + raiz.nomePalco
            checked: raiz.e["widgets-mostrar-stage"] === "true"
            onToggled: kcm.definir("widgets-mostrar-stage", checked ? "sim" : "nao")
        }

        QQC2.ComboBox {
            Kirigami.FormData.label: "Estilo dos widgets:"
            textRole: "t"
            model: [{t: "Automático", v: "auto"}, {t: "Monocromático", v: "mono"}, {t: "Colorido", v: "cor"}]
            currentIndex: Math.max(0, ["auto", "mono", "cor"].indexOf(raiz.e["widgets-estilo"] || "auto"))
            onActivated: kcm.definir("widgets-estilo", model[index].v)
        }
        // Janelas (pacote arquivos/janelas: macbook-janelas)
        Item {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Janelas"
        }

        QQC2.ComboBox {
            Kirigami.FormData.label: "Clicar duas vezes na barra de título para:"
            textRole: "t"
            model: [{ v: "preencher", t: "Preencher" }, { v: "minimizar", t: "Minimizar" }, { v: "nada", t: "Não Fazer Nada" }]
            currentIndex: Math.max(0, ["preencher", "minimizar", "nada"].indexOf(raiz.e["janelas-duplo-clique"] || "preencher"))
            onActivated: kcm.definir("janelas-duplo-clique", model[index].v)
        }

        QQC2.Switch {
            Kirigami.FormData.label: "Encaixar janelas:"
            text: "Arrastar janelas até a borda da tela para encaixar"
            checked: raiz.e["janelas-arrastar"] !== "false"
            onToggled: kcm.definir("janelas-arrastar", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            text: "Arrastar janelas até a barra de menus para preencher a tela"
            checked: raiz.e["janelas-barra"] !== "false"
            onToggled: kcm.definir("janelas-barra", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            text: "Janelas encaixadas têm margens"
            checked: raiz.e["janelas-margens"] !== "false"
            onToggled: kcm.definir("janelas-margens", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            text: "Mostrar o menu ao parar o ponteiro sobre o botão verde"
            checked: raiz.e["janelas-menu-verde"] !== "false"
            onToggled: kcm.definir("janelas-menu-verde", checked ? "sim" : "nao")
        }

        QQC2.Label {
            Kirigami.FormData.label: " "
            Layout.maximumWidth: Kirigami.Units.gridUnit * 24
            wrapMode: Text.WordWrap
            opacity: 0.7
            text: "Mantenha ⇧ pressionada ao arrastar uma janela para ver as áreas de encaixe.\n⌃⌥← → ↑ ↓ metades · ⌃⌥F preencher · ⌃⌥C centralizar · ⌃⌥R retornar · ⌃⌥⇧ + setas organizar"
        }

        // Stage Manager (pacote arquivos/palco: macbook-palco, pelo macbook-dock palco-<chave> <valor>)
        Item {
            visible: raiz.temPalco
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: raiz.nomePalco
        }

        QQC2.Switch {
            id: palcoLigado
            visible: raiz.temPalco
            Kirigami.FormData.label: raiz.nomePalco + ":"
            text: "Organizar as janelas automaticamente"
            checked: raiz.e["palco-ligado"] === "sim"
            onToggled: kcm.definir("palco-ligado", checked ? "sim" : "nao")
        }

        QQC2.CheckBox {
            visible: raiz.temPalco
            Kirigami.FormData.label: " "
            text: "Mostrar apps recentes no " + raiz.nomePalco
            checked: raiz.e["palco-apps-recentes"] !== "nao"
            onToggled: kcm.definir("palco-apps-recentes", checked ? "sim" : "nao")
        }

        QQC2.ComboBox {
            visible: raiz.temPalco
            Kirigami.FormData.label: "Mostrar janelas de um app:"
            textRole: "t"
            model: [{ v: "todas", t: "Todas de Uma Vez" }, { v: "uma", t: "Uma de Cada Vez" }]
            currentIndex: raiz.e["palco-janelas"] === "uma" ? 1 : 0
            onActivated: kcm.definir("palco-janelas", model[index].v)
        }

        QQC2.CheckBox {
            visible: raiz.temPalco
            Kirigami.FormData.label: "Mostrar itens:"
            text: "Na Mesa"
            checked: true
            enabled: false          // os itens da mesa sempre aparecem fora do Palco
        }

        QQC2.CheckBox {
            visible: raiz.temPalco
            text: "No " + raiz.nomePalco
            checked: raiz.e["palco-itens-mesa"] === "sim"
            onToggled: kcm.definir("palco-itens-mesa", checked ? "sim" : "nao")
        }

        QQC2.ComboBox {
            visible: raiz.temPalco
            Kirigami.FormData.label: "Clicar no papel de parede para mostrar a mesa:"
            textRole: "t"
            model: [{ v: "sempre", t: "Sempre" }, { v: "palco", t: "Somente no " + raiz.nomePalco }]
            currentIndex: raiz.e["palco-clique-mesa"] === "sempre" ? 0 : 1
            onActivated: kcm.definir("palco-clique-mesa", model[index].v)
        }

        Item { Kirigami.FormData.isSection: true }

        QQC2.Label {
            Kirigami.FormData.label: "Apps na Dock:"
            Layout.maximumWidth: Kirigami.Units.gridUnit * 24
            wrapMode: Text.WordWrap
            text: "Para adicionar, arraste um app " + raiz.deLaunchpad + " para a Dock, ou com o app aberto clique com o botão direito no ícone e escolha “Manter na Dock”.\nPara remover, arraste o ícone para fora da Dock e solte.\nPara reordenar, arraste o ícone para o lugar desejado."
        }

        QQC2.Button {
            Kirigami.FormData.label: " "
            text: "Cantos Ativos…"
            onClicked: kcm.abrirCantos()
        }

        QQC2.Button {
            Kirigami.FormData.label: " "
            text: "Restaurar a Dock padrão"
            icon.name: "edit-undo"
            onClicked: confirmar.open()
        }
    }

    QQC2.Dialog {
        id: confirmar
        title: "Restaurar a Dock padrão?"
        modal: true
        anchors.centerIn: parent
        standardButtons: QQC2.Dialog.Cancel | QQC2.Dialog.Ok
        QQC2.Label { text: "Tamanho, ampliação, posição, as opções acima e os apps da Dock voltam ao padrão." }
        onAccepted: kcm.padrao()
    }
}
