"""Opt-in checks for RPK dependency graphs assembled by the caller."""
from collections.abc import Iterable, Mapping
from graphlib import CycleError, TopologicalSorter


def find_pack_dependency_cycle(
    pack_dependencies: Mapping[str, Iterable[str]],
    override_dependencies: Mapping[str, Iterable[str]] | None = None,
    *,
    roots: Iterable[str] | None = None,
) -> tuple[str, ...]:
    """Return one cycle in pack-to-dependency order, with its start repeated.

    Names are case-insensitive. Non-RPK assets are ignored. Missing pack
    entries are leaves, so an incomplete input can miss real cycles.
    """
    graph: dict[str, set[str]] = {}
    for source in (pack_dependencies, override_dependencies or {}):
        for pack, dependencies in source.items():
            graph.setdefault(pack.upper(), set()).update(
                name.upper() for name in dependencies if name.upper().endswith(".RPK")
            )
    pending = list(graph) if roots is None else [name.upper() for name in roots]
    reachable: dict[str, tuple[str, ...]] = {}
    while pending:
        pack = pending.pop()
        if pack in reachable:
            continue
        dependencies = tuple(sorted(graph.get(pack, ())))
        reachable[pack] = dependencies
        pending.extend(dependencies)
    try:
        TopologicalSorter(reachable).prepare()
    except CycleError as exc:
        return tuple(reversed(exc.args[1]))
    return ()
