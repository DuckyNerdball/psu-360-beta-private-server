"""Story partners who fall, in every block of a story (added 2026-12-27; server/Servers/LobbyPartnerUp.cs, damage_rules partners_fall 1). fallrun.sh starts it. usage: fallbot.py <account> <rows> <mission> <rank>
In every block, as the game does it: the scene's people come and go, the block's partners come; a creature's blows, reported by the leader's game, bring them down; then
a: the scene begins, their brain asks at once (0110 kind 4) and they get up; b: down again, the script calls them anew (080C): they come back lying and get up at an ask; c: down again, the player goes on: in turn they come into the next block
lying and get up there, or they are asked for on the way and come up and well; d: down as the mission ends, and asked for after it. Once a story nobody asks: the server lets them up after 25 seconds. MODE=normal: nobody falls, health goes along."""
import os,sys
_s=open('E:/psu-work/lumia/scenes/tools/trialbot.py',encoding='utf-8').read(); exec(_s[_s.index('import re\n'):_s.index('NAT=None')])
MODE=os.environ.get('MODE','fall'); ROWS=json.load(open(T+'../sheets/story_scenes.json',encoding='utf-8'))['rows']; TE=json.load(open(T+'../sheets/story_partners.json',encoding='utf-8'))['rows']; bad=0; done={}
def ok(kind,what,good):
    global bad; done[kind]=done.get(kind,0)+1
    if not good: bad+=1; print('!! block',n,kind,what)
def cast(kind,n):
    o=[]
    for x in ROWS:
        if x['kind']==kind and x['place']=='%s-%d'%(sl,n): o+=[c['npc'] if isinstance(c,dict) else c for c in json.load(open(W+'out/scripts/%s.json'%x['script'],encoding='utf-8'))['cast']]
    return list(dict.fromkeys(o))
def call(npc,wait=.12):
    """080C: the script calls a partner. (seat, body) or None"""
    q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',npc); g.sendall(q); quiet(wait)
    f=lambda: next((p for p in reversed(seen) if cmd(p)=='100F' and struct.unpack_from('<H',p,0x2C)[0]==npc),None); p=f()
    if not p: quiet(1); p=f()      # a busy PC
    return (p[0x2F],struct.unpack_from('<I',p,0x30)[0]) if p else None
def told(lid): return [(struct.unpack_from('<I',p,0x30)[0],struct.unpack_from('<I',p,0x38)[0]) for p in seen if cmd(p)=='0E09' and struct.unpack_from('<I',p,0x2C)[0]==lid]
def ask(npc,lid,wait=.25): del seen[:]; q=packet(1,0x10,0x3C); struct.pack_into('<II',q,0x2C,npc+1,lid); q[0x34]=4; g.sendall(q); quiet(wait); t=told(lid); return t[1:] if len(t)==2 and t[0]==(0x20000,0) else t      # the clock may say once more that they lie, before
def blows(a,t,k=20):
    del seen[:]; HA,HS=0x38,0x50; q=bytearray(HA+HS*k); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[6]=2; struct.pack_into('<I',q,0x2C,k)
    for i in range(k): struct.pack_into('<III',q,HA+i*HS+0xC,a,t,1)
    g.sendall(q); quiet(.06)
    return [(struct.unpack_from('<I',p,0x30+i*0x68+4)[0],struct.unpack_from('<I',p,0x30+i*0x68+0x3C)[0],struct.unpack_from('<I',p,0x30+i*0x68+0x34)[0]) for p in seen if cmd(p)=='0E07' for i in range(struct.unpack_from('<I',p,0x2C)[0]) if struct.unpack_from('<I',p,0x30+i*0x68+0x18)[0]==t]
def fell(npc,lid):
    """a creature of this block strikes them until they lie; None: the block has none"""
    if FOE is None: return None
    empty=0
    for k in range(400):
        r=blows(FOE if k<60 else 0x401+k%12,lid)
        if any(x[1]==0 and x[2]&0x20000 for x in r): return True
        empty=0 if r else empty+1
        if empty>5 and k<60: return False
    return False
def foe():
    """a creature that stands in this block and hurts (some only cast, some have none of the numbers)"""
    if not here: return None
    lid=next(iter(here.values()))[1]
    for e in list(range(0x401,0x412)):
        if any(x[0] for x in blows(e,lid,8)): return e
    return None
