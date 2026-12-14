class_name Wave2ConstructionController
extends Node3D
## Live arbitrary-speed deterministic Wave 2 (Block 2: H4-H6) construction controller.
##
## Architecture (HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md Rev 2.1):
##  - Block 2 centers: H4 (-30.0, +30.0), H5 (0.0, +30.0), H6 (+30.0, +30.0)
##    keeping +Z airlock orientation so Block 2 South walls sit at z = +24.60 m
##    (exact 18.80 m wall-to-wall North Street from Block 1's +5.80 m North wall).
##  - West Roof Casting Apron at (-52.0, +30.0); West Regolith Borrow Cut at (-48.0, +22.5).
##  - Pure O(1) deterministic state evaluation from continuous Sol (1x, 60x, +30 Sol skips,
##    or debug_sol_override scrubbing produce identical physical geometry with zero drift).
##  - Pushes live telemetry every 0.25 s to any Label3D in groups "h1_noc_status_board"
##    and "h1_countdown_board".

const BLOCK1_NORTH_WALL_Z: float = 5.80
const BLOCK2_CENTER_Z: float = 30.0
const BLOCK2_HALF_W: float = 11.30 # 22.60 m outer E-W footprint
const BLOCK2_HALF_D: float = 5.40  # 10.80 m outer N-S footprint -> South wall at +24.60 m (18.80 m street)
const NORTH_STREET_CLEARANCE_M: float = (BLOCK2_CENTER_Z - BLOCK2_HALF_D) - BLOCK1_NORTH_WALL_Z # 18.80 m

const WALL_THICK: float = 0.62
const WALL_MAX_H: float = 3.40
const BEAD_COURSE_M: float = 0.03
const SLAB_THICK: float = 0.18
const ROOF_PANELS_PER_HAB: int = 12
const SHIP5_ARRIVAL_SOL: float = 864.0
const BINDER_TOTAL_KG: float = 16000.0

const HAB_NAMES: Array[String] = ["H4", "H5", "H6"]
const HAB_CENTERS_XZ: Array[Vector2] = [
	Vector2(-30.0, BLOCK2_CENTER_Z),
	Vector2(0.0, BLOCK2_CENTER_Z),
	Vector2(30.0, BLOCK2_CENTER_Z),
]
const CASTING_APRON_XZ: Vector2 = Vector2(-52.0, 30.0)
const BORROW_PILE_XZ: Vector2 = Vector2(-48.0, 22.5)

@export var debug_sol_override: float = -1.0

var _height_fn: Callable = Callable()
var _infra_root: Node3D = null
var _mars_clock: Node = null
var _mats: Dictionary = {}

var _telemetry_accum: float = 0.0
var _last_applied_sol: float = -9999.0
var last_state: Dictionary = {}
var last_noc_text: String = ""
var last_countdown_text: String = ""

# Dynamic visual node references
var _hab_nodes: Array[Dictionary] = []
var _tunnel_trenches: Array[Node3D] = []
var _borrow_mound: Node3D = null
var _survey_root: Node3D = null
var _excavator_rig: Node3D = null
var _excavator_boom: Node3D = null
var _sinterer_rig: Node3D = null
var _gantry_rig: Node3D = null
var _gantry_bridge: Node3D = null
var _gantry_nozzle: Node3D = null
var _hauler_rig: Node3D = null
var _casting_jig_root: Node3D = null
var _casting_panels: Array[Node3D] = []
var _crane_rig: Node3D = null
var _crane_slewing: Node3D = null
var _crane_payload: Node3D = null
var _conduits_root: Node3D = null


func setup(height_fn: Callable, infra_root: Node3D = null) -> void:
	_height_fn = height_fn
	_infra_root = infra_root
	_mats = _create_materials()
	_build_site_geometry()
	_apply_visuals(1.0)


func _ready() -> void:
	add_to_group("wave2_construction_controller")
	_resolve_mars_clock()
	if _hab_nodes.is_empty():
		_mats = _create_materials()
		_build_site_geometry()
	var initial_sol: float = _get_active_sol()
	_apply_visuals(initial_sol)
	_push_telemetry(last_state)


func set_sol_override(sol_val: float) -> void:
	debug_sol_override = sol_val
	var target_sol: float = _get_active_sol()
	_apply_visuals(target_sol)
	_push_telemetry(last_state)


func _process(delta: float) -> void:
	var active_sol: float = _get_active_sol()
	if absf(active_sol - _last_applied_sol) > 0.00001:
		_apply_visuals(active_sol)
	_telemetry_accum += delta
	if _telemetry_accum >= 0.25:
		_telemetry_accum = 0.0
		_push_telemetry(last_state)


func _resolve_mars_clock() -> Node:
	if _mars_clock != null and is_instance_valid(_mars_clock):
		return _mars_clock
	var p: Node = get_parent()
	while p != null:
		var candidate: Node = p.get_node_or_null("MarsClock")
		if candidate != null:
			_mars_clock = candidate
			return _mars_clock
		var prop_clk: Variant = p.get("mars_clock")
		if prop_clk is Node and is_instance_valid(prop_clk):
			_mars_clock = prop_clk as Node
			return _mars_clock
		p = p.get_parent()
	if is_inside_tree():
		var root_node: Node = get_tree().current_scene
		if root_node != null:
			var found: Node = root_node.find_child("MarsClock", true, false)
			if found != null:
				_mars_clock = found
				return _mars_clock
	return null


func _get_active_sol() -> float:
	if debug_sol_override >= 0.0:
		return debug_sol_override
	var clk: Node = _resolve_mars_clock()
	if clk != null and clk.has_method("get_elapsed_sols"):
		return 1.0 + float(clk.call("get_elapsed_sols"))
	return 1.0


func _sample_ground(x: float, z: float) -> float:
	if _height_fn.is_valid():
		return float(_height_fn.call(x, z))
	return 0.0


# ---------------------------------------------------------------------------
# PURE O(1) DETERMINISTIC CONSTRUCTION STATE SIMULATOR
# ---------------------------------------------------------------------------

