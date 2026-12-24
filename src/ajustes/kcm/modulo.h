// Base dos módulos extras dos Ajustes (Cantos Ativos, Night Shift, Barra de Menus, Usuário). Pomar OS.
// Toda a lógica fica num programa de linha de comando (macbook-cantos, macbook-night-shift…); aqui só a ponte:
// o estado vem de "PROGRAMA estado --json" e as mudanças são "PROGRAMA args…", sem travar a tela.
#pragma once
#include <KQuickAddons/ConfigModule>
#include <QDir>
#include <QGuiApplication>
#include <QJsonDocument>
#include <QProcess>
#include <QRegularExpression>
#include <QStandardPaths>
#include <QUrl>
#include <QVariantMap>

class ModuloPomar : public KQuickAddons::ConfigModule
{
    Q_OBJECT
    Q_PROPERTY(QVariantMap estado READ estado NOTIFY estadoMudou)
    Q_PROPERTY(bool ocupado READ ocupado NOTIFY ocupadoMudou)
public:
    ModuloPomar(QObject *parent, const KPluginMetaData &data, const QVariantList &args, const QString &programa)
        : KQuickAddons::ConfigModule(parent, data, args), m_programa(programa)
    {
        setButtons(KQuickAddons::ConfigModule::NoAdditionalButton);
        m_estado = ler();
    }
    QVariantMap estado() const { return m_estado; }
    bool ocupado() const { return m_ocupado > 0; }

    // Roda "PROGRAMA args…" em segundo plano; ao terminar relê o estado (e avisa o erro, se houver).
    Q_INVOKABLE void executar(const QStringList &args)
    {
        auto *p = new QProcess(this);
        m_ocupado++; Q_EMIT ocupadoMudou();
        connect(p, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this, [this, p](int codigo, QProcess::ExitStatus) {
            if (codigo != 0) {
                QString t = QString::fromUtf8(p->readAllStandardError()).trimmed();
                t.remove(QRegularExpression(QStringLiteral("^[a-z-]+: ")));
                Q_EMIT erro(t.isEmpty() ? QStringLiteral("Não foi possível aplicar.") : t);
            }
            p->deleteLater();
            recarregar();
            m_ocupado--; Q_EMIT ocupadoMudou();
        });
        p->start(m_programa, args);
    }
    // Sem esperar nem reler (prévias enquanto um controle é arrastado)
    Q_INVOKABLE void soltar(const QStringList &args) { QProcess::startDetached(m_programa, args); }
    Q_INVOKABLE void recarregar() { m_estado = ler(); Q_EMIT estadoMudou(); }
    Q_INVOKABLE QString urlParaCaminho(const QUrl &u) const { return u.toLocalFile(); }
    // Abre outro módulo dos Ajustes na mesma janela (ex.: Mesa e Dock → Cantos Ativos)
    Q_INVOKABLE void abrirModulo(const QString &id) { QProcess::startDetached(QStringLiteral("systemsettings"), {id}); }
    // Teclas modificadoras seguradas agora, lidas do X11 (os menus não recebem as teclas enquanto estão abertos)
    Q_INVOKABLE int modificadores() const { return int(QGuiApplication::queryKeyboardModifiers()); }
    Q_INVOKABLE QString pastaTemporaria() const
    {
        const QString d = QStandardPaths::writableLocation(QStandardPaths::CacheLocation) + QStringLiteral("/pomar-ajustes");
        QDir().mkpath(d);
        return d;
    }

Q_SIGNALS:
    void estadoMudou();
    void ocupadoMudou();
    void erro(const QString &texto);

private:
    QVariantMap ler() const
    {
        QProcess p;
        p.start(m_programa, {QStringLiteral("estado"), QStringLiteral("--json")});
        p.waitForFinished(10000);
        return QJsonDocument::fromJson(p.readAllStandardOutput()).toVariant().toMap();
    }
    QString m_programa;
    QVariantMap m_estado;
    int m_ocupado = 0;
};
