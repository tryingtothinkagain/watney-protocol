extends Node3D
## Temporary articulated human proxy (~1.68 m, feet at y=0, facing -Z).
## Implements the exact crew_visual_rig.gd contract so npc/routine-systems runs
## standalone and swaps seamlessly to res://scenes/npc/crew_visual_rig.tscn on merge.

const EYE_HEIGHT := 1.56
const SUPPORTED_STATES := [
	"sleep",
	"wake_groggy",
	"walk_groggy",
	"walk",
	"idle",
	"shower",
	"brush_teeth",
]

var _state: String = "idle"
var _move_speed: float = 0.0
var _outfit: String = "duty_jumpsuit"
var _anim_t: float = 0.0

var _hips: Node3D
var _torso: Node3D
var _head_pivot: Node3D
var _arm_l: Node3D
var _forearm_l: Node3D
var _arm_r: Node3D
var _forearm_r: Node3D
var _leg_l: Node3D
var _shin_l: Node3D
var _leg_r: Node3D
var _shin_r: Node3D
var _toothbrush: Node3D

var _mat_skin: StandardMaterial3D
var _mat_hair: StandardMaterial3D
var _mat_top: StandardMaterial3D
var _mat_bottom: StandardMaterial3D
var _mat_foot: StandardMaterial3D
var _mat_wrap: StandardMaterial3D
var _wrap_mesh: MeshInstance3D
var _top_mesh: MeshInstance3D
var _pelvis_mesh: MeshInstance3D

func _ready() -> void:
	_build_proxy()
	set_outfit(_outfit)
	play_state(_state, 0.0)

func play_state(state_name: String, _blend_time: float = 0.25) -> void:
	var next_state := state_name if SUPPORTED_STATES.has(state_name) else "idle"
	if next_state != _state:
		_state = next_state
		_anim_t = 0.0
	if _toothbrush != null:
		_toothbrush.visible = (_state == "brush_teeth")

func set_move_speed(speed_mps: float) -> void:
	_move_speed = maxf(speed_mps, 0.0)

func set_outfit(outfit_id: String) -> void:
	var normalized := "shower" if outfit_id == "none" else outfit_id
	_outfit = normalized
	if _mat_top == null:
		return
	match normalized:
		"sleepwear":
			_mat_top.albedo_color = Color(0.42, 0.50, 0.54)
			_mat_bottom.albedo_color = Color(0.28, 0.33, 0.38)
			_mat_foot.albedo_color = Color(0.68, 0.66, 0.63)
			if _wrap_mesh != null:
				_wrap_mesh.visible = false
			if _top_mesh != null:
				_top_mesh.visible = true
		"shower":
			_mat_top.albedo_color = _mat_skin.albedo_color
			_mat_bottom.albedo_color = _mat_skin.albedo_color
			_mat_foot.albedo_color = _mat_skin.albedo_color
			if _wrap_mesh != null:
				_wrap_mesh.visible = false
			if _top_mesh != null:
				_top_mesh.visible = false
		"shower_wrap":
			_mat_top.albedo_color = _mat_skin.albedo_color
			_mat_bottom.albedo_color = _mat_skin.albedo_color
			_mat_foot.albedo_color = _mat_skin.albedo_color
			if _wrap_mesh != null:
				_wrap_mesh.visible = true
			if _top_mesh != null:
				_top_mesh.visible = false
		_:
			# duty_jumpsuit
			_mat_top.albedo_color = Color(0.32, 0.38, 0.34)
			_mat_bottom.albedo_color = Color(0.26, 0.30, 0.28)
			_mat_foot.albedo_color = Color(0.18, 0.17, 0.16)
			if _wrap_mesh != null:
				_wrap_mesh.visible = false
			if _top_mesh != null:
				_top_mesh.visible = true

func get_eye_height() -> float:
	return EYE_HEIGHT

func get_bed_pose_offset() -> Transform3D:
	# Keeps the supine body centered on the mattress surface at y=0,
	# head resting at local +Z (~+0.78 m) and feet toward local -Z (~-0.84 m).
	return Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, 0.0))

func get_current_state() -> String:
	return _state

func get_current_outfit() -> String:
	return _outfit

func _make_mat(col: Color, rough: float = 0.78) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	return m

