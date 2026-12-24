# Integrar: Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário

Tudo o que é dos quatro módulos está em `scripts/remote/arquivos/ajustes/`. Fora dela foram alterados só dois
apps compartilhados, com mudanças pequenas (seção 2). As mudanças nos arquivos que não posso editar estão abaixo,
uma por vez.

## 1. Etapa de instalação (75-macos.sh)

Depois do bloco "4) Módulos Aparência, Mesa e Dock e Plano de Fundo" (o `make install` dos KCMs), e antes de
"5) Configurações enxutas":

```bash
# 4c) Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário (programas, módulos, script do KWin, fotos prontas)
bash "$ARQ/ajustes/instalar.sh" || aviso "módulos Cantos Ativos/Night Shift/Barra de Menus/Foto do Usuário não instalados"
```

No bloco `--remover`:

```bash
  bash "$ARQ/ajustes/instalar.sh" --remover || true
```

Em `OCULTAR` (Configurações enxutas), acrescentar o módulo do KDE que o Night Shift substitui:

```
 kcm_nightcolor
```

Pacotes: o `instalar.sh` pede `python3-dbus python3-gi python3-pyqt5 qml-module-qtmultimedia
qml-module-qtgraphicaleffects qml-module-qtquick-dialogs accountsservice x11-xserver-utils` (já estão na imagem
do Ubuntu com Plasma; o apt só confere). Compila em `$DADOS/build-kcm-ajustes` (~1 min no Mac de 2011).

A marca não precisa de nada: os nomes visíveis (Panorama/Mission Control, Colheita/Launchpad, Farol/Spotlight) vêm
de `comum/marca.py` na hora.

## 2. Mudanças em apps compartilhados (já feitas, testadas)

### 2a. `central/central.py` — botão do Night Shift na Central de Controle
- `Sistema.night_shift()` (None sem `macbook-night-shift`) e `Sistema.set_night_shift(v)` (`macbook-night-shift ativar sim|nao`).
- Símbolo novo `nightshift` em `simbolo()` (sol com a metade cheia).
- `_deslizante()` põe o título num `QHBoxLayout` guardado em `modulo.cabecalho`; o bloco "Tela" ganha, à direita do
  título, um `Interruptor('ns', '', 'nightshift', 22)` (azul quando ligado), como o Night Shift do bloco Tela do Mac.
- `ler_estado()`: o botão some sem Night Shift; sem brilho (computador de mesa, VM) o bloco Tela fica só com o botão;
  sem os dois, o bloco some como antes. O `Falso` dos testes antigos não tem `night_shift`: `getattr` com padrão.
- Testes: `python3 central/teste_central.py` → 14/14 OK (sem mudança no teste); o caso novo está em
  `ajustes/teste_ajustes.py` (`central_mostra_e_alterna_o_night_shift`).

### 2b. `notificacoes/plasmoide/` — opções do relógio da barra
- Novo `contents/config/main.xml` com `estilo` (digital|analogico), `mostrarData` (quando-couber|sempre|nunca),
  `mostrarDiaSemana`, `usar24h`, `mostrarAmPm`, `mostrarSegundos`, `piscar` (padrões = o formato de antes).
- `contents/ui/main.qml`: `atualizar()` monta o texto pelas opções (o ":" pisca ficando transparente, sem mudar a
  largura; `Text.StyledText`), mostrador analógico pequeno (dois ponteiros) quando "Analógico", largura pelo `Row`.
  Reage na hora a `Plasmoid.configuration`. Sem opções gravadas, o relógio fica igual ao de antes.
- Reinstalar o plasmoide (75-macos já faz: `kpackagetool5 -u "$ARQ/notificacoes/plasmoide"`). O Plasma carrega o
  QML novo no próximo início do plasmashell (ou no próximo login).
- `python3 notificacoes/teste_notificacoes.py` não toca no plasmoide; `ajustes/teste_ajustes.py`
  (`relogio_do_plasmoide_tem_as_opcoes`) confere as chaves.

## 3. `macos/macbook-layout` — reaplicar a Barra de Menus depois de remontar a barra

O `macbook-layout` apaga e recria a barra (primeiro login e "Restaurar"). Antes da última linha
(`case "$R" in *pronto*) ...`), acrescentar:

```bash
# Barra de Menus (ajustes/): os itens e o relógio escolhidos nos Ajustes voltam depois de remontar a barra
[ -x /usr/local/bin/macbook-barra ] && [ -f "$HOME/.config/macbook-barra.json" ] && macbook-barra aplicar >/dev/null 2>&1
```

## 4. Mesa e Dock ▸ "Cantos Ativos…" (macos/kcm-aparencia)

