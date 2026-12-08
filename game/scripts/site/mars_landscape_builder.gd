class_name MarsLandscapeBuilder
extends RefCounted
## Horizon-spanning Arcadia Planitia Martian terrain & instanced fractured basalt rock builder.
## Designed for 144Hz @ 1440p (Forward+):
##  - Strictly flat graded outpost pad at PAD_Y (-0.02 m, matching site_builder.gd airlock ramps
##    and clearing buried circular tunnels at y = -0.16 m) with exact H1/H2/H3 basement cutouts.
##  - Strictly flat circular Starship Landing Pad + ICON Project Olympus blast-deflector apron
##    at (180.0, 0.40, 300.0), r = 36 m, blending smoothly out to r = 62 m.
##  - Seamless rectangle-to-circle concentric ring terrain out to 2,600+ m (~50.7k tris total),
##    split into shadow-casting near terrain (0..~196 m), walkable mid terrain (~196..434 m),
##    and shadow-free horizon terrain (434..2,654 m) sharing identical seam vertices & normals.
##  - Exact ConcavePolygonShape3D walkable physics collision covering ±434 m around the outpost
##    (enclosing the entire Starship Landing Pad and apron).
##  - ~1,580 procedural angular fractured basalt rocks across 3 MultiMeshInstance3D size tiers.

const PAD_Y: float = -0.02
const PAD_SLAB_THICKNESS: float = 0.12 # top = -0.02, bottom = -0.14 (clears tunnel crown at -0.16)
const PAD_X_MIN: float = -54.0
const PAD_X_MAX: float = 54.0
const PAD_Z_MIN: float = -24.0
const PAD_Z_MAX: float = 28.0
const PAD_CX: float = 0.0
const PAD_CZ: float = 2.0
const PAD_HX: float = 54.0
const PAD_HZ: float = 26.0

# Exact H1 (-30), H2 (0), H3 (+30) exterior wall-centerline cutout dimensions from site_builder.gd
const HAB_SPACING_X: float = 30.0
const HAB_HALF_X: float = 11.15
const HAB_Z0: float = -5.25
const HAB_Z1: float = 5.65

# Starship Landing Pad + ICON Project Olympus 3D-Printed Blast Deflector Array
const STARSHIP_PAD_CX: float = 180.0
const STARSHIP_PAD_CZ: float = 300.0
const STARSHIP_PAD_Y: float = 0.40
const STARSHIP_PAD_RADIUS: float = 36.0
const STARSHIP_PAD_BLEND_RADIUS: float = 62.0
const STARSHIP_ROCK_EXCLUSION_RADIUS: float = 48.0
const ROVER_HAUL_START: Vector2 = Vector2(50.0, 28.0)
const ROVER_HAUL_END: Vector2 = Vector2(160.0, 268.0)
const ROVER_HAUL_HALF_WIDTH: float = 5.0 # 10 m-wide rock-free rover haul corridor

const TERRAIN_RADIUS: float = 2600.0
const COLLISION_RING_DIST: float = 380.0 # reaches ~434 m radius, enclosing full Starship pad + blend apron
const RECOMMENDED_CAMERA_FAR: float = 4500.0

const N_ANG_X: int = 64 # segments along each 108 m north/south pad edge (~1.69 m spacing)
const N_ANG_Z: int = 32 # segments along each 52 m east/west pad edge (~1.63 m spacing)
const N_ANG: int = (N_ANG_X + N_ANG_Z) * 2 # 192 angular segments
const SHADOW_RING_SPLIT: int = 43 # near shadow-casting rings (0..~196 m, strictly covers 180 m sun CSM)
const RING_SPLIT: int = 76 # near+mid walkable collision rings (0..~434 m radius, encloses Starship pad)
const N_RINGS: int = 132 # total radial rings out to ~2,654 m (~50.7k tris total)

# Curated Arcadia Planitia impact craters: [cx, cz, radius, depth, rim_height]
const CRATERS: Array = [
	[-118.0, 138.0, 29.0, 3.2, 1.45],   # NW walkable scenic craterlet
	[168.0, 128.0, 42.0, 4.6, 2.05],    # NE near-mid crater
	[182.0, -168.0, 52.0, 5.4, 2.35],   # SE walkable rim crater
	[-48.0, 525.0, 126.0, 12.2, 7.6],   # North hero degraded crater visible from H2 airlock
	[-395.0, -245.0, 96.0, 9.4, 5.4],   # WSW mid-range crater
	[645.0, 385.0, 162.0, 14.2, 8.8],   # ENE large crater
	[-145.0, -685.0, 152.0, 13.0, 8.2], # South large crater
	[985.0, -725.0, 255.0, 19.5, 13.5], # Distant SE giant crater
]

# Curated layered Martian mesas / flat-topped buttes:
# [cx, cz, rx, rz, rot_rad, height, plateau_frac, strata_steps, phase]
const MESAS: Array = [
	[-245.0, 765.0, 195.0, 128.0, 0.32, 76.0, 0.44, 4.0, 1.1],   # NNW Arcadia Butte (hero view from H2)
	[465.0, 890.0, 235.0, 152.0, -0.45, 94.0, 0.42, 5.0, 2.7],   # NE Erebus Massif
	[535.0, 145.0, 145.0, 108.0, 0.78, 58.0, 0.40, 3.0, 4.3],    # East Escarpment Butte behind solar farm
	[-645.0, 165.0, 178.0, 136.0, -0.62, 70.0, 0.45, 4.0, 0.6],  # West Sentinel Butte
	[485.0, -690.0, 245.0, 168.0, 0.24, 86.0, 0.43, 4.0, 3.5],   # SE Chryse Table
	[-565.0, -765.0, 222.0, 148.0, -0.38, 80.0, 0.44, 4.0, 5.2], # SW Ridge Butte
	[95.0, 1290.0, 175.0, 132.0, 0.14, 112.0, 0.36, 5.0, 1.9],   # Far North Spire Mesa straight ahead
]


