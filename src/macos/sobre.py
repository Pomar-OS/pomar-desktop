#!/usr/bin/env python3
# Janela "Sobre" (o título vem da marca: chave `sobre`). Dados fixos em /usr/local/share/macbook/sobre.json (root).
# O nome e o subtítulo do modelo podem vir do pacote de marca (chave modelo.<DMI>=Nome|Subtítulo).
import json, os, platform, shutil, subprocess, sys
try:
    import marca                      # comum/marca.py: nomes da marca ativa (Pomar, ou o pacote instalado)
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'comum'))
    import marca
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtWidgets import (QApplication, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

def ler_fixos():
    try:
        d = json.load(open(os.environ.get('MACBOOK_SOBRE_JSON', '/usr/local/share/macbook/sobre.json')))
    except Exception:
        d = {}
    # modelo.<DMI>=Nome|Subtítulo no pacote de marca; sem ele, o nome do fabricante (DMI)
    m = marca.nome('modelo.' + d['modelo'], '') if d.get('modelo') else ''
    if m:
        d['nome'], _, d['subtitulo'] = m.partition('|')
    return d

def sistema():
    d = {}
    try:
        for l in open(os.environ.get('MACBOOK_OS_RELEASE', '/etc/os-release')):
            k, _, v = l.strip().partition('=')
            d[k] = v.strip('"')
    except OSError:
        pass
    return d.get('PRETTY_NAME', 'Linux')

def memoria_gb():
    for l in open('/proc/meminfo'):
        if l.startswith('MemTotal:'):
            kb = int(l.split()[1])
            return round(kb / 1024 / 1024)
    return 0

def disco_inicializacao():
    try:
        dev = subprocess.run(['findmnt', '-no', 'SOURCE', '/'], capture_output=True, text=True).stdout.strip()
        tam = subprocess.run(['df', '-h', '--output=size', '/'], capture_output=True, text=True).stdout.split()[-1]
        return f'{os.path.basename(dev)} ({tam.replace("G", " GB")})'
    except Exception:
        return 'Ubuntu'

def main():
    app = QApplication(sys.argv)
    app.setApplicationName(marca.nome('sobre'))
    app.setDesktopFileName('macbook-sobre')
    f = ler_fixos()
    w = QWidget()
    w.setWindowTitle(marca.nome('sobre'))
    w.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
    w.setFixedWidth(360)
    v = QVBoxLayout(w)
    v.setContentsMargins(24, 28, 24, 22)
    v.setSpacing(4)

    img = QLabel()
    img.setPixmap(QIcon.fromTheme('computer-laptop', QIcon.fromTheme('computer')).pixmap(150, 150))
    img.setAlignment(Qt.AlignCenter)
    v.addWidget(img)
    v.addSpacing(8)

    nome = f.get('nome') or platform.node()
    t = QLabel(nome); t.setWordWrap(True)          # nomes longos de PC (DMI) quebram linha em vez de sair cortados
    ft = QFont(); ft.setPointSize(18 if len(nome) <= 24 else 14); ft.setWeight(QFont.DemiBold); t.setFont(ft)
    t.setAlignment(Qt.AlignCenter)
    v.addWidget(t)
    s = QLabel(f.get('subtitulo', ''))
    s.setAlignment(Qt.AlignCenter)
    s.setStyleSheet('color: #8e8e93;')
    v.addWidget(s)
    v.addSpacing(16)

    g = QGridLayout(); g.setHorizontalSpacing(10); g.setVerticalSpacing(6)
    linhas = [
        ('Processador', f.get('processador', platform.processor())),
        ('Gráficos', f.get('graficos', 'Intel HD Graphics 3000')),
        ('Memória', f.get('memoria', f'{memoria_gb()} GB')),
        ('Disco de inicialização', disco_inicializacao()),
        ('Número de série', f.get('serie', '—')),
        ('Sistema', sistema()),
    ]
    neg = QFont(); neg.setWeight(QFont.DemiBold)
    for i, (k, val) in enumerate(linhas):
        a = QLabel(k); a.setFont(neg); a.setAlignment(Qt.AlignRight | Qt.AlignTop)
        b = QLabel(val); b.setTextInteractionFlags(Qt.TextSelectableByMouse)   # uma linha, como no macOS
        g.addWidget(a, i, 0); g.addWidget(b, i, 1)
    v.addLayout(g)
    v.addSpacing(18)

    mais = QPushButton('Mais Informações…')
    # Informações do Sistema (macbook-infosistema); sem ele, o Centro de Informações do KDE
    mais.clicked.connect(lambda: subprocess.Popen(['macbook-infosistema'] if shutil.which('macbook-infosistema') else ['kinfocenter']))
    v.addWidget(mais, alignment=Qt.AlignCenter)
    # largura: no mínimo 360 px; valores longos alargam a janela (até 560) em vez de quebrar a linha
    w.setMinimumWidth(0); w.setMaximumWidth(16777215)
    w.setFixedWidth(max(360, min(560, v.sizeHint().width())))
    w.adjustSize()
    w.show()
    sys.exit(app.exec_())

main()
