class_name ArrivalShuttleController
extends Node
## Hard-sci-fi MOB-SEV-01 Pressurized Rover Arrival Shuttle (Pad 2 SHIP-05 -> Hab 2 Airlock).
## Reuses the existing `Pressurized_Rover_SEV1` node inside `MarsSurfaceInfrastructure` (0 MB extra VRAM),
## stages it at `Pad2_SEV1_Pickup` on fresh Sol 1 arrivals, drives a smooth ~18 s terrain-hugging
## pressurized shuttle ride along an obstacle-free Arcadia Planitia spline (skippable anytime with [Space]),
## disembarks the player suited at Hab 2 Airlock ramp, restores SEV-1 home, sets
## `economy.arrival_shuttle_completed = true`, and hands off seamlessly to Dr. Tessa's guided H2 orientation.

signal shuttle_staged(pickup_pos: Vector3)
signal shuttle_ride_started()
signal shuttle_ride_completed(skipped: bool)

const MarsLandscapeBuilderScript := preload("res://scripts/site/mars_landscape_builder.gd")
const MarsSurfaceInfraBuilderScript := preload("res://scripts/site/mars_surface_infra_builder.gd")
const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")

const COCKPIT_INTERIOR_GLB_PATH: String = "res://assets/vehicles/mob_sev_01_cockpit_interior.glb"
const COCKPIT_INTERIOR_NODE_NAME: String = "MOB_SEV_01_CockpitInterior"

enum ShuttleState {
	IDLE_AT_HOME,
	STAGED_AT_PAD2,
	RIDING_TO_HAB2,
	COMPLETED,
}

# ==============================================================================
# CANONICAL PAD 2 / SHUTTLE / HAB 2 COORDINATES
# ==============================================================================
const PAD2_CENTER_XZ: Vector2 = Vector2(360.0, 300.0)
const PAD2_ARRIVAL_DETECT_RADIUS: float = 90.0
const ON_FOOT_H2_FALLBACK_RADIUS: float = 14.0

const DEFAULT_RIDE_DURATION_S: float = 20.0
const ROVER_WHEEL_RADIUS_M: float = 0.50
const RIDE_RAMP_FRAC: float = 0.16 # Smooth ~3.2 s EV spool-up & ~3.2 s deceleration at Pad 2 / Hab 2

# Verified obstacle-free waypoints after Pad2_SEV1_Pickup (398.37, 282.92):
# - (360, 240): clears Pad 2 outer shadow berm (r <= 52 m; dist = 60 m)
# - (245, 215): passes South of Pad 1 SHIP-04 & 4.60 ha Solar Propellant Carpet
# - (115, 185): passes South of Sabatier ISRU Yard & Wellfield
# - (35,  85):  approaches Outpost North Avenue (Block 2 H4 excavators visible ahead-right)
# - (15,  34):  glides cleanly down the 4.5 m avenue between H5 (+12.75) & H6 (+17.25)
# - (6.0, 22.0): turns West onto North Street (clear north of Trailhead Signpost @ 4.2, 15.2)
# - (0.2, 16.4): pulls cleanly up outside Hab 2 Airlock Porch (clears signpost & ramp @ z=11.16)
const ROUTE_WAYPOINTS_XZ: Array[Vector2] = [
	Vector2(360.0, 240.0),
	Vector2(245.0, 215.0),
	Vector2(115.0, 185.0),
	Vector2(35.0, 85.0),
	Vector2(15.0, 34.0),
	Vector2(6.0, 22.0),
	Vector2(0.2, 16.4),
]

const H2_DISEMBARK_XZ: Vector2 = Vector2(0.0, 11.8)
const H2_DISEMBARK_YAW: float = 0.0 # Faces South (-Z) straight up H2 Airlock ramp
const H2_DISEMBARK_PITCH: float = 0.02

# Seated starboard passenger eye inside Pure-Blender MOB-SEV-01 pressurized cockpit interior
# (mob_sev_01_cockpit_interior.glb: +Z forward, +Y up, +X port/left; eye clearance >= 0.28 m vs near=0.05 m!)
const COCKPIT_CAM_LOCAL_POS: Vector3 = Vector3(-0.46, 2.02, 1.05)
const COCKPIT_LOOK_YAW_MAX_RAD: float = 1.4835   # +/- 85 deg wide cockpit free-look (driver console <-> side bubble window)
const COCKPIT_LOOK_PITCH_MIN_RAD: float = -0.5236 # -30 deg down at glowing MFDs, switches & chin-window front wheels
const COCKPIT_LOOK_PITCH_MAX_RAD: float = 0.5934  # +34 deg up at overhead switches, eyebrow skylight & grab handles
const COCKPIT_DEFAULT_PITCH_RAD: float = -0.055   # Natural seated horizon + backlit dashboard framing

const BOARD_PROMPT_TEXT: String = "[F] / Click: Board MOB-SEV-01 Shuttle → Hab 2 (Arcadia Outpost)"
const PAD2_RADIO_MSG: String = "Dr. Tessa (Comms): Welcome to Arcadia! Follow the amber lane out the Pad 2 berm chicane — SEV-1 is parked just past the outer baffle to shuttle you to Hab 2."

const RIDE_MILESTONES: Array[Dictionary] = [
	{
		"t_min": 0.0,
		"speaker": "Dr. Tessa (Comms)",
		"line": "Cabin sealed at 101.3 kPa — welcome aboard MOB-SEV-01. Passing Pad 1 and SHIP-04 to the north as it tops off liquid oxygen.",
	},
	{
		"t_min": 0.34,
		"speaker": "Dr. Tessa (Comms)",
		"line": "Across the northern flats sits our 4.6-hectare solar propellant carpet feeding the Sabatier ISRU yard and glacial wellfield.",
	},
	{
		"t_min": 0.68,
		"speaker": "Dr. Tessa (Comms)",
		"line": "Outpost ahead! Nadya's excavators are stripping topsoil for Hab 4 on your right. Pulling up to Hab 2 Airlock — I'll meet you inside!",
	},
]


