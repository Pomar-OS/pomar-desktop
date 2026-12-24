#!/usr/bin/env python3
"""Testes das janelas lado a lado, sem tela e sem tocar no KWin de verdade.

- O script do KWin (kwin/pomar-janelas/contents/code/main.js) roda com um KWin falso (kwin_falso.js) no QJSEngine
  do PyQt5 ou, sem ele, no node: geometria (preencher, centralizar, metades, quartos, margens, duas telas),
  atalhos, fila de foco, Organizar, Retornar e o menu do botão verde.
- O menu (janelas.py) desenhado sem tela: itens, ativação, posição, nomes das telas, escolha e fechamento.
- Os ajustes (kwinrc) com um executor falso.
Uso: python3 teste_janelas.py [/usr/local/bin/macbook-janelas]     SO=trecho filtra os casos.
Saída no formato do 85-testes.sh (teste_app): "OK    caso", "FALHA caso" (detalhes recuados) e "== resumo"."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
AQUI = Path(__file__).resolve().parent
os.environ['HOME'] = tempfile.mkdtemp(prefix='teste-janelas-')     # nada do usuário de verdade
MAIN = (AQUI / 'kwin/pomar-janelas/contents/code/main.js').read_text()
FALSO = (AQUI / 'kwin_falso.js').read_text()

PROG = sys.argv[1] if len(sys.argv) > 1 else str(AQUI / 'janelas.py')
_l = SourceFileLoader('janelas', PROG)
_s = spec_from_file_location('janelas', PROG, loader=_l)
J = module_from_spec(_s)
_l.exec_module(J)

from PyQt5.QtCore import QPoint, QRect, Qt  # noqa: E402
from PyQt5.QtGui import QMouseEvent  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv[:1])
casos = []


def caso(f):
    casos.append(f)
    return f


# ---------------------------------------------------------------- execução do JS
try:
    from PyQt5.QtQml import QJSEngine
except ImportError:
    QJSEngine = None
NODE = shutil.which('node')


def js(antes, corpo=None, config=None):
    """Roda main.js no KWin falso: `antes` cria as janelas (antes do script carregar), `corpo` testa.
    Com um só trecho, ele é o corpo. Erro de JS vira AssertionError."""
    if corpo is None:
        antes, corpo = '', antes
    prog = ('var CONFIG = %s;\n' % json.dumps(config or {})) + FALSO + '\n' + antes + '\n' + MAIN + \
        '\nvar RESULTADO = (function(){ try { ' + corpo + '\n return "ok"; } catch (e) { return "FALHA: " + e.message; } })();'
    if QJSEngine is not None:
        motor = QJSEngine()
        r = motor.evaluate(prog)
        saida = r.toString() if r.isError() else motor.globalObject().property('RESULTADO').toString()
    elif NODE:
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
            f.write(prog + '\nconsole.log(RESULTADO);')
        try:
            saida = subprocess.run([NODE, f.name], capture_output=True, text=True, timeout=20).stdout.strip() or \
                'FALHA: sem saída'
        finally:
            os.unlink(f.name)
    else:
        raise unittest_pular('sem QJSEngine nem node')
    assert saida == 'ok', saida


class unittest_pular(Exception):
    pass


UMA = "var w = nova('Texto', {x: 200, y: 100, width: 800, height: 500}); workspace._ativa = w;"


@caso
def geometria_preencher_e_centralizar():
    js("""
    var a = {x: 0, y: 26, width: 1280, height: 708};
    igual(preencher(a, 6), {x: 6, y: 32, width: 1268, height: 696}, 'com margem');
    igual(preencher(a, 0), a, 'sem margem');
    igual(centralizar(a, {x: 5, y: 5, width: 800, height: 500}), {x: 240, y: 130, width: 800, height: 500});
    igual(centralizar(a, {x: 0, y: 0, width: 2000, height: 900}), a, 'maior que a tela: limitada');
    var m = {x: 1280, y: 0, width: 1920, height: 1080};
    igual(centralizar(m, {x: 0, y: 0, width: 1000, height: 600}), {x: 1740, y: 240, width: 1000, height: 600}, '2a tela');
    igual(preencher(m, 6), {x: 1286, y: 6, width: 1908, height: 1068}, '2a tela com margem');
    """)


@caso
def modo_dos_tiles():
    js("""
    var t = {esquerda: [0,0,.5,1], direita: [.5,0,.5,1], cima: [0,0,1,.5], baixo: [0,.5,1,.5],
             'sup-esq': [0,0,.5,.5], 'sup-dir': [.5,0,.5,.5], 'inf-esq': [0,.5,.5,.5], 'inf-dir': [.5,.5,.5,.5]};
    for (var m in t) igual(modoDoTile({x: t[m][0], y: t[m][1], width: t[m][2], height: t[m][3]}), m, m);
    igual(modoDoTile({x: 0, y: 0, width: .6, height: 1}), 'esquerda', 'divisão arrastada');
    igual(modoDoTile({x: 0, y: 0, width: 1, height: 1}), '', 'tela inteira');
    igual(modoDoTile({x: .25, y: 0, width: .5, height: 1}), '', 'coluna do meio (editor)');
    igual(modoDoTile(null), '');
    """)


@caso
def botao_verde_alvo():
    js("""
    var C0 = {botaoX: 68, botaoY: 10, botaoLado: 16};
    var a = nova('A', {x: 100, y: 100, width: 600, height: 400});
    var b = nova('B', {x: 400, y: 90, width: 600, height: 400});
    var lista = workspace.clientList();
    verdade(sobBotaoVerde({x: 175, y: 118}, lista, 1, C0) === a, 'botão de A');
    igual(sobBotaoVerde({x: 165, y: 118}, lista, 1, C0), null, 'amarelo, não verde');
    verdade(sobBotaoVerde({x: 475, y: 105}, lista, 1, C0) === b, 'botão de B');
    b.frameGeometry = {x: 150, y: 90, width: 600, height: 400};      // B cobre o botão de A
    igual(sobBotaoVerde({x: 175, y: 118}, lista, 1, C0), null, 'coberto');
    b.minimized = true;
    verdade(sobBotaoVerde({x: 175, y: 118}, lista, 1, C0) === a, 'minimizada não cobre');
    b.minimized = false; b.desktop = 2;
    verdade(sobBotaoVerde({x: 175, y: 118}, lista, 1, C0) === a, 'outra mesa não cobre');
    a.noBorder = true;
    igual(sobBotaoVerde({x: 175, y: 118}, lista, 1, C0), null, 'sem moldura');
    a.noBorder = false; a.resizeable = false;
    igual(sobBotaoVerde({x: 175, y: 118}, lista, 1, C0), null, 'tamanho fixo: sem menu');
    var painel = nova('Barra', {x: 0, y: 0, width: 1280, height: 26}, {normalWindow: false});
    a.resizeable = true; a.frameGeometry = {x: 100, y: 0, width: 600, height: 400};
    igual(sobBotaoVerde({x: 175, y: 18}, workspace.clientList(), 1, C0), null, 'debaixo da barra');
    """)


@caso
def atalhos_registrados():
    js("""
    var esperado = {'Pomar Preencher': 'Meta+Ctrl+Alt+F', 'Pomar Centralizar': 'Meta+Ctrl+Alt+C',
        'Pomar Retornar': 'Meta+Ctrl+Alt+R', 'Pomar Esquerda': 'Meta+Ctrl+Alt+Left',
        'Pomar Direita': 'Meta+Ctrl+Alt+Right', 'Pomar Superior': 'Meta+Ctrl+Alt+Up',
        'Pomar Inferior': 'Meta+Ctrl+Alt+Down',
        'Pomar Organizar Esquerda e Direita': 'Meta+Ctrl+Alt+Shift+Left',
        'Pomar Organizar Direita e Esquerda': 'Meta+Ctrl+Alt+Shift+Right',
        'Pomar Organizar Superior e Inferior': 'Meta+Ctrl+Alt+Shift+Up',
        'Pomar Organizar Inferior e Superior': 'Meta+Ctrl+Alt+Shift+Down'};
    igual(Object.keys(registros).length, 11, 'quantos');
    for (var k in esperado) igual(registros[k].tecla, esperado[k], k);
    verdade(registros['Pomar Esquerda'].texto.indexOf('Janela: ') === 0, 'texto');
    """)


@caso
def metade_com_margem_e_repetir():
    js(UMA, """
    registros['Pomar Esquerda'].f();
    igual(w.tile.modo, 'esquerda');
    igual(w.tile.padding, 6, 'margem');
    igual(geo(w), {x: 6, y: 32, width: 628, height: 696});
    var n = chamadas.length;
    registros['Pomar Esquerda'].f();
    igual(chamadas.length, n, 'repetir não faz nada (o KWin soltaria)');
    registros['Pomar Direita'].f();
    igual(w.tile.modo, 'direita', 'direto para a direita, sem virar quarto');
    registros['Pomar Inferior'].f();
    igual(w.tile.modo, 'baixo');
    registros['Pomar Retornar'].f();
    igual(w.tile, null); igual(geo(w), {x: 200, y: 100, width: 800, height: 500}, 'tamanho de antes');
    """)


@caso
def tile_velho_nao_vira_quarto():
    """O tile da janela diz "esquerda", mas o KWin já a considera solta: Superior não pode virar quarto."""
    js(UMA, """
    registros['Pomar Esquerda'].f();
    w.modoKWin = '';
    registros['Pomar Superior'].f();
    igual(w.tile.modo, 'cima', 'metade superior');
    igual(w.modoKWin, 'cima');
    """)


@caso
def metade_sem_margem():
    js(UMA, "registros['Pomar Esquerda'].f(); igual(w.tile.padding, 0); igual(geo(w), {x: 0, y: 26, width: 640, height: 708});",
       config={'Margens': False})


@caso
def preencher_centralizar_retornar():
    js(UMA, """
    registros['Pomar Preencher'].f();
    igual(geo(w), {x: 6, y: 32, width: 1268, height: 696}, 'preencher com margens');
    registros['Pomar Centralizar'].f();
    igual(geo(w), {x: 6, y: 32, width: 1268, height: 696}, 'já no centro');
    registros['Pomar Retornar'].f();
    igual(geo(w), {x: 200, y: 100, width: 800, height: 500}, 'volta ao tamanho livre');
    registros['Pomar Centralizar'].f();
    igual(geo(w), {x: 240, y: 130, width: 800, height: 500}, 'centralizada');
    registros['Pomar Retornar'].f();
    igual(geo(w), {x: 200, y: 100, width: 800, height: 500}, 'volta do centralizar');
    registros['Pomar Esquerda'].f();
    registros['Pomar Centralizar'].f();
    igual(w.tile, null, 'centralizar solta do encaixe');
    igual(geo(w), {x: 326, y: 32, width: 628, height: 696}, 'mesmo tamanho da metade, no centro');
    """)


@caso
def preencher_sem_margens_maximiza():
    js(UMA, """
    registros['Pomar Preencher'].f();
    verdade(chamadas.indexOf('max:Texto:truetrue') >= 0, 'maximizou');
    igual(geo(w), {x: 0, y: 26, width: 1280, height: 708});
    registros['Pomar Retornar'].f();
    igual(geo(w), {x: 200, y: 100, width: 800, height: 500}, 'desmaximizou');
    """, config={'Margens': 'false'})


@caso
def movida_a_mao_esquece_o_anterior():
    js(UMA, """
    registros['Pomar Centralizar'].f();
    w.frameGeometry = {x: 50, y: 60, width: 700, height: 400};
    w.clientFinishUserMovedResized.emit(w);
    registros['Pomar Retornar'].f();
    igual(geo(w), {x: 50, y: 60, width: 700, height: 400}, 'nada para retornar');
    """)


@caso
def organizar_esquerda_direita_e_quartos():
    js("""
    var a = nova('A', {x: 10, y: 50, width: 500, height: 400});
    var b = nova('B', {x: 30, y: 60, width: 500, height: 400});
    var c = nova('C', {x: 50, y: 70, width: 500, height: 400});
    var outra = nova('Monitor', {x: 1400, y: 50, width: 500, height: 400}, {screen: 1});
    workspace._ativa = a;
    """, """
    registros['Pomar Organizar Esquerda e Direita'].f();
    igual(a.tile.modo, 'esquerda', 'a ativa à esquerda');
    igual(c.tile.modo, 'direita', 'a mais recente à direita');
    igual(b.tile, null, 'a terceira fica');
    igual(outra.tile, null, 'outra tela fica');
    verdade(workspace.activeClient === a, 'termina ativa');
    registros['Pomar Organizar Direita e Esquerda'].f();
    igual(a.tile.modo, 'direita'); igual(c.tile.modo, 'esquerda');
    executar('org-quartos', a);
    igual([a.tile.modo, c.tile.modo, b.tile.modo], ['sup-esq', 'sup-dir', 'inf-esq'], 'quartos com 3');
    """)


@caso
def fila_espera_o_foco():
    """No X11 a janela só fica ativa quando o X confirma: o encaixe não pode cair na janela errada."""
    js("""
    var a = nova('A', {x: 10, y: 50, width: 500, height: 400});
    var b = nova('B', {x: 30, y: 60, width: 500, height: 400});
    workspace._ativa = b;
    """, """
    focoAtrasado = true;
    executar('esquerda', a);
    igual(b.tile, null, 'a ativa (B) não é tocada');
    igual(a.tile, null, 'A espera o foco');
    confirmarFoco();
    igual(a.tile.modo, 'esquerda', 'depois do foco');
    // foco negado: a ação é descartada pelo limite de tempo
    focoNegado = true;
    executar('direita', b);
    timerDe(600).disparar();
    igual(b.tile, null, 'B continua solta');
    igual(a.tile.modo, 'esquerda', 'A (ativa) não recebe a ação de B');
    focoNegado = false; focoAtrasado = false;
    executar('cima', b);
    igual(b.tile.modo, 'cima', 'a fila segue depois do descarte');
    """)


@caso
def mover_para_tela_e_tela_cheia():
    js(UMA, """
    executar('tela:1', w);
    igual(enviadas, [['Texto', 1]]);
    registros['Pomar Preencher'].f();
    igual(geo(w), {x: 1286, y: 6, width: 1908, height: 1068}, 'preencher na 2a tela');
    executar('tela-cheia', w); igual(w.fullScreen, true);
    executar('tela-cheia', w); igual(w.fullScreen, false);
    """)


@caso
def margem_no_encaixe_por_arrasto():
    js("""
    var w = nova('Texto', {x: 200, y: 100, width: 800, height: 500});
    """, """
    w.encaixe('direita');                    // o usuário arrastou até a borda direita
    igual(w.tile.padding, 6, 'margem aplicada');
    igual(geo(w), {x: 646, y: 32, width: 628, height: 696});
    var tardia = nova('Nova', {x: 1, y: 1, width: 300, height: 200});
    workspace.clientAdded.emit(tardia);
    tardia.encaixe('inf-esq');
    igual(tardia.tile.padding, 6, 'janela aberta depois');
    var editor = {padding: 4, parent: {toString: function () { return 'KWin::RootTile(0x2)'; }}, relativeGeometry: {x: 0, y: 0, width: .25, height: 1}};
    w.tile = editor; w.tileChanged.emit();
    igual(editor.padding, 4, 'encaixe do editor não muda');
    """)


@caso
def menu_do_botao_verde():
    js("""
    var w = nova('Texto', {x: 200, y: 100, width: 800, height: 500});
    var x = nova('Outra', {x: 100, y: 200, width: 300, height: 300});
    workspace._ativa = x;
    """, """
    var p = ponteiro;
    verdade(p.ativo, 'lendo o ponteiro');
    workspace.cursorPos = {x: 275, y: 118};          // sobre o verde de "Texto"
    p.disparar();
    igual(dbus.length, 0, 'ainda não: 200 ms');
    p.disparar();
    igual(dbus.length, 1, 'abriu depois de 400 ms');
    var d = dbus[0];
    igual(d.slice(0, 4), ['br.pomar.Janelas', '/Janelas', 'br.pomar.Janelas', 'Mostrar']);
    var info = JSON.parse(d[4]);
    igual(info.botao, {x: 268, y: 110, width: 16, height: 16});
    igual(info.telas.length, 2); igual(info.tela, 0); igual(info.janelas, 2); igual(info.voltar, false);
    p.disparar(); p.disparar();
    igual(dbus.length, 1, 'não abre dois');
    d[5]('esquerda');                                  // o usuário escolheu "Metade Esquerda"
    igual(w.tile.modo, 'esquerda', 'aplicada à janela do botão, não à ativa');
    igual(x.tile, null);
    p.disparar(); p.disparar(); p.disparar();
    igual(dbus.length, 1, 'parado no mesmo lugar não reabre');
    workspace.cursorPos = {x: 600, y: 500}; p.disparar();
    workspace.cursorPos = {x: w.frameGeometry.x + 75, y: w.frameGeometry.y + 18}; p.disparar(); p.disparar();
    igual(dbus.length, 2, 'saiu e voltou: reabre');
    igual(JSON.parse(dbus[1][4]).modo, 'esquerda', 'o menu sabe o encaixe atual');
    igual(JSON.parse(dbus[1][4]).voltar, true);
    dbus[1][5]('');                                    // fechou sem escolher
    igual(w.tile.modo, 'esquerda');
    """)


@caso
def menu_desligado_e_movendo():
    js("var w = nova('Texto', {x: 200, y: 100, width: 800, height: 500});",
       "verdade(!ponteiro.ativo, 'sem leitura do ponteiro');", config={'MenuVerde': False})
    js("var w = nova('Texto', {x: 200, y: 100, width: 800, height: 500});", """
    w.clientStartUserMovedResized.emit(w);
    workspace.cursorPos = {x: 275, y: 118};
    ponteiro.disparar(); ponteiro.disparar(); ponteiro.disparar();
    igual(dbus.length, 0, 'arrastando: sem menu');
    w.clientFinishUserMovedResized.emit(w);
    ponteiro.disparar(); ponteiro.disparar();
    igual(dbus.length, 1);
    """)


@caso
def menu_servico_sem_resposta():
    js("var w = nova('Texto', {x: 200, y: 100, width: 800, height: 500});", """
    workspace.cursorPos = {x: 275, y: 118};
    ponteiro.disparar(); ponteiro.disparar();
    igual(dbus.length, 1);
    workspace.cursorPos = {x: 600, y: 500}; ponteiro.disparar();
    workspace.cursorPos = {x: 275, y: 118}; ponteiro.disparar(); ponteiro.disparar();
    igual(dbus.length, 1, 'esperando a resposta');
    timerDe(30000).disparar();                         // o serviço não respondeu
    ponteiro.disparar(); ponteiro.disparar();
    igual(dbus.length, 2, 'volta a abrir');
    """)


# ---------------------------------------------------------------- o menu (PyQt)
INFO = {'botao': {'x': 268, 'y': 110, 'width': 16, 'height': 16}, 'tela': 0, 'janelas': 2, 'voltar': True,
        'telas': [{'x': 0, 'y': 0, 'width': 1280, 'height': 800}], 'telaCheia': False, 'modo': ''}


class TelaFalsa:
    def __init__(self, g, fab='', mod='', nome='VGA-1'):
        self.g, self.f, self.m, self.n = g, fab, mod, nome

    def geometry(self):
        return self.g

    def manufacturer(self):
        return self.f

    def model(self):
        return self.m

    def name(self):
        return self.n


def clicar(m, it):
    c = it.rect.center()
    for tipo in (QMouseEvent.MouseMove, QMouseEvent.MouseButtonRelease):
        ev = QMouseEvent(tipo, c, Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        (m.mouseMoveEvent if tipo == QMouseEvent.MouseMove else m.mouseReleaseEvent)(ev)


def acoes(m):
    return [it.acao for it in m.itens]


@caso
def menu_itens():
    m = J.Menu(dict(INFO))
    assert acoes(m) == ['esquerda', 'direita', 'cima', 'baixo', 'sup-esq', 'sup-dir', 'inf-esq', 'inf-dir',
                        'preencher', 'org-esq-dir', 'org-cima-baixo', 'org-quartos',
                        'tela-cheia', 'centralizar', 'retornar'], acoes(m)
    nomes = {it.acao: it for it in m.itens}
    assert nomes['tela-cheia'].nome == 'Entrar em Tela Cheia'
    assert nomes['esquerda'].atalho == '⌃⌥←' and nomes['preencher'].atalho == '⌃⌥F'
    assert nomes['org-esq-dir'].ativo and not nomes['org-quartos'].ativo, 'quartos pede 3 janelas'
    assert [t for t, _ in m.titulos] == ['Mover e Redimensionar', 'Preencher e Organizar']
    um = J.Menu(dict(INFO, janelas=1, voltar=False, telaCheia=True, modo='direita'))
    it = {i.acao: i for i in um.itens}
    assert not it['org-esq-dir'].ativo and not it['retornar'].ativo
    assert it['tela-cheia'].nome == 'Sair da Tela Cheia'
    assert it['direita'].marcado and not it['esquerda'].marcado
    # sem sobreposição e dentro do menu
    rs = [i.rect for i in m.itens]
    for a in range(len(rs)):
        assert m.rect().contains(rs[a]), rs[a]
        for b in range(a + 1, len(rs)):
            assert not rs[a].intersects(rs[b]), (m.itens[a].acao, m.itens[b].acao)


@caso
def menu_telas():
    telas = [{'x': 0, 'y': 0, 'width': 1280, 'height': 800}, {'x': 1280, 'y': 0, 'width': 1920, 'height': 1080},
             {'x': 3200, 'y': 0, 'width': 1920, 'height': 1080}]
    q = [TelaFalsa(QRect(0, 0, 1280, 800), 'Apple', 'Color LCD'), TelaFalsa(QRect(1280, 0, 1920, 1080), 'LG', 'HDR'),
         TelaFalsa(QRect(3200, 0, 1920, 1080), 'LG', 'HDR')]
    assert J.nomes_telas(telas, q) == ['Apple Color LCD', 'LG HDR (2)', 'LG HDR (3)']
    assert J.nomes_telas(telas[:1], []) == ['Tela 1']
    assert J.nomes_telas(telas[:1], [TelaFalsa(QRect(0, 0, 1280, 800), nome='eDP-1')]) == ['eDP-1']
    m = J.Menu(dict(INFO, telas=telas, tela=1), q)
    assert [i.nome for i in m.itens if i.acao.startswith('tela:')] == ['Mover para Apple Color LCD', 'Mover para LG HDR (3)']
    assert [i.acao for i in m.itens if i.acao.startswith('tela:')] == ['tela:0', 'tela:2']


@caso
def menu_escolha_e_fechamento():
    m = J.Menu(dict(INFO))
    vistos = []
    m.escolheu.connect(vistos.append)
    fechou = []
    m.fechou.connect(lambda: fechou.append(1))
    m.abrir()
    assert m.isVisible()
    clicar(m, {i.acao: i for i in m.itens}['sup-dir'])
    assert vistos == ['sup-dir'] and m.escolha == 'sup-dir' and fechou and not m.isVisible()
    # item desligado não faz nada
    m2 = J.Menu(dict(INFO, voltar=False))
    m2.abrir()
    clicar(m2, {i.acao: i for i in m2.itens}['retornar'])
    assert m2.isVisible() and m2.escolha == ''
    m2.fechar('')
    # o ponteiro sai do menu e do botão por meio segundo: fecha sem escolher
    m3 = J.Menu(dict(INFO))
    m3.abrir()
    dentro = QPoint(275, 118)
    m3._vigiar(dentro)
    assert m3.isVisible()
    for _ in range(4):
        m3._vigiar(QPoint(900, 700))
    assert m3.isVisible(), 'antes de meio segundo continua'
    m3._vigiar(dentro)
    for _ in range(5):
        m3._vigiar(QPoint(900, 700))
    assert not m3.isVisible() and m3.escolha == ''


@caso
def menu_posicao():
    m = J.Menu(dict(INFO))
    p = m.posicionar()
    assert (p.x(), p.y()) == (254, 132), p        # logo abaixo do botão
    tela = QApplication.primaryScreen().availableGeometry()
    m2 = J.Menu(dict(INFO, botao={'x': tela.right() - 20, 'y': tela.bottom() - 30, 'width': 16, 'height': 16}))
    p = m2.posicionar()
    assert p.x() + m2.width() <= tela.right() and p.y() + m2.height() <= tela.bottom(), p
    assert p.y() < tela.bottom() - 30, 'sem espaço embaixo: abre acima'


@caso
def menu_desenho():
    for escuro in ('escuro', 'claro'):
        Path(os.environ['HOME'], '.config').mkdir(exist_ok=True)
        Path(os.environ['HOME'], '.config/macbook-aparencia').write_text(escuro)
        m = J.Menu(dict(INFO, modo='esquerda'))
        m.sob = m.itens[1]
        img = m.grab().toImage()
        assert not img.isNull() and img.width() == m.width()
        fundo = img.pixelColor(m.width() // 2, m.height() - 4)
        assert (fundo.lightness() < 100) == (escuro == 'escuro'), (escuro, fundo.name())
    if os.environ.get('SALVAR'):
        img.save(os.environ['SALVAR'])


@caso
def servico_mostrar():
    s = J.Servico(J.QObject())
    original = J.mostrar
    try:
        J.mostrar = lambda info: 'preencher' if info.get('janelas') else ''
        assert s.Mostrar(json.dumps({'janelas': 2})) == 'preencher'
        assert s.Mostrar('não é json') == ''
        s.aberto = True
        assert s.Mostrar('{}') == '', 'um menu por vez'
        assert s.Ping() == 'ok'
    finally:
        J.mostrar = original


# ---------------------------------------------------------------- ajustes
class Executor:
    def __init__(self):
        self.cfg, self.log = {}, []

    def __call__(self, args):
        self.log.append(args)
        if args[0] == 'kreadconfig5':
            g, k, d = args[args.index('--group') + 1], args[args.index('--key') + 1], args[args.index('--default') + 1]
            return 0, self.cfg.get((g, k), d) + '\n'
        if args[0] == 'kwriteconfig5':
            self.cfg[(args[args.index('--group') + 1], args[args.index('--key') + 1])] = args[-1]
        return 0, ''


@caso
def ajustes_cli():
    e = Executor()
    a = J.Ajustes(e)
    import io
    out = io.StringIO()
    assert J.cli(['estado'], a, out) == 0
    assert out.getvalue().split() == ['arrastar=true', 'barra=true', 'margens=true', 'menu-verde=true',
                                      'duplo-clique=preencher'], out.getvalue()
    assert J.cli(['arrastar', 'nao'], a) == 0
    assert e.cfg[('Windows', 'ElectricBorderTiling')] == 'false'
    assert ['qdbus', 'org.kde.KWin', '/KWin', 'reconfigure'] in e.log
    e.log.clear()
    assert J.cli(['margens', 'nao'], a) == 0
    assert e.cfg[('Script-pomar-janelas', 'Margens')] == 'false'
    assert [x[3] for x in e.log if x[0] == 'qdbus'] == ['org.kde.kwin.Scripting.unloadScript', 'reconfigure',
                                                       'org.kde.kwin.Scripting.start'], 'recarrega o script'
    assert J.cli(['barra', 'nao'], a) == 0 and e.cfg[('Windows', 'ElectricBorderMaximize')] == 'false'
    assert J.cli(['menu-verde', 'nao'], a) == 0 and e.cfg[('Script-pomar-janelas', 'MenuVerde')] == 'false'
    assert J.cli(['duplo-clique', 'minimizar'], a) == 0
    assert e.cfg[('Windows', 'TitlebarDoubleClickCommand')] == 'Minimize'
    out = io.StringIO()
    J.cli(['estado'], a, out)
    assert 'duplo-clique=minimizar' in out.getvalue() and 'arrastar=false' in out.getvalue()
    assert J.cli(['duplo-clique', 'zoom'], a) == 2
    assert J.cli(['margens', 'talvez'], a) == 2
    assert J.cli(['cor', 'sim'], a) == 2
    assert J.cli(['padrao'], a) == 0
    assert e.cfg[('Windows', 'ElectricBorderTiling')] == 'true' and e.cfg[('Script-pomar-janelas', 'Margens')] == 'true'
    assert e.cfg[('Windows', 'TitlebarDoubleClickCommand')] == 'Maximize'


@caso
def arquivos_do_pacote():
    meta = json.loads((AQUI / 'kwin/pomar-janelas/metadata.json').read_text())
    assert meta['KPlugin']['Id'] == 'pomar-janelas' and meta['X-Plasma-MainScript'] == 'code/main.js'
    srv = (AQUI / 'br.pomar.Janelas.service').read_text()
    assert 'Name=br.pomar.Janelas' in srv and 'Exec=/usr/local/bin/macbook-janelas --servico' in srv
    qml = (AQUI / 'contorno/outline.qml').read_text()
    assert 'outline.geometry' in qml and 'radius' in qml
    sh = (AQUI / 'instalar.sh').read_text()
    for t in ('kpackagetool5 -t KWin/Script', 'pomar-janelasEnabled', '/usr/local/share/kwin/outline/plasma/outline.qml',
              'br.pomar.Janelas.service', 'ElectricBorderTiling', 'TitlebarDoubleClickCommand'):
        assert t in sh, t
    assert subprocess.run(['bash', '-n', str(AQUI / 'instalar.sh')]).returncode == 0
    for f in (AQUI / 'janelas.py', AQUI / 'instalar.sh', AQUI / 'kwin/pomar-janelas/contents/code/main.js'):
        assert '/home/' not in f.read_text(), f


def main():
    filtro = os.environ.get('SO', '')
    ok = falhas = pulados = 0
    for c in casos:
        if filtro and filtro not in c.__name__:
            continue
        nome = 'Janelas: ' + c.__name__.replace('_', ' ')
        try:
            c()
            ok += 1
            print('OK    ' + nome, flush=True)
        except unittest_pular as e:
            pulados += 1
            print('OK    %s (pulado: %s)' % (nome, e), flush=True)
        except Exception:
            falhas += 1
            print('FALHA ' + nome, flush=True)
            for linha in traceback.format_exc().strip().splitlines()[-3:]:
                print('        ' + linha, flush=True)
    motor = 'QJSEngine' if QJSEngine else ('node' if NODE else 'nenhum')
    print('== Janelas: %d ok, %d falhas, %d pulados (JS: %s)' % (ok, falhas, pulados, motor), flush=True)
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
