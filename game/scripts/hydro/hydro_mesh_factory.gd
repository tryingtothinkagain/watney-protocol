extends RefCounted
## Procedural PBR materials and sculpted/cylindrical 3D hardware builders for Modular Hydroponics.
## Avoids flat untextured rectangular prisms; uses pooled procedural textures and cached meshes for high FPS.

const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")

var _tex_sets: Dictionary = {}
var _mats: Dictionary = {}
var _leaf_mesh: ArrayMesh = null
var _outer_whorl_mesh: ArrayMesh = null
var _inner_whorl_mesh: ArrayMesh = null
var _inner_tips_mesh: ArrayMesh = null
var _root_tuft_mesh: ArrayMesh = null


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


func _append_leaf_blade(st: SurfaceTool, xform: Transform3D, v_min: float = 0.0, v_max: float = 1.0) -> void:
	var segs_l := 5
	var segs_w := 4
	var grid: Array = []
	for il in range(segs_l + 1):
		var v := lerpf(v_min, v_max, float(il) / float(segs_l))
		var half_w := (0.012 + 0.056 * pow(sin(v * PI * 0.86), 0.75)) * (1.0 - 0.12 * v * v)
		var z_pos := v * 0.145
		var arch_y := sin(v * PI * 0.78) * 0.042 + v * 0.025
		var row: Array = []
		for iw in range(segs_w + 1):
			var u := float(iw) / float(segs_w)
			var s := (u - 0.5) * 2.0
			var x_pos := s * half_w
			var cup := (1.0 - s * s) * (-0.014 * sin(v * PI))
			var ruffle := sin(s * 5.0 + v * 9.0) * 0.0055 * pow(v, 1.5)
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
	# 1. Outer & mid whorls (11 sculpted leaves baked into ONE ArrayMesh -> mobile N/Mg/K/P diagnostics)
	var st_out := SurfaceTool.new()
	st_out.begin(Mesh.PRIMITIVE_TRIANGLES)
	for w in [
		{"count": 6, "pitch": 22.0, "scale": 1.00, "y": 0.005, "phase": 0.0},
		{"count": 5, "pitch": 44.0, "scale": 0.78, "y": 0.014, "phase": 0.55},
	]:
		var cnt: int = int(w["count"])
		for i in range(cnt):
			var yaw := (float(i) / float(cnt)) * TAU + float(w["phase"])
			var b := Basis.from_euler(Vector3(-deg_to_rad(float(w["pitch"])), yaw, 0.0))
			var sc := float(w["scale"])
			var xf := Transform3D(b.scaled(Vector3(sc, sc, sc)), Vector3(0.0, float(w["y"]), 0.0))
			_append_leaf_blade(st_out, xf, 0.0, 1.0)
	st_out.generate_normals()
	_outer_whorl_mesh = st_out.commit()

	# 2. Inner heart whorl (4 upright cupped leaves, base 0..0.78 -> immobile Fe interveinal diagnostics)
	var st_in := SurfaceTool.new()
	st_in.begin(Mesh.PRIMITIVE_TRIANGLES)
	# 3. Inner heart leaf tips (distal 0.72..1.00 of inner leaves -> immobile Ca necrotic tipburn!)
	var st_tip := SurfaceTool.new()
	st_tip.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(4):
		var yaw := (float(i) / 4.0) * TAU + 1.15
		var b := Basis.from_euler(Vector3(-deg_to_rad(66.0), yaw, 0.0))
		var sc := 0.54
		var xf := Transform3D(b.scaled(Vector3(sc, sc, sc)), Vector3(0.0, 0.022, 0.0))
		_append_leaf_blade(st_in, xf, 0.0, 0.78)
		_append_leaf_blade(st_tip, xf, 0.74, 1.00)
	st_in.generate_normals()
	_inner_whorl_mesh = st_in.commit()
	st_tip.generate_normals()
	_inner_tips_mesh = st_tip.commit()

	# 4. Fibrous root tuft visible around the lower collar/inspection gap (white -> tan -> slimy brown Pythium!)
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

	var pp_tub := glass_mat(Color(0.78, 0.86, 0.90), 0.48)
	pp_tub.roughness = 0.28
	var pp_rim := pbr_mat("hdpe", Color(0.82, 0.86, 0.88))
	var tray_mat := pbr_mat("hdpe", Color(0.16, 0.19, 0.22))
	var water_mat := glass_mat(Color(0.24, 0.70, 0.90), 0.56)
	water_mat.emission_enabled = true
	water_mat.emission = Color(0.12, 0.38, 0.52)
	water_mat.emission_energy_multiplier = 0.22
	var stone_mat := pbr_mat("hdpe", Color(0.24, 0.54, 0.86))
	var pump_mat := pbr_mat("hdpe", Color(0.22, 0.25, 0.29))
	var airline_mat := glass_mat(Color(0.88, 0.94, 0.98), 0.55)
	var plug_mat := pbr_mat("rubber", Color(0.46, 0.41, 0.32))
	var sprout_mat := pbr_mat("leaf", Color(0.38, 0.78, 0.24))
	var root_mat := pbr_mat("hdpe", Color(0.95, 0.95, 0.90))
	var bubble_mat := glass_mat(Color(0.88, 0.97, 1.0), 0.65)

	# 1. Translucent Polypropylene Bath Tub (hollow floor + 4 walls + rolled upper lip)
	add_extrusion(bath, Vector3(tub_w, 0.008, tub_d), Vector3(0.0, 0.004, 0.0), pp_rim)
	add_extrusion(bath, Vector3(tub_w, tub_h, wt), Vector3(0.0, tub_h * 0.5, tub_d * 0.5 - wt * 0.5), pp_tub)
	add_extrusion(bath, Vector3(tub_w, tub_h, wt), Vector3(0.0, tub_h * 0.5, -tub_d * 0.5 + wt * 0.5), pp_tub)
	add_extrusion(bath, Vector3(wt, tub_h, tub_d - wt * 2.0), Vector3(-tub_w * 0.5 + wt * 0.5, tub_h * 0.5, 0.0), pp_tub)
	add_extrusion(bath, Vector3(wt, tub_h, tub_d - wt * 2.0), Vector3(tub_w * 0.5 - wt * 0.5, tub_h * 0.5, 0.0), pp_tub)
	add_cyl(bath, 0.007, 0.007, tub_w + 0.008, Vector3(0.0, tub_h, tub_d * 0.5), pp_rim, Vector3(0, 0, 90), 10)
	add_cyl(bath, 0.007, 0.007, tub_w + 0.008, Vector3(0.0, tub_h, -tub_d * 0.5), pp_rim, Vector3(0, 0, 90), 10)
	add_cyl(bath, 0.007, 0.007, tub_d + 0.008, Vector3(-tub_w * 0.5, tub_h, 0.0), pp_rim, Vector3(90, 0, 0), 10)
	add_cyl(bath, 0.007, 0.007, tub_d + 0.008, Vector3(tub_w * 0.5, tub_h, 0.0), pp_rim, Vector3(90, 0, 0), 10)

	# 2. Dynamic Water Volume Inside Tub
	var water_mesh := add_extrusion(bath, Vector3(tub_w - wt * 2.4, 0.062, tub_d - wt * 2.4), Vector3(0.0, 0.039, 0.0), water_mat)

	# 3. Submerged Cylindrical Air-Stone + Rising Translucent Air Bubbles
	add_cyl(bath, 0.011, 0.011, 0.068, Vector3(-0.08, 0.020, -0.04), stone_mat, Vector3(0, 0, 90), 12)
	var bubbles: Array[MeshInstance3D] = []
	for bi in range(6):
		var bm := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.0042 + float(bi % 2) * 0.0014
		sm.height = sm.radius * 2.0
		sm.radial_segments = 8
		sm.rings = 5
		bm.mesh = sm
		bm.material_override = bubble_mat
		bm.position = Vector3(-0.105 + float(bi) * 0.011, 0.028 + float(bi % 3) * 0.012, -0.042 + (0.008 if bi % 2 == 0 else -0.008))
		bath.add_child(bm)
		bubbles.append(bm)

	# 4. Perforated Floating / Suspended 5x3 Propagation Tray + 15 Dynamic Plug Visuals
	var tray_y := tub_h - 0.014
	add_extrusion(bath, Vector3(tub_w - 0.024, 0.012, tub_d - 0.024), Vector3(0.0, tray_y, 0.0), tray_mat)
	var slot_nodes: Array[Dictionary] = []
	for ix in range(5):
		for iz in range(3):
			var px := -0.132 + float(ix) * 0.066
			var pz := -0.070 + float(iz) * 0.070
			add_cyl(bath, 0.020, 0.018, 0.014, Vector3(px, tray_y + 0.002, pz), pbr_mat("rubber", Color(0.10, 0.11, 0.13)), Vector3.ZERO, 12)
			var plug := add_cyl(bath, 0.016, 0.014, 0.028, Vector3(px, tray_y + 0.011, pz), plug_mat, Vector3.ZERO, 10)
			var sprout := Node3D.new()
			sprout.position = Vector3(px, tray_y + 0.026, pz)
			bath.add_child(sprout)
			add_cyl(sprout, 0.0022, 0.0025, 0.014, Vector3(0.0, 0.007, 0.0), sprout_mat, Vector3.ZERO, 6)
			add_extrusion(sprout, Vector3(0.016, 0.003, 0.009), Vector3(-0.008, 0.015, 0.0), sprout_mat, Vector3(0, 12, 22))
			add_extrusion(sprout, Vector3(0.016, 0.003, 0.009), Vector3(0.008, 0.015, 0.0), sprout_mat, Vector3(0, -12, -22))
			var roots := Node3D.new()
			roots.position = Vector3(px, tray_y - 0.012, pz)
			bath.add_child(roots)
			for ri in range(3):
				var rx := (float(ri) - 1.0) * 0.005
				var rz := 0.004 if ri == 1 else -0.003
				add_cyl(roots, 0.0014, 0.0007, 0.032, Vector3(rx, -0.016, rz), root_mat, Vector3(0, 0, (ri - 1) * 8), 6)
			plug.visible = false
			sprout.visible = false
			roots.visible = false
			slot_nodes.append({"plug": plug, "sprout": sprout, "roots": roots})

	# 5. Compact Micro Air-Pump beside rear-left corner of tub + clear airline tubing over rim
	var pump_pos := Vector3(-0.145, 0.028, -0.178)
	add_capsule(bath, 0.026, 0.072, pump_pos, pump_mat, Vector3(0, 0, 90))
	add_cyl(bath, 0.006, 0.006, 0.014, pump_pos + Vector3(0.0, 0.0, 0.030), steel, Vector3(90, 0, 0), 10)
	var air_led_mat := emissive_mat(Color(0.24, 0.92, 0.52), 1.6)
	add_cyl(bath, 0.005, 0.005, 0.008, pump_pos + Vector3(0.020, 0.024, 0.005), air_led_mat, Vector3.ZERO, 10)
	add_curved_hose(bath, [
		pump_pos + Vector3(0.0, 0.0, 0.035),
		Vector3(-0.140, 0.068, -0.135),
		Vector3(-0.125, tub_h + 0.012, -0.118),
		Vector3(-0.115, 0.040, -0.075),
		Vector3(-0.112, 0.020, -0.040),
	], 0.0035, airline_mat)

	# 6. Tidy Low-Profile Brushed Aluminum Propagation LED Bar (12W) on Slim Side Uprights
	var bar_y := tub_h + 0.165
	for sx in [-tub_w * 0.46, tub_w * 0.46]:
		add_cyl(bath, 0.0045, 0.0045, bar_y - tub_h + 0.012, Vector3(sx, (tub_h + bar_y) * 0.5, 0.0), steel, Vector3.ZERO, 8)
	add_extrusion(bath, Vector3(tub_w + 0.02, 0.016, 0.038), Vector3(0.0, bar_y, 0.0), alu_mat)
	var light_mat := emissive_mat(Color(1.0, 0.96, 0.90), 1.8)
	add_extrusion(bath, Vector3(tub_w - 0.02, 0.006, 0.024), Vector3(0.0, bar_y - 0.010, 0.0), light_mat)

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
	var inter_y0 := 0.62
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
# 5. NFT GROW CHANNEL (110MM PROFILE · HEX-PACKED SITES · LIVING LETTUCE)
# ==============================================================================

