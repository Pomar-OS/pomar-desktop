// Cantos Ativos (Pomar OS): registra os cantos da lista "Cantos" ([Script-pomar-cantos] do kwinrc) e, quando o
// ponteiro empurra um deles, chama o serviço br.pomar.Cantos (macbook-cantos --servico), que confere a tecla
// modificadora e faz a ação. Os cantos sem tecla de Mesa, Bloquear, Mission Control e Janelas do Aplicativo
// ficam com o próprio KWin ([ElectricBorders] e os efeitos); este script cuida só dos outros.
var SERVICO = "br.pomar.Cantos";
var BORDAS = { TopLeft: 7, TopRight: 1, BottomLeft: 5, BottomRight: 3 };
var registrados = [];

function disparar(nome) {
    return function () {
        callDBus(SERVICO, "/Cantos", SERVICO, "Disparar", nome);
    };
}

function carregar() {
    for (var i = 0; i < registrados.length; i++)
        unregisterScreenEdge(registrados[i]);
    registrados = [];
    var lista = String(readConfig("Cantos", "")).split(",");
    for (var j = 0; j < lista.length; j++) {
        var nome = lista[j].trim();
        if (BORDAS.hasOwnProperty(nome)) {
            registrados.push(BORDAS[nome]);
            registerScreenEdge(BORDAS[nome], disparar(nome));
        }
    }
}

options.configChanged.connect(carregar);
carregar();
// acorda o serviço já no início, para o primeiro canto não esperar o Python abrir
if (registrados.length > 0)
    callDBus(SERVICO, "/Cantos", SERVICO, "Ping");
