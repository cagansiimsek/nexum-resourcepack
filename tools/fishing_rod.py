from PIL import Image
# palette
OUT=(43,29,14,255); WD=(92,58,28,255); WL=(138,92,48,255); WH=(176,124,70,255)
GD=(160,118,20,255); G=(224,177,30,255); GH=(255,233,138,255)
LN=(53,201,190,255); LND=(31,143,135,255); HK=(200,200,210,255); HKD=(120,120,135,255)
STAR=(255,255,255,255)
def rod(cast=False):
    # thick version (owner 2026-12-21 "looks too thin"): a 2-pixel shaft with a dark outline, a 3-pixel grip
    im=Image.new('RGBA',(16,16),(0,0,0,0)); px=im.load()
    pts=[(1+i,13-i) for i in range(12)]          # main diagonal (lower-left to upper-right)
    def put(x,y,c):
        if 0<=x<16 and 0<=y<16: px[x,y]=c
    # outline first: one pixel around the 2-wide shaft
    for i,(x,y) in enumerate(pts):
        for dx,dy in ((-1,0),(0,1),(1,1),(2,0),(1,-1),(0,-1),(-1,1),(2,-1)):
            put(x+dx,y+dy,OUT)
    for i,(x,y) in enumerate(pts):
        if i<4: c,c2=((70,44,22,255),WD) if i%2 else (WD,(70,44,22,255))   # wrapped grip
        elif i in (4,8): c,c2=G,GD                                          # gold rings
        elif i<8: c,c2=WL,WD
        elif i<11: c,c2=WH,WL
        else: c,c2=GH,G                                                     # tip
        put(x,y,c); put(x+1,y,c2)
    # reel
    put(3,9,GD); put(4,9,G); put(4,8,GD)
    if not cast:
        for y in range(3,13): put(14,y,LN if y%2 else LND)
        put(14,13,HK); put(13,14,HKD); put(14,14,HKD)
    return im
def frames(cast):
    base=rod(cast); fr=[]
    shaft=[(1+i,13-i) for i in range(12)]
    seq=[4,5,6,7,9,10,11]
    for k in range(len(seq)+3):
        f=base.copy(); p=f.load()
        if k<len(seq):
            x,y=shaft[seq[k]]; p[x,y]=STAR
            if k>0: x2,y2=shaft[seq[k-1]]; p[x2,y2]=GH
        fr.append(f)
    strip=Image.new('RGBA',(16,16*len(fr)))
    for i,f in enumerate(fr): strip.paste(f,(0,16*i))
    return strip,len(fr)
import os; os.makedirs('/tmp/rod',exist_ok=True); os.chdir('/tmp/rod')
for name,cast in (('fishing_rod',False),('fishing_rod_cast',True)):
    s,n=frames(cast); s.save(name+'.png')
    print(name,n)
# preview: frame 0 and shimmer frame, x16, plus vanilla-ish size
pv=Image.new('RGBA',(16*16*4+60,16*16),(48,60,42,255))
for j,(name,fi) in enumerate([('fishing_rod',0),('fishing_rod',3),('fishing_rod_cast',0),('fishing_rod',6)]):
    s=Image.open(name+'.png').crop((0,16*fi,16,16*fi+16)).resize((256,256),Image.NEAREST)
    pv.alpha_composite(s,(j*(256+20),0))
pv.save('/tmp/rod/preview.png')
