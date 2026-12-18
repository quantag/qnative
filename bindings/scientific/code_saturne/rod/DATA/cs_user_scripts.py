# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# QNative for Code_Saturne: compiles the case's SRC with QNative's folders and links libqarm. The environment variable
# QNATIVE names the folder qnative-scientific (the unpacked release archive); left out, the one this case is in.


def define_domain_parameters(domain):
    import os
    qnative = os.environ.get("QNATIVE") or os.path.abspath(os.path.join(domain.case_dir, "..", ".."))
    include = f"-I{qnative}/include -I{qnative}/src -I{qnative}/code_saturne"
    domain.compile_cflags = include
    domain.compile_cxxflags = include
    domain.compile_libs = f"-L{qnative}/lib -lqarm -Wl,-rpath,{qnative}/lib"


# Code_Saturne 9.0 under Python 3.13 runs this file but does not find the function above (locals() is a snapshot
# there, PEP 667). The case is then this file's "self", so the function is called here as well.
if hasattr(locals().get("self"), "compile_libs"):
    define_domain_parameters(locals()["self"])
