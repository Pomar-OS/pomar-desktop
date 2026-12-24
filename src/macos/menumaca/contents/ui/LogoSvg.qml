// Logotipo padrão do menu: o logo.svg do pacote de marca ativo (ou o do Pomar), na cor do texto da barra.
import QtQuick 2.15
import QtGraphicalEffects 1.15
import org.kde.plasma.core 2.0 as PlasmaCore

Item {
    property bool ativo: false
    property string pastaMarca: "/usr/local/share/pomar/marca/"
    Image {
        id: img
        anchors.fill: parent
        sourceSize: Qt.size(width * 2, height * 2)
        fillMode: Image.PreserveAspectFit
        smooth: true
        visible: false
        // logo-pequeno.svg (variante do pacote para 14-24 px) quando existe; senão logo.svg; por fim o do Pomar
        property var opcoes: [pastaMarca + "atual/logo-pequeno.svg", pastaMarca + "atual/logo.svg",
                              pastaMarca + "pomar/logo-pequeno.svg", pastaMarca + "pomar/logo.svg"]
        property int tentativa: 0
        source: "file://" + opcoes[0]
        onStatusChanged: if (status === Image.Error && tentativa < opcoes.length - 1) {
                             tentativa += 1
                             source = "file://" + opcoes[tentativa]
                         }
    }
    ColorOverlay {
        anchors.fill: img
        source: img
        color: PlasmaCore.Theme.textColor
        opacity: 1
    }
}
