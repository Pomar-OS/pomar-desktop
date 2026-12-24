#!/usr/bin/env python3
"""Testes dos módulos extras dos Ajustes (Cantos Ativos, Night Shift, Barra de Menus, Foto do Usuário), sem tela
e sem mexer na sessão: HOME falso, e kreadconfig5/kwriteconfig5/qdbus/systemd-run/busctl trocados por um falso.
Também roda o script do Plasma da Barra de Menus num Plasma de mentira (QJSEngine) e confere a Central de Controle
com o botão do Night Shift.
Uso: python3 teste_ajustes.py            SO=trecho filtra os casos."""
import json
import os
import shutil
import sys
import tempfile
import traceback
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
casos = []


def caso(f):
    casos.append(f)
    return f


def carregar(nome, caminho):
    spec = spec_from_file_location(nome, str(caminho), loader=SourceFileLoader(nome, str(caminho)))
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class KDE:
    """kreadconfig5/kwriteconfig5 sobre um dicionário, e o registro dos outros comandos."""

    def __init__(self):
        self.cfg = {}
        self.log = []
        self.soltos = []
        self.respostas = {}         # prefixo do comando (tupla) -> (código, saída)

    @staticmethod
    def _ler(args):
        arq, grupos, chave, valor, padrao, apagar = None, [], None, None, '', False
        i = 1
        while i < len(args):
            a = args[i]
            if a == '--file':
                arq = args[i + 1]; i += 2
            elif a == '--group':
                grupos.append(args[i + 1]); i += 2
            elif a == '--key':
                chave = args[i + 1]; i += 2
            elif a == '--default':
                padrao = args[i + 1]; i += 2
            elif a == '--':
                valor = args[i + 1]; i += 2
            elif a == '--delete':
                apagar = True; i += 1
            else:
                i += 1
        return (arq, tuple(grupos), chave), valor, padrao, apagar

    def rodar(self, args, entrada=None, t=10):
        args = [str(a) for a in args]
        self.log.append(args)
        if args[0] == 'kreadconfig5':
            k, _, padrao, _ = self._ler(args)
            return 0, self.cfg.get(k, padrao) + '\n'
        if args[0] == 'kwriteconfig5':
            k, v, _, apagar = self._ler(args)
            if apagar:
                self.cfg.pop(k, None)
            else:
                self.cfg[k] = v
            return 0, ''
        for pre, r in self.respostas.items():
            if tuple(args[:len(pre)]) == pre:
                return r
        return 0, ''

    def soltar(self, args):
        self.soltos.append(list(args))
        return True

    def get(self, arq, grupo, chave):
        return self.cfg.get((arq, tuple([grupo] if isinstance(grupo, str) else grupo), chave))

    def cmds(self, nome):
        return [a for a in self.log if a[0] == nome]


class Ambiente:
    """HOME falso + KDE falso, ligado ao pomar_ajustes."""

    def __enter__(self):
        import pomar_ajustes as pa
        self.pa = pa
        self.dir = tempfile.mkdtemp(prefix='teste-ajustes-')
        self.velho = {k: os.environ.get(k) for k in ('HOME', 'XDG_CONFIG_HOME', 'XDG_STATE_HOME')}
        os.environ['HOME'] = self.dir
        os.environ['XDG_CONFIG_HOME'] = self.dir + '/.config'
        os.environ['XDG_STATE_HOME'] = self.dir + '/.local/state'
        self.kde = KDE()
        self._r, self._s = pa.rodar, pa.soltar
        pa.rodar, pa.soltar = self.kde.rodar, self.kde.soltar
        return self

    def __exit__(self, *a):
        self.pa.rodar, self.pa.soltar = self._r, self._s
        for k, v in self.velho.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.dir, ignore_errors=True)
        for k in [k for k in os.environ if k.startswith(('MACBOOK_NS_', 'MACBOOK_CANTOS_', 'MACBOOK_BARRA_',
                                                          'MACBOOK_USUARIO_'))]:
            del os.environ[k]


NS = carregar('night_shift', AQUI / 'nightshift' / 'macbook-night-shift')
CA = carregar('cantos', AQUI / 'cantos' / 'macbook-cantos')
BA = carregar('barra', AQUI / 'barra' / 'macbook-barra')
US = carregar('usuario', AQUI / 'usuario' / 'macbook-usuario')


