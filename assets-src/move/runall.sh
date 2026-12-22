cd /home/user/erde/assets-src/move
for n in "$@"; do venv/bin/python defs.py $n > l_$n 2>&1; done; for n in "$@"; do case $n in suv) f=SUV;; *) f=${n^};; esac; venv/bin/python farfix.py $f; done > l_farfix 2>&1; echo done > l_done
