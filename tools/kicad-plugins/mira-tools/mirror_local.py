"""Snap parts to exact mirror symmetry about the centre of an IC (same side).

Usage: place the parts of the second side roughly by eye, select the IC and the
parts of both sides (optionally the tracks and vias of the finished side), run
the action.  Nothing to type:

- the IC is the selected footprint with the most pads (a selected vertical
  graphic line can be the axis instead);
- the finished side ("pattern") is the one whose parts have more tracks
  attached; the dialog only asks when both sides are equal;
- every part of the other side is paired with the pattern part whose mirror
  image is nearest to it, and snapped exactly onto that mirror image;
- tracks and vias of the pattern side in the selection are mirrored too, with
  nets taken from the pad pairs.
"""

from __future__ import annotations

import shutil
import subprocess

from mira_common import (
    UserError,
    axis_from_segments,
    check_mirrored,
    mirror_copper,
    mirror_x,
    mm,
    pads_by_number,
    place_mirrored,
    ref_of,
    run,
    same_point,
    split_selection,
)

TITLE = "MIRA: зеркально относительно микросхемы"
ON_AXIS_NM = 300_000     # parts closer than this to the axis are not paired


def ask_side() -> str:
    if not shutil.which("zenity"):
        raise UserError("Не понял, какая сторона образец: у обеих сторон одинаково дорожек.")
    r = subprocess.run(
        ["zenity", "--question", f"--title={TITLE}",
         "--text=Какая сторона уже расставлена и служит образцом?",
         "--ok-label=Левая", "--cancel-label=Правая"],
        check=False)
    return "L" if r.returncode == 0 else "R"


def tracks_attached(fp, tracks) -> int:
    pts = [p.position for p in fp.definition.pads]
    n = 0
    for t in tracks:
        for e in (t.start, t.end):
            if any(same_point(e, p, 150_000) for p in pts):
                n += 1
                break
    return n


def main(board):
    sel = split_selection(board)
    fps = sel["fp"]
    axis = axis_from_segments(sel["segment"])
    ic = None
    if axis is None:
        if len(fps) < 3:
            raise UserError("Выдели микросхему и детали с обеих сторон от неё.")
        ic = max(fps, key=lambda f: len(f.definition.pads))
        axis = ic.position.x
    parts = [f for f in fps if f is not ic and abs(f.position.x - axis) > ON_AXIS_NM]
    left = [f for f in parts if f.position.x < axis]
    right = [f for f in parts if f.position.x > axis]
    if not left or not right:
        raise UserError("Нужны детали с обеих сторон: образец и те, что надо поставить "
                        "(их достаточно бросить примерно на свои места).")

    tracks = list(board.get_tracks())
    tl = sum(tracks_attached(f, tracks) for f in left)
    tr = sum(tracks_attached(f, tracks) for f in right)
    side = "L" if tl > tr else "R" if tr > tl else ask_side()
    pattern, movers = (left, right) if side == "L" else (right, left)

    # greedy global nearest assignment: mover <-> mirror image of a pattern part
    cand = []
    for m in movers:
        for p in pattern:
            q = mirror_x(p.position, axis)
            d = (q.x - m.position.x) ** 2 + (q.y - m.position.y) ** 2
            cand.append((d, id(m), id(p), m, p))
    cand.sort(key=lambda c: c[0])
    used_m, used_p, pairs = set(), set(), []
    for _, im, ip, m, p in cand:
        if im in used_m or ip in used_p:
            continue
        used_m.add(im)
        used_p.add(ip)
        pairs.append((p, m))
    spare = [ref_of(m) for m in movers if id(m) not in used_m]

    netmap = {}
    for src, dst in pairs:
        dp = pads_by_number(dst)
        for num, pads in pads_by_number(src).items():
            if num in dp:
                netmap.setdefault(pads[0].net.name, dp[num][0].net.name)

    # copper: only the pattern side of the axis
    on_pattern = (lambda x: x < axis) if side == "L" else (lambda x: x > axis)
    trk = [t for t in sel["track"] if on_pattern((t.start.x + t.end.x) // 2)]
    arc = [t for t in sel["arc"] if on_pattern((t.start.x + t.end.x) // 2)]
    via = [v for v in sel["via"] if on_pattern(v.position.x)]

    commit = board.begin_commit()
    try:
        errors = [e for e in (place_mirrored(board, s, d, axis, flip_side=False) for s, d in pairs) if e]
        created, notes = mirror_copper(board, trk, arc, via, axis,
                                       lambda n: netmap.get(n, n), flip_side=False)
        board.push_commit(commit, "MIRA: зеркально относительно микросхемы")
    except Exception:
        board.drop_commit(commit)
        raise
    errors += check_mirrored(board, pairs, axis)

    lines = [f"Ось x = {mm(axis)} мм" + (f" (центр {ref_of(ic)})." if ic else "."),
             f"Образец — {'левая' if side == 'L' else 'правая'} сторона.",
             "Пары: " + ", ".join(f"{ref_of(s)}→{ref_of(d)}" for s, d in pairs),
             f"Создано дорожек и отверстий: {len(created)}."] + notes + errors
    if spare:
        lines.append("Без пары (на стороне образца меньше деталей): " + ", ".join(spare))
    lines.append("Если пара не та — Ctrl+Z, подвинь деталь ближе к нужному месту и повтори.")
    return "\n".join(lines)


if __name__ == "__main__":
    run(TITLE, main)
