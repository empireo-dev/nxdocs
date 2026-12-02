# -*- coding: utf-8 -*-
"""NeoX neox.xml codec for Harry Potter: Magic Awakened (PC).

Format (discovered by RE of launcher.exe):
    [uint32 LE plaintext_length] + AES-128-ECB(plaintext, zero-padded to 16 bytes)
    key = 2140657d61365e433064773571345357  ("!@e}a6^C0dw5q4SW")

AES-ECB is deterministic, so encrypt(decrypt(x)) reproduces the original
ciphertext for every full block (the final block's padding bytes are ignored by
the engine, which only reads `plaintext_length` bytes). That means neox.xml is
fully writable: decrypt, edit the XML, re-encrypt, ship.

Usage:
    python -I neox_xml_codec.py decrypt neox.xml out.xml
    python -I neox_xml_codec.py encrypt out.xml neox.xml
Pure standard library; no third-party deps.
"""
import sys, struct

KEY = bytes.fromhex('2140657d61365e433064773571345357')  # "!@e}a6^C0dw5q4SW"


def _gmul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xff
        if hi:
            a ^= 0x1b
        b >>= 1
    return p

_inv = [0] * 256
for _a in range(1, 256):
    for _b in range(1, 256):
        if _gmul(_a, _b) == 1:
            _inv[_a] = _b
            break

def _rotl8(x, n):
    return ((x << n) | (x >> (8 - n))) & 0xff

SBOX = [0] * 256
for _a in range(256):
    _p = _inv[_a]
    SBOX[_a] = (_p ^ _rotl8(_p, 1) ^ _rotl8(_p, 2) ^ _rotl8(_p, 3) ^ _rotl8(_p, 4) ^ 0x63) & 0xff
INV_SBOX = [0] * 256
for _i, _v in enumerate(SBOX):
    INV_SBOX[_v] = _i

M9  = [_gmul(x, 9)  for x in range(256)]
M11 = [_gmul(x, 11) for x in range(256)]
M13 = [_gmul(x, 13) for x in range(256)]
M14 = [_gmul(x, 14) for x in range(256)]
M2  = [_gmul(x, 2)  for x in range(256)]
M3  = [_gmul(x, 3)  for x in range(256)]
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36, 0x6c, 0xd8, 0xab, 0x4d]


