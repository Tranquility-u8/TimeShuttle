"""Generate slim flush-mounted under-catwalk ceiling linear light fixture SM_CH_UnderGalleryFixture.obj.

Mounts flush against the B-floor catwalk soffit underside (Z = 495.0 cm):
  - Oriented along Y (corridor length): [-72, +72] cm (144 cm long)
  - Width across X (corridor width): [-13, +13] cm (26 cm wide)
  - Drops from Z = 0 down to Z = -3.4 cm
  - 3-cell glowing diffuser facing straight down (-Z), matching atrium linear diffuser language.
"""
from pathlib import Path
import math

OUT_OBJ = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Environment\SM_CH_UnderGalleryFixture.obj")
OUT_MTL = OUT_OBJ.with_suffix(".mtl")


class ObjBuilder:
    def __init__(self):
        self.verts = []
        self.uvs = []
        self.normals = []
        self.groups = {}

    def _add_v(self, p):
        self.verts.append(p)
        return len(self.verts)

    def _add_uv(self, uv):
        self.uvs.append(uv)
        return len(self.uvs)

    def _add_n(self, n):
        l = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
        self.normals.append((n[0] / l, n[1] / l, n[2] / l))
        return len(self.normals)

    def quad(self, pts, normal, mat):
        p0, p1, p2, p3 = pts
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        cr = (
            e1[1] * e2[2] - e1[2] * e2[1],
            e1[2] * e2[0] - e1[0] * e2[2],
            e1[0] * e2[1] - e1[1] * e2[0],
        )
        dot = cr[0] * normal[0] + cr[1] * normal[1] + cr[2] * normal[2]
        ordered = list(pts) if dot >= 0 else list(reversed(pts))
        ni = self._add_n(normal)
        ax = max(range(3), key=lambda k: abs(normal[k]))
        u_ax, v_ax = [k for k in range(3) if k != ax]
        face = []
        for p in ordered:
            vi = self._add_v(p)
            ti = self._add_uv((p[u_ax] / 100.0, p[v_ax] / 100.0))
            face.append((vi, ti, ni))
        self.groups.setdefault(mat, []).append(face)

    def box(self, cx, cy, cz, sx, sy, sz, mat):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        y0, y1 = cy - hy, cy + hy
        z0, z1 = cz - hz, cz + hz
        self.quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mat)
        self.quad([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mat)
        self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mat)
        self.quad([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mat)
        self.quad([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mat)
        self.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mat)

    def write(self, obj_path: Path, mtl_path: Path):
        mtl_lines = [f"newmtl {m}\nKd 0.5 0.5 0.5\n" for m in self.groups]
        mtl_path.write_text("\n".join(mtl_lines), encoding="utf-8")
        lines = [f"mtllib {mtl_path.name}", "o SM_CH_UnderGalleryFixture"]
        for v in self.verts:
            lines.append(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}")
        for uv in self.uvs:
            lines.append(f"vt {uv[0]:.5f} {uv[1]:.5f}")
        for n in self.normals:
            lines.append(f"vn {n[0]:.5f} {n[1]:.5f} {n[2]:.5f}")
        for mat, faces in self.groups.items():
            lines.append(f"g {mat}")
            lines.append(f"usemtl {mat}")
            for f in faces:
                lines.append("f " + " ".join(f"{vi}/{ti}/{ni}" for vi, ti, ni in f))
        obj_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build():
    b = ObjBuilder()
    # Main graphite ceiling housing flush against Z=0 down to Z=-2.8
    b.box(0.0, 0.0, -1.4, 26.0, 144.0, 2.8, "Graphite")
    # Crisp alloy trim rails along both long edges
    for sx in (-12.2, 12.2):
        b.box(sx, 0.0, -2.9, 1.4, 140.0, 0.6, "Alloy")
    # Dark inner joint recess
    b.box(0.0, 0.0, -2.9, 20.5, 134.0, 0.4, "Joint")
    # 3 recessed glowing diffuser cells along Y
    for cy in (-43.0, 0.0, 43.0):
        b.box(0.0, cy, -3.25, 16.5, 39.0, 0.5, "Diffuser")
    b.write(OUT_OBJ, OUT_MTL)
    print(f"Wrote {OUT_OBJ} ({len(b.verts)} verts, {sum(len(v) for v in b.groups.values())} faces)")


if __name__ == "__main__":
    build()
