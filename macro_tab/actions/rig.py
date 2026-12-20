"""Rigging operators (ported from the old RigUtil/rig_util.py and testing/SetNotToDeform.py)."""
import bpy
import bmesh


def _active_armature(context):
    obj = context.object
    return obj if obj is not None and obj.type == 'ARMATURE' else None


def _other_selected_armature(context):
    """The one selected armature that is not the active one (or None)."""
    active = context.view_layer.objects.active
    others = [o for o in context.selected_objects if o.type == 'ARMATURE' and o != active]
    return others[0] if len(others) == 1 else None


class MACROTAB_OT_add_copy_transforms(bpy.types.Operator):
    bl_idname = "macro_tab.add_copy_transforms"
    bl_label = "Add Copy Transforms (IK/FK)"
    bl_description = ("Selected pose bones get Copy Transforms constraints targeting their IK / FK partner bones "
                      "(named '<bone> IK', '<bone>_IK', '<bone> FK' or '<bone>_FK')")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None and context.mode == 'POSE' and bool(context.selected_pose_bones)

    def execute(self, context):
        armature = context.object
        bones = armature.data.bones
        added = 0
        without_partner = 0
        for pose_bone in context.selected_pose_bones:
            partners = [pose_bone.name + suffix for suffix in (" IK", "_IK", " FK", "_FK") if pose_bone.name + suffix in bones]
            if not partners:
                without_partner += 1
                continue
            for partner in partners:
                constraint = pose_bone.constraints.new('COPY_TRANSFORMS')
                constraint.target = armature
                constraint.subtarget = partner
                added += 1
        if added == 0:
            self.report({'WARNING'}, "No IK/FK partner bones were found for the selected bones")
            return {'CANCELLED'}
        message = f"Added {added} Copy Transforms constraints"
        if without_partner:
            message += f" ({without_partner} bones had no IK/FK partner)"
        self.report({'INFO'}, message)
        return {'FINISHED'}


class MACROTAB_OT_copy_armature_motion(bpy.types.Operator):
    bl_idname = "macro_tab.copy_armature_motion"
    bl_label = "Copy Motion Between Armatures"
    bl_description = ("Select two armatures (active = receiver). Bones with the same name in both get "
                      "Copy Location / Rotation / Scale constraints that follow the other armature")
    bl_options = {'REGISTER', 'UNDO'}

    space: bpy.props.EnumProperty(
        name="Space",
        items=[('POSE', "Pose Space", "Follow the pose in pose space"), ('LOCAL', "Local Space", "Follow in local space")],
        default='POSE',
    )

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None and _other_selected_armature(context) is not None

    def execute(self, context):
        receiver = context.object
        source = _other_selected_armature(context)
        count = 0
        for bone in receiver.pose.bones:
            if bone.name not in source.pose.bones:
                continue
            for kind, name in (('COPY_LOCATION', "Copy_Location"), ('COPY_ROTATION', "Copy_Rotation"), ('COPY_SCALE', "Copy_Scale")):
                constraint = bone.constraints.new(kind)
                constraint.name = name
                constraint.target = source
                constraint.subtarget = bone.name
                constraint.owner_space = self.space
                constraint.target_space = self.space
            count += 1
        self.report({'INFO'}, f"{count} bones now follow '{source.name}'")
        return {'FINISHED'}


class MACROTAB_OT_child_of_by_name(bpy.types.Operator):
    bl_idname = "macro_tab.child_of_by_name"
    bl_label = "Child Of by Bone Name"
    bl_description = ("In pose mode, select bones on the active armature and one other armature: each selected bone "
                      "gets a Child Of constraint to the bone with the same name on the other armature")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return (_active_armature(context) is not None and context.mode == 'POSE' and bool(context.selected_pose_bones)
                and _other_selected_armature(context) is not None)

    def execute(self, context):
        target = _other_selected_armature(context)
        names = {bone.name for bone in target.pose.bones}
        added = 0
        for bone in context.selected_pose_bones:
            if bone.name not in names:
                continue
            constraint = bone.constraints.new('CHILD_OF')
            constraint.target = target
            constraint.subtarget = bone.name
            added += 1
        self.report({'INFO'}, f"Added {added} Child Of constraints")
        return {'FINISHED'} if added else {'CANCELLED'}


