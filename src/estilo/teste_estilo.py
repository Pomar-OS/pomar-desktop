#!/usr/bin/env python3
"""Testes do Estilo dos ícones (sem tela, HOME e temas falsos; nada da sessão real é tocado):
- configuração, Reduzir transparência (opacas), barra lateral, cor de destaque do kdeglobals;
- transformações em SVGs de exemplo (placa clara, placa colorida, placa escura, pasta azul): Escuro,
  Transparente, Tingido e a cor da pasta;
- o tema derivado (index.theme, tamanhos, herança), o cache (segunda vez só do cache; arquivo mudado refaz) e o tempo;
- a linha de comando (macbook-estilo) com um sistema falso: tema aplicado, Dock e Kvantum opacos, desfoque do KWin.
As transformações precisam do numpy (python3-numpy, instalado pelo instalar.sh); sem ele esses testes são pulados.
Uso: python3 teste_estilo.py
"""
import colorsys
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import pomar_estilo as pe  # noqa: E402

try:
    import numpy  # noqa: F401
    TEM_NUMPY = True
except ImportError:
    TEM_NUMPY = False

# Ícones de exemplo, no formato do MacTahoe (placa arredondada de 64×64 com margem e um desenho)
SVG_PLACA = '''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
<rect x="4" y="4" width="56" height="56" rx="13" fill="{placa}"/>
<circle cx="32" cy="32" r="12" fill="{desenho}"/></svg>'''
SVG_PASTA = '''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
<path d="M4 14 h22 l4 5 h30 v35 h-56 z" fill="#5fa8f0"/><rect x="4" y="22" width="56" height="32" fill="#7cc0fa"/></svg>'''
SVG_PEQ = '''<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">
<rect x="1" y="3" width="14" height="11" fill="#6cb4f5"/></svg>'''


def escrever(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(texto)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, 'home')
        self.share = os.path.join(self.tmp, 'share')
        os.makedirs(os.path.join(self.home, '.config'))
        self.env = {k: os.environ.get(k) for k in ('HOME', 'XDG_DATA_DIRS', 'XDG_CACHE_HOME', 'XDG_DATA_HOME')}
        os.environ.update(HOME=self.home, XDG_DATA_DIRS=self.share)
        os.environ.pop('XDG_CACHE_HOME', None)
        os.environ.pop('XDG_DATA_HOME', None)
        self._pastas = pe.pastas_apps
        pe.pastas_apps = lambda: [os.path.join(self.home, '.local', 'share', 'applications'),
                                  os.path.join(self.share, 'applications')]
        pe._cache_cfg.update(mtime=None)

    def tearDown(self):
        pe.pastas_apps = self._pastas
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def config(self, **d):
        c = dict(pe.PADRAO, **d)
        pe.gravar_config(c)
        pe._cache_cfg.update(mtime=None)
        return c

    def tema_falso(self):
        """MacTahoe-light falso: apps (placa clara, colorida, escura), pastas, pasta pequena; .desktop de 3 apps."""
        t = os.path.join(self.share, 'icons', 'MacTahoe-light')
        escrever(os.path.join(t, 'index.theme'), '[Icon Theme]\nName=MacTahoe-light\nInherits=hicolor\n'
                 'Directories=apps/scalable,places/scalable,places/16\n')
        escrever(os.path.join(t, 'apps', 'scalable', 'clara.svg'), SVG_PLACA.format(placa='#f4f4f4', desenho='#1e7bf2'))
        escrever(os.path.join(t, 'apps', 'scalable', 'laranja.svg'), SVG_PLACA.format(placa='#f7821b', desenho='#ffffff'))
        escrever(os.path.join(t, 'apps', 'scalable', 'preta.svg'), SVG_PLACA.format(placa='#1c1c1e', desenho='#ffffff'))
        for n in ('folder', 'folder-documents', 'user-home'):
            escrever(os.path.join(t, 'places', 'scalable', n + '.svg'), SVG_PASTA)
        escrever(os.path.join(t, 'places', 'scalable', 'folder-red.svg'), SVG_PASTA)      # variante de cor: fica fora
        escrever(os.path.join(t, 'places', '16', 'folder.svg'), SVG_PEQ)
        escrever(os.path.join(self.share, 'icons', 'hicolor', 'index.theme'), '[Icon Theme]\nName=hicolor\n')
        escrever(os.path.join(self.share, 'icons', 'hicolor', 'scalable', 'apps', 'proprio.svg'),
                 SVG_PLACA.format(placa='#ffffff', desenho='#34c759'))
        for n, ic in (('a', 'clara'), ('b', 'laranja'), ('c', 'preta'), ('d', 'proprio')):
            escrever(os.path.join(self.share, 'applications', f'{n}.desktop'),
                     f'[Desktop Entry]\nType=Application\nName={n}\nIcon={ic}\n')
        escrever(os.path.join(self.share, 'applications', 'oculto.desktop'),
                 '[Desktop Entry]\nType=Application\nName=x\nIcon=nao-existe\nNoDisplay=true\n')
        return t


