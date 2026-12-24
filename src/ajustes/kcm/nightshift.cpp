// Módulo dos Ajustes: a interface está em nightshift/contents/ui/main.qml; a lógica em /usr/local/bin/macbook-night-shift.
#include "modulo.h"
#include <KPluginFactory>

class NightShift : public ModuloPomar
{
    Q_OBJECT
public:
    NightShift(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : ModuloPomar(parent, data, args, QStringLiteral("/usr/local/bin/macbook-night-shift"))
    {
    }
};

K_PLUGIN_CLASS_WITH_JSON(NightShift, "kcm_macbook_nightshift.json")
#include "nightshift.moc"
