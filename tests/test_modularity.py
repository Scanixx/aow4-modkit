from dataclasses import replace
import unittest
from uuid import UUID

from aow4modkit import (
    DEFAULT_PROFILE, FormatError, ModProject, PackOverride, PackOverrideInfo, ResourceHandle, ResourceOverride,
    Trigger, ValidationError, actions, add_modularity_provider_exclusion, add_modularity_provider_unlock,
    events, find_pack_dependency_cycle, invoke,
)
from aow4modkit.analysis.signatures import reverse_signatures
from aow4modkit.constants import DataType, ProjectField, ResourceField
from aow4modkit.formats.acp import ContentProject
from aow4modkit.formats.binary import FieldTable, U32, decode_string, decode_strings
from aow4modkit.formats.rpk import ResourcePack, ResourceRecord
from aow4modkit.native_values import ResourceHandleList
from aow4modkit.schema import FunctionSpec, Parameter


class ModularityTests(unittest.TestCase):
    def test_provider_unlock_preserves_other_links_fields_and_identity(self):
        game = ResourceHandle(10, "Game provider")
        mod = ResourceHandle(11, "Mod provider")
        extra = ResourceHandle(12, "Unrelated provider")
        for class_id, unlock_field in ((0x40112EB, 0), (0x40112E8, 2)):
            for compact in (True, False):
                with self.subTest(class_id=class_id, compact=compact):
                    handles = ResourceHandleList((game, extra), compact)
                    original = ResourceRecord.create(class_id, 100, "Host", 0, {
                        class_id: FieldTable({unlock_field: handles.encode(), 90: b"opaque"}).write(),
                    })
                    result = add_modularity_provider_unlock(original, game.resource_id, mod)
                    self.assertEqual(result.resource_id, original.resource_id)
                    self.assertEqual(result.class_fields().fields[90], b"opaque")
                    self.assertEqual(ResourceHandleList.decode(result.class_fields().fields[unlock_field]).handles,
                                     (game, extra, mod))
                    self.assertEqual(original.class_fields().fields[unlock_field], handles.encode())
                    self.assertEqual(add_modularity_provider_unlock(result, game.resource_id, mod).write(), result.write())
                    with self.assertRaises(ValidationError):
                        add_modularity_provider_unlock(original, 99, mod)

    def test_category_exclusion_preserves_the_mount_unlock_list(self):
        native = ResourceHandle(10, "Native dismount provider")
        mod = ResourceHandle(11, "Mod dismount provider")
        mount = ResourceHandle(12, "Mount provider")
        for compact in (True, False):
            with self.subTest(compact=compact):
                original = ResourceRecord.create(0x40112EB, 20, "Category: Mount", 0, {
                    0x40112EB: FieldTable({
                        0: ResourceHandleList((mount,)).encode(),
                        1: ResourceHandleList((native,), compact).encode(),
                        90: b"opaque",
                    }).write(),
                })
                replacement = add_modularity_provider_exclusion(original, native.resource_id, mod)
                self.assertEqual(replacement.resource_id, original.resource_id)
                old_fields = original.class_fields().fields
                new_fields = replacement.class_fields().fields
                self.assertEqual({key for key in old_fields if old_fields[key] != new_fields[key]}, {1})
                self.assertEqual(ResourceHandleList.decode(new_fields[1]), ResourceHandleList((native, mod), compact))
                self.assertEqual(add_modularity_provider_exclusion(replacement, native.resource_id, mod).write(),
                                 replacement.write())
                with self.assertRaises(ValidationError):
                    add_modularity_provider_exclusion(replacement, native.resource_id, ResourceHandle(11, "Conflict"))
        with self.assertRaises(ValidationError):
            add_modularity_provider_exclusion(ResourceRecord.create(0x40112E8, 21, "Component", 0, {}), 10, mod)

    def test_cycle_includes_native_edges_and_acp_host_dependencies(self):
        dependencies = {
            "mod_scope.rpk": ["Settings_Figures.RPK", "Skin.CLB"],
            "SETTINGS_FIGURES.RPK": ["Native_Host.rpk"],
            "Native_Host.rpk": [],
        }
        added = {"native_host.RPK": ["MOD_SCOPE.RPK"]}
        self.assertEqual(find_pack_dependency_cycle(dependencies, roots=["mod_scope.rpk"]), ())
        cycle = find_pack_dependency_cycle(dependencies, added, roots=["mod_scope.rpk"])
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(set(zip(cycle, cycle[1:])), {
            ("MOD_SCOPE.RPK", "SETTINGS_FIGURES.RPK"),
            ("SETTINGS_FIGURES.RPK", "NATIVE_HOST.RPK"),
            ("NATIVE_HOST.RPK", "MOD_SCOPE.RPK"),
        })
        self.assertEqual(find_pack_dependency_cycle(dependencies, added, roots=["unrelated.rpk"]), ())

    def test_project_serializes_native_record_replacement_and_dependencies(self):
        original = ResourceRecord.create(100, 1, "Original", 3, {100: FieldTable({1: b"a"}).write()})
        replacement = ResourceRecord.read(original.write())
        replacement.table.fields[100] = FieldTable({1: b"b"}).write()
        override = PackOverride("host.rpk", (ResourceOverride(original, replacement),), ("provider.rpk",))
        project = ModProject("Test", "Test", "0.1", "Tester", UUID(int=1), pack_overrides=(override,))
        project.add_trigger(Trigger("example", events=[events.new_turn()], actions=[actions.log("Example")]))
        acp = ContentProject.read(project.plan()["files"]["Test.acp"])
        self.assertEqual(acp.inspect_pack_overrides(), (
            PackOverrideInfo("HOST.RPK", (1,), ("PROVIDER.RPK",)),
        ))
        decoded, = acp.read_pack_overrides()
        self.assertEqual(decoded.replacements[0].original.resource_id, original.resource_id)
        self.assertEqual(decoded.replacements[0].replacement.write(), replacement.write())
        self.assertEqual(decoded.encode(), override.encode())
        payload = acp.table.fields[ProjectField.PACK_OVERRIDES]
        self.assertEqual(acp.table.fields[ProjectField.PACK_OVERRIDES_SIZE], U32.pack(len(payload)))
        pack = ResourceRecord.read(FieldTable.read(FieldTable.read(payload).fields[1]).fields[0])
        self.assertEqual(pack.class_id, 0x401204)
        fields = pack.class_fields().fields
        self.assertEqual(decode_string(fields[1]), "HOST.RPK")
        self.assertEqual(decode_strings(fields[3]), ["PROVIDER.RPK"])
        patch = ResourceRecord.read(FieldTable.read(FieldTable.read(fields[2]).fields[1]).fields[0])
        self.assertEqual(patch.class_id, 0x401206)
        self.assertEqual(patch.class_fields().fields, {
            1: replacement.write(), 2: U32.pack(0x40), 3: original.table.fields[ResourceField.URL],
        })
        with self.assertRaises(ValidationError):
            acp.set_pack_overrides((override, override))
        self.assertEqual(acp.table.fields[ProjectField.PACK_OVERRIDES], payload)
        with self.assertRaises(ValidationError):
            acp.set_pack_overrides((replace(override, dependencies=("HOST.rpk",)),))
        with self.assertRaises(ValidationError):
            ResourceOverride(replacement, ResourceRecord.create(100, 1, "Moved", 4, {})).encode()
        acp.table.fields[ProjectField.PACK_OVERRIDES_SIZE] = U32.pack(1)
        with self.assertRaises(FormatError):
            acp.inspect_pack_overrides()
        acp.set_pack_overrides(())
        self.assertEqual(acp.inspect_pack_overrides(), ())
        self.assertNotIn(ProjectField.PACK_OVERRIDES, acp.table.fields)
        self.assertNotIn(ProjectField.PACK_OVERRIDES_SIZE, acp.table.fields)

    def test_pack_features_are_independent_of_dependencies(self):
        pack = ResourcePack.create("EXAMPLE.RPK", [], ("BASE.RPK",))
        pack.set_required_features(("OptionalDlc", "OptionalDlc"))
        parsed = ResourcePack.read(pack.write())
        self.assertEqual(parsed.required_features, ["OptionalDlc"])
        self.assertEqual(parsed.dependencies, ["BASE.RPK"])
        parsed.set_required_features(())
        self.assertEqual(parsed.required_features, [])

    def test_vassal_trigger_signatures_keep_original_slot_types(self):
        house = invoke("houses.iterator", index=1)
        self.assertEqual(invoke("houses.overlord", house=house).data_type, DataType.HOUSE)
        self.assertEqual(invoke("houses.side", house=house).data_type, DataType.SIDE)
        unit = invoke("units.iterator", index=2)
        self.assertEqual(invoke("races.of_unit", unit=unit).data_type, DataType.RACE)
        with self.assertRaises(ValidationError):
            invoke("houses.overlord", house=unit)
        alias = FunctionSpec("scan.overlord", DataType.HOUSE, 20, (Parameter("argument_1", DataType.HOUSE),), "")
        profile = replace(DEFAULT_PROFILE, functions={**DEFAULT_PROFILE.functions, alias.name: alias})
        chosen, aliases = reverse_signatures(profile)[DataType.HOUSE, 20]
        self.assertEqual(chosen.name, "houses.overlord")
        self.assertEqual(aliases, ("scan.overlord",))
