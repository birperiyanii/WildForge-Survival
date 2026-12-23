import sys
from PIL import Image
OUT=(38,26,38,255)
PAL={'d':(84,52,34),'w':(120,78,48),'y':(252,206,80),'Y':(255,244,180),'o':(214,150,48),'O':(170,110,36),'r':(196,52,40),'R':(240,110,90)}
def make(rows):
    im=Image.new("RGBA",(16,16),(0,0,0,0)); px=im.load()
    for y,r in enumerate(rows):
        for x,ch in enumerate(r.ljust(16,'.')):
            if ch!='.': px[x,y]=PAL[ch]+(255,)
    o=im.copy(); op=o.load()
    for y in range(16):
        for x in range(16):
            if px[x,y][3]==0 and any(0<=x+dx<16 and 0<=y+dy<16 and px[x+dx,y+dy][3] for dx,dy in((1,0),(-1,0),(0,1),(0,-1))): op[x,y]=OUT
    return o
# aile yadigârı: zincirli altın madalyon, ortasında kırmızı taş
LOCKET=make(["................",
"....o......o....",
".....o....o.....",
"......o..o......",
".......oo.......",
".......yy.......",
".....OyyyyO.....",
"....OyYYyyyO....",
"....oyYrRyyo....",
"....oyyrryyo....",
"....oyyyyyyo....",
"....OoyyyyoO....",
".....OooooO.....",
"................",
"................",
"................"])
LOCKET.save(sys.argv[1])