static func compute_state(sol_raw: float) -> Dictionary:
	var sol: float = maxf(0.0, sol_raw)
	var phase: int = 0
	var phase_name: String = "PHASE 0: SURVEY & BORROW PREP"
	var active_hab_idx: int = 0
	var print_status: String = "SURVEYING BLOCK 2 PAD"

	var slab_progress: Array[float] = [0.0, 0.0, 0.0]
	var hab_wall_heights: Array[float] = [0.0, 0.0, 0.0]
	var hab_wall_courses: Array[int] = [0, 0, 0]
	var hab_airlock_placed: Array[bool] = [false, false, false]
	var hab_roof_panels: Array[int] = [0, 0, 0]
	var hab_sealed: Array[bool] = [false, false, false]
	var casting_panels_cured: int = 0
	var binder_used_frac: float = 0.0

	if sol < 41.0:
		phase = 0
		phase_name = "PHASE 0: SURVEY & BORROW PREP"
		active_hab_idx = clampi(int(floor(sol / 14.0)), 0, 2)
		print_status = "EXCAVATOR GRADING WEST BORROW CUT"
	elif sol < 121.0:
		phase = 1
		phase_name = "PHASE 1: EXCAVATION & SINTERING"
		var p1: float = clampf((sol - 41.0) / 80.0, 0.0, 1.0)
		var scaled: float = p1 * 3.0
		active_hab_idx = clampi(int(floor(scaled)), 0, 2)
		for i in range(3):
			slab_progress[i] = clampf(scaled - float(i), 0.0, 1.0)
		casting_panels_cured = int(floor(p1 * 4.0))
		print_status = "MICROWAVE SINTERING %s FOUNDATION SLAB" % HAB_NAMES[active_hab_idx]
	elif sol < 421.0:
		phase = 2
		phase_name = "PHASE 2: 3D LAVACRETE PRINTING"
		active_hab_idx = clampi(int(floor((sol - 121.0) / 100.0)), 0, 2)
		for i in range(3):
			slab_progress[i] = 1.0
			var start_s: float = 121.0 + float(i) * 100.0
			if sol >= start_s:
				# Critical realism: titanium airlock bulkhead & interior door bucks
				# are anchored on the slab BEFORE walls print up around them!
				hab_airlock_placed[i] = true
				var u: float = clampf((sol - start_s) / 100.0, 0.0, 1.0)
				if u >= 1.0:
					hab_wall_heights[i] = WALL_MAX_H
					hab_wall_courses[i] = int(round(WALL_MAX_H / BEAD_COURSE_M))
				else:
					var courses: int = int(floor((u * WALL_MAX_H) / BEAD_COURSE_M))
					hab_wall_courses[i] = courses
					hab_wall_heights[i] = clampf(float(courses) * BEAD_COURSE_M, 0.0, WALL_MAX_H)
		var p2: float = clampf((sol - 121.0) / 300.0, 0.0, 1.0)
		binder_used_frac = p2
		casting_panels_cured = clampi(4 + int(floor(p2 * 32.0)), 0, 36)
		print_status = "PRINTING %s COURSE %d (%.2f m)" % [
			HAB_NAMES[active_hab_idx],
			hab_wall_courses[active_hab_idx],
			hab_wall_heights[active_hab_idx],
		]
	elif sol < 581.0:
		phase = 3
		phase_name = "PHASE 3: PREFAB ROOF & SEALING"
		binder_used_frac = 1.0
		casting_panels_cured = 36
		for i in range(3):
			slab_progress[i] = 1.0
			hab_airlock_placed[i] = true
			hab_wall_heights[i] = WALL_MAX_H
			hab_wall_courses[i] = int(round(WALL_MAX_H / BEAD_COURSE_M))
		var roof_frac: float = clampf((sol - 421.0) / 144.0, 0.0, 1.0)
		var total_installed: int = int(floor(roof_frac * 36.0))
		active_hab_idx = clampi(int(floor(float(mini(total_installed, 35)) / 12.0)), 0, 2)
		for i in range(3):
			hab_roof_panels[i] = clampi(total_installed - i * ROOF_PANELS_PER_HAB, 0, ROOF_PANELS_PER_HAB)
			hab_sealed[i] = (hab_roof_panels[i] >= ROOF_PANELS_PER_HAB and sol >= 469.0 + float(i) * 48.0)
		if total_installed < 36:
			print_status = "CRANE HOISTING %s ROOF PANEL %d/12" % [
				HAB_NAMES[active_hab_idx],
				mini(hab_roof_panels[active_hab_idx] + 1, ROOF_PANELS_PER_HAB),
			]
		else:
			print_status = "EPDM SEALING & PRESSURE DECAY TESTS"
	else:
		phase = 4
		phase_name = "PHASE 4: COMPLETED & PRESSURIZED STANDBY"
		active_hab_idx = 2
		binder_used_frac = 1.0
		casting_panels_cured = 36
		for i in range(3):
			slab_progress[i] = 1.0
			hab_airlock_placed[i] = true
			hab_wall_heights[i] = WALL_MAX_H
			hab_wall_courses[i] = int(round(WALL_MAX_H / BEAD_COURSE_M))
			hab_roof_panels[i] = ROOF_PANELS_PER_HAB
			hab_sealed[i] = true
		print_status = "H4-H6 PRESSURIZED STANDBY (READY FOR SHIP 5)"

	var binder_rem: float = maxf(400.0, BINDER_TOTAL_KG - binder_used_frac * (BINDER_TOTAL_KG - 400.0))
	var sols_to_ship5: float = maxf(0.0, SHIP5_ARRIVAL_SOL - sol)
	return {
		"sol": sol,
		"phase": phase,
		"phase_name": phase_name,
		"active_hab_idx": active_hab_idx,
		"active_hab_name": HAB_NAMES[active_hab_idx],
		"slab_progress": slab_progress,
		"hab_wall_heights": hab_wall_heights,
		"hab_wall_courses": hab_wall_courses,
		"hab_airlock_placed": hab_airlock_placed,
		"hab_roof_panels": hab_roof_panels,
		"hab_sealed": hab_sealed,
		"casting_panels_cured": casting_panels_cured,
		"binder_remaining_kg": binder_rem,
		"sols_to_ship5": sols_to_ship5,
		"print_status": print_status,
	}


# ---------------------------------------------------------------------------
# VISUAL UPDATE ENGINE (O(1) AT ANY TIME SCALE OR SOL SCRUB)
# ---------------------------------------------------------------------------

func _apply_visuals(sol: float) -> void:
	_last_applied_sol = sol
	var st: Dictionary = compute_state(sol)
	last_state = st

	var phase: int = int(st["phase"])
	var active_idx: int = int(st["active_hab_idx"])
	var slab_progress: Array = st["slab_progress"]
	var wall_heights: Array = st["hab_wall_heights"]
	var airlocks: Array = st["hab_airlock_placed"]
	var roof_panels: Array = st["hab_roof_panels"]
	var sealed: Array = st["hab_sealed"]
	var cured_count: int = int(st["casting_panels_cured"])

	# Avoid duplicate static stowed equipment while deployed on Block 2!
	_sync_static_fleet_visibility(phase)

	# Survey stakes stay visible during Phase 0-1, removed once slabs/walls cover corners
	if _survey_root != null:
		_survey_root.visible = (phase <= 1)

	# Borrow pile shrinks gently during Phase 2 printing
	if _borrow_mound != null:
		var mound_s: float = 0.65 if phase == 0 else (1.0 if phase == 1 else (maxf(0.45, 1.0 - clampf((sol - 121.0) / 350.0, 0.0, 0.55))))
		_borrow_mound.scale = Vector3(1.0, mound_s, 1.0)

	# Tunnel trenches between H4-H5 and H5-H6
	for t_node in _tunnel_trenches:
		t_node.visible = (phase >= 1)

	# Per-hab visual progression (H4, H5, H6)
	for i in range(3):
		var hd: Dictionary = _hab_nodes[i]
		var slab_p: float = float(slab_progress[i])
		var wall_h: float = float(wall_heights[i])
		var airlock_on: bool = bool(airlocks[i])
		var r_count: int = int(roof_panels[i])
		var is_sealed: bool = bool(sealed[i])

		var pit_node: Node3D = hd["pit"] as Node3D
		pit_node.visible = (phase >= 1)

		var slab_node: Node3D = hd["slab"] as Node3D
		slab_node.visible = (slab_p > 0.01)
		slab_node.scale = Vector3(maxf(0.05, slab_p), 1.0, 1.0)

		# Airlock bulkhead + interior steel door bucks appear BEFORE walls grow around them
		var fixtures_node: Node3D = hd["fixtures"] as Node3D
		fixtures_node.visible = airlock_on

		# Lavacrete 30 mm ribbed walls grow continuously from 0 -> 3.40 m
		var walls_node: Node3D = hd["walls"] as Node3D
		walls_node.visible = (wall_h >= BEAD_COURSE_M)
		if walls_node.visible:
			walls_node.scale = Vector3(1.0, wall_h / WALL_MAX_H, 1.0)

		var wall_col: CollisionShape3D = hd["wall_collider"] as CollisionShape3D
		if wall_col != null:
			wall_col.disabled = (wall_h < 0.50)

		# Vaulted pre-fabbed roof panels (12 per hab)
		var panels: Array = hd["roof_panels"]
		for p_idx in range(panels.size()):
			var p_node: Node3D = panels[p_idx] as Node3D
			p_node.visible = (p_idx < r_count)

		# Pressure test markers & glowing green standby beacon
		var seal_node: Node3D = hd["seal_markers"] as Node3D
		seal_node.visible = (phase == 3 and is_sealed)

		var beacon_node: Node3D = hd["standby_beacon"] as Node3D
		beacon_node.visible = (phase >= 4)

	# Phase 4 HVDC + glycol tie-in conduits
	if _conduits_root != null:
		_conduits_root.visible = (phase >= 4)

	# Casting jig curing panels (-52, +30)
	if _casting_jig_root != null:
		_casting_jig_root.visible = (phase >= 1)
		var installed_total: int = int(roof_panels[0]) + int(roof_panels[1]) + int(roof_panels[2])
		var on_jig_count: int = clampi(cured_count - installed_total, 0, _casting_panels.size())
		if phase >= 4:
			on_jig_count = 0
		for j in range(_casting_panels.size()):
			_casting_panels[j].visible = (j < on_jig_count)

	# Animated / positioned machinery per phase (all purely functions of continuous sol!)
	_update_machinery(sol, phase, active_idx, wall_heights, roof_panels)


