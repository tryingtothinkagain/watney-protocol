class_name EvaSuitController
extends Node
## NASA xEMU EVA Suit & PLSS (Portable Life Support System) Survival Controller.
## Manages spacesuit donning/doffing, oxygen (O₂), LFP battery (Wh), regenerable
## CO₂ scrubber saturation, suit pressure regulation (29.6 kPa pure O₂), indoor /
## airlock / Martian surface environment detection, emergency SEV-1 H1 Medbay rescue,
## and a clean diegetic visor telemetry HUD.

signal suit_state_changed()
signal plss_warning(level: String, msg: String)
signal emergency_rescue_triggered(reason: String)

enum EnvZone {
	INDOORS_HAB,
	IN_AIRLOCK_PRESSURIZED,
	IN_AIRLOCK_DEPRESSURIZED,
	OUTDOORS_MARS,
}

# ==============================================================================
# NASA xEMU PLSS PHYSICAL CONSTANTS
# ==============================================================================
const MAX_O2_KG: float = 0.85               # Usable primary + SOP reserve O₂ (kg)
const MAX_BATTERY_WH: float = 1200.0        # PLSS LFP pack (fan, SWME cooling, heater, avionics)
const MAX_CO2_SCRUBBER_PCT: float = 100.0   # RCA amine-bed CO₂ scrubber capacity (%)

const SUIT_NOMINAL_PRESSURE_KPA: float = 29.6   # 4.3 psia pure O₂ NASA xEMU operating pressure
const HAB_AMBIENT_PRESSURE_KPA: float = 101.3   # Earth-normal sea-level hab cabin pressure
const MARS_AMBIENT_PRESSURE_KPA: float = 0.6    # ~6 mbar Martian CO₂ ambient surface pressure
const HAB_AMBIENT_TEMP_C: float = 21.0
const MARS_NOMINAL_TEMP_C: float = -63.0

# Nominal NASA xEMU metabolic O₂ consumption rates (kg/hr)
const O2_RATE_REST_KG_PER_HR: float = 0.035     # Standing / resting metabolic baseline
const O2_RATE_WALK_KG_PER_HR: float = 0.085     # Nominal surface EVA traverse
const O2_RATE_SPRINT_KG_PER_HR: float = 0.160   # Heavy exertion / sprint

# PLSS electrical power draws (W)
const BATT_LOAD_REST_W: float = 90.0            # Avionics, fan, thermal loop baseline
const BATT_LOAD_WALK_W: float = 105.0           # Active cooling + fan during EVA walk
const BATT_LOAD_SPRINT_W: float = 155.0         # Peak SWME cooling + blower during sprint

# Playable Martian range scaling:
# - Standing still ticks gently (4x real-time metabolic baseline -> ~6 real hr endurance)
# - Horizontal traverse converts actual meters covered (including 5x hyperspeed!) at
#   realistic regolith-suit traverse equivalence so 1 km walk ≈ 0.0656 kg O₂ (~12.9 km max walk,
#   ~6.9 km max sprint): Pad 2 -> H2 (~470 m) uses ~3.5-7% O₂, Bullseye Crater round trip (~2.8 km)
#   uses ~23-42% O₂, and multi-km crater loops create genuine Martian range tension.
const EVA_REST_TIME_SCALE: float = 4.0
const EVA_TRAVERSE_PACE_MPS: float = 0.36
const CO2_SCRUBBER_PCT_PER_FULL_O2: float = 90.0
const HYPERSPEED_MULT: float = 5.0

const WARN_O2_LOW_FRAC: float = 0.25
const WARN_O2_CRIT_FRAC: float = 0.10
const WARN_BATT_LOW_FRAC: float = 0.20

# Emergency SEV-1 Crew Rescue destination: Dr. Samira's H1 Trauma Medbay (MED M-01)
# H1 origin (-30, 0, 0), MED M-01 open floor south of clinical exam bed (local -4.55, -2.65, 1.85)
const H1_MEDBAY_RESCUE_POS: Vector3 = Vector3(-34.55, -2.65, 1.85)
const H1_MEDBAY_RESCUE_YAW: float = PI
const H1_MEDBAY_RESCUE_PITCH: float = -0.05
const EMERGENCY_RESCUE_FEE_USD: float = 4500.0
const RESCUE_FADE_DURATION_S: float = 3.2
const UNSUITED_EXPOSURE_LIMIT_S: float = 6.0

# Habitat clear interior extents (matches SiteBuilder H1..H6)
const HAB_NAMES: Array[String] = ["H1", "H2_PLAYER", "H3", "H4", "H5", "H6"]
const BLOCK2_HAB_NAMES: Array[String] = ["H4", "H5", "H6"]
const HAB_LOCAL_X_LIMIT: float = 11.20
const HAB_LOCAL_Z_MIN: float = -5.30
const HAB_LOCAL_Z_MAX: float = 5.70
const HAB_LOCAL_Y_MIN: float = -3.10
const HAB_LOCAL_Y_MAX: float = 2.55
const BLOCK2_HAB_Z: float = 30.0

# ==============================================================================
# LIVE STATE
# ==============================================================================
var enabled: bool = true
var suit_donned: bool = false
var o2_kg: float = MAX_O2_KG
var battery_wh: float = MAX_BATTERY_WH
var co2_scrubber_pct: float = MAX_CO2_SCRUBBER_PCT
var suit_pressure_kpa: float = 0.0
var ambient_pressure_kpa: float = HAB_AMBIENT_PRESSURE_KPA
var ambient_temp_c: float = HAB_AMBIENT_TEMP_C

var environment_zone: int = EnvZone.INDOORS_HAB
var current_hab_id: String = "H2_PLAYER"
var current_airlock: Node = null
var total_eva_distance_m: float = 0.0
var emergency_rescues_count: int = 0

var _player: Node3D = null
var _site_root: Node = null
var _initial_suit_synced: bool = false
var _last_player_pos: Vector3 = Vector3.ZERO
var _has_last_pos: bool = false
var _last_exertion_mode: String = "rest" # "rest" | "walk" | "sprint"
var _last_o2_rate_kg_hr: float = O2_RATE_REST_KG_PER_HR
var _warn_low_emitted: bool = false
var _warn_crit_emitted: bool = false
var _warn_batt_low_emitted: bool = false
var _unsuited_exposure_s: float = 0.0
var _rescue_fade_timer: float = 0.0
var _rescue_last_msg: String = ""
var _pulse_time: float = 0.0
var _hud_refresh_accum: float = 0.0
var _modal_hidden: bool = false
var _menu_hidden: bool = false

