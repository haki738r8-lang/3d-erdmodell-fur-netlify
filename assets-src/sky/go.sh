cd /home/user/erde; rm -f assets-src/sky/out/*.png; node assets-src/sky/build.mjs || exit 1
timeout 118 node assets-src/sky/multi.mjs "$1"; shift; /home/user/bl/bin/python assets-src/sky/sheet.py "$@"
