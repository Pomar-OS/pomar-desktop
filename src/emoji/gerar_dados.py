#!/usr/bin/env python3
"""Gera emoji.json (os dados do Emoji e Símbolos) a partir dos arquivos oficiais do Unicode.

Uso (no servidor do projeto, não no alvo):
  python3 -I gerar_dados.py PASTA_CLDR emoji-test.txt [charset.txt] > emoji.json

- PASTA_CLDR: a pasta `common/` do cldr-common-46.0.zip (https://unicode.org/Public/cldr/46/), com
  annotations/{pt,en}.xml e annotationsDerived/{pt,en}.xml (nomes e palavras-chave em português e inglês).
- emoji-test.txt: https://unicode.org/Public/emoji/15.1/emoji-test.txt (a ordem e os grupos do teclado de emoji).
- charset.txt (opcional): saída de `fc-list --format '%{charset}\\n'` numa máquina com as fontes do projeto;
  os símbolos que nenhuma fonte desenha ficam de fora (não aparecem como quadradinhos).

Dados: Unicode, Inc., sob a Unicode License V3 (LICENSE-UNICODE.txt).
"""
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

# Categorias de emoji do macOS (os dois primeiros grupos do Unicode viram "Carinhas e Pessoas")
GRUPOS = {'Smileys & Emotion': 0, 'People & Body': 0, 'Animals & Nature': 1, 'Food & Drink': 2,
          'Activities': 3, 'Travel & Places': 4, 'Objects': 5, 'Symbols': 6, 'Flags': 7}
TONS = '\U0001F3FB\U0001F3FC\U0001F3FD\U0001F3FE\U0001F3FF'

# Categorias de símbolos do Visualizador de Caracteres: (chave, faixas, filtro do nome em inglês ou None)
SIMBOLOS = [
    ('setas', [(0x2190, 0x21FF), (0x27F0, 0x27FF), (0x2900, 0x297F), (0x2B00, 0x2BFF), (0x1F800, 0x1F8FF)],
     r'ARROW|HARPOON'),
    ('pontuacao', [(0x21, 0x2F), (0x3A, 0x40), (0x5B, 0x60), (0x7B, 0x7E), (0xA1, 0xBF), (0x2010, 0x205E),
                   (0x2E00, 0x2E4F)], r'.'),
    ('matematica', [(0x2B, 0x2B), (0x3C, 0x3E), (0xAC, 0xAC), (0xB0, 0xB1), (0xB5, 0xB5), (0xD7, 0xD7),
                    (0xF7, 0xF7), (0x2030, 0x2031), (0x2200, 0x22FF), (0x27C0, 0x27EF), (0x2980, 0x29FF),
                    (0x2A00, 0x2AFF), (0x2150, 0x215F)], r'.'),
    ('moeda', [(0x24, 0x24), (0xA2, 0xA5), (0x20A0, 0x20C0), (0x0E3F, 0x0E3F), (0x058F, 0x058F),
               (0x060B, 0x060B), (0x09F3, 0x09F3), (0x17DB, 0x17DB), (0xFDFC, 0xFDFC)], r'.'),
    ('latino', [(0xC0, 0xFF), (0x100, 0x24F), (0x1E00, 0x1EFF), (0x2100, 0x214F)], r'.'),
    ('pictogramas', [(0x2600, 0x27BF)], r'^(?!.*(ARROW|STAR|ASTERISK|FLORETTE|DINGBAT NEGATIVE|CIRCLED))'),
    ('tecnicos', [(0x2300, 0x23FF)], r'.'),
    ('sinais', [(0xA9, 0xA9), (0xAE, 0xAE), (0x2122, 0x2122), (0x2117, 0x2117), (0x2120, 0x2120),
                (0x2116, 0x2116), (0x2139, 0x2139), (0x2460, 0x24FF), (0x2776, 0x2793), (0x3251, 0x325F),
                (0x32B1, 0x32BF), (0x1F100, 0x1F10C)], r'.'),
    ('marcadores', [(0x2022, 0x2023), (0x2043, 0x2043), (0x204C, 0x204D), (0x2219, 0x2219), (0x25A0, 0x25FF),
                    (0x2605, 0x2606), (0x2721, 0x274B), (0x2B1B, 0x2B2F), (0x2B50, 0x2B59), (0x2BBA, 0x2BC8)],
     r'.'),
]
# Categorias gerais do Unicode que valem como símbolo ou letra
_CAT_OK = re.compile(r'^(L|N|P|S)')


