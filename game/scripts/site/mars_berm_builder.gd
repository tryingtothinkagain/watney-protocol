class_name MarsBermBuilder
extends RefCounted
## Ultra-quality procedural Martian bulldozed regolith berm & earthwork builder.
##
## Builds seamless, organic wind-weathered Martian regolith berms that melt into
## mars_regolith.gdshader with ZERO hard geometric creases:
##  1. Starship Blast Containment Berm + Overlapping Outer Shadow Baffle Chicane:
##     - Preserves 100% 360-deg zero-LOS-leak containment (direct AND oblique Raptor plume rays!),
##       opening a clean +22 deg ENE rover cargo breach (~13.4 m at crest) shielded by an overlapping
##       [-10.1 .. +54.1 deg] outer shadow baffle berm with a 9.45 m flat drive-around chicane aisle!
##     - Inner toe r = 21.40 m clears r = 20.625 m olympus_printed_baffles.glb cleanly;
##       main outer toe r = 32.35 m clears West Pad-Rim Cryo Valve Skid (r = 33.5 m);
##       outer baffle sits at r = 41.80..51.60 m (crest h >= 3.15 m).
##     - 14-station curved concave parabolic scree foot aprons hugging exact height_fn(x, z) at every vertex,
##       walkable Layer-1 trimesh collision on both berms, and Raptor heat-sintered inner blast crust (COLOR.g).
##  2. 3 NASA FSP Nuclear Reactor Conical Regolith Shield Berms:
##     - Preserves exact pit liner clearance (r >= 1.66 m), crest support for all 4 guy-strut anchor pads
##       (r = 3.35 m, h >= 2.62 m), west-facing (-X) robotic access dip, and East-SE PMAD skid clearance.
##  3. Restrained berm-toe angular basalt cobbles (1 lean MultiMeshInstance3D per complex, shadow OFF)
##     + solid Layer-1 StaticBody3D colliders.
##
## Draw-call budget: <= 4 draw calls total across BOTH Starship and all 3 FSP berms!

const BERM_SHADER_PATH: String = "res://shaders/mars_berm.gdshader"
const ROCK_GLB_PATH: String = "res://assets/terrain/rocks/mars_basalt_rocks.glb"
const ROCK_SHADER_PATH: String = "res://shaders/mars_rock.gdshader"
const NASA_ALBEDO_PATH: String = "res://assets/terrain/arcadia_hirise_albedo.jpg"
const NASA_SFS_NORMAL_PATH: String = "res://assets/terrain/arcadia_hirise_sfs_normal.png"
const PBR_DIR: String = "res://assets/terrain/pbr/"

const STARSHIP_BERM_INNER_TOE_R: float = 21.40
const STARSHIP_BERM_CREST_R: float = 26.55
const STARSHIP_BERM_OUTER_TOE_R: float = 32.35
const STARSHIP_BERM_HEIGHT_M: float = 3.10
# Baffled ENE (+22 deg) rover exit chicane + overlapping outer shadow baffle berm (0 direct/oblique LOS leaks!)
const STARSHIP_BREACH_ANG_DEG: float = 22.0
const STARSHIP_BREACH_HALF_OUTER: float = 0.255   # +/-14.61 deg -> ~13.4 m clear breach at crest r = 26.55 m
const STARSHIP_BAFFLE_HALF: float = 0.56          # +/-32.09 deg -> [-10.1 .. +54.1 deg], >4 deg double-wall full-height overlap!
const STARSHIP_BAFFLE_INNER_TOE_R: float = 41.80  # 9.45 m flat rover drive-around chicane aisle [32.35 .. 41.80 m]
const STARSHIP_BAFFLE_CREST_R: float = 46.30
const STARSHIP_BAFFLE_OUTER_TOE_R: float = 51.60
const STARSHIP_BAFFLE_HEIGHT_M: float = 3.15
const STARSHIP_CHICANE_LANE_R: float = 37.10

static var _cached_berm_mat: ShaderMaterial = null
static var _cached_cobble_mesh: Mesh = null
static var _cached_cobble_mat: Material = null
static var _cobble_attempted: bool = false
static var _tex_cache: Dictionary = {}


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

