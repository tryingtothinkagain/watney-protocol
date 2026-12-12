class_name MarsTrailSignpost
extends RefCounted
## Improvised, grounded Mars Trailhead Signpost fabricated on-site from salvaged EMT conduit,
## rough-cut aluminum/galvanized sheet-metal arrow blades, U-bolt hose clamps, a Martian basalt
## cobble cairn base, and hand-drawn black Sharpie lettering.
##
## Compass & Pointing Contract (matching mars_clock.gd):
##   North = +Z, South = -Z, East = -X, West = +X, Up = +Y.
##   Every landmark arrow physically aims along the exact 3D horizontal vector
##   (target_x - sign_x, 0, target_z - sign_z) in Godot world space, verified independently
##   of any legacy metadata bearing_deg fields.

const SIGN_WORLD_XZ := Vector2(4.2, 15.2) # Flat graded H2 North EVA apron, clear of ramp (z<=11.16) & rover/cart

# Exact real NASA HiRISE landmark coordinates (from game/assets/terrain/arcadia_hirise_meta.json)
# plus Ship 4 Pad (180.0, 300.0).
const TARGET_BULLSEYE := Vector2(-717.6, -1189.9)
const TARGET_HIGHLAND := Vector2(1965.5, -3784.9)
const TARGET_NEAR_RIM := Vector2(-980.8, 634.5)
const TARGET_SHIP4    := Vector2(180.0, 300.0)

