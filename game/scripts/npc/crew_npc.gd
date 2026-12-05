extends CharacterBody3D
## Crew NPC actor root (group "crew_npc", layer 4).
## Dynamically mounts res://scenes/npc/crew_visual_rig.tscn when available;
## falls back to crew_visual_proxy.gd implementing the identical visual rig contract.

const VISUAL_RIG_SCENE_PATH := "res://scenes/npc/crew_visual_rig.tscn"
const VISUAL_PROXY_SCRIPT := preload("res://scripts/npc/crew_visual_proxy.gd")

@export var npc_display_name: String = "Crew Member"

@onready var visual_mount: Node3D = $VisualMount
@onready var collision_shape: CollisionShape3D = $CollisionShape3D
@onready var routine_controller: Node = $RoutineController

var visual_rig: Node3D = null
var using_real_rig: bool = false
var current_state: String = "idle"
var current_outfit: String = "duty_jumpsuit"
var current_move_speed: float = 0.0

func _ready() -> void:
	if not is_in_group("crew_npc"):
		add_to_group("crew_npc")
	floor_snap_length = 0.25
	floor_max_angle = deg_to_rad(60.0)
	floor_constant_speed = true
	floor_block_on_wall = true
	safe_margin = 0.001
	_mount_visual_rig()

func _mount_visual_rig() -> void:
	if visual_mount == null:
		return
	for child in visual_mount.get_children():
		child.queue_free()
	if ResourceLoader.exists(VISUAL_RIG_SCENE_PATH):
		var packed := load(VISUAL_RIG_SCENE_PATH) as PackedScene
		if packed != null:
			var inst := packed.instantiate()
			if inst is Node3D:
				visual_rig = inst as Node3D
				visual_rig.name = "CrewVisualRig"
				visual_mount.add_child(visual_rig)
				using_real_rig = true
				return
	var proxy := Node3D.new()
	proxy.name = "CrewVisualProxy"
	proxy.set_script(VISUAL_PROXY_SCRIPT)
	visual_mount.add_child(proxy)
	visual_rig = proxy
	using_real_rig = false

func play_state(state_name: String, blend_time: float = 0.25, backwards: bool = false) -> void:
	current_state = state_name
	if visual_rig != null and visual_rig.has_method("play_state"):
		if backwards and visual_rig.has_method("play_state_backwards"):
			visual_rig.call("play_state_backwards", state_name, blend_time)
		else:
			visual_rig.call("play_state", state_name, blend_time)

func set_move_speed(speed_mps: float) -> void:
	current_move_speed = speed_mps
	if visual_rig != null and visual_rig.has_method("set_move_speed"):
		visual_rig.call("set_move_speed", speed_mps)

func set_outfit(outfit_id: String) -> void:
	current_outfit = outfit_id
	if visual_rig != null and visual_rig.has_method("set_outfit"):
		visual_rig.call("set_outfit", outfit_id)

func get_eye_height() -> float:
	if visual_rig != null and visual_rig.has_method("get_eye_height"):
		return float(visual_rig.call("get_eye_height"))
	return 1.56

func get_bed_pose_offset() -> Transform3D:
	if visual_rig != null and visual_rig.has_method("get_bed_pose_offset"):
		var xf: Variant = visual_rig.call("get_bed_pose_offset")
		if xf is Transform3D:
			return xf
	return Transform3D.IDENTITY

func set_visual_local_transform(xf: Transform3D) -> void:
	if visual_rig != null:
		visual_rig.transform = xf

func set_physics_enabled(enabled: bool) -> void:
	if collision_shape != null:
		collision_shape.disabled = not enabled
	if not enabled:
		velocity = Vector3.ZERO
