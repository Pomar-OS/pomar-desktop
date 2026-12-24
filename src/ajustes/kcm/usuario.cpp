// Módulo dos Ajustes: a interface está em usuario/contents/ui/main.qml; a lógica em /usr/local/bin/macbook-usuario.
#include "modulo.h"
#include <KPluginFactory>

class Usuario : public ModuloPomar
{
    Q_OBJECT
public:
    Usuario(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : ModuloPomar(parent, data, args, QStringLiteral("/usr/local/bin/macbook-usuario"))
    {
    }
};

K_PLUGIN_CLASS_WITH_JSON(Usuario, "kcm_macbook_usuario.json")
#include "usuario.moc"
