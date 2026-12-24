#!/usr/bin/env python3
"""Testes do Launchpad (launchpad.py), sem tela, com apps de mentira e configuração isolada.
Uso: python3 teste_launchpad.py [caminho/do/launchpad]   SO=trecho roda só os casos com o trecho no nome."""
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
BASE = Path(tempfile.mkdtemp(prefix='teste-launchpad-'))
APPS = BASE / 'applications'
APPS.mkdir()
os.environ['XDG_CONFIG_HOME'] = str(BASE / 'config')
os.environ['MACBOOK_LAUNCHPAD_DIRS'] = str(APPS)
LOG = BASE / 'pkcon.log'
FALSO = BASE / 'pkcon'
FALSO.write_text(f'#!/bin/bash\necho "$*" >> {LOG}\nrm -f {APPS}/jogo-novo.desktop\nexit 0\n')
FALSO.chmod(0o755)
os.environ['MACBOOK_LAUNCHPAD_PKCON'] = str(FALSO)
LP = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name('launchpad.py'))


def desktop(ident, nome, cats='', extra=''):
    (APPS / ident).write_text(f'[Desktop Entry]\nType=Application\nName={nome}\nExec=true\nIcon=nao-existe\n'
                              f'Categories={cats}\n{extra}')


def preparar():
    desktop('arquivos.desktop', 'Arquivos', 'System;FileManager;')
    desktop('google-chrome.desktop', 'Google Chrome', 'Network;WebBrowser;')
    desktop('macbook-calculadora.desktop', 'Calculadora', 'Utility;Calculator;', 'Keywords=contas;matemática;\n')
    desktop('systemsettings.desktop', 'Configurações do Sistema', 'Settings;')
    desktop('org.kde.ark.desktop', 'Ark', 'Utility;Archiving;')
    desktop('org.kde.filelight.desktop', 'Filelight', 'System;')
    desktop('escondido.desktop', 'Escondido', 'Utility;', 'NoDisplay=true\n')
    for n in range(40):
        desktop(f'jogo{n:02d}.desktop', f'Jogo {n:02d}', 'Game;')


casos = []


def caso(f):
    casos.append(f)
    return f


