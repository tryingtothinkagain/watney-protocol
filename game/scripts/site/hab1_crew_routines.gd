class_name Hab1CrewRoutines
extends Node3D
## Stage 3 Rough: Floating T-Pose Hab 1 Advance Crew (Nadya, Cal, Mateo, Dr. Samira)
## with deterministic seeded-random Martian daily life routines and constant
## real-world walking speed (1.25 m/real-second, NEVER scaled by MarsClock.time_scale!).
##
## Architecture (HAB1_AND_WAVE2_CONSTRUCTION_DRAFT.md Rev 2.1):
##  - 4 lightweight zero-rigging floating T-pose humanoid placeholders with color coding
##    and overhead billboarded Label3D ("<Name>\n<Activity>").
##  - Seeded-random per-sol scheduler hash(sol_index, crew_id):
##      * Pre-dawn staggered wake w/ +/-18 min daily random jitter
##      * Occupancy-aware Hygiene Pods (HYG W / HYG E; Galley coffee fallback if full)
##      * Meals, 2-floor Work Shifts (NOC, Fab Shop, Utilities, Medbay)
##      * Evening Rec (19:15-21:30): GYM (max 2 slots -> calls set_h1_gym_state on group
##        "h1_gym_controller"), TV_MOVIES, READING, or CARDS (STRICT SOCIAL RULE:
##        CARDS ONLY runs if >= 2 crew pick cards simultaneously; solo falls back!).
##  - Strictly 1.25 m/real-second ground traversal on unscaled wall-clock delta along
##    Hab 1's 2-floor waypoint graph (Living Deck <-> Ship's Stair <-> Basement).
##    Only snaps cleanly on discrete time skips (|delta_sol_min| > 45 min).

const WALK_SPEED_REAL_MPS: float = 1.25
const SNAP_JUMP_THRESHOLD_MIN: float = 45.0
const LIVING_FLOOR_Y: float = 0.19
const BASEMENT_FLOOR_Y: float = -2.68
const SOL_LENGTH_FALLBACK: float = 1477.0

