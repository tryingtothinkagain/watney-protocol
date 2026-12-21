extends RefCounted
## Procedural PBR materials and sculpted/cylindrical 3D hardware builders for Modular Hydroponics.
## Avoids flat untextured rectangular prisms; uses pooled procedural textures and cached meshes for high FPS.

const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")
const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")

const BASALT_WOOL_ALBEDO_PATH := "res://assets/textures/tatami/isru_basalt_fiber_wool_basecolor.png"
const BASALT_WOOL_NORMAL_PATH := "res://assets/textures/tatami/isru_basalt_fiber_wool_normal.png"

var _tex_sets: Dictionary = {}
var _mats: Dictionary = {}
var _mesh_cache: Dictionary = {}
var _cyl_mesh_cache: Dictionary = {}
var _box_mesh_cache: Dictionary = {}
var _sphere_mesh_cache: Dictionary = {}
var _capsule_mesh_cache: Dictionary = {}
var _leaf_mesh: ArrayMesh = null
var _outer_whorl_mesh: ArrayMesh = null
var _inner_whorl_mesh: ArrayMesh = null
var _inner_tips_mesh: ArrayMesh = null
var _lettuce_heart_mesh: ArrayMesh = null
var _root_tuft_mesh: ArrayMesh = null
var _dwc_root_mass_mesh: ArrayMesh = null

# Cached high-craft Red Robin Dwarf Tomato botanical meshes
var _tomato_stem_mesh: ArrayMesh = null
var _tomato_outer_leaves_mesh: ArrayMesh = null
var _tomato_inner_leaves_mesh: ArrayMesh = null
var _tomato_flower_petals_mesh: ArrayMesh = null
var _tomato_flower_cones_mesh: ArrayMesh = null
var _tomato_fruits_mesh: ArrayMesh = null
var _tomato_fruits_late_mesh: ArrayMesh = null
var _tomato_calyx_mesh: ArrayMesh = null
var _tomato_ber_mesh: ArrayMesh = null

# Cached high-craft Norland Potato botanical meshes
var _potato_stem_mesh: ArrayMesh = null
var _potato_outer_leaves_mesh: ArrayMesh = null
var _potato_inner_leaves_mesh: ArrayMesh = null
var _potato_flower_petals_mesh: ArrayMesh = null
var _potato_flower_cones_mesh: ArrayMesh = null
var _potato_tubers_mesh: ArrayMesh = null
var _potato_eyes_mesh: ArrayMesh = null
var _potato_lenticels_mesh: ArrayMesh = null
var _potato_seed_tuber_mesh: ArrayMesh = null
var _potato_airgap_tubers_mesh: ArrayMesh = null
var _potato_airgap_eyes_mesh: ArrayMesh = null
var _potato_airgap_lenticels_mesh: ArrayMesh = null
var _potato_stolons_mesh: ArrayMesh = null

# Cached museum-grade Hero-Pass Botanical Sprout meshes & translucent chlorophyll materials (<= 140 tris/sprout)
var _sprout_hook_mesh: ArrayMesh = null
var _sprout_testa_mesh: ArrayMesh = null
var _sprout_stem_mesh: ArrayMesh = null
var _sprout_coty_lettuce_mesh: ArrayMesh = null
var _sprout_coty_tomato_mesh: ArrayMesh = null
var _sprout_plumule_mesh: ArrayMesh = null
var _sprout_true_lettuce_mesh: ArrayMesh = null
var _sprout_true_tomato_mesh: ArrayMesh = null
var _sprout_true_potato_mesh: ArrayMesh = null
var _sprout_potato_shoot_mesh: ArrayMesh = null
var _sprout_mats: Dictionary = {}

# Static caches for standalone static prop builders (rockwool pack stack, ion photometer & sticky notes)
static var _static_mats: Dictionary = {}
static var _static_tex: Dictionary = {}
static var _sticky_note_tex_cache: Dictionary = {}
static var _sticky_note_mesh_cache: Dictionary = {}


func prewarm_caches() -> void:
	## Warm procedural PBR texture sets, basalt wool material, botanical/sprout meshes & sticky-note
	## geometry once at lab startup so entering Build Mode or placing a Mini-DWC tray never
	## stalls mid-gameplay on lazy CPU image/mesh generation.
	for kind: String in ["anodized_alu", "brushed_steel", "hdpe", "rubber", "leaf", "rockwool", "potato_skin"]:
		_make_tex_set(kind)
	get_basalt_wool_plug_material()
	_ensure_leaf_mesh()
	_ensure_rosette_meshes()
	_ensure_dwc_root_mass_mesh()
	_ensure_tomato_meshes()
	_ensure_potato_meshes()
	_ensure_hero_sprout_meshes()
	_ensure_dwc_hardware_meshes(false)
	_ensure_dwc_hardware_meshes(true)
	_sticky_build_curled_meshes(Vector2(0.082, 0.082))
	_sticky_build_curled_meshes(Vector2(0.092, 0.092))
	_sticky_build_curled_meshes(Vector2(0.084, 0.084))
	_sticky_build_curled_meshes(Vector2(0.088, 0.088))


func _make_tex_set(kind: String) -> Dictionary:
	if _tex_sets.has(kind):
		return _tex_sets[kind]
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	match kind:
		"anodized_alu":
			for y in range(sz):
				var streak := 0.90 + 0.06 * sin(float(y) * 1.4) + 0.04 * sin(float(y) * 3.7)
				for x in range(sz):
					var fine := 0.96 + 0.04 * sin(float(x) * 0.25 + float(y) * 0.8)
					var v := clampf(streak * fine, 0.78, 1.0)
					alb.set_pixel(x, y, Color(v, v, v * 1.02, 1.0))
					bmp.set_pixel(x, y, Color(v, v, v, 1.0))
		"brushed_steel":
			for y in range(sz):
				var row := 0.88 + 0.08 * sin(float(y) * 2.1 + 0.3)
				for x in range(sz):
					var n := 0.94 + 0.06 * sin(float(x) * 0.4 + float(y) * 1.9)
					var v := clampf(row * n, 0.75, 1.0)
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					bmp.set_pixel(x, y, Color(v, v, v, 1.0))
		"hdpe":
			# Subtle blow-molded polymer grain
			for y in range(sz):
				for x in range(sz):
					var h := sin(float(x) * 12.9898 + float(y) * 78.233) * 43758.5453
					var g := h - floorf(h)
					var v := 0.91 + g * 0.09
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					bmp.set_pixel(x, y, Color(0.45 + g * 0.35, 0.45 + g * 0.35, 0.45 + g * 0.35, 1.0))
		"rubber":
			for y in range(sz):
				for x in range(sz):
					var h := sin(float(x) * 19.31 + float(y) * 53.17) * 28173.31
					var g := h - floorf(h)
					var v := 0.84 + g * 0.16
					alb.set_pixel(x, y, Color(v, v, v, 1.0))
					bmp.set_pixel(x, y, Color(0.3 + g * 0.55, 0.3 + g * 0.55, 0.3 + g * 0.55, 1.0))
		"leaf":
			# Organic lettuce leaf midrib + gentle lateral veins
			for y in range(sz):
				var v_norm := float(y) / float(sz)
				for x in range(sz):
					var u_norm := float(x) / float(sz)
					var dx := absf(u_norm - 0.5) * 2.0
					var midrib := exp(-dx * dx * 48.0) * (1.0 - v_norm * 0.65)
					var vein_phase := (v_norm * 9.0 - dx * 5.2) * TAU
					var veins := maxf(0.0, sin(vein_phase)) * 0.25 * (1.0 - dx * 0.4)
					var crinkle := 0.5 + 0.5 * sin(u_norm * 22.0 + v_norm * 14.0) * 0.12
					var lum := clampf(0.76 + midrib * 0.22 + veins * 0.12 + crinkle * 0.05, 0.65, 1.0)
					var bump := clampf(0.42 + midrib * 0.45 + veins * 0.28 + crinkle * 0.12, 0.0, 1.0)
					alb.set_pixel(x, y, Color(lum * 0.94, lum, lum * 0.88, 1.0))
					bmp.set_pixel(x, y, Color(bump, bump, bump, 1.0))
		"rockwool":
			# Spun basalt mineral wool cross-hatched fibrous matte grain
			for y in range(sz):
				for x in range(sz):
					var fx := float(x)
					var fy := float(y)
					var h1 := sin(fx * 17.13 + fy * 41.79) * 31947.23
					var g1 := h1 - floorf(h1)
					var fiber_a := 0.5 + 0.5 * sin(fx * 0.85 + fy * 0.35 + g1 * 1.4)
					var fiber_b := 0.5 + 0.5 * sin(fx * 0.30 - fy * 0.92 + g1 * 1.9)
					var weave := fiber_a * 0.55 + fiber_b * 0.45
					var pore := 1.0 if g1 > 0.14 else 0.72
					var lum := clampf((0.76 + weave * 0.22) * pore, 0.56, 1.0)
					var bump := clampf(0.25 + weave * 0.55 + g1 * 0.20, 0.0, 1.0)
					alb.set_pixel(x, y, Color(lum, lum * 0.97, lum * 0.89, 1.0))
					bmp.set_pixel(x, y, Color(bump, bump, bump, 1.0))
		"potato_skin":
			# Earthy Norland potato skin: mottled rose-red skin with fine matte speckles & subtle skin dimples
			for y in range(sz):
				for x in range(sz):
					var fx := float(x)
					var fy := float(y)
					var h1 := sin(fx * 12.9898 + fy * 78.233) * 43758.5453
					var g1 := h1 - floorf(h1)
					var mottle := 0.5 + 0.5 * sin(fx * 0.14 + cos(fy * 0.11) * 1.8) * cos(fy * 0.16)
					var freckle := 0.84 if g1 > 0.955 else 1.0
					var lum := clampf((0.80 + mottle * 0.18 + g1 * 0.05) * freckle, 0.62, 1.0)
					var bump := clampf(0.40 + mottle * 0.25 + g1 * 0.28, 0.0, 1.0)
					alb.set_pixel(x, y, Color(lum, lum * 0.94, lum * 0.91, 1.0))
					bmp.set_pixel(x, y, Color(bump, bump, bump, 1.0))
		_:
			alb.fill(Color.WHITE)
			bmp.fill(Color(0.5, 0.5, 0.5, 1.0))

	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(2.0)
	bmp.generate_mipmaps()
	var res := {
		"albedo": ImageTexture.create_from_image(alb),
		"normal": ImageTexture.create_from_image(bmp),
	}
	_tex_sets[kind] = res
	return res


func pbr_mat(kind: String, tint: Color = Color.WHITE, alpha: float = 1.0) -> StandardMaterial3D:
	var key := "%s_%d_%d_%d_%d" % [
		kind, roundi(tint.r * 255.0), roundi(tint.g * 255.0), roundi(tint.b * 255.0), roundi(alpha * 100.0)
	]
	if _mats.has(key):
		return _mats[key]
	var tex := _make_tex_set(kind)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(tint.r, tint.g, tint.b, alpha)
	m.albedo_texture = tex["albedo"]
	m.normal_enabled = true
	m.normal_texture = tex["normal"]
	m.uv1_triplanar = (kind != "leaf")
	m.uv1_triplanar_sharpness = 4.0
	if alpha < 0.98:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	match kind:
		"anodized_alu":
			m.uv1_scale = Vector3(6.0, 6.0, 6.0)
			m.metallic = 0.82
			m.roughness = 0.30
			m.normal_scale = 0.18
		"brushed_steel":
			m.uv1_scale = Vector3(7.0, 7.0, 7.0)
			m.metallic = 0.88
			m.roughness = 0.24
			m.normal_scale = 0.22
		"hdpe":
			m.uv1_scale = Vector3(12.0, 12.0, 12.0)
			m.metallic = 0.02
			m.roughness = 0.46
			m.normal_scale = 0.14
		"rubber":
			m.uv1_scale = Vector3(14.0, 14.0, 14.0)
			m.metallic = 0.0
			m.roughness = 0.78
			m.normal_scale = 0.32
		"leaf":
			m.metallic = 0.0
			m.roughness = 0.50
			m.normal_scale = 0.42
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.backlight_enabled = true
			m.backlight = Color(0.10, 0.20, 0.03, 1.0)
		"rockwool":
			m.uv1_scale = Vector3(18.0, 18.0, 18.0)
			m.metallic = 0.0
			m.roughness = 0.92
			m.normal_scale = 0.55
		"potato_skin":
			m.uv1_scale = Vector3(14.0, 14.0, 14.0)
			m.metallic = 0.0
			m.roughness = 0.80
			m.normal_scale = 0.36
	_mats[key] = m
	return m


func emissive_mat(color: Color, energy: float = 1.6) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	m.roughness = 0.25
	return m


func glass_mat(tint: Color, alpha: float = 0.34) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(tint.r, tint.g, tint.b, alpha)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.roughness = 0.10
	m.metallic = 0.05
	return m


# ==============================================================================
# PRIMITIVE SCULPTING HELPERS
# ==============================================================================

func _get_cached_cyl(r_top: float, r_bot: float, h: float, segs: int = 16) -> CylinderMesh:
	var key := "%d_%d_%d_%d" % [roundi(r_top * 10000.0), roundi(r_bot * 10000.0), roundi(h * 10000.0), segs]
	if _cyl_mesh_cache.has(key):
		return _cyl_mesh_cache[key] as CylinderMesh
	var cm := CylinderMesh.new()
	cm.top_radius = r_top
	cm.bottom_radius = r_bot
	cm.height = h
	cm.radial_segments = segs
	_cyl_mesh_cache[key] = cm
	return cm


func _get_cached_box(size: Vector3) -> BoxMesh:
	var key := "%d_%d_%d" % [roundi(size.x * 10000.0), roundi(size.y * 10000.0), roundi(size.z * 10000.0)]
	if _box_mesh_cache.has(key):
		return _box_mesh_cache[key] as BoxMesh
	var bm := BoxMesh.new()
	bm.size = size
	_box_mesh_cache[key] = bm
	return bm


func _get_cached_sphere(radius: float, segs: int = 8, rings: int = 5) -> SphereMesh:
	var key := "%d_%d_%d" % [roundi(radius * 10000.0), segs, rings]
	if _sphere_mesh_cache.has(key):
		return _sphere_mesh_cache[key] as SphereMesh
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = segs
	sm.rings = rings
	_sphere_mesh_cache[key] = sm
	return sm


func _get_cached_capsule(r: float, h: float) -> CapsuleMesh:
	var eff_h := maxf(h, r * 2.02)
	var key := "%d_%d" % [roundi(r * 10000.0), roundi(eff_h * 10000.0)]
	if _capsule_mesh_cache.has(key):
		return _capsule_mesh_cache[key] as CapsuleMesh
	var cm := CapsuleMesh.new()
	cm.radius = r
	cm.height = eff_h
	cm.radial_segments = 16
	cm.rings = 6
	_capsule_mesh_cache[key] = cm
	return cm


func add_cyl(parent: Node3D, r_top: float, r_bot: float, h: float, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO, segs: int = 16) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = _get_cached_cyl(r_top, r_bot, h, segs)
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


func add_capsule(parent: Node3D, r: float, h: float, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = _get_cached_capsule(r, h)
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


func add_extrusion(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = _get_cached_box(size)
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


func add_tube_segment(parent: Node3D, a: Vector3, b: Vector3, radius: float, mat: Material) -> MeshInstance3D:
	var diff := b - a
	var length := diff.length()
	if length < 0.004:
		return null
	var mi := MeshInstance3D.new()
	mi.mesh = _get_cached_cyl(radius, radius, length, 10)
	mi.material_override = mat
	mi.position = (a + b) * 0.5
	var up := diff / length
	if absf(up.dot(Vector3.UP)) > 0.995:
		mi.basis = Basis.IDENTITY if up.y > 0.0 else Basis(Vector3.RIGHT, PI)
	else:
		var side := up.cross(Vector3.UP).normalized()
		var fwd := side.cross(up).normalized()
		mi.basis = Basis(side, up, fwd)
	parent.add_child(mi)
	return mi


func add_curved_hose(parent: Node3D, pts: Array[Vector3], radius: float, mat: Material, cast_shadows: bool = true) -> void:
	for i in range(pts.size() - 1):
		var seg := add_tube_segment(parent, pts[i], pts[i + 1], radius, mat)
		if seg != null and not cast_shadows:
			seg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if i > 0:
			var j := MeshInstance3D.new()
			j.mesh = _get_cached_sphere(radius * 1.05, 8, 5)
			j.material_override = mat
			j.position = pts[i]
			if not cast_shadows:
				j.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			parent.add_child(j)


# ==============================================================================
# STATIC SURFACETOOL GEOMETRY & MATERIAL HELPERS (CW WINDING GUARANTEED)
# ==============================================================================

static func _st_add_tri(
	st: SurfaceTool,
	a: Vector3,
	b: Vector3,
	c: Vector3,
	expected_n: Vector3,
	flat_normal: bool = true,
	uva: Vector2 = Vector2.ZERO,
	uvb: Vector2 = Vector2(1.0, 0.0),
	uvc: Vector2 = Vector2(1.0, 1.0)
) -> void:
	# Godot 4 front-face winding is CW from outside -> front normal = (c - a).cross(b - a)
	var tri_n := (c - a).cross(b - a)
	var flip := tri_n.dot(expected_n) < 0.0
	var n := expected_n.normalized()
	if n.length_squared() < 0.001:
		n = (-tri_n if flip else tri_n).normalized()
	if flat_normal:
		st.set_normal(n)
	if not flip:
		st.set_uv(uva); st.add_vertex(a)
		st.set_uv(uvb); st.add_vertex(b)
		st.set_uv(uvc); st.add_vertex(c)
	else:
		st.set_uv(uva); st.add_vertex(a)
		st.set_uv(uvc); st.add_vertex(c)
		st.set_uv(uvb); st.add_vertex(b)


static func _st_add_quad(
	st: SurfaceTool,
	a: Vector3,
	b: Vector3,
	c: Vector3,
	d: Vector3,
	expected_n: Vector3,
	flat_normal: bool = true,
	uv0: Vector2 = Vector2(0.0, 0.0),
	uv1: Vector2 = Vector2(1.0, 0.0),
	uv2: Vector2 = Vector2(1.0, 1.0),
	uv3: Vector2 = Vector2(0.0, 1.0)
) -> void:
	_st_add_tri(st, a, b, c, expected_n, flat_normal, uv0, uv1, uv2)
	_st_add_tri(st, a, c, d, expected_n, flat_normal, uv0, uv2, uv3)


static func _st_add_box(st: SurfaceTool, center: Vector3, size: Vector3, xform: Transform3D = Transform3D.IDENTITY) -> void:
	var hx := size.x * 0.5
	var hy := size.y * 0.5
	var hz := size.z * 0.5
	var p000 := xform * (center + Vector3(-hx, -hy, -hz))
	var p100 := xform * (center + Vector3(hx, -hy, -hz))
	var p110 := xform * (center + Vector3(hx, hy, -hz))
	var p010 := xform * (center + Vector3(-hx, hy, -hz))
	var p001 := xform * (center + Vector3(-hx, -hy, hz))
	var p101 := xform * (center + Vector3(hx, -hy, hz))
	var p111 := xform * (center + Vector3(hx, hy, hz))
	var p011 := xform * (center + Vector3(-hx, hy, hz))
	var b := xform.basis
	_st_add_quad(st, p010, p110, p111, p011, b * Vector3.UP, true)
	_st_add_quad(st, p001, p101, p100, p000, b * Vector3.DOWN, true)
	_st_add_quad(st, p011, p111, p101, p001, b * Vector3.BACK, true)
	_st_add_quad(st, p110, p010, p000, p100, b * Vector3.FORWARD, true)
	_st_add_quad(st, p111, p110, p100, p101, b * Vector3.RIGHT, true)
	_st_add_quad(st, p010, p011, p001, p000, b * Vector3.LEFT, true)


static func _st_add_tube(
	st: SurfaceTool,
	a: Vector3,
	b: Vector3,
	r_a: float,
	r_b: float,
	segs: int = 8,
	cap_a: bool = false,
	cap_b: bool = false,
	ridge_amp: float = 0.0
) -> void:
	var diff := b - a
	var length := diff.length()
	if length < 0.0008:
		return
	var axis := diff / length
	var ref := Vector3.UP if absf(axis.dot(Vector3.UP)) < 0.92 else Vector3.RIGHT
	var u_vec := axis.cross(ref).normalized()
	var v_vec := axis.cross(u_vec).normalized()
	var ring_a: Array[Vector3] = []
	var ring_b: Array[Vector3] = []
	for i in range(segs):
		var ang := (float(i) / float(segs)) * TAU
		var ridge := 1.0 + ridge_amp * cos(ang * float(segs) * 0.5)
		var dir := u_vec * cos(ang) + v_vec * sin(ang)
		ring_a.append(a + dir * (r_a * ridge))
		ring_b.append(b + dir * (r_b * ridge))
	for i in range(segs):
		var ni := (i + 1) % segs
		var p0 := ring_a[i]
		var p1 := ring_a[ni]
		var p2 := ring_b[ni]
		var p3 := ring_b[i]
		var mid_out := ((p0 + p1) * 0.5 - a).normalized()
		_st_add_quad(st, p0, p1, p2, p3, mid_out, false)
	if cap_a:
		for i in range(segs):
			var ni := (i + 1) % segs
			_st_add_tri(st, a, ring_a[ni], ring_a[i], -axis, false)
	if cap_b:
		for i in range(segs):
			var ni := (i + 1) % segs
			_st_add_tri(st, b, ring_b[i], ring_b[ni], axis, false)


static func _st_add_organic_ellipsoid(
	st: SurfaceTool,
	center: Vector3,
	radii: Vector3,
	segs: int = 12,
	rings: int = 8,
	rot_euler: Vector3 = Vector3.ZERO,
	oblate_dimple: float = 0.0,
	lump_seed: float = -1.0,
	eye_dirs: Array[Vector3] = []
) -> void:
	var rot_b := Basis.from_euler(rot_euler)
	var grid: Array = []
	for ir in range(rings + 1):
		var v := float(ir) / float(rings)
		var phi := v * PI # 0 = north pole (+Y), PI = south pole (-Y)
		var sin_p := sin(phi)
		var cos_p := cos(phi)
		var row: Array[Vector3] = []
		for iseg in range(segs + 1):
			var u := float(iseg) / float(segs)
			var theta := u * TAU
			var unit := Vector3(sin_p * cos(theta), cos_p, sin_p * sin(theta))
			var disp := 1.0
			if lump_seed >= 0.0:
				# Multi-frequency organic potato tuber lumpiness & subtle kidney bend
				disp += 0.11 * sin(theta * 2.0 + lump_seed) * sin_p
				disp += 0.08 * cos(phi * 3.0 - lump_seed * 1.3)
				disp += 0.055 * sin(theta * 3.0 - phi * 2.0 + lump_seed * 0.7) * sin_p
				for ed in eye_dirs:
					var d := unit.dot(ed)
					if d > 0.80:
						var t := (d - 0.80) / 0.20
						disp -= 0.13 * t * t
			var local_p := Vector3(
				unit.x * radii.x * disp,
				unit.y * radii.y * disp,
				unit.z * radii.z * disp
			)
			if lump_seed >= 0.0:
				local_p.y += sin(unit.x * 1.4 + lump_seed) * radii.y * 0.12
			if oblate_dimple > 0.0 and cos_p > 0.55:
				# Subtle tomato stem-shoulder dimple at top pole
				var dt := (cos_p - 0.55) / 0.45
				local_p.y -= oblate_dimple * radii.y * dt * dt
			row.append(center + rot_b * local_p)
		grid.append(row)
	for ir in range(rings):
		for iseg in range(segs):
			var p00: Vector3 = grid[ir][iseg]
			var p10: Vector3 = grid[ir + 1][iseg]
			var p11: Vector3 = grid[ir + 1][iseg + 1]
			var p01: Vector3 = grid[ir][iseg + 1]
			var out_n := ((p00 + p10 + p11 + p01) * 0.25 - center).normalized()
			if ir > 0:
				_st_add_tri(st, p00, p01, p11, out_n, false)
			if ir < rings - 1:
				_st_add_tri(st, p00, p11, p10, out_n, false)


static func _static_make_rockwool_tex() -> Dictionary:
	if _static_tex.has("rockwool"):
		return _static_tex["rockwool"]
	var sz := 128
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	for y in range(sz):
		for x in range(sz):
			var fx := float(x)
			var fy := float(y)
			var h1 := sin(fx * 17.13 + fy * 41.79) * 31947.23
			var g1 := h1 - floorf(h1)
			var fa := 0.5 + 0.5 * sin(fx * 0.85 + fy * 0.35 + g1 * 1.4)
			var fb := 0.5 + 0.5 * sin(fx * 0.30 - fy * 0.92 + g1 * 1.9)
			var weave := fa * 0.55 + fb * 0.45
			var pore := 1.0 if g1 > 0.14 else 0.72
			var lum := clampf((0.76 + weave * 0.22) * pore, 0.56, 1.0)
			var bump := clampf(0.25 + weave * 0.55 + g1 * 0.20, 0.0, 1.0)
			alb.set_pixel(x, y, Color(lum, lum * 0.97, lum * 0.89, 1.0))
			bmp.set_pixel(x, y, Color(bump, bump, bump, 1.0))
	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(2.0)
	bmp.generate_mipmaps()
	var res := {
		"albedo": ImageTexture.create_from_image(alb),
		"normal": ImageTexture.create_from_image(bmp),
	}
	_static_tex["rockwool"] = res
	return res


static func _static_make_photometer_oled_tex() -> ImageTexture:
	if _static_tex.has("photometer_oled"):
		return _static_tex["photometer_oled"]
	var w := 256
	var h := 144
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	# Deep dark-teal backlit OLED background
	img.fill(Color(0.025, 0.075, 0.105, 1.0))
	# Crisp outer cyan frame & header bar
	for x in range(w):
		for y in range(22):
			img.set_pixel(x, y, Color(0.05, 0.17, 0.23, 1.0))
		img.set_pixel(x, 22, Color(0.20, 0.78, 0.92, 1.0))
		img.set_pixel(x, 23, Color(0.14, 0.55, 0.68, 1.0))
		img.set_pixel(x, h - 1, Color(0.12, 0.42, 0.52, 1.0))
		img.set_pixel(x, 0, Color(0.12, 0.42, 0.52, 1.0))
	for y in range(h):
		img.set_pixel(0, y, Color(0.12, 0.42, 0.52, 1.0))
		img.set_pixel(w - 1, y, Color(0.12, 0.42, 0.52, 1.0))
	# Header instrument title micro-bars + live green status dot on upper right
	for bx in range(12, 154):
		if (bx % 7) < 5:
			for by in range(8, 14):
				img.set_pixel(bx, by, Color(0.55, 0.95, 1.0, 1.0))
	for dy in range(-4, 5):
		for dx in range(-4, 5):
			if dx * dx + dy * dy <= 16:
				img.set_pixel(238 + dx, 11 + dy, Color(0.26, 0.98, 0.52, 1.0))
	# Subtle horizontal photometric absorbance gridlines
	for gy in [42, 64, 86, 108]:
		for x in range(14, 242):
			if (x % 4) < 2:
				img.set_pixel(x, gy, Color(0.08, 0.24, 0.30, 1.0))
	# 4 Vivid Multi-Ion Bar Graph Strips (NO3 cyan, PO4 amber, K magenta/violet, Ca emerald)
	var bars := [
		{"x0": 22, "w": 38, "h": 76, "col": Color(0.18, 0.88, 1.0, 1.0)},   # NO3-
		{"x0": 78, "w": 38, "h": 54, "col": Color(0.98, 0.68, 0.16, 1.0)},  # PO4 3-
		{"x0": 134, "w": 38, "h": 84, "col": Color(0.94, 0.32, 0.46, 1.0)}, # K+
		{"x0": 190, "w": 38, "h": 68, "col": Color(0.26, 0.94, 0.54, 1.0)}, # Ca2+
	]
	var base_y := 120
	for bcfg in bars:
		var bx0: int = int(bcfg["x0"])
		var bw: int = int(bcfg["w"])
		var bh: int = int(bcfg["h"])
		var col: Color = bcfg["col"]
		for x in range(bx0, bx0 + bw):
			for y in range(base_y - bh, base_y):
				var t := float(base_y - y) / float(bh)
				var stripe := 1.0 if ((base_y - y) % 6) < 4 else 0.72
				var c := col * lerpf(0.58, 1.08, t) * stripe
				c.a = 1.0
				img.set_pixel(x, y, c)
			# Bright illuminated top cap on each bar
			for y in range(base_y - bh - 3, base_y - bh):
				img.set_pixel(x, y, col.lightened(0.35))
		# Tiny numeric readout blocks underneath each ion column
		for x in range(bx0 + 4, bx0 + bw - 4):
			if ((x - bx0) % 5) < 3:
				for y in range(127, 134):
					img.set_pixel(x, y, Color(0.75, 0.92, 0.98, 1.0))
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	_static_tex["photometer_oled"] = tex
	return tex


static func _static_mat(key: String, col: Color, roughness: float = 0.45, metallic: float = 0.05, alpha: float = 1.0) -> StandardMaterial3D:
	if _static_mats.has(key):
		return _static_mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col.r, col.g, col.b, alpha)
	m.roughness = roughness
	m.metallic = metallic
	if alpha < 0.98:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_static_mats[key] = m
	return m


static func _static_add_cyl(parent: Node3D, r_top: float, r_bot: float, h: float, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO, segs: int = 14) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r_top
	cm.bottom_radius = r_bot
	cm.height = h
	cm.radial_segments = segs
	mi.mesh = cm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


static func _static_add_box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


# ==============================================================================
# STANDALONE STATIC PROP BUILDERS (ROCKWOOL 30-PACK STACK & ION PHOTOMETER)
# ==============================================================================

static func get_basalt_wool_plug_material() -> StandardMaterial3D:
	## Dark felted in-situ Martian Basalt Wool PBR material (Mei's Kiln + Kwame outcrop cores),
	## loaded cleanly via GlbAssetCache with deduplicated S3TC/RGTC texture caching.
	if _static_mats.has("isru_martian_basalt_wool"):
		return _static_mats["isru_martian_basalt_wool"]
	var m := StandardMaterial3D.new()
	var tex_alb: Texture2D = GlbAssetCacheScript.load_compressed_texture(BASALT_WOOL_ALBEDO_PATH, 1024, false, false)
	var tex_nrm: Texture2D = GlbAssetCacheScript.load_compressed_texture(BASALT_WOOL_NORMAL_PATH, 1024, true, false)
	if tex_alb != null:
		m.albedo_color = Color(0.86, 0.87, 0.90)
		m.albedo_texture = tex_alb
	else:
		m.albedo_color = Color(0.24, 0.25, 0.29)
	if tex_nrm != null:
		m.normal_enabled = true
		m.normal_texture = tex_nrm
		m.normal_scale = 0.72
	m.uv1_triplanar = true
	m.uv1_scale = Vector3(12.0, 12.0, 12.0)
	m.roughness = 0.94
	m.metallic = 0.0
	_static_mats["isru_martian_basalt_wool"] = m
	return m


static func build_rockwool_pack_stack(sterile_plug_count: int, use_basalt: bool = false) -> Node3D:
	## Visual stacks of molded 30-pack (6x5) horticultural rockwool propagation trays.
	## Single tray footprint: 0.260 m W (X) x 0.214 m D (Z) x 0.044 m H (Y), origin at base center y = 0.
	## - 0 plugs: 1 empty open dark-cell tray.
	## - 1..180 plugs: exact 1:1 count in 1 vertical stack (up to 6 trays tall, ~0.267 m H);
	##   bottom trays full (30/30), top partial tray stacked directly on top with exact remainder filled.
	## - >180 plugs: neat second column beside Column 0 (x = +0.275 m), capped cleanly at 12 trays (360 plugs).
	## Batched into 4 lean SurfaceTool ArrayMesh draw calls total!
	var root := Node3D.new()
	root.name = "RockwoolPackStack"

	var count := maxi(0, sterile_plug_count)
	var tray_counts: Array[int] = []
	if count == 0:
		tray_counts.append(0)
	else:
		var full_packs := count / 30
		var rem := count % 30
		var max_trays := 12
		for _i in range(mini(full_packs, max_trays)):
			tray_counts.append(30)
		if rem > 0 and tray_counts.size() < max_trays:
			tray_counts.append(rem)

	var st_tray := SurfaceTool.new()
	st_tray.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_recess := SurfaceTool.new()
	st_recess.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_cubes := SurfaceTool.new()
	st_cubes.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_labels := SurfaceTool.new()
	st_labels.begin(Mesh.PRIMITIVE_TRIANGLES)

	var tray_w := 0.260
	var tray_d := 0.214
	var tray_h := 0.044
	var stack_step_y := 0.0445
	var cols := 6
	var rows := 5
	var pitch := 0.038
	var wall_t := 0.0045
	var div_h := 0.037

	for ti in range(tray_counts.size()):
		var filled: int = tray_counts[ti]
		var col_idx := ti / 6
		var row_in_col := ti % 6
		var base_x := float(col_idx) * 0.276
		var base_y := float(row_in_col) * stack_step_y
		var jitter_yaw := deg_to_rad(sin(float(ti) * 2.17) * 0.75) if row_in_col > 0 else 0.0
		var xf := Transform3D(Basis(Vector3.UP, jitter_yaw), Vector3(base_x, base_y, 0.0))

		# 1. Molded charcoal tray floor slab + 4 perimeter walls + overhanging nesting lip + 4 corner stacking tabs
		_st_add_box(st_tray, Vector3(0.0, 0.0025, 0.0), Vector3(tray_w - 0.010, 0.005, tray_d - 0.010), xf)
		var side_x_span := tray_w - 0.006
		var side_z_span := tray_d - 0.006
		# Front & back outer walls
		_st_add_box(st_tray, Vector3(0.0, 0.021, side_z_span * 0.5 - 0.005), Vector3(side_x_span, 0.040, 0.010), xf)
		_st_add_box(st_tray, Vector3(0.0, 0.021, -side_z_span * 0.5 + 0.005), Vector3(side_x_span, 0.040, 0.010), xf)
		# Left & right outer walls
		_st_add_box(st_tray, Vector3(-side_x_span * 0.5 + 0.007, 0.021, 0.0), Vector3(0.014, 0.040, side_z_span - 0.018), xf)
		_st_add_box(st_tray, Vector3(side_x_span * 0.5 - 0.007, 0.021, 0.0), Vector3(0.014, 0.040, side_z_span - 0.018), xf)
		# Rolled top flange lip around full perimeter (gives unmistakable propagation-tray silhouette!)
		_st_add_box(st_tray, Vector3(0.0, tray_h - 0.0025, tray_d * 0.5 - 0.0045), Vector3(tray_w, 0.005, 0.009), xf)
		_st_add_box(st_tray, Vector3(0.0, tray_h - 0.0025, -tray_d * 0.5 + 0.0045), Vector3(tray_w, 0.005, 0.009), xf)
		_st_add_box(st_tray, Vector3(-tray_w * 0.5 + 0.006, tray_h - 0.0025, 0.0), Vector3(0.012, 0.005, tray_d - 0.016), xf)
		_st_add_box(st_tray, Vector3(tray_w * 0.5 - 0.006, tray_h - 0.0025, 0.0), Vector3(0.012, 0.005, tray_d - 0.016), xf)
		# 4 molded corner vertical nesting/stacking tabs
		for sx in [-1.0, 1.0]:
			for sz in [-1.0, 1.0]:
				_st_add_box(st_tray, Vector3(sx * (tray_w * 0.5 - 0.008), tray_h + 0.0018, sz * (tray_d * 0.5 - 0.008)), Vector3(0.014, 0.004, 0.014), xf)

		# Internal 6x5 grid divider ribs (5 internal X-ribs + 4 internal Z-ribs)
		var grid_w := float(cols) * pitch
		var grid_d := float(rows) * pitch
		for ci in range(1, cols):
			var rx := -grid_w * 0.5 + float(ci) * pitch
			_st_add_box(st_tray, Vector3(rx, 0.005 + div_h * 0.5, 0.0), Vector3(wall_t, div_h, grid_d), xf)
		for ri in range(1, rows):
			var rz := -grid_d * 0.5 + float(ri) * pitch
			_st_add_box(st_tray, Vector3(0.0, 0.005 + div_h * 0.5, rz), Vector3(grid_w, div_h, wall_t), xf)

		# Subtle sterile batch label sticker on front wall (+Z)
		_st_add_box(st_labels, Vector3(0.0, 0.022, side_z_span * 0.5 + 0.0006), Vector3(0.072, 0.016, 0.0015), xf)

		# 2. 30 Cell Cavities (row-major front-to-back, left-to-right so partial fills read cleanly!)
		var slot_idx := 0
		for ri in range(rows):
			var cz := (grid_d * 0.5 - pitch * 0.5) - float(ri) * pitch
			for ci in range(cols):
				var cx := (-grid_w * 0.5 + pitch * 0.5) + float(ci) * pitch
				if slot_idx < filled:
					# Warm olive-tan fibrous basalt rockwool cube with sculpted top seed-dibble recess!
					var cw := 0.0315
					var ch := 0.0355
					var y0 := 0.0055
					var y1 := y0 + ch
					# Main cube sides + bottom (leaving top recessed around dibble hole)
					var hw := cw * 0.5
					var dh := 0.0052 # central seed dibble square radius
					var dy := y1 - 0.0065
					# 4 outer vertical walls of rockwool cube
					var c_bl0 := xf * Vector3(cx - hw, y0, cz - hw)
					var c_br0 := xf * Vector3(cx + hw, y0, cz - hw)
					var c_fr0 := xf * Vector3(cx + hw, y0, cz + hw)
					var c_fl0 := xf * Vector3(cx - hw, y0, cz + hw)
					var c_bl1 := xf * Vector3(cx - hw, y1, cz - hw)
					var c_br1 := xf * Vector3(cx + hw, y1, cz - hw)
					var c_fr1 := xf * Vector3(cx + hw, y1, cz + hw)
					var c_fl1 := xf * Vector3(cx - hw, y1, cz + hw)
					var rb := xf.basis
					_st_add_quad(st_cubes, c_fl1, c_fr1, c_fr0, c_fl0, rb * Vector3.BACK, true)
					_st_add_quad(st_cubes, c_br1, c_bl1, c_bl0, c_br0, rb * Vector3.FORWARD, true)
					_st_add_quad(st_cubes, c_fr1, c_br1, c_br0, c_fr0, rb * Vector3.RIGHT, true)
					_st_add_quad(st_cubes, c_bl1, c_fl1, c_fl0, c_bl0, rb * Vector3.LEFT, true)
					# Top ring of rockwool cube around the central dibble hole (4 trapezoid panels!)
					var d_bl := xf * Vector3(cx - dh, y1, cz - dh)
					var d_br := xf * Vector3(cx + dh, y1, cz - dh)
					var d_fr := xf * Vector3(cx + dh, y1, cz + dh)
					var d_fl := xf * Vector3(cx - dh, y1, cz + dh)
					var up_n := rb * Vector3.UP
					_st_add_quad(st_cubes, c_bl1, c_br1, d_br, d_bl, up_n, true)
					_st_add_quad(st_cubes, c_br1, c_fr1, d_fr, d_br, up_n, true)
					_st_add_quad(st_cubes, c_fr1, c_fl1, d_fl, d_fr, up_n, true)
					_st_add_quad(st_cubes, c_fl1, c_bl1, d_bl, d_fl, up_n, true)
					# Dark shaded interior seed-dibble pit (4 sloping inner walls + bottom pit)
					var p_bl := xf * Vector3(cx - dh * 0.55, dy, cz - dh * 0.55)
					var p_br := xf * Vector3(cx + dh * 0.55, dy, cz - dh * 0.55)
					var p_fr := xf * Vector3(cx + dh * 0.55, dy, cz + dh * 0.55)
					var p_fl := xf * Vector3(cx - dh * 0.55, dy, cz + dh * 0.55)
					_st_add_quad(st_recess, d_bl, d_br, p_br, p_bl, rb * Vector3.BACK, true)
					_st_add_quad(st_recess, d_fr, d_fl, p_fl, p_fr, rb * Vector3.FORWARD, true)
					_st_add_quad(st_recess, d_br, d_fr, p_fr, p_br, rb * Vector3.LEFT, true)
					_st_add_quad(st_recess, d_fl, d_bl, p_bl, p_fl, rb * Vector3.RIGHT, true)
					_st_add_quad(st_recess, p_bl, p_br, p_fr, p_fl, up_n, true)
				else:
					# Visibly empty dark recessed cell floor + lower inner shadow pocket
					var ew := pitch - wall_t - 0.002
					var eh := ew * 0.5
					var ey := 0.0065
					var rb := xf.basis
					var e0 := xf * Vector3(cx - eh, ey, cz - eh)
					var e1 := xf * Vector3(cx + eh, ey, cz - eh)
					var e2 := xf * Vector3(cx + eh, ey, cz + eh)
					var e3 := xf * Vector3(cx - eh, ey, cz + eh)
					_st_add_quad(st_recess, e0, e1, e2, e3, rb * Vector3.UP, true)
				slot_idx += 1

	var tray_mat := _static_mat("rw_tray_charcoal", Color(0.16, 0.18, 0.21), 0.56, 0.05)
	var recess_mat := _static_mat("rw_recess_dark", Color(0.06, 0.065, 0.075), 0.90, 0.0)
	var label_mat := _static_mat("rw_tray_label", Color(0.84, 0.90, 0.88), 0.42, 0.02)

	var cube_mat: StandardMaterial3D
	if use_basalt:
		cube_mat = get_basalt_wool_plug_material()
	elif _static_mats.has("rw_basalt_cube"):
		cube_mat = _static_mats["rw_basalt_cube"]
	else:
		var rtex := _static_make_rockwool_tex()
		cube_mat = StandardMaterial3D.new()
		cube_mat.albedo_color = Color(0.60, 0.54, 0.38)
		cube_mat.albedo_texture = rtex["albedo"]
		cube_mat.normal_enabled = true
		cube_mat.normal_texture = rtex["normal"]
		cube_mat.normal_scale = 0.55
		cube_mat.uv1_triplanar = true
		cube_mat.uv1_scale = Vector3(22.0, 22.0, 22.0)
		cube_mat.roughness = 0.92
		cube_mat.metallic = 0.0
		_static_mats["rw_basalt_cube"] = cube_mat

	var mi_tray := MeshInstance3D.new()
	mi_tray.name = "TrayBodies"
	mi_tray.mesh = st_tray.commit()
	mi_tray.material_override = tray_mat
	root.add_child(mi_tray)

	var mi_recess := MeshInstance3D.new()
	mi_recess.name = "TrayRecessesAndDibbles"
	mi_recess.mesh = st_recess.commit()
	mi_recess.material_override = recess_mat
	root.add_child(mi_recess)

	if count > 0:
		var mi_cubes := MeshInstance3D.new()
		mi_cubes.name = "RockwoolCubes"
		mi_cubes.mesh = st_cubes.commit()
		mi_cubes.material_override = cube_mat
		root.add_child(mi_cubes)

	var mi_lbl := MeshInstance3D.new()
	mi_lbl.name = "TrayBatchLabels"
	mi_lbl.mesh = st_labels.commit()
	mi_lbl.material_override = label_mat
	root.add_child(mi_lbl)

	return root


static func build_ion_photometer_mesh() -> Node3D:
	## Compact benchtop Multi-Ion Photometer / Colorimetric Ion Analyzer prop.
	## Footprint: 0.296 m W (X) x 0.256 m D (Z) x 0.218 m H (Y), origin at base center y = 0, facing +Z.
	## Features: powder-coated lab-white & anodized slate-grey sloped housing, backlit OLED
	## multi-ion bar graph readout, tactile keypad, recessed optical cuvette chamber with
	## hinged dark-tinted lid + green status LED, and side 4-vial colorimetric reagent rack.
	var root := Node3D.new()
	root.name = "BenchtopIonPhotometer"

	var lab_white := _static_mat("ip_white", Color(0.92, 0.94, 0.96), 0.32, 0.06)
	var slate_alu := _static_mat("ip_slate", Color(0.23, 0.26, 0.31), 0.34, 0.62)
	var dark_bezel := _static_mat("ip_bezel", Color(0.11, 0.13, 0.16), 0.40, 0.12)
	var steel := _static_mat("ip_steel", Color(0.78, 0.81, 0.85), 0.24, 0.82)
	var rubber := _static_mat("ip_rubber", Color(0.12, 0.13, 0.15), 0.82, 0.0)
	var teal_accent := _static_mat("ip_teal", Color(0.14, 0.58, 0.68), 0.36, 0.10)
	var well_dark := _static_mat("ip_well", Color(0.045, 0.055, 0.070), 0.72, 0.08)
	var smoke_lid := _static_mat("ip_smoke_lid", Color(0.12, 0.20, 0.24), 0.12, 0.08, 0.56)
	var clear_glass := _static_mat("ip_glass", Color(0.88, 0.96, 1.0), 0.08, 0.04, 0.34)
	var led_green: StandardMaterial3D
	if _static_mats.has("ip_led_green"):
		led_green = _static_mats["ip_led_green"]
	else:
		led_green = StandardMaterial3D.new()
		led_green.albedo_color = Color(0.22, 0.96, 0.48)
		led_green.emission_enabled = true
		led_green.emission = Color(0.22, 0.96, 0.48)
		led_green.emission_energy_multiplier = 1.85
		led_green.roughness = 0.20
		_static_mats["ip_led_green"] = led_green

	# 1. 4 Rubber Isolation Feet + Anodized Slate Lower Plinth
	for fx in [-0.118, 0.052]:
		for fz in [-0.098, 0.098]:
			_static_add_cyl(root, 0.012, 0.014, 0.009, Vector3(fx, 0.0045, fz), rubber, Vector3.ZERO, 12)
	# Extra support foot under side reagent rack
	_static_add_cyl(root, 0.011, 0.013, 0.009, Vector3(0.116, 0.0045, 0.0), rubber, Vector3.ZERO, 12)

	var main_cx := -0.036
	var main_w := 0.214
	var main_d := 0.244
	_static_add_box(root, Vector3(main_w, 0.030, main_d), Vector3(main_cx, 0.023, 0.0), slate_alu)

	# 2. Powder-Coated Lab-White Sloped Instrument Chassis (sculpted wedge via SurfaceTool)
	var st_body := SurfaceTool.new()
	st_body.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bx0 := main_cx - main_w * 0.5 + 0.004
	var bx1 := main_cx + main_w * 0.5 - 0.004
	var bz_back := -main_d * 0.5 + 0.005
	var bz_mid := 0.012
	var bz_front := main_d * 0.5 - 0.005
	var y_lo := 0.038
	var y_front := 0.072
	var y_top := 0.168
	# Profile points (side view: back-bottom, front-bottom, front-nose, top-front-crest, top-back)
	var p_b0 := Vector3(bx0, y_lo, bz_back)
	var p_f0 := Vector3(bx0, y_lo, bz_front)
	var p_fn := Vector3(bx0, y_front, bz_front)
	var p_tc := Vector3(bx0, y_top, bz_mid)
	var p_tb := Vector3(bx0, y_top, bz_back)
	var q_b0 := Vector3(bx1, y_lo, bz_back)
	var q_f0 := Vector3(bx1, y_lo, bz_front)
	var q_fn := Vector3(bx1, y_front, bz_front)
	var q_tc := Vector3(bx1, y_top, bz_mid)
	var q_tb := Vector3(bx1, y_top, bz_back)
	# Top flat deck, sloped front console face, front nose, back face, bottom
	var slope_n := Vector3(0.0, bz_front - bz_mid, y_top - y_front).normalized()
	_st_add_quad(st_body, p_tb, q_tb, q_tc, p_tc, Vector3.UP, true)
	_st_add_quad(st_body, p_tc, q_tc, q_fn, p_fn, slope_n, true)
	_st_add_quad(st_body, p_fn, q_fn, q_f0, p_f0, Vector3.BACK, true)
	_st_add_quad(st_body, q_tb, p_tb, p_b0, q_b0, Vector3.FORWARD, true)
	_st_add_quad(st_body, p_f0, q_f0, q_b0, p_b0, Vector3.DOWN, true)
	# Left & Right side pentagon faces
	_st_add_quad(st_body, p_tb, p_tc, p_f0, p_b0, Vector3.LEFT, true)
	_st_add_tri(st_body, p_tc, p_fn, p_f0, Vector3.LEFT, true)
	_st_add_quad(st_body, q_tc, q_tb, q_b0, q_f0, Vector3.RIGHT, true)
	_st_add_tri(st_body, q_fn, q_tc, q_f0, Vector3.RIGHT, true)

	var body_mi := MeshInstance3D.new()
	body_mi.name = "SlopedInstrumentBody"
	body_mi.mesh = st_body.commit()
	body_mi.material_override = lab_white
	root.add_child(body_mi)

	# Anodized slate side trim cheeks + teal laboratory branding stripe along nose
	_static_add_box(root, Vector3(0.008, 0.088, 0.145), Vector3(bx0 - 0.002, 0.088, -0.036), slate_alu)
	_static_add_box(root, Vector3(0.008, 0.088, 0.145), Vector3(bx1 + 0.002, 0.088, -0.036), slate_alu)
	_static_add_box(root, Vector3(main_w - 0.012, 0.010, 0.005), Vector3(main_cx, 0.056, bz_front + 0.001), teal_accent)

	# 3. Angled Backlit OLED Readout Screen + Tactile Membrane Keypad on Sloped Front Face
	var slope_angle_rad := atan2(y_top - y_front, bz_front - bz_mid)
	var slope_deg := rad_to_deg(slope_angle_rad) # ~42.5 deg tilt back from vertical
	var console_pivot := Node3D.new()
	console_pivot.name = "FrontConsole"
	console_pivot.position = Vector3(main_cx, (y_top + y_front) * 0.5, (bz_mid + bz_front) * 0.5)
	console_pivot.rotation_degrees = Vector3(-(90.0 - slope_deg), 0.0, 0.0)
	root.add_child(console_pivot)

	# Dark recessed bezel frame
	_static_add_box(console_pivot, Vector3(0.168, 0.118, 0.006), Vector3(0.0, 0.004, 0.001), dark_bezel)
	# Glowing backlit OLED multi-ion bar graph screen
	var oled_mi := MeshInstance3D.new()
	oled_mi.name = "OledMultiIonDisplay"
	var qm := QuadMesh.new()
	qm.size = Vector2(0.148, 0.082)
	oled_mi.mesh = qm
	var oled_mat: StandardMaterial3D
	if _static_mats.has("ip_oled_screen"):
		oled_mat = _static_mats["ip_oled_screen"]
	else:
		var otex := _static_make_photometer_oled_tex()
		oled_mat = StandardMaterial3D.new()
		oled_mat.albedo_texture = otex
		oled_mat.emission_enabled = true
		oled_mat.emission_texture = otex
		oled_mat.emission_energy_multiplier = 1.35
		oled_mat.roughness = 0.14
		oled_mat.metallic = 0.06
		_static_mats["ip_oled_screen"] = oled_mat
	oled_mi.material_override = oled_mat
	oled_mi.position = Vector3(0.0, 0.016, 0.0048)
	console_pivot.add_child(oled_mi)

	# 5 Tactile membrane keypad buttons beneath the OLED screen
	for ki in range(5):
		var kx := -0.056 + float(ki) * 0.028
		var kmat := teal_accent if ki == 4 else (steel if ki == 0 else _static_mat("ip_key", Color(0.32, 0.36, 0.42), 0.45, 0.15))
		_static_add_box(console_pivot, Vector3(0.020, 0.014, 0.005), Vector3(kx, -0.041, 0.0045), kmat)

	# 4. Recessed Optical Cuvette Sample Chamber + Hinged Dark-Tinted Cover Lid + Status LED
	var ch_x := main_cx - 0.010
	var ch_z := -0.052
	# Brushed stainless surround deck plate
	_static_add_box(root, Vector3(0.104, 0.006, 0.090), Vector3(ch_x, y_top + 0.003, ch_z), steel)
	# Dark recessed cylindrical optical cuvette well + seated clear sample cuvette inside
	_static_add_cyl(root, 0.025, 0.025, 0.012, Vector3(ch_x, y_top + 0.005, ch_z), well_dark, Vector3.ZERO, 18)
	_static_add_cyl(root, 0.019, 0.019, 0.014, Vector3(ch_x, y_top + 0.006, ch_z), dark_bezel, Vector3.ZERO, 16)
	_static_add_cyl(root, 0.0105, 0.0105, 0.024, Vector3(ch_x, y_top + 0.014, ch_z), clear_glass, Vector3.ZERO, 12)
	_static_add_cyl(root, 0.009, 0.009, 0.014, Vector3(ch_x, y_top + 0.010, ch_z), _static_mat("ip_sample_liq", Color(0.18, 0.78, 0.88), 0.14, 0.0, 0.72), Vector3.ZERO, 12)

	# Hinged smoked-acrylic optical cover lid (hinged along rear edge, lifted slightly ~22 deg upward for crisp read)
	var lid_hinge := Node3D.new()
	lid_hinge.name = "CuvetteChamberLid"
	lid_hinge.position = Vector3(ch_x, y_top + 0.008, ch_z - 0.042)
	lid_hinge.rotation_degrees = Vector3(-22.0, 0.0, 0.0)
	root.add_child(lid_hinge)
	_static_add_cyl(lid_hinge, 0.005, 0.005, 0.072, Vector3(0.0, 0.0, 0.0), steel, Vector3(0.0, 0.0, 90.0), 10)
	_static_add_box(lid_hinge, Vector3(0.088, 0.010, 0.084), Vector3(0.0, 0.006, 0.042), smoke_lid)
	_static_add_box(lid_hinge, Vector3(0.030, 0.005, 0.010), Vector3(0.0, 0.011, 0.082), slate_alu) # front lift tab

	# Live green analytical-ready status LED right beside optical chamber
	_static_add_cyl(root, 0.0075, 0.0075, 0.005, Vector3(main_cx + 0.068, y_top + 0.0025, ch_z + 0.012), steel, Vector3.ZERO, 12)
	_static_add_cyl(root, 0.005, 0.005, 0.007, Vector3(main_cx + 0.068, y_top + 0.004, ch_z + 0.012), led_green, Vector3.ZERO, 12)

	# Rear vent grille & power rocker switch on back face (-Z)
	_static_add_box(root, Vector3(0.095, 0.042, 0.006), Vector3(main_cx - 0.025, 0.105, bz_back - 0.002), dark_bezel)
	_static_add_box(root, Vector3(0.018, 0.024, 0.010), Vector3(main_cx + 0.062, 0.095, bz_back - 0.003), _static_mat("ip_pwr_red", Color(0.82, 0.20, 0.16), 0.38, 0.05))

	# 5. Side-Mounted 4-Slot Colorimetric Reagent & Sample Vial Rack (+X side, fits within 0.30 m width!)
	var rack_x := 0.110
	_static_add_box(root, Vector3(0.072, 0.016, 0.218), Vector3(rack_x, 0.020, 0.0), slate_alu)
	# Twin stainless standoffs + upper retaining ring bar
	for rz_post in [-0.096, 0.096]:
		_static_add_cyl(root, 0.004, 0.004, 0.056, Vector3(rack_x, 0.054, rz_post), steel, Vector3.ZERO, 8)
	_static_add_box(root, Vector3(0.058, 0.008, 0.208), Vector3(rack_x, 0.078, 0.0), slate_alu)

	# 4 Glass colorimetric reagent vials with color-coded caps: Blue (NO3), Amber (PO4), Red (K), Green (Ca)
	var vial_cfgs := [
		{"z": -0.075, "key": "ip_cap_no3", "col": Color(0.16, 0.52, 0.92), "fill": 0.78},
		{"z": -0.025, "key": "ip_cap_po4", "col": Color(0.92, 0.60, 0.14), "fill": 0.66},
		{"z": 0.025, "key": "ip_cap_k", "col": Color(0.88, 0.22, 0.18), "fill": 0.84},
		{"z": 0.075, "key": "ip_cap_ca", "col": Color(0.20, 0.78, 0.36), "fill": 0.72},
	]
	for vcfg in vial_cfgs:
		var vz: float = float(vcfg["z"])
		var vcol: Color = vcfg["col"]
		var vfill: float = float(vcfg["fill"])
		var cap_mat := _static_mat(String(vcfg["key"]), vcol, 0.36, 0.05)
		var liq_mat := _static_mat(String(vcfg["key"]) + "_liq", vcol.lightened(0.18), 0.12, 0.0, 0.68)
		# Clear glass vial body
		_static_add_cyl(root, 0.0115, 0.0115, 0.072, Vector3(rack_x, 0.064, vz), clear_glass, Vector3.ZERO, 12)
		# Colored reagent liquid inside glass vial
		var liq_h := 0.052 * vfill
		_static_add_cyl(root, 0.0095, 0.0095, liq_h, Vector3(rack_x, 0.031 + liq_h * 0.5, vz), liq_mat, Vector3.ZERO, 10)
		# Narrow vial neck + ribbed color-coded reagent cap
		_static_add_cyl(root, 0.0085, 0.0105, 0.010, Vector3(rack_x, 0.105, vz), clear_glass, Vector3.ZERO, 10)
		_static_add_cyl(root, 0.0105, 0.0105, 0.016, Vector3(rack_x, 0.116, vz), cap_mat, Vector3.ZERO, 12)

	return root


# ==============================================================================
# STYLIZED HAND-DRAWN LAB STICKY NOTES (CURLED POST-IT + SHARPIE MARKER ART)
# ==============================================================================

static func _sticky_tint_color(tint_key: String) -> Color:
	match tint_key.strip_edges().to_lower():
		"mint":
			return Color(0.867, 0.941, 0.604, 1.0) # #ddf09a — starter germination trays
		"peach":
			return Color(0.973, 0.847, 0.533, 1.0) # #f8d888 — DWC buckets & tubs
		"blue", "cyan":
			return Color(0.765, 0.902, 0.961, 1.0)
		"pink", "coral":
			return Color(0.980, 0.788, 0.824, 1.0)
		_:
			return Color(0.965, 0.894, 0.486, 1.0) # #f6e47c — classic Post-it canary yellow (racks)


static func _sticky_build_curled_meshes(size_m: Vector2) -> Dictionary:
	var key := "%d_%d" % [roundi(size_m.x * 1000.0), roundi(size_m.y * 1000.0)]
	if _sticky_note_mesh_cache.has(key):
		return _sticky_note_mesh_cache[key]

	# 4x4 gently curled Post-it sheet: top adhered flat at z=0.0005, bottom lifts gracefully toward +Z (~1 mm thick)
	var segs := 4
	var w := maxf(0.02, size_m.x)
	var h := maxf(0.02, size_m.y)
	var thick := 0.0011
	var curl_max := h * 0.112
	var front_grid: Array = []
	var back_grid: Array = []
	var uv_grid: Array = []

	for iy in range(segs + 1):
		var v := float(iy) / float(segs) # 0 = top adhered edge, 1 = curled bottom edge
		var py := lerpf(h * 0.5, -h * 0.5, v)
		var lift_t := clampf((v - 0.30) / 0.70, 0.0, 1.0)
		var base_curl := pow(lift_t, 2.05) * curl_max
		var f_row: Array[Vector3] = []
		var b_row: Array[Vector3] = []
		var uv_row: Array[Vector2] = []
		for ix in range(segs + 1):
			var u := float(ix) / float(segs) # 0 = left (-X), 1 = right (+X)
			var px := lerpf(-w * 0.5, w * 0.5, u)
			var edge_s := absf(u - 0.5) * 2.0
			# Subtle extra corner lift (slightly stronger on bottom-right corner like a finger peeled it)
			var corner_lift := pow(edge_s, 1.7) * lift_t * (h * 0.026) + (u * lift_t * h * 0.014)
			var pz := 0.0012 + base_curl + corner_lift
			f_row.append(Vector3(px, py, pz))
			b_row.append(Vector3(px, py, pz - thick))
			uv_row.append(Vector2(u, v))
		front_grid.append(f_row)
		back_grid.append(b_row)
		uv_grid.append(uv_row)

	var st_front := SurfaceTool.new()
	st_front.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_back := SurfaceTool.new()
	st_back.begin(Mesh.PRIMITIVE_TRIANGLES)

	for iy in range(segs):
		for ix in range(segs):
			var f00: Vector3 = front_grid[iy][ix]
			var f10: Vector3 = front_grid[iy][ix + 1]
			var f11: Vector3 = front_grid[iy + 1][ix + 1]
			var f01: Vector3 = front_grid[iy + 1][ix]
			var u00: Vector2 = uv_grid[iy][ix]
			var u10: Vector2 = uv_grid[iy][ix + 1]
			var u11: Vector2 = uv_grid[iy + 1][ix + 1]
			var u01: Vector2 = uv_grid[iy + 1][ix]
			_st_add_quad(st_front, f00, f10, f11, f01, Vector3.BACK, false, u00, u10, u11, u01)

			var b00: Vector3 = back_grid[iy][ix]
			var b10: Vector3 = back_grid[iy][ix + 1]
			var b11: Vector3 = back_grid[iy + 1][ix + 1]
			var b01: Vector3 = back_grid[iy + 1][ix]
			_st_add_quad(st_back, b10, b00, b01, b11, Vector3.FORWARD, false, u10, u00, u01, u11)

	# 4 thin paper edges (~1.1 mm cardstock thickness) so the curled note reads cleanly from side angles
	for ix in range(segs):
		_st_add_quad(st_back, back_grid[0][ix], back_grid[0][ix + 1], front_grid[0][ix + 1], front_grid[0][ix], Vector3.UP, false)
		_st_add_quad(st_back, front_grid[segs][ix], front_grid[segs][ix + 1], back_grid[segs][ix + 1], back_grid[segs][ix], Vector3.DOWN, false)
	for iy in range(segs):
		_st_add_quad(st_back, back_grid[iy][0], front_grid[iy][0], front_grid[iy + 1][0], back_grid[iy + 1][0], Vector3.LEFT, false)
		_st_add_quad(st_back, front_grid[iy][segs], back_grid[iy][segs], back_grid[iy + 1][segs], front_grid[iy + 1][segs], Vector3.RIGHT, false)

	st_front.generate_normals()
	st_back.generate_normals()
	var res := {
		"front": st_front.commit(),
		"back": st_back.commit(),
	}
	_sticky_note_mesh_cache[key] = res
	return res


static func _sn_blend_px(img: Image, x: int, y: int, col: Color, alpha: float) -> void:
	if x < 0 or x >= 256 or y < 0 or y >= 256 or alpha <= 0.004:
		return
	var a := clampf(alpha * col.a, 0.0, 1.0)
	var dst := img.get_pixel(x, y)
	var out := Color(
		dst.r + (col.r - dst.r) * a,
		dst.g + (col.g - dst.g) * a,
		dst.b + (col.b - dst.b) * a,
		1.0
	)
	img.set_pixel(x, y, out)


static func _sn_draw_disc(img: Image, c: Vector2, r: float, col: Color, alpha_mult: float = 1.0) -> void:
	var x0 := maxi(0, int(floorf(c.x - r - 1.5)))
	var x1 := mini(255, int(ceilf(c.x + r + 1.5)))
	var y0 := maxi(0, int(floorf(c.y - r - 1.5)))
	var y1 := mini(255, int(ceilf(c.y + r + 1.5)))
	for y in range(y0, y1 + 1):
		var dy := float(y) + 0.5 - c.y
		for x in range(x0, x1 + 1):
			var dx := float(x) + 0.5 - c.x
			var dist := sqrt(dx * dx + dy * dy)
			if dist < r + 1.0:
				var cov := clampf((r + 0.65 - dist) / 1.25, 0.0, 1.0) * alpha_mult
				if cov > 0.004:
					_sn_blend_px(img, x, y, col, cov)


static func _sn_smooth_polyline(pts: Array[Vector2], closed: bool = false) -> Array[Vector2]:
	## Single Chaikin corner-smoothing pass so hand-drawn Sharpie curves & doodles stay silky organic!
	if pts.size() < 3:
		return pts
	var out: Array[Vector2] = []
	if closed:
		var n := pts.size() - 1
		if n < 3:
			return pts
		for i in range(n):
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[(i + 1) % n]
			out.append(a.lerp(b, 0.24))
			out.append(a.lerp(b, 0.76))
		out.append(out[0])
		return out
	out.append(pts[0])
	for i in range(pts.size() - 1):
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		if i > 0:
			out.append(a.lerp(b, 0.25))
		if i < pts.size() - 2:
			out.append(a.lerp(b, 0.75))
	out.append(pts[pts.size() - 1])
	return out


static func _sn_draw_stroke(img: Image, p0: Vector2, p1: Vector2, radius: float, col: Color, seed_f: float, wobble: float = 0.70) -> void:
	## Smooth anti-aliased felt-tip Sharpie stroke with organic hand curvature & rich even ink saturation.
	var diff := p1 - p0
	var length := diff.length()
	if length < 0.25:
		_sn_draw_disc(img, p0, radius, col, 0.98)
		return
	var perp := Vector2(-diff.y, diff.x) / length
	var bow := sin(seed_f * 7.31 + p0.x * 0.19 + p0.y * 0.13) * wobble * minf(1.25, length / 16.0)
	var mid := (p0 + p1) * 0.5 + perp * bow
	var x0 := maxi(0, int(floorf(minf(minf(p0.x, p1.x), mid.x) - radius - 2.0)))
	var x1 := mini(255, int(ceilf(maxf(maxf(p0.x, p1.x), mid.x) + radius + 2.0)))
	var y0 := maxi(0, int(floorf(minf(minf(p0.y, p1.y), mid.y) - radius - 2.0)))
	var y1 := mini(255, int(ceilf(maxf(maxf(p0.y, p1.y), mid.y) + radius + 2.0)))

	var segs: Array[Vector2] = [p0, p0.lerp(mid, 0.5).lerp(mid.lerp(p1, 0.5), 0.5), p1]
	for y in range(y0, y1 + 1):
		var py := float(y) + 0.5
		for x in range(x0, x1 + 1):
			var px := float(x) + 0.5
			var pt := Vector2(px, py)
			var best_d := 9999.0
			var best_t := 0.5
			for si in range(2):
				var sa: Vector2 = segs[si]
				var sb: Vector2 = segs[si + 1]
				var ab := sb - sa
				var ab_len2 := maxf(0.001, ab.length_squared())
				var t := clampf((pt - sa).dot(ab) / ab_len2, 0.0, 1.0)
				var d := pt.distance_to(sa + ab * t)
				if d < best_d:
					best_d = d
					best_t = (float(si) + t) * 0.5
			var local_r := radius * (0.97 + 0.06 * sin(best_t * PI))
			if best_d < local_r + 1.05:
				var cov := clampf((local_r + 0.62 - best_d) / 1.25, 0.0, 1.0)
				_sn_blend_px(img, x, y, col, cov)


static func _sn_draw_polyline(img: Image, pts: Array[Vector2], radius: float, col: Color, seed_f: float, wobble: float = 0.55, smooth: bool = false) -> void:
	var use_pts := pts
	if smooth and pts.size() >= 3:
		var is_closed := pts[0].distance_to(pts[pts.size() - 1]) < 1.5
		use_pts = _sn_smooth_polyline(pts, is_closed)
	# Single-pass distance-to-polyline rendering eliminates any joint-overlap darkening spots!
	if use_pts.size() < 2:
		return
	var min_x := 256.0
	var max_x := 0.0
	var min_y := 256.0
	var max_y := 0.0
	for p in use_pts:
		min_x = minf(min_x, p.x)
		max_x = maxf(max_x, p.x)
		min_y = minf(min_y, p.y)
		max_y = maxf(max_y, p.y)
	# Apply gentle deterministic felt-tip hand wobble to intermediate points
	var jpts: Array[Vector2] = []
	for i in range(use_pts.size()):
		var p: Vector2 = use_pts[i]
		if wobble > 0.01 and i > 0 and i < use_pts.size() - 1:
			var jx := sin(seed_f * 5.13 + float(i) * 2.41) * wobble * 0.55
			var jy := cos(seed_f * 3.77 + float(i) * 1.93) * wobble * 0.55
			p += Vector2(jx, jy)
		jpts.append(p)
	var x0 := maxi(0, int(floorf(min_x - radius - 2.0)))
	var x1 := mini(255, int(ceilf(max_x + radius + 2.0)))
	var y0 := maxi(0, int(floorf(min_y - radius - 2.0)))
	var y1 := mini(255, int(ceilf(max_y + radius + 2.0)))
	var n_segs := jpts.size() - 1
	for y in range(y0, y1 + 1):
		var py := float(y) + 0.5
		for x in range(x0, x1 + 1):
			var px := float(x) + 0.5
			var pt := Vector2(px, py)
			var best_d := 9999.0
			for si in range(n_segs):
				var sa: Vector2 = jpts[si]
				var sb: Vector2 = jpts[si + 1]
				var ab := sb - sa
				var ab_len2 := maxf(0.0001, ab.length_squared())
				var t := clampf((pt - sa).dot(ab) / ab_len2, 0.0, 1.0)
				var d := pt.distance_to(sa + ab * t)
				if d < best_d:
					best_d = d
			if best_d < radius + 1.05:
				var cov := clampf((radius + 0.60 - best_d) / 1.20, 0.0, 1.0)
				_sn_blend_px(img, x, y, col, cov)


static func _sn_glyph_strokes(ch: String) -> Array:
	## Hand-lettered rounded Sharpie marker strokes in normalized [0..1] x [0..1] (y=0 top, y=1 bottom).
	match ch:
		"A":
			return [
				[Vector2(0.08, 0.98), Vector2(0.48, 0.04), Vector2(0.92, 0.98)],
				[Vector2(0.22, 0.64), Vector2(0.78, 0.60)],
			]
		"B":
			return [
				[Vector2(0.14, 0.05), Vector2(0.14, 0.96)],
				[Vector2(0.14, 0.06), Vector2(0.66, 0.06), Vector2(0.84, 0.18), Vector2(0.80, 0.38), Vector2(0.62, 0.48), Vector2(0.14, 0.49)],
				[Vector2(0.58, 0.48), Vector2(0.84, 0.58), Vector2(0.88, 0.78), Vector2(0.72, 0.95), Vector2(0.14, 0.96)],
			]
		"C":
			return [
				[Vector2(0.88, 0.22), Vector2(0.68, 0.05), Vector2(0.36, 0.06), Vector2(0.14, 0.26), Vector2(0.12, 0.72), Vector2(0.34, 0.95), Vector2(0.68, 0.95), Vector2(0.90, 0.78)],
			]
		"D":
			return [
				[Vector2(0.14, 0.05), Vector2(0.14, 0.96)],
				[Vector2(0.14, 0.06), Vector2(0.60, 0.08), Vector2(0.86, 0.28), Vector2(0.88, 0.68), Vector2(0.64, 0.93), Vector2(0.14, 0.96)],
			]
		"E":
			return [
				[Vector2(0.84, 0.06), Vector2(0.16, 0.07), Vector2(0.15, 0.95), Vector2(0.86, 0.94)],
				[Vector2(0.16, 0.49), Vector2(0.72, 0.48)],
			]
		"F":
			return [
				[Vector2(0.86, 0.06), Vector2(0.16, 0.07), Vector2(0.15, 0.96)],
				[Vector2(0.16, 0.49), Vector2(0.72, 0.48)],
			]
		"G":
			return [
				[Vector2(0.86, 0.20), Vector2(0.64, 0.05), Vector2(0.32, 0.07), Vector2(0.12, 0.30), Vector2(0.12, 0.72), Vector2(0.34, 0.95), Vector2(0.70, 0.94), Vector2(0.88, 0.76), Vector2(0.88, 0.52), Vector2(0.54, 0.52)],
			]
		"H":
			return [
				[Vector2(0.15, 0.05), Vector2(0.15, 0.96)],
				[Vector2(0.85, 0.05), Vector2(0.85, 0.96)],
				[Vector2(0.15, 0.50), Vector2(0.85, 0.48)],
			]
		"I":
			return [
				[Vector2(0.24, 0.07), Vector2(0.76, 0.06)],
				[Vector2(0.50, 0.07), Vector2(0.50, 0.94)],
				[Vector2(0.22, 0.95), Vector2(0.78, 0.94)],
			]
		"J":
			return [
				[Vector2(0.26, 0.07), Vector2(0.82, 0.06)],
				[Vector2(0.64, 0.07), Vector2(0.64, 0.74), Vector2(0.48, 0.95), Vector2(0.24, 0.92), Vector2(0.12, 0.74)],
			]
		"K":
			return [
				[Vector2(0.16, 0.05), Vector2(0.16, 0.96)],
				[Vector2(0.84, 0.06), Vector2(0.18, 0.54)],
				[Vector2(0.36, 0.44), Vector2(0.88, 0.96)],
			]
		"L":
			return [
				[Vector2(0.18, 0.05), Vector2(0.17, 0.94), Vector2(0.86, 0.93)],
			]
		"M":
			return [
				[Vector2(0.10, 0.96), Vector2(0.14, 0.06), Vector2(0.50, 0.58), Vector2(0.86, 0.06), Vector2(0.90, 0.96)],
			]
		"N":
			return [
				[Vector2(0.15, 0.96), Vector2(0.15, 0.06), Vector2(0.84, 0.95), Vector2(0.85, 0.05)],
			]
		"O":
			return [
				[Vector2(0.50, 0.05), Vector2(0.80, 0.14), Vector2(0.90, 0.48), Vector2(0.80, 0.85), Vector2(0.50, 0.96), Vector2(0.20, 0.85), Vector2(0.10, 0.48), Vector2(0.20, 0.14), Vector2(0.50, 0.05)],
			]
		"P":
			return [
				[Vector2(0.16, 0.96), Vector2(0.16, 0.06), Vector2(0.66, 0.06), Vector2(0.86, 0.20), Vector2(0.84, 0.42), Vector2(0.64, 0.54), Vector2(0.16, 0.55)],
			]
		"Q":
			return [
				[Vector2(0.50, 0.05), Vector2(0.80, 0.15), Vector2(0.88, 0.50), Vector2(0.76, 0.84), Vector2(0.48, 0.95), Vector2(0.18, 0.83), Vector2(0.10, 0.48), Vector2(0.20, 0.15), Vector2(0.50, 0.05)],
				[Vector2(0.58, 0.72), Vector2(0.92, 0.99)],
			]
		"R":
			return [
				[Vector2(0.16, 0.96), Vector2(0.16, 0.06), Vector2(0.66, 0.06), Vector2(0.86, 0.20), Vector2(0.82, 0.42), Vector2(0.62, 0.52), Vector2(0.16, 0.53)],
				[Vector2(0.48, 0.52), Vector2(0.88, 0.96)],
			]
		"S":
			return [
				[Vector2(0.84, 0.18), Vector2(0.64, 0.05), Vector2(0.32, 0.06), Vector2(0.14, 0.22), Vector2(0.22, 0.42), Vector2(0.74, 0.55), Vector2(0.88, 0.74), Vector2(0.70, 0.94), Vector2(0.32, 0.95), Vector2(0.12, 0.80)],
			]
		"T":
			return [
				[Vector2(0.08, 0.07), Vector2(0.92, 0.06)],
				[Vector2(0.50, 0.07), Vector2(0.49, 0.96)],
			]
		"U":
			return [
				[Vector2(0.14, 0.06), Vector2(0.14, 0.72), Vector2(0.32, 0.94), Vector2(0.68, 0.94), Vector2(0.86, 0.72), Vector2(0.86, 0.06)],
			]
		"V":
			return [
				[Vector2(0.10, 0.06), Vector2(0.50, 0.96), Vector2(0.90, 0.06)],
			]
		"W":
			return [
				[Vector2(0.06, 0.06), Vector2(0.26, 0.95), Vector2(0.50, 0.44), Vector2(0.74, 0.95), Vector2(0.94, 0.06)],
			]
		"X":
			return [
				[Vector2(0.12, 0.06), Vector2(0.88, 0.96)],
				[Vector2(0.88, 0.06), Vector2(0.12, 0.96)],
			]
		"Y":
			return [
				[Vector2(0.10, 0.06), Vector2(0.50, 0.52), Vector2(0.90, 0.06)],
				[Vector2(0.50, 0.52), Vector2(0.49, 0.96)],
			]
		"Z":
			return [
				[Vector2(0.12, 0.07), Vector2(0.88, 0.06), Vector2(0.12, 0.94), Vector2(0.90, 0.94)],
			]
		"0":
			return [
				[Vector2(0.50, 0.05), Vector2(0.78, 0.16), Vector2(0.86, 0.50), Vector2(0.78, 0.84), Vector2(0.50, 0.95), Vector2(0.22, 0.84), Vector2(0.14, 0.50), Vector2(0.22, 0.16), Vector2(0.50, 0.05)],
				[Vector2(0.26, 0.78), Vector2(0.74, 0.22)],
			]
		"1":
			return [
				[Vector2(0.26, 0.24), Vector2(0.52, 0.06), Vector2(0.52, 0.95)],
				[Vector2(0.24, 0.95), Vector2(0.80, 0.95)],
			]
		"2":
			return [
				[Vector2(0.16, 0.26), Vector2(0.36, 0.06), Vector2(0.70, 0.07), Vector2(0.86, 0.24), Vector2(0.78, 0.48), Vector2(0.14, 0.94), Vector2(0.88, 0.94)],
			]
		"3":
			return [
				[Vector2(0.18, 0.16), Vector2(0.44, 0.05), Vector2(0.76, 0.12), Vector2(0.84, 0.30), Vector2(0.64, 0.46), Vector2(0.38, 0.48)],
				[Vector2(0.62, 0.48), Vector2(0.86, 0.62), Vector2(0.82, 0.84), Vector2(0.54, 0.96), Vector2(0.24, 0.92), Vector2(0.14, 0.80)],
			]
		"4":
			return [
				[Vector2(0.70, 0.96), Vector2(0.70, 0.06), Vector2(0.12, 0.64), Vector2(0.90, 0.62)],
			]
		"5":
			return [
				[Vector2(0.82, 0.06), Vector2(0.22, 0.07), Vector2(0.18, 0.44), Vector2(0.58, 0.40), Vector2(0.84, 0.56), Vector2(0.82, 0.82), Vector2(0.54, 0.96), Vector2(0.22, 0.92), Vector2(0.14, 0.80)],
			]
		"6":
			return [
				[Vector2(0.78, 0.12), Vector2(0.46, 0.06), Vector2(0.20, 0.26), Vector2(0.14, 0.64), Vector2(0.30, 0.94), Vector2(0.68, 0.94), Vector2(0.86, 0.74), Vector2(0.74, 0.50), Vector2(0.38, 0.48), Vector2(0.16, 0.62)],
			]
		"7":
			return [
				[Vector2(0.14, 0.07), Vector2(0.88, 0.06), Vector2(0.36, 0.96)],
			]
		"8":
			return [
				[Vector2(0.50, 0.48), Vector2(0.22, 0.36), Vector2(0.20, 0.16), Vector2(0.50, 0.05), Vector2(0.80, 0.16), Vector2(0.78, 0.36), Vector2(0.50, 0.48), Vector2(0.18, 0.62), Vector2(0.16, 0.84), Vector2(0.50, 0.96), Vector2(0.84, 0.84), Vector2(0.82, 0.62), Vector2(0.50, 0.48)],
			]
		"9":
			return [
				[Vector2(0.84, 0.38), Vector2(0.62, 0.52), Vector2(0.26, 0.48), Vector2(0.14, 0.28), Vector2(0.30, 0.06), Vector2(0.68, 0.06), Vector2(0.86, 0.28), Vector2(0.82, 0.72), Vector2(0.56, 0.95), Vector2(0.24, 0.92)],
			]
		"#":
			return [
				[Vector2(0.34, 0.08), Vector2(0.24, 0.94)],
				[Vector2(0.74, 0.08), Vector2(0.64, 0.94)],
				[Vector2(0.10, 0.36), Vector2(0.90, 0.34)],
				[Vector2(0.08, 0.68), Vector2(0.88, 0.66)],
			]
		"-":
			return [
				[Vector2(0.18, 0.52), Vector2(0.82, 0.50)],
			]
		"+":
			return [
				[Vector2(0.16, 0.52), Vector2(0.84, 0.50)],
				[Vector2(0.50, 0.20), Vector2(0.50, 0.84)],
			]
		"/":
			return [
				[Vector2(0.82, 0.08), Vector2(0.18, 0.94)],
			]
		":":
			return [
				[Vector2(0.48, 0.28), Vector2(0.52, 0.32)],
				[Vector2(0.48, 0.74), Vector2(0.52, 0.78)],
			]
		".":
			return [
				[Vector2(0.46, 0.86), Vector2(0.54, 0.90)],
			]
		"·", "•":
			return [
				[Vector2(0.46, 0.48), Vector2(0.54, 0.52)],
			]
		"!":
			return [
				[Vector2(0.50, 0.06), Vector2(0.50, 0.68)],
				[Vector2(0.48, 0.88), Vector2(0.52, 0.92)],
			]
		"(":
			return [
				[Vector2(0.68, 0.06), Vector2(0.36, 0.30), Vector2(0.34, 0.70), Vector2(0.68, 0.95)],
			]
		")":
			return [
				[Vector2(0.32, 0.06), Vector2(0.64, 0.30), Vector2(0.66, 0.70), Vector2(0.32, 0.95)],
			]
		"&":
			return [
				[Vector2(0.84, 0.92), Vector2(0.24, 0.32), Vector2(0.26, 0.12), Vector2(0.54, 0.06), Vector2(0.68, 0.22), Vector2(0.16, 0.66), Vector2(0.28, 0.92), Vector2(0.62, 0.90), Vector2(0.88, 0.58)],
			]
		_:
			return []


static func _sn_char_width_ratio(ch: String) -> float:
	match ch:
		" ":
			return 0.52
		"I", "1", "!", ".", ":", "·", "•":
			return 0.58
		"M", "W":
			return 1.12
		"-", "(", ")":
			return 0.64
		_:
			return 0.86


static func _sn_draw_marker_text(
	img: Image,
	text_raw: String,
	center_x: float,
	top_y: float,
	char_h: float,
	max_w: float,
	stroke_r: float,
	ink_col: Color,
	align_left: bool = false,
	left_x: float = 16.0,
	seed_base: float = 1.0
) -> float:
	## Renders organic hand-lettered Sharpie marker text and returns total rendered pixel width.
	var txt := text_raw.strip_edges().to_upper()
	if txt == "":
		return 0.0
	var gap_ratio := 0.22
	var total_units := 0.0
	for i in range(txt.length()):
		var ch := txt.substr(i, 1)
		total_units += _sn_char_width_ratio(ch)
		if i < txt.length() - 1:
			total_units += gap_ratio

	var base_char_w := char_h * 0.64
	var raw_w := total_units * base_char_w
	var scale_x := 1.0
	if raw_w > max_w and raw_w > 1.0:
		scale_x = max_w / raw_w
	var eff_h := char_h * clampf(lerpf(scale_x, 1.0, 0.45), 0.62, 1.0)
	var eff_w := base_char_w * scale_x
	var eff_r := maxf(1.85, stroke_r * clampf(lerpf(scale_x, 1.0, 0.55), 0.68, 1.0))
	var actual_w := total_units * eff_w
	var cur_x := left_x if align_left else (center_x - actual_w * 0.5)
	var y_center_off := (char_h - eff_h) * 0.5

	for i in range(txt.length()):
		var ch := txt.substr(i, 1)
		var cw := _sn_char_width_ratio(ch) * eff_w
		var strokes := _sn_glyph_strokes(ch)
		if not strokes.is_empty():
			# Subtle hand-written baseline bounce & gentle per-letter slant
			var ch_seed := seed_base + float(i) * 3.17 + float(ch.unicode_at(0)) * 0.13
			var y_bounce := sin(ch_seed * 2.4) * 1.65
			var slant := sin(ch_seed * 1.7 + 0.5) * 0.055
			var gy := top_y + y_center_off + y_bounce
			if ch == "·" or ch == "•":
				_sn_draw_disc(img, Vector2(cur_x + cw * 0.5, gy + eff_h * 0.50), eff_r * 1.25, ink_col, 0.95)
			elif ch == ".":
				_sn_draw_disc(img, Vector2(cur_x + cw * 0.5, gy + eff_h * 0.88), eff_r * 1.15, ink_col, 0.95)
			elif ch == ":":
				_sn_draw_disc(img, Vector2(cur_x + cw * 0.5, gy + eff_h * 0.30), eff_r * 1.05, ink_col, 0.95)
				_sn_draw_disc(img, Vector2(cur_x + cw * 0.5, gy + eff_h * 0.78), eff_r * 1.05, ink_col, 0.95)
			else:
				for si in range(strokes.size()):
					var raw_pts: Array = strokes[si]
					var pts: Array[Vector2] = []
					for p_v in raw_pts:
						var p: Vector2 = p_v
						var sx := cur_x + p.x * cw + (0.5 - p.y) * eff_h * slant
						var sy := gy + p.y * eff_h
						pts.append(Vector2(sx, sy))
					var is_curved_glyph := ch in ["B", "C", "D", "G", "J", "O", "P", "Q", "R", "S", "U", "0", "2", "3", "5", "6", "8", "9", "(", ")", "&"]
					_sn_draw_polyline(img, pts, eff_r, ink_col, ch_seed + float(si) * 2.1, 0.50, is_curved_glyph)
		cur_x += cw + gap_ratio * eff_w
	return actual_w


static func _sn_draw_botanical_doodle(img: Image, header_upper: String, tint_key: String, ink: Color) -> void:
	## Charming hand-sketched corner botanical icon in upper-right corner (cx=216, cy=59).
	var cx := 214.0
	var cy := 58.0
	if header_upper.find("TOMATO") >= 0:
		# Hand-sketched plump cherry tomato with red marker wash + dark Sharpie outline + green 5-pt star calyx!
		var red_wash := Color(0.86, 0.22, 0.16, 0.72)
		var grn_cal := Color(0.16, 0.48, 0.18, 0.95)
		_sn_draw_disc(img, Vector2(cx, cy + 5.0), 17.5, red_wash, 0.80)
		var ring: Array[Vector2] = []
		for k in range(13):
			var a := (float(k) / 12.0) * TAU
			var rx := 18.5 + sin(a * 2.0) * 1.0
			var ry := 16.5
			ring.append(Vector2(cx + cos(a) * rx, cy + 5.0 + sin(a) * ry))
		_sn_draw_polyline(img, ring, 2.3, ink, 4.1, 0.4, true)
		# Cute specular highlight crescent
		_sn_draw_polyline(img, [Vector2(cx - 10.0, cy - 1.0), Vector2(cx - 7.0, cy - 6.0), Vector2(cx - 1.0, cy - 7.5)], 1.9, Color(0.99, 0.96, 0.88, 0.85), 2.2, 0.2, true)
		# Tiny green star calyx & curved stem
		var ctop := Vector2(cx, cy - 10.0)
		_sn_draw_stroke(img, ctop, ctop + Vector2(2.0, -10.0), 2.2, grn_cal, 1.1, 0.5)
		for sa in [-2.6, -1.9, -1.2, -0.5, 0.2]:
			_sn_draw_stroke(img, ctop, ctop + Vector2(cos(sa) * 10.0, sin(sa) * 5.0 + 3.0), 1.9, grn_cal, sa, 0.3)
	elif header_upper.find("POTATO") >= 0:
		# Hand-sketched lumpy Norland potato with warm earthy-rose wash + dark Sharpie outline + curved eye dimples!
		var pot_wash := Color(0.74, 0.38, 0.28, 0.70)
		_sn_draw_disc(img, Vector2(cx - 6.0, cy + 3.0), 14.0, pot_wash, 0.78)
		_sn_draw_disc(img, Vector2(cx + 7.0, cy + 5.0), 13.0, pot_wash, 0.78)
		var ring: Array[Vector2] = [
			Vector2(cx - 21.0, cy + 3.0),
			Vector2(cx - 16.0, cy - 10.0),
			Vector2(cx - 2.0, cy - 12.0),
			Vector2(cx + 13.0, cy - 8.0),
			Vector2(cx + 21.0, cy + 5.0),
			Vector2(cx + 14.0, cy + 16.0),
			Vector2(cx - 3.0, cy + 17.0),
			Vector2(cx - 17.0, cy + 13.0),
			Vector2(cx - 21.0, cy + 3.0),
		]
		_sn_draw_polyline(img, ring, 2.3, ink, 5.2, 0.4, true)
		# Cute little potato "eye" crescents
		for ep in [Vector2(cx - 9.0, cy - 1.0), Vector2(cx + 4.0, cy + 1.0), Vector2(cx - 2.0, cy + 9.0), Vector2(cx + 10.0, cy + 9.0)]:
			_sn_draw_polyline(img, [ep + Vector2(-3.5, 1.0), ep + Vector2(0.0, -1.5), ep + Vector2(3.5, 1.0)], 1.6, ink, ep.x, 0.15, true)
	elif header_upper.find("LETTUCE") >= 0:
		# Hand-sketched ruffled butterhead lettuce leaf with green wash + curved midrib & lateral veins!
		var grn_wash := Color(0.32, 0.68, 0.26, 0.68)
		_sn_draw_disc(img, Vector2(cx, cy + 1.0), 15.5, grn_wash, 0.76)
		_sn_draw_disc(img, Vector2(cx - 8.0, cy - 4.0), 10.0, grn_wash, 0.68)
		_sn_draw_disc(img, Vector2(cx + 8.0, cy - 3.0), 10.0, grn_wash, 0.68)
		var leaf_out: Array[Vector2] = [
			Vector2(cx - 2.0, cy + 19.0),
			Vector2(cx - 16.0, cy + 10.0),
			Vector2(cx - 19.0, cy - 5.0),
			Vector2(cx - 9.0, cy - 16.0),
			Vector2(cx + 2.0, cy - 18.0),
			Vector2(cx + 14.0, cy - 12.0),
			Vector2(cx + 19.0, cy + 2.0),
			Vector2(cx + 11.0, cy + 15.0),
			Vector2(cx - 2.0, cy + 19.0),
		]
		_sn_draw_polyline(img, leaf_out, 2.2, ink, 3.1, 0.4, true)
		_sn_draw_stroke(img, Vector2(cx - 2.0, cy + 20.0), Vector2(cx + 1.0, cy - 11.0), 2.1, ink, 1.3, 0.4)
		_sn_draw_stroke(img, Vector2(cx - 1.0, cy + 8.0), Vector2(cx - 11.0, cy + 1.0), 1.6, ink, 2.3, 0.3)
		_sn_draw_stroke(img, Vector2(cx - 0.5, cy + 5.0), Vector2(cx + 10.0, cy - 2.0), 1.6, ink, 3.3, 0.3)
		_sn_draw_stroke(img, Vector2(cx + 0.0, cy - 2.0), Vector2(cx - 9.0, cy - 9.0), 1.5, ink, 4.3, 0.3)
	elif header_upper.find("TRAY") >= 0 or header_upper.find("PLUG") >= 0 or header_upper.find("GERM") >= 0 or header_upper.find("SEED") >= 0 or tint_key == "mint":
		# Hand-sketched cute baby two-leaf sprout emerging from a little square rockwool plug!
		var grn_wash := Color(0.24, 0.62, 0.24, 0.78)
		var plug_wash := Color(0.62, 0.52, 0.34, 0.65)
		# Tiny rockwool cube base
		for py in range(int(cy + 8.0), int(cy + 20.0)):
			for px in range(int(cx - 10.0), int(cx + 10.0)):
				_sn_blend_px(img, px, py, plug_wash, 0.65)
		_sn_draw_polyline(img, [
			Vector2(cx - 10.0, cy + 8.0),
			Vector2(cx + 10.0, cy + 8.0),
			Vector2(cx + 9.0, cy + 20.0),
			Vector2(cx - 9.0, cy + 20.0),
			Vector2(cx - 10.0, cy + 8.0),
		], 2.0, ink, 6.2, 0.3, false)
		# Stem & twin rounded cotyledon leaves
		_sn_draw_stroke(img, Vector2(cx, cy + 8.0), Vector2(cx, cy - 8.0), 2.3, ink, 1.4, 0.4)
		_sn_draw_disc(img, Vector2(cx - 10.0, cy - 10.0), 7.5, grn_wash, 0.85)
		_sn_draw_disc(img, Vector2(cx + 10.0, cy - 11.0), 7.5, grn_wash, 0.85)
		_sn_draw_polyline(img, [Vector2(cx, cy - 6.0), Vector2(cx - 12.0, cy - 16.0), Vector2(cx - 18.0, cy - 8.0), Vector2(cx - 6.0, cy - 3.0), Vector2(cx, cy - 6.0)], 2.0, ink, 2.2, 0.3, true)
		_sn_draw_polyline(img, [Vector2(cx, cy - 7.0), Vector2(cx + 12.0, cy - 17.0), Vector2(cx + 18.0, cy - 9.0), Vector2(cx + 6.0, cy - 4.0), Vector2(cx, cy - 7.0)], 2.0, ink, 3.2, 0.3, true)
	else:
		# Generic charming botanical 3-leaf sprig doodle (for MIXED / custom notes)
		var grn_wash := Color(0.28, 0.64, 0.28, 0.72)
		_sn_draw_stroke(img, Vector2(cx - 2.0, cy + 18.0), Vector2(cx + 2.0, cy - 14.0), 2.2, ink, 1.9, 0.6)
		_sn_draw_disc(img, Vector2(cx + 2.0, cy - 13.0), 7.5, grn_wash, 0.80)
		_sn_draw_disc(img, Vector2(cx - 10.0, cy - 1.0), 7.0, grn_wash, 0.76)
		_sn_draw_disc(img, Vector2(cx + 12.0, cy + 2.0), 7.0, grn_wash, 0.76)
		_sn_draw_polyline(img, [Vector2(cx + 2.0, cy - 6.0), Vector2(cx - 4.0, cy - 15.0), Vector2(cx + 3.0, cy - 21.0), Vector2(cx + 9.0, cy - 14.0), Vector2(cx + 2.0, cy - 6.0)], 1.9, ink, 2.7, 0.3, true)
		_sn_draw_polyline(img, [Vector2(cx, cy + 3.0), Vector2(cx - 12.0, cy - 7.0), Vector2(cx - 16.0, cy + 2.0), Vector2(cx - 5.0, cy + 6.0), Vector2(cx, cy + 3.0)], 1.9, ink, 3.7, 0.3, true)
		_sn_draw_polyline(img, [Vector2(cx + 1.0, cy + 5.0), Vector2(cx + 14.0, cy - 4.0), Vector2(cx + 17.0, cy + 5.0), Vector2(cx + 6.0, cy + 9.0), Vector2(cx + 1.0, cy + 5.0)], 1.9, ink, 4.7, 0.3, true)


static func _render_sticky_note_image(header_text: String, date_text: String, sub_text: String, tint_key: String) -> Image:
	var sz := 256
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var base := _sticky_tint_color(tint_key)

	# 1. Warm tactile Post-it paper background: subtle fiber grain, adhesive top band & soft edge vignette
	for y in range(sz):
		var fy := float(y) / float(sz)
		var adh_dim := 0.935 if y < 28 else (0.90 if y == 28 else 1.0)
		# Subtle bottom-curl lighting gradient
		var curl_shade := 1.0 - maxf(0.0, (fy - 0.72) / 0.28) * 0.055
		var edge_y := minf(float(y), float(sz - 1 - y))
		for x in range(sz):
			var edge_x := minf(float(x), float(sz - 1 - x))
			var edge_d := minf(edge_x, edge_y)
			var vig := 1.0 if edge_d >= 10.0 else lerpf(0.89, 1.0, edge_d / 10.0)
			var h := sin(float(x) * 12.9898 + float(y) * 78.233) * 43758.5453
			var g := h - floorf(h)
			var grain := 0.975 + g * 0.045
			var m := adh_dim * curl_shade * vig * grain
			img.set_pixel(x, y, Color(
				clampf(base.r * m, 0.0, 1.0),
				clampf(base.g * m, 0.0, 1.0),
				clampf(base.b * m, 0.0, 1.0),
				1.0
			))

	var ink_main := Color(0.102, 0.133, 0.204, 0.96) # #1a2234 deep navy-charcoal Sharpie
	var ink_sub := Color(0.155, 0.205, 0.305, 0.92)  # slightly softer slate-navy Sharpie
	var ink_accent := Color(0.16, 0.34, 0.44, 0.84)  # hand-drawn squiggle underline ink

	var hdr := header_text.strip_edges()
	var dt := date_text.strip_edges()
	var sub := sub_text.strip_edges()

	# 2. Top Line: Bold Hand-Lettered Header + Squiggly Underline + Corner Botanical Doodle
	if hdr != "":
		var hdr_w := _sn_draw_marker_text(img, hdr, 100.0, 38.0, 34.0, 162.0, 2.9, ink_main, true, 16.0, 1.3)
		# Hand-drawn squiggly marker underline beneath the header
		var sq_x0 := 16.0
		var sq_x1 := clampf(sq_x0 + hdr_w + 6.0, 74.0, 182.0)
		var sq_pts: Array[Vector2] = []
		var sq_steps := 14
		for si in range(sq_steps + 1):
			var t := float(si) / float(sq_steps)
			var sx := lerpf(sq_x0, sq_x1, t)
			var sy := 81.0 + sin(t * TAU * 3.0 + 0.4) * 2.4 + t * 1.1
			sq_pts.append(Vector2(sx, sy))
		_sn_draw_polyline(img, sq_pts, 2.2, ink_accent, 7.1, 0.35)
		_sn_draw_botanical_doodle(img, hdr.to_upper(), tint_key, ink_main)

	# 3. Middle Hero Line: Bold Easy-to-Read Start Date / Sol Stamp (auto-sized for 1-2m readability!)
	if dt != "":
		var dlen := dt.length()
		var hero_h := 56.0
		var hero_r := 3.9
		var hero_y := 112.0 if sub != "" else 124.0
		if dlen > 12:
			hero_h = 34.0
			hero_r = 2.8
			hero_y = 122.0 if sub != "" else 132.0
		elif dlen > 7:
			hero_h = 44.0
			hero_r = 3.3
			hero_y = 116.0 if sub != "" else 128.0
		_sn_draw_marker_text(img, dt, 128.0, hero_y, hero_h, 224.0, hero_r, ink_main, false, 16.0, 3.9)

	# 4. Bottom Line: Smaller Sharpie Context Note (e.g. "14 SITES", "14 PLUGS", "FLUSH #2")
	if sub != "":
		# Faint hand-drawn divider dash above subtext
		_sn_draw_stroke(img, Vector2(56.0, 184.0), Vector2(200.0, 183.0), 1.4, Color(ink_sub.r, ink_sub.g, ink_sub.b, 0.34), 9.2, 0.6)
		var sub_col := Color(0.68, 0.16, 0.14, 0.94) if sub.to_upper().find("FLUSH") >= 0 else ink_sub
		_sn_draw_marker_text(img, sub, 128.0, 194.0, 30.0, 222.0, 2.55, sub_col, false, 16.0, 6.7)

	img.generate_mipmaps()
	return img


static func build_sticky_note_node(note_name: String = "StickyNote", size_m: Vector2 = Vector2(0.088, 0.088)) -> Node3D:
	## Builds a physical 3D curled lab Post-it sticky note (origin at note center, front face +Z,
	## ~1.1 mm thick with a gently curled bottom edge + translucent frosted top lab masking tape).
	## Zero shadow-atlas & GI cost; starts visible=false until populated via update_sticky_note_node().
	var root := Node3D.new()
	root.name = note_name
	root.visible = false

	var paper_pivot := Node3D.new()
	paper_pivot.name = "PaperPivot"
	root.add_child(paper_pivot)

	var meshes := _sticky_build_curled_meshes(size_m)

	var front_mat := StandardMaterial3D.new()
	front_mat.albedo_color = Color.WHITE
	front_mat.roughness = 0.86
	front_mat.metallic = 0.0
	front_mat.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX

	var back_mat := StandardMaterial3D.new()
	back_mat.albedo_color = _sticky_tint_color("yellow")
	back_mat.roughness = 0.88
	back_mat.metallic = 0.0

	var front_mi := MeshInstance3D.new()
	front_mi.name = "PaperFront"
	front_mi.mesh = meshes["front"]
	front_mi.material_override = front_mat
	front_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	front_mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	paper_pivot.add_child(front_mi)

	var back_mi := MeshInstance3D.new()
	back_mi.name = "PaperBack"
	back_mi.mesh = meshes["back"]
	back_mi.material_override = back_mat
	back_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	back_mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	paper_pivot.add_child(back_mi)

	# Translucent frosted lab masking-tape strip holding the top edge onto Martian lab gear
	var tape_mat: StandardMaterial3D
	if _static_mats.has("sticky_masking_tape"):
		tape_mat = _static_mats["sticky_masking_tape"]
	else:
		tape_mat = StandardMaterial3D.new()
		tape_mat.albedo_color = Color(0.95, 0.94, 0.87, 0.54)
		tape_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		tape_mat.roughness = 0.34
		tape_mat.metallic = 0.02
		tape_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_static_mats["sticky_masking_tape"] = tape_mat

	var tape_mi := MeshInstance3D.new()
	tape_mi.name = "MaskingTape"
	var tape_key := "tape_%d_%d" % [roundi(size_m.x * 10000.0), roundi(size_m.y * 10000.0)]
	var tbm: BoxMesh
	if _sticky_note_mesh_cache.has(tape_key):
		tbm = _sticky_note_mesh_cache[tape_key] as BoxMesh
	else:
		tbm = BoxMesh.new()
		tbm.size = Vector3(size_m.x * 0.46, size_m.y * 0.145, 0.0007)
		_sticky_note_mesh_cache[tape_key] = tbm
	tape_mi.mesh = tbm
	tape_mi.material_override = tape_mat
	tape_mi.position = Vector3(size_m.x * 0.015, size_m.y * 0.485, 0.0018)
	tape_mi.rotation_degrees = Vector3(0.0, 0.0, 2.6)
	tape_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tape_mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	paper_pivot.add_child(tape_mi)

	return root


static func update_sticky_note_node(
	note: Node3D,
	header_text: String,
	date_text: String,
	sub_text: String = "",
	tint_key: String = "yellow",
	seed_id: String = ""
) -> void:
	## Populates a sticky note with a cached 256x256 hand-drawn Sharpie texture + organic +/-4.5 deg Z-tilt.
	## Calling repeatedly with unchanged text/tint is an O(1) instant no-op (zero allocations!).
	if note == null:
		return
	var hdr := header_text.strip_edges()
	var dt := date_text.strip_edges()
	if hdr == "" and dt == "":
		note.visible = false
		return
	note.visible = true

	var pivot := note.get_node_or_null("PaperPivot") as Node3D
	if pivot != null:
		var eff_seed := seed_id if seed_id != "" else (hdr + "|" + dt)
		if String(note.get_meta("sticky_seed_id", "__unset__")) != eff_seed:
			var h01 := _pheno_hash01(eff_seed, 31)
			pivot.rotation_degrees.z = lerpf(-4.5, 4.5, h01)
			note.set_meta("sticky_seed_id", eff_seed)

	var key := "%s|%s|%s|%s" % [tint_key, hdr, dt, sub_text.strip_edges()]
	if String(note.get_meta("sticky_last_key", "")) == key:
		return

	var tex: ImageTexture = _sticky_note_tex_cache.get(key, null) as ImageTexture
	if tex == null:
		var img := _render_sticky_note_image(hdr, dt, sub_text, tint_key)
		tex = ImageTexture.create_from_image(img)
		_sticky_note_tex_cache[key] = tex

	if pivot != null:
		var front_mi := pivot.get_node_or_null("PaperFront") as MeshInstance3D
		if front_mi != null and front_mi.material_override is StandardMaterial3D:
			(front_mi.material_override as StandardMaterial3D).albedo_texture = tex
		var back_mi := pivot.get_node_or_null("PaperBack") as MeshInstance3D
		if back_mi != null and back_mi.material_override is StandardMaterial3D:
			(back_mi.material_override as StandardMaterial3D).albedo_color = _sticky_tint_color(tint_key)
	note.set_meta("sticky_last_key", key)


func _ensure_leaf_mesh() -> ArrayMesh:
	if _leaf_mesh != null:
		return _leaf_mesh
	# Sculpted cupped butterhead lettuce leaf blade (origin at petiole base, grows outward +Z and arches up +Y)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs_l := 6
	var segs_w := 4
	var grid: Array = []
	for il in range(segs_l + 1):
		var v := float(il) / float(segs_l) # 0 at base, 1 at ruffled tip
		# Broad paddle-shaped butterhead silhouette
		var half_w := (0.012 + 0.056 * pow(sin(v * PI * 0.86), 0.75)) * (1.0 - 0.12 * v * v)
		var z_pos := v * 0.145
		var arch_y := sin(v * PI * 0.78) * 0.042 + v * 0.025
		var row: Array = []
		for iw in range(segs_w + 1):
			var u := float(iw) / float(segs_w) # 0..1 across width
			var s := (u - 0.5) * 2.0           # -1..+1
			var x_pos := s * half_w
			# Cupped cross-section + gentle butterhead ruffle near tip
			var cup := (1.0 - s * s) * (-0.014 * sin(v * PI))
			var ruffle := sin(s * 5.0 + v * 9.0) * 0.0055 * pow(v, 1.5)
			row.append([Vector3(x_pos, arch_y + cup + ruffle, z_pos), Vector2(u, v)])
		grid.append(row)

	for il in range(segs_l):
		for iw in range(segs_w):
			var p00 = grid[il][iw]
			var p10 = grid[il + 1][iw]
			var p11 = grid[il + 1][iw + 1]
			var p01 = grid[il][iw + 1]
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p10[1]); st.add_vertex(p10[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p01[1]); st.add_vertex(p01[0])
	st.generate_normals()
	_leaf_mesh = st.commit()
	return _leaf_mesh


func _append_leaf_blade(
	st: SurfaceTool,
	xform: Transform3D,
	v_min: float = 0.0,
	v_max: float = 1.0,
	ruffle_mult: float = 1.0,
	cup_mult: float = 1.0,
	reflex_tip: float = 0.0
) -> void:
	## Sculpted ruffled Waldmann's Green butterhead leaf blade with broad obovate paddle
	## silhouette, cupped central midrib trough, crisp multi-harmonic butterhead margin ruffles,
	## and optional gentle reflexed outer tip drape.
	var segs_l := 6
	var segs_w := 5
	var grid: Array = []
	for il in range(segs_l + 1):
		var v := lerpf(v_min, v_max, float(il) / float(segs_l))
		var half_w := (0.011 + 0.062 * pow(sin(v * PI * 0.88), 0.68)) * (1.0 - 0.08 * v * v)
		var z_pos := v * 0.148
		var arch_y := sin(v * PI * 0.78) * 0.044 + v * 0.024
		if reflex_tip > 0.0 and v > 0.52:
			var rt := (v - 0.52) / 0.48
			arch_y -= reflex_tip * rt * rt
		var row: Array = []
		for iw in range(segs_w + 1):
			var u := float(iw) / float(segs_w)
			var s := (u - 0.5) * 2.0
			var x_pos := s * half_w
			var cup := (1.0 - s * s) * (-0.0155 * cup_mult * sin(v * PI))
			# Scalloped butterhead ruffle concentrated near the outer margins & distal crest
			var margin_w := 0.30 + 0.70 * (s * s)
			var ruffle := (sin(s * 5.8 + v * 11.5) * 0.0068 + cos(s * 9.5 - v * 15.0) * 0.0024) * pow(v, 1.35) * margin_w * ruffle_mult
			var p := xform * Vector3(x_pos, arch_y + cup + ruffle, z_pos)
			row.append([p, Vector2(u, v)])
		grid.append(row)
	for il in range(segs_l):
		for iw in range(segs_w):
			var p00 = grid[il][iw]
			var p10 = grid[il + 1][iw]
			var p11 = grid[il + 1][iw + 1]
			var p01 = grid[il][iw + 1]
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p10[1]); st.add_vertex(p10[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p01[1]); st.add_vertex(p01[0])


func _ensure_rosette_meshes() -> void:
	if _outer_whorl_mesh != null:
		return
	# 1. Outer reflexed & mid cupped whorls (16 deeply-ruffled butterhead leaves -> mobile N/Mg/K/P diagnostics)
	var st_out := SurfaceTool.new()
	st_out.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w in [
		{"count": 8, "pitch": 16.0, "scale": 1.06, "y": 0.004, "phase": 0.0, "ruffle": 1.30, "cup": 1.05, "reflex": 0.022},
		{"count": 8, "pitch": 38.0, "scale": 0.84, "y": 0.013, "phase": 0.39, "ruffle": 1.10, "cup": 1.25, "reflex": 0.006},
	]:
		var cnt: int = int(w["count"])
		for i in range(cnt):
			var yaw := (float(i) / float(cnt)) * TAU + float(w["phase"]) + sin(float(i) * 2.1) * 0.09
			var b := Basis.from_euler(Vector3(-deg_to_rad(float(w["pitch"]) + sin(float(i) * 1.7) * 3.0), yaw, 0.0))
			var sc := float(w["scale"]) * (0.94 + 0.12 * (0.5 + 0.5 * cos(float(i) * 2.3)))
			var xf := Transform3D(b.scaled(Vector3(sc, sc, sc)), Vector3(0.0, float(w["y"]), 0.0))
			_append_leaf_blade(st_out, xf, 0.0, 1.0, float(w["ruffle"]), float(w["cup"]), float(w["reflex"]))
	st_out.generate_normals()
	_outer_whorl_mesh = st_out.commit()
	_mesh_cache["lettuce_outer_whorl"] = _outer_whorl_mesh

	# 2. Inner cupped head whorl (7 upright cupped leaves, base 0..0.74 -> immobile Fe diagnostics)
	var st_in := SurfaceTool.new()
	st_in.begin(Mesh.PRIMITIVE_TRIANGLES)
	# 3. Inner head leaf tips (distal 0.70..1.00 of inner leaves -> crisp immobile Ca necrotic tipburn!)
	var st_tip := SurfaceTool.new()
	st_tip.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(7):
		var yaw := (float(i) / 7.0) * TAU + 0.78
		var b := Basis.from_euler(Vector3(-deg_to_rad(58.0 + float(i % 2) * 5.0), yaw, 0.0))
		var sc := 0.62 - float(i % 2) * 0.04
		var xf := Transform3D(b.scaled(Vector3(sc, sc, sc)), Vector3(0.0, 0.021, 0.0))
		_append_leaf_blade(st_in, xf, 0.0, 0.74, 0.95, 1.45, 0.0)
		_append_leaf_blade(st_tip, xf, 0.70, 1.00, 1.15, 1.45, 0.0)
	st_in.generate_normals()
	_inner_whorl_mesh = st_in.commit()
	_mesh_cache["lettuce_inner_whorl"] = _inner_whorl_mesh
	st_tip.generate_normals()
	_inner_tips_mesh = st_tip.commit()
	_mesh_cache["lettuce_inner_tips"] = _inner_tips_mesh

	# 4. Compact luminous lime-yellow butterhead heart nestled in the center (6 tightly folded heart leaves!)
	var st_heart := SurfaceTool.new()
	st_heart.begin(Mesh.PRIMITIVE_TRIANGLES)
	for hw in [
		{"count": 3, "pitch": 73.0, "scale": 0.43, "y": 0.025, "phase": 0.35},
		{"count": 3, "pitch": 82.0, "scale": 0.30, "y": 0.030, "phase": 1.40},
	]:
		var hcnt: int = int(hw["count"])
		for i in range(hcnt):
			var yaw := (float(i) / float(hcnt)) * TAU + float(hw["phase"])
			var b := Basis.from_euler(Vector3(-deg_to_rad(float(hw["pitch"])), yaw, 0.0))
			var sc := float(hw["scale"])
			var xf := Transform3D(b.scaled(Vector3(sc, sc, sc)), Vector3(0.0, float(hw["y"]), 0.0))
			_append_leaf_blade(st_heart, xf, 0.0, 0.95, 0.80, 1.85, 0.0)
	st_heart.generate_normals()
	_lettuce_heart_mesh = st_heart.commit()
	_mesh_cache["lettuce_heart"] = _lettuce_heart_mesh

	# 5. Fibrous root tuft visible around the lower collar/inspection gap (white -> tan -> slimy brown Pythium!)
	var st_root := SurfaceTool.new()
	st_root.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ri in range(8):
		var ang := (float(ri) / 8.0) * TAU + 0.2
		var rx := cos(ang) * 0.017
		var rz := sin(ang) * 0.017
		var r_end := Vector3(cos(ang) * 0.032, -0.022, sin(ang) * 0.032)
		var r_top := Vector3(rx, 0.004, rz)
		var side := Vector3(-sin(ang), 0.0, cos(ang)) * 0.0028
		st_root.add_vertex(r_top - side)
		st_root.add_vertex(r_top + side)
		st_root.add_vertex(r_end + side * 0.35)
		st_root.add_vertex(r_top - side)
		st_root.add_vertex(r_end + side * 0.35)
		st_root.add_vertex(r_end - side * 0.35)
	st_root.generate_normals()
	_root_tuft_mesh = st_root.commit()
	_mesh_cache["root_tuft"] = _root_tuft_mesh


func _ensure_dwc_root_mass_mesh() -> ArrayMesh:
	if _dwc_root_mass_mesh != null:
		return _dwc_root_mass_mesh
	# Dense cascading branching root mass dangling below DWC net-pots / potato baskets
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ri in range(18):
		var ang := (float(ri) / 18.0) * TAU + sin(float(ri) * 1.7) * 0.14
		var r0 := 0.014 + float(ri % 3) * 0.011
		var len_y := 0.085 + float((ri * 5) % 4) * 0.022
		var p0 := Vector3(cos(ang) * r0, -0.004, sin(ang) * r0)
		var p1 := Vector3(cos(ang + 0.12) * (r0 + 0.016), -len_y * 0.48, sin(ang + 0.12) * (r0 + 0.016))
		var p2 := Vector3(cos(ang - 0.10) * (r0 + 0.008), -len_y, sin(ang - 0.10) * (r0 + 0.008))
		var side0 := Vector3(-sin(ang), 0.0, cos(ang)) * 0.0032
		var side1 := Vector3(-sin(ang + 0.12), 0.0, cos(ang + 0.12)) * 0.0020
		var side2 := Vector3(-sin(ang - 0.10), 0.0, cos(ang - 0.10)) * 0.0008
		st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(p0 - side0)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(p0 + side0)
		st.set_uv(Vector2(1.0, 0.5)); st.add_vertex(p1 + side1)
		st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(p0 - side0)
		st.set_uv(Vector2(1.0, 0.5)); st.add_vertex(p1 + side1)
		st.set_uv(Vector2(0.0, 0.5)); st.add_vertex(p1 - side1)
		st.set_uv(Vector2(0.0, 0.5)); st.add_vertex(p1 - side1)
		st.set_uv(Vector2(1.0, 0.5)); st.add_vertex(p1 + side1)
		st.set_uv(Vector2(1.0, 1.0)); st.add_vertex(p2 + side2)
		st.set_uv(Vector2(0.0, 0.5)); st.add_vertex(p1 - side1)
		st.set_uv(Vector2(1.0, 1.0)); st.add_vertex(p2 + side2)
		st.set_uv(Vector2(0.0, 1.0)); st.add_vertex(p2 - side2)
	st.generate_normals()
	_dwc_root_mass_mesh = st.commit()
	_mesh_cache["dwc_root_mass"] = _dwc_root_mass_mesh
	return _dwc_root_mass_mesh


func _append_serrated_tomato_leaflet(st: SurfaceTool, xform: Transform3D, length_m: float, half_w_m: float) -> void:
	# Pointed deeply-serrated Solanum lycopersicum leaflet with V-midrib fold & arched apex
	var segs_l := 6
	var grid: Array = []
	for il in range(segs_l + 1):
		var v := float(il) / float(segs_l)
		var env := pow(sin(v * PI), 0.70) * (1.0 - 0.26 * v)
		var serration := 1.0 + 0.36 * sin(v * 6.0 * PI) * sin(v * PI)
		var hw := maxf(0.0005, half_w_m * env * serration)
		var z_p := v * length_m
		var y_arch := sin(v * PI * 0.85) * length_m * 0.14 - v * v * length_m * 0.13
		var p_l := xform * Vector3(-hw, y_arch + hw * 0.24, z_p)
		var p_m := xform * Vector3(0.0, y_arch - hw * 0.09, z_p)
		var p_r := xform * Vector3(hw, y_arch + hw * 0.24, z_p)
		grid.append([[p_l, Vector2(0.0, v)], [p_m, Vector2(0.5, v)], [p_r, Vector2(1.0, v)]])
	for il in range(segs_l):
		for iw in range(2):
			var p00 = grid[il][iw]
			var p10 = grid[il + 1][iw]
			var p11 = grid[il + 1][iw + 1]
			var p01 = grid[il][iw + 1]
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p10[1]); st.add_vertex(p10[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p01[1]); st.add_vertex(p01[0])


func _append_tomato_pinnate_leaf(st_leaf: SurfaceTool, st_stem: SurfaceTool, xform: Transform3D, total_len: float, pairs: int = 3) -> void:
	# Compound odd-pinnate tomato leaf: slender arched rachis + opposite pairs of serrated leaflets + terminal leaflet
	var rachis_len := total_len * 0.68
	var r_p0 := xform * Vector3.ZERO
	var r_p1 := xform * Vector3(0.0, rachis_len * 0.14, rachis_len * 0.52)
	var r_p2 := xform * Vector3(0.0, rachis_len * 0.04, rachis_len)
	_st_add_tube(st_stem, r_p0, r_p1, 0.0024, 0.0018, 5)
	_st_add_tube(st_stem, r_p1, r_p2, 0.0018, 0.0012, 5)
	# Terminal pointed serrated leaflet
	var term_xf := xform * Transform3D(Basis.from_euler(Vector3(deg_to_rad(14.0), 0.0, 0.0)), Vector3(0.0, rachis_len * 0.04, rachis_len))
	_append_serrated_tomato_leaflet(st_leaf, term_xf, total_len * 0.46, total_len * 0.185)
	# Opposite pairs of lateral serrated leaflets branching off rachis
	for pi in range(pairs):
		var t := lerpf(0.24, 0.84, float(pi) / maxf(1.0, float(pairs - 1)))
		var pz := rachis_len * t
		var py := rachis_len * (0.14 * sin(t * PI) + 0.04 * t)
		var l_scale := lerpf(0.72, 1.04, sin(t * PI * 0.85))
		var ll := total_len * 0.38 * l_scale
		var lhw := total_len * 0.155 * l_scale
		for side in [-1.0, 1.0]:
			var lb := Basis.from_euler(Vector3(deg_to_rad(10.0), side * deg_to_rad(56.0), side * deg_to_rad(14.0)))
			var lxf := xform * Transform3D(lb, Vector3(side * 0.003, py, pz))
			_append_serrated_tomato_leaflet(st_leaf, lxf, ll, lhw)


func _append_star_flower(
	st_petals: SurfaceTool,
	st_cones: SurfaceTool,
	pos: Vector3,
	dir_euler: Vector3,
	petal_len: float,
	petal_hw: float,
	cone_len: float,
	fused_cup: bool = false
) -> void:
	# 5-pointed Solanaceae star blossom (reflexed yellow petals for tomato; fused pale lavender-white star for potato)
	var b := Basis.from_euler(dir_euler)
	var xf := Transform3D(b, pos)
	var n_petals := 5
	for pi in range(n_petals):
		var a := (float(pi) / float(n_petals)) * TAU
		var a_l := a - TAU / (float(n_petals) * 2.0)
		var a_r := a + TAU / (float(n_petals) * 2.0)
		var c0 := xf * Vector3(0.0, 0.0, 0.0)
		var mid_r := petal_len * (0.58 if fused_cup else 0.44)
		var lift := petal_len * (0.16 if fused_cup else -0.18)
		var p_l := xf * Vector3(cos(a_l) * mid_r * (0.95 if fused_cup else 0.58), lift * 0.6, sin(a_l) * mid_r * (0.95 if fused_cup else 0.58))
		var p_r := xf * Vector3(cos(a_r) * mid_r * (0.95 if fused_cup else 0.58), lift * 0.6, sin(a_r) * mid_r * (0.95 if fused_cup else 0.58))
		var tip := xf * Vector3(cos(a) * petal_len, lift, sin(a) * petal_len)
		# Double-sided petal diamond so blossoms read clearly from above & below
		var up_n := b * Vector3.UP
		_st_add_tri(st_petals, c0, p_l, tip, up_n, false)
		_st_add_tri(st_petals, c0, tip, p_r, up_n, false)
		_st_add_tri(st_petals, c0, tip, p_l, -up_n, false)
		_st_add_tri(st_petals, c0, p_r, tip, -up_n, false)
	# Protruding golden-yellow central fused anther cone
	_st_add_tube(st_cones, xf * Vector3(0.0, 0.0, 0.0), xf * Vector3(0.0, cone_len, 0.0), petal_hw * 0.42, petal_hw * 0.14, 6, false, true)


func _ensure_tomato_meshes() -> void:
	if _tomato_stem_mesh != null:
		return
	var st_stem := SurfaceTool.new()
	st_stem.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_out := SurfaceTool.new()
	st_out.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_in := SurfaceTool.new()
	st_in.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_fl_p := SurfaceTool.new()
	st_fl_p.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_fl_c := SurfaceTool.new()
	st_fl_c.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_fr := SurfaceTool.new()
	st_fr.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_fr_late := SurfaceTool.new()
	st_fr_late.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_cal := SurfaceTool.new()
	st_cal.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_ber := SurfaceTool.new()
	st_ber.begin(Mesh.PRIMITIVE_TRIANGLES)

	# 1. Sturdy woody-green central stem with natural organic S-curve + basal collar
	var spine: Array[Vector3] = [
		Vector3(0.0, -0.004, 0.0),
		Vector3(0.004, 0.068, 0.003),
		Vector3(-0.003, 0.142, -0.004),
		Vector3(0.003, 0.212, 0.002),
		Vector3(0.0, 0.272, 0.0),
	]
	var spine_r: Array[float] = [0.0124, 0.0102, 0.0084, 0.0066, 0.0046]
	for si in range(spine.size() - 1):
		_st_add_tube(st_stem, spine[si], spine[si + 1], spine_r[si], spine_r[si + 1], 8, si == 0, si == spine.size() - 2)

	# 6 Woody-green lateral bush branches fanning out across 3 tiers
	var branch_defs := [
		[Vector3(0.003, 0.062, 0.002), Vector3(0.068, 0.115, 0.036), 0.0064, 0.0035],
		[Vector3(-0.001, 0.074, -0.002), Vector3(-0.064, 0.128, -0.038), 0.0062, 0.0035],
		[Vector3(0.002, 0.112, 0.001), Vector3(-0.036, 0.172, 0.068), 0.0058, 0.0033],
		[Vector3(-0.002, 0.126, -0.003), Vector3(0.042, 0.184, -0.064), 0.0058, 0.0033],
		[Vector3(0.001, 0.174, 0.001), Vector3(0.056, 0.236, -0.022), 0.0050, 0.0029],
		[Vector3(-0.001, 0.186, -0.001), Vector3(-0.054, 0.244, 0.026), 0.0050, 0.0029],
	]
	for bd in branch_defs:
		_st_add_tube(st_stem, bd[0], bd[1], float(bd[2]), float(bd[3]), 6, false, true)

	# 2. Compound Pinnate Serrated Foliage (12 outer/lower leaves + 6 upright young crown leaves)
	var outer_leaf_cfgs := [
		[Vector3(0.003, 0.066, 0.002), 0.20, 14.0, 0.148, 3],
		[Vector3(-0.002, 0.078, -0.002), 2.30, 16.0, 0.148, 3],
		[Vector3(0.001, 0.088, 0.003), 4.40, 12.0, 0.142, 3],
		[Vector3(0.048, 0.105, 0.026), 0.72, 22.0, 0.140, 3],
		[Vector3(-0.046, 0.115, -0.028), 3.85, 24.0, 0.140, 3],
		[Vector3(-0.024, 0.148, 0.046), 1.75, 26.0, 0.134, 3],
		[Vector3(0.028, 0.158, -0.044), 5.05, 26.0, 0.134, 3],
		[Vector3(0.055, 0.125, 0.028), 5.85, 18.0, 0.128, 2],
		[Vector3(-0.052, 0.136, -0.026), 2.90, 20.0, 0.128, 2],
		[Vector3(0.002, 0.165, 0.002), 1.15, 30.0, 0.126, 2],
		[Vector3(0.026, 0.188, 0.038), 0.35, 28.0, 0.120, 2],
		[Vector3(-0.028, 0.194, -0.036), 3.45, 28.0, 0.120, 2],
	]
	for lc in outer_leaf_cfgs:
		var lb := Basis.from_euler(Vector3(-deg_to_rad(float(lc[2])), float(lc[1]), 0.0))
		_append_tomato_pinnate_leaf(st_out, st_stem, Transform3D(lb, lc[0]), float(lc[3]), int(lc[4]))

	var inner_leaf_cfgs := [
		[Vector3(0.036, 0.214, -0.014), 0.45, 36.0, 0.110, 2],
		[Vector3(-0.036, 0.222, 0.016), 3.60, 38.0, 0.110, 2],
		[Vector3(0.002, 0.236, 0.004), 1.95, 46.0, 0.100, 2],
		[Vector3(-0.002, 0.242, -0.004), 4.95, 48.0, 0.100, 2],
		[Vector3(0.001, 0.258, 0.001), 0.90, 58.0, 0.084, 2],
		[Vector3(-0.001, 0.260, -0.001), 4.10, 60.0, 0.084, 2],
	]
	for ic in inner_leaf_cfgs:
		var ib := Basis.from_euler(Vector3(-deg_to_rad(float(ic[2])), float(ic[1]), 0.0))
		_append_tomato_pinnate_leaf(st_in, st_stem, Transform3D(ib, ic[0]), float(ic[3]), int(ic[4]))

	# 3. Yellow 5-Petal Star Flowers on upper flowering trusses (visible mid-growth & reflowering)
	var flower_cfgs := [
		[Vector3(0.074, 0.254, 0.032), Vector3(deg_to_rad(32.0), 0.4, deg_to_rad(-24.0))],
		[Vector3(0.094, 0.238, 0.048), Vector3(deg_to_rad(42.0), 0.8, deg_to_rad(-30.0))],
		[Vector3(-0.076, 0.260, -0.030), Vector3(deg_to_rad(-28.0), 3.4, deg_to_rad(28.0))],
		[Vector3(-0.092, 0.244, -0.046), Vector3(deg_to_rad(-38.0), 3.9, deg_to_rad(24.0))],
		[Vector3(-0.030, 0.274, 0.078), Vector3(deg_to_rad(44.0), 1.6, deg_to_rad(14.0))],
		[Vector3(0.034, 0.278, -0.074), Vector3(deg_to_rad(-44.0), 4.8, deg_to_rad(-14.0))],
		[Vector3(0.022, 0.298, 0.024), Vector3(deg_to_rad(20.0), 0.9, deg_to_rad(-16.0))],
		[Vector3(-0.024, 0.294, -0.020), Vector3(deg_to_rad(-18.0), 3.8, deg_to_rad(18.0))],
	]
	for fc in flower_cfgs:
		var fpos: Vector3 = fc[0]
		_append_star_flower(st_fl_p, st_fl_c, fpos, fc[1], 0.0155, 0.0046, 0.0080, false)
		_st_add_tube(st_cal, fpos + Vector3(0.0, 0.002, 0.0), fpos * Vector3(0.75, 0.95, 0.75), 0.0012, 0.0014, 4)

	# 4. 14 Glossy Hanging Cherry Tomatoes in 4 Natural Trusses (8 primary + 6 late-ripening distal berries
	#    for lifelike scarlet + amber-orange + breaker ripening clusters, each with a 5-pt dark-green star calyx!)
	#    Item format: [pos, radius, has_ber, is_late_ripening]
	var trusses := [
		{
			"anchor": Vector3(0.056, 0.148, 0.028),
			"fruits": [
				[Vector3(0.090, 0.122, 0.050), 0.0215, true, false],
				[Vector3(0.112, 0.092, 0.072), 0.0195, true, false],
				[Vector3(0.074, 0.082, 0.082), 0.0180, true, true],
				[Vector3(0.102, 0.148, 0.014), 0.0175, false, true],
			],
		},
		{
			"anchor": Vector3(-0.054, 0.156, -0.030),
			"fruits": [
				[Vector3(-0.088, 0.128, -0.052), 0.0210, true, false],
				[Vector3(-0.110, 0.096, -0.068), 0.0195, true, false],
				[Vector3(-0.070, 0.086, -0.084), 0.0180, true, true],
				[Vector3(-0.100, 0.152, -0.012), 0.0175, false, true],
			],
		},
		{
			"anchor": Vector3(-0.028, 0.184, 0.056),
			"fruits": [
				[Vector3(-0.050, 0.154, 0.092), 0.0205, true, false],
				[Vector3(-0.016, 0.128, 0.108), 0.0190, true, false],
				[Vector3(-0.068, 0.114, 0.080), 0.0175, true, true],
			],
		},
		{
			"anchor": Vector3(0.032, 0.192, -0.054),
			"fruits": [
				[Vector3(0.056, 0.162, -0.090), 0.0205, true, false],
				[Vector3(0.022, 0.136, -0.106), 0.0190, true, false],
				[Vector3(0.074, 0.122, -0.076), 0.0175, false, true],
			],
		},
	]
	for tr in trusses:
		var anc: Vector3 = tr["anchor"]
		var prev_p := anc
		for fitem in tr["fruits"]:
			var fpos: Vector3 = fitem[0]
			var fr: float = float(fitem[1])
			var has_ber: bool = bool(fitem[2])
			var is_late: bool = bool(fitem[3])
			var f_radii := Vector3(fr, fr * 0.90, fr)
			# Plump oblate cherry tomato with subtle top stem-shoulder dimple
			_st_add_organic_ellipsoid(st_fr_late if is_late else st_fr, fpos, f_radii, 12, 7, Vector3.ZERO, 0.18, -1.0)
			# Slender green pedicel stem linking truss rachis to fruit crown
			var crown := fpos + Vector3(0.0, f_radii.y * 0.88, 0.0)
			var ped_top := crown + Vector3(0.0, 0.016, 0.0)
			_st_add_tube(st_cal, prev_p, ped_top, 0.0017, 0.0014, 5)
			_st_add_tube(st_cal, ped_top, crown, 0.0014, 0.0018, 5)
			prev_p = ped_top
			# Iconic 5-pointed dark-green star calyx hugging the top shoulder of every cherry tomato!
			for ci in range(5):
				var ca := (float(ci) / 5.0) * TAU + fpos.x * 9.0
				var sep_len := fr * 0.80
				var sep_hw := fr * 0.18
				var dir_c := Vector3(cos(ca), 0.0, sin(ca))
				var perp_c := Vector3(-sin(ca), 0.0, cos(ca))
				var s0 := crown + Vector3(0.0, 0.001, 0.0)
				var s1 := crown + dir_c * (sep_len * 0.45) + perp_c * sep_hw + Vector3(0.0, 0.0015, 0.0)
				var s2 := crown + dir_c * (sep_len * 0.45) - perp_c * sep_hw + Vector3(0.0, 0.0015, 0.0)
				var stip := crown + dir_c * sep_len + Vector3(0.0, -0.0032, 0.0)
				_st_add_tri(st_cal, s0, s1, stip, Vector3.UP, false)
				_st_add_tri(st_cal, s0, stip, s2, Vector3.UP, false)
				_st_add_tri(st_cal, s0, stip, s1, Vector3.DOWN, false)
				_st_add_tri(st_cal, s0, s2, stip, Vector3.DOWN, false)
			# Blossom-End Rot sunken leathery dark-brown bottom lesion covering lower third (clearly readable at eye level!)
			if has_ber:
				var ber_c := fpos + Vector3(0.0, -f_radii.y * 0.46, 0.0)
				_st_add_organic_ellipsoid(st_ber, ber_c, Vector3(fr * 0.91, fr * 0.56, fr * 0.91), 10, 6, Vector3.ZERO, 0.0, -1.0)

	st_stem.index(); st_stem.generate_normals(); _tomato_stem_mesh = st_stem.commit()
	st_out.generate_normals(); _tomato_outer_leaves_mesh = st_out.commit()
	st_in.generate_normals(); _tomato_inner_leaves_mesh = st_in.commit()
	st_fl_p.generate_normals(); _tomato_flower_petals_mesh = st_fl_p.commit()
	st_fl_c.index(); st_fl_c.generate_normals(); _tomato_flower_cones_mesh = st_fl_c.commit()
	st_fr.index(); st_fr.generate_normals(); _tomato_fruits_mesh = st_fr.commit()
	st_fr_late.index(); st_fr_late.generate_normals(); _tomato_fruits_late_mesh = st_fr_late.commit()
	st_cal.generate_normals(); _tomato_calyx_mesh = st_cal.commit()
	st_ber.index(); st_ber.generate_normals(); _tomato_ber_mesh = st_ber.commit()
	_mesh_cache["tomato_stem"] = _tomato_stem_mesh
	_mesh_cache["tomato_outer_leaves"] = _tomato_outer_leaves_mesh
	_mesh_cache["tomato_inner_leaves"] = _tomato_inner_leaves_mesh
	_mesh_cache["tomato_flower_petals"] = _tomato_flower_petals_mesh
	_mesh_cache["tomato_flower_cones"] = _tomato_flower_cones_mesh
	_mesh_cache["tomato_fruits"] = _tomato_fruits_mesh
	_mesh_cache["tomato_fruits_late"] = _tomato_fruits_late_mesh
	_mesh_cache["tomato_calyx"] = _tomato_calyx_mesh
	_mesh_cache["tomato_ber"] = _tomato_ber_mesh


func _append_ovate_potato_leaflet(st: SurfaceTool, xform: Transform3D, length_m: float, half_w_m: float) -> void:
	# Wide smooth-margined ovate/heart-shaped Solanum tuberosum leaflet with quilted surface ribs
	var segs_l := 5
	var segs_w := 4
	var grid: Array = []
	for il in range(segs_l + 1):
		var v := float(il) / float(segs_l)
		# Broad rounded ovate silhouette peaking near v = 0.38, smooth margins, soft pointed apex
		var hw := maxf(0.0005, half_w_m * pow(sin(v * PI), 0.58) * (1.16 - 0.36 * v))
		var z_p := v * length_m
		var y_arch := sin(v * PI * 0.80) * length_m * 0.16 - v * v * length_m * 0.10
		var row: Array = []
		for iw in range(segs_w + 1):
			var u := float(iw) / float(segs_w)
			var s := (u - 0.5) * 2.0
			var quilt := sin(v * 4.5 * PI) * (1.0 - absf(s)) * 0.0022
			var cup := -(1.0 - s * s) * half_w_m * 0.16 * sin(v * PI)
			var p := xform * Vector3(s * hw, y_arch + cup + quilt, z_p)
			row.append([p, Vector2(u, v)])
		grid.append(row)
	for il in range(segs_l):
		for iw in range(segs_w):
			var p00 = grid[il][iw]
			var p10 = grid[il + 1][iw]
			var p11 = grid[il + 1][iw + 1]
			var p01 = grid[il][iw + 1]
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p10[1]); st.add_vertex(p10[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p00[1]); st.add_vertex(p00[0])
			st.set_uv(p11[1]); st.add_vertex(p11[0])
			st.set_uv(p01[1]); st.add_vertex(p01[0])


func _append_potato_pinnate_leaf(st_leaf: SurfaceTool, st_stem: SurfaceTool, xform: Transform3D, total_len: float, pairs: int = 3) -> void:
	# Compound imparipinnate potato haulm leaf with broad ovate leaflets
	var rachis_len := total_len * 0.62
	var r_p0 := xform * Vector3.ZERO
	var r_p1 := xform * Vector3(0.0, rachis_len * 0.15, rachis_len * 0.50)
	var r_p2 := xform * Vector3(0.0, rachis_len * 0.06, rachis_len)
	_st_add_tube(st_stem, r_p0, r_p1, 0.0032, 0.0024, 5)
	_st_add_tube(st_stem, r_p1, r_p2, 0.0024, 0.0016, 5)
	# Broad terminal ovate leaflet
	var term_xf := xform * Transform3D(Basis.from_euler(Vector3(deg_to_rad(12.0), 0.0, 0.0)), Vector3(0.0, rachis_len * 0.06, rachis_len))
	_append_ovate_potato_leaflet(st_leaf, term_xf, total_len * 0.44, total_len * 0.24)
	# Opposite pairs of broad ovate lateral leaflets
	for pi in range(pairs):
		var t := lerpf(0.28, 0.86, float(pi) / maxf(1.0, float(pairs - 1)))
		var pz := rachis_len * t
		var py := rachis_len * (0.15 * sin(t * PI) + 0.06 * t)
		var l_scale := lerpf(0.65, 0.96, sin(t * PI * 0.88))
		var ll := total_len * 0.36 * l_scale
		var lhw := total_len * 0.195 * l_scale
		for side in [-1.0, 1.0]:
			var lb := Basis.from_euler(Vector3(deg_to_rad(8.0), side * deg_to_rad(62.0), side * deg_to_rad(10.0)))
			var lxf := xform * Transform3D(lb, Vector3(side * 0.004, py, pz))
			_append_ovate_potato_leaflet(st_leaf, lxf, ll, lhw)


func _ensure_potato_meshes() -> void:
	if _potato_stem_mesh != null:
		return
	var st_stem := SurfaceTool.new()
	st_stem.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_out := SurfaceTool.new()
	st_out.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_in := SurfaceTool.new()
	st_in.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_fl_p := SurfaceTool.new()
	st_fl_p.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_fl_c := SurfaceTool.new()
	st_fl_c.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_tub := SurfaceTool.new()
	st_tub.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_eyes := SurfaceTool.new()
	st_eyes.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_lent := SurfaceTool.new()
	st_lent.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_seed := SurfaceTool.new()
	st_seed.begin(Mesh.PRIMITIVE_TRIANGLES)

	# 1. 4 Sturdy Upright Fleshy Ridged Potato Haulm Stems (hexagonal winged profile!)
	var haulm_stalks := [
		[Vector3(-0.014, -0.004, 0.010), Vector3(-0.032, 0.138, 0.022), Vector3(-0.044, 0.272, 0.030), 0.0098, 0.0052],
		[Vector3(0.015, -0.004, -0.009), Vector3(0.034, 0.146, -0.020), Vector3(0.048, 0.284, -0.028), 0.0096, 0.0052],
		[Vector3(0.006, -0.004, 0.016), Vector3(0.016, 0.132, 0.036), Vector3(0.024, 0.258, 0.046), 0.0088, 0.0048],
		[Vector3(-0.010, -0.004, -0.015), Vector3(-0.022, 0.142, -0.034), Vector3(-0.030, 0.264, -0.044), 0.0088, 0.0048],
	]
	for hs in haulm_stalks:
		var r0: float = float(hs[3])
		var r1: float = (float(hs[3]) + float(hs[4])) * 0.5
		var r2: float = float(hs[4])
		_st_add_tube(st_stem, hs[0], hs[1], r0, r1, 6, true, false, 0.14)
		_st_add_tube(st_stem, hs[1], hs[2], r1, r2, 6, false, true, 0.14)

	# 2. Compound Wide-Ovate Potato Haulm Foliage (11 lower/mid + 6 upright crown leaves)
	var pot_out_cfgs := [
		[Vector3(-0.022, 0.092, 0.016), 2.55, 18.0, 0.155, 3],
		[Vector3(0.024, 0.098, -0.015), 5.65, 20.0, 0.155, 3],
		[Vector3(0.012, 0.106, 0.026), 1.20, 16.0, 0.148, 3],
		[Vector3(-0.016, 0.112, -0.024), 4.35, 18.0, 0.148, 3],
		[Vector3(-0.032, 0.150, 0.022), 3.15, 24.0, 0.150, 3],
		[Vector3(0.034, 0.158, -0.020), 0.20, 24.0, 0.150, 3],
		[Vector3(0.018, 0.162, 0.036), 1.85, 26.0, 0.142, 2],
		[Vector3(-0.022, 0.168, -0.034), 4.95, 26.0, 0.142, 2],
		[Vector3(-0.038, 0.198, 0.026), 2.10, 30.0, 0.132, 2],
		[Vector3(0.040, 0.206, -0.024), 5.20, 30.0, 0.132, 2],
		[Vector3(0.008, 0.184, 0.022), 0.72, 28.0, 0.134, 2],
	]
	for pc in pot_out_cfgs:
		var pb := Basis.from_euler(Vector3(-deg_to_rad(float(pc[2])), float(pc[1]), 0.0))
		_append_potato_pinnate_leaf(st_out, st_stem, Transform3D(pb, pc[0]), float(pc[3]), int(pc[4]))

	var pot_in_cfgs := [
		[Vector3(-0.040, 0.244, 0.026), 2.65, 42.0, 0.112, 2],
		[Vector3(0.042, 0.252, -0.024), 5.80, 42.0, 0.112, 2],
		[Vector3(0.022, 0.240, 0.042), 1.45, 46.0, 0.106, 2],
		[Vector3(-0.026, 0.246, -0.040), 4.55, 46.0, 0.106, 2],
		[Vector3(-0.014, 0.268, 0.010), 3.70, 56.0, 0.094, 2],
		[Vector3(0.016, 0.274, -0.010), 0.55, 58.0, 0.094, 2],
	]
	for ic in pot_in_cfgs:
		var ib := Basis.from_euler(Vector3(-deg_to_rad(float(ic[2])), float(ic[1]), 0.0))
		_append_potato_pinnate_leaf(st_in, st_stem, Transform3D(ib, ic[0]), float(ic[3]), int(ic[4]))

	# 3. Pale Lavender-White 5-Pointed Star Potato Flowers with Golden-Yellow Anther Cones
	var pot_flowers := [
		[Vector3(-0.048, 0.302, 0.036), Vector3(deg_to_rad(18.0), 0.3, deg_to_rad(14.0)), Vector3(-0.042, 0.268, 0.028)],
		[Vector3(-0.026, 0.314, 0.052), Vector3(deg_to_rad(22.0), 1.2, deg_to_rad(6.0)), Vector3(-0.036, 0.268, 0.034)],
		[Vector3(0.052, 0.312, -0.032), Vector3(deg_to_rad(-16.0), 3.2, deg_to_rad(-14.0)), Vector3(0.046, 0.278, -0.026)],
		[Vector3(0.030, 0.322, -0.050), Vector3(deg_to_rad(-22.0), 4.1, deg_to_rad(-8.0)), Vector3(0.040, 0.278, -0.032)],
		[Vector3(0.028, 0.292, 0.056), Vector3(deg_to_rad(24.0), 0.9, deg_to_rad(-10.0)), Vector3(0.022, 0.256, 0.044)],
		[Vector3(-0.034, 0.296, -0.054), Vector3(deg_to_rad(-24.0), 3.9, deg_to_rad(12.0)), Vector3(-0.028, 0.260, -0.042)],
	]
	for pfc in pot_flowers:
		var pf_pos: Vector3 = pfc[0]
		_append_star_flower(st_fl_p, st_fl_c, pf_pos, pfc[1], 0.0155, 0.0052, 0.0085, true)
		_st_add_tube(st_stem, pfc[2], pf_pos + Vector3(0.0, -0.002, 0.0), 0.0018, 0.0012, 4)

	# 4. Clustered Lumpy-Oval Rose-Red Norland Potato Tubers nestled visibly in the Upper Air-Gap Basket!
	# Positioned at y = -0.008..+0.030 in p_root local space so they sit prominently inside & peeking above
	# the open dark DWC air-gap basket collar (zero lid occlusion!).
	var tuber_defs := [
		{"pos": Vector3(0.042, 0.012, 0.034), "rad": Vector3(0.034, 0.022, 0.025), "rot": Vector3(0.18, 0.45, -0.14), "seed": 1.1},
		{"pos": Vector3(-0.044, 0.010, 0.032), "rad": Vector3(0.032, 0.021, 0.024), "rot": Vector3(0.14, -0.58, 0.16), "seed": 2.4},
		{"pos": Vector3(0.032, 0.006, -0.042), "rad": Vector3(0.035, 0.022, 0.026), "rot": Vector3(-0.20, 1.12, -0.12), "seed": 3.7},
		{"pos": Vector3(-0.036, 0.008, -0.038), "rad": Vector3(0.031, 0.020, 0.024), "rot": Vector3(-0.16, -1.05, 0.18), "seed": 4.9},
		{"pos": Vector3(0.002, 0.018, 0.050), "rad": Vector3(0.029, 0.019, 0.022), "rot": Vector3(0.28, 0.12, 0.06), "seed": 6.2},
		{"pos": Vector3(-0.004, 0.002, -0.052), "rad": Vector3(0.028, 0.018, 0.022), "rot": Vector3(-0.24, -0.18, -0.08), "seed": 7.5},
	]
	var base_eye_dirs: Array[Vector3] = [
		Vector3(0.45, 0.80, 0.38).normalized(),
		Vector3(-0.52, 0.76, 0.38).normalized(),
		Vector3(0.22, 0.82, -0.52).normalized(),
		Vector3(-0.36, 0.64, -0.68).normalized(),
		Vector3(0.76, 0.42, -0.48).normalized(),
	]
	for td in tuber_defs:
		var tpos: Vector3 = td["pos"]
		var trad: Vector3 = td["rad"]
		var trot: Vector3 = td["rot"]
		var tseed: float = float(td["seed"])
		var tb := Basis.from_euler(trot)
		# Organic lumpy-oval Norland potato with indented eye dimples
		_st_add_organic_ellipsoid(st_tub, tpos, trad, 14, 9, trot, 0.0, tseed, base_eye_dirs)
		# Slender pale stolon cord attaching tuber to haulm crown
		_st_add_tube(st_stem, Vector3(0.0, -0.002, 0.0), tpos * 0.72, 0.0022, 0.0018, 4)
		# Subtle darker recessed "eye" dimple crescents
		for ed in base_eye_dirs:
			var eye_local := Vector3(ed.x * trad.x * 0.90, ed.y * trad.y * 0.90, ed.z * trad.z * 0.90)
			var eye_p := tpos + tb * eye_local
			_st_add_organic_ellipsoid(st_eyes, eye_p, Vector3(0.0038, 0.0022, 0.0030), 6, 4, trot, 0.0, -1.0)
		# Swollen white lenticel eruption bumps (shown ONLY when tuber_submersion > 0.15!)
		for li in range(7):
			var la := float(li) * 2.399 + tseed
			var l_u := Vector3(cos(la) * 0.84, 0.15 + 0.45 * sin(la * 1.3), sin(la) * 0.84).normalized()
			var lp := tpos + tb * Vector3(l_u.x * trad.x * 0.99, l_u.y * trad.y * 0.99, l_u.z * trad.z * 0.99)
			_st_add_organic_ellipsoid(st_lent, lp, Vector3(0.0028, 0.0024, 0.0028), 6, 4, Vector3.ZERO, 0.0, -1.0)

	# 5. Starter Norland seed-potato piece visible during early germinating/vegetative stages
	_st_add_organic_ellipsoid(st_seed, Vector3(0.0, 0.004, 0.004), Vector3(0.025, 0.016, 0.020), 12, 7, Vector3(0.12, 0.3, -0.08), 0.0, 2.1, base_eye_dirs)

	# 6. Hanging Air-Gap Norland Red Tubers suspended on curved pale stolons directly beneath the DWC lid
	#    (y = -0.055..-0.148 in p_root local space -> smack inside the clear front polycarbonate air-gap window
	#     right above the 14L/28L amber waterline!)
	var st_ag_tub := SurfaceTool.new()
	st_ag_tub.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_ag_eyes := SurfaceTool.new()
	st_ag_eyes.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_ag_lent := SurfaceTool.new()
	st_ag_lent.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_stol := SurfaceTool.new()
	st_stol.begin(Mesh.PRIMITIVE_TRIANGLES)

	var ag_tuber_defs := [
		{"pos": Vector3(-0.052, -0.068, 0.064), "rad": Vector3(0.032, 0.022, 0.025), "rot": Vector3(0.22, 0.38, -0.18), "seed": 8.1},
		{"pos": Vector3(0.008, -0.084, 0.082), "rad": Vector3(0.036, 0.024, 0.027), "rot": Vector3(0.16, -0.24, 0.14), "seed": 9.4},
		{"pos": Vector3(0.058, -0.072, 0.054), "rad": Vector3(0.030, 0.021, 0.024), "rot": Vector3(-0.14, 0.85, -0.22), "seed": 10.7},
		{"pos": Vector3(-0.034, -0.124, 0.072), "rad": Vector3(0.034, 0.023, 0.026), "rot": Vector3(0.28, -0.62, 0.16), "seed": 11.9},
		{"pos": Vector3(0.036, -0.132, 0.066), "rad": Vector3(0.031, 0.021, 0.024), "rot": Vector3(-0.20, 0.52, -0.12), "seed": 13.2},
		{"pos": Vector3(-0.068, -0.102, -0.018), "rad": Vector3(0.030, 0.020, 0.024), "rot": Vector3(0.12, 1.35, 0.10), "seed": 14.5},
		{"pos": Vector3(0.048, -0.106, -0.032), "rad": Vector3(0.032, 0.021, 0.025), "rot": Vector3(-0.18, -1.20, -0.14), "seed": 15.8},
	]
	for td in ag_tuber_defs:
		var tpos: Vector3 = td["pos"]
		var trad: Vector3 = td["rad"]
		var trot: Vector3 = td["rot"]
		var tseed: float = float(td["seed"])
		var tb := Basis.from_euler(trot)
		_st_add_organic_ellipsoid(st_ag_tub, tpos, trad, 14, 9, trot, 0.0, tseed, base_eye_dirs)
		# Curved pale cream stolon suspending the tuber from beneath the net basket crown
		var st_start := Vector3(tpos.x * 0.22, -0.006, tpos.z * 0.22)
		var st_mid := Vector3(tpos.x * 0.68, tpos.y * 0.45 - 0.008, tpos.z * 0.68)
		var st_end := tpos + Vector3(0.0, trad.y * 0.68, 0.0)
		_st_add_tube(st_stol, st_start, st_mid, 0.0028, 0.0022, 5)
		_st_add_tube(st_stol, st_mid, st_end, 0.0022, 0.0024, 5)
		for ed in base_eye_dirs:
			var eye_local := Vector3(ed.x * trad.x * 0.90, ed.y * trad.y * 0.90, ed.z * trad.z * 0.90)
			var eye_p := tpos + tb * eye_local
			_st_add_organic_ellipsoid(st_ag_eyes, eye_p, Vector3(0.0038, 0.0022, 0.0030), 6, 4, trot, 0.0, -1.0)
		for li in range(8):
			var la := float(li) * 2.399 + tseed
			var l_u := Vector3(cos(la) * 0.88, -0.10 + 0.55 * sin(la * 1.3), sin(la) * 0.88).normalized()
			var lp := tpos + tb * Vector3(l_u.x * trad.x * 0.99, l_u.y * trad.y * 0.99, l_u.z * trad.z * 0.99)
			_st_add_organic_ellipsoid(st_ag_lent, lp, Vector3(0.0030, 0.0025, 0.0030), 6, 4, Vector3.ZERO, 0.0, -1.0)

	st_stem.index(); st_stem.generate_normals(); _potato_stem_mesh = st_stem.commit()
	st_out.generate_normals(); _potato_outer_leaves_mesh = st_out.commit()
	st_in.generate_normals(); _potato_inner_leaves_mesh = st_in.commit()
	st_fl_p.generate_normals(); _potato_flower_petals_mesh = st_fl_p.commit()
	st_fl_c.index(); st_fl_c.generate_normals(); _potato_flower_cones_mesh = st_fl_c.commit()
	st_tub.index(); st_tub.generate_normals(); _potato_tubers_mesh = st_tub.commit()
	st_eyes.index(); st_eyes.generate_normals(); _potato_eyes_mesh = st_eyes.commit()
	st_lent.index(); st_lent.generate_normals(); _potato_lenticels_mesh = st_lent.commit()
	st_seed.index(); st_seed.generate_normals(); _potato_seed_tuber_mesh = st_seed.commit()
	st_ag_tub.index(); st_ag_tub.generate_normals(); _potato_airgap_tubers_mesh = st_ag_tub.commit()
	st_ag_eyes.index(); st_ag_eyes.generate_normals(); _potato_airgap_eyes_mesh = st_ag_eyes.commit()
	st_ag_lent.index(); st_ag_lent.generate_normals(); _potato_airgap_lenticels_mesh = st_ag_lent.commit()
	st_stol.index(); st_stol.generate_normals(); _potato_stolons_mesh = st_stol.commit()
	_mesh_cache["potato_stem"] = _potato_stem_mesh
	_mesh_cache["potato_outer_leaves"] = _potato_outer_leaves_mesh
	_mesh_cache["potato_inner_leaves"] = _potato_inner_leaves_mesh
	_mesh_cache["potato_flower_petals"] = _potato_flower_petals_mesh
	_mesh_cache["potato_flower_cones"] = _potato_flower_cones_mesh
	_mesh_cache["potato_tubers"] = _potato_tubers_mesh
	_mesh_cache["potato_eyes"] = _potato_eyes_mesh
	_mesh_cache["potato_lenticels"] = _potato_lenticels_mesh
	_mesh_cache["potato_seed_tuber"] = _potato_seed_tuber_mesh
	_mesh_cache["potato_airgap_tubers"] = _potato_airgap_tubers_mesh
	_mesh_cache["potato_airgap_eyes"] = _potato_airgap_eyes_mesh
	_mesh_cache["potato_airgap_lenticels"] = _potato_airgap_lenticels_mesh
	_mesh_cache["potato_stolons"] = _potato_stolons_mesh


func _ensure_dwc_hardware_meshes(is_dual: bool) -> Dictionary:
	## Builds & caches hollow cutaway DWC vessel meshes with clear curved front polycarbonate
	## air-gap inspection windows (so hanging Norland Red tubers & branching DWC roots above the
	## waterline are clearly visible!) plus the cached 6-inch open air-gap basket collar mesh.
	var key := "dwc_hw_40l" if is_dual else "dwc_hw_20l"
	if _mesh_cache.has(key):
		return _mesh_cache[key] as Dictionary

	var buck_h := 0.39
	var buck_r := 0.185
	var wall_t := 0.008
	var win_y0 := 0.155
	var win_y1 := 0.372
	var segs := 28

	# Reusable 6-inch hollow air-gap basket collar mesh (origin centered at x=0, y=0)
	var basket_mesh: ArrayMesh
	if _mesh_cache.has("dwc_basket_ring"):
		basket_mesh = _mesh_cache["dwc_basket_ring"] as ArrayMesh
	else:
		var st_bask := SurfaceTool.new()
		st_bask.begin(Mesh.PRIMITIVE_TRIANGLES)
		var b_segs := 18
		var r_flange := 0.098
		var r_inner := 0.082
		var y_rim := 0.012
		var y_base := -0.008
		for bi in range(b_segs):
			var a0 := (float(bi) / float(b_segs)) * TAU
			var a1 := (float(bi + 1) / float(b_segs)) * TAU
			var c0 := cos(a0); var s0 := sin(a0)
			var c1 := cos(a1); var s1 := sin(a1)
			var po0 := Vector3(c0 * r_flange, y_rim, s0 * r_flange)
			var po1 := Vector3(c1 * r_flange, y_rim, s1 * r_flange)
			var pi0 := Vector3(c0 * r_inner, y_rim, s0 * r_inner)
			var pi1 := Vector3(c1 * r_inner, y_rim, s1 * r_inner)
			var bo0 := Vector3(c0 * (r_flange - 0.004), y_base, s0 * (r_flange - 0.004))
			var bo1 := Vector3(c1 * (r_flange - 0.004), y_base, s1 * (r_flange - 0.004))
			var bi0 := Vector3(c0 * r_inner, y_base, s0 * r_inner)
			var bi1 := Vector3(c1 * r_inner, y_base, s1 * r_inner)
			var out_n := Vector3(cos((a0 + a1) * 0.5), 0.0, sin((a0 + a1) * 0.5))
			_st_add_quad(st_bask, po0, po1, pi1, pi0, Vector3.UP, true)
			_st_add_quad(st_bask, po0, bo0, bo1, po1, out_n, true)
			_st_add_quad(st_bask, pi0, pi1, bi1, bi0, -out_n, true)
		basket_mesh = st_bask.commit()
		_mesh_cache["dwc_basket_ring"] = basket_mesh

	var st_shell := SurfaceTool.new()
	st_shell.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_inner := SurfaceTool.new()
	st_inner.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_glass := SurfaceTool.new()
	st_glass.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_frame := SurfaceTool.new()
	st_frame.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Build cylindrical cutaway vessel shell(s): front inspection window opens straight into the humid air-gap!
	# Angle convention: a = 0 -> +X, a = PI/2 -> +Z (front face toward player!).
	var lobe_cfgs: Array = []
	if is_dual:
		lobe_cfgs = [
			{"cx": -0.20, "win_a0": deg_to_rad(56.0), "win_a1": deg_to_rad(132.0)},
			{"cx": 0.20, "win_a0": deg_to_rad(48.0), "win_a1": deg_to_rad(124.0)},
		]
	else:
		# Single 20L bucket: front window spans +Z left/center (a in [66..140 deg]) leaving +X front clear for sight glass!
		lobe_cfgs = [
			{"cx": 0.0, "win_a0": deg_to_rad(68.0), "win_a1": deg_to_rad(142.0)},
		]

	for lcfg in lobe_cfgs:
		var cx: float = float(lcfg["cx"])
		var wa0: float = float(lcfg["win_a0"])
		var wa1: float = float(lcfg["win_a1"])
		var r_bot := buck_r * (0.96 if is_dual else 0.92)
		var r_in := buck_r - wall_t

		# Bottom interior floor disk (visible through window)
		for si in range(segs):
			var a0 := (float(si) / float(segs)) * TAU
			var a1 := (float(si + 1) / float(segs)) * TAU
			var p0 := Vector3(cx + cos(a0) * r_in, 0.014, sin(a0) * r_in)
			var p1 := Vector3(cx + cos(a1) * r_in, 0.014, sin(a1) * r_in)
			_st_add_tri(st_inner, Vector3(cx, 0.014, 0.0), p1, p0, Vector3.UP, true)
			# Outer bottom base disk
			var b0 := Vector3(cx + cos(a0) * r_bot, 0.0, sin(a0) * r_bot)
			var b1 := Vector3(cx + cos(a1) * r_bot, 0.0, sin(a1) * r_bot)
			_st_add_tri(st_shell, Vector3(cx, 0.0, 0.0), b0, b1, Vector3.DOWN, true)

		# 3 vertical bands: lower solid band (0..win_y0), window band (win_y0..win_y1), upper rim band (win_y1..buck_h)
		var y_bands := [
			[0.0, win_y0, false],
			[win_y0, win_y1, true],
			[win_y1, buck_h, false],
		]
		for yb in y_bands:
			var y0: float = float(yb[0])
			var y1: float = float(yb[1])
			var allow_win: bool = bool(yb[2])
			var r0 := lerpf(r_bot, buck_r, y0 / buck_h)
			var r1 := lerpf(r_bot, buck_r, y1 / buck_h)
			for si in range(segs):
				var a0 := (float(si) / float(segs)) * TAU
				var a1 := (float(si + 1) / float(segs)) * TAU
				var amid := (a0 + a1) * 0.5
				var in_win := allow_win and (amid >= wa0 and amid <= wa1)
				var c0 := cos(a0); var s0 := sin(a0)
				var c1 := cos(a1); var s1 := sin(a1)
				var out_n := Vector3(cos(amid), 0.0, sin(amid))

				var o00 := Vector3(cx + c0 * r0, y0, s0 * r0)
				var o10 := Vector3(cx + c1 * r0, y0, s1 * r0)
				var o11 := Vector3(cx + c1 * r1, y1, s1 * r1)
				var o01 := Vector3(cx + c0 * r1, y1, s0 * r1)

				var i00 := Vector3(cx + c0 * (r0 - wall_t), y0, s0 * (r0 - wall_t))
				var i10 := Vector3(cx + c1 * (r0 - wall_t), y0, s1 * (r0 - wall_t))
				var i11 := Vector3(cx + c1 * (r1 - wall_t), y1, s1 * (r1 - wall_t))
				var i01 := Vector3(cx + c0 * (r1 - wall_t), y1, s0 * (r1 - wall_t))

				if in_win:
					# Crystal-clear curved polycarbonate window pane + horizontal top/bottom aluminum bezel rails
					var rg0 := r0 - 0.002
					var rg1 := r1 - 0.002
					var g00 := Vector3(cx + c0 * rg0, y0, s0 * rg0)
					var g10 := Vector3(cx + c1 * rg0, y0, s1 * rg0)
					var g11 := Vector3(cx + c1 * rg1, y1, s1 * rg1)
					var g01 := Vector3(cx + c0 * rg1, y1, s0 * rg1)
					_st_add_quad(st_glass, g01, g11, g10, g00, out_n, true)
					# Bezel sill & lintel strips framing the inspection window
					var rf0 := r0 + 0.003
					var rf1 := r1 + 0.003
					var sill_h := 0.010
					_st_add_quad(
						st_frame,
						Vector3(cx + c0 * rf0, y0 + sill_h, s0 * rf0),
						Vector3(cx + c1 * rf0, y0 + sill_h, s1 * rf0),
						Vector3(cx + c1 * rf0, y0 - 0.004, s1 * rf0),
						Vector3(cx + c0 * rf0, y0 - 0.004, s0 * rf0),
						out_n, true
					)
					_st_add_quad(
						st_frame,
						Vector3(cx + c0 * rf1, y1 + 0.004, s0 * rf1),
						Vector3(cx + c1 * rf1, y1 + 0.004, s1 * rf1),
						Vector3(cx + c1 * rf1, y1 - sill_h, s1 * rf1),
						Vector3(cx + c0 * rf1, y1 - sill_h, s0 * rf1),
						out_n, true
					)
					# Recessed wall-thickness sill & lintel ledges
					_st_add_quad(st_frame, i00, i10, o10, o00, Vector3.UP, true)
					_st_add_quad(st_frame, o01, o11, i11, i01, Vector3.DOWN, true)
				else:
					# Opaque dark HDPE outer wall + matte interior dark chamber wall (visible behind tubers!)
					_st_add_quad(st_shell, o01, o11, o10, o00, out_n, true)
					_st_add_quad(st_inner, i11, i01, i00, i10, -out_n, true)

		# Vertical aluminum bezel mullions on left & right window jambs
		for edge_a in [wa0, wa1]:
			var ce := cos(edge_a)
			var se := sin(edge_a)
			var en := Vector3(ce, 0.0, se)
			var tang := Vector3(-se, 0.0, ce) * 0.006
			var r_lo := lerpf(r_bot, buck_r, win_y0 / buck_h) + 0.0035
			var r_hi := lerpf(r_bot, buck_r, win_y1 / buck_h) + 0.0035
			var p_bl := Vector3(cx + ce * r_lo, win_y0 - 0.004, se * r_lo) - tang
			var p_br := Vector3(cx + ce * r_lo, win_y0 - 0.004, se * r_lo) + tang
			var p_tr := Vector3(cx + ce * r_hi, win_y1 + 0.004, se * r_hi) + tang
			var p_tl := Vector3(cx + ce * r_hi, win_y1 + 0.004, se * r_hi) - tang
			_st_add_quad(st_frame, p_tl, p_tr, p_br, p_bl, en, true)

	var res := {
		"shell": st_shell.commit(),
		"inner": st_inner.commit(),
		"glass": st_glass.commit(),
		"frame": st_frame.commit(),
		"basket": basket_mesh,
	}
	_mesh_cache[key] = res
	return res


# ==============================================================================
# 1. INDUSTRIAL STAINLESS STEEL LAB UTILITY SINK (SOUTH WALL OF H2 LAB)
# ==============================================================================

func build_lab_utility_sink(parent: Node3D, prompt_cb: Callable, interact_cb: Callable) -> Node3D:
	## Freestanding commercial brushed-stainless single-basin utility sink (TRINITY-style):
	## deep hollow basin with rounded cove corners & basket strainer, rolled bullnose rim,
	## beveled rear backsplash, tall curved gooseneck mixer faucet, 4 sleeved tubular legs
	## with adjustable bullet feet, and under-basin P-trap + supply lines to south wall (z = 0).
	var root := Node3D.new()
	root.name = "LabUtilitySink"
	parent.add_child(root)

	var ss_body := pbr_mat("brushed_steel", Color(0.84, 0.87, 0.90))
	ss_body.metallic = 0.42
	ss_body.roughness = 0.30
	var ss_inner := pbr_mat("brushed_steel", Color(0.75, 0.78, 0.82))
	ss_inner.metallic = 0.40
	ss_inner.roughness = 0.34
	var ss_chrome := pbr_mat("brushed_steel", Color(0.92, 0.94, 0.96))
	ss_chrome.metallic = 0.56
	ss_chrome.roughness = 0.20
	var ss_dark := pbr_mat("brushed_steel", Color(0.56, 0.60, 0.64))
	ss_dark.metallic = 0.45
	ss_dark.roughness = 0.36
	var drain_dark := pbr_mat("rubber", Color(0.10, 0.11, 0.13))
	var flex_mat := pbr_mat("brushed_steel", Color(0.70, 0.73, 0.76))
	flex_mat.metallic = 0.38
	flex_mat.roughness = 0.42
	var red_dot := pbr_mat("hdpe", Color(0.84, 0.18, 0.16))
	var blue_dot := pbr_mat("hdpe", Color(0.16, 0.46, 0.86))

	# Basin footprint: width = 0.60 m (x in [-0.30, +0.30]), depth = 0.50 m (z in [0.03, 0.53])
	# Basin bottom at y = 0.555, rim at y = 0.895 (deep 0.34 m industrial bowl)
	var bw := 0.60
	var b_y0 := 0.555
	var b_y1 := 0.895
	var b_h := b_y1 - b_y0
	var b_yc := (b_y0 + b_y1) * 0.5
	var z_back := 0.035
	var z_front := 0.525
	var z_mid := (z_back + z_front) * 0.5
	var wt := 0.022

	# Hollow deep stainless basin (4 perimeter walls + floor slab + rounded corner fillets)
	add_extrusion(root, Vector3(bw - wt * 0.5, 0.024, (z_front - z_back) - wt * 0.5), Vector3(0.0, b_y0, z_mid), ss_inner)
	add_extrusion(root, Vector3(bw, b_h, wt), Vector3(0.0, b_yc, z_front - wt * 0.5), ss_body) # front apron
	add_extrusion(root, Vector3(bw, b_h, wt), Vector3(0.0, b_yc, z_back + wt * 0.5), ss_body)  # rear wall
	add_extrusion(root, Vector3(wt, b_h, z_front - z_back), Vector3(-bw * 0.5 + wt * 0.5, b_yc, z_mid), ss_body) # left wall
	add_extrusion(root, Vector3(wt, b_h, z_front - z_back), Vector3(bw * 0.5 - wt * 0.5, b_yc, z_mid), ss_body)  # right wall
	# Inner sanitary rounded corner coves & vertical outer corner radii
	for sx in [-1.0, 1.0]:
		for sz_c in [z_back + wt + 0.010, z_front - wt - 0.010]:
			add_cyl(root, 0.016, 0.016, b_h - 0.012, Vector3(sx * (bw * 0.5 - wt - 0.010), b_yc, sz_c), ss_inner, Vector3.ZERO, 12)
		for sz_o in [z_back + 0.010, z_front - 0.010]:
			add_cyl(root, 0.012, 0.012, b_h, Vector3(sx * (bw * 0.5 - 0.006), b_yc, sz_o), ss_body, Vector3.ZERO, 12)
	# Soft rounded bottom apron bevel along front edge
	add_cyl(root, 0.014, 0.014, bw - 0.012, Vector3(0.0, b_y0 - 0.004, z_front - 0.010), ss_body, Vector3(0, 0, 90), 14)

	# Stainless drain recess & perforated basket strainer centered in bowl bottom
	var drain_z := z_mid + 0.02
	add_cyl(root, 0.052, 0.044, 0.006, Vector3(0.0, b_y0 + 0.013, drain_z), ss_chrome, Vector3.ZERO, 20)
	add_cyl(root, 0.036, 0.036, 0.009, Vector3(0.0, b_y0 + 0.013, drain_z), drain_dark, Vector3.ZERO, 18)
	add_cyl(root, 0.014, 0.014, 0.011, Vector3(0.0, b_y0 + 0.014, drain_z), ss_chrome, Vector3.ZERO, 12)
	for ang_deg in [0.0, 45.0, 90.0, 135.0]:
		add_extrusion(root, Vector3(0.068, 0.003, 0.005), Vector3(0.0, b_y0 + 0.016, drain_z), ss_chrome, Vector3(0, ang_deg, 0))

	# Rolled bullnose front & side rims + rear faucet deck ledge
	add_extrusion(root, Vector3(bw + 0.04, 0.018, 0.095), Vector3(0.0, b_y1 - 0.004, z_back + 0.042), ss_body) # rear deck
	add_extrusion(root, Vector3(bw + 0.04, 0.014, 0.042), Vector3(0.0, b_y1, z_front + 0.005), ss_body) # front flange
	# Prominent rolled cylindrical bullnose edge across front (signature commercial sink look)
	add_cyl(root, 0.021, 0.021, bw + 0.044, Vector3(0.0, b_y1 - 0.004, z_front + 0.022), ss_body, Vector3(0, 0, 90), 18)
	for sx in [-1.0, 1.0]:
		add_cyl(root, 0.017, 0.017, (z_front - z_back) + 0.022, Vector3(sx * (bw * 0.5 + 0.014), b_y1 - 0.002, z_mid + 0.006), ss_body, Vector3(90, 0, 0), 16)
		var cap := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.021
		sm.height = 0.042
		sm.radial_segments = 14
		sm.rings = 8
		cap.mesh = sm
		cap.material_override = ss_body
		cap.position = Vector3(sx * (bw * 0.5 + 0.021), b_y1 - 0.004, z_front + 0.022)
		root.add_child(cap)

	# Angled rear backsplash (y = 0.895..1.055) with 45-degree beveled top crease
	var bs_h := 0.145
	add_extrusion(root, Vector3(bw + 0.044, bs_h, 0.018), Vector3(0.0, b_y1 + bs_h * 0.5, z_back - 0.006), ss_body)
	add_extrusion(root, Vector3(bw + 0.044, 0.024, 0.026), Vector3(0.0, b_y1 + bs_h + 0.006, z_back - 0.014), ss_body, Vector3(38.0, 0.0, 0.0))

	# Tall curved tubular stainless gooseneck faucet + cylindrical side single-lever mixer
	var fx := 0.0
	var fz := z_back + 0.048
	add_cyl(root, 0.025, 0.027, 0.012, Vector3(fx, b_y1 + 0.010, fz), ss_chrome, Vector3.ZERO, 18) # base escutcheon
	add_cyl(root, 0.017, 0.018, 0.115, Vector3(fx, b_y1 + 0.072, fz), ss_chrome, Vector3.ZERO, 18) # faucet column
	# Cylindrical mixer barrel facing forward + slender vertical lever handle (matches TRINITY ref)
	add_cyl(root, 0.016, 0.016, 0.036, Vector3(fx - 0.006, b_y1 + 0.068, fz + 0.024), ss_chrome, Vector3(90, 0, 0), 16)
	add_cyl(root, 0.0045, 0.0055, 0.072, Vector3(fx - 0.006, b_y1 + 0.116, fz + 0.026), ss_chrome, Vector3(0, 0, 6), 12)
	# Smooth 12-segment tubular gooseneck arch rising high and curving forward over bowl center
	var goose_pts: Array[Vector3] = [
		Vector3(fx, b_y1 + 0.118, fz),
		Vector3(fx, b_y1 + 0.345, fz),
	]
	var arc_r := 0.088
	var arc_cy := b_y1 + 0.345
	var arc_cz := fz + arc_r
	for si in range(1, 13):
		var a := PI - (float(si) / 12.0) * PI # PI (rear) -> 0 (front spout)
		goose_pts.append(Vector3(fx, arc_cy + sin(a) * arc_r, arc_cz + cos(a) * arc_r))
	goose_pts.append(Vector3(fx, arc_cy - 0.042, arc_cz + arc_r))
	add_curved_hose(root, goose_pts, 0.0105, ss_chrome)
	# Cylindrical aerator tip ring
	add_cyl(root, 0.0125, 0.0115, 0.018, Vector3(fx, arc_cy - 0.048, arc_cz + arc_r), ss_dark, Vector3.ZERO, 16)

	# 4 Tubular stainless legs with sleeved upper mounting gusset collars + tapered adjustable bullet feet
	for lx in [-0.242, 0.242]:
		for lz in [0.095, 0.460]:
			# Upper mounting plate & gusset socket collar right under basin floor
			add_cyl(root, 0.032, 0.032, 0.010, Vector3(lx, b_y0 - 0.015, lz), ss_dark, Vector3.ZERO, 16)
			add_cyl(root, 0.0235, 0.0235, 0.082, Vector3(lx, b_y0 - 0.056, lz), ss_body, Vector3.ZERO, 16)
			# Main vertical stainless leg tube
			add_cyl(root, 0.0185, 0.0185, b_y0 - 0.125, Vector3(lx, 0.036 + (b_y0 - 0.125) * 0.5, lz), ss_chrome, Vector3.ZERO, 16)
			# Tapered adjustable bullet leveling foot seated cleanly at y = 0.0
			add_cyl(root, 0.018, 0.013, 0.024, Vector3(lx, 0.024, lz), ss_dark, Vector3.ZERO, 14)
			add_cyl(root, 0.012, 0.012, 0.012, Vector3(lx, 0.006, lz), ss_body, Vector3.ZERO, 14)

	# Under-basin drain basket coupling, tailpiece, curved P-trap, and wall drain escutcheon
	add_cyl(root, 0.042, 0.034, 0.048, Vector3(0.0, b_y0 - 0.032, drain_z), ss_chrome, Vector3.ZERO, 18)
	add_cyl(root, 0.026, 0.026, 0.018, Vector3(0.0, b_y0 - 0.062, drain_z), ss_dark, Vector3.ZERO, 14)
	var trap_pts: Array[Vector3] = [
		Vector3(0.0, b_y0 - 0.065, drain_z),
		Vector3(0.0, 0.34, drain_z),
		Vector3(0.0, 0.305, drain_z - 0.035),
		Vector3(0.0, 0.305, drain_z - 0.085),
		Vector3(0.0, 0.345, drain_z - 0.115),
		Vector3(0.0, 0.385, drain_z - 0.140),
		Vector3(0.0, 0.385, 0.006),
	]
	add_curved_hose(root, trap_pts, 0.017, ss_dark)
	add_cyl(root, 0.036, 0.036, 0.012, Vector3(0.0, 0.385, 0.006), ss_chrome, Vector3(90, 0, 0), 16) # wall drain escutcheon

	# Hot (left) & Cold (right) wall angle-stop valves + braided stainless flex supply lines up to faucet
	for scfg in [[-0.095, -0.028, red_dot], [0.095, 0.028, blue_dot]]:
		var wx := float(scfg[0])
		var tx := float(scfg[1])
		var dot_m: Material = scfg[2]
		add_cyl(root, 0.022, 0.022, 0.010, Vector3(wx, 0.45, 0.005), ss_chrome, Vector3(90, 0, 0), 14)
		add_cyl(root, 0.011, 0.011, 0.052, Vector3(wx, 0.45, 0.030), ss_chrome, Vector3(90, 0, 0), 12)
		add_cyl(root, 0.012, 0.012, 0.010, Vector3(wx, 0.45, 0.058), dot_m, Vector3(90, 0, 0), 12) # valve handle cap
		add_curved_hose(root, [
			Vector3(wx, 0.455, 0.022),
			Vector3(wx * 0.82, 0.58, 0.022),
			Vector3(tx * 1.15, 0.78, 0.024),
			Vector3(tx, b_y1 - 0.022, 0.032),
		], 0.0065, flex_mat)

	# Interactive solid collider (raycast + physical collision)
	var inter := HydroInteractableScript.new()
	inter.setup("water_tap", "lab_sink", prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(bw + 0.06, 1.32, z_front + 0.06)
	cs.shape = bs
	cs.position = Vector3(0.0, 0.66, (z_front + 0.04) * 0.5)
	inter.add_child(cs)
	root.add_child(inter)
	return root


func build_utility_water_station(parent: Node3D, prompt_cb: Callable, interact_cb: Callable) -> Node3D:
	return build_lab_utility_sink(parent, prompt_cb, interact_cb)


# ==============================================================================
# 2. AGRONOMIST PREP BENCH + 3 JUGS + MINI-DWC GERMINATION BATH + PROBE + TABLET
# ==============================================================================

func build_prep_bench(parent: Node3D, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "AgronomistPrepBench"
	parent.add_child(root)

	var steel := pbr_mat("brushed_steel", Color(0.75, 0.78, 0.81))
	var frame := pbr_mat("anodized_alu", Color(0.32, 0.35, 0.39))
	var rubber := pbr_mat("rubber", Color(0.15, 0.16, 0.18))
	var bench_w := 1.85
	var bench_d := 0.68
	var bench_h := 0.88

	# Cylindrical tubular steel legs + rubber feet
	for sx in [-bench_w * 0.46, bench_w * 0.46]:
		for sz in [-bench_d * 0.42, bench_d * 0.42]:
			add_cyl(root, 0.020, 0.020, bench_h - 0.04, Vector3(sx, (bench_h - 0.04) * 0.5 + 0.02, sz), frame, Vector3.ZERO, 14)
			add_cyl(root, 0.030, 0.032, 0.024, Vector3(sx, 0.012, sz), rubber, Vector3.ZERO, 14)
	# Cross-rails + lower shelf + clean brushed stainless top with backsplash
	add_extrusion(root, Vector3(bench_w, 0.035, bench_d), Vector3(0.0, bench_h, 0.0), steel)
	add_extrusion(root, Vector3(bench_w, 0.12, 0.024), Vector3(0.0, bench_h + 0.075, -bench_d * 0.5 + 0.012), steel)
	add_extrusion(root, Vector3(bench_w - 0.08, 0.024, bench_d - 0.08), Vector3(0.0, 0.24, 0.0), frame)

	var top_y := bench_h + 0.018

	# 1. 4 Clean Sculpted 4 L HDPE Stock Jugs (Part A teal, Part B amber, pH Down red-orange, pH Up violet)
	_build_nutrient_jug(root, Vector3(-0.74, top_y, -0.10), Color(0.18, 0.56, 0.72), Color(0.12, 0.40, 0.56))
	_build_nutrient_jug(root, Vector3(-0.52, top_y, -0.10), Color(0.82, 0.58, 0.18), Color(0.60, 0.38, 0.10))
	_build_nutrient_jug(root, Vector3(-0.30, top_y, -0.10), Color(0.84, 0.26, 0.16), Color(0.65, 0.14, 0.10))
	_build_nutrient_jug(root, Vector3(-0.08, top_y, -0.10), Color(0.56, 0.28, 0.74), Color(0.40, 0.16, 0.56))

	# 2. Full-Size Lab Workstation PC (24" widescreen monitor with live SubViewport screen,
	#    full mechanical keyboard, ergonomic mouse on mousepad, and SFF desktop tower on lower shelf)
	#    Grouped under its own LabPCWorkstation root so hover glow & floating tag target ONLY the PC.
	var pc_root := Node3D.new()
	pc_root.name = "LabPCWorkstation"
	root.add_child(pc_root)

	var pc_x := 0.27
	var pc_dark := pbr_mat("hdpe", Color(0.14, 0.16, 0.19))
	var pc_bezel := pbr_mat("anodized_alu", Color(0.18, 0.21, 0.25))
	var keycap_mat := pbr_mat("hdpe", Color(0.24, 0.27, 0.31))
	var keycap_accent := pbr_mat("hdpe", Color(0.18, 0.48, 0.56))
	var pad_mat := pbr_mat("rubber", Color(0.12, 0.13, 0.15))

	# Monitor stand base + brushed aluminum upright neck + VESA mount
	add_extrusion(pc_root, Vector3(0.22, 0.012, 0.17), Vector3(pc_x, top_y + 0.006, -0.15), pc_bezel)
	add_extrusion(pc_root, Vector3(0.055, 0.25, 0.024), Vector3(pc_x, top_y + 0.135, -0.20), frame, Vector3(6, 0, 0))

	# Monitor chassis (24" widescreen: 0.54 m wide x 0.32 m tall) tilted slightly upward (-7 deg) for easy glancing
	var mon_pivot := Node3D.new()
	mon_pivot.name = "LabPCMonitor"
	mon_pivot.position = Vector3(pc_x, top_y + 0.295, -0.17)
	mon_pivot.rotation_degrees = Vector3(-7.0, 0.0, 0.0)
	pc_root.add_child(mon_pivot)

	var mon_w := 0.54
	var mon_h := 0.32
	add_extrusion(mon_pivot, Vector3(mon_w, mon_h, 0.024), Vector3(0.0, 0.0, -0.012), pc_bezel)
	# Subtle chin bezel + green power LED on bottom-right corner
	add_extrusion(mon_pivot, Vector3(mon_w, 0.022, 0.026), Vector3(0.0, -mon_h * 0.5 + 0.011, -0.011), pc_dark)
	add_cyl(mon_pivot, 0.004, 0.004, 0.006, Vector3(mon_w * 0.5 - 0.026, -mon_h * 0.5 + 0.011, 0.003), emissive_mat(Color(0.22, 0.94, 0.55), 1.6), Vector3(90, 0, 0), 8)

	# Live SubViewport rendering exact active Lab PC OS tab & content 1:1 onto the 24" desk monitor
	var pc_vp := SubViewport.new()
	pc_vp.name = "LabPCScreenViewport"
	pc_vp.size = Vector2i(1024, 600)
	pc_vp.transparent_bg = false
	pc_vp.disable_3d = true
	pc_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	mon_pivot.add_child(pc_vp)

	var screen_bg := ColorRect.new()
	screen_bg.color = Color(0.045, 0.072, 0.102, 1.0)
	screen_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	pc_vp.add_child(screen_bg)

	var screen_margin := MarginContainer.new()
	screen_margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen_margin.add_theme_constant_override("margin_left", 28)
	screen_margin.add_theme_constant_override("margin_right", 28)
	screen_margin.add_theme_constant_override("margin_top", 18)
	screen_margin.add_theme_constant_override("margin_bottom", 16)
	pc_vp.add_child(screen_margin)

	var screen_vb := VBoxContainer.new()
	screen_vb.add_theme_constant_override("separation", 10)
	screen_margin.add_child(screen_vb)

	var hdr_row := HBoxContainer.new()
	screen_vb.add_child(hdr_row)
	var pc_header_lbl := Label.new()
	pc_header_lbl.text = "TIST · MARTIAN AGRONOMY WORKSTATION OS"
	pc_header_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pc_header_lbl.add_theme_font_size_override("font_size", 22)
	pc_header_lbl.add_theme_color_override("font_color", Color(0.42, 0.88, 0.96))
	hdr_row.add_child(pc_header_lbl)

	var pc_badge_lbl := Label.new()
	pc_badge_lbl.text = "SOP-101 · ACTIVE"
	pc_badge_lbl.add_theme_font_size_override("font_size", 20)
	pc_badge_lbl.add_theme_color_override("font_color", Color(0.45, 0.96, 0.62))
	hdr_row.add_child(pc_badge_lbl)

	var pc_tabs_lbl := Label.new()
	pc_tabs_lbl.text = "[▸ TIST Procedures]   Lab Inventory   Utilities & Telemetry   Crop Reference   Lab Ops"
	pc_tabs_lbl.add_theme_font_size_override("font_size", 17)
	pc_tabs_lbl.add_theme_color_override("font_color", Color(0.72, 0.88, 0.94))
	screen_vb.add_child(pc_tabs_lbl)

	var sep_top := ColorRect.new()
	sep_top.color = Color(0.24, 0.62, 0.74, 0.88)
	sep_top.custom_minimum_size = Vector2(0, 2)
	screen_vb.add_child(sep_top)

	var pc_title_lbl := Label.new()
	pc_title_lbl.text = "SOP-101 · Baseline ½-Hoagland NFT Commissioning (Lettuce)"
	pc_title_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pc_title_lbl.add_theme_font_size_override("font_size", 26)
	pc_title_lbl.add_theme_color_override("font_color", Color(0.96, 0.98, 0.99))
	screen_vb.add_child(pc_title_lbl)

	var pc_sub_lbl := Label.new()
	pc_sub_lbl.text = "Target EC: 1.0–1.4 dS/m · Target pH: 5.5–6.1"
	pc_sub_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pc_sub_lbl.add_theme_font_size_override("font_size", 19)
	pc_sub_lbl.add_theme_color_override("font_color", Color(0.96, 0.84, 0.48))
	screen_vb.add_child(pc_sub_lbl)

	var pc_body_lbl := Label.new()
	pc_body_lbl.text = "Initializing lab workstation..."
	pc_body_lbl.size_flags_vertical = Control.SIZE_EXPAND_FILL
	pc_body_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pc_body_lbl.add_theme_font_size_override("font_size", 20)
	pc_body_lbl.add_theme_color_override("font_color", Color(0.86, 0.94, 0.92))
	screen_vb.add_child(pc_body_lbl)

	var pc_footer_lbl := Label.new()
	pc_footer_lbl.text = "Click PC for Full-Screen Workstation OS · [B] Build Menu · [Tab] Lab Ops"
	pc_footer_lbl.add_theme_font_size_override("font_size", 16)
	pc_footer_lbl.add_theme_color_override("font_color", Color(0.56, 0.74, 0.84))
	screen_vb.add_child(pc_footer_lbl)

	var scr_mi := MeshInstance3D.new()
	scr_mi.name = "PCScreenQuad"
	var qm := QuadMesh.new()
	qm.size = Vector2(mon_w - 0.024, mon_h - 0.036)
	scr_mi.mesh = qm
	var scr_mat := StandardMaterial3D.new()
	scr_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	scr_mat.albedo_texture = pc_vp.get_texture()
	scr_mat.roughness = 0.25
	scr_mi.material_override = scr_mat
	scr_mi.position = Vector3(0.0, 0.008, 0.0025)
	mon_pivot.add_child(scr_mi)

	# Full-size mechanical lab keyboard (0.42 m x 0.145 m) in front of monitor
	var kb_pos := Vector3(pc_x - 0.04, top_y + 0.011, 0.115)
	add_extrusion(pc_root, Vector3(0.42, 0.018, 0.145), kb_pos, pc_bezel, Vector3(5, 0, 0))
	# Keycap clusters (main typing block, function row, arrow cluster, numpad)
	add_extrusion(pc_root, Vector3(0.255, 0.009, 0.018), kb_pos + Vector3(-0.072, 0.012, -0.050), keycap_mat, Vector3(5, 0, 0))
	for kr in range(4):
		add_extrusion(pc_root, Vector3(0.255, 0.009, 0.017), kb_pos + Vector3(-0.072, 0.010 - float(kr) * 0.001, -0.022 + float(kr) * 0.021), keycap_mat, Vector3(5, 0, 0))
	add_extrusion(pc_root, Vector3(0.11, 0.009, 0.017), kb_pos + Vector3(-0.085, 0.007, 0.056), keycap_accent, Vector3(5, 0, 0)) # spacebar
	add_extrusion(pc_root, Vector3(0.048, 0.009, 0.038), kb_pos + Vector3(0.092, 0.008, 0.038), keycap_mat, Vector3(5, 0, 0)) # arrows
	add_extrusion(pc_root, Vector3(0.068, 0.009, 0.102), kb_pos + Vector3(0.162, 0.010, 0.004), keycap_mat, Vector3(5, 0, 0)) # numpad

	# Desk mousepad + sculpted ergonomic lab mouse to the right of keyboard
	var mp_pos := Vector3(pc_x + 0.255, top_y + 0.002, 0.12)
	add_extrusion(pc_root, Vector3(0.16, 0.004, 0.19), mp_pos, pad_mat)
	var m_pos := mp_pos + Vector3(0.0, 0.015, 0.01)
	add_capsule(pc_root, 0.028, 0.088, m_pos, pc_dark, Vector3(90, 0, 0))
	add_cyl(pc_root, 0.006, 0.006, 0.014, m_pos + Vector3(0.0, 0.018, -0.016), keycap_accent, Vector3(0, 0, 90), 10) # scroll wheel

	# Compact SFF workstation tower neatly tucked on the lower stainless shelf beneath the monitor
	var tower_pos := Vector3(pc_x + 0.18, 0.252 + 0.145, -0.06)
	add_extrusion(pc_root, Vector3(0.14, 0.29, 0.34), tower_pos, pc_bezel)
	add_extrusion(pc_root, Vector3(0.122, 0.25, 0.006), tower_pos + Vector3(0.0, 0.0, 0.172), pc_dark)
	add_cyl(pc_root, 0.006, 0.006, 0.008, tower_pos + Vector3(0.04, 0.10, 0.174), emissive_mat(Color(0.24, 0.86, 0.98), 1.4), Vector3(90, 0, 0), 10)

	# 3. Physical Calibration Buffer Standard Bottles (pH 7.00 green, pH 4.01 pink, EC 1.413 mS/cm cyan)
	_build_cal_buffer_bottle(root, Vector3(0.68, top_y, -0.14), Color(0.18, 0.72, 0.36)) # pH 7.00 neutral buffer
	_build_cal_buffer_bottle(root, Vector3(0.76, top_y, -0.14), Color(0.88, 0.26, 0.46)) # pH 4.01 acid buffer
	_build_cal_buffer_bottle(root, Vector3(0.84, top_y, -0.14), Color(0.18, 0.70, 0.86)) # EC 1.413 mS/cm KCl standard

	# 4. Handheld EC / pH / Temp Probe resting beside calibration bottles (manual dip tool)
	var probe_pos := Vector3(0.76, top_y + 0.016, 0.11)
	add_capsule(root, 0.022, 0.145, probe_pos, pbr_mat("hdpe", Color(0.18, 0.22, 0.26)), Vector3(90, 14, 0))
	add_extrusion(root, Vector3(0.030, 0.006, 0.044), probe_pos + Vector3(0.0, 0.020, -0.008), pbr_mat("hdpe", Color(0.12, 0.16, 0.18)), Vector3(0, 14, 0))
	add_cyl(root, 0.006, 0.006, 0.095, probe_pos + Vector3(0.028, -0.004, 0.095), steel, Vector3(90, 14, 0), 10)

	# Dedicated clickable collider over the Desk PC Monitor & Keyboard (opens Full-Screen Workstation OS)
	var inter_pc := HydroInteractableScript.new()
	inter_pc.setup("lab_pc", "lab_pc", prompt_cb, interact_cb, -1, false)
	var cs_pc := CollisionShape3D.new()
	var bs_pc := BoxShape3D.new()
	bs_pc.size = Vector3(0.64, 0.46, 0.56)
	cs_pc.shape = bs_pc
	cs_pc.position = Vector3(pc_x + 0.04, top_y + 0.23, 0.0)
	inter_pc.add_child(cs_pc)
	pc_root.add_child(inter_pc)

	# Interactive solid collider for the main bench, stock jugs & calibration area
	var inter := HydroInteractableScript.new()
	inter.setup("prep_bench", "prep_bench", prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(bench_w, bench_h, bench_d)
	cs.shape = bs
	cs.position = Vector3(0.0, bench_h * 0.5, 0.0)
	inter.add_child(cs)
	# Upper collider over the left 4-jug zone (x in [-0.95, -0.02])
	var cs_jugs := CollisionShape3D.new()
	var bs_jugs := BoxShape3D.new()
	bs_jugs.size = Vector3(0.93, 0.34, bench_d)
	cs_jugs.shape = bs_jugs
	cs_jugs.position = Vector3(-0.485, bench_h + 0.17, 0.0)
	inter.add_child(cs_jugs)
	# Upper collider over the far-right calibration bottles & handheld probe zone (x in [0.62, 0.94])
	var cs_cal := CollisionShape3D.new()
	var bs_cal := BoxShape3D.new()
	bs_cal.size = Vector3(0.32, 0.26, bench_d)
	cs_cal.shape = bs_cal
	cs_cal.position = Vector3(0.78, bench_h + 0.13, 0.0)
	inter.add_child(cs_cal)
	root.add_child(inter)
	return {
		"root": root,
		"pc_viewport": pc_vp,
		"pc_header_lbl": pc_header_lbl,
		"pc_badge_lbl": pc_badge_lbl,
		"pc_tabs_lbl": pc_tabs_lbl,
		"pc_title_lbl": pc_title_lbl,
		"pc_sub_lbl": pc_sub_lbl,
		"pc_body_lbl": pc_body_lbl,
		"pc_footer_lbl": pc_footer_lbl,
	}


func build_germination_bath_visual(parent: Node3D, bath_data: Dictionary, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	## Independent placeable 15-cell Mini-DWC Germination & Propagation Station.
	## Sits flush on Prep Bench or open Rack tiers; includes a folding anodized stainless
	## propagation stand (0.72 m height) automatically when placed on the lab floor.
	var bath_id := String(bath_data.get("id", "bath_1"))
	var mount_kind := String(bath_data.get("mount_kind", "bench"))
	var root := Node3D.new()
	root.name = "MiniDWCGerminationBath_" + bath_id
	parent.add_child(root)

	var stand_h := 0.72 if mount_kind == "floor" else 0.0
	var alu_mat := pbr_mat("anodized_alu", Color(0.68, 0.72, 0.76))
	var steel := pbr_mat("brushed_steel", Color(0.78, 0.81, 0.84))
	var frame := pbr_mat("anodized_alu", Color(0.32, 0.35, 0.39))
	var rubber := pbr_mat("rubber", Color(0.15, 0.16, 0.18))

	if stand_h > 0.01:
		# Ergonomic waist-height folding lab propagation stand for floor-placed germination trays
		var sw := 0.44
		var sd := 0.34
		for sx in [-sw * 0.45, sw * 0.45]:
			for sz in [-sd * 0.44, sd * 0.44]:
				add_cyl(root, 0.014, 0.014, stand_h - 0.03, Vector3(sx, (stand_h - 0.03) * 0.5 + 0.018, sz), frame, Vector3.ZERO, 12)
				add_cyl(root, 0.022, 0.024, 0.020, Vector3(sx, 0.010, sz), rubber, Vector3.ZERO, 12)
		# Horizontal tubular cross-braces + lower utility shelf + brushed stainless tray deck
		for sz in [-sd * 0.44, sd * 0.44]:
			add_cyl(root, 0.009, 0.009, sw * 0.90, Vector3(0.0, 0.22, sz), alu_mat, Vector3(0, 0, 90), 10)
		for sx in [-sw * 0.45, sw * 0.45]:
			add_cyl(root, 0.009, 0.009, sd * 0.88, Vector3(sx, 0.22, 0.0), alu_mat, Vector3(90, 0, 0), 10)
		add_extrusion(root, Vector3(sw - 0.04, 0.014, sd - 0.04), Vector3(0.0, 0.22, 0.0), frame)
		add_extrusion(root, Vector3(sw, 0.022, sd), Vector3(0.0, stand_h - 0.011, 0.0), steel)
		add_extrusion(root, Vector3(sw - 0.04, 0.004, sd - 0.04), Vector3(0.0, stand_h + 0.002, 0.0), rubber)

	var bath := Node3D.new()
	bath.name = "TubAssembly"
	bath.position = Vector3(0.0, stand_h, 0.0)
	root.add_child(bath)

	var tub_w := 0.38
	var tub_d := 0.25
	var tub_h := 0.086
	var wt := 0.010

	var pp_tub: StandardMaterial3D
	if _mats.has("mini_dwc_pp_tub"):
		pp_tub = _mats["mini_dwc_pp_tub"]
	else:
		pp_tub = glass_mat(Color(0.78, 0.86, 0.90), 0.48)
		pp_tub.roughness = 0.28
		_mats["mini_dwc_pp_tub"] = pp_tub
	var pp_rim := pbr_mat("hdpe", Color(0.82, 0.86, 0.88))
	var tray_mat := pbr_mat("hdpe", Color(0.16, 0.19, 0.22))
	var water_mat: StandardMaterial3D
	if _mats.has("mini_dwc_water"):
		water_mat = _mats["mini_dwc_water"]
	else:
		water_mat = glass_mat(Color(0.24, 0.70, 0.90), 0.56)
		water_mat.emission_enabled = true
		water_mat.emission = Color(0.12, 0.38, 0.52)
		water_mat.emission_energy_multiplier = 0.22
		_mats["mini_dwc_water"] = water_mat
	var stone_mat := pbr_mat("hdpe", Color(0.24, 0.54, 0.86))
	var pump_mat := pbr_mat("hdpe", Color(0.22, 0.25, 0.29))
	var airline_mat: StandardMaterial3D
	if _mats.has("mini_dwc_airline"):
		airline_mat = _mats["mini_dwc_airline"]
	else:
		airline_mat = glass_mat(Color(0.88, 0.94, 0.98), 0.55)
		_mats["mini_dwc_airline"] = airline_mat
	var plug_mat := pbr_mat("concrete", Color(0.38, 0.34, 0.25))
	plug_mat.roughness = 0.96
	var plug_damp_mat := pbr_mat("concrete", Color(0.22, 0.19, 0.13))
	plug_damp_mat.roughness = 0.78
	var plug_cavity_mat := pbr_mat("rubber", Color(0.08, 0.07, 0.05))
	plug_cavity_mat.roughness = 0.72
	var seed_speck_mat := pbr_mat("hdpe", Color(0.28, 0.16, 0.08))
	seed_speck_mat.roughness = 0.38
	var root_mat := pbr_mat("hdpe", Color(0.95, 0.95, 0.90))
	var grommet_mat := pbr_mat("rubber", Color(0.10, 0.11, 0.13))
	var bubble_mat: StandardMaterial3D
	if _mats.has("mini_dwc_bubble"):
		bubble_mat = _mats["mini_dwc_bubble"]
	else:
		bubble_mat = glass_mat(Color(0.88, 0.97, 1.0), 0.65)
		_mats["mini_dwc_bubble"] = bubble_mat

	# 1. Translucent Polypropylene Bath Tub (hollow floor + 4 walls + rolled upper lip)
	add_extrusion(bath, Vector3(tub_w, 0.008, tub_d), Vector3(0.0, 0.004, 0.0), pp_rim)
	add_extrusion(bath, Vector3(tub_w, tub_h, wt), Vector3(0.0, tub_h * 0.5, tub_d * 0.5 - wt * 0.5), pp_tub).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_extrusion(bath, Vector3(tub_w, tub_h, wt), Vector3(0.0, tub_h * 0.5, -tub_d * 0.5 + wt * 0.5), pp_tub).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_extrusion(bath, Vector3(wt, tub_h, tub_d - wt * 2.0), Vector3(-tub_w * 0.5 + wt * 0.5, tub_h * 0.5, 0.0), pp_tub).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_extrusion(bath, Vector3(wt, tub_h, tub_d - wt * 2.0), Vector3(tub_w * 0.5 - wt * 0.5, tub_h * 0.5, 0.0), pp_tub).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_cyl(bath, 0.007, 0.007, tub_w + 0.008, Vector3(0.0, tub_h, tub_d * 0.5), pp_rim, Vector3(0, 0, 90), 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_cyl(bath, 0.007, 0.007, tub_w + 0.008, Vector3(0.0, tub_h, -tub_d * 0.5), pp_rim, Vector3(0, 0, 90), 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_cyl(bath, 0.007, 0.007, tub_d + 0.008, Vector3(-tub_w * 0.5, tub_h, 0.0), pp_rim, Vector3(90, 0, 0), 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_cyl(bath, 0.007, 0.007, tub_d + 0.008, Vector3(tub_w * 0.5, tub_h, 0.0), pp_rim, Vector3(90, 0, 0), 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	# 2. Dynamic Water Volume Inside Tub
	var water_mesh := add_extrusion(bath, Vector3(tub_w - wt * 2.4, 0.062, tub_d - wt * 2.4), Vector3(0.0, 0.039, 0.0), water_mat)
	water_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	# 3. Submerged Cylindrical Air-Stone + Rising Translucent Air Bubbles
	add_cyl(bath, 0.011, 0.011, 0.068, Vector3(-0.08, 0.020, -0.04), stone_mat, Vector3(0, 0, 90), 12).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var bubbles: Array[MeshInstance3D] = []
	for bi in range(6):
		var bm := MeshInstance3D.new()
		bm.mesh = _get_cached_sphere(0.0042 + float(bi % 2) * 0.0014, 8, 5)
		bm.material_override = bubble_mat
		bm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		bm.position = Vector3(-0.105 + float(bi) * 0.011, 0.028 + float(bi % 3) * 0.012, -0.042 + (0.008 if bi % 2 == 0 else -0.008))
		bath.add_child(bm)
		bubbles.append(bm)

	# 4. Perforated Floating / Suspended 5x3 Propagation Tray + 15 Lazy Plug & Hero Sprout Visual Slots
	#    (Empty cells allocate 0 plug/sprout/root nodes until sown -> < 1 ms tray placement, 0 hitch!)
	_ensure_hero_sprout_meshes()
	var tray_y := tub_h - 0.014
	add_extrusion(bath, Vector3(tub_w - 0.024, 0.012, tub_d - 0.024), Vector3(0.0, tray_y, 0.0), tray_mat)
	var basalt_plug_mat := get_basalt_wool_plug_material()
	var slot_nodes: Array[Dictionary] = []
	for ix in range(5):
		for iz in range(3):
			var px := -0.132 + float(ix) * 0.066
			var pz := -0.070 + float(iz) * 0.070
			add_cyl(bath, 0.020, 0.018, 0.014, Vector3(px, tray_y + 0.002, pz), grommet_mat, Vector3.ZERO, 12).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var cell_key := "%s_cell_%d_%d" % [bath_id, ix, iz]
			var sp_sx := lerpf(0.90, 1.12, _pheno_hash01(cell_key, 3))
			var sp_sy := lerpf(0.88, 1.14, _pheno_hash01(cell_key, 4))
			var sp_sz := lerpf(0.90, 1.12, _pheno_hash01(cell_key, 5))
			slot_nodes.append({
				"bath_parent": bath,
				"px": px,
				"pz": pz,
				"tray_y": tray_y,
				"cell_key": cell_key,
				"plug": null,
				"plug_mesh": null,
				"earth_plug_mat": plug_mat,
				"basalt_plug_mat": basalt_plug_mat,
				"plug_damp_mat": plug_damp_mat,
				"plug_cavity_mat": plug_cavity_mat,
				"seed_speck_mat": seed_speck_mat,
				"root_mat": root_mat,
				"dormant_seed": null,
				"sprout": null,
				"sprout_rig": {},
				"roots": null,
				"base_scale_v": Vector3(sp_sx, sp_sy, sp_sz),
			})

	# 5. Compact Micro Air-Pump beside rear-left corner of tub + clear airline tubing over rim
	var pump_pos := Vector3(-0.145, 0.028, -0.178)
	add_capsule(bath, 0.026, 0.072, pump_pos, pump_mat, Vector3(0, 0, 90)).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_cyl(bath, 0.006, 0.006, 0.014, pump_pos + Vector3(0.0, 0.0, 0.030), steel, Vector3(90, 0, 0), 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var air_led_mat := emissive_mat(Color(0.24, 0.92, 0.52), 1.6)
	add_cyl(bath, 0.005, 0.005, 0.008, pump_pos + Vector3(0.020, 0.024, 0.005), air_led_mat, Vector3.ZERO, 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_curved_hose(bath, [
		pump_pos + Vector3(0.0, 0.0, 0.035),
		Vector3(-0.140, 0.068, -0.135),
		Vector3(-0.125, tub_h + 0.012, -0.118),
		Vector3(-0.115, 0.040, -0.075),
		Vector3(-0.112, 0.020, -0.040),
	], 0.0035, airline_mat, false)

	# 6. Tidy Low-Profile Brushed Aluminum Propagation LED Bar (12W) on Slim Side Uprights
	var bar_y := tub_h + 0.165
	for sx in [-tub_w * 0.46, tub_w * 0.46]:
		add_cyl(bath, 0.0045, 0.0045, bar_y - tub_h + 0.012, Vector3(sx, (tub_h + bar_y) * 0.5, 0.0), steel, Vector3.ZERO, 8).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_extrusion(bath, Vector3(tub_w + 0.02, 0.016, 0.038), Vector3(0.0, bar_y, 0.0), alu_mat)
	var light_mat := emissive_mat(Color(1.0, 0.96, 0.90), 1.8)
	add_extrusion(bath, Vector3(tub_w - 0.02, 0.006, 0.024), Vector3(0.0, bar_y - 0.010, 0.0), light_mat).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	# Dedicated raycast interactable directly over this tray (plus stand collider if floor-mounted)
	var inter := HydroInteractableScript.new()
	inter.setup("germination_bath", bath_id, prompt_cb, interact_cb, -1, stand_h > 0.01)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(tub_w + 0.06, bar_y + 0.05, tub_d + 0.14)
	cs.shape = bs
	cs.position = Vector3(-0.02, stand_h + (bar_y + 0.04) * 0.5, -0.02)
	inter.add_child(cs)
	if stand_h > 0.01:
		var cs_stand := CollisionShape3D.new()
		var bs_stand := BoxShape3D.new()
		bs_stand.size = Vector3(0.45, stand_h, 0.35)
		cs_stand.shape = bs_stand
		cs_stand.position = Vector3(0.0, stand_h * 0.5, 0.0)
		inter.add_child(cs_stand)
	root.add_child(inter)

	return {
		"root": root,
		"bath_id": bath_id,
		"water_mesh": water_mesh,
		"water_max_h": 0.062,
		"slots": slot_nodes,
		"bubbles": bubbles,
		"air_led_mat": air_led_mat,
		"light_mat": light_mat,
	}


func ensure_bath_slot_visuals(sn: Dictionary, slot_state: String) -> void:
	## Lazily builds a Mini-DWC cell's plug, HeroSprout rig & roots only when that cell is occupied.
	if slot_state == "empty":
		return
	var bath: Node3D = sn.get("bath_parent", null) as Node3D
	if bath == null or not is_instance_valid(bath):
		return
	var px: float = float(sn.get("px", 0.0))
	var pz: float = float(sn.get("pz", 0.0))
	var tray_y: float = float(sn.get("tray_y", 0.072))
	var cell_key: String = String(sn.get("cell_key", ""))

	if sn.get("plug", null) == null:
		var plug := Node3D.new()
		plug.position = Vector3(px, tray_y + 0.011, pz)
		bath.add_child(plug)
		var plug_mesh := add_cyl(plug, 0.0165, 0.0145, 0.028, Vector3.ZERO, sn["earth_plug_mat"], Vector3.ZERO, 12)
		plug_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_cyl(plug, 0.0110, 0.0110, 0.0005, Vector3(0.0, 0.0141, 0.0), sn["plug_damp_mat"], Vector3.ZERO, 12).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_cyl(plug, 0.0046, 0.0038, 0.0006, Vector3(0.0, 0.0143, 0.0), sn["plug_cavity_mat"], Vector3.ZERO, 10).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var dormant_seed := add_cyl(plug, 0.0017, 0.0013, 0.0026, Vector3(0.0, 0.0148, 0.0), sn["seed_speck_mat"], Vector3(24, 15, 18), 6)
		dormant_seed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sn["plug"] = plug
		sn["plug_mesh"] = plug_mesh
		sn["dormant_seed"] = dormant_seed

	if slot_state in ["sprouting", "rooted"] and (sn.get("sprout_rig", {}) as Dictionary).is_empty():
		var sp_yaw := _pheno_hash01(cell_key, 0) * TAU
		var sp_tx := lerpf(-0.10, 0.10, _pheno_hash01(cell_key, 1))
		var sp_tz := lerpf(-0.10, 0.10, _pheno_hash01(cell_key, 2))
		var sprout_rig := build_hero_sprout_rig(bath)
		var sprout: Node3D = sprout_rig["root"]
		sprout.position = Vector3(
			px + lerpf(-0.0018, 0.0018, _pheno_hash01(cell_key, 6)),
			tray_y + 0.0245,
			pz + lerpf(-0.0018, 0.0018, _pheno_hash01(cell_key, 7))
		)
		sprout.rotation = Vector3(sp_tx, sp_yaw, sp_tz)
		sn["sprout"] = sprout
		sn["sprout_rig"] = sprout_rig

	if slot_state == "rooted" and sn.get("roots", null) == null:
		var roots := Node3D.new()
		roots.position = Vector3(px, tray_y - 0.012, pz)
		roots.rotation.y = _pheno_hash01(cell_key, 8) * TAU
		bath.add_child(roots)
		for ri_t in range(3):
			var rx := (float(ri_t) - 1.0) * 0.005
			var rz := 0.004 if ri_t == 1 else -0.003
			var r_cyl := add_cyl(roots, 0.0014, 0.0007, 0.032, Vector3(rx, -0.016, rz), sn["root_mat"], Vector3(0, 0, (ri_t - 1) * 8), 6)
			r_cyl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sn["roots"] = roots


# ==============================================================================
# 2B. SCULPTED CYLINDRICAL BENCHTOP STEAM AUTOCLAVE (121 C / 15 PSI)
# ==============================================================================

func build_lab_autoclave(parent: Node3D, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	## Realistic horizontal cylindrical stainless-steel benchtop steam autoclave on a
	## compact brushed stainless laboratory pedestal with radial handwheel pressure door,
	## analog Bourdon pressure/temperature dial gauge, safety relief valve & drip tray.
	var root := Node3D.new()
	root.name = "LabSteamAutoclave"
	parent.add_child(root)

	var steel := pbr_mat("brushed_steel", Color(0.80, 0.83, 0.86))
	steel.metallic = 0.52
	steel.roughness = 0.34
	var dark_steel := pbr_mat("anodized_alu", Color(0.32, 0.36, 0.40))
	var door_steel := pbr_mat("brushed_steel", Color(0.64, 0.68, 0.72))
	door_steel.metallic = 0.56
	door_steel.roughness = 0.30
	var chamber_steel := pbr_mat("brushed_steel", Color(0.87, 0.90, 0.93))
	chamber_steel.metallic = 0.58
	chamber_steel.roughness = 0.26
	var brass := pbr_mat("brass", Color(0.76, 0.60, 0.28))
	var rubber := pbr_mat("rubber", Color(0.14, 0.15, 0.17))
	var gasket_red := pbr_mat("rubber", Color(0.72, 0.22, 0.18))
	var dial_face := pbr_mat("hdpe", Color(0.96, 0.95, 0.91))
	var rockwool_pack := pbr_mat("hdpe", Color(0.86, 0.84, 0.78))
	var rockwool_cube := pbr_mat("rubber", Color(0.48, 0.42, 0.32))

	# 1. Compact Stainless Pedestal Table (0.58 m x 0.54 m x 0.84 m)
	var stand_w := 0.58
	var stand_d := 0.54
	var stand_h := 0.84
	for sx in [-stand_w * 0.44, stand_w * 0.44]:
		for sz in [-stand_d * 0.42, stand_d * 0.42]:
			add_cyl(root, 0.018, 0.018, stand_h - 0.03, Vector3(sx, (stand_h - 0.03) * 0.5 + 0.015, sz), dark_steel, Vector3.ZERO, 14)
			add_cyl(root, 0.028, 0.030, 0.022, Vector3(sx, 0.011, sz), rubber, Vector3.ZERO, 14)
	add_extrusion(root, Vector3(stand_w, 0.030, stand_d), Vector3(0.0, stand_h, 0.0), steel)
	add_extrusion(root, Vector3(stand_w - 0.06, 0.020, stand_d - 0.06), Vector3(0.0, 0.26, 0.0), dark_steel)

	# Spare sealed basalt rockwool plug packs neatly stacked on lower stainless shelf
	for pi in range(2):
		var py := 0.295 + float(pi) * 0.056
		add_extrusion(root, Vector3(0.24, 0.048, 0.16), Vector3(-0.08, py, 0.04), rockwool_pack)
		add_extrusion(root, Vector3(0.22, 0.036, 0.14), Vector3(-0.08, py + 0.002, 0.04), rockwool_cube)
	# Stainless perforated sterilization basket resting beside spare packs
	add_cyl(root, 0.082, 0.076, 0.11, Vector3(0.14, 0.325, 0.04), steel, Vector3.ZERO, 16)
	add_cyl(root, 0.086, 0.086, 0.008, Vector3(0.14, 0.380, 0.04), dark_steel, Vector3.ZERO, 16)

	var top_y := stand_h + 0.015

	# 2. Raised-Lip Brushed Stainless Drip Tray & Cylindrical Cradle Saddles
	add_extrusion(root, Vector3(0.50, 0.012, 0.46), Vector3(0.0, top_y + 0.006, 0.0), steel)
	add_extrusion(root, Vector3(0.50, 0.024, 0.012), Vector3(0.0, top_y + 0.014, 0.224), steel)
	add_extrusion(root, Vector3(0.50, 0.024, 0.012), Vector3(0.0, top_y + 0.014, -0.224), steel)
	add_extrusion(root, Vector3(0.012, 0.024, 0.44), Vector3(-0.244, top_y + 0.014, 0.0), steel)
	add_extrusion(root, Vector3(0.012, 0.024, 0.44), Vector3(0.244, top_y + 0.014, 0.0), steel)

	var cyl_y := top_y + 0.215
	var cyl_r := 0.155
	var cyl_len := 0.40
	for cz in [-0.12, 0.10]:
		add_extrusion(root, Vector3(0.26, 0.09, 0.032), Vector3(0.0, top_y + 0.055, cz), dark_steel)
		add_cyl(root, cyl_r + 0.012, cyl_r + 0.012, 0.030, Vector3(0.0, cyl_y, cz), dark_steel, Vector3(90, 0, 0), 24)

	# 3. Horizontal Cylindrical Stainless Steel Pressure Chamber + Hemispherical Rear Dome
	add_cyl(root, cyl_r, cyl_r, cyl_len, Vector3(0.0, cyl_y, -0.01), chamber_steel, Vector3(90, 0, 0), 28)
	# Twin machined reinforcing collar rings + front heavy bolted flange ring
	add_cyl(root, cyl_r + 0.018, cyl_r + 0.018, 0.026, Vector3(0.0, cyl_y, 0.185), steel, Vector3(90, 0, 0), 28)
	add_cyl(root, cyl_r + 0.010, cyl_r + 0.010, 0.020, Vector3(0.0, cyl_y, -0.195), steel, Vector3(90, 0, 0), 28)
	# Rear chamfered/domed pressure vessel cap
	var dome := MeshInstance3D.new()
	var dsm := SphereMesh.new()
	dsm.radius = cyl_r
	dsm.height = cyl_r * 1.45
	dsm.radial_segments = 24
	dsm.rings = 12
	dome.mesh = dsm
	dome.material_override = chamber_steel
	dome.position = Vector3(0.0, cyl_y, -0.205)
	dome.scale = Vector3(1.0, 1.0, 0.45)
	root.add_child(dome)

	# 4. Heavy Hinged Front Pressure Door, Red Silicone Gasket & 6-Spoke Radial Locking Handwheel
	add_cyl(root, cyl_r + 0.008, cyl_r + 0.008, 0.010, Vector3(0.0, cyl_y, 0.201), gasket_red, Vector3(90, 0, 0), 24)
	add_cyl(root, cyl_r + 0.004, cyl_r + 0.012, 0.026, Vector3(0.0, cyl_y, 0.214), door_steel, Vector3(90, 0, 0), 24)
	# Side heavy hinge knuckle on left (-X)
	add_cyl(root, 0.016, 0.016, 0.12, Vector3(-cyl_r - 0.018, cyl_y, 0.204), steel, Vector3.ZERO, 12)
	add_extrusion(root, Vector3(0.055, 0.022, 0.022), Vector3(-cyl_r + 0.005, cyl_y + 0.036, 0.214), steel)
	add_extrusion(root, Vector3(0.055, 0.022, 0.022), Vector3(-cyl_r + 0.005, cyl_y - 0.036, 0.214), steel)

	# 6-spoke rotating radial locking handwheel mounted at center of front door
	var handwheel := Node3D.new()
	handwheel.name = "DoorHandwheel"
	handwheel.position = Vector3(0.0, cyl_y, 0.248)
	root.add_child(handwheel)
	add_cyl(handwheel, 0.028, 0.034, 0.036, Vector3(0.0, 0.0, -0.008), brass, Vector3(90, 0, 0), 16)
	add_cyl(handwheel, 0.016, 0.016, 0.022, Vector3(0.0, 0.0, 0.016), steel, Vector3(90, 0, 0), 14)
	var wheel_r := 0.105
	for si in range(6):
		var ang := float(si) * TAU / 6.0
		# Radial spoke
		add_cyl(handwheel, 0.0075, 0.0075, wheel_r, Vector3(cos(ang) * wheel_r * 0.5, sin(ang) * wheel_r * 0.5, 0.008), steel, Vector3(0, 0, rad_to_deg(ang) - 90.0), 10)
		# Gripped rubber handle knob on every other spoke
		if si % 2 == 0:
			add_cyl(handwheel, 0.011, 0.011, 0.034, Vector3(cos(ang) * wheel_r, sin(ang) * wheel_r, 0.022), rubber, Vector3(90, 0, 0), 10)
		# Segmented outer handwheel rim
		var mid_ang := ang + TAU / 12.0
		var seg_len := 2.0 * wheel_r * sin(TAU / 12.0) + 0.008
		add_cyl(handwheel, 0.0095, 0.0095, seg_len, Vector3(cos(mid_ang) * wheel_r, sin(mid_ang) * wheel_r, 0.008), dark_steel, Vector3(0, 0, rad_to_deg(mid_ang)), 10)

	# 5. Top Steam Manifold, Analog Bourdon Pressure/Temperature Dial Gauge & Safety Relief Valve
	var gauge_y := cyl_y + cyl_r + 0.095
	add_cyl(root, 0.012, 0.015, 0.068, Vector3(0.0, cyl_y + cyl_r + 0.032, 0.06), brass, Vector3.ZERO, 12)
	add_cyl(root, 0.056, 0.056, 0.028, Vector3(0.0, gauge_y, 0.06), brass, Vector3(90, 0, 0), 22)
	add_cyl(root, 0.048, 0.048, 0.008, Vector3(0.0, gauge_y, 0.072), dial_face, Vector3(90, 0, 0), 22)
	add_cyl(root, 0.050, 0.050, 0.006, Vector3(0.0, gauge_y, 0.079), glass_mat(Color(0.90, 0.96, 1.0), 0.25), Vector3(90, 0, 0), 20)
	# Dial scale tick marks + 121 C / 15 psi red sterilization arc marker
	for ti in range(7):
		var ta := deg_to_rad(lerpf(-120.0, 110.0, float(ti) / 6.0))
		var tcol := gasket_red if ti >= 5 else rubber
		add_extrusion(root, Vector3(0.0035, 0.009, 0.002), Vector3(sin(ta) * 0.038, gauge_y + cos(ta) * 0.038, 0.077), tcol, Vector3(0, 0, -rad_to_deg(ta)))
	# Rotating pressure/temperature needle pivot
	var needle := Node3D.new()
	needle.name = "PressureNeedle"
	needle.position = Vector3(0.0, gauge_y, 0.078)
	needle.rotation_degrees = Vector3(0.0, 0.0, 120.0) # 0 psi resting on left stop
	root.add_child(needle)
	add_cyl(needle, 0.0055, 0.0055, 0.005, Vector3.ZERO, brass, Vector3(90, 0, 0), 10)
	add_extrusion(needle, Vector3(0.0032, 0.036, 0.002), Vector3(0.0, 0.015, 0.001), gasket_red)

	# Spring-loaded brass pressure relief valve & rear steam condenser exhaust pipe
	add_cyl(root, 0.016, 0.018, 0.062, Vector3(0.088, cyl_y + cyl_r + 0.024, -0.02), brass, Vector3(0, 0, -20), 12)
	add_cyl(root, 0.020, 0.020, 0.012, Vector3(0.098, cyl_y + cyl_r + 0.056, -0.02), gasket_red, Vector3(0, 0, -20), 12)
	add_curved_hose(root, [
		Vector3(-0.080, cyl_y + cyl_r - 0.005, -0.08),
		Vector3(-0.115, cyl_y + cyl_r + 0.048, -0.10),
		Vector3(-0.165, cyl_y + 0.04, -0.14),
		Vector3(-0.185, top_y + 0.035, -0.16),
	], 0.008, brass)

	# 6. Side-Right Front Control Panel Pod with Live Tri-State Cycle Status LED & Water Sight Column
	var ctrl_pos := Vector3(0.205, top_y + 0.095, 0.14)
	add_extrusion(root, Vector3(0.068, 0.145, 0.11), ctrl_pos, dark_steel)
	var led_mat := emissive_mat(Color(0.24, 0.62, 0.92), 1.4)
	add_cyl(root, 0.012, 0.012, 0.010, ctrl_pos + Vector3(0.0, 0.036, 0.056), steel, Vector3(90, 0, 0), 12)
	add_cyl(root, 0.0085, 0.0085, 0.014, ctrl_pos + Vector3(0.0, 0.036, 0.058), led_mat, Vector3(90, 0, 0), 12)
	# Mechanical cycle toggle & boiler fill cap
	add_cyl(root, 0.012, 0.012, 0.018, ctrl_pos + Vector3(0.0, -0.022, 0.056), steel, Vector3(90, 0, 0), 12)
	add_cyl(root, 0.018, 0.018, 0.022, ctrl_pos + Vector3(0.0, 0.082, -0.01), brass, Vector3.ZERO, 12)

	# Interactive solid collider covering stand + autoclave cylinder
	var inter := HydroInteractableScript.new()
	inter.setup("autoclave", "autoclave", prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(stand_w + 0.02, stand_h + 0.56, stand_d + 0.04)
	cs.shape = bs
	cs.position = Vector3(0.0, (stand_h + 0.56) * 0.5, 0.0)
	inter.add_child(cs)
	root.add_child(inter)

	return {
		"root": root,
		"needle": needle,
		"led_mat": led_mat,
		"handwheel": handwheel,
	}


func _build_nutrient_jug(parent: Node3D, base_pos: Vector3, body_col: Color, cap_col: Color) -> void:
	var jug_mat := pbr_mat("hdpe", Color(0.92, 0.91, 0.88))
	var band_mat := pbr_mat("hdpe", body_col)
	var cap_mat := pbr_mat("hdpe", cap_col)
	# Rounded cylindrical-shoulder 4 L chemical jug
	add_cyl(parent, 0.088, 0.092, 0.22, base_pos + Vector3(0.0, 0.11, 0.0), jug_mat, Vector3.ZERO, 16)
	add_cyl(parent, 0.090, 0.090, 0.11, base_pos + Vector3(0.0, 0.11, 0.0), band_mat, Vector3.ZERO, 16)
	# Tapered shoulder + neck collar + ribbed screw cap + translucent level-window strip
	add_cyl(parent, 0.028, 0.086, 0.06, base_pos + Vector3(0.0, 0.25, 0.0), jug_mat, Vector3.ZERO, 16)
	add_cyl(parent, 0.032, 0.032, 0.009, base_pos + Vector3(0.0, 0.278, 0.0), cap_mat, Vector3.ZERO, 14)
	add_cyl(parent, 0.026, 0.026, 0.028, base_pos + Vector3(0.0, 0.296, 0.0), cap_mat, Vector3.ZERO, 14)
	add_extrusion(parent, Vector3(0.010, 0.17, 0.006), base_pos + Vector3(-0.070, 0.11, 0.056), glass_mat(body_col.lightened(0.25), 0.58), Vector3(0, -48, 0))
	# Molded side pouring handle
	add_curved_hose(parent, [
		base_pos + Vector3(0.055, 0.25, 0.0),
		base_pos + Vector3(0.105, 0.22, 0.0),
		base_pos + Vector3(0.105, 0.13, 0.0),
		base_pos + Vector3(0.082, 0.11, 0.0),
	], 0.011, jug_mat)


func _build_cal_buffer_bottle(parent: Node3D, base_pos: Vector3, band_col: Color) -> void:
	## Compact sculpted 250 mL laboratory calibration buffer bottle (pH 7.00 / pH 4.01 / EC 1.413 mS/cm)
	var bottle_mat := glass_mat(Color(0.90, 0.94, 0.96), 0.52)
	var liq_mat := glass_mat(band_col.lightened(0.22), 0.72)
	var band_mat := pbr_mat("hdpe", band_col)
	var cap_mat := pbr_mat("hdpe", band_col.darkened(0.18))
	add_cyl(parent, 0.026, 0.027, 0.085, base_pos + Vector3(0.0, 0.043, 0.0), bottle_mat, Vector3.ZERO, 14)
	add_cyl(parent, 0.023, 0.023, 0.058, base_pos + Vector3(0.0, 0.032, 0.0), liq_mat, Vector3.ZERO, 12)
	add_cyl(parent, 0.0275, 0.0275, 0.032, base_pos + Vector3(0.0, 0.046, 0.0), band_mat, Vector3.ZERO, 14)
	add_cyl(parent, 0.013, 0.025, 0.018, base_pos + Vector3(0.0, 0.094, 0.0), bottle_mat, Vector3.ZERO, 12)
	add_cyl(parent, 0.015, 0.015, 0.018, base_pos + Vector3(0.0, 0.110, 0.0), cap_mat, Vector3.ZERO, 12)


# ==============================================================================
# 3. MODULAR EXTRUSION RACK (1-TIER BENCH OR 2-TIER VERTICAL NFT RACK)
# ==============================================================================

func build_rack_visual(parent: Node3D, rack: Dictionary, prompt_cb: Callable, interact_cb: Callable) -> Node3D:
	var root := Node3D.new()
	root.name = "Rack_" + String(rack["id"])
	parent.add_child(root)

	var w: float = float(rack["width_m"])
	var d: float = float(rack["depth_m"])
	var h: float = float(rack["height_m"])
	var is_3tier := (String(rack.get("type", "")) == "nft_3tier") or (int(rack.get("tiers", 1)) >= 3)
	var alu := pbr_mat("anodized_alu", Color(0.74, 0.78, 0.82))
	var cnc_steel := pbr_mat("brushed_steel", Color(0.56, 0.60, 0.65))
	var joint := pbr_mat("anodized_alu", Color(0.24, 0.27, 0.30))
	var rubber := pbr_mat("rubber", Color(0.15, 0.16, 0.18))
	var post_r := 0.022 if is_3tier else 0.020

	# 4 vertical extruded corner posts (octagonal/cylindrical profile + corner collars + rubber feet)
	for sx in [-w * 0.5 + 0.03, w * 0.5 - 0.03]:
		for sz in [-d * 0.5 + 0.03, d * 0.5 - 0.03]:
			add_cyl(root, post_r, post_r, h - 0.02, Vector3(sx, h * 0.5 + 0.01, sz), alu, Vector3.ZERO, 8)
			add_cyl(root, 0.030, 0.034, 0.024, Vector3(sx, 0.012, sz), rubber, Vector3.ZERO, 12)
			# Top cap + bracket collar
			add_cyl(root, 0.026, 0.026, 0.028, Vector3(sx, h, sz), joint, Vector3.ZERO, 8)

	# Horizontal perimeter rails at sump base (0.10m), every grow tier, and top light gantry (h - 0.04)
	var rail_ys: Array[float] = [0.10]
	for ty in rack["tier_heights"]:
		rail_ys.append(float(ty) - 0.05)
	rail_ys.append(h - 0.04)

	for ry in rail_ys:
		# Front & back long rails (along X)
		for sz in [-d * 0.5 + 0.03, d * 0.5 - 0.03]:
			add_cyl(root, 0.015, 0.015, w - 0.06, Vector3(0.0, ry, sz), alu, Vector3(0, 0, 90), 8)
		# Left & right cross-bars (along Z)
		for sx in [-w * 0.5 + 0.03, w * 0.5 - 0.03]:
			add_cyl(root, 0.015, 0.015, d - 0.06, Vector3(sx, ry, 0.0), alu, Vector3(90, 0, 0), 8)
			add_cyl(root, 0.025, 0.025, 0.036, Vector3(sx, ry, -d * 0.5 + 0.03), joint, Vector3.ZERO, 8)
			add_cyl(root, 0.025, 0.025, 0.036, Vector3(sx, ry, d * 0.5 - 0.03), joint, Vector3.ZERO, 8)

	# Nadya's CNC-machined 3-Tier Fixed-Height Stacked LED structural hardware:
	# Corner CNC gusset brackets + fixed under-tier slim LED carrier bars + rear diagonal X-brace!
	if is_3tier:
		var cnc_node := Node3D.new()
		cnc_node.name = "NadyaCnc3TierBrackets"
		root.add_child(cnc_node)
		var tier_hs: Array = rack.get("tier_heights", [0.58, 1.12, 1.66])
		var led_mount_ys: Array[float] = []
		if tier_hs.size() >= 3:
			led_mount_ys = [float(tier_hs[1]) - 0.085, float(tier_hs[2]) - 0.085, h - 0.065]
		else:
			led_mount_ys = [1.04, 1.58, h - 0.065]
		for my in led_mount_ys:
			# Rigid fixed-height slim twin LED carrier rails mounted directly beneath each upper shelf & top gantry
			for bz in [-0.165, 0.165]:
				add_extrusion(cnc_node, Vector3(w - 0.12, 0.016, 0.026), Vector3(0.0, my, bz), cnc_steel)
			# CNC machined side gusset plates clamping fixed LED carrier to vertical posts
			for sx in [-w * 0.5 + 0.048, w * 0.5 - 0.048]:
				add_extrusion(cnc_node, Vector3(0.022, 0.060, d - 0.10), Vector3(sx, my + 0.014, 0.0), cnc_steel)
		# Rear anti-racking steel tension diagonal struts
		add_tube_segment(cnc_node, Vector3(-w * 0.5 + 0.04, 0.14, -d * 0.5 + 0.03), Vector3(w * 0.5 - 0.04, h - 0.08, -d * 0.5 + 0.03), 0.008, cnc_steel)
		add_tube_segment(cnc_node, Vector3(w * 0.5 - 0.04, 0.14, -d * 0.5 + 0.03), Vector3(-w * 0.5 + 0.04, h - 0.08, -d * 0.5 + 0.03), 0.008, cnc_steel)

	# Slotted sump deck plate at y = 0.11
	add_extrusion(root, Vector3(w - 0.08, 0.020, d - 0.08), Vector3(0.0, 0.11, 0.0), pbr_mat("brushed_steel", Color(0.42, 0.45, 0.48)))

	# Split solid physics collision (layer 1) from raycast interactable (layer 2) so the
	# sump bay (y = 0.125..0.55) remains completely unobstructed for direct reservoir aiming/clicking!
	var solid_body := StaticBody3D.new()
	solid_body.name = "RackSolidCollider"
	solid_body.collision_layer = 1
	solid_body.collision_mask = 0
	var cs_solid := CollisionShape3D.new()
	var bs_solid := BoxShape3D.new()
	bs_solid.size = Vector3(w, h, d)
	cs_solid.shape = bs_solid
	cs_solid.position = Vector3(0.0, h * 0.5, 0.0)
	solid_body.add_child(cs_solid)
	root.add_child(solid_body)

	var inter := HydroInteractableScript.new()
	inter.setup("rack", String(rack["id"]), prompt_cb, interact_cb, -1, false)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	var inter_y0 := 0.48 if is_3tier else 0.62
	var inter_h := maxf(0.30, h - inter_y0)
	bs.size = Vector3(w, inter_h, d)
	cs.shape = bs
	cs.position = Vector3(0.0, inter_y0 + inter_h * 0.5, 0.0)
	inter.add_child(cs)
	root.add_child(inter)
	return root


# ==============================================================================
# 4. RESERVOIR SUMP / 10L CARBOY + PUMP + SIGHT GLASS + OPTIONAL PERISTALTIC BANK
# ==============================================================================

func build_reservoir_visual(parent: Node3D, res: Dictionary, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "Res_" + String(res["id"])
	parent.add_child(root)

	var cap_l := float(res["capacity_l"])
	var is_sump := cap_l >= 20.0 and not bool(res.get("is_dwc", false))
	var is_eco_sump := is_sump and cap_l < 25.0
	var tank_h := (0.34 if is_eco_sump else 0.38) if is_sump else 0.36
	var tank_r := 0.22 if is_sump else 0.125
	var hdpe_tank := pbr_mat("hdpe", Color(0.22, 0.26, 0.30) if is_sump else Color(0.90, 0.90, 0.87))
	var lid_mat := pbr_mat("hdpe", Color(0.16, 0.46, 0.38) if is_eco_sump else (Color(0.14, 0.38, 0.48) if is_sump else Color(0.18, 0.45, 0.62)))
	var steel := pbr_mat("brushed_steel", Color(0.72, 0.75, 0.78))
	var brass := pbr_mat("brushed_steel", Color(0.84, 0.68, 0.32))
	var hose_mat := pbr_mat("rubber", Color(0.12, 0.13, 0.15))

	# Sculpted ribbed cylindrical/stadium HDPE vessel
	if is_sump:
		# Twin-lobed molded 30 L HDPE bench sump (capsule/cylinder blend for sculpted look)
		add_cyl(root, tank_r, tank_r * 0.96, tank_h, Vector3(-0.14, tank_h * 0.5, 0.0), hdpe_tank, Vector3.ZERO, 18)
		add_cyl(root, tank_r, tank_r * 0.96, tank_h, Vector3(0.14, tank_h * 0.5, 0.0), hdpe_tank, Vector3.ZERO, 18)
		add_extrusion(root, Vector3(0.28, tank_h, tank_r * 1.92), Vector3(0.0, tank_h * 0.5, 0.0), hdpe_tank)
		# Molded reinforcement ribs + inspection port lid
		add_extrusion(root, Vector3(0.30, 0.025, tank_r * 2.02), Vector3(0.0, tank_h - 0.015, 0.0), lid_mat)
		add_cyl(root, tank_r * 1.03, tank_r * 1.03, 0.026, Vector3(-0.14, tank_h - 0.015, 0.0), lid_mat, Vector3.ZERO, 18)
		add_cyl(root, tank_r * 1.03, tank_r * 1.03, 0.026, Vector3(0.14, tank_h - 0.015, 0.0), lid_mat, Vector3.ZERO, 18)
		# Threaded sampling / dosing hatch cap + twin inline pH & EC sensor probe glands on sump lid
		add_cyl(root, 0.075, 0.075, 0.032, Vector3(-0.12, tank_h + 0.016, 0.0), pbr_mat("hdpe", Color(0.28, 0.62, 0.72)), Vector3.ZERO, 16)
		add_cyl(root, 0.015, 0.017, 0.042, Vector3(0.10, tank_h + 0.020, -0.05), steel, Vector3.ZERO, 12)
		add_cyl(root, 0.011, 0.011, 0.026, Vector3(0.10, tank_h + 0.052, -0.05), pbr_mat("hdpe", Color(0.20, 0.72, 0.88)), Vector3.ZERO, 10)
		add_cyl(root, 0.015, 0.017, 0.042, Vector3(0.17, tank_h + 0.020, -0.05), steel, Vector3.ZERO, 12)
		add_cyl(root, 0.011, 0.011, 0.026, Vector3(0.17, tank_h + 0.052, -0.05), pbr_mat("hdpe", Color(0.88, 0.64, 0.20)), Vector3.ZERO, 10)
	else:
		# 10 L Cylindrical HDPE Trial Carboy with tapered shoulder + wide screw cap
		add_cyl(root, tank_r, tank_r * 0.98, tank_h * 0.80, Vector3(0.0, tank_h * 0.40, 0.0), hdpe_tank, Vector3.ZERO, 20)
		add_cyl(root, 0.042, tank_r, tank_h * 0.16, Vector3(0.0, tank_h * 0.88, 0.0), hdpe_tank, Vector3.ZERO, 18)
		add_cyl(root, 0.044, 0.044, 0.034, Vector3(0.0, tank_h + 0.005, 0.0), lid_mat, Vector3.ZERO, 16)

	# Translucent external water-level sight-glass tube on front (+Z face) with graduation tick rings
	var sg_x := 0.08 if is_sump else 0.0
	var sg_z := (tank_r + 0.022)
	var sg_h := tank_h * 0.74
	var sg_tube := add_cyl(root, 0.014, 0.014, sg_h, Vector3(sg_x, tank_h * 0.44, sg_z), glass_mat(Color(0.85, 0.95, 1.0), 0.28), Vector3.ZERO, 12)
	sg_tube.set_meta("ghost_front_meter", true)
	var sg_cap_lo := add_cyl(root, 0.017, 0.017, 0.018, Vector3(sg_x, tank_h * 0.44 - sg_h * 0.5, sg_z), brass, Vector3.ZERO, 10)
	sg_cap_lo.set_meta("ghost_front_meter", true)
	var sg_cap_hi := add_cyl(root, 0.017, 0.017, 0.018, Vector3(sg_x, tank_h * 0.44 + sg_h * 0.5, sg_z), brass, Vector3.ZERO, 10)
	sg_cap_hi.set_meta("ghost_front_meter", true)
	for ti in range(1, 4):
		var ty := (tank_h * 0.44 - sg_h * 0.5) + sg_h * (float(ti) / 4.0)
		add_cyl(root, 0.016, 0.016, 0.003, Vector3(sg_x, ty, sg_z), steel, Vector3.ZERO, 12)

	# Live scaling water column inside sight glass (blends crystal aqua -> milky white on A+B precipitation!)
	var water_col := MeshInstance3D.new()
	water_col.set_meta("ghost_front_meter", true)
	var wcm := CylinderMesh.new()
	wcm.top_radius = 0.010
	wcm.bottom_radius = 0.010
	wcm.height = sg_h - 0.02
	wcm.radial_segments = 10
	water_col.mesh = wcm
	var water_mat := emissive_mat(Color(0.18, 0.68, 0.92), 0.35)
	water_col.material_override = water_mat
	water_col.position = Vector3(sg_x, tank_h * 0.44, sg_z)
	root.add_child(water_col)

	# Visible white chalky CaSO4/Ca3(PO4)2 sediment layer at bottom of sight glass & tank floor window
	var sediment_mat := pbr_mat("hdpe", Color(0.96, 0.96, 0.94))
	sediment_mat.roughness = 0.85
	var sediment_col := MeshInstance3D.new()
	var scm := CylinderMesh.new()
	scm.top_radius = 0.0108
	scm.bottom_radius = 0.0108
	scm.height = (sg_h - 0.02) * 0.35
	scm.radial_segments = 10
	sediment_col.mesh = scm
	sediment_col.material_override = sediment_mat
	sediment_col.position = Vector3(sg_x, tank_h * 0.44 - sg_h * 0.5 + 0.02, sg_z)
	sediment_col.visible = false
	root.add_child(sediment_col)

	# Clear top inspection viewport on sump lid (shows liquid clarity & white chalky precipitate inside tank!)
	var lid_window_mat := emissive_mat(Color(0.18, 0.68, 0.92), 0.22)
	var lid_sediment_mesh: MeshInstance3D = null
	if is_sump:
		add_cyl(root, 0.078, 0.078, 0.008, Vector3(-0.12, tank_h + 0.032, 0.0), steel, Vector3.ZERO, 16)
		add_cyl(root, 0.068, 0.068, 0.006, Vector3(-0.12, tank_h + 0.035, 0.0), lid_window_mat, Vector3.ZERO, 16)
		lid_sediment_mesh = add_cyl(root, 0.056, 0.056, 0.004, Vector3(-0.12, tank_h + 0.037, 0.0), sediment_mat, Vector3.ZERO, 14)
		lid_sediment_mesh.visible = false

	# External Mag-Drive Circulation Pump mounted right next to tank (+X side)
	var px := (0.44 if is_sump else 0.22)
	var pump_body_mat := pbr_mat("anodized_alu", Color(0.20, 0.23, 0.28))
	var pump_r := 0.044 if is_eco_sump else 0.056
	var pump_len := 0.105 if is_eco_sump else 0.13
	add_cyl(root, pump_r, pump_r, pump_len, Vector3(px, 0.085, 0.0), pump_body_mat, Vector3(0, 0, 90), 16)
	# Cooling fin collar rings around motor body
	for fx in [-0.032, 0.0, 0.032]:
		add_cyl(root, pump_r + 0.005, pump_r + 0.005, 0.008, Vector3(px + fx * (0.8 if is_eco_sump else 1.0), 0.085, 0.0), steel, Vector3(0, 0, 90), 16)
	# Volute head, brass discharge manifold, quarter-turn isolation valve & analog pressure gauge
	add_cyl(root, 0.062, 0.062, 0.042, Vector3(px - 0.072, 0.085, 0.0), pbr_mat("hdpe", Color(0.18, 0.36, 0.52)), Vector3(0, 0, 90), 16)
	add_cyl(root, 0.014, 0.014, 0.072, Vector3(px - 0.072, 0.146, 0.0), brass, Vector3.ZERO, 10)
	add_capsule(root, 0.007, 0.052, Vector3(px - 0.048, 0.155, 0.018), pbr_mat("hdpe", Color(0.82, 0.18, 0.14)), Vector3(0, 0, 90))
	# Mini discharge pressure gauge facing forward (+Z)
	add_cyl(root, 0.022, 0.022, 0.014, Vector3(px - 0.072, 0.156, 0.022), brass, Vector3(90, 0, 0), 14)
	add_cyl(root, 0.018, 0.018, 0.004, Vector3(px - 0.072, 0.156, 0.030), pbr_mat("hdpe", Color(0.95, 0.94, 0.90)), Vector3(90, 0, 0), 14)
	add_extrusion(root, Vector3(0.003, 0.014, 0.002), Vector3(px - 0.069, 0.160, 0.033), pbr_mat("hdpe", Color(0.80, 0.16, 0.14)), Vector3(0, 0, -32))
	add_cyl(root, 0.045, 0.055, 0.030, Vector3(px, 0.015, 0.0), pbr_mat("rubber", Color(0.14, 0.14, 0.16)), Vector3.ZERO, 12)
	# Live pump status LED inside machined metallic bezel
	add_cyl(root, 0.015, 0.015, 0.008, Vector3(px + 0.02, 0.145, 0.026), steel, Vector3(90, 0, 0), 10)
	var pump_led_mat := emissive_mat(Color(0.85, 0.22, 0.18), 1.4)
	var pump_led := add_cyl(root, 0.011, 0.011, 0.012, Vector3(px + 0.02, 0.145, 0.03), pump_led_mat, Vector3(90, 0, 0), 10)
	# Suction hose from tank to pump
	add_curved_hose(root, [
		Vector3(px - 0.085, 0.085, 0.0),
		Vector3((0.34 if is_sump else 0.12), 0.085, 0.0),
	], 0.012, hose_mat)

	# Optional 4-Head Peristaltic Rule-Based Auto-Dosing Pump Bank (Part A / Part B / pH-Down / pH-Up)
	# Mounted cleanly on the front wall left of the sight glass (zero tank wall clipping!)
	var peri_root := Node3D.new()
	peri_root.name = "PeristalticBank"
	peri_root.position = Vector3(-0.145 if is_sump else -0.02, 0.24, (tank_r + 0.040) if is_sump else (tank_r + 0.044))
	root.add_child(peri_root)
	add_extrusion(peri_root, Vector3(0.295, 0.105, 0.064), Vector3.ZERO, pbr_mat("anodized_alu", Color(0.26, 0.29, 0.34)))
	# Rear standoff mounting brackets bolting the housing onto the tank front face
	for bx in [-0.11, 0.11]:
		add_extrusion(peri_root, Vector3(0.018, 0.075, 0.020), Vector3(bx, 0.0, -0.036), steel)
	var rotors: Array[Node3D] = []
	var head_cols := [
		Color(0.18, 0.68, 0.85), # Head 0: Part A (teal)
		Color(0.92, 0.68, 0.20), # Head 1: Part B (amber)
		Color(0.92, 0.30, 0.20), # Head 2: pH Down (red)
		Color(0.64, 0.34, 0.84), # Head 3: pH Up (violet)
	]
	for hi in range(4):
		var hx := -0.102 + float(hi) * 0.068
		# Translucent cylindrical polycarbonate pump housing
		add_cyl(peri_root, 0.027, 0.027, 0.034, Vector3(hx, 0.0, 0.044), glass_mat(Color(0.86, 0.92, 0.96), 0.42), Vector3(90, 0, 0), 14)
		# Spinning 3-roller rotor hub inside
		var rotor := Node3D.new()
		rotor.position = Vector3(hx, 0.0, 0.044)
		peri_root.add_child(rotor)
		add_cyl(rotor, 0.0085, 0.0085, 0.028, Vector3.ZERO, steel, Vector3(90, 0, 0), 10)
		for ri in range(3):
			var ang := float(ri) * TAU / 3.0
			add_cyl(rotor, 0.0065, 0.0065, 0.024, Vector3(cos(ang) * 0.0145, sin(ang) * 0.0145, 0.0), pbr_mat("hdpe", head_cols[hi]), Vector3(90, 0, 0), 8)
		rotors.append(rotor)
		# Micro silicone dosing tube descending from pump head
		add_cyl(peri_root, 0.0036, 0.0036, 0.095, Vector3(hx, -0.062, 0.044), pbr_mat("rubber", head_cols[hi]), Vector3.ZERO, 8)
	var peri_led_mat := emissive_mat(Color(0.22, 0.88, 0.55), 1.4)
	add_cyl(peri_root, 0.007, 0.007, 0.010, Vector3(0.130, 0.038, 0.035), peri_led_mat, Vector3(90, 0, 0), 10)
	peri_root.visible = bool(res["peristaltic_installed"])

	# Interactive collider (raycast + solid if standalone)
	var inter := HydroInteractableScript.new()
	inter.setup("reservoir", String(res["id"]), prompt_cb, interact_cb, -1, String(res["rack_id"]) == "")
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(0.95 if is_sump else 0.52, tank_h + 0.16, tank_r * 2.2 + 0.14)
	cs.shape = bs
	cs.position = Vector3(0.06, (tank_h + 0.12) * 0.5, 0.02)
	inter.add_child(cs)
	root.add_child(inter)

	return {
		"root": root,
		"water_col": water_col,
		"water_mat": water_mat,
		"sediment_col": sediment_col,
		"lid_window_mat": lid_window_mat,
		"lid_sediment_mesh": lid_sediment_mesh,
		"sg_base_y": tank_h * 0.44 - sg_h * 0.5 + 0.01,
		"sg_max_h": sg_h - 0.02,
		"pump_led_mat": pump_led_mat,
		"pump_led": pump_led,
		"peri_root": peri_root,
		"peri_rotors": rotors,
		"peri_led_mat": peri_led_mat,
	}


# ==============================================================================
# 5. NFT GROW CHANNEL (110MM PROFILE · HEX-PACKED SITES · OPEN EMPTY HOLES)
# ==============================================================================

func _build_hollow_nft_gully_meshes(len_x: float, gully_w: float, gully_h: float, site_xs_raw: Array[float], hole_r: float = 0.025) -> Dictionary:
	## Builds a watertight hollow 110 mm chamfered white PVC NFT channel with genuine open
	## 50 mm circular cutout ports punched cleanly through the top deck into a dark interior cavity.
	var half_l := len_x * 0.5
	var half_w := gully_w * 0.5
	var half_h := gully_h * 0.5
	var cham := 0.006
	var deck_hw := half_w - cham # 0.050 m half-width (100 mm flat top deck)

	var sorted_xs: Array[float] = []
	for x_v in site_xs_raw:
		sorted_xs.append(x_v)
	sorted_xs.sort()

	var st_outer := SurfaceTool.new()
	st_outer.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_rim := SurfaceTool.new()
	st_rim.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_inner := SurfaceTool.new()
	st_inner.begin(Mesh.PRIMITIVE_TRIANGLES)

	# 1. Exterior chamfered gully walls & bottom slab (hollow inside — top deck built with real circular holes!)
	var prof_y: Array[float] = [half_h, half_h - cham, -half_h + cham, -half_h, -half_h, -half_h + cham, half_h - cham, half_h]
	var prof_z: Array[float] = [deck_hw, half_w, half_w, deck_hw, -deck_hw, -half_w, -half_w, -deck_hw]
	for pi in range(prof_y.size() - 1):
		var y0 := prof_y[pi]
		var z0 := prof_z[pi]
		var y1 := prof_y[pi + 1]
		var z1 := prof_z[pi + 1]
		var a := Vector3(-half_l, y0, z0)
		var b := Vector3(half_l, y0, z0)
		var c := Vector3(half_l, y1, z1)
		var d := Vector3(-half_l, y1, z1)
		var mid_n := Vector3(0.0, (y0 + y1) * 0.5, (z0 + z1) * 0.5).normalized()
		if absf(y0 - y1) < 0.0001 and y0 < 0.0:
			mid_n = Vector3.DOWN
		elif absf(z0 - z1) < 0.0001:
			mid_n = Vector3(0.0, 0.0, 1.0 if z0 > 0.0 else -1.0)
		_st_add_quad(st_outer, a, b, c, d, mid_n, true)

	# 2. Hollow interior dark damp channel floor & inner sidewalls (visible looking down through empty holes!)
	var in_hw := deck_hw - 0.005
	var in_y_bot := -half_h + 0.007
	var in_y_top := half_h - 0.005
	var in_xl := half_l - 0.012
	_st_add_quad(
		st_inner,
		Vector3(-in_xl, in_y_bot, -in_hw),
		Vector3(in_xl, in_y_bot, -in_hw),
		Vector3(in_xl, in_y_bot, in_hw),
		Vector3(-in_xl, in_y_bot, in_hw),
		Vector3.UP,
		true
	)
	_st_add_quad(
		st_inner,
		Vector3(-in_xl, in_y_top, in_hw),
		Vector3(in_xl, in_y_top, in_hw),
		Vector3(in_xl, in_y_bot, in_hw),
		Vector3(-in_xl, in_y_bot, in_hw),
		Vector3.FORWARD,
		true
	)
	_st_add_quad(
		st_inner,
		Vector3(in_xl, in_y_top, -in_hw),
		Vector3(-in_xl, in_y_top, -in_hw),
		Vector3(-in_xl, in_y_bot, -in_hw),
		Vector3(in_xl, in_y_bot, -in_hw),
		Vector3.BACK,
		true
	)

	# 3. Perforated top deck with watertight 16-sided circular 50 mm cutout bays + beveled PVC cut rims
	var cur_x := -half_l
	var hole_cnt := sorted_xs.size()
	for hi in range(hole_cnt):
		var sx: float = sorted_xs[hi]
		var hx := deck_hw
		if hi > 0:
			hx = minf(hx, (sx - sorted_xs[hi - 1]) * 0.5 - 0.002)
		if hi < hole_cnt - 1:
			hx = minf(hx, (sorted_xs[hi + 1] - sx) * 0.5 - 0.002)
		hx = minf(hx, (half_l - 0.014) - absf(sx))
		hx = maxf(hx, hole_r + 0.003)
		var bx0 := maxf(cur_x, sx - hx)
		var bx1 := minf(half_l, sx + hx)

		# Solid white deck strip before this hole bay
		if bx0 > cur_x + 0.0005:
			_st_add_quad(
				st_outer,
				Vector3(cur_x, half_h, -deck_hw),
				Vector3(bx0, half_h, -deck_hw),
				Vector3(bx0, half_h, deck_hw),
				Vector3(cur_x, half_h, deck_hw),
				Vector3.UP,
				true
			)

		# 16 perimeter vertices around rectangle [bx0, bx1] x [-deck_hw, +deck_hw] (4 segs/side, exact corners!)
		var ring_out: Array[Vector3] = []
		var ring_in: Array[Vector3] = []
		var rim_outer: Array[Vector3] = []
		var rim_inner: Array[Vector3] = []
		var rim_drop: Array[Vector3] = []
		var well_bot: Array[Vector3] = []
		var perim_pts: Array[Vector2] = []
		for si in range(4):
			var t := float(si) / 4.0
			perim_pts.append(Vector2(bx1, lerpf(-deck_hw, deck_hw, t)))
		for si in range(4):
			var t := float(si) / 4.0
			perim_pts.append(Vector2(lerpf(bx1, bx0, t), deck_hw))
		for si in range(4):
			var t := float(si) / 4.0
			perim_pts.append(Vector2(bx0, lerpf(deck_hw, -deck_hw, t)))
		for si in range(4):
			var t := float(si) / 4.0
			perim_pts.append(Vector2(lerpf(bx0, bx1, t), -deck_hw))

		var rim_r_out := hole_r + 0.0046
		for pp in perim_pts:
			var rel := Vector2(pp.x - sx, pp.y)
			var dir := rel.normalized()
			ring_out.append(Vector3(pp.x, half_h, pp.y))
			ring_in.append(Vector3(sx + dir.x * hole_r, half_h, dir.y * hole_r))
			rim_outer.append(Vector3(sx + dir.x * rim_r_out, half_h + 0.0014, dir.y * rim_r_out))
			rim_inner.append(Vector3(sx + dir.x * hole_r, half_h + 0.0008, dir.y * hole_r))
			rim_drop.append(Vector3(sx + dir.x * hole_r, half_h - 0.0060, dir.y * hole_r))
			well_bot.append(Vector3(sx + dir.x * (hole_r - 0.0006), in_y_bot + 0.0005, dir.y * (hole_r - 0.0006)))

		var seg_n := ring_out.size()
		for k in range(seg_n):
			var nk := (k + 1) % seg_n
			# White PVC perforated top deck ring surrounding the 50 mm cutout
			_st_add_quad(st_outer, ring_out[k], ring_out[nk], ring_in[nk], ring_in[k], Vector3.UP, true)
			# Crisp cool-grey molded PVC cutout rim collar & 6 mm inner cut lip
			_st_add_quad(st_rim, rim_outer[k], rim_outer[nk], rim_inner[nk], rim_inner[k], Vector3.UP, true)
			var mid_in_n := (Vector3(sx, half_h, 0.0) - (rim_inner[k] + rim_inner[nk]) * 0.5)
			mid_in_n.y = 0.0
			mid_in_n = mid_in_n.normalized()
			_st_add_quad(st_rim, rim_inner[k], rim_inner[nk], rim_drop[nk], rim_drop[k], mid_in_n, true)
			# Dark deep interior cylindrical shadow recess below the rim lip
			_st_add_quad(st_inner, rim_drop[k], rim_drop[nk], well_bot[nk], well_bot[k], mid_in_n, true)
			_st_add_tri(st_inner, Vector3(sx, in_y_bot + 0.0005, 0.0), well_bot[nk], well_bot[k], Vector3.UP, true)

		cur_x = bx1

	# Final solid white PVC deck strip after the last hole bay
	if half_l > cur_x + 0.0005:
		_st_add_quad(
			st_outer,
			Vector3(cur_x, half_h, -deck_hw),
			Vector3(half_l, half_h, -deck_hw),
			Vector3(half_l, half_h, deck_hw),
			Vector3(cur_x, half_h, deck_hw),
			Vector3.UP,
			true
		)

	return {
		"outer_mesh": st_outer.commit(),
		"rim_mesh": st_rim.commit(),
		"inner_mesh": st_inner.commit(),
	}


func build_channel_visual(parent: Node3D, ch: Dictionary, rack_width: float, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "Ch_" + String(ch["id"])
	parent.add_child(root)

	var len_x := rack_width - 0.14
	var gully_w := 0.112 # Slim commercial 110mm food-grade NFT channel profile (3 side-by-side per shelf)
	var gully_h := 0.064
	var white_pvc := pbr_mat("hdpe", Color(0.92, 0.94, 0.95))
	var rim_pvc := pbr_mat("hdpe", Color(0.74, 0.78, 0.82))
	var inner_dark := pbr_mat("rubber", Color(0.045, 0.055, 0.065))
	inner_dark.roughness = 0.78
	var cap_mat := pbr_mat("hdpe", Color(0.24, 0.28, 0.32))
	var net_cup := pbr_mat("rubber", Color(0.13, 0.14, 0.16))
	var plug_mat := pbr_mat("rockwool", Color(0.58, 0.52, 0.37))
	var basalt_plug_mat := get_basalt_wool_plug_material()
	var hose_mat := pbr_mat("rubber", Color(0.12, 0.13, 0.15))

	# Gently sloped NFT gully (1.4 deg gravity drainage toward -X drain end)
	var slope_node := Node3D.new()
	slope_node.rotation_degrees = Vector3(0.0, 0.0, 1.4)
	root.add_child(slope_node)

	# Compute hex-packed site X positions first so the hollow PVC gully cuts exact open 50 mm holes
	var n: int = int(ch["site_count"])
	var x_offsets: Array = ch.get("site_x_offsets", [])
	var site_xs: Array[float] = []
	var span := len_x - 0.22
	for i in range(n):
		var sx := 0.0
		if i < x_offsets.size():
			sx = float(x_offsets[i])
		else:
			var frac := 0.5 if n <= 1 else float(i) / float(n - 1)
			sx = lerpf(-span * 0.5, span * 0.5, frac)
		site_xs.append(sx)

	# Hollow food-grade white PVC channel with genuine open dark 50 mm circular cutout holes (ZERO fake plugs!)
	var gully_meshes := _build_hollow_nft_gully_meshes(len_x, gully_w, gully_h, site_xs, 0.025)
	var outer_mi := MeshInstance3D.new()
	outer_mi.name = "HollowPvcShell"
	outer_mi.mesh = gully_meshes["outer_mesh"]
	outer_mi.material_override = white_pvc
	slope_node.add_child(outer_mi)

	var rim_mi := MeshInstance3D.new()
	rim_mi.name = "HoleCutoutRims"
	rim_mi.mesh = gully_meshes["rim_mesh"]
	rim_mi.material_override = rim_pvc
	slope_node.add_child(rim_mi)

	var inner_mi := MeshInstance3D.new()
	inner_mi.name = "HollowInteriorCavity"
	inner_mi.mesh = gully_meshes["inner_mesh"]
	inner_mi.material_override = inner_dark
	slope_node.add_child(inner_mi)

	# Molded end caps + feed/drain elbows
	add_extrusion(slope_node, Vector3(0.026, gully_h + 0.010, gully_w + 0.010), Vector3(-len_x * 0.5, 0.0, 0.0), cap_mat)
	add_extrusion(slope_node, Vector3(0.026, gully_h + 0.010, gully_w + 0.010), Vector3(len_x * 0.5, 0.0, 0.0), cap_mat)
	# Gravity drain elbow at lower (-X) end & pressurized micro-feed valve + flow jewel at upper (+X) end
	var brass := pbr_mat("brushed_steel", Color(0.84, 0.68, 0.32))
	add_cyl(slope_node, 0.014, 0.014, 0.09, Vector3(-len_x * 0.5 + 0.03, -0.055, 0.0), cap_mat, Vector3.ZERO, 10)
	add_cyl(slope_node, 0.007, 0.007, 0.085, Vector3(len_x * 0.5 - 0.02, -0.048, 0.0), hose_mat, Vector3.ZERO, 8)
	add_cyl(slope_node, 0.010, 0.010, 0.022, Vector3(len_x * 0.5, 0.010, gully_w * 0.5 + 0.008), brass, Vector3(90, 0, 0), 10)
	var flow_led_mat := emissive_mat(Color(0.68, 0.20, 0.16), 0.7)
	add_cyl(slope_node, 0.008, 0.008, 0.010, Vector3(len_x * 0.5 - 0.040, 0.006, gully_w * 0.5 + 0.007), flow_led_mat, Vector3(90, 0, 0), 10)

	# Planting sites: empty holes stay cleanly open by default; planted net-cup + rockwool plug appear ONLY when occupied!
	var plant_nodes: Array[Node3D] = []
	var plant_visuals: Array[Dictionary] = []
	for i in range(n):
		var sx: float = site_xs[i]
		var site_pos := Vector3(sx, gully_h * 0.5, 0.0)

		# Dedicated unscaled planted net-cup flange + fibrous rockwool cube (hidden while site is empty!)
		var plug_node := Node3D.new()
		plug_node.name = "PlantedNetCup_%d" % i
		plug_node.position = site_pos
		plug_node.visible = false
		slope_node.add_child(plug_node)
		# Black flanged 50 mm net-cup rim resting cleanly over the cutout + snug inner cup sleeve
		add_cyl(plug_node, 0.0305, 0.0285, 0.0055, Vector3(0.0, 0.0032, 0.0), net_cup, Vector3.ZERO, 16)
		add_cyl(plug_node, 0.0245, 0.0215, 0.016, Vector3(0.0, -0.005, 0.0), net_cup, Vector3.ZERO, 14)
		# Snug fibrous rockwool or dark felted Martian basalt wool plug cube seated inside the net cup
		var plug_cube_mi := add_extrusion(plug_node, Vector3(0.031, 0.016, 0.031), Vector3(0.0, 0.0055, 0.0), plug_mat)

		# Live procedural plant visual root
		var p_root := Node3D.new()
		p_root.position = site_pos + Vector3(0.0, 0.013, 0.0)
		p_root.visible = false
		slope_node.add_child(p_root)

		var pvis := _populate_lettuce_rosette(p_root)
		pvis["plug_node"] = plug_node
		pvis["plug_cube_mi"] = plug_cube_mi
		pvis["earth_plug_mat"] = plug_mat
		pvis["basalt_plug_mat"] = basalt_plug_mat
		plant_nodes.append(p_root)
		plant_visuals.append(pvis)

		# Individual site interactable (click any hole / plant to seed/inspect/harvest!)
		var inter := HydroInteractableScript.new()
		inter.setup("site", String(ch["id"]), prompt_cb, interact_cb, i, false)
		var cs := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = 0.082
		cyl.height = 0.22
		cs.shape = cyl
		cs.position = site_pos + Vector3(0.0, 0.09, 0.0)
		inter.add_child(cs)
		slope_node.add_child(inter)

	return {
		"root": root,
		"plant_nodes": plant_nodes,
		"plant_visuals": plant_visuals,
		"flow_led_mat": flow_led_mat,
	}


func _populate_lettuce_rosette(p_root: Node3D) -> Dictionary:
	_ensure_rosette_meshes()
	_ensure_tomato_meshes()
	_ensure_potato_meshes()
	_ensure_dwc_root_mass_mesh()
	var outer_mat := pbr_mat("leaf", Color(0.24, 0.62, 0.19)).duplicate() as StandardMaterial3D
	var inner_mat := pbr_mat("leaf", Color(0.32, 0.72, 0.23)).duplicate() as StandardMaterial3D
	var tip_mat := pbr_mat("leaf", Color(0.32, 0.72, 0.23)).duplicate() as StandardMaterial3D
	var heart_mat := pbr_mat("leaf", Color(0.56, 0.84, 0.24)).duplicate() as StandardMaterial3D
	heart_mat.backlight = Color(0.30, 0.44, 0.08, 1.0)
	var root_mat := pbr_mat("hdpe", Color(0.95, 0.95, 0.90)).duplicate() as StandardMaterial3D
	root_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	# 1. Waldmann's Green Butterhead Lettuce 4-tier ruffled rosette sub-assembly
	var lettuce_grp := Node3D.new()
	lettuce_grp.name = "LettuceGroup"
	p_root.add_child(lettuce_grp)

	var outer_mi := MeshInstance3D.new()
	outer_mi.mesh = _outer_whorl_mesh
	outer_mi.material_override = outer_mat
	lettuce_grp.add_child(outer_mi)

	var inner_mi := MeshInstance3D.new()
	inner_mi.mesh = _inner_whorl_mesh
	inner_mi.material_override = inner_mat
	lettuce_grp.add_child(inner_mi)

	var tip_mi := MeshInstance3D.new()
	tip_mi.mesh = _inner_tips_mesh
	tip_mi.material_override = tip_mat
	tip_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lettuce_grp.add_child(tip_mi)

	var heart_mi := MeshInstance3D.new()
	heart_mi.name = "ButterheadHeart"
	heart_mi.mesh = _lettuce_heart_mesh
	heart_mi.material_override = heart_mat
	heart_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lettuce_grp.add_child(heart_mi)

	var root_mi := MeshInstance3D.new()
	root_mi.mesh = _root_tuft_mesh
	root_mi.material_override = root_mat
	root_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root_mi.position = Vector3(0.0, -0.008, 0.0)
	p_root.add_child(root_mi)

	# Trailing branching DWC root mass (visible for fruiting tomato & tuber potato crops!)
	var dwc_root_mi := MeshInstance3D.new()
	dwc_root_mi.name = "BranchingRootMass"
	dwc_root_mi.mesh = _dwc_root_mass_mesh
	dwc_root_mi.material_override = root_mat
	dwc_root_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dwc_root_mi.position = Vector3(0.0, -0.012, 0.0)
	dwc_root_mi.visible = false
	p_root.add_child(dwc_root_mi)

	# 2. Red Robin Dwarf Tomato sub-assembly:
	#    Branched woody-green bush stem + compound pinnate serrated leaves +
	#    5-petal yellow star blossoms + 2-tier ripening glossy cherry tomato trusses w/ 5-pt green star calyxes + BER caps
	var tomato_grp := Node3D.new()
	tomato_grp.name = "TomatoGroup"
	tomato_grp.visible = false
	p_root.add_child(tomato_grp)

	var tomato_stem_mat := pbr_mat("leaf", Color(0.18, 0.41, 0.14)).duplicate() as StandardMaterial3D
	tomato_stem_mat.roughness = 0.72
	tomato_stem_mat.cull_mode = BaseMaterial3D.CULL_BACK
	tomato_stem_mat.backlight_enabled = false

	var t_stem_mi := MeshInstance3D.new()
	t_stem_mi.mesh = _tomato_stem_mesh
	t_stem_mi.material_override = tomato_stem_mat
	tomato_grp.add_child(t_stem_mi)

	var t_out_mi := MeshInstance3D.new()
	t_out_mi.mesh = _tomato_outer_leaves_mesh
	t_out_mi.material_override = outer_mat
	tomato_grp.add_child(t_out_mi)

	var t_in_mi := MeshInstance3D.new()
	t_in_mi.mesh = _tomato_inner_leaves_mesh
	t_in_mi.material_override = inner_mat
	tomato_grp.add_child(t_in_mi)

	# Yellow 5-petal star tomato blossoms (cached shared materials + SHADOW_CASTING_SETTING_OFF!)
	var flower_grp := Node3D.new()
	flower_grp.name = "TomatoBlossoms"
	flower_grp.visible = false
	tomato_grp.add_child(flower_grp)
	var t_fl_p_mat: StandardMaterial3D
	if _mats.has("bot_tom_flower_petals"):
		t_fl_p_mat = _mats["bot_tom_flower_petals"]
	else:
		t_fl_p_mat = emissive_mat(Color(0.99, 0.88, 0.14), 0.30)
		t_fl_p_mat.roughness = 0.40
		t_fl_p_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_mats["bot_tom_flower_petals"] = t_fl_p_mat
	var t_fl_c_mat := pbr_mat("hdpe", Color(0.92, 0.64, 0.08))
	var t_fl_p_mi := MeshInstance3D.new()
	t_fl_p_mi.mesh = _tomato_flower_petals_mesh
	t_fl_p_mi.material_override = t_fl_p_mat
	t_fl_p_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flower_grp.add_child(t_fl_p_mi)
	var t_fl_c_mi := MeshInstance3D.new()
	t_fl_c_mi.mesh = _tomato_flower_cones_mesh
	t_fl_c_mi.material_override = t_fl_c_mat
	t_fl_c_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flower_grp.add_child(t_fl_c_mi)

	# Hanging glossy cherry tomato trusses (primary + late-ripening berries + 5-pt green star calyxes + BER caps)
	var fruit_grp := Node3D.new()
	fruit_grp.name = "TomatoFruitTrusses"
	fruit_grp.visible = false
	tomato_grp.add_child(fruit_grp)

	var fruit_mat := StandardMaterial3D.new()
	fruit_mat.albedo_color = Color(0.42, 0.72, 0.22)
	fruit_mat.roughness = 0.14
	fruit_mat.metallic = 0.02
	fruit_mat.clearcoat_enabled = true
	fruit_mat.clearcoat = 0.62
	fruit_mat.clearcoat_roughness = 0.10

	var fruit_late_mat := StandardMaterial3D.new()
	fruit_late_mat.albedo_color = Color(0.46, 0.74, 0.22)
	fruit_late_mat.roughness = 0.16
	fruit_late_mat.metallic = 0.02
	fruit_late_mat.clearcoat_enabled = true
	fruit_late_mat.clearcoat = 0.58
	fruit_late_mat.clearcoat_roughness = 0.12

	var calyx_mat: StandardMaterial3D
	if _mats.has("bot_tom_calyx"):
		calyx_mat = _mats["bot_tom_calyx"]
	else:
		calyx_mat = pbr_mat("leaf", Color(0.14, 0.39, 0.12)).duplicate() as StandardMaterial3D
		calyx_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_mats["bot_tom_calyx"] = calyx_mat

	var ber_mat := StandardMaterial3D.new()
	ber_mat.albedo_color = Color(0.09, 0.055, 0.04)
	ber_mat.roughness = 0.88

	var fr_mi := MeshInstance3D.new()
	fr_mi.mesh = _tomato_fruits_mesh
	fr_mi.material_override = fruit_mat
	fr_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fruit_grp.add_child(fr_mi)

	var fr_late_mi := MeshInstance3D.new()
	fr_late_mi.name = "TomatoFruitsLate"
	fr_late_mi.mesh = _tomato_fruits_late_mesh
	fr_late_mi.material_override = fruit_late_mat
	fr_late_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fruit_grp.add_child(fr_late_mi)

	var cal_mi := MeshInstance3D.new()
	cal_mi.mesh = _tomato_calyx_mesh
	cal_mi.material_override = calyx_mat
	cal_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fruit_grp.add_child(cal_mi)

	var ber_mi := MeshInstance3D.new()
	ber_mi.name = "BlossomEndRotCaps"
	ber_mi.mesh = _tomato_ber_mesh
	ber_mi.material_override = ber_mat
	ber_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ber_mi.visible = false
	fruit_grp.add_child(ber_mi)

	# 3. Norland Potato sub-assembly:
	#    Upright ridged haulm stems + wide ovate compound potato leaves +
	#    pale lavender-white 5-point star flowers w/ yellow anther cones +
	#    clustered upper-basket & hanging air-gap rose-red Norland tubers w/ pale stolons, eyes & lenticels!
	var potato_grp := Node3D.new()
	potato_grp.name = "PotatoGroup"
	potato_grp.visible = false
	p_root.add_child(potato_grp)

	# Above-basket haulm canopy pivots independently for circadian breathing & circumnutation
	# while tubers remain rock-steady inside the open air-gap basket & humid chamber below.
	var potato_canopy_grp := Node3D.new()
	potato_canopy_grp.name = "PotatoHaulmCanopy"
	potato_grp.add_child(potato_canopy_grp)

	var potato_stem_mat := pbr_mat("leaf", Color(0.24, 0.52, 0.18)).duplicate() as StandardMaterial3D
	potato_stem_mat.roughness = 0.62
	potato_stem_mat.cull_mode = BaseMaterial3D.CULL_BACK
	potato_stem_mat.backlight_enabled = false

	var p_stem_mi := MeshInstance3D.new()
	p_stem_mi.mesh = _potato_stem_mesh
	p_stem_mi.material_override = potato_stem_mat
	potato_canopy_grp.add_child(p_stem_mi)

	var p_out_mi := MeshInstance3D.new()
	p_out_mi.mesh = _potato_outer_leaves_mesh
	p_out_mi.material_override = outer_mat
	potato_canopy_grp.add_child(p_out_mi)

	var p_in_mi := MeshInstance3D.new()
	p_in_mi.mesh = _potato_inner_leaves_mesh
	p_in_mi.material_override = inner_mat
	potato_canopy_grp.add_child(p_in_mi)

	# Pale lavender-white 5-pointed star potato flowers with golden yellow anther cones (shared cached mats!)
	var potato_flower_grp := Node3D.new()
	potato_flower_grp.name = "PotatoBlossoms"
	potato_flower_grp.visible = false
	potato_canopy_grp.add_child(potato_flower_grp)
	var p_fl_p_mat: StandardMaterial3D
	if _mats.has("bot_pot_flower_petals"):
		p_fl_p_mat = _mats["bot_pot_flower_petals"]
	else:
		p_fl_p_mat = StandardMaterial3D.new()
		p_fl_p_mat.albedo_color = Color(0.88, 0.83, 0.96)
		p_fl_p_mat.emission_enabled = true
		p_fl_p_mat.emission = Color(0.76, 0.72, 0.88)
		p_fl_p_mat.emission_energy_multiplier = 0.14
		p_fl_p_mat.roughness = 0.48
		p_fl_p_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_mats["bot_pot_flower_petals"] = p_fl_p_mat
	var p_fl_c_mat: StandardMaterial3D
	if _mats.has("bot_pot_flower_cones"):
		p_fl_c_mat = _mats["bot_pot_flower_cones"]
	else:
		p_fl_c_mat = emissive_mat(Color(0.98, 0.82, 0.14), 0.25)
		_mats["bot_pot_flower_cones"] = p_fl_c_mat
	var p_fl_p_mi := MeshInstance3D.new()
	p_fl_p_mi.mesh = _potato_flower_petals_mesh
	p_fl_p_mi.material_override = p_fl_p_mat
	p_fl_p_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	potato_flower_grp.add_child(p_fl_p_mi)
	var p_fl_c_mi := MeshInstance3D.new()
	p_fl_c_mi.mesh = _potato_flower_cones_mesh
	p_fl_c_mi.material_override = p_fl_c_mat
	p_fl_c_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	potato_flower_grp.add_child(p_fl_c_mi)

	# Earthy rose-red Norland potato skin PBR material + shared cached eye/lenticel/stolon mats
	var tuber_mat := pbr_mat("potato_skin", Color(0.68, 0.28, 0.23)).duplicate() as StandardMaterial3D
	var eye_mat := pbr_mat("rubber", Color(0.32, 0.14, 0.12))
	var lenticel_mat := pbr_mat("hdpe", Color(0.93, 0.90, 0.82))
	var stolon_mat := pbr_mat("hdpe", Color(0.86, 0.84, 0.72))

	# Early-stage planted seed-potato eye nestled visibly in the upper basket
	var seed_tuber_mi := MeshInstance3D.new()
	seed_tuber_mi.name = "SeedPotatoPiece"
	seed_tuber_mi.mesh = _potato_seed_tuber_mesh
	seed_tuber_mi.material_override = tuber_mat
	seed_tuber_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	seed_tuber_mi.visible = false
	potato_grp.add_child(seed_tuber_mi)

	# Upper-basket clustered lumpy-oval Norland tubers
	var tuber_grp := Node3D.new()
	tuber_grp.name = "NorlandTuberCluster"
	tuber_grp.visible = false
	tuber_grp.position = Vector3(0.0, 0.0, 0.0)
	potato_grp.add_child(tuber_grp)

	var tub_mi := MeshInstance3D.new()
	tub_mi.mesh = _potato_tubers_mesh
	tub_mi.material_override = tuber_mat
	tub_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tuber_grp.add_child(tub_mi)

	var eye_mi := MeshInstance3D.new()
	eye_mi.mesh = _potato_eyes_mesh
	eye_mi.material_override = eye_mat
	eye_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tuber_grp.add_child(eye_mi)

	var lenticel_mi := MeshInstance3D.new()
	lenticel_mi.name = "SubmergedLenticels"
	lenticel_mi.mesh = _potato_lenticels_mesh
	lenticel_mi.material_override = lenticel_mat
	lenticel_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lenticel_mi.visible = false
	tuber_grp.add_child(lenticel_mi)

	# Hanging air-gap Norland Red tubers on pale stolons right inside the humid DWC inspection chamber!
	var airgap_tuber_grp := Node3D.new()
	airgap_tuber_grp.name = "AirGapTuberCluster"
	airgap_tuber_grp.visible = false
	potato_grp.add_child(airgap_tuber_grp)

	var stolon_mi := MeshInstance3D.new()
	stolon_mi.name = "PotatoStolons"
	stolon_mi.mesh = _potato_stolons_mesh
	stolon_mi.material_override = stolon_mat
	stolon_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	airgap_tuber_grp.add_child(stolon_mi)

	var ag_tub_mi := MeshInstance3D.new()
	ag_tub_mi.name = "AirGapTubers"
	ag_tub_mi.mesh = _potato_airgap_tubers_mesh
	ag_tub_mi.material_override = tuber_mat
	ag_tub_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	airgap_tuber_grp.add_child(ag_tub_mi)

	var ag_eye_mi := MeshInstance3D.new()
	ag_eye_mi.mesh = _potato_airgap_eyes_mesh
	ag_eye_mi.material_override = eye_mat
	ag_eye_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	airgap_tuber_grp.add_child(ag_eye_mi)

	var ag_lent_mi := MeshInstance3D.new()
	ag_lent_mi.name = "AirGapSubmergedLenticels"
	ag_lent_mi.mesh = _potato_airgap_lenticels_mesh
	ag_lent_mi.material_override = lenticel_mat
	ag_lent_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ag_lent_mi.visible = false
	airgap_tuber_grp.add_child(ag_lent_mi)

	# Standardized crop rig registry — GENERAL RULE FOR ALL CURRENT & FUTURE CROPS:
	var crop_rigs := {
		"lettuce": {
			"canopy": lettuce_grp,
			"outer_leaves": outer_mi,
			"inner_leaves": [inner_mi, tip_mi],
			"stem": null,
			"independent_inner_yaw": true,
			"outer_breath_y": 0.145,
			"outer_breath_xz": 0.070,
			"inner_breath_y": 0.095,
			"inner_breath_xz": 0.045,
			"stem_breath_y": 0.0,
			"wilt_xz": 0.18,
			"wilt_y": 0.25,
		},
		"tomato": {
			"canopy": tomato_grp,
			"outer_leaves": t_out_mi,
			"inner_leaves": [t_in_mi],
			"stem": t_stem_mi,
			"independent_inner_yaw": false,
			"outer_breath_y": 0.165,
			"outer_breath_xz": 0.075,
			"inner_breath_y": 0.115,
			"inner_breath_xz": 0.050,
			"stem_breath_y": 0.045,
			"wilt_xz": 0.14,
			"wilt_y": 0.22,
		},
		"potato": {
			"canopy": potato_canopy_grp,
			"outer_leaves": p_out_mi,
			"inner_leaves": [p_in_mi],
			"stem": p_stem_mi,
			"independent_inner_yaw": false,
			"outer_breath_y": 0.160,
			"outer_breath_xz": 0.072,
			"inner_breath_y": 0.110,
			"inner_breath_xz": 0.048,
			"stem_breath_y": 0.055,
			"wilt_xz": 0.18,
			"wilt_y": 0.28,
		},
	}

	return {
		"outer_mat": outer_mat,
		"inner_mat": inner_mat,
		"tip_mat": tip_mat,
		"heart_mat": heart_mat,
		"root_mat": root_mat,
		"outer_mi": outer_mi,
		"inner_mi": inner_mi,
		"tip_mi": tip_mi,
		"heart_mi": heart_mi,
		"root_mi": root_mi,
		"dwc_root_mi": dwc_root_mi,
		"lettuce_grp": lettuce_grp,
		"tomato_grp": tomato_grp,
		"t_stem_mi": t_stem_mi,
		"t_out_mi": t_out_mi,
		"t_in_mi": t_in_mi,
		"tomato_stem_mat": tomato_stem_mat,
		"flower_grp": flower_grp,
		"fruit_grp": fruit_grp,
		"fruit_mi": fr_mi,
		"fruit_late_mi": fr_late_mi,
		"fruit_mat": fruit_mat,
		"fruit_late_mat": fruit_late_mat,
		"ber_mat": ber_mat,
		"ber_mi": ber_mi,
		"potato_grp": potato_grp,
		"potato_canopy_grp": potato_canopy_grp,
		"p_stem_mi": p_stem_mi,
		"p_out_mi": p_out_mi,
		"p_in_mi": p_in_mi,
		"potato_stem_mat": potato_stem_mat,
		"potato_flower_grp": potato_flower_grp,
		"seed_tuber_mi": seed_tuber_mi,
		"tuber_grp": tuber_grp,
		"airgap_tuber_grp": airgap_tuber_grp,
		"airgap_tuber_mi": ag_tub_mi,
		"tuber_mat": tuber_mat,
		"lenticel_mi": lenticel_mi,
		"airgap_lenticel_mi": ag_lent_mi,
		"crop_rigs": crop_rigs,
		"cached_pheno_key": "",
		"cached_pheno": {},
	}


static func _pheno_hash01(seed_key: String, slot: int) -> float:
	## Cross-platform deterministic [0.0, 1.0) trait hash keyed by plant ID & trait channel.
	var h: int = (2166136261 ^ ((slot + 1) * 16777619)) & 0x7fffffff
	for i in range(seed_key.length()):
		h = ((h ^ seed_key.unicode_at(i)) * 16777619) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1103515245 + 12345) & 0x7fffffff
	h = (h ^ (h >> 16)) & 0x7fffffff
	return float(h % 100000) / 100000.0


static func compute_plant_phenotype(plant: Dictionary) -> Dictionary:
	## Deterministic individual plant morphology & color nuance keyed by plant["id"]
	## so no two plants ever look alike across any current or future crop.
	## Keeps diagnostic nutrient/disease cues crisp while breaking up clonal symmetry.
	var key := String(plant.get("id", ""))
	if key == "":
		var cid := String(plant.get("channel_id", ""))
		if cid != "":
			key = "%s_site_%d" % [cid, int(plant.get("site_idx", 0))]
	if key == "":
		return {
			"has_variation": false,
			"yaw_rad": 0.0,
			"inner_yaw_rad": 0.0,
			"outer_yaw_jitter_rad": 0.0,
			"vigor_scale": 1.0,
			"aspect_x": 1.0,
			"aspect_z": 1.0,
			"height_y": 1.0,
			"outer_fullness": 1.0,
			"inner_fullness": 1.0,
			"base_tilt_rad": Vector2.ZERO,
			"offset_xz": Vector2.ZERO,
			"hue_shift": 0.0,
			"sat_shift": 0.0,
			"val_shift": 0.0,
			"fruit_scale_mult": 1.0,
			"fruit_hue_shift": 0.0,
			"tuber_yaw_rad": 0.0,
			"tuber_scale_mult": 1.0,
			"tuber_hue_shift": 0.0,
			"root_yaw_rad": 0.0,
			"clock_seed": 0.0,
		}

	return {
		"has_variation": true,
		"yaw_rad": _pheno_hash01(key, 0) * TAU,
		"inner_yaw_rad": _pheno_hash01(key, 1) * TAU,
		"outer_yaw_jitter_rad": lerpf(-0.22, 0.22, _pheno_hash01(key, 2)),
		"vigor_scale": lerpf(0.90, 1.11, _pheno_hash01(key, 3)),
		"aspect_x": lerpf(0.91, 1.09, _pheno_hash01(key, 4)),
		"aspect_z": lerpf(0.91, 1.09, _pheno_hash01(key, 5)),
		"height_y": lerpf(0.90, 1.12, _pheno_hash01(key, 6)),
		"outer_fullness": lerpf(0.91, 1.10, _pheno_hash01(key, 7)),
		"inner_fullness": lerpf(0.90, 1.12, _pheno_hash01(key, 8)),
		"base_tilt_rad": Vector2(
			lerpf(-0.072, 0.072, _pheno_hash01(key, 9)),
			lerpf(-0.072, 0.072, _pheno_hash01(key, 10))
		),
		"offset_xz": Vector2(
			lerpf(-0.007, 0.007, _pheno_hash01(key, 11)),
			lerpf(-0.007, 0.007, _pheno_hash01(key, 12))
		),
		"hue_shift": lerpf(-0.016, 0.016, _pheno_hash01(key, 13)),
		"sat_shift": lerpf(-0.050, 0.050, _pheno_hash01(key, 14)),
		"val_shift": lerpf(-0.045, 0.045, _pheno_hash01(key, 15)),
		"fruit_scale_mult": lerpf(0.89, 1.13, _pheno_hash01(key, 16)),
		"fruit_hue_shift": lerpf(-0.014, 0.014, _pheno_hash01(key, 17)),
		"tuber_yaw_rad": _pheno_hash01(key, 18) * TAU,
		"tuber_scale_mult": lerpf(0.90, 1.12, _pheno_hash01(key, 19)),
		"tuber_hue_shift": lerpf(-0.015, 0.015, _pheno_hash01(key, 20)),
		"root_yaw_rad": _pheno_hash01(key, 21) * TAU,
		"clock_seed": _pheno_hash01(key, 22) * 100.0,
	}


static func _get_cached_phenotype(pvis: Dictionary, plant: Dictionary) -> Dictionary:
	var key := String(plant.get("id", ""))
	if key == "":
		var cid := String(plant.get("channel_id", ""))
		if cid != "":
			key = "%s_site_%d" % [cid, int(plant.get("site_idx", 0))]
	if String(pvis.get("cached_pheno_key", "")) == key and not (pvis.get("cached_pheno", {}) as Dictionary).is_empty():
		return pvis["cached_pheno"] as Dictionary
	var ph := compute_plant_phenotype(plant)
	pvis["cached_pheno_key"] = key
	pvis["cached_pheno"] = ph
	return ph


static func _apply_hsv_nuance(col: Color, dh: float, ds: float, dv: float) -> Color:
	if is_zero_approx(dh) and is_zero_approx(ds) and is_zero_approx(dv):
		return col
	return Color.from_hsv(
		fposmod(col.h + dh, 1.0),
		clampf(col.s + ds, 0.05, 0.98),
		clampf(col.v + dv, 0.08, 0.98),
		col.a
	)


static func _smoothstep01(x: float) -> float:
	var t := clampf(x, 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


static func _compute_nyctinasty_at_hour(
	cycle_hour: float,
	cycle_len_h: float,
	photoperiod_h: float,
	light_enabled: bool
) -> float:
	var clen := maxf(1.0, cycle_len_h)
	var h := fposmod(cycle_hour, clen)
	if not light_enabled or photoperiod_h <= 0.5:
		# Free-running dampened endogenous circadian rhythm in darkness
		return clampf(-0.55 + 0.30 * sin(TAU * (h - 2.0) / clen), -1.0, 1.0)
	if photoperiod_h >= clen - 0.5:
		# Free-running dampened endogenous rhythm under continuous 24h lighting
		return clampf(0.35 + 0.35 * sin(TAU * (h - 2.0) / clen), -1.0, 1.0)

	var photo := clampf(photoperiod_h, 0.5, clen - 0.5)
	var wake_level := 0.0
	if h < photo:
		# Pre-dawn circadian anticipation (~50 min before lights-on) -> full alertness by +1.15h
		var rise := _smoothstep01((h + 0.85) / 2.0)
		# Pre-dusk anticipation (~1.0h before lights-off) -> nocturnal relaxation settles +1.4h into dark
		var fall := 1.0 - _smoothstep01((h - (photo - 1.0)) / 2.4)
		wake_level = minf(rise, fall)
	else:
		var past_dusk := h - photo
		var to_dawn := clen - h
		var dusk_tail := 1.0 - _smoothstep01((past_dusk + 1.0) / 2.4)
		var predawn_head := _smoothstep01((0.85 - to_dawn) / 2.0)
		wake_level = maxf(dusk_tail, predawn_head)

	var base_nyc := lerpf(-1.0, 1.0, wake_level)
	# Subtle endogenous circadian modulation across the sol so posture never looks frozen
	return clampf(base_nyc + 0.06 * sin(TAU * (h / clen)), -1.0, 1.0)


static func compute_plant_breathing_state(plant: Dictionary, env: Dictionary) -> Dictionary:
	## Biologically grounded diurnal plant movement model combining:
	## 1. Circadian nyctinasty (photoperiod-entrained petiole/pulvinus K+/water sleep-wake elevation + pre-dawn anticipation)
	## 2. Diurnal transpiration / xylem-tension turgor dip (daytime photosynthesis stomatal water draw scaled by VPD & root wetness)
	## 3. Circumnutation (slow per-plant helical growth sway, 2.4-3.5h biological period)
	if plant.is_empty() or not bool(plant.get("alive", true)):
		return {
			"rigidity": 0.0,
			"inner_lag_rigidity": 0.0,
			"nyctinasty": 0.0,
			"transp_dip": 0.0,
			"nutation_rad": Vector2.ZERO,
			"twist_rad": 0.0,
		}

	var crop_key := String(plant.get("crop_key", "lettuce"))
	var wilt := clampf(float(plant.get("wilt", 0.0)), 0.0, 1.0)
	var ec_claw := clampf(float(plant.get("ec_claw", 0.0)), 0.0, 1.0)
	var sim_h := float(env.get("sim_hours", 0.0))
	var cycle_len_h := maxf(1.0, float(env.get("cycle_len_h", 24.0)))
	var cycle_h := fposmod(float(env.get("cycle_hour", sim_h)), cycle_len_h)
	var photo_h := clampf(float(env.get("photoperiod_h", 16.0)), 0.0, cycle_len_h)
	var light_en := bool(env.get("light_enabled", true))
	var dim_frac := clampf(float(env.get("light_dimmer_frac", 1.0)), 0.0, 1.0)
	var vpd_kpa := clampf(float(env.get("vpd_kpa", 0.85)), 0.1, 3.0)
	var root_wet := clampf(float(env.get("root_wetness", 1.0)), 0.0, 1.0)
	var seed_v := float(env.get("site_seed", 0.0))
	var pid_str := String(plant.get("id", ""))
	if pid_str != "":
		seed_v += _pheno_hash01(pid_str, 22) * 37.0

	# Small per-plant biological clock phase jitter (+/- 12 min) so shelf neighbors wake organically
	var plant_jitter_h := sin(seed_v * 3.17 + 0.42) * 0.20
	var nyc := _compute_nyctinasty_at_hour(cycle_h + plant_jitter_h, cycle_len_h, photo_h, light_en)
	# Inner heart / young crown leaves trail outer whorl by ~22 min biologically
	var nyc_inner := _compute_nyctinasty_at_hour(cycle_h + plant_jitter_h - 0.36, cycle_len_h, photo_h, light_en)

	# 2. Diurnal transpiration / xylem-tension turgor relaxation during lit photosynthesis hours
	#    Stomata open under light -> water drawn proportional to VPD & PPFD -> subtle afternoon turgor dip,
	#    followed by smooth post-dusk hydraulic refill as stomata close!
	var transp_dip := 0.0
	if light_en and photo_h > 0.5 and dim_frac > 0.02:
		var day_envelope := 0.0
		if cycle_h < photo_h:
			var f_day := clampf(cycle_h / photo_h, 0.0, 1.0)
			# Asymmetric afternoon peak (~62% through photoperiod as cumulative xylem tension peaks)
			day_envelope = pow(sin(f_day * PI), 1.15) * (0.68 + 0.52 * f_day)
		else:
			# Smooth ~1.0h hydraulic refill tail after lights-off as stomata close
			var past_dusk := cycle_h - photo_h
			if past_dusk < 1.0:
				day_envelope = 0.22 * (1.0 - _smoothstep01(past_dusk / 1.0))
		var vpd_drive := clampf((vpd_kpa - 0.30) / 1.15, 0.10, 1.35)
		var ppfd_drive := 0.35 + 0.65 * dim_frac
		var hydraulic_load := 1.0 + (1.0 - root_wet) * 1.45 + ec_claw * 0.35
		transp_dip = clampf(day_envelope * vpd_drive * ppfd_drive * hydraulic_load * 0.48, 0.0, 1.0)

	# Combine circadian elevation, daytime hydraulic dip, and hydrostatic turgor loss point
	var turgor_cap := maxf(0.0, 1.0 - wilt * 1.15)
	var rigidity := clampf(nyc * turgor_cap - transp_dip * 0.45 - wilt * 0.40, -1.0, 1.0)
	var inner_rig := clampf(nyc_inner * turgor_cap - transp_dip * 0.32 - wilt * 0.35, -1.0, 1.0)

	# 3. Slow organic circumnutation (helical shoot/crown growth oscillation, unique 2.4-3.5h period per plant)
	var period_h := 2.4 + fposmod(absf(seed_v) * 0.713 + 0.31, 1.1)
	var phase := (sim_h / period_h) * TAU + seed_v * 2.399963
	var vigor := (1.0 - wilt * 0.85) * (0.42 + 0.58 * clampf((nyc + 1.0) * 0.5, 0.0, 1.0))
	var amp := 0.032
	var twist_amp := 0.020
	if crop_key == "tomato":
		amp = 0.048
		twist_amp = 0.028
	elif crop_key == "potato":
		amp = 0.044
		twist_amp = 0.024
	var nx := (sin(phase) + 0.32 * sin(phase * 1.618 + seed_v)) * amp * vigor
	var nz := (cos(phase * 0.94 + 0.55) + 0.28 * cos(phase * 1.414 - seed_v)) * amp * vigor
	var twist := sin(phase * 0.58 + seed_v * 1.3) * twist_amp * vigor

	return {
		"rigidity": rigidity,
		"inner_lag_rigidity": inner_rig,
		"nyctinasty": nyc,
		"transp_dip": transp_dip,
		"nutation_rad": Vector2(nx, nz),
		"twist_rad": twist,
	}


func apply_plant_breathing(p_root: Node3D, pvis: Dictionary, plant: Dictionary, env: Dictionary) -> void:
	## Lightweight per-frame transform update combining every crop's unique phenotype posture
	## with live circadian leaf rigidity & circumnutation (keeps roots & potato tubers anchored).
	if not p_root.visible or plant.is_empty():
		return
	var crop_key := String(plant.get("crop_key", "lettuce"))
	var rigs: Dictionary = pvis.get("crop_rigs", {})
	if not rigs.has(crop_key):
		return
	var rig_cfg: Dictionary = rigs[crop_key]
	var pheno: Dictionary = _get_cached_phenotype(pvis, plant)
	var trot_early := float(plant.get("tuber_rot", 0.0))
	var tsub_early := maxf(float(plant.get("tuber_submersion", 0.0)), float(plant.get("hypoxia", 0.0)))
	var wilt := clampf(
		maxf(
			maxf(float(plant.get("wilt", 0.0)), float(plant.get("water_stress", 0.0))),
			(trot_early * 0.85 + maxf(0.0, tsub_early - 0.25) * 0.45) if crop_key == "potato" else 0.0
		),
		0.0, 1.0
	)
	var br := compute_plant_breathing_state(plant, env)
	var rig := float(br["rigidity"])
	var inner_rig := float(br["inner_lag_rigidity"])
	var nut: Vector2 = br["nutation_rad"]
	var twist := float(br["twist_rad"])

	var ax := float(pheno["aspect_x"])
	var az := float(pheno["aspect_z"])
	var hy := float(pheno["height_y"])
	var out_full := float(pheno["outer_fullness"])
	var in_full := float(pheno["inner_fullness"])
	var base_tilt: Vector2 = pheno["base_tilt_rad"]
	var off_xz: Vector2 = pheno["offset_xz"]

	var outer_n: Node3D = rig_cfg.get("outer_leaves", null)
	if outer_n != null:
		var w_xz := 1.0 + wilt * float(rig_cfg["wilt_xz"])
		var w_y := 1.0 - wilt * float(rig_cfg["wilt_y"])
		var b_y := 1.0 + rig * float(rig_cfg["outer_breath_y"])
		var b_xz := 1.0 - rig * float(rig_cfg["outer_breath_xz"])
		outer_n.scale = Vector3(w_xz * b_xz * ax * out_full, w_y * b_y * hy, w_xz * b_xz * az * out_full)
		if not bool(rig_cfg.get("independent_inner_yaw", false)):
			outer_n.rotation.y = float(pheno["outer_yaw_jitter_rad"])

	var inner_list: Array = rig_cfg.get("inner_leaves", [])
	var in_y := (1.0 + inner_rig * float(rig_cfg["inner_breath_y"])) * (1.0 - wilt * 0.28) * hy
	var in_xz_x := (1.0 - inner_rig * float(rig_cfg["inner_breath_xz"])) * (1.0 + wilt * 0.14) * ax * in_full
	var in_xz_z := (1.0 - inner_rig * float(rig_cfg["inner_breath_xz"])) * (1.0 + wilt * 0.14) * az * in_full
	var in_sc := Vector3(in_xz_x, in_y, in_xz_z)
	var in_yaw := float(pheno["inner_yaw_rad"]) if bool(rig_cfg.get("independent_inner_yaw", false)) else float(pheno["outer_yaw_jitter_rad"]) * -0.75
	for inner_n_v in inner_list:
		var inner_n: Node3D = inner_n_v as Node3D
		if inner_n != null:
			inner_n.scale = in_sc
			inner_n.rotation.y = in_yaw

	var stem_n: Node3D = rig_cfg.get("stem", null)
	if stem_n != null:
		var stem_by := float(rig_cfg.get("stem_breath_y", 0.0))
		var stem_wilt_y := 1.0 - wilt * 0.24
		var stem_sc := Vector3(ax, (1.0 + rig * stem_by) * stem_wilt_y * hy, az)
		stem_n.scale = stem_sc
		if crop_key == "potato" and pvis.has("potato_flower_grp") and pvis["potato_flower_grp"] != null:
			(pvis["potato_flower_grp"] as Node3D).scale = stem_sc

	var canopy_n: Node3D = rig_cfg.get("canopy", null)
	if canopy_n != null:
		var slump_mult := 0.28 if crop_key == "potato" else (0.20 if crop_key == "tomato" else 0.08)
		var slump_x := wilt * slump_mult
		var slump_z := wilt * slump_mult * 0.55
		canopy_n.position = Vector3(off_xz.x, -wilt * (0.018 if crop_key == "potato" else 0.008), off_xz.y)
		canopy_n.rotation = Vector3(
			base_tilt.x + nut.x + slump_x,
			float(pheno["yaw_rad"]) + twist,
			base_tilt.y + nut.y + slump_z
		)


static func _tomato_ripeness_color(ripe_t: float) -> Color:
	## Smooth botanical cherry-tomato ripening gradient:
	## glossy pale lime-green (0.0) -> warm amber-orange breaker (0.48) -> rich crimson red (1.0).
	var t := clampf(ripe_t, 0.0, 1.0)
	if t < 0.48:
		return Color(0.46, 0.76, 0.22).lerp(Color(0.96, 0.50, 0.09), t / 0.48)
	return Color(0.96, 0.50, 0.09).lerp(Color(0.84, 0.08, 0.07), (t - 0.48) / 0.52)


func update_plant_visual(p_root: Node3D, pvis: Dictionary, plant: Dictionary, env: Dictionary = {}) -> void:
	if plant.is_empty():
		p_root.visible = false
		if pvis.has("plug_node") and pvis["plug_node"] != null:
			(pvis["plug_node"] as Node3D).visible = false
		return
	p_root.visible = true
	if pvis.has("plug_node") and pvis["plug_node"] != null:
		(pvis["plug_node"] as Node3D).visible = true
	if pvis.has("plug_cube_mi") and pvis["plug_cube_mi"] != null:
		var is_basalt_plug := String(plant.get("plug_material", "earth")) == "basalt"
		var target_pmat: Material = pvis.get("basalt_plug_mat", get_basalt_wool_plug_material()) if is_basalt_plug else pvis.get("earth_plug_mat", null)
		if target_pmat != null:
			(pvis["plug_cube_mi"] as MeshInstance3D).material_override = target_pmat

	var crop_key := String(plant.get("crop_key", "lettuce"))
	var fresh_g := (float(plant["dry_kg"]) + float(plant["tissue_water_kg"])) * 1000.0
	var alive := bool(plant["alive"])
	var stage := String(plant.get("stage", "germinating"))
	var age_days := float(plant.get("age_h", 0.0)) / 24.0
	var old_chlor := maxf(float(plant.get("old_leaf_chlorosis", 0.0)), float(plant.get("chlorosis", 0.0)))
	var mg_iv := float(plant.get("mg_interveinal", 0.0))
	var k_scorch := float(plant.get("marginal_scorch", 0.0))
	var p_purple := float(plant.get("purple_tint", 0.0))
	var new_chlor := float(plant.get("new_leaf_chlorosis", 0.0))
	var tipburn := float(plant.get("tipburn", 0.0))
	var ec_claw := maxf(float(plant.get("ec_claw", 0.0)), float(plant.get("ec_stress", 0.0)))
	var root_rot := float(plant.get("root_rot", 0.0))
	var trot_early := float(plant.get("tuber_rot", 0.0))
	var tsub_early := maxf(float(plant.get("tuber_submersion", 0.0)), float(plant.get("hypoxia", 0.0)))
	var wilt := clampf(
		maxf(
			maxf(float(plant.get("wilt", 0.0)), float(plant.get("water_stress", 0.0))),
			(trot_early * 0.85 + maxf(0.0, tsub_early - 0.25) * 0.45) if crop_key == "potato" else 0.0
		),
		0.0, 1.0
	)
	var damage := float(plant.get("damage", 0.0))

	if pvis.has("lettuce_grp"):
		(pvis["lettuce_grp"] as Node3D).visible = (crop_key == "lettuce")
	if pvis.has("tomato_grp"):
		(pvis["tomato_grp"] as Node3D).visible = (crop_key == "tomato")
	if pvis.has("potato_grp"):
		(pvis["potato_grp"] as Node3D).visible = (crop_key == "potato")
	if pvis.has("dwc_root_mi") and pvis["dwc_root_mi"] != null:
		(pvis["dwc_root_mi"] as Node3D).visible = (crop_key == "tomato" or crop_key == "potato")

	var pheno: Dictionary = _get_cached_phenotype(pvis, plant)

	# Nonlinear canopy scaling tailored to crop species (~0.28-0.36 m mature dwarf tomato & potato haulm)
	var harvest_count := int(plant.get("harvest_count", 0))
	var s := 0.25
	if crop_key == "tomato":
		# Multi-harvest Red Robin bush stays full-sized & lush across Flush 1..4 reflowering (never shrinks back to a seedling!)
		var veg_dry_kg := maxf(
			float(plant["dry_kg"]),
			float(plant.get("leaf_dry_kg", 0.0)) + float(plant.get("stem_dry_kg", 0.0))
		)
		var veg_dry_g := veg_dry_kg * 1000.0
		if harvest_count >= 1 or stage == "senescent":
			veg_dry_g = maxf(veg_dry_g, 22.0)
		s = clampf(0.24 + pow(maxf(veg_dry_g, 0.2) / 28.0, 0.34) * 0.96, 0.24, 1.24)
	elif crop_key == "potato":
		s = clampf(0.26 + pow(maxf(float(plant["dry_kg"]) * 1000.0, 1.5) / 55.0, 0.35) * 0.96, 0.26, 1.24)
	else:
		s = clampf(0.15 + pow(maxf(fresh_g, 0.5) / 180.0, 0.36) * 0.72, 0.15, 0.90)
	s *= float(pheno["vigor_scale"])
	var wilt_y := 1.0 - wilt * 0.44
	var claw_s := 1.0 - ec_claw * 0.14
	p_root.scale = Vector3(s * claw_s, s * wilt_y, s * claw_s)
	if pvis.has("root_mi") and pvis["root_mi"] != null:
		(pvis["root_mi"] as Node3D).rotation.y = float(pheno["root_yaw_rad"])
	if pvis.has("dwc_root_mi") and pvis["dwc_root_mi"] != null:
		(pvis["dwc_root_mi"] as Node3D).rotation.y = float(pheno["root_yaw_rad"])

	# 1. OUTER FOLIAGE (Mobile nutrients: N uniform yellow-lime chlorosis, Mg pale yellow, K tan/brown scorch, P dark purplish!)
	# Distinct species hues + subtle per-plant botanical chlorophyll nuance (applied BEFORE deficiency lerps!)
	var base_leaf := Color(0.14, 0.47, 0.13) if crop_key == "lettuce" else (Color(0.11, 0.35, 0.11) if crop_key == "tomato" else Color(0.15, 0.43, 0.14))
	base_leaf = _apply_hsv_nuance(base_leaf, float(pheno["hue_shift"]), float(pheno["sat_shift"]), float(pheno["val_shift"]))
	var chlor_t := clampf(maxf(old_chlor, mg_iv * 0.88), 0.0, 1.0)
	var outer_col := base_leaf
	outer_col = outer_col.lerp(Color(0.10, 0.30, 0.12), clampf(ec_claw * 0.75, 0.0, 1.0))
	outer_col = outer_col.lerp(Color(0.32, 0.23, 0.41), clampf(p_purple * 0.80, 0.0, 1.0))
	outer_col = outer_col.lerp(Color(0.84, 0.80, 0.22), clampf(chlor_t * 0.96, 0.0, 1.0))
	outer_col = outer_col.lerp(Color(0.62, 0.38, 0.16), clampf(k_scorch * 0.88 + damage * 0.80, 0.0, 1.0))

	# 2. INNER CROWN / HEART (Immobile Fe: bright pale lemon-yellow young leaves while older leaves stay green!)
	var inner_col := base_leaf.lightened(0.18)
	inner_col = inner_col.lerp(Color(0.14, 0.36, 0.15), clampf(ec_claw * 0.65, 0.0, 1.0))
	inner_col = inner_col.lerp(Color(0.86, 0.84, 0.28), clampf(chlor_t * 0.52, 0.0, 1.0))
	inner_col = inner_col.lerp(Color(0.95, 0.91, 0.25), clampf(new_chlor * 0.96, 0.0, 1.0))
	inner_col = inner_col.lerp(Color(0.48, 0.34, 0.18), clampf(damage * 0.80, 0.0, 1.0))

	# Luminous creamy lime-yellow butterhead heart color & swelling maturity factor
	var heart_col := Color(0.68, 0.90, 0.26).lerp(Color(0.96, 0.92, 0.30), clampf(maxf(new_chlor, chlor_t * 0.65) * 0.92, 0.0, 1.0))
	heart_col = heart_col.lerp(Color(0.36, 0.24, 0.12), clampf(tipburn * 0.42 + damage * 0.78, 0.0, 1.0))

	# Senescent end-of-life warming on multi-harvest tomatoes after final Flush 4
	var is_senescent := (crop_key == "tomato" and stage == "senescent" and alive)
	if is_senescent:
		outer_col = outer_col.lerp(Color(0.68, 0.61, 0.22), 0.56)
		inner_col = inner_col.lerp(Color(0.48, 0.54, 0.23), 0.24)

	# 3. INNER HEART TIPS (Immobile Ca xylem tipburn: crisp unmistakable dark mahogany/charcoal necrotic heart leaf tips!)
	var tip_t := clampf(tipburn * 1.25, 0.0, 1.0)
	var tip_col := inner_col.lerp(Color(0.16, 0.08, 0.04), tip_t)

	# 4. ROOT MASS (Healthy pearly white -> tan -> slimy dark brown Pythium root rot!)
	var eff_root_rot := maxf(root_rot, trot_early * 0.75 if crop_key == "potato" else 0.0)
	var root_col := Color(0.95, 0.95, 0.90)
	if eff_root_rot < 0.45:
		root_col = root_col.lerp(Color(0.64, 0.50, 0.32), clampf(eff_root_rot / 0.45, 0.0, 1.0))
	else:
		root_col = Color(0.64, 0.50, 0.32).lerp(Color(0.24, 0.15, 0.09), clampf((eff_root_rot - 0.45) / 0.55, 0.0, 1.0))

	if not alive:
		outer_col = Color(0.36, 0.28, 0.16)
		inner_col = Color(0.34, 0.25, 0.14)
		heart_col = Color(0.32, 0.24, 0.13)
		tip_col = Color(0.20, 0.13, 0.08)
		root_col = Color(0.22, 0.15, 0.10)

	var omat: StandardMaterial3D = pvis["outer_mat"]
	omat.albedo_color = outer_col
	omat.backlight = Color(0.10, 0.20, 0.03).lerp(Color(0.32, 0.30, 0.06), chlor_t) if alive else Color(0.06, 0.05, 0.02)
	var imat: StandardMaterial3D = pvis["inner_mat"]
	imat.albedo_color = inner_col
	imat.backlight = Color(0.14, 0.24, 0.04).lerp(Color(0.38, 0.35, 0.08), maxf(new_chlor, chlor_t * 0.6)) if alive else Color(0.06, 0.05, 0.02)
	var tpm: StandardMaterial3D = pvis["tip_mat"]
	tpm.albedo_color = tip_col
	tpm.roughness = lerpf(0.46, 0.92, tip_t)
	tpm.backlight_enabled = (tip_t < 0.25)
	if pvis.has("heart_mat") and pvis["heart_mat"] != null:
		var hmat: StandardMaterial3D = pvis["heart_mat"]
		hmat.albedo_color = heart_col
		hmat.backlight_enabled = alive
	if crop_key == "lettuce" and pvis.has("heart_mi") and pvis["heart_mi"] != null:
		# Compact luminous lime-yellow butterhead heart swells cleanly as maturity approaches 100%!
		var heart_mat_t := clampf((fresh_g - 22.0) / 115.0, 0.0, 1.0)
		if stage == "heading":
			heart_mat_t = maxf(heart_mat_t, 0.62)
		elif stage == "harvestable":
			heart_mat_t = maxf(heart_mat_t, 0.96)
		var hmi: Node3D = pvis["heart_mi"]
		hmi.visible = heart_mat_t > 0.06
		var h_sc := lerpf(0.32, 1.08, _smoothstep01(heart_mat_t))
		hmi.scale = Vector3(h_sc, h_sc * (1.0 - wilt * 0.20), h_sc)
	if pvis.has("tomato_stem_mat"):
		var t_stem_col := Color(0.30, 0.36, 0.17) if is_senescent else Color(0.18, 0.41, 0.14).lerp(Color(0.56, 0.54, 0.20), chlor_t * 0.55)
		(pvis["tomato_stem_mat"] as StandardMaterial3D).albedo_color = t_stem_col if alive else Color(0.36, 0.28, 0.17)
	if pvis.has("potato_stem_mat"):
		var p_stem_col := Color(0.24, 0.52, 0.18).lerp(Color(0.58, 0.56, 0.22), chlor_t * 0.55).lerp(Color(0.28, 0.32, 0.18), trot_early * 0.45)
		(pvis["potato_stem_mat"] as StandardMaterial3D).albedo_color = p_stem_col if alive else Color(0.38, 0.30, 0.18)
	var rmat: StandardMaterial3D = pvis["root_mat"]
	rmat.albedo_color = root_col
	rmat.roughness = lerpf(0.75, 0.22, clampf(eff_root_rot, 0.0, 1.0))

	# Red Robin Dwarf Tomato: multi-flush 5-petal yellow star flowers + 2-tier ripening glossy cherry tomato trusses + BER
	if crop_key == "tomato" and pvis.has("fruit_grp"):
		var f_grp: Node3D = pvis["flower_grp"]
		var fr_grp: Node3D = pvis["fruit_grp"]
		# Yellow 5-petal blossoms shine during mid-growth flowering (~45-75%) & reflowering between flushes, fade when senescent
		f_grp.visible = alive and stage != "senescent" and (stage == "flowering" or stage == "fruiting" or stage == "harvestable" or age_days >= 18.0)
		var fg := float(plant.get("fruit_fresh_g", 0.0))
		# Hide fruits cleanly right after harvest (fruit_fresh_g < 1.0) while reflowering, then regrow smoothly!
		var show_fruits := (fg >= 1.0) and (stage == "fruiting" or stage == "harvestable" or fg >= 4.0)
		fr_grp.visible = show_fruits
		var f_scale := clampf(0.26 + pow(clampf(fg / 140.0, 0.0, 1.15), 0.72) * 0.90, 0.26, 1.18)
		if stage == "harvestable" and show_fruits:
			f_scale = maxf(f_scale, 0.88)
		fr_grp.scale = Vector3.ONE * (f_scale * float(pheno["fruit_scale_mult"]))
		# Realistic cherry tomato ripeness progression: glossy pale green -> warm amber-orange -> rich glossy crimson red!
		var ripe_t := clampf((fg - 10.0) / 100.0, 0.0, 1.0)
		if stage == "harvestable":
			ripe_t = maxf(ripe_t, 0.94)
		var fcol := _tomato_ripeness_color(ripe_t)
		fcol = _apply_hsv_nuance(fcol, float(pheno["fruit_hue_shift"]), 0.0, float(pheno["val_shift"]) * 0.5)
		var fmat: StandardMaterial3D = pvis["fruit_mat"]
		fmat.albedo_color = fcol
		fmat.roughness = lerpf(0.24, 0.13, ripe_t)
		if pvis.has("fruit_late_mat") and pvis["fruit_late_mat"] != null:
			# Distal truss berries lag ~24% behind basal berries -> authentic crimson + amber-orange ripening gradient!
			var late_ripe := clampf(ripe_t - 0.24, 0.0, 1.0)
			if stage == "harvestable" and fg >= 135.0:
				late_ripe = maxf(late_ripe, 0.78)
			var flcol := _apply_hsv_nuance(_tomato_ripeness_color(late_ripe), float(pheno["fruit_hue_shift"]), 0.0, float(pheno["val_shift"]) * 0.5)
			var flmat: StandardMaterial3D = pvis["fruit_late_mat"]
			flmat.albedo_color = flcol
			flmat.roughness = lerpf(0.26, 0.15, late_ripe)
		var ber := float(plant.get("blossom_end_rot", 0.0))
		if pvis.has("ber_mi") and pvis["ber_mi"] != null:
			(pvis["ber_mi"] as MeshInstance3D).visible = (show_fruits and ber > 0.12)
		(pvis["ber_mat"] as StandardMaterial3D).albedo_color = Color(0.28, 0.18, 0.11).lerp(Color(0.08, 0.045, 0.035), clampf((ber - 0.12) / 0.50, 0.0, 1.0))

	# Norland Potato: lavender-white star blossoms + upper-basket & hanging air-gap rose-red tubers + hypoxia/soft rot
	if crop_key == "potato" and pvis.has("tuber_grp"):
		var t_grp: Node3D = pvis["tuber_grp"]
		var tg := float(plant.get("tuber_fresh_g", 0.0))
		var has_cluster := (stage == "tuber_initiation" or stage == "bulking" or stage == "harvestable" or tg >= 8.0)
		t_grp.visible = has_cluster
		if pvis.has("seed_tuber_mi") and pvis["seed_tuber_mi"] != null:
			(pvis["seed_tuber_mi"] as MeshInstance3D).visible = not has_cluster
		if pvis.has("potato_flower_grp") and pvis["potato_flower_grp"] != null:
			(pvis["potato_flower_grp"] as Node3D).visible = alive and wilt < 0.55 and trot_early < 0.45 and (stage == "tuber_initiation" or stage == "bulking" or stage == "harvestable")
		# Counter-scale cleanly against p_root.scale so tubers fit snugly inside the basket & air-gap chamber while growing!
		var t_world_scale := clampf(0.42 + (tg / 260.0) * 0.82, 0.42, 1.24) * float(pheno["tuber_scale_mult"])
		var inv_sx := 1.0 / maxf(s * claw_s, 0.25)
		var inv_sy := 1.0 / maxf(s * wilt_y, 0.25)
		t_grp.scale = Vector3(t_world_scale * inv_sx, t_world_scale * inv_sy, t_world_scale * inv_sx)
		t_grp.rotation = Vector3(0.0, float(pheno["tuber_yaw_rad"]), 0.0)
		if pvis.has("seed_tuber_mi") and pvis["seed_tuber_mi"] != null:
			(pvis["seed_tuber_mi"] as Node3D).rotation.y = float(pheno["tuber_yaw_rad"])
		# Hanging air-gap tubers visible through the front DWC polycarbonate window (grow pea-sized -> plump Norland red!)
		if pvis.has("airgap_tuber_grp") and pvis["airgap_tuber_grp"] != null:
			var ag_grp: Node3D = pvis["airgap_tuber_grp"]
			var show_ag := (has_cluster or tg >= 2.0 or age_days >= 14.0)
			ag_grp.visible = show_ag
			var ag_scale := clampf(0.28 + pow(clampf(tg / 240.0, 0.0, 1.15), 0.62) * 0.84, 0.28, 1.14) * float(pheno["tuber_scale_mult"])
			if stage == "harvestable":
				ag_scale = maxf(ag_scale, 0.96 * float(pheno["tuber_scale_mult"]))
			ag_grp.scale = Vector3(ag_scale * inv_sx, ag_scale * inv_sy, ag_scale * inv_sx)
			# Keep hanging air-gap tubers oriented toward the front inspection window with gentle natural variety
			ag_grp.rotation = Vector3(0.0, sin(float(pheno["tuber_yaw_rad"])) * 0.28, 0.0)
		var trot := trot_early
		var tsub := tsub_early
		var show_lent := (tsub > 0.15 or trot > 0.12)
		if pvis.has("lenticel_mi") and pvis["lenticel_mi"] != null:
			(pvis["lenticel_mi"] as MeshInstance3D).visible = show_lent
		if pvis.has("airgap_lenticel_mi") and pvis["airgap_lenticel_mi"] != null:
			(pvis["airgap_lenticel_mi"] as MeshInstance3D).visible = show_lent
		# Authentic earthy mottled rose-red Norland skin (#a63628) -> dull soggy brown-grey hypoxic soft rot!
		var tcol := _apply_hsv_nuance(Color(0.65, 0.21, 0.16), float(pheno["tuber_hue_shift"]), 0.0, float(pheno["val_shift"]) * 0.6)
		if tsub > 0.15:
			tcol = tcol.lerp(Color(0.34, 0.27, 0.22), clampf((tsub - 0.15) * 0.80, 0.0, 0.74))
		tcol = tcol.lerp(Color(0.18, 0.14, 0.11), clampf(trot * 1.15, 0.0, 1.0))
		var tmat: StandardMaterial3D = pvis["tuber_mat"]
		tmat.albedo_color = tcol
		tmat.roughness = lerpf(0.78, 0.24, clampf(maxf(trot, tsub * 0.55), 0.0, 1.0))

	# Circadian breathing, diurnal transpiration turgor posture, circumnutation & per-plant phenotype variation
	if not env.is_empty():
		apply_plant_breathing(p_root, pvis, plant, env)
	else:
		# Apply static phenotype posture & wilt splay even when called without diurnal environment context
		var rigs: Dictionary = pvis.get("crop_rigs", {})
		if rigs.has(crop_key):
			var rig_cfg: Dictionary = rigs[crop_key]
			var ax := float(pheno["aspect_x"])
			var az := float(pheno["aspect_z"])
			var hy := float(pheno["height_y"])
			var out_full := float(pheno["outer_fullness"])
			var in_full := float(pheno["inner_fullness"])
			var base_tilt: Vector2 = pheno["base_tilt_rad"]
			var off_xz: Vector2 = pheno["offset_xz"]
			var outer_n: Node3D = rig_cfg.get("outer_leaves", null)
			if outer_n != null:
				var w_xz := 1.0 + wilt * float(rig_cfg["wilt_xz"])
				var w_y := 1.0 - wilt * float(rig_cfg["wilt_y"])
				outer_n.scale = Vector3(w_xz * ax * out_full, w_y * hy, w_xz * az * out_full)
				if not bool(rig_cfg.get("independent_inner_yaw", false)):
					outer_n.rotation.y = float(pheno["outer_yaw_jitter_rad"])
			var in_yaw := float(pheno["inner_yaw_rad"]) if bool(rig_cfg.get("independent_inner_yaw", false)) else float(pheno["outer_yaw_jitter_rad"]) * -0.75
			for inner_n_v in rig_cfg.get("inner_leaves", []):
				var inner_n: Node3D = inner_n_v as Node3D
				if inner_n != null:
					inner_n.scale = Vector3((1.0 + wilt * 0.14) * ax * in_full, (1.0 - wilt * 0.28) * hy, (1.0 + wilt * 0.14) * az * in_full)
					inner_n.rotation.y = in_yaw
			var stem_n: Node3D = rig_cfg.get("stem", null)
			if stem_n != null:
				var stem_sc := Vector3(ax, (1.0 - wilt * 0.24) * hy, az)
				stem_n.scale = stem_sc
				if crop_key == "potato" and pvis.has("potato_flower_grp") and pvis["potato_flower_grp"] != null:
					(pvis["potato_flower_grp"] as Node3D).scale = stem_sc
			var canopy_n: Node3D = rig_cfg.get("canopy", null)
			if canopy_n != null:
				var slump_mult := 0.28 if crop_key == "potato" else (0.20 if crop_key == "tomato" else 0.08)
				canopy_n.position = Vector3(off_xz.x, -wilt * (0.018 if crop_key == "potato" else 0.008), off_xz.y)
				canopy_n.rotation = Vector3(base_tilt.x + wilt * slump_mult, float(pheno["yaw_rad"]), base_tilt.y + wilt * slump_mult * 0.55)


# ==============================================================================
# 7. AERATED DEEP WATER CULTURE (DWC) BUCKETS — 20L SINGLE & 40L DUAL TUB
# ==============================================================================

func build_dwc_bucket_visual(parent: Node3D, dwc_unit: Dictionary, res: Dictionary, ch: Dictionary, led: Dictionary, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	## Light-tight aerated DWC Bucket (20L) or Dual Tub (40L) with:
	## - Front graduated water-level sight glass (+Z) featuring an AMBER MAX AIR-GAP RING at 14L/28L
	## - Heavy recessed net-pot / potato tuber air-gap lid collar + clear tuber inspection port
	## - Side diaphragm air-pump + airline + optional 4-head peristaltic doser bank
	## - Integrated aluminum overhead LED gantry & height-adjustable horticultural grow bar
	var dwc_id := String(dwc_unit["id"])
	var is_dual := String(dwc_unit.get("type", "dwc_20l")) == "dwc_40l"
	var root := Node3D.new()
	root.name = "DWC_" + dwc_id
	parent.add_child(root)

	var buck_h := 0.39
	var buck_r := 0.185
	var tub_w := 0.78 if is_dual else 0.37
	var tub_d := 0.40 if is_dual else 0.37
	var dark_hdpe := pbr_mat("hdpe", Color(0.15, 0.18, 0.22)) # light-tight dark bucket prevents algae & green potatoes
	var lid_mat := pbr_mat("hdpe", Color(0.20, 0.44, 0.50))
	var alu := pbr_mat("anodized_alu", Color(0.72, 0.76, 0.80))
	var steel := pbr_mat("brushed_steel", Color(0.76, 0.80, 0.84))
	var brass := pbr_mat("brushed_steel", Color(0.84, 0.68, 0.32))
	var rubber := pbr_mat("rubber", Color(0.14, 0.15, 0.17))
	var amber_ring := emissive_mat(Color(0.96, 0.62, 0.12), 0.75)

	# 1. Cutaway Light-Tight HDPE Vessel with Front Polycarbonate Air-Gap Inspection Window + Heavy Lid
	var hw := _ensure_dwc_hardware_meshes(is_dual)
	var inner_chamber_mat := pbr_mat("rubber", Color(0.075, 0.088, 0.102))
	var win_glass_mat: StandardMaterial3D
	if _mats.has("dwc_airgap_window_glass"):
		win_glass_mat = _mats["dwc_airgap_window_glass"]
	else:
		win_glass_mat = glass_mat(Color(0.86, 0.94, 0.98), 0.08)
		win_glass_mat.roughness = 0.05
		win_glass_mat.metallic_specular = 0.28
		_mats["dwc_airgap_window_glass"] = win_glass_mat
	var inner_water_mat: StandardMaterial3D
	if _mats.has("dwc_chamber_water"):
		inner_water_mat = _mats["dwc_chamber_water"]
	else:
		inner_water_mat = glass_mat(Color(0.10, 0.42, 0.58), 0.42)
		inner_water_mat.emission_enabled = true
		inner_water_mat.emission = Color(0.04, 0.18, 0.28)
		inner_water_mat.emission_energy_multiplier = 0.07
		_mats["dwc_chamber_water"] = inner_water_mat

	var shell_mi := MeshInstance3D.new()
	shell_mi.name = "DWCCutawayShell"
	shell_mi.mesh = hw["shell"]
	shell_mi.material_override = dark_hdpe
	root.add_child(shell_mi)

	var inner_mi := MeshInstance3D.new()
	inner_mi.name = "DWCAirGapInterior"
	inner_mi.mesh = hw["inner"]
	inner_mi.material_override = inner_chamber_mat
	inner_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(inner_mi)

	var frame_mi := MeshInstance3D.new()
	frame_mi.name = "DWCWindowBezel"
	frame_mi.mesh = hw["frame"]
	frame_mi.material_override = alu
	frame_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(frame_mi)

	var glass_mi := MeshInstance3D.new()
	glass_mi.name = "DWCAirGapWindowPane"
	glass_mi.mesh = hw["glass"]
	glass_mi.material_override = win_glass_mat
	glass_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(glass_mi)

	if is_dual:
		# Narrow central bridge between the two cutaway chambers (leaves both front windows unobstructed!)
		add_extrusion(root, Vector3(0.14, buck_h, buck_r * 1.72), Vector3(0.0, buck_h * 0.5, 0.0), dark_hdpe)
		add_extrusion(root, Vector3(0.42, 0.028, buck_r * 2.04), Vector3(0.0, buck_h + 0.010, 0.0), lid_mat)
		add_cyl(root, buck_r * 1.04, buck_r * 1.04, 0.028, Vector3(-0.20, buck_h + 0.010, 0.0), lid_mat, Vector3.ZERO, 18)
		add_cyl(root, buck_r * 1.04, buck_r * 1.04, 0.028, Vector3(0.20, buck_h + 0.010, 0.0), lid_mat, Vector3.ZERO, 18)
		for wx in [-0.20, 0.20]:
			add_cyl(root, buck_r - 0.012, buck_r - 0.016, 0.205, Vector3(wx, 0.118, 0.0), inner_water_mat, Vector3.ZERO, 16).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	else:
		# Heavy flanged snap-lid + subtle lower nutrient bath surface below the 14 L air-gap window
		add_cyl(root, buck_r + 0.012, buck_r + 0.012, 0.028, Vector3(0.0, buck_h + 0.010, 0.0), lid_mat, Vector3.ZERO, 22)
		add_cyl(root, buck_r - 0.012, buck_r - 0.018, 0.205, Vector3(0.0, 0.118, 0.0), inner_water_mat, Vector3.ZERO, 18).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	# 2. Front (+Z) Graduated Waterline Sight Glass + AMBER MAX AIR-GAP LINE (at 70% = 14L / 28L!)
	#    On single 20L bucket, sits cleanly on front-right (+X) beside the clear polycarbonate air-gap inspection window!
	var sg_x := 0.0 if is_dual else 0.128
	var sg_z := (buck_r + 0.024) if is_dual else 0.165
	var sg_h := buck_h * 0.78
	var sg_mid_y := buck_h * 0.46
	var sg_bot_y := sg_mid_y - sg_h * 0.5
	var sg_tube := add_cyl(root, 0.015, 0.015, sg_h, Vector3(sg_x, sg_mid_y, sg_z), glass_mat(Color(0.86, 0.96, 1.0), 0.30), Vector3.ZERO, 12)
	sg_tube.set_meta("ghost_front_meter", true)
	var sg_lo := add_cyl(root, 0.018, 0.018, 0.018, Vector3(sg_x, sg_bot_y, sg_z), brass, Vector3.ZERO, 10)
	sg_lo.set_meta("ghost_front_meter", true)
	var sg_hi := add_cyl(root, 0.018, 0.018, 0.018, Vector3(sg_x, sg_mid_y + sg_h * 0.5, sg_z), brass, Vector3.ZERO, 10)
	sg_hi.set_meta("ghost_front_meter", true)
	# Bright amber air-gap ceiling collar at 70% capacity (14 L on 20L bucket; 28 L on 40L tub)
	var gap_y := sg_bot_y + (sg_h - 0.02) * 0.70 + 0.01
	var gap_ring := add_cyl(root, 0.021, 0.021, 0.008, Vector3(sg_x, gap_y, sg_z), amber_ring, Vector3.ZERO, 14)
	gap_ring.set_meta("ghost_front_meter", true)

	var water_col := MeshInstance3D.new()
	water_col.set_meta("ghost_front_meter", true)
	var wcm := CylinderMesh.new()
	wcm.top_radius = 0.0105
	wcm.bottom_radius = 0.0105
	wcm.height = sg_h - 0.02
	wcm.radial_segments = 10
	water_col.mesh = wcm
	var water_mat := emissive_mat(Color(0.18, 0.72, 0.94), 0.38)
	water_col.material_override = water_mat
	water_col.position = Vector3(sg_x, sg_mid_y, sg_z)
	root.add_child(water_col)

	var sediment_mat := pbr_mat("hdpe", Color(0.96, 0.96, 0.94))
	var sediment_col := MeshInstance3D.new()
	var scm := CylinderMesh.new()
	scm.top_radius = 0.0112
	scm.bottom_radius = 0.0112
	scm.height = (sg_h - 0.02) * 0.30
	scm.radial_segments = 10
	sediment_col.mesh = scm
	sediment_col.material_override = sediment_mat
	sediment_col.position = Vector3(sg_x, sg_bot_y + 0.02, sg_z)
	sediment_col.visible = false
	root.add_child(sediment_col)

	# 3. External Diaphragm Air-Stone Pump (+X side) + clear airline into lid
	var air_x := (0.44 if is_dual else 0.245)
	add_capsule(root, 0.036, 0.105, Vector3(air_x, 0.065, 0.0), pbr_mat("anodized_alu", Color(0.20, 0.24, 0.29)), Vector3(0, 0, 90))
	var pump_led_mat := emissive_mat(Color(0.18, 0.92, 0.45), 1.6)
	var pump_led := add_cyl(root, 0.008, 0.008, 0.012, Vector3(air_x, 0.104, 0.018), pump_led_mat, Vector3.ZERO, 10)
	add_curved_hose(root, [
		Vector3(air_x - 0.02, 0.085, 0.0),
		Vector3(air_x - 0.04, buck_h + 0.045, 0.0),
		Vector3((0.34 if is_dual else 0.14), buck_h + 0.045, 0.0),
		Vector3((0.32 if is_dual else 0.13), buck_h + 0.015, 0.0),
	], 0.0045, glass_mat(Color(0.88, 0.95, 1.0), 0.55))

	# 4. Optional 4-Head Peristaltic Dosing Bank (mounted on front-left side of lid rim when installed)
	var peri_root := Node3D.new()
	peri_root.name = "PeristalticBank"
	peri_root.position = Vector3(-0.08 if not is_dual else -0.18, buck_h + 0.085, -buck_r + 0.02)
	root.add_child(peri_root)
	add_extrusion(peri_root, Vector3(0.28, 0.088, 0.062), Vector3.ZERO, pbr_mat("anodized_alu", Color(0.16, 0.19, 0.23)))
	var head_cols := [Color(0.22, 0.68, 0.85), Color(0.90, 0.64, 0.22), Color(0.88, 0.30, 0.20), Color(0.66, 0.36, 0.86)]
	var rotors: Array[Node3D] = []
	for hi in range(4):
		var hx := -0.096 + float(hi) * 0.064
		add_cyl(peri_root, 0.025, 0.025, 0.020, Vector3(hx, 0.0, 0.036), glass_mat(Color(0.92, 0.96, 1.0), 0.32), Vector3(90, 0, 0), 14)
		var rotor := Node3D.new()
		rotor.position = Vector3(hx, 0.0, 0.038)
		peri_root.add_child(rotor)
		for ri in range(3):
			var ang := float(ri) * TAU / 3.0
			add_cyl(rotor, 0.006, 0.006, 0.022, Vector3(cos(ang) * 0.013, sin(ang) * 0.013, 0.0), pbr_mat("hdpe", head_cols[hi]), Vector3(90, 0, 0), 8)
		rotors.append(rotor)
	var peri_led_mat := emissive_mat(Color(0.22, 0.88, 0.55), 1.4)
	add_cyl(peri_root, 0.006, 0.006, 0.010, Vector3(0.125, 0.034, 0.032), peri_led_mat, Vector3(90, 0, 0), 10)
	peri_root.visible = bool(res.get("peristaltic_installed", false))

	# 5. Open Recessed Upper Net-Pot / Potato Air-Gap Basket(s) + Plant Visuals + Translucent Inspection Port
	var site_xs: Array = ch.get("site_x_offsets", [0.0])
	var plant_nodes: Array[Node3D] = []
	var plant_visuals: Array[Dictionary] = []
	var site_y := buck_h + 0.026
	var basket_dark := pbr_mat("rubber", Color(0.055, 0.062, 0.072))
	basket_dark.roughness = 0.88
	var clay_pebble := pbr_mat("rubber", Color(0.44, 0.29, 0.21))
	for si in range(site_xs.size()):
		var sx := float(site_xs[si])
		# Cached open hollow 6-inch dark air-gap basket collar (zero per-placement SurfaceTool allocation!)
		var y_base := site_y - 0.008
		var bask_mi := MeshInstance3D.new()
		bask_mi.mesh = hw["basket"]
		bask_mi.material_override = rubber
		bask_mi.position = Vector3(sx, site_y, 0.0)
		root.add_child(bask_mi)
		# Dark recessed hollow air-gap bed floor inside the basket + subtle ring of LECA clay pebbles along outer edge
		add_cyl(root, 0.081, 0.081, 0.004, Vector3(sx, y_base + 0.002, 0.0), basket_dark, Vector3.ZERO, 16)
		for ki in range(10):
			var ka := (float(ki) / 10.0) * TAU + 0.25
			var kr := 0.068 + float(ki % 2) * 0.005
			add_cyl(root, 0.009, 0.010, 0.008, Vector3(sx + cos(ka) * kr, y_base + 0.006, sin(ka) * kr), clay_pebble, Vector3(12, rad_to_deg(ka), 0), 7).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# Translucent inspection ring window on front of lid showing air-gap tuber zone inside!
		add_cyl(root, 0.044, 0.044, 0.008, Vector3(sx, buck_h + 0.025, 0.115), glass_mat(Color(0.84, 0.94, 0.98), 0.35), Vector3.ZERO, 14).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

		var p_root := Node3D.new()
		p_root.position = Vector3(sx, y_base + 0.010, 0.0)
		p_root.visible = false
		root.add_child(p_root)
		var pvis := _populate_lettuce_rosette(p_root)
		plant_nodes.append(p_root)
		plant_visuals.append(pvis)

	# 6. Integrated Rear Extruded Aluminum Overhead LED Stand + Adjustable LED Bar
	var gantry_y := 1.28
	var post_z := -buck_r - 0.025
	var post_xs: Array[float] = []
	if is_dual:
		post_xs = [-0.36, 0.36]
	else:
		post_xs = [-0.15, 0.15]
	for px in post_xs:
		add_cyl(root, 0.015, 0.015, gantry_y, Vector3(px, gantry_y * 0.5, post_z), alu, Vector3.ZERO, 10)
		add_cyl(root, 0.024, 0.026, 0.020, Vector3(px, 0.010, post_z), rubber, Vector3.ZERO, 10)
		# Cantilever top support arm extending forward over the bucket canopy
		add_cyl(root, 0.012, 0.012, buck_r + 0.10, Vector3(px, gantry_y - 0.02, post_z + (buck_r + 0.10) * 0.5), alu, Vector3(90, 0, 0), 8)
	var span_x := 0.76 if is_dual else 0.34
	add_cyl(root, 0.013, 0.013, span_x, Vector3(0.0, gantry_y - 0.02, 0.0), alu, Vector3(0, 0, 90), 8)

	# Height-adjustable horticultural LED bar suspended beneath the cantilever gantry
	var led_root := Node3D.new()
	led_root.position = Vector3(0.0, site_y, 0.0)
	root.add_child(led_root)
	var led_vis := build_led_bar_visual(led_root, led, (0.98 if is_dual else 0.56), gantry_y - site_y - 0.03, prompt_cb, interact_cb)

	# Unified solid collider covering bucket + air pump -> opens all-in-one DWC Bucket modal!
	var inter := HydroInteractableScript.new()
	inter.setup("dwc_unit", dwc_id, prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(tub_w + 0.16, buck_h + 0.24, tub_d + 0.10)
	cs.shape = bs
	cs.position = Vector3(0.03, (buck_h + 0.20) * 0.5, 0.0)
	inter.add_child(cs)
	root.add_child(inter)

	return {
		"root": root,
		"dwc_id": dwc_id,
		"res_id": String(dwc_unit["reservoir_id"]),
		"ch_id": String(dwc_unit["channel_id"]),
		"led_id": String(dwc_unit["light_id"]),
		"water_col": water_col,
		"water_mat": water_mat,
		"sediment_col": sediment_col,
		"sg_base_y": sg_bot_y + 0.01,
		"sg_max_h": sg_h - 0.02,
		"pump_led_mat": pump_led_mat,
		"pump_led": pump_led,
		"peri_root": peri_root,
		"peri_rotors": rotors,
		"peri_led_mat": peri_led_mat,
		"plant_nodes": plant_nodes,
		"plant_visuals": plant_visuals,
		"led_vis": led_vis,
	}


# ==============================================================================
# 6. HEIGHT-ADJUSTABLE LED GROW-LIGHT BAR + DYNAMIC SUSPENSION CABLES
# ==============================================================================

func build_led_bar_visual(parent: Node3D, led: Dictionary, rack_width: float, gantry_y: float, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "LED_" + String(led["id"])
	parent.add_child(root)

	var bar_len := float(led.get("bar_length_m", rack_width - 0.16))
	var bar_zs: Array = led.get("bar_z_offsets", [-0.165, 0.165])
	if bar_zs.is_empty():
		bar_zs = [0.0]
	var alu := pbr_mat("anodized_alu", Color(0.68, 0.72, 0.76))
	var cap := pbr_mat("hdpe", Color(0.18, 0.20, 0.23))
	var wire_mat := pbr_mat("brushed_steel", Color(0.52, 0.55, 0.58))

	# Moving twin/single linear bar rig (moves up/down along Y as height_above_tray_m changes!)
	var bar_node := Node3D.new()
	bar_node.name = "BarAssembly"
	root.add_child(bar_node)

	var diode_mat := emissive_mat(Color(1.0, 0.91, 0.84), 2.2)
	var bar_w := 0.088 if bar_zs.size() >= 2 else 0.12
	for bz_v in bar_zs:
		var bz := float(bz_v)
		# Finned extruded aluminum heatsink spine + rounded end caps
		add_extrusion(bar_node, Vector3(bar_len, 0.022, bar_w), Vector3(0.0, 0.015, bz), alu)
		for fz in [-bar_w * 0.34, 0.0, bar_w * 0.34]:
			add_extrusion(bar_node, Vector3(bar_len - 0.02, 0.015, 0.005), Vector3(0.0, 0.032, bz + fz), alu)
		for sx in [-bar_len * 0.5, bar_len * 0.5]:
			add_cyl(bar_node, 0.017, 0.017, bar_w + 0.006, Vector3(sx, 0.016, bz), cap, Vector3(90, 0, 0), 12)
		# Full-spectrum horticultural diode strip along full bar length
		add_extrusion(bar_node, Vector3(bar_len - 0.06, 0.007, bar_w * 0.74), Vector3(0.0, -0.001, bz), diode_mat)

	# Cross-tie bars linking dual linear bars into a rigid suspended fixture
	var span_z := 0.36 if bar_zs.size() >= 2 else 0.14
	if bar_zs.size() >= 2:
		for sx in [-bar_len * 0.42, 0.0, bar_len * 0.42]:
			add_cyl(bar_node, 0.008, 0.008, span_z, Vector3(sx, 0.032, 0.0), alu, Vector3(90, 0, 0), 8)

	# Cylindrical anodized driver module atop center cross-tie + glowing driver status LED
	add_cyl(bar_node, 0.020, 0.020, 0.22, Vector3(0.0, 0.052, 0.0), pbr_mat("anodized_alu", Color(0.24, 0.28, 0.34)), Vector3(0, 0, 90), 14)
	var driver_led_mat := emissive_mat(Color(0.26, 0.96, 0.52), 1.4)
	add_cyl(bar_node, 0.007, 0.007, 0.010, Vector3(0.085, 0.052, 0.020), driver_led_mat, Vector3(90, 0, 0), 10)

	# 3 evenly distributed wide-angle SpotLight3Ds along the bar length for smooth, even linear illumination
	# (eliminates center hot-spotting; shadow_enabled=false & tight range preserve 144Hz FPS and prevent wall bleed)
	var spots: Array[SpotLight3D] = []
	for sx in [-bar_len * 0.32, 0.0, bar_len * 0.32]:
		var spot := SpotLight3D.new()
		spot.light_color = Color(1.0, 0.90, 0.84)
		spot.light_energy = 0.78
		spot.spot_range = 1.32
		spot.spot_attenuation = 1.35
		spot.spot_angle = 74.0
		spot.shadow_enabled = false
		spot.position = Vector3(sx, -0.02, 0.0)
		spot.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
		bar_node.add_child(spot)
		spots.append(spot)

	var is_fixed_led := bool(led.get("fixed_height", false))
	var cables: Array[MeshInstance3D] = []
	var cable_zs: Array[float] = []
	if bar_zs.size() >= 2:
		cable_zs = [-0.165, 0.165]
	else:
		cable_zs = [0.0]
	if is_fixed_led:
		# Rigid CNC mounting clips for Nadya's fixed-height 3-tier stacked LED bars (no loose cables)
		var clip_node := Node3D.new()
		clip_node.name = "FixedMountClips"
		bar_node.add_child(clip_node)
		for sx in [-bar_len * 0.45, bar_len * 0.45]:
			for cz in cable_zs:
				add_extrusion(clip_node, Vector3(0.032, 0.026, 0.044), Vector3(sx, 0.034, cz), cap)
	else:
		# Dynamic vertical braided steel suspension cables from gantry_y down to rig corners
		for sx in [-bar_len * 0.42, bar_len * 0.42]:
			for cz in cable_zs:
				add_cyl(bar_node, 0.012, 0.012, 0.018, Vector3(sx, 0.040, cz), cap, Vector3(90, 0, 0), 10)
				var cmi := add_cyl(root, 0.003, 0.003, 0.30, Vector3(sx, gantry_y - 0.15, cz), wire_mat, Vector3.ZERO, 6)
				cables.append(cmi)

	# Interactive collider attached directly to bar_node so it moves with the rig
	var inter := HydroInteractableScript.new()
	inter.setup("light", String(led["id"]), prompt_cb, interact_cb, -1, false)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(bar_len + 0.04, 0.10, span_z + 0.10)
	cs.shape = bs
	cs.position = Vector3(0.0, 0.02, 0.0)
	inter.add_child(cs)
	bar_node.add_child(inter)

	return {
		"root": root,
		"bar_node": bar_node,
		"diode_mat": diode_mat,
		"driver_led_mat": driver_led_mat,
		"spots": spots,
		"cables": cables,
		"gantry_y": gantry_y,
	}


# ==============================================================================
# HERO-PASS BOTANICAL SPROUTS (<= 145 TRIS/SPROUT · TRANSLUCENT CHLOROPHYLL)
# ==============================================================================

func _make_sprout_mat(albedo: Color, backlight_col: Color, rough: float = 0.44, double_sided: bool = true, use_vcol: bool = true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = albedo
	m.roughness = rough
	m.metallic = 0.0
	m.vertex_color_use_as_albedo = use_vcol
	m.vertex_color_is_srgb = use_vcol
	if double_sided:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if backlight_col.a > 0.01:
		m.backlight_enabled = true
		m.backlight = Color(backlight_col.r, backlight_col.g, backlight_col.b, 1.0)
	return m


static func _st_add_curved_tube_colored(
	st: SurfaceTool,
	pts: Array[Vector3],
	radii: Array[float],
	colors: Array[Color],
	segs: int = 5,
	cap_tip: bool = true
) -> void:
	## Smooth curved botanical stem/hook tube with parallel-transport frames and
	## guaranteed outward CW winding + smooth analytic radial normals (zero dark creases!).
	if pts.size() < 2:
		return
	var rings: Array = []
	var nrings: Array = []
	var prev_u := Vector3.ZERO
	for pi in range(pts.size()):
		var p: Vector3 = pts[pi]
		var tang: Vector3
		if pi == 0:
			tang = (pts[1] - pts[0]).normalized()
		elif pi == pts.size() - 1:
			tang = (pts[pi] - pts[pi - 1]).normalized()
		else:
			tang = (pts[pi + 1] - pts[pi - 1]).normalized()
		if tang.length_squared() < 1e-6:
			tang = Vector3.UP
		var u_vec: Vector3
		if pi == 0 or prev_u.length_squared() < 0.01:
			var ref := Vector3.FORWARD if absf(tang.dot(Vector3.FORWARD)) < 0.90 else Vector3.RIGHT
			u_vec = tang.cross(ref).normalized()
		else:
			# Parallel transport keeps ring seam aligned cleanly along curved hooks with zero twist
			u_vec = (prev_u - tang * prev_u.dot(tang))
			if u_vec.length_squared() < 1e-6:
				u_vec = tang.cross(Vector3.FORWARD).normalized()
			else:
				u_vec = u_vec.normalized()
		prev_u = u_vec
		var v_vec := tang.cross(u_vec).normalized()
		var r := radii[mini(pi, radii.size() - 1)]
		var ring: Array[Vector3] = []
		var nring: Array[Vector3] = []
		for si in range(segs):
			var ang := (float(si) / float(segs)) * TAU
			var dir := (u_vec * cos(ang) + v_vec * sin(ang)).normalized()
			ring.append(p + dir * r)
			nring.append(dir)
		rings.append(ring)
		nrings.append(nring)

	# Set smooth group on vertices so SurfaceTool.generate_normals() produces silky-smooth welded shading
	# (never mixes normal sign with triangle winding!)
	for pi in range(pts.size() - 1):
		var ra: Array = rings[pi]
		var rb: Array = rings[pi + 1]
		var na: Array = nrings[pi]
		var nb: Array = nrings[pi + 1]
		var ca: Color = colors[mini(pi, colors.size() - 1)]
		var cb: Color = colors[mini(pi + 1, colors.size() - 1)]
		for si in range(segs):
			var ni := (si + 1) % segs
			var p0: Vector3 = ra[si]
			var p1: Vector3 = ra[ni]
			var p2: Vector3 = rb[ni]
			var p3: Vector3 = rb[si]
			var n0: Vector3 = na[si]
			var n1: Vector3 = na[ni]
			var n2: Vector3 = nb[ni]
			var n3: Vector3 = nb[si]
			var avg_n := (n0 + n1 + n2 + n3).normalized()
			# Godot 4 front-face CW check: front normal = (c - a).cross(b - a)
			var tri_n := (p2 - p0).cross(p1 - p0)
			st.set_smooth_group(0)
			if tri_n.dot(avg_n) >= 0.0:
				st.set_color(ca); st.add_vertex(p0)
				st.set_color(ca); st.add_vertex(p1)
				st.set_color(cb); st.add_vertex(p2)
				st.set_color(ca); st.add_vertex(p0)
				st.set_color(cb); st.add_vertex(p2)
				st.set_color(cb); st.add_vertex(p3)
			else:
				st.set_color(ca); st.add_vertex(p0)
				st.set_color(cb); st.add_vertex(p2)
				st.set_color(ca); st.add_vertex(p1)
				st.set_color(ca); st.add_vertex(p0)
				st.set_color(cb); st.add_vertex(p3)
				st.set_color(cb); st.add_vertex(p2)
	if cap_tip:
		var last_r: Array = rings[rings.size() - 1]
		var tip_p: Vector3 = pts[pts.size() - 1]
		var tip_c: Color = colors[colors.size() - 1]
		var tip_n := (pts[pts.size() - 1] - pts[pts.size() - 2]).normalized()
		for si in range(segs):
			var ni := (si + 1) % segs
			var a: Vector3 = tip_p
			var b: Vector3 = last_r[si]
			var c: Vector3 = last_r[ni]
			var tri_n := (c - a).cross(b - a)
			st.set_smooth_group(1)
			st.set_color(tip_c)
			if tri_n.dot(tip_n) >= 0.0:
				st.add_vertex(a); st.add_vertex(b); st.add_vertex(c)
			else:
				st.add_vertex(a); st.add_vertex(c); st.add_vertex(b)


static func _st_add_sculpted_blade(
	st: SurfaceTool,
	xform: Transform3D,
	length_m: float,
	half_w_m: float,
	cup_h: float,
	arch_drop: float,
	midrib_dip: float,
	ruffle_amp: float,
	serration_amp: float,
	bilobe_notch: float,
	col_base: Color,
	col_mid: Color,
	col_tip: Color,
	u_steps: int = 3,
	v_steps: int = 4
) -> void:
	## Sculpted curved botanical blade extending along local +X from petiole (0,0,0)
	## with organic outline, central midrib V-crease, transverse cupping, longitudinal droop,
	## optional bi-lobed cotyledon notch, ruffled lettuce margins, or serrated tomato teeth!
	var grid: Array = []
	var cgrid: Array = []
	for iu in range(u_steps + 1):
		var u := float(iu) / float(u_steps) # 0 = petiole base, 1 = blade tip
		# Natural obovate / ovate width envelope
		var env := sin(pow(u, 0.72) * PI)
		if u < 0.12:
			env = maxf(env, 0.14)
		if bilobe_notch > 0.0 and u > 0.78:
			env = maxf(env, 0.56 * (1.0 - (u - 0.78) * 1.4))
		var row: Array[Vector3] = []
		var crow: Array[Color] = []
		for iv in range(v_steps + 1):
			var vn := (float(iv) / float(v_steps)) * 2.0 - 1.0 # -1..+1 across width
			var abs_v := absf(vn)
			var tooth := 1.0
			if serration_amp > 0.0 and abs_v > 0.75 and u > 0.18 and u < 0.92:
				tooth += serration_amp * sin(u * PI * 5.0)
			var x_pos := u * length_m
			if bilobe_notch > 0.0 and u > 0.85:
				x_pos -= bilobe_notch * length_m * (1.0 - abs_v) * ((u - 0.85) / 0.15)
			var z_pos := vn * half_w_m * env * tooth
			# Transverse concave cup + central midrib valley + longitudinal graceful arch
			var y_pos := cup_h * (abs_v * abs_v) * sin(u * PI)
			y_pos -= midrib_dip * (1.0 - abs_v) * sin(u * PI)
			y_pos += arch_drop * (u * (1.0 - u) * 3.2 - u * u * 0.55)
			if ruffle_amp > 0.0 and abs_v > 0.65:
				y_pos += ruffle_amp * sin(u * PI * 4.5 + vn * 2.2) * abs_v
			row.append(xform * Vector3(x_pos, y_pos, z_pos))
			# Smooth luminous chlorophyll gradient: pale lime-chartreuse base/midrib -> rich emerald margins
			var c_long := col_base.lerp(col_mid, clampf(u * 1.5, 0.0, 1.0)).lerp(col_tip, clampf((u - 0.45) * 1.6, 0.0, 1.0))
			var c_final := c_long.lerp(col_base.lightened(0.18), (1.0 - abs_v) * 0.28)
			crow.append(c_final)
		grid.append(row)
		cgrid.append(crow)

	for iu in range(u_steps):
		for iv in range(v_steps):
			var p00: Vector3 = grid[iu][iv]
			var p10: Vector3 = grid[iu + 1][iv]
			var p11: Vector3 = grid[iu + 1][iv + 1]
			var p01: Vector3 = grid[iu][iv + 1]
			var c00: Color = cgrid[iu][iv]
			var c10: Color = cgrid[iu + 1][iv]
			var c11: Color = cgrid[iu + 1][iv + 1]
			var c01: Color = cgrid[iu][iv + 1]
			st.set_color(c00); st.add_vertex(p00)
			st.set_color(c10); st.add_vertex(p10)
			st.set_color(c11); st.add_vertex(p11)
			st.set_color(c00); st.add_vertex(p00)
			st.set_color(c11); st.add_vertex(p11)
			st.set_color(c01); st.add_vertex(p01)


func _ensure_hero_sprout_meshes() -> void:
	if _sprout_hook_mesh != null:
		return

	# Shared translucent chlorophyll PBR materials (sRGB vertex gradients + subtle warm chlorophyll backlight!)
	_sprout_mats["hook"] = _make_sprout_mat(Color(1.0, 1.0, 1.0), Color(0.24, 0.36, 0.08), 0.46, true, true)
	_sprout_mats["testa"] = _make_sprout_mat(Color(0.26, 0.14, 0.07), Color(0.0, 0.0, 0.0, 0.0), 0.40, true, false)
	_sprout_mats["stem_lettuce"] = _make_sprout_mat(Color(0.95, 1.0, 0.90), Color(0.20, 0.34, 0.07), 0.48, true, true)
	_sprout_mats["stem_tomato"] = _make_sprout_mat(Color(0.76, 0.86, 0.68), Color(0.16, 0.28, 0.06), 0.66, true, true)
	_sprout_mats["stem_potato"] = _make_sprout_mat(Color(0.96, 0.92, 0.96), Color(0.14, 0.10, 0.14), 0.56, true, true)
	_sprout_mats["coty_lettuce"] = _make_sprout_mat(Color(1.0, 1.0, 1.0), Color(0.22, 0.40, 0.07), 0.42, true, true)
	_sprout_mats["coty_tomato"] = _make_sprout_mat(Color(0.94, 1.0, 0.90), Color(0.16, 0.32, 0.05), 0.50, true, true)
	_sprout_mats["plumule"] = _make_sprout_mat(Color(0.46, 0.78, 0.14), Color(0.32, 0.50, 0.08), 0.36, false, false)
	_sprout_mats["true_lettuce"] = _make_sprout_mat(Color(1.0, 1.0, 1.0), Color(0.24, 0.42, 0.07), 0.44, true, true)
	_sprout_mats["true_tomato"] = _make_sprout_mat(Color(1.0, 1.0, 1.0), Color(0.14, 0.28, 0.04), 0.54, true, true)
	_sprout_mats["true_potato"] = _make_sprout_mat(Color(1.0, 1.0, 1.0), Color(0.12, 0.26, 0.05), 0.50, true, true)

	# 1. Stage A — Curved Pale-Chartreuse/Ivory Hypocotyl Apical Hook (~55 tris)
	var st_hook := SurfaceTool.new()
	st_hook.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hook_pts: Array[Vector3] = [
		Vector3(0.0, 0.0000, 0.0),
		Vector3(-0.0006, 0.0042, 0.0),
		Vector3(-0.0002, 0.0086, 0.0),
		Vector3(0.0018, 0.0118, 0.0),
		Vector3(0.0046, 0.0114, 0.0),
		Vector3(0.0062, 0.0084, 0.0),
	]
	var hook_r: Array[float] = [0.0018, 0.0016, 0.00145, 0.00135, 0.00125, 0.0011]
	var hook_c: Array[Color] = [
		Color(0.74, 0.78, 0.52),
		Color(0.66, 0.76, 0.40),
		Color(0.56, 0.74, 0.30),
		Color(0.46, 0.70, 0.22),
		Color(0.36, 0.66, 0.18),
		Color(0.28, 0.62, 0.14),
	]
	_st_add_curved_tube_colored(st_hook, hook_pts, hook_r, hook_c, 5, true)
	st_hook.generate_normals()
	_sprout_hook_mesh = st_hook.commit()

	# 2. Stage A — Split Brown Seed-Coat Hull (Testa, ~16 tris) clinging to emerging tip
	var st_testa := SurfaceTool.new()
	st_testa.begin(Mesh.PRIMITIVE_TRIANGLES)
	var t_col := Color(0.26, 0.14, 0.07)
	for side_s in [-1.0, 1.0]:
		var xf_t := Transform3D(Basis.from_euler(Vector3(0.0, 0.0, side_s * 0.26)), Vector3(0.0, 0.0, side_s * 0.0006))
		_st_add_sculpted_blade(st_testa, xf_t, 0.0056, 0.0021, -0.0014 * side_s, 0.0008, 0.0, 0.0, 0.0, 0.0, t_col, t_col, t_col.darkened(0.22), 2, 2)
	st_testa.generate_normals()
	_sprout_testa_mesh = st_testa.commit()

	# 3. Stage B & C — Gently Curved Upright Hypocotyl Stem (~40 tris)
	var st_stem := SurfaceTool.new()
	st_stem.begin(Mesh.PRIMITIVE_TRIANGLES)
	var stem_pts: Array[Vector3] = [
		Vector3(0.0, 0.0000, 0.0),
		Vector3(0.0005, 0.0044, 0.0002),
		Vector3(0.0008, 0.0092, 0.0004),
		Vector3(0.0004, 0.0135, 0.0002),
		Vector3(0.0000, 0.0170, 0.0000),
	]
	var stem_r: Array[float] = [0.00165, 0.00145, 0.00130, 0.00118, 0.00108]
	var stem_c: Array[Color] = [
		Color(0.72, 0.76, 0.50),
		Color(0.58, 0.72, 0.34),
		Color(0.44, 0.68, 0.24),
		Color(0.32, 0.62, 0.18),
		Color(0.24, 0.56, 0.14),
	]
	_st_add_curved_tube_colored(st_stem, stem_pts, stem_r, stem_c, 5, false)
	st_stem.generate_normals()
	_sprout_stem_mesh = st_stem.commit()

	# 4. Stage B & C — Bi-Lobed Cupped Cotyledon Blade (Lettuce: rounded emarginate spoon, 24 tris/blade)
	var st_cl := SurfaceTool.new()
	st_cl.begin(Mesh.PRIMITIVE_TRIANGLES)
	_st_add_sculpted_blade(
		st_cl, Transform3D.IDENTITY,
		0.0155, 0.0070, 0.0022, 0.0026, 0.0013,
		0.0, 0.0, 0.12,
		Color(0.48, 0.74, 0.20), Color(0.28, 0.62, 0.14), Color(0.18, 0.50, 0.10),
		3, 4
	)
	st_cl.generate_normals()
	_sprout_coty_lettuce_mesh = st_cl.commit()

	# 4B. Tomato Cotyledon Blade (slender lance-ovate pointed, 24 tris/blade)
	var st_ct := SurfaceTool.new()
	st_ct.begin(Mesh.PRIMITIVE_TRIANGLES)
	_st_add_sculpted_blade(
		st_ct, Transform3D.IDENTITY,
		0.0165, 0.0038, 0.0016, 0.0022, 0.0010,
		0.0, 0.0, 0.0,
		Color(0.36, 0.60, 0.16), Color(0.20, 0.48, 0.12), Color(0.14, 0.38, 0.09),
		3, 4
	)
	st_ct.generate_normals()
	_sprout_coty_tomato_mesh = st_ct.commit()

	# 5. Stage B — Bright-Lime Central Apical Plumule Bud (8 tris)
	var st_pl := SurfaceTool.new()
	st_pl.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pb := Vector3(0.0, 0.0, 0.0)
	var pt := Vector3(0.0, 0.0052, 0.0)
	var pr := 0.0017
	var pm: Array[Vector3] = [
		Vector3(pr, 0.0022, 0.0),
		Vector3(0.0, 0.0022, pr * 0.85),
		Vector3(-pr, 0.0022, 0.0),
		Vector3(0.0, 0.0022, -pr * 0.85),
	]
	for pi in range(4):
		var ni := (pi + 1) % 4
		_st_add_tri(st_pl, pb, pm[ni], pm[pi], ((pm[pi] + pm[ni]) * 0.5 + Vector3(0, -0.003, 0)).normalized(), false)
		_st_add_tri(st_pl, pt, pm[pi], pm[ni], ((pm[pi] + pm[ni]) * 0.5 + Vector3(0, 0.003, 0)).normalized(), false)
	st_pl.generate_normals()
	_sprout_plumule_mesh = st_pl.commit()

	# 6A. Stage C True Leaves — Buttercrunch Lettuce (decussate softly cupped ruffled tender pair, 36 tris)
	var st_tl := SurfaceTool.new()
	st_tl.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side_l in [-1.0, 1.0]:
		var yaw_l := (PI * 0.5) if side_l > 0.0 else (-PI * 0.5)
		var xf_l := Transform3D(Basis.from_euler(Vector3(0.0, yaw_l, 0.62)), Vector3(0.0, 0.0022, side_l * 0.0010))
		_st_add_sculpted_blade(
			st_tl, xf_l,
			0.0185, 0.0094, 0.0030, 0.0026, 0.0015,
			0.0013, 0.0, 0.0,
			Color(0.46, 0.74, 0.18), Color(0.24, 0.60, 0.12), Color(0.16, 0.48, 0.09),
			3, 3
		)
	st_tl.generate_normals()
	_sprout_true_lettuce_mesh = st_tl.commit()

	# 6B. Stage C True Leaves — Red Robin Dwarf Tomato (distinctly serrated/feathery compound juvenile leaflets, 40 tris)
	var st_tt := SurfaceTool.new()
	st_tt.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side_t in [-1.0, 1.0]:
		var yaw_t := (PI * 0.5) if side_t > 0.0 else (-PI * 0.5)
		var base_b := Basis.from_euler(Vector3(0.0, yaw_t, 0.36))
		# Terminal serrated leaflet
		var xf_term := Transform3D(base_b, Vector3(0.0, 0.0016, side_t * 0.0022))
		_st_add_sculpted_blade(
			st_tt, xf_term,
			0.0195, 0.0056, 0.0016, 0.0024, 0.0012,
			0.0006, 0.36, 0.0,
			Color(0.28, 0.54, 0.14), Color(0.16, 0.44, 0.10), Color(0.10, 0.34, 0.08),
			3, 2
		)
		# Pair of feathery serrated lateral leaflets angling off the petiole
		for lat in [-1.0, 1.0]:
			var xf_lat := Transform3D(
				Basis.from_euler(Vector3(0.0, yaw_t + lat * 0.88, 0.42)),
				Vector3(lat * 0.0020, 0.0022, side_t * 0.0055)
			)
			_st_add_sculpted_blade(
				st_tt, xf_lat,
				0.0108, 0.0036, 0.0010, 0.0014, 0.0007,
				0.0004, 0.32, 0.0,
				Color(0.26, 0.52, 0.13), Color(0.15, 0.42, 0.09), Color(0.09, 0.32, 0.07),
				2, 1
			)
	st_tt.generate_normals()
	_sprout_true_tomato_mesh = st_tt.commit()

	# 6C. Norland Potato — Sturdy Purple-Blushed Emergent Eye Shoot (~44 tris) + Compound Dark-Green Leaflets (~48 tris)
	var st_ps := SurfaceTool.new()
	st_ps.begin(Mesh.PRIMITIVE_TRIANGLES)
	var p_pts: Array[Vector3] = [
		Vector3(0.0, 0.0000, 0.0),
		Vector3(0.0007, 0.0052, -0.0004),
		Vector3(0.0011, 0.0110, -0.0002),
		Vector3(0.0005, 0.0175, 0.0002),
		Vector3(0.0000, 0.0220, 0.0000),
	]
	var p_rad: Array[float] = [0.0030, 0.0026, 0.0022, 0.0019, 0.0015]
	var p_col: Array[Color] = [
		Color(0.32, 0.13, 0.26), # Deep aubergine/rose-purple tuber eye base
		Color(0.30, 0.15, 0.28),
		Color(0.26, 0.22, 0.26),
		Color(0.22, 0.34, 0.18),
		Color(0.18, 0.42, 0.14),
	]
	_st_add_curved_tube_colored(st_ps, p_pts, p_rad, p_col, 5, true)
	st_ps.generate_normals()
	_sprout_potato_shoot_mesh = st_ps.commit()

	var st_tp := SurfaceTool.new()
	st_tp.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Compound crown: 1 prominent terminal ovate leaflet + 2 paired lateral ovate leaflets + 1 opposite young leaflet
	var p_leaf_specs := [
		[0.0, 0.24, 0.0205, 0.0086, Vector3(0.0, 0.0014, 0.0)],
		[2.05, 0.30, 0.0165, 0.0072, Vector3(-0.0010, 0.0006, 0.0012)],
		[-2.05, 0.30, 0.0165, 0.0072, Vector3(-0.0010, 0.0006, -0.0012)],
		[PI, 0.38, 0.0135, 0.0058, Vector3(-0.0014, -0.0004, 0.0)],
	]
	for ls in p_leaf_specs:
		var xf_p := Transform3D(Basis.from_euler(Vector3(0.0, float(ls[0]), float(ls[1]))), ls[4] as Vector3)
		_st_add_sculpted_blade(
			st_tp, xf_p,
			float(ls[2]), float(ls[3]), 0.0020, 0.0040, 0.0016,
			0.0005, 0.0, 0.0,
			Color(0.26, 0.48, 0.15), Color(0.14, 0.38, 0.11), Color(0.09, 0.28, 0.08),
			3, 3
		)
	st_tp.generate_normals()
	_sprout_true_potato_mesh = st_tp.commit()


func build_hero_sprout_rig(parent: Node3D) -> Dictionary:
	## Instantiates one lightweight procedural Hero-Pass Botanical Sprout rig (<= 142 active tris,
	## zero extra shadow lights, zero per-frame mesh rebuilds) supporting Stage A (hook + seed coat),
	## Stage B (cupped backlit cotyledons + plumule bud), and Stage C (species-distinct true leaves).
	_ensure_hero_sprout_meshes()
	var root := Node3D.new()
	root.name = "HeroSprout"
	parent.add_child(root)

	# Stage A: Curved pale-chartreuse hypocotyl hook + split brown seed-coat (testa)
	var hook_mi := MeshInstance3D.new()
	hook_mi.mesh = _sprout_hook_mesh
	hook_mi.material_override = _sprout_mats["hook"]
	hook_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(hook_mi)

	var testa_mi := MeshInstance3D.new()
	testa_mi.mesh = _sprout_testa_mesh
	testa_mi.material_override = _sprout_mats["testa"]
	testa_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	testa_mi.position = Vector3(0.0060, 0.0082, 0.0)
	testa_mi.rotation = Vector3(0.0, 0.0, -1.25)
	hook_mi.add_child(testa_mi)

	# Stage B & C: Upright stem + twin hinged cotyledons + apical plumule + species true leaves
	var stem_mi := MeshInstance3D.new()
	stem_mi.mesh = _sprout_stem_mesh
	stem_mi.material_override = _sprout_mats["stem_lettuce"]
	stem_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(stem_mi)

	var crown := Node3D.new()
	crown.name = "Crown"
	crown.position = Vector3(0.0, 0.0168, 0.0)
	root.add_child(crown)

	var coty_l := MeshInstance3D.new()
	coty_l.mesh = _sprout_coty_lettuce_mesh
	coty_l.material_override = _sprout_mats["coty_lettuce"]
	coty_l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	crown.add_child(coty_l)

	var coty_r := MeshInstance3D.new()
	coty_r.mesh = _sprout_coty_lettuce_mesh
	coty_r.material_override = _sprout_mats["coty_lettuce"]
	coty_r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	coty_r.rotation.y = PI
	crown.add_child(coty_r)

	var plumule_mi := MeshInstance3D.new()
	plumule_mi.mesh = _sprout_plumule_mesh
	plumule_mi.material_override = _sprout_mats["plumule"]
	plumule_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plumule_mi.position = Vector3(0.0, 0.0004, 0.0)
	crown.add_child(plumule_mi)

	var true_mi := MeshInstance3D.new()
	true_mi.mesh = _sprout_true_lettuce_mesh
	true_mi.material_override = _sprout_mats["true_lettuce"]
	true_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	true_mi.position = Vector3(0.0, 0.0008, 0.0)
	crown.add_child(true_mi)

	root.visible = false
	return {
		"root": root,
		"hook_mi": hook_mi,
		"testa_mi": testa_mi,
		"stem_mi": stem_mi,
		"crown": crown,
		"coty_l": coty_l,
		"coty_r": coty_r,
		"plumule_mi": plumule_mi,
		"true_mi": true_mi,
		"last_crop": "",
	}


func update_hero_sprout_rig(rig: Dictionary, slot_data: Dictionary) -> void:
	## Smoothly updates a Hero-Pass Botanical Sprout rig from HydroSim slot/plant data.
	if rig.is_empty():
		return
	var root: Node3D = rig["root"]
	var st := String(slot_data.get("state", "empty"))
	var gp := float(slot_data.get("germ_progress", -1.0))
	if gp < 0.0:
		gp = 1.0 if st == "rooted" else (0.48 if st == "sprouting" else 0.0)
	if st == "empty" or gp < 0.04:
		root.visible = false
		return

	root.visible = true
	var crop_key := String(slot_data.get("crop_key", "lettuce")).to_lower()
	if crop_key == "":
		crop_key = "lettuce"

	var hook_mi: MeshInstance3D = rig["hook_mi"]
	var testa_mi: MeshInstance3D = rig["testa_mi"]
	var stem_mi: MeshInstance3D = rig["stem_mi"]
	var crown: Node3D = rig["crown"]
	var coty_l: MeshInstance3D = rig["coty_l"]
	var coty_r: MeshInstance3D = rig["coty_r"]
	var plumule_mi: MeshInstance3D = rig["plumule_mi"]
	var true_mi: MeshInstance3D = rig["true_mi"]

	# Swap species meshes & materials only when crop_key changes
	if String(rig.get("last_crop", "")) != crop_key:
		rig["last_crop"] = crop_key
		match crop_key:
			"tomato":
				stem_mi.mesh = _sprout_stem_mesh
				stem_mi.material_override = _sprout_mats["stem_tomato"]
				coty_l.mesh = _sprout_coty_tomato_mesh
				coty_r.mesh = _sprout_coty_tomato_mesh
				coty_l.material_override = _sprout_mats["coty_tomato"]
				coty_r.material_override = _sprout_mats["coty_tomato"]
				true_mi.mesh = _sprout_true_tomato_mesh
				true_mi.material_override = _sprout_mats["true_tomato"]
			"potato":
				stem_mi.mesh = _sprout_potato_shoot_mesh
				stem_mi.material_override = _sprout_mats["stem_potato"]
				true_mi.mesh = _sprout_true_potato_mesh
				true_mi.material_override = _sprout_mats["true_potato"]
			_:
				stem_mi.mesh = _sprout_stem_mesh
				stem_mi.material_override = _sprout_mats["stem_lettuce"]
				coty_l.mesh = _sprout_coty_lettuce_mesh
				coty_r.mesh = _sprout_coty_lettuce_mesh
				coty_l.material_override = _sprout_mats["coty_lettuce"]
				coty_r.material_override = _sprout_mats["coty_lettuce"]
				true_mi.mesh = _sprout_true_lettuce_mesh
				true_mi.material_override = _sprout_mats["true_lettuce"]

	# Apply deterministic per-slot orientation & organic variance from HydroSim
	var h_scale := clampf(float(slot_data.get("height_scale", 1.0)), 0.78, 1.25)
	var yaw_rad := float(slot_data.get("yaw_rad", 0.0))
	var tilt_deg := clampf(float(slot_data.get("tilt_deg", 4.0)), 0.0, 12.0)
	var leaf_spread := clampf(float(slot_data.get("leaf_spread", 1.0)), 0.78, 1.25)
	var vseed := int(slot_data.get("visual_seed", 0))
	var az := (float(vseed & 0x3FF) / 1024.0) * TAU
	var tilt_r := deg_to_rad(tilt_deg)
	root.rotation = Vector3(cos(az) * tilt_r, yaw_rad, sin(az) * tilt_r)
	root.scale = Vector3(leaf_spread, h_scale, leaf_spread)

	# Norland Potato: sturdy purple-blushed emergent eye shoot -> dark-green compound leaflets (no epigeal seed coat!)
	if crop_key == "potato":
		hook_mi.visible = false
		coty_l.visible = false
		coty_r.visible = false
		stem_mi.visible = true
		var shoot_t := clampf((gp - 0.04) / 0.56, 0.15, 1.12)
		stem_mi.scale = Vector3(0.85 + shoot_t * 0.22, shoot_t, 0.85 + shoot_t * 0.22)
		crown.position.y = 0.0225 * shoot_t
		plumule_mi.visible = gp < 0.42
		plumule_mi.scale = Vector3.ONE * clampf(shoot_t * 1.15, 0.4, 1.1)
		var leaf_t := clampf((gp - 0.30) / 0.68, 0.0, 1.14)
		true_mi.visible = leaf_t > 0.02
		true_mi.scale = Vector3(leaf_t, leaf_t * 0.92, leaf_t)
		return

	# Dicots (Lettuce & Tomato): Stage A (Cracking Hook + Testa) -> Stage B (Cupped Cotyledons + Plumule) -> Stage C (True Leaves)
	var in_stage_a := gp < 0.34
	hook_mi.visible = in_stage_a
	if in_stage_a:
		var a_t := clampf((gp - 0.04) / 0.30, 0.0, 1.0)
		var h_sc := lerpf(0.45, 1.08, a_t)
		hook_mi.scale = Vector3(h_sc, h_sc, h_sc)
		# Split brown seed-coat clings on tip of emerging hook, tilting as it prepares to shed
		testa_mi.visible = gp < 0.32
		testa_mi.position = Vector3(0.0060, 0.0082, 0.0)
		testa_mi.rotation = Vector3(0.0, 0.0, lerpf(-1.35, -0.55, a_t))
		testa_mi.scale = Vector3.ONE * lerpf(1.05, 0.94, a_t)

		# Tiny emerging green cotyledon tips peeking out from inside the split seed coat late in Stage A
		var peek := clampf((gp - 0.18) / 0.16, 0.0, 1.0)
		stem_mi.visible = false
		coty_l.visible = peek > 0.05
		coty_r.visible = peek > 0.05
		plumule_mi.visible = false
		true_mi.visible = false
		if peek > 0.05:
			crown.position = Vector3(0.0050 * h_sc, 0.0095 * h_sc, 0.0)
			var c_sc := lerpf(0.24, 0.48, peek)
			coty_l.scale = Vector3.ONE * c_sc
			coty_r.scale = Vector3.ONE * c_sc
			coty_l.rotation = Vector3(0.0, 0.0, deg_to_rad(lerpf(72.0, 56.0, peek)))
			coty_r.rotation = Vector3(0.0, PI, deg_to_rad(lerpf(72.0, 56.0, peek)))
		return

	# Stage B & C (gp >= 0.34): Upright stem, smoothly unfurling cupped cotyledons, luminous plumule, species true leaves!
	stem_mi.visible = true
	coty_l.visible = true
	coty_r.visible = true
	var b_t := clampf((gp - 0.34) / 0.34, 0.0, 1.0) # 0..1 across Stage B
	var stem_h := lerpf(0.62, 1.08, b_t) + clampf((gp - 0.68) * 0.22, 0.0, 0.16)
	stem_mi.scale = Vector3(lerpf(0.88, 1.04, b_t), stem_h, lerpf(0.88, 1.04, b_t))
	crown.position = Vector3(0.0, 0.0168 * stem_h, 0.0)

	# Cotyledons unfurl smoothly from folded upright (54 deg) to natural open cup (~10-20 deg)
	var open_deg := lerpf(54.0, lerpf(18.0, 10.0, clampf((leaf_spread - 0.86) / 0.30, 0.0, 1.0)), _smoothstep01(b_t))
	var coty_sc := lerpf(0.54, 1.06, _smoothstep01(b_t))
	coty_l.rotation = Vector3(0.0, 0.0, deg_to_rad(open_deg))
	coty_r.rotation = Vector3(0.0, PI, deg_to_rad(open_deg))
	coty_l.scale = Vector3(coty_sc, coty_sc, coty_sc)
	coty_r.scale = Vector3(coty_sc, coty_sc, coty_sc)

	# Bright-lime apical plumule bud swells in Stage B, then gives way to true leaves in Stage C
	plumule_mi.visible = true
	var plum_sc := lerpf(0.55, 1.25, b_t) * (1.0 - clampf((gp - 0.72) * 1.4, 0.0, 0.55))
	plumule_mi.scale = Vector3.ONE * maxf(0.40, plum_sc)

	# Stage C: Species-distinct early true leaves unfurl between cotyledons (gp >= 0.56)
	var c_t := clampf((gp - 0.56) / 0.44, 0.0, 1.18)
	true_mi.visible = c_t > 0.03
	if true_mi.visible:
		var tc := _smoothstep01(minf(c_t, 1.0)) * (1.0 + maxf(0.0, c_t - 1.0) * 0.55)
		true_mi.scale = Vector3(tc, tc * 0.96, tc)


static func update_bath_slot_plug_material(slot_vis: Dictionary, slot_data: Dictionary) -> void:
	## Swaps a Mini-DWC germination tray cell's plug cylinder between olive-tan Earth rockwool
	## and dark felted Martian Basalt Wool (isru_basalt_fiber_wool PBR maps).
	var pmi: MeshInstance3D = slot_vis.get("plug_mesh", null) as MeshInstance3D
	if pmi == null:
		return
	var is_basalt := String(slot_data.get("plug_material", "earth")) == "basalt"
	var target_mat: Material = slot_vis.get("basalt_plug_mat", get_basalt_wool_plug_material()) if is_basalt else slot_vis.get("earth_plug_mat", null)
	if target_mat != null:
		pmi.material_override = target_mat


