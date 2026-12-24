#!/usr/bin/env python3
"""Testes do Palco (sem tela e sem KWin):
- a lógica do script do KWin (kwin/pomar-palco/contents/code/palco.js) no QJSEngine do PyQt5 (ou no node):
  grupos, ordem dos recentes, "Uma de Cada Vez", agrupar, separar, mesa, geometria do palco e da faixa;
- o QML do script carrega com um KWin falso (sintaxe e ligações), se o QtQuick estiver disponível;
- macbook-palco (palco.py) com um sistema falso: ligar/desligar guardam e devolvem HiddenPreviews e o filtro dos
  ícones da mesa, opções e erros.
Uso: python3 teste_palco.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
JS = os.path.join(AQUI, 'kwin', 'pomar-palco', 'contents', 'code', 'palco.js')
sys.path.insert(0, AQUI)
import palco  # noqa: E402

try:
    from PyQt5.QtCore import QCoreApplication
    from PyQt5.QtQml import QJSEngine
    _APP = QCoreApplication.instance() or QCoreApplication([])
except ImportError:
    QJSEngine = None
NODE = shutil.which('node')


def codigo_js():
    with open(JS, encoding='utf-8') as f:
        return '\n'.join(l for l in f.read().split('\n') if not l.startswith('.pragma'))


def js(expr):
    """Roda palco.js + expr e devolve o resultado (JSON)."""
    fonte = codigo_js() + '\nJSON.stringify((function(){ ' + expr + ' })())'
    if QJSEngine is not None:
        m = QJSEngine()
        r = m.evaluate(fonte)
        if r.isError():
            raise AssertionError(r.toString())
        return json.loads(r.toString())
    if NODE:
        r = subprocess.run([NODE, '-e', 'console.log(eval(' + json.dumps(fonte) + '))'], capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(r.stderr)
        return json.loads(r.stdout)
    raise unittest.SkipTest('sem QJSEngine nem node')


JANELAS = '''
var J = [ {chave: "a1", app: "konsole"}, {chave: "b1", app: "okular"}, {chave: "c1", app: "kcalc"},
          {chave: "a2", app: "konsole"} ];
'''


class Logica(unittest.TestCase):
    def test_construir_todas_de_uma_vez(self):
        r = js(JANELAS + '''
            var e = construir(J, "c1", false);
            return {grupos: e.grupos.map(function (g) { return g.janelas; }), ativo: grupoAtivo(e).janelas,
                    plano: plano(e)};''')
        # as janelas do mesmo app ficam juntas; o grupo da janela ativa está no palco
        self.assertEqual(r['ativo'], ['c1'])
        self.assertIn(['a1', 'a2'], r['grupos'])
        self.assertEqual(len(r['grupos']), 3)
        self.assertEqual(r['plano']['mostrar'], ['c1'])
        self.assertEqual(sorted(r['plano']['esconder']), ['a1', 'a2', 'b1'])
        self.assertEqual(r['plano']['ativar'], 'c1')

    def test_uma_de_cada_vez(self):
        r = js(JANELAS + '''
            var e = construir(J, "a2", true);
            return {n: e.grupos.length, ativo: grupoAtivo(e).janelas, faixa: faixa(e).map(function (g) { return g.janelas[0]; })};''')
        self.assertEqual(r['n'], 4)                        # cada janela é um grupo
        self.assertEqual(r['ativo'], ['a2'])
        self.assertEqual(r['faixa'], ['c1', 'b1', 'a1'])   # do mais recente para o mais antigo

    def test_ordem_dos_recentes_e_troca(self):
        r = js(JANELAS + '''
            var e = construir(J, "c1", false);
            var antes = faixa(e).map(function (g) { return g.janelas[0]; });
            var p = trocarPara(e, faixa(e)[1].id);           // clica na segunda miniatura
            var depois = faixa(e).map(function (g) { return g.janelas[0]; });
            return {antes: antes, depois: depois, ativo: grupoAtivo(e).janelas, plano: p};''')
        self.assertEqual(r['antes'], ['a1', 'b1'])          # konsole (a2 mais recente) antes de okular
        self.assertEqual(r['ativo'], ['b1'])
        self.assertEqual(r['depois'], ['c1', 'a1'])         # o que estava no palco vai para o topo da faixa
        self.assertEqual(r['plano']['mostrar'], ['b1'])

    def test_janela_nova_do_mesmo_app_entra_no_grupo(self):
        r = js(JANELAS + '''
            var e = construir(J, "c1", false);
            adicionar(e, {chave: "a3", app: "konsole"}, false);
            return {ativo: grupoAtivo(e).janelas, n: e.grupos.length};''')
        self.assertEqual(r['ativo'], ['a1', 'a2', 'a3'])
        self.assertEqual(r['n'], 3)

    def test_janela_nova_de_outro_app_vai_para_o_palco(self):
        r = js(JANELAS + '''
            var e = construir(J, "c1", false);
            var p = adicionar(e, {chave: "d1", app: "firefox"}, false);
            return {ativo: grupoAtivo(e).janelas, faixa0: faixa(e)[0].janelas, plano: p};''')
        self.assertEqual(r['ativo'], ['d1'])
        self.assertEqual(r['faixa0'], ['c1'])
        self.assertIn('c1', r['plano']['esconder'])

    def test_agrupar_e_separar(self):
        r = js(JANELAS + '''
            var e = construir(J, "c1", false);
            var alvo = faixa(e)[1];                          // okular
            var p = agrupar(e, alvo.id);
            var juntos = grupoAtivo(e).janelas.slice();
            var n1 = e.grupos.length;
            separar(e, "b1");
            return {juntos: juntos, mostrar: p.mostrar, n1: n1, depois: grupoAtivo(e).janelas, n2: e.grupos.length,
                    faixa0: faixa(e)[0].janelas};''')
        self.assertEqual(r['juntos'], ['c1', 'b1'])
        self.assertEqual(sorted(r['mostrar']), ['b1', 'c1'])
        self.assertEqual(r['n1'], 2)
        self.assertEqual(r['depois'], ['c1'])
        self.assertEqual(r['n2'], 3)
        self.assertEqual(r['faixa0'], ['b1'])               # a janela separada vai logo para o topo da faixa

    def test_remover_e_mesa(self):
        r = js(JANELAS + '''
            var e = construir(J, "c1", false);
            remover(e, "c1");                                // fechou a única janela do palco
            var vazio = e.ativo;
            ativar(e, "b1");
            remover(e, "a1");
            var g = grupoDe(e, "a2").janelas;
            var p = mostrarMesa(e);
            return {vazio: vazio, g: g, plano: p, faixa: faixa(e).length};''')
        self.assertIsNone(r['vazio'])                       # o palco fica vazio (não puxa outro grupo)
        self.assertEqual(r['g'], ['a2'])
        self.assertEqual(r['plano']['mostrar'], [])
        self.assertIsNone(r['plano']['ativar'])
        self.assertEqual(r['faixa'], 2)

    def test_faixa_no_maximo_seis(self):
        r = js('''
            var J = []; for (var i = 0; i < 10; i++) J.push({chave: "w" + i, app: "app" + i});
            var e = construir(J, "w9", false);
            return faixa(e).map(function (g) { return g.janelas[0]; });''')
        self.assertEqual(r, ['w8', 'w7', 'w6', 'w5', 'w4', 'w3'])

    def test_geometria(self):
        r = js('''
            var area = {x: 0, y: 26, width: 1280, height: 708};
            var lf = larguraFaixa(area), palco = areaPalco(area, true, 12);
            return {lf: lf, palco: palco,
                    dentro: posicionar({x: 400, y: 100, width: 500, height: 400}, palco),
                    invade: posicionar({x: 20, y: 100, width: 500, height: 400}, palco),
                    grande: posicionar({x: 0, y: 26, width: 1280, height: 708}, palco),
                    minimo: posicionar({x: 0, y: 26, width: 1280, height: 708}, palco, {width: 1200, height: 0}),
                    cobre: cobreFaixa({x: 100, y: 100, width: 300, height: 300}, area),
                    naoCobre: cobreFaixa({x: 400, y: 100, width: 300, height: 300}, area),
                    ys: posicoesFaixa(3, area, 100, 18), solta: [soltouNoPalco(150, area), soltouNoPalco(400, area)],
                    larga: larguraFaixa({x: 0, y: 0, width: 3840, height: 2160}),
                    estreita: larguraFaixa({x: 0, y: 0, width: 800, height: 600})};''')
        self.assertEqual(r['lf'], 166)
        self.assertEqual(r['palco'], {'x': 178, 'y': 38, 'width': 1090, 'height': 684})
        self.assertEqual(r['dentro'], {'x': 400, 'y': 100, 'width': 500, 'height': 400})     # cabe: não mexe
        self.assertEqual(r['invade'], {'x': 473, 'y': 100, 'width': 500, 'height': 400})     # centrado no palco
        self.assertEqual(r['grande'], {'x': 178, 'y': 38, 'width': 1090, 'height': 684})     # encolhe para caber
        self.assertEqual(r['minimo']['width'], 1200)                                        # respeita o mínimo
        self.assertTrue(r['cobre'])
        self.assertFalse(r['naoCobre'])
        self.assertEqual(r['ys'], [212, 330, 448])
        self.assertEqual(r['solta'], [False, True])
        self.assertEqual(r['larga'], 230)
        self.assertEqual(r['estreita'], 150)

    def test_clique_na_mesa(self):
        r = js('''return [cliqueNaMesa("palco", true, 5000), cliqueNaMesa("palco", false, 5000),
                          cliqueNaMesa("sempre", false, 5000), cliqueNaMesa("sempre", true, 100)];''')
        self.assertEqual(r, [True, False, True, False])   # logo depois de fechar a última janela: não conta

    def test_ativar_janela_desconhecida_nao_quebra(self):
        r = js(JANELAS + 'var e = construir(J, "c1", false); var p = ativar(e, "zz"); return p.ativar;')
        self.assertEqual(r, 'c1')


class QmlCarrega(unittest.TestCase):
    """O main.qml compila (sem o KWin: só a sintaxe, pelo QQmlComponent em modo de erro de tipo desconhecido)."""

    def test_sintaxe_qml(self):
        qml = os.path.join(AQUI, 'kwin', 'pomar-palco', 'contents', 'ui', 'main.qml')
        with open(qml, encoding='utf-8') as f:
            texto = f.read()
        # chaves e parênteses equilibrados, fora de textos
        pilha, em_texto = [], None
        for i, ch in enumerate(texto):
            if em_texto:
                if ch == em_texto and texto[i - 1] != '\\':
                    em_texto = None
                continue
            if ch in '"\'':
                em_texto = ch
            elif ch in '({[':
                pilha.append(ch)
            elif ch in ')}]':
                self.assertTrue(pilha, f'fecha sem abrir na posição {i}')
                self.assertEqual('({['[')}]'.index(ch)], pilha.pop(), f'posição {i}')
        self.assertEqual(pilha, [])
        self.assertIn('import "../code/palco.js" as P', texto)
        with open(os.path.join(AQUI, 'kwin', 'pomar-palco', 'metadata.json'), encoding='utf-8') as f:
            meta = json.load(f)
        self.assertEqual(meta['X-Plasma-API'], 'declarativescript')
        self.assertEqual(meta['KPlugin']['Id'], 'pomar-palco')


class SistemaFalso:
    def __init__(self, cfg=None, filtro='0|*'):
        self.cfg = dict(cfg or {})
        self.filtro = filtro
        self.js = []
        self.reconf = 0
        self.carregado = True
        self.carregou = 0

    def ler(self, chave, padrao='', grupo=palco.GRUPO, arquivo='kwinrc'):
        return self.cfg.get((grupo, chave), padrao)

    def gravar(self, chave, valor, grupo=palco.GRUPO, arquivo='kwinrc'):
        if valor is None:
            self.cfg.pop((grupo, chave), None)
        else:
            self.cfg[(grupo, chave)] = str(valor)

    def reconfigurar(self):
        self.reconf += 1

    def plasma(self, js):
        self.js.append(js)
        if 'readConfig' in js:
            return 0, self.filtro + '\n'
        m = __import__('re').search(r'var modo = (\d+), padrao = (".*?");', js)
        if m:
            self.filtro = f'{m.group(1)}|{json.loads(m.group(2))}'
        return 0, ''

    def script_carregado(self):
        return self.carregado

    def carregar_script(self):
        self.carregou += 1
        self.carregado = True
        return True


class Cli(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.antigo = os.environ.get('HOME')
        os.environ['HOME'] = self.home
        self.esperas = []
        self._ligar = palco.ligar
        palco.ligar = lambda sis, espera=0: self._ligar(sis, 0)

    def tearDown(self):
        palco.ligar = self._ligar
        os.environ['HOME'] = self.antigo
        shutil.rmtree(self.home, ignore_errors=True)

    def test_ligar_e_desligar_devolvem_tudo(self):
        s = SistemaFalso({('Compositing', 'HiddenPreviews'): '5'}, filtro='2|*.tmp')
        self.assertEqual(palco.main(['ligar'], s), 0)
        self.assertEqual(s.cfg[('Compositing', 'HiddenPreviews')], '6')
        self.assertEqual(s.cfg[(palco.GRUPO, 'Ativo')], 'true')
        self.assertEqual(s.cfg[(palco.GRUPO, 'HiddenPreviewsAntes')], '5')
        self.assertEqual(s.filtro, f'1|{palco.FILTRO_OCULTO}')          # ícones da mesa escondidos
        self.assertEqual(s.cfg[(palco.GRUPO, 'FiltroMesaAntes')], '2|*.tmp')
        palco.main(['ligar'], s)                                         # de novo: não perde o "antes"
        self.assertEqual(s.cfg[(palco.GRUPO, 'HiddenPreviewsAntes')], '5')
        self.assertEqual(s.cfg[(palco.GRUPO, 'FiltroMesaAntes')], '2|*.tmp')
        self.assertEqual(palco.main(['desligar'], s), 0)
        self.assertEqual(s.cfg[('Compositing', 'HiddenPreviews')], '5')
        self.assertEqual(s.filtro, '2|*.tmp')
        self.assertNotIn((palco.GRUPO, 'HiddenPreviewsAntes'), s.cfg)
        self.assertNotIn((palco.GRUPO, 'FiltroMesaAntes'), s.cfg)
        self.assertEqual(s.cfg[(palco.GRUPO, 'Ativo')], 'false')

    def test_sem_hiddenpreviews_antes_volta_ao_padrao(self):
        s = SistemaFalso()
        palco.main(['alternar'], s)
        self.assertEqual(s.cfg[(palco.GRUPO, 'HiddenPreviewsAntes')], 'padrao')
        palco.main(['alternar'], s)
        self.assertNotIn(('Compositing', 'HiddenPreviews'), s.cfg)

    def test_itens_da_mesa_visiveis_nao_mexe_no_filtro(self):
        s = SistemaFalso({(palco.GRUPO, 'ItensMesa'): 'true'})
        palco.main(['ligar'], s)
        self.assertEqual(s.js, [])
        # mudar a opção com o Palco ligado aplica na hora
        palco.main(['definir', 'itens-mesa', 'nao'], s)
        self.assertEqual(s.filtro, f'1|{palco.FILTRO_OCULTO}')
        palco.main(['definir', 'itens-mesa', 'sim'], s)
        self.assertEqual(s.filtro, '0|*')

    def test_carrega_o_script_se_preciso(self):
        s = SistemaFalso()
        s.carregado = False
        palco.main(['ligar'], s)
        self.assertEqual(s.carregou, 1)

    def test_opcoes_e_estado(self):
        s = SistemaFalso()
        for a, k, v in (('janelas uma', 'Janelas', 'uma'), ('apps-recentes nao', 'AppsRecentes', 'false'),
                        ('clique-mesa sempre', 'CliqueMesa', 'sempre')):
            self.assertEqual(palco.main(['definir'] + a.split(), s), 0)
            self.assertEqual(s.cfg[(palco.GRUPO, k)], v)
        e = palco.estado(s)
        self.assertEqual(e, {'ligado': False, 'janelas': 'uma', 'apps_recentes': False, 'clique_mesa': 'sempre',
                             'itens_mesa': False})
        self.assertGreaterEqual(s.reconf, 3)
        # as linhas de estado usam as chaves e os valores do definir (o que Mesa e Dock lê como palco-<chave>)
        linhas = dict(l.split('=', 1) for l in palco.estado_texto(e).splitlines())
        self.assertEqual(linhas, {'ligado': 'nao', 'janelas': 'uma', 'apps-recentes': 'nao', 'clique-mesa': 'sempre',
                                  'itens-mesa': 'nao'})
        for k, v in linhas.items():
            if k != 'ligado':
                self.assertIn(v, palco.OPCOES[k][1])

    def test_definir_ligado(self):
        s = SistemaFalso()
        self.assertEqual(palco.main(['definir', 'ligado', 'sim'], s), 0)
        self.assertTrue(palco.estado(s)['ligado'])
        self.assertEqual(palco.main(['definir', 'ligado', 'nao'], s), 0)
        self.assertFalse(palco.estado(s)['ligado'])
        self.assertEqual(palco.main(['definir', 'ligado', 'talvez'], s), 2)

    def test_erros(self):
        s = SistemaFalso()
        self.assertEqual(palco.main(['definir', 'janelas', 'duas'], s), 2)
        self.assertEqual(palco.main(['voar'], s), 2)
        self.assertEqual(palco.main([], s), 1)

    def test_escuro_e_reduzir_vao_para_o_script(self):
        os.makedirs(os.path.join(self.home, '.config'))
        with open(os.path.join(self.home, '.config', 'macbook-aparencia'), 'w') as f:
            f.write('escuro\n')
        s = SistemaFalso()
        palco.main(['ligar'], s)
        self.assertEqual(s.cfg[(palco.GRUPO, 'Escuro')], 'true')
        self.assertIn(s.cfg[(palco.GRUPO, 'ReduzirTransparencia')], ('true', 'false'))


if __name__ == '__main__':
    motor = 'QJSEngine' if QJSEngine else ('node' if NODE else 'nenhum')
    print(f'motor JS: {motor}')
    unittest.main(verbosity=1)
