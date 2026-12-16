from PIL import Image,ImageDraw,ImageFilter,ImageFont
import numpy as np, math, random, subprocess, os, json
from concurrent.futures import ProcessPoolExecutor
W,H,FPS,N=1440,810,24,328
random.seed(67)
box=[]
windows=[]
streetlights=[]
shadows=[]
sites=[(-30,18),(-18,-18),(-6,18),(18,30),(18,-6),(42,6),(6,-30)]
names=['UE','gNB','AMF','SMF','UPF','DN','MSMF']
links=[(0,1),(1,4),(4,5),(1,2),(2,3),(3,4),(6,4)]
# Illustrative cells extend the coverage across the city during the opening.
cells=[(x,y,random.Random(x*997+y).uniform(4.0,8.6)) for x in range(-42,49,12) for y in range(-42,49,12)]
seed=(18,-6)
coverage_order=sorted(range(len(cells)),key=lambda i:(math.dist(cells[i][:2],seed),i))
coverage_hits={}
for i,index in enumerate(coverage_order):
 coverage_hits[index]=9.45 if i==0 else 10.05 if i==1 else 10.65+2.40*((i-2)/(len(cells)-3))**.63
mesh_links=[]
for i,(x,y,z) in enumerate(cells):
 for dx,dy in [(12,0),(0,12),(12,12)]:
  if dx and dy and random.Random(i).random()>.30:continue
  j=next((j for j,v in enumerate(cells) if v[:2]==(x+dx,y+dy)),None)
  if j is not None:mesh_links.append((i,j))
wake=[2.25,2.7,3.15,3.6,4.0,4.35,6.6]
hits=[12.42,10.4,11.85,10.93,9.42,11.35,6.6]
blue=(45,156,255);red=(255,56,45);teal=(73,212,255)
def ease(x):
 t=min(1,max(0,x));return t*t*(3-2*t)
