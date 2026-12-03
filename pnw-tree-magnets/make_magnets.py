"""Turn the hi3D tree GLBs into half-tree fridge magnets.

Each tree is cut in half down the middle, front to back. The front half lies flat
against the fridge on its cut face, which gets up to MAX_MAGNETS pockets for disc
magnets. Each pocket is closed by a thin glue-in lid that sits flush with the
back, so the magnets are hidden.

The half is also written as a painted 3MF for a 4-toolhead printer: every
triangle takes the colour of the hi3D texture nearest it, read as one of FILAMENTS
and then mapped onto its batch's 2 greens + 2 browns (BATCHES). The two batches
differ only in T2, so switching between them is a single spool swap.

Run: python3 make_magnets.py   (needs trimesh, manifold3d, shapely, fast-simplification, scipy, scikit-image)
All dimensions are in millimetres; tweak the constants below and re-run.
"""
import pathlib
import zipfile
import numpy as np
import trimesh
import manifold3d
from shapely import contains_xy
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = pathlib.Path(__file__).parent
OUT = HERE / "stl"
OUT.mkdir(exist_ok=True)

HEIGHT = 75.0          # finished height of each tree, base to tip
MAGNETS = [(6.0, 3.0), (5.0, 2.0)]   # disc magnets (diameter, thickness), largest first;
                                     # each tree gets the largest that fits its back
CLEARANCE = 0.3        # added to the pocket diameter for a press/glue fit
LID = 1.0              # glue-in lid over each magnet, flush with the back
LID_CLEARANCE = 0.15   # taken off the lid diameter so it drops in
DEPTH_EXTRA = 0.2      # room for glue between magnet and lid
MIN_WALL = 1.2         # plastic required around each pocket
CEILING = 1.2          # solid plastic required in front of each pocket
MAX_MAGNETS = 1        # one magnet holds a tree this size
CUT_BACK = [0.0, 1.0, 2.0, 3.0, 4.0]  # how far behind the middle the cut may move to
                                     # leave more plastic in front of the magnets
MIN_SPACING = 10.0     # centre to centre, so the magnets spread the load
FACES = 400_000        # decimate the 2M-face scans to this
RES = 64               # pocket circle smoothness
MIN_NECK = 1.4        # anything joined to the tree through less than this is weak
TWIG_R = 0.9          # radius of the twigs that tie weak or loose pieces back to the tree
RELIEF = {"pacific-madrone": 0.55}   # trees printed as a solid relief, squashed to this
                                     # fraction of their depth: nothing overhangs at all
VOXEL = 0.2           # grid used to measure thickness
NAME_DEPTH = 0.6       # the tree's name is pressed this deep into the flat back
NAME_ROOF = 1.0        # solid plastic left over the lettering
NAME_MARGIN = 1.0      # clear plastic around the name
NAME_SIZES = [6.0, 5.5, 5.0, 4.5, 4.0, 3.5]   # font sizes tried, largest first (capitals ~0.73 of this)
TOOLHEADS = 4          # filaments per print (Snapmaker U1)
SMOOTHING = 3          # passes of majority vote, so lone triangles don't cost a tool change
NEIGHBOURS = 32        # texture samples averaged for each triangle
SHADOW_L = 22          # samples darker than this (CIELAB lightness) are baked-in shadow

# Filaments on hand. The hexes are stand-ins for drawing the preview; the spools
# you load decide what actually prints.
SPOOLS = {
    "medium green": [0x45, 0x6E, 0x3C],
    "dark green":   [0x26, 0x40, 0x28],
    "light green":  [0x7E, 0xA3, 0x4F],
    "dark brown":   [0x4A, 0x2C, 0x1A],
    "medium brown": [0x86, 0x55, 0x2E],
}

# Two batches, 2 greens + 2 browns each. Only T2 changes between them, so moving
# from one batch to the other is a single spool swap.
BATCHES = {
    "A": ["medium green", "dark green", "dark brown", "medium brown"],    # T1-T4
    "B": ["medium green", "light green", "dark brown", "medium brown"],
}
TREE_BATCH = {
    "douglas-fir": "A", "sitka-spruce": "A", "western-hemlock": "A",
    "western-red-cedar": "B", "pacific-madrone": "B", "bigleaf-maple": "B",
}
DARK_BROWN, MID_BROWN = 2, 3
LEAF_CHROMA = 26      # maple: brown-looking texture more colourful than this is shaded leaf
LIGHT_SPLIT = 55       # percentile of texture lightness above which a surface takes the lighter shade

