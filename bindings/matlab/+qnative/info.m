function text = info(backend)
%QNATIVE.INFO  QNATIVE: the version, the backend and the config file in use.
%   qnative.info             'QNative for Java 1.3 (libqarm 1.0.0, QISA 1.5); backend exact: ...'
%   qnative.info(backend)    what a backend is ('exact', 'simulator', 'ibm', 'qdmi'), and whether it can run

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 1, backend = []; end
c = qnative.call('QNATIVE', backend);
text = c{1, 1};
end