## Builds the Starship main blast containment berm (with baffled +22 deg ENE rover exit breach)
## + overlapping curved outer shadow baffle berm ([-10.1..+54.1 deg], 9.45 m drive-around chicane aisle),
## batched into 1 high-res ArrayMesh + 1 toe-cobble MultiMeshInstance3D + walkable Layer-1 trimesh collider.
static func build_starship_blast_berms(
	parent: Node3D,
	pad_center: Vector3,
	height_fn: Callable,
	rocks_glb_meshes: Array = [],
	berm_root_name: String = "StarshipBlastBerms",
	trimesh_col_name: String = "StarshipBermTrimesh",
	seed_offset: int = 0
) -> Node3D:
	var root := Node3D.new()
	root.name = berm_root_name
	parent.add_child(root)

	var base_mat := get_berm_material()
	var berm_mat: ShaderMaterial = base_mat.duplicate() as ShaderMaterial if base_mat != null else null
	if berm_mat != null:
		berm_mat.set_shader_parameter("blast_center_xz", Vector2(pad_center.x, pad_center.z))

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)

	var breach_ang := deg_to_rad(STARSHIP_BREACH_ANG_DEG)
	var wall_start := breach_ang + STARSHIP_BREACH_HALF_OUTER
	var wall_span := TAU - 2.0 * STARSHIP_BREACH_HALF_OUTER

	# 14-station curved profile for Main Blast Containment Berm:
	# - Inner toe r = 21.40 m clears r = 20.625 m olympus_printed_baffles by +0.78 m all around!
	# - Broad crest crown r = 26.05..27.05 m at h = 3.10 m supports perimeter marker strobes
	# - Gentle walkable ~30-35 deg flanks tapering seamlessly to outer scree toe r = 32.35 m
	#   (strictly clear of Sabatier Pad-Rim Cryo Valve Skid at r = 33.5 m West!)
	var main_prof_r: Array[float] = [
		21.40, 22.05, 22.85, 23.70, 24.55, 25.35, 26.05,
		27.05, 27.80, 28.70, 29.65, 30.60, 31.50, 32.35,
	]
	var main_prof_h: Array[float] = [
		0.0, 0.06, 0.21, 0.42, 0.65, 0.86, 1.0,
		1.0, 0.86, 0.65, 0.42, 0.21, 0.06, 0.0,
	]
	var main_prof_blast: Array[float] = [
		0.25, 0.62, 0.88, 1.00, 1.00, 0.92, 0.62,
		0.24, 0.08, 0.0, 0.0, 0.0, 0.0, 0.0,
	]

	var cobble_spots: Array[Dictionary] = []
	_append_arc_berm(
		st, pad_center, height_fn,
		wall_start, wall_span, 128,
		main_prof_r, main_prof_h, main_prof_blast,
		STARSHIP_BERM_HEIGHT_M, 3.5, 701 + seed_offset, true, cobble_spots
	)

	# 14-station curved profile for Overlapping Outer Shadow Baffle Chicane ([-10.1..+54.1 deg]):
	# - Inner toe r = 41.80 m leaves a flat 9.45 m rover drive-around chicane aisle outside r = 32.35 m!
	# - Broad crest crown r = 45.80..46.80 m at h = 3.15 m overlaps primary berm full-height ends by >4.1 deg each side!
	# - Outer parabolic scree foot apron tapers seamlessly to r = 51.60 m (clear South of Z = +355 Pad 2 cryo branch!)
	var baffle_start := breach_ang - STARSHIP_BAFFLE_HALF
	var baffle_span := 2.0 * STARSHIP_BAFFLE_HALF
	var baffle_prof_r: Array[float] = [
		41.80, 42.35, 43.00, 43.75, 44.50, 45.20, 45.80,
		46.80, 47.45, 48.20, 49.00, 49.85, 50.70, 51.60,
	]
	var baffle_prof_blast: Array[float] = [
		0.20, 0.52, 0.78, 0.92, 0.92, 0.82, 0.48,
		0.15, 0.04, 0.0, 0.0, 0.0, 0.0, 0.0,
	]
	_append_arc_berm(
		st, pad_center, height_fn,
		baffle_start, baffle_span, 48,
		baffle_prof_r, main_prof_h, baffle_prof_blast,
		STARSHIP_BAFFLE_HEIGHT_M, 3.2, 919 + seed_offset, true, cobble_spots
	)

	st.generate_normals()
	var berm_mesh := st.commit()

	var mi := MeshInstance3D.new()
	mi.name = berm_root_name + "Mesh"
	mi.mesh = berm_mesh
	mi.material_override = berm_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	root.add_child(mi)

	# Walkable Layer-1 ConcavePolygonShape3D trimesh collider directly from both berms, leaving the entire
	# +22 deg ENE breach opening & 9.45 m curved chicane drive-around aisle 100% unobstructed!
	_add_starship_berm_trimesh_collider(root, berm_mesh, trimesh_col_name)

	# Restrained berm-toe angular basalt cobbles (1 lean MultiMeshInstance3D, shadow OFF)
	_build_toe_cobbles(root, berm_root_name + "Cobbles", cobble_spots, rocks_glb_meshes, 4211 + seed_offset)

	# Attach lightweight sky/haze uniform sync node so berm haze tracks MarsClock automatically
	_attach_atmo_sync(root, berm_mat)
	return root


## Builds all 3 NASA FSP nuclear reactor conical regolith shielding berms batched into
## 1 high-res ArrayMesh + 1 toe-cobble MultiMeshInstance3D + Layer-1 ring colliders.
## Accepts Array of Vector3(wx, gy, wz) OR Vector2(wx, wz) reactor world centers.
static func build_fsp_reactor_berms(
	parent: Node3D,
	reactor_centers: Array,
	height_fn: Callable,
	rocks_glb_meshes: Array = []
) -> Node3D:
	var root := Node3D.new()
	root.name = "FSPReactorBerms"
	parent.add_child(root)

	var berm_mat := get_berm_material()

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)

	# 14-station conical shield berm profile:
	#  - Inner toe r = 1.66 m clears 1.62 m reactor pit liner cleanly
	#  - Broad flat-crowned crest r = 2.92..3.72 m at h >= 2.64 m firmly anchors all 4 guy-strut pads (r=3.35, y=2.55)
	#  - Outer parabolic scree foot apron flares organically to r = 8.20 m (tucked cleanly to 5.40 m on East-SE PMAD side!)
	var fsp_prof_r: Array[float] = [
		1.66, 1.80, 2.02, 2.28, 2.54, 2.76, 2.94,
		3.70, 4.02, 4.68, 5.48, 6.38, 7.32, 8.28,
	]
	var fsp_prof_h: Array[float] = [
		0.0, 0.08, 0.24, 0.48, 0.74, 0.93, 1.0,
		1.0, 0.89, 0.64, 0.37, 0.17, 0.055, 0.0,
	]

	var cobble_spots: Array[Dictionary] = []
	for idx in range(reactor_centers.size()):
		var c_raw: Variant = reactor_centers[idx]
		var cx: float
		var cz: float
		var cy: float
		if c_raw is Vector3:
			var v3 := c_raw as Vector3
			cx = v3.x
			cz = v3.z
			cy = v3.y
		elif c_raw is Vector2:
			var v2 := c_raw as Vector2
			cx = v2.x
			cz = v2.y
			cy = float(height_fn.call(cx, cz))
		else:
			continue

		var center_v3 := Vector3(cx, cy, cz)
		_append_fsp_cone_berm(
			st, center_v3, height_fn,
			64, fsp_prof_r, fsp_prof_h,
			2.68, 101 + idx * 53, cobble_spots
		)
		_add_fsp_berm_colliders(root, center_v3, idx)

	st.generate_normals()
	var berm_mesh := st.commit()

	var mi := MeshInstance3D.new()
	mi.name = "FSPReactorBermsMesh"
	mi.mesh = berm_mesh
	mi.material_override = berm_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	root.add_child(mi)

	_build_toe_cobbles(root, "FSPBermCobbles", cobble_spots, rocks_glb_meshes, 8821)
	_attach_atmo_sync(root, berm_mat)
	return root


