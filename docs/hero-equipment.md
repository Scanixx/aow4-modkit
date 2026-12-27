# Hero equipment and loot

The native equipment item class `0x471D25` stores its base fields in
`0x471D18`. `with_equipment_drop_on_death(item, False)` copies that record
with its `FDropOnDeath` flag cleared. The field is a serialized boolean at
index 7. The helper preserves the item's identity and unrelated data.

## Reward eligibility

Death drops, premade rewards and procedural generation use separate data.
For a private helper item, check all three:

- Clear `FDropOnDeath` to prevent drops when a hero dies.
- Keep the item out of premade equipment sets, shop inventories and explicit
  reward references. In the observed game data, the mount reward sets reference
  specific items and group them by tier.
- Check procedural equipment types, base-item links, upgrade eligibility and
  slot weights. The standard strategic procedural loot settings use a slot
  weight resource that excludes mounts. Content can supply its own settings.

## Recruitment display

The shared `UI/Shared/UnitPanel.xaml` reads recruitment mode from
`DataContext.IsRecruitmentVersion`. The mount button uses `MountItem` as its
context and exposes the equipped item's localized name through
`ItemInSlot.ItemName`. The observed equipment view models expose no bindable
resource ID for this condition.

To hide a private placeholder only in recruitment, combine recruitment mode
with an exact match against its reserved display name. Keep the name and
filter in sync across supported languages. Two mods replacing the same XAML
file may override each other's changes.

## Observed trigger serialization

| Operation | Native data type | Function ID |
| --- | ---: | ---: |
| Unit created event | Event | 31 |
| Side receives unit event | Event | 140 |
| Resolve equipment resource link | 98 | 1 |
| Read equipment resource from a hero slot | 98 | 5 |
| Compare two equipment resources | Condition | 45 |
| Delete equipment in a unit slot | Action | 158 |

These are native signatures for analysis. The public trigger compiler does
not yet expose the equipment operations. The slot argument is serialized as
type 99/function 0 with a type 8 enum preset (class `0x47425D`). Mount is enum
value 6. Action 158 starts its arguments at slots 2 and 3. Check unit
validity and compare the equipped resource against the intended item before
deleting anything. The unit events and turn sweep can clean up equipment
once the hero is available to gameplay. Access to off-map candidates while
the recruitment panel is being assembled remains unverified.
