#!/usr/bin/env python3
"""Repack Vencord's devbuild Chromium zip as a signed CRX3 with an update feed."""
import hashlib, io, json, os, struct, subprocess, sys, zipfile

src, key, out = sys.argv[1:4]
build = os.environ["BUILD_NUMBER"]
repo = os.environ["GITHUB_REPOSITORY"]
base = f"https://github.com/{repo}/releases/download/crx"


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

buf = io.BytesIO()
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
    for name in zin.namelist():
        if name.endswith("/"):
            continue
        data = zin.read(name)
        if name == "manifest.json":
            m = json.loads(data)
            # upstream's version rarely changes, so add our own counter
            version = ".".join(m["version"].split(".")[:3] + [build])
            m.update(version=version, name="Vencord Web (git)", update_url=f"{base}/updates.xml")
            data = json.dumps(m, indent=2).encode()
        zout.writestr(name, data)
archive = buf.getvalue()

signed = field(1, crx_id)
message = b"CRX3 SignedData\x00" + struct.pack("<I", len(signed)) + signed + archive
signature = openssl("dgst", "-sha256", "-sign", key, data=message)
header = field(2, field(1, pub) + field(2, signature)) + field(10000, signed)

os.makedirs(out, exist_ok=True)
with open(f"{out}/vencord.crx", "wb") as f:
    f.write(b"Cr24" + struct.pack("<II", 3, len(header)) + header + archive)

with open(f"{out}/updates.xml", "w") as f:
    f.write(f"""<?xml version='1.0' encoding='UTF-8'?>
<gupdate xmlns='http://www.google.com/update2/response' protocol='2.0'>
  <app appid='{ext_id}'>
    <updatecheck codebase='{base}/vencord.crx' version='{version}' />
  </app>
</gupdate>
""")

with open(f"{out}/vencord-policy.json", "w") as f:
    policy = {"installation_mode": "normal_installed", "update_url": f"{base}/updates.xml"}
    json.dump({"ExtensionSettings": {ext_id: policy}}, f, indent=2)

print(f"built {version} as {ext_id}")
