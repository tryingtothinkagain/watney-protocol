extends Node3D
## Reusable real-time planar reflection mirror using an off-axis frustum SubViewport.
## Local +Z faces outward from the mirror glass into the room; +X is right, +Y is up.
## Automatically disables rendering when the active camera is behind the mirror or > max_active_distance away.

const MIRROR_SHADER := preload("res://shaders/planar_mirror.gdshader")

@export var mirror_size: Vector2 = Vector2(0.92, 0.72)
@export var resolution_height: int = 400
@export var max_active_distance: float = 4.5
@export var max_vertical_offset: float = 1.85
@export var max_lateral_offset: float = 2.6
@export var clip_far: float = 14.0

var _sub_vp: SubViewport = null
var _mirror_cam: Camera3D = null
var _glass_mesh: MeshInstance3D = null
var _shader_mat: ShaderMaterial = null
var _vis_notifier: VisibleOnScreenNotifier3D = null
var _los_query: PhysicsRayQueryParameters3D = null
var _los_accum: float = 0.0
var _los_clear: bool = false
var _is_active: bool = false


func setup(size_wh: Vector2, res_h: int = 400, active_dist: float = 4.5) -> void:
	mirror_size = size_wh
	resolution_height = maxi(128, res_h)
	max_active_distance = minf(active_dist, 4.8)
	if is_inside_tree():
		_rebuild()


func _ready() -> void:
	_rebuild()


func _rebuild() -> void:
	if _sub_vp != null:
		return
	var aspect := mirror_size.x / maxf(0.05, mirror_size.y)
	var vp_h := resolution_height
	var vp_w := maxi(128, int(round(float(vp_h) * aspect)))

	_sub_vp = SubViewport.new()
	_sub_vp.name = "MirrorViewport"
	_sub_vp.size = Vector2i(vp_w, vp_h)
	_sub_vp.transparent_bg = false
	_sub_vp.own_world_3d = false
	_sub_vp.handle_input_locally = false
	_sub_vp.gui_disable_input = true
	_sub_vp.audio_listener_enable_2d = false
	_sub_vp.audio_listener_enable_3d = false
	_sub_vp.msaa_3d = Viewport.MSAA_2X
	# Sized & subdivided to avoid positional shadow-atlas LRU thrashing when active
	_sub_vp.positional_shadow_atlas_size = 2048
	_sub_vp.positional_shadow_atlas_quad_0 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16
	_sub_vp.positional_shadow_atlas_quad_1 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_64
	_sub_vp.positional_shadow_atlas_quad_2 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_64
	_sub_vp.positional_shadow_atlas_quad_3 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_64
	_sub_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_sub_vp)

	_mirror_cam = Camera3D.new()
	_mirror_cam.name = "MirrorCamera"
	_mirror_cam.keep_aspect = Camera3D.KEEP_HEIGHT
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


func _process(delta: float) -> void:
	if _sub_vp == null or _mirror_cam == null:
		return
	var root_vp := get_viewport()
	if root_vp == null:
		_set_active(false)
		return
	var main_cam := root_vp.get_camera_3d()
	if main_cam == null or not is_instance_valid(main_cam):
		_set_active(false)
		return

	# 1. Cheap frustum visibility check (zero work when mirror quad is off-screen)
	if _vis_notifier != null and not _vis_notifier.is_on_screen():
		_los_clear = false
		_set_active(false)
		return

	var m_pos := global_position
	var cam_pos := main_cam.global_position
	var to_cam := cam_pos - m_pos

	# 2. Strict vertical floor-band gate so upstairs mirrors NEVER activate from the basement or roof
	if absf(to_cam.y) > max_vertical_offset:
		_los_clear = false
		_set_active(false)
		return

	# 3. Spherical range gate (squared length avoids sqrt)
	var dist_sq := to_cam.length_squared()
	if dist_sq > max_active_distance * max_active_distance:
		_los_clear = false
		_set_active(false)
		return

	var m_basis := global_transform.basis.orthonormalized()
	var m_right := m_basis.x
	var m_up := m_basis.y
	var m_normal := m_basis.z # points outward into the room

	# 4. Plane-front & lateral room-band gate (rejects behind-wall & adjacent-room cameras)
	var dist_plane := to_cam.dot(m_normal)
	if dist_plane <= 0.04 or absf(to_cam.dot(m_right)) > max_lateral_offset:
		_los_clear = false
		_set_active(false)
		return

	# 5. Camera facing gate: skip when camera is looking away from the mirror
	var cam_fwd := -main_cam.global_transform.basis.z
	if cam_fwd.dot(-to_cam) < 0.0:
		_los_clear = false
		_set_active(false)
		return

	# 6. Wall / closed-door line-of-sight occlusion gate (throttled ~12 Hz, zero allocations)
	_los_accum += delta
	if not _is_active or _los_accum >= 0.08:
		_los_accum = 0.0
		var world := get_world_3d()
		if world != null and world.direct_space_state != null:
			_los_query.from = cam_pos
			_los_query.to = m_pos + m_normal * 0.06
			var hit := world.direct_space_state.intersect_ray(_los_query)
			_los_clear = hit.is_empty()
		else:
			_los_clear = true
	if not _los_clear:
		_set_active(false)
		return

	_set_active(true)

	# Virtual camera positioned symmetrically behind mirror plane, oriented strictly parallel to mirror plane
	# (X = -m_right, Y = m_up, Z = -m_normal so camera looks straight out along +m_normal).
	# This places every point of the mirror quad at exact constant depth dz = dist_plane,
	# making near = dz + epsilon an exact planar clip plane with zero behind-wall bleed at any angle!
	var ref_pos := cam_pos - m_normal * (2.0 * dist_plane)
	var cam_x := -m_right
	var cam_y := m_up
	var cam_z := -m_normal
	_mirror_cam.global_transform = Transform3D(Basis(cam_x, cam_y, cam_z), ref_pos)

	var rel := m_pos - ref_pos
	var off_x := rel.dot(cam_x)
	var off_y := rel.dot(cam_y)
	var near_d := maxf(0.05, dist_plane + 0.014)
	# Scale frustum size/offset slightly from mirror plane (dist_plane) to near_d so projection stays 100% exact
	var scale_k := near_d / maxf(0.05, dist_plane)
	_mirror_cam.set_frustum(
		mirror_size.y * scale_k,
		Vector2(off_x * scale_k, off_y * scale_k),
		near_d,
		clip_far
	)
	if main_cam.environment != null and _mirror_cam.environment != main_cam.environment:
		_mirror_cam.environment = main_cam.environment


func _set_active(active: bool) -> void:
	if _is_active == active:
		return
	_is_active = active
	if _sub_vp != null:
		_sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if active else SubViewport.UPDATE_DISABLED
