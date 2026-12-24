# Palco (Stage Manager do macOS)

Nome visível pela marca: chave `stagemanager` (Pomar: **Palco**; marca apple: **Stage Manager**).

| No Mac | Aqui |
|---|---|
| Central de Controle ▸ Stage Manager | Módulo "Palco" na Central de Controle (`central/central.py`, ver `INTEGRAR.md`) ou `macbook-palco ligar\|desligar\|alternar` |
| As janelas do app ativo no centro; os outros apps em miniaturas à esquerda (até 6, recentes primeiro) | Script do KWin `pomar-palco`: o grupo ativo fica no palco (fora da faixa; janela que invade a faixa vai para o centro, maior que o palco encolhe), os outros são minimizados e aparecem na faixa |
| Miniaturas vivas, inclinadas, com o ícone do app | `WindowThumbnailItem` do próprio KWin (a textura que o compositor já tem), pilha de até 3 janelas inclinada 22°, ícone embaixo |
| Clicar numa miniatura troca o app | O grupo clicado vem para o palco; o que estava vai para o topo da faixa |
| Arrastar uma miniatura para o palco junta os apps | Arrastar além da faixa e soltar: os grupos se juntam |
| Arrastar uma janela do palco para a faixa a separa | Soltar a janela com o centro sobre a faixa: ela vira um grupo na faixa |
| Mostrar janelas de um app: Todas de Uma Vez / Uma de Cada Vez | `macbook-palco definir janelas todas\|uma` |
| Mostrar apps recentes (desligado: a faixa aparece ao levar o ponteiro à borda esquerda) | `macbook-palco definir apps-recentes sim\|nao`; a faixa também se esconde quando a janela ativa a cobre (maximizada) |
| Mostrar itens da mesa (no Stage Manager) | `macbook-palco definir itens-mesa sim\|nao` (padrão: não, como no Mac) |
| Clicar no papel de parede para mostrar a mesa: Sempre / Somente no Stage Manager | `macbook-palco definir clique-mesa sempre\|palco` (padrão: Somente no Stage Manager, como no Sequoia). No Palco, tudo vai para a faixa; fora dele ("Sempre"), Mostrar Mesa do KWin |

`macbook-palco definir ligado sim|nao` liga e desliga (o interruptor de Ajustes ▸ Mesa e Dock ▸ Palco). `macbook-palco estado [--json]` mostra o estado e as opções, uma linha por opção com a mesma chave e os mesmos valores do `definir` (`ligado=sim`, `apps-recentes=nao`, `janelas=uma`...; é o que Mesa e Dock lê como `palco-<chave>`) (outros módulos, como os widgets da mesa, podem ler
`ligado=sim`). Minimizar uma janela (botão amarelo) a manda para a Dock, como no Mac, e não para a faixa.

## Como funciona

- `kwin/pomar-palco/`: script **declarativo** do KWin 5.27 (QML), sempre carregado; desligado, não mexe em nada.
  - `contents/code/palco.js`: a lógica pura (grupos, ordem dos recentes, agrupar, separar, mesa, geometria do palco
    e da faixa), sem KWin, testada no QJSEngine.
  - `contents/ui/main.qml`: liga os eventos do KWin (`clientAdded`, `clientRemoved`, `clientActivated`,
    `minimizedChanged`, `clientFinishUserMovedResized`, troca de mesa virtual) à lógica e aplica o plano: primeiro
    mostra e ativa o palco, depois minimiza o resto (assim o foco não cai numa janela qualquer). Guarda a geometria
    de antes de cada janela mexida e devolve tudo ao desligar (desminimiza só o que o Palco minimizou).
  - A faixa é um `PlasmaCore.Dialog` (no X11 é o tipo de janela que o KWin compõe no próprio processo; um `Window`
    do QtQuick não aparece). Ela é criada uma vez e nunca escondida: no KWin 5.27/X11 um Dialog escondido e mostrado
    de novo, ou criado depois do início, fica preto/invisível. Fechada, encolhe para 1 px na borda esquerda, que
    serve de gatilho para "Mostrar apps recentes" desligado (sem consulta periódica ao cursor); com o Palco
    desligado, sai da tela.
- `palco.py` → `/usr/local/bin/macbook-palco`: grava as opções em `kwinrc [Script-pomar-palco]` e chama o
  `reconfigure` do KWin (o script relê por `options.configChanged`). Ao ligar:
  - `[Compositing] HiddenPreviews=6` (Sempre): o KWin mantém o conteúdo das janelas minimizadas, e as miniaturas
    continuam vivas. Mudar isso reinicia o compositor, então é feito antes e o Palco liga depois. O valor anterior
    volta ao desligar (só enquanto o Palco está ligado: com ele, apps minimizados continuam desenhando, o que
    custaria CPU com um vídeo minimizado no Chrome).
  - "Mostrar itens da mesa" desligado: o Folder View da mesa ganha um filtro que não casa com nada
    (`filterMode=1`, `filterPattern=pomar-palco-nenhum-item`, por `evaluateScript` do Plasma); o filtro de antes
    volta ao desligar.
  - `Escuro` e `ReduzirTransparencia` (do Estilo) vão para o script, para o desenho da miniatura arrastada.

## Leveza (medido na VM, 4 núcleos, llvmpipe)

| Situação | KWin |
|---|---|
| Palco ligado, 4 apps, parado | 8 tiques em 20 s (0,4% de um núcleo) |
| Uma troca a cada 2 s (10 trocas) | 38 tiques em 20 s (1,9%) |

Não há processo à parte nem captura de tela: as miniaturas são texturas que o compositor já tem. Na HD 3000 o
desenho fica na GPU (na VM era por software, então lá é o pior caso).

## Limites

- Uma mesa virtual por vez: trocar de mesa refaz os grupos com as janelas da mesa nova (os agrupamentos manuais
  daquela mesa se perdem). Várias telas: o palco e a faixa ficam na tela ativa.
- Agrupamentos manuais não sobrevivem a reiniciar o KWin (o macOS guarda).
- O QML fica no cache do KWin pelo caminho: uma versão nova do script vale a partir do próximo início do KWin.
- Depois de clicar no papel de parede, as janelas voltam ao clicar numa miniatura, num app da Dock ou no Alt+Tab;
  um segundo clique no papel de parede não as traz (o KWin não avisa um clique na mesa que já está ativa).
- As miniaturas não têm a perspectiva 3D nem a sombra suave do Mac (inclinação e contorno simples, para não pesar).

## Instalar e testar

    sudo bash instalar.sh [usuário]        # idempotente; instala desligado; --remover desliga e tira tudo
    python3 teste_palco.py                 # sem tela: lógica no QJSEngine (ou node) e macbook-palco com KDE falso
