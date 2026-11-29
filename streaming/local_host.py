# SPDX-License-Identifier: Apache-2.0
"""Interactive bounded loopback host for the native research client. Linux only."""
import argparse,json,os,platform,select,signal,subprocess,sys,tempfile,threading,time
from pathlib import Path
from core.engine import SessionEngine
from core.hybrid import Workload
from platforms.emulation.retroarch import CORES, GameBoyBackend
from core.session_budget import Budget
from platforms.linux.slots import session_slots
from streaming.auth import Grants
from streaming.backend import LocalX11Backend
from streaming.experiment import make_certificate
from streaming.media import LAB_VIEWPORTS, PrivateAudio
from streaming.server import LabServer


def serve(duration=120, sessions=2, *, workload=Workload.LINUX_PROBE, variant=0, resolution=LAB_VIEWPORTS[0], stop_requested=None):
    if platform.system()!='Linux' or os.geteuid()==0 or not 1<=duration<=300:
        raise RuntimeError('non-root disposable Linux, duration 1..300 seconds required')
    # Interactive lab runs use the same bounded workload profile as the CI trial.
    if not 1 <= sessions <= 4:
        raise ValueError('interactive loopback requires between one and four sessions')
    emulated = workload in CORES
    if workload != Workload.LINUX_PROBE and (not emulated or sessions != 1):
        raise ValueError("only one allowlisted emulator per lab host process is supported")
    if resolution not in LAB_VIEWPORTS or (emulated and resolution != LAB_VIEWPORTS[0]):
        raise ValueError("the selected workload does not support this bounded lab viewport")
    if stop_requested is None:
        stop_requested = threading.Event()
    identities = session_slots(sessions)
    engine=audio=server=thread=None
    with tempfile.TemporaryDirectory(prefix='adp-client-host-') as directory:
        root=Path(directory);root.chmod(0o700)
        try:
            probe=root/'probe'
            source=Path(__file__).resolve().parents[1]/'platforms/linux/poc/probe.c'
            subprocess.run(['cc','-O2',str(source),'-o',str(probe),'-lX11','-lXtst'],check=True,timeout=30)
            audio = PrivateAudio(root / "audio", max_sessions=sessions, generate_tones=not emulated)
            if emulated:
                audio.start()
            backend = (GameBoyBackend(root, probe, audio, workload, variant) if emulated
                       else LocalX11Backend(root, probe, max_sessions=sessions, screen_size=resolution))
            engine=SessionEngine(backend,Budget(sessions,640*sessions,0))
            accesses={name:engine.start('local-'+name,Budget(1,640,0)) for name in identities}
            if not emulated:
                audio.start()
            cert, key = make_certificate(root)
            grants = Grants(engine)
            server=LabServer(('127.0.0.1',0),cert,key,grants,backend,audio,video_frames=30,
                             fps=30,audio_every=3,cache_capacity=sessions)
            thread=threading.Thread(target=server.serve_forever);thread.start()
            print(json.dumps({'url':'https://127.0.0.1:'+str(server.server_address[1]),'certificate':str(cert),
                              'expires_in_seconds':duration,'commands':[f'{operation} {name}' for operation in ('approve','revoke') for name in identities]+['quit']}),flush=True)
            deadline=time.monotonic()+duration
            while not stop_requested.is_set() and time.monotonic() < deadline:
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
            if server:
                server.closed.set()
                if thread and thread.is_alive():
                    server.shutdown()
                    thread.join(timeout=10)
                server.server_close()
            try:
                if engine:engine.close()
            finally:
                if audio:audio.close()

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--duration', type=int, default=120)
    parser.add_argument('--sessions', type=int, default=2)
    parser.add_argument('--workload', default=Workload.LINUX_PROBE.value,
                        choices=[mode.value for mode in (Workload.LINUX_PROBE, *CORES)])
    parser.add_argument('--variant', type=int, choices=(0, 1), default=0)
    viewports = {f'{width}x{height}': (width, height) for width, height in LAB_VIEWPORTS}
    parser.add_argument('--resolution', choices=viewports, default='320x200')
    options = parser.parse_args()
    stop_requested = threading.Event()
    signal.signal(signal.SIGTERM, lambda _signal, _frame: stop_requested.set())
    serve(options.duration, options.sessions, workload=Workload(options.workload), variant=options.variant,
          resolution=viewports[options.resolution], stop_requested=stop_requested)
