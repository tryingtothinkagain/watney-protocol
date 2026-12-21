class_name Hab1CrewRoutines
extends Node3D

signal orientation_stage_changed(stage_id: String, speaker: String, line: String, target_world: Vector3)
signal orientation_completed(skipped: bool)
## Deep Human-Realism Low-CPU Living Crew Routines (H1 + H2 + H3 + Brick Tunnels) with
## Articulated Intention-Readable Humanoid Puppets (ArticulatedCrewPuppet),
## full human hygiene (restroom-first wakeup, workday toilet + mandatory handwash,
## post-gym & post-dirty-shift showers, pre-bed restroom + vanity with zero pod double-booking),
## dietary & rotating galley duty (cook != dishwasher per hab, hydration/coffee/tea/snack breaks),
## 3-window rotating NASA Countermeasure Gym schedule, multi-station 11-crew workdays +
## Sol-7 Rest/Housekeeping/Earth Video-Mail day, emergent micro-social chats, SPE storm shelter,
## room occupancy lighting feed, and real-time audio trigger telemetry (`get_active_audio_triggers()`).
##
## Roster (11 Non-Player Crewmembers — Player's H2 B-03+B-04 Executive Agronomy Suite & H2 Berth 4 strictly reserved!):
##   H1 (x = -30): Nadya Koroleva, Cal MacLeod, Mateo Delgado, Dr. Samira Al-Mansoor
##   H2 (x =   0): Dr. Keiko Takahashi, Dr. Tessa Lindholm, Dr. Kwame Mensah
##   H3 (x = +30): Dr. Elena Reyes, Dr. Lukas Weber, Owen "Ollie" Halvorsen, Lin Mei-Hua "Mei"

const PuppetScript := preload("res://scripts/npc/articulated_crew_puppet.gd")
const DebugPanelScript := preload("res://scripts/ui/npc_routine_debug_panel.gd")
const KeikoDeepRoutine := preload("res://scripts/site/crew_profiles/keiko_deep_routine.gd")
const TessaDeepRoutine := preload("res://scripts/site/crew_profiles/tessa_deep_routine.gd")
const KwameDeepRoutine := preload("res://scripts/site/crew_profiles/kwame_deep_routine.gd")

const DOOR_PROX_TICK_SEC: float = 0.10
const DOOR_OPEN_DIST_SQ: float = 1.45 * 1.45
const ACTION_MAX_TIME_SCALE: float = 15.0
const DEBUG_HOLD_DEFAULT_SEC: float = 30.0

const CREW_AISLE_SIGNS := {
	"nadya": 1.0, "cal": 1.0, "mateo": -1.0, "samira": -1.0,
	"tessa": 1.0, "keiko": 1.0, "kwame": -1.0,
	"elena": 1.0, "lukas": 1.0, "mei": -1.0, "ollie": -1.0,
}

const CREW_TOWEL_TINTS := {
	"keiko": Color(0.56, 0.72, 0.60),
	"tessa": Color(0.58, 0.74, 0.80),
	"kwame": Color(0.42, 0.46, 0.50),
	"nadya": Color(0.76, 0.54, 0.42),
	"cal": Color(0.46, 0.58, 0.70),
	"mateo": Color(0.48, 0.68, 0.64),
	"samira": Color(0.84, 0.82, 0.78),
	"elena": Color(0.66, 0.56, 0.72),
	"lukas": Color(0.52, 0.58, 0.66),
	"mei": Color(0.76, 0.56, 0.48),
	"ollie": Color(0.54, 0.62, 0.58),
}

const DEEP_ROUTINE_CREW := {
	"keiko": true,
	"tessa": true,
	"kwame": true,
}

# Exact bed_key mapping matching SiteBuilder / HabBedController (H2_PLAYER:berth4 STRICTLY RESERVED FOR PLAYER!)
const CREW_BED_KEYS := {
	"nadya":  "H1:berth1",
	"cal":    "H1:berth2",
	"mateo":  "H1:berth3",
	"samira": "H1:berth4",
	"tessa":  "H2_PLAYER:berth1",
	"keiko":  "H2_PLAYER:berth2",
	"kwame":  "H2_PLAYER:berth3",
	"elena":  "H3:berth1",
	"lukas":  "H3:berth2",
	"mei":    "H3:berth3",
	"ollie":  "H3:berth4",
}

const WALK_SPEED_REAL_MPS: float = 1.25
const STAIR_CLIMB_SPEED_MPS: float = 0.62
const STAIR_X_TOP: float = -0.96
const STAIR_X_FOOT: float = 0.96
const STAIR_LIP_TOP_X: float = -1.04
const STAIR_LIP_FOOT_X: float = 1.04
const STAIR_Z: float = 1.35
const STAIR_RUN_M: float = 0.16
const SNAP_JUMP_THRESHOLD_MIN: float = 45.0
const LIVING_FLOOR_Y: float = 0.19
const BASEMENT_FLOOR_Y: float = -2.68

# Canonical same-side hygiene pod pinning (West berths 1/2 -> hyg_w, East berths 3/4 -> hyg_e)
const CREW_HYGIENE_SIDE := {
	"nadya": "hyg_w", "cal": "hyg_w",
	"mateo": "hyg_e", "samira": "hyg_e",
	"tessa": "hyg_w", "keiko": "hyg_w",
	"kwame": "hyg_e",
	"elena": "hyg_w", "lukas": "hyg_w",
	"mei": "hyg_e", "ollie": "hyg_e",
}
const HYGIENE_FIXTURES: Array[String] = ["toilet", "shower", "vanity"]
const SOL_LENGTH_FALLBACK: float = 1477.0
const DECISION_TICK_SEC: float = 0.25 # 4 Hz staggered decision/occupancy/social/audio tick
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
		"wake_base_min": 325.0, # 05:25 (Early Bird)
		"bed_base_min": 1315.0, # 21:55
		"berth_wp": "berth_nadya",
		"galley_wp": "galley_seat_0",
		"shift1_wp": "bsmt_noc_2",
		"shift1_lbl": "NOC Rig 2 (Ops)",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "bsmt_fab_cnc",
		"shift2_lbl": "H1 5-Axis CNC Bay",
		"shift2_pose": PuppetScript.POSE_WORK_CNC,
		"dirty_shift": "always",
	},
	{
		"id": "cal",
		"name": "Cal",
		"full_name": "Callum MacLeod",
		"hab": "H1",
		"hab_slot": 1,
		"color": Color(0.24, 0.48, 0.74), # Steel-Blue
		"accent": Color(0.12, 0.24, 0.40),
		"wake_base_min": 345.0, # 05:45 (Early Bird)
		"bed_base_min": 1335.0, # 22:15
		"berth_wp": "berth_cal",
		"galley_wp": "galley_seat_1",
		"shift1_wp": "bsmt_noc_1",
		"shift1_lbl": "NOC Rig 1 (Teleops)",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "bsmt_util_e",
		"shift2_lbl": "B-02 500V DC Bus",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
		"dirty_shift": "clean",
	},
	{
		"id": "mateo",
		"name": "Mateo",
		"full_name": "Mateo Delgado",
		"hab": "H1",
		"hab_slot": 2,
		"color": Color(0.18, 0.64, 0.56), # Teal-Green
		"accent": Color(0.08, 0.32, 0.28),
		"wake_base_min": 360.0, # 06:00 (Balanced)
		"bed_base_min": 1355.0, # 22:35
		"berth_wp": "berth_mateo",
		"galley_wp": "galley_seat_2",
		"shift1_wp": "bsmt_util_w",
		"shift1_lbl": "B-02 ECLSS & Water Core",
		"shift1_pose": PuppetScript.POSE_WORK_BENCH,
		"shift2_wp": "bsmt_util_w",
		"shift2_lbl": "B-02 UPA/OGA Spares",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
		"dirty_shift": "always",
	},
	{
		"id": "samira",
		"name": "Dr. Samira",
		"full_name": "Dr. Samira Al-Mansoor",
		"hab": "H1",
		"hab_slot": 3,
		"color": Color(0.92, 0.91, 0.89), # Medical-White
		"accent": Color(0.76, 0.14, 0.16), # Crimson medical band
		"wake_base_min": 335.0, # 05:35 (Early Bird)
		"bed_base_min": 1305.0, # 21:45
		"berth_wp": "berth_samira",
		"galley_wp": "galley_seat_3",
		"shift1_wp": "bsmt_med",
		"shift1_lbl": "Medbay M-01",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "bsmt_med_bench",
		"shift2_lbl": "Medbay Centrifuge Bench",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
		"dirty_shift": "clean",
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
		"wake_base_min": 340.0, # 05:40 (Early Bird)
		"bed_base_min": 1320.0, # 22:00
		"berth_wp": "h2_berth_keiko",
		"galley_wp": "h2_galley_seat_0",
		"shift1_wp": "h2_lab_a",
		"shift1_lbl": "H2 B-01 SynBio/DMM",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "h2_keiko_bsc",
		"shift2_lbl": "H2 B-01 Bio-Safety Cabinet",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
		"dirty_shift": "clean",
	},
	{
		"id": "tessa",
		"name": "Dr. Tessa",
		"full_name": "Dr. Tessa Lindholm",
		"hab": "H2_PLAYER",
		"hab_slot": 1,
		"color": Color(0.30, 0.62, 0.72), # Nordic Ice-Teal
		"accent": Color(0.14, 0.32, 0.40),
		"wake_base_min": 355.0, # 05:55 (Balanced)
		"bed_base_min": 1330.0, # 22:10
		"berth_wp": "h2_berth_tessa",
		"galley_wp": "h2_galley_seat_1",
		"shift1_wp": "h2_lab_b",
		"shift1_lbl": "H2 B-02 ICP-OES Assay",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "h2_tessa_scrubber",
		"shift2_lbl": "H2 B-02 Acid Fume Hood",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
		"dirty_shift": "clean",
	},
	{
		"id": "kwame",
		"name": "Dr. Kwame",
		"full_name": "Dr. Kwame Mensah",
		"hab": "H2_PLAYER",
		"hab_slot": 2,
		"color": Color(0.76, 0.50, 0.22), # Ochre Basalt
		"accent": Color(0.36, 0.22, 0.08),
		"wake_base_min": 370.0, # 06:10 (Balanced)
		"bed_base_min": 1350.0, # 22:30
		"berth_wp": "h2_berth_kwame",
		"galley_wp": "h2_galley_seat_2",
		"shift1_wp": "h2_lab_n01",
		"shift1_lbl": "H2 N-01 Petrology Microscope",
		"shift1_pose": PuppetScript.POSE_WORK_LAB,
		"shift2_wp": "h2_kwame_saw",
		"shift2_lbl": "H2 N-01 Diamond Rock Saw",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
		"dirty_shift": "even_sols",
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
		"wake_base_min": 350.0, # 05:50 (Balanced)
		"bed_base_min": 1325.0, # 22:05
		"berth_wp": "h3_berth_elena",
		"galley_wp": "h3_galley_seat_0",
		"shift1_wp": "h3_lab_n01",
		"shift1_lbl": "H3 N-01 Human Factors PVT",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "h3_elena_armchair",
		"shift2_lbl": "H3 N-01 NC-25 Debrief",
		"shift2_pose": PuppetScript.POSE_SIT_SOFA,
		"dirty_shift": "clean",
	},
	{
		"id": "lukas",
		"name": "Dr. Lukas",
		"full_name": "Dr. Lukas Weber",
		"hab": "H3",
		"hab_slot": 1,
		"color": Color(0.36, 0.46, 0.62), # Arctic Slate
		"accent": Color(0.16, 0.22, 0.32),
		"wake_base_min": 330.0, # 05:30 (Early Bird)
		"bed_base_min": 1310.0, # 21:50
		"berth_wp": "h3_berth_lukas",
		"galley_wp": "h3_galley_seat_1",
		"shift1_wp": "h3_lab_a",
		"shift1_lbl": "H3 B-01 Geophysics/GPR",
		"shift1_pose": PuppetScript.POSE_SIT_DESK,
		"shift2_wp": "h3_lukas_glovebox",
		"shift2_lbl": "H3 B-01 Cryo Ice Glovebox",
		"shift2_pose": PuppetScript.POSE_WORK_LAB,
		"dirty_shift": "clean",
	},
	{
		"id": "mei",
		"name": "Mei",
		"full_name": "Lin Mei-Hua",
		"hab": "H3",
		"hab_slot": 2,
		"color": Color(0.80, 0.38, 0.26), # Kiln Terracotta
		"accent": Color(0.40, 0.16, 0.10),
		"wake_base_min": 380.0, # 06:20 (Night Owl)
		"bed_base_min": 1365.0, # 22:45
		"berth_wp": "h3_berth_mei",
		"galley_wp": "h3_galley_seat_2",
		"shift1_wp": "h3_mei_kiln",
		"shift1_lbl": "H3 B-03/04 1350C Basalt Kiln",
		"shift1_pose": PuppetScript.POSE_WORK_KILN,
		"shift2_wp": "h3_mei_pottery",
		"shift2_lbl": "H3 B-03/04 Pottery Wheel",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
		"dirty_shift": "always",
	},
	{
		"id": "ollie",
		"name": "Ollie",
		"full_name": "Owen Halvorsen",
		"hab": "H3",
		"hab_slot": 3,
		"color": Color(0.46, 0.56, 0.52), # Industrial Titanium
		"accent": Color(0.22, 0.28, 0.26),
		"wake_base_min": 395.0, # 06:35 (Night Owl + 22:10 Fridge Snack!)
		"bed_base_min": 1380.0, # 23:00
		"berth_wp": "h3_berth_ollie",
		"galley_wp": "h3_galley_seat_3",
		"shift1_wp": "h3_ollie_suit",
		"shift1_lbl": "H3 B-02 xEMU Suit Bench",
		"shift1_pose": PuppetScript.POSE_WORK_BENCH,
		"shift2_wp": "h3_ollie_smd",
		"shift2_lbl": "H3 B-02 SMD & Controls",
		"shift2_pose": PuppetScript.POSE_WORK_BENCH,
		"dirty_shift": "clean",
	},
]

const HAB_PREFIX := {
	"H1": "",
	"H2_PLAYER": "h2_",
	"H3": "h3_",
}

const HAB_SHORT := {
	"H1": "H1",
	"H2_PLAYER": "H2",
	"H3": "H3",
}

const SPROUT_PRIORITY_CREW: Array[String] = [
	"keiko", "tessa", "kwame", "samira", "nadya", "elena",
	"mateo", "cal", "lukas", "mei", "ollie",
]
const SPROUT_SPOTS: Array[String] = [
	"h2_player_doorway",
	"h2_sprout_spot_1",
	"h2_sprout_spot_2",
	"h2_sprout_spot_3",
	"h2_sprout_spot_4",
	"h2_sprout_spot_5",
]
const SPROUT_DURATION_SIM_MIN: float = 25.0
const SPROUT_MIN_REAL_SEC: float = 28.0
const SPROUT_GLANCE_DIST_SQ: float = 8.5 * 8.5

const ORIENTATION_STAGES := {
	"airlock_welcome": {
		"wp": "h2_airlock_console",
		"yaw": PI,
		"line": "Welcome to Hab 2! Tap [G] at the West suit dock to doff your xEMU, then follow me — I'll show you your berth and your lab downstairs.",
	},
	"berth_tour": {
		"wp": "h2_corridor_e_n",
		"yaw": -PI * 0.5,
		"line": "Here's Berth 4 — your private bunk, desk, and Dr. Harlan's TIST mug. Click your bunk anytime to sleep or advance a sol. Follow me down the stairs to your lab.",
	},
	"lab_tour": {
		"wp": "h2_player_doorway",
		"yaw": 0.0,
		"line": "Your Executive Agronomy Suite — Lab PC [Tab], build floor [B], sink, and autoclave. Heads-up: Cargo Bay 2 took a rough bounce during EDL and crumbled 3 trays of Earth rockwool plugs, so watch your runway and talk to Kwame & Mei once your first sprouts are up!",
	},
}

var _hab_x: float = -30.0 # H1 origin; H2 = _hab_x + 30.0 (0.0); H3 = _hab_x + 60.0 (+30.0)
var _mars_clock: Node = null
var _wave2_ctrl: Node = null
var _economy_obj: Object = null
var _waypoints: Dictionary = {}  # String -> Vector3 (world space)
var _wp_facing: Dictionary = {}  # String -> float (world yaw radians, -Z forward)
var _edges: Dictionary = {}      # String -> Array[String]
var _live_hygiene_locks: Dictionary = {} # "<hab>:<side>:<fixture>" -> crew_id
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
var _bed_controllers: Dictionary = {} # bed_key -> HabBedController (never H2_PLAYER:berth4!)
var _bed_states: Dictionary = {}      # bed_key -> last applied state string
var _beds_cached: bool = false
var _hab_doors_cache: Dictionary = {} # hab_name -> Dictionary(door_key -> SlideDoor)
var _doors_cached: bool = false
var _fixtures_ctrl: Node = null
var _slide_doors: Array[Dictionary] = [] # [{door: Node, pos: Vector3, is_stall: bool, stall_pod: String, stall_kind: String, room_key: String}]
var _slide_doors_cached: bool = false
var _door_tick_accum: float = 0.0
var _debug_panel: Node = null
var _audio_mgr: Node = null

# Live real-time audio trigger telemetry updated cheaply in the 4 Hz pass
var _active_audio_triggers: Dictionary = {
	"h1_cnc_active": false,
	"h1_gym_treadmill": false,
	"h1_gym_bike": false,
	"h1_med_centrifuge": false,
	"h2_keiko_bsc": false,
	"h2_tessa_hood": false,
	"h2_kwame_saw": false,
	"h3_mei_crusher": false,
	"h1_mateo_guitar": false,
	"h3_hifi_active": false,
	"showers": [] as Array[String],
	"vanities": [] as Array[String],
	"toilets": [] as Array[String],
	"galley_active": [] as Array[String],
}

# Staggered low-CPU decision / social / SPE timer state
var _decision_accum: float = 0.0
var _sim_real_clock: float = 0.0
var _pair_chat_cooldowns: Dictionary = {} # "a|b" -> float (next allowed real clock)
var _cached_player_cam_pos: Vector3 = Vector3.INF
var _cached_spe_active: bool = false
var _sprout_signal_connected: bool = false

# Feature 1: Formal "First Sprout on Mars" Crew Gathering outside H2 Player Lab doorway
var _sprout_gathering_active: bool = false
var _sprout_participants: Dictionary = {} # cid -> slot_idx (0..5)
var _sprout_start_total_min: float = 0.0
var _sprout_end_total_min: float = 0.0
var _sprout_min_end_real_clock: float = 0.0
var _sprout_info: Dictionary = {}

# Feature 2: Guided H2 Arrival Orientation Escort (Airlock -> Berth 4 -> Player Lab doorway)
var _orientation_active: bool = false
var _orientation_stage_id: String = ""
var _orientation_guide_id: String = "tessa"
var _orientation_speaker: String = "Dr. Tessa Lindholm"
var _orientation_linger_sec: float = 0.0
var _orientation_player_pos_override: Vector3 = Vector3.INF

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
	_mount_debug_panel()
	_snap_all_to_current_time()


func _mount_debug_panel() -> void:
	if _debug_panel != null and is_instance_valid(_debug_panel):
		return
	var panel: Node = DebugPanelScript.new()
	panel.call("setup", self)
	add_child(panel)
	_debug_panel = panel


func get_debug_panel() -> Node:
	return _debug_panel


func _process(delta: float) -> void:
	step_real(delta)


func set_spe_shelter_override(mode: int) -> void:
	debug_spe_shelter_override = mode
	_decision_accum = DECISION_TICK_SEC


func get_active_audio_triggers() -> Dictionary:
	return _active_audio_triggers


# ---------------------------------------------------------------------------
# FEATURE 1: FORMAL "FIRST SPROUT ON MARS" CREW GATHERING
# ---------------------------------------------------------------------------

func trigger_first_sprout_gathering(info: Dictionary = {}) -> void:
	if _crew_state.is_empty():
		return
	var tm: Dictionary = _get_current_time()
	var sol_idx: int = int(tm["sol"])
	var min_in_sol: float = float(tm["minutes"])
	var sol_len: float = float(tm["sol_length"])
	var total_min: float = float(sol_idx - 1) * sol_len + min_in_sol

	var selected: Array[String] = []
	# Pass 1: prioritize awake crew not currently escorting orientation
	for cid in SPROUT_PRIORITY_CREW:
		if selected.size() >= SPROUT_SPOTS.size():
			break
		if not _crew_state.has(cid):
			continue
		if _orientation_active and cid == _orientation_guide_id:
			continue
		var cs: Dictionary = _crew_state[cid] as Dictionary
		if bool(cs.get("is_awake", true)):
			selected.append(cid)
	# Pass 2: if triggered late at night with < 5 awake crew, rally additional priority crew up to 5
	for cid in SPROUT_PRIORITY_CREW:
		if selected.size() >= 5:
			break
		if not _crew_state.has(cid) or selected.has(cid):
			continue
		if _orientation_active and cid == _orientation_guide_id:
			continue
		selected.append(cid)

	_sprout_participants.clear()
	for i in range(mini(selected.size(), SPROUT_SPOTS.size())):
		_sprout_participants[selected[i]] = i

	_sprout_gathering_active = not _sprout_participants.is_empty()
	_sprout_start_total_min = total_min
	_sprout_end_total_min = total_min + SPROUT_DURATION_SIM_MIN
	_sprout_min_end_real_clock = _sim_real_clock + SPROUT_MIN_REAL_SEC
	_sprout_info = info.duplicate()
	_decision_accum = DECISION_TICK_SEC


func is_first_sprout_gathering_active() -> bool:
	return _sprout_gathering_active


func get_first_sprout_participants() -> Array[String]:
	var out: Array[String] = []
	for cid in _sprout_participants.keys():
		out.append(str(cid))
	return out


func _end_first_sprout_gathering() -> void:
	if not _sprout_gathering_active:
		return
	_sprout_gathering_active = false
	_sprout_participants.clear()
	_decision_accum = DECISION_TICK_SEC


# ---------------------------------------------------------------------------
# FEATURE 2: GUIDED H2 ARRIVAL ORIENTATION ESCORT
# ---------------------------------------------------------------------------

func start_h2_arrival_orientation(guide_id: String = "tessa") -> bool:
	var gid: String = guide_id.strip_edges().to_lower()
	if not _crew_state.has(gid):
		gid = "tessa"
	if not _crew_state.has(gid):
		return false

	_orientation_guide_id = gid
	_orientation_speaker = gid.capitalize()
	for def in CREW_DEFS:
		if str(def["id"]) == gid:
			_orientation_speaker = str(def.get("full_name", def.get("name", gid.capitalize())))
			break

	_orientation_active = true
	_orientation_linger_sec = 0.0

	# Ensure guide is immediately waiting at H2 airlock inner console (zero travel delay on arrival!)
	var cs: Dictionary = _crew_state[gid] as Dictionary
	var gnode: Node3D = cs["node"] as Node3D
	var start_wp: String = "h2_airlock_console"
	if _waypoints.has(start_wp):
		gnode.position = _waypoints[start_wp] as Vector3
		gnode.rotation.y = PI
	cs["current_wp"] = start_wp
	cs["target_wp"] = start_wp
	cs["path"] = [] as Array[String]
	cs["force_walk"] = false
	cs["chat_timer"] = 0.0
	cs["chat_partner"] = ""
	cs["is_awake"] = true

	_set_orientation_stage("airlock_welcome")
	_decision_accum = DECISION_TICK_SEC
	return true


func skip_h2_arrival_orientation() -> void:
	if not _orientation_active:
		return
	_finish_h2_arrival_orientation(true)


func is_h2_orientation_active() -> bool:
	return _orientation_active


func get_h2_orientation_state() -> Dictionary:
	var st_def: Dictionary = ORIENTATION_STAGES.get(_orientation_stage_id, {}) as Dictionary
	var wp_name: String = str(st_def.get("wp", ""))
	var target_w: Vector3 = (_waypoints[wp_name] as Vector3) if _waypoints.has(wp_name) else Vector3.ZERO
	return {
		"active": _orientation_active,
		"stage_id": _orientation_stage_id,
		"guide_id": _orientation_guide_id,
		"speaker": _orientation_speaker,
		"line": str(st_def.get("line", "")),
		"target_world": target_w,
	}


func set_orientation_player_pos_override(pos: Vector3) -> void:
	_orientation_player_pos_override = pos


func _set_orientation_stage(stage_id: String) -> void:
	_orientation_stage_id = stage_id
	_orientation_linger_sec = 0.0
	var st_def: Dictionary = ORIENTATION_STAGES.get(stage_id, {}) as Dictionary
	var wp_name: String = str(st_def.get("wp", "h2_airlock_console"))
	var target_w: Vector3 = (_waypoints[wp_name] as Vector3) if _waypoints.has(wp_name) else Vector3.ZERO
	var line_txt: String = str(st_def.get("line", ""))
	if _crew_state.has(_orientation_guide_id):
		var cs: Dictionary = _crew_state[_orientation_guide_id] as Dictionary
		var gnode: Node3D = cs["node"] as Node3D
		if str(cs["target_wp"]) != wp_name:
			var cur_wp: String = _nearest_waypoint(gnode.position)
			cs["target_wp"] = wp_name
			cs["path"] = _find_path(cur_wp, wp_name)
			cs["chat_timer"] = 0.0
			cs["chat_partner"] = ""
	orientation_stage_changed.emit(stage_id, _orientation_speaker, line_txt, target_w)


func _finish_h2_arrival_orientation(skipped: bool) -> void:
	_orientation_active = false
	_orientation_stage_id = ""
	_orientation_linger_sec = 0.0
	var econ: Object = _resolve_economy()
	if econ != null and ("arrival_orientation_completed" in econ):
		econ.set("arrival_orientation_completed", true)
	_decision_accum = DECISION_TICK_SEC
	orientation_completed.emit(skipped)


