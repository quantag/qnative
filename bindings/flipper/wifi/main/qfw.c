/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * QNative for Flipper Zero, the WiFi board's side (qfw.h): the circuit compiled for a chain of an IBM device's
 * qubits, the Sampler job over IBM Quantum's REST API, and the Flipper's requests. */
#include "qfw.h"
#include <ctype.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const int QFW_HERON_CHAIN[QFW_MAX_QUBITS] = {
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 19, 35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22,
    21, 36, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 59, 75, 74, 73, 72, 71, 70, 69, 68, 67, 66, 65,
    64, 63, 62, 61, 76, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 99, 115, 114, 113, 112, 111, 110,
    109, 108, 107, 106, 105, 104, 103, 102, 101, 116, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133,
    134, 135, 139, 155, 154, 153, 152, 151, 150, 149, 148, 147, 146, 145, 144, 143, 142, 141, 140};

/* ---- a text that grows ---- */

typedef struct {
    char *s;
    size_t n, cap;
    int failed;
} buf;

static void add(buf *b, const char *fmt, ...)
{
    char one[160];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(one, sizeof one, fmt, ap);
    va_end(ap);
    if (n < 0 || b->failed) return;
    if ((size_t)n >= sizeof one) n = sizeof one - 1;
    if (b->n + (size_t)n + 1 > b->cap) {
        size_t cap = b->cap ? b->cap * 2 : 1024;
        while (cap < b->n + (size_t)n + 1) cap *= 2;
        char *s = realloc(b->s, cap);
        if (!s) {
            b->failed = 1;
            return;
        }
        b->s = s, b->cap = cap;
    }
    memcpy(b->s + b->n, one, (size_t)n + 1);
    b->n += (size_t)n;
}

/* ---- the algorithms ---- */

/* bit i of the secret of bv: 1 except on every third qubit */
static int bv_bit(int i)
{
    return i % 3 != 1;
}

void qfw_bv_secret(int n, char *out)
{
    for (int i = 0; i < n - 1; i++) out[n - 2 - i] = bv_bit(i) ? '1' : '0';
    out[n > 1 ? n - 1 : 0] = 0;
}

char *qfw_algorithm(const char *name, int n, char *err, size_t errlen)
{
    buf b = {0};
    if (n < 2 || n > QFW_MAX_QUBITS) {
        snprintf(err, errlen, "%d qubits: from 2 to %d", n, QFW_MAX_QUBITS);
        return NULL;
    }
    if (!strcmp(name, "ghz")) {
        add(&b, "h 0");
        for (int q = 1; q < n; q++) add(&b, "; cx %d %d", q - 1, q);
    } else if (!strcmp(name, "bv")) { /* f on the last qubit; the nearest qubit of the secret first, so that on a
                                         line f's qubit walks along the others */
        add(&b, "x %d; h 0-%d", n - 1, n - 1);
        for (int q = n - 2; q >= 0; q--)
            if (bv_bit(q)) add(&b, "; cx %d %d", q, n - 1);
        add(&b, "; h 0-%d", n - 1);
    } else if (!strcmp(name, "random")) {
        add(&b, "h 0-%d", n - 1);
    } else {
        snprintf(err, errlen, "unknown algorithm \"%.20s\": ghz, bv or random", name);
        return NULL;
    }
    if (b.failed) {
        free(b.s);
        snprintf(err, errlen, "out of memory");
        return NULL;
    }
    return b.s;
}

/* ---- the compiler ---- */

#define PI 3.14159265358979323846

typedef struct {
    buf out;
    const int *chain;
    int n;                        /* logical qubits */
    int at[QFW_MAX_QUBITS];       /* the chain's position of each logical qubit */
    int who[QFW_MAX_QUBITS];      /* the logical qubit at each position */
    char h[QFW_MAX_QUBITS];       /* a Hadamard not written yet, at each position: two of them are none */
    int twoq;
} comp;

static void flush(comp *c, int p)
{
    if (c->h[p]) add(&c->out, "rz(pi/2) $%d;\nsx $%d;\nrz(pi/2) $%d;\n", c->chain[p], c->chain[p], c->chain[p]);
    c->h[p] = 0;
}

static void phys_h(comp *c, int p)
{
    c->h[p] ^= 1;
}

static void phys_rz(comp *c, int p, const char *angle)
{
    flush(c, p);
    add(&c->out, "rz(%s) $%d;\n", angle, c->chain[p]);
}

