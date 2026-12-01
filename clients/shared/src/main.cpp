// SPDX-License-Identifier: Apache-2.0
#include "anydualplay/window.h"
#include <QApplication>
#include <QJsonDocument>
#include <QFile>
#include <QCryptographicHash>
#include <QSet>
#include <QTimer>
#include <QTextStream>
#include <QMessageBox>
#include <QAbstractButton>

int main(int argc,char **argv) {
    QApplication app(argc,argv);app.setApplicationName("AnyDualPlay");
    const auto args=app.arguments();Window window(args.contains("--tv"));window.show();
    const auto decoderOption = args.indexOf("--h264-ffmpeg");
    if (decoderOption >= 0 &&
        (decoderOption + 1 >= args.size() || !window.sdk.setH264Decoder(args.at(decoderOption + 1)))) return 2;
    if(args.contains("--self-test")) {
        QTimer::singleShot(100,&window,[&]{const bool navigation=window.virtualControllerTest();
            QTextStream(stdout)<<QJsonDocument(QJsonObject{{"widget_created",true},{"sdl_virtual_controller_navigation",navigation},{"physical_controller_validated",false}}).toJson(QJsonDocument::Compact)<<Qt::endl;
            app.exit(navigation?0:2);});
    }
    struct {
        int round = 0;
        int inputsAcknowledged = 0;
        bool segmentEnded = false;
        QJsonObject metrics;
        QSet<QByteArray> observedFrames;
    } audit;
    if(args.contains("--config-stdin")) {
        QFile input;input.open(stdin,QIODevice::ReadOnly);auto bytes=input.read(65537);
        QJsonParseError error;auto doc=QJsonDocument::fromJson(bytes,&error);
        if(bytes.size()>65536||error.error!=QJsonParseError::NoError||!doc.isObject())return 2;
        auto config=doc.object();window.setContinuous(false);window.configure(config);
        const auto evidence = config["evidence"].toString();
        if (decoderOption >= 0) {
            QObject::connect(&window.sdk, &adp::Client::frameReady, &window, [&](const QImage &image) {
                if (audit.round || audit.observedFrames.size() >= 240) return;
                const auto sample = image.scaled(128, 72).convertToFormat(QImage::Format_RGB888);
                audit.observedFrames.insert(QCryptographicHash::hash(
                    QByteArray(reinterpret_cast<const char *>(sample.constBits()), sample.sizeInBytes()),
                    QCryptographicHash::Sha256));
            });
        }
        auto ready = [&, evidence] {
            if (audit.inputsAcknowledged != 2 || !audit.segmentEnded)
                return;
            audit.segmentEnded = false;
            const int round = audit.round++;
            QTimer::singleShot(250, &window, [&, round, evidence] {
                if (round == 0) {
                    audit.metrics = window.sdk.metrics();
                    if (decoderOption >= 0) audit.metrics["distinct_decoded_frames"] = audit.observedFrames.size();
                    audit.metrics["widget_rendered"] = window.isVisible() && window.grab().save(evidence + ".png");
                    audit.metrics["tv_mode"] = args.contains("--tv");
                    audit.metrics["sdl_virtual_controller_navigation"] = window.virtualControllerTest();
                    if (window.sdk.authorized())
                        window.disconnectButton->click();
                    audit.metrics["input_off_after_disconnect"] = !window.sdk.authorized();
                    window.reconnectButton->click();
                    return;
                }
                audit.metrics["reconnected_input_acknowledgments"] = window.sdk.metrics()["input_acknowledgments"];
                QTimer::singleShot(50, &window, [] {
                    if (auto dialog = qobject_cast<QMessageBox *>(QApplication::activeModalWidget()))
                        dialog->button(QMessageBox::Cancel)->click();
                });
                window.revokeButton->click();
                audit.metrics["cancel_preserved_access"] = window.sdk.authorized();
                QTimer::singleShot(50, &window, [] {
                    if (auto dialog = qobject_cast<QMessageBox *>(QApplication::activeModalWidget()))
                        dialog->button(QMessageBox::Yes)->click();
                });
                window.revokeButton->click();
            });
        };
        QObject::connect(&window.sdk, &adp::Client::connected, &window, [&] {
            audit.inputsAcknowledged = 0;
            QTimer::singleShot(0, &window.sdk, [&] {
                window.sdk.sendSpace();
                window.sdk.sendSpace();
            });
        });
        QObject::connect(&window.sdk, &adp::Client::inputAcknowledged, &window, [&, ready] {
            audit.inputsAcknowledged++;
            ready();
        });
        QObject::connect(&window.sdk, &adp::Client::streamEnded, &window, [&, ready] {
            audit.segmentEnded = true;
            ready();
        });
        QObject::connect(&window.sdk, &adp::Client::revoked, &window, [&, evidence] {
            audit.metrics["host_revocation_acknowledged"] = true;
            audit.metrics["input_off_after_revoke"] = !window.sdk.authorized();
            QFile output(evidence + ".json");
            const auto bytes = QJsonDocument(audit.metrics).toJson();
            if (!output.open(QIODevice::WriteOnly) || output.write(bytes) != bytes.size() || !output.flush()) {
                app.exit(3);
                return;
            }
            const bool passed = audit.metrics["video_frames"].toInt() > 0 &&
                audit.metrics["reconnected_input_acknowledgments"].toInt() == 4 &&
                audit.metrics["widget_rendered"].toBool() && audit.metrics["sdl_virtual_controller_navigation"].toBool() &&
                audit.metrics["input_off_after_disconnect"].toBool() && audit.metrics["input_off_after_revoke"].toBool() &&
                audit.metrics["cancel_preserved_access"].toBool();
            app.exit(passed ? 0 : 4);
        });
        QObject::connect(&window.sdk, &adp::Client::failed, &window, [&](const QString &reason) {
            QTextStream(stderr) << reason << Qt::endl;
            app.exit(5);
        });
        QTimer::singleShot(0,window.pairButton,&QPushButton::click);
        QTimer::singleShot(decoderOption >= 0 ? 40000 : 15000,&app,[&]{app.exit(6);});
    }
    return app.exec();
}
