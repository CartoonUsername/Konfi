# Setzt ein echtes Poster-Bild in eine der vier Fotoszenen (szenen/): setze("poster.jpg", 0..3).save("foto.jpg")
import sys, json, urllib.request, os
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
FELDER=[(556,521,1274,1508),(529,490,1279,1517),(401,449,1415,1825),(454,516,1381,1805)]
NAMEN=['wand','einzug','tisch','haende']
ORDNER=os.path.join(os.path.dirname(os.path.abspath(__file__)),'szenen')
FONT=os.path.join(ORDNER,'..','..','generator','fonts','jost-400-normal.ttf')
def setze(art, i, hinweis=True):
    im=Image.open(os.path.join(ORDNER, NAMEN[i] + '.jpg')).convert('RGB'); L,T,R,B=FELDER[i]; L-=1;T-=1;R+=1;B+=1
    w,h=R-L,B-T; feld=im.crop((L,T,R,B))
    a=Image.open(art).convert('RGB'); bg=a.getpixel((4,4))
    f=min(w/a.width,h/a.height); a2=a.resize((round(a.width*f),round(a.height*f)),Image.LANCZOS)
    blatt=Image.new('RGB',(w,h),bg); blatt.paste(a2,((w-a2.width)//2,(h-a2.height)//2))
    # Licht und Schatten der leeren Flaeche auf das Poster uebertragen
    g=feld.convert('L').filter(ImageFilter.GaussianBlur(1.5))
    ref=sorted(g.getdata())[int(w*h*.92)]
    licht=g.point(lambda v:min(255,round(v*250/ref))).convert('RGB')
    im.paste(ImageChops.multiply(blatt,licht),(L,T))
    if hinweis:
        d=ImageDraw.Draw(im,'RGBA'); fo=ImageFont.truetype(FONT,34)
        t='Beispielbild · Rahmen nicht enthalten' if i!=2 else 'Beispielbild'
        tw=d.textlength(t,font=fo); x,y=im.width-tw-40,im.height-72
        d.rounded_rectangle([x-20,y-8,x+tw+20,y+50],radius=29,fill=(255,255,255,225)); d.text((x,y),t,font=fo,fill=(30,30,30))
    return im
