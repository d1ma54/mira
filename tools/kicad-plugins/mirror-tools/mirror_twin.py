"""Mirror the selected part of a channel onto its twin channel on the other side.

Select footprints (and optionally their tracks, arcs and vias) of one channel,
for example CH2 on side B, and run the action.  The twin channel's footprints
(CH10: references +800) are flipped to the other side and placed at the mirror
image about the cell axis, the copper is copied with the twin's nets, and vias
that are already in place are reused (stacked channels share through vias).

Mirror axis: a selected vertical graphic line, otherwise the centre line of the
Cmts.User cell rectangle that contains the selection.
"""

from __future__ import annotations

import re

from mirror_common import (
    UserError,
    axis_from_segments,
    check_mirrored,
    cell_axis,
    centroid,
    mirror_copper,
    mm,
    pads_by_number,
    place_mirrored,
    ref_of,
    run,
    split_selection,
    twin_ref,
)

TITLE = "Зеркально на обратную сторону"


def channel_of(ref: str) -> int | None:
    m = re.fullmatch(r"[A-Z]+(\d+)", ref)
    return int(m.group(1)) // 100 - 7 if m else None


def main(board):
    sel = split_selection(board)
    if not sel["fp"] and not (sel["track"] or sel["arc"] or sel["via"]):
        raise UserError("Ничего не выделено. Выдели детали канала (и, если нужно, их дорожки и переходные).")

    anchor = sel["fp"] or sel["via"] or []
    axis = axis_from_segments(sel["segment"])
    if axis is None:
        if not anchor:
            raise UserError("Не могу найти ось: выдели хотя бы одну деталь или вертикальную линию оси.")
        axis = cell_axis(board, centroid(anchor))
    if axis is None:
        raise UserError("Выделение не попадает ни в одну рамку ячейки на Cmts.User. "
                        "Добавь в выделение вертикальную линию оси.")

    all_fp = {ref_of(f): f for f in board.get_footprints()}
    pairs, notes = [], []
    for src in sel["fp"]:
        r = ref_of(src)
        t = twin_ref(r)
        if t is None or t not in all_fp:
            notes.append(f"{r}: нет парной детали, пропущена")
            continue
        pairs.append((src, all_fp[t]))

    # net map from pad correspondence
    netmap: dict[str, str] = {}
    for src, dst in pairs:
        dp = pads_by_number(dst)
        for num, pads in pads_by_number(src).items():
            if num and num in dp and pads[0].net.name and dp[num][0].net.name:
                netmap.setdefault(pads[0].net.name, dp[num][0].net.name)

    chans = {channel_of(ref_of(s)) for s, _ in pairs} - {None}
    refmap = {ref_of(s): ref_of(d) for s, d in pairs}
    existing = {n.name for n in board.get_nets()}
    kept_channel_nets = set()

    def net_for(name: str) -> str:
        if name in netmap:
            return netmap[name]
        cands = []
        for c in chans:
            c2 = c + 8 if c < 8 else c - 8
            cands.append(name.replace(f"/CH{c}/", f"/CH{c2}/"))
            cands.append(re.sub(rf"(?<=\D){c}$", str(c2), name))
            cands.append(re.sub(rf"_{c}$", f"_{c2}", name))
        cands.append(re.sub(r"Net-\(([A-Z]+\d+)-",
                            lambda m: f"Net-({refmap.get(m.group(1), m.group(1))}-", name))
        for c in cands:
            if c != name and c in existing:
                return c
        if "/Channels/" in name or name.startswith("Net-("):
            kept_channel_nets.add(name)
            return None          # channel signal without a twin: do not copy
        return name

    commit = board.begin_commit()
    try:
        errors, placed = [], []
        for src, dst in pairs:
            e = place_mirrored(board, src, dst, axis, flip_side=True)
            if e:
                errors.append(e)
            else:
                placed.append((src, dst))
        created, cnotes = mirror_copper(board, sel["track"], sel["arc"], sel["via"], axis,
                                        net_for, flip_side=True)
        board.push_commit(commit, "Зеркально на обратную сторону")
    except Exception:
        board.drop_commit(commit)
        raise
    errors += check_mirrored(board, placed, axis)

    lines = [f"Ось x = {mm(axis)} мм.",
             f"Деталей поставлено: {len(placed)} из {len(sel['fp'])}.",
             f"Создано дорожек и отверстий: {len(created)}."]
    lines += notes + cnotes + errors
    if kept_channel_nets:
        lines.append("Не отражены (у цепи нет пары в парном канале): " + ", ".join(sorted(kept_channel_nets)))
    lines.append("Отменить всё: Ctrl+Z.")
    return "\n".join(lines)


if __name__ == "__main__":
    run(TITLE, main)
