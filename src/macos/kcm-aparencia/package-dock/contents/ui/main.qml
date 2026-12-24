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
    property string deLaunchpad: "da Colheita"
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
            if (t.launchpad) raiz.deLaunchpad = (t["launchpad.genero"] === "f" ? "da " : "do ") + t.launchpad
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

        QQC2.Switch {
            Kirigami.FormData.label: " "
            text: "Ocultar e mostrar a Dock automaticamente"
            checked: raiz.e["ocultar"] === "true"
            onToggled: kcm.definir("ocultar", checked ? "sim" : "nao")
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
        QQC2.Label { text: "Tamanho, ampliação, posição e os apps da Dock voltam ao padrão." }
        onAccepted: kcm.padrao()
    }
}
