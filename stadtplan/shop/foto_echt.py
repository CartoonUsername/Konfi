import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
K='../katalog/'
def quad(m):
    ys,xs=np.where(m); P=np.stack([xs,ys],1).astype(float)
    s=P.sum(1); d=P[:,0]-P[:,1]
    q=[P[s.argmin()],P[d.argmax()],P[s.argmax()],P[d.argmin()]]
    edge=m&~ndimage.binary_erosion(m); ey,ex=np.where(edge); E=np.stack([ex,ey],1).astype(float)
    lines=[]
    for i in range(4):
        a,b=q[i],q[(i+1)%4]; v=b-a; L=np.linalg.norm(v); v/=L; n=np.array([v[1],-v[0]])  # nach aussen
        t=(E-a)@v/L; dist=(E-a)@n
        sel=(t>0.12)&(t<0.88)&(np.abs(dist)<L*0.08)
        T,D=t[sel],dist[sel]
        if len(T)<20: print("Kante ohne Treffer",i); lines.append((a,a+v*L)); continue
        k=np.polyfit(T,D,1)
        for _ in range(4):
            res=D-np.polyval(k,T); w=res>-2.5
            k=np.polyfit(T[w],D[w],1)
        lines.append((a+n*np.polyval(k,0), a+v*L+n*np.polyval(k,1)))
    def cross(l1,l2):
        p,p2=l1; r,r2=l2; u=p2-p; w=r2-r
        t=((r-p)[0]*w[1]-(r-p)[1]*w[0])/(u[0]*w[1]-u[1]*w[0]); return p+u*t
    return [cross(lines[(i-1)%4],lines[i]) for i in range(4)]
def coeffs(dst,src):
    A=[];B=[]
    for (x,y),(u,v) in zip(dst,src):
        A+=[[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]];B+=[u,v]
    return np.linalg.solve(np.array(A,float),np.array(B,float))
