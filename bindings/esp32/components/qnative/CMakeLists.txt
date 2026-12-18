# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for ESP32, built from the sources: an ESP-IDF component of libqarm (qkernel/libqarm), the QNative functions
# (bindings/core), their check and qnative_esp32.c, the same C as every other QNative. On the chip it runs the local
# backends, exact and simulator; it loads no libraries (no qdmi, no qrmi) and has no libcurl (no ibm).
# packaging/build_esp32.py builds it for each chip and puts libqnative.a into qnative-esp32.zip, where the component
# qnative is packaging/esp32/CMakeLists.txt with those libraries: what a user gets. Nothing here depends on the
# project's sdkconfig: the most qubits is set when the program runs (qnative_max_qubits, qnative_esp32.h).
set(root ${COMPONENT_DIR}/../../../..)
set(lib ${root}/qkernel/libqarm)
# include/ of the repository also holds the minimal stdio.h of QPU programs, which must not shadow newlib's: only
# the headers a program of the component may include, copied into the build
set(inc ${CMAKE_CURRENT_BINARY_DIR}/qnative_include)
file(COPY ${root}/bindings/core/qnative_core.h ${COMPONENT_DIR}/qnative_esp32.h DESTINATION ${inc})
set(priv ${CMAKE_CURRENT_BINARY_DIR}/qnative_private)
foreach(h qarm.h qarm_isa.h qarm_rt.h qarm_sv.h qarm_opt.h qarm_lib.h)
  file(COPY ${root}/include/${h} DESTINATION ${priv})
endforeach()
idf_component_register(
  SRCS ${lib}/qarm_rt.c ${lib}/qarm_sim.c ${lib}/qarm_json.c ${lib}/qarm_ibm.c ${lib}/qarm_qdmi.c ${lib}/qarm_qrmi.c ${lib}/qarm_iqm.c ${lib}/qarm_qbraid.c
       ${lib}/qarm_target.c ${lib}/qarm_resynth.c ${lib}/qarm_search.c ${lib}/qarm_embed.c ${lib}/qarm_dwave.c ${lib}/qarm_anneal.c ${lib}/qarm_qir.c
       ${root}/qkernel/core/qnative_core.c
       ${root}/bindings/core/check.c qnative_esp32.c
  INCLUDE_DIRS ${inc}
  PRIV_INCLUDE_DIRS ${priv} ${lib} ${lib}/qdmi
  PRIV_REQUIRES esp_timer)
# the most qubits until a program sets another: 12 in the internal RAM, 17 when malloc reaches PSRAM. The static
# arrays sized for the chip's RAM: the optimizers' (include/qarm_opt.h) for 32 parameters (QVQE), QAOA's for 16
# layers; SPSA batches of 32. QMOLECULE and QUCCSD (quantum chemistry: megabytes of integrals) are left out
target_compile_definitions(${COMPONENT_LIB} PRIVATE QARM_RUNTIME QARM_NO_CURL QARM_NO_DL
                           QARM_MAX_QUBITS=12 QARM_MAX_QUBITS_PSRAM=17 QARM_OPT_MAX_PARAMS=32 QARM_SPSA_MAX_BATCH=32
                           QN_QAOA_LAYERS=16 QN_NO_CHEM)
# check.c's main is qnative_check here; its GHZ state on the most qubits the program set
set_source_files_properties(${root}/bindings/core/check.c PROPERTIES COMPILE_DEFINITIONS
  "QN_HOST=\"ESP32\";QN_CHECK_MAIN=qnative_check;QN_GHZ_MOST;QN_SHOR=8")
# -Wno-format: here uint32_t is unsigned long, which the code prints with %u; both are 32 bits on the chip
target_compile_options(${COMPONENT_LIB} PRIVATE -Wno-unused-function -Wno-format -Wno-format-truncation)
