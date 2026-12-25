"""Find the shortcut mapped to an action in the running kitty."""

from typing import Any

from kitty.fast_data_types import (
    GLFW_MOD_ALT,
    GLFW_MOD_CONTROL,
    GLFW_MOD_SHIFT,
    GLFW_MOD_SUPER,
    get_boss,
    get_options,
)

SYMBOLS = (
    (GLFW_MOD_CONTROL, "⌃"),
    (GLFW_MOD_ALT, "⌥"),
    (GLFW_MOD_SUPER, "⌘"),
    (GLFW_MOD_SHIFT, "⇧"),
)
FUNCTIONAL_KEYS = 0xE000  # kitty numbers keys without a character (tab, arrows, ...) from here


def shortcut(*actions: str) -> tuple[str, str] | None:
    """Modifiers and key, such as ("⌘⇧", "S"), of the key mapped to one of the actions.

    An action is kitty's name for it, or a file or argument in the mapping if it contains "-".
    A mapping with cmd is preferred, then the one defined last.
    """
    # On macOS kitty moves the shortcuts shown in its menus out of the key map.
    in_menus = get_boss().mappings.global_shortcuts
    candidates: list[Any] = [in_menus[a] for a in actions if a in in_menus]
    for trigger, definitions in get_options().keyboard_modes[""].keymap.items():
        # The last definition for a key is the one in effect.
        definition = next(
            (d for d in reversed(definitions) if d.is_suitable_for_global_shortcut), None
        )
        if definition is None:
            continue
        mapped = definition.definition
        if any(a in mapped if "-" in a else a == mapped.partition(" ")[0] for a in actions):
            candidates.append(trigger)
    candidates = [c for c in candidates if 0x20 < c.key < FUNCTIONAL_KEYS]
    if not candidates:
        return None
    found = ([c for c in candidates if c.mods & GLFW_MOD_SUPER] or candidates)[-1]
    return "".join(s for mod, s in SYMBOLS if found.mods & mod), chr(found.key).upper()
