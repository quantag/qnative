function r = qaoa(cost, layers, shots, backend, iterations)
%QNATIVE.QAOA  QAOA: the bits x with a small cost (a QUBO).
%   r = qnative.qaoa([0 1 2; 0 0 -1; 1 1 -1])      rows i, j, w: the cost is the sum of w * x(i) * x(j)
%   r = qnative.qaoa('0 1 2; 0 -1; 1 -1')          the same as text
%   r = qnative.qaoa(cost, layers, shots, backend, iterations)
%   The variables are numbered from 0, as in QNative's other hosts. r is a struct:
%     bits   the best bits found, as text, variable 0 last
%     x      the same as a row of 0 and 1: x(1) is variable 0
%     ones   the numbers (from 0) of the variables that are 1
%     cost   the cost of those bits
%     share  the share of the shots that gave them
%     mean   the mean cost over the shots

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 2, layers = []; end
if nargin < 3, shots = []; end
if nargin < 4, backend = []; end
if nargin < 5, iterations = []; end
c = qnative.call('QAOA', cost, layers, shots, backend, iterations);
bits = c{1, 1};
if isnumeric(bits), bits = sprintf('%d', bits); end
r = struct('bits', bits, 'x', fliplr(bits == '1'), 'ones', [], 'cost', c{1, 2}, 'share', c{1, 3}, 'mean', c{1, 4});
r.x = double(r.x);
r.ones = find(r.x) - 1;
end
