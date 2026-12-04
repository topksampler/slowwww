#!/bin/bash
# Compile and run every example with g++ and clang++ (plus AddressSanitizer for the memory bugs). Output goes to out/.
cd "$(dirname "$0")"; mkdir -p out
for f in *.cpp; do b=${f%.cpp}
  for cc in g++ clang++; do
    { echo "\$ $cc -std=c++20 -O0 $f -o $b && ./$b"; $cc -std=c++20 -O0 -Wall $f -o /tmp/ex_$b 2>&1 && /tmp/ex_$b 2>&1; echo "[exit $?]"; } > out/$b.$cc.txt 2>&1
  done
  case $b in 00_*|02_*|03_*|08_*) { echo "\$ g++ -fsanitize=address -g $f && ./a.out"; g++ -std=c++20 -fsanitize=address -g $f -o /tmp/ex_${b}_asan 2>&1 && ASAN_OPTIONS=detect_leaks=1 /tmp/ex_${b}_asan 2>&1; echo "[exit $?]"; } > out/$b.asan.txt 2>&1;; esac
done
