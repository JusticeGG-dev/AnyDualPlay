// SPDX-License-Identifier: Apache-2.0
#pragma once
#include "sdk.h"
#include <QWidget>
#include <QLabel>
#include <QLineEdit>
#include <QPushButton>
#include <QTimer>
#include <QComboBox>
#include <SDL.h>

class Window : public QWidget {
    Q_OBJECT
public:
    explicit Window(bool tv);
    ~Window() override;
    adp::Client sdk;
    QLineEdit *host,*certificate,*approval;
    QComboBox *audioOutput;
    QPushButton *pairButton,*inputButton,*disconnectButton,*reconnectButton,*revokeButton;
    QLabel *screen,*status,*counters;
    void configure(QJsonObject config);
    bool virtualControllerTest();
private:
    QTimer controllerTimer;
    QList<SDL_GameController*> controllers;
    QList<QPushButton*> controls;
    void navigate(int button);
    void pollControllers();
    void pair();
};