# ==============================================================================
# LAYER-2 INTERACTABLE COLLIDER ATTACHED TO STAGED SEV-1
# ==============================================================================
class _ShuttleInteractBody extends StaticBody3D:
	var shuttle_ctrl: Node = null

	func get_prompt_text() -> String:
		return BOARD_PROMPT_TEXT

	func get_prompt() -> String:
		return BOARD_PROMPT_TEXT

	func interact() -> void:
		if shuttle_ctrl != null and is_instance_valid(shuttle_ctrl) and shuttle_ctrl.has_method("start_shuttle_ride"):
			shuttle_ctrl.call("start_shuttle_ride")

	func toggle() -> void:
		interact()


# ==============================================================================
# LIVE STATE
# ==============================================================================
var state: int = ShuttleState.IDLE_AT_HOME
var ride_duration_s: float = DEFAULT_RIDE_DURATION_S
var ride_elapsed_s: float = 0.0
var pickup_world_pos: Vector3 = Vector3(398.37, 0.34, 282.92)
var home_transform: Transform3D = Transform3D.IDENTITY
var has_home_transform: bool = false

var _site_root: Node = null
var _walk_player: Node3D = null
var _player_cam: Camera3D = null
var _rover: Node3D = null
var _wheel_nodes: Array[Node3D] = []
var _exterior_cabin_hull: Node3D = null
var _cockpit_interior: Node3D = null
var _interact_body: _ShuttleInteractBody = null
var _shuttle_cam: Camera3D = null

var _spline_pts: PackedVector3Array = PackedVector3Array()
var _spline_cum_dist: PackedFloat32Array = PackedFloat32Array()
var _spline_total_len: float = 0.0
var _last_arc_dist: float = 0.0
var _current_ride_speed_mps: float = 0.0
var _wheel_spin_rad: float = 0.0
var _look_yaw_offset: float = 0.0
var _look_pitch_offset: float = COCKPIT_DEFAULT_PITCH_RAD
var _stage_poll_accum: float = 0.0
var _last_milestone_idx: int = -1

# ==============================================================================
# SUBTLE NON-INTRUSIVE SHUTTLE / RADIO COMMS HUD
# ==============================================================================
var _hud_layer: CanvasLayer = null
var _comms_panel: PanelContainer = null
var _comms_speaker_lbl: Label = null
var _comms_body_lbl: Label = null
var _comms_meta_lbl: Label = null
var _ride_progress_bar: ProgressBar = null


func _ready() -> void:
	name = "ArrivalShuttleController"
	add_to_group("arrival_shuttle_controller")
	_build_hud()
	_build_shuttle_camera()
	call_deferred("_bind_scene_and_evaluate")


func _exit_tree() -> void:
	_set_interior_ride_view(false)
	_current_ride_speed_mps = 0.0


func _bind_scene_and_evaluate() -> void:
	_resolve_scene_refs()
	_compute_pickup_pos()
	_build_route_spline()
	evaluate_arrival_staging()


func _resolve_scene_refs() -> void:
	if _site_root == null or not is_instance_valid(_site_root):
		_site_root = get_parent()
		if _site_root == null and is_inside_tree():
			_site_root = get_tree().current_scene
	if _site_root == null:
		return

	if _walk_player == null or not is_instance_valid(_walk_player):
		_walk_player = _site_root.get_node_or_null("WalkPlayer") as Node3D
		if _walk_player == null:
			_walk_player = _site_root.find_child("WalkPlayer", true, false) as Node3D

	if _walk_player != null and (_player_cam == null or not is_instance_valid(_player_cam)):
		_player_cam = _walk_player.get_node_or_null("Pivot/Camera3D") as Camera3D

	if _rover == null or not is_instance_valid(_rover):
		var infra := _site_root.get_node_or_null("MarsSurfaceInfrastructure")
		if infra != null:
			_rover = infra.get_node_or_null("Pressurized_Rover_SEV1") as Node3D
		if _rover == null:
			_rover = _site_root.find_child("Pressurized_Rover_SEV1", true, false) as Node3D
		if _rover != null and not has_home_transform:
			home_transform = _rover.global_transform
			has_home_transform = true
			_cache_rover_wheels()


func _cache_rover_wheels() -> void:
	_wheel_nodes.clear()
	_exterior_cabin_hull = null
	if _rover == null or not is_instance_valid(_rover):
		return
	var stack: Array[Node] = [_rover]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is Node3D:
			var nm := String(cur.name).to_lower()
			if nm.begins_with("springwheel_"):
				_wheel_nodes.append(cur as Node3D)
			elif nm == "pressurized_cabin_hull":
				_exterior_cabin_hull = cur as Node3D
		for ch in cur.get_children():
			stack.append(ch)


func _ensure_cockpit_interior() -> Node3D:
	if _cockpit_interior != null and is_instance_valid(_cockpit_interior):
		return _cockpit_interior
	if _rover == null or not is_instance_valid(_rover):
		return null
	var existing := _rover.get_node_or_null(COCKPIT_INTERIOR_NODE_NAME) as Node3D
	if existing != null:
		_cockpit_interior = existing
		return _cockpit_interior
	var inst := GlbAssetCacheScript.instantiate_glb(COCKPIT_INTERIOR_GLB_PATH)
	if inst == null:
		push_warning("ArrivalShuttleController: failed to load cockpit interior GLB at %s" % COCKPIT_INTERIOR_GLB_PATH)
		return null
	inst.name = COCKPIT_INTERIOR_NODE_NAME
	inst.visible = false
	_rover.add_child(inst)
	_cockpit_interior = inst
	return _cockpit_interior


