#!/usr/bin/env python3
"""Estilo dos ícones e transparência, como em Ajustes ▸ Aparência do macOS Tahoe.

- "Ícones e widgets": Padrão, Escuro, Transparente (Clear, claro ou escuro) e Tingido (com uma cor).
- "Cor da pasta": as pastas seguem a cor de destaque, como os ícones de pasta do Mac.
- "Tamanho dos ícones na barra lateral": Pequeno, Médio ou Grande (lido pelo Finder do projeto).
- Acessibilidade ▸ "Reduzir transparência": superfícies do projeto opacas, sem desfoque do KWin, Dock e menus opacos.

Os ícones vêm do tema MacTahoe (o mesmo que a marca troca com assinatura em aplicar-marca.sh: aqui nada é escrito
nas pastas do tema). Este programa gera um tema derivado só com os ícones que a pessoa vê (Dock, Apps, apps do
projeto e pastas), em PNG, num tema do usuário `Pomar-Estilo-<modo>` que herda o MacTahoe do modo claro/escuro.
Cada ícone transformado fica no cache (~/.cache/pomar-estilo): refazer leva segundos.

Também é o módulo que os apps do projeto importam (`import pomar_estilo`): transparencia_reduzida(), opacas(),
tamanho_barra_lateral().

Uso: macbook-estilo aplicar padrao|escuro|transparente [claro|escuro|auto]|tingido [#cor] [claro|escuro|auto]
     macbook-estilo estado | atualizar | reduzir-transparencia sim|nao|estado
     macbook-estilo pasta destaque|azul|#cor | barra-lateral pequeno|medio|grande | previas | limpar-cache
"""
import colorsys
import configparser
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

__version__ = '1.0.0'
VERSAO_TRANSFORMACAO = 3          # muda quando a matemática muda: invalida o cache

MODOS = ('padrao', 'escuro', 'transparente', 'tingido')
VARIANTES = ('auto', 'claro', 'escuro')
LATERAL = {'pequeno': 16, 'medio': 18, 'grande': 24}   # médio = o tamanho que o Finder já usava
PADRAO = {'modo': 'padrao', 'cor': '#8e8e93', 'variante': 'auto', 'pasta': 'destaque',
          'reduzir_transparencia': False, 'barra_lateral': 'medio'}
TAMANHOS_APPS = (32, 48, 64, 96, 128)
TAMANHOS_PASTAS_PEQ = (16, 22, 24)
BASE = 128                        # o ícone é desenhado uma vez neste tamanho; os menores saem dele
AZUL_PASTA = (0.56, 0.69)         # faixa de matiz (0..1) do azul das pastas do MacTahoe


def _home(*p):
    return os.path.join(os.path.expanduser('~'), *p)


def arquivo_config():
    return _home('.config', 'macbook-estilo.json')


def dir_cache():
    return os.path.join(os.environ.get('XDG_CACHE_HOME') or _home('.cache'), 'pomar-estilo')


def dir_icones_usuario():
    return os.path.join(os.environ.get('XDG_DATA_HOME') or _home('.local', 'share'), 'icons')


# ---------------------------------------------------------------- configuração (lida também pelos apps)
_cache_cfg = {'mtime': None, 'dados': dict(PADRAO)}


def ler_config():
    f = arquivo_config()
    try:
        st = os.stat(f)
        m = (st.st_mtime_ns, st.st_size, st.st_ino)     # gravar_config troca o arquivo (inode novo)
    except OSError:
        _cache_cfg.update(mtime=None, dados=dict(PADRAO))
        return dict(PADRAO)
    if m != _cache_cfg['mtime']:
        d = dict(PADRAO)
        try:
            with open(f, encoding='utf-8') as fh:
                lido = json.load(fh)
            if isinstance(lido, dict):
                d.update({k: v for k, v in lido.items() if k in PADRAO})
        except (OSError, ValueError):
            pass
        if d['modo'] not in MODOS:
            d['modo'] = 'padrao'
        if d['variante'] not in VARIANTES:
            d['variante'] = 'auto'
        if d['barra_lateral'] not in LATERAL:
            d['barra_lateral'] = 'medio'
        d['reduzir_transparencia'] = bool(d['reduzir_transparencia'])
        _cache_cfg.update(mtime=m, dados=d)
    return dict(_cache_cfg['dados'])


def gravar_config(d):
    f = arquivo_config()
    os.makedirs(os.path.dirname(f), exist_ok=True)
    tmp = f + '.novo'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump({k: d.get(k, PADRAO[k]) for k in PADRAO}, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, f)
    _cache_cfg.update(mtime=None)


def transparencia_reduzida():
    """Acessibilidade ▸ Reduzir transparência. Barato: relê o arquivo só quando ele muda."""
    return ler_config()['reduzir_transparencia']


def opacas(cores, chaves=('fundo',)):
    """Devolve as cores com as superfícies indicadas opacas, se "Reduzir transparência" estiver ligado.
    Aceita QColor (setAlpha) ou tuplas (r, g, b, a)."""
    if not transparencia_reduzida():
        return cores
    novo = dict(cores)
    for k in chaves:
        c = novo.get(k)
        if c is None:
            continue
        if hasattr(c, 'setAlpha'):
            c = type(c)(c)
            c.setAlpha(255)
        elif isinstance(c, tuple) and len(c) == 4:
            c = (c[0], c[1], c[2], 255)
        novo[k] = c
    return novo


def tamanho_barra_lateral():
    """Lado, em pixels, dos ícones da barra lateral do Finder (Pequeno 16, Médio 18, Grande 24)."""
    return LATERAL[ler_config()['barra_lateral']]


def modo_aparencia():
    try:
        with open(_home('.config', 'macbook-aparencia'), encoding='utf-8') as f:
            return 'escuro' if f.read().strip() == 'escuro' else 'claro'
    except OSError:
        return 'claro'