## Returns a cached ShaderMaterial using mars_berm.gdshader with 1:1 ground CC0 PBR & HiRISE textures bound.
static func get_berm_material() -> ShaderMaterial:
	if _cached_berm_mat != null:
		return _cached_berm_mat

	var sh := load(BERM_SHADER_PATH) as Shader
	if sh == null:
		push_warning("MarsBermBuilder: mars_berm.gdshader not found at %s" % BERM_SHADER_PATH)
		return null

	var mat := ShaderMaterial.new()
	mat.shader = sh

	var alb_tex := _load_tex_direct(NASA_ALBEDO_PATH)
	var sfs_tex := _load_tex_direct(NASA_SFS_NORMAL_PATH)
	var sand_alb := _load_tex_direct(PBR_DIR + "sand_ripples_albedo.jpg")
	var sand_nrm := _load_tex_direct(PBR_DIR + "sand_ripples_normal.png")
	var sand_rah := _load_tex_direct(PBR_DIR + "sand_ripples_rough_ao_height.png")
	var grav_alb := _load_tex_direct(PBR_DIR + "gravel_regolith_albedo.jpg")
	var grav_nrm := _load_tex_direct(PBR_DIR + "gravel_regolith_normal.png")
	var grav_rah := _load_tex_direct(PBR_DIR + "gravel_regolith_rough_ao_height.png")
	var bas_alb := _load_tex_direct(PBR_DIR + "basalt_rock_albedo.jpg")
	var bas_nrm := _load_tex_direct(PBR_DIR + "basalt_rock_normal.png")
	var bas_rah := _load_tex_direct(PBR_DIR + "basalt_rock_rough_ao_height.png")

	if alb_tex != null:
		mat.set_shader_parameter("hirise_albedo_tex", alb_tex)
		mat.set_shader_parameter("has_hirise_albedo", true)
		mat.set_shader_parameter("hirise_world_size", 8192.0)
	if sfs_tex != null:
		mat.set_shader_parameter("hirise_sfs_normal_tex", sfs_tex)
		mat.set_shader_parameter("has_hirise_sfs_normal", true)

	var has_pbr := (
		sand_alb != null and sand_nrm != null and sand_rah != null
		and grav_alb != null and grav_nrm != null and grav_rah != null
	)
	if has_pbr:
		mat.set_shader_parameter("sand_albedo_tex", sand_alb)
		mat.set_shader_parameter("sand_normal_tex", sand_nrm)
		mat.set_shader_parameter("sand_rah_tex", sand_rah)
		mat.set_shader_parameter("gravel_albedo_tex", grav_alb)
		mat.set_shader_parameter("gravel_normal_tex", grav_nrm)
		mat.set_shader_parameter("gravel_rah_tex", grav_rah)
		mat.set_shader_parameter("has_pbr_detail", true)

	if bas_alb != null and bas_nrm != null and bas_rah != null:
		mat.set_shader_parameter("basalt_albedo_tex", bas_alb)
		mat.set_shader_parameter("basalt_normal_tex", bas_nrm)
		mat.set_shader_parameter("basalt_rah_tex", bas_rah)
		mat.set_shader_parameter("has_basalt_detail", true)

	mat.set_shader_parameter("haze_start", 380.0)
	mat.set_shader_parameter("haze_end", 9600.0)
	_cached_berm_mat = mat
	return _cached_berm_mat


# ---------------------------------------------------------------------------
# HIGH-RESOLUTION ORGANIC BULLDOZED BERM MESH BUILDERS
# ---------------------------------------------------------------------------

