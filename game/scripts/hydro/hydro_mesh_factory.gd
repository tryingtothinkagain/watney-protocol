extends RefCounted
## Procedural PBR materials and sculpted/cylindrical 3D hardware builders for Modular Hydroponics.
## Avoids flat untextured rectangular prisms; uses pooled procedural textures and cached meshes for high FPS.

const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")

var _tex_sets: Dictionary = {}
var _mats: Dictionary = {}
var _leaf_mesh: ArrayMesh = null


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
			m.roughness = 0.52
			m.normal_scale = 0.35
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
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

func add_cyl(parent: Node3D, r_top: float, r_bot: float, h: float, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO, segs: int = 16) -> MeshInstance3D:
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


func add_capsule(parent: Node3D, r: float, h: float, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CapsuleMesh.new()
	cm.radius = r
	cm.height = maxf(h, r * 2.02)
	cm.radial_segments = 16
	cm.rings = 6
	mi.mesh = cm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	return mi


func add_extrusion(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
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
	var cm := CylinderMesh.new()
	cm.top_radius = radius
	cm.bottom_radius = radius
	cm.height = length
	cm.radial_segments = 10
	mi.mesh = cm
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


func add_curved_hose(parent: Node3D, pts: Array[Vector3], radius: float, mat: Material) -> void:
	for i in range(pts.size() - 1):
		add_tube_segment(parent, pts[i], pts[i + 1], radius, mat)
		if i > 0:
			var j := MeshInstance3D.new()
			var sm := SphereMesh.new()
			sm.radius = radius * 1.05
			sm.height = radius * 2.1
			sm.radial_segments = 8
			sm.rings = 5
			j.mesh = sm
			j.material_override = mat
			j.position = pts[i]
			parent.add_child(j)


func add_3d_label(parent: Node3D, text: String, pos: Vector3, pixel_size: float = 0.0028, rot_deg: Vector3 = Vector3.ZERO, color: Color = Color(0.95, 0.96, 0.92)) -> Label3D:
	var lb := Label3D.new()
	lb.text = text
	lb.pixel_size = pixel_size
	lb.font_size = 32
	lb.modulate = color
	lb.outline_size = 6
	lb.outline_modulate = Color(0.06, 0.08, 0.10)
	lb.position = pos
	lb.rotation_degrees = rot_deg
	parent.add_child(lb)
	return lb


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


# ==============================================================================
# 1. BASEMENT UTILITY WATER OUTLET STATION
# ==============================================================================

func build_utility_water_station(parent: Node3D, prompt_cb: Callable, interact_cb: Callable) -> Node3D:
	var root := Node3D.new()
	root.name = "UtilityWaterStation"
	parent.add_child(root)

	var steel := pbr_mat("brushed_steel", Color(0.76, 0.79, 0.82))
	var dark_steel := pbr_mat("brushed_steel", Color(0.32, 0.35, 0.38))
	var copper := pbr_mat("brushed_steel", Color(0.78, 0.45, 0.28))
	var brass := pbr_mat("brushed_steel", Color(0.84, 0.68, 0.32))
	var red_valve := pbr_mat("hdpe", Color(0.78, 0.16, 0.14))
	var hdpe_carboy := pbr_mat("hdpe", Color(0.92, 0.94, 0.96), 0.72)
	var water_mat := glass_mat(Color(0.26, 0.66, 0.92), 0.58)
	var rubber := pbr_mat("rubber", Color(0.16, 0.17, 0.19))

	# Wall-mounted brushed stainless manifold plate (z=0 is against north wall, faces -Z into room)
	add_extrusion(root, Vector3(0.88, 1.24, 0.03), Vector3(0.0, 1.18, -0.02), steel)
	# Corner mounting bolts
	for sx in [-0.38, 0.38]:
		for sy in [0.62, 1.74]:
			add_cyl(root, 0.014, 0.014, 0.025, Vector3(sx, sy, -0.042), dark_steel, Vector3(90, 0, 0), 6)

	# Dual vertical insulated supply risers from ceiling
	add_cyl(root, 0.022, 0.022, 1.40, Vector3(-0.22, 1.82, -0.075), copper)
	add_cyl(root, 0.018, 0.018, 1.40, Vector3(0.22, 1.82, -0.075), steel)
	# Cross-manifold pipe & inline particulate filter canister
	add_cyl(root, 0.020, 0.020, 0.48, Vector3(0.0, 1.38, -0.08), copper, Vector3(0, 0, 90))
	add_cyl(root, 0.055, 0.055, 0.24, Vector3(-0.22, 1.18, -0.095), pbr_mat("hdpe", Color(0.22, 0.42, 0.64)))
	add_cyl(root, 0.060, 0.060, 0.035, Vector3(-0.22, 1.31, -0.095), dark_steel)

	# Analog pressure gauge dial with bezel, face, and indicator needle
	add_cyl(root, 0.052, 0.052, 0.032, Vector3(0.22, 1.48, -0.095), brass, Vector3(90, 0, 0), 20)
	add_cyl(root, 0.044, 0.044, 0.006, Vector3(0.22, 1.48, -0.112), pbr_mat("hdpe", Color(0.95, 0.94, 0.90)), Vector3(90, 0, 0), 20)
	add_extrusion(root, Vector3(0.004, 0.034, 0.003), Vector3(0.228, 1.490, -0.116), red_valve, Vector3(0, 0, -28))
	add_cyl(root, 0.007, 0.007, 0.008, Vector3(0.22, 1.48, -0.116), dark_steel, Vector3(90, 0, 0), 10)
	add_cyl(root, 0.046, 0.046, 0.004, Vector3(0.22, 1.48, -0.118), glass_mat(Color(0.88, 0.96, 1.0), 0.24), Vector3(90, 0, 0), 18)

	# Digital inline flow totalizer display mounted on manifold plate
	add_extrusion(root, Vector3(0.24, 0.11, 0.036), Vector3(0.0, 1.48, -0.052), dark_steel)
	add_extrusion(root, Vector3(0.20, 0.078, 0.006), Vector3(0.0, 1.48, -0.072), emissive_mat(Color(0.08, 0.26, 0.34), 0.75))
	var tot_lbl := add_3d_label(root, "0.0 L DRAWN\nCARBOY 0.0/10L", Vector3(0.0, 1.48, -0.078), 0.0014, Vector3(0, 180, 0), Color(0.55, 0.98, 0.88))
	tot_lbl.name = "TotalizerLabel"

	# Quarter-turn red ball valve + gooseneck dispensing spout
	add_cyl(root, 0.026, 0.026, 0.08, Vector3(0.0, 1.24, -0.11), brass, Vector3(90, 0, 0), 14)
	add_capsule(root, 0.013, 0.14, Vector3(0.075, 1.24, -0.135), red_valve, Vector3(0, 0, 90))
	add_curved_hose(root, [
		Vector3(0.0, 1.24, -0.13),
		Vector3(0.0, 1.24, -0.26),
		Vector3(0.0, 1.16, -0.32),
		Vector3(0.0, 1.04, -0.32),
	], 0.014, steel)

	# Stainless drip basin stand with cylindrical legs + grated fill deck
	for lx in [-0.34, 0.34]:
		for lz in [-0.08, -0.48]:
			add_cyl(root, 0.018, 0.018, 0.56, Vector3(lx, 0.28, lz), dark_steel)
			add_cyl(root, 0.028, 0.030, 0.025, Vector3(lx, 0.012, lz), rubber)
	add_extrusion(root, Vector3(0.76, 0.05, 0.48), Vector3(0.0, 0.57, -0.28), steel)
	# Drain P-trap pipe under basin
	add_cyl(root, 0.024, 0.024, 0.54, Vector3(0.0, 0.28, -0.26), dark_steel)

	# Resting 10 L graduated carboy on fill grate (visual anchor with graduation bands & cap)
	add_cyl(root, 0.115, 0.118, 0.34, Vector3(0.0, 0.77, -0.31), hdpe_carboy, Vector3.ZERO, 20)
	add_cyl(root, 0.034, 0.080, 0.06, Vector3(0.0, 0.97, -0.31), hdpe_carboy, Vector3.ZERO, 16)
	add_cyl(root, 0.036, 0.036, 0.026, Vector3(0.0, 1.01, -0.31), pbr_mat("hdpe", Color(0.18, 0.48, 0.68)), Vector3.ZERO, 14)
	add_cyl(root, 0.104, 0.104, 0.18, Vector3(0.0, 0.70, -0.31), water_mat, Vector3.ZERO, 18)
	for gy in [0.66, 0.74, 0.82, 0.90]:
		add_cyl(root, 0.118, 0.118, 0.005, Vector3(0.0, gy, -0.31), dark_steel, Vector3.ZERO, 20)

	add_3d_label(root, "POTABLE / LAB WATER OUTLET\nRECLAIMED LOOP · 23°C", Vector3(0.0, 1.66, -0.05), 0.0025, Vector3(0, 180, 0), Color(0.65, 0.88, 1.0))

	# Interactive collider (solid + raycast)
	var inter := HydroInteractableScript.new()
	inter.setup("water_tap", "utility_tap", prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(0.86, 1.75, 0.56)
	cs.shape = bs
	cs.position = Vector3(0.0, 0.88, -0.28)
	inter.add_child(cs)
	root.add_child(inter)
	return root


# ==============================================================================
# 2. AGRONOMIST PREP BENCH + 3 NUTRIENT JUGS + SEED TRAY + METER + TABLET
# ==============================================================================

func build_prep_bench(parent: Node3D, prompt_cb: Callable, interact_cb: Callable) -> Node3D:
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
	# Cross-rails + lower shelf + brushed stainless top with backsplash
	add_extrusion(root, Vector3(bench_w, 0.035, bench_d), Vector3(0.0, bench_h, 0.0), steel)
	add_extrusion(root, Vector3(bench_w, 0.12, 0.024), Vector3(0.0, bench_h + 0.075, -bench_d * 0.5 + 0.012), steel)
	add_extrusion(root, Vector3(bench_w - 0.08, 0.024, bench_d - 0.08), Vector3(0.0, 0.24, 0.0), frame)
	add_3d_label(root, "AGRONOMY PREP BENCH  ·  100× ½-HOAGLAND · CALIBRATION & LOGS", Vector3(0.0, bench_h + 0.084, -bench_d * 0.5 + 0.030), 0.0017, Vector3.ZERO, Color(0.84, 0.95, 1.0))

	var top_y := bench_h + 0.018
	var shelf_y := 0.252
	var dark_hdpe := pbr_mat("hdpe", Color(0.16, 0.18, 0.21))
	var alu := pbr_mat("anodized_alu", Color(0.72, 0.76, 0.80))

	# 1. Graduated 100 mL Borosilicate Measuring Cylinder + 50 mL Dosing Syringe (far left)
	var cyl_pos := Vector3(-0.80, top_y, 0.14)
	add_cyl(root, 0.034, 0.040, 0.014, cyl_pos + Vector3(0.0, 0.007, 0.0), pbr_mat("hdpe", Color(0.20, 0.46, 0.62)), Vector3.ZERO, 6)
	add_cyl(root, 0.020, 0.020, 0.22, cyl_pos + Vector3(0.0, 0.124, 0.0), glass_mat(Color(0.86, 0.95, 1.0), 0.30), Vector3.ZERO, 16)
	add_cyl(root, 0.017, 0.017, 0.11, cyl_pos + Vector3(0.0, 0.070, 0.0), glass_mat(Color(0.22, 0.72, 0.82), 0.56), Vector3.ZERO, 14)
	for tick_i in range(4):
		add_cyl(root, 0.021, 0.021, 0.003, cyl_pos + Vector3(0.0, 0.055 + float(tick_i) * 0.042, 0.0), pbr_mat("hdpe", Color(0.92, 0.94, 0.96)), Vector3.ZERO, 16)
	# 50 mL laboratory dosing syringe resting beside cylinder
	var syr_pos := Vector3(-0.79, top_y + 0.015, -0.10)
	add_cyl(root, 0.014, 0.014, 0.12, syr_pos, glass_mat(Color(0.90, 0.96, 1.0), 0.36), Vector3(90, 12, 0), 12)
	add_cyl(root, 0.005, 0.005, 0.075, syr_pos + Vector3(0.010, 0.0, -0.075), pbr_mat("hdpe", Color(0.22, 0.60, 0.74)), Vector3(90, 12, 0), 10)
	add_cyl(root, 0.020, 0.020, 0.006, syr_pos + Vector3(0.016, 0.0, -0.112), pbr_mat("hdpe", Color(0.22, 0.60, 0.74)), Vector3(90, 12, 0), 12)

	# 2. 3 Sculpted 4 L HDPE Nutrient Jugs (Part A teal, Part B amber, pH Down hazard red-orange)
	_build_nutrient_jug(root, Vector3(-0.58, top_y, -0.12), Color(0.18, 0.56, 0.72), Color(0.12, 0.40, 0.56), "PART A\nCa/NO3/Fe")
	_build_nutrient_jug(root, Vector3(-0.32, top_y, -0.12), Color(0.82, 0.58, 0.18), Color(0.60, 0.38, 0.10), "PART B\nP/K/Mg/S")
	_build_nutrient_jug(root, Vector3(-0.06, top_y, -0.12), Color(0.84, 0.26, 0.16), Color(0.65, 0.14, 0.10), "pH DOWN\n0.4M HNO3")

	# 3. Agronomist Clipboard, Checklist Sheet & Lab Marker Pen (front-left)
	var clip_pos := Vector3(-0.44, top_y + 0.005, 0.17)
	add_extrusion(root, Vector3(0.21, 0.006, 0.26), clip_pos, pbr_mat("anodized_alu", Color(0.30, 0.34, 0.39)), Vector3(0, 7, 0))
	add_extrusion(root, Vector3(0.18, 0.004, 0.22), clip_pos + Vector3(0.0, 0.004, 0.010), pbr_mat("hdpe", Color(0.95, 0.93, 0.87)), Vector3(0, 7, 0))
	add_extrusion(root, Vector3(0.08, 0.014, 0.026), clip_pos + Vector3(-0.012, 0.010, -0.108), steel, Vector3(0, 7, 0))
	add_3d_label(root, "U-101 CHECKLIST\n[ ] EC 1.2 dS/m\n[ ] pH 5.80", clip_pos + Vector3(0.0, 0.009, 0.015), 0.0012, Vector3(-90, 7, 0), Color(0.14, 0.18, 0.24))
	# Lab marker pen beside clipboard
	add_cyl(root, 0.006, 0.006, 0.135, Vector3(-0.31, top_y + 0.007, 0.18), pbr_mat("hdpe", Color(0.16, 0.44, 0.68)), Vector3(90, -18, 0), 10)

	# 4. Precision Digital Harvest Lab Scale (front-center-left)
	var sc_pos := Vector3(-0.13, top_y, 0.16)
	add_extrusion(root, Vector3(0.18, 0.032, 0.20), sc_pos + Vector3(0.0, 0.016, 0.0), dark_hdpe)
	add_cyl(root, 0.068, 0.070, 0.010, sc_pos + Vector3(0.0, 0.038, -0.018), steel, Vector3.ZERO, 20)
	add_extrusion(root, Vector3(0.095, 0.008, 0.030), sc_pos + Vector3(0.0, 0.030, 0.072), emissive_mat(Color(0.92, 0.64, 0.18), 0.7), Vector3(-24, 0, 0))
	add_3d_label(root, "0.0 g", sc_pos + Vector3(0.0, 0.036, 0.078), 0.0012, Vector3(-55, 0, 0), Color(0.12, 0.08, 0.02))

	# 5. Calibration Buffer & Reagent Bottles in Machined Caddy (rear-center)
	var cad_pos := Vector3(0.22, top_y, -0.19)
	add_extrusion(root, Vector3(0.23, 0.024, 0.082), cad_pos + Vector3(0.0, 0.012, 0.0), alu)
	var buf_specs := [
		[-0.075, Color(0.86, 0.26, 0.42), "pH 4.01"],
		[0.0, Color(0.32, 0.76, 0.34), "pH 7.00"],
		[0.075, Color(0.20, 0.68, 0.88), "EC 1413"],
	]
	for bs_item in buf_specs:
		var bx: float = float(bs_item[0])
		var bcol: Color = bs_item[1]
		var blbl: String = String(bs_item[2])
		var bp := cad_pos + Vector3(bx, 0.024, 0.0)
		add_cyl(root, 0.026, 0.027, 0.095, bp + Vector3(0.0, 0.048, 0.0), pbr_mat("hdpe", Color(0.92, 0.90, 0.86)), Vector3.ZERO, 14)
		add_cyl(root, 0.027, 0.027, 0.042, bp + Vector3(0.0, 0.048, 0.0), pbr_mat("hdpe", bcol), Vector3.ZERO, 14)
		add_cyl(root, 0.013, 0.024, 0.022, bp + Vector3(0.0, 0.106, 0.0), pbr_mat("hdpe", Color(0.92, 0.90, 0.86)), Vector3.ZERO, 12)
		add_cyl(root, 0.014, 0.014, 0.018, bp + Vector3(0.0, 0.124, 0.0), pbr_mat("hdpe", bcol), Vector3.ZERO, 12)
		add_3d_label(root, blbl, bp + Vector3(0.0, 0.050, 0.030), 0.0010, Vector3.ZERO, Color.WHITE)

	# 6. Rockwool Seed Plug Propagation Cassette (5x3 cell tray on right half)
	var tray_pos := Vector3(0.28, top_y + 0.018, 0.11)
	add_extrusion(root, Vector3(0.32, 0.036, 0.22), tray_pos, dark_hdpe)
	add_extrusion(root, Vector3(0.34, 0.008, 0.24), tray_pos + Vector3(0.0, 0.018, 0.0), pbr_mat("hdpe", Color(0.24, 0.27, 0.30)))
	var plug_mat := pbr_mat("rubber", Color(0.46, 0.42, 0.34))
	var sprout_mat := pbr_mat("leaf", Color(0.38, 0.74, 0.26))
	for ix in range(5):
		for iz in range(3):
			var px := tray_pos.x - 0.11 + float(ix) * 0.055
			var pz := tray_pos.z - 0.06 + float(iz) * 0.06
			add_cyl(root, 0.022, 0.018, 0.012, Vector3(px, tray_pos.y + 0.020, pz), pbr_mat("rubber", Color(0.12, 0.13, 0.15)), Vector3.ZERO, 10)
			add_cyl(root, 0.017, 0.014, 0.030, Vector3(px, tray_pos.y + 0.017, pz), plug_mat, Vector3.ZERO, 10)
			add_cyl(root, 0.007, 0.002, 0.014, Vector3(px, tray_pos.y + 0.038, pz), sprout_mat, Vector3.ZERO, 8)
	add_3d_label(root, "PLUG TRAY", tray_pos + Vector3(0.0, 0.0, 0.124), 0.0012, Vector3.ZERO, Color(0.78, 0.92, 0.76))

	# 7. Benchtop Digital EC/pH Meter Console + Articulated Probe Arm & Storage Vial (front-right)
	var meter_pos := Vector3(0.64, top_y, 0.14)
	add_extrusion(root, Vector3(0.18, 0.048, 0.15), meter_pos + Vector3(0.0, 0.024, 0.0), pbr_mat("hdpe", Color(0.18, 0.22, 0.27)))
	add_extrusion(root, Vector3(0.16, 0.032, 0.10), meter_pos + Vector3(0.0, 0.052, -0.015), pbr_mat("anodized_alu", Color(0.24, 0.28, 0.33)), Vector3(-28, 0, 0))
	add_extrusion(root, Vector3(0.13, 0.006, 0.072), meter_pos + Vector3(0.0, 0.066, -0.006), emissive_mat(Color(0.14, 0.44, 0.40), 0.85), Vector3(-28, 0, 0))
	var bm_lbl := add_3d_label(root, "STANDBY\nCAL OK", meter_pos + Vector3(0.0, 0.074, 0.004), 0.0012, Vector3(-62, 0, 0), Color(0.70, 1.0, 0.90))
	bm_lbl.name = "BenchMeterLabel"
	for bi in range(3):
		add_cyl(root, 0.009, 0.009, 0.008, meter_pos + Vector3(-0.045 + float(bi) * 0.045, 0.050, 0.052), pbr_mat("hdpe", Color(0.32, 0.68, 0.78) if bi == 0 else Color(0.55, 0.58, 0.62)), Vector3.ZERO, 10)
	# Articulated stainless probe holder arm + combination electrode in KCl vial
	var arm_base := meter_pos + Vector3(0.13, 0.0, 0.01)
	add_cyl(root, 0.026, 0.030, 0.016, arm_base + Vector3(0.0, 0.008, 0.0), frame, Vector3.ZERO, 12)
	add_cyl(root, 0.006, 0.006, 0.20, arm_base + Vector3(0.0, 0.108, 0.0), steel, Vector3.ZERO, 10)
	add_cyl(root, 0.005, 0.005, 0.085, arm_base + Vector3(0.032, 0.175, 0.0), steel, Vector3(0, 0, 90), 10)
	add_cyl(root, 0.007, 0.007, 0.13, arm_base + Vector3(0.065, 0.115, 0.0), pbr_mat("hdpe", Color(0.16, 0.20, 0.24)), Vector3.ZERO, 10)
	add_cyl(root, 0.018, 0.018, 0.075, arm_base + Vector3(0.065, 0.038, 0.0), glass_mat(Color(0.84, 0.94, 1.0), 0.34), Vector3.ZERO, 12)

	# 8. University Sponsor Protocol Tablet on angled stand (rear-right)
	var tab_pos := Vector3(0.68, bench_h + 0.13, -0.15)
	add_cyl(root, 0.055, 0.065, 0.018, Vector3(0.68, bench_h + 0.026, -0.15), frame)
	add_cyl(root, 0.012, 0.012, 0.10, Vector3(0.68, bench_h + 0.075, -0.16), frame, Vector3(15, 0, 0))
	add_extrusion(root, Vector3(0.28, 0.19, 0.014), tab_pos, pbr_mat("hdpe", Color(0.14, 0.16, 0.19)), Vector3(-24, -12, 0))
	add_extrusion(root, Vector3(0.25, 0.16, 0.004), tab_pos + Vector3(0.002, 0.002, 0.008), emissive_mat(Color(0.16, 0.42, 0.56), 0.8), Vector3(-24, -12, 0))
	add_3d_label(root, "SPONSOR PROTOCOLS\n[Click / F]", tab_pos + Vector3(0.0, 0.16, 0.0), 0.0020, Vector3(0, -12, 0), Color(0.68, 0.92, 1.0))

	# 9. Lower Shelf Lab Supplies (spare 10 L carboy, sealed rockwool bin, stacked spare net cups)
	var spare_cb := Vector3(-0.60, shelf_y, 0.0)
	var hdpe_carboy := pbr_mat("hdpe", Color(0.92, 0.94, 0.96), 0.72)
	add_cyl(root, 0.112, 0.115, 0.32, spare_cb + Vector3(0.0, 0.16, 0.0), hdpe_carboy, Vector3.ZERO, 18)
	add_cyl(root, 0.032, 0.078, 0.055, spare_cb + Vector3(0.0, 0.345, 0.0), hdpe_carboy, Vector3.ZERO, 14)
	add_cyl(root, 0.034, 0.034, 0.024, spare_cb + Vector3(0.0, 0.382, 0.0), pbr_mat("hdpe", Color(0.18, 0.46, 0.66)), Vector3.ZERO, 12)
	# Sealed rockwool cube storage bin
	var bin_pos := Vector3(-0.08, shelf_y, 0.0)
	add_extrusion(root, Vector3(0.36, 0.24, 0.28), bin_pos + Vector3(0.0, 0.12, 0.0), pbr_mat("hdpe", Color(0.84, 0.86, 0.88), 0.80))
	add_extrusion(root, Vector3(0.38, 0.026, 0.30), bin_pos + Vector3(0.0, 0.245, 0.0), pbr_mat("hdpe", Color(0.16, 0.44, 0.56)))
	add_3d_label(root, "ROCKWOOL\nPLUG STOCK", bin_pos + Vector3(0.0, 0.13, 0.146), 0.0015, Vector3.ZERO, Color(0.95, 0.96, 0.98))
	# Two nested stacks of spare NFT net cups
	for stack_x in [0.38, 0.50]:
		for ci in range(5):
			add_cyl(root, 0.034, 0.026, 0.026, Vector3(stack_x, shelf_y + 0.015 + float(ci) * 0.020, 0.04), rubber, Vector3.ZERO, 12)

	# Interactive solid collider
	var inter := HydroInteractableScript.new()
	inter.setup("prep_bench", "prep_bench", prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(bench_w, bench_h + 0.35, bench_d)
	cs.shape = bs
	cs.position = Vector3(0.0, (bench_h + 0.35) * 0.5, 0.0)
	inter.add_child(cs)
	root.add_child(inter)
	return root


func _build_nutrient_jug(parent: Node3D, base_pos: Vector3, body_col: Color, cap_col: Color, label_text: String) -> void:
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
	add_3d_label(parent, label_text, base_pos + Vector3(0.0, 0.13, 0.096), 0.0016, Vector3.ZERO, Color.WHITE)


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
	var alu := pbr_mat("anodized_alu", Color(0.74, 0.78, 0.82))
	var joint := pbr_mat("anodized_alu", Color(0.24, 0.27, 0.30))
	var rubber := pbr_mat("rubber", Color(0.15, 0.16, 0.18))
	var post_r := 0.020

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

	# Slotted sump deck plate at y = 0.11
	add_extrusion(root, Vector3(w - 0.08, 0.020, d - 0.08), Vector3(0.0, 0.11, 0.0), pbr_mat("brushed_steel", Color(0.42, 0.45, 0.48)))

	# Top station nameplate placard (front-facing +Z)
	add_extrusion(root, Vector3(0.56, 0.062, 0.014), Vector3(0.0, h - 0.038, d * 0.5 - 0.012), joint)
	add_3d_label(root, String(rack["label"]).to_upper(), Vector3(0.0, h - 0.038, d * 0.5 - 0.002), 0.0017, Vector3.ZERO, Color(0.82, 0.96, 1.0))

	# Side-mounted anodized power distribution bar (PDU) with breaker status LED on rear-right post
	var pdu_pos := Vector3(w * 0.5 - 0.062, 0.46, -d * 0.5 + 0.052)
	add_extrusion(root, Vector3(0.038, 0.34, 0.032), pdu_pos, joint)
	add_cyl(root, 0.007, 0.007, 0.010, pdu_pos + Vector3(0.0, 0.135, 0.018), emissive_mat(Color(0.24, 0.95, 0.48), 1.3), Vector3(90, 0, 0), 10)
	for oi in range(4):
		add_cyl(root, 0.011, 0.011, 0.008, pdu_pos + Vector3(0.0, 0.075 - float(oi) * 0.068, 0.018), rubber, Vector3(90, 0, 0), 10)

	# Solid player collider + rack-frame interactable (for build-mode targeting & rack overview)
	var inter := HydroInteractableScript.new()
	inter.setup("rack", String(rack["id"]), prompt_cb, interact_cb, -1, true)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(w, h, d)
	cs.shape = bs
	cs.position = Vector3(0.0, h * 0.5, 0.0)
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

	var is_sump := float(res["capacity_l"]) >= 25.0
	var tank_h := 0.38 if is_sump else 0.36
	var tank_r := 0.22 if is_sump else 0.125
	var hdpe_tank := pbr_mat("hdpe", Color(0.22, 0.26, 0.30) if is_sump else Color(0.90, 0.90, 0.87))
	var lid_mat := pbr_mat("hdpe", Color(0.14, 0.38, 0.48) if is_sump else Color(0.18, 0.45, 0.62))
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
	add_cyl(root, 0.014, 0.014, sg_h, Vector3(sg_x, tank_h * 0.44, sg_z), glass_mat(Color(0.85, 0.95, 1.0), 0.28), Vector3.ZERO, 12)
	add_cyl(root, 0.017, 0.017, 0.018, Vector3(sg_x, tank_h * 0.44 - sg_h * 0.5, sg_z), brass, Vector3.ZERO, 10)
	add_cyl(root, 0.017, 0.017, 0.018, Vector3(sg_x, tank_h * 0.44 + sg_h * 0.5, sg_z), brass, Vector3.ZERO, 10)
	for ti in range(1, 4):
		var ty := (tank_h * 0.44 - sg_h * 0.5) + sg_h * (float(ti) / 4.0)
		add_cyl(root, 0.016, 0.016, 0.003, Vector3(sg_x, ty, sg_z), steel, Vector3.ZERO, 12)

	# Live scaling water column inside sight glass
	var water_col := MeshInstance3D.new()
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

	# External Mag-Drive Circulation Pump mounted right next to tank (+X side)
	var px := (0.44 if is_sump else 0.22)
	var pump_body_mat := pbr_mat("anodized_alu", Color(0.20, 0.23, 0.28))
	add_cyl(root, 0.056, 0.056, 0.13, Vector3(px, 0.085, 0.0), pump_body_mat, Vector3(0, 0, 90), 16)
	# Cooling fin collar rings around motor body
	for fx in [-0.032, 0.0, 0.032]:
		add_cyl(root, 0.061, 0.061, 0.008, Vector3(px + fx, 0.085, 0.0), steel, Vector3(0, 0, 90), 16)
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

	# Optional 3-Head Peristaltic Auto-Dosing Pump Bank (mounted on a small rail beside/above sump; toggled visible when installed)
	var peri_root := Node3D.new()
	peri_root.name = "PeristalticBank"
	peri_root.position = Vector3(-0.34 if is_sump else -0.22, 0.24, 0.08)
	root.add_child(peri_root)
	add_extrusion(peri_root, Vector3(0.28, 0.11, 0.07), Vector3.ZERO, pbr_mat("anodized_alu", Color(0.26, 0.29, 0.34)))
	add_extrusion(peri_root, Vector3(0.085, 0.024, 0.006), Vector3(-0.075, 0.040, 0.038), emissive_mat(Color(0.12, 0.38, 0.46), 0.75))
	add_3d_label(peri_root, "PERISTALTIC A·B·pH", Vector3(0.0, 0.068, 0.036), 0.0012, Vector3.ZERO, Color(0.75, 0.94, 1.0))
	var rotors: Array[Node3D] = []
	var head_cols := [Color(0.18, 0.68, 0.85), Color(0.92, 0.68, 0.20), Color(0.92, 0.30, 0.20)]
	for hi in range(3):
		var hx := -0.085 + float(hi) * 0.085
		# Translucent cylindrical polycarbonate pump housing
		add_cyl(peri_root, 0.032, 0.032, 0.036, Vector3(hx, 0.0, 0.048), glass_mat(Color(0.86, 0.92, 0.96), 0.42), Vector3(90, 0, 0), 16)
		# Spinning 3-roller rotor hub inside
		var rotor := Node3D.new()
		rotor.position = Vector3(hx, 0.0, 0.048)
		peri_root.add_child(rotor)
		add_cyl(rotor, 0.010, 0.010, 0.030, Vector3.ZERO, steel, Vector3(90, 0, 0), 10)
		for ri in range(3):
			var ang := float(ri) * TAU / 3.0
			add_cyl(rotor, 0.008, 0.008, 0.026, Vector3(cos(ang) * 0.018, sin(ang) * 0.018, 0.0), pbr_mat("hdpe", head_cols[hi]), Vector3(90, 0, 0), 8)
		rotors.append(rotor)
		# Micro silicone dosing tube descending into sump lid
		add_cyl(peri_root, 0.004, 0.004, 0.10, Vector3(hx, -0.065, 0.048), pbr_mat("rubber", head_cols[hi]), Vector3.ZERO, 8)
	var peri_led_mat := emissive_mat(Color(0.22, 0.88, 0.55), 1.4)
	add_cyl(peri_root, 0.008, 0.008, 0.010, Vector3(0.115, 0.042, 0.038), peri_led_mat, Vector3(90, 0, 0), 10)
	peri_root.visible = bool(res["peristaltic_installed"])

	# Status floating readout tag on front face
	var status_lbl := add_3d_label(root, "EMPTY", Vector3(0.0, tank_h + 0.09, sg_z), 0.0020, Vector3.ZERO, Color(0.75, 0.94, 1.0))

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
		"sg_base_y": tank_h * 0.44 - sg_h * 0.5 + 0.01,
		"sg_max_h": sg_h - 0.02,
		"pump_led_mat": pump_led_mat,
		"pump_led": pump_led,
		"peri_root": peri_root,
		"peri_rotors": rotors,
		"peri_led_mat": peri_led_mat,
		"status_lbl": status_lbl,
	}


# ==============================================================================
# 5. NFT GROW CHANNEL + 6 NET-CUP SITES + PROCEDURAL LIVING LETTUCE ROSETTES
# ==============================================================================

func build_channel_visual(parent: Node3D, ch: Dictionary, rack_width: float, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "Ch_" + String(ch["id"])
	parent.add_child(root)

	var len_x := rack_width - 0.14
	var gully_w := 0.14
	var gully_h := 0.072
	var white_pvc := pbr_mat("hdpe", Color(0.92, 0.94, 0.95))
	var cap_mat := pbr_mat("hdpe", Color(0.24, 0.28, 0.32))
	var net_cup := pbr_mat("rubber", Color(0.14, 0.15, 0.17))
	var plug_mat := pbr_mat("rubber", Color(0.45, 0.40, 0.32))
	var hose_mat := pbr_mat("rubber", Color(0.12, 0.13, 0.15))

	# Gently sloped NFT gully (1.5 deg gravity drainage toward -X drain end)
	var slope_node := Node3D.new()
	slope_node.rotation_degrees = Vector3(0.0, 0.0, 1.4)
	root.add_child(slope_node)

	# Rounded-edge food-grade NFT channel shell (twin cylindrical side rails + deck + base)
	add_extrusion(slope_node, Vector3(len_x, gully_h, gully_w - 0.024), Vector3(0.0, 0.0, 0.0), white_pvc)
	for sz in [-gully_w * 0.5 + 0.014, gully_w * 0.5 - 0.014]:
		add_cyl(slope_node, gully_h * 0.5, gully_h * 0.5, len_x, Vector3(0.0, 0.0, sz), white_pvc, Vector3(0, 0, 90), 12)
	# Molded end caps + feed/drain elbows
	add_extrusion(slope_node, Vector3(0.028, gully_h + 0.012, gully_w + 0.012), Vector3(-len_x * 0.5, 0.0, 0.0), cap_mat)
	add_extrusion(slope_node, Vector3(0.028, gully_h + 0.012, gully_w + 0.012), Vector3(len_x * 0.5, 0.0, 0.0), cap_mat)
	# Gravity drain elbow at lower (-X) end & pressurized micro-feed valve + live flow jewel at upper (+X) end
	var brass := pbr_mat("brushed_steel", Color(0.84, 0.68, 0.32))
	add_cyl(slope_node, 0.015, 0.015, 0.10, Vector3(-len_x * 0.5 + 0.03, -0.06, 0.0), cap_mat, Vector3.ZERO, 10)
	add_cyl(slope_node, 0.008, 0.008, 0.09, Vector3(len_x * 0.5 - 0.02, -0.05, 0.0), hose_mat, Vector3.ZERO, 8)
	# Inlet needle valve & glowing NFT film flow indicator jewel on front (+Z) of feed end cap
	add_cyl(slope_node, 0.012, 0.012, 0.026, Vector3(len_x * 0.5, 0.012, gully_w * 0.5 + 0.010), brass, Vector3(90, 0, 0), 10)
	add_capsule(slope_node, 0.005, 0.032, Vector3(len_x * 0.5, 0.028, gully_w * 0.5 + 0.016), pbr_mat("hdpe", Color(0.16, 0.58, 0.84)), Vector3(0, 0, 90))
	var flow_led_mat := emissive_mat(Color(0.68, 0.20, 0.16), 0.7)
	add_cyl(slope_node, 0.009, 0.009, 0.010, Vector3(len_x * 0.5 - 0.045, 0.006, gully_w * 0.5 + 0.008), flow_led_mat, Vector3(90, 0, 0), 10)
	# Crisp readable channel ID placard on front face
	add_3d_label(slope_node, String(ch["label"]).to_upper(), Vector3(0.0, 0.0, gully_w * 0.5 + 0.010), 0.0014, Vector3.ZERO, Color(0.18, 0.24, 0.30))

	# 6 Net-cup planting sites + individual procedural plant holders + click colliders
	var n: int = int(ch["site_count"])
	var plant_nodes: Array[Node3D] = []
	var leaf_mats: Array[StandardMaterial3D] = []
	var span := len_x - 0.22
	for i in range(n):
		var frac := 0.5 if n <= 1 else float(i) / float(n - 1)
		var sx := lerpf(-span * 0.5, span * 0.5, frac)
		var site_pos := Vector3(sx, gully_h * 0.5 + 0.004, 0.0)
		# Black flanged net-cup collar + rockwool plug core
		add_cyl(slope_node, 0.034, 0.028, 0.016, site_pos, net_cup, Vector3.ZERO, 14)
		add_cyl(slope_node, 0.024, 0.022, 0.018, site_pos + Vector3(0.0, 0.002, 0.0), plug_mat, Vector3.ZERO, 12)

		# Live procedural lettuce rosette root (scaled & colored dynamically by HydroLabManager)
		var p_root := Node3D.new()
		p_root.position = site_pos + Vector3(0.0, 0.010, 0.0)
		p_root.visible = false
		slope_node.add_child(p_root)

		var lmat := pbr_mat("leaf", Color(0.28, 0.66, 0.22)).duplicate() as StandardMaterial3D
		_populate_lettuce_rosette(p_root, lmat)
		plant_nodes.append(p_root)
		leaf_mats.append(lmat)

		# Individual site interactable (click any net cup to seed/inspect/harvest!)
		var inter := HydroInteractableScript.new()
		inter.setup("site", String(ch["id"]), prompt_cb, interact_cb, i, false)
		var cs := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = 0.095
		cyl.height = 0.24
		cs.shape = cyl
		cs.position = site_pos + Vector3(0.0, 0.10, 0.0)
		inter.add_child(cs)
		slope_node.add_child(inter)

	return {
		"root": root,
		"plant_nodes": plant_nodes,
		"leaf_mats": leaf_mats,
		"flow_led_mat": flow_led_mat,
	}


func _populate_lettuce_rosette(p_root: Node3D, lmat: StandardMaterial3D) -> void:
	var lm := _ensure_leaf_mesh()
	# 3 nested whorls (outer 6 broad leaves, middle 5 cupped leaves, inner 4 heart leaves)
	var whorls := [
		{"count": 6, "pitch": 22.0, "scale": 1.00, "y": 0.005, "phase": 0.0},
		{"count": 5, "pitch": 46.0, "scale": 0.76, "y": 0.015, "phase": 0.55},
		{"count": 4, "pitch": 68.0, "scale": 0.52, "y": 0.024, "phase": 1.15},
	]
	for w in whorls:
		var cnt: int = int(w["count"])
		for i in range(cnt):
			var mi := MeshInstance3D.new()
			mi.mesh = lm
			mi.material_override = lmat
			var yaw := (float(i) / float(cnt)) * TAU + float(w["phase"])
			mi.position = Vector3(0.0, float(w["y"]), 0.0)
			mi.rotation = Vector3(-deg_to_rad(float(w["pitch"])), yaw, 0.0)
			var sc: float = float(w["scale"])
			mi.scale = Vector3(sc, sc, sc)
			mi.set_meta("base_pitch", float(w["pitch"]))
			p_root.add_child(mi)


func update_plant_visual(p_root: Node3D, lmat: StandardMaterial3D, plant: Dictionary) -> void:
	if plant.is_empty():
		p_root.visible = false
		return
	p_root.visible = true
	var fresh_g := (float(plant["dry_kg"]) + float(plant["tissue_water_kg"])) * 1000.0
	var alive := bool(plant["alive"])
	var chlor := float(plant["chlorosis"])
	var tipburn := float(plant["tipburn"])
	var wilt := float(plant["wilt"])
	var damage := float(plant["damage"])

	# Nonlinear rosette radius scaling from tiny 0.9g cotyledon plug -> lush 180g butterhead head (~0.24m dia)
	var s := clampf(0.16 + pow(maxf(fresh_g, 0.5) / 150.0, 0.36) * 0.98, 0.16, 1.30)
	p_root.scale = Vector3(s, s * (1.0 - wilt * 0.35), s)

	# Color phenotype: lush emerald -> chlorotic yellow -> necrotic/tipburn bronze-brown
	var col := Color(0.26, 0.64, 0.20)
	col = col.lerp(Color(0.76, 0.74, 0.22), clampf(chlor * 0.95, 0.0, 1.0))
	col = col.lerp(Color(0.56, 0.36, 0.18), clampf(tipburn * 0.65 + damage * 0.85, 0.0, 1.0))
	if not alive:
		col = Color(0.36, 0.28, 0.16)
	lmat.albedo_color = col

	# Droop leaves visibly when NFT pump stops and wilt climbs
	for child in p_root.get_children():
		if child is MeshInstance3D and child.has_meta("base_pitch"):
			var bp: float = float(child.get_meta("base_pitch"))
			var droop_pitch := bp - wilt * 38.0
			child.rotation.x = -deg_to_rad(droop_pitch)


# ==============================================================================
# 6. HEIGHT-ADJUSTABLE LED GROW-LIGHT BAR + DYNAMIC SUSPENSION CABLES
# ==============================================================================

func build_led_bar_visual(parent: Node3D, led: Dictionary, rack_width: float, gantry_y: float, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "LED_" + String(led["id"])
	parent.add_child(root)

	var bar_len := rack_width - 0.16
	var alu := pbr_mat("anodized_alu", Color(0.68, 0.72, 0.76))
	var cap := pbr_mat("hdpe", Color(0.18, 0.20, 0.23))
	var wire_mat := pbr_mat("brushed_steel", Color(0.52, 0.55, 0.58))

	# Moving bar assembly (moves up/down along Y as height_above_tray_m changes!)
	var bar_node := Node3D.new()
	bar_node.name = "BarAssembly"
	root.add_child(bar_node)

	# Finned extruded aluminum heatsink spine + rounded end caps + top cylindrical LED driver & status jewel
	add_extrusion(bar_node, Vector3(bar_len, 0.026, 0.12), Vector3(0.0, 0.015, 0.0), alu)
	for fz in [-0.045, -0.022, 0.0, 0.022, 0.045]:
		add_extrusion(bar_node, Vector3(bar_len - 0.02, 0.018, 0.006), Vector3(0.0, 0.036, fz), alu)
	for sx in [-bar_len * 0.5, bar_len * 0.5]:
		add_cyl(bar_node, 0.020, 0.020, 0.126, Vector3(sx, 0.018, 0.0), cap, Vector3(90, 0, 0), 12)
	# Cylindrical anodized driver module atop center spine + glowing driver status LED
	add_cyl(bar_node, 0.022, 0.022, 0.22, Vector3(0.0, 0.056, 0.0), pbr_mat("anodized_alu", Color(0.24, 0.28, 0.34)), Vector3(0, 0, 90), 14)
	var driver_led_mat := emissive_mat(Color(0.26, 0.96, 0.52), 1.4)
	add_cyl(bar_node, 0.007, 0.007, 0.010, Vector3(0.085, 0.056, 0.022), driver_led_mat, Vector3(90, 0, 0), 10)
	# Ratchet rope-hanger pulley collars at suspension cable anchors
	for sx in [-bar_len * 0.42, bar_len * 0.42]:
		add_cyl(bar_node, 0.014, 0.014, 0.022, Vector3(sx, 0.044, 0.0), cap, Vector3(90, 0, 0), 12)

	# Emissive full-spectrum horticultural diode strips (warm-white + subtle 660nm deep-red accent)
	var diode_mat := emissive_mat(Color(1.0, 0.91, 0.84), 2.2)
	add_extrusion(bar_node, Vector3(bar_len - 0.06, 0.008, 0.088), Vector3(0.0, -0.002, 0.0), diode_mat)

	# Soft downward canopy SpotLight3D (no heavy shadows to preserve 144Hz GPU headroom!)
	var spot := SpotLight3D.new()
	spot.light_color = Color(1.0, 0.90, 0.84)
	spot.light_energy = 1.6
	spot.spot_range = 1.6
	spot.spot_angle = 62.0
	spot.shadow_enabled = false
	spot.position = Vector3(0.0, -0.02, 0.0)
	spot.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	bar_node.add_child(spot)

	# Dynamic vertical braided steel suspension cables from gantry_y down to bar_node
	var cables: Array[MeshInstance3D] = []
	for sx in [-bar_len * 0.42, bar_len * 0.42]:
		var cmi := add_cyl(root, 0.003, 0.003, 0.30, Vector3(sx, gantry_y - 0.15, 0.0), wire_mat, Vector3.ZERO, 6)
		cables.append(cmi)

	# Interactive collider attached directly to bar_node so it moves with the bar!
	var inter := HydroInteractableScript.new()
	inter.setup("light", String(led["id"]), prompt_cb, interact_cb, -1, false)
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(bar_len + 0.04, 0.10, 0.18)
	cs.shape = bs
	cs.position = Vector3(0.0, 0.02, 0.0)
	inter.add_child(cs)
	bar_node.add_child(inter)

	return {
		"root": root,
		"bar_node": bar_node,
		"diode_mat": diode_mat,
		"driver_led_mat": driver_led_mat,
		"spot": spot,
		"cables": cables,
		"gantry_y": gantry_y,
	}
