#!/usr/bin/env python3
"""Build baseline and DOE STL blades from the supplied station definition."""
import argparse, csv, math, random, struct
from pathlib import Path

# [span radius m, chord m, twist degrees, thickness/chord], transcribed from input.
STATIONS = [
 (1.50,3.542,13.308,1.00),(2.87,3.542,13.308,1.00),(4.44,3.854,13.308,.85),(6.28,4.167,13.308,.65),
 (7.57,4.557,13.308,.48),(10.50,4.652,13.308,.40),(11.75,4.458,11.480,.35),(13.69,4.249,10.162,.30),
 (18.68,4.007,9.011,.25),(20.31,3.748,7.795,.25),(22.18,3.502,6.544,.24),(24.05,3.256,5.361,.21),
 (25.91,3.010,4.188,.18),(27.58,2.764,3.125,.18),(29.50,2.518,2.319,.18),(31.46,2.313,1.526,.18),
 (33.32,2.086,.863,.18),(35.01,1.850,.550,.18),(38.88,1.680,.370,.18),(40.81,1.540,.220,.18),
 (42.50,1.420,.106,.18),(44.20,1.320,.050,.18),(45.40,1.240,0,.18),(46.89,1.150,0,.18),
 (48.84,1.060,0,.18),(50.79,.980,0,.18),(52.75,.900,0,.18),(54.45,.830,0,.18),
 (56.37,.760,0,.18),(58.32,.690,0,.18),(60.22,.620,0,.18),(63.00,.500,0,.18)]
KNOTS=(0.,.15,.55,1.)

def pchip(xs, ys, x):
    h=[xs[i+1]-xs[i] for i in range(len(xs)-1)]; d=[(ys[i+1]-ys[i])/h[i] for i in range(len(h))]
    m=[0.]*len(xs)
    for i in range(1,len(xs)-1):
        if d[i-1]*d[i] <= 0: continue
        a=2*h[i]+h[i-1]; b=h[i]+2*h[i-1]; m[i]=(a+b)/(a/d[i-1]+b/d[i])
    def end(h0,h1,d0,d1):
        v=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if v*d0<=0: return 0.
        if d0*d1<0 and abs(v)>abs(3*d0): return 3*d0
        return v
    m[0]=end(h[0],h[1],d[0],d[1]); m[-1]=end(h[-1],h[-2],d[-1],d[-2])
    if x<=xs[0]: return ys[0]
    if x>=xs[-1]: return ys[-1]
    i=next(i for i in range(len(h)) if xs[i]<=x<=xs[i+1]); t=(x-xs[i])/h[i]
    return ((2*t**3-3*t**2+1)*ys[i]+(t**3-2*t**2+t)*h[i]*m[i]
            +(-2*t**3+3*t**2)*ys[i+1]+(t**3-t**2)*h[i]*m[i+1])

def sections(params):
    cs=(1.,*params[:3]); ds=(0.,*params[3:]); out=[]; n=72
    xc=[.5*(1-math.cos(math.pi*i/36)) for i in range(37)]
    for r,c0,tw0,tc in STATIONS:
        eta=(r-1.5)/61.5; scale=pchip(KNOTS,cs,eta); delta=pchip(KNOTS,ds,eta)
        if r<=2.87: scale,delta=1.,0.
        c=c0*scale; tw=math.radians(tw0+delta)
        if tc>=.95:
            # Match the clockwise airfoil perimeter at its downstream trailing
            # edge. The corrected chord direction places the trailing edge at +x.
            angle0=tw
            out.append([(c*.5*math.cos(angle0-2*math.pi*j/n),
                         c*.5*math.sin(angle0-2*math.pi*j/n),r) for j in range(n)]); continue
        q=max(0.,min(1.,(.45-tc)/.27)); m=.035*q; p=.4; yc=[]
        for x in xc:
            yc.append(m/p**2*(2*p*x-x*x) if x<p else m/(1-p)**2*((1-2*p)+2*p*x-x*x))
        yt=[max(5*tc*c*(.2969*math.sqrt(x)-.126*x-.3516*x*x+.2843*x**3-.1015*x**4),.005*x) for x in xc]
        # The inlet flow is +x: place the leading edge at -0.35c and trailing
        # edge at +0.65c so the flow meets the leading edge first.
        xx=[(x-.35)*c for x in xc]; yu=[yc[i]*c+yt[i] for i in range(37)]; yl=[yc[i]*c-yt[i] for i in range(37)]
        xx=list(reversed(xx))+xx[1:-1]; yy=list(reversed(yu))+yl[1:-1]; co,si=math.cos(tw),math.sin(tw)
        # Reverse perimeter order after mirroring x to retain the ring winding
        # and keep the surface loft consistent with the circular root stations.
        out.append([(x*co-y*si,x*si+y*co,r) for x,y in zip(xx[::-1],yy[::-1])])
    return out

