#!/usr/bin/env python3
"""Janelas lado a lado como no macOS: o menu do botão verde e os ajustes de "Mesa e Dock ▸ Janelas".

O script do KWin (kwin/pomar-janelas) percebe o ponteiro parado sobre o botão verde e chama, por D-Bus,
br.pomar.Janelas.Mostrar(info em JSON). Este programa mostra o menu (no desenho do macOS Sequoia/Tahoe) e
responde com a ação escolhida ("" se fechou sem escolher); o KWin aplica a ação à janela do botão.
O serviço sobe sozinho na primeira chamada (ativação por D-Bus) e fica residente.

Uso:
  macbook-janelas --servico               serviço do menu (aberto pelo D-Bus)
  macbook-janelas --menu 'JSON'           mostra o menu uma vez e imprime a escolha (testes)
  macbook-janelas estado
  macbook-janelas arrastar sim|nao        arrastar até a borda da tela encaixa (metades e quartos)
  macbook-janelas barra sim|nao           arrastar até a barra de menus preenche a tela
  macbook-janelas margens sim|nao         janelas encaixadas têm margens
  macbook-janelas menu-verde sim|nao      menu ao parar o ponteiro sobre o botão verde
  macbook-janelas duplo-clique preencher|minimizar|nada
  macbook-janelas padrao
"""
import json
import os
import subprocess
import sys
import traceback

from PyQt5.QtCore import QEventLoop, QObject, QPoint, QRect, QRectF, QSize, QTimer, Q_CLASSINFO, Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPalette, QPen
from PyQt5.QtWidgets import QApplication, QWidget

__version__ = '1.0.0'
SERVICO = 'br.pomar.Janelas'
AZUL = QColor(10, 132, 255)

# ---------------------------------------------------------------- itens do menu
# (ação, nome, atalho). Os atalhos são os do MacBook: Control+Option no lugar do 🌐+Control do Mac.
METADES = [('esquerda', 'Metade Esquerda', '⌃⌥←'), ('direita', 'Metade Direita', '⌃⌥→'),
           ('cima', 'Metade Superior', '⌃⌥↑'), ('baixo', 'Metade Inferior', '⌃⌥↓')]
QUARTOS = [('sup-esq', 'Quarto Superior Esquerdo', ''), ('sup-dir', 'Quarto Superior Direito', ''),
           ('inf-esq', 'Quarto Inferior Esquerdo', ''), ('inf-dir', 'Quarto Inferior Direito', '')]
ORGANIZAR = [('preencher', 'Preencher', '⌃⌥F'), ('org-esq-dir', 'Esquerda e Direita', '⌃⌥⇧←'),
             ('org-cima-baixo', 'Superior e Inferior', '⌃⌥⇧↑'), ('org-quartos', 'Quartos', '')]
# regiões de cada ícone, em frações da tela: (x, y, largura, altura, principal?)
REGIOES = {
    'esquerda': [(0, 0, .5, 1, 1)], 'direita': [(.5, 0, .5, 1, 1)],
    'cima': [(0, 0, 1, .5, 1)], 'baixo': [(0, .5, 1, .5, 1)],
    'sup-esq': [(0, 0, .5, .5, 1)], 'sup-dir': [(.5, 0, .5, .5, 1)],
    'inf-esq': [(0, .5, .5, .5, 1)], 'inf-dir': [(.5, .5, .5, .5, 1)],
    'preencher': [(0, 0, 1, 1, 1)],
    'org-esq-dir': [(0, 0, .5, 1, 1), (.5, 0, .5, 1, 0)],
    'org-cima-baixo': [(0, 0, 1, .5, 1), (0, .5, 1, .5, 0)],
    'org-quartos': [(0, 0, .5, .5, 1), (.5, 0, .5, .5, 0), (0, .5, .5, .5, 0), (.5, .5, .5, .5, 0)],
}
MINIMO = {'org-esq-dir': 2, 'org-cima-baixo': 2, 'org-quartos': 3}   # janelas necessárias


def tema_escuro():
    try:          # a escolha do usuário (macbook-aparencia) manda; a paleta é o plano B
        with open(os.path.expanduser('~/.config/macbook-aparencia')) as f:
            return f.read().strip() == 'escuro'
    except OSError:
        return QApplication.palette().color(QPalette.Window).lightness() < 128