# The colours the hi3D textures are read into before they're mapped onto a batch.
FILAMENTS = np.array([
    [0x29, 0x43, 0x29],   # dark forest green: needles, leaves
    [0x48, 0x68, 0x43],   # moss green: lighter needles, moss
    [0x5D, 0x34, 0x1E],   # brown: trunks, bark, bases
    [0xBA, 0x74, 0x26],   # golden amber: maple leaves, madrone bark and berries
])
FOREST, MOSS, BROWN, AMBER = range(4)

TREES = ["douglas-fir", "western-red-cedar", "sitka-spruce",
         "western-hemlock", "pacific-madrone", "bigleaf-maple"]



def load(name):
    """GLB (Y up, front +Z, 1 unit tall) -> merged Z-up mesh, front facing -Y,
    scaled to HEIGHT with its base at z=0.

    Also returns the GLB's own vertices with their texture colour, already
    moved into the same frame, for painting the finished part."""
    g = trimesh.load(HERE / f"{name}.glb").to_geometry()
    tex = np.asarray(g.visual.material.baseColorTexture.convert("RGB"))
    uv = np.clip(g.visual.uv, 0, 1)
    px = (uv[:, 0] * (tex.shape[1] - 1)).round().astype(int)
    py = ((1 - uv[:, 1]) * (tex.shape[0] - 1)).round().astype(int)
    colours = tex[py, px]

    m = trimesh.Trimesh(g.vertices, g.faces, process=True)   # drops UVs so seams merge
    m.merge_vertices(digits_vertex=6)
    frame = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    m.apply_transform(frame)
    scale = trimesh.transformations.scale_matrix(HEIGHT / m.extents[2])
    m.apply_transform(scale)
    shift = trimesh.transformations.translation_matrix(-np.array([*m.centroid[:2], m.bounds[0][2]]))
    m.apply_transform(shift)
    painted = trimesh.transform_points(g.vertices, shift @ scale @ frame)
    return m, (painted, colours)


def decimate(m):
    import fast_simplification
    v, f = fast_simplification.simplify(m.vertices, m.faces, 1 - FACES / len(m.faces))
    return trimesh.Trimesh(v, f, process=True)


def to_manifold(m):
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.asarray(m.vertices, np.float32),
        tri_verts=np.asarray(m.faces, np.uint32)))


def section(solid, z):
    """Cross-section of the solid at height z, as shapely (multi)polygons."""
    rings = [Polygon(r) for r in solid.slice(z).to_polygons() if len(r) >= 3]
    return unary_union([r for r in rings if r.exterior.is_ccw]).difference(
        unary_union([r for r in rings if not r.exterior.is_ccw]))


def _common(solid, zs):
    """Region solid at every one of the heights zs."""
    region = section(solid, zs[0])
    for z in zs[1:]:
        region = region.intersection(section(solid, z))
    return region


def _arrays(solid):
    mesh = solid.to_mesh()
    return dict(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts)


def half(solid, back=0.0):
    """Front half of the tree, cut `back` mm behind the middle of its base and
    laid on its cut face: back at z=0, front facing +z, top of the tree at +y.
    Also returns the transform that takes the whole tree into that frame."""
    yc = section(solid, 1.0).centroid.y + back
    front = solid.trim_by_plane([0, -1, 0], -yc).translate([0, -yc, 0])
    lay = (trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
           @ trimesh.transformations.translation_matrix([0, -yc, 0]))
    return front.rotate([-90, 0, 0]), lay


def pocket_size(magnet):
    """Pocket radius and depth (lid + magnet + glue room) for a (diameter, thickness) magnet."""
    d, t = magnet
    return (d + CLEARANCE) / 2, LID + t + DEPTH_EXTRA


def pocket_region(solid, magnet):
    """Where a pocket centre may go: enough plastic round and in front of the magnet."""
    r, depth = pocket_size(magnet)
    sides = _common(solid, np.linspace(0.05, depth, 5))
    cover = _common(solid, np.linspace(depth, depth + CEILING, 3))
    return sides.buffer(-(r + MIN_WALL)).intersection(cover.buffer(-r))


