extends Node3D
## Reusable real-time planar reflection mirror using an off-axis frustum SubViewport.
## Local +Z faces outward from the mirror glass into the room; +X is right, +Y is up.
## Engineered for 144 Hz Forward+ Vulkan:
##  - Zero positional shadow atlas, zero MSAA/TAA/SSAA, stripped lightweight interior Environment
##    (no SSAO/SSIL/SDFGI/SSR/Glow/Fog/MarsSkyShader).
##  - Strict room/floor-band, frustum, and wall/door LOS gating + global single-active-mirror lock.
##  - On-demand SubViewport.UPDATE_ONCE (never UPDATE_ALWAYS), capped at 30 Hz while moving and
##    4 Hz idle refresh when stationary (<2 mm & <0.15 deg).
##  - Clamped oblique frustum math guarantees finite, safe near/far/offset bounds at any distance.

const MIRROR_SHADER := preload("res://shaders/planar_mirror.gdshader")

const MAX_RESOLUTION_HEIGHT: int = 256
const MIN_RESOLUTION_HEIGHT: int = 128
const MAX_ALLOWED_ACTIVE_DIST: float = 3.5
const MAX_ALLOWED_CLIP_FAR: float = 4.5
const MIN_NEAR_PLANE: float = 0.08
const MAX_OBLIQUE_TAN: float = 2.2 # ~65.5 deg max grazing angle prevents runaway frustum width
const RENDER_MIN_INTERVAL_S: float = 1.0 / 30.0 # Hard 30 Hz cap while moving
const IDLE_REFRESH_INTERVAL_S: float = 0.25 # 4 Hz refresh when stationary
const CAM_MOVE_EPS_SQ: float = 0.002 * 0.002 # 2 mm position deadzone
const CAM_ROT_COS_THRESH: float = 0.99999657 # cos(0.15 deg) rotation deadzone

@export var mirror_size: Vector2 = Vector2(0.92, 0.72)
@export var resolution_height: int = 256
@export var max_active_distance: float = 3.2
@export var max_vertical_offset: float = 1.85
@export var max_lateral_offset: float = 2.4
@export var clip_far: float = 4.5

static var _shared_mirror_env: Environment = null
static var _instances: Array = []
static var _arbitration_frame: int = -1
static var _active_mirror_winner: Node3D = null

var _sub_vp: SubViewport = null
var _mirror_cam: Camera3D = null
var _glass_mesh: MeshInstance3D = null
var _shader_mat: ShaderMaterial = null
var _vis_notifier: VisibleOnScreenNotifier3D = null
var _los_query: PhysicsRayQueryParameters3D = null
var _los_accum: float = 0.0
var _los_clear: bool = false
var _is_active: bool = false
var _headless_mode: bool = false

var _render_accum: float = 0.0
var _idle_accum: float = 0.0
var _has_rendered_once: bool = false
var _last_render_cam_pos: Vector3 = Vector3(INF, INF, INF)
var _last_render_cam_fwd: Vector3 = Vector3.ZERO
var _render_trigger_count: int = 0


static func _get_shared_mirror_env() -> Environment:
	if _shared_mirror_env != null:
		return _shared_mirror_env
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.065, 0.075)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.76, 0.72, 0.68)
	env.ambient_light_energy = 0.22
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.sdfgi_enabled = false
	env.ssao_enabled = false
	env.ssil_enabled = false
	env.ssr_enabled = false
	env.glow_enabled = false
	env.fog_enabled = false
	env.volumetric_fog_enabled = false
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.08
	_shared_mirror_env = env
	return _shared_mirror_env


static func get_active_mirror_winner() -> Node3D:
	if _active_mirror_winner != null and is_instance_valid(_active_mirror_winner):
		return _active_mirror_winner
	return null


func setup(size_wh: Vector2, res_h: int = 256, active_dist: float = 3.2) -> void:
	mirror_size = Vector2(maxf(0.1, size_wh.x), maxf(0.1, size_wh.y))
	resolution_height = clampi(res_h, MIN_RESOLUTION_HEIGHT, MAX_RESOLUTION_HEIGHT)
	max_active_distance = clampf(active_dist, 1.0, MAX_ALLOWED_ACTIVE_DIST)
	clip_far = clampf(clip_far, 2.0, MAX_ALLOWED_CLIP_FAR)
	if is_inside_tree():
		_rebuild()


func _enter_tree() -> void:
	if not _instances.has(self):
		_instances.append(self)


func _exit_tree() -> void:
	_instances.erase(self)
	if _active_mirror_winner == self:
		_active_mirror_winner = null


func _ready() -> void:
	_headless_mode = DisplayServer.get_name() == "headless"
	_rebuild()


