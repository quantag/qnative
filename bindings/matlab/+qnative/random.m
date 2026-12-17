function r = random(rows, cols, backend)
%QNATIVE.RANDOM  QRAND: random numbers in [0, 1) from measured qubits.
%   r = qnative.random                  one number
%   r = qnative.random(rows, cols)      a matrix, as rand(rows, cols)
%   r = qnative.random(rows, cols, backend)
%   On 'exact' and 'simulator' the qubits are simulated on this computer; on 'ibm' they are measured on a device.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 1 || isempty(rows), rows = 1; end
if nargin < 2 || isempty(cols), cols = 1; end
if nargin < 3, backend = []; end
r = cell2mat(qnative.call('QRAND', rows, cols, backend));
end
