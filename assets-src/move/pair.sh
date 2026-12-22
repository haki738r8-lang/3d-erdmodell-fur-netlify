#!/bin/bash
# pair.sh name paint : front + rear 3/4
P=/tmp/claude-0/s/334990732506/scratchpad;A=/home/user/erde/public/assets
AZ=${A1:-35} ./pv.sh $1_a 640 400 $2 $A/mv$1_near.glb:z:1.3;AZ=${A2:-215} ./pv.sh $1_b 640 400 $2 $A/mv$1_near.glb:z:1.3
venv/bin/python -c "
from PIL import Image
a=[Image.open('$P/$1_'+f+'.png') for f in 'ab'];o=Image.new('RGB',(a[0].width,a[0].height*2));o.paste(a[0],(0,0));o.paste(a[1],(0,a[0].height));o.save('$P/$1.png')"
