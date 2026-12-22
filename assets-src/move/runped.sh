cd /home/user/erde/assets-src/move
for i in "$@"; do timeout 100 /home/user/bl/bin/python ped.py mvPed$i > ped/l$i 2>&1; grep -E "total|Error|line" ped/l$i|grep -v Deprec; node pedpost.mjs mvPed$i; done
