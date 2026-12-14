"""Targeted edits to native form trait records."""
from .constants import ClassId, FormTraitField
from .errors import ValidationError
from .formats.binary import I32
from .formats.rpk import ResourceRecord


def with_form_trait_cost(trait: ResourceRecord, cost: int) -> ResourceRecord:
    """Return a copy with an explicit signed point cost and the same identity."""
    if trait.class_id != ClassId.RACE_TRAIT or trait.class_id not in trait.table.fields:
        raise ValidationError("Expected a native race trait record")
    if type(cost) is not int or not -(2**31) <= cost < 2**31:
        raise ValidationError("Form trait cost must be a signed 32-bit integer")
    fields = trait.class_fields()
    existing = fields.fields.get(FormTraitField.POINT_COST)
    if existing is not None and len(existing) != I32.size:
        raise ValidationError("Unsupported form trait point cost field")
    fields.fields[FormTraitField.POINT_COST] = I32.pack(cost)
    result = ResourceRecord.read(trait.write())
    result.table.fields[trait.class_id] = fields.write()
    return result