## Sample exact deterministic Martian terrain elevation (world Y) at any world (x, z).
## Strictly returns PAD_Y (-0.02) everywhere inside x in [-54, +54], z in [-24, +28],
## smoothly blending into curated Arcadia Planitia rolling plains, craters, mesas, and horizon rim.
static func sample_terrain_height(x: float, z: float) -> float:
	if x >= PAD_X_MIN and x <= PAD_X_MAX and z >= PAD_Z_MIN and z <= PAD_Z_MAX:
		return PAD_Y

	# Strictly flat circular Starship Landing Pad + Project Olympus blast-deflector apron
	var sp_dx := x - STARSHIP_PAD_CX
	var sp_dz := z - STARSHIP_PAD_CZ
	var sp_d2 := sp_dx * sp_dx + sp_dz * sp_dz
	if sp_d2 <= STARSHIP_PAD_RADIUS * STARSHIP_PAD_RADIUS:
		return STARSHIP_PAD_Y

	# Distance outside the flat graded outpost rectangle
	var qx := maxf(absf(x - PAD_CX) - PAD_HX, 0.0)
	var qz := maxf(absf(z - PAD_CZ) - PAD_HZ, 0.0)
	var pad_dist := sqrt(qx * qx + qz * qz)
	var blend := _smoothstep(0.0, 38.0, pad_dist)
	if blend <= 0.00001:
		return PAD_Y

	var r2 := x * x + z * z
	var r := sqrt(r2)

	# 1. Rolling Arcadia Planitia volcanic plains (multi-octave rotated FBM)
	var swell_amp := lerpf(2.8, 16.5, _smoothstep(65.0, 950.0, r))
	var macro_n := _fbm3(x * 0.0024 + 3.7, z * 0.0024 - 1.9) - 0.48
	var mid_n := _fbm2(x * 0.0115 - 7.3, z * 0.0115 + 4.1) - 0.50
	var fine_n := _vnoise(x * 0.042 + 12.4, z * 0.042 - 8.6) - 0.50
	var fine_fade := 1.0 - _smoothstep(240.0, 620.0, r)
	var h := macro_n * swell_amp + mid_n * lerpf(0.85, 3.4, _smoothstep(55.0, 480.0, r)) + fine_n * 0.32 * fine_fade

	# Gently suppress undulations in two curated Wave-2 surface equipment terraces:
	# - East Solar Farm Terrace: x in [62, 130], z in [-22, +32] (gentle flat apron, slope < 2.5 deg)
	# - West Reactor & ISRU Swale: x in [-130, -64], z in [-28, +22]
	var solar_qx := maxf(absf(x - 96.0) - 34.0, 0.0)
	var solar_qz := maxf(absf(z - 5.0) - 27.0, 0.0)
	var solar_flat := 1.0 - _smoothstep(0.0, 26.0, sqrt(solar_qx * solar_qx + solar_qz * solar_qz))

	var reac_qx := maxf(absf(x + 97.0) - 33.0, 0.0)
	var reac_qz := maxf(absf(z + 3.0) - 25.0, 0.0)
	var reac_flat := 1.0 - _smoothstep(0.0, 24.0, sqrt(reac_qx * reac_qx + reac_qz * reac_qz))

	var terrace_damp := 1.0 - maxf(solar_flat * 0.84, reac_flat * 0.78)
	h *= terrace_damp

	# Protective natural low basalt berm just west of the reactor yard (x ~ -165..-230, z ~ -45..+45)
	var berm_dx := (x + 195.0) / 48.0
	var berm_dz := z / 72.0
	var berm_d2 := berm_dx * berm_dx + berm_dz * berm_dz
	if berm_d2 < 3.2:
		h += 6.2 * exp(-berm_d2 * 1.45)

	# 2. Degraded Martian impact craters (bowl depression + raised ejecta collar)
	for c: Array in CRATERS:
		var cx: float = c[0]
		var cz: float = c[1]
		var cr: float = c[2]
		var dx := x - cx
		var dz := z - cz
		var max_r := cr * 1.95
		var d2 := dx * dx + dz * dz
		if d2 < max_r * max_r:
			var u := sqrt(d2) / cr
			var depth: float = c[3]
			var rim_h: float = c[4]
			# Subtle azimuthal rim erosion so craters feel natural and ancient
			var ang := atan2(dz, dx)
			var erode := 0.88 + 0.12 * sin(ang * 3.0 + cx * 0.05) + 0.07 * cos(ang * 5.0 - cz * 0.04)
			var delta := 0.0
			if u < 1.0:
				var bowl := pow(u, 2.55) - 1.0
				delta += depth * bowl * 0.92
			var rim_t := (u - 1.02) / 0.24
			delta += rim_h * erode * exp(-rim_t * rim_t)
			# Smoothly taper outer ejecta apron to zero before max_r
			delta *= 1.0 - _smoothstep(1.55, 1.95, u)
			h += delta

	# 3. Layered Martian mesas / flat-topped buttes (400-1,400 m)
	for m: Array in MESAS:
		var mx: float = m[0]
		var mz: float = m[1]
		var rx: float = m[2]
		var rz: float = m[3]
		var dx := x - mx
		var dz := z - mz
		var bound := maxf(rx, rz) * 1.38
		if dx * dx + dz * dz < bound * bound:
			var rot: float = m[4]
			var cs := cos(rot)
			var sn := sin(rot)
			var lx := dx * cs - dz * sn
			var lz := dx * sn + dz * cs
			var ang := atan2(lz, lx)
			var phase: float = m[8]
			# Eroded polygonal/scalloped footprint so mesas never read as circular cones
			var warp := 1.0 + 0.13 * sin(ang * 3.0 + phase) + 0.08 * cos(ang * 5.0 - phase * 1.4) + 0.04 * sin(ang * 8.0 + phase * 0.7)
			var nx := lx / (rx * warp)
			var nz := lz / (rz * warp)
			var u := sqrt(nx * nx + nz * nz)
			if u < 1.18:
				var mh: float = m[5]
				var p_frac: float = m[6]
				var steps: float = m[7]
				# Talus apron (u: 1.18 -> 0.88) + steep stepped cliff escarpment (0.88 -> p_frac) + eroded caprock plateau
				var talus := (1.0 - _smoothstep(0.84, 1.18, u)) * 0.16
				var cliff_t := 1.0 - _smoothstep(p_frac, 0.92, u)
				# Stepped sedimentary cliff benches
				var terraced := clampf(cliff_t + 0.045 * sin(cliff_t * TAU * steps) * (1.0 - absf(cliff_t * 2.0 - 1.0)), 0.0, 1.0)
				# Subtle weathered caprock roughness on flat summit
				var cap_var := 1.0 + 0.045 * (_vnoise(x * 0.022 + phase, z * 0.022 - phase) - 0.5)
				var contrib := mh * (talus + terraced * 0.84) * cap_var
				h = maxf(h, h * 0.25 + contrib)

	# 4. 360-degree distant horizon ridge / ancient crater wall silhouette (1,680..2,654 m)
	if r > 1520.0:
		var ang := atan2(z, x)
		var rim_wave := (
			0.54
			+ 0.18 * sin(ang * 2.0 + 0.65)
			+ 0.14 * cos(ang * 3.0 - 1.10)
			+ 0.09 * sin(ang * 5.0 + 2.30)
			+ 0.06 * cos(ang * 9.0 - 0.45)
			+ 0.04 * sin(ang * 14.0 + 1.80)
		)
		var rim_noise := _fbm2(x * 0.0016 + 5.1, z * 0.0016 - 3.4)
		var rim_rise := _smoothstep(1560.0, 2220.0, r)
		# Gentle stepped escarpment along the inner crater wall face
		var rim_terr := clampf(rim_rise + 0.035 * sin(rim_rise * TAU * 3.0), 0.0, 1.0)
		var rim_h := (82.0 + 96.0 * rim_wave * (0.72 + 0.56 * rim_noise)) * rim_terr
		# Subtle outer crest leveling past 2,420 m so silhouette sits smoothly against dusty sky
		var outer_ease := 1.0 - 0.14 * _smoothstep(2420.0, 2654.0, r)
		h += rim_h * outer_ease

	var terrain_y := PAD_Y + h * blend
	if sp_d2 < STARSHIP_PAD_BLEND_RADIUS * STARSHIP_PAD_BLEND_RADIUS:
		var sp_dist := sqrt(sp_d2)
		var sp_t := _smoothstep(STARSHIP_PAD_RADIUS, STARSHIP_PAD_BLEND_RADIUS, sp_dist)
		return lerpf(STARSHIP_PAD_Y, terrain_y, sp_t)
	return terrain_y


