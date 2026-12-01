// SPDX-License-Identifier: Apache-2.0
#include "anydualplay/sdk.h"
#define SDL_MAIN_HANDLED
#include <SDL.h>
#include <QBuffer>
#include <QImageReader>
#include <QJsonDocument>
#include <QSslCertificate>
#include <QNetworkProxy>
#include <QFileInfo>
#include <QSignalBlocker>
#include <QtEndian>
#include <QSslSocket>
#include <memory>
#include <stdexcept>
#include <cstring>

namespace adp {
static void invalid() { throw std::runtime_error("invalid bounded media envelope"); }
void Multipart::reset() { buffer.clear(); done=false; parts=0; }
QList<Part> Multipart::feed(const QByteArray &data) {
    if (done && !data.isEmpty()) invalid();
    if (buffer.size()+data.size()>1048576) invalid();
    buffer+=data;
    QList<Part> out;
    const QByteArray boundary="--adp-frame\r\n", end="--adp-frame--\r\n";
    while (!buffer.isEmpty()) {
        if (buffer.startsWith(end)) {
            buffer.remove(0,end.size()); if(!buffer.isEmpty()) invalid(); done=true; break;
        }
        if (end.startsWith(buffer) && buffer.size()<end.size()) break;
        if (buffer.size()<boundary.size()) break;
        if(!buffer.startsWith(boundary)) invalid();
        auto headerEnd=buffer.indexOf("\r\n\r\n");
        if(headerEnd<0) { if(buffer.size()>512) invalid(); break; }
        if(headerEnd>512) invalid();
        const auto headers=buffer.mid(boundary.size(),headerEnd-boundary.size()).split('\n');
        if(headers.size()!=2) invalid();
        const auto type=headers[0].trimmed(); const auto length=headers[1].trimmed();
        if(!length.startsWith("Content-Length: ")) invalid();
        auto digits=length.mid(16); if(digits.isEmpty()||digits.size()>6) invalid();
        for(char c:digits) if(c<'0'||c>'9') invalid();
        bool ok=false; auto size=digits.toInt(&ok);
        if(!ok||size<1||size>262144) invalid();
        if(type!="Content-Type: image/jpeg" && type!="Content-Type: audio/pcm" && type!="Content-Type: video/mp2t") invalid();
        const auto offset=headerEnd+4;
        if(buffer.size()<offset+size+2) break;
        if(buffer.mid(offset+size,2)!="\r\n"||++parts>240) invalid();
        out.append({type.mid(14),buffer.mid(offset,size)});
        buffer.remove(0,offset+size+2);
    }
    return out;
}
QImage decodeImage(const QByteArray &data) {
    if(data.isEmpty()||data.size()>262144) invalid();
    QBuffer source; source.setData(data);source.open(QIODevice::ReadOnly);
    QImageReader reader(&source,"JPEG");
    QImageReader::setAllocationLimit(16);
    const auto size = reader.size();
    if (size != QSize(320, 200) && size != QSize(640, 400)) invalid();
    auto image = reader.read();
    if (image.isNull() || image.size() != size) invalid();
    return image;
}
bool validEndpoint(const QUrl &u) {
    return u.isValid() && u.scheme()=="https" && u.host()=="127.0.0.1" && u.port()>0 &&
        (u.path().isEmpty()||u.path()=="/") && !u.hasQuery() && !u.hasFragment() && u.userInfo().isEmpty();
}
bool validGrantToken(const QByteArray &value) {
    if(value.size()<32||value.size()>128)return false;
    for(unsigned char c:value)if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return false;
    return true;
}
Client::Client(QObject *parent):QObject(parent) {
    network.setProxy(QNetworkProxy::NoProxy);
    SDL_SetMainReady();
    SDL_InitSubSystem(SDL_INIT_AUDIO);
    decodeDeadline.setSingleShot(true);
    connect(&decodeDeadline, &QTimer::timeout, this, [this] { fail("H.264 segment exceeded its time bound."); });
    connect(&videoDecoder, &QProcess::readyReadStandardOutput, this, &Client::receiveVideo);
    connect(&audioDecoder, &QProcess::readyReadStandardOutput, this, [this] { receiveAudio(); });
    for (auto *process : {&videoDecoder, &audioDecoder}) {
        process->setStandardErrorFile(QProcess::nullDevice());
        connect(process, QOverload<int, QProcess::ExitStatus>::of(&QProcess::finished),
                this, &Client::decoderFinished);
        connect(process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError) {
            if (h264Running) fail("Experimental media decoder failed.");
        });
    }
}
Client::~Client() { blockSignals(true);disconnectLocal();SDL_QuitSubSystem(SDL_INIT_AUDIO); }
bool Client::configure(const QUrl &endpoint,const QByteArray &certificate) {
    if(!token.isEmpty()||stream||!validEndpoint(endpoint)) return false;
    const auto certs=QSslCertificate::fromData(certificate);
    if(certs.size()!=1) return false;
    base=endpoint;tls=QSslConfiguration::defaultConfiguration();
    tls.setCaCertificates(certs);tls.setPeerVerifyMode(QSslSocket::VerifyPeer);
    tls.setProtocol(QSsl::TlsV1_3OrLater);return true;
}
QNetworkRequest Client::request(QString path) const {
    auto url=base;url.setPath(path);QNetworkRequest r(url);
    r.setSslConfiguration(tls);r.setTransferTimeout(8000);
    r.setAttribute(QNetworkRequest::RedirectPolicyAttribute,QNetworkRequest::ManualRedirectPolicy);
    if(!token.isEmpty()) {
        r.setRawHeader("Authorization","Bearer "+token);
        r.setRawHeader("X-Connection-Epoch",QByteArray::number(epoch));
    }
    return r;
}
void Client::post(QString path,QJsonObject data,std::function<void(QJsonObject)> success) {
    if(!validEndpoint(base)) { fail("Configure the loopback host and certificate first.");return; }
    auto r=request(path);r.setHeader(QNetworkRequest::ContentTypeHeader,"application/json");
    auto reply=network.post(r,QJsonDocument(data).toJson(QJsonDocument::Compact));
    reply->setReadBufferSize(4097);
    auto oversized = std::make_shared<bool>(false);
    connect(reply, &QNetworkReply::readyRead, reply, [reply, oversized] {
        if (reply->bytesAvailable() > 4096) {
            *oversized = true;
            reply->abort();
        }
    });
    const auto pendingGeneration=generation;
    connect(reply,&QNetworkReply::finished,this,[this,reply,success,pendingGeneration,path,oversized] {
        if(generation!=pendingGeneration) {reply->deleteLater();return;}
        auto bytes=reply->read(4097);
        const auto status = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        const auto error = reply->error();
        const bool ok = !*oversized && error == QNetworkReply::NoError && status == 200 && bytes.size() <= 4096;
        QJsonParseError parse;const auto document=QJsonDocument::fromJson(bytes,&parse);
        reply->deleteLater();
        if(!ok||parse.error!=QJsonParseError::NoError||!document.isObject()) {
            fail(QString("Host request %1 failed (HTTP %2, network error %3).").arg(path).arg(status).arg(int(error)));
            return;
        }
        success(document.object());
    });
}
void Client::pair(const QString &code) {
    if(code.isEmpty()||code.size()>128) { fail("Enter the current host approval code.");return; }
    post("/pair",{{"code",code}},[this](QJsonObject value) {
        auto candidate=value.value("token").toString().toLatin1();
        if(!validGrantToken(candidate)) { fail("Invalid host grant.");return; }
        token=candidate;reconnect();
    });
}
void Client::reconnect() {
    disconnectLocal();
    if(token.isEmpty()) { fail("Pair before connecting.");return; }
    post("/connect",{},[this](QJsonObject value) {
        int fresh=value.value("epoch").toInt();
        if(fresh<1) { fail("Invalid connection epoch.");return; }
        epoch=fresh;sequence=0;emit stateChanged("Connected — input remains session-bound");emit connected();
    });
}
void Client::sendSpace() {
    if (!authorized()) { fail("Input is off. Pair and connect first.");return; }
    if (queuedInputs >= 32) {
        emit stateChanged("Input queue is full. Wait for the host to catch up.");
        return;
    }
    queuedInputs++;
    flushInput();
}
void Client::flushInput() {
    if (!authorized() || inputPending || !queuedInputs) return;
    inputPending = true;
    queuedInputs--;
    post("/input", {{"sequence", ++sequence}}, [this](QJsonObject value) {
        const int count = value.value("events").toInt();
        if (count < 1) { fail("Host did not acknowledge routed input.");return; }
        inputPending = false;
        acknowledgments++;
        const auto inputGeneration = generation;
        emit inputAcknowledged(count);
        if (generation == inputGeneration) flushInput();
    });
}
void Client::publishFrame(const QImage &image) {
    frameSize = image.size();
    frames++;
    lastFrameMs = clock.nsecsElapsed() / 1e6;
    if (firstFrameMs < 0) firstFrameMs = lastFrameMs;
    if (h264Running) h264FrameArrivalMs.append(lastFrameMs);
    emit frameReady(image);
}
void Client::consume(const Part &part) {
    if(part.type=="image/jpeg") {
        publishFrame(decodeImage(part.data));
        return;
    }
    if(part.type!="audio/pcm"||part.data.size()%2||part.data.size()>19200) invalid();
    chunks++;pcmBytes+=part.data.size();if(audioArrivalMs.size()<120)audioArrivalMs.append(clock.nsecsElapsed()/1e6);
    if(!audioDevice) {droppedBytes+=part.data.size();return;}
    const auto queued=SDL_GetQueuedAudioSize(audioDevice);
    // MPEG-TS probe startup can deliver several decoded chunks together.
    // Keep an explicit profile-specific bound and retain the legacy behavior.
    const quint32 limit = h264Running ? 76800 : 38400;
    quint32 retained = queued;
    if (queued + quint32(part.data.size()) > limit) {
        droppedBytes += queued;
        SDL_ClearQueuedAudio(audioDevice);
        retained = 0;
    }
    if(SDL_QueueAudio(audioDevice,part.data.constData(),part.data.size())<0) invalid();
    peakAudioQueue = qMax(peakAudioQueue, retained + quint32(part.data.size()));
    playedBytes+=part.data.size();SDL_PauseAudioDevice(audioDevice,0);
}
void Client::prepareAudio() {
    if(audioDevice)return;
    QElapsedTimer timer;timer.start();
    SDL_AudioSpec wanted{},obtained{};wanted.freq=48000;wanted.format=AUDIO_S16LSB;wanted.channels=1;wanted.samples=1024;
    const auto name=audioPreference.toUtf8();
    audioDevice=SDL_OpenAudioDevice(name.isEmpty()?nullptr:name.constData(),0,&wanted,&obtained,0);
    audioOpenMs=timer.nsecsElapsed()/1e6;audioSamples=obtained.samples;audioRate=obtained.freq;audioChannels=obtained.channels;
    if(audioDevice)SDL_PauseAudioDevice(audioDevice,0);
    else emit stateChanged("Video active — selected audio output unavailable");
}
bool Client::setH264Decoder(const QString &executable) {
#if defined(Q_OS_LINUX)
    const QFileInfo file(executable);
    if (stream || h264Running || !file.isAbsolute() || !file.isFile() || !file.isExecutable()) return false;
    h264Executable = file.canonicalFilePath();
    return !h264Executable.isEmpty();
#else
    Q_UNUSED(executable);
    return false;
#endif
}

