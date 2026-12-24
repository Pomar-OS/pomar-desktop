#!/usr/bin/env bash
# Palco (Stage Manager do macOS): script declarativo do KWin (faixa com miniaturas vivas) e macbook-palco. Idempotente.
# Uso (root): instalar.sh [usuário] | instalar.sh --remover [usuário]
# Instala desligado (como no Mac); liga pela Central de Controle ou com "macbook-palco ligar".
. "$(cd "$(dirname "$0")/../.." && pwd)/lib.sh"
D=$ARQ/palco
REMOVER=0
[ "${1:-}" = --remover ] && { REMOVER=1; shift; }
if [ -n "${1:-}" ]; then
  DESKTOP_USER=$1; UHOME=$(getent passwd "$DESKTOP_USER" | cut -d: -f6 || true)
  [ -n "$UHOME" ] || erro "usuário '$DESKTOP_USER' não existe"
fi

P=$(pgrep -u "$DESKTOP_USER" -x plasmashell | head -1 || true)
S=()
if [ -n "$P" ]; then
  amb(){ tr '\0' '\n' < "/proc/$P/environ" | grep -m1 "^$1=" | cut -d= -f2-; }
  S=(env DISPLAY="$(amb DISPLAY)" XAUTHORITY="$(amb XAUTHORITY)" DBUS_SESSION_BUS_ADDRESS="$(amb DBUS_SESSION_BUS_ADDRESS)"
     XDG_RUNTIME_DIR="$(amb XDG_RUNTIME_DIR)" PATH="/usr/local/bin:/usr/bin:/bin")
fi
sess(){ [ -n "$P" ] && como_user "${S[@]}" "$@"; }
kwin_script(){ sess qdbus org.kde.KWin /Scripting org.kde.kwin.Scripting."$@" >/dev/null 2>&1 || true; }
ler(){ como_user kreadconfig5 --file kwinrc --group "$1" --key "$2"; }

if [ $REMOVER = 1 ]; then
  # desliga antes (devolve janelas, ícones da mesa e HiddenPreviews), depois tira o script
  [ ! -x /usr/local/bin/macbook-palco ] || { sess /usr/local/bin/macbook-palco desligar >/dev/null 2>&1 || true; }
  kwin_script unloadScript pomar-palco
  kpackagetool5 -t KWin/Script -g -r pomar-palco >/dev/null 2>&1 || true
  rm -f /usr/local/bin/macbook-palco
  como_user kwriteconfig5 --file kwinrc --group Plugins --key pomar-palcoEnabled --delete
  for k in Ativo Janelas AppsRecentes CliqueMesa ItensMesa Escuro ReduzirTransparencia HiddenPreviewsAntes FiltroMesaAntes; do
    como_user kwriteconfig5 --file kwinrc --group Script-pomar-palco --key "$k" --delete
  done
  sess qdbus org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
  echo "Palco removido."; exit 0
fi

install -Dm755 "$D/palco.py" /usr/local/bin/macbook-palco
kpackagetool5 -t KWin/Script -g -u "$D/kwin/pomar-palco" >/dev/null 2>&1 \
  || kpackagetool5 -t KWin/Script -g -i "$D/kwin/pomar-palco" >/dev/null
test -f /usr/share/kwin/scripts/pomar-palco/contents/ui/main.qml
# O script fica sempre carregado (é ele que faz "Clicar no papel de parede... Sempre" também sem o Palco);
# desligado ele não mexe em nada. Opções que faltam ganham o padrão do macOS Sequoia.
kw kwinrc pomar-palcoEnabled true Plugins
padrao(){ [ -n "$(ler Script-pomar-palco "$1")" ] || kw kwinrc "$1" "$2" Script-pomar-palco; }
padrao Ativo false
padrao Janelas todas
padrao AppsRecentes true
padrao CliqueMesa palco
padrao ItensMesa false

if [ -n "$P" ]; then
  # o QML fica no cache do KWin pelo caminho: recarregar só pega a versão nova no próximo início do KWin
  sess qdbus org.kde.KWin /Scripting org.kde.kwin.Scripting.isScriptLoaded pomar-palco 2>/dev/null | grep -q true \
    || { sess qdbus org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true; }
fi
echo "Palco instalado (desligado; Central de Controle ▸ $(python3 -c 'import marca; print(marca.nome("stagemanager", "Palco"))' 2>/dev/null || echo Palco))."