## Analytical surface normal at world (x, z) via central finite differences.
static func sample_terrain_normal(x: float, z: float, eps: float = 0.5) -> Vector3:
	if x >= PAD_X_MIN + eps and x <= PAD_X_MAX - eps and z >= PAD_Z_MIN + eps and z <= PAD_Z_MAX - eps:
		return Vector3.UP
	var sp_dx := x - STARSHIP_PAD_CX
	var sp_dz := z - STARSHIP_PAD_CZ
	var sp_inner := maxf(STARSHIP_PAD_RADIUS - eps, 0.0)
	if sp_dx * sp_dx + sp_dz * sp_dz <= sp_inner * sp_inner:
		return Vector3.UP
	var hl := sample_terrain_height(x - eps, z)
	var hr := sample_terrain_height(x + eps, z)
	var hd := sample_terrain_height(x, z - eps)
	var hu := sample_terrain_height(x, z + eps)
	return Vector3(hl - hr, 2.0 * eps, hd - hu).normalized()


## Build the complete Martian horizon landscape:
##  - Graded flat outpost pad with exact H1/H2/H3 basement cutouts + BoxShape3D colliders
##  - Seamless radial concentric-ring terrain out to 2,654 m (near shadow-on + far shadow-off)
##  - Exact ConcavePolygonShape3D walkable physics collision out to ~394 m radius
##  - 3 MultiMeshInstance3D tiers (~1,560 total) of procedural angular fractured basalt rocks
static func build_landscape(parent: Node3D, regolith_mat: ShaderMaterial) -> Dictionary:
	var root := Node3D.new()
	root.name = "MarsLandscape"
	parent.add_child(root)

	# 1. Graded outpost pad with exact H1/H2/H3 basement cutouts (matches site_builder.gd)
	var pad_root := _build_graded_pad(root, regolith_mat)

	# 2. Concentric rectangle-to-circle horizon terrain mesh + walkable near collision
	var terrain_info := _build_horizon_terrain(root, regolith_mat)

	# 3. Instanced angular fractured basalt rocks, boulders & cobble fields
	var rocks_root := _build_basalt_rock_fields(root)

	return {
		"root": root,
		"terrain_mesh": terrain_info["near_mesh"],
		"terrain_far_mesh": terrain_info["far_mesh"],
		"pad_root": pad_root,
		"collision_body": terrain_info["collision_body"],
		"rocks_root": rocks_root,
		"height_fn": sample_terrain_height,
		"normal_fn": sample_terrain_normal,
		"pad_y": PAD_Y,
		"terrain_radius": TERRAIN_RADIUS,
		"recommended_camera_far": RECOMMENDED_CAMERA_FAR,
	}


# ---------------------------------------------------------------------------
# 1. FLAT GRADED OUTPOST PAD WITH EXACT H1/H2/H3 BASEMENT CUTOUTS
# ---------------------------------------------------------------------------

static func _build_graded_pad(root: Node3D, regolith_mat: ShaderMaterial) -> Node3D:
	var pad_root := Node3D.new()
	pad_root.name = "GradedOutpostPad"
	root.add_child(pad_root)

	var ground_yc := PAD_Y - PAD_SLAB_THICKNESS * 0.5 # -0.08 m (top=-0.02, bottom=-0.14)
	var slabs: Array = [
		# Full-width south & north aprons spanning [-54, +54]
		[
			Vector3(PAD_X_MAX - PAD_X_MIN, PAD_SLAB_THICKNESS, HAB_Z0 - PAD_Z_MIN),
			Vector3((PAD_X_MIN + PAD_X_MAX) * 0.5, ground_yc, (PAD_Z_MIN + HAB_Z0) * 0.5),
		],
		[
			Vector3(PAD_X_MAX - PAD_X_MIN, PAD_SLAB_THICKNESS, PAD_Z_MAX - HAB_Z1),
			Vector3((PAD_X_MIN + PAD_X_MAX) * 0.5, ground_yc, (HAB_Z1 + PAD_Z_MAX) * 0.5),
		],
	]

	var mid_zc := (HAB_Z0 + HAB_Z1) * 0.5
	var mid_dz := HAB_Z1 - HAB_Z0
	var x_strips: Array = [
		[PAD_X_MIN, -HAB_SPACING_X - HAB_HALF_X],
		[-HAB_SPACING_X + HAB_HALF_X, -HAB_HALF_X],
		[HAB_HALF_X, HAB_SPACING_X - HAB_HALF_X],
		[HAB_SPACING_X + HAB_HALF_X, PAD_X_MAX],
	]
	for s: Array in x_strips:
		var sx0: float = s[0]
		var sx1: float = s[1]
		slabs.append([
			Vector3(sx1 - sx0, PAD_SLAB_THICKNESS, mid_dz),
			Vector3((sx0 + sx1) * 0.5, ground_yc, mid_zc),
		])

	var pad_body := StaticBody3D.new()
	pad_body.name = "PadCollision"
	pad_body.collision_layer = 1
	pad_body.collision_mask = 0
	pad_root.add_child(pad_body)

	# Batch all 6 graded pad slabs into a single ArrayMesh (saves 5 draw calls x every shadow cascade)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for slab: Array in slabs:
		var sz: Vector3 = slab[0]
		var pos: Vector3 = slab[1]
		var bm := BoxMesh.new()
		bm.size = sz
		st.append_from(bm, 0, Transform3D(Basis.IDENTITY, pos))

		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = sz
		cs.shape = bs
		cs.position = pos
		pad_body.add_child(cs)

	var pad_mi := MeshInstance3D.new()
	pad_mi.name = "PadSlabBatched"
	pad_mi.mesh = st.commit()
	pad_mi.material_override = regolith_mat
	pad_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	pad_root.add_child(pad_mi)

	return pad_root