# Clean vector-stroke glyph table in normalized [0..1]x[0..1] box (y=0 top, y=1 bottom).
# Each glyph is an array of polylines (arrays of Vector2 points) rendered with a felt-tip Sharpie nib!
const STROKES := {
	"A": [[Vector2(0.08, 1.0), Vector2(0.50, 0.02), Vector2(0.92, 1.0)], [Vector2(0.24, 0.66), Vector2(0.76, 0.66)]],
	"B": [[Vector2(0.14, 0.04), Vector2(0.14, 0.98)], [Vector2(0.14, 0.05), Vector2(0.68, 0.05), Vector2(0.84, 0.18), Vector2(0.84, 0.36), Vector2(0.66, 0.48), Vector2(0.14, 0.48)], [Vector2(0.66, 0.48), Vector2(0.88, 0.60), Vector2(0.88, 0.84), Vector2(0.70, 0.97), Vector2(0.14, 0.97)]],
	"C": [[Vector2(0.86, 0.20), Vector2(0.66, 0.04), Vector2(0.34, 0.04), Vector2(0.14, 0.24), Vector2(0.14, 0.78), Vector2(0.34, 0.96), Vector2(0.68, 0.96), Vector2(0.86, 0.80)]],
	"D": [[Vector2(0.14, 0.04), Vector2(0.14, 0.98)], [Vector2(0.14, 0.05), Vector2(0.58, 0.05), Vector2(0.84, 0.24), Vector2(0.86, 0.76), Vector2(0.60, 0.97), Vector2(0.14, 0.97)]],
	"E": [[Vector2(0.84, 0.05), Vector2(0.16, 0.05), Vector2(0.16, 0.96), Vector2(0.86, 0.96)], [Vector2(0.16, 0.49), Vector2(0.72, 0.49)]],
	"F": [[Vector2(0.84, 0.05), Vector2(0.16, 0.05), Vector2(0.16, 0.97)], [Vector2(0.16, 0.50), Vector2(0.72, 0.50)]],
	"G": [[Vector2(0.86, 0.20), Vector2(0.66, 0.04), Vector2(0.32, 0.04), Vector2(0.14, 0.24), Vector2(0.14, 0.78), Vector2(0.34, 0.96), Vector2(0.74, 0.96), Vector2(0.86, 0.78), Vector2(0.86, 0.52), Vector2(0.54, 0.52)]],
	"H": [[Vector2(0.16, 0.04), Vector2(0.16, 0.98)], [Vector2(0.84, 0.04), Vector2(0.84, 0.98)], [Vector2(0.16, 0.50), Vector2(0.84, 0.50)]],
	"I": [[Vector2(0.24, 0.05), Vector2(0.76, 0.05)], [Vector2(0.50, 0.05), Vector2(0.50, 0.96)], [Vector2(0.24, 0.96), Vector2(0.76, 0.96)]],
	"J": [[Vector2(0.76, 0.05), Vector2(0.76, 0.74), Vector2(0.58, 0.96), Vector2(0.30, 0.96), Vector2(0.14, 0.78)]],
	"K": [[Vector2(0.16, 0.04), Vector2(0.16, 0.98)], [Vector2(0.84, 0.05), Vector2(0.18, 0.54)], [Vector2(0.36, 0.42), Vector2(0.86, 0.97)]],
	"L": [[Vector2(0.18, 0.04), Vector2(0.18, 0.96), Vector2(0.84, 0.96)]],
	"M": [[Vector2(0.10, 0.98), Vector2(0.10, 0.05), Vector2(0.50, 0.56), Vector2(0.90, 0.05), Vector2(0.90, 0.98)]],
	"N": [[Vector2(0.14, 0.98), Vector2(0.14, 0.05), Vector2(0.86, 0.96), Vector2(0.86, 0.04)]],
	"O": [[Vector2(0.34, 0.04), Vector2(0.66, 0.04), Vector2(0.86, 0.24), Vector2(0.86, 0.76), Vector2(0.66, 0.96), Vector2(0.34, 0.96), Vector2(0.14, 0.76), Vector2(0.14, 0.24), Vector2(0.34, 0.04)]],
	"P": [[Vector2(0.16, 0.98), Vector2(0.16, 0.05), Vector2(0.68, 0.05), Vector2(0.86, 0.20), Vector2(0.86, 0.42), Vector2(0.68, 0.56), Vector2(0.16, 0.56)]],
	"R": [[Vector2(0.16, 0.98), Vector2(0.16, 0.05), Vector2(0.68, 0.05), Vector2(0.86, 0.19), Vector2(0.86, 0.39), Vector2(0.68, 0.52), Vector2(0.16, 0.52)], [Vector2(0.52, 0.52), Vector2(0.86, 0.97)]],
	"S": [[Vector2(0.84, 0.18), Vector2(0.66, 0.04), Vector2(0.32, 0.04), Vector2(0.14, 0.20), Vector2(0.16, 0.38), Vector2(0.46, 0.48), Vector2(0.76, 0.56), Vector2(0.86, 0.76), Vector2(0.68, 0.96), Vector2(0.30, 0.96), Vector2(0.12, 0.80)]],
	"T": [[Vector2(0.08, 0.05), Vector2(0.92, 0.05)], [Vector2(0.50, 0.05), Vector2(0.50, 0.98)]],
	"U": [[Vector2(0.16, 0.05), Vector2(0.16, 0.76), Vector2(0.34, 0.96), Vector2(0.66, 0.96), Vector2(0.84, 0.76), Vector2(0.84, 0.05)]],
	"V": [[Vector2(0.10, 0.05), Vector2(0.50, 0.97), Vector2(0.90, 0.05)]],
	"W": [[Vector2(0.06, 0.05), Vector2(0.24, 0.96), Vector2(0.50, 0.42), Vector2(0.76, 0.96), Vector2(0.94, 0.05)]],
	"X": [[Vector2(0.14, 0.05), Vector2(0.86, 0.96)], [Vector2(0.86, 0.05), Vector2(0.14, 0.96)]],
	"Y": [[Vector2(0.12, 0.05), Vector2(0.50, 0.50), Vector2(0.88, 0.05)], [Vector2(0.50, 0.50), Vector2(0.50, 0.97)]],
	"Z": [[Vector2(0.14, 0.05), Vector2(0.86, 0.05), Vector2(0.14, 0.96), Vector2(0.86, 0.96)]],
	"0": [[Vector2(0.34, 0.04), Vector2(0.66, 0.04), Vector2(0.84, 0.24), Vector2(0.84, 0.76), Vector2(0.66, 0.96), Vector2(0.34, 0.96), Vector2(0.16, 0.76), Vector2(0.16, 0.24), Vector2(0.34, 0.04)], [Vector2(0.24, 0.78), Vector2(0.76, 0.22)]],
	"1": [[Vector2(0.28, 0.24), Vector2(0.52, 0.05), Vector2(0.52, 0.96)], [Vector2(0.24, 0.96), Vector2(0.80, 0.96)]],
	"2": [[Vector2(0.16, 0.24), Vector2(0.34, 0.05), Vector2(0.68, 0.05), Vector2(0.84, 0.22), Vector2(0.82, 0.44), Vector2(0.16, 0.96), Vector2(0.86, 0.96)]],
	"3": [[Vector2(0.16, 0.18), Vector2(0.36, 0.04), Vector2(0.68, 0.04), Vector2(0.84, 0.20), Vector2(0.82, 0.38), Vector2(0.46, 0.49)], [Vector2(0.46, 0.49), Vector2(0.84, 0.62), Vector2(0.84, 0.82), Vector2(0.66, 0.96), Vector2(0.32, 0.96), Vector2(0.14, 0.82)]],
	"4": [[Vector2(0.68, 0.97), Vector2(0.68, 0.05), Vector2(0.12, 0.66), Vector2(0.88, 0.66)]],
	"5": [[Vector2(0.82, 0.05), Vector2(0.20, 0.05), Vector2(0.16, 0.46), Vector2(0.64, 0.44), Vector2(0.84, 0.60), Vector2(0.84, 0.82), Vector2(0.64, 0.96), Vector2(0.28, 0.96), Vector2(0.14, 0.84)]],
	"6": [[Vector2(0.78, 0.14), Vector2(0.54, 0.04), Vector2(0.28, 0.16), Vector2(0.16, 0.46), Vector2(0.16, 0.78), Vector2(0.36, 0.96), Vector2(0.68, 0.96), Vector2(0.84, 0.78), Vector2(0.84, 0.60), Vector2(0.66, 0.46), Vector2(0.22, 0.48)]],
	"7": [[Vector2(0.14, 0.05), Vector2(0.86, 0.05), Vector2(0.38, 0.97)]],
	"8": [[Vector2(0.36, 0.48), Vector2(0.18, 0.34), Vector2(0.18, 0.16), Vector2(0.36, 0.04), Vector2(0.64, 0.04), Vector2(0.82, 0.16), Vector2(0.82, 0.34), Vector2(0.64, 0.48), Vector2(0.36, 0.48), Vector2(0.14, 0.64), Vector2(0.14, 0.82), Vector2(0.34, 0.96), Vector2(0.66, 0.96), Vector2(0.86, 0.82), Vector2(0.86, 0.64), Vector2(0.64, 0.48)]],
	"9": [[Vector2(0.82, 0.46), Vector2(0.34, 0.48), Vector2(0.16, 0.34), Vector2(0.16, 0.18), Vector2(0.34, 0.04), Vector2(0.66, 0.04), Vector2(0.84, 0.22), Vector2(0.84, 0.62), Vector2(0.66, 0.94), Vector2(0.30, 0.96)]],
	".": [[Vector2(0.44, 0.90), Vector2(0.56, 0.90), Vector2(0.56, 0.96), Vector2(0.44, 0.96)]],
	"-": [[Vector2(0.18, 0.52), Vector2(0.82, 0.52)]],
	"+": [[Vector2(0.16, 0.52), Vector2(0.84, 0.52)], [Vector2(0.50, 0.20), Vector2(0.50, 0.84)]],
	"(": [[Vector2(0.68, 0.04), Vector2(0.40, 0.26), Vector2(0.36, 0.50), Vector2(0.40, 0.74), Vector2(0.68, 0.96)]],
	")": [[Vector2(0.32, 0.04), Vector2(0.60, 0.26), Vector2(0.64, 0.50), Vector2(0.60, 0.74), Vector2(0.32, 0.96)]],
	"/": [[Vector2(0.22, 0.96), Vector2(0.78, 0.04)]],
	"°": [[Vector2(0.34, 0.10), Vector2(0.56, 0.10), Vector2(0.64, 0.22), Vector2(0.56, 0.34), Vector2(0.34, 0.34), Vector2(0.26, 0.22), Vector2(0.34, 0.10)]],
	" ": [],
}


