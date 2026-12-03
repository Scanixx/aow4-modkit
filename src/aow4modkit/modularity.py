"""Provider unlock lists used by mount category and component records."""
from .errors import ValidationError
from .expressions import ResourceHandle
from .formats.binary import FieldTable, U32, U64, encode_string
from .formats.rpk import ResourceRecord
from .native_values import HANDLE_CLASS, ResourceHandleList

_UNLOCK_FIELD = {
    0x40112E8: 2,  # Modularity: Component
    0x40112EB: 0,  # Modularity: Category
}


def add_modularity_provider_unlock(
    record: ResourceRecord, source_provider_id: int, provider: ResourceHandle,
) -> ResourceRecord:
    """Append a provider alongside one already accepted by this category or component.

    Returns a copy. Existing handles, filters and record identity are preserved.
    Apply separately to each native category and component the new provider needs.
    """
    field = _UNLOCK_FIELD.get(record.class_id)
    if field is None or not isinstance(provider, ResourceHandle):
        raise ValidationError("Expected a modularity category or component and a provider ResourceHandle")
    values = record.class_fields()
    if field not in values.fields:
        raise ValidationError("Record has no provider unlock list to extend")
    raw_list = values.fields[field]
    handles = ResourceHandleList.decode(raw_list).handles
    source_indices = [index for index, handle in enumerate(handles) if handle.resource_id == source_provider_id]
    if len(source_indices) != 1:
        raise ValidationError("Expected exactly one occurrence of the source provider")

    existing = [handle for handle in handles if handle.resource_id == provider.resource_id]
    result = ResourceRecord.read(record.write())
    if existing:
        if existing != [provider]:
            raise ValidationError("Provider ID already has conflicting or duplicate handles")
        return result

    # Keep the source's native compact/wide framing and every existing handle.
    wrapper = FieldTable.read(raw_list)
    collection = FieldTable.read(wrapper.fields[30])
    entries = FieldTable.read(collection.fields[1])
    link = FieldTable.read(entries.fields[source_indices[0]], 4)
    link.fields[20] = U64.pack(provider.resource_id)
    link.fields[22] = encode_string(provider.name)
    entries.fields[len(handles)] = U32.pack(HANDLE_CLASS) + link.write()
    collection.fields[1] = entries.write()
    wrapper.fields[30] = collection.write()
    values.fields[field] = wrapper.write()
    result.table.fields[record.class_id] = values.write()
    return result
