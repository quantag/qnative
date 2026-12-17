// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// QNative for Godot: a GDExtension with the QNative functions (bindings/core on libqarm) as static methods of the
// class QNative, for GDScript:
//
//   var counts = QNative.counts("h 0; cx 0 1", 1000)           # {"00": 507, "11": 493}
//   var h2 = QNative.vqe("II -0.33240425; IZ 0.39793742; ZI -0.39793742; ZZ -0.0112801; XX 0.1809312",
//                        "ry 0 p0; x 1; cx 0 1")               # {"energy": -1.137306, "parameters": [...]}
//   var task = QNative.run(func(): return QNative.counts("h 0; cx 0 1", 1000))
//   var counts = await task.done                              # on a worker thread; done comes on the main thread
//
// The names, arguments, defaults and messages are the core's, as in Excel, SQL, C# and JavaScript. An optional
// argument given as 0, 0.0 or "" is left out (the core's default). A call that cannot run gives an empty value
// (0, "", {}, []), says why with push_error, and QNative.last_error() has the reason; "" after a call that ran.
// libqarm runs one call at a time: calls from several threads take turns.
#include <godot_cpp/classes/object.hpp>
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/classes/worker_thread_pool.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/godot.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

#include <cstdio>
#include <deque>
#include <mutex>
#include <string>
#include <vector>

extern "C" {
#include "qnative_core.h"
}

using namespace godot;

namespace {

std::mutex gate;                                  // libqarm: one call at a time
bool ready = false;
thread_local std::string last_error_text;

// ---------------------------------------------------------------- Godot values to the core's arguments
struct Arguments {
    std::deque<std::vector<qn_cell>> cells;       // a deque: an argument's cells stay where they are
    std::deque<std::string> texts;
    std::vector<qn_arg> args;
    std::vector<bool> given;

    qn_cell cell(const Variant &v) {
        qn_cell c = {QN_NONE, 0, nullptr};
        switch (v.get_type()) {
        case Variant::NIL: break;
        case Variant::BOOL: c.kind = QN_NUM; c.num = bool(v) ? 1 : 0; break;
        case Variant::INT: c.kind = QN_NUM; c.num = double(int64_t(v)); break;
        case Variant::FLOAT: c.kind = QN_NUM; c.num = double(v); break;
        default:
            texts.push_back(std::string(String(v).utf8().get_data()));
            c.kind = QN_TEXT;
            c.text = texts.back().c_str();
        }
        return c;
    }

    static bool is_list(const Variant &v) {
        switch (v.get_type()) {
        case Variant::ARRAY: case Variant::PACKED_BYTE_ARRAY: case Variant::PACKED_INT32_ARRAY:
        case Variant::PACKED_INT64_ARRAY: case Variant::PACKED_FLOAT32_ARRAY: case Variant::PACKED_FLOAT64_ARRAY:
        case Variant::PACKED_STRING_ARRAY: return true;
        default: return false;
        }
    }

