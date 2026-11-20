"""side-by-side comparison of frames: cmp.py out.jpg label1=dir1 label2=dir2 ... --frame N [--crop x0,y0,x1,y1] [--scale s]"""
import sys
from PIL import Image, ImageDraw, ImageFont
args=[a for a in sys.argv[2:] if not a.startswith('--')]; opt=dict(zip(sys.argv[2:],sys.argv[3:]))
f=int(opt.get('--frame',80)); crop=opt.get('--crop'); sc=float(opt.get('--scale',1))
ims=[]
for a in args:
    if a.startswith('--') or a in opt.values() and not '=' in a: continue
    lab,d=a.split('=',1); im=Image.open(f'{d}/{f:04d}.png').convert('RGB')
    if crop: im=im.crop(tuple(int(v) for v in crop.split(',')))
    if sc!=1: im=im.resize((int(im.width*sc),int(im.height*sc)),Image.LANCZOS)
    dr=ImageDraw.Draw(im); fn=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',max(14,int(im.width/22)))
    dr.text((8,6),lab,fill=(255,255,0),font=fn,stroke_width=2,stroke_fill=(0,0,0)); ims.append(im)
W=sum(i.width for i in ims)+6*(len(ims)-1); H=max(i.height for i in ims); o=Image.new('RGB',(W,H)); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+6
o.save(sys.argv[1],quality=90)