def sem_acento(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')


def ler_anotacoes(*arquivos):
    """{caractere sem FE0F: (nome, [palavras])} de um ou mais XML do CLDR (os derivados completam)."""
    d = {}
    for arq in arquivos:
        if not Path(arq).is_file():
            continue
        for a in ET.parse(arq).getroot().iter('annotation'):
            cp = a.get('cp', '').replace('\uFE0F', '')
            t = (a.text or '').strip()
            if not cp or not t or t == '↑↑↑':
                continue
            nome, palavras = d.get(cp, ('', []))
            if a.get('type') == 'tts':
                nome = nome or t
            else:
                palavras = palavras or [p.strip() for p in t.split('|') if p.strip()]
            d[cp] = (nome, palavras)
    return d


def ler_teste(arq):
    """[(caractere, grupo, subgrupo)] com os emoji totalmente qualificados, na ordem do teclado."""
    r, grupo, sub = [], '', ''
    for linha in Path(arq).read_text(encoding='utf-8').splitlines():
        if linha.startswith('# group:'):
            grupo = linha.split(':', 1)[1].strip()
        elif linha.startswith('# subgroup:'):
            sub = linha.split(':', 1)[1].strip()
        elif linha and not linha.startswith('#') and '; fully-qualified' in linha:
            cps = linha.split(';', 1)[0].split()
            r.append((''.join(chr(int(c, 16)) for c in cps), grupo, sub))
    return r


def ler_charset(arq):
    """Conjunto de pontos de código que alguma fonte desenha."""
    s = set()
    for linha in Path(arq).read_text().split():
        a, _, b = linha.partition('-')
        try:
            s.update(range(int(a, 16), int(b or a, 16) + 1))
        except ValueError:
            pass
    return s


def blob(*partes):
    """Texto de busca: tudo em minúsculas, sem acento, separado por |."""
    vistos, r = set(), []
    for p in partes:
        for x in ([p] if isinstance(p, str) else p):
            x = sem_acento(x)
            if x and x not in vistos:
                vistos.add(x)
                r.append(x)
    return '|'.join(r)


def gerar(cldr, teste, charset=None):
    cldr = Path(cldr)
    pt = ler_anotacoes(cldr / 'annotations/pt.xml', cldr / 'annotationsDerived/pt.xml')
    en = ler_anotacoes(cldr / 'annotations/en.xml', cldr / 'annotationsDerived/en.xml')
    fontes = ler_charset(charset) if charset else None

    emoji, subgrupos, base_de = [], [], {}
    for c, grupo, sub in ler_teste(teste):
        if grupo not in GRUPOS:
            continue                          # "Component" (tons e cabelos isolados)
        chave = c.replace('\uFE0F', '')
        tons = [t for t in TONS if t in c]
        if tons:
            # Variação de tom: só os tons iguais (um tom para a pessoa toda), como no popover do macOS
            if len(set(tons)) != 1:
                continue
            base = c
            for t in TONS:
                base = base.replace(t, '')
            i = base_de.get(base) if base in base_de else base_de.get(base.replace('\uFE0F', ''))
            if i is None:
                # base com FE0F (✌️ → ✌🏻): procura sem o seletor
                i = next((j for b, j in base_de.items() if b.replace('\uFE0F', '') == base.replace('\uFE0F', '')), None)
            if i is not None and len(emoji[i]['t']) < 5:
                emoji[i]['t'].append(c)
            continue
        if sub not in subgrupos:
            subgrupos.append(sub)
        npt, kpt = pt.get(chave, ('', []))
        nen, ken = en.get(chave, ('', []))
        if not nen:
            continue
        base_de[c] = len(emoji)
        emoji.append({'c': c, 'g': GRUPOS[grupo], 's': subgrupos.index(sub), 'pt': npt or nen, 'en': nen,
                      'b': blob(npt, kpt, nen, ken), 't': []})

    saida_emoji = []
    for e in emoji:
        x = [e['c'], e['g'], e['s'], e['pt'], e['en'], e['b']]
        if len(e['t']) == 5:
            x.append(e['t'])
        saida_emoji.append(x)

    simbolos = {}
    for chave, faixas, filtro in SIMBOLOS:
        lista, vistos = [], set()
        for a, b in faixas:
            for cp in range(a, b + 1):
                c = chr(cp)
                nome = unicodedata.name(c, '')
                if not nome or cp in vistos or not _CAT_OK.match(unicodedata.category(c)):
                    continue
                if filtro and not re.search(filtro, nome):
                    continue
                if fontes is not None and cp not in fontes:
                    continue
                vistos.add(cp)
                npt, kpt = pt.get(c, ('', []))
                nen, ken = en.get(c, ('', []))
                lista.append([c, npt, nome, blob(npt, kpt, nen, ken, nome)])
        simbolos[chave] = lista

    return {'versao': 'Emoji 15.1, CLDR 46', 'emoji': saida_emoji, 'simbolos': simbolos}


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    d = gerar(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    json.dump(d, sys.stdout, ensure_ascii=False, separators=(',', ':'))
