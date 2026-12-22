cd /home/user/erde/assets-src/move
venv/bin/python big.py Bus > l_bus 2>&1;venv/bin/python big2.py Tram Truck > l_big2 2>&1; venv/bin/python farfix.py Bus Tram Truck > l_farfix2 2>&1; echo done > l_bdone
