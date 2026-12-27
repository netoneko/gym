#!/bin/bash
./build.sh > /dev/null 2>&1 &
until grep -q finished status.txt; do sleep 5; done
cat status.txt