lying={}; waited=False; full={}; went={}; total={'falls':0,'blocks':0,'with partners':0,'by scene':0}
for n in range(1,len(blocks)+1):
    del seen[:]; got=enter(n,None if n==1 else 0); total['blocks']+=1; sc=cast('script',n); team=next((x['npcs'] for x in TE if x['mission']==NAME and x['block']==n),[]); onward=any(x['kind']=='script' and x.get('then')=='next' and x['place']=='%s-%d'%(sl,n) for x in ROWS)
    late=n%2==0 and lying      # c, second way: the ask leaves the game while the player is between two blocks
    if late:
        for npc,lid in list(lying.items()): r=ask(npc,lid); ok('c: asked for between two blocks',(npc,r),len(r)==1 and r[0][0]==0 and r[0][1]>0); del lying[npc]
    if len(sc)<=5:
        for c in sc:
            r=call(c)
            if r: q=packet(0x10,7,0x70); q[0x2C]=r[0]; g.sendall(q); quiet(.03)
    if onward: print('block',n,'only a scene:',sc,'lying before it',list(lying)); continue      # they are called again in the next one, with the health they had
    del seen[:]; here={}
    for npc in team:
        r=call(npc)
        if not r: ok('come','partner %d never comes'%npc,False); continue
        here[npc]=r
    if not here: continue
    total['with partners']+=1; end=time.time()+1.4
    while time.time()<end: quiet(.2)
    for npc,(seat,lid) in here.items():
        t=told(lid)
        if npc in lying: ok('c: comes in lying',(npc,t),bool(t) and t[-1]==(0x20000,0)); 
        elif npc in went: ok('health goes along',(npc,t,went[npc]),(not t) if went[npc]==full.get(npc) else bool(t) and t[-1]==(0,went[npc]))
        else: ok('comes in well',(npc,t),not t or t[-1][1]>0)
    FOE=foe()
    for npc,(seat,lid) in list(here.items()):
        if npc in lying:
            if not waited and n>2:
                waited=True; del seen[:]; end=time.time()+27
                while time.time()<end: quiet(.5)
                for x in [x for x in lying if x in here]: t=told(here[x][1]); ok('net: nobody asks',(x,t),any(v[0]==0 and v[1]>0 for v in t)); del lying[x]; full[x]=max([v[1] for v in t]+[0])
                continue
            r=ask(npc,lid); ok('c: asks in the next block',(npc,r),len(r)==1 and r[0][0]==0 and r[0][1]>0); del lying[npc]
            if r: full[npc]=r[0][1]
    went={}
    if FOE is None: print('block',n,'partners',list(here),'no creature'); continue
    if MODE=='normal':
        for npc,(seat,lid) in here.items():
            r=blows(FOE,lid,3); left=[x[1] for x in r]; ok('struck',(npc,r),bool(r) and all(0<=x<100000 for x in left)); went[npc]=left[-1] if left else None
            if went[npc]==0: del went[npc]; ask(npc,lid)
        print('block',n,'partners',list(here),'health left',went); continue
    for npc,(seat,lid) in here.items(): d=fell(npc,lid); ok('falls',(npc,d),d is True); total['falls']+=bool(d)
    # a: the scene begins, every brain asks at once
    for npc,(seat,lid) in here.items(): r=ask(npc,lid); ok('a: scene begins',(npc,r),len(r)==1 and r[0][0]==0 and r[0][1]>0); full[npc]=r[0][1] if r else 0
    for npc,(seat,lid) in here.items(): t=ask(npc,lid,.15); ok('a: asked again, told the same',(npc,t),len(t)==1 and t[0]==(0,full[npc]))
    # b: down, and the script moves them to a seat or calls them anew
    for npc,(seat,lid) in list(here.items()):
        d=fell(npc,lid); ok('falls',(npc,d),d is True); q=packet(0x10,7,0x70); q[0x2C]=seat; g.sendall(q); quiet(.05); del seen[:]; r=call(npc)
        if not r: ok('b: called anew','partner %d never comes'%npc,False); continue
        here[npc]=r; quiet(1.2); t=told(r[1]); ok('b: called anew, still lying',(npc,t),bool(t) and t[-1]==(0x20000,0)); a=ask(npc,r[1]); ok('b: and gets up',(npc,a),len(a)==1 and a[0][1]>0)
    last=n==len(blocks)
    for npc,(seat,lid) in here.items(): d=fell(npc,lid); ok('falls',(npc,d),d is True); lying[npc]=lid
    if last:      # d: the mission ends with them on the ground
        del seen[:]; q=packet(8,7,60); home=next(z for z in rows_of('zones') if z['id']==mission['finishTo'])
        for npc,(seat,lid) in here.items(): r=ask(npc,lid); ok('d: asked for as it ends',(npc,r),len(r)==1 and r[0][1]>0); fell(npc,lid)
        q[0x2C:0x30]=struct.pack('<I',home['quest']); q[0x30:0x36]=struct.pack('<HHH',home['zone'],home['map'],0); g.sendall(q); until(g,'0236')
        for npc,(seat,lid) in here.items(): r=ask(npc,lid); ok('d: asked for after it',(npc,r),len(r)==1 and r[0][1]>0)
    print('block',n,'partners',list(here),'creature %X'%FOE)
print(total,done); print('PASS' if not bad else 'FAIL',NAME,MODE,bad)
