"""The observed CPR/TEUserContentProjectData project wrapper."""
from dataclasses import dataclass
from uuid import UUID
import re

from .binary import FieldTable, U32, decode_string, encode_string, encode_strings
from .rpk import ResourceRecord
from ..constants import ProjectField, ResourceField
from ..errors import FormatError, ValidationError
from ..profiles import DEFAULT_PROFILE, GameProfile

PROJECT_PREFIX = DEFAULT_PROFILE.acp_prefix
PROJECT_HEADER_SIZE = len(PROJECT_PREFIX)
PACK_OVERRIDE_CLASS = 0x401204
RESOURCE_OVERRIDE_CLASS = 0x401206


@dataclass(frozen=True)
class ResourceOverride:
    """Replace an existing native record in place, retaining its identity."""

    original: ResourceRecord
    replacement: ResourceRecord
    feature_id: int = 0x40

    def encode(self) -> bytes:
        original_url = self.original.table.fields.get(ResourceField.URL, b"")
        if not decode_string(original_url):
            raise ValidationError("A resource override needs the original resource URL")
        if (self.original.class_id != self.replacement.class_id
                or self.original.resource_id != self.replacement.resource_id
                or original_url != self.replacement.table.fields.get(ResourceField.URL)):
            raise ValidationError("An in-place override must preserve the class, ID and URL")
        if type(self.feature_id) is not int or not 0 <= self.feature_id <= 0xFFFFFFFF:
            raise ValidationError("Override feature ID must fit unsigned 32 bits")
        return _modification_record(RESOURCE_OVERRIDE_CLASS, {
            1: self.replacement.write(),
            2: U32.pack(self.feature_id),
            3: original_url,
        })


def _modification_record(class_id: int, fields: dict[int, bytes]) -> bytes:
    return ResourceRecord(class_id, FieldTable({class_id: FieldTable(fields).write()})).write()


def _pack_key(name: str) -> str:
    if (not isinstance(name, str) or len(name) <= 4 or not name.upper().endswith(".RPK")
            or any(c in name for c in "/\\:\x00")):
        raise ValidationError("Expected an RPK filename")
    return name.upper()


@dataclass(frozen=True)
class PackOverride:
    """A native host pack's record replacements and additional dependencies."""

    pack: str
    replacements: tuple[ResourceOverride, ...]
    dependencies: tuple[str, ...] = ()

    def encode(self) -> bytes:
        host = _pack_key(self.pack)
        dependencies = tuple(dict.fromkeys(_pack_key(name) for name in self.dependencies))
        if host in dependencies:
            raise ValidationError(f"An override cannot make {host} depend on itself")
        records = {}
        seen_ids = set()
        for index, replacement in enumerate(self.replacements):
            identity = replacement.original.resource_id
            if identity in seen_ids:
                raise ValidationError(f"Duplicate resource override in {host}: {identity:016X}")
            seen_ids.add(identity)
            records[index] = replacement.encode()
        if not records:
            raise ValidationError(f"Pack override for {host} needs at least one replacement")
        return _modification_record(PACK_OVERRIDE_CLASS, {
            1: encode_string(host),
            2: FieldTable({1: FieldTable(records).write()}).write(),
            3: encode_strings(dependencies),
        })


def native_version_components(version: str) -> tuple[int, int, int]:
    """Map release text to ACP's integer major/minor/build fields.

    Two components receive build zero. Pre-release/build labels stay in JSON;
    the native engine fields can represent only three integer components.
    """
    match = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[A-Za-z][A-Za-z0-9._-]*|[-+][A-Za-z0-9+._-]+)?", version)
    if not match:
        raise ValidationError("Native mod version needs two or three numeric components and an optional release label")
    values = tuple(int(value or 0) for value in match.groups())
    if any(value > 0x7fffffff for value in values):
        raise ValidationError("Native mod version components must fit signed 32-bit integers")
    return values


@dataclass
class ContentProject:
    prefix: bytes
    table: FieldTable
    profile: GameProfile = DEFAULT_PROFILE

    @classmethod
    def read(cls, raw: bytes, *, profile: GameProfile = DEFAULT_PROFILE) -> "ContentProject":
        size = len(profile.acp_prefix)
        if len(raw) <= size or raw[:4] != profile.acp_prefix[:4]:
            raise FormatError("Unsupported or truncated ACP header")
        start = profile.acp_class_offset
        if raw[start:start+len(profile.acp_class_signature)] != profile.acp_class_signature:
            raise FormatError("Unsupported ACP project class")
        return cls(raw[:size], FieldTable.read(raw, size), profile)

    def write(self) -> bytes:
        return self.prefix + self.table.write()

    def set_pack_overrides(self, overrides: tuple[PackOverride, ...]) -> None:
        """Replace the ACP override list and update its recorded byte size together."""
        patches = {}
        seen_packs = set()
        for index, override in enumerate(overrides):
            host = _pack_key(override.pack)
            if host in seen_packs:
                raise ValidationError(f"Duplicate pack override for {host}")
            seen_packs.add(host)
            patches[index] = override.encode()
        if patches:
            payload = FieldTable({1: FieldTable(patches).write()}).write()
            self.table.fields[ProjectField.PACK_OVERRIDES_SIZE] = U32.pack(len(payload))
            self.table.fields[ProjectField.PACK_OVERRIDES] = payload
        else:
            self.table.fields.pop(ProjectField.PACK_OVERRIDES_SIZE, None)
            self.table.fields.pop(ProjectField.PACK_OVERRIDES, None)

    @classmethod
    def create(cls, *, namespace: str, name: str, description: str, author: str,
               mod_id: UUID, packs: list[str], thumbnail: str | None = None,
               version: str = "0.1.0",
               tags: tuple[str, ...] = (),
               profile: GameProfile = DEFAULT_PROFILE) -> "ContentProject":
        major, minor, build = native_version_components(version)
        fields = {
            ProjectField.NAMESPACE: encode_string(namespace),
            ProjectField.NAME: encode_string(name),
            ProjectField.DESCRIPTION: encode_string(description),
            ProjectField.AUTHOR: encode_string(author),
            ProjectField.VERSION_MINOR: U32.pack(minor),
            ProjectField.VERSION_MAJOR: U32.pack(major),
            ProjectField.PACKS: encode_strings(packs),
            ProjectField.TAGS: encode_strings(tuple(dict.fromkeys(tags))),
            ProjectField.PROFILE_31: U32.pack(3),
            ProjectField.PROFILE_39: U32.pack(2),
            ProjectField.BUILD_NUMBER: U32.pack(build),
            ProjectField.ID: mod_id.bytes_le,
        }
        if thumbnail:
            fields[ProjectField.THUMBNAIL] = encode_string(thumbnail)
        return cls(profile.acp_prefix, FieldTable(dict(sorted(fields.items()))), profile)
