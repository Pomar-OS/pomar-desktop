// Menu do sistema, no canto esquerdo da barra (Plasma 5.27).
// Logotipo e nomes vêm do pacote de marca ativo (arquivos/marca/), instalado em /usr/local/share/pomar/marca/atual:
// Logo.qml do pacote, se houver; senão o logo.svg dele na cor do texto. Sem pacote, a pera e os nomes do Pomar.
// O menu é uma janela do próprio Plasma (PlasmaCore.Dialog): segue o tema claro/escuro como a barra.
// (O ContextMenu antigo usava o estilo de widgets e ficava cinza-escuro mesmo no modo claro.)
import QtQuick 2.15
import QtQml 2.15
import QtQuick.Layouts 1.15
import org.kde.plasma.plasmoid 2.0
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.components 3.0 as PC3

Item {
    id: raiz
    Plasmoid.preferredRepresentation: Plasmoid.compactRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.toolTipMainText: ""
    Plasmoid.toolTipSubText: ""

    readonly property string pastaMarca: "/usr/local/share/pomar/marca/"
    readonly property string lerNomes: "cat " + pastaMarca + "pomar/nomes " + pastaMarca + "atual/nomes"
    // nomes visíveis (os do Pomar até ler o pacote)
    property var n: ({ sobre: "Sobre Este Pomar", appstore: "Feira" })

    PlasmaCore.DataSource {
        id: exec
        engine: "executable"
        connectedSources: [raiz.lerNomes]
        onNewData: {
            if (sourceName === raiz.lerNomes) {
                var r = {}, k
                for (k in raiz.n) r[k] = raiz.n[k]
                var linhas = (data.stdout || "").split("\n")
                for (var i = 0; i < linhas.length; i++) {
                    var l = linhas[i].trim(), j = l.indexOf("=")
                    if (l === "" || l[0] === "#" || j <= 0) continue
                    var v = l.substring(j + 1).trim()
                    if (v !== "") r[l.substring(0, j).trim()] = v      // o pacote ativo vem depois e prevalece
                }
                raiz.n = r
            }
            disconnectSource(sourceName)
        }
        function rodar(cmd) { connectSource(cmd) }
    }

    // texto vazio = separador
    readonly property var itens: [
        { t: raiz.n.sobre,                        c: "macbook-sobre" },
        { t: "" },
        { t: "Ajustes do Sistema…",               c: "systemsettings" },
        { t: raiz.n.appstore + "…",               c: "macbook-loja" },
        { t: "" },
        { t: "Aparência: alternar Claro/Escuro",  c: "macbook-aparencia alternar" },
        { t: "" },
        { t: "Forçar Encerrar…",                  c: "macbook-forcar-encerrar", a: "⌥⌘⎋" },
        { t: "" },
        { t: "Reiniciar…",                        c: "qdbus org.kde.LogoutPrompt /LogoutPrompt promptReboot" },
        { t: "Desligar…",                         c: "qdbus org.kde.LogoutPrompt /LogoutPrompt promptShutDown" },
        { t: "" },
        { t: "Bloquear Tela",                     c: "loginctl lock-session" },
        { t: "Encerrar Sessão…",                  c: "qdbus org.kde.LogoutPrompt /LogoutPrompt promptLogout" }
    ]

    Plasmoid.compactRepresentation: MouseArea {
        id: botao
        acceptedButtons: Qt.LeftButton | Qt.RightButton   // como no Mac: o direito faz o mesmo que o esquerdo
        Layout.minimumWidth: PlasmaCore.Units.gridUnit * 2
        Layout.preferredWidth: PlasmaCore.Units.gridUnit * 2
        hoverEnabled: true
        onPressed: menu.visible = !menu.visible

        Rectangle {
            anchors.fill: parent
            anchors.topMargin: 2; anchors.bottomMargin: 2
            radius: 5
            color: PlasmaCore.Theme.textColor
            opacity: menu.visible ? 0.18 : 0
        }
        Loader {
            id: logo
            anchors.centerIn: parent
            width: 16; height: 16
            source: "file://" + raiz.pastaMarca + "atual/Logo.qml"
            onStatusChanged: if (status === Loader.Error) source = "LogoSvg.qml"
            onLoaded: { item.anchors.fill = logo; if (item.hasOwnProperty("pastaMarca")) item.pastaMarca = raiz.pastaMarca }
        }
        Binding { target: logo.item; property: "ativo"; value: botao.containsMouse; when: logo.status === Loader.Ready; restoreMode: Binding.RestoreBinding }

        PlasmaCore.Dialog {
            id: menu
            visualParent: botao
            location: PlasmaCore.Types.TopEdge
            type: PlasmaCore.Dialog.PopupMenu
            hideOnWindowDeactivate: true
            flags: Qt.WindowStaysOnTopHint

            mainItem: FocusScope {
                width: PlasmaCore.Units.gridUnit * 15
                height: coluna.implicitHeight
                focus: true
                Keys.onEscapePressed: menu.visible = false

                ColumnLayout {
                    id: coluna
                    anchors.left: parent.left; anchors.right: parent.right
                    spacing: 0
                    Repeater {
                        model: raiz.itens
                        delegate: Item {
                            readonly property bool sep: modelData.t === ""
                            Layout.fillWidth: true
                            implicitHeight: sep ? PlasmaCore.Units.smallSpacing * 2 + 1 : PlasmaCore.Units.gridUnit * 1.4
                            Rectangle {
                                visible: sep
                                anchors.centerIn: parent
                                width: parent.width - PlasmaCore.Units.smallSpacing * 2; height: 1
                                color: PlasmaCore.Theme.textColor; opacity: 0.15
                            }
                            PC3.ItemDelegate {
                                id: entrada
                                visible: !sep
                                anchors.fill: parent
                                contentItem: RowLayout {
                                    PC3.Label {
                                        text: modelData.t || ""; Layout.fillWidth: true
                                        color: entrada.hovered ? PlasmaCore.Theme.highlightedTextColor : PlasmaCore.Theme.textColor
                                    }
                                    PC3.Label { text: modelData.a || ""; opacity: 0.55; visible: text !== "" }
                                }
                                onClicked: { menu.visible = false; exec.rodar(modelData.c) }
                            }
                        }
                    }
                }
            }
        }
    }
}
