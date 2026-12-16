class_name Hab1CrewRoutines
extends Node3D
## Stage 3 Rough — Full 11-Crew Multi-Hab Daily Life Routines (H1 + H2 + H3 + Brick Tunnels)
## & Occupancy-Aware Virtual/Rendered Room Lighting Feed (Item 1 + Item 1a).
##
## Preserves 100% backward compatibility with class_name Hab1CrewRoutines, node name
## "Hab1CrewRoutines", group "hab1_crew_routines", H1 waypoint IDs, and test_hab1_construction_and_routines.gd.
##
## Roster (11 Non-Player Crewmembers — Player's H2 B-03+B-04 Executive Agronomy Suite & H2 Berth 4 strictly reserved!):
##   H1 (x = -30): Nadya Koroleva (B-03+B-04 + NOC), Cal MacLeod (NOC + B-02), Mateo Delgado (B-02), Dr. Samira Al-Mansoor (MED M-01)
##   H2 (x =   0): Dr. Keiko Takahashi (B-01), Dr. Tessa Lindholm (B-02), Dr. Kwame Mensah (N-01 Petrology)
##   H3 (x = +30): Dr. Elena Reyes (N-01 Human Factors), Dr. Lukas Weber (B-01 Geophysics), Owen "Ollie" Halvorsen (B-02 Suits/Robotics), Lin Mei-Hua "Mei" (B-03+B-04 Ceramics Hall)

const WALK_SPEED_REAL_MPS: float = 1.25
const SNAP_JUMP_THRESHOLD_MIN: float = 45.0
const LIVING_FLOOR_Y: float = 0.19
const BASEMENT_FLOOR_Y: float = -2.68
const SOL_LENGTH_FALLBACK: float = 1477.0

const CREW_DEFS: Array[Dictionary] = [
	# --- HAB 1 (x = -30.0 m) — Meridian Site Services (Wave 1) ---
	{
		"id": "nadya",
		"name": "Nadya",
		"full_name": "Nadya Koroleva",
		"hab": "H1",
		"color": Color(0.84, 0.36, 0.14), # Burnt-Orange
		"accent": Color(0.32, 0.14, 0.06),
		"wake_base_min": 325.0, # 05:25
		"bed_base_min": 1315.0, # 21:55
		"berth_wp": "berth_nadya",
		"galley_wp": "galley_seat_0",
		"shift1_wp": "bsmt_noc_2",
		"shift1_lbl": "NOC Rig 2 (Ops)",
		"shift2_wp": "bsmt_fab",
		"shift2_lbl": "Fab & Nozzle Shop",
	},
	{
		"id": "cal",
		"name": "Cal",
		"full_name": "Callum MacLeod",
		"hab": "H1",
		"color": Color(0.24, 0.48, 0.74), # Steel-Blue
		"accent": Color(0.12, 0.24, 0.40),
		"wake_base_min": 345.0, # 05:45
		"bed_base_min": 1335.0, # 22:15
		"berth_wp": "berth_cal",
		"galley_wp": "galley_seat_1",
		"shift1_wp": "bsmt_noc_1",
		"shift1_lbl": "NOC Rig 1 (Teleops)",
		"shift2_wp": "bsmt_util_e",
		"shift2_lbl": "B-02 Power/Utilities",
	},
	{
		"id": "mateo",
		"name": "Mateo",
		"full_name": "Mateo Delgado",
		"hab": "H1",
		"color": Color(0.18, 0.64, 0.56), # Teal-Green
		"accent": Color(0.08, 0.32, 0.28),
		"wake_base_min": 360.0, # 06:00
		"bed_base_min": 1355.0, # 22:35
		"berth_wp": "berth_mateo",
		"galley_wp": "galley_seat_2",
		"shift1_wp": "bsmt_util_w",
		"shift1_lbl": "B-02 ISRU Utilities",
		"shift2_wp": "bsmt_util_w",
		"shift2_lbl": "B-02 Spares & ECLSS",
	},
	{
		"id": "samira",
		"name": "Dr. Samira",
		"full_name": "Dr. Samira Al-Mansoor",
		"hab": "H1",
		"color": Color(0.92, 0.91, 0.89), # Medical-White
		"accent": Color(0.76, 0.14, 0.16), # Crimson medical band
		"wake_base_min": 335.0, # 05:35
		"bed_base_min": 1305.0, # 21:45
		"berth_wp": "berth_samira",
		"galley_wp": "galley_seat_3",
		"shift1_wp": "bsmt_med",
		"shift1_lbl": "Medbay M-01",
		"shift2_wp": "bsmt_med_bench",
		"shift2_lbl": "Medbay Assay Bench",
	},
	# --- HAB 2 (x = 0.0 m) — Life Sciences & Geology (Wave 2; Player owns H2 Berth 4 & H2 B-03+B-04 Executive Suite!) ---
	{
		"id": "keiko",
		"name": "Dr. Keiko",
		"full_name": "Dr. Keiko Takahashi",
		"hab": "H2_PLAYER",
		"color": Color(0.22, 0.58, 0.36), # Botanical Emerald
		"accent": Color(0.10, 0.28, 0.18),
		"wake_base_min": 340.0, # 05:40
		"bed_base_min": 1320.0, # 22:00
		"berth_wp": "h2_berth_keiko",
		"galley_wp": "h2_galley_seat_0",
		"shift1_wp": "h2_lab_a",
		"shift1_lbl": "H2 B-01 SynBio/DMM",
		"shift2_wp": "h2_lab_a",
		"shift2_lbl": "H2 B-01 Bio-ECLSS",
	},
	{
		"id": "tessa",
		"name": "Dr. Tessa",
		"full_name": "Dr. Tessa Lindholm",
		"hab": "H2_PLAYER",
		"color": Color(0.30, 0.62, 0.72), # Nordic Ice-Teal
		"accent": Color(0.14, 0.32, 0.40),
		"wake_base_min": 355.0, # 05:55
		"bed_base_min": 1330.0, # 22:10
		"berth_wp": "h2_berth_tessa",
		"galley_wp": "h2_galley_seat_1",
		"shift1_wp": "h2_lab_b",
		"shift1_lbl": "H2 B-02 Geochem Assay",
		"shift2_wp": "h2_lab_b",
		"shift2_lbl": "H2 B-02 ICP Lab",
	},
	{
		"id": "kwame",
		"name": "Dr. Kwame",
		"full_name": "Dr. Kwame Mensah",
		"hab": "H2_PLAYER",
		"color": Color(0.76, 0.50, 0.22), # Ochre Basalt
		"accent": Color(0.36, 0.22, 0.08),
		"wake_base_min": 370.0, # 06:10
		"bed_base_min": 1350.0, # 22:30
		"berth_wp": "h2_berth_kwame",
		"galley_wp": "h2_galley_seat_2",
		"shift1_wp": "h2_lab_n01",
		"shift1_lbl": "H2 N-01 Petrology Lab",
		"shift2_wp": "h2_lab_n01",
		"shift2_lbl": "H2 N-01 Core Samples",
	},
	# --- HAB 3 (x = +30.0 m) — Applied Frontier Engineering (Wave 2) ---
	{
		"id": "elena",
		"name": "Dr. Elena",
		"full_name": "Dr. Elena Reyes",
		"hab": "H3",
		"color": Color(0.64, 0.38, 0.68), # Coral Violet
		"accent": Color(0.32, 0.16, 0.36),
		"wake_base_min": 350.0, # 05:50
		"bed_base_min": 1325.0, # 22:05
		"berth_wp": "h3_berth_elena",
		"galley_wp": "h3_galley_seat_0",
		"shift1_wp": "h3_lab_n01",
		"shift1_lbl": "H3 N-01 Human Factors",
		"shift2_wp": "h3_lab_n01",
		"shift2_lbl": "H3 N-01 Psych/Sleep",
	},
	{
		"id": "lukas",
		"name": "Dr. Lukas",
		"full_name": "Dr. Lukas Weber",
		"hab": "H3",
		"color": Color(0.36, 0.46, 0.62), # Arctic Slate
		"accent": Color(0.16, 0.22, 0.32),
		"wake_base_min": 330.0, # 05:30
		"bed_base_min": 1310.0, # 21:50
		"berth_wp": "h3_berth_lukas",
		"galley_wp": "h3_galley_seat_1",
		"shift1_wp": "h3_lab_a",
		"shift1_lbl": "H3 B-01 Geophysics/GPR",
		"shift2_wp": "h3_lab_a",
		"shift2_lbl": "H3 B-01 Space Weather",
	},
	{
		"id": "mei",
		"name": "Mei",
		"full_name": "Lin Mei-Hua",
		"hab": "H3",
		"color": Color(0.80, 0.38, 0.26), # Kiln Terracotta
		"accent": Color(0.40, 0.16, 0.10),
		"wake_base_min": 380.0, # 06:20
		"bed_base_min": 1365.0, # 22:45
		"berth_wp": "h3_berth_mei",
		"galley_wp": "h3_galley_seat_2",
		"shift1_wp": "h3_lab_c",
		"shift1_lbl": "H3 B-03/04 Basalt Kiln",
		"shift2_wp": "h3_lab_d",
		"shift2_lbl": "H3 B-03/04 Annealing Hall",
	},
	{
		"id": "ollie",
		"name": "Ollie",
		"full_name": "Owen Halvorsen",
		"hab": "H3",
		"color": Color(0.46, 0.56, 0.52), # Industrial Titanium
		"accent": Color(0.22, 0.28, 0.26),
		"wake_base_min": 395.0, # 06:35
		"bed_base_min": 1380.0, # 23:00
		"berth_wp": "h3_berth_ollie",
		"galley_wp": "h3_galley_seat_3",
		"shift1_wp": "h3_lab_b",
		"shift1_lbl": "H3 B-02 Suits/Robotics",
		"shift2_wp": "h3_lab_b",
		"shift2_lbl": "H3 B-02 SMD & Controls",
	},
]

