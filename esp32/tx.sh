#!/usr/bin/env bash

## Para mandar porções de dados diretamente programaticamente, prefira:
## printf 'dados' > /dev/ttyACM0

# stty -F /dev/ttyACM0 115200 raw -echo
# cat > /dev/ttyACM0
printf "\x$1" > /dev/ttyACM0