func _tick_h2_arrival_orientation(dt: float) -> void:
	if not _orientation_active:
		return
	if _cached_spe_active:
		_finish_h2_arrival_orientation(true)
		return
	if not _crew_state.has(_orientation_guide_id):
		_finish_h2_arrival_orientation(true)
		return

	var ppos: Vector3 = _orientation_player_pos_override if _orientation_player_pos_override != Vector3.INF else _cached_player_cam_pos
	if ppos == Vector3.INF:
		return

	var h2_x: float = _hab_x + 30.0
	var p_room: String = _classify_world_pos_to_room(ppos)
	var in_player_lab: bool = (p_room == "H2_PLAYER:lab_c" or p_room == "H2_PLAYER:player_lab")
	var in_h2_living: bool = (absf(ppos.x - h2_x) <= 11.2 and ppos.y >= -0.35)
	var in_h2_bsmt: bool = (absf(ppos.x - h2_x) <= 11.2 and ppos.y < -0.35)
	var gnode: Node3D = (_crew_state[_orientation_guide_id] as Dictionary)["node"] as Node3D

	match _orientation_stage_id:
		"airlock_welcome":
			if in_player_lab:
				# Zero soft-lock: player walked straight into H2 Player Lab on their own!
				_set_orientation_stage("lab_tour")
				return
			if in_h2_bsmt:
				_set_orientation_stage("lab_tour")
				return
			if in_h2_living and (ppos.distance_to(gnode.position) <= 4.5 or ppos.z < 5.0):
				_set_orientation_stage("berth_tour")
		"berth_tour":
			if in_player_lab:
				_set_orientation_stage("lab_tour")
				return
			if in_h2_bsmt:
				_set_orientation_stage("lab_tour")
				return
			var berth_stop: Vector3 = _waypoints["h2_corridor_e_n"] as Vector3
			var p_near_berth: bool = (in_h2_living and ppos.distance_to(berth_stop) <= 4.0)
			if p_near_berth:
				_orientation_linger_sec += dt
				var guide_near: bool = gnode.position.distance_to(berth_stop) <= 1.25
				if (guide_near and _orientation_linger_sec >= 0.9) or _orientation_linger_sec >= 2.0:
					_set_orientation_stage("lab_tour")
		"lab_tour":
			if in_player_lab:
				_finish_h2_arrival_orientation(false)
				return
			var lab_stop: Vector3 = _waypoints["h2_player_doorway"] as Vector3
			if in_h2_bsmt and ppos.distance_to(lab_stop) <= 3.5:
				_orientation_linger_sec += dt
				if _orientation_linger_sec >= 4.0:
					_finish_h2_arrival_orientation(false)
			else:
				_orientation_linger_sec = 0.0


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
		# Check First Sprout on Mars gathering expiry & SPE override
		if _sprout_gathering_active:
			if _cached_spe_active:
				_end_first_sprout_gathering()
			elif is_discrete_skip:
				if total_min >= _sprout_end_total_min or total_min < _sprout_start_total_min - 1.0:
					_end_first_sprout_gathering()
			elif total_min >= _sprout_end_total_min and _sim_real_clock >= _sprout_min_end_real_clock:
				_end_first_sprout_gathering()

	if _orientation_active:
		if _cached_player_cam_pos == Vector3.INF and _orientation_player_pos_override == Vector3.INF:
			_cached_player_cam_pos = _sample_player_camera_pos()
		_tick_h2_arrival_orientation(dt)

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

	if is_discrete_skip:
		_cleanup_all_actions_and_fixtures()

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
			cs["pending_path"] = [] as Array[String]
			cs["pending_target_wp"] = ""
			cs["last_station_key"] = ""
			cs["action_status_text"] = ""
			cs["in_bed_sleeping"] = false
			cs["in_toilet_stall"] = false
			cs["in_shower_stall"] = false
			cs["active_faucet_key"] = ""
			cs["active_pod_key"] = ""
			if not str(cs.get("debug_cmd", "")).is_empty():
				cs["debug_cmd"] = ""
				cs["debug_step_lbl"] = ""
				cs["debug_queue"] = [] as Array[Dictionary]
				cs["debug_hold_timer"] = 0.0

		var has_debug_override: bool = (not is_discrete_skip) and (not str(cs.get("debug_cmd", "")).is_empty())

		# High-speed fast-forward safety (> 15x): finish active choreography cleanly so nothing stalls
		if not is_discrete_skip and not has_debug_override and absf(time_scale) > ACTION_MAX_TIME_SCALE:
			if puppet != null and puppet.is_playing_action_sequence():
				puppet.stop_action_sequence(true)
			if puppet != null and (puppet.is_pants_lowered() or puppet.is_shower_active()):
				puppet.set_pants_lowered(false)
				puppet.set_shower_active(false)
			_release_crew_fixtures_if_any(cs)
			cs["in_toilet_stall"] = false
			cs["in_shower_stall"] = false
			cs["pending_path"] = [] as Array[String]

		if has_debug_override:
			var arr_dbg: bool = _step_debug_override_for_crew(cid, def, cs, puppet, node, dt)
			if arr_dbg:
				any_arrived_this_frame = true
			continue

		if run_decision_tick:
			var entry: Dictionary = _query_activity_for_minute(_cached_schedule, cid, min_in_sol)
			var target_wp: String = str(entry["wp"])
			var act_label: String = str(entry["label"])
			var station_pose: String = str(entry.get("pose", PuppetScript.POSE_IDLE))
			var entry_prop: String = str(entry.get("prop", ""))
			var entry_outfit: String = str(entry.get("outfit", ""))
			var entry_bed_state: String = str(entry.get("bed_state", ""))
			var entry_priv_door: String = str(entry.get("privacy_door", ""))

			# SPE Solar-Storm Shelter Override: awake crew immediately shelter downstairs in their hab's Storm Haven!
			var is_sched_sleep: bool = (act_label == "Sleeping")
			if _cached_spe_active and not is_sched_sleep and not bool(cs.get("force_walk", false)):
				var hab_str: String = str(def["hab"])
				var slot_i: int = int(def.get("hab_slot", 0)) % 4
				target_wp = _hab_wp(hab_str, "storm_haven_%d" % slot_i)
				act_label = "SPE Storm Shelter"
				station_pose = PuppetScript.POSE_SIT_SOFA if (slot_i % 2 == 0) else PuppetScript.POSE_CHAT
				entry_prop = "tablet"
				entry_priv_door = ""
				if entry_outfit == "shower":
					entry_outfit = "casual"
			elif _orientation_active and cid == _orientation_guide_id and not bool(cs.get("force_walk", false)):
				var ost: Dictionary = ORIENTATION_STAGES.get(_orientation_stage_id, {}) as Dictionary
				target_wp = str(ost.get("wp", "h2_airlock_console"))
				act_label = "Arrival Orientation"
				station_pose = PuppetScript.POSE_CHAT
				entry_prop = "tablet"
				entry_outfit = "work"
				entry_priv_door = ""
			elif _sprout_gathering_active and _sprout_participants.has(cid) and not bool(cs.get("force_walk", false)):
				var sp_slot: int = int(_sprout_participants[cid]) % SPROUT_SPOTS.size()
				target_wp = SPROUT_SPOTS[sp_slot]
				act_label = "First Sprout Celebration!"
				station_pose = PuppetScript.POSE_CHAT if (sp_slot % 2 == 0) else PuppetScript.POSE_IDLE
				entry_prop = "mug" if (sp_slot % 2 == 0) else "tablet"
				entry_priv_door = ""
				if entry_outfit.is_empty() or entry_outfit == "sleep" or entry_outfit == "shower":
					entry_outfit = "work" if (min_in_sol >= 480.0 and min_in_sol < 1080.0) else "casual"

			var deployed_to_block2: bool = (
				not b2_mode_lbl.is_empty()
				and not _cached_spe_active
				and not (_sprout_gathering_active and _sprout_participants.has(cid))
				and not (_orientation_active and cid == _orientation_guide_id)
				and str(def["hab"]) == "H1"
				and min_in_sol >= 450.0 and min_in_sol < 1080.0
				and act_label != "Sleeping" and act_label != "Breakfast" and act_label != "Lunch"
				and not act_label.begins_with("Morning Hygiene") and not act_label.begins_with("Morning Coffee")
				and not act_label.begins_with("Restroom") and not act_label.begins_with("Handwash")
				and not act_label.contains("Shower") and not act_label.begins_with("Breakfast Prep")
				and not act_label.begins_with("Lunch Grab")
			)
			if deployed_to_block2:
				act_label = "%s (%s)" % [b2_mode_lbl, b2_hab_name]
				station_pose = PuppetScript.POSE_SWEEP if b2_mode_lbl == "Block 2 Cleanout" else PuppetScript.POSE_CARRY_BOX
				entry_prop = "broom" if b2_mode_lbl == "Block 2 Cleanout" else "box"
				entry_outfit = "work"
			cs["deployed_to_block2"] = deployed_to_block2
			node.visible = not deployed_to_block2

			if entry_outfit.is_empty():
				if is_sched_sleep:
					entry_outfit = "sleep"
				elif station_pose == PuppetScript.POSE_HYGIENE_SHOWER or station_pose == PuppetScript.POSE_TOWEL_DRY:
					entry_outfit = "shower"
				elif station_pose == PuppetScript.POSE_GYM_TREADMILL or station_pose == PuppetScript.POSE_GYM_BIKE:
					entry_outfit = "gym"
				else:
					entry_outfit = "work"

			cs["activity"] = act_label
			cs["station_pose"] = station_pose
			cs["entry_prop"] = entry_prop
			cs["target_outfit"] = entry_outfit
			cs["entry_bed_state"] = entry_bed_state
			cs["privacy_door"] = entry_priv_door

			var defer_outfit_for_wardrobe: bool = (
				not is_discrete_skip
				and absf(time_scale) <= ACTION_MAX_TIME_SCALE
				and station_pose == PuppetScript.POSE_CHANGE_CLOTHES
				and str(cs.get("outfit", "")) != entry_outfit
			)
			if defer_outfit_for_wardrobe:
				cs["pending_outfit_target"] = entry_outfit
			elif is_discrete_skip or str(cs.get("outfit", "")) != entry_outfit:
				cs["outfit"] = entry_outfit
				cs["pending_outfit_target"] = entry_outfit
				if puppet != null and (is_discrete_skip or not puppet.is_playing_action_sequence()):
					puppet.set_outfit(entry_outfit)

			if is_discrete_skip:
				var target_pos: Vector3 = _waypoints[target_wp] as Vector3
				node.position = target_pos
				cs["current_wp"] = target_wp
				cs["target_wp"] = target_wp
				cs["path"] = [] as Array[String]
				cs["in_bed_sleeping"] = (act_label == "Sleeping")
				if _wp_facing.has(target_wp):
					node.rotation.y = float(_wp_facing[target_wp])
			elif not bool(cs.get("force_walk", false)):
				var wait_fk: String = str(cs.get("waiting_for_fixture", ""))
				if not wait_fk.is_empty():
					if str(cs.get("waiting_target_wp", "")) != target_wp:
						cs["waiting_for_fixture"] = ""
						cs["waiting_target_wp"] = ""
						cs["waiting_timer"] = 0.0
						_transition_crew_to_waypoint(cid, def, cs, puppet, node, target_wp, time_scale)
					elif _try_acquire_hygiene_lock(cid, cs, wait_fk):
						var w_goal: String = str(cs.get("waiting_target_wp", target_wp))
						cs["waiting_for_fixture"] = ""
						cs["waiting_target_wp"] = ""
						cs["waiting_timer"] = 0.0
						cs["target_wp"] = w_goal
						cs["path"] = _build_trimmed_path(node.position, w_goal)
					else:
						cs["activity"] = "Waiting for %s (Occupied)" % _fixture_display_name(wait_fk)
				elif str(cs["target_wp"]) != target_wp:
					_transition_crew_to_waypoint(cid, def, cs, puppet, node, target_wp, time_scale)

		# --- Per-frame lightweight movement, real-time choreography & articulated pose update ---
		var act_lbl: String = str(cs["activity"])
		var target_wp_cur: String = str(cs["target_wp"])
		var path_arr: Array = cs["path"] as Array
		var chat_timer: float = float(cs.get("chat_timer", 0.0))
		var move_speed: float = 0.0
		var moved_dist: float = 0.0
		var stair_dir: int = 0
		var stair_step_prog: float = 0.0

		if not is_discrete_skip and puppet != null and puppet.is_playing_action_sequence():
			puppet.step_action_sequence(dt)
			cs["pose"] = str(cs.get("station_pose", PuppetScript.POSE_IDLE))
			continue

		if chat_timer > 0.0:
			chat_timer = maxf(0.0, chat_timer - dt)
			cs["chat_timer"] = chat_timer
			if chat_timer <= 0.0:
				cs["chat_partner"] = ""
		elif not is_discrete_skip and not path_arr.is_empty():
			var mv: Dictionary = _advance_crew_along_path(cid, cs, node, dt)
			moved_dist = float(mv["moved"])
			move_speed = float(mv["speed"])
			stair_dir = int(mv["stair_dir"])
			stair_step_prog = float(mv["stair_step"])
			path_arr = cs["path"] as Array
			if path_arr.is_empty():
				cs["force_walk"] = false
				any_arrived_this_frame = true
		elif not is_discrete_skip:
			cs["on_stair_dir"] = 0
			var facing_wp_key: String = str(cs.get("current_wp", target_wp_cur)) if not str(cs.get("waiting_for_fixture", "")).is_empty() else target_wp_cur
			if _orientation_active and cid == _orientation_guide_id and ORIENTATION_STAGES.has(_orientation_stage_id):
				var o_yaw: float = float((ORIENTATION_STAGES[_orientation_stage_id] as Dictionary).get("yaw", 0.0))
				node.rotation.y = lerp_angle(node.rotation.y, o_yaw, clampf(dt * 8.0, 0.0, 1.0))
			elif _wp_facing.has(facing_wp_key):
				var goal_yaw: float = float(_wp_facing[facing_wp_key])
				node.rotation.y = lerp_angle(node.rotation.y, goal_yaw, clampf(dt * 8.0, 0.0, 1.0))

			# Trigger real-time choreographed station sequence on arrival (skip while waiting outside occupied hygiene pod!)
			if str(cs.get("waiting_for_fixture", "")).is_empty() and absf(time_scale) <= ACTION_MAX_TIME_SCALE and node.visible and not bool(cs.get("deployed_to_block2", false)):
				var station_pose_cur: String = str(cs.get("station_pose", PuppetScript.POSE_IDLE))
				var st_key: String = "%s|%s|%s" % [target_wp_cur, station_pose_cur, act_lbl]
				if str(cs.get("last_station_key", "")) != st_key:
					cs["last_station_key"] = st_key
					if _trigger_station_choreography(cid, def, cs, puppet, target_wp_cur, station_pose_cur, act_lbl, str(cs.get("entry_prop", "")), str(cs.get("target_outfit", "work"))):
						puppet.step_action_sequence(0.0)
						cs["pose"] = station_pose_cur
						continue

		# Resolve active articulated pose & look-at target (suppresses player glance in sleep/shower/toilet/changing!)
		var is_walking: bool = not path_arr.is_empty() and chat_timer <= 0.0
		var is_waiting_hyg: bool = (not is_walking) and (not str(cs.get("waiting_for_fixture", "")).is_empty())
		var is_sleeping: bool = (act_lbl == "Sleeping" and path_arr.is_empty())
		var active_pose: String = str(cs.get("station_pose", PuppetScript.POSE_IDLE))
		if is_walking:
			if stair_dir > 0:
				active_pose = PuppetScript.POSE_STAIR_UP
			elif stair_dir < 0:
				active_pose = PuppetScript.POSE_STAIR_DOWN
			else:
				active_pose = PuppetScript.POSE_WALK
		elif is_waiting_hyg:
			active_pose = PuppetScript.POSE_IDLE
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
		elif (
			not is_sleeping
			and stair_dir == 0
			and active_pose != PuppetScript.POSE_HYGIENE_SHOWER
			and active_pose != PuppetScript.POSE_HYGIENE_TOILET
			and active_pose != PuppetScript.POSE_CHANGE_CLOTHES
			and _cached_player_cam_pos != Vector3.INF
		):
			var glance_d2: float = (
				SPROUT_GLANCE_DIST_SQ
				if ((_sprout_gathering_active and _sprout_participants.has(cid)) or (_orientation_active and cid == _orientation_guide_id))
				else PLAYER_GLANCE_DIST_SQ
			)
			if node.position.distance_squared_to(_cached_player_cam_pos) <= glance_d2:
				look_target = _cached_player_cam_pos

		if puppet != null and node.visible:
			puppet.set_activity_pose(active_pose, 0.0 if is_discrete_skip else dt, move_speed, look_target, moved_dist, stair_step_prog)
		cs["pose"] = active_pose

	# 10 Hz NPC Auto-Opening Interior SlideDoors (respecting privacy stalls & private berths!)
	if not is_discrete_skip:
		_tick_npc_slide_doors(dt)

	# Second pass (runs ONLY on 4 Hz decision tick, discrete skip, or arrival -> always complete 11-crew occupancy + audio triggers!)
	if run_decision_tick or any_arrived_this_frame:
		var trig_cnc: bool = false
		var trig_med_cent: bool = false
		var trig_keiko_bsc: bool = false
		var trig_tessa_hood: bool = false
		var trig_kwame_saw: bool = false
		var trig_mei_crusher: bool = false
		var trig_mateo_guitar: bool = false
		var trig_h3_hifi: bool = false
		var trig_showers: Array[String] = []
		var trig_vanities: Array[String] = []
		var trig_toilets: Array[String] = []
		var trig_galley: Array[String] = []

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
			var pose_cur: String = str(cs.get("pose", PuppetScript.POSE_IDLE))

			var prop_kind: String = _select_carried_prop(cid, act_lbl, target_wp_cur, is_sleeping, str(cs.get("entry_prop", "")), pose_cur)
			if str(cs.get("carried_prop", "")) != prop_kind:
				cs["carried_prop"] = prop_kind
				if puppet != null:
					puppet.set_carried_prop(prop_kind)

			# Sync 4-state HabBedController sheets (NEVER touches H2_PLAYER:berth4! Skip while live bed morph ActionSequence owns sheet!)
			if puppet == null or not puppet.is_playing_action_sequence() or is_discrete_skip:
				_sync_bed_state_for_crew(cid, cs, is_sleeping, path_arr.is_empty(), is_discrete_skip, min_in_sol)

			# Gently close privacy door when arrived at private block (NEVER closes if player is inside room!)
			var priv_door_tag: String = str(cs.get("privacy_door", ""))
			if not priv_door_tag.is_empty() and path_arr.is_empty() and not deployed_b2:
				_apply_privacy_door_for_crew(cid, str(def["hab"]), priv_door_tag)

			var display_act: String = act_lbl
			var act_sub: String = str(cs.get("action_status_text", ""))
			if not act_sub.is_empty() and puppet != null and puppet.is_playing_action_sequence():
				display_act = act_sub
			elif chat_timer > 0.0 and not str(cs.get("chat_partner_name", "")).is_empty():
				display_act = "Chatting w/ %s" % str(cs["chat_partner_name"])
			elif is_walking:
				display_act = "%s (Walking)" % act_lbl
			if puppet != null:
				puppet.set_status_text("%s\n%s" % [str(def["name"]), display_act])

			# Detect active H1 Countermeasure Gym usage (from ANY hab's crew!)
			var at_station: bool = (not deployed_b2 and not is_sleeping and path_arr.is_empty() and chat_timer <= 0.0)
			if target_wp_cur == "bsmt_gym_treadmill" and node.position.distance_squared_to(_waypoints["bsmt_gym_treadmill"] as Vector3) < 0.7225:
				treadmill_busy = true
			elif target_wp_cur == "bsmt_gym_bike" and node.position.distance_squared_to(_waypoints["bsmt_gym_bike"] as Vector3) < 0.7225:
				bike_busy = true

			# Update live audio triggers when crew is actively operating a machine/stall/galley fixture
			if at_station:
				if target_wp_cur == "bsmt_fab" or target_wp_cur == "bsmt_fab_cnc" or target_wp_cur == "bsmt_fab_drill_grind":
					trig_cnc = true
				elif target_wp_cur == "bsmt_med_bench":
					trig_med_cent = true
				elif target_wp_cur == "h2_keiko_bsc":
					trig_keiko_bsc = true
				elif target_wp_cur == "h2_tessa_scrubber":
					trig_tessa_hood = true
				elif target_wp_cur == "h2_kwame_saw":
					trig_kwame_saw = true
				elif target_wp_cur == "h3_mei_crusher":
					trig_mei_crusher = true
				elif cid == "mateo" and pose_cur == PuppetScript.POSE_PLAY_GUITAR:
					trig_mateo_guitar = true
				elif target_wp_cur == "h3_ollie_nas" or target_wp_cur == "h3_lounge_tv_1" or target_wp_cur == "h3_lounge_tv_2":
					trig_h3_hifi = true

				var hab_tag: String = _wp_hab_tag(target_wp_cur)
				if target_wp_cur.ends_with("hyg_w_shower"):
					_append_unique(trig_showers, hab_tag + "_W")
				elif target_wp_cur.ends_with("hyg_e_shower"):
					_append_unique(trig_showers, hab_tag + "_E")
				elif target_wp_cur.ends_with("hyg_w_vanity") or target_wp_cur.ends_with("hyg_w"):
					_append_unique(trig_vanities, hab_tag + "_W")
				elif target_wp_cur.ends_with("hyg_e_vanity") or target_wp_cur.ends_with("hyg_e"):
					_append_unique(trig_vanities, hab_tag + "_E")
				elif target_wp_cur.ends_with("hyg_w_toilet"):
					_append_unique(trig_toilets, hab_tag + "_W")
				elif target_wp_cur.ends_with("hyg_e_toilet"):
					_append_unique(trig_toilets, hab_tag + "_E")
				elif target_wp_cur.ends_with("galley_stove"):
					_append_unique(trig_galley, hab_tag + "_stove")
				elif target_wp_cur.ends_with("galley_sink"):
					_append_unique(trig_galley, hab_tag + "_sink")
				elif target_wp_cur.ends_with("galley_coffee") or target_wp_cur == "h2_tessa_coffee":
					_append_unique(trig_galley, hab_tag + "_coffee")

			# Track live room key & logical awake occupancy (sleeping NPCs NEVER turn lights on!)
			var room_key: String = _classify_world_pos_to_room(node.position)
			cs["room_key"] = room_key if not deployed_b2 else ""
			cs["is_awake"] = not is_sleeping
			if not is_sleeping and not deployed_b2 and not room_key.is_empty():
				awake_occ[room_key] = int(awake_occ.get(room_key, 0)) + 1

		_active_audio_triggers = {
			"h1_cnc_active": trig_cnc,
			"h1_gym_treadmill": treadmill_busy,
			"h1_gym_bike": bike_busy,
			"h1_med_centrifuge": trig_med_cent,
			"h2_keiko_bsc": trig_keiko_bsc,
			"h2_tessa_hood": trig_tessa_hood,
			"h2_kwame_saw": trig_kwame_saw,
			"h3_mei_crusher": trig_mei_crusher,
			"h1_mateo_guitar": trig_mateo_guitar,
			"h3_hifi_active": trig_h3_hifi,
			"showers": trig_showers,
			"vanities": trig_vanities,
			"toilets": trig_toilets,
			"galley_active": trig_galley,
		}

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


static func _wp_hab_tag(wp: String) -> String:
	if wp.begins_with("h2_"):
		return "H2"
	if wp.begins_with("h3_"):
		return "H3"
	return "H1"


static func _wp_hab_key(wp: String) -> String:
	if wp.begins_with("h2_"):
		return "H2_PLAYER"
	if wp.begins_with("h3_"):
		return "H3"
	return "H1"


static func _append_unique(arr: Array[String], val: String) -> void:
	if not arr.has(val):
		arr.append(val)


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
		if _orientation_active and cid == _orientation_guide_id:
			continue
		if _sprout_gathering_active and _sprout_participants.has(cid):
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


func get_crew_outfit(crew_id: String) -> String:
	if _crew_state.has(crew_id):
		return str((_crew_state[crew_id] as Dictionary).get("outfit", "work"))
	return "work"


func get_bed_state(bed_key: String) -> String:
	_resolve_bed_controllers()
	if _bed_controllers.has(bed_key):
		var bc: Node = _bed_controllers[bed_key] as Node
		if is_instance_valid(bc) and bc.has_method("get_bedding_state"):
			return str(bc.call("get_bedding_state"))
	return str(_bed_states.get(bed_key, "made"))


func _resolve_bed_controllers() -> void:
	if _beds_cached or not is_inside_tree():
		return
	var nodes := get_tree().get_nodes_in_group("hab_beds")
	if nodes.is_empty():
		return
	_beds_cached = true
	for nd in nodes:
		var bk := str(nd.get("bed_key"))
		# STRICTLY NEVER touch Player's H2 Berth 4 bed!
		if bk.is_empty() or bk == "H2_PLAYER:berth4":
			continue
		_bed_controllers[bk] = nd


func _resolve_hab_doors() -> void:
	if _doors_cached or not is_inside_tree():
		return
	var list := get_tree().get_nodes_in_group("room_occupancy_lighting")
	if list.is_empty():
		return
	var sb: Node = list[0] as Node
	var hd: Variant = sb.get("_hab_doors")
	if hd is Dictionary:
		_hab_doors_cache = hd as Dictionary
		_doors_cached = true