func _sync_static_fleet_visibility(phase: int) -> void:
	if _infra_root == null or not is_instance_valid(_infra_root):
		return
	var static_exc: Node3D = _infra_root.get_node_or_null("Autonomous_Regolith_Excavator") as Node3D
	if static_exc != null:
		static_exc.visible = (phase >= 2)
	var static_gantry: Node3D = _infra_root.get_node_or_null("Stowed_Lavacrete_3D_Gantry") as Node3D
	if static_gantry != null:
		static_gantry.visible = (phase != 2)


func _update_machinery(sol: float, phase: int, active_idx: int, wall_heights: Array, roof_panels: Array) -> void:
	var active_xz: Vector2 = HAB_CENTERS_XZ[active_idx]
	var active_gy: float = _sample_ground(active_xz.x, active_xz.y)

	# 1. Teleop Excavator (CON-EXC-01) — active in Phase 0 & Phase 1
	if _excavator_rig != null:
		_excavator_rig.visible = (phase <= 1)
		if _excavator_rig.visible:
			var cyc: float = fposmod(sol * 3.5, 1.0)
			var ex_xz: Vector2
			if phase == 0:
				ex_xz = BORROW_PILE_XZ + Vector2(cos(cyc * TAU) * 4.2, sin(cyc * TAU) * 2.8)
				_excavator_rig.rotation.y = -cyc * TAU
			else:
				var pit_edge: Vector2 = active_xz + Vector2(-BLOCK2_HALF_W - 2.6, sin(cyc * TAU) * 4.0)
				ex_xz = pit_edge
				_excavator_rig.rotation.y = PI * 0.5 + sin(cyc * TAU) * 0.25
			_excavator_rig.position = Vector3(ex_xz.x, _sample_ground(ex_xz.x, ex_xz.y), ex_xz.y)
			if _excavator_boom != null:
				_excavator_boom.rotation.x = -0.20 + sin(sol * 18.0) * 0.24

	# 2. Microwave Sinterer (CON-SINT-01) — active in Phase 1 traversing active foundation slab
	if _sinterer_rig != null:
		_sinterer_rig.visible = (phase == 1)
		if _sinterer_rig.visible:
			var lane_t: float = fposmod(sol * 4.0, 1.0)
			var sx: float = active_xz.x + lerpf(-BLOCK2_HALF_W + 1.5, BLOCK2_HALF_W - 1.5, absf(lane_t * 2.0 - 1.0))
			var sz: float = active_xz.y + sin(sol * 2.2) * (BLOCK2_HALF_D - 1.5)
			_sinterer_rig.position = Vector3(sx, _sample_ground(sx, sz) + SLAB_THICK, sz)
			_sinterer_rig.rotation.y = 0.0 if lane_t < 0.5 else PI

	# 3. ICON-style 3D Lavacrete Gantry Printer (CON-PRT-01) — active in Phase 2
	if _gantry_rig != null:
		_gantry_rig.visible = (phase == 2)
		if _gantry_rig.visible:
			_gantry_rig.position = Vector3(active_xz.x, active_gy, active_xz.y)
			# Printhead sweeps continuously around the rectangular wall perimeter at current wall_top_y
			var wall_h: float = float(wall_heights[active_idx])
			var perim_t: float = fposmod(sol * 6.0, 1.0) # 6 perimeter passes per sol -> lively at 1x & 60x
			var px: float = 0.0
			var pz: float = 0.0
			var hw: float = BLOCK2_HALF_W - WALL_THICK * 0.5
			var hd: float = BLOCK2_HALF_D - WALL_THICK * 0.5
			if perim_t < 0.34:
				var u: float = perim_t / 0.34
				px = lerpf(-hw, hw, u)
				pz = -hd
			elif perim_t < 0.50:
				var u: float = (perim_t - 0.34) / 0.16
				px = hw
				pz = lerpf(-hd, hd, u)
			elif perim_t < 0.84:
				var u: float = (perim_t - 0.50) / 0.34
				px = lerpf(hw, -hw, u)
				pz = hd
			else:
				var u: float = (perim_t - 0.84) / 0.16
				px = -hw
				pz = lerpf(hd, -hd, u)
			if _gantry_bridge != null:
				_gantry_bridge.position.x = px
			if _gantry_nozzle != null:
				_gantry_nozzle.position = Vector3(0.0, SLAB_THICK + wall_h + 0.25, pz)

	# 4. Autonomous Regolith Refill Hauler (CON-HAUL-01) — loops Borrow Pile <-> Active Gantry Silo
	if _hauler_rig != null:
		_hauler_rig.visible = (phase == 1 or phase == 2)
		if _hauler_rig.visible:
			var silo_xz: Vector2 = active_xz + Vector2(-BLOCK2_HALF_W - 2.4, -BLOCK2_HALF_D - 2.6)
			var wp0: Vector2 = BORROW_PILE_XZ + Vector2(3.0, -1.5)
			var wp1: Vector2 = Vector2((wp0.x + silo_xz.x) * 0.5, 20.6)
			var wp2: Vector2 = silo_xz
			var wp3: Vector2 = Vector2((wp0.x + silo_xz.x) * 0.5, 22.8)
			var loop_pts: Array[Vector2] = [wp0, wp1, wp2, wp3]
			var seg_f: float = fposmod(sol * 5.0, 1.0) * 4.0
			var seg_i: int = int(floor(seg_f)) % 4
			var seg_u: float = seg_f - floor(seg_f)
			var p_a: Vector2 = loop_pts[seg_i]
			var p_b: Vector2 = loop_pts[(seg_i + 1) % 4]
			var cur_xz: Vector2 = p_a.lerp(p_b, seg_u)
			var dir_xz: Vector2 = (p_b - p_a).normalized()
			_hauler_rig.position = Vector3(cur_xz.x, _sample_ground(cur_xz.x, cur_xz.y), cur_xz.y)
			_hauler_rig.rotation.y = atan2(dir_xz.x, dir_xz.y)

	# 5. Compact 0.38 g Truss Jib Crane (CON-ROOF-01) — Phase 3 roof panel hoisting
	if _crane_rig != null:
		_crane_rig.visible = (phase == 3)
		if _crane_rig.visible:
			var installed_on_active: int = int(roof_panels[active_idx])
			var crane_xz: Vector2 = active_xz + Vector2(0.0, -BLOCK2_HALF_D - 3.6)
			_crane_rig.position = Vector3(crane_xz.x, _sample_ground(crane_xz.x, crane_xz.y), crane_xz.y)
			var hoist_cyc: float = fposmod(sol * 2.5, 1.0)
			if _crane_slewing != null:
				_crane_slewing.rotation.y = lerpf(-0.95, 0.55, 0.5 + 0.5 * sin(hoist_cyc * TAU))
			if _crane_payload != null:
				_crane_payload.visible = (installed_on_active < ROOF_PANELS_PER_HAB)
				_crane_payload.position.y = lerpf(4.4, 6.2, 0.5 + 0.5 * cos(hoist_cyc * TAU))


