# SPDX-License-Identifier: Apache-2.0
"""Create a short-lived certificate for the private loopback lab."""
import subprocess


def make_certificate(root):
    cert,key = root / 'cert.pem',root / 'key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
        '-subj','/CN=AnyDualPlay loopback lab','-addext','subjectAltName=IP:127.0.0.1',
        '-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
    key.chmod(0o600)
    return cert,key