def cores():
    if tema_escuro():
        return {'fundo': QColor(40, 40, 42, 235), 'borda': QColor(255, 255, 255, 38), 'texto': QColor(255, 255, 255),
                'sub': QColor(255, 255, 255, 140), 'linha': QColor(255, 255, 255, 30), 'celula': QColor(255, 255, 255, 30),
                'tela': QColor(255, 255, 255, 150), 'cheio': QColor(255, 255, 255, 225),
                'fraco': QColor(255, 255, 255, 80), 'off': QColor(255, 255, 255, 70)}
    return {'fundo': QColor(246, 246, 246, 240), 'borda': QColor(0, 0, 0, 40), 'texto': QColor(24, 24, 26),
            'sub': QColor(0, 0, 0, 125), 'linha': QColor(0, 0, 0, 25), 'celula': QColor(0, 0, 0, 20),
            'tela': QColor(0, 0, 0, 120), 'cheio': QColor(60, 60, 64), 'fraco': QColor(0, 0, 0, 55),
            'off': QColor(0, 0, 0, 70)}


def nomes_telas(telas, qtelas=None):
    """Nome de cada tela do KWin (pela geometria), como no "Mover para …" do Mac."""
    qtelas = QGuiApplication.screens() if qtelas is None else qtelas
    r = []
    for i, t in enumerate(telas):
        g = QRect(t['x'], t['y'], t['width'], t['height'])
        nome = ''
        for q in qtelas:
            if q.geometry() == g:
                nome = ' '.join(x for x in (q.manufacturer().strip(), q.model().strip()) if x) or q.name()
                break
        r.append(nome or 'Tela %d' % (i + 1))
    return ['%s (%d)' % (n, i + 1) if r.count(n) > 1 else n for i, n in enumerate(r)]   # telas iguais: numera


class Item:
    def __init__(self, acao, nome, atalho='', tipo='texto', ativo=True, rect=None, marcado=False):
        self.acao, self.nome, self.atalho, self.tipo = acao, nome, atalho, tipo
        self.ativo, self.rect, self.marcado = ativo, rect or QRect(), marcado