def place_pockets(solid, magnet, keep_out=None):
    """Up to MAX_MAGNETS pocket centres on the back face. The first sits nearest
    the tree's centre of mass, so it hangs balanced, the rest as far from the others as
    possible but at least MIN_SPACING apart."""
    ok = pocket_region(solid, magnet)
    if keep_out is not None:
        ok = ok.difference(keep_out)
    if ok.is_empty:
        return []
    xs, ys = np.meshgrid(*(np.arange(lo, hi, 0.25) for lo, hi in
                           zip(ok.bounds[:2], ok.bounds[2:])))
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    pts = pts[contains_xy(ok, pts[:, 0], pts[:, 1])]
    if len(pts) == 0:
        return []
    middle = trimesh.Trimesh(**_arrays(solid)).center_mass[:2]
    chosen = [pts[np.argmin(np.hypot(*(pts - middle).T))]]
    while len(chosen) < MAX_MAGNETS:
        gap = np.min([np.hypot(*(pts - c).T) for c in chosen], axis=0)
        if gap.max() < MIN_SPACING:
            break
        chosen.append(pts[np.argmax(gap)])
    return chosen


def voxels(solid):
    """Solid as a boolean grid [z, y, x] of VOXEL cubes, and the grid's origin."""
    b = np.array(solid.bounding_box())
    lo, hi = b[:3], b[3:]
    axes = [np.arange(lo[i] + VOXEL / 2, hi[i], VOXEL) for i in range(3)]
    X, Y = np.meshgrid(axes[0], axes[1])
    grid = np.zeros((len(axes[2]), *X.shape), bool)
    for k, z in enumerate(axes[2]):
        grid[k] = contains_xy(section(solid, z), X, Y)
    return grid, lo + VOXEL / 2


def weak_pieces(solid):
    """Pieces that are loose, or joined to the tree only through a neck thinner than
    MIN_NECK. The grid is eroded by half of MIN_NECK: whatever survives but is cut off
    from the biggest surviving body is such a piece. Returns, for each, the pair of
    points (inside the piece, inside the tree) to join with a twig."""
    from scipy import ndimage
    from scipy.spatial import cKDTree
    grid, origin = voxels(solid)
    core = ndimage.distance_transform_edt(grid) * VOXEL > MIN_NECK / 2
    labels, n = ndimage.label(core)
    if n < 2:
        return []
    sizes = np.bincount(labels.ravel())[1:]
    main = np.argmax(sizes) + 1
    to_mm = lambda idx: origin + idx[:, ::-1] * VOXEL          # (z, y, x) -> (x, y, z)
    tree = cKDTree(to_mm(np.argwhere(labels == main)))
    joins = []
    for k in range(1, n + 1):
        if k == main:
            continue
        pts = to_mm(np.argwhere(labels == k))
        d, near = tree.query(pts)
        i = np.argmin(d)
        joins.append((pts[i], tree.data[near[i]]))
    return joins


def twig(a, b, r=TWIG_R):
    """Round-ended rod from a to b."""
    d = np.asarray(b, float) - a
    length = max(np.linalg.norm(d), 1e-3)
    rot = trimesh.geometry.align_vectors([0, 0, 1], d / length)
    rot[:3, 3] = a
    rod = manifold3d.Manifold.cylinder(length, r, r, RES).transform(rot[:3])
    ends = [manifold3d.Manifold.sphere(r, RES).translate(list(p)) for p in (a, b)]
    return rod + ends[0] + ends[1]


def tie_down(solid):
    """Join every weak or loose piece to the tree with a twig, until nothing is left
    hanging by a thin neck; then drop specks too thin to have joined anything."""
    twigs = []
    for _ in range(10):
        solid = solid.trim_by_plane([0, 0, 1], 0.0)           # keep the back flat
        solid = max(solid.decompose(), key=lambda p: p.volume())
        joins = weak_pieces(solid)
        if not joins:
            return solid, twigs
        for a, b in joins:
            solid = solid + twig(a, b)
        twigs += joins
    raise SystemExit(f"still {len(joins)} weak pieces after tying down")


