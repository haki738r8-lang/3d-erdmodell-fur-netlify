#!/bin/bash
# pv.sh out W H "paint" files.. (az list via AZ)
P=/tmp/claude-0/s/334990732506/scratchpad; o=$1;W=$2;H=$3;PAINT=$4;shift 4;export PAINT
timeout 115 /home/user/bl/bin/python prev.py $P/$o.png ${AZ:-35} ${EL:-7} $W $H "$@" 2>&1 | grep -iE "error|line" 