def blend(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def cub(x,y,z,w,d,h,c):
 box.append((x,y,z,w,d,h,c))
def win(x,y,z,vertical,c,w):
 p=[(x+(0 if vertical else a*w/2),y+(a*w/2 if vertical else 0),z+b*.22) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 windows.append((p,c))
def style(base,top=False):
 f=random.uniform(.85,1.23)*(1.23 if top else 1)
 return tuple(int(k*f) for k in base)
for gx in range(-42,49,12):
 for gy in range(-42,49,12):
  cub(gx,gy,.03,10.2,10.2,.28,(44,48,54))
  for corner in (-1,1):
   streetlights.append((gx+5.05*corner,gy+4.85,1.03))
   cub(gx+5.05*corner,gy+4.85,.18,.075,.075,.94,(37,43,49))
  if (gx+gy)%24==0:
   streetlights.append((gx-4.75,gy-4.85,1.03))
  if (gx,gy) in sites:continue
  for dx,dy in [(-2.47,-2.47),(-2.47,2.47),(2.47,-2.47),(2.47,2.47)]:
   if random.random()<.12:continue
   x,y=gx+dx,gy+dy
   w,d=random.uniform(2.6,4.25),random.uniform(2.6,4.25)
   h=random.uniform(1.6,5.2)+random.random()**3*12
   c=style(random.choice([(42,54,66),(53,59,65),(61,64,65),(43,55,72),(67,64,61)]))
   cub(x,y,.15,w,d,h,c)
   cub(x,y,h+.15,w+.11,d+.11,.22,style(c,True))
   if random.random()<.82:
    cub(x+.3,y-.25,h+.37,w*.43,d*.49,.48,c)
   for z in np.arange(.9,h,.72):
    for q in [-.27,0,.27]:
     for sign in [-1,1]:
      wc=random.choice([(204,161,103),(81,111,145),(149,171,184),(234,184,119),(40,58,75),(58,75,90)])
      if random.random()<.42:win(x+w*q,y+sign*(d/2+.014),z,False,wc,w*.17)
      if random.random()<.42:win(x+sign*(w/2+.014),y+d*q,z,True,wc,d*.17)
# Distinct rooftop equipment, parapets, glass curtain walls and street-level planting.
detail_rng=random.Random(222)
for x,y,z,w,d,h,c in box.copy():
 if h<1.7 or z<.1:continue
 r=detail_rng
 dark=tuple(max(0,c-12) for c in c)
 light=tuple(min(255,c+15) for c in c)
 top=z+h+.22
 for b in [-1,1]:
  cub(x,y+b*d*.47,top,w*.98,.075,.12,light)
  cub(x+b*w*.47,y,top,.075,d*.98,.12,light)
 if h>4:
  for j in [-1,0,1]:
   cub(x+w*j*.29,y-d*.502,z,.055,.04,h,dark)
   cub(x+w*.502,y+d*j*.29,z,.04,.055,h,light)
 if h>8 and r.random()<.67:
  cub(x-.51,y+.47,top,.08,.08,1.4,(79,81,86))
  cub(x-.51,y+.47,top+1.36,.22,.10,.13,(159,103,72))
 if r.random()<.54:
  for n in range(2):
   cub(x+w*(.22+.13*n),y-d*.29,top,.28,.35,.22,(80,86,93))
for x in range(-44,49,12):
 for y in range(-44,49,12):
  if detail_rng.random()<.58:
   cub(x-2.8,y+4.6,.16,.14,.14,.65,(67,51,43))
   for j in range(4):
    cub(x-2.8+detail_rng.uniform(-.38,.38),y+4.6+detail_rng.uniform(-.35,.35),.62,.48,.54,.48,(35,52+detail_rng.randrange(16),51))
  if detail_rng.random()<.78:
   nx=x+detail_rng.choice([-.64,.55])
   cub(nx,y+5.15,.09,.35,.73,.23,detail_rng.choice([(107,116,130),(80,82,87),(100,64,58),(53,65,82)]))

for i,(x,y) in enumerate(sites):
 cub(x,y,.15,7.6,7.6,.42,(49,70,94))
 cub(x,y,.57,6.8,6.8,.39,(74,101,129))
 for j in [-1.8,0,1.8]:
  cub(x+j,y,.96,1.2,2.7,.76,(86,111,136))
 if i in [1,4]:
  cub(x,y,1.7,.31,.31,4.3,(105,123,146))
  for j in [-.62,.62]:
   cub(x+j,y,4.45,.32,.48,1.45,(110,139,170))
# Build the static geometry once. Each building and its windows use the same world space.
facepoints=[]; colors=[]
roof_shadows=[]
directions=[(0,-1,0),(1,0,0),(0,1,0),(-1,0,0),(0,0,1)]
for x,y,z,w,d,h,c in box:
 a,b=w/2,d/2
 if z<.2 and h>2:
  sx,sy=h*.43,-h*.32
  roof_shadows.append([(x-a,y-b,.021),(x+a,y-b,.021),(x+a+sx,y-b+sy,.021),(x+a+sx,y+b+sy,.021),(x-a+sx,y+b+sy,.021),(x-a,y+b,.021)])
 pts=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),(x-a,y-b,z+h),(x+a,y-b,z+h),(x+a,y+b,z+h),(x-a,y+b,z+h)]
 for ix,(f,shade) in enumerate(zip([(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],[.66,.76,.90,.81,1.21])):
  facepoints.append([pts[j] for j in f])
  colors.append(tuple(min(255,round(t*shade)) for t in c))
for p,c in windows:
 facepoints.append(p);colors.append(c)
faces=np.array(facepoints,dtype=np.float32)
centers=faces.mean(axis=1)
faces=faces.reshape(-1,3)
keys=[(0,(-66,-61,40),(6,7,0),1.08),(4.2,(-36,-48,43),(8,5,0),1.04),(8.35,(11,-49,45),(6,2,0),1.02),(10.9,(28,-51,53),(6,2,0),.99),(13.63,(34,-67,91),(6,2,0),.96)]
def spline(t):
 for i in range(len(keys)-1):
  if t<=keys[i+1][0]:break
 a,b=keys[i:i+2]
 p=min(1,max(0,(t-a[0])/(b[0]-a[0])))
 def cat(channel):
  aa,bb,cc,dd=(np.array(keys[j][channel]) for j in [max(0,i-1),i,i+1,min(i+2,len(keys)-1)])
  return .5*((2*bb)+(-aa+cc)*p+(2*aa-5*bb+4*cc-dd)*p*p+(-aa+3*bb-3*cc+dd)*p*p*p)
 return cat(1),cat(2),cat(3)
yy,xx=np.mgrid[:H,:W]
vignette=np.clip(1-.43*((xx-W*.5)**2/(W*.68)**2+(yy-H*.48)**2/(H*.69)**2),.43,1)
rng=np.random.default_rng(19);grain=rng.integers(-2,3,size=(H,W,1))
try:
 font=ImageFont.truetype('DejaVuSansMono.ttf',13)
except OSError:
 font=ImageFont.load_default(size=13)
def build(frame,network=True,anchors=False):
 t=frame/FPS
 camera,target,focal=spline(t)
 forward=target-camera;forward/=np.linalg.norm(forward)
 right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
 up=np.cross(right,forward)
 basis=np.stack([right,up,forward],axis=1)
 def project(points):
  cam=(np.array(points)-camera)@basis
  depth=np.maximum(cam[...,2],.5)
  return np.stack([W*.51+cam[...,0]*W*focal/depth,H*.51-cam[...,1]*W*focal/depth],axis=-1),cam[...,2]
 def points(pl):
  return [tuple(p) for p in project(pl)[0]]
 if anchors:
  loc=[(x,y,1.85 if i not in (1,4) else 5.9) for i,(x,y) in enumerate(sites)]
  return {name:[round(x/W,5),round(y/H,5)] for name,(x,y) in zip(names,points(loc))}
 img=Image.new('RGB',(W,H),(6,10,19));d=ImageDraw.Draw(img)
 d.polygon(points([(-130,-130,-1),(130,-130,-1),(130,130,-1),(-130,130,-1)]),fill=(11,19,33))
 d.polygon(points([(-52,-54,-.1),(50,-54,-.1),(50,54,-.1),(-52,54,-.1)]),fill=(20,25,32))
 for x,y,z in streetlights:
  d.line(points([(x-.27,y+.14,-.01),(x+.18,y-.82,-.01)]),fill=(69,56,43),width=2)
  d.line(points([(x-.12,y+.11,-.01),(x+.05,y-.61,-.01)]),fill=(123,95,61),width=1)
 for j in range(-48,49,12):
  d.line(points([(j-.96,-54,-.035),(j-.96,54,-.035)]),fill=(40,46,50))
  d.line(points([(-54,j+.98,-.035),(54,j+.98,-.035)]),fill=(40,46,50))
 d.polygon(points([(51,-72,-.4),(84,-72,-.4),(84,72,-.4),(51,72,-.4)]),fill=(11,31,51))
 for y in range(-55,56,2):
  d.line(points([(52,y,-.35),(82,y+1,-.35)]),fill=(13,35,56))
 for j in range(-48,53,12):
  for z in range(-50,52,5):
   d.line(points([(j,z,-.03),(j,z+1.7,-.03)]),fill=(50,64,79))
   d.line(points([(z,j,-.03),(z+1.7,j,-.03)]),fill=(50,64,79))
 if network:
  for lane in range(8):
   for n in range(3):
    y=-48+lane*12+(.45 if n%2 else -.55)
    direction=1 if n%2 else -1
    x=((t*(3.8+lane*.19)*direction+lane*17.1+n*35.7)%100)-50
    ps,_=project([(x,y,.03),(x+direction*.77,y,.03)])
    start,end=[tuple(p) for p in ps]
    d.line([start,end],fill=(132,145,151) if direction>0 else (130,68,56),width=2)
    d.ellipse((end[0]-.7,end[1]-.7,end[0]+.7,end[1]+.7),fill=(241,219,188))
 shadow=Image.new('L',(W,H))
 sh=ImageDraw.Draw(shadow)
 for shape in roof_shadows:
  ps,dp=project(shape)
  if min(dp)>1:sh.polygon(ps.ravel().tolist(),fill=100)
 img=Image.composite(Image.new('RGB',(W,H),(9,14,22)),img,shadow.filter(ImageFilter.GaussianBlur(1.8)))
 d=ImageDraw.Draw(img)
 px,de=project(faces)
 px=px.reshape(-1,4,2);de=de.reshape(-1,4)
 good=(de.min(1)>1)&(px[:,:,0].max(1)>=0)&(px[:,:,0].min(1)<W)&(px[:,:,1].max(1)>=0)&(px[:,:,1].min(1)<H)
 order=np.argsort((centers-camera)@forward)[::-1]
 face_colors=np.array(colors,dtype=np.float32)
 # Distance haze and warm street bounce give the geometry depth.
 distance=(centers-camera)@forward
 fog=np.clip((distance-35)/144,0,.55)
 face_colors=face_colors*(1-fog[:,None])+np.array([25,41,59])*fog[:,None]
 ground_bounce=np.clip(1-centers[:,2]/5,0,1)*(.5+.5*np.sin(centers[:,0]*.22+centers[:,1]*.16))
 face_colors+=ground_bounce[:,None]*[13,7,.5]
 roof_light=(.5+.5*np.sin(centers[:,0]*.37+centers[:,1]*.25))*(centers[:,2]>3)
 face_colors+=roof_light[:,None]*[3,4,6]
 if network:
  impact=np.zeros(len(centers),dtype=np.float32)
  for (x,y),hit in zip(sites,hits):
   weight=ease((t-hit)/.68)*np.exp(-((centers[:,0]-x)**2+(centers[:,1]-y)**2)/63)
   impact=np.maximum(impact,weight)
  face_colors=np.clip(face_colors+impact[:,None]*[30,-5,-8],0,255)
 palette=face_colors.astype(np.uint8).tolist()
 for i in order[good[order]]:
  d.polygon(px[i].ravel().tolist(),fill=tuple(palette[i]))
 # Use a restrained bloom from actual lit windows and street fixtures.
 lp,ld=project(streetlights)
 for (x,y),z in zip(lp,ld):
  if z>0 and 0<x<W and 0<y<H:
   d.ellipse((x-1.3,y-1.3,x+1.3,y+1.3),fill=(232,175,101))
 ar=np.asarray(img).astype(np.float32)
 hot=np.minimum(np.maximum((ar.max(axis=2)-113)/1.2,0),95)[:,:,None]
 bloom_layer=Image.fromarray(np.clip(ar*hot/150,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))
 ar=ar*.99+np.asarray(bloom_layer)*.58
 ar=np.clip(ar*vignette[:,:,None]+grain*.57,0,255).astype(np.uint8)
 img=Image.fromarray(ar)
 if not network:return img
 neon=Image.new('RGBA',(W,H)); g=ImageDraw.Draw(neon)
 fine=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(fine)
 def rgba(c,a):return (*c,max(0,min(255,round(a))))
 loc=[(x,y,1.85 if i not in (1,4) else 5.9) for i,(x,y) in enumerate(sites)]
 pings=points(loc)
 cell_xy=points(cells)
 for index,(a,b) in enumerate(mesh_links):
  # Let a blue front travel down each new link before the endpoint lights.
  progress=ease((t-(1.65+(index*.73%2.8)))/.9)
  if not progress:continue
  ax,ay=cell_xy[a];bx,by=cell_xy[b]
  if max(ax,bx)<-35 or min(ax,bx)>W+35 or max(ay,by)<-35 or min(ay,by)>H+35:continue
  h=min(11,math.hypot(bx-ax,by-ay)*.14)
  def along(p):
   return (ax+(bx-ax)*p,ay+(by-ay)*p-math.sin(math.pi*p)*h)
  path=[along(progress*k/8) for k in range(9)]
  ink=(48,145,255) if index%4 else (73,179,255)
  g.line(path,fill=rgba(ink,148),width=6)
  d.line(path,fill=rgba(ink,182),width=2)
  first,second=(a,b) if coverage_hits[a]<=coverage_hits[b] else (b,a)
  spread=ease((t-coverage_hits[first]-.12)/(.52+min(.7,coverage_hits[second]-coverage_hits[first])))
  if spread:
   red_path=[along((k/8)*spread if first==a else 1-(k/8)*spread) for k in range(9)]
   g.line(red_path,fill=rgba(red,174),width=7)
   d.line(red_path,fill=rgba(red,208),width=2)
  pulse=(t*.59+index*.37)%1
  if progress>=pulse:
   x,y=along(pulse)
   signal=red if (pulse<=spread if first==a else 1-pulse<=spread) and spread>0 else (103,193,255)
   g.ellipse((x-4,y-4,x+4,y+4),fill=rgba(signal,190))
   d.ellipse((x-1,y-1,x+1,y+1),fill=rgba(signal,235))
 for i,(x,y) in enumerate(cell_xy):
  alpha=ease((t-2.1-(i*.41%2.1))/.65)
  if not alpha or not (-35<x<W+35 and -35<y<H+35):continue
  incident=ease((t-coverage_hits[i])/.28)
  c=blend((49,158,250),red,incident)
  r=4+incident*9
  g.ellipse((x-r,y-r,x+r,y+r),fill=rgba(c,175*alpha))
  d.ellipse((x-2,y-2,x+2,y+2),fill=rgba(c,224*alpha))
  phase=(t-coverage_hits[i])/.62
  if 0<=phase<=1:
   p=4+phase*22
   d.ellipse((x-p,y-p*.50,x+p,y+p*.50),outline=rgba(red,225*(1-phase)),width=2)
 for li,(a,b) in enumerate(links):
  visibility=ease((t-max(wake[a],wake[b]))/.75)
  if not visibility:continue
  start,end=np.array(loc[a]),np.array(loc[b])
  reach=ease((t-6.6)/2) if a==6 else 1
  seq=np.linspace(0,reach,37)
  path=start+(end-start)*seq[:,None];path[:,2]+=np.sin(seq*math.pi)*(3 if a==6 else 5)
  xy=points(path)
  k=ease((t-min(hits[a],hits[b])-.07)/.9)
  c=blend(red if a==6 else teal if li<3 else blue,red,k)
  g.line(xy,fill=rgba(c,207*visibility),width=9)
  d.line(xy,fill=rgba(c,195*visibility),width=2)
  for j in range(4):
   p=(t*(.64 if a==6 else .46)+j/4+li*.16)%1
   if p>reach:continue
   pos=start+(end-start)*p;pos[2]+=math.sin(p*math.pi)*(3 if a==6 else 5)
   x,y=points([pos])[0];g.ellipse((x-9,y-9,x+9,y+9),fill=rgba(c,250*visibility))
   d.ellipse((x-2,y-2,x+2,y+2),fill=rgba((229,246,255),252*visibility))
 for i,(x,y) in enumerate(pings):
  a=ease((t-wake[i])/.55)
  if not a:continue
  hit=ease((t-hits[i])/.42)
  c=blend(red if i==6 else blue,red,hit)
  g.ellipse((x-23,y-23,x+23,y+23),fill=rgba(c,197*a))
  d.ellipse((x-6,y-6,x+6,y+6),outline=rgba(c,255*a),width=2)
  d.ellipse((x-2,y-2,x+2,y+2),fill=rgba((237,248,255),255*a))
  for shift in [0,.5] if i==4 and t>=hits[i] else [0]:
   p=(t*(1.35 if hit else .72)+shift+i*.18)%1
   r=9+p*(54 if hit else 27)
   d.ellipse((x-r,y-r*.56,x+r,y+r*.56),outline=rgba(c,220*a*(1-p)),width=2)
  d.line([(x+5,y-7),(x+14,y-25),(x+28,y-25)],fill=rgba(c,220*a),width=1)
  label=names[i]; lw=d.textlength(label,font=font)
  d.rounded_rectangle((x+25,y-36,x+lw+37,y-16),radius=3,fill=rgba((5,11,21),217*a))
  d.text((x+31,y-34),label,font=font,fill=rgba(c,255*a))
 out=Image.alpha_composite(img.convert('RGBA'),neon.filter(ImageFilter.GaussianBlur(9)))
 out=Image.alpha_composite(out,fine)
 if t<.55:out=Image.blend(out,Image.new('RGBA',(W,H),(3,6,12,255)),1-ease(t/.55))
 return out.convert('RGB')
def work(frame):return build(frame).tobytes()
if __name__=='__main__':
 import sys
 if 'test' in sys.argv:
  build(112).save('/tmp/city-night-check.jpg')
  build(288).save('/tmp/city-night-red-check.jpg')
 else:
  build(N-1,network=False).save('city-monitor-night.webp',quality=88)
  proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-an','-c:v','libx264','-crf','20','-threads','3','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart','city-intro-night.mp4'],stdin=subprocess.PIPE)
  with ProcessPoolExecutor(max_workers=5) as pool:
   for frame in pool.map(work,range(N),chunksize=5):proc.stdin.write(frame)
  proc.stdin.close()
  if proc.wait():raise RuntimeError('Video encoding failed')
