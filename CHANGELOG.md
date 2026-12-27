# Changelog

## 0.1.0a7 - prepared preview, December 27, 2026

- Add `verify-package` to check a ZIP's CRCs and the presence and SHA-256 digests of files declared in its manifest.
- Add an RPK regression test that grows a UTF-8 name past the compact field-table limits and verifies that other record identities and bytes are preserved.
- Use standalone examples and descriptions in the SDK documentation.
- Add `with_equipment_drop_on_death()` for native equipment item records. Document recruitment-only display filters and the separate sources of loot eligibility.
- Document `UnitData.Icon` in Arcane Research and the different portrait context in the faction designer.

See the [0.1.0a7 release notes](docs/releases/0.1.0a7.md).

## 0.1.0a6 - preview, December 14, 2026

- Add category provider exclusions, read-only ACP override inspection, and an opt-in RPK dependency cycle check.
- Add targeted edits for strategic Figure scale and canonical Figure Settings links.
- Add `with_form_trait_cost()` for explicit signed point costs, including zero and negative costs.
- Register sector ownership, sector home structure, landmark and explored checks, and player defeat checks. Document sector ownership checks for cleared Ancient Wonders.
- Read typed ACP overrides with the replacement record, original identity and host dependencies.
- Recognize additional native RPK store headers observed in the 2.3 game data without changing the default written header.
- Document mount preview scoping, standalone pack migration, and preview and audio limitations.

See the [0.1.0a6 release notes](docs/releases/0.1.0a6.md) for examples and verification scope.

## 0.1.0a5 - prepared pre-release, December 3, 2026

- Expose ACP in-place resource overrides with host-pack dependencies, modularity provider unlock lists, and RPK feature gates.
- Register typed house and unit traversal, cosmetic carrier add/remove operations, trigger variable pools, and to-do notices.
- Serialize the same deduplicated mod tags into native ACP FTags (field 28) and launcher JSON.

- Allow a separate launcher_thumbnail at .metadata/thumbnail.png while retaining the full native/Workshop thumbnail.

- Serialize the authored mod version into native ACP major/minor/build fields as well as launcher JSON. Two-part releases map to a zero build component.
- Correct iterator documentation: the native argument selects an absolute outer-to-inner index, despite the historic `depth` name.
- See the [0.1.0a5 release notes](docs/releases/0.1.0a5.md) for examples and verification scope.

## 0.1.0a4 - public pre-release, November 20, 2026

- Convert supported data from an author's existing RPK into readable public-API Python and continue mod development.
- Integrated trigger analysis, complete supported RPK export and explicit reference comparison.
- Typed static structures and localization/notification contexts; ascension and strategic resource adapters.
- Independent resource and script comparison, behavior models and source-only wheel builds.
- Updated author-owned migration guidance, package metadata and [release notes](docs/releases/0.1.0a4.md).
- Includes the local dev0 through dev5 work described below; public 0.1.0a3 remains unchanged.

## 0.1.0a4.dev5 - local development, not released

- Strict inverse adapters for TagBook, HiddenArtifactMarker, AscensionTrait and HeroSkill.
- Readable UUID/tag references and validation of flat book topology, filters and profile defaults.
- Complete supported ascension RPK export through the public API, including records and scripts.
- Independent original comparison and victory/AI models; prior SDK RPK bytes retained.

## 0.1.0a4.dev4 - local development, not released

- Public TextContext, TextContextStyle and TextSubstitution for formatted, dialog and key-only text layouts.
- Readable resource_texts.py/localized_texts.py in generated exports; readable JSON snapshots replace context hex.
- Strict class, field and list validation; mixed narrow/wide formatter directories retained.
- Supported text contexts reconstruct byte for byte.
- Legacy byte contexts and existing mod authoring payloads remain compatible.

## 0.1.0a4.dev3 - local development, not released

- Typed targeter binding, requisite filters, army conditions, empty localized values and atlas references/render parameters.
- Named native class constants and strict field/width validation; unknown meanings retain neutral names.
- Supported native static fields reconstruct byte for byte through typed constructors.
- Legacy PreservedParameter authoring remains compatible. No game assets added to SDK distributions.

## 0.1.0a4.dev2 - local development, not released

- Template-free export of supported complete RPKs through named public resource recipes.
- Public ResourcePackProject and lightweight ResourceHandle, with explicit dependency order.
- Inverse spell/targeter/research/unlock/event/atlas recipes and canonical metadata validation.
- Optional resource-aware comparison after construction; no reference required to build.
- Explicit small static preservation remains documented instead of claiming full semantic decoding.
- `export-python --scope pack` and `build-pack`; existing trigger-only mode retained.

## 0.1.0a4.dev1 - local development, not released

- Strict trigger-only export into readable public-API Python, split by script.
- Explicit rebuild with original project UUID and an unchanged nonscript RPK template.
- Independent normalized script/envelope comparison and intentional-edit reporting.
- Public serialized ResourceLink without fabricated pack/DLC origins; existing ResourceRef API retained.
- Public record replacement, output ownership and source-execution boundaries.
- Unsupported executable data, flags and slots fail instead of being silently changed.

## 0.1.0a4.dev0 - local development, not released

- Integrated SDK-only decoder for global and story-event trigger scripts.
- Readable outlines, versioned flat JSON, source-byte provenance, explicit
  diagnostics and bounded input/node/depth handling.
- Added `decode` and opt-in `inspect --detail`; metadata inspection stays compatible.
- Native literal getter decoding, deterministic comparison aliases, distinct
  setup types, disabled states and original choice IDs/modes.
- Read-time `FieldTable.field_spans`, without changing serialization.
- Offline comparison with an independent reader checked script graphs and field ranges.
- Analysis only; buildable Python source export remains future work.

## 0.1.0a3 - strategic spell migration preview

- MIT license for authored code and documentation, included in source and wheel
  distributions and declared in package metadata.
- Named recipes for strategic army spells, targeters, research/unlock resources,
  story events, dialog choices and prepared atlas references.
- Typed named invocation across 105 registry entries, embedded scripts, distinct
  native setup nodes and localized notification-link presets.
- Explicit static parameter preservation, unchanged asset copying, original
  filename case and opt-in preservation of audited dependency order.
- Independent comparisons checked resources, script graphs and behavior models against a reference release.
- Case-insensitive asset collision checks and rejection of embedded Scripts as
  global triggers. The SDK regression suite contains 43 tests.

## 0.1.0a2 - existing-mod migration preview

- Named recipes for ascension traits, normal hero skills, hidden artifact markers,
  side-property markers and tag books in the observed 2.3 profile.
- Owned forward references, pinned resource IDs/names and explicit definition order.
- Player iteration, persistent variable pools and safely nested guard helpers.
- Optional existing pack/catalog names and separate launcher short descriptions.
- Schema-aware migration preserves resource identities and trigger graphs for
  the supported ascension layouts.


## 0.1.0a1 - workspace preview

- Standalone observed ACP/RPK core, without legacy mod template dependencies.
- Named class, field, data-type and function constants.
- Typed Python trigger definitions and a documented function registry.
- Read-only inspection, project initialization, validation, build and packaging.
- Target AoW4 2.3.x with generated compatibility text and JSON warnings.
- Optional, independently extensible DLC content catalogs.
- Complete no-DLC Hello Realm example.

Not published. Native game execution and multiplayer are not tested by this
toolkit's offline test suite.
