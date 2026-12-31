#!/usr/bin/env bash
cd "$(dirname "$(readlink -f "$0")")" || exit 1
CHECK='import sys, tkinter, ensurepip; sys.exit(not ((3,9) <= sys.version_info < (3,15) and sys.maxsize > 2**32))'
VPY=.venv/bin/python

fail() { echo "Setup failed: $1" >&2; exit 1; }

# Reuse the private environment if it still works
if ! "$VPY" -c "$CHECK" >/dev/null 2>&1; then
    rm -rf .venv
    if ! python3 -c "$CHECK" >/dev/null 2>&1; then
        if command -v apt-get >/dev/null; then cmd="apt-get install -y python3 python3-tk python3-venv"
        elif command -v dnf >/dev/null; then cmd="dnf install -y python3 python3-tkinter"
        elif command -v pacman >/dev/null; then cmd="pacman -S --needed python tk"
        else fail "install 64-bit Python 3.9 to 3.14 with Tkinter and venv, then run this again."
        fi
        echo "Python support is missing. This will run: sudo $cmd"
        read -r -p "Continue? [y/N] " answer
        [[ $answer == [yY]* ]] || fail "cancelled."
        sudo $cmd || fail "the package manager reported an error."
        python3 -c "$CHECK" || fail "python3 still isn't suitable (3.9 to 3.14, 64-bit, with Tkinter)."
    fi
    echo "Creating private environment..."
    python3 -m venv .venv || fail "could not create .venv"
fi

if ! "$VPY" -c "import faster_whisper" >/dev/null 2>&1; then
    echo "Installing dependencies, this can take a few minutes..."
    "$VPY" -m pip install -r requirements.txt || fail "pip reported an error."
fi

exec "$VPY" transcribe_gui.py