static func build_trail_signpost(
	parent: Node3D,
	height_fn: Callable,
	pos_xz: Vector2 = SIGN_WORLD_XZ
) -> Dictionary:
	var gy := float(height_fn.call(pos_xz.x, pos_xz.y))
	var root := Node3D.new()
	root.name = "MarsTrailheadSignpost"
	root.position = Vector3(pos_xz.x, gy, pos_xz.y)
	parent.add_child(root)

	# 1. Salvaged 2.15 m galvanized EMT steel conduit post + coupling + cap + U-bolt collars + basalt cairn
	# Subtle authentic hand-planted lean (1.1 deg) so it reads like real crew field craft
	var post_tilt := Basis.from_euler(Vector3(deg_to_rad(0.8), 0.0, deg_to_rad(-1.0)))
	var post_h := 2.16
	var post_r := 0.028

	var st_galv := SurfaceTool.new(); st_galv.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st_cairn := SurfaceTool.new(); st_cairn.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Vertical salvaged conduit pipe embedded -0.18 m into regolith
	st_galv.set_smooth_group(0)
	_st_add_cyl(st_galv, post_r, post_r, post_h + 0.18, 16, Transform3D(post_tilt, post_tilt * Vector3(0.0, (post_h - 0.18) * 0.5, 0.0)))
	# Salvaged threaded pipe coupling mid-post + end cap on top
	_st_add_cyl(st_galv, post_r * 1.24, post_r * 1.24, 0.075, 14, Transform3D(post_tilt, post_tilt * Vector3(0.0, 0.92, 0.0)))
	_st_add_cyl(st_galv, post_r * 1.18, post_r * 1.20, 0.042, 14, Transform3D(post_tilt, post_tilt * Vector3(0.0, post_h + 0.015, 0.0)))

	# Base cairn of 7 angular Martian basalt cobbles wedged around pipe base to hold it upright
	st_cairn.set_smooth_group(-1)
	var cairn_specs: Array = [
		[Vector3( 0.14, 0.055,  0.07), Vector3(0.15, 0.11, 0.13), Vector3( 0.15, 0.40, -0.10), 11],
		[Vector3(-0.13, 0.060,  0.10), Vector3(0.16, 0.12, 0.14), Vector3(-0.12, 1.35,  0.14), 23],
		[Vector3(-0.12, 0.050, -0.11), Vector3(0.14, 0.10, 0.13), Vector3( 0.10, 2.20,  0.08), 37],
		[Vector3( 0.12, 0.065, -0.12), Vector3(0.17, 0.12, 0.15), Vector3(-0.16, 3.05, -0.12), 53],
		[Vector3( 0.01, 0.045,  0.18), Vector3(0.13, 0.09, 0.11), Vector3( 0.08, 0.85,  0.18), 71],
		[Vector3( 0.06, 0.125, -0.02), Vector3(0.11, 0.08, 0.10), Vector3(-0.20, 1.80, -0.14), 89],
		[Vector3(-0.07, 0.120,  0.02), Vector3(0.10, 0.08, 0.11), Vector3( 0.18, 2.75,  0.16), 107],
	]
	for cs_arr: Array in cairn_specs:
		_st_add_angular_cobble(st_cairn, cs_arr[0], cs_arr[1], cs_arr[2], int(cs_arr[3]))

	# 2. Define the 5 rough-cut sheet-metal Sharpie arrow blades with exact world-space targeting
	var blade_defs := _make_blade_definitions(pos_xz)
	var blade_reports: Array = []

	for b_idx in range(blade_defs.size()):
		var bd: Dictionary = blade_defs[b_idx]
		var target_xz: Vector2 = bd["target_xz"]
		var is_sky_gag: bool = bool(bd["is_sky_gag"])
		var delta_xz := target_xz - pos_xz
		var dir_3d := Vector3(delta_xz.x, 0.0, delta_xz.y).normalized()
		# Exact Godot yaw so local +X = (cos(yaw), 0, -sin(yaw)) equals (dir_3d.x, 0, dir_3d.z)!
		var yaw := atan2(-dir_3d.z, dir_3d.x)
		var tilt_z := deg_to_rad(float(bd["tilt_deg"]))
		var mount_y: float = float(bd["mount_y"])
		var blade_len: float = float(bd["length"])
		var blade_h: float = float(bd["height"])
		var line1: String = str(bd["line1"])
		var line2: String = str(bd["line2"])

		# Clamp center sits right on the leaning post axis at mount_y
		var mount_pos := post_tilt * Vector3(0.0, mount_y, 0.0)
		var blade_basis := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, tilt_z)

		# Hose clamp / U-bolt strapping collar & twin bolt heads on pipe at blade mount
		st_galv.set_smooth_group(0)
		_st_add_cyl(st_galv, post_r + 0.008, post_r + 0.008, 0.024, 12, Transform3D(post_tilt, mount_pos + Vector3(0.0, 0.024, 0.0)))
		_st_add_cyl(st_galv, post_r + 0.008, post_r + 0.008, 0.024, 12, Transform3D(post_tilt, mount_pos + Vector3(0.0, -0.024, 0.0)))
		st_galv.set_smooth_group(-1)
		for bz_s: float in [-1.0, 1.0]:
			var bolt_off := blade_basis * Vector3(0.0, 0.0, bz_s * (post_r + 0.011))
			_st_add_box(st_galv, Vector3(0.014, 0.014, 0.010), Transform3D(blade_basis, mount_pos + bolt_off + Vector3(0.0, 0.022, 0.0)))
			_st_add_box(st_galv, Vector3(0.014, 0.014, 0.010), Transform3D(blade_basis, mount_pos + bolt_off + Vector3(0.0, -0.022, 0.0)))

		# Build rough-cut sheet-metal arrow blade mesh + procedural two-sided hand-drawn Sharpie texture
		var blade_mat := _make_sharpie_blade_material(line1, line2, 4100 + b_idx * 97, is_sky_gag)
		var blade_mesh := _make_arrow_blade_mesh(blade_len, blade_h, 0.0046, 5200 + b_idx * 61)
		var blade_mi := MeshInstance3D.new()
		blade_mi.name = "SignBlade_%s" % str(bd["id"])
		blade_mi.mesh = blade_mesh
		blade_mi.material_override = blade_mat
		blade_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		blade_mi.set_meta("no_batch", true)
		# Offset slightly in +Z of blade so metal backplate hugs the pipe face cleanly
		var pipe_hug := blade_basis * Vector3(0.0, 0.0, post_r + 0.004)
		blade_mi.transform = Transform3D(blade_basis, mount_pos + pipe_hug)
		root.add_child(blade_mi)

		# Verify actual world-space horizontal pointing vector of the arrow tip (+X)
		var arrow_world_xz := Vector2(blade_basis.x.x, blade_basis.x.z).normalized()
		var target_world_xz := delta_xz.normalized()
		var dot_align := arrow_world_xz.dot(target_world_xz)
		blade_reports.append({
			"id": str(bd["id"]),
			"line1": line1,
			"line2": line2,
			"target_xz": target_xz,
			"distance_m": delta_xz.length(),
			"azimuth_deg": float(bd["azimuth_deg"]),
			"cardinal": str(bd["cardinal"]),
			"arrow_world_xz": arrow_world_xz,
			"target_world_xz": target_world_xz,
			"dot_product": dot_align,
			"is_sky_gag": is_sky_gag,
		})

	# Commit galvanized conduit + hardware mesh (1 draw call) and basalt cobble cairn (1 draw call)
	_commit_mesh(root, "Signpost_ConduitHardware", st_galv, _make_galvanized_pipe_mat(), true)
	_commit_mesh(root, "Signpost_BasaltCairn", st_cairn, _make_cairn_basalt_mat(), true)

	# Solid layer-1 cylinder collider so player cannot walk through the pipe/cairn
	var col_body := StaticBody3D.new()
	col_body.name = "SignpostCollider"
	col_body.collision_layer = 1
	col_body.collision_mask = 0
	var col_cs := CollisionShape3D.new()
	var col_cyl := CylinderShape3D.new()
	col_cyl.radius = 0.24
	col_cyl.height = post_h
	col_cs.shape = col_cyl
	col_cs.position = Vector3(0.0, post_h * 0.5, 0.0)
	col_body.add_child(col_cs)
	root.add_child(col_body)

	return {
		"root": root,
		"world_pos": Vector3(pos_xz.x, gy, pos_xz.y),
		"blades": blade_reports,
		"draw_calls": 2 + blade_defs.size(), # conduit + cairn + 5 blades = 7 draw calls
	}


