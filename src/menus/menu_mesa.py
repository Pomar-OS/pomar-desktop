#!/usr/bin/env python3
"""Menu do botão direito da Mesa (área de trabalho), como no macOS. Projeto MacBook A1286.

A Mesa do Plasma (org.kde.plasma.folder, cópia ajustada por macbook-menus-plasma) chama este programa:
  macbook-menu-mesa --mesa  --x X --y Y [--id N] [--pasta URL] [--ordem N] [--tamanho N] [--espaco N] [--previas 0|1]
  macbook-menu-mesa --itens --x X --y Y [--id N] URL…        (ícones selecionados)
  macbook-menu-mesa --opcoes [--id N] …                       (só a janela "Opções de Visualização")
O menu aparece no ponteiro e o próprio programa faz a ação. O que só a Mesa sabe fazer volta pela saída padrão,
uma ação por linha: "renomear" (renomear no lugar o ícone selecionado) ou "renomear-url URL" (pasta nova).
Arquivos sempre pelo kioclient5; apagar é sempre mover para a Lixeira.
Variáveis para os testes: MACBOOK_MESA (pasta da Mesa), MACBOOK_KIOCLIENT (kioclient falso),
MACBOOK_PLASMA_LOG (grava os scripts do Plasma num arquivo em vez de chamá-lo).
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
import traceback
from urllib.parse import unquote

from PyQt5.QtCore import QMimeData, QPoint, QProcess, QRectF, QStandardPaths, Qt, QTimer, QUrl, QMimeDatabase
from PyQt5.QtGui import QColor, QCursor, QImage, QPainter, QPainterPath, QPalette, QPdfWriter, QPageSize
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QGridLayout, QLabel,
                             QLineEdit, QListWidget, QMenu, QSlider, QVBoxLayout, QWidget, QAction)

VERSAO = '1.0'
IMPRIMIR = True   # as respostas para a Mesa saem na saída padrão (os testes desligam)
MIMES = QMimeDatabase()
CORTE = 'application/x-kde-cutselection'

# ---------------------------------------------------------------- menu no estilo do Mac (comum/macmenu.py)
_aqui = os.path.dirname(os.path.abspath(__file__))
for _p in ('/usr/local/lib/python3/dist-packages', os.path.join(_aqui, '..', 'comum')):
    if _p not in sys.path and os.path.isfile(os.path.join(_p, 'macmenu.py')):
        sys.path.append(_p)
try:
    import macmenu
    Menu = macmenu.Menu
    ETIQUETAS = macmenu.ETIQUETAS
    textos = macmenu.textos
    achar = macmenu.achar
except ImportError:          # reserva mínima: mesmo formato, sem a fileira de bolinhas desenhada
    macmenu = None
    ETIQUETAS = [('Vermelho', '#FF453A'), ('Laranja', '#FF9F0A'), ('Amarelo', '#FFD60A'), ('Verde', '#32D74B'),
                 ('Azul', '#0A84FF'), ('Roxo', '#BF5AF2'), ('Cinza', '#98989D')]

    class Menu(QMenu):
        def item(self, texto, fn=None, atalho_=None, ativo=True, marcado=None, dica=None):
            x = QAction(texto + (f'\t{atalho_}' if atalho_ else ''), self)
            if marcado is not None:
                x.setCheckable(True)
                x.setChecked(bool(marcado))
            x.setEnabled(bool(ativo))
            if fn:
                x.triggered.connect(lambda *_: fn())
            self.addAction(x)
            return x

        def submenu(self, texto, ativo=True):
            m = Menu(texto, self)
            m.setEnabled(bool(ativo))
            self.addMenu(m)
            return m

        def separador(self):
            if self.actions() and not self.actions()[-1].isSeparator():
                self.addSeparator()

        def etiquetas(self, marcadas, ao_clicar):
            s = self.submenu('Etiquetas')
            for nome, _ in ETIQUETAS:
                s.item(nome, lambda n=nome: ao_clicar(n, n not in marcadas), marcado=nome in marcadas)
            a = s.menuAction()
            a.setText('[etiquetas]')
            return a

        def mostrar(self, pos):
            while self.actions() and self.actions()[-1].isSeparator():
                self.removeAction(self.actions()[-1])
            return self.exec_(pos)

    def textos(menu, com_estado=False):
        r = []
        for a in menu.actions():
            if a.isSeparator():
                r.append('—')
                continue
            t = a.text().split('\t')[0]
            if com_estado:
                t = ('✓' if a.isChecked() else '') + t + ('' if a.isEnabled() else ' (x)')
            r.append([t, textos(a.menu(), com_estado)] if a.menu() and t != '[etiquetas]' else t)
        while r and r[-1] == '—':
            r.pop()
        return r

    def achar(menu, *caminho):
        for a in menu.actions():
            if a.text().split('\t')[0] == caminho[0]:
                return a if len(caminho) == 1 else achar(a.menu(), *caminho[1:])
        return None


def marca(sim):
    """Só o item escolhido leva a marca (✓); os outros nem mostram a caixinha, como no Mac."""
    return True if sim else None


# ---------------------------------------------------------------- ambiente

def pasta_mesa():
    return os.environ.get('MACBOOK_MESA') or QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)


def tema_escuro():
    try:
        with open(os.path.expanduser('~/.config/macbook-aparencia')) as f:
            return f.read().strip() == 'escuro'
    except OSError:
        return QApplication.palette().color(QPalette.Window).lightness() < 128


def executar(*args):
    """Programa externo, desacoplado (os testes trocam esta função)."""
    r = QProcess.startDetached(args[0], list(args[1:]))
    return r[0] if isinstance(r, tuple) else r


def kio(operacao, *caminhos):
    k = os.environ.get('MACBOOK_KIOCLIENT', 'kioclient5')
    return executar(k, operacao, *[c if '://' in c or c.startswith('trash:') else
                                   QUrl.fromLocalFile(c).toString(QUrl.FullyEncoded) for c in caminhos])


def plasma(script):
    """Roda um script do shell do Plasma (evaluateScript)."""
    log = os.environ.get('MACBOOK_PLASMA_LOG')
    if log:
        with open(log, 'a') as f:
            f.write(script + '\n')
        return True
    return executar('qdbus', 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript', script)


def caminho_local(u):
    if u.startswith('file:'):
        return QUrl(u).toLocalFile()
    if u.startswith('desktop:/'):
        return os.path.join(pasta_mesa(), unquote(u[len('desktop:/'):]).lstrip('/'))
    return u if u.startswith('/') else ''


def nome_livre(d, base, ext=''):
    """'base ext', 'base 2 ext'… (o primeiro que não existe em d)."""
    novo, n = f'{base}{ext}', 2
    while os.path.lexists(os.path.join(d, novo)):
        novo, n = f'{base} {n}{ext}', n + 1
    return os.path.join(d, novo)


def separar_ext(c):
    if os.path.isdir(c):
        return os.path.basename(c), ''
    b, e = os.path.splitext(os.path.basename(c))
    return (b, e) if b else (os.path.basename(c), '')


# ---------------------------------------------------------------- configuração da Mesa (Plasma)

# Ordenar Por: (texto, sortMode do Plasma; None = o Plasma não sabe ordenar assim)
ORDENS = [('Nome', 0), ('Tipo', 6), ('Data da Última Abertura', None), ('Data de Adição', None),
          ('Data de Modificação', 2), ('Data de Criação', None), ('Tamanho', 1), ('Etiquetas', None)]
# Agrupar Pilhas Por: (valor de macPilhasAgrupar, texto); o agrupamento é do macbook-pilhas (arquivos/pilhas)
AGRUPAR = [('tipo', 'Tipo'), ('abertura', 'Data da Última Abertura'), ('adicao', 'Data de Adição'),
           ('modificacao', 'Data de Modificação'), ('criacao', 'Data de Criação'), ('etiquetas', 'Etiquetas')]
LIMPAR_POR = [('Nome', 0), ('Tipo', 6), ('Data de Modificação', 2), ('Data de Criação', None), ('Tamanho', 1),
              ('Etiquetas', None)]
# Tamanho dos ícones: iconSize do Plasma → pixels
TAMANHOS = [22, 32, 48, 64, 96, 128, 256]


def arq_pref():
    d = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    return os.path.join(d, 'macbook-menu-mesa')


def ler_pref():
    """'nenhum' ou 'grade': os dois são o modo manual do Plasma (que sempre alinha à grade)."""
    try:
        with open(arq_pref()) as f:
            return 'nenhum' if f.read().strip() == 'nenhum' else 'grade'
    except OSError:
        return 'grade'


def gravar_pref(v):
    try:
        os.makedirs(os.path.dirname(arq_pref()), exist_ok=True)
        with open(arq_pref(), 'w') as f:
            f.write(v + '\n')
    except OSError:
        pass


def escrever_cfg(ident, pares):
    """Grava chaves no grupo General da Mesa (a mudança vale na hora)."""
    alvo = f'[desktopById({int(ident)})]' if ident is not None else 'desktops()'
    corpo = ''.join(f'd.writeConfig({_js(k)}, {_js(v)});' for k, v in pares)
    return plasma(f'{alvo}.forEach(function(d){{ if (!d) return; d.currentConfigGroup = ["General"]; {corpo} }});')


def _js(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    return '"' + str(v).replace('\\', '\\\\').replace('"', '\\"') + '"'


# ---------------------------------------------------------------- aplicativos para "Abrir com"

def _dirs_dados():
    casa = os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
    return [casa] + [d for d in (os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share').split(':') if d]


def _dirs_config():
    casa = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    return [casa] + [d for d in (os.environ.get('XDG_CONFIG_DIRS') or '/etc/xdg').split(':') if d]


def _ler_ini(caminho, grupo):
    r, dentro = {}, False
    try:
        with open(caminho, encoding='utf-8', errors='replace') as f:
            for linha in f:
                linha = linha.strip()
                if linha.startswith('['):
                    dentro = linha == f'[{grupo}]'
                elif dentro and '=' in linha and not linha.startswith('#'):
                    k, v = linha.split('=', 1)
                    r.setdefault(k.strip(), v.strip())
    except OSError:
        pass
    return r


def arquivo_desktop(ident):
    for d in _dirs_dados():
        c = os.path.join(d, 'applications', ident)
        if os.path.isfile(c):
            return c
    return None


def info_app(ident):
    c = arquivo_desktop(ident)
    if not c:
        return None
    e = _ler_ini(c, 'Desktop Entry')
    if e.get('NoDisplay') == 'true' and not e.get('MimeType') or e.get('Hidden') == 'true' or not e.get('Exec'):
        return None
    nome = e.get('Name[pt_BR]') or e.get('Name[pt]') or e.get('Name') or ident
    return {'id': ident, 'nome': nome, 'exec': e['Exec'], 'arquivo': c}


def apps_para(mime):
    """(padrão ou None, [outros]) para um tipo, pelas associações do freedesktop (mimeapps.list e caches)."""
    tipos = [mime] + [p for p in MIMES.mimeTypeForName(mime).allAncestors() if p != 'application/octet-stream']
    padrao, lista, removidos = None, [], set()
    listas = []
    for d in _dirs_config():
        listas.append(os.path.join(d, 'mimeapps.list'))
    for d in _dirs_dados():
        listas += [os.path.join(d, 'applications', 'mimeapps.list'), os.path.join(d, 'applications', 'defaults.list')]
    for lst in listas:
        for t in tipos[:1]:
            rem = _ler_ini(lst, 'Removed Associations').get(t, '')
            removidos.update(x for x in rem.split(';') if x)
    for lst in listas:
        for grupo in ('Default Applications',):
            v = _ler_ini(lst, grupo).get(mime, '')
            for x in v.split(';'):
                if x and not padrao and info_app(x):
                    padrao = x
        v = _ler_ini(lst, 'Added Associations').get(mime, '')
        lista += [x for x in v.split(';') if x]
    for d in _dirs_dados():
        cache = _ler_ini(os.path.join(d, 'applications', 'mimeinfo.cache'), 'MIME Cache')
        for t in tipos:
            lista += [x for x in cache.get(t, '').split(';') if x]
    vistos, outros = set(), []
    for x in lista:
        if x in vistos or x in removidos or x == padrao:
            continue
        vistos.add(x)
        i = info_app(x)
        if i:
            outros.append(i)
    if not padrao and outros:
        padrao = outros.pop(0)['id']
    outros.sort(key=lambda i: i['nome'].lower())
    return (info_app(padrao) if padrao else None), outros


def comando_app(exec_, caminhos):
    """A linha Exec do .desktop com os arquivos no lugar de %f/%F/%u/%U."""
    partes = shlex.split(exec_.replace('%%', '\x00'))
    r, usou = [], False
    for p in partes:
        if p in ('%f', '%u'):
            r += caminhos[:1]
            usou = True
        elif p in ('%F', '%U'):
            r += caminhos
            usou = True
        elif re.fullmatch(r'%[ickvmdDnN]', p):
            continue
        else:
            r.append(re.sub(r'%[fFuUickvmdDnN]', '', p).replace('\x00', '%'))
    if not usou:
        r += caminhos
    return [x for x in r if x != '']


def abrir_com(app, caminhos):
    cmd = comando_app(app['exec'], caminhos)
    return executar(*cmd) if cmd else False


# ---------------------------------------------------------------- etiquetas (user.xdg.tags, como o Dolphin)

def ler_etiquetas(c):
    try:
        v = os.getxattr(c, 'user.xdg.tags').decode('utf-8', 'replace')
    except (OSError, AttributeError):
        return []
    return [x for x in v.split(',') if x]


def gravar_etiquetas(c, lista):
    try:
        if lista:
            os.setxattr(c, 'user.xdg.tags', ','.join(lista).encode())
        else:
            try:
                os.removexattr(c, 'user.xdg.tags')
            except OSError:
                pass
        return True
    except (OSError, AttributeError):
        return False


def trocar_etiqueta(caminhos, nome, ligar):
    ok = True
    for c in caminhos:
        e = ler_etiquetas(c)
        if ligar and nome not in e:
            e.append(nome)
        elif not ligar:
            e = [x for x in e if x != nome]
        ok = gravar_etiquetas(c, e) and ok
    return ok


# ---------------------------------------------------------------- janela base desenhada à mão (o Kvantum ignora fundos)

class Fundo(QDialog):
    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#2B2B2D') if tema_escuro() else QColor('#ECECEC'))

    def rotulo(self, t, fraco=False):
        r = QLabel(t)
        cor = '#FFFFFF' if tema_escuro() else '#1D1D1F'
        r.setStyleSheet(f'color: {cor};' + ('opacity: 0.6;' if fraco else ''))
        return r


class Opcoes(Fundo):
    """"Mostrar Opções de Visualização": aplica na hora, como no Finder."""

    def __init__(self, app, estado):
        super().__init__()
        self.app, self.estado = app, estado
        self.setWindowTitle('Mesa')
        g = QGridLayout(self)
        g.setContentsMargins(18, 16, 18, 16)
        g.setVerticalSpacing(10)
        self.tam = QSlider(Qt.Horizontal)
        self.tam.setRange(0, len(TAMANHOS) - 1)
        self.tam.setValue(estado['tamanho'])
        self.tam_txt = self.rotulo('')
        g.addWidget(self.rotulo('Tamanho do ícone:'), 0, 0)
        g.addWidget(self.tam_txt, 0, 1, Qt.AlignRight)
        g.addWidget(self.tam, 1, 0, 1, 2)
        self.esp = QSlider(Qt.Horizontal)
        self.esp.setRange(0, 2)
        self.esp.setValue(estado['espaco'])
        g.addWidget(self.rotulo('Espaçamento da grade:'), 2, 0, 1, 2)
        g.addWidget(self.esp, 3, 0, 1, 2)
        g.addWidget(self.rotulo('Ordenar por:'), 4, 0)
        self.ordem = QComboBox()
        self.modos = [('Nenhum', -1, 'nenhum'), ('Ajustar à Grade', -1, 'grade')] + \
                     [(t, m, None) for t, m in ORDENS if m is not None]
        for t, _, _ in self.modos:
            self.ordem.addItem(t)
        self.ordem.setCurrentIndex(self._indice_ordem())
        g.addWidget(self.ordem, 4, 1)
        self.previas = QCheckBox('Mostrar prévia do ícone')
        self.previas.setStyleSheet('color: %s' % ('#FFFFFF' if tema_escuro() else '#1D1D1F'))
        self.previas.setChecked(estado['previas'])
        g.addWidget(self.previas, 5, 0, 1, 2)
        self.tam.valueChanged.connect(self.aplicar_tamanho)
        self.esp.valueChanged.connect(lambda v: escrever_cfg(estado['id'], [('labelWidth', v)]))
        self.ordem.activated.connect(self.aplicar_ordem)
        self.previas.toggled.connect(lambda v: escrever_cfg(estado['id'], [('previews', bool(v))]))
        self.aplicar_tamanho(self.tam.value(), gravar=False)
        self.setFixedWidth(290)

    def _indice_ordem(self):
        o = self.estado['ordem']
        for i, (_, m, pref) in enumerate(self.modos):
            if m == o and (pref is None or pref == ler_pref()):
                return i
        return 0

    def aplicar_tamanho(self, v, gravar=True):
        self.tam_txt.setText(f'{TAMANHOS[v]} × {TAMANHOS[v]}')
        if gravar:
            escrever_cfg(self.estado['id'], [('iconSize', int(v))])

    def aplicar_ordem(self, i):
        _, m, pref = self.modos[i]
        if pref:
            gravar_pref(pref)
        escrever_cfg(self.estado['id'], [('sortMode', m)])


class Renomear(Fundo):
    """Renomear vários itens: substituir um texto no nome (o modo "Substituir Texto" do Finder)."""

    def __init__(self, caminhos):
        super().__init__()
        self.caminhos = caminhos
        self.setWindowTitle(f'Renomear {len(caminhos)} Itens')
        v = QVBoxLayout(self)
        v.addWidget(self.rotulo('Localizar:'))
        self.de = QLineEdit()
        v.addWidget(self.de)
        v.addWidget(self.rotulo('Substituir por:'))
        self.por = QLineEdit()
        v.addWidget(self.por)
        b = QDialogButtonBox()
        b.addButton('Cancelar', QDialogButtonBox.RejectRole)
        b.addButton('Renomear', QDialogButtonBox.AcceptRole)
        b.accepted.connect(self.accept)
        b.rejected.connect(self.reject)
        v.addWidget(b)
        self.setFixedWidth(320)

    def pares(self):
        de, por, r = self.de.text(), self.por.text(), []
        if not de:
            return r
        for c in self.caminhos:
            n = os.path.basename(c)
            novo = n.replace(de, por)
            if novo != n and novo and '/' not in novo and not os.path.lexists(os.path.join(os.path.dirname(c), novo)):
                r.append((c, os.path.join(os.path.dirname(c), novo)))
        return r


class EscolherEtiquetas(Fundo):
    def __init__(self, caminhos):
        super().__init__()
        self.caminhos = caminhos
        self.setWindowTitle('Etiquetas')
        v = QVBoxLayout(self)
        comuns = set.intersection(*[set(ler_etiquetas(c)) for c in caminhos]) if caminhos else set()
        self.caixas = []
        for nome, cor in ETIQUETAS:
            x = QCheckBox(f'● {nome}')
            x.setStyleSheet(f'color: {cor}; font-weight: 500')
            x.setChecked(nome in comuns)
            v.addWidget(x)
            self.caixas.append((nome, x))
        b = QDialogButtonBox()
        b.addButton('Cancelar', QDialogButtonBox.RejectRole)
        b.addButton('OK', QDialogButtonBox.AcceptRole)
        b.accepted.connect(self.accept)
        b.rejected.connect(self.reject)
        v.addWidget(b)

    def aplicar(self):
        for nome, x in self.caixas:
            trocar_etiqueta(self.caminhos, nome, x.isChecked())


class EscolherApp(Fundo):
    """"Abrir com ▸ Outro…": todos os aplicativos."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Abrir com')
        v = QVBoxLayout(self)
        v.addWidget(self.rotulo('Escolha um aplicativo:'))
        self.lista = QListWidget()
        self.apps = []
        vistos = set()
        for d in _dirs_dados():
            pasta = os.path.join(d, 'applications')
            if not os.path.isdir(pasta):
                continue
            for n in sorted(os.listdir(pasta)):
                if n.endswith('.desktop') and n not in vistos:
                    vistos.add(n)
                    i = info_app(n)
                    if i and _ler_ini(i['arquivo'], 'Desktop Entry').get('NoDisplay') != 'true':
                        self.apps.append(i)
        self.apps.sort(key=lambda i: i['nome'].lower())
        for i in self.apps:
            self.lista.addItem(i['nome'])
        self.lista.itemDoubleClicked.connect(lambda *_: self.accept())
        v.addWidget(self.lista)
        b = QDialogButtonBox()
        b.addButton('Cancelar', QDialogButtonBox.RejectRole)
        b.addButton('Abrir', QDialogButtonBox.AcceptRole)
        b.accepted.connect(self.accept)
        b.rejected.connect(self.reject)
        v.addWidget(b)
        self.resize(320, 420)

    def escolhido(self):
        r = self.lista.currentRow()
        return self.apps[r] if 0 <= r < len(self.apps) else None


