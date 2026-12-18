#!/usr/bin/env python3
"""The Leaning Loaf - procedural 1024x1024 PNG, Python stdlib only."""
import math, os, struct, zlib

S = 2                 # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

def C(hexs):
    return (int(hexs[1:3],16), int(hexs[3:5],16), int(hexs[5:7],16))

# palette
INK    = C('#5a3421')
CREAM  = C('#fff3d6')
WALL_T = C('#fbe8bd'); WALL_B = C('#f3c98f')
WOOD   = C('#b06a35'); WOOD_D = C('#8a4d24'); WOOD_L = C('#c9854a')
MINT   = C('#57b8a2'); MINT_D = C('#2f7f74'); MINT_L = C('#9fe0cf')
FACE   = C('#fff6df')
TEAL_D = C('#1e4a4a')
LOAF   = C('#e79a3c'); LOAF_D = C('#b85f1e'); LOAF_L = C('#f7c46a'); LOAF_XL = C('#ffe0a0')
RED    = C('#c14b36'); PINK = C('#f2a18f')
WHITE  = C('#ffffff'); FLOUR = C('#fffdf4')
SKY    = C('#bfe3dd')

def span(y, x0, x1, col, a=1.0):
    if y < 0 or y >= H: return
    x0 = max(0, x0); x1 = min(W-1, x1)
    if x1 < x0: return
    i = (y*W + x0)*3; n = x1-x0+1
    if a >= 0.999:
        buf[i:i+n*3] = bytes(col)*n
    else:
        r,g,b = col; ia = 1.0-a
        for k in range(i, i+n*3, 3):
            buf[k]   = int(buf[k]*ia + r*a)
            buf[k+1] = int(buf[k+1]*ia + g*a)
            buf[k+2] = int(buf[k+2]*ia + b*a)

def poly(pts, col, a=1.0):
    p = [(x*S, y*S) for x,y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0,int(min(ys))), min(H-1,int(max(ys)))
    n = len(p)
    for y in range(y0, y1+1):
        yc = y + 0.5; xs = []
        for i in range(n):
            x1,y1_ = p[i]; x2,y2_ = p[(i+1)%n]
            if (y1_ <= yc < y2_) or (y2_ <= yc < y1_):
                xs.append(x1 + (yc-y1_)*(x2-x1)/(y2_-y1_))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            span(y, int(round(xs[i])), int(round(xs[i+1])), col, a)

def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy-ry)*S), int((cy+ry)*S)+1):
            dy = (yy/S - cy)/ry
            if abs(dy) >= 1: continue
            dx = rx*math.sqrt(1-dy*dy)
            span(yy, int((cx-dx)*S), int((cx+dx)*S), col, a)
    else:
        pts = []
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(72):
            t = 2*math.pi*i/72
            ex, ey = rx*math.cos(t), ry*math.sin(t)
            pts.append((cx+ex*cr-ey*sr, cy+ex*sr+ey*cr))
        poly(pts, col, a)

def capsule(p1, p2, w, col, a=1.0):
    (x1,y1),(x2,y2) = p1,p2
    dx,dy = x2-x1, y2-y1; L = math.hypot(dx,dy) or 1
    nx,ny = -dy/L*w/2, dx/L*w/2
    poly([(x1+nx,y1+ny),(x2+nx,y2+ny),(x2-nx,y2-ny),(x1-nx,y1-ny)], col, a)
    ellipse(x1,y1,w/2,w/2,col,a); ellipse(x2,y2,w/2,w/2,col,a)

def stroke(pts, w, col, a=1.0, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(seq)-1):
        capsule(seq[i], seq[i+1], w, col, a)

def rrect(cx, cy, w, h, r, col, a=1.0, rot=0.0):
    pts = []
    for (ccx,ccy,a0) in [(cx+w/2-r,cy-h/2+r,-90),(cx+w/2-r,cy+h/2-r,0),
                         (cx-w/2+r,cy+h/2-r,90),(cx-w/2+r,cy-h/2+r,180)]:
        for i in range(13):
            t = math.radians(a0 + 90*i/12)
            pts.append((ccx+r*math.cos(t), ccy+r*math.sin(t)))
    if rot:
        cr,sr = math.cos(rot),math.sin(rot)
        pts = [(cx+(x-cx)*cr-(y-cy)*sr, cy+(x-cx)*sr+(y-cy)*cr) for x,y in pts]
    poly(pts, col, a)
    return pts

