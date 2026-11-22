"""MIRA two-row layout concept, v2: black boards with approximate parts, fans with blades, an enclosure.
One source of geometry for the GLB (NOVA) and the HTML viewers (repo with CDN, NOVA standalone).
Units mm. Model axes: X across the rows, Y along the slots (airflow), Z up from the mainboard top.
Part sizes follow the AFE BOM (MS9714, OPA197, TMUX6112, DG212B, ECP5 caBGA-256, AD9637, AD7616, LM317/337 …);
positions are illustrative, not the PCB placement.

usage: layout_two_rows.py <out-prefix> [three.min.js OrbitControls.js]"""
import json, math, random, sys
import numpy as np

CARD_W, CARD_H, CARD_T = 133.35, 90.0, 1.4          # spec 2.5, Слот_AFE.md
SLOT_L, SLOT_W, SLOT_H = 146.0, 7.5, 9.0            # APPROX DDR4-288 body with latches
SEAT = 3.0
PITCH = 18.0                                        # slot pitch for airflow (estimate)
XB = 60.0                                           # Crossbar envelope, spec 8.4
GAP = 5.0
X_IN = XB/2 + GAP + SLOT_W/2
X_OUT = X_IN + PITCH
X_AUX = X_OUT + 22.0
AUX_W, AUX_H = 110.0, 70.0
MB_X, MB_Y, MB_T = 2*(X_AUX+12), SLOT_L+20, 1.6
FAN, FAN_T = 80.0, 25.0
FAN_Y = -MB_Y/2 - FAN_T/2 - 4

C = dict(pcb='#141416', pcb2='#1b1c1f', gold='#c9a227', chip='#2c2d31', bga='#3a3b41', lid='#8e9096', lead='#b8bcc4',
         res='#3a3530', cap='#8a6b4a', ecap='#2b3c5c', ind='#3f3f44', slot='#202024', latch='#d8d2c2', conn='#e8e2d0',
         fan='#17171a', blade='#2b2c31', hub='#e0a64f', case='#8d939c', case_dark='#5d636b', glass='#9fb3c8', shield='#9fc7ff')

parts = []  # dict(kind, size, centre, colour, opacity, name, rot) — rot: [axis 'x'|'y'|'z', radians]
def add(kind, size, centre, colour, name='', opacity=1.0, rot=None, group='', metal=0.1):
    parts.append(dict(kind=kind, size=[float(v) for v in size], centre=[float(v) for v in centre], colour=colour,
                      opacity=float(opacity), name=name, rot=rot, group=group, metal=metal))
box = lambda *a, **k: add('box', *a, **k)
cyl = lambda *a, **k: add('cyl', *a, **k)       # size = (diameter, length, diameter), axis along local Y

rng = random.Random(7)

def card_part(x, face, y, z, w, h, t, colour, **k):
    """A part on a vertical card at slot x: (w along Y, h along Z, t out of the face). face = ±1."""
    box((t, w, h), (x + face*(CARD_T/2 + t/2), y, z), colour, **k)

def passives(x, face, y0, y1, z0, z1, n, group):
    for _ in range(n):
        w, h = rng.choice([(1.6, 0.8), (1.0, 0.5), (2.0, 1.25)])
        if rng.random() < .5: w, h = h, w
        card_part(x, face, rng.uniform(y0, y1), rng.uniform(z0, z1), w, h, 0.5, rng.choice([C['res'], C['cap'], C['cap']]), group=group)

