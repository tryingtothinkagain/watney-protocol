class_name Hab1CrewRoutines
extends Node3D
## Deep Low-CPU Living Crew Routines (H1 + H2 + H3 + Brick Tunnels) with
## Articulated Intention-Readable Humanoid Puppets (ArticulatedCrewPuppet),
## realistic hygiene/meal dwell, multi-station specialist shifts, D-034 living-room
## interactions, emergent micro-social chats, SPE storm-shelter reaction, and
## occupancy-aware virtual/rendered room lighting feed.
##
## Preserves 100% backward compatibility with class_name Hab1CrewRoutines, node name
## "Hab1CrewRoutines", group "hab1_crew_routines", H1 waypoint IDs, CrewTPose_* avatar
## node names (for HydroLabManager clickable NPC dialogue & walk_camera hover outline),
## Block 2 Stage 5/6 coordination, and all existing tests.
##
## Roster (11 Non-Player Crewmembers — Player's H2 B-03+B-04 Executive Agronomy Suite & H2 Berth 4 strictly reserved!):
##   H1 (x = -30): Nadya Koroleva, Cal MacLeod, Mateo Delgado, Dr. Samira Al-Mansoor
##   H2 (x =   0): Dr. Keiko Takahashi, Dr. Tessa Lindholm, Dr. Kwame Mensah
##   H3 (x = +30): Dr. Elena Reyes, Dr. Lukas Weber, Owen "Ollie" Halvorsen, Lin Mei-Hua "Mei"

const PuppetScript := preload("res://scripts/npc/articulated_crew_puppet.gd")

const WALK_SPEED_REAL_MPS: float = 1.25
const SNAP_JUMP_THRESHOLD_MIN: float = 45.0
const LIVING_FLOOR_Y: float = 0.19
const BASEMENT_FLOOR_Y: float = -2.68
const SOL_LENGTH_FALLBACK: float = 1477.0
const DECISION_TICK_SEC: float = 0.25 # 4 Hz staggered decision/occupancy/social tick
const MICRO_CHAT_DIST_SQ: float = 2.2 * 2.2
const MICRO_CHAT_COOLDOWN_SEC: float = 60.0
const PLAYER_GLANCE_DIST_SQ: float = 4.6 * 4.6