def js(codigo):
    """Roda JavaScript e devolve o valor da última expressão (texto): QJSEngine, ou o node se faltar o QtQml."""
    try:
        from PyQt5.QtQml import QJSEngine
    except ImportError:
        QJSEngine = None
    if QJSEngine:
        eng = QJSEngine()
        r = eng.evaluate(codigo)
        if r.isError():
            raise AssertionError('erro no JavaScript: ' + r.toString())
        return r.toString()
    node = shutil.which('node') or shutil.which('nodejs')
    if not node:
        raise Pular('sem QtQml nem node')
    import subprocess
    r = subprocess.run([node, '-e', 'const vm = require("vm"); process.stdout.write(String(vm.runInNewContext('
                        + json.dumps(codigo) + ', {})))'], capture_output=True, text=True, timeout=20)
    if r.returncode:
        raise AssertionError('erro no JavaScript: ' + r.stderr[-800:])
    return r.stdout


class Pular(Exception):
    pass


def config(nome):
    return json.loads((Path(os.environ['XDG_CONFIG_HOME']) / nome).read_text())


# ================================================================ Night Shift
@caso
def ns_padrao_desligado_e_kelvin():
    with Ambiente() as a:
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T15:00:00-03:00'
        e = NS.estado()
        assert e['programar'] == 'desligado' and not e['ligado'] and e['rotulo_manual'] == 'Ativar Até Amanhã', e
        assert NS.kelvin(0) == 5800 and NS.kelvin(50) == 4200 and NS.kelvin(100) == 2600 and NS.kelvin(999) == 2600
        NS.principal(['aplicar'])
        assert a.kde.get('kwinrc', 'NightColor', 'Active') == 'false'
        assert a.kde.get('kwinrc', 'NightColor', 'NightTemperature') == '4200'
        # Active vai com o aviso do KConfig (o KWin relê na hora)
        g = a.kde.cmds('gdbus')
        assert g and g[-1][:6] == ['gdbus', 'emit', '--session', '--object-path', '/kwinrc', '--signal'] and \
            g[-1][-1] == '{"NightColor": [b"Active"]}', g


@caso
def ns_personalizado_grava_times_e_sabe_se_e_noite():
    with Ambiente() as a:
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T23:30:00-03:00'
        NS.principal(['programar', 'personalizado', '--de', '21:15', '--ate', '6:30'])
        c = config('macbook-night-shift.json')
        assert c['programar'] == 'personalizado' and c['de'] == '21:15' and c['ate'] == '06:30', c
        g = lambda k: a.kde.get('kwinrc', 'NightColor', k)
        assert (g('Mode'), g('EveningBeginFixed'), g('MorningBeginFixed'), g('Active')) == \
            ('Times', '2115', '0630', 'true'), a.kde.cfg
        e = NS.estado()
        assert e['ligado'] and e['rotulo_manual'] == 'Ativar Até as 06:30' and 'as 06:30' in e['descricao'], e
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T12:00:00-03:00'
        e = NS.estado()
        assert not e['ligado'] and e['descricao'] == 'Será ativado às 21:15', e
        # intervalo no mesmo dia (13:00–15:00)
        cfg = dict(NS.ler_config(), de='13:00', ate='15:00')
        assert NS.noite(cfg, NS.agora())[0] is False
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T14:00:00-03:00'
        assert NS.noite(cfg, NS.agora())[0] is True


@caso
def ns_hora_invalida_e_erro():
    with Ambiente():
        for ruim in (['programar', 'personalizado', '--de', '25:00'], ['programar', 'xx'], ['temperatura', 'x'],
                     ['ativar'], ['nada']):
            try:
                NS.principal(ruim)
            except NS.pa.Erro:
                continue
            raise AssertionError(ruim)


@caso
def ns_ate_amanha_liga_e_agenda_o_fim():
    with Ambiente() as a:
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T15:00:00-03:00'
        NS.principal(['ativar', 'sim'])
        c = config('macbook-night-shift.json')
        assert c['manual'] == {'ligado': True, 'ate': '2026-12-25T07:00:00-03:00'}, c
        g = lambda k: a.kde.get('kwinrc', 'NightColor', k)
        assert g('Mode') == 'Constant' and g('Active') == 'true'
        run = a.kde.cmds('systemd-run')
        assert run and '--on-calendar=2026-12-25 07:00:00' in run[-1] and run[-1][-1] == 'aplicar', run
        assert NS.estado()['ligado'] and NS.estado()['manual']
        # o temporizador dispara: volta a valer a programação (desligado)
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-25T07:00:05-03:00'
        NS.principal(['aplicar'])
        assert g('Active') == 'false' and config('macbook-night-shift.json')['manual']['ate'] == ''
        assert not NS.estado()['ligado']


