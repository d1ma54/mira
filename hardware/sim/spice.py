"""Run an ngspice deck in batch mode and collect named results.

Inside .control, write results as:  echo RESULT <name> $&<vector>
"""
import re
import subprocess

from kicad2spice import BUILD

PSA = "set ngbehavior=psa\n"     # PSpice compatibility for the TI models


def run(name, deck, timeout=1800):
    BUILD.mkdir(exist_ok=True)
    init = BUILD / ".spiceinit"
    if not init.exists() or init.read_text() != PSA:      # parallel runs must not see a half-written file
        tmp = BUILD / f".spiceinit.{name}"
        tmp.write_text(PSA)
        tmp.replace(init)
    cir = BUILD / f"{name}.cir"
    cir.write_text(deck)
    p = subprocess.run(["ngspice", "-b", str(cir)], cwd=BUILD, capture_output=True, text=True, errors="replace", timeout=timeout)
    out = p.stdout + p.stderr
    (BUILD / f"{name}.log").write_text(out)
    res = {m[1]: float(m[2]) for m in re.finditer(r"^RESULT (\S+) ([-+0-9.eE]+)", out, re.M)}
    if not res:
        raise RuntimeError(f"{name}: no results, see {BUILD / (name + '.log')}")
    return res