const HAB_PREFIX := {
	"H1": "",
	"H2_PLAYER": "h2_",
	"H3": "h3_",
}

var _hab_x: float = -30.0 # H1 origin; H2 = _hab_x + 30.0 (0.0); H3 = _hab_x + 60.0 (+30.0)
var _mars_clock: Node = null
var _wave2_ctrl: Node = null
var _waypoints: Dictionary = {} # String -> Vector3 (world space)
var _edges: Dictionary = {}     # String -> Array[String]
var _crew_state: Dictionary = {} # crew_id -> Dictionary

var _cached_sol: int = -1
var _cached_schedule: Dictionary = {}
var _has_last_time: bool = false
var _last_total_min: float = 0.0
var _last_gym_treadmill: bool = false
var _last_gym_bike: bool = false
var _gym_state_initialized: bool = false
var _last_mateo_carrying_guitar: bool = false
var _mateo_guitar_initialized: bool = false
var _last_occ_sig: String = ""
var _awake_room_occupancy: Dictionary = {}

# Optional override for deterministic headless testing without mutating MarsClock
var debug_time_override_active: bool = false
var debug_sol: int = 1
var debug_minutes_in_sol: float = 540.0


func setup(hab_x: float = -30.0) -> void:
	_hab_x = hab_x
	name = "Hab1CrewRoutines"
	_build_waypoint_graph()
	_spawn_crew_placeholders()


func _ready() -> void:
	add_to_group("hab1_crew_routines")
	add_to_group("outpost_crew_routines")
	_resolve_mars_clock()
	if _waypoints.is_empty():
		_build_waypoint_graph()
	if _crew_state.is_empty():
		_spawn_crew_placeholders()
	_snap_all_to_current_time()


func _process(delta: float) -> void:
	step_real(delta)


func step_real(delta_real: float) -> void:
	if _crew_state.is_empty():
		return
	var tm: Dictionary = _get_current_time()
	var sol_idx: int = int(tm["sol"])
	var min_in_sol: float = float(tm["minutes"])
	var sol_len: float = float(tm["sol_length"])
	var total_min: float = float(sol_idx - 1) * sol_len + min_in_sol

	if sol_idx != _cached_sol:
		_cached_sol = sol_idx
		_cached_schedule = build_sol_schedule(sol_idx)

	var is_discrete_skip: bool = false
	if not _has_last_time:
		is_discrete_skip = true
	elif absf(total_min - _last_total_min) > SNAP_JUMP_THRESHOLD_MIN:
		is_discrete_skip = true
	_has_last_time = true
	_last_total_min = total_min

	var treadmill_busy: bool = false
	var bike_busy: bool = false
	var awake_occ: Dictionary = {}

	# D-033 Stage 5/6 Block 2 Interior Crew Coordination:
	# Whenever Wave2ConstructionController is in Stage 5 (Dust Cleanout) or Stage 6 (Furniture Fitout),
	# H1's Meridian construction crew log "Block 2 Cleanout" / "Block 2 Fitout" during daytime shifts
	# and hide their duplicate H1 avatar while working in coveralls inside H4/H5/H6!
	var b2_mode_lbl: String = ""
	var b2_hab_name: String = ""
	var w2: Node = _resolve_wave2_controller()
	if w2 != null:
		var w2_st: Variant = w2.get("last_state")
		if w2_st is Dictionary:
			var w2_stage: int = int((w2_st as Dictionary).get("stage", 0))
			if w2_stage == 6:
				b2_mode_lbl = "Block 2 Cleanout"
				b2_hab_name = str((w2_st as Dictionary).get("active_hab_name", "H5"))
			elif w2_stage == 7:
				b2_mode_lbl = "Block 2 Fitout"
				b2_hab_name = str((w2_st as Dictionary).get("active_hab_name", "H5"))

	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var cs: Dictionary = _crew_state[cid]
		var entry: Dictionary = _query_activity_for_minute(_cached_schedule, cid, min_in_sol)
		var target_wp: String = str(entry["wp"])
		var act_label: String = str(entry["label"])
		var target_pos: Vector3 = _waypoints[target_wp] as Vector3
		var node: Node3D = cs["node"] as Node3D

		var deployed_to_block2: bool = (
			not b2_mode_lbl.is_empty()
			and str(def["hab"]) == "H1"
			and min_in_sol >= 450.0 and min_in_sol < 1080.0
			and act_label != "Sleeping" and act_label != "Breakfast" and act_label != "Lunch"
			and act_label != "Morning Hygiene" and not act_label.begins_with("Morning Coffee")
		)
		if deployed_to_block2:
			act_label = "%s (%s)" % [b2_mode_lbl, b2_hab_name]
		node.visible = not deployed_to_block2

		if is_discrete_skip:
			node.position = target_pos
			cs["current_wp"] = target_wp
			cs["target_wp"] = target_wp
			cs["path"] = [] as Array[String]
			cs["activity"] = act_label
		else:
			if str(cs["target_wp"]) != target_wp:
				var start_wp: String = _nearest_waypoint(node.position)
				var path_wps: Array[String] = _find_path(start_wp, target_wp)
				cs["target_wp"] = target_wp
				cs["path"] = path_wps
			cs["activity"] = act_label

			# Advance strictly at WALK_SPEED_REAL_MPS (1.25 m/real-second) on UNSCALED wall-clock delta!
			var budget: float = maxf(0.0, delta_real) * WALK_SPEED_REAL_MPS
			var path_arr: Array = cs["path"]
			while budget > 0.00001 and not path_arr.is_empty():
				var next_wp_id: String = str(path_arr[0])
				var next_pos: Vector3 = _waypoints[next_wp_id] as Vector3
				var to_next: Vector3 = next_pos - node.position
				var dist: float = to_next.length()
				if dist <= budget:
					node.position = next_pos
					budget -= dist
					cs["current_wp"] = next_wp_id
					path_arr.pop_front()
				else:
					var dir: Vector3 = to_next / dist
					node.position += dir * budget
					var flat_dir := Vector2(dir.x, dir.z)
					if flat_dir.length_squared() > 0.0001:
						node.rotation.y = atan2(-dir.x, -dir.z)
					budget = 0.0
			cs["path"] = path_arr

		# Update billboard overhead Label3D
		var lbl: Label3D = cs["label"] as Label3D
		var walking_suffix: String = "" if (cs["path"] as Array).is_empty() else " (Walking)"
		lbl.text = "%s\n%s%s" % [str(def["name"]), act_label, walking_suffix]

		# Detect active H1 Countermeasure Gym usage (from ANY hab's crew!)
		if target_wp == "bsmt_gym_treadmill" and node.position.distance_to(_waypoints["bsmt_gym_treadmill"] as Vector3) < 0.85:
			treadmill_busy = true
		elif target_wp == "bsmt_gym_bike" and node.position.distance_to(_waypoints["bsmt_gym_bike"] as Vector3) < 0.85:
			bike_busy = true

		# Track live room key & logical awake occupancy (Item 1a: sleeping NPCs NEVER turn lights on!)
		var room_key: String = _classify_world_pos_to_room(node.position)
		cs["room_key"] = room_key if not deployed_to_block2 else ""
		var is_sleeping: bool = (act_label == "Sleeping" and (cs["path"] as Array).is_empty())
		cs["is_awake"] = not is_sleeping
		if not is_sleeping and not deployed_to_block2 and not room_key.is_empty():
			awake_occ[room_key] = int(awake_occ.get(room_key, 0)) + 1

		# Carryable personal props (Director Note #3: Mateo's acoustic guitar, mugs/thermos, field tablets!)
		var prop_kind: String = _select_carried_prop(cid, act_label, target_wp, is_sleeping)
		if str(cs.get("carried_prop", "")) != prop_kind:
			cs["carried_prop"] = prop_kind
			_apply_carried_prop_vis(cs, prop_kind)

	# Sync Mateo's H1 B3 wall-mounted guitar cradle visibility (hides while Mateo carries it to Lounge!)
	var mateo_guitar_out: bool = false
	if _crew_state.has("mateo"):
		mateo_guitar_out = (str((_crew_state["mateo"] as Dictionary).get("carried_prop", "")) == "guitar")
	if (not _mateo_guitar_initialized) or mateo_guitar_out != _last_mateo_carrying_guitar:
		_mateo_guitar_initialized = true
		_last_mateo_carrying_guitar = mateo_guitar_out
		_push_mateo_guitar_cradle(not mateo_guitar_out)

	if (not _gym_state_initialized) or treadmill_busy != _last_gym_treadmill or bike_busy != _last_gym_bike:
		_gym_state_initialized = true
		_last_gym_treadmill = treadmill_busy
		_last_gym_bike = bike_busy
		_push_gym_state(treadmill_busy, bike_busy)

	# Push logical awake room occupancy to SiteBuilder ONLY when occupancy changes
	_awake_room_occupancy = awake_occ
	var keys := awake_occ.keys()
	keys.sort()
	var sig := ""
	for k in keys:
		sig += "%s=%d;" % [str(k), int(awake_occ[k])]
	if sig != _last_occ_sig:
		_last_occ_sig = sig
		_push_room_occupancy(awake_occ)