# ---------------------------------------------------------------------------
# TELEMETRY PUSH TO H1 NOC STATUS & COUNTDOWN BOARDS
# ---------------------------------------------------------------------------

func _push_telemetry(st: Dictionary) -> void:
	if st.is_empty():
		return
	var sol: float = float(st["sol"])
	var phase_name: String = str(st["phase_name"])
	var active_hab: String = str(st["active_hab_name"])
	var active_idx: int = int(st["active_hab_idx"])
	var wall_heights: Array = st["hab_wall_heights"]
	var roof_panels: Array = st["hab_roof_panels"]
	var print_status: String = str(st["print_status"])
	var binder_kg: float = float(st["binder_remaining_kg"])
	var sols_left: float = float(st["sols_to_ship5"])

	last_noc_text = (
		"WAVE 2 CONSTRUCTION TELEMETRY (BLOCK 2: H4-H6)\n"
		+ "SOL %.1f  |  %s\n" % [sol, phase_name]
		+ "ACTIVE: %s  |  WALL HEIGHT: %.2f m / %.2f m\n" % [active_hab, float(wall_heights[active_idx]), WALL_MAX_H]
		+ "STATUS: %s\n" % print_status
		+ "ROOF PANELS: H4 %d/12 · H5 %d/12 · H6 %d/12  |  BINDER: %d kg" % [
			int(roof_panels[0]), int(roof_panels[1]), int(roof_panels[2]), int(round(binder_kg))
		]
	)

	last_countdown_text = (
		"SHIP 5 (WAVE 2 RESUPPLY — SOL 864)\n"
		+ "T-MINUS %.1f SOLS\n" % sols_left
		+ "BLOCK 2: %s" % phase_name
	)

	if not is_inside_tree():
		return
	for node in get_tree().get_nodes_in_group("h1_noc_status_board"):
		if node is Label3D:
			(node as Label3D).text = last_noc_text
		elif node.has_method("set_status_text"):
			node.call("set_status_text", last_noc_text)
	for node in get_tree().get_nodes_in_group("h1_countdown_board"):
		if node is Label3D:
			(node as Label3D).text = last_countdown_text
		elif node.has_method("set_countdown_text"):
			node.call("set_countdown_text", last_countdown_text)


# ---------------------------------------------------------------------------
# GEOMETRY BUILDERS (CLEAN, GROUNDED, LEAN DRAW CALLS)
# ---------------------------------------------------------------------------

func _build_site_geometry() -> void:
	name = "Wave2ConstructionSite"

	# 1. Survey stakes & flags around H4, H5, H6 (Phase 0-1)
	_survey_root = Node3D.new()
	_survey_root.name = "SurveyStakes"
	add_child(_survey_root)
	for c_xz in HAB_CENTERS_XZ:
		for sx in [-BLOCK2_HALF_W - 0.6, BLOCK2_HALF_W + 0.6]:
			for sz in [-BLOCK2_HALF_D - 0.6, BLOCK2_HALF_D + 0.6]:
				var wx: float = c_xz.x + sx
				var wz: float = c_xz.y + sz
				var gy: float = _sample_ground(wx, wz)
				_add_box(_survey_root, Vector3(0.05, 0.90, 0.05), Vector3(wx, gy + 0.42, wz), _mats["steel_slate"], false)
				_add_box(_survey_root, Vector3(0.28, 0.16, 0.02), Vector3(wx + 0.14, gy + 0.78, wz), _mats["amber_paint"], false)

	# 2. West Regolith Borrow Mound (-48.0, +22.5)
	_borrow_mound = Node3D.new()
	_borrow_mound.name = "WestBorrowMound"
	var bgy: float = _sample_ground(BORROW_PILE_XZ.x, BORROW_PILE_XZ.y)
	_borrow_mound.position = Vector3(BORROW_PILE_XZ.x, bgy, BORROW_PILE_XZ.y)
	add_child(_borrow_mound)
	var mound_cyl := CylinderMesh.new()
	mound_cyl.top_radius = 1.6
	mound_cyl.bottom_radius = 4.8
	mound_cyl.height = 1.85
	mound_cyl.radial_segments = 14
	var mound_mi := MeshInstance3D.new()
	mound_mi.mesh = mound_cyl
	mound_mi.position = Vector3(0.0, 0.85, 0.0)
	mound_mi.material_override = _mats["regolith"]
	_borrow_mound.add_child(mound_mi)

	# 3. Inter-hab Brick Tunnel Trenches (H4-H5 at x=-15, H5-H6 at x=+15)
	_tunnel_trenches.clear()
	for tx in [-15.0, 15.0]:
		var tr := Node3D.new()
		tr.name = "TunnelTrench_%d" % int(tx)
		var tgy: float = _sample_ground(tx, BLOCK2_CENTER_Z)
		tr.position = Vector3(tx, tgy, BLOCK2_CENTER_Z)
		add_child(tr)
		_add_box(tr, Vector3(7.4, 0.10, 2.8), Vector3(0.0, 0.02, 0.0), _mats["sintered_basalt"], false)
		_add_box(tr, Vector3(7.4, 0.28, 0.35), Vector3(0.0, 0.14, -1.45), _mats["regolith"], false)
		_add_box(tr, Vector3(7.4, 0.28, 0.35), Vector3(0.0, 0.14, 1.45), _mats["regolith"], false)
		_tunnel_trenches.append(tr)

	# 4. Block 2 Hab Sites: H4 (-30, +30), H5 (0, +30), H6 (+30, +30)
	_hab_nodes.clear()
	for i in range(3):
		_hab_nodes.append(_build_hab_site(i, HAB_NAMES[i], HAB_CENTERS_XZ[i]))

	# 5. West Roof Casting & Curing Apron (-52.0, +30.0)
	_build_casting_apron()

	# 6. Phase 4 HVDC + Glycol Tie-in Conduits (Block 1 -> Block 2)
	_build_phase4_conduits()

	# 7. Active Construction Fleet Rigs
	_build_excavator_rig()
	_build_sinterer_rig()
	_build_gantry_rig()
	_build_hauler_rig()
	_build_crane_rig()


