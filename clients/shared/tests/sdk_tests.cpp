// SPDX-License-Identifier: Apache-2.0
#include "anydualplay/sdk.h"
#include <QtTest>
#include <QBuffer>
#include <stdexcept>
class SDKTests:public QObject {
    Q_OBJECT
private slots:
    void endpointScope() {QVERIFY(adp::validEndpoint(QUrl("https://127.0.0.1:123")));for(auto url:{"http://127.0.0.1:1","https://example.com:1","https://127.0.0.1:1/?token=x"})QVERIFY(!adp::validEndpoint(QUrl(url)));}
    void grantHeaderSyntax() {
        QVERIFY(adp::validGrantToken(QByteArray(43,'a')));
        for(const auto &value:{QByteArray(32,'a')+"\r\nInjected: x",QByteArray(32,' '),QByteArray(129,'a'),QByteArray(32,char(0xff))})QVERIFY(!adp::validGrantToken(value));
    }
    void incrementalPackets() {
        adp::Multipart parser;QByteArray bytes="--adp-frame\r\nContent-Type: audio/pcm\r\nContent-Length: 4\r\n\r\nABCD\r\n--adp-frame--\r\n";
        QList<adp::Part> parts;for(char c:bytes)parts.append(parser.feed(QByteArray(1,c)));
        QCOMPARE(parts.size(),1);QCOMPARE(parts[0].data,QByteArray("ABCD"));QVERIFY(parser.ended());
    }
    void malformedLengthRejected() {
        for(auto length:{"-1","999999","x",""}){adp::Multipart parser;QVERIFY_EXCEPTION_THROWN(parser.feed(QByteArray("--adp-frame\r\nContent-Type: audio/pcm\r\nContent-Length: ")+length+"\r\n\r\n"),std::runtime_error);}
    }
    void nativeDecoderBounds() {
        QImage image(320,200,QImage::Format_RGB32);image.fill(Qt::blue);QByteArray encoded;QBuffer out(&encoded);out.open(QIODevice::WriteOnly);QVERIFY(image.save(&out,"JPEG"));QCOMPARE(adp::decodeImage(encoded).size(),QSize(320,200));
        QImage larger(640,400,QImage::Format_RGB32);larger.fill(Qt::green);encoded.clear();out.seek(0);
        QVERIFY(larger.save(&out,"JPEG"));QCOMPARE(adp::decodeImage(encoded).size(),QSize(640,400));
        QImage huge(640,480,QImage::Format_RGB32);huge.fill(Qt::red);encoded.clear();out.seek(0);QVERIFY(huge.save(&out,"JPEG"));QVERIFY_EXCEPTION_THROWN(adp::decodeImage(encoded),std::runtime_error);
    }
};
QTEST_MAIN(SDKTests)
#include "sdk_tests.moc"
