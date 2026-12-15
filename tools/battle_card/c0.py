from make import *
M=np.load('work/card/mode.npy'); c=R[0]; out=up(c); chg=np.zeros((480,640),bool)
def put_at(m,T,x,y,mul=None):
    h,w=m.shape; a=np.clip(cv2.GaussianBlur(m.astype(np.float32),(0,0),.6),0,1)[...,None]; reg=out[y:y+h,x:x+w]
    sh=np.zeros((480,640),np.float32); col=T[...,None]*TINT
    if mul is not None: col=col*mul[y:y+h,x:x+w]
    reg[:]=reg*(1-a)+col*a; chg[y:y+h,x:x+w]|=a[...,0]>.01
# 핏자국 투과율 = 카드 / 핏자국 없는 같은 자리
mm=up(M); Tm=np.clip((out+3)/(mm+3),0,1.6); Tm=np.stack([cv2.medianBlur(Tm[...,k].astype(np.float32),3) for k in range(3)],-1); same=np.abs(out-mm).max(-1)<4; Tm[same]=1
# 옛 조각(敵の全撃退) 지우고 종이로
g=cv2.GaussianBlur(np.abs(L3(out)-L3(PU)),(0,0),1.5)>5; er=np.zeros_like(chg); er[340:456,180:615]=g[340:456,180:615]; er=nd.binary_dilation(nd.binary_fill_holes(nd.binary_closing(er,iterations=5)),iterations=3)
E3=cv2.GaussianBlur(er.astype(np.float32),(0,0),1.5)[...,None]; out=out*(1-E3)+PU*E3; chg|=E3[...,0]>.01
B=lambda src,box,thr=None:scrap(src,box,thr)
def redo(src,box,ch,style,font,at=None,thr=None,mul=None,**k):
    m,g=B(src,box,thr); T=put(blank(m,g,k.get('seed',0),k.pop('tone',None)),m,ch,style,font,**k); x,y=at or box[:2]; put_at(m,T,x,y,mul)
redo(M,(34,42,98,126),'제','ink','mj',thr=100,mul=Tm,seed=1,scale=.78,wx=1.08,rot=1)
redo(M,(160,44,226,128),'장','ink','bh',thr=100,mul=Tm,seed=2,scale=.74,tone=116,rot=-1)
redo(c,(160,128,282,248),'탈','white','mj',seed=3,scale=.76,rot=0)
redo(c,(360,126,478,250),'출','mottle','go',seed=4,scale=.76,tone=112)
redo(M,(22,238,96,334),'승','glow','mj',thr=104,seed=5,scale=.7,rot=3)
redo(M,(94,250,152,332),'리','emboss','go',thr=104,seed=6,scale=.7,rot=-2)
redo(M,(150,252,205,334),'조','ink','mj',thr=104,seed=7,scale=.74,rot=2)
redo(M,(206,250,266,332),'건','mottle','go',thr=104,seed=8,scale=.72,rot=-1)
redo(c,(184,340,268,440),'적','emboss','bh',at=(276,346),seed=9,scale=.76,rot=-1)
redo(c,(408,342,514,458),'전','glow','mj',at=(402,342),seed=10,scale=.74)
redo(c,(508,336,612,446),'멸','white','go',at=(506,338),seed=11,scale=.76,rot=1)
half=cv2.resize(np.clip(out,0,255),(640,240),interpolation=cv2.INTER_AREA); ch=cv2.resize(chg.astype(np.float32),(640,240),interpolation=cv2.INTER_AREA)>0
fin=np.where(ch[...,None],half,c).astype(np.uint8); fin&=np.array([0xF8,0xFC,0xF8],np.uint8); np.save('work/card/c0_kr.npy',fin)
z=Image.new('RGB',(1300,1990),(20,20,20)); 
for k,a in enumerate((c,fin)): z.paste(Image.fromarray(a).resize((1300,975),Image.LANCZOS),(0,k*1000))
z.save('work/review/전투카드_시안_탈출.png')
