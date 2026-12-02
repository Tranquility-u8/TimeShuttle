"""Generate modular flush-mounted angled linear wash fixture SM_CH_OmenBeamFixture.obj in UE cm.

Local axes (in UE after OBJ import with standard -Y/Z orientation — verified on import):
  - Length along X: [-114, +114] cm (228 cm housing, matching Beam 1/2 211 cm diffuser style)
  - Top mounting flange at Z = 0 (mounts flush against underside of Art_CH_OmenBeam at Z = 1336.2)
  - Body drops to Z = -13 cm with a crisp 45-degree chamfered emitting face facing (+Y, -Z)
  - Three recessed diffuser cells along X with Alloy trim lip and dark Joint reveal
"""
from pathlib import Path
import math

OUT_OBJ = Path(r"e:\Capstone\Test\TimeShuttle\SourceAssets\Chapter1\CentralHall\Environment\SM_CH_OmenBeamFixture.obj")
OUT_MTL = OUT_OBJ.with_suffix(".mtl")


class ObjBuilder:
    def __init__(self):
        self.verts = []
        self.uvs = []
        self.normals = []
        self.groups = {}  # mat -> list of faces (each face = list of (vi, ti, ni))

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
        # Convert UE (X, Y, Z) to standard OBJ right-handed (X, -Y, Z) or keep UE axes?
        # UE Legacy OBJ importer maps OBJ (X, Y, Z) -> UE (X, Z, Y) or (X, -Y, Z) depending on settings;
        # Wait: UE FBX/OBJ Legacy importer imports (X, Y, Z) with +Y -> -Y when convert_scene=True, OR
        # let's test and verify bounding box in UE Python immediately upon import!
        # Using standard right-handed (x, y, z) with outward normal check:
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

    def prism_x(self, x0, x1, profile_yz, mat):
        """Extrude a closed 2D polygon in (Y, Z) along X from x0 to x1."""
        # Profile expected CCW in (Y, Z)
        n_pts = len(profile_yz)
        # Side faces
        for i in range(n_pts):
            y_a, z_a = profile_yz[i]
            y_b, z_b = profile_yz[(i + 1) % n_pts]
            dy, dz = y_b - y_a, z_b - z_a
            # Outward normal for CCW polygon in (Y, Z) is (0, dz, -dy)
            n = (0.0, dz, -dy)
            self.quad([(x0, y_a, z_a), (x1, y_a, z_a), (x1, y_b, z_b), (x0, y_b, z_b)], n, mat)
        # Fan-triangulate caps (polygon is convex)
        cy = sum(p[0] for p in profile_yz) / n_pts
        cz = sum(p[1] for p in profile_yz) / n_pts
        for i in range(n_pts):
            y_a, z_a = profile_yz[i]
            y_b, z_b = profile_yz[(i + 1) % n_pts]
            # x0 cap (-X normal)
            self.quad([(x0, cy, cz), (x0, y_b, z_b), (x0, y_a, z_a), (x0, cy, cz)], (-1, 0, 0), mat)
            # x1 cap (+X normal)
            self.quad([(x1, cy, cz), (x1, y_a, z_a), (x1, y_b, z_b), (x1, cy, cz)], (1, 0, 0), mat)

    def write(self, obj_path: Path, mtl_path: Path):
        mtl_lines = []
        for mat in self.groups:
            mtl_lines.append(f"newmtl {mat}\nKd 0.5 0.5 0.5\n")
        mtl_path.write_text("\n".join(mtl_lines), encoding="utf-8")

        lines = [f"mtllib {mtl_path.name}", "o SM_CH_OmenBeamFixture"]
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
                # Avoid degenerate 4th vertex on triangles
                pts = f[:-1] if f[-1][0] == f[0][0] else f
                lines.append("f " + " ".join(f"{vi}/{ti}/{ni}" for vi, ti, ni in pts))
        obj_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build():
    b = ObjBuilder()

    # 1. Two mounting brackets + continuous top flange flush against beam underside (Z = 0 down to Z = -2.5)
    b.box(0.0, 0.0, -1.2, 232.0, 26.0, 2.4, "Graphite")
    for bx in (-92.0, 0.0, 92.0):
        b.box(bx, -4.0, -2.6, 14.0, 22.0, 2.8, "Alloy")

    # 2. Main beveled housing (CCW in Y-Z plane):
    # Back vertical wall at Y = -11, Top at Z = -2.2, Front vertical lip at Y = +12 down to Z = -4.2,
    # 45-degree sloped optical face from (Y=+12, Z=-4.2) to (Y=+2, Z=-13.2), Bottom flat at Z = -13.2 back to Y = -11
    profile = [
        (-11.0, -13.2),
        (2.0, -13.2),
        (12.0, -4.2),
        (12.0, -2.2),
        (-11.0, -2.2),
    ]
    b.prism_x(-114.0, 114.0, profile, "Graphite")

    # 3. End caps / protective side flanges (slightly proud of the angled face for clean architectural silhouette)
    for ex in (-114.5, 114.5):
        b.box(ex, 0.5, -7.8, 3.0, 24.5, 11.4, "Graphite")

    # 4. Brushed steel accent trim strips running along top and bottom edge of the 45-deg sloped face
    # Normal of sloped face from (2, -13.2) to (12, -4.2): dy=10, dz=9 -> outward normal (0, 9, -10) normalized
    ny, nz = 9.0 / math.hypot(9.0, 10.0), -10.0 / math.hypot(9.0, 10.0)
    def sloped_quad(x0, x1, t0, t1, offset, mat):
        # t in [0..1] goes from bottom-front (2, -13.2) to top-front (12, -4.2)
        ya = 2.0 + 10.0 * t0 + ny * offset
        za = -13.2 + 9.0 * t0 + nz * offset
        yb = 2.0 + 10.0 * t1 + ny * offset
        zb = -13.2 + 9.0 * t1 + nz * offset
        b.quad([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], (0.0, ny, nz), mat)

    # Dark seam backing recess across the sloped face
    sloped_quad(-110.0, 110.0, 0.06, 0.94, 0.25, "Joint")
    # Alloy top & bottom crisp bezel rails
    sloped_quad(-111.0, 111.0, 0.92, 0.99, 0.55, "Alloy")
    sloped_quad(-111.0, 111.0, 0.01, 0.08, 0.55, "Alloy")

    # 5. Three glowing LED diffuser cells along X (matching Beam 1/2 3-cell diffuser rhythm!)
    for cx in (-70.0, 0.0, 70.0):
        sloped_quad(cx - 31.0, cx + 31.0, 0.16, 0.84, 0.50, "Diffuser")

    b.write(OUT_OBJ, OUT_MTL)
    print(f"Wrote {OUT_OBJ} ({len(b.verts)} verts, {sum(len(v) for v in b.groups.values())} faces, slots={list(b.groups.keys())})")


if __name__ == "__main__":
    build()