# ==============================================================================
# DIEGETIC VISOR CORNER HUD WIDGETS
# ==============================================================================
class _VisorEdgeOverlay extends Control:
	var mode: int = 0 # 0 = hidden, 1 = nominal visor brackets, 2 = amber low O2, 3 = pulsing red critical
	var pulse_phase: float = 0.0

	func _draw() -> void:
		if mode <= 0:
			return
		var w := size.x
		var h := size.y
		if w <= 1.0 or h <= 1.0:
			return

		# Subtle NASA helmet-visor corner framing brackets when suited outdoors
		var b_len := 24.0
		var m := 10.0
		var bracket_col := Color(0.42, 0.80, 0.90, 0.24)
		if mode == 2:
			bracket_col = Color(0.96, 0.64, 0.16, 0.56)
		elif mode == 3:
			var p := 0.5 + 0.5 * sin(pulse_phase * 7.5)
			bracket_col = Color(0.98, 0.20, 0.16, 0.45 + 0.45 * p)

		# Four crisp visor corner ticks
		draw_line(Vector2(m, m), Vector2(m + b_len, m), bracket_col, 1.5)
		draw_line(Vector2(m, m), Vector2(m, m + b_len), bracket_col, 1.5)
		draw_line(Vector2(w - m, m), Vector2(w - m - b_len, m), bracket_col, 1.5)
		draw_line(Vector2(w - m, m), Vector2(w - m, m + b_len), bracket_col, 1.5)
		draw_line(Vector2(m, h - m), Vector2(m + b_len, h - m), bracket_col, 1.5)
		draw_line(Vector2(m, h - m), Vector2(m, h - m - b_len), bracket_col, 1.5)
		draw_line(Vector2(w - m, h - m), Vector2(w - m - b_len, h - m), bracket_col, 1.5)
		draw_line(Vector2(w - m, h - m), Vector2(w - m, h - m - b_len), bracket_col, 1.5)

		if mode == 1:
			return

		# Soft stepped perimeter edge glow for amber (<25% O2) or pulsing red (<10% O2)
		var base_col := Color(0.95, 0.58, 0.12, 1.0)
		var peak_alpha := 0.18
		var edge_px := 28.0
		if mode == 3:
			var p := 0.5 + 0.5 * sin(pulse_phase * 7.5)
			base_col = Color(0.96, 0.16, 0.12, 1.0)
			peak_alpha = 0.18 + 0.22 * p
			edge_px = 42.0

		var bands := 4
		for bi in range(bands):
			var frac := 1.0 - float(bi) / float(bands)
			var thick := edge_px / float(bands)
			var inset := float(bi) * thick
			var a := peak_alpha * frac * frac
			var c := Color(base_col.r, base_col.g, base_col.b, a)
			draw_rect(Rect2(inset, inset, w - inset * 2.0, thick), c, true)
			draw_rect(Rect2(inset, h - inset - thick, w - inset * 2.0, thick), c, true)
			draw_rect(Rect2(inset, inset + thick, thick, h - (inset + thick) * 2.0), c, true)
			draw_rect(Rect2(w - inset - thick, inset + thick, thick, h - (inset + thick) * 2.0), c, true)


var _hud_layer: CanvasLayer = null
var _visor_overlay: _VisorEdgeOverlay = null
var _telemetry_panel: PanelContainer = null
var _telemetry_style: StyleBoxFlat = null
var _hdr_status_lbl: Label = null
var _o2_lbl: Label = null
var _o2_bar: ProgressBar = null
var _o2_bar_fill: StyleBoxFlat = null
var _batt_lbl: Label = null
var _batt_bar: ProgressBar = null
var _batt_bar_fill: StyleBoxFlat = null
var _env_lbl: Label = null
var _airlock_prompt_panel: PanelContainer = null
var _airlock_prompt_lbl: Label = null
var _rescue_overlay: ColorRect = null
var _rescue_card: PanelContainer = null
var _rescue_body_lbl: Label = null


func _ready() -> void:
	name = "EvaSuitController"
	add_to_group("eva_suit_controller")
	set_physics_process(false)
	set_process(false)
	_build_visor_hud()


func setup(player_node: Node3D, is_enabled: bool = true, sync_now: bool = true) -> void:
	_player = player_node
	_site_root = player_node.get_parent() if player_node != null else null
	set_enabled(is_enabled)
	if sync_now and _player != null:
		sync_initial_suit_for_position(_player.global_position)


func is_initial_suit_synced() -> bool:
	return _initial_suit_synced


func set_enabled(is_enabled: bool) -> void:
	enabled = is_enabled
	if not enabled:
		suit_donned = false
		suit_pressure_kpa = 0.0
		_unsuited_exposure_s = 0.0
		_rescue_fade_timer = 0.0
	_refresh_hud_now()


# ==============================================================================
# PUBLIC SUIT / PLSS API
# ==============================================================================

func don_suit(refill: bool = true) -> bool:
	if not enabled:
		return false
	suit_donned = true
	suit_pressure_kpa = SUIT_NOMINAL_PRESSURE_KPA
	_unsuited_exposure_s = 0.0
	if refill:
		_apply_plss_refill_values()
	_refresh_hud_now()
	suit_state_changed.emit()
	return true


func doff_suit(force: bool = false, refill: bool = true) -> bool:
	if not enabled:
		return false
	if _player != null and is_instance_valid(_player):
		refresh_environment(_player.global_position)
	if not force and not is_inside_pressurized_space():
		var msg := "Cannot doff xEMU Suit outside pressurized hab or airlock — Pressurize chamber first!"
		plss_warning.emit("interlock", msg)
		_show_player_toast(msg)
		return false
	suit_donned = false
	suit_pressure_kpa = 0.0
	_unsuited_exposure_s = 0.0
	if refill and environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED:
		_apply_plss_refill_values()
	_refresh_hud_now()
	suit_state_changed.emit()
	return true


func refill_plss() -> void:
	_apply_plss_refill_values()
	_refresh_hud_now()
	suit_state_changed.emit()


func _apply_plss_refill_values() -> void:
	o2_kg = MAX_O2_KG
	battery_wh = MAX_BATTERY_WH
	co2_scrubber_pct = MAX_CO2_SCRUBBER_PCT
	_warn_low_emitted = false
	_warn_crit_emitted = false
	_warn_batt_low_emitted = false
	_unsuited_exposure_s = 0.0


func toggle_suit_at_airlock() -> Dictionary:
	if not enabled:
		return {"ok": false, "action": "disabled", "msg": "EVA suit inactive in Earth Tutorial."}
	if _player != null and is_instance_valid(_player):
		refresh_environment(_player.global_position)

	if environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED:
		if not suit_donned:
			don_suit(true)
			var msg_don := "xEMU EVA Suit DONNED · PLSS 100% (0.85 kg O₂ · 1,200 Wh)"
			_show_player_toast(msg_don)
			return {"ok": true, "action": "don", "suit_donned": true, "msg": msg_don}
		else:
			doff_suit(false, true)
			var msg_doff := "xEMU EVA Suit DOFFED · Stowed at PLSS Dock & Recharged 100%"
			_show_player_toast(msg_doff)
			return {"ok": true, "action": "doff", "suit_donned": false, "msg": msg_doff}

	if environment_zone == EnvZone.IN_AIRLOCK_DEPRESSURIZED:
		var msg_dep := "Airlock depressurized (%.1f kPa) — Pressurize chamber before doffing xEMU Suit!" % ambient_pressure_kpa
		plss_warning.emit("interlock", msg_dep)
		_show_player_toast(msg_dep)
		return {"ok": false, "action": "blocked_depressurized", "suit_donned": suit_donned, "msg": msg_dep}

	if environment_zone == EnvZone.OUTDOORS_MARS:
		var msg_out := "Cannot doff xEMU Suit on Martian surface — Enter & pressurize an airlock first!"
		plss_warning.emit("interlock", msg_out)
		_show_player_toast(msg_out)
		return {"ok": false, "action": "blocked_outdoors", "suit_donned": suit_donned, "msg": msg_out}

	var msg_in := "Step into any Hab Airlock PLSS Dock [G] to don or doff your xEMU EVA Suit."
	_show_player_toast(msg_in)
	return {"ok": false, "action": "not_in_airlock", "suit_donned": suit_donned, "msg": msg_in}


