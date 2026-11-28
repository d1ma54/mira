"""Shared helpers for the mirror-tools KiCad IPC plugin.

Board conventions (see docs/ТЗ.md and hardware/AFE/CHANGELOG.md):
- AFE channel N has references on page (N + 7) * 100: CH0 -> 7xx, CH8 -> 15xx.
- Channels 0..7 sit on side B, channels 8..15 on side F, stacked in pairs
  (CHk with CHk+8) and mirrored about the cell axis. The twin of a reference
  is therefore +800 or -800.
- Cell boundaries are rectangles on Cmts.User; the cell axis is the rectangle's
  vertical centre line.
"""

from __future__ import annotations

import datetime
import os
import re
import shutil
import subprocess
import traceback

from kipy import KiCad
from kipy.board_types import (
    ArcTrack,
    BoardRectangle,
    BoardSegment,
    FootprintInstance,
    Track,
    Via,
)
from kipy.geometry import Angle, Vector2
from kipy.proto.board.board_types_pb2 import BoardLayer

TWIN_OFFSET = 800          # CHk <-> CHk+8
FIRST_PAGE, LAST_PAGE = 7, 22  # channel pages 7xx .. 22xx
TOL_NM = 5_000             # 5 µm: "same point"

LOG = os.path.join(os.path.expanduser("~"), ".cache", "kicad-mirror-tools.log")


# ---------------------------------------------------------------- messages

def log(msg: str):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def show(title: str, text: str, error: bool = False):
    """Shows a message box (zenity), falls back to a desktop notification."""
    log(f"{title}: {text}")
    if shutil.which("zenity"):
        subprocess.run(
            ["zenity", "--error" if error else "--info", "--no-wrap",
             f"--title={title}", f"--text={text}"],
            check=False,
        )
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", title, text], check=False)


def run(title: str, fn):
    """Runs fn(board) and reports the result or the exception."""
    try:
        board = KiCad().get_board()
        text = fn(board)
        if text:
            show(title, text)
    except UserError as e:
        show(title, str(e), error=True)
    except Exception:  # noqa: BLE001 - report everything to the user
        tb = traceback.format_exc()
        log(tb)
        show(title, "Ошибка в плагине, подробности в\n" + LOG + "\n\n" + tb[-1500:], error=True)


class UserError(Exception):
    pass


# ---------------------------------------------------------------- geometry

def mirror_x(p: Vector2, axis_nm: int) -> Vector2:
    return Vector2.from_xy(2 * axis_nm - p.x, p.y)


def same_point(a: Vector2, b: Vector2, tol: int = TOL_NM) -> bool:
    return abs(a.x - b.x) <= tol and abs(a.y - b.y) <= tol


def other_side(layer):
    return BoardLayer.BL_B_Cu if layer == BoardLayer.BL_F_Cu else BoardLayer.BL_F_Cu


def mm(nm: int) -> str:
    return f"{nm / 1e6:.3f}"


# ---------------------------------------------------------------- references

def ref_of(fp: FootprintInstance) -> str:
    return fp.reference_field.text.value


def twin_ref(ref: str) -> str | None:
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not m:
        return None
    num = int(m.group(2))
    page = num // 100
    if FIRST_PAGE <= page < FIRST_PAGE + 8:
        return f"{m.group(1)}{num + TWIN_OFFSET}"
    if FIRST_PAGE + 8 <= page <= LAST_PAGE:
        return f"{m.group(1)}{num - TWIN_OFFSET}"
    return None


# ---------------------------------------------------------------- selection

def split_selection(board):
    sel = board.get_selection()
    out = {"fp": [], "track": [], "arc": [], "via": [], "segment": [], "other": []}
    for it in sel:
        if isinstance(it, FootprintInstance):
            out["fp"].append(it)
        elif isinstance(it, ArcTrack):
            out["arc"].append(it)
        elif isinstance(it, Track):
            out["track"].append(it)
        elif isinstance(it, Via):
            out["via"].append(it)
        elif isinstance(it, BoardSegment):
            out["segment"].append(it)
        else:
            out["other"].append(it)
    return out