static void phys_gate(comp *c, int p, const char *name)
{
    flush(c, p);
    add(&c->out, "%s $%d;\n", name, c->chain[p]);
}

/* cz on neighbours of the chain */
static void phys_cz(comp *c, int p, int q)
{
    flush(c, p), flush(c, q);
    add(&c->out, "cz $%d, $%d;\n", c->chain[p], c->chain[q]);
    c->twoq++;
}

static void phys_cx(comp *c, int control, int target)
{
    phys_h(c, target);
    phys_cz(c, control, target);
    phys_h(c, target);
}

/* the qubits at positions p and p + 1 change places */
static void phys_swap(comp *c, int p)
{
    phys_cx(c, p, p + 1), phys_cx(c, p + 1, p), phys_cx(c, p, p + 1);
    int a = c->who[p], b = c->who[p + 1];
    c->who[p] = b, c->who[p + 1] = a;
    c->at[a] = p + 1, c->at[b] = p;
}

/* brings logical a and b next to each other: the one further along the chain walks to the other */
static void together(comp *c, int a, int b)
{
    int lo = c->at[a] < c->at[b] ? a : b, hi = lo == a ? b : a;
    while (c->at[hi] > c->at[lo] + 1) phys_swap(c, c->at[hi] - 1);
}

static void cz(comp *c, int a, int b)
{
    together(c, a, b);
    phys_cz(c, c->at[a], c->at[b]);
}

static void cx(comp *c, int a, int b)
{
    together(c, a, b);
    phys_cx(c, c->at[a], c->at[b]);
}

static int one_qubit(comp *c, const char *g, int q)
{
    int p = c->at[q];
    if (!strcmp(g, "h")) phys_h(c, p);
    else if (!strcmp(g, "x")) phys_gate(c, p, "x");
    else if (!strcmp(g, "y")) phys_rz(c, p, "pi"), phys_gate(c, p, "x"); /* Y is X after Z, but for a phase */
    else if (!strcmp(g, "z")) phys_rz(c, p, "pi");
    else if (!strcmp(g, "s")) phys_rz(c, p, "pi/2");
    else if (!strcmp(g, "sdg")) phys_rz(c, p, "-pi/2");
    else if (!strcmp(g, "t")) phys_rz(c, p, "pi/4");
    else if (!strcmp(g, "tdg")) phys_rz(c, p, "-pi/4");
    else if (!strcmp(g, "sx")) phys_gate(c, p, "sx");
    else return 0;
    return 1;
}

static int is_rotation(const char *g)
{
    return g[0] == 'r' && (g[1] == 'x' || g[1] == 'y' || g[1] == 'z') && !g[2];
}

/* rx, ry or rz by an angle in radians. As IBM's devices take it: U(a, f, l) = rz(f + pi) sx rz(a + pi) sx rz(l),
 * with ry(a) = U(a, 0, 0) and rx(a) = U(a, -pi/2, pi/2) */
static void rotation(comp *c, char axis, int q, double a)
{
    char angle[32];
    int p = c->at[q];
    if (axis == 'z') {
        snprintf(angle, sizeof angle, "%.7f", a);
        phys_rz(c, p, angle);
        return;
    }
    if (axis == 'x') phys_rz(c, p, "pi/2");
    phys_gate(c, p, "sx");
    snprintf(angle, sizeof angle, "%.7f", a + PI);
    phys_rz(c, p, angle);
    phys_gate(c, p, "sx");
    phys_rz(c, p, axis == 'x' ? "pi/2" : "pi");
}

