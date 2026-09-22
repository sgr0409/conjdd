"""Content operators for Question 1 (fixed-profile minimization; see
docs/research-plan.md Section 4). Each strictly decreases a real size
measure (field count, list length, or content-string length) and operates
on a plain tree (nested dict/list/str) -- the render function in render.py
is what turns that tree into text under a fixed, externally-chosen profile.

reflow is deliberately grouped separately: per Section 3a/3b Trace D, it is
necessary companion infrastructure to shrink_scalar_content (content
shrinking alone goes blind to the bug once a value is short enough to
render on one physical line under natural auto-wrap), but it does not
itself reduce the size measure, so it is not one of the four operators
above -- it is invoked by the search whenever a candidate shrink would
otherwise collapse to a single physical line.
"""

from __future__ import annotations

import copy

Path = tuple[object, ...]


def _get(tree, path: Path):
    node = tree
    for key in path:
        node = node[key]
    return node


def _set(tree, path: Path, value):
    tree = copy.deepcopy(tree)
    node = tree
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return tree


def _delete(tree, path: Path):
    tree = copy.deepcopy(tree)
    node = tree
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    return tree


def field_paths(tree, prefix: Path = ()) -> list[Path]:
    """All mapping-key paths, deepest first, so dropping one doesn't
    invalidate the indices of siblings still to be tried."""
    out: list[Path] = []
    if isinstance(tree, dict):
        for key, value in tree.items():
            path = prefix + (key,)
            out.extend(field_paths(value, path))
            out.append(path)
    elif isinstance(tree, list):
        for i, value in enumerate(tree):
            out.extend(field_paths(value, prefix + (i,)))
    return out


def list_paths(tree, prefix: Path = ()) -> list[Path]:
    out: list[Path] = []
    if isinstance(tree, dict):
        for key, value in tree.items():
            out.extend(list_paths(value, prefix + (key,)))
    elif isinstance(tree, list):
        if len(tree) > 1:
            out.append(prefix)
        for i, value in enumerate(tree):
            out.extend(list_paths(value, prefix + (i,)))
    return out


def scalar_paths(tree, prefix: Path = ()) -> list[Path]:
    out: list[Path] = []
    if isinstance(tree, dict):
        for key, value in tree.items():
            out.extend(scalar_paths(value, prefix + (key,)))
    elif isinstance(tree, list):
        for i, value in enumerate(tree):
            out.extend(scalar_paths(value, prefix + (i,)))
    elif isinstance(tree, str):
        out.append(prefix)
    return out


def drop_field(tree, path: Path):
    """Remove one mapping key (path must point at a dict entry, i.e. its
    parent is a dict). Not applicable to list elements -- use
    simplify_list_to_one for those."""
    return _delete(tree, path)


def simplify_list_to_one(tree, path: Path):
    """Replace the list at path with just its first element."""
    lst = _get(tree, path)
    return _set(tree, path, lst[:1])


def strip_trailing_whitespace(tree, path: Path):
    value = _get(tree, path)
    stripped = value.rstrip()
    if stripped == value:
        return None
    return _set(tree, path, stripped)


def wrapper_paths(tree, prefix: Path = ()) -> list[Path]:
    """Paths to dict-valued keys that could be collapsed via hoist_field --
    any mapping key whose own value is itself a mapping. Deepest first, same
    reasoning as field_paths."""
    out: list[Path] = []
    if isinstance(tree, dict):
        for key, value in tree.items():
            path = prefix + (key,)
            out.extend(wrapper_paths(value, path))
            if isinstance(value, dict):
                out.append(path)
    elif isinstance(tree, list):
        for i, value in enumerate(tree):
            out.extend(wrapper_paths(value, prefix + (i,)))
    return out


def hoist_field(tree, path: Path):
    """Collapse a wrapper dict's contents up into its own parent container,
    replacing the wrapper key with its children directly:
    {"x_cisa_kev": {"notes": v}} at path ("x_cisa_kev",) becomes
    {"notes": v}. This is what field_paths/drop_field can't do on their own
    -- pure deletion can empty a wrapper out, but never eliminates the
    wrapper level itself once something inside it must be kept (the gap
    Trace A's by-hand search closed manually that the automated search
    initially couldn't -- see docs/research-plan.md Section 9).

    Returns None (not applicable) if the parent isn't a dict, if the target
    isn't a dict, or if hoisting would silently overwrite a same-named
    sibling key -- the last is a real correctness risk, not just an edge
    case to skip quietly."""
    if len(path) == 0:
        return None
    parent_path = path[:-1]
    key = path[-1]
    parent = _get(tree, parent_path)
    if not isinstance(parent, dict):
        return None
    wrapper = parent[key]
    if not isinstance(wrapper, dict):
        return None
    collisions = set(wrapper.keys()) & (set(parent.keys()) - {key})
    if collisions:
        return None

    tree = copy.deepcopy(tree)
    node = tree
    for k in parent_path:
        node = node[k]
    wrapper_copy = node.pop(key)
    node.update(wrapper_copy)
    return tree
