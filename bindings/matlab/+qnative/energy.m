function e = energy(hamiltonian, ansatz, parameters, shots, backend)
%QNATIVE.ENERGY  QENERGY: the energy of a Hamiltonian in the state that an ansatz prepares.
%   e = qnative.energy('ZZ 1; XI 0.5', 'ry 0 0; cx 0 1', 0.3)
%   e = qnative.energy(hamiltonian, ansatz, parameters, shots, backend)
%   parameters: a row for one energy; a matrix for a column of energies, one for each row.
%   shots: exact when left out ([]); with shots the energy is estimated from that many measurements.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 3, parameters = []; end
if nargin < 4, shots = []; end
if nargin < 5, backend = []; end
c = qnative.call('QENERGY', hamiltonian, ansatz, parameters, shots, backend);
e = cell2mat(c(:, 1));
end