func _sync_bed_state_for_crew(
	cid: String, cs: Dictionary, is_sleeping: bool, arrived: bool, is_discrete_skip: bool, min_in_sol: float
) -> void:
	if not CREW_BED_KEYS.has(cid):
		return
	var bed_key: String = str(CREW_BED_KEYS[cid])
	if bed_key == "H2_PLAYER:berth4":
		return
	_resolve_bed_controllers()
	var desired: String = ""
	if DEEP_ROUTINE_CREW.has(cid):
		var cur_bs: String = str(cs.get("entry_bed_state", ""))
		if is_discrete_skip:
			desired = _resolve_deep_bed_state_at_minute(cid, min_in_sol, is_sleeping)
		elif not cur_bs.is_empty() and arrived:
			desired = cur_bs
	else:
		# H1 & H3 berths: tucked_occupied while sleeping, messy right after waking before leaving berth, made once up!
		if is_sleeping:
			desired = "tucked_occupied"
		elif is_discrete_skip or arrived:
			var act_s: String = str(cs.get("activity", ""))
			if act_s == "Wind Down" or act_s.begins_with("Evening Hygiene"):
				desired = "folded_back"
			elif min_in_sol < 430.0 and act_s.begins_with("Morning Hygiene"):
				desired = "messy"
			else:
				desired = "made"

	if desired.is_empty():
		return
	if str(_bed_states.get(bed_key, "")) == desired:
		return
	_bed_states[bed_key] = desired
	if _bed_controllers.has(bed_key):
		var bc: Node = _bed_controllers[bed_key] as Node
		if is_instance_valid(bc) and bc.has_method("set_bedding_state"):
			bc.call("set_bedding_state", desired)


func _resolve_deep_bed_state_at_minute(cid: String, minute_in_sol: float, is_sleeping: bool) -> String:
	var all_blocks: Dictionary = _cached_schedule.get("blocks", {}) as Dictionary
	if not all_blocks.has(cid):
		return "tucked_occupied" if is_sleeping else "made"
	var blocks: Array = all_blocks[cid] as Array
	var latest: String = "tucked_occupied" if is_sleeping else "made"
	for blk_v in blocks:
		var b: Dictionary = blk_v as Dictionary
		if float(b["start"]) > minute_in_sol + 0.001:
			break
		var bs: String = str(b.get("bed_state", ""))
		if not bs.is_empty():
			latest = bs
	return latest


func _apply_privacy_door_for_crew(cid: String, hab_name: String, priv_tag: String) -> void:
	_resolve_hab_doors()
	if not _hab_doors_cache.has(hab_name):
		return
	var hab_doors: Dictionary = _hab_doors_cache[hab_name] as Dictionary
	var door_key: String = ""
	if priv_tag == "berth":
		if CREW_BED_KEYS.has(cid):
			var parts: PackedStringArray = str(CREW_BED_KEYS[cid]).split(":")
			if parts.size() == 2:
				door_key = parts[1]
	elif priv_tag == "hyg_w":
		door_key = "hygiene_w"
	elif priv_tag == "hyg_e":
		door_key = "hygiene_e"
	if door_key.is_empty() or not hab_doors.has(door_key):
		return

	# NEVER close the door if player is inside that exact room or standing in its proximity trigger!
	var room_key := hab_name + ":" + door_key
	if _cached_player_cam_pos != Vector3.INF:
		if _classify_world_pos_to_room(_cached_player_cam_pos) == room_key:
			return
	var door: Node = hab_doors[door_key] as Node
	if door == null or not is_instance_valid(door):
		return
	if int(door.get("_bodies_near")) > 0:
		return
	if door.has_method("get_openness") and float(door.call("get_openness")) > 0.05:
		if door.has_method("set_openness"):
			door.call("set_openness", 0.0)


static func _select_carried_prop(
	cid: String, act_label: String, target_wp: String, is_sleeping: bool, explicit_prop: String = "", active_pose: String = ""
) -> String:
	if is_sleeping:
		return ""
	if active_pose == PuppetScript.POSE_HYGIENE_TOILET or active_pose == PuppetScript.POSE_HYGIENE_SHOWER:
		return ""
	# Deep-routine explicit props (toothbrush, towel, sponge, water_bottle, mug, dish, broom, tablet, core) always take priority!
	if not explicit_prop.is_empty():
		return explicit_prop
	if (
		act_label.begins_with("Morning Hygiene")
		or act_label.begins_with("Evening Hygiene")
		or act_label.begins_with("Restroom")
		or act_label.begins_with("Handwash")
		or act_label.contains("Shower")
		or act_label.begins_with("H1 Gym")
		or act_label == "Wind Down"
		or active_pose == PuppetScript.POSE_CHANGE_CLOTHES
		or active_pose == PuppetScript.POSE_MAKE_BED
		or active_pose == PuppetScript.POSE_STRETCH_WAKE
		or active_pose == PuppetScript.POSE_GROOM_HAIR
	):
		return ""
	# Mateo's travel acoustic guitar leaves his H1 B3 wall cradle whenever he heads to H1 Lounge rec!
	if cid == "mateo" and (
		act_label == "Lounge TV / Movie"
		or act_label == "Playing Cards"
		or act_label == "Acoustic Guitar Jam"
		or target_wp.begins_with("lounge_")
	):
		return "guitar"
	# Personal mug / Cal's thermos for coffee, tea, breakfast, brunch, lunch & dinner
	if (
		act_label.begins_with("Morning Coffee")
		or act_label == "Breakfast"
		or act_label == "Communal Brunch"
		or act_label == "Lunch"
		or act_label == "Dinner"
		or act_label.contains("Coffee")
		or act_label.contains("Tea")
	):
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
# PURE DETERMINISTIC SEEDED-RANDOM HUMAN DAILY SCHEDULE BUILDER (ALL 11 CREW)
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


static func _earliest_free_slot(ivs: Array, desired_start: float, duration: float, pad: float = 0.20) -> float:
	var cand: float = desired_start
	for iv_v in ivs:
		var iv: Array = iv_v as Array
		var s0: float = float(iv[0])
		var e0: float = float(iv[1])
		if cand + duration + pad <= s0:
			break
		if cand < e0 + pad:
			cand = e0 + pad
	return cand


static func _insert_booking(ivs: Array, s0: float, e0: float) -> void:
	ivs.append([s0, e0])
	ivs.sort_custom(func(a: Array, b: Array) -> bool: return float(a[0]) < float(b[0]))


static func _reserve_fixture_slot(
	pod_bookings: Dictionary, hab: String, side: String, fixture: String, desired_start: float, duration: float
) -> Dictionary:
	## Strict same-side, per-fixture zero-collision hygiene booking (toilet / shower / vanity independent!).
	var eff_side: String = side if (side == "hyg_w" or side == "hyg_e") else "hyg_w"
	var eff_fix: String = fixture if HYGIENE_FIXTURES.has(fixture) else "toilet"
	var hab_d: Dictionary = pod_bookings[hab] as Dictionary
	var side_d: Dictionary = hab_d[eff_side] as Dictionary
	var ivs: Array = side_d[eff_fix] as Array
	var st: float = _earliest_free_slot(ivs, desired_start, duration, 0.20)
	_insert_booking(ivs, st, st + duration)
	return {
		"pod": 0 if eff_side == "hyg_w" else 1,
		"tag": eff_side,
		"fixture": eff_fix,
		"start": st,
		"end": st + duration,
	}


static func _reserve_fixture_pair(
	pod_bookings: Dictionary,
	hab: String,
	side: String,
	fix_a: String,
	dur_a: float,
	fix_b: String,
	dur_b: float,
	desired_start: float
) -> Dictionary:
	## Books two consecutive independent fixtures (e.g. toilet -> vanity OR shower -> vanity) strictly on `side`
	## so two same-side crew can use shower & toilet concurrently, while never double-booking the same fixture!
	var eff_side: String = side if (side == "hyg_w" or side == "hyg_e") else "hyg_w"
	var fa: String = fix_a if HYGIENE_FIXTURES.has(fix_a) else "toilet"
	if dur_b <= 0.01 or fix_b.is_empty():
		return _reserve_fixture_slot(pod_bookings, hab, eff_side, fa, desired_start, dur_a)
	var fb: String = fix_b if HYGIENE_FIXTURES.has(fix_b) else "vanity"
	var hab_d: Dictionary = pod_bookings[hab] as Dictionary
	var side_d: Dictionary = hab_d[eff_side] as Dictionary
	var ivs_a: Array = side_d[fa] as Array
	var ivs_b: Array = side_d[fb] as Array
	const PAD: float = 0.20

	var cand: float = desired_start
	for _iter in range(24):
		var s_a: float = _earliest_free_slot(ivs_a, cand, dur_a, PAD)
		var s_b_need: float = s_a + dur_a
		var s_b: float = _earliest_free_slot(ivs_b, s_b_need, dur_b, PAD)
		if absf(s_b - s_b_need) < 0.001:
			cand = s_a
			break
		cand = s_b - dur_a
		if cand < s_a:
			cand = s_a + 0.25

	var final_a: float = _earliest_free_slot(ivs_a, cand, dur_a, PAD)
	var final_b: float = _earliest_free_slot(ivs_b, final_a + dur_a, dur_b, PAD)
	_insert_booking(ivs_a, final_a, final_a + dur_a)
	_insert_booking(ivs_b, final_b, final_b + dur_b)
	return {
		"pod": 0 if eff_side == "hyg_w" else 1,
		"tag": eff_side,
		"start": final_a,
		"mid": final_b,
		"end": final_b + dur_b,
	}


static func _reserve_pod_slot(
	pod_bookings: Dictionary, hab: String, desired_start: float, duration: float,
	side: String = "hyg_w", fixture: String = "toilet"
) -> Dictionary:
	return _reserve_fixture_slot(pod_bookings, hab, side, fixture, desired_start, duration)


static func _splice_block(blocks: Array[Dictionary], sub: Dictionary) -> Array[Dictionary]:
	## Cleanly inserts `sub` into a sorted contiguous block timeline without overlaps or gaps.
	var ss: float = float(sub["start"])
	var se: float = float(sub["end"])
	if se <= ss + 0.001:
		return blocks
	var out: Array[Dictionary] = []
	var inserted: bool = false
	for b in blocks:
		var bs: float = float(b["start"])
		var be: float = float(b["end"])
		if be <= ss + 0.0001:
			out.append(b)
		elif bs >= se - 0.0001:
			if not inserted:
				out.append(sub)
				inserted = true
			out.append(b)
		else:
			if bs < ss - 0.0001:
				var left: Dictionary = b.duplicate()
				left["end"] = ss
				out.append(left)
			if not inserted:
				out.append(sub)
				inserted = true
			if be > se + 0.0001:
				var right: Dictionary = b.duplicate()
				right["start"] = se
				out.append(right)
	if not inserted:
		out.append(sub)
	return out


static func _find_base_hab_at(blocks: Array[Dictionary], minute: float, default_hab: String) -> String:
	for b in blocks:
		if minute >= float(b["start"]) and minute < float(b["end"]):
			return _wp_hab_key(str(b["wp"]))
	return default_hab


