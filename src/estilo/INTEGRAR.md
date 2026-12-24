# Integrar: estilo dos ícones e Reduzir transparência

Tudo do recurso está em `scripts/remote/arquivos/estilo/`. Fora dela nada foi alterado. As mudanças nos arquivos
compartilhados estão prontas como diffs em `estilo/integrar/` (conferidos com `git apply --check` contra a árvore
de hoje); aplicar um por vez com `git apply scripts/remote/arquivos/estilo/integrar/<arquivo>.diff`.

## 1. Etapa de instalação

Em `75-macos.sh`, depois de instalar os apps do macOS (o módulo `pomar_estilo` precisa existir antes de abrir a
Central, a Colheita e o Celeiro com as mudanças abaixo; sem ele os apps continuam como hoje):

```bash
# Estilo dos ícones (Padrão/Escuro/Transparente/Tingido), cor das pastas e Reduzir transparência
bash "$ARQ/estilo/instalar.sh" || aviso "estilo dos ícones não instalado"
```

No bloco `--remover` (antes de remover o tema de ícones):

```bash
  bash "$ARQ/estilo/instalar.sh" --remover || true
```

Pacote novo: `python3-numpy` (o `instalar.sh` instala se faltar; ~20 MB, já vem com muitos pacotes).

## 2. `macos/macbook-aparencia` → `integrar/macbook-aparencia.diff`

- `estilo` entra na lista das trocas com trava (o módulo Aparência mostra "ocupado" enquanto gera os ícones);
- `macbook-aparencia estilo <args>` repassa para `macbook-estilo` (é por aqui que o módulo das Configurações chama,
  pelo `kcm.executar` que já existe, sem mudar o C++);
- ao trocar claro/escuro, `macbook-estilo atualizar --sem-dock` refaz o tema derivado (que herda o MacTahoe do
  modo), a Dock opaca e o Kvantum opaco da variante nova, antes de a Dock ser reiniciada.

Acrescentar também na linha `Uso:` do cabeçalho e da mensagem de erro: `| estilo ARGS (ver macbook-estilo)`.

## 3. Módulo Aparência → `integrar/kcm-aparencia-main.diff` (o arquivo pronto: `integrar/kcm-aparencia-main.qml`)

Layout do macOS Tahoe: "Ícones e widgets" com as quatro miniaturas (Padrão, Escuro, Transparente, Tingido, geradas
por `macbook-estilo previas` em `~/.cache/pomar-estilo/previas/`), Automático/Claro/Escuro para Transparente e
Tingido, as 8 cores do Mac + "Outra…" para o tingido, "Cor das pastas" (Destaque ou uma das cores; a azul = padrão),
"Tamanho dos ícones na barra lateral" e o interruptor "Reduzir transparência". Só QML: lê o estado por
`XMLHttpRequest` do `~/.config/macbook-estilo.json` (como o `package-dock` já faz com a marca) e muda por
`kcm.executar(["estilo", ...])`. Testado na VM com uma cópia temporária no lugar do instalado (já restaurado):
captura no relatório do recurso.

## 4. Apps do projeto (Reduzir transparência e barra lateral)

| Arquivo | Diff | O que muda |
|---|---|---|
| `central/central.py` | `integrar/central.diff` | `cores()` passa por `pomar_estilo.opacas()` (fundo opaco) |
| `notificacoes/notificacoes.py` | `integrar/notificacoes.diff` | idem, para `fundo`, `cartao`, `pilha` e `botao` |
| `macos/launchpad.py` (Colheita) | `integrar/launchpad.diff` | com Reduzir transparência, fundo liso no lugar da mesa desfocada (grade e pasta aberta) |
| `finder/arquivos.py` (Celeiro) | `integrar/arquivos.diff` | ícones da barra lateral no tamanho escolhido (16/18/24; 18 é o de hoje) |

Todos com `try: import pomar_estilo / except ImportError` (sem o pacote, nada muda). Testes dos apps, na VM, com o
diff aplicado numa cópia: Central 14/14 OK; Notificações 22/22 OK; Colheita 14/19 e Celeiro 60/72 — **as mesmas
falhas da árvore sem o diff** (conferido rodando os dois; são de trabalho em andamento de outros recursos).