    // nil: left out. A number, a string, a bool: one value. An array of values: one row; an array of arrays: rows
    // (a short row ends with empty cells). column: an array of values as one column.
    void add(const Variant &v, bool column = false) {
        qn_arg a = {nullptr, 0, 0, 0};
        if (v.get_type() == Variant::NIL) {
            args.push_back(a);
            given.push_back(false);
            return;
        }
        cells.emplace_back();
        std::vector<qn_cell> &g = cells.back();
        if (is_list(v)) {
            Array list = v;                           // a packed array becomes an Array of its values
            bool rows = list.size() > 0;
            for (int i = 0; i < list.size() && rows; i++) rows = is_list(list[i]);
            if (rows) {
                int width = 0;
                for (int i = 0; i < list.size(); i++) width = std::max(width, int(Array(list[i]).size()));
                for (int i = 0; i < list.size(); i++) {
                    Array row = list[i];
                    for (int j = 0; j < width; j++) g.push_back(j < row.size() ? cell(row[j]) : qn_cell{QN_NONE, 0, nullptr});
                }
                a.rows = list.size();
                a.cols = width;
            } else {
                for (int i = 0; i < list.size(); i++) g.push_back(cell(list[i]));
                a.rows = column ? list.size() : 1;
                a.cols = column ? 1 : list.size();
            }
            a.grid = 1;
        } else {
            g.push_back(cell(v));
            a.rows = a.cols = 1;
        }
        a.c = g.data();
        args.push_back(a);
        given.push_back(true);
    }
};

int function_index(const String &name) {
    String n = name.to_upper();
    for (int f = 0; f < qn_function_count; f++)
        if (n == String(qn_functions[f].name)) return f;
    return -1;
}

Variant cell_value(const qn_cell &c) {
    switch (c.kind) {
    case QN_NUM: return c.num;
    case QN_TEXT: return String::utf8(c.text ? c.text : "");
    case QN_ERROR: return String(c.num == 1 ? "#NUM!" : "#VALUE!");   // 1: no memory; 0: a value that cannot be used
    default: return Variant();
    }
}

void fail(const std::string &why) {
    last_error_text = why;
    UtilityFunctions::push_error(String("QNative: ") + String::utf8(why.c_str()));
}

// a call: ok and its rows (each an Array of cells), or not ok, the reason in last_error_text
bool qcall(int f, Arguments &a, Array &rows) {
    last_error_text.clear();
    rows.clear();
    if (f < 0) {
        fail("there is no such function");
        return false;
    }
    if (int(a.args.size()) > qn_functions[f].nargs) {
        fail(std::string(qn_functions[f].name) + " takes " + std::to_string(qn_functions[f].nargs) + " arguments");
        return false;
    }
    const qn_arg *ptrs[QN_MAX_ARGS] = {nullptr};
    for (size_t i = 0; i < a.args.size(); i++) ptrs[i] = a.given[i] ? &a.args[i] : nullptr;
    qn_result r;
    int ok;
    {
        std::lock_guard<std::mutex> lock(gate);
        if (!ready) {
            qn_init("Godot", nullptr, nullptr);
            ready = true;
        }
        ok = qn_call(f, ptrs, &r);
    }
    if (ok) {
        for (int i = 0; i < r.rows; i++) {
            Array row;
            for (int j = 0; j < r.cols; j++) row.push_back(cell_value(r.c[i * r.cols + j]));
            rows.push_back(row);
        }
    } else {
        fail(r.error[0] ? r.error : "out of memory");
    }
    qn_free(&r);
    return ok;
}

bool qcall(int f, std::initializer_list<Variant> args, Array &rows, int column = -1) {
    Arguments a;
    int i = 0;
    for (const Variant &v : args) a.add(v, i++ == column);
    return qcall(f, a, rows);
}

// an optional argument: 0, 0.0 and "" are left out
Variant opt(int64_t v) { return v ? Variant(v) : Variant(); }
Variant opt(double v) { return v != 0 ? Variant(v) : Variant(); }
Variant opt(const String &v) { return v.is_empty() ? Variant() : Variant(v); }
Variant opt_list(const Variant &v) { return Arguments::is_list(v) && Array(v).is_empty() ? Variant() : v; }

double num(const Variant &v) { return v.get_type() == Variant::FLOAT || v.get_type() == Variant::INT ? double(v) : 0.0; }

std::string number_text(double x) {
    char b[40];
    std::snprintf(b, sizeof b, "%.17g", x);
    return b;
}

}  // namespace

// ---------------------------------------------------------------- QNativeTask: a call on a worker thread
class QNativeTask : public RefCounted {
    GDCLASS(QNativeTask, RefCounted)

