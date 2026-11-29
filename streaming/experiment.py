# SPDX-License-Identifier: Apache-2.0
"""Reproducible non-root Linux/loopback experiment. Never binds a public address."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from core.engine import SessionEngine
from core.session_budget import Budget
from platforms.linux.poc.session import wait_for
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.client import Client
from streaming.media import PrivateAudio, decode_jpeg
from streaming.server import LabServer


def make_certificate(root):
    cert,key = root / 'cert.pem',root / 'key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
        '-subj','/CN=AnyDualPlay loopback lab','-addext','subjectAltName=IP:127.0.0.1',
        '-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
    key.chmod(0o600)
    return cert,key


def run(output, revision, games=True):
    if not __debug__:
        raise RuntimeError('the evidence command requires enabled assertions')
    if platform.system() != 'Linux' or os.geteuid() == 0:
        raise RuntimeError('use a non-root disposable Linux user; not the private server')
    for tool in ('ffmpeg','pulseaudio','openssl','cc','Xvfb','xauth'):
        if not shutil.which(tool):
            raise RuntimeError('required reviewed experiment tool unavailable: ' + tool)
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    record={'source_revision':revision,'result':'incomplete','transport':'TLS1.3 HTTPS loopback only',
            'internet_validated':False,'physical_validation':False,'hardware_encoder_validated':False,
            'audio_source':'owned tone applications -> private PulseAudio null sinks -> monitor capture',
            'audio_playback_validated':False,'clients':[]}
    started=time.monotonic();engine=audio=server=thread=None
    with tempfile.TemporaryDirectory(prefix='adp-stream-') as directory:
        root=Path(directory);root.chmod(0o700)
        try:
            probe=root/'probe'
            subprocess.run(['cc','-Wall','-Wextra','-Werror','-O2','platforms/linux/poc/probe.c',
                            '-o',str(probe),'-lX11','-lXtst'],check=True,timeout=30)
            backend=LocalX11Backend(root,probe)
            engine=SessionEngine(backend,Budget(2,1280,0))
            accesses=[engine.start(owner,Budget(1,640,0)) for owner in ('lab-owner-a','lab-owner-b')]
            audio=PrivateAudio(root/'audio');audio.start()
            time.sleep(.5)
            cert,key=make_certificate(root)
            grants=Grants(engine)
            server=LabServer(('127.0.0.1',0),cert,key,grants,backend,audio)
            thread=threading.Thread(target=server.serve_forever);thread.start()
            url='https://127.0.0.1:' + str(server.server_address[1])
            record['listener_address']=server.server_address[0]
            for index,access in enumerate(accesses):
                peer=accesses[1-index]
                peer_before=hashlib.sha256(engine.frame(peer)['payload']).hexdigest()
                config={'url':url,'certificate':str(cert),'code':grants.approve(access),'frequency':440 if index==0 else 880}
                result=subprocess.run([sys.executable,'-m','streaming.client'],input=json.dumps(config),
                    text=True,capture_output=True,timeout=90)
                if result.returncode:
                    # Traceback is safe here: client never prints credentials or config.
                    raise RuntimeError('separate client failed: ' + result.stderr[-1800:])
                record['clients'].append(json.loads(result.stdout))
                assert hashlib.sha256(engine.frame(peer)['payload']).hexdigest()==peer_before
                record['clients'][-1]['peer_frame_unchanged']=True
            # Fresh operator-approved clients invalidate the earlier grants.
            clients=[]
            for access in accesses:
                client=Client(url,cert);client.pair(grants.approve(access));clients.append(client)
            with ThreadPoolExecutor(max_workers=2) as pool:
                packets=list(pool.map(lambda client:client.stream(),clients))
            record['concurrent_streams']=packets
            assert all(p['video_frames']==10 and p['audio_chunks']==10 for p in packets)
            for index,client in enumerate(clients):
                _,jpeg=client.frame();(output/f'client-{index}-final.jpg').write_bytes(jpeg)
            # Revocation must deny input, new frame/audio and reconnect; peer remains live.
            grants.revoke(accesses[0].session_id)
            for path,data in (('/frame',None),('/audio',None),('/stream',None),('/avstream',None),('/input',{'sequence':1}),('/connect',{})):
                assert clients[0].request(path,data)[0]==401
            assert clients[1].request('/frame')[0]==200
            record['revocation_denies_all_routes']=True;record['peer_after_revocation']=True
            # Certificate mismatch must fail before sending credentials.
            import ssl
            bad=Client(url,cert);bad.context=ssl.create_default_context()
            try: bad.request('/info',authenticated=False)
            except ssl.SSLCertVerificationError: record['untrusted_certificate_denied']=True
            else: raise AssertionError('untrusted certificate accepted')
            # Same client/workload, three measured requests per mode; exploratory only.
            import statistics
            comparison={}
            for enabled in (False,True):
                server.cache_enabled=enabled
                samples=[]
                for _ in range(3):
                    begin=time.monotonic_ns();clients[1].frame();samples.append((time.monotonic_ns()-begin)/1e6)
                comparison['cached' if enabled else 'uncached']={'samples_ms':samples,'median_ms':statistics.median(samples)}
            record['still_frame_optimization']=comparison
            record['codec_cache']={'hits':server.cache_hits,'encodes':server.encodes,'max_entries':2}
            record['games']=[]
            if games:
                for index,(binary,args) in enumerate((('/usr/games/xbill',[]),('/usr/games/xgalaga',['-nosound']))):
                    session=backend.sessions[accesses[index].session_id]
                    if not Path(binary).exists():
                        record['games'].append({'name':Path(binary).name,'result':'blocked-missing-package'});continue
                    before=engine.frame(accesses[index])['payload']
                    process=session.spawn([binary,*args],memory=256,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    try:
                        wait_for(lambda:process.poll() is not None or engine.frame(accesses[index])['payload']!=before,timeout=8)
                        changed=engine.frame(accesses[index])['payload']!=before
                        running=process.poll() is None
                        record['games'].append({'name':Path(binary).name,'running':running,'frame_changed':changed,
                                                'result':'rendered-headless' if running and changed else 'failed-start-or-render'})
                    except TimeoutError:
                        record['games'].append({'name':Path(binary).name,'result':'render-timeout'})
                record['games_simultaneously_alive']=len(record['games'])==2 and all(g.get('running') for g in record['games'])
            record['ffmpeg_version']=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0]
            record['wall_seconds']=time.monotonic()-started
            record['result']='passed-loopback-headless-only'
        except BaseException as exc:
            record['result']='failed';record['error_type']=type(exc).__name__
            raise
        finally:
            errors=[]
            if server is not None:
                server.closed.set();server.shutdown();server.server_close();thread.join(timeout=10)
            for target in (audio,engine):
                if target is not None:
                    try: target.close()
                    except Exception as exc: errors.append(type(exc).__name__)
            record['reservations_empty']=engine is None or not engine.budgets.snapshot()
            record['server_thread_stopped']=thread is None or not thread.is_alive()
            record['audio_children_reaped']=audio is None or all(p.poll() is not None for p in audio.children)
            record['cleanup_errors']=errors
            if errors or not all(record[k] for k in ('reservations_empty','server_thread_stopped','audio_children_reaped')):
                record['result']='failed-cleanup'
            (output/'result.json').write_text(json.dumps(record,indent=2)+'\n')
            if record['result']=='failed-cleanup':raise RuntimeError('experiment cleanup failed')
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--source-revision',required=True)
    parser.add_argument('--no-games',action='store_true')
    args=parser.parse_args()
    result=run(args.output,args.source_revision,not args.no_games)
    print(json.dumps({'result':result['result'],'clients':len(result['clients'])}))


if __name__=='__main__':main()