/* the gate g on the operands, or 0: not a gate, or not its operands (why) */
static int gate(comp *c, const char *g, const int *q, int count, double angle, char *err, size_t errlen)
{
    if (is_rotation(g)) {
        for (int i = 0; i < count; i++) rotation(c, g[1], q[i], angle);
        return 1;
    }
    int two = !strcmp(g, "cx") || !strcmp(g, "cnot") || !strcmp(g, "cz") || !strcmp(g, "swap");
    int three = !strcmp(g, "ccx") || !strcmp(g, "toffoli");
    if (two || three) {
        int want = two ? 2 : 3;
        if (count != want || q[0] == q[1] || (three && (q[2] == q[0] || q[2] == q[1]))) {
            snprintf(err, errlen, "%s takes %d different qubits", g, want);
            return 0;
        }
        if (!strcmp(g, "cz")) cz(c, q[0], q[1]);
        else if (!strcmp(g, "swap")) cx(c, q[0], q[1]), cx(c, q[1], q[0]), cx(c, q[0], q[1]);
        else if (two) cx(c, q[0], q[1]);
        else { /* a Toffoli gate of 6 cx and 7 T gates */
            int a = q[0], b = q[1], t = q[2];
            one_qubit(c, "h", t), cx(c, b, t), one_qubit(c, "tdg", t), cx(c, a, t), one_qubit(c, "t", t), cx(c, b, t);
            one_qubit(c, "tdg", t), cx(c, a, t), one_qubit(c, "t", b), one_qubit(c, "t", t), one_qubit(c, "h", t);
            cx(c, a, b), one_qubit(c, "t", a), one_qubit(c, "tdg", b), cx(c, a, b);
        }
        return 1;
    }
    for (int i = 0; i < count; i++)
        if (!one_qubit(c, g, q[i])) {
            snprintf(err, errlen, "unknown gate \"%.20s\"", g);
            return 0;
        }
    if (!count) {
        snprintf(err, errlen, "%.20s: no qubit", g);
        return 0;
    }
    return 1;
}

/* an angle as QNative writes numbers: 0.5, -2, 1e-3, or with pi: pi, -pi/2, 2*pi, 3*pi/4. 1 when the text is one */
static int angle_of(const char *s, size_t len, double *angle)
{
    char text[40], *end;
    if (!len || len >= sizeof text) return 0;
    for (size_t i = 0; i < len; i++) text[i] = (char)tolower((unsigned char)s[i]);
    text[len] = 0;
    char *p = text, *pi = strstr(text, "pi");
    double v = 1;
    if (!pi) {
        v = strtod(text, &end);
        if (end == text || *end) return 0;
    } else {
        if (*p == '-') v = -1, p++;
        else if (*p == '+') p++;
        if (p != pi) { /* a factor: 2*pi or 2pi */
            v *= strtod(p, &end);
            if (end == p || (*end == '*' ? end + 1 : end) != pi) return 0;
        }
        v *= PI;
        if (pi[2] == '/') {
            double d = strtod(pi + 3, &end);
            if (end == pi + 3 || *end || d == 0) return 0;
            v /= d;
        } else if (pi[2]) return 0;
    }
    if (v != v || v > 1000 || v < -1000) return 0;
    *angle = v;
    return 1;
}

/* a statement's words: the gate's name in lower case and its qubits (a range a-b gives each), and after the qubit
 * of rx, ry and rz the angle; the qubits' count, or -1 (err) */
static int statement(const char *s, size_t len, char *name, size_t namelen, int *q, int max, double *angle, char *err,
                     size_t errlen)
{
    size_t i = 0, k = 0;
    int count = 0;
    while (i < len && isspace((unsigned char)s[i])) i++;
    for (; i < len && !isspace((unsigned char)s[i]); i++)
        if (k + 1 < namelen) name[k++] = (char)tolower((unsigned char)s[i]);
    name[k] = 0;
    while (i < len) {
        while (i < len && (isspace((unsigned char)s[i]) || s[i] == ',')) i++;
        if (i == len) break;
        if (count && is_rotation(name)) { /* the rest is the angle */
            size_t end = len;
            while (end > i && isspace((unsigned char)s[end - 1])) end--;
            if (!angle_of(s + i, end - i, angle)) {
                snprintf(err, errlen, "%s: \"%.10s\" is not an angle", name, s + i);
                return -1;
            }
            return -2 - count; /* the qubits, and an angle with them */
        }
        if (!isdigit((unsigned char)s[i])) {
            snprintf(err, errlen, "%s: \"%.10s\" is not a qubit", name, s + i);
            return -1;
        }
        int a = 0, b;
        for (; i < len && isdigit((unsigned char)s[i]); i++) a = a < 100000 ? a * 10 + (s[i] - '0') : a;
        b = a;
        if (i < len && s[i] == '-') {
            for (b = 0, i++; i < len && isdigit((unsigned char)s[i]); i++) b = b < 100000 ? b * 10 + (s[i] - '0') : b;
            if (b < a) {
                snprintf(err, errlen, "%s: the range %d-%d", name, a, b);
                return -1;
            }
        }
        for (int v = a; v <= b; v++) {
            if (count == max || v >= QFW_MAX_QUBITS) {
                snprintf(err, errlen, "qubit %d: at most %d qubits", v, QFW_MAX_QUBITS);
                return -1;
            }
            q[count++] = v;
        }
    }
    if (is_rotation(name)) {
        snprintf(err, errlen, "%s takes a qubit and an angle", name);
        return -1;
    }
    return count;
}

