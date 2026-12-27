# Dismounted figures and modularity

These helpers operate on observed AoW4 2.3 resource formats. Game behavior
depends on the surrounding unit, property and modularity records.

## Figure scale and settings

```python
from aow4modkit import with_figure_settings, with_strategic_figure_scale

figure = with_strategic_figure_scale(source_figure, 1.4)
figure = with_figure_settings(figure, native_figure_settings)
```

`with_strategic_figure_scale()` edits the strategic-map scale on a Figure
with an explicit scale. Tactical scale is stored separately. In the native
data, a regular horse Figure uses 1.2 on the strategic map. Human Infantry1
and Human Archer use 1.4. Use the scale of a comparable native infantry Figure
as a reference and retain the original tactical scale and formation.

`with_figure_settings()` writes the exact URL, ID and name from a loaded
Figure Settings record into the Figure's existing link. This repairs cases
where a cloned Figure retains an ID but the old URL is out of date. Include
the native settings pack as a dependency when the new pack needs it.
The helper preserves the Figure's identity. If the original and the
replacement must coexist, give the owned Figure its own ID and a URL matching
its final slot before referring to it.

For conditional scaling, attach a Figure override through a dynamic unit
property. Preserve the unit's figure descriptor and change only its figure
link. Gate the override on the property that enables it. Exclude cases where
other systems supply the figure, such as embarked units and transformations
with their own models and portraits. Merfolk replaces movement requisites
and uses its own modularity provider. Inspect the active Figure to determine
its scale.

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
the affected pack. A cycle through a native figure pack can prevent startup. Check Figure
Settings links separately when a unit fails to load.

Compare `(entry.pack, resource_id)` for the records two mods override.
Native category unlocks and exclusions occupy different fields on the same
record. A category override can carry both lists. A provider can be linked
by identity without declaring its pack as an unconditional dependency when
lookup is optional. Verify each mod in isolation and in the supported load
orders.

When splitting a new project from an older package, inventory record
definitions and dependencies before removing unrelated content. Retain the
resource IDs for records that carry forward. Make the owned record directory
consecutive and update the full internal URLs whose slots changed.
Keep the required base-game registration dependencies explicit. For a Utility trait, verify the category link in
`FORMTRAITS_WORLD.RPK`. Check the faction designer with a new faction and
with a faction saved under the previous project identity.

## Research portraits

In the observed AoW4 2.3 XAML, Arcane Research displays the research entry's
`Icon` in `UI/Strategic/PlayerResearchOverviewScreen.xaml`. For a research
entry that unlocks a unit, the research view model also exposes `HasUnitData`
and `UnitData.Icon`. The latter uses the unit portrait code shared with city
draft. A scoped Noesis style trigger can bind `Icon` to `{Binding UnitData.Icon}`
for the intended research entry when `HasUnitData` is true. Keep the existing
`{Binding Icon}` as the default for other entries. This route was verified
in Arcane Research for both the mounted and dismounted versions of a unit.

The faction designer's AI Tome Path uses the tome tooltip in
`UI/Game/Tooltips/TomeTooltipView.xaml`. Its research entries can expose the
same properties, but the designer builds a preview unit from the faction
being created without the in-game player's rendering context. In the tested
dismounted case, the icon stayed blank or clipped in the designer even when
the binding worked in Arcane Research. `HasUnitData` signals that the unit
view model exists. It does not confirm that its portrait can render in that
context. No supported XAML binding was found that supplies the in-game
portrait context or selects the designer's scene and camera. The game log
did not identify the selected scene or camera.

Test Arcane Research and AI Tome Path separately, including a mounted
control. Match a localized display name only when the supported languages
are accounted for. A full XAML file override can conflict with other
overrides of the same view. These bindings are part of the game's UI.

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
- Preview poses can depend on the torso component, grip and animation graph.
  Verify both inspection and recruitment when experimenting with these records.
  ModKit has no supported recipe for replacing weapons or animation graphs.
