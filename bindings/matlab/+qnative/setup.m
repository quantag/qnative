function jar = setup(jar)
%QNATIVE.SETUP  Loads QNative's Java package into this session. Call it once, before the other functions.
%   qnative.setup          loads the qnative-java-*.jar beside the folder +qnative (or the one that the
%                          environment variable QNATIVE_JAR names)
%   qnative.setup(jar)     loads that jar
%   jar = qnative.setup    also returns the jar's path
%
%   MATLAB: adding a jar to the Java class path clears global variables, so call this at the start of a
%   session. To have the jar in every session with no call, name it in the file javaclasspath.txt of the
%   folder that prefdir gives, and restart MATLAB. MATLAB R2026b and newer has no Java of its own: install
%   OpenJDK 8 to 21 and choose it with jenv first.
%   The jar has libqarm for Windows x64, Linux x64 and ARM64, and macOS; Java loads the one for this system.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if nargin < 1 || isempty(jar)
    jar = getenv('QNATIVE_JAR');
end
if isempty(jar)
    here = fileparts(fileparts(mfilename('fullpath')));
    found = dir(fullfile(here, 'qnative-java-*.jar'));
    if isempty(found)
        error('qnative:setup', ['no qnative-java-*.jar in %s: give its path, qnative.setup(jar), ' ...
            'or name it in the environment variable QNATIVE_JAR'], here);
    end
    names = sort({found.name});
    jar = fullfile(here, names{end});
end
jar = char(jar);
if ~exist(jar, 'file')
    error('qnative:setup', 'no file %s', jar);
end
if ~usejava('jvm')
    error('qnative:setup', ['QNative for MATLAB needs Java, and this session has none (MATLAB started with ' ...
        '-nojvm, or R2026b and newer with no OpenJDK chosen with jenv)']);
end
if ~loaded()
    javaaddpath(jar);
end
if ~loaded()
    error('qnative:setup', 'the class site.qnative.Quantum is not in %s', jar);
end
end

function yes = loaded()
try
    javaMethod('version', 'site.qnative.Quantum');
    yes = true;
catch
    yes = false;
end
end