class Config(Base):
    def test_padroes_e_valores_invalidos(self):
        self.assertEqual(pe.ler_config(), pe.PADRAO)
        escrever(pe.arquivo_config(), json.dumps({'modo': 'roxo', 'variante': 'x', 'barra_lateral': 'enorme',
                                                  'reduzir_transparencia': 1, 'desconhecida': 3}))
        pe._cache_cfg.update(mtime=None)
        d = pe.ler_config()
        self.assertEqual((d['modo'], d['variante'], d['barra_lateral']), ('padrao', 'auto', 'medio'))
        self.assertIs(d['reduzir_transparencia'], True)
        self.assertNotIn('desconhecida', d)
        escrever(pe.arquivo_config(), '{quebrado')
        pe._cache_cfg.update(mtime=None)
        self.assertEqual(pe.ler_config(), pe.PADRAO)

    def test_opacas_e_barra_lateral(self):
        from PyQt5.QtGui import QColor
        cores = {'fundo': QColor(30, 30, 32, 200), 'cartao': (1, 2, 3, 100), 'texto': QColor(255, 255, 255, 150)}
        self.assertEqual(pe.opacas(cores)['fundo'].alpha(), 200)            # desligado: não muda
        self.config(reduzir_transparencia=True, barra_lateral='grande')
        o = pe.opacas(cores, ('fundo', 'cartao', 'falta'))
        self.assertEqual(o['fundo'].alpha(), 255)
        self.assertEqual(o['cartao'], (1, 2, 3, 255))
        self.assertEqual(o['texto'].alpha(), 150)                            # texto fica como estava
        self.assertEqual(cores['fundo'].alpha(), 200)                        # não altera o original
        self.assertTrue(pe.transparencia_reduzida())
        self.assertEqual(pe.tamanho_barra_lateral(), 24)

    def test_cor_de_destaque(self):
        kg = os.path.join(self.home, '.config', 'kdeglobals')
        self.assertIsNone(pe.cor_destaque())
        escrever(kg, '[General]\nAccentColor=233,84,32\n')
        self.assertEqual(pe.cor_destaque(), (233, 84, 32))
        self.assertEqual(pe.cor_das_pastas(dict(pe.PADRAO)), (233, 84, 32))
        escrever(kg, '[General]\nAccentColor=#3daee9\n')                     # azul: a pasta já é azul
        self.assertIsNone(pe.cor_das_pastas(dict(pe.PADRAO)))
        self.assertEqual(pe.cor_das_pastas(dict(pe.PADRAO, pasta='#ff2d55')), (255, 45, 85))
        self.assertIsNone(pe.cor_das_pastas(dict(pe.PADRAO, pasta='azul')))

    def test_hex(self):
        self.assertEqual(pe.hex_rgb('#f80'), (255, 136, 0))
        self.assertEqual(pe.rgb_hex((255, 136, 0)), '#ff8800')
        with self.assertRaises(ValueError):
            pe.hex_rgb('laranja')


