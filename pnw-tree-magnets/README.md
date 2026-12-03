# Pacific Northwest tree magnets (3D print files)

Six stylized trees generated with hi3D (`*.png` source image → `*.glb` textured model),
cut in half front to back by `make_magnets.py` so they lie flat on the fridge, with
hidden magnets in the flat back.

Each half comes as a **painted 3MF for a 4-toolhead printer** (Snapmaker U1) and as a
plain single-colour STL.

![front in filament colours, and back of each half-tree](magnet-preview.png)

| Files | W × H (mm) | Sticks out | Magnets | Cut moved back | Plastic (solid) | Twigs added | Fill under overhangs | Name (letter height) |
|---|---|---|---|---|---|---|---|---|
| `stl/douglas-fir-half.stl` + `-lids.stl` | 39 × 75 | 21 mm | 1 × 6×3 mm | 0 mm | 13.9 cm³ | 1 | 0.0 cm³ | back, 4.4 mm |
| `stl/western-red-cedar-half.stl` + `-lids.stl` | 60 × 75 | 24 mm | 1 × 6×3 mm | 0 mm | 11.5 cm³ | 1132 | 0.3 cm³ | back, 3.6 mm |
| `stl/sitka-spruce-half.stl` + `-lids.stl` | 27 × 75 | 14 mm | 1 × 5×2 mm | 1 mm | 4.9 cm³ | 129 | 0.1 cm³ | back, 2.9 mm |
| `stl/western-hemlock-half.stl` + `-lids.stl` | 46 × 75 | 20 mm | 1 × 6×3 mm | 2 mm | 8.1 cm³ | 10 | 0.5 cm³ | under the base, 2.6 mm |
| `stl/pacific-madrone-half.stl` + `-lids.stl` | 65 × 75 | 12 mm | 1 × 6×3 mm | 0 mm | 8.6 cm³ | 38 | 3.9 cm³ | back ("Madrone"), 2.9 mm |
| `stl/bigleaf-maple-half.stl` + `-lids.stl` | 69 × 73 | 23 mm | 1 × 6×3 mm | 0 mm | 22.3 cm³ | 142 | 0.9 cm³ | back, 3.6 mm |

## Magnet schedule

One magnet per tree, sitting as near the tree's centre of mass as the plastic and the name
allow. Each has one glue-in lid (`stl/<tree>-lids.stl`).

| Tree | Magnet (N52 neodymium disc) | Pocket (dia. × depth) | Pocket centre, seen from behind |
|---|---|---|---|
| Douglas fir | 6 mm × 3 mm | 6.3 × 4.2 mm | on the centre line, 44 mm up from the bottom of the base |
| Western red cedar | 6 mm × 3 mm | 6.3 × 4.2 mm | in the base, 7 mm up, 2 mm off centre |
| Sitka spruce | **5 mm × 2 mm** | 5.3 × 3.2 mm | on the trunk, 33 mm up |
| Western hemlock | 6 mm × 3 mm | 6.3 × 4.2 mm | in the base, 5 mm up |
| Pacific madrone | 6 mm × 3 mm | 6.3 × 4.2 mm | in the base, 5 mm up, 7 mm off centre |
| Bigleaf maple | 6 mm × 3 mm | 6.3 × 4.2 mm | where the trunk forks, 27 mm up |

**To buy for a set of six:** 5 × 6×3 mm and 1 × 5×2 mm discs (the spruce is too slim for 6 mm).
Change `MAX_MAGNETS` in `make_magnets.py` for more per tree.

## Name

