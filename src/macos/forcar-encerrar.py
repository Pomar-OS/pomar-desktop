#!/usr/bin/env python3
# "Forçar Encerrar Aplicativos" no estilo do macOS: lista os apps com janela e mata o escolhido.
import os, signal, subprocess, sys
from PyQt5.QtCore import Qt, QSize, QTimer
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                             QMessageBox, QPushButton, QVBoxLayout, QWidget)

IGNORAR = {'plasmashell', 'plank', 'kwin_x11', 'krunner', 'xembedsniproxy', 'macbook-forcar-encerrar',
           'forcar-encerrar.py', 'ksmserver', 'kded5', 'polkit-kde-authentication-agent-1'}

def nome_processo(pid):
    try:
        return open(f'/proc/{pid}/comm').read().strip()
    except OSError:
        return ''

def apps():
    # wmctrl -lpx: id  desktop  pid  wm_class  host  título
    out = subprocess.run(['wmctrl', '-lpx'], capture_output=True, text=True).stdout
    vistos = {}
    for l in out.splitlines():
        p = l.split(None, 5)
        if len(p) < 5:
            continue
        pid = int(p[2]); classe = p[3]
        if pid <= 0 or pid == os.getpid():
            continue
        comm = nome_processo(pid)
        if not comm or comm in IGNORAR:
            continue
        inst, _, cls = classe.partition('.')
        if pid not in vistos:
            nome = (cls or inst or comm).replace('-', ' ')
            vistos[pid] = (nome[:1].upper() + nome[1:], inst.lower(), comm)
    return sorted(vistos.items(), key=lambda x: x[1][0].lower())

class Janela(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Forçar Encerrar Aplicativos')
        self.resize(420, 400)
        v = QVBoxLayout(self)
        info = QLabel('Se um aplicativo não responder, selecione o nome dele e clique em Forçar Encerrar.')
        info.setWordWrap(True)
        v.addWidget(info)
        self.lista = QListWidget(); self.lista.setIconSize(QSize(24, 24))
        self.lista.itemDoubleClicked.connect(lambda *_: self.encerrar())
        v.addWidget(self.lista)
        dica = QLabel('Abra esta janela com Option+Command+Esc.')
        dica.setStyleSheet('color: palette(mid);')
        v.addWidget(dica)
        h = QHBoxLayout(); h.addStretch()
        b = QPushButton('Forçar Encerrar'); b.setDefault(True); b.clicked.connect(self.encerrar)
        h.addWidget(b); v.addLayout(h)
        self.atualizar()
        t = QTimer(self); t.timeout.connect(self.atualizar); t.start(2000)

    def atualizar(self):
        atual = self.lista.currentItem().data(Qt.UserRole) if self.lista.currentItem() else None
        self.lista.clear()
        for pid, (nome, inst, comm) in apps():
            ic = QIcon.fromTheme(inst, QIcon.fromTheme(comm, QIcon.fromTheme('application-x-executable')))
            it = QListWidgetItem(ic, nome); it.setData(Qt.UserRole, pid)
            self.lista.addItem(it)
            if pid == atual:
                self.lista.setCurrentItem(it)

    def encerrar(self):
        it = self.lista.currentItem()
        if not it:
            return
        r = QMessageBox.warning(self, 'Forçar Encerrar',
                                f'Deseja forçar o encerramento de “{it.text()}”?\nAs alterações não salvas serão perdidas.',
                                QMessageBox.Cancel | QMessageBox.Yes, QMessageBox.Cancel)
        if r != QMessageBox.Yes:
            return
        try:
            os.kill(it.data(Qt.UserRole), signal.SIGKILL)
        except ProcessLookupError:
            pass
        QTimer.singleShot(500, self.atualizar)

app = QApplication(sys.argv)
app.setDesktopFileName('macbook-forcar-encerrar')
w = Janela(); w.show()
sys.exit(app.exec_())
