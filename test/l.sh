# l.sh PORT js  |  l.sh PORT shot name
if [ "$2" = shot ]; then timeout 58 curl -s localhost:$1/shot/$3; else timeout 58 curl -s --data-binary "$2" localhost:$1/eval; fi
