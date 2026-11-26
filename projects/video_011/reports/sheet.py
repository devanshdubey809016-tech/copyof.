import sys, glob
from PIL import Image, ImageDraw
ids = sys.argv[2:]; ims = []
for i in ids:
    f = sorted(glob.glob(f'{i}/0*.png'))
    if f: im = Image.open(f[0]).convert('RGB'); ImageDraw.Draw(im).text((8, 8), i, fill=(255, 255, 0)); ims.append(im)
w, h = ims[0].size; s = Image.new('RGB', (w * len(ims), h)); [s.paste(im, (k * w, 0)) for k, im in enumerate(ims)]
s.resize((w * len(ims) * 3 // 8, h * 3 // 8)).save(sys.argv[1], quality=88)