@unittest.skipUnless(TEM_NUMPY, 'sem numpy')
class Transformacoes(Base):
    def setUp(self):
        super().setUp()
        self.t = self.tema_falso()

    def icone(self, nome, tam=128):
        f = pe.resolver(nome, pe.cadeia_temas('MacTahoe-light'))
        self.assertIsNotNone(f, nome)
        return pe.carregar(f, tam)

    @staticmethod
    def px(a, x, y):
        return [float(v) for v in a[y, x]]

    def test_placa(self):
        self.assertEqual(pe.analisar_placa(self.icone('clara'))[0], True)
        self.assertEqual(pe.analisar_placa(self.icone('folder'))[0], False)

    def test_escuro(self):
        a = pe.transf_escuro(self.icone('clara'))
        placa, desenho = self.px(a, 22, 64), self.px(a, 64, 64)
        self.assertLess(sum(placa[:3]) / 3, 0.25)                     # placa branca → grafite
        self.assertGreater(desenho[2], desenho[0] + 0.3)              # desenho azul continua azul
        b = pe.transf_escuro(self.icone('laranja'))
        placa, desenho = self.px(b, 22, 64), self.px(b, 64, 64)
        self.assertLess(sum(placa[:3]) / 3, 0.3)                      # placa laranja → grafite
        self.assertTrue(desenho[0] > desenho[1] > desenho[2])         # desenho branco → laranja
        c = self.icone('preta')
        self.assertLess(abs(pe.transf_escuro(c) - c).max(), 1e-6)     # placa já escura: igual
        self.assertAlmostEqual(self.px(a, 2, 2)[3], 0.0, places=2)    # fora da placa continua transparente

    def test_transparente(self):
        for claro in (True, False):
            a = pe.transf_transparente(self.icone('laranja'), claro)
            placa, desenho = self.px(a, 22, 64), self.px(a, 64, 64)
            h, s, v = colorsys.rgb_to_hsv(*placa[:3])
            self.assertLess(s, 0.12)                                  # sem cor (o vidro é cinza)
            self.assertLess(placa[3], 0.7)                            # vidro translúcido
            self.assertGreater(desenho[3], 0.85)                      # desenho quase opaco
            self.assertGreater(abs(sum(desenho[:3]) - sum(placa[:3])), 0.9)   # e legível

    def test_tingido(self):
        cor = (255, 45, 85)
        alvo = colorsys.rgb_to_hsv(*(c / 255 for c in cor))[0]
        for claro in (True, False):
            a = pe.transf_tingido(self.icone('clara'), cor, claro)
            for x, y in ((22, 64), (64, 64)):
                p = self.px(a, x, y)
                h, s, _ = colorsys.rgb_to_hsv(*p[:3])
                if s > 0.1:
                    self.assertLess(min(abs(h - alvo), 1 - abs(h - alvo)), 0.04)
            placa, desenho = self.px(a, 22, 64), self.px(a, 64, 64)
            if claro:
                self.assertGreater(sum(placa[:3]), sum(desenho[:3]))
            else:
                self.assertLess(sum(placa[:3]), sum(desenho[:3]))

    def test_pasta_na_cor_de_destaque(self):
        a = pe.transf_pasta(self.icone('folder'), (255, 45, 85))
        h, s, _ = colorsys.rgb_to_hsv(*self.px(a, 64, 80)[:3])
        self.assertTrue(h < 0.05 or h > 0.92, h)                      # azul → vermelho
        self.assertGreater(s, 0.3)
        g = pe.transf_pasta(self.icone('folder'), (142, 142, 147))    # grafite: pasta cinza
        self.assertLess(colorsys.rgb_to_hsv(*self.px(g, 64, 80)[:3])[1], 0.05)
        c = self.icone('clara')                                       # placa branca e desenho azul-escuro: só o azul
        self.assertLess(abs(pe.transf_pasta(c, (255, 45, 85))[22, 64] - c[22, 64]).max(), 1e-6)

    def test_tema_e_cache(self):
        self.config(modo='escuro', pasta='#ff2d55')
        nome, est = pe.gerar_tema()
        self.assertEqual(nome, 'Pomar-Estilo-escuro')
        d = os.path.join(self.home, '.local', 'share', 'icons', nome)
        with open(os.path.join(d, 'index.theme'), encoding='utf-8') as fh:
            idx = fh.read()
        self.assertIn('Inherits=MacTahoe-light,hicolor,breeze', idx)
        for t in pe.TAMANHOS_APPS:
            self.assertTrue(os.path.isfile(os.path.join(d, 'apps', str(t), 'laranja.png')), t)
            self.assertIn(f'[apps/{t}]', idx)
        self.assertTrue(os.path.isfile(os.path.join(d, 'apps', '64', 'proprio.png')))     # app do projeto (hicolor)
        self.assertTrue(os.path.isfile(os.path.join(d, 'places', '48', 'folder-documents.png')))
        self.assertTrue(os.path.isfile(os.path.join(d, 'places', '16', 'folder.png')))     # desenho pequeno do tema
        self.assertFalse(os.path.exists(os.path.join(d, 'places', '48', 'folder-red.png')))
        self.assertFalse(os.path.exists(os.path.join(d, 'apps', '48', 'nao-existe.png')))  # NoDisplay: fora
        self.assertEqual(est['cache'] + est['novos'], est['icones'])
        _, est2 = pe.gerar_tema()
        self.assertEqual(est2['novos'], 0)
        self.assertEqual(est2['cache'], est['icones'])
        # o tema (ou a marca) trocou um arquivo: só ele é refeito
        f = os.path.join(self.t, 'apps', 'scalable', 'clara.svg')
        escrever(f, SVG_PLACA.format(placa='#eeeeee', desenho='#ff0000'))
        os.utime(f, (time.time() + 5, time.time() + 5))
        _, est3 = pe.gerar_tema()
        self.assertEqual(est3['novos'], 1)
        # trocar de modo: o tema antigo sai, o novo entra
        self.config(modo='tingido', cor='#62ba46')
        nome2, _ = pe.gerar_tema()
        self.assertFalse(os.path.exists(d))
        self.assertTrue(os.path.isdir(os.path.join(self.home, '.local', 'share', 'icons', nome2)))
        # padrão sem cor de pasta: sem tema derivado
        self.config(modo='padrao', pasta='azul')
        self.assertEqual(pe.gerar_tema()[0], 'MacTahoe-light')
        # padrão com cor de pasta: só as pastas
        self.config(modo='padrao', pasta='#ff2d55')
        nome3, est4 = pe.gerar_tema()
        d3 = os.path.join(self.home, '.local', 'share', 'icons', nome3)
        self.assertFalse(os.path.exists(os.path.join(d3, 'apps')))
        self.assertTrue(os.path.isfile(os.path.join(d3, 'places', '64', 'folder.png')))

    def test_tempo(self):
        """Mesmo sem cache, poucos ícones levam bem menos de um segundo (o cache deixa a segunda vez instantânea)."""
        self.config(modo='transparente')
        t0 = time.time()
        pe.gerar_tema()
        t1 = time.time()
        pe.gerar_tema()
        t2 = time.time()
        self.assertLess(t1 - t0, 5)
        self.assertLess(t2 - t1, t1 - t0)

    def test_previas(self):
        self.config(modo='tingido', cor='#ff9500')
        r = pe.gerar_previas()
        self.assertEqual(sorted(r), sorted(pe.MODOS))
        from PyQt5.QtGui import QImage
        self.assertFalse(QImage(r['tingido']).isNull())


