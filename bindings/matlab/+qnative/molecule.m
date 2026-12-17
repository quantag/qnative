function m = molecule(geometry, options, charge, multiplicity, electrons, orbitals)
%QNATIVE.MOLECULE  QMOLECULE: a molecule's qubit Hamiltonian from its atoms.
%   m = qnative.molecule('H 0 0 0; H 0 0 0.735')
%   m = qnative.molecule({'H', 0, 0, 0; 'H', 0, 0, 0.735})           atoms as rows: element, x, y, z (angstrom)
%   m = qnative.molecule(geometry, options, charge, multiplicity, electrons, orbitals)
%   options: text, as in QMOLECULE ('parity', 'bravyi-kitaev', a basis, ...). electrons, orbitals: an active space.
%   m is a struct:
%     hamiltonian        the Hamiltonian, as qnative.vqe and qnative.energy take it
%     electrons, orbitals   of the active space
%     qubits, terms
%     hartreeFockEnergy, nuclearRepulsion   in hartree
%     mapping, multiplicity
%   qnative.uccsd(m.electrons, m.orbitals, m.mapping, m.multiplicity) is its UCCSD ansatz.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 2 || isempty(options), options = ''; end
if nargin < 3, charge = []; end
if nargin < 4, multiplicity = []; end
if nargin < 5, electrons = []; end
if nargin < 6, orbitals = []; end
options = strtrim(char(options));
h = qnative.call('QMOLECULE', geometry, options, charge, multiplicity, electrons, orbitals);
info = qnative.call('QMOLECULE', geometry, strtrim([options ' info']), charge, multiplicity, electrons, orbitals);
terms = cell(1, size(h, 1));
for i = 1:size(h, 1)
    p = h{i, 1};
    if isnumeric(p), p = sprintf('%d', p); end
    terms{i} = sprintf('%s %.17g', p, h{i, 2});
end
mapping = 'jordan-wigner';
words = regexp(lower(options), '[\s,]+', 'split');
if any(strcmp(words, 'parity')), mapping = 'parity'; end
if any(strcmp(words, 'bravyi-kitaev')) || any(strcmp(words, 'bk')), mapping = 'bravyi-kitaev'; end
all = fact(info, 'electrons');
if isempty(multiplicity), multiplicity = 1 + mod(all, 2); end
m = struct('hamiltonian', strjoin(terms, '; '), 'electrons', fact(info, 'active electrons'), ...
    'orbitals', fact(info, 'active orbitals'), 'qubits', fact(info, 'qubits'), 'terms', size(h, 1), ...
    'hartreeFockEnergy', fact(info, 'Hartree-Fock energy'), 'nuclearRepulsion', fact(info, 'nuclear repulsion'), ...
    'mapping', mapping, 'multiplicity', multiplicity);
end

function v = fact(info, name)
i = find(strcmp(info(:, 1), name), 1);
if isempty(i)
    error('qnative:error', 'QMOLECULE gave no "%s"', name);
end
v = info{i, 2};
end