static func _make_blade_definitions(sign_xz: Vector2) -> Array:
	var defs: Array = []

	# 1. Ship 4 Starship Pad (~335 m, NNW) — top primary landmark blade
	defs.append(_make_landmark_blade("Ship4Pad", "SHIP 4 PAD", "", TARGET_SHIP4, sign_xz, 1.94, 0.62, 0.110, 1.2, false))

	# 2. Nearest Rim Crater (~1.2 km, ENE)
	defs.append(_make_landmark_blade("NearRimCrater", "NEAR RIM CRATER", "", TARGET_NEAR_RIM, sign_xz, 1.77, 0.66, 0.108, -1.4, false))

	# 3. Bullseye Ice Crater (~1.4 km, -50m deep, SSE)
	defs.append(_make_landmark_blade("BullseyeCrater", "BULLSEYE ICE CRATER", "(-50M)", TARGET_BULLSEYE, sign_xz, 1.59, 0.72, 0.114, 0.9, false))

	# 4. Arcadia Highland Scarp (+17m, ~4.3 km, SSW)
	defs.append(_make_landmark_blade("HighlandScarp", "HIGHLAND SCARP (+17M)", "", TARGET_HIGHLAND, sign_xz, 1.41, 0.72, 0.112, -1.1, false))

	# 5. Bonus dry-humored crooked scrap tab near top — pitched upward toward Earth's ecliptic sky!
	var earth_target := sign_xz + Vector2(30.0, -95.0) # South-Southwest ecliptic arc
	var earth_az := _compute_compass_azimuth(sign_xz, earth_target)
	defs.append({
		"id": "EarthBonus",
		"line1": "EARTH",
		"line2": "225M KM (LOOK UP)",
		"target_xz": earth_target,
		"azimuth_deg": earth_az,
		"cardinal": _azimuth_to_cardinal(earth_az),
		"mount_y": 2.09,
		"length": 0.52,
		"height": 0.092,
		"tilt_deg": 24.0, # Tilted skyward!
		"is_sky_gag": true,
	})
	return defs


static func _make_landmark_blade(
	id: String,
	title: String,
	elev_tag: String,
	target_xz: Vector2,
	sign_xz: Vector2,
	mount_y: float,
	length: float,
	height: float,
	tilt_deg: float,
	is_sky_gag: bool
) -> Dictionary:
	var dist_m := sign_xz.distance_to(target_xz)
	var az_deg := _compute_compass_azimuth(sign_xz, target_xz)
	var card := _azimuth_to_cardinal(az_deg)
	var dist_txt := ("%d M" % int(round(dist_m))) if dist_m < 950.0 else ("%.1f KM" % (dist_m / 1000.0))
	var line2 := "%s  %03d° %s" % [dist_txt, int(round(az_deg)) % 360, card]
	if elev_tag != "":
		line2 = "%s %s  %03d° %s" % [dist_txt, elev_tag, int(round(az_deg)) % 360, card]
	return {
		"id": id,
		"line1": title,
		"line2": line2,
		"target_xz": target_xz,
		"azimuth_deg": az_deg,
		"cardinal": card,
		"mount_y": mount_y,
		"length": length,
		"height": height,
		"tilt_deg": tilt_deg,
		"is_sky_gag": is_sky_gag,
	}


