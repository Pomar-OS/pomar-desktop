# Ajustes como no macOS: Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário

Quatro módulos dos Ajustes do Sistema, no mesmo estilo de "Aparência", "Mesa e Dock" e "Plano de Fundo"
(`macos/kcm-aparencia/`): uma casca em C++ (`kcm/modulo.h`) com a tela em QML, e toda a lógica num programa de
linha de comando, que também serve para scripts e testes.

| Módulo (Ajustes) | Programa | Motor por baixo |
|---|---|---|
| Cantos Ativos (`kcm_macbook_cantos`) | `macbook-cantos` | KWin: `[ElectricBorders]`, `BorderActivate` dos efeitos e o script `pomar-cantos` |
| Night Shift (`kcm_macbook_nightshift`, em Telas) | `macbook-night-shift` | Night Color do KWin (`[NightColor]` do kwinrc, D-Bus `/ColorCorrect`) |
| Barra de Menus (`kcm_macbook_barra`) | `macbook-barra` | script do Plasma (`evaluateScript`) na barra superior |
| Foto do Usuário (`kcm_macbook_usuario`) | `macbook-usuario` | `~/.face`, `~/.face.icon` e AccountsService (tela de login) |

Instalação: `instalar.sh [usuário]` (root, idempotente); `instalar.sh --remover`. Testes: `python3 teste_ajustes.py`.

## Cantos Ativos
A tela em miniatura (com o fundo de verdade) e um menu em cada canto, como em Mesa e Dock ▸ Cantos Ativos….
Ações: Mission Control (nome da marca: Panorama), Janelas do Aplicativo, Mesa, Central de Notificações,
Launchpad (Colheita), Iniciar Protetor de Tela (só se `macbook-protetor` existir), Desligar Tela, Bloquear Tela e "–".
Segurar ⌘, ⌥, ⌃ ou ⇧ ao escolher a ação faz o canto exigir a tecla (o símbolo aparece antes do nome).

- Sem tecla, Mesa e Bloquear Tela vão para o `[ElectricBorders]` e Mission Control/Janelas do Aplicativo para o
  `BorderActivate`/`BorderActivateClass` dos efeitos `overview`/`windowview`: o próprio KWin faz, sem processo nosso.
- Os outros (apps do projeto, ou com tecla) são registrados pelo script do KWin `pomar-cantos` (`registerScreenEdge`),
  que chama o serviço D-Bus `br.pomar.Cantos` (`macbook-cantos --servico`, python3-dbus, aberto pelo D-Bus na
  primeira vez). Ele confere a tecla segurada (XQueryPointer) e roda a ação.
- Ações novas: um JSON em `/usr/local/share/pomar/cantos/acoes.d/` com `{"acoes": [{"id", "nome", "comando",
  "requer", "depois"}]}`. Exemplo para uma futura Nota Rápida:
  `{"acoes": [{"id": "nota", "nome": "Nota Rápida", "comando": ["macbook-notas", "--rapida"], "requer": "macbook-notas", "depois": "launchpad"}]}`
- Padrão do projeto (igual ao `70-usuario.sh`): canto inferior direito = Mesa.
- Com o keyd, ⌘ chega ao X11 como Control; por isso ⌃ é lido pela tecla Super (Meta), que o teclado do Mac não tem.
  Na prática: ⌘, ⌥ e ⇧ funcionam; ⌃ só num teclado com a tecla Super.

## Night Shift
Programar (Desligado / Personalizado de HH:MM a HH:MM / Do Pôr do Sol ao Nascer do Sol), "Ativar Até Amanhã"
(o rótulo muda como no Mac: "Ativar Até as 07:00", "Ativar Até o Nascer do Sol") e a Temperatura (Menos Quente ↔
Mais Quente, 5800 K a 2600 K, com prévia na tela enquanto arrasta).

- Personalizado → `Mode=Times`; pôr do sol → `Mode=Location` com o lugar do Plano de Fundo (o escolhido, a cidade do
  Clima ou a do fuso horário; sem rede), ou `Automatic` sem lugar. Gravado com `kwriteconfig5` e o sinal `org.kde.kconfig.notify` (via `gdbus emit`; o kwriteconfig5 do 24.04 não tem `--notify`): o KWin relê na hora.
- "Ativar Até Amanhã" força o estado (`Mode=Constant`) até o fim da noite programada (ou 7:00 sem programação) e
  agenda a volta num temporizador do systemd do usuário (`macbook-night-shift-fim.timer`); no login,
  `macbook-night-shift aplicar` confere se já passou.
- Central de Controle: botão redondo do Night Shift à direita do título "Tela" (`central/central.py`).

## Barra de Menus
Itens (Wi-Fi, Bluetooth, Som, Bateria com "Mostrar Porcentagem", Menu de Entrada, Farol, Central de Controle,
Relógio), "Ocultar e mostrar a barra de menus automaticamente" (Sempre / Em Tela Cheia / Nunca) e as opções do
relógio (Digital/Analógico, Mostrar a data Quando Couber/Sempre/Nunca, dia da semana, 24 horas, AM/PM, segundos,
piscar os separadores), com a barra em miniatura no alto.

- Itens da bandeja: `shownItems`/`hiddenItems` (escondido continua carregado: teclas de volume e avisos funcionam).
- Farol, Central e relógio: quando muda o conjunto, os três saem e voltam na ordem do Mac.
- Relógio: opções novas no `config/main.xml` do plasmoide `br.projeto.notificacoes`.
- A escolha fica em `~/.config/macbook-barra.json`; `macbook-barra aplicar` refaz depois de `macbook-layout`.
- "Nunca" e "Em Tela Cheia" dão o mesmo resultado no KWin: a barra fica visível e as janelas em tela cheia a cobrem.

## Foto do Usuário
A foto e o nome no alto; abaixo, 16 imagens prontas (frutas do pomar, flores, bichos e abstratas, desenhadas por
`usuario/gerar-avatares.py`, CC0), Câmera (QtMultimedia, contagem 3-2-1) e Escolher Arquivo…, com o recorte em
círculo (arrastar e zoom). Grava `~/.face` (512×512), `~/.face.icon` (link) e chama
`org.freedesktop.Accounts.User.SetIconFile`: o próprio AccountsService copia para
`/var/lib/AccountsService/icons/<usuário>` e a tela de login mostra. Mudar a própria foto na sessão local não pede
senha (polkit `change-own-user-data`), então não há ajudante root.