def _expand(key):
    Nk = len(key) // 4
    Nr = Nk + 6
    w = [list(key[4 * i:4 * i + 4]) for i in range(Nk)]
    for i in range(Nk, 4 * (Nr + 1)):
        t = list(w[i - 1])
        if i % Nk == 0:
            t = t[1:] + t[:1]
            t = [SBOX[x] for x in t]
            t[0] ^= RCON[i // Nk - 1]
        elif Nk > 6 and i % Nk == 4:
            t = [SBOX[x] for x in t]
        w.append([w[i - Nk][j] ^ t[j] for j in range(4)])
    return w, Nr


def _dec_block(blk, w, Nr):
    s = list(blk)

    def add(rw):
        rk = rw[0] + rw[1] + rw[2] + rw[3]
        for i in range(16):
            s[i] ^= rk[i]

    add(w[4 * Nr:4 * Nr + 4])
    for rnd in range(Nr - 1, 0, -1):
        r1 = [s[1], s[5], s[9], s[13]]; s[1], s[5], s[9], s[13] = r1[3], r1[0], r1[1], r1[2]
        r2 = [s[2], s[6], s[10], s[14]]; s[2], s[6], s[10], s[14] = r2[2], r2[3], r2[0], r2[1]
        r3 = [s[3], s[7], s[11], s[15]]; s[3], s[7], s[11], s[15] = r3[1], r3[2], r3[3], r3[0]
        for i in range(16):
            s[i] = INV_SBOX[s[i]]
        add(w[4 * rnd:4 * rnd + 4])
        for c in range(4):
            a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
            s[4 * c]     = M14[a0] ^ M11[a1] ^ M13[a2] ^ M9[a3]
            s[4 * c + 1] = M9[a0]  ^ M14[a1] ^ M11[a2] ^ M13[a3]
            s[4 * c + 2] = M13[a0] ^ M9[a1]  ^ M14[a2] ^ M11[a3]
            s[4 * c + 3] = M11[a0] ^ M13[a1] ^ M9[a2]  ^ M14[a3]
    r1 = [s[1], s[5], s[9], s[13]]; s[1], s[5], s[9], s[13] = r1[3], r1[0], r1[1], r1[2]
    r2 = [s[2], s[6], s[10], s[14]]; s[2], s[6], s[10], s[14] = r2[2], r2[3], r2[0], r2[1]
    r3 = [s[3], s[7], s[11], s[15]]; s[3], s[7], s[11], s[15] = r3[1], r3[2], r3[3], r3[0]
    for i in range(16):
        s[i] = INV_SBOX[s[i]]
    add(w[0:4])
    return bytes(s)


def _enc_block(blk, w, Nr):
    s = list(blk)

    def add(rw):
        rk = rw[0] + rw[1] + rw[2] + rw[3]
        for i in range(16):
            s[i] ^= rk[i]

    add(w[0:4])
    for rnd in range(1, Nr):
        for i in range(16):
            s[i] = SBOX[s[i]]
        r1 = [s[1], s[5], s[9], s[13]]; s[1], s[5], s[9], s[13] = r1[1], r1[2], r1[3], r1[0]
        r2 = [s[2], s[6], s[10], s[14]]; s[2], s[6], s[10], s[14] = r2[2], r2[3], r2[0], r2[1]
        r3 = [s[3], s[7], s[11], s[15]]; s[3], s[7], s[11], s[15] = r3[3], r3[0], r3[1], r3[2]
        for c in range(4):
            a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
            s[4 * c]     = M2[a0] ^ M3[a1] ^ a2 ^ a3
            s[4 * c + 1] = a0 ^ M2[a1] ^ M3[a2] ^ a3
            s[4 * c + 2] = a0 ^ a1 ^ M2[a2] ^ M3[a3]
            s[4 * c + 3] = M3[a0] ^ a1 ^ a2 ^ M2[a3]
        add(w[4 * rnd:4 * rnd + 4])
    for i in range(16):
        s[i] = SBOX[s[i]]
    r1 = [s[1], s[5], s[9], s[13]]; s[1], s[5], s[9], s[13] = r1[1], r1[2], r1[3], r1[0]
    r2 = [s[2], s[6], s[10], s[14]]; s[2], s[6], s[10], s[14] = r2[2], r2[3], r2[0], r2[1]
    r3 = [s[3], s[7], s[11], s[15]]; s[3], s[7], s[11], s[15] = r3[3], r3[0], r3[1], r3[2]
    add(w[4 * Nr:4 * Nr + 4])
    return bytes(s)


def decrypt(raw):
    n = struct.unpack('<I', raw[:4])[0]
    w, Nr = _expand(KEY)
    body = raw[4:]
    out = b''.join(_dec_block(body[i:i + 16], w, Nr) for i in range(0, len(body), 16))
    return out[:n]


def encrypt(plain):
    n = len(plain)
    pad = (-n) % 16
    padded = plain + b'\x00' * pad
    w, Nr = _expand(KEY)
    body = b''.join(_enc_block(padded[i:i + 16], w, Nr) for i in range(0, len(padded), 16))
    return struct.pack('<I', n) + body


def _selftest():
    def h(s):
        return bytes.fromhex(s)
    w, Nr = _expand(h('000102030405060708090a0b0c0d0e0f'))
    assert _dec_block(h('69c4e0d86a7b0430d8cdb78070b4c55a'), w, Nr) == h('00112233445566778899aabbccddeeff')
    assert _enc_block(h('00112233445566778899aabbccddeeff'), w, Nr) == h('69c4e0d86a7b0430d8cdb78070b4c55a')


if __name__ == '__main__':
    _selftest()
    if len(sys.argv) != 4 or sys.argv[1] not in ('decrypt', 'encrypt'):
        sys.stderr.write(__doc__)
        sys.exit(2)
    mode, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    data = open(src, 'rb').read()
    out = decrypt(data) if mode == 'decrypt' else encrypt(data)
    open(dst, 'wb').write(out)
    sys.stdout.write('%s: %s -> %s (%d bytes)\n' % (mode, src, dst, len(out)))