class Menu(QWidget):
    """O menu do botão verde. `escolheu(ação)` ao clicar; `fechou` sempre que some."""
    escolheu = pyqtSignal(str)
    fechou = pyqtSignal()
    LARGURA, PAD, CELULA_W, CELULA_H, LINHA, TITULO = 268, 8, 60, 38, 24, 22

    def __init__(self, info, qtelas=None):
        super().__init__(None, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        self.setMouseTracking(True)
        self.info, self.escolha, self.sob, self._fora = info, '', None, 0
        self.fonte = QFont(self.font())
        self.fonte.setPixelSize(13)
        self.fonte_tit = QFont(self.fonte)
        self.fonte_tit.setPixelSize(11)
        self.fonte_tit.setWeight(QFont.DemiBold)
        self.itens, self.titulos, self.linhas = [], [], []
        self._montar(qtelas)
        self.vigia = QTimer(self, interval=100, timeout=self._vigiar)

    # ---------------------------------------------------------- montagem
    def _montar(self, qtelas):
        info = self.info
        n = int(info.get('janelas', 1))
        modo = info.get('modo', '')
        y = self.PAD
        x0 = self.PAD + (self.LARGURA - 2 * self.PAD - 4 * self.CELULA_W) // 2

        def grade(lista):
            nonlocal y
            for i, (a, nome, at) in enumerate(lista):
                r = QRect(x0 + i * self.CELULA_W, y, self.CELULA_W, self.CELULA_H)
                self.itens.append(Item(a, nome, at, 'icone', n >= MINIMO.get(a, 1), r, a == modo))
            y += self.CELULA_H

        def titulo(t):
            nonlocal y
            self.titulos.append([t, QRect(self.PAD + 8, y, self.LARGURA - 2 * self.PAD - 16, self.TITULO)])
            y += self.TITULO

        def texto(a, nome, at='', ativo=True):
            nonlocal y
            self.itens.append(Item(a, nome, at, 'texto', ativo, QRect(self.PAD, y, self.LARGURA - 2 * self.PAD, self.LINHA)))
            y += self.LINHA

        def separador():
            nonlocal y
            y += 5
            self.linhas.append(y)
            y += 6

        titulo('Mover e Redimensionar')
        grade(METADES)
        grade(QUARTOS)
        y += 2
        titulo('Preencher e Organizar')
        grade(ORGANIZAR)
        separador()
        texto('tela-cheia', 'Sair da Tela Cheia' if info.get('telaCheia') else 'Entrar em Tela Cheia', '⌃⌘F')
        texto('centralizar', 'Centralizar', '⌃⌥C')
        texto('retornar', 'Retornar ao Tamanho Anterior', '⌃⌥R', bool(info.get('voltar', True)))
        telas = info.get('telas') or []
        if len(telas) > 1:
            separador()
            nomes = nomes_telas(telas, qtelas)
            for i, nome in enumerate(nomes):
                if i != info.get('tela', 0):
                    texto('tela:%d' % i, 'Mover para %s' % nome)
        self.resize(self.LARGURA, y + self.PAD)

    def posicionar(self):
        """Logo abaixo do botão verde, alinhado ao começo dele, sem sair da tela."""
        b = self.info.get('botao') or {'x': 0, 'y': 0, 'width': 16, 'height': 16}
        p = QPoint(b['x'] - 14, b['y'] + b['height'] + 6)
        tela = QGuiApplication.screenAt(p) or QGuiApplication.primaryScreen()
        if tela:
            a = tela.availableGeometry()
            p.setX(max(a.left() + 4, min(p.x(), a.right() - self.width() - 4)))
            if p.y() + self.height() > a.bottom() - 4:      # sem espaço embaixo: acima do botão
                p.setY(max(a.top() + 4, b['y'] - self.height() - 6))
        self.move(p)
        return p

    # ---------------------------------------------------------- comportamento
    def abrir(self):
        self.posicionar()
        self.show()
        self.vigia.start()

    def item_em(self, pos):
        for it in self.itens:
            if it.rect.contains(pos):
                return it
        return None

    def _zona(self):
        """Menu + botão verde + o vão entre eles: sair daqui por um instante fecha o menu (como no Mac)."""
        b = self.info.get('botao') or {'x': 0, 'y': 0, 'width': 0, 'height': 0}
        rb = QRect(b['x'] - 6, b['y'] - 6, b['width'] + 12, b['height'] + 12)
        return [self.geometry().adjusted(-8, -8, 8, 8), rb, rb.united(QRect(self.geometry().topLeft(), QSize(rb.width(), 1)))]

    def _vigiar(self, pos=None):
        pos = QCursor.pos() if pos is None else pos
        if any(r.contains(pos) for r in self._zona()):
            self._fora = 0
        else:
            self._fora += self.vigia.interval()
            if self._fora >= 500:
                self.fechar('')

    def fechar(self, acao):
        self.escolha = acao
        self.vigia.stop()
        if self.isVisible():
            self.hide()          # o hideEvent emite "fechou"
        else:
            self.fechou.emit()

    def hideEvent(self, e):
        self.vigia.stop()
        self.fechou.emit()

    def mouseMoveEvent(self, e):
        it = self.item_em(e.pos())
        if it is not self.sob:
            self.sob = it
            self.update()

    def leaveEvent(self, e):
        self.sob = None
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.rect().contains(e.pos()):
            self.fechar('')
            return
        it = self.item_em(e.pos())
        if it and it.ativo:
            self.escolheu.emit(it.acao)
            self.fechar(it.acao)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.fechar('')

    # ---------------------------------------------------------- desenho
    def _icone(self, p, r, acao, c, realce):
        w, h = 30, 20
        tela = QRectF(r.center().x() - w / 2 + .5, r.center().y() - h / 2 + .5, w, h)
        p.setPen(QPen(QColor(255, 255, 255) if realce else c['tela'], 1.2))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(tela, 4, 4)
        dentro = tela.adjusted(2.5, 2.5, -2.5, -2.5)
        p.setPen(Qt.NoPen)
        for (fx, fy, fw, fh, principal) in REGIOES[acao]:
            q = QRectF(dentro.x() + fx * dentro.width(), dentro.y() + fy * dentro.height(),
                       fw * dentro.width(), fh * dentro.height()).adjusted(.75, .75, -.75, -.75)
            cor = QColor(255, 255, 255) if realce else c['cheio']
            if not principal:
                cor = QColor(255, 255, 255, 110) if realce else c['fraco']
            p.setBrush(cor)
            p.drawRoundedRect(q, 1.6, 1.6)

    def paintEvent(self, e):
        c = cores()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fundo = QPainterPath()
        fundo.addRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 10, 10)
        p.fillPath(fundo, c['fundo'])
        p.setPen(QPen(c['borda'], 1))
        p.drawPath(fundo)
        # títulos: o nome do ícone sob o ponteiro aparece no lugar do título da seção (com o atalho)
        icones = [it for it in self.itens if it.tipo == 'icone']
        for i, (t, r) in enumerate(self.titulos):
            sec = icones[:8] if i == 0 else icones[8:]
            sob = self.sob if self.sob in sec else None
            p.setFont(self.fonte_tit)
            p.setPen(c['texto'] if sob else c['sub'])
            p.drawText(r, Qt.AlignLeft | Qt.AlignVCenter, sob.nome if sob else t)
            if sob and sob.atalho:
                p.setPen(c['sub'])
                p.drawText(r, Qt.AlignRight | Qt.AlignVCenter, sob.atalho)
        for y in self.linhas:
            p.setPen(QPen(c['linha'], 1))
            p.drawLine(self.PAD + 6, y, self.width() - self.PAD - 6, y)
        for it in self.itens:
            realce = it is self.sob and it.ativo
            if it.tipo == 'icone':
                cel = QRectF(it.rect).adjusted(3, 2, -3, -2)
                if realce:
                    p.setPen(Qt.NoPen)
                    p.setBrush(AZUL)
                    p.drawRoundedRect(cel, 6, 6)
                elif it.marcado:
                    p.setPen(Qt.NoPen)
                    p.setBrush(c['celula'])
                    p.drawRoundedRect(cel, 6, 6)
                p.setOpacity(1 if it.ativo else .35)
                self._icone(p, it.rect, it.acao, c, realce)
                p.setOpacity(1)
            else:
                if realce:
                    p.setPen(Qt.NoPen)
                    p.setBrush(AZUL)
                    p.drawRoundedRect(QRectF(it.rect).adjusted(0, 0, 0, 0), 5, 5)
                p.setFont(self.fonte)
                p.setPen(QColor(255, 255, 255) if realce else (c['texto'] if it.ativo else c['off']))
                tr = it.rect.adjusted(10, 0, -10, 0)
                p.drawText(tr, Qt.AlignLeft | Qt.AlignVCenter, it.nome)
                if it.atalho:
                    p.setPen(QColor(255, 255, 255, 200) if realce else (c['sub'] if it.ativo else c['off']))
                    p.drawText(tr, Qt.AlignRight | Qt.AlignVCenter, it.atalho)
        p.end()