func _build_hab_site(idx: int, hab_name: String, center_xz: Vector2) -> Dictionary:
	var h_root := Node3D.new()
	h_root.name = "Wave2_%s" % hab_name
	var gy: float = _sample_ground(center_xz.x, center_xz.y)
	h_root.position = Vector3(center_xz.x, gy, center_xz.y)
	add_child(h_root)

	# Excavated basement pit collar & graded apron (Phase 1+)
	var pit := Node3D.new()
	pit.name = "ExcavationPit"
	h_root.add_child(pit)
	_add_box(pit, Vector3(BLOCK2_HALF_W * 2.0 + 1.8, 0.10, BLOCK2_HALF_D * 2.0 + 1.8), Vector3(0.0, 0.02, 0.0), _mats["regolith"], false)
	# Low perimeter soil spoil rim
	_add_box(pit, Vector3(BLOCK2_HALF_W * 2.0 + 2.2, 0.26, 0.45), Vector3(0.0, 0.12, -BLOCK2_HALF_D - 1.1), _mats["regolith"], false)
	_add_box(pit, Vector3(BLOCK2_HALF_W * 2.0 + 2.2, 0.26, 0.45), Vector3(0.0, 0.12, BLOCK2_HALF_D + 1.1), _mats["regolith"], false)

	# Sintered dark-basalt foundation slab (Phase 1+, scales X with progress)
	var slab := Node3D.new()
	slab.name = "SinteredSlab"
	h_root.add_child(slab)
	_add_box(slab, Vector3(BLOCK2_HALF_W * 2.0 + 0.6, SLAB_THICK, BLOCK2_HALF_D * 2.0 + 0.6), Vector3(0.0, SLAB_THICK * 0.5, 0.0), _mats["sintered_basalt"], false)

	# Pre-placed Titanium +Z Airlock Bulkhead & Steel Interior Door Bucks (Phase 2 start!)
	var fixtures := Node3D.new()
	fixtures.name = "PrePlacedAirlockAndBucks"
	h_root.add_child(fixtures)
	# +Z Airlock vestibule & titanium pressure bulkhead on North face
	var al_z: float = BLOCK2_HALF_D + 1.25
	_add_box(fixtures, Vector3(3.40, 2.75, 2.55), Vector3(0.0, SLAB_THICK + 1.375, al_z), _mats["titanium"], true)
	_add_box(fixtures, Vector3(1.15, 2.05, 0.12), Vector3(0.0, SLAB_THICK + 1.08, al_z + 1.28), _mats["steel_slate"], false)
	_add_box(fixtures, Vector3(0.45, 0.35, 0.08), Vector3(0.0, SLAB_THICK + 1.55, al_z + 1.32), _mats["visor_dark"], false)
	# Airlock outer flange frame embedded in the North wall plane
	_add_box(fixtures, Vector3(3.90, 2.95, 0.78), Vector3(0.0, SLAB_THICK + 1.475, BLOCK2_HALF_D - WALL_THICK * 0.5), _mats["titanium"], false)
	# Interior steel door bucks (East/West berth & central partition frames standing on slab)
	for bx in [-4.5, 4.5]:
		_add_box(fixtures, Vector3(0.14, 2.25, 1.40), Vector3(bx, SLAB_THICK + 1.125, -1.8), _mats["steel_slate"], false)
		_add_box(fixtures, Vector3(0.14, 2.25, 1.40), Vector3(bx, SLAB_THICK + 1.125, 1.8), _mats["steel_slate"], false)

	# 30 mm ribbed Lavacrete outer perimeter walls (scale Y continuously 0 -> 1 = 0 -> 3.40 m)
	var walls := Node3D.new()
	walls.name = "LavacreteWalls"
	walls.position = Vector3(0.0, SLAB_THICK, 0.0)
	h_root.add_child(walls)
	var w_full: float = BLOCK2_HALF_W * 2.0
	var d_full: float = BLOCK2_HALF_D * 2.0
	# South unbroken wall (faces Block 1 North Street at z = +24.60 m!)
	_add_box(walls, Vector3(w_full, WALL_MAX_H, WALL_THICK), Vector3(0.0, WALL_MAX_H * 0.5, -BLOCK2_HALF_D + WALL_THICK * 0.5), _mats["lavacrete_ribbed"], true)
	# North wall split left/right around the embedded +Z titanium airlock bulkhead!
	var side_span: float = BLOCK2_HALF_W - 1.90
	_add_box(walls, Vector3(side_span, WALL_MAX_H, WALL_THICK), Vector3(-BLOCK2_HALF_W + side_span * 0.5, WALL_MAX_H * 0.5, BLOCK2_HALF_D - WALL_THICK * 0.5), _mats["lavacrete_ribbed"], true)
	_add_box(walls, Vector3(side_span, WALL_MAX_H, WALL_THICK), Vector3(BLOCK2_HALF_W - side_span * 0.5, WALL_MAX_H * 0.5, BLOCK2_HALF_D - WALL_THICK * 0.5), _mats["lavacrete_ribbed"], true)
	# West & East gable walls
	_add_box(walls, Vector3(WALL_THICK, WALL_MAX_H, d_full - WALL_THICK * 2.0), Vector3(-BLOCK2_HALF_W + WALL_THICK * 0.5, WALL_MAX_H * 0.5, 0.0), _mats["lavacrete_ribbed"], true)
	_add_box(walls, Vector3(WALL_THICK, WALL_MAX_H, d_full - WALL_THICK * 2.0), Vector3(BLOCK2_HALF_W - WALL_THICK * 0.5, WALL_MAX_H * 0.5, 0.0), _mats["lavacrete_ribbed"], true)

	# Solid collider for hab walls (enabled once wall height >= 0.5 m)
	var wall_body := StaticBody3D.new()
	wall_body.name = "WallColliderBody"
	h_root.add_child(wall_body)
	var wall_col := CollisionShape3D.new()
	var wall_shape := BoxShape3D.new()
	wall_shape.size = Vector3(w_full, WALL_MAX_H, d_full)
	wall_col.shape = wall_shape
	wall_col.position = Vector3(0.0, SLAB_THICK + WALL_MAX_H * 0.5, 0.0)
	wall_body.add_child(wall_col)

	# 12 Pre-fabbed Vaulted Lavacrete Roof Panels + EPDM Gasket Strips (Phase 3)
	var roof_root := Node3D.new()
	roof_root.name = "PrefabRoofPanels"
	h_root.add_child(roof_root)
	var panel_nodes: Array = []
	var panel_w: float = (w_full - 0.4) / float(ROOF_PANELS_PER_HAB)
	for p_i in range(ROOF_PANELS_PER_HAB):
		var p_node := Node3D.new()
		p_node.name = "RoofPanel_%02d" % (p_i + 1)
		var px: float = -BLOCK2_HALF_W + 0.2 + (float(p_i) + 0.5) * panel_w
		p_node.position = Vector3(px, SLAB_THICK + WALL_MAX_H, 0.0)
		roof_root.add_child(p_node)
		# Dark EPDM gasket strip
		_add_box(p_node, Vector3(panel_w - 0.04, 0.06, d_full + 0.1), Vector3(0.0, 0.03, 0.0), _mats["epdm_black"], false)
		# Lower haunch + vaulted crown of precast lavacrete shell
		_add_box(p_node, Vector3(panel_w - 0.06, 0.34, d_full + 0.2), Vector3(0.0, 0.23, 0.0), _mats["lavacrete_precast"], true)
		_add_box(p_node, Vector3(panel_w - 0.08, 0.42, d_full * 0.62), Vector3(0.0, 0.58, 0.0), _mats["lavacrete_precast"], false)
		# Steel lifting lugs on crown
		_add_box(p_node, Vector3(0.14, 0.16, 0.28), Vector3(0.0, 0.84, -2.2), _mats["steel_slate"], false)
		_add_box(p_node, Vector3(0.14, 0.16, 0.28), Vector3(0.0, 0.84, 2.2), _mats["steel_slate"], false)
		panel_nodes.append(p_node)

	# Pressure-test gauge markers (Phase 3 end)
	var seal_markers := Node3D.new()
	seal_markers.name = "PressureTestMarkers"
	h_root.add_child(seal_markers)
	_add_box(seal_markers, Vector3(0.45, 0.55, 0.25), Vector3(2.4, SLAB_THICK + 1.2, BLOCK2_HALF_D + 1.4), _mats["amber_paint"], false)
	_add_box(seal_markers, Vector3(0.18, 0.18, 0.18), Vector3(2.4, SLAB_THICK + 1.65, BLOCK2_HALF_D + 1.4), _mats["beacon_amber"], false)

	# Phase 4 glowing green pressurized standby beacon on +Z airlock roof
	var standby_beacon := Node3D.new()
	standby_beacon.name = "StandbyGreenBeacon"
	h_root.add_child(standby_beacon)
	_add_box(standby_beacon, Vector3(0.12, 0.55, 0.12), Vector3(1.25, SLAB_THICK + 3.0, al_z + 0.6), _mats["steel_slate"], false)
	_add_box(standby_beacon, Vector3(0.24, 0.24, 0.24), Vector3(1.25, SLAB_THICK + 3.35, al_z + 0.6), _mats["beacon_green"], false)

	# Crisp hab ID placard on South wall facing Block 1
	var id_lbl := Label3D.new()
	id_lbl.text = "%s (WAVE 2)" % hab_name
	id_lbl.font_size = 42
	id_lbl.pixel_size = 0.012
	id_lbl.outline_size = 8
	id_lbl.modulate = Color(0.95, 0.82, 0.45)
	id_lbl.position = Vector3(0.0, SLAB_THICK + 2.35, -BLOCK2_HALF_D - 0.08)
	id_lbl.rotation.y = PI
	fixtures.add_child(id_lbl)

	return {
		"idx": idx,
		"name": hab_name,
		"root": h_root,
		"pit": pit,
		"slab": slab,
		"fixtures": fixtures,
		"walls": walls,
		"wall_collider": wall_col,
		"roof_panels": panel_nodes,
		"seal_markers": seal_markers,
		"standby_beacon": standby_beacon,
	}