const CREW_DEFS: Array[Dictionary] = [
	{
		"id": "nadya",
		"name": "Nadya",
		"full_name": "Nadya Koroleva",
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
		"full_name": "Cal MacLeod",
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
]

var _hab_x: float = -30.0
var _mars_clock: Node = null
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

	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var cs: Dictionary = _crew_state[cid]
		var entry: Dictionary = _query_activity_for_minute(_cached_schedule, cid, min_in_sol)
		var target_wp: String = str(entry["wp"])
		var act_label: String = str(entry["label"])
		var target_pos: Vector3 = _waypoints[target_wp] as Vector3
		var node: Node3D = cs["node"] as Node3D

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

		# Detect active gym equipment usage
		if target_wp == "bsmt_gym_treadmill" and node.position.distance_to(_waypoints["bsmt_gym_treadmill"] as Vector3) < 0.85:
			treadmill_busy = true
		elif target_wp == "bsmt_gym_bike" and node.position.distance_to(_waypoints["bsmt_gym_bike"] as Vector3) < 0.85:
			bike_busy = true

	if (not _gym_state_initialized) or treadmill_busy != _last_gym_treadmill or bike_busy != _last_gym_bike:
		_gym_state_initialized = true
		_last_gym_treadmill = treadmill_busy
		_last_gym_bike = bike_busy
		_push_gym_state(treadmill_busy, bike_busy)


func _snap_all_to_current_time() -> void:
	_has_last_time = false
	step_real(0.0)


func _push_gym_state(treadmill_in_use: bool, bike_in_use: bool) -> void:
	if not is_inside_tree():
		return
	for ctrl in get_tree().get_nodes_in_group("h1_gym_controller"):
		if ctrl.has_method("set_h1_gym_state"):
			ctrl.call("set_h1_gym_state", treadmill_in_use, bike_in_use)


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


# ---------------------------------------------------------------------------
# PURE DETERMINISTIC SEEDED-RANDOM DAILY SCHEDULE BUILDER
# ---------------------------------------------------------------------------

static func _hash_u32(a: int, b: int, salt: int) -> int:
	# Pure deterministic 32-bit mix (no global RNG mutation)
	var h: int = (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = (h >> 16) ^ h
	return h & 0x7fffffff


static func _rand_unit(sol_index: int, crew_idx: int, salt: int) -> float:
	return float(_hash_u32(sol_index, crew_idx, salt) % 100000) / 100000.0


static func build_sol_schedule(sol_index: int) -> Dictionary:
	var wake_mins: Dictionary = {}
	var wake_order: Array[Dictionary] = []

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var jitter: float = (_rand_unit(sol_index, idx, 101) * 36.0) - 18.0 # +/-18 min daily wake jitter
		var w_min: float = float(def["wake_base_min"]) + jitter
		wake_mins[cid] = w_min
		wake_order.append({"id": cid, "idx": idx, "wake": w_min})

	wake_order.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["wake"]) < float(b["wake"]))

	# Occupancy-aware morning hygiene (HYG W & HYG E; 20 min each)
	var pod_free_at: Array[float] = [0.0, 0.0]
	var pod_wps: Array[String] = ["hyg_w", "hyg_e"]
	var morning_hyg: Dictionary = {}
	for item in wake_order:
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

	# Evening Recreation (19:15 - 21:30 = 1155..1290 min)
	var rec_summary: Dictionary = compute_evening_rec(sol_index)
	var rec_assign: Dictionary = rec_summary["assignments"] as Dictionary
	var gym_slots: Dictionary = rec_summary["gym_slots"] as Dictionary

	# Occupancy-aware evening hygiene (15 min each before bed)
	var eve_pod_free: Array[float] = [1290.0, 1290.0]
	var schedules: Dictionary = {}

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var w_min: float = float(wake_mins[cid])
		var mh: Dictionary = morning_hyg[cid] as Dictionary
		var hyg_start: float = float(mh["hyg_start"])
		var hyg_end: float = float(mh["hyg_end"])
		var bfast_end: float = hyg_end + 25.0

		var lunch_start: float = 720.0 + (_rand_unit(sol_index, idx, 202) * 30.0 - 15.0)
		var lunch_end: float = lunch_start + 40.0
		var dinner_start: float = 1080.0 + (_rand_unit(sol_index, idx, 303) * 16.0 - 8.0)
		var dinner_end: float = 1150.0

		var rec_type: String = str(rec_assign[cid])
		var rec_wp: String = str(def["berth_wp"])
		var rec_lbl: String = "Reading"
		if rec_type == "GYM":
			var slot_i: int = int(gym_slots.get(cid, 0))
			rec_wp = "bsmt_gym_treadmill" if slot_i == 0 else "bsmt_gym_bike"
			rec_lbl = "Gym (Treadmill)" if slot_i == 0 else "Gym (Cycle)"
		elif rec_type == "CARDS":
			rec_wp = str(def["galley_wp"])
			rec_lbl = "Playing Cards"
		elif rec_type == "TV_MOVIES":
			rec_wp = "lounge_tv_1" if (idx % 2 == 0) else "lounge_tv_2"
			rec_lbl = "Lounge TV / Movie"
		else:
			rec_wp = str(def["berth_wp"]) if (_rand_unit(sol_index, idx, 404) < 0.65) else "lounge_read"
			rec_lbl = "Reading"

		var eve_pod: int = 0 if eve_pod_free[0] <= eve_pod_free[1] else 1
		var bed_target: float = float(def["bed_base_min"]) + (_rand_unit(sol_index, idx, 505) * 20.0 - 10.0)
		var eve_hyg_start: float = maxf(1290.0, maxf(bed_target - 20.0, eve_pod_free[eve_pod]))
		var eve_hyg_end: float = eve_hyg_start + 15.0
		eve_pod_free[eve_pod] = eve_hyg_end

		var blocks: Array[Dictionary] = []
		blocks.append({"start": 0.0, "end": w_min, "wp": str(def["berth_wp"]), "label": "Sleeping"})
		if bool(mh["wait_coffee"]):
			blocks.append({"start": w_min, "end": hyg_start, "wp": "galley_coffee", "label": "Morning Coffee (HYG Full)"})
		blocks.append({"start": hyg_start, "end": hyg_end, "wp": str(mh["pod_wp"]), "label": "Morning Hygiene"})
		blocks.append({"start": hyg_end, "end": bfast_end, "wp": str(def["galley_wp"]), "label": "Breakfast"})
		blocks.append({"start": bfast_end, "end": lunch_start, "wp": str(def["shift1_wp"]), "label": str(def["shift1_lbl"])})
		blocks.append({"start": lunch_start, "end": lunch_end, "wp": str(def["galley_wp"]), "label": "Lunch"})
		blocks.append({"start": lunch_end, "end": dinner_start, "wp": str(def["shift2_wp"]), "label": str(def["shift2_lbl"])})
		blocks.append({"start": dinner_start, "end": dinner_end, "wp": str(def["galley_wp"]), "label": "Dinner"})
		blocks.append({"start": dinner_end, "end": 1290.0, "wp": rec_wp, "label": rec_lbl})
		blocks.append({"start": 1290.0, "end": eve_hyg_start, "wp": str(def["berth_wp"]), "label": "Wind Down"})
		blocks.append({"start": eve_hyg_start, "end": eve_hyg_end, "wp": pod_wps[eve_pod], "label": "Evening Hygiene"})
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
	var weights: Array[float] = [0.27, 0.23, 0.20, 0.30]

	var ranked_prefs: Dictionary = {}
	var picks: Dictionary = {}

	for idx in range(CREW_DEFS.size()):
		var cid: String = str(CREW_DEFS[idx]["id"])
		var scored: Array[Dictionary] = []
		for o_i in range(options.size()):
			var u: float = maxf(0.0001, _rand_unit(sol_index, idx, 700 + o_i * 31))
			# Exponential race weighted key -> true weighted permutation without replacement
			var score: float = -log(u) / weights[o_i]
			scored.append({"opt": options[o_i], "score": score})
		scored.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["score"]) < float(b["score"]))
		var pref_list: Array[String] = []
		for s in scored:
			pref_list.append(str(s["opt"]))
		ranked_prefs[cid] = pref_list
		picks[cid] = pref_list[0]

	# Step 1: Enforce GYM max 2 concurrent slots
	var gym_ids: Array[String] = []
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		if str(picks[cid]) == "GYM":
			gym_ids.append(cid)
	if gym_ids.size() > 2:
		for extra_i in range(2, gym_ids.size()):
			var ecid: String = gym_ids[extra_i]
			var plist: Array = ranked_prefs[ecid] as Array
			for alt in plist:
				if str(alt) != "GYM":
					picks[ecid] = str(alt)
					break

	# Step 2: Enforce STRICT SOCIAL RULE — CARDS ONLY runs if >= 2 crew want CARDS!
	var cards_ids: Array[String] = []
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		if str(picks[cid]) == "CARDS":
			cards_ids.append(cid)

	if cards_ids.size() == 1:
		var solo_cid: String = cards_ids[0]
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
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var p: String = str(picks[cid])
		if p == "CARDS":
			final_cards += 1
		elif p == "GYM":
			gym_slots[cid] = final_gym
			final_gym += 1

	return {
		"assignments": picks,
		"cards_participants": final_cards,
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
# HAB 1 TWO-FLOOR WAYPOINT GRAPH & BFS PATHFINDER
# ---------------------------------------------------------------------------

func _build_waypoint_graph() -> void:
	_waypoints.clear()
	_edges.clear()

	# Living Deck (y = +0.19 m, shifted by _hab_x = -30.0)
	# Corridors & central north passage
	_add_wp("corridor_w_s", -3.40, LIVING_FLOOR_Y, -3.375)
	_add_wp("corridor_w_n", -3.40, LIVING_FLOOR_Y, -0.60)
	_add_wp("corridor_w_mid", -3.40, LIVING_FLOOR_Y, 2.50)
	_add_wp("corridor_e_s", 3.40, LIVING_FLOOR_Y, -3.375)
	_add_wp("corridor_e_n", 3.40, LIVING_FLOOR_Y, -0.60)
	_add_wp("corridor_e_mid", 3.40, LIVING_FLOOR_Y, 2.50)
	_add_wp("common_center", 0.00, LIVING_FLOOR_Y, 2.50)

	# Berths + exact door thresholds (zero wall/bed clipping)
	_add_wp("berth_nadya_door", -4.60, LIVING_FLOOR_Y, -3.375)
	_add_wp("berth_nadya", -9.20, LIVING_FLOOR_Y, -4.06)
	_add_wp("berth_cal_door", -4.60, LIVING_FLOOR_Y, -0.60)
	_add_wp("berth_cal", -9.20, LIVING_FLOOR_Y, -1.29)
	_add_wp("berth_mateo_door", 4.60, LIVING_FLOOR_Y, -3.375)
	_add_wp("berth_mateo", 9.20, LIVING_FLOOR_Y, -4.06)
	_add_wp("berth_samira_door", 4.60, LIVING_FLOOR_Y, -0.60)
	_add_wp("berth_samira", 9.20, LIVING_FLOOR_Y, -1.29)

	# Hygiene Pods + exact door thresholds
	_add_wp("hyg_w_door", -2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp("hyg_w", -1.05, LIVING_FLOOR_Y, -2.25)
	_add_wp("hyg_e_door", 2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp("hyg_e", 1.05, LIVING_FLOOR_Y, -2.25)

	# NW Lounge TV Sofa Seats
	_add_wp("lounge_entry", -6.80, LIVING_FLOOR_Y, 3.30)
	_add_wp("lounge_tv_1", -9.20, LIVING_FLOOR_Y, 4.95)
	_add_wp("lounge_tv_2", -8.00, LIVING_FLOOR_Y, 4.95)
	_add_wp("lounge_read", -10.45, LIVING_FLOOR_Y, 4.20)

	# NE Galley Dining & Cards Table Chairs
	_add_wp("galley_coffee", 4.35, LIVING_FLOOR_Y, 2.50)
	_add_wp("galley_seat_0", 5.00, LIVING_FLOOR_Y, 2.93)
	_add_wp("galley_seat_1", 6.10, LIVING_FLOOR_Y, 2.93)
	_add_wp("galley_seat_2", 5.00, LIVING_FLOOR_Y, 4.17)
	_add_wp("galley_seat_3", 6.10, LIVING_FLOOR_Y, 4.17)

	# Ship's Stair (z = +1.35 m): Top (-1.45, +0.19) -> Mid (+0.05, -1.245) -> Foot (+1.55, -2.68)
	_add_wp("stair_top", -1.45, LIVING_FLOOR_Y, 1.35)
	_add_wp("stair_mid", 0.05, (LIVING_FLOOR_Y + BASEMENT_FLOOR_Y) * 0.5, 1.35)
	_add_wp("stair_foot", 1.55, BASEMENT_FLOOR_Y, 1.35)

	# Basement Spine (y = -2.68 m, z = 0.00 m aligned directly to every bay door!)
	_add_wp("bsmt_spine_fab", -8.36, BASEMENT_FLOOR_Y, 0.00)
	_add_wp("bsmt_spine_med", -4.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp("bsmt_spine_util", -2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp("bsmt_spine_c", 1.55, BASEMENT_FLOOR_Y, 0.00)
	_add_wp("bsmt_spine_noc1", 2.79, BASEMENT_FLOOR_Y, 0.00)
	_add_wp("bsmt_spine_noc2", 8.36, BASEMENT_FLOOR_Y, 0.00)

	# Basement Exact Door Thresholds & Workstations / Gym
	_add_wp("door_fab", -8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp("bsmt_fab", -8.35, BASEMENT_FLOOR_Y, -3.70)
	_add_wp("bsmt_fab_jig", -6.90, BASEMENT_FLOOR_Y, -2.95)

	_add_wp("door_util", -2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp("bsmt_util_w", -4.05, BASEMENT_FLOOR_Y, -3.40)
	_add_wp("bsmt_util_e", -1.55, BASEMENT_FLOOR_Y, -3.40)

	_add_wp("door_noc1", 2.79, BASEMENT_FLOOR_Y, -0.80)
	_add_wp("bsmt_noc_1", 2.80, BASEMENT_FLOOR_Y, -3.16)

	_add_wp("door_noc2", 8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp("bsmt_noc_2", 7.40, BASEMENT_FLOOR_Y, -3.16)

	_add_wp("door_med", -4.55, BASEMENT_FLOOR_Y, 0.80)
	_add_wp("bsmt_med", -3.65, BASEMENT_FLOOR_Y, 3.60)
	_add_wp("bsmt_med_bench", -5.45, BASEMENT_FLOOR_Y, 2.65)

	_add_wp("bsmt_gym_entry", 8.36, BASEMENT_FLOOR_Y, 2.50)
	_add_wp("bsmt_gym_treadmill", 7.95, BASEMENT_FLOOR_Y, 4.54)
	_add_wp("bsmt_gym_bike", 9.35, BASEMENT_FLOOR_Y, 4.58)
	_add_wp("bsmt_gym_rack", 10.12, BASEMENT_FLOOR_Y, 3.95)

	# Connect Living Deck corridors & rooms strictly through doorways
	_connect("corridor_w_s", "berth_nadya_door")
	_connect("berth_nadya_door", "berth_nadya")
	_connect("corridor_w_s", "corridor_w_n")
	_connect("corridor_w_s", "hyg_w_door")
	_connect("corridor_w_n", "hyg_w_door")
	_connect("hyg_w_door", "hyg_w")
	_connect("corridor_w_n", "berth_cal_door")
	_connect("berth_cal_door", "berth_cal")
	_connect("corridor_w_n", "corridor_w_mid")

	_connect("corridor_e_s", "berth_mateo_door")
	_connect("berth_mateo_door", "berth_mateo")
	_connect("corridor_e_s", "corridor_e_n")
	_connect("corridor_e_s", "hyg_e_door")
	_connect("corridor_e_n", "hyg_e_door")
	_connect("hyg_e_door", "hyg_e")
	_connect("corridor_e_n", "berth_samira_door")
	_connect("berth_samira_door", "berth_samira")
	_connect("corridor_e_n", "corridor_e_mid")

	_connect("corridor_w_mid", "common_center")
	_connect("common_center", "corridor_e_mid")
	_connect("corridor_w_mid", "lounge_entry")
	_connect("lounge_entry", "lounge_tv_1")
	_connect("lounge_entry", "lounge_tv_2")
	_connect("lounge_entry", "lounge_read")

	_connect("corridor_e_mid", "galley_coffee")
	_connect("galley_coffee", "galley_seat_0")
	_connect("galley_coffee", "galley_seat_1")
	_connect("galley_coffee", "galley_seat_2")
	_connect("galley_seat_1", "galley_seat_3")
	_connect("galley_seat_2", "galley_seat_3")

	# Connect Ship's Stair
	_connect("corridor_w_mid", "stair_top")
	_connect("common_center", "stair_top")
	_connect("stair_top", "stair_mid")
	_connect("stair_mid", "stair_foot")

	# Connect Basement Spine & Bays strictly through exact bay doors
	_connect("stair_foot", "bsmt_spine_c")
	_connect("bsmt_spine_fab", "bsmt_spine_med")
	_connect("bsmt_spine_med", "bsmt_spine_util")
	_connect("bsmt_spine_util", "bsmt_spine_c")
	_connect("bsmt_spine_c", "bsmt_spine_noc1")
	_connect("bsmt_spine_noc1", "bsmt_spine_noc2")

	_connect("bsmt_spine_fab", "door_fab")
	_connect("door_fab", "bsmt_fab")
	_connect("door_fab", "bsmt_fab_jig")

	_connect("bsmt_spine_util", "door_util")
	_connect("door_util", "bsmt_util_w")
	_connect("door_util", "bsmt_util_e")

	_connect("bsmt_spine_noc1", "door_noc1")
	_connect("door_noc1", "bsmt_noc_1")

	_connect("bsmt_spine_noc2", "door_noc2")
	_connect("door_noc2", "bsmt_noc_2")
	_connect("bsmt_noc_1", "bsmt_noc_2") # Open merged B-03+B-04 NOC bay

	_connect("bsmt_spine_med", "door_med")
	_connect("door_med", "bsmt_med")
	_connect("door_med", "bsmt_med_bench")

	_connect("bsmt_spine_noc2", "bsmt_gym_entry")
	_connect("bsmt_gym_entry", "bsmt_gym_treadmill")
	_connect("bsmt_gym_entry", "bsmt_gym_bike")
	_connect("bsmt_gym_entry", "bsmt_gym_rack")


func _add_wp(wp_id: String, lx: float, ly: float, lz: float) -> void:
	_waypoints[wp_id] = Vector3(_hab_x + lx, ly, lz)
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
# ZERO-RIGGING FLOATING T-POSE PLACEHOLDER BUILDER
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
		# 4. Chest accent stripe (medical crimson band for Dr. Samira, rank band for others)
		_add_prim_box(crew_root, Vector3(0.37, 0.10, 0.21), Vector3(0.0, 1.32, 0.0), accent_mat)
		# 5. Outstretched T-pose arms bar (1.46 m wingspan)
		_add_prim_box(crew_root, Vector3(1.46, 0.10, 0.10), Vector3(0.0, 1.39, 0.0), body_mat)
		# 6-7. Floating legs (feet hover ~0.14 m above floor -> unmistakable Stage 3 rough placeholder!)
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

		var start_wp: String = str(def["berth_wp"])
		crew_root.position = _waypoints[start_wp] as Vector3
		_crew_state[cid] = {
			"node": crew_root,
			"label": lbl,
			"current_wp": start_wp,
			"target_wp": start_wp,
			"path": [] as Array[String],
			"activity": "Initializing",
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