def write_stl(rings,path,label):
    n=len(rings[0]); count=2*(len(rings)-1)*n+2*n
    with path.open('wb') as f:
        f.write(label.encode()[:80].ljust(80,b'\0')); f.write(struct.pack('<I',count))
        def tri(a,b,c):
            u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
            q=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]); z=math.sqrt(sum(t*t for t in q))
            if z: q=tuple(t/z for t in q)
            f.write(struct.pack('<12fH',*q,*a,*b,*c,0))
        for s in range(len(rings)-1):
            a,b=rings[s],rings[s+1]
            for j in range(n):
                k=(j+1)%n; tri(a[j],a[k],b[k]); tri(a[j],b[k],b[j])
        for ring,reverse in ((rings[0],True),(rings[-1],False)):
            center=tuple(sum(v[i] for v in ring)/n for i in range(3))
            for j in range(n):
                k=(j+1)%n; tri(center,ring[k],ring[j]) if reverse else tri(center,ring[j],ring[k])

def lhs(n):
    rng=random.Random(2026); cols=[]
    for _ in range(6):
        order=list(range(n)); rng.shuffle(order); cols.append([(v+rng.random())/n for v in order])
    lo=(.8,.8,.8,-4.,-4.,-4.); hi=(1.2,1.2,1.2,4.,4.,4.)
    return [[lo[j]+cols[j][i]*(hi[j]-lo[j]) for j in range(6)] for i in range(n)]

def read_doe(path):
    result=[]
    with Path(path).open(newline='',encoding='utf-8-sig') as f:
        for ln,row in enumerate(csv.reader(f),1):
            if not row: continue
            try: vals=[float(v) for v in row[1:7]]
            except ValueError:
                if ln==1: continue
                raise ValueError(f'Invalid numeric DOE row {ln}')
            if len(vals)!=6: raise ValueError(f'DOE row {ln} needs ID plus six values')
            result.append(vals)
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--samples',type=int,default=200)
    ap.add_argument('--doe-csv')
    ap.add_argument('--parameters',nargs=6,type=float,metavar=('C_IN','C_MID','C_TIP','TW_IN','TW_MID','TW_TIP'))
    ap.add_argument('--output',type=Path)
    a=ap.parse_args()
    if a.samples<0: ap.error('--samples cannot be negative')
    if (a.parameters is None) != (a.output is None): ap.error('--parameters and --output must be used together')
    if a.parameters is not None:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        write_stl(sections(a.parameters),a.output,'SuppliedStationVariant')
        print(f'Wrote parameterized blade {a.output}')
        return
    root=Path(__file__).resolve().parent; case=root/'case/constant/triSurface'; case.mkdir(parents=True,exist_ok=True)
    write_stl(sections([1,1,1,0,0,0]),case/'blade.stl','SuppliedStationBaseline')
    print(f'Wrote baseline {case/"blade.stl"}')
    if a.samples==0: return
    designs=root/'designs'; designs.mkdir(exist_ok=True)
    rows=read_doe(a.doe_csv) if a.doe_csv else lhs(200); rows=rows[:a.samples]
    if not a.doe_csv:
        with (designs/'doe_200_samples.csv').open('w',newline='') as f:
            w=csv.writer(f); w.writerow(['SampleID','ChordScale_Inboard','ChordScale_Mid','ChordScale_Tip','TwistDelta_Inboard_deg','TwistDelta_Mid_deg','TwistDelta_Tip_deg'])
            for i,row in enumerate(rows,1): w.writerow([i,*row])
    for i,row in enumerate(rows,1):
        dest=designs/f'blade_sample_{i:03d}.stl'; write_stl(sections(row),dest,f'SuppliedStation_{i:03d}')
        if i==1 or i%25==0: print(f'Wrote {dest} ({i}/{len(rows)})')

if __name__=='__main__': main()