char *qfw_compile(const char *text, const int *chain, int chain_len, int *qubits, int *twoq, char *err, size_t errlen)
{
    static const char *const NONE = "no gates in the circuit";
    comp *c = calloc(1, sizeof *c);
    int *q = malloc(sizeof *q * QFW_MAX_QUBITS);
    char name[24];
    char *result = NULL;
    if (!c || !q) {
        snprintf(err, errlen, "out of memory");
        goto done;
    }
    /* the qubits first: the highest one named */
    int n = 0, statements = 0;
    for (const char *s = text; *s;) {
        size_t len = strcspn(s, ";\n");
        double angle = 0;
        int count = statement(s, len, name, sizeof name, q, QFW_MAX_QUBITS, &angle, err, errlen);
        if (count == -1) goto done;
        if (count < 0) count = -2 - count;
        for (int i = 0; i < count; i++)
            if (q[i] + 1 > n) n = q[i] + 1;
        statements += name[0] != 0;
        s += len + (s[len] != 0);
    }
    if (!statements) {
        snprintf(err, errlen, "%s", NONE);
        goto done;
    }
    if (n > chain_len) {
        snprintf(err, errlen, "%d qubits, the chain has %d", n, chain_len);
        goto done;
    }
    c->chain = chain, c->n = n;
    for (int i = 0; i < n; i++) c->at[i] = c->who[i] = i;
    add(&c->out, "OPENQASM 3.0;\ninclude \"stdgates.inc\";\nbit[%d] c;\n", n);
    for (const char *s = text; *s;) {
        size_t len = strcspn(s, ";\n");
        double angle = 0;
        int count = statement(s, len, name, sizeof name, q, QFW_MAX_QUBITS, &angle, err, errlen);
        if (count < 0) count = -2 - count;
        if (name[0] && !gate(c, name, q, count, angle, err, errlen)) goto done;
        s += len + (s[len] != 0);
    }
    for (int p = 0; p < n; p++) flush(c, p);
    for (int i = 0; i < n; i++) add(&c->out, "c[%d] = measure $%d;\n", i, chain[c->at[i]]);
    if (c->out.failed) {
        snprintf(err, errlen, "out of memory");
        goto done;
    }
    result = c->out.s, c->out.s = NULL;
    *qubits = n;
    if (twoq) *twoq = c->twoq;
done:
    if (c) free(c->out.s);
    free(c);
    free(q);
    return result;
}

/* ---- IBM Quantum ---- */

#define API_VERSION "2026-04-15"

/* the text value of the first "key" in a JSON text: 1 when there is one that fits */
static int json_text(const char *json, const char *key, char *out, size_t len)
{
    char find[48];
    snprintf(find, sizeof find, "\"%s\"", key);
    for (const char *p = json; (p = strstr(p, find)); p++) {
        const char *v = p + strlen(find);
        while (isspace((unsigned char)*v)) v++;
        if (*v++ != ':') continue;
        while (isspace((unsigned char)*v)) v++;
        if (*v++ != '"') continue;
        size_t k = 0;
        for (; *v && *v != '"'; v++) {
            if (*v == '\\' && v[1]) v++;
            if (k + 1 < len) out[k++] = *v;
            else return 0;
        }
        out[k] = 0;
        return 1;
    }
    return 0;
}

/* why a request failed: the API's message, or the start of its answer */
static void api_error(const char *what, int status, const char *resp, char *err, size_t errlen)
{
    char msg[160] = "";
    if (resp && !json_text(resp, "message", msg, sizeof msg) && !json_text(resp, "errorMessage", msg, sizeof msg))
        snprintf(msg, sizeof msg, "%.150s", resp);
    snprintf(err, errlen, "%s: HTTP %d %s", what, status, msg);
}

static void base_url(const qfw_ibm *ibm, char *out, size_t len)
{
    if (ibm->api_url) {
        snprintf(out, len, "%s", ibm->api_url);
        return;
    }
    char region[32] = "us-east"; /* the CRN's 6th field */
    const char *p = ibm->crn;
    for (int f = 0; f < 5 && p; f++) p = strchr(p, ':') ? strchr(p, ':') + 1 : NULL;
    if (p) {
        size_t n = strcspn(p, ":");
        if (n && n < sizeof region) memcpy(region, p, n), region[n] = 0;
    }
    if (!strcmp(region, "us-east")) snprintf(out, len, "https://quantum.cloud.ibm.com/api/v1");
    else snprintf(out, len, "https://%s.quantum.cloud.ibm.com/api/v1", region);
}

