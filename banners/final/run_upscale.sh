#!/bin/sh
# Step 2: 4x AI upscale (EDSR) of each cleaned design. Model: EDSR_x4.pb (Saafke/EDSR_Tensorflow).
M=${EDSR_MODEL:-EDSR_x4.pb}
cd "$(dirname "$0")"
for n in centrale_9x2m verticale_2x6m poster_1x1.5m; do
  python3 upscale_edsr.py "$M" src/${n}_clean.png src/${n}_x4.png > src/${n}_x4.log 2>&1 && echo "$n done"
done
