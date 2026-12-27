from contextlib import redirect_stdout
import gettext
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import struct
import zlib

from aow4modkit import ModProject, Trigger, actions, events, build, verify_package_archive, ValidationError
from aow4modkit.cli import main, inspect_file
from aow4modkit.formats.acp import ContentProject
from aow4modkit.constants import ProjectField
from aow4modkit.formats.binary import decode_strings


def project():
    p = ModProject("Packaging example", "PackageExample", "0.1", "Tester", "658c91e0-87e0-477f-af6b-7a131ff469c7",
                   tags=("Mod", "Spells", "Units", "Abilities"), messages={"EXAMPLE@NAME": "Ĺ˝luĹĄouÄŤkĂ˝"})
    p.add_trigger(Trigger("hello", [events.new_turn()], [actions.log("hello")]))
    return p


class BuildTests(unittest.TestCase):
    def test_launcher_preview_can_differ_from_workshop_without_overwriting_it(self):
        def png(rgb):
            def chunk(kind, data):
                return struct.pack(">I", len(data))+kind+data+struct.pack(">I", zlib.crc32(kind+data))
            return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+
                    chunk(b"IDAT", zlib.compress(b"\x00"+rgb))+chunk(b"IEND", b""))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            square, wide = root/"square.png", root/"wide.png"
            square.write_bytes(png(b"\xff\x00\x00"))
            wide.write_bytes(png(b"\x00\x00\xff"))
            p = project()
            p.thumbnail, p.launcher_thumbnail = square, wide
            files = p.plan()["files"]
            self.assertEqual(files["thumbnail.png"], square.read_bytes())
            self.assertEqual(files[".metadata/thumbnail.png"], wide.read_bytes())

    def test_whole_package_and_reproducibility(self):
        p = project()
        with tempfile.TemporaryDirectory() as folder:
            first = build(p, folder, game_version="2.3.0")
            data = first.archive.read_bytes()
            second = build(p, folder, game_version="2.3.0")
            self.assertEqual(second.archive.read_bytes(), data)
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                metadata = json.loads(archive.read("PackageExample/.metadata/metadata.json"))
                self.assertEqual(metadata["tags"], ["Mod", "Spells", "Units", "Abilities"])
                acp = ContentProject.read(archive.read("PackageExample/PackageExample.acp"))
                self.assertEqual(decode_strings(acp.table.fields[ProjectField.TAGS]), metadata["tags"])
                self.assertEqual(tuple(int.from_bytes(acp.table.fields[f], "little") for f in (
                    ProjectField.VERSION_MAJOR, ProjectField.VERSION_MINOR, ProjectField.BUILD_NUMBER)), (0, 1, 0))
                catalog = gettext.GNUTranslations(io.BytesIO(archive.read("PackageExample/Language/packageexample.mo")))
                self.assertEqual(catalog.gettext("EXAMPLE@NAME"), "Ĺ˝luĹĄouÄŤkĂ˝")
                manifest = json.loads(archive.read("manifest.json"))
                for name, digest in manifest["payload_sha256"].items():
                    self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(), digest)
                self.assertFalse(any(n.endswith(".py") for n in archive.namelist()))
            info = inspect_file(first.mod_directory / "Packs/packageexample.rpk")
            self.assertEqual(len(info["resources"]), 1)

    def test_unowned_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "PackageExample-0.1"; target.mkdir()
            (target / "precious.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(ValidationError):
                build(project(), folder)
            self.assertEqual((target / "precious.txt").read_text(), "keep")

    def test_verify_package_rejects_missing_or_changed_payload(self):
        digest = hashlib.sha256(b"original").hexdigest()
        manifest = {"payload_sha256": {"Example/asset.bin": digest}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Example.zip"
            for content, error in ((b"original", None), (b"changed", "hash mismatch"), (None, "missing")):
                with self.subTest(content=content):
                    with zipfile.ZipFile(path, "w") as archive:
                        archive.writestr("manifest.json", json.dumps(manifest))
                        if content is not None:
                            archive.writestr("Example/asset.bin", content)
                    if error is None:
                        self.assertEqual(verify_package_archive(path), manifest)
                        with redirect_stdout(io.StringIO()):
                            self.assertEqual(main(["verify-package", str(path)]), 0)
                    else:
                        with self.assertRaisesRegex(ValidationError, error):
                            verify_package_archive(path)

    def test_path_like_folder_is_rejected(self):
        p = project(); p.folder = "../outside"
        with self.assertRaises(ValidationError):
            p.plan()

    def test_cli_init_validate_package_and_inspect(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            path = Path(folder) / "project"
            self.assertEqual(main(["init", str(path)]), 0)
            self.assertEqual(main(["validate", str(path / "mod.py"), "--game-version", "2.3.0"]), 0)
            self.assertEqual(main(["package", str(path / "mod.py"), "--game-version", "2.3.0"]), 0)
            self.assertTrue((path / "artifacts/HelloRealm-0.1.zip").is_file())
