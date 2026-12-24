#!/usr/bin/env bash
# Módulos dos Ajustes como no macOS: Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário.
# Programas de linha de comando (macbook-cantos, macbook-night-shift, macbook-barra, macbook-usuario), os quatro
# módulos compilados (kcm_macbook_*), o script do KWin dos cantos e o serviço D-Bus dele, as fotos prontas.
# Idempotente. Uso (root): instalar.sh [usuário] | instalar.sh --remover [usuário]
. "$(cd "$(dirname "$0")/../.." && pwd)/lib.sh"
A=$ARQ/ajustes
REMOVER=0
[ "${1:-}" = --remover ] && { REMOVER=1; shift; }
if [ -n "${1:-}" ]; then
  DESKTOP_USER=$1; UHOME=$(getent passwd "$DESKTOP_USER" | cut -d: -f6 || true)
  [ -n "$UHOME" ] || erro "usuário '$DESKTOP_USER' não existe"
fi
PY=$(python3 -c 'import sys; print(f"/usr/local/lib/python3.{sys.version_info.minor}/dist-packages")')
KCMS=/usr/lib/x86_64-linux-gnu/qt5/plugins/plasma/kcms/systemsettings
PROGS="macbook-cantos macbook-night-shift macbook-barra macbook-usuario"
MODS="cantos nightshift barra usuario"

# Sessão aberta (para aplicar na hora)
P=$(pgrep -u "$DESKTOP_USER" -x plasmashell | head -1 || true)
S=()
if [ -n "$P" ]; then
  amb(){ tr '\0' '\n' < "/proc/$P/environ" | grep -m1 "^$1=" | cut -d= -f2-; }
  S=(env DISPLAY="$(amb DISPLAY)" XAUTHORITY="$(amb XAUTHORITY)" DBUS_SESSION_BUS_ADDRESS="$(amb DBUS_SESSION_BUS_ADDRESS)"
     XDG_RUNTIME_DIR="$(amb XDG_RUNTIME_DIR)" PATH=/usr/local/bin:/usr/bin:/bin)
fi
sess(){ [ -n "$P" ] && como_user "${S[@]}" "$@"; }

if [ $REMOVER = 1 ]; then
  sess qdbus org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript pomar-cantos >/dev/null 2>&1 || true
  kpackagetool5 -t KWin/Script -g -r pomar-cantos >/dev/null 2>&1 || true
  kw kwinrc pomar-cantosEnabled false Plugins
  for p in $PROGS; do rm -f /usr/local/bin/$p; done
  for m in $MODS; do rm -f $KCMS/kcm_macbook_$m.so; rm -rf /usr/share/kpackage/kcms/kcm_macbook_$m; done
  rm -rf /usr/local/share/pomar/cantos /usr/local/share/pomar/avatares
  rm -f "$PY/pomar_ajustes.py" /usr/local/share/dbus-1/services/br.pomar.Cantos.service \
        "$UHOME/.config/autostart/macbook-night-shift.desktop"
  pkill -u "$DESKTOP_USER" -f '/usr/local/bin/macbook-cantos --servico' || true
  # As escolhas ficam no kwinrc e na barra (o KWin e o Plasma continuam fazendo o que já fazem)
  echo "Módulos Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário removidos."; exit 0
fi

apt_i python3-dbus libglib2.0-bin python3-gi python3-pyqt5 qml-module-qtmultimedia qml-module-qtgraphicaleffects \
  qml-module-qtquick-dialogs accountsservice x11-xserver-utils

# 1) Programas e a biblioteca comum deles
install -Dm644 "$A/pomar_ajustes.py" "$PY/pomar_ajustes.py"
install -Dm755 "$A/cantos/macbook-cantos"           /usr/local/bin/macbook-cantos
install -Dm755 "$A/nightshift/macbook-night-shift"  /usr/local/bin/macbook-night-shift
install -Dm755 "$A/barra/macbook-barra"             /usr/local/bin/macbook-barra
install -Dm755 "$A/usuario/macbook-usuario"         /usr/local/bin/macbook-usuario
for p in $PROGS; do python3 -m py_compile /usr/local/bin/$p; done
rm -rf /usr/local/bin/__pycache__

# 2) Dados: as ações dos cantos (outros pacotes põem as suas em acoes.d/) e as fotos prontas (CC0)
install -Dm644 "$A/cantos/acoes.json" /usr/local/share/pomar/cantos/acoes.json
install -d -m755 /usr/local/share/pomar/cantos/acoes.d
rm -rf /usr/local/share/pomar/avatares; install -d -m755 /usr/local/share/pomar/avatares
install -m644 "$A"/usuario/avatares/*.png "$A/usuario/avatares/indice.json" /usr/local/share/pomar/avatares/

# 3) Cantos Ativos: serviço D-Bus (aberto pelo D-Bus na primeira chamada) e script do KWin
install -Dm644 "$A/cantos/br.pomar.Cantos.service" /usr/local/share/dbus-1/services/br.pomar.Cantos.service
kpackagetool5 -t KWin/Script -g -u "$A/cantos/kwin/pomar-cantos" >/dev/null 2>&1 \
  || kpackagetool5 -t KWin/Script -g -i "$A/cantos/kwin/pomar-cantos" >/dev/null
test -f /usr/share/kwin/scripts/pomar-cantos/contents/code/main.js

# 4) Os quatro módulos dos Ajustes (compilados aqui; ~20 s)
B=$DADOS/build-kcm-ajustes
rm -rf "$B"; mkdir -p "$B"
cmake -S "$A/kcm" -B "$B" -DCMAKE_INSTALL_PREFIX=/usr -DKDE_INSTALL_USE_QT_SYS_PATHS=ON -DCMAKE_BUILD_TYPE=Release >/dev/null
make -C "$B" -j"$(nproc)" >/dev/null
make -C "$B" install >/dev/null
for m in $MODS; do
  test -f $KCMS/kcm_macbook_$m.so
  test -f /usr/share/kpackage/kcms/kcm_macbook_$m/contents/ui/main.qml
done

# 5) Usuário: o Night Shift confere no login se o "Ativar Até Amanhã" já acabou (o temporizador não sobrevive
#    a um desligamento)
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Night Shift' 'Exec=/usr/local/bin/macbook-night-shift aplicar' \
  'NoDisplay=true' 'X-KDE-autostart-phase=2' > /tmp/ns.desktop
uinst /tmp/ns.desktop "$UHOME/.config/autostart/macbook-night-shift.desktop"; rm -f /tmp/ns.desktop

# 6) Na sessão aberta: os cantos que já tinham sido escolhidos (o script lê a lista de novo)
if [ -n "$P" ] && [ -f "$UHOME/.config/macbook-cantos.json" ]; then
  sess /usr/local/bin/macbook-cantos aplicar >/dev/null 2>&1 || aviso "Cantos Ativos não reaplicados"
fi
echo "Módulos Cantos Ativos, Night Shift, Barra de Menus e Foto do Usuário instalados."