static func build_sol_schedule(sol_index: int) -> Dictionary:
	var is_rest_day: bool = (sol_index > 0 and sol_index % 7 == 0)
	var wake_mins: Dictionary = {}
	var sleep_in_mins: Dictionary = {}
	var wake_order_by_hab: Dictionary = {"H1": [], "H2_PLAYER": [], "H3": []}
	var crew_by_hab: Dictionary = {"H1": [] as Array[String], "H2_PLAYER": [] as Array[String], "H3": [] as Array[String]}

	# Zero-collision per-hab, per-side, per-fixture hygiene bookings across the entire sol:
	# hab -> { "hyg_w": {"toilet": [], "shower": [], "vanity": []}, "hyg_e": {"toilet": [], "shower": [], "vanity": []} }
	var pod_bookings: Dictionary = {
		"H1": {
			"hyg_w": {"toilet": [], "shower": [], "vanity": []},
			"hyg_e": {"toilet": [], "shower": [], "vanity": []},
		},
		"H2_PLAYER": {
			"hyg_w": {"toilet": [], "shower": [], "vanity": []},
			"hyg_e": {"toilet": [], "shower": [], "vanity": []},
		},
		"H3": {
			"hyg_w": {"toilet": [], "shower": [], "vanity": []},
			"hyg_e": {"toilet": [], "shower": [], "vanity": []},
		},
	}

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		var hab: String = str(def["hab"])
		var jitter: float = (_rand_unit(sol_index, idx, 101) * 36.0) - 18.0 # +/-18 min biological wake jitter
		var w_min: float = float(def["wake_base_min"]) + jitter
		wake_mins[cid] = w_min
		var actual_wake: float = w_min + (48.0 + _rand_unit(sol_index, idx, 109) * 12.0 if is_rest_day else 0.0)
		sleep_in_mins[cid] = actual_wake
		(wake_order_by_hab[hab] as Array).append({"id": cid, "idx": idx, "wake": actual_wake, "hab": hab})
		(crew_by_hab[hab] as Array).append(cid)

	# --- Rotating Galley Duty Roster Per Hab (Zero Double-Duty: dinner_cook != dinner_dish!) ---
	var galley_roster: Dictionary = {}
	for hab_key in crew_by_hab.keys():
		var hab: String = str(hab_key)
		var hlist: Array = crew_by_hab[hab] as Array
		var hc: int = hlist.size()
		galley_roster[hab] = {
			"bfast_cook": str(hlist[sol_index % hc]),
			"dinner_cook": str(hlist[(sol_index + 1) % hc]),
			"dinner_dish": str(hlist[(sol_index + 2) % hc]),
		}

	# --- Morning Hygiene: Restroom FIRST (3.5-4.5 min toilet -> 4.5-5.5 min vanity = 8.0-10.0 min total!) ---
	# NOTE: Hab 2 deep-routine crew (keiko, tessa, kwame) reserve ALL their own pod slots directly via pod_allocator!
	var morning_hyg: Dictionary = {}
	for hab_key in wake_order_by_hab.keys():
		var hab: String = str(hab_key)
		var arr: Array = wake_order_by_hab[hab] as Array
		arr.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["wake"]) < float(b["wake"]))
		for item in arr:
			var cid: String = str(item["id"])
			var cidx: int = int(item["idx"])
			var w: float = float(item["wake"])
			if DEEP_ROUTINE_CREW.has(cid):
				morning_hyg[cid] = {"hyg_end": w + 14.0}
				continue
			var toilet_dur: float = 3.6 + _rand_unit(sol_index, cidx, 121) * 0.9 # 3.6..4.5 min
			var vanity_dur: float = 4.6 + _rand_unit(sol_index, cidx, 131) * 0.9 # 4.6..5.5 min
			var my_side: String = str(CREW_HYGIENE_SIDE.get(cid, "hyg_w"))
			var slot: Dictionary = _reserve_fixture_pair(pod_bookings, hab, my_side, "toilet", toilet_dur, "vanity", vanity_dur, w)
			var start_hyg: float = float(slot["start"])
			var ptag: String = str(slot["tag"])
			morning_hyg[cid] = {
				"wait_coffee": (start_hyg > w + 0.5),
				"hyg_start": start_hyg,
				"toilet_end": float(slot.get("mid", start_hyg + toilet_dur)),
				"hyg_end": float(slot["end"]),
				"toilet_wp": _hab_wp(hab, ptag + "_toilet"),
				"vanity_wp": _hab_wp(hab, ptag + "_vanity"),
				"pod_tag": ptag,
			}

	# --- Evening Recreation & 3-Window Rotating NASA Countermeasure Gym Schedule ---
	var rec_summary: Dictionary = compute_evening_rec(sol_index)
	var rec_assign: Dictionary = rec_summary["assignments"] as Dictionary
	var gym_slots_w3: Dictionary = rec_summary["gym_slots"] as Dictionary # Window 3 Evening (0=treadmill, 1=bike)

	# Window 1 Morning Gym (06:30-07:20 = 390..440, max 2: treadmill & bike; early birds not in W3, workday only!)
	# Window 2 Pre-Dinner Gym (16:30-17:20 = 990..1040, max 3: treadmill, bike, rack; crew not in W1/W3!)
	var gym_w1_assign: Dictionary = {} # cid -> {"wp": ..., "pose": ..., "lbl": ..., "start": ..., "end": ...}
	var gym_w2_assign: Dictionary = {}
	var gym_all_today: Dictionary = {} # cid -> true if crewmember has ANY gym session today
	for cid_w3 in gym_slots_w3.keys():
		gym_all_today[str(cid_w3)] = true

	if not is_rest_day:
		var w1_equip := [
			["bsmt_gym_treadmill", PuppetScript.POSE_GYM_TREADMILL, "H1 Gym (Morning Run)"],
			["bsmt_gym_bike", PuppetScript.POSE_GYM_BIKE, "H1 Gym (Morning Cycle)"],
		]
		var w1_used: int = 0
		for idx in range(CREW_DEFS.size()):
			if w1_used >= 2:
				break
			var def: Dictionary = CREW_DEFS[idx]
			var cid: String = str(def["id"])
			if gym_all_today.has(cid):
				continue
			# Only early birds who finish morning hygiene by 06:22 (382 min) & hit 4-5x/week cadence
			var mh_e: float = float((morning_hyg[cid] as Dictionary)["hyg_end"])
			if mh_e <= 385.0 and ((sol_index + idx * 2) % 7) in [0, 3]:
				var eq: Array = w1_equip[w1_used]
				gym_w1_assign[cid] = {
					"wp": str(eq[0]), "pose": str(eq[1]), "lbl": str(eq[2]),
					"start": 390.0, "end": 438.0,
				}
				gym_all_today[cid] = true
				w1_used += 1

		var w2_equip := [
			["bsmt_gym_treadmill", PuppetScript.POSE_GYM_TREADMILL, "H1 Gym (Pre-Dinner Run)"],
			["bsmt_gym_bike", PuppetScript.POSE_GYM_BIKE, "H1 Gym (Pre-Dinner Cycle)"],
			["bsmt_gym_rack", PuppetScript.POSE_WORK_BENCH, "H1 Gym (Resistive Rack)"],
		]
		var w2_used: int = 0
		for idx in range(CREW_DEFS.size()):
			if w2_used >= 3:
				break
			var def: Dictionary = CREW_DEFS[idx]
			var cid: String = str(def["id"])
			if gym_all_today.has(cid):
				continue
			# Avoid dinner cook colliding with pre-dinner gym
			var h_roster: Dictionary = galley_roster[str(def["hab"])] as Dictionary
			if str(h_roster["dinner_cook"]) == cid:
				continue
			if ((sol_index + idx) % 7) in [1, 2, 4, 5]:
				var eq2: Array = w2_equip[w2_used]
				gym_w2_assign[cid] = {
					"wp": str(eq2[0]), "pose": str(eq2[1]), "lbl": str(eq2[2]),
					"start": 990.0, "end": 1036.0,
				}
				gym_all_today[cid] = true
				w2_used += 1

	var collab_mode: int = _hash_u32(sol_index, 99, 911) % 3
	var h3_game_slot: int = 0
	var schedules: Dictionary = {}

	# Pass 0: Hab 2 Hyper-Detailed Daily Routines (Keiko & Tessa -> hyg_w, Kwame -> hyg_e; per-fixture independent booking!)
	var h2_pod_alloc := func(side: String, fix_a: String, dur_a: float, fix_b: String, dur_b: float, desired_start: float) -> Dictionary:
		return _reserve_fixture_pair(pod_bookings, "H2_PLAYER", side, fix_a, dur_a, fix_b, dur_b, desired_start)
	var h2_order: Array = (wake_order_by_hab["H2_PLAYER"] as Array).duplicate()
	h2_order.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["wake"]) < float(b["wake"]))
	for h2_item in h2_order:
		var cid: String = str(h2_item["id"])
		var cidx: int = int(h2_item["idx"])
		var def_h2: Dictionary = CREW_DEFS[cidx]
		var actual_wake_h2: float = float(sleep_in_mins[cid])
		var bed_target_h2: float = maxf(1302.0, float(def_h2["bed_base_min"]) + (_rand_unit(sol_index, cidx, 505) * 16.0 - 8.0))
		var rec_type_h2: String = str(rec_assign[cid])
		var gym_win_h2: Dictionary = {"window": 0}
		if gym_w1_assign.has(cid):
			gym_win_h2 = (gym_w1_assign[cid] as Dictionary).duplicate()
			gym_win_h2["window"] = 1
		elif gym_w2_assign.has(cid):
			gym_win_h2 = (gym_w2_assign[cid] as Dictionary).duplicate()
			gym_win_h2["window"] = 2
		elif rec_type_h2 == "GYM":
			var slot_w3: int = int(gym_slots_w3.get(cid, 0))
			gym_win_h2 = {
				"window": 3,
				"wp": "bsmt_gym_treadmill" if slot_w3 == 0 else "bsmt_gym_bike",
				"pose": PuppetScript.POSE_GYM_TREADMILL if slot_w3 == 0 else PuppetScript.POSE_GYM_BIKE,
				"lbl": "H1 Gym (Treadmill)" if slot_w3 == 0 else "H1 Gym (Cycle)",
				"start": 1165.0,
				"end": 1220.0,
			}
		var h2_roster: Dictionary = galley_roster["H2_PLAYER"] as Dictionary
		match cid:
			"keiko":
				schedules[cid] = KeikoDeepRoutine.build_deep_schedule(
					sol_index, actual_wake_h2, bed_target_h2, h2_pod_alloc,
					h2_roster, gym_win_h2, rec_type_h2, collab_mode, is_rest_day
				)
			"tessa":
				schedules[cid] = TessaDeepRoutine.build_deep_schedule(
					sol_index, actual_wake_h2, bed_target_h2, h2_pod_alloc,
					h2_roster, gym_win_h2, rec_type_h2, collab_mode, is_rest_day
				)
			"kwame":
				schedules[cid] = KwameDeepRoutine.build_deep_schedule(
					sol_index, actual_wake_h2, bed_target_h2, h2_pod_alloc,
					h2_roster, gym_win_h2, rec_type_h2, collab_mode, is_rest_day
				)

	# Pass 1: Build base contiguous daily timelines per H1/H3 crewmember (wake -> meals -> shifts/rest -> rec -> sleep)
	var post_gym_showers_queue: Array[Dictionary] = []
	var dirty_showers_queue: Array[Dictionary] = []
	var workday_toilets_queue: Array[Dictionary] = []
	var prebed_hyg_queue: Array[Dictionary] = []

	for idx in range(CREW_DEFS.size()):
		var def: Dictionary = CREW_DEFS[idx]
		var cid: String = str(def["id"])
		if DEEP_ROUTINE_CREW.has(cid):
			continue
		var hab: String = str(def["hab"])
		var h_roster: Dictionary = galley_roster[hab] as Dictionary
		var is_bfast_cook: bool = (str(h_roster["bfast_cook"]) == cid)
		var is_dinner_cook: bool = (str(h_roster["dinner_cook"]) == cid)
		var is_dinner_dish: bool = (str(h_roster["dinner_dish"]) == cid)

		var actual_wake: float = float(sleep_in_mins[cid])
		var mh: Dictionary = morning_hyg[cid] as Dictionary
		var hyg_start: float = float(mh["hyg_start"])
		var toilet_end: float = float(mh["toilet_end"])
		var hyg_end: float = float(mh["hyg_end"])
		var coffee_wp: String = "h2_tessa_coffee" if cid == "tessa" else _hab_wp(hab, "galley_coffee")

		var blocks: Array[Dictionary] = []
		blocks.append(_blk(0.0, actual_wake, str(def["berth_wp"]), "Sleeping", PuppetScript.POSE_SLEEP_SUPINE))
		if bool(mh["wait_coffee"]):
			blocks.append(_blk(actual_wake, hyg_start, coffee_wp, "Morning Coffee (HYG Full)", PuppetScript.POSE_IDLE, "mug"))
		blocks.append(_blk(hyg_start, toilet_end, str(mh["toilet_wp"]), "Morning Hygiene (Restroom)", PuppetScript.POSE_HYGIENE_TOILET))
		blocks.append(_blk(toilet_end, hyg_end, str(mh["vanity_wp"]), "Morning Hygiene (Vanity)", PuppetScript.POSE_HYGIENE_VANITY))

		# Morning Gym (Window 1) + mandatory post-gym shower BEFORE breakfast if assigned!
		var bfast_start: float = hyg_end
		if gym_w1_assign.has(cid):
			var gw1: Dictionary = gym_w1_assign[cid] as Dictionary
			var g1_s: float = maxf(hyg_end, float(gw1["start"]))
			var g1_e: float = float(gw1["end"])
			if g1_s > hyg_end + 0.5:
				blocks.append(_blk(hyg_end, g1_s, coffee_wp, "Pre-Workout Hydration", PuppetScript.POSE_IDLE, "water_bottle"))
			blocks.append(_blk(g1_s, g1_e, str(gw1["wp"]), str(gw1["lbl"]), str(gw1["pose"])))
			# Immediate mandatory post-gym shower strictly on crewmember's own side (7.0 min shower + 2.0 min vanity)
			var sh1_side: String = str(CREW_HYGIENE_SIDE.get(cid, "hyg_w"))
			var sh1: Dictionary = _reserve_fixture_pair(pod_bookings, hab, sh1_side, "shower", 7.0, "vanity", 2.0, g1_e + 1.0)
			if float(sh1["start"]) > g1_e + 0.2:
				blocks.append(_blk(g1_e, float(sh1["start"]), coffee_wp, "Post-Gym Cool Down", PuppetScript.POSE_IDLE, "water_bottle"))
			var sh1_tag: String = str(sh1["tag"])
			var sh1_mid: float = float(sh1.get("mid", float(sh1["start"]) + 7.0))
			blocks.append(_blk(float(sh1["start"]), sh1_mid, _hab_wp(hab, sh1_tag + "_shower"), "Post-Gym Shower", PuppetScript.POSE_HYGIENE_SHOWER))
			blocks.append(_blk(sh1_mid, float(sh1["end"]), _hab_wp(hab, sh1_tag + "_vanity"), "Post-Gym Vanity", PuppetScript.POSE_HYGIENE_VANITY))
			bfast_start = float(sh1["end"])

		# Rotating Breakfast Cook Prep (15 min at galley_stove) -> Seated Breakfast / Sol-7 Communal Brunch
		if is_bfast_cook and not gym_w1_assign.has(cid):
			var prep_e: float = bfast_start + 15.0
			blocks.append(_blk(bfast_start, prep_e, _hab_wp(hab, "galley_stove"), "Breakfast Prep", PuppetScript.POSE_COOK_PREP, "dish"))
			bfast_start = prep_e
		var bfast_dur: float = (40.0 if is_rest_day else (21.0 + _rand_unit(sol_index, idx, 151) * 5.0))
		var bfast_end: float = bfast_start + bfast_dur
		blocks.append(_blk(bfast_start, bfast_end, str(def["galley_wp"]), "Communal Brunch" if is_rest_day else "Breakfast", PuppetScript.POSE_SIT_DINING, "mug"))

		# Lunch Grab (2-4 min staggered at fridge/stove carrying dish) -> Seated Lunch (strictly covers 735.0!)
		var grab_dur: float = 2.5 + _rand_unit(sol_index, idx, 201) * 1.5
		var lunch_seat_start: float = 716.0 + (_rand_unit(sol_index, idx, 202) * 10.0 - 5.0) # 711..721
		var lunch_grab_start: float = lunch_seat_start - grab_dur
		var lunch_end: float = lunch_seat_start + 30.0 + _rand_unit(sol_index, idx, 212) * 5.0 # 741..756 (always covers 735.0!)
		var lunch_grab_wp: String = _hab_wp(hab, "galley_fridge" if (idx % 2 == 0) else "galley_stove")

		# Dinner Cook (18-20 min early: fridge -> stove) -> Seated Dinner -> Different Crewmember Dish Cleanup (12 min at sink)
		var dinner_start: float = 1094.0 + (_rand_unit(sol_index, idx, 303) * 8.0 - 4.0) # 1090..1098
		var dinner_end: float = 1134.0
		var work_end_before_dinner: float = dinner_start
		if is_dinner_cook:
			work_end_before_dinner = dinner_start - 19.0

		# Daytime Blocks: Either Sol-7 Rest/Housekeeping/Earth Video-Mail Day OR Multi-Station Workday!
		var day_blocks: Array[Dictionary] = (
			_build_sol7_rest_blocks(def, cid, hab, sol_index, bfast_end, lunch_grab_start, lunch_end, work_end_before_dinner)
			if is_rest_day
			else _build_specialist_work_blocks(def, cid, hab, sol_index, collab_mode, bfast_end, lunch_grab_start, lunch_end, work_end_before_dinner)
		)

		for wb in day_blocks:
			if float(wb["end"]) <= lunch_grab_start + 0.01:
				blocks.append(wb)
		blocks.append(_blk(lunch_grab_start, lunch_seat_start, lunch_grab_wp, "Lunch Grab", PuppetScript.POSE_COOK_PREP, "dish"))
		blocks.append(_blk(lunch_seat_start, lunch_end, str(def["galley_wp"]), "Lunch", PuppetScript.POSE_SIT_DINING, "mug"))
		for wb in day_blocks:
			if float(wb["start"]) >= lunch_end - 0.01:
				blocks.append(wb)

		if is_dinner_cook:
			blocks.append(_blk(work_end_before_dinner, work_end_before_dinner + 4.0, _hab_wp(hab, "galley_fridge"), "Dinner Prep (Ingredients)", PuppetScript.POSE_IDLE, "dish"))
			blocks.append(_blk(work_end_before_dinner + 4.0, dinner_start, _hab_wp(hab, "galley_stove"), "Cooking Dinner", PuppetScript.POSE_COOK_PREP, "dish"))
		blocks.append(_blk(dinner_start, dinner_end, str(def["galley_wp"]), "Dinner", PuppetScript.POSE_SIT_DINING, "mug"))

		var rec_start: float = dinner_end
		if is_dinner_dish:
			var dish_end: float = dinner_end + 12.5
			blocks.append(_blk(dinner_end, dish_end, _hab_wp(hab, "galley_sink"), "Dinner Dish Cleanup", PuppetScript.POSE_COOK_PREP, "dish"))
			rec_start = dish_end

		# Evening Recreation (rec_start..1290; Window 3 Gym runs 1165..1220 -> mandatory post-gym shower right after!)
		var rec_type: String = str(rec_assign[cid])
		var rec_wp: String = str(def["berth_wp"]) + "_side"
		var rec_lbl: String = "Reading"
		var rec_pose: String = PuppetScript.POSE_SIT_SOFA
		var rec_prop: String = ""
		if rec_type == "GYM":
			var slot_i: int = int(gym_slots_w3.get(cid, 0))
			rec_wp = "bsmt_gym_treadmill" if slot_i == 0 else "bsmt_gym_bike"
			rec_lbl = "H1 Gym (Treadmill)" if slot_i == 0 else "H1 Gym (Cycle)"
			rec_pose = PuppetScript.POSE_GYM_TREADMILL if slot_i == 0 else PuppetScript.POSE_GYM_BIKE
			if rec_start < 1165.0:
				blocks.append(_blk(rec_start, 1165.0, _hab_wp(hab, "lounge_entry"), "Evening Chat", PuppetScript.POSE_CHAT, "water_bottle"))
			blocks.append(_blk(1165.0, 1220.0, rec_wp, rec_lbl, rec_pose))
			blocks.append(_blk(1220.0, 1290.0, _hab_wp(hab, "lounge_read"), "Post-Workout Relax", PuppetScript.POSE_SIT_SOFA, "water_bottle"))
			post_gym_showers_queue.append({"cid": cid, "hab": hab, "start": 1221.0, "dur": 9.0, "lbl": "Post-Gym Shower"})
		else:
			if rec_type == "CARDS":
				if hab == "H3":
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
					var desk_wp: String = str(def["berth_wp"]) + "_desk"
					rec_wp = desk_wp if (_rand_unit(sol_index, idx, 404) < 0.55) else _hab_wp(hab, "lounge_read")
					rec_lbl = "Reading"
					rec_pose = PuppetScript.POSE_SIT_DESK if rec_wp == desk_wp else PuppetScript.POSE_SIT_SOFA
			blocks.append(_blk(rec_start, 1290.0, rec_wp, rec_lbl, rec_pose, rec_prop))

		# Wind Down -> Individual Chronotype Bedtime (Ollie sneaks a 22:10 = 1330 fridge snack raid!)
		var bed_target: float = float(def["bed_base_min"]) + (_rand_unit(sol_index, idx, 505) * 16.0 - 8.0)
		bed_target = maxf(1302.0, bed_target)
		blocks.append(_blk(1290.0, bed_target, str(def["berth_wp"]) + "_desk", "Wind Down", PuppetScript.POSE_SIT_DESK))
		if cid == "ollie":
			blocks = _splice_block(blocks, _blk(1330.0, 1338.0, "h3_galley_fridge", "Late-Night Fridge Snack", PuppetScript.POSE_IDLE, "dish"))
		blocks.append(_blk(bed_target, 1600.0, str(def["berth_wp"]), "Sleeping", PuppetScript.POSE_SLEEP_SUPINE))

		# Splice Window 2 Pre-Dinner Gym (if scheduled) + queue mandatory post-gym shower!
		if gym_w2_assign.has(cid):
			var gw2: Dictionary = gym_w2_assign[cid] as Dictionary
			blocks = _splice_block(blocks, _blk(float(gw2["start"]), float(gw2["end"]), str(gw2["wp"]), str(gw2["lbl"]), str(gw2["pose"])))
			post_gym_showers_queue.append({"cid": cid, "hab": hab, "start": float(gw2["end"]) + 1.0, "dur": 9.0, "lbl": "Post-Gym Shower"})
		elif not is_rest_day:
			# Mandatory pre-dinner dirty-shift showers (Nadya, Mei, Mateo, Kwame even sols) + every-2nd-sol clean-bay shower
			var d_mode: String = str(def.get("dirty_shift", "clean"))
			var needs_predinner_shower: bool = (
				d_mode == "always"
				or (d_mode == "even_sols" and sol_index % 2 == 0)
				or (d_mode == "clean" and (not gym_all_today.has(cid)) and ((sol_index + idx) % 2 == 0))
			)
			if needs_predinner_shower:
				var sh_req_s: float = (work_end_before_dinner - 16.0) if is_dinner_cook else (1042.0 + float(idx % 4) * 5.0)
				dirty_showers_queue.append({"cid": cid, "hab": hab, "start": sh_req_s, "dur": 8.8, "lbl": "Post-Shift Shower"})

		# Splice staggered Mid-Morning (610..640) & Mid-Afternoon (950..985) Hydration / Coffee / Tea Breaks
		if not is_rest_day:
			var am_s: float = 610.0 + float(idx % 4) * 6.5
			var am_brk: Dictionary = _build_hydration_break(cid, hab, am_s, am_s + 8.0, true)
			blocks = _splice_block(blocks, am_brk)
			if not gym_w2_assign.has(cid):
				var pm_s: float = 950.0 + float((idx + 2) % 4) * 6.5 # 950..978 (clear of 910.0 & 990.0!)
				var pm_brk: Dictionary = _build_hydration_break(cid, hab, pm_s, pm_s + 8.0, false)
				blocks = _splice_block(blocks, pm_brk)

		# Queue 2 Workday Restroom Pit Stops (AM 648..698 & PM 966..1026 — strictly clear of 540, 735, 800, 910!)
		var am_t_start: float = 648.0 + float(idx % 5) * 9.5 + _rand_unit(sol_index, idx, 621) * 3.0
		var pm_t_start: float = 966.0 + float((idx + 3) % 4) * 6.0 if gym_w2_assign.has(cid) else (980.0 + float(idx % 5) * 8.5)
		workday_toilets_queue.append({"cid": cid, "hab": hab, "start": am_t_start})
		workday_toilets_queue.append({"cid": cid, "hab": hab, "start": pm_t_start})

		# Queue Pre-Bed Restroom + Vanity timed cleanly right before bed_target!
		var prebed_start: float = maxf(1290.5, bed_target - 11.0)
		if cid == "ollie":
			prebed_start = maxf(1340.0, bed_target - 11.0) # strictly after 22:10 fridge snack!
		prebed_hyg_queue.append({"cid": cid, "hab": hab, "start": prebed_start, "bed": bed_target})

		schedules[cid] = blocks

	# Pass 2: Allocate zero-collision same-side per-fixture slots for Post-Gym Showers, Dirty-Shift Showers, Workday Restrooms & Pre-Bed Hygiene!
	for sh_item in post_gym_showers_queue:
		var cid: String = str(sh_item["cid"])
		var hab: String = str(sh_item["hab"])
		var dur: float = float(sh_item["dur"])
		var my_side: String = str(CREW_HYGIENE_SIDE.get(cid, "hyg_w"))
		var slot: Dictionary = _reserve_fixture_pair(pod_bookings, hab, my_side, "shower", dur - 2.0, "vanity", 2.0, float(sh_item["start"]))
		var ptag: String = str(slot["tag"])
		var s0: float = float(slot["start"])
		var smid: float = float(slot.get("mid", s0 + dur - 2.0))
		var blks: Array[Dictionary] = schedules[cid] as Array[Dictionary]
		blks = _splice_block(blks, _blk(s0, smid, _hab_wp(hab, ptag + "_shower"), str(sh_item["lbl"]), PuppetScript.POSE_HYGIENE_SHOWER))
		blks = _splice_block(blks, _blk(smid, float(slot["end"]), _hab_wp(hab, ptag + "_vanity"), "Post-Gym Vanity", PuppetScript.POSE_HYGIENE_VANITY))
		schedules[cid] = blks

	for sh_item in dirty_showers_queue:
		var cid: String = str(sh_item["cid"])
		var hab: String = str(sh_item["hab"])
		var dur: float = float(sh_item["dur"])
		var my_side: String = str(CREW_HYGIENE_SIDE.get(cid, "hyg_w"))
		var slot: Dictionary = _reserve_fixture_pair(pod_bookings, hab, my_side, "shower", dur - 2.0, "vanity", 2.0, float(sh_item["start"]))
		var ptag: String = str(slot["tag"])
		var s0: float = float(slot["start"])
		var smid: float = float(slot.get("mid", s0 + dur - 2.0))
		var blks: Array[Dictionary] = schedules[cid] as Array[Dictionary]
		blks = _splice_block(blks, _blk(s0, smid, _hab_wp(hab, ptag + "_shower"), str(sh_item["lbl"]), PuppetScript.POSE_HYGIENE_SHOWER))
		blks = _splice_block(blks, _blk(smid, float(slot["end"]), _hab_wp(hab, ptag + "_vanity"), "Post-Shift Vanity", PuppetScript.POSE_HYGIENE_VANITY))
		schedules[cid] = blks

	workday_toilets_queue.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["start"]) < float(b["start"]))
	for wt in workday_toilets_queue:
		var cid: String = str(wt["cid"])
		var blks: Array[Dictionary] = schedules[cid] as Array[Dictionary]
		var req_s: float = float(wt["start"])
		var cur_hab: String = _find_base_hab_at(blks, req_s, str(wt["hab"]))
		var my_side: String = str(CREW_HYGIENE_SIDE.get(cid, "hyg_w"))
		var slot: Dictionary = _reserve_fixture_pair(pod_bookings, cur_hab, my_side, "toilet", 3.2, "vanity", 1.8, req_s)
		var ptag: String = str(slot["tag"])
		var s0: float = float(slot["start"])
		var smid: float = float(slot.get("mid", s0 + 3.2))
		# Guard: never overwrite sacred Lunch (735) or Afternoon B (910) pins!
		if (s0 < 712.0 or s0 > 756.0) and (s0 < 895.0 or s0 > 925.0):
			blks = _splice_block(blks, _blk(s0, smid, _hab_wp(cur_hab, ptag + "_toilet"), "Restroom Break", PuppetScript.POSE_HYGIENE_TOILET))
			blks = _splice_block(blks, _blk(smid, float(slot["end"]), _hab_wp(cur_hab, ptag + "_vanity"), "Handwash (Vanity)", PuppetScript.POSE_HYGIENE_VANITY))
			schedules[cid] = blks

	prebed_hyg_queue.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["start"]) < float(b["start"]))
	for pb in prebed_hyg_queue:
		var cid: String = str(pb["cid"])
		var hab: String = str(pb["hab"])
		var my_side: String = str(CREW_HYGIENE_SIDE.get(cid, "hyg_w"))
		var slot: Dictionary = _reserve_fixture_pair(pod_bookings, hab, my_side, "toilet", 2.8, "vanity", 5.2, float(pb["start"]))
		var ptag: String = str(slot["tag"])
		var s0: float = float(slot["start"])
		var smid: float = float(slot.get("mid", s0 + 2.8))
		var s1: float = float(slot["end"])
		var blks: Array[Dictionary] = schedules[cid] as Array[Dictionary]
		blks = _splice_block(blks, _blk(s0, smid, _hab_wp(hab, ptag + "_toilet"), "Evening Hygiene (Restroom)", PuppetScript.POSE_HYGIENE_TOILET))
		blks = _splice_block(blks, _blk(smid, s1, _hab_wp(hab, ptag + "_vanity"), "Evening Hygiene (Vanity)", PuppetScript.POSE_HYGIENE_VANITY))
		schedules[cid] = blks

	return {
		"sol": sol_index,
		"is_rest_day": is_rest_day,
		"wake_mins": wake_mins,
		"sleep_in_mins": sleep_in_mins,
		"galley_roster": galley_roster,
		"evening_rec": rec_summary,
		"pod_bookings": pod_bookings,
		"gym_windows": {"w1": gym_w1_assign, "w2": gym_w2_assign, "w3": gym_slots_w3},
		"blocks": schedules,
	}


static func _build_hydration_break(cid: String, hab: String, s: float, e: float, is_morning: bool) -> Dictionary:
	match cid:
		"cal":
			return _blk(s, e, "galley_coffee", "Thermos Coffee Refill", PuppetScript.POSE_IDLE, "mug")
		"tessa":
			if is_morning:
				return _blk(s, e, "h2_tessa_coffee", "Sourdough & V60 Coffee", PuppetScript.POSE_WORK_BENCH, "mug")
			return _blk(s, e, "h2_tessa_whiteboard", "Checking Produce Board", PuppetScript.POSE_IDLE, "mug")
		"samira":
			return _blk(s, e, "h1_samira_tea", "Brewing Mint Tea", PuppetScript.POSE_IDLE, "mug")
		"keiko":
			return _blk(s, e, "h2_keiko_terrarium", "Matcha & Moss Misting", PuppetScript.POSE_WORK_BENCH, "mug")
		"nadya", "kwame", "lukas", "mei":
			var wp_w: String = _hab_wp(hab, "galley_sink" if is_morning else "galley_fridge")
			return _blk(s, e, wp_w, "Hydration Water Refill", PuppetScript.POSE_IDLE, "water_bottle")
		_:
			var wp_g: String = _hab_wp(hab, "galley_coffee" if is_morning else "galley_fridge")
			return _blk(s, e, wp_g, "Coffee & Snack Break" if is_morning else "Hydration Break", PuppetScript.POSE_IDLE, "mug" if is_morning else "water_bottle")


static func _build_sol7_rest_blocks(
	def: Dictionary, cid: String, hab: String, sol_index: int,
	bfast_end: float, lunch_grab_start: float, lunch_end: float, dinner_cut: float
) -> Array[Dictionary]:
	## Sol-7 Rest / Housekeeping / Earth Video-Mail Day (NO noisy CNC / rock-saw / crusher runs!).
	var out: Array[Dictionary] = []
	var hk_end: float = minf(lunch_grab_start - 55.0, bfast_end + 36.0)
	var desk_wp: String = str(def["berth_wp"]) + "_desk"
	var use_sink: bool = (int(def.get("hab_slot", 0)) % 2 == 1)
	if use_sink:
		out.append(_blk(bfast_end, hk_end, _hab_wp(hab, "galley_sink"), "Sol-7 Galley Housekeeping", PuppetScript.POSE_COOK_PREP, "dish"))
	else:
		out.append(_blk(bfast_end, hk_end, _hab_wp(hab, "common_center"), "Sol-7 Hab Housekeeping", PuppetScript.POSE_SWEEP, "broom"))
	out.append(_blk(hk_end, lunch_grab_start, desk_wp, "Earth Video-Mail", PuppetScript.POSE_SIT_DESK, "tablet"))

	# Relaxed afternoon cross-hab visiting & personal hobbies
	var mid_pm: float = (lunch_end + dinner_cut) * 0.5
	match cid:
		"keiko":
			out.append(_blk(lunch_end, mid_pm, "h2_keiko_terrarium", "Sol-7 Moss Terrarium", PuppetScript.POSE_WORK_BENCH, "mug"))
			out.append(_blk(mid_pm, dinner_cut, "lounge_entry", "Visiting H1 Friends", PuppetScript.POSE_CHAT, "mug"))
		"tessa":
			out.append(_blk(lunch_end, mid_pm, "h2_tessa_coffee", "Sol-7 Sourdough Bake", PuppetScript.POSE_COOK_PREP, "dish"))
			out.append(_blk(mid_pm, dinner_cut, "h2_lounge_read", "Sol-7 Lounge Reading", PuppetScript.POSE_SIT_SOFA, "mug"))
		"kwame":
			out.append(_blk(lunch_end, mid_pm, "h2_kwame_shelf", "Cataloging Core Shelf", PuppetScript.POSE_IDLE, "core"))
			out.append(_blk(mid_pm, dinner_cut, "h3_game_entry", "H3 Chess & Chat", PuppetScript.POSE_CHAT, "mug"))
		"mei":
			out.append(_blk(lunch_end, mid_pm, "h3_mei_shelf", "Glazing Ceramics Shelf", PuppetScript.POSE_WORK_BENCH))
			out.append(_blk(mid_pm, dinner_cut, "h2_lounge_entry", "Visiting H2 Lounge", PuppetScript.POSE_CHAT, "mug"))
		"ollie":
			out.append(_blk(lunch_end, mid_pm, "h3_ollie_nas", "Curating ARCADIA-NAS", PuppetScript.POSE_WORK_BENCH, "mug"))
			out.append(_blk(mid_pm, dinner_cut, "h3_lounge_tv_1", "Sol-7 Classic Film", PuppetScript.POSE_SIT_SOFA, "mug"))
		"mateo":
			out.append(_blk(lunch_end, mid_pm, "lounge_tv_1", "Acoustic Guitar Practice", PuppetScript.POSE_PLAY_GUITAR, "guitar"))
			out.append(_blk(mid_pm, dinner_cut, "h2_common_center", "Visiting H2 Crew", PuppetScript.POSE_CHAT, "mug"))
		_:
			var visit_hab: String = "H2_PLAYER" if hab != "H2_PLAYER" else ("H3" if (sol_index % 2 == 0) else "H1")
			out.append(_blk(lunch_end, mid_pm, _hab_wp(visit_hab, "lounge_entry"), "Sol-7 Cross-Hab Visit", PuppetScript.POSE_CHAT, "mug"))
			out.append(_blk(mid_pm, dinner_cut, _hab_wp(hab, "lounge_read"), "Sol-7 Rest & Journal", PuppetScript.POSE_SIT_SOFA))
	return out


