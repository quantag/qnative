// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Locale;
import java.util.Properties;

/**
 * libqarm with the Java native methods (bindings/java/native/qnative_jni.c). The jar has it for each system, at
 * site/qnative/native/&lt;system&gt;/ (linux-x64, linux-arm64, osx-arm64, osx-x64, win-x64); it is copied to a folder
 * of its own in java.io.tmpdir (qnative-&lt;version&gt;-&lt;system&gt;, kept for the next run) and loaded from there.
 * The system property qnative.library, or the environment's QNATIVE_LIBRARY, names another file to load instead
 * (a libqarm built with -DQARM_QNATIVE=ON -DQARM_JNI=ON). Where the jar has none for the system, the library
 * "qarm" on java.library.path (Android: libqarm.so in the app).
 */
final class Native {
    private Native() {
    }

    static native void init(String host);

    static native Object[] call(int f, Object[] args);

    static native int[] version();

    static final String VERSION;
    private static boolean loaded;

    static {
        String v = "0.0.0-dev";
        InputStream in = Native.class.getResourceAsStream("version.properties");
        if (in != null) {
            try {
                Properties p = new Properties();
                p.load(in);
                v = p.getProperty("version", v);
            } catch (IOException e) {
                // the default
            } finally {
                try {
                    in.close();
                } catch (IOException e) {
                    // nothing to do
                }
            }
        }
        VERSION = v;
    }

    /** The system's name, as the jar's folders have it. */
    static String system() {
        String os = System.getProperty("os.name", "").toLowerCase(Locale.ROOT);
        String arch = System.getProperty("os.arch", "").toLowerCase(Locale.ROOT);
        String o = os.startsWith("windows") ? "win" : os.startsWith("mac") || os.startsWith("darwin") ? "osx"
                : os.startsWith("linux") ? "linux" : os.replace(' ', '_');
        String a = arch.equals("amd64") || arch.equals("x86_64") || arch.equals("x64") ? "x64"
                : arch.equals("aarch64") || arch.equals("arm64") ? "arm64" : arch;
        return o + "-" + a;
    }

    static String fileName() {
        String s = system();
        return s.startsWith("win") ? "qarm.dll" : s.startsWith("osx") ? "libqarm.dylib" : "libqarm.so";
    }

    static synchronized void load() {
        if (loaded) return;
        String named = System.getProperty("qnative.library");
        if (named == null || named.isEmpty()) named = System.getenv("QNATIVE_LIBRARY");
        if (named != null && !named.isEmpty()) {
            System.load(new File(named).getAbsolutePath());
        } else {
            String res = "native/" + system() + "/" + fileName();
            InputStream in = Native.class.getResourceAsStream(res);
            if (in == null) {
                try {
                    System.loadLibrary("qarm");
                } catch (UnsatisfiedLinkError e) {
                    throw new QNativeException("QNative for Java has no library for " + system()
                            + " (it has linux-x64, linux-arm64, osx-arm64, osx-x64 and win-x64); set qnative.library"
                            + " to a libqarm built with -DQARM_QNATIVE=ON -DQARM_JNI=ON");
                }
            } else {
                System.load(extract(in).getAbsolutePath());
            }
        }
        loaded = true;
    }

    /** The jar's library in qnative-<version>-<system> under java.io.tmpdir: written once, then reused. */
    private static File extract(InputStream in) {
        try {
            byte[] data = readAll(in);
            String user = System.getProperty("user.name", "user").replaceAll("[^A-Za-z0-9_.-]", "_");
            File dir = new File(System.getProperty("java.io.tmpdir"),
                    "qnative-" + VERSION + "-" + system() + "-" + user + "-" + Integer.toHexString(hash(data)));
            File lib = new File(dir, fileName());
            if (lib.isFile() && lib.length() == data.length) return lib;
            if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory())
                throw new IOException("cannot make " + dir);
            // another process may be writing it too: a file of our own, then renamed into place
            File part = File.createTempFile(fileName(), ".part", dir);
            OutputStream out = new FileOutputStream(part);
            try {
                out.write(data);
            } finally {
                out.close();
            }
            if (!part.renameTo(lib)) {
                part.delete();
                if (!(lib.isFile() && lib.length() == data.length))
                    throw new IOException("cannot write " + lib);
            }
            return lib;
        } catch (IOException e) {
            throw new QNativeException("QNative for Java: cannot copy its library to java.io.tmpdir: " + e.getMessage());
        } finally {
            try {
                in.close();
            } catch (IOException e) {
                // nothing to do
            }
        }
    }

    private static byte[] readAll(InputStream in) throws IOException {
        java.io.ByteArrayOutputStream b = new java.io.ByteArrayOutputStream(1 << 20);
        byte[] buf = new byte[1 << 16];
        for (int n; (n = in.read(buf)) > 0; ) b.write(buf, 0, n);
        return b.toByteArray();
    }

    private static int hash(byte[] d) {
        int h = 0x811c9dc5;
        for (byte x : d) h = (h ^ (x & 0xff)) * 0x01000193;
        return h;
    }
}
