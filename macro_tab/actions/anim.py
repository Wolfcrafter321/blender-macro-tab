"""Animation operators (ported from the old AnimUtil/anim_util.py)."""
import bpy


def _active_armature(context):
    obj = context.object
    return obj if obj is not None and obj.type == 'ARMATURE' else None


class MACROTAB_OT_toggle_bone_constraints(bpy.types.Operator):
    bl_idname = "macro_tab.toggle_bone_constraints"
    bl_label = "Toggle Bone Constraints"
    bl_description = ("Mute / unmute the constraints of the selected pose bones "
                      "(of all bones when none is selected). If any is active, all get muted")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None

    def execute(self, context):
        armature = context.object
        bones = context.selected_pose_bones or armature.pose.bones
        constraints = [c for bone in bones for c in bone.constraints]
        if not constraints:
            self.report({'WARNING'}, "No constraints found")
            return {'CANCELLED'}
        mute = any(not c.mute for c in constraints)
        for constraint in constraints:
            constraint.mute = mute
        self.report({'INFO'}, f"{len(constraints)} constraints -> {'OFF' if mute else 'ON'}")
        return {'FINISHED'}


class MACROTAB_OT_bake_to_named_clip(bpy.types.Operator):
    bl_idname = "macro_tab.bake_to_named_clip"
    bl_label = "Bake to Named Clip"
    bl_description = ("Bake the armature's visual pose (Visual Keying on, Only Selected off) into a new action and push it "
                      "down to an NLA track of the same name. The frame range defaults to the current action's range")
    bl_options = {'REGISTER', 'UNDO'}

    clip_name: bpy.props.StringProperty(name="Name")
    frame_start: bpy.props.IntProperty(name="Start")
    frame_end: bpy.props.IntProperty(name="End")

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None

    def invoke(self, context, event):
        obj = context.object
        self.clip_name = obj.name
        action = obj.animation_data.action if obj.animation_data else None
        if action is not None:
            self.frame_start = int(action.frame_range[0])
            self.frame_end = int(action.frame_range[1])
        else:
            self.frame_start = context.scene.frame_start
            self.frame_end = context.scene.frame_end
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "clip_name")
        row = layout.row(align=True)
        row.prop(self, "frame_start")
        row.prop(self, "frame_end")

    def execute(self, context):
        obj = context.object
        name = self.clip_name.strip()
        if not name:
            self.report({'ERROR'}, "Enter a name")
            return {'CANCELLED'}
        if self.frame_end < self.frame_start:
            self.report({'ERROR'}, "The end frame is before the start frame")
            return {'CANCELLED'}

        original_mode = obj.mode
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.nla.bake(
            frame_start=self.frame_start,
            frame_end=self.frame_end,
            only_selected=False,
            visual_keying=True,
            clear_constraints=False,
            clear_parents=False,
            use_current_action=False,
            clean_curves=False,
            bake_types={'POSE'},
        )
        bpy.ops.object.mode_set(mode=original_mode)

        action = obj.animation_data.action if obj.animation_data else None
        if action is None:
            self.report({'ERROR'}, "Baking failed")
            return {'CANCELLED'}
        action.name = name
        track = obj.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, int(action.frame_range[0]), action)
        strip.name = name
        obj.animation_data.action = None
        self.report({'INFO'}, f"Baked '{name}'")
        return {'FINISHED'}


CLASSES = (MACROTAB_OT_toggle_bone_constraints, MACROTAB_OT_bake_to_named_clip)