def einsetzen(src,poster,out,fest=False):
    im=Image.open(src).convert('RGB'); a=np.array(im).astype(float)
    r,g,b=a[...,0],a[...,1],a[...,2]
    m=(r-g>60)&(b-g>50)&(g<150)
    lab,k=ndimage.label(m); sz=ndimage.sum(m,lab,range(1,k+1)); m=lab==1+int(np.argmax(sz))
    if fest:
        ys,xs=np.where(m); cx,cy=(xs.min()+xs.max())//2,(ys.min()+ys.max())//2; dx,dy=(xs.max()-xs.min())//4,(ys.max()-ys.min())//4
        top=lambda x:np.where(m[:,x])[0].min(); bot=lambda x:np.where(m[:,x])[0].max()
        lef=lambda y:np.where(m[y])[0].min(); rig=lambda y:np.where(m[y])[0].max()
        def L(p0,p1): return (np.array(p0,float),np.array(p1,float))
        ln=[L((cx-dx,top(cx-dx)),(cx+dx,top(cx+dx))),L((rig(cy-dy),cy-dy),(rig(cy+dy),cy+dy)),L((cx+dx,bot(cx+dx)),(cx-dx,bot(cx-dx))),L((lef(cy+dy),cy+dy),(lef(cy-dy),cy-dy))]
        def cr(a,b):
            p,p2=a;r_,r2=b;u=p2-p;w_=r2-r_
            return p+u*(((r_-p)[0]*w_[1]-(r_-p)[1]*w_[0])/(u[0]*w_[1]-u[1]*w_[0]))
        q=[cr(ln[(i-1)%4],ln[i]) for i in range(4)]
        print(q)
    else: q=quad(m)
    c0=np.mean(q,0); q=[p+(p-c0)/np.linalg.norm(p-c0)*(18 if src=='r1.png' else 1.5) for p in q]
    p=Image.open(poster).convert('RGB')
    w=(np.linalg.norm(q[1]-q[0])+np.linalg.norm(q[2]-q[3]))/2; h=(np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))/2
    ar=w/h; pw,ph=p.size
    nw,nh=(int(ph*ar),ph) if pw/ph<ar else (pw,int(pw/ar))
    cv=Image.new('RGB',(nw,nh),p.getpixel((3,3))); cv.paste(p,((nw-pw)//2,(nh-ph)//2)); cv=cv.resize((int(w*1.6),int(h*1.6)),Image.LANCZOS)
    W,H=cv.size
    wp=np.array(cv.transform(im.size,Image.PERSPECTIVE,coeffs(q,[(0,0),(W,0),(W,H),(0,H)]),Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.5))).astype(float)
    # Licht, Schatten und Rauschen des Fotos uebernehmen
    soft_=ndimage.binary_dilation(m,iterations=6)
    lum=(r+b)/2; ref=np.percentile(lum[m],92); core=ndimage.binary_erosion(m,iterations=5)
    _,(iy,ix)=ndimage.distance_transform_edt(~core,return_indices=True)
    shade=np.clip(lum[iy,ix]/ref,0.35,1.08)
    H_,W_=lum.shape; yy,xx=np.mgrid[0:H_,0:W_].astype(float)
    rng=np.random.default_rng(len(src)+int(q[0][0]))
    glas=src in ('r2.png','r4.png')
    if not glas:  # loses Papier: leichte Wellen verzerren Druck und Licht
        def welle(s): 
            n=ndimage.zoom(rng.standard_normal((H_//s+2,W_//s+2)),s,order=3)[:H_,:W_]; return n/np.abs(n).max()
        dx,dy=welle(260)*6,welle(260)*6; h=welle(210)
        wp=np.stack([ndimage.map_coordinates(wp[...,c],[yy+dy,xx+dx],order=1,mode='nearest') for c in range(3)],2)
        shade=shade*(1+np.gradient(h,axis=1)*14+np.gradient(h,axis=0)*8).clip(0.9,1.08)
    # Druck: Schwarz nie ganz schwarz, Weiss nie ganz weiss, Farbstich vom Umgebungslicht
    tint=a[m].mean(); ring=ndimage.binary_dilation(m,iterations=40)&~soft_
    amb=np.median(a[ring],0); amb=amb/amb.mean()
    res=(wp*0.86+22)*(shade*0.95)[...,None]*(0.5+0.5*amb)
    if glas:  # Spiegelung im Glas: schraeger weicher Lichtstreifen und Fensterfleck
        u=(xx-q[0][0])/(q[1][0]-q[0][0]); v=(yy-q[0][1])/(q[3][1]-q[0][1])
        g=np.exp(-((u+0.55*v-0.55)/0.16)**2)*0.20+np.exp(-(((u-0.8)/0.22)**2+((v-0.2)/0.3)**2))*0.16
        res=res+(225-res)*g[...,None]
    soft=ndimage.binary_dilation(m,iterations=14 if src=='r1.png' else 2)
    mask=np.array(Image.fromarray((soft*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(float)/255
    o=a*(1-mask[...,None])+res*mask[...,None]
    # restlichen Magentaschimmer entfernen
    rr,gg,bb=o[...,0],o[...,1],o[...,2]; spill=(rr-gg>18)&(bb-gg>8)&ndimage.binary_dilation(m,iterations=45)&~soft
    o[spill]=np.stack([(rr[spill]+gg[spill])/2,gg[spill]+4,gg[spill]-6],1)
    rest=(a[...,0]-a[...,1]>22)&(a[...,2]-a[...,1]>14)&ndimage.binary_dilation(m,iterations=60)&~m
    if src=='r3.png':
        g0=o[...,1][rest]; o[rest]=np.stack([g0*1.06+14,g0+8,g0*0.82],1).clip(0,235)
    if src=='r3.png':
        near=ndimage.binary_dilation(m,iterations=60)
        pk=near&(o[...,0]-o[...,1]>18)&(o[...,2]-o[...,1]>4)
        pk=ndimage.binary_dilation(pk,iterations=2)&near&(o[...,0]>90)
        gg_=o[...,1][pk]; o[pk]=np.stack([gg_*1.05+10,gg_+6,gg_*0.86],1).clip(0,240)
    # ganzes Bild wie ein Handyfoto: gemeinsame Unschaerfe, Rauschen, Vignette, JPEG
    o=ndimage.gaussian_filter(o,(0.9,0.9,0))
    n=ndimage.gaussian_filter(rng.standard_normal(lum.shape),0.7)*7
    c=ndimage.gaussian_filter(rng.standard_normal(o.shape),(1.5,1.5,0))*5
    o=o+n[...,None]+c
    o*= (1-0.14*(((xx-W_/2)/W_)**2+((yy-H_/2)/H_)**2)*2)[...,None]
    img=Image.fromarray(o.clip(0,255).astype(np.uint8))
    img.resize((1200,int(H_*1200/W_)),Image.BILINEAR).save(out,quality=78)
