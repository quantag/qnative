# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# Flow through a porous medium whose grains are placed by numbers measured on qubits.
#   make OLB_ROOT=/path/to/openlb-1.9 && ./porous2d [exact|simulator|ibm]
EXAMPLE = porous2d
OLB_ROOT ?= $(HOME)/olb-1.9.0
QNATIVE := $(abspath ../..)

include $(OLB_ROOT)/default.mk

CXXFLAGS += -I$(QNATIVE)/include -I$(QNATIVE)/openlb
LDFLAGS += qnative_scientific.o -L$(QNATIVE)/lib -lqarm -Wl,-rpath,$(QNATIVE)/lib

$(EXAMPLE): qnative_scientific.o

qnative_scientific.o: $(QNATIVE)/src/qnative_scientific.c
	$(CC) -O2 -I$(QNATIVE)/include -c -o $@ $<