def cubic(p0,p1,p2,p3,n=28):
    out=[]
    for i in range(n+1):
        t=i/n; u=1-t
        out.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return out

def shape(segs):
    """segs: list of cubic tuples, chained."""
    pts=[]
    for s in segs:
        pts += cubic(*s)[:-1]
    return pts

def rot_pt(p, c, ang):
    cr,sr = math.cos(ang), math.sin(ang)
    return (c[0]+(p[0]-c[0])*cr-(p[1]-c[1])*sr,
            c[1]+(p[0]-c[0])*sr+(p[1]-c[1])*cr)

# ---------------- background ----------------
for y in range(H):
    t = y/H
    col = tuple(int(WALL_T[i]*(1-t)+WALL_B[i]*t) for i in range(3))
    span(y, 0, W-1, col)

# round window, upper left, small and faint
ellipse(128,140,92,92,INK,0.40)
ellipse(128,140,84,84,SKY,0.85)
ellipse(98,108,44,32,WHITE,0.35)
capsule((128,58),(128,222),8,INK,0.35)
capsule((46,140),(210,140),8,INK,0.35)
# faint shelf low right, fills negative space without competing
capsule((742,668),(982,668),12,WOOD_D,0.28)
for (jx,jw,jh,jc) in [(800,48,70,C('#d98d5f')),(872,42,56,C('#8fb8a8')),(938,50,80,C('#c96f4a'))]:
    rrect(jx,668-jh/2,jw,jh,11,jc,0.30)
    rrect(jx,668-jh-5,jw*0.7,13,6,WOOD_D,0.28)
# warm glow behind the pair
ellipse(545,430,470,390,WHITE,0.10)
ellipse(545,430,340,285,WHITE,0.08)

# table
poly([(0,822),(1024,822),(1024,1024),(0,1024)], WOOD)
poly([(0,822),(1024,822),(1024,852),(0,852)], WOOD_L)
capsule((0,824),(1024,824),7,INK,0.65)
for yy in (905,962):
    capsule((0,yy),(1024,yy),5,WOOD_D,0.55)
for (x1,y1,x2) in [(90,880,330),(560,935,850),(180,990,470),(700,885,960)]:
    capsule((x1,y1),(x2,y1),6,WOOD_D,0.35)

# soft shadow under robot
ellipse(430,902,285,38,INK,0.18)
ellipse(430,898,215,27,INK,0.14)

# ---------------- robot (leaning left) ----------------
LEAN = math.radians(-9)
RC = (385, 640)   # body centre pivot

def rp(p): return rot_pt(p, RC, LEAN)

# lifted counterbalance leg (to the left, foot kicked up) - behind body
capsule(rp((330,755)), rp((232,792)), 56, MINT_D)
capsule(rp((330,755)), rp((232,792)), 42, MINT)
# shoe on lifted foot: red upper, thin cream sole
ellipse(*rp((208,800)), 50, 30, RED, 1.0, rot=LEAN-0.35)
ellipse(*rp((204,816)), 46, 11, CREAM, 1.0, rot=LEAN-0.35)
# planted leg, thicker
capsule(rp((430,760)), (455,868), 60, MINT_D)
capsule(rp((430,760)), (455,868), 46, MINT)
ellipse(472,886,62,30,RED)
ellipse(472,900,60,12,CREAM)

# body: shorter and chubbier
body_pts = rrect(385,660,276,248,92,MINT,1.0,rot=LEAN)
stroke(body_pts, 9, INK, 0.85, closed=True)
# belly panel
belly = rrect(392,690,168,168,62,FACE,1.0,rot=LEAN)
stroke(belly, 6, MINT_D, 0.8, closed=True)
# belly heart-ish dial: red button + gauge
ellipse(*rp((392,655)), 30,30, RED)
ellipse(*rp((382,645)), 10,10, WHITE,0.8)
capsule(rp((350,725)), rp((435,725)), 12, MINT_D, 0.75)
for i in range(3):
    ellipse(*rp((365+i*28,758)), 9,9, [LOAF,RED,MINT_D][i])
