"""Targeted edits to observed native equipment item records."""

from .errors import ValidationError
from .formats.binary import FieldTable
from .formats.rpk import ResourceRecord


_EQUIPMENT_ITEM = 0x471D25
_BASE_EQUIPMENT_ITEM = 0x471D18
_DROP_ON_DEATH = 7


def with_equipment_drop_on_death(item: ResourceRecord, enabled: bool) -> ResourceRecord:
    """Return a copy with the native death-drop flag set explicitly."""
    if item.class_id != _EQUIPMENT_ITEM or _BASE_EQUIPMENT_ITEM not in item.table.fields:
        raise ValidationError("Expected a supported native equipment item record")
    if type(enabled) is not bool:
        raise ValidationError("The equipment death-drop flag must be a bool")
    fields = FieldTable.read(item.table.fields[_BASE_EQUIPMENT_ITEM])
    existing = fields.fields.get(_DROP_ON_DEATH)
    if existing is not None and existing not in (b"\x00", b"\x01"):
        raise ValidationError("Unsupported equipment death-drop field")
    fields.fields[_DROP_ON_DEATH] = bytes([enabled])
    result = ResourceRecord.read(item.write())
    result.table.fields[_BASE_EQUIPMENT_ITEM] = fields.write()
    return result