func _snap_all_to_current_time() -> void:
	_has_last_time = false
	_last_occ_sig = "__force__"
	step_real(0.0)


func _push_gym_state(treadmill_in_use: bool, bike_in_use: bool) -> void:
	if not is_inside_tree():
		return
	for ctrl in get_tree().get_nodes_in_group("h1_gym_controller"):
		if ctrl.has_method("set_h1_gym_state"):
			ctrl.call("set_h1_gym_state", treadmill_in_use, bike_in_use)


func _push_room_occupancy(occ: Dictionary) -> void:
	if not is_inside_tree():
		return
	for ctrl in get_tree().get_nodes_in_group("room_occupancy_lighting"):
		if ctrl.has_method("set_npc_room_occupancy"):
			ctrl.call("set_npc_room_occupancy", occ)


func get_awake_room_occupancy() -> Dictionary:
	return _awake_room_occupancy.duplicate()


func get_crew_room(crew_id: String) -> String:
	if _crew_state.has(crew_id):
		return str((_crew_state[crew_id] as Dictionary).get("room_key", ""))
	return ""


func get_crew_activity(crew_id: String) -> String:
	if _crew_state.has(crew_id):
		return str((_crew_state[crew_id] as Dictionary).get("activity", ""))
	return ""


func get_crew_carried_prop(crew_id: String) -> String:
	if _crew_state.has(crew_id):
		return str((_crew_state[crew_id] as Dictionary).get("carried_prop", ""))
	return ""


static func _select_carried_prop(cid: String, act_label: String, target_wp: String, is_sleeping: bool) -> String:
	if is_sleeping:
		return ""
	if act_label == "Morning Hygiene" or act_label == "Evening Hygiene" or act_label.begins_with("H1 Gym") or act_label == "Wind Down":
		return ""
	# Mateo's travel acoustic guitar leaves his H1 B3 wall cradle whenever he heads to H1 Lounge rec!
	if cid == "mateo" and (
		act_label == "Lounge TV / Movie"
		or act_label == "Playing Cards"
		or target_wp.begins_with("lounge_")
	):
		return "guitar"
	# Personal mug / Cal's thermos for coffee, breakfast, lunch & dinner
	if act_label.begins_with("Morning Coffee") or act_label == "Breakfast" or act_label == "Lunch" or act_label == "Dinner":
		return "mug"
	# Field clipboard / glowing datapad during lab shifts, NOC ops & cross-hab inspection rounds
	if act_label != "Reading" and act_label != "Lounge TV / Movie" and act_label != "Playing Cards":
		return "tablet"
	return ""


func _apply_carried_prop_vis(cs: Dictionary, prop_kind: String) -> void:
	var n_mug: Node3D = cs.get("prop_mug", null) as Node3D
	var n_tab: Node3D = cs.get("prop_tablet", null) as Node3D
	var n_gtr: Node3D = cs.get("prop_guitar", null) as Node3D
	if n_mug != null:
		n_mug.visible = (prop_kind == "mug")
	if n_tab != null:
		n_tab.visible = (prop_kind == "tablet")
	if n_gtr != null:
		n_gtr.visible = (prop_kind == "guitar")


func _push_mateo_guitar_cradle(wall_mounted_visible: bool) -> void:
	if not is_inside_tree():
		return
	for cradle in get_tree().get_nodes_in_group("mateo_guitar_cradle"):
		if cradle is Node3D:
			(cradle as Node3D).visible = wall_mounted_visible


func get_all_crew_ids() -> Array[String]:
	var ids: Array[String] = []
	for def in CREW_DEFS:
		ids.append(str(def["id"]))
	return ids


func get_crew_positions() -> Dictionary:
	var out: Dictionary = {}
	for cid in _crew_state.keys():
		var cs: Dictionary = _crew_state[cid]
		var n: Node3D = cs["node"] as Node3D
		out[cid] = n.position
	return out


func get_crew_node(crew_id: String) -> Node3D:
	if _crew_state.has(crew_id):
		return (_crew_state[crew_id] as Dictionary)["node"] as Node3D
	return null


func force_crew_walk_test(crew_id: String, start_wp: String, target_wp: String) -> void:
	if not _crew_state.has(crew_id):
		return
	var cs: Dictionary = _crew_state[crew_id]
	var n: Node3D = cs["node"] as Node3D
	n.position = _waypoints[start_wp] as Vector3
	cs["current_wp"] = start_wp
	cs["target_wp"] = target_wp
	cs["path"] = _find_path(start_wp, target_wp)


func _classify_world_pos_to_room(p: Vector3) -> String:
	## Maps any NPC world position cleanly onto SiteBuilder's "<hab>:<zone_id>" room key.
	var hab_name := ""
	var hx := 0.0
	if absf(p.x - _hab_x) <= 11.2:
		hab_name = "H1"
		hx = _hab_x
	elif absf(p.x - (_hab_x + 30.0)) <= 11.2:
		hab_name = "H2_PLAYER"
		hx = _hab_x + 30.0
	elif absf(p.x - (_hab_x + 60.0)) <= 11.2:
		hab_name = "H3"
		hx = _hab_x + 60.0
	else:
		return "" # inside inter-hab brick tunnels (handled by TunnelMotionLight)

	var lx := p.x - hx
	var lz := p.z
	if p.y >= -0.35:
		# Living Deck
		if lz >= 0.30:
			return hab_name + ":common"
		if lx <= -4.6:
			return hab_name + (":berth1" if lz < -2.475 else ":berth2")
		if lx >= 4.6:
			return hab_name + (":berth3" if lz < -2.475 else ":berth4")
		if lx < -2.15:
			return hab_name + ":hall_w"
		if lx > 2.15:
			return hab_name + ":hall_e"
		return hab_name + (":hygiene_w" if lx < 0.0 else ":hygiene_e")
	else:
		# Basement
		if lz >= -0.80 and lz <= 0.80:
			return hab_name + ":basement_spine"
		if lz < -0.80:
			if lx < -5.575:
				return hab_name + ":lab_a"
			if lx < 0.0:
				return hab_name + ":lab_b"
			if lx < 5.575:
				return hab_name + ":lab_c"
			return hab_name + ":player_lab"
		# North basement row (lz > 0.80)
		if lx < -6.7:
			return hab_name + ":storm_haven"
		if lx < -2.4:
			return hab_name + ":medical"
		return hab_name + ":basement_storage"