def variante_efetiva(d=None):
    d = d or ler_config()
    return modo_aparencia() if d['variante'] == 'auto' else d['variante']


# ---------------------------------------------------------------- cores
def hex_rgb(s):
    s = (s or '').strip().lstrip('#')
    if len(s) == 3:
        s = ''.join(c * 2 for c in s)
    if not re.fullmatch(r'[0-9a-fA-F]{6}', s):
        raise ValueError(f'cor inválida: {s!r} (use #rrggbb)')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(c):
    return '#%02x%02x%02x' % tuple(int(max(0, min(255, round(v)))) for v in c[:3])


def cor_destaque():
    """A cor de destaque do sistema: [General] AccentColor do kdeglobals (Plasma 5.27, "r,g,b"); sem ela, None
    (o azul do Mac, que é o das pastas do MacTahoe)."""
    cp = configparser.RawConfigParser(strict=False)
    try:
        cp.read(_home('.config', 'kdeglobals'), encoding='utf-8')
        v = cp.get('General', 'AccentColor', fallback='').strip()
    except (configparser.Error, OSError, UnicodeDecodeError):
        return None
    if v.startswith('#'):
        try:
            return hex_rgb(v)
        except ValueError:
            return None
    partes = [p for p in v.split(',') if p.strip()]
    if len(partes) >= 3:
        try:
            return tuple(max(0, min(255, int(p))) for p in partes[:3])
        except ValueError:
            return None
    return None


def cor_das_pastas(d=None):
    """None = pastas no azul original; senão (r, g, b)."""
    d = d or ler_config()
    p = d.get('pasta', 'destaque')
    if p == 'azul':
        return None
    if p == 'destaque':
        c = cor_destaque()
        if c is None:
            return None
        h, s, _ = colorsys.rgb_to_hsv(*(v / 255 for v in c))
        if 0.50 <= h <= 0.70 and s > 0.35:
            return None               # destaque azul (o do Mac ou o #3daee9 do Breeze): a pasta já é azul
        return c
    try:
        return hex_rgb(p)
    except ValueError:
        return None


# ---------------------------------------------------------------- transformações (numpy, RGBA float 0..1, não pré-multiplicado)
def _np():
    import numpy
    return numpy


def _lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def _sat_val(a):
    np = _np()
    mx = a[..., :3].max(axis=-1)
    mn = a[..., :3].min(axis=-1)
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    return s, mx


def _suave(x, a, b):
    np = _np()
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def analisar_placa(a):
    """O ícone tem placa (o "squircle" do Mac)? Amostra um anel a 14% da borda: opaco e uniforme = placa.
    Devolve (tem_placa, cor média da placa em 0..1)."""
    np = _np()
    h, w = a.shape[:2]
    m = int(round(min(h, w) * 0.14))
    anel = np.concatenate([a[m, m:w - m], a[h - 1 - m, m:w - m], a[m:h - m, m], a[m:h - m, w - 1 - m]])
    alfa = anel[:, 3]
    if alfa.mean() < 0.85:
        return False, None
    cor = np.median(anel[:, :3], axis=0)
    return True, cor


def transf_escuro(a):
    """Escuro (Tahoe "Dark"): a placa fica grafite e o desenho mantém a cor.
    Placa clara/neutra: os tons claros e pouco saturados invertem o brilho (branco → grafite); cores ficam.
    Placa colorida: o que é da cor da placa vira grafite e o desenho branco ganha a cor da placa."""
    np = _np()
    o = a.copy()
    tem, cor = analisar_placa(a)
    s, v = _sat_val(a)
    grafite = np.array([0.17, 0.17, 0.18])
    if not tem:
        # sem placa (pastas, ícones soltos): só escurece um pouco os brancos, mantendo o contorno
        w = (1 - _suave(s, 0.12, 0.30)) * _suave(v, 0.75, 0.98) * 0.55
        o[..., :3] = a[..., :3] * (1 - w[..., None]) + (a[..., :3] * 0.55) * w[..., None]
        return o
    hs, ss, vs = colorsys.rgb_to_hsv(*cor)
    if ss < 0.22 and vs < 0.45:                          # placa já escura (Terminal, LibreOffice): fica
        return o
    if ss < 0.22:                                        # placa neutra (branca/cinza)
        w = (1 - _suave(s, 0.14, 0.32))                  # quanto o pixel é "neutro"
        l = _lum(a)
        novo_l = 0.10 + (1 - l) * 0.62                   # branco → 0,10; cinza médio → ~0,4
        alvo = np.repeat(novo_l[..., None], 3, axis=-1) * np.array([1.0, 1.0, 1.03])
        o[..., :3] = a[..., :3] * (1 - w[..., None]) + alvo * w[..., None]
        # o que é colorido fica um pouco mais vivo sobre o grafite
        o[..., :3] = np.clip(o[..., :3], 0, 1)
        return o
    # placa colorida
    d = np.sqrt(((a[..., :3] - cor) ** 2).sum(axis=-1))
    w_placa = 1 - _suave(d, 0.10, 0.32)
    # sombreado da placa preservado: grafite um pouco mais claro onde a placa era mais clara
    l = _lum(a)
    lp = 0.2126 * cor[0] + 0.7152 * cor[1] + 0.0722 * cor[2]
    graf = np.clip(grafite + (l - lp)[..., None] * 0.25, 0, 1)
    branco = (1 - _suave(s, 0.10, 0.28)) * _suave(v, 0.70, 0.92) * (1 - w_placa)
    viva = np.array(colorsys.hsv_to_rgb(hs, min(1.0, ss * 1.05), max(vs, 0.85)))
    rgb = a[..., :3] * (1 - w_placa[..., None]) + graf * w_placa[..., None]
    rgb = rgb * (1 - branco[..., None]) + (viva * v[..., None]) * branco[..., None]
    o[..., :3] = np.clip(rgb, 0, 1)
    return o