def support_fill(solid, straight_down=False):
    """Fill under every overhang with a slope no steeper than 45 degrees, down to the back.
    The half prints flat on its back, so this is everything a slicer would otherwise hold
    up with supports. It sits under parts of the tree, so it can't be seen from the front.
    Working top down on the voxel grid, each layer must cover the layer above shrunk by
    one voxel (0.2 mm per 0.2 mm layer: 45 degrees along x and y, gentler on diagonals).
    straight_down fills vertically instead, making a solid relief with no overhang at all."""
    from scipy import ndimage
    from skimage.measure import marching_cubes
    grid, origin = voxels(solid)
    need = grid.copy()
    cross = ndimage.generate_binary_structure(2, 1)
    for k in range(len(need) - 2, -1, -1):
        need[k] |= need[k + 1] if straight_down else ndimage.binary_erosion(need[k + 1], cross)
    added = need & ~grid
    if added.sum() * VOXEL ** 3 < 1.0:
        return solid, 0.0
    region = ndimage.binary_dilation(added, iterations=2) & need   # overlap so it fuses
    v, f, _, _ = marching_cubes(np.pad(region, 1).astype(np.float32), 0.5, spacing=(VOXEL,) * 3)
    v = v[:, ::-1] + origin - VOXEL                              # (z, y, x) -> (x, y, z), undo pad
    fill = trimesh.Trimesh(v, f, process=True)
    if fill.volume < 0:
        fill.invert()
    solid = (solid + to_manifold(fill)).trim_by_plane([0, 0, 1], 0.0)
    return max(solid.decompose(), key=lambda p: p.volume()), added.sum() * VOXEL ** 3