static func _build_specialist_work_blocks(
	def: Dictionary, cid: String, _hab: String, sol_index: int, collab_mode: int,
	bfast_end: float, lunch_start: float, lunch_end: float, dinner_cut: float
) -> Array[Dictionary]:
	## Builds rich multi-station equipment sequences & cross-hab errands for ALL 11 specialists!
	## Guarantees: Morning A covers Sol 1 09:00 (540.0) in home bay, Afternoon A covers 13:20 (800.0),
	## Afternoon B covers 15:10 (910.0) cross-hab collaborations, and ZERO entry into Player Suite!
	var m_split1: float = 576.0 + float(_hash_u32(sol_index, int(def.get("hab_slot", 0)), 613) % 14) # 576..589
	var m_split2: float = 640.0
	var a_split1: float = 845.0
	var a_split2: float = 945.0
	var s1_wp: String = str(def["shift1_wp"])
	var s1_lbl: String = str(def["shift1_lbl"])
	var s1_pose: String = str(def.get("shift1_pose", PuppetScript.POSE_WORK_BENCH))

	var out: Array[Dictionary] = []
	match cid:
		"nadya":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "bsmt_fab_cnc", "H1 5-Axis CNC Bay", PuppetScript.POSE_WORK_CNC, "tablet"))
			out.append(_blk(m_split2, lunch_start, "bsmt_fab_drill_grind", "H1 Drill & Grinder", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_fab_table", "H1 Nozzle Layout Table", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode == 0:
				out.append(_blk(a_split1, a_split2, "bsmt_noc_2", "NOC Sync w/ Cal", PuppetScript.POSE_CHAT, "tablet"))
			elif collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "h2_player_doorway", "H2 Bracket Check (Doorway)", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_lab_c", "H3 Basalt Rebar Sync", PuppetScript.POSE_CHAT, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "bsmt_fab_cnc", "H1 5-Axis CNC Finish", PuppetScript.POSE_WORK_CNC, "tablet"))
		"cal":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "bsmt_util_e", "B-02 500V DC Bus", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(m_split2, lunch_start, "bsmt_mep_stair", "H1 Under-Stair LFP/IFHX", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_noc_1", "NOC SCADA Telemetry", PuppetScript.POSE_SIT_DESK, "tablet"))
			var cal_mep_wp: String = "h2_bsmt_mep" if (collab_mode % 2 == 0) else "h3_bsmt_mep"
			var cal_mep_lbl: String = "H2 MEP/UPS Riser Check" if (collab_mode % 2 == 0) else "H3 MEP/UPS Riser Check"
			out.append(_blk(a_split1, a_split2, cal_mep_wp, cal_mep_lbl, PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "bsmt_util_e", "B-02 Power/Utilities", PuppetScript.POSE_WORK_BENCH, "tablet"))
		"mateo":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "airlock_console", "H1 Airlock Pressure Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(m_split2, lunch_start, "bsmt_util_w", "B-02 UPA/OGA Electrolyzer", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_mep_stair", "H1 Glycol IFHX Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode != 1:
				out.append(_blk(a_split1, a_split2, "h2_bsmt_chx", "H2 CHX Dehumidifier Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_airlock_console", "H3 Airlock Console Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "bsmt_util_w", "B-02 Spares & ECLSS", PuppetScript.POSE_WORK_BENCH, "tablet"))
		"samira":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "bsmt_med_bench", "Medbay Centrifuge Assay", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(m_split2, lunch_start, "bsmt_med", "Flight Surgeon Charting", PuppetScript.POSE_SIT_DESK, "tablet"))
			out.append(_blk(lunch_end, a_split1, "bsmt_med_bench", "Medbay Biosecurity Logs", PuppetScript.POSE_WORK_LAB, "tablet"))
			if collab_mode == 0:
				out.append(_blk(a_split1, a_split2, "h2_common_center", "H2 Crew Wellness Rounds", PuppetScript.POSE_CHAT, "tablet"))
			elif collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "h3_common_center", "H3 Crew Wellness Rounds", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "bsmt_gym_rack", "H1 Gym Safety Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "bsmt_med", "Medbay M-01 Evening Log", PuppetScript.POSE_SIT_DESK, "tablet"))
		"keiko":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "h2_keiko_bsc", "H2 B-01 Bio-Safety Cabinet", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(m_split2, lunch_start, "h2_keiko_cryo", "H2 B-01 Cryo Culture Bank", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h2_lab_a", "H2 B-01 Bioreactor Feed", PuppetScript.POSE_WORK_LAB, "tablet"))
			if collab_mode == 0:
				out.append(_blk(a_split1, a_split2, "bsmt_util_w", "H1 Bio-ECLSS Sync", PuppetScript.POSE_CHAT, "tablet"))
			elif collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "h2_player_doorway", "H2 Compost Drop (Doorway)", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h2_lab_b", "H2 B-02 Sync w/ Tessa", PuppetScript.POSE_CHAT, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "h2_keiko_bsc", "H2 B-01 Bio-ECLSS Wrap", PuppetScript.POSE_WORK_LAB, "tablet"))
		"tessa":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "h2_tessa_scrubber", "H2 B-02 Acid Fume Hood", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(m_split2, lunch_start, "h2_tessa_dropoff", "H2 B-02 Sample Dropoff", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h2_lab_b", "H2 B-02 ICP-OES Run", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(a_split1, a_split2, "h2_lab_n01", "Core Splits w/ Kwame", PuppetScript.POSE_WORK_LAB, "core"))
			out.append(_blk(a_split2, dinner_cut, "h2_tessa_scrubber", "H2 B-02 Leachate Cleanup", PuppetScript.POSE_WORK_LAB, "tablet"))
		"kwame":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "core"))
			out.append(_blk(m_split1, m_split2, "h2_kwame_rack", "H2 N-01 Core Rack Logging", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(m_split2, lunch_start, "h2_kwame_saw", "H2 N-01 Diamond Rock Saw", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(lunch_end, a_split1, "h2_kwame_shelf", "H2 Core Display Shelf", PuppetScript.POSE_WORK_BENCH, "core"))
			if collab_mode != 2:
				out.append(_blk(a_split1, a_split2, "h3_mei_crusher", "Basalt Delivery (H3 Mei)", PuppetScript.POSE_CHAT, "core"))
			else:
				out.append(_blk(a_split1, a_split2, "h2_tessa_dropoff", "Core Split Drop (Tessa)", PuppetScript.POSE_CHAT, "core"))
			out.append(_blk(a_split2, dinner_cut, "h2_lab_n01", "H2 N-01 Thin-Section Log", PuppetScript.POSE_WORK_LAB, "core"))
		"elena":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "h3_elena_armchair", "H3 N-01 NC-25 Debrief", PuppetScript.POSE_SIT_SOFA, "tablet"))
			out.append(_blk(m_split2, lunch_start, "h3_lab_n01", "H3 Cortisol & Sleep Data", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h3_elena_armchair", "H3 N-01 Psych Telemetry", PuppetScript.POSE_SIT_SOFA, "tablet"))
			if collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "lounge_entry", "H1 Crew Lounge Interview", PuppetScript.POSE_CHAT, "tablet"))
			elif collab_mode == 2:
				out.append(_blk(a_split1, a_split2, "bsmt_noc_1", "H1 NOC Shift Fatigue Sync", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h2_lounge_entry", "H2 Crew Lounge Interview", PuppetScript.POSE_CHAT, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "h3_lab_n01", "H3 N-01 Human Factors", PuppetScript.POSE_SIT_DESK, "tablet"))
		"lukas":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "h3_lukas_glovebox", "H3 B-01 Ice Glovebox", PuppetScript.POSE_WORK_LAB, "tablet"))
			out.append(_blk(m_split2, lunch_start, "h3_lukas_chest", "H3 B-01 -30C Cryo Chest", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h3_airlock_console", "Met Mast Telemetry Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode != 0:
				out.append(_blk(a_split1, a_split2, "bsmt_noc_1", "H1 NOC Weather Briefing", PuppetScript.POSE_CHAT, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_lab_a", "SHARAD Glacier Analysis", PuppetScript.POSE_SIT_DESK, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "h3_lab_a", "H3 B-01 Space Weather", PuppetScript.POSE_SIT_DESK, "tablet"))
		"mei":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "core"))
			out.append(_blk(m_split1, m_split2, "h3_mei_crusher", "H3 B-03/04 Rock Crusher", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(m_split2, lunch_start, "h3_mei_pottery", "H3 B-03/04 Pottery Wheel", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(lunch_end, a_split1, "h3_mei_glaze_rack", "H3 B-03/04 Glaze Rack", PuppetScript.POSE_WORK_BENCH, "core"))
			if collab_mode == 2:
				out.append(_blk(a_split1, a_split2, "h2_tessa_dropoff", "Leachate Assay (H2 Tessa)", PuppetScript.POSE_CHAT, "core"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_mei_shelf", "H3 Basalt Ceramics Shelf", PuppetScript.POSE_WORK_BENCH, "core"))
			out.append(_blk(a_split2, dinner_cut, "h3_mei_kiln", "H3 B-03/04 Kiln Annealing", PuppetScript.POSE_WORK_KILN, "core"))
		"ollie":
			out.append(_blk(bfast_end, m_split1, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(m_split1, m_split2, "h3_ollie_vault", "H3 B-02 Li-Ion Suit Vault", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(m_split2, lunch_start, "h3_airlock_console", "H3 Airlock Suit Docks", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(lunch_end, a_split1, "h3_ollie_smd", "H3 B-02 SMD Micro-Solder", PuppetScript.POSE_WORK_BENCH, "tablet"))
			if collab_mode == 1:
				out.append(_blk(a_split1, a_split2, "bsmt_fab", "H1 Shop Actuator Sync", PuppetScript.POSE_WORK_CNC, "tablet"))
			elif collab_mode == 2:
				out.append(_blk(a_split1, a_split2, "h3_bsmt_mep", "H3 Bus & Diagnostics", PuppetScript.POSE_WORK_BENCH, "tablet"))
			else:
				out.append(_blk(a_split1, a_split2, "h3_ollie_nas", "H3 ARCADIA-NAS Console", PuppetScript.POSE_WORK_BENCH, "tablet"))
			out.append(_blk(a_split2, dinner_cut, "h3_ollie_suit", "H3 B-02 xEMU Seal Check", PuppetScript.POSE_WORK_BENCH, "tablet"))
		_:
			out.append(_blk(bfast_end, lunch_start, s1_wp, s1_lbl, s1_pose, "tablet"))
			out.append(_blk(lunch_end, dinner_cut, str(def["shift2_wp"]), str(def["shift2_lbl"]), PuppetScript.POSE_WORK_BENCH, "tablet"))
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

	# Step 1: Enforce global shared H1-GYM-01 max 2 concurrent slots across all 11 crew in Window 3!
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
	# Samira's H1 living mint-tea shelf (clean connection via SW living alcove!)
	_add_wp_at(h1_x, "h1_samira_tea", -6.00, LIVING_FLOOR_Y, 1.25, 0.0)
	_connect("corridor_w_mouth", "h1_samira_tea")
	_connect("lounge_s_turn", "h1_samira_tea")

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
	_add_wp_at(h1_x, "bsmt_fab_cnc", 1.65, BASEMENT_FLOOR_Y, -2.65, 0.0)
	_add_wp_at(h1_x, "bsmt_fab_drill_grind", 4.45, BASEMENT_FLOOR_Y, -3.72, 0.0)
	_add_wp_at(h1_x, "bsmt_fab_table", 5.45, BASEMENT_FLOOR_Y, -1.58, 0.0)
	_add_wp_at(h1_x, "door_fab_e", 8.36, BASEMENT_FLOOR_Y, -0.80)
	_add_wp_at(h1_x, "bsmt_fab_jig", 7.80, BASEMENT_FLOOR_Y, -2.55, 0.0)
	# Under-stair MEP/LFP/IFHX inspection spot
	_add_wp_at(h1_x, "bsmt_mep_stair", -1.05, BASEMENT_FLOOR_Y, 2.05, 0.0)
	# Medbay & Countermeasure Gym
	_add_wp_at(h1_x, "door_med", -4.55, BASEMENT_FLOOR_Y, 0.80)
	_add_wp_at(h1_x, "bsmt_med", -3.65, BASEMENT_FLOOR_Y, 3.60, PI)
	_add_wp_at(h1_x, "bsmt_med_bench", -5.45, BASEMENT_FLOOR_Y, 2.65, PI)
	_add_wp_at(h1_x, "bsmt_gym_entry", 8.36, BASEMENT_FLOOR_Y, 2.50)
	_add_wp_at(h1_x, "bsmt_gym_treadmill", 7.95, BASEMENT_FLOOR_Y, 4.54, PI)
	_add_wp_at(h1_x, "bsmt_gym_bike", 9.35, BASEMENT_FLOOR_Y, 4.58, PI)
	_add_wp_at(h1_x, "bsmt_gym_rack", 10.12, BASEMENT_FLOOR_Y, 3.95, -PI * 0.5)

	_connect("stair_foot", "bsmt_spine_c")
	_connect("stair_foot", "bsmt_mep_stair")
	_connect("bsmt_spine_c", "bsmt_mep_stair")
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
	_connect("door_fab", "bsmt_fab_cnc")
	_connect("bsmt_fab", "bsmt_fab_cnc")
	_connect("bsmt_fab", "bsmt_fab_drill_grind")
	_connect("bsmt_fab", "bsmt_fab_table")
	_connect("bsmt_fab_drill_grind", "bsmt_fab_jig")
	_connect("bsmt_fab_table", "bsmt_fab_jig")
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
	# H2 Basement Specialist & Utility Stations (ZERO intrusion into Player's H2 B-03+B-04 Suite!)
	_add_wp_at(h2_x, "h2_bsmt_chx", 7.50, BASEMENT_FLOOR_Y, 4.20, PI)
	_add_wp_at(h2_x, "h2_bsmt_mep", -1.05, BASEMENT_FLOOR_Y, 2.05, 0.0)
	_add_wp_at(h2_x, "h2_player_doorway", 8.36, BASEMENT_FLOOR_Y, -0.35, 0.0) # strictly inside basement_spine!
	# Staggered "First Sprout on Mars" celebration spots strictly OUTSIDE Player Lab (z >= -0.35, never < -0.80!)
	_add_wp_at(h2_x, "h2_sprout_spot_1", 7.15, BASEMENT_FLOOR_Y, -0.25, 0.0)
	_add_wp_at(h2_x, "h2_sprout_spot_2", 9.35, BASEMENT_FLOOR_Y, -0.20, 0.0)
	_add_wp_at(h2_x, "h2_sprout_spot_3", 6.10, BASEMENT_FLOOR_Y, 0.35, 0.0)
	_add_wp_at(h2_x, "h2_sprout_spot_4", 7.85, BASEMENT_FLOOR_Y, 0.60, 0.0)
	_add_wp_at(h2_x, "h2_sprout_spot_5", 9.05, BASEMENT_FLOOR_Y, 0.95, 0.0)
	_add_wp_at(h2_x, "h2_keiko_bsc", -9.55, BASEMENT_FLOOR_Y, -2.95, PI * 0.5)
	_add_wp_at(h2_x, "h2_keiko_cryo", -7.05, BASEMENT_FLOOR_Y, -3.35, -PI * 0.5)
	_add_wp_at(h2_x, "h2_tessa_scrubber", -4.08, BASEMENT_FLOOR_Y, -2.95, PI * 0.5)
	_add_wp_at(h2_x, "h2_tessa_dropoff", -1.35, BASEMENT_FLOOR_Y, -2.95, -PI * 0.5)
	_add_wp_at(h2_x, "h2_kwame_saw", -5.30, BASEMENT_FLOOR_Y, 4.05, PI)
	_add_wp_at(h2_x, "h2_kwame_rack", -5.35, BASEMENT_FLOOR_Y, 3.05, PI * 0.5)
	_connect("h2_bsmt_spine_d", "h2_bsmt_chx")
	_connect("h2_bsmt_spine_d", "h2_player_doorway")
	_connect("h2_bsmt_spine_d", "h2_sprout_spot_1")
	_connect("h2_bsmt_spine_d", "h2_sprout_spot_2")
	_connect("h2_bsmt_spine_c2", "h2_sprout_spot_3")
	_connect("h2_bsmt_spine_d", "h2_sprout_spot_3")
	_connect("h2_bsmt_spine_d", "h2_sprout_spot_4")
	_connect("h2_bsmt_spine_d", "h2_sprout_spot_5")
	_connect("h2_player_doorway", "h2_sprout_spot_1")
	_connect("h2_player_doorway", "h2_sprout_spot_2")
	_connect("h2_sprout_spot_1", "h2_sprout_spot_4")
	_connect("h2_sprout_spot_2", "h2_sprout_spot_5")
	_connect("h2_bsmt_spine_c", "h2_bsmt_mep")
	_connect("h2_stair_foot", "h2_bsmt_mep")
	_connect("h2_lab_a", "h2_keiko_bsc")
	_connect("h2_lab_a", "h2_keiko_cryo")
	_connect("h2_door_lab_a", "h2_keiko_bsc")
	_connect("h2_lab_b", "h2_tessa_scrubber")
	_connect("h2_lab_b", "h2_tessa_dropoff")
	_connect("h2_door_lab_b", "h2_tessa_dropoff")
	_connect("h2_lab_n01", "h2_kwame_saw")
	_connect("h2_lab_n01", "h2_kwame_rack")
	# D-034 Hab 2 Living Room custom interaction spots (obstacle-clear perimeter aisle connections!)
	_add_wp_at(h2_x, "h2_keiko_terrarium", -9.20, LIVING_FLOOR_Y, 1.52, 0.0)
	_add_wp_at(h2_x, "h2_kwame_shelf", -6.20, LIVING_FLOOR_Y, 1.32, 0.0)
	_add_wp_at(h2_x, "h2_tessa_coffee", 9.75, LIVING_FLOOR_Y, 2.12, -PI * 0.5)
	_add_wp_at(h2_x, "h2_tessa_whiteboard", 9.05, LIVING_FLOOR_Y, 4.55, PI)
	_connect("h2_lounge_s_aisle", "h2_keiko_terrarium")
	_connect("h2_corridor_w_mouth", "h2_kwame_shelf")
	_connect("h2_lounge_s_turn", "h2_kwame_shelf")
	_connect("h2_galley_counter_s", "h2_tessa_coffee")
	_connect("h2_tessa_coffee", "h2_galley_stove")
	_connect("h2_galley_counter_n", "h2_tessa_whiteboard")
	_connect("h2_galley_counter_m", "h2_tessa_whiteboard")

	# --- HAB 3 (x = +30.0 m; all 4 berths, N-01 Elena, B-01 Lukas, B-02 Ollie, unified B-03+B-04 Mei!) ---
	_build_hab_living_graph(h3_x, "h3_", ["h3_berth_elena", "h3_berth_lukas", "h3_berth_mei", "h3_berth_ollie"])
	_build_hab_stair_graph(h3_x, "h3_")
	_build_standard_basement_labs_graph(h3_x, "h3_", true)
	# H3 Basement Specialist & Utility Stations
	_add_wp_at(h3_x, "h3_bsmt_ups", 7.50, BASEMENT_FLOOR_Y, 4.20, PI)
	_add_wp_at(h3_x, "h3_bsmt_mep", -1.05, BASEMENT_FLOOR_Y, 2.05, 0.0)
	_add_wp_at(h3_x, "h3_elena_armchair", -3.32, BASEMENT_FLOOR_Y, 2.75, PI * 0.5)
	_add_wp_at(h3_x, "h3_lukas_glovebox", -9.62, BASEMENT_FLOOR_Y, -2.85, PI * 0.5)
	_add_wp_at(h3_x, "h3_lukas_chest", -7.02, BASEMENT_FLOOR_Y, -2.95, -PI * 0.5)
	_add_wp_at(h3_x, "h3_ollie_suit", -2.45, BASEMENT_FLOOR_Y, -3.35, 0.0)
	_add_wp_at(h3_x, "h3_ollie_smd", -1.62, BASEMENT_FLOOR_Y, -3.05, -PI * 0.5)
	_add_wp_at(h3_x, "h3_ollie_vault", -4.02, BASEMENT_FLOOR_Y, -3.65, PI * 0.5)
	_add_wp_at(h3_x, "h3_mei_crusher", 6.05, BASEMENT_FLOOR_Y, -3.55, 0.0)
	_add_wp_at(h3_x, "h3_mei_kiln", 2.65, BASEMENT_FLOOR_Y, -2.90, 0.0)
	_add_wp_at(h3_x, "h3_mei_pottery", 8.55, BASEMENT_FLOOR_Y, -3.58, 0.0)
	_add_wp_at(h3_x, "h3_mei_glaze_rack", 9.65, BASEMENT_FLOOR_Y, -3.05, -PI * 0.5)
	_connect("h3_bsmt_spine_d", "h3_bsmt_ups")
	_connect("h3_bsmt_spine_c", "h3_bsmt_mep")
	_connect("h3_stair_foot", "h3_bsmt_mep")
	_connect("h3_lab_n01", "h3_elena_armchair")
	_connect("h3_lab_a", "h3_lukas_glovebox")
	_connect("h3_lab_a", "h3_lukas_chest")
	_connect("h3_lab_b", "h3_ollie_suit")
	_connect("h3_lab_b", "h3_ollie_smd")
	_connect("h3_lab_b", "h3_ollie_vault")
	_connect("h3_lab_c", "h3_mei_kiln")
	_connect("h3_lab_cd_aisle", "h3_mei_crusher")
	_connect("h3_lab_c", "h3_mei_crusher")
	_connect("h3_lab_d", "h3_mei_pottery")
	_connect("h3_lab_d", "h3_mei_glaze_rack")
	# D-034 Hab 3 Living Room: Elena's 4-Seat behind-couch Euro Game Table (-5.35, +3.90, AABB [-5.83..-4.87, 3.51..4.29])!
	_add_wp_at(h3_x, "h3_game_entry", -4.25, LIVING_FLOOR_Y, 3.90)
	_add_wp_at(h3_x, "h3_game_s", -5.35, LIVING_FLOOR_Y, 3.00)
	_add_wp_at(h3_x, "h3_game_n", -5.35, LIVING_FLOOR_Y, 4.80)
	_add_wp_at(h3_x, "h3_game_seat_0", -5.59, LIVING_FLOOR_Y, 3.40, PI)
	_add_wp_at(h3_x, "h3_game_seat_1", -5.11, LIVING_FLOOR_Y, 3.40, PI)
	_add_wp_at(h3_x, "h3_game_seat_2", -5.59, LIVING_FLOOR_Y, 4.40, 0.0)
	_add_wp_at(h3_x, "h3_game_seat_3", -5.11, LIVING_FLOOR_Y, 4.40, 0.0)
	_connect("h3_corridor_w_mid", "h3_game_entry")
	_connect("h3_corridor_w_mid", "h3_game_s")
	_connect("h3_lounge_entry", "h3_game_s")
	_connect("h3_game_entry", "h3_game_s")
	_connect("h3_game_entry", "h3_game_n")
	_connect("h3_game_s", "h3_game_seat_0")
	_connect("h3_game_s", "h3_game_seat_1")
	_connect("h3_game_n", "h3_game_seat_2")
	_connect("h3_game_n", "h3_game_seat_3")
	# D-034 Hab 3 Mei's basalt ceramics shelf & Ollie's media/NAS console (clear of coffee table & sofa!)
	_add_wp_at(h3_x, "h3_mei_shelf", -6.12, LIVING_FLOOR_Y, 1.25, 0.0)
	_add_wp_at(h3_x, "h3_lounge_w_aisle", -9.60, LIVING_FLOOR_Y, 1.65)
	_add_wp_at(h3_x, "h3_ollie_nas", -9.85, LIVING_FLOOR_Y, 3.45, PI * 0.5)
	_connect("h3_corridor_w_mouth", "h3_mei_shelf")
	_connect("h3_lounge_s_turn", "h3_mei_shelf")
	_connect("h3_lounge_s_aisle", "h3_lounge_w_aisle")
	_connect("h3_lounge_w_aisle", "h3_ollie_nas")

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
	# West & East Hallways + Hallway Mouths (clear of bullnose corners at z = 0.30!) + Open Common Highway (z = 2.55)
	_add_wp_at(hx, pfx + "corridor_w_s", -3.40, LIVING_FLOOR_Y, -3.375)
	_add_wp_at(hx, pfx + "hyg_w_wait", -3.25, LIVING_FLOOR_Y, -2.25, -PI * 0.5)
	_add_wp_at(hx, pfx + "corridor_w_n", -3.40, LIVING_FLOOR_Y, -0.60)
	_add_wp_at(hx, pfx + "corridor_w_mouth", -3.40, LIVING_FLOOR_Y, 1.15)
	_add_wp_at(hx, pfx + "corridor_w_mid", -3.40, LIVING_FLOOR_Y, 2.55)

	_add_wp_at(hx, pfx + "corridor_e_s", 3.40, LIVING_FLOOR_Y, -3.375)
	_add_wp_at(hx, pfx + "hyg_e_wait", 3.25, LIVING_FLOOR_Y, -2.25, PI * 0.5)
	_add_wp_at(hx, pfx + "corridor_e_n", 3.40, LIVING_FLOOR_Y, -0.60)
	_add_wp_at(hx, pfx + "corridor_e_mouth", 3.40, LIVING_FLOOR_Y, 1.15)
	_add_wp_at(hx, pfx + "corridor_e_mid", 3.40, LIVING_FLOOR_Y, 2.55)

	_add_wp_at(hx, pfx + "common_w", -2.05, LIVING_FLOOR_Y, 2.55)
	_add_wp_at(hx, pfx + "common_center", 0.00, LIVING_FLOOR_Y, 2.55)
	_add_wp_at(hx, pfx + "common_e", 2.05, LIVING_FLOOR_Y, 2.55)
	_add_wp_at(hx, pfx + "airlock_console", 0.00, LIVING_FLOOR_Y, 4.90, PI)

	# Exact SiteBuilder _add_berth() clear North walking aisle (door -> aisle_e -> aisle_w -> {desk, wardrobe, side -> bed})!
	# ZERO diagonal cuts through the desk chair, bookcase, or platform bed corner!
	var berth_coords := [
		[-4.60, -3.375, -9.15, -4.060, -10.34, -4.060, -6.96, -4.200, -9.17, -3.760, pfx + "corridor_w_s",  PI * 0.5, 0.0],
		[-4.60, -0.600, -9.15, -1.285, -10.34, -1.285, -6.96, -1.425, -9.17, -1.080, pfx + "corridor_w_n",  PI * 0.5, 0.0],
		[ 4.60, -3.375,  9.15, -4.060,  10.34, -4.060,  6.96, -4.200,  9.17, -3.760, pfx + "corridor_e_s", -PI * 0.5, 0.0],
		[ 4.60, -0.600,  9.15, -1.285,  10.34, -1.285,  6.96, -1.425,  9.17, -1.080, pfx + "corridor_e_n", -PI * 0.5, 0.0],
	]
	for bi in range(4):
		var bid: String = berth_ids[bi]
		if bid.is_empty():
			continue # Reserved Player Bedroom in H2!
		var bc: Array = berth_coords[bi]
		var door_z: float = float(bc[1])
		_add_wp_at(hx, bid + "_door", float(bc[0]), LIVING_FLOOR_Y, door_z)
		_add_wp_at(hx, bid + "_aisle_e", float(bc[6]), LIVING_FLOOR_Y, door_z)
		_add_wp_at(hx, bid + "_aisle_w", float(bc[8]), LIVING_FLOOR_Y, door_z)
		_add_wp_at(hx, bid + "_side", float(bc[2]), LIVING_FLOOR_Y, float(bc[3]), float(bc[11]))
		_add_wp_at(hx, bid, float(bc[4]), LIVING_FLOOR_Y, float(bc[5]), float(bc[12]))
		_add_wp_at(hx, bid + "_desk", float(bc[6]), LIVING_FLOOR_Y, float(bc[7]), 0.0)
		_add_wp_at(hx, bid + "_wardrobe", float(bc[8]), LIVING_FLOOR_Y, float(bc[9]), 0.0)
		_connect(str(bc[10]), bid + "_door")
		_connect(bid + "_door", bid + "_aisle_e")
		_connect(bid + "_aisle_e", bid + "_aisle_w")
		_connect(bid + "_aisle_e", bid + "_desk")
		_connect(bid + "_aisle_w", bid + "_wardrobe")
		_connect(bid + "_aisle_w", bid + "_side")
		_connect(bid + "_side", bid)

	# Dedicated inside-pod hygiene stations aligned squarely through the stall doorway centers (x = +/-1.53 m)!
	# Fixed aluminum stall wings span wet_wall (+/-0.15) to +/-1.09 at z = -3.35 & -1.25; clear doorways are x = +/-1.53!
	_add_wp_at(hx, pfx + "hyg_w_door", -2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_w_vest", -1.53, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_w", -1.12, LIVING_FLOOR_Y, -2.25, -PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_w_vanity", -1.12, LIVING_FLOOR_Y, -2.25, -PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_w_shower_entry", -1.53, LIVING_FLOOR_Y, -3.10)
	_add_wp_at(hx, pfx + "hyg_w_shower_in", -1.53, LIVING_FLOOR_Y, -3.75)
	_add_wp_at(hx, pfx + "hyg_w_shower", -1.10, LIVING_FLOOR_Y, -4.15, -PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_w_toilet_entry", -1.53, LIVING_FLOOR_Y, -1.50)
	_add_wp_at(hx, pfx + "hyg_w_toilet_in", -1.53, LIVING_FLOOR_Y, -0.80)
	_add_wp_at(hx, pfx + "hyg_w_toilet", -0.64, LIVING_FLOOR_Y, -0.55, -PI * 0.5)

	_add_wp_at(hx, pfx + "hyg_e_door", 2.15, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_e_vest", 1.53, LIVING_FLOOR_Y, -2.25)
	_add_wp_at(hx, pfx + "hyg_e", 1.12, LIVING_FLOOR_Y, -2.25, PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_e_vanity", 1.12, LIVING_FLOOR_Y, -2.25, PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_e_shower_entry", 1.53, LIVING_FLOOR_Y, -3.10)
	_add_wp_at(hx, pfx + "hyg_e_shower_in", 1.53, LIVING_FLOOR_Y, -3.75)
	_add_wp_at(hx, pfx + "hyg_e_shower", 1.10, LIVING_FLOOR_Y, -4.15, PI * 0.5)
	_add_wp_at(hx, pfx + "hyg_e_toilet_entry", 1.53, LIVING_FLOOR_Y, -1.50)
	_add_wp_at(hx, pfx + "hyg_e_toilet_in", 1.53, LIVING_FLOOR_Y, -0.80)
	_add_wp_at(hx, pfx + "hyg_e_toilet", 0.64, LIVING_FLOOR_Y, -0.55, PI * 0.5)

	# Standardized D-034 Lounge — routes cleanly AROUND South end of East L-sectional sofa (x in [-7.94..-7.10], z in [2.135..4.985])!
	_add_wp_at(hx, pfx + "lounge_entry", -6.20, LIVING_FLOOR_Y, 2.35)
	_add_wp_at(hx, pfx + "lounge_s_turn", -6.65, LIVING_FLOOR_Y, 1.65)
	_add_wp_at(hx, pfx + "lounge_s_aisle", -8.22, LIVING_FLOOR_Y, 1.65)
	_add_wp_at(hx, pfx + "lounge_front_sofa", -8.22, LIVING_FLOOR_Y, 3.25)
	_add_wp_at(hx, pfx + "lounge_front_n", -8.22, LIVING_FLOOR_Y, 4.15)
	_add_wp_at(hx, pfx + "lounge_tv_1", -7.52, LIVING_FLOOR_Y, 3.05, PI * 0.5)
	_add_wp_at(hx, pfx + "lounge_tv_2", -7.52, LIVING_FLOOR_Y, 4.05, PI * 0.5)
	_add_wp_at(hx, pfx + "lounge_read", -8.80, LIVING_FLOOR_Y, 4.78, 0.0)

	# Galley Dining Perimeter Aisles — ZERO edges crossing dining table AABB (x in [4.45..6.65], z in [3.07..4.03])!
	_add_wp_at(hx, pfx + "galley_coffee", 4.15, LIVING_FLOOR_Y, 2.25, -PI * 0.5)
	_add_wp_at(hx, pfx + "galley_aisle_w", 3.95, LIVING_FLOOR_Y, 3.55)
	_add_wp_at(hx, pfx + "galley_aisle_nw", 3.95, LIVING_FLOOR_Y, 4.88)
	_add_wp_at(hx, pfx + "galley_aisle_s", 5.55, LIVING_FLOOR_Y, 1.90)
	_add_wp_at(hx, pfx + "galley_aisle_n", 5.55, LIVING_FLOOR_Y, 4.88)
	_add_wp_at(hx, pfx + "galley_counter_s", 8.55, LIVING_FLOOR_Y, 2.12)
	_add_wp_at(hx, pfx + "galley_counter_m", 8.55, LIVING_FLOOR_Y, 3.55)
	_add_wp_at(hx, pfx + "galley_counter_n", 8.55, LIVING_FLOOR_Y, 4.78)
	_add_wp_at(hx, pfx + "galley_seat_0", 5.00, LIVING_FLOOR_Y, 2.93, PI)
	_add_wp_at(hx, pfx + "galley_seat_1", 6.10, LIVING_FLOOR_Y, 2.93, PI)
	_add_wp_at(hx, pfx + "galley_seat_2", 5.00, LIVING_FLOOR_Y, 4.17, 0.0)
	_add_wp_at(hx, pfx + "galley_seat_3", 6.10, LIVING_FLOOR_Y, 4.17, 0.0)
	_add_wp_at(hx, pfx + "galley_stove", 9.72, LIVING_FLOOR_Y, 2.65, -PI * 0.5)
	_add_wp_at(hx, pfx + "galley_sink", 9.72, LIVING_FLOOR_Y, 3.70, -PI * 0.5)
	_add_wp_at(hx, pfx + "galley_fridge", 9.62, LIVING_FLOOR_Y, 4.78, -PI * 0.5)

	# West Hallway & West Hygiene Pod edges
	_connect(pfx + "corridor_w_s", pfx + "hyg_w_wait")
	_connect(pfx + "hyg_w_wait", pfx + "corridor_w_n")
	_connect(pfx + "corridor_w_n", pfx + "corridor_w_mouth")
	_connect(pfx + "corridor_w_mouth", pfx + "corridor_w_mid")
	_connect(pfx + "hyg_w_wait", pfx + "hyg_w_door")
	_connect(pfx + "hyg_w_door", pfx + "hyg_w_vest")
	_connect(pfx + "hyg_w_vest", pfx + "hyg_w")
	_connect(pfx + "hyg_w_vest", pfx + "hyg_w_vanity")
	_connect(pfx + "hyg_w", pfx + "hyg_w_vanity")
	_connect(pfx + "hyg_w_vest", pfx + "hyg_w_shower_entry")
	_connect(pfx + "hyg_w_shower_entry", pfx + "hyg_w_shower_in")
	_connect(pfx + "hyg_w_shower_in", pfx + "hyg_w_shower")
	_connect(pfx + "hyg_w_vest", pfx + "hyg_w_toilet_entry")
	_connect(pfx + "hyg_w_toilet_entry", pfx + "hyg_w_toilet_in")
	_connect(pfx + "hyg_w_toilet_in", pfx + "hyg_w_toilet")

	# East Hallway & East Hygiene Pod edges
	_connect(pfx + "corridor_e_s", pfx + "hyg_e_wait")
	_connect(pfx + "hyg_e_wait", pfx + "corridor_e_n")
	_connect(pfx + "corridor_e_n", pfx + "corridor_e_mouth")
	_connect(pfx + "corridor_e_mouth", pfx + "corridor_e_mid")
	_connect(pfx + "hyg_e_wait", pfx + "hyg_e_door")
	_connect(pfx + "hyg_e_door", pfx + "hyg_e_vest")
	_connect(pfx + "hyg_e_vest", pfx + "hyg_e")
	_connect(pfx + "hyg_e_vest", pfx + "hyg_e_vanity")
	_connect(pfx + "hyg_e", pfx + "hyg_e_vanity")
	_connect(pfx + "hyg_e_vest", pfx + "hyg_e_shower_entry")
	_connect(pfx + "hyg_e_shower_entry", pfx + "hyg_e_shower_in")
	_connect(pfx + "hyg_e_shower_in", pfx + "hyg_e_shower")
	_connect(pfx + "hyg_e_vest", pfx + "hyg_e_toilet_entry")
	_connect(pfx + "hyg_e_toilet_entry", pfx + "hyg_e_toilet_in")
	_connect(pfx + "hyg_e_toilet_in", pfx + "hyg_e_toilet")

	# Open Common Highway (strictly North of stairwell guardrail z = 2.075!)
	_connect(pfx + "corridor_w_mid", pfx + "common_w")
	_connect(pfx + "common_w", pfx + "common_center")
	_connect(pfx + "common_center", pfx + "common_e")
	_connect(pfx + "common_e", pfx + "corridor_e_mid")
	_connect(pfx + "common_center", pfx + "airlock_console")

	# Lounge Perimeter Edges
	_connect(pfx + "corridor_w_mid", pfx + "lounge_entry")
	_connect(pfx + "corridor_w_mouth", pfx + "lounge_s_turn")
	_connect(pfx + "lounge_entry", pfx + "lounge_s_turn")
	_connect(pfx + "lounge_s_turn", pfx + "lounge_s_aisle")
	_connect(pfx + "lounge_s_aisle", pfx + "lounge_front_sofa")
	_connect(pfx + "lounge_front_sofa", pfx + "lounge_front_n")
	_connect(pfx + "lounge_front_sofa", pfx + "lounge_tv_1")
	_connect(pfx + "lounge_front_n", pfx + "lounge_tv_2")
	_connect(pfx + "lounge_front_n", pfx + "lounge_read")

	# Galley Perimeter Edges (completely clears dining table & chairs!)
	_connect(pfx + "corridor_e_mid", pfx + "galley_coffee")
	_connect(pfx + "corridor_e_mid", pfx + "galley_aisle_w")
	_connect(pfx + "corridor_e_mouth", pfx + "galley_coffee")
	_connect(pfx + "corridor_e_mouth", pfx + "galley_aisle_s")
	_connect(pfx + "galley_coffee", pfx + "galley_aisle_s")
	_connect(pfx + "galley_coffee", pfx + "galley_aisle_w")
	_connect(pfx + "galley_aisle_s", pfx + "galley_seat_0")
	_connect(pfx + "galley_aisle_s", pfx + "galley_seat_1")
	_connect(pfx + "galley_aisle_s", pfx + "galley_counter_s")
	_connect(pfx + "galley_aisle_w", pfx + "galley_aisle_nw")
	_connect(pfx + "galley_aisle_nw", pfx + "galley_aisle_n")
	_connect(pfx + "galley_aisle_n", pfx + "galley_seat_2")
	_connect(pfx + "galley_aisle_n", pfx + "galley_seat_3")
	_connect(pfx + "galley_aisle_n", pfx + "galley_counter_n")
	_connect(pfx + "galley_counter_s", pfx + "galley_counter_m")
	_connect(pfx + "galley_counter_m", pfx + "galley_counter_n")
	_connect(pfx + "galley_counter_s", pfx + "galley_stove")
	_connect(pfx + "galley_counter_m", pfx + "galley_stove")
	_connect(pfx + "galley_counter_m", pfx + "galley_sink")
	_connect(pfx + "galley_counter_n", pfx + "galley_sink")
	_connect(pfx + "galley_counter_n", pfx + "galley_fridge")


func _build_hab_stair_graph(hx: float, pfx: String) -> void:
	## Exact 56.2-deg ship's stair geometry (SiteBuilder._stair_dims(): x in [-0.96..+0.96], z = 1.35)!
	## Guardrail encloses [-0.96..+1.11, 0.625..2.075] on N/S/E — opening STRICTLY on West (-X)!
	_add_wp_at(hx, pfx + "stair_approach_w", -2.05, LIVING_FLOOR_Y, STAIR_Z)
	_add_wp_at(hx, pfx + "stair_lip_top", STAIR_LIP_TOP_X, LIVING_FLOOR_Y, STAIR_Z)
	_add_wp_at(hx, pfx + "stair_lip_foot", STAIR_LIP_FOOT_X, BASEMENT_FLOOR_Y, STAIR_Z)
	_add_wp_at(hx, pfx + "stair_foot", 1.55, BASEMENT_FLOOR_Y, STAIR_Z)
	_connect(pfx + "corridor_w_mouth", pfx + "stair_approach_w")
	_connect(pfx + "common_w", pfx + "stair_approach_w")
	_connect(pfx + "stair_approach_w", pfx + "stair_lip_top")
	_connect(pfx + "stair_lip_top", pfx + "stair_lip_foot")
	_connect(pfx + "stair_lip_foot", pfx + "stair_foot")


func _build_storm_haven_graph(hx: float, pfx: String, spine_anchor_wp: String) -> void:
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
	## Floor-aware AND room-aware nearest waypoint lookup (NEVER snaps through a solid wall or across floors!).
	var src_room: String = _classify_world_pos_to_room(world_pos)
	var best_same_room: String = ""
	var best_same_room_d2: float = 1e18
	var best_same_floor: String = ""
	var best_same_floor_d2: float = 1e18
	var best_any: String = "common_center"
	var best_any_d2: float = 1e18

	for wp_id_v in _waypoints.keys():
		var wp_id: String = str(wp_id_v)
		var wp_pos: Vector3 = _waypoints[wp_id_v] as Vector3
		var d2: float = world_pos.distance_squared_to(wp_pos)
		if d2 < best_any_d2:
			best_any_d2 = d2
			best_any = wp_id
		if absf(wp_pos.y - world_pos.y) < 1.25:
			if d2 < best_same_floor_d2:
				best_same_floor_d2 = d2
				best_same_floor = wp_id
			if not src_room.is_empty() and _classify_world_pos_to_room(wp_pos) == src_room:
				if d2 < best_same_room_d2:
					best_same_room_d2 = d2
					best_same_room = wp_id

	if not best_same_room.is_empty():
		return best_same_room
	if not best_same_floor.is_empty():
		return best_same_floor
	return best_any


static func _is_stair_lip_wp(wp_id: String) -> bool:
	return wp_id.ends_with("stair_lip_top") or wp_id.ends_with("stair_lip_foot")


static func _is_tight_wp(wp_id: String) -> bool:
	return (
		_is_stair_lip_wp(wp_id)
		or wp_id.ends_with("stair_approach_w")
		or wp_id.ends_with("stair_foot")
		or wp_id.contains("_door")
		or wp_id.contains("door_")
		or wp_id.contains("_vest")
		or wp_id.contains("_toilet")
		or wp_id.contains("_shower")
		or wp_id.contains("_wait")
		or wp_id.ends_with("_side")
		or wp_id.ends_with("_wardrobe")
		or wp_id.ends_with("_desk")
		or wp_id.contains("berth_")
	)


func _find_path(start_wp: String, goal_wp: String) -> Array[String]:
	## True Euclidean 3D distance-weighted Dijkstra (with 1.35x stair-flight factor), cached O(1) per pair!
	if start_wp == goal_wp:
		return [goal_wp]
	if not _waypoints.has(start_wp) or not _waypoints.has(goal_wp):
		return [goal_wp]
	var cache_key: String = "%s>%s" % [start_wp, goal_wp]
	if _path_cache.has(cache_key):
		return (_path_cache[cache_key] as Array[String]).duplicate()

	var dist_map: Dictionary = {start_wp: 0.0}
	var came_from: Dictionary = {start_wp: ""}
	var visited: Dictionary = {}
	var open_nodes: Array[String] = [start_wp]

	while not open_nodes.is_empty():
		var best_idx: int = 0
		var best_cost: float = float(dist_map.get(open_nodes[0], 1e18))
		for oi in range(1, open_nodes.size()):
			var c_val: float = float(dist_map.get(open_nodes[oi], 1e18))
			if c_val < best_cost:
				best_cost = c_val
				best_idx = oi
		var cur: String = open_nodes[best_idx]
		open_nodes.remove_at(best_idx)
		if visited.has(cur):
			continue
		visited[cur] = true
		if cur == goal_wp:
			break
		var cur_pos: Vector3 = _waypoints[cur] as Vector3
		var nbrs: Array = _edges.get(cur, []) as Array
		for nxt_v in nbrs:
			var n_str: String = str(nxt_v)
			if visited.has(n_str) or not _waypoints.has(n_str):
				continue
			var nxt_pos: Vector3 = _waypoints[n_str] as Vector3
			var edge_cost: float = cur_pos.distance_to(nxt_pos)
			if absf(nxt_pos.y - cur_pos.y) > 0.5:
				edge_cost *= 1.35 # Realistic vertical effort factor on 56.2-deg ship stairs
			var alt: float = best_cost + edge_cost
			if alt < float(dist_map.get(n_str, 1e18)) - 0.0001:
				dist_map[n_str] = alt
				came_from[n_str] = cur
				open_nodes.append(n_str)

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


func _build_trimmed_path(world_pos: Vector3, goal_wp: String) -> Array[String]:
	## Builds a Dijkstra path and trims backward-snap U-turn at path[0] when already ahead along path[0]->path[1]!
	var start_wp: String = _nearest_waypoint(world_pos)
	var p: Array[String] = _find_path(start_wp, goal_wp)
	if p.size() >= 2 and not _is_stair_lip_wp(p[0]) and not _is_stair_lip_wp(p[1]):
		var p0: Vector3 = _waypoints[p[0]] as Vector3
		var p1: Vector3 = _waypoints[p[1]] as Vector3
		if absf(p0.y - world_pos.y) < 0.4 and absf(p1.y - world_pos.y) < 0.4:
			var r_pos: String = _classify_world_pos_to_room(world_pos)
			var r0: String = _classify_world_pos_to_room(p0)
			var r1: String = _classify_world_pos_to_room(p1)
			if r_pos == r0 and r_pos == r1:
				var seg: Vector3 = p1 - p0
				var seg_len_sq: float = seg.x * seg.x + seg.z * seg.z
				if seg_len_sq > 0.04:
					var rel: Vector3 = world_pos - p0
					var t_proj: float = (rel.x * seg.x + rel.z * seg.z) / seg_len_sq
					if t_proj > 0.02 and t_proj < 1.05:
						var closest := p0 + seg * clampf(t_proj, 0.0, 1.0)
						if world_pos.distance_squared_to(closest) < 0.55 * 0.55:
							p.pop_front()
	return p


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
			"outfit": "work",
			"target_outfit": "work",
			"entry_bed_state": "",
			"privacy_door": "",
			"room_key": "",
			"is_awake": false,
			"carried_prop": "",
			"deployed_to_block2": false,
			"force_walk": false,
			"chat_timer": 0.0,
			"chat_partner": "",
			"chat_partner_name": "",
			"pending_path": [] as Array[String],
			"pending_target_wp": "",
			"last_station_key": "",
			"action_status_text": "",
			"in_bed_sleeping": false,
			"in_toilet_stall": false,
			"in_shower_stall": false,
			"active_pod_key": "",
			"active_faucet_key": "",
			"pending_outfit_target": "work",
			"debug_cmd": "",
			"debug_step_lbl": "",
			"debug_queue": [] as Array[Dictionary],
			"debug_hold_timer": 0.0,
			"debug_hold_pose": PuppetScript.POSE_IDLE,
			"debug_hold_label": "",
			"held_hygiene_lock": "",
			"waiting_for_fixture": "",
			"waiting_target_wp": "",
			"waiting_timer": 0.0,
			"on_stair_dir": 0,
			"stair_step_progress": 0.0,
		}


# ---------------------------------------------------------------------------
# WAVE 2: AUTO-OPENING INTERIOR SLIDEDOORS, CHOREOGRAPHED ACTIONS & [F9] DEBUG DIRECTOR
# ---------------------------------------------------------------------------

func _resolve_fixtures_controller() -> Node:
	if _fixtures_ctrl != null and is_instance_valid(_fixtures_ctrl):
		return _fixtures_ctrl
	if is_inside_tree():
		var list := get_tree().get_nodes_in_group("hab_fixtures")
		if not list.is_empty():
			_fixtures_ctrl = list[0]
			return _fixtures_ctrl
	return null


func _resolve_audio_manager() -> Node:
	if _audio_mgr != null and is_instance_valid(_audio_mgr):
		return _audio_mgr
	if is_inside_tree():
		var list := get_tree().get_nodes_in_group("watney_audio_manager")
		if not list.is_empty():
			_audio_mgr = list[0]
			return _audio_mgr
		var root_node := get_tree().root
		if root_node != null:
			var found := root_node.get_node_or_null("WatneyAudioManager")
			if found != null:
				_audio_mgr = found
				return _audio_mgr
	return null


func _play_sfx(sfx_id: String, world_pos: Vector3) -> void:
	var am := _resolve_audio_manager()
	if am == null:
		return
	if am.has_method("play_sfx"):
		am.call("play_sfx", sfx_id, world_pos)


func _cache_slide_doors() -> void:
	if _slide_doors_cached or not is_inside_tree():
		return
	var group_doors := get_tree().get_nodes_in_group("slide_doors")
	if group_doors.is_empty():
		return
	_slide_doors_cached = true
	_slide_doors.clear()

	# Index stall doors from HabFixturesController so we distinguish privacy stalls from corridor/berth doors!
	var stall_lookup: Dictionary = {} # door_instance_id -> {"pod": String, "kind": String}
	var fc := _resolve_fixtures_controller()
	if fc != null:
		var pods_v: Variant = fc.get("_hygiene_pods")
		if pods_v is Dictionary:
			var pods_d := pods_v as Dictionary
			for pk_v in pods_d.keys():
				var pk := str(pk_v)
				var pd: Dictionary = pods_d[pk_v] as Dictionary
				var sd_sh: Variant = pd.get("shower_door", null)
				if sd_sh is Node:
					stall_lookup[(sd_sh as Node).get_instance_id()] = {"pod": pk, "kind": "shower"}
				var sd_tl: Variant = pd.get("toilet_door", null)
				if sd_tl is Node:
					stall_lookup[(sd_tl as Node).get_instance_id()] = {"pod": pk, "kind": "toilet"}

	for d_node in group_doors:
		if not (d_node is Node3D):
			continue
		var dn := d_node as Node3D
		var pos: Vector3 = dn.call("get_door_world_center") as Vector3 if dn.has_method("get_door_world_center") else dn.global_position
		var is_stall := stall_lookup.has(dn.get_instance_id())
		var st_info: Dictionary = stall_lookup.get(dn.get_instance_id(), {}) as Dictionary
		_slide_doors.append({
			"door": dn,
			"pos": pos,
			"is_stall": is_stall,
			"stall_pod": str(st_info.get("pod", "")),
			"stall_kind": str(st_info.get("kind", "")),
		})


func _tick_npc_slide_doors(dt: float) -> void:
	_door_tick_accum += dt
	if _door_tick_accum < DOOR_PROX_TICK_SEC:
		return
	_door_tick_accum = 0.0
	_cache_slide_doors()
	if _slide_doors.is_empty():
		return

	# Collect ONLY actively walking NPCs (stationary NPCs inside private berths/stalls keep doors closed!)
	var walkers: Array[Dictionary] = []
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		var cs: Dictionary = _crew_state[cid]
		var node: Node3D = cs["node"] as Node3D
		if not node.visible or bool(cs.get("deployed_to_block2", false)):
			continue
		var path_arr: Array = cs["path"] as Array
		if path_arr.is_empty() or float(cs.get("chat_timer", 0.0)) > 0.0:
			continue
		var puppet: PuppetScript = cs["puppet"] as PuppetScript
		if puppet != null and puppet.is_playing_action_sequence():
			continue
		walkers.append({
			"pos": node.global_position,
			"target_wp": str(cs.get("target_wp", "")),
			"current_wp": str(cs.get("current_wp", "")),
		})

	for drec in _slide_doors:
		var dn: Node3D = drec["door"] as Node3D
		if dn == null or not is_instance_valid(dn):
			continue
		var dpos: Vector3 = drec["pos"] as Vector3
		var is_stall: bool = bool(drec["is_stall"])
		var stall_kind: String = str(drec["stall_kind"])
		var want_npc_open := false
		for w in walkers:
			var wp: Vector3 = w["pos"] as Vector3
			if absf(wp.y - dpos.y) > 1.8:
				continue
			var dx := wp.x - dpos.x
			var dz := wp.z - dpos.z
			if dx * dx + dz * dz <= DOOR_OPEN_DIST_SQ:
				if is_stall:
					# Only open stall slide doors for a walker explicitly entering or leaving that stall!
					var tw: String = str(w["target_wp"])
					var cw: String = str(w["current_wp"])
					var suffix := "_" + stall_kind
					if tw.contains(suffix) or cw.contains(suffix):
						want_npc_open = true
						break
				else:
					want_npc_open = true
					break
		if dn.has_method("set_npc_proximity_open"):
			dn.call("set_npc_proximity_open", want_npc_open)


func _advance_crew_along_path(cid: String, cs: Dictionary, node: Node3D, dt: float) -> Dictionary:
	## Unified stair-kinematic + corner-smoothed movement engine shared by live schedules & [F9] Debug Director!
	var path_arr: Array = cs["path"] as Array
	var moved_dist: float = 0.0
	var stair_dir: int = 0
	var stair_step: float = 0.0
	var rem_dt: float = maxf(0.0, dt)

	# Detect if currently traversing the 56.2-deg ship's stair flight (stair_lip_foot <-> stair_lip_top)
	var cur_wp: String = str(cs.get("current_wp", ""))
	if not path_arr.is_empty():
		var first_next: String = str(path_arr[0])
		if first_next.ends_with("stair_lip_top") and (cur_wp.ends_with("stair_lip_foot") or node.position.y < LIVING_FLOOR_Y - 0.06):
			stair_dir = 1
		elif first_next.ends_with("stair_lip_foot") and (cur_wp.ends_with("stair_lip_top") or node.position.y > BASEMENT_FLOOR_Y + 0.06):
			stair_dir = -1

	var step_speed: float = STAIR_CLIMB_SPEED_MPS if stair_dir != 0 else WALK_SPEED_REAL_MPS
	var budget: float = rem_dt * step_speed

	while budget > 0.00001 and not path_arr.is_empty():
		var next_wp_id: String = str(path_arr[0])
		var next_pos: Vector3 = _waypoints[next_wp_id] as Vector3
		var to_next: Vector3 = next_pos - node.position
		var dist: float = to_next.length()

		# Re-check stair state when transitioning onto a new segment inside the same tick
		var seg_stair_dir: int = 0
		if next_wp_id.ends_with("stair_lip_top") and (str(cs.get("current_wp", "")).ends_with("stair_lip_foot") or node.position.y < LIVING_FLOOR_Y - 0.06):
			seg_stair_dir = 1
		elif next_wp_id.ends_with("stair_lip_foot") and (str(cs.get("current_wp", "")).ends_with("stair_lip_top") or node.position.y > BASEMENT_FLOOR_Y + 0.06):
			seg_stair_dir = -1

		# Open-floor natural corner lookahead (NEVER cuts corners on stairs, doorways, stalls, or berths!)
		if seg_stair_dir == 0 and path_arr.size() >= 2 and dist <= 0.20:
			var after_wp_id: String = str(path_arr[1])
			if not _is_tight_wp(next_wp_id) and not _is_tight_wp(after_wp_id):
				cs["current_wp"] = next_wp_id
				path_arr.pop_front()
				continue

		if dist <= budget:
			node.position = next_pos
			budget -= dist
			moved_dist += dist
			cs["current_wp"] = next_wp_id
			path_arr.pop_front()
			# If entering stairs mid-frame, scale remaining movement budget cleanly down to stair speed
			if not path_arr.is_empty():
				var nxt2: String = str(path_arr[0])
				var entering_stair: bool = (
					(next_wp_id.ends_with("stair_lip_foot") and nxt2.ends_with("stair_lip_top"))
					or (next_wp_id.ends_with("stair_lip_top") and nxt2.ends_with("stair_lip_foot"))
				)
				if entering_stair and seg_stair_dir == 0:
					budget *= (STAIR_CLIMB_SPEED_MPS / WALK_SPEED_REAL_MPS)
		else:
			var dir: Vector3 = to_next / dist
			node.position += dir * budget
			moved_dist += budget
			if seg_stair_dir != 0:
				stair_dir = seg_stair_dir
				var hx_ref: float = _hab_origin_x_for_world_x(node.position.x)
				var local_x: float = node.position.x - hx_ref
				# Strictly lock Z on stair centerline (1.35 m) and Y on exact 56.2-deg tread slope!
				var u_slope: float = clampf((STAIR_LIP_FOOT_X - local_x) / (STAIR_LIP_FOOT_X - STAIR_LIP_TOP_X), 0.0, 1.0)
				node.position.y = lerpf(BASEMENT_FLOOR_Y, LIVING_FLOOR_Y, u_slope)
				node.position.z = STAIR_Z
				# Face strictly straight up (+PI/2 West) or straight down (-PI/2 East) with zero yaw jitter
				var stair_yaw: float = (PI * 0.5) if seg_stair_dir > 0 else (-PI * 0.5)
				node.rotation.y = lerp_angle(node.rotation.y, stair_yaw, clampf(dt * 16.0, 0.35, 1.0))
				if seg_stair_dir > 0:
					stair_step = clampf((STAIR_X_FOOT - local_x) / STAIR_RUN_M, 0.0, 12.0)
				else:
					stair_step = clampf((local_x - STAIR_X_TOP) / STAIR_RUN_M, 0.0, 12.0)
			else:
				var flat_len_sq: float = dir.x * dir.x + dir.z * dir.z
				if flat_len_sq > 0.0001:
					var desired_yaw: float = atan2(-dir.x, -dir.z)
					node.rotation.y = lerp_angle(node.rotation.y, desired_yaw, clampf(dt * 11.0, 0.22, 1.0))
			budget = 0.0

	cs["path"] = path_arr
	cs["on_stair_dir"] = stair_dir
	cs["stair_step_progress"] = stair_step
	var eff_spd: float = (moved_dist / dt) if dt > 0.0001 else step_speed
	return {"moved": moved_dist, "speed": eff_spd, "stair_dir": stair_dir, "stair_step": stair_step}


func _hab_origin_x_for_world_x(wx: float) -> float:
	if wx < _hab_x + 15.0:
		return _hab_x
	if wx < _hab_x + 45.0:
		return _hab_x + 30.0
	return _hab_x + 60.0


static func _wp_hygiene_fixture_key(wp: String) -> String:
	## Maps any hygiene fixture waypoint to canonical lock key "<hab>:<side>:<fixture>" (or "" if not hygiene).
	if not (wp.contains("hyg_w") or wp.contains("hyg_e")):
		return ""
	if wp.ends_with("_wait") or wp.ends_with("_door") or wp.ends_with("_vest"):
		return ""
	var hab: String = _wp_hab_key(wp)
	var side: String = "hyg_e" if wp.contains("hyg_e") else "hyg_w"
	var fix: String = ""
	if wp.contains("_toilet"):
		fix = "toilet"
	elif wp.contains("_shower"):
		fix = "shower"
	elif wp.ends_with("_vanity") or wp.ends_with("hyg_w") or wp.ends_with("hyg_e"):
		fix = "vanity"
	if fix.is_empty():
		return ""
	return "%s:%s:%s" % [hab, side, fix]


static func _fixture_display_name(fixture_key: String) -> String:
	if fixture_key.ends_with(":toilet"):
		return "Restroom"
	if fixture_key.ends_with(":shower"):
		return "Shower"
	if fixture_key.ends_with(":vanity"):
		return "Vanity"
	return "Hygiene"


func _wait_wp_for_fixture_key(fixture_key: String) -> String:
	var parts: PackedStringArray = fixture_key.split(":")
	if parts.size() < 2:
		return ""
	return _hab_wp(parts[0], parts[1] + "_wait")


func _is_player_occupying_fixture(fixture_key: String) -> bool:
	if _cached_player_cam_pos == Vector3.INF:
		return false
	var parts: PackedStringArray = fixture_key.split(":")
	if parts.size() < 3:
		return false
	var hab: String = parts[0]
	var side: String = parts[1]
	var fix: String = parts[2]
	var hx: float = _hab_x if hab == "H1" else (_hab_x + 30.0 if hab == "H2_PLAYER" else _hab_x + 60.0)
	var p: Vector3 = _cached_player_cam_pos
	if p.y < -0.5 or p.y > 2.6:
		return false
	var lx: float = p.x - hx
	var lz: float = p.z
	if side == "hyg_w":
		if lx < -2.15 or lx > 0.0:
			return false
	else:
		if lx < 0.0 or lx > 2.15:
			return false
	match fix:
		"toilet":
			return lz >= -1.25 and lz <= 0.30
		"shower":
			return lz >= -5.10 and lz <= -3.35
		"vanity":
			return lz >= -3.35 and lz <= -1.25
	return false


func _try_acquire_hygiene_lock(cid: String, cs: Dictionary, fixture_key: String) -> bool:
	if fixture_key.is_empty():
		return true
	if _is_player_occupying_fixture(fixture_key):
		return false
	if _live_hygiene_locks.has(fixture_key) and str(_live_hygiene_locks[fixture_key]) != cid:
		return false
	var prev_lk: String = str(cs.get("held_hygiene_lock", ""))
	if not prev_lk.is_empty() and prev_lk != fixture_key:
		if str(_live_hygiene_locks.get(prev_lk, "")) == cid:
			_live_hygiene_locks.erase(prev_lk)
	_live_hygiene_locks[fixture_key] = cid
	cs["held_hygiene_lock"] = fixture_key
	return true


func _release_hygiene_lock(cid: String, cs: Dictionary) -> void:
	var prev_lk: String = str(cs.get("held_hygiene_lock", ""))
	if not prev_lk.is_empty():
		if str(_live_hygiene_locks.get(prev_lk, "")) == cid:
			_live_hygiene_locks.erase(prev_lk)
		cs["held_hygiene_lock"] = ""


func get_live_hygiene_locks() -> Dictionary:
	return _live_hygiene_locks.duplicate()


func _cleanup_all_actions_and_fixtures() -> void:
	_live_hygiene_locks.clear()
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		if not _crew_state.has(cid):
			continue
		var cs: Dictionary = _crew_state[cid]
		cs["held_hygiene_lock"] = ""
		cs["waiting_for_fixture"] = ""
		cs["waiting_target_wp"] = ""
		cs["waiting_timer"] = 0.0
		cs["on_stair_dir"] = 0
		var puppet: PuppetScript = cs["puppet"] as PuppetScript
		if puppet != null:
			if puppet.is_playing_action_sequence():
				puppet.stop_action_sequence(false)
			puppet.set_pants_lowered(false)
			puppet.set_shower_active(false)
	var fc := _resolve_fixtures_controller()
	if fc != null and fc.has_method("reset_all_active_vfx"):
		fc.call("reset_all_active_vfx")
	for drec in _slide_doors:
		var dn: Node3D = drec["door"] as Node3D
		if dn != null and is_instance_valid(dn) and dn.has_method("set_npc_proximity_open"):
			dn.call("set_npc_proximity_open", false)


func _release_crew_fixtures_if_any(cs: Dictionary) -> void:
	var fc := _resolve_fixtures_controller()
	if fc == null:
		return
	var fk: String = str(cs.get("active_faucet_key", ""))
	if not fk.is_empty():
		fc.call("set_faucet_running", fk, false)
		cs["active_faucet_key"] = ""
	var pk: String = str(cs.get("active_pod_key", ""))
	if not pk.is_empty():
		if bool(cs.get("in_shower_stall", false)):
			fc.call("set_shower_running", pk, false)
			fc.call("set_shower_towel_hung", pk, false)
			fc.call("set_stall_door_closed", pk, "shower", false)
		if bool(cs.get("in_toilet_stall", false)):
			fc.call("set_toilet_lid_open", pk, false)
			fc.call("set_stall_door_closed", pk, "toilet", false)


func _transition_crew_to_waypoint(
	cid: String, def: Dictionary, cs: Dictionary, puppet: PuppetScript, node: Node3D,
	target_wp: String, time_scale: float
) -> void:
	var allow_choreo: bool = (absf(time_scale) <= ACTION_MAX_TIME_SCALE and node.visible)
	var berth_wp: String = str(def["berth_wp"])

	# Turn off any active sink faucet cleanly before walking off
	var fc := _resolve_fixtures_controller()
	var fk: String = str(cs.get("active_faucet_key", ""))
	if not fk.is_empty() and fc != null:
		fc.call("set_faucet_running", fk, false)
		cs["active_faucet_key"] = ""

	# Stop looping non-exit action if playing
	if puppet != null and puppet.is_playing_action_sequence():
		var cur_seq := puppet.get_active_action_name()
		if cur_seq == "get_out_of_bed" or cur_seq == "use_toilet_exit" or cur_seq == "take_shower_exit":
			# Already playing an exit sequence; just update the destination once exit completes!
			var exit_origin_wp := (berth_wp + "_side") if cur_seq == "get_out_of_bed" else str(cs.get("current_wp", _nearest_waypoint(node.position)))
			cs["target_wp"] = target_wp
			cs["pending_target_wp"] = target_wp
			cs["pending_path"] = _find_path(exit_origin_wp, target_wp)
			return
		puppet.stop_action_sequence(false)

	# 1. Leaving bed -> play real-time 4.2 s get_out_of_bed choreography FIRST!
	if allow_choreo and bool(cs.get("in_bed_sleeping", false)) and target_wp != berth_wp and puppet != null:
		cs["in_bed_sleeping"] = false
		cs["target_wp"] = target_wp
		cs["pending_target_wp"] = target_wp
		cs["pending_path"] = _find_path(berth_wp + "_side", target_wp)
		cs["path"] = [] as Array[String]
		cs["last_station_key"] = ""
		_start_bed_sequence(cid, def, cs, puppet, "get_out_of_bed", func(_sn: String) -> void:
			_flush_pending_path(cs, node, berth_wp + "_side")
		)
		return

	# 2. Leaving toilet stall -> play real-time 3.6 s use_toilet_exit (pants up, lid down, flush, door open) FIRST!
	if allow_choreo and bool(cs.get("in_toilet_stall", false)) and not target_wp.ends_with("_toilet") and puppet != null:
		var pod_key: String = str(cs.get("active_pod_key", ""))
		var start_w: String = str(cs.get("current_wp", _nearest_waypoint(node.position)))
		cs["in_toilet_stall"] = false
		cs["target_wp"] = target_wp
		cs["pending_target_wp"] = target_wp
		cs["pending_path"] = _find_path(start_w, target_wp)
		cs["path"] = [] as Array[String]
		cs["last_station_key"] = ""
		var base_yaw: float = float(_wp_facing.get(start_w, node.rotation.y))
		puppet.play_action_sequence("use_toilet_exit", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, pod_key, ""),
			"on_finish": func(_sn: String) -> void:
				puppet.set_pants_lowered(false)
				_release_hygiene_lock(cid, cs)
				var next_fk: String = _wp_hygiene_fixture_key(str(cs.get("target_wp", "")))
				if not next_fk.is_empty():
					_try_acquire_hygiene_lock(cid, cs, next_fk)
				_flush_pending_path(cs, node, start_w)
		})
		return

	# 3. Leaving shower stall -> play real-time 3.8 s take_shower_exit (water off, grab towel, shower_active=false, door open) FIRST!
	if allow_choreo and bool(cs.get("in_shower_stall", false)) and not target_wp.ends_with("_shower") and puppet != null:
		var pod_key: String = str(cs.get("active_pod_key", ""))
		var start_w: String = str(cs.get("current_wp", _nearest_waypoint(node.position)))
		cs["in_shower_stall"] = false
		cs["target_wp"] = target_wp
		cs["pending_target_wp"] = target_wp
		cs["pending_path"] = _find_path(start_w, target_wp)
		cs["path"] = [] as Array[String]
		cs["last_station_key"] = ""
		var base_yaw: float = float(_wp_facing.get(start_w, node.rotation.y))
		puppet.play_action_sequence("take_shower_exit", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, pod_key, ""),
			"on_finish": func(_sn: String) -> void:
				puppet.set_shower_active(false)
				_release_hygiene_lock(cid, cs)
				var next_fk: String = _wp_hygiene_fixture_key(str(cs.get("target_wp", "")))
				if not next_fk.is_empty():
					_try_acquire_hygiene_lock(cid, cs, next_fk)
				_flush_pending_path(cs, node, start_w)
		})
		return

	# Ensure modesty safety on direct walk transition
	if puppet != null:
		if puppet.is_pants_lowered():
			puppet.set_pants_lowered(false)
		if puppet.is_shower_active():
			puppet.set_shower_active(false)
	cs["in_bed_sleeping"] = false
	cs["in_toilet_stall"] = false
	cs["in_shower_stall"] = false
	cs["action_status_text"] = ""
	cs["last_station_key"] = ""

	# Per-fixture live occupancy gate: if target hygiene fixture is occupied, wait cleanly outside hygiene door!
	var dest_fk: String = _wp_hygiene_fixture_key(target_wp)
	if dest_fk.is_empty():
		_release_hygiene_lock(cid, cs)
		cs["waiting_for_fixture"] = ""
		cs["waiting_target_wp"] = ""
	elif not _try_acquire_hygiene_lock(cid, cs, dest_fk):
		var wait_wp: String = _wait_wp_for_fixture_key(dest_fk)
		cs["waiting_for_fixture"] = dest_fk
		cs["waiting_target_wp"] = target_wp
		cs["waiting_timer"] = 0.0
		cs["activity"] = "Waiting for %s (Occupied)" % _fixture_display_name(dest_fk)
		cs["target_wp"] = target_wp
		cs["path"] = _build_trimmed_path(node.position, wait_wp) if _waypoints.has(wait_wp) else ([] as Array[String])
		cs["chat_timer"] = 0.0
		cs["chat_partner"] = ""
		return
	else:
		cs["waiting_for_fixture"] = ""
		cs["waiting_target_wp"] = ""

	# When heading to bed for sleep at live speed, walk to `<berth>_side` first so `get_into_bed` starts cleanly at aisle!
	var nav_goal: String = target_wp
	if allow_choreo and target_wp == berth_wp and _waypoints.has(berth_wp + "_side"):
		nav_goal = berth_wp + "_side"
	cs["target_wp"] = target_wp
	cs["path"] = _build_trimmed_path(node.position, nav_goal)
	cs["chat_timer"] = 0.0
	cs["chat_partner"] = ""


func _flush_pending_path(cs: Dictionary, node: Node3D, fallback_wp: String) -> void:
	cs["action_status_text"] = ""
	var ppath: Array = cs.get("pending_path", []) as Array
	if not ppath.is_empty():
		cs["path"] = ppath.duplicate()
		cs["pending_path"] = [] as Array[String]
		cs["pending_target_wp"] = ""
	elif not str(cs.get("target_wp", "")).is_empty():
		var start_w := _nearest_waypoint(node.position) if _waypoints.has(fallback_wp) else fallback_wp
		cs["path"] = _find_path(start_w, str(cs["target_wp"]))


func _trigger_station_choreography(
	cid: String, def: Dictionary, cs: Dictionary, puppet: PuppetScript,
	wp: String, pose: String, act_lbl: String, prop: String, target_outfit: String
) -> bool:
	if puppet == null:
		return false
	var hab: String = str(def["hab"])
	var berth_wp: String = str(def["berth_wp"])
	var base_yaw: float = float(_wp_facing.get(wp, puppet.rotation.y))

	# 1. Bedtime -> Atomic 4.6 s `get_into_bed` (peels sheet back 0-1.4 s -> climbs in -> pulls blanket over chest!)
	if wp == berth_wp and (act_lbl == "Sleeping" or pose == PuppetScript.POSE_SLEEP_SUPINE):
		if bool(cs.get("in_bed_sleeping", false)):
			return false
		_start_bed_sequence(cid, def, cs, puppet, "get_into_bed", func(_sn: String) -> void:
			cs["in_bed_sleeping"] = true
			cs["action_status_text"] = ""
			var bkey := str(CREW_BED_KEYS.get(cid, ""))
			if _bed_controllers.has(bkey):
				(_bed_controllers[bkey] as Node).call("set_bedding_state", "tucked_occupied")
				_bed_states[bkey] = "tucked_occupied"
		)
		return true

	# 2. Make Bed -> Real-time 6.2 s `make_bed` (smooths messy sheets -> made!)
	if pose == PuppetScript.POSE_MAKE_BED and (wp == berth_wp + "_side" or wp == berth_wp):
		_start_bed_sequence(cid, def, cs, puppet, "make_bed", func(_sn: String) -> void:
			cs["action_status_text"] = ""
			var bkey := str(CREW_BED_KEYS.get(cid, ""))
			if _bed_controllers.has(bkey):
				(_bed_controllers[bkey] as Node).call("set_bedding_state", "made")
				_bed_states[bkey] = "made"
		)
		return true

	# 3. Wardrobe Changing -> `change_to_shower_wrap` (5.4 s) or `change_clothes` (7.6 s)
	if pose == PuppetScript.POSE_CHANGE_CLOTHES and wp.ends_with("_wardrobe"):
		var tgt_o: String = str(cs.get("pending_outfit_target", target_outfit))
		if tgt_o.is_empty():
			tgt_o = target_outfit
		cs["pending_outfit_target"] = tgt_o
		var seq_w := "change_to_shower_wrap" if tgt_o == "shower" else "change_clothes"
		puppet.play_action_sequence(seq_w, {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", ""),
			"on_finish": func(_sn: String) -> void:
				puppet.set_outfit(tgt_o)
				cs["outfit"] = tgt_o
				cs["action_status_text"] = ""
		})
		return true

	# 4. Restroom Toilet -> `use_toilet_enter` (3.4 s) -> chains `use_toilet_sit_loop`!
	if pose == PuppetScript.POSE_HYGIENE_TOILET and wp.ends_with("_toilet"):
		var pod_key: String = _wp_pod_key(wp, hab)
		cs["active_pod_key"] = pod_key
		cs["in_toilet_stall"] = true
		puppet.play_action_sequence("use_toilet_enter", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, pod_key, ""),
			"on_finish": func(_sn: String) -> void:
				if bool(cs.get("in_toilet_stall", false)):
					puppet.set_pants_lowered(true)
					puppet.play_action_sequence("use_toilet_sit_loop", {
						"base_yaw": base_yaw,
						"blend_in": 0.08,
					})
		})
		return true

	# 5. Shower -> `take_shower_enter` (3.6 s) -> chains `take_shower_loop`!
	if pose == PuppetScript.POSE_HYGIENE_SHOWER and wp.ends_with("_shower"):
		var pod_key: String = _wp_pod_key(wp, hab)
		cs["active_pod_key"] = pod_key
		cs["in_shower_stall"] = true
		puppet.play_action_sequence("take_shower_enter", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, pod_key, ""),
			"on_finish": func(_sn: String) -> void:
				if bool(cs.get("in_shower_stall", false)):
					puppet.set_shower_active(true)
					puppet.play_action_sequence("take_shower_loop", {
						"base_yaw": base_yaw,
						"blend_in": 0.08,
					})
		})
		return true

	# 6. Vanity Hygiene (Brush Teeth / Groom Hair / Towel Dry / Wash Hands)
	if wp.ends_with("_vanity") or wp.ends_with("_hyg_w") or wp.ends_with("_hyg_e"):
		var pod_key: String = _wp_pod_key(wp, hab)
		var v_seq := "vanity_wash_hands"
		if prop == "toothbrush" or act_lbl.contains("Brush") or act_lbl.contains("Teeth"):
			v_seq = "vanity_brush_teeth"
		elif pose == PuppetScript.POSE_GROOM_HAIR:
			v_seq = "vanity_groom_hair"
		elif pose == PuppetScript.POSE_TOWEL_DRY:
			v_seq = "vanity_towel_dry"
		puppet.play_action_sequence(v_seq, {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, pod_key, pod_key),
		})
		return true

	# 7. Galley & Cleaning Actions
	var wp_hab := _wp_hab_key(wp)
	if wp.ends_with("galley_fridge"):
		puppet.play_action_sequence("fridge_grab", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", ""),
		})
		return true
	if wp.ends_with("galley_sink") and (pose == PuppetScript.POSE_WASH_DISHES or pose == PuppetScript.POSE_COOK_PREP):
		var sink_fk := "%s:galley_sink" % wp_hab
		puppet.play_action_sequence("wash_dishes_loop", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", sink_fk),
		})
		return true
	if wp.ends_with("galley_stove") and pose == PuppetScript.POSE_COOK_PREP:
		puppet.play_action_sequence("cook_meal_loop", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", ""),
		})
		return true
	if pose == PuppetScript.POSE_EAT_MEAL and wp.contains("galley_seat"):
		puppet.play_action_sequence("eat_meal_loop", {"base_yaw": base_yaw})
		return true
	if pose == PuppetScript.POSE_CLEAN_WIPE:
		puppet.play_action_sequence("clean_wipe_loop", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", ""),
		})
		return true
	if pose == PuppetScript.POSE_SWEEP:
		puppet.play_action_sequence("sweep_floor_loop", {
			"base_yaw": base_yaw,
			"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", ""),
		})
		return true

	return false


