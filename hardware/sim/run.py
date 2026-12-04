"""Run every simulation check and write report.md.

    python3 hardware/sim/run.py            # all quick checks
    python3 hardware/sim/run.py --slow     # also the long ones (5 nA range, ~minutes)
    python3 hardware/sim/run.py afe_diffamp   # only the checks whose file name contains the word

Exit code 1 if any check fails.
"""
import datetime
import importlib.util
import inspect
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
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
    write_report(results, partial=bool(words))
    return 0 if all(r["passed"] for r in results) else 1


def write_report(results, partial):
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    L = ["# Отчёт моделирования", "",
         f"Сформирован `run.py` {datetime.date.today():%d.%m.%Y}, коммит `{rev}`, ngspice 42."
         + (" Запуск по части проверок." if partial else ""), "",
         "| Проверка | Итог | Время |", "|---|---|---|"]
    L += [f"| {r['name']} | {'прошла' if r['passed'] else '**не прошла**'} | {r['seconds']:.0f} с |" for r in results]
    for r in results:
        L += ["", f"## {r['name']}", "", f"Файл `checks/{r['file']}`. Норма: {r['limit']}.", "", "| | Значение | Примечание |", "|---|---|---|"]
        L += [f"| {a} | {b} | {c} |" for a, b, c in r["rows"]]
    (HERE / "report.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