Each tree's name is pressed 0.6 mm into the flat back, so it prints straight onto the bed
and reads normally when you turn the magnet over. It is set in the largest size that fits on
solid plastic (bold, capitals 2.9–4.4 mm), along the trunk where that's the room there is,
and placed before the magnet, which then keeps clear of it. The madrone only has room for
"Madrone". The hemlock's back is too slim for any of it, so its name goes on the flat underside of
its base instead ("Western / Hemlock", 2.6 mm), reading from below with the tops of the
letters towards the front.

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
instead of autumn amber. Each front leaf is one solid light green, and the layer of leaves
behind them is dark green. The texture has those back leaves a dull orange-brown; they are
told apart from the bark by being more colourful (`LEAF_CHROMA`). The madrone's orange bark becomes medium brown and its berries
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

## No loose or fragile bits

The hi3D models have pieces that don't quite touch the tree: berries floating beside the
madrone's branches, and leaves and frond tips hanging on threads. Printed as they were,
those fall off. `tie_down()` in `make_magnets.py` finds every piece that is either loose or
joined to the tree through anything thinner than `MIN_NECK` (1.4 mm). It works on a 0.2 mm
grid: it shaves 0.7 mm off every surface, and whatever is cut off from the main tree is such a
piece. Each one is joined to the nearest solid part of the tree with a 1.8 mm round twig, and
the check repeats until nothing is left. Specks too small to save are dropped. On the madrone
the twigs become stalks that hang the berries in clusters. On the cedar they thicken the fine
frond tips (most of its 1,100+ twigs are under 1 mm long). The twigs take the colour of the
surface around them.

After this each half is one solid piece. The only surfaces thinner than 1.4 mm are the 1.2 mm
roofs over the magnet pockets, which are broad plates with the magnet glued underneath.

## Printing without supports

Each half prints lying on its flat back, and the hi3D trees have plenty that hangs out
over the bed: undersides of leaves, branches and berries. `support_fill()` fills in under
all of it with slopes of 45° or gentler, down to the back. Every overhang then rests on
plastic printed beneath it, so the halves print **with supports turned off**. The fill is
always underneath part of the tree, so the front looks exactly the same; you'd only see it
looking at the magnet edge-on from beside the fridge. It costs 0–0.9 cm³ of plastic per tree.
It also makes each tree sturdier.

**The madrone is a solid relief.** Its berries and leaves are too fine to free from supports,
and even the 45° fill left them hanging over very little. So it is squashed to 55% of its depth
(12 mm instead of 23 mm) and filled straight down under everything (`RELIEF` in
`make_magnets.py`): nothing on it overhangs at all. From the front it looks the same; from
the side the canopy has flat walls instead of open space underneath.

What's left facing downwards is surface ripple, nothing bigger than 1.6 mm², which prints fine
in mid-air. The flat roofs over the magnet pockets bridge a 5–6 mm gap, which any printer does.

## How it goes together

- **`-half.stl`** is the front half of the tree. Its flat back has the pocket for the magnet:
  0.3 mm wider than the magnet, and 1.2 mm deeper (a 1 mm lid plus 0.2 mm for glue), with at
  least 1.2 mm of plastic left in front of it.
- **`-lids.stl`** is the thin disc that closes the pocket.

1. Mark which face of each magnet is "out" and put them all in the same way up, so trees next
   to each other don't push apart.
2. Drop the magnet into its pocket with a dot of CA glue, then glue the lid on top. It sits flush
   with the back, so the magnets are hidden and the back sits flat on the fridge.

Where the cut went through gaps between branches the back is open; only the solid areas
touch the fridge, which is enough.

The cut goes through the middle of each tree's base. For the spruce and hemlock it was moved
1–2 mm towards the back to leave enough plastic in front of the magnet.

## Printing

- Half: flat back down on the bed, **supports off**. 0.12 mm layers for the needle detail,
  15% infill is plenty.
- Lids: flat, no supports.

To change the size, the magnets or the filaments (`FILAMENTS`), edit the
constants at the top of `make_magnets.py` and run `python3 make_magnets.py`, then
`python3 preview.py` for the preview sheet, which is drawn from the 3MFs themselves (needs
`pip install trimesh manifold3d shapely fast-simplification scipy scikit-image matplotlib`).
