// Módulo "Aparência" no estilo do macOS: Claro / Escuro, efeitos, fundo e restaurar.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import QtQuick.Dialogs 1.3 as Dialogs
import org.kde.kirigami 2.20 as Kirigami
import org.kde.kcm 1.6 as KCM

KCM.SimpleKCM {
    id: raiz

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
            QQC2.Button { text: "Escolher imagem…"; icon.name: "document-open"; onClicked: seletor.open() }
            QQC2.Button { text: "Usar o padrão"; onClicked: kcm.executar(["fundo-padrao"]) }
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

    Dialogs.FileDialog {
        id: seletor
        title: "Escolher fundo da mesa"
        folder: shortcuts.pictures
        nameFilters: ["Imagens (*.jpg *.jpeg *.png *.webp)"]
        onAccepted: kcm.executar(["fundo", decodeURIComponent(fileUrl.toString().replace("file://", ""))])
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
