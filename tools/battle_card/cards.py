import sys,pickle,hashlib; sys.path.insert(0,'tools'); sys.stdout.reconfigure(encoding='utf-8')
import scl_screen as S, scl_ko as K, numpy as np
from PIL import Image,ImageDraw
C=[]; seen={}
for disc in('disc1','disc2'):
    d=open('work/%s/MAP.DAT'%disc,'rb').read(); pv=S.pvrt_index(d); p=d.find(b'SCL ')
    while p>=0:
        i=K.read(d,p,pv); s=i['screen']; r=np.stack([(s>>11)<<3,(s>>5&63)<<2,(s&31)<<3],-1).astype(np.uint8)
        g=r.astype(int)
        if g.mean()>60 and np.abs(g[...,0]-g[...,2]).mean()<25 and s.shape==(240,640):
            h=hashlib.md5(s.tobytes()).hexdigest(); C.append((disc,p,s.shape,h,i['ntex'] if 'ntex' in i else 0)); seen.setdefault(h,(disc,p,s,r))
        p=d.find(b'SCL ',p+4)
print(len(C),'고유',len(seen),{c[2] for c in C}); L=list(seen.values()); pickle.dump((C,L),open('work/cards.pkl','wb'))
for n in range(0,len(L),15):
    im=Image.new('RGB',(3*620,5*470)); dr=ImageDraw.Draw(im)
    for k,(disc,p,s,r) in enumerate(L[n:n+15]):
        x,y=(k%3)*620,(k//3)*470; im.paste(Image.fromarray(r).resize((616,450)),(x,y+16)); dr.text((x+4,y+2),'%d %s %X'%(n+k,disc,p),fill=(255,255,0))
    im.save('work/cards_%d.png'%(n//15))
A=np.stack([x[2] for x in L if x[2].shape==L[0][2].shape]).astype(np.int64); print(A.shape)
# 같은 값이 가장 많이 나오는 수
B=np.sort(A.reshape(len(A),-1),0); best=np.ones(B.shape[1],int); run=np.ones(B.shape[1],int); val=B[0].copy()
for k in range(1,len(B)):
    run=np.where(B[k]==B[k-1],run+1,1); u=run>best; best[u]=run[u]; val[u]=B[k][u]
best=best.reshape(A.shape[1:]); val=val.reshape(A.shape[1:]); print('최빈값 지지 수 분포',[(t,round((best>=t).mean(),3)) for t in(2,3,5,10,20)])
r=np.stack([(val>>11)<<3,(val>>5&63)<<2,(val&31)<<3],-1).astype(np.uint8); Image.fromarray(r).save('work/card_plate0.png')
