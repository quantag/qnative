// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
//
// Embeds libqarm for the target (native/<system>/, put there by packaging/build_crate.py) into the program: the
// crate loads it from a copy at run time, so a program built with it needs nothing else. A target the crate has no
// library for builds too, and then needs QNATIVE_LIBRARY at run time.
use std::env;
use std::path::PathBuf;

fn main() {
    let os = env::var("CARGO_CFG_TARGET_OS").unwrap_or_default();
    let arch = env::var("CARGO_CFG_TARGET_ARCH").unwrap_or_default();
    let system = match (os.as_str(), arch.as_str()) {
        ("linux", "x86_64") => Some("linux-x64"),
        ("linux", "aarch64") => Some("linux-arm64"),
        ("macos", "aarch64") => Some("osx-arm64"),
        ("macos", "x86_64") => Some("osx-x64"),
        ("windows", "x86_64") => Some("win-x64"),
        _ => None,
    };
    let file = match os.as_str() {
        "windows" => "qarm.dll",
        "macos" => "libqarm.dylib",
        _ => "libqarm.so",
    };
    let dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap());
    let lib = system.map(|s| dir.join("native").join(s).join(file)).filter(|p| p.is_file());
    let code = match &lib {
        Some(p) => {
            println!("cargo:rerun-if-changed={}", p.display());
            format!(
                "pub(crate) const LIBRARY: Option<&[u8]> = Some(include_bytes!({:?}));\npub(crate) const SYSTEM: &str = {:?};\npub(crate) const FILE: &str = {:?};\n",
                p.display().to_string(),
                system.unwrap(),
                file
            )
        }
        None => format!(
            "pub(crate) const LIBRARY: Option<&[u8]> = None;\npub(crate) const SYSTEM: &str = \"{os}-{arch}\";\npub(crate) const FILE: &str = {file:?};\n"
        ),
    };
    let out = PathBuf::from(env::var("OUT_DIR").unwrap()).join("embedded.rs");
    std::fs::write(out, code).unwrap();
    println!("cargo:rerun-if-changed=native");
    println!("cargo:rerun-if-changed=build.rs");
    if os == "linux" {
        println!("cargo:rustc-link-lib=dylib=dl"); // dlopen on glibc before 2.34
    }
}