    Callable work;
    Variant result;
    String error;
    bool finished = false;
    Ref<QNativeTask> self;                         // alive while it runs, though nothing else holds it

protected:
    static void _bind_methods() {
        ClassDB::bind_method(D_METHOD("is_done"), &QNativeTask::is_done);
        ClassDB::bind_method(D_METHOD("get_result"), &QNativeTask::get_result);
        ClassDB::bind_method(D_METHOD("get_error"), &QNativeTask::get_error);
        ClassDB::bind_method(D_METHOD("_run"), &QNativeTask::_run);
        ClassDB::bind_method(D_METHOD("_finish", "result", "error"), &QNativeTask::_finish);
        ADD_SIGNAL(MethodInfo("done", PropertyInfo(Variant::NIL, "result", PROPERTY_HINT_NONE, "",
                                                   PROPERTY_USAGE_NIL_IS_VARIANT)));
    }

public:
    void start(const Callable &c) {
        work = c;
        self = Ref<QNativeTask>(this);
        WorkerThreadPool::get_singleton()->add_task(Callable(this, "_run"), false, "QNative");
    }
    void _run() {
        Variant r = work.callv(Array());
        call_deferred("_finish", r, String::utf8(last_error_text.c_str()));
    }
    void _finish(const Variant &r, const String &why) {
        result = r;
        error = why;
        finished = true;
        work = Callable();
        Ref<QNativeTask> keep = self;              // emit before the last reference can go
        self.unref();
        emit_signal("done", result);
    }
    bool is_done() const { return finished; }
    Variant get_result() const { return result; }
    String get_error() const { return error; }
};

// ---------------------------------------------------------------- QNative: the functions
class QNative : public Object {
    GDCLASS(QNative, Object)

protected:
    static void _bind_methods();

public:
    static String last_error() { return String::utf8(last_error_text.c_str()); }

    static Array functions() {
        Array out;
        for (int f = 0; f < qn_function_count; f++) {
            Dictionary d;
            d["name"] = String(qn_functions[f].name);
            d["args"] = String(qn_functions[f].args);
            d["help"] = String::utf8(qn_functions[f].help);
            out.push_back(d);
        }
        return out;
    }

    static Array call_function(const String &name, const Array &args) {
        Arguments a;
        for (int i = 0; i < args.size(); i++) a.add(args[i]);
        Array rows;
        qcall(function_index(name), a, rows);
        return rows;
    }

    static Ref<QNativeTask> run(const Callable &work) {
        Ref<QNativeTask> t;
        t.instantiate();
        t->start(work);
        return t;
    }

    static String info(const String &backend) {
        Array r;
        return qcall(QN_F_NATIVE, {opt(backend)}, r) && r.size() ? String(Array(r[0])[0]) : String();
    }

    static PackedFloat64Array random(int64_t count, const String &backend) {
        Array r;
        PackedFloat64Array out;
        if (qcall(QN_F_RAND, {count, int64_t(1), opt(backend)}, r))
            for (int i = 0; i < r.size(); i++) out.push_back(num(Array(r[i])[0]));
        return out;
    }

    static Dictionary counts(const String &circuit, int64_t shots, const String &backend) {
        Array r;
        Dictionary out;
        if (qcall(QN_F_COUNTS, {circuit, opt(shots), opt(backend)}, r))
            for (int i = 0; i < r.size(); i++) {
                Array row = r[i];
                if (row[0].get_type() == Variant::STRING && !String(row[0]).is_empty())
                    out[row[0]] = int64_t(num(row[1]));
            }
        return out;
    }

    static PackedInt64Array counts_of(const String &circuit, const PackedStringArray &outcomes, int64_t shots,
                                      const String &backend) {
        Array r;
        PackedInt64Array out;
        if (qcall(QN_F_COUNTS, {circuit, opt(shots), opt(backend), outcomes}, r, 3))
            for (int i = 0; i < r.size(); i++) out.push_back(int64_t(num(Array(r[i])[0])));
        return out;
    }

    static double energy(const String &hamiltonian, const String &ansatz, const PackedFloat64Array &parameters,
                         int64_t shots, const String &backend) {
        Array r;
        return qcall(QN_F_ENERGY, {hamiltonian, ansatz, opt_list(parameters), opt(shots), opt(backend)}, r) && r.size()
                   ? num(Array(r[0])[0]) : 0.0;
    }

