# Janelas lado a lado (macOS Sequoia/Tahoe)

Encaixe de janelas como no macOS 15/26, leve e feito sobre o próprio KWin 5.27 (X11).

## O que faz

| No Mac | Aqui |
|---|---|
| Arrastar a janela até a borda esquerda/direita: metade; até um canto: quarto | Encaixe rápido do KWin (`ElectricBorderTiling`), com a prévia redesenhada |
| Arrastar até a barra de menus: preencher | `ElectricBorderMaximize` |
| Prévia translúcida e arredondada que cresce a partir da janela | `contorno/outline.qml` (substitui o contorno quadrado do Plasma) |
| Parar o ponteiro sobre o botão verde: menu "Mover e Redimensionar", "Preencher e Organizar", Tela Cheia, Centralizar, Retornar ao Tamanho Anterior, Mover para <tela> | `janelas.py` (menu) + script do KWin (percebe o ponteiro e aplica a escolha) |
| Atalhos 🌐⌃ + F, C, R, setas; 🌐⌃⇧ + setas (Organizar) | ⌃⌥ + as mesmas teclas (o MacBook não tem 🌐; o Fn é do hardware) |
| "Janelas encaixadas têm margens" | margem de 6 px nas bordas e entre as janelas (o `padding` dos encaixes rápidos) |
| "Clicar duas vezes na barra de título para: Preencher / Minimizar / Não fazer nada" | `TitlebarDoubleClickCommand` do KWin |
| Segurar ⌥ ao arrastar mostra as áreas | No KWin 5.27 a tecla é ⇧ (fixa no KWin): mostra as áreas do editor de encaixes |

Repetir o mesmo atalho não faz nada (como no Mac); trocar de metade vai direto, sem virar quarto.
Soltar a janela fora do encaixe, arrastando, devolve o tamanho de antes.

## Atalhos

| Teclas no MacBook | Chegam ao KWin como | Ação |
|---|---|---|
| ⌃⌥← / ⌃⌥→ / ⌃⌥↑ / ⌃⌥↓ | Meta+Ctrl+Alt+setas | Metade esquerda / direita / superior / inferior |
| ⌃⌥F | Meta+Ctrl+Alt+F | Preencher |
| ⌃⌥C | Meta+Ctrl+Alt+C | Centralizar |
| ⌃⌥R | Meta+Ctrl+Alt+R | Retornar ao Tamanho Anterior |
| ⌃⌥⇧← / → / ↑ / ↓ | Meta+Ctrl+Alt+Shift+setas | Organizar: esquerda e direita / direita e esquerda / superior e inferior / inferior e superior |

O keyd traduz Control+Option para Meta+Ctrl+Alt (seções `[control+alt]` e `[control+alt+shift]` do
`keyd.conf`): Cmd+Option já chega como Ctrl+Alt (Cmd vira Ctrl) e é dos apps (⌘⌥V move arquivos no gerenciador de arquivos); com Meta, que o MacBook não tem, não há colisão.

## Como funciona

- `kwin/pomar-janelas/`: script do KWin. Registra os atalhos, aplica as ações (metades e quartos pelo encaixe
  rápido do KWin; Preencher, Centralizar e Retornar pela geometria), põe a margem nos encaixes e lê a posição do
  ponteiro a cada 200 ms (o KWin 5.27 no X11 não avisa os movimentos aos scripts). Parado 0,4 s sobre o botão verde,
  chama `br.pomar.Janelas.Mostrar` por D-Bus; a resposta é a ação, aplicada à janela daquele botão.
  No X11 a janela só fica ativa quando o X confirma o foco: cada ação espera a janela dela ficar ativa (fila com
  limite de 600 ms) e nunca age em outra.
- `janelas.py` (`/usr/local/bin/macbook-janelas`): o menu (PyQt5, desenhado aqui, claro/escuro conforme
  `macbook-aparencia`) e os ajustes. O serviço sobe sozinho pela ativação do D-Bus
  (`br.pomar.Janelas.service`) e o script o acorda 20 s depois de carregar.
- Posição do botão verde: calculada pelo `instalar.sh` a partir do tema Aurorae ativo (`TitleEdgeLeft`,
  `ButtonWidth`, `ButtonSpacing`, `TitleEdgeTop`, `ButtonMarginTop`) e gravada em `kwinrc [Script-pomar-janelas]`.

## Ajustes

`macbook-janelas estado | arrastar sim|nao | barra sim|nao | margens sim|nao | menu-verde sim|nao |
duplo-clique preencher|minimizar|nada | padrao`. Aplicam na hora (o KWin relê as opções; o script é recarregado).
Na interface: Configurações ▸ Mesa e Dock ▸ Janelas (ver `INTEGRAR.md`).

## Instalar e testar

    sudo bash instalar.sh [usuário]        # idempotente; --remover desfaz
    python3 teste_janelas.py               # sem tela: JS no QJSEngine (ou node) com um KWin falso, menu e ajustes

A prévia arredondada vale a partir do próximo início do KWin (ele carrega o contorno uma vez).

## Limites

- Menu por "parar o ponteiro" (não há evento de hover do botão da decoração para scripts no Plasma 5.27).
- Metade superior/inferior: o KWin divide a tela física ao meio, não a área útil; com a Dock embaixo a metade
  inferior fica um pouco menor.
- Arrastar até a barra de menus maximiza (sem margens), como o duplo clique.
- ⇧ em vez de ⌥ para ver as áreas ao arrastar (fixo no KWin 5.27).