def name_layouts(text, size):
    """Ways to set the name: one line, then two lines, each flat and then turned to read
    up the trunk. Each is a list of outline rings, centred on the origin, reading
    normally as seen from behind the magnet."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    font = FontProperties(family="DejaVu Sans", weight="bold")
    splits = [[text]] + ([text.rsplit(" ", 1)] if " " in text else [])
    for turn in (0, 90):
        for lines in splits:
            rings = []
            for i, line in enumerate(lines):
                p = TextPath((0, 0), line, size=size, prop=font)
                rings += [r - [p.get_extents().width / 2, i * size * 1.15] for r in p.to_polygons()]
            pts = np.vstack(rings)
            mid = (pts.min(0) + pts.max(0)) / 2
            rot = np.array([[0, -1], [1, 0]]) if turn else np.eye(2)
            yield [(r - mid) @ rot.T for r in rings]


def place_name(solid, text, spots, keep):
    """Press the tree's name into the flat back (or, if it won't fit, just its last word,
    "Hemlock"), in the largest size that fits on solid
    plastic, as low as it can go, while leaving a place for the magnet: `spots` is where
    a pocket centre may go and `keep` how far it must stay from the lettering. Returns
    the solid, the size used and the area the magnet must keep out of."""
    from shapely import box
    from shapely.prepared import prep
    region = _common(solid, np.linspace(0.05, NAME_DEPTH + NAME_ROOF, 4)).buffer(-NAME_MARGIN)
    if region.is_empty:
        return solid, None, None
    from shapely.affinity import scale as flip
    behind = flip(region, -1, 1, origin=(0, 0))        # the back as seen from behind
    seen = prep(behind)
    x0, y0, x1, y1 = behind.bounds
    xc = behind.centroid.x
    for words, size in [(w, z) for w in dict.fromkeys([text, text.split()[-1]]) for z in NAME_SIZES]:
        for rings in name_layouts(words, size):       # full name first, then just the last word
            pts = np.vstack(rings)
            (lx, ly), (hx, hy) = pts.min(0), pts.max(0)
            best = None
            for y in np.arange(y0 - ly, y1 - hy, 0.5):           # lowest spot first
                for x in sorted(np.arange(x0 - lx, x1 - hx, 0.5), key=lambda x: abs(x - xc)):
                    b = box(x + lx, y + ly, x + hx, y + hy)
                    if seen.contains(b) and not spots.difference(    # room left for the magnet
                            flip(b, -1, 1, origin=(0, 0)).buffer(keep)).buffer(-0.25).is_empty:
                        best = x, y
                        break
                if best:
                    break
            if best:
                rings = [(r + best) * [-1, 1] for r in rings]     # back to the model's x
                cut = manifold3d.CrossSection(rings, manifold3d.FillRule.EvenOdd)
                b = flip(box(best[0] + lx, best[1] + ly, best[0] + hx, best[1] + hy), -1, 1, origin=(0, 0))
                return solid - cut.extrude(NAME_DEPTH + 1).translate([0, 0, -1]), size, b.buffer(keep)
    return solid, None, None


def name_under_base(solid, text):
    """Press the name into the flat underside of the base instead, reading from below with
    the tops of the letters towards the front. Returns the solid and the size used."""
    from shapely.geometry import box
    turn = np.array([[-1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # y up -> z up
    turn[2, 3] = -solid.bounding_box()[1]                                             # base on z=0
    named, size, _ = place_name(solid.transform(turn[:3]), text, box(-1e3, -1e3, 1e3, 1e3), 0)
    if size is None:
        return solid, None
    return named.transform(np.linalg.inv(turn)[:3]), size


def cylinders(points, r, h, z=0.0):
    return sum((manifold3d.Manifold.cylinder(h, r, r, RES).translate([x, y, z])
                for x, y in points), manifold3d.Manifold())


def lids(n, pocket_r):
    r = pocket_r - LID_CLEARANCE / 2
    return cylinders([(i * (2 * r + 3), 0) for i in range(n)], r, LID)


def make(name):
    m, painted = load(name)
    if not m.is_watertight:
        raise SystemExit(f"{name}: mesh is not watertight after merging")
    if len(m.faces) > FACES:
        m = decimate(m)
    solid = to_manifold(m)
    if solid.status() != manifold3d.Error.NoError:
        raise SystemExit(f"{name}: not a valid manifold ({solid.status()})")

    # Each candidate cut is tied down and filled under its overhangs before the magnets
    # are placed, since the fill gives the back more solid plastic to put them in.
    # Prefer the full MAX_MAGNETS, then the larger magnet, then the cut nearest the middle.
    cuts = {}

    def prepared(back):                 # keeps only the latest cut, to save memory
        if back not in cuts:
            cuts.clear()
            tree, lay = half(solid, back)
            if name in RELIEF:                # squash, fill straight down, then tie down
                depth = RELIEF[name]
                tree = tree.scale([1, 1, depth])
                lay = np.diag([1, 1, depth, 1]) @ lay
                tree, filled = support_fill(tree, straight_down=True)
                tree, twigs = tie_down(tree)
            else:
                tree, twigs = tie_down(tree)
                tree, filled = support_fill(tree)
            cuts[back] = tree, lay, twigs, filled
        return cuts[back]

    best = None
    for magnet, back in [(magnet, back) for magnet in MAGNETS for back in CUT_BACK]:
        tree, lay, twigs, filled = prepared(back)
        pockets = place_pockets(tree, magnet)
        if len(pockets) >= MAX_MAGNETS:
            best = magnet, back, pockets
            break
        if pockets and best is None:
            best = magnet, back, pockets
    if best is None:
        raise SystemExit(f"{name}: no room on the back for any of the magnets")
    magnet, back, pockets = best
    tree, lay, twigs, filled = prepared(back)
    r, depth = pocket_size(magnet)
    # The name goes on first, then the magnet as near the centre of mass as it can
    # go without touching the lettering.
    tree, name_size, name_area = place_name(tree, name.replace("-", " ").title(),
                                            pocket_region(tree, magnet), r + MIN_WALL)
    name_on = "back"
    if name_area is not None:
        pockets = place_pockets(tree, magnet, keep_out=name_area)
    else:                                     # no room on the back: under the base
        tree, name_size = name_under_base(tree, name.replace("-", " ").title())
        name_on = "under base"
    tree -= cylinders(pockets, r, depth + 1, -1)
    tree = max(tree.decompose(), key=lambda p: p.volume())   # slivers the pockets cut off

    out = trimesh.Trimesh(**_arrays(tree))
    out.update_faces(out.nondegenerate_faces())
    out = max(out.split(only_watertight=False), key=lambda p: len(p.faces))   # rounding slivers
    out.export(OUT / f"{name}-half.stl")
    trimesh.Trimesh(**_arrays(lids(len(pockets), r))).export(OUT / f"{name}-lids.stl")

    # Colour of the nearest textured hi3D vertices, for every triangle of the half.
    # The texture has shadows baked into its crevices, near black, which must not
    # become a black filament: average only the neighbours that are out of shadow,
    # and leave a triangle with none of those (NaN) for paint() to fill from around it.
    from scipy.spatial import cKDTree
    where, colours = painted
    _, near = cKDTree(trimesh.transform_points(where, lay)).query(out.triangles_center, k=NEIGHBOURS)
    rgb = colours[near].astype(float)
    lit = (to_lab(rgb)[..., 0] > SHADOW_L)[..., None]
    rgb = np.where(lit.any(1), (rgb * lit).sum(1) / np.maximum(lit.sum(1), 1), np.nan)
    w, h, d = out.extents
    row = (f"| `stl/{name}-half.stl` + `-lids.stl` | {w:.0f} × {h:.0f} | {d:.0f} mm "
           f"| {len(pockets)} × {magnet[0]:g}×{magnet[1]:g} mm | {back:g} mm "
           f"| {tree.volume() / 1000:.1f} cm³ | {len(twigs)} | {filled / 1000:.1f} cm³ "
           f"| {f'{name_on}, {0.73 * name_size:.1f} mm' if name_size else 'no room'} |")
    return dict(name=name, mesh=out, rgb=rgb, row=row)


# ---------- colour: the same 4 filaments for every tree, painted 3MF ----------

def to_lab(rgb):
    """sRGB 0-255 -> CIELAB, so colour distances match what the eye sees."""
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192],
                        [0.1805, 0.0722, 0.9505]]) / [0.9505, 1.0, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], -1)


def paint(part):
    """Filament index (0..TOOLHEADS-1) for every triangle. Shadowed triangles take the
    filament of the surface around them, then lone specks are voted away."""
    known = np.isfinite(part["rgb"][:, 0])
    pal = to_lab(FILAMENTS)
    label = np.full(len(known), -1)
    label[known] = np.argmin(((to_lab(part["rgb"][known])[:, None] - pal[None]) ** 2).sum(-1), 1)
    pairs = part["mesh"].face_adjacency

    def vote(label, self_weight):
        votes = np.zeros((len(label), TOOLHEADS))
        has = label >= 0
        votes[np.flatnonzero(has), label[has]] += self_weight
        for a, b in (pairs.T, pairs[:, ::-1].T):
            ok = label[b] >= 0
            np.add.at(votes, (a[ok], label[b[ok]]), 1)
        return np.where(votes.any(1), votes.argmax(1), -1)

    while (label < 0).any():
        filled = np.where(label < 0, vote(label, 0), label)
        if (filled == label).all():
            filled[filled < 0] = np.bincount(label[label >= 0]).argmax()
        label = filled
    for _ in range(SMOOTHING):
        label = vote(label, 1.5)
    return label


def paint_sitka_spruce(part):
    """The spruce's texture is one blue-teal throughout, bark and needles alike, so
    colouring by texture can't separate them. Paint it by shape instead: a brown
    trunk and stone base, moss on the base and root flare, and needles in the two
    greens by how light the texture is there."""
    mesh = part["mesh"]
    x, y = mesh.triangles_center[:, 0], mesh.triangles_center[:, 1]
    up = mesh.face_normals[:, 1]
    BASE_TOP, FLARE_TOP, TRUNK_TOP = 6.0, 9.0, 21.5   # mm, measured off the model
    TRUNK_X, TRUNK_HALF = -0.3, 4.8                   # trunk centre line and half-width
    known = np.isfinite(part["rgb"][:, 0])
    light = np.full(len(y), np.nan)
    light[known] = to_lab(part["rgb"][known])[:, 0]
    label = np.full(len(y), FOREST)
    label[light > np.nanpercentile(light, 70)] = MOSS
    trunk = (y < TRUNK_TOP) & (np.abs(x - TRUNK_X) < TRUNK_HALF)
    label[trunk | (y < BASE_TOP)] = BROWN
    label[(y < FLARE_TOP) & (up > 0.3)] = MOSS          # moss on the base and root flare
    pairs = mesh.face_adjacency
    for _ in range(SMOOTHING):                # same speck removal as paint()
        votes = np.zeros((len(label), TOOLHEADS))
        votes[np.arange(len(label)), label] += 1.5
        for a, b in (pairs.T, pairs[:, ::-1].T):
            np.add.at(votes, (a, label[b]), 1)
        label = votes.argmax(1)
    return label


# Trees painted by shape rather than from their texture.
PAINT_BY_SHAPE = {"sitka-spruce": paint_sitka_spruce}


def smooth(mesh, label, passes=SMOOTHING):
    """Majority vote with the neighbouring triangles, so lone specks don't cost a tool change."""
    pairs = mesh.face_adjacency
    for _ in range(passes):
        votes = np.zeros((len(label), TOOLHEADS))
        votes[np.arange(len(label)), label] += 1.5
        for a, b in (pairs.T, pairs[:, ::-1].T):
            np.add.at(votes, (a, label[b]), 1)
        label = votes.argmax(1)
    return label


