// SPDX-License-Identifier: Apache-2.0
#include <anydualplay/sdk.h>
int main() { return adp::validEndpoint(QUrl("https://127.0.0.1:99")) ? 0 : 1; }
