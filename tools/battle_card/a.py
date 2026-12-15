import pickle,numpy as np,sys
from PIL import Image
C,L=pickle.load(open('work/cards.pkl','rb')); A=np.stack([l[2] for l in L]).astype(np.int64); R=np.stack([l[3] for l in L])
def mode(idx):
    B=np.sort(A[idx].reshape(len(idx),-1),0); best=np.ones(B.shape[1],int); run=best.copy(); val=B[0].copy()
    for k in range(1,len(B)):
        run=np.where(B[k]==B[k-1],run+1,1); u=run>best; best[u]=run[u]; val[u]=B[k][u]
    return val.reshape(240,640),best.reshape(240,640)
def rgb(s): return np.stack([(s>>11)<<3,(s>>5&63)<<2,(s&31)<<3],-1).astype(np.uint8)
def show(a,p,box=None,z=2):
    im=Image.fromarray(a)
    if box: im=im.crop(box)
    im.resize((im.width*z,im.height*z*2),Image.LANCZOS).save(p)
if __name__=='__main__':
    ch=[k for k in range(51) if k not in(5,9,14,21,27,31,34,35,41,46,50)]
    v,b=mode(ch); np.save('work/card/mode.npy',rgb(v)); np.save('work/card/sup.npy',b)
    print('종이 조각 고정 글자 지지',b[40:50,50:80].mean(),b[135:150,40:80].mean(), '카드0=최빈',(A[0]==v).mean())
    show(R[0],'work/card/c0.png'); show(R[50],'work/card/c50.png'); show(rgb(v),'work/card/mode.png'); show(R[0],'work/card/z1.png',(20,15,350,130),5)
