# Integrar: Emoji e Símbolos (⌃⌘Espaço) e o Visualizador de Caracteres

Tudo o que é do recurso está em `scripts/remote/arquivos/emoji/`. Fora dela, nada foi alterado.
Abaixo, as mudanças a fazer nos arquivos compartilhados (uma por vez).

## 1. keyd.conf (⌃⌘Espaço → Ctrl+Meta+Espaço)

Em `scripts/remote/arquivos/keyd.conf`, na seção `[cmd+control]` já existente (a de `q = M-l`, `f = M-S-f`,
`v = M-v`), acrescentar:

```
# Ctrl+Cmd+Espaço: Emoji e Símbolos (o residente macbook-emoji atende Ctrl+Meta+Espaço; Meta não existe no
# teclado do MacBook, então não colide)
space = C-M-space
```

Sem a linha, ⌃⌘Espaço cai na camada `[cmd]` (`space = A-space`, a Busca). Conferido com `keyd check` e de
ponta a ponta na VM (ver o fim deste arquivo).

## 2. Etapa de instalação (75-macos.sh)

Depois de instalar os apps do macOS (antes do bloco "7) Aplica agora na sessão aberta"):

```bash
# Emoji e Símbolos (⌃⌘Espaço) e o Visualizador de Caracteres; o residente registra o atalho no kglobalaccel
bash "$ARQ/emoji/instalar.sh" || aviso "Emoji e Símbolos não instalado"
```

No bloco `--remover`:

```bash
  bash "$ARQ/emoji/instalar.sh" --remover || true
```

O `instalar.sh` já instala o autostart do residente e, com a sessão aberta, sobe o residente pelo
`systemd-run --user` (como os outros residentes). Pacotes (todos já instalados pelo projeto; o script confere e
instala se faltar): `fonts-noto-color-emoji`, `xdotool`, `x11-utils`, `wmctrl`, `python3-pyqt5`.
Não reinicia o kglobalaccel nem o Plasma.

## 3. Testes (85-testes.sh)

Junto dos outros `teste_app`:

```bash
teste_app "Emoji e Símbolos"      emoji/teste_emoji.py /usr/local/lib/pomar/emoji/emoji_app.py
chk "Emoji: residente no ar"            "sess pgrep -u \$DESKTOP_USER -f 'emoji_app.py --residente' >/dev/null"
chk "Emoji: atalho ⌃⌘Espaço registrado" "sess qdbus org.kde.kglobalaccel /component/macbook_emoji org.kde.kglobalaccel.Component.shortcutNames | grep -qx abrir"
chk "Emoji: keyd entrega ⌃⌘Espaço"      "grep -A6 '^\[cmd+control\]' /etc/keyd/default.conf | grep -q '^space = C-M-space'"
chk "Emoji: fonte colorida"             "fc-list | grep -q 'Noto Color Emoji'"
```

