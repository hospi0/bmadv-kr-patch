import sys; sys.path.insert(0,'work/card'); from a import *
import cv2
lum=lambda a:a.astype(float)@np.array([.3,.59,.11])
B=np.sort(A.reshape(51,-1),0); best=np.zeros(B.shape[1]); val=np.zeros(B.shape[1],np.int64); run=np.ones(B.shape[1],int); Lm=lambda s:(s>>11)*2*.3+(s>>5&63)*.59+(s&31)*2*.11
for k in range(1,51):
    run=np.where(B[k]==B[k-1],run+1,1); u=(run>=4)&(Lm(B[k])>best); best[u]=Lm(B[k])[u]; val[u]=B[k][u]
v,s=mode(list(range(51))); val=np.where(best>0,val,v.reshape(-1)).reshape(240,640)
P=rgb(val); c50=R[50]; g=c50.astype(int); red=cv2.dilate((np.abs(g[...,0]-g[...,1])>14).astype(np.uint8),np.ones((5,9)))>0
y,x=np.mgrid[0:240,0:640]; use=(y>=157)|((y>=116)&(x<190)&~((x>90)&(y<156)))|((y>=116)&(x<300)&(y>=154))
use&=~red; 
# 승리조건 줄(118~165): c50 의 신세기 조각이 y<=154 까지 x 95~215·250~385 를 가림
P2=np.where(use[...,None],c50,P); np.save('work/card/plate.npy',P2); show(P2,'work/card/plate.png'); print(use.mean())
