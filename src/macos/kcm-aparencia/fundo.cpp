// Módulo "Plano de Fundo" das Configurações (projeto MacBook A1286).
// Toda a lógica fica em /usr/local/bin/macbook-fundo (que também roda como serviço); aqui só a interface.
#include <KPluginFactory>
#include <KQuickAddons/ConfigModule>
#include <QJsonDocument>
#include <QProcess>
#include <QTimer>
#include <QVariantMap>

static const QString PROGRAMA = QStringLiteral("/usr/local/bin/macbook-fundo");

class Fundo : public KQuickAddons::ConfigModule
{
    Q_OBJECT
    Q_PROPERTY(QVariantMap estado READ estado NOTIFY estadoMudou)
    Q_PROPERTY(QVariantMap catalogo READ catalogo NOTIFY catalogoMudou)
    Q_PROPERTY(bool ocupado READ ocupado NOTIFY ocupadoMudou)
public:
    Fundo(QObject *parent, const KPluginMetaData &data, const QVariantList &args)
        : KQuickAddons::ConfigModule(parent, data, args)
    {
        setButtons(KQuickAddons::ConfigModule::NoAdditionalButton);
        m_estado = ler({QStringLiteral("estado"), QStringLiteral("--json")});
        m_catalogo = ler({QStringLiteral("listar"), QStringLiteral("--json")});
    }
    QVariantMap estado() const { return m_estado; }
    QVariantMap catalogo() const { return m_catalogo; }
    bool ocupado() const { return m_ocupado; }

    // Aplica sem travar a tela; o resultado volta pelo estado. O processo é próprio (QProcess filho do módulo),
    // mas termina em menos de um segundo; fechar os Ajustes no meio não deixa nada pela metade (o serviço refaz).
    Q_INVOKABLE void executar(const QStringList &args, bool recatalogar = false)
    {
        auto *p = new QProcess(this);
        m_ocupado = true; Q_EMIT ocupadoMudou();
        connect(p, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this, [this, p, recatalogar](int codigo, QProcess::ExitStatus) {
            if (codigo != 0)
                Q_EMIT erro(QString::fromUtf8(p->readAllStandardError()).trimmed().remove(QStringLiteral("macbook-fundo: ")));
            p->deleteLater();
            recarregar(recatalogar);
            m_ocupado = false; Q_EMIT ocupadoMudou();
        });
        p->start(PROGRAMA, args);
    }
    Q_INVOKABLE void recarregar(bool recatalogar = false)
    {
        m_estado = ler({QStringLiteral("estado"), QStringLiteral("--json")});
        Q_EMIT estadoMudou();
        if (recatalogar) {
            m_catalogo = ler({QStringLiteral("listar"), QStringLiteral("--json")});
            Q_EMIT catalogoMudou();
        }
    }
    Q_INVOKABLE QString urlParaCaminho(const QUrl &u) const { return u.toLocalFile(); }
Q_SIGNALS:
    void estadoMudou();
    void catalogoMudou();
    void ocupadoMudou();
    void erro(const QString &texto);
private:
    static QVariantMap ler(const QStringList &args)
    {
        QProcess p;
        p.start(PROGRAMA, args);
        p.waitForFinished(15000);
        return QJsonDocument::fromJson(p.readAllStandardOutput()).toVariant().toMap();
    }
    QVariantMap m_estado, m_catalogo;
    bool m_ocupado = false;
};

K_PLUGIN_CLASS_WITH_JSON(Fundo, "kcm_macbook_fundo.json")
#include "fundo.moc"
