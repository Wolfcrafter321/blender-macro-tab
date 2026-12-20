"""Built-in operators that ship with Macro Tab. Blocks in MacroTab.json call them by bl_idname."""
from . import anim, mesh, rig

CLASSES = (*rig.CLASSES, *anim.CLASSES, *mesh.CLASSES)