@caso
def ns_desligar_na_noite_programada_vale_ate_o_fim_dela():
    with Ambiente() as a:
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T23:00:00-03:00'
        NS.principal(['programar', 'personalizado', '--de', '22:00', '--ate', '07:00'])
        assert NS.estado()['ligado']
        NS.principal(['alternar'])
        assert not NS.estado()['ligado']
        assert a.kde.get('kwinrc', 'NightColor', 'Active') == 'false'
        assert config('macbook-night-shift.json')['manual']['ate'] == '2026-12-25T07:00:00-03:00'
        # religar na noite: igual à programação, nada a forçar
        NS.principal(['ativar', 'sim'])
        assert config('macbook-night-shift.json')['manual']['ate'] == ''
        assert a.kde.get('kwinrc', 'NightColor', 'Mode') == 'Times'


@caso
def ns_por_do_sol_usa_o_lugar():
    with Ambiente() as a:
        zonas = Path(a.dir) / 'zone1970.tab'
        zonas.write_text('#x\nBR\t-2332-04637\tAmerica/Sao_Paulo\tSE Brazil\n')
        os.environ.update(MACBOOK_NS_ZONAS=str(zonas), MACBOOK_NS_FUSO='America/Sao_Paulo',
                          MACBOOK_NS_AGORA='2026-12-24T21:00:00-03:00')
        NS.principal(['programar', 'sol'])
        g = lambda k: a.kde.get('kwinrc', 'NightColor', k)
        assert g('Mode') == 'Location' and abs(float(g('LatitudeFixed')) + 23.5333) < 0.01, a.kde.cfg
        e = NS.estado()
        # São Paulo no fim de dezembro: nasce perto das 5h15 e se põe perto das 18h45
        n, p = e['sol']['nascer'], e['sol']['por']
        assert '05:00' <= n <= '05:40' and '18:30' <= p <= '19:10', e['sol']
        assert e['ligado'] and e['rotulo_manual'] == 'Ativar Até o Nascer do Sol' and e['lugar'] == 'Sao Paulo', e
        os.environ['MACBOOK_NS_AGORA'] = '2026-12-24T12:00:00-03:00'
        assert not NS.estado()['ligado']
        # o lugar do Plano de Fundo manda
        (Path(os.environ['XDG_CONFIG_HOME']) / 'macbook-fundo.json').write_text(
            json.dumps({'local': {'lat': 64.1, 'lon': -21.9, 'nome': 'Reykjavík'}}))
        assert NS.estado()['lugar'] == 'Reykjavík'
        # sem lugar nenhum: modo Automatic do KWin
        (Path(os.environ['XDG_CONFIG_HOME']) / 'macbook-fundo.json').unlink()
        os.environ['MACBOOK_NS_FUSO'] = 'Nenhum/Lugar'
        NS.principal(['aplicar'])
        assert g('Mode') == 'Automatic'


@caso
def ns_previa_e_temperatura_pelo_dbus():
    with Ambiente() as a:
        NS.principal(['previa', '100'])
        NS.principal(['temperatura', '20'])
        q = a.kde.cmds('qdbus')
        assert ['qdbus', 'org.kde.KWin', '/ColorCorrect', 'org.kde.kwin.ColorCorrect.preview', '2600'] in q, q
        assert q[-1][-1].endswith('stopPreview')
        assert a.kde.get('kwinrc', 'NightColor', 'NightTemperature') == '5200'
        assert config('macbook-night-shift.json')['temperatura'] == 20


# ================================================================ Cantos Ativos
@caso
def cantos_primeira_vez_le_o_kwin():
    with Ambiente() as a:
        a.kde.cfg[('kwinrc', ('ElectricBorders',), 'BottomRight')] = 'ShowDesktop'
        a.kde.cfg[('kwinrc', ('Effect-overview',), 'BorderActivate')] = '9'
        e = CA.estado()
        assert e['cantos']['BottomRight']['acao'] == 'mesa' and e['cantos']['TopLeft']['acao'] == '-', e['cantos']
        a.kde.cfg[('kwinrc', ('Effect-overview',), 'BorderActivate')] = '7'
        assert CA.estado()['cantos']['TopLeft']['acao'] == 'missioncontrol'
        ids = [x['id'] for x in e['acoes']]
        assert ids[0] == 'missioncontrol' and ids[-1] == '-' and 'mesa' in ids and 'bloquear' in ids, ids


