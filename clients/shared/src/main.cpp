// SPDX-License-Identifier: Apache-2.0
#include "anydualplay/window.h"
#include <QApplication>
#include <QJsonDocument>
#include <QFile>
#include <QTimer>
#include <QTextStream>
#include <QDir>
#include <memory>
#include <QMessageBox>
#include <QAbstractButton>

int main(int argc,char **argv) {
    QApplication app(argc,argv);app.setApplicationName("AnyDualPlay");
    const auto args=app.arguments();Window window(args.contains("--tv"));window.show();
    if(args.contains("--self-test")) {
        QTimer::singleShot(100,&window,[&]{const bool navigation=window.virtualControllerTest();
            QTextStream(stdout)<<QJsonDocument(QJsonObject{{"widget_created",true},{"sdl_virtual_controller_navigation",navigation},{"physical_controller_validated",false}}).toJson(QJsonDocument::Compact)<<Qt::endl;
            app.exit(navigation?0:2);});
    }
    if(args.contains("--config-stdin")) {
        QFile input;input.open(stdin,QIODevice::ReadOnly);auto bytes=input.read(65537);
        QJsonParseError error;auto doc=QJsonDocument::fromJson(bytes,&error);
        if(bytes.size()>65536||error.error!=QJsonParseError::NoError||!doc.isObject())return 2;
        auto config=doc.object();window.setContinuous(false);window.configure(config);
        auto evidence=config["evidence"].toString();
        QObject::connect(&window.sdk,&adp::Client::connected,&window,[&]{QTimer::singleShot(150,&window.sdk,&adp::Client::sendSpace);});
        auto audit=std::make_shared<QJsonObject>();auto round=std::make_shared<int>(0);
        QObject::connect(&window.sdk,&adp::Client::streamEnded,&window,[&,evidence,audit,round]{QTimer::singleShot(250,&window,[&,evidence,audit,round]{
            if((*round)++==0) {
                *audit=window.sdk.metrics();(*audit)["widget_rendered"]=true;(*audit)["tv_mode"]=args.contains("--tv");
                window.grab().save(evidence+".png");
                (*audit)["sdl_virtual_controller_navigation"]=window.virtualControllerTest();
                (*audit)["input_off_after_disconnect"]=!window.sdk.authorized();
                window.reconnectButton->click();
            } else {
                (*audit)["reconnected_input_acknowledgments"]=window.sdk.metrics()["input_acknowledgments"];
                QTimer::singleShot(50,&window,[]{if(auto dialog=qobject_cast<QMessageBox*>(QApplication::activeModalWidget()))dialog->button(QMessageBox::Cancel)->click();});
                window.revokeButton->click();(*audit)["cancel_preserved_access"]=window.sdk.authorized();
                QTimer::singleShot(50,&window,[]{if(auto dialog=qobject_cast<QMessageBox*>(QApplication::activeModalWidget()))dialog->button(QMessageBox::Yes)->click();});
                window.revokeButton->click();
            }
        });});
        QObject::connect(&window.sdk,&adp::Client::revoked,&window,[&,evidence,audit]{
            (*audit)["host_revocation_acknowledged"]=true;(*audit)["input_off_after_revoke"]=!window.sdk.authorized();
            QFile output(evidence+".json");if(!output.open(QIODevice::WriteOnly)){app.exit(3);return;}
            output.write(QJsonDocument(*audit).toJson());
            app.exit((*audit)["video_frames"].toInt()>0 && (*audit)["reconnected_input_acknowledgments"].toInt()>=2?0:4);
        });
        QObject::connect(&window.sdk,&adp::Client::failed,&window,[&](QString){app.exit(5);});
        QTimer::singleShot(0,window.pairButton,&QPushButton::click);
        QTimer::singleShot(15000,&app,[&]{app.exit(6);});
    }
    return app.exec();
}
