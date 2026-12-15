# -*- coding: utf-8 -*-
import sys; sys.path.insert(0,'work/card'); from make import *
import make, zlib
TB=[l.split('\t') for l in open('work/trans/battle_cards.tsv',encoding='utf-8').read().splitlines()[1:]]
M=np.load('work/card/mode.npy'); lumi=L3
RED=lambda a:(a[...,0]-np.maximum(a[...,1],a[...,2]))>13
# ── 조각 틀(찢긴 테두리 원본)
LIB=[]
for src,box,thr in ((M,(34,42,98,126),100),(M,(160,44,226,128),100),(R[0],(160,128,282,248),0),(M,(22,238,96,334),104),(M,(150,252,205,334),104),(M,(206,250,266,332),104),
                    (R[0],(184,340,268,440),0),(R[0],(324,342,412,440),0),(R[0],(408,342,514,458),0),(R[0],(508,336,612,446),0),(R[50],(92,178,220,310),0),(R[50],(246,178,390,312),0),(R[50],(414,180,548,310),0)):
    m,g=scrap(src,box,thr or None); ys,xs=np.where(m); m=nd.binary_erosion(m,2); LIB.append((m[ys.min():ys.max()+1,xs.min():xs.max()+1],g[ys.min():ys.max()+1,xs.min():xs.max()+1]))
STY=[('ink','mj'),('white','mj'),('mottle','go'),('glow','mj'),('emboss','bh'),('ink','bh'),('white','go'),('glow','go'),('mottle','mj'),('ink','go'),('emboss','go'),('glow','bt')]
def piece(ch,w,h,r,last):
    i=int(r.integers(len(LIB))); m,g=LIB[i]
    if r.random()<.5: m,g=m[:,::-1],g[:,::-1]
    if r.random()<.5: m,g=m[::-1],g[::-1]
    g=np.where(m,g,0).astype(np.float32); m2=cv2.resize(m.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)>.5; g2=cv2.resize(g,(w,h),interpolation=cv2.INTER_AREA)/np.maximum(cv2.resize(m.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA),.3)
    m2=np.pad(m2,5); g2=np.pad(g2,5)
    while True:
        k=int(r.integers(len(STY)))
        if k not in last: break
    last[:]=(last+[k])[-3:]; st,f=STY[k]
    tone=float(r.uniform(96,114)) if st in('ink','mottle','glow') else float(r.uniform(84,98))
    b=blank(m2,g2,int(r.integers(1<<30)),tone); sc=.74
    if ch in '・…':
        H,W=m2.shape; z=np.zeros((H*4,W*4),np.uint8)
        for fx in ((.5,) if ch=='・' else (.27,.5,.73)): cv2.circle(z,(int(W*4*fx),int(H*2)),int(min(H*.16,W*.085 if ch=='…' else W*.2)*4),255,-1)
        a=cv2.resize(z,(W,H),interpolation=cv2.INTER_AREA)/255.; return m2,np.where(m2,b*(1-a*.93)+18*a*.93,0)
    if ch in ',.!・…-': 
        sc={'!':.7,',':.22,'・':.2,'…':.14}.get(ch,.3)
    return m2,put(b,m2,ch,st if ch not in',・…' else 'ink',f,scale=sc,rot=float(r.uniform(-4,4)),seed=k)
FLOOR=np.array([.62,.34,.34],np.float32)                                # 새 조각 위 피는 글자가 읽힐 만큼 비침
UN=lambda s:sum({' ':.42,',':.45,'!':.5,'・':.5,'…':.9}.get(c,1) for c in s)
def line(s,x0,x1,y0,y1,size,align,r,last):
    """→ [(m,T,x,y)]"""
    u=UN(s); w=u*size; x={'l':x0,'r':x1-w,'m':(x0+x1-w)/2}[align]; o=[]
    for c in s:
        k={' ':.42,',':.45,'!':.5,'・':.5,'…':.9}.get(c,1)
        if c!=' ':
            hh=size*(1.08 if k==1 else (.62 if c in',・…' else 1.0)); hh=min(hh*r.uniform(.94,1.06),y1-y0); ww=size*k*r.uniform(.97,1.05); m,T=piece(c,int(ww),int(hh),r,last)
            free=(y1-y0)-hh; yy=y0+free*(.5 if k==1 else .85)+r.uniform(-1,1)*min(5,free/2); o.append((m,T,int(x-5),int(yy-5)))
        x+=k*size
    return o