/* IBM Cloud IAM: the API key for a bearer token (malloc'd), or NULL (err) */
static char *token(const qfw_ibm *ibm, char *err, size_t errlen)
{
    buf body = {0};
    char url[300], *resp = NULL, *tok = NULL;
    add(&body, "grant_type=urn%%3Aibm%%3Aparams%%3Aoauth%%3Agrant-type%%3Aapikey&apikey=");
    for (const char *p = ibm->apikey; *p; p++) {
        if (isalnum((unsigned char)*p) || strchr("-_.~", *p)) add(&body, "%c", *p);
        else add(&body, "%%%02X", (unsigned char)*p);
    }
    snprintf(url, sizeof url, "%s/identity/token", ibm->iam_url ? ibm->iam_url : "https://iam.cloud.ibm.com");
    int st = body.failed ? -1 : ibm->http(ibm->ctx, "POST", url, "Content-Type: application/x-www-form-urlencoded\r\n",
                                          body.s, &resp, err, errlen);
    free(body.s);
    if (st == 200 && resp) {
        size_t len = strlen(resp) + 1;
        tok = malloc(len);
        if (!tok || !json_text(resp, "access_token", tok, len)) {
            free(tok), tok = NULL;
            snprintf(err, errlen, "IBM Cloud IAM: no access token in the answer");
        }
    } else if (st > 0) api_error("IBM Cloud IAM (is the key an IBM Quantum API key?)", st, resp, err, errlen);
    else if (body.failed) snprintf(err, errlen, "out of memory");
    free(resp);
    return tok;
}

/* a request to the Qiskit Runtime API: the status and *resp */
static int api(const qfw_ibm *ibm, const char *tok, const char *method, const char *path, const char *body, char **resp,
               char *err, size_t errlen)
{
    char url[400];
    base_url(ibm, url, sizeof url);
    snprintf(url + strlen(url), sizeof url - strlen(url), "%s", path);
    size_t len = strlen(tok) + strlen(ibm->crn) + 200;
    char *headers = malloc(len);
    if (!headers) {
        snprintf(err, errlen, "out of memory");
        return -1;
    }
    snprintf(headers, len, "Authorization: Bearer %s\r\nService-CRN: %s\r\nIBM-API-Version: " API_VERSION "\r\n%s", tok,
             ibm->crn, body ? "Content-Type: application/json\r\n" : "");
    int st = ibm->http(ibm->ctx, method, url, headers, body, resp, err, errlen);
    free(headers);
    return st;
}

/* the hex strings of "samples" as rows of bytes, bit k the qubit k: the rows, or -1 */
static int samples_of(const char *json, int bytes, int max, uint8_t *rows)
{
    const char *p = strstr(json, "\"samples\"");
    if (!p || !(p = strchr(p, '['))) return -1;
    int n = 0;
    for (p++; *p && *p != ']';) {
        if (*p != '"') {
            p++;
            continue;
        }
        const char *a = ++p;
        while (*p && *p != '"') p++;
        if (!*p || n == max) return -1;
        const char *end = p++;
        if (end - a >= 2 && a[0] == '0' && (a[1] == 'x' || a[1] == 'X')) a += 2;
        uint8_t *row = rows + (size_t)n * (size_t)bytes;
        memset(row, 0, (size_t)bytes);
        int digit = 0;
        for (const char *h = end - 1; h >= a; h--, digit++) {
            int v = isdigit((unsigned char)*h) ? *h - '0' : isxdigit((unsigned char)*h) ? tolower((unsigned char)*h) - 'a' + 10 : -1;
            if (v < 0) return -1;
            if (digit / 2 < bytes) row[digit / 2] |= (uint8_t)(v << (digit % 2 * 4));
            else if (v) return -1; /* wider than the circuit */
        }
        n++;
    }
    return n;
}

static void say(const qfw_ibm *ibm, const char *fmt, ...)
{
    char text[120];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(text, sizeof text, fmt, ap);
    va_end(ap);
    if (ibm->status) ibm->status(ibm->ctx, text);
}