func notify_interlock_blocked(hab_id: String = "") -> void:
	var msg := "INTERLOCK BLOCKED — Don xEMU Suit at PLSS Dock [G] before depressurizing!"
	if not hab_id.is_empty():
		plss_warning.emit("interlock", "[%s] %s" % [hab_id, msg])
	else:
		plss_warning.emit("interlock", msg)
	_show_player_toast(msg)


func sync_initial_suit_for_position(world_pos: Vector3) -> void:
	_initial_suit_synced = true
	_last_player_pos = world_pos
	_has_last_pos = true
	if not enabled:
		suit_donned = false
		suit_pressure_kpa = 0.0
		_refresh_hud_now()
		return
	refresh_environment(world_pos)
	if environment_zone == EnvZone.OUTDOORS_MARS or environment_zone == EnvZone.IN_AIRLOCK_DEPRESSURIZED:
		suit_donned = true
		suit_pressure_kpa = SUIT_NOMINAL_PRESSURE_KPA
		_apply_plss_refill_values()
	else:
		suit_donned = false
		suit_pressure_kpa = 0.0
		_apply_plss_refill_values()
	_refresh_hud_now()
	suit_state_changed.emit()


func reset_position_tracking(world_pos: Vector3) -> void:
	_last_player_pos = world_pos
	_has_last_pos = true
	refresh_environment(world_pos)
	_refresh_hud_now()


func get_o2_fraction() -> float:
	return clampf(o2_kg / MAX_O2_KG, 0.0, 1.0)


func get_battery_fraction() -> float:
	return clampf(battery_wh / MAX_BATTERY_WH, 0.0, 1.0)


func get_estimated_range_km() -> float:
	var rate_kg_hr := O2_RATE_SPRINT_KG_PER_HR if _last_exertion_mode == "sprint" else O2_RATE_WALK_KG_PER_HR
	var kg_per_km := rate_kg_hr * (1000.0 / EVA_TRAVERSE_PACE_MPS) / 3600.0
	if kg_per_km <= 0.00001:
		return 0.0
	return maxf(0.0, o2_kg / kg_per_km)


func get_estimated_minutes_remaining() -> float:
	# Nominal real-playtime minutes left at current exertion rate
	var kg_per_sec := _last_o2_rate_kg_hr * EVA_REST_TIME_SCALE / 3600.0
	if _last_exertion_mode == "walk":
		kg_per_sec = (O2_RATE_REST_KG_PER_HR * EVA_REST_TIME_SCALE + O2_RATE_WALK_KG_PER_HR * (4.2 / EVA_TRAVERSE_PACE_MPS)) / 3600.0
	elif _last_exertion_mode == "sprint":
		kg_per_sec = (O2_RATE_REST_KG_PER_HR * EVA_REST_TIME_SCALE + O2_RATE_SPRINT_KG_PER_HR * (6.93 / EVA_TRAVERSE_PACE_MPS)) / 3600.0
	if kg_per_sec <= 1e-7:
		return 0.0
	return maxf(0.0, (o2_kg / kg_per_sec) / 60.0)


func is_outdoors() -> bool:
	return environment_zone == EnvZone.OUTDOORS_MARS


func is_in_airlock() -> bool:
	return environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED or environment_zone == EnvZone.IN_AIRLOCK_DEPRESSURIZED


func is_in_pressurized_airlock() -> bool:
	return environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED


func is_inside_pressurized_space() -> bool:
	return environment_zone == EnvZone.INDOORS_HAB or environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED


func get_state_dict() -> Dictionary:
	return {
		"enabled": enabled,
		"suit_donned": suit_donned,
		"o2_kg": o2_kg,
		"battery_wh": battery_wh,
		"co2_scrubber_pct": co2_scrubber_pct,
		"suit_pressure_kpa": suit_pressure_kpa,
		"total_eva_distance_m": total_eva_distance_m,
		"emergency_rescues_count": emergency_rescues_count,
		"warn_low_emitted": _warn_low_emitted,
		"warn_crit_emitted": _warn_crit_emitted,
		"warn_batt_low_emitted": _warn_batt_low_emitted,
	}


func load_state_dict(d: Dictionary) -> void:
	if d.is_empty():
		return
	_initial_suit_synced = true
	if d.has("enabled"):
		enabled = bool(d["enabled"])
	suit_donned = bool(d.get("suit_donned", suit_donned))
	o2_kg = clampf(float(d.get("o2_kg", MAX_O2_KG)), 0.0, MAX_O2_KG)
	battery_wh = clampf(float(d.get("battery_wh", MAX_BATTERY_WH)), 0.0, MAX_BATTERY_WH)
	co2_scrubber_pct = clampf(float(d.get("co2_scrubber_pct", MAX_CO2_SCRUBBER_PCT)), 0.0, MAX_CO2_SCRUBBER_PCT)
	suit_pressure_kpa = SUIT_NOMINAL_PRESSURE_KPA if suit_donned else 0.0
	if d.has("suit_pressure_kpa") and suit_donned:
		suit_pressure_kpa = clampf(float(d["suit_pressure_kpa"]), 0.0, HAB_AMBIENT_PRESSURE_KPA)
	total_eva_distance_m = maxf(0.0, float(d.get("total_eva_distance_m", 0.0)))
	emergency_rescues_count = maxi(0, int(d.get("emergency_rescues_count", 0)))
	_warn_low_emitted = bool(d.get("warn_low_emitted", get_o2_fraction() < WARN_O2_LOW_FRAC))
	_warn_crit_emitted = bool(d.get("warn_crit_emitted", get_o2_fraction() < WARN_O2_CRIT_FRAC))
	_warn_batt_low_emitted = bool(d.get("warn_batt_low_emitted", get_battery_fraction() < WARN_BATT_LOW_FRAC))
	_unsuited_exposure_s = 0.0
	if _player != null and is_instance_valid(_player):
		_last_player_pos = _player.global_position
		_has_last_pos = true
		refresh_environment(_player.global_position)
	_refresh_hud_now()
	suit_state_changed.emit()