static func _append_closed_ring_berm(
	st: SurfaceTool,
	pad_center: Vector3,
	height_fn: Callable,
	segs: int,
	prof_r: Array[float],
	prof_h: Array[float],
	prof_blast: Array[float],
	base_height: float,
	seed_val: int,
	emit_cobbles: bool,
	cobble_spots: Array[Dictionary]
) -> void:
	## Seamless 360-deg periodic closed ring berm using (cos, sin) noise so 0/360 deg join has ZERO crease!
	var n_prof := prof_r.size()
	var rings_pos: Array = []
	var rings_col: Array = []
	var rings_uv: Array = []
	var fseed := float(seed_val) * 0.137

	for i in range(segs + 1):
		var idx_wrap := i % segs
		var u := float(i) / float(segs)
		var ang := float(idx_wrap) * TAU / float(segs)
		var ca := cos(ang)
		var sa := sin(ang)

		# Periodic organic crest undulation (strictly >= 1.0 -> full 360-deg containment height!)
		var crest_undul := 1.0 + 0.042 * _fbm2(ca * 2.6 + fseed, sa * 2.6 - fseed) + 0.025 * sin(ang * 11.0 + fseed)
		crest_undul = maxf(crest_undul, 1.0)
		# Keep outer toe wobble gently tucked near West (-X) Pad-Rim Cryo Valve Skid (+146.5, +300)
		var west_tuck := clampf((-ca - 0.80) / 0.20, 0.0, 1.0)
		var toe_wobble_out := (_fbm2(ca * 4.2 + fseed * 1.9, sa * 4.2 + 6.4) - 0.5) * 0.90 * (1.0 - 0.75 * west_tuck)
		var toe_wobble_in := (_fbm2(ca * 3.8 - fseed * 1.3, sa * 3.8 + 1.8) - 0.5) * 0.28

		var r_pts: Array[Vector3] = []
		var r_cols: Array[Color] = []
		var r_uvs: Array[Vector2] = []
		r_pts.resize(n_prof)
		r_cols.resize(n_prof)
		r_uvs.resize(n_prof)

		for p in range(n_prof):
			var base_r := prof_r[p]
			var hf := prof_h[p]
			var is_outer := p >= 7
			var is_toe := (p == 0 or p == n_prof - 1)

			var r_cur := base_r
			if is_outer:
				var out_frac := float(p - 7) / float(n_prof - 8)
				r_cur += toe_wobble_out * (0.25 + 0.75 * out_frac) - 0.35 * west_tuck * out_frac
			else:
				var in_frac := float(6 - p) / 6.0
				r_cur += maxf(toe_wobble_in, 0.0) * in_frac * 0.5

			var flank_env := sin(hf * PI)
			var gully_wave := _fbm2(ca * 10.5 + fseed + (3.1 if is_outer else 9.7), sa * 10.5 + float(p) * 0.22)
			var rill_carve := (gully_wave - 0.52) * 0.16 * flank_env
			var micro_lump := (_vnoise(ca * 16.0 + fseed, sa * 16.0 + float(p) * 0.9) - 0.5) * 0.05

			var wx := pad_center.x + ca * r_cur
			var wz := pad_center.z + sa * r_cur
			var local_gy := float(height_fn.call(wx, wz)) - pad_center.y

			var py: float
			if is_toe:
				py = local_gy - 0.16 # tangentially buried skirt toe hugging local regolith
			else:
				py = local_gy + base_height * hf * crest_undul + rill_carve + micro_lump
				if p == 6 or p == 7:
					py = maxf(py, local_gy + base_height)

			var norm_h := 0.0 if is_toe else clampf(hf, 0.0, 1.0)
			var blast_v := prof_blast[p]
			var gully_ao := clampf(0.55 + (gully_wave - 0.35) * 0.95, 0.15, 1.0)
			if hf > 0.85 or is_toe:
				gully_ao = lerpf(gully_ao, 1.0, 0.65)

			r_pts[p] = Vector3(ca * r_cur, py, sa * r_cur)
			r_cols[p] = Color(norm_h, blast_v, gully_ao, 1.0)
			r_uvs[p] = Vector2(u * 24.0, float(p) / float(n_prof - 1))

		rings_pos.append(r_pts)
		rings_col.append(r_cols)
		rings_uv.append(r_uvs)

		if emit_cobbles and i < segs and (i % 4 == 0) and west_tuck < 0.3:
			var cp := 11 if (i % 2 == 0) else 12
			var v_loc: Vector3 = r_pts[cp]
			cobble_spots.append({
				"pos": v_loc,
				"world_x": pad_center.x + v_loc.x,
				"world_z": pad_center.z + v_loc.z,
				"out_dir": Vector2(ca, sa),
				"scale_mul": 0.92 if cp == 12 else 0.70,
			})

	for i in range(segs):
		var p0: Array[Vector3] = rings_pos[i]
		var p1: Array[Vector3] = rings_pos[i + 1]
		var c0: Array[Color] = rings_col[i]
		var c1: Array[Color] = rings_col[i + 1]
		var u0: Array[Vector2] = rings_uv[i]
		var u1: Array[Vector2] = rings_uv[i + 1]
		for p in range(n_prof - 1):
			_emit_quad_cw(st, p0[p], p0[p + 1], p1[p + 1], p1[p], c0[p], c0[p + 1], c1[p + 1], c1[p], u0[p], u0[p + 1], u1[p + 1], u1[p])


