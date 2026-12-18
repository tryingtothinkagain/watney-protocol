extends RefCounted
## Builds realistic Mars-habitat Under-Stair MEP Utilities and Bulk Consumables Storage
## across H1, H2, and H3 using sculpted/cylindrical PBR meshes and baked physical stencil textures
## (zero floating 3D labels, zero potted plants, full walkway and HydroLabManager clearances).

static var _tex_cache: Dictionary = {}
static var _mat_cache: Dictionary = {}

# Compact 5x7 uppercase bitmap glyphs for crisp baked NASA/industrial stencil textures
const GLYPHS := {
	"A": ["01110","10001","10001","11111","10001","10001","10001"],
	"B": ["11110","10001","10001","11110","10001","10001","11110"],
	"C": ["01111","10000","10000","10000","10000","10000","01111"],
	"D": ["11110","10001","10001","10001","10001","10001","11110"],
	"E": ["11111","10000","10000","11110","10000","10000","11111"],
	"F": ["11111","10000","10000","11110","10000","10000","10000"],
	"G": ["01111","10000","10000","10111","10001","10001","01110"],
	"H": ["10001","10001","10001","11111","10001","10001","10001"],
	"I": ["01110","00100","00100","00100","00100","00100","01110"],
	"K": ["10001","10010","10100","11000","10100","10010","10001"],
	"L": ["10000","10000","10000","10000","10000","10000","11111"],
	"M": ["10001","11011","10101","10001","10001","10001","10001"],
	"N": ["10001","11001","10101","10011","10001","10001","10001"],
	"O": ["01110","10001","10001","10001","10001","10001","01110"],
	"P": ["11110","10001","10001","11110","10000","10000","10000"],
	"R": ["11110","10001","10001","11110","10100","10010","10001"],
	"S": ["01111","10000","10000","01110","00001","00001","11110"],
	"T": ["11111","00100","00100","00100","00100","00100","00100"],
	"U": ["10001","10001","10001","10001","10001","10001","01110"],
	"V": ["10001","10001","10001","10001","10001","01010","00100"],
	"W": ["10001","10001","10001","10001","10101","11011","10001"],
	"Y": ["10001","10001","01010","00100","00100","00100","00100"],
	"Z": ["11111","00001","00010","00100","01000","10000","11111"],
	"0": ["01110","10011","10101","10101","11001","10001","01110"],
	"1": ["00100","01100","00100","00100","00100","00100","01110"],
	"2": ["01110","10001","00001","00110","01000","10000","11111"],
	"3": ["11110","00001","00001","01110","00001","00001","11110"],
	"4": ["00010","00110","01010","10010","11111","00010","00010"],
	"5": ["11111","10000","11110","00001","00001","10001","01110"],
	"6": ["01110","10000","11110","10001","10001","10001","01110"],
	"7": ["11111","00001","00010","00100","01000","01000","01000"],
	"8": ["01110","10001","10001","01110","10001","10001","01110"],
	"9": ["01110","10001","10001","01111","00001","00001","01110"],
	"J": ["00111","00010","00010","00010","10010","10010","01100"],
	"Q": ["01110","10001","10001","10001","10101","10010","01101"],
	"X": ["10001","10001","01010","00100","01010","10001","10001"],
	":": ["00000","00100","00100","00000","00100","00100","00000"],
	".": ["00000","00000","00000","00000","00000","00100","00100"],
	"%": ["11001","11010","00100","00100","01011","10011","00000"],
	"+": ["00000","00100","00100","11111","00100","00100","00000"],
	"-": ["00000","00000","00000","11111","00000","00000","00000"],
	"/": ["00001","00010","00010","00100","01000","01000","10000"],
	"(": ["00010","00100","01000","01000","01000","00100","00010"],
	")": ["01000","00100","00010","00010","00010","00100","01000"],
	" ": ["00000","00000","00000","00000","00000","00000","00000"],
}


