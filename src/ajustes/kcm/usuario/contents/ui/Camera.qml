// Câmera do módulo Foto do Usuário: prévia espelhada e o botão de tirar a foto (contagem 3-2-1, como no Mac).
// Fica num arquivo à parte, carregado só ao abrir: sem o QtMultimedia, o resto do módulo funciona.
import QtQuick 2.15
import QtQuick.Layouts 1.15
import QtQuick.Controls 2.15 as QQC2
import QtMultimedia 5.15
import org.kde.kirigami 2.20 as Kirigami

ColumnLayout {
    id: raiz
    property string pasta: ""
    property int contagem: 0
    signal tirada(string caminho)
    spacing: Kirigami.Units.largeSpacing

    Camera {
        id: cam
        captureMode: Camera.CaptureStillImage
        imageCapture.onImageSaved: function(id, caminho) { raiz.tirada(caminho) }
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        color: "black"
        radius: 8
        clip: true
        VideoOutput {
            anchors.fill: parent
            source: cam
            fillMode: VideoOutput.PreserveAspectCrop
            transform: Scale { origin.x: width / 2; xScale: -1 }   // espelhada, como um espelho
        }
        QQC2.Label {
            anchors.centerIn: parent
            visible: cam.cameraStatus !== Camera.ActiveStatus
            color: "white"
            text: cam.availability === Camera.Available ? "Abrindo a câmera…" : "Câmera indisponível"
        }
        QQC2.Label {
            anchors.centerIn: parent
            visible: raiz.contagem > 0
            text: raiz.contagem
            color: "white"
            font.pixelSize: 96
            font.weight: Font.Bold
            style: Text.Outline; styleColor: Qt.rgba(0, 0, 0, 0.4)
        }
    }

    Timer {
        id: relogio
        interval: 1000; repeat: true
        onTriggered: {
            raiz.contagem--
            if (raiz.contagem <= 0) {
                stop()
                cam.imageCapture.captureToLocation(raiz.pasta + "/camera-" + Date.now() + ".jpg")
            }
        }
    }

    QQC2.Button {
        Layout.alignment: Qt.AlignHCenter
        text: "Tirar Foto"
        icon.name: "camera-photo"
        enabled: cam.cameraStatus === Camera.ActiveStatus && raiz.contagem === 0
        onClicked: { raiz.contagem = 3; relogio.start() }
    }
}