void Client::startDecoders() {
    h264InputBytes = decodersFinished = 0;
    h264Running = true;
    h264InputDone = false;
    decodeDeadline.start(15000);
    // Two bounded consumers of one muxed segment. Native libraries stay in the
    // external distribution tool and the subprocesses receive media via pipes.
    const QStringList input = {"-hide_banner", "-loglevel", "error", "-xerror", "-nostdin",
        "-max_alloc", "33554432", "-filter_threads", "1", "-threads", "1",
        "-protocol_whitelist", "pipe", "-format_whitelist", "mpegts",
        "-codec_whitelist", "h264,aac", "-probesize", "32768", "-analyzeduration", "200000",
        "-max_pixels", "921600", "-f", "mpegts", "-i", "pipe:0"};
    videoDecoder.start(h264Executable, input + QStringList{"-map", "0:v:0", "-an",
        "-vf", "scale=1280:720", "-pix_fmt", "rgb24", "-threads", "1", "-fps_mode", "passthrough",
        "-c:v", "rawvideo", "-f", "rawvideo", "pipe:1"});
    audioDecoder.start(h264Executable, input + QStringList{"-map", "0:a:0", "-vn",
        "-ac", "1", "-ar", "48000", "-f", "s16le", "pipe:1"});
}

void Client::stopDecoders() {
    if (!h264Running) return;
    h264Running = h264InputDone = false;
    decodeDeadline.stop();
    for (auto *process : {&videoDecoder, &audioDecoder}) {
        const QSignalBlocker quiet(process);
        if (process->state() != QProcess::NotRunning) {
            process->kill();
            process->waitForFinished(1000);
        }
        process->readAllStandardOutput();
    }
    decodedVideo.clear();
    decodedAudio.clear();
}

