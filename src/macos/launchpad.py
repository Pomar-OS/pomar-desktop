#!/usr/bin/env python3
"""Launchpad no estilo do macOS.

Grade de apps em tela cheia sobre a mesa desfocada, com:
- páginas que deslizam (dois dedos, roda do mouse, Cmd+←/→, pontos clicáveis);
- busca ao digitar, setas e Return;
- arrastar para reorganizar, inclusive para outra página pela borda (a ordem fica salva);
- pastas: soltar um app sobre outro cria a pasta com nome pela categoria; abrir, renomear, tirar apps;
- modo de edição: segurar um ícone ou a tecla Option faz os ícones tremerem; o X apaga os apps instalados
  depois (os que vieram com o sistema não têm X, como os apps da Apple);
- ponto azul nos apps novos até a primeira abertura; apps novos entram no fim;
- arrastar um app para a Dock.
Fica residente (oculto) para abrir na hora. Uso: macbook-launchpad [--residente | --restaurar]
"""
import json
import math
import os
import random
import re
import string
import subprocess
import sys
import time

try:
    import marca                      # comum/marca.py: nomes da marca ativa (Pomar, ou o pacote instalado)
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'comum'))
    import marca
from PyQt5.QtCore import (QEasingCurve, QEvent, QMimeData, QPointF, QProcess, QProcessEnvironment, QRectF, QSize, QSizeF,
                          QThread, QTimer, QUrl, QVariantAnimation, Qt, pyqtSignal)
from PyQt5.QtGui import QColor, QDrag, QFont, QFontMetrics, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtWidgets import QApplication, QLineEdit, QMessageBox, QWidget

try:                                     # Aparência ▸ Reduzir transparência (arquivos/estilo)
    from pomar_estilo import transparencia_reduzida
except ImportError:
    def transparencia_reduzida():
        return False