def axis_from_segments(segments) -> int | None:
    """A selected vertical graphic line defines the mirror axis."""
    for s in segments:
        if abs(s.start.x - s.end.x) <= TOL_NM and abs(s.start.y - s.end.y) > TOL_NM:
            return (s.start.x + s.end.x) // 2
    return None


def cell_axis(board, point: Vector2) -> int | None:
    """Centre line of the Cmts.User rectangle that contains the point."""
    best = None
    for s in board.get_shapes():
        if not isinstance(s, BoardRectangle) or s.layer != BoardLayer.BL_Cmts_User:
            continue
        x0, x1 = sorted((s.top_left.x, s.bottom_right.x))
        y0, y1 = sorted((s.top_left.y, s.bottom_right.y))
        if x0 <= point.x <= x1 and y0 <= point.y <= y1:
            area = (x1 - x0) * (y1 - y0)
            if best is None or area < best[0]:
                best = (area, (x0 + x1) // 2)
    return best[1] if best else None


def centroid(items) -> Vector2:
    xs = [i.position.x for i in items]
    ys = [i.position.y for i in items]
    return Vector2.from_xy(sum(xs) // len(xs), sum(ys) // len(ys))


# ---------------------------------------------------------------- footprints

def pads_by_number(fp: FootprintInstance) -> dict:
    out = {}
    for p in fp.definition.pads:
        out.setdefault(p.number, []).append(p)
    return out


def refetch(board, item):
    return board.get_items_by_id([item.id])[0]


def norm_deg(a: float) -> float:
    a = (a + 180.0) % 360.0 - 180.0
    return 180.0 if a == -180.0 else a


def place_mirrored(board, src: FootprintInstance, dst: FootprintInstance, axis: int,
                   flip_side: bool) -> str | None:
    """Puts dst at the mirror image of src.  flip_side: dst goes to the other
    copper side (twin channel); otherwise it stays on src's side.

    Mirroring about a vertical axis maps orientation a to 180 - a, on the same
    side and across sides alike (checked against hand-placed CH1/CH9, CH2/CH10).
    Inside a commit KiCad returns the old state on reads, so the result is
    checked afterwards with check_mirrored().  Returns an error text or None."""
    want_layer = other_side(src.layer) if flip_side else src.layer
    if dst.layer != want_layer:
        try:
            board.flip_items([dst])   # updates dst.proto in place
        except Exception as e:  # noqa: BLE001
            return (f"{ref_of(dst)}: этот KiCad не умеет переворачивать детали через API "
                    "(нужен 10.0.6+). Переверни её вручную (F) и запусти ещё раз.")
        # kipy caches the footprint children when the wrapper is built; rebuild
        # it from the flipped proto, or the stale pads would be written back
        dst = FootprintInstance(proto=dst.proto)
    dst.position = mirror_x(src.position, axis)
    dst.orientation = Angle.from_degrees(norm_deg(180.0 - src.orientation.degrees))
    board.update_items([dst])
    return None


def check_mirrored(board, pairs, axis: int) -> list[str]:
    """After the commit: every pad of dst must sit on the mirror image of the
    same-numbered pad of src."""
    import time
    for _ in range(20):          # KiCad applies a pushed commit asynchronously
        bad = _check_once(board, pairs, axis)
        if not bad:
            return []
        time.sleep(0.1)
    return bad


def _check_once(board, pairs, axis: int) -> list[str]:
    bad = []
    for src, dst in pairs:
        s = refetch(board, src)
        d = refetch(board, dst)
        got = pads_by_number(d)
        ok = True
        for num, pads in pads_by_number(s).items():
            have = [p.position for p in got.get(num, [])]
            want = [mirror_x(p.position, axis) for p in pads]
            if len(have) != len(want) or not all(
                    any(same_point(w, h, 20_000) for h in have) for w in want):
                ok = False
                break
        if not ok:
            bad.append(f"{ref_of(d)}: пады не совпали с зеркалом {ref_of(s)}, проверь поворот вручную")
    return bad


# ---------------------------------------------------------------- copper

def mirror_copper(board, tracks, arcs, vias, axis, net_for, flip_side: bool, item_net=None):
    """axis: x of a vertical mirror axis in nm, or a function point -> mirrored point."""
    """Creates mirrored copies of copper items.  net_for(net_name) -> net name
    for the copy.  Returns (created_items, report_lines)."""
    M = axis if callable(axis) else (lambda p: mirror_x(p, axis))
    nets = {n.name: n for n in board.get_nets()}
    existing_vias = list(board.get_vias())
    existing_tracks = list(board.get_tracks())
    new, notes = [], []
    shared = 0

    def net_obj(name):
        n = nets.get(name)
        if n is None:
            notes.append(f"цепи {name} нет на плате, элемент пропущен")
        return n

    def layer_for(layer):
        if layer in (BoardLayer.BL_F_Cu, BoardLayer.BL_B_Cu):
            return other_side(layer) if flip_side else layer
        return None

    def dup_track(layer, net, a, b):
        for t in existing_tracks:
            if t.layer == layer and t.net.name == net and (
                    (same_point(t.start, a) and same_point(t.end, b)) or
                    (same_point(t.start, b) and same_point(t.end, a))):
                return True
        return False

    skipped_inner = 0
    for t in tracks + arcs:
        lay = layer_for(t.layer)
        if lay is None:
            skipped_inner += 1
            continue
        name = item_net[t.id.value] if item_net is not None else net_for(t.net.name)
        if name is None:
            continue
        n = net_obj(name)
        if n is None:
            continue
        a, b = M(t.start), M(t.end)
        if dup_track(lay, name, a, b):
            continue
        c = ArcTrack() if isinstance(t, ArcTrack) else Track()
        c.start, c.end = a, b
        if isinstance(t, ArcTrack):
            c.mid = M(t.mid)
        c.width = t.width
        c.layer = lay
        c.net = n
        new.append(c)
    if skipped_inner:
        notes.append(f"дорожек на внутренних слоях пропущено: {skipped_inner}")

    for v in vias:
        p = M(v.position)
        name = item_net[v.id.value] if item_net is not None else net_for(v.net.name)
        if name is None:
            continue
        hit = [e for e in existing_vias if same_point(e.position, p, 20_000)]
        if hit:
            if hit[0].net.name == name:
                shared += 1
            else:
                notes.append(f"на месте зеркального отверстия ({mm(p.x)}; {mm(p.y)}) "
                             f"уже стоит {hit[0].net.name}, а нужно {name}")
            continue
        n = net_obj(name)
        if n is None:
            continue
        c = Via(proto=v.proto)
        c.proto.ClearField("id")
        c.position = p
        c.net = n
        new.append(c)

    created = board.create_items(new) if new else []
    if shared:
        notes.append(f"общих отверстий (уже на месте): {shared}")
    return created, notes


# ---------------------------------------------------------------- copper nets

def _ends(item):
    if isinstance(item, Via):
        return [item.position]
    return [item.start, item.end]


def copper_nets(board, copper, pairs) -> tuple[dict, list]:
    """Target net for every copper item, decided per connected group.

    Copper items that touch each other (same net, common end point or via) form
    a group.  The group takes the net of the target pad that mirrors a source
    pad it touches; this handles cases like GND near one capacitor mirroring to
    +3.3VA near its partner.  Groups that touch no paired pad, or touch pads of
    different target nets, are left out.  Returns ({item id: net}, notes)."""
    pad_target = []   # (source pad position, half size, target net)
    for src, dst in pairs:
        dst = refetch(board, dst)
        dp = pads_by_number(dst)
        for num, pads in pads_by_number(src).items():
            if num in dp:
                for p in pads:
                    pad_target.append((p.position, 300_000, dp[num][0].net.name))
    n = len(copper)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ends = [_ends(c) for c in copper]
    for i in range(n):
        for j in range(i + 1, n):
            if copper[i].net.name != copper[j].net.name:
                continue
            if any(same_point(a, b) for a in ends[i] for b in ends[j]):
                parent[find(i)] = find(j)
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out, skipped = {}, []
    for members in groups.values():
        nets = set()
        for i in members:
            for e in ends[i]:
                for pos, tol, net in pad_target:
                    if same_point(e, pos, tol):
                        nets.add(net)
        if len(nets) == 1:
            net = nets.pop()
            for i in members:
                out[copper[i].id.value] = net
        else:
            skipped.append(copper[members[0]].net.name +
                           (" (не подходит к падам пар)" if not nets else " (подходит к разным цепям)"))
    return out, sorted(set(skipped))