static func _compute_compass_azimuth(from_xz: Vector2, to_xz: Vector2) -> float:
	## True Mars world compass azimuth matching mars_clock.gd: North = +Z, East = -X!
	var north_comp := to_xz.y - from_xz.y
	var east_comp := -(to_xz.x - from_xz.x)
	return fposmod(rad_to_deg(atan2(east_comp, north_comp)), 360.0)


static func _azimuth_to_cardinal(az_deg: float) -> String:
	const DIRS := ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
	var idx := int(floor((fposmod(az_deg, 360.0) + 11.25) / 22.5)) % 16
	return DIRS[idx]


# ---------------------------------------------------------------------------
# ROUGH-CUT SHEET-METAL ARROW BLADE MESH (TWO-SIDED NON-MIRRORED UV MAPPING)
# ---------------------------------------------------------------------------

static func _make_arrow_blade_mesh(length: float, height: float, thick: float, seed_val: int) -> ArrayMesh:
	## 5-vertex hand-sheared sheet-metal arrow plaque pointing along local +X!
	## Clamp sits near x = 0.0 (butt extends to x0 = -0.11 m, pointed tip at x_tip = length - 0.11 m).
	## Top half of UV atlas (v in [0.0..0.5]) maps +Z face (left-to-right = butt -> tip RIGHT).
	## Bottom half of UV atlas (v in [0.5..1.0]) maps -Z face (left-to-right = tip LEFT -> butt).
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var x0 := -0.11
	var x_tip := x0 + length
	var tip_len := clampf(height * 0.92, 0.075, 0.115)
	var x_sh := x_tip - tip_len
	var hy := height * 0.5
	var hz := thick * 0.5

	# Subtle hand-snipped sheet-metal edge irregularity (±2 mm)
	var j0 := rng.randf_range(-0.0028, 0.0028)
	var j1 := rng.randf_range(-0.0028, 0.0028)
	var j2 := rng.randf_range(-0.0025, 0.0025)
	var j3 := rng.randf_range(-0.0025, 0.0025)

	# 5 perimeter contour points in XY (butt-bot, sh-bot, tip, sh-top, butt-top)
	var poly: Array[Vector2] = [
		Vector2(x0, -hy + j0),
		Vector2(x_sh, -hy + j1),
		Vector2(x_tip, rng.randf_range(-0.002, 0.002)),
		Vector2(x_sh, hy + j2),
		Vector2(x0, hy + j3),
	]

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)

	# Helper to map XY -> UV on +Z face (u=0 at butt x0, u=1 at tip x_tip; v=0 top -> v=0.49 bottom)
	var uv_front: Array[Vector2] = []
	var uv_back: Array[Vector2] = []
	for p: Vector2 in poly:
		var u_f := clampf((p.x - x0) / length, 0.0, 1.0)
		var v_norm := clampf((hy - p.y) / height, 0.0, 1.0) # 0 = top, 1 = bottom
		uv_front.append(Vector2(u_f, lerpf(0.008, 0.490, v_norm)))
		# On -Z face, viewing from -Z puts +X (tip) on screen LEFT -> u_b = 1 - u_f!
		uv_back.append(Vector2(1.0 - u_f, lerpf(0.510, 0.992, v_norm)))

	var f_pts: Array[Vector3] = []
	var b_pts: Array[Vector3] = []
	for p: Vector2 in poly:
		f_pts.append(Vector3(p.x, p.y,  hz))
		b_pts.append(Vector3(p.x, p.y, -hz))

	# Front (+Z) face: CW winding (C-A)x(B-A) -> +Z!
	# Fan from f_pts[4] (butt-top) -> (4, 3, 1), (4, 1, 0), and tip (3, 2, 1)
	_st_tri_uv(st, f_pts[4], f_pts[3], f_pts[1], uv_front[4], uv_front[3], uv_front[1])
	_st_tri_uv(st, f_pts[4], f_pts[1], f_pts[0], uv_front[4], uv_front[1], uv_front[0])
	_st_tri_uv(st, f_pts[3], f_pts[2], f_pts[1], uv_front[3], uv_front[2], uv_front[1])

	# Back (-Z) face: CW winding (C-A)x(B-A) -> -Z!
	_st_tri_uv(st, b_pts[4], b_pts[1], b_pts[3], uv_back[4], uv_back[1], uv_back[3])
	_st_tri_uv(st, b_pts[4], b_pts[0], b_pts[1], uv_back[4], uv_back[0], uv_back[1])
	_st_tri_uv(st, b_pts[3], b_pts[1], b_pts[2], uv_back[3], uv_back[1], uv_back[2])

	# Extruded sheared sheet-metal perimeter rim (5 edges)
	var n := poly.size()
	var uv_edge := Vector2(0.03, 0.03)
	for i in range(n):
		var i1 := (i + 1) % n
		# poly walks CCW in XY -> outward edge normal uses CW quad (f[i], f[i1], b[i1], b[i])
		_st_tri_uv(st, f_pts[i], f_pts[i1], b_pts[i1], uv_edge, uv_edge, uv_edge)
		_st_tri_uv(st, f_pts[i], b_pts[i1], b_pts[i], uv_edge, uv_edge, uv_edge)

	st.generate_normals()
	return st.commit()