const CREW_DEFS: Array[Dictionary] = [
	# --- HAB 1 (x = -30.0 m) — Meridian Site Services (Wave 1) ---
	{
		"id": "nadya",
		"name": "Nadya",
		"full_name": "Nadya Koroleva",
		"hab": "H1",
		"hab_slot": 0,
		"color": Color(0.84, 0.36, 0.14), # Burnt-Orange
		"accent": Color(0.32, 0.14, 0.06),
		"wake_base_min": 325.0, # 05:25
		"bed_base_min": 1315.0, # 21:55
		"berth_wp": "berth_nadya",
		"galley_wp": "galley_seat_0",
		"shift1_wp": "bsmt_noc_2",
		"shift1_lbl": "NOC Rig 2 (Ops)",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "bsmt_fab",
		"shift2_lbl": "Fab & Nozzle Shop",
		"shift2_pose": PuppetScript.POSE_WORK_CNC,
	},
	{
		"id": "cal",
		"name": "Cal",
		"full_name": "Callum MacLeod",
		"hab": "H1",
		"hab_slot": 1,
		"color": Color(0.24, 0.48, 0.74), # Steel-Blue
		"accent": Color(0.12, 0.24, 0.40),
		"wake_base_min": 345.0, # 05:45
		"bed_base_min": 1335.0, # 22:15
		"berth_wp": "berth_cal",
		"galley_wp": "galley_seat_1",
		"shift1_wp": "bsmt_noc_1",
		"shift1_lbl": "NOC Rig 1 (Teleops)",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "bsmt_util_e",
		"shift2_lbl": "B-02 Power/Utilities",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
	},
	{
		"id": "mateo",
		"name": "Mateo",
		"full_name": "Mateo Delgado",
		"hab": "H1",
		"hab_slot": 2,
		"color": Color(0.18, 0.64, 0.56), # Teal-Green
		"accent": Color(0.08, 0.32, 0.28),
		"wake_base_min": 360.0, # 06:00
		"bed_base_min": 1355.0, # 22:35
		"berth_wp": "berth_mateo",
		"galley_wp": "galley_seat_2",
		"shift1_wp": "bsmt_util_w",
		"shift1_lbl": "B-02 ISRU Utilities",
		"shift1_pose": PuppetScript.POSE_WORK_BENCH,
		"shift2_wp": "bsmt_util_w",
		"shift2_lbl": "B-02 Spares & ECLSS",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
	},
	{
		"id": "samira",
		"name": "Dr. Samira",
		"full_name": "Dr. Samira Al-Mansoor",
		"hab": "H1",
		"hab_slot": 3,
		"color": Color(0.92, 0.91, 0.89), # Medical-White
		"accent": Color(0.76, 0.14, 0.16), # Crimson medical band
		"wake_base_min": 335.0, # 05:35
		"bed_base_min": 1305.0, # 21:45
		"berth_wp": "berth_samira",
		"galley_wp": "galley_seat_3",
		"shift1_wp": "bsmt_med",
		"shift1_lbl": "Medbay M-01",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "bsmt_med_bench",
		"shift2_lbl": "Medbay Assay Bench",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
	},
	# --- HAB 2 (x = 0.0 m) — Life Sciences & Geology (Wave 2; Player owns H2 Berth 4 & H2 B-03+B-04 Executive Suite!) ---
	{
		"id": "keiko",
		"name": "Dr. Keiko",
		"full_name": "Dr. Keiko Takahashi",
		"hab": "H2_PLAYER",
		"hab_slot": 0,
		"color": Color(0.22, 0.58, 0.36), # Botanical Emerald
		"accent": Color(0.10, 0.28, 0.18),
		"wake_base_min": 340.0, # 05:40
		"bed_base_min": 1320.0, # 22:00
		"berth_wp": "h2_berth_keiko",
		"galley_wp": "h2_galley_seat_0",
		"shift1_wp": "h2_lab_a",
		"shift1_lbl": "H2 B-01 SynBio/DMM",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "h2_lab_a",
		"shift2_lbl": "H2 B-01 Bio-ECLSS",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
	},
	{
		"id": "tessa",
		"name": "Dr. Tessa",
		"full_name": "Dr. Tessa Lindholm",
		"hab": "H2_PLAYER",
		"hab_slot": 1,
		"color": Color(0.30, 0.62, 0.72), # Nordic Ice-Teal
		"accent": Color(0.14, 0.32, 0.40),
		"wake_base_min": 355.0, # 05:55
		"bed_base_min": 1330.0, # 22:10
		"berth_wp": "h2_berth_tessa",
		"galley_wp": "h2_galley_seat_1",
		"shift1_wp": "h2_lab_b",
		"shift1_lbl": "H2 B-02 Geochem Assay",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "h2_lab_b",
		"shift2_lbl": "H2 B-02 ICP Lab",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
	},
	{
		"id": "kwame",
		"name": "Dr. Kwame",
		"full_name": "Dr. Kwame Mensah",
		"hab": "H2_PLAYER",
		"hab_slot": 2,
		"color": Color(0.76, 0.50, 0.22), # Ochre Basalt
		"accent": Color(0.36, 0.22, 0.08),
		"wake_base_min": 370.0, # 06:10
		"bed_base_min": 1350.0, # 22:30
		"berth_wp": "h2_berth_kwame",
		"galley_wp": "h2_galley_seat_2",
		"shift1_wp": "h2_lab_n01",
		"shift1_lbl": "H2 N-01 Petrology Lab",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "h2_lab_n01",
		"shift2_lbl": "H2 N-01 Core Samples",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
	},
	# --- HAB 3 (x = +30.0 m) — Applied Frontier Engineering (Wave 2) ---
	{
		"id": "elena",
		"name": "Dr. Elena",
		"full_name": "Dr. Elena Reyes",
		"hab": "H3",
		"hab_slot": 0,
		"color": Color(0.64, 0.38, 0.68), # Coral Violet
		"accent": Color(0.32, 0.16, 0.36),
		"wake_base_min": 350.0, # 05:50
		"bed_base_min": 1325.0, # 22:05
		"berth_wp": "h3_berth_elena",
		"galley_wp": "h3_galley_seat_0",
		"shift1_wp": "h3_lab_n01",
		"shift1_lbl": "H3 N-01 Human Factors",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "h3_lab_n01",
		"shift2_lbl": "H3 N-01 Psych/Sleep",
		"shift2_pose": PuppetScript.POSE_SIT_DESK,
	},
	{
		"id": "lukas",
		"name": "Dr. Lukas",
		"full_name": "Dr. Lukas Weber",
		"hab": "H3",
		"hab_slot": 1,
		"color": Color(0.36, 0.46, 0.62), # Arctic Slate
		"accent": Color(0.16, 0.22, 0.32),
		"wake_base_min": 330.0, # 05:30
		"bed_base_min": 1310.0, # 21:50
		"berth_wp": "h3_berth_lukas",
		"galley_wp": "h3_galley_seat_1",
		"shift1_wp": "h3_lab_a",
		"shift1_lbl": "H3 B-01 Geophysics/GPR",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "h3_lab_a",
		"shift2_lbl": "H3 B-01 Space Weather",
		"shift2_pose": PuppetScript.POSE_SIT_DESK,
	},
	{
		"id": "mei",
		"name": "Mei",
		"full_name": "Lin Mei-Hua",
		"hab": "H3",
		"hab_slot": 2,
		"color": Color(0.80, 0.38, 0.26), # Kiln Terracotta
		"accent": Color(0.40, 0.16, 0.10),
		"wake_base_min": 380.0, # 06:20
		"bed_base_min": 1365.0, # 22:45
		"berth_wp": "h3_berth_mei",
		"galley_wp": "h3_galley_seat_2",
		"shift1_wp": "h3_lab_c",
		"shift1_lbl": "H3 B-03/04 Basalt Kiln",
		"shift1_pose": PuppetScript.POSE_WORK_KILN,
		"shift2_wp": "h3_lab_d",
		"shift2_lbl": "H3 B-03/04 Annealing Hall",
		"shift2_pose": PuppetScript.POSE_WORK_KILN,
	},
	{
		"id": "ollie",
		"name": "Ollie",
		"full_name": "Owen Halvorsen",
		"hab": "H3",
		"hab_slot": 3,
		"color": Color(0.46, 0.56, 0.52), # Industrial Titanium
		"accent": Color(0.22, 0.28, 0.26),
		"wake_base_min": 395.0, # 06:35
		"bed_base_min": 1380.0, # 23:00
		"berth_wp": "h3_berth_ollie",
		"galley_wp": "h3_galley_seat_3",
		"shift1_wp": "h3_lab_b",
		"shift1_lbl": "H3 B-02 Suits/Robotics",
		"shift1_pose": PuppetScript.POSE_WORK_BENCH,
		"shift2_wp": "h3_lab_b",
		"shift2_lbl": "H3 B-02 SMD & Controls",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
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
var _economy_obj: Object = null
var _waypoints: Dictionary = {}  # String -> Vector3 (world space)
var _wp_facing: Dictionary = {}  # String -> float (world yaw radians, -Z forward)
var _edges: Dictionary = {}      # String -> Array[String]
var _path_cache: Dictionary = {} # "start>goal" -> Array[String]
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

# Staggered low-CPU decision / social / SPE timer state
var _decision_accum: float = 0.0
var _sim_real_clock: float = 0.0
var _pair_chat_cooldowns: Dictionary = {} # "a|b" -> float (next allowed real clock)
var _cached_player_cam_pos: Vector3 = Vector3.INF
var _cached_spe_active: bool = false

# Optional overrides for deterministic headless testing without mutating MarsClock / MartianEconomy
var debug_time_override_active: bool = false
var debug_sol: int = 1
var debug_minutes_in_sol: float = 540.0
var debug_spe_shelter_override: int = -1 # -1 = auto from MartianEconomy, 0 = off, 1 = active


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


func set_spe_shelter_override(mode: int) -> void:
	debug_spe_shelter_override = mode
	_decision_accum = DECISION_TICK_SEC


func step_real(delta_real: float) -> void:
	if _crew_state.is_empty():
		return
	var dt: float = maxf(0.0, delta_real)
	_sim_real_clock += dt

	var tm: Dictionary = _get_current_time()
	var sol_idx: int = int(tm["sol"])
	var min_in_sol: float = float(tm["minutes"])
	var sol_len: float = float(tm["sol_length"])
	var time_scale: float = float(tm.get("time_scale", 3.3))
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

	_decision_accum += dt
	var run_decision_tick: bool = is_discrete_skip or dt <= 0.0 or _decision_accum >= DECISION_TICK_SEC
	if run_decision_tick:
		_decision_accum = 0.0
		_cached_spe_active = _query_spe_shelter_active()
		_cached_player_cam_pos = _sample_player_camera_pos()

	# D-033 Stage 5/6 Block 2 Interior Crew Coordination (evaluated on decision tick)
	var b2_mode_lbl: String = ""
	var b2_hab_name: String = ""
	if run_decision_tick:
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

	var treadmill_busy: bool = false
	var bike_busy: bool = false
	var awake_occ: Dictionary = {}
	var any_arrived_this_frame: bool = false

	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var cs: Dictionary = _crew_state[cid]
		var puppet: PuppetScript = cs["puppet"] as PuppetScript
		var node: Node3D = cs["node"] as Node3D

		if is_discrete_skip:
			cs["force_walk"] = false
			cs["chat_timer"] = 0.0
			cs["chat_partner"] = ""

		if run_decision_tick:
			var entry: Dictionary = _query_activity_for_minute(_cached_schedule, cid, min_in_sol)
			var target_wp: String = str(entry["wp"])
			var act_label: String = str(entry["label"])
			var station_pose: String = str(entry.get("pose", PuppetScript.POSE_IDLE))
			var entry_prop: String = str(entry.get("prop", ""))

			# SPE Solar-Storm Shelter Override: awake crew immediately shelter downstairs in their hab's Storm Haven!
			var is_sched_sleep: bool = (act_label == "Sleeping")
			if _cached_spe_active and not is_sched_sleep and not bool(cs.get("force_walk", false)):
				var hab_str: String = str(def["hab"])
				var slot_i: int = int(def.get("hab_slot", 0)) % 4
				target_wp = _hab_wp(hab_str, "storm_haven_%d" % slot_i)
				act_label = "SPE Storm Shelter"
				station_pose = PuppetScript.POSE_SIT_SOFA if (slot_i % 2 == 0) else PuppetScript.POSE_CHAT
				entry_prop = "tablet"

			var deployed_to_block2: bool = (
				not b2_mode_lbl.is_empty()
				and not _cached_spe_active
				and str(def["hab"]) == "H1"
				and min_in_sol >= 450.0 and min_in_sol < 1080.0
				and act_label != "Sleeping" and act_label != "Breakfast" and act_label != "Lunch"
				and not act_label.begins_with("Morning Hygiene") and not act_label.begins_with("Morning Coffee")
			)
			if deployed_to_block2:
				act_label = "%s (%s)" % [b2_mode_lbl, b2_hab_name]
				station_pose = PuppetScript.POSE_SWEEP if b2_mode_lbl == "Block 2 Cleanout" else PuppetScript.POSE_CARRY_BOX
				entry_prop = "broom" if b2_mode_lbl == "Block 2 Cleanout" else "box"
			cs["deployed_to_block2"] = deployed_to_block2
			node.visible = not deployed_to_block2

			cs["activity"] = act_label
			cs["station_pose"] = station_pose
			cs["entry_prop"] = entry_prop

			if is_discrete_skip:
				var target_pos: Vector3 = _waypoints[target_wp] as Vector3
				node.position = target_pos
				cs["current_wp"] = target_wp
				cs["target_wp"] = target_wp
				cs["path"] = [] as Array[String]
				if _wp_facing.has(target_wp):
					node.rotation.y = float(_wp_facing[target_wp])
			elif not bool(cs.get("force_walk", false)):
				if str(cs["target_wp"]) != target_wp:
					var start_wp: String = _nearest_waypoint(node.position)
					var path_wps: Array[String] = _find_path(start_wp, target_wp)
					cs["target_wp"] = target_wp
					cs["path"] = path_wps
					cs["chat_timer"] = 0.0
					cs["chat_partner"] = ""

		# --- Per-frame lightweight movement & articulated pose update ---
		var deployed_b2: bool = bool(cs.get("deployed_to_block2", false))
		var act_lbl: String = str(cs["activity"])
		var target_wp_cur: String = str(cs["target_wp"])
		var path_arr: Array = cs["path"] as Array
		var chat_timer: float = float(cs.get("chat_timer", 0.0))
		var move_speed: float = 0.0

		if chat_timer > 0.0:
			chat_timer = maxf(0.0, chat_timer - dt)
			cs["chat_timer"] = chat_timer
			if chat_timer <= 0.0:
				cs["chat_partner"] = ""
		elif not is_discrete_skip and not path_arr.is_empty():
			# Advance strictly at WALK_SPEED_REAL_MPS (1.25 m/real-second) on UNSCALED wall-clock delta!
			var budget: float = dt * WALK_SPEED_REAL_MPS
			var moved_dist: float = 0.0
			while budget > 0.00001 and not path_arr.is_empty():
				var next_wp_id: String = str(path_arr[0])
				var next_pos: Vector3 = _waypoints[next_wp_id] as Vector3
				var to_next: Vector3 = next_pos - node.position
				var dist: float = to_next.length()
				if dist <= budget:
					node.position = next_pos
					budget -= dist
					moved_dist += dist
					cs["current_wp"] = next_wp_id
					path_arr.pop_front()
				else:
					var dir: Vector3 = to_next / dist
					node.position += dir * budget
					moved_dist += budget
					var flat_len_sq: float = dir.x * dir.x + dir.z * dir.z
					if flat_len_sq > 0.0001:
						var desired_yaw: float = atan2(-dir.x, -dir.z)
						node.rotation.y = lerp_angle(node.rotation.y, desired_yaw, clampf(dt * 12.0, 0.25, 1.0))
					budget = 0.0
			cs["path"] = path_arr
			if dt > 0.0001:
				move_speed = moved_dist / dt
			if path_arr.is_empty():
				cs["force_walk"] = false
				any_arrived_this_frame = true
		elif not is_discrete_skip and _wp_facing.has(target_wp_cur):
			var goal_yaw: float = float(_wp_facing[target_wp_cur])
			node.rotation.y = lerp_angle(node.rotation.y, goal_yaw, clampf(dt * 8.0, 0.0, 1.0))

		# Resolve active articulated pose & look-at target
		var is_walking: bool = not path_arr.is_empty() and chat_timer <= 0.0
		var is_sleeping: bool = (act_lbl == "Sleeping" and path_arr.is_empty())
		var active_pose: String = PuppetScript.POSE_WALK if is_walking else str(cs.get("station_pose", PuppetScript.POSE_IDLE))
		var look_target: Vector3 = Vector3.INF

		if chat_timer > 0.0:
			active_pose = PuppetScript.POSE_CHAT
			var partner_id: String = str(cs.get("chat_partner", ""))
			if _crew_state.has(partner_id):
				var p_node: Node3D = (_crew_state[partner_id] as Dictionary)["node"] as Node3D
				var to_p: Vector3 = p_node.position - node.position
				if to_p.x * to_p.x + to_p.z * to_p.z > 0.02:
					node.rotation.y = lerp_angle(node.rotation.y, atan2(-to_p.x, -to_p.z), clampf(dt * 9.0, 0.2, 1.0))
				look_target = p_node.position + Vector3(0.0, 1.56, 0.0)
		elif not is_sleeping and active_pose != PuppetScript.POSE_HYGIENE_SHOWER and _cached_player_cam_pos != Vector3.INF:
			if node.position.distance_squared_to(_cached_player_cam_pos) <= PLAYER_GLANCE_DIST_SQ:
				look_target = _cached_player_cam_pos

		if puppet != null and node.visible:
			puppet.set_activity_pose(active_pose, 0.0 if is_discrete_skip else dt, move_speed, look_target)
		cs["pose"] = active_pose

	# Second pass (runs ONLY on 4 Hz decision tick, discrete skip, or arrival -> always complete 11-crew occupancy!)
	if run_decision_tick or any_arrived_this_frame:
		for def in CREW_DEFS:
			var cid: String = str(def["id"])
			var cs: Dictionary = _crew_state[cid]
			var puppet: PuppetScript = cs["puppet"] as PuppetScript
			var node: Node3D = cs["node"] as Node3D
			var deployed_b2: bool = bool(cs.get("deployed_to_block2", false))
			var act_lbl: String = str(cs["activity"])
			var target_wp_cur: String = str(cs["target_wp"])
			var path_arr: Array = cs["path"] as Array
			var chat_timer: float = float(cs.get("chat_timer", 0.0))
			var is_walking: bool = not path_arr.is_empty() and chat_timer <= 0.0
			var is_sleeping: bool = (act_lbl == "Sleeping" and path_arr.is_empty())

			var prop_kind: String = _select_carried_prop(cid, act_lbl, target_wp_cur, is_sleeping, str(cs.get("entry_prop", "")))
			if str(cs.get("carried_prop", "")) != prop_kind:
				cs["carried_prop"] = prop_kind
				if puppet != null:
					puppet.set_carried_prop(prop_kind)

			var display_act: String = act_lbl
			if chat_timer > 0.0 and not str(cs.get("chat_partner_name", "")).is_empty():
				display_act = "Chatting w/ %s" % str(cs["chat_partner_name"])
			elif is_walking:
				display_act = "%s (Walking)" % act_lbl
			if puppet != null:
				puppet.set_status_text("%s\n%s" % [str(def["name"]), display_act])

			# Detect active H1 Countermeasure Gym usage (from ANY hab's crew!)
			if target_wp_cur == "bsmt_gym_treadmill" and node.position.distance_squared_to(_waypoints["bsmt_gym_treadmill"] as Vector3) < 0.7225:
				treadmill_busy = true
			elif target_wp_cur == "bsmt_gym_bike" and node.position.distance_squared_to(_waypoints["bsmt_gym_bike"] as Vector3) < 0.7225:
				bike_busy = true

			# Track live room key & logical awake occupancy (sleeping NPCs NEVER turn lights on!)
			var room_key: String = _classify_world_pos_to_room(node.position)
			cs["room_key"] = room_key if not deployed_b2 else ""
			cs["is_awake"] = not is_sleeping
			if not is_sleeping and not deployed_b2 and not room_key.is_empty():
				awake_occ[room_key] = int(awake_occ.get(room_key, 0)) + 1

		# Emergent micro-social moments (4 Hz, only between passing awake crew in halls/commons!)
		if not is_discrete_skip and not _cached_spe_active and absf(time_scale) <= 30.0:
			_tick_micro_social_encounters()

		# Sync Mateo's H1 B3 wall-mounted guitar cradle visibility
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


func _tick_micro_social_encounters() -> void:
	## Lightweight O(k^2) check only across currently walking crew inside halls/commons (k <= 11).
	var walkers: Array[Dictionary] = []
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var cs: Dictionary = _crew_state[cid]
		if not bool(cs.get("is_awake", false)):
			continue
		if bool(cs.get("deployed_to_block2", false)) or bool(cs.get("force_walk", false)):
			continue
		if float(cs.get("chat_timer", 0.0)) > 0.0:
			continue
		if (cs["path"] as Array).is_empty():
			continue
		var rk: String = str(cs.get("room_key", ""))
		if not (rk.ends_with(":common") or rk.ends_with(":hall_w") or rk.ends_with(":hall_e") or rk.ends_with(":basement_spine")):
			continue
		walkers.append({"id": cid, "name": str(def["name"]), "cs": cs, "pos": (cs["node"] as Node3D).position})

	var n: int = walkers.size()
	if n < 2:
		return
	for i in range(n):
		var wi: Dictionary = walkers[i]
		var csi: Dictionary = wi["cs"] as Dictionary
		if float(csi.get("chat_timer", 0.0)) > 0.0:
			continue
		var pi: Vector3 = wi["pos"] as Vector3
		var id_i: String = str(wi["id"])
		for j in range(i + 1, n):
			var wj: Dictionary = walkers[j]
			var csj: Dictionary = wj["cs"] as Dictionary
			if float(csj.get("chat_timer", 0.0)) > 0.0:
				continue
			var pj: Vector3 = wj["pos"] as Vector3
			if absf(pi.y - pj.y) > 0.8:
				continue
			if pi.distance_squared_to(pj) > MICRO_CHAT_DIST_SQ:
				continue
			var id_j: String = str(wj["id"])
			var pair_key: String = ("%s|%s" % [id_i, id_j]) if id_i < id_j else ("%s|%s" % [id_j, id_i])
			if float(_pair_chat_cooldowns.get(pair_key, -999.0)) > _sim_real_clock:
				continue
			var chat_dur: float = 3.6 + float((_hash_u32(int(_sim_real_clock), i * 17 + j, 409) % 140)) * 0.01
			_pair_chat_cooldowns[pair_key] = _sim_real_clock + MICRO_CHAT_COOLDOWN_SEC
			csi["chat_timer"] = chat_dur
			csi["chat_partner"] = id_j
			csi["chat_partner_name"] = str(wj["name"])
			csj["chat_timer"] = chat_dur
			csj["chat_partner"] = id_i
			csj["chat_partner_name"] = str(wi["name"])
			var pi_p: PuppetScript = csi["puppet"] as PuppetScript
			var pj_p: PuppetScript = csj["puppet"] as PuppetScript
			if pi_p != null:
				pi_p.set_status_text("%s\nChatting w/ %s" % [str(wi["name"]), str(wj["name"])])
			if pj_p != null:
				pj_p.set_status_text("%s\nChatting w/ %s" % [str(wj["name"]), str(wi["name"])])
			break


func _snap_all_to_current_time() -> void:
	_has_last_time = false
	_last_occ_sig = "__force__"
	_decision_accum = DECISION_TICK_SEC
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


func get_crew_pose(crew_id: String) -> String:
	if _crew_state.has(crew_id):
		return str((_crew_state[crew_id] as Dictionary).get("pose", PuppetScript.POSE_IDLE))
	return PuppetScript.POSE_IDLE


static func _select_carried_prop(cid: String, act_label: String, target_wp: String, is_sleeping: bool, explicit_prop: String = "") -> String:
	if is_sleeping:
		return ""
	if act_label.begins_with("Morning Hygiene") or act_label == "Evening Hygiene" or act_label.begins_with("H1 Gym") or act_label == "Wind Down":
		return ""
	if not explicit_prop.is_empty():
		return explicit_prop
	# Mateo's travel acoustic guitar leaves his H1 B3 wall cradle whenever he heads to H1 Lounge rec!
	if cid == "mateo" and (
		act_label == "Lounge TV / Movie"
		or act_label == "Playing Cards"
		or act_label == "Acoustic Guitar Jam"
		or target_wp.begins_with("lounge_")
	):
		return "guitar"
	# Personal mug / Cal's thermos for coffee, breakfast, lunch & dinner
	if act_label.begins_with("Morning Coffee") or act_label == "Breakfast" or act_label == "Lunch" or act_label == "Dinner" or act_label.contains("Coffee"):
		return "mug"
	# Field clipboard / glowing datapad during lab shifts, NOC ops & cross-hab inspection rounds
	if act_label != "Reading" and act_label != "Lounge TV / Movie" and not act_label.begins_with("Playing Cards") and not act_label.begins_with("Game Night"):
		return "tablet"
	return ""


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
	cs["force_walk"] = true
	cs["chat_timer"] = 0.0
	cs["chat_partner"] = ""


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


static func _blk(s: float, e: float, wp: String, lbl: String, pose: String, prop: String = "") -> Dictionary:
	return {"start": s, "end": e, "wp": wp, "label": lbl, "pose": pose, "prop": prop}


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

	# Occupancy-aware morning hygiene per hab (2 pods: HYG W & HYG E).
	# Realistic 14-18 sim-minute dwell split cleanly into Shower (8-11 min) + Vanity (6-7 min)!
	var morning_hyg: Dictionary = {}
	for hab_key in wake_order_by_hab.keys():
		var hab: String = str(hab_key)
		var arr: Array = wake_order_by_hab[hab] as Array
		arr.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["wake"]) < float(b["wake"]))
		var pod_free_at: Array[float] = [0.0, 0.0]
		var pod_tags: Array[String] = ["hyg_w", "hyg_e"]
		for item in arr:
			var cid: String = str(item["id"])
			var cidx: int = int(item["idx"])
			var w: float = float(item["wake"])
			var chosen_pod: int = 0 if pod_free_at[0] <= pod_free_at[1] else 1
			var start_hyg: float = maxf(w, pod_free_at[chosen_pod])
			var had_coffee_wait: bool = (start_hyg > w + 0.5)
			var shower_dur: float = 8.0 + _rand_unit(sol_index, cidx, 121) * 3.0 # 8..11 min
			var vanity_dur: float = 6.0 + _rand_unit(sol_index, cidx, 131) * 1.5 # 6..7.5 min
			var total_dur: float = shower_dur + vanity_dur                       # 14..18.5 min
			pod_free_at[chosen_pod] = start_hyg + total_dur
			var ptag: String = pod_tags[chosen_pod]
			morning_hyg[cid] = {
				"wait_coffee": had_coffee_wait,
				"hyg_start": start_hyg,
				"shower_end": start_hyg + shower_dur,
				"hyg_end": start_hyg + total_dur,
				"shower_wp": _hab_wp(hab, ptag + "_shower"),
				"vanity_wp": _hab_wp(hab, ptag + "_vanity"),
			}

	# Evening Recreation (19:15 - 21:30 = 1155..1290 min) across all 11 crew
	var rec_summary: Dictionary = compute_evening_rec(sol_index)
	var rec_assign: Dictionary = rec_summary["assignments"] as Dictionary
	var gym_slots: Dictionary = rec_summary["gym_slots"] as Dictionary

	# Occupancy-aware evening hygiene per hab (6-8 min face wash / brushing teeth at vanity!)
	var eve_pod_free_by_hab: Dictionary = {
		"H1": [1290.0, 1290.0],
		"H2_PLAYER": [1290.0, 1290.0],
		"H3": [1290.0, 1290.0],
	}
	var schedules: Dictionary = {}

	# Deterministic afternoon cross-hab collaboration selector (14:30 - 16:15 = 870..975 min)
	var collab_mode: int = _hash_u32(sol_index, 99, 911) % 3
	var h3_game_slot: int = 0

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var hab: String = str(def["hab"])
		var w_min: float = float(wake_mins[cid])
		var mh: Dictionary = morning_hyg[cid] as Dictionary
		var hyg_start: float = float(mh["hyg_start"])
		var shower_end: float = float(mh["shower_end"])
		var hyg_end: float = float(mh["hyg_end"])
		var bfast_dur: float = 24.0 + _rand_unit(sol_index, idx, 151) * 5.0 # 24..29 min seated breakfast
		var bfast_end: float = hyg_end + bfast_dur

		var lunch_start: float = 716.0 + (_rand_unit(sol_index, idx, 202) * 20.0 - 10.0) # ~706..726
		var lunch_dur: float = 28.0 + _rand_unit(sol_index, idx, 212) * 6.0              # 28..34 min (covers 735.0!)
		var lunch_end: float = lunch_start + lunch_dur
		var dinner_start: float = 1088.0 + (_rand_unit(sol_index, idx, 303) * 14.0 - 7.0)
		var dinner_end: float = 1150.0

		# --- Multi-Station Specialist Workday Loop (45-90 sim-min blocks!) ---
		# Morning A (bfast_end..585) strictly holds home bay (passes Sol 1 540.0 assertions!).
		# Morning B (585..lunch_start) cycles to specialist secondary station / D-034 living feature!
		# Afternoon A (lunch_end..870) holds Afternoon primary bay (passes Sol 1 800.0 Nadya shop assertion!).
		# Afternoon B (870..975) runs cross-hab collaborations / specialist rounds (covers Sol 1..3 910.0!).
		# Afternoon C (975..dinner_start) wraps shift at primary/finishing station.
		var shift_blocks: Array[Dictionary] = _build_specialist_work_blocks(
			def, cid, sol_index, collab_mode, bfast_end, lunch_start, lunch_end, dinner_start
		)

		# --- Evening Recreation (1155..1290) ---
		var rec_type: String = str(rec_assign[cid])
		var rec_wp: String = str(def["berth_wp"])
		var rec_lbl: String = "Reading"
		var rec_pose: String = PuppetScript.POSE_SIT_SOFA
		var rec_prop: String = ""
		if rec_type == "GYM":
			var slot_i: int = int(gym_slots.get(cid, 0))
			rec_wp = "bsmt_gym_treadmill" if slot_i == 0 else "bsmt_gym_bike"
			rec_lbl = "H1 Gym (Treadmill)" if slot_i == 0 else "H1 Gym (Cycle)"
			rec_pose = PuppetScript.POSE_GYM_TREADMILL if slot_i == 0 else PuppetScript.POSE_GYM_BIKE
		elif rec_type == "CARDS":
			if hab == "H3":
				# D-034 H3 Game Night gathers 2-4 crew around Elena's behind-couch Euro board-game table!
				rec_wp = "h3_game_seat_%d" % (h3_game_slot % 4)
				h3_game_slot += 1
				rec_lbl = "Game Night (Euro Table)"
				rec_pose = PuppetScript.POSE_SIT_GAME
			else:
				rec_wp = str(def["galley_wp"])
				rec_lbl = "Playing Cards"
				rec_pose = PuppetScript.POSE_SIT_GAME
				if cid == "mateo":
					rec_prop = "guitar"
		elif rec_type == "TV_MOVIES":
			rec_wp = _hab_wp(hab, "lounge_tv_1" if (idx % 2 == 0) else "lounge_tv_2")
			if cid == "mateo":
				rec_lbl = "Acoustic Guitar Jam"
				rec_pose = PuppetScript.POSE_PLAY_GUITAR
				rec_prop = "guitar"
			else:
				rec_lbl = "Lounge TV / Movie"
				rec_pose = PuppetScript.POSE_SIT_SOFA
				rec_prop = "mug" if (idx % 3 == 0) else ""
		else:
			if cid == "ollie" and _rand_unit(sol_index, idx, 408) < 0.45:
				rec_wp = "h3_ollie_nas"
				rec_lbl = "ARCADIA-NAS Archive"
				rec_pose = PuppetScript.POSE_WORK_BENCH
			elif cid == "keiko" and _rand_unit(sol_index, idx, 409) < 0.45:
				rec_wp = "h2_keiko_terrarium"
				rec_lbl = "Tending Moss Terrarium"
				rec_pose = PuppetScript.POSE_WORK_BENCH
			else:
				rec_wp = (str(def["berth_wp"]) + "_side") if (_rand_unit(sol_index, idx, 404) < 0.55) else _hab_wp(hab, "lounge_read")
				rec_lbl = "Reading"
				rec_pose = PuppetScript.POSE_SIT_SOFA

		# --- Evening Hygiene (6-8 sim-min dwell at vanity mirror) ---
		var eve_pods: Array = eve_pod_free_by_hab[hab] as Array
		var eve_pod: int = 0 if float(eve_pods[0]) <= float(eve_pods[1]) else 1
		var bed_target: float = float(def["bed_base_min"]) + (_rand_unit(sol_index, idx, 505) * 20.0 - 10.0)
		var eve_hyg_dur: float = 6.0 + _rand_unit(sol_index, idx, 515) * 2.5 # 6.0..8.5 min
		var eve_hyg_start: float = maxf(1290.0, maxf(bed_target - 14.0, float(eve_pods[eve_pod])))
		var eve_hyg_end: float = eve_hyg_start + eve_hyg_dur
		eve_pods[eve_pod] = eve_hyg_end
		var eve_pod_wp: String = _hab_wp(hab, "hyg_w_vanity" if eve_pod == 0 else "hyg_e_vanity")

		var coffee_wp: String = "h2_tessa_coffee" if cid == "tessa" else _hab_wp(hab, "galley_coffee")

		var blocks: Array[Dictionary] = []
		blocks.append(_blk(0.0, w_min, str(def["berth_wp"]), "Sleeping", PuppetScript.POSE_SLEEP_SUPINE))
		if bool(mh["wait_coffee"]):
			blocks.append(_blk(w_min, hyg_start, coffee_wp, "Morning Coffee (HYG Full)", PuppetScript.POSE_IDLE, "mug"))
		blocks.append(_blk(hyg_start, shower_end, str(mh["shower_wp"]), "Morning Hygiene (Shower)", PuppetScript.POSE_HYGIENE_SHOWER))
		blocks.append(_blk(shower_end, hyg_end, str(mh["vanity_wp"]), "Morning Hygiene (Vanity)", PuppetScript.POSE_HYGIENE_VANITY))
		blocks.append(_blk(hyg_end, bfast_end, str(def["galley_wp"]), "Breakfast", PuppetScript.POSE_SIT_DINING, "mug"))

		# Morning work blocks (Morning A + Morning B)
		for wb in shift_blocks:
			if float(wb["end"]) <= lunch_start + 0.01:
				blocks.append(wb)

		blocks.append(_blk(lunch_start, lunch_end, str(def["galley_wp"]), "Lunch", PuppetScript.POSE_SIT_DINING, "mug"))

		# Afternoon work blocks (Afternoon A + Afternoon B + Afternoon C)
		for wb in shift_blocks:
			if float(wb["start"]) >= lunch_end - 0.01:
				blocks.append(wb)

		blocks.append(_blk(dinner_start, dinner_end, str(def["galley_wp"]), "Dinner", PuppetScript.POSE_SIT_DINING, "mug"))
		blocks.append(_blk(dinner_end, 1290.0, rec_wp, rec_lbl, rec_pose, rec_prop))
		blocks.append(_blk(1290.0, eve_hyg_start, str(def["berth_wp"]) + "_side", "Wind Down", PuppetScript.POSE_IDLE))
		blocks.append(_blk(eve_hyg_start, eve_hyg_end, eve_pod_wp, "Evening Hygiene", PuppetScript.POSE_HYGIENE_VANITY))
		blocks.append(_blk(eve_hyg_end, 1600.0, str(def["berth_wp"]), "Sleeping", PuppetScript.POSE_SLEEP_SUPINE))

		schedules[cid] = blocks

	return {
		"sol": sol_index,
		"wake_mins": wake_mins,
		"evening_rec": rec_summary,
		"blocks": schedules,
	}