# ---------------------------------------------------------------------------
# PURE DETERMINISTIC SEEDED-RANDOM DAILY SCHEDULE BUILDER (ALL 11 CREW)
# ---------------------------------------------------------------------------

static func _hash_u32(a: int, b: int, salt: int) -> int:
	var h: int = (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h)
	return h & 0x7fffffff


static func _rand_unit(sol_index: int, crew_idx: int, salt: int) -> float:
	return float(_hash_u32(sol_index, crew_idx, salt) % 100000) / 100000.0


static func _hab_wp(hab: String, suffix: String) -> String:
	return str(HAB_PREFIX.get(hab, "")) + suffix


static func build_sol_schedule(sol_index: int) -> Dictionary:
	var wake_mins: Dictionary = {}
	var wake_order_by_hab: Dictionary = {"H1": [], "H2_PLAYER": [], "H3": []}

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var hab: String = str(def["hab"])
		var jitter: float = (_rand_unit(sol_index, idx, 101) * 36.0) - 18.0 # +/-18 min daily wake jitter
		var w_min: float = float(def["wake_base_min"]) + jitter
		wake_mins[cid] = w_min
		(wake_order_by_hab[hab] as Array).append({"id": cid, "idx": idx, "wake": w_min, "hab": hab})

	# Occupancy-aware morning hygiene per hab (each hab has 2 pods: HYG W & HYG E; 20 min each)
	var morning_hyg: Dictionary = {}
	for hab_key in wake_order_by_hab.keys():
		var hab: String = str(hab_key)
		var arr: Array = wake_order_by_hab[hab] as Array
		arr.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["wake"]) < float(b["wake"]))
		var pod_free_at: Array[float] = [0.0, 0.0]
		var pod_wps: Array[String] = [_hab_wp(hab, "hyg_w"), _hab_wp(hab, "hyg_e")]
		for item in arr:
			var cid: String = str(item["id"])
			var w: float = float(item["wake"])
			var chosen_pod: int = 0 if pod_free_at[0] <= pod_free_at[1] else 1
			var start_hyg: float = maxf(w, pod_free_at[chosen_pod])
			var had_coffee_wait: bool = (start_hyg > w + 0.5)
			pod_free_at[chosen_pod] = start_hyg + 20.0
			morning_hyg[cid] = {
				"wait_coffee": had_coffee_wait,
				"hyg_start": start_hyg,
				"hyg_end": start_hyg + 20.0,
				"pod_wp": pod_wps[chosen_pod],
			}

	# Evening Recreation (19:15 - 21:30 = 1155..1290 min) across all 11 crew
	var rec_summary: Dictionary = compute_evening_rec(sol_index)
	var rec_assign: Dictionary = rec_summary["assignments"] as Dictionary
	var gym_slots: Dictionary = rec_summary["gym_slots"] as Dictionary

	# Occupancy-aware evening hygiene per hab (15 min each before bed)
	var eve_pod_free_by_hab: Dictionary = {
		"H1": [1290.0, 1290.0],
		"H2_PLAYER": [1290.0, 1290.0],
		"H3": [1290.0, 1290.0],
	}
	var schedules: Dictionary = {}

	# Deterministic afternoon cross-hab collaboration selector (14:30 - 16:15 = 870..975 min)
	# Gives authentic brick-tunnel foot traffic across H1 <-> H2 <-> H3 without disturbing Sol 1 09:00 Shift 1!
	var collab_mode: int = _hash_u32(sol_index, 99, 911) % 3

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var hab: String = str(def["hab"])
		var w_min: float = float(wake_mins[cid])
		var mh: Dictionary = morning_hyg[cid] as Dictionary
		var hyg_start: float = float(mh["hyg_start"])
		var hyg_end: float = float(mh["hyg_end"])
		var bfast_end: float = hyg_end + 25.0

		var lunch_start: float = 720.0 + (_rand_unit(sol_index, idx, 202) * 30.0 - 15.0)
		var lunch_end: float = lunch_start + 40.0
		var dinner_start: float = 1080.0 + (_rand_unit(sol_index, idx, 303) * 16.0 - 8.0)
		var dinner_end: float = 1150.0

		# Optional afternoon cross-hab tunnel collaboration block (870..975 min)
		var visit_wp := ""
		var visit_lbl := ""
		if cid == "kwame" and collab_mode != 2:
			visit_wp = "h3_lab_c"
			visit_lbl = "Rockwool Sync (H3 Mei)"
		elif cid == "mei" and collab_mode == 2:
			visit_wp = "h2_lab_b"
			visit_lbl = "Leachate Assay (H2 Tessa)"
		elif cid == "samira" and collab_mode == 0:
			visit_wp = "h2_common_center"
			visit_lbl = "H2 Crew Wellness Check"
		elif cid == "samira" and collab_mode == 1:
			visit_wp = "h3_lab_n01"
			visit_lbl = "H3 Med Sync (Dr. Elena)"
		elif cid == "mateo" and collab_mode != 1:
			visit_wp = "h2_bsmt_chx"
			visit_lbl = "H2 CHX Dehumidifier Check"
		elif cid == "ollie" and collab_mode == 1:
			visit_wp = "bsmt_fab"
			visit_lbl = "H1 Shop Actuator Sync"
		elif cid == "lukas" and collab_mode == 2:
			visit_wp = "bsmt_noc_1"
			visit_lbl = "H1 NOC Weather Briefing"
		elif cid == "keiko" and collab_mode == 0:
			visit_wp = "bsmt_util_w"
			visit_lbl = "H1 Bio-ECLSS Sync"

		var rec_type: String = str(rec_assign[cid])
		var rec_wp: String = str(def["berth_wp"])
		var rec_lbl: String = "Reading"
		if rec_type == "GYM":
			var slot_i: int = int(gym_slots.get(cid, 0))
			rec_wp = "bsmt_gym_treadmill" if slot_i == 0 else "bsmt_gym_bike"
			rec_lbl = "H1 Gym (Treadmill)" if slot_i == 0 else "H1 Gym (Cycle)"
		elif rec_type == "CARDS":
			rec_wp = str(def["galley_wp"])
			rec_lbl = "Playing Cards"
		elif rec_type == "TV_MOVIES":
			rec_wp = _hab_wp(hab, "lounge_tv_1" if (idx % 2 == 0) else "lounge_tv_2")
			rec_lbl = "Lounge TV / Movie"
		else:
			rec_wp = str(def["berth_wp"]) if (_rand_unit(sol_index, idx, 404) < 0.65) else _hab_wp(hab, "lounge_read")
			rec_lbl = "Reading"

		var eve_pods: Array = eve_pod_free_by_hab[hab] as Array
		var eve_pod: int = 0 if float(eve_pods[0]) <= float(eve_pods[1]) else 1
		var bed_target: float = float(def["bed_base_min"]) + (_rand_unit(sol_index, idx, 505) * 20.0 - 10.0)
		var eve_hyg_start: float = maxf(1290.0, maxf(bed_target - 20.0, float(eve_pods[eve_pod])))
		var eve_hyg_end: float = eve_hyg_start + 15.0
		eve_pods[eve_pod] = eve_hyg_end
		var eve_pod_wp: String = _hab_wp(hab, "hyg_w" if eve_pod == 0 else "hyg_e")

		var blocks: Array[Dictionary] = []
		blocks.append({"start": 0.0, "end": w_min, "wp": str(def["berth_wp"]), "label": "Sleeping"})
		if bool(mh["wait_coffee"]):
			blocks.append({"start": w_min, "end": hyg_start, "wp": _hab_wp(hab, "galley_coffee"), "label": "Morning Coffee (HYG Full)"})
		blocks.append({"start": hyg_start, "end": hyg_end, "wp": str(mh["pod_wp"]), "label": "Morning Hygiene"})
		blocks.append({"start": hyg_end, "end": bfast_end, "wp": str(def["galley_wp"]), "label": "Breakfast"})
		blocks.append({"start": bfast_end, "end": lunch_start, "wp": str(def["shift1_wp"]), "label": str(def["shift1_lbl"])})
		blocks.append({"start": lunch_start, "end": lunch_end, "wp": str(def["galley_wp"]), "label": "Lunch"})
		if not visit_wp.is_empty():
			blocks.append({"start": lunch_end, "end": 870.0, "wp": str(def["shift2_wp"]), "label": str(def["shift2_lbl"])})
			blocks.append({"start": 870.0, "end": 975.0, "wp": visit_wp, "label": visit_lbl})
			blocks.append({"start": 975.0, "end": dinner_start, "wp": str(def["shift2_wp"]), "label": str(def["shift2_lbl"])})
		else:
			blocks.append({"start": lunch_end, "end": dinner_start, "wp": str(def["shift2_wp"]), "label": str(def["shift2_lbl"])})
		blocks.append({"start": dinner_start, "end": dinner_end, "wp": str(def["galley_wp"]), "label": "Dinner"})
		blocks.append({"start": dinner_end, "end": 1290.0, "wp": rec_wp, "label": rec_lbl})
		blocks.append({"start": 1290.0, "end": eve_hyg_start, "wp": str(def["berth_wp"]), "label": "Wind Down"})
		blocks.append({"start": eve_hyg_start, "end": eve_hyg_end, "wp": eve_pod_wp, "label": "Evening Hygiene"})
		blocks.append({"start": eve_hyg_end, "end": 1600.0, "wp": str(def["berth_wp"]), "label": "Sleeping"})

		schedules[cid] = blocks

	return {
		"sol": sol_index,
		"wake_mins": wake_mins,
		"evening_rec": rec_summary,
		"blocks": schedules,
	}


