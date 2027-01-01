"""The bundled node assets: appended on demand from assets/easytext_v3.blend inside the add-on.

What comes in with a node group (its sub-groups, materials, font, note texts) is shared with what the file
already has, so a second text does not double it. Groups are shared only between the same version: a file keeps
the groups it was made with until `update.update_file` replaces them."""

from __future__ import annotations

import functools
import hashlib
import pathlib
import re
import tomllib

import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot

from .rigs import PANEL_GROUP, SOCKET_MAP_KEY, is_panel  # the control panel in the node editor; the build's mark

ASSET_FILE = pathlib.Path(__file__).parent / "assets" / "easytext_v3.blend"
TEXT_GROUP = "ET Text Mesh"  # inputs as modifier panels, for the sidebar
LIGHT_RIG_GROUP = "ET Light Rig"
TEXT_GROUPS = (TEXT_GROUP, PANEL_GROUP)
VERSION_KEY = "et_version"  # ID property on every built group: the version that built it (since 3.0.6)
DIGEST_KEY = "et_digest"  # ID property on every built note text: the digest of its wording (since 3.0.6)
KINDS = ("node_groups", "materials", "fonts", "texts")  # what comes in with a node group
_COPY_SUFFIX = re.compile(r"\.\d{3}$")  # the number Blender adds to a name that is taken


class OtherVersion(RuntimeError):
    """The file has Easy Text node groups of another version than the bundled ones."""


# ---------------------------------------------------------------------------------------------- versions


@functools.cache
def addon_version() -> str:
    """The version of this add-on, from its manifest (the node assets are built with the same number)."""
    with open(pathlib.Path(__file__).parent / "blender_manifest.toml", "rb") as fh:
        return tomllib.load(fh)["version"]


def version_key(version: str | None) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except (AttributeError, ValueError):
        return ()


def built(tree: bpy.types.NodeTree) -> bool:
    """True for a node group of this file that the Easy Text build made: it carries the socket map. A group of
    the user that only has an Easy Text name does not."""
    return tree.library is None and tree.override_library is None and SOCKET_MAP_KEY in tree


def group_version(tree: bpy.types.NodeTree) -> str | None:
    """The version that built a group, or None for a group from before 3.0.6."""
    stamp = tree.get(VERSION_KEY)
    return stamp if isinstance(stamp, str) else None


def is_outdated(tree: bpy.types.NodeTree) -> bool:
    """True if an older version than this add-on built the group."""
    return version_key(group_version(tree)) < version_key(addon_version())