def afe(x, face, name):
    g = name
    box((CARD_T, CARD_W, CARD_H), (x, 0, SEAT + CARD_H/2), C['pcb'], name=name, group=g)
    for i in range(72):  # gold edge fingers, both faces
        yy = -CARD_W/2 + 3.35 + i*1.75
        for f in (-1, 1): box((0.06, 1.0, 4.2), (x + f*(CARD_T/2+0.03), yy, SEAT + 2.4), C['gold'], group=g, metal=.8)
    # 16 channels along the bottom: DAC, 3 op-amps, line switch, range switch, passives
    for ch in range(16):
        yc = -CARD_W/2 + 6 + ch*(CARD_W - 12)/15
        z = SEAT + 12
        card_part(x, face, yc, z + 4, 4.4, 9.7, 1.2, C['chip'], group=g)                    # MS9714 TSSOP-28
        for j in range(3): card_part(x, face, yc - 1.8 + j*1.8, z + 13, 1.6, 2.9, 1.1, C['chip'], group=g)  # OPA197 SOT-23-5
        card_part(x, -face, yc, z + 4, 4.4, 5.0, 1.1, C['chip'], group=g)                   # TMUX6112 TSSOP-16, back face
        passives(x, face, yc - 3, yc + 3, z - 4, z + 20, 6, g)
        passives(x, -face, yc - 3, yc + 3, z - 4, z + 14, 3, g)
    for j in range(6): card_part(x, -face, -54 + j*21.5, SEAT + 30, 9.9, 3.9, 1.6, C['chip'], group=g)  # DG212B SOIC-16
    # upper area: card FPGA, oscilloscope ADCs and drivers, precise ADC, config, power
    card_part(x, face, -6, SEAT + 64, 14, 14, 1.7, C['bga'], group=g)                       # ECP5 caBGA-256
    card_part(x, face, -6, SEAT + 64, 9, 9, 1.9, C['lid'], group=g, metal=.6)
    for yy in (22, 38): card_part(x, face, yy, SEAT + 64, 9, 9, 0.9, C['chip'], group=g)    # AD9637 LFCSP-64
    for k in range(18): card_part(x, -face, -58 + k*6.6, SEAT + 52, 4.9, 3.9, 1.5, C['chip'], group=g)  # TPH2502 SOIC-8
    card_part(x, face, 52, SEAT + 62, 14, 14, 1.4, C['chip'], group=g)                      # AD7616 LQFP-80
    card_part(x, face, -36, SEAT + 72, 5.3, 5.3, 1.8, C['chip'], group=g)                   # W25Q128 SOIC-8
    card_part(x, face, -36, SEAT + 62, 3.2, 2.5, 1.0, C['lead'], group=g, metal=.7)          # 25 MHz oscillator
    for k in range(2):                                                                      # LM317M / LM337, SOT-223 with tab
        card_part(x, face, -58 + k*10, SEAT + 80, 6.5, 3.5, 1.6, C['chip'], group=g)
        card_part(x, face, -58 + k*10, SEAT + 83.2, 3.0, 1.2, 0.3, C['lead'], group=g, metal=.8)
    for k in range(4):                                                                      # electrolytic / bulk caps
        cx = x + face*(CARD_T/2 + 3)
        cyl((5, 6, 5), (cx, -46 + k*6.5, SEAT + 80), C['ecap'], group=g, rot=['z', math.pi/2])
    passives(x, face, -60, 60, SEAT + 44, SEAT + 86, 70, g)
    passives(x, -face, -60, 60, SEAT + 40, SEAT + 86, 50, g)

def slot(x, length, name):
    box((SLOT_W, length, SLOT_H), (x, 0, SLOT_H/2), C['slot'], name=name, group='slots')
    for s in (-1, 1): box((SLOT_W + 0.6, 4, SLOT_H + 4), (x, s*(length/2 - 2), (SLOT_H + 4)/2), C['latch'], group='slots')

def aux_card(x, face, name, colour_parts):
    g = name
    box((CARD_T, AUX_W, AUX_H), (x, 0, SEAT + AUX_H/2), C['pcb'], name=name, group=g)
    for i in range(40):
        for f in (-1, 1): box((0.06, 1.0, 4.2), (x + f*(CARD_T/2+0.03), -AUX_W/2 + 8 + i*2.3, SEAT + 2.4), C['gold'], group=g, metal=.8)
    for k, (yy, zz, w, h, t, col) in enumerate(colour_parts):
        card_part(x, face, yy, SEAT + zz, w, h, t, col, group=g, metal=.4 if col == C['ind'] else .1)
    passives(x, face, -50, 50, SEAT + 10, SEAT + 66, 45, g)