# body shading + highlight
ellipse(*rp((300,610)), 52,110, WHITE,0.20, rot=LEAN)
ellipse(*rp((478,700)), 40,105, MINT_D,0.30, rot=LEAN)
# red collar
capsule(rp((318,562)), rp((452,542)), 20, RED, 0.9)

# both arms stretched diagonally up-right to the tray underside
# far arm (shallow diagonal to far hand)
capsule((500,578), (742,462), 44, MINT_D)
capsule((500,578), (742,462), 31, C('#3d9484'))
# near arm (steeper diagonal to near hand)
capsule((482,622), (602,456), 48, MINT_D)
capsule((482,622), (602,456), 35, MINT_L)
# elbow joints on the lines

# head
head_pts = rrect(372,438,292,248,96,MINT,1.0,rot=LEAN)
stroke(head_pts, 9, INK, 0.9, closed=True)
# ear caps, tucked against the head
ellipse(*rp((266,452)), 26,40, RED,1.0,rot=LEAN)
ellipse(*rp((508,422)), 30,44, RED,1.0,rot=LEAN)
ellipse(*rp((266,452)), 13,22, LOAF_L,1.0,rot=LEAN)
ellipse(*rp((508,422)), 15,25, LOAF_L,1.0,rot=LEAN)
# face screen
face_pts = rrect(376,448,238,196,78,FACE,1.0,rot=LEAN)
stroke(face_pts, 6, MINT_D, 0.85, closed=True)
ellipse(*rp((300,390)), 60,34, WHITE,0.45,rot=LEAN-0.4)

# eyes: big, looking up-right at the loaf, proud not panicked
for (ex,ey) in [(322,432),(438,418)]:
    c = rp((ex,ey))
    ellipse(c[0],c[1],43,52,WHITE,1.0,rot=LEAN)
    stroke([(c[0]+43*math.cos(t), c[1]+52*math.sin(t)) for t in
            [2*math.pi*i/40 for i in range(40)]], 6, INK, 0.85, closed=True)
    p = (c[0]+19, c[1]-19)          # pupil up-right, locked on the loaf
    ellipse(p[0],p[1],21,26,TEAL_D)
    ellipse(p[0]+7,p[1]-9,7,9,WHITE)
    ellipse(p[0]-6,p[1]+8,4,5,WHITE,0.9)
# proud raised brows, clear of the hat band
stroke([rp((288,376)), rp((324,362)), rp((360,372))], 11, INK, 0.95)
stroke([rp((404,362)), rp((442,348)), rp((478,358))], 11, INK, 0.95)
# open delighted smile
mouth = shape([((356,498),(380,540),(428,540),(452,494)),
               ((452,494),(424,516),(384,518),(356,498))])
mouth = [rp(p) for p in mouth]
poly(mouth, C('#7a3325'))
stroke(mouth, 7, INK, 0.9, closed=True)
ellipse(*rp((404,522)), 22,10, PINK, 0.95, rot=LEAN)
# rosy cheeks
ellipse(*rp((292,500)), 30,19, PINK, 0.75, rot=LEAN)
ellipse(*rp((482,486)), 30,19, PINK, 0.75, rot=LEAN)

# antenna (one visible, ball) - other hidden under hat
capsule(rp((470,330)), rp((512,268)), 13, MINT_D)
ellipse(*rp((518,258)), 21,21, RED)
ellipse(*rp((511,251)), 7,7, WHITE,0.85)

# chef hat, slipped sideways over left antenna, lifted clear of brows
hat_c = rp((298,298))
ellipse(hat_c[0]+6, hat_c[1]+16, 128, 62, INK, 0.18, rot=LEAN-0.18)
for (dx,dy,rx,ry) in [(-80,-26,60,50),(-20,-58,76,62),(50,-42,62,52),(4,-4,88,48)]:
    ellipse(hat_c[0]+dx, hat_c[1]+dy, rx, ry, FLOUR, 1.0, rot=LEAN-0.18)