def to_batch(name, part, cls):
    """Map the texture's colours (FOREST, MOSS, BROWN, AMBER) onto the tree's batch:
    T1/T2 the two greens, T3 dark brown, T4 medium brown. Brown surfaces split into the
    two browns by how light the texture is there; the maple's amber leaves turn green."""
    mesh = part["mesh"]
    known = np.isfinite(part["rgb"][:, 0])
    light = np.full(len(cls), -np.inf)                  # shadowed triangles count as dark
    light[known] = to_lab(part["rgb"][known])[:, 0]
    batch = BATCHES[TREE_BATCH[name]]
    dark, pale = sorted((0, 1), key=lambda t: np.mean(SPOOLS[batch[t]]))   # darker green first

    def lighter(where):
        lit = where & known
        return where & (light > np.percentile(light[lit], LIGHT_SPLIT)) if lit.any() else where & False

    label = np.where(cls == MOSS, pale, dark)
    brown = cls == BROWN
    label[brown] = DARK_BROWN
    if name == "sitka-spruce":                         # painted by shape: stone base vs trunk
        label[brown & (mesh.triangles_center[:, 1] < 6.0)] = MID_BROWN
    else:
        label[lighter(brown)] = MID_BROWN
    amber = cls == AMBER
    if name == "bigleaf-maple":                        # summer leaves
        # The leaves behind the front ones are amber in shadow, which reads as brown;
        # the bark is a much duller brown (chroma ~20 against ~35), so tell them apart by that.
        lab = np.full((len(cls), 3), np.nan)
        lab[known] = to_lab(part["rgb"][known])
        back_leaf = brown & (np.hypot(lab[:, 1], lab[:, 2]) > LEAF_CHROMA)
        label[amber] = pale                            # each leaf one solid colour: front
        label[back_leaf] = dark                        # leaves light, the layer behind dark
    else:                                              # madrone bark and berries
        label[amber] = MID_BROWN
    return smooth(mesh, label)


