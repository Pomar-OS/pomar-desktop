# Integrar: janelas lado a lado

Tudo o que é do recurso está em `scripts/remote/arquivos/janelas/`. Fora dela, nada foi alterado.
Abaixo, as mudanças a fazer nos arquivos compartilhados (uma por vez).

## 1. keyd.conf (Control+Option → Meta+Ctrl+Alt)

Acrescentar ao fim de `scripts/remote/arquivos/keyd.conf` (conferido com `keyd check` 2.6.0 e, na VM, com
`keyd monitor`: ⌃⌥← sai como leftcontrol+leftalt+leftmeta+left):

```
# Control+Option: janelas lado a lado (no Mac: 🌐+Control). Saem com Meta (tecla que o MacBook não tem),
# para não colidir com Cmd+Option, que chega como Ctrl+Alt
[control+alt]
f = M-C-A-f
c = M-C-A-c
r = M-C-A-r
left = M-C-A-left
right = M-C-A-right
up = M-C-A-up
down = M-C-A-down

# Control+Option+Shift+setas: Organizar
[control+alt+shift]
left = M-C-A-S-left
right = M-C-A-S-right
up = M-C-A-S-up
down = M-C-A-S-down
```

Sem isto, ⌃⌥←/→ cairiam nas camadas `[control]` (mesas) e `[alt]` (palavra a palavra).

## 2. Etapa de instalação (75-macos.sh)

Depois de instalar os apps do macOS (antes do bloco "7) Aplica agora na sessão aberta"):

```bash
# Janelas lado a lado (arrastar até a borda, menu do botão verde, atalhos ⌃⌥, margens)
bash "$ARQ/janelas/instalar.sh" || aviso "janelas lado a lado não instaladas"
```

No bloco `--remover`:

```bash
  bash "$ARQ/janelas/instalar.sh" --remover || true
```

Não há pacote novo: usa `kpackagetool5`, `python3-pyqt5` (QtDBus), `x11-utils` (xprop) e `qdbus`, que já estão.

## 3. Mesa e Dock ▸ Janelas (módulo das Configurações, pasta `macos/`)

### 3a. `scripts/remote/arquivos/macos/macbook-dock`

No `estado)`, depois do `echo "efeito=$e";;` trocar por:

```bash
    echo "efeito=$e"
    [ -x /usr/local/bin/macbook-janelas ] && /usr/local/bin/macbook-janelas estado | sed 's/^/janelas-/';;
```

E um caso novo antes do `padrao)`:

```bash
  janelas-*) [ -x /usr/local/bin/macbook-janelas ] || exit 2
    exec /usr/local/bin/macbook-janelas "${1#janelas-}" "${2:-}";;
```

(Atualizar a linha `Uso:` do cabeçalho: `| janelas-arrastar|janelas-barra|janelas-margens|janelas-menu-verde sim|nao
| janelas-duplo-clique preencher|minimizar|nada`.)

### 3b. `scripts/remote/arquivos/macos/kcm-aparencia/package-dock/contents/ui/main.qml`

Inserir antes da linha `        Item { Kirigami.FormData.isSection: true }` (a que precede "Apps na Dock:").
Conferido com `qmllint` e aberto no `kcmshell5 kcm_macbook_dock` da VM (cópia temporária, já removida):

```qml
        // Janelas (pacote arquivos/janelas: macbook-janelas)
        Item {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Janelas"
        }

        QQC2.ComboBox {
            Kirigami.FormData.label: "Clicar duas vezes na barra de título para:"
            textRole: "t"
            model: [{ v: "preencher", t: "Preencher" }, { v: "minimizar", t: "Minimizar" }, { v: "nada", t: "Não Fazer Nada" }]
            currentIndex: Math.max(0, ["preencher", "minimizar", "nada"].indexOf(raiz.e["janelas-duplo-clique"] || "preencher"))
            onActivated: kcm.definir("janelas-duplo-clique", model[index].v)
        }

        QQC2.Switch {
            Kirigami.FormData.label: "Encaixar janelas:"
            text: "Arrastar janelas até a borda da tela para encaixar"
            checked: raiz.e["janelas-arrastar"] !== "false"
            onToggled: kcm.definir("janelas-arrastar", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            text: "Arrastar janelas até a barra de menus para preencher a tela"
            checked: raiz.e["janelas-barra"] !== "false"
            onToggled: kcm.definir("janelas-barra", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            text: "Janelas encaixadas têm margens"
            checked: raiz.e["janelas-margens"] !== "false"
            onToggled: kcm.definir("janelas-margens", checked ? "sim" : "nao")
        }

        QQC2.Switch {
            text: "Mostrar o menu ao parar o ponteiro sobre o botão verde"
            checked: raiz.e["janelas-menu-verde"] !== "false"
            onToggled: kcm.definir("janelas-menu-verde", checked ? "sim" : "nao")
        }

        QQC2.Label {
            Kirigami.FormData.label: " "
            Layout.maximumWidth: Kirigami.Units.gridUnit * 24
            wrapMode: Text.WordWrap
            opacity: 0.7
            text: "Mantenha ⇧ pressionada ao arrastar uma janela para ver as áreas de encaixe.\n⌃⌥← → ↑ ↓ metades · ⌃⌥F preencher · ⌃⌥C centralizar · ⌃⌥R retornar · ⌃⌥⇧ + setas organizar"
        }

```

