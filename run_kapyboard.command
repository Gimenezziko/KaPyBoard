#!/bin/bash
# Finder's Terminal session may have a shorter PATH than an interactive shell.
python_on_path=$(type -P python3)
for python in "$python_on_path" \
    /opt/homebrew/bin/python3 \
    /usr/local/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
    # The macOS system shim prompts to install developer tools if they are absent.
    if [[ "$python" == /usr/bin/python3 ]] && ! /usr/bin/xcode-select -p >/dev/null 2>&1; then
        continue
    fi
    if [[ -x "$python" ]] &&
        "$python" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
        CDPATH= cd -- "$(/usr/bin/dirname "$0")/projects" || exit 1
        exec "$python" -B main.py
    fi
done

printf '%s\n' 'KaPyBoard requires Python 3.10 or newer.' \
    'Install Python from https://www.python.org/downloads/macos/ and open this launcher again.' >&2
if [[ -t 0 ]]; then
    read -r -p 'Press Enter to close this launcher. '
fi
exit 1
