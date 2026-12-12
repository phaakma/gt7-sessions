"""Generate the two simple racing-car models (GLB) used by the 3D replay.

  tools/ref/car_formula.glb/.json  open-wheel car, about Super Formula size (wheelbase 3.1 m)
  tools/ref/car_gt.glb/.json       closed-body Gr.4-style car (wheelbase 2.5 m)

The .json files hold flat vertex arrays (x right, y forward, z up) that the app draws itself;
the .glb files are the same models in a standard format.

Units are metres, glTF Y-up, nose towards +Z, origin on the ground midway between the axles.
The app scales each model to the lap's wheelbase_m. build_replay_app.py embeds both files.

Usage:
  uv run --isolated --no-project --managed-python python -I tools/make_car_models.py
"""
import json
import math
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

MATERIALS = {  # name: (rgb, metallic, roughness)
    "body": ((0.93, 0.93, 0.93), 0.2, 0.45),
    "accent": ((0.79, 0.64, 0.15), 0.3, 0.4),
    "carbon": ((0.06, 0.06, 0.07), 0.1, 0.6),
    "tyre": ((0.03, 0.03, 0.03), 0.0, 0.9),
    "rim": ((0.55, 0.56, 0.58), 0.8, 0.3),
    "glass": ((0.08, 0.11, 0.15), 0.6, 0.15),
    "helmet": ((0.95, 0.80, 0.10), 0.1, 0.3),
    "light": ((1.0, 0.95, 0.8), 0.0, 0.3),
}