@caso
def cantos_nomes_da_marca():
    with Ambiente():
        if CA.pa.marca is None:
            raise Pular('sem comum/marca.py')
        os.environ['POMAR_MARCA_DIR'] = str(AQUI.parent / 'marca' / 'pomar')
        CA.pa.marca.limpar_cache()
        nomes = {x['id']: x['nome'] for x in CA.acoes(True)}
        assert nomes['missioncontrol'] == 'Panorama' and nomes['launchpad'] == 'Colheita', nomes
        apple = AQUI.parent / 'marca' / 'apple'          # pacote privado: não vai para a cópia pública
        if (apple / 'nomes').is_file():
            os.environ['POMAR_MARCA_DIR'] = str(apple)
            CA.pa.marca.limpar_cache()
            nomes = {x['id']: x['nome'] for x in CA.acoes(True)}
            assert nomes['missioncontrol'] == 'Mission Control' and nomes['launchpad'] == 'Launchpad', nomes
        del os.environ['POMAR_MARCA_DIR']
        CA.pa.marca.limpar_cache()


@caso
def cantos_nativos_vao_para_o_kwin():
    with Ambiente() as a:
        a.kde.cfg[('kwinrc', ('Effect-overview',), 'BorderActivate')] = '2'   # borda direita (de outro ajuste)
        CA.principal(['definir', 'TopLeft', 'missioncontrol'])
        CA.principal(['definir', 'sup-dir', 'janelas'])
        CA.principal(['definir', 'BottomLeft', 'bloquear'])
        g = lambda gr, k: a.kde.get('kwinrc', gr, k)
        assert g('Effect-overview', 'BorderActivate') == '2,7', a.kde.cfg
        assert g('Effect-windowview', 'BorderActivateClass') == '1'
        assert g('ElectricBorders', 'BottomLeft') == 'LockScreen' and g('ElectricBorders', 'BottomRight') == 'ShowDesktop'
        assert g('ElectricBorders', 'TopLeft') == 'None'
        assert g('Plugins', 'pomar-cantosEnabled') == 'false' and g('Script-pomar-cantos', 'Cantos') == ''
        assert ['qdbus', 'org.kde.KWin', '/KWin', 'reconfigure'] in a.kde.log
        # tirar a ação devolve o 9 (nenhuma borda) quando nada mais usa o efeito
        CA.principal(['definir', 'TopRight', '-'])
        assert g('Effect-windowview', 'BorderActivateClass') == '9'


@caso
def cantos_com_tecla_ou_app_vao_para_o_script():
    with Ambiente() as a:
        CA.principal(['definir', 'TopLeft', 'mesa', '--mod', 'cmd,opt'])
        CA.principal(['definir', 'BottomLeft', 'protetor'])
        g = lambda gr, k: a.kde.get('kwinrc', gr, k)
        assert g('ElectricBorders', 'TopLeft') == 'None'
        assert g('Script-pomar-cantos', 'Cantos') == 'TopLeft,BottomLeft', a.kde.cfg
        assert g('Plugins', 'pomar-cantosEnabled') == 'true'
        assert ['qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.start'] in a.kde.log
        e = CA.estado()['cantos']
        assert e['TopLeft']['mod'] == ['opt', 'cmd'] and e['TopLeft']['rotulo'] == '⌥⌘ Mesa', e['TopLeft']
        try:
            CA.principal(['definir', 'TopLeft', 'mesa', '--mod', 'hyper'])
            raise AssertionError('tecla ruim aceita')
        except CA.pa.Erro:
            pass
        try:
            CA.principal(['definir', 'Meio', 'mesa'])
            raise AssertionError('canto ruim aceito')
        except CA.pa.Erro:
            pass