E, de ponta a ponta pelo teclado virtual, em `scripts/remote/arquivos/testes/teste_atalhos.py` (seção "janelas e
apps"; usa os auxiliares que já existem lá):

```python
@caso('Emoji e Símbolos', 'Ctrl+Cmd+Espaço abre o popover; digitar busca; Enter insere no Kate')
def _():
    w = kate()
    tecla('ctrl+cmd+espaco')
    assert esperar(lambda: u('xdotool', 'search', '--onlyvisible', '--name', '^Emoji e Símbolos$'), 3)
    for c in 'pizza':
        tecla(c)
    tecla('enter')
    tecla('cmd+s')
    assert esperar(lambda: '🍕' in open(ARQ_KATE, encoding='utf-8').read(), 4)
```

(`ARQ_KATE` = o arquivo que o `kate()` do teste abre; ajustar ao nome usado lá.)

## 4. Menu Editar ▸ Emoji e Símbolos nos apps do projeto (opcional)

O Plasma não tem um menu Editar global: cada app tem o seu. Nos apps PyQt5 do projeto que têm menu Editar
(`finder/arquivos.py`, `fotos/fotos.py`, `musica/musica.py`, `previa/previa.py`, `monitor/monitor.py`,
`discos/discos.py`, `photobooth/photobooth.py`), acrescentar no fim do menu Editar, como no Mac:

```python
        m.addSeparator()
        a = m.addAction('Emoji e Símbolos')
        a.setShortcut(QKeySequence('Ctrl+Meta+Space'))        # ⌃⌘Espaço (o atalho global já abre; aqui é a dica)
        a.setShortcutContext(Qt.WidgetShortcut)               # não disputa a tecla com o kglobalaccel
        a.triggered.connect(lambda: QProcess.startDetached('macbook-emoji', []))
```

Com o `macmenu`, o atalho aparece como ⌃⌘Espaço. Rodar os testes de cada app alterado.

## 5. docs/DECISOES.md

```
| 2026-12-24 | Emoji e Símbolos próprio (PyQt5), não o plasma-emojier | Popover do Mac (busca pt/en, Usados Frequentemente, categorias na barra de baixo, tons ao segurar) e o Visualizador de Caracteres com as categorias de símbolos, prévia, ponto de código e Favoritos; o emojier do Plasma é uma janela comum, sem nada disso |
| 2026-12-24 | Dados do CLDR 46 e do emoji-test 15.1 (unicode.org) num JSON próprio de 530 KB | O Ubuntu não traz as anotações em pt fora do Plasma (/usr/share/plasma/emoji/*.dict, formato interno); gerar do oficial dá nomes e palavras-chave em pt e en e a ordem do teclado do Unicode. Unicode License V3 |
| 2026-12-24 | Inserir sempre por colar (Ctrl+V; Ctrl+Shift+V nos terminais), restaurando a Área de Transferência | O xdotool type 3.2016 não digita emoji fora do plano básico (nem no Kate) e o Chrome ignora as teclas que ele remapeia (→, é). O texto vai marcado com x-kde-passwordManagerHint: o Klipper não o guarda. Testado no Kate, Chrome (barra de endereço), LibreOffice Writer e Konsole |
| 2026-12-24 | ⌃⌘Espaço = Ctrl+Meta+Espaço (keyd) atendido pelo residente via D-Bus do kglobalaccel | Pelo .desktop com X-KDE-Shortcuts o KDE abre um processo novo a cada vez: 1,1 s na VM. Com o residente registrado no kglobalaccel o popover aparece em 120–150 ms; RssAnon ~48 MB, como a Central |
| 2026-12-24 | O popover prende o teclado até o KWin dar o foco | O KWin leva até 400 ms para entregar o foco; sem isso, o que se digita logo depois do atalho ia para o app de trás |
| 2026-12-24 | Popover junto do ponteiro, não do cursor de texto | O X11 não informa o cursor de texto; o AT-SPI só para apps com acessibilidade ligada. Ponteiro fora da janela ativa: abre no alto dela |
```

## 6. Créditos (publico/docs/CREDITOS.md e CREDITS.en.md)

Linha na tabela (pt):

```
| [Unicode CLDR](https://cldr.unicode.org) e [Unicode Emoji](https://unicode.org/emoji/) | nomes, palavras-chave (pt/en) e ordem dos emoji e símbolos do Emoji e Símbolos | CLDR 46, Emoji 15.1 (gerado em `emoji/emoji.json`) | Unicode License V3 |
| [Noto Color Emoji](https://github.com/googlefonts/noto-emoji) | desenho dos emoji | do Ubuntu | OFL-1.1 |
```

(en):

```
| [Unicode CLDR](https://cldr.unicode.org) and [Unicode Emoji](https://unicode.org/emoji/) | names, keywords (pt/en) and order of the emoji and symbols in Emoji & Symbols | CLDR 46, Emoji 15.1 (generated into `emoji/emoji.json`) | Unicode License V3 |
| [Noto Color Emoji](https://github.com/googlefonts/noto-emoji) | emoji artwork | from Ubuntu | OFL-1.1 |
```

Diferente dos outros projetos da tabela, os dados do Unicode **são** copiados para o repositório (o
`emoji.json` gerado, com `LICENSE-UNICODE.txt` ao lado), como a licença permite.

## 7. Atalhos (publico/docs/ATALHOS.md e o equivalente em inglês)

```
| ⌃⌘Espaço | Emoji e Símbolos |
```
(en: `| ⌃⌘Space | Emoji & Symbols |`)

## 8. scripts/publicar/apps.py

O nome que aparece na tela é o do Mac ("Emoji e Símbolos", "Visualizador de Caracteres"), que é descritivo e não
uma marca. Se entrar na lista de apps, a proposta de nome público é **Sementes** (en **Seeds**): pequenas, cabem
em qualquer canto do texto.

```python
    dict(repo='pomar-seeds', nome='Sementes', en='Seeds', pagina='sementes',
         papel='Emoji e Símbolos do macOS', papel_en='macOS-style Emoji & Symbols picker',
         fontes=['emoji'], bin='macbook-emoji', imagens=['sementes-popover', 'sementes-visualizador'],
         resumo='Emoji e símbolos como no macOS: ⌃⌘Espaço abre o popover com busca em português e inglês, e o Visualizador de Caracteres mostra setas, moedas, matemática e muito mais.',
         resumo_en='Emoji and symbols like on macOS: ⌃⌘Space opens the popover with search in Portuguese and English, and the Character Viewer shows arrows, currency, math and more.',
         itens=['⌃⌘Espaço abre o popover junto do ponteiro, na hora (fica residente)',
                'Buscar por nome ou palavra-chave, em português ou em inglês, sem precisar de acento',
                'Usados Frequentemente primeiro e as categorias do Mac na barra de baixo',
                'Segure o clique num emoji para escolher o tom de pele; ele fica lembrado',
                'Setas movem, Enter insere, Esc fecha; digitar vai direto para a busca',
                'Visualizador de Caracteres: Setas, Pontuação, Moedas, Matemáticos, Letras Latinas, Pictogramas, Técnicos, Sinais e Estrelas, com prévia grande, ponto de código e caracteres relacionados',
                'Favoritos, e duplo clique insere com a janela aberta',
                'Insere no app que estava em uso (também em terminais) e devolve a Área de Transferência como estava'],
         itens_en=['⌃⌘Space opens the popover next to the pointer, instantly (it stays resident)',
                   'Search by name or keyword, in Portuguese or English, accents optional',
                   'Frequently Used first and the Mac categories in the bottom bar',
                   'Press and hold an emoji to pick a skin tone; it is remembered',
                   'Arrow keys move, Return inserts, Esc closes; typing goes straight to search',
                   'Character Viewer: Arrows, Punctuation, Currency, Math, Latin, Pictographs, Technical, Signs and Stars, with a large preview, code point and related characters',
                   'Favorites, and double-click inserts while the window stays open',
                   'Inserts into the app you were using (terminals too) and puts the clipboard back as it was'],
         atalhos=[('⌃⌘Espaço', 'abrir Emoji e Símbolos', 'open Emoji & Symbols'),
                  ('← → ↑ ↓', 'mover na grade', 'move in the grid'),
                  ('Enter', 'inserir', 'insert'), ('Esc', 'fechar', 'close'),
                  ('segurar o clique', 'tons de pele', 'skin tones')]),
```

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Emoji e Símbolos (⌃⌘Espaço) → Sementes | Emoji & Symbols (⌃⌘Space) → Seeds |
| Visualizador de Caracteres → Sementes ▸ Visualizador de Caracteres | Character Viewer → Seeds ▸ Character Viewer |
| 🌐 (tecla Globo) → ⌃⌘Espaço | 🌐 (Globe key) → ⌃⌘Space |

## Conferido na VM

- `keyd.conf` corrigido (cópia temporária, original restaurado e conferido com `diff`): com o teclado virtual
  (uinput, passa pelo keyd como o físico), `keyd monitor` mostra ⌃⌘Espaço saindo como
  `leftcontrol+leftmeta+space`, o kglobalaccel emite `globalShortcutPressed macbook-emoji abrir` e o popover
  abre; "pizza" digitado 200 ms depois do atalho cai na busca e Enter insere 🍕 no Kate (3 de 3 tentativas).