def _contraste(a):
    """0..1: quanto cada pixel se destaca da placa (o desenho); sem placa, o próprio brilho invertido."""
    np = _np()
    tem, cor = analisar_placa(a)
    l = _lum(a)
    if tem:
        lp = 0.2126 * cor[0] + 0.7152 * cor[1] + 0.0722 * cor[2]
        d = np.sqrt(((a[..., :3] - cor) ** 2).sum(axis=-1))
        return tem, np.clip(np.maximum(np.abs(l - lp) * 2.2, d * 1.3), 0, 1)
    return tem, np.clip(1 - l, 0, 1)


def transf_transparente(a, claro=True):
    """Transparente (Tahoe "Clear"): vidro fosco sem cor; o desenho continua legível pelo contraste."""
    np = _np()
    o = a.copy()
    tem, c = _contraste(a)
    if claro:
        vidro, desenho, a_vidro = np.array([0.97, 0.97, 0.98]), np.array([0.30, 0.30, 0.33]), 0.55
    else:
        vidro, desenho, a_vidro = np.array([0.20, 0.20, 0.22]), np.array([0.96, 0.96, 0.97]), 0.50
    if not tem:
        l = _lum(a)
        cinza = np.repeat(l[..., None], 3, axis=-1)
        alvo = vidro * 0.35 + cinza * 0.65 if claro else vidro * 0.2 + cinza * 0.8
        o[..., :3] = alvo
        o[..., 3] = a[..., 3] * 0.72
        return o
    k = _suave(c, 0.12, 0.55)
    o[..., :3] = vidro * (1 - k[..., None]) + desenho * k[..., None]
    # brilho no alto da placa, como o reflexo do vidro
    h = a.shape[0]
    y = np.linspace(0, 1, h)[:, None]
    reflexo = np.clip(0.18 - y * 0.30, 0, None) * (1 - k)
    o[..., :3] = np.clip(o[..., :3] + reflexo[..., None], 0, 1)
    o[..., 3] = a[..., 3] * (a_vidro * (1 - k) + 0.92 * k)
    return o


def transf_tingido(a, cor, claro=True):
    """Tingido (Tahoe "Tinted"): monocromático na cor escolhida (placa clara ou escura, desenho na cor)."""
    np = _np()
    o = a.copy()
    t = np.array([v / 255 for v in cor])
    tem, c = _contraste(a)
    if claro:
        placa, desenho = 0.86 + t * 0.14, t * 0.92
    else:
        placa, desenho = t * 0.22 + 0.04, np.clip(t * 1.15 + 0.08, 0, 1)
    if not tem:
        l = _lum(a)
        escuro, claro_ = t * 0.45, np.clip(t * 0.6 + 0.45, 0, 1)
        o[..., :3] = escuro * (1 - l[..., None]) + claro_ * l[..., None]
        return o
    k = _suave(c, 0.10, 0.50)
    l = _lum(a)
    sombra = (l - l.mean())[..., None] * 0.12           # um pouco do relevo original
    o[..., :3] = np.clip(placa * (1 - k[..., None]) + desenho * k[..., None] + sombra, 0, 1)
    return o


def transf_pasta(a, cor):
    """Pasta na cor de destaque: troca o matiz do azul do MacTahoe, mantendo brilho, sombras e o desenho."""
    np = _np()
    o = a.copy()
    rgb = a[..., :3]
    mx = rgb.max(axis=-1)
    mn = rgb.min(axis=-1)
    dlt = mx - mn
    s = np.where(mx > 1e-6, dlt / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    dd = np.maximum(dlt, 1e-6)
    h = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) / 6.0
    h = np.where(dlt < 1e-6, 0, h)
    azul = _suave(h, AZUL_PASTA[0] - 0.06, AZUL_PASTA[0]) * (1 - _suave(h, AZUL_PASTA[1], AZUL_PASTA[1] + 0.06))
    peso = azul * _suave(s, 0.10, 0.25)
    th, ts, tv = colorsys.rgb_to_hsv(*(v / 255 for v in cor))
    if ts < 0.12:                                        # grafite: pasta cinza
        cinza = 0.85 * mx
        novo = np.repeat(cinza[..., None], 3, axis=-1)
    else:
        ns = np.clip(s * (ts / 0.55), 0, 1)              # a pasta azul tem saturação ~0,55
        nv = np.clip(mx * (0.6 + 0.4 * tv / 0.95), 0, 1)
        i = np.floor(th * 6)
        f = th * 6 - i
        p_ = nv * (1 - ns)
        q = nv * (1 - f * ns)
        t_ = nv * (1 - (1 - f) * ns)
        i = int(i) % 6
        comp = [(nv, t_, p_), (q, nv, p_), (p_, nv, t_), (p_, q, nv), (t_, p_, nv), (nv, p_, q)][i]
        novo = np.stack(comp, axis=-1)
    o[..., :3] = rgb * (1 - peso[..., None]) + novo * peso[..., None]
    return o


# ---------------------------------------------------------------- QImage ⇄ numpy
_app = None


def _qt():
    global _app
    from PyQt5.QtGui import QGuiApplication
    if QGuiApplication.instance() is None:
        _app = QGuiApplication([sys.argv[0], '-platform', os.environ.get('POMAR_ESTILO_QPA', 'offscreen')])