# ---------------------------------------------------------------------------
# PROCEDURAL HAND-DRAWN SHARPIE ON SCRATCHED SHEET METAL TEXTURE
# ---------------------------------------------------------------------------

static func _make_sharpie_blade_material(
	line1: String,
	line2: String,
	seed_val: int,
	is_sky_gag: bool
) -> StandardMaterial3D:
	var w := 512
	var h := 256 # Top 128 px = +Z face (arrow right), Bottom 128 px = -Z face (arrow left)
	var alb := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var bmp := Image.create(w, h, false, Image.FORMAT_L8)

	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	# 1. Brushed / scratched salvaged aluminum & galvanized sheet metal base
	var base_tint := Color(0.76, 0.77, 0.75) if not is_sky_gag else Color(0.79, 0.76, 0.70)
	var row_streaks: Array[float] = []
	row_streaks.resize(h)
	for y in range(h):
		row_streaks[y] = rng.randf_range(-0.045, 0.045)

	for y in range(h):
		var local_y := y % 128
		var edge_dist := minf(float(local_y), float(127 - local_y)) / 18.0
		var edge_dust := clampf(1.0 - edge_dist, 0.0, 1.0) * 0.22
		for x in range(w):
			var spangle := 0.5 + 0.5 * sin(float(x) * 0.09 + sin(float(y) * 0.14) * 2.2)
			var grit := _hash2(float(x) * 1.13 + float(seed_val), float(y) * 1.37)
			var v := clampf(0.90 + row_streaks[y] + (spangle - 0.5) * 0.07 + (grit - 0.5) * 0.05, 0.72, 1.0)
			# Subtle Martian rust-dust smudge near hand-snipped sheet edges
			var r := lerpf(base_tint.r * v, 0.54, edge_dust)
			var g := lerpf(base_tint.g * v, 0.34, edge_dust)
			var b := lerpf(base_tint.b * v, 0.22, edge_dust)
			alb.set_pixel(x, y, Color(clampf(r, 0.0, 1.0), clampf(g, 0.0, 1.0), clampf(b, 0.0, 1.0), 1.0))
			var bh := clampf(0.48 + row_streaks[y] * 2.4 + (grit - 0.5) * 0.22, 0.0, 1.0)
			bmp.set_pixel(x, y, Color(bh, bh, bh, 1.0))

	# 2. Subtle random metallic workshop scratches across the sheet metal
	for _si in range(14):
		var sx0 := rng.randf_range(12.0, float(w - 12))
		var sy0 := rng.randf_range(6.0, float(h - 6))
		var slen := rng.randf_range(18.0, 88.0)
		var sang := rng.randf_range(-0.35, 0.35)
		_draw_scratch(alb, bmp, Vector2(sx0, sy0), Vector2(sx0 + cos(sang) * slen, sy0 + sin(sang) * slen))

	# 3. Punched clamp bolt shadows near the pipe mount area on both faces
	# +Z face clamp is near x = 0.17 * w (~86 px); -Z face clamp is near x = 0.83 * w (~426 px)
	_draw_bolt_mark(alb, bmp, Vector2(86.0, 34.0), 5.5)
	_draw_bolt_mark(alb, bmp, Vector2(86.0, 94.0), 5.5)
	_draw_bolt_mark(alb, bmp, Vector2(426.0, 128.0 + 34.0), 5.5)
	_draw_bolt_mark(alb, bmp, Vector2(426.0, 128.0 + 94.0), 5.5)

	# 4. Hand-drawn black Sharpie lettering on BOTH faces (100% left-to-right readable on both sides!)
	# Top half (+Z face, tip on RIGHT): text spans x in [104 .. 446]
	_draw_sharpie_face(alb, bmp, line1, line2, 0, 108.0, 444.0, true, rng)
	# Bottom half (-Z face, tip on LEFT): text spans x in [72 .. 408]
	_draw_sharpie_face(alb, bmp, line1, line2, 128, 72.0, 408.0, false, rng)

	alb.generate_mipmaps()
	bmp.bump_map_to_normal_map(1.9)
	bmp.generate_mipmaps()

	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color.WHITE
	mat.albedo_texture = ImageTexture.create_from_image(alb)
	mat.normal_enabled = true
	mat.normal_texture = ImageTexture.create_from_image(bmp)
	mat.normal_scale = 0.28
	mat.metallic = 0.62
	mat.roughness = 0.42
	mat.metallic_specular = 0.55
	return mat


static func _draw_sharpie_face(
	alb: Image,
	bmp: Image,
	line1: String,
	line2: String,
	y_off: int,
	x_min: float,
	x_max: float,
	arrow_right: bool,
	rng: RandomNumberGenerator
) -> void:
	var avail_w := x_max - x_min
	# Main title line (bold Sharpie)
	var n1 := maxi(1, line1.length())
	var char_w1 := minf(22.0, avail_w / (float(n1) * 1.16))
	var char_h1 := clampf(char_w1 * 1.75, 22.0, 36.0)
	var total_w1 := float(n1) * char_w1 * 1.14
	var start_x1 := x_min + (avail_w - total_w1) * 0.5
	_draw_sharpie_string(alb, bmp, line1.to_upper(), Vector2(start_x1, float(y_off) + 24.0), char_w1, char_h1, 2.35, rng)

	# Slightly crooked hand-drawn Sharpie divider line / directional arrow accent
	var rule_y := float(y_off) + 67.0
	var rx0 := x_min + 10.0
	var rx1 := x_max - 10.0
	_draw_sharpie_segment(alb, bmp, Vector2(rx0, rule_y + rng.randf_range(-1.2, 1.2)), Vector2(rx1, rule_y + rng.randf_range(-1.2, 1.2)), 1.55, rng)
	if arrow_right:
		_draw_sharpie_segment(alb, bmp, Vector2(rx1 - 11.0, rule_y - 6.0), Vector2(rx1 + 2.0, rule_y), 1.65, rng)
		_draw_sharpie_segment(alb, bmp, Vector2(rx1 - 11.0, rule_y + 6.0), Vector2(rx1 + 2.0, rule_y), 1.65, rng)
	else:
		_draw_sharpie_segment(alb, bmp, Vector2(rx0 + 11.0, rule_y - 6.0), Vector2(rx0 - 2.0, rule_y), 1.65, rng)
		_draw_sharpie_segment(alb, bmp, Vector2(rx0 + 11.0, rule_y + 6.0), Vector2(rx0 - 2.0, rule_y), 1.65, rng)

	# Secondary distance & true compass bearing line
	var n2 := maxi(1, line2.length())
	var char_w2 := minf(16.5, avail_w / (float(n2) * 1.18))
	var char_h2 := clampf(char_w2 * 1.65, 18.0, 27.0)
	var total_w2 := float(n2) * char_w2 * 1.16
	var start_x2 := x_min + (avail_w - total_w2) * 0.5
	_draw_sharpie_string(alb, bmp, line2.to_upper(), Vector2(start_x2, float(y_off) + 81.0), char_w2, char_h2, 1.85, rng)


