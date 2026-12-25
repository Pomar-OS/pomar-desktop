#!/usr/bin/env python3
"""Emoji e Símbolos, como no macOS (⌃⌘Espaço).

- Popover junto do ponteiro (no X11 não há como saber onde está o cursor de texto de qualquer app):
  campo Buscar (nomes e palavras-chave em português e inglês), grade de emoji com "Usados Frequentemente"
  primeiro e as categorias na barra de baixo. Segurar o clique num emoji com tons de pele abre os tons.
  ← → ↑ ↓ andam, Enter insere, Esc fecha; digitar vai para a busca. Fecha depois de inserir.
- O botão do canto superior direito abre o Visualizador de Caracteres: barra lateral com as categorias
  (Emoji, Setas, Pontuação, Símbolos de Moeda, Matemáticos, Letras do Tipo Latino, Pictogramas, Técnicos,
  Sinais/Símbolos Padrão, Marcadores/Estrelas), prévia grande com nome e ponto de código, Favoritos e
  caracteres relacionados. Duplo clique insere e a janela continua aberta, como no Mac.
- Inserir: o app que tinha o foco volta a recebê-lo e o caractere entra por colar: o texto vai para a Área de
  Transferência marcado para o Klipper ignorar, o app recebe Ctrl+V (terminais: Ctrl+Shift+V) e o conteúdo
  anterior volta logo depois. (O `xdotool type` não serve: não digita emoji fora do plano básico e o Chrome
  ignora as teclas remapeadas.)
Dados: emoji.json, gerado dos arquivos oficiais do Unicode (CLDR 46 e emoji-test 15.1) por gerar_dados.py.
Estado (recentes, favoritos, tons escolhidos): ~/.config/macbook-emoji/estado.json.
Residente (oculto, abre na hora): macbook-emoji --residente. Comandos: macbook-emoji [--visualizador].
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

from PyQt5.QtCore import QEvent, QMimeData, QObject, pyqtSlot, QPoint, QPointF, QProcess, QRect, QRectF, QSize, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QCursor, QFont, QFontMetrics, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtWidgets import QApplication, QLineEdit, QScrollArea, QWidget

__version__ = '1.0.0'
AQUI = Path(__file__).resolve().parent
AZUL = QColor(10, 132, 255)
FONTE_EMOJI = 'Noto Color Emoji'
TONS = '\U0001F3FB\U0001F3FC\U0001F3FD\U0001F3FE\U0001F3FF'

# Categorias de emoji (índice = grupo no emoji.json), na ordem do macOS; a primeira é a dos usados
CATEGORIAS = [('recentes', 'Usados Frequentemente'), ('pessoas', 'Carinhas e Pessoas'),
              ('animais', 'Animais e Natureza'), ('comida', 'Comidas e Bebidas'), ('atividades', 'Atividades'),
              ('viagens', 'Viagens e Lugares'), ('objetos', 'Objetos'), ('simbolos', 'Símbolos'),
              ('bandeiras', 'Bandeiras')]
# Barra lateral do Visualizador de Caracteres: (chave, nome, glifo)
LATERAL = [('recentes', 'Usados Frequentemente', '🕘'), ('favoritos', 'Favoritos', '★'), ('emoji', 'Emoji', '☺'),
           ('setas', 'Setas', '→'), ('pontuacao', 'Pontuação', '“'), ('moeda', 'Símbolos de Moeda', '$'),
           ('matematica', 'Símbolos Matemáticos', '√'), ('latino', 'Letras do Tipo Latino', 'Á'),
           ('pictogramas', 'Pictogramas', '☂'), ('tecnicos', 'Símbolos Técnicos', '⌘'),
           ('sinais', 'Sinais/Símbolos Padrão', '©'), ('marcadores', 'Marcadores/Estrelas', '•')]
# Os "Usados Frequentemente" de quem ainda não usou nenhum (os do Mac novo)
INICIAIS = ['👍', '❤️', '😂', '🥰', '😊', '🙏', '😭', '😍', '🔥', '😘', '✨', '😁', '🎉', '👏', '😅', '🤔', '😢', '✅']
MAX_RECENTES = 36
TERMINAIS = {'konsole', 'yakuake', 'xterm', 'uxterm', 'gnome-terminal', 'gnome-terminal-server', 'kitty',
             'alacritty', 'terminator', 'tilix', 'xfce4-terminal', 'urxvt', 'rxvt', 'st', 'wezterm', 'foot',
             'qterminal', 'macbook-terminal', 'lxterminal', 'mate-terminal', 'cool-retro-term', 'guake', 'tilda', 'sakura'}


def sem_acento(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')


def caminho_dados():
    for p in (os.environ.get('MACBOOK_EMOJI_DADOS'), AQUI / 'emoji.json', '/usr/local/share/pomar/emoji/emoji.json'):
        if p and Path(p).is_file():
            return Path(p)
    return AQUI / 'emoji.json'


def pasta_estado():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'macbook-emoji'


def ponto_codigo(texto):
    return ' '.join(f'U+{ord(c):04X}' for c in texto)


def utf8(texto):
    return ' '.join(f'{b:02X}' for b in texto.encode('utf-8'))


# ---------------------------------------------------------------- dados
class Item:
    """Um caractere: emoji (com grupo, subgrupo e tons) ou símbolo (com a categoria do Visualizador)."""
    __slots__ = ('c', 'pt', 'en', 'busca', 'tons', 'grupo', 'sub', 'cat', 'emoji', '_pal')

    def __init__(self, c, pt, en, busca, tons=None, grupo=-1, sub=-1, cat='', emoji=True):
        self.c, self.pt, self.en, self.busca, self.tons = c, pt, en, busca, tons or []
        self.grupo, self.sub, self.cat, self.emoji = grupo, sub, cat, emoji
        self._pal = None

    def nome(self):
        return self.pt or self.en

    def palavras(self):
        """As palavras de busca (já sem acento), para casar pelo começo."""
        if self._pal is None:
            self._pal = set(re.split(r'[|\s:,()\-]+', self.busca)) - {''}
        return self._pal

    def __repr__(self):
        return f'Item({self.c!r})'


class Dados:
    def __init__(self, arq=None):
        d = json.loads(Path(arq or caminho_dados()).read_text(encoding='utf-8'))
        self.versao = d.get('versao', '')
        self.emoji = [Item(x[0], x[3], x[4], x[5], x[6] if len(x) > 6 else None, x[1], x[2])
                      for x in d['emoji']]
        self._simb_bruto = d.get('simbolos', {})
        self._simbolos = None
        self.por_char = {}
        for e in self.emoji:
            self.por_char[e.c] = e
            self.por_char.setdefault(e.c.replace('\uFE0F', ''), e)
            for t in e.tons:
                self.por_char.setdefault(t, e)

    def grupo(self, g):
        return [e for e in self.emoji if e.grupo == g]

    @property
    def simbolos(self):
        """{categoria: [Item]} (montado na primeira vez: o popover não precisa)."""
        if self._simbolos is None:
            self._simbolos = {}
            for cat, lista in self._simb_bruto.items():
                self._simbolos[cat] = [Item(c, pt, en, b, cat=cat, emoji=False) for c, pt, en, b in lista]
                for it in self._simbolos[cat]:
                    self.por_char.setdefault(it.c, it)
        return self._simbolos

    def item(self, c):
        """O Item de um caractere (um emoji com tom devolve o emoji base); desconhecido vira um Item avulso."""
        if c in self.por_char:
            return self.por_char[c]
        self.simbolos
        if c in self.por_char:
            return self.por_char[c]
        base = c
        for t in TONS:
            base = base.replace(t, '')
        if base in self.por_char:
            return self.por_char[base]
        nome = unicodedata.name(c, '') if len(c) == 1 else ''
        return Item(c, '', nome, sem_acento(nome), emoji=False)

    def buscar(self, texto, simbolos=False, limite=400):
        """Busca em português e inglês, sem acento; todas as palavras precisam casar (pelo começo)."""
        q = sem_acento(texto).strip()
        if not q:
            return []
        termos = q.split()
        fontes = list(self.emoji)
        if simbolos:
            for lista in self.simbolos.values():
                fontes += lista
        r = []
        for i, it in enumerate(fontes):
            if it.c == q or it.c == texto.strip():
                r.append((-1, i, it))
                continue
            pal = it.palavras()
            nota = 3
            for t in termos:
                if t in pal:
                    continue
                if any(p.startswith(t) for p in pal):
                    nota = 4
                elif len(t) >= 3 and t in it.busca:
                    nota = 5
                else:
                    nota = None
                    break
            if nota is None:
                continue
            for n in (sem_acento(it.pt), sem_acento(it.en)):
                if not n:
                    continue
                if n == q:
                    nota = 0
                    break
                if n.startswith(q):
                    nota = min(nota, 1)
                pn = re.split(r'[\s:,()\-]+', n)
                if all(any(p.startswith(t) for p in pn) for t in termos):
                    nota = min(nota, 2)
            r.append((nota, i, it))
        r.sort(key=lambda x: (x[0], x[1]))
        vistos, saida = set(), []
        for _, _, it in r:
            if it.c not in vistos:
                vistos.add(it.c)
                saida.append(it)
        return saida[:limite]

    def relacionados(self, it, n=18):
        """Caracteres parecidos: o mesmo subgrupo (emoji) ou nomes com palavras em comum (símbolos)."""
        if it.emoji and it.sub >= 0:
            return [e for e in self.emoji if e.sub == it.sub and e is not it][:n]
        comuns = {'with', 'and', 'of', 'the', 'sign', 'symbol', 'letter', 'small', 'capital', 'latin', 'mark'}
        alvo = set(it.en.lower().split()) - comuns
        if not alvo:
            return []
        cands = []
        for cat, lista in self.simbolos.items():
            for o in lista:
                if o is it:
                    continue
                k = len(alvo & set(o.en.lower().split()))
                if k:
                    cands.append((-k, cat != it.cat, o))
        cands.sort(key=lambda x: (x[0], x[1]))
        return [o for _, _, o in cands[:n]]


class Estado:
    """Recentes, contagem de usos, favoritos e o tom de pele escolhido para cada emoji."""

    def __init__(self, pasta=None):
        self.arq = Path(pasta or pasta_estado()) / 'estado.json'
        try:
            d = json.loads(self.arq.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            d = {}
        self.recentes = list(d.get('recentes', []))
        self.usos = dict(d.get('usos', {}))
        self.favoritos = list(d.get('favoritos', []))
        self.tons = dict(d.get('tons', {}))

    def salvar(self):
        try:
            self.arq.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.arq.with_suffix('.tmp')
            tmp.write_text(json.dumps({'recentes': self.recentes, 'usos': self.usos, 'favoritos': self.favoritos,
                                       'tons': self.tons}, ensure_ascii=False), encoding='utf-8')
            tmp.replace(self.arq)
        except OSError:
            pass

    def usar(self, c, base=None):
        """Registra um uso: vai para o começo dos recentes; o tom fica lembrado para o emoji base."""
        if c in self.recentes:
            self.recentes.remove(c)
        if base and base != c:
            # o mesmo emoji em outro tom sai da lista (fica só o tom usado por último)
            self.recentes = [r for r in self.recentes if self._base(r) != base]
        self.recentes.insert(0, c)
        del self.recentes[MAX_RECENTES:]
        self.usos[c] = self.usos.get(c, 0) + 1
        if base:
            if base == c:
                self.tons.pop(base, None)
            else:
                self.tons[base] = c
        self.salvar()

    @staticmethod
    def _base(c):
        for t in TONS:
            c = c.replace(t, '')
        return c

    def usados(self, n=18):
        """Usados Frequentemente: o mais recente primeiro; sem histórico, os iniciais do Mac."""
        r = list(self.recentes[:n])
        if len(r) < n and not self.recentes:
            r += [c for c in INICIAIS if c not in r][:n - len(r)]
        return r

    def favorito(self, c):
        return c in self.favoritos

    def alternar_favorito(self, c):
        if c in self.favoritos:
            self.favoritos.remove(c)
        else:
            self.favoritos.append(c)
        self.salvar()
        return c in self.favoritos


# ---------------------------------------------------------------- inserir no app que tinha o foco
def _sai(args, t=3):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=t)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, ''


class Insersor:
    """Monta e roda os passos da inserção. Os testes trocam `executar` (e a Área de Transferência)."""

    def __init__(self, executar=None, area=None, atraso_restaurar=900):
        self.executar = executar or _sai
        self.area = area
        self.atraso_restaurar = atraso_restaurar
        self._guardado = None

    def classe(self, wid):
        if not wid:
            return ''
        _, s = self.executar(['xprop', '-id', str(wid), 'WM_CLASS'])
        m = re.findall(r'"([^"]*)"', s)
        return (m[-1] if m else '').lower()

    @staticmethod
    def plano(texto, wid, classe):
        """Passos: listas são comandos; ('copiar', texto) e ('restaurar',) mexem na Área de Transferência."""
        passos = []
        if wid:
            passos.append(['xdotool', 'windowactivate', '--sync', str(wid)])
        terminal = classe in TERMINAIS or classe.endswith('terminal')
        # Sempre por colar: o `xdotool type` não digita emoji fora do plano básico (nem no Kate) e o Chrome
        # ignora as teclas que ele remapeia (→, é...). A Área de Transferência volta logo depois.
        passos.append(('copiar', texto))
        passos.append(['xdotool', 'key', '--clearmodifiers', 'ctrl+shift+v' if terminal else 'ctrl+v'])
        passos.append(('restaurar',))
        return passos

    def inserir(self, texto, wid):
        passos = self.plano(texto, wid, self.classe(wid))
        for p in passos:
            if isinstance(p, tuple) and p[0] == 'copiar':
                self._copiar(p[1])
            elif isinstance(p, tuple) and p[0] == 'restaurar':
                QTimer.singleShot(self.atraso_restaurar, self._restaurar)
            else:
                self.executar(p)
        return passos

    def _copiar(self, texto):
        area = self.area or QApplication.clipboard()
        ant = area.mimeData()
        guardado = None
        if ant is not None and ant.formats():
            guardado = QMimeData()
            for f in ant.formats():
                guardado.setData(f, ant.data(f))
        self._guardado = guardado
        m = QMimeData()
        m.setText(texto)
        m.setData('x-kde-passwordManagerHint', b'secret')   # o Klipper não guarda no histórico
        area.setMimeData(m)

    def _restaurar(self):
        area = self.area or QApplication.clipboard()
        if self._guardado is not None:
            area.setMimeData(self._guardado)
        else:
            area.clear()
        self._guardado = None


# ---------------------------------------------------------------- X11: janela ativa e posição
def janela_ativa(executar=_sai):
    rc, s = executar(['xdotool', 'getactivewindow'])
    s = s.strip()
    return int(s) if rc == 0 and s.isdigit() else 0


def geometria(wid, executar=_sai):
    if not wid:
        return None
    rc, s = executar(['xdotool', 'getwindowgeometry', '--shell', str(wid)])
    d = dict(l.split('=', 1) for l in s.splitlines() if '=' in l)
    try:
        return QRect(int(d['X']), int(d['Y']), int(d['WIDTH']), int(d['HEIGHT']))
    except (KeyError, ValueError):
        return None


def posicao_popover(tam, ponteiro, janela, tela):
    """Onde abrir: logo abaixo do ponteiro se ele está na janela ativa; senão, no alto e ao centro dela."""
    w, h = tam.width(), tam.height()
    if janela is None or janela.contains(ponteiro):
        x, y = ponteiro.x() - 28, ponteiro.y() + 16
        if y + h > tela.bottom():
            # sem espaço embaixo: acima do ponteiro, ou encostado no pé da tela
            y = ponteiro.y() - h - 10 if ponteiro.y() - h - 10 >= tela.top() + 30 else tela.bottom() - h - 4
    else:
        x, y = janela.center().x() - w // 2, janela.top() + 90
    x = max(tela.left() + 4, min(x, tela.right() - w - 4))
    y = max(tela.top() + 30, min(y, tela.bottom() - h - 4))
    return QPoint(x, y)


# ---------------------------------------------------------------- desenho
def tema_escuro():
    try:
        with open(os.path.expanduser('~/.config/macbook-aparencia')) as f:
            return f.read().strip() == 'escuro'
    except OSError:
        return QApplication.palette().color(QPalette.Window).lightness() < 128


def cores():
    if tema_escuro():
        return {'fundo': QColor(40, 40, 42, 225), 'janela': QColor(36, 36, 38), 'lateral': QColor(46, 46, 48),
                'texto': QColor(255, 255, 255), 'sub': QColor(255, 255, 255, 140), 'hover': QColor(255, 255, 255, 30),
                'campo': QColor(255, 255, 255, 22), 'borda': QColor(255, 255, 255, 30),
                'linha': QColor(255, 255, 255, 25), 'icone': QColor(255, 255, 255, 150), 'cartao': QColor(255, 255, 255, 14)}
    return {'fundo': QColor(246, 246, 248, 228), 'janela': QColor(255, 255, 255), 'lateral': QColor(236, 236, 238),
            'texto': QColor(20, 20, 22), 'sub': QColor(0, 0, 0, 125), 'hover': QColor(0, 0, 0, 22),
            'campo': QColor(0, 0, 0, 14), 'borda': QColor(0, 0, 0, 28), 'linha': QColor(0, 0, 0, 22),
            'icone': QColor(0, 0, 0, 120), 'cartao': QColor(0, 0, 0, 10)}


_CACHE = {}


def glifo(texto, tam, emoji=True, cor=None):
    """Pixmap de um caractere (emoji colorido pela Noto Color Emoji; símbolo na cor do texto), com cache."""
    dpr = QApplication.instance().devicePixelRatio() if QApplication.instance() else 1
    chave = (texto, tam, emoji, cor.rgba() if cor else 0, dpr)
    px = _CACHE.get(chave)
    if px is None:
        lado = int(tam * 1.3 * dpr)
        px = QPixmap(lado, lado)
        px.setDevicePixelRatio(dpr)
        px.fill(Qt.transparent)
        p = QPainter(px)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        f = QFont(FONTE_EMOJI) if emoji else QFont()
        f.setPixelSize(tam)
        p.setFont(f)
        p.setPen(cor or QColor(0, 0, 0))
        p.drawText(QRectF(0, 0, lado / dpr, lado / dpr), Qt.AlignCenter, texto)
        p.end()
        if len(_CACHE) > 6000:
            _CACHE.clear()
        _CACHE[chave] = px
    return px


def desenhar_glifo(p, ret, texto, tam, emoji=True, cor=None):
    px = glifo(texto, tam, emoji, cor)
    lado = px.width() / px.devicePixelRatio()
    p.drawPixmap(QPointF(ret.center().x() - lado / 2, ret.center().y() - lado / 2), px)


def simbolo(p, nome, ret, cor, espessura=1.6):
    """Ícones de linha (no estilo dos SF Symbols) desenhados aqui, numa caixa de 24×24 ajustada a `ret`."""
    p.save()
    p.translate(ret.x(), ret.y())
    p.scale(ret.width() / 24, ret.height() / 24)
    lapis = QPen(cor, espessura, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(lapis)
    p.setBrush(Qt.NoBrush)
    if nome == 'recentes':          # relógio
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawLine(QPointF(12, 7.5), QPointF(12, 12)); p.drawLine(QPointF(12, 12), QPointF(15.2, 14))
    elif nome == 'pessoas':         # carinha
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawArc(QRectF(8, 9, 8, 7), -20 * 16, -140 * 16)
        p.setBrush(cor); p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(9.4, 10), 1.1, 1.3); p.drawEllipse(QPointF(14.6, 10), 1.1, 1.3)
    elif nome == 'animais':         # urso
        p.drawEllipse(QRectF(5, 6.5, 14, 13))
        p.drawEllipse(QRectF(3.5, 3.8, 5, 5)); p.drawEllipse(QRectF(15.5, 3.8, 5, 5))
        p.drawEllipse(QRectF(9.3, 13, 5.4, 4))
        p.setBrush(cor); p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(9.6, 11.2), 0.9, 1.0); p.drawEllipse(QPointF(14.4, 11.2), 0.9, 1.0)
        p.drawEllipse(QPointF(12, 14.2), 1.0, 0.7)
    elif nome == 'comida':          # xícara
        cam = QPainterPath()
        cam.moveTo(4.5, 9); cam.lineTo(16.5, 9); cam.lineTo(15.5, 17); cam.cubicTo(15.2, 19, 14, 20, 12, 20)
        cam.lineTo(9, 20); cam.cubicTo(7, 20, 5.8, 19, 5.5, 17); cam.closeSubpath()
        p.drawPath(cam)
        p.drawArc(QRectF(13.5, 10.5, 6, 5.5), -90 * 16, 180 * 16)
        p.drawLine(QPointF(8, 3.5), QPointF(8, 6)); p.drawLine(QPointF(12, 3.5), QPointF(12, 6))
    elif nome == 'atividades':      # bola
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawArc(QRectF(-4, 6, 13, 13), -50 * 16, 100 * 16)
        p.drawArc(QRectF(15, 5, 13, 13), 130 * 16, 100 * 16)
        p.drawLine(QPointF(12, 3.5), QPointF(12, 20.5))
    elif nome == 'viagens':         # carro
        cam = QPainterPath()
        cam.moveTo(3.5, 16.5); cam.lineTo(3.5, 12.5); cam.lineTo(6, 7.5); cam.cubicTo(6.4, 6.7, 7, 6.5, 8, 6.5)
        cam.lineTo(16, 6.5); cam.cubicTo(17, 6.5, 17.6, 6.7, 18, 7.5); cam.lineTo(20.5, 12.5); cam.lineTo(20.5, 16.5)
        cam.closeSubpath()
        p.drawPath(cam)
        p.drawLine(QPointF(4, 12.2), QPointF(20, 12.2))
        p.drawLine(QPointF(5.5, 16.5), QPointF(5.5, 19)); p.drawLine(QPointF(18.5, 16.5), QPointF(18.5, 19))
        p.setBrush(cor); p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(7.2, 14.4), 1.1, 1.1); p.drawEllipse(QPointF(16.8, 14.4), 1.1, 1.1)
    elif nome == 'objetos':         # lâmpada
        cam = QPainterPath()
        cam.moveTo(9.3, 16.5); cam.cubicTo(9.3, 13.5, 6, 12.5, 6, 9); cam.cubicTo(6, 5.6, 8.7, 3, 12, 3)
        cam.cubicTo(15.3, 3, 18, 5.6, 18, 9); cam.cubicTo(18, 12.5, 14.7, 13.5, 14.7, 16.5); cam.closeSubpath()
        p.drawPath(cam)
        p.drawLine(QPointF(9.5, 19), QPointF(14.5, 19)); p.drawLine(QPointF(10.5, 21.3), QPointF(13.5, 21.3))
    elif nome == 'simbolos':        # coração e nota
        cam = QPainterPath()
        cam.moveTo(9, 19); cam.cubicTo(2, 14, 2.5, 8.5, 5.5, 7.5); cam.cubicTo(7.2, 7, 8.4, 7.8, 9, 9)
        cam.cubicTo(9.6, 7.8, 10.8, 7, 12.5, 7.5); cam.cubicTo(15.5, 8.5, 16, 14, 9, 19)
        p.drawPath(cam)
        p.drawLine(QPointF(19.5, 4), QPointF(19.5, 13)); p.drawLine(QPointF(19.5, 4), QPointF(22, 5.2))
        p.setBrush(cor); p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(17.9, 13.3), 1.8, 1.4)
    elif nome == 'bandeiras':       # bandeira
        p.drawLine(QPointF(5.5, 3.5), QPointF(5.5, 21))
        cam = QPainterPath()
        cam.moveTo(5.5, 4.5); cam.cubicTo(9, 2.5, 12, 6.5, 15.5, 5); cam.cubicTo(17, 4.4, 18.5, 4.4, 19.5, 4.6)
        cam.lineTo(19.5, 13); cam.cubicTo(16, 12.4, 13, 15.5, 9, 13.6); cam.cubicTo(7.6, 13, 6.5, 13, 5.5, 13.4)
        p.drawPath(cam)
    elif nome == 'lupa':
        p.drawEllipse(QRectF(4, 4, 12, 12))
        p.drawLine(QPointF(14.5, 14.5), QPointF(20, 20))
    elif nome == 'expandir':        # janela com a barra lateral (abre o Visualizador de Caracteres)
        p.drawRoundedRect(QRectF(3, 5, 18, 14), 3, 3)
        p.drawLine(QPointF(9, 5.5), QPointF(9, 18.5))
    elif nome == 'x':
        p.drawLine(QPointF(8, 8), QPointF(16, 16)); p.drawLine(QPointF(16, 8), QPointF(8, 16))
    p.restore()


def desfocar_fundo(w):
    """Vidro do KWin por trás da janela (propriedade X11 do efeito Desfoque)."""
    if QApplication.platformName() == 'xcb' and shutil.which('xprop'):
        QProcess.startDetached('xprop', ['-id', str(int(w.winId())), '-f', '_KDE_NET_WM_BLUR_BEHIND_REGION',
                                         '32c', '-set', '_KDE_NET_WM_BLUR_BEHIND_REGION', '0'])


# ---------------------------------------------------------------- campo de busca
class Busca(QLineEdit):
    """Campo arredondado com a lupa, no estilo do Mac. As setas, Enter e Esc vão para quem estiver ouvindo."""
    tecla = pyqtSignal(object)

    def __init__(self, pai=None, texto='Buscar'):
        super().__init__(pai)
        self.setPlaceholderText(texto)
        self.setFrame(False)
        self.setTextMargins(24, 0, 22, 0)
        self.setFixedHeight(28)
        self.setAttribute(Qt.WA_MacShowFocusRect, False)
        self._atualizar_cor()

    def _atualizar_cor(self):
        c = cores()
        self.setStyleSheet(f'QLineEdit {{ background: transparent; color: {c["texto"].name()}; font-size: 13px; }}')
        pal = self.palette()
        pal.setColor(QPalette.PlaceholderText, c['sub'])
        self.setPalette(pal)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape, Qt.Key_PageUp,
                       Qt.Key_PageDown) or (e.key() in (Qt.Key_Left, Qt.Key_Right) and not self.text()):
            self.tecla.emit(e)
            return
        super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(Qt.NoPen)
        p.setBrush(c['campo'])
        p.drawRoundedRect(r, 7, 7)
        if self.hasFocus():
            p.setPen(QPen(QColor(AZUL.red(), AZUL.green(), AZUL.blue(), 110), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 7, 7)
        simbolo(p, 'lupa', QRectF(6, (self.height() - 15) / 2, 15, 15), c['sub'], 1.8)
        if self.text():
            x = self.width() - 20
            p.setPen(Qt.NoPen)
            p.setBrush(c['sub'])
            p.drawEllipse(QRectF(x, (self.height() - 14) / 2, 14, 14))
            simbolo(p, 'x', QRectF(x + 2, (self.height() - 14) / 2 + 2, 10, 10), c['janela'], 2.2)
        p.end()
        super().paintEvent(e)

    def mousePressEvent(self, e):
        if self.text() and e.pos().x() > self.width() - 24:
            self.clear()
            return
        super().mousePressEvent(e)


# ---------------------------------------------------------------- a grade
class Grade(QWidget):
    """Seções com título e células. Só desenha o que está à vista; cada glifo vem do cache."""
    escolhido = pyqtSignal(object, str)        # (Item, texto a inserir)
    selecionado = pyqtSignal(object, str)      # mudou a seleção (prévia do Visualizador)
    pedir_tons = pyqtSignal(object, QRect)     # segurou o clique num emoji com tons

    def __init__(self, estado, celula=36, tam_glifo=26, titulo=24, margem=8, duplo_clique=False):
        super().__init__()
        self.estado = estado
        self.celula, self.tam_glifo, self.alt_titulo, self.margem = celula, tam_glifo, titulo, margem
        self.duplo = duplo_clique
        self.secoes = []           # [(título, [Item])]
        self.celulas = []          # [(QRect, Item, índice da seção)]
        self.titulos = []          # [(QRect, título, índice da seção)]
        self.sel = -1
        self.hover = -1
        self.vazio = ''
        self.setMouseTracking(True)
        self.segurar = QTimer(self, singleShot=True, interval=450)
        self.segurar.timeout.connect(self._segurou)
        self._apertado = -1
        self._tons_abertos = False

    # ---------- conteúdo
    def definir(self, secoes, vazio=''):
        self.secoes = [(t, l) for t, l in secoes if l or t is None]
        self.vazio = vazio
        self.sel = 0 if any(l for _, l in self.secoes) else -1
        self.hover = -1
        self._montar()
        self.update()
        if self.sel >= 0:
            self.selecionado.emit(*self._item_texto(self.sel))

    def texto_de(self, it):
        """O que vai ser inserido: o emoji no tom escolhido da última vez."""
        if it.tons:
            return self.estado.tons.get(it.c, it.c)
        return it.c

    def _item_texto(self, i):
        it = self.celulas[i][1]
        return it, self.texto_de(it)

    def colunas(self):
        return max(1, (self.width() - 2 * self.margem) // self.celula)

    def _montar(self):
        self.celulas, self.titulos = [], []
        n = self.colunas()
        y = 4
        for si, (titulo, itens) in enumerate(self.secoes):
            if titulo:
                self.titulos.append((QRect(self.margem + 4, y, self.width() - 2 * self.margem, self.alt_titulo),
                                     titulo, si))
                y += self.alt_titulo
            for k, it in enumerate(itens):
                lin, col = divmod(k, n)
                self.celulas.append((QRect(self.margem + col * self.celula, y + lin * self.celula,
                                           self.celula, self.celula), it, si))
            y += ((len(itens) + n - 1) // n) * self.celula + 6
        self.setMinimumHeight(y + 4)
        self.resize(self.width(), y + 4)

    def resizeEvent(self, e):
        if e.oldSize().width() != e.size().width():
            self._montar()
        super().resizeEvent(e)

    def topo_secao(self, si):
        for r, _, i in self.titulos:
            if i == si:
                return r.top() - 4
        for r, _, i in self.celulas:
            if i == si:
                return r.top() - 4
        return 0

    def secao_em(self, y):
        atual = 0
        for r, _, i in self.titulos:
            if r.top() <= y + 8:
                atual = i
        return atual

    # ---------- desenho
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        vis = e.rect()
        f = QFont(self.font())
        f.setPixelSize(11)
        f.setBold(True)
        p.setFont(f)
        p.setPen(c['sub'])
        for r, t, _ in self.titulos:
            if r.intersects(vis):
                p.drawText(r, Qt.AlignLeft | Qt.AlignVCenter, t)
        for i, (r, it, _) in enumerate(self.celulas):
            if not r.intersects(vis):
                continue
            if i == self.sel or i == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(AZUL.red(), AZUL.green(), AZUL.blue(), 70) if i == self.sel else c['hover'])
                p.drawRoundedRect(QRectF(r).adjusted(1, 1, -1, -1), 6, 6)
            desenhar_glifo(p, QRectF(r), self.texto_de(it), self.tam_glifo, it.emoji,
                           None if it.emoji else c['texto'])
        if not self.celulas and self.vazio:
            f.setPixelSize(13)
            f.setBold(False)
            p.setFont(f)
            p.setPen(c['sub'])
            p.drawText(self.rect().adjusted(0, 40, 0, 0), Qt.AlignHCenter | Qt.AlignTop, self.vazio)
        p.end()

    # ---------- mouse
    def _em(self, pos):
        for i, (r, _, _) in enumerate(self.celulas):
            if r.contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e):
        i = self._em(e.pos())
        if i != self.hover:
            self.hover = i
            self.update()
            if i >= 0:
                self.setToolTip(self.celulas[i][1].nome())

    def leaveEvent(self, e):
        self.hover = -1
        self.update()

    def mousePressEvent(self, e):
        i = self._em(e.pos())
        if i < 0 or e.button() != Qt.LeftButton:
            return
        self.selecionar(i)
        self._apertado = i
        self._tons_abertos = False
        if self.celulas[i][1].tons:
            self.segurar.start()

    def mouseReleaseEvent(self, e):
        self.segurar.stop()
        i = self._apertado
        self._apertado = -1
        if self._tons_abertos or i < 0 or self._em(e.pos()) != i or e.button() != Qt.LeftButton:
            return
        if not self.duplo:
            self.escolhido.emit(*self._item_texto(i))

    def mouseDoubleClickEvent(self, e):
        i = self._em(e.pos())
        if self.duplo and i >= 0:
            self.escolhido.emit(*self._item_texto(i))

    def _segurou(self):
        i = self._apertado
        if i >= 0:
            self._tons_abertos = True
            r = self.celulas[i][0]
            self.pedir_tons.emit(self.celulas[i][1], QRect(self.mapToGlobal(r.topLeft()), r.size()))

    # ---------- teclado
    def selecionar(self, i, rolar=None):
        if not self.celulas:
            return
        i = max(0, min(i, len(self.celulas) - 1))
        self.sel = i
        self.update()
        if rolar:
            rolar(self.celulas[i][0])
        self.selecionado.emit(*self._item_texto(i))

    def mover(self, tecla, rolar=None):
        """← → ↑ ↓ (e PgUp/PgDn) na grade; devolve True se andou."""
        if not self.celulas:
            return False
        if self.sel < 0:
            self.selecionar(0, rolar)
            return True
        r0 = self.celulas[self.sel][0]
        if tecla == Qt.Key_Left:
            self.selecionar(self.sel - 1, rolar)
        elif tecla == Qt.Key_Right:
            self.selecionar(self.sel + 1, rolar)
        elif tecla in (Qt.Key_Up, Qt.Key_Down, Qt.Key_PageUp, Qt.Key_PageDown):
            passo = {Qt.Key_Up: -1, Qt.Key_Down: 1, Qt.Key_PageUp: -6, Qt.Key_PageDown: 6}[tecla]
            linhas = sorted({r.top() for r, _, _ in self.celulas})
            k = linhas.index(r0.top()) + passo
            if not 0 <= k < len(linhas):
                return False
            alvo = linhas[k]
            cands = [(abs(r.center().x() - r0.center().x()), j) for j, (r, _, _) in enumerate(self.celulas)
                     if r.top() == alvo]
            self.selecionar(min(cands)[1], rolar)
        else:
            return False
        return True

    def ativar(self):
        if 0 <= self.sel < len(self.celulas):
            self.escolhido.emit(*self._item_texto(self.sel))


class Tons(QWidget):
    """Fileira dos tons de pele (amarelo e os cinco tons), sobre o emoji, como no macOS."""
    escolhido = pyqtSignal(object, str)

    def __init__(self):
        super().__init__(None, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.item = None
        self.opcoes = []
        self.hover = -1
        self._primeiro = False
        self.setMouseTracking(True)

    def abrir(self, it, ret, atual=None):
        self.item = it
        self.opcoes = [it.c] + list(it.tons)
        self.hover = self.opcoes.index(atual) if atual in self.opcoes else 0
        self._primeiro = True
        lado = 38
        self.setFixedSize(len(self.opcoes) * lado + 12, lado + 12)
        x = ret.center().x() - self.width() // 2
        y = ret.top() - self.height() - 2
        tela = QApplication.screenAt(ret.center()) or QApplication.primaryScreen()
        g = tela.availableGeometry()
        x = max(g.left() + 2, min(x, g.right() - self.width() - 2))
        if y < g.top():
            y = ret.bottom() + 2
        self.move(x, y)
        self.show()
        desfocar_fundo(self)

    def _em(self, pos):
        i = (pos.x() - 6) // 38
        return i if 0 <= i < len(self.opcoes) and 6 <= pos.y() <= self.height() - 6 else -1

    def mouseMoveEvent(self, e):
        i = self._em(e.pos())
        if i >= 0 and i != self.hover:
            self.hover = i
            self.update()

    def mouseReleaseEvent(self, e):
        i = self._em(e.pos())
        primeiro, self._primeiro = self._primeiro, False
        if i >= 0:
            self.hide()
            self.escolhido.emit(self.item, self.opcoes[i])
        elif not self.rect().contains(e.pos()) and not primeiro:
            # o primeiro soltar é o do clique que abriu os tons (sobre o emoji): a fileira fica aberta
            self.hide()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Left:
            self.hover = max(0, self.hover - 1)
        elif e.key() == Qt.Key_Right:
            self.hover = min(len(self.opcoes) - 1, self.hover + 1)
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter) and self.hover >= 0:
            self.hide()
            self.escolhido.emit(self.item, self.opcoes[self.hover])
            return
        elif e.key() == Qt.Key_Escape:
            self.hide()
            return
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(c['borda'], 1))
        p.setBrush(c['fundo'])
        p.drawRoundedRect(r, 10, 10)
        for i, o in enumerate(self.opcoes):
            cel = QRectF(6 + i * 38, 6, 38, 38)
            if i == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(AZUL.red(), AZUL.green(), AZUL.blue(), 80))
                p.drawRoundedRect(cel.adjusted(1, 1, -1, -1), 7, 7)
            desenhar_glifo(p, cel, o, 26)
        p.end()


class Rolagem(QScrollArea):
    def __init__(self, grade):
        super().__init__()
        self.setWidget(grade)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        alca = 'rgba(255,255,255,90)' if tema_escuro() else 'rgba(0,0,0,80)'
        # barra de rolagem fina, como a do Mac
        self.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }'
                           'QScrollBar:vertical { background: transparent; width: 9px; margin: 2px 2px 2px 0; }'
                           f'QScrollBar::handle:vertical {{ background: {alca}; border-radius: 3px; min-height: 30px; }}'
                           'QScrollBar::add-line, QScrollBar::sub-line { height: 0; }'
                           'QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }')
        self.viewport().setAutoFillBackground(False)

    def mostrar(self, r):
        self.ensureVisible(r.center().x(), r.center().y(), 0, r.height() // 2 + 8)


# ---------------------------------------------------------------- o popover
class BarraCategorias(QWidget):
    escolhida = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setFixedHeight(34)
        self.atual = 0
        self.hover = -1
        self.setMouseTracking(True)

    def _ret(self, i):
        lado = (self.width() - 12) / len(CATEGORIAS)
        return QRectF(6 + i * lado, 3, lado, 28)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        p.setPen(QPen(c['linha'], 1))
        p.drawLine(QPointF(0, 0.5), QPointF(self.width(), 0.5))
        for i, (chave, _) in enumerate(CATEGORIAS):
            r = self._ret(i)
            if i == self.atual or i == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(c['hover'])
                p.drawRoundedRect(QRectF(r.center().x() - 14, r.top() + 1, 28, 26), 6, 6)
            cor = c['texto'] if i == self.atual else c['icone']
            simbolo(p, chave, QRectF(r.center().x() - 9, r.top() + 5, 18, 18), cor, 1.7)
        p.end()

    def mouseMoveEvent(self, e):
        i = next((i for i in range(len(CATEGORIAS)) if self._ret(i).contains(e.pos())), -1)
        if i != self.hover:
            self.hover = i
            self.update()
            if i >= 0:
                self.setToolTip(CATEGORIAS[i][1])

    def leaveEvent(self, e):
        self.hover = -1
        self.update()

    def mouseReleaseEvent(self, e):
        i = next((i for i in range(len(CATEGORIAS)) if self._ret(i).contains(e.pos())), -1)
        if i >= 0:
            self.escolhida.emit(i)


class BotaoIcone(QWidget):
    clicado = pyqtSignal()

    def __init__(self, nome, dica=''):
        super().__init__()
        self.nome = nome
        self.setFixedSize(28, 28)
        self.setToolTip(dica)
        self.dentro = False

    def enterEvent(self, e):
        self.dentro = True
        self.update()

    def leaveEvent(self, e):
        self.dentro = False
        self.update()

    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.pos()):
            self.clicado.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        if self.dentro:
            p.setPen(Qt.NoPen)
            p.setBrush(c['hover'])
            p.drawRoundedRect(QRectF(self.rect()), 6, 6)
        simbolo(p, self.nome, QRectF(5, 5, 18, 18), c['icone'], 1.6)
        p.end()


class Popover(QWidget):
    """O popover de ⌃⌘Espaço."""
    inserir = pyqtSignal(str)
    abrir_visualizador = pyqtSignal()
    LARGURA, ALTURA = 352, 404

    def __init__(self, dados, estado):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle('Emoji e Símbolos')
        self.dados, self.estado = dados, estado
        self.setFixedSize(self.LARGURA, self.ALTURA)
        self.busca = Busca(self)
        self.busca.setGeometry(10, 10, self.LARGURA - 54, 28)
        self.busca.textChanged.connect(self._buscar)
        self.busca.tecla.connect(self._tecla)
        self.expandir = BotaoIcone('expandir', 'Mostrar o Visualizador de Caracteres')
        self.expandir.setParent(self)
        self.expandir.move(self.LARGURA - 38, 10)
        self.expandir.clicado.connect(self.abrir_visualizador.emit)
        self.grade = Grade(estado, celula=36, tam_glifo=26, margem=5)
        self.rolagem = Rolagem(self.grade)
        self.rolagem.setParent(self)
        self.rolagem.setGeometry(4, 44, self.LARGURA - 8, self.ALTURA - 44 - 36)
        self.rolagem.verticalScrollBar().valueChanged.connect(self._rolou)
        self.barra = BarraCategorias()
        self.barra.setParent(self)
        self.barra.setGeometry(0, self.ALTURA - 36, self.LARGURA, 36)
        self.barra.escolhida.connect(self.ir_para)
        self.tons = Tons()
        self.grade.escolhido.connect(self._escolheu)
        self.grade.pedir_tons.connect(lambda it, r: self.tons.abrir(it, r, self.estado.tons.get(it.c, it.c)))
        self.tons.escolhido.connect(lambda it, t: self._escolheu(it, t))
        self.teve_foco = False
        self._sujo = False
        self._tentativas = 0
        self.prender = QTimer(self, interval=20)
        self.prender.timeout.connect(self._prender_teclado)
        self.encher()

    def secoes_padrao(self):
        usados = [self.dados.item(c) for c in self.estado.usados(18)]
        s = [(CATEGORIAS[0][1], usados)]
        for g in range(8):
            s.append((CATEGORIAS[g + 1][1], self.dados.grupo(g)))
        return s

    def encher(self):
        self.grade.definir(self.secoes_padrao())
        self.rolagem.verticalScrollBar().setValue(0)
        self.barra.atual = 0
        self.barra.update()

    def _buscar(self, t):
        if t.strip():
            self.grade.definir([(None, self.dados.buscar(t))], 'Nenhum Emoji Encontrado')
            self.rolagem.verticalScrollBar().setValue(0)
        else:
            self.encher()

    def ir_para(self, i):
        if self.busca.text():
            self.busca.clear()
        self.rolagem.verticalScrollBar().setValue(self.grade.topo_secao(i))
        for k, (_, _, si) in enumerate(self.grade.celulas):
            if si == i:
                self.grade.selecionar(k)
                break
        self.barra.atual = i
        self.barra.update()

    def _rolou(self, v):
        if not self.busca.text():
            s = self.grade.secao_em(v)
            if s != self.barra.atual:
                self.barra.atual = s
                self.barra.update()

    def _tecla(self, e):
        k = e.key()
        if k == Qt.Key_Escape:
            self.esconder()
        elif k in (Qt.Key_Return, Qt.Key_Enter):
            self.grade.ativar()
        else:
            self.grade.mover(k, self.rolagem.mostrar)

    def _escolheu(self, it, texto):
        self.estado.usar(texto, it.c if it.tons else None)
        self.esconder()
        self.inserir.emit(texto)

    # ---------- janela
    def mostrar(self, pos=None):
        if self.busca.text() or self._sujo:
            self.busca.clear()
            self.encher()
        if pos is not None:
            self.move(pos)
        self.teve_foco = False
        self.show()
        self.raise_()
        self.activateWindow()
        self.busca.setFocus()
        # até o KWin entregar o foco (pode levar 300 ms), o teclado fica preso aqui: o que se digita logo
        # depois do atalho vai para a busca, e não para o app de trás
        self._tentativas = 0
        self.prender.start()
        QTimer.singleShot(0, self._forcar_foco)
        QTimer.singleShot(150, self._forcar_foco)
        if QApplication.platformName() == 'xcb' and shutil.which('wmctrl'):
            QProcess.startDetached('wmctrl', ['-i', '-r', hex(int(self.winId())), '-b', 'add,skip_taskbar,skip_pager'])
        desfocar_fundo(self)

    def _forcar_foco(self):
        if self.isVisible() and not self.isActiveWindow() and QApplication.platformName() == 'xcb' \
                and shutil.which('wmctrl'):
            QProcess.startDetached('wmctrl', ['-ia', hex(int(self.winId()))])

    def _prender_teclado(self):
        # o X só deixa prender depois que o KWin mapeia a janela: tenta a cada 20 ms até o foco chegar
        self._tentativas += 1
        if not self.isVisible() or self.isActiveWindow() or self._tentativas > 60 \
                or QApplication.platformName() != 'xcb':
            self.prender.stop()
            if self.isActiveWindow():
                self._soltar_teclado()
            return
        self.grabKeyboard()          # na janela de cima (num widget filho, antes do mapa, o Qt cai)
        self._preso = True

    def _soltar_teclado(self):
        self.prender.stop()
        if getattr(self, '_preso', False):
            self._preso = False
            self.releaseKeyboard()

    def esconder(self):
        self._soltar_teclado()
        self.tons.hide()
        self.hide()
        # deixa pronto para a próxima vez (abrir fica só no mostrar)
        self._sujo = True
        QTimer.singleShot(200, self._preparar)

    def _preparar(self):
        if not self.isVisible() and self._sujo:
            self.busca.blockSignals(True)
            self.busca.clear()
            self.busca.blockSignals(False)
            self.encher()
            self._sujo = False

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.esconder()
            return
        # tudo vai para a busca (que repassa setas, Enter e PgUp/PgDn à grade), também com o teclado preso
        self.busca.setFocus()
        self.busca.keyPressEvent(e)

    def changeEvent(self, e):
        if e.type() == QEvent.ActivationChange:
            if self.isActiveWindow():
                self.teve_foco = True
                self._soltar_teclado()
            elif self.teve_foco and self.isVisible() and not os.environ.get('MACBOOK_EMOJI_FIXO'):
                QTimer.singleShot(150, self._talvez_fechar)
        super().changeEvent(e)

    def _talvez_fechar(self):
        if not self.isActiveWindow() and not self.tons.isVisible():
            self.esconder()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        cam = QPainterPath()
        cam.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        p.fillPath(cam, c['fundo'])
        p.setPen(QPen(c['borda'], 1))
        p.drawPath(cam)
        p.end()


# ---------------------------------------------------------------- o Visualizador de Caracteres
class Lateral(QWidget):
    escolhida = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setFixedWidth(206)
        self.atual = 'emoji'
        self.hover = -1
        self.setMouseTracking(True)

    def _ret(self, i):
        return QRectF(8, 12 + i * 28, self.width() - 16, 26)

    def _em(self, pos):
        return next((i for i in range(len(LATERAL)) if self._ret(i).contains(pos)), -1)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        p.fillRect(self.rect(), c['lateral'])
        p.setPen(QPen(c['linha'], 1))
        p.drawLine(QPointF(self.width() - 0.5, 0), QPointF(self.width() - 0.5, self.height()))
        f = QFont(self.font())
        f.setPixelSize(13)
        for i, (chave, nome, g) in enumerate(LATERAL):
            r = self._ret(i)
            ativo = chave == self.atual
            if ativo or i == self.hover:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(0, 0, 0, 30) if not tema_escuro() and ativo else c['hover'])
                p.drawRoundedRect(r, 6, 6)
            if chave == 'recentes':
                simbolo(p, 'recentes', QRectF(r.left() + 8, r.top() + 5, 16, 16), AZUL, 1.7)
            else:
                f2 = QFont(f)
                f2.setPixelSize(15)
                p.setFont(f2)
                p.setPen(AZUL)
                p.drawText(QRectF(r.left() + 4, r.top(), 24, r.height()), Qt.AlignCenter, g)
            p.setFont(f)
            p.setPen(c['texto'])
            p.drawText(r.adjusted(34, 0, -4, 0), Qt.AlignLeft | Qt.AlignVCenter, nome)
        p.end()

    def mouseMoveEvent(self, e):
        i = self._em(e.pos())
        if i != self.hover:
            self.hover = i
            self.update()

    def leaveEvent(self, e):
        self.hover = -1
        self.update()

    def mouseReleaseEvent(self, e):
        i = self._em(e.pos())
        if i >= 0:
            self.atual = LATERAL[i][0]
            self.update()
            self.escolhida.emit(self.atual)


class BotaoTexto(QWidget):
    clicado = pyqtSignal()

    def __init__(self, texto):
        super().__init__()
        self.texto = texto
        self.setFixedHeight(24)
        self.dentro = False

    def definir(self, t):
        self.texto = t
        self.update()

    def enterEvent(self, e):
        self.dentro = True
        self.update()

    def leaveEvent(self, e):
        self.dentro = False
        self.update()

    def mouseReleaseEvent(self, e):
        if self.rect().contains(e.pos()):
            self.clicado.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        p.setPen(QPen(c['borda'], 1))
        p.setBrush(c['hover'] if self.dentro else c['cartao'])
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
        f = QFont(self.font())
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(c['texto'])
        p.drawText(self.rect(), Qt.AlignCenter, self.texto)
        p.end()


class Detalhe(QWidget):
    """Prévia grande, nome, ponto de código, Favoritos, variações e caracteres relacionados."""
    inserir = pyqtSignal(object, str)
    favorito_mudou = pyqtSignal()

    def __init__(self, dados, estado):
        super().__init__()
        self.dados, self.estado = dados, estado
        self.setFixedWidth(236)
        self.item, self.texto = None, ''
        self.fav = BotaoTexto('Adicionar aos Favoritos')
        self.fav.setParent(self)
        self.fav.clicado.connect(self._favorito)
        self.variacoes = Grade(estado, celula=32, tam_glifo=22, titulo=22, margem=6, duplo_clique=True)
        self.variacoes.setParent(self)
        self.variacoes.escolhido.connect(self.inserir.emit)
        self.variacoes.selecionado.connect(lambda it, t: None)
        self.fav.hide()

    def mostrar(self, it, texto):
        self.item, self.texto = it, texto
        self.fav.show()
        self.fav.definir('Remover dos Favoritos' if self.estado.favorito(texto) else 'Adicionar aos Favoritos')
        secoes = []
        if it.tons:
            secoes.append(('Variações', [Item(t, it.pt, it.en, '', emoji=True) for t in [it.c] + it.tons]))
        rel = self.dados.relacionados(it)
        if rel:
            secoes.append(('Caracteres Relacionados', rel))
        self._posicionar()
        self.variacoes.definir(secoes)
        self.variacoes.sel = -1
        self.update()

    def _favorito(self):
        if self.texto:
            self.estado.alternar_favorito(self.texto)
            self.mostrar(self.item, self.texto)
            self.favorito_mudou.emit()

    def resizeEvent(self, e):
        self._posicionar()

    def _posicionar(self):
        y = self._y_fav()
        self.fav.setGeometry(18, y, self.width() - 36, 24)
        self.variacoes.setGeometry(4, y + 36, self.width() - 8, max(10, self.height() - y - 40))
        self.variacoes._montar()

    def _y_fav(self):
        return 300

    def mouseDoubleClickEvent(self, e):
        if self.item and QRectF(28, 18, self.width() - 56, 150).contains(QPointF(e.pos())):
            self.inserir.emit(self.item, self.texto)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = cores()
        p.setPen(QPen(c['linha'], 1))
        p.drawLine(QPointF(0.5, 0), QPointF(0.5, self.height()))
        if not self.item:
            p.end()
            return
        cartao = QRectF(38, 18, self.width() - 76, self.width() - 76)
        p.setPen(QPen(c['borda'], 1))
        p.setBrush(c['janela'])
        p.drawRoundedRect(cartao, 10, 10)
        desenhar_glifo(p, cartao, self.texto, 96, self.item.emoji, None if self.item.emoji else c['texto'])
        y = cartao.bottom() + 12
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.setPen(c['texto'])
        nome = self.item.pt or self.item.en
        if self.texto != self.item.c:          # um tom de pele: o nome dele vem do Unicode/CLDR derivado
            nome = self.item.nome()
        r = QRectF(14, y, self.width() - 28, 40)
        p.drawText(r, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, nome[:1].upper() + nome[1:])
        f.setBold(False)
        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(c['sub'])
        linhas = [ponto_codigo(self.texto) if len(self.texto) <= 4 else ponto_codigo(self.texto[:3]) + ' …',
                  'UTF-8: ' + (utf8(self.texto) if len(self.texto.encode()) <= 12 else utf8(self.texto[:2]) + ' …')]
        if self.item.pt and self.item.en and not self.item.emoji:
            linhas.insert(0, self.item.en)
        p.drawText(QRectF(14, y + 38, self.width() - 28, 52), Qt.AlignHCenter | Qt.AlignTop, '\n'.join(linhas))
        p.end()


class Visualizador(QWidget):
    """A janela do Visualizador de Caracteres. Fica aberta depois de inserir."""
    inserir = pyqtSignal(str)

    def __init__(self, dados, estado):
        # painel flutuante, como no Mac: fica sobre o app em que se está escrevendo
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.setWindowTitle('Visualizador de Caracteres')
        self.setObjectName('visualizador')
        self.dados, self.estado = dados, estado
        self.resize(820, 520)
        self.setMinimumSize(640, 420)
        self.lateral = Lateral()
        self.lateral.setParent(self)
        self.lateral.escolhida.connect(self.categoria)
        self.busca = Busca(self)
        self.busca.textChanged.connect(self._buscar)
        self.busca.tecla.connect(self._tecla)
        self.grade = Grade(estado, celula=44, tam_glifo=30, titulo=26, margem=10, duplo_clique=True)
        self.rolagem = Rolagem(self.grade)
        self.rolagem.setParent(self)
        self.detalhe = Detalhe(dados, estado)
        self.detalhe.setParent(self)
        self.grade.selecionado.connect(self.detalhe.mostrar)
        self.grade.escolhido.connect(self._escolheu)
        self.detalhe.inserir.connect(self._escolheu)
        self.detalhe.favorito_mudou.connect(lambda: self.lateral.atual == 'favoritos' and self.categoria('favoritos'))
        self.tons = Tons()
        self.grade.pedir_tons.connect(lambda it, r: self.tons.abrir(it, r, self.estado.tons.get(it.c, it.c)))
        self.tons.escolhido.connect(self._tom)
        self.atual = ''
        pal = self.palette()
        pal.setColor(QPalette.Window, cores()['janela'])
        self.setPalette(pal)
        self.setAutoFillBackground(True)
        self.categoria('emoji')

    def resizeEvent(self, e):
        h, w = self.height(), self.width()
        self.lateral.setGeometry(0, 0, 206, h)
        self.detalhe.setGeometry(w - 236, 0, 236, h)
        meio = w - 206 - 236
        self.busca.setGeometry(206 + meio - min(240, meio - 24) - 12, 10, min(240, meio - 24), 28)
        self.rolagem.setGeometry(206, 46, meio, h - 46)
        super().resizeEvent(e)

    def categoria(self, chave):
        self.atual = chave
        self.lateral.atual = chave
        self.lateral.update()
        if self.busca.text():
            self.busca.blockSignals(True)
            self.busca.clear()
            self.busca.blockSignals(False)
        nome = dict((k, n) for k, n, _ in LATERAL).get(chave, '')
        if chave == 'recentes':
            secoes = [(nome, [self.dados.item(c) for c in self.estado.usados(MAX_RECENTES)])]
        elif chave == 'favoritos':
            secoes = [(nome, [self.dados.item(c) for c in self.estado.favoritos])]
        elif chave == 'emoji':
            secoes = [(CATEGORIAS[g + 1][1], self.dados.grupo(g)) for g in range(8)]
        else:
            secoes = [(nome, self.dados.simbolos.get(chave, []))]
        vazio = 'Nenhum Favorito' if chave == 'favoritos' else ''
        self.grade.definir(secoes if any(l for _, l in secoes) else [], vazio)
        self.rolagem.verticalScrollBar().setValue(0)

    def _buscar(self, t):
        if t.strip():
            self.grade.definir([(None, self.dados.buscar(t, simbolos=True))], 'Nenhum Resultado')
            self.rolagem.verticalScrollBar().setValue(0)
        else:
            self.categoria(self.atual or 'emoji')

    def _tecla(self, e):
        k = e.key()
        if k == Qt.Key_Escape:              # como no Mac, Esc só limpa a busca (o painel fica aberto)
            self.busca.clear()
        elif k in (Qt.Key_Return, Qt.Key_Enter):
            self.grade.ativar()
        else:
            self.grade.mover(k, self.rolagem.mostrar)

    def keyPressEvent(self, e):
        if e.text() and e.text().isprintable() and not e.modifiers() & (Qt.ControlModifier | Qt.AltModifier):
            self.busca.setFocus()
            self.busca.keyPressEvent(e)
            return
        self._tecla(e)

    def _tom(self, it, t):
        self._escolheu(it, t)
        self.grade.update()
        self.detalhe.mostrar(it, t)

    def _escolheu(self, it, texto):
        base = None
        b = self.dados.item(texto)
        if b.tons:
            base = b.c
        self.estado.usar(texto, base)
        self.inserir.emit(texto)

    def mostrar(self):
        self.show()
        self.raise_()
        self.activateWindow()
        self.busca.setFocus()


# ---------------------------------------------------------------- o app
class App:
    """Liga popover, Visualizador e inserção; guarda qual janela tinha o foco."""

    def __init__(self, dados=None, estado=None, insersor=None, executar=_sai):
        self.dados = dados or Dados()
        self.estado = estado or Estado()
        self.insersor = insersor or Insersor()
        self.executar = executar
        self.popover = Popover(self.dados, self.estado)
        self.popover.inserir.connect(lambda t: self.inserir(t, self.alvo))
        self.popover.abrir_visualizador.connect(self.visualizador_do_popover)
        self._vis = None
        self.alvo = 0
        self.vigia = None
        self.saida_vigia = b''

    @property
    def visualizador(self):
        if self._vis is None:
            self._vis = Visualizador(self.dados, self.estado)
            self._vis.inserir.connect(lambda t: self.inserir(t, self.alvo))
        return self._vis

    def proprias(self):
        ids = {int(self.popover.winId())}
        if self._vis is not None:
            ids.add(int(self._vis.winId()))
        return ids

    def comando(self, cmd):
        cmd = cmd.strip()
        if cmd == 'visualizador':
            self._guardar_alvo()
            self.abrir_visualizador()
        elif cmd in ('popover', 'alternar', ''):
            if self.popover.isVisible():
                self.popover.esconder()
                return
            self._guardar_alvo()
            self.abrir_popover()

    def _guardar_alvo(self):
        w = janela_ativa(self.executar)
        if w and w not in self.proprias():
            self.alvo = w

    def abrir_popover(self):
        tela = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        pos = posicao_popover(self.popover.size(), QCursor.pos(), geometria(self.alvo, self.executar),
                              tela.availableGeometry())
        self.popover.mostrar(pos)

    def visualizador_do_popover(self):
        self.popover.esconder()
        self.abrir_visualizador()

    def abrir_visualizador(self):
        self.visualizador.mostrar()
        self._vigiar()

    def _vigiar(self):
        """Enquanto o Visualizador está aberto, segue a janela ativa (a última que não é nossa recebe)."""
        if self.vigia is not None or QApplication.platformName() != 'xcb' or not shutil.which('xprop'):
            return
        self.vigia = QProcess()
        self.vigia.readyReadStandardOutput.connect(self._leu_vigia)
        self.vigia.start('xprop', ['-root', '-spy', '_NET_ACTIVE_WINDOW'])

    def _leu_vigia(self):
        self.saida_vigia += bytes(self.vigia.readAllStandardOutput())
        *linhas, self.saida_vigia = self.saida_vigia.split(b'\n')
        for l in linhas:
            m = re.search(rb'window id # (0x[0-9a-fA-F]+)', l)
            if m:
                w = int(m.group(1), 16)
                if w and w not in self.proprias():
                    self.alvo = w

    def inserir(self, texto, alvo):
        # dá tempo de o popover sumir e de o KWin devolver o foco
        QTimer.singleShot(60, lambda: self.insersor.inserir(texto, alvo))


class Atalho(QObject):
    """⌃⌘Espaço atendido pelo próprio residente, direto do kglobalaccel (D-Bus): sem abrir processo, o popover
    aparece na hora. Fica em Configurações ▸ Atalhos como "Emoji e Símbolos", e o usuário pode trocá-lo."""
    COMPONENTE, ACAO = 'macbook-emoji', 'abrir'
    TECLA = int(Qt.ControlModifier | Qt.MetaModifier) | Qt.Key_Space     # o keyd entrega ⌃⌘Espaço assim
    acionado = pyqtSignal()

    def __init__(self, bus=None):
        super().__init__()
        from PyQt5.QtDBus import QDBusConnection
        self.bus = bus or QDBusConnection.sessionBus()
        self.ok = False
        self._caminho = None
        # o kglobalaccel esquece quem está presente ao reiniciar (instalação, troca de atalhos): o componente fica
        # inativo e a tecla não chega mais. Como os apps do KDE, registra de novo quando ele volta ao barramento.
        from PyQt5.QtDBus import QDBusServiceWatcher
        self.vigia = QDBusServiceWatcher('org.kde.kglobalaccel', self.bus,
                                         QDBusServiceWatcher.WatchForRegistration, self)
        self.vigia.serviceRegistered.connect(lambda _n: QTimer.singleShot(300, self.registrar))

    def ident(self):
        return [self.COMPONENTE, self.ACAO, 'Emoji e Símbolos', 'Emoji e Símbolos']

    def registrar(self):
        from PyQt5.QtCore import QMetaType
        from PyQt5.QtDBus import QDBusArgument, QDBusInterface, QDBusMessage
        k = QDBusInterface('org.kde.kglobalaccel', '/kglobalaccel', 'org.kde.KGlobalAccel', self.bus)
        if not k.isValid():
            return False
        def lista(valores, tipo):            # 'as' e 'ai' (uma lista do Python iria como 'av')
            a = QDBusArgument()
            a.beginArray(tipo)
            for v in valores:
                a.add(v, tipo)
            a.endArray()
            return a
        ident = lambda: lista(self.ident(), QMetaType.QString)
        k.call('doRegister', ident())
        # o padrão (IsDefault|NoAutoloading) e o atual, respeitando o que o usuário já escolheu (SetPresent)
        k.call('setShortcut', ident(), lista([self.TECLA], QMetaType.Int), QDBusArgument(1 | 4, QMetaType.UInt))
        k.call('setShortcut', ident(), lista([self.TECLA], QMetaType.Int), QDBusArgument(2, QMetaType.UInt))
        r = k.call('getComponent', self.COMPONENTE)
        if r.type() != QDBusMessage.ReplyMessage or not r.arguments():
            return False
        caminho = r.arguments()[0]
        caminho = caminho.path() if hasattr(caminho, 'path') else str(caminho)
        if caminho != self._caminho:          # liga o sinal uma vez só (o caminho não muda ao registrar de novo)
            self.ok = self.bus.connect('org.kde.kglobalaccel', caminho, 'org.kde.kglobalaccel.Component',
                                       'globalShortcutPressed', self._apertou)
            self._caminho = caminho if self.ok else None
        return self.ok

    @pyqtSlot(str, str, 'qlonglong')
    def _apertou(self, componente, acao, _tempo):
        if componente == self.COMPONENTE and acao == self.ACAO:
            self.acionado.emit()


def caminho_socket():
    return os.path.join(os.environ.get('XDG_RUNTIME_DIR') or '/tmp', f'macbook-emoji-{os.getuid()}.sock')


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    if '--version' in argv:
        print(f'macbook-emoji {__version__}')
        return
    residente = '--residente' in argv
    cmd = 'visualizador' if '--visualizador' in argv else 'popover'
    for k, v in (('XDG_CURRENT_DESKTOP', 'KDE'), ('KDE_FULL_SESSION', 'true'), ('KDE_SESSION_VERSION', '5')):
        os.environ.setdefault(k, v)
    app = QApplication(argv)
    __import__('importlib.util').util.find_spec('macmenu') and __import__('macmenu').instalar(app)
    app.setApplicationName('Emoji e Símbolos')
    app.setDesktopFileName('macbook-emoji')
    app.setQuitOnLastWindowClosed(False)
    a = App()
    sock = caminho_socket()
    # outro já atende (o residente acabou de subir): repassa o pedido em vez de roubar o socket dele
    outro = QLocalSocket()
    outro.connectToServer(sock)
    if outro.waitForConnected(300):
        if not residente:
            outro.write(cmd.encode())
            outro.flush()
            outro.waitForBytesWritten(300)
        return
    QLocalServer.removeServer(sock)
    srv = QLocalServer()
    srv.listen(sock)

    def nova():
        con = srv.nextPendingConnection()

        def leu():
            a.comando(bytes(con.readAll()).decode(errors='replace'))
        con.readyRead.connect(leu)
    srv.newConnection.connect(nova)
    atalho = Atalho()
    atalho.acionado.connect(lambda: a.comando('popover'))
    QTimer.singleShot(0, atalho.registrar)
    if residente:
        QTimer.singleShot(800, a.popover.grab)     # desenha uma vez fora da tela: os glifos ficam no cache
    else:
        QTimer.singleShot(0, lambda: a.comando(cmd))
        # sem residente: encerra quando nada estiver aberto (a Área de Transferência volta antes)
        fim = QTimer(interval=1500)
        fim.timeout.connect(lambda: None if a.popover.isVisible() or (a._vis and a._vis.isVisible())
                            or a.insersor._guardado is not None else app.quit())
        QTimer.singleShot(3000, fim.start)
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
