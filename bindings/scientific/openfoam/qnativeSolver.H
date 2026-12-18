/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The linear solver "qnative" for OpenFOAM: a field's matrix solved by a quantum algorithm (VQLS, on QNative's
 * backends), for meshes of up to 32 cells. In system/fvSolution:
 *
 *     T
 *     {
 *         solver      qnative;
 *         backend     exact;          // or simulator, ibm, qdmi; left out: $QNATIVE_BACKEND, else exact
 *         iterations  0;              // the optimizer's steps: 0 for the default; needed on ibm and qdmi
 *         tolerance   1e-6;
 *         relTol      0;
 *     }
 *
 * and in system/controlDict: libs (qnativeFoam); */
#ifndef qnativeSolver_H
#define qnativeSolver_H

#include "lduMatrix.H"

namespace Foam
{

class qnativeSolver
:
    public lduMatrix::solver
{
    //- the backend, and the optimizer's steps
    string backend_;
    label iterations_;

public:

    TypeName("qnative");

    qnativeSolver
    (
        const word& fieldName,
        const lduMatrix& matrix,
        const FieldField<Field, scalar>& interfaceBouCoeffs,
        const FieldField<Field, scalar>& interfaceIntCoeffs,
        const lduInterfaceFieldPtrsList& interfaces,
        const dictionary& solverControls
    );

    virtual ~qnativeSolver() = default;

    //- psi from the matrix and the source
    virtual solverPerformance solve
    (
        scalarField& psi,
        const scalarField& source,
        const direction cmpt = 0
    ) const;
};

} // End namespace Foam

#endif