static func build_under_stair_mep(sb: Node, parent: Node3D, sd: Dictionary) -> void:
	## Grounded Mars-habitat MEP alcove tucked strictly beneath the W->E basement stairwell
	## and against the Medical East wall (x = -2.25..+0.42, z = 0.80..1.90).
	## Zero obstruction to the spine walkway (z <= 0.65), STORAGE switch (z = 2.60), or stair foot (x >= 0.96).
	var root := Node3D.new()
	root.name = "UnderStairMEP"
	parent.add_child(root)

	var ftop: float = float(sd.basement_top) # -2.68 m
	var ceil_y: float = -0.15
	var wall_x: float = -2.25 # inner face of Medical East wall facing +X

	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.66, 0.70, 0.74))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.36, 0.40, 0.44))
	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.25, 0.28))
	var nema_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.54, 0.57, 0.58))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))
	var glycol_sup_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.46, 0.68))
	var glycol_ret_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.72, 0.36, 0.20))
	var valve_red_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.74, 0.20, 0.18))
	var filter_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.36, 0.58))
	var motor_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.24, 0.34, 0.44))
	var sump_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.30, 0.33, 0.36))
	var curb_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.46, 0.43, 0.36))
	var rubber_m: Material = sb.call("_pbr_mat", "rubber", Color(0.14, 0.15, 0.16))

	# --- 1. WALL-MOUNTED NEMA ELECTRICAL DISTRIBUTION / BREAKER PANEL (x = -2.25, z = 1.46) ---
	var p_z := 1.46
	var p_y := ftop + 1.32 # -1.36 m
	var p_d := 0.18
	var p_h := 0.84
	var p_w := 0.56
	sb.call("_prop_pbr_box", Vector3(p_d, p_h, p_w), nema_m, Vector3(wall_x + p_d * 0.5, p_y, p_z), root, true, true)
	# Beveled hinged outer door leaf + recessed latch + barrel hinges
	sb.call("_prop_pbr_box", Vector3(0.022, p_h - 0.04, p_w - 0.04), steel_m, Vector3(wall_x + p_d + 0.010, p_y, p_z), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.024, 0.12, 0.042), frame_m, Vector3(wall_x + p_d + 0.024, p_y - 0.02, p_z - p_w * 0.39), root, false, false)
	sb.call("_prop_cyl", 0.008, 0.008, 0.055, steel_dk_m, Vector3(wall_x + p_d + 0.036, p_y - 0.02, p_z - p_w * 0.39), root, Vector3(0.0, 0.0, PI * 0.5), false, 8)
	for hy: float in [-0.26, 0.26]:
		sb.call("_prop_cyl", 0.008, 0.008, 0.06, steel_dk_m, Vector3(wall_x + p_d + 0.012, p_y + hy, p_z + p_w * 0.47), root, Vector3.ZERO, false, 8)
	# Baked NEMA nameplate & high-voltage directory decal on door front (+X face)
	_add_decal_quad(root, Vector2(0.42, 0.58), _mat_nema_panel(), Vector3(wall_x + p_d + 0.023, p_y + 0.02, p_z), PI * 0.5)
	# Subtle status indicator LEDs along upper right of door
	sb.call("_emissive_box", Vector3(0.010, 0.016, 0.016), Color(0.18, 0.65, 0.32), Color(0.22, 0.85, 0.38), 1.4, Vector3(wall_x + p_d + 0.024, p_y + 0.33, p_z - 0.16), root)
	sb.call("_emissive_box", Vector3(0.010, 0.016, 0.016), Color(0.18, 0.65, 0.32), Color(0.22, 0.85, 0.38), 1.4, Vector3(wall_x + p_d + 0.024, p_y + 0.33, p_z - 0.12), root)
	sb.call("_emissive_box", Vector3(0.010, 0.016, 0.016), Color(0.75, 0.52, 0.14), Color(0.95, 0.68, 0.18), 1.1, Vector3(wall_x + p_d + 0.024, p_y + 0.33, p_z - 0.08), root)
	# 3 vertical EMT conduit risers from panel crown to basement ceiling with pipe clamps
	var cond_y0 := p_y + p_h * 0.5
	var cond_h := (ceil_y - 0.02) - cond_y0
	for cz_off: float in [-0.15, 0.0, 0.15]:
		var cz := p_z + cz_off
		sb.call("_prop_cyl", 0.014, 0.014, cond_h, steel_m, Vector3(wall_x + 0.08, cond_y0 + cond_h * 0.5, cz), root, Vector3.ZERO, false, 10)
		sb.call("_prop_cyl", 0.020, 0.020, 0.024, steel_dk_m, Vector3(wall_x + 0.08, cond_y0 + 0.012, cz), root, Vector3.ZERO, false, 10)
		sb.call("_prop_pbr_box", Vector3(0.11, 0.022, 0.042), frame_m, Vector3(wall_x + 0.055, cond_y0 + cond_h * 0.52, cz), root, false, false)
	# Overhead EMT feeder conduit turning East toward pump & manifold
	sb.call("_prop_cyl", 0.013, 0.013, 1.38, steel_m, Vector3(wall_x + 0.77, ceil_y - 0.06, p_z + 0.15), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)

	# --- 1B. 20 kWh LFP EMERGENCY UPS CABINET (directly beneath NEMA panel, x = -2.25..-1.81, z = 1.18..1.74) ---
	# Strictly inside west stair alcove (x1 = -1.81 <= start_x -0.96, y1 = -1.92 <= -0.35, clears twin tanks at x = -1.75)
	var ups_root := Node3D.new()
	ups_root.name = "UnderStair_LFP_UPS_20kWh"
	root.add_child(ups_root)
	var ups_x := wall_x + 0.22
	var ups_z := 1.46
	var ups_h := 0.76
	sb.call("_prop_pbr_box", Vector3(0.44, ups_h, 0.56), frame_m, Vector3(ups_x, ftop + ups_h * 0.5, ups_z), ups_root, true, true)
	sb.call("_prop_pbr_box", Vector3(0.020, 0.055, 0.54), brass_m, Vector3(ups_x + 0.225, ftop + ups_h - 0.06, ups_z), ups_root, false, false)
	sb.call("_emissive_box", Vector3(0.012, 0.022, 0.24), Color(0.10, 0.34, 0.18), Color(0.18, 0.90, 0.44), 1.20, Vector3(ups_x + 0.228, ftop + ups_h - 0.14, ups_z), ups_root)
	for vy: float in [0.16, 0.22, 0.28]:
		sb.call("_prop_pbr_box", Vector3(0.014, 0.016, 0.42), steel_dk_m, Vector3(ups_x + 0.225, ftop + vy, ups_z), ups_root, false, false)
	_add_decal_quad(ups_root, Vector2(0.40, 0.18), _mat_stencil("LFP_UPS_20KWH", Color(0.16, 0.20, 0.24), Color(0.84, 0.62, 0.16), "LFP UPS 20KWH", "8HR SURVIVAL"), Vector3(ups_x + 0.232, ftop + 0.46, ups_z), PI * 0.5)
	# Vertical armored DC feeder conduit linking LFP UPS into NEMA panel above
	sb.call("_prop_cyl", 0.018, 0.018, 0.20, steel_dk_m, Vector3(wall_x + 0.10, ftop + ups_h + 0.09, ups_z), ups_root, Vector3.ZERO, false, 10)

	# --- 2. WALL-MOUNTED CO2/DRY-CHEM FIRE EXTINGUISHER & EMERGENCY SHUTOFF (x = -2.14, z = 0.96) ---
	var ex_x := wall_x + 0.11
	var ex_z := 0.96
	var ex_y := ftop + 0.72
	var dome_ex := _sphere_mesh(0.072, 12, 8)
	sb.call("_prop_pbr_box", Vector3(0.035, 0.44, 0.09), frame_m, Vector3(wall_x + 0.018, ex_y, ex_z), root, false, false)
	sb.call("_prop_cyl", 0.072, 0.072, 0.38, valve_red_m, Vector3(ex_x, ex_y, ex_z), root, Vector3.ZERO, true, 16)
	sb.call("_prop_mesh", dome_ex, valve_red_m, Vector3(ex_x, ex_y + 0.19, ex_z), root, Vector3.ZERO, false)
	sb.call("_prop_cyl", 0.020, 0.024, 0.055, brass_m, Vector3(ex_x, ex_y + 0.27, ex_z), root, Vector3.ZERO, false, 10)
	sb.call("_prop_pbr_box", Vector3(0.09, 0.014, 0.024), frame_m, Vector3(ex_x + 0.03, ex_y + 0.295, ex_z), root, false, false)
	sb.call("_prop_cyl", 0.012, 0.026, 0.14, rubber_m, Vector3(ex_x + 0.055, ex_y + 0.16, ex_z + 0.05), root, Vector3(0.22, 0.0, -0.18), false, 10)
	_add_decal_quad(root, Vector2(0.095, 0.16), _mat_stencil("FIRE_EXT", Color(0.92, 0.91, 0.88), Color(0.76, 0.18, 0.16), "FIRE", "CO2/ABC"), Vector3(ex_x + 0.074, ex_y + 0.02, ex_z), PI * 0.5)

	# --- 3. TWIN STAINLESS POTABLE-WATER & PRESSURE-ACCUMULATOR EXPANSION TANKS (x = -1.54, z = 1.08 & 1.66) ---
	var tank_dome := _sphere_mesh(0.21, 18, 10)
	var tank_x := -1.54
	for tz_idx in range(2):
		var tz := 1.08 if tz_idx == 0 else 1.66
		var t_mat: Material = steel_m if tz_idx == 0 else glycol_sup_m
		# 3 bolted saddle legs + rubber feet
		for ang_i in range(3):
			var a := float(ang_i) * (TAU / 3.0) + 0.35
			var lx := tank_x + cos(a) * 0.16
			var lz := tz + sin(a) * 0.16
			sb.call("_prop_cyl", 0.018, 0.022, 0.24, frame_m, Vector3(lx, ftop + 0.12, lz), root, Vector3.ZERO, false, 8)
		# Main vertical pressure vessel cylinder + hemispherical domed top & bottom caps + welded seam bands
		var cy := ftop + 0.72
		sb.call("_prop_cyl", 0.21, 0.21, 0.74, t_mat, Vector3(tank_x, cy, tz), root, Vector3.ZERO, true, 20)
		sb.call("_prop_mesh", tank_dome, t_mat, Vector3(tank_x, cy + 0.37, tz), root, Vector3.ZERO, true)
		sb.call("_prop_mesh", tank_dome, t_mat, Vector3(tank_x, cy - 0.37, tz), root, Vector3.ZERO, false)
		for band_y: float in [cy - 0.34, cy + 0.34]:
			sb.call("_prop_cyl", 0.216, 0.216, 0.024, steel_dk_m, Vector3(tank_x, band_y, tz), root, Vector3.ZERO, false, 20)
		# Top boss + quarter-turn ball valve + brass dial pressure gauge facing East (+X)
		var top_y := cy + 0.59
		sb.call("_prop_cyl", 0.032, 0.038, 0.055, brass_m, Vector3(tank_x, top_y, tz), root, Vector3.ZERO, false, 12)
		sb.call("_prop_cyl", 0.018, 0.018, 0.16, steel_m, Vector3(tank_x, top_y + 0.10, tz), root, Vector3.ZERO, false, 10)
		# Quarter-turn red valve lever
		sb.call("_prop_cyl", 0.024, 0.024, 0.040, brass_m, Vector3(tank_x, top_y + 0.08, tz), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
		sb.call("_prop_pbr_box", Vector3(0.012, 0.016, 0.095), valve_red_m, Vector3(tank_x + 0.032, top_y + 0.09, tz + 0.03), root, false, false)
		# Circular pressure gauge housing + baked dial face
		var g_pos := Vector3(tank_x + 0.075, top_y + 0.12, tz)
		sb.call("_prop_cyl", 0.044, 0.044, 0.026, brass_m, g_pos, root, Vector3(0.0, 0.0, PI * 0.5), false, 16)
		_add_decal_quad(root, Vector2(0.074, 0.074), _mat_pressure_gauge(), g_pos + Vector3(0.015, 0.0, 0.0), PI * 0.5)
		# Simple collision proxy around tank footprint
		var col_box: MeshInstance3D = sb.call("_box", Vector3(0.44, 1.38, 0.44), Color.WHITE, Vector3(tank_x, ftop + 0.69, tz), root, 1.0, true)
		col_box.mesh = null
	# Overhead interconnecting stainless header joining both tanks east and dropping cleanly into the manifold
	var hdr_y := ftop + 1.48 # -1.20 m
	sb.call("_prop_cyl", 0.022, 0.022, 0.62, steel_m, Vector3(tank_x, hdr_y, 1.37), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	sb.call("_prop_cyl", 0.022, 0.022, 0.70, steel_m, Vector3(tank_x + 0.35, hdr_y, 1.37), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	sb.call("_prop_cyl", 0.022, 0.022, 0.52, steel_m, Vector3(tank_x + 0.70, hdr_y - 0.26, 1.37), root, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.028, 0.028, 0.044, brass_m, Vector3(tank_x + 0.70, hdr_y, 1.37), root, Vector3.ZERO, false, 10)

	# --- 4. GLYCOL THERMAL-LOOP & POTABLE DISTRIBUTION MANIFOLD + CIRCULATION PUMP + INLINE FILTERS ---
	# Positioned at x = -0.96..-0.30, z = 0.96..1.80 (max top y = -1.32 m, well clear of sloped stair stringers!)
	var mf_x0 := -0.94
	var mf_x1 := -0.34
	var mf_cx := (mf_x0 + mf_x1) * 0.5
	var mf_z := 1.24
	# Compact Unistrut steel equipment rack frame
	for ux: float in [mf_x0, mf_x1]:
		sb.call("_prop_pbr_box", Vector3(0.036, 1.04, 0.036), frame_m, Vector3(ux, ftop + 0.52, mf_z), root, false, true)
	for uy: float in [0.22, 0.66, 0.98]:
		sb.call("_prop_pbr_box", Vector3(mf_x1 - mf_x0 + 0.04, 0.034, 0.044), frame_m, Vector3(mf_cx, ftop + uy, mf_z), root, false, false)
	# Twin horizontal insulated glycol supply (blue) & return (terracotta) headers + stainless potable bus
	var pipes := [
		[ftop + 0.98, mf_z + 0.06, 0.028, glycol_sup_m],
		[ftop + 0.72, mf_z + 0.06, 0.028, glycol_ret_m],
		[ftop + 0.46, mf_z + 0.06, 0.022, steel_m],
	]
	for p_cfg: Array in pipes:
		var py: float = float(p_cfg[0])
		var pz: float = float(p_cfg[1])
		var pr: float = float(p_cfg[2])
		var pm: Material = p_cfg[3]
		sb.call("_prop_cyl", pr, pr, 0.76, pm, Vector3(mf_cx, py, pz), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
		# Bolted flanges at both ends
		for fx: float in [mf_x0 + 0.06, mf_x1 - 0.06]:
			sb.call("_prop_cyl", pr * 1.65, pr * 1.65, 0.018, steel_dk_m, Vector3(fx, py, pz), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	# 3 spoked shutoff valve handwheels on the distribution manifold (facing South/North access)
	for vi in range(3):
		var vx := mf_x0 + 0.14 + float(vi) * 0.19
		var vy := ftop + (0.98 if vi == 0 else (0.72 if vi == 1 else 0.46))
		_add_handwheel_valve(sb, root, Vector3(vx, vy, mf_z + 0.12), brass_m, valve_red_m)

	# --- 4B. 15 kWth BRAZED-PLATE GLYCOL INTERFACE HEAT EXCHANGER (IFHX) ON MANIFOLD RACK ---
	# Strictly inside Zone A manifold collider (x = -0.98..-0.24, y <= -1.62) for zero stair clearance impact
	var ifhx_root := Node3D.new()
	ifhx_root.name = "UnderStair_Glycol_IFHX_15kW"
	root.add_child(ifhx_root)
	var hx_x := -0.60
	var hx_z := 1.04
	var hx_y := ftop + 0.58
	sb.call("_prop_pbr_box", Vector3(0.24, 0.42, 0.14), steel_m, Vector3(hx_x, hx_y, hx_z), ifhx_root, false, true)
	for pl_i in range(5):
		sb.call("_prop_pbr_box", Vector3(0.246, 0.38, 0.008), steel_dk_m, Vector3(hx_x, hx_y, hx_z - 0.048 + float(pl_i) * 0.024), ifhx_root, false, false)
	for port_cfg: Array in [[-0.07, 0.14, glycol_sup_m], [0.07, 0.14, glycol_ret_m], [-0.07, -0.14, glycol_sup_m], [0.07, -0.14, glycol_ret_m]]:
		sb.call("_prop_cyl", 0.018, 0.018, 0.12, port_cfg[2], Vector3(hx_x + float(port_cfg[0]), hx_y + float(port_cfg[1]), hx_z + 0.10), ifhx_root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	_add_decal_quad(ifhx_root, Vector2(0.20, 0.10), _mat_stencil("IFHX_15KW", Color(0.18, 0.22, 0.26), Color(0.22, 0.48, 0.70), "IFHX 15KW", "PG LOOP"), Vector3(hx_x, hx_y, hx_z - 0.074), PI)

	# Twin vertical cylindrical inline canister particulate & UV-sterilizer filter housings (x = -0.84, z = 0.94 & 1.12)
	for fi in range(2):
		var fz := 0.96 if fi == 0 else 1.54
		var fx := -0.86
		var f_mat: Material = filter_blu_m if fi == 0 else steel_m
		sb.call("_prop_cyl", 0.072, 0.072, 0.56, f_mat, Vector3(fx, ftop + 0.54, fz), root, Vector3.ZERO, true, 16)
		sb.call("_prop_cyl", 0.084, 0.084, 0.065, frame_m, Vector3(fx, ftop + 0.84, fz), root, Vector3.ZERO, false, 16)
		sb.call("_prop_cyl", 0.072, 0.048, 0.055, f_mat, Vector3(fx, ftop + 0.23, fz), root, Vector3.ZERO, false, 14)
		sb.call("_prop_cyl", 0.016, 0.016, 0.22, steel_m, Vector3(fx, ftop + 0.96, fz), root, Vector3.ZERO, false, 10)

	# Finned electric motor + spiral volute circulation pump on rubber vibration pad (x = -0.56, z = 1.66)
	var pm_x := -0.56
	var pm_z := 1.66
	sb.call("_prop_pbr_box", Vector3(0.42, 0.045, 0.28), rubber_m, Vector3(pm_x, ftop + 0.023, pm_z), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.36, 0.055, 0.22), frame_m, Vector3(pm_x, ftop + 0.072, pm_z), root, false, false)
	# Finned cylindrical motor body (horizontal along X) + cooling ribs + junction box + volute
	sb.call("_prop_cyl", 0.105, 0.105, 0.24, motor_m, Vector3(pm_x - 0.04, ftop + 0.21, pm_z), root, Vector3(0.0, 0.0, PI * 0.5), true, 16)
	for fin_i in range(6):
		var fin_x := pm_x - 0.13 + float(fin_i) * 0.036
		sb.call("_prop_cyl", 0.118, 0.118, 0.009, steel_dk_m, Vector3(fin_x, ftop + 0.21, pm_z), root, Vector3(0.0, 0.0, PI * 0.5), false, 16)
	sb.call("_prop_pbr_box", Vector3(0.085, 0.065, 0.085), frame_m, Vector3(pm_x - 0.05, ftop + 0.34, pm_z), root, false, false)
	# Spiral cast volute + vertical discharge riser into manifold
	sb.call("_prop_cyl", 0.125, 0.125, 0.085, steel_dk_m, Vector3(pm_x + 0.12, ftop + 0.21, pm_z), root, Vector3(0.0, 0.0, PI * 0.5), true, 16)
	sb.call("_prop_cyl", 0.024, 0.024, 0.44, glycol_sup_m, Vector3(pm_x + 0.12, ftop + 0.48, pm_z), root, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.024, 0.024, 0.36, glycol_sup_m, Vector3(pm_x + 0.12, ftop + 0.70, pm_z - 0.18), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)

	# --- 5. COMPACT GRAYWATER LIFT SUMP & PUMP MANIFOLD ON CONTAINMENT CURB (x = +0.06, z = 1.35) ---
	# Strictly capped below y = -2.10 m so it stays >= 15 cm below lower stair treads & stringers!
	var sm_x := 0.04
	var sm_z := 1.35
	# Raised secondary containment curb + recessed inner floor
	sb.call("_prop_pbr_box", Vector3(0.56, 0.030, 0.66), sump_m, Vector3(sm_x, ftop + 0.015, sm_z), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.58, 0.075, 0.036), curb_m, Vector3(sm_x, ftop + 0.038, sm_z - 0.32), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.58, 0.075, 0.036), curb_m, Vector3(sm_x, ftop + 0.038, sm_z + 0.32), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.036, 0.075, 0.66), curb_m, Vector3(sm_x - 0.28, ftop + 0.038, sm_z), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.036, 0.075, 0.66), curb_m, Vector3(sm_x + 0.28, ftop + 0.038, sm_z), root, false, false)
	# Sealed cylindrical graywater lift basin + bolted inspection lid + check-valve discharge riser
	sb.call("_prop_cyl", 0.19, 0.20, 0.36, sump_m, Vector3(sm_x, ftop + 0.21, sm_z), root, Vector3.ZERO, true, 18)
	sb.call("_prop_cyl", 0.21, 0.21, 0.028, steel_dk_m, Vector3(sm_x, ftop + 0.40, sm_z), root, Vector3.ZERO, false, 18)
	sb.call("_prop_cyl", 0.022, 0.022, 0.16, steel_m, Vector3(sm_x - 0.06, ftop + 0.49, sm_z), root, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.032, 0.032, 0.055, brass_m, Vector3(sm_x - 0.06, ftop + 0.47, sm_z), root, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.022, 0.022, 0.38, steel_m, Vector3(sm_x - 0.25, ftop + 0.56, sm_z), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	# Float-switch control box on west curb lip
	sb.call("_prop_pbr_box", Vector3(0.09, 0.12, 0.12), nema_m, Vector3(sm_x - 0.18, ftop + 0.14, sm_z + 0.22), root, false, false)

	# Stepped collision proxies matching the descending stair slope so every collider stays >= 45 cm
	# below the stair ramp plane (y_ramp(x) = living_top - ((x - start_x) / run_len) * drop).
	# Zone A: manifold rack + inline filters + circulation pump (x = -0.98..-0.24, top y = -1.62 vs ramp -0.89 at x=-0.24)
	var mf_col: MeshInstance3D = sb.call("_box", Vector3(0.74, 1.06, 0.94), Color.WHITE, Vector3(-0.61, ftop + 0.53, 1.35), root, 1.0, true)
	mf_col.mesh = null
	# Zone B: low graywater lift sump + curb (x = -0.25..+0.33, top y = -2.22 vs ramp -1.74 at x=+0.33)
	var sump_col: MeshInstance3D = sb.call("_box", Vector3(0.58, 0.46, 0.68), Color.WHITE, Vector3(sm_x, ftop + 0.23, sm_z), root, 1.0, true)
	sump_col.mesh = null


static func build_bulk_storage(sb: Node, parent: Node3D, is_h1: bool = false, hab_name: String = "") -> void:
	## Outfits Basement Shared Storage across H1, H2, and H3 with NASA/hard-engineering
	## mission consumables: ECLSS gas bottles & CO2/HEPA/RO filtration, spill-pallet fluid drums,
	## mechanical/electrical/EVA wear parts, per-hab Bay 3A specialty rack (H2 Agronomy / H3 Ceramics+xEMU),
	## and Nomex CTBs.
	## Strictly clears stairs, columns (2.35 & 6.70, z=2.35), STORAGE switch (-2.245, z=2.60),
	## and H2 Utility Water Outlet (8.36, z=5.44 -> entire x=7.25..9.45 north wall kept wide open!).
	var eff_hab := hab_name
	if eff_hab.is_empty():
		eff_hab = "H1" if is_h1 else "H2_PLAYER"
	var root := Node3D.new()
	root.name = "BulkConsumablesStorage"
	parent.add_child(root)

	var ftop: float = -2.68 # BASEMENT_Y + FLOOR_T * 0.5
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.64, 0.68, 0.72))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.32, 0.36, 0.40))
	var rack_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.24, 0.27, 0.31))
	var shelf_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.46, 0.49, 0.52))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))
	var rubber_m: Material = sb.call("_pbr_mat", "rubber", Color(0.14, 0.15, 0.16))
	var spill_yel_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.84, 0.66, 0.14))
	var hdpe_wht_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.86, 0.87, 0.85))
	var hdpe_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.38, 0.64))
	var drum_grn_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.46, 0.36))
	var drum_gry_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.34, 0.38, 0.42))
	var nomex_tan_m: Material = sb.call("_pbr_mat", "linen", Color(0.72, 0.66, 0.54))
	var nomex_olv_m: Material = sb.call("_pbr_mat", "linen", Color(0.44, 0.48, 0.40))
	var nomex_gry_m: Material = sb.call("_pbr_mat", "linen", Color(0.56, 0.58, 0.60))
	var strap_m: Material = sb.call("_pbr_mat", "knit", Color(0.18, 0.20, 0.22))
	var bale_rw_m: Material = sb.call("_pbr_mat", "linen", Color(0.64, 0.58, 0.44))
	var bale_coir_m: Material = sb.call("_pbr_mat", "linen", Color(0.46, 0.34, 0.24))
	var case_blk_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.20, 0.23))
	var copper_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.74, 0.42, 0.26))
	var cap_red_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.72, 0.22, 0.20))

	# =========================================================================
	# BAY 1: NORTH-WEST WALL — HIGH-PRESSURE GAS CYLINDERS + ECLSS FILTRATION
	# =========================================================================

	# 1A. High-Pressure Gas Cylinder Bottle Rack (x = -1.92..-0.24, z = 5.18, facing South -Z)
	var gr_x0 := -1.92
	var gr_x1 := -0.24
	var gr_cx := (gr_x0 + gr_x1) * 0.5
	var gr_z := 5.18
	var gr_w := gr_x1 - gr_x0
	sb.call("_prop_pbr_box", Vector3(gr_w, 0.055, 0.50), rack_m, Vector3(gr_cx, ftop + 0.028, gr_z), root, true, true)
	sb.call("_prop_pbr_box", Vector3(gr_w, 1.05, 0.035), rack_m, Vector3(gr_cx, ftop + 0.56, gr_z + 0.23), root, false, false)
	for gx: float in [gr_x0 + 0.03, gr_cx, gr_x1 - 0.03]:
		sb.call("_prop_pbr_box", Vector3(0.045, 1.08, 0.045), rack_m, Vector3(gx, ftop + 0.54, gr_z - 0.21), root, false, false)
		sb.call("_prop_pbr_box", Vector3(0.045, 1.08, 0.045), rack_m, Vector3(gx, ftop + 0.54, gr_z + 0.22), root, false, false)
	# Twin steel restraint safety-bar straps across cylinder mid/upper girth
	for bar_y: float in [0.56, 0.96]:
		sb.call("_prop_pbr_box", Vector3(gr_w, 0.036, 0.024), spill_yel_m, Vector3(gr_cx, ftop + bar_y, gr_z - 0.22), root, false, false)

	var cyl_dome := _sphere_mesh(0.112, 14, 8)
	var gas_specs := [
		["O2",  Color(0.24, 0.56, 0.34), Color(0.90, 0.92, 0.90)], # NASA/CGA O2 green body, white shoulder
		["O2",  Color(0.24, 0.56, 0.34), Color(0.90, 0.92, 0.90)],
		["N2",  Color(0.22, 0.25, 0.30), Color(0.62, 0.66, 0.70)], # N2 dark slate body, light gray shoulder
		["N2",  Color(0.22, 0.25, 0.30), Color(0.62, 0.66, 0.70)],
		["CO2", Color(0.46, 0.48, 0.50), Color(0.76, 0.78, 0.80)], # CO2 industrial gray
		["AR",  Color(0.20, 0.44, 0.56), Color(0.56, 0.74, 0.82)], # Argon teal-blue
	]
	for gi in range(gas_specs.size()):
		var spec: Array = gas_specs[gi]
		var gx := gr_x0 + 0.16 + float(gi) * 0.272
		var body_m: Material = sb.call("_pbr_mat", "powdercoat", spec[1])
		var shld_m: Material = sb.call("_pbr_mat", "powdercoat", spec[2])
		sb.call("_prop_cyl", 0.112, 0.112, 1.06, body_m, Vector3(gx, ftop + 0.585, gr_z), root, Vector3.ZERO, true, 16)
		sb.call("_prop_mesh", cyl_dome, shld_m, Vector3(gx, ftop + 1.115, gr_z), root, Vector3.ZERO, false)
		# Brass CGA valve stem + protective tulip steel valve guard collar
		sb.call("_prop_cyl", 0.018, 0.024, 0.095, brass_m, Vector3(gx, ftop + 1.255, gr_z), root, Vector3.ZERO, false, 10)
		sb.call("_prop_cyl", 0.056, 0.062, 0.11, steel_dk_m, Vector3(gx, ftop + 1.24, gr_z), root, Vector3.ZERO, false, 12)
		# Crisp baked gas identification stencil on front (-Z) face
		_add_decal_quad(root, Vector2(0.14, 0.10), _mat_stencil("GAS_" + String(spec[0]), Color(0.92, 0.92, 0.90), spec[1], String(spec[0]), "HP GAS"), Vector3(gx, ftop + 0.78, gr_z - 0.116), PI)
	var gr_col: MeshInstance3D = sb.call("_box", Vector3(gr_w, 1.38, 0.54), Color.WHITE, Vector3(gr_cx, ftop + 0.69, gr_z), root, 1.0, true)
	gr_col.mesh = null

	# 1B. ECLSS Atmosphere & Water Filtration Shelving Rack (x = +0.06..+2.06, z = 5.14, facing South -Z)
	var ec_cx := 1.06
	var ec_z := 5.14
	var ec_w := 2.00
	var ec_tiers := [0.16, 0.66, 1.18, 1.68]
	_build_industrial_rack(sb, root, Vector3(ec_cx, ftop, ec_z), ec_w, 0.56, 2.02, ec_tiers, 0.0, rack_m, shelf_m)

	# Tier 0 (y = 0.16): Cylindrical RO membrane FRP pressure vessels + inline water filter cartridges
	for ri in range(2):
		var rz := ec_z - 0.12 + float(ri) * 0.24
		sb.call("_prop_cyl", 0.082, 0.082, 0.92, hdpe_wht_m, Vector3(ec_cx - 0.44, ftop + 0.255, rz), root, Vector3(0.0, 0.0, PI * 0.5), true, 16)
		for ex_off: float in [-0.46, 0.46]:
			sb.call("_prop_cyl", 0.088, 0.088, 0.042, case_blk_m, Vector3(ec_cx - 0.44 + ex_off, ftop + 0.255, rz), root, Vector3(0.0, 0.0, PI * 0.5), false, 16)
	# Vertical inline water filter cartridges on east side of Tier 0
	for wi in range(5):
		var wx := ec_cx + 0.22 + float(wi) * 0.16
		for wz_off: float in [-0.11, 0.11]:
			sb.call("_prop_cyl", 0.056, 0.056, 0.34, hdpe_blu_m if wi % 2 == 0 else hdpe_wht_m, Vector3(wx, ftop + 0.345, ec_z + wz_off), root, Vector3.ZERO, false, 14)
			sb.call("_prop_cyl", 0.060, 0.060, 0.032, case_blk_m, Vector3(wx, ftop + 0.525, ec_z + wz_off), root, Vector3.ZERO, false, 14)

	# Tier 1 (y = 0.66): Racks of cylindrical LiOH / zeolite CO2 scrubber cartridges (end-caps, pull handles, bands)
	var lioh_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.56, 0.62, 0.56))
	for li in range(8):
		var lx := ec_cx - 0.84 + float(li) * 0.24
		for lz_off: float in [-0.11, 0.11]:
			var lpos := Vector3(lx, ftop + 0.865, ec_z + lz_off)
			sb.call("_prop_cyl", 0.078, 0.078, 0.36, lioh_m, lpos, root, Vector3.ZERO, true, 14)
			sb.call("_prop_cyl", 0.082, 0.082, 0.026, case_blk_m, lpos + Vector3(0.0, 0.18, 0.0), root, Vector3.ZERO, false, 14)
			sb.call("_prop_cyl", 0.082, 0.082, 0.026, case_blk_m, lpos + Vector3(0.0, -0.18, 0.0), root, Vector3.ZERO, false, 14)
			sb.call("_prop_cyl", 0.080, 0.080, 0.038, spill_yel_m if li < 4 else hdpe_blu_m, lpos + Vector3(0.0, 0.04, 0.0), root, Vector3.ZERO, false, 14)
			# Molded top D-ring pull handle
			sb.call("_prop_pbr_box", Vector3(0.075, 0.024, 0.014), steel_m, lpos + Vector3(0.0, 0.205, 0.0), root, false, false)

	# Tier 2 (y = 1.18): Stacked pleated HEPA & activated-carbon filter cassettes
	var hepa_med_m := _mat_pleated_filter(Color(0.84, 0.85, 0.82), Color(0.64, 0.66, 0.64))
	var carb_med_m := _mat_pleated_filter(Color(0.24, 0.26, 0.28), Color(0.14, 0.15, 0.17))
	for stack_i in range(4):
		var sx := ec_cx - 0.72 + float(stack_i) * 0.48
		var is_carb := (stack_i >= 2)
		for lay in range(3):
			var cy := ftop + 1.245 + float(lay) * 0.115
			sb.call("_prop_pbr_box", Vector3(0.42, 0.095, 0.44), steel_m, Vector3(sx, cy, ec_z), root, false, true)
			_add_decal_quad(root, Vector2(0.38, 0.072), carb_med_m if is_carb else hepa_med_m, Vector3(sx, cy, ec_z - 0.222), PI)

	# Tier 3 (y = 1.68): Sealed desiccant drums & spare ECLSS cartridges
	for di in range(5):
		var dx := ec_cx - 0.76 + float(di) * 0.38
		sb.call("_prop_cyl", 0.12, 0.12, 0.28, hdpe_wht_m, Vector3(dx, ftop + 1.835, ec_z), root, Vector3.ZERO, false, 14)
		sb.call("_prop_cyl", 0.126, 0.126, 0.030, hdpe_blu_m, Vector3(dx, ftop + 1.985, ec_z), root, Vector3.ZERO, false, 14)
	_add_decal_quad(root, Vector2(0.48, 0.10), _mat_stencil("BAY_ECLSS", Color(0.18, 0.22, 0.26), Color(0.24, 0.56, 0.46), "ECLSS", "LIOH HEPA RO"), Vector3(ec_cx, ftop + 2.00, ec_z - 0.285), PI)

	# =========================================================================
	# BAY 2: NORTH-CENTER WALL — SPILL PALLET FLUID DRUMS + WEAR-PARTS RACK
	# =========================================================================

	# 2A. Spill-Containment Fluid Drum Pallet (x = +2.46..+4.36, z = 5.04, facing South -Z)
	var sp_cx := 3.41
	var sp_z := 5.04
	sb.call("_prop_pbr_box", Vector3(1.88, 0.13, 0.84), spill_yel_m, Vector3(sp_cx, ftop + 0.065, sp_z), root, true, true)
	sb.call("_prop_pbr_box", Vector3(1.80, 0.018, 0.76), case_blk_m, Vector3(sp_cx, ftop + 0.135, sp_z), root, false, false)
	# 3 sculpted ribbed 55-gal sealed fluid drums (Glycol, H2O2 Sanitizer, Vacuum Pump Oil)
	var drum_defs := [
		[sp_cx - 0.62, hdpe_blu_m, "GLYCOL", "COOLANT"],
		[sp_cx - 0.08, drum_grn_m, "H2O2",   "SANITIZE"],
		[sp_cx + 0.46, drum_gry_m, "OIL",    "VAC PUMP"],
	]
	for d_def: Array in drum_defs:
		var dx: float = float(d_def[0])
		var dm: Material = d_def[1]
		var dy := ftop + 0.145 + 0.41
		sb.call("_prop_cyl", 0.235, 0.235, 0.82, dm, Vector3(dx, dy, sp_z + 0.04), root, Vector3.ZERO, true, 20)
		for hoop_y: float in [-0.39, -0.14, 0.14, 0.39]:
			sb.call("_prop_cyl", 0.244, 0.244, 0.022, steel_dk_m, Vector3(dx, dy + hoop_y, sp_z + 0.04), root, Vector3.ZERO, false, 20)
		# Top bung plugs
		sb.call("_prop_cyl", 0.028, 0.028, 0.025, brass_m, Vector3(dx - 0.08, dy + 0.422, sp_z - 0.04), root, Vector3.ZERO, false, 10)
		sb.call("_prop_cyl", 0.018, 0.018, 0.025, steel_m, Vector3(dx + 0.09, dy + 0.422, sp_z + 0.08), root, Vector3.ZERO, false, 10)
		_add_decal_quad(root, Vector2(0.28, 0.18), _mat_stencil("DRUM_" + String(d_def[2]), Color(0.92, 0.91, 0.88), spill_yel_m.albedo_color if spill_yel_m is StandardMaterial3D else Color(0.84, 0.66, 0.14), String(d_def[2]), String(d_def[3])), Vector3(dx, dy + 0.04, sp_z - 0.20), PI)
	# 2 vented 20 L HDPE chemical carboys on east end of spill pallet
	for ci in range(2):
		var cz := sp_z - 0.14 + float(ci) * 0.30
		var cx := sp_cx + 0.80
		sb.call("_prop_pbr_box", Vector3(0.22, 0.36, 0.24), hdpe_wht_m, Vector3(cx, ftop + 0.145 + 0.18, cz), root, false, true)
		sb.call("_prop_cyl", 0.028, 0.032, 0.045, cap_red_m if ci == 0 else hdpe_blu_m, Vector3(cx, ftop + 0.145 + 0.38, cz - 0.04), root, Vector3.ZERO, false, 10)
	var sp_col: MeshInstance3D = sb.call("_box", Vector3(1.88, 1.00, 0.86), Color.WHITE, Vector3(sp_cx, ftop + 0.50, sp_z), root, 1.0, true)
	sp_col.mesh = null

	# 2B. Mechanical / Electrical / EVA Wear-Parts Utility Rack (x = +4.72..+6.92, z = 5.14, facing South -Z)
	var mp_cx := 5.82
	var mp_z := 5.14
	var mp_w := 2.20
	var mp_tiers := [0.16, 0.66, 1.18, 1.68]
	_build_industrial_rack(sb, root, Vector3(mp_cx, ftop, mp_z), mp_w, 0.56, 2.02, mp_tiers, 0.0, rack_m, shelf_m)

	# Tier 0: EVA suit battery packs + glove-liner/boot-tread rugged polymer totes
	for ti in range(4):
		var tx := mp_cx - 0.78 + float(ti) * 0.52
		var is_bat := (ti < 2)
		sb.call("_prop_pbr_box", Vector3(0.42, 0.28, 0.42), case_blk_m if is_bat else drum_gry_m, Vector3(tx, ftop + 0.315, mp_z), root, false, true)
		sb.call("_prop_pbr_box", Vector3(0.44, 0.035, 0.44), spill_yel_m if is_bat else rack_m, Vector3(tx, ftop + 0.465, mp_z), root, false, false)
		_add_decal_quad(root, Vector2(0.28, 0.11), _mat_stencil("EVA_" + str(ti), Color(0.90, 0.90, 0.88), Color(0.84, 0.60, 0.16) if is_bat else Color(0.32, 0.46, 0.58), "EVA BAT" if is_bat else "EVA GLOVE", "SPARES"), Vector3(tx, ftop + 0.315, mp_z - 0.214), PI)

	# Tier 1: O-ring / airlock hatch-seal kits + coiled elastomer torus seals + pump impeller kits
	for ki in range(3):
		var kx := mp_cx - 0.76 + float(ki) * 0.42
		sb.call("_prop_pbr_box", Vector3(0.34, 0.14, 0.32), case_blk_m, Vector3(kx, ftop + 0.745, mp_z + 0.04), root, false, true)
		sb.call("_prop_pbr_box", Vector3(0.34, 0.022, 0.04), spill_yel_m, Vector3(kx, ftop + 0.745, mp_z - 0.125), root, false, false)
	# Coiled black elastomer hatch-seal torus loops beside kit cases
	var torus_seal := _torus_mesh(0.11, 0.018)
	for si in range(4):
		sb.call("_prop_mesh", torus_seal, rubber_m, Vector3(mp_cx + 0.36, ftop + 0.70 + float(si) * 0.038, mp_z), root, Vector3.ZERO, false)
	# Cylindrical pump impeller/diaphragm rebuild canisters
	for pi in range(3):
		sb.call("_prop_cyl", 0.075, 0.075, 0.22, steel_dk_m, Vector3(mp_cx + 0.66 + float(pi) * 0.16, ftop + 0.785, mp_z), root, Vector3.ZERO, false, 14)

	# Tier 2: Horizontal axle-mounted wire/hose/solder spools + cylindrical shop-wiper rolls
	sb.call("_prop_cyl", 0.014, 0.014, 1.02, steel_m, Vector3(mp_cx - 0.50, ftop + 1.38, mp_z), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	var spool_mats := [copper_m, hdpe_blu_m, cap_red_m, spill_yel_m, rubber_m]
	for spi in range(spool_mats.size()):
		var spx := mp_cx - 0.90 + float(spi) * 0.20
		sb.call("_prop_cyl", 0.115, 0.115, 0.13, spool_mats[spi], Vector3(spx, ftop + 1.38, mp_z), root, Vector3(0.0, 0.0, PI * 0.5), true, 16)
		for fl_x: float in [-0.07, 0.07]:
			sb.call("_prop_cyl", 0.145, 0.145, 0.012, case_blk_m, Vector3(spx + fl_x, ftop + 1.38, mp_z), root, Vector3(0.0, 0.0, PI * 0.5), false, 16)
	# Abrasive wiper rolls (cylindrical lint-free shop-towel drums) & thermal-paste canisters
	for wi in range(4):
		var wx := mp_cx + 0.24 + float(wi) * 0.22
		sb.call("_prop_cyl", 0.095, 0.095, 0.26, hdpe_wht_m if wi < 2 else hdpe_blu_m, Vector3(wx, ftop + 1.325, mp_z), root, Vector3.ZERO, false, 16)
		sb.call("_prop_cyl", 0.028, 0.028, 0.27, case_blk_m, Vector3(wx, ftop + 1.325, mp_z), root, Vector3.ZERO, false, 10)

	# Tier 3: Bundled padded cylindrical shipping tubes of spare LED grow-bar tubes
	var tube_m: Material = sb.call("_pbr_mat", "linen", Color(0.66, 0.54, 0.38))
	for row_y in range(2):
		for col_z in range(3):
			var ty := ftop + 1.755 + float(row_y) * 0.11
			var tz := mp_z - 0.14 + float(col_z) * 0.13
			sb.call("_prop_cyl", 0.052, 0.052, 1.88, tube_m, Vector3(mp_cx, ty, tz), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
			for cap_x: float in [-0.94, 0.94]:
				sb.call("_prop_cyl", 0.055, 0.055, 0.022, cap_red_m, Vector3(mp_cx + cap_x, ty, tz), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	_add_decal_quad(root, Vector2(0.52, 0.10), _mat_stencil("BAY_MECH", Color(0.18, 0.22, 0.26), Color(0.76, 0.52, 0.18), "SPARES", "SEALS LED EVA"), Vector3(mp_cx, ftop + 2.00, mp_z - 0.285), PI)

	# =========================================================================
	# (NOTE: x = 7.25..9.45 along North wall z = 5.50 intentionally kept WIDE OPEN
	#  for H2's HydroLabManager Basement Utility Water Outlet at Vector3(8.36, -2.68, 5.44)!)
	# =========================================================================

	# =========================================================================
	# BAY 3: EAST WALL — AGRONOMY BULK NUTRIENT SALTS + CREW NOMEX CTB RACK
	# =========================================================================

	# 3A. Hab-Specific East Wall Rack (x = 10.64, z = 3.55..5.35, facing West -X):
	#     - H1: Omitted so the NE solid-slab corner houses H1-GYM-01.
	#     - H2_PLAYER: Agronomy Bulk Nutrient-Salt & Plug-Bale Rack (STRICTLY H2 ONLY!).
	#     - H3: Ceramics / Basalt-Spares & xEMU Seal Rack!
	if eff_hab == "H2_PLAYER" or eff_hab == "H2":
		var agro_rack_root := Node3D.new()
		agro_rack_root.name = "H2_AgronomyStorageRack"
		root.add_child(agro_rack_root)
		var ag_x := 10.64
		var ag_cz := 4.45
		var ag_len := 1.80
		var ag_tiers := [0.16, 0.72, 1.32]
		_build_industrial_rack(sb, agro_rack_root, Vector3(ag_x, ftop, ag_cz), ag_len, 0.56, 1.96, ag_tiers, -PI * 0.5, rack_m, shelf_m)

		# Tier 0 (y = 0.16): 4 sealed cylindrical 20 L dry nutrient-salt buckets + acid/base pH carboys
		var salt_defs := [
			[ag_cz - 0.68, "CA(NO3)2", "NUTRIENT", Color(0.24, 0.52, 0.36)],
			[ag_cz - 0.32, "KH2PO4",   "NUTRIENT", Color(0.22, 0.44, 0.68)],
			[ag_cz + 0.04, "MGSO4",    "NUTRIENT", Color(0.46, 0.38, 0.62)],
			[ag_cz + 0.40, "FE-DTPA",  "CHELATE",  Color(0.68, 0.38, 0.18)],
		]
		for s_def: Array in salt_defs:
			var sz: float = float(s_def[0])
			var lid_m: Material = sb.call("_pbr_mat", "powdercoat", s_def[3])
			sb.call("_prop_cyl", 0.145, 0.132, 0.38, hdpe_wht_m, Vector3(ag_x, ftop + 0.365, sz), agro_rack_root, Vector3.ZERO, true, 16)
			sb.call("_prop_cyl", 0.154, 0.154, 0.032, lid_m, Vector3(ag_x, ftop + 0.57, sz), agro_rack_root, Vector3.ZERO, false, 16)
			_add_decal_quad(agro_rack_root, Vector2(0.20, 0.14), _mat_stencil("SALT_" + String(s_def[1]), Color(0.94, 0.94, 0.92), s_def[3], String(s_def[1]), String(s_def[2])), Vector3(ag_x - 0.148, ftop + 0.37, sz), -PI * 0.5)
		# Acid/base pH carboys (HNO3 / KOH) inside mini spill tray at north end of Tier 0
		sb.call("_prop_pbr_box", Vector3(0.48, 0.045, 0.32), spill_yel_m, Vector3(ag_x, ftop + 0.195, ag_cz + 0.72), agro_rack_root, false, false)
		for ci in range(2):
			var cx := ag_x - 0.11 + float(ci) * 0.22
			sb.call("_prop_pbr_box", Vector3(0.18, 0.32, 0.22), hdpe_wht_m, Vector3(cx, ftop + 0.37, ag_cz + 0.72), agro_rack_root, false, false)
			sb.call("_prop_cyl", 0.024, 0.026, 0.038, cap_red_m if ci == 0 else hdpe_blu_m, Vector3(cx, ftop + 0.545, ag_cz + 0.72), agro_rack_root, Vector3.ZERO, false, 10)

		# Tier 1 (y = 0.72): Compressed rockwool & coco-coir starter plug bales with strapping bands
		var bale_mesh: Mesh = sb.call("_mesh_superellipsoid", Vector3(0.44, 0.24, 0.38), 0.32, 0.28, false, 12, 8)
		for bi in range(4):
			var bz := ag_cz - 0.64 + float(bi) * 0.42
			for lay in range(2):
				var by := ftop + 0.855 + float(lay) * 0.24
				sb.call("_prop_mesh", bale_mesh, bale_rw_m if (bi + lay) % 2 == 0 else bale_coir_m, Vector3(ag_x, by, bz), agro_rack_root, Vector3.ZERO, true)
				sb.call("_prop_pbr_box", Vector3(0.45, 0.245, 0.022), strap_m, Vector3(ag_x, by, bz - 0.10), agro_rack_root, false, false)
				sb.call("_prop_pbr_box", Vector3(0.45, 0.245, 0.022), strap_m, Vector3(ag_x, by, bz + 0.10), agro_rack_root, false, false)

		# Tier 2 (y = 1.32): Sealed dry seed-vault canisters & pH buffer jugs
		for vi in range(6):
			var vz := ag_cz - 0.68 + float(vi) * 0.27
			sb.call("_prop_cyl", 0.092, 0.092, 0.30, steel_m if vi < 3 else hdpe_wht_m, Vector3(ag_x, ftop + 1.485, vz), agro_rack_root, Vector3.ZERO, false, 14)
			sb.call("_prop_cyl", 0.096, 0.096, 0.028, drum_grn_m if vi < 3 else cap_red_m, Vector3(ag_x, ftop + 1.645, vz), agro_rack_root, Vector3.ZERO, false, 14)
		_add_decal_quad(agro_rack_root, Vector2(0.50, 0.10), _mat_stencil("BAY_AGRO", Color(0.18, 0.22, 0.26), Color(0.26, 0.58, 0.40), "AGRONOMY", "SALTS PLUGS"), Vector3(ag_x - 0.285, ftop + 1.94, ag_cz), -PI * 0.5)
	elif eff_hab == "H3":
		var h3_rack_root := Node3D.new()
		h3_rack_root.name = "H3_CeramicsSuitsStorageRack"
		root.add_child(h3_rack_root)
		var r3_x := 10.64
		var r3_cz := 4.45
		var r3_len := 1.80
		var r3_tiers := [0.16, 0.72, 1.32]
		_build_industrial_rack(sb, h3_rack_root, Vector3(r3_x, ftop, r3_cz), r3_len, 0.56, 1.96, r3_tiers, -PI * 0.5, rack_m, shelf_m)

		# Tier 0: Crushed basalt feedstock drums + alumina refractory kiln bricks
		var basalt_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.24, 0.22, 0.22))
		var brick_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.84, 0.78, 0.68))
		for bi in range(3):
			var bz := r3_cz - 0.64 + float(bi) * 0.36
			sb.call("_prop_cyl", 0.145, 0.138, 0.38, basalt_m, Vector3(r3_x, ftop + 0.365, bz), h3_rack_root, Vector3.ZERO, true, 16)
			sb.call("_prop_cyl", 0.152, 0.152, 0.032, spill_yel_m, Vector3(r3_x, ftop + 0.57, bz), h3_rack_root, Vector3.ZERO, false, 16)
		for row_b in range(3):
			for col_b in range(2):
				sb.call("_prop_pbr_box", Vector3(0.20, 0.085, 0.24), brick_m, Vector3(r3_x - 0.10 + float(col_b) * 0.21, ftop + 0.22 + float(row_b) * 0.092, r3_cz + 0.56), h3_rack_root, false, false)

		# Tier 1: Spare xEMU waist-bearing rings, wrist disconnects & dust-seal cases
		var bearing_ring := _torus_mesh(0.145, 0.022)
		for ri in range(3):
			sb.call("_prop_mesh", bearing_ring, steel_m, Vector3(r3_x, ftop + 0.77 + float(ri) * 0.052, r3_cz - 0.54), h3_rack_root, Vector3.ZERO, false)
		for ci in range(3):
			var cz := r3_cz - 0.02 + float(ci) * 0.34
			sb.call("_prop_pbr_box", Vector3(0.42, 0.24, 0.28), case_blk_m, Vector3(r3_x, ftop + 0.86, cz), h3_rack_root, false, true)
			sb.call("_prop_pbr_box", Vector3(0.03, 0.04, 0.24), hdpe_blu_m, Vector3(r3_x - 0.215, ftop + 0.90, cz), h3_rack_root, false, false)

		# Tier 2: Spun basalt-fiber rebar bundles & annealed kiln sample canisters
		for si in range(4):
			var sz := r3_cz - 0.62 + float(si) * 0.40
			sb.call("_prop_cyl", 0.11, 0.11, 0.34, copper_m if si % 2 == 0 else steel_dk_m, Vector3(r3_x, ftop + 1.50, sz), h3_rack_root, Vector3.ZERO, false, 14)
			sb.call("_prop_cyl", 0.116, 0.116, 0.028, spill_yel_m, Vector3(r3_x, ftop + 1.675, sz), h3_rack_root, Vector3.ZERO, false, 14)
		_add_decal_quad(h3_rack_root, Vector2(0.52, 0.10), _mat_stencil("BAY_H3_SPARES", Color(0.18, 0.22, 0.26), Color(0.76, 0.44, 0.24), "H3 SPARES", "BASALT XEMU"), Vector3(r3_x - 0.285, ftop + 1.94, r3_cz), -PI * 0.5)

	# 3B. Crew Nomex Cargo Transfer Bag (CTB) Rack (x = 10.64; shifted slightly south in H1 to clear Gym resistive rack z=3.1..4.7)
	var ct_x := 10.64
	var ct_cz := 1.92 if is_h1 else 2.38
	var ct_len := 1.42 if is_h1 else 1.76
	var ct_cols := 3 if is_h1 else 4
	var ct_tiers := [0.16, 0.72, 1.32]
	_build_industrial_rack(sb, root, Vector3(ct_x, ftop, ct_cz), ct_len, 0.56, 1.96, ct_tiers, -PI * 0.5, rack_m, shelf_m)

	var ctb_mesh: Mesh = sb.call("_mesh_superellipsoid", Vector3(0.44, 0.24, 0.36), 0.36, 0.32, false, 14, 8)
	var ctb_manifest := [
		["RATIONS", "FOOD",    nomex_tan_m, Color(0.76, 0.52, 0.20)],
		["H2O",     "POUCHES", nomex_gry_m, Color(0.22, 0.48, 0.72)],
		["HYGIENE", "LINERS",  nomex_olv_m, Color(0.30, 0.56, 0.50)],
		["MEDICAL", "SALINE",  nomex_tan_m, Color(0.74, 0.24, 0.22)],
	]
	for tier_i in range(ct_tiers.size()):
		var ty := ftop + float(ct_tiers[tier_i]) + 0.14
		for bi in range(ct_cols):
			var bz := (ct_cz - 0.41 + float(bi) * 0.41) if is_h1 else (ct_cz - 0.62 + float(bi) * 0.41)
			var m_def: Array = ctb_manifest[(bi + tier_i) % ctb_manifest.size()]
			_add_nomex_ctb(sb, root, ctb_mesh, Vector3(ct_x, ty, bz), -PI * 0.5, m_def[2], strap_m, m_def[0], m_def[1], m_def[3])
			# Stack a second CTB on lower two tiers for rich realistic expedition density
			if tier_i < 2 and (bi + tier_i) % 2 == 0:
				_add_nomex_ctb(sb, root, ctb_mesh, Vector3(ct_x, ty + 0.24, bz), -PI * 0.5, m_def[2], strap_m, m_def[0], m_def[1], m_def[3])
	_add_decal_quad(root, Vector2(0.50, 0.10), _mat_stencil("BAY_CTB", Color(0.18, 0.22, 0.26), Color(0.68, 0.56, 0.34), "CREW CTB", "RATIONS MED"), Vector3(ct_x - 0.285, ftop + 1.94, ct_cz), -PI * 0.5)

	# =========================================================================
	# BAY 4: WEST WALL RESERVE CTB PALLET (x = -1.88, z = 3.38..4.36, facing +X)
	# Strictly north of STORAGE switch (z = 2.60) and south of Gas Rack (z = 5.18)!
	# =========================================================================
	var wp_x := -1.88
	var wp_z := 3.88
	sb.call("_prop_pbr_box", Vector3(0.58, 0.11, 1.04), rack_m, Vector3(wp_x, ftop + 0.055, wp_z), root, true, true)
	for bi in range(2):
		var bz := wp_z - 0.24 + float(bi) * 0.48
		for lay in range(2):
			var m_def: Array = ctb_manifest[(bi + lay) % ctb_manifest.size()]
			_add_nomex_ctb(sb, root, ctb_mesh, Vector3(wp_x, ftop + 0.23 + float(lay) * 0.24, bz), PI * 0.5, m_def[2], strap_m, m_def[0], m_def[1], m_def[3])