    static PackedFloat64Array energies(const String &hamiltonian, const String &ansatz, const Array &parameter_rows,
                                       int64_t shots, const String &backend) {
        Array r;
        PackedFloat64Array out;
        if (qcall(QN_F_ENERGY, {hamiltonian, ansatz, parameter_rows, opt(shots), opt(backend)}, r))
            for (int i = 0; i < r.size(); i++) out.push_back(num(Array(r[i])[0]));
        return out;
    }

    static Dictionary vqe(const String &hamiltonian, const String &ansatz, const PackedFloat64Array &start,
                          const String &backend, int64_t iterations) {
        Array r;
        Dictionary out;
        if (qcall(QN_F_VQE, {hamiltonian, ansatz, opt_list(start), opt(backend), opt(iterations)}, r) && r.size()) {
            Array row = r[0];
            PackedFloat64Array p;
            for (int j = 1; j < row.size(); j++)
                if (row[j].get_type() == Variant::FLOAT) p.push_back(double(row[j]));
            out["energy"] = num(row[0]);
            out["parameters"] = p;
        }
        return out;
    }

    static PackedFloat64Array evolve(const String &hamiltonian, const String &observable, const PackedFloat64Array &times,
                                     const String &initial, double accuracy, const String &backend) {
        Array r;
        PackedFloat64Array out;
        if (qcall(QN_F_EVOLVE, {hamiltonian, observable, times, opt(initial), opt(accuracy), opt(backend)}, r) && r.size()) {
            Array row = r[0];
            for (int j = 0; j < row.size() && j < times.size(); j++) out.push_back(num(row[j]));
        }
        return out;
    }

    static Dictionary qaoa(const Variant &cost, int64_t layers, int64_t shots, const String &backend, int64_t iterations) {
        Array r;
        Dictionary out;
        if (qcall(QN_F_QAOA, {cost, opt(layers), opt(shots), opt(backend), opt(iterations)}, r) && r.size()) {
            Array row = r[0];
            String bits = row[0];
            PackedInt32Array ones;
            for (int i = 0; i < bits.length(); i++)
                if (bits[bits.length() - 1 - i] == '1') ones.push_back(i);
            out["bits"] = bits;
            out["cost"] = num(row[1]);
            out["share"] = num(row[2]);
            out["mean"] = num(row[3]);
            out["ones"] = ones;
        }
        return out;
    }

    static Dictionary molecule(const Variant &geometry, const String &options, int64_t charge, int64_t multiplicity,
                               int64_t electrons, int64_t orbitals) {
        Array h, facts;
        Dictionary out;
        String info_options = (options + String(" info")).strip_edges();
        if (!qcall(QN_F_MOLECULE, {geometry, opt(options), charge, opt(multiplicity), opt(electrons), opt(orbitals)}, h) ||
            !qcall(QN_F_MOLECULE, {geometry, info_options, charge, opt(multiplicity), opt(electrons), opt(orbitals)}, facts))
            return out;
        std::string text;
        for (int i = 0; i < h.size(); i++) {
            Array row = h[i];
            if (i) text += "; ";
            text += std::string(String(row[0]).utf8().get_data()) + " " + number_text(num(row[1]));
        }
        out["hamiltonian"] = String::utf8(text.c_str());
        out["terms"] = int64_t(h.size());
        for (int i = 0; i < facts.size(); i++) {
            Array row = facts[i];
            String key = String(row[0]).to_lower().replace(" ", "_").replace("-", "_");
            out[key] = row[1];
        }
        return out;
    }

    static String uccsd(int64_t electrons, int64_t orbitals, const String &mapping, int64_t multiplicity,
                        const String &excitations) {
        Array r;
        String out;
        if (qcall(QN_F_UCCSD, {electrons, orbitals, opt(mapping), opt(multiplicity), opt(excitations)}, r))
            for (int i = 0; i < r.size(); i++) out += (i ? "; " : "") + String(Array(r[i])[0]);
        return out;
    }

