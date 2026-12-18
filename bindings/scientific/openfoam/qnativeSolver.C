/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The linear solver "qnative" for OpenFOAM: see qnativeSolver.H. The matrix is taken whole, with the coupled
 * boundaries (cyclic patches) in it, as the products A e_j of the unit vectors; the system then goes to qns_solve. */
#include "qnativeSolver.H"
#include "addToRunTimeSelectionTable.H"
#include "qnative_scientific.h"

namespace Foam
{
    defineTypeNameAndDebug(qnativeSolver, 0);

    lduMatrix::solver::addsymMatrixConstructorToTable<qnativeSolver>
        addqnativeSolverSymMatrixConstructorToTable_;

    lduMatrix::solver::addasymMatrixConstructorToTable<qnativeSolver>
        addqnativeSolverAsymMatrixConstructorToTable_;
}


Foam::qnativeSolver::qnativeSolver
(
    const word& fieldName,
    const lduMatrix& matrix,
    const FieldField<Field, scalar>& interfaceBouCoeffs,
    const FieldField<Field, scalar>& interfaceIntCoeffs,
    const lduInterfaceFieldPtrsList& interfaces,
    const dictionary& solverControls
)
:
    lduMatrix::solver
    (
        fieldName,
        matrix,
        interfaceBouCoeffs,
        interfaceIntCoeffs,
        interfaces,
        solverControls
    ),
    backend_(solverControls.lookupOrDefault<string>("backend", "")),
    iterations_(solverControls.lookupOrDefault<label>("iterations", 0))
{
    static bool named = false;
    if (!named)
    {
        qns_host("OpenFOAM");
        named = true;
    }
}


Foam::solverPerformance Foam::qnativeSolver::solve
(
    scalarField& psi,
    const scalarField& source,
    const direction cmpt
) const
{
    solverPerformance perf(typeName, fieldName_);
    const label n = psi.size();

    if (Pstream::parRun())
    {
        FatalErrorInFunction
            << "qnative: " << fieldName_ << " is solved in parallel; the quantum solver takes the whole system: "
            << "run the case on one process" << exit(FatalError);
    }
    if (n > QNS_MAX_UNKNOWNS)
    {
        FatalErrorInFunction
            << "qnative: " << fieldName_ << " has " << n << " cells; the quantum solver takes up to "
            << QNS_MAX_UNKNOWNS << " unknowns (5 qubits): a mesh of at most " << QNS_MAX_UNKNOWNS << " cells"
            << exit(FatalError);
    }

    // the residual before, as OpenFOAM's solvers measure it
    scalarField Apsi(n), tmp(n);
    matrix_.Amul(Apsi, psi, interfaceBouCoeffs_, interfaces_, cmpt);
    const scalar normFactor = this->normFactor(psi, source, Apsi, tmp);
    perf.initialResidual() = gSumMag(source - Apsi)/normFactor;
    perf.finalResidual() = perf.initialResidual();

    if (n == 0 || perf.checkConvergence(tolerance_, relTol_, log_))
    {
        return perf;
    }

    // A, column by column
    std::vector<double> a(n*n), b(n), x(n);
    scalarField e(n, Zero), column(n);
    for (label j = 0; j < n; ++j)
    {
        e[j] = 1;
        matrix_.Amul(column, e, interfaceBouCoeffs_, interfaces_, cmpt);
        e[j] = 0;
        for (label i = 0; i < n; ++i)
        {
            a[i*n + j] = column[i];
        }
    }
    for (label i = 0; i < n; ++i)
    {
        b[i] = source[i];
    }

    qns_info info;
    char error[600];
    if (!qns_solve(n, a.data(), b.data(), x.data(), backend_.c_str(), iterations_, &info, error, sizeof error))
    {
        FatalErrorInFunction
            << "qnative: " << fieldName_ << ": " << error << exit(FatalError);
    }
    if (log_ >= 2 || debug)
    {
        Info<< "qnative: " << fieldName_ << ": " << info.unknowns << " unknowns on " << info.qubits
            << " qubits, " << info.terms << " Pauli terms, " << info.parameters << " parameters, backend "
            << backend_ << ", cost " << info.cost << endl;
    }

    forAll(psi, i)
    {
        psi[i] = x[i];
    }

    matrix_.Amul(Apsi, psi, interfaceBouCoeffs_, interfaces_, cmpt);
    perf.finalResidual() = gSumMag(source - Apsi)/normFactor;
    perf.nIterations() = 1;
    perf.checkConvergence(tolerance_, relTol_, log_);

    return perf;
}
