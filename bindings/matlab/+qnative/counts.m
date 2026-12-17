function [outcomes, n] = counts(circuit, shots, backend, asked, oracle)
%QNATIVE.COUNTS  QCOUNTS: a circuit measured shots times.
%   [outcomes, n] = qnative.counts('h 0; cx 0 1', 1000)     outcomes = {'00'; '11'}, n = [507; 493]
%   n = qnative.counts(circuit, shots, backend, asked)      a count for each outcome in the cell array asked,
%                                                           in its order (0 where it never came)
%   ... = qnative.counts(circuit, shots, backend, asked, oracle)   f(0), f(1), ... for the circuit's oracle
%                                                           and phase lines, in a column
%   The last character of an outcome is qubit 0. shots: 1000 when left out ([]). backend: 'exact' when left out.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 2, shots = []; end
if nargin < 3, backend = []; end
if nargin < 4, asked = []; end
if nargin < 5, oracle = []; end
if ~isempty(asked)
    if ischar(asked) || isa(asked, 'string'), asked = cellstr(asked); end
    asked = asked(:);
    outcomes = cell2mat(qnative.call('QCOUNTS', circuit, shots, backend, asked, oracle));
    outcomes = outcomes(:, 1);
    n = outcomes;
    return
end
c = qnative.call('QCOUNTS', circuit, shots, backend, [], oracle);
keep = false(size(c, 1), 1);
for i = 1:size(c, 1)
    if isnumeric(c{i, 1}) && ~isempty(c{i, 1}), c{i, 1} = sprintf('%d', c{i, 1}); end
    keep(i) = ~isempty(c{i, 1});
end
outcomes = c(keep, 1);
n = cell2mat(c(keep, 2));
if isempty(n), n = zeros(0, 1); end
end
