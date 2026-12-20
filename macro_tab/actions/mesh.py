"""Mesh operators (ported from the old Common/common.py and RigUtil/rig_util.py)."""
import bpy


def _selected_meshes(context):
    return [obj for obj in context.selected_objects if obj.type == 'MESH']


class MACROTAB_OT_rename_mesh_data(bpy.types.Operator):
    bl_idname = "macro_tab.rename_mesh_data"
    bl_label = "Rename Mesh Data to Object Name"
    bl_description = "Give the mesh data of every selected mesh object the same name as its object"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(_selected_meshes(context))

    def execute(self, context):
        meshes = _selected_meshes(context)
        for obj in meshes:
            obj.data.name = obj.name
        self.report({'INFO'}, f"Renamed the data of {len(meshes)} meshes")
        return {'FINISHED'}


class MACROTAB_OT_clear_vertex_groups(bpy.types.Operator):
    bl_idname = "macro_tab.clear_vertex_groups"
    bl_label = "Clear All Vertex Groups"
    bl_description = "Delete every vertex group of the selected mesh objects"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(_selected_meshes(context))

    def execute(self, context):
        meshes = _selected_meshes(context)
        for obj in meshes:
            obj.vertex_groups.clear()
        self.report({'INFO'}, f"Cleared the vertex groups of {len(meshes)} meshes")
        return {'FINISHED'}


CLASSES = (MACROTAB_OT_rename_mesh_data, MACROTAB_OT_clear_vertex_groups)
