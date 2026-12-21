from PIL import Image
# palette
OUT=(43,29,14,255); WD=(92,58,28,255); WL=(138,92,48,255); WH=(176,124,70,255)
GD=(160,118,20,255); G=(224,177,30,255); GH=(255,233,138,255)
LN=(53,201,190,255); LND=(31,143,135,255); HK=(200,200,210,255); HKD=(120,120,135,255)
STAR=(255,255,255,255)
def rod(cast=False):
    im=Image.new('RGBA',(16,16),(0,0,0,0)); px=im.load()
    # shaft diagonal from (2,13) to (13,2); thickness 1 with outline on lower side
    pts=[(2+i,13-i) for i in range(12)]
    for i,(x,y) in enumerate(pts):
        if i<3: c=WD if i%2 else (70,44,22,255)  # wrapped grip
        elif i==3: c=G      # ferrule
        elif i<8: c=WL
        elif i==8: c=G      # ferrule
        elif i<11: c=WH
        else: c=GH          # tip
        px[x,y]=c
        if i<11:
            px[x,y+1]=OUT if i!=3 and i!=8 else GD
    # reel on the grip
    px[4,11]=G; px[3,11]=GD
    # butt cap
    px[1,14]=G; px[2,14]=GD; px[1,13]=GD
    if not cast:
        for y in range(3,12): px[13,y]=LN if y%2 else LND
        px[13,12]=HK; px[12,13]=HKD; px[12,12]=HKD
    return im
def frames(cast):
    base=rod(cast); fr=[]
    shaft=[(2+i,13-i) for i in range(12)]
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
