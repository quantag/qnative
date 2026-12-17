function cells = call(name, varargin)
%QNATIVE.CALL  A QNative function by its name, with the cells that Excel and SQL get.
%   cells = qnative.call('QCOUNTS', 'h 0; cx 0 1', 1000)
%
%   name: QNATIVE, QRAND, QCOUNTS, QENERGY, QVQE, QEVOLVE, QAOA, QMOLECULE, QUCCSD or QEC. Its arguments, in
%   its order, at most six: [] (left out), a number, text, a matrix (its rows), or a cell array of numbers,
%   text and [] (its rows). The result is a cell array: a number, text or [] in each cell.
%   A call that cannot run is an error with the identifier qnative:error and the core's reason.

% SPDX-License-Identifier: Apache-2.0
% Copyright 2026 Quantag IT Solutions GmbH
if numel(varargin) > 6
    error('qnative:error', '%s: at most 6 arguments', name);
end
args = javaArray('java.lang.Object', 6);
for i = 1:numel(varargin)
    v = to_java(varargin{i});
    if ~isempty(v)
        javaMethod('set', 'java.lang.reflect.Array', args, i - 1, v);
    end
end
try
    r = javaMethod('call', 'site.qnative.Quantum', char(name), args);
catch e
    why = regexp(e.message, '(?:QNativeException|IllegalArgumentException): ([^\r\n]*)', 'tokens', 'once');
    if ~isempty(why)
        error('qnative:error', '%s', why{1});
    end
    if ~isempty(strfind(e.message, 'site.qnative')) && isempty(strfind(e.message, 'UnsatisfiedLinkError'))
        error('qnative:setup', 'QNative''s Java package is not loaded: call qnative.setup first (%s)', ...
            strtrim(e.message));
    end
    rethrow(e);
end
rows = javaMethod('getLength', 'java.lang.reflect.Array', r);
cols = 0;
if rows > 0
    cols = javaMethod('getLength', 'java.lang.reflect.Array', javaMethod('get', 'java.lang.reflect.Array', r, 0));
end
cells = cell(rows, cols);
for i = 1:rows
    row = javaMethod('get', 'java.lang.reflect.Array', r, i - 1);
    for j = 1:cols
        cells{i, j} = from_java(javaMethod('get', 'java.lang.reflect.Array', row, j - 1));
    end
end
end

% a MATLAB value as the Java package takes it: [] (left out), a String, a Double, or rows of them (Object[][])
function j = to_java(v)
if isa(v, 'string')
    if numel(v) == 1
        v = char(v);
    else
        v = cellstr(v);
    end
end
if ischar(v)
    if isempty(v)
        j = [];
    else
        j = javaObject('java.lang.String', v);
    end
elseif isempty(v)
    j = [];
elseif (isnumeric(v) || islogical(v)) && numel(v) == 1
    j = javaObject('java.lang.Double', double(v));
elseif isnumeric(v) || islogical(v) || iscell(v)
    if ndims(v) > 2
        error('qnative:error', 'an argument with more than two dimensions');
    end
    j = javaArray('java.lang.Object', size(v, 1));
    for a = 1:size(v, 1)
        row = javaArray('java.lang.Object', size(v, 2));
        for b = 1:size(v, 2)
            if iscell(v)
                x = v{a, b};
            else
                x = v(a, b);
            end
            if isa(x, 'string') && numel(x) == 1
                x = char(x);
            end
            if ischar(x)
                if ~isempty(x)
                    javaMethod('set', 'java.lang.reflect.Array', row, b - 1, javaObject('java.lang.String', x));
                end
            elseif (isnumeric(x) || islogical(x)) && numel(x) == 1
                javaMethod('set', 'java.lang.reflect.Array', row, b - 1, javaObject('java.lang.Double', double(x)));
            elseif ~isempty(x)
                error('qnative:error', 'a cell of type %s: a number or text', class(x));
            end
        end
        javaMethod('set', 'java.lang.reflect.Array', j, a - 1, row);
    end
else
    error('qnative:error', 'an argument of type %s: a number, text, a matrix or a cell array', class(v));
end
end

% a cell of the result: a number, text, or [] (empty); an error cell is an error
function v = from_java(x)
if isempty(x)
    v = [];
elseif isnumeric(x)
    v = double(x);
elseif ischar(x)
    v = x;
elseif isjava(x)
    c = class(x);
    if strcmp(c, 'java.lang.String')
        v = char(x);
    elseif strcmp(c, 'site.qnative.ErrorCell')
        error('qnative:error', '%s', char(javaMethod('why', x)));
    else
        v = javaMethod('doubleValue', x);
    end
else
    v = x;
end
end
