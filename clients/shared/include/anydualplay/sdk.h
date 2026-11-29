// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <QObject>
#include <QUrl>
#include <QImage>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QSslConfiguration>
#include <QAudioSink>
#include <QElapsedTimer>
#include <QTimer>
#include <QJsonObject>
#include <functional>

namespace adp {
struct Part { QByteArray type; QByteArray data; };
class Multipart {
public:
    QList<Part> feed(const QByteArray &data);
    void reset();
    bool ended() const { return done; }
private:
    QByteArray buffer;
    bool done = false;
    int parts = 0;
};
QImage decodeImage(const QByteArray &data);
bool validEndpoint(const QUrl &url);

class Client : public QObject {
    Q_OBJECT
public:
    explicit Client(QObject *parent=nullptr);
    ~Client() override;
    bool configure(const QUrl &endpoint, const QByteArray &certificate);
    void pair(const QString &code);
    void setAudioOutput(QString description) { audioPreference=description; }
    void reconnect();
    void startStream();
    void sendSpace();
    void disconnectLocal();
    void forget();
    void revoke();
    bool authorized() const { return !token.isEmpty() && epoch > 0; }
    QJsonObject metrics() const;
signals:
    void stateChanged(QString state);
    void frameReady(QImage image);
    void connected();
    void streamEnded();
    void revoked();
    void inputAcknowledged(int count);
    void failed(QString reason);
private:
    QNetworkAccessManager network;
    QUrl base;
    QSslConfiguration tls;
    QByteArray token;
    int epoch=0, sequence=0;
    quint64 generation=0;
    QNetworkReply *stream=nullptr;
    Multipart parser;
    QString audioPreference;
    QAudioSink *audio=nullptr;
    QIODevice *audioOut=nullptr;
    QTimer audioTimer;
    QByteArray pendingAudio;
    void pumpAudio();
    QElapsedTimer clock;
    int frames=0, chunks=0, acknowledgments=0;
    qint64 pcmBytes=0, playedBytes=0, droppedBytes=0;
    double firstFrameMs=-1, durationMs=0;
    QNetworkRequest request(QString path) const;
    void post(QString path, QJsonObject data, std::function<void(QJsonObject)> success);
    void fail(QString reason);
    void consume(const Part &part);
};
}