static func compute_evening_rec(sol_index: int) -> Dictionary:
	# Weighted seeded-random preference ordering per crew across ["GYM", "TV_MOVIES", "READING", "CARDS"]
	var options: Array[String] = ["GYM", "TV_MOVIES", "READING", "CARDS"]
	var weights: Array[float] = [0.22, 0.24, 0.22, 0.32]

	var ranked_prefs: Dictionary = {}
	var picks: Dictionary = {}

	for idx in range(CREW_DEFS.size()):
		var cid: String = str(CREW_DEFS[idx]["id"])
		var scored: Array[Dictionary] = []
		for o_i in range(options.size()):
			var u: float = maxf(0.0001, _rand_unit(sol_index, idx, 700 + o_i * 31))
			var score: float = -log(u) / weights[o_i]
			scored.append({"opt": options[o_i], "score": score})
		scored.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["score"]) < float(b["score"]))
		var pref_list: Array[String] = []
		for s in scored:
			pref_list.append(str(s["opt"]))
		ranked_prefs[cid] = pref_list
		picks[cid] = pref_list[0]

	# Step 1: Enforce global shared H1-GYM-01 max 2 concurrent slots across all 11 crew!
	# Prioritize by deterministic per-sol roll order so H1, H2, AND H3 crew share the H1 gym fairly!
	var gym_candidates: Array[Dictionary] = []
	for idx in range(CREW_DEFS.size()):
		var cid: String = str(CREW_DEFS[idx]["id"])
		if str(picks[cid]) == "GYM":
			gym_candidates.append({"id": cid, "prio": _rand_unit(sol_index, idx, 811)})
	gym_candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["prio"]) < float(b["prio"]))
	if gym_candidates.size() > 2:
		for extra_i in range(2, gym_candidates.size()):
			var ecid: String = str(gym_candidates[extra_i]["id"])
			var plist: Array = ranked_prefs[ecid] as Array
			for alt in plist:
				if str(alt) != "GYM":
					picks[ecid] = str(alt)
					break

	# Step 2: Enforce STRICT SOCIAL RULE per hab lounge — CARDS ONLY runs in a hab if >= 2 crew in that hab want CARDS!
	for hab_name: String in ["H1", "H2_PLAYER", "H3"]:
		var hab_cards: Array[String] = []
		for def in CREW_DEFS:
			if str(def["hab"]) == hab_name and str(picks[str(def["id"])]) == "CARDS":
				hab_cards.append(str(def["id"]))
		if hab_cards.size() == 1:
			var solo_cid: String = hab_cards[0]
			var current_gym_count: int = 0
			for def in CREW_DEFS:
				if str(picks[str(def["id"])]) == "GYM":
					current_gym_count += 1
			var plist: Array = ranked_prefs[solo_cid] as Array
			var fallback: String = "READING"
			for alt in plist:
				var a_str: String = str(alt)
				if a_str == "CARDS":
					continue
				if a_str == "GYM" and current_gym_count >= 2:
					continue
				fallback = a_str
				break
			picks[solo_cid] = fallback

	# Final tallies & gym equipment slot assignment (0 = Treadmill, 1 = Cycle)
	var final_cards: int = 0
	var final_gym: int = 0
	var gym_slots: Dictionary = {}
	var cards_by_hab: Dictionary = {"H1": 0, "H2_PLAYER": 0, "H3": 0}
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var hab: String = str(def["hab"])
		var p: String = str(picks[cid])
		if p == "CARDS":
			final_cards += 1
			cards_by_hab[hab] = int(cards_by_hab[hab]) + 1
		elif p == "GYM":
			gym_slots[cid] = final_gym
			final_gym += 1

	return {
		"assignments": picks,
		"cards_participants": final_cards,
		"cards_by_hab": cards_by_hab,
		"gym_participants": final_gym,
		"gym_slots": gym_slots,
	}


static func get_evening_rec_summary(sol_index: int) -> Dictionary:
	return compute_evening_rec(sol_index)


static func _query_activity_for_minute(sched: Dictionary, cid: String, minute_in_sol: float) -> Dictionary:
	var all_blocks: Dictionary = sched["blocks"] as Dictionary
	var blocks: Array = all_blocks[cid] as Array
	for blk in blocks:
		var b: Dictionary = blk as Dictionary
		if minute_in_sol >= float(b["start"]) and minute_in_sol < float(b["end"]):
			return b
	return blocks[blocks.size() - 1] as Dictionary


# ---------------------------------------------------------------------------
# FULL 3-HAB + PRESSURIZED BRICK-TUNNEL WAYPOINT GRAPH & BFS PATHFINDER
# ---------------------------------------------------------------------------

