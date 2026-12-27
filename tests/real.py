"""Runs the real program against servers opened here, and compares its list with netstat.
Usage: python tests/real.py bport.exe"""
import os,subprocess,sys,time
X=os.path.abspath(sys.argv[1])
def run(*a,inp=None):
    r=subprocess.run([X,*a],input=inp,capture_output=True,text=True,encoding='utf8',timeout=30); return r.returncode,r.stdout+r.stderr
def server(v6=False,port=0):
    code="import socket,time;s=socket.socket(socket.AF_INET%s);s.bind(('%s',%d));s.listen();print(s.getsockname()[1],flush=True);time.sleep(120)"%((("6","::1") if v6 else ("","127.0.0.1"))+(int(port),))
    p=subprocess.Popen([sys.executable,"-c",code],stdout=subprocess.PIPE,text=True); return p,p.stdout.readline().strip()
ok=True
def chk(n,c,extra=''):
    global ok; ok&=bool(c); print('OK ' if c else 'BAD',n,extra if not c else '')
p,port=server(); q,port6=server(True); a,both=server(); b,_=server(True,both)
try:
    c,o=run(port); chk('show',c==0 and str(p.pid) in o and 'python' in o and 'this PC only' in o,o)
    c,o=run(port6); chk('show ipv6',c==0 and str(q.pid) in o,o)
    c,o=run('kill',port,inp='n\n'); chk('answer no keeps it',c==1 and p.poll() is None,o)
    c,o=run('kill',port,inp=''); chk('no answer keeps it',c==1 and p.poll() is None,o)
    c,o=run('kill',port,inp='y\n'); time.sleep(.3); chk('answer yes closes it',c==0 and p.poll() is not None,o)
    chk('the other one is untouched',q.poll() is None)
    c,o=run(port); chk('now free',c==1 and 'free' in o,o)
    c,o=run('kill',port6,'-y'); time.sleep(.3); chk('kill -y ipv6',c==0 and q.poll() is not None,o)
    c,o=run('kill',both,inp='y\nn\n'); time.sleep(.3); chk('two programs, one answer each',c==1 and (a.poll() is None)!=(b.poll() is None),o)
    c,o=run('kill','135',inp='n\n'); chk('Windows port refused',c==1 and 'left alone' in o or 'denied' in o,o); print('   ',o.strip())
    c,o=run('kill','abc'); chk('wrong args',c==2,o)
finally:
    for x in (p,q,a,b):
        if x.poll() is None: x.kill()
c,o=run('--all'); mine={(l.split()[1],int(l.split()[0]),int(l.split()[2])) for l in o.splitlines()[1:]}
n=subprocess.run(['netstat','-ano'],capture_output=True,text=True,errors='replace').stdout
ref=set()
for l in n.splitlines():
    f=l.split()
    if len(f)==5 and f[0]=='TCP' and f[2].endswith(':0'): ref.add(('TCP',int(f[1].rsplit(':',1)[1]),int(f[4])))
    if len(f)==4 and f[0]=='UDP': ref.add(('UDP',int(f[1].rsplit(':',1)[1]),int(f[3])))
chk('same as netstat (%d)'%len(ref),len(mine^ref)<=2,sorted(mine^ref)[:10]); print('   differences:',len(mine^ref))
t=time.perf_counter(); run(); print('   time %.0f ms'%((time.perf_counter()-t)*1000))
print('unknown names:',o.count('unknown'))
sys.exit(0 if ok else 1)
