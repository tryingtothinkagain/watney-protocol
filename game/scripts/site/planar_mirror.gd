extends Node3D
## Reusable real-time planar reflection mirror using an off-axis frustum SubViewport.
## Local +Z faces outward from the mirror glass into the room; +X is right, +Y is up.
## Automatically disables rendering when the active camera is behind the mirror or > max_active_distance away.

const MIRROR_SHADER := preload("res://shaders/planar_mirror.gdshader")

@export var mirror_size: Vector2 = Vector2(0.92, 0.72)
@export var resolution_height: int = 400
@export var max_active_distance: float = 5.5
@export var clip_far: float = 32.0

var _sub_vp: SubViewport = null
var _mirror_cam: Camera3D = null
var _glass_mesh: MeshInstance3D = null
var _shader_mat: ShaderMaterial = null
var _is_active: bool = false


func setup(size_wh: Vector2, res_h: int = 400, active_dist: float = 5.5) -> void:
	mirror_size = size_wh
	resolution_height = maxi(128, res_h)
	max_active_distance = active_dist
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
	_sub_vp.positional_shadow_atlas_size = 1024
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


func _process(_delta: float) -> void:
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

	var m_pos := global_position
	var m_basis := global_transform.basis.orthonormalized()
	var m_right := m_basis.x
	var m_up := m_basis.y
	var m_normal := m_basis.z # points outward into the room

	var cam_pos := main_cam.global_position
	var to_cam := cam_pos - m_pos
	var dist_plane := to_cam.dot(m_normal)

	# Performance & backface gating: skip when camera is behind mirror or beyond active range
	if dist_plane <= 0.04 or to_cam.length() > max_active_distance:
		_set_active(false)
		return

	# Extra frustum dot check: skip if camera is facing almost directly away from mirror
	var cam_fwd := -main_cam.global_transform.basis.z.normalized()
	if cam_fwd.dot(-to_cam.normalized()) < -0.35:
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
	if main_cam.environment != null:
		_mirror_cam.environment = main_cam.environment


func _set_active(active: bool) -> void:
	if _is_active == active:
		return
	_is_active = active
	if _sub_vp != null:
		_sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if active else SubViewport.UPDATE_DISABLED