No `kcm_macbook_dock.json`, acrescentar às `X-KDE-Keywords`: `,janelas,encaixar,lado a lado,margens,barra de título`.
O `dock.cpp` não muda (o `definir(chave, valor)` já repassa ao `macbook-dock`).

## 4. Testes (85-testes.sh)

Junto dos outros `teste_app`:

```bash
teste_app "Janelas lado a lado"   janelas/teste_janelas.py /usr/local/bin/macbook-janelas
chk "Janelas: script do KWin carregado" "sess qdbus org.kde.KWin /Scripting org.kde.kwin.Scripting.isScriptLoaded pomar-janelas | grep -qx true"
chk "Janelas: atalhos ⌃⌥ registrados"   "sess qdbus org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component.shortcutNames | grep -qx 'Pomar Preencher'"
chk "Janelas: prévia arredondada"       "[ -f /usr/local/share/kwin/outline/plasma/outline.qml ]"
chk "Janelas: menu do botão verde (D-Bus)" "sess qdbus br.pomar.Janelas /Janelas br.pomar.Janelas.Ping | grep -qx ok"
```

E, de ponta a ponta pelo teclado virtual, em `scripts/remote/arquivos/testes/teste_atalhos.py` (seção "janelas e apps"):

```python
def geo(w):
    d = dict(l.split('=', 1) for l in u('xdotool', 'getwindowgeometry', '--shell', w).splitlines() if '=' in l)
    return int(d['X']), int(d['Y']), int(d['WIDTH']), int(d['HEIGHT'])


@caso('Janelas', 'Ctrl+Option+←/→ metades, Ctrl+Option+F preencher e Ctrl+Option+R retornar')
def _():
    w = kate()
    largura = int(u('xdotool', 'getdisplaygeometry').split()[0])
    antes = geo(w)
    tecla('ctrl+opt+esq')
    assert esperar(lambda: geo(w)[0] < 20 and geo(w)[2] < largura * 0.55, 4), geo(w)
    tecla('ctrl+opt+dir')
    assert esperar(lambda: geo(w)[0] > largura * 0.45, 4), geo(w)
    tecla('ctrl+opt+f')
    assert esperar(lambda: geo(w)[2] > largura * 0.95, 4), geo(w)
    tecla('ctrl+opt+r')
    assert esperar(lambda: geo(w) == antes, 4), (geo(w), antes)
```

## 5. docs/DECISOES.md

```
| 2026-12-24 | Janelas lado a lado sobre o encaixe rápido do KWin 5.27, com script próprio (`pomar-janelas`) | Arrastar até a borda, a prévia e "soltar devolve o tamanho" já existem no KWin; o script só acrescenta o que falta do macOS Sequoia (menu do botão verde, Preencher/Centralizar/Retornar, Organizar, margens). Nada roda à parte além do menu |
| 2026-12-24 | Menu do botão verde ao parar o ponteiro 0,4 s, lido a cada 200 ms pelo script do KWin | O Plasma 5.27 não dá aos scripts o hover do botão da decoração nem avisa os movimentos do ponteiro no X11; a leitura é uma consulta barata ao X. O menu é nosso (PyQt5, ativado pelo D-Bus) e a escolha volta na resposta da chamada, aplicada à janela do botão |
| 2026-12-24 | Atalhos de janela em ⌃⌥ (macOS: 🌐⌃), enviados pelo keyd como Meta+Ctrl+Alt | O MacBook não tem 🌐 (o Fn é do hardware). Cmd+Option já chega como Ctrl+Alt e pertence aos apps; Meta não existe no teclado do MacBook, então não colide |
| 2026-12-24 | Ações de janela esperam o foco confirmado (fila, 600 ms) | No X11 a troca de janela ativa é assíncrona e os encaixes do KWin agem na ativa: sem a espera, o encaixe caía em outra janela |
| 2026-12-24 | Margens de 6 px como `padding` dos encaixes rápidos | Dá margens iguais nas bordas e entre as janelas, inclusive no encaixe por arrasto; o editor de encaixes (Meta+T) mantém o dele |
| 2026-12-24 | Prévia do encaixe em `/usr/local/share/kwin/outline/plasma/outline.qml` | O KWin procura o contorno nas pastas de dados e /usr/local/share vem antes de /usr/share: troca o visual sem mexer no pacote do sistema |
| 2026-12-24 | ⇧ (não ⌥) para ver as áreas ao arrastar | Tecla fixa no KWin 5.27; ⌥+arrastar já move a janela por qualquer ponto |
```