class Builder:
    def __init__(self):
        self.parts = {m: ([], [], []) for m in MATERIALS}  # positions, normals, indices

    @staticmethod
    def _orient(pts, n):
        """Return pts wound counter-clockwise around the intended outward normal n, and the face normal."""
        a, b, c = pts[0], pts[1], pts[2]
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        g = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        L = math.sqrt(sum(x * x for x in g)) or 1
        g = tuple(x / L for x in g)
        if sum(g[i] * n[i] for i in range(3)) < 0:
            return list(reversed(pts)), tuple(-x for x in g)
        return list(pts), g

    def quad(self, mat, a, b, c, d, n):
        pts, g = self._orient([a, b, c, d], n)
        pos, nor, idx = self.parts[mat]
        base = len(pos)
        pos += pts
        nor += [g] * 4
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]

    def tri(self, mat, a, b, c, n):
        pts, g = self._orient([a, b, c], n)
        pos, nor, idx = self.parts[mat]
        base = len(pos)
        pos += pts
        nor += [g] * 3
        idx += [base, base + 1, base + 2]

    def box(self, mat, c, s, taper=1.0):
        """Box centred at c with size s. taper < 1 shrinks the +Z end in x and y."""
        cx, cy, cz = c
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2

        def v(sx, sy, sz):
            k = taper if sz > 0 else 1.0
            return (cx + sx * hx * k, cy + sy * hy * k, cz + sz * hz)

        faces = [
            ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]),
            ((-1, 0, 0), [(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)]),
            ((0, 1, 0), [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)]),
            ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
            ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
            ((0, 0, -1), [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)]),
        ]
        for n, ks in faces:
            self.quad(mat, *(v(*k) for k in ks), n)

    def wheel(self, c, r, w, seg=20):
        """Wheel with its axle along X."""
        cx, cy, cz = c
        h = w / 2
        ring = [(math.cos(2 * math.pi * i / seg), math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            (y0, z0), (y1, z1) = ring[i], ring[(i + 1) % seg]
            ym, zm = (y0 + y1) / 2, (z0 + z1) / 2
            L = math.hypot(ym, zm)
            self.quad("tyre", (cx - h, cy + r * y0, cz + r * z0), (cx - h, cy + r * y1, cz + r * z1),
                      (cx + h, cy + r * y1, cz + r * z1), (cx + h, cy + r * y0, cz + r * z0), (0, ym / L, zm / L))
            for sx in (-1, 1):  # side walls (tyre) and rim discs
                x = cx + sx * h
                ri = r * 0.62
                self.quad("tyre", (x, cy + ri * y0, cz + ri * z0), (x, cy + ri * y1, cz + ri * z1),
                          (x, cy + r * y1, cz + r * z1), (x, cy + r * y0, cz + r * z0), (sx, 0, 0))
                self.tri("rim", (x, cy, cz), (x, cy + ri * y0, cz + ri * z0), (x, cy + ri * y1, cz + ri * z1), (sx, 0, 0))

    def flat(self, path, wheelbase):
        """Write the model as flat arrays for the app's own WebGL renderer, in its frame:
        x to the car's right, y forward, z up (glTF x is the car's left, y up, z forward)."""
        pos, nrm, col, idx = [], [], [], []
        for name, (p, nr, ix) in self.parts.items():
            if not p:
                continue
            base = len(pos) // 3
            rgb = [round(c * 255) for c in MATERIALS[name][0]]
            for (x, y, z), (nx, ny, nz) in zip(p, nr):
                pos += [round(-x, 4), round(z, 4), round(y, 4)]
                nrm += [round(-nx, 4), round(nz, 4), round(ny, 4)]
                col += rgb
            idx += [base + i for i in ix]
        xs, ys, zs = pos[0::3], pos[1::3], pos[2::3]
        size = [round(max(v) - min(v), 3) for v in (xs, zs, ys)]  # width, height, length
        json.dump({"wheelbase": wheelbase, "size": size, "pos": pos, "nrm": nrm, "col": col, "idx": idx},
                  open(path, "w", encoding="utf-8"), separators=(",", ":"))
        return len(pos) // 3

    def glb(self, path):
        bin_ = bytearray()
        accessors, views, prims, mats = [], [], [], []
        for mi, (name, (pos, nor, idx)) in enumerate((k, v) for k, v in self.parts.items() if v[0]):
            rgb, metal, rough = MATERIALS[name]
            mats.append({"name": name, "pbrMetallicRoughness": {
                "baseColorFactor": [*rgb, 1.0], "metallicFactor": metal, "roughnessFactor": rough}})
            attrs = {}
            for key, data in (("POSITION", pos), ("NORMAL", nor)):
                off = len(bin_)
                for p in data:
                    bin_ += struct.pack("<3f", *p)
                views.append({"buffer": 0, "byteOffset": off, "byteLength": len(bin_) - off, "target": 34962})
                acc = {"bufferView": len(views) - 1, "componentType": 5126, "count": len(data), "type": "VEC3"}
                if key == "POSITION":
                    acc["min"] = [min(p[i] for p in data) for i in range(3)]
                    acc["max"] = [max(p[i] for p in data) for i in range(3)]
                accessors.append(acc)
                attrs[key] = len(accessors) - 1
            off = len(bin_)
            bin_ += struct.pack(f"<{len(idx)}H", *idx)
            while len(bin_) % 4:
                bin_ += b"\0"
            views.append({"buffer": 0, "byteOffset": off, "byteLength": len(idx) * 2, "target": 34963})
            accessors.append({"bufferView": len(views) - 1, "componentType": 5123, "count": len(idx), "type": "SCALAR"})
            prims.append({"attributes": attrs, "indices": len(accessors) - 1, "material": len(mats) - 1})
        gltf = {"asset": {"version": "2.0", "generator": "GT7 make_car_models.py"},
                "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "car"}],
                "meshes": [{"primitives": prims}], "materials": mats, "accessors": accessors,
                "bufferViews": views, "buffers": [{"byteLength": len(bin_)}]}
        js = json.dumps(gltf, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_))
        out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(bin_), 0x004E4942) + bin_
        open(path, "wb").write(out)
        return len(out)