# ---------------------------------------------------------------------------
# 2. SEAMLESS RECTANGLE-TO-CIRCLE HORIZON TERRAIN & NEAR WALKABLE COLLISION
# ---------------------------------------------------------------------------

static func _compute_ring_distances() -> PackedFloat32Array:
	var dists := PackedFloat32Array()
	dists.resize(N_RINGS + 1)

	# Near walkable rings 0..RING_SPLIT: dense ~1.7 m spacing at pad edge -> ~8.5 m at 340 m
	# Quadratic progression: d(i) = a*i + b*i^2 with d(RING_SPLIT) = COLLISION_RING_DIST
	var a_near := 1.65
	var n_near := float(RING_SPLIT)
	var b_near := (COLLISION_RING_DIST - a_near * n_near) / (n_near * n_near)
	for i in range(RING_SPLIT + 1):
		var fi := float(i)
		dists[i] = a_near * fi + b_near * fi * fi

	# Far horizon rings RING_SPLIT..N_RINGS: smooth cubic stretch from 340 m out to TERRAIN_RADIUS
	var n_far := float(N_RINGS - RING_SPLIT)
	var slope_join := a_near + 2.0 * b_near * n_near # exact dd/di continuity at RING_SPLIT
	var rem := TERRAIN_RADIUS - COLLISION_RING_DIST
	var c1 := slope_join * n_far
	var c2 := 420.0
	var c3 := rem - c1 - c2
	for j in range(1, N_RINGS - RING_SPLIT + 1):
		var t := float(j) / n_far
		dists[RING_SPLIT + j] = COLLISION_RING_DIST + c1 * t + c2 * t * t + c3 * t * t * t

	return dists


static func _compute_pad_perimeter_points() -> PackedVector2Array:
	# Walk pad boundary [-54,+54] x [-24,+28] clockwise when viewed from +Y (+X right, +Z down):
	# NE (+54,+28) -> NW (-54,+28) -> SW (-54,-24) -> SE (+54,-24) -> back to NE
	var pts := PackedVector2Array()
	pts.resize(N_ANG)
	var idx := 0
	for i in range(N_ANG_X):
		var t := float(i) / float(N_ANG_X)
		pts[idx] = Vector2(lerpf(PAD_X_MAX, PAD_X_MIN, t), PAD_Z_MAX)
		idx += 1
	for i in range(N_ANG_Z):
		var t := float(i) / float(N_ANG_Z)
		pts[idx] = Vector2(PAD_X_MIN, lerpf(PAD_Z_MAX, PAD_Z_MIN, t))
		idx += 1
	for i in range(N_ANG_X):
		var t := float(i) / float(N_ANG_X)
		pts[idx] = Vector2(lerpf(PAD_X_MIN, PAD_X_MAX, t), PAD_Z_MIN)
		idx += 1
	for i in range(N_ANG_Z):
		var t := float(i) / float(N_ANG_Z)
		pts[idx] = Vector2(PAD_X_MAX, lerpf(PAD_Z_MIN, PAD_Z_MAX, t))
		idx += 1
	return pts


