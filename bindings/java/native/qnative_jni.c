/* SPDX-License-Identifier: Apache-2.0
 * Copyright 2026 Quantag IT Solutions GmbH
 *
 * The QNative functions for Java: the native methods of site.qnative.Native, in libqarm's shared library when it is
 * built with -DQARM_QNATIVE=ON -DQARM_JNI=ON (qkernel/libqarm/CMakeLists.txt). The Java side (bindings/java/src)
 * turns its values into flat arrays and back; here they become qn_arg and qn_result (bindings/core/qnative_core.h).
 *
 *   static native void init(String host);
 *   static native Object[] call(int f, Object[] args);
 *     args: QN_MAX_ARGS entries, each null (left out) or {int[] {rows, cols, grid}, int[] kinds, double[] nums,
 *           String[] texts}, rows x cols cells row by row
 *     returns {int[] {rows, cols}, int[] kinds, double[] nums, String[] texts}, or throws
 *     site.qnative.QNativeException with the core's reason
 *   static native int[] version();            {qarm_lib_version(), qarm_lib_isa()}
 *
 * The Java side calls one at a time (libqarm runs one call at a time). */
#include <jni.h>
#include <stdlib.h>
#include <string.h>
#include "qarm_lib.h"
#include "qnative_core.h"

#define EXPORT JNIEXPORT                 /* dllexport, or visibility default: the library hides everything else */

static void throw_qn(JNIEnv *env, const char *why)
{
    jclass c = (*env)->FindClass(env, "site/qnative/QNativeException");
    if (c) (*env)->ThrowNew(env, c, why && *why ? why : "out of memory");
}

static void throw_oom(JNIEnv *env)
{
    jclass c = (*env)->FindClass(env, "java/lang/OutOfMemoryError");
    if (c) (*env)->ThrowNew(env, c, "QNative: no memory for the arguments");
}

EXPORT void JNICALL Java_site_qnative_Native_init(JNIEnv *env, jclass cls, jstring host)
{
    (void)cls;
    /* qn_init keeps the pointer: a copy for the process's lifetime */
    static char name[64];
    const char *h = host ? (*env)->GetStringUTFChars(env, host, NULL) : NULL;
    if (h) {
        strncpy(name, h, sizeof name - 1);
        (*env)->ReleaseStringUTFChars(env, host, h);
    }
    qn_init(name[0] ? name : NULL, NULL, NULL);
}

EXPORT jintArray JNICALL Java_site_qnative_Native_version(JNIEnv *env, jclass cls)
{
    (void)cls;
    jint v[2] = { (jint)qarm_lib_version(), (jint)qarm_lib_isa() };
    jintArray a = (*env)->NewIntArray(env, 2);
    if (a) (*env)->SetIntArrayRegion(env, a, 0, 2, v);
    return a;
}

/* one argument: its cells, and the texts to release after the call */
typedef struct {
    qn_arg arg;
    qn_cell *cells;
    jstring *strings;
    const char **chars;
    int n;
} held;

static void release(JNIEnv *env, held *h)
{
    for (int i = 0; i < h->n; i++)
        if (h->chars && h->chars[i]) (*env)->ReleaseStringUTFChars(env, h->strings[i], h->chars[i]);
    for (int i = 0; i < h->n; i++)
        if (h->strings && h->strings[i]) (*env)->DeleteLocalRef(env, h->strings[i]);
    free(h->cells);
    free(h->strings);
    free(h->chars);
    memset(h, 0, sizeof *h);
}