static func _add_nomex_ctb(
	sb: Node,
	parent: Node3D,
	ctb_mesh: Mesh,
	pos: Vector3,
	facing_yaw: float,
	bag_m: Material,
	strap_m: Material,
	line1: String,
	line2: String,
	accent: Color
) -> void:
	## Sculpted soft-sided NASA Cargo Transfer Bag with sewn webbing straps, carry handle, and Velcro manifest patch.
	var bag_root := Node3D.new()
	bag_root.position = pos
	bag_root.rotation.y = facing_yaw
	parent.add_child(bag_root)
	# In local bag frame, +Z faces outward toward the aisle!
	sb.call("_prop_mesh", ctb_mesh, bag_m, Vector3.ZERO, bag_root, Vector3(0.0, PI * 0.5, 0.0), true)
	# Twin black nylon compression webbing straps wrapping around the bag
	for sx: float in [-0.10, 0.10]:
		sb.call("_prop_pbr_box", Vector3(0.028, 0.244, 0.445), strap_m, Vector3(sx, 0.0, 0.0), bag_root, false, false)
	# Front grab handle + Velcro manifest patch facing +Z
	sb.call("_prop_pbr_box", Vector3(0.14, 0.022, 0.024), strap_m, Vector3(0.0, 0.075, 0.222), bag_root, false, false)
	_add_decal_quad(bag_root, Vector2(0.18, 0.095), _mat_stencil("CTB_" + line1, Color(0.93, 0.92, 0.89), accent, line1, line2), Vector3(0.0, -0.025, 0.224), 0.0)


