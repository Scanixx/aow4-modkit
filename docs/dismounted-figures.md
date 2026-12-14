# Dismounted figures and modularity

These authoring notes come from the No Mount Form Trait 0.1.7 mod and earlier
More Standard Mounts tests. The helpers operate on observed AoW4 2.3 resource
formats. Game behavior still depends on the surrounding unit, property and
modularity records.

## Figure scale and settings

```python
from aow4modkit import with_figure_settings, with_strategic_figure_scale

figure = with_strategic_figure_scale(source_figure, 1.4)
figure = with_figure_settings(figure, native_figure_settings)
```

`with_strategic_figure_scale()` edits the strategic-map scale on a Figure
with an explicit scale. Tactical scale is stored separately. In the native
data, a regular horse Figure uses 1.2 on the strategic map. Human Infantry1
and Human Archer use 1.4. No Mount uses 1.4 for normally mounted racial units
that dismount, preserving the original tactical scale and formation.

`with_figure_settings()` writes the exact URL, ID and name from a loaded
Figure Settings record into the Figure's existing link. This repairs cases
where a cloned Figure retains an ID but the old URL is out of date. Include
the native settings pack as a dependency when the new pack needs it.
The helper preserves the Figure's identity. If the original and the
replacement must coexist, give the owned Figure its own ID and a URL matching
its final slot before referring to it.

For conditional scaling, attach a Figure override through a dynamic unit
property. Preserve the unit's figure descriptor and change only its figure
link. No Mount gates that override on the trait marker and excludes active
Cavalry, embarked units and the transformations that supply their own
appearance. Gloom Strider, Naga and Merfolk use their native models and
portraits. Merfolk replaces movement requisites and uses its own modularity
provider. The sampled transformation records provide no evidence of a
universal Merfolk scale of 1.4.

## Pack dependencies and shared records

```python
from aow4modkit import find_pack_dependency_cycle
from aow4modkit.formats.acp import ContentProject

project = ContentProject.read(acp_bytes)
overrides = project.inspect_pack_overrides()
host_deps = {entry.pack: entry.dependencies for entry in overrides}
cycle = find_pack_dependency_cycle(
    pack_dependencies, host_deps, roots=[scope_pack_name],
)
if cycle:
    raise ValueError(" -> ".join(cycle))
```

Supply a mapping from pack filenames to `ResourcePack.dependencies` for the
owned packs and the native packs they can reach. The cycle check follows both
native and ACP-added links. Missing packs are treated as leaves and non-RPK
assets are ignored. When investigating a newly added dependency, check from
the affected pack. In the No Mount tests, a return path through the native
figure packs stalled the game at startup. A later test could load the save
but failed to construct its Figure until the settings links were resolved.

Compare `(entry.pack, resource_id)` for the records two mods override.
Native category unlocks and exclusions occupy different fields on the same
record. More Standard Mounts extends the unlock list for its cosmetics.
No Mount adds an exclusion provider for the dismounted preview. Removing the
shared category overrides brought back mounted previews. Retaining both
lists uses light handles for the cosmetic providers without declaring the
other mod's RPKs as dependencies. This arrangement was tested with both
mods active. Check the standalone setup and the intended load orders before
making broader compatibility claims.

When splitting a new project from an older package, inventory record
definitions and dependencies before removing unrelated content. Retain the
resource IDs for records that carry forward. Make the owned record directory
consecutive and update the full internal URLs whose slots changed.
Keep the required base-game registration dependencies explicit. For No Mount,
the form trait references the native Utility category in `FORMTRAITS_WORLD.RPK`.
The change from Mounts to Utility preceded the split. Verify a new faction
in the correct category as well as an edited faction that was saved with the
old project identity.

## Preview, sound and animation limits

- Scope dismounted preview providers to the trait. Test the designer both
  with and without it. Check the normal mount tiles, army previews and the
  separate ruler and hero equipment. Native transformations can rebuild the
  preview and show only equipment for a moment. A log alone does not establish
  what rendered in that frame or the reason for the delay.
- Movement events can come from the mount or a unit-specific component.
  The sampled Scout audio component provides a selection event. The sampled
  MeleeCavalry audio component supplies no movement event. Removing mount
  sounds can therefore leave silent units. Separate testing is needed for
  an infantry sound override on both the strategic and tactical maps.
- Subjugator's lance is part of its torso component. Editing the polearm
  idle selector was followed by a crash while browsing Tier IV recruitment.
  A local mesh offset caused parts of the inspected model to disappear.
  Selecting the native `PikeInWorld` grip in a scoped test did not visibly
  change the inspected pose. Treat these as diagnostic results. The ModKit
  has no supported animation-graph or weapon replacement recipe for them.
