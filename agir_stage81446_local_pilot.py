#!/usr/bin/env python3
"""One-command local two-node mTLS AGIR pilot. Not an independent-host test."""
from __future__ import annotations
import argparse, hashlib, json, os, socket, ssl, subprocess, sys, tempfile, threading, time
from pathlib import Path
import httpx, uvicorn
from agix.agir.node import provision_pair, create_node_app
from agix.agir.remote import AGIRRemoteProtocol, NodeIdentity, NodeTrustStore
from agix.agir.schema import AGIRFrame


def wait_port(port, process, timeout=15):
    end=time.time()+timeout
    while time.time()<end:
        if process and process.poll() is not None: raise RuntimeError(f"node process exited: {process.returncode}")
        try:
            with socket.create_connection(("127.0.0.1",port),timeout=.2): return
        except OSError: time.sleep(.1)
    raise TimeoutError(f"node port {port} did not start")


def _free_ports():
    sockets=[]
    try:
        for _ in range(2):
            sock=socket.socket(); sock.bind(("127.0.0.1",0)); sockets.append(sock)
        return tuple(sock.getsockname()[1] for sock in sockets)
    finally:
        for sock in sockets: sock.close()


def run(root: Path, keep: bool = False):
    provision_pair(root, ports=_free_ports())
    config=json.loads((root/'nodes.json').read_text())
    apps=[]; servers=[]; threads=[]
    for node_id, cfg in config['nodes'].items():
        app=create_node_app(node_id, root/cfg['data_dir'])
        server=uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=cfg['port'], log_level='error',
            ssl_keyfile=str(root/cfg['tls_private_key']), ssl_certfile=str(root/cfg['tls_certificate']),
            ssl_ca_certs=str(root/config['ca_certificate']), ssl_cert_reqs=ssl.CERT_REQUIRED))
        thread=threading.Thread(target=server.run, daemon=True); thread.start()
        apps.append(app); servers.append(server); threads.append(thread)
    report={"stage":"8.14.4.6","classification":"LOCAL_TWO_NODE_TCP_TLS_MTLS_ONLY","started_at":int(time.time()),"nodes":list(config['nodes']),"checks":[]}
    try:
        for node_id,cfg in config['nodes'].items(): wait_port(cfg['port'],None)
        a,b='node-a','node-b'; ac=config['nodes'][a]; bc=config['nodes'][b]
        # Validate mutual TLS and actual HTTP/TCP path.
        client_ctx=ssl.create_default_context(ssl.Purpose.SERVER_AUTH,cafile=str(root/config['ca_certificate']))
        client_ctx.load_cert_chain(str(root/ac['tls_certificate']),str(root/ac['tls_private_key']))
        client_ctx.check_hostname=True
        # Negative mTLS test: trusted server CA but no client certificate.
        no_client_cert_ctx=ssl.create_default_context(ssl.Purpose.SERVER_AUTH,cafile=str(root/config['ca_certificate']))
        try:
            with httpx.Client(verify=no_client_cert_ctx,timeout=3) as unauthenticated:
                unauthenticated.get(f"https://localhost:{bc['port']}/health")
            raise AssertionError("server accepted a client without a certificate")
        except httpx.TransportError:
            report['checks'].append({"name":"missing_client_certificate_rejected","passed":True})
        with httpx.Client(verify=client_ctx,cert=None,timeout=5) as client:
            health=client.get(f"https://localhost:{bc['port']}/health"); health.raise_for_status()
            assert health.json()['node_id']==b
            report['checks'].append({"name":"mutual_tls_health","passed":True,"peer":health.json()['node_id']})
            # Signed document transfer A -> B.
            aid=NodeIdentity.load_or_create(a,root/ac['identity_file']); astore=NodeTrustStore(root/ac['database'])
            aproto=AGIRRemoteProtocol(aid,astore)
            grant=json.loads((root/ac['data_dir']/'grant-to-node-b.json').read_text())
            frame=AGIRFrame(task_id='stage81446-pilot',task_status='COMPLETED',objective='verify live mTLS AGIR exchange')
            envelope=aproto.create_envelope(b,'agir.document.put',{'document':json.loads(frame.model_dump_json())},capability_grant=grant)
            response=client.post(f"https://localhost:{bc['port']}/agir/remote/documents",json=envelope)
            response.raise_for_status(); accepted=response.json()
            assert accepted['sha256']==frame.digest() and accepted['execution']=='not_performed'
            report['checks'].append({"name":"signed_document_A_to_B","passed":True,"sha256":accepted['sha256']})
            # Tamper test: signature must be rejected. Alter a fresh envelope payload.
            bad=aproto.create_envelope(b,'agir.schema.negotiate',{'supported_versions':['1.0']},capability_grant=grant)
            bad['payload']={'supported_versions':['9.9']}
            rejected=client.post(f"https://localhost:{bc['port']}/agir/remote/schema/negotiate",json=bad)
            assert rejected.status_code in (401,422)
            report['checks'].append({"name":"tampered_signature_rejected","passed":True,"http_status":rejected.status_code})
        # Replay is checked over the live HTTP path; replay same signed envelope.
        with httpx.Client(verify=client_ctx,timeout=5) as client:
            replay=client.post(f"https://localhost:{bc['port']}/agir/remote/documents",json=envelope)
            assert replay.status_code in (401,422)
            report['checks'].append({"name":"replay_rejected","passed":True,"http_status":replay.status_code})
        report['status']='PASS_LOCAL_ONLY'
    except Exception as exc:
        report['status']='FAIL'; report['error']=f"{type(exc).__name__}: {exc}"; raise
    finally:
        for server in servers: server.should_exit=True
        for thread in threads: thread.join(timeout=5)
    report['finished_at']=int(time.time())
    # Two node keys sign the same canonical report manifest; signatures attest to the report bytes, not independent facts.
    unsigned=json.dumps(report,sort_keys=True,separators=(',',':')).encode()
    signatures={}
    for node_id,cfg in config['nodes'].items():
        ident=NodeIdentity.load_or_create(node_id,root/cfg['identity_file'])
        signatures[node_id]={"public_key_sha256":hashlib.sha256(ident.public_key_bytes()).hexdigest(),"signature":ident.sign({"report_sha256":hashlib.sha256(unsigned).hexdigest()})}
    evidence={"manifest":report,"manifest_sha256":hashlib.sha256(unsigned).hexdigest(),"node_signatures":signatures,
              "limitations":["Both nodes were provisioned and operated by one local harness on one machine.","Two signatures prove possession of two node keys, not independent administration or external truth.","No remote task execution is exposed."]}
    (root/'STAGE_8_14_4_6_LOCAL_EVIDENCE.json').write_text(json.dumps(evidence,indent=2))
    print(json.dumps({"status":report['status'],"checks":report['checks'],"evidence":str(root/'STAGE_8_14_4_6_LOCAL_EVIDENCE.json')},indent=2))
    if not keep:
        print(f"Provisioned node data retained at: {root}")

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=Path('var/agir-stage81446-pilot')); p.add_argument('--keep',action='store_true')
    args=p.parse_args(); run(args.root.resolve(),args.keep)