def build():
    parts.clear()
    box((MB_X, MB_Y, MB_T), (0, 0, -MB_T/2), C['pcb2'], name='Mainboard', group='mainboard')
    for (cx, cy) in [(-MB_X/2+5, -MB_Y/2+5), (MB_X/2-5, -MB_Y/2+5), (-MB_X/2+5, MB_Y/2-5), (MB_X/2-5, MB_Y/2-5)]:
        cyl((5, 12, 5), (cx, cy, -MB_T - 6), C['lead'], group='mainboard', rot=['x', math.pi/2], metal=.8)   # standoffs
    for k in range(60):                                                                       # mainboard passives
        box((rng.choice([1.6, 1.0]), rng.choice([0.8, 0.5]), 0.5), (rng.uniform(-MB_X/2+10, MB_X/2-10), rng.uniform(-MB_Y/2+5, MB_Y/2-5) if k % 2 else rng.uniform(-70, 70), 0.25),
            rng.choice([C['res'], C['cap']]), group='mainboard')
    for side in (-1, 1):
        for i, x in enumerate((X_IN, X_OUT)):
            n = f"AFE {'L' if side < 0 else 'R'}{i+1}"
            slot(side*x, SLOT_L, 'Slot ' + n)
            afe(side*x, -side if i == 0 else side, n)   # inner cards show their parts to the centre aisle
    slot(X_AUX, AUX_W + 10, 'Slot Power'); slot(-X_AUX, AUX_W + 10, 'Slot Forming')
    aux_card(X_AUX, 1, 'Power card', [(-30, 20, 10, 10, 6, C['ind']), (-14, 20, 10, 10, 6, C['ind']), (2, 20, 10, 10, 6, C['ind']),
             (24, 22, 7, 7, 1.0, C['chip']), (38, 40, 7, 7, 1.0, C['chip']), (-30, 46, 6.5, 3.5, 1.6, C['chip']), (40, 58, 12, 8, 6, C['conn'])])
    aux_card(-X_AUX, -1, 'Forming card', [(-30, 26, 14, 9, 9, C['conn']), (-10, 26, 14, 9, 9, C['conn']), (14, 24, 5, 4, 1.5, C['chip']),
             (26, 24, 5, 4, 1.5, C['chip']), (14, 44, 6.5, 3.5, 1.6, C['chip']), (34, 44, 10, 10, 6, C['ind'])])
    # Crossbar board on its connector, reference socket and optional shield
    box((40, 8, 8), (0, 0, 4), C['conn'], group='crossbar', name='Crossbar connector')
    box((XB, XB, 1.6), (0, 0, 8.8), C['pcb'], name='Crossbar board', group='crossbar')
    box((40, 50, 9), (0, 0, 9.6 + 4.5), '#c8a24a', name='Socket (reference)', group='crossbar', metal=.6)
    box((24, 24, 2.5), (0, 0, 9.6 + 10.2), '#d9b86a', group='crossbar', metal=.6)
    cyl((10, 0.6, 10), (0, 0, 9.6 + 11.7), '#2a2a2e', group='crossbar', rot=['x', math.pi/2])
    box((5, 5, 1.2), (24, 22, 9.6 + 0.6), C['chip'], group='crossbar')                         # EEPROM
    box((XB + 4, XB + 4, 34), (0, 0, 9.6 + 17), C['shield'], opacity=.14, name='Socket shield (option)', group='shield')
    # Zynq module under the board
    box((60, 60, 1.6), (0, 0, -MB_T - 9), C['pcb'], name='Zynq module', group='zynq')
    box((40, 8, 7), (0, 0, -MB_T - 4.5), C['conn'], group='zynq')
    box((17, 17, 1.8), (-8, 6, -MB_T - 10.7), C['bga'], group='zynq')
    box((12, 12, 2.0), (-8, 6, -MB_T - 10.8), C['lid'], group='zynq', metal=.6)
    for k in range(2): box((10, 13, 1.2), (14, -12 + k*16, -MB_T - 10.4), C['chip'], group='zynq')
    # fans with frame, corner posts, hub, 7 blades and a guard
    for fx in (-FAN/2 - 2, FAN/2 + 2):
        g = 'fans'
        y = FAN_Y; z = SEAT + FAN/2 + 4; b = 5.0
        for (sx, sz, ox, oz) in [(FAN, b, 0, FAN/2 - b/2), (FAN, b, 0, -FAN/2 + b/2), (b, FAN, FAN/2 - b/2, 0), (b, FAN, -FAN/2 + b/2, 0)]:
            box((sx, FAN_T, sz), (fx + ox, y, z + oz), C['fan'], group=g, name='Fan 80 mm' if ox == 0 and oz > 0 else '')
        for (ox, oz) in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
            box((12, FAN_T, 12), (fx + ox*(FAN/2 - 6), y, z + oz*(FAN/2 - 6)), C['fan'], group=g)
        cyl((FAN - 4, 2.0, FAN - 4), (fx, y + FAN_T/2 - 1, z), '#101012', group=g, opacity=.9)    # back plate ring (visual)
        cyl((30, FAN_T - 4, 30), (fx, y, z), C['blade'], group=g)
        cyl((22, 0.6, 22), (fx, y - FAN_T/2 + 1.6, z), C['hub'], group=g, metal=.3)
        for k in range(7):
            a = 2*math.pi*k/7
            add('blade', (24, 1.6, 12), (fx + math.cos(a)*25, y - 1, z + math.sin(a)*25), C['blade'], group=g, rot=['y', -a + 0.45])
        for r in (34, 22):                                                                     # wire guard rings
            add('ring', (2*r, 1.4, 1.4), (fx, y - FAN_T/2 - 2, z), '#3a3b40', group=g, metal=.7)
    # enclosure: base, back, two sides with vent slots, front panel with fan openings, smoked top
    W, D, H = MB_X + 40, MB_Y + 2*FAN_T + 40, 135.0
    yb = (FAN_Y - FAN_T/2 - 12 + MB_Y/2 + 20)/2
    zb = -MB_T - 22
    g = 'case'
    box((W, D, 3), (0, yb, zb), C['case_dark'], group=g, name='Enclosure', metal=.6)
    for s in (-1, 1):
        box((3, D, H), (s*W/2, yb, zb + H/2), C['case'], group=g, metal=.6, opacity=.96)
        for k in range(9): box((1.2, D*0.6, 3), (s*(W/2 + 1.6), yb, zb + 30 + k*9), '#2a2d31', group=g)
    box((W, 3, H), (0, yb + D/2, zb + H/2), C['case'], group=g, metal=.6)
    for k in range(6): box((W*0.7, 1.2, 3), (0, yb + D/2 + 1.6, zb + 30 + k*12), '#2a2d31', group=g)
    yf = yb - D/2
    box((W, 3, H*0.18), (0, yf, zb + H - H*0.09), C['case'], group=g, metal=.6)                 # front panel frame
    box((W, 3, 18), (0, yf, zb + 9), C['case'], group=g, metal=.6)
    for s in (-1, 1): box((W/2 - FAN - 6, 3, H), (s*(W/2 - (W/2 - FAN - 6)/2), yf, zb + H/2), C['case'], group=g, metal=.6)
    box((W, D, 3), (0, yb, zb + H), C['glass'], group='lid', opacity=.18, name='Smoked lid', metal=.2)
    return dict(W=W, D=D, H=H)