# ==============================================================================
# ENVIRONMENT ZONE DETECTION (H1..H6 HABS, TUNNELS, AIRLOCKS, OUTDOOR MARS)
# ==============================================================================

func _resolve_site_root() -> Node:
	if _site_root != null and is_instance_valid(_site_root):
		return _site_root
	if _player != null and is_instance_valid(_player):
		_site_root = _player.get_parent()
		return _site_root
	if is_inside_tree():
		var tree := get_tree()
		if tree != null:
			_site_root = tree.current_scene
	return _site_root


func _is_block2_hab_pressurized(site: Node, hab_name: String, hab_node: Node3D) -> bool:
	if not hab_node.visible and not bool(hab_node.get_meta("pvs_culled", false)):
		return false
	var liv_shell := hab_node.get_node_or_null("LivingShell") as Node3D
	var roof_shell := hab_node.get_node_or_null("RoofShell") as Node3D
	if liv_shell != null and not liv_shell.visible:
		return false
	if roof_shell != null and not roof_shell.visible:
		return false
	if site != null and "_block2_roof_panel_counts" in site:
		var counts_v: Variant = site.get("_block2_roof_panel_counts")
		if counts_v is Dictionary:
			var cnt := int((counts_v as Dictionary).get(hab_name, 0))
			if cnt < 12:
				return false
	return true


func _is_point_in_underground_tunnel(site: Node, world_pos: Vector3) -> bool:
	if world_pos.y < -3.10 or world_pos.y > -0.15:
		return false
	# Block 1 circular sintered-brick tunnels (always present on Sol 1)
	if absf(world_pos.z) <= 1.65:
		if (
			(world_pos.x >= -19.05 and world_pos.x <= -10.95)
			or (world_pos.x >= 10.95 and world_pos.x <= 19.05)
			or (world_pos.x >= 40.95 and world_pos.x <= 49.05)
		):
			return true
	# H3 East T-junction short north stub
	if world_pos.x >= 43.35 and world_pos.x <= 46.65 and world_pos.z >= -1.65 and world_pos.z <= 2.75:
		return true

	# Block 2 tunnels (active only when built & visible)
	if site != null:
		var tj_v: Variant = site.get("_block2_tjunction_root") if "_block2_tjunction_root" in site else null
		if tj_v is Node3D and is_instance_valid(tj_v) and (tj_v as Node3D).visible:
			if (
				(world_pos.x >= 43.35 and world_pos.x <= 46.65 and world_pos.z >= -1.65 and world_pos.z <= 33.00)
				or (world_pos.x >= 40.95 and world_pos.x <= 49.05 and world_pos.z >= 28.35 and world_pos.z <= 31.65)
			):
				return true
		var ew_vis := bool(site.get("_block2_ew_tunnels_visible")) if "_block2_ew_tunnels_visible" in site else false
		if ew_vis and absf(world_pos.z - BLOCK2_HAB_Z) <= 1.65:
			if (
				(world_pos.x >= -19.05 and world_pos.x <= -10.95)
				or (world_pos.x >= 10.95 and world_pos.x <= 19.05)
			):
				return true
	return false


func refresh_environment(world_pos: Vector3) -> int:
	var prev_zone := environment_zone
	var prev_airlock := current_airlock
	current_airlock = null
	current_hab_id = ""

	# 1. Check all registered H1..H6 airlock chambers first
	if is_inside_tree():
		var tree := get_tree()
		if tree != null:
			var airlocks := tree.get_nodes_in_group("eva_airlock_controllers")
			for ac in airlocks:
				if ac == null or not is_instance_valid(ac):
					continue
				if ac.has_method("is_point_inside_chamber") and bool(ac.call("is_point_inside_chamber", world_pos)):
					current_airlock = ac
					current_hab_id = String(ac.call("get_hab_id")) if ac.has_method("get_hab_id") else "HAB"
					var kpa := float(ac.get("pressure_kpa")) if "pressure_kpa" in ac else HAB_AMBIENT_PRESSURE_KPA
					var st := int(ac.get("state")) if "state" in ac else 0
					ambient_pressure_kpa = kpa
					if st == 0 and kpa >= 85.0:
						environment_zone = EnvZone.IN_AIRLOCK_PRESSURIZED
						ambient_temp_c = HAB_AMBIENT_TEMP_C
					else:
						environment_zone = EnvZone.IN_AIRLOCK_DEPRESSURIZED
						var p_frac := clampf((kpa - MARS_AMBIENT_PRESSURE_KPA) / (HAB_AMBIENT_PRESSURE_KPA - MARS_AMBIENT_PRESSURE_KPA), 0.0, 1.0)
						ambient_temp_c = lerpf(MARS_NOMINAL_TEMP_C, HAB_AMBIENT_TEMP_C, p_frac)
					if environment_zone != prev_zone or current_airlock != prev_airlock:
						suit_state_changed.emit()
					return environment_zone

	# 2. Check all active H1..H6 habitat interiors (living deck + basement)
	var site := _resolve_site_root()
	if site != null:
		for hab_name: String in HAB_NAMES:
			var hr := site.get_node_or_null(hab_name) as Node3D
			if hr == null or (not hr.visible and not bool(hr.get_meta("pvs_culled", false))):
				continue
			if hab_name in BLOCK2_HAB_NAMES and not _is_block2_hab_pressurized(site, hab_name, hr):
				continue
			var lp := hr.to_local(world_pos)
			if (
				absf(lp.x) <= HAB_LOCAL_X_LIMIT
				and lp.z >= HAB_LOCAL_Z_MIN
				and lp.z <= HAB_LOCAL_Z_MAX
				and lp.y >= HAB_LOCAL_Y_MIN
				and lp.y <= HAB_LOCAL_Y_MAX
			):
				environment_zone = EnvZone.INDOORS_HAB
				current_hab_id = hab_name
				ambient_pressure_kpa = HAB_AMBIENT_PRESSURE_KPA
				ambient_temp_c = HAB_AMBIENT_TEMP_C
				if environment_zone != prev_zone:
					suit_state_changed.emit()
				return environment_zone

	# 3. Check pressurized underground brick tunnels
	if _is_point_in_underground_tunnel(site, world_pos):
		environment_zone = EnvZone.INDOORS_HAB
		current_hab_id = "TUNNEL"
		ambient_pressure_kpa = HAB_AMBIENT_PRESSURE_KPA
		ambient_temp_c = 18.0
		if environment_zone != prev_zone:
			suit_state_changed.emit()
		return environment_zone

	# 4. Otherwise: Outdoors on Martian surface (Arcadia Planitia)
	environment_zone = EnvZone.OUTDOORS_MARS
	current_hab_id = ""
	ambient_pressure_kpa = MARS_AMBIENT_PRESSURE_KPA
	ambient_temp_c = MARS_NOMINAL_TEMP_C
	if environment_zone != prev_zone:
		suit_state_changed.emit()
	return environment_zone


# ==============================================================================
# SIMULATION STEP (CALLED BY WALK_CAMERA._PHYSICS_PROCESS OR DIRECTLY IN TESTS)
# ==============================================================================

