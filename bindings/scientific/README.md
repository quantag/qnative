# QNative for scientific codes

QNative inside six open-source CFD codes: OpenFOAM, SU2, Code_Saturne, Elmer, OpenLB and Nek5000. Three of them get
a quantum linear solver (VQLS, up to 32 unknowns on 5 qubits), three get random numbers made of measured qubits.
Documentation: https://docs.qnative.site/runtimes/scientific.html

```
$ export QNATIVE=$PWD/qnative-scientific
```

| folder | what is in it | page |
| --- | --- | --- |
| `include`, `src`, `lib` | the C interface `qnative_scientific.h`, the Fortran module `qnative_scientific.f90`, and the library they run on | [scientific](https://docs.qnative.site/runtimes/scientific.html) |
| `openfoam` | the linear solver `qnative` (OpenFOAM v2412), the case `plate` | [openfoam](https://docs.qnative.site/runtimes/openfoam.html) |
| `code_saturne` | the linear solver for Code_Saturne 9.0, the case `rod` | [code-saturne](https://docs.qnative.site/runtimes/code-saturne.html) |
| `elmer` | the linear solver for Elmer through `Before Linsolve`, the case `fin` | [elmer](https://docs.qnative.site/runtimes/elmer.html) |
| `su2` | `channel.py`: an inflow with quantum fluctuations through SU2's Python wrapper | [su2](https://docs.qnative.site/runtimes/su2.html) |
| `openlb` | `qnative_openlb.h`, the case `porous2d` | [openlb](https://docs.qnative.site/runtimes/openlb.html) |
| `nek5000` | the case `shear` | [nek5000](https://docs.qnative.site/runtimes/nek5000.html) |

The backend is `exact` unless a case names one or `QNATIVE_BACKEND` is set (`simulator`, `ibm`, `qdmi`; the last
two need `QARM_CONFIG`). These are bridges for trying quantum methods in CFD workflows; they do not make a
simulation faster.

QNative's part of each code is source under the Apache License 2.0 and is compiled against the code you have; the
code keeps its own license. The library in `lib` is under the QNative License (`LICENSE.md`).
