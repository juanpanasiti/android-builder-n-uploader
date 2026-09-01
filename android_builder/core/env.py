"""Environment resolution utility for toolchains (Node/NVM, Android SDK, Java)."""

import os
from pathlib import Path
import shutil


def get_toolchain_paths() -> list[str]:
    """Find additional toolchain directories that might not be in default non-login PATH."""
    home = Path.home()
    paths: list[str] = []

    # 1. NVM node versions (most recent first)
    nvm_dir = home / ".nvm" / "versions" / "node"
    if nvm_dir.is_dir():
        for node_ver in sorted(nvm_dir.glob("*"), reverse=True):
            bin_dir = node_ver / "bin"
            if bin_dir.is_dir():
                paths.append(str(bin_dir))

    # 2. FNM, Volta, ASDF, nodenv, pnpm, yarn
    other_tool_dirs = [
        home / ".local" / "share" / "fnm" / "current" / "bin",
        home / ".fnm" / "current" / "bin",
        home / ".volta" / "bin",
        home / ".asdf" / "shims",
        home / ".asdf" / "bin",
        home / ".nodenv" / "shims",
        home / ".nodenv" / "bin",
        home / ".pnpm",
        home / ".yarn" / "bin",
        home / ".local" / "bin",
        home / ".cargo" / "bin",
        Path("/usr/local/bin"),
        Path("/usr/bin"),
        Path("/bin"),
    ]
    for p in other_tool_dirs:
        if p.is_dir() and str(p) not in paths:
            paths.append(str(p))

    # 3. Android SDK commandline-tools and platform-tools
    android_sdk_dirs = [
        home / "Android" / "Sdk",
        home / ".android" / "sdk",
    ]
    for sdk_dir in android_sdk_dirs:
        if sdk_dir.is_dir():
            for sub in ["platform-tools", "cmdline-tools/latest/bin", "tools/bin", "tools"]:
                sub_dir = sdk_dir / sub
                if sub_dir.is_dir() and str(sub_dir) not in paths:
                    paths.append(str(sub_dir))

    return paths


def get_execution_env() -> dict[str, str]:
    """Return an enriched environment dictionary with toolchain paths and SDK variables."""
    env = dict(os.environ)
    home = Path.home()

    # Build enriched PATH
    current_path = env.get("PATH", "")
    existing_paths = [p for p in current_path.split(os.pathsep) if p]

    additional_paths = get_toolchain_paths()
    new_paths: list[str] = []

    # Put discovered paths that contain node/npx or user tools first
    for p in additional_paths:
        if p not in new_paths:
            new_paths.append(p)
    for p in existing_paths:
        if p not in new_paths:
            new_paths.append(p)

    env["PATH"] = os.pathsep.join(new_paths)

    # Set ANDROID_HOME / ANDROID_SDK_ROOT if not set and directory exists
    android_sdk = home / "Android" / "Sdk"
    if android_sdk.is_dir():
        if "ANDROID_HOME" not in env:
            env["ANDROID_HOME"] = str(android_sdk)
        if "ANDROID_SDK_ROOT" not in env:
            env["ANDROID_SDK_ROOT"] = str(android_sdk)

    # Find JAVA_HOME if not set
    if "JAVA_HOME" not in env:
        jvm_dir = Path("/usr/lib/jvm")
        if jvm_dir.is_dir():
            for java_dir in sorted(jvm_dir.glob("java-*-openjdk-*"), reverse=True):
                if java_dir.is_dir() and (java_dir / "bin" / "java").is_file():
                    env["JAVA_HOME"] = str(java_dir)
                    break

    return env


def resolve_executable(name: str, env: dict[str, str] | None = None) -> str | None:
    """Locate an executable name using the enriched environment PATH."""
    if env is None:
        env = get_execution_env()
    return shutil.which(name, path=env.get("PATH"))