# soft shading crescents instead of outlines
for (dx,dy,rx,ry) in [(-52,-2,44,30),(38,-12,42,28)]:
    ellipse(hat_c[0]+dx, hat_c[1]+dy, rx, ry, C('#e8dcc4'), 0.45, rot=LEAN-0.18)
band = rrect(hat_c[0]+14, hat_c[1]+30, 152, 44, 20, CREAM, 1.0, rot=LEAN-0.18)
stroke(band, 7, INK, 0.75, closed=True)
ellipse(hat_c[0]-34, hat_c[1]-62, 34,19, WHITE, 0.95, rot=-0.4)

# flour dusting on robot: small solid clusters, not bubbles
for (fx,fy) in [(468,538),(348,606),(452,694),(312,724),(392,382)]:
    c = rp((fx,fy))
    for (dx,dy,fr) in [(0,0,11),(-11,5,8),(10,6,7),(2,-7,6)]:
        ellipse(c[0]+dx,c[1]+dy,fr,fr*0.55,FLOUR,0.88,rot=LEAN)
for (fx,fy) in [(330,545),(430,565),(370,760),(480,640),(282,470)]:
    c=rp((fx,fy)); ellipse(c[0],c[1],6,4,FLOUR,0.95)

# ---------------- tray + giant leaning loaf ----------------
# tray: oval platter under the loaf only, tilted down to the right
ellipse(700,458,196,32,INK,0.9,rot=0.06)
ellipse(700,450,196,30,C('#8a5a33'),1.0,rot=0.06)
ellipse(700,444,176,22,C('#b07c48'),1.0,rot=0.06)
# hands gripping tray underside (floury mitts)
for (hx,hy) in [(602,476),(742,484)]:
    ellipse(hx,hy,38,30,MINT,1.0,rot=0.1)
    stroke([(hx+38*math.cos(t),hy+30*math.sin(t)) for t in
            [2*math.pi*i/36 for i in range(36)]],6,INK,0.8,closed=True)
    for f in range(3):
        capsule((hx-17+f*17,hy-16),(hx-13+f*17,hy-34),12,MINT_L)
    ellipse(hx-7,hy+4,14,9,FLOUR,0.85,rot=0.2)

# THE LOAF: narrow base, leaning hard right, tip drooping past the tray
loaf = shape([
    ((568,440),(572,335),(605,232),(692,162)),    # left flank leaning right
    ((692,162),(782,108),(880,122),(930,196)),    # crown overhanging right
    ((930,196),(958,262),(946,342),(902,388)),    # drooping tip hangs low
    ((902,388),(872,352),(848,338),(824,352)),    # fold notch under droop
    ((824,352),(822,400),(820,436),(786,444)),    # right underside
    ((786,444),(700,452),(600,452),(568,440)),    # narrow flat base
])
poly(loaf, LOAF)
# shading: dark underside + under the droop, light crown
shade = shape([
    ((590,444),(700,454),(800,446),(822,356)),
    ((822,356),(778,404),(672,414),(590,444)),
])
poly(shade, LOAF_D, 0.50)
droop_shade = shape([
    ((902,388),(946,342),(954,262),(926,202)),
    ((926,202),(908,282),(876,348),(902,388)),
])
poly(droop_shade, LOAF_D, 0.45)
crown = shape([
    ((596,322),(622,222),(700,152),(792,128)),
    ((792,128),(722,192),(664,282),(642,352)),
    ((642,352),(612,352),(596,340),(596,322)),
])
poly(crown, LOAF_L, 0.72)
ellipse(742,162,88,28,LOAF_XL,0.5,rot=0.14)
stroke(loaf, 10, INK, 0.92, closed=True)
# fold crease where the droop bends
crease = cubic((824,352),(850,318),(868,276),(874,232),20)
stroke(crease, 8, LOAF_D, 0.85)
# sourdough scoring: flat lens-shaped slashes lying on the crust
for (cx,cy,ln) in [(662,322,84),(738,348,88),(808,366,76)]:
    ang = -0.72; dx,dy = math.cos(ang), math.sin(ang)
    nx,ny = -dy, dx
    for (off,wd,col,al) in [(7,11,LOAF_D,0.9),(0,10,LOAF_XL,0.97)]:
        a=(cx-dx*ln/2, cy-dy*ln/2+off); b=(cx+dx*ln/2, cy+dy*ln/2+off)
        lens = shape([(a,(cx+nx*wd,cy+ny*wd+off),(cx+nx*wd,cy+ny*wd+off),b),
                      (b,(cx-nx*wd,cy-ny*wd+off),(cx-nx*wd,cy-ny*wd+off),a)])
        poly(lens, col, al)
    stroke([(cx-dx*ln/3,cy-dy*ln/3),(cx+dx*ln/3,cy+dy*ln/3)], 5, C('#fff6da'), 0.95)