func build_channel_visual(parent: Node3D, ch: Dictionary, rack_width: float, prompt_cb: Callable, interact_cb: Callable) -> Dictionary:
	var root := Node3D.new()
	root.name = "Ch_" + String(ch["id"])
	parent.add_child(root)

	var len_x := rack_width - 0.14
	var gully_w := 0.112 # Slim commercial 110mm food-grade NFT channel profile (3 side-by-side per shelf)
	var gully_h := 0.064
	var white_pvc := pbr_mat("hdpe", Color(0.92, 0.94, 0.95))
	var cap_mat := pbr_mat("hdpe", Color(0.24, 0.28, 0.32))
	var net_cup := pbr_mat("rubber", Color(0.14, 0.15, 0.17))
	var plug_mat := pbr_mat("rubber", Color(0.45, 0.40, 0.32))
	var hose_mat := pbr_mat("rubber", Color(0.12, 0.13, 0.15))

	# Gently sloped NFT gully (1.4 deg gravity drainage toward -X drain end)
	var slope_node := Node3D.new()
	slope_node.rotation_degrees = Vector3(0.0, 0.0, 1.4)
	root.add_child(slope_node)

	# Rounded-edge food-grade NFT channel shell (twin cylindrical side rails + deck + base)
	add_extrusion(slope_node, Vector3(len_x, gully_h, gully_w - 0.022), Vector3(0.0, 0.0, 0.0), white_pvc)
	for sz in [-gully_w * 0.5 + 0.012, gully_w * 0.5 - 0.012]:
		add_cyl(slope_node, gully_h * 0.5, gully_h * 0.5, len_x, Vector3(0.0, 0.0, sz), white_pvc, Vector3(0, 0, 90), 12)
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

	# Hex-packed net-cup planting sites + baked 4-part procedural rosettes (outer/inner/tips/roots) + click colliders
	var n: int = int(ch["site_count"])
	var x_offsets: Array = ch.get("site_x_offsets", [])
	var plant_nodes: Array[Node3D] = []
	var plant_visuals: Array[Dictionary] = []
	var span := len_x - 0.22
	for i in range(n):
		var sx := 0.0
		if i < x_offsets.size():
			sx = float(x_offsets[i])
		else:
			var frac := 0.5 if n <= 1 else float(i) / float(n - 1)
			sx = lerpf(-span * 0.5, span * 0.5, frac)
		var site_pos := Vector3(sx, gully_h * 0.5 + 0.003, 0.0)
		# Black flanged net-cup collar + rockwool plug core
		add_cyl(slope_node, 0.032, 0.026, 0.015, site_pos, net_cup, Vector3.ZERO, 14)
		add_cyl(slope_node, 0.022, 0.020, 0.017, site_pos + Vector3(0.0, 0.002, 0.0), plug_mat, Vector3.ZERO, 12)

		# Live procedural lettuce rosette root (4 cached ArrayMeshes instead of 15 separate leaf nodes!)
		var p_root := Node3D.new()
		p_root.position = site_pos + Vector3(0.0, 0.009, 0.0)
		p_root.visible = false
		slope_node.add_child(p_root)

		var pvis := _populate_lettuce_rosette(p_root)
		plant_nodes.append(p_root)
		plant_visuals.append(pvis)

		# Individual site interactable (click any net cup to seed/inspect/harvest!)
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
	var outer_mat := pbr_mat("leaf", Color(0.24, 0.62, 0.19)).duplicate() as StandardMaterial3D
	var inner_mat := pbr_mat("leaf", Color(0.32, 0.72, 0.23)).duplicate() as StandardMaterial3D
	var tip_mat := pbr_mat("leaf", Color(0.32, 0.72, 0.23)).duplicate() as StandardMaterial3D
	var root_mat := pbr_mat("hdpe", Color(0.95, 0.95, 0.90)).duplicate() as StandardMaterial3D
	root_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	# 1. Lettuce rosette sub-assembly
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
	lettuce_grp.add_child(tip_mi)

	var root_mi := MeshInstance3D.new()
	root_mi.mesh = _root_tuft_mesh
	root_mi.material_override = root_mat
	root_mi.position = Vector3(0.0, -0.008, 0.0)
	p_root.add_child(root_mi)

	# 2. Dwarf Tomato ("Red Robin") sub-assembly: branching stem, bushy foliage, yellow blossoms, ripening fruit trusses
	var tomato_grp := Node3D.new()
	tomato_grp.name = "TomatoGroup"
	tomato_grp.visible = false
	p_root.add_child(tomato_grp)

	var stem_mat := pbr_mat("leaf", Color(0.18, 0.44, 0.16))
	add_cyl(tomato_grp, 0.009, 0.013, 0.26, Vector3(0.0, 0.13, 0.0), stem_mat, Vector3.ZERO, 8)
	var branch_cfgs := [
		[Vector3(0.04, 0.11, 0.02), Vector3(0, 0, -28), 0.12],
		[Vector3(-0.04, 0.14, -0.02), Vector3(0, 0, 26), 0.12],
		[Vector3(0.01, 0.17, 0.04), Vector3(26, 0, 0), 0.11],
		[Vector3(-0.01, 0.19, -0.04), Vector3(-24, 0, 0), 0.10],
	]
	for bcfg in branch_cfgs:
		add_cyl(tomato_grp, 0.005, 0.007, float(bcfg[2]), bcfg[0], stem_mat, bcfg[1], 6)
	# Layered bushy tomato compound leaf canopy using outer_mat & inner_mat so nutrient symptoms show live!
	var canopy_pts := [
		[Vector3(0.0, 0.26, 0.0), 0.085, inner_mat],
		[Vector3(0.08, 0.17, 0.04), 0.078, outer_mat],
		[Vector3(-0.08, 0.19, -0.03), 0.080, outer_mat],
		[Vector3(0.03, 0.21, 0.08), 0.072, outer_mat],
		[Vector3(-0.03, 0.22, -0.08), 0.074, outer_mat],
		[Vector3(0.07, 0.13, -0.06), 0.065, outer_mat],
		[Vector3(-0.07, 0.13, 0.06), 0.065, outer_mat],
	]
	for ccfg in canopy_pts:
		var lmi := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = float(ccfg[1])
		sm.height = float(ccfg[1]) * 1.35
		sm.radial_segments = 10
		sm.rings = 6
		lmi.mesh = sm
		lmi.material_override = ccfg[2]
		lmi.position = ccfg[0]
		tomato_grp.add_child(lmi)

	# Yellow tomato star blossoms (visible from flowering onward)
	var flower_grp := Node3D.new()
	flower_grp.visible = false
	tomato_grp.add_child(flower_grp)
	var flower_mat := emissive_mat(Color(0.98, 0.86, 0.18), 0.35)
	for fpos in [Vector3(0.08, 0.22, 0.06), Vector3(-0.08, 0.23, -0.04), Vector3(0.03, 0.27, -0.06), Vector3(-0.04, 0.20, 0.08)]:
		add_cyl(flower_grp, 0.011, 0.004, 0.007, fpos, flower_mat, Vector3(25, 0, 20), 6)

	# Ripening cherry tomato fruit clusters + Blossom-End Rot bottom caps
	var fruit_grp := Node3D.new()
	fruit_grp.visible = false
	tomato_grp.add_child(fruit_grp)
	var fruit_mat := StandardMaterial3D.new()
	fruit_mat.albedo_color = Color(0.32, 0.70, 0.22)
	fruit_mat.roughness = 0.22
	var ber_mat := StandardMaterial3D.new()
	ber_mat.albedo_color = Color(0.32, 0.70, 0.22)
	ber_mat.roughness = 0.65
	var fruit_offsets := [
		Vector3(0.095, 0.145, 0.045), Vector3(0.072, 0.125, 0.072),
		Vector3(-0.092, 0.155, -0.042), Vector3(-0.068, 0.130, -0.068),
		Vector3(0.042, 0.165, 0.092), Vector3(-0.045, 0.165, 0.082),
		Vector3(0.062, 0.175, -0.075), Vector3(-0.020, 0.195, -0.085),
	]
	for fo in fruit_offsets:
		var fmi := MeshInstance3D.new()
		var fsm := SphereMesh.new()
		fsm.radius = 0.022
		fsm.height = 0.042
		fsm.radial_segments = 10
		fsm.rings = 6
		fmi.mesh = fsm
		fmi.material_override = fruit_mat
		fmi.position = fo
		fruit_grp.add_child(fmi)
		# Bottom blossom-end spot (turns dark leathery black when Blossom-End Rot occurs!)
		add_cyl(fruit_grp, 0.011, 0.006, 0.005, fo + Vector3(0.0, -0.019, 0.0), ber_mat, Vector3.ZERO, 8)

	# 3. Norland Potato sub-assembly: bushy multi-stem haulm + visible upper air-gap tuber cluster
	var potato_grp := Node3D.new()
	potato_grp.name = "PotatoGroup"
	potato_grp.visible = false
	p_root.add_child(potato_grp)

	for s_off in [Vector3(-0.022, 0.14, 0.012), Vector3(0.024, 0.15, -0.014), Vector3(0.0, 0.16, 0.020)]:
		add_cyl(potato_grp, 0.008, 0.011, 0.28, s_off, stem_mat, Vector3(s_off.z * 320.0, 0.0, -s_off.x * 320.0), 8)
	var pot_canopy := [
		[Vector3(0.0, 0.28, 0.0), 0.105, inner_mat],
		[Vector3(0.10, 0.22, 0.05), 0.095, outer_mat],
		[Vector3(-0.10, 0.22, -0.05), 0.095, outer_mat],
		[Vector3(0.05, 0.23, -0.09), 0.090, outer_mat],
		[Vector3(-0.05, 0.23, 0.09), 0.090, outer_mat],
		[Vector3(0.09, 0.15, -0.07), 0.076, outer_mat],
		[Vector3(-0.09, 0.15, 0.07), 0.076, outer_mat],
	]
	for pcfg in pot_canopy:
		var pmi := MeshInstance3D.new()
		var psm := SphereMesh.new()
		psm.radius = float(pcfg[1])
		psm.height = float(pcfg[1]) * 1.15
		psm.radial_segments = 10
		psm.rings = 6
		pmi.mesh = psm
		pmi.material_override = pcfg[2]
		pmi.position = pcfg[0]
		potato_grp.add_child(pmi)

	# Visible Norland tubers tucked in the dark air-gap zone right below the net basket collar
	var tuber_grp := Node3D.new()
	tuber_grp.visible = false
	tuber_grp.position = Vector3(0.0, -0.055, 0.0)
	potato_grp.add_child(tuber_grp)
	var tuber_mat := StandardMaterial3D.new()
	tuber_mat.albedo_color = Color(0.68, 0.42, 0.34) # Norland rosy-red/tan skin
	tuber_mat.roughness = 0.72
	var tuber_cfgs := [
		[Vector3(0.048, 0.008, 0.032), Vector3(0.036, 0.024, 0.028)],
		[Vector3(-0.046, 0.004, 0.028), Vector3(0.034, 0.023, 0.026)],
		[Vector3(0.028, -0.012, -0.048), Vector3(0.038, 0.025, 0.030)],
		[Vector3(-0.034, -0.010, -0.042), Vector3(0.032, 0.022, 0.026)],
		[Vector3(0.002, -0.022, 0.052), Vector3(0.035, 0.024, 0.028)],
	]
	for tcfg in tuber_cfgs:
		var tmi := MeshInstance3D.new()
		var tsm := SphereMesh.new()
		tsm.radius = 1.0
		tsm.height = 2.0
		tsm.radial_segments = 10
		tsm.rings = 6
		tmi.mesh = tsm
		tmi.scale = tcfg[1]
		tmi.position = tcfg[0]
		tmi.material_override = tuber_mat
		tuber_grp.add_child(tmi)

	return {
		"outer_mat": outer_mat,
		"inner_mat": inner_mat,
		"tip_mat": tip_mat,
		"root_mat": root_mat,
		"outer_mi": outer_mi,
		"inner_mi": inner_mi,
		"tip_mi": tip_mi,
		"root_mi": root_mi,
		"lettuce_grp": lettuce_grp,
		"tomato_grp": tomato_grp,
		"flower_grp": flower_grp,
		"fruit_grp": fruit_grp,
		"fruit_mat": fruit_mat,
		"ber_mat": ber_mat,
		"potato_grp": potato_grp,
		"tuber_grp": tuber_grp,
		"tuber_mat": tuber_mat,
	}


