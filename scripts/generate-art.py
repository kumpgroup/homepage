"""Draw conceptual vector artwork for the website, not experimental data."""
from pathlib import Path
import math

OUT=Path(__file__).resolve().parents[1]/'dist'/'assets'
OUT.mkdir(parents=True,exist_ok=True)
DEFS='''<defs>
<linearGradient id="surface" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f7faf9"/><stop offset=".45" stop-color="#e0eae9"/><stop offset="1" stop-color="#a9c5c9"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2=".4"><stop stop-color="#20444e"/><stop offset=".55" stop-color="#83afb6"/><stop offset="1" stop-color="#2b5861"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#e7bd84"/><stop offset=".5" stop-color="#fff0ce"/><stop offset="1" stop-color="#bc975f"/></linearGradient>
<linearGradient id="red" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#da6170"/><stop offset="1" stop-color="#8c142d"/></linearGradient>
<radialGradient id="glow"><stop stop-color="#f4bdc4" stop-opacity=".7"/><stop offset="1" stop-color="#f4bdc4" stop-opacity="0"/></radialGradient>
<radialGradient id="atom"><stop offset="0" stop-color="#d0e4e6"/><stop offset=".35" stop-color="#90b7be"/><stop offset="1" stop-color="#35616d"/></radialGradient>
<radialGradient id="redatom"><stop stop-color="#ffc2c7"/><stop offset=".5" stop-color="#d77885"/><stop offset="1" stop-color="#8d1b34"/></radialGradient>
<filter id="shadow" x="-30%" y="-50%" width="160%" height="200%"><feGaussianBlur stdDeviation="17"/></filter>
<filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="5"/></filter>
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".65" fill="#c2cfd0"/></pattern>
</defs>'''

def svg(contents,filename):
    text='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 680">'+DEFS+contents+'</svg>'
    (OUT/filename).write_text(text)

def plane(u,v,z=0):return (400+u*330+v*290,340-u*159+v*162-z)
def pt(p):return f'{p[0]:.2f},{p[1]:.2f}'
def path(points):return ' '.join(pt(p) for p in points)
def slab():
    top=[plane(-.5,-.5),plane(.5,-.5),plane(.5,.5),plane(-.5,.5)]
    bottom=[(x,y+53) for x,y in top]
    parts=['<ellipse cx="408" cy="459" rx="285" ry="71" fill="#40646b" opacity=".14" filter="url(#shadow)"/>']
    for i,(color,d) in enumerate([('#31515a',52),('#a0bfc4',37),('#254751',29),('#d2b188',20),('#b6ced0',12)]):
        points=[(x,y+d) for x,y in top]
        parts.append(f'<polygon points="{path(points)}" fill="{color}" stroke="#e1eaea" stroke-opacity=".3"/>')
    parts.append(f'<polygon points="{path(top)}" fill="url(#surface)" stroke="#b8cecf" stroke-width="1.3"/>')
    for i in range(23):
        v=-.5+i/22
        parts.append(f'<path d="M{pt(plane(-.5,v))} L{pt(plane(.5,v))}" fill="none" stroke="#adc4c8" stroke-width=".6" opacity=".5"/>')
        parts.append(f'<path d="M{pt(plane(v,-.5))} L{pt(plane(v,.5))}" fill="none" stroke="#adc4c8" stroke-width=".6" opacity=".5"/>')
    return parts

def mix(a,b,t):return '#'+''.join(f'{round(x*(1-t)+y*t):02x}' for x,y in zip(a,b))

