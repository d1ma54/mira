"""MIRA two-row layout concept: one source of dimensions for the GLB (NOVA) and the HTML viewer (repo).
All sizes in mm. X across the rows, Y along the slots (airflow direction), Z up from the mainboard top.
Values marked APPROX are estimates, not drawings."""
import json, sys, numpy as np, trimesh

CARD_W, CARD_H, CARD_T = 133.35, 90.0, 1.4          # spec 2.5, Слот_AFE.md
SLOT_L, SLOT_W, SLOT_H = 146.0, 7.5, 9.0            # APPROX DDR4-288 body with latches
SEAT = 3.0                                          # card bottom above board when seated (APPROX)
PITCH = 18.0                                        # slot pitch for airflow (estimate 15–20 mm)
XB = 60.0                                           # Crossbar board envelope, spec 8.4
GAP = 5.0                                           # clearance Crossbar edge to inner slot body
X_IN = XB/2 + GAP + SLOT_W/2                        # inner AFE slot centre
X_OUT = X_IN + PITCH
X_AUX = X_OUT + 22.0                                # Power (+X) and Forming (−X) cards
AUX_W, AUX_H = 110.0, 70.0                          # APPROX outline of Power / Forming cards
MB_X, MB_Y, MB_T = 2*(X_AUX+12), SLOT_L+20, 1.6
FAN, FAN_T = 80.0, 25.0

parts = []  # (name, kind, size(x,y,z), centre(x,y,z), colour, opacity, note)
def box(name, size, centre, colour, opacity=1.0, note='', kind='box'):
    parts.append(dict(name=name, kind=kind, size=[float(v) for v in size], centre=[float(v) for v in centre], colour=colour, opacity=opacity, note=note))

box('Mainboard', (MB_X, MB_Y, MB_T), (0, 0, -MB_T/2), '#1f5a3a', note=f'{MB_X:.0f} × {MB_Y:.0f} mm (estimate)')
for side in (-1, 1):
    for i, x in enumerate((X_IN, X_OUT)):
        n = f"AFE {'L' if side < 0 else 'R'}{i+1}"
        box(f'Slot {n}', (SLOT_W, SLOT_L, SLOT_H), (side*x, 0, SLOT_H/2), '#1b1b1f', note='DDR4-288 slot, APPROX body')
        box(n, (CARD_T, CARD_W, CARD_H), (side*x, 0, SEAT + CARD_H/2), '#2f7d4f', note='AFE card 133.35 × 90 × 1.4 mm')
        box(f'{n} edge', (CARD_T+0.2, CARD_W, 6), (side*x, 0, SEAT + 3), '#c9a227', note='gold card edge')
box('Slot Power', (SLOT_W, AUX_W+10, SLOT_H*0.8), (X_AUX, 0, SLOT_H*0.4), '#1b1b1f')
box('Power card', (CARD_T, AUX_W, AUX_H), (X_AUX, 0, SEAT + AUX_H/2), '#7a5a1f', note='Power card, APPROX outline')
box('Slot Forming', (SLOT_W, AUX_W+10, SLOT_H*0.8), (-X_AUX, 0, SLOT_H*0.4), '#1b1b1f')
box('Forming card', (CARD_T, AUX_W, AUX_H), (-X_AUX, 0, SEAT + AUX_H/2), '#8a3a3a', note='Forming card, APPROX outline')
# Crossbar board on a mezzanine connector, reference socket on top
box('Crossbar connector', (40, 8, 8), (0, 0, 4), '#2a2a30', note='board-to-board connector, APPROX')
box('Crossbar board', (XB, XB, 1.6), (0, 0, 8.8), '#2a4f8a', note='swappable, ≤ 60 × 60 mm (spec 8.4)')
box('Socket (reference)', (40, 50, 12), (0, 0, 9.6 + 6), '#d4a843', opacity=0.9, note='ICS-CQFP64 sizing reference only')
box('Socket shield (option)', (XB+4, XB+4, 34), (0, 0, 9.6 + 17), '#9fc7ff', opacity=0.18, note='calm air over the crossbar, to check in thermal model 7.5')
# Zynq module under the socket
box('Zynq module', (60, 60, 1.6), (0, 0, -MB_T - 9), '#3b3b46', note='under the socket, ≈ 60 × 60 mm (spec 2.3)')
box('Zynq connector', (40, 8, 7), (0, 0, -MB_T - 4.5), '#2a2a30')
# Fans at the −Y end, blowing along +Y through the gaps between cards
for x in (-FAN/2 - 2, FAN/2 + 2):
    box('Fan 80 mm', (FAN, FAN_T, FAN), (x, -MB_Y/2 - FAN_T/2 - 4, SEAT + FAN/2 + 4), '#3a3d44', note='80 × 80 × 25 mm, blowing +Y', kind='fan')

def lines():
    """Straight-line mainboard path from a slot contact to the Crossbar connector edge (estimate)."""
    ys = np.linspace(-CARD_W/2 + 3.35, CARD_W/2 - 3.35, 64)
    out = {}
    for name, x in (('inner', X_IN), ('outer', X_OUT)):
        d = np.hypot(x - 20, np.clip(np.abs(ys) - 4, 0, None))
        out[name] = (float(d.min()), float(d.max()))
    return out

def glb(path):
    scene = trimesh.Scene()
    for p in parts:
        if p['kind'] == 'fan':
            sx, sy, sz = p['size']; b = 6.0
            bars = [((sx, sy, b), (0, 0, sz/2 - b/2)), ((sx, sy, b), (0, 0, -sz/2 + b/2)), ((b, sy, sz), (sx/2 - b/2, 0, 0)), ((b, sy, sz), (-sx/2 + b/2, 0, 0))]
            ms = []
            for ext, c in bars:
                q = trimesh.creation.box(extents=ext); q.apply_translation(c); ms.append(q)
            rotor = trimesh.creation.cylinder(radius=sx*0.40, height=sy*0.5, sections=40)
            rotor.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [1, 0, 0])); ms.append(rotor)
            m = trimesh.util.concatenate(ms)
        else:
            m = trimesh.creation.box(extents=p['size'])
        m.apply_translation(p['centre'])
        rgba = [int(p['colour'][i:i+2], 16) for i in (1, 3, 5)] + [int(255*p['opacity'])]
        m.visual = trimesh.visual.ColorVisuals(m, face_colors=np.tile(rgba, (len(m.faces), 1)))
        # glTF is Y-up: map (x, y, z) mm → (x, z, −y) and metres
        m.apply_transform(np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]], float))
        m.apply_scale(0.001)
        scene.add_geometry(m, node_name=p['name'], geom_name=p['name'])
    scene.export(path)

if __name__ == '__main__':
    out = sys.argv[1]
    glb(out + '.glb')
    info = dict(parts=parts, lines=lines(), params=dict(X_IN=X_IN, X_OUT=X_OUT, X_AUX=X_AUX, PITCH=PITCH, MB=[MB_X, MB_Y], GAP_BETWEEN_INNER=2*X_IN - SLOT_W))
    json.dump(info, open(out + '.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(info['params']), json.dumps(info['lines']))
