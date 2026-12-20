import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
def seal_fix(src,dst,box,size,col=(243,222,205)):
    im=cv2.imread(src);x0,y0,x1,y1=box
    g=cv2.cvtColor(im[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
    m=np.zeros(im.shape[:2],np.uint8)
    mm=(g>np.percentile(g,72)).astype(np.uint8)*255   # светлые буквы на воске
    mm=cv2.dilate(mm,np.ones((3,3),np.uint8),iterations=2);m[y0:y1,x0:x1]=mm
    out=cv2.inpaint(im,m,6,cv2.INPAINT_TELEA)
    P=Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB));d=ImageDraw.Draw(P)
    f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',size)
    t='Shinobi_Di';w=d.textlength(t,font=f);cx=(x0+x1)/2;cy=(y0+y1)/2
    sh=Image.new('RGBA',P.size,(0,0,0,0));ds=ImageDraw.Draw(sh)
    ds.text((cx-w/2+1,cy-size*0.62+1),t,font=f,fill=(60,10,8,170))
    P=Image.alpha_composite(P.convert('RGBA'),sh.filter(ImageFilter.GaussianBlur(1)))
    d=ImageDraw.Draw(P);d.text((cx-w/2,cy-size*0.62),t,font=f,fill=col+(235,))
    P.convert('RGB').save(dst,quality=92);return dst
seal_fix('scroll0.jpg','scroll1.jpg',(372,1036,486,1068),19)
#seal_fix('cover0.jpg','cover1.jpg',(360,1088,496,1122),24,(236,214,190))
print('ok')
