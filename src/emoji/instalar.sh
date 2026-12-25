#!/usr/bin/env bash
# Emoji e Símbolos (⌃⌘Espaço) e o Visualizador de Caracteres, como no macOS. Idempotente.
# Uso (root): instalar.sh [usuário] | instalar.sh --remover [usuário]
# O atalho: o keyd entrega ⌃⌘Espaço como Ctrl+Meta+Espaço (ver INTEGRAR.md) e o residente o atende.
. "$(cd "$(dirname "$0")/../.." && pwd)/lib.sh"
E=$ARQ/emoji
LIB=/usr/local/lib/pomar/emoji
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
     XDG_RUNTIME_DIR="$(amb XDG_RUNTIME_DIR)" KDE_FULL_SESSION=true KDE_SESSION_VERSION=5 XDG_CURRENT_DESKTOP=KDE)
fi
sess(){ [ -n "$P" ] && como_user "${S[@]}" "$@"; }
if [ $REMOVER = 1 ]; then
  sess systemctl --user stop macbook-emoji >/dev/null 2>&1 || true
  pkill -u "$DESKTOP_USER" -f "$LIB/emoji_app.py" || true
  rm -rf "$LIB"
  rm -f /usr/local/bin/macbook-emoji /usr/local/share/applications/macbook-emoji.desktop \
        "$UHOME/.config/autostart/macbook-emoji-residente.desktop"
  # o atalho é do residente (componente "macbook-emoji" do kglobalaccel): tira o registro
  sess qdbus org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel.unregister macbook-emoji abrir >/dev/null 2>&1 || true
  echo "Emoji e Símbolos removido."; exit 0
fi

# 1) Pacotes: a fonte dos emoji coloridos e as ferramentas do X11 (inserir, foco, vidro)
dpkg -s fonts-noto-color-emoji xdotool x11-utils wmctrl python3-pyqt5 >/dev/null 2>&1 \
  || apt_i fonts-noto-color-emoji xdotool x11-utils wmctrl python3-pyqt5

# 2) Programa: lançador leve (sem Qt) + app e dados do Unicode
install -Dm644 "$E/emoji_app.py" "$LIB/emoji_app.py"
install -Dm644 "$E/emoji.json" "$LIB/emoji.json"
install -Dm644 "$E/LICENSE-UNICODE.txt" "$LIB/LICENSE-UNICODE.txt"
install -Dm755 "$E/macbook-emoji" /usr/local/bin/macbook-emoji
python3 -m py_compile "$LIB/emoji_app.py" /usr/local/bin/macbook-emoji
rm -f /usr/local/bin/__pycache__/macbook-emoji*.pyc 2>/dev/null || true
install -Dm644 "$E/macbook-emoji.desktop" /usr/local/share/applications/macbook-emoji.desktop
update-desktop-database -q /usr/local/share/applications || true
# 3) Residente (abre na hora) a partir do próximo login
uinst "$E/macbook-emoji-residente.desktop" "$UHOME/.config/autostart/macbook-emoji-residente.desktop"

# 4) Atalho ⌃⌘Espaço: o residente o registra no kglobalaccel ao subir (Ctrl+Meta+Espaço depois do keyd) e o
#    recebe pelo D-Bus, sem abrir processo. Fica em Configurações ▸ Atalhos ▸ "Emoji e Símbolos".
if [ -n "$P" ]; then
  # o residente já na sessão aberta (pelo systemd do usuário, não herda a sessão SSH)
  sess systemctl --user stop macbook-emoji >/dev/null 2>&1 || true
  # o do autostart (código antigo) também sai: o novo só sobe se o socket estiver livre
  for p in $(pgrep -u "$DESKTOP_USER" -f 'emoji_app.py --residente' || true); do kill "$p" 2>/dev/null || true; done; sleep 0.5
  sess systemd-run --user --collect --quiet -u macbook-emoji /usr/local/bin/macbook-emoji --residente || true
  echo "Aplicado na sessão aberta."
fi
echo "Emoji e Símbolos instalado."
