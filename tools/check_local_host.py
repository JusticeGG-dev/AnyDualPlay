# SPDX-License-Identifier: Apache-2.0
"""Actual disposable-Linux CLI replay; never print retained pairing credentials."""
import json,subprocess,sys
from streaming.client import Client
p=subprocess.Popen([sys.executable,'-m','streaming.local_host','--duration','30'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    import select
    if not select.select([p.stdout],[],[],15)[0]:raise TimeoutError('host startup')
    info=json.loads(p.stdout.readline());p.stdin.write('approve alpha\n');p.stdin.flush()
    if not select.select([p.stdout],[],[],5)[0]:raise TimeoutError('host approval')
    code=json.loads(p.stdout.readline())['code'];client=Client(info['url'],info['certificate']);client.pair(code)
    client.frame();assert client.key()==1
    assert client.request('/revoke',{})[0]==200
    assert client.request('/frame')[0]==401
    p.stdin.write('quit\n');p.stdin.flush();p.wait(timeout=10)
    assert p.returncode==0
    print(json.dumps({'local_host_cli':'passed-real-loopback','credentials_retained':False}))
finally:
    if p.poll() is None:p.terminate();p.wait(timeout=10)