class MACROTAB_OT_clear_bone_constraints(bpy.types.Operator):
    bl_idname = "macro_tab.clear_bone_constraints"
    bl_label = "Clear Bone Constraints"
    bl_description = "Remove the constraints of every bone of the active armature (or only the selected pose bones)"
    bl_options = {'REGISTER', 'UNDO'}

    selected_only: bpy.props.BoolProperty(name="Selected Only", description="Only selected pose bones", default=False)

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None

    def execute(self, context):
        armature = context.object
        bones = armature.pose.bones
        if self.selected_only and context.selected_pose_bones:
            bones = context.selected_pose_bones
        removed = 0
        for bone in bones:
            # copy first: removing while iterating skips every second constraint
            for constraint in list(bone.constraints):
                bone.constraints.remove(constraint)
                removed += 1
        self.report({'INFO'}, f"{armature.name}: removed {removed} constraints")
        return {'FINISHED'}


def _bone_shapes(operator, context, shape, size):
    armature = _active_armature(context)
    if armature is None:
        return {'CANCELLED'}
    if armature.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    world = armature.matrix_world
    linear = world.to_3x3()
    created = []
    for bone in armature.data.bones:
        head = world @ bone.head_local
        tail = world @ bone.tail_local
        axis = linear @ (bone.tail_local - bone.head_local)
        mesh = bpy.data.meshes.new(f"{shape}_{bone.name}")
        builder = bmesh.new()
        if shape == "Cube":
            bmesh.ops.create_cube(builder, size=1.0)
        else:
            bmesh.ops.create_uvsphere(builder, u_segments=24, v_segments=12, radius=size)
        builder.to_mesh(mesh)
        builder.free()
        obj = bpy.data.objects.new(f"{shape}_{bone.name}", mesh)
        if shape == "Cube":
            obj.location = (head + tail) / 2
            obj.scale = (size, size, max(axis.length, 1e-4))
            if axis.length > 1e-9:
                obj.rotation_euler = axis.normalized().to_track_quat('Z', 'Y').to_euler()
        else:
            obj.location = head
        group = obj.vertex_groups.new(name=bone.name)
        group.add(list(range(len(mesh.vertices))), 1.0, 'REPLACE')
        context.collection.objects.link(obj)
        created.append(obj)
    for obj in context.view_layer.objects:
        obj.select_set(False)
    for obj in created:
        obj.select_set(True)
    if created:
        context.view_layer.objects.active = created[0]
    operator.report({'INFO'}, f"Created {len(created)} {shape.lower()}s (weight 1.0 on the bone's vertex group)")
    return {'FINISHED'}


class MACROTAB_OT_bone_cubes(bpy.types.Operator):
    bl_idname = "macro_tab.bone_cubes"
    bl_label = "Cubes on Bones"
    bl_description = "Create a cube along every bone, weighted 1.0 to that bone's vertex group (a quick rig-ready proxy)"
    bl_options = {'REGISTER', 'UNDO'}

    thickness: bpy.props.FloatProperty(name="Thickness", default=0.1, min=0.001, unit='LENGTH')

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None

    def execute(self, context):
        return _bone_shapes(self, context, "Cube", self.thickness)


class MACROTAB_OT_bone_spheres(bpy.types.Operator):
    bl_idname = "macro_tab.bone_spheres"
    bl_label = "Spheres on Bones"
    bl_description = "Create a sphere at the root of every bone, weighted 1.0 to that bone's vertex group"
    bl_options = {'REGISTER', 'UNDO'}

    radius: bpy.props.FloatProperty(name="Radius", default=0.1, min=0.001, unit='LENGTH')

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None

    def execute(self, context):
        return _bone_shapes(self, context, "Sphere", self.radius)


class MACROTAB_OT_set_deform(bpy.types.Operator):
    bl_idname = "macro_tab.set_deform"
    bl_label = "Set Bone Deform"
    bl_description = "Turn Deform on or off for every bone of the active armature"
    bl_options = {'REGISTER', 'UNDO'}

    deform: bpy.props.BoolProperty(name="Deform", default=True)

    @classmethod
    def poll(cls, context):
        return _active_armature(context) is not None

    def execute(self, context):
        armature = context.object
        bones = armature.data.edit_bones if armature.mode == 'EDIT' else armature.data.bones
        for bone in bones:
            bone.use_deform = self.deform
        self.report({'INFO'}, f"{armature.name}: Deform {'ON' if self.deform else 'OFF'} for {len(bones)} bones")
        return {'FINISHED'}


CLASSES = (
    MACROTAB_OT_add_copy_transforms,
    MACROTAB_OT_copy_armature_motion,
    MACROTAB_OT_child_of_by_name,
    MACROTAB_OT_clear_bone_constraints,
    MACROTAB_OT_bone_cubes,
    MACROTAB_OT_bone_spheres,
    MACROTAB_OT_set_deform,
)
