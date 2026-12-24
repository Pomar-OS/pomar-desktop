// Módulo dos Ajustes: a interface está em cantos/contents/ui/main.qml; a lógica em /usr/local/bin/macbook-cantos.
#include "modulo.h"
#include <KPluginFactory>

class Cantos : public ModuloPomar
{
    Q_OBJECT
public:
    Cantos(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : ModuloPomar(parent, data, args, QStringLiteral("/usr/local/bin/macbook-cantos"))
    {
    }
};

K_PLUGIN_CLASS_WITH_JSON(Cantos, "kcm_macbook_cantos.json")
#include "cantos.moc"