static func _append_arc_berm(
	st: SurfaceTool,
	pad_center: Vector3,
	height_fn: Callable,
	ang_start: float,
	ang_span: float,
	arc_segs: int,
	prof_r: Array[float],
	prof_h: Array[float],
	prof_blast: Array[float],
	base_height: float,
	end_taper_segs: float,
	seed_val: int,
	emit_cobbles: bool,
	cobble_spots: Array[Dictionary]
) -> void:
	var n_prof := prof_r.size()
	var rings_pos: Array = []
	var rings_col: Array = []
	var rings_uv: Array = []
	var fseed := float(seed_val) * 0.137

	for i in range(arc_segs + 1):
		var u := float(i) / float(arc_segs)
		var ang := ang_start + u * ang_span
		var ca := cos(ang)
		var sa := sin(ang)

		# Smooth ramped bulldozed earth ends tapering all the way down to 0 at gateway edges (ZERO hard cut end-caps!)
		var edge_dist := minf(float(i), float(arc_segs - i))
		var end_t := _smoothstep(0.0, end_taper_segs, edge_dist)
		var h_end := end_t

		# Organic excavator-pushed crest undulation (strictly >= 1.0 across full-height interior so shielding never drops!)
		var crest_undul := 1.0 + (0.045 * _fbm2(ang * 5.2 + fseed, 2.7) + 0.032 * sin(ang * 13.0 + fseed)) * end_t
		crest_undul = maxf(crest_undul, 1.0)
		# Keep outer toe wobble gently tucked near West (-X) Pad-Rim Cryo Valve Skid (r = 33.5 m) & inside chicane aisle!
		var west_tuck := clampf((-ca - 0.80) / 0.20, 0.0, 1.0)
		var toe_wobble_out := (_fbm2(ang * 8.5 + fseed * 1.9, 6.4) - 0.5) * 0.85 * end_t * (1.0 - 0.75 * west_tuck)
		var toe_wobble_in := (_fbm2(ang * 7.2 - fseed * 1.3, 1.8) - 0.5) * 0.30 * end_t

		var r_pts: Array[Vector3] = []
		var r_cols: Array[Color] = []
		var r_uvs: Array[Vector2] = []
		r_pts.resize(n_prof)
		r_cols.resize(n_prof)
		r_uvs.resize(n_prof)

		for p in range(n_prof):
			var base_r := prof_r[p]
			var hf := prof_h[p]
			var is_outer := p >= 7
			var is_toe := (p == 0 or p == n_prof - 1)

			# Apply organic radial wobble (clamped cleanly so inner toe never encroaches on baffles/chicane!)
			var r_cur := base_r
			if is_outer:
				var out_frac := float(p - 7) / float(n_prof - 8)
				r_cur += toe_wobble_out * (0.25 + 0.75 * out_frac) - 0.35 * west_tuck * out_frac
			else:
				var in_frac := float(6 - p) / 6.0
				r_cur += maxf(toe_wobble_in, 0.0) * in_frac * 0.5

			# Downslope scree rills / gullies carved cleanly along the ~33 deg flanks!
			var flank_env := sin(hf * PI) * end_t
			var gully_wave := _fbm2(ang * 24.0 + fseed + (3.1 if is_outer else 9.7), float(p) * 0.22)
			var rill_carve := (gully_wave - 0.52) * 0.22 * flank_env
			var micro_lump := (_vnoise(ang * 38.0 + fseed, float(p) * 0.9) - 0.5) * 0.08 * end_t

			var wx := pad_center.x + ca * r_cur
			var wz := pad_center.z + sa * r_cur
			# Sample EXACT Mars terrain height at every single vertex so parabolic skirt hugs rolling ground seamlessly!
			var local_gy := float(height_fn.call(wx, wz)) - pad_center.y

			var py: float
			if is_toe or h_end <= 0.001:
				py = local_gy - 0.16 # buried tangentially just below local regolith -> ZERO floating, ZERO crack!
			else:
				py = local_gy + base_height * hf * h_end * crest_undul + rill_carve + micro_lump
				# Guarantee minimum shield height across crest crown (p == 6..7) relative to BOTH local terrain AND pad grade!
				if (p == 6 or p == 7) and edge_dist >= end_taper_segs:
					py = maxf(py, maxf(local_gy, 0.0) + base_height)

			var norm_h := clampf(hf * h_end, 0.0, 1.0)
			if is_toe:
				norm_h = 0.0
			var blast_v := prof_blast[p] * clampf(end_t * 1.15, 0.0, 1.0)
			var gully_ao := clampf(0.55 + (gully_wave - 0.35) * 0.95, 0.15, 1.0)
			if hf > 0.85 or is_toe:
				gully_ao = lerpf(gully_ao, 1.0, 0.65)

			r_pts[p] = Vector3(ca * r_cur, py, sa * r_cur)
			r_cols[p] = Color(norm_h, blast_v, gully_ao, 1.0)
			r_uvs[p] = Vector2(u * 24.0, float(p) / float(n_prof - 1))

		rings_pos.append(r_pts)
		rings_col.append(r_cols)
		rings_uv.append(r_uvs)

		# Record restrained natural toe-cobble anchor spots along the outer flared parabolic scree apron (p = 11..12)
		if emit_cobbles and i > 2 and i < arc_segs - 2 and (i % 3 == 0) and end_t > 0.55:
			var cp := 11 if (i % 2 == 0) else 12
			var v_loc: Vector3 = r_pts[cp]
			cobble_spots.append({
				"pos": v_loc,
				"world_x": pad_center.x + v_loc.x,
				"world_z": pad_center.z + v_loc.z,
				"out_dir": Vector2(ca, sa),
				"scale_mul": 0.95 if cp == 12 else 0.72,
			})

	# Emit outward-upward CW triangle strip across all 13 profile bands
	for i in range(arc_segs):
		var p0: Array[Vector3] = rings_pos[i]
		var p1: Array[Vector3] = rings_pos[i + 1]
		var c0: Array[Color] = rings_col[i]
		var c1: Array[Color] = rings_col[i + 1]
		var u0: Array[Vector2] = rings_uv[i]
		var u1: Array[Vector2] = rings_uv[i + 1]
		for p in range(n_prof - 1):
			_emit_quad_cw(st, p0[p], p0[p + 1], p1[p + 1], p1[p], c0[p], c0[p + 1], c1[p + 1], c1[p], u0[p], u0[p + 1], u1[p + 1], u1[p])


