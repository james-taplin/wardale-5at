"""Shared readers for the 5AT UV layout 2 pipeline (Unity dump <-> offline packer)."""
import struct
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ATLASES = ('engine', 'tender', 'cab')
SIZE = 4096


class _Reader:
    def __init__(self, data):
        self.d = data; self.o = 0

    def i32(self):
        v = struct.unpack_from('<i', self.d, self.o)[0]; self.o += 4; return v

    def arr(self, dtype, n):
        a = np.frombuffer(self.d, dtype, n, self.o); self.o += a.nbytes; return a

    def string(self):
        # .NET BinaryWriter: 7-bit encoded length prefix, UTF-8 payload.
        n = shift = 0
        while True:
            b = self.d[self.o]; self.o += 1
            n |= (b & 0x7F) << shift; shift += 7
            if b < 0x80: break
        s = self.d[self.o:self.o + n].decode('utf-8'); self.o += n; return s


def read_dump(path):
    r = _Reader(Path(path).read_bytes())
    assert r.string() == '5ATUV2D1'
    meshes = []
    for _ in range(r.i32()):
        m = dict(key=r.string(), name=r.string())
        vc = r.i32(); m['vc'] = vc
        m['v'] = r.arr('<f4', vc * 3).reshape(vc, 3)
        m['n'] = r.arr('<f4', vc * 3).reshape(vc, 3)
        m['t'] = r.arr('<f4', vc * 4).reshape(vc, 4)
        m['uv'] = r.arr('<f4', vc * 2).reshape(vc, 2)
        subs = []
        for _ in range(r.i32()):
            atlas = r.i32(); n = r.i32()
            subs.append((atlas, r.arr('<i4', n).reshape(-1, 3)))
        m['subs'] = subs
        inst = []
        for _ in range(r.i32()):
            prefab = r.string(); tpath = r.string()
            mat = r.arr('<f4', 16).reshape(4, 4, order='F')  # Unity Matrix4x4 index is column-major
            inst.append(dict(prefab=prefab, path=tpath, matrix=np.array(mat)))
        m['inst'] = inst
        meshes.append(m)
    assert r.o == len(r.d)
    return meshes


def write_map(path, entries):
    """entries: list of (key, uv array (vc,2) float32)."""
    out = bytearray()

    def string(s):
        b = s.encode('utf-8'); n = len(b)
        while True:
            c = n & 0x7F; n >>= 7
            out.append(c | (0x80 if n else 0))
            if not n: break
        out.extend(b)
    string('5ATUV2M1'); out.extend(struct.pack('<i', len(entries)))
    for key, uv in entries:
        string(key); uv = np.ascontiguousarray(uv, '<f4')
        out.extend(struct.pack('<i', len(uv))); out.extend(uv.tobytes())
    Path(path).write_bytes(bytes(out))


def is_lod0(inst):
    return any('Visual LOD' not in i['path'] for i in inst)


def world(m, inst=0):
    mat = m['inst'][inst]['matrix']
    v = m['v'] @ mat[:3, :3].T + mat[:3, 3]
    n = m['n'] @ np.linalg.inv(mat[:3, :3])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    t = m['t'][:, :3] @ mat[:3, :3].T
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    return v, n, t
