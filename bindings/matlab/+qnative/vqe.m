function [e, parameters] = vqe(hamiltonian, ansatz, start, backend, iterations)
%QNATIVE.VQE  QVQE: the lowest energy of a Hamiltonian over an ansatz's parameters, and those parameters.
%   [e, parameters] = qnative.vqe(hamiltonian, ansatz)
%   [e, parameters] = qnative.vqe(hamiltonian, ansatz, start, backend, iterations)
%   start: the parameters to begin from (zeros when left out).

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 3, start = []; end
if nargin < 4, backend = []; end
if nargin < 5, iterations = []; end
c = qnative.call('QVQE', hamiltonian, ansatz, start(:).', backend, iterations);
e = c{1, 1};
rest = c(1, 2:end);
parameters = cell2mat(rest(cellfun(@(x) isnumeric(x) && ~isempty(x), rest)));
if isempty(parameters), parameters = zeros(1, 0); end
end
