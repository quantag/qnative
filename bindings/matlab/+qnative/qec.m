function r = qec(code, distance, noise, rounds, shots)
%QNATIVE.QEC  QEC: how often a logical qubit in an error-correcting code still comes out wrong.
%   r = qnative.qec('surface', 3, 0.01)
%   r = qnative.qec(code, distance, noise, rounds, shots)
%   noise: the error probability, or text ('p2=0.01 readout=0.02'). r is a struct: rate, standardError.
%   The code is simulated on this computer.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 3, noise = []; end
if nargin < 4, rounds = []; end
if nargin < 5, shots = []; end
c = qnative.call('QEC', code, distance, rounds, noise, shots);
r = struct('rate', c{1, 1}, 'standardError', c{1, 2});
end
