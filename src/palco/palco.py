#!/usr/bin/env python3
"""Palco (Stage Manager do macOS): liga, desliga e ajusta. O trabalho com as janelas é do script do KWin
`pomar-palco` (kwin/pomar-palco); aqui ficam as opções e o que o script não alcança:

- kwinrc [Script-pomar-palco]: Ativo, Janelas (todas|uma), AppsRecentes, CliqueMesa (sempre|palco), Escuro e
  ReduzirTransparencia (para o desenho da faixa). O script relê no "reconfigure" do KWin, sem recarregar.
- kwinrc [Compositing] HiddenPreviews=6 enquanto o Palco está ligado: o KWin mantém o conteúdo das janelas
  minimizadas e as miniaturas da faixa continuam vivas. O valor anterior volta ao desligar.
- "Mostrar itens da mesa" desligado: os ícones da mesa (Folder View do Plasma) somem enquanto o Palco está
  ligado, por um filtro que não casa com nada (filterMode/filterPattern); o filtro anterior volta ao desligar.

Uso: macbook-palco ligar | desligar | alternar | estado [--json]
     macbook-palco definir ligado sim|nao | itens-mesa sim|nao | apps-recentes sim|nao | janelas todas|uma
                           | clique-mesa sempre|palco
`estado` mostra uma linha por opção, com o mesmo nome e os mesmos valores do `definir` (ligado=sim,
apps-recentes=nao, janelas=uma...): é o que Mesa e Dock lê por `macbook-dock estado` (prefixo palco-).
"""
import json
import os
import shutil
import subprocess
import sys
import time

__version__ = '1.0.0'
GRUPO = 'Script-pomar-palco'
SCRIPT = 'pomar-palco'
FILTRO_OCULTO = 'pomar-palco-nenhum-item'
PADRAO = {'Ativo': 'false', 'Janelas': 'todas', 'AppsRecentes': 'true', 'CliqueMesa': 'palco', 'ItensMesa': 'false'}
OPCOES = {
    'itens-mesa': ('ItensMesa', {'sim': 'true', 'nao': 'false'}),
    'apps-recentes': ('AppsRecentes', {'sim': 'true', 'nao': 'false'}),
    'janelas': ('Janelas', {'todas': 'todas', 'uma': 'uma'}),
    'clique-mesa': ('CliqueMesa', {'sempre': 'sempre', 'palco': 'palco'}),
}

JS_LER_FILTRO = r'''
var r = [];
desktops().forEach(function (d) {
  if (d.type !== "org.kde.plasma.folder") return;
  d.currentConfigGroup = ["General"];
  r.push(String(d.readConfig("filterMode", 0)) + "|" + String(d.readConfig("filterPattern", "*")));
});
print(r.join("\n"));
'''

JS_GRAVAR_FILTRO = r'''
var modo = %d, padrao = %s;
desktops().forEach(function (d) {
  if (d.type !== "org.kde.plasma.folder") return;
  d.currentConfigGroup = ["General"];
  d.writeConfig("filterMode", modo);
  d.writeConfig("filterPattern", padrao);
  d.reloadConfig();
});
'''