parts=slab()
parts.insert(0,'<rect x="30" y="80" width="730" height="510" fill="url(#dots)" opacity=".4"/>')
parts.insert(1,'<ellipse cx="440" cy="286" rx="255" ry="180" fill="url(#glow)" opacity=".32"/>')
spins=[]
for i in range(25):
    for j in range(23):
        u=-.46+i*.92/24;v=-.46+j*.92/22
        centers=[(-.19,-.12),(.2,.19)]
        cu,cv=min(centers,key=lambda c:(u-c[0])**2+(v-c[1])**2)
        dx=u-cu;dy=v-cv;r=math.hypot(dx,dy);angle=math.atan2(dy,dx)
        tilt=math.exp(-((r-.12)/.072)**2)
        mz=math.tanh((r-.115)*25)
        x,y=plane(u,v)
        length=13
        ex=x+math.cos(angle+math.pi/2)*length*tilt
        ey=y-11*(.35+.65*abs(mz))+math.sin(angle+math.pi/2)*6*tilt
        if mz<0:color=mix((162,30,56),(226,142,149),1-abs(mz))
        else:color=mix((132,172,179),(37,91,111),abs(mz))
        spins.append((y,f'<g><ellipse cx="{x:.2f}" cy="{y+1:.2f}" rx="2.4" ry="1.2" fill="#2b6575" opacity=".13"/><path d="M{x:.2f},{y:.2f} L{ex:.2f},{ey:.2f}" stroke="{color}" stroke-width="2.65" stroke-linecap="round"/><circle cx="{ex:.2f}" cy="{ey:.2f}" r="2.4" fill="{color}"/><circle cx="{ex-.6:.2f}" cy="{ey-.7:.2f}" r=".65" fill="#fff" opacity=".45"/></g>'))
parts += [s for _,s in sorted(spins)]
parts.append('<path d="M79 468v33h77 M642 212h55v33" fill="none" stroke="#9bb1b5" stroke-width="1"/><circle cx="697" cy="245" r="2" fill="#a6192e"/>')
svg(''.join(parts),'spin-texture.svg')

# An isometric photonic ring and guided optical path, drawn as a concept.
parts=slab()
parts.append('<g transform="matrix(.94,-.45,.85,.46,-270,355)">')
parts.append('<path d="M120 250H280C325 250 325 175 370 175H650" fill="none" stroke="#214b59" stroke-width="17"/>')
parts.append('<path d="M120 250H280C325 250 325 175 370 175H650" fill="none" stroke="url(#gold)" stroke-width="11"/>')
parts.append('<ellipse cx="440" cy="340" rx="133" ry="131" fill="none" stroke="#2e6471" stroke-width="19"/>')
parts.append('<ellipse cx="440" cy="340" rx="133" ry="131" fill="none" stroke="url(#gold)" stroke-width="12"/>')
parts.append('<path d="M120 490H650" fill="none" stroke="#234d58" stroke-width="17"/><path d="M120 490H650" fill="none" stroke="url(#gold)" stroke-width="11"/>')
parts.append('<path d="M125 250H280C325 250 325 175 370 175H650" fill="none" stroke="#d83c60" stroke-width="4"/>')
parts.append('<ellipse cx="440" cy="340" rx="133" ry="131" fill="none" stroke="#bf3157" stroke-width="3" stroke-dasharray="135 35"/>')
for x in (160,610):
    for y in (250,490):parts.append(f'<rect x="{x-24}" y="{y-21}" width="48" height="42" rx="3" fill="url(#gold)" stroke="#b99b71" stroke-width="1"/>')
parts.append('</g><circle cx="413" cy="336" r="85" fill="url(#glow)" opacity=".5"/>')
parts.append('<path d="M128 151h75 M128 151v35" fill="none" stroke="#acc1c4"/><path d="M627 505h53v-33" fill="none" stroke="#acc1c4"/>')
svg(''.join(parts),'photonic-device.svg')

# Layered lattice / quantum materials illustration.
parts=['<rect x="50" y="105" width="700" height="450" fill="url(#dots)" opacity=".35"/><ellipse cx="401" cy="508" rx="258" ry="60" fill="#486970" opacity=".13" filter="url(#shadow)"/>']
for level in range(3):
    z=(level-1)*94
    atoms=[]
    for i in range(8):
        for j in range(7):
            u=-.42+i*.84/7;v=-.4+j*.8/6
            x,y=plane(u,v,z)
            for du,dv in ((.84/7,0),(0,.8/6)):
                if u+du<.45 and v+dv<.44:
                    ex,ey=plane(u+du,v+dv,z)
                    parts.append(f'<line x1="{x}" y1="{y}" x2="{ex}" y2="{ey}" stroke="{["#b4cbcf","#bfb0b2","#a1c0c4"][level]}" stroke-width="2.5"/>')
            if level<2 and i%2==0 and j%2==0:
                ex,ey=plane(u,v,z+94)
                parts.append(f'<line x1="{x}" y1="{y}" x2="{ex}" y2="{ey}" stroke="#adc2c5" stroke-opacity=".35" stroke-dasharray="3 5"/>')
            color='url(#redatom)' if level==1 else 'url(#atom)'
            atoms.append((y,f'<circle cx="{x}" cy="{y}" r="{9 if level==1 else 7.8}" fill="{color}"/><circle cx="{x-2.5}" cy="{y-2.7}" r="1.6" fill="#fff" opacity=".45"/>'))
    parts += [s for _,s in sorted(atoms)]