func _start_bed_sequence(
	cid: String, def: Dictionary, cs: Dictionary, puppet: PuppetScript,
	seq_name: String, on_finish_cb: Callable
) -> void:
	_resolve_bed_controllers()
	var berth_wp: String = str(def["berth_wp"])
	var bed_origin: Vector3 = _waypoints.get(berth_wp, puppet.position) as Vector3
	var aisle_sign: float = float(CREW_AISLE_SIGNS.get(cid, 1.0))
	var bkey: String = str(CREW_BED_KEYS.get(cid, ""))
	var bed_ctrl: Node = _bed_controllers.get(bkey, null) as Node
	puppet.play_action_sequence(seq_name, {
		"aisle_sign": aisle_sign,
		"bed_origin": bed_origin,
		"bed_controller": bed_ctrl,
		"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, "", ""),
		"on_finish": on_finish_cb,
	})


func _handle_action_event(
	cid: String, def: Dictionary, cs: Dictionary, puppet: PuppetScript,
	evt: Dictionary, pod_key: String, faucet_key: String
) -> void:
	var etype: String = str(evt.get("type", ""))
	var fc := _resolve_fixtures_controller()
	var hab: String = str(def["hab"])
	var bkey: String = str(CREW_BED_KEYS.get(cid, ""))

	match etype:
		"status":
			cs["action_status_text"] = str(evt.get("text", ""))
		"wardrobe_open":
			if fc != null and not bkey.is_empty():
				fc.call("set_wardrobe_open", bkey, bool(evt.get("value", false)), false)
		"swap_top":
			var tgt_t: String = str(cs.get("pending_outfit_target", cs.get("target_outfit", "work")))
			if puppet != null:
				puppet.set_top_outfit(tgt_t)
		"swap_bottom_shoes":
			var tgt_b: String = str(cs.get("pending_outfit_target", cs.get("target_outfit", "work")))
			if puppet != null:
				puppet.set_bottom_shoes_outfit(tgt_b)
			cs["outfit"] = tgt_b
		"swap_top_to_underwear":
			if puppet != null:
				puppet.set_top_outfit("underwear")
		"swap_bottom_to_underwear":
			if puppet != null:
				puppet.set_bottom_shoes_outfit("underwear")
		"apply_full_outfit":
			var full_o: String = str(evt.get("value", cs.get("pending_outfit_target", "work")))
			if puppet != null:
				puppet.set_outfit(full_o)
			cs["outfit"] = full_o
		"stall_door":
			if fc != null and not pod_key.is_empty():
				fc.call("set_stall_door_closed", pod_key, str(evt.get("stall", "toilet")), bool(evt.get("closed", true)), false)
		"toilet_lid":
			if fc != null and not pod_key.is_empty():
				fc.call("set_toilet_lid_open", pod_key, bool(evt.get("open", false)), false)
		"pants_lowered":
			if puppet != null:
				puppet.set_pants_lowered(bool(evt.get("value", false)))
		"sfx_flush":
			_play_sfx("sfx_toilet_vac_flush", puppet.global_position if puppet != null else Vector3.ZERO)
		"shower_active":
			var sh_on: bool = bool(evt.get("value", false))
			if fc != null and not pod_key.is_empty():
				var tint: Color = CREW_TOWEL_TINTS.get(cid, Color(0.84, 0.82, 0.78)) as Color
				fc.call("set_shower_towel_hung", pod_key, sh_on, tint)
			if puppet != null:
				puppet.set_shower_active(sh_on)
		"shower_water":
			if fc != null and not pod_key.is_empty():
				fc.call("set_shower_running", pod_key, bool(evt.get("value", false)))
		"faucet":
			var active_f: bool = bool(evt.get("value", false))
			var fk: String = faucet_key if not faucet_key.is_empty() else pod_key
			if fc != null and not fk.is_empty():
				fc.call("set_faucet_running", fk, active_f)
				cs["active_faucet_key"] = fk if active_f else ""
		"fridge_open":
			var fhab := _wp_hab_key(str(cs.get("target_wp", "")))
			if fhab.is_empty():
				fhab = hab
			if fc != null:
				fc.call("set_fridge_open", fhab, bool(evt.get("value", false)), false)
		"prop":
			var pk: String = str(evt.get("value", ""))
			cs["carried_prop"] = pk
			if puppet != null:
				puppet.set_carried_prop(pk)