static func _draw_sharpie_string(
	alb: Image,
	bmp: Image,
	text: String,
	origin: Vector2,
	char_w: float,
	char_h: float,
	nib_r: float,
	rng: RandomNumberGenerator
) -> void:
	var pen_x := origin.x
	var adv := char_w * 1.15
	for ci in range(text.length()):
		var ch := text.substr(ci, 1)
		var base_y := origin.y + rng.randf_range(-1.6, 1.6)
		var slant := rng.randf_range(-0.04, 0.06)
		var polylines: Array = STROKES.get(ch, [])
		for pl: Array in polylines:
			for pi in range(pl.size() - 1):
				var a: Vector2 = pl[pi]
				var b: Vector2 = pl[pi + 1]
				var pa := Vector2(pen_x + (a.x + (1.0 - a.y) * slant) * char_w, base_y + a.y * char_h)
				var pb := Vector2(pen_x + (b.x + (1.0 - b.y) * slant) * char_w, base_y + b.y * char_h)
				_draw_sharpie_segment(alb, bmp, pa, pb, nib_r, rng)
		pen_x += adv * (0.62 if ch == " " or ch == "." else 1.0)


static func _draw_sharpie_segment(
	alb: Image,
	bmp: Image,
	a: Vector2,
	b: Vector2,
	nib_r: float,
	rng: RandomNumberGenerator
) -> void:
	var dist := a.distance_to(b)
	var steps := maxi(2, int(ceil(dist * 1.35)))
	var w := alb.get_width()
	var h := alb.get_height()
	var ink_col := Color(0.055, 0.058, 0.068, 1.0) # Rich permanent black Sharpie (subtle blue-black carbon tint)
	for s in range(steps + 1):
		var t := float(s) / float(steps)
		var p := a.lerp(b, t)
		# Tiny hand tremor + slight nib pooling at stroke endpoints
		var end_pool := 1.12 if (s == 0 or s == steps) else 1.0
		var r := nib_r * end_pool * rng.randf_range(0.92, 1.06)
		var cx := p.x + rng.randf_range(-0.32, 0.32)
		var cy := p.y + rng.randf_range(-0.32, 0.32)
		var x0 := maxi(0, int(floor(cx - r - 1.0)))
		var x1 := mini(w - 1, int(ceil(cx + r + 1.0)))
		var y0 := maxi(0, int(floor(cy - r - 1.0)))
		var y1 := mini(h - 1, int(ceil(cy + r + 1.0)))
		for py in range(y0, y1 + 1):
			for px in range(x0, x1 + 1):
				var d := Vector2(float(px) - cx, float(py) - cy).length()
				if d < r + 0.85:
					var alpha := clampf(1.0 - smoothstep(r - 0.55, r + 0.85, d), 0.0, 1.0) * 0.92
					var cur := alb.get_pixel(px, py)
					alb.set_pixel(px, py, cur.lerp(ink_col, alpha))
					var bh := bmp.get_pixel(px, py).r
					bmp.set_pixel(px, py, Color(lerpf(bh, 0.42, alpha * 0.35), 0.0, 0.0, 1.0))


static func _draw_scratch(alb: Image, bmp: Image, a: Vector2, b: Vector2) -> void:
	var steps := maxi(4, int(ceil(a.distance_to(b))))
	var w := alb.get_width(); var h := alb.get_height()
	for s in range(steps + 1):
		var p := a.lerp(b, float(s) / float(steps))
		var px := clampi(int(round(p.x)), 0, w - 1)
		var py := clampi(int(round(p.y)), 0, h - 1)
		var cur := alb.get_pixel(px, py)
		alb.set_pixel(px, py, cur.lightened(0.14))
		bmp.set_pixel(px, py, Color(0.22, 0.22, 0.22, 1.0))


static func _draw_bolt_mark(alb: Image, bmp: Image, c: Vector2, r: float) -> void:
	var w := alb.get_width(); var h := alb.get_height()
	for py in range(maxi(0, int(c.y - r - 2)), mini(h, int(c.y + r + 3))):
		for px in range(maxi(0, int(c.x - r - 2)), mini(w, int(c.x + r + 3))):
			var d := Vector2(float(px), float(py)).distance_to(c)
			if d < r:
				alb.set_pixel(px, py, Color(0.26, 0.27, 0.29, 1.0))
				bmp.set_pixel(px, py, Color(0.86, 0.86, 0.86, 1.0))
			elif d < r + 2.0:
				var cur := alb.get_pixel(px, py)
				alb.set_pixel(px, py, cur.darkened(0.28))


# ---------------------------------------------------------------------------
# MATERIALS & LOW-LEVEL SURFACETOOL HELPERS
# ---------------------------------------------------------------------------

static func _make_galvanized_pipe_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.68, 0.70, 0.72)
	m.metallic = 0.80
	m.roughness = 0.36
	return m


