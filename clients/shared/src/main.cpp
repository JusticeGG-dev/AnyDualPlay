// SPDX-License-Identifier: Apache-2.0
#include "anydualplay/window.h"
#include <QApplication>
#include <QJsonDocument>
#include <QFile>
#include <QTimer>
#include <QTextStream>
#include <QDir>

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
        auto config=doc.object();window.configure(config);
        auto evidence=config["evidence"].toString();
        QObject::connect(&window.sdk,&adp::Client::connected,&window,[&]{QTimer::singleShot(150,&window.sdk,&adp::Client::sendSpace);});
        QObject::connect(&window.sdk,&adp::Client::streamEnded,&window,[&,evidence]{QTimer::singleShot(250,&window,[&,evidence]{
            auto metrics=window.sdk.metrics();metrics["widget_rendered"]=true;metrics["tv_mode"]=args.contains("--tv");
            metrics["sdl_virtual_controller_navigation"]=window.virtualControllerTest();
            QFile output(evidence+".json");if(!output.open(QIODevice::WriteOnly)){app.exit(3);return;}
            output.write(QJsonDocument(metrics).toJson());window.grab().save(evidence+".png");
            app.exit(metrics["video_frames"].toInt()>0 && metrics["input_acknowledgments"].toInt()>0?0:4);
        });});
        QObject::connect(&window.sdk,&adp::Client::failed,&window,[&](QString){app.exit(5);});
        QTimer::singleShot(0,window.pairButton,&QPushButton::click);
        QTimer::singleShot(15000,&app,[&]{app.exit(6);});
    }
    return app.exec();
}
