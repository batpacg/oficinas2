#!/usr/bin/env bash
stty -F /dev/ttyACM0 115200 raw -echo
cat /dev/ttyACM0
