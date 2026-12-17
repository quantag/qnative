% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
%
% QNative for MATLAB, each function on the exact backend: a script for MATLAB and for GNU Octave
% (tests/test_matlab.py runs it). The folder bindings/matlab is on the path, and the environment variable
% QNATIVE_JAR names the jar (or it is beside +qnative).
checks = 0;

% before setup, a call says what to do (in a session where the jar is not loaded yet)
try
    javaMethod('version', 'site.qnative.Quantum');
    fresh = false;
catch
    fresh = true;
end
if fresh
    try
        qnative.info();
        error('test:failed', 'a call before qnative.setup ran');
    catch e
        assert(strcmp(e.identifier, 'qnative:setup'), e.message);
    end
    checks = checks + 1;
end

jar = qnative.setup();
assert(exist(jar, 'file') == 2);
assert(strcmp(qnative.setup(), jar));                       % again: nothing to do
[package, runtime] = qnative.version();
assert(~isempty(regexp(package, '^\d+\.\d+\.\d+', 'once')), package);
assert(~isempty(strfind(runtime, 'QISA')), runtime);
text = qnative.info();
assert(ischar(text) && ~isempty(strfind(text, 'backend exact')), text);
assert(~isempty(strfind(qnative.info('simulator'), 'simulator')));
checks = checks + 5;

% QRAND
r = qnative.random();
assert(isequal(size(r), [1 1]) && r >= 0 && r < 1);
r = qnative.random(4, 3);
assert(isequal(size(r), [4 3]) && all(r(:) >= 0 & r(:) < 1) && numel(unique(r(:))) > 1);
checks = checks + 2;

% QCOUNTS: a Bell pair gives 00 and 11 alone, and every shot is counted
[outcomes, n] = qnative.counts('h 0; cx 0 1', 1000);
assert(isequal(outcomes, {'00'; '11'}), 'a Bell pair has the outcomes 00 and 11');
assert(sum(n) == 1000 && all(n > 400));
[outcomes, n] = qnative.counts('x 0');                      % qubit 0 is the last character; 1000 shots
assert(isequal(outcomes, {'1'}) && n == 1000);
[outcomes, n] = qnative.counts('x 1; h 0-1; h 0-1', 200, 'simulator');
assert(isequal(outcomes, {'10'}) && n == 200);
n = qnative.counts('h 0; cx 0 1', 500, [], {'11', '01', '00'});
assert(isequal(size(n), [3 1]) && n(2) == 0 && n(1) + n(3) == 500);
% an oracle: f(x) = 1 for x = 2 alone, and one Grover step on two qubits finds it
[outcomes, n] = qnative.counts('h 0-1; phase 0-1; h 0-1; x 0-1; cz 0 1; x 0-1; h 0-1', 100, [], [], [0; 0; 1; 0]);
assert(isequal(outcomes, {'10'}) && n == 100);
checks = checks + 5;

% QENERGY: <ZZ> is 1 on |00> and stays 1 on cos|00> + sin|11>; <ZI> is cos(theta)
assert(abs(qnative.energy('ZZ 1', 'ry 0 0; cx 0 1', 0.3) - 1) < 1e-9);
assert(abs(qnative.energy('IZ 1', 'ry 0 0', 0.3) - cos(0.3)) < 1e-9);
e = qnative.energy('IZ 1', 'ry 0 0', [0; 0.3; pi]);
assert(isequal(size(e), [3 1]) && max(abs(e - cos([0; 0.3; pi]))) < 1e-9);
e = qnative.energy('IZ 1', 'ry 0 0', pi / 2, 4000);         % from shots: near 0, not exactly
assert(abs(e) < 0.1);
checks = checks + 4;

