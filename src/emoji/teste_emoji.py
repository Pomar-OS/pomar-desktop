#!/usr/bin/env python3
"""Testes do Emoji e Símbolos, sem tela e sem mexer na sessão (comandos e Área de Transferência falsos).
Uso: python3 teste_emoji.py [caminho/do/emoji_app.py]     SO=trecho filtra os casos."""
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['MACBOOK_EMOJI_FIXO'] = '1'        # sem tela não há foco: não fechar ao "perder o foco"
TMP = tempfile.mkdtemp(prefix='teste-emoji-')
os.environ['HOME'] = TMP
os.environ['XDG_CONFIG_HOME'] = os.path.join(TMP, '.config')
os.environ['XDG_RUNTIME_DIR'] = TMP
APP = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name('emoji_app.py'))
casos = []


def caso(f):
    casos.append(f)
    return f


class Area:
    """Área de Transferência falsa (a do Qt offscreen não guarda formatos)."""
    def __init__(self, texto='anterior'):
        from PyQt5.QtCore import QMimeData
        self.m = QMimeData()
        if texto is not None:
            self.m.setText(texto)
        self.historico = []

    def mimeData(self):
        return self.m

    def setMimeData(self, m):
        self.m = m
        self.historico.append(m.text())

    def clear(self):
        from PyQt5.QtCore import QMimeData
        self.m = QMimeData()
        self.historico.append(None)


class Executor:
    def __init__(self, classe='kate', ativa='4242'):
        self.log = []
        self.classe, self.ativa = classe, ativa

    def __call__(self, args):
        self.log.append(list(args))
        if args[:2] == ['xprop', '-id']:
            return 0, f'WM_CLASS(STRING) = "{self.classe}", "{self.classe.capitalize()}"\n'
        if args[:2] == ['xdotool', 'getactivewindow']:
            return 0, self.ativa + '\n'
        if args[:2] == ['xdotool', 'getwindowgeometry']:
            return 0, 'WINDOW=1\nX=100\nY=100\nWIDTH=800\nHEIGHT=600\nSCREEN=0\n'
        return 0, ''