@caso
def cantos_disparar_confere_a_tecla():
    with Ambiente() as a:
        CA.principal(['definir', 'TopLeft', 'mesa', '--mod', 'cmd'])
        CA.principal(['definir', 'TopRight', 'missioncontrol'])
        os.environ['MACBOOK_CANTOS_MASCARA'] = '0'
        assert CA.disparar('TopLeft') == 'sem-tecla' and not a.kde.soltos
        os.environ['MACBOOK_CANTOS_MASCARA'] = str(4 | 8)        # ⌘ e ⌥: não é só ⌘
        assert CA.disparar('TopLeft') == 'sem-tecla'
        os.environ['MACBOOK_CANTOS_MASCARA'] = str(4 | 2)        # ⌘ com Caps Lock ligado vale
        assert CA.disparar('TopLeft') == 'mesa'
        assert a.kde.soltos[-1][-1] == 'Show Desktop', a.kde.soltos
        assert CA.disparar('TopRight') == 'missioncontrol' and a.kde.soltos[-1][-1] == 'Overview'
        assert CA.disparar('BottomLeft') == 'nada'


@caso
def cantos_acoes_extras_e_requer():
    with Ambiente() as a:
        d = Path(a.dir) / 'acoes'
        (d / 'acoes.d').mkdir(parents=True)
        shutil.copy(AQUI / 'cantos' / 'acoes.json', d / 'acoes.json')
        (d / 'acoes.d' / 'notas.json').write_text(json.dumps({'acoes': [
            {'id': 'nota', 'nome': 'Nota Rápida', 'comando': ['sh', '-c', 'true'], 'depois': 'launchpad'},
            {'id': 'falta', 'nome': 'Falta', 'comando': ['x'], 'requer': 'programa-que-nao-existe-123'}]}))
        os.environ['MACBOOK_CANTOS_ACOES'] = str(d)
        ids = [x['id'] for x in CA.acoes()]
        assert ids.index('nota') == ids.index('launchpad') + 1 if 'launchpad' in ids else 'nota' in ids, ids
        assert 'falta' not in ids
        CA.principal(['definir', 'BottomLeft', 'nota'])
        assert CA.disparar('BottomLeft') == 'nota' and a.kde.soltos[-1] == ['sh', '-c', 'true']


@caso
def cantos_padrao_e_script_kwin():
    with Ambiente() as a:
        CA.principal(['definir', 'TopLeft', 'mesa', '--mod', 'shift'])
        CA.principal(['padrao'])
        e = CA.estado()['cantos']
        assert [e[k]['acao'] for k in CA.CANTOS] == ['-', '-', '-', 'mesa'], e
        script = (AQUI / 'cantos' / 'kwin' / 'pomar-cantos' / 'contents' / 'code' / 'main.js').read_text()
        assert 'registerScreenEdge' in script and 'br.pomar.Cantos' in script and 'TopLeft: 7' in script
        # o script num KWin de mentira: registra as bordas da lista e chama o serviço
        r = js('''var reg = [], chamadas = [];
            function readConfig(k, p) { return "TopLeft,BottomRight,Meio"; }
            function registerScreenEdge(b, f) { reg.push(b); f(); }
            function unregisterScreenEdge(b) {}
            function callDBus() { chamadas.push(Array.prototype.slice.call(arguments).join("|")); }
            var options = { configChanged: { connect: function () {} } };
            ''' + script + '; JSON.stringify([reg, chamadas])')
        reg, cham = json.loads(r)
        assert reg == [7, 3], reg
        assert 'br.pomar.Cantos|/Cantos|br.pomar.Cantos|Disparar|TopLeft' in cham and cham[-1].endswith('Ping'), cham


