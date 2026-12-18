#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for Nek5000: builds the case shear. NEK5000 is Nek5000's folder (with its tools genbox and genmap built:
# cd tools && ./maketools genbox genmap); QNATIVE this archive's folder qnative-scientific.
#   ./build.sh && mpirun -np 2 ./nek5000        (or: nekmpi shear 2)
set -e
NEK5000=${NEK5000:-$HOME/Nek5000}
export NEK_SOURCE_ROOT="$NEK5000"
export QNATIVE=${QNATIVE:-$(cd ../.. && pwd)}
export USR="qnative_scientific.o qnative_scientific_c.o"
export USR_LFLAGS="-L$QNATIVE/lib -lqarm -Wl,-rpath,$QNATIVE/lib"
"$NEK5000/bin/genbox" <<END
shear.box
END
mv box.re2 shear.re2
"$NEK5000/bin/genmap" <<END
shear
0.01
END
echo shear > SESSION.NAME
pwd >> SESSION.NAME
"$NEK5000/bin/makenek" shear
