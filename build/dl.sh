#!/bin/bash
# dl.sh <url> <out>  — resumable, retrying download
u="$1"; o="$2"
for i in $(seq 1 25); do
  sz=$(stat -c%s "$o" 2>/dev/null || echo 0)
  curl -sS -L -C - --max-time 300 -o "$o" "$u" && { echo "OK $o $(stat -c%s "$o")"; exit 0; }
  new=$(stat -c%s "$o" 2>/dev/null || echo 0)
  echo "try $i: $o $sz -> $new"
  sleep 2
done
echo "FAIL $o"; exit 1
