# -*- coding: utf-8 -*-
import sys; sys.path.insert(0,'work/card'); from a import *
import cv2
import ndshim as nd
from PIL import ImageDraw,ImageFont
U='C:/claude/utils/font/'; FT=dict(mj=U+'nanum-myeongjo/NanumMyeongjoExtraBold.ttf',go=U+'nanum-gothic/NanumGothicExtraBold.ttf',bh=U+'blackhansans/BlackHanSans-Regular.ttf',dh=U+'dohyeon/DoHyeon-Regular.ttf',sm=U+'songmyung/SongMyung-Regular.ttf',gb=U+'gowunbatang/GowunBatang-Bold.ttf',bt='C:/Windows/Fonts/HANBatangB.ttf')
up=lambda a:cv2.resize(a.astype(np.float32),(640,480),interpolation=cv2.INTER_LINEAR)
L3=lambda a:a[...,:3]@np.array([.3,.59,.11],np.float32)
def fixplate():
    P=np.load('work/card/plate.npy').astype(np.float32); M=np.load('work/card/mode.npy').astype(np.float32)
    P[75:118,0:125]=M[75:118,0:125]
    g=L3(P); bad=np.zeros((240,640),bool); md=cv2.medianBlur(g.astype(np.uint8),9).astype(float); bad[70:118,160:300]=np.abs(g-md)[70:118,160:300]>14
    P=cv2.inpaint(P.astype(np.uint8),cv2.dilate(bad.astype(np.uint8),np.ones((2,2))),3,cv2.INPAINT_TELEA)
    # c50 핏자국 자리: 옆 종이 조각을 이음새 없이 옮김
    m=np.zeros((240,640),np.uint8); cv2.fillPoly(m,[np.array([[355,206],[355,186],[430,172],[525,172],[530,196],[500,222],[465,222],[440,200]])],255)
    src=np.roll(P,(0,-20),(0,1)); src=np.roll(P,(-8,245),(0,1)); ys,xs=np.where(m); c=((xs.min()+xs.max())//2,(ys.min()+ys.max())//2)
    P=cv2.seamlessClone(src,P,m,(int(c[0]),int(c[1])),cv2.NORMAL_CLONE)
    m=np.zeros((240,640),np.uint8); cv2.fillPoly(m,[np.array([[165,82],[262,80],[282,88],[282,112],[180,112],[165,98]])],255)     # 제목 가운데 흐린 자리
    src=np.roll(P,(0,-110),(0,1)); ys,xs=np.where(m); return cv2.seamlessClone(src,P,m,(int((xs.min()+xs.max())//2),int((ys.min()+ys.max())//2)),cv2.NORMAL_CLONE)
PL=fixplate(); Image.fromarray(PL).resize((1280,960)).save('work/card/plate2.png'); PU=up(PL)
TINT=PL.reshape(-1,3).mean(0); TINT=TINT/(TINT@np.array([.3,.59,.11]))
HP=L3(PU)-cv2.GaussianBlur(L3(PU),(0,0),14)
def scrap(src,box,thr=None):
    """조각 마스크·밝기 (표시 좌표 상자)"""
    x0,y0,x1,y1=box; g=L3(up(src))[y0:y1,x0:x1]; p=L3(PU)[y0:y1,x0:x1]
    b=cv2.GaussianBlur(g,(0,0),1.2); m=(b<(thr or 0)) if thr else (cv2.GaussianBlur(np.abs(g-p),(0,0),1.5)>11)
    m=nd.binary_closing(np.pad(m,12),iterations=5)[12:-12,12:-12]; m=nd.binary_fill_holes(m); m=nd.binary_opening(m,iterations=2); l,n=nd.label(m); 
    s=nd.sum(m,l,range(1,n+1)); m=l==1+int(np.argmax(s)); return m,g
def blank(m,g,seed,tone=None):
    """찢긴 테두리는 원본, 가운데는 새 종이 결"""
    r=np.random.default_rng(seed); d=nd.distance_transform_edt(m); h,w=m.shape
    inner=(d>4)&(d<11); t=tone or float(np.clip(np.median(g[inner])+14,88,112)); yy,xx=r.integers(0,470-h),r.integers(300,640-w)
    low=cv2.GaussianBlur(r.normal(0,1,(h,w)).astype(np.float32),(0,0),9); low=low/low.std()*7
    syn=t+HP[yy:yy+h,xx:xx+w]*1.5+low-30*np.exp(-np.maximum(d-1,0)/5.5); k=np.clip((d-2.5)/3.5,0,1); return np.where(m,g*(1-k)+syn*k,0)
S=4
def glyph(ch,font,size,stroke=0):
    f=ImageFont.truetype(FT[font],int(size*S)); im=Image.new('L',(int(size*S*1.6),)*2,0); d=ImageDraw.Draw(im); d.text((im.width//2,im.height//2),ch,font=f,fill=255,anchor='mm',stroke_width=int(stroke*S),stroke_fill=255); return im
def put(T,m,ch,style,font,scale=.8,rot=0,seed=0,wx=1.0):
    h,w=m.shape; ys,xs=np.where(m); bh,bw=np.ptp(ys)+1,np.ptp(xs)+1; cy,cx=ys.mean(),xs.mean(); size=bh*scale*1.1
    def cov(st):
        for _ in range(2):
            a=np.array(glyph(ch,font,size)); yy,xx=np.where(a>60); break
        gh,gw=np.ptp(yy)+1,np.ptp(xx)+1; im=glyph(ch,font,size,st); o=((xx.min()+xx.max())/2,(yy.min()+yy.max())/2)
        sy=bh*scale*S/gh; sx=min(bw*scale*S/gw*wx,sy*1.15); c=Image.new('L',(w*S,h*S),0)
        n=im.resize((int(im.width*sx),int(im.height*sy)),Image.LANCZOS); c.paste(n,(int(cx*S-o[0]*sx),int(cy*S-o[1]*sy))); c=c.rotate(rot,Image.BICUBIC,center=(cx*S,cy*S)); return np.array(c.resize((w,h),Image.BOX),np.float32)/255
    bl=lambda a,s:cv2.GaussianBlur(a,(0,0),s); r=np.random.default_rng(seed+77); f=cov(0)
    mix=lambda T,a,v:T*(1-a)+v*a
    if style=='ink': T=mix(T,np.clip(bl(f,.6)*1.05,0,1)*.93,22)
    elif style=='gray': T=mix(T,bl(f,.5)*.85,50)
    elif style=='white': T=mix(T,np.clip(bl(cov(1.7),.6)*1.1,0,1)*.95,18); T=mix(T,f*.95,140+HP[100:100+h,400:400+w]*1.6)
    elif style=='glow': T=mix(T,np.clip(bl(cov(1.6),1.1)*1.1,0,1)*.8,165); T=mix(T,np.clip(bl(f,.4),0,1)*.97,16)
    elif style=='mottle':
        n=cv2.GaussianBlur(r.normal(0,1,(h,w)).astype(np.float32),(0,0),.8); n=n/n.std(); T=mix(T,np.clip(bl(f,.4),0,1)*np.clip(.93+.12*n,.6,1),12)
    elif style=='emboss': sh=np.roll(bl(cov(1.4),1.0),(1,1),(0,1)); T=mix(T,np.clip(sh*1.1,0,1)*.9,22); T=mix(T,f*.95,158+HP[60:60+h,350:350+w]*1.8)
    return np.where(m,T,0)
