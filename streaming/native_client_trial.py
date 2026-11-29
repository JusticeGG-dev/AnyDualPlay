# SPDX-License-Identifier: Apache-2.0
"""Exercise the compiled Qt client against real two-session media on disposable CI."""
import argparse,array,hashlib,json,os,platform,shutil,statistics,subprocess,tempfile,threading,time
from pathlib import Path
from core.engine import SessionEngine
from core.session_budget import Budget,SessionBudgets
from platforms.linux.poc.session import Session
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.tls import make_certificate
from streaming.media import LAB_VIEWPORTS, PrivateAudio
from streaming.server import LabServer


def run(binary,output,revision,resolution=LAB_VIEWPORTS[0]):
    if not __debug__:
        raise RuntimeError('the trial requires enabled assertions')
    if platform.system()!='Linux' or os.geteuid()==0:raise RuntimeError('non-root disposable Linux only')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    record={'source_revision':revision,'result':'incomplete','physical_validation':False,'clients':[]}
    engine=audio=server=display=thread=None
    with tempfile.TemporaryDirectory(prefix='adp-native-') as directory:
        root=Path(directory);root.chmod(0o700)
        try:
            probe=root/'probe';subprocess.run(['cc','-O2','platforms/linux/poc/probe.c','-o',str(probe),'-lX11','-lXtst'],check=True,timeout=30)
            backend=LocalX11Backend(root,probe,screen_size=resolution);engine=SessionEngine(backend,Budget(2,1280,0))
            accesses=[engine.start(owner,Budget(1,640,0)) for owner in ('native-a','native-b')]
            display=Session('alpha',SessionBudgets(Budget(1,640,0)),root/'ui',probe,screen_size=(1280,800));display.start()
            audio=PrivateAudio(root/'audio');audio.start()
            for name in ('desktop','tv'):
                subprocess.run(['pactl','load-module','module-null-sink','sink_name=adp'+name,'rate=48000','channels=1','norewinds=1','sink_properties=device.description=ADP'+name],env=audio.env,check=True,stdout=subprocess.DEVNULL,timeout=5)
            cert,key=make_certificate(root);grants=Grants(engine)
            server=LabServer(('127.0.0.1',0),cert,key,grants,backend,audio,video_frames=30,fps=30,audio_every=3)
            thread=threading.Thread(target=server.serve_forever);thread.start()
            for index,mode in enumerate(('desktop','tv')):
                peer=accesses[1-index];peer_before=hashlib.sha256(engine.frame(peer)['payload']).hexdigest()
                config={'url':'https://127.0.0.1:'+str(server.server_address[1]),'certificate':str(cert),
                        'code':grants.approve(accesses[index]),'audio_output':'ADP'+mode,'evidence':str((output/mode).resolve())}
                env={**os.environ,**display.env,**audio.env,'PULSE_SINK':'adp'+mode,'QT_QPA_PLATFORM':'xcb','SDL_AUDIODRIVER':'pulseaudio'}
                monitor=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-f','pulse','-fragment_size','9600',
                    '-i','adp'+mode+'.monitor','-t','3','-ac','1','-ar','48000','-f','s16le','pipe:1'],env=audio.env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
                try:
                    result=subprocess.run([str(Path(binary).resolve()),'--config-stdin',*(['--tv'] if mode=='tv' else [])],
                        input=json.dumps(config),text=True,capture_output=True,env=env,timeout=25)
                    pcm,_=monitor.communicate(timeout=10)
                finally:
                    if monitor.poll() is None:monitor.kill();monitor.wait(timeout=3)
                if monitor.returncode:
                    raise RuntimeError(f'private client sink monitor exited with status {monitor.returncode}')
                if result.returncode:raise RuntimeError('Qt client failed: '+str(result.returncode)+' '+result.stderr[-1800:])
                metrics=json.loads((output/(mode+'.json')).read_text())
                assert (metrics['video_width'], metrics['video_height']) == resolution
                assert metrics['widget_rendered'] and metrics['tv_mode'] == (mode == 'tv')
                assert metrics['video_frames']==30 and metrics['audio_chunks']==10 and metrics['input_acknowledgments']>=1
                assert metrics['input_acknowledgments'] == 2
                assert metrics['cancel_preserved_access']
                assert metrics['host_revocation_acknowledged'] and metrics['input_off_after_disconnect'] and metrics['input_off_after_revoke']
                assert metrics['reconnected_input_acknowledgments'] == 4
                assert not any(grant['access'].session_id==accesses[index].session_id for grant in grants.tokens.values())
                assert metrics['dropped_audio_bytes']==0
                assert metrics['queued_audio_bytes']>0 and metrics['sdl_virtual_controller_navigation']
                samples=array.array('h',pcm);windows=[]
                for offset in range(0,len(samples)-4800,4800):
                    chunk=samples[offset:offset+4800]
                    power=sum(x*x for x in chunk)/4800
                    crossings=[i for i in range(1,len(chunk)) if chunk[i-1]<=0<chunk[i]]
                    periods=[crossings[i]-crossings[i-1] for i in range(1,len(crossings))]
                    windows.append((power,48000/statistics.median(periods) if periods else 0))
                maximum=max((power for power,_ in windows),default=0)
                frequencies=[f for power,f in windows if power>10000 and power>=maximum*.95]
                assert frequencies and all(abs(f-(440 if index==0 else 880))<35 for f in frequencies),frequencies
                assert hashlib.sha256(engine.frame(peer)['payload']).hexdigest()==peer_before
                metrics.update(mode=mode,client_sink_tone_verified=True,observed_tone_windows_hz=frequencies,peer_unchanged=True)
                record['clients'].append(metrics);grants.revoke(accesses[index].session_id)
            record['result']='passed-native-Qt-Linux-lab-only'
        except BaseException as exc:
            record.update(result='failed',error_type=type(exc).__name__);raise
        finally:
            errors=[]
            if server:
                server.closed.set()
                if thread and thread.is_alive():
                    server.shutdown()
                    thread.join(timeout=10)
                    if thread.is_alive():
                        errors.append('ServerThreadStillRunning')
                server.server_close()
            for target in (audio,display,engine):
                if target:
                    try:target.close() if hasattr(target,'close') else target.stop()
                    except Exception as exc:errors.append(type(exc).__name__)
            record['cleanup_errors']=errors;record['reservations_empty']=not engine or not engine.budgets.snapshot()
            if errors or not record['reservations_empty']:record['result']='failed-cleanup'
            (output/'result.json').write_text(json.dumps(record,indent=2)+'\n')
    if record['result'] == 'failed-cleanup':
        raise RuntimeError('Qt trial cleanup did not complete')
    return record

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--source-revision', required=True)
    viewports = {f'{width}x{height}': (width, height) for width, height in LAB_VIEWPORTS}
    parser.add_argument('--resolution', choices=viewports, default='320x200')
    args = parser.parse_args()
    print(json.dumps({'result': run(args.binary, args.output, args.source_revision,
                                    viewports[args.resolution])['result']}))