class Sistema:
    """Chamadas ao KDE. Os testes trocam por um falso."""

    def rodar(self, *args):
        if not shutil.which(args[0]):
            return 1, ''
        try:
            r = subprocess.run(list(args), capture_output=True, text=True, timeout=15)
            return r.returncode, r.stdout
        except (OSError, subprocess.SubprocessError):
            return 1, ''

    def ler(self, chave, padrao='', grupo=GRUPO, arquivo='kwinrc'):
        rc, out = self.rodar('kreadconfig5', '--file', arquivo, '--group', grupo, '--key', chave, '--default', padrao)
        return out.strip() if rc == 0 else padrao

    def gravar(self, chave, valor, grupo=GRUPO, arquivo='kwinrc'):
        if valor is None:
            return self.rodar('kwriteconfig5', '--file', arquivo, '--group', grupo, '--key', chave, '--delete')
        return self.rodar('kwriteconfig5', '--file', arquivo, '--group', grupo, '--key', chave, '--', str(valor))

    def reconfigurar(self):
        self.rodar('qdbus', 'org.kde.KWin', '/KWin', 'reconfigure')

    def plasma(self, js):
        return self.rodar('qdbus', 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript', js)

    def script_carregado(self):
        rc, out = self.rodar('qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.isScriptLoaded', SCRIPT)
        return rc == 0 and out.strip() == 'true'

    def carregar_script(self):
        for base in (os.path.expanduser('~/.local/share/kwin/scripts'), '/usr/local/share/kwin/scripts',
                     '/usr/share/kwin/scripts'):
            f = os.path.join(base, SCRIPT, 'contents', 'ui', 'main.qml')
            if os.path.isfile(f):
                self.rodar('qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.loadDeclarativeScript', f, SCRIPT)
                self.rodar('qdbus', 'org.kde.KWin', '/Scripting', 'org.kde.kwin.Scripting.start')
                return True
        return False


def _escuro():
    try:
        with open(os.path.expanduser('~/.config/macbook-aparencia'), encoding='utf-8') as f:
            return f.read().strip() == 'escuro'
    except OSError:
        return False


def _reduzir():
    try:
        import pomar_estilo
        return pomar_estilo.transparencia_reduzida()
    except Exception:          # módulo do Estilo ausente: transparência normal
        return False


def estado(sis):
    d = {k: sis.ler(k, v) for k, v in PADRAO.items()}
    return {'ligado': d['Ativo'] == 'true', 'janelas': d['Janelas'], 'apps_recentes': d['AppsRecentes'] == 'true',
            'clique_mesa': d['CliqueMesa'], 'itens_mesa': d['ItensMesa'] == 'true'}


def _itens_mesa(sis, mostrar):
    """Esconde (ou devolve) os ícones da mesa, guardando o filtro que a pessoa tinha."""
    if mostrar:
        antes = sis.ler('FiltroMesaAntes', '')
        if not antes:
            return
        modo, _, padrao = antes.partition('|')
        try:
            modo = int(modo)
        except ValueError:
            modo = 0
        sis.plasma(JS_GRAVAR_FILTRO % (modo, json.dumps(padrao or '*')))
        sis.gravar('FiltroMesaAntes', None)
        return
    rc, out = sis.plasma(JS_LER_FILTRO)
    atual = (out.strip().splitlines() or ['0|*'])[0] if rc == 0 else '0|*'
    if FILTRO_OCULTO not in atual and not sis.ler('FiltroMesaAntes', ''):
        sis.gravar('FiltroMesaAntes', atual)
    sis.plasma(JS_GRAVAR_FILTRO % (1, json.dumps(FILTRO_OCULTO)))


def ligar(sis, espera=1.8):
    hp = sis.ler('HiddenPreviews', '', grupo='Compositing')
    if sis.ler('Ativo', 'false') != 'true' and not sis.ler('HiddenPreviewsAntes', ''):
        sis.gravar('HiddenPreviewsAntes', hp or 'padrao')
    if hp != '6':
        # Mudar HiddenPreviews reinicia o compositor: primeiro isso, depois o Palco (a faixa criada antes do
        # reinício ficaria invisível)
        sis.gravar('HiddenPreviews', '6', grupo='Compositing')
        sis.reconfigurar()
        time.sleep(espera)
    sis.gravar('Escuro', 'true' if _escuro() else 'false')
    sis.gravar('ReduzirTransparencia', 'true' if _reduzir() else 'false')
    sis.gravar('Ativo', 'true')
    if sis.ler('ItensMesa', 'false') != 'true':
        _itens_mesa(sis, False)
    if not sis.script_carregado():
        sis.carregar_script()
    sis.reconfigurar()


def desligar(sis):
    sis.gravar('Ativo', 'false')
    _itens_mesa(sis, True)
    sis.reconfigurar()
    antes = sis.ler('HiddenPreviewsAntes', '')
    if antes:
        sis.gravar('HiddenPreviews', None if antes == 'padrao' else antes, grupo='Compositing')
        sis.gravar('HiddenPreviewsAntes', None)
        sis.reconfigurar()


def estado_texto(e):
    """As linhas de `estado`: chaves e valores iguais aos do `definir`."""
    return '\n'.join(f'{k.replace("_", "-")}={("sim" if v else "nao") if isinstance(v, bool) else v}'
                     for k, v in e.items())


def definir(sis, opcao, valor):
    if opcao == 'ligado' and valor in ('sim', 'nao'):      # o interruptor de Mesa e Dock
        (ligar if valor == 'sim' else desligar)(sis)
        return
    if opcao not in OPCOES or valor not in OPCOES[opcao][1]:
        raise ValueError(f'opção inválida: {opcao} {valor}')
    chave, mapa = OPCOES[opcao]
    sis.gravar(chave, mapa[valor])
    if opcao == 'itens-mesa' and sis.ler('Ativo', 'false') == 'true':
        _itens_mesa(sis, valor == 'sim')
    sis.reconfigurar()


def main(argv=None, sis=None):
    a = list(sys.argv[1:] if argv is None else argv)
    sis = sis or Sistema()
    if not a or a[0] in ('-h', '--help'):
        print(__doc__.split('Uso:', 1)[1].strip())
        return 0 if a else 1
    try:
        if a[0] == 'ligar':
            ligar(sis)
        elif a[0] == 'desligar':
            desligar(sis)
        elif a[0] == 'alternar':
            (desligar if estado(sis)['ligado'] else ligar)(sis)
        elif a[0] == 'estado':
            e = estado(sis)
            if '--json' in a:
                print(json.dumps(e, ensure_ascii=False))
            else:
                print(estado_texto(e))
            return 0
        elif a[0] == 'definir' and len(a) == 3:
            definir(sis, a[1], a[2])
        elif a[0] == '--version':
            print(f'macbook-palco {__version__}')
            return 0
        else:
            raise ValueError('comando desconhecido; veja macbook-palco --help')
    except ValueError as e:
        print(f'macbook-palco: {e}', file=sys.stderr)
        return 2
    if a[0] in ('ligar', 'desligar', 'alternar'):
        print('Palco: ' + ('ligado' if estado(sis)['ligado'] else 'desligado'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
