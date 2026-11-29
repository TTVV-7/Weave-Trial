# Pacific Northwest tree magnets (3D print files)

Six stylized trees generated with hi3D (`*.png` source image → `*.glb` textured model),
cut in half front to back by `make_magnets.py` so they lie flat on the fridge, with
hidden magnets in the flat back.

Each half comes as a **painted 3MF for a 4-toolhead printer** (Snapmaker U1) and as a
plain single-colour STL.

![front in filament colours, and back of each half-tree](magnet-preview.png)

| Files | W × H (mm) | Sticks out | Magnets | Cut moved back | Plastic (solid) |
|---|---|---|---|---|---|
| `stl/douglas-fir-half.stl` + `-lids.stl` | 39 × 75 | 21 mm | 3 × 6×3 mm | 0 mm | 13.7 cm³ |
| `stl/western-red-cedar-half.stl` + `-lids.stl` | 60 × 75 | 24 mm | 3 × 6×3 mm | 0 mm | 10.3 cm³ |
| `stl/sitka-spruce-half.stl` + `-lids.stl` | 27 × 75 | 14 mm | 3 × 5×2 mm | 1 mm | 4.7 cm³ |
| `stl/western-hemlock-half.stl` + `-lids.stl` | 46 × 75 | 20 mm | 1 × 6×3 mm | 2 mm | 7.6 cm³ |
| `stl/pacific-madrone-half.stl` + `-lids.stl` | 65 × 75 | 23 mm | 2 × 6×3 mm | 2 mm | 10.1 cm³ |
| `stl/bigleaf-maple-half.stl` + `-lids.stl` | 69 × 73 | 23 mm | 3 × 6×3 mm | 0 mm | 21.1 cm³ |

**Magnets to buy:** 14 × 6×3 mm and 3 × 5×2 mm neodymium discs (the spruce is too slim
for 6 mm). The hemlock only has solid plastic for one; it's light enough that one holds it.

## Colour (`stl/*-half.3mf`)

Every triangle carries its filament (`paint_color`, the per-triangle painting that
OrcaSlicer and Snapmaker Orca read), taken from the hi3D texture nearest it. The texture
has shadows baked into its crevices; those triangles take the colour of the surface around
them instead of turning black. Lone specks are smoothed away, so the printer isn't swapping
toolheads for single triangles.

## Filaments: two batches, 2 greens + 2 browns each

Every tree prints in two greens and two browns. The trees are split into two batches by
how dark their foliage is. Only **T2** changes between batches, so going from one to the
other is a single spool swap. Matte PLA suits the clay look of the models.

| Slot | Batch A: fir, spruce, hemlock | Batch B: cedar, madrone, maple |
|---|---|---|
| T1 | medium green: lighter needles, moss | medium green: shaded foliage |
| T2 | **dark green**: main needles | **light green**: lit leaves and needles |
| T3 | dark brown: bark crevices, shaded trunk, berries | same |
| T4 | medium brown: lighter bark, bases, madrone bark | same |

The browns split each trunk by how light the texture is there, so the lit bark comes out
medium brown and the crevices dark. The bigleaf maple is printed with summer-green leaves
instead of autumn amber. The madrone's orange bark becomes medium brown and its berries
dark brown. The spruce is painted by shape (`PAINT_BY_SHAPE`) because its texture is one
blue-teal throughout. It gets a dark brown trunk, a medium brown stone base, moss on the base
and root flare, and needles in the two greens.

The hex values in the 3MFs only draw the preview; the spools you load decide what prints.
You also have beige and a third brown; to use one, change `SPOOLS` / `BATCHES` in
`make_magnets.py` (e.g. beige for T4 lightens the bark and bases) and re-run.

## Printing in batches

The 3MFs use Bambu Studio's own painting format, so they open the same in Bambu Studio for a
P1S with an AMS (4 slots) as in Snapmaker Orca for the U1. On the P1S every colour change
purges filament, but the purge is per layer, not per tree, so a full plate costs little more
waste than one tree. Copies per 256 × 256 mm P1S plate, 5 mm apart:

| Tree | Copies per plate |
|---|---|
| Douglas fir | 15 |
| Western red cedar | 12 |
| Sitka spruce | 24 |
| Western hemlock | 15 |
| Pacific madrone | 9 |
| Bigleaf maple | 9 |

Batch A and batch B trees can't share a plate (T2 differs); trees within a batch can.

## How it goes together

- **`-half.stl`** is the front half of the tree. Its flat back has a pocket for each magnet:
  0.3 mm wider than the magnet, and 1.2 mm deeper (a 1 mm lid plus 0.2 mm for glue), with at
  least 1.2 mm of plastic left in front of it.
- **`-lids.stl`** is one thin disc per pocket.

1. Mark which face of each magnet is "out" and put them all in the same way up, so trees next
   to each other don't push apart.
2. Drop a magnet into each pocket with a dot of CA glue, then glue a lid on top. It sits flush
   with the back, so the magnets are hidden and the back sits flat on the fridge.

Where the cut went through gaps between branches the back is open; only the solid areas
touch the fridge, which is enough.

The cut goes through the middle of each tree's base. For the spruce, hemlock and madrone it
was moved 1–2 mm towards the back to leave enough plastic in front of the magnets.

## Printing

- Half: flat back down on the bed. Most of the relief faces up, so it needs few supports;
  0.12 mm layers for the needle detail, 15% infill is plenty.
- Lids: flat, no supports.

To change the size, the magnets or the filaments (`FILAMENTS`), edit the
constants at the top of `make_magnets.py` and run `python3 make_magnets.py`, then
`python3 preview.py` for the preview sheet, which is drawn from the 3MFs themselves (needs
`pip install trimesh manifold3d shapely fast-simplification scipy matplotlib`).