/* 1, or 0 with a Java exception pending */
static int take(JNIEnv *env, jobjectArray a, held *h)
{
    jintArray shape = (jintArray)(*env)->GetObjectArrayElement(env, a, 0);
    jintArray kinds = (jintArray)(*env)->GetObjectArrayElement(env, a, 1);
    jdoubleArray nums = (jdoubleArray)(*env)->GetObjectArrayElement(env, a, 2);
    jobjectArray texts = (jobjectArray)(*env)->GetObjectArrayElement(env, a, 3);
    jint s[3];
    (*env)->GetIntArrayRegion(env, shape, 0, 3, s);
    int n = s[0] * s[1];
    if (n < 0 || (*env)->GetArrayLength(env, kinds) < n || (*env)->GetArrayLength(env, nums) < n ||
        (*env)->GetArrayLength(env, texts) < n) {
        throw_qn(env, "QNative for Java: an argument's cells do not match its shape");
        return 0;
    }
    h->n = n;
    h->cells = calloc(n ? n : 1, sizeof *h->cells);
    h->strings = calloc(n ? n : 1, sizeof *h->strings);
    h->chars = calloc(n ? n : 1, sizeof *h->chars);
    if (!h->cells || !h->strings || !h->chars) {
        throw_oom(env);
        return 0;
    }
    jint *k = (*env)->GetIntArrayElements(env, kinds, NULL);
    jdouble *d = (*env)->GetDoubleArrayElements(env, nums, NULL);
    for (int i = 0; i < n; i++) {
        h->cells[i].kind = k[i];
        h->cells[i].num = d[i];
        if (k[i] == QN_TEXT) {
            h->strings[i] = (jstring)(*env)->GetObjectArrayElement(env, texts, i);
            h->chars[i] = h->strings[i] ? (*env)->GetStringUTFChars(env, h->strings[i], NULL) : NULL;
            h->cells[i].text = h->chars[i] ? h->chars[i] : "";
        }
    }
    (*env)->ReleaseIntArrayElements(env, kinds, k, JNI_ABORT);
    (*env)->ReleaseDoubleArrayElements(env, nums, d, JNI_ABORT);
    h->arg.c = h->cells;
    h->arg.rows = s[0];
    h->arg.cols = s[1];
    h->arg.grid = s[2];
    (*env)->DeleteLocalRef(env, shape);
    (*env)->DeleteLocalRef(env, kinds);
    (*env)->DeleteLocalRef(env, nums);
    (*env)->DeleteLocalRef(env, texts);
    return 1;
}

static jobjectArray give(JNIEnv *env, const qn_result *r)
{
    int n = r->rows * r->cols;
    jclass object = (*env)->FindClass(env, "java/lang/Object");
    jclass string = (*env)->FindClass(env, "java/lang/String");
    jobjectArray out = (*env)->NewObjectArray(env, 4, object, NULL);
    jintArray shape = (*env)->NewIntArray(env, 2);
    jintArray kinds = (*env)->NewIntArray(env, n);
    jdoubleArray nums = (*env)->NewDoubleArray(env, n);
    jobjectArray texts = (*env)->NewObjectArray(env, n, string, NULL);
    if (!out || !shape || !kinds || !nums || !texts) return NULL;          /* OutOfMemoryError pending */
    jint s[2] = { r->rows, r->cols };
    (*env)->SetIntArrayRegion(env, shape, 0, 2, s);
    for (int i = 0; i < n; i++) {
        jint k = r->c[i].kind;
        jdouble d = r->c[i].num;
        (*env)->SetIntArrayRegion(env, kinds, i, 1, &k);
        (*env)->SetDoubleArrayRegion(env, nums, i, 1, &d);
        if (k == QN_TEXT && r->c[i].text) {
            jstring t = (*env)->NewStringUTF(env, r->c[i].text);
            if (!t) return NULL;
            (*env)->SetObjectArrayElement(env, texts, i, t);
            (*env)->DeleteLocalRef(env, t);
        }
    }
    (*env)->SetObjectArrayElement(env, out, 0, shape);
    (*env)->SetObjectArrayElement(env, out, 1, kinds);
    (*env)->SetObjectArrayElement(env, out, 2, nums);
    (*env)->SetObjectArrayElement(env, out, 3, texts);
    return out;
}

EXPORT jobjectArray JNICALL Java_site_qnative_Native_call(JNIEnv *env, jclass cls, jint f, jobjectArray args)
{
    (void)cls;
    held h[QN_MAX_ARGS];
    const qn_arg *argv[QN_MAX_ARGS];
    memset(h, 0, sizeof h);
    memset((void *)argv, 0, sizeof argv);
    int count = args ? (*env)->GetArrayLength(env, args) : 0;
    jobjectArray out = NULL;
    if (count > QN_MAX_ARGS) count = QN_MAX_ARGS;
    for (int i = 0; i < count; i++) {
        jobjectArray a = (jobjectArray)(*env)->GetObjectArrayElement(env, args, i);
        if (!a) continue;                                                   /* left out */
        int ok = take(env, a, &h[i]);
        (*env)->DeleteLocalRef(env, a);
        if (!ok) goto done;
        argv[i] = &h[i].arg;
    }
    {
        qn_result r;
        memset(&r, 0, sizeof r);
        if (qn_call(f, argv, &r)) out = give(env, &r);
        else throw_qn(env, r.error);
        qn_free(&r);
    }
done:
    for (int i = 0; i < QN_MAX_ARGS; i++) release(env, &h[i]);
    return out;
}