# ================================================================ Barra de Menus
class Plasma:
    """Um Plasma de mentira para rodar o script da barra no QJSEngine."""
    JS = r'''
    function W(type, cfg) { this.type = type; this.cfg = cfg || {}; this.currentConfigGroup = []; this.removed = false;
                            this.geometry = { x: 0 }; }
    W.prototype.readConfig = function (k) { return this.cfg[k]; };
    W.prototype.writeConfig = function (k, v) { this.cfg[this.currentConfigGroup.join("/") + ":" + k] = v; };
    W.prototype.remove = function () { this.removed = true; };
    function Cont(ws) { this.ws = ws; this.currentConfigGroup = []; this.cfg = {}; }
    Cont.prototype.widgets = function (t) {
        var vivos = this.ws.filter(function (w) { return !w.removed; });
        vivos.forEach(function (w, i) { w.geometry = { x: i * 100 }; });
        // como o Plasma: a ordem de widgets() não é a da tela (a da tela é a geometry.x)
        return vivos.slice().reverse().filter(function (w) { return !t || w.type === t; });
    };
    Cont.prototype.readConfig = function (k) { return this.cfg["General:" + k]; };
    Cont.prototype.writeConfig = function (k, v) { this.cfg[this.currentConfigGroup.join("/") + ":" + k] = v; };
    // como o Plasma 5.27: sem x vai para o começo; com x no fim, logo depois da bandeja
    Cont.prototype.addWidget = function (t, x) {
        var w = new W(t);
        this.ws = this.ws.filter(function (v) { return !v.removed; });
        if (x === undefined) { this.ws.unshift(w); return w; }
        var i = 0; for (var j = 0; j < this.ws.length; j++) if (this.ws[j].type === "org.kde.plasma.systemtray") i = j + 1;
        this.ws.splice(i, 0, w); return w;
    };
    var bat = new W("org.kde.plasma.battery");
    var bandeja = new Cont([bat]);
    bandeja.cfg["General:shownItems"] = ["org.kde.plasma.networkmanagement", "Bitwarden"];
    bandeja.cfg["General:hiddenItems"] = ["org.kde.plasma.bluetooth", "org.kde.plasma.volume", "org.kde.plasma.clipboard"];
    var st = new W("org.kde.plasma.systemtray", { SystrayContainmentId: 30 });
    var barra = new Cont([new W("br.projeto.menumaca"), st, new W("org.kde.milou"), new W("br.projeto.central"),
                          new W("br.projeto.notificacoes")]);
    barra.location = "top"; barra.hiding = "none";
    function panels() { return [barra]; }
    function desktopById(i) { return i == 30 ? bandeja : null; }
    var saida = [];
    function print(x) { saida.push(String(x)); }
    '''

    @staticmethod
    def rodar(script):
        r = js(Plasma.JS + script + '''; JSON.stringify({saida: saida, hiding: barra.hiding,
            tipos: barra.widgets().sort(function (a, b) { return a.geometry.x - b.geometry.x; }).map(function (w) { return w.type; }), bandeja: bandeja.cfg, bat: bat.cfg,
            relogio: (barra.widgets("br.projeto.notificacoes")[0] || {cfg: {}}).cfg})''')
        return json.loads(r)


@caso
def barra_padrao_mantem_a_barra_do_projeto():
    with Ambiente() as a:
        os.environ['MACBOOK_BARRA_PLASMA'] = str(Path(a.dir) / 'plasma.js')
        BA.principal(['aplicar'])
        r = Plasma.rodar((Path(a.dir) / 'plasma.js').read_text())
        assert r['saida'] == ['pronto'] and r['hiding'] == 'none', r
        assert r['tipos'] == ['br.projeto.menumaca', 'org.kde.plasma.systemtray', 'org.kde.milou', 'br.projeto.central',
                              'br.projeto.notificacoes'], r['tipos']
        b = r['bandeja']
        assert b['General:shownItems'] == ['Bitwarden', 'org.kde.plasma.networkmanagement'], b
        assert set(b['General:hiddenItems']) == {'org.kde.plasma.clipboard', 'org.kde.plasma.bluetooth',
                                                 'org.kde.plasma.volume', 'org.kde.plasma.keyboardlayout'}, b
        assert r['bat'] == {'General:showPercentage': False}
        assert r['relogio']['General:usar24h'] is True and r['relogio']['General:estilo'] == 'digital'


@caso
def barra_conserta_a_ordem():
    with Ambiente() as a:
        os.environ['MACBOOK_BARRA_PLASMA'] = str(Path(a.dir) / 'plasma.js')
        BA.principal(['aplicar'])
        js = (Path(a.dir) / 'plasma.js').read_text()
        # a Central e o relógio foram parar no começo da barra (como acontece com addWidget sem posição)
        r = Plasma.rodar('''barra.ws = [barra.ws[3], barra.ws[4], barra.ws[0], barra.ws[1], barra.ws[2]];''' + js)
        assert r['tipos'] == ['br.projeto.menumaca', 'org.kde.plasma.systemtray', 'org.kde.milou', 'br.projeto.central',
                              'br.projeto.notificacoes'], r['tipos']


