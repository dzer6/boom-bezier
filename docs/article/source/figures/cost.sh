#!/bin/bash
# Instructions per path and peak memory of today's version (macOS: /usr/bin/time -l), native build, 320x180, one thread, from runs of 1 and
# 5 samples, so that the set-up cancels. usage: cost.sh BINARY SCRATCHDIR
cd "$(dirname "$0")/../../../.." || exit 1; mkdir -p "$2"
for s in teatime ch12 catalogue gallery everything; do
  for n in 1 5; do /usr/bin/time -l "$1" --scene $s --render-mode pathtrace --width 320 --height 180 --samples $n --threads 1 --seed 1 --output "$2/$s.png" 2> "$2/$s-$n.txt" > /dev/null; done
  a=$(awk '/instructions retired/ {print $1}' "$2/$s-1.txt"); b=$(awk '/instructions retired/ {print $1}' "$2/$s-5.txt"); m=$(awk '/peak memory/ {print $1}' "$2/$s-5.txt")
  awk -v s=$s -v a=$a -v b=$b -v m=$m 'BEGIN {p=(b-a)/4/57600; printf "%-11s %6.0f instructions per path   set-up %5.2f e9   peak %5.0f MB\n", s, p, (a-(b-a)/4)/1e9, m/1048576}'
done