static func _build_horizon_terrain(root: Node3D, regolith_mat: ShaderMaterial) -> Dictionary:
	var ring_dists := _compute_ring_distances()
	var perim := _compute_pad_perimeter_points()

	var total_verts := (N_RINGS + 1) * N_ANG
	var verts := PackedVector3Array()
	verts.resize(total_verts)
	var normals := PackedVector3Array()
	normals.resize(total_verts)
	var uvs := PackedVector2Array()
	uvs.resize(total_verts)

	# Precompute radial ray directions & starting radii from pad center (0, 2)
	var ray_dirs := PackedVector2Array()
	var ray_r0 := PackedFloat32Array()
	ray_dirs.resize(N_ANG)
	ray_r0.resize(N_ANG)
	var pad_center := Vector2(PAD_CX, PAD_CZ)
	for k in range(N_ANG):
		var rel := perim[k] - pad_center
		var r0 := rel.length()
		ray_r0[k] = r0
		ray_dirs[k] = rel / maxf(r0, 0.0001)

	# Populate all concentric ring vertex positions & elevations
	for r_idx in range(N_RINGS + 1):
		var d := ring_dists[r_idx]
		var circle_t := _smoothstep(0.0, 260.0, d)
		var row_off := r_idx * N_ANG
		for k in range(N_ANG):
			var px: float
			var pz: float
			var py: float
			if r_idx == 0:
				px = perim[k].x
				pz = perim[k].y
				py = PAD_Y
			else:
				var r_start := ray_r0[k]
				var r_cur := lerpf(r_start + d, PAD_HX + d, circle_t)
				var dir := ray_dirs[k]
				px = PAD_CX + dir.x * r_cur
				pz = PAD_CZ + dir.y * r_cur
				py = sample_terrain_height(px, pz)
			verts[row_off + k] = Vector3(px, py, pz)
			uvs[row_off + k] = Vector2(px * 0.01, pz * 0.01)
			normals[row_off + k] = Vector3.ZERO

	# Accumulate smooth area-weighted vertex normals across the entire unified grid
	# (guarantees 100% seamless shading across the Near/Far mesh split and zero extra height calls!)
	for r_idx in range(N_RINGS):
		var row0 := r_idx * N_ANG
		var row1 := (r_idx + 1) * N_ANG
		for k in range(N_ANG):
			var k1 := (k + 1) % N_ANG
			var i00 := row0 + k
			var i10 := row1 + k
			var i11 := row1 + k1
			var i01 := row0 + k1

			var p00 := verts[i00]
			var p10 := verts[i10]
			var p11 := verts[i11]
			var p01 := verts[i01]

			# Godot CW front-face normal: (p2 - p0).cross(p1 - p0) points +Y UP
			var n1 := (p11 - p00).cross(p10 - p00)
			normals[i00] += n1
			normals[i10] += n1
			normals[i11] += n1

			var n2 := (p01 - p00).cross(p11 - p00)
			normals[i00] += n2
			normals[i11] += n2
			normals[i01] += n2

	for i in range(total_verts):
		if i < N_ANG:
			# Exact C1 vertical normal along the flat graded pad perimeter seam
			normals[i] = Vector3.UP
		else:
			var n := normals[i]
			normals[i] = n.normalized() if n.length_squared() > 1e-10 else Vector3.UP

	# Slice into:
	# - Near shadow-casting rings (0..SHADOW_RING_SPLIT, ~0..196 m, covers full 180 m sun CSM)
	# - Mid walkable non-shadow rings (SHADOW_RING_SPLIT..RING_SPLIT, ~196..434 m, encloses Starship pad)
	# - Far horizon non-shadow rings (RING_SPLIT..N_RINGS, 434..2,654 m)
	# Collision faces span the entire walkable 0..RING_SPLIT (0..~434 m radius) identically.
	var near_data := _slice_ring_mesh(verts, normals, uvs, 0, SHADOW_RING_SPLIT, true)
	var mid_data := _slice_ring_mesh(verts, normals, uvs, SHADOW_RING_SPLIT, RING_SPLIT, true)
	var far_data := _slice_ring_mesh(verts, normals, uvs, RING_SPLIT, N_RINGS, false)

	var near_mi := MeshInstance3D.new()
	near_mi.name = "TerrainNear"
	near_mi.mesh = near_data["mesh"]
	near_mi.material_override = regolith_mat
	near_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	root.add_child(near_mi)

	var mid_mi := MeshInstance3D.new()
	mid_mi.name = "TerrainMid"
	mid_mi.mesh = mid_data["mesh"]
	mid_mi.material_override = regolith_mat
	mid_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mid_mi)

	var far_mi := MeshInstance3D.new()
	far_mi.name = "TerrainFar"
	far_mi.mesh = far_data["mesh"]
	far_mi.material_override = regolith_mat
	# Far horizon terrain starts at ~434 m (> 180 m sun shadow max distance); skipping shadow pass
	# saves ~258k shadow-map triangles per frame across MarsSun + 2 sky fills for 144Hz FPS!
	far_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(far_mi)

	# Walkable physics collision covering the entire near+mid terrain out to ~434 m radius
	var all_col_faces := PackedVector3Array()
	all_col_faces.append_array(near_data["faces"])
	all_col_faces.append_array(mid_data["faces"])
	var col_body := StaticBody3D.new()
	col_body.name = "TerrainCollisionNear"
	col_body.collision_layer = 1
	col_body.collision_mask = 0
	var col_shape_node := CollisionShape3D.new()
	var concave := ConcavePolygonShape3D.new()
	concave.set_faces(all_col_faces)
	col_shape_node.shape = concave
	col_body.add_child(col_shape_node)
	root.add_child(col_body)

	return {
		"near_mesh": near_mi,
		"far_mesh": far_mi,
		"collision_body": col_body,
	}


static func _slice_ring_mesh(
	all_verts: PackedVector3Array,
	all_normals: PackedVector3Array,
	all_uvs: PackedVector2Array,
	r_start: int,
	r_end: int,
	build_collision_faces: bool
) -> Dictionary:
	var ring_count := r_end - r_start
	var v_count := (ring_count + 1) * N_ANG
	var sub_verts := PackedVector3Array()
	var sub_normals := PackedVector3Array()
	var sub_uvs := PackedVector2Array()
	sub_verts.resize(v_count)
	sub_normals.resize(v_count)
	sub_uvs.resize(v_count)

	for i in range(ring_count + 1):
		var src_off := (r_start + i) * N_ANG
		var dst_off := i * N_ANG
		for k in range(N_ANG):
			sub_verts[dst_off + k] = all_verts[src_off + k]
			sub_normals[dst_off + k] = all_normals[src_off + k]
			sub_uvs[dst_off + k] = all_uvs[src_off + k]

	var tri_count := ring_count * N_ANG * 2
	var indices := PackedInt32Array()
	indices.resize(tri_count * 3)
	var faces := PackedVector3Array()
	if build_collision_faces:
		faces.resize(tri_count * 3)

	var ptr := 0
	for i in range(ring_count):
		var row0 := i * N_ANG
		var row1 := (i + 1) * N_ANG
		for k in range(N_ANG):
			var k1 := (k + 1) % N_ANG
			var i00 := row0 + k
			var i10 := row1 + k
			var i11 := row1 + k1
			var i01 := row0 + k1

			indices[ptr] = i00
			indices[ptr + 1] = i10
			indices[ptr + 2] = i11
			indices[ptr + 3] = i00
			indices[ptr + 4] = i11
			indices[ptr + 5] = i01

			if build_collision_faces:
				var p00 := sub_verts[i00]
				var p10 := sub_verts[i10]
				var p11 := sub_verts[i11]
				var p01 := sub_verts[i01]
				faces[ptr] = p00
				faces[ptr + 1] = p10
				faces[ptr + 2] = p11
				faces[ptr + 3] = p00
				faces[ptr + 4] = p11
				faces[ptr + 5] = p01
			ptr += 6

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = sub_verts
	arrays[Mesh.ARRAY_NORMAL] = sub_normals
	arrays[Mesh.ARRAY_TEX_UV] = sub_uvs
	arrays[Mesh.ARRAY_INDEX] = indices

	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return {
		"mesh": mesh,
		"faces": faces,
	}


# ---------------------------------------------------------------------------
# 3. INSTANCED PROCEDURAL FRACTURED BASALT ROCKS, BOULDERS & COBBLE FIELDS
# ---------------------------------------------------------------------------

