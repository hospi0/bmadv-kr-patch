import cv2,numpy as np
K=cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)); u=lambda m:m.astype(np.uint8)
def binary_closing(m,iterations=1): return cv2.morphologyEx(u(m),cv2.MORPH_CLOSE,K,iterations=iterations)>0
def binary_opening(m,iterations=1): return cv2.morphologyEx(u(m),cv2.MORPH_OPEN,K,iterations=iterations)>0
def binary_dilation(m,iterations=1): return cv2.dilate(u(m),K,iterations=iterations)>0
def binary_fill_holes(m):
    p=np.pad(u(m),1); f=p.copy(); cv2.floodFill(f,None,(0,0),2); return (f!=2)[1:-1,1:-1]
def label(m): n,l=cv2.connectedComponents(u(m)); return l,n-1
def sum(m,l,r): return [int((l==i).sum()) for i in r]
def distance_transform_edt(m): return cv2.distanceTransform(np.pad(u(m),1),cv2.DIST_L2,5)[1:-1,1:-1]
def binary_erosion(m,iterations=1): return cv2.erode(u(m),K,iterations=iterations)>0