class SistemaFalso(pe.Sistema):
    def __init__(self):
        super().__init__()
        self.cfg = {}

    def rodar(self, *args, esperar=True):
        self.feito.append(list(args))
        return 1, ''

    def kw(self, arquivo, grupo, chave, valor):
        self.cfg[(arquivo, grupo, chave)] = str(valor)

    def avisar(self, servidor, mensagem):   # nunca o Launchpad residente de verdade
        self.feito.append(['avisar', servidor, mensagem])
        return False


@unittest.skipUnless(TEM_NUMPY, 'sem numpy')
class Cli(Base):
    def setUp(self):
        super().setUp()
        self.tema_falso()
        escrever(os.path.join(self.home, '.local', 'share', 'plank', 'themes', 'MacTahoe-Light', 'dock.theme'),
                 '[PlankTheme]\nFillStartColor=245;;245;;245;;150\nFillEndColor=245;;245;;245;;175\n'
                 'OuterStrokeColor=0;;0;;0;;40\n')
        escrever(os.path.join(self.home, '.config', 'Kvantum', 'MacTahoe', 'MacTahoe.kvconfig'),
                 '[%General]\ntranslucent_windows=true\nreduce_menu_opacity=15\nblurring=true\nmenu_shadow_depth=6\n')
        escrever(os.path.join(self.home, '.config', 'Kvantum', 'MacTahoe', 'MacTahoe.svg'), '<svg/>')

    def test_aplicar_e_estado(self):
        s = SistemaFalso()
        self.assertEqual(pe.main(['aplicar', 'tingido', '#62BA46', 'escuro'], s), 0)
        d = pe.ler_config()
        self.assertEqual((d['modo'], d['cor'], d['variante']), ('tingido', '#62ba46', 'escuro'))
        self.assertEqual(s.cfg[('kdeglobals', 'Icons', 'Theme')], 'Pomar-Estilo-tingido')
        self.assertIn(['gsettings', 'set', 'org.gnome.desktop.interface', 'icon-theme', 'Pomar-Estilo-tingido'], s.feito)
        self.assertIn(['plasma-changeicons', 'Pomar-Estilo-tingido'], s.feito)
        # os Apps residentes recarregam os ícones logo depois que o tema do KDE trocou
        i_tema = s.feito.index(['plasma-changeicons', 'Pomar-Estilo-tingido'])
        self.assertIn(['avisar', f'macbook-launchpad-{os.getuid()}', 'recarregar'], s.feito[i_tema:])
        self.assertEqual(pe.main(['aplicar', 'padrao'], s), 0)
        self.assertEqual(s.cfg[('kdeglobals', 'Icons', 'Theme')], 'MacTahoe-light')
        self.assertEqual(pe.main(['estado'], s), 0)

    def test_reduzir_transparencia(self):
        s = SistemaFalso()
        self.assertEqual(pe.main(['reduzir-transparencia', 'sim'], s), 0)
        self.assertEqual(s.cfg[('kwinrc', 'Plugins', 'blurEnabled')], 'false')
        self.assertEqual(s.cfg[('kwinrc', 'Plugins', 'contrastEnabled')], 'false')
        self.assertIn(['qdbus', 'org.kde.KWin', '/Effects', 'org.kde.kwin.Effects.unloadEffect', 'blur'], s.feito)
        dock = os.path.join(self.home, '.local', 'share', 'plank', 'themes', 'Pomar-Opaco-Light', 'dock.theme')
        with open(dock, encoding='utf-8') as fh:
            t = fh.read()
        self.assertIn('FillStartColor=245;;245;;245;;255', t)
        self.assertIn('OuterStrokeColor=0;;0;;0;;40', t)                  # o contorno fica como estava
        self.assertIn(['gsettings', 'set', 'net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/',
                       'theme', 'Pomar-Opaco-Light'], s.feito)
        self.assertEqual(s.cfg[('Kvantum/kvantum.kvconfig', 'General', 'theme')], 'MacTahoe#')
        with open(os.path.join(self.home, '.config', 'Kvantum', 'MacTahoe#', 'MacTahoe#.kvconfig'), encoding='utf-8') as fh:
            kv = fh.read()
        self.assertIn('translucent_windows=false', kv)
        self.assertIn('reduce_menu_opacity=0', kv)
        self.assertIn('menu_shadow_depth=6', kv)
        # desligar: tudo volta (o desfoque segue o nível de efeitos: "leve" fica sem)
        escrever(os.path.join(self.home, '.config', 'macbook-efeitos'), 'leve\n')
        self.assertEqual(pe.main(['reduzir-transparencia', 'nao'], s), 0)
        self.assertEqual(s.cfg[('kwinrc', 'Plugins', 'blurEnabled')], 'false')
        self.assertIn(['kwriteconfig5', '--file', 'kwinrc', '--group', 'Plugins', '--key', 'contrastEnabled', '--delete'],
                      s.feito)
        self.assertEqual(s.cfg[('Kvantum/kvantum.kvconfig', 'General', 'theme')], 'MacTahoe')
        escrever(os.path.join(self.home, '.config', 'macbook-efeitos'), 'medio\n')
        pe.main(['reduzir-transparencia', 'nao'], s)
        self.assertEqual(s.cfg[('kwinrc', 'Plugins', 'blurEnabled')], 'true')

    def test_opcoes_e_erros(self):
        s = SistemaFalso()
        self.assertEqual(pe.main(['barra-lateral', 'pequeno'], s), 0)
        self.assertEqual(pe.tamanho_barra_lateral(), 16)
        self.assertEqual(pe.main(['pasta', '#ff2d55'], s), 0)
        self.assertEqual(pe.ler_config()['pasta'], '#ff2d55')
        self.assertEqual(pe.main(['aplicar', 'roxo'], s), 2)
        self.assertEqual(pe.main(['aplicar', 'tingido', 'azulado'], s), 2)
        self.assertEqual(pe.main(['pasta', 'nada'], s), 2)
        self.assertEqual(pe.main(['voar'], s), 2)
        self.assertEqual(pe.main([], s), 1)