func update_plant_visual(p_root: Node3D, pvis: Dictionary, plant: Dictionary) -> void:
	if plant.is_empty():
		p_root.visible = false
		return
	p_root.visible = true
	var crop_key := String(plant.get("crop_key", "lettuce"))
	var fresh_g := (float(plant["dry_kg"]) + float(plant["tissue_water_kg"])) * 1000.0
	var alive := bool(plant["alive"])
	var stage := String(plant.get("stage", "germinating"))
	var old_chlor := float(plant.get("old_leaf_chlorosis", plant.get("chlorosis", 0.0)))
	var mg_iv := float(plant.get("mg_interveinal", 0.0))
	var k_scorch := float(plant.get("marginal_scorch", 0.0))
	var p_purple := float(plant.get("purple_tint", 0.0))
	var new_chlor := float(plant.get("new_leaf_chlorosis", 0.0))
	var tipburn := float(plant.get("tipburn", 0.0))
	var ec_claw := float(plant.get("ec_claw", 0.0))
	var root_rot := float(plant.get("root_rot", 0.0))
	var wilt := float(plant.get("wilt", 0.0))
	var damage := float(plant.get("damage", 0.0))

	if pvis.has("lettuce_grp"):
		(pvis["lettuce_grp"] as Node3D).visible = (crop_key == "lettuce")
	if pvis.has("tomato_grp"):
		(pvis["tomato_grp"] as Node3D).visible = (crop_key == "tomato")
	if pvis.has("potato_grp"):
		(pvis["potato_grp"] as Node3D).visible = (crop_key == "potato")

	# Nonlinear canopy scaling tailored to crop species
	var s := 0.25
	if crop_key == "tomato":
		s = clampf(0.22 + pow(maxf(float(plant["dry_kg"]) * 1000.0, 0.2) / 28.0, 0.34) * 0.96, 0.22, 1.25)
	elif crop_key == "potato":
		s = clampf(0.24 + pow(maxf(float(plant["dry_kg"]) * 1000.0, 1.5) / 55.0, 0.35) * 1.02, 0.24, 1.32)
	else:
		s = clampf(0.15 + pow(maxf(fresh_g, 0.5) / 180.0, 0.36) * 0.72, 0.15, 0.90)
	var wilt_y := 1.0 - wilt * 0.44
	var claw_s := 1.0 - ec_claw * 0.14
	p_root.scale = Vector3(s * claw_s, s * wilt_y, s * claw_s)

	# 1. OUTER WHORL (Mobile nutrients: N uniform yellow, Mg pale yellow, K tan/brown scorch, P dark purplish!)
	var base_leaf := Color(0.24, 0.62, 0.19) if crop_key == "lettuce" else (Color(0.17, 0.46, 0.17) if crop_key == "tomato" else Color(0.20, 0.52, 0.18))
	var outer_col := base_leaf
	outer_col = outer_col.lerp(Color(0.14, 0.38, 0.16), clampf(ec_claw * 0.75, 0.0, 1.0))
	outer_col = outer_col.lerp(Color(0.32, 0.24, 0.40), clampf(p_purple * 0.80, 0.0, 1.0))
	outer_col = outer_col.lerp(Color(0.78, 0.74, 0.22), clampf(maxf(old_chlor, mg_iv * 0.85) * 0.95, 0.0, 1.0))
	outer_col = outer_col.lerp(Color(0.62, 0.40, 0.18), clampf(k_scorch * 0.85 + damage * 0.80, 0.0, 1.0))

	# 2. INNER HEART (Immobile Fe: bright lemon-yellow inner heart while outer leaves stay green!)
	var inner_col := base_leaf.lightened(0.14)
	inner_col = inner_col.lerp(Color(0.16, 0.42, 0.18), clampf(ec_claw * 0.65, 0.0, 1.0))
	inner_col = inner_col.lerp(Color(0.92, 0.88, 0.24), clampf(new_chlor * 0.95, 0.0, 1.0))
	inner_col = inner_col.lerp(Color(0.48, 0.34, 0.18), clampf(damage * 0.80, 0.0, 1.0))

	# 3. INNER HEART TIPS (Immobile Ca xylem tipburn: distinct necrotic dark brown/black heart leaf tips!)
	var tip_col := inner_col.lerp(Color(0.20, 0.11, 0.06), clampf(tipburn * 1.15, 0.0, 1.0))

	# 4. ROOT TUFT (Healthy pearly white -> tan -> slimy dark brown Pythium root rot!)
	var root_col := Color(0.95, 0.95, 0.90)
	if root_rot < 0.45:
		root_col = root_col.lerp(Color(0.64, 0.50, 0.32), clampf(root_rot / 0.45, 0.0, 1.0))
	else:
		root_col = Color(0.64, 0.50, 0.32).lerp(Color(0.24, 0.15, 0.09), clampf((root_rot - 0.45) / 0.55, 0.0, 1.0))

	if not alive:
		outer_col = Color(0.36, 0.28, 0.16)
		inner_col = Color(0.34, 0.25, 0.14)
		tip_col = Color(0.22, 0.15, 0.09)
		root_col = Color(0.22, 0.15, 0.10)

	(pvis["outer_mat"] as StandardMaterial3D).albedo_color = outer_col
	(pvis["inner_mat"] as StandardMaterial3D).albedo_color = inner_col
	(pvis["tip_mat"] as StandardMaterial3D).albedo_color = tip_col
	var rmat: StandardMaterial3D = pvis["root_mat"]
	rmat.albedo_color = root_col
	rmat.roughness = lerpf(0.75, 0.22, clampf(root_rot, 0.0, 1.0))

	# Dwarf Tomato blossoms & ripening fruit + Blossom-End Rot
	if crop_key == "tomato" and pvis.has("fruit_grp"):
		var f_grp: Node3D = pvis["flower_grp"]
		var fr_grp: Node3D = pvis["fruit_grp"]
		f_grp.visible = alive and (stage == "flowering" or stage == "fruiting" or stage == "harvestable")
		var fg := float(plant.get("fruit_fresh_g", 0.0))
		fr_grp.visible = (stage == "fruiting" or stage == "harvestable" or fg >= 8.0)
		var f_scale := clampf(0.45 + (fg / 150.0) * 0.70, 0.45, 1.25)
		fr_grp.scale = Vector3.ONE * f_scale
		var ripe_t := clampf((fg - 15.0) / 110.0, 0.0, 1.0)
		if stage == "harvestable":
			ripe_t = maxf(ripe_t, 0.90)
		var fcol := Color(0.32, 0.70, 0.22).lerp(Color(0.92, 0.36, 0.10), clampf(ripe_t * 1.4, 0.0, 1.0))
		if ripe_t > 0.55:
			fcol = fcol.lerp(Color(0.86, 0.11, 0.09), clampf((ripe_t - 0.55) / 0.45, 0.0, 1.0))
		var ber := float(plant.get("blossom_end_rot", 0.0))
		(pvis["fruit_mat"] as StandardMaterial3D).albedo_color = fcol
		(pvis["ber_mat"] as StandardMaterial3D).albedo_color = fcol.lerp(Color(0.10, 0.07, 0.05), clampf(ber * 1.35, 0.0, 1.0))

	# Norland Potato visible upper-basket tubers + submerged soft rot discoloration
	if crop_key == "potato" and pvis.has("tuber_grp"):
		var t_grp: Node3D = pvis["tuber_grp"]
		var tg := float(plant.get("tuber_fresh_g", 0.0))
		t_grp.visible = (stage == "tuber_initiation" or stage == "bulking" or stage == "harvestable" or tg >= 10.0)
		var t_scale := clampf(0.42 + (tg / 320.0) * 0.95, 0.42, 1.45)
		t_grp.scale = Vector3.ONE * t_scale
		var trot := float(plant.get("tuber_rot", 0.0))
		var tsub := float(plant.get("tuber_submersion", 0.0))
		var tcol := Color(0.70, 0.40, 0.32)
		if tsub > 0.15 and trot < 0.25:
			tcol = tcol.lerp(Color(0.78, 0.68, 0.58), 0.45) # pale waterlogged swollen lenticels
		tcol = tcol.lerp(Color(0.24, 0.16, 0.10), clampf(trot * 1.15, 0.0, 1.0))
		var tmat: StandardMaterial3D = pvis["tuber_mat"]
		tmat.albedo_color = tcol
		tmat.roughness = lerpf(0.72, 0.18, clampf(trot, 0.0, 1.0))

	# Subtle outer splay on heavy wilt
	var outer_mi: MeshInstance3D = pvis["outer_mi"]
	outer_mi.scale = Vector3(1.0 + wilt * 0.18, 1.0 - wilt * 0.25, 1.0 + wilt * 0.18)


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

	# 1. Light-tight HDPE vessel + heavy lid + upper air-gap zone collar
	if is_dual:
		add_cyl(root, buck_r, buck_r * 0.96, buck_h, Vector3(-0.20, buck_h * 0.5, 0.0), dark_hdpe, Vector3.ZERO, 18)
		add_cyl(root, buck_r, buck_r * 0.96, buck_h, Vector3(0.20, buck_h * 0.5, 0.0), dark_hdpe, Vector3.ZERO, 18)
		add_extrusion(root, Vector3(0.40, buck_h, buck_r * 1.92), Vector3(0.0, buck_h * 0.5, 0.0), dark_hdpe)
		add_extrusion(root, Vector3(0.42, 0.028, buck_r * 2.04), Vector3(0.0, buck_h + 0.010, 0.0), lid_mat)
		add_cyl(root, buck_r * 1.04, buck_r * 1.04, 0.028, Vector3(-0.20, buck_h + 0.010, 0.0), lid_mat, Vector3.ZERO, 18)
		add_cyl(root, buck_r * 1.04, buck_r * 1.04, 0.028, Vector3(0.20, buck_h + 0.010, 0.0), lid_mat, Vector3.ZERO, 18)
	else:
		add_cyl(root, buck_r, buck_r * 0.92, buck_h, Vector3(0.0, buck_h * 0.5, 0.0), dark_hdpe, Vector3.ZERO, 22)
		# Molded reinforcement ribs + heavy flanged snap-lid
		add_cyl(root, buck_r + 0.008, buck_r + 0.008, 0.016, Vector3(0.0, buck_h * 0.72, 0.0), pbr_mat("hdpe", Color(0.22, 0.25, 0.30)), Vector3.ZERO, 22)
		add_cyl(root, buck_r + 0.012, buck_r + 0.012, 0.028, Vector3(0.0, buck_h + 0.010, 0.0), lid_mat, Vector3.ZERO, 22)

	# 2. Front (+Z) Graduated Waterline Sight Glass + AMBER MAX AIR-GAP LINE (at 70% = 14L / 28L!)
	var sg_x := 0.0
	var sg_z := buck_r + 0.024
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

	# 5. Recessed Upper Net-Pot / Potato Air-Gap Basket(s) + Plant Visuals + Translucent Inspection Port
	var site_xs: Array = ch.get("site_x_offsets", [0.0])
	var plant_nodes: Array[Node3D] = []
	var plant_visuals: Array[Dictionary] = []
	var site_y := buck_h + 0.026
	for si in range(site_xs.size()):
		var sx := float(site_xs[si])
		# Heavy wide 6-inch net-pot / tuber basket rim + dark expanded-clay media bed + translucent air-gap ring
		add_cyl(root, 0.092, 0.082, 0.022, Vector3(sx, site_y, 0.0), rubber, Vector3.ZERO, 18)
		add_cyl(root, 0.078, 0.074, 0.018, Vector3(sx, site_y - 0.002, 0.0), pbr_mat("rubber", Color(0.40, 0.30, 0.24)), Vector3.ZERO, 16)
		# Translucent inspection ring window on front of lid showing air-gap tuber zone inside!
		add_cyl(root, 0.044, 0.044, 0.008, Vector3(sx, buck_h + 0.025, 0.115), glass_mat(Color(0.84, 0.94, 0.98), 0.35), Vector3.ZERO, 14)

		var p_root := Node3D.new()
		p_root.position = Vector3(sx, site_y + 0.008, 0.0)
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

	# Dynamic vertical braided steel suspension cables from gantry_y down to rig corners
	var cables: Array[MeshInstance3D] = []
	var cable_zs: Array[float] = []
	if bar_zs.size() >= 2:
		cable_zs = [-0.165, 0.165]
	else:
		cable_zs = [0.0]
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
