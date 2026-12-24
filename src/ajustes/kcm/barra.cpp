// Módulo dos Ajustes: a interface está em barra/contents/ui/main.qml; a lógica em /usr/local/bin/macbook-barra.
#include "modulo.h"
#include <KPluginFactory>

class Barra : public ModuloPomar
{
    Q_OBJECT
public:
    Barra(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : ModuloPomar(parent, data, args, QStringLiteral("/usr/local/bin/macbook-barra"))
    {
    }
};

K_PLUGIN_CLASS_WITH_JSON(Barra, "kcm_macbook_barra.json")
#include "barra.moc"