static func _build_industrial_rack(
	sb: Node,
	parent: Node3D,
	base_pos: Vector3,
	length: float,
	depth: float,
	height: float,
	tier_ys: Array,
	yaw: float,
	frame_m: Material,
	shelf_m: Material
) -> void:
	## Heavy slotted-steel utility shelving frame with 4 corner uprights, cross-braces, deck shelves, and clean collider.
	var r_root := Node3D.new()
	r_root.position = base_pos
	r_root.rotation.y = yaw
	parent.add_child(r_root)

	var hx := length * 0.5 - 0.025
	var hz := depth * 0.5 - 0.025
	for sx: float in [-hx, hx]:
		for sz: float in [-hz, hz]:
			sb.call("_prop_pbr_box", Vector3(0.044, height, 0.044), frame_m, Vector3(sx, height * 0.5, sz), r_root, false, true)
	for ty_v: Variant in tier_ys:
		var ty: float = float(ty_v)
		sb.call("_prop_pbr_box", Vector3(length, 0.028, depth), shelf_m, Vector3(0.0, ty, 0.0), r_root, false, true)
		sb.call("_prop_pbr_box", Vector3(length, 0.042, 0.018), frame_m, Vector3(0.0, ty - 0.008, -depth * 0.5 + 0.009), r_root, false, false)
	# Top perimeter tie beam
	sb.call("_prop_pbr_box", Vector3(length, 0.036, 0.036), frame_m, Vector3(0.0, height - 0.02, -hz), r_root, false, false)
	sb.call("_prop_pbr_box", Vector3(length, 0.036, 0.036), frame_m, Vector3(0.0, height - 0.02, hz), r_root, false, false)
	# Single clean collider for the whole rack bay
	var col: MeshInstance3D = sb.call("_box", Vector3(length, height, depth), Color.WHITE, Vector3(0.0, height * 0.5, 0.0), r_root, 1.0, true)
	col.mesh = null


static func _add_handwheel_valve(sb: Node, parent: Node3D, pos: Vector3, stem_m: Material, wheel_m: Material) -> void:
	sb.call("_prop_cyl", 0.012, 0.012, 0.075, stem_m, pos, parent, Vector3(PI * 0.5, 0.0, 0.0), false, 8)
	var torus := _torus_mesh(0.058, 0.010)
	sb.call("_prop_mesh", torus, wheel_m, pos + Vector3(0.0, 0.0, 0.042), parent, Vector3(PI * 0.5, 0.0, 0.0), false)
	sb.call("_prop_cyl", 0.007, 0.007, 0.11, wheel_m, pos + Vector3(0.0, 0.0, 0.042), parent, Vector3.ZERO, false, 6)
	sb.call("_prop_cyl", 0.007, 0.007, 0.11, wheel_m, pos + Vector3(0.0, 0.0, 0.042), parent, Vector3(0.0, 0.0, PI * 0.5), false, 6)


static func _add_decal_quad(parent: Node3D, size: Vector2, mat: Material, pos: Vector3, yaw: float) -> void:
	var mi := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = size
	mi.mesh = qm
	mi.material_override = mat
	mi.position = pos
	mi.rotation.y = yaw
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)


static func _sphere_mesh(radius: float, segs: int = 16, rings: int = 8) -> SphereMesh:
	var key := "sph_%.3f_%d_%d" % [radius, segs, rings]
	if _tex_cache.has(key):
		return _tex_cache[key]
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = segs
	sm.rings = rings
	_tex_cache[key] = sm
	return sm


static func _torus_mesh(outer_r: float, tube_r: float) -> TorusMesh:
	var key := "tor_%.3f_%.3f" % [outer_r, tube_r]
	if _tex_cache.has(key):
		return _tex_cache[key]
	var tm := TorusMesh.new()
	tm.inner_radius = maxf(0.005, outer_r - tube_r)
	tm.outer_radius = outer_r + tube_r
	tm.rings = 16
	tm.ring_segments = 10
	_tex_cache[key] = tm
	return tm


static func _mat_pressure_gauge() -> StandardMaterial3D:
	if _mat_cache.has("gauge"):
		return _mat_cache["gauge"]
	var s := 128
	var img := Image.create(s, s, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.16, 0.18, 0.20, 1.0))
	var c := Vector2(s * 0.5, s * 0.5)
	for y in range(s):
		for x in range(s):
			var d := Vector2(x, y).distance_to(c)
			if d <= 54.0:
				img.set_pixel(x, y, Color(0.94, 0.93, 0.89))
			elif d <= 60.0:
				img.set_pixel(x, y, Color(0.28, 0.30, 0.32))
	# Operating green arc (bottom-left to upper-right) + red overpressure arc
	for deg_i in range(-210, 35):
		var a := deg_to_rad(float(deg_i))
		var col := Color(0.22, 0.62, 0.34) if deg_i < -30 else Color(0.78, 0.20, 0.18)
		for rr in range(42, 48):
			var px := int(c.x + cos(a) * float(rr))
			var py := int(c.y + sin(a) * float(rr))
			if px >= 0 and px < s and py >= 0 and py < s:
				img.set_pixel(px, py, col)
	# Radial ticks
	for ti in range(9):
		var a := deg_to_rad(-210.0 + float(ti) * 30.0)
		for rr in range(36, 48):
			var px := int(c.x + cos(a) * float(rr))
			var py := int(c.y + sin(a) * float(rr))
			img.fill_rect(Rect2i(px - 1, py - 1, 2, 2), Color(0.16, 0.18, 0.20))
	# Black pressure needle pointing into nominal green band (~-95 deg)
	var na := deg_to_rad(-95.0)
	for rr in range(0, 40):
		var px := int(c.x + cos(na) * float(rr))
		var py := int(c.y + sin(na) * float(rr))
		img.fill_rect(Rect2i(px - 1, py - 1, 3, 3), Color(0.12, 0.13, 0.15))
	img.fill_rect(Rect2i(int(c.x) - 5, int(c.y) - 5, 10, 10), Color(0.72, 0.56, 0.24))
	img.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.25
	mat.metallic = 0.05
	_mat_cache["gauge"] = mat
	return mat


static func _mat_nema_panel() -> StandardMaterial3D:
	if _mat_cache.has("nema"):
		return _mat_cache["nema"]
	var w := 256
	var h := 340
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.56, 0.59, 0.60))
	# Top warning nameplate with yellow-black hazard header
	img.fill_rect(Rect2i(14, 14, w - 28, 68), Color(0.16, 0.18, 0.20))
	img.fill_rect(Rect2i(18, 18, w - 36, 22), Color(0.88, 0.68, 0.16))
	_draw_text(img, "HAB-MEP 120V DC", 28, 22, 2, Color(0.12, 0.13, 0.14))
	_draw_text(img, "MAIN DIST PANEL", 28, 52, 2, Color(0.92, 0.93, 0.91))
	# Printed circuit breaker schedule card
	img.fill_rect(Rect2i(20, 104, w - 40, 212), Color(0.90, 0.91, 0.88))
	img.fill_rect(Rect2i(20, 104, w - 40, 24), Color(0.22, 0.28, 0.34))
	_draw_text(img, "CIRCUIT INDEX", 44, 110, 2, Color(0.94, 0.95, 0.94))
	var rows := ["1 ECLSS FAN", "2 GLYCOL PUMP", "3 UV STERILIZE", "4 GRAYWATER", "5 HYDRO LAB", "6 HAB LIGHTS", "7 AIRLOCK PWR"]
	for ri in range(rows.size()):
		var ry := 138 + ri * 24
		img.fill_rect(Rect2i(26, ry + 18, w - 52, 1), Color(0.72, 0.74, 0.72))
		_draw_text(img, rows[ri], 32, ry, 2, Color(0.18, 0.20, 0.22))
	img.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.55
	mat.metallic = 0.10
	_mat_cache["nema"] = mat
	return mat


static func _mat_pleated_filter(hi_col: Color, lo_col: Color) -> StandardMaterial3D:
	var key := "pleat_%d_%d" % [roundi(hi_col.r * 255.0), roundi(lo_col.r * 255.0)]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var w := 192
	var h := 48
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for x in range(w):
		var t := 0.5 + 0.5 * sin(float(x) * 0.95)
		var col := lo_col.lerp(hi_col, t)
		for y in range(h):
			img.set_pixel(x, y, col)
	img.fill_rect(Rect2i(0, 0, w, 4), Color(0.52, 0.55, 0.58))
	img.fill_rect(Rect2i(0, h - 4, w, 4), Color(0.52, 0.55, 0.58))
	img.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.85
	_mat_cache[key] = mat
	return mat


static func _mat_stencil(key: String, bg: Color, stripe: Color, line1: String, line2: String) -> StandardMaterial3D:
	if _mat_cache.has(key):
		return _mat_cache[key]
	var w := 192
	var h := 96
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(bg)
	# Colored header band + subtle border
	img.fill_rect(Rect2i(0, 0, w, 24), stripe)
	img.fill_rect(Rect2i(0, 0, w, 3), Color(0.14, 0.16, 0.18))
	img.fill_rect(Rect2i(0, h - 3, w, 3), Color(0.14, 0.16, 0.18))
	img.fill_rect(Rect2i(0, 0, 3, h), Color(0.14, 0.16, 0.18))
	img.fill_rect(Rect2i(w - 3, 0, 3, h), Color(0.14, 0.16, 0.18))
	var txt_col := Color(0.12, 0.14, 0.16) if bg.get_luminance() > 0.45 else Color(0.92, 0.94, 0.94)
	_draw_text_centered(img, line1.to_upper(), 34, 3, txt_col)
	_draw_text_centered(img, line2.to_upper(), 66, 2, txt_col.lerp(bg, 0.20))
	img.generate_mipmaps()
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.72
	mat.metallic = 0.04
	_mat_cache[key] = mat
	return mat


static func _draw_text_centered(img: Image, text: String, y0: int, scale: int, col: Color) -> void:
	var char_adv := 6 * scale
	var total_w := maxi(0, text.length() * char_adv - scale)
	var x0 := (img.get_width() - total_w) / 2
	_draw_text(img, text, x0, y0, scale, col)


static func _draw_text(img: Image, text: String, x0: int, y0: int, scale: int, col: Color) -> void:
	var cx := x0
	var iw := img.get_width()
	var ih := img.get_height()
	for i in range(text.length()):
		var ch := text.substr(i, 1)
		var rows: Array = GLYPHS.get(ch, GLYPHS[" "])
		for ry in range(rows.size()):
			var row_str: String = rows[ry]
			for rx in range(row_str.length()):
				if row_str.substr(rx, 1) == "1":
					var px := cx + rx * scale
					var py := y0 + ry * scale
					if px >= 0 and py >= 0 and px + scale <= iw and py + scale <= ih:
						img.fill_rect(Rect2i(px, py, scale, scale), col)
		cx += 6 * scale


# ==============================================================================
# WAVE B: PER-HAB CDRA/4BMS + AHU, H2 CHX DEHUMIDIFIER & H1 B-02 CENTRAL CORE
# (ZERO extra OmniLight3D nodes; grounded flush on basement slab ftop = -2.68 m)
# ==============================================================================

static func build_local_cdra_ahu(
	sb: Node,
	parent: Node3D,
	pos: Vector3,
	facing_yaw: float,
	unit_name: String = "LocalCDRA_AHU"
) -> void:
	## Authentic 1.10 x 0.68 x 2.00 m 4-Bed Molecular Sieve (CDRA/4BMS) & Cabin
	## Air-Handling Unit (AHU) with pleated HEPA intake louvers, twin desiccant/zeolite
	## columns, and brushed-aluminum ceiling supply trunk ducting.
	## Local convention: front service face is +Z, back against wall is -Z.
	var root := Node3D.new()
	root.name = unit_name
	root.position = pos
	root.rotation.y = facing_yaw
	parent.add_child(root)

	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.24, 0.27, 0.31))
	var cab_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.42, 0.46, 0.50))
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.68, 0.72, 0.76))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.32, 0.35, 0.39))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))
	var rubber_m: Material = sb.call("_pbr_mat", "rubber", Color(0.14, 0.15, 0.17))
	var sieve_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.50, 0.56, 0.50))
	var des_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.26, 0.44, 0.58))
	var haz_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.84, 0.60, 0.16))
	var hepa_m := _mat_pleated_filter(Color(0.82, 0.84, 0.82), Color(0.58, 0.60, 0.58))

	# Elastomeric vibration-isolator base plinth (h = 0.06 m) + main structural enclosure
	sb.call("_prop_pbr_box", Vector3(1.06, 0.06, 0.64), rubber_m, Vector3(0.0, 0.03, 0.0), root, false, false)
	sb.call("_prop_pbr_box", Vector3(1.10, 1.94, 0.68), frame_m, Vector3(0.0, 1.03, 0.0), root, true, true)
	# Side & rear service panels
	sb.call("_prop_pbr_box", Vector3(1.04, 0.82, 0.03), cab_m, Vector3(0.0, 0.48, 0.335), root, false, false)
	sb.call("_prop_pbr_box", Vector3(1.04, 0.26, 0.03), cab_m, Vector3(0.0, 1.85, 0.335), root, false, false)

	# Lower-left: Pleated HEPA cabin return-air intake louver bank
	sb.call("_prop_pbr_box", Vector3(0.48, 0.64, 0.035), steel_dk_m, Vector3(-0.26, 0.48, 0.345), root, false, false)
	_add_decal_quad(root, Vector2(0.42, 0.56), hepa_m, Vector3(-0.26, 0.48, 0.365), 0.0)
	for ly: float in [-0.20, -0.07, 0.07, 0.20]:
		sb.call("_prop_pbr_box", Vector3(0.44, 0.012, 0.014), steel_m, Vector3(-0.26, 0.48 + ly, 0.368), root, false, false)

	# Lower-right: Cabin AHU Variable-Speed Blower Module shroud
	sb.call("_prop_cyl", 0.19, 0.19, 0.06, steel_dk_m, Vector3(0.27, 0.48, 0.34), root, Vector3(PI * 0.5, 0.0, 0.0), false, 18)
	sb.call("_prop_cyl", 0.14, 0.14, 0.07, frame_m, Vector3(0.27, 0.48, 0.345), root, Vector3(PI * 0.5, 0.0, 0.0), false, 16)
	sb.call("_prop_cyl", 0.045, 0.045, 0.08, haz_m, Vector3(0.27, 0.48, 0.35), root, Vector3(PI * 0.5, 0.0, 0.0), false, 12)

	# Mid-to-upper exposed 4BMS bay: 2 Desiccant + 2 Zeolite molecular-sieve columns
	sb.call("_prop_pbr_box", Vector3(1.02, 0.80, 0.18), steel_dk_m, Vector3(0.0, 1.32, 0.24), root, false, false)
	var col_xs := [-0.36, -0.12, 0.12, 0.36]
	for ci in range(col_xs.size()):
		var cx: float = col_xs[ci]
		var is_des := (ci < 2)
		sb.call("_prop_cyl", 0.088, 0.088, 0.68, des_m if is_des else sieve_m, Vector3(cx, 1.32, 0.28), root, Vector3.ZERO, true, 16)
		for band_y: float in [1.02, 1.62]:
			sb.call("_prop_cyl", 0.094, 0.094, 0.028, steel_m, Vector3(cx, band_y, 0.28), root, Vector3.ZERO, false, 16)
		# Brass 3-way selector solenoid valve atop each molecular-sieve bed
		sb.call("_prop_cyl", 0.022, 0.022, 0.09, brass_m, Vector3(cx, 1.69, 0.28), root, Vector3.ZERO, false, 10)
	# Cross-over manifold header tying all 4 beds together
	sb.call("_prop_cyl", 0.018, 0.018, 0.82, steel_m, Vector3(0.0, 1.72, 0.28), root, Vector3(0.0, 0.0, PI * 0.5), false, 10)

	# Upper fascia: crisp CDRA/4BMS stencil + green status LED strip (ZERO OmniLight3D)
	_add_decal_quad(root, Vector2(0.56, 0.18), _mat_stencil("CDRA_4BMS", Color(0.16, 0.20, 0.24), Color(0.22, 0.56, 0.44), "CDRA 4BMS", "AHU HEPA CO2"), Vector3(-0.18, 1.86, 0.354), 0.0)
	sb.call("_emissive_box", Vector3(0.26, 0.036, 0.014), Color(0.10, 0.32, 0.20), Color(0.18, 0.88, 0.48), 1.15, Vector3(0.32, 1.86, 0.354), root)

	# Brushed-aluminum ceiling supply trunk duct rising cleanly into BASEMENT_CEIL_Y (-0.15 m -> local y = 2.53 m)
	sb.call("_prop_pbr_box", Vector3(0.46, 0.54, 0.30), steel_m, Vector3(0.0, 2.26, 0.04), root, false, true)
	sb.call("_prop_pbr_box", Vector3(0.52, 0.036, 0.36), steel_dk_m, Vector3(0.0, 2.01, 0.04), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.52, 0.036, 0.36), steel_dk_m, Vector3(0.0, 2.50, 0.04), root, false, false)
	# Horizontal overhead supply plenum branch extending forward along basement ceiling
	sb.call("_prop_pbr_box", Vector3(0.42, 0.18, 0.88), steel_m, Vector3(0.0, 2.43, 0.46), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.34, 0.025, 0.42), steel_dk_m, Vector3(0.0, 2.335, 0.64), root, false, false)


static func build_h2_chx_dehumidifier(sb: Node, parent: Node3D) -> void:
	## H2 Dedicated High-Latent Transpiration Dehumidifier (CHX, 120 L/sol)
	## Positioned on H2's North basement utility wall at (7.50, -2.68, 5.18) facing South (-Z),
	## strictly outside H2 B-04 buildable lab floor & clearing Bay 2B (<=6.92) and Water Outlet (8.36).
	## Features finned chilled-glycol coil louvers, clear condensate sight-bottle, and a dedicated
	## overhead stainless DI condensate return pipe plumbed straight south into H2 B-04 Player Lab.
	var root := Node3D.new()
	root.name = "H2_CHX_Dehumidifier"
	parent.add_child(root)

	var ftop: float = -2.68
	var ux := 7.50
	var uz := 5.18

	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.26, 0.32))
	var cab_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.34, 0.42, 0.48))
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.72, 0.75, 0.79))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.30, 0.34, 0.38))
	var glycol_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.44, 0.72))
	var glycol_ret_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.72, 0.34, 0.20))
	var rubber_m: Material = sb.call("_pbr_mat", "rubber", Color(0.14, 0.15, 0.17))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))

	var glass_m := StandardMaterial3D.new()
	glass_m.albedo_color = Color(0.72, 0.90, 0.96, 0.32)
	glass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_m.roughness = 0.08
	glass_m.metallic = 0.08

	var di_water_m := StandardMaterial3D.new()
	di_water_m.albedo_color = Color(0.32, 0.72, 0.86, 0.78)
	di_water_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	di_water_m.roughness = 0.10

	# Compact 0.90 x 0.60 x 1.75 m cabinet grounded cleanly on basement slab
	sb.call("_prop_pbr_box", Vector3(0.86, 0.05, 0.56), rubber_m, Vector3(ux, ftop + 0.025, uz), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.90, 1.70, 0.60), frame_m, Vector3(ux, ftop + 0.90, uz), root, true, true)
	sb.call("_prop_pbr_box", Vector3(0.84, 0.48, 0.025), cab_m, Vector3(ux, ftop + 0.30, uz - 0.305), root, false, false)

	# Finned chilled-glycol Condensing Heat Exchanger (CHX) coil louver bay on front (-Z) face
	sb.call("_prop_pbr_box", Vector3(0.78, 0.76, 0.04), steel_dk_m, Vector3(ux, ftop + 1.00, uz - 0.295), root, false, false)
	for fi in range(11):
		var fy := ftop + 0.66 + float(fi) * 0.068
		sb.call("_prop_pbr_box", Vector3(0.74, 0.014, 0.032), steel_m, Vector3(ux, fy, uz - 0.312), root, false, false)
	# Vertical chilled-glycol supply (blue) & warm return (terracotta) headers on right side of coil
	sb.call("_prop_cyl", 0.024, 0.024, 0.84, glycol_blu_m, Vector3(ux + 0.47, ftop + 1.02, uz - 0.14), root, Vector3.ZERO, false, 12)
	sb.call("_prop_cyl", 0.024, 0.024, 0.84, glycol_ret_m, Vector3(ux + 0.47, ftop + 1.02, uz + 0.04), root, Vector3.ZERO, false, 12)

	# Clear Condensate Sight-Bottle mounted cleanly on lower-left front drip pan
	var sb_x := ux - 0.24
	var sb_z := uz - 0.39
	sb.call("_prop_pbr_box", Vector3(0.24, 0.03, 0.20), steel_m, Vector3(sb_x, ftop + 0.18, sb_z), root, false, false)
	sb.call("_prop_cyl", 0.072, 0.072, 0.20, di_water_m, Vector3(sb_x, ftop + 0.30, sb_z), root, Vector3.ZERO, false, 14)
	var bottle_mi: MeshInstance3D = sb.call("_prop_cyl", 0.082, 0.082, 0.34, glass_m, Vector3(sb_x, ftop + 0.37, sb_z), root, Vector3.ZERO, false, 16)
	bottle_mi.set_meta("no_batch", true)
	sb.call("_prop_cyl", 0.086, 0.086, 0.03, steel_dk_m, Vector3(sb_x, ftop + 0.545, sb_z), root, Vector3.ZERO, false, 16)
	sb.call("_prop_cyl", 0.016, 0.016, 0.14, brass_m, Vector3(sb_x, ftop + 0.62, sb_z), root, Vector3.ZERO, false, 10)

	# Crisp stencil + cyan humidity telemetry status strip (ZERO OmniLight3D)
	_add_decal_quad(root, Vector2(0.52, 0.18), _mat_stencil("H2_CHX", Color(0.16, 0.22, 0.28), Color(0.18, 0.56, 0.72), "CHX 120L/SOL", "DI RECOVERY"), Vector3(ux - 0.12, ftop + 1.58, uz - 0.305), PI)
	sb.call("_emissive_box", Vector3(0.20, 0.034, 0.014), Color(0.08, 0.28, 0.36), Color(0.16, 0.80, 0.94), 1.15, Vector3(ux + 0.28, ftop + 1.58, uz - 0.305), root)

	# Dedicated Stainless DI Condensate Return Pipe plumbed overhead (y = -0.24 m, 2.44 m headroom)
	# straight South from CHX (7.50, z=5.18) directly into H2 B-04 Player Agronomy Lab wall (z=-0.80)!
	var pipe_y := -0.24
	var riser_h := pipe_y - (ftop + 1.75) # 0.69 m
	sb.call("_prop_cyl", 0.020, 0.020, riser_h, steel_m, Vector3(ux, ftop + 1.75 + riser_h * 0.5, uz), root, Vector3.ZERO, false, 12)
	var run_z0 := -0.78
	var run_z1 := uz
	var run_len := run_z1 - run_z0
	sb.call("_prop_cyl", 0.020, 0.020, run_len, steel_m, Vector3(ux, pipe_y, (run_z0 + run_z1) * 0.5), root, Vector3(PI * 0.5, 0.0, 0.0), false, 12)
	# Ceiling hanger straps along pipe run + stainless bulkhead penetration flange at H2 B-04 wall
	for hz: float in [0.4, 2.0, 3.6]:
		sb.call("_prop_pbr_box", Vector3(0.07, 0.10, 0.03), steel_dk_m, Vector3(ux, pipe_y + 0.05, hz), root, false, false)
	sb.call("_prop_cyl", 0.068, 0.068, 0.04, steel_dk_m, Vector3(ux, pipe_y, -0.66), root, Vector3(PI * 0.5, 0.0, 0.0), false, 14)


