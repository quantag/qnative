% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
%
% The energy of a hydrogen molecule as its two atoms move apart: QMOLECULE, QUCCSD and QVQE at each distance,
% on the exact backend (a simulator on this computer). For MATLAB and GNU Octave.
qnative.setup();
distance = 0.4:0.1:2.0;                                   % angstrom
energy = zeros(size(distance));
hartreeFock = zeros(size(distance));
for i = 1:numel(distance)
    m = qnative.molecule({'H', 0, 0, 0; 'H', 0, 0, distance(i)});
    ansatz = qnative.uccsd(m.electrons, m.orbitals, m.mapping, m.multiplicity);
    energy(i) = qnative.vqe(m.hamiltonian, ansatz);
    hartreeFock(i) = m.hartreeFockEnergy;
end
[lowest, at] = min(energy);
fprintf('the lowest energy is %.6f hartree, at %.1f angstrom\n', lowest, distance(at));
try
    plot(distance, hartreeFock, 'o--', distance, energy, 's-');
    xlabel('distance between the atoms (angstrom)');
    ylabel('energy (hartree)');
    legend('Hartree-Fock', 'VQE with UCCSD (STO-3G)');
catch
    disp('(no display here: the curves are in distance, hartreeFock and energy)');
end