# OrcaSlicer / Bambu Studio / Snapmaker Orca per-triangle filament codes.
PAINT_CODE = ["4", "8", "0C", "1C"]


def write_3mf(path, mesh, label, colours):
    """One object, every triangle painted with its filament, filament colours listed."""
    hexes = [f"#{int(r):02X}{int(g):02X}{int(b):02X}FF" for r, g, b in colours]
    verts = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
    tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}" paint_color="{PAINT_CODE[k]}"/>'
                   for (a, b, c), k in zip(mesh.faces, label))
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
             'xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">'
             '<resources><m:colorgroup id="100">'
             + "".join(f'<m:color color="{h}"/>' for h in hexes) +
             f'</m:colorgroup><object id="1" type="model"><mesh><vertices>{verts}</vertices>'
             f'<triangles>{tris}</triangles></mesh></object></resources>'
             '<build><item objectid="1"/></build></model>')
    settings = ('<?xml version="1.0" encoding="UTF-8"?><config><object id="1">'
                f'<metadata key="name" value="{path.stem}"/><metadata key="extruder" value="1"/>'
                '</object></config>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.'
                   '3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.'
                   'openxmlformats.org/package/2006/relationships"><Relationship '
                   'Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/'
                   '3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", settings)


if __name__ == "__main__":
    for t in TREES:
        p = make(t)
        label = to_batch(t, p, PAINT_BY_SHAPE.get(t, paint)(p))
        spools = BATCHES[TREE_BATCH[t]]
        write_3mf(OUT / f"{t}-half.3mf", p["mesh"], label, [SPOOLS[k] for k in spools])
        share = np.bincount(label, weights=p["mesh"].area_faces, minlength=TOOLHEADS)
        print(p["row"], "batch", TREE_BATCH[t], "T1-T4 share", (share / share.sum()).round(2).tolist(), flush=True)