@caso
def barra_itens_ocultar_e_relogio():
    with Ambiente() as a:
        os.environ['MACBOOK_BARRA_PLASMA'] = str(Path(a.dir) / 'plasma.js')
        for args in (['item', 'bluetooth', 'sim'], ['item', 'wifi', 'nao'], ['item', 'farol', 'nao'],
                     ['item', 'bateria', 'nao'], ['porcentagem', 'sim'], ['ocultar', 'sempre'],
                     ['relogio', 'estilo', 'analogico'], ['relogio', '24h', 'nao'], ['relogio', 'segundos', 'sim']):
            BA.principal(args)
        c = config('macbook-barra.json')
        assert c['itens']['bluetooth'] and not c['itens']['wifi'] and c['ocultar'] == 'sempre', c
        r = Plasma.rodar((Path(a.dir) / 'plasma.js').read_text())
        assert r['hiding'] == 'autohide'
        assert r['tipos'][-2:] == ['br.projeto.central', 'br.projeto.notificacoes'] and 'org.kde.milou' not in r['tipos']
        b = r['bandeja']
        assert 'org.kde.plasma.bluetooth' in b['General:shownItems'] and \
            'org.kde.plasma.networkmanagement' in b['General:hiddenItems'] and \
            'org.kde.plasma.battery' in b['General:hiddenItems'], b
        assert r['bat']['General:showPercentage'] is True
        rel = r['relogio']
        assert rel['General:estilo'] == 'analogico' and rel['General:usar24h'] is False and rel['General:mostrarSegundos'] is True
        # o Farol volta antes da Central e do relógio
        BA.principal(['item', 'farol', 'sim'])
        r = Plasma.rodar((Path(a.dir) / 'plasma.js').read_text())
        assert r['tipos'][-3:] == ['org.kde.milou', 'br.projeto.central', 'br.projeto.notificacoes'], r['tipos']