static func _wp_pod_key(wp: String, fallback_hab: String) -> String:
	var h := _wp_hab_key(wp)
	if h.is_empty():
		h = fallback_hab
	var side := "hyg_e" if wp.contains("hyg_e") else "hyg_w"
	return "%s:%s" % [h, side]


# ---------------------------------------------------------------------------
# [F9] NPC ROUTINE DEBUG DIRECTOR — REAL MULTI-STEP NAVIGATION COMMAND QUEUE
# ---------------------------------------------------------------------------

func command_crew_routine(crew_id: String, routine_cmd: String, arg: String = "") -> bool:
	if not _crew_state.has(crew_id):
		return false
	var def := _find_crew_def(crew_id)
	if def.is_empty():
		return false
	var cs: Dictionary = _crew_state[crew_id]
	var puppet: PuppetScript = cs["puppet"] as PuppetScript
	var node: Node3D = cs["node"] as Node3D

	var cmd := routine_cmd.strip_edges().to_lower()
	if cmd == "resume_schedule":
		clear_crew_routine_override(crew_id)
		return true

	# Stop any currently playing loop or stale debug queue cleanly (keeping current world position!)
	_release_crew_fixtures_if_any(cs)
	if puppet != null and puppet.is_playing_action_sequence():
		puppet.stop_action_sequence(false)
	if puppet != null:
		puppet.set_pants_lowered(false)
		puppet.set_shower_active(false)
		if cmd in ["bedtime", "wake_and_make_bed", "change_clothes", "use_restroom", "take_shower", "brush_and_groom", "cook_and_eat", "clean_and_sweep"]:
			cs["carried_prop"] = ""
			puppet.set_carried_prop("")

	var hab: String = str(def["hab"])
	var berth_wp: String = str(def["berth_wp"])
	# Strict same-side hygiene pod assignment (West berths -> hyg_w, East berths -> hyg_e!)
	var pod_tag: String = str(CREW_HYGIENE_SIDE.get(crew_id, "hyg_w"))
	var pod_key: String = "%s:%s" % [hab, pod_tag]
	var sink_fk: String = "%s:galley_sink" % hab
	_release_hygiene_lock(crew_id, cs)
	cs["waiting_for_fixture"] = ""
	cs["waiting_target_wp"] = ""
	cs["waiting_timer"] = 0.0

	var q: Array[Dictionary] = []

	# If currently sleeping in bed and commanding a non-bedtime / leaving-bed routine, climb out of bed FIRST!
	var currently_in_bed: bool = bool(cs.get("in_bed_sleeping", false)) or (str(cs.get("activity", "")) == "Sleeping" and node.position.distance_to(_waypoints[berth_wp] as Vector3) < 0.35)
	if currently_in_bed and cmd != "bedtime":
		q.append({"type": "bed_action", "seq": "get_out_of_bed", "lbl": "Getting Out of Bed"})
		cs["in_bed_sleeping"] = false

	match cmd:
		"bedtime":
			if not currently_in_bed:
				q.append({"type": "walk", "wp": berth_wp + "_wardrobe", "lbl": "Walking to Berth Wardrobe", "priv_door": ""})
				q.append({"type": "action", "seq": "change_clothes", "target_outfit": "sleep", "lbl": "Changing into Sleepwear", "priv_door": "berth"})
				q.append({"type": "walk", "wp": berth_wp + "_side", "lbl": "Walking to Bedside", "priv_door": "berth"})
				q.append({"type": "bed_action", "seq": "get_into_bed", "lbl": "Getting Into Bed", "final_bed": "tucked_occupied"})
			q.append({"type": "hold", "duration": DEBUG_HOLD_DEFAULT_SEC, "pose": PuppetScript.POSE_SLEEP_SUPINE, "lbl": "Sleeping (Debug)", "in_bed": true})

		"wake_and_make_bed":
			if not currently_in_bed:
				q.append({"type": "walk", "wp": berth_wp + "_side", "lbl": "Walking to Bedside"})
			q.append({"type": "bed_action", "seq": "make_bed", "lbl": "Making Bed", "final_bed": "made"})
			q.append({"type": "walk", "wp": berth_wp + "_wardrobe", "lbl": "Walking to Wardrobe"})
			q.append({"type": "action", "seq": "change_clothes", "target_outfit": "work", "lbl": "Changing into Workwear", "priv_door": "berth"})
			q.append({"type": "hold", "duration": DEBUG_HOLD_DEFAULT_SEC, "pose": PuppetScript.POSE_IDLE, "lbl": "Ready for Shift (Debug)"})

		"change_clothes":
			var target_o: String = arg.strip_edges().to_lower()
			if target_o.is_empty() or not PuppetScript.OUTFIT_MESH_GROUPS.has(target_o):
				target_o = "casual"
			q.append({"type": "walk", "wp": berth_wp + "_wardrobe", "lbl": "Walking to Berth Wardrobe"})
			var wseq := "change_to_shower_wrap" if target_o == "shower" else "change_clothes"
			q.append({"type": "action", "seq": wseq, "target_outfit": target_o, "lbl": "Changing into %s" % target_o.capitalize(), "priv_door": "berth"})
			q.append({"type": "hold", "duration": DEBUG_HOLD_DEFAULT_SEC, "pose": PuppetScript.POSE_IDLE, "lbl": "Wearing %s (Debug)" % target_o.capitalize()})

		"use_restroom":
			var toilet_wp := _hab_wp(hab, pod_tag + "_toilet")
			var vanity_wp := _hab_wp(hab, pod_tag + "_vanity")
			q.append({"type": "walk", "wp": toilet_wp, "lbl": "Walking to Restroom"})
			q.append({"type": "action", "seq": "use_toilet_enter", "pod_key": pod_key, "lbl": "Entering Restroom Stall", "mark_toilet": true})
			q.append({"type": "action", "seq": "use_toilet_sit_loop", "pod_key": pod_key, "max_dur": 6.0, "lbl": "Using Restroom"})
			q.append({"type": "action", "seq": "use_toilet_exit", "pod_key": pod_key, "lbl": "Finishing Restroom", "clear_toilet": true})
			q.append({"type": "walk", "wp": vanity_wp, "lbl": "Walking to Vanity Sink"})
			q.append({"type": "action", "seq": "vanity_wash_hands", "pod_key": pod_key, "faucet_key": pod_key, "lbl": "Washing Hands"})
			q.append({"type": "hold", "duration": 10.0, "pose": PuppetScript.POSE_IDLE, "lbl": "Restroom Complete (Debug)"})

		"take_shower":
			var shower_wp := _hab_wp(hab, pod_tag + "_shower")
			var vanity_wp := _hab_wp(hab, pod_tag + "_vanity")
			q.append({"type": "walk", "wp": berth_wp + "_wardrobe", "lbl": "Walking to Berth (Get Towel)"})
			q.append({"type": "action", "seq": "change_to_shower_wrap", "target_outfit": "shower", "lbl": "Wrapping Shower Towel", "priv_door": "berth"})
			q.append({"type": "walk", "wp": shower_wp, "lbl": "Walking to Shower Stall"})
			q.append({"type": "action", "seq": "take_shower_enter", "pod_key": pod_key, "lbl": "Entering Shower", "mark_shower": true})
			q.append({"type": "action", "seq": "take_shower_loop", "pod_key": pod_key, "max_dur": 8.0, "lbl": "Showering"})
			q.append({"type": "action", "seq": "take_shower_exit", "pod_key": pod_key, "lbl": "Exiting Shower", "clear_shower": true})
			q.append({"type": "walk", "wp": vanity_wp, "lbl": "Walking to Vanity"})
			q.append({"type": "action", "seq": "vanity_towel_dry", "pod_key": pod_key, "lbl": "Towel Drying"})
			q.append({"type": "walk", "wp": berth_wp + "_wardrobe", "lbl": "Walking Back to Berth"})
			q.append({"type": "action", "seq": "change_clothes", "target_outfit": "casual", "lbl": "Changing into Casual Wear", "priv_door": "berth"})
			q.append({"type": "hold", "duration": DEBUG_HOLD_DEFAULT_SEC, "pose": PuppetScript.POSE_IDLE, "lbl": "Fresh from Shower (Debug)"})

		"brush_and_groom":
			var vanity_wp := _hab_wp(hab, pod_tag + "_vanity")
			q.append({"type": "walk", "wp": vanity_wp, "lbl": "Walking to Vanity Mirror"})
			q.append({"type": "action", "seq": "vanity_brush_teeth", "pod_key": pod_key, "faucet_key": pod_key, "lbl": "Brushing Teeth"})
			q.append({"type": "action", "seq": "vanity_groom_hair", "pod_key": pod_key, "lbl": "Grooming Hair"})
			q.append({"type": "hold", "duration": 12.0, "pose": PuppetScript.POSE_IDLE, "lbl": "Groomed (Debug)"})

		"cook_and_eat":
			q.append({"type": "walk", "wp": _hab_wp(hab, "galley_fridge"), "lbl": "Walking to Galley Fridge"})
			q.append({"type": "action", "seq": "fridge_grab", "lbl": "Grabbing Ingredients"})
			q.append({"type": "walk", "wp": _hab_wp(hab, "galley_stove"), "lbl": "Walking to Galley Stove"})
			q.append({"type": "action", "seq": "cook_meal_loop", "max_dur": 6.0, "lbl": "Cooking Meal"})
			q.append({"type": "walk", "wp": str(def["galley_wp"]), "lbl": "Walking to Dining Table"})
			q.append({"type": "action", "seq": "eat_meal_loop", "max_dur": 6.0, "lbl": "Eating Meal"})
			q.append({"type": "walk", "wp": _hab_wp(hab, "galley_sink"), "lbl": "Walking to Galley Sink"})
			q.append({"type": "action", "seq": "wash_dishes_loop", "faucet_key": sink_fk, "max_dur": 5.0, "lbl": "Washing Dishes", "stop_faucet": sink_fk})
			q.append({"type": "hold", "duration": 10.0, "pose": PuppetScript.POSE_IDLE, "lbl": "Kitchen Clean (Debug)"})

		"clean_and_sweep":
			q.append({"type": "walk", "wp": _hab_wp(hab, "common_center"), "lbl": "Walking to Hab Commons"})
			q.append({"type": "action", "seq": "sweep_floor_loop", "max_dur": 6.0, "lbl": "Sweeping Commons"})
			q.append({"type": "walk", "wp": _hab_wp(hab, "galley_stove"), "lbl": "Walking to Galley Counter"})
			q.append({"type": "action", "seq": "clean_wipe_loop", "max_dur": 5.0, "lbl": "Wiping Counters"})
			q.append({"type": "hold", "duration": 10.0, "pose": PuppetScript.POSE_IDLE, "lbl": "Cleaning Done (Debug)"})

		"go_to_lab":
			var cur_o := str(cs.get("outfit", "work"))
			if cur_o == "sleep" or cur_o == "shower":
				q.append({"type": "walk", "wp": berth_wp + "_wardrobe", "lbl": "Walking to Wardrobe"})
				q.append({"type": "action", "seq": "change_clothes", "target_outfit": "work", "lbl": "Changing into Workwear", "priv_door": "berth"})
			q.append({"type": "walk", "wp": str(def["shift1_wp"]), "lbl": "Walking Downstairs to Lab"})
			q.append({"type": "hold", "duration": DEBUG_HOLD_DEFAULT_SEC, "pose": str(def.get("shift1_pose", PuppetScript.POSE_WORK_LAB)), "lbl": str(def["shift1_lbl"]) + " (Debug)"})

		_:
			return false

	cs["debug_cmd"] = cmd
	cs["debug_queue"] = q
	cs["debug_hold_timer"] = 0.0
	cs["debug_step_lbl"] = ""
	cs["chat_timer"] = 0.0
	cs["chat_partner"] = ""
	cs["path"] = [] as Array[String]
	_advance_debug_queue(crew_id, def, cs, puppet, node)
	return true