func step_from_player(delta: float, is_sprinting: bool, is_hyperspeed: bool) -> void:
	if not enabled or _player == null or not is_instance_valid(_player):
		return
	var cur_pos := _player.global_position
	var dist_m := 0.0
	if _has_last_pos:
		var flat_delta := Vector2(cur_pos.x - _last_player_pos.x, cur_pos.z - _last_player_pos.z)
		var raw_dist := flat_delta.length()
		# Filter out instant teleports (F1/F2/F3/F6, save load, rescue) while keeping 5x hyperspeed sprints (~35 m/s)
		if raw_dist <= maxf(2.5, 50.0 * delta):
			dist_m = raw_dist
	_last_player_pos = cur_pos
	_has_last_pos = true

	refresh_environment(cur_pos)
	step_plss(delta, dist_m, is_sprinting, is_hyperspeed)


func step_plss(delta: float, move_dist_m: float = 0.0, is_sprinting: bool = false, is_hyperspeed: bool = false) -> void:
	if not enabled or delta <= 0.0:
		return

	var exposed := (environment_zone == EnvZone.OUTDOORS_MARS or environment_zone == EnvZone.IN_AIRLOCK_DEPRESSURIZED)
	if not exposed:
		_unsuited_exposure_s = 0.0
		_last_exertion_mode = "rest"
		_last_o2_rate_kg_hr = O2_RATE_REST_KG_PER_HR
		suit_pressure_kpa = SUIT_NOMINAL_PRESSURE_KPA if suit_donned else 0.0
		return

	if not suit_donned:
		suit_pressure_kpa = 0.0
		_unsuited_exposure_s += delta
		if _unsuited_exposure_s >= UNSUITED_EXPOSURE_LIMIT_S:
			trigger_emergency_rescue("unsuited_exposure")
		return

	# Suited & sealed in Martian ambient vacuum (0.6 kPa)
	suit_pressure_kpa = SUIT_NOMINAL_PRESSURE_KPA
	var dist_clean := maxf(0.0, move_dist_m)
	total_eva_distance_m += dist_clean

	var speed_mps := dist_clean / maxf(delta, 0.0001)
	var unscaled_mps := speed_mps / (HYPERSPEED_MULT if is_hyperspeed else 1.0)
	var work_o2_rate := O2_RATE_REST_KG_PER_HR
	var work_batt_w := BATT_LOAD_REST_W

	if dist_clean < 0.002 and speed_mps < 0.25:
		_last_exertion_mode = "rest"
		work_o2_rate = O2_RATE_REST_KG_PER_HR
		work_batt_w = BATT_LOAD_REST_W
	elif is_sprinting or unscaled_mps > 5.2:
		_last_exertion_mode = "sprint"
		work_o2_rate = O2_RATE_SPRINT_KG_PER_HR
		work_batt_w = BATT_LOAD_SPRINT_W
	else:
		_last_exertion_mode = "walk"
		var walk_t := clampf(unscaled_mps / 4.2, 0.35, 1.0)
		work_o2_rate = lerpf(O2_RATE_REST_KG_PER_HR, O2_RATE_WALK_KG_PER_HR, walk_t)
		work_batt_w = lerpf(BATT_LOAD_REST_W, BATT_LOAD_WALK_W, walk_t)

	_last_o2_rate_kg_hr = work_o2_rate

	# Equivalent EVA hours: gentle real-time metabolic baseline + distance-grounded regolith exertion
	var base_eva_hr := (delta / 3600.0) * EVA_REST_TIME_SCALE
	var dist_eva_hr := (dist_clean / EVA_TRAVERSE_PACE_MPS) / 3600.0

	var o2_used := O2_RATE_REST_KG_PER_HR * base_eva_hr + work_o2_rate * dist_eva_hr
	var batt_used := BATT_LOAD_REST_W * base_eva_hr + work_batt_w * dist_eva_hr
	var scrub_used := (o2_used / MAX_O2_KG) * CO2_SCRUBBER_PCT_PER_FULL_O2

	o2_kg = maxf(0.0, o2_kg - o2_used)
	battery_wh = maxf(0.0, battery_wh - batt_used)
	co2_scrubber_pct = maxf(0.0, co2_scrubber_pct - scrub_used)

	# Threshold warnings
	var o2_frac := get_o2_fraction()
	var batt_frac := get_battery_fraction()
	if o2_frac < WARN_O2_LOW_FRAC and not _warn_low_emitted and o2_kg > 0.0:
		_warn_low_emitted = true
		var msg_low := "PLSS CAUTION — O₂ below 25%% (%.0f%% · ~%.1f km range). Return to nearest Hab Airlock!" % [o2_frac * 100.0, get_estimated_range_km()]
		plss_warning.emit("low", msg_low)
		_show_player_toast(msg_low)
	if o2_frac < WARN_O2_CRIT_FRAC and not _warn_crit_emitted and o2_kg > 0.0:
		_warn_crit_emitted = true
		var msg_crit := "PLSS CRITICAL — O₂ below 10%! Emergency reserve active — Reach Airlock IMMEDIATELY!"
		plss_warning.emit("critical", msg_crit)
		_show_player_toast(msg_crit)
	if batt_frac < WARN_BATT_LOW_FRAC and not _warn_batt_low_emitted and battery_wh > 0.0:
		_warn_batt_low_emitted = true
		var msg_batt := "PLSS CAUTION — Battery pack below 20%% (%.0f Wh remaining)." % battery_wh
		plss_warning.emit("low", msg_batt)

	# Zero soft-lock emergency recovery when O₂ hits 0.0 outdoors
	if o2_kg <= 0.0:
		trigger_emergency_rescue("o2_depleted")


# ==============================================================================
# EMERGENCY SEV-1 RESCUE TO H1 MEDBAY (MED M-01)
# ==============================================================================