## 6. scripts/publicar/apps.py

É um recurso do sistema, sem app próprio na Dock. Se entrar na lista, a proposta de nome público é
**Canteiros** (en **Beds**): no pomar, os canteiros dividem o terreno em partes lado a lado, como as janelas
encaixadas dividem a tela.

```python
    dict(repo='pomar-beds', nome='Canteiros', en='Beds', pagina='canteiros',
         papel='Janelas lado a lado do macOS', papel_en='macOS-style window tiling',
         fontes=['janelas'], bin='macbook-janelas', imagens=['canteiros-menu', 'canteiros-previa'],
         resumo='Janelas lado a lado como no macOS Sequoia: arrastar até a borda, o menu do botão verde, atalhos e margens.',
         resumo_en='Window tiling like macOS Sequoia: drag to the screen edge, the green button menu, shortcuts and margins.',
         itens=['Arrastar a janela até a borda encaixa em metade; até um canto, em quarto; até a barra de menus, preenche',
                'Prévia translúcida e arredondada enquanto arrasta, que cresce a partir da janela',
                'Parar o ponteiro sobre o botão verde abre o menu: metades, quartos, Preencher, Organizar, Tela Cheia, Centralizar, Retornar ao Tamanho Anterior e Mover para outra tela',
                'Organizar põe a janela e as mais recentes lado a lado (esquerda e direita, superior e inferior, quartos)',
                'Margens entre as janelas encaixadas, como no Mac (podem ser desligadas)',
                'Duplo clique na barra de título: Preencher, Minimizar ou Não Fazer Nada',
                'Opções em Configurações ▸ Mesa e Dock ▸ Janelas'],
         itens_en=['Drag a window to the edge to tile it to a half; to a corner for a quarter; to the menu bar to fill the screen',
                   'Translucent rounded preview while dragging, growing from the window',
                   'Rest the pointer on the green button for the menu: halves, quarters, Fill, Arrange, Full Screen, Center, Return to Previous Size and Move to another display',
                   'Arrange puts the window and the most recent ones side by side (left and right, top and bottom, quarters)',
                   'Margins between tiled windows, like on the Mac (can be turned off)',
                   'Double-click the title bar: Fill, Minimize or Do Nothing',
                   'Options in Settings ▸ Desktop & Dock ▸ Windows'],
         atalhos=[('⌃⌥← / ⌃⌥→', 'metade esquerda / direita', 'left / right half'),
                  ('⌃⌥↑ / ⌃⌥↓', 'metade superior / inferior', 'top / bottom half'),
                  ('⌃⌥F', 'preencher', 'fill'), ('⌃⌥C', 'centralizar', 'center'),
                  ('⌃⌥R', 'retornar ao tamanho anterior', 'return to previous size'),
                  ('⌃⌥⇧← / ⌃⌥⇧→', 'organizar: esquerda e direita / direita e esquerda', 'arrange: left & right / right & left'),
                  ('⌃⌥⇧↑ / ⌃⌥⇧↓', 'organizar: superior e inferior / inferior e superior', 'arrange: top & bottom / bottom & top')]),
```

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Janelas lado a lado (Mover e Redimensionar, Preencher e Organizar) → Canteiros | Window tiling (Move & Resize, Fill & Arrange) → Beds |
| 🌐⌃ + setas / F / C / R → ⌃⌥ + setas / F / C / R | 🌐⌃ + arrows / F / C / R → ⌃⌥ + arrows / F / C / R |
| Segurar ⌥ ao arrastar → segurar ⇧ ao arrastar | Hold ⌥ while dragging → hold ⇧ while dragging |
