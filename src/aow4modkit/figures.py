"""Targeted edits to observed native Figure records."""
import math
import struct

from .constants import ResourceField
from .errors import ValidationError
from .formats.binary import FieldTable, U64, decode_string, encode_string
from .formats.rpk import ResourceRecord

_FIGURE = 0x460066
_FIGURE_SETTINGS = 0x470033
_SETTINGS_LINK_FIELD = 53
_STRATEGIC_SCALE_FIELD = 58
_FLOAT32 = struct.Struct("<f")


def with_strategic_figure_scale(figure: ResourceRecord, scale: float) -> ResourceRecord:
    """Return a Figure with a new strategic-map scale and the same identity."""
    if figure.class_id != _FIGURE or len(figure.table.fields.get(_STRATEGIC_SCALE_FIELD, b"")) != 4:
        raise ValidationError("Expected a Figure with an explicit strategic scale")
    if type(scale) not in (int, float):
        raise ValidationError("Strategic scale must be a positive finite float32")
    try:
        raw = _FLOAT32.pack(scale)
    except (OverflowError, struct.error) as exc:
        raise ValidationError("Strategic scale must be a positive finite float32") from exc
    stored = _FLOAT32.unpack(raw)[0]
    if not math.isfinite(stored) or stored <= 0:
        raise ValidationError("Strategic scale must be a positive finite float32")
    result = ResourceRecord.read(figure.write())
    result.table.fields[_STRATEGIC_SCALE_FIELD] = raw
    return result


def with_figure_settings(figure: ResourceRecord, settings: ResourceRecord) -> ResourceRecord:
    """Point a Figure's existing settings link at the given native settings record."""
    if figure.class_id != _FIGURE or settings.class_id != _FIGURE_SETTINGS:
        raise ValidationError("Expected a Figure and a Figure Settings record")
    raw = figure.table.fields.get(_SETTINGS_LINK_FIELD, b"")
    if not raw or raw == b"\x00":
        raise ValidationError("Expected an existing Figure Settings link")
    link = FieldTable.read(raw)
    if not {20, 22, 23} <= link.fields.keys() or len(link.fields[22]) != U64.size:
        raise ValidationError("Unsupported Figure Settings link")
    url = settings.table.fields.get(ResourceField.URL, b"")
    if not url or not decode_string(url) or not settings.name:
        raise ValidationError("Figure Settings needs a native URL and name")
    link.fields[20] = url
    link.fields[22] = U64.pack(settings.resource_id)
    link.fields[23] = encode_string(settings.name)
    result = ResourceRecord.read(figure.write())
    result.table.fields[_SETTINGS_LINK_FIELD] = link.write()
    return result