static func _append_fsp_cone_berm(
	st: SurfaceTool,
	center: Vector3,
	height_fn: Callable,
	segs: int,
	prof_r: Array[float],
	prof_h: Array[float],
	base_height: float,
	seed_val: int,
	cobble_spots: Array[Dictionary]
) -> void:
	var n_prof := prof_r.size()
	var rings_pos: Array = []
	var rings_col: Array = []
	var rings_uv: Array = []
	var fseed := float(seed_val) * 0.173
	# PMAD / 500 V DC transformer skid sits at (+6.8, +1.6) -> angle ~ +0.231 rad
	var pmad_ang := atan2(1.6, 6.8)

	for i in range(segs + 1):
		var idx_wrap := i % segs
		var ang := float(idx_wrap) * TAU / float(segs)
		var ca := cos(ang)
		var sa := sin(ang)

		# Preserve west-facing (-X) shallow robotic maintenance U-notch away from habs (far from 45/135/225/315 deg guy-struts!)
		var west_dot := clampf((-ca - 0.84) / 0.16, 0.0, 1.0)
		var notch_scale := 1.0 - 0.48 * west_dot * west_dot

		# Smoothly tuck outer scree foot apron on the narrow East-SE sector facing the PMAD skid (r_max = 5.45 m)
		var d_pmad := absf(atan2(sin(ang - pmad_ang), cos(ang - pmad_ang)))
		var pmad_tuck := 1.0 - _smoothstep(0.24, 0.72, d_pmad)

		var crest_undul := 1.0 + 0.042 * sin(ang * 5.0 + fseed) + 0.028 * cos(ang * 9.0 - fseed * 0.7)
		var toe_wobble := (_fbm2(ca * 2.4 + fseed, sa * 2.4 - fseed) - 0.5) * 0.85

		var r_pts: Array[Vector3] = []
		var r_cols: Array[Color] = []
		var r_uvs: Array[Vector2] = []
		r_pts.resize(n_prof)
		r_cols.resize(n_prof)
		r_uvs.resize(n_prof)

		for p in range(n_prof):
			var r_cur := prof_r[p]
			var hf := prof_h[p]
			var is_outer := p >= 7
			var is_toe := (p == 0 or p == n_prof - 1)

			if is_outer:
				var out_frac := float(p - 7) / float(n_prof - 8)
				# Tuck outer apron smoothly toward 5.42 m in front of the PMAD skid while flaring to ~8.3 m elsewhere
				var r_tucked := lerpf(3.70, 5.42, out_frac)
				r_cur = lerpf(r_cur + toe_wobble * out_frac, r_tucked, pmad_tuck)
			elif p > 0 and p < 6:
				r_cur += 0.06 * sin(ang * 7.0 + fseed + float(p))

			var flank_env := sin(hf * PI)
			var gully_wave := _fbm2(ca * 5.5 + fseed + float(p) * 0.15, sa * 5.5 - fseed)
			var rill_carve := (gully_wave - 0.50) * 0.16 * flank_env

			var wx := center.x + ca * r_cur
			var wz := center.z + sa * r_cur
			var local_gy := float(height_fn.call(wx, wz))

			var py: float
			if is_toe:
				py = local_gy - 0.16 # tangentially buried skirt toe hugging local HiRISE terrain
			else:
				py = local_gy + base_height * hf * notch_scale * crest_undul + rill_carve
				# Guarantee all 4 guy-strut anchor pads (r = 3.35 m, y = center.y + 2.55 m) stay firmly seated!
				if (p == 6 or p == 7) and west_dot < 0.05:
					py = maxf(py, center.y + 2.60)

			var norm_h := clampf(hf * notch_scale, 0.0, 1.0)
			if is_toe:
				norm_h = 0.0
			var gully_ao := clampf(0.58 + (gully_wave - 0.38) * 0.90, 0.20, 1.0)
			if hf > 0.85 or is_toe:
				gully_ao = lerpf(gully_ao, 1.0, 0.65)

			r_pts[p] = Vector3(wx, py, wz)
			r_cols[p] = Color(norm_h, 0.0, gully_ao, 1.0)
			r_uvs[p] = Vector2(float(i) / float(segs) * 6.0, float(p) / float(n_prof - 1))

		rings_pos.append(r_pts)
		rings_col.append(r_cols)
		rings_uv.append(r_uvs)

		# Scatter subtle natural toe cobbles around the outer scree apron (strictly clear of PMAD skid!)
		if i < segs and (i % 5 == 0) and pmad_tuck < 0.25:
			var cp := 11 if (i % 2 == 0) else 12
			var v_w: Vector3 = r_pts[cp]
			cobble_spots.append({
				"pos": v_w,
				"world_x": v_w.x,
				"world_z": v_w.z,
				"out_dir": Vector2(ca, sa),
				"scale_mul": 0.78 if cp == 12 else 0.58,
			})

	for i in range(segs):
		var p0: Array[Vector3] = rings_pos[i]
		var p1: Array[Vector3] = rings_pos[i + 1]
		var c0: Array[Color] = rings_col[i]
		var c1: Array[Color] = rings_col[i + 1]
		var u0: Array[Vector2] = rings_uv[i]
		var u1: Array[Vector2] = rings_uv[i + 1]
		for p in range(n_prof - 1):
			_emit_quad_cw(st, p0[p], p0[p + 1], p1[p + 1], p1[p], c0[p], c0[p + 1], c1[p + 1], c1[p], u0[p], u0[p + 1], u1[p + 1], u1[p])


static func _emit_quad_cw(
	st: SurfaceTool,
	p00: Vector3, p01: Vector3, p11: Vector3, p10: Vector3,
	c00: Color, c01: Color, c11: Color, c10: Color,
	u00: Vector2, u01: Vector2, u11: Vector2, u10: Vector2
) -> void:
	# Outward-upward CW winding: (p11 - p00).cross(p01 - p00) -> +Y / outward
	st.set_color(c00); st.set_uv(u00); st.add_vertex(p00)
	st.set_color(c01); st.set_uv(u01); st.add_vertex(p01)
	st.set_color(c11); st.set_uv(u11); st.add_vertex(p11)

	st.set_color(c00); st.set_uv(u00); st.add_vertex(p00)
	st.set_color(c11); st.set_uv(u11); st.add_vertex(p11)
	st.set_color(c10); st.set_uv(u10); st.add_vertex(p10)


# ---------------------------------------------------------------------------
# SOLID LAYER-1 STATIC COLLIDERS & RESTRAINED TOE COBBLES
# ---------------------------------------------------------------------------