BREAK={1:('연옥 연옥','또 연옥'),10:('토너먼트','1회전'),11:('토너먼트','2회전'),16:('판데모니움','망상'),17:('판 목숨,','사들인 힘'),21:('판데모니움','마을에서'),26:('정의와 위선과','대사신의 갑옷'),29:('기적의 소년','마르코 참전'),30:('우정이라 불리는','것의 형태'),39:('어디로도 갈 수','없는 혼'),43:('희망이 사라지지','않는 세계')}
GHOST={k:[(186,340,270,440)] for k in (4,23,30,16,22,32)}
def transmission(k,c,PU):
    """카드 k 의 핏자국 투과율(표시 좌표 3채널)과 옛 조각 자리"""
    sm=cv2.GaussianBlur(c,(0,0),1.0); d=lumi(c)-lumi(PU); L=lumi(sm); dark0=lumi(PU)<45
    red=((sm[...,0]-np.maximum(sm[...,1],sm[...,2]))>5.5)&~nd.binary_dilation(dark0,iterations=2)
    red=nd.binary_opening(red,iterations=1)
    blob=cv2.morphologyEx((L<15).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))>0; blob&=~dark0
    l,n=nd.label(nd.binary_dilation(blob,iterations=3)); keep=np.zeros_like(blob)
    for i in range(1,n+1):
        q=l==i
        if (red&nd.binary_dilation(q,iterations=3)).sum()>25: keep|=q
    blood=nd.binary_closing(red|(keep&(L<32)),iterations=2)
    neu=(cv2.GaussianBlur(np.abs(d),(0,0),1.5)>6)&~nd.binary_dilation(blood,iterations=2); neu=nd.binary_opening(neu,iterations=1)
    foot=nd.binary_fill_holes(nd.binary_closing(neu,iterations=7)); st=cv2.connectedComponentsWithStats(foot.astype(np.uint8))
    for i in range(1,st[0]):
        if st[2][i,4]<200: foot[st[1]==i]=False
    far=cv2.distanceTransform((~neu).astype(np.uint8),cv2.DIST_L2,5)>13; foot&=~(blood&far)            # 조각에서 먼 피 = 종이 위 피 그대로
    foot=nd.binary_opening(foot,iterations=2); foot=nd.binary_dilation(foot,iterations=4)
    for (x0,y0,x1,y1) in GHOST.get(k,()): foot[y0:y1,x0:x1]=True
    T=np.clip((c+2)/(PU+2),0,1.3)                                       # 종이 위 피 = 그대로
    # 옛 조각 위에 걸친 피: 조각이 종이보다 어두운 만큼 되돌리고(×1.3) 글자 무늬는 고르게
    S=np.clip(T*1.3,0,1.05); S=np.stack([cv2.medianBlur((S[...,i]*200).astype(np.uint8),23).astype(np.float32)/200 for i in range(3)],-1)
    core=nd.binary_dilation(blood,iterations=1); T=np.where(core[...,None],np.where(foot[...,None],S,T),1)
    w=foot&nd.binary_dilation(core,iterations=3); B=cv2.GaussianBlur(T.astype(np.float32),(0,0),1.0); T=np.where(w[...,None],B,T)
    return T.astype(np.float32),foot,blood