func _build_casting_apron() -> void:
	_casting_jig_root = Node3D.new()
	_casting_jig_root.name = "WestRoofCastingApron"
	var gy: float = _sample_ground(CASTING_APRON_XZ.x, CASTING_APRON_XZ.y)
	_casting_jig_root.position = Vector3(CASTING_APRON_XZ.x, gy, CASTING_APRON_XZ.y)
	add_child(_casting_jig_root)

	# Sintered casting pad (12 x 14 m) + steel curing table formwork
	_add_box(_casting_jig_root, Vector3(12.0, 0.14, 14.0), Vector3(0.0, 0.07, 0.0), _mats["sintered_basalt"], false)
	_add_box(_casting_jig_root, Vector3(9.6, 0.36, 11.4), Vector3(0.0, 0.30, 0.0), _mats["steel_slate"], false)
	# Corner curing-tent stanchions
	for sx in [-5.2, 5.2]:
		for sz in [-6.0, 6.0]:
			_add_box(_casting_jig_root, Vector3(0.18, 2.8, 0.18), Vector3(sx, 1.4, sz), _mats["amber_paint"], false)

	# Up to 6 stacked/racked cured vaulted roof panel modules visible on the jig
	_casting_panels.clear()
	for i in range(6):
		var cp := Node3D.new()
		cp.name = "CuringRoofPanel_%d" % (i + 1)
		var col: int = i % 3
		var tier: int = i / 3
		cp.position = Vector3(-3.0 + float(col) * 3.0, 0.62 + float(tier) * 0.72, 0.0)
		_casting_jig_root.add_child(cp)
		_add_box(cp, Vector3(1.85, 0.30, 10.6), Vector3(0.0, 0.15, 0.0), _mats["lavacrete_precast"], false)
		_add_box(cp, Vector3(1.55, 0.28, 6.8), Vector3(0.0, 0.42, 0.0), _mats["lavacrete_precast"], false)
		_casting_panels.append(cp)


func _build_phase4_conduits() -> void:
	_conduits_root = Node3D.new()
	_conduits_root.name = "Phase4_HVDC_Glycol_Conduits"
	add_child(_conduits_root)

	# Armored, concrete-capped Buried North-Street Utilidor Trench (x = -42.0, z = +5.8 .. +24.6)
	# Flush vehicle-driveable cover plates (+0.05 m proud w/ beveled curbs) so SEV-1/CON-EXC-01/CON-HAUL-01
	# roll smoothly across carrying 500V DC HVDC, glycol S/R, heat-traced potable, greywater & fiber!
	var trench_x: float = -42.0
	var z_start: float = 5.8
	var z_end: float = 24.6
	var seg_count: int = 8
	var seg_len: float = (z_end - z_start) / float(seg_count)
	for si in range(seg_count):
		var cz: float = z_start + (float(si) + 0.5) * seg_len
		var gy: float = _sample_ground(trench_x, cz)
		# Flush sintered-basalt / precast concrete driveable trench cover slab (1.60 m wide)
		_add_box(_conduits_root, Vector3(1.60, 0.14, seg_len - 0.06), Vector3(trench_x, gy - 0.02, cz), _mats["sintered_basalt"], false)
		# Ribbed armored steel expansion plate joint & flush safety side strips
		_add_box(_conduits_root, Vector3(1.48, 0.04, 0.14), Vector3(trench_x, gy + 0.04, cz - seg_len * 0.48), _mats["steel_slate"], false)
		_add_box(_conduits_root, Vector3(0.08, 0.04, seg_len - 0.12), Vector3(trench_x - 0.78, gy + 0.04, cz), _mats["amber_paint"], false)
		_add_box(_conduits_root, Vector3(0.08, 0.04, seg_len - 0.12), Vector3(trench_x + 0.78, gy + 0.04, cz), _mats["amber_paint"], false)

	# Above-ground Bulkhead Manifold Risers & Inspection Vaults at BOTH H1 (+5.8) and H4 (+24.6)
	for rz: float in [z_start, z_end]:
		var rgy: float = _sample_ground(trench_x, rz)
		# Armored valve/gland bulkhead vault
		_add_box(_conduits_root, Vector3(1.52, 1.05, 0.92), Vector3(trench_x, rgy + 0.52, rz), _mats["steel_slate"], true)
		_add_box(_conduits_root, Vector3(1.58, 0.10, 0.98), Vector3(trench_x, rgy + 1.08, rz), _mats["titanium"], false)
		# 5 visible color-coded utility risers emerging from buried trench into manifold chest:
		# 1. 500V DC HVDC (amber/copper)  2. Glycol Supply (blue)  3. Glycol Return (terracotta)
		# 4. Heat-Traced Potable (white/silver) + Greywater (slate)  5. Fiber SCADA/DTN (yellow)
		_add_box(_conduits_root, Vector3(0.14, 0.95, 0.14), Vector3(trench_x - 0.52, rgy + 0.48, rz + (0.55 if rz < 15.0 else -0.55)), _mats["amber_paint"], false)
		_add_box(_conduits_root, Vector3(0.11, 0.95, 0.11), Vector3(trench_x - 0.26, rgy + 0.48, rz + (0.55 if rz < 15.0 else -0.55)), _mats["glycol_supply"], false)
		_add_box(_conduits_root, Vector3(0.11, 0.95, 0.11), Vector3(trench_x + 0.00, rgy + 0.48, rz + (0.55 if rz < 15.0 else -0.55)), _mats["glycol_return"], false)
		_add_box(_conduits_root, Vector3(0.11, 0.95, 0.11), Vector3(trench_x + 0.26, rgy + 0.48, rz + (0.55 if rz < 15.0 else -0.55)), _mats["white_z93"], false)
		_add_box(_conduits_root, Vector3(0.08, 0.95, 0.08), Vector3(trench_x + 0.50, rgy + 0.48, rz + (0.55 if rz < 15.0 else -0.55)), _mats["fiber_yellow"], false)
		# Horizontal penetration stub eastward into H1/H4 West end wall (x = -41.3)
		_add_box(_conduits_root, Vector3(0.95, 0.52, 0.56), Vector3(trench_x + 0.65, rgy + 0.72, rz), _mats["titanium"], false)

	# Block 2 South-Curb Armored Utilidor Distribution Chase along H4 -> H5 -> H6 (z = +23.85 m, clear of CON-HAUL-01!)
	var y_bus: float = _sample_ground(0.0, 23.85)
	_add_box(_conduits_root, Vector3(72.0, 0.18, 0.68), Vector3(-6.0, y_bus + 0.09, 23.85), _mats["sintered_basalt"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.10, 0.12), Vector3(-6.0, y_bus + 0.20, 23.62), _mats["amber_paint"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.09, 0.09), Vector3(-6.0, y_bus + 0.20, 23.76), _mats["glycol_supply"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.09, 0.09), Vector3(-6.0, y_bus + 0.20, 23.90), _mats["glycol_return"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.09, 0.09), Vector3(-6.0, y_bus + 0.20, 24.04), _mats["white_z93"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.06, 0.06), Vector3(-6.0, y_bus + 0.20, 24.15), _mats["fiber_yellow"], false)