static func _make_cairn_basalt_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.36, 0.25, 0.19)
	m.metallic = 0.0
	m.roughness = 0.90
	return m


static func _commit_mesh(parent: Node3D, mname: String, st: SurfaceTool, mat: Material, shadow: bool) -> MeshInstance3D:
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.name = mname
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.set_meta("no_batch", true)
	parent.add_child(mi)
	return mi


static func _st_tri_uv(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, ua: Vector2, ub: Vector2, uc: Vector2) -> void:
	st.set_uv(ua); st.add_vertex(a)
	st.set_uv(ub); st.add_vertex(b)
	st.set_uv(uc); st.add_vertex(c)


static func _st_quad_cw(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	st.set_uv(Vector2(0, 0)); st.add_vertex(a)
	st.set_uv(Vector2(1, 0)); st.add_vertex(b)
	st.set_uv(Vector2(1, 1)); st.add_vertex(c)
	st.set_uv(Vector2(0, 0)); st.add_vertex(a)
	st.set_uv(Vector2(1, 1)); st.add_vertex(c)
	st.set_uv(Vector2(0, 1)); st.add_vertex(d)


static func _st_add_box(st: SurfaceTool, size: Vector3, xf: Transform3D) -> void:
	var hx := size.x * 0.5; var hy := size.y * 0.5; var hz := size.z * 0.5
	var p000 := xf * Vector3(-hx, -hy, -hz); var p100 := xf * Vector3( hx, -hy, -hz)
	var p110 := xf * Vector3( hx,  hy, -hz); var p010 := xf * Vector3(-hx,  hy, -hz)
	var p001 := xf * Vector3(-hx, -hy,  hz); var p101 := xf * Vector3( hx, -hy,  hz)
	var p111 := xf * Vector3( hx,  hy,  hz); var p011 := xf * Vector3(-hx,  hy,  hz)
	_st_quad_cw(st, p010, p110, p111, p011)
	_st_quad_cw(st, p001, p101, p100, p000)
	_st_quad_cw(st, p011, p111, p101, p001)
	_st_quad_cw(st, p110, p010, p000, p100)
	_st_quad_cw(st, p111, p110, p100, p101)
	_st_quad_cw(st, p010, p011, p001, p000)


static func _st_add_cyl(st: SurfaceTool, r_top: float, r_bot: float, h: float, segs: int, xf: Transform3D) -> void:
	var hy := h * 0.5
	var t_pts: Array[Vector3] = []
	var b_pts: Array[Vector3] = []
	for i in range(segs + 1):
		var ang := float(i % segs) * TAU / float(segs)
		t_pts.append(xf * Vector3(cos(ang) * r_top,  hy, sin(ang) * r_top))
		b_pts.append(xf * Vector3(cos(ang) * r_bot, -hy, sin(ang) * r_bot))
	var ct := xf * Vector3(0.0,  hy, 0.0)
	var cb := xf * Vector3(0.0, -hy, 0.0)
	for i in range(segs):
		_st_quad_cw(st, t_pts[i], b_pts[i], b_pts[i + 1], t_pts[i + 1])
		_st_tri_uv(st, ct, t_pts[i], t_pts[i + 1], Vector2(0.5, 0.5), Vector2(1, 0), Vector2(0, 1))
		_st_tri_uv(st, cb, b_pts[i + 1], b_pts[i], Vector2(0.5, 0.5), Vector2(0, 1), Vector2(1, 0))


static func _st_add_angular_cobble(st: SurfaceTool, pos: Vector3, scale_v: Vector3, rot: Vector3, seed_val: int) -> void:
	## Low-poly fractured volcanic basalt cobble for the signpost base cairn
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var phi := (1.0 + sqrt(5.0)) * 0.5
	var raw: Array[Vector3] = [
		Vector3(-1, phi, 0), Vector3(1, phi, 0), Vector3(-1, -phi, 0), Vector3(1, -phi, 0),
		Vector3(0, -1, phi), Vector3(0, 1, phi), Vector3(0, -1, -phi), Vector3(0, 1, -phi),
		Vector3(phi, 0, -1), Vector3(phi, 0, 1), Vector3(-phi, 0, -1), Vector3(-phi, 0, 1),
	]
	var xf := Transform3D(Basis.from_euler(rot), pos)
	var pts: Array[Vector3] = []
	for v: Vector3 in raw:
		var n := v.normalized() * rng.randf_range(0.76, 1.12)
		if n.y < -0.55:
			n.y = -0.55 # flat bedded bottom
		pts.append(xf * Vector3(n.x * scale_v.x, n.y * scale_v.y, n.z * scale_v.z))
	const TRIS := [
		Vector3i(0, 11, 5), Vector3i(0, 5, 1), Vector3i(0, 1, 7), Vector3i(0, 7, 10), Vector3i(0, 10, 11),
		Vector3i(1, 5, 9), Vector3i(5, 11, 4), Vector3i(11, 10, 2), Vector3i(10, 7, 6), Vector3i(7, 1, 8),
		Vector3i(3, 9, 4), Vector3i(3, 4, 2), Vector3i(3, 2, 6), Vector3i(3, 6, 8), Vector3i(3, 8, 9),
		Vector3i(4, 9, 5), Vector3i(2, 4, 11), Vector3i(6, 2, 10), Vector3i(8, 6, 7), Vector3i(9, 8, 1),
	]
	for t: Vector3i in TRIS:
		var a := pts[t.x]; var b := pts[t.y]; var c := pts[t.z]
		var center := (a + b + c) * (1.0 / 3.0) - pos
		if (c - a).cross(b - a).dot(center) < 0.0:
			var tmp := b; b = c; c = tmp
		_st_tri_uv(st, a, b, c, Vector2(0, 0), Vector2(1, 0), Vector2(0, 1))


static func _hash2(x: float, y: float) -> float:
	var v := sin(x * 127.1 + y * 311.7) * 43758.5453
	return v - floorf(v)