func clear_crew_routine_override(crew_id: String) -> void:
	if not _crew_state.has(crew_id):
		return
	var cs: Dictionary = _crew_state[crew_id]
	var puppet: PuppetScript = cs["puppet"] as PuppetScript
	_release_crew_fixtures_if_any(cs)
	_release_hygiene_lock(crew_id, cs)
	if puppet != null:
		if puppet.is_playing_action_sequence():
			puppet.stop_action_sequence(false)
		puppet.set_pants_lowered(false)
		puppet.set_shower_active(false)
	cs["debug_cmd"] = ""
	cs["debug_step_lbl"] = ""
	cs["debug_queue"] = [] as Array[Dictionary]
	cs["debug_hold_timer"] = 0.0
	cs["waiting_for_fixture"] = ""
	cs["waiting_target_wp"] = ""
	cs["waiting_timer"] = 0.0
	cs["in_toilet_stall"] = false
	cs["in_shower_stall"] = false
	cs["action_status_text"] = ""
	cs["last_station_key"] = ""
	_decision_accum = DECISION_TICK_SEC


func get_crew_debug_snapshot() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for def in CREW_DEFS:
		var cid: String = str(def["id"])
		if not _crew_state.has(cid):
			continue
		var cs: Dictionary = _crew_state[cid]
		var puppet: PuppetScript = cs["puppet"] as PuppetScript
		var node: Node3D = cs["node"] as Node3D
		out.append({
			"crew_id": cid,
			"display_name": str(def.get("full_name", def["name"])),
			"hab": str(def["hab"]),
			"room": str(cs.get("room_key", "")),
			"activity": str(cs.get("activity", "")),
			"outfit": str(cs.get("outfit", "work")),
			"pants_lowered": puppet.is_pants_lowered() if puppet != null else false,
			"shower_active": puppet.is_shower_active() if puppet != null else false,
			"active_action": puppet.get_active_action_name() if puppet != null else "",
			"override_cmd": str(cs.get("debug_cmd", "")),
			"override_step": str(cs.get("debug_step_lbl", "")),
			"world_pos": node.global_position if node != null else Vector3.ZERO,
		})
	return out


func _step_debug_override_for_crew(
	cid: String, def: Dictionary, cs: Dictionary, puppet: PuppetScript, node: Node3D, dt: float
) -> bool:
	var arrived := false
	# 1. Active ActionSequence step
	if puppet != null and puppet.is_playing_action_sequence():
		puppet.step_action_sequence(dt)
		if not puppet.is_playing_action_sequence():
			_advance_debug_queue(cid, def, cs, puppet, node)
		return false

	# 2. Active Walk / Stair-Climb step (unified stair kinematics + corner smoothing!)
	var path_arr: Array = cs["path"] as Array
	if not path_arr.is_empty():
		var mv: Dictionary = _advance_crew_along_path(cid, cs, node, dt)
		var moved_dist: float = float(mv["moved"])
		var spd: float = float(mv["speed"])
		var sdir: int = int(mv["stair_dir"])
		var sstep: float = float(mv["stair_step"])
		var wpose: String = PuppetScript.POSE_STAIR_UP if sdir > 0 else (PuppetScript.POSE_STAIR_DOWN if sdir < 0 else PuppetScript.POSE_WALK)
		if puppet != null:
			puppet.set_activity_pose(wpose, dt, spd, Vector3.INF, moved_dist, sstep)
		cs["pose"] = wpose
		path_arr = cs["path"] as Array
		if path_arr.is_empty():
			arrived = true
			if str(cs.get("waiting_for_fixture", "")).is_empty():
				_advance_debug_queue(cid, def, cs, puppet, node)
		return arrived

	# 2b. Waiting cleanly outside hygiene door while another crewmember (or player) occupies that exact fixture!
	var wait_fk: String = str(cs.get("waiting_for_fixture", ""))
	if not wait_fk.is_empty():
		cs["waiting_timer"] = float(cs.get("waiting_timer", 0.0)) + dt
		var wait_lbl: String = "Waiting for %s (Occupied)" % _fixture_display_name(wait_fk)
		cs["activity"] = wait_lbl
		cs["debug_step_lbl"] = wait_lbl
		if _try_acquire_hygiene_lock(cid, cs, wait_fk):
			var goal_wp: String = str(cs.get("waiting_target_wp", ""))
			cs["waiting_for_fixture"] = ""
			cs["waiting_target_wp"] = ""
			cs["waiting_timer"] = 0.0
			if not goal_wp.is_empty() and _waypoints.has(goal_wp):
				cs["target_wp"] = goal_wp
				cs["path"] = _build_trimmed_path(node.position, goal_wp)
				cs["activity"] = "Entering %s" % _fixture_display_name(wait_fk)
				cs["debug_step_lbl"] = str(cs["activity"])
				return false
		var cur_w: String = str(cs.get("current_wp", ""))
		if _wp_facing.has(cur_w):
			node.rotation.y = lerp_angle(node.rotation.y, float(_wp_facing[cur_w]), clampf(dt * 8.0, 0.0, 1.0))
		if puppet != null:
			puppet.set_activity_pose(PuppetScript.POSE_IDLE, dt, 0.0, Vector3.INF, 0.0)
		cs["pose"] = PuppetScript.POSE_IDLE
		return false

	# 3. Hold final state cleanly for inspection before auto-resuming live schedule!
	var hold_t: float = float(cs.get("debug_hold_timer", 0.0))
	if hold_t > 0.0:
		hold_t -= dt
		cs["debug_hold_timer"] = hold_t
		var hpose: String = str(cs.get("debug_hold_pose", PuppetScript.POSE_IDLE))
		var twp: String = str(cs.get("target_wp", ""))
		if _wp_facing.has(twp) and hpose != PuppetScript.POSE_SLEEP_SUPINE:
			node.rotation.y = lerp_angle(node.rotation.y, float(_wp_facing[twp]), clampf(dt * 8.0, 0.0, 1.0))
		if puppet != null:
			puppet.set_activity_pose(hpose, dt, 0.0, Vector3.INF, 0.0)
		cs["pose"] = hpose
		if hold_t <= 0.0:
			clear_crew_routine_override(cid)
		return false

	_advance_debug_queue(cid, def, cs, puppet, node)
	return false


func _advance_debug_queue(
	cid: String, def: Dictionary, cs: Dictionary, puppet: PuppetScript, node: Node3D
) -> void:
	var q: Array = cs.get("debug_queue", []) as Array
	if q.is_empty():
		if float(cs.get("debug_hold_timer", 0.0)) <= 0.0:
			clear_crew_routine_override(cid)
		return

	var step: Dictionary = q.pop_front() as Dictionary
	cs["debug_queue"] = q
	var stype: String = str(step.get("type", ""))
	var lbl: String = str(step.get("lbl", ""))
	cs["debug_step_lbl"] = lbl
	cs["activity"] = lbl

	match stype:
		"walk":
			var goal_wp: String = str(step.get("wp", ""))
			if not _waypoints.has(goal_wp):
				_advance_debug_queue(cid, def, cs, puppet, node)
				return
			var dest_fk: String = _wp_hygiene_fixture_key(goal_wp)
			if dest_fk.is_empty():
				_release_hygiene_lock(cid, cs)
			elif not _try_acquire_hygiene_lock(cid, cs, dest_fk):
				# Exact fixture is occupied -> walk to hallway wait spot outside hygiene door & hold until free!
				var wait_wp: String = _wait_wp_for_fixture_key(dest_fk)
				var wait_lbl: String = "Waiting for %s (Occupied)" % _fixture_display_name(dest_fk)
				cs["waiting_for_fixture"] = dest_fk
				cs["waiting_target_wp"] = goal_wp
				cs["waiting_timer"] = 0.0
				cs["debug_step_lbl"] = wait_lbl
				cs["activity"] = wait_lbl
				cs["target_wp"] = wait_wp
				cs["path"] = _build_trimmed_path(node.position, wait_wp) if _waypoints.has(wait_wp) else ([] as Array[String])
				return
			var p_wps: Array[String] = _build_trimmed_path(node.position, goal_wp)
			cs["target_wp"] = goal_wp
			cs["path"] = p_wps
			cs["privacy_door"] = str(step.get("priv_door", ""))
			if p_wps.size() <= 1 and node.position.distance_to(_waypoints[goal_wp] as Vector3) < 0.08:
				node.position = _waypoints[goal_wp] as Vector3
				cs["path"] = [] as Array[String]
				_advance_debug_queue(cid, def, cs, puppet, node)

		"bed_action":
			var seq_b: String = str(step.get("seq", "get_into_bed"))
			var final_bed: String = str(step.get("final_bed", ""))
			_start_bed_sequence(cid, def, cs, puppet, seq_b, func(_sn: String) -> void:
				cs["action_status_text"] = ""
				if not final_bed.is_empty():
					var bkey := str(CREW_BED_KEYS.get(cid, ""))
					if _bed_controllers.has(bkey):
						(_bed_controllers[bkey] as Node).call("set_bedding_state", final_bed)
						_bed_states[bkey] = final_bed
				if seq_b == "get_into_bed":
					cs["in_bed_sleeping"] = true
					cs["target_wp"] = str(def["berth_wp"])
				elif seq_b == "get_out_of_bed":
					cs["in_bed_sleeping"] = false
			)

		"action":
			var seq_a: String = str(step.get("seq", ""))
			var pod_k: String = str(step.get("pod_key", ""))
			var fk: String = str(step.get("faucet_key", ""))
			var stop_fk: String = str(step.get("stop_faucet", ""))
			var tgt_o: String = str(step.get("target_outfit", ""))
			var priv_d: String = str(step.get("priv_door", ""))
			if not priv_d.is_empty():
				_apply_privacy_door_for_crew(cid, str(def["hab"]), priv_d)
			if not tgt_o.is_empty():
				cs["pending_outfit_target"] = tgt_o
				cs["target_outfit"] = tgt_o
			if bool(step.get("mark_toilet", false)):
				cs["in_toilet_stall"] = true
				cs["active_pod_key"] = pod_k
			if bool(step.get("mark_shower", false)):
				cs["in_shower_stall"] = true
				cs["active_pod_key"] = pod_k
			var base_yaw: float = float(_wp_facing.get(str(cs.get("target_wp", "")), node.rotation.y))
			var opts: Dictionary = {
				"base_yaw": base_yaw,
				"on_event": func(evt: Dictionary) -> void: _handle_action_event(cid, def, cs, puppet, evt, pod_k, fk),
				"on_finish": func(_sn: String) -> void:
					cs["action_status_text"] = ""
					if not tgt_o.is_empty() and puppet != null:
						puppet.set_outfit(tgt_o)
						cs["outfit"] = tgt_o
					if bool(step.get("clear_toilet", false)):
						cs["in_toilet_stall"] = false
						_release_hygiene_lock(cid, cs)
						if puppet != null:
							puppet.set_pants_lowered(false)
					if bool(step.get("clear_shower", false)):
						cs["in_shower_stall"] = false
						_release_hygiene_lock(cid, cs)
						if puppet != null:
							puppet.set_shower_active(false)
					if not stop_fk.is_empty():
						var fc2 := _resolve_fixtures_controller()
						if fc2 != null:
							fc2.call("set_faucet_running", stop_fk, false)
						cs["active_faucet_key"] = ""
					if seq_a == "vanity_wash_hands" or seq_a == "vanity_towel_dry" or seq_a == "vanity_groom_hair":
						_release_hygiene_lock(cid, cs)
			}
			if step.has("max_dur"):
				opts["max_duration"] = float(step["max_dur"])
			if puppet != null:
				puppet.play_action_sequence(seq_a, opts)

		"hold":
			cs["debug_hold_timer"] = float(step.get("duration", DEBUG_HOLD_DEFAULT_SEC))
			cs["debug_hold_pose"] = str(step.get("pose", PuppetScript.POSE_IDLE))
			cs["station_pose"] = str(cs["debug_hold_pose"])
			cs["activity"] = lbl
			if bool(step.get("in_bed", false)):
				cs["in_bed_sleeping"] = true
				cs["activity"] = "Sleeping"


func _find_crew_def(cid: String) -> Dictionary:
	for def in CREW_DEFS:
		if str(def["id"]) == cid:
			return def
	return {}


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


func _bind_economy_signals(econ: Object) -> void:
	if _sprout_signal_connected or econ == null or not is_instance_valid(econ):
		return
	if econ.has_signal("first_sprout_on_mars_achieved"):
		var cb := Callable(self, "trigger_first_sprout_gathering")
		if not econ.is_connected("first_sprout_on_mars_achieved", cb):
			econ.connect("first_sprout_on_mars_achieved", cb)
		_sprout_signal_connected = true


func _resolve_economy() -> Object:
	if _economy_obj != null and is_instance_valid(_economy_obj):
		_bind_economy_signals(_economy_obj)
		return _economy_obj
	if not is_inside_tree():
		return null
	var tree := get_tree()
	for gname: String in ["martian_economy", "hydro_lab_manager"]:
		var nodes := tree.get_nodes_in_group(gname)
		for nd in nodes:
			if nd.has_method("is_spe_shelter_active"):
				_economy_obj = nd
				_bind_economy_signals(_economy_obj)
				return _economy_obj
			var sim_v: Variant = nd.get("sim")
			if sim_v is Object and ("economy" in sim_v):
				var ec: Variant = (sim_v as Object).get("economy")
				if ec is Object and is_instance_valid(ec):
					_economy_obj = ec as Object
					_bind_economy_signals(_economy_obj)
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
					_bind_economy_signals(_economy_obj)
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
