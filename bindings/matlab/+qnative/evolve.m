function values = evolve(hamiltonian, observable, times, initial, accuracy, backend)
%QNATIVE.EVOLVE  QEVOLVE: an observable's value at each time, under a Hamiltonian.
%   values = qnative.evolve('XI 1; IX 1; ZZ 0.5', 'ZI', 0:0.1:2)
%   values = qnative.evolve(hamiltonian, observable, times, initial, accuracy, backend)
%   initial: a basis state as bits, qubit 0 last ('01'); zeros when left out. values has the shape of times.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 4, initial = []; end
if nargin < 5, accuracy = []; end
if nargin < 6, backend = []; end
c = qnative.call('QEVOLVE', hamiltonian, observable, times(:).', initial, accuracy, backend);
values = cell2mat(c(1, 1:numel(times)));
values = reshape(values, size(times));
end
