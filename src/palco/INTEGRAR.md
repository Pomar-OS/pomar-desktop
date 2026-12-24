# Integrar: Palco (Stage Manager)

Tudo do recurso está em `scripts/remote/arquivos/palco/`. Fora dela nada foi alterado.

## 1. Etapa de instalação (75-macos.sh)

Depois de instalar os apps do macOS:

```bash
# Palco (Stage Manager): script do KWin com a faixa de miniaturas e macbook-palco (instala desligado)
bash "$ARQ/palco/instalar.sh" || aviso "Palco não instalado"
```

No bloco `--remover`:

```bash
  bash "$ARQ/palco/instalar.sh" --remover || true
```

Sem pacote novo (KWin 5.27 declarativo, `kpackagetool5`, `qdbus`, `kreadconfig5`/`kwriteconfig5`, python3).

## 2. Nomes da marca (chave `stagemanager`)

- `marca/pomar/nomes`: `stagemanager=Palco` e `stagemanager.genero=m`
- `marca/apple/nomes`: `stagemanager=Stage Manager` e `stagemanager.genero=m`
- `comum/marca.py`, em `PADRAO`: `'stagemanager': 'Palco', 'stagemanager.genero': 'm',` (o `teste_marca.py`
  confere que `PADRAO` é igual a `marca/pomar/nomes`)

## 3. Central de Controle → `integrar/central.diff`

Um módulo "Palco" (nome pela marca) abaixo da primeira linha, como o Stage Manager do Mac: ícone desenhado (o
palco e três miniaturas), "Ligado" embaixo quando ativo; clicar no círculo liga/desliga (`macbook-palco
ligar|desligar`). Sem `macbook-palco` instalado o módulo some (`Sistema.palco()` devolve `None`; o sistema falso
dos testes não precisa do método). Aplicado numa cópia na VM: `teste_central.py` 14/14 OK (também junto com o
diff do Estilo), e o clique ligou o Palco (captura no relatório do recurso).

## 4. Mesa e Dock ▸ Stage Manager (módulo `kcm_macbook_dock`)

Feito: a seção (título pela marca, chave `stagemanager`) está em `macos/kcm-aparencia/package-dock/contents/ui/main.qml`, com o interruptor (`palco-ligado sim|nao`) e as quatro opções abaixo; só aparece quando `macbook-dock estado` traz `palco-ligado`.

As opções do Mac ficam por `macbook-palco definir ...`. Para a tela de Ajustes, acrescentar ao
`macos/kcm-aparencia/package-dock/contents/ui/main.qml` uma seção "Stage Manager" que chama o `macbook-dock`
(o mesmo caminho do `janelas-*`), e ao `macos/macbook-dock` um caso:

```bash
  palco-*) [ -x /usr/local/bin/macbook-palco ] || exit 2
    exec /usr/local/bin/macbook-palco definir "${1#palco-}" "${2:-}";;
```

com `estado)` acrescentando `macbook-palco estado | sed 's/^/palco-/'`. Itens da seção (texto do Mac):
"Mostrar apps recentes" (`palco-apps-recentes sim|nao`), "Mostrar janelas de um app: Todas de Uma Vez / Uma de
Cada Vez" (`palco-janelas todas|uma`), "Mostrar itens: Na Mesa / No Stage Manager" (`palco-itens-mesa sim|nao`) e
"Clicar no papel de parede para mostrar a mesa: Sempre / Somente no Stage Manager" (`palco-clique-mesa sempre|palco`).

## 5. Widgets da mesa

`widgets-mesa` tem a opção "Mostrar widgets: No Stage Manager". O estado do Palco sai em
`macbook-palco estado` (`ligado=sim|nao`) ou `kwinrc [Script-pomar-palco] Ativo`.

## 6. Testes (85-testes.sh)

```bash
python3 "$ARQ/palco/teste_palco.py"            # 19 testes (QJSEngine do PyQt5 ou node)
[ -f /usr/share/kwin/scripts/pomar-palco/contents/ui/main.qml ] && macbook-palco estado | grep -q '^ligado='
```

## 7. docs/DECISOES.md

| Decisão | Motivo |
|---|---|
| Palco como script declarativo do KWin (QML) com as miniaturas do próprio KWin (`WindowThumbnailItem`) | Miniaturas vivas sem captura de tela nem processo à parte: é a textura que o compositor já tem (0,4% de CPU parado, 1,9% trocando a cada 2 s na VM) |
| `HiddenPreviews=6` só enquanto o Palco está ligado | Necessário para miniaturas de janelas minimizadas no X11; deixar sempre faria apps minimizados (vídeo no Chrome) continuarem desenhando |
| Faixa num `PlasmaCore.Dialog` criado uma vez e nunca escondido (encolhe para 1 px, que é o gatilho da borda) | No KWin 5.27/X11 um `Window` do QtQuick não aparece e um Dialog escondido e mostrado de novo fica preto; o gatilho de 1 px evita consultar o cursor |
| Ícones da mesa escondidos por um filtro do Folder View que não casa com nada | O Plasma 5.27 não tem "esconder ícones"; o filtro de antes é guardado e volta |
| Opções em `kwinrc [Script-pomar-palco]` e "reconfigure" do KWin | O script relê sem recarregar (recarregar perderia os agrupamentos) |

## 8. scripts/publicar/apps.py

Recurso do sistema, sem app na Dock. Proposta (entra junto do repositório da mesa):

```python
    dict(repo='pomar-desktop', nome='Palco', en='Stage', pagina='palco',
         papel='Stage Manager do macOS', papel_en='macOS-style Stage Manager',
         fontes=['palco'], bin='macbook-palco', imagens=['palco-faixa', 'palco-agrupar'],
         resumo='O Stage Manager do macOS: o app ativo no centro e os recentes em miniaturas vivas à esquerda.',
         resumo_en='macOS Stage Manager: the active app in the center and recent apps as live thumbnails on the left.',
         itens=['Liga e desliga pela Central de Controle',
                'O app ativo no centro; até seis apps recentes em miniaturas vivas e inclinadas na faixa à esquerda',
                'Clicar numa miniatura troca de app; arrastar a miniatura para o palco junta os apps; arrastar uma janela para a faixa a separa',
                'Mostrar janelas de um app: Todas de Uma Vez ou Uma de Cada Vez',
                'Mostrar apps recentes ou só ao levar o ponteiro à borda esquerda',
                'Itens da mesa escondidos no Palco (opcional) e clicar no papel de parede para mostrar a mesa',
                'Leve: miniaturas do próprio compositor, sem captura de tela'],
         itens_en=['Turn it on and off from Control Center',
                   'The active app in the center; up to six recent apps as live, tilted thumbnails in the strip on the left',
                   'Click a thumbnail to switch apps; drag a thumbnail onto the stage to group apps; drag a window into the strip to ungroup it',
                   'Show windows from an application: All at Once or One at a Time',
                   'Show recent apps, or only when the pointer reaches the left edge',
                   'Desktop items hidden in Stage (optional) and click the wallpaper to reveal the desktop',
                   'Light: thumbnails come from the compositor itself, no screen capture'],
         atalhos=[]),
```

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Stage Manager → Palco | Stage Manager → Stage (Palco) |
| Central de Controle ▸ Stage Manager → Central de Controle ▸ Palco | Control Center ▸ Stage Manager → Control Center ▸ Stage (Palco) |
| Mesa e Dock ▸ Stage Manager → `macbook-palco definir` (e Mesa e Dock, ver o item 4) | Desktop & Dock ▸ Stage Manager → `macbook-palco definir` (and Desktop & Dock, see item 4) |