@caso
def barra_erros_e_estado():
    with Ambiente() as a:
        for ruim in (['item', 'relogio2', 'sim'], ['ocultar', 'as-vezes'], ['relogio', 'data', 'ontem'],
                     ['relogio', 'piscar', 'talvez'], ['porcentagem']):
            try:
                BA.principal(ruim)
            except (BA.pa.Erro, ValueError):
                continue
            raise AssertionError(ruim)
        # sem MACBOOK_BARRA_PLASMA e sem Plasma: erro claro (o qdbus falso responde vazio)
        try:
            BA.principal(['item', 'som', 'sim'])
            raise AssertionError('sem Plasma deveria falhar')
        except BA.pa.Erro as e:
            assert 'não respondeu' in str(e)
        assert any(c[:4] == ['qdbus', 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript']
                   for c in a.kde.log)
        e = BA.estado()
        assert e['itens']['som'] is True and 'tem_bateria' in e and e['nomes']['farol'] in ('Farol', 'Spotlight'), e


@caso
def relogio_do_plasmoide_tem_as_opcoes():
    pl = AQUI.parent / 'notificacoes' / 'plasmoide' / 'contents'
    xml = (pl / 'config' / 'main.xml').read_text()
    for k in ('estilo', 'mostrarData', 'mostrarDiaSemana', 'usar24h', 'mostrarAmPm', 'mostrarSegundos', 'piscar'):
        assert f'name="{k}"' in xml, k
    for k, _ in BA.RELOGIO.values():
        assert f'name="{k}"' in xml, k
    qml = (pl / 'ui' / 'main.qml').read_text()
    assert 'Plasmoid.configuration' in qml and 'mostrador' in qml


# ================================================================ Foto do Usuário
def imagem(caminho, w, h):
    from PyQt5.QtGui import QColor, QGuiApplication, QImage
    QGuiApplication.instance() or setattr(imagem, 'app', QGuiApplication([]))
    img = QImage(w, h, QImage.Format_RGB32)
    img.fill(QColor('#0000ff'))
    for x in range(w // 2):            # metade esquerda vermelha
        for y in range(h):
            img.setPixelColor(x, y, QColor('#ff0000'))
    img.save(str(caminho))


@caso
def usuario_estado_e_avatares():
    with Ambiente() as a:
        e = US.estado()
        assert e['login'] and e['nome'] and e['foto'] == ''
        ids = [x['id'] for x in e['avatares']]
        assert len(ids) == 16 and {'maca', 'pera', 'laranja', 'cereja', 'uva', 'folhas'} <= set(ids), ids
        for x in e['avatares']:
            assert Path(x['caminho']).stat().st_size < 900_000


@caso
def usuario_avatar_grava_face_e_avisa_o_accountsservice():
    with Ambiente() as a:
        os.environ['MACBOOK_USUARIO_LOGIN'] = 'fulano'
        a.kde.respostas[('busctl', 'call', 'org.freedesktop.Accounts', '/org/freedesktop/Accounts')] = \
            (0, 'o "/org/freedesktop/Accounts/User1001"\n')
        US.principal(['avatar', 'pera'])
        face = Path(a.dir) / '.face'
        from PyQt5.QtGui import QImage
        img = QImage(str(face))
        assert img.width() == 512 and img.height() == 512
        icone = Path(a.dir) / '.face.icon'
        assert icone.is_symlink() and os.readlink(icone) == '.face'
        b = a.kde.cmds('busctl')
        assert b[0][-2:] == ['s', 'fulano'] and b[1][-3:] == ['SetIconFile', 's', str(face)] and \
            '/org/freedesktop/Accounts/User1001' in b[1], b
        assert US.estado()['foto'] == str(face)


@caso
def usuario_recorte_e_arquivo_ruim():
    with Ambiente() as a:
        f = Path(a.dir) / 'foto.png'
        imagem(f, 200, 100)
        US.principal(['definir', str(f), '--recorte', '0,0,100'])       # só a metade vermelha
        from PyQt5.QtGui import QImage
        img = QImage(str(Path(a.dir) / '.face'))
        assert img.pixelColor(256, 256).name() == '#ff0000', img.pixelColor(256, 256).name()
        US.principal(['definir', str(f), '--recorte', '100,0,100'])     # a metade azul
        img = QImage(str(Path(a.dir) / '.face'))
        assert img.pixelColor(256, 256).name() == '#0000ff'
        US.principal(['definir', str(f)])                                # sem recorte: o quadrado do meio
        img = QImage(str(Path(a.dir) / '.face'))
        assert img.pixelColor(100, 256).name() == '#ff0000' and img.pixelColor(400, 256).name() == '#0000ff'
        ruim = Path(a.dir) / 'ruim.png'
        ruim.write_text('não sou imagem')
        for args in (['definir', str(ruim)], ['definir', str(f), '--recorte', '1,2'], ['avatar', 'dragao']):
            try:
                US.principal(args)
                raise AssertionError(args)
            except US.pa.Erro:
                pass


# ================================================================ Central de Controle (botão do Night Shift)
@caso
def central_mostra_e_alterna_o_night_shift():
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    os.environ['MACBOOK_CENTRAL_FIXA'] = '1'
    tc = carregar('teste_central', AQUI.parent / 'central' / 'teste_central.py')
    cen = carregar('central', AQUI.parent / 'central' / 'central.py')

    class Falso(tc.Falso):
        def __init__(self):
            super().__init__()
            self.ns = False
            self.br = None            # sem brilho (como na VM): o bloco Tela fica só com o Night Shift
        def night_shift(self): return self.ns
        def set_night_shift(self, v): self.log.append(('ns', v)); self.ns = v

    f = Falso()
    c = cen.Central(f)
    c.ler_estado()
    assert c.mod_tela.isVisibleTo(c) and not c.tela.isVisibleTo(c) and c.ns.isVisibleTo(c)
    c.ns.alternado.emit(True)
    assert ('ns', True) in f.log
    # sem o macbook-night-shift: some o botão (e o bloco, se também não houver brilho)
    f2 = tc.Falso()
    f2.br = None
    c2 = cen.Central(f2)
    c2.ler_estado()
    assert not c2.mod_tela.isVisibleTo(c2)
    assert cen.simbolo('nightshift', cen.QColor('white'), 24) is not None
    app.processEvents()


def main():
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv[:1])
    so = os.environ.get('SO', '')
    ok = falhas = pulados = 0
    for f in casos:
        if so and so not in f.__name__:
            continue
        try:
            f()
            ok += 1
            print(f'OK    ajustes: {f.__name__.replace("_", " ")}')
        except Pular as e:
            pulados += 1
            print(f'PULO  ajustes: {f.__name__} ({e})')
        except Exception:
            falhas += 1
            print(f'FALHA ajustes: {f.__name__}')
            traceback.print_exc()
    print(f'== Ajustes (cantos, night shift, barra, usuário): {ok}/{ok + falhas} OK'
          + (f' ({pulados} pulados)' if pulados else ''))
    del app
    sys.exit(1 if falhas else 0)


if __name__ == '__main__':
    main()