def formula():
    b = Builder()
    wb = 3.1
    zf, zr = wb / 2, -wb / 2
    b.box("carbon", (0, 0.05, -0.2), (1.35, 0.04, 3.2))              # floor
    b.box("body", (0, 0.36, 0.1), (0.78, 0.44, 2.2))                 # monocoque
    b.box("body", (0, 0.30, 1.85), (0.42, 0.26, 1.3), taper=0.55)    # nose
    b.box("body", (0.56, 0.31, -0.35), (0.38, 0.34, 1.5))            # sidepods
    b.box("body", (-0.56, 0.31, -0.35), (0.38, 0.34, 1.5))
    b.box("accent", (0, 0.60, -0.95), (0.46, 0.44, 1.3), taper=0.8)  # engine cover
    b.box("carbon", (0, 0.86, -0.25), (0.28, 0.22, 0.35))            # airbox
    b.box("helmet", (0, 0.70, 0.35), (0.24, 0.24, 0.28))             # driver
    b.box("carbon", (0, 0.10, 2.42), (1.9, 0.05, 0.42))              # front wing
    b.box("carbon", (0.93, 0.17, 2.42), (0.03, 0.18, 0.46))
    b.box("carbon", (-0.93, 0.17, 2.42), (0.03, 0.18, 0.46))
    b.box("carbon", (0, 0.94, -2.28), (1.0, 0.08, 0.36))             # rear wing
    b.box("accent", (0, 0.82, -2.28), (1.0, 0.05, 0.3))
    b.box("carbon", (0.5, 0.78, -2.28), (0.03, 0.42, 0.5))
    b.box("carbon", (-0.5, 0.78, -2.28), (0.03, 0.42, 0.5))
    b.box("carbon", (0, 0.62, -2.05), (0.05, 0.4, 0.18))             # wing pylon
    for sx in (-1, 1):                                                # suspension arms
        b.box("carbon", (sx * 0.6, 0.33, zf), (0.55, 0.03, 0.06))
        b.box("carbon", (sx * 0.6, 0.35, zr), (0.55, 0.03, 0.06))
        b.wheel((sx * 0.80, 0.33, zf), 0.33, 0.30)
        b.wheel((sx * 0.76, 0.35, zr), 0.35, 0.38)
    return b


def gt():
    b = Builder()
    wb = 2.5
    zf, zr = wb / 2, -wb / 2
    b.box("body", (0, 0.52, 0.0), (1.92, 0.62, 4.2))                 # lower body
    b.box("body", (0, 0.86, 1.35), (1.8, 0.1, 1.3), taper=0.95)      # bonnet
    b.box("glass", (0, 1.02, -0.25), (1.5, 0.42, 2.0), taper=0.9)    # cabin
    b.box("body", (0, 1.25, -0.4), (1.38, 0.05, 1.35))               # roof
    b.box("accent", (0, 0.62, 0.0), (1.94, 0.12, 4.0))               # stripe
    b.box("carbon", (0, 0.14, 2.12), (1.9, 0.05, 0.22))              # splitter
    b.box("carbon", (0, 1.28, -1.95), (1.75, 0.06, 0.32))            # rear wing
    b.box("carbon", (0.6, 1.02, -1.95), (0.04, 0.48, 0.2))
    b.box("carbon", (-0.6, 1.02, -1.95), (0.04, 0.48, 0.2))
    for sx in (-1, 1):
        b.box("light", (sx * 0.65, 0.68, 2.1), (0.38, 0.1, 0.03))
        b.wheel((sx * 0.83, 0.33, zf), 0.33, 0.28)
        b.wheel((sx * 0.83, 0.33, zr), 0.33, 0.28)
    return b


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "ref"), exist_ok=True)
    for name, fn, wb in (("car_formula", formula, 3.1), ("car_gt", gt, 2.5)):
        b = fn()
        n = b.glb(os.path.join(HERE, "ref", name + ".glb"))
        v = b.flat(os.path.join(HERE, "ref", name + ".json"), wb)
        print(f"wrote tools/ref/{name}.glb ({n} bytes) and {name}.json ({v} vertices)")
