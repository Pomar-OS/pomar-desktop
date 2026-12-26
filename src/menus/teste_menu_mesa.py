#!/usr/bin/env python3
"""Testes do menu da Mesa (macbook-menu-mesa), sem tela, numa pasta temporária com kioclient e Plasma falsos.
Uso: python3 teste_menu_mesa.py [caminho/do/menu_mesa.py]     SO=trecho filtra os casos; DEPURAR=1 mostra o erro."""
import os
import shutil
import sys
import tempfile
import traceback
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
BASE = Path(tempfile.mkdtemp(prefix='teste-menu-mesa-'))
MESA = BASE / 'Mesa'
MESA.mkdir()
for k, v in (('MACBOOK_MESA', MESA), ('MACBOOK_PLASMA_LOG', BASE / 'plasma.log'), ('HOME', BASE / 'casa'),
             ('XDG_CONFIG_HOME', BASE / 'config'), ('XDG_DATA_HOME', BASE / 'dados'),
             ('XDG_DATA_DIRS', BASE / 'sistema'), ('XDG_CONFIG_DIRS', BASE / 'etc')):
    os.environ[k] = str(v)
    if k != 'MACBOOK_PLASMA_LOG':
        Path(v).mkdir(parents=True, exist_ok=True)
# o banco de tipos (shared-mime-info) do sistema, sem os aplicativos do sistema
(BASE / 'tipos').mkdir()
if os.path.isdir('/usr/share/mime'):
    os.symlink('/usr/share/mime', BASE / 'tipos' / 'mime')
os.environ['XDG_DATA_DIRS'] = f"{BASE / 'sistema'}:{BASE / 'tipos'}"
# kioclient falso: só anota (a Lixeira de verdade nunca é tocada)
KIO = BASE / 'kioclient-falso'
os.environ['MACBOOK_KIOCLIENT'] = str(KIO)
MM = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name('menu_mesa.py'))
casos = []


def caso(f):
    casos.append(f)
    return f


def apps_falsos():
    a = BASE / 'sistema' / 'applications'
    a.mkdir(parents=True, exist_ok=True)
    (a / 'editor.desktop').write_text('[Desktop Entry]\nType=Application\nName=Editor\nName[pt_BR]=Editor de Texto\n'
                                      'Exec=editor --novo %F\nMimeType=text/plain;\n')
    (a / 'outro.desktop').write_text('[Desktop Entry]\nType=Application\nName=Outro Editor\nExec=outro %u\n'
                                     'MimeType=text/plain;\n')
    (a / 'escondido.desktop').write_text('[Desktop Entry]\nType=Application\nName=Escondido\nExec=x %f\n'
                                         'Hidden=true\nMimeType=text/plain;\n')
    (a / 'mimeinfo.cache').write_text('[MIME Cache]\ntext/plain=outro.desktop;escondido.desktop;editor.desktop;\n')
    (BASE / 'config' / 'mimeapps.list').write_text('[Default Applications]\ntext/plain=editor.desktop\n')