func _rebuild() -> void:
	if _sub_vp != null:
		return
	resolution_height = clampi(resolution_height, MIN_RESOLUTION_HEIGHT, MAX_RESOLUTION_HEIGHT)
	max_active_distance = clampf(max_active_distance, 1.0, MAX_ALLOWED_ACTIVE_DIST)
	clip_far = clampf(clip_far, 2.0, MAX_ALLOWED_CLIP_FAR)

	var aspect := mirror_size.x / maxf(0.05, mirror_size.y)
	var vp_h := resolution_height
	var vp_w := clampi(int(round(float(vp_h) * aspect)), MIN_RESOLUTION_HEIGHT, 512)

	_sub_vp = SubViewport.new()
	_sub_vp.name = "MirrorViewport"
	_sub_vp.size = Vector2i(vp_w, vp_h)
	_sub_vp.transparent_bg = false
	_sub_vp.own_world_3d = false
	_sub_vp.handle_input_locally = false
	_sub_vp.gui_disable_input = true
	_sub_vp.audio_listener_enable_2d = false
	_sub_vp.audio_listener_enable_3d = false
	# Zero shadow atlas, zero AA, zero occlusion pass, bilinear scaling for minimal Forward+ GPU cost
	_sub_vp.positional_shadow_atlas_size = 0
	_sub_vp.positional_shadow_atlas_quad_0 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
	_sub_vp.positional_shadow_atlas_quad_1 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
	_sub_vp.positional_shadow_atlas_quad_2 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
	_sub_vp.positional_shadow_atlas_quad_3 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_DISABLED
	_sub_vp.msaa_3d = Viewport.MSAA_DISABLED
	_sub_vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	_sub_vp.use_taa = false
	_sub_vp.use_debanding = false
	_sub_vp.use_occlusion_culling = false
	_sub_vp.anisotropic_filtering_level = Viewport.ANISOTROPY_DISABLED
	_sub_vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	_sub_vp.mesh_lod_threshold = 4.0
	_sub_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_sub_vp)

	_mirror_cam = Camera3D.new()
	_mirror_cam.name = "MirrorCamera"
	_mirror_cam.keep_aspect = Camera3D.KEEP_HEIGHT
	_mirror_cam.environment = _get_shared_mirror_env()
	_mirror_cam.near = MIN_NEAR_PLANE
	_mirror_cam.far = clip_far
	_mirror_cam.current = true
	_sub_vp.add_child(_mirror_cam)

	_shader_mat = ShaderMaterial.new()
	_shader_mat.shader = MIRROR_SHADER
	_shader_mat.set_shader_parameter("reflection_tex", _sub_vp.get_texture())

	var qm := QuadMesh.new()
	qm.size = mirror_size
	_glass_mesh = MeshInstance3D.new()
	_glass_mesh.name = "MirrorGlass"
	_glass_mesh.mesh = qm
	_glass_mesh.material_override = _shader_mat
	_glass_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_glass_mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(_glass_mesh)

	_vis_notifier = VisibleOnScreenNotifier3D.new()
	_vis_notifier.name = "MirrorVisNotifier"
	var half_w := mirror_size.x * 0.5 + 0.18
	var half_h := mirror_size.y * 0.5 + 0.18
	_vis_notifier.aabb = AABB(Vector3(-half_w, -half_h, -0.05), Vector3(half_w * 2.0, half_h * 2.0, 0.25))
	add_child(_vis_notifier)

	_los_query = PhysicsRayQueryParameters3D.new()
	_los_query.collision_mask = 1


func compute_safe_frustum(cam_pos: Vector3) -> Dictionary:
	## Computes clamped, strictly finite off-axis reflection camera transform & frustum parameters.
	## Safe even when camera is <0.02 m from or touching the mirror plane (zero NaN, near >= 0.08).
	var m_pos := global_position
	var m_basis := global_transform.basis.orthonormalized()
	var m_right := m_basis.x
	var m_up := m_basis.y
	var m_normal := m_basis.z # points outward into the room

	var to_cam := cam_pos - m_pos
	var raw_dist := to_cam.dot(m_normal)
	var safe_dist := maxf(raw_dist, MIN_NEAR_PLANE)

	var ref_pos := cam_pos - m_normal * (2.0 * safe_dist)
	var cam_x := -m_right
	var cam_y := m_up
	var cam_z := -m_normal
	var cam_xform := Transform3D(Basis(cam_x, cam_y, cam_z), ref_pos)

	var rel := m_pos - ref_pos
	var off_x := rel.dot(cam_x)
	var off_y := rel.dot(cam_y)

	var max_far := clampf(clip_far, 2.0, MAX_ALLOWED_CLIP_FAR)
	var near_d := clampf(safe_dist + 0.015, MIN_NEAR_PLANE, maxf(MIN_NEAR_PLANE + 0.1, max_far - 0.5))
	var far_d := maxf(near_d + 1.0, max_far)
	var scale_k := clampf(near_d / safe_dist, 0.5, 2.0)

	var f_size := clampf(mirror_size.y * scale_k, 0.05, 4.0)
	var max_off := near_d * MAX_OBLIQUE_TAN
	var f_offset := Vector2(
		clampf(off_x * scale_k, -max_off, max_off),
		clampf(off_y * scale_k, -max_off, max_off)
	)
	return {
		"transform": cam_xform,
		"size": f_size,
		"offset": f_offset,
		"near": near_d,
		"far": far_d,
		"dist_plane": raw_dist,
	}