int qfw_ibm_run(const qfw_ibm *ibm, const char *qasm, int qubits, int shots, uint8_t **samples, char *job, char *err,
                size_t errlen)
{
    char *resp = NULL, *tok, path[160], status[40] = "", was[40] = "";
    int result = -1, bytes = (qubits + 7) / 8;
    buf body = {0};
    *samples = NULL;
    job[0] = 0;
    say(ibm, "IBM: signing in");
    if (!(tok = token(ibm, err, errlen))) return -1;

    add(&body, "{\"program_id\": \"sampler\", \"backend\": \"%s\", \"params\": {\"version\": 2, \"options\": {}, \"pubs\": [[\"",
        ibm->device);
    for (const char *p = qasm; *p; p++) {
        if (*p == '\n') add(&body, "\\n");
        else if (*p == '"' || *p == '\\') add(&body, "\\%c", *p);
        else add(&body, "%c", *p);
    }
    add(&body, "\", null, %d]]}}", shots);
    if (body.failed) {
        snprintf(err, errlen, "out of memory");
        goto done;
    }
    say(ibm, "IBM: connected"); /* IBM Cloud took the key: from here on the board talks to IBM Quantum */
    say(ibm, "IBM: sending the job");
    int st = api(ibm, tok, "POST", "/jobs", body.s, &resp, err, errlen);
    if (st < 0) goto done;
    if (st < 200 || st >= 300) {
        api_error("POST /jobs", st, resp, err, errlen);
        goto done;
    }
    if (!resp || !json_text(resp, "id", job, 64)) {
        snprintf(err, errlen, "POST /jobs: no job id in the answer");
        goto done;
    }
    snprintf(path, sizeof path, "/jobs/%s", job);
    for (int waited = 0;;) {
        free(resp), resp = NULL;
        st = api(ibm, tok, "GET", path, NULL, &resp, err, errlen);
        if (st < 0) goto done;
        if (st < 200 || st >= 300 || !resp) {
            api_error("GET /jobs", st, resp, err, errlen);
            goto done;
        }
        if (!json_text(resp, "status", status, sizeof status)) status[0] = 0;
        for (char *p = status; *p; p++) *p = (char)tolower((unsigned char)*p);
        if (!strcmp(status, "completed")) break;
        if (!strcmp(status, "failed") || !strcmp(status, "cancelled")) {
            char reason[160] = "no reason given";
            json_text(resp, "reason", reason, sizeof reason);
            snprintf(err, errlen, "IBM: the job %s: %s", status, reason);
            goto done;
        }
        if (strcmp(status, was)) say(ibm, "IBM: %s", status[0] ? status : "waiting");
        snprintf(was, sizeof was, "%s", status);
        if (ibm->cancelled && ibm->cancelled(ibm->ctx)) {
            snprintf(err, errlen, "stopped waiting; the job %s goes on at IBM", job);
            goto done;
        }
        int ms = waited < 60000 ? 3000 : 10000; /* a job of a few seconds; then the queue */
        if (ibm->sleep_ms) ibm->sleep_ms(ibm->ctx, ms);
        waited += ms;
    }
    say(ibm, "IBM: reading the result");
    free(resp), resp = NULL;
    snprintf(path, sizeof path, "/jobs/%s/results", job);
    st = api(ibm, tok, "GET", path, NULL, &resp, err, errlen);
    if (st < 0) goto done;
    if (st < 200 || st >= 300 || !resp) {
        api_error("GET /jobs/results", st, resp, err, errlen);
        goto done;
    }
    *samples = malloc((size_t)shots * (size_t)bytes + 1);
    result = *samples ? samples_of(resp, bytes, shots, *samples) : -1;
    if (result <= 0) {
        snprintf(err, errlen, *samples ? "the job's result has no samples" : "out of memory");
        free(*samples), *samples = NULL;
        result = -1;
    }
done:
    free(body.s);
    free(resp);
    free(tok);
    return result;
}

/* ---- the Flipper's requests ---- */

static void copy(char *to, size_t len, const char *from)
{
    size_t n = strcspn(from, "\r\n");
    if (n >= len) n = len - 1;
    memcpy(to, from, n);
    to[n] = 0;
}

int qfw_setting(qfw_settings *s, const char *line)
{
    if (!line[0] || line[1] != ' ') return 0;
    const char *v = line + 2;
    switch (line[0]) {
    case 'W': copy(s->wifi, sizeof s->wifi, v); return 1;
    case 'P': copy(s->password, sizeof s->password, v); return 1;
    case 'K': copy(s->apikey, sizeof s->apikey, v); return 1;
    case 'I': copy(s->crn, sizeof s->crn, v); return 1;
    case 'D': copy(s->device, sizeof s->device, v); return 1;
    case 'C':
        s->chain_len = 0;
        for (char *end; s->chain_len < QFW_MAX_QUBITS; v = end) {
            long q = strtol(v, &end, 10);
            if (end == v) break;
            s->chain[s->chain_len++] = (int)q;
        }
        return 1;
    }
    return 0;
}

