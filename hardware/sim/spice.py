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
    try:
        p = subprocess.run(["ngspice", "-b", str(cir)], cwd=BUILD, capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:                     # the solver got stuck on a switching edge: once more with Gear, as below
        if "method=gear" not in deck and ".options" in deck:
            return run(name, deck.replace(".options", ".options method=gear", 1), timeout)
        raise
    out = p.stdout + p.stderr
    (BUILD / f"{name}.log").write_text(out)
    if "simulation(s) aborted" in out:
        # a numerical failure (e.g. "timestep too small" in a vendor model) is not a result: retry once with
        # Gear integration, which damps the stiff switching edges; fail loudly if that does not help either
        if "method=gear" not in deck and ".options" in deck:
            return run(name, deck.replace(".options", ".options method=gear", 1), timeout)
        raise RuntimeError(f"{name}: simulation aborted, see {BUILD / (name + '.log')}")
    res = {m[1]: float(m[2]) for m in re.finditer(r"^RESULT (\S+) ([-+0-9.eE]+)", out, re.M)}
    if not res:
        raise RuntimeError(f"{name}: no results, see {BUILD / (name + '.log')}")
    return res