static func _is_rock_excluded(x: float, z: float, margin: float) -> bool:
	# 1. Strict exclusion across graded outpost pad (H1/H2/H3, EVA ramps, buried tunnels)
	if x >= PAD_X_MIN - margin and x <= PAD_X_MAX + margin and z >= PAD_Z_MIN - margin and z <= PAD_Z_MAX + margin:
		return true
	# 2. North EVA rover & exit corridor directly north of H1/H2/H3 airlock ramps
	if absf(x) < 28.0 + margin * 0.5 and z > PAD_Z_MAX and z < 52.0 + margin:
		return true
	# 3. Wave-2 East Solar Farm flat terrace reserve
	if x > 62.0 - margin and x < 126.0 + margin and z > -20.0 - margin and z < 28.0 + margin:
		return true
	# 4. Wave-2 West Reactor & ISRU drill pad reserve
	if x > -124.0 - margin and x < -64.0 + margin and z > -26.0 - margin and z < 20.0 + margin:
		return true
	# 5. Starship Landing Pad + ICON Project Olympus blast-deflector apron (r <= 48 m strictly rock-free)
	var sp_dx := x - STARSHIP_PAD_CX
	var sp_dz := z - STARSHIP_PAD_CZ
	var sp_excl := STARSHIP_ROCK_EXCLUSION_RADIUS + margin + 0.05
	if sp_dx * sp_dx + sp_dz * sp_dz <= sp_excl * sp_excl:
		return true
	# 6. 10 m-wide rock-free rover haul corridor from North outpost pad (50, 28) to Starship entry (160, 268)
	var ab := ROVER_HAUL_END - ROVER_HAUL_START
	var ab_len_sq := ab.length_squared()
	var ap_x := x - ROVER_HAUL_START.x
	var ap_z := z - ROVER_HAUL_START.y
	var seg_t := clampf((ap_x * ab.x + ap_z * ab.y) / ab_len_sq, 0.0, 1.0)
	var cx := ROVER_HAUL_START.x + ab.x * seg_t
	var cz := ROVER_HAUL_START.y + ab.y * seg_t
	var corr_r := ROVER_HAUL_HALF_WIDTH + margin * 0.5
	var cdx := x - cx
	var cdz := z - cz
	if cdx * cdx + cdz * cdz <= corr_r * corr_r:
		return true
	return false


static func _make_basalt_rock_material() -> StandardMaterial3D:
	# Fast 64x64 procedural vesicular Martian basalt albedo + bump->normal texture
	var sz := 64
	var alb := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(sz, sz, false, Image.FORMAT_L8)
	for iy in range(sz):
		for ix in range(sz):
			var u := float(ix) / float(sz)
			var v := float(iy) / float(sz)
			# Seamless periodic vesicular basalt grain + mineral fleck
			var ang_x := u * TAU
			var ang_y := v * TAU
			var n1 := 0.5 + 0.25 * sin(ang_x * 2.0 + sin(ang_y * 3.0)) + 0.25 * cos(ang_y * 2.0 - cos(ang_x * 3.0))
			var n2 := _hash21(float(ix) * 0.73 + 1.3, float(iy) * 0.73 + 7.9)
			var pit := 0.74 if n2 > 0.87 else 1.0
			var lum := clampf((0.80 + 0.16 * n1 + 0.08 * n2) * pit, 0.55, 1.0)
			alb.set_pixel(ix, iy, Color(lum, lum * 0.96, lum * 0.93, 1.0))
			var bh := clampf(0.32 + 0.42 * n1 + 0.26 * n2 - (0.30 if n2 > 0.87 else 0.0), 0.0, 1.0)
			bmp.set_pixel(ix, iy, Color(bh, bh, bh, 1.0))
	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(2.8)
	bmp.generate_mipmaps()

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.54, 0.43, 0.36) # neutral dusty basalt base, tinted per instance
	mat.albedo_texture = ImageTexture.create_from_image(alb)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bmp)
	mat.normal_scale = 0.62
	mat.uv1_triplanar = true
	mat.uv1_triplanar_sharpness = 3.5
	mat.uv1_scale = Vector3(2.4, 2.4, 2.4)
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.85
	mat.metallic = 0.0
	mat.metallic_specular = 0.28
	return mat