func _build_excavator_rig() -> void:
	_excavator_rig = Node3D.new()
	_excavator_rig.name = "CON_EXC_01_ActiveExcavator"
	add_child(_excavator_rig)
	# Twin tracks + chassis + rotating regolith bucket drum
	_add_box(_excavator_rig, Vector3(0.55, 0.65, 3.6), Vector3(-1.05, 0.33, 0.0), _mats["epdm_black"], false)
	_add_box(_excavator_rig, Vector3(0.55, 0.65, 3.6), Vector3(1.05, 0.33, 0.0), _mats["epdm_black"], false)
	_add_box(_excavator_rig, Vector3(1.9, 0.85, 2.8), Vector3(0.0, 0.95, -0.2), _mats["amber_paint"], true)
	_add_box(_excavator_rig, Vector3(1.4, 0.65, 1.3), Vector3(0.0, 1.55, -0.8), _mats["steel_slate"], false)
	_add_box(_excavator_rig, Vector3(0.18, 0.22, 0.18), Vector3(0.0, 2.02, -0.8), _mats["beacon_amber"], false)

	_excavator_boom = Node3D.new()
	_excavator_boom.position = Vector3(0.0, 1.05, 1.0)
	_excavator_rig.add_child(_excavator_boom)
	_add_box(_excavator_boom, Vector3(0.16, 0.20, 1.8), Vector3(-0.78, 0.0, 0.85), _mats["steel_slate"], false)
	_add_box(_excavator_boom, Vector3(0.16, 0.20, 1.8), Vector3(0.78, 0.0, 0.85), _mats["steel_slate"], false)
	var drum := CylinderMesh.new()
	drum.top_radius = 0.44
	drum.bottom_radius = 0.44
	drum.height = 1.95
	var drum_mi := MeshInstance3D.new()
	drum_mi.mesh = drum
	drum_mi.rotation.z = PI * 0.5
	drum_mi.position = Vector3(0.0, -0.15, 1.75)
	drum_mi.material_override = _mats["titanium"]
	_excavator_boom.add_child(drum_mi)


func _build_sinterer_rig() -> void:
	_sinterer_rig = Node3D.new()
	_sinterer_rig.name = "CON_SINT_01_MicrowaveSinterer"
	add_child(_sinterer_rig)
	_add_box(_sinterer_rig, Vector3(2.2, 0.45, 2.6), Vector3(0.0, 0.55, 0.0), _mats["steel_slate"], true)
	_add_box(_sinterer_rig, Vector3(1.9, 0.22, 2.1), Vector3(0.0, 0.18, 0.0), _mats["beacon_amber"], false)
	_add_box(_sinterer_rig, Vector3(1.5, 0.72, 1.4), Vector3(0.0, 1.12, -0.2), _mats["white_z93"], false)
	for sx in [-1.15, 1.15]:
		for sz in [-0.95, 0.95]:
			_add_box(_sinterer_rig, Vector3(0.28, 0.52, 0.52), Vector3(sx, 0.26, sz), _mats["epdm_black"], false)


func _build_gantry_rig() -> void:
	_gantry_rig = Node3D.new()
	_gantry_rig.name = "CON_PRT_01_LavacreteGantry"
	add_child(_gantry_rig)

	var rail_span_x: float = BLOCK2_HALF_W * 2.0 + 4.8
	var rail_z_s: float = -BLOCK2_HALF_D - 2.3
	var rail_z_n: float = BLOCK2_HALF_D + 3.4
	# Parallel steel gantry rails (North & South of active hab)
	_add_box(_gantry_rig, Vector3(rail_span_x, 0.24, 0.34), Vector3(0.0, 0.12, rail_z_s), _mats["steel_slate"], false)
	_add_box(_gantry_rig, Vector3(rail_span_x, 0.24, 0.34), Vector3(0.0, 0.12, rail_z_n), _mats["steel_slate"], false)

	# West-side vertical Lavacrete Mixer Silo & Pump Skid
	var silo_x: float = -BLOCK2_HALF_W - 2.4
	var silo_z: float = -BLOCK2_HALF_D - 0.6
	var silo_m := CylinderMesh.new()
	silo_m.top_radius = 1.05
	silo_m.bottom_radius = 1.05
	silo_m.height = 4.6
	var silo_mi := MeshInstance3D.new()
	silo_mi.mesh = silo_m
	silo_mi.position = Vector3(silo_x, 2.3, silo_z)
	silo_mi.material_override = _mats["white_z93"]
	_gantry_rig.add_child(silo_mi)
	_add_box(_gantry_rig, Vector3(2.4, 0.45, 2.4), Vector3(silo_x, 0.22, silo_z), _mats["amber_paint"], false)

	# Moving Portal Bridge straddling the active hab along X rails
	_gantry_bridge = Node3D.new()
	_gantry_bridge.name = "GantryBridge"
	_gantry_rig.add_child(_gantry_bridge)
	var bridge_d: float = rail_z_n - rail_z_s
	var bridge_mid_z: float = (rail_z_n + rail_z_s) * 0.5
	var portal_h: float = 5.4
	# Twin A-frame leg towers on South & North rails
	_add_box(_gantry_bridge, Vector3(0.65, portal_h, 0.65), Vector3(0.0, portal_h * 0.5, rail_z_s), _mats["amber_paint"], true)
	_add_box(_gantry_bridge, Vector3(0.65, portal_h, 0.65), Vector3(0.0, portal_h * 0.5, rail_z_n), _mats["amber_paint"], true)
	# Overhead horizontal truss spanning N-S across the entire hab
	_add_box(_gantry_bridge, Vector3(0.85, 0.72, bridge_d + 0.8), Vector3(0.0, portal_h, bridge_mid_z), _mats["amber_paint"], true)
	_add_box(_gantry_bridge, Vector3(0.24, 0.24, 0.24), Vector3(0.0, portal_h + 0.52, rail_z_s), _mats["beacon_amber"], false)

	# Telescoping Printhead Nozzle Sled moving along Z & dropping down to active wall course
	_gantry_nozzle = Node3D.new()
	_gantry_nozzle.name = "PrintheadNozzle"
	_gantry_bridge.add_child(_gantry_nozzle)
	_add_box(_gantry_nozzle, Vector3(0.42, 4.8, 0.42), Vector3(0.0, 2.4, 0.0), _mats["titanium"], false)
	_add_box(_gantry_nozzle, Vector3(0.65, 0.50, 0.65), Vector3(0.0, 0.28, 0.0), _mats["steel_slate"], false)
	_add_box(_gantry_nozzle, Vector3(0.26, 0.22, 0.26), Vector3(0.0, -0.05, 0.0), _mats["beacon_amber"], false)


