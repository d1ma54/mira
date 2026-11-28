"""Place parts mirror-symmetric about the centre of an IC, on the same side.

Select the IC, the parts already placed on one side, and the parts to be placed
(plus, optionally, the tracks and vias of the placed side).  The IC is the
selected footprint with the most pads; a selected vertical graphic line can be
used as the axis instead.  A dialog asks which part goes to the mirror image of
which: "C903>C902 C922>C901".

Copper of the placed side is copied to the mirrored side, nets are taken from
the pad pairs, and vias get the net of the pad they mirror.
"""

from __future__ import annotations

import re
import shutil
import subprocess

from mira_common import (
    UserError,
    axis_from_segments,
    check_mirrored,
    mirror_copper,
    mm,
    pads_by_number,
    place_mirrored,
    ref_of,
    run,
    split_selection,
)

TITLE = "MIRA: зеркально относительно микросхемы"


def ask_pairs(placed_hint: str) -> str:
    if not shutil.which("zenity"):
        raise UserError("Нужен zenity для диалога (sudo apt install zenity).")
    r = subprocess.run(
        ["zenity", "--entry", f"--title={TITLE}",
         "--text=Пары «откуда>куда» через пробел, например C903>C902 C922>C901\n"
         f"Выделены: {placed_hint}",
         "--width=520"],
        capture_output=True, text=True, check=False)
    if r.returncode != 0:
        raise UserError("Отменено.")
    return r.stdout.strip()


def main(board):
    sel = split_selection(board)
    fps = sel["fp"]
    axis = axis_from_segments(sel["segment"])
    ic = None
    if axis is None:
        if not fps:
            raise UserError("Выдели микросхему и детали.")
        ic = max(fps, key=lambda f: len(f.definition.pads))
        axis = ic.position.x
    by_ref = {ref_of(f): f for f in fps}
    rest = sorted((r for r in by_ref if ic is None or r != ref_of(ic)),
                  key=lambda r: by_ref[r].position.x)
    text = ask_pairs(" ".join(rest))
    pairs = []
    for tok in text.split():
        m = re.fullmatch(r"([A-Za-z]+\d+)>([A-Za-z]+\d+)", tok)
        if not m:
            raise UserError(f"Не понял пару «{tok}». Нужно так: C903>C902")
        a, b = m.group(1).upper(), m.group(2).upper()
        if a not in by_ref or b not in by_ref:
            raise UserError(f"{a} и {b} должны быть в выделении.")
        pairs.append((by_ref[a], by_ref[b]))
    if not pairs:
        raise UserError("Пар нет.")

    netmap = {}
    for src, dst in pairs:
        dp = pads_by_number(dst)
        for num, pads in pads_by_number(src).items():
            if num in dp:
                netmap.setdefault(pads[0].net.name, dp[num][0].net.name)

    commit = board.begin_commit()
    try:
        errors = [e for e in (place_mirrored(board, s, d, axis, flip_side=False) for s, d in pairs) if e]
        created, notes = mirror_copper(board, sel["track"], sel["arc"], sel["via"], axis,
                                       lambda n: netmap.get(n, n), flip_side=False)
        board.push_commit(commit, "MIRA: зеркально относительно микросхемы")
    except Exception:
        board.drop_commit(commit)
        raise
    errors += check_mirrored(board, pairs, axis)
    lines = [f"Ось x = {mm(axis)} мм" + (f" (центр {ref_of(ic)})." if ic else "."),
             f"Деталей поставлено: {len(pairs)}.",
             f"Создано дорожек и отверстий: {len(created)}."] + notes + errors
    lines.append("Отменить всё: Ctrl+Z.")
    return "\n".join(lines)


if __name__ == "__main__":
    run(TITLE, main)