func _set_interior_ride_view(active: bool) -> void:
	if active:
		if _rover != null and is_instance_valid(_rover):
			_rover.visible = true
		if _exterior_cabin_hull == null or not is_instance_valid(_exterior_cabin_hull):
			_cache_rover_wheels()
		var interior := _ensure_cockpit_interior()
		if interior != null and is_instance_valid(interior):
			interior.visible = true
		# Hide ONLY the opaque exterior cabin shell during interior ride view so ZERO exterior hull
		# or smoked gold glass blocks the panoramic viewports, while EV_Skateboard_Chassis + front bumper
		# + headlights + all 6 spinning titanium spring-mesh wheels stay 100% VISIBLE!
		if _exterior_cabin_hull != null and is_instance_valid(_exterior_cabin_hull):
			_exterior_cabin_hull.visible = false
	else:
		if _cockpit_interior != null and is_instance_valid(_cockpit_interior):
			_cockpit_interior.visible = false
		if _exterior_cabin_hull != null and is_instance_valid(_exterior_cabin_hull):
			_exterior_cabin_hull.visible = true


func _notify_audio_manager_refresh() -> void:
	if not is_inside_tree():
		return
	var tree := get_tree()
	if tree == null:
		return
	var audio := tree.get_first_node_in_group("watney_audio")
	if audio != null and is_instance_valid(audio):
		if audio.has_method("set_shuttle_controller"):
			audio.call("set_shuttle_controller", self)
		if audio.has_method("refresh_point_sources_now"):
			audio.call("refresh_point_sources_now")


func _compute_pickup_pos() -> void:
	var h_fn := Callable(MarsLandscapeBuilderScript, "sample_terrain_height")
	var wp := MarsSurfaceInfraBuilderScript.get_pad_exit_waypoints(PAD2_CENTER_XZ, h_fn)
	var pv: Variant = wp.get("sev1_pickup", null)
	if pv is Vector3:
		pickup_world_pos = pv as Vector3
	else:
		var gy := MarsLandscapeBuilderScript.sample_terrain_height(398.37, 282.92)
		pickup_world_pos = Vector3(398.37, gy, 282.92)


func _build_route_spline() -> void:
	var ctrl_pts: Array[Vector3] = []
	ctrl_pts.append(Vector3(pickup_world_pos.x, MarsLandscapeBuilderScript.sample_terrain_height(pickup_world_pos.x, pickup_world_pos.z), pickup_world_pos.z))
	for pt2: Vector2 in ROUTE_WAYPOINTS_XZ:
		var gy := MarsLandscapeBuilderScript.sample_terrain_height(pt2.x, pt2.y)
		ctrl_pts.append(Vector3(pt2.x, gy, pt2.y))

	_spline_pts.clear()
	_spline_cum_dist.clear()
	_spline_total_len = 0.0

	var seg_count := ctrl_pts.size() - 1
	var sub_steps := 22
	var prev_p := ctrl_pts[0]
	_spline_pts.append(prev_p)
	_spline_cum_dist.append(0.0)

	for si in range(seg_count):
		var p0 := ctrl_pts[maxi(0, si - 1)]
		var p1 := ctrl_pts[si]
		var p2 := ctrl_pts[si + 1]
		var p3 := ctrl_pts[mini(ctrl_pts.size() - 1, si + 2)]
		for st in range(1, sub_steps + 1):
			var t := float(st) / float(sub_steps)
			var pos := _catmull_rom(p0, p1, p2, p3, t)
			pos.y = MarsLandscapeBuilderScript.sample_terrain_height(pos.x, pos.z)
			_spline_total_len += prev_p.distance_to(pos)
			_spline_pts.append(pos)
			_spline_cum_dist.append(_spline_total_len)
			prev_p = pos