def main():
    from PyQt5.QtCore import QEvent, QPoint, QPointF, Qt
    from PyQt5.QtGui import QColor, QMouseEvent, QWheelEvent
    from PyQt5.QtTest import QTest
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    preparar()
    spec = spec_from_file_location('launchpad', LP, loader=SourceFileLoader('launchpad', str(LP)))
    lpm = module_from_spec(spec)
    spec.loader.exec_module(lpm)
    lancados, avisos, drags = [], [], []
    pacotes = {}
    lpm.pacote_de = lambda arq: pacotes.get(Path(arq).name, 'pacote-base')
    lpm.simular_remocao = lambda p: [p]

    def esperar(cond, t=4.0):
        fim = time.time() + t
        while time.time() < fim:
            app.processEvents()
            if cond():
                return True
            time.sleep(0.01)
        app.processEvents()
        return bool(cond())

    def pausa(s):
        esperar(lambda: False, s)

    estado = {}

    def lp():
        if 'lp' not in estado:
            w = lpm.Launchpad()
            w.lancar = lambda a: lancados.append(a['id'])
            w.confirmar = lambda *a: True
            w.avisar = lambda t: avisos.append(t)
            estado['lp'] = w
        return estado['lp']

    def abrir():
        w = lp()
        if not w.isVisible():
            w.mostrar()
        w.arrasto = None
        w.fecha_pasta()
        w._sair_edicao()
        w.busca.clear()
        w.ir_pagina(0, animar=False)
        w.resize(1440, 900)
        w._posicionar_widgets()
        esperar(lambda: not w.anim_abrir.state())
        w.offset = w.pagina * w.width()
        return w

    def org():
        return json.loads(Path(lpm.CONFIG).read_text())

    def centro(w, p, i):
        return w.rect_icone(w.celula(p, i)).center()

    def ev(w, tipo, pos, botoes=Qt.LeftButton, botao=Qt.LeftButton):
        e = QMouseEvent(tipo, QPointF(pos), botao, botoes, Qt.NoModifier)
        QApplication.sendEvent(w, e)
        app.processEvents()

    def arrastar(w, de, para, segurar=0.0, passos=8):
        ev(w, QEvent.MouseButtonPress, de)
        for k in range(1, passos + 1):
            ev(w, QEvent.MouseMove, de + (para - de) * (k / passos), botao=Qt.NoButton)
            pausa(0.01)
        if segurar:
            pausa(segurar)
            ev(w, QEvent.MouseMove, para + QPointF(1, 0), botao=Qt.NoButton)
        ev(w, QEvent.MouseButtonRelease, para, botoes=Qt.NoButton)

    def clicar(w, pos):
        ev(w, QEvent.MouseButtonPress, pos)
        ev(w, QEvent.MouseButtonRelease, pos, botoes=Qt.NoButton)

    def ids(p=0):
        return [x if isinstance(x, str) else ('pasta:' + x['nome']) for x in lp().org['paginas'][p]]

    @caso
    def busca_mostra_buscar_ao_abrir():
        # o Qt 5 esconde o placeholder de campo centralizado com foco; a Colheita abre com o foco na busca
        w = abrir()
        b = w.busca
        b.setFocus()
        esperar(lambda: b.hasFocus(), 1)
        img = b.grab().toImage()
        claros = sum(1 for x in range(b.width()) for y in range(b.height())
                     if QColor(img.pixel(x, y)).lightness() > 150)
        assert b.text() == '' and claros > 20, f'"Buscar" não aparece no campo vazio (pixels claros: {claros})'

    @caso
    def organizacao_padrao_como_no_mac():
        w = abrir()
        pg = ids()
        assert pg[:4] == ['arquivos.desktop', 'google-chrome.desktop', 'macbook-calculadora.desktop',
                          'systemsettings.desktop'], pg[:5]
        assert pg[4] == 'pasta:Outros', pg[4]
        outros = w.org['paginas'][0][4]['apps']
        assert sorted(outros) == ['org.kde.ark.desktop', 'org.kde.filelight.desktop'], outros
        todos = [x for p in w.org['paginas'] for x in p]
        assert 'escondido.desktop' not in todos, 'app com NoDisplay apareceu'
        assert len(w.org['paginas']) == 2 and len(w.org['paginas'][0]) == lpm.POR_PAGINA
        assert Path(lpm.CONFIG).exists()

    @caso
    def cascata_empurra_para_a_proxima_pagina():
        r = lpm.cascata([list(range(37)), [99], []], por_pagina=35)
        assert [len(p) for p in r] == [35, 3], [len(p) for p in r]
        assert r[1] == [35, 36, 99], r[1]
        assert lpm.cascata([[], []]) == [[]]

    @caso
    def nome_automatico_da_pasta():
        assert lpm.nome_da_pasta([{'cats': ['Game']}, {'cats': ['Game', 'ArcadeGame']}]) == 'Jogos'
        assert lpm.nome_da_pasta([{'cats': ['Office']}, {'cats': ['WordProcessor']}]) == 'Produtividade'
        assert lpm.nome_da_pasta([{'cats': []}, {'cats': []}]) == 'Pasta'

    @caso
    def paginas_roda_pontos_e_cmd_setas():
        w = abrir()
        w.ir_pagina(0, animar=False)
        QApplication.sendEvent(w, QWheelEvent(QPointF(700, 400), QPointF(700, 400), QPoint(0, 0), QPoint(0, -120),
                                              Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
        assert esperar(lambda: w.pagina == 1 and abs(w.offset - w.width()) < 1), (w.pagina, w.offset)
        clicar(w, w.rect_pontos(2)[0].center())
        assert esperar(lambda: w.pagina == 0 and abs(w.offset) < 1), 'clique no ponto não voltou'
        QTest.keyClick(w.busca, Qt.Key_Right, Qt.ControlModifier)
        assert esperar(lambda: w.pagina == 1), 'Cmd+→ não trocou de página'
        QTest.keyClick(w.busca, Qt.Key_Left, Qt.ControlModifier)
        assert esperar(lambda: w.pagina == 0)
        for _ in range(6):   # dois dedos de lado: acompanha e encaixa
            QApplication.sendEvent(w, QWheelEvent(QPointF(700, 400), QPointF(700, 400), QPoint(0, 0),
                                                  QPoint(-120, 0), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase,
                                                  False))
        assert esperar(lambda: w.pagina == 1 and abs(w.offset - w.width()) < 1, 3), (w.pagina, w.offset)
        w.ir_pagina(0, animar=False)

    @caso
    def busca_setas_e_return():
        w = abrir()
        QTest.keyClicks(w.busca, 'matematica')    # palavra-chave, sem acento
        res = w.paginas_exibidas()[0]
        assert res == ['macbook-calculadora.desktop'], res
        w.busca.clear()
        QTest.keyClicks(w.busca, 'ark')            # também acha apps dentro de pastas
        assert w.paginas_exibidas()[0] == ['org.kde.ark.desktop'], w.paginas_exibidas()[0]
        w.busca.clear()
        QTest.keyClicks(w.busca, 'jogo')
        assert len(w.paginas_exibidas()) == 2 and len(w.paginas_exibidas()[0]) == lpm.POR_PAGINA
        QTest.keyClick(w.busca, Qt.Key_Right)
        QTest.keyClick(w.busca, Qt.Key_Down)
        assert w.sel == 1 + lpm.COLS, w.sel
        QTest.keyClick(w.busca, Qt.Key_Return)
        assert lancados[-1:] == ['jogo08.desktop'], lancados[-1:]
        assert esperar(lambda: not w.isVisible()), 'não fechou ao abrir o app'

    @caso
    def esc_em_ordem_e_clique_no_vazio():
        w = abrir()
        QTest.keyClicks(w.busca, 'calc')
        QTest.keyClick(w.busca, Qt.Key_Escape)
        assert w.busca.text() == '' and w.isVisible(), 'Esc com busca deveria só limpar'
        w.abre_pasta(w.org['paginas'][0][4])
        QTest.keyClick(w.busca, Qt.Key_Escape)
        assert w.pasta is None and w.isVisible(), 'Esc deveria fechar a pasta primeiro'
        w.entrar_edicao()
        QTest.keyClick(w.busca, Qt.Key_Escape)
        assert not w.editando and w.isVisible(), 'Esc deveria sair da edição'
        QTest.keyClick(w.busca, Qt.Key_Escape)
        assert esperar(lambda: not w.isVisible()), 'Esc final não fechou'
        w = abrir()
        clicar(w, QPointF(20, 300))
        assert esperar(lambda: not w.isVisible()), 'clique no vazio não fechou'

    @caso
    def clicar_abre_o_app():
        w = abrir()
        clicar(w, centro(w, 0, 1))
        assert lancados[-1:] == ['google-chrome.desktop'], lancados[-1:]

    @caso
    def arrastar_reorganiza_e_salva():
        w = abrir()
        arrastar(w, centro(w, 0, 0), w.celula(0, 3).topLeft() + QPointF(8, 70))
        assert ids()[:4] == ['google-chrome.desktop', 'macbook-calculadora.desktop', 'systemsettings.desktop',
                             'arquivos.desktop'], ids()[:5]
        assert org()['paginas'][0][3] == 'arquivos.desktop', 'ordem não foi salva'
        assert w.editando, 'arrastar deveria entrar no modo de edição, como no Mac'
        QTest.keyClick(w.busca, Qt.Key_Escape)

    @caso
    def soltar_sobre_outro_cria_pasta():
        w = abrir()
        a, b = ids().index('jogo00.desktop'), ids().index('jogo01.desktop')
        arrastar(w, centro(w, 0, a), centro(w, 0, b), segurar=0.6)
        pastas = [x for x in w.org['paginas'][0] if isinstance(x, dict) and x['nome'] == 'Jogos']
        assert pastas and pastas[0]['apps'] == ['jogo01.desktop', 'jogo00.desktop'], [x for x in ids()][:12]
        assert w.pasta is pastas[0] and w.titulo_pasta.isVisible(), 'pasta nova não abriu'
        w.titulo_pasta.setText('Meus Jogos')
        w.titulo_pasta.editingFinished.emit()
        assert any(isinstance(x, dict) and x['nome'] == 'Meus Jogos' for x in org()['paginas'][0]), 'nome não salvo'
        w.fecha_pasta()
        i = ids().index('pasta:Meus Jogos')
        c = ids().index('jogo02.desktop')
        arrastar(w, centro(w, 0, c), centro(w, 0, i), segurar=0.6)       # soltar numa pasta: entra nela
        f = w.org['paginas'][0][ids().index('pasta:Meus Jogos')]
        assert f['apps'][-1] == 'jogo02.desktop', f['apps']
        w.fecha_pasta()
        QTest.keyClick(w.busca, Qt.Key_Escape)

    @caso
    def tirar_da_pasta_e_pasta_de_um_se_desfaz():
        w = abrir()
        i = ids().index('pasta:Meus Jogos')
        clicar(w, centro(w, 0, i))
        assert w.pasta is not None and w.pasta['nome'] == 'Meus Jogos', 'clique não abriu a pasta'
        for _ in range(2):
            c = w.rect_icone(w.celula_pasta(0)).center()
            arrastar(w, c, QPointF(c.x(), 60))
            w.abre_pasta(w.org['paginas'][0][ids().index('pasta:Meus Jogos')]) if 'pasta:Meus Jogos' in ids() \
                else None
        todos = ids()
        assert 'pasta:Meus Jogos' not in todos, 'pasta com um app não se desfez'
        for j in ('jogo00.desktop', 'jogo01.desktop', 'jogo02.desktop'):
            assert any(j in p for p in org()['paginas']), f'{j} sumiu'
        w.fecha_pasta()
        QTest.keyClick(w.busca, Qt.Key_Escape)

    @caso
    def borda_leva_para_a_outra_pagina():
        w = abrir()
        w.ir_pagina(0, animar=False)
        levado = ids()[1]
        de = centro(w, 0, 1)
        ev(w, QEvent.MouseButtonPress, de)
        for k in range(1, 9):
            ev(w, QEvent.MouseMove, de + (QPointF(w.width() - 10, 300) - de) * (k / 8), botao=Qt.NoButton)
        assert esperar(lambda: w.pagina == 1, 2.5), 'segurar na borda não passou de página'
        esperar(lambda: abs(w.offset - w.width()) < 1)
        destino = centro(w, 1, 0) + QPointF(-30, 0)
        ev(w, QEvent.MouseMove, destino, botao=Qt.NoButton)
        pausa(0.1)
        ev(w, QEvent.MouseButtonRelease, destino, botoes=Qt.NoButton)
        assert ids(1)[0] == levado, (levado, ids(1)[:3])
        assert len(w.org['paginas'][0]) == lpm.POR_PAGINA or len(w.org['paginas']) == 2
        QTest.keyClick(w.busca, Qt.Key_Escape)

    @caso
    def app_novo_entra_no_fim_com_ponto_azul():
        w = abrir()
        w.ocultar()
        esperar(lambda: not w.isVisible())
        desktop('jogo-novo.desktop', 'Jogo Novo', 'Game;')
        pacotes['jogo-novo.desktop'] = 'jogo-novo'
        w = abrir()
        assert w.org['paginas'][-1][-1] == 'jogo-novo.desktop', w.org['paginas'][-1][-3:]
        assert 'jogo-novo.desktop' in w.org['novos'], 'sem ponto azul'
        w.ir_pagina(len(w.org['paginas']) - 1, animar=False)
        clicar(w, centro(w, w.pagina, len(w.org['paginas'][-1]) - 1))
        assert lancados[-1:] == ['jogo-novo.desktop'], lancados[-1:]
        assert 'jogo-novo.desktop' not in org()['novos'], 'ponto azul não sumiu ao abrir'

    @caso
    def segurar_treme_e_x_so_em_app_instalado_depois():
        w = abrir()
        antes = len(lancados)
        ev(w, QEvent.MouseButtonPress, centro(w, 0, 1))
        assert esperar(lambda: w.editando, 1.5), 'segurar não entrou no modo de edição'
        ev(w, QEvent.MouseButtonRelease, centro(w, 0, 1), botoes=Qt.NoButton)
        assert len(lancados) == antes, 'segurar abriu o app'
        assert esperar(lambda: w.removiveis == {'jogo-novo.desktop'}), w.removiveis
        QTest.keyClick(w.busca, Qt.Key_Escape)

    @caso
    def x_apaga_pelo_pkcon():
        w = abrir()
        w.entrar_edicao()
        assert esperar(lambda: 'jogo-novo.desktop' in w.removiveis)
        p = len(w.org['paginas']) - 1
        w.ir_pagina(p, animar=False)
        i = w.org['paginas'][p].index('jogo-novo.desktop')
        clicar(w, w.rect_x(w.rect_icone(w.celula(p, i))).center())
        assert esperar(lambda: LOG.exists() and 'remove --noninteractive --plain jogo-novo' in LOG.read_text())
        assert esperar(lambda: 'jogo-novo.desktop' not in [x for pg in w.org['paginas'] for x in pg]), 'não sumiu'
        QTest.keyClick(w.busca, Qt.Key_Escape)

    @caso
    def option_treme_enquanto_segura():
        w = abrir()
        QTest.keyPress(w.busca, Qt.Key_Alt)
        assert w.editando, 'Option não entrou na edição'
        QTest.keyRelease(w.busca, Qt.Key_Alt)
        assert not w.editando, 'soltar Option não saiu da edição'

    @caso
    def arrastar_para_a_dock():
        w = abrir()
        orig = lpm.QDrag.exec_
        lpm.QDrag.exec_ = lambda self, *a: drags.append([u.toLocalFile() for u in self.mimeData().urls()]) or 0
        try:
            de = centro(w, 0, ids().index('google-chrome.desktop'))
            ev(w, QEvent.MouseButtonPress, de)
            for k in range(1, 9):
                ev(w, QEvent.MouseMove, de + (QPointF(de.x(), w.height() - 5) - de) * (k / 8), botao=Qt.NoButton)
        finally:
            lpm.QDrag.exec_ = orig
        assert drags and drags[-1][0].endswith('google-chrome.desktop'), drags
        assert not w.isVisible(), 'o Launchpad deveria sumir para a Dock ficar à vista'
        assert 'google-chrome.desktop' in [x for p in org()['paginas'] for x in p], 'levar à Dock tirou do Launchpad'
        ev(w, QEvent.MouseButtonRelease, QPointF(10, 10), botoes=Qt.NoButton)

    @caso
    def restaurar_organizacao_padrao():
        w = abrir()
        w.ocultar()
        esperar(lambda: not w.isVisible())
        sys.argv = ['macbook-launchpad', '--restaurar']
        lpm.main()
        assert not Path(lpm.CONFIG).exists(), 'não apagou a organização'
        w = abrir()
        assert ids()[:4] == ['arquivos.desktop', 'google-chrome.desktop', 'macbook-calculadora.desktop',
                             'systemsettings.desktop'], ids()[:4]

    @caso
    def app_nosso_entra_no_lugar_do_antigo():
        org = {'versao': 1, 'paginas': [['a.desktop', 'org.kde.elisa.desktop', 'b.desktop'],
                                         [{'id': 'p', 'nome': 'X', 'apps': ['org.kde.discover.desktop', 'c.desktop']}]],
               'novos': []}
        apps = {k: {'nome': k} for k in ('a.desktop', 'b.desktop', 'c.desktop', 'macbook-musica.desktop',
                                         'macbook-loja.desktop')}
        lpm.sincronizar(org, apps)
        assert org['paginas'][0] == ['a.desktop', 'macbook-musica.desktop', 'b.desktop'], org['paginas']
        assert org['paginas'][1][0]['apps'] == ['macbook-loja.desktop', 'c.desktop'], org['paginas']
        assert not org['novos'], 'substituto não deveria ganhar o ponto azul'

    so = os.environ.get('SO', '')
    sel = [c for c in casos if so in c.__name__]
    ok = 0
    for c in sel:
        try:
            c()
            ok += 1
            print(f'OK    launchpad: {c.__name__.replace("_", " ")}')
        except Exception as e:
            print(f'FALHA launchpad: {c.__name__.replace("_", " ")}\n        → {e}')
            if os.environ.get('DEPURAR'):
                traceback.print_exc()
    print(f'== Launchpad: {ok}/{len(sel)} OK')
    shutil.rmtree(BASE, ignore_errors=True)
    return 0 if ok == len(sel) else 1


if __name__ == '__main__':
    sys.exit(main())