class AvisarLaunchpad(unittest.TestCase):
    """O aviso ao Launchpad vai pelo soquete local do QLocalServer (TMPDIR/nome); sem residente, não falha."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.velho = os.environ.get('TMPDIR')
        os.environ['TMPDIR'] = self.tmp

    def tearDown(self):
        if self.velho is None:
            os.environ.pop('TMPDIR', None)
        else:
            os.environ['TMPDIR'] = self.velho
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_sem_residente(self):
        self.assertFalse(pe.Sistema().avisar('macbook-launchpad-teste', 'recarregar'))

    def test_residente_antigo_nao_recebe(self):
        # sem o marcador, o residente é de uma versão que abriria os Apps com qualquer mensagem
        import socket
        caminho = os.path.join(self.tmp, 'macbook-launchpad-teste')
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(caminho)
        srv.listen(1)
        try:
            self.assertFalse(pe.Sistema().avisar('macbook-launchpad-teste', 'recarregar'))
            escrever(caminho + '.recarregar', '999999999\n')      # PID morto
            self.assertFalse(pe.Sistema().avisar('macbook-launchpad-teste', 'recarregar'))
        finally:
            srv.close()

    def test_chega_ao_soquete(self):
        import socket
        import threading
        caminho = os.path.join(self.tmp, 'macbook-launchpad-teste')
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(caminho)
        srv.listen(1)
        recebido = []

        def ouvir():
            c, _ = srv.accept()
            recebido.append(c.recv(100))
            c.close()
        escrever(caminho + '.recarregar', f'{os.getpid()}\n')
        t = threading.Thread(target=ouvir)
        t.start()
        self.assertTrue(pe.Sistema().avisar('macbook-launchpad-teste', 'recarregar'))
        t.join(3)
        srv.close()
        self.assertEqual(recebido, [b'recarregar'])


class PlankFalso(pe.Sistema):
    """O plank "aberto" responde ao pgrep e leva `sai_em` consultas para sair depois do TERM."""
    def __init__(self, sai_em):
        super().__init__()
        self.aberto, self.termado, self.sai_em = True, False, sai_em

    def rodar(self, *args, esperar=True):
        self.feito.append(list(args))
        if args[0] == 'pgrep':
            if self.termado and self.aberto:
                self.sai_em -= 1
                self.aberto = self.sai_em > 0
            return (0 if self.aberto else 1), ''
        if args[0] == 'pkill':
            self.termado = True
        return 0, ''


class ReiniciarPlank(unittest.TestCase):
    """Trocar o estilo reinicia a Dock sem perder a ordem: TERM (o plank grava dock-items ao sair) e só reabre
    depois que o velho saiu (o plank é instância única: aberto antes, o novo sumiria e a Dock ficaria sem plank)."""
    def abriu(self, s):
        return [c for c in s.feito if c[0] in ('systemd-run', 'plank')]

    def test_espera_sair_antes_de_abrir(self):
        s = PlankFalso(sai_em=5)
        with mock.patch.object(pe.time, 'sleep'):
            pe.reiniciar_plank(s)
        i_term = s.feito.index(['pkill', '-TERM', '-u', str(os.getuid()), '-x', 'plank'])
        i_abre = s.feito.index(self.abriu(s)[0])
        self.assertGreater(len([c for c in s.feito[i_term:i_abre] if c[0] == 'pgrep']), 4)
        self.assertEqual(len(self.abriu(s)), 1)

    def test_travado_nao_abre_um_segundo(self):
        s = PlankFalso(sai_em=10 ** 6)
        with mock.patch.object(pe.time, 'sleep'):
            pe.reiniciar_plank(s)
        self.assertEqual(self.abriu(s), [])

    def test_fechado_fica_fechado(self):
        s = PlankFalso(sai_em=1)
        s.aberto = False
        pe.reiniciar_plank(s)
        self.assertEqual([c[0] for c in s.feito], ['pgrep'])


if __name__ == '__main__':
    unittest.main(verbosity=1)