Como no macOS, o botão "Cantos Ativos…" no fim de Mesa e Dock abre o módulo.

`macos/kcm-aparencia/dock.cpp`, depois de `padrao()`:

```cpp
    // Mesa e Dock ▸ Cantos Ativos… (módulo kcm_macbook_cantos, pacote ajustes/)
    Q_INVOKABLE void abrirCantos()
    {
        QProcess::startDetached(QStringLiteral("systemsettings"), {QStringLiteral("kcm_macbook_cantos")});
    }
```

`macos/kcm-aparencia/package-dock/contents/ui/main.qml`, antes do botão "Restaurar a Dock padrão":

```qml
        QQC2.Button {
            Kirigami.FormData.label: " "
            text: "Cantos Ativos…"
            onClicked: kcm.abrirCantos()
        }
```

## 5. Testes (85-testes.sh)

Na seção 3 (sessão e componentes macOS), perto de "Ajustes: módulo Mesa e Dock":

```bash
chk "Ajustes: Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário" "for m in cantos nightshift barra usuario; do ls /usr/lib/x86_64-linux-gnu/qt5/plugins/plasma/kcms/systemsettings/kcm_macbook_\$m.so || exit 1; done"
chk "Cantos Ativos: canto inferior direito = Mesa (KWin)" "sess macbook-cantos estado | grep -qx BottomRight=mesa && [ \"\$(sess kreadconfig5 --file kwinrc --group ElectricBorders --key BottomRight)\" = ShowDesktop ]"
chk "Cantos Ativos: script e serviço"   "[ -f /usr/share/kwin/scripts/pomar-cantos/contents/code/main.js ] && [ -f /usr/local/share/dbus-1/services/br.pomar.Cantos.service ]"
chk "Night Shift: estado e Night Color" "sess macbook-night-shift estado | grep -q ^programar= && sess qdbus org.kde.KWin /ColorCorrect org.freedesktop.DBus.Properties.Get org.kde.kwin.ColorCorrect available | grep -q true"
chk "Barra de Menus: estado"            "sess macbook-barra estado | grep -q ^itens.wifi="
chk "Foto do Usuário: 16 fotos prontas" "[ \$(ls /usr/local/share/pomar/avatares/*.png | wc -l) -eq 16 ] && sess macbook-usuario estado | grep -q ^login="
```

E os testes de unidade, no mesmo estilo dos outros apps (sem tela; HOME falso):

```bash
reg "== Ajustes: Cantos Ativos, Night Shift, Barra de Menus, Foto do Usuário (unidade)"
while IFS= read -r l; do
  case "$l" in OK*) ok "${l#OK    }";; FALHA*) falha "${l#FALHA }";; esac
done < <(timeout 300 python3 "$ARQ/ajustes/teste_ajustes.py" 2>/dev/null)
```

(Ajustar `ok`/`falha` aos nomes das funções do 85-testes.sh, como nos blocos de `teste_central.py`.)

## 6. docs/DECISOES.md

| Data | Decisão | Motivo |
|---|---|---|
| 2026-12-24 | Cantos Ativos próprios (módulo `kcm_macbook_cantos` + `macbook-cantos`): sem tecla, Mesa/Bloquear vão para o `[ElectricBorders]` e Mission Control/Janelas do Aplicativo para o `BorderActivate` dos efeitos; o resto (apps do projeto, teclas ⌘⌥⌃⇧) pelo script do KWin `pomar-cantos` + serviço D-Bus `br.pomar.Cantos` (python3-dbus, XQueryPointer para a tecla) | O KWin não tem teclas modificadoras nos cantos nem abre programas; o que ele faz sozinho continua sem processo nosso. Ações extensíveis por `acoes.d/*.json` |
| 2026-12-24 | Com o keyd, ⌘ é lido como Control no X11; ⌃ dos cantos é a tecla Super | O keyd faz ⌘ virar Control; a tecla Control física também é Control: não dá para separar as duas |
| 2026-12-24 | Night Shift próprio (`kcm_macbook_nightshift` + `macbook-night-shift`) sobre o Night Color do KWin; "Ativar Até Amanhã" = `Mode=Constant` até o fim da noite (temporizador do systemd do usuário); pôr do sol = `Mode=Location` com o lugar do Plano de Fundo; `kcm_nightcolor` escondido | O Night Color é o motor leve que já existe; a tela e os rótulos ficam como no macOS. Sem rede para o lugar |
| 2026-12-24 | Barra de Menus própria (`kcm_macbook_barra` + `macbook-barra`) por script do Plasma; itens da bandeja por `shownItems`/`hiddenItems`; opções do relógio no plasmoide `br.projeto.notificacoes` | Nada à mão; o item escondido continua carregado (teclas de volume, avisos). "Nunca" e "Em Tela Cheia" são iguais no KWin (a janela em tela cheia cobre a barra) |
| 2026-12-24 | Foto do Usuário própria (`kcm_macbook_usuario` + `macbook-usuario`): 16 fotos prontas desenhadas pelo projeto (CC0), câmera por QtMultimedia, recorte em círculo; grava `~/.face`, `~/.face.icon` e AccountsService `SetIconFile` | O AccountsService já copia para `/var/lib/AccountsService/icons/` e o polkit deixa mudar a própria foto sem senha: não precisa de ajudante root. O SDDM e a tela de bloqueio mostram |

