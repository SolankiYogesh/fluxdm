#!/usr/bin/env python3
"""Pack an extension folder into a signed CRX3 file.

usage: make-crx.py <extension folder> <private key .pem> <output .crx>

The key must be the one whose public half is the "key" in manifest.json, so the
extension id stays the same. Signing uses the openssl command line tool.
"""
import hashlib, io, os, struct, subprocess, sys, zipfile


def varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def field(number, payload):
    return varint(number << 3 | 2) + varint(len(payload)) + payload


def main(folder, key, out):
    der = subprocess.check_output(["openssl", "rsa", "-in", key, "-pubout", "-outform", "DER"], stderr=subprocess.DEVNULL)
    crx_id = hashlib.sha256(der).digest()[:16]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            for name in sorted(files):
                path = os.path.join(root, name)
                z.write(path, os.path.relpath(path, folder))
    archive = buf.getvalue()
    signed_data = field(1, crx_id)
    to_sign = b"CRX3 SignedData\x00" + struct.pack("<I", len(signed_data)) + signed_data + archive
    signature = subprocess.run(["openssl", "dgst", "-sha256", "-sign", key], input=to_sign, check=True, stdout=subprocess.PIPE).stdout
    proof = field(1, der) + field(2, signature)
    header = field(2, proof) + field(10000, signed_data)
    with open(out, "wb") as f:
        f.write(b"Cr24" + struct.pack("<II", 3, len(header)) + header + archive)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
