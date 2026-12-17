function ansatz = uccsd(electrons, orbitals, mapping, multiplicity, excitations)
%QNATIVE.UCCSD  QUCCSD: the UCCSD ansatz for a molecule, as qnative.vqe and qnative.energy take it.
%   ansatz = qnative.uccsd(2, 2)
%   ansatz = qnative.uccsd(electrons, orbitals, mapping, multiplicity, excitations)
%   mapping: the Hamiltonian's ('jordan-wigner' when left out). excitations: 'sd', 's' or 'd'.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 3, mapping = []; end
if nargin < 4, multiplicity = []; end
if nargin < 5, excitations = []; end
c = qnative.call('QUCCSD', electrons, orbitals, mapping, multiplicity, excitations);
lines = c(:, 1);
for i = 1:numel(lines)
    if isnumeric(lines{i}), lines{i} = sprintf('%.17g', lines{i}); end
end
ansatz = strjoin(lines(:).', '; ');
end