def mostrar(info, qtelas=None):
    """Mostra o menu e espera: devolve a ação escolhida ('' se fechou sem escolher)."""
    m = Menu(info, qtelas)
    laco = QEventLoop()
    m.fechou.connect(laco.quit)
    limite = QTimer(m, singleShot=True, interval=20000, timeout=lambda: m.fechar(''))  # o KWin espera até 25 s
    limite.start()
    m.abrir()
    _desfocar(m)
    laco.exec_()
    m.deleteLater()
    return m.escolha


def _desfocar(w):
    """Desfoque do KWin atrás do menu, como os menus do Mac (o mesmo jeito da Central e das Notificações)."""
    try:
        subprocess.Popen(['xprop', '-id', str(int(w.winId())), '-f', '_KDE_NET_WM_BLUR_BEHIND_REGION', '32c',
                          '-set', '_KDE_NET_WM_BLUR_BEHIND_REGION', '0'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


# ---------------------------------------------------------------- serviço D-Bus
try:
    from PyQt5.QtDBus import QDBusAbstractAdaptor, QDBusConnection
except ImportError:         # sem QtDBus: só os ajustes funcionam
    QDBusAbstractAdaptor = QObject
    QDBusConnection = None


class Servico(QDBusAbstractAdaptor):
    Q_CLASSINFO('D-Bus Interface', SERVICO)

    def __init__(self, pai):
        super().__init__(pai)
        self.aberto = False

    @pyqtSlot(result=str)
    def Ping(self):
        return 'ok'

    @pyqtSlot(str, result=str)
    def Mostrar(self, texto):
        if self.aberto:
            return ''
        try:
            info = json.loads(texto or '{}')
        except ValueError:
            return ''
        self.aberto = True
        try:
            r = mostrar(info)
            if os.environ.get('POMAR_JANELAS_DEPURAR'):
                print('Mostrar ->', repr(r), file=sys.stderr, flush=True)
            return r
        finally:
            self.aberto = False


# ---------------------------------------------------------------- ajustes (kwinrc)
SCRIPT = 'Script-pomar-janelas'
DUPLO = {'preencher': 'Maximize', 'minimizar': 'Minimize', 'nada': 'Nothing'}


def _rodar(args):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=10)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, ''


class Ajustes:
    """Lê e grava as opções no kwinrc. `rodar` é trocado nos testes."""

    def __init__(self, rodar=_rodar):
        self.rodar = rodar

    def ler(self, grupo, chave, padrao):
        _, v = self.rodar(['kreadconfig5', '--file', 'kwinrc', '--group', grupo, '--key', chave, '--default', padrao])
        return (v or '').strip() or padrao

    def gravar(self, grupo, chave, valor):
        self.rodar(['kwriteconfig5', '--file', 'kwinrc', '--group', grupo, '--key', chave, '--', valor])

    def estado(self):
        d = {v: k for k, v in DUPLO.items()}
        return {
            'arrastar': self.ler('Windows', 'ElectricBorderTiling', 'true'),
            'barra': self.ler('Windows', 'ElectricBorderMaximize', 'true'),
            'margens': self.ler(SCRIPT, 'Margens', 'true'),
            'menu-verde': self.ler(SCRIPT, 'MenuVerde', 'true'),
            'duplo-clique': d.get(self.ler('Windows', 'TitlebarDoubleClickCommand', 'Maximize'), 'preencher'),
        }

    def recarregar(self, script=False):
        """Aplica na hora: o KWin relê as opções; o script é recarregado se as opções dele mudaram."""
        if script:
            self.rodar(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.unloadScript', 'pomar-janelas'])
        self.rodar(['qdbus', 'org.kde.KWin', '/KWin', 'reconfigure'])
        if script:
            self.rodar(['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.start'])

    def definir(self, chave, valor):
        sim = {'sim': 'true', 'nao': 'false', 'não': 'false', 'true': 'true', 'false': 'false'}
        if chave == 'duplo-clique':
            if valor not in DUPLO:
                raise ValueError(valor)
            self.gravar('Windows', 'TitlebarDoubleClickCommand', DUPLO[valor])
            self.recarregar()
            return
        if valor not in sim:
            raise ValueError(valor)
        v = sim[valor]
        if chave == 'arrastar':
            self.gravar('Windows', 'ElectricBorderTiling', v)
        elif chave == 'barra':
            self.gravar('Windows', 'ElectricBorderMaximize', v)
        elif chave in ('margens', 'menu-verde'):
            self.gravar(SCRIPT, 'Margens' if chave == 'margens' else 'MenuVerde', v)
            self.recarregar(script=True)
            return
        else:
            raise KeyError(chave)
        self.recarregar()

    def padrao(self):
        self.gravar('Windows', 'ElectricBorderTiling', 'true')
        self.gravar('Windows', 'ElectricBorderMaximize', 'true')
        self.gravar('Windows', 'TitlebarDoubleClickCommand', 'Maximize')
        self.gravar(SCRIPT, 'Margens', 'true')
        self.gravar(SCRIPT, 'MenuVerde', 'true')
        self.recarregar(script=True)


def cli(args, ajustes=None, saida=sys.stdout):
    a = ajustes or Ajustes()
    cmd = args[0] if args else 'estado'
    try:
        if cmd == 'estado':
            for k, v in a.estado().items():
                print('%s=%s' % (k, v), file=saida)
        elif cmd == 'padrao':
            a.padrao()
        elif len(args) == 2:
            a.definir(cmd, args[1])
        else:
            raise KeyError(cmd)
    except (KeyError, ValueError):
        print('uso: macbook-janelas estado | arrastar|barra|margens|menu-verde sim|nao | '
              'duplo-clique preencher|minimizar|nada | padrao', file=sys.stderr)
        return 2
    return 0


def main():
    argv = sys.argv[1:]
    if argv and argv[0] not in ('--servico', '--menu'):
        return cli(argv)
    for k, v in (('XDG_CURRENT_DESKTOP', 'KDE'), ('KDE_FULL_SESSION', 'true'), ('KDE_SESSION_VERSION', '5')):
        os.environ.setdefault(k, v)
    sys.excepthook = lambda *e: traceback.print_exception(*e)
    app = QApplication(sys.argv[:1])
    app.setApplicationName('macbook-janelas')
    app.setQuitOnLastWindowClosed(False)
    if argv[0] == '--menu':
        print(mostrar(json.loads(argv[1] if len(argv) > 1 else '{}')))
        return 0
    if QDBusConnection is None:
        return 1
    alvo = QObject()
    Servico(alvo)
    s = QDBusConnection.sessionBus()
    s.registerObject('/Janelas', alvo)
    if not s.registerService(SERVICO):
        return 1
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