func _catmull_rom(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, t: float) -> Vector3:
	var t2 := t * t
	var t3 := t2 * t
	return 0.5 * (
		(2.0 * p1)
		+ (-p0 + p2) * t
		+ (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
		+ (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
	)


func _sample_spline_at_dist(dist_m: float) -> Dictionary:
	if _spline_pts.size() < 2:
		return {"pos": pickup_world_pos, "dir": Vector3(-0.7, 0.0, -0.7).normalized()}
	var d := clampf(dist_m, 0.0, _spline_total_len)
	var lo := 0
	var hi := _spline_cum_dist.size() - 1
	while lo + 1 < hi:
		var mid := (lo + hi) >> 1
		if _spline_cum_dist[mid] <= d:
			lo = mid
		else:
			hi = mid
	var d0 := _spline_cum_dist[lo]
	var d1 := _spline_cum_dist[hi]
	var alpha := clampf((d - d0) / maxf(0.0001, d1 - d0), 0.0, 1.0)
	var pos := _spline_pts[lo].lerp(_spline_pts[hi], alpha)
	pos.y = MarsLandscapeBuilderScript.sample_terrain_height(pos.x, pos.z)

	# Smooth look-ahead tangent for stable rover heading around gentle corners
	var ahead_d := minf(_spline_total_len, d + 4.0)
	var behind_d := maxf(0.0, d - 2.0)
	var p_ahead := _sample_spline_pos_only(ahead_d)
	var p_behind := _sample_spline_pos_only(behind_d)
	var flat_dir := Vector3(p_ahead.x - p_behind.x, 0.0, p_ahead.z - p_behind.z)
	if flat_dir.length_squared() < 1e-6:
		flat_dir = Vector3(-0.7, 0.0, -0.7)
	return {"pos": pos, "dir": flat_dir.normalized()}


func _sample_spline_pos_only(dist_m: float) -> Vector3:
	if _spline_pts.is_empty():
		return pickup_world_pos
	var d := clampf(dist_m, 0.0, _spline_total_len)
	var lo := 0
	var hi := _spline_cum_dist.size() - 1
	while lo + 1 < hi:
		var mid := (lo + hi) >> 1
		if _spline_cum_dist[mid] <= d:
			lo = mid
		else:
			hi = mid
	var d0 := _spline_cum_dist[lo]
	var d1 := _spline_cum_dist[hi]
	var alpha := clampf((d - d0) / maxf(0.0001, d1 - d0), 0.0, 1.0)
	return _spline_pts[lo].lerp(_spline_pts[hi], alpha)


func _compute_terrain_aligned_rover_transform(pos: Vector3, forward_xz: Vector3) -> Transform3D:
	var fwd := Vector3(forward_xz.x, 0.0, forward_xz.z)
	if fwd.length_squared() < 1e-6:
		fwd = Vector3(-0.7, 0.0, -0.7)
	fwd = fwd.normalized()
	# mob_sev_01.glb convention: +Z forward cockpit, +Y up, +X port (left)
	var right_port := Vector3.UP.cross(fwd).normalized()
	var front_p := pos + fwd * 1.65
	var rear_p := pos - fwd * 1.65
	var port_p := pos + right_port * 1.28
	var stbd_p := pos - right_port * 1.28

	var y_f := MarsLandscapeBuilderScript.sample_terrain_height(front_p.x, front_p.z)
	var y_r := MarsLandscapeBuilderScript.sample_terrain_height(rear_p.x, rear_p.z)
	var y_p := MarsLandscapeBuilderScript.sample_terrain_height(port_p.x, port_p.z)
	var y_s := MarsLandscapeBuilderScript.sample_terrain_height(stbd_p.x, stbd_p.z)
	var y_c := MarsLandscapeBuilderScript.sample_terrain_height(pos.x, pos.z)

	var pitch_slope := clampf((y_f - y_r) / 3.30, -0.22, 0.22)
	var roll_slope := clampf((y_p - y_s) / 2.56, -0.18, 0.18)

	var fwd_3d := Vector3(fwd.x, pitch_slope, fwd.z).normalized()
	var port_3d := Vector3(right_port.x, roll_slope, right_port.z).normalized()
	var up_3d := fwd_3d.cross(port_3d).normalized()
	if up_3d.y < 0.0:
		up_3d = -up_3d
	port_3d = up_3d.cross(fwd_3d).normalized()

	var ground_y := maxf(y_c, (y_f + y_r + y_p + y_s) * 0.25)
	var basis := Basis(port_3d, up_3d, fwd_3d)
	return Transform3D(basis, Vector3(pos.x, ground_y, pos.z))


# ==============================================================================
# PUBLIC API: STAGING, BOARDING, STEPPING, SKIPPING
# ==============================================================================

func is_staged_at_pad2() -> bool:
	return state == ShuttleState.STAGED_AT_PAD2


func is_riding() -> bool:
	return state == ShuttleState.RIDING_TO_HAB2


func is_completed() -> bool:
	return state == ShuttleState.COMPLETED


func get_pickup_position() -> Vector3:
	return pickup_world_pos


func get_rover_node() -> Node3D:
	_resolve_scene_refs()
	return _rover


func get_cockpit_interior_node() -> Node3D:
	return _cockpit_interior


func get_exterior_cabin_hull_node() -> Node3D:
	if _exterior_cabin_hull == null or not is_instance_valid(_exterior_cabin_hull):
		_resolve_scene_refs()
		if _exterior_cabin_hull == null:
			_cache_rover_wheels()
	return _exterior_cabin_hull


func get_shuttle_camera() -> Camera3D:
	return _shuttle_cam


func get_ride_speed_mps() -> float:
	return _current_ride_speed_mps if state == ShuttleState.RIDING_TO_HAB2 else 0.0


func get_interact_node() -> StaticBody3D:
	return _interact_body


func get_route_points() -> PackedVector3Array:
	if _spline_pts.is_empty():
		_compute_pickup_pos()
		_build_route_spline()
	return _spline_pts


func evaluate_arrival_staging() -> bool:
	## Evaluate whether SEV-1 should be staged at Pad2_SEV1_Pickup for a fresh Sol 1 arrival,
	## or remain/return untouched at its outpost home bay (save loaded or H2 Lab spawn).
	_resolve_scene_refs()
	if _rover == null or _walk_player == null:
		return false
	if state == ShuttleState.RIDING_TO_HAB2:
		return false

	var econ := _resolve_martian_economy()
	var shuttle_done := false
	if econ != null and "arrival_shuttle_completed" in econ:
		shuttle_done = bool(econ.get("arrival_shuttle_completed"))

	if shuttle_done:
		if state == ShuttleState.STAGED_AT_PAD2:
			_restore_rover_home()
		_detach_interactable()
		state = ShuttleState.COMPLETED
		_refresh_hud()
		return false

	var ppos := _walk_player.global_position
	var dist_pad2 := Vector2(ppos.x - PAD2_CENTER_XZ.x, ppos.z - PAD2_CENTER_XZ.y).length()
	if dist_pad2 < PAD2_ARRIVAL_DETECT_RADIUS:
		if state != ShuttleState.STAGED_AT_PAD2:
			_stage_rover_at_pad2()
		return true

	# Not near Pad 2 (e.g., H2 Lab startup in headless tests or F6): keep SEV-1 untouched at home
	if state == ShuttleState.STAGED_AT_PAD2:
		# Check if player hiked all the way to H2 on foot!
		_check_on_foot_h2_arrival()
		return state == ShuttleState.STAGED_AT_PAD2
	_detach_interactable()
	if has_home_transform and _rover.global_transform.origin.distance_to(home_transform.origin) > 0.05:
		_restore_rover_home()
	state = ShuttleState.IDLE_AT_HOME
	_refresh_hud()
	return false


func _stage_rover_at_pad2() -> void:
	_resolve_scene_refs()
	if _rover == null:
		return
	if _spline_pts.is_empty():
		_compute_pickup_pos()
		_build_route_spline()
	var start_sample := _sample_spline_at_dist(0.0)
	_rover.visible = true
	_rover.global_transform = _compute_terrain_aligned_rover_transform(start_sample["pos"] as Vector3, start_sample["dir"] as Vector3)
	if _rover.has_method("reset_physics_interpolation"):
		_rover.reset_physics_interpolation()
	_ensure_interactable()
	state = ShuttleState.STAGED_AT_PAD2
	_refresh_hud()
	shuttle_staged.emit(pickup_world_pos)


func _ensure_interactable() -> void:
	if _rover == null or not is_instance_valid(_rover):
		return
	if _interact_body != null and is_instance_valid(_interact_body):
		_interact_body.collision_layer = 2
		return
	var body := _ShuttleInteractBody.new()
	body.name = "ArrivalShuttleInteract"
	body.shuttle_ctrl = self
	body.collision_layer = 2
	body.collision_mask = 0
	# Place body origin near cabin roof so floating hover pill projects cleanly above SEV-1,
	# while BoxShape3D wraps the full 3.40 x 3.10 x 5.55 m hull for effortless boarding from any side!
	body.position = Vector3(0.0, 2.45, 0.02)
	var cs := CollisionShape3D.new()
	var bx := BoxShape3D.new()
	bx.size = Vector3(3.40, 3.10, 5.55)
	cs.shape = bx
	cs.position = Vector3(0.0, -0.90, 0.0)
	body.add_child(cs)
	_rover.add_child(body)
	_interact_body = body


func _detach_interactable() -> void:
	if _interact_body != null and is_instance_valid(_interact_body):
		var par := _interact_body.get_parent()
		if par != null:
			par.remove_child(_interact_body)
		_interact_body.queue_free()
	_interact_body = null


func _restore_rover_home() -> void:
	_set_interior_ride_view(false)
	_current_ride_speed_mps = 0.0
	if _rover != null and is_instance_valid(_rover) and has_home_transform:
		_rover.global_transform = home_transform
		if _rover.has_method("reset_physics_interpolation"):
			_rover.reset_physics_interpolation()


func start_shuttle_ride() -> bool:
	_resolve_scene_refs()
	if _rover == null or _walk_player == null:
		return false
	if state == ShuttleState.RIDING_TO_HAB2:
		return false
	if _spline_pts.is_empty():
		_compute_pickup_pos()
		_build_route_spline()

	_detach_interactable()
	state = ShuttleState.RIDING_TO_HAB2
	ride_elapsed_s = 0.0
	_last_arc_dist = 0.0
	_current_ride_speed_mps = 0.0
	_wheel_spin_rad = 0.0
	_look_yaw_offset = 0.0
	_look_pitch_offset = COCKPIT_DEFAULT_PITCH_RAD
	_last_milestone_idx = -1

	# Mount pressurized cockpit interior & temporarily hide opaque exterior cabin shell
	_set_interior_ride_view(true)

	# Lock player movement & pause PLSS drain cleanly (pressurized cabin)
	if _walk_player.has_method("set_shuttle_ride_active"):
		_walk_player.call("set_shuttle_ride_active", true)

	# Snap rover cleanly to spline start & activate seated cockpit passenger camera
	_apply_ride_pose(0.0)
	if _shuttle_cam != null:
		_shuttle_cam.current = true
	_notify_audio_manager_refresh()
	_refresh_hud()
	shuttle_ride_started.emit()
	return true


func skip_shuttle_ride() -> void:
	if state != ShuttleState.RIDING_TO_HAB2 and state != ShuttleState.STAGED_AT_PAD2:
		return
	_complete_shuttle_ride(true)


func apply_look_delta(delta_xy: Vector2) -> void:
	if state != ShuttleState.RIDING_TO_HAB2:
		return
	_look_yaw_offset = clampf(_look_yaw_offset - delta_xy.x, -COCKPIT_LOOK_YAW_MAX_RAD, COCKPIT_LOOK_YAW_MAX_RAD)
	_look_pitch_offset = clampf(_look_pitch_offset - delta_xy.y, COCKPIT_LOOK_PITCH_MIN_RAD, COCKPIT_LOOK_PITCH_MAX_RAD)
	_sync_shuttle_camera()


func step_ride(delta: float) -> void:
	## Deterministic ride step callable from _process() and headless unit tests.
	if state != ShuttleState.RIDING_TO_HAB2 or delta <= 0.0:
		return
	ride_elapsed_s += delta
	var raw_t := clampf(ride_elapsed_s / maxf(0.1, ride_duration_s), 0.0, 1.0)
	_apply_ride_pose(raw_t)
	_refresh_hud()
	if raw_t >= 1.0:
		_complete_shuttle_ride(false)


func _ease_trapezoid_pos_and_deriv(t: float) -> Vector2:
	## C1-continuous sinusoidal acceleration/deceleration + steady scenic cruise velocity curve.
	## Returns Vector2(normalized_distance_u in [0,1], normalized_velocity_du_dt >= 0).
	var tc := clampf(t, 0.0, 1.0)
	var r := RIDE_RAMP_FRAC
	var area := 1.0 - r # Integral of velocity envelope v(t) over [0, 1]
	var inv_area := 1.0 / maxf(0.05, area)
	if tc < r:
		var ang := (PI * tc) / r
		var dist := 0.5 * tc - (r / (2.0 * PI)) * sin(ang)
		var vel := 0.5 * (1.0 - cos(ang))
		return Vector2(dist * inv_area, vel * inv_area)
	if tc <= 1.0 - r:
		var dist := 0.5 * r + (tc - r)
		return Vector2(dist * inv_area, inv_area)
	var u := 1.0 - tc
	var ang_d := (PI * u) / r
	var rem_dist := 0.5 * u - (r / (2.0 * PI)) * sin(ang_d)
	var vel_d := 0.5 * (1.0 - cos(ang_d))
	return Vector2(1.0 - rem_dist * inv_area, vel_d * inv_area)


func _apply_ride_pose(raw_t: float) -> void:
	if _rover == null or not is_instance_valid(_rover):
		return
	var curve := _ease_trapezoid_pos_and_deriv(raw_t)
	var eased_t := curve.x
	var du_dt := curve.y
	var arc_d := eased_t * _spline_total_len
	var delta_d := maxf(0.0, arc_d - _last_arc_dist)
	_last_arc_dist = arc_d
	_current_ride_speed_mps = du_dt * (_spline_total_len / maxf(0.1, ride_duration_s))

	var sample := _sample_spline_at_dist(arc_d)
	var r_xf := _compute_terrain_aligned_rover_transform(sample["pos"] as Vector3, sample["dir"] as Vector3)
	_rover.global_transform = r_xf
	if _rover.has_method("reset_physics_interpolation"):
		_rover.reset_physics_interpolation()

	# Spin titanium spring-mesh wheels proportionally to distance rolled
	if delta_d > 0.0 and not _wheel_nodes.is_empty():
		_wheel_spin_rad += delta_d / ROVER_WHEEL_RADIUS_M
		for wn: Node3D in _wheel_nodes:
			if wn != null and is_instance_valid(wn):
				wn.rotation.x = _wheel_spin_rad

	# Carry WalkPlayer smoothly inside pressurized cabin so terrain streaming & audio track SEV-1
	if _walk_player != null and is_instance_valid(_walk_player):
		_walk_player.global_position = r_xf.origin + Vector3(0.0, 1.10, 0.0)
		if "velocity" in _walk_player:
			_walk_player.set("velocity", Vector3.ZERO)
		if _walk_player.has_method("reset_physics_interpolation"):
			_walk_player.reset_physics_interpolation()

	_sync_shuttle_camera()


func _sync_shuttle_camera() -> void:
	if _shuttle_cam == null or _rover == null or not is_instance_valid(_rover):
		return
	var r_xf := _rover.global_transform
	# Subtle terrain-synced 6WD rocker-suspension micro-bounce (comfortable, zero motion sickness)
	var speed_t := clampf(_current_ride_speed_mps / 10.0, 0.0, 1.0)
	var bounce_y := (sin(_last_arc_dist * 0.95) * 0.008 + sin(_last_arc_dist * 2.15 + 1.1) * 0.004) * speed_t
	var bounce_pitch := sin(_last_arc_dist * 0.72 + 0.4) * 0.0045 * speed_t
	var bounce_roll := sin(_last_arc_dist * 1.18 + 2.0) * 0.0065 * speed_t

	var cam_local := COCKPIT_CAM_LOCAL_POS + Vector3(0.0, bounce_y, 0.0)
	var cam_pos := r_xf * cam_local
	# Rover +Z is forward; Godot Camera3D looks along -Z, so rotate basis by PI around local Y
	var base_basis := r_xf.basis * Basis(Vector3.UP, PI)
	var look_basis := (
		base_basis
		* Basis(Vector3.UP, _look_yaw_offset)
		* Basis(Vector3.RIGHT, _look_pitch_offset + bounce_pitch)
		* Basis(Vector3.FORWARD, bounce_roll)
	)
	_shuttle_cam.global_transform = Transform3D(look_basis.orthonormalized(), cam_pos)


func _complete_shuttle_ride(skipped: bool) -> void:
	_resolve_scene_refs()
	state = ShuttleState.COMPLETED
	_current_ride_speed_mps = 0.0
	_detach_interactable()
	_set_interior_ride_view(false)

	# Restore player camera & movement lock cleanly
	if _shuttle_cam != null:
		_shuttle_cam.current = false
	if _walk_player != null and is_instance_valid(_walk_player):
		if _walk_player.has_method("set_shuttle_ride_active"):
			_walk_player.call("set_shuttle_ride_active", false)

	# Return Pressurized_Rover_SEV1 cleanly to its original home parking spot
	_restore_rover_home()

	# Place WalkPlayer cleanly on solid ground outside Hab 2 Airlock ramp facing South (0.0)
	# suited with full 100% PLSS!
	if _walk_player != null and is_instance_valid(_walk_player):
		var gy := MarsLandscapeBuilderScript.sample_terrain_height(H2_DISEMBARK_XZ.x, H2_DISEMBARK_XZ.y)
		var disembark_pos := Vector3(H2_DISEMBARK_XZ.x, gy + 0.04, H2_DISEMBARK_XZ.y)
		if _walk_player.has_method("deserialize_player_state"):
			_walk_player.call("deserialize_player_state", {
				"pos": [disembark_pos.x, disembark_pos.y, disembark_pos.z],
				"yaw": H2_DISEMBARK_YAW,
				"pitch": H2_DISEMBARK_PITCH,
				"crouching": false,
				"skip_eva_sync": true,
				"skip_shuttle_sync": true,
			})
		else:
			_walk_player.global_position = disembark_pos
			if "velocity" in _walk_player:
				_walk_player.set("velocity", Vector3.ZERO)
		if _player_cam != null and is_instance_valid(_player_cam):
			_player_cam.current = true
		if _walk_player.has_method("get_eva_suit_controller"):
			var eva: Variant = _walk_player.call("get_eva_suit_controller")
			if eva is Object and is_instance_valid(eva):
				if (eva as Object).has_method("don_suit"):
					(eva as Object).call("don_suit", true)
				if (eva as Object).has_method("reset_position_tracking"):
					(eva as Object).call("reset_position_tracking", disembark_pos)
		if _walk_player.has_method("show_toast"):
			_walk_player.call("show_toast", "Arrived at Hab 2 Airlock · Cycle exterior keypad [Click/F], then [G] at PLSS Dock")

	_mark_shuttle_completed_and_handoff()
	_notify_audio_manager_refresh()
	_refresh_hud()
	shuttle_ride_completed.emit(skipped)


func _mark_shuttle_completed_and_handoff() -> void:
	var econ := _resolve_martian_economy()
	var orient_done := false
	if econ != null:
		if "arrival_shuttle_completed" in econ:
			econ.set("arrival_shuttle_completed", true)
		if "arrival_orientation_completed" in econ:
			orient_done = bool(econ.get("arrival_orientation_completed"))
		if econ.has_signal("economy_changed"):
			econ.emit_signal("economy_changed")

	if not orient_done:
		var routines := _resolve_crew_routines()
		if routines != null and routines.has_method("start_h2_arrival_orientation"):
			var already_active := routines.has_method("is_h2_orientation_active") and bool(routines.call("is_h2_orientation_active"))
			if not already_active:
				routines.call("start_h2_arrival_orientation", "tessa")


func _check_on_foot_h2_arrival() -> void:
	if state != ShuttleState.STAGED_AT_PAD2 or _walk_player == null or not is_instance_valid(_walk_player):
		return
	var ppos := _walk_player.global_position
	var dist_h2 := Vector2(ppos.x, ppos.z).length()
	if dist_h2 >= ON_FOOT_H2_FALLBACK_RADIUS:
		return

	var indoors_h2 := false
	if _walk_player.has_method("get_eva_suit_controller"):
		var eva: Variant = _walk_player.call("get_eva_suit_controller")
		if eva is Object and is_instance_valid(eva):
			if (eva as Object).has_method("is_inside_pressurized_space") and bool((eva as Object).call("is_inside_pressurized_space")):
				if String((eva as Object).get("current_hab_id")) == "H2_PLAYER":
					indoors_h2 = true
	if not indoors_h2:
		if absf(ppos.x) <= 11.20 and ppos.z >= -5.30 and ppos.z <= 8.45 and ppos.y >= -3.10 and ppos.y <= 2.55:
			indoors_h2 = true

	if indoors_h2:
		state = ShuttleState.COMPLETED
		_detach_interactable()
		_restore_rover_home()
		_mark_shuttle_completed_and_handoff()
		_refresh_hud()
		shuttle_ride_completed.emit(false)


# ==============================================================================
# LIVE UPDATE LOOP
# ==============================================================================

func _process(delta: float) -> void:
	if state == ShuttleState.RIDING_TO_HAB2:
		if not _is_menu_blocking():
			step_ride(delta)
		else:
			_refresh_hud()
		return

	_stage_poll_accum += delta
	if _stage_poll_accum >= 0.25:
		_stage_poll_accum = 0.0
		if state == ShuttleState.STAGED_AT_PAD2:
			_check_on_foot_h2_arrival()
			if state == ShuttleState.STAGED_AT_PAD2:
				_refresh_hud()
		elif state == ShuttleState.IDLE_AT_HOME:
			evaluate_arrival_staging()


# ==============================================================================
# SCENE & ECONOMY LOOKUP HELPERS (DUCK-TYPED, ZERO HARD COUPLING)
# ==============================================================================

func _is_menu_blocking() -> bool:
	if _site_root != null and is_instance_valid(_site_root):
		var mc := _site_root.get_node_or_null("MainMenuController")
		if mc != null and is_instance_valid(mc) and mc.has_method("is_menu_or_pause_open"):
			if bool(mc.call("is_menu_or_pause_open")):
				return true
	if _walk_player != null and is_instance_valid(_walk_player) and _walk_player.has_method("_is_modal_open"):
		if bool(_walk_player.call("_is_modal_open")):
			return true
	return false


func _resolve_martian_economy() -> Object:
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null or tree.root == null:
		return null
	for grp in tree.get_nodes_in_group("martian_economy"):
		if grp != null and is_instance_valid(grp) and not grp.is_queued_for_deletion():
			return grp
	var econ_node := tree.root.find_child("MartianEconomy", true, false)
	if econ_node != null and is_instance_valid(econ_node) and not econ_node.is_queued_for_deletion():
		return econ_node
	var hydro_mgr := tree.root.find_child("HydroLabManager", true, false)
	if hydro_mgr != null and "sim" in hydro_mgr:
		var sim_v: Variant = hydro_mgr.get("sim")
		if sim_v is Object and "economy" in (sim_v as Object):
			var econ_v: Variant = (sim_v as Object).get("economy")
			if econ_v is Object:
				return econ_v as Object
	return null


func _resolve_crew_routines() -> Node:
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null:
		return null
	return tree.get_first_node_in_group("hab1_crew_routines")


# ==============================================================================
# SHUTTLE CAMERA & CLEAN DIEGETIC RADIO / RIDE HUD
# ==============================================================================

func _build_shuttle_camera() -> void:
	_shuttle_cam = Camera3D.new()
	_shuttle_cam.name = "ShuttlePanoramicCamera"
	_shuttle_cam.top_level = true
	_shuttle_cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_shuttle_cam.fov = 72.0
	_shuttle_cam.near = 0.05
	_shuttle_cam.far = 12000.0
	_shuttle_cam.current = false
	add_child(_shuttle_cam)


func _build_hud() -> void:
	_hud_layer = CanvasLayer.new()
	_hud_layer.name = "ArrivalShuttleHUD"
	_hud_layer.layer = 6
	add_child(_hud_layer)

	# Non-intrusive bottom-center NASA comms / shuttle telemetry bar
	_comms_panel = PanelContainer.new()
	_comms_panel.name = "ShuttleCommsPanel"
	_comms_panel.anchor_left = 0.5
	_comms_panel.anchor_right = 0.5
	_comms_panel.anchor_top = 1.0
	_comms_panel.anchor_bottom = 1.0
	_comms_panel.offset_left = -360
	_comms_panel.offset_right = 360
	_comms_panel.offset_top = -172
	_comms_panel.offset_bottom = -96
	_comms_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_comms_panel.visible = false

	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.052, 0.068, 0.094, 0.86)
	sb.border_color = Color(0.84, 0.56, 0.28, 0.78)
	sb.set_border_width_all(1)
	sb.border_width_left = 3
	sb.set_corner_radius_all(7)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	_comms_panel.add_theme_stylebox_override("panel", sb)
	_hud_layer.add_child(_comms_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 4)
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_comms_panel.add_child(vbox)

	var hdr := HBoxContainer.new()
	hdr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(hdr)

	_comms_speaker_lbl = Label.new()
	_comms_speaker_lbl.text = "COMMS · PAD 2 ARRIVAL"
	_comms_speaker_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_comms_speaker_lbl.add_theme_font_size_override("font_size", 11)
	_comms_speaker_lbl.add_theme_color_override("font_color", Color(0.96, 0.74, 0.44))
	_comms_speaker_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hdr.add_child(_comms_speaker_lbl)

	_comms_meta_lbl = Label.new()
	_comms_meta_lbl.text = "SEV-1 SHUTTLE · 45 m"
	_comms_meta_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_comms_meta_lbl.add_theme_font_size_override("font_size", 11)
	_comms_meta_lbl.add_theme_color_override("font_color", Color(0.54, 0.90, 0.96))
	_comms_meta_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hdr.add_child(_comms_meta_lbl)

	_comms_body_lbl = Label.new()
	_comms_body_lbl.text = PAD2_RADIO_MSG
	_comms_body_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_comms_body_lbl.add_theme_font_size_override("font_size", 12)
	_comms_body_lbl.add_theme_color_override("font_color", Color(0.95, 0.94, 0.91))
	_comms_body_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_comms_body_lbl)

	_ride_progress_bar = ProgressBar.new()
	_ride_progress_bar.min_value = 0.0
	_ride_progress_bar.max_value = 100.0
	_ride_progress_bar.value = 0.0
	_ride_progress_bar.show_percentage = false
	_ride_progress_bar.custom_minimum_size = Vector2(0, 4)
	_ride_progress_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ride_progress_bar.visible = false
	var pbg := StyleBoxFlat.new()
	pbg.bg_color = Color(0.12, 0.16, 0.21, 0.95)
	pbg.set_corner_radius_all(2)
	var pfill := StyleBoxFlat.new()
	pfill.bg_color = Color(0.42, 0.84, 0.94, 0.96)
	pfill.set_corner_radius_all(2)
	_ride_progress_bar.add_theme_stylebox_override("background", pbg)
	_ride_progress_bar.add_theme_stylebox_override("fill", pfill)
	vbox.add_child(_ride_progress_bar)


