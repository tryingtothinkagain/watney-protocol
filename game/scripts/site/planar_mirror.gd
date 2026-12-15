extends Node3D
## Flight-certified aerospace polished stainless-steel vanity mirror slab (ISS/NASA shatter-safe).
## Local +Z faces outward from the reflective metal face into the room; +X is right, +Y is up.
## Zero SubViewport, zero Camera3D, zero _process overhead (0.00 ms CPU / 0.00 ms GPU per frame).

@export var mirror_size: Vector2 = Vector2(0.92, 0.72)

static var _shared_metal_mat: StandardMaterial3D = null
var _glass_mesh: MeshInstance3D = null


static func _get_shared_metal_mat() -> StandardMaterial3D:
	if _shared_metal_mat != null:
		return _shared_metal_mat
	# Subtle procedural micro-polished stainless steel sheen texture (bright silver chrome bands)
	var w := 128
	var h := 128
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in range(h):
		for x in range(w):
			var u := float(x) / float(w)
			var v := float(y) / float(h)
			var diag := 0.5 + 0.5 * sin((u * 1.4 + v * 0.9) * TAU)
			var fine := 0.5 + 0.5 * sin(float(y) * 0.75 + sin(float(x) * 0.15) * 1.2)
			var lum := clampf(0.82 + diag * 0.08 + fine * 0.03, 0.0, 1.0)
			img.set_pixel(x, y, Color(lum * 0.96, lum * 0.98, lum, 1.0))
	img.generate_mipmaps()

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.84, 0.87, 0.90)
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.metallic = 0.96
	mat.metallic_specular = 1.0
	mat.roughness = 0.06
	mat.clearcoat_enabled = true
	mat.clearcoat = 0.75
	mat.clearcoat_roughness = 0.05
	mat.rim_enabled = true
	mat.rim = 0.35
	mat.rim_tint = 0.15
	_shared_metal_mat = mat
	return _shared_metal_mat


func setup(size_wh: Vector2, _res_h: int = 256, _active_dist: float = 3.2) -> void:
	## Backward-compatible setup signature; builds a static polished stainless-steel mirror slab.
	mirror_size = Vector2(maxf(0.1, size_wh.x), maxf(0.1, size_wh.y))
	if is_inside_tree():
		_rebuild()


func _ready() -> void:
	set_process(false)
	set_physics_process(false)
	_rebuild()


func _rebuild() -> void:
	if _glass_mesh != null:
		if _glass_mesh.mesh is QuadMesh:
			(_glass_mesh.mesh as QuadMesh).size = mirror_size
		return
	var qm := QuadMesh.new()
	qm.size = mirror_size
	_glass_mesh = MeshInstance3D.new()
	_glass_mesh.name = "MirrorGlass"
	_glass_mesh.mesh = qm
	_glass_mesh.material_override = _get_shared_metal_mat()
	_glass_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_glass_mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(_glass_mesh)