static func _add_starship_berm_trimesh_collider(
	parent: Node3D,
	berm_mesh: ArrayMesh,
	trimesh_col_name: String = "StarshipBermTrimesh"
) -> void:
	var body := StaticBody3D.new()
	body.name = "StarshipBermCollision"
	body.collision_layer = 1
	body.collision_mask = 0
	parent.add_child(body)
	var cs := CollisionShape3D.new()
	cs.name = trimesh_col_name
	cs.shape = berm_mesh.create_trimesh_shape()
	body.add_child(cs)


static func _add_starship_berm_colliders(
	parent: Node3D,
	pad_center: Vector3,
	height_fn: Callable,
	wall_start: float,
	wall_span: float,
	baffle_start: float,
	baffle_span: float
) -> void:
	var body := StaticBody3D.new()
	body.name = "StarshipBermCollision"
	body.collision_layer = 1
	body.collision_mask = 0
	parent.add_child(body)

	# Main containment blast berm segmented Layer-1 colliders
	var col_segs := 20
	var col_arc_len := (wall_span * 29.0 / float(col_segs)) * 1.08
	for ci in range(col_segs):
		var ang := wall_start + (float(ci) + 0.5) / float(col_segs) * wall_span
		var ca := cos(ang)
		var sa := sin(ang)
		var gy_loc := float(height_fn.call(pad_center.x + ca * 28.9, pad_center.z + sa * 28.9)) - pad_center.y
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(5.6, 3.25, col_arc_len)
		cs.shape = bs
		cs.position = Vector3(ca * 29.1, gy_loc + 1.55, sa * 29.1)
		cs.rotation = Vector3(0.0, -ang, 0.0)
		body.add_child(cs)

	# Outer shadow baffle chicane segmented Layer-1 colliders
	var bcol_segs := 9
	var bcol_arc_len := (baffle_span * 43.0 / float(bcol_segs)) * 1.08
	for ci in range(bcol_segs):
		var ang := baffle_start + (float(ci) + 0.5) / float(bcol_segs) * baffle_span
		var ca := cos(ang)
		var sa := sin(ang)
		var gy_loc := float(height_fn.call(pad_center.x + ca * 43.0, pad_center.z + sa * 43.0)) - pad_center.y
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(5.4, 3.25, bcol_arc_len)
		cs.shape = bs
		cs.position = Vector3(ca * 43.0, gy_loc + 1.55, sa * 43.0)
		cs.rotation = Vector3(0.0, -ang, 0.0)
		body.add_child(cs)


static func _add_fsp_berm_colliders(parent: Node3D, center: Vector3, idx: int) -> void:
	var body := StaticBody3D.new()
	body.name = "FSPBermCollision_%d" % (idx + 1)
	body.collision_layer = 1
	body.collision_mask = 0
	parent.add_child(body)

	var segs := 10
	var mid_r := 3.55
	var seg_len := (TAU * mid_r / float(segs)) * 1.10
	for i in range(segs):
		var ang := float(i) * TAU / float(segs)
		if cos(ang) < -0.92:
			continue # preserve west robotic service access dip
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(2.8, 2.60, seg_len)
		cs.shape = bs
		cs.position = Vector3(center.x + cos(ang) * mid_r, center.y + 1.25, center.z + sin(ang) * mid_r)
		cs.rotation = Vector3(0.0, -ang, 0.0)
		body.add_child(cs)


static func _build_toe_cobbles(
	parent: Node3D,
	node_name: String,
	spots: Array[Dictionary],
	rocks_glb_meshes: Array,
	seed_val: int
) -> MultiMeshInstance3D:
	if spots.is_empty():
		return null

	var cobble_mesh: Mesh = null
	var cobble_mat: Material = null
	if not rocks_glb_meshes.is_empty():
		var last_item: Variant = rocks_glb_meshes[rocks_glb_meshes.size() - 1]
		if last_item is Dictionary:
			cobble_mesh = last_item.get("mesh", null)
			cobble_mat = last_item.get("material", null)
		elif last_item is Mesh:
			cobble_mesh = last_item as Mesh
	if cobble_mesh == null:
		_ensure_cobble_asset_loaded()
		cobble_mesh = _cached_cobble_mesh
		cobble_mat = _cached_cobble_mat
	if cobble_mesh == null:
		return null

	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = cobble_mesh
	mm.instance_count = spots.size()

	for i in range(spots.size()):
		var sp: Dictionary = spots[i]
		var pos: Vector3 = sp["pos"]
		var out_dir: Vector2 = sp["out_dir"]
		var sc_mul: float = float(sp["scale_mul"])
		var sc_base := sc_mul * rng.randf_range(1.10, 1.65)
		var sc := Vector3(
			sc_base * rng.randf_range(0.88, 1.18),
			sc_base * rng.randf_range(0.95, 1.30),
			sc_base * rng.randf_range(0.88, 1.18)
		)
		# Tilt cobble cluster gently outward along the parabolic scree slope (~15 deg) so every stone sits flush!
		var slope_n := Vector3(out_dir.x * 0.26, 0.965, out_dir.y * 0.26).normalized()
		var yaw := rng.randf() * TAU
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var right := slope_n.cross(fwd).normalized()
		fwd = right.cross(slope_n).normalized()
		var basis := Basis(right, slope_n, fwd).scaled(sc)

		# Rock_CobbleCluster_06 already has buried bottoms to y = -0.017 m -> seat at +0.005 m so all 11 stones pop crisply!
		var xf := Transform3D(basis, pos + Vector3(0.0, 0.005, 0.0))
		var col := Color(0.45, 0.42, 0.40).lerp(Color(0.90, 0.72, 0.60), rng.randf() * 0.85)
		mm.set_instance_transform(i, xf)
		mm.set_instance_color(i, col)

	var mmi := MultiMeshInstance3D.new()
	mmi.name = node_name
	mmi.multimesh = mm
	if cobble_mat != null:
		mmi.material_override = cobble_mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	parent.add_child(mmi)
	return mmi