static func _generate_fractured_basalt_mesh(seed_val: int, stretch: Vector3, plane_count: int) -> ArrayMesh:
	# Build a subdiv-1 icosphere (42 verts, 80 crisp tris), then cleave with deterministic
	# planar fractures to create unmistakable sharp-edged angular volcanic basalt rocks!
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var phi := (1.0 + sqrt(5.0)) * 0.5
	var base_verts: Array[Vector3] = [
		Vector3(-1, phi, 0).normalized(), Vector3(1, phi, 0).normalized(),
		Vector3(-1, -phi, 0).normalized(), Vector3(1, -phi, 0).normalized(),
		Vector3(0, -1, phi).normalized(), Vector3(0, 1, phi).normalized(),
		Vector3(0, -1, -phi).normalized(), Vector3(0, 1, -phi).normalized(),
		Vector3(phi, 0, -1).normalized(), Vector3(phi, 0, 1).normalized(),
		Vector3(-phi, 0, -1).normalized(), Vector3(-phi, 0, 1).normalized(),
	]
	var tris: Array[Vector3i] = [
		Vector3i(0, 11, 5), Vector3i(0, 5, 1), Vector3i(0, 1, 7), Vector3i(0, 7, 10), Vector3i(0, 10, 11),
		Vector3i(1, 5, 9), Vector3i(5, 11, 4), Vector3i(11, 10, 2), Vector3i(10, 7, 6), Vector3i(7, 1, 8),
		Vector3i(3, 9, 4), Vector3i(3, 4, 2), Vector3i(3, 2, 6), Vector3i(3, 6, 8), Vector3i(3, 8, 9),
		Vector3i(4, 9, 5), Vector3i(2, 4, 11), Vector3i(6, 2, 10), Vector3i(8, 6, 7), Vector3i(9, 8, 1),
	]

	# Single midpoint subdivision -> 80 triangles, crisp angular polyhedral silhouette
	var mid_cache: Dictionary = {}
	var new_tris: Array[Vector3i] = []
	for t: Vector3i in tris:
		var a := t.x
		var b := t.y
		var c := t.z
		var ab := _ico_midpoint(base_verts, mid_cache, a, b)
		var bc := _ico_midpoint(base_verts, mid_cache, b, c)
		var ca := _ico_midpoint(base_verts, mid_cache, c, a)
		new_tris.append(Vector3i(a, ab, ca))
		new_tris.append(Vector3i(b, bc, ab))
		new_tris.append(Vector3i(c, ca, bc))
		new_tris.append(Vector3i(ab, bc, ca))
	tris = new_tris

	# Generate random basalt cleavage / fracture planes
	var planes: Array = []
	for _pi in range(plane_count):
		var n := Vector3(rng.randf_range(-1.0, 1.0), rng.randf_range(-0.85, 1.0), rng.randf_range(-1.0, 1.0))
		if n.length_squared() < 0.01:
			n = Vector3.UP
		n = n.normalized()
		var dist := rng.randf_range(0.56, 0.78)
		planes.append([n, dist])
	# Add a flattened seating plane near the bottom so rocks look deeply bedded in regolith
	planes.append([Vector3(0.0, -1.0, 0.0), 0.52])

	# Deform vertices by directional stretch, planar cleavage, and micro-fracture jitter
	var min_y := INF
	var max_y := -INF
	for i in range(base_verts.size()):
		var v := base_verts[i]
		for pl: Array in planes:
			var pn: Vector3 = pl[0]
			var pd: float = pl[1]
			var d := v.dot(pn)
			if d > pd:
				v -= pn * (d - pd) * 0.90
		var jitter := 1.0 + rng.randf_range(-0.045, 0.045)
		v = Vector3(v.x * stretch.x, v.y * stretch.y, v.z * stretch.z) * jitter
		base_verts[i] = v
		min_y = minf(min_y, v.y)
		max_y = maxf(max_y, v.y)

	# Shift vertically so y = 0 sits at ~28% height (embeds bottom cleanly into sloped regolith)
	var y_shift := lerpf(min_y, max_y, 0.28)
	for i in range(base_verts.size()):
		base_verts[i].y -= y_shift

	# Assemble faceted per-triangle ArrayMesh with outward-verified CW winding + top-dust vertex color
	var out_verts := PackedVector3Array()
	var out_normals := PackedVector3Array()
	var out_colors := PackedColorArray()
	out_verts.resize(tris.size() * 3)
	out_normals.resize(tris.size() * 3)
	out_colors.resize(tris.size() * 3)

	var vi := 0
	for t: Vector3i in tris:
		var p0 := base_verts[t.x]
		var p1 := base_verts[t.y]
		var p2 := base_verts[t.z]
		var center := (p0 + p1 + p2) * (1.0 / 3.0)
		# Godot CW front-face normal is (p2 - p0).cross(p1 - p0)
		var fn := (p2 - p0).cross(p1 - p0)
		if fn.dot(center) < 0.0:
			var tmp := p1
			p1 = p2
			p2 = tmp
			fn = -fn
		fn = fn.normalized() if fn.length_squared() > 1e-10 else Vector3.UP

		# Settled Martian ferric dust on upward-facing facets; dark weathered basalt on vertical/underside faces
		var top_dust := _smoothstep(0.28, 0.85, fn.y)
		var col := Color(0.64, 0.61, 0.60).lerp(Color(1.0, 0.83, 0.70), top_dust)

		out_verts[vi] = p0
		out_verts[vi + 1] = p1
		out_verts[vi + 2] = p2
		out_normals[vi] = fn
		out_normals[vi + 1] = fn
		out_normals[vi + 2] = fn
		out_colors[vi] = col
		out_colors[vi + 1] = col
		out_colors[vi + 2] = col
		vi += 3

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = out_verts
	arrays[Mesh.ARRAY_NORMAL] = out_normals
	arrays[Mesh.ARRAY_COLOR] = out_colors

	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func _ico_midpoint(verts: Array[Vector3], cache: Dictionary, a: int, b: int) -> int:
	var lo := mini(a, b)
	var hi := maxi(a, b)
	var key := (lo << 16) | hi
	if cache.has(key):
		return int(cache[key])
	var mid := (verts[a] + verts[b]).normalized()
	var idx := verts.size()
	verts.append(mid)
	cache[key] = idx
	return idx


static func _build_basalt_rock_fields(root: Node3D) -> Node3D:
	var rocks_root := Node3D.new()
	rocks_root.name = "BasaltRockFields"
	root.add_child(rocks_root)

	var basalt_mat := _make_basalt_rock_material()

	# 3 distinct angular fractured basalt archetypes
	var mesh_cobble := _generate_fractured_basalt_mesh(104729, Vector3(1.18, 0.64, 0.96), 7) # slabby tabular cobble
	var mesh_boulder := _generate_fractured_basalt_mesh(224737, Vector3(1.06, 0.86, 0.92), 8) # blocky angular boulder
	var mesh_outcrop := _generate_fractured_basalt_mesh(350377, Vector3(1.32, 0.78, 1.05), 9) # dramatic ventifact outcrop

	var rng := RandomNumberGenerator.new()
	rng.seed = 4207183

	# Tier 1: Cobbles & pebbles (960 instances, NO shadow casting for 144Hz FPS!)
	_scatter_rock_tier(
		rocks_root,
		"BasaltCobbles",
		mesh_cobble,
		basalt_mat,
		rng,
		960,
		26.0,
		142.0,
		0.11,
		0.29,
		2.0,
		false,
		165.0
	)

	# Tier 2: Knee-to-waist-high angular boulders (490 instances, crisp shadows!)
	_scatter_rock_tier(
		rocks_root,
		"BasaltBoulders",
		mesh_boulder,
		basalt_mat,
		rng,
		490,
		34.0,
		245.0,
		0.34,
		0.88,
		4.0,
		true,
		340.0
	)

	# Tier 3: Large weathered outcrop rocks (130 instances, biased toward rims/ridges, crisp shadows!)
	_scatter_rock_tier(
		rocks_root,
		"BasaltOutcrops",
		mesh_outcrop,
		basalt_mat,
		rng,
		130,
		58.0,
		360.0,
		1.05,
		2.45,
		6.5,
		true,
		580.0
	)

	return rocks_root