static func _build_specialist_work_blocks(
	def: Dictionary, cid: String, sol_index: int, collab_mode: int,
	bfast_end: float, lunch_start: float, lunch_end: float, dinner_start: float
) -> Array[Dictionary]:
	## Builds 5 authentic 45-90 sim-minute multi-station specialist work blocks per crewmember!
	## Guarantees Morning A covers Sol 1 09:00 (540.0) in home bay & Afternoon A covers 13:20 (800.0).
	var m_split: float = 590.0 + float(_hash_u32(sol_index, int(def.get("hab_slot", 0)), 613) % 24) # 590..614
	var a_split1: float = 870.0
	var a_split2: float = 975.0
	var s1_wp: String = str(def["shift1_wp"])
	var s1_lbl: String = str(def["shift1_lbl"])
	var s1_pose: String = str(def.get("shift1_pose", PuppetScript.POSE_WORK_BENCH))
	var s2_wp: String = str(def["shift2_wp"])
	var s2_lbl: String = str(def["shift2_lbl"])
	var s2_pose: String = str(def.get("shift2_pose", PuppetScript.POSE_WORK_BENCH))

	var out: Array[Dictionary] = []
	match cid:
		"nadya":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "bsmt_fab", "H1 5-Axis CNC Bay", PuppetScript.POSE_WORK_CNC, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_fab_jig", "H1 Drill & Weld Bench", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode == 0:
				out.append(_blk(a_split1, a_split2, "bsmt_noc_2", "NOC Sync w/ Cal", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "bsmt_fab", "Lavacrete Nozzle Cal", PuppetScript.POSE_WORK_CNC, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"cal":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "bsmt_util_e", "H1 HVDC / UPS Riser", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_noc_1", "NOC SCADA Metering", PuppetScript.POSE_SIT_DESK, "tablet"))
			var cal_riser_wp: String = "h2_bsmt_chx" if (collab_mode % 2 == 0) else "h3_bsmt_ups"
			var cal_riser_lbl: String = "H2 MEP & UPS Check" if (collab_mode % 2 == 0) else "H3 MEP & UPS Check"
			out.append(_blk(a_split1, a_split2, cal_riser_wp, cal_riser_lbl, PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"mateo":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "airlock_console", "H1 Airlock Pressure Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_util_w", "B-02 UPA/OGA Spares", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode != 1:
				out.append(_blk(a_split1, a_split2, "h2_bsmt_chx", "H2 CHX Dehumidifier Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_airlock_console", "H3 Airlock Console Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"samira":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "bsmt_med_bench", "Medbay Assay Bench", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_med", "Flight Surgeon Logs", PuppetScript.POSE_SIT_DESK, "tablet"))
			if collab_mode == 0:
				out.append(_blk(a_split1, a_split2, "h2_common_center", "H2 Crew Wellness Check", PuppetScript.POSE_CHAT, "tablet"))
			elif collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "h3_common_center", "H3 Crew Wellness Check", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "bsmt_gym_rack", "H1 Gym Compliance Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"keiko":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "h2_keiko_terrarium", "H2 Moss Terrarium Check", PuppetScript.POSE_WORK_BENCH))
			out.append(_blk(lunch_end, a_split1, "h2_lab_a", "H2 B-01 Bioreactor", PuppetScript.POSE_WORK_LAB, "tablet"))
			if collab_mode == 0:
				out.append(_blk(a_split1, a_split2, "bsmt_util_w", "H1 Bio-ECLSS Sync", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h2_lab_b", "H2 B-02 Sync w/ Tessa", PuppetScript.POSE_CHAT, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"tessa":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			if sol_index % 2 == 1:
				out.append(_blk(m_split, lunch_start, "h2_tessa_whiteboard", "Checking Produce Board", PuppetScript.POSE_IDLE, "mug"))
			else:
				out.append(_blk(m_split, lunch_start, "h2_tessa_coffee", "H2 Galley Coffee & Sourdough", PuppetScript.POSE_WORK_BENCH, "mug"))
			out.append(_blk(lunch_end, a_split1, "h2_lab_b", "H2 B-02 ICP Lab", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(a_split1, a_split2, "h2_lab_n01", "Core Assay w/ Kwame", PuppetScript.POSE_WORK_LAB, "core"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"kwame":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "core"))
			out.append(_blk(m_split, lunch_start, "h2_kwame_shelf", "H2 Core Display Shelf", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(lunch_end, a_split1, "h2_lab_n01", "H2 N-01 Core Samples", PuppetScript.POSE_WORK_LAB, "core"))
			if collab_mode != 2:
				out.append(_blk(a_split1, a_split2, "h3_lab_c", "Rockwool Sync (H3 Mei)", PuppetScript.POSE_CHAT, "core"))
			else:
				out.append(_blk(a_split1, a_split2, "h2_lab_b", "Basalt Assay (Tessa)", PuppetScript.POSE_CHAT, "core"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "core"))
		"elena":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "h3_lab_n01", "H3 Cortisol & Sleep Logs", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h3_lab_n01", "H3 N-01 Psych/Sleep", PuppetScript.POSE_SIT_DESK, "tablet"))
			if collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "lounge_entry", "H1 Crew Lounge Interview", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h2_lounge_entry", "H2 Crew Lounge Interview", PuppetScript.POSE_CHAT, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"lukas":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "h3_airlock_console", "Met Mast Telemetry Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h3_lab_a", "H3 B-01 Space Weather", PuppetScript.POSE_SIT_DESK, "tablet"))
			if collab_mode != 0:
				out.append(_blk(a_split1, a_split2, "bsmt_noc_1", "H1 NOC Weather Briefing", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_lab_a", "SHARAD Glacier Analysis", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		"mei":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "core"))
			out.append(_blk(m_split, lunch_start, "h3_lab_d", "H3 Potter's Wheel & Glaze", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(lunch_end, a_split1, "h3_lab_c", "H3 Basalt Fiber Spinning", PuppetScript.POSE_WORK_KILN, "core"))
			if collab_mode == 2:
				out.append(_blk(a_split1, a_split2, "h2_lab_b", "Leachate Assay (H2 Tessa)", PuppetScript.POSE_CHAT, "core"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_mei_shelf", "H3 Basalt Ceramics Shelf", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "core"))
		"ollie":
			out.append(_blk(bfast_end, m_split, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split, lunch_start, "h3_airlock_console", "H3 Airlock Suit Docks", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h3_lab_b", "H3 B-02 SMD & Controls", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "bsmt_fab", "H1 Shop Actuator Sync", PuppetScript.POSE_WORK_CNC, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_ollie_nas", "H3 ARCADIA-NAS Console", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
		_:
			out.append(_blk(bfast_end, lunch_start, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(lunch_end, dinner_start, s2_wp, s2_lbl, s2_pose, "tablet"))
	return out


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
# FULL 3-HAB + PRESSURIZED BRICK-TUNNEL WAYPOINT GRAPH & CACHED BFS PATHFINDER
# ---------------------------------------------------------------------------

func _build_waypoint_graph() -> void:
	_waypoints.clear()
	_wp_facing.clear()
	_edges.clear()
	_path_cache.clear()

	var h1_x := _hab_x
	var h2_x := _hab_x + 30.0
	var h3_x := _hab_x + 60.0

	# --- HAB 1 (preserves exact legacy waypoint names!) ---
	_build_hab_living_graph(h1_x, "", ["berth_nadya", "berth_cal", "berth_mateo", "berth_samira"])
	_build_hab_stair_graph(h1_x, "")

	# H1 Basement Spine & Workstations / Gym / Storm Haven
	_add_wp_at(h1_x, "bsmt_spine_fab", -8.36, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_med", -4.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_util", -2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_c", 1.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_noc1", 2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp_at(h1_x, "bsmt_spine_noc2", 8.36, BASEMENT_FLOOR_Y, 0.00)

	# B-01 (SW): Compact NOC / SOC Command Bay
	_add_wp_at(h1_x, "door_noc_b01", -8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_noc_1", -9.52, BASEMENT_FLOOR_Y, -3.18, 0.0)
	_add_wp_at(h1_x, "bsmt_noc_2", -7.08, BASEMENT_FLOOR_Y, -3.18, 0.0)
	# B-02 (South-Center): Outpost Utilities Core
	_add_wp_at(h1_x, "door_util", -2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_util_w", -4.05, BASEMENT_FLOOR_Y, -3.40, 0.0)
	_add_wp_at(h1_x, "bsmt_util_e", -1.55, BASEMENT_FLOOR_Y, -3.40, 0.0)
	# Merged B-03 + B-04 (SE, 44.5 m2): Nadya's Heavy Machine, CNC & Nozzle Shop!
	_add_wp_at(h1_x, "door_fab", 2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_fab", 3.55, BASEMENT_FLOOR_Y, -1.68, 0.0)
	_add_wp_at(h1_x, "door_fab_e", 8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_fab_jig", 7.80, BASEMENT_FLOOR_Y, -2.55, 0.0)
	_add_wp_at(h1_x, "door_med", -4.55, BASEMENT_FLOOR_Y, 0.80)
	_add_wp_at(h1_x, "bsmt_med", -3.65, BASEMENT_FLOOR_Y, 3.60, PI)
	_add_wp_at(h1_x, "bsmt_med_bench", -5.45, BASEMENT_FLOOR_Y, 2.65, PI)
	_add_wp_at(h1_x, "bsmt_gym_entry", 8.36, BASEMENT_FLOOR_Y, 2.50)
	_add_wp_at(h1_x, "bsmt_gym_treadmill", 7.95, BASEMENT_FLOOR_Y, 4.54, PI)
	_add_wp_at(h1_x, "bsmt_gym_bike", 9.35, BASEMENT_FLOOR_Y, 4.58, PI)
	_add_wp_at(h1_x, "bsmt_gym_rack", 10.12, BASEMENT_FLOOR_Y, 3.95, -PI * 0.5)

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
	_build_storm_haven_graph(h1_x, "", "bsmt_spine_fab")

	# --- HAB 2 (x = 0.0 m; H2 Berth 4 & ENTIRE H2 B-03+B-04 Player Executive Suite STRICTLY EXCLUDED!) ---
	_build_hab_living_graph(h2_x, "h2_", ["h2_berth_tessa", "h2_berth_keiko", "h2_berth_kwame", ""])
	_build_hab_stair_graph(h2_x, "h2_")
	_build_standard_basement_labs_graph(h2_x, "h2_", false)
	# Mateo/Cal's H2 CHX dehumidifier & MEP inspection spot (open North utility bay, OUTSIDE Player Lab!)
	_add_wp_at(h2_x, "h2_bsmt_chx", 7.50, BASEMENT_FLOOR_Y, 4.20, PI)
	_connect("h2_bsmt_spine_d", "h2_bsmt_chx")
	# D-034 Hab 2 Living Room custom interaction spots
	_add_wp_at(h2_x, "h2_keiko_terrarium", -9.20, LIVING_FLOOR_Y, 1.52, 0.0)   # faces -Z toward credenza (-9.20, +0.76)
	_add_wp_at(h2_x, "h2_kwame_shelf", -6.20, LIVING_FLOOR_Y, 1.32, 0.0)       # faces -Z toward core shelf (-6.20, +0.57)
	_add_wp_at(h2_x, "h2_tessa_coffee", 9.75, LIVING_FLOOR_Y, 2.12, -PI * 0.5) # faces +X toward coffee/sourdough (10.80, +2.12)
	_add_wp_at(h2_x, "h2_tessa_whiteboard", 9.05, LIVING_FLOOR_Y, 4.55, PI)    # faces +Z toward H2_ProduceWhiteboard (9.05, +5.45)
	_connect("h2_lounge_entry", "h2_keiko_terrarium")
	_connect("h2_corridor_w_mid", "h2_kwame_shelf")
	_connect("h2_lounge_entry", "h2_kwame_shelf")
	_connect("h2_galley_coffee", "h2_tessa_coffee")
	_connect("h2_tessa_coffee", "h2_tessa_whiteboard")
	_connect("h2_galley_seat_3", "h2_tessa_whiteboard")

	# --- HAB 3 (x = +30.0 m; all 4 berths, N-01 Elena, B-01 Lukas, B-02 Ollie, unified B-03+B-04 Mei!) ---
	_build_hab_living_graph(h3_x, "h3_", ["h3_berth_elena", "h3_berth_lukas", "h3_berth_mei", "h3_berth_ollie"])
	_build_hab_stair_graph(h3_x, "h3_")
	_build_standard_basement_labs_graph(h3_x, "h3_", true)
	# Cal's H3 basement MEP/UPS riser check spot
	_add_wp_at(h3_x, "h3_bsmt_ups", 7.50, BASEMENT_FLOOR_Y, 4.20, PI)
	_connect("h3_bsmt_spine_d", "h3_bsmt_ups")
	# D-034 Hab 3 Living Room: Elena's 4-Seat behind-couch Euro Game Table (-5.35, +3.90 => world +24.65, +3.90)!
	_add_wp_at(h3_x, "h3_game_entry", -4.25, LIVING_FLOOR_Y, 3.90)
	_add_wp_at(h3_x, "h3_game_seat_0", -5.59, LIVING_FLOOR_Y, 3.40, PI)   # South-West chair, faces +Z toward table
	_add_wp_at(h3_x, "h3_game_seat_1", -5.11, LIVING_FLOOR_Y, 3.40, PI)   # South-East chair, faces +Z toward table
	_add_wp_at(h3_x, "h3_game_seat_2", -5.59, LIVING_FLOOR_Y, 4.40, 0.0)  # North-West chair, faces -Z toward table
	_add_wp_at(h3_x, "h3_game_seat_3", -5.11, LIVING_FLOOR_Y, 4.40, 0.0)  # North-East chair, faces -Z toward table
	_connect("h3_corridor_w_mid", "h3_game_entry")
	_connect("h3_lounge_entry", "h3_game_entry")
	_connect("h3_game_entry", "h3_game_seat_0")
	_connect("h3_game_entry", "h3_game_seat_1")
	_connect("h3_game_entry", "h3_game_seat_2")
	_connect("h3_game_entry", "h3_game_seat_3")
	# D-034 Hab 3 Mei's basalt ceramics shelf (-6.12, +0.48) & Ollie's media/NAS console (-10.74, +3.45)
	_add_wp_at(h3_x, "h3_mei_shelf", -6.12, LIVING_FLOOR_Y, 1.25, 0.0)      # faces -Z toward shelf
	_add_wp_at(h3_x, "h3_ollie_nas", -9.85, LIVING_FLOOR_Y, 3.45, PI * 0.5) # faces -X toward NAS console
	_connect("h3_corridor_w_mid", "h3_mei_shelf")
	_connect("h3_lounge_entry", "h3_mei_shelf")
	_connect("h3_lounge_entry", "h3_ollie_nas")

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
	_add_wp_at(hx, pfx + "airlock_console", 0.00, LIVING_FLOOR_Y, 4.90, PI) # faces +Z toward inner airlock hatch/console

	# Exact SiteBuilder _add_berth() platform bed centers & N-S alignment (headboard/pillows at North +Z!):
	#   B1/B2 (West outer wall x=-11.0): bed_cx = -10.34, bedside rug x = -9.15
	#   B3/B4 (East outer wall x=+11.0): bed_cx = +10.34, bedside rug x = +9.15
	#   B1/B3 (South shell in_z0=-5.10): bed_cz = -4.060, pillow_z = -3.360
	#   B2/B4 (Divider in_z0=-2.325):    bed_cz = -1.285, pillow_z = -0.585
	#   Facing yaw = 0.0 aligns POSE_SLEEP_SUPINE (+PI/2 Pelvis.x) strictly lengthwise with Head on North pillow (+Z)!
	var berth_coords := [
		[-4.60, -3.375, -9.15, -4.060, -10.34, -4.060, pfx + "corridor_w_s", -PI * 0.5, 0.0],
		[-4.60, -0.600, -9.15, -1.285, -10.34, -1.285, pfx + "corridor_w_n", -PI * 0.5, 0.0],
		[ 4.60, -3.375,  9.15, -4.060,  10.34, -4.060, pfx + "corridor_e_s",  PI * 0.5, 0.0],
		[ 4.60, -0.600,  9.15, -1.285,  10.34, -1.285, pfx + "corridor_e_n",  PI * 0.5, 0.0],
	]
	for bi in range(4):
		var bid: String = berth_ids[bi]
		if bid.is_empty():
			continue # Reserved Player Bedroom in H2!
		var bc: Array = berth_coords[bi]
		_add_wp_at(hx, bid + "_door", float(bc[0]), LIVING_FLOOR_Y, float(bc[1]))
		_add_wp_at(hx, bid + "_side", float(bc[2]), LIVING_FLOOR_Y, float(bc[3]), float(bc[7]))
		_add_wp_at(hx, bid, float(bc[4]), LIVING_FLOOR_Y, float(bc[5]), float(bc[8]))
		_connect(str(bc[6]), bid + "_door")
		_connect(bid + "_door", bid + "_side")
		_connect(bid + "_side", bid)

	# Dedicated inside-pod hygiene stations (vanity mirror + shower stall strictly inside :hygiene_w / :hygiene_e!)
	_add_wp_at(hx, pfx + "hyg_w_door", -2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_w", -1.12, LIVING_FLOOR_Y, -2.25, -PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_w_vanity", -1.12, LIVING_FLOOR_Y, -2.25, -PI * 0.5)       # faces +X toward mirror/sink
	_add_wp_at(hx, pfx + "hyg_w_shower_entry", -1.55, LIVING_FLOOR_Y, -3.15)
	_add_wp_at(hx, pfx + "hyg_w_shower", -1.10, LIVING_FLOOR_Y, -4.15, -PI * 0.5)       # faces +X toward shower column

	_add_wp_at(hx, pfx + "hyg_e_door", 2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_e", 1.12, LIVING_FLOOR_Y, -2.25, PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_e_vanity", 1.12, LIVING_FLOOR_Y, -2.25, PI * 0.5)         # faces -X toward mirror/sink
	_add_wp_at(hx, pfx + "hyg_e_shower_entry", 1.55, LIVING_FLOOR_Y, -3.15)
	_add_wp_at(hx, pfx + "hyg_e_shower", 1.10, LIVING_FLOOR_Y, -4.15, PI * 0.5)         # faces -X toward shower column

	# Standardized D-034 Lounge across H1/H2/H3: East main sofa at x=-7.48 facing West (-X) toward SHELL_W TV!
	_add_wp_at(hx, pfx + "lounge_entry", -6.35, LIVING_FLOOR_Y, 3.30)
	_add_wp_at(hx, pfx + "lounge_tv_1", -7.48, LIVING_FLOOR_Y, 3.05, PI * 0.5)
	_add_wp_at(hx, pfx + "lounge_tv_2", -7.48, LIVING_FLOOR_Y, 4.05, PI * 0.5)
	_add_wp_at(hx, pfx + "lounge_read", -8.80, LIVING_FLOOR_Y, 4.95, 0.0) # North chaise facing South (-Z)

	_add_wp_at(hx, pfx + "galley_coffee", 4.35, LIVING_FLOOR_Y, 2.50, -PI * 0.5)
	_add_wp_at(hx, pfx + "galley_seat_0", 5.00, LIVING_FLOOR_Y, 2.93, PI)   # faces +Z toward table (z=3.55)
	_add_wp_at(hx, pfx + "galley_seat_1", 6.10, LIVING_FLOOR_Y, 2.93, PI)   # faces +Z toward table
	_add_wp_at(hx, pfx + "galley_seat_2", 5.00, LIVING_FLOOR_Y, 4.17, 0.0)  # faces -Z toward table
	_add_wp_at(hx, pfx + "galley_seat_3", 6.10, LIVING_FLOOR_Y, 4.17, 0.0)  # faces -Z toward table

	_connect(pfx + "corridor_w_s", pfx + "corridor_w_n")
	_connect(pfx + "corridor_w_s", pfx + "hyg_w_door")
	_connect(pfx + "corridor_w_n", pfx + "hyg_w_door")
	_connect(pfx + "hyg_w_door", pfx + "hyg_w")
	_connect(pfx + "hyg_w_door", pfx + "hyg_w_vanity")
	_connect(pfx + "hyg_w", pfx + "hyg_w_vanity")
	_connect(pfx + "hyg_w_vanity", pfx + "hyg_w_shower_entry")
	_connect(pfx + "hyg_w_shower_entry", pfx + "hyg_w_shower")
	_connect(pfx + "corridor_w_n", pfx + "corridor_w_mid")

	_connect(pfx + "corridor_e_s", pfx + "corridor_e_n")
	_connect(pfx + "corridor_e_s", pfx + "hyg_e_door")
	_connect(pfx + "corridor_e_n", pfx + "hyg_e_door")
	_connect(pfx + "hyg_e_door", pfx + "hyg_e")
	_connect(pfx + "hyg_e_door", pfx + "hyg_e_vanity")
	_connect(pfx + "hyg_e", pfx + "hyg_e_vanity")
	_connect(pfx + "hyg_e_vanity", pfx + "hyg_e_shower_entry")
	_connect(pfx + "hyg_e_shower_entry", pfx + "hyg_e_shower")
	_connect(pfx + "corridor_e_n", pfx + "corridor_e_mid")

	_connect(pfx + "corridor_w_mid", pfx + "common_center")
	_connect(pfx + "common_center", pfx + "corridor_e_mid")
	_connect(pfx + "common_center", pfx + "airlock_console")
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


func _build_storm_haven_graph(hx: float, pfx: String, spine_anchor_wp: String) -> void:
	## Connects basement spine cleanly through the Storm Haven door (-8.85, +0.80) into 4 shelter seats
	## strictly inside <hab>:storm_haven (lx in [-11.0..-6.7], lz in [+0.80..+5.50]).
	_add_wp_at(hx, pfx + "door_storm_haven", -8.85, BASEMENT_FLOOR_Y, 0.80)
	_add_wp_at(hx, pfx + "storm_haven_0", -9.75, BASEMENT_FLOOR_Y, 2.35, -PI * 0.5)
	_add_wp_at(hx, pfx + "storm_haven_1", -7.95, BASEMENT_FLOOR_Y, 2.35, PI * 0.5)
	_add_wp_at(hx, pfx + "storm_haven_2", -9.75, BASEMENT_FLOOR_Y, 3.85, -PI * 0.5)
	_add_wp_at(hx, pfx + "storm_haven_3", -7.95, BASEMENT_FLOOR_Y, 3.85, PI * 0.5)
	_connect(spine_anchor_wp, pfx + "door_storm_haven")
	_connect(pfx + "door_storm_haven", pfx + "storm_haven_0")
	_connect(pfx + "door_storm_haven", pfx + "storm_haven_1")
	_connect(pfx + "storm_haven_0", pfx + "storm_haven_2")
	_connect(pfx + "storm_haven_1", pfx + "storm_haven_3")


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

	_build_storm_haven_graph(hx, pfx, pfx + "bsmt_spine_a")

	# North-West Enclosed Bay N-01 (H2: Dr. Kwame Petrology; H3: Dr. Elena Human Factors)
	_add_wp_at(hx, pfx + "door_lab_n01", -4.55, BASEMENT_FLOOR_Y, 0.80)
	_add_wp_at(hx, pfx + "lab_n01", -4.55, BASEMENT_FLOOR_Y, 3.25, PI)
	_connect(pfx + "bsmt_spine_n01", pfx + "door_lab_n01")
	_connect(pfx + "door_lab_n01", pfx + "lab_n01")

	_add_wp_at(hx, pfx + "door_lab_a", -8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(hx, pfx + "lab_a", -8.36, BASEMENT_FLOOR_Y, -3.10, 0.0)
	_connect(pfx + "bsmt_spine_a", pfx + "door_lab_a")
	_connect(pfx + "door_lab_a", pfx + "lab_a")

	_add_wp_at(hx, pfx + "door_lab_b", -2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(hx, pfx + "lab_b", -2.79, BASEMENT_FLOOR_Y, -3.10, 0.0)
	_connect(pfx + "bsmt_spine_b", pfx + "door_lab_b")
	_connect(pfx + "door_lab_b", pfx + "lab_b")

	# Unified Double-Width B-03+B-04 Executive Suite (strictly OMITTED for H2_PLAYER so ZERO NPCs ever enter Player's Suite!)
	if include_exec_suite:
		_add_wp_at(hx, pfx + "door_lab_c", 2.79, BASEMENT_FLOOR_Y, -0.80)
		_add_wp_at(hx, pfx + "lab_c", 2.79, BASEMENT_FLOOR_Y, -2.65, 0.0)
		_add_wp_at(hx, pfx + "lab_cd_aisle", 5.60, BASEMENT_FLOOR_Y, -1.62)
		_add_wp_at(hx, pfx + "door_lab_d", 8.36, BASEMENT_FLOOR_Y, -0.80)
		_add_wp_at(hx, pfx + "lab_d", 8.36, BASEMENT_FLOOR_Y, -2.65, 0.0)
		_connect(pfx + "bsmt_spine_c2", pfx + "door_lab_c")
		_connect(pfx + "door_lab_c", pfx + "lab_c")
		_connect(pfx + "bsmt_spine_d", pfx + "door_lab_d")
		_connect(pfx + "door_lab_d", pfx + "lab_d")
		_connect(pfx + "lab_c", pfx + "lab_cd_aisle")
		_connect(pfx + "lab_cd_aisle", pfx + "lab_d")


func _add_wp(wp_id: String, lx: float, ly: float, lz: float, facing_yaw: float = INF) -> void:
	_add_wp_at(_hab_x, wp_id, lx, ly, lz, facing_yaw)


func _add_wp_at(hx: float, wp_id: String, lx: float, ly: float, lz: float, facing_yaw: float = INF) -> void:
	_add_wp_world(wp_id, hx + lx, ly, lz, facing_yaw)


func _add_wp_world(wp_id: String, wx: float, wy: float, wz: float, facing_yaw: float = INF) -> void:
	_waypoints[wp_id] = Vector3(wx, wy, wz)
	_edges[wp_id] = [] as Array[String]
	if facing_yaw != INF:
		_wp_facing[wp_id] = facing_yaw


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
	var cache_key: String = "%s>%s" % [start_wp, goal_wp]
	if _path_cache.has(cache_key):
		return (_path_cache[cache_key] as Array[String]).duplicate()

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
	_path_cache[cache_key] = rev
	return rev.duplicate()


# ---------------------------------------------------------------------------
# ARTICULATED INTENTION-READABLE HUMANOID PUPPET SPAWNER (ALL 11 CREW)
# ---------------------------------------------------------------------------

func _spawn_crew_placeholders() -> void:
	_crew_state.clear()
	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var puppet: PuppetScript = PuppetScript.new()
		# Preserve exact "CrewTPose_<Name>" node name for HydroLabManager NPC interactable & walk_camera hover outline!
		puppet.name = "CrewTPose_%s" % cid.capitalize()
		add_child(puppet)
		puppet.build_puppet(def, idx)

		var start_wp: String = str(def["berth_wp"])
		puppet.position = _waypoints[start_wp] as Vector3
		_crew_state[cid] = {
			"node": puppet,
			"puppet": puppet,
			"label": puppet.status_label,
			"current_wp": start_wp,
			"target_wp": start_wp,
			"path": [] as Array[String],
			"activity": "Initializing",
			"station_pose": PuppetScript.POSE_IDLE,
			"pose": PuppetScript.POSE_IDLE,
			"entry_prop": "",
			"room_key": "",
			"is_awake": false,
			"carried_prop": "",
			"deployed_to_block2": false,
			"force_walk": false,
			"chat_timer": 0.0,
			"chat_partner": "",
			"chat_partner_name": "",
		}


# ---------------------------------------------------------------------------
# MARS CLOCK, WAVE 2 CONTROLLER, PLAYER CAMERA & SPE ECONOMY RESOLVERS
# ---------------------------------------------------------------------------

func _sample_player_camera_pos() -> Vector3:
	if not is_inside_tree():
		return Vector3.INF
	var vp := get_viewport()
	if vp == null:
		return Vector3.INF
	var cam := vp.get_camera_3d()
	if cam == null or not is_instance_valid(cam):
		return Vector3.INF
	return cam.global_position


func _query_spe_shelter_active() -> bool:
	if debug_spe_shelter_override == 1:
		return true
	if debug_spe_shelter_override == 0:
		return false
	var econ: Object = _resolve_economy()
	if econ != null and econ.has_method("is_spe_shelter_active"):
		return bool(econ.call("is_spe_shelter_active"))
	return false


func _resolve_economy() -> Object:
	if _economy_obj != null and is_instance_valid(_economy_obj):
		return _economy_obj
	if not is_inside_tree():
		return null
	var tree := get_tree()
	for gname: String in ["martian_economy", "hydro_lab_manager"]:
		var nodes := tree.get_nodes_in_group(gname)
		for nd in nodes:
			if nd.has_method("is_spe_shelter_active"):
				_economy_obj = nd
				return _economy_obj
			var sim_v: Variant = nd.get("sim")
			if sim_v is Object and ("economy" in sim_v):
				var ec: Variant = (sim_v as Object).get("economy")
				if ec is Object and is_instance_valid(ec):
					_economy_obj = ec as Object
					return _economy_obj
	var root_n := tree.current_scene
	if root_n != null:
		var hlm := root_n.find_child("HydroLabManager", true, false)
		if hlm != null:
			var sim_v: Variant = hlm.get("sim")
			if sim_v is Object and ("economy" in sim_v):
				var ec: Variant = (sim_v as Object).get("economy")
				if ec is Object and is_instance_valid(ec):
					_economy_obj = ec as Object
					return _economy_obj
	return null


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
			"time_scale": 3.3,
		}
	var clk: Node = _resolve_mars_clock()
	if clk != null:
		return {
			"sol": int(clk.get("sol")),
			"minutes": float(clk.get("minutes_in_sol")),
			"sol_length": float(clk.get("sol_length_minutes")),
			"time_scale": float(clk.get("time_scale_min_per_sec")),
		}
	return {
		"sol": 1,
		"minutes": 540.0,
		"sol_length": SOL_LENGTH_FALLBACK,
		"time_scale": 3.3,
	}