void Client::feedDecoders(const QByteArray &data) {
    if (!h264Running || h264InputDone || data.size() % 188 || data.size() > 188 * 128 ||
        (h264InputBytes += data.size()) > 4 * 1024 * 1024) invalid();
    for (auto *process : {&videoDecoder, &audioDecoder}) {
        if (process->bytesToWrite() + data.size() > 512 * 1024 ||
            process->write(data) != data.size()) invalid();
    }
}

void Client::receiveVideo() {
    constexpr int stride = 1280 * 3;
    constexpr int frameBytes = stride * 720;
    decodedVideo += videoDecoder.readAllStandardOutput();
    if (!h264Running) return;
    if (decodedVideo.size() > 4 * frameBytes) {
        fail("Decoded video exceeded its queue bound.");
        return;
    }
    while (h264Running && decodedVideo.size() >= frameBytes) {
        if (frames >= 240) { fail("Decoded video exceeded its frame bound."); return; }
        auto image = QImage(reinterpret_cast<const uchar *>(decodedVideo.constData()),
                            1280, 720, stride, QImage::Format_RGB888).copy();
        decodedVideo.remove(0, frameBytes);
        if (image.isNull()) { fail("Decoded video allocation failed."); return; }
        publishFrame(image);
    }
}

void Client::receiveAudio(bool final) {
    decodedAudio += audioDecoder.readAllStandardOutput();
    if (!h264Running) return;
    if (decodedAudio.size() > 76800) {
        fail("Decoded audio exceeded its queue bound.");
        return;
    }
    try {
        while (decodedAudio.size() >= 4800 || (final && !decodedAudio.isEmpty())) {
            const auto part = decodedAudio.left(4800);
            decodedAudio.remove(0, part.size());
            if (part.size() % 2 || pcmBytes + part.size() > 8 * 96000) invalid();
            for (qsizetype i = 0; i < part.size(); i += 2) {
                const auto sample = qFromLittleEndian<qint16>(part.constData() + i);
                if (priorAudioSample < 0 && sample >= 0) audioCrossings++;
                priorAudioSample = sample;
                audioSamplesMeasured++;
            }
            consume({"audio/pcm", part});
        }
    } catch (const std::exception &) {
        fail("Invalid decoded audio rejected.");
    }
}

