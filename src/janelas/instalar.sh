#!/usr/bin/env bash
# Janelas lado a lado como no macOS Sequoia/Tahoe: arrastar até a borda (com a prévia arredondada), menu do
# botão verde, atalhos Control+Option, margens e o duplo clique na barra de título. Idempotente.
# Uso (root): instalar.sh [usuário] | instalar.sh --remover [usuário]
. "$(cd "$(dirname "$0")/../.." && pwd)/lib.sh"
J=$ARQ/janelas
REMOVER=0
[ "${1:-}" = --remover ] && { REMOVER=1; shift; }
if [ -n "${1:-}" ]; then
  DESKTOP_USER=$1; UHOME=$(getent passwd "$DESKTOP_USER" | cut -d: -f6 || true)
  [ -n "$UHOME" ] || erro "usuário '$DESKTOP_USER' não existe"
fi

# Sessão aberta (para aplicar na hora)
P=$(pgrep -u "$DESKTOP_USER" -x plasmashell | head -1 || true)
S=()
if [ -n "$P" ]; then
  amb(){ tr '\0' '\n' < "/proc/$P/environ" | grep -m1 "^$1=" | cut -d= -f2-; }
  S=(env DISPLAY="$(amb DISPLAY)" XAUTHORITY="$(amb XAUTHORITY)" DBUS_SESSION_BUS_ADDRESS="$(amb DBUS_SESSION_BUS_ADDRESS)"
     XDG_RUNTIME_DIR="$(amb XDG_RUNTIME_DIR)")
fi
sess(){ [ -n "$P" ] && como_user "${S[@]}" "$@"; }
kwin_script(){ sess qdbus org.kde.KWin /Scripting org.kde.kwin.Scripting."$@" >/dev/null 2>&1 || true; }

if [ $REMOVER = 1 ]; then
  kwin_script unloadScript pomar-janelas
  kpackagetool5 -t KWin/Script -g -r pomar-janelas >/dev/null 2>&1 || true
  rm -f /usr/local/bin/macbook-janelas /usr/local/share/dbus-1/services/br.pomar.Janelas.service \
        /usr/local/share/kwin/outline/plasma/outline.qml
  rmdir -p /usr/local/share/kwin/outline/plasma 2>/dev/null || true
  kw kwinrc pomar-janelasEnabled false Plugins
  sess qdbus org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
  pkill -u "$DESKTOP_USER" -f '/usr/local/bin/macbook-janelas --servico' || true
  echo "Janelas lado a lado removidas."; exit 0
fi

# 1) Programas: menu do botão verde (serviço D-Bus, sobe na primeira chamada) e a prévia do encaixe
install -Dm755 "$J/janelas.py" /usr/local/bin/macbook-janelas
install -Dm644 "$J/br.pomar.Janelas.service" /usr/local/share/dbus-1/services/br.pomar.Janelas.service
install -Dm644 "$J/contorno/outline.qml" /usr/local/share/kwin/outline/plasma/outline.qml
# 2) Script do KWin (atalhos, menu, margens)
kpackagetool5 -t KWin/Script -g -u "$J/kwin/pomar-janelas" >/dev/null 2>&1 \
  || kpackagetool5 -t KWin/Script -g -i "$J/kwin/pomar-janelas" >/dev/null
test -f /usr/share/kwin/scripts/pomar-janelas/contents/code/main.js

# 3) Opções. As escolhas do usuário (Mesa e Dock ▸ Janelas) são respeitadas: só grava o que falta.
ler(){ como_user kreadconfig5 --file kwinrc --group "$1" --key "$2"; }
padrao(){ [ -n "$(ler "$1" "$2")" ] || kw kwinrc "$2" "$3" "$1"; }
kw kwinrc pomar-janelasEnabled true Plugins
padrao Windows ElectricBorderTiling true          # arrastar até a borda: metades e quartos
padrao Windows ElectricBorderMaximize true        # arrastar até a barra de menus: preencher
padrao Windows ElectricBorderCornerRatio 0.12     # cantos (quartos) do tamanho dos do Mac
padrao Windows TitlebarDoubleClickCommand Maximize  # duplo clique na barra de título: preencher
padrao Script-pomar-janelas Margens true
padrao Script-pomar-janelas MenuVerde true
padrao Script-pomar-janelas Margem 6
# Posição do botão verde (o terceiro de "XIA") no tema Aurorae ativo
T=$(ler org.kde.kdecoration2 theme); T=${T#__aurorae__svg__}
RC=$(ls /usr/share/aurorae/themes/"$T"/*rc "$UHOME"/.local/share/aurorae/themes/"$T"/*rc 2>/dev/null | head -1 || true)
if [ -n "$RC" ]; then
  v(){ sed -n "s/^$1=//p" "$RC" | head -1; }
  BL=$(v ButtonWidth); BS=$(v ButtonSpacing); EL=$(v TitleEdgeLeft); ET=$(v TitleEdgeTop); BT=$(v ButtonMarginTop)
  kw kwinrc BotaoX $(( ${EL:-16} + 2 * (${BL:-16} + ${BS:-10}) )) Script-pomar-janelas
  kw kwinrc BotaoY $(( ${ET:-8} + ${BT:-2} )) Script-pomar-janelas
  kw kwinrc BotaoLado "${BL:-16}" Script-pomar-janelas
fi

# 4) Na sessão aberta: relê as opções e recarrega o script (sem reiniciar o KWin)
if [ -n "$P" ]; then
  kwin_script unloadScript pomar-janelas
  sess qdbus org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
  kwin_script start
  echo "Aplicado na sessão aberta (a prévia arredondada vale a partir do próximo início do KWin)."
fi
echo "Janelas lado a lado instaladas."