# ---------------------------------------------------------------- o programa

class MenuMesa:
    """Monta os menus e faz as ações. `saida` recebe as linhas para a Mesa; `continuar` pede para não sair."""

    def __init__(self, app, estado):
        self.app, self.estado = app, estado
        self.saida, self.continuar, self.janelas = [], False, []
        self.mesa = estado.get('pasta') or pasta_mesa()

    def dizer(self, linha):
        self.saida.append(linha)
        if IMPRIMIR:
            print(linha, flush=True)

    def abrir_janela(self, w):
        self.continuar = True
        self.janelas.append(w)
        w.setAttribute(Qt.WA_DeleteOnClose)
        w.destroyed.connect(lambda *_: QTimer.singleShot(0, self.app.quit))
        w.show()
        if shutil.which('wmctrl'):   # painel da Mesa: fora da dock, com foco
            ident = hex(int(w.winId()))
            QTimer.singleShot(250, lambda: (executar('wmctrl', '-i', '-r', ident, '-b', 'add,skip_taskbar,skip_pager'),
                                            executar('wmctrl', '-ia', ident)))
        return w

    # ---- área vazia
    def urls_colar(self):
        m = QApplication.clipboard().mimeData()
        if not m or not m.hasUrls():
            return [], False
        u = [x.toLocalFile() for x in m.urls() if x.isLocalFile() and os.path.lexists(x.toLocalFile())]
        return u, bytes(m.data(CORTE)) == b'1'

    def menu_mesa(self):
        m = Menu('')
        m.item('Nova Pasta', self.nova_pasta)
        m.separador()
        m.item('Obter Informações', lambda: kio('openProperties', self.mesa))
        if self.urls_colar()[0]:
            m.separador()
            m.item('Colar Item', self.colar)
        m.separador()
        m.item('Alterar Plano de Fundo…', lambda: executar('systemsettings', 'kcm_macbook_fundo'))
        m.item('Editar Widgets…', self.editar_widgets)
        m.separador()
        pilhas = self.estado.get('pilhas')          # None: a Mesa não tem pilhas (sem o extra do Pomar)
        if pilhas is None:
            m.item('Usar Pilhas', ativo=False, dica='O Plasma não tem pilhas na Mesa.')
        else:
            m.item('Usar Pilhas', lambda: self.usar_pilhas(not pilhas), marcado=marca(pilhas))
            if pilhas:
                g = m.submenu('Agrupar Pilhas Por')
                for chave, t in AGRUPAR:
                    g.item(t, lambda x=chave: self.agrupar_pilhas(x),
                           marcado=marca(self.estado.get('agrupar', 'tipo') == chave))
        o = m.submenu('Ordenar Por')
        atual, pref = self.estado.get('ordem', 0), ler_pref()
        o.item('Nenhum', lambda: self.ordenar(-1, 'nenhum'), marcado=marca(atual == -1 and pref == 'nenhum'))
        o.item('Ajustar à Grade', lambda: self.ordenar(-1, 'grade'), marcado=marca(atual == -1 and pref == 'grade'))
        o.separador()
        for t, modo in ORDENS:
            o.item(t, (lambda x=modo: self.ordenar(x)) if modo is not None else None,
                   ativo=modo is not None, marcado=marca(modo is not None and atual == modo))
        if not pilhas:                               # com pilhas, a Mesa já fica arrumada (como no Finder)
            m.item('Limpar', self.limpar, ativo=atual == -1)
            lp = m.submenu('Limpar Por')
            for t, modo in LIMPAR_POR:
                lp.item(t, (lambda x=modo: self.ordenar(x)) if modo is not None else None, ativo=modo is not None)
        m.item('Mostrar Opções de Visualização', self.opcoes)
        return m

    def editar_widgets(self):
        """Os widgets da Mesa do Pomar (macbook-widgets-mesa); sem eles, o explorador do Plasma."""
        if shutil.which('macbook-widgets-mesa'):
            return executar('macbook-widgets-mesa', '--editar')
        return executar('qdbus', 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.toggleWidgetExplorer')

    def usar_pilhas(self, ligar):
        return escrever_cfg(self.estado.get('id'), [('macPilhas', bool(ligar))])

    def agrupar_pilhas(self, chave):
        return escrever_cfg(self.estado.get('id'), [('macPilhasAgrupar', chave)])

    def nova_pasta(self):
        c = nome_livre(self.mesa, 'pasta sem título')
        try:
            os.mkdir(c)
        except OSError as e:
            print(f'macbook-menu-mesa: {e}', file=sys.stderr)
            return None
        self.dizer('renomear-url ' + QUrl.fromLocalFile(c).toString(QUrl.FullyEncoded))
        return c

    def colar(self):
        u, cortar = self.urls_colar()
        if not u:
            return False
        if cortar:
            u = [c for c in u if os.path.dirname(c) != self.mesa]
            return bool(u) and kio('move', *u, self.mesa)
        for c in u:
            if os.path.dirname(c) == self.mesa or os.path.lexists(os.path.join(self.mesa, os.path.basename(c))):
                b, e = separar_ext(c)
                kio('copy', c, nome_livre(self.mesa, f'{b} cópia', e))
            else:
                kio('copy', c, self.mesa)
        return True

    def ordenar(self, modo, pref=None):
        if pref:
            gravar_pref(pref)
        return escrever_cfg(self.estado.get('id'), [('sortMode', modo)])

    def limpar(self):
        """Arruma os ícones na grade, sem buracos (no modo manual)."""
        return escrever_cfg(self.estado.get('id'), [('positions', '')])

    def opcoes(self):
        return self.abrir_janela(Opcoes(self.app, self.estado))

    # ---- ícones
    def menu_itens(self, caminhos):
        n = len(caminhos)
        um = caminhos[0]
        pasta = n == 1 and os.path.isdir(um) and not os.path.islink(um)
        tipos = {MIMES.mimeTypeForFile(c).name() for c in caminhos}
        m = Menu('')
        m.item('Abrir', lambda: self.abrir(caminhos))
        if pasta:
            m.item('Abrir em Nova Aba', lambda: executar('arquivos', um))
        if len(tipos) == 1 and not (n == 1 and pasta):
            self.submenu_abrir_com(m, next(iter(tipos)), caminhos)
        m.separador()
        m.item('Mover para a Lixeira', lambda: self.lixeira(caminhos))
        m.separador()
        m.item('Obter Informações', lambda: self.info(caminhos))
        if n == 1:
            m.item('Renomear', lambda: self.dizer('renomear'))
            nome = os.path.basename(um)
            m.item(f'Comprimir “{nome}”', lambda: self.comprimir(caminhos))
        else:
            m.item('Renomear…', lambda: self.renomear_varios(caminhos))
            m.item(f'Comprimir {n} Itens', lambda: self.comprimir(caminhos))
        m.item('Duplicar', lambda: self.duplicar(caminhos))
        m.item('Criar Atalho', lambda: self.criar_atalho(caminhos))
        m.item('Visualização Rápida' if n == 1 else f'Visualização Rápida de {n} Itens',
               lambda: self.olhar(caminhos))
        m.separador()
        m.item('Copiar' if n == 1 else f'Copiar {n} Itens', lambda: self.copiar(caminhos))
        if macmenu:
            macmenu.menu_compartilhar(m, caminhos, self.compartilhar_por_perto, self.compartilhar)
        else:
            m.item('Compartilhar…', lambda: self.compartilhar(caminhos),
                   ativo=all(os.path.isfile(c) for c in caminhos) and bool(shutil.which('xdg-email')))
        if n > 1:
            m.item(f'Nova Pasta com Seleção ({n} Itens)', lambda: self.pasta_com_selecao(caminhos))
        m.separador()
        comuns = set.intersection(*[set(ler_etiquetas(c)) for c in caminhos])
        m.etiquetas(comuns, lambda nome, ligar: trocar_etiqueta(caminhos, nome, ligar))
        m.item('Etiquetas…', lambda: self.etiquetas(caminhos))
        m.separador()
        a = m.submenu('Ações Rápidas')
        imagens = all(MIMES.mimeTypeForFile(c).name().startswith('image/') for c in caminhos)
        if imagens:
            a.item('Girar para a Esquerda', lambda: self.girar(caminhos))
            a.item('Criar PDF', lambda: self.criar_pdf(caminhos))
        else:
            a.item('Personalizar…', ativo=False)
        s = m.submenu('Serviços')
        if pasta:
            t = 'macbook-terminal' if shutil.which('macbook-terminal') else 'konsole'   # Konsole: reserva
            s.item('Nova Janela do Terminal na Pasta', lambda: executar(t, '--workdir', um))
            s.item('Nova Aba do Terminal na Pasta', lambda: executar(t, '--new-tab', '--workdir', um))
        elif n == 1 and imagens:
            s.item('Definir Imagem como Plano de Fundo', lambda: executar('macbook-fundo', 'aplicar', um))
        else:
            s.item('Nenhum Serviço Aplicável', ativo=False)
        return m

    def submenu_abrir_com(self, m, mime, caminhos):
        s = m.submenu('Abrir com')
        padrao, outros = apps_para(mime)
        if padrao:
            s.item(f'{padrao["nome"]} (padrão)', lambda: abrir_com(padrao, caminhos))
        if outros:
            s.separador()   # o padrão fica sozinho em cima, como no Finder
            for i in outros:
                s.item(i['nome'], lambda x=i: abrir_com(x, caminhos))
        s.separador()
        s.item('Outro…', lambda: self.outro_app(caminhos))
        return s

    def outro_app(self, caminhos):
        d = EscolherApp()
        if d.exec_() and d.escolhido():
            abrir_com(d.escolhido(), caminhos)

    def abrir(self, caminhos):
        for c in caminhos[:20]:
            kio('exec', c)

    def lixeira(self, caminhos):
        return kio('move', *caminhos, 'trash:/')

    def info(self, caminhos):
        for c in caminhos[:5]:
            kio('openProperties', c)

    def comprimir(self, caminhos):
        d = os.path.dirname(caminhos[0])
        base = os.path.basename(caminhos[0]) if len(caminhos) == 1 else 'Arquivo'
        alvo = nome_livre(d, base, '.zip')
        r = QProcess.startDetached('zip', ['-r', '-q', '-y', alvo] + [os.path.relpath(c, d) for c in caminhos], d)
        return alvo if (r[0] if isinstance(r, tuple) else r) else None

    def duplicar(self, caminhos):
        novos = []
        for c in caminhos:
            b, e = separar_ext(c)
            b = re.sub(r' cópia( \d+)?$', '', b)
            novo = nome_livre(os.path.dirname(c), f'{b} cópia', e)
            kio('copy', c, novo)
            novos.append(novo)
        return novos

    def criar_atalho(self, caminhos):
        novos = []
        for c in caminhos:
            novo = nome_livre(os.path.dirname(c), os.path.basename(c) + ' atalho')
            try:
                os.symlink(c, novo)
                novos.append(novo)
            except OSError as e:
                print(f'macbook-menu-mesa: {e}', file=sys.stderr)
        return novos

    def olhar(self, caminhos):
        return executar('macbook-previa', *caminhos[:50])

    def copiar(self, caminhos):
        """Põe na área de transferência e deixa um processo segurando-a (este sai em seguida)."""
        if os.environ.get('MACBOOK_PLASMA_LOG'):      # nos testes: só o conteúdo
            self.app.clipboard().setMimeData(mime_copia(caminhos))
            return True
        return executar(sys.executable, os.path.abspath(__file__), '--segurar-copia', *caminhos)

    def compartilhar_por_perto(self, caminhos):
        """AirDrop/Aparelhos por Perto: a folha do Tossbox (macbook-compartilhar)."""
        return executar('macbook-compartilhar', *caminhos)

    def compartilhar(self, caminhos):
        args = ['xdg-email']
        for c in caminhos:
            args += ['--attach', c]
        return executar(*args)

    def pasta_com_selecao(self, caminhos):
        d = os.path.dirname(caminhos[0])
        nova = nome_livre(d, 'Nova Pasta com Itens')
        try:
            os.mkdir(nova)
        except OSError as e:
            print(f'macbook-menu-mesa: {e}', file=sys.stderr)
            return None
        kio('move', *caminhos, nova)
        if d == self.mesa:
            self.dizer('renomear-url ' + QUrl.fromLocalFile(nova).toString(QUrl.FullyEncoded))
        return nova

    def renomear_varios(self, caminhos):
        d = Renomear(caminhos)
        if d.exec_():
            for de, para in d.pares():
                kio('move', de, para)

    def etiquetas(self, caminhos):
        d = EscolherEtiquetas(caminhos)
        if d.exec_():
            d.aplicar()

    def girar(self, caminhos):
        for c in caminhos:
            executar('mogrify', '-auto-orient', '-rotate', '-90', c)

    def criar_pdf(self, caminhos):
        """Um PDF com uma imagem por página (pelo Qt: o ImageMagick do Ubuntu não grava PDF)."""
        d = os.path.dirname(caminhos[0])
        base = separar_ext(caminhos[0])[0] if len(caminhos) == 1 else 'Imagens'
        alvo = nome_livre(d, base, '.pdf')
        w = QPdfWriter(alvo)
        w.setPageSize(QPageSize(QPageSize.A4))
        w.setResolution(150)
        p = None
        for i, c in enumerate(caminhos):
            img = QImage(c)
            if img.isNull():
                continue
            if p is None:
                p = QPainter(w)
            elif not w.newPage():
                break
            area = QRectF(0, 0, w.width(), w.height())
            t = img.size().scaled(int(area.width()), int(area.height()), Qt.KeepAspectRatio)
            p.drawImage(QRectF((area.width() - t.width()) / 2, (area.height() - t.height()) / 2,
                               t.width(), t.height()), img)
        if p is None:
            return None
        p.end()
        return alvo


def mime_copia(caminhos):
    m = QMimeData()
    m.setUrls([QUrl.fromLocalFile(c) for c in caminhos])
    m.setText('\n'.join(caminhos))
    m.setData(CORTE, b'0')
    return m


def segurar_copia(app, caminhos):
    """Dono da área de transferência até outro programa copiar algo (no máximo 1 hora)."""
    cb = app.clipboard()
    cb.setMimeData(mime_copia(caminhos))
    cb.dataChanged.connect(lambda: None if cb.ownsClipboard() else app.quit())
    QTimer.singleShot(3600 * 1000, app.quit)
    return app.exec_()


def ler_args(argv):
    e = {'modo': None, 'x': None, 'y': None, 'id': None, 'pasta': None, 'ordem': 0, 'tamanho': 3, 'espaco': 1,
         'previas': True, 'itens': [], 'pilhas': None, 'agrupar': 'tipo'}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ('--mesa', '--itens', '--opcoes', '--segurar-copia'):
            e['modo'] = a[2:]
        elif a in ('--x', '--y', '--id', '--ordem', '--tamanho', '--espaco', '--previas', '--pasta', '--t',
                   '--pilhas', '--agrupar') and i + 1 < len(argv):
            v = argv[i + 1]
            i += 1
            if a == '--pilhas':
                e['pilhas'] = v not in ('0', 'false')
            elif a == '--agrupar':
                e['agrupar'] = v if v in dict(AGRUPAR) else 'tipo'
            elif a == '--pasta':
                e['pasta'] = caminho_local(v) or None
            elif a == '--previas':
                e['previas'] = v not in ('0', 'false')
            elif a != '--t':
                try:
                    e[a[2:]] = int(float(v))
                except ValueError:
                    pass
        elif not a.startswith('--'):
            c = caminho_local(a)
            if c and os.path.lexists(c):
                e['itens'].append(c)
        i += 1
    e['tamanho'] = max(0, min(len(TAMANHOS) - 1, e['tamanho']))
    e['espaco'] = max(0, min(2, e['espaco']))
    return e


def _arquivo_instancia():
    base = os.environ.get('XDG_RUNTIME_DIR') or f'/tmp/macbook-menu-mesa-{os.getuid()}'
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, 'macbook-menu-mesa.pid')


