#!/usr/bin/env python3
"""Pack a Chromium zip or an extension folder as a signed CRX3 with an update feed.

Usage: build.py SOURCE KEY OUT NAME
"""
import hashlib, io, json, os, pathlib, struct, subprocess, sys, zipfile

src, key, out, ext = sys.argv[1:5]
build = os.environ["BUILD_NUMBER"]
repo = os.environ["GITHUB_REPOSITORY"]
base = f"https://github.com/{repo}/releases/download/crx"
# vencord keeps the original feed name so existing installs keep updating
feed = "updates.xml" if ext == "vencord" else f"updates-{ext}.xml"


def openssl(*args, data=None):
    return subprocess.run(["openssl", *args], input=data, check=True, capture_output=True).stdout


def varint(n):
    b = bytearray()
    while n > 0x7F:
        b.append(n & 0x7F | 0x80)
        n >>= 7
    b.append(n)
    return bytes(b)


def field(number, data):
    return varint(number << 3 | 2) + varint(len(data)) + data


pub = openssl("pkey", "-in", key, "-pubout", "-outform", "DER")
crx_id = hashlib.sha256(pub).digest()[:16]
ext_id = "".join(chr(ord("a") + int(c, 16)) for c in crx_id.hex())

def files():
    if os.path.isdir(src):
        root = pathlib.Path(src)
        for p in sorted(root.rglob("*")):
            if p.is_file():
                yield p.relative_to(root).as_posix(), p.read_bytes()
    else:
        with zipfile.ZipFile(src) as z:
            for name in z.namelist():
                if not name.endswith("/"):
                    yield name, z.read(name)


entries = list(files())
# branch archives (e.g. bpc) wrap everything in a folder; manifest.json must be at the CRX root
manifests = [n for n, _ in entries if n.rsplit("/", 1)[-1] == "manifest.json"]
if not manifests:
    sys.exit(f"{ext}: no manifest.json in {src}")
root = min(manifests, key=lambda n: n.count("/")).removesuffix("manifest.json")

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
    for name, data in entries:
        if not name.startswith(root):
            continue
        name = name.removeprefix(root)
        if name == "manifest.json":
            m = json.loads(data)
            # source versions rarely change, so add our own counter
            version = ".".join(m["version"].split(".")[:3] + [build])
            m.update(version=version, update_url=f"{base}/{feed}")
            if ext in ("vencord", "equicord"):
                m["name"] = f"{ext.capitalize()} Web (git)"
            elif ext == "bpc":
                m["name"] = "Bypass Paywalls Clean (git)"
            data = json.dumps(m, indent=2).encode()
        zout.writestr(name, data)
archive = buf.getvalue()

signed = field(1, crx_id)
message = b"CRX3 SignedData\x00" + struct.pack("<I", len(signed)) + signed + archive
signature = openssl("dgst", "-sha256", "-sign", key, data=message)
header = field(2, field(1, pub) + field(2, signature)) + field(10000, signed)

os.makedirs(out, exist_ok=True)
with open(f"{out}/{ext}.crx", "wb") as f:
    f.write(b"Cr24" + struct.pack("<II", 3, len(header)) + header + archive)

with open(f"{out}/{feed}", "w") as f:
    f.write(f"""<?xml version='1.0' encoding='UTF-8'?>
<gupdate xmlns='http://www.google.com/update2/response' protocol='2.0'>
  <app appid='{ext_id}'>
    <updatecheck codebase='{base}/{ext}.crx' version='{version}' />
  </app>
</gupdate>
""")

# one combined file, so entries can be copied into an existing ExtensionSettings
path = pathlib.Path(out, "policy.json")
policy = json.loads(path.read_text()) if path.exists() else {"ExtensionSettings": {}}
policy["ExtensionSettings"][ext_id] = {"installation_mode": "normal_installed", "update_url": f"{base}/{feed}"}
path.write_text(json.dumps(policy, indent=2) + "\n")

print(f"built {ext} {version} as {ext_id}")
