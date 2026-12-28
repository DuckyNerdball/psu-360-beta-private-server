"""What a computer partner is seen to hold: cardbot.py with every 0105 read as the game reads it (added 2026-12-25). Story partner cards (added 2026-12-24). usage: cardbot.py <account> <rows> <mission> <rank> earn | use | gone
earn: finish The Mask 2 Story, the card comes. use: logged in again it is still listed; invited, they sit in the party, come into an ordinary mission, their swing hurts an enemy (and only that),
an enemy's hit on them counts (since 2026-12-27; before, nothing hurt them). gone: the card is not listed and the invite is refused."""
import sys; HOW=sys.argv.pop()
_s=open('E:/psu-work/lumia/scenes/tools/trialbot.py',encoding='utf-8').read(); exec(_s[_s.index('import re\n'):_s.index('NAT=None')])
bad=0
def check(what,good):
    global bad; print(('ok   ' if good else 'BAD  ')+what); bad+=not good
import json,os
FALL=not os.environ.get('PSU_SHEETS') and next((r['value'] for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','damage_rules.json'),encoding='utf-8'))['rows'] if r['id']=='partners_fall'),0)==1      # creatures' hits on them count (added 2026-12-27)
LIST={}
LOOKS=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'looks.json')))      # the game's own look table (828F8754 +0x17C) for the weapons partners carry: code -> [number, model, texture]
def as_game(p,runs=True):
    """The equip data the game takes out of a 0105. 82218568 turns the bytes round where the packet's size says the data is; 82236888 reads it where the one who runs the character has it:
    its own player and its computer partners at +0x3C (8223D3B0), another machine's character at +0x40 (8223D2C8). Returns (number of the look, what is seen)."""
    size=struct.unpack_from('<I',p,0)[0]; b=bytearray(p[:size])+bytes(0x60); at=0x3C if size<0x4D else 0x40; d=0x3C if runs else 0x40
    b[at:at+4]=b[at:at+4][::-1]
    for k in range(at+4,at+12,2): b[k:k+2]=b[k:k+2][::-1]
    if runs and p[0x37]: return None,'nothing: +0x37 is not 0, the other way in (82239BC0)'
    return b[d+15],b[d:d+16].hex(' ')
def held(p,code,runs=True):
    n,why=as_game(p,runs); want=LOOKS.get(code)
    if n is None: return False,why
    if want and n==want[0]: return True,'its own model %d'%want[1]
    return False,'look number %d is none of its own: %s is seen (%s)'%(n,'a plain sword, saber or handgun',why)
def cards():      # as the game holds them: the last list the server sent (1501), which comes with every place entered and with a new card
    for p in seen:
        if cmd(p)=='1501':
            LIST.clear()
            for i in range(struct.unpack_from('<I',p,0x2C)[0]): a=0x30+i*0x1D8; LIST[struct.unpack_from('<I',p,a+0x48)[0]]=p[a:a+0x40].decode('utf-16le').split('\0')[0]
    return dict(LIST)
def says(): return [t for p in seen for t in [bytes(p[0x2C:]).decode('utf-16le','ignore')] if 'arty' in t or 'card' in t]
def seats():
    p=next((p for p in reversed(seen) if cmd(p)=='1005'),None)
    return {} if p is None else {i:(p[len(p)-0x6D4+0x2C+i*0xC0+0x54] if 0 else None) for i in range(6)}
