! SPDX-License-Identifier: Apache-2.0
! Copyright 2026 Quantag IT Solutions GmbH
!
! QNative for Elmer: a solver's linear systems solved by the quantum linear solver of qnative_scientific.h, for
! meshes of up to 32 unknowns. In the solver's section of the .sif file:
!
!   Before Linsolve = "QNative" "QNativeSolve"
!   QNative Backend = String "exact"            ! or simulator, ibm, qdmi; left out: $QNATIVE_BACKEND, else exact
!   QNative Iterations = Integer 0              ! the optimizer's steps: 0 for the default; needed on ibm and qdmi
!
! Built by build.sh with Elmer's compiler wrapper (QNATIVE: the folder qnative-scientific):
!
!   elmerf90 -I$QNATIVE/include -o QNative.so QNative.F90 $QNATIVE/src/qnative_scientific.c \
!            -L$QNATIVE/lib -lqarm -Wl,-rpath,$QNATIVE/lib
!
! The function returns 1, so Elmer's own linear solver is skipped and the solution is QNative's.
FUNCTION QNativeSolve(Model, Solver, A, b, x, n, DOFs, Norm) RESULT(done)
  USE DefUtils
  USE, INTRINSIC :: ISO_C_BINDING
  IMPLICIT NONE
  TYPE(Model_t) :: Model
  TYPE(Solver_t) :: Solver
  TYPE(Matrix_t), POINTER :: A
  INTEGER :: n, DOFs
  REAL(KIND=dp) :: x(n), b(n), Norm
  INTEGER :: done

  TYPE, BIND(C) :: qns_info_t
    INTEGER(C_INT) :: unknowns, qubits, terms, parameters, solves
    REAL(C_DOUBLE) :: cost, residual
  END TYPE

  INTERFACE
    FUNCTION qns_solve_csr(n, row_start, column, value, base, b, x, backend, iterations, info, error, len) &
        BIND(C, NAME='qns_solve_csr') RESULT(ok)
      IMPORT :: C_INT, C_DOUBLE, C_CHAR, C_SIZE_T, qns_info_t
      INTEGER(C_INT), VALUE :: n, base, iterations
      INTEGER(C_INT) :: row_start(*), column(*)
      REAL(C_DOUBLE) :: value(*), b(*), x(*)
      CHARACTER(KIND=C_CHAR) :: backend(*), error(*)
      TYPE(qns_info_t) :: info
      INTEGER(C_SIZE_T), VALUE :: len
      INTEGER(C_INT) :: ok
    END FUNCTION
    SUBROUTINE qns_host(host) BIND(C, NAME='qns_host')
      IMPORT :: C_CHAR
      CHARACTER(KIND=C_CHAR) :: host(*)
    END SUBROUTINE
  END INTERFACE

  CHARACTER(LEN=MAX_NAME_LEN) :: backend
  CHARACTER(KIND=C_CHAR) :: cbackend(MAX_NAME_LEN + 1), why(600)
  CHARACTER(LEN=600) :: reason
  TYPE(qns_info_t) :: summary
  INTEGER :: iterations, i
  LOGICAL :: Found
  LOGICAL, SAVE :: named = .FALSE.

  IF (.NOT. named) THEN
    CALL qns_host('Elmer' // C_NULL_CHAR)
    named = .TRUE.
  END IF
  IF (ParEnv % PEs > 1) CALL Fatal('QNative', 'the quantum solver takes the whole system: run on one process')
  IF (n > 32) THEN
    WRITE(Message, '(A,I0,A)') 'the system has ', n, ' unknowns; the quantum solver takes up to 32 (5 qubits)'
    CALL Fatal('QNative', Message)
  END IF

  backend = ListGetString(Solver % Values, 'QNative Backend', Found)
  IF (.NOT. Found) backend = ''
  iterations = ListGetInteger(Solver % Values, 'QNative Iterations', Found)
  IF (.NOT. Found) iterations = 0
  DO i = 1, LEN_TRIM(backend)
    cbackend(i) = backend(i:i)
  END DO
  cbackend(LEN_TRIM(backend) + 1) = C_NULL_CHAR

  IF (qns_solve_csr(n, A % Rows, A % Cols, A % Values, 1, b, x, cbackend, iterations, summary, why, &
      INT(SIZE(why), C_SIZE_T)) == 0) THEN
    reason = ''
    DO i = 1, SIZE(why)
      IF (why(i) == C_NULL_CHAR) EXIT
      reason(i:i) = why(i)
    END DO
    CALL Fatal('QNative', TRIM(reason))
  END IF

  WRITE(Message, '(I0,A,I0,A,I0,A,I0,A,ES10.3)') summary % unknowns, ' unknowns on ', summary % qubits, ' qubits, ', &
      summary % terms, ' Pauli terms, ', summary % solves, ' solve(s), residual ', summary % residual
  CALL Info('QNative', Message, Level=4)
  Norm = SQRT(SUM(x**2) / n)
  done = 1
END FUNCTION QNativeSolve