func _passes_cheap_gate(main_cam: Camera3D) -> float:
	## Returns squared distance if mirror passes frustum/floor/room/facing gates, or -1.0 if rejected.
	if not is_inside_tree() or not is_visible_in_tree():
		return -1.0
	if not _headless_mode and _vis_notifier != null and not _vis_notifier.is_on_screen():
		return -1.0

	var m_pos := global_position
	var cam_pos := main_cam.global_position
	var to_cam := cam_pos - m_pos

	if absf(to_cam.y) > max_vertical_offset:
		return -1.0

	var max_d := clampf(max_active_distance, 1.0, MAX_ALLOWED_ACTIVE_DIST)
	var dist_sq := to_cam.length_squared()
	if dist_sq > max_d * max_d:
		return -1.0

	var m_basis := global_transform.basis.orthonormalized()
	var m_right := m_basis.x
	var m_normal := m_basis.z

	var dist_plane := to_cam.dot(m_normal)
	if dist_plane <= 0.01 or absf(to_cam.dot(m_right)) > max_lateral_offset:
		return -1.0

	var cam_fwd := -main_cam.global_transform.basis.z
	if cam_fwd.dot(-to_cam) < 0.0:
		return -1.0

	return dist_sq


func _check_los(main_cam: Camera3D, delta: float) -> bool:
	_los_accum += delta
	if not _is_active or _los_accum >= 0.10:
		_los_accum = 0.0
		var world := get_world_3d()
		if world != null and world.direct_space_state != null:
			var m_normal := global_transform.basis.orthonormalized().z
			_los_query.from = main_cam.global_position
			_los_query.to = global_position + m_normal * 0.06
			var hit := world.direct_space_state.intersect_ray(_los_query)
			_los_clear = hit.is_empty()
		else:
			_los_clear = true
	return _los_clear


static func _arbitrate_active_mirror(main_cam: Camera3D, delta: float) -> void:
	## Global single-active-mirror lock: picks at most ONE closest visible, LOS-clear mirror per frame.
	var frame_id := Engine.get_process_frames()
	if _arbitration_frame == frame_id:
		return
	_arbitration_frame = frame_id
	_active_mirror_winner = null

	var best_mirror: Node3D = null
	var best_dist_sq: float = INF
	var i := _instances.size() - 1
	while i >= 0:
		var inst: Variant = _instances[i]
		if inst == null or not is_instance_valid(inst):
			_instances.remove_at(i)
			i -= 1
			continue
		var m := inst as Node3D
		var d2: float = m.call("_passes_cheap_gate", main_cam)
		if d2 >= 0.0 and d2 < best_dist_sq:
			if bool(m.call("_check_los", main_cam, delta)):
				best_dist_sq = d2
				best_mirror = m
		i -= 1
	_active_mirror_winner = best_mirror


func _process(delta: float) -> void:
	if _sub_vp == null or _mirror_cam == null:
		return
	var root_vp := get_viewport()
	if root_vp == null:
		_deactivate()
		return
	var main_cam := root_vp.get_camera_3d()
	if main_cam == null or not is_instance_valid(main_cam):
		_deactivate()
		return

	_arbitrate_active_mirror(main_cam, delta)
	if _active_mirror_winner != self:
		_deactivate()
		return

	_is_active = true
	_render_accum += delta
	_idle_accum += delta

	var cam_pos := main_cam.global_position
	var cam_fwd := -main_cam.global_transform.basis.z.normalized()
	var moved := cam_pos.distance_squared_to(_last_render_cam_pos) >= CAM_MOVE_EPS_SQ
	var rotated := _last_render_cam_fwd == Vector3.ZERO or cam_fwd.dot(_last_render_cam_fwd) < CAM_ROT_COS_THRESH
	var cam_changed := moved or rotated

	var should_render := (
		not _has_rendered_once
		or (cam_changed and _render_accum >= RENDER_MIN_INTERVAL_S)
		or (_idle_accum >= IDLE_REFRESH_INTERVAL_S)
	)
	if not should_render:
		return

	var fr := compute_safe_frustum(cam_pos)
	_mirror_cam.global_transform = fr["transform"]
	_mirror_cam.set_frustum(
		float(fr["size"]),
		fr["offset"] as Vector2,
		float(fr["near"]),
		float(fr["far"])
	)
	# Strictly UPDATE_ONCE on demand — never UPDATE_ALWAYS!
	_sub_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	_render_accum = 0.0
	_idle_accum = 0.0
	_has_rendered_once = true
	_last_render_cam_pos = cam_pos
	_last_render_cam_fwd = cam_fwd
	_render_trigger_count += 1


func _deactivate() -> void:
	_los_clear = false
	_has_rendered_once = false
	_render_accum = 0.0
	_idle_accum = 0.0
	if _is_active:
		_is_active = false
	if _sub_vp != null and _sub_vp.render_target_update_mode != SubViewport.UPDATE_DISABLED:
		_sub_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
