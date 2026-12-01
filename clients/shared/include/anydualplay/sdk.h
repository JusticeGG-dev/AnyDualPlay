// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <QObject>
#include <QUrl>
#include <QImage>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QSslConfiguration>
#include <QElapsedTimer>
#include <QTimer>
#include <QProcess>
#include <QJsonObject>
#include <QJsonArray>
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
bool validGrantToken(const QByteArray &token);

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
    bool setH264Decoder(const QString &executable);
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
    int epoch=0, sequence=0, queuedInputs=0;
    bool inputPending=false;
    quint64 generation=0;
    QNetworkReply *stream=nullptr;
    Multipart parser;
    QString audioPreference;
    quint32 audioDevice=0;
    double audioOpenMs=0;
    int audioSamples=0,audioRate=0,audioChannels=0;
    QJsonArray audioArrivalMs;
    QString h264Executable;
    QProcess videoDecoder, audioDecoder;
    QTimer decodeDeadline;
    QByteArray decodedVideo, decodedAudio;
    bool h264Running = false, h264InputDone = false;
    int h264InputBytes = 0, decodersFinished = 0;
    double lastFrameMs = -1;
    QJsonArray h264FrameArrivalMs;
    quint32 peakAudioQueue = 0;
    qint64 audioCrossings = 0, audioSamplesMeasured = 0;
    qint16 priorAudioSample = 0;
    void startDecoders();
    void stopDecoders();
    void feedDecoders(const QByteArray &data);
    void receiveVideo();
    void receiveAudio(bool final = false);
    void decoderFinished(int code, QProcess::ExitStatus status);
    void publishFrame(const QImage &image);
    void prepareAudio();
    void flushInput();
    QElapsedTimer clock;
    QSize frameSize;
    int frames=0, chunks=0, acknowledgments=0;
    qint64 pcmBytes=0, playedBytes=0, droppedBytes=0;
    double firstFrameMs=-1, durationMs=0;
    QNetworkRequest request(QString path) const;
    void post(QString path, QJsonObject data, std::function<void(QJsonObject)> success);
    void fail(QString reason);
    void consume(const Part &part);
};
}
