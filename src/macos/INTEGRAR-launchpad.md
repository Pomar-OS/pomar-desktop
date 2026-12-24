# Integrar: Apps (Launchpad) organizados por categorias

Mudou só `macos/launchpad.py` e `macos/teste_launchpad.py`. A instalação não muda (75-macos.sh já copia o
launchpad.py para /usr/local/bin/macbook-launchpad). Depois de instalar, reiniciar a residente para valer:
`pkill -u "$U" -f 'macbook-launchpad --residente'; run_u launchpad macbook-launchpad --residente` (já é o que a etapa faz).

## 85-testes.sh
Nada a mudar: a linha que roda `teste_launchpad.py` continua igual (agora são 26 casos). Opcional:
```
chk "Apps organiza por categorias"  "sess macbook-launchpad --organizar-categorias"
```

## docs/DECISOES.md
| Data | Decisão | Motivo |
|---|---|---|
| 2026-12-24 | Apps: organização padrão com a 1ª página dos apps principais (Arquivos, Loja, navegadores, Mail, Música, Fotos, Calendário, Notas, Lembretes, Pré-Visualização, Calculadora, Dicionário, Relógio, Tempo, Editor de Texto, Ajustes) e depois uma pasta por categoria com os nomes da vista Apps do macOS Tahoe | Junta a 1ª página do Launchpad clássico com o agrupamento automático do Tahoe; tabela explícita por .desktop e, para o resto, o Categories= |
| 2026-12-24 | Apps: app novo entra na pasta da categoria (criada no fim se faltar), com o ponto azul também na pasta; "Organizar por Categorias" (botão direito no vazio ou `--organizar-categorias`) só mexe em apps soltos | Nunca destruir a organização de quem já tem uma: pastas do usuário, apps da 1ª página e apps arrastados à mão ficam onde estão; a pasta "Outros" antiga vale como Utilitários |

## scripts/publicar/apps.py (página dos Apps): itens a acrescentar
- pt: "Pastas por categoria, como a vista Apps do macOS Tahoe: Produtividade e Finanças, Criatividade, Entretenimento, Utilitários…"
  en: "Category folders like the macOS Tahoe Apps view: Productivity & Finance, Creativity, Entertainment, Utilities…"
- pt: "Apps novos entram sozinhos na pasta certa, com o ponto azul"
  en: "New apps land in the right folder on their own, with the blue dot"
- pt: "Botão direito no vazio ▸ Organizar por Categorias, sem mexer nas suas pastas"
  en: "Right-click empty space ▸ Organize by Category, keeping your own folders"

## Sugestão (não feita)
O Spectacle aparece junto com a nossa Captura de Tela na pasta Utilitários; se quiserem, pôr
`org.kde.spectacle.desktop` em OCULTOS no launchpad.py.
