#!/bin/sh
set -eu
g++ -std=c++20 -O3 -march=native -Wall -Wextra -Wpedantic -Werror -fno-ipa-icf experiment.cpp -o "${1:-/tmp/lbcs-machine}"