def main():
    from PyQt5.QtCore import QMimeData, QPoint, QUrl
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv[:1])
    spec = spec_from_file_location('menu_mesa', MM, loader=SourceFileLoader('menu_mesa', str(MM)))
    mm = module_from_spec(spec)
    spec.loader.exec_module(mm)
    mm.tema_escuro = lambda: False
    mm.IMPRIMIR = False
    chamadas = []
    mm.executar = lambda *a: chamadas.append(list(a)) or True
    apps_falsos()
    PERTO = mm.macmenu.nome_marca('compartilhar.item', 'Aparelhos por Perto')   # AirDrop na marca apple
    MAIL = mm.macmenu.nome_marca('mail', 'Correio')

    def novo(estado=None):
        e = {'id': 71, 'ordem': 0, 'tamanho': 3, 'espaco': 1, 'previas': True}
        e.update(estado or {})
        return mm.MenuMesa(app, e)

    def log():
        p = BASE / 'plasma.log'
        t = p.read_text() if p.exists() else ''
        p.unlink(missing_ok=True)
        return t

    def kio_chamadas():
        return [c[1:] for c in chamadas if c[0] == str(KIO)]

    def arquivo(nome, texto='oi'):
        c = MESA / nome
        c.write_text(texto)
        return str(c)

    def limpar_mesa():
        for x in MESA.iterdir():
            shutil.rmtree(x) if x.is_dir() and not x.is_symlink() else x.unlink()
        chamadas.clear()
        app.clipboard().clear()

    VAZIA = ['Nova Pasta', '—', 'Obter Informações', '—', 'Alterar Plano de Fundo…', 'Editar Widgets…', '—',
             'Usar Pilhas', ['Ordenar Por', ['Nenhum', 'Ajustar à Grade', '—', 'Nome', 'Tipo', 'Data da Última Abertura',
                                             'Data de Adição', 'Data de Modificação', 'Data de Criação', 'Tamanho',
                                             'Etiquetas']],
             'Limpar', ['Limpar Por', ['Nome', 'Tipo', 'Data de Modificação', 'Data de Criação', 'Tamanho', 'Etiquetas']],
             'Mostrar Opções de Visualização']

    @caso
    def mesa_vazia_igual_ao_mac():
        limpar_mesa()
        t = mm.textos(novo().menu_mesa())
        assert t == VAZIA, t

    @caso
    def sem_icones_nem_atalhos():
        limpar_mesa()
        m = novo().menu_mesa()
        pilha = [m]
        while pilha:
            x = pilha.pop()
            for a in x.actions():
                assert a.icon().isNull() or not a.isIconVisibleInMenu(), a.text()
                assert '\t' not in a.text(), a.text()
                if a.menu():
                    pilha.append(a.menu())

    @caso
    def colar_item_so_com_arquivos_copiados():
        limpar_mesa()
        fora = BASE / 'fora.txt'
        fora.write_text('x')
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(str(fora))])
        app.clipboard().setMimeData(md)
        t = mm.textos(novo().menu_mesa())
        assert t[:6] == ['Nova Pasta', '—', 'Obter Informações', '—', 'Colar Item', '—'], t
        app.clipboard().setText('só texto')
        assert 'Colar Item' not in mm.textos(novo().menu_mesa())

    @caso
    def colar_copia_para_a_mesa_e_numera():
        limpar_mesa()
        fora = BASE / 'nota.txt'
        fora.write_text('x')
        arquivo('nota.txt')
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(str(fora))])
        app.clipboard().setMimeData(md)
        novo().colar()
        k = kio_chamadas()
        assert k == [['copy', QUrl.fromLocalFile(str(fora)).toString(QUrl.FullyEncoded),
                      QUrl.fromLocalFile(str(MESA / 'nota cópia.txt')).toString(QUrl.FullyEncoded)]], k

    @caso
    def estados_de_ordenar_por():
        limpar_mesa()
        t = mm.textos(novo({'ordem': 2}).menu_mesa(), com_estado=True)
        o = dict((x[0], x[1]) for x in t if isinstance(x, list))
        assert '✓Data de Modificação' in o['Ordenar Por'], o
        for x in ('Data da Última Abertura (x)', 'Data de Adição (x)', 'Data de Criação (x)', 'Etiquetas (x)'):
            assert x in o['Ordenar Por'], (x, o)
        assert 'Usar Pilhas (x)' in t and 'Limpar (x)' in t, t   # sem pilhas no Plasma; Limpar só no modo manual

    @caso
    def nenhum_e_ajustar_a_grade_lembrados():
        limpar_mesa()
        log()
        novo().ordenar(-1, 'nenhum')
        assert 'writeConfig("sortMode", -1)' in log()
        o = dict((x[0], x[1]) for x in mm.textos(novo({'ordem': -1}).menu_mesa(), True) if isinstance(x, list))
        assert o['Ordenar Por'][:2] == ['✓Nenhum', 'Ajustar à Grade'], o
        novo().ordenar(-1, 'grade')
        o = dict((x[0], x[1]) for x in mm.textos(novo({'ordem': -1}).menu_mesa(), True) if isinstance(x, list))
        assert o['Ordenar Por'][:2] == ['Nenhum', '✓Ajustar à Grade'], o
        assert 'Limpar' in mm.textos(novo({'ordem': -1}).menu_mesa(), True)

    @caso
    def ordenar_grava_na_mesa_certa():
        log()
        m = novo({'id': 71}).menu_mesa()
        mm.achar(m, 'Ordenar Por', 'Tamanho').trigger()
        t = log()
        assert 'desktopById(71)' in t and 'currentConfigGroup = ["General"]' in t and 'writeConfig("sortMode", 1)' in t, t
        m = novo().menu_mesa()
        mm.achar(m, 'Limpar Por', 'Tipo').trigger()
        assert 'writeConfig("sortMode", 6)' in log()

    @caso
    def limpar_refaz_a_grade():
        log()
        m = novo({'ordem': -1}).menu_mesa()
        mm.achar(m, 'Limpar').trigger()
        assert 'writeConfig("positions", "")' in log()

    @caso
    def nova_pasta_sem_titulo_numerada():
        limpar_mesa()
        a, b = novo(), novo()
        c1 = a.nova_pasta()
        c2 = b.nova_pasta()
        (MESA / 'pasta sem título 3').write_text('')
        c3 = novo().nova_pasta()
        assert [os.path.basename(c) for c in (c1, c2, c3)] == ['pasta sem título', 'pasta sem título 2',
                                                               'pasta sem título 4'], (c1, c2, c3)
        assert all(os.path.isdir(c) for c in (c1, c2, c3))
        assert b.saida == ['renomear-url ' + QUrl.fromLocalFile(c2).toString(QUrl.FullyEncoded)], b.saida

    @caso
    def outras_acoes_da_mesa():
        limpar_mesa()
        m = novo().menu_mesa()
        mm.achar(m, 'Alterar Plano de Fundo…').trigger()
        mm.achar(m, 'Editar Widgets…').trigger()
        mm.achar(m, 'Obter Informações').trigger()
        assert ['systemsettings', 'kcm_macbook_fundo'] in chamadas, chamadas
        # os widgets da Mesa do Pomar (macbook-widgets-mesa), ou o explorador do Plasma sem eles
        assert any('toggleWidgetExplorer' in ' '.join(c) for c in chamadas) \
            or ['macbook-widgets-mesa', '--editar'] in chamadas, chamadas
        assert [str(KIO), 'openProperties', QUrl.fromLocalFile(str(MESA)).toString(QUrl.FullyEncoded)] in chamadas

    @caso
    def usar_pilhas_e_agrupar_por():
        limpar_mesa()
        log()
        e = mm.ler_args(['--mesa', '--pilhas', '0', '--agrupar', 'xyz'])
        assert e['pilhas'] is False and e['agrupar'] == 'tipo', e
        t = mm.textos(novo({'id': 71, 'pilhas': False}).menu_mesa(), com_estado=True)
        assert 'Usar Pilhas' in t and 'Limpar (x)' in t and not any(isinstance(x, list) and x[0] ==
                                                                    'Agrupar Pilhas Por' for x in t), t
        m0 = novo({'id': 71, 'pilhas': False}).menu_mesa()
        mm.achar(m0, 'Usar Pilhas').trigger()
        x = log()
        assert 'desktopById(71)' in x and 'writeConfig("macPilhas", true)' in x, x
        m = novo({'id': 71, 'pilhas': True, 'agrupar': 'adicao'}).menu_mesa()
        t = mm.textos(m, com_estado=True)
        o = dict((x[0], x[1]) for x in t if isinstance(x, list))
        assert '✓Usar Pilhas' in t and 'Limpar' not in t and 'Limpar Por' not in o, t
        assert o['Agrupar Pilhas Por'] == ['Tipo', 'Data da Última Abertura', '✓Data de Adição', 'Data de Modificação',
                                           'Data de Criação', 'Etiquetas'], o
        mm.achar(m, 'Agrupar Pilhas Por', 'Etiquetas').trigger()
        assert 'writeConfig("macPilhasAgrupar", "etiquetas")' in log()
        mm.achar(m, 'Usar Pilhas').trigger()
        assert 'writeConfig("macPilhas", false)' in log()

    @caso
    def opcoes_de_visualizacao_aplicam_na_hora():
        log()
        d = mm.Opcoes(app, {'id': 71, 'ordem': 0, 'tamanho': 3, 'espaco': 1, 'previas': True})
        assert d.tam_txt.text() == '64 × 64', d.tam_txt.text()
        assert d.ordem.currentText() == 'Nome'
        d.tam.setValue(5)
        d.previas.setChecked(False)
        d.esp.setValue(2)
        t = log()
        assert 'writeConfig("iconSize", 5)' in t and 'writeConfig("previews", false)' in t and \
               'writeConfig("labelWidth", 2)' in t, t
        assert d.tam_txt.text() == '128 × 128'
        d.close()

    @caso
    def menu_de_arquivo_igual_ao_mac():
        limpar_mesa()
        a = arquivo('a.txt')
        t = mm.textos(novo().menu_itens([a]))
        esperado = ['Abrir', ['Abrir com', ['Editor de Texto (padrão)', '—', 'Outro Editor', '—', 'Outro…']], '—',
                    'Mover para a Lixeira', '—', 'Obter Informações', 'Renomear', 'Comprimir “a.txt”', 'Duplicar',
                    'Criar Atalho', 'Visualização Rápida', '—', 'Copiar', ['Compartilhar', [PERTO, MAIL]], '—',
                    '[etiquetas]', 'Etiquetas…', '—', ['Ações Rápidas', ['Personalizar…']],
                    ['Serviços', ['Nenhum Serviço Aplicável']]]
        assert t == esperado, t

    @caso
    def compartilhar_por_perto_e_por_email():
        limpar_mesa()
        a = arquivo('a.txt')
        p = MESA / 'Pasta'
        p.mkdir()
        tossbox = bool(mm.shutil.which('macbook-compartilhar'))
        m = novo().menu_itens([a, str(p)])
        x = mm.achar(m, 'Compartilhar', PERTO)
        assert x.isEnabled() == tossbox, 'arquivo e pasta pelo Tossbox'
        assert not mm.achar(m, 'Compartilhar', MAIL).isEnabled(), 'pasta por e-mail'
        chamadas.clear()
        x.trigger()
        if tossbox:
            assert ['macbook-compartilhar', a, str(p)] in chamadas, chamadas
        m = novo().menu_itens([a])
        mm.achar(m, 'Compartilhar', MAIL).trigger()
        if mm.shutil.which('xdg-email'):
            assert ['xdg-email', '--attach', a] in chamadas, chamadas

    @caso
    def menu_de_pasta():
        limpar_mesa()
        p = MESA / 'Projetos'
        p.mkdir()
        t = mm.textos(novo().menu_itens([str(p)]))
        assert t[:3] == ['Abrir', 'Abrir em Nova Aba', '—'], t
        assert ['Serviços', ['Nova Janela do Terminal na Pasta', 'Nova Aba do Terminal na Pasta']] in t, t
        assert 'Comprimir “Projetos”' in t
        m = novo().menu_itens([str(p)])
        mm.achar(m, 'Serviços', 'Nova Aba do Terminal na Pasta').trigger()
        term = 'macbook-terminal' if mm.shutil.which('macbook-terminal') else 'konsole'
        assert [term, '--new-tab', '--workdir', str(p)] in chamadas, chamadas

    @caso
    def selecao_multipla():
        limpar_mesa()
        s = [arquivo('a.txt'), arquivo('b.txt'), arquivo('c.txt')]
        t = mm.textos(novo().menu_itens(s))
        for x in ('Renomear…', 'Comprimir 3 Itens', 'Visualização Rápida de 3 Itens', 'Copiar 3 Itens',
                  'Nova Pasta com Seleção (3 Itens)', '[etiquetas]', 'Mover para a Lixeira', 'Duplicar', 'Criar Atalho'):
            assert x in t, (x, t)
        assert t.index('Abrir') == 0 and 'Renomear' not in t
        nova = novo().pasta_com_selecao(s)
        assert os.path.basename(nova) == 'Nova Pasta com Itens' and os.path.isdir(nova)
        assert kio_chamadas()[-1] == ['move'] + [QUrl.fromLocalFile(c).toString(QUrl.FullyEncoded) for c in s] + \
            [QUrl.fromLocalFile(nova).toString(QUrl.FullyEncoded)], kio_chamadas()

    @caso
    def lixeira_so_pelo_kioclient():
        limpar_mesa()
        s = [arquivo('apagar.txt'), arquivo('outro.txt')]
        m = novo().menu_itens(s)
        mm.achar(m, 'Mover para a Lixeira').trigger()
        assert kio_chamadas() == [['move'] + [QUrl.fromLocalFile(c).toString(QUrl.FullyEncoded) for c in s]
                                  + ['trash:/']], kio_chamadas()
        assert all(os.path.exists(c) for c in s), 'apagou de verdade'
        assert not (BASE / 'dados' / 'Trash').exists()

    @caso
    def duplicar_e_criar_atalho():
        limpar_mesa()
        a = arquivo('foto.jpg')
        arquivo('foto cópia.jpg')
        n = novo().duplicar([a])
        assert [os.path.basename(x) for x in n] == ['foto cópia 2.jpg'], n
        assert kio_chamadas()[-1][0] == 'copy'
        at = novo().criar_atalho([a])
        at2 = novo().criar_atalho([a])
        assert os.path.basename(at[0]) == 'foto.jpg atalho' and os.path.basename(at2[0]) == 'foto.jpg atalho 2', (at, at2)
        assert os.readlink(at[0]) == a

    @caso
    def renomear_um_fica_na_mesa():
        limpar_mesa()
        a = arquivo('x.txt')
        mi = novo()
        mm.achar(mi.menu_itens([a]), 'Renomear').trigger()
        assert mi.saida == ['renomear'], mi.saida

    @caso
    def etiquetas_coloridas():
        limpar_mesa()
        a, b = arquivo('t1.txt'), arquivo('t2.txt')
        if not mm.gravar_etiquetas(a, ['Azul']):
            print('        (sistema de arquivos sem xattr de usuário: caso só de estrutura)')
            return
        assert mm.ler_etiquetas(a) == ['Azul']
        mm.trocar_etiqueta([a, b], 'Vermelho', True)
        assert mm.ler_etiquetas(a) == ['Azul', 'Vermelho'] and mm.ler_etiquetas(b) == ['Vermelho']
        mm.trocar_etiqueta([a, b], 'Vermelho', False)
        assert mm.ler_etiquetas(a) == ['Azul'] and mm.ler_etiquetas(b) == []
        d = mm.EscolherEtiquetas([a])
        assert [n for n, x in d.caixas if x.isChecked()] == ['Azul']

    @caso
    def imagens_acoes_rapidas_e_pdf():
        limpar_mesa()
        from PyQt5.QtGui import QColor, QImage
        img = QImage(40, 30, QImage.Format_RGB32)
        img.fill(QColor('red'))
        a = str(MESA / 'foto.png')
        img.save(a)
        t = mm.textos(novo().menu_itens([a]))
        assert ['Ações Rápidas', ['Girar para a Esquerda', 'Criar PDF']] in t, t
        pdf = novo().criar_pdf([a])
        assert pdf and os.path.basename(pdf) == 'foto.pdf' and open(pdf, 'rb').read(5) == b'%PDF-', pdf
        m = novo().menu_itens([a])
        mm.achar(m, 'Ações Rápidas', 'Girar para a Esquerda').trigger()
        assert ['mogrify', '-auto-orient', '-rotate', '-90', a] in chamadas, chamadas
        t = mm.textos(novo().menu_itens([a]))
        assert ['Serviços', ['Definir Imagem como Plano de Fundo']] in t, t
        mm.achar(novo().menu_itens([a]), 'Serviços', 'Definir Imagem como Plano de Fundo').trigger()
        assert ['macbook-fundo', 'aplicar', a] in chamadas, chamadas

    @caso
    def abrir_com_usa_o_exec_do_app():
        assert mm.comando_app('editor --novo %F', ['/a b', '/c']) == ['editor', '--novo', '/a b', '/c']
        assert mm.comando_app('outro %u %i', ['/a', '/b']) == ['outro', '/a']
        assert mm.comando_app('"/opt/x y/app" --flag', ['/a']) == ['/opt/x y/app', '--flag', '/a']
        padrao, outros = mm.apps_para('text/plain')
        assert padrao['id'] == 'editor.desktop' and [i['id'] for i in outros] == ['outro.desktop'], (padrao, outros)
        limpar_mesa()
        a = arquivo('l.txt')
        m = novo().menu_itens([a])
        mm.achar(m, 'Abrir com', 'Outro Editor').trigger()
        assert ['outro', a] in chamadas, chamadas

    @caso
    def copiar_poe_os_arquivos_na_area_de_transferencia():
        limpar_mesa()
        s = [arquivo('c1.txt'), arquivo('c2.txt')]
        m = novo().menu_itens(s)
        mm.achar(m, 'Copiar 2 Itens').trigger()
        u = [x.toLocalFile() for x in app.clipboard().mimeData().urls()]
        assert u == s, u

    @caso
    def argumentos_da_mesa():
        limpar_mesa()
        a = arquivo('com espaço.txt')
        e = mm.ler_args(['--itens', '--x', '10', '--y', '20.6', '--id', '71', '--t', '123',
                         QUrl.fromLocalFile(a).toString(QUrl.FullyEncoded), 'desktop:/com%20espa%C3%A7o.txt',
                         'file:///nao/existe'])
        assert e['modo'] == 'itens' and e['x'] == 10 and e['y'] == 20 and e['id'] == 71, e
        assert e['itens'] == [a, a], e['itens']
        e = mm.ler_args(['--mesa', '--pasta', QUrl.fromLocalFile(str(MESA)).toString(), '--ordem', '-1',
                         '--tamanho', '9', '--previas', 'false'])
        assert e['pasta'] == str(MESA) and e['ordem'] == -1 and e['tamanho'] == 6 and e['previas'] is False, e

    so = os.environ.get('SO', '')
    @caso
    def um_menu_por_vez_e_menu_esquecido_fecha():
        import subprocess as sp, time
        from PyQt5.QtCore import QTimer
        os.environ['XDG_RUNTIME_DIR'] = str(BASE)
        antigo = sp.Popen([sys.executable, '-c', 'import time; time.sleep(60)', 'macbook-menu-mesa'])
        outro = sp.Popen([sys.executable, '-c', 'import time; time.sleep(60)', 'outro-programa'])
        try:
            arq = Path(mm._arquivo_instancia())
            arq.write_text(str(antigo.pid))
            mm.fechar_menu_anterior()
            antigo.wait(timeout=5)
            assert arq.read_text() == str(os.getpid()), 'o menu novo vira o atual'
            arq.write_text(str(outro.pid))
            mm.fechar_menu_anterior()
            time.sleep(0.3)
            assert outro.poll() is None, 'nunca encerra um processo que não é o menu da Mesa'
            mm.soltar_instancia()
            assert not arq.exists()
        finally:
            for p in (antigo, outro):
                if p.poll() is None:
                    p.kill()
        # menu esquecido: sem o cursor por perto, fecha sozinho
        lib = mm.macmenu
        lib.TEMPO_MENU_ESQUECIDO_MS = 600
        cursor_real = lib.QCursor

        class CursorLonge:
            @staticmethod
            def pos():
                return QPoint(99999, 99999)
        lib.QCursor = CursorLonge
        m = novo().menu_mesa()
        t0 = time.time()
        QTimer.singleShot(5000, m.close)
        try:
            m.mostrar(QPoint(100, 100))
        finally:
            lib.QCursor = cursor_real
            lib.TEMPO_MENU_ESQUECIDO_MS = 30_000
        assert time.time() - t0 < 3, 'o menu esquecido devia fechar sozinho em ~0,6 s'

    sel = [c for c in casos if so in c.__name__]
    ok = 0
    for c in sel:
        try:
            c()
            ok += 1
            print(f'OK    menu-mesa: {c.__name__.replace("_", " ")}')
        except Exception as e:
            print(f'FALHA menu-mesa: {c.__name__.replace("_", " ")}\n        → {e}')
            if os.environ.get('DEPURAR'):
                traceback.print_exc()
    print(f'== Menu da Mesa: {ok}/{len(sel)} OK')
    shutil.rmtree(BASE, ignore_errors=True)
    return 0 if ok == len(sel) else 1


if __name__ == '__main__':
    sys.exit(main())
