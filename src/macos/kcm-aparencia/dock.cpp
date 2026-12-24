// Módulo "Mesa e Dock" das Configurações (projeto MacBook A1286).
// A lógica fica em /usr/local/bin/macbook-dock; aqui só a interface.
#include <KPluginFactory>
#include <KQuickAddons/ConfigModule>
#include <QProcess>
#include <QVariantMap>

class Dock : public KQuickAddons::ConfigModule
{
    Q_OBJECT
    Q_PROPERTY(QVariantMap estado READ estado NOTIFY estadoMudou)
public:
    Dock(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : KQuickAddons::ConfigModule(parent, data, args)
    {
        setButtons(KQuickAddons::ConfigModule::NoAdditionalButton);
    }
    QVariantMap estado() const
    {
        QProcess p;
        p.start(QStringLiteral("/usr/local/bin/macbook-dock"), {QStringLiteral("estado")});
        p.waitForFinished(5000);
        QVariantMap m;
        for (const QString &l : QString::fromUtf8(p.readAllStandardOutput()).split(QLatin1Char('\n'), Qt::SkipEmptyParts)) {
            const int i = l.indexOf(QLatin1Char('='));
            if (i > 0) m.insert(l.left(i), l.mid(i + 1));
        }
        return m;
    }
    // Rápido (gsettings): espera terminar para a tela já mostrar o valor novo
    Q_INVOKABLE void definir(const QString &chave, const QString &valor)
    {
        QProcess::execute(QStringLiteral("/usr/local/bin/macbook-dock"), {chave, valor});
        Q_EMIT estadoMudou();
    }
    Q_INVOKABLE void padrao()
    {
        QProcess::startDetached(QStringLiteral("/usr/local/bin/macbook-dock"), {QStringLiteral("padrao")});
    }
    // Mesa e Dock ▸ Cantos Ativos… (módulo kcm_macbook_cantos, pacote ajustes/)
    Q_INVOKABLE void abrirCantos()
    {
        QProcess::startDetached(QStringLiteral("systemsettings"), {QStringLiteral("kcm_macbook_cantos")});
    }
Q_SIGNALS:
    void estadoMudou();
};

K_PLUGIN_CLASS_WITH_JSON(Dock, "kcm_macbook_dock.json")
#include "dock.moc"
