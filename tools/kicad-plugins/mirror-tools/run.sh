#!/bin/sh
# Launcher for the mirror-tools plugin actions.
# KiCad AppImages pass their own PYTHONHOME/PYTHONPATH/LD_LIBRARY_PATH to
# plugins, which breaks any system Python, so clear them and use our own venv.
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP LD_LIBRARY_PATH LD_PRELOAD
DIR=$(cd "$(dirname "$0")" && pwd)
VENV="${XDG_CACHE_HOME:-$HOME/.cache}/kicad-mirror-tools/venv"
PY=/usr/bin/python3
[ -x "$PY" ] || PY=$(command -v python3)
if ! "$VENV/bin/python" -c 'import kipy, gi' >/dev/null 2>&1; then
    rm -rf "$VENV"
    if ! "$PY" -m venv --system-site-packages "$VENV" >/dev/null 2>&1 || \
       ! "$VENV/bin/python" -m pip install -q -r "$DIR/requirements.txt" >"$VENV.log" 2>&1; then
        msg="Mirror tools: не удалось подготовить Python для плагина. Журнал: $VENV.log"
        command -v zenity >/dev/null && zenity --error --no-wrap --text="$msg"
        echo "$msg" >&2
        exit 1
    fi
fi
exec "$VENV/bin/python" "$DIR/$1"