func _refresh_hud() -> void:
	if _comms_panel == null:
		return
	if _is_menu_blocking():
		_comms_panel.visible = false
		return

	if state == ShuttleState.STAGED_AT_PAD2:
		if _walk_player == null or not is_instance_valid(_walk_player):
			_comms_panel.visible = false
			return
		var dist_to_rover := Vector2(
			_walk_player.global_position.x - pickup_world_pos.x,
			_walk_player.global_position.z - pickup_world_pos.z
		).length()
		# Show subtle radio cue & live distance while player is in the Starport/Pad 2 area
		var show_pad_comms := dist_to_rover <= 140.0
		_comms_panel.visible = show_pad_comms
		if show_pad_comms:
			_comms_speaker_lbl.text = "MOB-SEV-01 ARRIVAL SHUTTLE  ·  PAD 2 CHICANE"
			if dist_to_rover <= 10.0:
				_comms_meta_lbl.text = "SEV-1 SHUTTLE · %d m  ·  [F] / Click to Board" % int(round(dist_to_rover))
			else:
				_comms_meta_lbl.text = "SEV-1 SHUTTLE · %d m" % int(round(dist_to_rover))
			_comms_body_lbl.text = PAD2_RADIO_MSG
			_ride_progress_bar.visible = false
	elif state == ShuttleState.RIDING_TO_HAB2:
		_comms_panel.visible = true
		var frac := clampf(ride_elapsed_s / maxf(0.1, ride_duration_s), 0.0, 1.0)
		var active_idx := 0
		for mi in range(RIDE_MILESTONES.size()):
			if frac >= float(RIDE_MILESTONES[mi]["t_min"]):
				active_idx = mi
		_last_milestone_idx = active_idx
		var m_def: Dictionary = RIDE_MILESTONES[active_idx]
		var rem_m := int(round(maxf(0.0, _spline_total_len - _last_arc_dist)))
		_comms_speaker_lbl.text = "MOB-SEV-01 PRESSURIZED SHUTTLE (101.3 kPa)  ·  HAB 2 IN %d m" % rem_m
		_comms_meta_lbl.text = "[Space] Skip Ride"
		_comms_body_lbl.text = "%s: %s" % [String(m_def["speaker"]), String(m_def["line"])]
		_ride_progress_bar.visible = true
		_ride_progress_bar.value = frac * 100.0
	else:
		_comms_panel.visible = false
		_ride_progress_bar.visible = false
