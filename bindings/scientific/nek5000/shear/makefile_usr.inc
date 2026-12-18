# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
# QNative for Nek5000: the module qnative_scientific and its C part, compiled with the case (build.sh sets USR)
$(OBJDIR)/qnative_scientific.o: $(QNATIVE)/src/qnative_scientific.f90
	$(FC) -c $(FL2) -ffree-form -ffree-line-length-none $< -o $@

$(OBJDIR)/qnative_scientific_c.o: $(QNATIVE)/src/qnative_scientific.c
	$(CC) -c -O2 -I$(QNATIVE)/include $< -o $@
