# Estilo dos ícones e transparência (macOS Tahoe ▸ Aparência)

| No Mac | Aqui |
|---|---|
| Ícones e widgets: Padrão / Escuro / Transparente (Clear, claro ou escuro) / Tingido (com uma cor) | `macbook-estilo aplicar padrao\|escuro\|transparente [claro\|escuro\|auto]\|tingido [#cor] [claro\|escuro\|auto]` |
| As pastas seguem a cor de destaque | `macbook-estilo pasta destaque\|azul\|#cor` (destaque = `[General] AccentColor` do `kdeglobals`) |
| Tamanho dos ícones na barra lateral: Pequeno / Médio / Grande | `macbook-estilo barra-lateral pequeno\|medio\|grande` (16 / 18 / 24 px no Celeiro) |
| Acessibilidade ▸ Reduzir transparência | `macbook-estilo reduzir-transparencia sim\|nao\|estado` |

Na interface: Ajustes ▸ Aparência (miniaturas dos quatro estilos, Automático/Claro/Escuro, as cores do tingido e das
pastas, o tamanho da barra lateral e o interruptor de Reduzir transparência; ver `INTEGRAR.md`).
`macbook-estilo estado` mostra a escolha; `atualizar` refaz tudo (chamado por `macbook-aparencia` ao trocar
claro/escuro); `previas` refaz as miniaturas; `limpar-cache` apaga o cache.

## Como funciona

- **Tema derivado, sem tocar no MacTahoe.** Os ícones que a pessoa vê (Dock, Colheita — que mostra todos os apps
  visíveis, inclusive os do projeto —, lixeira e pastas) são lidos do tema do modo (`MacTahoe-light`/`-dark`, com a
  herança e o `hicolor`) e gravados como PNG (32, 48, 64, 96 e 128 px; pastas também 16, 22 e 24 a partir do desenho
  pequeno do próprio tema) em `~/.local/share/icons/Pomar-Estilo-<modo>`, que herda o MacTahoe do modo. Os outros
  ícones continuam vindo do MacTahoe. Os arquivos do tema nunca são escritos: a troca de ícones da marca
  (`marca/aplicar-marca.sh`, com assinatura) continua valendo e é lida como fonte (mudou o arquivo, o cache refaz).
- **Aplicar**: `kdeglobals [Icons] Theme`, `gtk-3.0/4.0 settings.ini`, `gsettings icon-theme` (Chrome e plank),
  apaga o `icon-cache.kcache` do KDE e chama `plasma-changeicons` (os apps Qt abertos trocam na hora; a Colheita
  residente também). A Dock é reiniciada como faz `macbook-aparencia`.
- **Cache**: `~/.cache/pomar-estilo/<sha1>-<tam>.png`, chave = caminho real + mtime + tamanho do arquivo de
  origem + parâmetros + versão da transformação. Medido na VM (4 núcleos, llvmpipe): 634 ícones em 5,8 s na
  primeira vez, 1,1 s do cache. No Core i7 de 2011 deve ficar perto do dobro na primeira vez.
- **Transformações** (numpy sobre RGBA, `pomar_estilo.py`), feitas uma vez a 128 px e reduzidas:
  - *Escuro*: acha a placa (anel a 14% da borda, opaco e uniforme). Placa clara/neutra → os tons neutros invertem o
    brilho (branco vira grafite), as cores ficam. Placa colorida → o que tem a cor da placa vira grafite e o
    desenho branco ganha a cor da placa (como o Mensagens escuro do Tahoe). Placa já escura (Terminal) fica igual.
    Ícones sem placa (pastas): os brancos escurecem um pouco.
  - *Transparente*: vidro sem cor (branco ou grafite translúcido, ~50%) com um reflexo no alto; o desenho é achado
    pelo contraste com a placa e fica quase opaco, escuro (claro) ou branco (escuro).
  - *Tingido*: monocromático na cor escolhida: placa clara tingida e desenho na cor (claro), ou placa escura
    tingida e desenho claro na cor (escuro), com um pouco do relevo original.
  - *Cor da pasta*: troca o matiz do azul do MacTahoe pelo da cor (mantém brilho e sombras); grafite = pasta cinza.
  - **Limites**: é uma aproximação por pixels, não o redesenho em camadas que a Apple faz. Ícones com placa em
    degradê forte ou sem placa ficam menos fiéis; desenhos brancos sobre placa branca somem no Escuro (raro no
    MacTahoe). Ícones de apps abertos que não estão na Colheita (janelas avulsas) ficam no estilo Padrão.
- **Reduzir transparência**: desliga os efeitos Desfoque e Contraste do KWin (e o Plasma passa sozinho para os
  fundos opacos do tema), Dock com uma cópia opaca do tema do plank (`~/.local/share/plank/themes/Pomar-Opaco-*`),
  Kvantum com uma variante do usuário `MacTahoe#`/`MacTahoeDark#` sem translucidez nos menus (o mesmo esquema do
  Kvantum Manager; vale para os apps abertos depois). Os apps do projeto leem a mesma chave
  (`pomar_estilo.transparencia_reduzida()`, relida só quando o arquivo muda) e pintam opaco: Central de Controle,
  Central de Notificações e Colheita (mudanças em `INTEGRAR.md`). A faixa do Palco também.
  Desligar volta ao desfoque do nível de efeitos escolhido (`leve` fica sem desfoque).
- Configuração: `~/.config/macbook-estilo.json` (`modo`, `cor`, `variante`, `pasta`, `reduzir_transparencia`,
  `barra_lateral`).

## Módulo Python para os apps

```python
try:
    import pomar_estilo
except ImportError:
    pomar_estilo = None
cores = pomar_estilo.opacas(cores, ('fundo', 'cartao')) if pomar_estilo else cores
lado = pomar_estilo.tamanho_barra_lateral() if pomar_estilo else 18
```

## Instalar e testar

    sudo bash instalar.sh [usuário]        # idempotente (instala python3-numpy se faltar); --remover desfaz
    python3 teste_estilo.py                # sem tela; transformações, tema, cache e linha de comando
