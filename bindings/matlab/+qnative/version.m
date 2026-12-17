function [package, runtime] = version()
%QNATIVE.VERSION  The versions in use.
%   [package, runtime] = qnative.version     '1.14.0', '1.0.0 (QISA 1.5)': QNative's Java package, and libqarm

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
try
    package = char(javaMethod('version', 'site.qnative.Quantum'));
    runtime = char(javaMethod('runtime', 'site.qnative.Quantum'));
catch e
    error('qnative:setup', 'QNative''s Java package is not loaded: call qnative.setup first (%s)', strtrim(e.message));
end
end