typedef struct {
    void (*out)(void *ctx, const char *line);
    void *ctx;
} sender;

static void send(const sender *to, const char *fmt, ...)
{
    char line[QFW_MAX_QUBITS + 64];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    to->out(to->ctx, line);
}

typedef struct {
    const sender *to;
    const qfw_ibm *ibm;
} waiting;

static void status_line(void *ctx, const char *text)
{
    send(((waiting *)ctx)->to, "S %s", text);
}

static void sleep_through(void *ctx, int ms)
{
    const qfw_ibm *ibm = ((waiting *)ctx)->ibm;
    if (ibm->sleep_ms) ibm->sleep_ms(ibm->ctx, ms);
}

static int cancelled_through(void *ctx)
{
    const qfw_ibm *ibm = ((waiting *)ctx)->ibm;
    return ibm->cancelled ? ibm->cancelled(ibm->ctx) : 0;
}

static int http_through(void *ctx, const char *method, const char *url, const char *headers, const char *body,
                        char **resp, char *err, size_t errlen)
{
    const qfw_ibm *ibm = ((waiting *)ctx)->ibm;
    return ibm->http(ibm->ctx, method, url, headers, body, resp, err, errlen);
}

static int heron(const char *device)
{
    static const char *const SAME[] = {"ibm_fez", "ibm_marrakesh", "ibm_kingston", "ibm_aachen"};
    for (size_t i = 0; i < sizeof SAME / sizeof *SAME; i++)
        if (!strcmp(device, SAME[i])) return 1;
    return 0;
}

static void bits_of(const uint8_t *row, int n, char *out)
{
    for (int q = 0; q < n; q++) out[n - 1 - q] = row[q / 8] >> (q % 8) & 1 ? '1' : '0';
    out[n] = 0;
}

