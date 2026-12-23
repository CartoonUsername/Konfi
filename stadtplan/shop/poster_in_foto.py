import numpy as np, sys
from PIL import Image, ImageFilter
from scipy import ndimage
K='/home/user/Konfi/stadtplan/katalog/'
def szene(n):
    im=np.array(Image.open(n+'.png').convert('RGB')).astype(float)
    r,g,b=im[...,0],im[...,1],im[...,2]
    m=(r>150)&(b>150)&(g<110)&(np.abs(r-b)<90)
    lab,k=ndimage.label(m); sizes=ndimage.sum(m,lab,range(1,k+1)); m=lab==1+int(np.argmax(sizes))
    ys,xs=np.where(m)
    pts=np.stack([xs,ys],1)
    s=pts.sum(1); d=pts[:,0]-pts[:,1]
    q=[pts[s.argmin()],pts[d.argmax()],pts[s.argmax()],pts[d.argmin()]] # tl,tr,br,bl
    c=np.mean(q,0); q=[p+np.sign(p-c)*2.0 for p in q]
    return Image.fromarray(im.astype(np.uint8)),m,q
def coeffs(dst,src):
    A=[];B=[]
    for (x,y),(u,v) in zip(dst,src):
        A+=[[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]];B+=[u,v]
    return np.linalg.solve(np.array(A,float),np.array(B,float))
cache={}
def einsetzen(n,poster,out,qual=88):
    if n not in cache: cache[n]=szene(n)
    im,m,q=cache[n]
    p=Image.open(poster).convert('RGB')
    w=float(np.linalg.norm(q[1]-q[0])); h=float(np.linalg.norm(q[3]-q[0]))
    # Poster auf Fensterformat zuschneiden: Rand in Papierfarbe auffuellen statt Inhalt abschneiden
    ar=w/h; pw,ph=p.size
    nw,nh=(int(ph*ar),ph) if pw/ph<ar else (pw,int(pw/ar))
    canvas=Image.new('RGB',(nw,nh),p.getpixel((3,3))); canvas.paste(p,((nw-pw)//2,(nh-ph)//2))
    canvas=canvas.resize((int(w*2),int(h*2)),Image.LANCZOS)
    W,H=canvas.size
    c=coeffs(q,[(0,0),(W,0),(W,H),(0,H)])
    warp=canvas.transform(im.size,Image.PERSPECTIVE,c,Image.BICUBIC)
    # leichtes Raumlicht uebernehmen
    a=np.array(warp).astype(float)
    ys,xs=np.where(m); t=(ys.min(),ys.max()); yy=np.clip((np.arange(a.shape[0])-t[0])/(t[1]-t[0]),0,1)
    a*=(1.0-0.07*yy)[:,None,None]
    mask=Image.fromarray((ndimage.binary_dilation(ndimage.binary_fill_holes(m),iterations=3)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    res=Image.composite(Image.fromarray(a.clip(0,255).astype(np.uint8)),im,mask)
    res.save(out,quality=qual)