func trigger_emergency_rescue(reason: String = "o2_depleted") -> void:
	emergency_rescues_count += 1
	_unsuited_exposure_s = 0.0

	var billed_fee := _bill_emergency_rescue_fee(reason)

	# Relocate player safely inside H1 Medbay (MED M-01) with zero soft-lock
	if _player != null and is_instance_valid(_player):
		if _player.has_method("deserialize_player_state"):
			_player.call("deserialize_player_state", {
				"pos": [H1_MEDBAY_RESCUE_POS.x, H1_MEDBAY_RESCUE_POS.y, H1_MEDBAY_RESCUE_POS.z],
				"yaw": H1_MEDBAY_RESCUE_YAW,
				"pitch": H1_MEDBAY_RESCUE_PITCH,
				"crouching": false,
				"skip_eva_sync": true,
			})
		else:
			_player.global_position = H1_MEDBAY_RESCUE_POS
			if "velocity" in _player:
				_player.set("velocity", Vector3.ZERO)
		_last_player_pos = _player.global_position
		_has_last_pos = true

	# Doff suit & top off stowed PLSS so player awakens safe inside H1 Medbay
	suit_donned = false
	suit_pressure_kpa = 0.0
	_apply_plss_refill_values()
	refresh_environment(H1_MEDBAY_RESCUE_POS)

	var fee_line := ("\nEmergency SEV-1 dispatch & triage billed: $%d (Samira & Mateo)." % int(EMERGENCY_RESCUE_FEE_USD)) if billed_fee else ""
	var cause_line := "PLSS O₂ depleted on Martian surface." if reason == "o2_depleted" else "Unpressurized Martian surface exposure."
	_rescue_last_msg = "%s\nSEV-1 crew rescue dispatched — Dr. Samira & Mateo recovered you to H1 Medbay (MED M-01).%s" % [cause_line, fee_line]
	_rescue_fade_timer = RESCUE_FADE_DURATION_S
	if _rescue_overlay != null:
		_rescue_overlay.visible = enabled and not _menu_hidden
		_rescue_overlay.color = Color(0.07, 0.015, 0.015, 0.88)
	if _rescue_body_lbl != null:
		_rescue_body_lbl.text = _rescue_last_msg

	var toast_msg := "SEV-1 RESCUE → H1 MEDBAY (MED M-01)"
	if billed_fee:
		toast_msg += " · Samira & Mateo billed $%d" % int(EMERGENCY_RESCUE_FEE_USD)
	_show_player_toast(toast_msg)

	_refresh_hud_now()
	emergency_rescue_triggered.emit(reason)
	suit_state_changed.emit()


func _resolve_martian_economy() -> Object:
	if not is_inside_tree():
		return null
	var tree := get_tree()
	if tree == null or tree.root == null:
		return null
	for grp in tree.get_nodes_in_group("martian_economy"):
		if grp != null and is_instance_valid(grp) and not grp.is_queued_for_deletion():
			return grp
	var econ_node := tree.root.find_child("MartianEconomy", true, false)
	if econ_node != null and is_instance_valid(econ_node) and not econ_node.is_queued_for_deletion():
		return econ_node
	var hydro_mgr := tree.root.find_child("HydroLabManager", true, false)
	if hydro_mgr != null and "sim" in hydro_mgr:
		var sim_v: Variant = hydro_mgr.get("sim")
		if sim_v is Object and "economy" in (sim_v as Object):
			var econ_v: Variant = (sim_v as Object).get("economy")
			if econ_v is Object:
				return econ_v as Object
	return null


func _bill_emergency_rescue_fee(reason: String) -> bool:
	var econ := _resolve_martian_economy()
	if econ == null:
		return false
	if "enabled" in econ and not bool(econ.get("enabled")):
		return false
	if econ.has_method("record_emergency_eva_rescue_fee"):
		econ.call("record_emergency_eva_rescue_fee", EMERGENCY_RESCUE_FEE_USD, reason)
		return true
	if econ.has_method("record_eva_rescue_fee"):
		econ.call("record_eva_rescue_fee", EMERGENCY_RESCUE_FEE_USD, reason)
		return true
	if "cash_balance" in econ:
		var cur_cash := float(econ.get("cash_balance"))
		econ.set("cash_balance", cur_cash - EMERGENCY_RESCUE_FEE_USD)
		if "lifetime_expenses" in econ:
			econ.set("lifetime_expenses", float(econ.get("lifetime_expenses")) + EMERGENCY_RESCUE_FEE_USD)
		if econ.has_method("_record_ledger"):
			econ.call("_record_ledger", "eva_rescue", -EMERGENCY_RESCUE_FEE_USD, false, "SEV-1 Emergency EVA Rescue (Samira & Mateo · H1 Medbay)")
		if econ.has_method("_check_insolvency"):
			econ.call("_check_insolvency")
		if econ.has_signal("economy_changed"):
			econ.emit_signal("economy_changed")
		return true
	return false


func _show_player_toast(msg: String) -> void:
	if _player == null or not is_instance_valid(_player):
		return
	if _player.has_method("show_toast"):
		_player.call("show_toast", msg)
	elif _player.has_method("_show_toast"):
		_player.call("_show_toast", msg)


# ==============================================================================
# DIEGETIC VISOR CORNER HUD CONSTRUCTION & LIVE UPDATE
# ==============================================================================