def same_group(k,box):
    """같은 자리 같은 조각을 가진 다른 카드들의 최빈 화소(핏자국 없는 밑그림)"""
    x0,y0,x1,y1=box; a=A[:,y0//2:y1//2,x0:x1]; s=[j for j in range(51) if (a[j]==a[k]).mean()>.45]
    v,b=mode(s); return up(rgb(v)),len(s)
def build(k):
    c8=R[k]; c=up(c8); out=c.copy(); row=TB[k]; r=np.random.default_rng(zlib.crc32(('%s|%s'%(row[3],row[5])).encode())); last=[]
    if row[5]=='BLACK/MATRIX': keep_title=True
    else: keep_title=False
    PU=make.PU.copy()
    if k==1:
        q=lumi(make.PU)<45; br=np.median(c[(lumi(c)<45)&q&(c[...,0]>c[...,2]+15)],0); PU[q]=br
    T,foot,blood=transmission(k,c,PU); reg=np.zeros((480,640),bool); last_=row[2]=='最終戦闘'
    if not keep_title: reg[126:336,:]=True; reg[248:336,:262]=False; reg[100:126,395 if len(row[2].split('章')[0])==3 else 345:]=True; 
    if last_: reg[:]=False
    else: reg[336:470,:]=True
    if keep_title: reg[:262]=False
    # 둘째 줄 조각이 勝利条件 위까지 내려온 경우 포함
    e=foot&reg; a=cv2.GaussianBlur(e.astype(np.float32),(0,0),1.0)[...,None]; out=out*(1-a)+PU*T*a; chg=a[...,0]>.01
    def paste(m,P,x,y,mul):
        nonlocal out,chg
        h,w=m.shape; X0,Y0=max(0,x),max(0,y); X1,Y1=min(640,x+w),min(480,y+h); m=m[Y0-y:Y1-y,X0-x:X1-x]; P=P[Y0-y:Y1-y,X0-x:X1-x]
        a=np.clip(cv2.GaussianBlur(m.astype(np.float32),(0,0),.6),0,1)[...,None]; q=out[Y0:Y1,X0:X1]; q[:]=q*(1-a)+P[...,None]*TINT*np.maximum(mul[Y0:Y1,X0:X1],FLOOR)*a; chg[Y0:Y1,X0:X1]|=a[...,0]>.01
    def head_T(box):
        u,n=same_group(k,box); t=np.clip((c+3)/(u+3),0,1.6); t=np.stack([cv2.medianBlur(t[...,i].astype(np.float32),3) for i in range(3)],-1); t[np.abs(c-u).max(-1)<5]=1; return t
    def redo(box,ch,style,font,thr,mul,src=None,**q):
        tone=q.pop('tone',None); m,g=scrap(src if src is not None else M,box,thr); P=put(blank(m,g,q.get('seed',0),tone),m,ch,style,font,**q); paste(m,P,box[0],box[1],mul)
    # 머리
    if row[2].startswith('第'):
        two=len(row[2].split('章')[0])==3; t=head_T((34,40,330,128)); redo((34,42,98,126),'제','ink','mj',100,t,seed=1,scale=.78,rot=1,wx=1.08)
        if two: redo(BOX2,'장','ink','bh',100,t,src=HEAD2,seed=2,scale=.74,tone=116)
        else: redo((160,44,226,128),'장','ink','bh',100,t,seed=2,scale=.74,tone=116)
    else:
        t=head_T((30,30,292,130)); src=HEADF if not last_ else R[50]
        for b,ch,(st,f) in zip(BOXF if not last_ else BOXL,'최종전투' if last_ else '자유전투',(('white','go'),('ink','mj'),('emboss','bh'),('mottle','go'))): redo(b,ch,st,f,100,t,src=src,seed=ord(ch)%97,scale=.74,tone=104 if st in('ink','mottle') else None)
    if not last_:
        t=head_T((20,238,268,334))
        for b,ch,st,f,q in (((22,238,96,334),'승','glow','mj',dict(seed=5,scale=.7,rot=3)),((94,250,152,332),'리','emboss','go',dict(seed=6,scale=.7,rot=-2)),((150,252,205,334),'조','ink','mj',dict(seed=7,scale=.74,rot=2)),((206,250,266,332),'건','mottle','go',dict(seed=8,scale=.72,rot=-1))): redo(b,ch,st,f,104,t,**q)
        s=row[7]
        if s=='적 전멸':                                                     # 하스피가 고른 «탈출» 시안의 조각 그대로
            for b,ch,st,f,at,q in (((184,340,268,440),'적','emboss','bh',(276,346),dict(seed=9,scale=.76,rot=-1)),((408,342,514,458),'전','glow','mj',(402,342),dict(seed=10,scale=.74)),((508,336,612,446),'멸','white','go',(506,338),dict(seed=11,scale=.76,rot=1))):
                m,g=scrap(R[0],b,None); P=put(blank(m,g,q['seed'],None),m,ch,st,f,**q); paste(m,P,at[0],at[1],T)
            s=''
        sz=min(92,545/UN(s)) if s else 0; r2=np.random.default_rng(zlib.crc32(s.encode())+3)
        for m,P,x,y in line(s,60,616,344,452,sz,'r',r2,[]): paste(m,P,x,y,T)
    if not keep_title:
        s=row[5]
        if last_:
            for b,ch,st,f in (((92,178,220,310),'신','white','mj'),((246,178,390,312),'세','ink','go'),((414,180,548,310),'기','glow','mj')): redo(b,ch,st,f,None,T,src=R[50],seed=ord(ch)%91,scale=.76,tone=108 if st!='white' else None)
        elif k in BREAK:
            a1,a2=BREAK[k]; z1=min(72,596/UN(a1)); z2=min(80,350/UN(a2))
            for m,P,x,y in line(a1,20,630,130,206,z1,'l',r,last)+line(a2,274,630,208,292,z2,'r',r,last): paste(m,P,x,y,T)
        else:
            u=UN(s); sz=min(112 if len(s)==1 else 98,590/u); y0,y1=(130,246) if sz>80 else (138,236)
            if len(s)==2: s=s[0]+'   '+s[1]
            xc=(40,625) if u>5 else (150,500)
            for m,P,x,y in line(s,*xc,y0,y1,sz,'m',r,last): paste(m,P,x,y,T)
    half=cv2.resize(np.clip(out,0,255),(640,240),interpolation=cv2.INTER_AREA); h=cv2.resize(chg.astype(np.float32),(640,240),interpolation=cv2.INTER_AREA)>0
    f=np.where(h[...,None],half,c8).astype(np.uint8)&np.array([0xF8,0xFC,0xF8],np.uint8); return f,foot,blood
g2=[k for k in range(51) if TB[k][2][:3] in('第10','第11','第12')]; gf=[k for k in range(51) if TB[k][2]=='自由戦闘']
HEAD2=rgb(mode(g2)[0]); HEADF=rgb(mode(gf)[0])
BOX2=(216,42,284,127)
BOXF=((30,41,97,123),(94,52,155,131),(153,30,228,126),(227,40,294,124)); BOXL=((35,38,98,126),(95,50,151,130),(151,32,218,127),(218,40,284,125))
if __name__=='__main__' and 'all' in sys.argv:
    import os; os.makedirs('work/card/out',exist_ok=True); only=[int(x) for x in sys.argv[2:]] or range(51); F={}
    for k in only:
        try: f,foot,bl=build(k)
        except Exception as e: print('⛔',k,TB[k][5],repr(e)); raise
        if k==0: f=np.load('work/card/c0_kr.npy')                         # 승인된 시안
        np.save('work/card/out/%02d.npy'%k,f); F[k]=f
    ks=list(F)
    for n in range(0,len(ks),6):
        z=Image.new('RGB',(4*480+20,3*380),(20,20,20)); d=ImageDraw.Draw(z)
        for i,k in enumerate(ks[n:n+6]):
            x,y=(i%2)*970,(i//2)*380
            z.paste(Image.fromarray(R[k]).resize((480,360),Image.LANCZOS),(x,y+14)); z.paste(Image.fromarray(F[k]).resize((480,360),Image.LANCZOS),(x+485,y+14)); d.text((x,y),str(k),fill=(255,255,0))
        z.crop((0,0,1940,3*380)).save('work/card/s%d.png'%(n//6)) if False else z.save('work/card/s%d.png'%(n//6))
if __name__=='__main__' and 'heads' in sys.argv:
    z=Image.new('RGB',(1280,1000))
    for i,a in enumerate((HEAD2,HEADF,R[50])): z.paste(Image.fromarray(a[:70,:360]).resize((1080,420)).crop((0,60,1080,390)),(0,i*335))
    z.save('work/card/heads.png')
