"""Run every simulation check and write report.md.

    python3 hardware/sim/run.py            # all quick checks
    python3 hardware/sim/run.py --slow     # also the long ones (5 nA range, ~minutes)
    python3 hardware/sim/run.py afe_diffamp   # only the checks whose file name contains the word

Exit code 1 if any check fails.
"""
import datetime
import importlib.util
import inspect
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE / "report.md"
sys.path[:0] = [str(HERE), str(HERE / "checks")]


def main(argv):
    slow = "--slow" in argv
    words = [a for a in argv if not a.startswith("--")]
    files = sorted(p for p in (HERE / "checks").glob("*.py") if not words or any(w in p.stem for w in words))
    results = []
    for f in files:
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        t = time.time()
        try:
            kw = {"slow": slow} if "slow" in inspect.signature(mod.run).parameters else {}
            r = mod.run(**kw)
        except Exception:
            r = {"name": f.stem, "passed": False, "limit": "", "rows": [("Ошибка расчёта", traceback.format_exc(limit=2).strip().splitlines()[-1], "")]}
        r["file"], r["seconds"] = f.name, time.time() - t
        results.append(r)
        print(f"{'OK  ' if r['passed'] else 'FAIL'} {r['name']} ({r['seconds']:.0f} s)", flush=True)
    write_report(results)
    return 0 if all(r["passed"] for r in results) else 1


def old_sections():
    """Sections of the last report by check file: {file: (table row, body)}."""
    if not REPORT.exists():
        return {}
    text = REPORT.read_text()
    head, *parts = re.split(r"^## ", text, flags=re.M)
    rows = {m[1]: m[0] for m in re.finditer(r"^\| (.+?) \| (?:прошла|\*\*не прошла\*\*) \|.*$", head, re.M)}
    legacy = re.search(r"`run.py` ([\d.]+), коммит `(\w*)`", head)       # reports before 0.4.0 had one date for all
    out = {}
    for s in parts:
        name, f = s.split("\n", 1)[0].strip(), re.search(r"Файл `checks/([^`]+)`", s)
        if f and name in rows:
            row = rows[name]
            if legacy:
                row += f" {legacy[1]}, `{legacy[2]}` |"
            out[f[1]] = (row, "## " + s.strip())
    return out


def write_report(results):
    """Update the sections of the checks that ran and keep the others with their own date."""
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    sec = {f: v for f, v in old_sections().items() if (HERE / "checks" / f).exists()}
    for r in results:
        body = [f"## {r['name']}", "", f"Файл `checks/{r['file']}`. Норма: {r['limit']}.", "", "| | Значение | Примечание |", "|---|---|---|"]
        body += [f"| {a} | {b} | {c} |" for a, b, c in r["rows"]]
        sec[r["file"]] = (f"| {r['name']} | {'прошла' if r['passed'] else '**не прошла**'} | {r['seconds']:.0f} с | {datetime.date.today():%d.%m.%Y}, `{rev}` |", "\n".join(body))
    L = ["# Отчёт моделирования", "", "Формирует `run.py`, ngspice 42. Запуск части проверок обновляет только их разделы; дата и коммит — у каждой проверки свои.", "",
         "| Проверка | Итог | Время | Рассчитано |", "|---|---|---|---|"]
    L += [sec[f][0] for f in sorted(sec)]
    for f in sorted(sec):
        L += ["", sec[f][1]]
    REPORT.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