func _build_visor_hud() -> void:
	_hud_layer = CanvasLayer.new()
	_hud_layer.name = "EvaVisorHUD"
	_hud_layer.layer = 6
	add_child(_hud_layer)

	# 1. Subtle visor perimeter & low-O₂ amber / critical-O₂ pulsing red edge glow
	_visor_overlay = _VisorEdgeOverlay.new()
	_visor_overlay.name = "VisorEdgeOverlay"
	_visor_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_visor_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_visor_overlay.visible = false
	_hud_layer.add_child(_visor_overlay)

	# 2. Sleek NASA-style top-left xEMU PLSS Telemetry Strip
	_telemetry_panel = PanelContainer.new()
	_telemetry_panel.name = "PlssTelemetryStrip"
	_telemetry_panel.anchor_left = 0.0
	_telemetry_panel.anchor_top = 0.0
	_telemetry_panel.anchor_right = 0.0
	_telemetry_panel.anchor_bottom = 0.0
	_telemetry_panel.offset_left = 16
	_telemetry_panel.offset_top = 14
	_telemetry_panel.offset_right = 330
	_telemetry_panel.offset_bottom = 128
	_telemetry_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_telemetry_panel.visible = false

	_telemetry_style = StyleBoxFlat.new()
	_telemetry_style.bg_color = Color(0.052, 0.068, 0.094, 0.84)
	_telemetry_style.border_color = Color(0.36, 0.78, 0.88, 0.65)
	_telemetry_style.set_border_width_all(1)
	_telemetry_style.border_width_left = 3
	_telemetry_style.set_corner_radius_all(6)
	_telemetry_style.content_margin_left = 12
	_telemetry_style.content_margin_right = 12
	_telemetry_style.content_margin_top = 8
	_telemetry_style.content_margin_bottom = 8
	_telemetry_panel.add_theme_stylebox_override("panel", _telemetry_style)
	_hud_layer.add_child(_telemetry_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 5)
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_telemetry_panel.add_child(vbox)

	var hdr_row := HBoxContainer.new()
	hdr_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(hdr_row)

	var title_lbl := Label.new()
	title_lbl.text = "xEMU PLSS TELEMETRY"
	title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_lbl.add_theme_font_size_override("font_size", 11)
	title_lbl.add_theme_color_override("font_color", Color(0.60, 0.84, 0.92))
	title_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hdr_row.add_child(title_lbl)

	_hdr_status_lbl = Label.new()
	_hdr_status_lbl.text = "EVA SEALED"
	_hdr_status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_hdr_status_lbl.add_theme_font_size_override("font_size", 11)
	_hdr_status_lbl.add_theme_color_override("font_color", Color(0.42, 0.94, 0.66))
	_hdr_status_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hdr_row.add_child(_hdr_status_lbl)

	_o2_lbl = Label.new()
	_o2_lbl.text = "O₂  100%  ·  0.85 kg  ·  ~12.9 km"
	_o2_lbl.add_theme_font_size_override("font_size", 13)
	_o2_lbl.add_theme_color_override("font_color", Color(0.95, 0.97, 0.99))
	_o2_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_o2_lbl)

	_o2_bar = ProgressBar.new()
	_o2_bar.min_value = 0.0
	_o2_bar.max_value = 100.0
	_o2_bar.value = 100.0
	_o2_bar.show_percentage = false
	_o2_bar.custom_minimum_size = Vector2(0, 7)
	_o2_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bar_bg := StyleBoxFlat.new()
	bar_bg.bg_color = Color(0.12, 0.16, 0.21, 0.95)
	bar_bg.set_corner_radius_all(3)
	_o2_bar_fill = StyleBoxFlat.new()
	_o2_bar_fill.bg_color = Color(0.32, 0.84, 0.92, 0.96)
	_o2_bar_fill.set_corner_radius_all(3)
	_o2_bar.add_theme_stylebox_override("background", bar_bg)
	_o2_bar.add_theme_stylebox_override("fill", _o2_bar_fill)
	vbox.add_child(_o2_bar)

	_batt_lbl = Label.new()
	_batt_lbl.text = "BATT 100% (1,200 Wh)  ·  CO₂ SCRUB 100%"
	_batt_lbl.add_theme_font_size_override("font_size", 11)
	_batt_lbl.add_theme_color_override("font_color", Color(0.78, 0.86, 0.92))
	_batt_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_batt_lbl)

	_batt_bar = ProgressBar.new()
	_batt_bar.min_value = 0.0
	_batt_bar.max_value = 100.0
	_batt_bar.value = 100.0
	_batt_bar.show_percentage = false
	_batt_bar.custom_minimum_size = Vector2(0, 4)
	_batt_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_batt_bar_fill = StyleBoxFlat.new()
	_batt_bar_fill.bg_color = Color(0.42, 0.82, 0.56, 0.92)
	_batt_bar_fill.set_corner_radius_all(2)
	_batt_bar.add_theme_stylebox_override("background", bar_bg)
	_batt_bar.add_theme_stylebox_override("fill", _batt_bar_fill)
	vbox.add_child(_batt_bar)

	_env_lbl = Label.new()
	_env_lbl.text = "SUIT 29.6 kPa   ·   EXT 0.6 kPa · -63 °C"
	_env_lbl.add_theme_font_size_override("font_size", 11)
	_env_lbl.add_theme_color_override("font_color", Color(0.86, 0.72, 0.54))
	_env_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_env_lbl)

	# 3. Subtle 1-line bottom prompt inside pressurized/depressurized airlock chamber
	_airlock_prompt_panel = PanelContainer.new()
	_airlock_prompt_panel.name = "AirlockSuitPrompt"
	_airlock_prompt_panel.anchor_left = 0.5
	_airlock_prompt_panel.anchor_right = 0.5
	_airlock_prompt_panel.anchor_top = 1.0
	_airlock_prompt_panel.anchor_bottom = 1.0
	_airlock_prompt_panel.offset_left = -215
	_airlock_prompt_panel.offset_right = 215
	_airlock_prompt_panel.offset_top = -110
	_airlock_prompt_panel.offset_bottom = -80
	_airlock_prompt_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_airlock_prompt_panel.visible = false
	var pr_sb := StyleBoxFlat.new()
	pr_sb.bg_color = Color(0.055, 0.078, 0.108, 0.86)
	pr_sb.border_color = Color(0.42, 0.82, 0.92, 0.68)
	pr_sb.set_border_width_all(1)
	pr_sb.set_corner_radius_all(8)
	pr_sb.content_margin_left = 14
	pr_sb.content_margin_right = 14
	pr_sb.content_margin_top = 5
	pr_sb.content_margin_bottom = 5
	_airlock_prompt_panel.add_theme_stylebox_override("panel", pr_sb)
	_hud_layer.add_child(_airlock_prompt_panel)

	_airlock_prompt_lbl = Label.new()
	_airlock_prompt_lbl.text = "[G] Don xEMU EVA Suit & Refill PLSS"
	_airlock_prompt_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_airlock_prompt_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_airlock_prompt_lbl.add_theme_font_size_override("font_size", 13)
	_airlock_prompt_lbl.add_theme_color_override("font_color", Color(0.94, 0.97, 1.0))
	_airlock_prompt_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_airlock_prompt_panel.add_child(_airlock_prompt_lbl)

	# 4. Cinematic Hypoxia Fade & SEV-1 Rescue Recovery Overlay
	_rescue_overlay = ColorRect.new()
	_rescue_overlay.name = "HypoxiaRescueOverlay"
	_rescue_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_rescue_overlay.color = Color(0.07, 0.015, 0.015, 0.0)
	_rescue_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rescue_overlay.visible = false
	_hud_layer.add_child(_rescue_overlay)

	_rescue_card = PanelContainer.new()
	_rescue_card.anchor_left = 0.5
	_rescue_card.anchor_right = 0.5
	_rescue_card.anchor_top = 0.5
	_rescue_card.anchor_bottom = 0.5
	_rescue_card.offset_left = -280
	_rescue_card.offset_right = 280
	_rescue_card.offset_top = -74
	_rescue_card.offset_bottom = 74
	_rescue_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var rc_sb := StyleBoxFlat.new()
	rc_sb.bg_color = Color(0.08, 0.04, 0.045, 0.92)
	rc_sb.border_color = Color(0.94, 0.30, 0.22, 0.85)
	rc_sb.set_border_width_all(2)
	rc_sb.set_corner_radius_all(8)
	rc_sb.content_margin_left = 20
	rc_sb.content_margin_right = 20
	rc_sb.content_margin_top = 14
	rc_sb.content_margin_bottom = 14
	_rescue_card.add_theme_stylebox_override("panel", rc_sb)
	_rescue_overlay.add_child(_rescue_card)

	var rc_vbox := VBoxContainer.new()
	rc_vbox.add_theme_constant_override("separation", 6)
	rc_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rescue_card.add_child(rc_vbox)

	var rc_title := Label.new()
	rc_title.text = "HYPOXIA RECOVERY  ·  SEV-1 CREW RESCUE"
	rc_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	rc_title.add_theme_font_size_override("font_size", 15)
	rc_title.add_theme_color_override("font_color", Color(0.98, 0.42, 0.34))
	rc_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rc_vbox.add_child(rc_title)

	_rescue_body_lbl = Label.new()
	_rescue_body_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_rescue_body_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_rescue_body_lbl.add_theme_font_size_override("font_size", 13)
	_rescue_body_lbl.add_theme_color_override("font_color", Color(0.95, 0.92, 0.88))
	_rescue_body_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rc_vbox.add_child(_rescue_body_lbl)


