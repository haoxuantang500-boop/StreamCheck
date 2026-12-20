#!/bin/zsh
# Run directly from the extracted project. No pip install or network required.
set -eu
cd -- "${0:A:h}"
for executable in python3 /usr/local/bin/python3 /opt/homebrew/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /opt/miniconda3/bin/python3; do
  if "$executable" -E -s -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
    if (( $# )); then
      exec "$executable" -E -s -m streamcheck "$@"
    fi
    exec "$executable" -E -s -m streamcheck ui --open
  fi
done
printf '%s\n' 'StreamCheck requires Python 3.10 or later. Install Python or open the standalone HTML report.'
exit 1
