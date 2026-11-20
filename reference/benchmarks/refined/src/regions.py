"""linear-light region means (frame N) for several frame dirs vs Blender: regions.py N dir1 dir2 ..."""
import sys, numpy as np
from PIL import Image
def lin(a): a=a/255.; return np.where(a<=0.04045,a/12.92,((a+0.055)/1.055)**2.4)
f=int(sys.argv[1]); dirs=['../frames_blender_den']+sys.argv[2:]
R={'wall_upleft':(100,330,30,250),'wall_right':(780,860,600,700),'desk_lamp':(860,920,390,560),'desk_front':(960,1010,0,700),'drawers':(1000,1250,520,700),
   'floor_desk':(1080,1250,180,420),'window':(300,600,360,600),'shade':(560,590,420,470),'full':(0,1280,0,720)}
print('%-14s'%'region'+''.join('%12s'%d.split('/')[-1][:11] for d in dirs))
I=[lin(np.asarray(Image.open(f'{d}/{f:04d}.png').convert('RGB'),float)) for d in dirs]
for k,(y0,y1,x0,x1) in R.items(): print('%-14s'%k+''.join('%12.4f'%im[y0:y1,x0:x1].mean() for im in I))
