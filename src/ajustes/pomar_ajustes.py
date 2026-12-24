"""Peças comuns dos programas dos módulos Cantos Ativos, Night Shift, Barra de Menus e Usuário dos Ajustes.

Tudo o que toca a máquina passa por `rodar` (os testes trocam por um falso): kreadconfig5/kwriteconfig5, qdbus,
systemctl/systemd-run. A configuração de cada módulo fica num JSON em ~/.config (gravação atômica).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

__version__ = '1.0'

try:
    import marca                      # comum/marca.py: nomes da marca ativa (Pomar, ou o pacote instalado)
except ImportError:                   # rodando do repositório
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'comum'))
    try:
        import marca
    except ImportError:
        marca = None


def texto_marca(modelo):
    """'{launchpad}' → 'Colheita' (ou 'Launchpad' no pacote apple)."""
    if marca is None:
        return modelo.replace('{launchpad}', 'Colheita').replace('{missioncontrol}', 'Panorama') \
                     .replace('{spotlight}', 'Farol')
    return marca.texto(modelo)


def _rodar(args, entrada=None, t=10):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=t, input=entrada)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, ''


def rodar(args, entrada=None, t=10):
    """(código, saída) de um comando. Trocado nos testes."""
    return _rodar(args, entrada, t)


def soltar(args):
    """Inicia um programa sem esperar (fora do grupo de processos de quem chamou). Trocado nos testes."""
    try:
        subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- KConfig (kwinrc, kdeglobals…)
def kler(arquivo, grupos, chave, padrao=''):
    if isinstance(grupos, str):
        grupos = [grupos]
    args = ['kreadconfig5', '--file', arquivo]
    for g in grupos:
        args += ['--group', g]
    c, v = rodar(args + ['--key', chave, '--default', padrao])
    v = (v or '').rstrip('\n')
    return v if c == 0 and v != '' else padrao


def kgravar(arquivo, grupos, chave, valor, avisar=True):
    """kwriteconfig5 e, com avisar, o sinal org.kde.kconfig.notify (o que o --notify faria; o kwriteconfig5 do
    Ubuntu 24.04 não tem a opção): o KWin relê na hora as chaves avisadas (Night Color, cantos)."""
    if isinstance(grupos, str):
        grupos = [grupos]
    args = ['kwriteconfig5', '--file', arquivo]
    for g in grupos:
        args += ['--group', g]
    if isinstance(valor, bool):
        valor = 'true' if valor else 'false'
    ok = rodar(args + ['--key', chave, '--', str(valor)])[0] == 0
    if ok and avisar:
        avisar_kconfig(arquivo, grupos, [chave])
    return ok


def avisar_kconfig(arquivo, grupos, chaves):
    """Emite ConfigChanged em /<arquivo> (formato do KConfigWatcher: grupos aninhados separados por \x1d)."""
    if isinstance(grupos, str):
        grupos = [grupos]
    grupo = '\x1d'.join(grupos).replace('"', '')
    lista = ', '.join('b"%s"' % c.replace('"', '') for c in chaves)
    return rodar(['gdbus', 'emit', '--session', '--object-path', '/' + arquivo.lstrip('/'),
                  '--signal', 'org.kde.kconfig.notify.ConfigChanged', '{"%s": [%s]}' % (grupo, lista)])[0] == 0


def kapagar(arquivo, grupos, chave):
    if isinstance(grupos, str):
        grupos = [grupos]
    args = ['kwriteconfig5', '--file', arquivo]
    for g in grupos:
        args += ['--group', g]
    return rodar(args + ['--key', chave, '--delete'])[0] == 0


def qdbus(*args):
    c, v = rodar(['qdbus'] + [str(a) for a in args])
    return v.strip() if c == 0 else None


def kwin_reconfigurar():
    qdbus('org.kde.KWin', '/KWin', 'reconfigure')


# ---------------------------------------------------------------- arquivos
def dir_config():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')


def dir_estado():
    return Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state')


def ler_json(caminho, padrao=None):
    try:
        with open(caminho, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def gravar_json(caminho, dados):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_name(caminho.name + '.novo')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, caminho)


def mesclar(padrao, dados):
    """Cópia do padrão com os valores conhecidos de `dados` (chaves desconhecidas e tipos errados ficam de fora)."""
    r = {}
    for k, v in padrao.items():
        d = dados.get(k) if isinstance(dados, dict) else None
        if isinstance(v, dict):
            r[k] = mesclar(v, d if isinstance(d, dict) else {})
        elif d is not None and (type(d) is type(v) or (isinstance(v, (int, float)) and isinstance(d, (int, float))
                                                       and not isinstance(d, bool))):
            r[k] = d
        else:
            r[k] = v
    return r


def saida(dados, como_json):
    """Imprime o estado: JSON (para o módulo dos Ajustes) ou chave=valor (para scripts e testes)."""
    if como_json:
        print(json.dumps(dados, ensure_ascii=False))
        return
    def plano(prefixo, v):
        if isinstance(v, dict):
            for k, x in v.items():
                plano(f'{prefixo}{k}.', x) if isinstance(x, dict) else print(f'{prefixo}{k}={_txt(x)}')
        else:
            print(f'{prefixo[:-1]}={_txt(v)}')
    for k, v in dados.items():
        if isinstance(v, dict):
            plano(k + '.', v)
        elif not isinstance(v, list):
            print(f'{k}={_txt(v)}')


def _txt(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return '' if v is None else str(v)


def sim_nao(v):
    s = str(v).strip().lower()
    if s in ('sim', 'true', '1', 'yes', 'ligado', 'on'):
        return True
    if s in ('nao', 'não', 'false', '0', 'no', 'desligado', 'off'):
        return False
    raise ValueError(f'esperava sim ou nao, não "{v}"')


class Erro(Exception):
    """Erro para o usuário: a mensagem vai para a saída de erro e o código de saída é 2."""


def principal(funcao, nome):
    try:
        sys.exit(funcao(sys.argv[1:]) or 0)
    except (Erro, ValueError) as e:
        print(f'{nome}: {e}', file=sys.stderr)
        sys.exit(2)


def fundo_atual():
    """Caminho da imagem da mesa (para desenhar a tela em miniatura), ou ''."""
    import re
    arq = dir_config() / 'plasma-org.kde.plasma.desktop-appletsrc'
    try:
        texto = arq.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return ''
    grupo = ''
    for linha in texto.splitlines():
        if linha.startswith('['):
            grupo = linha.strip()
        elif re.fullmatch(r'\[Containments\]\[\d+\]\[Wallpaper\]\[org\.kde\.image\]\[General\]', grupo) \
                and linha.startswith('Image='):
            v = linha[6:].strip()
            v = v[7:] if v.startswith('file://') else v
            if os.path.isdir(v):                  # pacote de fundo: a maior imagem de contents/images
                imgs = sorted(Path(v, 'contents', 'images').glob('*'))
                v = str(imgs[-1]) if imgs else ''
            if v and os.path.isfile(v):
                return v
    return ''