    static Dictionary qec(const String &code, int64_t distance, const Variant &noise, int64_t rounds, int64_t shots) {
        Array r;
        Dictionary out;
        if (qcall(QN_F_QEC, {code, distance, opt(rounds), noise, opt(shots)}, r) && r.size()) {
            Array row = r[0];
            out["rate"] = num(row[0]);
            out["standard_error"] = num(row[1]);
        }
        return out;
    }
};

void QNative::_bind_methods() {
    const StringName c = "QNative";
    ClassDB::bind_static_method(c, D_METHOD("last_error"), &QNative::last_error);
    ClassDB::bind_static_method(c, D_METHOD("functions"), &QNative::functions);
    ClassDB::bind_static_method(c, D_METHOD("call_function", "name", "args"), &QNative::call_function, DEFVAL(Array()));
    ClassDB::bind_static_method(c, D_METHOD("run", "work"), &QNative::run);
    ClassDB::bind_static_method(c, D_METHOD("info", "backend"), &QNative::info, DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("random", "count", "backend"), &QNative::random, DEFVAL(1), DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("counts", "circuit", "shots", "backend"), &QNative::counts, DEFVAL(1000),
                                DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("counts_of", "circuit", "outcomes", "shots", "backend"), &QNative::counts_of,
                                DEFVAL(1000), DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("energy", "hamiltonian", "ansatz", "parameters", "shots", "backend"),
                                &QNative::energy, DEFVAL(PackedFloat64Array()), DEFVAL(0), DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("energies", "hamiltonian", "ansatz", "parameter_rows", "shots", "backend"),
                                &QNative::energies, DEFVAL(0), DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("vqe", "hamiltonian", "ansatz", "start", "backend", "iterations"),
                                &QNative::vqe, DEFVAL(PackedFloat64Array()), DEFVAL(""), DEFVAL(0));
    ClassDB::bind_static_method(c, D_METHOD("evolve", "hamiltonian", "observable", "times", "initial", "accuracy", "backend"),
                                &QNative::evolve, DEFVAL(""), DEFVAL(0.0), DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("qaoa", "cost", "layers", "shots", "backend", "iterations"), &QNative::qaoa,
                                DEFVAL(0), DEFVAL(0), DEFVAL(""), DEFVAL(0));
    ClassDB::bind_static_method(c, D_METHOD("molecule", "geometry", "options", "charge", "multiplicity", "electrons",
                                            "orbitals"),
                                &QNative::molecule, DEFVAL(""), DEFVAL(0), DEFVAL(0), DEFVAL(0), DEFVAL(0));
    ClassDB::bind_static_method(c, D_METHOD("uccsd", "electrons", "orbitals", "mapping", "multiplicity", "excitations"),
                                &QNative::uccsd, DEFVAL(""), DEFVAL(0), DEFVAL(""));
    ClassDB::bind_static_method(c, D_METHOD("qec", "code", "distance", "noise", "rounds", "shots"), &QNative::qec,
                                DEFVAL(0.01), DEFVAL(0), DEFVAL(0));
}

// ---------------------------------------------------------------- the extension's entry
static void initialize(ModuleInitializationLevel level) {
    if (level != MODULE_INITIALIZATION_LEVEL_SCENE) return;
    GDREGISTER_CLASS(QNativeTask);
    GDREGISTER_CLASS(QNative);
}

static void uninitialize(ModuleInitializationLevel) {}

extern "C" GDExtensionBool GDE_EXPORT qnative_library_init(GDExtensionInterfaceGetProcAddress get_proc_address,
                                                           GDExtensionClassLibraryPtr library,
                                                           GDExtensionInitialization *init) {
    GDExtensionBinding::InitObject o(get_proc_address, library, init);
    o.register_initializer(initialize);
    o.register_terminator(uninitialize);
    o.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
    return o.init();
}
