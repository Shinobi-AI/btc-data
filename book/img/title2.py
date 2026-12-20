import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
im=cv2.imread('cover1.jpg')
X0,X1,Y0,Y1=150,712,388,528
box=im[Y0:Y1,X0:X1].astype(np.float32);h,w=box.shape[:2]
g=cv2.cvtColor(box.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
b,gg,r=box[...,0],box[...,1],box[...,2]
bg=cv2.medianBlur(g.astype(np.uint8),41).astype(np.float32)
ink=((g<118)|(((r-gg)>38)&(g<135))).astype(np.uint8)*255
ink=cv2.dilate(ink,np.ones((3,3),np.uint8),iterations=4)
M=np.zeros(im.shape[:2],np.uint8);M[Y0:Y1,X0:X1]=ink
out=cv2.inpaint(im,M,9,cv2.INPAINT_TELEA).astype(np.float32)
# зерно пергамента в залатанных местах: шум с той же силой, что у соседнего фона
ref=im[Y0:Y1,60:150].astype(np.float32);hp=ref-cv2.GaussianBlur(ref,(0,0),3);sd=hp.std(axis=(0,1))
rng=np.random.default_rng(7);n=rng.normal(0,1,(im.shape[0],im.shape[1],1)).astype(np.float32)
n=cv2.GaussianBlur(n,(0,0),.9)[...,None] if n.ndim==3 else n
n=n/ n.std()
mk=cv2.GaussianBlur((M>0).astype(np.float32),(0,0),2)[...,None]
blot=cv2.GaussianBlur(rng.normal(0,1,im.shape[:2]).astype(np.float32),(0,0),6);blot=(blot/blot.std())[...,None]
out=out+mk*(n*sd*0.9+blot*6)
P=Image.fromarray(cv2.cvtColor(np.clip(out,0,255).astype(np.uint8),cv2.COLOR_BGR2RGB)).convert('RGBA')
f=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf',98);f.set_variation_by_name('Bold')
A,B='Shinobi_','Di';d=ImageDraw.Draw(P)
wa=d.textlength(A,font=f);wb=d.textlength(B,font=f);x=(853-wa-wb)/2;y=398
noise=Image.fromarray((rng.random((P.size[1],P.size[0]))*80+175).astype(np.uint8))
for t,xx,col in ((A,x,(26,19,15)),(B,x+wa,(122,13,15))):
    m=Image.new('L',P.size,0);ImageDraw.Draw(m).text((xx,y),t,font=f,fill=255)
    m=ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(.55)),noise)
    lay=Image.new('RGBA',P.size,col+(0,));lay.putalpha(m);P=Image.alpha_composite(P,lay)
P.convert('RGB').save('cover2.jpg',quality=92);print(round(x),round(wa+wb))