parts.append('<path d="M92 230h30 M92 230v175h30" fill="none" stroke="#9bb4b9"/><circle cx="92" cy="318" r="3" fill="#a6192e"/>')
svg(''.join(parts),'quantum-lattice.svg')

parts=slab()
parts.append('<g transform="matrix(.94,-.45,.85,.46,-225,375)">')
parts.append('<rect x="225" y="185" width="365" height="285" rx="6" fill="#264b57" stroke="#789c9f" stroke-width="3"/>')
parts.append('<rect x="245" y="205" width="325" height="245" rx="4" fill="#ccd9d5"/>')
for i in range(15):
    x=258+i*21
    parts.append(f'<rect x="{x}" y="215" width="8" height="225" fill="url(#gold)"/>')
parts.append('<rect x="240" y="211" width="338" height="14" fill="url(#gold)"/><rect x="240" y="428" width="338" height="14" fill="url(#gold)"/>')
for j in range(9):
    y=242+j*22
    parts.append(f'<path d="M160 {y} Q300 {y-20} 407 {y} T650 {y}" fill="none" stroke="#b22848" stroke-width="2" opacity="{.15+.06*(4-abs(j-4))}"/>')
parts.append('<rect x="150" y="215" width="65" height="65" fill="url(#gold)"/><rect x="600" y="380" width="65" height="65" fill="url(#gold)"/></g>')
parts.append('<path d="M92 190v-33h55 M637 486h55v-30" fill="none" stroke="#9cb7bb"/>')
svg(''.join(parts),'acoustic-resonator.svg')

# An exploded device stack for the lab methods page.
parts=['<ellipse cx="405" cy="524" rx="245" ry="56" fill="#45636a" opacity=".16" filter="url(#shadow)"/>']
for level,(color,z) in enumerate([('#2a4a55',-75),('#9ab9bf',-30),('#e2e8df',15),('#b56477',60),('#f0f4ef',108)]):
    p=[plane(-.4,-.4,z),plane(.4,-.4,z),plane(.4,.4,z),plane(-.4,.4,z)]
    p2=[(x,y+10) for x,y in p]
    parts.append(f'<polygon points="{path(p2)}" fill="#45636c" opacity=".7"/><polygon points="{path(p)}" fill="{color}" stroke="#d6e0de" stroke-width="1"/>')
    if level in (1,4):
        for i in range(8):
            u=-.32+i*.64/7
            for j in range(7):
                v=-.3+j*.6/6;x,y=plane(u,v,z+2)
                parts.append(f'<circle cx="{x}" cy="{y}" r="3.4" fill="{["#bc6075","#426a72"][level==4]}" opacity=".65"/>')
for u,v in ((-.4,-.4),(.4,-.4),(.4,.4),(-.4,.4)):
    p1=plane(u,v,115);p2=plane(u,v,-90)
    parts.append(f'<path d="M{pt(p1)}L{pt(p2)}" stroke="#92b1b5" stroke-dasharray="3 7" stroke-width="1"/>')
svg(''.join(parts),'lab-device.svg')

(OUT/'mark.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><g fill="none" stroke="#a6192e" stroke-width="1.5"><ellipse cx="24" cy="24" rx="21" ry="9" transform="rotate(-45 24 24)"/><ellipse cx="24" cy="24" rx="21" ry="9" transform="rotate(45 24 24)"/><circle cx="24" cy="24" r="16"/></g><circle cx="24" cy="24" r="3.5" fill="#a6192e"/><circle cx="9.3" cy="9.3" r="2.6" fill="#a6192e"/><circle cx="38.7" cy="38.7" r="2.6" fill="#a6192e"/></svg>''')
print('Created',len(list(OUT.glob('*.svg'))),'conceptual SVG illustrations')