void Client::decoderFinished(int code, QProcess::ExitStatus status) {
    if (!h264Running) return;
    if (!h264InputDone || code || status != QProcess::NormalExit) {
        fail("Incomplete experimental media decode.");
        return;
    }
    if (++decodersFinished != 2) return;
    receiveVideo();
    receiveAudio(true);
    if (!h264Running) return;
    if (!decodedVideo.isEmpty() || frames < 1 || pcmBytes < 9600) {
        fail("Experimental segment lacks complete video and audio.");
        return;
    }
    stopDecoders();
    durationMs = clock.nsecsElapsed() / 1e6;
    emit streamEnded();
}

void Client::startStream() {
    if(!authorized()||stream||h264Running) return;
    parser.reset();frameSize = {};clock.start();audioArrivalMs=QJsonArray();frames=chunks=0;pcmBytes=playedBytes=droppedBytes=0;firstFrameMs=lastFrameMs=-1;durationMs=0;
    audioCrossings=audioSamplesMeasured=0;priorAudioSample=0;
    h264FrameArrivalMs = QJsonArray();peakAudioQueue = 0;
    // Device negotiation can block: complete it before media starts arriving.
    const auto streamGeneration=generation;
    prepareAudio();
    if(generation!=streamGeneration || stream) return;
    const bool h264 = !h264Executable.isEmpty();
    if (h264) startDecoders();
    if (generation != streamGeneration) return;
    stream=network.get(request(h264 ? "/avstream-h264" : "/avstream"));stream->setReadBufferSize(524288);
    auto reply=stream;
    const auto drain = [this, reply, streamGeneration, h264] {
        if (stream != reply || !reply->bytesAvailable()) return;
        if(reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt()!=200) return;
        try {
            const auto parts=parser.feed(reply->read(524288));
            for(const auto &part:parts) {
                // frameReady is synchronous and consumers may disconnect inside it.
                if(generation!=streamGeneration || stream!=reply) return;
                if (h264) {
                    if (part.type != "video/mp2t") invalid();
                    feedDecoders(part.data);
                } else {
                    consume(part);
                }
            }
        }
        catch(const std::exception &) { fail("Invalid media rejected."); }
    };
    connect(reply, &QNetworkReply::readyRead, this, drain);
    connect(reply, &QNetworkReply::finished, this, [this, reply, drain, h264] {
        drain();
        if (stream != reply) { reply->deleteLater();return; }
        stream = nullptr;
        const auto status = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        const auto error = reply->error();
        const bool ok = status == 200 && error == QNetworkReply::NoError && parser.ended() && (h264 ? h264InputBytes > 0 : frames > 0);
        reply->deleteLater();
        if (!ok) {
            fail(QString("Incomplete media segment (HTTP %1, network error %2, %3 frames, %4 audio chunks).")
                     .arg(status).arg(int(error)).arg(frames).arg(chunks));
            return;
        }
        if (h264) {
            h264InputDone = true;
            videoDecoder.closeWriteChannel();
            audioDecoder.closeWriteChannel();
            return;
        }
        durationMs=clock.nsecsElapsed()/1e6;emit streamEnded();
    });
}
void Client::forget() { disconnectLocal();token.clear(); }
void Client::disconnectLocal() {
    generation++;
    stopDecoders();
    queuedInputs = 0;
    inputPending = false;
    if(stream) {auto reply=stream;stream=nullptr;reply->abort();reply->deleteLater();}
    if(audioDevice) {SDL_CloseAudioDevice(audioDevice);audioDevice=0;}
    epoch=0;emit stateChanged("Disconnected — input off");
}
void Client::revoke() {
    if(!authorized()) {fail("Connect before ending host access.");return;}
    post("/revoke",{},[this](QJsonObject value) {
        if (!value.value("revoked").toBool()) { fail("Host did not confirm revocation.");return; }
        disconnectLocal();token.clear();emit revoked();
    });
}
void Client::fail(QString reason) { disconnectLocal();emit failed(reason); }
QJsonObject Client::metrics() const {
    return {{"video_frames",frames},{"video_width",frameSize.width()},{"video_height",frameSize.height()},{"audio_chunks",chunks},{"received_pcm_bytes",double(pcmBytes)},
            {"queued_audio_bytes",double(playedBytes)},{"dropped_audio_bytes",double(droppedBytes)},
            {"input_acknowledgments",acknowledgments},{"first_decoded_frame_ms",firstFrameMs},{"stream_duration_ms",durationMs},{"observed_video_fps",durationMs>0?frames*1000/durationMs:0},
            {"decoder_frame_span_fps",lastFrameMs>firstFrameMs?(frames-1)*1000/(lastFrameMs-firstFrameMs):0},
            {"decoded_frame_arrival_ms",h264FrameArrivalMs},{"peak_audio_queue_bytes",int(peakAudioQueue)},
            {"experimental_h264",!h264Executable.isEmpty()},{"encoded_segment_bytes",h264InputBytes},
            {"decoded_tone_hz",audioSamplesMeasured?double(audioCrossings)*48000/audioSamplesMeasured:0},
            {"audio_arrival_ms",audioArrivalMs},{"audio_sample_frames",audioSamples},{"audio_rate",audioRate},{"audio_channels",audioChannels},{"audio_status",audioDevice?int(SDL_GetAudioDeviceStatus(audioDevice)):0},{"audio_device_open_ms",audioOpenMs},{"audio_backend","SDL2"},{"audio_driver",QString::fromUtf8(SDL_GetCurrentAudioDriver()?SDL_GetCurrentAudioDriver():"none")},{"audio_processed_us",audioDevice?double(qMax<qint64>(0,playedBytes-droppedBytes-SDL_GetQueuedAudioSize(audioDevice)))*1e6/96000:0},
            {"pending_audio_bytes",audioDevice?double(SDL_GetQueuedAudioSize(audioDevice)):0},{"physical_playback_validated",false}};
}
}