func update_visuals(delta: float, modal_open: bool, menu_blocking: bool) -> void:
	_modal_hidden = modal_open
	_menu_hidden = menu_blocking
	_pulse_time += delta

	if _rescue_fade_timer > 0.0:
		_rescue_fade_timer = maxf(0.0, _rescue_fade_timer - delta)
		if _rescue_overlay != null:
			_rescue_overlay.visible = _rescue_fade_timer > 0.0 and enabled and not menu_blocking
			if _rescue_overlay.visible:
				var frac := _rescue_fade_timer / RESCUE_FADE_DURATION_S
				var veil_a := clampf(frac * 1.15, 0.0, 0.88)
				_rescue_overlay.color = Color(0.07, 0.015, 0.015, veil_a)
				if _rescue_card != null:
					_rescue_card.modulate.a = clampf(frac * 1.45, 0.0, 1.0)
				if _rescue_body_lbl != null:
					_rescue_body_lbl.text = _rescue_last_msg
	elif _rescue_overlay != null and _rescue_overlay.visible:
		_rescue_overlay.visible = false

	_hud_refresh_accum += delta
	var need_fast_pulse := suit_donned and (environment_zone == EnvZone.OUTDOORS_MARS or environment_zone == EnvZone.IN_AIRLOCK_DEPRESSURIZED) and get_o2_fraction() < WARN_O2_CRIT_FRAC
	if need_fast_pulse or _hud_refresh_accum >= 0.10:
		_hud_refresh_accum = 0.0
		_refresh_hud_now()


func _refresh_hud_now() -> void:
	if _telemetry_panel == null:
		return

	if not enabled or _menu_hidden:
		_telemetry_panel.visible = false
		if _airlock_prompt_panel != null:
			_airlock_prompt_panel.visible = false
		if _visor_overlay != null:
			_visor_overlay.visible = false
			_visor_overlay.mode = 0
		return

	var exposed := (environment_zone == EnvZone.OUTDOORS_MARS or environment_zone == EnvZone.IN_AIRLOCK_DEPRESSURIZED)
	var show_telemetry := suit_donned and not _modal_hidden and (exposed or environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED)
	_telemetry_panel.visible = show_telemetry

	var o2_frac := get_o2_fraction()
	var batt_frac := get_battery_fraction()
	var o2_pct := o2_frac * 100.0
	var batt_pct := batt_frac * 100.0

	if show_telemetry:
		var est_km := get_estimated_range_km()
		var est_min := get_estimated_minutes_remaining()
		_o2_lbl.text = "O₂  %.0f%%  ·  %.2f kg  ·  ~%.1f km / %.0fm" % [o2_pct, o2_kg, est_km, est_min]
		_o2_bar.value = o2_pct
		_batt_lbl.text = "BATT %.0f%% (%.0f Wh)  ·  CO₂ SCRUB %.0f%%" % [batt_pct, battery_wh, co2_scrubber_pct]
		_batt_bar.value = batt_pct

		var ext_str := "EXT %.1f kPa · %.0f °C" % [ambient_pressure_kpa, ambient_temp_c]
		_env_lbl.text = "SUIT %.1f kPa   ·   %s" % [suit_pressure_kpa, ext_str]

		if not exposed:
			_hdr_status_lbl.text = "PLSS STANDBY"
			_hdr_status_lbl.add_theme_color_override("font_color", Color(0.56, 0.86, 0.96))
			_telemetry_style.border_color = Color(0.36, 0.78, 0.88, 0.65)
			_o2_bar_fill.bg_color = Color(0.32, 0.84, 0.92, 0.96)
		elif o2_frac < WARN_O2_CRIT_FRAC:
			var p := 0.5 + 0.5 * sin(_pulse_time * 7.5)
			_hdr_status_lbl.text = "CRITICAL O₂!"
			_hdr_status_lbl.add_theme_color_override("font_color", Color(1.0, 0.28 + 0.24 * p, 0.24))
			_telemetry_style.border_color = Color(0.96, 0.22, 0.18, 0.60 + 0.38 * p)
			_o2_bar_fill.bg_color = Color(0.96, 0.22, 0.18, 0.96)
		elif o2_frac < WARN_O2_LOW_FRAC:
			_hdr_status_lbl.text = "LOW O₂ CAUTION"
			_hdr_status_lbl.add_theme_color_override("font_color", Color(0.98, 0.68, 0.20))
			_telemetry_style.border_color = Color(0.95, 0.60, 0.16, 0.85)
			_o2_bar_fill.bg_color = Color(0.95, 0.62, 0.16, 0.96)
		else:
			_hdr_status_lbl.text = "EVA SEALED"
			_hdr_status_lbl.add_theme_color_override("font_color", Color(0.42, 0.94, 0.66))
			_telemetry_style.border_color = Color(0.36, 0.78, 0.88, 0.65)
			_o2_bar_fill.bg_color = Color(0.32, 0.84, 0.92, 0.96)

		_batt_bar_fill.bg_color = Color(0.94, 0.62, 0.18, 0.94) if batt_frac < WARN_BATT_LOW_FRAC else Color(0.42, 0.82, 0.56, 0.92)

	# Visor edge framing & amber/red low-O2 tint (only when suited & exposed outdoors / depressurized)
	if _visor_overlay != null:
		if suit_donned and exposed and not _modal_hidden:
			_visor_overlay.visible = true
			_visor_overlay.pulse_phase = _pulse_time
			if o2_frac < WARN_O2_CRIT_FRAC:
				_visor_overlay.mode = 3
			elif o2_frac < WARN_O2_LOW_FRAC:
				_visor_overlay.mode = 2
			else:
				_visor_overlay.mode = 1
			_visor_overlay.queue_redraw()
		else:
			_visor_overlay.visible = false
			_visor_overlay.mode = 0

	# Subtle 1-line bottom prompt when standing inside ANY hab airlock chamber
	if _airlock_prompt_panel != null and _airlock_prompt_lbl != null:
		var show_prompt := is_in_airlock() and not _modal_hidden
		_airlock_prompt_panel.visible = show_prompt
		if show_prompt:
			if environment_zone == EnvZone.IN_AIRLOCK_PRESSURIZED:
				if not suit_donned:
					_airlock_prompt_lbl.text = "[G] Don xEMU EVA Suit & Refill PLSS"
					_airlock_prompt_lbl.add_theme_color_override("font_color", Color(0.68, 0.96, 0.84))
				elif o2_frac < 0.995 or batt_frac < 0.995 or co2_scrubber_pct < 99.5:
					_airlock_prompt_lbl.text = "[G] Doff xEMU Suit & Refill PLSS"
					_airlock_prompt_lbl.add_theme_color_override("font_color", Color(0.94, 0.96, 1.0))
				else:
					_airlock_prompt_lbl.text = "[G] Doff xEMU Suit"
					_airlock_prompt_lbl.add_theme_color_override("font_color", Color(0.94, 0.96, 1.0))
			else:
				_airlock_prompt_lbl.text = "AIRLOCK DEPRESSURIZED (%.1f kPa)  ·  Pressurize to Doff xEMU Suit" % ambient_pressure_kpa
				_airlock_prompt_lbl.add_theme_color_override("font_color", Color(0.98, 0.72, 0.34))