func _build_hauler_rig() -> void:
	_hauler_rig = Node3D.new()
	_hauler_rig.name = "CON_HAUL_01_RegolithHauler"
	add_child(_hauler_rig)
	_add_box(_hauler_rig, Vector3(1.85, 0.55, 3.2), Vector3(0.0, 0.68, 0.0), _mats["steel_slate"], true)
	# Regolith dump hopper filled with basalt grit
	_add_box(_hauler_rig, Vector3(1.75, 0.78, 2.1), Vector3(0.0, 1.28, -0.35), _mats["amber_paint"], true)
	_add_box(_hauler_rig, Vector3(1.55, 0.30, 1.85), Vector3(0.0, 1.66, -0.35), _mats["regolith"], false)
	_add_box(_hauler_rig, Vector3(1.1, 0.52, 0.65), Vector3(0.0, 1.22, 1.15), _mats["white_z93"], false)
	_add_box(_hauler_rig, Vector3(0.16, 0.18, 0.16), Vector3(0.0, 1.60, 1.15), _mats["beacon_amber"], false)
	for sx in [-1.0, 1.0]:
		for sz in [-1.05, 0.0, 1.05]:
			_add_box(_hauler_rig, Vector3(0.32, 0.68, 0.68), Vector3(sx, 0.34, sz), _mats["epdm_black"], false)


func _build_crane_rig() -> void:
	_crane_rig = Node3D.new()
	_crane_rig.name = "CON_ROOF_01_TrussJibCrane"
	add_child(_crane_rig)
	# Outrigger base & counterweight
	_add_box(_crane_rig, Vector3(3.4, 0.45, 3.4), Vector3(0.0, 0.225, 0.0), _mats["steel_slate"], true)
	_add_box(_crane_rig, Vector3(0.75, 7.6, 0.75), Vector3(0.0, 4.0, 0.0), _mats["amber_paint"], true)

	_crane_slewing = Node3D.new()
	_crane_slewing.position = Vector3(0.0, 7.8, 0.0)
	_crane_rig.add_child(_crane_slewing)
	# Slewing lattice jib reaching out over hab roof
	_add_box(_crane_slewing, Vector3(0.55, 0.62, 13.5), Vector3(0.0, 0.2, 4.2), _mats["amber_paint"], true)
	_add_box(_crane_slewing, Vector3(1.2, 0.9, 1.8), Vector3(0.0, 0.1, -2.8), _mats["steel_slate"], false)

	_crane_payload = Node3D.new()
	_crane_payload.position = Vector3(0.0, 5.2, 8.2)
	_crane_slewing.add_child(_crane_payload)
	# Twin steel hoist cables & suspended precast vaulted roof panel
	_add_box(_crane_payload, Vector3(0.05, 2.6, 0.05), Vector3(0.0, 1.3, -2.2), _mats["titanium"], false)
	_add_box(_crane_payload, Vector3(0.05, 2.6, 0.05), Vector3(0.0, 1.3, 2.2), _mats["titanium"], false)
	_add_box(_crane_payload, Vector3(1.80, 0.34, 10.6), Vector3(0.0, -0.2, 0.0), _mats["lavacrete_precast"], false)


# ---------------------------------------------------------------------------
# MATERIALS & HELPERS
# ---------------------------------------------------------------------------

func _add_box(parent: Node3D, sz: Vector3, pos: Vector3, mat: Material, cast_shadow: bool) -> MeshInstance3D:
	var bm := BoxMesh.new()
	bm.size = sz
	var mi := MeshInstance3D.new()
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


func _create_materials() -> Dictionary:
	var out: Dictionary = {}

	# 30 mm horizontal ribbed lavacrete texture (procedural striped albedo + bump)
	var rib_img := Image.create(64, 256, false, Image.FORMAT_RGBA8)
	for y in range(256):
		var stripe: float = 0.5 + 0.5 * sin((float(y) / 256.0) * 113.0 * TAU)
		var v: float = lerpf(0.32, 0.44, stripe)
		var col := Color(v * 1.18, v * 0.86, v * 0.68, 1.0)
		for x in range(64):
			rib_img.set_pixel(x, y, col)
	var rib_tex := ImageTexture.create_from_image(rib_img)
	var lav_rib := StandardMaterial3D.new()
	lav_rib.albedo_texture = rib_tex
	lav_rib.roughness = 0.90
	lav_rib.metallic = 0.04
	out["lavacrete_ribbed"] = lav_rib

	var lav_pre := StandardMaterial3D.new()
	lav_pre.albedo_color = Color(0.46, 0.34, 0.27)
	lav_pre.roughness = 0.88
	out["lavacrete_precast"] = lav_pre

	var sintered := StandardMaterial3D.new()
	sintered.albedo_color = Color(0.20, 0.19, 0.19)
	sintered.roughness = 0.72
	sintered.metallic = 0.12
	out["sintered_basalt"] = sintered

	var regolith := StandardMaterial3D.new()
	regolith.albedo_color = Color(0.50, 0.30, 0.20)
	regolith.roughness = 0.96
	out["regolith"] = regolith

	var titanium := StandardMaterial3D.new()
	titanium.albedo_color = Color(0.68, 0.70, 0.73)
	titanium.metallic = 0.78
	titanium.roughness = 0.34
	out["titanium"] = titanium

	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color(0.26, 0.29, 0.33)
	steel.metallic = 0.65
	steel.roughness = 0.46
	out["steel_slate"] = steel

	var amber := StandardMaterial3D.new()
	amber.albedo_color = Color(0.84, 0.56, 0.12)
	amber.roughness = 0.48
	amber.metallic = 0.18
	out["amber_paint"] = amber

	var white_z93 := StandardMaterial3D.new()
	white_z93.albedo_color = Color(0.88, 0.89, 0.90)
	white_z93.roughness = 0.62
	out["white_z93"] = white_z93

	var epdm := StandardMaterial3D.new()
	epdm.albedo_color = Color(0.11, 0.11, 0.12)
	epdm.roughness = 0.82
	out["epdm_black"] = epdm

	var visor := StandardMaterial3D.new()
	visor.albedo_color = Color(0.10, 0.12, 0.16)
	visor.metallic = 0.72
	visor.roughness = 0.18
	out["visor_dark"] = visor

	var b_amber := StandardMaterial3D.new()
	b_amber.albedo_color = Color(1.0, 0.66, 0.14)
	b_amber.emission_enabled = true
	b_amber.emission = Color(1.0, 0.58, 0.08)
	b_amber.emission_energy_multiplier = 2.6
	out["beacon_amber"] = b_amber

	var b_green := StandardMaterial3D.new()
	b_green.albedo_color = Color(0.20, 0.94, 0.42)
	b_green.emission_enabled = true
	b_green.emission = Color(0.18, 0.92, 0.38)
	b_green.emission_energy_multiplier = 2.4
	out["beacon_green"] = b_green

	var g_sup := StandardMaterial3D.new()
	g_sup.albedo_color = Color(0.20, 0.45, 0.62)
	g_sup.roughness = 0.48
	out["glycol_supply"] = g_sup

	var g_ret := StandardMaterial3D.new()
	g_ret.albedo_color = Color(0.70, 0.34, 0.20)
	g_ret.roughness = 0.48
	out["glycol_return"] = g_ret

	var f_yel := StandardMaterial3D.new()
	f_yel.albedo_color = Color(0.88, 0.74, 0.14)
	f_yel.roughness = 0.44
	out["fiber_yellow"] = f_yel

	return out