# crust speckles + flour dust on loaf
for (fx,fy) in [(655,252),(735,205),(812,248),(688,392),(782,158),(878,222),(622,398),(845,300)]:
    ellipse(fx,fy,7,5,LOAF_D,0.55,rot=0.4)
for (fx,fy,fr) in [(682,192,24),(800,150,20),(880,248,15)]:
    ellipse(fx,fy,fr,fr*0.5,FLOUR,0.30,rot=0.3)
# crumbs falling from the drooping tip
for (fx,fy,fr) in [(918,430,9),(944,478,7),(896,512,6),(712,512,6),(800,528,5)]:
    ellipse(fx,fy,fr,fr*0.8,LOAF_L,0.95)
    ellipse(fx-2,fy-2,fr*0.45,fr*0.35,LOAF_XL,0.9)
# flour puff where loaf meets tray
for (fx,fy,fr) in [(562,448,18),(548,434,12)]:
    ellipse(fx,fy,fr,fr*0.6,FLOUR,0.85)

# flour footprints / dust on table
for (fx,fy,fr,fa) in [(255,908,34,0.30),(355,942,42,0.24),(605,918,48,0.20),
                      (765,950,38,0.18),(525,966,30,0.20)]:
    ellipse(fx,fy,fr,fr*0.30,FLOUR,fa)
for (fx,fy) in [(300,888),(425,928),(660,946),(822,908)]:
    ellipse(fx,fy,13,6,FLOUR,0.5,rot=0.3)

# gentle vignette
for i in range(18):
    a = 0.007
    poly([(0,0),(1024,0),(1024,26-i),(0,26-i)], INK, a)
    poly([(0,1024),(1024,1024),(1024,998+i),(0,998+i)], INK, a)
    poly([(0,0),(26-i,0),(26-i,1024),(0,1024)], INK, a)
    poly([(1024,0),(998+i,0),(998+i,1024),(1024,1024)], INK, a)

# ---------------- downscale + PNG ----------------
out = bytearray(1024*1024*3)
for y in range(1024):
    r0 = (2*y)*W*3; r1 = (2*y+1)*W*3; o = y*1024*3
    for x in range(1024):
        i0 = r0 + 6*x; i1 = r1 + 6*x; j = o + 3*x
        out[j]   = (buf[i0]+buf[i0+3]+buf[i1]+buf[i1+3])//4
        out[j+1] = (buf[i0+1]+buf[i0+4]+buf[i1+1]+buf[i1+4])//4
        out[j+2] = (buf[i0+2]+buf[i0+5]+buf[i1+2]+buf[i1+5])//4

def chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data +
            struct.pack('>I', zlib.crc32(tag+data) & 0xffffffff))

raw = b''.join(b'\x00' + bytes(out[y*1024*3:(y+1)*1024*3]) for y in range(1024))
png = (b'\x89PNG\r\n\x1a\n' +
       chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0)) +
       chunk(b'IDAT', zlib.compress(raw, 9)) +
       chunk(b'IEND', b''))

dest = '/output/entry.png' if os.path.isdir('/output') else os.path.join(os.getcwd(), 'entry.png')
with open(dest, 'wb') as f:
    f.write(png)
print(dest, len(png))