CARD=0x7D000019
WHO=int(os.environ.get('PARTNER',25)); HOW,SUVTEST=('use',True) if HOW=='suv' else (HOW,False)
if SUVTEST: CARD=0x7D000000|WHO
PERSON=next(p['name'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','story_partners.json'),encoding='utf-8'))['people'] if p['npc']==(WHO if SUVTEST else 25))
BAG,BAGN=0xC0,0x2C
def invite():
    del seen[:]; q=packet(0x10,0x1B,112); struct.pack_into('<I',q,0x2C,CARD); g.sendall(q); quiet(.5)
if HOW=='earn':
    check('no card before: %s'%cards(),CARD not in cards())
    enter(1,None); del seen[:]; q=packet(8,7,60); q[0x2C:0x36]=struct.pack('<IHHH',200000,2,5,2); g.sendall(q); end=time.time()+20
    while time.time()<end and not any('Laia' in t for t in says()): quiet(.3)      # MongoDB may be slow on a busy machine; the server gives the card when it has answered (losebot.py: also when it is stopped before)
    quiet(.5); check('told about the card',any('Laia' in t for t in says())); check('in the list: %s'%cards(),cards().get(CARD)=='Laia Martinez')
def fight(who):
    enter(1,None); z=next(p for p in reversed(seen) if cmd(p)=='020F'); R,O,t,size=zone(z)
    e=sorted((x for x in part('Enemies') if x['block']==1),key=lambda x:x['_id'])[0]; X,Y,Z=e['x'],e['y'],e['z']; RS,HA,HS=0x68,0x38,0x50; objs={}
    def res(): return [(struct.unpack_from('<I',p,0x30+i*RS+0x14)[0],struct.unpack_from('<I',p,0x30+i*RS+0x18)[0],struct.unpack_from('<I',p,0x30+i*RS+4)[0],struct.unpack_from('<I',p,0x30+i*RS+0x3C)[0]) for p in seen if cmd(p)=='0E07' for i in range(struct.unpack_from('<I',p,0x2C)[0])]
    def swing(gid,x,z_):
        q=packet(1,2,92); struct.pack_into('<I',q,0x2C,gid); q[0x34]=2; struct.pack_into('<3f',q,0x3C,x,Y,z_); g.sendall(q)
    def one(a,b):
        del seen[:]; q=bytearray(HA+HS); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[5]=0; q[6]=2; struct.pack_into('<I',q,0x2C,1); struct.pack_into('<II',q,HA+0xC,a,b); g.sendall(q); quiet(.4); return res()
    for npc,gid,want in who:
        n='npc %d: '%npc; check(n+'the block\'s script calls them',any(any(w[i]==2 and w[i+1]==npc and 183 in w[i:i+14] for i in range(len(w)-1)) for r,(w,l) in R.items()))
        del seen[:]; q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',npc); g.sendall(q); quiet(.3); A=next((p for p in seen if cmd(p)=='100F'),None)
        objs[npc]=struct.unpack_from('<I',A,0x30)[0] if A else None; check(n+'seat %s, a body of their own'%(A and A[0x2F]),A is not None and A[0x2F]==want and list(objs.values()).count(objs[npc])==1)
    def bagof(npc):      # the partner's own bag as the game gets it (0A04): [(slot, item id, code)]
        b=next((p for p in seen if cmd(p)=='0A04'),None)
        return [] if b is None else [(i,struct.unpack_from('<I',b,BAG+i*0x24+4)[0],bytes(b[BAG+i*0x24+8:BAG+i*0x24+8+4]).hex()) for i in range(b[BAGN])]
    def heals(npc,gid):      # their Resta on the player (added 2026-12-24): only hurt, up and near
        ME=struct.unpack_from('<H',next(p for p in reversed(seen) if cmd(p)=='0105'),8)[0]
        def at(x,z_): q=packet(5,3,100); q[0x2C:0x30]=struct.pack('<I',GID); q[0x44:0x50]=struct.pack('<3f',x,Y,z_); g.sendall(q); quiet(.1)
        def cast(x,z_): del seen[:]; swing(gid,x,z_); quiet(.5); return [x for x in res() if x[1]==ME]
        at(X,Z); r=cast(X,Z); check('npc %d: at full health their Resta does nothing: %s'%(npc,r),not r)
        hp=None
        for k in range(12):
            r=[x for x in one(0x401,ME) if x[2]]
            if r: hp=r[0][3]; break
        check('an enemy hurt the player, %s left'%hp,bool(hp))
        at(X+3000,Z); r=cast(X,Z); check('npc %d: too far away it does nothing: %s'%(npc,r),not r); at(X,Z)
        r=[x for x in cast(X,Z) if x[0]!=0xFFFFFFFF]      # a burn or poison may tick at the same moment (2026-12-27)
        check('npc %d heals the player for %s, %s HP now%s'%(npc,r and r[0][2],r and r[0][3],'' if len(r)==1 and r[0][3]>hp else ' (before it %s; what came: %s)'%(hp,r)),len(r)==1 and r[0][0]==objs[npc] and r[0][2]>0 and r[0][3]>hp)
        for k in range(400):
            r=one2(0x401,ME)
            if r and r[-1][3]==0: break
        check('the player is down',bool(r) and r[-1][3]==0); quiet(.4); r=cast(X,Z); check('npc %d: Resta does not raise a player who is down: %s'%(npc,r),not r)
    def one2(a,b):      # 20 blows at once
        del seen[:]; n=20; q=bytearray(HA+HS*n); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[5]=0; q[6]=2; struct.pack_into('<I',q,0x2C,n)
        for i in range(n): struct.pack_into('<II',q,HA+i*HS+0xC,a,b)
        g.sendall(q); quiet(.25); return res()
    def weapons(npc,gid,want):      # each weapon of theirs asked for as the game's partner brain asks (82246358), answered under their id, and it hurts (added 2026-12-24)
        del seen[:]; q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',npc); g.sendall(q); quiet(.5); raw=bagof(npc); bag=[x for x in raw if x[2].startswith('01')]
        if not bag: print('   raw bag',raw[:6],sorted({cmd(p) for p in seen}))
        check('npc %d carries %d weapons: %s'%(npc,len(bag),[x[2] for x in bag]),len(bag)>=want)
        came=[p for p in seen if cmd(p)=='0105' and struct.unpack_from('<I',p,0x2C)[0]==gid and p[0x36] not in(2,8)]; good=[held(p,next((c for s_,i_,c in bag if i_==struct.unpack_from('<I',p,0x38)[0]),'')) for p in came]
        check('npc %d comes with %s in hand, seen as %s'%(npc,len(came),[x[1] for x in good]),bool(good) and all(x[0] for x in good))
        for slot,id_,code in bag[1:]+bag[:1]:
            del seen[:]; q=packet(1,5,0x4C); struct.pack_into('<I',q,0x2C,gid); q[0x34]=slot; q[0x35]=1; q[0x37]=1; struct.pack_into('<I',q,0x38,id_); g.sendall(q); quiet(.3)
            a=[p for p in seen if cmd(p)=='0105']; ok=len(a)==1 and struct.unpack_from('<I',a[0],0x2C)[0]==gid and a[0][0x35]==1 and struct.unpack_from('<I',a[0],0x38)[0]==id_
            if ok: look=held(a[0],code); check('npc %d takes %s, seen as %s; %d bytes, bag place %d'%(npc,code,look[1],len(a[0]),a[0][0x34]),look[0] and a[0][0x34]==slot)
            if code[2:4] in('18','19') and npc!=42: check('npc %d takes the wand %s'%(npc,code),ok); heals(npc,gid); continue
            if code[2:4] in('18','19'): check('npc %d takes the wand %s'%(npc,code),ok); continue
            d=0
            for k in range(6):
                del seen[:]; swing(gid,X,Z); quiet(.45); d+=sum(x[2] for x in res())
                if d: break
            check('npc %d takes %s and it hurts for %d'%(npc,code,d),ok and d>0)
        del seen[:]; q=packet(1,5,0x4C); struct.pack_into('<I',q,0x2C,gid); q[0x35]=1; q[0x37]=1; struct.pack_into('<I',q,0x38,0x7777); g.sendall(q); quiet(.3); check('npc %d: a weapon that is not theirs is not taken'%npc,not any(cmd(p)=='0105' for p in seen))
    BEASTS={r['npc']:r['type'] for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','nanoblast.json'),encoding='utf-8'))['partners']}
    def nano(npc,gid):      # a Beast's nanoblast, called as their brain calls it, its blows as the leader's game reports them: 0 and 1 in the weapon's place (added 2026-12-27, LobbyNanoblast.cs)
        row=next(r for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','nanoblast.json'),encoding='utf-8'))['rows'] if r['type']==BEASTS[npc])
        del seen[:]; q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',npc); g.sendall(q); quiet(.6); objs[npc]=struct.unpack_from('<I',next(p for p in seen if cmd(p)=='100F'),0x30)[0]; b=next(p for p in seen if cmd(p)=='0201')
        check('npc %d comes with badge %d'%(npc,row['badge']),any(b[i+0x40]==3 and b[i+0x64]==row['badge'] for i in range(0x2C,len(b)-0x114,4)))
        def ask(kind,arg=0): del seen[:]; q=packet(1,0x10,0x3C); struct.pack_into('<II',q,0x2C,gid,objs[npc]); q[0x34]=kind; struct.pack_into('<I',q,0x38,arg); g.sendall(q); quiet(.4); return [(cmd(p),p[0x34]) for p in seen if cmd(p) in('0111','0102','0112') and struct.unpack_from('<I',p,0x2C)[0]==gid]
        def blow(word,n=10):
            v=[]
            for k in range(n): del seen[:]; q=bytearray(HA+HS); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[6]=2; struct.pack_into('<I',q,0x2C,1); struct.pack_into('<III',q,HA+0xC,objs[npc],0x401+k%3,word); g.sendall(q); quiet(.12); v+=[x[2] for x in res() if x[0]==objs[npc] and x[2]]
            return sorted(v)
        gauge=lambda: next((struct.unpack_from('<H',p,0x3C)[0] for p in reversed(seen) if cmd(p)=='0115' and struct.unpack_from('<I',p,0x2C)[0]==gid),None)
        r=ask(1); check('npc %d: refused with an empty gauge: %s'%(npc,r),r==[('0111',0)]); plain=blow(0xFFFFFFFF); full=0; n=0
        while full<10000 and n<700: swing(gid,X,Z); n+=1; quiet(.37); full=gauge() or full; seen[:]=seen[-4:]
        check('npc %d: their own hits fill it, %d after %d swings'%(npc,full,n),full==10000); r=ask(1); check('npc %d changes for %d seconds: %s, the gauge %s'%(npc,row['aoti'][19],r,gauge()),r==[('0112',row['aoti'][19]),('0102',0x11)] and gauge()==0)
        one,two=blow(0),blow(1); check('npc %d strikes as a beast: %s and %s, bare %s'%(npc,one[:4],two[:4],plain[:3]),one and two and two[len(two)//2]>one[len(one)//2]>(plain or [0])[-1]); del seen[:]; swing(gid,X,Z); quiet(.5); check('npc %d: no weapon of theirs strikes meanwhile'%npc,not [x for x in res() if x[0]==objs[npc]])
        r=ask(6); check('npc %d: an end asked for is answered: %s'%(npc,r),r==[('0111',2)])
    def suv(npc,gid):      # their shield and SUV unit told, a gauge of their own, the call as their brain sends it, the hits as the leader's game reports them (added 2026-12-27, LobbySuv.cs)
        sheet=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','suv.json'),encoding='utf-8')); kit=next(r for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','partner_armour.json'),encoding='utf-8'))['rows'] if r['npc']==npc)['items']; low=sorted((c for c in kit if c[:2]=='02'),key=lambda c: int(c[4:6],16)); gear={'unit':next(c for c in kit if c[:2]=='08'),'shield':low[min(1,len(low)-1)]}; row=next(r for r in sheet['rows'] if r['code']==gear['unit'])
        del seen[:]; q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',npc); g.sendall(q); quiet(.6); held_=bagof(npc); codes=[x[2] for x in held_]; put=[next((c for s_,i_,c in held_ if i_==struct.unpack_from('<I',p,0x38)[0]),'') for p in seen if cmd(p)=='0105' and p[0x36]==2]; seven=[p[0x43] for p in seen if cmd(p)=='0105' and p[0x36] in(2,8)]; objs[npc]=struct.unpack_from('<I',next(p for p in seen if cmd(p)=='100F'),0x30)[0]
        check('npc %d wears %s and %s, the game is told number %s'%(npc,gear['shield'],row['name'],seven),put==[gear['shield']] and all(c in codes for c in kit) and seven==[row['number']]*2)
        def ask(kind): del seen[:]; q=packet(1,0x10,0x3C); struct.pack_into('<II',q,0x2C,gid,objs[npc]); q[0x34]=kind; g.sendall(q); quiet(.4); return [(cmd(p),p[0x34]) for p in seen if cmd(p) in('0111','0102') and struct.unpack_from('<I',p,0x2C)[0]==gid]
        r=ask(1); check('npc %d: refused with an empty gauge: %s'%(npc,r),r==[('0111',0)]); full=0; n=0
        gauge=lambda: next((struct.unpack_from('<H',p,0x3C)[0] for p in reversed(seen) if cmd(p)=='0115' and struct.unpack_from('<I',p,0x2C)[0]==gid),None)
        plain=[x[2] for k in range(6) for x in strike(objs[npc],0x401+k%3) if x[2]]      # such a hit without a call
        while full<10000 and n<700:
            swing(gid,X,Z); n+=1
            quiet(.37); full=gauge() or full; seen[:]=seen[-4:]      # a partner's swings count about three times a second
        check('npc %d: their own hits fill it, %d after %d swings'%(npc,full,n),full==10000); r=ask(1); check('npc %d: the call is seen: %s, the gauge %s'%(npc,r,gauge()),r==[('0102',0x13)] and gauge()==0)
        got=[]
        for k in range(12): got+=[x[2] for x in strike(objs[npc],0x401+k%3)]
        check('npc %d: it strikes as theirs: %s, %s without a call'%(npc,got[:8],sorted(set(plain))),len([d for d in got if d])>=4 and min(d for d in got if d)>max(plain or [0])); r=ask(6); check('npc %d: an end asked for is answered: %s'%(npc,r),r==[('0111',5)])
    def strike(a,b): del seen[:]; q=bytearray(HA+HS); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[6]=2; struct.pack_into('<I',q,0x2C,1); struct.pack_into('<III',q,HA+0xC,a,b,0xFFFFFFFF); g.sendall(q); quiet(.12); return [x for x in res() if x[0]==a]
    def line(kind,gid,by,text='Go!'):      # one 0304 as the game sends it; what comes back: [(kind, id, text)]
        b=(text+'\0').encode('utf-16le'); q=packet(3,4,(0x44+len(b)+3)&~3); q[0x2C:0x30]=bytes.fromhex(kind); struct.pack_into('<I',q,0x30,gid); q[0x3F]=len(text)+1; q[0x41]=by; q[0x44:0x44+len(b)]=b
        del seen[:]; g.sendall(q); quiet(.35); return [(p[0x2C:0x30].hex(),struct.unpack_from('<I',p,0x30)[0],bytes(p[0x44:]).decode('utf-16le','ignore').split('\0')[0]) for p in seen if cmd(p)=='0304']
    for npc,gid,want in who: r=line('00001e00',gid,2); check('npc %d: their own line comes back as theirs: %s'%(npc,r),r==[('00001e00',gid,'Go!')])
    r=line('00000000',0,2,'If it weren\'t for the SEED...'); check('a script\'s line that names nobody is the partner\'s: %s'%r,len(r)==1 and r[0][:2]==('00001e00',who[-1][1]))
    r=line('00001200',GID,0,'hello'); check('what the player types is still the player\'s: %s'%r,r==[('00001200',GID,'hello')])
    r=line('00001e00',99,2); check('a line by someone who isn\'t here is not lost, as before: %s'%r,r==[('00001200',GID,'Go!')])
    for npc,gid,want in who:
        n='npc %d: '%npc; total=0; pp=False
        for k in range(8):
            del seen[:]; swing(gid,X,Z); quiet(.6); r=res(); total+=sum(x[2] for x in r); pp|=any(cmd(p)=='0105' for p in seen)
            if any(x[0] not in(objs[npc],0xFFFFFFFF) or x[1]<0x401 for x in r): check(n+'the hit is theirs, on an enemy: %s'%r,False)
        check(n+'8 swings did %d damage, and cost the player no PP'%total,total>0 and not pp)
        quiet(.6); del seen[:]; swing(gid,X+5000,Z+5000); quiet(.5); r=[x for x in res() if x[0]!=0xFFFFFFFF]; check(n+'a swing far from every enemy hits nothing: %s'%r,not r)
        if npc!=42:
            r=one(0x401,objs[npc]); check(n+'an enemy\'s hit on them is answered: %s'%[(x[2],x[3]) for x in r if x[1]==objs[npc]],len([x for x in r if x[0]==0x401 and x[1]==objs[npc]])==1 if FALL else all(x[2]==0 for x in r))
            r=one(objs[npc],struct.unpack_from('<H',next(p for p in reversed(seen) if cmd(p)=='0E07'),8)[0]); check(n+'theirs on the player does nothing: %s'%[x[2] for x in r],all(x[2]==0 for x in r))
        if SUVTEST and npc in BEASTS: nano(npc,gid); continue
        if SUVTEST: suv(npc,gid); continue
        if HOW in('use','mag'): weapons(npc,gid,3 if npc!=42 else 2)
if HOW=='mag':
    M=[k for k in cards() if k>>24==0x7E]; check('the mag\'s card is still in the list: %s'%cards(),len(M)==1)
    del seen[:]; q=packet(0x10,0x1B,112); struct.pack_into('<I',q,0x2C,M[0] if M else 0); g.sendall(q); P=[]
    for _ in range(40):      # until it is there, ten seconds at most (2026-12-27: half a second was too short under load)
        quiet(.25); P=[p for p in seen if cmd(p)=='1005']
        if P: break
    check('it joins the party at once, without giving its card again',len(P)==1 and 'Partner machine'.encode('utf-16le') in bytes(P[0]))
    invite(); check('Laia joins beside it',any(cmd(p)=='1005' for p in seen)); fight(((42,43,5),(25,26,4)))
if HOW=='gone':
    check('not in the list: %s'%cards(),CARD not in cards()); invite(); check('the invite is refused',any(cmd(p)=='100C' for p in seen) and not any(cmd(p)=='1005' for p in seen))
if HOW=='use':
    check('still in the list after logging in again: %s'%cards(),cards().get(CARD)==PERSON)
    invite(); P=[p for p in seen if cmd(p)=='1005']; check('the party list goes out',len(P)==1)
    if P: check('she is in it, as a computer partner in the seat after the player',PERSON[:4].encode('utf-16le') in bytes(P[0]))
    invite(); check('a second invite changes nothing',not any(cmd(p)=='1005' for p in seen))
    fight(((WHO,WHO+1,4),) if SUVTEST else ((25,26,4),))
print('PASS' if not bad else 'FAIL','cards',HOW)