static func build_h1_central_utilities_core(sb: Node, parent: Node3D) -> void:
	## Populates Hab 1 Bay B-02 (UTILITIES: WATER & POWER, x in [-5.425..-0.15], z in [-5.10..-0.95])
	## with the complete Wave B Outpost Central Utilities Core:
	##   - West Wall: 3-Stage RO + Perchlorate Ion-Exchange Rack + UPA Rotary Distiller/BPA/Fecal HMC Rack
	##   - South Wall: 2 x 1,000 L Stainless Potable Cisterns (7-sol reserve) + 600 L Greywater Surge Tank
	##                 + Central OGA Water Electrolyzer (12 kg O2/sol) & TCCS Catalytic Oxidizer
	##   - East Wall: Cal's Pressurized 500 V DC (1 bar N2) Arc-Fault Switchboard & Diagnostic Bench
	##                + H1 Local CDRA/4BMS + AHU Cabinet
	## Strictly keeps doorway (-2.79, -0.80), switch (-1.95, -0.955), and central walkway +
	## hab1_crew_routines waypoints bsmt_util_w (-4.05, -3.40) & bsmt_util_e (-1.55, -3.40) 100% open!
	var root := Node3D.new()
	root.name = "H1_CentralUtilitiesCore"
	parent.add_child(root)

	var ftop: float = -2.68
	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.25, 0.29))
	var cab_lt_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.42, 0.46, 0.50))
	var bezel_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.13, 0.14, 0.17))
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.70, 0.74, 0.78))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.30, 0.34, 0.38))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))
	var copper_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.74, 0.40, 0.24))
	var hdpe_wht_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.88, 0.90, 0.89))
	var blue_ix_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.42, 0.68))
	var amber_ix_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.78, 0.52, 0.16))
	var slate_gw_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.28, 0.40, 0.50))
	var o2_grn_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.20, 0.56, 0.34))
	var haz_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.86, 0.60, 0.14))
	var red_bio_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.74, 0.20, 0.18))
	var esd_mat_m: Material = sb.call("_pbr_mat", "rubber", Color(0.18, 0.32, 0.46))

	# =========================================================================
	# 1. WEST WALL (x = -5.42..-4.70, front face x = -4.70 -> clears Mateo at -4.05)
	# =========================================================================

	# 1A. 3-Stage RO + Perchlorate Ion-Exchange Rack (1.80 x 0.70 x 2.00 m at x = -5.06, z = -3.08)
	var ro_x := -5.06
	var ro_z := -3.08
	_build_industrial_rack(sb, root, Vector3(ro_x, ftop, ro_z), 1.80, 0.68, 2.00, [0.14, 0.78, 1.42], PI * 0.5, frame_m, cab_lt_m)
	# 3 Horizontal Stainless FRP RO Membrane Pressure Vessels (Stages 1-3)
	for ri in range(3):
		var ry := ftop + 0.96 + float(ri) * 0.30
		sb.call("_prop_cyl", 0.095, 0.095, 1.24, steel_m, Vector3(ro_x, ry, ro_z - 0.22), root, Vector3(PI * 0.5, 0.0, 0.0), true, 16)
		for ez: float in [-0.62, 0.62]:
			sb.call("_prop_cyl", 0.104, 0.104, 0.045, steel_dk_m, Vector3(ro_x, ry, ro_z - 0.22 + ez), root, Vector3(PI * 0.5, 0.0, 0.0), false, 16)
		sb.call("_prop_cyl", 0.018, 0.018, 0.24, brass_m, Vector3(ro_x + 0.14, ry, ro_z + 0.42), root, Vector3(PI * 0.5, 0.0, 0.0), false, 10)
	# Twin Vertical Blue & Amber Perchlorate Ion-Exchange Resin Columns on north end of RO rack
	sb.call("_prop_cyl", 0.092, 0.092, 1.26, blue_ix_m, Vector3(ro_x + 0.04, ftop + 0.80, ro_z + 0.62), root, Vector3.ZERO, true, 16)
	sb.call("_prop_cyl", 0.092, 0.092, 1.26, amber_ix_m, Vector3(ro_x + 0.04, ftop + 0.80, ro_z + 0.80), root, Vector3.ZERO, true, 16)
	for ixz: float in [ro_z + 0.62, ro_z + 0.80]:
		sb.call("_prop_cyl", 0.098, 0.098, 0.04, steel_dk_m, Vector3(ro_x + 0.04, ftop + 1.44, ixz), root, Vector3.ZERO, false, 14)
		sb.call("_prop_cyl", 0.022, 0.022, 0.12, brass_m, Vector3(ro_x + 0.04, ftop + 1.52, ixz), root, Vector3.ZERO, false, 10)
	# Lower high-pressure RO booster pump + analog manifold gauges + cyan conductivity display
	sb.call("_prop_cyl", 0.14, 0.14, 0.48, steel_dk_m, Vector3(ro_x, ftop + 0.34, ro_z - 0.40), root, Vector3(PI * 0.5, 0.0, 0.0), false, 16)
	for gi in range(3):
		sb.call("_prop_cyl", 0.052, 0.052, 0.028, steel_m, Vector3(ro_x + 0.33, ftop + 1.62, ro_z - 0.55 + float(gi) * 0.22), root, Vector3(0.0, 0.0, PI * 0.5), false, 14)
	sb.call("_emissive_box", Vector3(0.014, 0.12, 0.24), Color(0.06, 0.22, 0.28), Color(0.16, 0.76, 0.88), 0.90, Vector3(ro_x + 0.34, ftop + 1.62, ro_z + 0.18), root)
	_add_decal_quad(root, Vector2(0.54, 0.18), _mat_stencil("H1_RO_IX", Color(0.16, 0.20, 0.24), Color(0.18, 0.46, 0.70), "3-STAGE RO", "CLO4 IX RACK"), Vector3(ro_x + 0.35, ftop + 1.92, ro_z), PI * 0.5)

	# 1B. Urine Processor Assembly (UPA) Rotary Distiller, BPA & Sealed Fecal HMC Compactor Rack
	#     (1.12 x 0.70 x 2.00 m at x = -5.06, z = -1.54)
	var upa_x := -5.06
	var upa_z := -1.54
	sb.call("_prop_pbr_box", Vector3(0.68, 2.00, 1.12), frame_m, Vector3(upa_x, ftop + 1.00, upa_z), root, true, true)
	# Lower bay: Sealed Fecal Heat-Melt Compactor (HMC) vault door + red bio-lock bar
	sb.call("_prop_pbr_box", Vector3(0.03, 0.64, 0.98), steel_m, Vector3(upa_x + 0.345, ftop + 0.38, upa_z), root, false, false)
	sb.call("_prop_pbr_box", Vector3(0.04, 0.07, 0.42), red_bio_m, Vector3(upa_x + 0.365, ftop + 0.52, upa_z), root, false, false)
	sb.call("_prop_cyl", 0.048, 0.048, 0.03, brass_m, Vector3(upa_x + 0.365, ftop + 0.32, upa_z + 0.30), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	# Mid bay: Recessed ISS-class UPA Rotary Vacuum Distiller centrifuge drum + stainless transfer lines
	sb.call("_prop_pbr_box", Vector3(0.14, 0.62, 0.98), steel_dk_m, Vector3(upa_x + 0.28, ftop + 1.06, upa_z), root, false, false)
	sb.call("_prop_cyl", 0.17, 0.17, 0.44, steel_m, Vector3(upa_x + 0.32, ftop + 1.06, upa_z - 0.16), root, Vector3(0.0, 0.0, PI * 0.5), true, 18)
	sb.call("_prop_cyl", 0.178, 0.178, 0.04, haz_m, Vector3(upa_x + 0.36, ftop + 1.06, upa_z - 0.16), root, Vector3(0.0, 0.0, PI * 0.5), false, 18)
	for uz_p: float in [upa_z + 0.24, upa_z + 0.36]:
		sb.call("_prop_cyl", 0.018, 0.018, 0.56, steel_m, Vector3(upa_x + 0.34, ftop + 1.06, uz_p), root, Vector3.ZERO, false, 10)
	# Upper bay: Brine Processor Assembly (BPA) forced-air drawer + amber telemetry LED + stencil
	sb.call("_prop_pbr_box", Vector3(0.03, 0.46, 0.98), cab_lt_m, Vector3(upa_x + 0.345, ftop + 1.66, upa_z), root, false, false)
	sb.call("_emissive_box", Vector3(0.014, 0.036, 0.22), Color(0.32, 0.20, 0.06), Color(0.92, 0.62, 0.16), 1.10, Vector3(upa_x + 0.365, ftop + 1.78, upa_z + 0.30), root)
	_add_decal_quad(root, Vector2(0.52, 0.18), _mat_stencil("H1_UPA_HMC", Color(0.16, 0.20, 0.24), Color(0.76, 0.46, 0.16), "UPA / BPA", "FECAL HMC"), Vector3(upa_x + 0.365, ftop + 1.70, upa_z - 0.18), PI * 0.5)

	# =========================================================================
	# 2. SOUTH WALL (z = -5.10..-4.05, front face z = -4.05 -> clears Mateo/Cal at -3.40)
	# =========================================================================

	# 2A. 2 x 1,000 L Vertical Stainless Potable Cisterns (Dia 0.98 m x 1.65 m each -> 7-sol reserve!)
	var cis_dome := _sphere_mesh(0.48, 20, 10)
	for tx: float in [-4.42, -3.36]:
		var tz := -4.55
		# Structural leg ring + vertical brushed-stainless pressure shell + top dome
		sb.call("_prop_cyl", 0.44, 0.47, 0.14, steel_dk_m, Vector3(tx, ftop + 0.07, tz), root, Vector3.ZERO, false, 20)
		sb.call("_prop_cyl", 0.48, 0.48, 1.28, steel_m, Vector3(tx, ftop + 0.78, tz), root, Vector3.ZERO, true, 24)
		sb.call("_prop_mesh", cis_dome, steel_m, Vector3(tx, ftop + 1.42, tz), root, Vector3.ZERO, false)
		for hoop_y: float in [0.34, 0.80, 1.26]:
			sb.call("_prop_cyl", 0.492, 0.492, 0.032, steel_dk_m, Vector3(tx, ftop + hoop_y, tz), root, Vector3.ZERO, false, 24)
		# Vertical sight-glass water-level tube on front (+Z) face with glowing blue fill column
		sb.call("_prop_cyl", 0.022, 0.022, 0.96, steel_dk_m, Vector3(tx + 0.18, ftop + 0.80, tz + 0.495), root, Vector3.ZERO, false, 10)
		sb.call("_emissive_box", Vector3(0.020, 0.74, 0.016), Color(0.10, 0.34, 0.50), Color(0.18, 0.68, 0.92), 0.95, Vector3(tx + 0.18, ftop + 0.72, tz + 0.515), root)
		_add_decal_quad(root, Vector2(0.36, 0.16), _mat_stencil("H1_CISTERN", Color(0.90, 0.92, 0.92), Color(0.18, 0.48, 0.72), "1000L H2O", "7-SOL POTABLE"), Vector3(tx - 0.06, ftop + 1.02, tz + 0.492), 0.0)
		# Solid cylinder collider wrapper
		var c_col: MeshInstance3D = sb.call("_box", Vector3(0.96, 1.85, 0.96), Color.WHITE, Vector3(tx, ftop + 0.925, tz), root, 1.0, true)
		c_col.mesh = null
	# Overhead stainless cross-connect header joining both 1,000 L cisterns to RO rack
	sb.call("_prop_cyl", 0.024, 0.024, 1.68, steel_m, Vector3(-4.18, ftop + 1.94, -4.55), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	for tx: float in [-4.42, -3.36]:
		sb.call("_prop_cyl", 0.024, 0.024, 0.14, brass_m, Vector3(tx, ftop + 1.90, -4.55), root, Vector3.ZERO, false, 10)

	# 2B. 600 L Greywater Surge Tank (Dia 0.80 m x 1.35 m, banded slate-blue at x = -2.38, z = -4.60)
	var gw_x := -2.38
	var gw_z := -4.60
	var gw_dome := _sphere_mesh(0.39, 18, 8)
	sb.call("_prop_cyl", 0.36, 0.39, 0.12, steel_dk_m, Vector3(gw_x, ftop + 0.06, gw_z), root, Vector3.ZERO, false, 18)
	sb.call("_prop_cyl", 0.39, 0.39, 1.04, slate_gw_m, Vector3(gw_x, ftop + 0.64, gw_z), root, Vector3.ZERO, true, 22)
	sb.call("_prop_mesh", gw_dome, slate_gw_m, Vector3(gw_x, ftop + 1.16, gw_z), root, Vector3.ZERO, false)
	for hoop_y: float in [0.30, 0.72, 1.10]:
		sb.call("_prop_cyl", 0.402, 0.402, 0.030, steel_m, Vector3(gw_x, ftop + hoop_y, gw_z), root, Vector3.ZERO, false, 22)
	_add_decal_quad(root, Vector2(0.34, 0.15), _mat_stencil("H1_GREYWATER", Color(0.88, 0.90, 0.90), Color(0.28, 0.42, 0.54), "600L SURGE", "GREYWATER"), Vector3(gw_x, ftop + 0.84, gw_z + 0.405), 0.0)
	var gw_col: MeshInstance3D = sb.call("_box", Vector3(0.80, 1.54, 0.80), Color.WHITE, Vector3(gw_x, ftop + 0.77, gw_z), root, 1.0, true)
	gw_col.mesh = null

	# 2C. Central OGA Water Electrolyzer (12 kg O2/sol) & TCCS Catalytic Oxidizer
	#     (0.98 x 0.70 x 1.92 m at x = -1.42, z = -4.68, facing +Z)
	var og_x := -1.42
	var og_z := -4.68
	sb.call("_prop_pbr_box", Vector3(0.98, 1.92, 0.68), frame_m, Vector3(og_x, ftop + 0.96, og_z), root, true, true)
	# Twin PEM Electrolysis cell stacks (left) + copper-jacketed TCCS catalytic oxidizer drum (right)
	for px: float in [og_x - 0.28, og_x - 0.04]:
		sb.call("_prop_pbr_box", Vector3(0.18, 0.76, 0.22), steel_m, Vector3(px, ftop + 0.96, og_z + 0.26), root, false, true)
		sb.call("_prop_cyl", 0.020, 0.020, 0.42, o2_grn_m, Vector3(px, ftop + 1.52, og_z + 0.28), root, Vector3.ZERO, false, 10)
	# Horizontal green O2 delivery manifold + pressure dials
	sb.call("_prop_cyl", 0.024, 0.024, 0.74, o2_grn_m, Vector3(og_x - 0.08, ftop + 1.66, og_z + 0.32), root, Vector3(0.0, 0.0, PI * 0.5), false, 12)
	sb.call("_prop_cyl", 0.135, 0.135, 0.78, copper_m, Vector3(og_x + 0.26, ftop + 0.94, og_z + 0.24), root, Vector3.ZERO, true, 16)
	sb.call("_prop_cyl", 0.142, 0.142, 0.04, steel_dk_m, Vector3(og_x + 0.26, ftop + 1.33, og_z + 0.24), root, Vector3.ZERO, false, 16)
	sb.call("_prop_cyl", 0.050, 0.050, 0.028, hdpe_wht_m, Vector3(og_x + 0.26, ftop + 1.66, og_z + 0.35), root, Vector3(PI * 0.5, 0.0, 0.0), false, 14)
	sb.call("_emissive_box", Vector3(0.24, 0.036, 0.014), Color(0.08, 0.30, 0.16), Color(0.16, 0.88, 0.44), 1.15, Vector3(og_x + 0.24, ftop + 1.80, og_z + 0.35), root)
	_add_decal_quad(root, Vector2(0.50, 0.18), _mat_stencil("H1_OGA_TCCS", Color(0.16, 0.20, 0.24), Color(0.20, 0.56, 0.34), "OGA 12KG O2", "TCCS OXIDIZER"), Vector3(og_x - 0.16, ftop + 1.80, og_z + 0.352), 0.0)

	# =========================================================================
	# 3. EAST WALL (x = -0.88..-0.18, front face -0.88 -> clears Cal at -1.55)
	# =========================================================================

	# 3A. Cal's Pressurized 500 V DC Main Distribution & Arc-Fault Switchboard + Diagnostic Bench
	#     (z in [-3.98..-2.54], center z = -3.26, x = -0.54)
	var pw_x := -0.54
	var pw_z := -3.26
	# Lower waist-height ESD diagnostic bench (keeps Cal's HVDC inverter test rig & oscilloscope!)
	sb.call("_prop_pbr_box", Vector3(0.66, 0.84, 1.44), frame_m, Vector3(pw_x, ftop + 0.42, pw_z), root, true, true)
	sb.call("_prop_pbr_box", Vector3(0.70, 0.044, 1.48), esd_mat_m, Vector3(pw_x - 0.02, ftop + 0.86, pw_z), root, false, false)
	# Dual-channel bench oscilloscope with glowing green waveform screen + HVDC test inverter
	sb.call("_prop_pbr_box", Vector3(0.30, 0.24, 0.38), bezel_m, Vector3(pw_x + 0.06, ftop + 1.00, pw_z + 0.38), root, false, true)
	sb.call("_emissive_box", Vector3(0.012, 0.16, 0.22), Color(0.06, 0.24, 0.14), Color(0.16, 0.84, 0.44), 0.95, Vector3(pw_x - 0.095, ftop + 1.01, pw_z + 0.40), root)
	sb.call("_prop_pbr_box", Vector3(0.42, 0.26, 0.50), steel_dk_m, Vector3(pw_x + 0.04, ftop + 1.01, pw_z - 0.30), root, false, true)
	sb.call("_prop_pbr_box", Vector3(0.44, 0.036, 0.52), haz_m, Vector3(pw_x + 0.04, ftop + 1.15, pw_z - 0.30), root, false, false)

	# Upper Pressurized 500 V DC Main Distribution & Arc-Fault Switchboard (y = ftop + 1.24..2.12)
	sb.call("_prop_pbr_box", Vector3(0.28, 0.88, 1.38), cab_lt_m, Vector3(-0.32, ftop + 1.68, pw_z), root, true, true)
	sb.call("_prop_pbr_box", Vector3(0.30, 0.065, 1.40), haz_m, Vector3(-0.32, ftop + 2.11, pw_z), root, false, false)
	# 3 Hermetically Pressurized (1 bar N2) Cylindrical Arc-Sealed Breaker Pods + Pressure Dials
	var pod_dome := _sphere_mesh(0.105, 14, 8)
	for bz_off: float in [-0.40, 0.0, 0.40]:
		var bz := pw_z + bz_off
		sb.call("_prop_cyl", 0.105, 0.105, 0.24, steel_m, Vector3(-0.48, ftop + 1.66, bz), root, Vector3(0.0, 0.0, PI * 0.5), true, 16)
		sb.call("_prop_mesh", pod_dome, steel_m, Vector3(-0.60, ftop + 1.66, bz), root, Vector3.ZERO, false)
		sb.call("_prop_cyl", 0.112, 0.112, 0.032, haz_m, Vector3(-0.46, ftop + 1.66, bz), root, Vector3(0.0, 0.0, PI * 0.5), false, 16)
		# Crisp industrial dial gauge above each pressurized breaker pod
		sb.call("_prop_cyl", 0.048, 0.048, 0.024, hdpe_wht_m, Vector3(-0.47, ftop + 1.92, bz), root, Vector3(0.0, 0.0, PI * 0.5), false, 14)
	sb.call("_emissive_box", Vector3(0.014, 0.032, 0.24), Color(0.12, 0.36, 0.18), Color(0.18, 0.92, 0.48), 1.30, Vector3(-0.468, ftop + 1.36, pw_z + 0.36), root)
	_add_decal_quad(root, Vector2(0.54, 0.16), _mat_stencil("H1_HVDC_500V", Color(0.16, 0.18, 0.22), Color(0.86, 0.60, 0.14), "500V DC BUS", "1 BAR N2 SEALED"), Vector3(-0.468, ftop + 1.36, pw_z - 0.22), -PI * 0.5)

	# 3B. H1 Local CDRA/4BMS + AHU Cabinet on East Wall North of Switchboard (z = -1.86, facing -X)
	build_local_cdra_ahu(sb, root, Vector3(-0.54, ftop, -1.86), -PI * 0.5, "H1_LocalCDRA_AHU")

	# 3C. Cal's $/kWh grease-pencil board (East wall north of door) & Mateo's H2 CHX / $/kg O2 notes (North-West wall)
	_add_board_label(root, Vector3(-0.18, ftop + 1.56, -4.38), -PI * 0.5, Vector2(0.86, 0.56),
		Color(0.92, 0.93, 0.91), Color(0.14, 0.16, 0.20),
		"CAL · 500V DC MICROGRID\nFSP AMORTIZED: $/kWh LOG\nH2 AGRON PEAK: 4.0 kWe\nSHIFT LEDS OFF-PEAK (P1)")
	_add_board_label(root, Vector3(-4.15, ftop + 1.58, -0.98), 0.0, Vector2(1.06, 0.58),
		Color(0.92, 0.93, 0.91), Color(0.14, 0.24, 0.34),
		"MATEO · WATER & O2 BUDGET\nH2 CHX RETURN: 95% RECLAIMED\nAIRLOCK = $/kg O2 · CHECK SEALS\nSABATIER PAD (+100,+310): NOM")


static func _add_board_label(
	parent: Node3D,
	pos: Vector3,
	yaw: float,
	sz: Vector2,
	bg_col: Color,
	txt_col: Color,
	body_text: String,
	emissive_bg: bool = false,
	node_name: String = ""
) -> Node3D:
	## Framed physical wall whiteboard or dark telemetry display with crisp Label3D (ZERO OmniLight3D).
	var b_root := Node3D.new()
	if not node_name.is_empty():
		b_root.name = node_name
	b_root.position = pos
	b_root.rotation.y = yaw
	parent.add_child(b_root)

	var frame_m := StandardMaterial3D.new()
	frame_m.albedo_color = Color(0.22, 0.24, 0.28)
	frame_m.roughness = 0.42
	frame_m.metallic = 0.45

	var face_m := StandardMaterial3D.new()
	face_m.albedo_color = bg_col
	face_m.roughness = 0.30 if not emissive_bg else 0.18
	if emissive_bg:
		face_m.emission_enabled = true
		face_m.emission = bg_col
		face_m.emission_energy_multiplier = 0.55

	var frame_mi := MeshInstance3D.new()
	var fbm := BoxMesh.new()
	fbm.size = Vector3(sz.x + 0.045, sz.y + 0.045, 0.026)
	frame_mi.mesh = fbm
	frame_mi.material_override = frame_m
	frame_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b_root.add_child(frame_mi)

	var face_mi := MeshInstance3D.new()
	var bbm := BoxMesh.new()
	bbm.size = Vector3(sz.x, sz.y, 0.012)
	face_mi.mesh = bbm
	face_mi.material_override = face_m
	face_mi.position = Vector3(0.0, 0.0, 0.012)
	face_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	b_root.add_child(face_mi)

	var lbl := Label3D.new()
	lbl.text = body_text
	lbl.font_size = 28
	lbl.pixel_size = clampf(minf(sz.x / 520.0, sz.y / 260.0), 0.0012, 0.0022)
	lbl.modulate = txt_col
	lbl.outline_size = 2 if emissive_bg else 0
	lbl.outline_modulate = Color(0.03, 0.05, 0.08)
	lbl.position = Vector3(0.0, 0.0, 0.024)
	b_root.add_child(lbl)
	return b_root


static func build_h1_specialized_utilities(sb: Node, parent: Node3D) -> void:
	## H1 Specialized Bay Utilities (Audit Part 2.1):
	##  1. MED M-01 (+15 Pa HEPA positive-pressure damper, Medical O2 Wall Manifold 2x10L,
	##     neutral [PLACEHOLDER] telemetry board per Director note)
	##  2. H1-GYM-01 (+400 m3/hr boosted overhead sweat/CO2 return duct flush under ceiling)
	var root := Node3D.new()
	root.name = "H1_SpecializedUtilities"
	parent.add_child(root)

	var ftop: float = -2.68
	var ceil_y: float = -0.15
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.70, 0.74, 0.78))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.30, 0.34, 0.38))
	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.24, 0.27, 0.31))
	var o2_grn_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.58, 0.34))
	var med_wht_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.90, 0.92, 0.92))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))
	var dome_o2 := _sphere_mesh(0.072, 12, 8)

	# 1. MED M-01: Medical O2 Wall Manifold (2 x 10 L cylinders + regulator rail on North wall x=-3.60, z=5.28)
	var med_u := Node3D.new()
	med_u.name = "H1_Med_O2_Manifold"
	root.add_child(med_u)
	var o2_x := -3.55
	var o2_z := 5.28
	sb.call("_prop_pbr_box", Vector3(0.58, 1.12, 0.04), steel_m, Vector3(o2_x, ftop + 1.05, 5.46), med_u, false, false)
	for dx: float in [-0.13, 0.13]:
		sb.call("_prop_cyl", 0.072, 0.072, 0.66, o2_grn_m, Vector3(o2_x + dx, ftop + 0.62, o2_z), med_u, Vector3.ZERO, true, 14)
		sb.call("_prop_mesh", dome_o2, med_wht_m, Vector3(o2_x + dx, ftop + 0.95, o2_z), med_u, Vector3.ZERO, false)
		sb.call("_prop_cyl", 0.016, 0.020, 0.08, brass_m, Vector3(o2_x + dx, ftop + 1.05, o2_z), med_u, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.014, 0.014, 0.38, o2_grn_m, Vector3(o2_x, ftop + 1.12, o2_z), med_u, Vector3(0.0, 0.0, PI * 0.5), false, 10)
	sb.call("_prop_cyl", 0.036, 0.036, 0.024, med_wht_m, Vector3(o2_x, ftop + 1.24, o2_z - 0.02), med_u, Vector3(PI * 0.5, 0.0, 0.0), false, 12)
	_add_decal_quad(med_u, Vector2(0.42, 0.14), _mat_stencil("MED_O2_15PA", Color(0.92, 0.94, 0.94), Color(0.18, 0.58, 0.34), "MED O2 +15PA", "STERILE HEPA"), Vector3(o2_x, ftop + 1.48, 5.43), PI)
	# Overhead +15 Pa positive-pressure HEPA ceiling supply diffuser in MED M-01
	sb.call("_prop_pbr_box", Vector3(0.68, 0.10, 0.68), steel_m, Vector3(-4.55, ceil_y - 0.05, 2.25), med_u, false, false)
	sb.call("_prop_pbr_box", Vector3(0.58, 0.02, 0.58), steel_dk_m, Vector3(-4.55, ceil_y - 0.105, 2.25), med_u, false, false)

	# Neutral, non-heavy-handed placeholder medical board on North wall above exam bed head (-4.80, z=5.44)
	_add_board_label(root, Vector3(-4.85, ftop + 1.56, 5.44), PI, Vector2(1.18, 0.64),
		Color(0.09, 0.13, 0.16), Color(0.82, 0.90, 0.94),
		"MEDBAY M-01  ·  DR. SAMIRA\nMEDICAL LOG / CREW TELEMETRY\n[PLACEHOLDER — STANDBY]\nPOSITIVE PRESSURE: +15 Pa NOM",
		true, "H1_Med_PlaceholderBoard")

	# 2. H1-GYM-01: +400 m3/hr Boosted Overhead Sweat & CO2 Return Duct directly above treadmill & bike
	var gym_duct := Node3D.new()
	gym_duct.name = "H1_Gym_ExhaustDuct"
	root.add_child(gym_duct)
	sb.call("_prop_pbr_box", Vector3(2.40, 0.16, 0.42), steel_m, Vector3(8.65, ceil_y - 0.09, 4.45), gym_duct, false, false)
	for gx: float in [7.95, 9.35]:
		sb.call("_prop_pbr_box", Vector3(0.56, 0.028, 0.32), steel_dk_m, Vector3(gx, ceil_y - 0.18, 4.45), gym_duct, false, false)
		for slat_i in range(4):
			sb.call("_prop_pbr_box", Vector3(0.52, 0.012, 0.020), frame_m, Vector3(gx, ceil_y - 0.195, 4.34 + float(slat_i) * 0.072), gym_duct, false, false)
	# Overhead trunk turning West toward H1 AHU return
	sb.call("_prop_cyl", 0.105, 0.105, 2.80, steel_m, Vector3(6.15, ceil_y - 0.11, 4.45), gym_duct, Vector3(0.0, 0.0, PI * 0.5), false, 14)


