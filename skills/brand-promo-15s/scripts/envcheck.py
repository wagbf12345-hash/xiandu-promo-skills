#!/usr/bin/env python3
"""Check (and on macOS arm64 install) the tools brand-promo-15s needs:
ffmpeg, ffprobe, node/npx. Installs into ~/.local, no Homebrew, no sudo.
Usage: python3 envcheck.py [--install] [--write-path] [--only ffmpeg,node]
Exit code 0 = everything present (after install, if asked).
"""
import argparse, glob, json, os, platform, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

HOME = os.path.expanduser("~")
LOCAL = os.path.join(HOME, ".local")
BIN = os.path.join(LOCAL, "bin")
NODE_ROOT = os.path.join(LOCAL, "node")
FF_URL = "https://ffmpeg.martin-riedl.de/redirect/latest/macos/arm64/release/{name}.zip"
NODE_INDEX = "https://nodejs.org/dist/index.json"
MARK_S, MARK_E = "# >>> brand-promo-15s tools >>>", "# <<< brand-promo-15s tools <<<"


def bootstrap_path():
    for p in reversed([BIN] + sorted(glob.glob(os.path.join(NODE_ROOT, "*", "bin")))):
        if os.path.isdir(p) and p not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")


def has(cmd):
    return shutil.which(cmd) is not None


def fetch(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "brand-promo-15s-envcheck"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def macos_arm():
    return sys.platform == "darwin" and platform.machine() == "arm64"


def install_ffmpeg():
    if not macos_arm():
        return "当前系统不是 macOS arm64，请手动安装 ffmpeg / ffprobe"
    os.makedirs(BIN, exist_ok=True)
    for name in ("ffmpeg", "ffprobe"):
        with tempfile.TemporaryDirectory() as d:
            z = os.path.join(d, name + ".zip")
            print(f"下载 {name} …", flush=True)
            fetch(FF_URL.format(name=name), z)
            with zipfile.ZipFile(z) as zf:
                zf.extract(name, d)
            dst = os.path.join(BIN, name)
            shutil.copyfile(os.path.join(d, name), dst)
            os.chmod(dst, 0o755)
    return None


def latest_lts():
    with urllib.request.urlopen(NODE_INDEX, timeout=60) as r:
        for e in json.load(r):
            if e.get("lts"):
                return e["version"]
    raise RuntimeError("nodejs.org 没有返回 LTS 版本")


def install_node():
    if not macos_arm():
        return "当前系统不是 macOS arm64，请手动安装 node"
    v = latest_lts()
    name = f"node-{v}-darwin-arm64"
    dst = os.path.join(NODE_ROOT, name)
    if os.path.exists(dst):
        return None
    os.makedirs(NODE_ROOT, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        t = os.path.join(d, name + ".tar.gz")
        print(f"下载 node {v} …", flush=True)
        fetch(f"https://nodejs.org/dist/{v}/{name}.tar.gz", t)
        with tarfile.open(t) as tf:
            try:
                tf.extractall(d, filter="data")
            except TypeError:                      # Python < 3.12
                tf.extractall(d)
        shutil.move(os.path.join(d, name), dst)
    return None


def write_path():
    """Append/replace a PATH block in ~/.zshrc so new terminals find the tools."""
    lines = [MARK_S, f'export PATH="{BIN}:$PATH"']
    bins = sorted(glob.glob(os.path.join(NODE_ROOT, "*", "bin")))
    if bins:
        lines.append(f'export PATH="{bins[-1]}:$PATH"')
    lines.append(MARK_E)
    rc = os.path.join(HOME, ".zshrc")
    old = open(rc, encoding="utf-8").read() if os.path.exists(rc) else ""
    if MARK_S in old and MARK_E in old:
        pre = old.split(MARK_S)[0].rstrip("\n")
        post = old.split(MARK_E, 1)[1].lstrip("\n")
        new = (pre + "\n" if pre else "") + "\n".join(lines) + "\n" + post
    else:
        new = old + ("" if old.endswith("\n") or not old else "\n") + "\n".join(lines) + "\n"
    open(rc, "w", encoding="utf-8").write(new)
    print(f"已写入 {rc}")


def node_version():
    try:
        return subprocess.run(["node", "-v"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def status():
    s = {
        "python3": f"{sys.version.split()[0]} ({sys.executable})",
        "ffmpeg": shutil.which("ffmpeg") or "",
        "ffprobe": shutil.which("ffprobe") or "",
        "node": f"{node_version()} {shutil.which('node') or ''}".strip(),
        "npx": shutil.which("npx") or "",
        "swiftc": shutil.which("swiftc") or "",
        "chrome": "/Applications/Google Chrome.app" if os.path.exists("/Applications/Google Chrome.app") else "",
    }
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true", help="下载缺失的 ffmpeg / node 到 ~/.local")
    ap.add_argument("--write-path", action="store_true", help="把 ~/.local/bin 和 node 加进 ~/.zshrc")
    ap.add_argument("--only", default="", help="只处理这些：ffmpeg,node")
    a = ap.parse_args()
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    bootstrap_path()

    s = status()
    missing = [k for k in ("ffmpeg", "ffprobe", "node", "npx") if not s[k]]
    print("python3:", s["python3"])
    for k in ("ffmpeg", "ffprobe", "node", "npx"):
        print(f"{k}: {s[k] or '缺失'}")
    print(f"swiftc（字幕检测，可选）: {s['swiftc'] or '缺失，会跳过 OCR'}")
    print(f"Chrome（渲染用）: {s['chrome'] or '未找到，装个 Google Chrome 更稳'}")

    if not missing:
        print("环境完整 ✔")
        return 0

    if not a.install:
        print("\n缺工具。运行：python3 envcheck.py --install --write-path")
        return 1

    err = None
    if (not only or "ffmpeg" in only) and ("ffmpeg" in missing or "ffprobe" in missing):
        err = install_ffmpeg() or err
    if (not only or "node" in only) and ("node" in missing or "npx" in missing):
        err = install_node() or err
    if err:
        print("安装失败：", err)
        return 1

    bootstrap_path()
    if a.write_path:
        write_path()
    s = status()
    missing = [k for k in ("ffmpeg", "ffprobe", "node", "npx") if not s[k]]
    print("重开终端后生效；build.py 也会自动补 PATH。")
    if missing:
        print("仍缺：", "、".join(missing), "——请检查网络或手动安装。")
        return 1
    print("环境完整 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
