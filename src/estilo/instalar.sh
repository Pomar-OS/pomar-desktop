#!/usr/bin/env bash
# Estilo dos ícones (Padrão/Escuro/Transparente/Tingido), cor das pastas e Reduzir transparência. Idempotente.
# Uso (root): instalar.sh [usuário] | instalar.sh --remover [usuário]
# Não escreve nada nas pastas do tema MacTahoe (lá a marca troca ícones com assinatura, aplicar-marca.sh): o tema
# derivado fica em ~/.local/share/icons/Pomar-Estilo-<modo> do usuário, gerado por macbook-estilo.
. "$(cd "$(dirname "$0")/../.." && pwd)/lib.sh"
E=$ARQ/estilo
REMOVER=0
[ "${1:-}" = --remover ] && { REMOVER=1; shift; }
if [ -n "${1:-}" ]; then
  DESKTOP_USER=$1; UHOME=$(getent passwd "$DESKTOP_USER" | cut -d: -f6 || true)
  [ -n "$UHOME" ] || erro "usuário '$DESKTOP_USER' não existe"
fi
PY=$(python3 -c 'import sys; print(f"/usr/local/lib/python3.{sys.version_info.minor}/dist-packages")')

# Sessão aberta (para aplicar na hora)
P=$(pgrep -u "$DESKTOP_USER" -x plasmashell | head -1 || true)
S=()
if [ -n "$P" ]; then
  amb(){ tr '\0' '\n' < "/proc/$P/environ" | grep -m1 "^$1=" | cut -d= -f2-; }
  S=(env DISPLAY="$(amb DISPLAY)" XAUTHORITY="$(amb XAUTHORITY)" DBUS_SESSION_BUS_ADDRESS="$(amb DBUS_SESSION_BUS_ADDRESS)"
     XDG_RUNTIME_DIR="$(amb XDG_RUNTIME_DIR)" PATH="/usr/local/bin:/usr/bin:/bin")
fi
sess(){ if [ -n "$P" ]; then como_user "${S[@]}" "$@"; else como_user "$@"; fi; }

if [ $REMOVER = 1 ]; then
  # volta ao tema do modo (MacTahoe-light/dark), à Dock e ao Kvantum originais; apaga só o que foi gerado aqui
  if [ -f "$UHOME/.config/macbook-estilo.json" ] && [ -x /usr/local/bin/macbook-estilo ]; then
    como_user python3 - "$UHOME/.config/macbook-estilo.json" <<'PY' || true
import json, sys
f = sys.argv[1]
d = json.load(open(f))
d.update(modo='padrao', pasta='azul', reduzir_transparencia=False)
json.dump(d, open(f, 'w'))
PY
    sess /usr/local/bin/macbook-estilo atualizar >/dev/null 2>&1 || true
  fi
  rm -rf "$UHOME"/.local/share/icons/Pomar-Estilo-* "$UHOME/.cache/pomar-estilo" \
         "$UHOME"/.local/share/plank/themes/Pomar-Opaco-*
  for k in "$UHOME/.config/Kvantum/MacTahoe#" "$UHOME/.config/Kvantum/MacTahoeDark#"; do
    [ -f "$k/.pomar-estilo" ] && rm -rf "$k"
  done
  rm -f "$UHOME/.config/macbook-estilo.json" /usr/local/bin/macbook-estilo "$PY/pomar_estilo.py"
  echo "Estilo dos ícones removido."; exit 0
fi

# numpy: as transformações dos ícones são vetoriais (segundos em vez de minutos no Core i7 de 2011)
dpkg -s python3-numpy >/dev/null 2>&1 || apt_i python3-numpy
install -Dm644 "$E/pomar_estilo.py" "$PY/pomar_estilo.py"
install -Dm755 "$E/pomar_estilo.py" /usr/local/bin/macbook-estilo
python3 -c 'import pomar_estilo' || erro "pomar_estilo não importa"

# Quem já escolheu um estilo: refaz com os ícones e o tema atuais (o tema pode ter mudado, ou a marca)
if [ -f "$UHOME/.config/macbook-estilo.json" ]; then
  sess /usr/local/bin/macbook-estilo atualizar || aviso "estilo: não refeito agora; refaz no próximo 'macbook-estilo atualizar'"
fi
echo "Estilo dos ícones instalado (macbook-estilo; Ajustes ▸ Aparência ▸ Ícones e widgets)."
