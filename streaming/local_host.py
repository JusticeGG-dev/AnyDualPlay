# SPDX-License-Identifier: Apache-2.0
"""Interactive bounded loopback host for the native research client. Linux only."""
import argparse,json,os,platform,select,subprocess,sys,tempfile,threading,time
from pathlib import Path
from core.engine import SessionEngine
from core.session_budget import Budget
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.experiment import make_certificate
from streaming.media import PrivateAudio
from streaming.server import LabServer


def serve(duration=120):
    if platform.system()!='Linux' or os.geteuid()==0 or not 1<=duration<=300:
        raise RuntimeError('non-root disposable Linux, duration 1..300 seconds required')
    engine=audio=server=thread=None
    with tempfile.TemporaryDirectory(prefix='adp-client-host-') as directory:
        root=Path(directory);root.chmod(0o700)
        try:
            probe=root/'probe'
            source=Path(__file__).resolve().parents[1]/'platforms/linux/poc/probe.c'
            subprocess.run(['cc','-O2',str(source),'-o',str(probe),'-lX11','-lXtst'],check=True,timeout=30)
            backend=LocalX11Backend(root,probe);engine=SessionEngine(backend,Budget(2,1280,0))
            accesses={name:engine.start('local-'+name,Budget(1,640,0)) for name in ('alpha','beta')}
            audio=PrivateAudio(root/'audio');audio.start();cert,key=make_certificate(root);grants=Grants(engine)
            server=LabServer(('127.0.0.1',0),cert,key,grants,backend,audio,video_frames=30,fps=30,audio_every=3)
            thread=threading.Thread(target=server.serve_forever);thread.start()
            print(json.dumps({'url':'https://127.0.0.1:'+str(server.server_address[1]),'certificate':str(cert),
                              'expires_in_seconds':duration,'commands':['approve alpha','approve beta','revoke alpha','revoke beta','quit']}),flush=True)
            deadline=time.monotonic()+duration
            while time.monotonic()<deadline:
                if not select.select([sys.stdin],[],[],min(1,max(0,deadline-time.monotonic())))[0]:continue
                line=sys.stdin.readline()
                if not line or line.strip()=='quit':break
                parts=line.split()
                if len(parts)!=2 or parts[1] not in accesses or parts[0] not in ('approve','revoke'):
                    print(json.dumps({'error':'unsupported command'}),flush=True);continue
                access=accesses[parts[1]]
                if parts[0]=='approve':
                    # Intentional local operator display only; never retain this as an artifact/log.
                    print(json.dumps({'session':parts[1],'code':grants.approve(access),'expires_in_seconds':60}),flush=True)
                else:
                    grants.revoke(access.session_id);print(json.dumps({'session':parts[1],'revoked':True}),flush=True)
        finally:
            if server:server.closed.set();server.shutdown();server.server_close();thread.join(timeout=10)
            try:
                if audio:audio.close()
            finally:
                if engine:engine.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--duration',type=int,default=120);a=p.parse_args();serve(a.duration)