% QMOLECULE, QUCCSD, QVQE: hydrogen in STO-3G, to the energy every textbook has
m = qnative.molecule('H 0 0 0; H 0 0 0.735');
assert(m.electrons == 2 && m.orbitals == 2 && m.qubits == 4 && m.terms == 15);
assert(abs(m.hartreeFockEnergy - (-1.11699900)) < 1e-6);
assert(strcmp(m.mapping, 'jordan-wigner') && m.multiplicity == 1);
grid = qnative.molecule({'H', 0, 0, 0; 'H', 0, 0, 0.735});
assert(strcmp(grid.hamiltonian, m.hamiltonian));
ansatz = qnative.uccsd(m.electrons, m.orbitals, m.mapping, m.multiplicity);
assert(ischar(ansatz) && ~isempty(strfind(ansatz, 'rot ')));
assert(strcmp(ansatz, qnative.uccsd(2, 2)));
[e, parameters] = qnative.vqe(m.hamiltonian, ansatz);
assert(abs(e - (-1.13730604)) < 1e-6, sprintf('H2: %.8f', e));
assert(isequal(size(parameters), [1 3]));
assert(abs(qnative.energy(m.hamiltonian, ansatz, parameters) - e) < 1e-9);
[e2, p2] = qnative.vqe(m.hamiltonian, ansatz, parameters, 'exact', 50);
assert(abs(e2 - e) < 1e-6 && numel(p2) == 3);
parity = qnative.molecule('H 0 0 0; H 0 0 0.735', 'parity');
assert(strcmp(parity.mapping, 'parity') && parity.qubits == 2);
checks = checks + 10;

% QEVOLVE: a qubit under X turns, <Z(t)> = cos(2t); the result has the shape of times
t = 0:0.25:1;
v = qnative.evolve('X 1', 'Z', t);
assert(isequal(size(v), size(t)) && max(abs(v - cos(2 * t))) < 1e-6);
v = qnative.evolve('X 1', 'Z', t.', '1');
assert(isequal(size(v), [5 1]) && max(abs(v + cos(2 * t.'))) < 1e-6);
checks = checks + 2;

% QAOA: x0 + x1 at most one (2 x0 x1), each wanted (-1): one of them, cost -1
q = qnative.qaoa([0 1 2; 0 0 -1; 1 1 -1]);
assert(q.cost == -1 && sum(q.x) == 1 && numel(q.x) == 2);
assert(isequal(q.ones, find(q.x) - 1) && strcmp(q.bits, fliplr(char(q.x + '0'))));
assert(q.share > 0 && q.share <= 1 && q.mean >= -1);
q = qnative.qaoa('0 1 2; 0 -1; 1 -1', 2, 500);
assert(q.cost == -1);
checks = checks + 4;

% QEC
c = qnative.qec('surface', 3, 0.01);
assert(c.rate >= 0 && c.rate < 0.5 && c.standardError > 0);
checks = checks + 1;

% the core's cells, and refusals: the core's own reason, as an error
c = qnative.call('QCOUNTS', 'x 0', 10);
assert(iscell(c) && strcmp(c{1, 1}, '1') && c{1, 2} == 10);
c = qnative.call('QCOUNTS', {'x', 0; 'x', 1}, 10);          % a grid: one statement in each row
assert(strcmp(c{1, 1}, '11'));
refused = {@() qnative.counts('zz 0'), 'unknown gate'; ...
           @() qnative.call('NOPE'), 'unknown function'; ...
           @() qnative.counts('x 0', 10, 'nowhere'), 'backend'; ...
           @() qnative.call('QCOUNTS', 1, 2, 3, 4, 5, 6, 7), 'at most 6'; ...
           @() qnative.call('QCOUNTS', struct('a', 1)), 'type struct'};
for i = 1:size(refused, 1)
    try
        refused{i, 1}();
        error('test:failed', 'refusal %d ran', i);
    catch e
        assert(strcmp(e.identifier, 'qnative:error'), sprintf('refusal %d: %s: %s', i, e.identifier, e.message));
        assert(~isempty(strfind(e.message, refused{i, 2})), sprintf('refusal %d: %s', i, e.message));
    end
end
[outcomes, n] = qnative.counts('x 0', 10);                  % and the next call runs
assert(n == 10);
checks = checks + 8;

fprintf('test_qnative: %d checks passed (QNative %s, libqarm %s)\n', checks, package, runtime);