def main():
    from PyQt5.QtCore import QEvent, QPoint, QRect, QSize, Qt
    from PyQt5.QtGui import QKeyEvent, QMouseEvent
    from PyQt5.QtTest import QTest
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    spec = spec_from_file_location('emoji_app', APP)
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    dados = m.Dados()

    def esperar(ms):
        fim = time.monotonic() + ms / 1000
        while time.monotonic() < fim:
            app.processEvents()
            time.sleep(0.01)

    def novo_estado():
        return m.Estado(tempfile.mkdtemp(dir=TMP))

    def tecla(w, k, texto=''):
        QApplication.sendEvent(w, QKeyEvent(QEvent.KeyPress, k, Qt.NoModifier, texto))

    @caso
    def dados_completos_e_na_ordem_do_unicode():
        assert len(dados.emoji) > 1800, len(dados.emoji)
        assert dados.emoji[0].c == '😀' and dados.emoji[0].pt == 'rosto risonho' and dados.emoji[0].en == 'grinning face'
        assert [g for g in range(8) if dados.grupo(g)] == list(range(8))
        assert dados.grupo(7)[-1].c.startswith('🏴'), dados.grupo(7)[-1]
        assert dados.item('🇧🇷').grupo == 7 and dados.item('🍕').grupo == 2 and dados.item('🐶').grupo == 1
        s = dados.simbolos
        for chave, _, _ in m.LATERAL[3:]:
            assert len(s[chave]) > 10, chave
        assert '→' in [x.c for x in s['setas']] and '€' in [x.c for x in s['moeda']] and '∑' in [x.c for x in s['matematica']]
        assert '⌘' in [x.c for x in s['tecnicos']] and '©' in [x.c for x in s['sinais']] and '★' in [x.c for x in s['marcadores']]

    @caso
    def busca_em_portugues():
        assert dados.buscar('polegar')[0].c == '👍'
        assert dados.buscar('bandeira brasil')[0].c == '🇧🇷'
        assert dados.buscar('Brasil')[0].c == '🇧🇷'
        assert '🍕' in [x.c for x in dados.buscar('pizza')]
        assert '🐱' in [x.c for x in dados.buscar('gato')]
        assert '❤️' in [x.c for x in dados.buscar('coração')[:12]]

    @caso
    def busca_sem_acento_e_pelo_comeco():
        assert [x.c for x in dados.buscar('coracao')] == [x.c for x in dados.buscar('Coração')]
        assert '🎂' in [x.c for x in dados.buscar('aniver')]
        assert dados.buscar('xyzzyqq') == []
        assert dados.buscar('   ') == []

    @caso
    def busca_em_ingles():
        assert dados.buscar('thumbs up')[0].c == '👍'
        assert '🐱' in [x.c for x in dados.buscar('cat face')]
        assert '😂' in [x.c for x in dados.buscar('joy')[:3]]

    @caso
    def busca_de_simbolos_no_visualizador():
        r = [x.c for x in dados.buscar('seta direita', simbolos=True)]
        assert '→' in r, r[:20]
        assert '€' in [x.c for x in dados.buscar('euro', simbolos=True)]
        assert '€' not in [x.c for x in dados.buscar('euro')]           # o popover busca só emoji
        assert dados.buscar('→', simbolos=True)[0].c == '→'

    @caso
    def tons_de_pele():
        it = dados.item('👍')
        assert it.tons == ['👍🏻', '👍🏼', '👍🏽', '👍🏾', '👍🏿'], it.tons
        assert len(dados.item('✌️').tons) == 5 and dados.item('✌🏽') is dados.item('✌️')
        assert not dados.item('😀').tons and not dados.item('🇧🇷').tons
        e = novo_estado()
        g = m.Grade(e)
        assert g.texto_de(it) == '👍'
        e.usar('👍🏽', '👍')
        assert g.texto_de(it) == '👍🏽' and e.recentes[0] == '👍🏽'
        e.usar('👍🏿', '👍')
        assert e.recentes.count('👍🏽') == 0 and e.recentes[0] == '👍🏿'
        e.usar('👍', '👍')
        assert g.texto_de(it) == '👍' and '👍' not in e.tons

    @caso
    def segurar_o_clique_abre_os_tons():
        e = novo_estado()
        p = m.Popover(dados, e)
        p.mostrar(QPoint(10, 10))
        esperar(30)
        g = p.grade
        i = next(k for k, (_, it, _) in enumerate(g.celulas) if it.c == '👍')
        r = g.celulas[i][0]
        abertos = []
        g.pedir_tons.connect(lambda it, ret: abertos.append(it.c))
        QTest.mousePress(g, Qt.LeftButton, Qt.NoModifier, r.center())
        esperar(600)
        assert abertos == ['👍'], abertos
        inseridos = []
        p.inserir.connect(inseridos.append)
        QTest.mouseRelease(g, Qt.LeftButton, Qt.NoModifier, r.center())
        assert inseridos == [], 'soltar depois de segurar não insere'
        p.tons.abrir(dados.item('👍'), QRect(100, 300, 36, 36))
        assert p.tons.opcoes == ['👍', '👍🏻', '👍🏼', '👍🏽', '👍🏾', '👍🏿']
        QTest.mouseRelease(p.tons, Qt.LeftButton, Qt.NoModifier, QPoint(120, 120))   # o soltar do clique que abriu
        assert p.tons.isVisible() and inseridos == [], 'a fileira de tons fica aberta depois de soltar'
        QTest.mouseRelease(p.tons, Qt.LeftButton, Qt.NoModifier, QPoint(6 + 3 * 38 + 19, 25))
        assert inseridos == ['👍🏽'] and e.tons['👍'] == '👍🏽' and not p.isVisible(), (inseridos, e.tons)
        # sem tons: clique rápido insere
        p.mostrar()
        i = next(k for k, (_, it, _) in enumerate(p.grade.celulas) if it.c == '😀')
        QTest.mouseClick(p.grade, Qt.LeftButton, Qt.NoModifier, p.grade.celulas[i][0].center())
        assert inseridos[-1] == '😀', inseridos

    @caso
    def recentes_primeiro_e_iniciais():
        e = novo_estado()
        assert e.usados(18)[0] == '👍' and len(e.usados(18)) == 18      # Mac novo
        e.usar('🍕')
        e.usar('🐶')
        e.usar('🍕')
        assert e.usados(18) == ['🍕', '🐶'], e.usados(18)
        assert e.usos['🍕'] == 2
        e2 = m.Estado(e.arq.parent)                                      # gravado em disco
        assert e2.recentes == ['🍕', '🐶']
        for k in range(50):
            e.usar(chr(0x1F600 + k))
        assert len(e.recentes) == m.MAX_RECENTES
        p = m.Popover(dados, e)
        assert p.grade.secoes[0][0] == 'Usados Frequentemente'
        assert [x.c for x in p.grade.secoes[0][1]][0] == chr(0x1F600 + 49)

    @caso
    def favoritos():
        e = novo_estado()
        assert e.alternar_favorito('→') and e.favorito('→')
        assert not e.alternar_favorito('→') and not e.favorito('→')
        v = m.Visualizador(dados, e)
        v.categoria('favoritos')
        assert v.grade.celulas == [] and v.grade.vazio == 'Nenhum Favorito'
        v.categoria('setas')
        v.grade.selecionar(0)
        assert v.detalhe.item.c == '←' and v.detalhe.fav.texto == 'Adicionar aos Favoritos'
        v.detalhe._favorito()
        assert e.favoritos == ['←'] and v.detalhe.fav.texto == 'Remover dos Favoritos'
        v.categoria('favoritos')
        assert [it.c for _, it, _ in v.grade.celulas] == ['←']

    @caso
    def categorias_do_popover():
        e = novo_estado()
        p = m.Popover(dados, e)
        p.resize(m.Popover.LARGURA, m.Popover.ALTURA)
        p.mostrar(QPoint(0, 0))
        esperar(30)
        titulos = [t for t, _ in p.grade.secoes]
        assert titulos == [n for _, n in m.CATEGORIAS], titulos
        assert p.grade.colunas() == 9, p.grade.colunas()
        p.ir_para(8)
        sb = p.rolagem.verticalScrollBar()
        assert sb.value() > 0 and p.barra.atual == 8
        assert p.grade.celulas[p.grade.sel][1].grupo == 7
        p.ir_para(2)
        assert p.grade.secao_em(sb.value()) == 2, p.grade.secao_em(sb.value())
        assert p.grade.celulas[p.grade.sel][1].grupo == 1

    @caso
    def teclado_setas_enter_esc_e_digitar_busca():
        e = novo_estado()
        p = m.Popover(dados, e)
        p.mostrar(QPoint(0, 0))
        esperar(30)
        g = p.grade
        assert g.sel == 0
        tecla(p.busca, Qt.Key_Right)
        assert g.sel == 1
        tecla(p.busca, Qt.Key_Down)
        assert g.sel == 10, g.sel
        tecla(p.busca, Qt.Key_Up)
        assert g.sel == 1
        tecla(p.busca, Qt.Key_Left)
        assert g.sel == 0
        QTest.keyClicks(p.busca, 'pizza')
        assert p.busca.text() == 'pizza' and g.celulas[0][1].c == '🍕'
        tecla(p.busca, Qt.Key_Right)       # com texto, ← → andam no campo; ↓ entra na grade
        tecla(p.busca, Qt.Key_Down)
        inseridos = []
        p.inserir.connect(inseridos.append)
        p.busca.clear()
        QTest.keyClicks(p.busca, 'pizza')
        tecla(p.busca, Qt.Key_Return)
        assert inseridos == ['🍕'] and not p.isVisible(), 'Enter insere e fecha'
        assert e.recentes[0] == '🍕'
        p.mostrar()
        assert p.busca.text() == '' and p.isVisible()
        tecla(p, Qt.Key_A, 'g')            # digitar com o foco na grade vai para a busca
        assert p.busca.text() == 'g'
        tecla(p.busca, Qt.Key_Escape)
        assert not p.isVisible()

    @caso
    def plano_de_insercao():
        P = m.Insersor.plano
        assert P('→', 77, 'kate') == [['xdotool', 'windowactivate', '--sync', '77'], ('copiar', '→'),
                                      ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'], ('restaurar',)]
        assert P('😀', 77, 'kate') == [['xdotool', 'windowactivate', '--sync', '77'], ('copiar', '😀'),
                                      ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'], ('restaurar',)]
        assert P('😀', 77, 'konsole')[2] == ['xdotool', 'key', '--clearmodifiers', 'ctrl+shift+v']
        assert P('👍🏽', 5, 'xfce4-terminal')[2][-1] == 'ctrl+shift+v'
        assert P('😀', 5, 'google-chrome')[2][-1] == 'ctrl+v'
        assert P('é', 0, '')[0] == ('copiar', 'é')                    # sem janela conhecida: cola onde estiver
        assert P('--help', 3, 'kate')[1] == ('copiar', '--help')       # nada vai na linha de comando

    @caso
    def insercao_com_executor_falso_e_area_restaurada():
        ex = Executor('Chromium-browser')
        area = Area('texto do usuário')
        ins = m.Insersor(executar=ex, area=area, atraso_restaurar=50)
        ins.inserir('🇧🇷', 99)
        assert ['xprop', '-id', '99', 'WM_CLASS'] in ex.log
        assert ['xdotool', 'windowactivate', '--sync', '99'] in ex.log
        assert ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'] in ex.log
        assert area.m.text() == '🇧🇷' and bytes(area.m.data('x-kde-passwordManagerHint')) == b'secret'
        esperar(150)
        assert area.m.text() == 'texto do usuário', area.m.text()
        # Área vazia antes: fica vazia depois
        area2 = Area(None)
        ins2 = m.Insersor(executar=Executor('konsole'), area=area2, atraso_restaurar=30)
        passos = ins2.inserir('😀', 5)
        assert passos[2][-1] == 'ctrl+shift+v'
        esperar(100)
        assert area2.historico == ['😀', None]
        # símbolo do plano básico: também por colar (o Chrome ignora o xdotool type)
        ex3, area3 = Executor('google-chrome'), Area('x')
        ins3 = m.Insersor(executar=ex3, area=area3, atraso_restaurar=30)
        ins3.inserir('∑', 7)
        esperar(100)
        assert ex3.log[-1][-1] == 'ctrl+v' and area3.historico == ['∑', 'x'], area3.historico

    @caso
    def app_guarda_o_alvo_e_insere_nele():
        ex = Executor('kate', ativa='4242')
        area = Area('antes')
        ins = m.Insersor(executar=ex, area=area, atraso_restaurar=30)
        a = m.App(dados, novo_estado(), ins, executar=ex)
        a.comando('popover')
        assert a.popover.isVisible() and a.alvo == 4242
        assert ['xdotool', 'getwindowgeometry', '--shell', '4242'] in ex.log
        a.comando('popover')                       # o atalho de novo fecha
        assert not a.popover.isVisible()
        a.comando('popover')
        QTest.keyClicks(a.popover.busca, 'polegar')
        tecla(a.popover.busca, Qt.Key_Return)
        esperar(200)
        assert ['xdotool', 'windowactivate', '--sync', '4242'] in ex.log
        assert area.historico[0] == '👍' and area.m.text() == 'antes'
        # Visualizador: duplo clique insere e a janela continua aberta
        a.comando('visualizador')
        v = a.visualizador
        assert v.isVisible()
        v.categoria('setas')
        r = v.grade.celulas[1][0]
        QTest.mouseDClick(v.grade, Qt.LeftButton, Qt.NoModifier, r.center())
        esperar(400)
        assert ex.log[-1] == ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'] and area.historico[-2] == '↑', \
            (ex.log[-4:], area.historico)
        assert v.isVisible()
        # a janela ativa que é nossa não vira alvo
        ex.ativa = str(int(v.winId()))
        a._guardar_alvo()
        assert a.alvo == 4242
        a._leu_vigia.__func__  # existe
        a.vigia = type('V', (), {'readAllStandardOutput': lambda s: b'_NET_ACTIVE_WINDOW(WINDOW): window id # 0x1e00004\n'})()
        a._leu_vigia()
        assert a.alvo == 0x1e00004
        v.close()

    @caso
    def visualizador_categorias_previa_e_relacionados():
        e = novo_estado()
        v = m.Visualizador(dados, e)
        v.resize(820, 520)
        v.show()
        esperar(30)
        nomes = [n for _, n, _ in m.LATERAL]
        for n in ('Usados Frequentemente', 'Favoritos', 'Emoji', 'Setas', 'Pontuação', 'Símbolos de Moeda',
                  'Símbolos Matemáticos', 'Letras do Tipo Latino', 'Pictogramas', 'Símbolos Técnicos',
                  'Sinais/Símbolos Padrão', 'Marcadores/Estrelas'):
            assert n in nomes, n
        assert [t for t, _ in v.grade.secoes][0] == 'Carinhas e Pessoas'
        assert v.detalhe.item.c == '😀'
        assert m.ponto_codigo('😀') == 'U+1F600' and m.utf8('😀') == 'F0 9F 98 80'
        rel = [x.c for x in dados.relacionados(dados.item('😀'))]
        assert '😃' in rel and '😀' not in rel
        v.categoria('moeda')
        v.grade.selecionar(next(k for k, (_, it, _) in enumerate(v.grade.celulas) if it.c == '€'))
        assert v.detalhe.item.en == 'EURO SIGN'
        rel = [x.c for x in dados.relacionados(dados.item('→'))]
        assert '⇒' in rel and '→' not in rel, rel
        v.categoria('emoji')
        i = next(k for k, (_, it, _) in enumerate(v.grade.celulas) if it.c == '👋')
        v.grade.selecionar(i)
        assert v.detalhe.variacoes.secoes[0][0] == 'Variações' and len(v.detalhe.variacoes.secoes[0][1]) == 6
        QTest.keyClicks(v.busca, 'euro')
        assert '€' in [it.c for _, it, _ in v.grade.celulas]
        tecla(v.busca, Qt.Key_Escape)
        assert v.busca.text() == '' and v.isVisible()
        v.close()

    @caso
    def posicao_do_popover():
        from PyQt5.QtCore import QRect as R
        tela = R(0, 0, 1440, 900)
        tam = QSize(352, 404)
        p = m.posicao_popover(tam, QPoint(500, 300), R(100, 100, 800, 600), tela)
        assert p == QPoint(472, 316), p                      # abaixo do ponteiro
        p = m.posicao_popover(tam, QPoint(500, 800), R(100, 100, 800, 750), tela)
        assert p.y() + 404 <= 800, p                         # sem espaço embaixo: acima
        p = m.posicao_popover(tam, QPoint(1300, 50), R(100, 100, 800, 600), tela)
        assert abs(p.x() - (100 + 400 - 176)) <= 1 and p.y() == 190, p        # ponteiro fora da janela: no alto dela
        p = m.posicao_popover(tam, QPoint(1430, 10), None, tela)
        assert p.x() + 352 <= 1440 and p.y() >= 30, p

    @caso
    def lancador_sem_qt_e_residente_pelo_socket():
        lanc = APP.with_name('macbook-emoji')
        if not lanc.exists():
            lanc = Path('/usr/local/bin/macbook-emoji')
        texto = lanc.read_text()
        assert 'PyQt5' not in texto.split('"""', 2)[-1], 'o lançador não importa o Qt'
        import socket
        sock = os.path.join(TMP, f'macbook-emoji-{os.getuid()}.sock')
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(sock)
        srv.listen(1)
        t = time.monotonic()
        r = subprocess.run([sys.executable, str(lanc), '--visualizador'], timeout=10,
                           env=dict(os.environ, XDG_RUNTIME_DIR=TMP))
        dt = time.monotonic() - t
        con, _ = srv.accept()
        assert con.recv(100) == b'visualizador' and r.returncode == 0
        assert dt < 1.0, dt
        con.close()
        srv.close()
        os.unlink(sock)
        assert m.caminho_socket() == sock

    @caso
    def desenho_sem_erro_claro_e_escuro():
        e = novo_estado()
        for modo in ('claro', 'escuro'):
            Path(TMP, '.config').mkdir(exist_ok=True)
            Path(TMP, '.config/macbook-aparencia').write_text(modo)
            p = m.Popover(dados, e)
            p.mostrar(QPoint(0, 0))
            img = p.grab()
            assert not img.isNull() and img.width() == m.Popover.LARGURA
            v = m.Visualizador(dados, e)
            v.show()
            v.categoria('latino')
            assert not v.grab().isNull()
            v.close()
            p.esconder()
        Path(TMP, '.config/macbook-aparencia').unlink()

    @caso
    def gerador_reproduz_o_json():
        # só roda onde houver os arquivos do Unicode (no servidor do projeto)
        cldr = os.environ.get('EMOJI_CLDR')
        if not cldr:
            return
        d = json.loads(subprocess.run([sys.executable, '-I', str(APP.with_name('gerar_dados.py')), cldr,
                                       os.environ['EMOJI_TESTE'], os.environ.get('EMOJI_CHARSET', '')],
                                      capture_output=True, text=True, check=True).stdout)
        assert d['emoji'] == json.loads(m.caminho_dados().read_text())['emoji']

    so = os.environ.get('SO', '')
    sel = [c for c in casos if so in c.__name__]
    ok = 0
    for c in sel:
        try:
            c()
            ok += 1
            print(f'OK    emoji: {c.__name__.replace("_", " ")}')
        except Exception as e:
            print(f'FALHA emoji: {c.__name__.replace("_", " ")}\n        → {e!r}')
            if os.environ.get('DEPURAR'):
                traceback.print_exc()
    print(f'== Emoji e Símbolos: {ok}/{len(sel)} OK')
    return 0 if ok == len(sel) else 1


if __name__ == '__main__':
    sys.exit(main())