static func _ensure_cobble_asset_loaded() -> void:
	if _cobble_attempted:
		return
	_cobble_attempted = true

	var glb_cache := preload("res://scripts/core/glb_asset_cache.gd")
	var scene_root: Node3D = glb_cache.instantiate_glb(ROCK_GLB_PATH, glb_cache.DEFAULT_MAX_TEXTURE_DIM)
	if scene_root == null:
		return

	var target_mi := _find_mesh_by_name(scene_root, "Rock_CobbleCluster_06")
	if target_mi != null and target_mi.mesh != null:
		_cached_cobble_mesh = target_mi.mesh
		var src_mat := target_mi.mesh.surface_get_material(0) as StandardMaterial3D
		var rock_sh := load(ROCK_SHADER_PATH) as Shader
		if rock_sh != null:
			var sm := ShaderMaterial.new()
			sm.shader = rock_sh
			if src_mat != null:
				if src_mat.albedo_texture != null:
					sm.set_shader_parameter("baked_albedo_tex", src_mat.albedo_texture)
					sm.set_shader_parameter("has_baked_albedo", true)
				if src_mat.normal_texture != null:
					sm.set_shader_parameter("baked_normal_tex", src_mat.normal_texture)
					sm.set_shader_parameter("has_baked_normal", true)
				var orm := src_mat.roughness_texture if src_mat.roughness_texture != null else src_mat.ao_texture
				if orm != null:
					sm.set_shader_parameter("baked_orm_tex", orm)
					sm.set_shader_parameter("has_baked_orm", true)
			var alb_tex := _load_tex_direct(NASA_ALBEDO_PATH)
			if alb_tex != null:
				sm.set_shader_parameter("hirise_albedo_tex", alb_tex)
				sm.set_shader_parameter("has_hirise_albedo", true)
			_cached_cobble_mat = sm
		else:
			_cached_cobble_mat = src_mat
	scene_root.free()


static func _find_mesh_by_name(node: Node, target: String) -> MeshInstance3D:
	if node is MeshInstance3D and node.name == target:
		return node as MeshInstance3D
	for ch in node.get_children():
		var found := _find_mesh_by_name(ch, target)
		if found != null:
			return found
	return null


static func _load_tex_direct(res_path: String) -> Texture2D:
	if _tex_cache.has(res_path):
		return _tex_cache[res_path]
	var glb_cache := preload("res://scripts/core/glb_asset_cache.gd")
	var tex: Texture2D = glb_cache.load_compressed_texture(res_path, 4096, false, false)
	_tex_cache[res_path] = tex
	return tex


static func _attach_atmo_sync(root: Node3D, berm_mat: ShaderMaterial) -> void:
	if berm_mat == null:
		return
	var sync := _BermAtmoSync.new()
	sync.name = "BermAtmoSync"
	sync.berm_mat = berm_mat
	root.add_child(sync)


class _BermAtmoSync extends Node:
	## Mirrors day_t, twilight_t & sun_direction from TerrainNear's mars_regolith.gdshader
	## onto mars_berm.gdshader so berm haze stays 100% synced across Mars day/twilight/night!
	var berm_mat: ShaderMaterial = null
	var _ground_mat: ShaderMaterial = null
	var _last_day: float = -1.0
	var _last_twi: float = -1.0
	var _cooldown: int = 0

	func _process(_delta: float) -> void:
		if berm_mat == null:
			return
		if _ground_mat == null:
			if _cooldown > 0:
				_cooldown -= 1
				return
			_cooldown = 30
			var tree := get_tree()
			if tree != null and tree.root != null:
				var tn := tree.root.find_child("TerrainNear", true, false) as MeshInstance3D
				if tn != null and tn.material_override is ShaderMaterial:
					_ground_mat = tn.material_override as ShaderMaterial
		if _ground_mat == null:
			return
		var dt_raw: Variant = _ground_mat.get_shader_parameter("day_t")
		var tw_raw: Variant = _ground_mat.get_shader_parameter("twilight_t")
		var dt_v: float = float(dt_raw) if dt_raw != null else 1.0
		var tw_v: float = float(tw_raw) if tw_raw != null else 0.0
		if absf(dt_v - _last_day) < 0.01 and absf(tw_v - _last_twi) < 0.01:
			return
		_last_day = dt_v
		_last_twi = tw_v
		berm_mat.set_shader_parameter("day_t", dt_v)
		berm_mat.set_shader_parameter("twilight_t", tw_v)
		var sdir: Variant = _ground_mat.get_shader_parameter("sun_direction")
		if sdir is Vector3:
			berm_mat.set_shader_parameter("sun_direction", sdir)


# ---------------------------------------------------------------------------
# PURE-MATH NOISE HELPERS
# ---------------------------------------------------------------------------

static func _smoothstep(edge0: float, edge1: float, x: float) -> float:
	var t := clampf((x - edge0) / maxf(edge1 - edge0, 1e-6), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


static func _hash21(px: float, pz: float) -> float:
	var a := px * 0.1031
	a -= floorf(a)
	var b := pz * 0.1031
	b -= floorf(b)
	var d := a * (b + 33.33) + b * (a + 33.33)
	var v := (a + d) * (b + d)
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
	var rx := 0.80 * px - 0.60 * pz
	var rz := 0.60 * px + 0.80 * pz
	s += 0.38 * _vnoise(rx * 2.09 + 11.3, rz * 2.09 + 5.7)
	return s
