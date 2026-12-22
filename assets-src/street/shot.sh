o=$1; shift; /home/user/bl/bin/python -W ignore render.py r/$o.png "$@" >/dev/null 2>r/err_$o || tail -4 r/err_$o