## 7. scripts/publicar/apps.py

São módulos dos Ajustes, sem app na Dock. Se entrarem na lista, como um pacote só:

```python
    dict(repo='pomar-settings-extras', nome='Ajustes do Pomar', en='Pomar Settings', pagina='ajustes-extras',
         papel='Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário do macOS',
         papel_en='macOS Hot Corners, Night Shift, Menu Bar and User Picture settings',
         fontes=['ajustes'], bin='macbook-cantos', imagens=['cantos-ativos', 'night-shift', 'barra-de-menus', 'foto-do-usuario'],
         resumo='Quatro painéis dos Ajustes como no macOS: Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário.',
         resumo_en='Four Settings panes like on macOS: Hot Corners, Night Shift, Menu Bar and User Picture.',
         itens=['Cantos Ativos: uma ação em cada canto da tela (Panorama, Janelas do Aplicativo, Mesa, Central de Notificações, Colheita, Protetor de Tela, Desligar Tela, Bloquear Tela)',
                'Segurar ⌘, ⌥, ⌃ ou ⇧ ao escolher a ação faz o canto exigir a tecla, como no Mac',
                'Night Shift: Desligado, Personalizado (de/a) ou do pôr ao nascer do sol, Ativar Até Amanhã e a temperatura com prévia',
                'Botão do Night Shift na Central de Controle',
                'Barra de Menus: Wi-Fi, Bluetooth, Som, Bateria (com porcentagem), Menu de Entrada, Farol, Central de Controle e Relógio',
                'Ocultar e mostrar a barra de menus automaticamente',
                'Relógio digital ou analógico, data, dia da semana, 24 horas, AM/PM, segundos e separadores piscando',
                'Foto do Usuário: 16 imagens prontas do pomar, câmera ou um arquivo, com recorte e zoom no círculo; vale também na tela de login'],
         itens_en=['Hot Corners: one action per screen corner (Mission Control, Application Windows, Desktop, Notification Centre, Launchpad, Screen Saver, Put Display to Sleep, Lock Screen)',
                   'Hold ⌘, ⌥, ⌃ or ⇧ while choosing to make the corner require that key, like on the Mac',
                   'Night Shift: Off, Custom (from/to) or Sunset to Sunrise, Turn On Until Tomorrow and the colour temperature with a live preview',
                   'Night Shift button in Control Centre',
                   'Menu Bar: Wi-Fi, Bluetooth, Sound, Battery (with percentage), Input menu, Spotlight, Control Centre and Clock',
                   'Automatically hide and show the menu bar',
                   'Digital or analogue clock, date, day of the week, 24-hour time, AM/PM, seconds and flashing separators',
                   'User Picture: 16 built-in orchard pictures, camera or a file, with crop and zoom in the circle; also used on the login screen'],
         atalhos=[]),
```

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Mesa e Dock ▸ Cantos Ativos… → Ajustes ▸ Cantos Ativos | Desktop & Dock ▸ Hot Corners… → Settings ▸ Hot Corners |
| Telas ▸ Night Shift… → Ajustes ▸ Telas ▸ Night Shift | Displays ▸ Night Shift… → Settings ▸ Display ▸ Night Shift |
| Central de Controle ▸ Tela ▸ Night Shift → Central de Controle ▸ Tela (botão do sol) | Control Centre ▸ Display ▸ Night Shift → Control Centre ▸ Display (sun button) |
| Ajustes ▸ Barra de Menus (Tahoe) / Central de Controle (Sequoia) → Ajustes ▸ Barra de Menus | Settings ▸ Menu Bar (Tahoe) / Control Centre (Sequoia) → Settings ▸ Menu Bar |
| Usuários e Grupos ▸ foto → Ajustes ▸ Foto do Usuário | Users & Groups ▸ picture → Settings ▸ User Picture |