COLS, LINHAS, ICONE = 7, 5, 72
PCOLS, PLINHAS = 5, 3          # grade dentro de uma pasta aberta
POR_PAGINA = COLS * LINHAS
SERVIDOR = f'macbook-launchpad-{os.getuid()}'
CONFIG = os.path.join(os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')), 'macbook-launchpad.json')
PKCON = os.environ.get('MACBOOK_LAUNCHPAD_PKCON', 'pkcon')
DIRS = [d for d in os.environ.get('MACBOOK_LAUNCHPAD_DIRS', '').split(':') if d] or \
    [os.path.expanduser('~/.local/share/applications'), '/usr/local/share/applications',
     '/usr/share/applications', '/var/lib/snapd/desktop/applications']
OCULTOS = {'macbook-launchpad.desktop', 'macbook-sobre.desktop', 'macbook-forcar-encerrar.desktop',
           # técnicos ou duplicados: continuam instalados, só não aparecem aqui
           'byobu.desktop', 'htop.desktop', 'vim.desktop', 'info.desktop', 'display-im6.q16.desktop',
           'kvantummanager.desktop', 'plank.desktop', 'org.kde.dolphin.desktop', 'org.kde.plasma.emojier.desktop',
           'mpv.desktop', 'org.kde.kinfocenter.desktop', 'nm-connection-editor.desktop',
           'org.kde.kuserfeedback-console.desktop', 'org.kde.kded5.desktop', 'org.kde.ksysguard.desktop',
           'debian-xterm.desktop', 'debian-uxterm.desktop', 'yelp.desktop', 'gcr-prompter.desktop',
           'gcr-viewer.desktop', 'software-properties-drivers.desktop', 'qvidcap.desktop', 'qv4l2.desktop',
           'cmake-gui.desktop', 'org.kde.kmenuedit.desktop'}
# Primeira página, como a do Mac (os que existirem); o resto vem depois, e utilitários vão para "Outros"
PRIMEIRA = ['arquivos.desktop', 'macbook-loja.desktop', 'google-chrome.desktop', 'firefox.desktop',
            'firefox_firefox.desktop', 'youtube.desktop', 'macbook-musica.desktop', 'macbook-previa.desktop', 'macbook-fotos.desktop',
            'macbook-photobooth.desktop', 'vlc.desktop', 'libreoffice-writer.desktop',
            'libreoffice-calc.desktop', 'libreoffice-impress.desktop', 'macbook-editor.desktop', 'macbook-calculadora.desktop', 'macbook-notas.desktop', 'macbook-lembretes.desktop', 'macbook-calendario.desktop', 'macbook-relogio.desktop', 'macbook-tempo.desktop',
            'bitwarden.desktop', 'org.kde.konsole.desktop', 'systemsettings.desktop']
CATS_OUTROS = {'System', 'Settings', 'Utility', 'Monitor', 'Archiving', 'Compression', 'PackageManager'}
NOMES_PASTA = [({'Game'}, 'Jogos'), ({'Office', 'WordProcessor', 'Spreadsheet', 'Presentation'}, 'Produtividade'),
               ({'Graphics', 'Photography', '2DGraphics', '3DGraphics'}, 'Criatividade'),
               ({'AudioVideo', 'Audio', 'Video', 'Player', 'Music'}, 'Entretenimento'),
               ({'Development', 'IDE'}, 'Desenvolvedor'), ({'Education', 'Science', 'Math'}, 'Educação'),
               ({'Network', 'WebBrowser', 'Email', 'Chat', 'InstantMessaging'}, 'Internet'),
               (CATS_OUTROS, 'Utilitários')]
PROTEGIDOS = {'plasma-desktop', 'plasma-workspace', 'kwin-x11', 'sddm', 'plank', 'touchegg', 'keyd',
              'network-manager', 'plasma-discover', 'dolphin', 'konsole', 'systemsettings', 'sudo', 'openssh-server',
              'python3', 'python3-pyqt5', 'kio', 'packagekit', 'apt', 'dpkg', 'systemd', 'ubuntu-minimal',
              'google-chrome-stable', 'polkitd'}
AZUL = QColor('#0a84ff')


# ---------------------------------------------------------------- dados
def ler_desktop(caminho):
    d, dentro = {}, False
    try:
        for l in open(caminho, encoding='utf-8', errors='replace'):
            l = l.strip()
            if l.startswith('['):
                if dentro:
                    break
                dentro = (l == '[Desktop Entry]')
                continue
            if dentro and '=' in l and not l.startswith('#'):
                k, _, v = l.partition('=')
                d[k.strip()] = v.strip()
    except OSError:
        return None
    return d


def aplicativos():
    """{id do .desktop: app}, na ordem de precedência do XDG (o primeiro diretório vence)."""
    vistos, apps = set(), {}
    for base in DIRS:
        if not os.path.isdir(base):
            continue
        for raiz, _, arqs in os.walk(base):
            for a in sorted(arqs):
                if not a.endswith('.desktop'):
                    continue
                ident = os.path.relpath(os.path.join(raiz, a), base).replace('/', '-')
                if ident in vistos:
                    continue
                vistos.add(ident)
                if ident in OCULTOS:
                    continue
                d = ler_desktop(os.path.join(raiz, a))
                if not d or d.get('Type') != 'Application':
                    continue
                if d.get('NoDisplay') == 'true' or d.get('Hidden') == 'true':
                    continue
                so = d.get('OnlyShowIn', '')
                if so and 'KDE' not in so.split(';'):
                    continue
                if 'KDE' in d.get('NotShowIn', '').split(';'):
                    continue
                nome = d.get('Name[pt_BR]') or d.get('Name[pt]') or d.get('Name') or a[:-8]
                apps[ident] = {
                    'id': ident, 'nome': nome, 'icone': d.get('Icon', ''), 'arquivo': os.path.join(raiz, a),
                    'cats': [c for c in d.get('Categories', '').split(';') if c],
                    'busca': sem_acento(' '.join([nome, d.get('GenericName[pt_BR]', ''), d.get('GenericName', ''),
                                                  d.get('Keywords[pt_BR]', ''), d.get('Keywords', ''),
                                                  d.get('Comment[pt_BR]', ''), d.get('Name', '')]))}
    return apps


def sem_acento(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', (s or '').lower()) if unicodedata.category(c) != 'Mn')


def novo_id():
    return ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(8))


def chave(item):
    return item if isinstance(item, str) else 'pasta:' + item['id']


def nome_da_pasta(apps):
    """Nome automático, como no Mac: a categoria que os apps têm em comum."""
    conta = {}
    for a in apps:
        for cats, nome in NOMES_PASTA:
            if cats.intersection(a.get('cats', [])):
                conta[nome] = conta.get(nome, 0) + 1
                break
    if not conta:
        return 'Pasta'
    melhor = max(conta.values())
    return next(nome for _, nome in NOMES_PASTA if conta.get(nome) == melhor)


def cascata(paginas, por_pagina=POR_PAGINA):
    """Página cheia empurra o excedente para a próxima; páginas vazias somem (fica ao menos uma)."""
    out, sobra = [], []
    for p in paginas:
        p = sobra + list(p)
        sobra = p[por_pagina:]
        out.append(p[:por_pagina])
    while sobra:
        out.append(sobra[:por_pagina])
        sobra = sobra[por_pagina:]
    out = [p for p in out if p]
    return out or [[]]


def organizacao_padrao(apps):
    primeira = [i for i in PRIMEIRA if i in apps]
    resto = sorted((i for i in apps if i not in primeira), key=lambda i: sem_acento(apps[i]['nome']))
    outros = [i for i in resto if CATS_OUTROS.intersection(apps[i]['cats'])]
    soltos = [i for i in resto if i not in outros]
    itens = primeira + ([{'id': novo_id(), 'nome': 'Outros', 'apps': outros}] if len(outros) > 1 else outros) + soltos
    return {'versao': 1, 'paginas': cascata([itens]), 'novos': [], 'base': sorted(apps)}


# apps nossos que substituem outros: entram no lugar do antigo, sem ponto azul
SUBSTITUTOS = {'org.kde.okular.desktop': 'macbook-previa.desktop', 'org.kde.elisa.desktop': 'macbook-musica.desktop', 'org.kde.discover.desktop': 'macbook-loja.desktop',
               'org.kde.kamoso.desktop': 'macbook-photobooth.desktop',
               'org.kde.gwenview.desktop': 'macbook-previa.desktop'}


def sincronizar(org, apps):
    """Tira o que foi desinstalado, põe os apps novos no fim (com o ponto azul). Devolve True se mudou."""
    mudou = False
    presentes = set()
    ja = {a for p in org['paginas'] for it in p for a in ([it] if isinstance(it, str) else it['apps'])}

    def trocar(a):
        n = SUBSTITUTOS.get(a)
        return n if a not in apps and n in apps and n not in ja else a
    for p in org['paginas']:
        for k, it in enumerate(p):
            if isinstance(it, str):
                p[k] = trocar(it)
            else:
                it['apps'] = [trocar(a) for a in it['apps']]
        ja = {a for q in org['paginas'] for it in q for a in ([it] if isinstance(it, str) else it['apps'])}
    paginas = []
    for p in org['paginas']:
        nova = []
        for it in p:
            if isinstance(it, str):
                if it in apps:
                    nova.append(it)
                    presentes.add(it)
                else:
                    mudou = True
            else:
                dentro = [a for a in it['apps'] if a in apps]
                mudou |= len(dentro) != len(it['apps'])
                presentes.update(dentro)
                it['apps'] = dentro
                if len(dentro) > 1:
                    nova.append(it)
                elif dentro:
                    nova.append(dentro[0])
                    mudou = True
                else:
                    mudou = True
        paginas.append(nova)
    novos = sorted((i for i in apps if i not in presentes), key=lambda i: sem_acento(apps[i]['nome']))
    if novos:
        mudou = True
        paginas[-1:] = [paginas[-1] + novos] if paginas else [novos]
        org['novos'] = sorted(set(org.get('novos', [])) | set(novos))
    org['novos'] = [i for i in org.get('novos', []) if i in apps]
    org['paginas'] = cascata(paginas)
    return mudou


def carregar_org(apps):
    try:
        with open(CONFIG, encoding='utf-8') as f:
            org = json.load(f)
        if org.get('versao') == 1 and isinstance(org.get('paginas'), list):
            if sincronizar(org, apps):
                salvar_org(org)
            return org
    except (OSError, ValueError):
        pass
    org = organizacao_padrao(apps)
    salvar_org(org)
    return org


def salvar_org(org):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    tmp = CONFIG + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(org, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CONFIG)


def pacote_de(arquivo):
    r = subprocess.run(['dpkg', '-S', arquivo], capture_output=True, text=True)
    m = re.match(r'^([^:,\s]+)', r.stdout)
    return m.group(1) if r.returncode == 0 and m else ''


def simular_remocao(pacote):
    r = subprocess.run(['apt-get', '-s', 'remove', pacote], capture_output=True, text=True,
                       env={**os.environ, 'LANG': 'C', 'LC_ALL': 'C'})
    return re.findall(r'^Remv (\S+)', r.stdout, re.M)


def icone(nome):
    if nome and os.path.isabs(nome) and os.path.exists(nome):
        return QIcon(nome)
    return QIcon.fromTheme(nome, QIcon.fromTheme('application-x-executable'))


class Tarefa(QThread):
    pronto = pyqtSignal(object)

    def __init__(self, f, pai):
        super().__init__(pai)
        self.f = f

    def run(self):
        try:
            self.pronto.emit(self.f())
        except Exception as e:
            self.pronto.emit(e)


# ---------------------------------------------------------------- tela
class CampoBusca(QLineEdit):
    """Busca centralizada como no Launchpad. O Qt 5 esconde o placeholder de um campo centralizado enquanto ele tem
    o foco (e a Colheita abre com o foco na busca): aqui o "Buscar" é desenhado sempre que o campo está vazio."""

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.text() or not self.placeholderText() or not self.hasFocus():
            return               # sem foco o próprio Qt desenha o placeholder
        p = QPainter(self)
        p.setPen(QColor(255, 255, 255, 140))
        p.setFont(self.font())
        p.drawText(self.rect(), Qt.AlignCenter, self.placeholderText())
        p.end()


class Launchpad(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(marca.nome('launchpad'))
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.fundo = None
        self.apps, self.org = {}, {'paginas': [[]], 'novos': [], 'base': []}
        self.pagina, self.offset, self.sel = 0, 0.0, -1
        self.pixmaps = {}
        self.vis = {}                 # posição desenhada de cada item (anima rumo ao lugar certo)
        self.arrasto = None
        self.pressao = None
        self.editando = False
        self.por_option = False
        self.removiveis = set()
        self.removendo = {}           # id -> QProcess
        self.pasta = None             # pasta aberta (o próprio dict da organização)
        self.pasta_pagina = 0
        self.zoom = 1.0
        self.tarefas = []
        self.tempo0 = time.monotonic()
        self.acum = 0

        self.busca = CampoBusca(self)
        self.busca.setPlaceholderText('Buscar')
        self.busca.setFixedWidth(260)
        self.busca.setAlignment(Qt.AlignCenter)
        self.busca.setStyleSheet('QLineEdit{background:rgba(255,255,255,45);color:white;'
                                 'border:1px solid rgba(255,255,255,60);border-radius:8px;padding:4px 10px;font-size:13px;}')
        self.busca.textChanged.connect(self._buscou)
        self.busca.installEventFilter(self)

        self.titulo_pasta = QLineEdit(self)
        self.titulo_pasta.setAlignment(Qt.AlignCenter)
        self.titulo_pasta.setFrame(False)
        self.titulo_pasta.setStyleSheet('QLineEdit{background:transparent;color:white;font-size:26px;font-weight:600;'
                                        'border:none;} QLineEdit:focus{background:rgba(255,255,255,30);border-radius:8px;}')
        self.titulo_pasta.editingFinished.connect(self._renomeou_pasta)
        self.titulo_pasta.installEventFilter(self)
        self.titulo_pasta.hide()

        self.relogio = QTimer(self)        # anima posições, tremor e o arrastar até a borda
        self.relogio.setInterval(16)
        self.relogio.timeout.connect(self._quadro)
        self.anim_pagina = QVariantAnimation(self)
        self.anim_pagina.setDuration(300)
        self.anim_pagina.setEasingCurve(QEasingCurve.OutCubic)
        self.anim_pagina.valueChanged.connect(self._mover_offset)
        self.anim_abrir = QVariantAnimation(self)
        self.anim_abrir.setDuration(180)
        self.anim_abrir.setEasingCurve(QEasingCurve.OutCubic)
        self.anim_abrir.valueChanged.connect(self._abrindo)
        self.anim_abrir.finished.connect(self._fim_anim)
        self.fechando = False
        self.encaixe = QTimer(self)
        self.encaixe.setSingleShot(True)
        self.encaixe.setInterval(160)
        self.encaixe.timeout.connect(self._encaixar)
        self.segurar = QTimer(self)
        self.segurar.setSingleShot(True)
        self.segurar.setInterval(650)
        self.segurar.timeout.connect(lambda: self.entrar_edicao())

    # ---------------------------------------------------------- abrir e fechar
    def carregar(self):
        self.apps = aplicativos()
        self.org = carregar_org(self.apps)
        self.pixmaps = {k: v for k, v in self.pixmaps.items() if k in self.apps}

    def mostrar(self):
        if self.isVisible() and not self.fechando:
            self.ocultar()
            return
        tela = QApplication.screenAt(self.cursor().pos()) or QApplication.primaryScreen()
        g = tela.geometry()
        cap = tela.grabWindow(0)
        peq = cap.scaled(max(1, g.width() // 14), max(1, g.height() // 14), Qt.IgnoreAspectRatio,
                         Qt.SmoothTransformation)
        self.fundo = peq.scaled(g.width(), g.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.carregar()
        self.busca.blockSignals(True)
        self.busca.clear()
        self.busca.blockSignals(False)
        self.pasta, self.editando, self.arrasto, self.sel = None, False, None, -1
        self.titulo_pasta.hide()
        self.pagina, self.offset, self.vis = 0, 0.0, {}
        self.setGeometry(g)
        self.fechando = False
        self.setWindowOpacity(0.0)
        self.showFullScreen()
        self.raise_()
        self.activateWindow()
        self.busca.setFocus()
        self._posicionar_widgets()
        self.anim_abrir.stop()
        self.anim_abrir.setStartValue(0.0)
        self.anim_abrir.setEndValue(1.0)
        self.anim_abrir.start()
        self.relogio.start()

    def ocultar(self):
        if not self.isVisible() or self.fechando:
            return
        self._sair_edicao()
        self.fechando = True
        self.anim_abrir.stop()
        self.anim_abrir.setStartValue(self.windowOpacity())
        self.anim_abrir.setEndValue(0.0)
        self.anim_abrir.start()

    def _abrindo(self, v):
        self.setWindowOpacity(v)
        self.zoom = 1.06 - 0.06 * v
        self.update()

    def _fim_anim(self):
        if self.fechando:
            self.hide()
            self.relogio.stop()
            self.fechando = False
            self.fecha_pasta(animar=False)

    # ---------------------------------------------------------- geometria
    def _posicionar_widgets(self):
        self.busca.move((self.width() - self.busca.width()) // 2, 40)
        if self.pasta is not None:
            r = self.painel()
            self.titulo_pasta.setGeometry(int(r.center().x() - 220), int(r.top() - 58), 440, 44)

    def resizeEvent(self, e):
        self._posicionar_widgets()

    def medidas(self):
        W, H = self.width(), self.height()
        cw = min(170.0, (W - 120) / COLS)
        ch = min(150.0, (H - 190) / LINHAS)
        x0 = (W - COLS * cw) / 2
        y0 = 100 + max(0.0, (H - 190 - LINHAS * ch) / 2)
        return cw, ch, x0, y0

    def celula(self, p, i):
        cw, ch, x0, y0 = self.medidas()
        return QRectF(x0 + p * self.width() + (i % COLS) * cw - self.offset, y0 + (i // COLS) * ch, cw, ch)

    def painel(self):
        W, H = self.width(), self.height()
        cw, ch, _, _ = self.medidas()
        n = len(self.pasta['apps']) if self.pasta else 1
        linhas = max(1, min(PLINHAS, -(-n // PCOLS)))        # a altura acompanha o conteúdo, como no Mac
        w, h = PCOLS * cw + 40, linhas * ch + 50
        return QRectF((W - w) / 2, (H - h) / 2 + 20, w, h)

    def celula_pasta(self, i):
        r = self.painel()
        cw, ch, _, _ = self.medidas()
        i %= PCOLS * PLINHAS
        return QRectF(r.left() + 20 + (i % PCOLS) * cw, r.top() + 20 + (i // PCOLS) * ch, cw, ch)

    @staticmethod
    def rect_icone(cel):
        return QRectF(cel.center().x() - ICONE / 2, cel.top() + 12, ICONE, ICONE)

    def indice_em(self, pos, p=None):
        cw, ch, x0, y0 = self.medidas()
        p = self.pagina if p is None else p
        x = pos.x() + self.offset - p * self.width() - x0
        y = pos.y() - y0
        if x < 0 or y < 0 or x >= COLS * cw or y >= LINHAS * ch:
            return None
        return int(y // ch) * COLS + int(x // cw)

    # ---------------------------------------------------------- conteúdo exibido
    def buscando(self):
        return bool(self.busca.text().strip())

    def resultados(self):
        t = sem_acento(self.busca.text()).split()
        todos = []
        for p in self.org['paginas']:
            for it in p:
                todos += [it] if isinstance(it, str) else it['apps']
        return [i for i in todos if i in self.apps and all(w in self.apps[i]['busca'] for w in t)]

    def paginas_exibidas(self):
        if self.buscando():
            r = self.resultados()
            return [r[i:i + POR_PAGINA] for i in range(0, len(r), POR_PAGINA)] or [[]]
        pags = [list(p) for p in self.org['paginas']]
        a = self.arrasto
        if a and a['onde'] == 'grade':
            pags = [[x for x in p if chave(x) != a['chave']] for p in pags]
            if isinstance(a.get('alvo'), tuple):
                p, i = a['alvo']
                while len(pags) <= p:
                    pags.append([])
                pags[p].insert(min(i, len(pags[p])), None)   # o buraco onde o item vai cair
            pags = cascata(pags) if any(None in p for p in pags) else pags
            pags = [p for p in pags] or [[]]
        return pags

    def n_paginas(self):
        n = len(self.paginas_exibidas())
        if self.arrasto and self.arrasto['onde'] == 'grade':
            n = max(n, self.pagina + 1)
        return max(1, n)

    # ---------------------------------------------------------- pintura
    def pixmap(self, item, tam=ICONE):
        k = (chave(item) if isinstance(item, (str, dict)) else item, tam)
        if k not in self.pixmaps:
            dpr = self.devicePixelRatioF()
            app = self.apps.get(item) if isinstance(item, str) else None
            px = icone(app['icone'] if app else '').pixmap(QSize(tam, tam) * dpr)
            px.setDevicePixelRatio(dpr)
            self.pixmaps[k] = px
        return self.pixmaps[k]

    def _pinta_pasta(self, p, r, pasta, destaque=False):
        caminho = QPainterPath()
        caminho.addRoundedRect(r, r.width() * 0.23, r.width() * 0.23)
        p.fillPath(caminho, QColor(255, 255, 255, 95 if destaque else 60))
        m = r.width() * 0.12
        t = (r.width() - 2 * m) / 3
        for k, ident in enumerate(pasta['apps'][:9]):
            q = QRectF(r.left() + m + (k % 3) * t + t * 0.08, r.top() + m + (k // 3) * t + t * 0.08, t * 0.84, t * 0.84)
            p.drawPixmap(q.toRect(), self.pixmap(ident))

    def _pinta_item(self, p, item, cel, alpha=1.0, escala=1.0, tremer=False, sel=False, alvo=False):
        ri = self.rect_icone(cel)
        if sel:
            caminho = QPainterPath()
            caminho.addRoundedRect(cel.adjusted(8, 2, -8, -2), 16, 16)
            p.fillPath(caminho, QColor(255, 255, 255, 45))
        p.save()
        p.setOpacity(alpha)
        c = ri.center()
        p.translate(c)
        if tremer:
            fase = (hash(chave(item)) % 100) / 100 * math.tau
            p.rotate(2.0 * math.sin((time.monotonic() - self.tempo0) * 15 + fase))
        p.scale(escala, escala)
        p.translate(-c)
        if isinstance(item, dict):
            self._pinta_pasta(p, ri, item, destaque=alvo)
            nome = item['nome']
        else:
            if alvo:   # vai virar pasta: a moldura cresce em volta do app
                caminho = QPainterPath()
                g = ri.adjusted(-10, -10, 10, 10)
                caminho.addRoundedRect(g, 22, 22)
                p.fillPath(caminho, QColor(255, 255, 255, 80))
            p.drawPixmap(ri.toRect(), self.pixmap(item))
            nome = self.apps.get(item, {}).get('nome', item)
            if item in self.removendo:
                p.fillRect(ri, QColor(0, 0, 0, 120))
        p.restore()
        # nome, com sombra; ponto azul nos apps novos
        p.save()
        p.setOpacity(alpha)
        f = QFont(self.font())
        f.setPixelSize(12)
        p.setFont(f)
        fm = QFontMetrics(f)
        novo = isinstance(item, str) and item in self.org.get('novos', [])
        largura = cel.width() - 16 - (12 if novo else 0)
        texto = fm.elidedText(nome, Qt.ElideRight, int(largura))
        tw = fm.horizontalAdvance(texto)
        x = cel.center().x() - tw / 2 + (6 if novo else 0)
        y = ri.bottom() + 8 + fm.ascent()
        if novo:
            p.setPen(Qt.NoPen)
            p.setBrush(AZUL)
            p.drawEllipse(QPointF(x - 9, y - fm.ascent() / 2 + 1), 3.5, 3.5)
        p.setPen(QColor(0, 0, 0, 110))
        p.drawText(QPointF(x, y + 1), texto)
        p.setPen(Qt.white)
        p.drawText(QPointF(x, y), texto)
        p.restore()
        # X do modo de edição
        if tremer and isinstance(item, str) and item in self.removiveis and item not in self.removendo:
            b = self.rect_x(ri)
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(70, 70, 72, 235))
            p.drawEllipse(b)
            p.setPen(QPen(Qt.white, 2))
            m = b.width() * 0.32
            p.drawLine(QPointF(b.left() + m, b.top() + m), QPointF(b.right() - m, b.bottom() - m))
            p.drawLine(QPointF(b.right() - m, b.top() + m), QPointF(b.left() + m, b.bottom() - m))
            p.restore()

    @staticmethod
    def rect_x(ri):
        return QRectF(ri.left() - 6, ri.top() - 6, 22, 22)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if transparencia_reduzida():     # sem vidro: fundo liso, como o Launchpad com Reduzir transparência
            p.fillRect(self.rect(), QColor(38, 38, 42))
        elif self.fundo:
            p.drawPixmap(self.rect(), self.fundo)
        p.fillRect(self.rect(), QColor(0, 0, 0, 135))
        if self.zoom != 1.0:
            c = QPointF(self.width() / 2, self.height() / 2)
            p.translate(c)
            p.scale(self.zoom, self.zoom)
            p.translate(-c)
        pags = self.paginas_exibidas()
        a = self.arrasto
        alvo_pasta = a.get('pasta_alvo') if a and a.get('modo') == 'pasta' else None   # chave do item-alvo
        primeira = max(0, int(self.offset // self.width()))
        for pi in range(primeira, min(len(pags), primeira + 2)):
            for i, item in enumerate(pags[pi]):
                if item is None:
                    continue
                cel = self.celula(pi, i)
                k = chave(item)
                destino = cel.topLeft()
                atual = self.vis.get(k)
                if atual is None or self.offset_animando():
                    atual = destino
                self.vis[k] = atual
                cel_v = QRectF(atual, cel.size())
                sel = (self.sel == i and pi == self.pagina)
                self._pinta_item(p, item, cel_v, alpha=0.12 if self.pasta is not None else 1.0,
                                 tremer=self.editando, sel=sel, alvo=(alvo_pasta == k))
        self._pinta_pontos(p, len(pags) if not (a and a['onde'] == 'grade') else self.n_paginas())
        if self.pasta is not None:
            self._pinta_painel(p)
        if a and a.get('ativo'):
            cw, ch, _, _ = self.medidas()
            cel = QRectF(a['pos'] - a['pega'], QSizeF(cw, ch))
            self._pinta_item(p, a['item'], cel, alpha=0.9, escala=1.12)

    def offset_animando(self):
        return self.anim_pagina.state() == QVariantAnimation.Running or self.encaixe.isActive()

    def rect_pontos(self, n):
        y = self.height() - 48
        larg = 18
        x0 = self.width() / 2 - n * larg / 2
        return [QRectF(x0 + k * larg, y, larg, 18) for k in range(n)]

    def _pinta_pontos(self, p, n):
        if n <= 1:
            return
        atual = round(self.offset / max(1, self.width()))
        p.save()
        p.setPen(Qt.NoPen)
        for k, r in enumerate(self.rect_pontos(n)):
            p.setBrush(QColor(255, 255, 255, 235 if k == atual else 90))
            p.drawEllipse(r.center(), 4, 4)
        p.restore()

    def _pinta_painel(self, p):
        p.save()
        p.fillRect(self.rect(), QColor(0, 0, 0, 90))
        r = self.painel()
        caminho = QPainterPath()
        caminho.addRoundedRect(r, 28, 28)
        if transparencia_reduzida():
            p.fillPath(caminho, QColor(58, 58, 62))
        elif self.fundo:        # vidro: o fundo desfocado por baixo, sem a grade aparecendo
            p.save()
            p.setClipPath(caminho)
            p.resetTransform()
            p.drawPixmap(self.rect(), self.fundo)
            p.fillRect(self.rect(), QColor(0, 0, 0, 120))
            p.restore()
        p.fillPath(caminho, QColor(255, 255, 255, 38))
        apps = list(self.pasta['apps'])
        a = self.arrasto
        if a and a['onde'] == 'pasta':
            apps = [x for x in apps if x != a['chave']]
            if a.get('alvo') is not None:
                apps.insert(min(a['alvo'], len(apps)), None)
        n = PCOLS * PLINHAS
        ini = self.pasta_pagina * n
        for i, item in enumerate(apps[ini:ini + n]):
            if item is None:
                continue
            self._pinta_item(p, item, self.celula_pasta(i), tremer=self.editando)
        paginas = max(1, -(-len(self.pasta['apps']) // n))
        if paginas > 1:
            p.setPen(Qt.NoPen)
            for k in range(paginas):
                p.setBrush(QColor(255, 255, 255, 235 if k == self.pasta_pagina else 90))
                p.drawEllipse(QPointF(r.center().x() + (k - (paginas - 1) / 2) * 18, r.bottom() - 14), 4, 4)
        p.restore()

    def _quadro(self):
        """Um quadro de animação: itens deslizam até o lugar, a borda troca de página no arraste."""
        if not self.isVisible():
            return
        mexeu = self.editando or (self.arrasto is not None)
        pags = self.paginas_exibidas()
        for pi, pg in enumerate(pags):
            for i, item in enumerate(pg):
                if item is None:
                    continue
                k = chave(item)
                destino = self.celula(pi, i).topLeft()
                atual = self.vis.get(k, destino)
                d = destino - atual
                if abs(d.x()) + abs(d.y()) > 0.5:
                    self.vis[k] = atual + d * 0.28
                    mexeu = True
                else:
                    self.vis[k] = destino
        a = self.arrasto
        if a and a.get('ativo') and a['onde'] == 'grade' and not self.buscando():
            borda = 46
            x = a['pos'].x()
            lado = -1 if x < borda else 1 if x > self.width() - borda else 0
            if lado:
                a.setdefault('borda_desde', time.monotonic())
                if time.monotonic() - a['borda_desde'] > 0.55:
                    a['borda_desde'] = time.monotonic()
                    nova = self.pagina + lado
                    if 0 <= nova <= len(self.org['paginas']):
                        self.ir_pagina(nova)
                        self._atualizar_alvo()
            else:
                a.pop('borda_desde', None)
            pend = a.get('pendente')
            if pend and time.monotonic() - pend[1] > 0.22:
                a['alvo'] = pend[0]
                a.pop('pendente', None)
                mexeu = True
            if a.get('pasta_desde') and time.monotonic() - a['pasta_desde'] > 0.4 and a.get('modo') != 'pasta':
                a['modo'] = 'pasta'
                a['pasta_alvo'] = a['candidata']
                mexeu = True
        if mexeu:
            self.update()

    # ---------------------------------------------------------- páginas
    def ir_pagina(self, n, animar=True):
        n = max(0, min(self.n_paginas() - 1 if not self.arrasto else len(self.org['paginas']), n))
        self.pagina = n
        self.sel = -1 if not self.buscando() else self.sel
        alvo = float(n * self.width())
        if not animar or not self.isVisible():
            self.offset = alvo
            self.update()
            return
        self.anim_pagina.stop()
        self.anim_pagina.setStartValue(float(self.offset))
        self.anim_pagina.setEndValue(alvo)
        self.anim_pagina.start()

    def _mover_offset(self, v):
        self.offset = float(v)
        self.update()

    def _encaixar(self):
        w = max(1, self.width())
        ini = getattr(self, 'gesto_ini', self.pagina)
        frac = self.offset / w - ini
        n = round(self.offset / w) if abs(frac) > 1 else ini + (1 if frac > 0.15 else -1 if frac < -0.15 else 0)
        self.ir_pagina(n)

    # ---------------------------------------------------------- busca
    def _buscou(self, _t):
        self.pagina, self.offset = 0, 0.0
        self.sel = 0 if self.buscando() else -1
        self.vis = {}
        if self.editando:
            self._sair_edicao()
        self.update()

    # ---------------------------------------------------------- abrir apps e pastas
    def abrir(self, ident):
        app = self.apps.get(ident)
        if not app:
            return
        if ident in self.org.get('novos', []):
            self.org['novos'].remove(ident)
            salvar_org(self.org)
        self.ocultar()
        self.lancar(app)

    def lancar(self, app):
        # Pelo KIO: o app ganha um escopo próprio no systemd e não depende do Launchpad continuar aberto
        QProcess.startDetached('kioclient5', ['exec', app['arquivo']])

    def abre_pasta(self, pasta):
        self.pasta = pasta
        self.pasta_pagina = 0
        self.titulo_pasta.setText(pasta['nome'])
        self._posicionar_widgets()
        self.titulo_pasta.show()
        self.update()

    def fecha_pasta(self, animar=True):
        if self.pasta is None:
            return
        f = self.pasta
        self.pasta = None
        self.titulo_pasta.hide()
        self.busca.setFocus()
        self._dissolver(f)
        self.update()

    def _dissolver(self, f):
        """Pasta com um app só vira o app; vazia some (como no Mac)."""
        for p in self.org['paginas']:
            for i, it in enumerate(p):
                if it is f:
                    if len(f['apps']) == 1:
                        p[i] = f['apps'][0]
                    elif not f['apps']:
                        p.pop(i)
                    self.org['paginas'] = cascata(self.org['paginas'])
                    salvar_org(self.org)
                    return

    def _renomeou_pasta(self):
        if self.pasta is not None:
            nome = self.titulo_pasta.text().strip() or self.pasta['nome']
            self.titulo_pasta.setText(nome)
            if nome != self.pasta['nome']:
                self.pasta['nome'] = nome
                salvar_org(self.org)
            self.setFocus()

    # ---------------------------------------------------------- modo de edição
    def entrar_edicao(self, por_option=False):
        if self.buscando() or self.editando:
            return
        self.editando = True
        self.por_option = por_option
        self._calcular_removiveis()
        self.update()

    def _sair_edicao(self):
        self.editando = False
        self.por_option = False
        self.update()

    def _calcular_removiveis(self):
        base = set(self.org.get('base', []))
        nossos = ('/usr/local/', os.path.expanduser('~/'))   # apps do projeto e atalhos do usuário não têm X
        candidatos = [i for i in self.apps if i not in base and not self.apps[i]['arquivo'].startswith(nossos)]

        def calc():
            r = set()
            for i in candidatos:
                pac = pacote_de(self.apps[i]['arquivo'])
                if pac and pac not in PROTEGIDOS:
                    self.apps[i]['pacote'] = pac
                    r.add(i)
            return r

        def fim(r):
            if not isinstance(r, Exception):
                self.removiveis = r
                self.update()
        self.em_segundo_plano(calc, fim)

    def em_segundo_plano(self, f, fim):
        t = Tarefa(f, self)
        self.tarefas.append(t)
        t.pronto.connect(lambda r: (self.tarefas.remove(t) if t in self.tarefas else None, fim(r)))
        t.start()

    def apagar(self, ident):
        app = self.apps[ident]
        pac = app.get('pacote') or pacote_de(app['arquivo'])
        lista = simular_remocao(pac) if pac else []
        if not pac or PROTEGIDOS.intersection(lista) or len(lista) > 15:
            self.avisar(f'“{app["nome"]}” faz parte do sistema e não pode ser apagado.')
            return
        outros = [x for x in lista if x != pac]
        texto = marca.texto('O app será removido {deste:computador}.') + (f' Também serão removidos: {", ".join(outros)}.' if outros else '')
        if not self.confirmar(f'Tem certeza de que deseja apagar “{app["nome"]}”?', texto):
            return
        pr = QProcess(self)
        amb = QProcessEnvironment.systemEnvironment()
        amb.insert('LANG', 'C')
        pr.setProcessEnvironment(amb)
        pr.finished.connect(lambda c, s: self._apagado(ident, c == 0 and s == QProcess.NormalExit))
        self.removendo[ident] = pr
        pr.start(PKCON, ['remove', '--noninteractive', '--plain', pac])
        self.update()

    def _apagado(self, ident, ok):
        pr = self.removendo.pop(ident, None)
        if pr:
            pr.deleteLater()
        self.removiveis.discard(ident) if ok else None
        self.carregar()
        self.vis = {}
        self.update()

    def confirmar(self, titulo, texto):
        caixa = QMessageBox(QMessageBox.Warning, marca.nome('launchpad'), titulo, QMessageBox.Cancel, self)
        caixa.setInformativeText(texto)
        sim = caixa.addButton('Apagar', QMessageBox.DestructiveRole)
        caixa.setDefaultButton(QMessageBox.Cancel)
        caixa.exec()
        return caixa.clickedButton() is sim

    def avisar(self, texto):
        QMessageBox.information(self, marca.nome('launchpad'), texto)

    # ---------------------------------------------------------- mouse
    def item_sob(self, pos):
        """('grade', página, índice, item) ou ('pasta', índice, item) ou None."""
        if self.pasta is not None:
            if not self.painel().contains(pos):
                return None
            n = PCOLS * PLINHAS
            for i, item in enumerate(self.pasta['apps'][self.pasta_pagina * n:(self.pasta_pagina + 1) * n]):
                if self.celula_pasta(i).contains(pos):
                    return ('pasta', self.pasta_pagina * n + i, item)
            return None
        i = self.indice_em(pos)
        pags = self.paginas_exibidas()
        if i is not None and self.pagina < len(pags) and i < len(pags[self.pagina]):
            item = pags[self.pagina][i]
            if item is not None and self.celula(self.pagina, i).adjusted(10, 0, -10, 0).contains(pos):
                return ('grade', self.pagina, i, item)
        return None

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        pos = QPointF(e.pos())
        for k, r in enumerate(self.rect_pontos(self.n_paginas())):
            if self.n_paginas() > 1 and r.adjusted(-2, -6, 2, 6).contains(pos) and self.pasta is None:
                self.ir_pagina(k)
                return
        alvo = self.item_sob(pos)
        if alvo is None:
            self.pressao = {'vazio': True}
            return
        item = alvo[-1]
        if self.editando and isinstance(item, str) and item in self.removiveis:
            cel = self.celula(alvo[1], alvo[2]) if alvo[0] == 'grade' else self.celula_pasta(alvo[1])
            if self.rect_x(self.rect_icone(cel)).adjusted(-4, -4, 4, 4).contains(pos):
                self.pressao = None
                self.apagar(item)
                return
        cel = self.celula(alvo[1], alvo[2]) if alvo[0] == 'grade' else self.celula_pasta(alvo[1])
        self.pressao = {'alvo': alvo, 'inicio': pos, 'pega': pos - cel.topLeft()}
        if not self.editando and not self.buscando():
            self.segurar.start()

    def mouseMoveEvent(self, e):
        pos = QPointF(e.pos())
        pr = self.pressao
        if self.arrasto:
            self.arrasto['pos'] = pos
            if e.buttons() & Qt.LeftButton:
                self._arrastando(pos)
            return
        if pr and pr.get('alvo') and e.buttons() & Qt.LeftButton:
            if (pos - pr['inicio']).manhattanLength() >= QApplication.startDragDistance() * 2:
                self.segurar.stop()
                self._comecar_arrasto(pr, pos)
            return
        # sem botão: seleção acompanha o mouse só na busca
        if self.buscando():
            alvo = self.item_sob(pos)
            if alvo and alvo[0] == 'grade' and alvo[2] != self.sel:
                self.sel = alvo[2]
                self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.segurar.stop()
        if self.arrasto:
            self._soltar(QPointF(e.pos()))
            return
        pr, self.pressao = self.pressao, None
        if not pr:
            return
        if pr.get('vazio'):
            # Clique fora: fecha a pasta, sai da edição, ou fecha o Launchpad (como no Mac)
            if self.pasta is not None:
                self.fecha_pasta()
            elif self.editando:
                self._sair_edicao()
            elif not self.busca.geometry().contains(e.pos()):
                self.ocultar()
            return
        item = pr['alvo'][-1]
        if isinstance(item, dict):
            self.abre_pasta(item)
        elif not self.editando:
            self.abrir(item)

    def wheelEvent(self, e):
        if self.pasta is not None:
            d = e.angleDelta().y() or e.angleDelta().x()
            n = max(0, -(-len(self.pasta['apps']) // (PCOLS * PLINHAS)) - 1)
            self.pasta_pagina = max(0, min(n, self.pasta_pagina + (1 if d < 0 else -1)))
            self.update()
            return
        d = e.angleDelta()
        if abs(d.x()) > abs(d.y()):     # dois dedos de lado: a página acompanha e depois encaixa
            if not self.encaixe.isActive():
                self.gesto_ini = self.pagina
            self.anim_pagina.stop()
            fim = (self.n_paginas() - 1) * self.width()
            self.offset = max(-60.0, min(fim + 60.0, self.offset - d.x() * 1.2))
            self.pagina = max(0, min(self.n_paginas() - 1, round(self.offset / max(1, self.width()))))
            self.encaixe.start()
            self.update()
        else:                            # roda do mouse: uma página por passo
            self.acum = getattr(self, 'acum', 0) + d.y()
            if abs(self.acum) >= 120:
                self.ir_pagina(self.pagina + (-1 if self.acum > 0 else 1))
                self.acum = 0

    # ---------------------------------------------------------- arrastar
    def _comecar_arrasto(self, pr, pos):
        alvo = pr['alvo']
        item = alvo[-1]
        if self.buscando():                  # na busca só dá para levar à Dock
            if isinstance(item, str):
                self._arrastar_para_dock(item)
            self.pressao = None
            return
        self.arrasto = {'item': item, 'chave': chave(item), 'onde': alvo[0], 'pos': pos, 'pega': pr['pega'],
                        'ativo': True, 'alvo': (alvo[1], alvo[2]) if alvo[0] == 'grade' else alvo[1],
                        'modo': 'inserir'}   # o espaço vazio fica onde o ícone estava
        self.pressao = None
        if not self.editando:
            self.entrar_edicao()
        self._arrastando(pos)

    def _arrastando(self, pos):
        a = self.arrasto
        # Perto da Dock: vira um arrastar do sistema, para soltar nela
        if pos.y() > self.height() - 26 and isinstance(a['item'], str):
            item = a['item']
            self.arrasto = None
            self._arrastar_para_dock(item)
            return
        if a['onde'] == 'pasta':
            if not self.painel().adjusted(-30, -30, 30, 30).contains(pos):
                # saiu da pasta: o app vai para a grade principal
                self.pasta['apps'].remove(a['item'])
                f = self.pasta
                self.pasta = None
                self.titulo_pasta.hide()
                self._dissolver(f)
                a['onde'] = 'grade'
                self.vis = {}
            else:
                n = PCOLS * PLINHAS
                r = self.painel()
                cw, ch, _, _ = self.medidas()
                c = int((pos.x() - r.left() - 20) // cw)
                l = int((pos.y() - r.top() - 20) // ch)
                c, l = max(0, min(PCOLS - 1, c)), max(0, min(PLINHAS - 1, l))
                a['alvo'] = self.pasta_pagina * n + l * PCOLS + c
                self.update()
                return
        self._atualizar_alvo()
        self.update()

    def _atualizar_alvo(self):
        """No centro de um ícone: vira pasta depois de um instante. Na borda: os outros abrem espaço."""
        a = self.arrasto
        if not a or a['onde'] != 'grade':
            return
        pos = a['pos']
        sem = [[x for x in p if chave(x) != a['chave']] for p in self.org['paginas']]
        while len(sem) <= self.pagina:
            sem.append([])
        exibida = self.paginas_exibidas()
        disp = exibida[self.pagina] if self.pagina < len(exibida) else []
        i = self.indice_em(pos)
        if i is None:
            a['pasta_desde'] = None
            return
        if i < len(disp) and disp[i] is not None and isinstance(a['item'], str):
            centro = self.rect_icone(self.celula(self.pagina, i)).center()
            if abs(pos.x() - centro.x()) < ICONE * 0.38 and abs(pos.y() - centro.y()) < ICONE * 0.38:
                k = chave(disp[i])
                a.pop('pendente', None)
                if a.get('candidata') != k:
                    a['candidata'] = k
                    a['pasta_desde'] = time.monotonic()
                    if a.get('modo') == 'pasta':
                        a['modo'] = 'inserir'
                return
            if a.get('modo') == 'pasta':
                return    # ainda saindo do ícone-alvo: não mexe no espaço
        if i < len(disp) and disp[i] is None:
            a.pop('pendente', None)
            return        # em cima do próprio espaço vazio
        a['candidata'] = None
        a['pasta_desde'] = None
        a['modo'] = 'inserir'
        novo = (self.pagina, min(i, len(sem[self.pagina])))
        if novo != a['alvo'] and a.get('pendente', (None,))[0] != novo:
            a['pendente'] = (novo, time.monotonic())    # só abre espaço depois de um instante parado

    def _soltar(self, pos):
        a, self.arrasto = self.arrasto, None
        if a['onde'] == 'pasta' and self.pasta is not None:
            apps = [x for x in self.pasta['apps'] if x != a['chave']]
            apps.insert(min(a['alvo'] if a['alvo'] is not None else len(apps), len(apps)), a['item'])
            self.pasta['apps'] = apps
            salvar_org(self.org)
            self.update()
            return
        pags = [[x for x in p if chave(x) != a['chave']] for p in self.org['paginas']]
        local = next(((pi, ii) for pi, pg in enumerate(pags) for ii, x in enumerate(pg) if chave(x) == a.get('pasta_alvo')),
                     None) if a.get('modo') == 'pasta' else None
        if local:
            p, i = local
            alvo = pags[p][i]
            if isinstance(alvo, dict):
                alvo['apps'].append(a['item'])
            else:
                nome = nome_da_pasta([self.apps.get(alvo, {}), self.apps.get(a['item'], {})])
                pags[p][i] = {'id': novo_id(), 'nome': nome, 'apps': [alvo, a['item']]}
            self.org['paginas'] = cascata(pags)
            salvar_org(self.org)
            self.vis = {}
            if isinstance(alvo, str):
                self.abre_pasta(pags[p][i])       # como no Mac: a pasta nova abre com o nome em destaque
                self.titulo_pasta.setFocus()
                self.titulo_pasta.selectAll()
            self.update()
            return
        if a.get('pendente'):
            a['alvo'] = a['pendente'][0]
        if not isinstance(a.get('alvo'), tuple):
            a['alvo'] = (self.pagina, len(pags[self.pagina]) if self.pagina < len(pags) else 0)
        p, i = a['alvo']
        while len(pags) <= p:
            pags.append([])
        pags[p].insert(min(i, len(pags[p])), a['item'])
        self.org['paginas'] = cascata(pags)
        salvar_org(self.org)
        self.pagina = min(self.pagina, len(self.org['paginas']) - 1)
        self.update()

    def _arrastar_para_dock(self, ident):
        app = self.apps[ident]
        m = QMimeData()
        m.setUrls([QUrl.fromLocalFile(app['arquivo'])])
        d = QDrag(self)
        d.setMimeData(m)
        d.setPixmap(self.pixmap(ident))
        d.setHotSpot(d.pixmap().rect().center() / max(1.0, self.devicePixelRatioF()))
        self.hide()
        self.relogio.stop()
        self.editando = False
        d.exec_(Qt.CopyAction | Qt.LinkAction, Qt.CopyAction)

    # ---------------------------------------------------------- teclado
    def eventFilter(self, obj, e):
        if e.type() == QEvent.KeyPress and obj is self.busca:
            if self.tecla(e):
                return True
        if e.type() == QEvent.KeyPress and obj is self.titulo_pasta and e.key() == Qt.Key_Escape:
            self.titulo_pasta.setText(self.pasta['nome'] if self.pasta else '')
            self.setFocus()
            return True
        if e.type() == QEvent.KeyRelease and e.key() == Qt.Key_Alt and not e.isAutoRepeat() and self.por_option:
            self._sair_edicao()
        return super().eventFilter(obj, e)

    def keyPressEvent(self, e):
        if not self.tecla(e):
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if e.key() == Qt.Key_Alt and not e.isAutoRepeat() and self.por_option:
            self._sair_edicao()

    def tecla(self, e):
        k, mod = e.key(), e.modifiers()
        if k == Qt.Key_Escape:
            if self.arrasto:
                self.arrasto = None
            elif self.pasta is not None:
                self.fecha_pasta()
            elif self.busca.text():
                self.busca.clear()
            elif self.editando:
                self._sair_edicao()
            else:
                self.ocultar()
            return True
        if k == Qt.Key_Alt and not e.isAutoRepeat():
            self.entrar_edicao(por_option=True)
            return True
        pags = self.paginas_exibidas()
        atual = pags[self.pagina] if self.pagina < len(pags) else []
        if k in (Qt.Key_Return, Qt.Key_Enter):
            i = self.sel if self.sel >= 0 else (0 if self.buscando() else -1)
            if 0 <= i < len(atual):
                it = atual[i]
                self.abre_pasta(it) if isinstance(it, dict) else self.abrir(it)
            return True
        if mod & Qt.ControlModifier and k in (Qt.Key_Left, Qt.Key_Right):
            self.ir_pagina(self.pagina + (1 if k == Qt.Key_Right else -1))
            return True
        if k in (Qt.Key_PageDown, Qt.Key_PageUp):
            self.ir_pagina(self.pagina + (1 if k == Qt.Key_PageDown else -1))
            return True
        if k in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down) and self.pasta is None:
            if self.sel < 0:
                self.sel = 0
            else:
                passo = {Qt.Key_Left: -1, Qt.Key_Right: 1, Qt.Key_Up: -COLS, Qt.Key_Down: COLS}[k]
                novo = self.sel + passo
                linha = (self.sel // COLS) * COLS
                if k == Qt.Key_Right and (novo >= len(atual) or novo % COLS == 0) and self.pagina + 1 < len(pags):
                    self.ir_pagina(self.pagina + 1)          # passa para a próxima página, mesma linha
                    self.sel = min(linha, len(pags[self.pagina]) - 1)
                elif k == Qt.Key_Left and self.sel % COLS == 0 and self.pagina > 0:
                    self.ir_pagina(self.pagina - 1)
                    self.sel = min(linha + COLS - 1, len(pags[self.pagina]) - 1)
                elif 0 <= novo < len(atual):
                    self.sel = novo
            self.update()
            return True
        return False


def main():
    if '--restaurar' in sys.argv:          # "restaurar a organização padrão", como o ResetLaunchPad do Mac
        try:
            os.remove(CONFIG)
        except OSError:
            pass
        print(marca.texto('Organização {do:launchpad} restaurada.'))
        return
    residente = '--residente' in sys.argv
    s = QLocalSocket()
    s.connectToServer(SERVIDOR)
    if s.waitForConnected(300):
        if not residente:
            s.write(b'mostrar')
            s.flush()
            s.waitForBytesWritten(300)
        return
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # o Kvantum ignora a cor branca do texto sobre o fundo escuro
    app.setQuitOnLastWindowClosed(False)
    app.setDesktopFileName('macbook-launchpad')
    lp = Launchpad()
    QLocalServer.removeServer(SERVIDOR)
    srv = QLocalServer()
    srv.listen(SERVIDOR)

    def nova():
        c = srv.nextPendingConnection()
        c.readyRead.connect(lambda: (c.readAll(), lp.mostrar()))
    srv.newConnection.connect(nova)
    if not residente:
        QTimer.singleShot(0, lp.mostrar)
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