O plasmoide da barra superior e o menu da pera (QML no Plasma) ficam opacos sozinhos: sem o efeito Desfoque, o
Plasma usa os fundos opacos do tema. A Dock usa a cópia opaca do tema do plank.

## 5. `macbook-visual` (nível de efeitos)

Para "Efeitos visuais: Médio/Completo" não religar o desfoque com Reduzir transparência ligado, trocar a linha do
`blurEnabled` por:

```bash
[ "$(command -v macbook-estilo >/dev/null && macbook-estilo reduzir-transparencia estado)" = sim ] && b=false
kwriteconfig5 --file kwinrc --group Plugins --key blurEnabled $b
```

## 6. Testes (85-testes.sh)

```bash
python3 "$ARQ/estilo/teste_estilo.py"          # 15 testes; as transformações pedem python3-numpy
command -v macbook-estilo >/dev/null && macbook-estilo estado | grep -q '^modo='
```

## 7. docs/DECISOES.md

| Decisão | Motivo |
|---|---|
| Estilos de ícones (Escuro/Transparente/Tingido) como um tema derivado em PNG no usuário (`Pomar-Estilo-<modo>`, herda o MacTahoe do modo), só com os ícones da Dock, da Colheita, dos apps do projeto e das pastas | Não toca no tema instalado (nem na troca de ícones da marca, que continua valendo e é lida como fonte); o QtSvg não faz filtros SVG, então a transformação é por pixels; poucos ícones = segundos no Mac de 2011 |
| Transformação por pixels com numpy (placa achada por um anel a 14% da borda; Escuro inverte o brilho dos neutros ou troca a cor da placa pelo grafite) | Aproxima o que a Apple faz com ícones em camadas, sem desenhar cada ícone de novo; numpy deixa 600 ícones em ~6 s (1 s do cache) |
| Cache por arquivo de origem + mtime + parâmetros | Trocar de modo ou de cor de novo é instantâneo; tema ou marca atualizados refazem só o que mudou |
| Cor das pastas pela `AccentColor` do kdeglobals (o padrão do Plasma 5.27); destaque azul = pasta original | O projeto não tinha uma cor de destaque própria gravada; é a chave que o Plasma e os apps KDE já usam |
| Reduzir transparência = efeitos Desfoque e Contraste desligados + Dock e Kvantum com cópias opacas + apps do projeto lendo `pomar_estilo.transparencia_reduzida()` | Um único ajuste; o Plasma troca sozinho para os fundos opacos quando o desfoque sai |
| Kvantum opaco como variante do usuário `MacTahoe#` (esquema do Kvantum Manager) | Não altera o tema instalado; vale para os apps abertos depois (o Kvantum lê o tema ao iniciar) |

## 8. scripts/publicar/apps.py

Não é um app: entra no item "Barra e menus" (`repo='pomar-desktop'`). Trocar o item de Aparência por:

- itens: `'Ajustes ▸ Aparência: claro, escuro, ícones e widgets Padrão, Escuro, Transparente ou Tingido, cor das pastas, tamanho dos ícones da barra lateral e Reduzir transparência'`
- itens_en: `'Settings ▸ Appearance: light, dark, Default, Dark, Clear or Tinted icons and widgets, folder color, sidebar icon size and Reduce transparency'`

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Aparência ▸ Ícones e widgets (Padrão, Escuro, Transparente, Tingido) → Ajustes ▸ Aparência ▸ Ícones e widgets | Appearance ▸ Icon & widget style (Default, Dark, Clear, Tinted) → Settings ▸ Appearance ▸ Icons and widgets |
| Cor da pasta seguindo a cor de destaque → Cor das pastas (Destaque) | Folder color following the accent color → Folder color (Accent) |
| Acessibilidade ▸ Tela ▸ Reduzir transparência → Ajustes ▸ Aparência ▸ Reduzir transparência | Accessibility ▸ Display ▸ Reduce transparency → Settings ▸ Appearance ▸ Reduce transparency |