def lines():
    ys = np.linspace(-CARD_W/2 + 3.35, CARD_W/2 - 3.35, 64)
    out = {}
    for name, x in (('inner', X_IN), ('outer', X_OUT)):
        d = np.hypot(x - 20, np.clip(np.abs(ys) - 4, 0, None)); out[name] = (float(d.min()), float(d.max()))
    return out

def glb(path):
    import trimesh
    T = np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]], float)
    meshes = {}
    for p in parts:
        sx, sy, sz = p['size']
        if p['kind'] == 'cyl':
            m = trimesh.creation.cylinder(radius=sx/2, height=sy, sections=28)
            m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2, [1, 0, 0]))      # axis along model Y
        elif p['kind'] == 'ring':
            m = trimesh.creation.annulus(r_min=sx/2 - sy, r_max=sx/2, height=sz, sections=48)
            m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2, [1, 0, 0]))
        else:
            m = trimesh.creation.box(extents=(sx, sy, sz))
        if p['rot']:
            ax = {'x': [1, 0, 0], 'y': [0, 1, 0], 'z': [0, 0, 1]}[p['rot'][0]]
            m.apply_transform(trimesh.transformations.rotation_matrix(p['rot'][1], ax))
        m.apply_translation(p['centre'])
        key = (p['colour'], round(p['opacity'], 2), p['group'], p['metal'])
        meshes.setdefault(key, []).append(m)
    from trimesh.visual.material import PBRMaterial
    lin = lambda c: c/12.92 if c <= 0.04045 else ((c + 0.055)/1.055)**2.4      # glTF colour factors are linear
    scene = trimesh.Scene()
    for (colour, op, group, metal), ms in meshes.items():
        m = trimesh.util.concatenate(ms)
        rgb = [lin(int(colour[i:i+2], 16)/255) for i in (1, 3, 5)]
        mat = PBRMaterial(name=f'{group}-{colour}', baseColorFactor=rgb + [op], metallicFactor=metal, roughnessFactor=0.35 if metal > 0.5 else 0.7,
                          alphaMode='BLEND' if op < 1 else 'OPAQUE', doubleSided=op < 1)
        m.visual = trimesh.visual.TextureVisuals(material=mat)
        m.apply_transform(T); m.apply_scale(0.001)
        scene.add_geometry(m, node_name=f'{group or "part"} {colour}', geom_name=f'{group}-{colour}-{op}-{metal}')
    for g in scene.geometry.values():
        g.unmerge_vertices()   # hard edges: every face gets its own vertices and a flat normal
    open(path, 'wb').write(scene.export(file_type='glb', include_normals=True))

if __name__ == '__main__':
    out = sys.argv[1]
    case = build()
    glb(out + '.glb')
    info = dict(parts=parts, lines=lines(), case=case,
                params=dict(X_IN=X_IN, X_OUT=X_OUT, X_AUX=X_AUX, PITCH=PITCH, MB=[MB_X, MB_Y], GAP_BETWEEN_INNER=2*X_IN - SLOT_W, FAN_Y=FAN_Y))
    json.dump(info, open(out + '.json', 'w'), ensure_ascii=False)
    print(len(parts), 'parts', json.dumps(info['params']), json.dumps(info['lines']), json.dumps(case))
