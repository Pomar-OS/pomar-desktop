# Emoji e Símbolos

O "Emoji e Símbolos" do macOS (⌃⌘Espaço) e o Visualizador de Caracteres, feitos aqui em PyQt5, no estilo dos
outros apps do projeto. Não há menu Editar global no Plasma: cada app tem o seu, e a entrada "Emoji e Símbolos"
dos apps do projeto está proposta em `INTEGRAR.md`.

## Uso

- **⌃⌘Espaço** abre o popover junto do ponteiro (no X11 não há como saber onde está o cursor de texto de
  qualquer app; se o ponteiro está fora da janela ativa, ele abre no alto dela).
  - **Buscar**: nomes e palavras-chave em português e em inglês, sem precisar de acento (`coracao`, `heart`,
    `polegar`, `thumbs up`, `bandeira brasil`).
  - **Usados Frequentemente** primeiro (o último usado na frente), depois as categorias do Mac: Carinhas e
    Pessoas, Animais e Natureza, Comidas e Bebidas, Atividades, Viagens e Lugares, Objetos, Símbolos e Bandeiras.
    A barra de baixo pula para cada uma e acompanha a rolagem.
  - **Tons de pele**: segure o clique num emoji (👍, 👋, 🧑‍🤝‍🧑...) para escolher o tom; ele fica lembrado para
    aquele emoji, como no Mac.
  - Teclado: digitar vai para a busca; ← → ↑ ↓ andam; Enter insere; Esc fecha. O popover fecha depois de inserir.
    O que se digita logo depois do atalho, antes de o KWin entregar o foco, não se perde (o teclado fica preso
    no popover até o foco chegar).
- O botão do canto superior direito abre o **Visualizador de Caracteres** (também: `macbook-emoji --visualizador`):
  barra lateral com Usados Frequentemente, Favoritos, Emoji, Setas, Pontuação, Símbolos de Moeda, Símbolos
  Matemáticos, Letras do Tipo Latino, Pictogramas, Símbolos Técnicos, Sinais/Símbolos Padrão e
  Marcadores/Estrelas; prévia grande com o nome, o ponto de código (U+…) e os bytes UTF-8; Adicionar aos
  Favoritos; Variações (tons) e Caracteres Relacionados. **Duplo clique** insere, e a janela continua aberta,
  flutuando sobre o app em que se escreve. Esc limpa a busca.

## Como insere

O app que tinha o foco volta a recebê-lo (`xdotool windowactivate`) e o caractere entra **por colar**: o texto vai
para a Área de Transferência marcado com `x-kde-passwordManagerHint` (o Klipper não guarda no histórico), o app
recebe Ctrl+V (terminais — Konsole, xterm, kitty... — recebem Ctrl+Shift+V) e o conteúdo anterior da Área de
Transferência volta 0,9 s depois. Os atalhos saem pelo XTest, depois do keyd: o Cmd+V do keyd (Shift+Insert, que em
alguns apps cola a seleção PRIMARY) não entra no caminho.

O `xdotool type` foi testado e descartado: não digita emoji fora do plano básico (😀, 🍕, bandeiras) nem no Kate,
e o Chrome ignora as teclas que ele remapeia (→, é).

## Leve

- `macbook-emoji` é um lançador só com a biblioteca padrão: com o residente no ar, pede o popover por um socket
  Unix (`$XDG_RUNTIME_DIR/macbook-emoji-<uid>.sock`) em poucos milissegundos. Sem residente, sobe o app inteiro.
- O residente (`macbook-emoji --residente`, no autostart) registra ⌃⌘Espaço no kglobalaccel pelo D-Bus e o
  recebe direto, sem abrir processo: o popover aparece em ~120–150 ms na VM (pelo `.desktop` do kglobalaccel
  levava 1,1 s). Memória própria (RssAnon) ~48 MB, como a Central de Controle; o resto são bibliotecas do Qt
  compartilhadas.
- A grade só desenha o que está à vista e guarda cada glifo num cache; os símbolos do Visualizador só são
  montados quando ele abre.

## Atalho

O keyd entrega Cmd como a camada `cmd` (Ctrl). ⌃⌘Espaço precisa de uma linha em `[cmd+control]` do
`keyd.conf` (ver `INTEGRAR.md`) que o transforma em **Ctrl+Meta+Espaço** (Meta não existe no teclado do
MacBook, então não colide com nada). O residente registra essa tecla como o componente "Emoji e Símbolos" do
kglobalaccel; dá para trocá-la em Configurações ▸ Atalhos.

## Arquivos

| Arquivo | O quê |
|---|---|
| `macbook-emoji` | lançador (sem Qt) → `/usr/local/bin/macbook-emoji` |
| `emoji_app.py` | o app (popover, Visualizador, inserção, atalho) → `/usr/local/lib/pomar/emoji/` |
| `emoji.json` | dados gerados (1898 emoji com 323 famílias de tons; 2258 símbolos em 9 categorias) |
| `gerar_dados.py` | gera o `emoji.json` dos arquivos oficiais do Unicode |
| `LICENSE-UNICODE.txt` | a licença dos dados do Unicode |
| `macbook-emoji.desktop`, `macbook-emoji-residente.desktop` | entrada do app (oculta) e autostart do residente |
| `instalar.sh` | instala (idempotente); `instalar.sh --remover` desfaz |
| `teste_emoji.py` | testes sem tela |

Estado do usuário: `~/.config/macbook-emoji/estado.json` (recentes, contagem de usos, favoritos, tons escolhidos).

## Dados e créditos

Os nomes e palavras-chave vêm do **Unicode CLDR 46** (`annotations` e `annotationsDerived`, pt e en) e a ordem e
os grupos do **emoji-test.txt 15.1**, ambos baixados de unicode.org e convertidos por `gerar_dados.py`:

```
python3 -I gerar_dados.py <cldr-common-46.0>/common emoji-test.txt [charset.txt] > emoji.json
```

`charset.txt` (opcional) é a saída de `fc-list --format '%{charset}\n'` numa máquina com as fontes do projeto:
os símbolos que nenhuma fonte desenha ficam de fora. Os nomes dos símbolos sem nome em português no CLDR são os
nomes oficiais do Unicode (em inglês, em maiúsculas, como no Mac). Copyright © 1991-2026 Unicode, Inc.;
distribuídos sob a Unicode License V3 (`LICENSE-UNICODE.txt`).

Os emoji são desenhados pela fonte **Noto Color Emoji** (pacote `fonts-noto-color-emoji`, OFL-1.1), que o
projeto já instala.

## Testes

```
python3 teste_emoji.py [caminho/do/emoji_app.py]
```

Busca em pt/en, categorias, recentes, favoritos, tons (segurar o clique), teclado, o plano de inserção com um
executor falso (Kate, Chrome, Konsole, xfce4-terminal) e a Área de Transferência restaurada, a posição do popover,
o lançador pelo socket e o desenho em claro e escuro. Com `EMOJI_CLDR` e `EMOJI_TESTE` apontando para os arquivos
do Unicode, confere também que o gerador reproduz o `emoji.json`.

## Limitações

- O popover abre junto do ponteiro, não do cursor de texto (o X11 não informa o cursor de texto; o AT-SPI
  informaria, mas só para apps com acessibilidade ligada, e o custo não compensa).
- Inserir usa colar: num app em que Ctrl+V não cola (raro: Emacs, por exemplo), o caractere não entra.
- Sem o residente, o atalho não abre nada (o residente sobe no login).