void qfw_run_line(const qfw_settings *s, const qfw_ibm *base, const char *line, void (*out)(void *ctx, const char *line),
                  void *ctx)
{
    sender to = {out, ctx};
    char err[300] = "", name[24] = "", job[64], *text = NULL, *qasm = NULL;
    uint8_t *samples = NULL;
    int shots = 0, n = 0, twoq = 0, used = 0;

    if (sscanf(line + 1, "%d %n", &shots, &used) < 1 || shots < 1 || shots > QFW_MAX_SHOTS) {
        snprintf(err, sizeof err, "the runs: from 1 to %d", QFW_MAX_SHOTS);
        goto fail;
    }
    const char *rest = line + 1 + used;
    if (line[0] == 'A') {
        int size = 0;
        if (sscanf(rest, "%23s %d", name, &size) != 2) {
            snprintf(err, sizeof err, "A takes the runs, an algorithm and its qubits");
            goto fail;
        }
        if (!(text = qfw_algorithm(name, size, err, sizeof err))) goto fail;
    } else {
        size_t len = strcspn(rest, "\r\n");
        if ((text = malloc(len + 1))) memcpy(text, rest, len), text[len] = 0;
    }
    if (!text) {
        snprintf(err, sizeof err, "out of memory");
        goto fail;
    }
    if (!s->apikey[0] || !s->crn[0] || !s->device[0]) {
        snprintf(err, sizeof err, "no %s in the settings", !s->apikey[0] ? "API key" : !s->crn[0] ? "CRN" : "device");
        goto fail;
    }
    const int *chain = s->chain_len ? s->chain : QFW_HERON_CHAIN;
    int chain_len = s->chain_len ? s->chain_len : QFW_MAX_QUBITS;
    if (!s->chain_len && !heron(s->device)) {
        snprintf(err, sizeof err, "%.40s: give a chain of its connected qubits in the settings", s->device);
        goto fail;
    }
    if (!(qasm = qfw_compile(text, chain, chain_len, &n, &twoq, err, sizeof err))) goto fail;
    if (line[0] == 'T' && n > QFW_RUN_QUBITS) {
        snprintf(err, sizeof err, "%d qubits: each run is sent for up to %d", n, QFW_RUN_QUBITS);
        goto fail;
    }
    send(&to, "N %d %d %d", n, shots, twoq);

    waiting w = {&to, base};
    qfw_ibm ibm = *base;
    ibm.http = http_through, ibm.status = status_line, ibm.sleep_ms = sleep_through, ibm.cancelled = cancelled_through;
    ibm.ctx = &w;
    ibm.apikey = s->apikey, ibm.crn = s->crn, ibm.device = s->device;
    int got = qfw_ibm_run(&ibm, qasm, n, shots, &samples, job, err, sizeof err);
    if (job[0]) send(&to, "J %s", job);
    if (got < 0) goto fail;

    int bytes = (n + 7) / 8;
    if (line[0] == 'T') { /* every run in the order IBM gave them: T lines of hexadecimal digits */
        char runs[QFW_RUN_LINE + 1];
        int digits = (n + 3) / 4, k = 0;
        for (int i = 0; i < got; i++) {
            unsigned v = 0;
            for (int b = bytes - 1; b >= 0; b--) v = v << 8 | samples[(size_t)i * (size_t)bytes + (size_t)b];
            for (int d = digits - 1; d >= 0; d--) runs[k++] = "0123456789abcdef"[v >> (4 * d) & 15];
            if (k + digits > QFW_RUN_LINE || i == got - 1) {
                runs[k] = 0, k = 0;
                send(&to, "T %s", runs);
            }
        }
        send(&to, ".");
        goto done;
    }
    /* the outcomes and their counts: sort the rows, then count the runs of equal ones */
    for (int i = 1; i < got; i++) { /* insertion sort: at most QFW_MAX_SHOTS rows */
        uint8_t row[(QFW_MAX_QUBITS + 7) / 8];
        memcpy(row, samples + (size_t)i * (size_t)bytes, (size_t)bytes);
        int k = i;
        for (; k > 0 && memcmp(samples + (size_t)(k - 1) * (size_t)bytes, row, (size_t)bytes) > 0; k--)
            memcpy(samples + (size_t)k * (size_t)bytes, samples + (size_t)(k - 1) * (size_t)bytes, (size_t)bytes);
        memcpy(samples + (size_t)k * (size_t)bytes, row, (size_t)bytes);
    }
    int *first = malloc(sizeof *first * (size_t)got * 2), *count = first ? first + got : NULL, distinct = 0;
    if (!first) {
        snprintf(err, sizeof err, "out of memory");
        goto fail;
    }
    for (int i = 0; i < got; i++) {
        if (i && !memcmp(samples + (size_t)i * (size_t)bytes, samples + (size_t)(i - 1) * (size_t)bytes, (size_t)bytes))
            count[distinct - 1]++;
        else first[distinct] = i, count[distinct++] = 1;
    }
    char bits[QFW_MAX_QUBITS + 1], want[QFW_MAX_QUBITS + 1];
    if (!strcmp(name, "ghz") || !strcmp(name, "bv")) {
        int zeros = 0, ones = 0, right = 0;
        qfw_bv_secret(n, want + 1), want[0] = '1';
        for (int k = 0; k < distinct; k++) {
            bits_of(samples + (size_t)first[k] * (size_t)bytes, n, bits);
            if (!strchr(bits, '1')) zeros = count[k];
            if (!strchr(bits, '0')) ones = count[k];
            if (!strcmp(bits, want)) right = count[k];
        }
        if (!strcmp(name, "ghz")) {
            send(&to, "M GHZ on %d qubits, %d runs", n, got);
            send(&to, "M all 0: %d   all 1: %d", zeros, ones);
            send(&to, "M other: %d", got - zeros - ones);
        } else {
            send(&to, "M Bernstein-Vazirani, %d qubits", n);
            send(&to, "M the secret in %d of %d runs", right, got);
        }
    } else if (!strcmp(name, "random")) {
        send(&to, "M %d random bits a run, %d runs", n, got);
        send(&to, "M %d different outcomes", distinct);
    }
    for (int sent = 0; sent < 20 && sent < distinct; sent++) { /* the most frequent first */
        int best = -1;
        for (int k = 0; k < distinct; k++)
            if (count[k] > 0 && (best < 0 || count[k] > count[best])) best = k;
        bits_of(samples + (size_t)first[best] * (size_t)bytes, n, bits);
        send(&to, "O %s %d", bits, count[best]);
        count[best] = -count[best];
    }
    free(first);
    send(&to, ".");
    goto done;
fail:
    send(&to, "E %s", err);
    send(&to, ".");
done:
    free(text);
    free(qasm);
    free(samples);
}