def fechar_menu_anterior():
    """Só um menu da Mesa aberto por vez: um clique direito novo fecha o menu anterior que ainda esteja aberto."""
    arq = _arquivo_instancia()
    try:
        antigo = int(open(arq).read().strip() or 0)
    except (OSError, ValueError):
        antigo = 0
    if antigo and antigo != os.getpid():
        try:
            cmd = open(f'/proc/{antigo}/cmdline', 'rb').read().split(b'\0')
            if any(b'macbook-menu-mesa' in c for c in cmd):
                os.kill(antigo, 15)
        except (OSError, ProcessLookupError):
            pass
    try:
        with open(arq, 'w') as f:
            f.write(str(os.getpid()))
    except OSError:
        pass


def soltar_instancia():
    arq = _arquivo_instancia()
    try:
        if int(open(arq).read().strip() or 0) == os.getpid():
            os.remove(arq)
    except (OSError, ValueError):
        pass


def main():
    if '--version' in sys.argv:
        print(f'macbook-menu-mesa {VERSAO}')
        return 0
    for k, v in (('XDG_CURRENT_DESKTOP', 'KDE'), ('KDE_FULL_SESSION', 'true'), ('KDE_SESSION_VERSION', '5')):
        os.environ.setdefault(k, v)
    sys.excepthook = lambda *e: traceback.print_exception(*e)
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName('macbook-menu-mesa')
    app.setApplicationName('Mesa')
    app.setQuitOnLastWindowClosed(False)
    e = ler_args(sys.argv[1:])
    if e['modo'] == 'segurar-copia':
        return segurar_copia(app, e['itens']) if e['itens'] else 1
    mm = MenuMesa(app, e)
    if e['modo'] == 'opcoes':
        mm.opcoes()
        return app.exec_()
    if e['modo'] == 'itens':
        if not e['itens']:
            return 1
        menu = mm.menu_itens(e['itens'])
    elif e['modo'] == 'mesa':
        menu = mm.menu_mesa()
    else:
        print(__doc__)
        return 2
    pos = QPoint(e['x'], e['y']) if e['x'] is not None and e['y'] is not None else QCursor.pos()
    fechar_menu_anterior()
    try:
        menu.mostrar(pos)
    finally:
        soltar_instancia()
    if mm.continuar:
        return app.exec_()
    return 0


if __name__ == '__main__':
    sys.exit(main())
