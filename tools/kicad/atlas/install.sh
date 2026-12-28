#!/bin/bash
# Ставит панель «Атлас» в KiCad 10. Плагин — ссылка на эту папку, поэтому обновляется вместе с репозиторием.
set -e
here=$(cd "$(dirname "$0")" && pwd); home=${KICAD_DOCUMENTS_HOME:-$HOME/.local/share/kicad}/10.0/scripting/plugins; own=$HOME/.local/share/mira-atlas
/usr/bin/python3 -c 'import gi; gi.require_version("WebKit2", "4.1"); from gi.repository import WebKit2' 2>/dev/null || { echo "Нужны пакеты: sudo apt install python3-gi gir1.2-webkit2-4.1"; exit 1; }
[ -x "$own/venv/bin/python" ] || /usr/bin/python3 -m venv "$own/venv"
"$own/venv/bin/pip" -q install kicad-python==0.9.3
mkdir -p "$home"; link=$home/mira_atlas
[ -e "$link" ] && [ ! -L "$link" ] && { echo "$link — не ссылка, не трогаю"; exit 1; }
ln -sfn "$here" "$link"; echo "Готово: $link → $here"