static func build_h2_lab_fitouts(sb: Node, parent: Node3D) -> void:
	## Customized Hab 2 Basement Labs (B-01 Keiko, B-02 Tessa, N-01 Kwame) + H2 Spine Grow-Light Sub-Panel.
	## D-032: STRICTLY leaves Player's ENTIRE unified B-03+B-04 Agronomy Executive Suite (x in [0.15..11.00])
	## spotless and unobstructed for Build Mode!
	## Clears all doors, light switches (-7.50, -1.95, -3.70), and NPC waypoints.
	var root := Node3D.new()
	root.name = "H2_LabFitouts"
	parent.add_child(root)

	var ftop: float = -2.68
	var ceil_y: float = -0.15
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.70, 0.74, 0.78))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.30, 0.34, 0.38))
	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.25, 0.29))
	var cab_wht_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.88, 0.90, 0.89))
	var cab_lt_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.46, 0.50, 0.54))
	var bezel_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.13, 0.14, 0.17))
	var wood_m: Material = sb.call("_pbr_mat", "wood", Color(0.56, 0.44, 0.32))
	var bio_grn_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.20, 0.54, 0.34))
	var argon_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.48, 0.64))
	var glycol_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.44, 0.72))
	var glycol_ret_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.72, 0.36, 0.20))
	var haz_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.84, 0.60, 0.16))
	var basalt_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.26, 0.24, 0.24))
	var amber_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.68, 0.38, 0.16))
	var glass_m := StandardMaterial3D.new()
	glass_m.albedo_color = Color(0.72, 0.90, 0.94, 0.30)
	glass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_m.roughness = 0.08

	# =========================================================================
	# H2 B-01 (x in [-11.0..-5.575]): DR. KEIKO TAKAHASHI — SYNBIO & DMM LAB
	# =========================================================================
	var b1 := Node3D.new()
	b1.name = "H2_LabB01_Keiko"
	root.add_child(b1)
	# South wall: Lab bench + Twin Glowing Anaerobic Perchlorate-Reduction Bioreactors
	sb.call("_prop_pbr_box", Vector3(3.40, 0.86, 0.76), cab_wht_m, Vector3(-8.30, ftop + 0.43, -4.64), b1, true, true)
	sb.call("_prop_pbr_box", Vector3(3.46, 0.044, 0.80), frame_m, Vector3(-8.30, ftop + 0.88, -4.64), b1, false, false)
	for bx: float in [-9.25, -8.55]:
		sb.call("_prop_cyl", 0.14, 0.14, 0.46, bio_grn_m, Vector3(bx, ftop + 1.15, -4.56), b1, Vector3.ZERO, true, 16)
		var b_gls: MeshInstance3D = sb.call("_prop_cyl", 0.152, 0.152, 0.52, glass_m, Vector3(bx, ftop + 1.17, -4.56), b1, Vector3.ZERO, false, 16)
		b_gls.set_meta("no_batch", true)
		sb.call("_prop_cyl", 0.16, 0.16, 0.05, steel_m, Vector3(bx, ftop + 1.44, -4.56), b1, Vector3.ZERO, false, 16)
		sb.call("_emissive_box", Vector3(0.08, 0.34, 0.014), Color(0.10, 0.36, 0.22), Color(0.24, 0.86, 0.46), 1.05, Vector3(bx, ftop + 1.16, -4.40), b1)
	# Orbital shaker & stacked DMM agar Petri dishes on East half of South bench
	sb.call("_prop_pbr_box", Vector3(0.46, 0.16, 0.38), cab_lt_m, Vector3(-7.60, ftop + 0.98, -4.60), b1, false, true)
	for pi in range(5):
		sb.call("_prop_cyl", 0.055, 0.055, 0.018, amber_m if pi % 2 == 0 else bio_grn_m, Vector3(-7.05 + float(pi % 2) * 0.14, ftop + 0.92 + float(pi / 2) * 0.022, -4.52), b1, Vector3.ZERO, false, 12)
	# West wall: Class II Type A2 Biosafety Cabinet + -15 Pa HEPA Exhaust Duct to ceiling
	var bsc_x := -10.52
	var bsc_z := -2.95
	sb.call("_prop_pbr_box", Vector3(0.76, 0.84, 1.56), frame_m, Vector3(bsc_x, ftop + 0.42, bsc_z), b1, true, true)
	sb.call("_prop_pbr_box", Vector3(0.74, 1.18, 1.54), cab_wht_m, Vector3(bsc_x, ftop + 1.43, bsc_z), b1, true, true)
	var bsc_sash: MeshInstance3D = sb.call("_prop_pbr_box", Vector3(0.024, 0.56, 1.38), glass_m, Vector3(bsc_x + 0.38, ftop + 1.34, bsc_z), b1, false, false, Vector3(0.0, 0.0, -0.14))
	bsc_sash.set_meta("no_batch", true)
	sb.call("_emissive_box", Vector3(0.014, 0.036, 1.24), Color(0.65, 0.85, 0.95), Color(0.80, 0.94, 1.0), 0.90, Vector3(bsc_x + 0.34, ftop + 1.72, bsc_z), b1)
	sb.call("_prop_cyl", 0.11, 0.11, 0.52, steel_m, Vector3(bsc_x, ceil_y - 0.26, bsc_z), b1, Vector3.ZERO, false, 14)
	_add_decal_quad(b1, Vector2(0.56, 0.14), _mat_stencil("H2_BSC_NEG15", Color(0.16, 0.20, 0.24), Color(0.20, 0.54, 0.34), "CLASS II BSC", "-15PA HEPA"), Vector3(bsc_x + 0.38, ftop + 1.90, bsc_z), PI * 0.5)
	# East wall: -80 C Glycol-Cooled Cryo Freezer + H2 Agronomy Root Compost Bin beside door
	var frz_x := -6.12
	var frz_z := -3.35
	sb.call("_prop_pbr_box", Vector3(0.76, 1.92, 0.86), cab_wht_m, Vector3(frz_x, ftop + 0.96, frz_z), b1, true, true)
	sb.call("_prop_pbr_box", Vector3(0.03, 0.08, 0.82), glycol_blu_m, Vector3(frz_x - 0.39, ftop + 1.76, frz_z), b1, false, false)
	sb.call("_prop_cyl", 0.020, 0.020, 1.80, glycol_blu_m, Vector3(frz_x + 0.34, ftop + 1.58, frz_z - 0.44), b1, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.020, 0.020, 1.80, glycol_ret_m, Vector3(frz_x + 0.34, ftop + 1.58, frz_z - 0.36), b1, Vector3.ZERO, false, 10)
	_add_decal_quad(b1, Vector2(0.42, 0.16), _mat_stencil("H2_CRYO_M80", Color(0.92, 0.94, 0.96), Color(0.18, 0.44, 0.72), "-80C CRYO", "GLYCOL COOLED"), Vector3(frz_x - 0.39, ftop + 1.50, frz_z), -PI * 0.5)
	# Player-linked Root Compost Bin right inside B-01 doorway (x=-6.25, z=-1.65)
	sb.call("_prop_cyl", 0.24, 0.21, 0.62, bio_grn_m, Vector3(-6.22, ftop + 0.31, -1.70), b1, Vector3.ZERO, true, 16)
	sb.call("_prop_cyl", 0.255, 0.255, 0.04, frame_m, Vector3(-6.22, ftop + 0.64, -1.70), b1, Vector3.ZERO, false, 16)
	_add_decal_quad(b1, Vector2(0.32, 0.15), _mat_stencil("H2_COMPOST", Color(0.92, 0.92, 0.88), Color(0.24, 0.56, 0.34), "ROOT COMPOST", "H2 AGRONOMY"), Vector3(-6.22, ftop + 0.38, -1.45), 0.0)
	_add_board_label(b1, Vector3(-5.76, ftop + 1.54, -2.05), -PI * 0.5, Vector2(0.96, 0.58),
		Color(0.93, 0.94, 0.92), Color(0.14, 0.28, 0.18),
		"DR. KEIKO · SYNBIO & DMM\nPERCHLORATE BIOREACTORS: OK\nH2 BIOFILM / PYTHIUM: CLEAR\nROOT COMPOST -> PROTO-SOIL")

	# =========================================================================
	# H2 B-02 (x in [-5.575..0.0]): DR. TESSA LINDHOLM — ANALYTICAL GEOCHEM LAB
	# =========================================================================
	var b2 := Node3D.new()
	b2.name = "H2_LabB02_Tessa"
	root.add_child(b2)
	# South wall: Analytical Bench with ICP-OES Plasma Spectrometer + Argon Supply Line
	sb.call("_prop_pbr_box", Vector3(3.40, 0.86, 0.76), cab_wht_m, Vector3(-2.79, ftop + 0.43, -4.64), b2, true, true)
	sb.call("_prop_pbr_box", Vector3(3.46, 0.044, 0.80), steel_dk_m, Vector3(-2.79, ftop + 0.88, -4.64), b2, false, false)
	# ICP-OES Spectrometer chassis + autosampler carousel + Argon feed tube
	sb.call("_prop_pbr_box", Vector3(1.12, 0.56, 0.62), cab_wht_m, Vector3(-3.45, ftop + 1.18, -4.62), b2, false, true)
	sb.call("_prop_pbr_box", Vector3(0.42, 0.24, 0.03), bezel_m, Vector3(-3.18, ftop + 1.24, -4.30), b2, false, false)
	sb.call("_emissive_box", Vector3(0.36, 0.18, 0.012), Color(0.08, 0.24, 0.34), Color(0.20, 0.72, 0.92), 0.90, Vector3(-3.18, ftop + 1.24, -4.28), b2)
	sb.call("_prop_cyl", 0.12, 0.12, 0.10, steel_m, Vector3(-2.65, ftop + 0.95, -4.55), b2, Vector3.ZERO, false, 16)
	sb.call("_prop_cyl", 0.014, 0.014, 1.38, argon_blu_m, Vector3(-4.15, ftop + 1.80, -4.96), b2, Vector3.ZERO, false, 10)
	_add_decal_quad(b2, Vector2(0.34, 0.14), _mat_stencil("H2_ICP_AR", Color(0.92, 0.94, 0.96), Color(0.18, 0.48, 0.64), "ICP-OES", "AR FEED LINE"), Vector3(-3.75, ftop + 1.24, -4.30), 0.0)
	# Basalt-slab micro-analytical balance + H2-RES-B Ca2+ Sample Drop-Off Tray
	sb.call("_prop_pbr_box", Vector3(0.42, 0.06, 0.36), basalt_m, Vector3(-1.82, ftop + 0.93, -4.56), b2, false, false)
	var bal_g: MeshInstance3D = sb.call("_prop_pbr_box", Vector3(0.26, 0.28, 0.26), glass_m, Vector3(-1.82, ftop + 1.10, -4.56), b2, false, false)
	bal_g.set_meta("no_batch", true)
	# West wall: Recirculating Acid/Perchlorate Fume Hood (500 m3/hr) + Acid Carboy
	var fh_x := -5.04
	var fh_z := -2.95
	sb.call("_prop_pbr_box", Vector3(0.78, 0.86, 1.62), frame_m, Vector3(fh_x, ftop + 0.43, fh_z), b2, true, true)
	sb.call("_prop_pbr_box", Vector3(0.76, 1.24, 1.60), cab_lt_m, Vector3(fh_x, ftop + 1.48, fh_z), b2, true, true)
	var fh_sash: MeshInstance3D = sb.call("_prop_pbr_box", Vector3(0.024, 0.60, 1.42), glass_m, Vector3(fh_x + 0.39, ftop + 1.38, fh_z), b2, false, false)
	fh_sash.set_meta("no_batch", true)
	sb.call("_prop_pbr_box", Vector3(0.26, 0.38, 0.26), cab_wht_m, Vector3(fh_x + 0.14, ftop + 0.24, fh_z + 1.02), b2, false, false)
	sb.call("_prop_cyl", 0.12, 0.12, 0.44, steel_m, Vector3(fh_x, ceil_y - 0.22, fh_z), b2, Vector3.ZERO, false, 14)
	_add_decal_quad(b2, Vector2(0.56, 0.14), _mat_stencil("H2_ACID_HOOD", Color(0.16, 0.20, 0.24), Color(0.84, 0.60, 0.16), "ACID SCRUBBER", "HNO3 / CLO4"), Vector3(fh_x + 0.39, ftop + 1.94, fh_z), PI * 0.5)
	# East wall: Sample Drop-Off Table with H2-RES-B Ca2+ vials & calibration board
	sb.call("_prop_pbr_box", Vector3(0.64, 0.86, 1.50), frame_m, Vector3(-0.50, ftop + 0.43, -2.95), b2, true, true)
	sb.call("_prop_pbr_box", Vector3(0.68, 0.04, 1.54), steel_m, Vector3(-0.50, ftop + 0.88, -2.95), b2, false, false)
	for vi in range(6):
		sb.call("_prop_cyl", 0.022, 0.022, 0.11, amber_m if vi < 3 else argon_blu_m, Vector3(-0.52, ftop + 0.96, -3.30 + float(vi) * 0.12), b2, Vector3.ZERO, false, 10)
	_add_board_label(b2, Vector3(-0.18, ftop + 1.56, -2.95), -PI * 0.5, Vector2(1.06, 0.60),
		Color(0.94, 0.94, 0.92), Color(0.16, 0.22, 0.28),
		"DR. TESSA · GEOCHEM ASSAYS\nH2-RES-B Ca2+ / pH CHECK\nMEI WOOL #2 LEACH: pH 8.9\nLOCAL GYPSUM + KIESERITE OK")

	# =========================================================================
	# H2 N-01 (x in [-6.55..-2.55], z in [+0.95..+5.50]): DR. KWAME MENSAH — PETROLOGY & CORE LAB
	# Door at (-4.55, 0.80), switch at (-3.70, 0.955); center working aisle (-4.55, 3.25) wide open!
	# =========================================================================
	var n1 := Node3D.new()
	n1.name = "H2_LabN01_Kwame"
	root.add_child(n1)
	# North wall: Heavy Core-Splitting Bench + Wet Diamond Rock Saw + 30 L Slurry Catch + HEPA Dust Hood
	sb.call("_prop_pbr_box", Vector3(3.10, 0.86, 0.78), frame_m, Vector3(-4.55, ftop + 0.43, 5.02), n1, true, true)
	sb.call("_prop_pbr_box", Vector3(3.16, 0.048, 0.82), steel_m, Vector3(-4.55, ftop + 0.88, 5.02), n1, false, false)
	# Wet diamond rock saw shroud + spinning diamond blade disc + closed 30 L slurry drum cleanly beside bench front
	sb.call("_prop_pbr_box", Vector3(0.76, 0.42, 0.54), cab_lt_m, Vector3(-5.45, ftop + 1.11, 5.00), n1, false, true)
	sb.call("_prop_cyl", 0.14, 0.14, 0.012, steel_m, Vector3(-5.45, ftop + 1.12, 4.92), n1, Vector3(PI * 0.5, 0.0, 0.0), false, 18)
	sb.call("_prop_cyl", 0.18, 0.18, 0.48, argon_blu_m, Vector3(-5.88, ftop + 0.24, 4.44), n1, Vector3.ZERO, true, 16)
	sb.call("_prop_cyl", 0.19, 0.19, 0.032, frame_m, Vector3(-5.88, ftop + 0.49, 4.44), n1, Vector3.ZERO, false, 16)
	# Overhead 350 m3/hr basalt-dust HEPA capture hood over rock saw
	sb.call("_prop_pbr_box", Vector3(1.04, 0.24, 0.68), steel_dk_m, Vector3(-5.45, ftop + 1.98, 5.00), n1, false, false)
	sb.call("_prop_cyl", 0.10, 0.10, 0.46, steel_m, Vector3(-5.45, ceil_y - 0.23, 5.00), n1, Vector3.ZERO, false, 12)
	# Polarizing Petrographic Microscope + colorful mineral crystal monitor (East half of North bench, facing South)
	sb.call("_prop_pbr_box", Vector3(0.24, 0.36, 0.24), bezel_m, Vector3(-3.88, ftop + 1.08, 4.96), n1, false, false)
	sb.call("_prop_pbr_box", Vector3(0.46, 0.30, 0.04), bezel_m, Vector3(-3.36, ftop + 1.14, 5.14), n1, false, false)
	sb.call("_emissive_box", Vector3(0.40, 0.24, 0.012), Color(0.54, 0.26, 0.48), Color(0.84, 0.48, 0.72), 0.85, Vector3(-3.36, ftop + 1.14, 5.11), n1)
	# West wall (x=-6.20): Vertical Core-Tube Storage Rack stocked with 5 upright basalt drill cores
	_build_industrial_rack(sb, n1, Vector3(-6.20, ftop, 3.05), 1.68, 0.52, 1.90, [0.16, 0.74, 1.32], PI * 0.5, frame_m, cab_lt_m)
	for ci in range(5):
		sb.call("_prop_cyl", 0.055, 0.055, 0.46, basalt_m, Vector3(-6.20, ftop + 0.98, 2.45 + float(ci) * 0.28), n1, Vector3.ZERO, false, 12)
	# East wall (x=-2.92): Stacked basalt feedstock crates tagged FOR MEI WOOL / BASALT FLUX + Petrology whiteboard
	for lay in range(2):
		sb.call("_prop_pbr_box", Vector3(0.58, 0.34, 0.78), wood_m, Vector3(-2.92, ftop + 0.18 + float(lay) * 0.36, 2.65), n1, true, true)
	_add_decal_quad(n1, Vector2(0.46, 0.18), _mat_stencil("H2_MEI_WOOL", Color(0.92, 0.90, 0.84), Color(0.76, 0.44, 0.24), "FOR MEI WOOL", "BASALT FLUX"), Vector3(-3.22, ftop + 0.54, 2.65), -PI * 0.5)
	_add_board_label(n1, Vector3(-2.59, ftop + 1.56, 3.25), -PI * 0.5, Vector2(1.06, 0.60),
		Color(0.94, 0.93, 0.90), Color(0.24, 0.18, 0.14),
		"DR. KWAME · PETROLOGY CORES\nBASALT WOOL FEEDSTOCK\nHIGH-PLAGIOCLASE + CaCO3\n-> H3 MEI & PLAYER ROCKWOOL")

	# H2 Dedicated Dimmable 48V/120V Horticultural Grow-Light Sub-Panel (on spine wall outside B-04, x=9.55, z=-0.64)
	var grow_p := Node3D.new()
	grow_p.name = "H2_GrowLightSubPanel"
	root.add_child(grow_p)
	sb.call("_prop_pbr_box", Vector3(0.48, 0.66, 0.14), cab_lt_m, Vector3(9.60, ftop + 1.40, -0.58), grow_p, false, true)
	sb.call("_emissive_box", Vector3(0.22, 0.03, 0.012), Color(0.16, 0.40, 0.22), Color(0.28, 0.92, 0.46), 1.15, Vector3(9.60, ftop + 1.62, -0.505), grow_p)
	_add_decal_quad(grow_p, Vector2(0.40, 0.18), _mat_stencil("H2_GROW_48V", Color(0.18, 0.22, 0.26), Color(0.26, 0.58, 0.40), "48V/120V GROW", "5.0KW TOU BUS"), Vector3(9.60, ftop + 1.40, -0.505), 0.0)


