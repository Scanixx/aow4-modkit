import struct
import unittest
from uuid import UUID

from aow4modkit import (with_equipment_drop_on_death, with_figure_settings,
                       with_form_trait_cost, with_strategic_figure_scale)
from aow4modkit.constants import ClassId, ProjectField, ResourceField
from aow4modkit.errors import FormatError, ValidationError
from aow4modkit.formats.binary import FieldTable, U64, encode_string, decode_string, decode_strings
from aow4modkit.formats.acp import ContentProject, native_version_components
from aow4modkit.formats.rpk import ResourcePack, ResourceRecord


class FormatTests(unittest.TestCase):
    def test_equipment_drop_on_death_changes_only_the_flag(self):
        base_class, item_class = 0x471D18, 0x471D25
        unrelated = {12: b"slot flags", 17: b"item tags"}
        item = ResourceRecord.create(item_class, 101, "Example equipment", 0, {
            base_class: FieldTable(unrelated).write(),
            item_class: FieldTable({6: b"properties"}).write(),
        })
        original = item.write()
        enabled = with_equipment_drop_on_death(item, True)
        disabled = with_equipment_drop_on_death(enabled, False)
        self.assertEqual(item.write(), original)
        self.assertEqual(FieldTable.read(enabled.table.fields[base_class]).fields, {7: b"\x01", **unrelated})
        self.assertEqual(FieldTable.read(disabled.table.fields[base_class]).fields, {7: b"\x00", **unrelated})
        self.assertEqual({key: value for key, value in disabled.table.fields.items() if key != base_class},
                         {key: value for key, value in item.table.fields.items() if key != base_class})
        with self.assertRaises(ValidationError):
            with_equipment_drop_on_death(item, 0)
        enabled.table.fields[base_class] = FieldTable({7: b"\x02"}).write()
        with self.assertRaises(ValidationError):
            with_equipment_drop_on_death(enabled, False)

    def test_form_trait_cost_preserves_identity_and_other_fields(self):
        fields = {14: struct.pack("<i", 1), 50: b"category link"}
        trait = ResourceRecord.create(ClassId.RACE_TRAIT, 101, "Example form trait", 0, {
            ClassId.RACE_TRAIT: FieldTable({6: struct.pack("<i", 1), **fields}).write(),
        })
        original = trait.write()
        zero = with_form_trait_cost(trait, 0)
        flaw = with_form_trait_cost(zero, -1)
        self.assertEqual(trait.write(), original)
        self.assertEqual(zero.class_fields().fields, {6: bytes(4), **fields})
        self.assertEqual(flaw.class_fields().fields, {6: struct.pack("<i", -1), **fields})
        self.assertEqual(zero.resource_id, trait.resource_id)
        self.assertEqual(zero.table.fields[ResourceField.URL], trait.table.fields[ResourceField.URL])
        for invalid in (False, 0.02, 2**31):
            with self.subTest(cost=invalid), self.assertRaises(ValidationError):
                with_form_trait_cost(trait, invalid)

    def test_figure_scale_and_canonical_settings_link_are_independent(self):
        settings = ResourceRecord.create(0x470033, 100, "Default Horse", 9, {})
        stale_link = FieldTable({
            20: encode_string("[#0000000000000064]0\\2"),
            22: U64.pack(100),
            23: encode_string("Old name"),
            98: b"opaque link data",
        })
        figure = ResourceRecord.create(0x460066, 101, "Horse figure", 0, {
            53: stale_link.write(), 57: struct.pack("<f", 0.8), 58: struct.pack("<f", 1.2), 90: b"other",
        })
        original = figure.write()
        linked = with_figure_settings(figure, settings)
        scale = with_strategic_figure_scale(linked, 1.4)
        self.assertEqual(figure.write(), original)
        self.assertEqual(scale.table.fields, {
            **figure.table.fields, 53: linked.table.fields[53], 58: struct.pack("<f", 1.4),
        })
        self.assertEqual(FieldTable.read(scale.table.fields[53]).fields, {
            **stale_link.fields, 20: settings.table.fields[ResourceField.URL], 23: encode_string(settings.name),
        })
        for invalid in (False, 0, -1.0, float("nan"), 1e99, 1e-100):
            with self.subTest(scale=invalid), self.assertRaises(ValidationError):
                with_strategic_figure_scale(figure, invalid)
        with self.assertRaises(ValidationError):
            with_figure_settings(figure, figure)

    def test_native_project_tags_are_serialized_and_deduplicated(self):
        project = ContentProject.create(namespace="TAGS", name="Tags", description="",
            author="Tester", mod_id=UUID(int=1), packs=[], tags=("Mod", "Spells", "Diplomacy", "Mod"))
        self.assertEqual(decode_strings(project.table.fields[ProjectField.TAGS]), ["Mod", "Spells", "Diplomacy"])

    def test_native_version_components(self):
        for text, expected in (("0.0.7", (0, 0, 7)), ("0.15", (0, 15, 0)),
                               ("0.4", (0, 4, 0)), ("1.2.3", (1, 2, 3)),
                               ("0.1.0a4", (0, 1, 0))):
            with self.subTest(text=text):
                self.assertEqual(native_version_components(text), expected)
                project = ContentProject.create(namespace="VERSIONTEST", name="Version test", description="",
                    author="Tester", mod_id=UUID(int=1), packs=[], version=text)
                self.assertEqual(tuple(struct.unpack("<I", project.table.fields[field])[0] for field in (
                    ProjectField.VERSION_MAJOR, ProjectField.VERSION_MINOR, ProjectField.BUILD_NUMBER)), expected)
        for text in ("1.2.3.4", "garbage", "1", "-1.2", "0.2147483648"):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                native_version_components(text)

    def test_noncanonical_directory_and_unknown_payload_survive(self):
        # Directory lists field 9 before field 2; payload order is the reverse.
        raw = bytes([2, 9, 2, 2, 0]) + b"ab" + b"\x00opaque\xff"
        table = FieldTable.read(raw)
        self.assertEqual(table.fields[2], b"ab")
        self.assertEqual(table.write(), raw)

    def test_wide_table_and_utf8(self):
        raw = FieldTable({800: b"a" * 300, 7: encode_string("Příliš žluťoučký")}).write()
        parsed = FieldTable.read(raw)
        self.assertEqual(parsed.write(), raw)
        self.assertEqual(decode_string(parsed.fields[7]), "Příliš žluťoučký")

    def test_malformed_tables_are_rejected(self):
        for raw in [b"", b"\x80", b"\x02\x01", bytes([2, 1, 0, 1, 0]), b"\x00extra"]:
            with self.subTest(raw=raw), self.assertRaises(FormatError):
                FieldTable.read(raw)

    def test_string_lengths_are_not_character_counts(self):
        raw = encode_string("ž")
        self.assertEqual(struct.unpack_from("<I", raw)[0], 2)
        with self.assertRaises(FormatError):
            decode_string(raw + b"x")

    def test_project_is_created_without_template(self):
        project = ContentProject.create(namespace="HELLO", name="Hello", description="Example",
                                        author="Tester", mod_id=UUID(int=1), packs=["HELLO.RPK"])
        project.table.fields[9000] = b"unknown-future-field"
        encoded = project.write()
        parsed = ContentProject.read(encoded)
        self.assertEqual(parsed.write(), encoded)
        self.assertEqual(parsed.table.fields[ProjectField.ID], UUID(int=1).bytes_le)
        self.assertEqual(parsed.table.fields[9000], b"unknown-future-field")

    def test_pack_record_and_dependency_roundtrip(self):
        resource = ResourceRecord.create(ClassId.TRIGGER, 123, "Test", 0, {ClassId.TRIGGER: b"\x00"})
        pack = ResourcePack.create("HELLO.RPK", [resource], ("OTHER.RPK",))
        pack.table.fields[9000] = b"unknown"
        raw = pack.write()
        self.assertEqual(struct.unpack_from("<I", raw, 12)[0], len(raw) - 176)
        parsed = ResourcePack.read(raw)
        parsed.verify_roundtrip()
        self.assertEqual(parsed.write(), raw)
        self.assertEqual(parsed.dependencies, ["OTHER.RPK"])
        self.assertEqual(next(parsed.records())[3].name, "Test")

    def test_unsupported_pack_is_not_silently_accepted(self):
        with self.assertRaises(FormatError):
            ResourcePack.read(b"RPK\x00" + bytes(180))

    def test_growing_utf8_name_preserves_other_rpk_records(self):
        records = [
            ResourceRecord.create(ClassId.TRIGGER, 123, "First", 0, {ClassId.TRIGGER: b"\x00"}),
            ResourceRecord.create(ClassId.TRIGGER, 456, "Second", 1, {ClassId.TRIGGER: b"\x00"}),
        ]
        original = ResourcePack.create("EXAMPLE.RPK", records).write()
        pack = ResourcePack.read(original)
        store, group, index, record = next(pack.records())
        name = "Offline ověření — " + "žluťoučký kůň " * 50
        fields = {**record.table.fields, ResourceField.NAME: encode_string(name)}
        record.table.fields[ResourceField.NAME] = fields[ResourceField.NAME]
        pack.replace_record(store, group, index, record)

        updated = ResourcePack.read(pack.write())
        updated.verify_roundtrip()
        first, second = [record for *_, record in updated.records()]
        self.assertEqual(first.table.fields, fields)
        self.assertEqual(first.resource_id, 123)
        self.assertEqual(second.write(), list(ResourcePack.read(original).records())[1][-1].write())

    def test_duplicate_resource_ids_fail_before_output(self):
        r = ResourceRecord.create(ClassId.TRIGGER, 123, "Test", 0, {ClassId.TRIGGER: b"\x00"})
        with self.assertRaises(ValidationError):
            ResourcePack.create("HELLO.RPK", [r, r])
