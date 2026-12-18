class_name Wave2ConstructionController
extends Node3D
## Live arbitrary-speed deterministic Wave 2 (Block 2: H4-H6) 6-stage construction controller (D-033).
##
## Architecture (D-033 + MarsLandscapeBuilder + SiteBuilder Stage 1):
##  - Block 2 centers: H4 (-30.0, +30.0), H5 (0.0, +30.0), H6 (+30.0, +30.0)
##    oriented with rotation.y = PI (South-facing EVA airlocks onto North Street:
##    outer wall at z = +24.20, airlock outer at z = +21.60, ramp toe at z = +18.60).
##  - Oversized Permafrost Pit cutouts already punched in MarsLandscapeBuilder:
##    x in [hx - 12.75 .. hx + 12.75] (25.50 m E-W), z in [22.75 .. 36.85] (14.10 m N-S),
##    providing +1.60 m annular clearance on all 4 sides for dry-topsoil thermal insulation backfill.
##  - 6-Stage Deterministic Timeline (O(1) at 1x, 60x, bunk-skips, or debug_sol_override scrubbing):
##      Stage 0  (Sol 1..5):     Survey & Borrow Prep (flush pit caps at y=-0.02, zero black holes!)
##      Stage 1A (Sol 5..100):   Oversized Permafrost Pit Dig (y=-0.02 -> -3.85 m, ramp + CON-EXC-01 inside)
##      Stage 1B (Sol 100..165): Scraped Dry-Topsoil Thermal Bed (-3.85 -> -2.82 m) & Wall Liner
##      Stage 2  (Sol 165..295): Basement Lavacrete Walls inside lined pit + 1.60 m Annular Backfill + Tunnels
##      Stage 3  (Sol 295..435): Living-Level Lavacrete Shell & South-Facing EVA Airlocks
##      Stage 4  (Sol 435..555): Side-Cast CHAPEA Vaulted Roof Panels & LSMS Crane Hoisting
##      Stage 5  (Sol 555..645): Pressurization, Lights ON & HUMAN CREW Dust Cleanout (ZERO robots inside!)
##      Stage 6  (Sol 645..720): HUMAN CREW Hand Installation of Bare Uncustomized Furniture (1..8 rooms)
##      Complete (Sol >= 720):   Spotless, 100% walkable empty carbon-copy H4/H5/H6 + open Tunnel_NS_45!

const PAD_Y: float = -0.02
const BLOCK1_NORTH_WALL_Z: float = 5.80
const BLOCK2_CENTER_Z: float = 30.0

# Exact rotated (rotation.y = PI, South-facing) Block 2 footprint matching MarsLandscapeBuilder & SiteBuilder
const B2_HAB_HALF_X: float = 11.15
const B2_HAB_Z0: float = 24.35 # South airlock wall centerline (local -5.65)
const B2_HAB_Z1: float = 35.25 # North rear wall centerline (local +5.25)
const B2_THERMAL_LINER_M: float = 1.60
const B2_PIT_HALF_X: float = 12.75 # 25.50 m E-W
const B2_PIT_Z0: float = 22.75     # local -7.25
const B2_PIT_Z1: float = 36.85     # local +6.85 (14.10 m N-S; local center = -0.20)
const B2_PIT_LOCAL_Z_CENTER: float = ((B2_PIT_Z0 + B2_PIT_Z1) * 0.5) - BLOCK2_CENTER_Z # -0.20
const B2_PIT_WIDTH_X: float = B2_PIT_HALF_X * 2.0 # 25.50
const B2_PIT_DEPTH_Z: float = B2_PIT_Z1 - B2_PIT_Z0 # 14.10

# Pit vertical profile relative to PAD_Y (-0.02 m)
const PIT_FLOOR_MAX_WORLD_Y: float = -3.85 # +1.03 m deeper than basement slab bottom (-2.82 m)
const PIT_MAX_DEPTH_M: float = PAD_Y - PIT_FLOOR_MAX_WORLD_Y # 3.83 m
const THERMAL_BED_TOP_WORLD_Y: float = -2.82
const THERMAL_BED_LOCAL_Y: float = THERMAL_BED_TOP_WORLD_Y - PAD_Y # -2.80 m
const LIVING_FLOOR_WORLD_Y: float = 0.19
const BASEMENT_FLOOR_WORLD_Y: float = -2.68

# Outer wall bounds for proxy shell printing (matches SiteBuilder H2_X1+WALL_T=11.30, Z in [-5.80..+5.40])
const BLOCK2_HALF_W: float = 11.30
const BLOCK2_HALF_D: float = 5.60 # outer N-S half-span (South wall at z=24.20, North wall at z=35.40)
const BLOCK2_LOCAL_Z_MIN: float = -5.80
const BLOCK2_LOCAL_Z_MAX: float = 5.40
const NORTH_STREET_CLEARANCE_M: float = (B2_HAB_Z0 - 0.15) - BLOCK1_NORTH_WALL_Z # 18.40 m wall-to-wall

const WALL_THICK: float = 0.32
const WALL_MAX_H: float = 3.40
const BEAD_COURSE_M: float = 0.03
const SLAB_THICK: float = 0.18
const ROOF_PANELS_PER_HAB: int = 12
const FURNITURE_ROOMS_PER_HAB: int = 8
const SHIP5_ARRIVAL_SOL: float = 864.0
const BINDER_TOTAL_KG: float = 16000.0

# Exact D-035/D-036 goal-driven civil/ISRU 6-stage milestone boundaries (aligned with Options Construction Scrubber!)
const SOL_STAGE1A_START: float = 1.0   # Day-1 Topsoil Stripping (0 -> -0.80 m) -> Topsoil Stockpile (-49, +59)
const SOL_STAGE1B_START: float = 25.0  # Permafrost Dig (-0.80 -> -3.85 m) -> ISRU-ICE-01 + Crane Ramp/Exc Hoist!
const SOL_STAGE1C_START: float = 115.0 # Rampless Dry-Topsoil Thermal Bed (-3.85 -> -2.82 m) from Stockpile
const SOL_STAGE2_START: float = 165.0  # Basements, Bored Tunnels (0 surface marks), Crane Hardware & 1.60m Collar
const SOL_STAGE2_BACKFILL_START: float = 220.0
const SOL_STAGE3_START: float = 295.0  # Living-Level Shell Print & Crane South Titanium Airlock Picks
const SOL_STAGE4_START: float = 435.0  # 1:1 Curved CHAPEA Vaulted Roof Panel Hoisting
const SOL_STAGE5_START: float = 555.0  # Human Crew Dust Cleanout (ZERO robots inside!)
const SOL_STAGE6_START: float = 645.0  # Human Crew Hand Furniture Fitout
const SOL_COMPLETE: float = 720.0
const WAVE2_STANDBY_SOL: float = SOL_STAGE5_START

const HAB_NAMES: Array[String] = ["H4", "H5", "H6"]
const HAB_CENTERS_XZ: Array[Vector2] = [
	Vector2(-30.0, BLOCK2_CENTER_Z),
	Vector2(0.0, BLOCK2_CENTER_Z),
	Vector2(30.0, BLOCK2_CENTER_Z),
]
# Conflict-free D-035/D-036 West Yard & Dual-Bench Quarry coordinates (0.00 m overlap w/ Stowed CON-PRT-01 & Casting Apron!)
const CASTING_APRON_XZ: Vector2 = Vector2(-52.0, 30.0)
const CASTING_BIN_DOCK_XZ: Vector2 = Vector2(-52.0, 21.5) # South feed bin off West Boulevard!
const QUARRY_CENTER_XZ: Vector2 = Vector2(-105.0, 68.0)
const QUARRY_LOAD_DRY_XZ: Vector2 = Vector2(-84.0, 68.5)   # North Quarry Dock (Unit A Upper Dry Bench -> dry runs ONLY)
const QUARRY_POUR_DRY_XZ: Vector2 = Vector2(-84.0, 71.18)  # 2.68 m standoff: wheels clear fender, raised drum overhangs bed!
const QUARRY_STAGE_A_XZ: Vector2 = Vector2(-87.2, 71.4)    # Fixed zero-teleport staging hub for Unit A (Upper Dry)
const QUARRY_WINDROW_A_XZ: Vector2 = Vector2(-88.5, 71.4)  # Unit A windrow stockpile pour target (never empty dock air)
const QUARRY_LOAD_ICE_XZ: Vector2 = Vector2(-84.0, 62.5)   # South Quarry Dock (Unit B Lower Permafrost -> ISRU-ICE-01 ONLY)
const QUARRY_POUR_ICE_XZ: Vector2 = Vector2(-84.0, 65.18)  # 2.68 m standoff: wheels clear fender, raised drum overhangs bed!
const QUARRY_STAGE_B_XZ: Vector2 = Vector2(-87.2, 61.5)    # Fixed zero-teleport staging hub for Unit B (Lower Permafrost)
const QUARRY_WINDROW_B_XZ: Vector2 = Vector2(-88.5, 63.5)  # Unit B windrow stockpile pour target (never empty dock air)
const QUARRY_LOAD_DOCK_XZ: Vector2 = QUARRY_LOAD_DRY_XZ
const QUARRY_EXC_POUR_XZ: Vector2 = QUARRY_POUR_DRY_XZ
const TOPSOIL_STOCKPILE_XZ: Vector2 = Vector2(-49.0, 59.0)
# Flat West Toe Apron strictly OUTSIDE the 30 x 16.5 m mound (x in [-64..-34], z in [50.75..67.25]) -> ZERO mound burial!
const TOPSOIL_TIP_DOCK_XZ: Vector2 = Vector2(-66.8, 59.0)
const STOCKPILE_EXC_STAGE_XZ: Vector2 = Vector2(-63.8, 62.6)
const STOCKPILE_EXC_POUR_XZ: Vector2 = Vector2(-64.12, 59.0) # 2.68 m East of hauler, yaw=-PI/2 facing West into open bed!
const ISRU_ICE_XZ: Vector2 = Vector2(-84.0, 21.5)
const ISRU_ICE_HOPPER_DOCK_XZ: Vector2 = Vector2(-76.0, 21.5)
const ISRU_COLD_BUFFER_XZ: Vector2 = Vector2(-98.0, 21.5)
const ISRU_TAILINGS_XZ: Vector2 = Vector2(-84.0, 31.5)
const ISRU_BLADDERS_XZ: Vector2 = Vector2(-84.0, 13.0)
const HW_STAGING_PAD_XZ: Vector2 = Vector2(-86.0, 45.5)
const HW_STAGING_DOCK_XZ: Vector2 = Vector2(-77.5, 45.5)
const FSP3_WORLD_XZ: Vector2 = Vector2(-147.0, 10.0)
const RODWELL_WORLD_XZ: Vector2 = Vector2(-72.0, 8.0)

# Conflict-free Arterial & Bypass centerlines (>= +4.3 m clear of Stowed CON-PRT-01, >= +2.1 m clear of Casting Apron!)
const WEST_ARTERIAL_X: float = -70.5
const WEST_BLVD_Z: float = 19.5
const NORTH_STREET_HAUL_Z: float = 20.85
const NORTH_BYPASS_Z: float = 46.8

const HAULER_BARREL_LEN: float = 0.460
const HAULER_BELLOWS_REST_LEN: float = 0.120295
const HAULER_WHEEL_RADIUS: float = 0.420
const EXCAVATOR_WHEEL_RADIUS: float = 0.460
const CRANE_WHEEL_RADIUS: float = 0.350

# Solar daytime work shift (LMST hours) with 15-min smooth undock (06:45-07:00) & dock (17:15-17:30) ramps!
const SOLAR_SHIFT_MOBILIZE_HOUR: float = 6.75
const SOLAR_SHIFT_START_HOUR: float = 7.0
const SOLAR_SHIFT_DEMOB_HOUR: float = 17.25
const SOLAR_SHIFT_END_HOUR: float = 17.5
const CHARGING_RAIL_CENTER_XZ: Vector2 = Vector2(-55.25, 12.5)
const CHARGE_BAY_CRANE_XZ: Vector2 = Vector2(-60.3, 12.5)
const CHARGE_BAY_EXC_A_XZ: Vector2 = Vector2(-56.8, 12.5)
const CHARGE_BAY_EXC_B_XZ: Vector2 = Vector2(-53.3, 12.5)
const CHARGE_BAY_HAULER_XZ: Vector2 = Vector2(-49.8, 12.5)
const CRANE_STOWED_XZ: Vector2 = CHARGE_BAY_CRANE_XZ
const EXC_B_STANDBY_XZ: Vector2 = CHARGE_BAY_EXC_B_XZ
const HAULER_STANDBY_XZ: Vector2 = CHARGE_BAY_HAULER_XZ

# Dual-clock work cycle:
#  - Live play (debug_sol_override < 0): 100 s real-time base cycle (capped <= 2.5x at Ultra 60x) -> 0.42-0.48 m/s cut, 1.8-3.0 m/s haul!
#  - Deterministic scrubber/tests (debug_sol_override >= 0): pure O(1) from continuous sol at HAUL_CYCLE_FREQ!
const WORK_CYCLE_BASE_SEC: float = 100.0
const HAUL_CYCLE_FREQ: float = 24.0
const SINTER_CYCLE_FREQ: float = 72.0
const PRINT_CYCLE_FREQ: float = 96.0
const CRANE_HOIST_FREQ: float = 96.0
const EXC_QUARRY_FREQ: float = 24.0
const CREW_SWEEP_FREQ: float = 160.0

const GANTRY_SUPPORT_WHEEL_RADIUS: float = 0.340
const GANTRY_PRINT_NOZZLE_BASE_Y: float = 1.590
const GANTRY_SINTER_HEAD_BASE_Y: float = 1.535
const PBR_DIR: String = "res://assets/terrain/pbr/"
const TATAMI_DIR: String = "res://assets/textures/tatami/"

const FURNITURE_ROOM_ORDER: Array[String] = [
	"berth1", "berth2", "berth3", "berth4",
	"hygiene", "galley_dining", "lounge", "basement_benches",
]

@export var debug_sol_override: float = -1.0
@export var debug_night_preview: bool = false

var _height_fn: Callable = Callable()
var _infra_root: Node3D = null
var _mars_clock: Node = null
var _site_builder: Node = null
var _graded_pad_mat: Material = null
var _pad_mat_synced: bool = false
var _mats: Dictionary = {}

var _telemetry_accum: float = 0.0
var _last_applied_sol: float = -9999.0
var _last_shift_sig: String = ""
# Monotonic real-time/speed-capped work clock (starts at 72 s -> hauler rolling back into H4 for an immediate visible pour on Sol 1!)
var _work_cycle_s: float = 72.0
var _last_applied_work_s: float = -9999.0
var _vehicle_telemetry: Dictionary = {}
var last_state: Dictionary = {}
var last_machinery_state: Dictionary = {}
var last_crew_state: Dictionary = {}
var last_noc_text: String = ""
var last_countdown_text: String = ""

# Dynamic visual node references (ZERO _tunnel_trenches -> 100% untouched Mars ground over bored tunnels!)
var _hab_nodes: Array[Dictionary] = []
var _quarry_root: Node3D = null
var _quarry_bench_mat: ShaderMaterial = null
var _quarry_road_mat: ShaderMaterial = null
var _quarry_windrow: Node3D = null
var _stockpile_root: Node3D = null
var _stockpile_mound: Node3D = null
var _isru_ice_root: Node3D = null
var _isru_cold_buffer_mound: Node3D = null
var _isru_tailings_mound: Node3D = null
var _isru_steam_particles: GPUParticles3D = null
var _isru_status_beacon: MeshInstance3D = null
var _hw_staging_root: Node3D = null
var _hw_staging_items: Array[Dictionary] = []
var _survey_root: Node3D = null
var _interior_crew_root: Node3D = null
var _interior_workers: Array[Dictionary] = []

# Shared 1:1 curved CHAPEA vaulted roof panel cache from SiteBuilder (0 extra geometry duplication!)
var _curved_roof_meshes: Array[ArrayMesh] = []
var _curved_roof_mat: Material = null

# West Yard E-W Inductive Charging Rail + 4 Portable Solar/LED Work-Light Tripods (shadow_enabled = false!)
var _charging_rail_root: Node3D = null
var _charge_leds: Array[MeshInstance3D] = []
var _charge_yard_lights: Array[Dictionary] = []
var _work_light_root: Node3D = null
var _work_light_tripods: Array[Dictionary] = []

# Track last pushed SiteBuilder state per hab to avoid redundant light/collision rebuilds
var _sb_hab_cache: Array[String] = ["", "", ""]
var _sb_tunnel_cache: String = ""

# Batch 1 & Batch 2 Stage 3 GLB Rigs & Articulated Pivot Caches
var _exc_a: Dictionary = {}
var _exc_b: Dictionary = {}
var _excavator_rig: Node3D = null

var _sinterer_rig: Node3D = null
var _gantry_rig: Node3D = null
var _gantry_glb: Node3D = null
var _gantry_bridge: Node3D = null
var _gantry_trolley: Node3D = null
var _gantry_mast: Node3D = null
var _gantry_print_head: Node3D = null
var _gantry_sinter_head: Node3D = null
var _gantry_support_wheel: Node3D = null
var _gantry_sinter_glow: MeshInstance3D = null
var _gantry_print_bead_glow: MeshInstance3D = null
var _gantry_print_embers: GPUParticles3D = null
var _gantry_beacon: MeshInstance3D = null
var _gantry_bridge_base_pos: Vector3 = Vector3.ZERO
var _gantry_trolley_base_pos: Vector3 = Vector3.ZERO
var _gantry_mast_base_pos: Vector3 = Vector3.ZERO
var _gantry_cols: Array[CollisionShape3D] = []

var _hauler_rig: Node3D = null
var _hauler_col: CollisionShape3D = null
var _haul_bed: Node3D = null
var _haul_load: Node3D = null
var _haul_load_meshes: Array[MeshInstance3D] = []
var _haul_flatbed_crate: Node3D = null
var _last_hauler_mat_kind: String = ""
var _haul_load_base_pos: Vector3 = Vector3.ZERO
var _haul_load_base_scale: Vector3 = Vector3.ONE
var _haul_pour_stream: MeshInstance3D = null
var _haul_dump_particles: GPUParticles3D = null
var _haul_strobe: MeshInstance3D = null
var _haul_wheels: Array[Node3D] = []
var _haul_act_nodes: Dictionary = {}

var _casting_jig_root: Node3D = null
var _casting_panels: Array[Node3D] = []

var _crane_rig: Node3D = null
var _crane_glb: Node3D = null
var _crane_slewing: Node3D = null
var _crane_spreader: Node3D = null
var _crane_payload: Node3D = null
var _crane_payload_mi: MeshInstance3D = null
var _crane_payload_sock: Node3D = null
var _crane_spoil_skip: Node3D = null
var _crane_hw_payloads: Dictionary = {} # "borer", "mep", "stairs", "airlock"
var _crane_exc_bridle: Node3D = null
var _crane_staging_panel: Node3D = null
var _crane_staging_mi: MeshInstance3D = null
var _crane_last_panel_idx: int = -1
var _crane_strobe: MeshInstance3D = null
var _crane_wheels: Array[Node3D] = []
var _crane_deployed_defaults: Dictionary = {}
var _crane_mode_deployed: int = -1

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


func set_night_preview(enabled: bool) -> void:
	debug_night_preview = enabled
	var target_sol: float = _get_active_sol()
	_apply_visuals(target_sol)
	_push_telemetry(last_state)


func get_active_sol() -> float:
	return _get_active_sol()


func _get_solar_shift_info() -> Dictionary:
	## Evaluates Martian LMST solar work shift with smooth 15-min undock (06:45-07:00) & dock (17:15-17:30)
	## transition ramps so vehicles NEVER snap 50-120 m at shift boundaries!
	## Options Construction Scrubber previews (debug_sol_override >= 0.0) default to midday solar work
	## unless debug_night_preview is explicitly enabled.
	if debug_night_preview:
		return {
			"lmst_hour": 21.5,
			"is_work_shift": false,
			"is_night_lights": true,
			"sun_elevation_deg": -12.0,
			"shift_name": "NIGHT_RECHARGE",
			"shift_phase": "NIGHT_CHARGING",
			"shift_blend": 0.0,
		}
	if debug_sol_override >= 0.0:
		return {
			"lmst_hour": 12.0,
			"is_work_shift": true,
			"is_night_lights": false,
			"sun_elevation_deg": 42.0,
			"shift_name": "DAY_SOLAR_WORK",
			"shift_phase": "ACTIVE",
			"shift_blend": 1.0,
		}
	var clk: Node = _resolve_mars_clock()
	if clk != null:
		var mins_v: Variant = clk.get("minutes_in_sol")
		var len_v: Variant = clk.get("sol_length_minutes")
		var elev_v: Variant = clk.get("sun_elevation_deg")
		var mins: float = float(mins_v) if mins_v != null else 540.0
		var sol_len: float = maxf(1.0, float(len_v) if len_v != null else 1477.0)
		var sun_elev: float = float(elev_v) if elev_v != null else 35.0
		var lmst_hour: float = fposmod((mins / sol_len) * 24.0, 24.0)
		var is_night: bool = (sun_elev < 4.0)
		var shift_phase: String = "NIGHT_CHARGING"
		var shift_blend: float = 0.0
		var is_work: bool = false
		if lmst_hour >= SOLAR_SHIFT_START_HOUR and lmst_hour <= SOLAR_SHIFT_DEMOB_HOUR:
			shift_phase = "ACTIVE"
			shift_blend = 1.0
			is_work = true
		elif lmst_hour >= SOLAR_SHIFT_MOBILIZE_HOUR and lmst_hour < SOLAR_SHIFT_START_HOUR:
			shift_phase = "MOBILIZING"
			shift_blend = _smoothstep01((lmst_hour - SOLAR_SHIFT_MOBILIZE_HOUR) / maxf(0.01, SOLAR_SHIFT_START_HOUR - SOLAR_SHIFT_MOBILIZE_HOUR))
			is_work = true
		elif lmst_hour > SOLAR_SHIFT_DEMOB_HOUR and lmst_hour <= SOLAR_SHIFT_END_HOUR:
			shift_phase = "DEMOBILIZING"
			shift_blend = _smoothstep01((SOLAR_SHIFT_END_HOUR - lmst_hour) / maxf(0.01, SOLAR_SHIFT_END_HOUR - SOLAR_SHIFT_DEMOB_HOUR))
			is_work = true
		return {
			"lmst_hour": lmst_hour,
			"is_work_shift": is_work,
			"is_night_lights": is_night,
			"sun_elevation_deg": sun_elev,
			"shift_name": "DAY_SOLAR_WORK" if is_work else "NIGHT_RECHARGE",
			"shift_phase": shift_phase,
			"shift_blend": shift_blend,
		}
	return {
		"lmst_hour": 12.0,
		"is_work_shift": true,
		"is_night_lights": false,
		"sun_elevation_deg": 42.0,
		"shift_name": "DAY_SOLAR_WORK",
		"shift_phase": "ACTIVE",
		"shift_blend": 1.0,
	}


func _get_visual_playback_rate() -> float:
	## Maps MarsClock time scale to bounded physical playback speed:
	##  - Paused: 0.0
	##  - Real-Time (1x) & Normal (3.3 min/s): 1.0x (0.42-0.48 m/s cut, 1.8-3.0 m/s haul)
	##  - Fast (4x = 13.2 min/s): smoothly ramps to 1.8x
	##  - Sky Watch (20x) / Ultra (60x = 198 min/s): strictly capped at 2.5x (zero Formula-1 strobe blur!)
	var clk: Node = _resolve_mars_clock()
	if clk == null:
		return 1.0
	var paused_v: Variant = clk.get("paused")
	if paused_v != null and bool(paused_v):
		return 0.0
	var rate_v: Variant = clk.get("time_scale_min_per_sec")
	var ts: float = float(rate_v) if rate_v != null else 3.3
	if ts <= 0.0001:
		return 0.0
	if ts <= 3.5:
		return 1.0
	if ts <= 13.5:
		return lerpf(1.0, 1.8, clampf((ts - 3.5) / 10.0, 0.0, 1.0))
	return lerpf(1.8, 2.5, clampf((ts - 13.5) / 184.5, 0.0, 1.0))


func _get_cycle_total(sol: float) -> float:
	if debug_sol_override >= 0.0:
		return sol * HAUL_CYCLE_FREQ
	return _work_cycle_s / WORK_CYCLE_BASE_SEC


func _get_anim_sec(sol: float) -> float:
	if debug_sol_override >= 0.0:
		return sol * HAUL_CYCLE_FREQ * WORK_CYCLE_BASE_SEC
	return _work_cycle_s


func step_work_clock(dt_real: float) -> void:
	## Advances the live real-time/speed-capped work clock and refreshes machinery immediately.
	## Used both by _process(delta) and by automated live-speed verification tests.
	var active_sol: float = _get_active_sol()
	var sinfo: Dictionary = _get_solar_shift_info()
	var shift_phase: String = str(sinfo.get("shift_phase", "ACTIVE"))
	var playback: float = _get_visual_playback_rate()
	var advanced_work: bool = false
	if debug_sol_override < 0.0 and shift_phase == "ACTIVE" and playback > 0.0 and dt_real > 0.0:
		_work_cycle_s += minf(dt_real, 0.1) * playback
		advanced_work = true
	var ssig: String = "%s|%s|%.4f" % [
		str(sinfo["shift_name"]), str(bool(sinfo["is_night_lights"])), float(sinfo.get("shift_blend", 1.0))
	]
	if advanced_work or absf(_work_cycle_s - _last_applied_work_s) > 0.0001 or absf(active_sol - _last_applied_sol) > 0.00001 or ssig != _last_shift_sig:
		_last_applied_work_s = _work_cycle_s
		_apply_visuals(active_sol)


func get_vehicle_hover_telemetry(vehicle_id: String) -> String:
	return str(_vehicle_telemetry.get(vehicle_id, ""))


func _process(delta: float) -> void:
	step_work_clock(delta)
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
	return PAD_Y


# ---------------------------------------------------------------------------
# PURE O(1) DETERMINISTIC 6-STAGE CONSTRUCTION STATE SIMULATOR (D-033)
# ---------------------------------------------------------------------------

static func compute_state(sol_raw: float) -> Dictionary:
	var sol: float = maxf(0.0, sol_raw)
	var stage: int = 0
	var stage_code: String = "STAGE_0_SURVEY"
	var phase: int = 0
	var phase_name: String = "STAGE 0: SURVEY & BORROW PREP"
	var active_hab_idx: int = 0
	var print_status: String = "SURVEYING BLOCK 2 PAD & BORROW CUT"

	var pit_depth_frac: Array[float] = [0.0, 0.0, 0.0]     # 0 -> 1 (y=-0.02 -> -3.85 m)
	var thermal_liner_frac: Array[float] = [0.0, 0.0, 0.0] # 0 -> 1 (subfloor -3.85 -> -2.82 + walls)
	var annular_backfill: Array[float] = [0.0, 0.0, 0.0]   # 0 -> 1 (1.60 m moat -2.82 -> -0.02 m)
	var slab_progress: Array[float] = [0.0, 0.0, 0.0]
	var hab_basement_built: Array[bool] = [false, false, false]
	var hab_wall_heights: Array[float] = [0.0, 0.0, 0.0]
	var hab_wall_courses: Array[int] = [0, 0, 0]
	var hab_airlock_placed: Array[bool] = [false, false, false]
	var hab_living_built: Array[bool] = [false, false, false]
	var hab_roof_panels: Array[int] = [0, 0, 0]
	var hab_roof_built: Array[bool] = [false, false, false]
	var hab_sealed: Array[bool] = [false, false, false]
	var hab_lights_powered: Array[bool] = [false, false, false]
	var hab_dust_cleanout: Array[float] = [0.0, 0.0, 0.0]  # 0 (full dust) -> 1 (spotless)
	var hab_furniture_count: Array[int] = [0, 0, 0]        # 0..8 bare uncustomized rooms
	var ew_tunnels_visible: bool = false
	var ns_tiein_open: bool = false
	var casting_panels_cured: int = 0
	var binder_used_frac: float = 0.0

	# Staggered topsoil strip (Sol 1..25 -> 0..-0.80 m = 0.21 depth_frac) & permafrost dig (Sol 25..115 -> -0.80..-3.85 m)
	# H4 strips Day 1 (Sol 1..9), H5 (Sol 8..17), H6 (Sol 16..25); permafrost finishes H4 Sol 55, H5 Sol 85, H6 Sol 115!
	var strip_windows := [[1.0, 9.0], [8.0, 17.0], [16.0, 25.0]]
	var dig_windows := [[25.0, 55.0], [50.0, 85.0], [80.0, 115.0]]
	# Staggered Stage 1C dry-topsoil thermal bed windows (Sol 115..165; H4 100%, H5 active at Sol 130!)
	var liner_windows := [[115.0, 128.0], [124.0, 146.0], [142.0, 165.0]]
	# Staggered basement reveal windows (Sol 165..225) & annular backfill windows (Sol 220..295)
	var bsmt_windows := [[165.0, 185.0], [185.0, 205.0], [205.0, 225.0]]
	var backfill_windows := [[220.0, 248.0], [242.0, 272.0], [265.0, 295.0]]
	# Living shell print windows (Sol 295..435; H4 done, H5 active at Sol 360!)
	var living_windows := [[295.0, 342.0], [342.0, 388.0], [388.0, 435.0]]
	# Roof panel hoisting windows (Sol 435..555; H4 done, H5 active at Sol 490!)
	var roof_windows := [[435.0, 475.0], [475.0, 515.0], [515.0, 555.0]]
	# Stage 5 Human crew dust cleanout windows (Sol 555..645; H4 clean, H5 50% active at Sol 600!)
	var cleanout_windows := [[555.0, 585.0], [585.0, 615.0], [615.0, 645.0]]
	# Stage 6 Human crew furniture hand-install windows (Sol 645..720; H4 8/8, H5 ~4-5/8 at Sol 685!)
	var fitout_windows := [[645.0, 670.0], [670.0, 695.0], [695.0, 720.0]]

	var pit_ramp_remaining: Array[float] = [0.0, 0.0, 0.0] # 1.0 full ramp during dig -> 0.0 during final 5 sols (rampless!)
	for i in range(3):
		var sw: Array = strip_windows[i]
		var strip_f: float = clampf((sol - float(sw[0])) / (float(sw[1]) - float(sw[0])), 0.0, 1.0)
		var dw: Array = dig_windows[i]
		var dig_f: float = clampf((sol - float(dw[0])) / (float(dw[1]) - float(dw[0])), 0.0, 1.0)
		# Topsoil overburden = 0.80 m / 3.83 m = 0.21; permafrost dig = remaining 0.79 -> full -3.85 m!
		pit_depth_frac[i] = clampf(strip_f * 0.21 + dig_f * 0.79, 0.0, 1.0)
		# Ramp present during excavation until final 5 sols of each pit's Stage 1B dig, then cut back -> 0.0 (rampless!)
		var dw_end: float = float(dw[1])
		if pit_depth_frac[i] > 0.06 and sol < dw_end - 2.0:
			if sol < dw_end - 5.0:
				pit_ramp_remaining[i] = 1.0
			else:
				pit_ramp_remaining[i] = clampf((dw_end - 2.0 - sol) / 3.0, 0.0, 1.0)
		else:
			pit_ramp_remaining[i] = 0.0
		var lw: Array = liner_windows[i]
		thermal_liner_frac[i] = clampf((sol - float(lw[0])) / (float(lw[1]) - float(lw[0])), 0.0, 1.0)
		var bw: Array = bsmt_windows[i]
		if sol >= float(bw[0]):
			slab_progress[i] = clampf((sol - float(bw[0])) / 12.0, 0.0, 1.0)
			hab_basement_built[i] = true
		var af: Array = backfill_windows[i]
		annular_backfill[i] = clampf((sol - float(af[0])) / (float(af[1]) - float(af[0])), 0.0, 1.0)
		var lv: Array = living_windows[i]
		if sol >= float(lv[0]):
			hab_airlock_placed[i] = true
			var lu: float = clampf((sol - float(lv[0])) / (float(lv[1]) - float(lv[0])), 0.0, 1.0)
			if lu >= 1.0:
				hab_wall_heights[i] = WALL_MAX_H
				hab_wall_courses[i] = int(round(WALL_MAX_H / BEAD_COURSE_M))
				hab_living_built[i] = true
			else:
				var courses: int = int(floor((lu * WALL_MAX_H) / BEAD_COURSE_M))
				hab_wall_courses[i] = courses
				hab_wall_heights[i] = clampf(float(courses) * BEAD_COURSE_M, 0.0, WALL_MAX_H)
		var rw: Array = roof_windows[i]
		if sol >= float(rw[0]):
			var ru: float = clampf((sol - float(rw[0])) / (float(rw[1]) - float(rw[0])), 0.0, 1.0)
			hab_roof_panels[i] = clampi(int(floor(ru * float(ROOF_PANELS_PER_HAB))), 0, ROOF_PANELS_PER_HAB)
			if ru >= 1.0:
				hab_roof_panels[i] = ROOF_PANELS_PER_HAB
				hab_roof_built[i] = true
				hab_sealed[i] = true
		if sol >= SOL_STAGE5_START:
			hab_lights_powered[i] = true
			var cw: Array = cleanout_windows[i]
			hab_dust_cleanout[i] = clampf((sol - float(cw[0])) / (float(cw[1]) - float(cw[0])), 0.0, 1.0)
		if sol >= SOL_STAGE6_START:
			hab_dust_cleanout[i] = 1.0
			var fw: Array = fitout_windows[i]
			var fu: float = clampf((sol - float(fw[0])) / (float(fw[1]) - float(fw[0])), 0.0, 1.0)
			hab_furniture_count[i] = clampi(int(floor(fu * float(FURNITURE_ROOMS_PER_HAB) + 0.0001)), 0, FURNITURE_ROOMS_PER_HAB)
			if sol >= float(fw[1]):
				hab_furniture_count[i] = FURNITURE_ROOMS_PER_HAB

	ew_tunnels_visible = (sol >= SOL_STAGE2_START + 25.0)
	ns_tiein_open = (sol >= SOL_STAGE5_START)

	# Detect Stage 1B final-5-sol ramp removal & crane excavator extraction window on any pit!
	var crane_extract_hab: int = -1
	var crane_extract_phase: String = "NONE" # "SPOIL_SKIP" (last 5..2 sols) | "EXCAVATOR_HOIST" (last 2..0 sols)
	var crane_extract_u: float = 0.0
	for hi in range(3):
		var dw_e: float = float((dig_windows[hi] as Array)[1])
		if sol >= dw_e - 5.0 and sol < dw_e:
			crane_extract_hab = hi
			if sol < dw_e - 2.0:
				crane_extract_phase = "SPOIL_SKIP"
				crane_extract_u = clampf((sol - (dw_e - 5.0)) / 3.0, 0.0, 1.0)
			else:
				crane_extract_phase = "EXCAVATOR_HOIST"
				crane_extract_u = clampf((sol - (dw_e - 2.0)) / 2.0, 0.0, 1.0)
			break

	if sol < SOL_STAGE1A_START:
		stage = 0
		stage_code = "STAGE_0_SURVEY"
		phase = 0
		phase_name = "STAGE 0: SURVEY & BORROW PREP"
		active_hab_idx = 0
		print_status = "SURVEYING BLOCK 2 PAD & QUARRY ENTRY"
	elif sol < SOL_STAGE1B_START:
		stage = 1
		stage_code = "STAGE_1A_TOPSOIL_STRIP"
		phase = 1
		phase_name = "STAGE 1A: TOPSOIL STRIPPING -> STOCKPILE"
		active_hab_idx = 0 if sol < 9.0 else (1 if sol < 17.0 else 2)
		print_status = "STRIPPING %s DRY TOPSOIL (0 -> 0.80 m) TO STOCKPILE" % HAB_NAMES[active_hab_idx]
	elif sol < SOL_STAGE1C_START:
		stage = 1
		stage_code = "STAGE_1B_PERMAFROST_DIG"
		phase = 1
		phase_name = "STAGE 1B: PERMAFROST DIG -> ISRU-ICE-01"
		active_hab_idx = 0 if sol < 55.0 else (1 if sol < 85.0 else 2)
		if crane_extract_hab >= 0:
			active_hab_idx = crane_extract_hab
			if crane_extract_phase == "EXCAVATOR_HOIST":
				print_status = "CON-ROOF-01 HOISTING CON-EXC-01B FROM RAMPLESS %s PIT" % HAB_NAMES[active_hab_idx]
			else:
				print_status = "CON-ROOF-01 CLEARING %s RAMP STUB (1.1 m3 SKIP)" % HAB_NAMES[active_hab_idx]
		else:
			var depth_m: float = pit_depth_frac[active_hab_idx] * PIT_MAX_DEPTH_M
			print_status = "EXCAVATING %s PERMAFROST (%.2f m) -> ISRU-ICE-01 MELTER" % [HAB_NAMES[active_hab_idx], depth_m]
	elif sol < SOL_STAGE2_START:
		stage = 2
		stage_code = "STAGE_1C_DRY_THERMAL_BED"
		phase = 1
		phase_name = "STAGE 1C: RAMPLESS DRY THERMAL BED"
		active_hab_idx = 0 if sol < 128.0 else (1 if sol < 146.0 else 2)
		casting_panels_cured = clampi(int(floor(((sol - SOL_STAGE1C_START) / 50.0) * 6.0)), 0, 6)
		print_status = "COMPACTING %s DRY THERMAL BED FROM STOCKPILE (%d%%)" % [
			HAB_NAMES[active_hab_idx], int(round(thermal_liner_frac[active_hab_idx] * 100.0))
		]
	elif sol < SOL_STAGE3_START:
		stage = 3
		stage_code = "STAGE_2_BASEMENT_AND_BACKFILL"
		phase = 2
		phase_name = "STAGE 2: BASEMENTS, BORED TUNNELS & CRANE FITOUT"
		if sol < SOL_STAGE2_BACKFILL_START:
			active_hab_idx = 0 if sol < 185.0 else (1 if sol < 205.0 else 2)
			print_status = "CRANE LOWERING %s BORER/FRAMES + PRINTING BASEMENT" % HAB_NAMES[active_hab_idx]
		else:
			active_hab_idx = 0 if sol < 246.0 else (1 if sol < 271.0 else 2)
			print_status = "CRANE LOWERING %s MEP/STAIRS + 1.60m COLLAR (%d%%)" % [
				HAB_NAMES[active_hab_idx], int(round(annular_backfill[active_hab_idx] * 100.0))
			]
		binder_used_frac = clampf((sol - SOL_STAGE2_START) / 270.0, 0.0, 0.48)
		casting_panels_cured = clampi(6 + int(floor(((sol - SOL_STAGE2_START) / 130.0) * 14.0)), 0, 20)
	elif sol < SOL_STAGE4_START:
		stage = 4
		stage_code = "STAGE_3_LIVING_SHELL_PRINT"
		phase = 2
		phase_name = "STAGE 3: LIVING SHELL & CRANE SOUTH AIRLOCKS"
		active_hab_idx = 0 if sol < 342.0 else (1 if sol < 388.0 else 2)
		binder_used_frac = clampf(0.48 + ((sol - SOL_STAGE3_START) / 140.0) * 0.52, 0.48, 1.0)
		casting_panels_cured = clampi(20 + int(floor(((sol - SOL_STAGE3_START) / 140.0) * 16.0)), 0, 36)
		print_status = "PRINTING %s COURSE %d (%.2f m) + SOUTH AIRLOCK" % [
			HAB_NAMES[active_hab_idx], hab_wall_courses[active_hab_idx], hab_wall_heights[active_hab_idx]
		]
	elif sol < SOL_STAGE5_START:
		stage = 5
		stage_code = "STAGE_4_ROOF_HOISTING"
		phase = 3
		phase_name = "STAGE 4: 1:1 CURVED VAULTED ROOF HOISTING"
		active_hab_idx = 0 if sol < 475.0 else (1 if sol < 515.0 else 2)
		binder_used_frac = 1.0
		casting_panels_cured = 36
		print_status = "LSMS CRANE HOISTING %s ROOF PANEL %d/12" % [
			HAB_NAMES[active_hab_idx], mini(hab_roof_panels[active_hab_idx] + 1, ROOF_PANELS_PER_HAB)
		]
	elif sol < SOL_STAGE6_START:
		stage = 6
		stage_code = "STAGE_5_CREW_DUST_CLEANOUT"
		phase = 4
		phase_name = "STAGE 5: CREW DUST CLEANOUT (NO ROBOTS)"
		active_hab_idx = 0 if sol < 585.0 else (1 if sol < 615.0 else 2)
		binder_used_frac = 1.0
		casting_panels_cured = 36
		print_status = "HUMAN CREW SWEEPING %s PRINTING DUST (%d%%)" % [
			HAB_NAMES[active_hab_idx], int(round(hab_dust_cleanout[active_hab_idx] * 100.0))
		]
	elif sol < SOL_COMPLETE:
		stage = 7
		stage_code = "STAGE_6_CREW_FURNITURE_FITOUT"
		phase = 4
		phase_name = "STAGE 6: CREW HAND FURNITURE FITOUT"
		active_hab_idx = 0 if sol < 670.0 else (1 if sol < 695.0 else 2)
		binder_used_frac = 1.0
		casting_panels_cured = 36
		print_status = "HUMAN CREW FITTING %s ROOMS (%d/8 INSTALLED)" % [
			HAB_NAMES[active_hab_idx], hab_furniture_count[active_hab_idx]
		]
	else:
		stage = 8
		stage_code = "STAGE_7_COMPLETE"
		phase = 4
		phase_name = "COMPLETE: BLOCK 2 (H4-H6) COMMISSIONED"
		active_hab_idx = 2
		binder_used_frac = 1.0
		casting_panels_cured = 36
		print_status = "H4-H6 SPOTLESS CARBON-COPY READY (8/8 ROOMS)"

	var binder_rem: float = maxf(400.0, BINDER_TOTAL_KG - binder_used_frac * (BINDER_TOTAL_KG - 400.0))
	var sols_to_ship5: float = maxf(0.0, SHIP5_ARRIVAL_SOL - sol)
	var quarry_progress: float = clampf(0.08 + ((sol - 1.0) / 480.0) * 0.92, 0.08, 1.0)
	var stockpile_fill: float = 0.08
	if sol < SOL_STAGE1A_START:
		stockpile_fill = 0.08
	elif sol < SOL_STAGE1B_START:
		stockpile_fill = lerpf(0.08, 1.0, clampf((sol - SOL_STAGE1A_START) / (SOL_STAGE1B_START - SOL_STAGE1A_START), 0.0, 1.0))
	elif sol < SOL_STAGE1C_START:
		stockpile_fill = 1.0
	elif sol < SOL_STAGE2_START:
		stockpile_fill = lerpf(1.0, 0.28, (sol - SOL_STAGE1C_START) / (SOL_STAGE2_START - SOL_STAGE1C_START))
	else:
		stockpile_fill = lerpf(0.28, 0.72, clampf((sol - SOL_STAGE2_START) / 360.0, 0.0, 1.0))
	var cold_buffer_fill: float = 0.0
	if sol >= SOL_STAGE1B_START and sol < SOL_STAGE1C_START:
		cold_buffer_fill = clampf((sol - SOL_STAGE1B_START) / 70.0, 0.0, 1.0)
	elif sol >= SOL_STAGE1C_START and sol < 200.0:
		cold_buffer_fill = clampf(1.0 - (sol - SOL_STAGE1C_START) / 85.0, 0.0, 1.0)
	elif sol >= 200.0:
		cold_buffer_fill = 0.22
	var tailings_fill: float = clampf((sol - 28.0) / 460.0, 0.04, 1.0) if sol >= 28.0 else 0.04

	return {
		"sol": sol,
		"stage": stage,
		"stage_code": stage_code,
		"phase": phase,
		"phase_name": phase_name,
		"active_hab_idx": active_hab_idx,
		"active_hab_name": HAB_NAMES[active_hab_idx],
		"pit_depth_frac": pit_depth_frac,
		"pit_ramp_remaining": pit_ramp_remaining,
		"crane_extract_hab": crane_extract_hab,
		"crane_extract_phase": crane_extract_phase,
		"crane_extract_u": crane_extract_u,
		"thermal_liner_frac": thermal_liner_frac,
		"annular_backfill": annular_backfill,
		"slab_progress": slab_progress,
		"hab_basement_built": hab_basement_built,
		"hab_wall_heights": hab_wall_heights,
		"hab_wall_courses": hab_wall_courses,
		"hab_airlock_placed": hab_airlock_placed,
		"hab_living_built": hab_living_built,
		"hab_roof_panels": hab_roof_panels,
		"hab_roof_built": hab_roof_built,
		"hab_sealed": hab_sealed,
		"hab_lights_powered": hab_lights_powered,
		"hab_dust_cleanout": hab_dust_cleanout,
		"hab_furniture_count": hab_furniture_count,
		"ew_tunnels_visible": ew_tunnels_visible,
		"ns_tiein_open": ns_tiein_open,
		"casting_panels_cured": casting_panels_cured,
		"binder_remaining_kg": binder_rem,
		"sols_to_ship5": sols_to_ship5,
		"quarry_progress": quarry_progress,
		"stockpile_fill": stockpile_fill,
		"cold_buffer_fill": cold_buffer_fill,
		"tailings_fill": tailings_fill,
		"print_status": print_status,
	}


# ---------------------------------------------------------------------------
# VISUAL & COLLISION UPDATE ENGINE (O(1) AT ANY TIME SCALE OR SOL SCRUB)
# ---------------------------------------------------------------------------

func _apply_visuals(sol: float) -> void:
	_last_applied_sol = sol
	var st: Dictionary = compute_state(sol)
	var shift_info: Dictionary = _get_solar_shift_info()
	var is_work_shift: bool = bool(shift_info["is_work_shift"])
	var is_night_lights: bool = bool(shift_info["is_night_lights"])
	var shift_blend: float = float(shift_info.get("shift_blend", 1.0 if is_work_shift else 0.0))
	var shift_phase: String = str(shift_info.get("shift_phase", "ACTIVE" if is_work_shift else "NIGHT_CHARGING"))
	_last_shift_sig = "%s|%s|%.4f" % [str(shift_info["shift_name"]), str(is_night_lights), shift_blend]
	st["solar_shift"] = str(shift_info["shift_name"])
	st["shift_phase"] = shift_phase
	st["shift_blend"] = shift_blend
	st["lmst_hour"] = float(shift_info["lmst_hour"])
	st["night_work_lights_on"] = is_night_lights
	last_state = st

	_ensure_curved_roof_assets()
	_sync_graded_pad_material_on_caps_and_collars()

	var stage: int = int(st["stage"])
	var stage_code: String = str(st["stage_code"])
	var phase: int = int(st["phase"])
	var active_idx: int = int(st["active_hab_idx"])
	var pit_depths: Array = st["pit_depth_frac"]
	var pit_ramps: Array = st["pit_ramp_remaining"]
	var liners: Array = st["thermal_liner_frac"]
	var backfills: Array = st["annular_backfill"]
	var wall_heights: Array = st["hab_wall_heights"]
	var airlocks: Array = st["hab_airlock_placed"]
	var bsmt_built: Array = st["hab_basement_built"]
	var liv_built: Array = st["hab_living_built"]
	var roof_panels: Array = st["hab_roof_panels"]
	var roof_built: Array = st["hab_roof_built"]
	var sealed: Array = st["hab_sealed"]
	var lights_on: Array = st["hab_lights_powered"]
	var dust_clean: Array = st["hab_dust_cleanout"]
	var furn_counts: Array = st["hab_furniture_count"]
	var ew_tunnels: bool = bool(st["ew_tunnels_visible"])
	var ns_tiein: bool = bool(st["ns_tiein_open"])
	var cured_count: int = int(st["casting_panels_cured"])
	var quarry_prog: float = float(st["quarry_progress"])
	var stockpile_fill: float = float(st["stockpile_fill"])
	var cold_buffer_fill: float = float(st["cold_buffer_fill"])
	var tailings_fill: float = float(st["tailings_fill"])

	# 1. Sync static stowed yard equipment & SiteBuilder real walkable Block 2 habs/tunnels (with 1:1 curved roof panel counts!)
	_sync_static_fleet_visibility(sol, stage, is_work_shift)
	_sync_site_builder_block2(bsmt_built, liv_built, roof_panels, roof_built, lights_on, furn_counts, ew_tunnels, ns_tiein)

	# 2. Survey stakes visible during Stage 0 & early Stage 1A excavation
	if _survey_root != null:
		_survey_root.visible = (stage == 0 or stage_code == "STAGE_1A_TOPSOIL_STRIP")

	# 3. Smooth Organic Dual-Bench West Quarry SDF + Matte Feathered Haul Tracks + Civil/ISRU Yard Mounds!
	if _quarry_bench_mat != null:
		_quarry_bench_mat.set_shader_parameter("quarry_progress", quarry_prog)
		_quarry_bench_mat.set_shader_parameter("lower_bench_active", clampf((sol - 180.0) / 60.0, 0.0, 1.0))
	if _quarry_road_mat != null:
		var rut_alpha: float = lerpf(0.32, 0.92, clampf((quarry_prog - 0.08) / 0.65, 0.0, 1.0))
		_quarry_road_mat.set_shader_parameter("rut_opacity", rut_alpha)
	if _quarry_windrow != null:
		var wr_s: float = lerpf(0.38, 1.08, clampf(quarry_prog / 0.50, 0.0, 1.0))
		if stage >= 4:
			wr_s = maxf(0.54, wr_s - clampf((sol - SOL_STAGE3_START) / 260.0, 0.0, 0.40))
		_quarry_windrow.scale = Vector3(1.0, wr_s, 1.0)

	# Dynamic Topsoil Stockpile (-49, +59), ISRU-ICE-01 Cold Buffer (-98, +21.5), Tailings (-84, +31.5) & Steam!
	if _stockpile_mound != null:
		_stockpile_mound.scale = Vector3(1.0, maxf(0.08, stockpile_fill), 1.0)
	if _isru_cold_buffer_mound != null:
		_isru_cold_buffer_mound.visible = (cold_buffer_fill > 0.02)
		if _isru_cold_buffer_mound.visible:
			_isru_cold_buffer_mound.scale = Vector3(1.0, maxf(0.12, cold_buffer_fill), 1.0)
	if _isru_tailings_mound != null:
		_isru_tailings_mound.scale = Vector3(1.0, maxf(0.08, tailings_fill), 1.0)
	var isru_melting: bool = (sol >= SOL_STAGE1B_START and sol < SOL_COMPLETE)
	if _isru_steam_particles != null:
		_isru_steam_particles.emitting = isru_melting
	if _isru_status_beacon != null:
		_isru_status_beacon.material_override = _mats["beacon_green"] if isru_melting else _mats["beacon_amber"]

	# Stage 2/3 Hardware Staging Pad (-86, +45.5): visibly depletes onto H4/H5/H6 as CON-ROOF-01 lowers hardware!
	for hw_rec in _hw_staging_items:
		var hw_node: Node3D = hw_rec["node"] as Node3D
		var deplete_sol: float = float(hw_rec["deplete_sol"])
		hw_node.visible = (sol < deplete_sol)

	# 4. ZERO surface tunnel trenches above Tunnel_H4_H5, Tunnel_H5_H6, or Tunnel_NS_45 (bored underground!)

	# 5. Per-hab 6-stage geometry, pit collision, annular collar collision, dust drifts, crates & South airlock staging pallet
	for i in range(3):
		var hd: Dictionary = _hab_nodes[i]
		var d_frac: float = float(pit_depths[i])
		var r_rem: float = float(pit_ramps[i])
		var l_frac: float = float(liners[i])
		var bf_frac: float = float(backfills[i])
		var has_bsmt: bool = bool(bsmt_built[i])
		var has_liv: bool = bool(liv_built[i])
		var wall_h: float = float(wall_heights[i])
		var airlock_on: bool = bool(airlocks[i])
		var is_sealed: bool = bool(sealed[i])
		var d_clean: float = float(dust_clean[i])
		var f_cnt: int = int(furn_counts[i])

		var is_active_strip: bool = (stage_code == "STAGE_1A_TOPSOIL_STRIP" and i == active_idx)
		_update_hab_pit_and_collar(hd, d_frac, r_rem, l_frac, bf_frac, has_bsmt, is_active_strip)

		# Proxy South-facing airlock & door bucks + growing ribbed lavacrete walls ONLY while printing Stage 3!
		# Hidden the instant SiteBuilder's real LivingShell reveals -> ZERO Z-fighting!
		var show_proxy_living: bool = (airlock_on and not has_liv)
		var fixtures_node: Node3D = hd["fixtures"] as Node3D
		fixtures_node.visible = show_proxy_living

		var walls_node: Node3D = hd["walls"] as Node3D
		walls_node.visible = (show_proxy_living and wall_h >= BEAD_COURSE_M)
		if walls_node.visible:
			walls_node.scale = Vector3(1.0, wall_h / WALL_MAX_H, 1.0)

		var wall_col: CollisionShape3D = hd["wall_collider"] as CollisionShape3D
		if wall_col != null:
			wall_col.disabled = not (show_proxy_living and wall_h >= 0.50)

		# Pressure-test markers & green standby beacon (1:1 curved roof panels handled directly by SiteBuilder!)
		var seal_node: Node3D = hd["seal_markers"] as Node3D
		seal_node.visible = (stage == 5 and is_sealed)

		var beacon_node: Node3D = hd["standby_beacon"] as Node3D
		beacon_node.visible = (stage >= 6)

		# Stage 5: Realistic speckled radial-feathered printing dust drifts shrinking 1 -> 0 as human crew cleans!
		var dust_root: Node3D = hd["dust_root"] as Node3D
		var dust_clusters: Array = hd["dust_clusters"]
		var show_dust_any: bool = (stage == 6 and d_clean < 0.999)
		dust_root.visible = show_dust_any
		if show_dust_any:
			var cleaned_rooms_f: float = d_clean * float(dust_clusters.size())
			for di in range(dust_clusters.size()):
				var dnode: Node3D = dust_clusters[di] as Node3D
				var rem: float = clampf(1.0 - (cleaned_rooms_f - float(di)), 0.0, 1.0)
				dnode.visible = (rem > 0.02)
				if dnode.visible:
					dnode.scale = Vector3(lerpf(0.28, 1.0, rem), lerpf(0.20, 1.0, rem), lerpf(0.28, 1.0, rem))

		# Stage 6: Staged flat-pack furniture crates & hand-truck disappearing as rooms 1..8 are hand-installed!
		var crates_root: Node3D = hd["crates_root"] as Node3D
		var crate_stacks: Array = hd["crate_stacks"]
		var show_crates: bool = (stage == 7 and f_cnt < FURNITURE_ROOMS_PER_HAB)
		crates_root.visible = show_crates
		if show_crates:
			for ci in range(crate_stacks.size()):
				(crate_stacks[ci] as Node3D).visible = (ci >= f_cnt)

		# Exterior South-Airlock Unloading Pallet & Hand-Cart (visible on active hab during Stage 5 cleanout & Stage 6 fitout!)
		var ext_pallet: Node3D = hd["ext_pallet"] as Node3D
		var show_ext_pallet: bool = ((stage == 6 or stage == 7) and i == active_idx)
		ext_pallet.visible = show_ext_pallet
		if show_ext_pallet:
			(hd["ext_pallet_dust_bags"] as Node3D).visible = (stage == 6)
			(hd["ext_pallet_boxes"] as Node3D).visible = (stage == 7)

	# 6. North-curb HVDC + Glycol utilidor conduits (Stage 5+)
	if _conduits_root != null:
		_conduits_root.visible = (stage >= 6)

	# 7. Casting jig curing curved CHAPEA roof panels (-52, +30)
	if _casting_jig_root != null:
		_casting_jig_root.visible = (stage >= 2)
		var installed_total: int = int(roof_panels[0]) + int(roof_panels[1]) + int(roof_panels[2])
		var on_jig_count: int = clampi(cured_count - installed_total, 0, _casting_panels.size())
		if stage >= 6:
			on_jig_count = 0
		for j in range(_casting_panels.size()):
			_casting_panels[j].visible = (j < on_jig_count)

	# 8. Exterior autonomous heavy machinery (solar daytime work 07:00-17:15 LMST, smooth 15-min undock/dock ramps,
	#    night charging rail park 17:30-06:45; STRICTLY parked in West Yard standby for Stage 5+ / sol >= 555!)
	_update_machinery(sol, stage, phase, active_idx, pit_depths, liners, backfills, wall_heights, roof_panels, is_work_shift, shift_blend, shift_phase)

	# 9. Portable Solar/LED Construction Work-Light Tripods + West Yard Charging Rail LEDs
	_update_work_lights_and_charging_rail(sol, stage, active_idx, is_work_shift, is_night_lights)

	# 10. Stage 5 & Stage 6 Human Construction Crew working INSIDE & at South Airlock of H4/H5/H6 (ZERO robots inside!)
	_update_interior_human_crew(sol, stage, active_idx, dust_clean, furn_counts)


func _update_hab_pit_and_collar(hd: Dictionary, d_frac: float, ramp_rem: float, l_frac: float, bf_frac: float, has_bsmt: bool, is_active_strip: bool = false) -> void:
	## Updates walkable surface cap, Day-1 shallow topsoil-furrow scrape decal, descending permafrost pit floor
	## + battered walls + removable 14.5 m haul ramp, matte dry-topsoil thermal bed/wall liner, and 1.60 m collar!
	var cap_node: Node3D = hd["surface_cap"] as Node3D
	var cap_col: CollisionShape3D = hd["surface_cap_col"] as CollisionShape3D
	var scrape_decal: MeshInstance3D = hd.get("scrape_decal") as MeshInstance3D
	var scrape_mat: ShaderMaterial = hd.get("scrape_mat") as ShaderMaterial
	var pit_node: Node3D = hd["pit"] as Node3D
	var pit_floor: Node3D = hd["pit_floor"] as Node3D
	var pit_floor_col: CollisionShape3D = hd["pit_floor_col"] as CollisionShape3D
	var permafrost_mi: MeshInstance3D = hd["permafrost_floor"] as MeshInstance3D
	var pit_walls: Node3D = hd["pit_walls"] as Node3D
	var pit_ramp: Node3D = hd["pit_ramp"] as Node3D
	var pit_ramp_col: CollisionShape3D = hd["pit_ramp_col"] as CollisionShape3D
	var spoil_rim: Node3D = hd["spoil_rim"] as Node3D
	var liner_root: Node3D = hd["dry_liner"] as Node3D
	var liner_bed: Node3D = hd["dry_liner_bed"] as Node3D
	var liner_walls: Node3D = hd["dry_liner_walls"] as Node3D
	var collar_root: Node3D = hd["annular_collar"] as Node3D
	var collar_strips: Array = hd["collar_strips"]
	var collar_cols: Array = hd["collar_cols"]

	# Stage 0 (pre-dig): flush surface cap seamlessly covers the exact 25.50 x 14.10 m MarsLandscapeBuilder cutout!
	var is_undug: bool = (d_frac < 0.015)
	cap_node.visible = is_undug
	if cap_col != null:
		cap_col.disabled = not is_undug

	# Pit excavated geometry visible once digging starts until annular collar completely seals grade
	var fully_sealed_collar: bool = (has_bsmt and bf_frac >= 0.995)
	pit_node.visible = (not is_undug and not fully_sealed_collar)

	var dig_depth_m: float = d_frac * PIT_MAX_DEPTH_M # 0 .. 3.83 m
	var raw_floor_y: float = -dig_depth_m
	# Stage 1C dry-topsoil thermal bed raises the pit floor from -3.83 m up to -2.80 m (world -2.82 m)
	var bed_top_y: float = lerpf(-PIT_MAX_DEPTH_M, THERMAL_BED_LOCAL_Y, l_frac)
	var active_floor_y: float = raw_floor_y if l_frac <= 0.001 else bed_top_y

	# Progressive shallow Stage 1A topsoil-furrow scrape decal (0 < depth <= 0.22 m or active Day-1 strip!):
	# Lets the player immediately see fresh matte dark-ochre RASSOR drum furrows on H4 at Sol 1 09:00 with ZERO black hole!
	if scrape_decal != null:
		var show_scrape: bool = (not has_bsmt and l_frac <= 0.001 and ((dig_depth_m > 0.001 and dig_depth_m <= 0.22) or (is_active_strip and dig_depth_m <= 0.22)))
		scrape_decal.visible = show_scrape
		if show_scrape:
			scrape_decal.position.y = 0.015 if is_undug else (active_floor_y + 0.015)
			if scrape_mat != null:
				var strip_prog: float = clampf(dig_depth_m / 0.22, 0.22 if is_active_strip else 0.0, 1.0)
				scrape_mat.set_shader_parameter("scrape_progress", strip_prog)

	pit_floor.position.y = active_floor_y
	if pit_floor.get_child_count() > 0 and pit_floor.get_child(0) is MeshInstance3D:
		(pit_floor.get_child(0) as MeshInstance3D).visible = (l_frac < 0.01)
	permafrost_mi.visible = (d_frac > 0.24 and l_frac < 0.02)

	# Inner pit floor collider active while pit is open and BEFORE SiteBuilder's real basement slab takes over!
	if pit_floor_col != null:
		pit_floor_col.disabled = (is_undug or has_bsmt)

	# Battered pit walls scale down cleanly from grade (y = -0.004) to current pit depth
	pit_walls.visible = (not is_undug and not fully_sealed_collar)
	pit_walls.scale = Vector3(1.0, maxf(0.04, dig_depth_m / PIT_MAX_DEPTH_M), 1.0)

	# Removable 14.5 m (14.8 deg) SW excavator haul ramp: shrinks cleanly as CON-EXC-01B cuts it back,
	# then vanishes 100% (rampless pit!) before CON-ROOF-01 hoists CON-EXC-01B out & throughout Stage 1C!
	var show_ramp: bool = (not is_undug and not has_bsmt and dig_depth_m > 0.20 and ramp_rem > 0.04 and l_frac <= 0.001)
	pit_ramp.visible = show_ramp
	if show_ramp:
		var ramp_drop: float = maxf(0.20, -active_floor_y) * ramp_rem
		var ramp_run: float = 14.0 * ramp_rem
		var ramp_len: float = sqrt(ramp_run * ramp_run + ramp_drop * ramp_drop)
		var slope_rad: float = atan2(ramp_drop, maxf(0.5, ramp_run))
		pit_ramp.position = Vector3(-B2_PIT_HALF_X + ramp_run * 0.5, -ramp_drop * 0.5, B2_PIT_Z0 - BLOCK2_CENTER_Z + 1.95)
		pit_ramp.rotation = Vector3(0.0, 0.0, -slope_rad)
		pit_ramp.scale = Vector3(maxf(0.12, ramp_len / 14.52), 1.0, 1.0)
	if pit_ramp_col != null:
		pit_ramp_col.disabled = not show_ramp

	# Subtle perimeter safety windrow along North/West pit rims during open-pit stages
	spoil_rim.visible = (d_frac > 0.12 and bf_frac < 0.88)
	if spoil_rim.visible:
		var rim_s: float = clampf(d_frac * 0.65, 0.12, 0.65) * (1.0 - bf_frac * 0.85)
		spoil_rim.scale = Vector3(1.0, maxf(0.08, rim_s), 1.0)

	# Stage 1C Matte Dry-Topsoil Thermal Bed & Wall Liner rising UP from pit floor (-2.80 m -> -0.06 m)!
	liner_root.visible = (l_frac > 0.01 and not fully_sealed_collar)
	if liner_root.visible:
		var bed_thick: float = maxf(0.08, l_frac * (PIT_MAX_DEPTH_M + THERMAL_BED_LOCAL_Y)) # 0 -> 1.03 m
		liner_bed.visible = not has_bsmt
		liner_bed.scale = Vector3(1.0, bed_thick / 1.03, 1.0)
		liner_bed.position.y = -PIT_MAX_DEPTH_M + bed_thick * 0.5 + 0.02
		liner_walls.visible = (l_frac > 0.20)
		liner_walls.position.y = THERMAL_BED_LOCAL_Y
		liner_walls.scale = Vector3(1.0, clampf((l_frac - 0.20) / 0.80, 0.05, 1.0), 1.0)

	# Stage 2+ Exact-Cutout 1.60 m Annular Thermal Backfill Collar (0.000 m^2 overlap with GradedOutpostPad!)
	var show_collar: bool = (has_bsmt and bf_frac > 0.005)
	collar_root.visible = show_collar
	var collar_top_y: float = lerpf(THERMAL_BED_LOCAL_Y, 0.0, bf_frac)
	var collar_h: float = maxf(0.12, collar_top_y - THERMAL_BED_LOCAL_Y)
	for si in range(collar_strips.size()):
		var smi: Node3D = collar_strips[si] as Node3D
		smi.scale = Vector3(1.0, collar_h / 2.80, 1.0)
		smi.position.y = THERMAL_BED_LOCAL_Y + collar_h * 0.5
	for ci in range(collar_cols.size()):
		var ccol: CollisionShape3D = collar_cols[ci] as CollisionShape3D
		if ccol != null:
			ccol.disabled = not has_bsmt
			if has_bsmt:
				ccol.position.y = collar_top_y - 0.25


func _resolve_graded_pad_material() -> Material:
	if _graded_pad_mat != null:
		return _graded_pad_mat
	var root_search: Node = null
	if is_inside_tree():
		root_search = get_tree().current_scene
	if root_search == null:
		var p: Node = self
		while p.get_parent() != null:
			p = p.get_parent()
		root_search = p
	if root_search != null:
		var pad_mi: MeshInstance3D = root_search.find_child("PadSlabBatched", true, false) as MeshInstance3D
		if pad_mi != null and pad_mi.material_override != null:
			_graded_pad_mat = pad_mi.material_override
			return _graded_pad_mat
	return null


func _sync_graded_pad_material_on_caps_and_collars() -> void:
	## Reuses GradedOutpostPad's EXACT matte mars_regolith.gdshader on PitSurfaceCap & AnnularThermalBackfillCollar
	## (100% seamless ground match, ZERO cracked mud, 0.0 MB extra VRAM!).
	if _pad_mat_synced:
		return
	var pad_mat: Material = _resolve_graded_pad_material()
	if pad_mat == null:
		return
	_pad_mat_synced = true
	for hd in _hab_nodes:
		var cap_mi: MeshInstance3D = hd.get("surface_cap_mi") as MeshInstance3D
		if cap_mi != null:
			cap_mi.material_override = pad_mat
		var strips: Array = hd.get("collar_strips", [])
		for smi in strips:
			if smi is MeshInstance3D:
				(smi as MeshInstance3D).material_override = pad_mat


func _sync_static_fleet_visibility(sol: float, stage: int, _is_work_shift: bool = true) -> void:
	if _infra_root == null or not is_instance_valid(_infra_root):
		return
	# Strictly 2 CON-EXC-01 units on Mars at all times!
	# While exterior construction is active (stage < 6, sol < 555), dynamic Unit A either works on Block 2
	# (daytime) or docks at West Yard Charging Rail (nighttime) -> hide static H1 yard unit.
	# At Stage 5+ (sol >= 555), Unit A returns cleanly to H1 West Yard!
	var static_exc: Node3D = _infra_root.get_node_or_null("Autonomous_Regolith_Excavator") as Node3D
	if static_exc != null:
		static_exc.visible = (sol >= WAVE2_STANDBY_SOL)
	# Stowed yard gantry hides whenever CON-PRT-01 is actively deployed on Block 2 (late Stage 1B, Stage 2, Stage 3)
	var gantry_deployed: bool = (stage == 3 or stage == 4 or (stage == 2 and sol >= 120.0))
	var static_gantry: Node3D = _infra_root.get_node_or_null("Stowed_Lavacrete_3D_Gantry") as Node3D
	if static_gantry != null:
		static_gantry.visible = not gantry_deployed


func _resolve_site_builder() -> Node:
	if _site_builder != null and is_instance_valid(_site_builder):
		return _site_builder
	var p: Node = get_parent()
	while p != null:
		if p.has_method("apply_block2_hab_state") or p.has_method("build_block2_east_tjunction"):
			_site_builder = p
			return _site_builder
		p = p.get_parent()
	return null


func _ensure_curved_roof_assets() -> void:
	if _curved_roof_meshes.size() == ROOF_PANELS_PER_HAB and _curved_roof_mat != null:
		return
	var sb: Node = _resolve_site_builder()
	if sb == null or not sb.has_method("build_curved_roof_panel_mesh"):
		return
	if sb.has_method("get_roof_print_material"):
		_curved_roof_mat = sb.call("get_roof_print_material") as Material
	_curved_roof_meshes.clear()
	for pi in range(ROOF_PANELS_PER_HAB):
		var m: ArrayMesh = sb.call("build_curved_roof_panel_mesh", pi) as ArrayMesh
		_curved_roof_meshes.append(m)
	# Apply 1:1 curved CHAPEA vaulted meshes to West Casting Apron curing racks & Crane staging/payload immediately!
	var mat_use: Material = _curved_roof_mat if _curved_roof_mat != null else _mats["lavacrete_precast"]
	for ci in range(_casting_panels.size()):
		var cp: Node3D = _casting_panels[ci]
		var cmi: MeshInstance3D = cp.get_node_or_null("CurvedPanelMesh") as MeshInstance3D
		if cmi != null and not _curved_roof_meshes.is_empty():
			var pidx: int = clampi((ci * 2) % ROOF_PANELS_PER_HAB, 0, _curved_roof_meshes.size() - 1)
			cmi.mesh = _curved_roof_meshes[pidx]
			cmi.material_override = mat_use
	_crane_last_panel_idx = -1
	_apply_crane_curved_panel_mesh(0)


func _apply_crane_curved_panel_mesh(panel_idx: int) -> void:
	var pidx: int = clampi(panel_idx, 0, ROOF_PANELS_PER_HAB - 1)
	if _curved_roof_meshes.size() != ROOF_PANELS_PER_HAB:
		return
	if _crane_last_panel_idx == pidx:
		return
	_crane_last_panel_idx = pidx
	var m: ArrayMesh = _curved_roof_meshes[pidx]
	var mat_use: Material = _curved_roof_mat if _curved_roof_mat != null else _mats["lavacrete_precast"]
	var aabb: AABB = m.get_aabb()
	if _crane_payload_mi != null:
		_crane_payload_mi.mesh = m
		_crane_payload_mi.material_override = mat_use
		# Hang arch peak directly beneath PayloadAttach_Socket (y_min=0 -> peak at y=aabb.size.y!)
		_crane_payload_mi.position = Vector3(0.0, -(aabb.size.y + 0.08), 0.0)
	if _crane_staging_mi != null:
		_crane_staging_mi.mesh = m
		_crane_staging_mi.material_override = mat_use
		_crane_staging_mi.position = Vector3(0.0, 0.22, 0.0)


func _sync_site_builder_block2(
	bsmt_built: Array,
	liv_built: Array,
	roof_panels: Array,
	roof_built: Array,
	lights_on: Array,
	furn_counts: Array,
	ew_tunnels: bool,
	ns_tiein: bool
) -> void:
	var sb: Node = _resolve_site_builder()
	if sb == null:
		return
	if sb.has_method("apply_block2_hab_state"):
		for i in range(3):
			var r_cnt: int = int(roof_panels[i])
			var show_roof: bool = (r_cnt > 0 or bool(roof_built[i]))
			var sig: String = "%s|%s|%d|%s|%d" % [
				str(bool(bsmt_built[i])), str(bool(liv_built[i])),
				r_cnt, str(bool(lights_on[i])), int(furn_counts[i])
			]
			if _sb_hab_cache[i] != sig:
				_sb_hab_cache[i] = sig
				sb.call(
					"apply_block2_hab_state",
					i,
					bool(bsmt_built[i]),
					bool(liv_built[i]),
					show_roof,
					bool(lights_on[i]),
					int(furn_counts[i]),
					r_cnt
				)
	if sb.has_method("set_block2_tunnels_open"):
		var t_sig: String = "%s|%s" % [str(ew_tunnels), str(ns_tiein)]
		if _sb_tunnel_cache != t_sig:
			_sb_tunnel_cache = t_sig
			sb.call("set_block2_tunnels_open", ew_tunnels, ns_tiein)


# ---------------------------------------------------------------------------
# SMOOTH DETERMINISTIC PATH & KINEMATIC HELPERS
# ---------------------------------------------------------------------------

static func _smoothstep01(u: float) -> float:
	var c: float = clampf(u, 0.0, 1.0)
	return c * c * (3.0 - 2.0 * c)


static func _lerp_angle_shortest(a: float, b: float, t: float) -> float:
	var diff: float = fposmod(b - a + PI, TAU) - PI
	return a + diff * clampf(t, 0.0, 1.0)


static func _sample_path_tangent_yaw(
	sampled: Array[Vector2],
	cum: PackedFloat32Array,
	total_len: float,
	d_query: float,
	is_closed: bool
) -> float:
	var n_segs: int = sampled.size() - 1
	if n_segs <= 0 or total_len < 1e-4:
		return 0.0
	var d: float = fposmod(d_query, total_len) if is_closed else clampf(d_query, 0.0, total_len)
	var lo: int = 0
	var hi: int = n_segs - 1
	while lo < hi:
		var mid: int = (lo + hi) >> 1
		if d <= cum[mid + 1]:
			hi = mid
		else:
			lo = mid + 1
	var dv: Vector2 = sampled[lo + 1] - sampled[lo]
	if dv.length_squared() <= 1e-10:
		# Fallback scan to nearest non-degenerate segment
		for k in range(1, n_segs):
			var fwd_i: int = (lo + k) % n_segs if is_closed else mini(n_segs - 1, lo + k)
			dv = sampled[fwd_i + 1] - sampled[fwd_i]
			if dv.length_squared() > 1e-10:
				break
	return atan2(dv.x, dv.y) if dv.length_squared() > 1e-10 else 0.0


static func _eval_smooth_path(pts: Array[Vector2], corner_r: float, t_norm: float) -> Dictionary:
	if pts.is_empty():
		return {"pos": Vector2.ZERO, "dir": Vector2(0.0, 1.0), "yaw": 0.0, "dist_m": 0.0, "total_len": 0.0, "steer_rad": 0.0}
	if pts.size() == 1:
		return {"pos": pts[0], "dir": Vector2(0.0, 1.0), "yaw": 0.0, "dist_m": 0.0, "total_len": 0.0, "steer_rad": 0.0}

	var n_pts: int = pts.size()
	var is_closed: bool = (n_pts >= 4 and pts[0].distance_to(pts[n_pts - 1]) < 0.05)
	var sampled: Array[Vector2] = []
	const ARC_SUBS: int = 6

	if is_closed:
		# Fillet ALL unique loop vertices (0 .. n_uniq - 1) so closed laps have zero wrap kink at t=0/1!
		var n_uniq: int = n_pts - 1
		var loop_start: Vector2 = pts[0]
		for i in range(n_uniq):
			var p_prev: Vector2 = pts[(i - 1 + n_uniq) % n_uniq]
			var p_cur: Vector2 = pts[i]
			var p_next: Vector2 = pts[(i + 1) % n_uniq]
			var v_in: Vector2 = p_cur - p_prev
			var v_out: Vector2 = p_next - p_cur
			var l_in: float = v_in.length()
			var l_out: float = v_out.length()
			if l_in < 0.01 or l_out < 0.01:
				if i == 0:
					loop_start = p_cur
				sampled.append(p_cur)
				continue
			var d: float = minf(corner_r, minf(l_in * 0.42, l_out * 0.42))
			var u_in: Vector2 = v_in / l_in
			var u_out: Vector2 = v_out / l_out
			var p_a: Vector2 = p_cur - u_in * d
			var p_b: Vector2 = p_cur + u_out * d
			if i == 0:
				loop_start = p_a
			sampled.append(p_a)
			for s_i in range(1, ARC_SUBS):
				var u: float = float(s_i) / float(ARC_SUBS)
				var omt: float = 1.0 - u
				sampled.append((omt * omt) * p_a + (2.0 * omt * u) * p_cur + (u * u) * p_b)
			sampled.append(p_b)
		sampled.append(loop_start)
	else:
		sampled.append(pts[0])
		for i in range(1, n_pts - 1):
			var p_prev: Vector2 = pts[i - 1]
			var p_cur: Vector2 = pts[i]
			var p_next: Vector2 = pts[i + 1]
			var v_in: Vector2 = p_cur - p_prev
			var v_out: Vector2 = p_next - p_cur
			var l_in: float = v_in.length()
			var l_out: float = v_out.length()
			if l_in < 0.01 or l_out < 0.01:
				sampled.append(p_cur)
				continue
			var d: float = minf(corner_r, minf(l_in * 0.42, l_out * 0.42))
			var u_in: Vector2 = v_in / l_in
			var u_out: Vector2 = v_out / l_out
			var p_a: Vector2 = p_cur - u_in * d
			var p_b: Vector2 = p_cur + u_out * d
			sampled.append(p_a)
			for s_i in range(1, ARC_SUBS):
				var u: float = float(s_i) / float(ARC_SUBS)
				var omt: float = 1.0 - u
				sampled.append((omt * omt) * p_a + (2.0 * omt * u) * p_cur + (u * u) * p_b)
			sampled.append(p_b)
		sampled.append(pts[n_pts - 1])

	var cum: PackedFloat32Array = PackedFloat32Array()
	cum.resize(sampled.size())
	cum[0] = 0.0
	for i in range(1, sampled.size()):
		cum[i] = cum[i - 1] + sampled[i - 1].distance_to(sampled[i])

	var total_len: float = cum[sampled.size() - 1]
	if total_len < 1e-4:
		return {"pos": pts[0], "dir": Vector2(0.0, 1.0), "yaw": 0.0, "dist_m": 0.0, "total_len": 0.0, "steer_rad": 0.0}

	var target_d: float = clampf(t_norm, 0.0, 1.0) * total_len
	var seg_i: int = 0
	for i in range(sampled.size() - 1):
		if target_d <= cum[i + 1] or i == sampled.size() - 2:
			seg_i = i
			break

	var seg_len: float = maxf(1e-5, cum[seg_i + 1] - cum[seg_i])
	var seg_u: float = clampf((target_d - cum[seg_i]) / seg_len, 0.0, 1.0)
	var pos: Vector2 = sampled[seg_i].lerp(sampled[seg_i + 1], seg_u)
	var dv: Vector2 = sampled[seg_i + 1] - sampled[seg_i]
	var dir: Vector2 = dv.normalized() if dv.length_squared() > 1e-8 else Vector2(0.0, 1.0)
	var yaw: float = atan2(dir.x, dir.y)

	# True arc-length local tangent sampling (+/- 0.55 m):
	# On any straightaway > 0.55 m from a corner arc, yaw_ahead == yaw_behind -> steer_rad == 0.0000!
	# Through corners, computes exact 4WS Ackermann steering angle atan(half_wheelbase * kappa).
	const STEER_LOOK_DS: float = 0.55
	const HALF_WHEELBASE_M: float = 1.15
	var d_behind: float = target_d - STEER_LOOK_DS
	var d_ahead: float = target_d + STEER_LOOK_DS
	var span_ds: float = (2.0 * STEER_LOOK_DS) if is_closed else maxf(0.10, minf(total_len, d_ahead) - maxf(0.0, d_behind))
	var yaw_behind: float = _sample_path_tangent_yaw(sampled, cum, total_len, d_behind, is_closed)
	var yaw_ahead: float = _sample_path_tangent_yaw(sampled, cum, total_len, d_ahead, is_closed)
	var dyaw: float = fposmod(yaw_ahead - yaw_behind + PI, TAU) - PI
	var steer_rad: float = 0.0
	if absf(dyaw) > 1e-5:
		var kappa: float = dyaw / span_ds
		steer_rad = clampf(atan(HALF_WHEELBASE_M * kappa), -0.40, 0.40)

	return {
		"pos": pos,
		"dir": dir,
		"yaw": yaw,
		"dist_m": target_d,
		"total_len": total_len,
		"steer_rad": steer_rad,
	}


func _terrain_basis_with_yaw(pos_xz: Vector2, yaw_rad: float, flat_override: bool = false) -> Basis:
	var fwd_flat := Vector3(sin(yaw_rad), 0.0, cos(yaw_rad))
	if flat_override:
		return Basis(Vector3.UP, yaw_rad)
	var hl: float = _sample_ground(pos_xz.x - 1.2, pos_xz.y)
	var hr: float = _sample_ground(pos_xz.x + 1.2, pos_xz.y)
	var hd: float = _sample_ground(pos_xz.x, pos_xz.y - 1.2)
	var hu: float = _sample_ground(pos_xz.x, pos_xz.y + 1.2)
	var up_n := Vector3((hl - hr) / 2.4, 1.0, (hd - hu) / 2.4).normalized()
	var right_v := up_n.cross(fwd_flat).normalized()
	var fwd_v := right_v.cross(up_n).normalized()
	return Basis(right_v, up_n, fwd_v)


func _apply_excavator_pose(
	exc: Dictionary,
	vis: bool,
	pos_xz: Vector2,
	yaw_rad: float,
	front_arm_deg: float,
	rear_arm_deg: float,
	front_drum_rot: float,
	rear_drum_rot: float,
	wheel_rot: float,
	steer_rad: float,
	lance_vis: bool,
	pour_vis: bool,
	sol: float,
	state_name: String,
	override_y: float = -9999.0,
	material_kind: String = "dry",
	drums_spinning: bool = false,
	anim_sec: float = -1.0
) -> Dictionary:
	var rig: Node3D = exc.get("rig") as Node3D
	if rig == null:
		return {"visible": false, "state": "MISSING"}
	rig.visible = vis
	var col: CollisionShape3D = exc.get("col") as CollisionShape3D
	if col != null:
		col.disabled = not vis
	if not vis:
		return {"visible": false, "state": state_name}

	var is_pit_floor: bool = (override_y > -500.0)
	var gy: float = override_y if is_pit_floor else _sample_ground(pos_xz.x, pos_xz.y)
	rig.position = Vector3(pos_xz.x, gy, pos_xz.y)
	rig.basis = _terrain_basis_with_yaw(pos_xz, yaw_rad, is_pit_floor)

	var arm_f: Node3D = exc.get("arm_f") as Node3D
	var arm_r: Node3D = exc.get("arm_r") as Node3D
	var drum_f: Node3D = exc.get("drum_f") as Node3D
	var drum_r: Node3D = exc.get("drum_r") as Node3D
	var lance: Node3D = exc.get("lance") as Node3D
	var pour: MeshInstance3D = exc.get("pour_stream") as MeshInstance3D
	var nav_yaw: Node3D = exc.get("nav_yaw") as Node3D
	var lidar: Node3D = exc.get("lidar") as Node3D
	var grit_f: GPUParticles3D = exc.get("grit_f") as GPUParticles3D
	var grit_r: GPUParticles3D = exc.get("grit_r") as GPUParticles3D

	var is_ice: bool = (material_kind == "permafrost")
	if str(exc.get("mat_kind", "")) != material_kind:
		exc["mat_kind"] = material_kind
		var p_mat: Material = _mats["permafrost_pour"] if is_ice else _mats["regolith_pour"]
		var g_mat: Material = _mats["grit_permafrost"] if is_ice else _mats["grit_clod"]
		if pour != null:
			pour.material_override = p_mat
		if grit_f != null and grit_f.draw_pass_1 is PrimitiveMesh:
			(grit_f.draw_pass_1 as PrimitiveMesh).material = g_mat
		if grit_r != null and grit_r.draw_pass_1 is PrimitiveMesh:
			(grit_r.draw_pass_1 as PrimitiveMesh).material = g_mat

	var t_anim: float = anim_sec if anim_sec >= 0.0 else _get_anim_sec(sol)
	if arm_f != null:
		arm_f.rotation_degrees = Vector3(front_arm_deg, 0.0, 0.0)
	if arm_r != null:
		arm_r.rotation_degrees = Vector3(rear_arm_deg, 0.0, 0.0)
	if drum_f != null:
		drum_f.rotation.x = front_drum_rot
	if drum_r != null:
		drum_r.rotation.x = rear_drum_rot
	if lance != null:
		lance.visible = lance_vis
	if pour != null:
		pour.visible = pour_vis
	if nav_yaw != null:
		nav_yaw.rotation.y = sin(t_anim * 0.55) * 0.35
	if lidar != null:
		lidar.rotation.y = fposmod(t_anim * 4.5, TAU)

	var wheels: Array = exc.get("wheels", [])
	for w_node in wheels:
		(w_node as Node3D).rotation.x = wheel_rot
	var steers: Array = exc.get("steers", [])
	for si in range(steers.size()):
		var sgn: float = 1.0 if si < 2 else -1.0
		(steers[si] as Node3D).rotation.y = steer_rad * sgn

	# Strict ballistic grit gating: emit ONLY while actively cutting (arm > 18 deg & spinning) or active high-pour (-68 deg)!
	var active_spin: bool = drums_spinning or (absf(front_drum_rot) > 0.001 and (front_arm_deg > 18.0 or pour_vis))
	var digging_front: bool = (active_spin and front_arm_deg > 18.0)
	var digging_rear: bool = (active_spin and rear_arm_deg < -18.0)
	if grit_f != null:
		grit_f.emitting = (digging_front or pour_vis)
		grit_f.position = Vector3(0.0, 1.38, 1.56) if pour_vis else Vector3(0.0, 0.44, 1.88)
	if grit_r != null:
		grit_r.emitting = digging_rear

	# Pulsing amber safety strobe beacon (~1.2 Hz smooth real-time pulse)
	var strobe: MeshInstance3D = exc.get("strobe") as MeshInstance3D
	if strobe != null:
		var is_moving_or_working: bool = (state_name != "STANDBY_PARKED" and state_name != "RETURNED_H1_YARD")
		strobe.visible = is_moving_or_working
		if is_moving_or_working:
			var sp: float = 0.5 + 0.5 * sin(t_anim * 7.5)
			strobe.scale = Vector3.ONE * lerpf(0.72, 1.26, sp)

	return {
		"visible": true,
		"state": state_name,
		"material": material_kind,
		"lance_visible": lance_vis,
		"front_arm_deg": front_arm_deg,
		"rear_arm_deg": rear_arm_deg,
		"wheel_rot": wheel_rot,
		"steer_rad": steer_rad,
		"pouring": pour_vis,
		"grit_emitting": (digging_front or digging_rear or pour_vis),
		"pos": Vector3(pos_xz.x, gy, pos_xz.y),
		"yaw": yaw_rad,
		"override_y": override_y,
	}


func _eval_shift_corridor(bay_xz: Vector2, work_xz: Vector2, work_y: float, work_yaw: float, shift_blend: float) -> Dictionary:
	## Smooth conflict-free transit corridor between West Yard Charging Rail bay (blend=0.0)
	## and active work site (blend=1.0) during 06:45-07:00 MOBILIZING & 17:15-17:30 DEMOBILIZING!
	## Guarantees 0.000 m snap at both shift endpoints.
	var pts: Array[Vector2] = [bay_xz, Vector2(bay_xz.x, WEST_BLVD_Z)]
	if work_xz.x < -64.0 and work_xz.y > 24.0:
		# Quarry / Stockpile / HW Staging via West Arterial
		pts.append(Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z))
		pts.append(Vector2(WEST_ARTERIAL_X, clampf(work_xz.y, WEST_BLVD_Z, 64.0)))
	elif work_xz.y > 46.0:
		# Topsoil Stockpile via West Arterial -> Stockpile Spur
		pts.append(Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z))
		pts.append(Vector2(WEST_ARTERIAL_X, 55.5))
	elif work_xz.x > -44.0:
		# Block 2 Pits via North Street
		pts.append(Vector2(-48.0, WEST_BLVD_Z))
		pts.append(Vector2(work_xz.x, NORTH_STREET_HAUL_Z))
	pts.append(work_xz)

	var t: float = clampf(shift_blend, 0.0, 1.0)
	var ev: Dictionary = _eval_smooth_path(pts, 2.5, t)
	var pos_xz: Vector2 = ev["pos"] as Vector2
	var path_yaw: float = float(ev["yaw"])
	var yaw_out: float = path_yaw
	if t < 0.08:
		yaw_out = _lerp_angle_shortest(0.0, path_yaw, _smoothstep01(t / 0.08))
	elif t > 0.92:
		yaw_out = _lerp_angle_shortest(path_yaw, work_yaw, _smoothstep01((t - 0.92) / 0.08))
	var surf_y: float = _sample_ground(pos_xz.x, pos_xz.y)
	var y_out: float = surf_y
	if work_y < surf_y - 0.15 and t > 0.72:
		y_out = lerpf(surf_y, work_y, _smoothstep01((t - 0.72) / 0.28))
	return {
		"pos_xz": pos_xz,
		"y": y_out,
		"yaw": yaw_out,
		"dist_m": float(ev["dist_m"]),
		"steer_rad": float(ev["steer_rad"]),
	}


func _resolve_quarry_dispatch(stage: int, sol: float, haul_cyc_idx: int) -> Dictionary:
	## Single unified dispatch table for Stages 2, 3, and 4 guaranteeing strict 1:1 material matching:
	##  - Unit A (Upper Dry Bench) -> North Quarry Dock (-84, 68.5) -> dry backfill / printer silo / casting bin ONLY!
	##  - Unit B (Lower Permafrost Bench) -> South Quarry Dock (-84, 62.5) -> ISRU-ICE-01 water melter ONLY!
	##  - Stage 2 Hardware runs -> HW Staging Pad (-77.5, 45.5) -> Flatbed Mode (NO excavator air-pour, NO 52-deg dirt dump!)
	if stage == 5:
		var slot4: int = haul_cyc_idx % 3
		if slot4 == 2:
			return {
				"route_tag": "QUARRY_ICE_TO_ISRU", "material": "permafrost", "loader": "B",
				"load_dock_xz": QUARRY_LOAD_ICE_XZ, "load_yaw": PI * 0.5,
			}
		return {
			"route_tag": "QUARRY_TO_CASTING_BIN", "material": "dry", "loader": "A",
			"load_dock_xz": QUARRY_LOAD_DRY_XZ, "load_yaw": PI * 0.5,
		}
	elif stage == 4:
		var slot3: int = haul_cyc_idx % 3
		if slot3 == 2:
			return {
				"route_tag": "QUARRY_ICE_TO_ISRU", "material": "permafrost", "loader": "B",
				"load_dock_xz": QUARRY_LOAD_ICE_XZ, "load_yaw": PI * 0.5,
			}
		return {
			"route_tag": "QUARRY_NORTH_BYPASS_TO_SILO", "material": "dry", "loader": "A",
			"load_dock_xz": QUARRY_LOAD_DRY_XZ, "load_yaw": PI * 0.5,
		}
	else:
		# Stage 2 (Basements, Hardware & 1.60 m Annular Backfill Collar)
		var slot2: int = haul_cyc_idx % 4
		if slot2 == 1:
			return {
				"route_tag": "QUARRY_ICE_TO_ISRU", "material": "permafrost", "loader": "B",
				"load_dock_xz": QUARRY_LOAD_ICE_XZ, "load_yaw": PI * 0.5,
			}
		elif slot2 == 3 and sol < 275.0:
			return {
				"route_tag": "HW_STAGING_TO_CRANE", "material": "hardware", "loader": "NONE",
				"load_dock_xz": HW_STAGING_DOCK_XZ, "load_yaw": PI * 0.5,
			}
		return {
			"route_tag": "QUARRY_TO_BACKFILL_COLLAR", "material": "dry", "loader": "A",
			"load_dock_xz": QUARRY_LOAD_DRY_XZ, "load_yaw": PI * 0.5,
		}


# ---------------------------------------------------------------------------
# EXTERIOR AUTONOMOUS MACHINERY CHOREOGRAPHY (STAGES 1..4; PARKED STAGE 5+!)
# ---------------------------------------------------------------------------

func _update_machinery(
	sol: float,
	stage: int,
	_phase: int,
	active_idx: int,
	pit_depths: Array,
	liners: Array,
	_backfills: Array,
	wall_heights: Array,
	roof_panels: Array,
	is_work_shift: bool = true,
	shift_blend: float = 1.0,
	shift_phase: String = "ACTIVE"
) -> void:
	var active_xz: Vector2 = HAB_CENTERS_XZ[active_idx]
	var active_hab_name: String = HAB_NAMES[active_idx]
	var night_recharge: bool = (not is_work_shift and stage < 6)
	var in_shift_transit: bool = (is_work_shift and stage < 6 and shift_blend < 0.999)
	var quarry_prog: float = float(last_state.get("quarry_progress", 0.08))
	var anim_sec: float = _get_anim_sec(sol)

	# -----------------------------------------------------------------------
	# 1. RAIL-LESS 4-POD CRAWLER GANTRY (CON-PRT-01 + CON-SINT-01)
	# Active in late Stage 1B (Microwave Sintering thermal sub-base on H4/H5/H6),
	# Stage 2 (Basement printing inside lined pit), and Stage 3 (Living shell printing)!
	# Pauses in place with steady amber standby beacon during nighttime recharge shift!
	# -----------------------------------------------------------------------
	var gantry_world_x: float = active_xz.x
	var gantry_state: Dictionary = {"visible": false, "mode": "STOWED"}
	if _gantry_rig != null:
		var gantry_sintering: bool = (stage == 2 and sol >= 120.0)
		var gantry_printing: bool = (stage == 3 or stage == 4)
		var gantry_active: bool = (gantry_sintering or gantry_printing)
		_gantry_rig.visible = gantry_active
		for gcol in _gantry_cols:
			gcol.disabled = not gantry_active

		if gantry_active:
			var gantry_local_x: float = 0.0
			var pz: float = 0.0
			var mast_delta_y: float = 0.0
			var repositioning: bool = false
			var hab_base_x: float = active_xz.x
			var nozzle_world_y: float = PAD_Y + 0.20

			if gantry_sintering:
				var s_idx: int = 0 if sol < 146.0 else 1
				hab_base_x = HAB_CENTERS_XZ[s_idx].x
				if sol >= 145.4 and sol <= 146.2:
					repositioning = true
					hab_base_x = lerpf(HAB_CENTERS_XZ[0].x, HAB_CENTERS_XZ[1].x, _smoothstep01((sol - 145.4) / 0.8))
			elif stage == 3:
				if sol >= 184.5 and sol <= 185.3:
					repositioning = true
					hab_base_x = lerpf(HAB_CENTERS_XZ[0].x, HAB_CENTERS_XZ[1].x, _smoothstep01((sol - 184.5) / 0.8))
				elif sol >= 204.5 and sol <= 205.3:
					repositioning = true
					hab_base_x = lerpf(HAB_CENTERS_XZ[1].x, HAB_CENTERS_XZ[2].x, _smoothstep01((sol - 204.5) / 0.8))
			elif stage == 4:
				if sol >= 341.6 and sol <= 342.4:
					repositioning = true
					hab_base_x = lerpf(HAB_CENTERS_XZ[0].x, HAB_CENTERS_XZ[1].x, _smoothstep01((sol - 341.6) / 0.8))
				elif sol >= 387.6 and sol <= 388.4:
					repositioning = true
					hab_base_x = lerpf(HAB_CENTERS_XZ[1].x, HAB_CENTERS_XZ[2].x, _smoothstep01((sol - 387.6) / 0.8))

			var g_gy: float = _sample_ground(hab_base_x, BLOCK2_CENTER_Z)
			_gantry_rig.position = Vector3(hab_base_x, g_gy, BLOCK2_CENTER_Z)

			if night_recharge:
				# Paused cleanly over active hab with mast raised clear & heads powered down for solar night!
				if _gantry_print_head != null:
					_gantry_print_head.visible = gantry_printing
				if _gantry_sinter_head != null:
					_gantry_sinter_head.visible = gantry_sintering
				gantry_local_x = 0.0
				pz = 0.0
				mast_delta_y = 1.45
			elif gantry_sintering:
				if _gantry_print_head != null:
					_gantry_print_head.visible = false
				if _gantry_sinter_head != null:
					_gantry_sinter_head.visible = true
				if repositioning:
					gantry_local_x = 0.0
					pz = 0.0
					mast_delta_y = 1.65
				else:
					const N_LANES: int = 8
					var sweep_u: float = fposmod(sol * SINTER_CYCLE_FREQ, 1.0)
					var lane_f: float = sweep_u * float(N_LANES)
					var lane_idx: int = clampi(int(floor(lane_f)), 0, N_LANES - 1)
					var lane_u: float = lane_f - float(lane_idx)
					var x_min: float = -B2_HAB_HALF_X + 1.5
					var x_max: float = B2_HAB_HALF_X - 1.5
					var z_min: float = -4.6
					var z_max: float = 4.6
					var lane_z0: float = lerpf(z_min, z_max, float(lane_idx) / float(N_LANES - 1))
					var lane_z1: float = lerpf(z_min, z_max, float(mini(lane_idx + 1, N_LANES - 1)) / float(N_LANES - 1))
					var going_east: bool = (lane_idx % 2 == 0)
					if lane_u < 0.88:
						var f_x: float = lane_u / 0.88
						gantry_local_x = lerpf(x_min, x_max, f_x) if going_east else lerpf(x_max, x_min, f_x)
						pz = lane_z0
					else:
						var f_turn: float = _smoothstep01((lane_u - 0.88) / 0.12)
						gantry_local_x = x_max if going_east else x_min
						pz = lerpf(lane_z0, lane_z1, f_turn)
					pz = clampf(pz, -5.10, 5.10)
					mast_delta_y = clampf(-2.65 - GANTRY_SINTER_HEAD_BASE_Y, -3.40, 1.80)
					nozzle_world_y = THERMAL_BED_TOP_WORLD_Y + 0.04
			else:
				if _gantry_print_head != null:
					_gantry_print_head.visible = true
				if _gantry_sinter_head != null:
					_gantry_sinter_head.visible = false
				if repositioning:
					gantry_local_x = 0.0
					pz = 0.0
					mast_delta_y = 1.95
				else:
					var wall_h: float = float(wall_heights[active_idx]) if stage == 4 else 0.0
					var hw: float = B2_HAB_HALF_X - 0.15
					var z_s: float = -5.10
					var z_n: float = 5.10
					var print_pts: Array[Vector2] = [
						Vector2(-hw, z_s), Vector2(hw, z_s), Vector2(hw, z_n),
						Vector2(4.5, z_n), Vector2(4.5, z_s + 0.8), Vector2(4.5, z_n),
						Vector2(-4.5, z_n), Vector2(-4.5, z_s + 0.8), Vector2(-4.5, z_n),
						Vector2(-hw, z_n), Vector2(-hw, z_s),
					]
					var course_u: float = fposmod(sol * PRINT_CYCLE_FREQ, 1.0)
					var p_eval: Dictionary = _eval_smooth_path(print_pts, 0.35, course_u)
					var pp: Vector2 = p_eval["pos"] as Vector2
					gantry_local_x = pp.x
					pz = clampf(pp.y, -5.10, 5.10)
					var target_nozzle_y: float = (SLAB_THICK + wall_h + 0.04) if stage == 4 else -0.35
					mast_delta_y = clampf(target_nozzle_y - GANTRY_PRINT_NOZZLE_BASE_Y, -2.40, 2.05)
					nozzle_world_y = g_gy + target_nozzle_y

			gantry_world_x = hab_base_x + gantry_local_x
			if _gantry_bridge != null:
				_gantry_bridge.position = _gantry_bridge_base_pos + Vector3(gantry_local_x, 0.0, 0.0)
			if _gantry_trolley != null:
				_gantry_trolley.position = _gantry_trolley_base_pos + Vector3(0.0, 0.0, pz)
			if _gantry_mast != null:
				_gantry_mast.position = _gantry_mast_base_pos + Vector3(0.0, mast_delta_y, 0.0)

			var support_rot_z: float = -gantry_world_x / GANTRY_SUPPORT_WHEEL_RADIUS
			if _gantry_support_wheel != null:
				_gantry_support_wheel.rotation.z = support_rot_z

			var glow_sinter_on: bool = (gantry_sintering and not repositioning and not night_recharge)
			var glow_print_on: bool = (gantry_printing and not repositioning and not night_recharge)
			if _gantry_sinter_glow != null:
				_gantry_sinter_glow.visible = glow_sinter_on
				if glow_sinter_on:
					var pulse: float = 0.88 + 0.12 * sin(sol * 1800.0)
					_gantry_sinter_glow.position = Vector3(gantry_world_x, THERMAL_BED_TOP_WORLD_Y + 0.03, BLOCK2_CENTER_Z + pz)
					_gantry_sinter_glow.scale = Vector3(pulse, 1.0, pulse)
			if _gantry_print_bead_glow != null:
				_gantry_print_bead_glow.visible = glow_print_on
				if glow_print_on:
					var b_pulse_g: float = 0.90 + 0.10 * sin(sol * 2200.0)
					_gantry_print_bead_glow.position = Vector3(gantry_world_x, nozzle_world_y - 0.04, BLOCK2_CENTER_Z + pz)
					_gantry_print_bead_glow.scale = Vector3(b_pulse_g, 1.0, b_pulse_g)
			if _gantry_print_embers != null:
				_gantry_print_embers.emitting = (glow_print_on or glow_sinter_on)
				if _gantry_print_embers.emitting:
					_gantry_print_embers.position = Vector3(gantry_world_x, nozzle_world_y, BLOCK2_CENTER_Z + pz)

			if _gantry_beacon != null:
				var b_pulse: float = 0.55 + 0.45 * sin(sol * (1400.0 if night_recharge else 2800.0))
				_gantry_beacon.visible = true
				_gantry_beacon.scale = Vector3.ONE * lerpf(0.82, 1.22, b_pulse)

			if _sinterer_rig != null:
				_sinterer_rig.visible = (gantry_sintering and not night_recharge)
				if _sinterer_rig.visible:
					_sinterer_rig.position = Vector3(gantry_world_x, THERMAL_BED_TOP_WORLD_Y + 0.05, BLOCK2_CENTER_Z + pz)

			gantry_state = {
				"visible": true,
				"mode": "NIGHT_PAUSED" if night_recharge else ("REPOSITION" if repositioning else ("MICROWAVE_SINTER" if gantry_sintering else "LAVACRETE_PRINT")),
				"sinter_head_on": (_gantry_sinter_head != null and _gantry_sinter_head.visible),
				"print_head_on": (_gantry_print_head != null and _gantry_print_head.visible),
				"bridge_x": gantry_world_x,
				"trolley_z": pz,
				"mast_y": mast_delta_y,
				"support_wheel_rot_z": support_rot_z,
				"repositioning": repositioning,
			}
		else:
			if _sinterer_rig != null:
				_sinterer_rig.visible = false
			if _gantry_sinter_glow != null:
				_gantry_sinter_glow.visible = false
			if _gantry_print_bead_glow != null:
				_gantry_print_bead_glow.visible = false
			if _gantry_print_embers != null:
				_gantry_print_embers.emitting = false
			if _gantry_beacon != null:
				_gantry_beacon.visible = false

	# -----------------------------------------------------------------------
	# 2. SYNCHRONIZED HAULER & EXCAVATOR PAIR SHARED DUAL-CLOCK
	# -----------------------------------------------------------------------
	var haul_cyc_total: float = _get_cycle_total(sol)
	var haul_cyc_idx: int = int(floor(haul_cyc_total))
	var cyc_u: float = fposmod(haul_cyc_total, 1.0)

	# Helper for active pit floor world Y during Stages 1A & 1B
	var act_pit_d: float = float(pit_depths[active_idx])
	var act_pit_l: float = float(liners[active_idx])
	var act_pit_y: float = PAD_Y - act_pit_d * PIT_MAX_DEPTH_M
	if act_pit_l > 0.001:
		act_pit_y = lerpf(PIT_FLOOR_MAX_WORLD_Y, THERMAL_BED_TOP_WORLD_Y, act_pit_l)

	# -----------------------------------------------------------------------
	# 3. AUTONOMOUS MODULAR EV SKATEBOARD HAULER (CON-HAUL-01 GLB)
	# Strictly synchronized with excavators & crane; zero phantom fills, zero hardware dirt dumps,
	# zero shift teleports, and zero cycle-wrap jumps via look-ahead return to next dispatch dock!
	# -----------------------------------------------------------------------
	var stage_code: String = str(last_state.get("stage_code", ""))
	var crane_ext_hab: int = int(last_state.get("crane_extract_hab", -1))
	var crane_ext_phase: String = str(last_state.get("crane_extract_phase", "NONE"))
	var crane_ext_u: float = float(last_state.get("crane_extract_u", 0.0))

	var quarry_dispatch: Dictionary = _resolve_quarry_dispatch(stage, sol, haul_cyc_idx)
	var next_quarry_dispatch: Dictionary = _resolve_quarry_dispatch(stage, sol, haul_cyc_idx + 1)

	var hauler_state: Dictionary = {"visible": false, "state": "PARKED"}
	var hauler_active: bool = (stage >= 1 and stage <= 5 and not night_recharge)
	var hauler_telemetry: String = "CON-HAUL-01 · STANDBY (WEST YARD)"
	if _hauler_rig != null:
		_hauler_rig.visible = true
		if _hauler_col != null:
			_hauler_col.disabled = false
		if night_recharge:
			var py_c: float = _sample_ground(CHARGE_BAY_HAULER_XZ.x, CHARGE_BAY_HAULER_XZ.y)
			_hauler_rig.position = Vector3(CHARGE_BAY_HAULER_XZ.x, py_c, CHARGE_BAY_HAULER_XZ.y)
			_hauler_rig.basis = _terrain_basis_with_yaw(CHARGE_BAY_HAULER_XZ, 0.0, false)
			_set_hauler_load_visual(0.0, 0.0, false, "dry")
			_set_hauler_dump_angle(0.0)
			if _haul_strobe != null:
				_haul_strobe.visible = true
				_haul_strobe.scale = Vector3.ONE * lerpf(0.75, 1.12, 0.5 + 0.5 * sin(anim_sec * 3.5))
			hauler_telemetry = "CON-HAUL-01 · NIGHT RECHARGE (WEST YARD RAIL · 06:45 DEPLOY)"
			hauler_state = {
				"visible": true, "state": "CHARGING_RAIL", "material": "dry", "fill_frac": 0.0,
				"dump_deg": 0.0, "yaw": 0.0, "wheel_rot": 0.0,
				"pos": _hauler_rig.position,
			}
		elif not hauler_active:
			var py: float = _sample_ground(HAULER_STANDBY_XZ.x, HAULER_STANDBY_XZ.y)
			_hauler_rig.position = Vector3(HAULER_STANDBY_XZ.x, py, HAULER_STANDBY_XZ.y)
			_hauler_rig.basis = _terrain_basis_with_yaw(HAULER_STANDBY_XZ, 0.0, false)
			_set_hauler_load_visual(0.0, 0.0, false, "dry")
			_set_hauler_dump_angle(0.0)
			if _haul_strobe != null:
				_haul_strobe.visible = false
			hauler_telemetry = "CON-HAUL-01 · STANDBY PARKED (EXTERIOR COMPLETE)"
			hauler_state = {
				"visible": true, "state": "STANDBY_PARKED", "material": "dry", "fill_frac": 0.0,
				"dump_deg": 0.0, "yaw": 0.0, "wheel_rot": 0.0,
				"pos": _hauler_rig.position,
			}
		else:
			var h_state_name: String = "WAIT_LOAD"
			var load_dock_xz: Vector2 = QUARRY_LOAD_DRY_XZ
			var load_yaw: float = PI * 0.5
			var next_load_dock_xz: Vector2 = load_dock_xz
			var next_load_yaw: float = load_yaw
			var cur_xz: Vector2 = load_dock_xz
			var cur_y: float = PAD_Y
			var yaw_rad: float = PI * 0.5
			var travel_m: float = 0.0
			var dump_deg: float = 0.0
			var fill_frac: float = 0.0
			var dumping_stream: bool = false
			var route_tag: String = "QUARRY_HAUL"
			var mat_kind: String = "dry"
			var dest_label: String = "TOPSOIL STOCKPILE"

			var haul_pts: Array[Vector2] = []
			var return_pts: Array[Vector2] = []
			var dock_xz: Vector2 = Vector2.ZERO
			var dock_approach_xz: Vector2 = Vector2.ZERO
			var dock_yaw: float = -PI * 0.5
			var ramp_start_x: float = active_xz.x - 12.2
			var ramp_end_x: float = active_xz.x + 1.25
			var down_into_pit: bool = false

			if stage_code == "STAGE_1A_TOPSOIL_STRIP":
				# Stage 1A (Sol 1..25): Strip warm-ochre dry topsoil from active pit -> Dedicated Topsoil Stockpile (-49, +59)!
				route_tag = "PIT_TO_TOPSOIL_STOCKPILE"
				mat_kind = "dry"
				dest_label = "TOPSOIL STOCKPILE"
				load_dock_xz = Vector2(active_xz.x + 3.5, 25.0)
				load_yaw = -PI * 0.5
				next_load_dock_xz = load_dock_xz
				next_load_yaw = load_yaw
				down_into_pit = true
				dock_xz = TOPSOIL_TIP_DOCK_XZ
				dock_approach_xz = Vector2(WEST_ARTERIAL_X, 59.0)
				dock_yaw = -PI * 0.5 # rear skip backed cleanly East toward Topsoil Stockpile West toe!
				haul_pts = [
					load_dock_xz,
					Vector2(ramp_start_x, 25.0),
					Vector2(ramp_start_x, NORTH_STREET_HAUL_Z),
					Vector2(-48.0, WEST_BLVD_Z),
					Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
					dock_approach_xz,
				]
				return_pts = [
					dock_xz,
					Vector2(WEST_ARTERIAL_X, 59.0),
					Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
					Vector2(-48.0, WEST_BLVD_Z),
					Vector2(ramp_start_x, NORTH_STREET_HAUL_Z),
					Vector2(ramp_start_x, 25.0),
					next_load_dock_xz,
				]
			elif stage_code == "STAGE_1B_PERMAFROST_DIG":
				# Stage 1B (Sol 25..115): Excavated frost-grey permafrost -> West Arterial -> ISRU-ICE-01 Hopper (-76, +21.5)!
				route_tag = "PIT_TO_ISRU_ICE_MELTER"
				mat_kind = "permafrost"
				dest_label = "ISRU-ICE-01 MELTER"
				var pit_has_ramp: bool = (crane_ext_hab < 0)
				if pit_has_ramp:
					load_dock_xz = Vector2(active_xz.x + 3.5, 25.0)
					load_yaw = -PI * 0.5
				elif crane_ext_phase == "SPOIL_SKIP":
					# Synchronized directly under CON-ROOF-01's slewing 1.1 m^3 bottom-dump spoil skip!
					load_dock_xz = Vector2(active_xz.x - 11.4, NORTH_STREET_HAUL_Z)
					load_yaw = -PI * 0.5
				else:
					# During final 2-sol CON-EXC-01B crane hoist, Unit A is already on West Quarry Upper Dry Bench
					# directly loading CON-HAUL-01 at North Quarry Dock -> Topsoil Stockpile reserve (ZERO phantom loading!)
					route_tag = "QUARRY_TO_TOPSOIL_STOCKPILE"
					mat_kind = "dry"
					dest_label = "TOPSOIL STOCKPILE"
					load_dock_xz = QUARRY_LOAD_DRY_XZ
					load_yaw = PI * 0.5
				next_load_dock_xz = load_dock_xz
				next_load_yaw = load_yaw
				down_into_pit = pit_has_ramp
				if crane_ext_phase == "EXCAVATOR_HOIST":
					dock_xz = TOPSOIL_TIP_DOCK_XZ
					dock_approach_xz = Vector2(WEST_ARTERIAL_X, 59.0)
					dock_yaw = -PI * 0.5
				else:
					dock_xz = ISRU_ICE_HOPPER_DOCK_XZ
					dock_approach_xz = Vector2(WEST_ARTERIAL_X, 21.5)
					dock_yaw = PI * 0.5 # rear skip backed cleanly onto East grizzly chute!
				if pit_has_ramp:
					haul_pts = [
						load_dock_xz,
						Vector2(ramp_start_x, 25.0),
						Vector2(ramp_start_x, NORTH_STREET_HAUL_Z),
						Vector2(-48.0, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(-48.0, WEST_BLVD_Z),
						Vector2(ramp_start_x, NORTH_STREET_HAUL_Z),
						Vector2(ramp_start_x, 25.0),
						next_load_dock_xz,
					]
				elif crane_ext_phase == "SPOIL_SKIP":
					haul_pts = [
						load_dock_xz,
						Vector2(-48.0, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(-48.0, WEST_BLVD_Z),
						next_load_dock_xz,
					]
				else:
					haul_pts = [
						load_dock_xz,
						Vector2(WEST_ARTERIAL_X, 62.0),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(WEST_ARTERIAL_X, 59.0),
						Vector2(WEST_ARTERIAL_X, 62.0),
						next_load_dock_xz,
					]
			elif stage == 2:
				# Stage 1C (Sol 115..165): Reclaim dry topsoil from Stockpile West Toe Apron (-66.8, +59.0) -> rampless pit rim chute!
				route_tag = "STOCKPILE_TO_RAMPLESS_PIT_CHUTE"
				mat_kind = "dry"
				dest_label = "%s THERMAL BED CHUTE" % active_hab_name
				load_dock_xz = TOPSOIL_TIP_DOCK_XZ
				load_yaw = 0.0 # facing North along West Toe Apron -> CON-EXC-01B pours from East side!
				next_load_dock_xz = load_dock_xz
				next_load_yaw = load_yaw
				dock_xz = Vector2(active_xz.x - 9.5, 21.6)
				dock_approach_xz = Vector2(active_xz.x - 11.8, NORTH_STREET_HAUL_Z)
				dock_yaw = PI # rear chute facing North into rampless pit!
				haul_pts = [
					load_dock_xz,
					Vector2(WEST_ARTERIAL_X, 59.0),
					Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
					Vector2(-48.0, WEST_BLVD_Z),
					dock_approach_xz,
				]
				return_pts = [
					dock_xz,
					Vector2(-48.0, WEST_BLVD_Z),
					Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
					Vector2(WEST_ARTERIAL_X, 59.0),
					next_load_dock_xz,
				]
			else:
				# Stages 2, 3 & 4 (Sol 165..555): Unified 1:1 Material-Matched Dispatch + Zero-Teleport Return to Next Dock!
				route_tag = str(quarry_dispatch["route_tag"])
				mat_kind = str(quarry_dispatch["material"])
				load_dock_xz = quarry_dispatch["load_dock_xz"] as Vector2
				load_yaw = float(quarry_dispatch["load_yaw"])
				next_load_dock_xz = next_quarry_dispatch["load_dock_xz"] as Vector2
				next_load_yaw = float(next_quarry_dispatch["load_yaw"])
				var next_art_z: float = 45.5 if next_load_dock_xz.distance_to(HW_STAGING_DOCK_XZ) < 1.0 else 58.0

				if route_tag == "QUARRY_ICE_TO_ISRU":
					dest_label = "ISRU-ICE-01 MELTER"
					dock_xz = ISRU_ICE_HOPPER_DOCK_XZ
					dock_approach_xz = Vector2(WEST_ARTERIAL_X, 21.5)
					dock_yaw = PI * 0.5
					haul_pts = [
						load_dock_xz,
						Vector2(WEST_ARTERIAL_X, 58.0),
						Vector2(WEST_ARTERIAL_X, 34.0),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(WEST_ARTERIAL_X, 34.0),
						Vector2(WEST_ARTERIAL_X, next_art_z),
						next_load_dock_xz,
					]
				elif route_tag == "HW_STAGING_TO_CRANE":
					# Stage 2 Flatbed Hardware Delivery -> CON-ROOF-01 (ZERO dirt load, ZERO 52-deg dump!)
					dest_label = "%s CRANE PICK ZONE" % active_hab_name
					dock_xz = Vector2(active_xz.x - 6.5, NORTH_STREET_HAUL_Z)
					dock_approach_xz = Vector2(active_xz.x - 9.0, WEST_BLVD_Z)
					dock_yaw = -PI * 0.5
					haul_pts = [
						load_dock_xz,
						Vector2(WEST_ARTERIAL_X, 45.5),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(-48.0, WEST_BLVD_Z),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(-48.0, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, next_art_z),
						next_load_dock_xz,
					]
				elif route_tag == "QUARRY_TO_CASTING_BIN":
					dest_label = "CASTING APRON FEED BIN"
					dock_xz = CASTING_BIN_DOCK_XZ
					dock_approach_xz = Vector2(-56.5, WEST_BLVD_Z)
					dock_yaw = PI
					haul_pts = [
						load_dock_xz,
						Vector2(WEST_ARTERIAL_X, 58.0),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, next_art_z),
						next_load_dock_xz,
					]
				elif route_tag == "QUARRY_NORTH_BYPASS_TO_SILO":
					# Stage 3 Living Print: BOTH Outbound & Return route via North Bypass + Inter-Hab Avenue (ZERO H4 Airlock/Crane clip!)
					dest_label = "%s CON-PRT-01 SILO" % active_hab_name
					var silo_x: float = maxf(-40.5, gantry_world_x - 3.60)
					dock_xz = Vector2(silo_x, 20.6)
					var ave_x: float = -15.0 if active_idx == 1 else (15.0 if active_idx == 2 else -43.5)
					dock_approach_xz = Vector2(dock_xz.x - 1.8, WEST_BLVD_Z)
					dock_yaw = -PI * 0.5
					haul_pts = [
						load_dock_xz,
						Vector2(WEST_ARTERIAL_X, 58.0),
						Vector2(WEST_ARTERIAL_X, NORTH_BYPASS_Z),
						Vector2(ave_x, NORTH_BYPASS_Z),
						Vector2(ave_x, WEST_BLVD_Z),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(ave_x, WEST_BLVD_Z),
						Vector2(ave_x, NORTH_BYPASS_Z),
						Vector2(WEST_ARTERIAL_X, NORTH_BYPASS_Z),
						Vector2(WEST_ARTERIAL_X, next_art_z),
						next_load_dock_xz,
					]
				else:
					dest_label = "%s 1.60m BACKFILL COLLAR" % active_hab_name
					dock_xz = Vector2(active_xz.x - 11.8, 21.6)
					dock_approach_xz = Vector2(dock_xz.x - 1.8, WEST_BLVD_Z)
					dock_yaw = -PI * 0.5
					haul_pts = [
						load_dock_xz,
						Vector2(WEST_ARTERIAL_X, 58.0),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(-48.0, WEST_BLVD_Z),
						dock_approach_xz,
					]
					return_pts = [
						dock_xz,
						Vector2(-48.0, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
						Vector2(WEST_ARTERIAL_X, next_art_z),
						next_load_dock_xz,
					]

			var out_info: Dictionary = _eval_smooth_path(haul_pts, 3.0, 1.0)
			var ret_info: Dictionary = _eval_smooth_path(return_pts, 3.0, 1.0)
			var out_len: float = float(out_info["total_len"])
			var ret_len: float = float(ret_info["total_len"])
			var cyc_base_dist: float = float(haul_cyc_idx) * (out_len + ret_len + 4.0)
			var is_hw_run: bool = (mat_kind == "hardware")

			if cyc_u < 0.22:
				h_state_name = "WAIT_LOAD"
				cur_xz = load_dock_xz
				yaw_rad = load_yaw
				travel_m = cyc_base_dist
				if is_hw_run:
					fill_frac = 1.0 if cyc_u >= 0.12 else 0.0
				else:
					# Fills 0 -> 1 strictly during u in [0.07..0.19], exact lockstep with pouring excavator / crane skip!
					fill_frac = _smoothstep01((cyc_u - 0.07) / 0.12)
			elif cyc_u < 0.56:
				h_state_name = "HAUL_LOADED"
				var f: float = _smoothstep01((cyc_u - 0.22) / 0.34)
				var ev: Dictionary = _eval_smooth_path(haul_pts, 3.0, f)
				cur_xz = ev["pos"] as Vector2
				yaw_rad = float(ev["yaw"])
				travel_m = cyc_base_dist + float(ev["dist_m"])
				fill_frac = 1.0
			elif cyc_u < 0.62:
				h_state_name = "DOCK_SILO"
				var f: float = _smoothstep01((cyc_u - 0.56) / 0.06)
				cur_xz = dock_approach_xz.lerp(dock_xz, f)
				yaw_rad = _lerp_angle_shortest(float(out_info["yaw"]), dock_yaw, f)
				travel_m = cyc_base_dist + out_len + f * dock_approach_xz.distance_to(dock_xz)
				fill_frac = 1.0
			elif cyc_u < 0.72:
				if is_hw_run:
					h_state_name = "UNLOAD_FLATBED"
					cur_xz = dock_xz
					yaw_rad = dock_yaw
					travel_m = cyc_base_dist + out_len + 1.8
					dump_deg = 0.0
					fill_frac = 1.0 if cyc_u < 0.68 else 0.0
					dumping_stream = false
				else:
					h_state_name = "DUMP_52DEG"
					cur_xz = dock_xz
					yaw_rad = dock_yaw
					travel_m = cyc_base_dist + out_len + 1.8
					if cyc_u < 0.665:
						var f_up: float = _smoothstep01((cyc_u - 0.62) / 0.045)
						dump_deg = lerpf(0.0, 52.0, f_up)
						fill_frac = 1.0 - clampf((dump_deg - 22.0) / 48.0, 0.0, 0.55)
						dumping_stream = (dump_deg >= 22.0 and fill_frac > 0.04)
					elif cyc_u < 0.695:
						var f_hold: float = clampf((cyc_u - 0.665) / 0.030, 0.0, 1.0)
						dump_deg = 52.0
						fill_frac = lerpf(0.45, 0.0, f_hold)
						dumping_stream = (fill_frac > 0.04)
					else:
						var f_dn: float = _smoothstep01((cyc_u - 0.695) / 0.025)
						dump_deg = lerpf(52.0, 0.0, f_dn)
						fill_frac = 0.0
			elif cyc_u < 0.97:
				h_state_name = "RETURN_EMPTY"
				var f: float = _smoothstep01((cyc_u - 0.72) / 0.25)
				var ev: Dictionary = _eval_smooth_path(return_pts, 3.0, f)
				cur_xz = ev["pos"] as Vector2
				yaw_rad = float(ev["yaw"])
				travel_m = cyc_base_dist + out_len + 1.8 + float(ev["dist_m"])
			else:
				h_state_name = "ALIGN_BORROW"
				var f: float = _smoothstep01((cyc_u - 0.97) / 0.03)
				cur_xz = next_load_dock_xz
				yaw_rad = _lerp_angle_shortest(float(ret_info["yaw"]), next_load_yaw, f)
				travel_m = cyc_base_dist + out_len + ret_len + 2.2 + f * 1.8

			cur_y = _sample_ground(cur_xz.x, cur_xz.y)
			var on_pit_ramp: bool = false
			if down_into_pit and cur_xz.y > 22.8 and cur_xz.y < 36.5 and absf(cur_xz.x - active_xz.x) < B2_PIT_HALF_X:
				on_pit_ramp = true
				var ramp_t: float = clampf((cur_xz.x - ramp_start_x) / maxf(1.0, ramp_end_x - ramp_start_x), 0.0, 1.0)
				cur_y = lerpf(PAD_Y, act_pit_y, ramp_t)

			# Smooth 15-min morning undock (06:45-07:00) & evening dock (17:15-17:30) transit ramp -> ZERO shift teleports!
			if in_shift_transit:
				var tr_h: Dictionary = _eval_shift_corridor(CHARGE_BAY_HAULER_XZ, cur_xz, cur_y, yaw_rad, shift_blend)
				cur_xz = tr_h["pos_xz"] as Vector2
				cur_y = float(tr_h["y"])
				yaw_rad = float(tr_h["yaw"])
				travel_m = float(tr_h["dist_m"])
				dump_deg = 0.0
				fill_frac = 0.0
				dumping_stream = false
				on_pit_ramp = false
				h_state_name = "SHIFT_MOBILIZE" if shift_phase == "MOBILIZING" else "SHIFT_DEMOBILIZE"

			_hauler_rig.position = Vector3(cur_xz.x, cur_y, cur_xz.y)
			_hauler_rig.basis = _terrain_basis_with_yaw(cur_xz, yaw_rad, on_pit_ramp)
			var wheel_rot: float = travel_m / HAULER_WHEEL_RADIUS
			for hw in _haul_wheels:
				hw.rotation.x = wheel_rot
			_set_hauler_dump_angle(dump_deg)
			_set_hauler_load_visual(fill_frac, dump_deg, dumping_stream, mat_kind)
			if _haul_strobe != null:
				_haul_strobe.visible = true
				_haul_strobe.scale = Vector3.ONE * lerpf(0.72, 1.26, 0.5 + 0.5 * sin(anim_sec * 7.5))

			var mat_disp: String = "4.5 t PERMAFROST" if mat_kind == "permafrost" else ("HARDWARE SKID" if is_hw_run else "4.5 t DRY REGOLITH")
			if in_shift_transit:
				hauler_telemetry = "CON-HAUL-01 · %s (CHARGING RAIL <-> SITE)" % ("MOBILIZING" if shift_phase == "MOBILIZING" else "RETURNING TO CHARGING RAIL")
			elif h_state_name == "WAIT_LOAD":
				hauler_telemetry = "CON-HAUL-01 · LOADING %s (%d%%) -> %s" % [mat_disp, int(round(fill_frac * 100.0)), dest_label]
			elif h_state_name == "HAUL_LOADED" or h_state_name == "DOCK_SILO":
				var spd_mps: float = out_len / (WORK_CYCLE_BASE_SEC * 0.34)
				hauler_telemetry = "CON-HAUL-01 · HAULING %s (%.1f m/s) -> %s" % [mat_disp, spd_mps, dest_label]
			elif h_state_name == "DUMP_52DEG":
				hauler_telemetry = "CON-HAUL-01 · TIPPING %s (52 deg) AT %s" % [mat_disp, dest_label]
			elif h_state_name == "UNLOAD_FLATBED":
				hauler_telemetry = "CON-HAUL-01 · FLATBED OFFLOAD AT %s" % dest_label
			else:
				hauler_telemetry = "CON-HAUL-01 · RETURNING EMPTY -> NEXT LOAD DOCK"

			hauler_state = {
				"visible": true, "state": h_state_name, "route": route_tag, "material": mat_kind,
				"flatbed_mode": is_hw_run, "fill_frac": fill_frac,
				"dump_deg": dump_deg, "yaw": yaw_rad, "wheel_rot": wheel_rot,
				"pos": _hauler_rig.position,
			}

	# -----------------------------------------------------------------------
	# 4. REDUNDANT MATCHED IPEx EXCAVATOR PAIR (CON-EXC-01A & CON-EXC-01B)
	# Every meter directly serves Building Block 2 (H4-H6) or Mining Quarry Feedstock/Permafrost!
	# Zero-teleport hub-and-spoke closed loops + smooth shift ramps + exact hauler lockstep!
	# -----------------------------------------------------------------------
	var exc_a_state: Dictionary = {}
	var exc_b_state: Dictionary = {}
	var exc_a_tel: String = "CON-EXC-01A · STANDBY"
	var exc_b_tel: String = "CON-EXC-01B · STANDBY"

	if stage >= 6:
		exc_a_state = _apply_excavator_pose(_exc_a, false, Vector2.ZERO, 0.0, 9.2, -9.2, 0.0, 0.0, 0.0, 0.0, true, false, sol, "RETURNED_H1_YARD", -9999.0, "dry", false, anim_sec)
		exc_b_state = _apply_excavator_pose(_exc_b, true, EXC_B_STANDBY_XZ, 0.0, 9.2, -9.2, 0.0, 0.0, 0.0, 0.0, false, false, sol, "STANDBY_PARKED", -9999.0, "dry", false, anim_sec)
		exc_a_tel = "CON-EXC-01A · RETURNED TO H1 YARD"
		exc_b_tel = "CON-EXC-01B · STANDBY PARKED (WEST YARD)"
	elif night_recharge:
		exc_a_state = _apply_excavator_pose(_exc_a, true, CHARGE_BAY_EXC_A_XZ, 0.0, 9.2, -9.2, 0.0, 0.0, 0.0, 0.0, true, false, sol, "CHARGING_RAIL", -9999.0, "dry", false, anim_sec)
		exc_b_state = _apply_excavator_pose(_exc_b, true, CHARGE_BAY_EXC_B_XZ, 0.0, 9.2, -9.2, 0.0, 0.0, 0.0, 0.0, false, false, sol, "CHARGING_RAIL", -9999.0, "dry", false, anim_sec)
		exc_a_tel = "CON-EXC-01A · NIGHT RECHARGE (WEST YARD RAIL · 06:45 DEPLOY)"
		exc_b_tel = "CON-EXC-01B · NIGHT RECHARGE (WEST YARD RAIL · 06:45 DEPLOY)"
	elif stage == 0:
		# Pre-Sol 1 fallback only: parked cleanly at staging rail (never aimless North Street racing!)
		exc_a_state = _apply_excavator_pose(_exc_a, true, CHARGE_BAY_EXC_A_XZ, 0.0, 9.2, -9.2, 0.0, 0.0, 0.0, 0.0, true, false, sol, "PRE_LAUNCH_STANDBY", -9999.0, "dry", false, anim_sec)
		exc_b_state = _apply_excavator_pose(_exc_b, true, CHARGE_BAY_EXC_B_XZ, 0.0, 9.2, -9.2, 0.0, 0.0, 0.0, 0.0, false, false, sol, "PRE_LAUNCH_STANDBY", -9999.0, "dry", false, anim_sec)
		exc_a_tel = "CON-EXC-01A · PRE-LAUNCH CHECKOUT (READY FOR H4)"
		exc_b_tel = "CON-EXC-01B · PRE-LAUNCH CHECKOUT (READY FOR H4)"
	elif stage == 1:
		if crane_ext_hab >= 0 and crane_ext_phase == "EXCAVATOR_HOIST":
			# Stage 1B Final 2 Sols: Unit A on West Quarry Upper Dry Bench loading CON-HAUL-01 -> Topsoil Stockpile;
			# Unit B hoisted UP out of rampless pit by CON-ROOF-01!
			var ext_xz: Vector2 = HAB_CENTERS_XZ[crane_ext_hab]
			var q_res_a: Dictionary = _update_excavator_quarry_bench(_exc_a, true, sol, anim_sec, haul_cyc_idx, cyc_u, true, quarry_prog)
			exc_a_state = q_res_a["state"] as Dictionary
			exc_a_tel = str(q_res_a["telemetry"])
			var lift_u: float = clampf(crane_ext_u, 0.0, 1.0)
			var hoist_pos_xz: Vector2 = Vector2(ext_xz.x - 4.8, 25.4)
			var hoist_y: float = lerpf(PIT_FLOOR_MAX_WORLD_Y + 0.05, 1.65, _smoothstep01(minf(1.0, lift_u * 1.45)))
			if lift_u > 0.72:
				var slew_f: float = _smoothstep01((lift_u - 0.72) / 0.28)
				hoist_pos_xz = Vector2(ext_xz.x - 4.8, 25.4).lerp(Vector2(ext_xz.x - 10.2, 19.65), slew_f)
				hoist_y = lerpf(1.65, PAD_Y, _smoothstep01((slew_f - 0.55) / 0.45))
			exc_b_state = _apply_excavator_pose(
				_exc_b, true, hoist_pos_xz, 0.0,
				9.2, -9.2, 0.0, 0.0, 0.0, 0.0, false, false, sol, "CRANE_HOIST_EXTRACTION", hoist_y, "permafrost", false, anim_sec
			)
			exc_b_tel = "CON-EXC-01B · CRANE HOIST EXTRACTION FROM RAMPLESS %s PIT" % HAB_NAMES[crane_ext_hab]
		elif crane_ext_hab >= 0:
			# Stage 1B Sols -5..-2 (SPOIL_SKIP): Unit A redeployed to West Quarry; Unit B cuts ramp stub & pours into crane skip!
			var ext_xz2: Vector2 = HAB_CENTERS_XZ[crane_ext_hab]
			var q_res_a2: Dictionary = _update_excavator_quarry_bench(_exc_a, true, sol, anim_sec, haul_cyc_idx, cyc_u, false, quarry_prog)
			exc_a_state = q_res_a2["state"] as Dictionary
			exc_a_tel = str(q_res_a2["telemetry"])
			var skip_res_b: Dictionary = _update_excavator_ramp_stub_skip(_exc_b, ext_xz2, HAB_NAMES[crane_ext_hab], sol, anim_sec, haul_cyc_idx, cyc_u)
			exc_b_state = skip_res_b["state"] as Dictionary
			exc_b_tel = str(skip_res_b["telemetry"])
		else:
			# Stage 1A (Sol 1..25 Topsoil Strip) & Stage 1B (Sol 25..115 Permafrost Dig):
			# BOTH excavators cut stepped parallel lanes inside the active pit and alternate pouring directly into CON-HAUL-01!
			var pit_mat: String = "dry" if stage_code == "STAGE_1A_TOPSOIL_STRIP" else "permafrost"
			var pit_res_a: Dictionary = _update_excavator_pit_tandem(_exc_a, true, active_xz, active_hab_name, act_pit_y, haul_cyc_total, anim_sec, sol, pit_mat)
			var pit_res_b: Dictionary = _update_excavator_pit_tandem(_exc_b, false, active_xz, active_hab_name, act_pit_y, haul_cyc_total, anim_sec, sol, pit_mat)
			exc_a_state = pit_res_a["state"] as Dictionary
			exc_b_state = pit_res_b["state"] as Dictionary
			exc_a_tel = str(pit_res_a["telemetry"])
			exc_b_tel = str(pit_res_b["telemetry"])
	elif stage == 2:
		# Stage 1C (Sol 115..165 Rampless Dry Thermal Bed):
		#  - Unit A (LANCE fitted) grades stepped parallel E-W strips inside active rampless pit (ahead of CON-PRT-01 sintering!)
		#  - Unit B relocates TO DedicatedTopsoilStockpile (-49, +59) and pours directly into CON-HAUL-01 beside it (-52, +55.5)!
		var grade_hab_idx: int = 0 if sol < 120.0 else (1 if sol < 146.0 else 2)
		var grade_l: float = float(liners[grade_hab_idx])
		var grade_pit_y: float = lerpf(PIT_FLOOR_MAX_WORLD_Y, THERMAL_BED_TOP_WORLD_Y, maxf(0.05, grade_l))
		var gr_res_a: Dictionary = _update_excavator_pit_grader(_exc_a, HAB_CENTERS_XZ[grade_hab_idx], HAB_NAMES[grade_hab_idx], grade_pit_y, haul_cyc_total, anim_sec, sol)
		exc_a_state = gr_res_a["state"] as Dictionary
		exc_a_tel = str(gr_res_a["telemetry"])
		var sp_res_b: Dictionary = _update_excavator_stockpile_reclaim(_exc_b, sol, anim_sec, haul_cyc_idx, cyc_u)
		exc_b_state = sp_res_b["state"] as Dictionary
		exc_b_tel = str(sp_res_b["telemetry"])
	else:
		# Stages 2, 3 & 4 (Sol 165..555): Dual-Bench West Quarry with Strict 1:1 Material Matching!
		#  - Unit A (Upper Dry Bench) loads dry runs ONLY; otherwise pours onto North Quarry Windrow!
		#  - Unit B (Lower Permafrost Bench) loads ISRU-ICE-01 runs ONLY; otherwise pours onto South Quarry Windrow!
		var q_loader: String = str(quarry_dispatch["loader"])
		var q_res_a3: Dictionary = _update_excavator_quarry_bench(_exc_a, true, sol, anim_sec, haul_cyc_idx, cyc_u, q_loader == "A", quarry_prog)
		var q_res_b3: Dictionary = _update_excavator_quarry_bench(_exc_b, false, sol, anim_sec, haul_cyc_idx, cyc_u, q_loader == "B", quarry_prog)
		exc_a_state = q_res_a3["state"] as Dictionary
		exc_b_state = q_res_b3["state"] as Dictionary
		exc_a_tel = str(q_res_a3["telemetry"])
		exc_b_tel = str(q_res_b3["telemetry"])

	# Smooth 15-min morning undock (06:45-07:00) & evening dock (17:15-17:30) transit ramp for BOTH excavators -> ZERO shift teleports!
	if in_shift_transit and stage >= 1 and stage <= 5:
		var a_pos: Vector3 = exc_a_state.get("pos", Vector3(CHARGE_BAY_EXC_A_XZ.x, PAD_Y, CHARGE_BAY_EXC_A_XZ.y)) as Vector3
		var a_yaw: float = float(exc_a_state.get("yaw", 0.0))
		var tr_a: Dictionary = _eval_shift_corridor(CHARGE_BAY_EXC_A_XZ, Vector2(a_pos.x, a_pos.z), a_pos.y, a_yaw, shift_blend)
		var sh_tag: String = "SHIFT_MOBILIZE" if shift_phase == "MOBILIZING" else "SHIFT_DEMOBILIZE"
		exc_a_state = _apply_excavator_pose(
			_exc_a, true, tr_a["pos_xz"] as Vector2, float(tr_a["yaw"]),
			9.2, -9.2, 0.0, 0.0, float(tr_a["dist_m"]) / EXCAVATOR_WHEEL_RADIUS, float(tr_a["steer_rad"]),
			bool(exc_a_state.get("lance_visible", false)), false, sol, sh_tag, float(tr_a["y"]), "dry", false, anim_sec
		)
		exc_a_tel = "CON-EXC-01A · %s (CHARGING RAIL <-> SITE)" % ("MOBILIZING" if shift_phase == "MOBILIZING" else "RETURNING TO CHARGING RAIL")

		if str(exc_b_state.get("state", "")) != "CRANE_HOIST_EXTRACTION":
			var b_pos: Vector3 = exc_b_state.get("pos", Vector3(CHARGE_BAY_EXC_B_XZ.x, PAD_Y, CHARGE_BAY_EXC_B_XZ.y)) as Vector3
			var b_yaw: float = float(exc_b_state.get("yaw", 0.0))
			var tr_b: Dictionary = _eval_shift_corridor(CHARGE_BAY_EXC_B_XZ, Vector2(b_pos.x, b_pos.z), b_pos.y, b_yaw, shift_blend)
			exc_b_state = _apply_excavator_pose(
				_exc_b, true, tr_b["pos_xz"] as Vector2, float(tr_b["yaw"]),
				9.2, -9.2, 0.0, 0.0, float(tr_b["dist_m"]) / EXCAVATOR_WHEEL_RADIUS, float(tr_b["steer_rad"]),
				false, false, sol, sh_tag, float(tr_b["y"]), "dry", false, anim_sec
			)
			exc_b_tel = "CON-EXC-01B · %s (CHARGING RAIL <-> SITE)" % ("MOBILIZING" if shift_phase == "MOBILIZING" else "RETURNING TO CHARGING RAIL")

	# -----------------------------------------------------------------------
	# 5. NASA LaRC LSMS FOLDING ARTICULATED TRUSS CRANE (CON-ROOF-01 + CON-ROOF-02!)
	# Multi-stage duty:
	#   - Stage 1B (last 5 sols/pit): Short-Radius Heavy-Lift Ramp Skip & CON-EXC-01B Hoist Extraction!
	#   - Stage 1C: Rampless Pit Support (lowering/hoisting CON-EXC-01A)
	#   - Stage 2 (Sol 165..295): Lowering CON-BOR-01, Steel Doorframes, MEP/UPS Skids & Ship Stairs!
	#   - Stage 3 (opening 10 sols/hab): Heavy-Lift South Titanium Airlock Shell Picks!
	#   - Stage 4 (Sol 435..555): 1:1 Curved CHAPEA Vaulted Roof Panel Hoisting!
	#   - Night & Standby: Folded flat Mode A in Rotated E-W Charging Rail Bay 0 (-60.3, +12.5)!
	# -----------------------------------------------------------------------
	var crane_state: Dictionary = {"visible": false, "mode": "STOWED", "state": "PARKED", "deployed": false}
	_hide_crane_aux_payloads()
	if _crane_rig != null:
		_crane_rig.visible = true
		var in_s4_transit: bool = false
		var transit_pts: Array[Vector2] = []
		var transit_u: float = 0.0

		if stage == 5:
			if sol < 436.5:
				in_s4_transit = true
				transit_u = _smoothstep01((sol - 435.0) / 1.5)
				transit_pts = [CRANE_STOWED_XZ, Vector2(-48.0, WEST_BLVD_Z), Vector2(HAB_CENTERS_XZ[0].x - 9.5, WEST_BLVD_Z)]
			elif sol >= 475.0 and sol < 476.5:
				in_s4_transit = true
				transit_u = _smoothstep01((sol - 475.0) / 1.5)
				transit_pts = [Vector2(HAB_CENTERS_XZ[0].x + 9.5, WEST_BLVD_Z), Vector2(HAB_CENTERS_XZ[1].x - 9.5, WEST_BLVD_Z)]
			elif sol >= 515.0 and sol < 516.5:
				in_s4_transit = true
				transit_u = _smoothstep01((sol - 515.0) / 1.5)
				transit_pts = [Vector2(HAB_CENTERS_XZ[1].x + 9.5, WEST_BLVD_Z), Vector2(HAB_CENTERS_XZ[2].x - 9.5, WEST_BLVD_Z)]
			elif sol >= 550.5:
				in_s4_transit = true
				transit_u = _smoothstep01((sol - 550.5) / 4.5)
				transit_pts = [Vector2(HAB_CENTERS_XZ[2].x + 9.5, WEST_BLVD_Z), Vector2(-48.0, WEST_BLVD_Z), CRANE_STOWED_XZ]

		# Detect Stage 3 Airlock Pick Window (opening 10 sols of each hab's Stage 3 living print!)
		var s3_airlock_hab: int = -1
		if stage == 4:
			if sol < 305.0:
				s3_airlock_hab = 0
			elif sol >= 342.0 and sol < 352.0:
				s3_airlock_hab = 1
			elif sol >= 388.0 and sol < 398.0:
				s3_airlock_hab = 2

		if night_recharge:
			_set_crane_mode(false)
			_crane_rig.position = Vector3(CHARGE_BAY_CRANE_XZ.x, _sample_ground(CHARGE_BAY_CRANE_XZ.x, CHARGE_BAY_CRANE_XZ.y), CHARGE_BAY_CRANE_XZ.y)
			_crane_rig.rotation.y = 0.0
			if _crane_slewing != null:
				_crane_slewing.rotation.y = 0.0
			if _crane_payload != null:
				_crane_payload.visible = false
			if _crane_staging_panel != null:
				_crane_staging_panel.visible = false
			if _crane_strobe != null:
				_crane_strobe.visible = true
				_crane_strobe.scale = Vector3.ONE * lerpf(0.75, 1.12, 0.5 + 0.5 * sin(sol * 1400.0))
			crane_state = {
				"visible": true, "mode": "MODE_A_STOWED_CHARGING", "state": "CHARGING_RAIL",
				"deployed": false, "slewing_yaw": 0.0, "payload_visible": false,
				"wheel_rot": 0.0, "pos": _crane_rig.position,
			}
		elif stage == 1 and crane_ext_hab >= 0:
			# Stage 1B Final 5 Sols: Short-Radius Heavy-Lift Mode on SW Pit Rim!
			_set_crane_mode(true)
			var ext_c: Vector2 = HAB_CENTERS_XZ[crane_ext_hab]
			var rim_xz := Vector2(ext_c.x - 4.8, 19.65)
			_crane_rig.position = Vector3(rim_xz.x, _sample_ground(rim_xz.x, rim_xz.y), rim_xz.y)
			_crane_rig.rotation.y = 0.0
			if _crane_payload != null:
				_crane_payload.visible = false
			if _crane_staging_panel != null:
				_crane_staging_panel.visible = false
			var slew_y: float = 0.0
			var sp_off_y: float = 0.0
			var c_mode_s: String = "HEAVY_LIFT_SPOIL_SKIP"
			if crane_ext_phase == "EXCAVATOR_HOIST":
				c_mode_s = "HOIST_CON_EXC_01B"
				var lu_e: float = clampf(crane_ext_u, 0.0, 1.0)
				slew_y = 0.0 if lu_e <= 0.65 else lerpf(0.0, -1.35, _smoothstep01((lu_e - 0.65) / 0.35))
				sp_off_y = lerpf(-3.8, 1.4, _smoothstep01(minf(1.0, lu_e * 1.6)))
				if lu_e > 0.82:
					sp_off_y = lerpf(1.4, -1.1, _smoothstep01((lu_e - 0.82) / 0.18))
				if _crane_exc_bridle != null:
					_crane_exc_bridle.visible = true
			else:
				# Synchronized 1:1 on shared cyc_u with CON-EXC-01B (high-pour into skip at 0.80..0.94)
				# and CON-HAUL-01 waiting at (hx - 11.4, 20.85) (fills 0 -> 1 directly beneath skip at 0.07..0.19)!
				if cyc_u < 0.07:
					var f_sw: float = _smoothstep01(cyc_u / 0.07)
					slew_y = lerpf(0.0, -1.25, f_sw)
					sp_off_y = lerpf(-2.0, 1.4, f_sw)
				elif cyc_u < 0.19:
					slew_y = -1.25
					sp_off_y = 1.4
				elif cyc_u < 0.55:
					var f_ret: float = _smoothstep01((cyc_u - 0.19) / 0.36)
					slew_y = lerpf(-1.25, 0.0, minf(1.0, f_ret * 1.5))
					sp_off_y = lerpf(1.4, -4.0, _smoothstep01((f_ret - 0.30) / 0.70))
				elif cyc_u < 0.96:
					slew_y = 0.0
					sp_off_y = -4.0
				else:
					var f_hoist: float = _smoothstep01((cyc_u - 0.96) / 0.04)
					slew_y = 0.0
					sp_off_y = lerpf(-4.0, -2.0, f_hoist)
				if _crane_spoil_skip != null:
					_crane_spoil_skip.visible = true
			if _crane_slewing != null:
				_crane_slewing.rotation.y = slew_y
			if _crane_spreader != null and _crane_deployed_defaults.has("HookSpreader"):
				var base_sp_e: Vector3 = (_crane_deployed_defaults["HookSpreader"] as Dictionary)["pos"] as Vector3
				_crane_spreader.position = base_sp_e + Vector3(0.0, sp_off_y, 0.0)
			# Lock CON-EXC-01B millimeter-perfect directly beneath the 4-leg hoist bridle during extraction!
			if crane_ext_phase == "EXCAVATOR_HOIST" and _crane_payload_sock != null:
				var sock_gp: Vector3 = _crane_payload_sock.global_position if _crane_rig.is_inside_tree() else (_crane_rig.position + Vector3(sin(slew_y) * 9.0, 5.2 + sp_off_y, cos(slew_y) * 9.0))
				if _crane_rig.is_inside_tree():
					_crane_rig.force_update_transform()
					if _crane_slewing != null:
						_crane_slewing.force_update_transform()
					if _crane_spreader != null:
						_crane_spreader.force_update_transform()
					_crane_payload_sock.force_update_transform()
					sock_gp = _crane_payload_sock.global_position
				var hooked_y: float = maxf(PIT_FLOOR_MAX_WORLD_Y + 0.05, sock_gp.y - 2.38)
				exc_b_state = _apply_excavator_pose(
					_exc_b, true, Vector2(sock_gp.x, sock_gp.z), slew_y,
					9.2, -9.2, 0.0, 0.0, 0.0, 0.0, false, false, sol, "CRANE_HOIST_EXTRACTION", hooked_y
				)
			if _crane_strobe != null:
				_crane_strobe.visible = true
				_crane_strobe.scale = Vector3.ONE * lerpf(0.72, 1.28, 0.5 + 0.5 * sin(sol * 3000.0))
			crane_state = {
				"visible": true, "mode": "MODE_B_HEAVY_LIFT", "state": c_mode_s,
				"deployed": true, "slewing_yaw": slew_y, "payload_visible": true,
				"wheel_rot": 0.0, "pos": _crane_rig.position,
			}
		elif stage == 3 or s3_airlock_hab >= 0:
			# Stage 2 (Sol 165..295): Lowering CON-BOR-01, Steel Doorframes, MEP/UPS Skids & Ship Stairs into Block 2 Pits!
			# Stage 3 (Opening 10 sols/hab): Heavy-Lift South Titanium Airlock Shell Picks!
			_set_crane_mode(true)
			var hw_hab: int = s3_airlock_hab if s3_airlock_hab >= 0 else active_idx
			var hw_xz := Vector2(HAB_CENTERS_XZ[hw_hab].x, 19.65)
			_crane_rig.position = Vector3(hw_xz.x, _sample_ground(hw_xz.x, hw_xz.y), hw_xz.y)
			_crane_rig.rotation.y = 0.0
			if _crane_payload != null:
				_crane_payload.visible = false
			if _crane_staging_panel != null:
				_crane_staging_panel.visible = false
			var hw_key: String = "airlock"
			var hw_step_tag: String = "LOWER_SOUTH_AIRLOCK"
			if stage == 3:
				if sol < 220.0:
					hw_key = "borer"
					hw_step_tag = "LOWER_BORER_AND_FRAMES"
				elif sol < 260.0:
					hw_key = "mep"
					hw_step_tag = "LOWER_MEP_UPS_SKID"
				else:
					hw_key = "stairs"
					hw_step_tag = "LOWER_SHIP_STAIRS_DECK"
			var hw_u: float = fposmod(sol * CRANE_HOIST_FREQ * 0.75, 1.0)
			var hw_slew: float = lerpf(-1.35, 0.0, _smoothstep01(clampf(hw_u / 0.45, 0.0, 1.0)))
			var hw_y_off: float = lerpf(1.4, -2.6 if stage == 3 else -0.4, _smoothstep01(clampf((hw_u - 0.45) / 0.35, 0.0, 1.0)))
			if hw_u > 0.80:
				hw_slew = lerpf(0.0, -1.35, _smoothstep01((hw_u - 0.80) / 0.20))
				hw_y_off = 1.4
			var show_hw: bool = (hw_u < 0.80)
			if _crane_hw_payloads.has(hw_key):
				(_crane_hw_payloads[hw_key] as Node3D).visible = show_hw
			if _crane_slewing != null:
				_crane_slewing.rotation.y = hw_slew
			if _crane_spreader != null and _crane_deployed_defaults.has("HookSpreader"):
				var base_sp_h: Vector3 = (_crane_deployed_defaults["HookSpreader"] as Dictionary)["pos"] as Vector3
				_crane_spreader.position = base_sp_h + Vector3(0.0, hw_y_off, 0.0)
			if _crane_strobe != null:
				_crane_strobe.visible = true
				_crane_strobe.scale = Vector3.ONE * lerpf(0.72, 1.28, 0.5 + 0.5 * sin(sol * 3000.0))
			crane_state = {
				"visible": true, "mode": "MODE_B_HARDWARE_LOWER", "state": hw_step_tag,
				"hardware_key": hw_key, "deployed": true, "slewing_yaw": hw_slew,
				"payload_visible": show_hw, "wheel_rot": 0.0, "pos": _crane_rig.position,
			}
		elif stage == 5 and in_s4_transit:
			_set_crane_mode(false)
			var c_ev: Dictionary = _eval_smooth_path(transit_pts, 2.0, transit_u)
			var c_xz: Vector2 = c_ev["pos"] as Vector2
			_crane_rig.position = Vector3(c_xz.x, _sample_ground(c_xz.x, c_xz.y), c_xz.y)
			_crane_rig.rotation.y = float(c_ev["yaw"])
			if _crane_slewing != null:
				_crane_slewing.rotation.y = 0.0
			if _crane_payload != null:
				_crane_payload.visible = false
			if _crane_staging_panel != null:
				_crane_staging_panel.visible = false
			if _crane_strobe != null:
				_crane_strobe.visible = true
				_crane_strobe.scale = Vector3.ONE * lerpf(0.72, 1.28, 0.5 + 0.5 * sin(sol * 3000.0))
			var cw_rot: float = float(c_ev["dist_m"]) / CRANE_WHEEL_RADIUS
			for cw in _crane_wheels:
				cw.rotation.x = cw_rot
			crane_state = {
				"visible": true, "mode": "MODE_A_STOWED_TRANSIT", "state": "TRANSIT_RELOCATE",
				"deployed": false, "slewing_yaw": 0.0, "payload_visible": false,
				"wheel_rot": cw_rot, "pos": _crane_rig.position,
			}
		elif stage == 5:
			_set_crane_mode(true)
			var installed_on_active: int = int(roof_panels[active_idx])
			var target_panel_idx: int = clampi(installed_on_active, 0, ROOF_PANELS_PER_HAB - 1)
			_apply_crane_curved_panel_mesh(target_panel_idx)
			var sb_ref: Node = _resolve_site_builder()
			var crane_x: float = active_xz.x
			if sb_ref != null and sb_ref.has_method("get_block2_roof_panel_world_x"):
				crane_x = float(sb_ref.call("get_block2_roof_panel_world_x", active_idx, target_panel_idx))
			else:
				var panel_w: float = (BLOCK2_HALF_W * 2.0) / float(ROOF_PANELS_PER_HAB)
				crane_x = active_xz.x - BLOCK2_HALF_W + (float(target_panel_idx) + 0.5) * panel_w
			var panel_local_x: float = crane_x - active_xz.x
			var crane_z: float = 20.6
			if absf(panel_local_x) < 4.9:
				crane_z = 17.4
			var crane_xz := Vector2(crane_x, crane_z)
			_crane_rig.position = Vector3(crane_xz.x, _sample_ground(crane_xz.x, crane_xz.y), crane_xz.y)
			_crane_rig.rotation.y = 0.0

			const PICK_YAW: float = -1.48
			const PLACE_YAW: float = 0.0
			var hoist_u: float = fposmod(sol * CRANE_HOIST_FREQ, 1.0)
			var slew_yaw: float = PICK_YAW
			var hoist_y_off: float = 1.6
			var carrying_panel: bool = false
			var c_step: String = "LOWER_PICK"

			if hoist_u < 0.15:
				c_step = "LOWER_PICK"
				slew_yaw = PICK_YAW
				hoist_y_off = lerpf(1.60, -1.85, _smoothstep01(hoist_u / 0.15))
			elif hoist_u < 0.28:
				c_step = "HOIST_UP"
				slew_yaw = PICK_YAW
				hoist_y_off = lerpf(-1.85, 2.05, _smoothstep01((hoist_u - 0.15) / 0.13))
				carrying_panel = true
			elif hoist_u < 0.56:
				c_step = "SLEW_TO_BAY"
				slew_yaw = lerpf(PICK_YAW, PLACE_YAW, _smoothstep01((hoist_u - 0.28) / 0.28))
				hoist_y_off = 2.05
				carrying_panel = true
			elif hoist_u < 0.72:
				c_step = "LOWER_SEAT"
				slew_yaw = PLACE_YAW
				hoist_y_off = lerpf(2.05, -0.35, _smoothstep01((hoist_u - 0.56) / 0.16))
				carrying_panel = true
			else:
				c_step = "RETURN_EMPTY"
				var f: float = _smoothstep01((hoist_u - 0.72) / 0.28)
				slew_yaw = lerpf(PLACE_YAW, PICK_YAW, f)
				hoist_y_off = lerpf(-0.35, 1.60, minf(1.0, f * 1.8))

			var has_remaining: bool = (installed_on_active < ROOF_PANELS_PER_HAB)
			var show_payload: bool = carrying_panel and has_remaining
			if _crane_slewing != null:
				_crane_slewing.rotation.y = slew_yaw
			if _crane_spreader != null and _crane_deployed_defaults.has("HookSpreader"):
				var base_sp_pos: Vector3 = (_crane_deployed_defaults["HookSpreader"] as Dictionary)["pos"] as Vector3
				_crane_spreader.position = base_sp_pos + Vector3(0.0, hoist_y_off, 0.0)
			if _crane_payload != null:
				_crane_payload.visible = show_payload
			if _crane_staging_panel != null:
				_crane_staging_panel.visible = (has_remaining and not show_payload)
				var pick_x: float = crane_xz.x + sin(PICK_YAW) * 9.0
				var pick_z: float = crane_xz.y + cos(PICK_YAW) * 9.0
				_crane_staging_panel.position = Vector3(pick_x, _sample_ground(pick_x, pick_z), pick_z)
				_crane_staging_panel.rotation.y = PICK_YAW
			if _crane_strobe != null:
				_crane_strobe.visible = true
				_crane_strobe.scale = Vector3.ONE * lerpf(0.72, 1.28, 0.5 + 0.5 * sin(sol * 3000.0))

			crane_state = {
				"visible": true, "mode": "MODE_B_DEPLOYED_HOIST", "state": c_step,
				"deployed": true, "slewing_yaw": slew_yaw, "payload_visible": show_payload,
				"target_panel_idx": target_panel_idx, "crane_world_x": crane_x,
				"wheel_rot": 0.0, "pos": _crane_rig.position,
			}
		else:
			_set_crane_mode(false)
			_crane_rig.position = Vector3(CRANE_STOWED_XZ.x, _sample_ground(CRANE_STOWED_XZ.x, CRANE_STOWED_XZ.y), CRANE_STOWED_XZ.y)
			_crane_rig.rotation.y = 0.0
			if _crane_slewing != null:
				_crane_slewing.rotation.y = 0.0
			if _crane_payload != null:
				_crane_payload.visible = false
			if _crane_staging_panel != null:
				_crane_staging_panel.visible = false
			if _crane_strobe != null:
				_crane_strobe.visible = false
			crane_state = {
				"visible": true, "mode": "MODE_A_STOWED_PARKED", "state": "STOWED_PARKED",
				"deployed": false, "slewing_yaw": 0.0, "payload_visible": false,
				"wheel_rot": 0.0, "pos": _crane_rig.position,
			}

	# Smooth shift transition for deployed crane during 06:45-07:00 & 17:15-17:30 -> zero shift snaps!
	if in_shift_transit and _crane_rig != null and bool(crane_state.get("deployed", false)):
		var c_wpos: Vector3 = crane_state.get("pos", Vector3(CHARGE_BAY_CRANE_XZ.x, PAD_Y, CHARGE_BAY_CRANE_XZ.y)) as Vector3
		var tr_c: Dictionary = _eval_shift_corridor(CHARGE_BAY_CRANE_XZ, Vector2(c_wpos.x, c_wpos.z), c_wpos.y, 0.0, shift_blend)
		_set_crane_mode(false)
		_hide_crane_aux_payloads()
		if _crane_payload != null:
			_crane_payload.visible = false
		if _crane_staging_panel != null:
			_crane_staging_panel.visible = false
		var tr_cxz: Vector2 = tr_c["pos_xz"] as Vector2
		_crane_rig.position = Vector3(tr_cxz.x, float(tr_c["y"]), tr_cxz.y)
		_crane_rig.rotation.y = float(tr_c["yaw"])
		var cw_rot_tr: float = float(tr_c["dist_m"]) / CRANE_WHEEL_RADIUS
		for cw in _crane_wheels:
			cw.rotation.x = cw_rot_tr
		crane_state["mode"] = "MODE_A_STOWED_TRANSIT"
		crane_state["state"] = "SHIFT_MOBILIZE" if shift_phase == "MOBILIZING" else "SHIFT_DEMOBILIZE"
		crane_state["deployed"] = false
		crane_state["payload_visible"] = false
		crane_state["pos"] = _crane_rig.position

	# Populate crisp reticle-hover telemetry for all construction vehicles (used by walk_camera.gd within ~15 m!)
	var crane_tel: String = "CON-ROOF-01 · %s" % str(crane_state.get("state", "STOWED"))
	var crane_st_name: String = str(crane_state.get("state", ""))
	if crane_st_name == "CHARGING_RAIL":
		crane_tel = "CON-ROOF-01 · NIGHT RECHARGE (WEST YARD RAIL · 06:45 DEPLOY)"
	elif crane_st_name == "HEAVY_LIFT_SPOIL_SKIP":
		crane_tel = "CON-ROOF-01 · HOISTING %s RAMP SPOIL SKIP -> CON-HAUL-01" % active_hab_name
	elif crane_st_name == "HOIST_CON_EXC_01B":
		crane_tel = "CON-ROOF-01 · HOISTING CON-EXC-01B FROM RAMPLESS %s PIT" % active_hab_name
	elif crane_st_name.begins_with("LOWER_"):
		crane_tel = "CON-ROOF-01 · LOWERING %s HARDWARE INTO %s" % [str(crane_state.get("hardware_key", "SKID")).to_upper(), active_hab_name]
	elif str(crane_state.get("mode", "")) == "MODE_B_DEPLOYED_HOIST":
		crane_tel = "CON-ROOF-01 · HOISTING %s CURVED ROOF PANEL %d/12" % [active_hab_name, int(crane_state.get("target_panel_idx", 0)) + 1]

	var gantry_tel: String = "CON-PRT-01 · %s (%s)" % [str(gantry_state.get("mode", "STOWED")), active_hab_name]
	if str(gantry_state.get("mode", "")) == "MICROWAVE_SINTER":
		gantry_tel = "CON-PRT-01 · MICROWAVE SINTERING %s DRY THERMAL BED" % active_hab_name
	elif str(gantry_state.get("mode", "")) == "LAVACRETE_PRINT":
		gantry_tel = "CON-PRT-01 · 3D PRINTING %s LAVACRETE SHELL (%.2f m)" % [active_hab_name, float(wall_heights[active_idx])]

	_vehicle_telemetry = {
		"exc_a": exc_a_tel,
		"exc_b": exc_b_tel,
		"hauler": hauler_telemetry,
		"crane": crane_tel,
		"gantry": gantry_tel,
	}

	last_machinery_state = {
		"solar_shift": "NIGHT_RECHARGE" if night_recharge else "DAY_SOLAR_WORK",
		"shift_phase": shift_phase,
		"shift_blend": shift_blend,
		"exc_a": exc_a_state,
		"exc_b": exc_b_state,
		"hauler": hauler_state,
		"gantry": gantry_state,
		"crane": crane_state,
	}


func _hide_crane_aux_payloads() -> void:
	if _crane_spoil_skip != null:
		_crane_spoil_skip.visible = false
	if _crane_exc_bridle != null:
		_crane_exc_bridle.visible = false
	for k in _crane_hw_payloads.keys():
		var nd: Node3D = _crane_hw_payloads[k] as Node3D
		if nd != null:
			nd.visible = false


func _update_work_lights_and_charging_rail(
	sol: float,
	stage: int,
	active_idx: int,
	is_work_shift: bool,
	is_night_lights: bool
) -> void:
	var charging_active: bool = (not is_work_shift and stage < 6)
	var charge_pulse: float = 0.65 + 0.35 * sin(sol * 2400.0)
	for li in range(_charge_leds.size()):
		var led: MeshInstance3D = _charge_leds[li]
		if charging_active:
			led.material_override = _mats["beacon_amber"]
			led.scale = Vector3.ONE * lerpf(0.82, 1.25, charge_pulse)
		else:
			led.material_override = _mats["beacon_green"]
			led.scale = Vector3.ONE

	for yl in _charge_yard_lights:
		var y_omni: OmniLight3D = yl["omni"] as OmniLight3D
		var y_lens: MeshInstance3D = yl["lens"] as MeshInstance3D
		if y_omni != null:
			y_omni.visible = is_night_lights
			y_omni.shadow_enabled = false
		if y_lens != null:
			y_lens.material_override = _mats["work_light_on"] if is_night_lights else _mats["work_light_off"]

	if _work_light_root == null:
		return
	var show_tripods: bool = (stage <= 7)
	_work_light_root.visible = show_tripods
	if not show_tripods:
		return
	var hx: float = HAB_CENTERS_XZ[active_idx].x
	var hz: float = BLOCK2_CENTER_Z
	var corners: Array[Vector2] = [
		Vector2(hx - 14.3, hz - 8.4),
		Vector2(hx + 14.3, hz - 8.4),
		Vector2(hx - 14.3, hz + 8.4),
		Vector2(hx + 14.3, hz + 8.4),
	]
	var yaws: Array[float] = [0.78, -0.78, 2.36, -2.36]
	for ti in range(mini(corners.size(), _work_light_tripods.size())):
		var td: Dictionary = _work_light_tripods[ti]
		var tr_root: Node3D = td["root"] as Node3D
		var omni: OmniLight3D = td["omni"] as OmniLight3D
		var lens_mi: MeshInstance3D = td["lens"] as MeshInstance3D
		var c2: Vector2 = corners[ti]
		tr_root.position = Vector3(c2.x, _sample_ground(c2.x, c2.y), c2.y)
		tr_root.rotation.y = yaws[ti]
		if omni != null:
			omni.visible = is_night_lights
			omni.shadow_enabled = false
		if lens_mi != null:
			lens_mi.material_override = _mats["work_light_on"] if is_night_lights else _mats["work_light_off"]


# ---------------------------------------------------------------------------
# STAGE 5 & STAGE 6 HUMAN CONSTRUCTION CREW INSIDE H4/H5/H6 (ZERO ROBOTS!)
# ---------------------------------------------------------------------------

func _get_hab_room_anchors(hab_idx: int) -> Dictionary:
	var sb: Node = _resolve_site_builder()
	if sb != null and sb.has_method("get_block2_hab_info"):
		return sb.call("get_block2_hab_info", hab_idx) as Dictionary
	var hx: float = HAB_CENTERS_XZ[hab_idx].x
	var hz: float = BLOCK2_CENTER_Z
	var to_w := func(lx: float, ly: float, lz: float) -> Vector3:
		return Vector3(hx - lx, ly, hz - lz)
	return {
		"name": HAB_NAMES[hab_idx],
		"airlock_ramp_toe": to_w.call(0.0, 0.02, 11.40),
		"airlock_outer": to_w.call(0.0, LIVING_FLOOR_WORLD_Y, 8.40),
		"airlock_entry": to_w.call(0.0, LIVING_FLOOR_WORLD_Y, 5.10),
		"common_center": to_w.call(0.0, LIVING_FLOOR_WORLD_Y, 3.00),
		"basement_spine": to_w.call(0.0, BASEMENT_FLOOR_WORLD_Y, 0.0),
		"furniture_rooms": {
			"berth1": to_w.call(-7.80, LIVING_FLOOR_WORLD_Y, -3.79),
			"berth2": to_w.call(-7.80, LIVING_FLOOR_WORLD_Y, -1.09),
			"berth3": to_w.call(7.80, LIVING_FLOOR_WORLD_Y, -3.79),
			"berth4": to_w.call(7.80, LIVING_FLOOR_WORLD_Y, -1.09),
			"hygiene": to_w.call(0.0, LIVING_FLOOR_WORLD_Y, -2.25),
			"galley_dining": to_w.call(6.50, LIVING_FLOOR_WORLD_Y, 3.30),
			"lounge": to_w.call(-7.20, LIVING_FLOOR_WORLD_Y, 3.40),
			"basement_benches": to_w.call(4.50, BASEMENT_FLOOR_WORLD_Y, -2.95),
		},
	}


func _update_interior_human_crew(
	sol: float,
	stage: int,
	active_idx: int,
	dust_clean: Array,
	furn_counts: Array
) -> void:
	var active_cleanout: bool = (stage == 6)
	var active_fitout: bool = (stage == 7)
	var crew_active: bool = (active_cleanout or active_fitout)

	if _interior_crew_root == null:
		last_crew_state = {"active": false, "mode": "NONE", "hab": "", "workers": []}
		return

	_interior_crew_root.visible = crew_active
	if not crew_active:
		for w_off in _interior_workers:
			var bm_off: GPUParticles3D = w_off.get("broom_motes") as GPUParticles3D
			if bm_off != null:
				bm_off.emitting = false
		last_crew_state = {"active": false, "mode": "NONE", "hab": "", "workers": []}
		return

	var hx: float = HAB_CENTERS_XZ[active_idx].x
	var info: Dictionary = _get_hab_room_anchors(active_idx)
	var common_p: Vector3 = info.get("common_center", Vector3(hx, LIVING_FLOOR_WORLD_Y, 27.0)) as Vector3
	var bsmt_p: Vector3 = info.get("basement_spine", Vector3(hx, BASEMENT_FLOOR_WORLD_Y, 30.0)) as Vector3
	var airlock_outer_p: Vector3 = info.get("airlock_outer", Vector3(hx, LIVING_FLOOR_WORLD_Y, 21.60)) as Vector3
	var airlock_toe_p: Vector3 = info.get("airlock_ramp_toe", Vector3(hx, 0.02, 18.60)) as Vector3
	var ext_pallet_p: Vector3 = airlock_toe_p + Vector3(2.15, 0.0, -0.45)
	var rooms: Dictionary = info.get("furniture_rooms", {}) as Dictionary
	var galley_p: Vector3 = rooms.get("galley_dining", common_p + Vector3(-6.5, 0.0, -0.3)) as Vector3
	var berth1_p: Vector3 = rooms.get("berth1", Vector3(hx + 7.8, LIVING_FLOOR_WORLD_Y, 33.79)) as Vector3
	var berth2_p: Vector3 = rooms.get("berth2", Vector3(hx + 7.8, LIVING_FLOOR_WORLD_Y, 31.09)) as Vector3
	var bsmt_bench_p: Vector3 = rooms.get("basement_benches", bsmt_p + Vector3(-4.5, 0.0, 2.95)) as Vector3

	var worker_summaries: Array = []
	var phase_t: float = sol * CREW_SWEEP_FREQ

	# 4 spatially distinct zones (guaranteed >= 4.2 m pairwise spacing -> ZERO overlapping labels!):
	#   wi == 0 (Nadya):      Common Hall & Galley (Living Deck)
	#   wi == 1 (Mateo):      Downstairs Basement Spine (y = -2.68 m)
	#   wi == 2 (Cal):        Private Bedroom Berth 1 / Berth 2 (Living Deck NW)
	#   wi == 3 (Dr. Samira): Exterior South-Airlock Unloading Pallet <-> Airlock Outer Landing
	for wi in range(_interior_workers.size()):
		var w: Dictionary = _interior_workers[wi]
		var w_root: Node3D = w["root"] as Node3D
		var broom: Node3D = w["broom"] as Node3D
		var vac: Node3D = w["vac"] as Node3D
		var vac_canister: Node3D = w["vac_canister"] as Node3D
		var carry_box: Node3D = w["carry_box"] as Node3D
		var arms: Node3D = w["arms"] as Node3D
		var lbl: Label3D = w["label"] as Label3D
		var broom_motes: GPUParticles3D = w.get("broom_motes") as GPUParticles3D
		var wname: String = str(w["name"])
		var use_broom: bool = bool(w["has_broom"])

		var pos: Vector3 = common_p
		var yaw: float = 0.0
		var task_str: String = ""
		var tool_str: String = "broom"
		var zone_str: String = "common_galley"

		if active_cleanout:
			var sweep_s: float = sin(phase_t * TAU + float(wi) * 1.45)
			var step_s: float = sin(phase_t * 0.45 * TAU + float(wi) * 1.1)
			if wi == 0:
				# Nadya: Push-broom sweeping Common Hall / Galley floor
				broom.visible = true
				vac.visible = false
				vac_canister.visible = false
				carry_box.visible = false
				arms.rotation_degrees = Vector3(-16.0 + sweep_s * 14.0, sweep_s * 18.0, 0.0)
				pos = common_p.lerp(galley_p, 0.46) + Vector3(step_s * 0.85, 0.0, cos(phase_t * 0.45 * TAU) * 0.30)
				yaw = 0.45 + sweep_s * 0.25
				task_str = "Sweeping Common/Galley (%s)" % HAB_NAMES[active_idx]
				tool_str = "broom"
				zone_str = "common_galley"
			elif wi == 1:
				# Mateo: Wheeled HEPA shop-vac clearing Basement Spine (downstairs y = -2.68 m!)
				broom.visible = false
				vac.visible = true
				vac_canister.visible = true
				carry_box.visible = false
				arms.rotation_degrees = Vector3(-16.0 + sweep_s * 12.0, sweep_s * 15.0, 0.0)
				pos = bsmt_p + Vector3(step_s * 2.5, 0.0, 0.25)
				yaw = 1.57 if cos(phase_t * 0.45 * TAU + float(wi) * 1.1) >= 0.0 else -1.57
				vac_canister.position = Vector3(0.55, 0.0, 0.52)
				vac_canister.rotation.y = -0.25
				task_str = "Basement HEPA Vac (%s)" % HAB_NAMES[active_idx]
				tool_str = "hepa_vac"
				zone_str = "basement_spine"
			elif wi == 2:
				# Cal: Push-broom sweeping Private Bedroom Berth 1 / Berth 2
				broom.visible = true
				vac.visible = false
				vac_canister.visible = false
				carry_box.visible = false
				arms.rotation_degrees = Vector3(-16.0 + sweep_s * 14.0, sweep_s * 18.0, 0.0)
				var b_mid: Vector3 = berth1_p.lerp(berth2_p, 0.35)
				pos = Vector3(b_mid.x - 0.45 + step_s * 0.55, LIVING_FLOOR_WORLD_Y, b_mid.z + cos(phase_t * 0.45 * TAU) * 0.35)
				yaw = 1.05 + sweep_s * 0.22
				task_str = "Sweeping Berths (%s)" % HAB_NAMES[active_idx]
				tool_str = "broom"
				zone_str = "private_berth"
			else:
				# Dr. Samira: Hauling sealed HEPA dust-disposal bags out South Airlock ramp to Exterior Staging Pallet!
				broom.visible = false
				vac.visible = false
				vac_canister.visible = false
				carry_box.visible = true
				arms.rotation_degrees = Vector3(-42.0, 0.0, 0.0)
				var walk_u: float = 0.5 - 0.5 * cos(phase_t * 0.35 * TAU + 1.2)
				var dst_al: Vector3 = airlock_outer_p + Vector3(0.0, 0.0, -0.35)
				pos = ext_pallet_p.lerp(dst_al, walk_u)
				var dv_s: Vector3 = (dst_al - ext_pallet_p) if sin(phase_t * 0.35 * TAU + 1.2) >= 0.0 else (ext_pallet_p - dst_al)
				yaw = atan2(-dv_s.x, -dv_s.z)
				task_str = "Hauling Dust Bags (%s Airlock)" % HAB_NAMES[active_idx]
				tool_str = "dust_disposal_bag"
				zone_str = "south_airlock_pallet"
		else:
			# Stage 6: 4 human crew spread across 4 distinct zones hand-installing bare furniture!
			broom.visible = false
			vac.visible = false
			vac_canister.visible = false
			carry_box.visible = true
			arms.rotation_degrees = Vector3(-42.0, 0.0, 0.0)
			tool_str = "flatpack_box"
			var walk_u: float = 0.5 - 0.5 * cos(phase_t * 0.35 * TAU + float(wi) * 1.9)
			var fwd: bool = sin(phase_t * 0.35 * TAU + float(wi) * 1.9) >= 0.0
			var p_from: Vector3 = common_p
			var p_to: Vector3 = galley_p
			if wi == 0:
				p_from = common_p + Vector3(-1.4, 0.0, -0.35)
				p_to = galley_p + Vector3(1.1, 0.0, -0.15)
				task_str = "Hand-Fitting Galley (%s)" % HAB_NAMES[active_idx]
				zone_str = "common_galley"
			elif wi == 1:
				p_from = bsmt_p + Vector3(-1.2, 0.0, 0.0)
				p_to = bsmt_bench_p
				task_str = "Fitting Basement Benches (%s)" % HAB_NAMES[active_idx]
				zone_str = "basement_spine"
			elif wi == 2:
				p_from = berth2_p + Vector3(-0.4, 0.0, 0.0)
				p_to = berth1_p + Vector3(-0.4, 0.0, -0.2)
				task_str = "Assembling Berth 1/2 (%s)" % HAB_NAMES[active_idx]
				zone_str = "private_berth"
			else:
				p_from = ext_pallet_p
				p_to = airlock_outer_p + Vector3(0.0, 0.0, -0.35)
				task_str = "Unloading Airlock Pallet (%s)" % HAB_NAMES[active_idx]
				zone_str = "south_airlock_pallet"
			pos = p_from.lerp(p_to, walk_u)
			var dv: Vector3 = (p_to - p_from) if fwd else (p_from - p_to)
			if dv.length_squared() > 0.01:
				yaw = atan2(-dv.x, -dv.z)

		if broom_motes != null:
			broom_motes.emitting = (active_cleanout and broom.visible)

		w_root.position = pos
		w_root.rotation.y = yaw
		lbl.text = "%s\n%s" % [wname, task_str]
		worker_summaries.append({
			"name": wname,
			"task": task_str,
			"tool": tool_str,
			"zone": zone_str,
			"pos": pos,
		})

	last_crew_state = {
		"active": true,
		"mode": "DUST_CLEANOUT" if active_cleanout else "FURNITURE_FITOUT",
		"hab": HAB_NAMES[active_idx],
		"hab_idx": active_idx,
		"dust_cleanout": float(dust_clean[active_idx]),
		"installed_furniture": int(furn_counts[active_idx]),
		"workers": worker_summaries,
	}


func _update_excavator_pit_tandem(
	exc: Dictionary,
	is_unit_a: bool,
	active_xz: Vector2,
	hab_name: String,
	pit_y: float,
	cyc_total: float,
	anim_sec: float,
	sol: float,
	material_kind: String
) -> Dictionary:
	## Zero-teleport 2-cycle super-period tandem pit excavation (Stage 1A Topsoil & Stage 1B Permafrost):
	##  - Unit A (North Cut Zone z=33.4/34.7, hub hx+8.6,31.6) & Unit B (Center Cut Zone z=29.0/30.2, hub hx+1.0,29.0)
	##  - Guaranteed >= 3.2 m center-to-center separation at all phases; 0.000 m wrap jump across cycles & lane steps!
	##  - Alternates high-pouring directly into waiting CON-HAUL-01 at (hx+3.5, 25.0) during u in [0.07..0.19]!
	var phase_shift: float = 0.0 if is_unit_a else 1.0
	var super_tot: float = cyc_total + phase_shift
	var super_idx: int = int(floor(super_tot * 0.5))
	var u2: float = fposmod(super_tot, 2.0)

	var hx: float = active_xz.x
	var pour_xz := Vector2(hx + 3.5, 27.68) # 2.68 m standoff: tires clear hauler fender, raised drum overhangs bed!
	var pour_yaw: float = PI

	var stage_xz: Vector2 = Vector2(hx + 8.6, 31.8) if is_unit_a else Vector2(hx + 0.5, 29.5)
	var app_pts: Array[Vector2] = []
	var bak_pts: Array[Vector2] = []
	if is_unit_a:
		app_pts = [stage_xz, Vector2(hx + 8.6, 27.68), pour_xz]
		bak_pts = [pour_xz, Vector2(hx + 8.6, 27.68), stage_xz]
	else:
		app_pts = [stage_xz, Vector2(hx + 3.5, 29.5), pour_xz]
		bak_pts = [pour_xz, Vector2(hx + 3.5, 29.5), stage_xz]

	var flip_order: bool = (super_idx % 2 == 1)
	var z_a: float = (34.8 if flip_order else 33.6) if is_unit_a else (30.4 if flip_order else 29.4)
	var z_b: float = (33.6 if flip_order else 34.8) if is_unit_a else (29.4 if flip_order else 30.4)
	var cut_pts: Array[Vector2] = []
	if is_unit_a:
		# 4-leg stepped S-cut (~66.2 m across 150 s = 0.44 m/s cutting speed!)
		cut_pts = [
			Vector2(hx + 8.6, z_a), Vector2(hx - 9.0, z_a),
			Vector2(hx - 9.0, z_b), Vector2(hx + 8.6, z_b),
			Vector2(hx + 8.6, z_a), Vector2(hx - 9.0, z_a),
			Vector2(hx - 9.0, z_b), Vector2(hx + 4.0, z_b),
		]
	else:
		# 6-leg stepped S-cut inside West/Center pit x in [hx-9.8 .. hx+0.5] (~66.8 m across 150 s = 0.445 m/s,
		# guaranteed >= 3.20 m clear of Unit A & >= 3.58 m clear of pour_xz (hx+3.5, 27.45) at ALL phases!)
		cut_pts = [
			Vector2(hx - 9.8, z_a), Vector2(hx + 0.5, z_a),
			Vector2(hx + 0.5, z_b), Vector2(hx - 9.8, z_b),
			Vector2(hx - 9.8, z_a), Vector2(hx + 0.5, z_a),
			Vector2(hx + 0.5, z_b), Vector2(hx - 9.8, z_b),
			Vector2(hx - 9.8, z_a), Vector2(hx + 0.5, z_a),
			Vector2(hx + 0.5, z_b), Vector2(hx - 9.8, z_b),
		]
	var tr_out_pts: Array[Vector2] = [stage_xz, cut_pts[0]]
	var tr_in_pts: Array[Vector2] = [cut_pts[cut_pts.size() - 1], stage_xz]

	var base_dist: float = float(super_idx) * 95.0
	var pos_xz: Vector2 = stage_xz
	var yaw_rad: float = pour_yaw
	var front_arm: float = 9.2
	var rear_arm: float = -9.2
	var front_drum: float = 0.0
	var rear_drum: float = 0.0
	var drums_spin: bool = false
	var dist_m: float = base_dist
	var steer_rad: float = 0.0
	var pour_on: bool = false

	var is_ice: bool = (material_kind == "permafrost")
	var unit_id: String = "CON-EXC-01A" if is_unit_a else "CON-EXC-01B"
	var mat_word: String = "PERMAFROST" if is_ice else "TOPSOIL"
	var cut_state_tag: String = "EXCAVATE_PERMAFROST_PIT" if is_ice else "STRIP_PIT_TOPSOIL"
	var st_name: String = cut_state_tag
	var lane_num: int = (1 if is_unit_a else 3) + (super_idx % 2)
	var tel: String = ""

	if u2 < 0.07:
		st_name = "PIT_APPROACH_POUR"
		var f: float = _smoothstep01(u2 / 0.07)
		var ev: Dictionary = _eval_smooth_path(app_pts, 1.1, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = _lerp_angle_shortest(float(ev["yaw"]), pour_yaw, _smoothstep01((f - 0.65) / 0.35))
		dist_m = base_dist + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		front_arm = lerpf(9.2, -68.0, _smoothstep01((f - 0.50) / 0.50))
		tel = "%s · APPROACHING CON-HAUL-01 (%s %s)" % [unit_id, hab_name, mat_word]
	elif u2 < 0.19:
		st_name = "PIT_HIGH_POUR_LOAD"
		pos_xz = pour_xz
		yaw_rad = pour_yaw
		front_arm = -68.0
		front_drum = -anim_sec * 3.2
		drums_spin = true
		pour_on = true
		dist_m = base_dist + 9.0
		tel = "%s · HIGH-POUR %s -> CON-HAUL-01 (%s PIT)" % [unit_id, mat_word, hab_name]
	elif u2 < 0.26:
		st_name = "PIT_BACKOFF_POUR"
		var f: float = _smoothstep01((u2 - 0.19) / 0.07)
		var ev: Dictionary = _eval_smooth_path(bak_pts, 1.1, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 9.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		front_arm = lerpf(-68.0, 9.2, minf(1.0, f * 1.8))
		tel = "%s · CLEARING LOAD POCKET -> %s CUT FACE" % [unit_id, hab_name]
	elif u2 < 0.34:
		st_name = "PIT_TRANSIT_CUT"
		var f: float = _smoothstep01((u2 - 0.26) / 0.08)
		var ev: Dictionary = _eval_smooth_path(tr_out_pts, 0.8, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 18.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "%s · TRANSIT TO %s %s LANE %d/4" % [unit_id, hab_name, mat_word, lane_num]
	elif u2 < 1.84:
		st_name = cut_state_tag
		var f: float = (u2 - 0.34) / 1.50
		var ev: Dictionary = _eval_smooth_path(cut_pts, 0.55, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 26.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		var dig_w: float = minf(1.0, minf(f * 20.0, (1.0 - f) * 20.0))
		front_arm = lerpf(9.2, 32.0, dig_w)
		rear_arm = lerpf(-9.2, -32.0, dig_w)
		front_drum = anim_sec * 2.4
		rear_drum = -anim_sec * 2.4
		drums_spin = true
		var cut_mps: float = float(ev["total_len"]) / (WORK_CYCLE_BASE_SEC * 1.50)
		var verb: String = "MINING" if is_ice else "STRIPPING"
		tel = "%s · %s %s %s (LANE %d/4 · %.2f m/s) -> NEXT: LOAD CON-HAUL-01" % [unit_id, verb, hab_name, mat_word, lane_num, cut_mps]
	else:
		st_name = "PIT_CARRY_STAGE"
		var f: float = _smoothstep01((u2 - 1.84) / 0.16)
		var ev: Dictionary = _eval_smooth_path(tr_in_pts, 0.8, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 82.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "%s · CARRYING FULL DRUMS -> CON-HAUL-01 RENDEZVOUS" % unit_id

	var st: Dictionary = _apply_excavator_pose(
		exc, true, pos_xz, yaw_rad,
		front_arm, rear_arm, front_drum, rear_drum,
		dist_m / EXCAVATOR_WHEEL_RADIUS, steer_rad,
		false, pour_on, sol, st_name, pit_y, material_kind, drums_spin, anim_sec
	)
	return {"state": st, "telemetry": tel}


func _update_excavator_ramp_stub_skip(
	exc: Dictionary,
	ext_xz: Vector2,
	hab_name: String,
	sol: float,
	anim_sec: float,
	haul_cyc_idx: int,
	cyc_u: float
) -> Dictionary:
	## Stage 1B Final 5..2 Sols (SPOIL_SKIP): CON-EXC-01B actively cuts the shrinking SW ramp stub
	## and high-pours frost-grey permafrost directly into CON-ROOF-01's lowered 1.1 m^3 spoil skip!
	var hx: float = ext_xz.x
	var stage_xz := Vector2(hx - 2.0, 29.2)
	var pour_skip_xz := Vector2(hx - 4.8, 28.25) # pour slot drops at z=26.77 -> squarely inside crane skip!
	var cut_pts: Array[Vector2] = [
		Vector2(hx - 8.5, 25.2), Vector2(hx - 4.8, 25.2),
		Vector2(hx - 4.8, 26.4), Vector2(hx - 8.5, 26.4),
		Vector2(hx - 4.8, 26.4),
	]
	var base_dist: float = float(haul_cyc_idx) * 28.0
	var pos_xz: Vector2 = stage_xz
	var yaw_rad: float = PI
	var front_arm: float = 9.2
	var rear_arm: float = -9.2
	var front_drum: float = 0.0
	var rear_drum: float = 0.0
	var drums_spin: bool = false
	var dist_m: float = base_dist
	var steer_rad: float = 0.0
	var pour_on: bool = false
	var st_name: String = "CUT_RAMP_STUB"
	var tel: String = ""

	if cyc_u < 0.18:
		st_name = "HOLD_CLEAR_CRANE_HOIST"
		pos_xz = stage_xz
		yaw_rad = -PI * 0.5
		tel = "CON-EXC-01B · HOLDING CLEAR WHILE CON-ROOF-01 HOISTS %s SKIP" % hab_name
	elif cyc_u < 0.26:
		st_name = "APPROACH_RAMP_STUB"
		var f: float = _smoothstep01((cyc_u - 0.18) / 0.08)
		var ap_pts: Array[Vector2] = [stage_xz, cut_pts[0]]
		var ev: Dictionary = _eval_smooth_path(ap_pts, 0.8, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "CON-EXC-01B · MOVING TO %s RAMP STUB" % hab_name
	elif cyc_u < 0.72:
		st_name = "CUT_RAMP_STUB"
		var f: float = (cyc_u - 0.26) / 0.46
		var ev: Dictionary = _eval_smooth_path(cut_pts, 0.5, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 7.5 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		front_arm = 30.0
		rear_arm = -30.0
		front_drum = anim_sec * 2.4
		rear_drum = -anim_sec * 2.4
		drums_spin = true
		tel = "CON-EXC-01B · CUTTING %s RAMP STUB -> NEXT: LOAD CRANE SKIP" % hab_name
	elif cyc_u < 0.80:
		st_name = "APPROACH_CRANE_SKIP"
		var f: float = _smoothstep01((cyc_u - 0.72) / 0.08)
		var sk_app_pts: Array[Vector2] = [cut_pts[cut_pts.size() - 1], pour_skip_xz]
		var ev: Dictionary = _eval_smooth_path(sk_app_pts, 0.6, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = _lerp_angle_shortest(float(ev["yaw"]), PI, _smoothstep01((f - 0.4) / 0.6))
		dist_m = base_dist + 22.0 + float(ev["dist_m"])
		front_arm = lerpf(9.2, -68.0, _smoothstep01((f - 0.4) / 0.6))
		tel = "CON-EXC-01B · ALIGNING WITH CON-ROOF-01 SPOIL SKIP"
	elif cyc_u < 0.94:
		st_name = "HIGH_POUR_CRANE_SKIP"
		pos_xz = pour_skip_xz
		yaw_rad = PI
		front_arm = -68.0
		front_drum = -anim_sec * 3.2
		drums_spin = true
		pour_on = true
		dist_m = base_dist + 24.5
		tel = "CON-EXC-01B · POURING RAMP PERMAFROST -> CON-ROOF-01 SKIP"
	else:
		st_name = "CLEAR_FOR_SKIP_HOIST"
		var f: float = _smoothstep01((cyc_u - 0.94) / 0.06)
		var clr_pts: Array[Vector2] = [pour_skip_xz, stage_xz]
		var ev: Dictionary = _eval_smooth_path(clr_pts, 0.6, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 24.5 + float(ev["dist_m"])
		front_arm = lerpf(-68.0, 9.2, minf(1.0, f * 1.8))
		tel = "CON-EXC-01B · BACKING CLEAR FOR CRANE SKIP HOIST"

	var st: Dictionary = _apply_excavator_pose(
		exc, true, pos_xz, yaw_rad,
		front_arm, rear_arm, front_drum, rear_drum,
		dist_m / EXCAVATOR_WHEEL_RADIUS, steer_rad,
		false, pour_on, sol, st_name, PIT_FLOOR_MAX_WORLD_Y, "permafrost", drums_spin, anim_sec
	)
	return {"state": st, "telemetry": tel}


func _update_excavator_pit_grader(
	exc: Dictionary,
	hab_xz: Vector2,
	hab_name: String,
	pit_y: float,
	cyc_total: float,
	anim_sec: float,
	sol: float
) -> Dictionary:
	## Stage 1C (Rampless Dry Thermal Bed): CON-EXC-01A (LANCE blade fitted) systematically grades
	## stepped parallel E-W strips across the thermal bed floor spreading freshly dumped dry topsoil Eastward!
	var hx: float = hab_xz.x
	var grade_pts: Array[Vector2] = [
		Vector2(hx - 9.0, 26.2), Vector2(hx + 9.0, 26.2),
		Vector2(hx + 9.0, 28.6), Vector2(hx - 9.0, 28.6),
		Vector2(hx - 9.0, 31.0), Vector2(hx + 9.0, 31.0),
		Vector2(hx + 9.0, 33.4), Vector2(hx - 9.0, 33.4),
		Vector2(hx - 9.0, 26.2),
	]
	var gu: float = fposmod(cyc_total * 0.55, 1.0) # ~182 s full 4-lane pit sweep (~0.48 m/s deliberate grading!)
	var ev: Dictionary = _eval_smooth_path(grade_pts, 1.0, gu)
	var dist_m: float = floor(cyc_total * 0.55) * float(ev["total_len"]) + float(ev["dist_m"])
	var lane_i: int = clampi(int(floor(gu * 4.0)) + 1, 1, 4)
	var st: Dictionary = _apply_excavator_pose(
		exc, true, ev["pos"] as Vector2, float(ev["yaw"]),
		20.0, -15.0, anim_sec * 1.4, 0.0, dist_m / EXCAVATOR_WHEEL_RADIUS, float(ev["steer_rad"]),
		true, false, sol, "COMPACT_DRY_TOPSOIL_BED", pit_y, "dry", true, anim_sec
	)
	var tel: String = "CON-EXC-01A · GRADING %s DRY THERMAL BED (LANE %d/4 · LANCE BLADE)" % [hab_name, lane_i]
	return {"state": st, "telemetry": tel}


func _update_excavator_stockpile_reclaim(
	exc: Dictionary,
	sol: float,
	anim_sec: float,
	haul_cyc_idx: int,
	cyc_u: float
) -> Dictionary:
	## Stage 1C (Sol 115..165): CON-EXC-01B works cleanly along the FLAT WEST TOE APRON of DedicatedTopsoilStockpile
	## (strictly OUTSIDE the 2.75 m tall mound footprint x in [-64..-34], z in [50.75..67.25] -> ZERO burial!)
	## and high-pours straight West (-PI/2) into CON-HAUL-01 waiting 2.68 m West at TOPSOIL_TIP_DOCK_XZ (-66.8, +59.0)!
	var stage_xz: Vector2 = STOCKPILE_EXC_STAGE_XZ
	var pour_xz: Vector2 = STOCKPILE_EXC_POUR_XZ
	var pour_yaw: float = -PI * 0.5 # front drum faces West (-X) straight over CON-HAUL-01's open skip!
	var lane_x_arr: Array[float] = [-63.6, -63.0, -64.1]
	var l0: int = haul_cyc_idx % 3
	var l1: int = (haul_cyc_idx + 1) % 3
	var x0: float = lane_x_arr[l0]
	var x1: float = lane_x_arr[l1]
	# N-S parallel reclaim passes right along the West toe of the brown topsoil mound (~27 m in 54 s = 0.50 m/s!)
	var cut_pts: Array[Vector2] = [
		Vector2(x0, 65.5), Vector2(x0, 52.5),
		Vector2(x1, 52.5), Vector2(x1, 64.5),
	]
	var base_dist: float = float(haul_cyc_idx) * 48.0
	var pos_xz: Vector2 = stage_xz
	var yaw_rad: float = pour_yaw
	var front_arm: float = 9.2
	var rear_arm: float = -9.2
	var front_drum: float = 0.0
	var rear_drum: float = 0.0
	var drums_spin: bool = false
	var dist_m: float = base_dist
	var steer_rad: float = 0.0
	var pour_on: bool = false
	var st_name: String = "STOCKPILE_RECLAIM_CUT"
	var tel: String = ""

	if cyc_u < 0.07:
		st_name = "STOCKPILE_APPROACH_POUR"
		var f: float = _smoothstep01(cyc_u / 0.07)
		pos_xz = stage_xz.lerp(pour_xz, f)
		yaw_rad = pour_yaw
		front_arm = lerpf(9.2, -68.0, f)
		dist_m = base_dist + f * stage_xz.distance_to(pour_xz)
		tel = "CON-EXC-01B · APPROACHING CON-HAUL-01 (TOPSOIL STOCKPILE)"
	elif cyc_u < 0.19:
		st_name = "STOCKPILE_HIGH_POUR_LOAD"
		pos_xz = pour_xz
		yaw_rad = pour_yaw
		front_arm = -68.0
		front_drum = -anim_sec * 3.2
		drums_spin = true
		pour_on = true
		dist_m = base_dist + stage_xz.distance_to(pour_xz)
		tel = "CON-EXC-01B · HIGH-POUR DRY TOPSOIL -> CON-HAUL-01 (STOCKPILE)"
	elif cyc_u < 0.26:
		st_name = "STOCKPILE_BACKOFF_POUR"
		var f: float = _smoothstep01((cyc_u - 0.19) / 0.07)
		pos_xz = pour_xz.lerp(stage_xz, f)
		yaw_rad = pour_yaw
		front_arm = lerpf(-68.0, 9.2, minf(1.0, f * 1.8))
		dist_m = base_dist + (1.0 + f) * stage_xz.distance_to(pour_xz)
		tel = "CON-EXC-01B · RETURNING TO STOCKPILE RECLAIM TOE"
	elif cyc_u < 0.34:
		st_name = "STOCKPILE_TRANSIT_CUT"
		var f: float = _smoothstep01((cyc_u - 0.26) / 0.08)
		var sp_tr_out: Array[Vector2] = [stage_xz, cut_pts[0]]
		var ev: Dictionary = _eval_smooth_path(sp_tr_out, 0.8, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 4.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "CON-EXC-01B · MOVING TO STOCKPILE CUT LANE %d/3" % (l0 + 1)
	elif cyc_u < 0.88:
		st_name = "STOCKPILE_RECLAIM_CUT"
		var f: float = (cyc_u - 0.34) / 0.54
		var ev: Dictionary = _eval_smooth_path(cut_pts, 0.7, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 12.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		var dig_w: float = minf(1.0, minf(f * 14.0, (1.0 - f) * 14.0))
		front_arm = lerpf(9.2, 32.0, dig_w)
		rear_arm = lerpf(-9.2, -32.0, dig_w)
		front_drum = anim_sec * 2.4
		rear_drum = -anim_sec * 2.4
		drums_spin = true
		var cut_mps: float = float(ev["total_len"]) / (WORK_CYCLE_BASE_SEC * 0.54)
		tel = "CON-EXC-01B · RECLAIMING TOPSOIL STOCKPILE (LANE %d/3 · %.2f m/s) -> NEXT: LOAD CON-HAUL-01" % [l0 + 1, cut_mps]
	else:
		st_name = "STOCKPILE_CARRY_STAGE"
		var f: float = _smoothstep01((cyc_u - 0.88) / 0.12)
		var sp_tr_in: Array[Vector2] = [cut_pts[cut_pts.size() - 1], stage_xz]
		var ev: Dictionary = _eval_smooth_path(sp_tr_in, 0.8, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = _lerp_angle_shortest(float(ev["yaw"]), pour_yaw, _smoothstep01((f - 0.65) / 0.35))
		dist_m = base_dist + 40.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "CON-EXC-01B · CARRYING TOPSOIL -> CON-HAUL-01 DOCK"

	var st: Dictionary = _apply_excavator_pose(
		exc, true, pos_xz, yaw_rad,
		front_arm, rear_arm, front_drum, rear_drum,
		dist_m / EXCAVATOR_WHEEL_RADIUS, steer_rad,
		false, pour_on, sol, st_name, -9999.0, "dry", drums_spin, anim_sec
	)
	return {"state": st, "telemetry": tel}


func _update_excavator_quarry_bench(
	exc: Dictionary,
	is_unit_a: bool,
	sol: float,
	anim_sec: float,
	haul_cyc_idx: int,
	cyc_u: float,
	is_loading_hauler: bool,
	quarry_prog: float
) -> Dictionary:
	## Zero-teleport hub-and-spoke Dual-Bench West Quarry controller (Stages 2, 3, 4 & Stage 1B Unit A):
	##  - Unit A = Upper Dry Bench (z = 70.6..77.2, hub QUARRY_STAGE_A_XZ) -> loads North Dock dry runs ONLY!
	##  - Unit B = Lower Permafrost Bench (z = 57.8..64.4, hub QUARRY_STAGE_B_XZ) -> loads South Dock ISRU runs ONLY!
	##  - Clamped strictly inside visible quarry shader cut edge x_west_vis + 2.5 m!
	##  - Both loading & windrow-scrape modes start AND end at stage_xz -> 0.000 m teleport across every cycle wrap!
	var x_west_vis: float = lerpf(-91.0, -124.5, clampf(quarry_prog, 0.0, 1.0))
	var stage_xz: Vector2 = QUARRY_STAGE_A_XZ if is_unit_a else QUARRY_STAGE_B_XZ
	var pour_xz: Vector2 = (
		(QUARRY_POUR_DRY_XZ if is_loading_hauler else QUARRY_WINDROW_A_XZ) if is_unit_a
		else (QUARRY_POUR_ICE_XZ if is_loading_hauler else QUARRY_WINDROW_B_XZ)
	)
	var pour_yaw: float = PI if is_loading_hauler else -PI * 0.5
	var mat_kind: String = "dry" if is_unit_a else "permafrost"

	var x_min: float = -104.5
	var x_max: float = -90.5
	var lanes_z: Array[float] = [70.6, 72.8, 75.0, 77.2]
	if is_unit_a:
		x_min = maxf(-104.5, x_west_vis + 2.5)
		x_max = -89.5
		if x_min > x_max - 6.0:
			x_min = x_max - 6.0
	else:
		lanes_z = [57.8, 60.0, 62.2, 64.4]
		if x_west_vis <= -111.0 and sol >= 190.0:
			x_min = maxf(-122.0, x_west_vis + 2.5)
			x_max = -106.0
		else:
			x_min = maxf(-106.0, x_west_vis + 2.5)
			x_max = -90.5
		if x_min > x_max - 6.0:
			x_min = x_max - 6.0

	var l0: int = haul_cyc_idx % 4
	var l1: int = (haul_cyc_idx + 1) % 4
	var z0: float = lanes_z[l0]
	var z1: float = lanes_z[l1]
	# Stepped 2-lane quarry cut (~24-31 m across 54 s -> 0.44-0.55 m/s deliberate IPEx cut speed!)
	var cut_pts: Array[Vector2] = [
		Vector2(x_max, z0), Vector2(x_min, z0),
		Vector2(x_min, z1), Vector2(x_max, z1),
	]

	var base_dist: float = float(haul_cyc_idx) * 58.0
	var pos_xz: Vector2 = stage_xz
	var yaw_rad: float = pour_yaw
	var front_arm: float = 9.2
	var rear_arm: float = -9.2
	var front_drum: float = 0.0
	var rear_drum: float = 0.0
	var drums_spin: bool = false
	var dist_m: float = base_dist
	var steer_rad: float = 0.0
	var pour_on: bool = false

	var unit_id: String = "CON-EXC-01A" if is_unit_a else "CON-EXC-01B"
	var bench_label: String = "UPPER DRY BENCH" if is_unit_a else "LOWER PERMAFROST BENCH"
	var st_name: String = "QUARRY_CUT_BENCH"
	var tel: String = ""

	if cyc_u < 0.07:
		st_name = "QUARRY_APPROACH_POUR" if is_loading_hauler else "QUARRY_APPROACH_WINDROW"
		var f: float = _smoothstep01(cyc_u / 0.07)
		pos_xz = stage_xz.lerp(pour_xz, f)
		yaw_rad = pour_yaw
		front_arm = lerpf(9.2, -68.0, f)
		dist_m = base_dist + f * stage_xz.distance_to(pour_xz)
		tel = "%s · APPROACHING %s (%s)" % [unit_id, "CON-HAUL-01" if is_loading_hauler else "BENCH WINDROW", bench_label]
	elif cyc_u < 0.19:
		st_name = "QUARRY_HIGH_POUR_LOAD" if is_loading_hauler else "QUARRY_WINDROW_POUR"
		pos_xz = pour_xz
		yaw_rad = pour_yaw
		front_arm = -68.0
		front_drum = -anim_sec * 3.2
		drums_spin = true
		pour_on = true
		dist_m = base_dist + stage_xz.distance_to(pour_xz)
		var mat_w: String = "DRY AGGREGATE" if is_unit_a else "PERMAFROST"
		tel = "%s · HIGH-POUR %s -> %s" % [unit_id, mat_w, "CON-HAUL-01" if is_loading_hauler else "QUARRY WINDROW"]
	elif cyc_u < 0.26:
		st_name = "QUARRY_BACKOFF_POUR"
		var f: float = _smoothstep01((cyc_u - 0.19) / 0.07)
		pos_xz = pour_xz.lerp(stage_xz, f)
		yaw_rad = pour_yaw
		front_arm = lerpf(-68.0, 9.2, minf(1.0, f * 1.8))
		dist_m = base_dist + (1.0 + f) * stage_xz.distance_to(pour_xz)
		tel = "%s · RETURNING TO %s" % [unit_id, bench_label]
	elif cyc_u < 0.34:
		st_name = "QUARRY_TRANSIT_CUT"
		var f: float = _smoothstep01((cyc_u - 0.26) / 0.08)
		var q_tr_out: Array[Vector2] = [stage_xz, cut_pts[0]]
		var ev: Dictionary = _eval_smooth_path(q_tr_out, 0.9, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 6.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "%s · MOVING TO %s LANE %d/4" % [unit_id, bench_label, l0 + 1]
	elif cyc_u < 0.88:
		st_name = "QUARRY_CUT_DRY_BENCH" if is_unit_a else "QUARRY_CUT_PERMAFROST_BENCH"
		var f: float = (cyc_u - 0.34) / 0.54
		var ev: Dictionary = _eval_smooth_path(cut_pts, 0.85, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = float(ev["yaw"])
		dist_m = base_dist + 16.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		var dig_w: float = minf(1.0, minf(f * 14.0, (1.0 - f) * 14.0))
		front_arm = lerpf(9.2, 32.0, dig_w)
		rear_arm = lerpf(-9.2, -32.0, dig_w)
		front_drum = anim_sec * 2.4
		rear_drum = -anim_sec * 2.4
		drums_spin = true
		var cut_mps: float = float(ev["total_len"]) / (WORK_CYCLE_BASE_SEC * 0.54)
		var goal_s: String = "DRY FEEDSTOCK" if is_unit_a else "ISRU PERMAFROST"
		tel = "%s · MINING %s (LANE %d/4 · %.2f m/s) -> %s" % [unit_id, bench_label, l0 + 1, cut_mps, goal_s]
	else:
		st_name = "QUARRY_CARRY_STAGE"
		var f: float = _smoothstep01((cyc_u - 0.88) / 0.12)
		var q_tr_in: Array[Vector2] = [cut_pts[cut_pts.size() - 1], stage_xz]
		var ev: Dictionary = _eval_smooth_path(q_tr_in, 0.9, f)
		pos_xz = ev["pos"] as Vector2
		yaw_rad = _lerp_angle_shortest(float(ev["yaw"]), pour_yaw, _smoothstep01((f - 0.65) / 0.35))
		dist_m = base_dist + 48.0 + float(ev["dist_m"])
		steer_rad = float(ev["steer_rad"])
		tel = "%s · CARRYING FULL DRUMS -> QUARRY LOAD BAY" % unit_id

	var st: Dictionary = _apply_excavator_pose(
		exc, true, pos_xz, yaw_rad,
		front_arm, rear_arm, front_drum, rear_drum,
		dist_m / EXCAVATOR_WHEEL_RADIUS, steer_rad,
		false, pour_on, sol, st_name, -9999.0, mat_kind, drums_spin, anim_sec
	)
	return {"state": st, "telemetry": tel}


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
	var furn_counts: Array = st["hab_furniture_count"]
	var print_status: String = str(st["print_status"])
	var binder_kg: float = float(st["binder_remaining_kg"])
	var sols_left: float = float(st["sols_to_ship5"])

	last_noc_text = (
		"WAVE 2 CONSTRUCTION TELEMETRY (BLOCK 2: H4-H6)\n"
		+ "SOL %.1f  |  %s\n" % [sol, phase_name]
		+ "ACTIVE: %s  |  WALL HEIGHT: %.2f m / %.2f m\n" % [active_hab, float(wall_heights[active_idx]), WALL_MAX_H]
		+ "STATUS: %s\n" % print_status
		+ "ROOFS: H4 %d · H5 %d · H6 %d/12 | FITOUT: %d/%d/%d/8 | BINDER: %d kg" % [
			int(roof_panels[0]), int(roof_panels[1]), int(roof_panels[2]),
			int(furn_counts[0]), int(furn_counts[1]), int(furn_counts[2]),
			int(round(binder_kg))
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
# GEOMETRY BUILDERS (OVERSIZED PITS, DRY-TOPSOIL LINERS, SOUTH AIRLOCKS, CREW)
# ---------------------------------------------------------------------------

func _build_site_geometry() -> void:
	name = "Wave2ConstructionSite"

	# 1. Survey stakes & flags around oversized pit corners (±12.75, [22.75..36.85])
	_survey_root = Node3D.new()
	_survey_root.name = "SurveyStakes"
	add_child(_survey_root)
	for c_xz in HAB_CENTERS_XZ:
		for sx in [-B2_PIT_HALF_X - 0.5, B2_PIT_HALF_X + 0.5]:
			for wz in [B2_PIT_Z0 - 0.5, B2_PIT_Z1 + 0.5]:
				var wx: float = c_xz.x + sx
				var gy: float = _sample_ground(wx, wz)
				_add_box(_survey_root, Vector3(0.05, 0.90, 0.05), Vector3(wx, gy + 0.42, wz), _mats["steel_slate"], false)
				_add_box(_survey_root, Vector3(0.28, 0.16, 0.02), Vector3(wx + 0.14, gy + 0.78, wz), _mats["amber_paint"], false)

	# 2. Smooth Organic Dual-Bench West Quarry (-105, +68) + Matte Feathered Conflict-Free Haul Tracks!
	_build_west_topsoil_quarry()

	# 3. Dedicated Civil/ISRU Yard Facilities (0.0 MB extra VRAM; ZERO tunnel surface trenches above bored tunnels!)
	_build_topsoil_stockpile()
	_build_isru_ice_processor()
	_build_stage23_hardware_staging_pad()

	# 4. Block 2 Hab Sites: H4 (-30, +30), H5 (0, +30), H6 (+30, +30)
	_hab_nodes.clear()
	for i in range(3):
		_hab_nodes.append(_build_hab_site(i, HAB_NAMES[i], HAB_CENTERS_XZ[i]))

	# 5. West Roof Casting & Curing Apron (-52.0, +30.0)
	_build_casting_apron()

	# 6. North-Curb HVDC + Glycol Tie-in Conduits (clear of South-facing airlocks!)
	_build_phase4_conduits()

	# 7. Active Construction Fleet Rigs (Stages 0..4; parked Stage 5+!)
	_build_excavator_rig()
	_build_sinterer_rig()
	_build_gantry_rig()
	_build_hauler_rig()
	_build_crane_rig()

	# 8. West Yard Inductive Charging Rail (Solar Night Recharge Bays) + 4 Portable Work-Light Tripods
	_build_west_yard_charging_rail()
	_build_work_light_tripods()

	# 9. Stage 5 & 6 Human Construction Crew (Push-Brooms, Wheeled HEPA Shop-Vacs, Flat-Pack Boxes)
	_build_interior_human_crew()


func _build_west_yard_charging_rail() -> void:
	## Rotated E-W West Yard Inductive Charging Rail at (-55.25, +12.5) (14.4 m E-W x 3.6 m N-S),
	## 8.5 m clear South of WestRoofCastingApron, with 4 North-facing (yaw = 0.0) autonomous bays!
	_charging_rail_root = Node3D.new()
	_charging_rail_root.name = "WestYardChargingRail"
	add_child(_charging_rail_root)
	_charge_leds.clear()

	var rail_cx: float = CHARGING_RAIL_CENTER_XZ.x
	var rail_cz: float = CHARGING_RAIL_CENTER_XZ.y
	var rail_gy: float = _sample_ground(rail_cx, rail_cz)
	_add_box(_charging_rail_root, Vector3(14.4, 0.14, 3.60), Vector3(rail_cx, rail_gy + 0.04, rail_cz), _mats["sintered_basalt"], false)
	# Continuous rear HVDC charging busbar trunk along South edge of pad (z = +10.65)
	var bus_z: float = rail_cz - 1.85
	_add_box(_charging_rail_root, Vector3(13.8, 0.36, 0.32), Vector3(rail_cx, rail_gy + 0.18, bus_z), _mats["steel_slate"], true)
	_add_box(_charging_rail_root, Vector3(13.6, 0.12, 0.14), Vector3(rail_cx, rail_gy + 0.40, bus_z), _mats["amber_paint"], false)

	var bay_xs: Array[float] = [
		CHARGE_BAY_CRANE_XZ.x,
		CHARGE_BAY_EXC_A_XZ.x,
		CHARGE_BAY_EXC_B_XZ.x,
		CHARGE_BAY_HAULER_XZ.x,
	]
	for bi in range(bay_xs.size()):
		var bx: float = bay_xs[bi]
		var gy: float = _sample_ground(bx, rail_cz)
		# Flush inductive charging pad plate + South wheel-stop bumper curb (vehicles face North!)
		_add_box(_charging_rail_root, Vector3(2.25, 0.06, 1.75), Vector3(bx, gy + 0.12, rail_cz), _mats["steel_slate"], false)
		_add_box(_charging_rail_root, Vector3(1.75, 0.07, 1.30), Vector3(bx, gy + 0.135, rail_cz), _mats["epdm_black"], false)
		_add_box(_charging_rail_root, Vector3(2.35, 0.18, 0.16), Vector3(bx, gy + 0.18, rail_cz - 1.45), _mats["amber_paint"], false)
		# Charging docking bollard post + emissive status LED cube along South busbar
		_add_box(_charging_rail_root, Vector3(0.24, 1.42, 0.24), Vector3(bx, gy + 0.71, bus_z), _mats["steel_slate"], true)
		_add_box(_charging_rail_root, Vector3(0.28, 0.16, 0.28), Vector3(bx, gy + 1.24, bus_z), _mats["amber_paint"], false)
		var led: MeshInstance3D = _add_box(_charging_rail_root, Vector3(0.22, 0.22, 0.22), Vector3(bx, gy + 1.54, bus_z), _mats["beacon_green"], false)
		led.name = "ChargeBayLED_%d" % bi
		_charge_leds.append(led)

	# 2 compact non-shadow overhead LED yard flood poles along South edge illuminating all 4 North-facing bays!
	_charge_yard_lights.clear()
	for lx_idx in range(2):
		var lx: float = -58.5 if lx_idx == 0 else -52.0
		var lz: float = rail_cz - 1.95
		var lgy: float = _sample_ground(lx, lz)
		var lpole := Node3D.new()
		lpole.name = "ChargeYardLightPole_%d" % lx_idx
		lpole.position = Vector3(lx, lgy, lz)
		_charging_rail_root.add_child(lpole)
		_add_box(lpole, Vector3(0.11, 3.85, 0.11), Vector3(0.0, 1.92, 0.0), _mats["titanium"], false)
		_add_box(lpole, Vector3(0.12, 0.10, 0.95), Vector3(0.0, 3.82, 0.42), _mats["steel_slate"], false)
		var y_lens: MeshInstance3D = _add_box(lpole, Vector3(0.26, 0.06, 0.62), Vector3(0.0, 3.74, 0.72), _mats["work_light_off"], false)
		var y_omni := OmniLight3D.new()
		y_omni.name = "ChargeYardOmni_%d" % lx_idx
		y_omni.position = Vector3(0.0, 3.55, 1.15)
		y_omni.light_color = Color(1.0, 0.93, 0.80)
		y_omni.light_energy = 4.6
		y_omni.omni_range = 19.0
		y_omni.omni_attenuation = 1.35
		y_omni.shadow_enabled = false
		y_omni.visible = false
		lpole.add_child(y_omni)
		_charge_yard_lights.append({"omni": y_omni, "lens": y_lens})


func _build_work_light_tripods() -> void:
	## 4 Portable Solar/LED Construction Work-Light Tripods flanking the active Block 2 site.
	## STRICT PERFORMANCE RULE: shadow_enabled = false on all 4 OmniLight3Ds (0 shadow omni budget cost!).
	_work_light_root = Node3D.new()
	_work_light_root.name = "WorkLightTripods"
	add_child(_work_light_root)
	_work_light_tripods.clear()

	for ti in range(4):
		var tr := Node3D.new()
		tr.name = "WorkLightTripod_%d" % ti
		_work_light_root.add_child(tr)

		# Weighted base battery pack + 3 angled tripod legs
		_add_box(tr, Vector3(0.56, 0.28, 0.42), Vector3(0.0, 0.16, 0.0), _mats["amber_paint"], false)
		for li in range(3):
			var ang: float = float(li) * (TAU / 3.0)
			var leg := MeshInstance3D.new()
			var lm := BoxMesh.new()
			lm.size = Vector3(0.055, 1.35, 0.055)
			leg.mesh = lm
			leg.material_override = _mats["titanium"]
			leg.position = Vector3(sin(ang) * 0.42, 0.56, cos(ang) * 0.42)
			leg.rotation = Vector3(-cos(ang) * 0.44, 0.0, sin(ang) * 0.44)
			leg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			tr.add_child(leg)
		# Telescoping aluminum mast + small tilted solar trickle panel + twin LED flood head
		_add_box(tr, Vector3(0.075, 3.15, 0.075), Vector3(0.0, 1.65, 0.0), _mats["titanium"], false)
		var sol_p: MeshInstance3D = _add_box(tr, Vector3(0.76, 0.04, 0.52), Vector3(0.0, 2.48, -0.18), _mats["visor_dark"], false)
		sol_p.rotation_degrees = Vector3(38.0, 0.0, 0.0)
		_add_box(tr, Vector3(0.86, 0.12, 0.14), Vector3(0.0, 3.24, 0.04), _mats["steel_slate"], false)
		_add_box(tr, Vector3(0.76, 0.24, 0.12), Vector3(0.0, 3.28, 0.12), _mats["steel_slate"], false)
		var lens_mi: MeshInstance3D = _add_box(tr, Vector3(0.68, 0.18, 0.04), Vector3(0.0, 3.28, 0.19), _mats["work_light_off"], false)
		lens_mi.name = "FloodLightLens"

		var omni := OmniLight3D.new()
		omni.name = "WorkFloodOmni"
		omni.position = Vector3(0.0, 3.26, 0.42)
		omni.light_color = Color(1.0, 0.93, 0.80)
		omni.light_energy = 5.2
		omni.omni_range = 28.0
		omni.omni_attenuation = 1.3
		omni.shadow_enabled = false
		omni.visible = false
		tr.add_child(omni)

		_work_light_tripods.append({
			"root": tr,
			"omni": omni,
			"lens": lens_mi,
		})


func _append_feathered_track_ribbon(
	st: SurfaceTool,
	pts: Array[Vector2],
	corner_r: float,
	steps: int,
	half_w: float,
	end_feather_m: float,
	y_lift: float
) -> void:
	## Appends a terrain-conformal dual-wheel haul track ribbon with smooth per-vertex alpha feathering
	## along BOTH lateral edges (a = 0) AND both longitudinal ends (first/last end_feather_m -> a = 0),
	## strictly >= +0.015 m over _sample_ground (ZERO glossy sheen, ZERO guillotine cutoffs!).
	var total_len: float = float(_eval_smooth_path(pts, corner_r, 1.0)["total_len"])
	if total_len < 0.25:
		return
	var lat_u: Array[float] = [-1.0, -0.68, -0.34, 0.0, 0.34, 0.68, 1.0]
	var lat_alpha: Array[float] = [0.0, 0.52, 0.92, 0.42, 0.92, 0.52, 0.0]
	var lat_rgb: Array[Color] = [
		Color(0.46, 0.30, 0.21),
		Color(0.38, 0.24, 0.17),
		Color(0.27, 0.17, 0.13), # compacted left wheel rut
		Color(0.44, 0.29, 0.20), # matte dusty center crown
		Color(0.27, 0.17, 0.13), # compacted right wheel rut
		Color(0.38, 0.24, 0.17),
		Color(0.46, 0.30, 0.21),
	]
	var rows_v: Array = []
	var rows_c: Array = []
	for si in range(steps + 1):
		var ev: Dictionary = _eval_smooth_path(pts, corner_r, float(si) / float(steps))
		var p_c: Vector2 = ev["pos"] as Vector2
		var dir_v: Vector2 = ev["dir"] as Vector2
		var d_m: float = float(ev["dist_m"])
		var long_a: float = _smoothstep01(minf(d_m, total_len - d_m) / maxf(0.5, end_feather_m))
		var right_2d := Vector2(dir_v.y, -dir_v.x).normalized()
		var rv: Array[Vector3] = []
		var rc: Array[Color] = []
		for li in range(lat_u.size()):
			var wp: Vector2 = p_c + right_2d * (lat_u[li] * half_w)
			# Always >= +0.015 m over terrain (never dips negative into dunes!)
			var lift: float = y_lift + (0.014 if absf(lat_u[li]) < 0.05 else (0.008 if absf(lat_u[li]) > 0.6 else 0.002))
			rv.append(Vector3(wp.x, _sample_ground(wp.x, wp.y) + lift, wp.y))
			var lin_c: Color = lat_rgb[li].srgb_to_linear()
			rc.append(Color(lin_c.r, lin_c.g, lin_c.b, lat_alpha[li] * long_a))
		rows_v.append(rv)
		rows_c.append(rc)

	for si in range(steps):
		var r0: Array = rows_v[si]
		var r1: Array = rows_v[si + 1]
		var c0: Array = rows_c[si]
		var c1: Array = rows_c[si + 1]
		for li in range(lat_u.size() - 1):
			var a0: Vector3 = r0[li]
			var a1: Vector3 = r0[li + 1]
			var b1: Vector3 = r1[li + 1]
			var b0: Vector3 = r1[li]
			var ca0: Color = c0[li]
			var ca1: Color = c0[li + 1]
			var cb1: Color = c1[li + 1]
			var cb0: Color = c1[li]
			var n_chk: Vector3 = (b1 - a0).cross(a1 - a0)
			if n_chk.y >= 0.0:
				st.set_color(ca0); st.add_vertex(a0)
				st.set_color(ca1); st.add_vertex(a1)
				st.set_color(cb1); st.add_vertex(b1)
				st.set_color(ca0); st.add_vertex(a0)
				st.set_color(cb1); st.add_vertex(b1)
				st.set_color(cb0); st.add_vertex(b0)
			else:
				st.set_color(ca0); st.add_vertex(a0)
				st.set_color(cb1); st.add_vertex(b1)
				st.set_color(ca1); st.add_vertex(a1)
				st.set_color(ca0); st.add_vertex(a0)
				st.set_color(cb0); st.add_vertex(b0)
				st.set_color(cb1); st.add_vertex(b1)


func _build_west_topsoil_quarry() -> void:
	## D-035 Smooth Organic Dual-Bench West Quarry (-105, +68) + Matte Soft-Feathered Conflict-Free Haul Tracks:
	##  - ONE continuous terrain-conformal mesh (X in [-128..-82], Z in [51..85], strictly >= +0.018 m over terrain!)
	##  - Matte ShaderMaterial (ROUGHNESS=0.96, SPECULAR=0.04) with noise-warped organic SDF advancing smoothly West
	##    with quarry_progress & 4.0 m soft alpha feather on ALL 4 sides (ZERO rectangular steps or cliffs!)
	##  - Upper Dry Bench East (x in [-106..-86]) + paler frost/ice-flecked Lower Permafrost Bench West ([-124..-106])!
	##  - Batched conflict-free matte vertex-alpha feathered Haul Track Network (West Arterial x=-70.5, West Blvd,
	##    North Street, North Bypass z=+46.8, Inter-Hab Avenues x=+-15, Stockpile/ISRU/Staging Spurs) — >= +4.3 m clear
	##    of Stowed_CON_PRT_01 (-52.5, +41.1) and >= +2.1 m clear of WestRoofCastingApron (-52, +30)!
	_quarry_root = Node3D.new()
	_quarry_root.name = "WestTopsoilQuarry"
	add_child(_quarry_root)

	var gravel_nrm: Texture2D = GlbAssetCacheScript.load_compressed_texture(PBR_DIR + "gravel_regolith_normal.png", 4096, false, false)
	var frost_albedo: Texture2D = GlbAssetCacheScript.load_compressed_texture(TATAMI_DIR + "mars_frost_permafrost_basecolor.png", 1024, false, false)
	var frost_nrm: Texture2D = GlbAssetCacheScript.load_compressed_texture(TATAMI_DIR + "mars_frost_permafrost_normal.png", 1024, true, false)
	var road_albedo: Texture2D = GlbAssetCacheScript.load_compressed_texture(TATAMI_DIR + "mars_compacted_rover_soil_basecolor.png", 1024, false, false)
	var road_nrm: Texture2D = GlbAssetCacheScript.load_compressed_texture(TATAMI_DIR + "mars_compacted_rover_soil_normal.png", 1024, true, false)

	# --- A. CONTINUOUS TERRAIN-CONFORMAL ORGANIC DUAL-BENCH QUARRY MESH + MATTE SDF SHADER ---
	var bench_sh := Shader.new()
	bench_sh.code = """
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley;

uniform float quarry_progress : hint_range(0.0, 1.0) = 0.08;
uniform float lower_bench_active : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D gravel_nrm : hint_normal, repeat_enable;
uniform sampler2D frost_albedo : source_color, repeat_enable;
uniform sampler2D frost_nrm : hint_normal, repeat_enable;
uniform float has_frost_tex = 0.0;

varying vec3 v_world_pos;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x),
		mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 3; i++) {
		v += a * vnoise(p);
		p *= 2.07;
		a *= 0.5;
	}
	return v;
}

vec3 unpack_bc5_normal(vec2 rg) {
	vec2 xy = rg * 2.0 - 1.0;
	float z = sqrt(max(0.04, 1.0 - dot(xy, xy)));
	return vec3(xy * 0.5 + 0.5, z * 0.5 + 0.5);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 wp = v_world_pos.xz;
	float n_edge = (fbm(wp * 0.14) - 0.5) * 3.8 + (fbm(wp * 0.36 + 7.1) - 0.5) * 1.4;
	float x_east = -85.5 + n_edge * 0.65;
	float x_west = mix(-91.0, -124.5, clamp(quarry_progress, 0.0, 1.0)) + n_edge;
	float z_south = 55.2 + n_edge * 0.72;
	float z_north = 80.8 + n_edge * 0.72;

	float d_east = x_east - wp.x;
	float d_west = wp.x - x_west;
	float d_south = wp.y - z_south;
	float d_north = z_north - wp.y;
	float d_in = min(min(d_east, d_west), min(d_south, d_north));
	float mask = smoothstep(0.0, 4.0, d_in);

	// Subtle RASSOR drum scrape furrows along E-W quarry lanes + organic gravel grit variation (Mars-matched palette!)
	float furrow = 0.5 + 0.5 * sin(wp.y * 2.55 + fbm(wp * 0.25) * 1.8);
	float grit = fbm(wp * 0.85);
	vec3 upper_dry = mix(vec3(0.20, 0.095, 0.052), vec3(0.30, 0.145, 0.082), furrow * 0.42 + grit * 0.58);

	// Lower Permafrost Bench West (x < -106): promoted 05b mars_frost_permafrost seamless match with Stage 1B pits!
	float lower_x = smoothstep(-104.5, -109.5, wp.x + n_edge * 0.45) * lower_bench_active;
	vec3 lower_ice = mix(vec3(0.14, 0.105, 0.095), vec3(0.21, 0.165, 0.155), furrow * 0.38 + grit * 0.62);
	if (has_frost_tex > 0.5) {
		vec3 frost_sample = texture(frost_albedo, wp * 0.28).rgb;
		lower_ice = frost_sample * mix(0.84, 1.08, furrow * 0.38 + grit * 0.62);
	}

	ALBEDO = mix(upper_dry, lower_ice, lower_x);
	ALPHA = mask * 0.88;
	ROUGHNESS = 0.96;
	SPECULAR = 0.04;
	METALLIC = 0.0;
	vec3 n_upper = texture(gravel_nrm, wp * 0.38).rgb;
	vec3 n_lower = (has_frost_tex > 0.5) ? unpack_bc5_normal(texture(frost_nrm, wp * 0.28).rg) : n_upper;
	NORMAL_MAP = mix(n_upper, n_lower, lower_x);
	NORMAL_MAP_DEPTH = mix(0.24, 0.38, lower_x);
}
"""
	_quarry_bench_mat = ShaderMaterial.new()
	_quarry_bench_mat.shader = bench_sh
	_quarry_bench_mat.set_shader_parameter("quarry_progress", 0.08)
	_quarry_bench_mat.set_shader_parameter("lower_bench_active", 0.0)
	if gravel_nrm != null:
		_quarry_bench_mat.set_shader_parameter("gravel_nrm", gravel_nrm)
	if frost_albedo != null and frost_nrm != null:
		_quarry_bench_mat.set_shader_parameter("frost_albedo", frost_albedo)
		_quarry_bench_mat.set_shader_parameter("frost_nrm", frost_nrm)
		_quarry_bench_mat.set_shader_parameter("has_frost_tex", 1.0)

	const Q_NX: int = 64
	const Q_NZ: int = 48
	const Q_X0: float = -128.0
	const Q_X1: float = -82.0
	const Q_Z0: float = 51.0
	const Q_Z1: float = 85.0
	var q_grid: Array = []
	for iz in range(Q_NZ + 1):
		var row_q: Array[Vector3] = []
		var wz: float = lerpf(Q_Z0, Q_Z1, float(iz) / float(Q_NZ))
		for ix in range(Q_NX + 1):
			var wx: float = lerpf(Q_X0, Q_X1, float(ix) / float(Q_NX))
			# Raised +0.085 m over terrain (with 4 m alpha feather!) -> ZERO curved dune triangle poke-through!
			row_q.append(Vector3(wx, _sample_ground(wx, wz) + 0.085, wz))
		q_grid.append(row_q)

	var st_q := SurfaceTool.new()
	st_q.begin(Mesh.PRIMITIVE_TRIANGLES)
	st_q.set_smooth_group(0)
	for iz in range(Q_NZ):
		var r0: Array = q_grid[iz]
		var r1: Array = q_grid[iz + 1]
		for ix in range(Q_NX):
			_append_oriented_quad(st_q, r0[ix] as Vector3, r0[ix + 1] as Vector3, r1[ix + 1] as Vector3, r1[ix] as Vector3, Vector3.UP)
	st_q.generate_normals()
	var bench_mi := MeshInstance3D.new()
	bench_mi.name = "QuarryScrapedBench"
	bench_mi.mesh = st_q.commit()
	bench_mi.material_override = _quarry_bench_mat
	bench_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_quarry_root.add_child(bench_mi)

	# --- B. ORGANIC MATTE DRY-TOPSOIL COLLECTION WINDROW ALONG EAST LOADING BAY (x ~ -88.5, z in [62..74]) ---
	_quarry_windrow = Node3D.new()
	_quarry_windrow.name = "QuarryCollectionWindrow"
	var wr_cx: float = -88.5
	var wr_cz: float = 68.0
	var wr_base_y: float = _sample_ground(wr_cx, wr_cz)
	_quarry_windrow.position = Vector3(wr_cx, wr_base_y, wr_cz)
	_quarry_root.add_child(_quarry_windrow)

	const W_SEGS_X: int = 12
	const W_SEGS_Z: int = 20
	const WR_W: float = 4.2
	const WR_L: float = 13.0
	var wr_p: Array = []
	for iz in range(W_SEGS_Z + 1):
		var row_p: Array[Vector3] = []
		var tz: float = (float(iz) / float(W_SEGS_Z)) * 2.0 - 1.0
		var lz: float = tz * (WR_L * 0.5)
		var env_z: float = _smoothstep01(1.0 - absf(tz))
		for ix in range(W_SEGS_X + 1):
			var tx: float = (float(ix) / float(W_SEGS_X)) * 2.0 - 1.0
			var lx: float = tx * (WR_W * 0.5)
			var env_x: float = maxf(0.0, 1.0 - absf(tx))
			var profile: float = pow(env_x, 1.35) * env_z
			var undul: float = 0.88 + 0.14 * sin(lz * 0.95 + 0.6) + 0.08 * cos(lx * 1.6 - lz * 0.5)
			var h_local: float = lerpf(-0.14, 0.86 * undul, profile)
			var terrain_rel: float = _sample_ground(wr_cx + lx, wr_cz + lz) - wr_base_y
			row_p.append(Vector3(lx, terrain_rel + h_local, lz))
		wr_p.append(row_p)

	var st_wr := SurfaceTool.new()
	st_wr.begin(Mesh.PRIMITIVE_TRIANGLES)
	st_wr.set_smooth_group(0)
	for iz in range(W_SEGS_Z):
		var rp0: Array = wr_p[iz]
		var rp1: Array = wr_p[iz + 1]
		for ix in range(W_SEGS_X):
			_append_oriented_quad(st_wr, rp0[ix] as Vector3, rp0[ix + 1] as Vector3, rp1[ix + 1] as Vector3, rp1[ix] as Vector3, Vector3.UP)
	st_wr.generate_normals()
	var wr_mi := MeshInstance3D.new()
	wr_mi.name = "SculptedWindrowMesh"
	wr_mi.mesh = st_wr.commit()
	wr_mi.material_override = _mats["regolith"]
	wr_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_quarry_windrow.add_child(wr_mi)

	# --- C. CONFLICT-FREE 100% MATTE VERTEX-ALPHA FEATHERED HAUL TRACK NETWORK (06b mars_compacted_rover_soil!) ---
	var road_sh := Shader.new()
	road_sh.code = """
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley;

uniform float rut_opacity : hint_range(0.0, 1.0) = 0.35;
uniform sampler2D road_albedo : source_color, repeat_enable;
uniform sampler2D road_nrm : hint_normal, repeat_enable;
uniform float has_road_tex = 0.0;
uniform sampler2D gravel_nrm : hint_normal, repeat_enable;

varying vec3 v_world_pos;

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 r_uv = v_world_pos.xz * 0.36;
	vec3 col = COLOR.rgb;
	if (has_road_tex > 0.5) {
		vec3 soil = texture(road_albedo, r_uv).rgb;
		col *= mix(vec3(1.0), soil * 1.48, 0.36);
	}
	ALBEDO = col;
	ALPHA = COLOR.a * rut_opacity;
	ROUGHNESS = 0.97;
	SPECULAR = 0.04;
	METALLIC = 0.0;
	if (has_road_tex > 0.5) {
		vec2 rn_xy = texture(road_nrm, r_uv).rg * 2.0 - 1.0;
		float rn_z = sqrt(max(0.04, 1.0 - dot(rn_xy, rn_xy)));
		NORMAL_MAP = vec3(rn_xy * 0.5 + 0.5, rn_z * 0.5 + 0.5);
		NORMAL_MAP_DEPTH = 0.28;
	} else {
		NORMAL_MAP = texture(gravel_nrm, v_world_pos.xz * 0.42).rgb;
		NORMAL_MAP_DEPTH = 0.18;
	}
}
"""
	_quarry_road_mat = ShaderMaterial.new()
	_quarry_road_mat.shader = road_sh
	_quarry_road_mat.set_shader_parameter("rut_opacity", 0.35)
	if gravel_nrm != null:
		_quarry_road_mat.set_shader_parameter("gravel_nrm", gravel_nrm)
	if road_albedo != null and road_nrm != null:
		_quarry_road_mat.set_shader_parameter("road_albedo", road_albedo)
		_quarry_road_mat.set_shader_parameter("road_nrm", road_nrm)
		_quarry_road_mat.set_shader_parameter("has_road_tex", 1.0)

	var st_road := SurfaceTool.new()
	st_road.begin(Mesh.PRIMITIVE_TRIANGLES)
	st_road.set_smooth_group(0)

	# 1. Main West Arterial (x = -70.5) -> West Blvd (z = +19.5) -> North Street (z = +20.85)
	_append_feathered_track_ribbon(st_road, [
		Vector2(-84.0, 64.0),
		Vector2(WEST_ARTERIAL_X, 58.0),
		Vector2(WEST_ARTERIAL_X, WEST_BLVD_Z),
		Vector2(-48.0, WEST_BLVD_Z),
		Vector2(-34.0, NORTH_STREET_HAUL_Z),
		Vector2(32.0, NORTH_STREET_HAUL_Z),
	], 4.2, 68, 2.25, 6.0, 0.018)
	# 2. Topsoil Stockpile West Toe Spur (-70.5, 59.0) -> (-66.8, 59.0) (flush on flat apron outside mound!)
	_append_feathered_track_ribbon(st_road, [
		Vector2(WEST_ARTERIAL_X, 59.0),
		TOPSOIL_TIP_DOCK_XZ,
	], 1.5, 10, 1.95, 2.2, 0.020)
	# 3. ISRU-ICE-01 Hopper Spur (-70.5, 21.5) -> (-76.0, 21.5)
	_append_feathered_track_ribbon(st_road, [
		Vector2(WEST_ARTERIAL_X, 21.5),
		ISRU_ICE_HOPPER_DOCK_XZ,
	], 1.5, 10, 1.90, 2.4, 0.020)
	# 4. Stage 2/3 Hardware Staging Spur (-70.5, 45.5) -> (-77.5, 45.5)
	_append_feathered_track_ribbon(st_road, [
		Vector2(WEST_ARTERIAL_X, 45.5),
		HW_STAGING_DOCK_XZ,
	], 1.5, 10, 1.90, 2.8, 0.020)
	# 5. North Service Bypass (-70.5, 46.8) -> (+30.0, 46.8) — >= +3.0 m North of Stowed CON-PRT-01!
	_append_feathered_track_ribbon(st_road, [
		Vector2(WEST_ARTERIAL_X, NORTH_BYPASS_Z),
		Vector2(30.0, NORTH_BYPASS_Z),
	], 2.5, 44, 2.00, 6.0, 0.018)
	# 6. Inter-Hab Service Avenues (x = -15.0 and x = +15.0, z = 20.85 -> 46.8)
	for ave_x: float in [-15.0, 15.0]:
		_append_feathered_track_ribbon(st_road, [
			Vector2(ave_x, NORTH_STREET_HAUL_Z),
			Vector2(ave_x, NORTH_BYPASS_Z),
		], 1.5, 18, 1.75, 5.5, 0.020)

	st_road.generate_normals()
	var road_mi := MeshInstance3D.new()
	road_mi.name = "QuarryHaulTrack"
	road_mi.mesh = st_road.commit()
	road_mi.material_override = _quarry_road_mat
	road_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_quarry_root.add_child(road_mi)

	# --- D. 6 GROUNDED YELLOW/BLACK QUARRY BOUNDARY BOLLARDS + WEATHERED SITE PLACARD ---
	var cx: float = QUARRY_CENTER_XZ.x
	var cz: float = QUARRY_CENTER_XZ.y
	var bollard_pts: Array[Vector2] = [
		Vector2(cx - 19.5, cz - 13.0),
		Vector2(cx,        cz - 13.0),
		Vector2(cx + 20.0, cz - 12.0),
		Vector2(cx - 19.5, cz + 13.0),
		Vector2(cx,        cz + 13.0),
		Vector2(cx + 20.0, cz + 12.0),
	]
	for bp in bollard_pts:
		var b_gy: float = _sample_ground(bp.x, bp.y)
		_add_box(_quarry_root, Vector3(0.14, 1.45, 0.14), Vector3(bp.x, b_gy + 0.35, bp.y), _mats["steel_slate"], false)
		_add_box(_quarry_root, Vector3(0.16, 0.24, 0.16), Vector3(bp.x, b_gy + 0.86, bp.y), _mats["amber_paint"], false)
		_add_box(_quarry_root, Vector3(0.16, 0.12, 0.16), Vector3(bp.x, b_gy + 0.62, bp.y), _mats["epdm_black"], false)

	var sign_xz := Vector2(-78.5, 65.5)
	var s_gy: float = _sample_ground(sign_xz.x, sign_xz.y)
	var sign_holder := Node3D.new()
	sign_holder.name = "QuarrySiteSign"
	sign_holder.position = Vector3(sign_xz.x, s_gy, sign_xz.y)
	sign_holder.rotation.y = 2.35
	_quarry_root.add_child(sign_holder)
	_add_box(sign_holder, Vector3(0.09, 1.55, 0.09), Vector3(-1.45, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(sign_holder, Vector3(0.09, 1.55, 0.09), Vector3(1.45, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(sign_holder, Vector3(3.40, 0.86, 0.08), Vector3(0.0, 1.25, 0.0), _mats["steel_slate"], false)
	_add_box(sign_holder, Vector3(3.46, 0.08, 0.10), Vector3(0.0, 1.70, 0.0), _mats["amber_paint"], false)
	var qlbl := Label3D.new()
	qlbl.text = "ARCADIA WEST QUARRY\nUPPER DRY & LOWER PERMAFROST"
	qlbl.font_size = 32
	qlbl.pixel_size = 0.0062
	qlbl.outline_size = 8
	qlbl.modulate = Color(0.96, 0.85, 0.48)
	qlbl.position = Vector3(0.0, 1.25, 0.055)
	sign_holder.add_child(qlbl)


func _build_organic_mound_mesh(size_x: float, size_z: float, peak_h: float, world_cx: float, world_cz: float, base_y: float, seed_ph: float) -> ArrayMesh:
	## Terrain-conformal organically undulating matte stockpile/tailings/cold-buffer mound tapering smoothly below terrain.
	const NX: int = 18
	const NZ: int = 14
	var grid: Array = []
	for iz in range(NZ + 1):
		var row: Array[Vector3] = []
		var tz: float = (float(iz) / float(NZ)) * 2.0 - 1.0
		var lz: float = tz * (size_z * 0.5)
		for ix in range(NX + 1):
			var tx: float = (float(ix) / float(NX)) * 2.0 - 1.0
			var lx: float = tx * (size_x * 0.5)
			var r2: float = tx * tx + tz * tz
			var env: float = pow(maxf(0.0, 1.0 - r2), 1.35)
			var undul: float = 0.86 + 0.12 * sin(tx * 5.2 + seed_ph) + 0.09 * cos(tz * 4.7 - tx * 2.1 + seed_ph)
			var h_local: float = lerpf(-0.16, peak_h * undul, env)
			var terrain_rel: float = _sample_ground(world_cx + lx, world_cz + lz) - base_y
			row.append(Vector3(lx, terrain_rel + h_local, lz))
		grid.append(row)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	for iz in range(NZ):
		var r0: Array = grid[iz]
		var r1: Array = grid[iz + 1]
		for ix in range(NX):
			_append_oriented_quad(st, r0[ix] as Vector3, r0[ix + 1] as Vector3, r1[ix + 1] as Vector3, r1[ix] as Vector3, Vector3.UP)
	st.generate_normals()
	return st.commit()


func _build_topsoil_stockpile() -> void:
	## Dedicated Dry Topsoil Stockpile (-49.0, +59.0): stores 864 m^3 Stage 1A stripped dry topsoil
	## so it is reclaimed back into pits for Stage 1C dry thermal bed & Stage 2 annular backfill!
	_stockpile_root = Node3D.new()
	_stockpile_root.name = "DedicatedTopsoilStockpile"
	var cx: float = TOPSOIL_STOCKPILE_XZ.x
	var cz: float = TOPSOIL_STOCKPILE_XZ.y
	var by: float = _sample_ground(cx, cz)
	_stockpile_root.position = Vector3(cx, by, cz)
	add_child(_stockpile_root)

	_stockpile_mound = Node3D.new()
	_stockpile_mound.name = "TopsoilStockpileMound"
	_stockpile_root.add_child(_stockpile_mound)
	var m_mi := MeshInstance3D.new()
	m_mi.name = "TopsoilMoundMesh"
	m_mi.mesh = _build_organic_mound_mesh(30.0, 16.5, 2.75, cx, cz, by, 1.2)
	m_mi.material_override = _mats["dry_topsoil"]
	m_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_stockpile_mound.add_child(m_mi)

	# 4 corner boundary bollards + weathered industrial placard at South approach edge
	for bp in [Vector2(-15.5, -8.8), Vector2(15.5, -8.8), Vector2(-15.5, 8.8), Vector2(15.5, 8.8)]:
		var rel_y: float = _sample_ground(cx + bp.x, cz + bp.y) - by
		_add_box(_stockpile_root, Vector3(0.14, 1.35, 0.14), Vector3(bp.x, rel_y + 0.45, bp.y), _mats["steel_slate"], false)
		_add_box(_stockpile_root, Vector3(0.16, 0.22, 0.16), Vector3(bp.x, rel_y + 0.96, bp.y), _mats["amber_paint"], false)

	var sign_y: float = _sample_ground(cx - 6.0, cz - 9.4) - by
	var sh := Node3D.new()
	sh.name = "StockpilePlacard"
	sh.position = Vector3(-6.0, sign_y, -9.4)
	sh.rotation.y = PI
	_stockpile_root.add_child(sh)
	_add_box(sh, Vector3(0.08, 1.45, 0.08), Vector3(-1.35, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(sh, Vector3(0.08, 1.45, 0.08), Vector3(1.35, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(sh, Vector3(3.25, 0.80, 0.08), Vector3(0.0, 1.22, 0.0), _mats["steel_slate"], false)
	_add_box(sh, Vector3(3.30, 0.08, 0.10), Vector3(0.0, 1.64, 0.0), _mats["amber_paint"], false)
	var lbl := Label3D.new()
	lbl.text = "DRY TOPSOIL STOCKPILE\nTHERMAL BED & BACKFILL RESERVE"
	lbl.font_size = 30
	lbl.pixel_size = 0.0062
	lbl.outline_size = 8
	lbl.modulate = Color(0.96, 0.85, 0.48)
	lbl.position = Vector3(0.0, 1.22, 0.055)
	sh.add_child(lbl)


func _build_isru_ice_processor() -> void:
	## ISRU-ICE-01 Permafrost Melter & Slurry Processor (-84.0, +21.5):
	##  - Hero Stage 3 Pure-Gemini-Neon GLB (isru_ice_01_melter.glb via GlbAssetCache, floor-flush y_min = 0.0000 m!)
	##  - Exact pivot_manifest.json socket alignment:
	##      * Condenser_SteamVent_Top       (-3.96, 3.85, -1.66) -> GPUParticles3D condenser steam plume
	##      * FSP3_Syltherm_Supply_West     (-4.75, 0.54, -0.22) -> orange 65 kWth Syltherm-XLT supply pipe to FSP-3
	##      * FSP3_Syltherm_Return_West     (-4.75, 0.54, +0.22) -> blue   65 kWth Syltherm-XLT return pipe to FSP-3
	##      * Meltwater_50mm_Outlet_South   (-2.18, 0.64, -3.15) -> insulated South meltwater line -> 2x25 m^3 Surge Bladders
	##      * EastGrizzly_DumpTarget_Center (+3.65, 1.15,  0.00) -> CON-HAUL-01 rear-dump target anchor
	##      * DryTailings_RotaryChute_North (-3.15, 0.92, +3.15) -> North dry-tailings discharge anchor
	##  - Permafrost Cold-Buffer Pad (-98, +21.5) & Dry Basalt Tailings Pad (-84, +31.5)
	_isru_ice_root = Node3D.new()
	_isru_ice_root.name = "ISRU_ICE_01_PermafrostProcessor"
	var cx: float = ISRU_ICE_XZ.x
	var cz: float = ISRU_ICE_XZ.y
	var by: float = _sample_ground(cx, cz)
	_isru_ice_root.position = Vector3(cx, by, cz)
	add_child(_isru_ice_root)

	# 1. Flush compacted sintered basalt equipment pad (top strictly at y = 0.000 m -> zero GLB z-fight!) + Layer-1 collider
	_add_box(_isru_ice_root, Vector3(11.4, 0.16, 7.6), Vector3(0.0, -0.08, 0.0), _mats["sintered_basalt"], false)
	_add_solid_collider(_isru_ice_root, Vector3(9.58, 3.85, 6.34), Vector3(0.01, 1.925, 0.004))

	# 2. Mount Hero Stage 3 GLB (isru_ice_01_melter.glb via GlbAssetCache) floor-flush at y = 0.0000 m!
	_isru_status_beacon = null
	var melter_glb: Node3D = _load_glb_scene("res://assets/infra/isru_ice_01_melter.glb")
	if melter_glb != null:
		melter_glb.name = "ISRU_ICE_01_Model"
		melter_glb.position = Vector3.ZERO
		_isru_ice_root.add_child(melter_glb)

		# Disable shadow casting on glass & emissive beacon subnodes per pivot_manifest.json!
		for no_sh_name in ["ISRU_GaugeGlass", "ISRU_StatusBeacon"]:
			var ns_node: Node = melter_glb.find_child(no_sh_name, true, false)
			if ns_node is GeometryInstance3D:
				(ns_node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if ns_node != null:
				for ch in ns_node.find_children("*", "GeometryInstance3D", true, false):
					(ch as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

		var beacon_nd: Node = melter_glb.find_child("ISRU_StatusBeacon", true, false)
		if beacon_nd is MeshInstance3D:
			_isru_status_beacon = beacon_nd as MeshInstance3D
		elif beacon_nd != null:
			for ch_b in beacon_nd.find_children("*", "MeshInstance3D", true, false):
				_isru_status_beacon = ch_b as MeshInstance3D
				break

		# Semantic socket anchors (zero overlapping geometry; preserves test/script socket contracts!)
		var hop_anchor := Marker3D.new()
		hop_anchor.name = "EastGrizzlyDumpHopper"
		hop_anchor.position = Vector3(3.65, 1.15, 0.0)
		_isru_ice_root.add_child(hop_anchor)

		var drum_anchor := Marker3D.new()
		drum_anchor.name = "RotaryMeltDrum_MLI"
		drum_anchor.position = Vector3(-1.26, 1.67, 0.0)
		_isru_ice_root.add_child(drum_anchor)

		var chute_anchor := Marker3D.new()
		chute_anchor.name = "DryTailings_RotaryChute_North"
		chute_anchor.position = Vector3(-3.15, 0.92, 3.15)
		_isru_ice_root.add_child(chute_anchor)
	else:
		# Defensive fallback if GLB is ever absent
		_add_box(_isru_ice_root, Vector3(9.58, 1.64, 6.32), Vector3(0.0, 0.82, 0.0), _mats["steel_slate"], true)
		var fb_drum := _add_box(_isru_ice_root, Vector3(4.4, 1.35, 1.35), Vector3(-0.6, 1.95, 0.0), _mats["gold_mli"], true)
		fb_drum.name = "RotaryMeltDrum_MLI"
		var fb_hop := _add_box(_isru_ice_root, Vector3(2.8, 1.45, 3.2), Vector3(3.65, 0.72, 0.0), _mats["steel_slate"], true)
		fb_hop.name = "EastGrizzlyDumpHopper"
		_isru_status_beacon = _add_box(_isru_ice_root, Vector3(0.14, 0.14, 0.14), Vector3(-3.96, 3.68, -1.22), _mats["beacon_amber"], false)
		_isru_status_beacon.name = "ISRU_StatusBeacon"

	# 3. Condenser Steam Plume at exact pivot_manifest.json Condenser_SteamVent_Top (-3.96, 3.85, -1.66)
	_isru_steam_particles = _make_grit_particles(
		"ISRU_CondenserSteamPlume", 18, 1.35, 0.55, 1.25, 22.0,
		Vector3(0.0, 1.0, 0.0), Vector3(0.18, 0.05, 0.18),
		Vector3(0.18, 0.35, 0.0), _mats["steam_vapor"], 0.14, 0.32
	)
	_isru_steam_particles.position = Vector3(-3.96, 3.85, -1.66)
	_isru_ice_root.add_child(_isru_steam_particles)

	# Low hauler wheel-stop bumper rail cleanly East of ISRU_EastHopper_Airlock (x_max = 4.80 -> bumper at +5.10)
	_add_box(_isru_ice_root, Vector3(0.20, 0.22, 3.4), Vector3(5.10, 0.11, 0.0), _mats["amber_paint"], false)

	# 4. Insulated 65 kWth Syltherm-XLT Thermal Pipe Loop snapped flush into West flanges:
	#    FSP3_Syltherm_Supply_West (-4.75, 0.54, -0.22) [orange] & FSP3_Syltherm_Return_West (-4.75, 0.54, +0.22) [blue]
	const WEST_FLANGE_X: float = -4.75
	const WEST_STUB_X: float = -6.15
	var stub_len: float = absf(WEST_STUB_X - WEST_FLANGE_X)
	var stub_mid_x: float = (WEST_FLANGE_X + WEST_STUB_X) * 0.5
	_add_box(_isru_ice_root, Vector3(stub_len + 0.06, 0.14, 0.14), Vector3(stub_mid_x, 0.54, -0.22), _mats["glycol_return"], false)
	_add_box(_isru_ice_root, Vector3(stub_len + 0.06, 0.14, 0.14), Vector3(stub_mid_x, 0.54, 0.22), _mats["glycol_supply"], false)
	_add_box(_isru_ice_root, Vector3(0.14, 0.56, 0.72), Vector3(WEST_STUB_X, 0.26, 0.0), _mats["steel_slate"], false)

	var fsp_start := Vector2(WEST_STUB_X, 0.0)
	var fsp_end := Vector2(FSP3_WORLD_XZ.x - cx, FSP3_WORLD_XZ.y - cz)
	var fsp_vec := fsp_end - fsp_start
	var fsp_dist: float = fsp_vec.length()
	var fsp_dir: Vector2 = fsp_vec.normalized()
	var fsp_yaw: float = atan2(fsp_dir.x, fsp_dir.y)
	var pipe_segs: int = 8
	var seg_l: float = fsp_dist / float(pipe_segs)
	for pi in range(pipe_segs):
		var mid_d: float = (float(pi) + 0.5) * seg_l
		var mp: Vector2 = fsp_start + fsp_dir * mid_d
		var my: float = _sample_ground(cx + mp.x, cz + mp.y) - by
		var p_seg := Node3D.new()
		p_seg.position = Vector3(mp.x, my, mp.y)
		p_seg.rotation.y = fsp_yaw
		_isru_ice_root.add_child(p_seg)
		# Local -X = South (-0.22 orange Supply), Local +X = North (+0.22 blue Return) -> 0 crossing at West flange!
		_add_box(p_seg, Vector3(0.14, 0.14, seg_l + 0.08), Vector3(-0.22, 0.54, 0.0), _mats["glycol_return"], false)
		_add_box(p_seg, Vector3(0.14, 0.14, seg_l + 0.08), Vector3(0.22, 0.54, 0.0), _mats["glycol_supply"], false)
		_add_box(p_seg, Vector3(0.76, 0.72, 0.14), Vector3(0.0, 0.20, 0.0), _mats["steel_slate"], false)

	# 5. 2 x 25 m^3 Gold-MLI Meltwater Surge Bladders at (-84.0, +13.0) + South Pipe from Meltwater_50mm_Outlet_South (-2.18, 0.64, -3.15)
	var bl_root := Node3D.new()
	bl_root.name = "ISRU_MeltwaterSurgeBladders"
	var bl_rel_z: float = ISRU_BLADDERS_XZ.y - cz # -8.50
	var bl_y: float = _sample_ground(cx, ISRU_BLADDERS_XZ.y) - by
	bl_root.position = Vector3(0.0, bl_y, bl_rel_z)
	_isru_ice_root.add_child(bl_root)
	_add_box(bl_root, Vector3(9.4, 0.14, 5.2), Vector3(0.0, 0.05, 0.0), _mats["sintered_basalt"], false)
	var bl_c := CylinderMesh.new()
	bl_c.top_radius = 1.25
	bl_c.bottom_radius = 1.25
	bl_c.height = 4.20
	bl_c.radial_segments = 16
	for bx_off: float in [-2.35, 2.35]:
		var bmi := MeshInstance3D.new()
		bmi.mesh = bl_c
		bmi.position = Vector3(bx_off, 1.32, 0.0)
		bmi.rotation_degrees = Vector3(90.0, 0.0, 0.0)
		bmi.material_override = _mats["gold_mli"]
		bmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		bl_root.add_child(bmi)
		_add_box(bl_root, Vector3(2.65, 0.24, 0.22), Vector3(bx_off, 0.22, -1.2), _mats["steel_slate"], false)
		_add_box(bl_root, Vector3(2.65, 0.24, 0.22), Vector3(bx_off, 0.22, 1.2), _mats["steel_slate"], false)

	# Insulated 50 mm Meltwater Outlet Pipe snapped cleanly to Meltwater_50mm_Outlet_South (-2.18, 0.64, -3.15) -> Surge Bladders!
	var mw_z0: float = -3.15
	var mw_z1: float = bl_rel_z + 2.05 # -6.45 (front manifold header at North end of bladders)
	var mw_len: float = absf(mw_z1 - mw_z0)
	var mw_mid_z: float = (mw_z0 + mw_z1) * 0.5
	var mw_y_avg: float = lerpf(0.64, bl_y + 0.64, 0.5)
	_add_box(_isru_ice_root, Vector3(0.11, 0.11, mw_len + 0.06), Vector3(-2.18, mw_y_avg, mw_mid_z), _mats["white_z93"], false)
	_add_box(_isru_ice_root, Vector3(0.28, 0.66, 0.12), Vector3(-2.18, mw_y_avg - 0.34, mw_mid_z), _mats["steel_slate"], false)
	# Cross-header distributing meltwater from West bladder inlet (-2.18) across to East bladder (+2.35)
	_add_box(_isru_ice_root, Vector3(4.65, 0.11, 0.11), Vector3(0.085, bl_y + 0.64, mw_z1), _mats["white_z93"], false)
	_add_box(_isru_ice_root, Vector3(0.11, 0.11, 0.45), Vector3(2.35, bl_y + 0.64, mw_z1 - 0.20), _mats["white_z93"], false)

	# Insulated meltwater transfer line from Surge Bladders -> WTR-ROD-01 (-72, +8)
	var rod_v := Vector2(RODWELL_WORLD_XZ.x - cx, RODWELL_WORLD_XZ.y - ISRU_BLADDERS_XZ.y)
	var rod_len: float = rod_v.length()
	var rod_mid := rod_v * 0.5
	var r_pipe := Node3D.new()
	r_pipe.position = Vector3(rod_mid.x, _sample_ground(cx + rod_mid.x, ISRU_BLADDERS_XZ.y + rod_mid.y) - (by + bl_y), rod_mid.y)
	r_pipe.rotation.y = atan2(rod_v.x, rod_v.y)
	bl_root.add_child(r_pipe)
	_add_box(r_pipe, Vector3(0.18, 0.18, rod_len), Vector3(0.0, 0.34, 0.0), _mats["white_z93"], false)
	for st_z: float in [-rod_len * 0.33, 0.0, rod_len * 0.33]:
		_add_box(r_pipe, Vector3(0.36, 0.52, 0.12), Vector3(0.0, 0.14, st_z), _mats["steel_slate"], false)

	# 6. Permafrost Cold-Buffer Pad (-98.0, +21.5) — excavated frost-crusted Martian permafrost staged for ISRU-ICE-01!
	var cb_root := Node3D.new()
	cb_root.name = "PermafrostColdBufferPad"
	var cb_dx: float = ISRU_COLD_BUFFER_XZ.x - cx
	var cb_y: float = _sample_ground(ISRU_COLD_BUFFER_XZ.x, ISRU_COLD_BUFFER_XZ.y) - by
	cb_root.position = Vector3(cb_dx, cb_y, 0.0)
	_isru_ice_root.add_child(cb_root)
	_isru_cold_buffer_mound = Node3D.new()
	_isru_cold_buffer_mound.name = "ColdBufferSublimationTarpMound"
	cb_root.add_child(_isru_cold_buffer_mound)
	var cb_mi := MeshInstance3D.new()
	cb_mi.mesh = _build_organic_mound_mesh(11.0, 9.0, 1.95, ISRU_COLD_BUFFER_XZ.x, ISRU_COLD_BUFFER_XZ.y, by + cb_y, 2.7)
	cb_mi.material_override = _mats["permafrost_ice"]
	cb_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_isru_cold_buffer_mound.add_child(cb_mi)

	# 7. Dry Basalt Tailings Pad (-84.0, +31.5) receiving dewatered basalt from DryTailings_RotaryChute_North (-3.15, 0.92, +3.15)
	var tl_root := Node3D.new()
	tl_root.name = "DryBasaltTailingsPad"
	var tl_dz: float = ISRU_TAILINGS_XZ.y - cz
	var tl_y: float = _sample_ground(ISRU_TAILINGS_XZ.x, ISRU_TAILINGS_XZ.y) - by
	tl_root.position = Vector3(0.0, tl_y, tl_dz)
	_isru_ice_root.add_child(tl_root)
	_isru_tailings_mound = Node3D.new()
	_isru_tailings_mound.name = "DryBasaltTailingsMound"
	tl_root.add_child(_isru_tailings_mound)
	var tl_mi := MeshInstance3D.new()
	tl_mi.mesh = _build_organic_mound_mesh(10.5, 8.2, 1.65, ISRU_TAILINGS_XZ.x, ISRU_TAILINGS_XZ.y, by + tl_y, 4.1)
	tl_mi.material_override = _mats["sintered_basalt"]
	tl_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_isru_tailings_mound.add_child(tl_mi)

	# 8. Industrial Plant Placard cleanly South-East of GLB envelope facing West Arterial
	var pl := Node3D.new()
	pl.name = "ISRU_PlantPlacard"
	pl.position = Vector3(5.8, _sample_ground(cx + 5.8, cz - 3.8) - by, -3.8)
	pl.rotation.y = PI * 0.5
	_isru_ice_root.add_child(pl)
	_add_box(pl, Vector3(0.08, 1.45, 0.08), Vector3(-1.35, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(pl, Vector3(0.08, 1.45, 0.08), Vector3(1.35, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(pl, Vector3(3.30, 0.82, 0.08), Vector3(0.0, 1.24, 0.0), _mats["steel_slate"], false)
	_add_box(pl, Vector3(3.36, 0.08, 0.10), Vector3(0.0, 1.66, 0.0), _mats["amber_paint"], false)
	var ilbl := Label3D.new()
	ilbl.text = "ISRU-ICE-01\nPERMAFROST MELTER & WATER PLANT"
	ilbl.font_size = 30
	ilbl.pixel_size = 0.0062
	ilbl.outline_size = 8
	ilbl.modulate = Color(0.96, 0.85, 0.48)
	ilbl.position = Vector3(0.0, 1.24, 0.055)
	pl.add_child(ilbl)


func _build_stage23_hardware_staging_pad() -> void:
	## Stage 2/3 Hardware Staging Pad (-86.0, +45.5): visibly stages CON-BOR-01 micro-borer, basement
	## steel doorframes, MEP/UPS skids, ship-stair flights & South Titanium Airlock shells, depleting onto H4-H6!
	_hw_staging_root = Node3D.new()
	_hw_staging_root.name = "Stage23HardwareStagingPad"
	var cx: float = HW_STAGING_PAD_XZ.x
	var cz: float = HW_STAGING_PAD_XZ.y
	var by: float = _sample_ground(cx, cz)
	_hw_staging_root.position = Vector3(cx, by, cz)
	add_child(_hw_staging_root)
	_hw_staging_items.clear()

	_add_box(_hw_staging_root, Vector3(12.2, 0.14, 9.6), Vector3(0.0, 0.04, 0.0), _mats["sintered_basalt"], false)
	for bp in [Vector2(-6.0, -4.7), Vector2(6.0, -4.7), Vector2(-6.0, 4.7), Vector2(6.0, 4.7)]:
		_add_box(_hw_staging_root, Vector3(0.14, 1.25, 0.14), Vector3(bp.x, 0.62, bp.y), _mats["steel_slate"], false)
		_add_box(_hw_staging_root, Vector3(0.16, 0.20, 0.16), Vector3(bp.x, 1.05, bp.y), _mats["amber_paint"], false)

	# 1. CON-BOR-01 Micro-Tunneling Shield (cylindrical cutterhead on transport cradle; depletes Sol 200)
	var borer := Node3D.new()
	borer.name = "Staged_CON_BOR_01"
	borer.position = Vector3(-3.8, 0.12, -2.5)
	_hw_staging_root.add_child(borer)
	var bc := CylinderMesh.new()
	bc.top_radius = 0.85
	bc.bottom_radius = 0.85
	bc.height = 2.60
	bc.radial_segments = 16
	var bmi := MeshInstance3D.new()
	bmi.mesh = bc
	bmi.position = Vector3(0.0, 1.02, 0.0)
	bmi.rotation_degrees = Vector3(0.0, 0.0, 90.0)
	bmi.material_override = _mats["amber_paint"]
	bmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	borer.add_child(bmi)
	_add_box(borer, Vector3(2.8, 0.22, 1.8), Vector3(0.0, 0.11, 0.0), _mats["steel_slate"], false)
	_hw_staging_items.append({"node": borer, "deplete_sol": 200.0})

	# 2. Steel Doorframes & Bulkhead Collars Stack (depletes Sol 230)
	var frames := Node3D.new()
	frames.name = "Staged_BasementDoorFrames"
	frames.position = Vector3(-0.2, 0.12, -2.5)
	_hw_staging_root.add_child(frames)
	for fi in range(3):
		_add_box(frames, Vector3(2.2, 0.18, 1.5), Vector3(0.0, 0.18 + float(fi) * 0.24, 0.0), _mats["titanium"], false)
	_hw_staging_items.append({"node": frames, "deplete_sol": 230.0})

	# 3. 3 x MEP / UPS & ECLSS Skids (deplete across H4/H5/H6 Stage 2)
	var mep_sols: Array[float] = [225.0, 248.0, 270.0]
	for mi in range(3):
		var skid := Node3D.new()
		skid.name = "Staged_MEP_UPS_Skid_%d" % (mi + 1)
		skid.position = Vector3(2.8 + float(mi % 2) * 2.0, 0.12, -2.9 + float(mi / 2) * 1.9)
		_hw_staging_root.add_child(skid)
		_add_box(skid, Vector3(1.55, 1.35, 1.15), Vector3(0.0, 0.68, 0.0), _mats["white_z93"], true)
		_add_box(skid, Vector3(1.62, 0.14, 1.22), Vector3(0.0, 0.08, 0.0), _mats["amber_paint"], false)
		_hw_staging_items.append({"node": skid, "deplete_sol": mep_sols[mi]})

	# 4. 3 x Ship-Stair Flights & Living-Deck Floor Cassettes (deplete Sol 265..290)
	var stair_sols: Array[float] = [265.0, 278.0, 290.0]
	for si in range(3):
		var st_n := Node3D.new()
		st_n.name = "Staged_ShipStairFlight_%d" % (si + 1)
		st_n.position = Vector3(-3.6 + float(si) * 2.4, 0.12, 0.4)
		_hw_staging_root.add_child(st_n)
		_add_box(st_n, Vector3(1.95, 0.55, 1.10), Vector3(0.0, 0.28, 0.0), _mats["steel_slate"], true)
		_add_box(st_n, Vector3(1.90, 0.08, 1.05), Vector3(0.0, 0.58, 0.0), _mats["titanium"], false)
		_hw_staging_items.append({"node": st_n, "deplete_sol": stair_sols[si]})

	# 5. 3 x Pre-Assembled South Titanium Airlock Shells (H4 Sol 305, H5 Sol 352, H6 Sol 398)
	var al_sols: Array[float] = [305.0, 352.0, 398.0]
	for ai in range(3):
		var al := Node3D.new()
		al.name = "Staged_SouthAirlock_%s" % HAB_NAMES[ai]
		al.position = Vector3(-3.6 + float(ai) * 3.6, 0.12, 2.95)
		_hw_staging_root.add_child(al)
		_add_box(al, Vector3(3.05, 2.40, 2.20), Vector3(0.0, 1.20, 0.0), _mats["titanium"], true)
		_add_box(al, Vector3(1.05, 1.85, 0.12), Vector3(0.0, 0.98, 1.12), _mats["steel_slate"], false)
		_add_box(al, Vector3(0.42, 0.32, 0.08), Vector3(0.0, 1.42, 1.16), _mats["visor_dark"], false)
		_hw_staging_items.append({"node": al, "deplete_sol": al_sols[ai]})

	# Staging Pad Placard
	var spl := Node3D.new()
	spl.name = "HardwareStagingPlacard"
	spl.position = Vector3(6.4, 0.0, -3.5)
	spl.rotation.y = PI * 0.5
	_hw_staging_root.add_child(spl)
	_add_box(spl, Vector3(0.08, 1.40, 0.08), Vector3(-1.25, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(spl, Vector3(0.08, 1.40, 0.08), Vector3(1.25, 0.55, 0.0), _mats["steel_slate"], false)
	_add_box(spl, Vector3(3.05, 0.78, 0.08), Vector3(0.0, 1.20, 0.0), _mats["steel_slate"], false)
	_add_box(spl, Vector3(3.10, 0.08, 0.10), Vector3(0.0, 1.60, 0.0), _mats["amber_paint"], false)
	var slbl := Label3D.new()
	slbl.text = "HARDWARE STAGING PAD\nBORER · MEP · STAIRS · AIRLOCKS"
	slbl.font_size = 28
	slbl.pixel_size = 0.0060
	slbl.outline_size = 8
	slbl.modulate = Color(0.96, 0.85, 0.48)
	slbl.position = Vector3(0.0, 1.20, 0.055)
	spl.add_child(slbl)


func _build_hab_site(idx: int, hab_name: String, center_xz: Vector2) -> Dictionary:
	var h_root := Node3D.new()
	h_root.name = "Wave2_%s" % hab_name
	h_root.position = Vector3(center_xz.x, PAD_Y, center_xz.y)
	add_child(h_root)

	# --- A. STAGE 0 FLUSH SURFACE CAP (Exact 25.50 x 14.10 m MarsLandscapeBuilder cutout -> 0.000 m^2 Z-fight!) ---
	var surface_cap := Node3D.new()
	surface_cap.name = "PitSurfaceCap"
	h_root.add_child(surface_cap)
	var surface_cap_mi: MeshInstance3D = _add_box(surface_cap, Vector3(B2_PIT_WIDTH_X, 0.24, B2_PIT_DEPTH_Z), Vector3(0.0, -0.12, B2_PIT_LOCAL_Z_CENTER), _mats["pad_regolith"], false)
	surface_cap_mi.name = "PitSurfaceCapMesh"
	var surface_cap_col: CollisionShape3D = _add_solid_collider(
		surface_cap,
		Vector3(B2_PIT_WIDTH_X, 0.40, B2_PIT_DEPTH_Z),
		Vector3(0.0, -0.20, B2_PIT_LOCAL_Z_CENTER)
	)

	# --- A2. STAGE 1A PROGRESSIVE SHALLOW TOPSOIL-FURROW SCRAPE DECAL (0 < depth <= 0.22 m, matte DIFFUSE_BURLEY!) ---
	var scrape_sh := Shader.new()
	scrape_sh.code = """
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley;

uniform float scrape_progress : hint_range(0.0, 1.0) = 0.25;

varying vec2 v_uv;

float h21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x), u.y);
}

void vertex() {
	v_uv = UV;
}

void fragment() {
	// Feathered organic RASSOR parallel E-W strip furrows right beneath both active excavators!
	float n = vnoise(v_uv * vec2(14.0, 8.0)) * 0.12;
	float edge_x = smoothstep(0.0, 0.08, v_uv.x) * smoothstep(1.0, 0.92, v_uv.x);
	float edge_z = smoothstep(0.0, 0.10, v_uv.y) * smoothstep(1.0, 0.90, v_uv.y);
	// Center freshly cut furrow strips across active RASSOR cut lanes (v_uv.y in [0.30..0.92])
	float lane_band = smoothstep(0.20, 0.34, v_uv.y);
	float prog_mask = smoothstep(scrape_progress + 0.32, scrape_progress - 0.12, abs(v_uv.x - 0.50) * 0.90 + abs(v_uv.y - 0.62) * 0.85 + n);
	float furrow = 0.5 + 0.5 * sin(v_uv.y * 58.0 + vnoise(v_uv * 16.0) * 1.2);
	float grit = vnoise(v_uv * vec2(48.0, 28.0));
	vec3 fresh_ochre = mix(vec3(0.20, 0.095, 0.048), vec3(0.32, 0.155, 0.082), furrow * 0.52 + grit * 0.48);
	ALBEDO = fresh_ochre;
	ALPHA = clamp(edge_x * edge_z * lane_band * max(prog_mask, scrape_progress * 0.88) * 0.86, 0.0, 0.86);
	ROUGHNESS = 0.97;
	SPECULAR = 0.04;
	METALLIC = 0.0;
}
"""
	var scrape_mat := ShaderMaterial.new()
	scrape_mat.shader = scrape_sh
	scrape_mat.set_shader_parameter("scrape_progress", 0.25)
	var scrape_pm := PlaneMesh.new()
	scrape_pm.size = Vector2(B2_PIT_WIDTH_X - 1.2, B2_PIT_DEPTH_Z - 1.0)
	var scrape_decal := MeshInstance3D.new()
	scrape_decal.name = "TopsoilScrapeDecal"
	scrape_decal.mesh = scrape_pm
	scrape_decal.position = Vector3(0.0, 0.015, B2_PIT_LOCAL_Z_CENTER)
	scrape_decal.material_override = scrape_mat
	scrape_decal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	scrape_decal.visible = false
	h_root.add_child(scrape_decal)

	# --- B. STAGE 1A/1B OVERSIZED PERMAFROST EXCAVATION PIT (25.50 x 14.10 m, depth -> 3.83 m!) ---
	var pit := Node3D.new()
	pit.name = "ExcavationPit"
	h_root.add_child(pit)

	var pit_floor := Node3D.new()
	pit_floor.name = "PitFloor"
	pit.add_child(pit_floor)
	_add_box(pit_floor, Vector3(B2_PIT_WIDTH_X - 0.02, 0.24, B2_PIT_DEPTH_Z - 0.02), Vector3(0.0, -0.12, B2_PIT_LOCAL_Z_CENTER), _mats["regolith"], false)
	var permafrost_mi: MeshInstance3D = _add_box(
		pit_floor,
		Vector3(B2_PIT_WIDTH_X - 0.60, 0.08, B2_PIT_DEPTH_Z - 0.60),
		Vector3(0.0, 0.02, B2_PIT_LOCAL_Z_CENTER),
		_mats["permafrost_ice"],
		false
	)
	permafrost_mi.name = "PermafrostIceFloor"
	var pit_floor_col: CollisionShape3D = _add_solid_collider(
		pit_floor,
		Vector3(B2_PIT_WIDTH_X - 0.02, 0.40, B2_PIT_DEPTH_Z - 0.02),
		Vector3(0.0, -0.20, B2_PIT_LOCAL_Z_CENTER)
	)

	# Stratified battered pit walls (~68-74 deg sloped excavation faces, upper dusty regolith over dark blue-grey permafrost!)
	var pit_walls := Node3D.new()
	pit_walls.name = "PitWalls"
	pit.add_child(pit_walls)
	_build_battered_pit_walls(pit_walls, idx)

	# Walkable removable 14.52 m (14.8 deg) SW excavator haul ramp (cuts back cleanly before rampless crane extraction!)
	var pit_ramp := Node3D.new()
	pit_ramp.name = "PitHaulRamp"
	pit.add_child(pit_ramp)
	_add_box(pit_ramp, Vector3(14.52, 0.36, 3.60), Vector3(0.0, -0.18, 0.0), _mats["regolith"], false)
	_add_box(pit_ramp, Vector3(14.52, 0.20, 0.24), Vector3(0.0, 0.06, 1.72), _mats["amber_paint"], false)
	var pit_ramp_col: CollisionShape3D = _add_solid_collider(pit_ramp, Vector3(14.52, 0.42, 3.60), Vector3(0.0, -0.21, 0.0))

	# Organic sloped regolith spoil berms along North & West edges of pit (ZERO rectangular prism blocks!)
	var spoil_rim := Node3D.new()
	spoil_rim.name = "ExcavatedSpoilRim"
	pit.add_child(spoil_rim)
	var north_berm := MeshInstance3D.new()
	north_berm.name = "NorthSpoilBerm"
	north_berm.mesh = _build_organic_spoil_berm_mesh(B2_PIT_WIDTH_X + 1.8, 3.10, 0.88, true, float(idx) * 1.9 + 0.4)
	north_berm.position = Vector3(0.0, 0.0, B2_PIT_Z1 - BLOCK2_CENTER_Z + 1.65)
	north_berm.material_override = _mats["regolith"]
	north_berm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	spoil_rim.add_child(north_berm)

	var west_berm := MeshInstance3D.new()
	west_berm.name = "WestSpoilBerm"
	west_berm.mesh = _build_organic_spoil_berm_mesh(B2_PIT_DEPTH_Z - 1.4, 2.55, 0.68, false, float(idx) * 2.3 + 1.1)
	west_berm.position = Vector3(-B2_PIT_HALF_X - 1.45, 0.0, B2_PIT_LOCAL_Z_CENTER + 0.65)
	west_berm.material_override = _mats["regolith"]
	west_berm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	spoil_rim.add_child(west_berm)

	# --- C. STAGE 1B SCRAPED DRY-TOPSOIL THERMAL INSULATION BED & WALL LINER ---
	var dry_liner := Node3D.new()
	dry_liner.name = "DryTopsoilThermalLiner"
	h_root.add_child(dry_liner)
	var liner_bed := Node3D.new()
	liner_bed.name = "DryTopsoilSubfloorBed"
	dry_liner.add_child(liner_bed)
	_add_box(liner_bed, Vector3(B2_PIT_WIDTH_X - 0.45, 1.03, B2_PIT_DEPTH_Z - 0.45), Vector3(0.0, 0.0, B2_PIT_LOCAL_Z_CENTER), _mats["dry_topsoil"], false)
	var liner_walls := Node3D.new()
	liner_walls.name = "DryTopsoilWallLiner"
	liner_walls.position = Vector3(0.0, THERMAL_BED_LOCAL_Y, 0.0)
	dry_liner.add_child(liner_walls)
	# Warm dusty rusty-ochre dry-topsoil wall liner rising cleanly UP from thermal bed (-2.80 m -> -0.08 m)!
	for sz_edge: float in [B2_PIT_Z0 - BLOCK2_CENTER_Z, B2_PIT_Z1 - BLOCK2_CENTER_Z]:
		var sgn_z: float = -1.0 if sz_edge < 0.0 else 1.0
		_add_box(liner_walls, Vector3(B2_PIT_WIDTH_X - 1.10, 2.72, 0.36), Vector3(0.0, 1.36, sz_edge - sgn_z * 0.62), _mats["dry_topsoil"], false)
	for sx_edge: float in [-B2_PIT_HALF_X, B2_PIT_HALF_X]:
		var sgn_x: float = -1.0 if sx_edge < 0.0 else 1.0
		_add_box(liner_walls, Vector3(0.36, 2.72, B2_PIT_DEPTH_Z - 1.10), Vector3(sx_edge - sgn_x * 0.62, 1.36, B2_PIT_LOCAL_Z_CENTER), _mats["dry_topsoil"], false)

	# --- D. STAGE 2+ EXACT-CUTOUT 1.60 m ANNULAR DRY-TOPSOIL BACKFILL COLLAR (0.000 m^2 overlap w/ GradedOutpostPad!) ---
	var annular_collar := Node3D.new()
	annular_collar.name = "AnnularThermalBackfillCollar"
	h_root.add_child(annular_collar)
	var collar_specs: Array = [
		# [name, size_x, size_z, cx, cz] — strictly flush inside [-12.75..+12.75] x [-7.25..+6.85], ZERO corner overlap!
		["WestCollar", B2_THERMAL_LINER_M, B2_PIT_DEPTH_Z, -(B2_HAB_HALF_X + B2_THERMAL_LINER_M * 0.5), B2_PIT_LOCAL_Z_CENTER],
		["EastCollar", B2_THERMAL_LINER_M, B2_PIT_DEPTH_Z, (B2_HAB_HALF_X + B2_THERMAL_LINER_M * 0.5), B2_PIT_LOCAL_Z_CENTER],
		["SouthCollar", B2_HAB_HALF_X * 2.0, B2_THERMAL_LINER_M, 0.0, -6.45], # directly supports South EVA airlock & ramp!
		["NorthCollar", B2_HAB_HALF_X * 2.0, B2_THERMAL_LINER_M, 0.0, 6.05],
	]
	var collar_strips: Array = []
	var collar_cols: Array = []
	for cs_spec in collar_specs:
		var cname: String = str(cs_spec[0])
		var sx: float = float(cs_spec[1])
		var sz: float = float(cs_spec[2])
		var cx: float = float(cs_spec[3])
		var cz: float = float(cs_spec[4])
		var strip_mi: MeshInstance3D = _add_box(annular_collar, Vector3(sx, 2.80, sz), Vector3(cx, -1.40, cz), _mats["dry_topsoil_compacted"], false)
		strip_mi.name = cname
		collar_strips.append(strip_mi)
		var col_s: CollisionShape3D = _add_solid_collider(h_root, Vector3(sx, 0.50, sz), Vector3(cx, -0.25, cz))
		col_s.name = cname + "_Col"
		col_s.disabled = true
		collar_cols.append(col_s)

	# --- E. STAGE 3 PROXY SOUTH-FACING AIRLOCK & GROWING 30 mm RIBBED LAVACRETE SHELL ---
	# Aligned strictly to rotated SiteBuilder South-facing footprint (z_local in [-5.80 .. +5.40])
	# Hidden the instant SiteBuilder's real walkable LivingShell appears!
	var fixtures := Node3D.new()
	fixtures.name = "PrePlacedAirlockAndBucks"
	h_root.add_child(fixtures)
	var south_wall_z: float = -5.65 # world z = +24.35
	var al_z: float = south_wall_z - 1.35 # world z = +23.00 (protruding South onto North Street!)
	_add_box(fixtures, Vector3(3.40, 2.75, 2.55), Vector3(0.0, SLAB_THICK + 1.375, al_z), _mats["titanium"], true)
	_add_box(fixtures, Vector3(1.15, 2.05, 0.12), Vector3(0.0, SLAB_THICK + 1.08, al_z - 1.28), _mats["steel_slate"], false)
	_add_box(fixtures, Vector3(0.45, 0.35, 0.08), Vector3(0.0, SLAB_THICK + 1.55, al_z - 1.32), _mats["visor_dark"], false)
	_add_box(fixtures, Vector3(3.90, 2.95, 0.65), Vector3(0.0, SLAB_THICK + 1.475, south_wall_z), _mats["titanium"], false)
	for bx in [-4.5, 4.5]:
		_add_box(fixtures, Vector3(0.14, 2.25, 1.40), Vector3(bx, SLAB_THICK + 1.125, -1.8), _mats["steel_slate"], false)
		_add_box(fixtures, Vector3(0.14, 2.25, 1.40), Vector3(bx, SLAB_THICK + 1.125, 1.8), _mats["steel_slate"], false)

	var walls := Node3D.new()
	walls.name = "LavacreteWalls"
	walls.position = Vector3(0.0, SLAB_THICK, 0.0)
	h_root.add_child(walls)
	var w_full: float = BLOCK2_HALF_W * 2.0
	var d_full: float = BLOCK2_LOCAL_Z_MAX - BLOCK2_LOCAL_Z_MIN # 11.20
	var z_mid: float = (BLOCK2_LOCAL_Z_MIN + BLOCK2_LOCAL_Z_MAX) * 0.5 # -0.20
	# North unbroken wall (z_local = +5.25)
	_add_box(walls, Vector3(w_full, WALL_MAX_H, WALL_THICK), Vector3(0.0, WALL_MAX_H * 0.5, BLOCK2_LOCAL_Z_MAX - WALL_THICK * 0.5), _mats["lavacrete_ribbed"], true)
	# South wall split left/right around embedded South-facing titanium EVA airlock!
	var side_span: float = BLOCK2_HALF_W - 1.90
	_add_box(walls, Vector3(side_span, WALL_MAX_H, WALL_THICK), Vector3(-BLOCK2_HALF_W + side_span * 0.5, WALL_MAX_H * 0.5, south_wall_z), _mats["lavacrete_ribbed"], true)
	_add_box(walls, Vector3(side_span, WALL_MAX_H, WALL_THICK), Vector3(BLOCK2_HALF_W - side_span * 0.5, WALL_MAX_H * 0.5, south_wall_z), _mats["lavacrete_ribbed"], true)
	# West & East gable walls
	_add_box(walls, Vector3(WALL_THICK, WALL_MAX_H, d_full - WALL_THICK), Vector3(-BLOCK2_HALF_W + WALL_THICK * 0.5, WALL_MAX_H * 0.5, z_mid), _mats["lavacrete_ribbed"], true)
	_add_box(walls, Vector3(WALL_THICK, WALL_MAX_H, d_full - WALL_THICK), Vector3(BLOCK2_HALF_W - WALL_THICK * 0.5, WALL_MAX_H * 0.5, z_mid), _mats["lavacrete_ribbed"], true)

	var wall_col: CollisionShape3D = _add_solid_collider(
		h_root,
		Vector3(w_full, WALL_MAX_H, d_full),
		Vector3(0.0, SLAB_THICK + WALL_MAX_H * 0.5, z_mid)
	)
	wall_col.disabled = true

	# --- F. STAGE 4 ROOFING HANDLED 1:1 BY SiteBuilder CURVED CHAPEA RoofPanel_00..11 (ZERO FLAT PROXY BOXES!) ---
	# Pressure-test markers & green pressurized standby beacon (over South airlock!)
	var seal_markers := Node3D.new()
	seal_markers.name = "PressureTestMarkers"
	h_root.add_child(seal_markers)
	_add_box(seal_markers, Vector3(0.45, 0.55, 0.25), Vector3(2.4, SLAB_THICK + 1.2, al_z - 1.3), _mats["amber_paint"], false)
	_add_box(seal_markers, Vector3(0.18, 0.18, 0.18), Vector3(2.4, SLAB_THICK + 1.65, al_z - 1.3), _mats["beacon_amber"], false)

	var standby_beacon := Node3D.new()
	standby_beacon.name = "StandbyGreenBeacon"
	h_root.add_child(standby_beacon)
	_add_box(standby_beacon, Vector3(0.12, 0.55, 0.12), Vector3(1.25, SLAB_THICK + 3.0, al_z - 0.6), _mats["steel_slate"], false)
	_add_box(standby_beacon, Vector3(0.24, 0.24, 0.24), Vector3(1.25, SLAB_THICK + 3.35, al_z - 0.6), _mats["beacon_green"], false)

	# --- G. STAGE 5 REALISTIC RADIAL-FEATHERED SPECKLED LAVACRETE DUST DRIFTS (8 room-ordered clusters!) ---
	# Coordinates in h_root local space (h_root at (hx, PAD_Y=-0.02, 30.0); rotated SiteBuilder maps (lx, ly, lz) -> (hx - lx, ly, 30 - lz))
	var dust_root := Node3D.new()
	dust_root.name = "HabInteriorDust"
	dust_root.visible = false
	h_root.add_child(dust_root)
	var up_y: float = LIVING_FLOOR_WORLD_Y - PAD_Y # +0.21 local
	var dn_y: float = BASEMENT_FLOOR_WORLD_Y - PAD_Y # -2.66 local
	var dust_room_centers: Array[Vector3] = [
		Vector3(7.6, up_y, 3.6),   # 0: berth1 (rotated)
		Vector3(7.6, up_y, 1.1),   # 1: berth2
		Vector3(-7.6, up_y, 3.6),  # 2: berth3
		Vector3(-7.6, up_y, 1.1),  # 3: berth4
		Vector3(0.0, up_y, 2.2),   # 4: hygiene / central corridor
		Vector3(-5.8, up_y, -3.1), # 5: galley / dining
		Vector3(2.2, up_y, -3.0),  # 6: common hall & lounge
		Vector3(0.0, dn_y, 0.0),   # 7: basement spine & bays
	]
	var dust_clusters: Array = []
	var dust_decal_mesh := PlaneMesh.new()
	dust_decal_mesh.size = Vector2(2.45, 2.00)
	var dust_crumb_mesh := BoxMesh.new()
	dust_crumb_mesh.size = Vector3(0.032, 0.012, 0.024)
	for di in range(dust_room_centers.size()):
		var cl := Node3D.new()
		cl.name = "DustCluster_%d" % di
		cl.position = dust_room_centers[di]
		dust_root.add_child(cl)
		# Thin radial-feathered speckled matte terracotta-buff dust drift patches + fine 2-3 cm basalt mortar grit!
		var drift_offsets: Array = [
			[Vector3(0.0, 0.005, 0.0), Vector3(1.15, 1.0, 0.95), 0.22],
			[Vector3(1.05, 0.006, -0.52), Vector3(0.88, 1.0, 0.72), -0.58],
			[Vector3(-0.98, 0.007, 0.56), Vector3(0.96, 1.0, 0.80), 0.84],
		]
		for doff in drift_offsets:
			var dmi := MeshInstance3D.new()
			dmi.mesh = dust_decal_mesh
			dmi.position = doff[0] as Vector3
			dmi.scale = doff[1] as Vector3
			dmi.rotation.y = float(doff[2])
			dmi.material_override = _mats["printing_dust"]
			dmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			cl.add_child(dmi)
		for ci_g in range(5):
			var c_ang: float = float(ci_g) * 1.28 + float(di) * 0.7
			var c_rad: float = 0.22 + 0.14 * float(ci_g)
			var cmi := MeshInstance3D.new()
			cmi.mesh = dust_crumb_mesh
			cmi.position = Vector3(cos(c_ang) * c_rad, 0.006, sin(c_ang) * c_rad)
			cmi.rotation.y = c_ang * 1.7
			cmi.scale = Vector3(lerpf(0.7, 1.4, fposmod(c_ang, 1.0)), 1.0, lerpf(0.7, 1.3, fposmod(c_ang * 1.3, 1.0)))
			cmi.material_override = _mats["mortar_crumb"]
			cmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			cl.add_child(cmi)
		# Extra speckled sweep drifts along Common Hall & Galley on cluster 6
		if di == 6:
			for ex_off in [Vector3(-2.6, 0.005, 0.25), Vector3(2.8, 0.006, -0.15), Vector3(-4.8, 0.005, -0.35), Vector3(0.8, 0.007, 0.65), Vector3(-6.2, 0.006, 0.15)]:
				var emi := MeshInstance3D.new()
				emi.mesh = dust_decal_mesh
				emi.position = ex_off
				emi.scale = Vector3(1.18, 1.0, 0.92)
				emi.rotation.y = ex_off.x * 0.42
				emi.material_override = _mats["printing_dust"]
				emi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				cl.add_child(emi)
				var gmi := MeshInstance3D.new()
				gmi.mesh = dust_crumb_mesh
				gmi.position = ex_off + Vector3(0.28, 0.006, 0.16)
				gmi.rotation.y = ex_off.x * 1.1
				gmi.material_override = _mats["mortar_crumb"]
				gmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				cl.add_child(gmi)
		dust_clusters.append(cl)

	# --- H. STAGE 6 STAGED FLAT-PACK FURNITURE CRATES & HAND-TRUCK (8 stacks disappearing 1..8!) ---
	var crates_root := Node3D.new()
	crates_root.name = "HabFurnitureCrates"
	crates_root.visible = false
	h_root.add_child(crates_root)
	var crate_stacks: Array = []
	for ci in range(FURNITURE_ROOMS_PER_HAB):
		var st_node := Node3D.new()
		st_node.name = "FlatPackCrate_%d" % ci
		var col_i: int = ci % 4
		var row_i: int = ci / 4
		var cx: float = -2.2 + float(col_i) * 1.35
		var cz: float = -3.35 + float(row_i) * 1.05 # Common hall near South airlock entry!
		st_node.position = Vector3(cx, up_y, cz)
		crates_root.add_child(st_node)
		# Lower large plywood/cardboard furniture box + upper flat-pack panel box + strapping bands
		_add_box(st_node, Vector3(1.05, 0.56, 0.76), Vector3(0.0, 0.28, 0.0), _mats["cardboard_crate"], false)
		_add_box(st_node, Vector3(0.92, 0.36, 0.64), Vector3(0.04, 0.74, -0.02), _mats["birch_flatpack"], false)
		_add_box(st_node, Vector3(1.07, 0.04, 0.06), Vector3(0.0, 0.42, 0.0), _mats["amber_paint"], false)
		crate_stacks.append(st_node)
	# Red-slate steel 2-wheel hand-truck parked beside staged crates
	var dolly := Node3D.new()
	dolly.name = "CrewHandTruck"
	dolly.position = Vector3(3.15, up_y, -3.25)
	dolly.rotation.y = -0.55
	crates_root.add_child(dolly)
	_add_box(dolly, Vector3(0.46, 0.04, 0.32), Vector3(0.0, 0.06, -0.14), _mats["steel_slate"], false)
	_add_box(dolly, Vector3(0.04, 1.18, 0.04), Vector3(-0.20, 0.62, 0.0), _mats["amber_paint"], false)
	_add_box(dolly, Vector3(0.04, 1.18, 0.04), Vector3(0.20, 0.62, 0.0), _mats["amber_paint"], false)
	_add_box(dolly, Vector3(0.44, 0.05, 0.04), Vector3(0.0, 1.18, 0.0), _mats["steel_slate"], false)
	var dw_cyl := CylinderMesh.new()
	dw_cyl.top_radius = 0.095
	dw_cyl.bottom_radius = 0.095
	dw_cyl.height = 0.05
	dw_cyl.radial_segments = 12
	for wx_d: float in [-0.24, 0.24]:
		var wmi := MeshInstance3D.new()
		wmi.mesh = dw_cyl
		wmi.position = Vector3(wx_d, 0.095, 0.08)
		wmi.rotation_degrees = Vector3(0.0, 0.0, 90.0)
		wmi.material_override = _mats["epdm_black"]
		wmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		dolly.add_child(wmi)

	# --- I. EXTERIOR SOUTH-AIRLOCK UNLOADING PALLET & HAND-CART (Stage 5 dust bags / Stage 6 flat-pack boxes!) ---
	var ext_pallet := Node3D.new()
	ext_pallet.name = "ExteriorAirlockStagingPallet"
	ext_pallet.position = Vector3(2.45, 0.0, -11.95) # World (hx + 2.45, PAD_Y, 18.05) right beside South ramp toe!
	ext_pallet.visible = false
	h_root.add_child(ext_pallet)
	# Aluminum cargo pallet deck + fork runners
	_add_box(ext_pallet, Vector3(1.85, 0.10, 1.45), Vector3(0.0, 0.14, 0.0), _mats["titanium"], true)
	for rx: float in [-0.72, 0.0, 0.72]:
		_add_box(ext_pallet, Vector3(0.12, 0.09, 1.40), Vector3(rx, 0.045, 0.0), _mats["steel_slate"], false)
	# Stage 5 cargo: sealed HEPA waste disposal drums & dust-collection bags
	var ext_dust_bags := Node3D.new()
	ext_dust_bags.name = "PalletDustWasteBags"
	ext_pallet.add_child(ext_dust_bags)
	var drum_c := CylinderMesh.new()
	drum_c.top_radius = 0.26
	drum_c.bottom_radius = 0.26
	drum_c.height = 0.78
	drum_c.radial_segments = 14
	for dpos in [Vector3(-0.48, 0.58, -0.25), Vector3(0.14, 0.58, -0.22), Vector3(-0.18, 0.58, 0.32)]:
		var dmi_p := MeshInstance3D.new()
		dmi_p.mesh = drum_c
		dmi_p.position = dpos
		dmi_p.material_override = _mats["fiber_yellow"]
		dmi_p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		ext_dust_bags.add_child(dmi_p)
	_add_box(ext_dust_bags, Vector3(0.54, 0.42, 0.46), Vector3(0.52, 0.40, 0.24), _mats["coverall_slate"], false)
	# Stage 6 cargo: strapped flat-pack furniture cartons ready to haul through South airlock
	var ext_boxes := Node3D.new()
	ext_boxes.name = "PalletFlatPackBoxes"
	ext_pallet.add_child(ext_boxes)
	_add_box(ext_boxes, Vector3(1.48, 0.56, 1.12), Vector3(-0.08, 0.47, 0.0), _mats["cardboard_crate"], true)
	_add_box(ext_boxes, Vector3(1.26, 0.42, 0.96), Vector3(-0.04, 0.96, -0.02), _mats["birch_flatpack"], true)
	_add_box(ext_boxes, Vector3(1.52, 0.05, 0.08), Vector3(-0.08, 0.65, 0.0), _mats["amber_paint"], false)
	# Compact aluminum unloading hand-cart parked beside pallet
	var ext_cart := Node3D.new()
	ext_cart.name = "ExteriorHandCart"
	ext_cart.position = Vector3(-1.18, 0.0, 0.15)
	ext_cart.rotation.y = 0.42
	ext_pallet.add_child(ext_cart)
	_add_box(ext_cart, Vector3(0.54, 0.05, 0.42), Vector3(0.0, 0.08, -0.16), _mats["titanium"], false)
	_add_box(ext_cart, Vector3(0.045, 1.22, 0.045), Vector3(-0.22, 0.64, 0.0), _mats["amber_paint"], false)
	_add_box(ext_cart, Vector3(0.045, 1.22, 0.045), Vector3(0.22, 0.64, 0.0), _mats["amber_paint"], false)
	_add_box(ext_cart, Vector3(0.48, 0.05, 0.045), Vector3(0.0, 1.22, 0.0), _mats["steel_slate"], false)

	return {
		"idx": idx,
		"name": hab_name,
		"root": h_root,
		"surface_cap": surface_cap,
		"surface_cap_mi": surface_cap_mi,
		"surface_cap_col": surface_cap_col,
		"scrape_decal": scrape_decal,
		"scrape_mat": scrape_mat,
		"pit": pit,
		"pit_floor": pit_floor,
		"pit_floor_col": pit_floor_col,
		"permafrost_floor": permafrost_mi,
		"pit_walls": pit_walls,
		"pit_ramp": pit_ramp,
		"pit_ramp_col": pit_ramp_col,
		"spoil_rim": spoil_rim,
		"dry_liner": dry_liner,
		"dry_liner_bed": liner_bed,
		"dry_liner_walls": liner_walls,
		"annular_collar": annular_collar,
		"collar_strips": collar_strips,
		"collar_cols": collar_cols,
		"fixtures": fixtures,
		"walls": walls,
		"wall_collider": wall_col,
		"seal_markers": seal_markers,
		"standby_beacon": standby_beacon,
		"dust_root": dust_root,
		"dust_clusters": dust_clusters,
		"crates_root": crates_root,
		"crate_stacks": crate_stacks,
		"ext_pallet": ext_pallet,
		"ext_pallet_dust_bags": ext_dust_bags,
		"ext_pallet_boxes": ext_boxes,
	}


func _append_oriented_quad(st: SurfaceTool, p00: Vector3, p10: Vector3, p11: Vector3, p01: Vector3, desired_n: Vector3) -> void:
	var n_chk: Vector3 = (p11 - p00).cross(p10 - p00)
	if n_chk.dot(desired_n) >= 0.0:
		st.add_vertex(p00); st.add_vertex(p10); st.add_vertex(p11)
		st.add_vertex(p00); st.add_vertex(p11); st.add_vertex(p01)
	else:
		st.add_vertex(p00); st.add_vertex(p11); st.add_vertex(p10)
		st.add_vertex(p00); st.add_vertex(p01); st.add_vertex(p11)


func _build_battered_pit_walls(parent: Node3D, seed_idx: int) -> void:
	## Sculpted battered pit perimeter (~68-74 deg inward slope, zero artificial 90-deg box cliffs!)
	## Strictly aligned to exact cutout edges (±12.75, -7.25..+6.85) with y_top = -0.004 (-0.024 world) -> 0 Z-fight!
	var x_out: float = B2_PIT_HALF_X
	var z_s_out: float = B2_PIT_Z0 - BLOCK2_CENTER_Z
	var z_n_out: float = B2_PIT_Z1 - BLOCK2_CENTER_Z
	var y_top: float = -0.004
	var y_mid: float = -1.25
	var y_bot: float = -PIT_MAX_DEPTH_M - 0.08
	var batter_mid: float = 0.24
	var batter_bot: float = 0.72 # stays > 0.85 m clear of basement outer wall (11.15 vs 12.03)!
	var seed_ph: float = float(seed_idx) * 1.73

	for band in range(2):
		var y0: float = y_top if band == 0 else y_mid
		var y1: float = y_mid if band == 0 else y_bot
		var b0: float = 0.0 if band == 0 else batter_mid
		var b1: float = batter_mid if band == 0 else batter_bot
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_smooth_group(0)

		# 4 faces: [p_start_2d, p_end_2d, inward_normal_2d, seg_count]
		var faces: Array = [
			[Vector2(-x_out, z_s_out), Vector2(x_out, z_s_out), Vector2(0.0, 1.0), 16],  # South face -> faces +Z
			[Vector2(x_out, z_n_out), Vector2(-x_out, z_n_out), Vector2(0.0, -1.0), 16], # North face -> faces -Z
			[Vector2(-x_out, z_n_out), Vector2(-x_out, z_s_out), Vector2(1.0, 0.0), 10], # West face -> faces +X
			[Vector2(x_out, z_s_out), Vector2(x_out, z_n_out), Vector2(-1.0, 0.0), 10],  # East face -> faces -X
		]
		for f_def in faces:
			var a2: Vector2 = f_def[0] as Vector2
			var b2: Vector2 = f_def[1] as Vector2
			var in2: Vector2 = f_def[2] as Vector2
			var n_seg: int = int(f_def[3])
			var want_n := Vector3(in2.x, 0.25, in2.y).normalized()
			for si in range(n_seg):
				var u0: float = float(si) / float(n_seg)
				var u1: float = float(si + 1) / float(n_seg)
				var q0: Vector2 = a2.lerp(b2, u0)
				var q1: Vector2 = a2.lerp(b2, u1)
				# Clamp corner batter so adjacent faces meet cleanly at battered corners
				var wob0: float = 0.06 * sin(u0 * TAU * 3.0 + seed_ph) * sin(u0 * PI)
				var wob1: float = 0.06 * sin(u1 * TAU * 3.0 + seed_ph) * sin(u1 * PI)
				var top0_2: Vector2 = Vector2(
					clampf(q0.x + in2.x * b0, -(x_out - b0), x_out - b0),
					clampf(q0.y + in2.y * b0, z_s_out + b0, z_n_out - b0)
				)
				var top1_2: Vector2 = Vector2(
					clampf(q1.x + in2.x * b0, -(x_out - b0), x_out - b0),
					clampf(q1.y + in2.y * b0, z_s_out + b0, z_n_out - b0)
				)
				var bot0_2: Vector2 = Vector2(
					clampf(q0.x + in2.x * (b1 + wob0), -(x_out - b1), x_out - b1),
					clampf(q0.y + in2.y * (b1 + wob0), z_s_out + b1, z_n_out - b1)
				)
				var bot1_2: Vector2 = Vector2(
					clampf(q1.x + in2.x * (b1 + wob1), -(x_out - b1), x_out - b1),
					clampf(q1.y + in2.y * (b1 + wob1), z_s_out + b1, z_n_out - b1)
				)
				_append_oriented_quad(
					st,
					Vector3(top0_2.x, y0, top0_2.y),
					Vector3(top1_2.x, y0, top1_2.y),
					Vector3(bot1_2.x, y1, bot1_2.y),
					Vector3(bot0_2.x, y1, bot0_2.y),
					want_n
				)
		st.generate_normals()
		var mi := MeshInstance3D.new()
		mi.name = "PitWallUpperRegolith" if band == 0 else "PitWallLowerPermafrost"
		mi.mesh = st.commit()
		mi.material_override = _mats["regolith"] if band == 0 else _mats["permafrost_wall"]
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mi)


func _build_organic_spoil_berm_mesh(length_m: float, width_m: float, peak_h: float, along_x: bool, seed_ph: float) -> ArrayMesh:
	## Generates a sculpted, organically undulating trapezoidal/rounded regolith spoil berm ArrayMesh
	## tapering smoothly below grade (-0.12 m) at both ends and flanks (ZERO sharp box edges!).
	const N_LEN: int = 22
	const N_WID: int = 10
	var grid: Array = []
	for iw in range(N_WID + 1):
		var row: Array[Vector3] = []
		var tw: float = (float(iw) / float(N_WID)) * 2.0 - 1.0 # -1 .. +1 across width
		var env_w: float = pow(maxf(0.0, 1.0 - absf(tw)), 1.25)
		for il in range(N_LEN + 1):
			var tl: float = (float(il) / float(N_LEN)) * 2.0 - 1.0 # -1 .. +1 along length
			var env_l: float = _smoothstep01(clampf((1.0 - absf(tl)) / 0.24, 0.0, 1.0))
			var undul: float = 0.84 + 0.14 * sin(tl * 8.5 + seed_ph) + 0.08 * cos(tl * 15.0 - tw * 2.1 + seed_ph)
			var h: float = lerpf(-0.12, peak_h * undul, env_w * env_l)
			var l_coord: float = tl * (length_m * 0.5)
			var w_coord: float = tw * (width_m * 0.5)
			if along_x:
				row.append(Vector3(l_coord, h, w_coord))
			else:
				row.append(Vector3(w_coord, h, l_coord))
		grid.append(row)

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	for iw in range(N_WID):
		var r0: Array = grid[iw]
		var r1: Array = grid[iw + 1]
		for il in range(N_LEN):
			_append_oriented_quad(st, r0[il] as Vector3, r0[il + 1] as Vector3, r1[il + 1] as Vector3, r1[il] as Vector3, Vector3.UP)
	st.generate_normals()
	return st.commit()


func _build_interior_human_crew() -> void:
	## Builds 4 lightweight human construction-crew workers in utility coveralls & dust visors
	## with animated 3D push-brooms, wheeled HEPA shop-vacs & flat-pack furniture boxes (ZERO robots!).
	_interior_crew_root = Node3D.new()
	_interior_crew_root.name = "Block2InteriorHumanCrew"
	_interior_crew_root.visible = false
	add_child(_interior_crew_root)
	_interior_workers.clear()

	var defs: Array = [
		{"name": "Nadya", "trim": Color(0.84, 0.36, 0.14), "broom": true},
		{"name": "Mateo", "trim": Color(0.18, 0.64, 0.56), "broom": false},
		{"name": "Cal", "trim": Color(0.24, 0.48, 0.74), "broom": true},
		{"name": "Dr. Samira", "trim": Color(0.88, 0.88, 0.86), "broom": false},
	]
	for d in defs:
		var w_root := Node3D.new()
		w_root.name = "FitoutCrew_%s" % str(d["name"]).replace(" ", "_").replace(".", "")
		_interior_crew_root.add_child(w_root)

		var trim_mat := StandardMaterial3D.new()
		trim_mat.albedo_color = d["trim"] as Color
		trim_mat.roughness = 0.58

		# Coverall legs + boots (grounded at y = 0.0!)
		_add_box(w_root, Vector3(0.13, 0.76, 0.14), Vector3(-0.10, 0.38, 0.0), _mats["coverall_slate"], false)
		_add_box(w_root, Vector3(0.13, 0.76, 0.14), Vector3(0.10, 0.38, 0.0), _mats["coverall_slate"], false)
		# Torso coverall + high-vis crew trim vest
		_add_box(w_root, Vector3(0.38, 0.58, 0.22), Vector3(0.0, 1.05, 0.0), _mats["coverall_slate"], false)
		_add_box(w_root, Vector3(0.40, 0.18, 0.24), Vector3(0.0, 1.18, 0.0), trim_mat, false)
		# Head + clear dust-mask respirator & polycarbonate face shield visor
		var head_s := SphereMesh.new()
		head_s.radius = 0.115
		head_s.height = 0.23
		head_s.radial_segments = 12
		head_s.rings = 8
		var head_mi := MeshInstance3D.new()
		head_mi.mesh = head_s
		head_mi.position = Vector3(0.0, 1.50, 0.0)
		head_mi.material_override = trim_mat
		head_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		w_root.add_child(head_mi)
		_add_box(w_root, Vector3(0.19, 0.13, 0.08), Vector3(0.0, 1.51, -0.10), _mats["dust_visor"], false)
		_add_box(w_root, Vector3(0.22, 0.05, 0.22), Vector3(0.0, 1.61, 0.0), _mats["amber_paint"], false)

		# Articulated forward working arms pivot (holds broom, HEPA wand, or flat-pack box!)
		var arms := Node3D.new()
		arms.name = "WorkArmsPivot"
		arms.position = Vector3(0.0, 1.24, -0.06)
		w_root.add_child(arms)
		_add_box(arms, Vector3(0.10, 0.10, 0.56), Vector3(-0.22, -0.14, -0.24), _mats["coverall_slate"], false)
		_add_box(arms, Vector3(0.10, 0.10, 0.56), Vector3(0.22, -0.14, -0.24), _mats["coverall_slate"], false)

		# Tool 1: 3D Push-Broom (1.42 m angled handle + 0.56 m wide bristle block resting flush on tile floor!)
		var broom := Node3D.new()
		broom.name = "PushBroom"
		broom.position = Vector3(0.06, -0.22, -0.50)
		broom.rotation_degrees = Vector3(24.0, 0.0, 0.0)
		arms.add_child(broom)
		_add_box(broom, Vector3(0.032, 1.32, 0.032), Vector3(0.0, -0.32, 0.0), _mats["birch_flatpack"], false)
		_add_box(broom, Vector3(0.56, 0.07, 0.11), Vector3(0.0, -0.96, 0.0), _mats["amber_paint"], false)
		_add_box(broom, Vector3(0.54, 0.11, 0.10), Vector3(0.0, -1.04, 0.0), _mats["epdm_black"], false)
		var broom_motes: GPUParticles3D = _make_grit_particles(
			"BroomDustMotes", 14, 0.55, 0.25, 0.65, 65.0,
			Vector3(0.0, 0.6, -0.8), Vector3(0.28, 0.05, 0.12),
			Vector3(0.0, -0.85, 0.0), _mats["broom_mote"], 0.022, 0.040
		)
		broom_motes.position = Vector3(0.0, -1.02, 0.0)
		broom.add_child(broom_motes)

		# Tool 2: HEPA Shop-Vac Suction Wand + Wheeled Yellow/Charcoal Canister Unit!
		var vac := Node3D.new()
		vac.name = "HepaVacWand"
		vac.position = Vector3(0.16, -0.24, -0.44)
		vac.rotation_degrees = Vector3(34.0, 0.0, 0.0)
		arms.add_child(vac)
		_add_box(vac, Vector3(0.042, 1.38, 0.042), Vector3(0.0, -0.34, 0.0), _mats["steel_slate"], false)
		_add_box(vac, Vector3(0.36, 0.07, 0.14), Vector3(0.0, -1.04, 0.0), _mats["epdm_black"], false)

		var vac_can := Node3D.new()
		vac_can.name = "HepaShopVacCanister"
		w_root.add_child(vac_can)
		var vc := CylinderMesh.new()
		vc.top_radius = 0.21
		vc.bottom_radius = 0.23
		vc.height = 0.52
		vc.radial_segments = 14
		var vc_mi := MeshInstance3D.new()
		vc_mi.mesh = vc
		vc_mi.position = Vector3(0.0, 0.34, 0.0)
		vc_mi.material_override = _mats["fiber_yellow"]
		vc_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		vac_can.add_child(vc_mi)
		_add_box(vac_can, Vector3(0.46, 0.12, 0.46), Vector3(0.0, 0.62, 0.0), _mats["steel_slate"], false)
		_add_box(vac_can, Vector3(0.48, 0.08, 0.48), Vector3(0.0, 0.08, 0.0), _mats["epdm_black"], false)
		# Flexible black hose arching from canister toward worker wand
		_add_box(vac_can, Vector3(0.055, 0.055, 0.85), Vector3(-0.22, 0.62, -0.40), _mats["epdm_black"], false)

		# Tool 3: Hand-Carried Flat-Pack Furniture Box (Stage 6!)
		var carry_box := Node3D.new()
		carry_box.name = "CarriedFlatPackBox"
		carry_box.position = Vector3(0.0, -0.16, -0.52)
		arms.add_child(carry_box)
		_add_box(carry_box, Vector3(0.64, 0.44, 0.42), Vector3(0.0, 0.0, 0.0), _mats["cardboard_crate"], false)
		_add_box(carry_box, Vector3(0.66, 0.04, 0.06), Vector3(0.0, 0.08, 0.0), _mats["amber_paint"], false)

		# Overhead billboarded Label3D
		var lbl := Label3D.new()
		lbl.name = "WorkerLabel"
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.font_size = 34
		lbl.pixel_size = 0.0044
		lbl.outline_size = 8
		lbl.modulate = Color(0.96, 0.97, 0.98)
		lbl.position = Vector3(0.0, 1.96, 0.0)
		lbl.text = "%s\nBlock 2 Crew" % str(d["name"])
		w_root.add_child(lbl)

		_interior_workers.append({
			"name": str(d["name"]),
			"has_broom": bool(d["broom"]),
			"root": w_root,
			"arms": arms,
			"broom": broom,
			"broom_motes": broom_motes,
			"vac": vac,
			"vac_canister": vac_can,
			"carry_box": carry_box,
			"label": lbl,
		})


func _build_casting_apron() -> void:
	_casting_jig_root = Node3D.new()
	_casting_jig_root.name = "WestRoofCastingApron"
	var gy: float = _sample_ground(CASTING_APRON_XZ.x, CASTING_APRON_XZ.y)
	_casting_jig_root.position = Vector3(CASTING_APRON_XZ.x, gy, CASTING_APRON_XZ.y)
	add_child(_casting_jig_root)

	_add_box(_casting_jig_root, Vector3(12.6, 0.14, 14.4), Vector3(0.0, 0.07, 0.0), _mats["sintered_basalt"], false)
	_add_box(_casting_jig_root, Vector3(10.2, 0.34, 12.2), Vector3(0.0, 0.30, 0.0), _mats["steel_slate"], false)
	# Elevated curing rack crossbeams for upper tier (y = 1.92 m, clear of lower curved arch peaks!)
	for sx in [-5.4, 5.4]:
		for sz in [-6.2, 6.2]:
			_add_box(_casting_jig_root, Vector3(0.18, 3.4, 0.18), Vector3(sx, 1.7, sz), _mats["amber_paint"], false)
	for sz_b in [-4.8, 0.0, 4.8]:
		_add_box(_casting_jig_root, Vector3(10.8, 0.12, 0.16), Vector3(0.0, 1.92, sz_b), _mats["steel_slate"], false)

	_casting_panels.clear()
	for i in range(6):
		var cp := Node3D.new()
		cp.name = "CuringRoofPanel_%d" % (i + 1)
		var col: int = i % 3
		var tier: int = i / 3
		cp.position = Vector3(-3.2 + float(col) * 3.2, 0.48 + float(tier) * 1.52, 0.0)
		_casting_jig_root.add_child(cp)
		var cmi := MeshInstance3D.new()
		cmi.name = "CurvedPanelMesh"
		var fallback_b := BoxMesh.new()
		fallback_b.size = Vector3(1.90, 0.72, 11.4)
		cmi.mesh = fallback_b
		cmi.material_override = _mats["lavacrete_precast"]
		cmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		cp.add_child(cmi)
		_casting_panels.append(cp)


func _build_phase4_conduits() -> void:
	_conduits_root = Node3D.new()
	_conduits_root.name = "Phase4_HVDC_Glycol_Conduits"
	add_child(_conduits_root)

	# Buried armored North-Street Utilidor Trench (x = -42.0, z = +5.8 .. +35.85) -> routes cleanly around
	# the West side of H4 to the unbroken NORTH curb (z = +35.85), leaving all South EVA airlocks 100% clear!
	var trench_x: float = -42.0
	var z_start: float = 5.8
	var z_end: float = 35.85
	var seg_count: int = 12
	var seg_len: float = (z_end - z_start) / float(seg_count)
	for si in range(seg_count):
		var cz: float = z_start + (float(si) + 0.5) * seg_len
		var gy: float = _sample_ground(trench_x, cz)
		_add_box(_conduits_root, Vector3(1.60, 0.14, seg_len - 0.06), Vector3(trench_x, gy - 0.02, cz), _mats["sintered_basalt"], false)
		_add_box(_conduits_root, Vector3(1.48, 0.04, 0.14), Vector3(trench_x, gy + 0.04, cz - seg_len * 0.48), _mats["steel_slate"], false)
		_add_box(_conduits_root, Vector3(0.08, 0.04, seg_len - 0.12), Vector3(trench_x - 0.78, gy + 0.04, cz), _mats["amber_paint"], false)
		_add_box(_conduits_root, Vector3(0.08, 0.04, seg_len - 0.12), Vector3(trench_x + 0.78, gy + 0.04, cz), _mats["amber_paint"], false)

	for rz: float in [z_start, z_end]:
		var rgy: float = _sample_ground(trench_x, rz)
		_add_box(_conduits_root, Vector3(1.52, 1.05, 0.92), Vector3(trench_x, rgy + 0.52, rz), _mats["steel_slate"], true)
		_add_box(_conduits_root, Vector3(1.58, 0.10, 0.98), Vector3(trench_x, rgy + 1.08, rz), _mats["titanium"], false)
		var off_z: float = 0.55 if rz < 15.0 else -0.55
		_add_box(_conduits_root, Vector3(0.14, 0.95, 0.14), Vector3(trench_x - 0.52, rgy + 0.48, rz + off_z), _mats["amber_paint"], false)
		_add_box(_conduits_root, Vector3(0.11, 0.95, 0.11), Vector3(trench_x - 0.26, rgy + 0.48, rz + off_z), _mats["glycol_supply"], false)
		_add_box(_conduits_root, Vector3(0.11, 0.95, 0.11), Vector3(trench_x + 0.00, rgy + 0.48, rz + off_z), _mats["glycol_return"], false)
		_add_box(_conduits_root, Vector3(0.11, 0.95, 0.11), Vector3(trench_x + 0.26, rgy + 0.48, rz + off_z), _mats["white_z93"], false)
		_add_box(_conduits_root, Vector3(0.08, 0.95, 0.08), Vector3(trench_x + 0.50, rgy + 0.48, rz + off_z), _mats["fiber_yellow"], false)

	# Block 2 NORTH-Curb Armored Utilidor Distribution Chase along H4 -> H5 -> H6 (z = +35.85 m, ZERO South airlock clash!)
	var y_bus: float = _sample_ground(0.0, 35.85)
	_add_box(_conduits_root, Vector3(72.0, 0.18, 0.68), Vector3(-6.0, y_bus + 0.09, 35.85), _mats["sintered_basalt"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.10, 0.12), Vector3(-6.0, y_bus + 0.20, 35.62), _mats["amber_paint"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.09, 0.09), Vector3(-6.0, y_bus + 0.20, 35.76), _mats["glycol_supply"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.09, 0.09), Vector3(-6.0, y_bus + 0.20, 35.90), _mats["glycol_return"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.09, 0.09), Vector3(-6.0, y_bus + 0.20, 36.04), _mats["white_z93"], false)
	_add_box(_conduits_root, Vector3(72.0, 0.06, 0.06), Vector3(-6.0, y_bus + 0.20, 36.15), _mats["fiber_yellow"], false)


const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")


func _load_glb_scene(res_path: String) -> Node3D:
	return GlbAssetCacheScript.instantiate_glb(res_path, GlbAssetCacheScript.DEFAULT_MAX_TEXTURE_DIM)


func _add_solid_collider(parent: Node3D, sz: Vector3, pos: Vector3, vehicle_id: String = "") -> CollisionShape3D:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	if not vehicle_id.is_empty():
		body.set_meta("construction_vehicle_id", vehicle_id)
		body.set_meta("construction_controller", self)
	parent.add_child(body)
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = sz
	col.shape = shape
	col.position = pos
	body.add_child(col)
	return col


func _make_grit_particles(
	p_name: String,
	amount: int,
	lifetime: float,
	vel_min: float,
	vel_max: float,
	spread_deg: float,
	emit_dir: Vector3,
	box_extents: Vector3,
	grav: Vector3,
	mat: Material,
	scale_min: float,
	scale_max: float
) -> GPUParticles3D:
	## Low-drag ballistic Martian grit / ember particle emitter (gravity = 0.38 g = -3.72 m/s^2, damping = 0, cast_shadow = OFF).
	var gp := GPUParticles3D.new()
	gp.name = p_name
	gp.amount = amount
	gp.lifetime = lifetime
	gp.emitting = false
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var pm := ParticleProcessMaterial.new()
	pm.gravity = grav
	pm.damping_min = 0.0
	pm.damping_max = 0.0
	pm.direction = emit_dir.normalized() if emit_dir.length_squared() > 1e-6 else Vector3.UP
	pm.spread = spread_deg
	pm.initial_velocity_min = vel_min
	pm.initial_velocity_max = vel_max
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = box_extents
	pm.scale_min = scale_min
	pm.scale_max = scale_max
	gp.process_material = pm
	var dm := BoxMesh.new()
	dm.size = Vector3(1.0, 0.78, 1.0)
	dm.material = mat
	gp.draw_pass_1 = dm
	return gp


func _build_excavator_unit(node_name: String, model_name: String, default_lance: bool, vehicle_id: String) -> Dictionary:
	var rig := Node3D.new()
	rig.name = node_name
	add_child(rig)

	var wheels: Array = []
	var steers: Array = []
	var arm_f: Node3D = null
	var arm_r: Node3D = null
	var drum_f: Node3D = null
	var drum_r: Node3D = null
	var lance: Node3D = null
	var nav_yaw: Node3D = null
	var lidar: Node3D = null
	var pour_stream: MeshInstance3D = null

	var glb: Node3D = _load_glb_scene("res://assets/vehicles/con_exc_01.glb")
	if glb != null:
		glb.name = model_name
		rig.add_child(glb)
		arm_f = glb.find_child("DrumArm_Front", true, false) as Node3D
		arm_r = glb.find_child("DrumArm_Rear", true, false) as Node3D
		drum_f = glb.find_child("BucketDrum_Front", true, false) as Node3D
		drum_r = glb.find_child("BucketDrum_Rear", true, false) as Node3D
		lance = glb.find_child("LANCE_LevelingBlade", true, false) as Node3D
		nav_yaw = glb.find_child("NavCam_Head_Yaw", true, false) as Node3D
		lidar = glb.find_child("LiDAR_Puck", true, false) as Node3D
		if lance != null:
			lance.visible = default_lance
		for wn in ["SpringWheel_FL", "SpringWheel_FR", "SpringWheel_RL", "SpringWheel_RR"]:
			var w: Node3D = glb.find_child(wn, true, false) as Node3D
			if w != null:
				wheels.append(w)
		for sn in ["WheelSteer_FL", "WheelSteer_FR", "WheelSteer_RL", "WheelSteer_RR"]:
			var st: Node3D = glb.find_child(sn, true, false) as Node3D
			if st != null:
				steers.append(st)
		var cone := CylinderMesh.new()
		cone.top_radius = 0.24
		cone.bottom_radius = 0.42
		cone.height = 0.72
		cone.radial_segments = 10
		pour_stream = MeshInstance3D.new()
		pour_stream.name = "RegolithPourStream"
		pour_stream.mesh = cone
		pour_stream.material_override = _mats["regolith_pour"]
		pour_stream.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		pour_stream.position = Vector3(0.0, 1.04, 1.48)
		pour_stream.visible = false
		rig.add_child(pour_stream)
	else:
		_add_box(rig, Vector3(2.50, 0.85, 4.40), Vector3(0.0, 0.65, 0.0), _mats["amber_paint"], true)

	# Ballistic Martian grit plumes (0.38 g gravity = -3.72 m/s^2, damping = 0) + pulsing safety strobe!
	var grit_f: GPUParticles3D = _make_grit_particles(
		"GritPlume_Front", 36, 0.62, 1.15, 2.35, 34.0,
		Vector3(0.0, 0.78, -0.55), Vector3(0.75, 0.14, 0.18),
		Vector3(0.0, -3.72, 0.0), _mats["grit_clod"], 0.032, 0.068
	)
	grit_f.position = Vector3(0.0, 0.44, 1.88)
	rig.add_child(grit_f)

	var grit_r: GPUParticles3D = _make_grit_particles(
		"GritPlume_Rear", 32, 0.62, 1.15, 2.25, 34.0,
		Vector3(0.0, 0.78, 0.55), Vector3(0.75, 0.14, 0.18),
		Vector3(0.0, -3.72, 0.0), _mats["grit_clod"], 0.032, 0.065
	)
	grit_r.position = Vector3(0.0, 0.44, -1.88)
	rig.add_child(grit_r)

	var strobe: MeshInstance3D = _add_box(rig, Vector3(0.14, 0.14, 0.14), Vector3(0.0, 1.88, -0.28), _mats["beacon_amber"], false)
	strobe.name = "SafetyStrobeBeacon"

	var col: CollisionShape3D = _add_solid_collider(rig, Vector3(2.56, 1.85, 4.85), Vector3(0.0, 0.925, 0.0), vehicle_id)
	return {
		"rig": rig, "col": col, "arm_f": arm_f, "arm_r": arm_r,
		"drum_f": drum_f, "drum_r": drum_r, "lance": lance,
		"nav_yaw": nav_yaw, "lidar": lidar, "wheels": wheels,
		"steers": steers, "pour_stream": pour_stream,
		"grit_f": grit_f, "grit_r": grit_r, "strobe": strobe,
		"mat_kind": "",
	}


func _build_excavator_rig() -> void:
	_exc_a = _build_excavator_unit("CON_EXC_01A_GradingExcavator", "CON_EXC_01A_Model", true, "exc_a")
	_exc_b = _build_excavator_unit("CON_EXC_01_ActiveExcavator", "CON_EXC_01B_Model", false, "exc_b")
	_excavator_rig = _exc_b.get("rig") as Node3D


func _build_sinterer_rig() -> void:
	_sinterer_rig = Node3D.new()
	_sinterer_rig.name = "CON_SINT_01_MicrowaveSinterer"
	add_child(_sinterer_rig)


func _build_gantry_rig() -> void:
	_gantry_rig = Node3D.new()
	_gantry_rig.name = "CON_PRT_01_LavacreteGantry"
	add_child(_gantry_rig)
	_gantry_cols.clear()

	_gantry_glb = _load_glb_scene("res://assets/vehicles/con_prt_01.glb")
	if _gantry_glb != null:
		_gantry_glb.name = "CON_PRT_01_Model"
		_gantry_rig.add_child(_gantry_glb)
		_gantry_bridge = _gantry_glb.find_child("GantryBridge_X", true, false) as Node3D
		_gantry_trolley = _gantry_glb.find_child("TrolleyCarriage_Z", true, false) as Node3D
		_gantry_mast = _gantry_glb.find_child("TelescopingMast_Y", true, false) as Node3D
		_gantry_print_head = _gantry_glb.find_child("PrintNozzle_Head", true, false) as Node3D
		_gantry_sinter_head = _gantry_glb.find_child("MicrowaveSinter_Head", true, false) as Node3D
		_gantry_support_wheel = _gantry_glb.find_child("Hopper_SupportWheel_Roll", true, false) as Node3D

		if _gantry_bridge != null:
			_gantry_bridge_base_pos = _gantry_bridge.position
		if _gantry_trolley != null:
			_gantry_trolley_base_pos = _gantry_trolley.position
		if _gantry_mast != null:
			_gantry_mast_base_pos = _gantry_mast.position

		var col_parent: Node3D = _gantry_bridge if _gantry_bridge != null else _gantry_rig
		_gantry_cols.append(_add_solid_collider(col_parent, Vector3(5.38, 1.00, 1.15), Vector3(0.0, 0.50, -7.74), "gantry"))
		_gantry_cols.append(_add_solid_collider(col_parent, Vector3(1.40, 5.40, 0.95), Vector3(0.0, 3.60, -7.70), "gantry"))
		_gantry_cols.append(_add_solid_collider(col_parent, Vector3(5.38, 1.00, 1.15), Vector3(0.0, 0.50, 8.84), "gantry"))
		_gantry_cols.append(_add_solid_collider(col_parent, Vector3(1.40, 5.40, 0.95), Vector3(0.0, 3.60, 8.80), "gantry"))
		_gantry_cols.append(_add_solid_collider(col_parent, Vector3(3.15, 5.80, 3.95), Vector3(0.0, 2.90, -9.25), "gantry"))

		_gantry_beacon = _add_box(col_parent, Vector3(0.20, 0.20, 0.20), Vector3(0.0, 6.42, -7.70), _mats["beacon_amber"], false)
		_gantry_beacon.name = "GantryStatusBeacon"
		_gantry_beacon.visible = false
	else:
		_gantry_bridge = Node3D.new()
		_gantry_bridge.name = "GantryBridge_X"
		_gantry_rig.add_child(_gantry_bridge)
		_add_box(_gantry_bridge, Vector3(0.85, 0.72, 17.5), Vector3(0.0, 5.8, 0.5), _mats["amber_paint"], true)

	var glow_cyl := CylinderMesh.new()
	glow_cyl.top_radius = 0.62
	glow_cyl.bottom_radius = 0.70
	glow_cyl.height = 0.03
	glow_cyl.radial_segments = 16
	_gantry_sinter_glow = MeshInstance3D.new()
	_gantry_sinter_glow.name = "MicrowaveSinterGlowPatch"
	_gantry_sinter_glow.mesh = glow_cyl
	_gantry_sinter_glow.material_override = _mats["sinter_glow"]
	_gantry_sinter_glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_gantry_sinter_glow.visible = false
	add_child(_gantry_sinter_glow)

	# Glowing freshly extruded warm lavacrete bead + subtle thermal ember particles directly under PrintNozzle_Head!
	var bead_m := BoxMesh.new()
	bead_m.size = Vector3(0.46, 0.065, 0.22)
	_gantry_print_bead_glow = MeshInstance3D.new()
	_gantry_print_bead_glow.name = "ActiveExtrudedBeadGlow"
	_gantry_print_bead_glow.mesh = bead_m
	_gantry_print_bead_glow.material_override = _mats["sinter_glow"]
	_gantry_print_bead_glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_gantry_print_bead_glow.visible = false
	add_child(_gantry_print_bead_glow)

	_gantry_print_embers = _make_grit_particles(
		"PrintHeadEmbers", 18, 0.52, 0.35, 0.95, 42.0,
		Vector3(0.0, 1.0, 0.0), Vector3(0.18, 0.05, 0.18),
		Vector3(0.0, 0.55, 0.0), _mats["sinter_glow"], 0.018, 0.036
	)
	add_child(_gantry_print_embers)


func _build_hauler_rig() -> void:
	_hauler_rig = Node3D.new()
	_hauler_rig.name = "CON_HAUL_01_RegolithHauler"
	add_child(_hauler_rig)
	_haul_wheels.clear()
	_haul_act_nodes.clear()
	_haul_load_meshes.clear()
	_last_hauler_mat_kind = ""

	var glb: Node3D = _load_glb_scene("res://assets/vehicles/con_haul_01.glb")
	if glb != null:
		glb.name = "CON_HAUL_01_Model"
		_hauler_rig.add_child(glb)
		_haul_bed = glb.find_child("DumpBed_Pivot", true, false) as Node3D
		_haul_load = glb.find_child("BasaltLoad_Mesh", true, false) as Node3D
		if _haul_load != null:
			_haul_load_base_pos = _haul_load.position
			_haul_load_base_scale = _haul_load.scale
			if _haul_load is MeshInstance3D:
				_haul_load_meshes.append(_haul_load as MeshInstance3D)
			for ch_m in _haul_load.find_children("*", "MeshInstance3D", true, false):
				_haul_load_meshes.append(ch_m as MeshInstance3D)
		for wn in ["SpringWheel_FL", "SpringWheel_FR", "SpringWheel_RL", "SpringWheel_RR"]:
			var w: Node3D = glb.find_child(wn, true, false) as Node3D
			if w != null:
				_haul_wheels.append(w)
		for side_n in ["Port", "Stbd"]:
			_haul_act_nodes[side_n] = {
				"act": glb.find_child("LiftActuator_" + side_n, true, false) as Node3D,
				"bel": glb.find_child("ActuatorBellows_" + side_n, true, false) as Node3D,
				"rod": glb.find_child("ActuatorRod_" + side_n, true, false) as Node3D,
				"pin": glb.find_child("UpperPin_" + side_n, true, false) as Node3D,
			}
		var dcone := CylinderMesh.new()
		dcone.top_radius = 0.45
		dcone.bottom_radius = 0.25
		dcone.height = 0.85
		dcone.radial_segments = 10
		_haul_pour_stream = MeshInstance3D.new()
		_haul_pour_stream.name = "HaulerDumpStream"
		_haul_pour_stream.mesh = dcone
		_haul_pour_stream.material_override = _mats["regolith_pour"]
		_haul_pour_stream.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_haul_pour_stream.position = Vector3(0.0, 0.56, -2.02)
		_haul_pour_stream.rotation_degrees = Vector3(18.0, 0.0, 0.0)
		_haul_pour_stream.visible = false
		_hauler_rig.add_child(_haul_pour_stream)
	else:
		_add_box(_hauler_rig, Vector3(2.34, 1.34, 3.40), Vector3(0.0, 0.72, 0.0), _mats["amber_paint"], true)

	_haul_dump_particles = _make_grit_particles(
		"HaulerDumpGritPlume", 40, 0.70, 0.90, 2.10, 36.0,
		Vector3(0.0, -0.45, -0.85), Vector3(0.70, 0.18, 0.20),
		Vector3(0.0, -3.72, 0.0), _mats["grit_clod"], 0.036, 0.075
	)
	_haul_dump_particles.position = Vector3(0.0, 0.85, -1.92)
	_hauler_rig.add_child(_haul_dump_particles)

	# Stage 2 Flatbed Hardware Cargo Crate (strapped titanium/white MEP skid — visible on HW_STAGING_TO_CRANE runs, ZERO dirt!)
	_haul_flatbed_crate = Node3D.new()
	_haul_flatbed_crate.name = "HaulerFlatbedHardwareCrate"
	_haul_flatbed_crate.position = Vector3(0.0, 1.06, -0.05)
	_haul_flatbed_crate.visible = false
	_hauler_rig.add_child(_haul_flatbed_crate)
	_add_box(_haul_flatbed_crate, Vector3(1.88, 0.14, 2.38), Vector3(0.0, 0.07, 0.0), _mats["steel_slate"], true)
	_add_box(_haul_flatbed_crate, Vector3(1.66, 0.88, 2.04), Vector3(0.0, 0.58, 0.0), _mats["white_z93"], true)
	_add_box(_haul_flatbed_crate, Vector3(1.72, 0.06, 0.10), Vector3(0.0, 0.62, -0.58), _mats["amber_paint"], false)
	_add_box(_haul_flatbed_crate, Vector3(1.72, 0.06, 0.10), Vector3(0.0, 0.62, 0.58), _mats["amber_paint"], false)
	_add_box(_haul_flatbed_crate, Vector3(0.10, 0.92, 0.10), Vector3(-0.82, 0.58, -0.58), _mats["amber_paint"], false)
	_add_box(_haul_flatbed_crate, Vector3(0.10, 0.92, 0.10), Vector3(0.82, 0.58, -0.58), _mats["amber_paint"], false)
	_add_box(_haul_flatbed_crate, Vector3(0.10, 0.92, 0.10), Vector3(-0.82, 0.58, 0.58), _mats["amber_paint"], false)
	_add_box(_haul_flatbed_crate, Vector3(0.10, 0.92, 0.10), Vector3(0.82, 0.58, 0.58), _mats["amber_paint"], false)

	_haul_strobe = _add_box(_hauler_rig, Vector3(0.14, 0.14, 0.14), Vector3(0.0, 1.54, 1.38), _mats["beacon_amber"], false)
	_haul_strobe.name = "HaulerSafetyStrobe"

	_hauler_col = _add_solid_collider(_hauler_rig, Vector3(2.36, 1.50, 3.45), Vector3(0.0, 0.75, 0.0), "hauler")


func _set_hauler_load_visual(fill_frac: float, dump_deg: float, pouring: bool, material_kind: String = "dry") -> void:
	var f: float = clampf(fill_frac, 0.0, 1.0)
	var is_hw: bool = (material_kind == "hardware")
	var is_ice: bool = (material_kind == "permafrost")

	if _haul_flatbed_crate != null:
		_haul_flatbed_crate.visible = (is_hw and f > 0.04)

	if _last_hauler_mat_kind != material_kind:
		_last_hauler_mat_kind = material_kind
		if not is_hw:
			var load_mat: Material = _mats["hauler_load_ice"] if is_ice else _mats["hauler_load_dry"]
			for lm in _haul_load_meshes:
				if lm != null:
					lm.material_override = load_mat
			if _haul_pour_stream != null:
				_haul_pour_stream.material_override = _mats["permafrost_pour"] if is_ice else _mats["regolith_pour"]
			if _haul_dump_particles != null and _haul_dump_particles.draw_pass_1 is PrimitiveMesh:
				(_haul_dump_particles.draw_pass_1 as PrimitiveMesh).material = _mats["grit_permafrost"] if is_ice else _mats["grit_clod"]

	if _haul_load != null:
		_haul_load.visible = (not is_hw and f > 0.04)
		if _haul_load.visible:
			var slide_aft: float = clampf((dump_deg - 18.0) / 34.0, 0.0, 1.0) * 0.55
			_haul_load.scale = Vector3(
				_haul_load_base_scale.x,
				_haul_load_base_scale.y * lerpf(0.20, 1.0, f),
				_haul_load_base_scale.z * lerpf(0.65, 1.0, f)
			)
			_haul_load.position = _haul_load_base_pos + Vector3(0.0, lerpf(-0.22, 0.0, f), -slide_aft)
	if _haul_pour_stream != null:
		_haul_pour_stream.visible = (pouring and not is_hw)
	if _haul_dump_particles != null:
		_haul_dump_particles.emitting = (pouring and not is_hw)


func _set_hauler_dump_angle(dump_deg: float) -> void:
	if _haul_bed == null:
		return
	_haul_bed.rotation_degrees = Vector3(-dump_deg, 0.0, 0.0)
	if not _hauler_rig.is_inside_tree():
		return
	_haul_bed.force_update_transform()
	for side_n in ["Port", "Stbd"]:
		if not _haul_act_nodes.has(side_n):
			continue
		var d: Dictionary = _haul_act_nodes[side_n] as Dictionary
		var act: Node3D = d["act"] as Node3D
		var bel: Node3D = d["bel"] as Node3D
		var rod: Node3D = d["rod"] as Node3D
		var up_pin: Node3D = d["pin"] as Node3D
		if act == null or rod == null or up_pin == null:
			continue
		up_pin.force_update_transform()
		var p0: Vector3 = act.global_position
		var p1: Vector3 = up_pin.global_position
		var diff: Vector3 = p1 - p0
		var dist: float = diff.length()
		if dist > 0.05:
			act.look_at(p0 - diff, Vector3.UP)
			rod.position = Vector3(0.0, 0.0, dist)
			if bel != null:
				var bel_len: float = maxf(0.04, dist - HAULER_BARREL_LEN - 0.055)
				bel.scale = Vector3(1.0, 1.0, bel_len / HAULER_BELLOWS_REST_LEN)


func _build_crane_rig() -> void:
	_crane_rig = Node3D.new()
	_crane_rig.name = "CON_ROOF_01_TrussJibCrane"
	add_child(_crane_rig)
	_crane_deployed_defaults.clear()
	_crane_wheels.clear()
	_crane_mode_deployed = -1

	_crane_glb = _load_glb_scene("res://assets/vehicles/con_roof_01.glb")
	if _crane_glb != null:
		_crane_glb.name = "CON_ROOF_01_Model"
		_crane_rig.add_child(_crane_glb)
		_crane_slewing = _crane_glb.find_child("LSMS_Waist_Yaw", true, false) as Node3D
		_crane_spreader = _crane_glb.find_child("HookSpreader", true, false) as Node3D
		var payload_sock: Node3D = _crane_glb.find_child("PayloadAttach_Socket", true, false) as Node3D
		for wn in ["Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"]:
			var cw: Node3D = _crane_glb.find_child(wn, true, false) as Node3D
			if cw != null:
				_crane_wheels.append(cw)

		var track_names: Array[String] = [
			"ISRU_BallastTray_Low", "ISRU_Ballast_Fill",
			"Outrigger_FL", "Outrigger_FL_Inner", "Outrigger_FL_Pad",
			"Outrigger_FR", "Outrigger_FR_Inner", "Outrigger_FR_Pad",
			"Outrigger_RL", "Outrigger_RL_Inner", "Outrigger_RL_Pad",
			"Outrigger_RR", "Outrigger_RR_Inner", "Outrigger_RR_Pad",
			"Kingpost_Strut_Pitch", "Kingpost_Sheave_Head",
			"LSMS_Shoulder_Pitch", "LSMS_Shoulder_MidStage", "LSMS_Shoulder_InnerStage",
			"LSMS_Elbow_Pitch", "LSMS_Forearm_InnerStage", "Elbow_Spreader_Horn",
			"HoistSheave_Tip", "HoistCable_Mesh", "BridleSlings_Mesh", "HookSpreader", "HookBlock",
			"Tendon_Winch_To_Kingpost", "Tendon_Kingpost_To_Elbow", "Tendon_Elbow_To_Tip",
		]
		for nm in track_names:
			var nd: Node3D = _crane_glb.find_child(nm, true, false) as Node3D
			if nd != null:
				_crane_deployed_defaults[nm] = {
					"node": nd, "pos": nd.position, "rot_deg": nd.rotation_degrees, "vis": nd.visible,
				}

		_crane_payload = Node3D.new()
		_crane_payload.name = "SuspendedRoofPanel"
		_crane_payload_sock = payload_sock if payload_sock != null else _crane_rig
		_crane_payload_sock.add_child(_crane_payload)
		_crane_payload_mi = MeshInstance3D.new()
		_crane_payload_mi.name = "CurvedPayloadMesh"
		var fb_p := BoxMesh.new()
		fb_p.size = Vector3(1.90, 0.85, 11.4)
		_crane_payload_mi.mesh = fb_p
		_crane_payload_mi.position = Vector3(0.0, -0.95, 0.0)
		_crane_payload_mi.material_override = _mats["lavacrete_precast"]
		_crane_payload_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		_crane_payload.add_child(_crane_payload_mi)
		_crane_payload.visible = false

		# D-035 Stage 1B Auxiliary Payloads: 1.1 m^3 Bottom-Dump Spoil Skip & 4-Leg Excavator Hoist Bridle!
		_crane_spoil_skip = Node3D.new()
		_crane_spoil_skip.name = "CraneSpoilSkip_1p1m3"
		_crane_spoil_skip.visible = false
		_crane_payload_sock.add_child(_crane_spoil_skip)
		_add_box(_crane_spoil_skip, Vector3(1.35, 0.95, 1.35), Vector3(0.0, -0.92, 0.0), _mats["amber_paint"], true)
		_add_box(_crane_spoil_skip, Vector3(1.18, 0.16, 1.18), Vector3(0.0, -0.46, 0.0), _mats["regolith"], false)
		for cx_s: float in [-0.55, 0.55]:
			_add_box(_crane_spoil_skip, Vector3(0.05, 0.65, 0.05), Vector3(cx_s, -0.24, 0.0), _mats["steel_slate"], false)

		_crane_exc_bridle = Node3D.new()
		_crane_exc_bridle.name = "CraneExcavatorHoistBridle"
		_crane_exc_bridle.visible = false
		_crane_payload_sock.add_child(_crane_exc_bridle)
		_add_box(_crane_exc_bridle, Vector3(2.40, 0.16, 0.18), Vector3(0.0, -0.18, 0.0), _mats["amber_paint"], true)
		for sx_b: float in [-1.05, 1.05]:
			for sz_b: float in [-1.15, 1.15]:
				var sl := _add_box(_crane_exc_bridle, Vector3(0.045, 2.35, 0.045), Vector3(sx_b * 0.9, -1.25, sz_b * 0.5), _mats["steel_slate"], false)
				sl.rotation = Vector3(-sz_b * 0.36, 0.0, sx_b * 0.08)

		# D-035 Stage 2 & Stage 3 Hardware Lowering Payloads ("borer", "mep", "stairs", "airlock")
		_crane_hw_payloads.clear()
		var hw_borer := Node3D.new()
		hw_borer.name = "CranePayload_CON_BOR_01"
		hw_borer.visible = false
		_crane_payload_sock.add_child(hw_borer)
		var hbc := CylinderMesh.new()
		hbc.top_radius = 0.78
		hbc.bottom_radius = 0.78
		hbc.height = 2.45
		hbc.radial_segments = 16
		var hbmi := MeshInstance3D.new()
		hbmi.mesh = hbc
		hbmi.position = Vector3(0.0, -1.15, 0.0)
		hbmi.rotation_degrees = Vector3(0.0, 0.0, 90.0)
		hbmi.material_override = _mats["amber_paint"]
		hbmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		hw_borer.add_child(hbmi)
		_add_box(hw_borer, Vector3(0.06, 0.75, 0.06), Vector3(-0.75, -0.38, 0.0), _mats["steel_slate"], false)
		_add_box(hw_borer, Vector3(0.06, 0.75, 0.06), Vector3(0.75, -0.38, 0.0), _mats["steel_slate"], false)
		_crane_hw_payloads["borer"] = hw_borer

		var hw_mep := Node3D.new()
		hw_mep.name = "CranePayload_MEP_UPS_Skid"
		hw_mep.visible = false
		_crane_payload_sock.add_child(hw_mep)
		_add_box(hw_mep, Vector3(1.65, 1.38, 1.22), Vector3(0.0, -1.12, 0.0), _mats["white_z93"], true)
		_add_box(hw_mep, Vector3(1.72, 0.16, 1.28), Vector3(0.0, -1.78, 0.0), _mats["amber_paint"], false)
		_add_box(hw_mep, Vector3(0.05, 0.62, 0.05), Vector3(-0.68, -0.30, 0.0), _mats["steel_slate"], false)
		_add_box(hw_mep, Vector3(0.05, 0.62, 0.05), Vector3(0.68, -0.30, 0.0), _mats["steel_slate"], false)
		_crane_hw_payloads["mep"] = hw_mep

		var hw_stairs := Node3D.new()
		hw_stairs.name = "CranePayload_ShipStairFlight"
		hw_stairs.visible = false
		_crane_payload_sock.add_child(hw_stairs)
		_add_box(hw_stairs, Vector3(2.10, 0.56, 1.15), Vector3(0.0, -0.95, 0.0), _mats["steel_slate"], true)
		_add_box(hw_stairs, Vector3(2.04, 0.08, 1.08), Vector3(0.0, -0.64, 0.0), _mats["titanium"], false)
		_add_box(hw_stairs, Vector3(0.05, 0.65, 0.05), Vector3(-0.85, -0.32, 0.0), _mats["steel_slate"], false)
		_add_box(hw_stairs, Vector3(0.05, 0.65, 0.05), Vector3(0.85, -0.32, 0.0), _mats["steel_slate"], false)
		_crane_hw_payloads["stairs"] = hw_stairs

		var hw_airlock := Node3D.new()
		hw_airlock.name = "CranePayload_SouthTitaniumAirlock"
		hw_airlock.visible = false
		_crane_payload_sock.add_child(hw_airlock)
		_add_box(hw_airlock, Vector3(3.10, 2.40, 2.20), Vector3(0.0, -1.65, 0.0), _mats["titanium"], true)
		_add_box(hw_airlock, Vector3(1.08, 1.85, 0.12), Vector3(0.0, -1.80, 1.12), _mats["steel_slate"], false)
		_add_box(hw_airlock, Vector3(0.42, 0.32, 0.08), Vector3(0.0, -1.35, 1.16), _mats["visor_dark"], false)
		_add_box(hw_airlock, Vector3(0.06, 0.62, 0.06), Vector3(-1.20, -0.32, 0.0), _mats["steel_slate"], false)
		_add_box(hw_airlock, Vector3(0.06, 0.62, 0.06), Vector3(1.20, -0.32, 0.0), _mats["steel_slate"], false)
		_crane_hw_payloads["airlock"] = hw_airlock
	else:
		_add_box(_crane_rig, Vector3(2.70, 1.40, 4.60), Vector3(0.0, 0.70, 0.0), _mats["amber_paint"], true)

	_crane_staging_panel = Node3D.new()
	_crane_staging_panel.name = "CraneStagingRoofPanel"
	add_child(_crane_staging_panel)
	_add_box(_crane_staging_panel, Vector3(2.28, 0.22, 11.4), Vector3(0.0, 0.11, 0.0), _mats["steel_slate"], false)
	_crane_staging_mi = MeshInstance3D.new()
	_crane_staging_mi.name = "CurvedStagingMesh"
	var fb_s := BoxMesh.new()
	fb_s.size = Vector3(1.90, 0.85, 11.4)
	_crane_staging_mi.mesh = fb_s
	_crane_staging_mi.position = Vector3(0.0, 0.22, 0.0)
	_crane_staging_mi.material_override = _mats["lavacrete_precast"]
	_crane_staging_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	_crane_staging_panel.add_child(_crane_staging_mi)
	_crane_staging_panel.visible = false

	_crane_strobe = _add_box(_crane_rig, Vector3(0.16, 0.16, 0.16), Vector3(0.0, 1.56, -1.45), _mats["beacon_amber"], false)
	_crane_strobe.name = "CraneSafetyStrobe"

	_add_solid_collider(_crane_rig, Vector3(2.75, 1.45, 4.65), Vector3(0.0, 0.725, 0.0), "crane")


func _crane_node(nm: String) -> Node3D:
	if _crane_deployed_defaults.has(nm):
		return (_crane_deployed_defaults[nm] as Dictionary)["node"] as Node3D
	if _crane_glb != null:
		return _crane_glb.find_child(nm, true, false) as Node3D
	return null


func _set_crane_mode(deployed: bool) -> void:
	var target_mode: int = 1 if deployed else 0
	if _crane_mode_deployed == target_mode or _crane_glb == null:
		return
	_crane_mode_deployed = target_mode

	if deployed:
		for nm in _crane_deployed_defaults.keys():
			var rec: Dictionary = _crane_deployed_defaults[nm] as Dictionary
			var nd: Node3D = rec["node"] as Node3D
			nd.position = rec["pos"] as Vector3
			nd.rotation_degrees = rec["rot_deg"] as Vector3
			nd.visible = bool(rec["vis"])
	else:
		var tray: Node3D = _crane_node("ISRU_BallastTray_Low")
		if tray != null:
			tray.position = Vector3(0.0, -0.07, -1.78)
		var fill: Node3D = _crane_node("ISRU_Ballast_Fill")
		if fill != null:
			fill.visible = false

		var out_cfg: Dictionary = {
			"Outrigger_FL": [-174.0, -16.0, 0.76],
			"Outrigger_FR": [174.0, -16.0, 0.76],
			"Outrigger_RL": [-6.0, -16.0, 0.76],
			"Outrigger_RR": [6.0, -16.0, 0.76],
		}
		for oname in out_cfg.keys():
			var o: Node3D = _crane_node(str(oname))
			var cfg: Array = out_cfg[oname] as Array
			if o != null:
				o.rotation_degrees = Vector3(float(cfg[1]), float(cfg[0]), 0.0)
			var inner: Node3D = _crane_node(str(oname) + "_Inner")
			if inner != null:
				inner.position = Vector3(0.0, 0.0, float(cfg[2]))
			var pad: Node3D = _crane_node(str(oname) + "_Pad")
			if pad != null:
				pad.rotation_degrees = Vector3(-float(cfg[1]), 0.0, 0.0)

		var kp: Node3D = _crane_node("Kingpost_Strut_Pitch")
		if kp != null:
			kp.rotation_degrees = Vector3(-180.0, 0.0, 0.0)
		var kph: Node3D = _crane_node("Kingpost_Sheave_Head")
		if kph != null:
			kph.position = Vector3.ZERO
		var sh: Node3D = _crane_node("LSMS_Shoulder_Pitch")
		if sh != null:
			sh.rotation_degrees = Vector3.ZERO
		var sh_mid: Node3D = _crane_node("LSMS_Shoulder_MidStage")
		if sh_mid != null:
			sh_mid.position = Vector3(0.0, 0.0, -0.06)
		var sh_in: Node3D = _crane_node("LSMS_Shoulder_InnerStage")
		if sh_in != null:
			sh_in.position = Vector3(0.0, 0.0, -0.10)
		var el: Node3D = _crane_node("LSMS_Elbow_Pitch")
		if el != null:
			el.position = Vector3(0.0, 0.08, 1.88)
			el.rotation_degrees = Vector3(-180.0, 0.0, 0.0)
		var fa_in: Node3D = _crane_node("LSMS_Forearm_InnerStage")
		if fa_in != null:
			fa_in.position = Vector3(0.0, 0.0, 0.02)
		var horn: Node3D = _crane_node("Elbow_Spreader_Horn")
		if horn != null:
			horn.rotation_degrees = Vector3(92.0, 0.0, 0.0)
		var tip: Node3D = _crane_node("HoistSheave_Tip")
		if tip != null:
			tip.position = Vector3(0.0, -0.05, 3.90)
			tip.rotation_degrees = Vector3(180.0, 0.0, 0.0)
		var cable: Node3D = _crane_node("HoistCable_Mesh")
		if cable != null:
			cable.visible = false
		var bridle: Node3D = _crane_node("BridleSlings_Mesh")
		if bridle != null:
			bridle.visible = false
		var sp: Node3D = _crane_node("HookSpreader")
		if sp != null:
			sp.position = Vector3(0.32, 0.03, 1.72)
			sp.rotation_degrees = Vector3(0.0, 90.0, 0.0)
		var hb: Node3D = _crane_node("HookBlock")
		if hb != null:
			hb.position = Vector3(-1.25, 0.14, 0.08)
			hb.rotation_degrees = Vector3(0.0, 0.0, 90.0)
		for tn in ["Tendon_Winch_To_Kingpost", "Tendon_Kingpost_To_Elbow", "Tendon_Elbow_To_Tip"]:
			var t: Node3D = _crane_node(tn)
			if t != null:
				t.visible = false


# ---------------------------------------------------------------------------
# MATERIALS & PRIMITIVE HELPERS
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


func _make_mars_pbr_mat(
	stem: String,
	tint: Color,
	uv_scale: Vector3,
	rough_val: float = 0.96,
	normal_scale: float = 0.85,
	metallic_val: float = 0.0
) -> StandardMaterial3D:
	## Reuses already-cached MarsLandscapeBuilder PBR textures via GlbAssetCache (0.0 MB extra GPU VRAM!).
	## D-035 Matte Enforcement: DIFFUSE_BURLEY, metallic_specular = 0.05, metallic = 0.0, NO roughness_texture
	## (prevents bright glossy grazing specular sheen on pits/berms/stockpiles!), ZERO silt_crust!
	var safe_stem: String = "gravel_regolith" if stem == "silt_crust" else stem
	var mat := StandardMaterial3D.new()
	mat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
	mat.albedo_color = tint
	mat.roughness = clampf(rough_val, 0.94, 0.99)
	mat.metallic = 0.0 if metallic_val < 0.05 else minf(metallic_val, 0.08)
	mat.metallic_specular = 0.05
	mat.uv1_triplanar = true
	mat.uv1_world_triplanar = true
	mat.uv1_scale = uv_scale
	var alb: Texture2D = GlbAssetCacheScript.load_compressed_texture(PBR_DIR + safe_stem + "_albedo.jpg", 4096, false, false)
	if alb != null:
		mat.albedo_texture = alb
	var nrm: Texture2D = GlbAssetCacheScript.load_compressed_texture(PBR_DIR + safe_stem + "_normal.png", 4096, false, false)
	if nrm != null:
		mat.normal_enabled = true
		mat.normal_texture = nrm
		mat.normal_scale = normal_scale
	var roh: Texture2D = GlbAssetCacheScript.load_compressed_texture(PBR_DIR + safe_stem + "_rough_ao_height.png", 4096, false, false)
	if roh != null:
		mat.ao_enabled = true
		mat.ao_texture = roh
		mat.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		mat.ao_light_affect = 0.35
	return mat


func _create_speckled_dust_texture() -> ImageTexture:
	## Procedural 128x128 radial-feathered speckled lavacrete dust alpha decal (ZERO hard circle borders!)
	const SZ: int = 128
	var img := Image.create(SZ, SZ, false, Image.FORMAT_RGBA8)
	for y in range(SZ):
		var dy: float = (float(y) / float(SZ - 1)) * 2.0 - 1.0
		for x in range(SZ):
			var dx: float = (float(x) / float(SZ - 1)) * 2.0 - 1.0
			var r2: float = dx * dx + dy * dy
			var radial: float = exp(-r2 * 3.4) * clampf(1.0 - sqrt(r2), 0.0, 1.0)
			# Deterministic multi-frequency granular noise (terracotta-buff lavacrete dust + grit specks)
			var h1: float = fposmod(sin(float(x) * 12.9898 + float(y) * 78.233) * 43758.5453, 1.0)
			var h2: float = 0.5 + 0.5 * sin(float(x) * 0.24 + sin(float(y) * 0.19) * 2.4)
			var clump: float = 0.5 + 0.5 * cos(float(x) * 0.11 - float(y) * 0.13)
			var alpha: float = clampf(radial * (0.45 + 0.55 * h2) * (0.60 + 0.55 * clump) * (0.68 + 0.52 * h1), 0.0, 0.86)
			if r2 > 0.94:
				alpha = 0.0
			var tone: float = lerpf(0.84, 1.12, h1)
			img.set_pixel(x, y, Color(0.58 * tone, 0.44 * tone, 0.34 * tone, alpha))
	return ImageTexture.create_from_image(img)


func _create_materials() -> Dictionary:
	var out: Dictionary = {}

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

	# Zero-VRAM photographed CC0 Mars PBR materials (D-035: ZERO cracked mud, 100% matte DIFFUSE_BURLEY!)
	out["sintered_basalt"] = _make_mars_pbr_mat("basalt_rock", Color(0.78, 0.74, 0.72), Vector3(0.30, 0.30, 0.30), 0.94, 0.72, 0.0)
	out["pad_regolith"] = _make_mars_pbr_mat("gravel_regolith", Color(1.0, 0.76, 0.58), Vector3(0.22, 0.22, 0.22), 0.97, 0.52, 0.0)
	out["regolith"] = _make_mars_pbr_mat("gravel_regolith", Color(1.0, 0.74, 0.56), Vector3(0.24, 0.24, 0.24), 0.97, 0.68, 0.0)
	# Promoted 05b Comfy-Tatami Frozen Permafrost & Crystalline Water-Frost (matte DIFFUSE_BURLEY, NO roughness_texture!)
	var frost_alb_tex: Texture2D = GlbAssetCacheScript.load_compressed_texture(TATAMI_DIR + "mars_frost_permafrost_basecolor.png", 1024, false, false)
	var frost_nrm_tex: Texture2D = GlbAssetCacheScript.load_compressed_texture(TATAMI_DIR + "mars_frost_permafrost_normal.png", 1024, true, false)
	if frost_alb_tex != null and frost_nrm_tex != null:
		var perm_m := StandardMaterial3D.new()
		perm_m.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
		perm_m.albedo_color = Color(0.95, 0.96, 1.0)
		perm_m.albedo_texture = frost_alb_tex
		perm_m.normal_enabled = true
		perm_m.normal_texture = frost_nrm_tex
		perm_m.normal_scale = 0.85
		perm_m.roughness = 0.96
		perm_m.metallic = 0.0
		perm_m.metallic_specular = 0.05
		perm_m.uv1_triplanar = true
		perm_m.uv1_world_triplanar = true
		perm_m.uv1_scale = Vector3(0.30, 0.30, 0.30)
		perm_m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		out["permafrost_ice"] = perm_m
	else:
		out["permafrost_ice"] = _make_mars_pbr_mat("basalt_rock", Color(0.88, 0.92, 0.98), Vector3(0.26, 0.26, 0.26), 0.95, 0.82, 0.0)
	out["permafrost_wall"] = _make_mars_pbr_mat("basalt_rock", Color(0.86, 0.72, 0.64), Vector3(0.26, 0.46, 0.26), 0.96, 0.88, 0.0)
	# Realistic matte dusty warm rusty-ochre fine dry scraped Martian topsoil thermal blanket (ZERO cracked mud!)
	out["dry_topsoil"] = _make_mars_pbr_mat("gravel_regolith", Color(1.0, 0.82, 0.64), Vector3(0.26, 0.26, 0.26), 0.98, 0.52, 0.0)
	out["dry_topsoil_compacted"] = _make_mars_pbr_mat("gravel_regolith", Color(0.98, 0.76, 0.58), Vector3(0.22, 0.22, 0.22), 0.97, 0.48, 0.0)

	# ISRU-ICE-01 Gold Kapton MLI foil, Reflective White Sublimation Tarp & Steam Condenser Plume
	var gold_mli := StandardMaterial3D.new()
	gold_mli.albedo_color = Color(0.84, 0.64, 0.20)
	gold_mli.metallic = 0.84
	gold_mli.roughness = 0.34
	out["gold_mli"] = gold_mli

	var white_tarp := StandardMaterial3D.new()
	white_tarp.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
	white_tarp.albedo_color = Color(0.76, 0.73, 0.69)
	white_tarp.roughness = 0.94
	white_tarp.metallic = 0.0
	white_tarp.metallic_specular = 0.06
	out["white_tarp"] = white_tarp

	var steam_m := StandardMaterial3D.new()
	steam_m.albedo_color = Color(0.88, 0.92, 0.95, 0.42)
	steam_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	steam_m.roughness = 0.98
	out["steam_vapor"] = steam_m

	# Stage 5 radial-feathered speckled lavacrete printing dust drifts & dried mortar crumbs
	var p_dust := StandardMaterial3D.new()
	p_dust.albedo_texture = _create_speckled_dust_texture()
	p_dust.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	p_dust.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	p_dust.roughness = 0.98
	out["printing_dust"] = p_dust

	var m_crumb := StandardMaterial3D.new()
	m_crumb.albedo_color = Color(0.34, 0.28, 0.24)
	m_crumb.roughness = 0.94
	out["mortar_crumb"] = m_crumb

	var grit_m := StandardMaterial3D.new()
	grit_m.albedo_color = Color(0.56, 0.34, 0.21)
	grit_m.roughness = 0.96
	out["grit_clod"] = grit_m

	var grit_ice_m := StandardMaterial3D.new()
	grit_ice_m.albedo_color = Color(0.66, 0.72, 0.78)
	grit_ice_m.roughness = 0.94
	out["grit_permafrost"] = grit_ice_m

	out["hauler_load_dry"] = _make_mars_pbr_mat("gravel_regolith", Color(1.0, 0.78, 0.58), Vector3(0.45, 0.45, 0.45), 0.97, 0.60, 0.0)
	out["hauler_load_ice"] = out["permafrost_ice"]

	var bmote_m := StandardMaterial3D.new()
	bmote_m.albedo_color = Color(0.62, 0.48, 0.37, 0.65)
	bmote_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bmote_m.roughness = 0.98
	out["broom_mote"] = bmote_m

	var wl_on := StandardMaterial3D.new()
	wl_on.albedo_color = Color(1.0, 0.96, 0.86)
	wl_on.emission_enabled = true
	wl_on.emission = Color(1.0, 0.94, 0.80)
	wl_on.emission_energy_multiplier = 4.2
	out["work_light_on"] = wl_on

	var wl_off := StandardMaterial3D.new()
	wl_off.albedo_color = Color(0.36, 0.38, 0.40)
	wl_off.roughness = 0.32
	wl_off.metallic = 0.25
	out["work_light_off"] = wl_off

	# Stage 6 flat-pack furniture cardboard crates & birch panels
	var crate_m := StandardMaterial3D.new()
	crate_m.albedo_color = Color(0.68, 0.54, 0.36)
	crate_m.roughness = 0.88
	out["cardboard_crate"] = crate_m

	var birch_m := StandardMaterial3D.new()
	birch_m.albedo_color = Color(0.78, 0.67, 0.52)
	birch_m.roughness = 0.72
	out["birch_flatpack"] = birch_m

	# Human construction crew coveralls & clear polycarbonate dust visor
	var cov_m := StandardMaterial3D.new()
	cov_m.albedo_color = Color(0.26, 0.30, 0.36)
	cov_m.roughness = 0.78
	out["coverall_slate"] = cov_m

	var dvis_m := StandardMaterial3D.new()
	dvis_m.albedo_color = Color(0.76, 0.88, 0.94, 0.58)
	dvis_m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dvis_m.roughness = 0.14
	dvis_m.metallic = 0.12
	out["dust_visor"] = dvis_m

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

	var s_glow := StandardMaterial3D.new()
	s_glow.albedo_color = Color(1.0, 0.44, 0.08)
	s_glow.emission_enabled = true
	s_glow.emission = Color(1.0, 0.36, 0.05)
	s_glow.emission_energy_multiplier = 2.8
	s_glow.roughness = 0.65
	out["sinter_glow"] = s_glow

	var reg_pour := StandardMaterial3D.new()
	reg_pour.albedo_color = Color(0.48, 0.28, 0.18)
	reg_pour.roughness = 0.96
	out["regolith_pour"] = reg_pour

	var ice_pour := StandardMaterial3D.new()
	ice_pour.albedo_color = Color(0.64, 0.70, 0.76)
	ice_pour.roughness = 0.94
	out["permafrost_pour"] = ice_pour

	return out