static func build_h3_lab_fitouts(sb: Node, parent: Node3D) -> void:
	## D-032 Standardized Hab 3 Basement Labs:
	##   - N-01 (x in [-6.55..-2.55], z in [+0.95..+5.50]): Dr. Elena Reyes — Human Factors & Psych Suite (NC-25)
	##   - B-01 (x in [-11.0..-5.725]): Dr. Lukas Weber — Geophysics & Space Weather
	##   - B-02 (x in [-5.425..-0.15]): Owen "Ollie" Halvorsen — Suits, Robotics & SMD Bench
	##   - B-03+B-04 (Unified 10.85 m x 4.15 m Executive Hall): Lin Mei-Hua (Mei) — High-Temp Basalt Ceramics & Kiln Hall
	##   + H3 East Bulkhead RF / Optical Baseband Coldplate Transceiver Rack
	var root := Node3D.new()
	root.name = "H3_LabFitouts"
	parent.add_child(root)

	var ftop: float = -2.68
	var ceil_y: float = -0.15
	var steel_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.70, 0.74, 0.78))
	var steel_dk_m: Material = sb.call("_pbr_mat", "brushed_steel", Color(0.30, 0.34, 0.38))
	var frame_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.22, 0.25, 0.29))
	var cab_wht_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.88, 0.90, 0.89))
	var cab_lt_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.46, 0.50, 0.54))
	var bezel_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.13, 0.14, 0.17))
	var wood_m: Material = sb.call("_pbr_mat", "wood", Color(0.56, 0.44, 0.32))
	var felt_m: Material = sb.call("_pbr_mat", "knit", Color(0.34, 0.36, 0.40))
	var cushion_m: Material = sb.call("_pbr_mat", "knit", Color(0.46, 0.38, 0.44))
	var glycol_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.44, 0.72))
	var glycol_ret_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.72, 0.36, 0.20))
	var fire_red_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.74, 0.18, 0.16))
	var haz_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.86, 0.60, 0.14))
	var argon_blu_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.18, 0.48, 0.64))
	var o2_grn_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.20, 0.56, 0.34))
	var esd_m: Material = sb.call("_pbr_mat", "rubber", Color(0.18, 0.34, 0.48))
	var refractory_m: Material = sb.call("_pbr_mat", "ceramic", Color(0.84, 0.76, 0.66))
	var wool_m: Material = sb.call("_pbr_mat", "knit", Color(0.62, 0.60, 0.48))
	var basalt_m: Material = sb.call("_pbr_mat", "powdercoat", Color(0.26, 0.24, 0.24))
	var brass_m: Material = sb.call("_pbr_mat", "brushed_brass", Color(0.76, 0.60, 0.26))
	var glass_m := StandardMaterial3D.new()
	glass_m.albedo_color = Color(0.72, 0.90, 0.94, 0.30)
	glass_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass_m.roughness = 0.08

	# =========================================================================
	# H3 N-01 (x in [-6.55..-2.55], z in [+0.95..+5.50]): DR. ELENA REYES — HUMAN FACTORS & PSYCH SUITE
	# Acoustically isolated enclosed bay; door at (-4.55, 0.80), switch at (-3.70, 0.955).
	# =========================================================================
	var e1 := Node3D.new()
	e1.name = "H3_LabN01_Elena"
	root.add_child(e1)
	# Acoustic-isolated (NC-25) ribbed felt wall baffle slats along West & East walls
	for bi in range(5):
		var bz := 1.70 + float(bi) * 0.60
		sb.call("_prop_pbr_box", Vector3(0.05, 1.72, 0.34), felt_m, Vector3(-6.51, ftop + 1.24, bz), e1, false, false)
		sb.call("_prop_pbr_box", Vector3(0.05, 1.72, 0.34), felt_m, Vector3(-2.59, ftop + 1.24, bz), e1, false, false)
	# Silenced laminar ceiling diffuser
	sb.call("_prop_pbr_box", Vector3(1.10, 0.09, 0.64), cab_wht_m, Vector3(-4.55, ceil_y - 0.05, 2.35), e1, false, false)
	# North wall: PVT Cognitive Desk + Circadian LED Spectrum Hemisphere Dome + Cortisol ELISA Reader
	sb.call("_prop_pbr_box", Vector3(3.00, 0.046, 0.74), wood_m, Vector3(-4.55, ftop + 0.78, 5.02), e1, true, true)
	for lx: float in [-5.90, -4.55, -3.20]:
		sb.call("_prop_pbr_box", Vector3(0.06, 0.76, 0.66), frame_m, Vector3(lx, ftop + 0.38, 5.02), e1, false, true)
	# Glowing circadian tunable spectrum dome (purely emissive shell, zero OmniLight3D)
	var dome_m := StandardMaterial3D.new()
	dome_m.albedo_color = Color(0.96, 0.90, 0.80)
	dome_m.emission_enabled = true
	dome_m.emission = Color(0.95, 0.84, 0.66)
	dome_m.emission_energy_multiplier = 1.10
	sb.call("_prop_mesh", _sphere_mesh(0.24, 16, 10), dome_m, Vector3(-5.32, ftop + 1.06, 4.96), e1, Vector3.ZERO, false)
	sb.call("_prop_cyl", 0.26, 0.28, 0.06, frame_m, Vector3(-5.32, ftop + 0.84, 4.96), e1, Vector3.ZERO, false, 16)
	# PVT cognitive monitor (facing South) + benchtop salivary-cortisol ELISA reader
	sb.call("_prop_pbr_box", Vector3(0.58, 0.34, 0.04), bezel_m, Vector3(-4.45, ftop + 1.08, 5.16), e1, false, false)
	sb.call("_emissive_box", Vector3(0.52, 0.28, 0.012), Color(0.10, 0.22, 0.30), Color(0.22, 0.62, 0.78), 0.80, Vector3(-4.45, ftop + 1.08, 5.13), e1)
	sb.call("_prop_pbr_box", Vector3(0.42, 0.24, 0.36), cab_wht_m, Vector3(-3.55, ftop + 0.94, 4.96), e1, false, true)
	# East wall quiet psych/interview seating nook (Hero plush lounge armchair GLB + low wood side table)
	var chair_glb: Variant = sb.call(
		"_mount_lab_hero_glb",
		e1,
		"ElenaQuietNookArmchair_GLB",
		"res://assets/props/living/hab_lounge_armchair.glb",
		Vector3(-3.04, ftop, 2.75),
		-PI * 0.5,
		Vector3(0.79, 0.85, 0.80)
	)
	if chair_glb == null:
		sb.call("_prop_pbr_box", Vector3(0.68, 0.36, 0.72), cushion_m, Vector3(-3.04, ftop + 0.26, 2.75), e1, true, true)
		sb.call("_prop_pbr_box", Vector3(0.16, 0.52, 0.72), cushion_m, Vector3(-2.76, ftop + 0.64, 2.75), e1, false, true)
	sb.call("_prop_pbr_box", Vector3(0.42, 0.44, 0.42), wood_m, Vector3(-3.00, ftop + 0.22, 3.45), e1, true, true)
	# North wall Human Factors board centered cleanly above PVT desk (keeps all 5 West & East felt baffles symmetrical!)
	_add_board_label(e1, Vector3(-4.55, ftop + 1.82, 5.45), PI, Vector2(1.36, 0.66),
		Color(0.94, 0.93, 0.90), Color(0.24, 0.18, 0.28),
		"DR. ELENA · HUMAN FACTORS\nACOUSTIC SUITE: NC-25 (<38 dBA)\nCIRCADIAN & PVT STUDY LOG\nBIOPHILIA & COGNITIVE METRICS")

	# =========================================================================
	# H3 B-01 (x in [-11.0..-5.725]): DR. LUKAS WEBER — GEOPHYSICS & SPACE WEATHER
	# =========================================================================
	var l1 := Node3D.new()
	l1.name = "H3_LabB01_Lukas"
	root.add_child(l1)
	# South wall: Dual-Screen GPR Buried-Ice Mapping Desk + Glowing 48-HR SPE STORM ALERT Wall!
	sb.call("_prop_pbr_box", Vector3(3.30, 0.048, 0.76), frame_m, Vector3(-8.36, ftop + 0.80, -4.64), l1, true, true)
	for lx: float in [-9.87, -8.36, -6.85]:
		sb.call("_prop_pbr_box", Vector3(0.06, 0.78, 0.68), frame_m, Vector3(lx, ftop + 0.39, -4.64), l1, false, true)
	for mx: float in [-8.97, -7.77]:
		sb.call("_prop_pbr_box", Vector3(0.76, 0.44, 0.04), bezel_m, Vector3(mx, ftop + 1.12, -4.80), l1, false, false)
		sb.call("_emissive_box", Vector3(0.70, 0.38, 0.012), Color(0.06, 0.18, 0.30), Color(0.16, 0.58, 0.88), 0.90, Vector3(mx, ftop + 1.12, -4.77), l1)
	_add_board_label(l1, Vector3(-8.36, ftop + 1.82, -5.02), 0.0, Vector2(2.30, 0.74),
		Color(0.08, 0.10, 0.14), Color(0.96, 0.72, 0.24),
		"DR. LUKAS · SPACE WEATHER & GPR AQUIFER\n48-HR SPE STORM ALERT: GREEN (QUIET)\nDUST TAU: 0.42 · ARCADIA ICE: 25m DEPTH\nMET MAST (+56,-12) TELEMETRY LIVE",
		true, "H3_Lukas_SPE_AlertWall")
	# West wall: Dirty Ice-Core / Regolith Glovebox + Perchlorate Wash Slurry Carboy
	var gb_x := -10.56
	var gb_z := -2.85
	sb.call("_prop_pbr_box", Vector3(0.74, 0.86, 1.50), frame_m, Vector3(gb_x, ftop + 0.43, gb_z), l1, true, true)
	sb.call("_prop_pbr_box", Vector3(0.72, 0.86, 1.48), steel_m, Vector3(gb_x, ftop + 1.29, gb_z), l1, true, true)
	var gb_g: MeshInstance3D = sb.call("_prop_pbr_box", Vector3(0.024, 0.54, 1.32), glass_m, Vector3(gb_x + 0.37, ftop + 1.34, gb_z), l1, false, false)
	gb_g.set_meta("no_batch", true)
	for gpz: float in [gb_z - 0.28, gb_z + 0.28]:
		sb.call("_prop_cyl", 0.09, 0.09, 0.05, bezel_m, Vector3(gb_x + 0.38, ftop + 1.22, gpz), l1, Vector3(0.0, 0.0, PI * 0.5), false, 14)
	sb.call("_prop_pbr_box", Vector3(0.28, 0.40, 0.28), haz_m, Vector3(gb_x + 0.12, ftop + 0.22, gb_z + 0.96), l1, false, false)
	# East wall: -30 C Glacial Ice-Core Cryo-Chest
	sb.call("_prop_pbr_box", Vector3(0.74, 0.94, 1.44), cab_wht_m, Vector3(-6.12, ftop + 0.47, -2.95), l1, true, true)
	sb.call("_prop_pbr_box", Vector3(0.76, 0.06, 1.46), argon_blu_m, Vector3(-6.12, ftop + 0.96, -2.95), l1, false, false)
	_add_decal_quad(l1, Vector2(0.46, 0.16), _mat_stencil("H3_ICE_CHEST", Color(0.92, 0.94, 0.96), Color(0.18, 0.48, 0.64), "-30C ICE CORE", "GLACIAL CHEST"), Vector3(-6.50, ftop + 0.60, -2.95), -PI * 0.5)

	# =========================================================================
	# H3 B-02 (x in [-5.425..-0.15]): OWEN "OLLIE" HALVORSEN — SUITS, ROBOTICS & SMD
	# =========================================================================
	var o2 := Node3D.new()
	o2.name = "H3_LabB02_Ollie"
	root.add_child(o2)
	# West wall: Exterior-Vented Intumescent Li-Ion Battery Fire-Containment Charging Vault!
	var vault := Node3D.new()
	vault.name = "H3_Ollie_LiIonVault"
	o2.add_child(vault)
	var vx := -4.97
	var vz := -3.65
	sb.call("_prop_pbr_box", Vector3(0.74, 1.88, 1.24), fire_red_m, Vector3(vx, ftop + 0.94, vz), vault, true, true)
	sb.call("_prop_pbr_box", Vector3(0.03, 0.10, 1.20), haz_m, Vector3(vx + 0.38, ftop + 1.76, vz), vault, false, false)
	sb.call("_prop_pbr_box", Vector3(0.04, 0.32, 0.05), steel_m, Vector3(vx + 0.39, ftop + 1.00, vz + 0.32), vault, false, false)
	# CO2 flood bottle strapped beside vault + direct overhead pressure-relief duct to exterior hull
	sb.call("_prop_cyl", 0.085, 0.085, 0.82, fire_red_m, Vector3(vx + 0.06, ftop + 0.44, vz + 0.78), vault, Vector3.ZERO, true, 14)
	sb.call("_prop_cyl", 0.11, 0.11, 0.68, steel_dk_m, Vector3(vx, ceil_y - 0.34, vz), vault, Vector3.ZERO, false, 14)
	_add_decal_quad(vault, Vector2(0.56, 0.18), _mat_stencil("H3_LIION_VAULT", Color(0.16, 0.18, 0.22), Color(0.84, 0.56, 0.14), "LI-ION VAULT", "EXT VENTED CO2"), Vector3(vx + 0.38, ftop + 1.44, vz), PI * 0.5)

	# South-West: 300-bar xEMU PLSS Service Umbilical Manifold + Mounted xEMU Suit Torso/Bearing Jig!
	var plss := Node3D.new()
	plss.name = "H3_Ollie_PLSSManifold"
	o2.add_child(plss)
	var px := -3.90
	var pz := -4.78
	sb.call("_prop_pbr_box", Vector3(1.16, 1.56, 0.38), frame_m, Vector3(px, ftop + 0.78, pz), plss, true, true)
	for gx: float in [px - 0.34, px, px + 0.34]:
		sb.call("_prop_cyl", 0.056, 0.056, 0.032, cab_wht_m, Vector3(gx, ftop + 1.32, pz + 0.20), plss, Vector3(PI * 0.5, 0.0, 0.0), false, 14)
		sb.call("_prop_cyl", 0.016, 0.016, 0.62, o2_grn_m if gx < px else argon_blu_m, Vector3(gx, ftop + 0.90, pz + 0.22), plss, Vector3.ZERO, false, 10)
	_add_decal_quad(plss, Vector2(0.54, 0.16), _mat_stencil("H3_PLSS_300B", Color(0.16, 0.20, 0.24), Color(0.20, 0.56, 0.34), "XEMU PLSS", "300 BAR O2 H2O"), Vector3(px, ftop + 1.50, pz + 0.20), 0.0)
	# Mounted xEMU Spacesuit Hard Upper Torso & Waist Bearing Maintenance Stand (x=-2.45, z=-4.25)
	var sx := -2.45
	var sz := -4.25
	sb.call("_prop_pbr_box", Vector3(0.64, 0.06, 0.64), steel_dk_m, Vector3(sx, ftop + 0.03, sz), o2, true, true)
	sb.call("_prop_cyl", 0.036, 0.042, 1.06, steel_m, Vector3(sx, ftop + 0.56, sz), o2, Vector3.ZERO, false, 12)
	sb.call("_prop_mesh", _torus_mesh(0.22, 0.028), steel_m, Vector3(sx, ftop + 1.06, sz), o2, Vector3.ZERO, false)
	sb.call("_prop_pbr_box", Vector3(0.46, 0.52, 0.34), cab_wht_m, Vector3(sx, ftop + 1.36, sz), o2, true, true)
	sb.call("_prop_mesh", _sphere_mesh(0.15, 14, 8), glass_m, Vector3(sx, ftop + 1.72, sz), o2, Vector3.ZERO, false)

	# East wall: Grounded ESD SMD Rework Bench + Oscilloscope + Open-Chassis Player 4-Head Doser v2.0 Breadboard!
	var ex := -0.66
	var ez := -3.05
	sb.call("_prop_pbr_box", Vector3(0.78, 0.86, 2.30), frame_m, Vector3(ex, ftop + 0.43, ez), o2, true, true)
	sb.call("_prop_pbr_box", Vector3(0.82, 0.044, 2.34), esd_m, Vector3(ex - 0.02, ftop + 0.88, ez), o2, false, false)
	# 4-channel digital oscilloscope
	sb.call("_prop_pbr_box", Vector3(0.32, 0.24, 0.40), bezel_m, Vector3(ex + 0.08, ftop + 1.02, ez - 0.65), o2, false, true)
	sb.call("_emissive_box", Vector3(0.012, 0.16, 0.24), Color(0.06, 0.24, 0.18), Color(0.18, 0.88, 0.58), 0.95, Vector3(ex - 0.085, ftop + 1.02, ez - 0.65), o2)
	# Open-chassis Player 4-Head Peristaltic Doser v2.0 breadboard + OLED
	sb.call("_prop_pbr_box", Vector3(0.36, 0.04, 0.48), o2_grn_m, Vector3(ex - 0.08, ftop + 0.92, ez + 0.24), o2, false, false)
	for hi in range(4):
		sb.call("_prop_cyl", 0.032, 0.032, 0.06, haz_m, Vector3(ex - 0.08, ftop + 0.96, ez + 0.08 + float(hi) * 0.10), o2, Vector3.ZERO, false, 12)
	sb.call("_emissive_box", Vector3(0.012, 0.05, 0.12), Color(0.10, 0.28, 0.38), Color(0.24, 0.78, 0.96), 1.15, Vector3(ex - 0.24, ftop + 0.97, ez + 0.24), o2)
	_add_board_label(o2, Vector3(-0.22, ftop + 1.56, -3.05), -PI * 0.5, Vector2(1.24, 0.62),
		Color(0.10, 0.13, 0.16), Color(0.94, 0.76, 0.34),
		"OLLIE · SUITS & EMBEDDED SMD\nH2 PLAYER DOSER v2.0 BREADBOARD\nPHASE-AWARE PART A/B + SPE SAFE\nXEMU BEARING CHECK: 16 SUITS",
		true)

	# =========================================================================
	# H3 B-03 + B-04 (Unified 10.85 m x 4.15 m Executive Hall, x in [0.15..11.00]):
	# LIN MEI-HUA ("MEI") — HEAVY BASALT CERAMICS, MINERAL-WOOL & KILN HALL
	# Generous thermal/safety clearances; clears BOTH doors (2.79 & 8.36) and switches (3.63 & 9.20)!
	# =========================================================================
	var m34 := Node3D.new()
	m34.name = "H3_LabB34_Mei"
	root.add_child(m34)
	# 1. West Thermal Zone: 1,350 C Basalt-Melting Crucible wrapped in DIRECT 12 kWth PROPYLENE-GLYCOL COOLING JACKET
	var kiln := Node3D.new()
	kiln.name = "H3_Mei_KilnGlycolJacket"
	m34.add_child(kiln)
	var kx := 1.95
	var kz := -4.25
	# Floor safety hazard perimeter apron around hot kiln plinth
	sb.call("_prop_pbr_box", Vector3(1.80, 0.012, 1.56), haz_m, Vector3(kx, ftop + 0.006, kz), kiln, false, false)
	sb.call("_prop_pbr_box", Vector3(1.64, 0.014, 1.40), steel_dk_m, Vector3(kx, ftop + 0.007, kz), kiln, false, false)
	# Heavy steel furnace plinth + refractory kiln drum + insulated stainless/glycol cooling jacket
	sb.call("_prop_pbr_box", Vector3(1.24, 0.68, 1.06), frame_m, Vector3(kx, ftop + 0.34, kz), kiln, true, true)
	sb.call("_prop_cyl", 0.36, 0.38, 0.78, refractory_m, Vector3(kx, ftop + 1.08, kz), kiln, Vector3.ZERO, true, 20)
	for jy: float in [0.84, 1.00, 1.16, 1.32]:
		var jm: Material = glycol_blu_m if int(roundi(jy * 100.0)) % 32 == 20 else glycol_ret_m
		sb.call("_prop_cyl", 0.415, 0.415, 0.065, jm, Vector3(kx, ftop + jy, kz), kiln, Vector3.ZERO, false, 20)
	sb.call("_emissive_box", Vector3(0.18, 0.10, 0.020), Color(0.88, 0.36, 0.08), Color(1.0, 0.54, 0.14), 1.45, Vector3(kx, ftop + 1.12, kz + 0.41), kiln)
	sb.call("_prop_cyl", 0.028, 0.028, 1.48, glycol_blu_m, Vector3(kx - 0.50, ftop + 1.76, kz - 0.24), kiln, Vector3.ZERO, false, 12)
	sb.call("_prop_cyl", 0.028, 0.028, 1.48, glycol_ret_m, Vector3(kx - 0.38, ftop + 1.76, kz - 0.24), kiln, Vector3.ZERO, false, 12)
	_add_decal_quad(kiln, Vector2(0.56, 0.18), _mat_stencil("H3_KILN_12KW", Color(0.16, 0.18, 0.22), Color(0.82, 0.42, 0.16), "1350C KILN", "12KW PG JACKET"), Vector3(kx, ftop + 0.44, kz + 0.535), 0.0)
	# Overhead 400 m3/hr High-Temp Basalt-Fiber HEPA Capture Hood directly above crucible
	sb.call("_prop_pbr_box", Vector3(1.56, 0.28, 1.24), steel_dk_m, Vector3(kx, ftop + 2.02, kz), kiln, false, false)
	sb.call("_prop_cyl", 0.14, 0.14, 0.40, steel_m, Vector3(kx, ceil_y - 0.20, kz), kiln, Vector3.ZERO, false, 14)
	# Ar / N2 Annealing Purge Bottles west of kiln (x=0.52..0.80, z=-4.62)
	for ai in range(2):
		var ax := 0.54 + float(ai) * 0.26
		sb.call("_prop_cyl", 0.10, 0.10, 1.12, argon_blu_m if ai == 0 else steel_dk_m, Vector3(ax, ftop + 0.56, -4.62), m34, Vector3.ZERO, true, 14)
		sb.call("_prop_cyl", 0.020, 0.020, 0.10, brass_m, Vector3(ax, ftop + 1.17, -4.62), m34, Vector3.ZERO, false, 10)

	# 2. Mineral-Wool Centrifuge Spinner & Fiber Catch Chamber (east of kiln: x=3.95, z=-4.36)
	var spin := Node3D.new()
	spin.name = "H3_Mei_WoolSpinner"
	m34.add_child(spin)
	var spx := 3.95
	var spz := -4.36
	sb.call("_prop_pbr_box", Vector3(1.42, 0.72, 0.96), frame_m, Vector3(spx, ftop + 0.36, spz), spin, true, true)
	sb.call("_prop_cyl", 0.28, 0.28, 0.46, steel_m, Vector3(spx - 0.32, ftop + 0.95, spz), spin, Vector3(0.0, 0.0, PI * 0.5), true, 18)
	# Insulated stainless melt-feed chute bridging from kiln direction + fiber batting catch hood
	sb.call("_prop_pbr_box", Vector3(0.76, 0.62, 0.80), cab_lt_m, Vector3(spx + 0.28, ftop + 1.03, spz), spin, true, true)
	var sp_gls: MeshInstance3D = sb.call("_prop_pbr_box", Vector3(0.58, 0.36, 0.024), glass_m, Vector3(spx + 0.28, ftop + 1.06, spz + 0.40), spin, false, false)
	sp_gls.set_meta("no_batch", true)
	# Spun mineral-wool batting pad visible inside catch chamber + flush exhaust riser seated into hood top
	sb.call("_prop_pbr_box", Vector3(0.54, 0.14, 0.52), wool_m, Vector3(spx + 0.28, ftop + 0.84, spz + 0.04), spin, false, false)
	var sp_duct_h := ceil_y - (ftop + 1.32)
	sb.call("_prop_cyl", 0.10, 0.10, sp_duct_h, steel_m, Vector3(spx + 0.28, ceil_y - sp_duct_h * 0.5, spz), spin, Vector3.ZERO, false, 12)
	_add_decal_quad(spin, Vector2(0.58, 0.16), _mat_stencil("H3_WOOL_SPIN", Color(0.16, 0.18, 0.22), Color(0.28, 0.58, 0.42), "BASALT WOOL", "SPINNER UNIT"), Vector3(spx, ftop + 0.44, spz + 0.485), 0.0)

	# 3. Heavy Basalt Jaw-Crusher & Sieve Shaker Station (South-Center: x=6.05, z=-4.52)
	var crush := Node3D.new()
	crush.name = "H3_Mei_RockCrusher"
	m34.add_child(crush)
	var crx := 6.05
	var crz := -4.52
	sb.call("_prop_pbr_box", Vector3(1.10, 0.88, 0.82), frame_m, Vector3(crx, ftop + 0.44, crz), crush, true, true)
	# Tapered feedstock hopper + dust-tight sieve shroud + crushed basalt collection bin
	sb.call("_prop_cyl", 0.28, 0.16, 0.42, steel_dk_m, Vector3(crx - 0.22, ftop + 1.09, crz), crush, Vector3.ZERO, true, 14)
	sb.call("_prop_pbr_box", Vector3(0.42, 0.44, 0.44), cab_lt_m, Vector3(crx + 0.26, ftop + 1.10, crz), crush, false, true)
	sb.call("_prop_pbr_box", Vector3(0.46, 0.34, 0.46), basalt_m, Vector3(crx - 0.22, ftop + 0.20, crz + 0.20), crush, false, false)
	_add_decal_quad(crush, Vector2(0.54, 0.16), _mat_stencil("H3_CRUSHER", Color(0.16, 0.18, 0.22), Color(0.84, 0.56, 0.16), "JAW CRUSHER", "REGOLITH FEED"), Vector3(crx, ftop + 0.62, crz + 0.415), 0.0)

	# 4. Central Glazing & Inspection Island Table (x=5.60, z=-2.62; clears BOTH doorways 2.79 & 8.36!)
	sb.call("_prop_pbr_box", Vector3(2.20, 0.86, 0.90), frame_m, Vector3(5.60, ftop + 0.43, -2.62), m34, true, true)
	sb.call("_prop_pbr_box", Vector3(2.26, 0.048, 0.94), steel_m, Vector3(5.60, ftop + 0.88, -2.62), m34, false, false)
	# Backlit translucent Martian glass inspection panel + Batch #1..#3 rockwool iteration trays
	sb.call("_emissive_box", Vector3(0.74, 0.024, 0.48), Color(0.62, 0.74, 0.68), Color(0.84, 0.94, 0.88), 0.75, Vector3(5.05, ftop + 0.92, -2.62), m34)
	for bi in range(3):
		var bx := 5.75 + float(bi) * 0.30
		sb.call("_prop_pbr_box", Vector3(0.24, 0.08, 0.36), wool_m if bi == 2 else (refractory_m if bi == 1 else cab_lt_m), Vector3(bx, ftop + 0.94, -2.58), m34, false, false)

	# 5. East Annealing Lehr / Curing Oven Bench (x=8.85, z=-4.56)
	sb.call("_prop_pbr_box", Vector3(2.40, 0.86, 0.80), frame_m, Vector3(8.85, ftop + 0.43, -4.56), m34, true, true)
	sb.call("_prop_pbr_box", Vector3(2.46, 0.046, 0.84), steel_m, Vector3(8.85, ftop + 0.88, -4.56), m34, false, false)
	sb.call("_prop_pbr_box", Vector3(1.18, 0.64, 0.68), refractory_m, Vector3(8.40, ftop + 1.22, -4.56), m34, true, true)
	sb.call("_emissive_box", Vector3(0.32, 0.04, 0.016), Color(0.82, 0.38, 0.10), Color(1.0, 0.58, 0.20), 1.10, Vector3(8.40, ftop + 1.44, -4.21), m34)
	_add_decal_quad(m34, Vector2(0.56, 0.16), _mat_stencil("H3_ANNEAL_OVEN", Color(0.16, 0.18, 0.22), Color(0.76, 0.44, 0.24), "ANNEAL LEHR", "650C CURE"), Vector3(8.40, ftop + 1.18, -4.21), 0.0)
	# Stack of freshly glazed basalt ceramic tiles cooling beside oven
	for ti in range(4):
		sb.call("_prop_pbr_box", Vector3(0.32, 0.032, 0.32), refractory_m if ti % 2 == 0 else basalt_m, Vector3(9.48, ftop + 0.92 + float(ti) * 0.036, -4.52), m34, false, false)

	# 6. East Wall Heavy Curing & Finished-Ware Storage Rack (x=10.56, z=-3.05, 2.30 m along Z)
	_build_industrial_rack(sb, m34, Vector3(10.56, ftop, -3.05), 2.30, 0.54, 1.94, [0.16, 0.72, 1.28, 1.82], -PI * 0.5, frame_m, cab_lt_m)
	for ri in range(4):
		var rz_b := -3.80 + float(ri) * 0.48
		# Lower shelf: sintered basalt floor bricks & crucibles
		sb.call("_prop_pbr_box", Vector3(0.36, 0.22, 0.36), refractory_m if ri % 2 == 0 else basalt_m, Vector3(10.54, ftop + 0.30, rz_b), m34, false, false)
		# Middle shelf: packaged rockwool grow-plug bales ready for H2 Agronomy!
		sb.call("_prop_pbr_box", Vector3(0.38, 0.24, 0.38), wool_m, Vector3(10.54, ftop + 0.87, rz_b), m34, false, false)
	_add_decal_quad(m34, Vector2(0.48, 0.16), _mat_stencil("H3_ROCKWOOL_BALES", Color(0.92, 0.92, 0.86), Color(0.28, 0.58, 0.42), "ROCKWOOL BALES", "FOR H2 AGRONOMY"), Vector3(10.28, ftop + 1.44, -3.05), -PI * 0.5)

	# Mei's Process Whiteboard mounted cleanly on West wall facing East (+PI*0.5)
	_add_board_label(m34, Vector3(0.22, ftop + 1.54, -2.85), PI * 0.5, Vector2(1.24, 0.66),
		Color(0.94, 0.92, 0.88), Color(0.22, 0.16, 0.12),
		"MEI · HEAVY BASALT CERAMICS HALL\nBATCH #1: GLASS SHOT - FAIL\nBATCH #2: HIGH pH - TESSA\nBATCH #3: +8% CaCO3 -> H2 PLAYER!")

	# H3 East Bulkhead RF / Optical Baseband Coldplate Transceiver Rack (North open utility wall x=7.50, z=5.14)
	var rf := Node3D.new()
	rf.name = "H3_EastRF_ColdplateRack"
	root.add_child(rf)
	var rx := 7.50
	var rz := 5.14
	sb.call("_prop_pbr_box", Vector3(0.86, 1.96, 0.62), frame_m, Vector3(rx, ftop + 0.98, rz), rf, true, true)
	for rui in range(5):
		sb.call("_prop_pbr_box", Vector3(0.76, 0.18, 0.03), steel_dk_m, Vector3(rx, ftop + 0.36 + float(rui) * 0.30, rz - 0.315), rf, false, false)
		sb.call("_emissive_box", Vector3(0.14, 0.022, 0.012), Color(0.08, 0.30, 0.24), Color(0.18, 0.88, 0.62), 1.15, Vector3(rx + 0.24, ftop + 0.36 + float(rui) * 0.30, rz - 0.335), rf)
	sb.call("_prop_cyl", 0.022, 0.022, 1.90, glycol_blu_m, Vector3(rx + 0.46, ftop + 1.00, rz - 0.10), rf, Vector3.ZERO, false, 10)
	sb.call("_prop_cyl", 0.022, 0.022, 1.90, glycol_ret_m, Vector3(rx + 0.46, ftop + 1.00, rz + 0.08), rf, Vector3.ZERO, false, 10)
	_add_decal_quad(rf, Vector2(0.54, 0.16), _mat_stencil("H3_RF_OPT", Color(0.14, 0.18, 0.24), Color(0.24, 0.54, 0.72), "COM-OPT / KA", "1.2KW COLDPLATE"), Vector3(rx - 0.06, ftop + 1.84, rz - 0.32), PI)


