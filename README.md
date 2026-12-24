🇧🇷 Português · [🇺🇸 English](README.en.md)

# Pomar Barra e menus

A barra de menus com o menu da pera e o menu global, Sobre Este Pomar, Forçar Encerrar, os Ajustes de Aparência e de Mesa e Dock e o botão direito do Mac em todo lugar.

Faz parte do **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, que dá o jeito do Mac a qualquer computador com Ubuntu 24.04, principalmente aos Macs antigos. O desenvolvimento acontece no `pomar-os`; este repositório é uma cópia sincronizada a cada versão, para quem quer estudar ou reaproveitar só este programa.

![Barra e menus](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/menu-da-pera.webp)

## O que faz

- Menu da pera: Sobre Este Pomar, Ajustes do Sistema, Feira, Forçar Encerrar, Repouso, Reiniciar, Desligar, Bloquear Tela e Encerrar Sessão
- Barra enxuta: cofre (opcional), Wi-Fi, Farol, Central de Controle e relógio, sem a setinha
- Sobre Este Pomar com o modelo, processador, gráficos, memória e disco de verdade
- Forçar Encerrar (⌥⌘Esc)
- Ajustes ▸ Aparência (claro, escuro, automático, cor de destaque) e Ajustes ▸ Mesa e Dock
- Botão direito como no macOS na mesa, na barra, na Dock, nos apps e nos campos de texto

## Atalhos

| Atalho | O que faz |
|---|---|
| ⌥⌘Esc | Forçar Encerrar |
| ⌃⌘Q | bloquear a tela |

## Usar

O jeito mais simples é instalar o Pomar OS inteiro: veja o [guia de instalação](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALAR.md).

Para estudar ou rodar só este programa num Ubuntu 24.04 com KDE Plasma 5, o código está em `src/` (com `src/comum/`, a biblioteca comum dos apps). As dependências de cada app estão na etapa `75-macos.sh` do pomar-os.

Os nomes que aparecem na tela vêm do pacote de marca (`src/comum/marca.py`).

## Testes

Os arquivos `teste_*.py` rodam sem tela (`QT_QPA_PLATFORM=offscreen`), com dados e serviços falsos.

## Licença e autores

GPL-3.0. Criado por **Alan Grossi** e **Claude** (Anthropic), 2026.