func _build_waypoint_graph() -> void:
	_waypoints.clear()
	_edges.clear()

	var h1_x := _hab_x
	var h2_x := _hab_x + 30.0
	var h3_x := _hab_x + 60.0

	# --- HAB 1 (preserves exact legacy waypoint names!) ---
	_build_hab_living_graph(h1_x, "", ["berth_nadya", "berth_cal", "berth_mateo", "berth_samira"])
	_build_hab_stair_graph(h1_x, "")

	# H1 Basement Spine & Workstations / Gym (Swapped per Director approval: Compact NOC in B-01, Unified Machine Shop in B-03+B-04!)
	_add_wp_at(h1_x, "bsmt_spine_fab", -8.36, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_med", -4.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_util", -2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_c", 1.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_noc1", 2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_noc2", 8.36, BASEMENT_FLOOR_Y, 0.00)

	# B-01 (SW): Compact NOC / SOC Command Bay (Cal Rig 1 at -9.52, Nadya Rig 2 at -7.08)
	_add_wp_at(h1_x, "door_noc_b01", -8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_noc_1", -9.52, BASEMENT_FLOOR_Y, -3.18)
	_add_wp_at(h1_x, "bsmt_noc_2", -7.08, BASEMENT_FLOOR_Y, -3.18)
	# B-02 (South-Center): Outpost Utilities Core
	_add_wp_at(h1_x, "door_util", -2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_util_w", -4.05, BASEMENT_FLOOR_Y, -3.40)
	_add_wp_at(h1_x, "bsmt_util_e", -1.55, BASEMENT_FLOOR_Y, -3.40)
	# Merged B-03 + B-04 (SE, 44.5 m2): Nadya's Full-Scale Heavy Machine, CNC & Nozzle Shop!
	_add_wp_at(h1_x, "door_fab", 2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_fab", 3.55, BASEMENT_FLOOR_Y, -1.68)
	_add_wp_at(h1_x, "door_fab_e", 8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_fab_jig", 7.80, BASEMENT_FLOOR_Y, -2.55)
	_add_wp_at(h1_x, "door_med", -4.55, BASEMENT_FLOOR_Y, 0.80)
	_add_wp_at(h1_x, "bsmt_med", -3.65, BASEMENT_FLOOR_Y, 3.60)
	_add_wp_at(h1_x, "bsmt_med_bench", -5.45, BASEMENT_FLOOR_Y, 2.65)
	_add_wp_at(h1_x, "bsmt_gym_entry", 8.36, BASEMENT_FLOOR_Y, 2.50)
	_add_wp_at(h1_x, "bsmt_gym_treadmill", 7.95, BASEMENT_FLOOR_Y, 4.54)
	_add_wp_at(h1_x, "bsmt_gym_bike", 9.35, BASEMENT_FLOOR_Y, 4.58)
	_add_wp_at(h1_x, "bsmt_gym_rack", 10.12, BASEMENT_FLOOR_Y, 3.95)

	_connect("stair_foot", "bsmt_spine_c")
	_connect("bsmt_spine_fab", "bsmt_spine_med")
	_connect("bsmt_spine_med", "bsmt_spine_util")
	_connect("bsmt_spine_util", "bsmt_spine_c")
	_connect("bsmt_spine_c", "bsmt_spine_noc1")
	_connect("bsmt_spine_noc1", "bsmt_spine_noc2")
	_connect("bsmt_spine_fab", "door_noc_b01")
	_connect("door_noc_b01", "bsmt_noc_1")
	_connect("door_noc_b01", "bsmt_noc_2")
	_connect("bsmt_noc_1", "bsmt_noc_2")
	_connect("bsmt_spine_util", "door_util")
	_connect("door_util", "bsmt_util_w")
	_connect("door_util", "bsmt_util_e")
	_connect("bsmt_spine_noc1", "door_fab")
	_connect("door_fab", "bsmt_fab")
	_connect("bsmt_spine_noc2", "door_fab_e")
	_connect("door_fab_e", "bsmt_fab_jig")
	_connect("bsmt_fab", "bsmt_fab_jig")
	_connect("bsmt_spine_med", "door_med")
	_connect("door_med", "bsmt_med")
	_connect("door_med", "bsmt_med_bench")
	_connect("bsmt_spine_noc2", "bsmt_gym_entry")
	_connect("bsmt_gym_entry", "bsmt_gym_treadmill")
	_connect("bsmt_gym_entry", "bsmt_gym_bike")
	_connect("bsmt_gym_entry", "bsmt_gym_rack")

	# --- HAB 2 (x = 0.0 m; H2 Berth 4 & ENTIRE H2 B-03+B-04 Player Executive Suite STRICTLY EXCLUDED!) ---
	_build_hab_living_graph(h2_x, "h2_", ["h2_berth_tessa", "h2_berth_keiko", "h2_berth_kwame", ""])
	_build_hab_stair_graph(h2_x, "h2_")
	_build_standard_basement_labs_graph(h2_x, "h2_", false)
	# Mateo's H2 CHX dehumidifier inspection spot (in open North basement utility bay, OUTSIDE Player Lab!)
	_add_wp_at(h2_x, "h2_bsmt_chx", 7.50, BASEMENT_FLOOR_Y, 4.20)
	_connect("h2_bsmt_spine_d", "h2_bsmt_chx")

	# --- HAB 3 (x = +30.0 m; all 4 berths, N-01 Elena, B-01 Lukas, B-02 Ollie, unified B-03+B-04 Mei!) ---
	_build_hab_living_graph(h3_x, "h3_", ["h3_berth_elena", "h3_berth_lukas", "h3_berth_mei", "h3_berth_ollie"])
	_build_hab_stair_graph(h3_x, "h3_")
	_build_standard_basement_labs_graph(h3_x, "h3_", true)

	# --- PRESSURIZED CIRCULAR MARTIAN-BRICK BASEMENT TUNNELS (z = 0.0, y = -2.68 m) ---
	_add_wp_world("tunnel_h1_h2_w", h1_x + 11.15, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_world("tunnel_h1_h2_mid", (h1_x + h2_x) * 0.5, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_world("tunnel_h1_h2_e", h2_x - 11.15, BASEMENT_FLOOR_Y, 0.00)
	_connect("bsmt_spine_noc2", "tunnel_h1_h2_w")
	_connect("tunnel_h1_h2_w", "tunnel_h1_h2_mid")
	_connect("tunnel_h1_h2_mid", "tunnel_h1_h2_e")
	_connect("tunnel_h1_h2_e", "h2_bsmt_spine_a")

	_add_wp_world("tunnel_h2_h3_w", h2_x + 11.15, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_world("tunnel_h2_h3_mid", (h2_x + h3_x) * 0.5, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_world("tunnel_h2_h3_e", h3_x - 11.15, BASEMENT_FLOOR_Y, 0.00)
	_connect("h2_bsmt_spine_d", "tunnel_h2_h3_w")
	_connect("tunnel_h2_h3_w", "tunnel_h2_h3_mid")
	_connect("tunnel_h2_h3_mid", "tunnel_h2_h3_e")
	_connect("tunnel_h2_h3_e", "h3_bsmt_spine_a")


func _build_hab_living_graph(hx: float, pfx: String, berth_ids: Array[String]) -> void:
	_add_wp_at(hx, pfx + "corridor_w_s", -3.40, LIVING_FLOOR_Y, -3.375)
	_add_wp_at(hx, pfx + "corridor_w_n", -3.40, LIVING_FLOOR_Y, -0.60)
	_add_wp_at(hx, pfx + "corridor_w_mid", -3.40, LIVING_FLOOR_Y, 2.50)
	_add_wp_at(hx, pfx + "corridor_e_s", 3.40, LIVING_FLOOR_Y, -3.375)
	_add_wp_at(hx, pfx + "corridor_e_n", 3.40, LIVING_FLOOR_Y, -0.60)
	_add_wp_at(hx, pfx + "corridor_e_mid", 3.40, LIVING_FLOOR_Y, 2.50)
	_add_wp_at(hx, pfx + "common_center", 0.00, LIVING_FLOOR_Y, 2.50)

	var berth_coords := [
		[-4.60, -3.375, -9.20, -4.06, pfx + "corridor_w_s"],
		[-4.60, -0.60, -9.20, -1.29, pfx + "corridor_w_n"],
		[4.60, -3.375, 9.20, -4.06, pfx + "corridor_e_s"],
		[4.60, -0.60, 9.20, -1.29, pfx + "corridor_e_n"],
	]
	for bi in range(4):
		var bid: String = berth_ids[bi]
		if bid.is_empty():
			continue # Reserved Player Bedroom in H2!
		var bc: Array = berth_coords[bi]
		_add_wp_at(hx, bid + "_door", float(bc[0]), LIVING_FLOOR_Y, float(bc[1]))
		_add_wp_at(hx, bid, float(bc[2]), LIVING_FLOOR_Y, float(bc[3]))
		_connect(str(bc[4]), bid + "_door")
		_connect(bid + "_door", bid)

	_add_wp_at(hx, pfx + "hyg_w_door", -2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_w", -1.05, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_e_door", 2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_e", 1.05, LIVING_FLOOR_Y, -2.25)

	if pfx.is_empty():
		# Hab 1 90-deg rotated lounge: East sofa faces West (-X) toward SHELL_W TV; North return along SHELL_N
		_add_wp_at(hx, "lounge_entry", -6.35, LIVING_FLOOR_Y, 3.45)
		_add_wp_at(hx, "lounge_tv_1", -7.48, LIVING_FLOOR_Y, 3.05)
		_add_wp_at(hx, "lounge_tv_2", -7.48, LIVING_FLOOR_Y, 4.05)
		_add_wp_at(hx, "lounge_read", -8.80, LIVING_FLOOR_Y, 4.95)
	else:
		_add_wp_at(hx, pfx + "lounge_entry", -6.80, LIVING_FLOOR_Y, 3.30)
		_add_wp_at(hx, pfx + "lounge_tv_1", -9.20, LIVING_FLOOR_Y, 4.95)
		_add_wp_at(hx, pfx + "lounge_tv_2", -8.00, LIVING_FLOOR_Y, 4.95)
		_add_wp_at(hx, pfx + "lounge_read", -10.45, LIVING_FLOOR_Y, 4.20)

	_add_wp_at(hx, pfx + "galley_coffee", 4.35, LIVING_FLOOR_Y, 2.50)
	_add_wp_at(hx, pfx + "galley_seat_0", 5.00, LIVING_FLOOR_Y, 2.93)
	_add_wp_at(hx, pfx + "galley_seat_1", 6.10, LIVING_FLOOR_Y, 2.93)
	_add_wp_at(hx, pfx + "galley_seat_2", 5.00, LIVING_FLOOR_Y, 4.17)
	_add_wp_at(hx, pfx + "galley_seat_3", 6.10, LIVING_FLOOR_Y, 4.17)

	_connect(pfx + "corridor_w_s", pfx + "corridor_w_n")
	_connect(pfx + "corridor_w_s", pfx + "hyg_w_door")
	_connect(pfx + "corridor_w_n", pfx + "hyg_w_door")
	_connect(pfx + "hyg_w_door", pfx + "hyg_w")
	_connect(pfx + "corridor_w_n", pfx + "corridor_w_mid")

	_connect(pfx + "corridor_e_s", pfx + "corridor_e_n")
	_connect(pfx + "corridor_e_s", pfx + "hyg_e_door")
	_connect(pfx + "corridor_e_n", pfx + "hyg_e_door")
	_connect(pfx + "hyg_e_door", pfx + "hyg_e")
	_connect(pfx + "corridor_e_n", pfx + "corridor_e_mid")

	_connect(pfx + "corridor_w_mid", pfx + "common_center")
	_connect(pfx + "common_center", pfx + "corridor_e_mid")
	_connect(pfx + "corridor_w_mid", pfx + "lounge_entry")
	_connect(pfx + "lounge_entry", pfx + "lounge_tv_1")
	_connect(pfx + "lounge_entry", pfx + "lounge_tv_2")
	_connect(pfx + "lounge_entry", pfx + "lounge_read")

	_connect(pfx + "corridor_e_mid", pfx + "galley_coffee")
	_connect(pfx + "galley_coffee", pfx + "galley_seat_0")
	_connect(pfx + "galley_coffee", pfx + "galley_seat_1")
	_connect(pfx + "galley_coffee", pfx + "galley_seat_2")
	_connect(pfx + "galley_seat_1", pfx + "galley_seat_3")
	_connect(pfx + "galley_seat_2", pfx + "galley_seat_3")


func _build_hab_stair_graph(hx: float, pfx: String) -> void:
	_add_wp_at(hx, pfx + "stair_top", -1.45, LIVING_FLOOR_Y, 1.35)
	_add_wp_at(hx, pfx + "stair_mid", 0.05, (LIVING_FLOOR_Y + BASEMENT_FLOOR_Y) * 0.5, 1.35)
	_add_wp_at(hx, pfx + "stair_foot", 1.55, BASEMENT_FLOOR_Y, 1.35)
	_connect(pfx + "corridor_w_mid", pfx + "stair_top")
	_connect(pfx + "common_center", pfx + "stair_top")
	_connect(pfx + "stair_top", pfx + "stair_mid")
	_connect(pfx + "stair_mid", pfx + "stair_foot")


func _build_standard_basement_labs_graph(hx: float, pfx: String, include_exec_suite: bool) -> void:
	_add_wp_at(hx, pfx + "bsmt_spine_a", -8.36, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(hx, pfx + "bsmt_spine_n01", -4.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(hx, pfx + "bsmt_spine_b", -2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(hx, pfx + "bsmt_spine_c", 1.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(hx, pfx + "bsmt_spine_c2", 2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(hx, pfx + "bsmt_spine_d", 8.36, BASEMENT_FLOOR_Y, 0.00)

	_connect(pfx + "stair_foot", pfx + "bsmt_spine_c")
	_connect(pfx + "bsmt_spine_a", pfx + "bsmt_spine_n01")
	_connect(pfx + "bsmt_spine_n01", pfx + "bsmt_spine_b")
	_connect(pfx + "bsmt_spine_b", pfx + "bsmt_spine_c")
	_connect(pfx + "bsmt_spine_c", pfx + "bsmt_spine_c2")
	_connect(pfx + "bsmt_spine_c2", pfx + "bsmt_spine_d")

	# North-West Enclosed Bay N-01 (H2: Dr. Kwame Petrology; H3: Dr. Elena Human Factors)
	_add_wp_at(hx, pfx + "door_lab_n01", -4.55, BASEMENT_FLOOR_Y, 0.80)
	_add_wp_at(hx, pfx + "lab_n01", -4.55, BASEMENT_FLOOR_Y, 3.25)
	_connect(pfx + "bsmt_spine_n01", pfx + "door_lab_n01")
	_connect(pfx + "door_lab_n01", pfx + "lab_n01")

	_add_wp_at(hx, pfx + "door_lab_a", -8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(hx, pfx + "lab_a", -8.36, BASEMENT_FLOOR_Y, -3.10)
	_connect(pfx + "bsmt_spine_a", pfx + "door_lab_a")
	_connect(pfx + "door_lab_a", pfx + "lab_a")

	_add_wp_at(hx, pfx + "door_lab_b", -2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(hx, pfx + "lab_b", -2.79, BASEMENT_FLOOR_Y, -3.10)
	_connect(pfx + "bsmt_spine_b", pfx + "door_lab_b")
	_connect(pfx + "door_lab_b", pfx + "lab_b")

	# Unified Double-Width B-03+B-04 Executive Suite (strictly OMITTED for H2_PLAYER so ZERO NPCs ever enter Player's Suite!)
	if include_exec_suite:
		_add_wp_at(hx, pfx + "door_lab_c", 2.79, BASEMENT_FLOOR_Y, -0.80)
		_add_wp_at(hx, pfx + "lab_c", 2.79, BASEMENT_FLOOR_Y, -2.65)
		_add_wp_at(hx, pfx + "lab_cd_aisle", 5.60, BASEMENT_FLOOR_Y, -1.62)
		_add_wp_at(hx, pfx + "door_lab_d", 8.36, BASEMENT_FLOOR_Y, -0.80)
		_add_wp_at(hx, pfx + "lab_d", 8.36, BASEMENT_FLOOR_Y, -2.65)
		_connect(pfx + "bsmt_spine_c2", pfx + "door_lab_c")
		_connect(pfx + "door_lab_c", pfx + "lab_c")
		_connect(pfx + "bsmt_spine_d", pfx + "door_lab_d")
		_connect(pfx + "door_lab_d", pfx + "lab_d")
		_connect(pfx + "lab_c", pfx + "lab_cd_aisle")
		_connect(pfx + "lab_cd_aisle", pfx + "lab_d")


func _add_wp(wp_id: String, lx: float, ly: float, lz: float) -> void:
	_add_wp_at(_hab_x, wp_id, lx, ly, lz)


func _add_wp_at(hx: float, wp_id: String, lx: float, ly: float, lz: float) -> void:
	_add_wp_world(wp_id, hx + lx, ly, lz)


func _add_wp_world(wp_id: String, wx: float, wy: float, wz: float) -> void:
	_waypoints[wp_id] = Vector3(wx, wy, wz)
	_edges[wp_id] = [] as Array[String]


func _connect(a: String, b: String) -> void:
	var ea: Array = _edges[a] as Array
	var eb: Array = _edges[b] as Array
	if not ea.has(b):
		ea.append(b)
	if not eb.has(a):
		eb.append(a)


func _nearest_waypoint(world_pos: Vector3) -> String:
	var best_id: String = "common_center"
	var best_d2: float = 1e18
	for wp_id in _waypoints.keys():
		var d2: float = world_pos.distance_squared_to(_waypoints[wp_id] as Vector3)
		if d2 < best_d2:
			best_d2 = d2
			best_id = str(wp_id)
	return best_id


func _find_path(start_wp: String, goal_wp: String) -> Array[String]:
	if start_wp == goal_wp:
		return [goal_wp]
	var queue: Array[String] = [start_wp]
	var came_from: Dictionary = {start_wp: ""}
	var head: int = 0
	while head < queue.size():
		var cur: String = queue[head]
		head += 1
		if cur == goal_wp:
			break
		var nbrs: Array = _edges[cur] as Array
		for nxt in nbrs:
			var n_str: String = str(nxt)
			if not came_from.has(n_str):
				came_from[n_str] = cur
				queue.append(n_str)
	if not came_from.has(goal_wp):
		return [goal_wp]
	var rev: Array[String] = []
	var step: String = goal_wp
	while step != "":
		rev.append(step)
		step = str(came_from[step])
	rev.reverse()
	return rev


# ---------------------------------------------------------------------------
# ZERO-RIGGING FLOATING T-POSE PLACEHOLDER BUILDER (ALL 11 CREW)
# ---------------------------------------------------------------------------

func _spawn_crew_placeholders() -> void:
	_crew_state.clear()
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var crew_root := Node3D.new()
		crew_root.name = "CrewTPose_%s" % cid.capitalize()
		add_child(crew_root)

		var body_mat := StandardMaterial3D.new()
		body_mat.albedo_color = def["color"] as Color
		body_mat.roughness = 0.65

		var accent_mat := StandardMaterial3D.new()
		accent_mat.albedo_color = def["accent"] as Color
		accent_mat.roughness = 0.58

		# 1. Head sphere (y = 1.63 m)
		var head_m := SphereMesh.new()
		head_m.radius = 0.115
		head_m.height = 0.23
		head_m.radial_segments = 12
		head_m.rings = 8
		var head_mi := MeshInstance3D.new()
		head_mi.mesh = head_m
		head_mi.position = Vector3(0.0, 1.63, 0.0)
		head_mi.material_override = body_mat
		head_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		crew_root.add_child(head_mi)

		# 2. Facing visor dot on -Z front
		_add_prim_box(crew_root, Vector3(0.14, 0.05, 0.05), Vector3(0.0, 1.64, -0.105), accent_mat)
		# 3. Torso
		_add_prim_box(crew_root, Vector3(0.36, 0.56, 0.20), Vector3(0.0, 1.20, 0.0), body_mat)
		# 4. Chest accent stripe
		_add_prim_box(crew_root, Vector3(0.37, 0.10, 0.21), Vector3(0.0, 1.32, 0.0), accent_mat)
		# 5. Outstretched T-pose arms bar (1.46 m wingspan)
		_add_prim_box(crew_root, Vector3(1.46, 0.10, 0.10), Vector3(0.0, 1.39, 0.0), body_mat)
		# 6-7. Floating legs
		_add_prim_box(crew_root, Vector3(0.12, 0.72, 0.13), Vector3(-0.10, 0.50, 0.0), accent_mat)
		_add_prim_box(crew_root, Vector3(0.12, 0.72, 0.13), Vector3(0.10, 0.50, 0.0), accent_mat)

		# Overhead billboarded Label3D
		var lbl := Label3D.new()
		lbl.name = "StatusLabel"
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.font_size = 34
		lbl.pixel_size = 0.0045
		lbl.outline_size = 8
		lbl.modulate = Color(0.96, 0.97, 0.98)
		lbl.position = Vector3(0.0, 2.02, 0.0)
		lbl.text = "%s\nInitializing" % str(def["name"])
		crew_root.add_child(lbl)

		# Carryable personal prop sockets (Director Note #3: mug/thermos, field tablet, Mateo's acoustic guitar!)
		var prop_right := Node3D.new()
		prop_right.name = "CarryPropRight"
		prop_right.position = Vector3(0.76, 1.36, -0.06)
		crew_root.add_child(prop_right)

		var prop_mug := Node3D.new()
		prop_mug.name = "CarryMug"
		prop_mug.visible = false
		prop_right.add_child(prop_mug)
		var mug_mat := StandardMaterial3D.new()
		mug_mat.albedo_color = Color(0.72, 0.76, 0.80) if cid == "cal" else Color(0.84, 0.44, 0.24)
		mug_mat.metallic = 0.75 if cid == "cal" else 0.05
		mug_mat.roughness = 0.30
		var mug_h := 0.22 if cid == "cal" else 0.11 # Cal carries his tall stainless thermos!
		var mug_cm := CylinderMesh.new()
		mug_cm.top_radius = 0.042
		mug_cm.bottom_radius = 0.040
		mug_cm.height = mug_h
		var mug_mi := MeshInstance3D.new()
		mug_mi.mesh = mug_cm
		mug_mi.material_override = mug_mat
		mug_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		prop_mug.add_child(mug_mi)

		var prop_tab := Node3D.new()
		prop_tab.name = "CarryTablet"
		prop_tab.visible = false
		prop_right.add_child(prop_tab)
		var tab_m := StandardMaterial3D.new()
		tab_m.albedo_color = Color(0.14, 0.16, 0.20)
		tab_m.roughness = 0.40
		var tab_scr := StandardMaterial3D.new()
		tab_scr.albedo_color = Color(0.14, 0.32, 0.42)
		tab_scr.emission_enabled = true
		tab_scr.emission = Color(0.24, 0.76, 0.90)
		tab_scr.emission_energy_multiplier = 0.85
		_add_prim_box(prop_tab, Vector3(0.024, 0.28, 0.21), Vector3.ZERO, tab_m)
		_add_prim_box(prop_tab, Vector3(0.008, 0.23, 0.17), Vector3(-0.014, 0.0, 0.0), tab_scr)

		var prop_gtr: Node3D = null
		if cid == "mateo":
			var prop_back := Node3D.new()
			prop_back.name = "CarryPropBack"
			prop_back.position = Vector3(0.02, 1.18, 0.17)
			prop_back.rotation_degrees = Vector3(0.0, 0.0, -24.0)
			crew_root.add_child(prop_back)
			prop_gtr = Node3D.new()
			prop_gtr.name = "CarryGuitar"
			prop_gtr.visible = false
			prop_back.add_child(prop_gtr)
			var gtr_wood := StandardMaterial3D.new()
			gtr_wood.albedo_color = Color(0.68, 0.46, 0.26)
			gtr_wood.roughness = 0.45
			var gtr_neck := StandardMaterial3D.new()
			gtr_neck.albedo_color = Color(0.16, 0.14, 0.13)
			gtr_neck.roughness = 0.55
			_add_prim_box(prop_gtr, Vector3(0.32, 0.42, 0.09), Vector3(0.0, -0.14, 0.0), gtr_wood)
			_add_prim_box(prop_gtr, Vector3(0.055, 0.48, 0.028), Vector3(0.0, 0.28, 0.0), gtr_neck)

		var start_wp: String = str(def["berth_wp"])
		crew_root.position = _waypoints[start_wp] as Vector3
		_crew_state[cid] = {
			"node": crew_root,
			"label": lbl,
			"current_wp": start_wp,
			"target_wp": start_wp,
			"path": [] as Array[String],
			"activity": "Initializing",
			"room_key": "",
			"is_awake": false,
			"carried_prop": "",
			"prop_mug": prop_mug,
			"prop_tablet": prop_tab,
			"prop_guitar": prop_gtr,
		}


func _add_prim_box(parent: Node3D, sz: Vector3, pos: Vector3, mat: Material) -> void:
	var bm := BoxMesh.new()
	bm.size = sz
	var mi := MeshInstance3D.new()
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)


# ---------------------------------------------------------------------------
# MARS CLOCK RESOLUTION
# ---------------------------------------------------------------------------

func _resolve_wave2_controller() -> Node:
	if _wave2_ctrl != null and is_instance_valid(_wave2_ctrl):
		return _wave2_ctrl
	if is_inside_tree():
		var list: Array = get_tree().get_nodes_in_group("wave2_construction_controller")
		if not list.is_empty():
			_wave2_ctrl = list[0] as Node
			return _wave2_ctrl
	return null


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


func _get_current_time() -> Dictionary:
	if debug_time_override_active:
		return {
			"sol": debug_sol,
			"minutes": debug_minutes_in_sol,
			"sol_length": SOL_LENGTH_FALLBACK,
		}
	var clk: Node = _resolve_mars_clock()
	if clk != null:
		return {
			"sol": int(clk.get("sol")),
			"minutes": float(clk.get("minutes_in_sol")),
			"sol_length": float(clk.get("sol_length_minutes")),
		}
	return {
		"sol": 1,
		"minutes": 540.0,
		"sol_length": SOL_LENGTH_FALLBACK,
	}
