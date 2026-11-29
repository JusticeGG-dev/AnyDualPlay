# SPDX-License-Identifier: Apache-2.0
"""Generate versioned game observations from retained Phase 5 runner records."""
import argparse
import json
from pathlib import Path


def catalog(evidence_paths):
    observations = []
    for path in evidence_paths:
        evidence = json.loads(path.read_text())
        if evidence['result'] != 'passed-software-loopback':
            raise ValueError('catalog entries require a completed multiplay runner record')
        versions = dict(package.split('=', 1) for package in evidence['packages'])
        source = {'revision': evidence['source_revision'], 'kernel': evidence['kernel'],
                  'environment': 'Ubuntu 24.04 software Xvfb', 'evidence': path.as_posix()}
        for trial in evidence['trials']:
            for game in trial['games']:
                observation = 'render-unverified'
                if game['exit_status_at_encode_end'] is not None:
                    observation = 'exited-during-trial'
                elif game['frame_changed'] and game['alive_at_encode_end']:
                    observation = 'headless-render-observed'
                observations.append({**source, 'game': game['game'], 'package_version': versions[game['game']],
                                     'sessions_in_trial': trial['sessions'], 'observation': observation,
                                     'frame_changed': game['frame_changed'],
                                     'exit_status': game['exit_status_at_encode_end']})
            multiplayer = trial.get('multiplayer')
            if multiplayer:
                version = versions['freeciv-client-gtk3']
                joined = multiplayer.get('established_players') == 2 and multiplayer.get('match_started') is True
                observations.append({**source, 'game': 'Freeciv', 'package_version': version,
                                     'sessions_in_trial': trial['sessions'],
                                     'observation': 'headless-multiplayer-start-observed' if joined else 'multiplayer-unverified',
                                     'details': multiplayer})
    return {'scope': 'Lab observations only. Gameplay, physical devices and save compatibility require separate evidence.',
            'observations': observations}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path, nargs='+')
    args = parser.parse_args()
    print(json.dumps(catalog(args.evidence), indent=2))