static func _scatter_rock_tier(
	parent: Node3D,
	tier_name: String,
	mesh: ArrayMesh,
	mat: Material,
	rng: RandomNumberGenerator,
	target_count: int,
	min_r: float,
	max_r: float,
	min_scale: float,
	max_scale: float,
	excl_margin: float,
	cast_shadows: bool,
	vis_range_end: float
) -> MultiMeshInstance3D:
	var transforms: Array[Transform3D] = []
	var colors: Array[Color] = []
	transforms.resize(target_count)
	colors.resize(target_count)

	var placed := 0
	var attempts := 0
	var max_attempts := target_count * 12

	while placed < target_count and attempts < max_attempts:
		attempts += 1
		var ang := rng.randf() * TAU
		# Slightly denser near-field distribution (sqrt biased inward)
		var u := pow(rng.randf(), 0.74)
		var rad := lerpf(min_r, max_r, u)
		var x := cos(ang) * rad
		var z := sin(ang) * rad

		if _is_rock_excluded(x, z, excl_margin):
			continue

		# Geological patch clustering: rocks naturally concentrate in basalt lag fields & rocky ridges
		var cluster := _vnoise(x * 0.032 + 11.4, z * 0.032 - 6.8)
		if rng.randf() > 0.24 + 0.76 * cluster:
			continue

		var y := sample_terrain_height(x, z)
		var n := sample_terrain_normal(x, z, 0.75)

		# Slightly align rock seating to terrain slope + natural random roll/yaw
		var sc_base := lerpf(min_scale, max_scale, pow(rng.randf(), 1.65))
		var sc := Vector3(
			sc_base * rng.randf_range(0.82, 1.24),
			sc_base * rng.randf_range(0.72, 1.16),
			sc_base * rng.randf_range(0.82, 1.24)
		)
		var yaw := rng.randf() * TAU
		var tilt_x := rng.randf_range(-0.22, 0.22)
		var tilt_z := rng.randf_range(-0.22, 0.22)
		var up_vec := n.lerp(Vector3.UP, 0.55).normalized()
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var right := up_vec.cross(fwd).normalized()
		fwd = right.cross(up_vec).normalized()
		var basis := Basis(right, up_vec, fwd)
		basis = basis.rotated(right, tilt_x).rotated(fwd, tilt_z).scaled(sc)

		# Seat slightly deeper on steeper slopes so zero rocks ever overhang or float
		var slope_sink := (1.0 - clampf(n.y, 0.0, 1.0)) * sc_base * 0.45
		var pos := Vector3(x, y - slope_sink, z)

		# Natural dark volcanic basalt -> dust-mantled ochre basalt variation
		var tint_t := rng.randf()
		var c_dark := Color(0.46, 0.43, 0.42)
		var c_rust := Color(0.88, 0.68, 0.56)
		var inst_col := c_dark.lerp(c_rust, tint_t * 0.85) * rng.randf_range(0.86, 1.08)

		transforms[placed] = Transform3D(basis, pos)
		colors[placed] = inst_col
		placed += 1

	# When shadow casting is enabled on wide-radius tiers, split at 145 m so distant boulders
	# beyond the directional shadow range skip all directional shadow passes (zero visual change).
	if cast_shadows and max_r > 155.0:
		const ROCK_SHADOW_CUTOFF_SQ := 145.0 * 145.0
		var near_xfs: Array[Transform3D] = []
		var near_cols: Array[Color] = []
		var far_xfs: Array[Transform3D] = []
		var far_cols: Array[Color] = []
		for i in range(placed):
			var p := transforms[i].origin
			if p.x * p.x + p.z * p.z <= ROCK_SHADOW_CUTOFF_SQ:
				near_xfs.append(transforms[i])
				near_cols.append(colors[i])
			else:
				far_xfs.append(transforms[i])
				far_cols.append(colors[i])
		var near_mmi := _make_rock_multimesh(parent, tier_name, mesh, mat, near_xfs, near_cols, true, vis_range_end)
		if not far_xfs.is_empty():
			_make_rock_multimesh(parent, tier_name + "Far", mesh, mat, far_xfs, far_cols, false, vis_range_end)
		return near_mmi

	return _make_rock_multimesh(parent, tier_name, mesh, mat, transforms.slice(0, placed), colors.slice(0, placed), cast_shadows, vis_range_end)


static func _make_rock_multimesh(
	parent: Node3D,
	tier_name: String,
	mesh: ArrayMesh,
	mat: Material,
	transforms: Array[Transform3D],
	colors: Array[Color],
	cast_shadows: bool,
	vis_range_end: float
) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
		mm.set_instance_color(i, colors[i])

	var mmi := MultiMeshInstance3D.new()
	mmi.name = tier_name
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = (
		GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if cast_shadows
		else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	)
	mmi.visibility_range_end = vis_range_end
	mmi.visibility_range_end_margin = vis_range_end * 0.14
	mmi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	parent.add_child(mmi)
	return mmi


# ---------------------------------------------------------------------------
# FAST DETERMINISTIC PURE-MATH NOISE HELPERS (zero allocations)
# ---------------------------------------------------------------------------

static func _smoothstep(edge0: float, edge1: float, x: float) -> float:
	var t := clampf((x - edge0) / (edge1 - edge0), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


static func _hash21(px: float, pz: float) -> float:
	var hx := fposmod(px * 127.1 + pz * 311.7, 1024.0)
	var v := sin(hx) * 43758.5453123
	return v - floorf(v)


static func _vnoise(px: float, pz: float) -> float:
	var ix := floorf(px)
	var iz := floorf(pz)
	var fx := px - ix
	var fz := pz - iz
	var ux := fx * fx * (3.0 - 2.0 * fx)
	var uz := fz * fz * (3.0 - 2.0 * fz)
	var a := _hash21(ix, iz)
	var b := _hash21(ix + 1.0, iz)
	var c := _hash21(ix, iz + 1.0)
	var d := _hash21(ix + 1.0, iz + 1.0)
	return lerpf(lerpf(a, b, ux), lerpf(c, d, ux), uz)


static func _fbm2(px: float, pz: float) -> float:
	var s := 0.62 * _vnoise(px, pz)
	var rx := (0.80 * px - 0.60 * pz) * 2.07 + 13.1
	var rz := (0.60 * px + 0.80 * pz) * 2.07 + 7.7
	s += 0.38 * _vnoise(rx, rz)
	return s


static func _fbm3(px: float, pz: float) -> float:
	var s := 0.54 * _vnoise(px, pz)
	var rx1 := (0.80 * px - 0.60 * pz) * 2.07 + 13.1
	var rz1 := (0.60 * px + 0.80 * pz) * 2.07 + 7.7
	s += 0.29 * _vnoise(rx1, rz1)
	var rx2 := (0.80 * rx1 - 0.60 * rz1) * 2.09 + 5.3
	var rz2 := (0.60 * rx1 + 0.80 * rz1) * 2.09 + 17.9
	s += 0.17 * _vnoise(rx2, rz2)
	return s