def digest(text: bpy.types.Text) -> str:
    return hashlib.sha256(text.as_string().encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------------------------- sharing


def known_ids() -> dict[str, set[int]]:
    """The file's node groups, materials, fonts and texts by session id, to tell afterwards what came in."""
    return {kind: {item.session_uid for item in getattr(bpy.data, kind)} for kind in KINDS}


def arrivals(kind: str, known: dict[str, set[int]]) -> list[bpy.types.ID]:
    return [item for item in getattr(bpy.data, kind) if item.session_uid not in known[kind]]


def base_name(item: bpy.types.ID) -> str:
    """The name without the number Blender adds when the name is taken."""
    return _COPY_SUFFIX.sub("", item.name)


def same_name(copy: bpy.types.ID, own: bpy.types.ID) -> bool:
    return own.name == base_name(copy)


def same_font(copy: bpy.types.VectorFont, own: bpy.types.VectorFont) -> bool:
    if copy.filepath == "<builtin>" or own.filepath == "<builtin>":
        return copy.filepath == own.filepath
    return bpy.path.abspath(copy.filepath) == bpy.path.abspath(own.filepath)


def same_text(copy: bpy.types.Text, own: bpy.types.Text) -> bool:
    return same_name(copy, own) and copy.as_string() == own.as_string()


def keep_own(kind: str, known: dict[str, set[int]], same) -> None:
    """Map the copies that came in onto the file's own data-blocks and remove the copies. `same(copy, own)`
    decides whether a data-block of the file takes the place of a copy."""
    collection = getattr(bpy.data, kind)
    own_ids = [item for item in collection if item.session_uid in known[kind]]
    for copy in arrivals(kind, known):
        own = next((item for item in own_ids if same(copy, item)), None)
        if own is None:
            continue
        if DIGEST_KEY in copy:  # a note with the built wording: the file's text is that note
            own[DIGEST_KEY] = copy[DIGEST_KEY]
        copy.user_remap(own)
        collection.remove(copy)


def keep_own_data(known: dict[str, set[int]]) -> None:
    """The file's own materials, fonts and note texts stay; what came in and nothing uses is removed."""
    keep_own("materials", known, same_name)
    keep_own("fonts", known, same_font)
    keep_own("texts", known, same_text)
    for kind in ("materials", "fonts", "texts"):  # texts last: a material's note goes with the material
        collection = getattr(bpy.data, kind)
        for item in arrivals(kind, known):
            if item.users == 0:
                collection.remove(item)


def drop_libraries(before: set[int]) -> None:
    """Reading the asset file leaves an empty library entry behind."""
    for library in list(bpy.data.libraries):
        if library.session_uid not in before and not library.users_id:
            bpy.data.libraries.remove(library)


def _share_groups(known: dict[str, set[int]]) -> None:
    """A sub-group that came in under a numbered name gives way to the file's own group of that name, if the
    same version built it."""
    for copy in arrivals("node_groups", known):
        own = bpy.data.node_groups.get(base_name(copy))
        if own is None or own == copy or own.session_uid not in known["node_groups"] or not built(own):
            continue
        if group_version(own) != group_version(copy):
            raise OtherVersion(
                "This file has Easy Text node groups of another version. Update them first (sidebar, Easy Text)"
            )
        copy.user_remap(own)
        bpy.data.node_groups.remove(copy)


def ensure_group(name: str) -> bpy.types.NodeTree:
    """The node group by name, appended from the bundled file (with its sub-groups, materials and font) if missing.
    Raises `OtherVersion`, with the file as it was, if the file's Easy Text groups are of another version."""
    tree = bpy.data.node_groups.get(name)
    if tree is not None:
        return tree
    if not ASSET_FILE.exists():
        raise FileNotFoundError(f"Easy Text asset file missing: {ASSET_FILE}")
    known = known_ids()
    libraries = {library.session_uid for library in bpy.data.libraries}
    try:
        with bpy.data.libraries.load(str(ASSET_FILE), link=False) as (data_from, data_to):
            if name not in data_from.node_groups:
                raise KeyError(f"{name!r} is not in {ASSET_FILE.name}")
            data_to.node_groups = [name]
        try:
            _share_groups(known)
        except OtherVersion:  # refused: everything that came in goes, the file's own data is not touched
            bpy.data.batch_remove([item for kind in KINDS for item in arrivals(kind, known)])
            raise
        keep_own_data(known)
    finally:
        drop_libraries(libraries)
    tree = bpy.data.node_groups[name]
    tree.use_fake_user = True
    return tree


def default_materials(tree: bpy.types.NodeTree) -> list[bpy.types.Material]:
    """The materials a text tree assigns by default (front, side, bevel, plate), for the slots of a new text."""
    node = tree.nodes.get("Mesh Generation") if is_panel(tree) else None
    if node is not None:  # control panel: the defaults sit on the Mesh Generation node
        values = [s.default_value for s in node.inputs if s.type == "MATERIAL" and not s.is_linked]
    else:  # ET Text Mesh: the defaults sit on the group interface
        values = [
            item.default_value
            for item in tree.interface.items_tree
            if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type == "NodeSocketMaterial"
        ]
    found: list[bpy.types.Material] = []
    for mat in values:
        if mat is not None and mat not in found:
            found.append(mat)
    return found


def text_modifier(ob: bpy.types.Object | None) -> bpy.types.NodesModifier | None:
    """The Easy Text modifier of an object, if it has one."""
    if ob is None:
        return None
    for mod in ob.modifiers:
        if mod.type == "NODES" and mod.node_group is not None:
            if mod.node_group.name in TEXT_GROUPS or is_panel(mod.node_group):
                return mod
    return None


# ---------------------------------------------------------------------------------------------- animation


def animated(item: bpy.types.ID) -> list:
    """What holds an action on a data-block: its animation data and the strips of its NLA tracks."""
    data = item.animation_data
    if data is None:
        return []
    strips = [strip for track in data.nla_tracks for strip in track.strips]
    return [holder for holder in (data, *strips) if holder.action is not None]


def animated_paths(item: bpy.types.ID) -> set[str]:
    """The data paths that keyframes (also in NLA strips) or drivers write on a data-block."""
    curves = list(item.animation_data.drivers) if item.animation_data is not None else []
    for holder in animated(item):
        bag = action_get_channelbag_for_slot(holder.action, holder.action_slot)
        curves += bag.fcurves if bag is not None else ()
    return {curve.data_path for curve in curves}