func _add_part(parent: Node3D, mesh: Mesh, pos: Vector3, mat: Material, rot: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.rotation = rot
	mi.material_override = mat
	parent.add_child(mi)
	return mi

func _cap(r: float, h: float) -> CapsuleMesh:
	var c := CapsuleMesh.new()
	c.radius = r
	c.height = h
	c.radial_segments = 12
	c.rings = 4
	return c

func _build_proxy() -> void:
	_mat_skin = _make_mat(Color(0.80, 0.63, 0.52), 0.62)
	_mat_hair = _make_mat(Color(0.20, 0.14, 0.11), 0.72)
	_mat_top = _make_mat(Color(0.32, 0.38, 0.34), 0.82)
	_mat_bottom = _make_mat(Color(0.26, 0.30, 0.28), 0.84)
	_mat_foot = _make_mat(Color(0.18, 0.17, 0.16), 0.75)
	_mat_wrap = _make_mat(Color(0.76, 0.66, 0.56), 0.90)

	_hips = Node3D.new()
	_hips.name = "Hips"
	_hips.position = Vector3(0.0, 0.88, 0.0)
	add_child(_hips)

	var pelv := BoxMesh.new()
	pelv.size = Vector3(0.28, 0.16, 0.18)
	_pelvis_mesh = _add_part(_hips, pelv, Vector3(0.0, 0.0, 0.0), _mat_bottom)

	_torso = Node3D.new()
	_torso.name = "Torso"
	_torso.position = Vector3(0.0, 0.08, 0.0)
	_hips.add_child(_torso)

	# Upper torso (chest + waist)
	_top_mesh = _add_part(_torso, _cap(0.145, 0.46), Vector3(0.0, 0.24, 0.0), _mat_top)
	# Bare torso fallback under towel wrap
	var skin_torso := _add_part(_torso, _cap(0.135, 0.44), Vector3(0.0, 0.24, 0.0), _mat_skin)
	skin_torso.name = "SkinTorso"
	# Towel wrap silhouette (visible only in "shower_wrap")
	var wrap_cyl := CylinderMesh.new()
	wrap_cyl.top_radius = 0.165
	wrap_cyl.bottom_radius = 0.185
	wrap_cyl.height = 0.64
	wrap_cyl.radial_segments = 16
	_wrap_mesh = _add_part(_hips, wrap_cyl, Vector3(0.0, 0.06, 0.0), _mat_wrap)
	_wrap_mesh.visible = false

	# Neck & Head (~1.56 m eyes, ~1.68 m crown)
	_head_pivot = Node3D.new()
	_head_pivot.name = "Head"
	_head_pivot.position = Vector3(0.0, 0.49, 0.0)
	_torso.add_child(_head_pivot)
	_add_part(_head_pivot, _cap(0.048, 0.12), Vector3(0.0, 0.04, 0.0), _mat_skin)
	var head_sph := SphereMesh.new()
	head_sph.radius = 0.102
	head_sph.height = 0.225
	head_sph.radial_segments = 14
	head_sph.rings = 8
	_add_part(_head_pivot, head_sph, Vector3(0.0, 0.155, -0.005), _mat_skin)
	# Hair cap + practical astronaut bun on back (+Z)
	var hair_sph := SphereMesh.new()
	hair_sph.radius = 0.107
	hair_sph.height = 0.20
	hair_sph.radial_segments = 14
	hair_sph.rings = 8
	_add_part(_head_pivot, hair_sph, Vector3(0.0, 0.175, 0.015), _mat_hair)
	var bun_sph := SphereMesh.new()
	bun_sph.radius = 0.055
	bun_sph.height = 0.09
	_add_part(_head_pivot, bun_sph, Vector3(0.0, 0.18, 0.115), _mat_hair)

	# Arms
	_arm_l = _build_arm(_torso, -1.0)
	_forearm_l = _arm_l.get_node("Forearm")
	_arm_r = _build_arm(_torso, 1.0)
	_forearm_r = _arm_r.get_node("Forearm")

	# Toothbrush prop in right hand (shown only during brush_teeth)
	_toothbrush = Node3D.new()
	_toothbrush.name = "Toothbrush"
	_toothbrush.position = Vector3(-0.02, -0.27, -0.04)
	_forearm_r.add_child(_toothbrush)
	var tb_handle := BoxMesh.new()
	tb_handle.size = Vector3(0.014, 0.014, 0.16)
	_add_part(_toothbrush, tb_handle, Vector3(0.0, 0.0, -0.06), _make_mat(Color(0.22, 0.64, 0.72), 0.35))
	var tb_head := BoxMesh.new()
	tb_head.size = Vector3(0.016, 0.022, 0.026)
	_add_part(_toothbrush, tb_head, Vector3(0.0, 0.01, -0.13), _make_mat(Color(0.92, 0.94, 0.96), 0.5))
	_toothbrush.visible = false

	# Legs
	_leg_l = _build_leg(_hips, -1.0)
	_shin_l = _leg_l.get_node("Shin")
	_leg_r = _build_leg(_hips, 1.0)
	_shin_r = _leg_r.get_node("Shin")

func _build_arm(parent: Node3D, side: float) -> Node3D:
	var sh := Node3D.new()
	sh.position = Vector3(side * 0.185, 0.42, 0.0)
	parent.add_child(sh)
	_add_part(sh, _cap(0.044, 0.29), Vector3(0.0, -0.13, 0.0), _mat_top)
	var fa := Node3D.new()
	fa.name = "Forearm"
	fa.position = Vector3(0.0, -0.27, 0.0)
	sh.add_child(fa)
	_add_part(fa, _cap(0.036, 0.26), Vector3(0.0, -0.12, 0.0), _mat_skin)
	var hand := SphereMesh.new()
	hand.radius = 0.036
	hand.height = 0.08
	_add_part(fa, hand, Vector3(0.0, -0.25, 0.0), _mat_skin)
	return sh

func _build_leg(parent: Node3D, side: float) -> Node3D:
	var hip := Node3D.new()
	hip.position = Vector3(side * 0.095, -0.04, 0.0)
	parent.add_child(hip)
	_add_part(hip, _cap(0.064, 0.42), Vector3(0.0, -0.20, 0.0), _mat_bottom)
	var shin := Node3D.new()
	shin.name = "Shin"
	shin.position = Vector3(0.0, -0.42, 0.0)
	hip.add_child(shin)
	_add_part(shin, _cap(0.048, 0.40), Vector3(0.0, -0.19, 0.0), _mat_bottom)
	var foot := BoxMesh.new()
	foot.size = Vector3(0.085, 0.065, 0.21)
	_add_part(shin, foot, Vector3(0.0, -0.39, -0.045), _mat_foot)
	return hip

func _process(delta: float) -> void:
	if _hips == null:
		return
	_anim_t += delta
	var k := clampf(delta * 10.0, 0.0, 1.0)

	var hips_pos := Vector3(0.0, 0.88, 0.0)
	var hips_rot := Vector3.ZERO
	var torso_rot := Vector3.ZERO
	var head_rot := Vector3.ZERO
	var arm_l_rot := Vector3(0.0, 0.0, 0.08)
	var fore_l_rot := Vector3(0.15, 0.0, 0.0)
	var arm_r_rot := Vector3(0.0, 0.0, -0.08)
	var fore_r_rot := Vector3(0.15, 0.0, 0.0)
	var leg_l_rot := Vector3.ZERO
	var shin_l_rot := Vector3.ZERO
	var leg_r_rot := Vector3.ZERO
	var shin_r_rot := Vector3.ZERO

	match _state:
		"sleep":
			var breath := sin(_anim_t * 1.4) * 0.012
			hips_pos = Vector3(0.0, 0.13 + breath, 0.0)
			hips_rot = Vector3(PI * 0.5, 0.0, 0.0)
			head_rot = Vector3(-0.08, 0.18, 0.0)
			arm_l_rot = Vector3(0.12, 0.0, 0.22)
			fore_l_rot = Vector3(0.35, 0.0, -0.18)
			arm_r_rot = Vector3(0.18, 0.0, -0.24)
			fore_r_rot = Vector3(0.45, 0.0, 0.18)
			leg_l_rot = Vector3(-0.08, 0.0, 0.05)
			shin_l_rot = Vector3(-0.14, 0.0, 0.0)
			leg_r_rot = Vector3(-0.04, 0.0, -0.05)
			shin_r_rot = Vector3(-0.08, 0.0, 0.0)
		"wake_groggy":
			var sway := sin(_anim_t * 1.6) * 0.04
			hips_pos = Vector3(0.0, 0.87, 0.0)
			torso_rot = Vector3(-0.08 + sin(_anim_t * 1.2) * 0.04, sway, 0.0)
			head_rot = Vector3(-0.14, sin(_anim_t * 1.1) * 0.14, 0.0)
			# Right hand rubs forehead/eyes; left arm stretches lightly
			arm_r_rot = Vector3(1.55 + sin(_anim_t * 3.5) * 0.08, -0.25, -0.18)
			fore_r_rot = Vector3(1.45, 0.0, 0.25)
			arm_l_rot = Vector3(0.35 + sin(_anim_t * 1.2) * 0.25, 0.0, 0.22)
			fore_l_rot = Vector3(0.45, 0.0, 0.0)
		"walk_groggy", "walk":
			var groggy := (_state == "walk_groggy")
			var speed_factor := clampf(_move_speed / (0.75 if groggy else 1.1), 0.0, 1.8)
			var freq := (4.8 if groggy else 6.4) * maxf(speed_factor, 0.25)
			var phase := _anim_t * freq
			var amp := (0.34 if groggy else 0.48) * minf(speed_factor, 1.2)
			var bob := absf(sin(phase)) * (0.025 if groggy else 0.035) * minf(speed_factor, 1.0)
			hips_pos = Vector3(0.0, 0.88 + bob, 0.0)
			torso_rot = Vector3(-0.12 if groggy else -0.04, sin(phase) * 0.06, 0.0)
			head_rot = Vector3(-0.10 if groggy else 0.0, 0.0, 0.0)
			leg_l_rot = Vector3(sin(phase) * amp, 0.0, 0.0)
			shin_l_rot = Vector3(-maxf(0.0, -cos(phase)) * amp * 1.15, 0.0, 0.0)
			leg_r_rot = Vector3(-sin(phase) * amp, 0.0, 0.0)
			shin_r_rot = Vector3(-maxf(0.0, cos(phase)) * amp * 1.15, 0.0, 0.0)
			arm_l_rot = Vector3(-sin(phase) * amp * 0.65, 0.0, 0.08)
			fore_l_rot = Vector3(0.28, 0.0, 0.0)
			arm_r_rot = Vector3(sin(phase) * amp * 0.65, 0.0, -0.08)
			fore_r_rot = Vector3(0.28, 0.0, 0.0)
		"shower":
			var scrub := sin(_anim_t * 4.5)
			hips_pos = Vector3(0.0, 0.88, 0.0)
			torso_rot = Vector3(0.04, sin(_anim_t * 1.3) * 0.08, 0.0)
			head_rot = Vector3(0.18 + sin(_anim_t * 1.8) * 0.06, 0.0, 0.0)
			arm_l_rot = Vector3(1.65 + scrub * 0.14, 0.25, 0.35)
			fore_l_rot = Vector3(1.35, 0.0, -0.20)
			arm_r_rot = Vector3(1.65 - scrub * 0.14, -0.25, -0.35)
			fore_r_rot = Vector3(1.35, 0.0, 0.20)
		"brush_teeth":
			var brush := sin(_anim_t * 11.0)
			hips_pos = Vector3(0.0, 0.88, 0.0)
			torso_rot = Vector3(-0.08, 0.0, 0.0)
			head_rot = Vector3(-0.06, brush * 0.03, 0.0)
			arm_r_rot = Vector3(1.18, -0.28 + brush * 0.07, -0.15)
			fore_r_rot = Vector3(1.52 + brush * 0.08, 0.0, 0.25)
			arm_l_rot = Vector3(0.32, 0.0, 0.10)
			fore_l_rot = Vector3(0.45, 0.0, 0.0)
		_:
			# idle
			var breath_i := sin(_anim_t * 1.8)
			hips_pos = Vector3(0.0, 0.88 + breath_i * 0.005, 0.0)
			torso_rot = Vector3(breath_i * 0.015, sin(_anim_t * 0.55) * 0.04, 0.0)
			head_rot = Vector3(0.0, sin(_anim_t * 0.45) * 0.08, 0.0)

	_hips.position = _hips.position.lerp(hips_pos, k)
	_hips.rotation = _hips.rotation.lerp(hips_rot, k)
	_torso.rotation = _torso.rotation.lerp(torso_rot, k)
	_head_pivot.rotation = _head_pivot.rotation.lerp(head_rot, k)
	_arm_l.rotation = _arm_l.rotation.lerp(arm_l_rot, k)
	_forearm_l.rotation = _forearm_l.rotation.lerp(fore_l_rot, k)
	_arm_r.rotation = _arm_r.rotation.lerp(arm_r_rot, k)
	_forearm_r.rotation = _forearm_r.rotation.lerp(fore_r_rot, k)
	_leg_l.rotation = _leg_l.rotation.lerp(leg_l_rot, k)
	_shin_l.rotation = _shin_l.rotation.lerp(shin_l_rot, k)
	_leg_r.rotation = _leg_r.rotation.lerp(leg_r_rot, k)
	_shin_r.rotation = _shin_r.rotation.lerp(shin_r_rot, k)
