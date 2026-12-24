[🇧🇷 Português](README.md) · 🇺🇸 English

# Pomar Menu bar and menus

The menu bar with the pear menu and the global menu, About This Pomar, Force Quit, the Appearance and Desktop & Dock settings and the Mac right-click menu everywhere.

Part of **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, which brings the Mac way of working to any computer running Ubuntu 24.04, especially old Macs. Development happens in `pomar-os`; this repository is a copy synced on every release, for anyone who wants to study or reuse just this program. The interface is in Brazilian Portuguese (in Pomar OS this app is called **Barra e menus**).

![Menu bar and menus](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/menu-da-pera.webp)

## What it does

- Pear menu: Sobre Este Pomar (About This Pomar), System Settings, Store (Loja), Force Quit, Sleep, Restart, Shut Down, Lock Screen and Log Out
- A clean menu bar: vault (optional), Wi-Fi, Search (Busca), Control Center and clock, without the overflow arrow
- Sobre Este Pomar shows the real model, processor, graphics, memory and disk
- Force Quit (⌥⌘Esc)
- Settings ▸ Appearance: light, dark, Default, Dark, Clear or Tinted icons and widgets, folder color, sidebar icon size and Reduce transparency
- Palco (Stage Manager): the active app in the center and recent apps as live thumbnails on the left; toggled in Control Center, options in Settings ▸ Desktop & Dock
- Window tiling like Sequoia: drag to the screen edge, the green button menu and the ⌃⌥ arrow shortcuts
- Hot Corners, Night Shift, Menu Bar (clock and items) and User Picture in Settings
- Emoji & Symbols (⌃⌘Space) with search in Portuguese and the Character Viewer
- macOS-style right-click menus on the desktop, the menu bar, the Dock, in apps and in text fields

## Shortcuts

| Shortcut | What it does |
|---|---|
| ⌥⌘Esc | Force Quit |
| ⌃⌘Q | lock the screen |
| ⌃⌘Espaço | Emoji & Symbols |
| ⌃⌥ ← / → | tile window left / right |
| ⌃⌥F | fill the screen |

## Use

The easiest way is to install the whole of Pomar OS: see the [install guide](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALL.en.md).

To study or run just this program on Ubuntu 24.04 with KDE Plasma 5, the code is in `src/` (with `src/comum/`, the library shared by the apps). Dependencies for each app are listed in step `75-macos.sh` of pomar-os.

The names shown on screen come from the brand package (`src/comum/marca.py`).

## Tests

The `teste_*.py` files run headless (`QT_QPA_PLATFORM=offscreen`) with fake data and services.

## License and authors

GPL-3.0. Created by **Alan Grossi** and **Claude** (Anthropic), 2026.

