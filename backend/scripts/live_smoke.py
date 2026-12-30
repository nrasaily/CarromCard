"""Run a disposable loopback API/WebSocket integration smoke test.

Usage: python3 backend/scripts/live_smoke.py --python backend/.venv/bin/python
Requires the backend environment and Python's optional websockets test package.
Never targets an existing database, deployment, or real account.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from uuid import uuid4

from websockets.sync.client import connect

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python',default=str(ROOT/'.venv/bin/python'))
    args=parser.parse_args()
    executable=str(Path(args.python).absolute())
    # Port selection and test database are local-only.
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    secret=secrets.token_urlsafe(64)
    password=secrets.token_urlsafe(24)+'!2a'
    with tempfile.TemporaryDirectory(prefix='carromcard-live-test-') as temp:
        env=dict(os.environ)
        for key in ('POSTGRES_DB','POSTGRES_USER','POSTGRES_PASSWORD','POSTGRES_HOST','POSTGRES_PORT','REDIS_URL','CARROM_TRUST_PROXY_HTTPS'):
            env.pop(key,None)
        env.update(CARROM_DEBUG='1',CARROM_SECRET_KEY=secret,CARROM_SQLITE_PATH=str(Path(temp)/'isolated.sqlite3'),
                   CARROM_ALLOWED_HOSTS='127.0.0.1,localhost',CARROM_DEMO_PURCHASES='0')
        subprocess.run([executable,'manage.py','migrate','--noinput'],cwd=ROOT,env=env,check=True,stdout=subprocess.DEVNULL)
        with open(Path(temp)/'server.log','w+') as log:
            server=subprocess.Popen([executable,'manage.py','runserver',f'127.0.0.1:{port}','--noreload'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            checks=0
            def request(path, token=None, payload=None, expected=200):
                headers={'Content-Type':'application/json'}
                if token: headers['Authorization']='Bearer '+token
                data=json.dumps(payload).encode() if payload is not None else None
                req=urllib.request.Request(base+'/api/'+path,data=data,headers=headers)
                try:
                    with urllib.request.urlopen(req,timeout=8) as res:
                        status,body=res.status,res.read()
                except urllib.error.HTTPError as e:
                    status,body=e.code,e.read()
                assert status==expected,f'{path}: HTTP {status}, expected {expected}'
                return json.loads(body) if body else {}
            def check(value,label):
                nonlocal checks
                assert value,label
                checks+=1
                print('PASS:',label,flush=True)
            try:
                for _ in range(80):
                    if server.poll() is not None:
                        raise RuntimeError('ASGI server terminated')
                    try:
                        request('health/')
                        break
                    except OSError:
                        time.sleep(.25)
                else:
                    raise RuntimeError('Loopback server did not start')
                records=[]
                for name in ('smoke_alpha','smoke_bravo','smoke_outsider'):
                    account=request('auth/register/',payload={'username':name,'display_name':name,'password':password},expected=201)
                    tokens=request('auth/login/',payload={'username':name,'password':password})
                    records.append((account['id'],tokens))
                (a,at),(b,bt),(c,ct)=records
                check(len({a,b,c})==3,'Three isolated authenticated test accounts')
                refreshed=request('auth/refresh/',payload={'refresh':at['refresh']})
                a_token=refreshed['access']; b_token=bt['access']; c_token=ct['access']
                check(request('me/',a_token)['id']==a,'Refresh token preserves correct account')
                room=request('rooms/private/',a_token,{'name':'QA private room','capacity':2},expected=201)
                rid=room['id']; code=room['code']; board=f'rooms/{rid}/board/'
                joined=request('rooms/join-code/',b_token,{'code':code})
                check(joined['members']==2 and 'code' not in joined,'Private invitation joins intended roster')
                state=request(board,a_token,{})
                check(state['you']==a and 'hands' not in state,'Initialized board has private hand only')
                request(board,c_token,expected=404)
                with connect(f'ws://127.0.0.1:{port}/ws/player/',origin=base,open_timeout=8) as ws:
                    ws.send(json.dumps({'type':'auth','token':b_token}))
                    check(json.loads(ws.recv(timeout=8))['event']=='authenticated','Authenticated live WebSocket')
                    request(board+'ready/',a_token,{})
                    ready=request(board+'ready/',b_token,{})
                    check(ready['turn_deadline'] is not None,'Both players ready; authoritative turn clock starts')
                    wrong={'revision':0,'x':300,'angle':0,'power':65}
                    request(board+'shoot/',b_token,wrong,expected=409)
                    shot={**wrong,'request_id':str(uuid4())}
                    result=request(board+'shoot/',a_token,shot)
                    check(result['revision']==1 and result['replay']['frames'],'Server commits one authoritative shot/replay')
                    check(request(board+'shoot/',a_token,shot)['revision']==1,'Retry does not execute a duplicate shot')
                    event=None
                    for _ in range(10):
                        candidate=json.loads(ws.recv(timeout=8))
                        if candidate.get('event')=='board_changed' and candidate.get('revision')==1:
                            event=candidate; break
                    check(event=={'event':'board_changed','room_id':rid,'revision':1},'WebSocket event is a private-state-free revision hint')
                # Reconnect with the same authenticated account, fetch new canonical state.
                resumed=request(board+'?after_revision=0',b_token)
                check(resumed['revision']==1 and resumed['you']==b and resumed['replay']['frames']==result['replay']['frames'],'Reconnect gets same replay and correct private hand')
                check(request('profiles/me/match-history/',b_token)[0]['room_id']==rid,'Personal history includes the resumed room')
                request('account/reports/',a_token,{'user_id':c,'reason':'other','detail':'Synthetic QA report'},expected=201)
                check(len(request('account/reports/',a_token))==1 and not request('account/reports/',c_token),'Report is private to reporter')
                deletion=request('account/deletion-request/',a_token,{'action':'request','password':password,'confirmation':'DELETE'})
                check(deletion['state']=='pending' and deletion['automatic_erasure'] is False,'Deletion request queues without erasing data')
                check(request('account/deletion-request/',a_token,{'action':'cancel','password':password,'confirmation':'CANCEL'})['state']=='cancelled','Deletion request may be cancelled')
                check(request('wallet/',a_token)['balance']==5000,'Test account wallet preserved')
                print(f'LIVE SMOKE: {checks} checks passed',flush=True)
            except BaseException:
                log.flush();log.seek(0)
                print(log.read()[-5000:])
                raise
            finally:
                server.terminate()
                try: server.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    server.kill(); server.wait()

if __name__=='__main__':
    main()
