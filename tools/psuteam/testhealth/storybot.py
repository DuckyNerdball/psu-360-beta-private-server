"""One player alone through a story with their own health going along (added 2026-12-27; server/Servers/LobbyOwnHealth.cs). testpartners/fallrun.sh with BOT=../testhealth/storybot. usage: storybot.py <account> <rows> <mission> <rank>
MODE=down: struck down in every block that has a creature, then on: into a block that opens with a scene or a play they come up and well (its routines wait for the player), into any other lying, and are asked whether to go back. MODE=hurt: with
what each block left them. What the game hears of its own character after each arrival must be what the next blow counts from."""
import os,sys
_s=open('E:/psu-work/lumia/scenes/tools/trialbot.py',encoding='utf-8').read(); exec(_s[_s.index('import re\n'):_s.index('NAT=None')])
MODE=os.environ.get('MODE','down'); ROWS=json.load(open(T+'../sheets/story_scenes.json',encoding='utf-8'))['rows']; bad=0; done={}; LID=0
def ok(kind,what,good):
    global bad; done[kind]=done.get(kind,0)+1
    if not good: bad+=1; print('!! block',n,kind,what)
def told(): return [(struct.unpack_from('<I',p,0x30)[0],struct.unpack_from('<I',p,0x38)[0]) for p in seen if cmd(p)=='0E09' and struct.unpack_from('<I',p,0x2C)[0]==LID]
def blows(a,k=20):
    del seen[:]; HA,HS=0x38,0x50; q=bytearray(HA+HS*k); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[6]=2; struct.pack_into('<I',q,0x2C,k)
    for i in range(k): struct.pack_into('<III',q,HA+i*HS+0xC,a,LID,1)
    g.sendall(q); quiet(.06); return [(struct.unpack_from('<I',p,0x30+i*0x68+4)[0],struct.unpack_from('<I',p,0x30+i*0x68+0x3C)[0],struct.unpack_from('<I',p,0x30+i*0x68+0x34)[0]) for p in seen if cmd(p)=='0E07' for i in range(struct.unpack_from('<I',p,0x2C)[0]) if struct.unpack_from('<I',p,0x30+i*0x68+0x18)[0]==LID and struct.unpack_from('<I',p,0x30+i*0x68+0x14)[0]==a]
def rest(t):
    end=time.time()+t
    while time.time()<end: quiet(.2)
hp=None; full=None
for n in range(1,len(blocks)+1):
    del seen[:]; enter(n,None if n==1 else 0); rest(1.4); t=told(); rows=[x for x in ROWS if x['place']=='%s-%d'%(sl,n) and x['kind'] in('script','play')]; ok('told on arrival',t,bool(t))
    if hp is None: ok('full at the start',t,bool(t) and t[-1][0]==0 and t[-1][1]>0); full=hp=t[-1][1] if t else 0
    elif hp>0: ok('comes in with what they had',(hp,t),bool(t) and t[-1]==(0,hp))
    elif rows: ok('lay, a scene or play begins: up and well',(t,[x['script'] for x in rows]),bool(t) and t[-1]==(0,full)); hp=full
    else:
        ok('comes in lying',t,bool(t) and t[-1]==(0x20000,0)); del seen[:]; q=packet(1,0x10,0x3C); struct.pack_into('<II',q,0x2C,GID,LID); q[0x34]=7; g.sendall(q); quiet(.4); ok('and is asked',[cmd(p) for p in seen],any(cmd(p)=='0111' and p[0x34]==3 for p in seen))
    foe=next((e for e in range(0x401,0x412) if any(x[0] or x[2]&0x20000 for x in blows(e,3))),None) if hp>0 else None
    if foe is None: print('block',n,'told',t[-1:],'scene' if rows else '','no creature' if hp>0 else 'lying'); hp=(t[-1][1] if t else hp) if hp else 0; continue
    last=None
    for _ in range(400 if MODE=='down' else 1):
        r=blows(foe,20 if MODE=='down' else 2)
        if r: last=r[-1][1]
        if last==0: break
    hp=last if last is not None else hp; print('block',n,'told',t[-1:],'scene' if rows else '','then left with',hp)
    if MODE!='down' and hp==0: hp=0
q=packet(8,7,60); home=next(z for z in rows_of('zones') if z['id']==mission['finishTo']); q[0x2C:0x30]=struct.pack('<I',home['quest']); q[0x30:0x36]=struct.pack('<HHH',home['zone'],home['map'],0); del seen[:]; g.sendall(q); until(g,'0236'); g.sendall(packet(8,0x15,44)); rest(1.2); t=told(); ok('nobody lies in the city',t,all(not x[0]&0x20000 for x in t))
print(done); print('PASS' if not bad else 'FAIL',NAME,MODE,bad)
