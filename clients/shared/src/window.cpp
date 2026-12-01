// SPDX-License-Identifier: Apache-2.0
#include "anydualplay/window.h"
#include <QApplication>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QFile>
#include <QJsonDocument>
#include <QKeyEvent>
#include <QFileDialog>
#include <QPixmap>
#include <QElapsedTimer>
#include <QThread>
#include <QIcon>
#include <QMessageBox>

Window::Window(bool tv) {
    setWindowTitle("AnyDualPlay — Research / pre-alpha");resize(tv?1000:880,tv?760:680);
    QFile tokens(":/brand/tokens.json");tokens.open(QIODevice::ReadOnly);
    auto colors=QJsonDocument::fromJson(tokens.readAll()).object().value("colors").toObject();
    setStyleSheet(QString("QWidget{background:%1;color:#F4F7FB;font-size:%6px;} QLineEdit{background:%2;border:1px solid #B1C1D8;padding:8px;border-radius:8px;} QPushButton{background:%2;border:2px solid transparent;padding:10px;border-radius:12px;min-height:28px;} QPushButton:focus{border:3px solid %3;} QPushButton:disabled{color:#526075;} QPushButton#pair{background:%4;} QLabel#screen{background:#060B13;border:1px solid %5;}").arg(colors["night"].toString(),colors["nightSurface"].toString(),colors["cyan"].toString(),colors["blue"].toString(),colors["violet"].toString()).arg(tv?20:16));
    setWindowIcon(QIcon(":/brand/icon-discord-512.png"));
    auto layout=new QVBoxLayout(this);layout->setSpacing(12);layout->setContentsMargins(24,24,24,24);
    auto heading=new QHBoxLayout;auto logo=new QLabel;logo->setPixmap(QPixmap(":/brand/icon-discord-512.png").scaled(48,48));heading->addWidget(logo);
    heading->addWidget(new QLabel(tv?"AnyDualPlay · TV mode":"AnyDualPlay · Desktop"));heading->addStretch();heading->addWidget(new QLabel("RESEARCH / PRE-ALPHA"));layout->addLayout(heading);
    layout->addWidget(new QLabel("One session. Your screen. Pair with an approved loopback host."));
    host=new QLineEdit;host->setPlaceholderText("https://127.0.0.1:port");host->setAccessibleName("Host address");
    certificate=new QLineEdit;certificate->setPlaceholderText("Trusted certificate file");certificate->setAccessibleName("Trusted certificate path");
    approval=new QLineEdit;approval->setPlaceholderText("One-use approval code from the host");approval->setEchoMode(QLineEdit::Password);approval->setAccessibleName("One-use approval code");
    layout->addWidget(host);auto certRow=new QHBoxLayout;certRow->addWidget(certificate);auto browse=new QPushButton("Choose certificate");certRow->addWidget(browse);layout->addLayout(certRow);layout->addWidget(approval);
    connect(browse,&QPushButton::clicked,this,[this]{auto path=QFileDialog::getOpenFileName(this,"Choose trusted host certificate",{},"Certificates (*.pem *.crt)");if(!path.isEmpty())certificate->setText(path);});
    audioOutput=new QComboBox;audioOutput->setAccessibleName("Audio output");
    audioOutput->addItem("System default",QString());
    for(int i=0;i<SDL_GetNumAudioDevices(0);++i){QString name=QString::fromUtf8(SDL_GetAudioDeviceName(i,0));audioOutput->addItem(name,name);}
    layout->addWidget(audioOutput);
    connect(audioOutput,&QComboBox::currentIndexChanged,this,[this]{sdk.setAudioOutput(audioOutput->currentData().toString());});
    screen=new QLabel("Pair to receive this session's live video. Input is off.");screen->setObjectName("screen");screen->setAlignment(Qt::AlignCenter);screen->setMinimumSize(480,240);layout->addWidget(screen,1);
    auto actions=new QHBoxLayout;
    pairButton=new QPushButton("Pair and connect");pairButton->setObjectName("pair");inputButton=new QPushButton("Send Space");disconnectButton=new QPushButton("Disconnect");reconnectButton=new QPushButton("Reconnect");revokeButton=new QPushButton("End access");
    controls={pairButton,inputButton,disconnectButton,reconnectButton,revokeButton};
    for(auto button:controls) {button->setFocusPolicy(Qt::StrongFocus);actions->addWidget(button);}
    layout->addLayout(actions);status=new QLabel("Not paired — input off");status->setWordWrap(true);layout->addWidget(status);
    counters=new QLabel("No media received");layout->addWidget(counters);
    inputButton->setEnabled(false);disconnectButton->setEnabled(false);reconnectButton->setEnabled(false);revokeButton->setEnabled(false);
    connect(pairButton,&QPushButton::clicked,this,&Window::pair);
    connect(inputButton,&QPushButton::clicked,&sdk,&adp::Client::sendSpace);
    connect(disconnectButton,&QPushButton::clicked,&sdk,&adp::Client::disconnectLocal);
    connect(reconnectButton,&QPushButton::clicked,&sdk,&adp::Client::reconnect);
    connect(revokeButton,&QPushButton::clicked,this,[this]{
        if(QMessageBox::question(this,"End access?","Remove this device permission on the host? The other session stays active.",QMessageBox::Yes|QMessageBox::Cancel,QMessageBox::Cancel)==QMessageBox::Yes)sdk.revoke();
    });
    connect(&sdk,&adp::Client::connected,this,[this]{inputButton->setEnabled(true);disconnectButton->setEnabled(true);revokeButton->setEnabled(true);reconnectButton->setEnabled(true);pairButton->setEnabled(false);sdk.startStream();});
    connect(&sdk,&adp::Client::frameReady,this,[this](QImage image){screen->setPixmap(QPixmap::fromImage(image).scaled(screen->size(),Qt::KeepAspectRatio,Qt::FastTransformation));counters->setText(QString("Received frames: %1 · Audio chunks: %2%3").arg(sdk.metrics()["video_frames"].toInt()).arg(sdk.metrics()["audio_chunks"].toInt()).arg(sdk.metrics()["dropped_audio_bytes"].toDouble()>0?" · Audio gaps detected":""));});
    connect(&sdk,&adp::Client::stateChanged,this,[this](QString text){status->setText(text);if(!sdk.authorized()){inputButton->setEnabled(false);disconnectButton->setEnabled(false);revokeButton->setEnabled(false);}});
    connect(&sdk,&adp::Client::failed,this,[this](QString text){status->setText(text);pairButton->setEnabled(true);});
    connect(&sdk,&adp::Client::revoked,this,[this]{status->setText("Host access ended — pair again to return");pairButton->setEnabled(true);reconnectButton->setEnabled(false);});
    connect(&sdk,&adp::Client::streamEnded,this,[this]{if(continuous && sdk.authorized()){status->setText("Live session — receiving the next bounded segment");QTimer::singleShot(0,&sdk,&adp::Client::startStream);}else status->setText("Bounded lab stream finished — reconnect to request another");});
    SDL_SetMainReady();
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
    if(SDL_InitSubSystem(SDL_INIT_GAMECONTROLLER)==0) {
        for (int i = 0; i < SDL_NumJoysticks(); ++i) openController(i);
        controllerTimer.setInterval(16);connect(&controllerTimer,&QTimer::timeout,this,&Window::pollControllers);controllerTimer.start();
    }
    pairButton->setFocus();
}
Window::~Window(){controllerTimer.stop();for(auto controller:controllers)if(controller)SDL_GameControllerClose(controller);SDL_QuitSubSystem(SDL_INIT_GAMECONTROLLER);}
void Window::configure(QJsonObject config) {host->setText(config["url"].toString());certificate->setText(config["certificate"].toString());approval->setText(config["code"].toString());
    auto index=audioOutput->findData(config["audio_output"].toString());if(index>=0)audioOutput->setCurrentIndex(index);
    sdk.setAudioOutput(config["audio_output"].toString());}
