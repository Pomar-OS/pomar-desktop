// Módulo "Aparência" das Configurações (projeto MacBook A1286).
// Toda a lógica fica em /usr/local/bin/macbook-aparencia; aqui só a interface.
#include <KPluginFactory>
#include <KQuickAddons/ConfigModule>
#include <QDir>
#include <QFile>
#include <QProcess>
#include <QTimer>

class Aparencia : public KQuickAddons::ConfigModule
{
    Q_OBJECT
    Q_PROPERTY(QString modo READ modo NOTIFY estadoMudou)
    Q_PROPERTY(QString efeitos READ efeitos NOTIFY estadoMudou)
    Q_PROPERTY(bool ocupado READ ocupado NOTIFY ocupadoMudou)
public:
    Aparencia(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : KQuickAddons::ConfigModule(parent, data, args)
    {
        setButtons(KQuickAddons::ConfigModule::NoAdditionalButton);
        // Acompanha a troca pelo arquivo que macbook-aparencia mantém enquanto trabalha
        m_timer.setInterval(400);
        connect(&m_timer, &QTimer::timeout, this, [this] {
            const QString f = qEnvironmentVariable("XDG_RUNTIME_DIR", QStringLiteral("/tmp")) + QStringLiteral("/macbook-aparencia.ocupado");
            ++m_espera;
            if ((m_espera > 3 && !QFile::exists(f)) || m_espera > 100) {
                m_timer.stop();
                m_ocupado = false; Q_EMIT ocupadoMudou(); Q_EMIT estadoMudou();
            }
        });
    }
    QString modo() const { return ler(QStringLiteral(".config/macbook-aparencia"), QStringLiteral("claro")); }
    QString efeitos() const { return ler(QStringLiteral(".config/macbook-efeitos"), QStringLiteral("medio")); }
    bool ocupado() const { return m_ocupado; }

    Q_INVOKABLE void executar(const QStringList &args)
    {
        if (m_ocupado) return;
        // Processo independente: fechar as Configurações no meio não pode interromper a troca
        // (um QProcess filho seria morto e deixaria metade do sistema claro e metade escuro).
        if (!QProcess::startDetached(QStringLiteral("/usr/local/bin/macbook-aparencia"), args)) return;
        m_ocupado = true; Q_EMIT ocupadoMudou();
        m_espera = 0;
        m_timer.start();
    }
    // Abre outro módulo das Configurações (o "Plano de Fundo")
    Q_INVOKABLE void abrirModulo(const QString &modulo)
    {
        QProcess::startDetached(QStringLiteral("systemsettings"), {modulo});
    }
Q_SIGNALS:
    void estadoMudou();
    void ocupadoMudou();
private:
    static QString ler(const QString &rel, const QString &padrao)
    {
        QFile f(QDir::homePath() + QLatin1Char('/') + rel);
        if (!f.open(QIODevice::ReadOnly)) return padrao;
        const QString s = QString::fromUtf8(f.readAll()).trimmed();
        return s.isEmpty() ? padrao : s;
    }
    bool m_ocupado = false;
    int m_espera = 0;
    QTimer m_timer;
};

K_PLUGIN_CLASS_WITH_JSON(Aparencia, "kcm_macbook_aparencia.json")
#include "aparencia.moc"