def carregar(arquivo, tam):
    """Ícone (SVG pelo plugin do Qt, o mesmo renderizador do KDE; ou PNG) em tam×tam → array RGBA 0..1."""
    np = _np()
    _qt()
    from PyQt5.QtCore import QSize, Qt
    from PyQt5.QtGui import QImage, QImageReader, QPainter
    r = QImageReader(arquivo)
    if arquivo.lower().endswith(('.svg', '.svgz')):
        r.setScaledSize(QSize(tam, tam))
    img = r.read()
    if img.isNull():
        return None
    if img.width() != tam or img.height() != tam:
        img = img.scaled(tam, tam, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    tela = QImage(tam, tam, QImage.Format_ARGB32_Premultiplied)
    tela.fill(Qt.transparent)
    p = QPainter(tela)
    p.drawImage((tam - img.width()) // 2, (tam - img.height()) // 2, img)
    p.end()
    tela = tela.convertToFormat(QImage.Format_RGBA8888)
    ptr = tela.constBits()
    ptr.setsize(tam * tam * 4)
    a = np.frombuffer(bytes(ptr), dtype=np.uint8).reshape(tam, tam, 4).astype(np.float32) / 255.0
    return a


def para_qimage(a):
    np = _np()
    from PyQt5.QtGui import QImage
    h, w = a.shape[:2]
    b = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()
    return QImage(b, w, h, w * 4, QImage.Format_RGBA8888).copy()


def gravar_png(a, arquivo, tamanhos):
    """Grava a imagem nos tamanhos pedidos (reduções suaves da base)."""
    from PyQt5.QtCore import Qt
    img = para_qimage(a)
    saidas = {}
    for t in tamanhos:
        im = img if t == img.width() else img.scaled(t, t, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        f = f'{arquivo}-{t}.png'
        im.save(f + '.tmp', 'PNG')
        os.replace(f + '.tmp', f)
        saidas[t] = f
    return saidas


def transformar(a, params):
    modo = params['modo']
    if params.get('pasta') is not None:
        a = transf_pasta(a, params['pasta'])
    if modo == 'escuro':
        a = transf_escuro(a)
    elif modo == 'transparente':
        a = transf_transparente(a, params['claro'])
    elif modo == 'tingido':
        a = transf_tingido(a, params['cor'], params['claro'])
    return a


# ---------------------------------------------------------------- quais ícones e de onde
def pastas_apps():
    """As mesmas pastas de .desktop que os Apps leem (pela ordem do XDG)."""
    dados = (os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share').split(':')
    return ([os.path.join(os.environ.get('XDG_DATA_HOME') or _home('.local', 'share'), 'applications')] +
            [os.path.join(d, 'applications') for d in dados if d] + ['/var/lib/snapd/desktop/applications'])
EXTRAS = ['user-trash', 'user-trash-full', 'application-x-executable', 'system-file-manager']


def _desktop(f):
    d = {}
    try:
        with open(f, encoding='utf-8', errors='replace') as fh:
            dentro = False
            for l in fh:
                l = l.strip()
                if l.startswith('['):
                    dentro = l == '[Desktop Entry]'
                    continue
                if dentro and '=' in l:
                    k, v = l.split('=', 1)
                    d.setdefault(k.strip(), v.strip())
    except OSError:
        pass
    return d


def icones_dos_apps():
    """Ícones dos Apps (todos os apps visíveis, o que inclui os do projeto) e da Dock (lançadores do plank)."""
    nomes = set(EXTRAS)
    vistos = set()
    for p in pastas_apps():
        for f in sorted(glob.glob(os.path.join(p, '*.desktop'))):
            b = os.path.basename(f)
            if b in vistos:
                continue
            vistos.add(b)
            d = _desktop(f)
            if d.get('NoDisplay') == 'true' or d.get('Hidden') == 'true' or d.get('Type', 'Application') != 'Application':
                continue
            if d.get('Icon'):
                nomes.add(d['Icon'])
    for f in glob.glob(_home('.config', 'plank', '*', 'launchers', '*.dockitem')):
        try:
            with open(f, encoding='utf-8', errors='replace') as fh:
                linhas = fh.readlines()
            for l in linhas:
                if l.startswith('Launcher=file://'):
                    d = _desktop(l.strip()[len('Launcher=file://'):])
                    if d.get('Icon'):
                        nomes.add(d['Icon'])
        except OSError:
            pass
    return {n for n in nomes if n and '/' not in n}, {n for n in nomes if n and n.startswith('/')}


def raizes_icones():
    r = [dir_icones_usuario(), _home('.icons')]
    for x in (os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share').split(':'):
        if x:
            r.append(os.path.join(x, 'icons'))
    vistos, out = set(), []
    for x in r:
        if x not in vistos:
            vistos.add(x)
            out.append(x)
    return out


def tema_base(v=None):
    return 'MacTahoe-dark' if (v or modo_aparencia()) == 'escuro' else 'MacTahoe-light'


def _pasta_tema(nome):
    for r in raizes_icones():
        d = os.path.join(r, nome)
        if os.path.isfile(os.path.join(d, 'index.theme')):
            return d
    return None


def _pastas_do_tema(nome):
    """Todas as pastas com esse tema (o hicolor de /usr/local/share/icons não tem index.theme, mas vale)."""
    if not _pasta_tema(nome):
        return []
    return [os.path.join(r, nome) for r in raizes_icones() if os.path.isdir(os.path.join(r, nome))]


def cadeia_temas(nome):
    """O tema e os que ele herda (Inherits), sem repetir; termina em hicolor."""
    out, fila = [], [nome]
    while fila:
        t = fila.pop(0)
        if t in out:
            continue
        d = _pasta_tema(t)
        if not d:
            continue
        out.append(t)
        cp = configparser.RawConfigParser(strict=False)
        try:
            cp.read(os.path.join(d, 'index.theme'), encoding='utf-8')
            fila += [x.strip() for x in cp.get('Icon Theme', 'Inherits', fallback='').split(',') if x.strip()]
        except (configparser.Error, OSError):
            pass
    if 'hicolor' not in out and _pasta_tema('hicolor'):
        out.append('hicolor')
    return out


CONTEXTOS = ('apps', 'places', 'devices', 'mimes', 'status', 'categories', 'preferences', 'actions')
TAMS_BUSCA = ('scalable', '512', '256', '512x512', '256x256', '128', '128x128', '96', '96x96', '64', '64x64',
              '48', '48x48', '32', '32x32')


def resolver(nome, temas, tam=None):
    """Arquivo do ícone `nome` (o maior/vetorial; com tam, o daquele tamanho se houver)."""
    if os.path.isabs(nome):
        return nome if os.path.isfile(nome) else None
    ordem = ([str(tam), f'{tam}x{tam}'] if tam else []) + list(TAMS_BUSCA)
    for d in (x for t in temas for x in _pastas_do_tema(t)):
        for ctx in CONTEXTOS:
            for s in ordem:
                for a, b in ((ctx, s), (s, ctx)):          # MacTahoe: apps/scalable; hicolor: 256x256/apps
                    for ext in ('.svg', '.png'):
                        f = os.path.join(d, a, b, nome + ext)
                        if os.path.isfile(f):
                            return f
    for ext in ('.svg', '.png'):
        f = os.path.join('/usr/share/pixmaps', nome + ext)
        if os.path.isfile(f):
            return f
    return None


def nomes_de_pastas(temas):
    """Nomes de ícones de pasta do tema (folder*, user-home, user-desktop, inode-directory...)."""
    out = set()
    for t in temas[:2]:
        d = _pasta_tema(t)
        if not d:
            continue
        for f in glob.glob(os.path.join(d, 'places', 'scalable', '*.svg')):
            n = os.path.basename(f)[:-4]
            if re.match(r'^(folder|user-(home|desktop|bookmarks)|inode-directory|network-workgroup|'
                        r'(default|blue)-(folder|user-home|user-desktop))', n) and 'trash' not in n \
                    and not re.match(r'^(default|blue)-|^folder-(black|blue|brown|cyan|green|grey|gray|magenta|orange|'
                                     r'pink|red|violet|yellow|white|purple)', n):
                out.add(n)
    out.add('inode-directory')
    return out


# ---------------------------------------------------------------- tema derivado
def nome_tema(modo):
    return f'Pomar-Estilo-{modo}'


def _chave(src, params, tam_lista):
    try:
        st = os.stat(src)
        ident = f'{os.path.realpath(src)}|{st.st_mtime_ns}|{st.st_size}'
    except OSError:
        ident = src
    p = json.dumps({k: params.get(k) for k in ('modo', 'claro', 'cor', 'pasta')}, sort_keys=True, default=list)
    return hashlib.sha1(f'{VERSAO_TRANSFORMACAO}|{ident}|{p}|{tam_lista}'.encode()).hexdigest()[:20]


def icone_em_cache(src, params, tamanhos, base=BASE):
    """Transforma (ou pega do cache) e devolve {tam: png}. Cache por arquivo de origem + mtime + parâmetros."""
    cd = dir_cache()
    os.makedirs(cd, exist_ok=True)
    k = _chave(src, params, ','.join(map(str, tamanhos)))
    alvo = os.path.join(cd, k)
    prontos = {t: f'{alvo}-{t}.png' for t in tamanhos}
    if all(os.path.isfile(f) for f in prontos.values()):
        return prontos, True
    a = carregar(src, base)
    if a is None:
        return None, False
    return gravar_png(transformar(a, params), alvo, tamanhos), False


def _index_theme(nome, herda, dirs):
    linhas = ['[Icon Theme]', f'Name={nome}', 'Comment=Ícones do Pomar no estilo escolhido em Aparência (gerado por macbook-estilo)',
              f'Inherits={herda},hicolor,breeze', 'Hidden=true', f'Directories={",".join(d for d, _ in dirs)}', '']
    for d, t in dirs:
        ctx = 'Applications' if d.startswith('apps') else 'Places'
        linhas += [f'[{d}]', f'Size={t}', f'Context={ctx}', 'Type=Fixed', '']
    return '\n'.join(linhas)


def parametros(d=None):
    d = d or ler_config()
    v = variante_efetiva(d)
    try:
        cor = hex_rgb(d['cor'])
    except ValueError:
        cor = hex_rgb(PADRAO['cor'])
    return {'modo': d['modo'], 'claro': v == 'claro', 'cor': cor, 'pasta': cor_das_pastas(d)}


def precisa_tema(params):
    return params['modo'] != 'padrao' or params['pasta'] is not None


def gerar_tema(d=None, log=None):
    """Monta ~/.local/share/icons/Pomar-Estilo-<modo>. Devolve (nome do tema, estatísticas) ou (tema base, None)."""
    d = d or ler_config()
    params = parametros(d)
    base = tema_base()
    if not precisa_tema(params):
        return base, None
    temas = cadeia_temas(base)
    nome = nome_tema(d['modo'])
    destino = os.path.join(dir_icones_usuario(), nome)
    novo = destino + '.novo'
    shutil.rmtree(novo, ignore_errors=True)
    os.makedirs(novo)
    apps, absolutos = icones_dos_apps()
    pastas = nomes_de_pastas(temas)
    t0 = time.time()
    est = {'icones': 0, 'cache': 0, 'novos': 0, 'faltando': 0}
    dirs = set()

    def por(nomes_src, contexto, params_i, tamanhos, tam_busca=None, base_px=BASE):
        for n, src in nomes_src:
            if not src:
                est['faltando'] += 1
                continue
            r, do_cache = icone_em_cache(src, params_i, tamanhos, base_px)
            if not r:
                est['faltando'] += 1
                continue
            est['icones'] += 1
            est['cache' if do_cache else 'novos'] += 1
            for t, f in r.items():
                pd = os.path.join(novo, contexto, str(t))
                os.makedirs(pd, exist_ok=True)
                dirs.add((f'{contexto}/{t}', t))
                alvo = os.path.join(pd, n + '.png')
                try:
                    os.link(f, alvo)
                except OSError:
                    shutil.copyfile(f, alvo)

    p_apps = dict(params, pasta=None)
    if params['modo'] != 'padrao':
        por(((n, resolver(n, temas)) for n in sorted(apps - pastas)), 'apps', p_apps, TAMANHOS_APPS)
    p_pastas = params
    por(((n, resolver(n, temas)) for n in sorted(pastas)), 'places', p_pastas, TAMANHOS_APPS)
    # tamanhos pequenos das pastas (barra lateral, listas): o desenho próprio do tema para 16/22/24
    for t in TAMANHOS_PASTAS_PEQ:
        lista = []
        for n in sorted(pastas):
            f = resolver(n, temas, t)
            if f and f'/{t}/' in f:
                lista.append((n, f))
        por(lista, 'places', p_pastas, (t,), base_px=t)
    herda = base
    with open(os.path.join(novo, 'index.theme'), 'w', encoding='utf-8') as fh:
        fh.write(_index_theme(nome, herda, sorted(dirs, key=lambda x: (x[0].split('/')[0], x[1]))))
    shutil.rmtree(destino, ignore_errors=True)
    os.replace(novo, destino)
    # temas de outros modos saem (só um tema derivado por vez)
    for x in glob.glob(os.path.join(dir_icones_usuario(), 'Pomar-Estilo-*')):
        if os.path.basename(x) != nome:
            shutil.rmtree(x, ignore_errors=True)
    est['segundos'] = round(time.time() - t0, 2)
    if log:
        log(f"estilo: {est['icones']} ícones ({est['novos']} novos, {est['cache']} do cache) em {est['segundos']} s")
    return nome, est


PREVIA_ICONES = ('system-file-manager', 'google-chrome', 'folder')


def gerar_previas(d=None, tam=44):
    """As quatro miniaturas da tela Aparência (Padrão, Escuro, Transparente, Tingido): três ícones sobre um pedaço
    do fundo claro/escuro, em ~/.cache/pomar-estilo/previas/<modo>.png. Usam a cor e a variante escolhidas."""
    from PyQt5.QtCore import QRectF, Qt
    from PyQt5.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath
    d = d or ler_config()
    _qt()
    temas = cadeia_temas(tema_base())
    pasta = os.path.join(dir_cache(), 'previas')
    os.makedirs(pasta, exist_ok=True)
    v = variante_efetiva(d)
    saidas = {}
    for modo in MODOS:
        p = dict(parametros(dict(d, modo=modo)))
        w, h = 3 * tam + 4 * 8, tam + 20
        img = QImage(w * 2, h * 2, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        pt = QPainter(img)
        pt.setRenderHint(QPainter.Antialiasing)
        pt.setRenderHint(QPainter.SmoothPixmapTransform)
        pt.scale(2, 2)
        g = QLinearGradient(0, 0, w, h)
        claro = v == 'claro' if modo in ('transparente', 'tingido') else modo_aparencia() == 'claro'
        if modo == 'escuro':
            claro = False
        g.setColorAt(0, QColor('#9fb8f2' if claro else '#1f2a5c'))
        g.setColorAt(1, QColor('#e9c9e6' if claro else '#4b2a5e'))
        caminho = QPainterPath()
        caminho.addRoundedRect(QRectF(0, 0, w, h), 10, 10)
        pt.fillPath(caminho, g)
        for i, n in enumerate(PREVIA_ICONES):
            src = resolver(n, temas)
            if not src:
                continue
            a = carregar(src, tam * 2)
            if a is None:
                continue
            pi = dict(p, pasta=p['pasta'] if n == 'folder' else None)
            q = para_qimage(transformar(a, pi))
            pt.drawImage(QRectF(8 + i * (tam + 8), 10, tam, tam), q)
        pt.end()
        f = os.path.join(pasta, f'{modo}.png')
        img.save(f + '.tmp', 'PNG')
        os.replace(f + '.tmp', f)
        saidas[modo] = f
    return saidas


def limpar_cache(dias=None):
    cd = dir_cache()
    if dias is None:
        shutil.rmtree(cd, ignore_errors=True)
        return
    limite = time.time() - dias * 86400
    for f in glob.glob(os.path.join(cd, '*.png')):
        try:
            if os.stat(f).st_atime < limite:
                os.remove(f)
        except OSError:
            pass


# ---------------------------------------------------------------- aplicar no sistema (sessão do usuário)
class Sistema:
    """Efeitos colaterais na sessão. Os testes trocam por um falso que só registra."""

    def __init__(self):
        self.feito = []

    def rodar(self, *args, esperar=True):
        self.feito.append(list(args))
        if not shutil.which(args[0]):
            return 1, ''
        try:
            if esperar:
                r = subprocess.run(list(args), capture_output=True, text=True, timeout=20)
                return r.returncode, r.stdout
            subprocess.Popen(list(args), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return 0, ''
        except (OSError, subprocess.SubprocessError):
            return 1, ''

    def avisar(self, servidor, mensagem):
        """Manda uma mensagem ao soquete local (QLocalServer) de um residente da sessão; sem ele, nada. Só se o
        residente declarou que a entende (arquivo "<soquete>.<mensagem>" com o PID dele, vivo)."""
        import socket
        self.feito.append(['avisar', servidor, mensagem])
        caminho = servidor if servidor.startswith('/') else os.path.join(os.environ.get('TMPDIR') or '/tmp', servidor)
        try:
            with open(f'{caminho}.{mensagem}', encoding='utf-8') as f:
                os.kill(int(f.read().split()[0]), 0)
        except (OSError, ValueError, IndexError):
            return False
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
                c.settimeout(1)
                c.connect(caminho)
                c.sendall(mensagem.encode())
            return True
        except OSError:
            return False

    def kw(self, arquivo, grupo, chave, valor):
        g = []
        for x in grupo.split('/'):
            g += ['--group', x]
        return self.rodar('kwriteconfig5', '--file', arquivo, *g, '--key', chave, '--', str(valor))

    def kr(self, arquivo, grupo, chave, padrao=''):
        g = []
        for x in grupo.split('/'):
            g += ['--group', x]
        rc, out = self.rodar('kreadconfig5', '--file', arquivo, *g, '--key', chave, '--default', padrao)
        return out.strip() if rc == 0 else padrao


def _efeitos():
    try:
        with open(_home('.config', 'macbook-efeitos'), encoding='utf-8') as f:
            return f.read().strip() or 'medio'
    except OSError:
        return 'medio'


def aplicar_icones(sis, nome):
    """Troca o tema de ícones do KDE, do GTK (Chrome, plank) e refaz o cache do KDE."""
    sis.kw('kdeglobals', 'Icons', 'Theme', nome)
    for g in ('gtk-3.0', 'gtk-4.0'):
        f = _home('.config', g, 'settings.ini')
        if os.path.isdir(os.path.dirname(f)):
            sis.kw(f'{g}/settings.ini', 'Settings', 'gtk-icon-theme-name', nome)
    sis.rodar('gsettings', 'set', 'org.gnome.desktop.interface', 'icon-theme', nome)
    for f in glob.glob(_home('.cache', 'icon-cache.kcache')):
        try:
            os.remove(f)
        except OSError:
            pass
    sis.rodar('plasma-changeicons', nome)
    # os Apps (Launchpad) ficam residentes: recarregam os ícones já, não só quando notarem a troca ao abrir
    sis.avisar(f'macbook-launchpad-{os.getuid()}', 'recarregar')


def plank_tema_opaco(v):
    """Cópia do tema da Dock (MacTahoe-Light/Dark) com as cores de preenchimento opacas."""
    V = 'Dark' if v == 'escuro' else 'Light'
    orig = None
    for r in (_home('.local', 'share', 'plank', 'themes'), '/usr/local/share/plank/themes', '/usr/share/plank/themes'):
        f = os.path.join(r, f'MacTahoe-{V}', 'dock.theme')
        if os.path.isfile(f):
            orig = f
            break
    if not orig:
        return None
    nome = f'Pomar-Opaco-{V}'
    d = _home('.local', 'share', 'plank', 'themes', nome)
    os.makedirs(d, exist_ok=True)
    linhas = []
    with open(orig, encoding='utf-8') as fh:
        originais = fh.readlines()
    for l in originais:
        m = re.match(r'^(Fill(Start|End)Color)=(\d+);;(\d+);;(\d+);;(\d+)\s*$', l)
        if m:
            l = f'{m.group(1)}={m.group(3)};;{m.group(4)};;{m.group(5)};;255\n'
        linhas.append(l)
    with open(os.path.join(d, 'dock.theme'), 'w', encoding='utf-8') as fh:
        fh.writelines(linhas)
    return nome


def kvantum_opaco(v):
    """Kvantum: variante do usuário (Nome#, o mesmo esquema do Kvantum Manager) sem translucidez nos menus."""
    base = 'MacTahoeDark' if v == 'escuro' else 'MacTahoe'
    orig = None
    for r in (_home('.config', 'Kvantum'), '/usr/share/Kvantum'):
        for f in (os.path.join(r, 'MacTahoe', base + '.kvconfig'), os.path.join(r, base, base + '.kvconfig')):
            if os.path.isfile(f):
                orig = f
                break
        if orig:
            break
    if not orig:
        return None
    nome = base + '#'
    d = _home('.config', 'Kvantum', nome)
    os.makedirs(d, exist_ok=True)
    troca = {'translucent_windows': 'false', 'blurring': 'false', 'popup_blurring': 'false',
             'reduce_menu_opacity': '0', 'reduce_window_opacity': '0', 'blur_translucent': 'false'}
    out = []
    with open(orig, encoding='utf-8') as fh:
        originais = fh.readlines()
    for l in originais:
        k = l.split('=', 1)[0].strip()
        if k in troca:
            l = f'{k}={troca[k]}\n'
        out.append(l)
    with open(os.path.join(d, nome + '.kvconfig'), 'w', encoding='utf-8') as fh:
        fh.writelines(out)
    open(os.path.join(d, '.pomar-estilo'), 'w').close()        # gerado aqui (o --remover só apaga o que tem isto)
    svg = os.path.join(os.path.dirname(orig), base + '.svg')
    alvo = os.path.join(d, nome + '.svg')
    if os.path.isfile(svg) and not os.path.exists(alvo):
        try:
            os.symlink(svg, alvo)
        except OSError:
            shutil.copyfile(svg, alvo)
    return nome


def reiniciar_plank(sis):
    rc, _ = sis.rodar('pgrep', '-u', str(os.getuid()), '-x', 'plank')
    if rc != 0:
        return
    # TERM: o plank grava a ordem dos itens (dock-items) ao sair. Espera ele sair de fato antes de abrir outro:
    # o plank é instância única, e o novo, aberto com o velho ainda saindo, só o "ativaria" e sumiria junto.
    sis.rodar('pkill', '-TERM', '-u', str(os.getuid()), '-x', 'plank')
    for _ in range(50):
        time.sleep(0.1)
        if sis.rodar('pgrep', '-u', str(os.getuid()), '-x', 'plank')[0] != 0:
            break
    else:
        return                                  # ainda aberto (travado?): não abre um segundo
    if not shutil.which('systemd-run') or sis.rodar(
            'systemd-run', '--user', '--collect', '--quiet', '-u', f'macbook-plank-{int(time.time() * 1000)}',
            '-p', 'KillMode=process', '-E', 'PATH', '-E', 'LANG', 'plank', esperar=True)[0] != 0:
        sis.rodar('plank', esperar=False)       # sem o systemd do usuário (ou ele falhou): abre direto


def aplicar_transparencia(sis, reduzir):
    """KWin (desfoque e contraste), Dock, Kvantum. Os apps do projeto leem a mesma chave (transparencia_reduzida)."""
    v = modo_aparencia()
    V = 'Dark' if v == 'escuro' else 'Light'
    blur = 'false' if reduzir or _efeitos() == 'leve' else 'true'
    sis.kw('kwinrc', 'Plugins', 'blurEnabled', blur)
    if reduzir:
        sis.kw('kwinrc', 'Plugins', 'contrastEnabled', 'false')
    else:                                    # volta ao padrão do KWin (ligado), sem deixar a chave gravada
        sis.rodar('kwriteconfig5', '--file', 'kwinrc', '--group', 'Plugins', '--key', 'contrastEnabled', '--delete')
    for ef, lig in (('blur', blur == 'true'), ('contrast', not reduzir)):
        sis.rodar('qdbus', 'org.kde.KWin', '/Effects', 'org.kde.kwin.Effects.' + ('loadEffect' if lig else 'unloadEffect'), ef)
    sis.rodar('qdbus', 'org.kde.KWin', '/KWin', 'reconfigure')
    dock = (plank_tema_opaco(v) if reduzir else None) or f'MacTahoe-{V}'
    sis.rodar('gsettings', 'set', 'net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/', 'theme', dock)
    kv = (kvantum_opaco(v) if reduzir else None) or ('MacTahoeDark' if v == 'escuro' else 'MacTahoe')
    if os.path.isdir(_home('.config', 'Kvantum')) or reduzir:
        os.makedirs(_home('.config', 'Kvantum'), exist_ok=True)
        sis.kw('Kvantum/kvantum.kvconfig', 'General', 'theme', kv)


def atualizar(sis=None, log=print, plank=True):
    """Refaz tudo pela configuração atual (chamado também por macbook-aparencia depois de trocar claro/escuro)."""
    sis = sis or Sistema()
    d = ler_config()
    nome, est = gerar_tema(d, log=log)
    aplicar_icones(sis, nome)
    aplicar_transparencia(sis, d['reduzir_transparencia'])
    try:
        gerar_previas(d)
    except Exception as e:          # prévias são só para a tela de Ajustes
        log(f'estilo: prévias não geradas ({e})')
    if plank:
        reiniciar_plank(sis)
    return nome, est


def estado_texto(d=None):
    d = d or ler_config()
    p = parametros(d)
    linhas = [f"modo={d['modo']}", f"variante={d['variante']} ({variante_efetiva(d)})", f"cor={d['cor']}",
              f"pasta={d['pasta']} ({rgb_hex(p['pasta']) if p['pasta'] else 'azul'})",
              f"reduzir_transparencia={'sim' if d['reduzir_transparencia'] else 'nao'}",
              f"barra_lateral={d['barra_lateral']}",
              f"tema={nome_tema(d['modo']) if precisa_tema(p) else tema_base()}"]
    return '\n'.join(linhas)


USO = __doc__.split('Uso:', 1)[1].strip()


def main(argv=None, sis=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ('-h', '--help', 'ajuda'):
        print('Uso: ' + USO)
        return 0 if a else 1
    cmd, resto = a[0], a[1:]
    d = ler_config()
    try:
        if cmd == 'estado':
            print(estado_texto(d))
            return 0
        if cmd == 'aplicar':
            if not resto or resto[0] not in MODOS:
                raise ValueError('modo: padrao | escuro | transparente | tingido')
            d['modo'] = resto[0]
            for x in resto[1:]:
                if x in VARIANTES:
                    d['variante'] = x
                elif x.startswith('#') or re.fullmatch(r'[0-9a-fA-F]{6}', x):
                    hex_rgb(x)
                    d['cor'] = '#' + x.lstrip('#').lower()
                else:
                    raise ValueError(f'opção desconhecida: {x}')
        elif cmd == 'reduzir-transparencia':
            if resto == ['estado']:
                print('sim' if d['reduzir_transparencia'] else 'nao')
                return 0
            if resto not in (['sim'], ['nao'], ['não']):
                raise ValueError('reduzir-transparencia sim|nao|estado')
            d['reduzir_transparencia'] = resto[0] == 'sim'
            gravar_config(d)
            aplicar_transparencia(sis or Sistema(), d['reduzir_transparencia'])
            print('Reduzir transparência: ' + ('sim' if d['reduzir_transparencia'] else 'não'))
            return 0
        elif cmd == 'pasta':
            if not resto:
                raise ValueError('pasta destaque|azul|#cor')
            if resto[0] not in ('destaque', 'azul'):
                hex_rgb(resto[0])
            d['pasta'] = resto[0]
        elif cmd == 'barra-lateral':
            if not resto or resto[0] not in LATERAL:
                raise ValueError('barra-lateral pequeno|medio|grande')
            d['barra_lateral'] = resto[0]
            gravar_config(d)
            print(f'Barra lateral: {resto[0]}')
            return 0
        elif cmd == 'previas':
            for m, f in gerar_previas(d).items():
                print(f'{m}={f}')
            return 0
        elif cmd == 'limpar-cache':
            limpar_cache()
            return 0
        elif cmd != 'atualizar':
            raise ValueError(f'comando desconhecido: {cmd}')
    except ValueError as e:
        print(f'macbook-estilo: {e}', file=sys.stderr)
        return 2
    gravar_config(d)
    nome, _ = atualizar(sis, plank='--sem-dock' not in resto)
    print(f"Ícones: {d['modo']} (tema {nome})")
    return 0


if __name__ == '__main__':
    sys.exit(main())