void Window::pair() {
    QFile file(certificate->text());if(!file.open(QIODevice::ReadOnly)||file.size()>65536){status->setText("Choose a readable trusted certificate.");return;}
    sdk.forget();if(!sdk.configure(QUrl(host->text()),file.readAll())){status->setText("Only explicit loopback HTTPS with a trusted certificate is supported.");return;}
    const auto code=approval->text();approval->clear();sdk.pair(code);
}
void Window::navigate(int button) {
    if(button==SDL_CONTROLLER_BUTTON_DPAD_LEFT||button==SDL_CONTROLLER_BUTTON_DPAD_UP) focusNextPrevChild(false);
    if(button==SDL_CONTROLLER_BUTTON_DPAD_RIGHT||button==SDL_CONTROLLER_BUTTON_DPAD_DOWN) focusNextPrevChild(true);
    if(button==SDL_CONTROLLER_BUTTON_A) {if(auto focused=qobject_cast<QPushButton*>(QApplication::focusWidget()))focused->click();}
    if(button==SDL_CONTROLLER_BUTTON_B) sdk.disconnectLocal();
}
void Window::openController(int device) {
    if (!SDL_IsGameController(device)) return;
    const auto id = SDL_JoystickGetDeviceInstanceID(device);
    if (id < 0 || SDL_GameControllerFromInstanceID(id)) return;
    if (auto controller = SDL_GameControllerOpen(device)) controllers.append(controller);
}
void Window::pollControllers() {
    SDL_Event event;
    while (SDL_PollEvent(&event)) {
        if (event.type == SDL_CONTROLLERBUTTONDOWN) navigate(event.cbutton.button);
        if (event.type == SDL_CONTROLLERDEVICEADDED) openController(event.cdevice.which);
        if (event.type == SDL_CONTROLLERDEVICEREMOVED) {
            auto controller = SDL_GameControllerFromInstanceID(event.cdevice.which);
            if (controller && controllers.removeOne(controller)) SDL_GameControllerClose(controller);
        }
    }
}
bool Window::virtualControllerTest() {
    int index=SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,21,1);if(index<0)return false;
    auto joystick=SDL_JoystickOpen(index);if(!joystick){SDL_JoystickDetachVirtual(index);return false;}
    pollControllers();
    QApplication::setActiveWindow(this);
    host->setFocus();QApplication::processEvents();auto before=QApplication::focusWidget();
    SDL_JoystickSetVirtualButton(joystick,SDL_CONTROLLER_BUTTON_DPAD_DOWN,1);SDL_JoystickUpdate();pollControllers();QApplication::processEvents();
    const auto after = QApplication::focusWidget();
    const bool moved = before == host && after && after != before;
    SDL_JoystickSetVirtualButton(joystick,SDL_CONTROLLER_BUTTON_DPAD_DOWN,0);SDL_JoystickUpdate();pollControllers();
    auto action=disconnectButton->isEnabled()?disconnectButton:pairButton;
    action->setFocus();int activated=0;auto hook=connect(action,&QPushButton::clicked,this,[&]{activated++;});
    SDL_JoystickSetVirtualButton(joystick,SDL_CONTROLLER_BUTTON_A,1);SDL_JoystickUpdate();pollControllers();
    disconnect(hook);
    SDL_JoystickSetVirtualButton(joystick,SDL_CONTROLLER_BUTTON_A,0);SDL_JoystickUpdate();pollControllers();
    SDL_JoystickClose(joystick);
    const bool detached = SDL_JoystickDetachVirtual(index) == 0;
    pollControllers();
    return moved && activated == 1 && detached;
}
