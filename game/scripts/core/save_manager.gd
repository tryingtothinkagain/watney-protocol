class_name SaveManager
extends RefCounted
## Versioned JSON Save/Load Engine for Watney Protocol (Ticket A4).
## Pure static utility API with zero autoload dependency — works identically in
## live gameplay and headless SceneTree verification tests.
##
## Guarantees:
## - Separate `game_version` (human build label) vs `save_schema_version` (integer contract).
## - Atomic writes via `.tmp` staging file + safe swap (never leaves half-written JSON).
## - Automatic `<file>.v<old>.bak.json` backup before any schema migration mutates a save.
## - Explicit compatibility badges (`COMPATIBLE`, `MIGRATE`, `INCOMPATIBLE`, `CORRUPT`).
## - Zero crashes on missing, empty, truncated, malformed, older, or newer save files.

const GAME_VERSION: String = "0.3.0-alpha"
const SAVE_SCHEMA_VERSION: int = 1
const MIN_SUPPORTED_SCHEMA: int = 1
const DEFAULT_SAVE_DIR: String = "user://saves"
const AUTOSAVE_SLOT_ID: String = "autosave"
const QUICKSAVE_SLOT_ID: String = "quicksave"

# Locked SpaceX Starship (Ship 5, Sol 1 Player Arrival) ICON Project Olympus Pad 2 coordinates
# (matches mars_surface_infra_builder.gd & mars_landscape_builder.gd; Pad 1 Ship 4 is at 180, 300)
const STARSHIP_PAD_XZ: Vector2 = Vector2(360.0, 300.0)
const STARSHIP_PAD_TOP_Y: float = 0.54
# Ship-local offset right outside the parked yellow external crew lift basket at (1.48, 0, 5.12):
# Clears lift truss collider [0.68..2.28, 4.32..5.92], leg #1 footpad [-0.95..0.95, 5.40..7.30],
# and leg #0 footpad [4.55..6.45, 2.22..4.13] by >1.35 m while staying well inside sintered pad (r=8.10 m < 15.6 m).
const STARSHIP_LIFT_EXIT_LOCAL: Vector3 = Vector3(2.65, 0.02, 7.65)

enum CompatStatus {
	COMPATIBLE,
	MIGRATABLE,
	INCOMPATIBLE_TOO_NEW,
	INCOMPATIBLE_TOO_OLD,
	CORRUPT,
}

# Static scene-transition handshake for clean Earth Tutorial <-> Mars `main.tscn` handoffs
static var skip_menu_on_next_boot: bool = false
static var pending_load_slot: String = ""
static var show_mars_arrival_card: bool = false
static var spawn_at_starship_on_next_boot: bool = false


static func request_mars_arrival(show_arrival_card: bool = false, spawn_at_starship: bool = true) -> void:
	## Queue a one-shot direct arrival into Mars `main.tscn` (bypassing Splash & Main Menu).
	skip_menu_on_next_boot = true
	show_mars_arrival_card = show_arrival_card
	spawn_at_starship_on_next_boot = spawn_at_starship
	pending_load_slot = ""


static func request_main_menu_boot() -> void:
	## Clear any pending direct-launch handshake so the next `main.tscn` load enters the Main Menu.
	skip_menu_on_next_boot = false
	show_mars_arrival_card = false
	spawn_at_starship_on_next_boot = false
	pending_load_slot = ""


static func has_pending_mars_launch() -> bool:
	return (
		skip_menu_on_next_boot
		or show_mars_arrival_card
		or spawn_at_starship_on_next_boot
		or not pending_load_slot.is_empty()
	)


static func consume_mars_launch_request() -> Dictionary:
	## Atomically read and clear all one-shot Mars arrival / direct-load handshake flags.
	var req := {
		"skip_menu": skip_menu_on_next_boot,
		"show_arrival_card": show_mars_arrival_card,
		"spawn_at_starship": spawn_at_starship_on_next_boot,
		"load_slot": pending_load_slot,
	}
	skip_menu_on_next_boot = false
	show_mars_arrival_card = false
	spawn_at_starship_on_next_boot = false
	pending_load_slot = ""
	return req


# ==============================================================================
# SLOT & PATH UTILITIES
# ==============================================================================

static func sanitize_slot_id(raw: String) -> String:
	## Convert arbitrary user slot names into safe, portable lowercase filenames.
	## Strips path separators, traversal sequences, and reserved `.bak` suffixes.
	var s := raw.strip_edges().to_lower()
	var out := ""
	var prev_us := false
	for i in range(s.length()):
		var ch := s.substr(i, 1)
		var code := ch.unicode_at(0)
		var is_alpha := (code >= 97 and code <= 122)
		var is_digit := (code >= 48 and code <= 57)
		if is_alpha or is_digit or ch == "-":
			out += ch
			prev_us = false
		elif ch == "_" or ch == " " or ch == "." or ch == "/" or ch == "\\":
			if not prev_us and out.length() > 0:
				out += "_"
				prev_us = true
		else:
			if not prev_us and out.length() > 0:
				out += "_"
				prev_us = true

	while out.begins_with("_") or out.begins_with("-"):
		out = out.substr(1)
	while out.ends_with("_") or out.ends_with("-"):
		out = out.substr(0, out.length() - 1)

	if out.ends_with("_bak") or out == "bak":
		out += "_slot"
	if out.length() > 48:
		out = out.substr(0, 48)
		while out.ends_with("_") or out.ends_with("-"):
			out = out.substr(0, out.length() - 1)
	if out.is_empty():
		return "slot_1"
	return out


static func get_save_path(slot_id: String, save_dir: String = DEFAULT_SAVE_DIR) -> String:
	var dir_clean := save_dir.strip_edges()
	if dir_clean.is_empty():
		dir_clean = DEFAULT_SAVE_DIR
	while dir_clean.ends_with("/") and dir_clean != "user://" and dir_clean != "res://":
		dir_clean = dir_clean.substr(0, dir_clean.length() - 1)
	var clean_slot := sanitize_slot_id(slot_id)
	if dir_clean.ends_with("://"):
		return dir_clean + clean_slot + ".json"
	return dir_clean + "/" + clean_slot + ".json"


static func ensure_save_dir(save_dir: String = DEFAULT_SAVE_DIR) -> Error:
	var abs_dir := ProjectSettings.globalize_path(save_dir)
	if DirAccess.dir_exists_absolute(abs_dir):
		return OK
	return DirAccess.make_dir_recursive_absolute(abs_dir)


static func _get_utc_iso_timestamp() -> String:
	return Time.get_datetime_string_from_system(true, false) + "Z"


static func _parse_schema_int(val: Variant) -> int:
	if val is int:
		return int(val)
	if val is float:
		var f := float(val)
		if is_nan(f) or is_inf(f):
			return -1
		if absf(f - roundf(f)) > 0.0001:
			return -1
		return int(roundf(f))
	return -1


# ==============================================================================
# COMPATIBILITY & VERSIONED MIGRATION CHAIN
# ==============================================================================

static func check_compatibility(header: Dictionary) -> Dictionary:
	## Inspect a save file's top-level dictionary and return explicit compatibility status,
	## UI badge text, load permission flag, and human-readable diagnostic reason.
	if header.is_empty() or not header.has("save_schema_version"):
		return {
			"status": CompatStatus.CORRUPT,
			"can_load": false,
			"badge": "CORRUPT",
			"reason": "Corrupt Save File — missing save_schema_version header",
			"game_version": "unknown",
			"schema_version": -1,
		}

	var schema_v := _parse_schema_int(header.get("save_schema_version", -1))
	var gver := String(header.get("game_version", "unknown")).strip_edges()
	if gver.is_empty():
		gver = "unknown"

	if schema_v < 0:
		return {
			"status": CompatStatus.CORRUPT,
			"can_load": false,
			"badge": "CORRUPT",
			"reason": "Corrupt Save File — invalid schema version",
			"game_version": gver,
			"schema_version": schema_v,
		}

	if header.has("min_compatible_schema"):
		var min_req := _parse_schema_int(header.get("min_compatible_schema", 1))
		if min_req > SAVE_SCHEMA_VERSION:
			return {
				"status": CompatStatus.INCOMPATIBLE_TOO_NEW,
				"can_load": false,
				"badge": "INCOMPATIBLE",
				"reason": "Made in newer build (Schema v%d, %s) — Update required" % [schema_v, gver],
				"game_version": gver,
				"schema_version": schema_v,
			}

	if schema_v > SAVE_SCHEMA_VERSION:
		return {
			"status": CompatStatus.INCOMPATIBLE_TOO_NEW,
			"can_load": false,
			"badge": "INCOMPATIBLE",
			"reason": "Made in newer build (Schema v%d, %s) — Update required" % [schema_v, gver],
			"game_version": gver,
			"schema_version": schema_v,
		}

	if schema_v < MIN_SUPPORTED_SCHEMA:
		return {
			"status": CompatStatus.INCOMPATIBLE_TOO_OLD,
			"can_load": false,
			"badge": "INCOMPATIBLE",
			"reason": "Retired Schema v%d (%s) — Incompatible with Schema v%d" % [schema_v, gver, SAVE_SCHEMA_VERSION],
			"game_version": gver,
			"schema_version": schema_v,
		}

	if schema_v < SAVE_SCHEMA_VERSION:
		return {
			"status": CompatStatus.MIGRATABLE,
			"can_load": true,
			"badge": "MIGRATE",
			"reason": "Legacy Schema v%d (%s) → Auto-Migrate to v%d" % [schema_v, gver, SAVE_SCHEMA_VERSION],
			"game_version": gver,
			"schema_version": schema_v,
		}

	return {
		"status": CompatStatus.COMPATIBLE,
		"can_load": true,
		"badge": "COMPATIBLE",
		"reason": "v%s · Schema v%d · OK" % [gver, schema_v],
		"game_version": gver,
		"schema_version": schema_v,
	}


static func _write_migration_backup(file_path: String, old_schema: int) -> String:
	if file_path.is_empty():
		return ""
	var abs_src := ProjectSettings.globalize_path(file_path)
	if not FileAccess.file_exists(abs_src):
		return ""
	var base := file_path
	if base.ends_with(".json"):
		base = base.substr(0, base.length() - 5)
	var bak_path := "%s.v%d.bak.json" % [base, old_schema]
	var abs_bak := ProjectSettings.globalize_path(bak_path)
	var src_f := FileAccess.open(abs_src, FileAccess.READ)
	if src_f == null:
		return ""
	var raw_text := src_f.get_as_text()
	src_f.close()
	var bak_f := FileAccess.open(abs_bak, FileAccess.WRITE)
	if bak_f == null:
		return ""
	bak_f.store_string(raw_text)
	bak_f.flush()
	bak_f.close()
	return bak_path


static func migrate_save_data(data: Dictionary, file_path: String = "") -> Dictionary:
	## Validate compatibility and step an older save forward through sequential schema migrations.
	## Automatically writes `<file>.v<old>.bak.json` before mutating if `file_path` is provided.
	var compat := check_compatibility(data)
	if not bool(compat.get("can_load", false)):
		return {
			"ok": false,
			"migrated": false,
			"from_schema": int(compat.get("schema_version", -1)),
			"to_schema": SAVE_SCHEMA_VERSION,
			"backup_path": "",
			"data": {},
			"compat": compat,
			"error": String(compat.get("reason", "Incompatible save file")),
		}

	var working: Dictionary = data.duplicate(true)
	var orig_schema := _parse_schema_int(working.get("save_schema_version", SAVE_SCHEMA_VERSION))
	var cur_schema := orig_schema
	if cur_schema == SAVE_SCHEMA_VERSION:
		return {
			"ok": true,
			"migrated": false,
			"from_schema": orig_schema,
			"to_schema": SAVE_SCHEMA_VERSION,
			"backup_path": "",
			"data": working,
			"compat": compat,
			"error": "",
		}

	var backup_path := _write_migration_backup(file_path, orig_schema)

	# Sequential versioned migration chain (add `1: working = _migrate_v1_to_v2(working)` when bumping schema!)
	while cur_schema < SAVE_SCHEMA_VERSION:
		match cur_schema:
			_:
				return {
					"ok": false,
					"migrated": false,
					"from_schema": orig_schema,
					"to_schema": SAVE_SCHEMA_VERSION,
					"backup_path": backup_path,
					"data": {},
					"compat": compat,
					"error": "No migration step defined from Schema v%d to v%d" % [cur_schema, cur_schema + 1],
				}

	working["save_schema_version"] = SAVE_SCHEMA_VERSION
	working["min_compatible_schema"] = MIN_SUPPORTED_SCHEMA
	working["game_version"] = GAME_VERSION
	working["migrated_from_schema"] = orig_schema
	working["migrated_at_utc"] = _get_utc_iso_timestamp()
	return {
		"ok": true,
		"migrated": true,
		"from_schema": orig_schema,
		"to_schema": SAVE_SCHEMA_VERSION,
		"backup_path": backup_path,
		"data": working,
		"compat": compat,
		"error": "",
	}


# ==============================================================================
# JSON SAFETY HELPERS
# ==============================================================================

static func _sanitize_for_json(val: Variant) -> Variant:
	if val == null or val is bool or val is int or val is String:
		return val
	if val is float:
		var f := float(val)
		if is_nan(f) or is_inf(f):
			return 0.0
		return f
	if val is Vector3:
		var v3: Vector3 = val
		return [v3.x, v3.y, v3.z]
	if val is Vector2:
		var v2: Vector2 = val
		return [v2.x, v2.y]
	if val is Vector2i:
		var v2i: Vector2i = val
		return [v2i.x, v2i.y]
	if val is Color:
		var c: Color = val
		return [c.r, c.g, c.b, c.a]
	if val is PackedFloat32Array:
		var pfa: PackedFloat32Array = val
		var out_pf: Array = []
		for x in pfa:
			out_pf.append(0.0 if (is_nan(x) or is_inf(x)) else x)
		return out_pf
	if val is PackedInt32Array:
		var pia: PackedInt32Array = val
		var out_pi: Array = []
		for x in pia:
			out_pi.append(x)
		return out_pi
	if val is PackedStringArray:
		var psa: PackedStringArray = val
		var out_ps: Array = []
		for x in psa:
			out_ps.append(x)
		return out_ps
	if val is Array:
		var arr: Array = val
		var out_arr: Array = []
		for item in arr:
			out_arr.append(_sanitize_for_json(item))
		return out_arr
	if val is Dictionary:
		var d: Dictionary = val
		var out_d: Dictionary = {}
		for k in d.keys():
			out_d[String(k)] = _sanitize_for_json(d[k])
		return out_d
	return str(val)


# ==============================================================================
# SCENE NODE DISCOVERY & STATE COLLECTION / APPLICATION
# ==============================================================================

static func _find_mars_clock(scene_root: Node) -> Node:
	if scene_root == null:
		return null
	var direct := scene_root.get_node_or_null("MarsClock")
	if direct != null:
		return direct
	if "mars_clock" in scene_root:
		var prop_mc: Variant = scene_root.get("mars_clock")
		if prop_mc is Node and is_instance_valid(prop_mc):
			return prop_mc as Node
	var hydro_mgr := _find_hydro_mgr(scene_root)
	if hydro_mgr != null and "mars_clock" in hydro_mgr:
		var hm_mc: Variant = hydro_mgr.get("mars_clock")
		if hm_mc is Node and is_instance_valid(hm_mc):
			return hm_mc as Node
	return scene_root.find_child("MarsClock", true, false)


static func _find_hydro_mgr(scene_root: Node) -> Node:
	if scene_root == null:
		return null
	var direct := scene_root.get_node_or_null("HydroLabManager")
	if direct != null:
		return direct
	return scene_root.find_child("HydroLabManager", true, false)


static func _find_hydro_sim(scene_root: Node) -> Object:
	if scene_root == null:
		return null
	var hydro_mgr := _find_hydro_mgr(scene_root)
	if hydro_mgr != null and "sim" in hydro_mgr:
		var s: Variant = hydro_mgr.get("sim")
		if s is Object:
			return s as Object
	if "sim" in scene_root:
		var direct_s: Variant = scene_root.get("sim")
		if direct_s is Object:
			return direct_s as Object
	return null


static func _find_walk_player(scene_root: Node) -> Node:
	if scene_root == null:
		return null
	var direct := scene_root.get_node_or_null("WalkPlayer")
	if direct != null:
		return direct
	return scene_root.find_child("WalkPlayer", true, false)


static func _fallback_serialize_clock(mc: Node) -> Dictionary:
	return {
		"sol": int(mc.get("sol")),
		"minutes_in_sol": float(mc.get("minutes_in_sol")),
		"sol_length_minutes": float(mc.get("sol_length_minutes")),
		"time_scale_min_per_sec": float(mc.get("time_scale_min_per_sec")),
		"paused": bool(mc.get("paused")),
		"site_latitude_deg": float(mc.get("site_latitude_deg")),
		"site_longitude_deg": float(mc.get("site_longitude_deg")),
		"arrival_jd_utc": float(mc.get("arrival_jd_utc")),
	}


static func _fallback_deserialize_clock(mc: Node, state: Dictionary) -> void:
	if state.has("sol_length_minutes"):
		mc.set("sol_length_minutes", maxf(60.0, float(state["sol_length_minutes"])))
	if state.has("time_scale_min_per_sec"):
		mc.set("time_scale_min_per_sec", maxf(0.0, float(state["time_scale_min_per_sec"])))
	if state.has("site_latitude_deg"):
		mc.set("site_latitude_deg", float(state["site_latitude_deg"]))
	if state.has("site_longitude_deg"):
		mc.set("site_longitude_deg", float(state["site_longitude_deg"]))
	if state.has("arrival_jd_utc"):
		mc.set("arrival_jd_utc", float(state["arrival_jd_utc"]))
	if state.has("paused"):
		mc.set("paused", bool(state["paused"]))
	var target_sol := maxi(1, int(state.get("sol", 1)))
	var target_min := float(state.get("minutes_in_sol", 540.0))
	if mc.has_method("set_time"):
		mc.call("set_time", target_sol, target_min)
	else:
		mc.set("sol", target_sol)
		mc.set("minutes_in_sol", target_min)


static func _fallback_serialize_player(player: Node) -> Dictionary:
	if not (player is Node3D):
		return {}
	var p3d := player as Node3D
	var gp := p3d.global_position
	return {
		"pos": [gp.x, gp.y, gp.z],
		"yaw": float(player.get("_yaw")) if "_yaw" in player else 0.0,
		"pitch": float(player.get("_pitch")) if "_pitch" in player else 0.0,
		"crouching": bool(player.get("_crouching")) if "_crouching" in player else false,
	}


static func _fallback_deserialize_player(player: Node, state: Dictionary) -> void:
	if not (player is Node3D) or state.is_empty():
		return
	var p3d := player as Node3D
	var pos_v: Variant = state.get("pos", null)
	if pos_v is Array and (pos_v as Array).size() >= 3:
		var pa := pos_v as Array
		p3d.global_position = Vector3(float(pa[0]), float(pa[1]), float(pa[2]))
	if "velocity" in player:
		player.set("velocity", Vector3.ZERO)
	if "_yaw" in player and state.has("yaw"):
		player.set("_yaw", float(state["yaw"]))
	if "_pitch" in player and state.has("pitch"):
		player.set("_pitch", clampf(float(state["pitch"]), -1.35, 1.35))
	var pivot := player.get_node_or_null("Pivot") as Node3D
	if pivot != null and "_yaw" in player and "_pitch" in player:
		pivot.rotation = Vector3(float(player.get("_pitch")), float(player.get("_yaw")), 0.0)
	if "_crouching" in player and state.has("crouching"):
		player.set("_crouching", bool(state["crouching"]))
		if player.has_method("_apply_crouch"):
			player.call("_apply_crouch")
	if p3d.has_method("reset_physics_interpolation"):
		p3d.reset_physics_interpolation()


static func _compute_hydro_summary(sim: Object) -> Dictionary:
	if sim == null:
		return {
			"living_plants": 0,
			"mature_plants": 0,
			"total_harvest_g": 0.0,
			"racks": 0,
			"dwc_units": 0,
		}
	if sim.has_method("get_save_summary"):
		var raw: Variant = sim.call("get_save_summary")
		if raw is Dictionary:
			return (raw as Dictionary).duplicate(true)

	var living := 0
	var mature := 0
	var plants_v: Variant = sim.get("plants")
	if plants_v is Dictionary:
		var pd := plants_v as Dictionary
		for pid in pd.keys():
			var p: Variant = pd[pid]
			if p is Dictionary:
				var pdict := p as Dictionary
				if bool(pdict.get("alive", false)):
					living += 1
					var stg := String(pdict.get("stage", ""))
					if stg == "mature" or stg == "ripe" or stg == "harvestable":
						mature += 1
	var racks_v: Variant = sim.get("racks")
	var dwc_v: Variant = sim.get("dwc_units")
	return {
		"living_plants": living,
		"mature_plants": mature,
		"total_harvest_g": float(sim.get("total_harvest_fresh_g")) if "total_harvest_fresh_g" in sim else 0.0,
		"racks": (racks_v as Dictionary).size() if racks_v is Dictionary else 0,
		"dwc_units": (dwc_v as Dictionary).size() if dwc_v is Dictionary else 0,
	}


static func collect_scene_state(scene_root: Node, slot_id: String, label: String) -> Dictionary:
	## Collect complete versioned JSON save envelope from the active scene tree.
	var clean_slot := sanitize_slot_id(slot_id)
	var mc := _find_mars_clock(scene_root)
	var sim := _find_hydro_sim(scene_root)
	var walk_player := _find_walk_player(scene_root)

	var clock_state: Dictionary = {}
	var sol := 1
	var earth_date := "2037-12-17"
	if mc != null:
		if mc.has_method("serialize_state"):
			var cs: Variant = mc.call("serialize_state")
			if cs is Dictionary:
				clock_state = cs as Dictionary
		else:
			clock_state = _fallback_serialize_clock(mc)
		sol = maxi(1, int(mc.get("sol")))
		if mc.has_method("format_earth_date"):
			earth_date = String(mc.call("format_earth_date")).replace(" UTC", "").strip_edges()
	elif sim != null and sim.has_method("get_current_sol"):
		sol = maxi(1, int(sim.call("get_current_sol")))

	var hydro_state: Dictionary = {}
	if sim != null and sim.has_method("serialize_state"):
		var hs: Variant = sim.call("serialize_state")
		if hs is Dictionary:
			hydro_state = hs as Dictionary

	var economy_state: Dictionary = {}
	if sim != null and "economy" in sim:
		var econ_v: Variant = sim.get("economy")
		if econ_v is Object and (econ_v as Object).has_method("serialize_state"):
			var es: Variant = (econ_v as Object).call("serialize_state")
			if es is Dictionary:
				economy_state = es as Dictionary

	var hydro_sum := _compute_hydro_summary(sim)
	var player_state: Dictionary = {}
	if walk_player != null:
		if walk_player.has_method("serialize_player_state"):
			var ps: Variant = walk_player.call("serialize_player_state")
			if ps is Dictionary:
				player_state = ps as Dictionary
		else:
			player_state = _fallback_serialize_player(walk_player)

	var site_state: Dictionary = {}
	if scene_root != null and scene_root.has_method("serialize_site_state"):
		var ss: Variant = scene_root.call("serialize_site_state")
		if ss is Dictionary:
			site_state = ss as Dictionary

	var scene_mode := "mars"
	if scene_root != null and "scene_mode" in scene_root:
		var sm_str := String(scene_root.get("scene_mode")).strip_edges()
		if not sm_str.is_empty():
			scene_mode = sm_str

	var final_label := label.strip_edges()
	if final_label.is_empty():
		final_label = "Sol %d Mission Save" % sol

	var summary: Dictionary = {
		"sol": sol,
		"earth_date": earth_date,
		"living_plants": int(hydro_sum.get("living_plants", 0)),
		"mature_plants": int(hydro_sum.get("mature_plants", 0)),
		"total_harvest_g": float(hydro_sum.get("total_harvest_g", 0.0)),
		"racks": int(hydro_sum.get("racks", 0)),
		"dwc_units": int(hydro_sum.get("dwc_units", 0)),
		"cash_balance": float(hydro_sum.get("cash_balance", 45000.0)),
		"unread_inbox": int(hydro_sum.get("unread_inbox", 0)),
		"storm_state": String(hydro_sum.get("storm_state", "CLEAR")),
		"dust_tau": float(hydro_sum.get("dust_tau", 0.35)),
		"first_sprout_recorded": bool(hydro_sum.get("first_sprout_recorded", false)),
		"ship06_used_kg": float(hydro_sum.get("ship06_used_kg", 0.0)),
		"ship06_max_kg": float(hydro_sum.get("ship06_max_kg", 120.0)),
	}

	return {
		"game_version": GAME_VERSION,
		"save_schema_version": SAVE_SCHEMA_VERSION,
		"min_compatible_schema": MIN_SUPPORTED_SCHEMA,
		"saved_at_utc": _get_utc_iso_timestamp(),
		"slot_id": clean_slot,
		"label": final_label,
		"scene_mode": scene_mode,
		"summary": summary,
		"world": {
			"mars_clock": clock_state,
			"player": player_state,
			"site": site_state,
		},
		"hydro": hydro_state,
		"economy": economy_state,
	}


static func apply_scene_state(scene_root: Node, data: Dictionary, file_path: String = "") -> Dictionary:
	## Validate compatibility, run any required schema migrations, and apply loaded state
	## cleanly across MarsClock, HydroLabManager/HydroSim, SiteBuilder, and WalkPlayer.
	var mig := migrate_save_data(data, file_path)
	if not bool(mig.get("ok", false)):
		return {
			"ok": false,
			"migrated": false,
			"backup_path": String(mig.get("backup_path", "")),
			"compat": mig.get("compat", {}),
			"error": String(mig.get("error", "Failed to validate save file")),
		}

	var resolved: Dictionary = mig["data"]
	var world_v: Variant = resolved.get("world", {})
	var world: Dictionary = world_v if world_v is Dictionary else {}
	var hydro_v: Variant = resolved.get("hydro", {})
	var hydro_data: Dictionary = hydro_v if hydro_v is Dictionary else {}

	var mc := _find_mars_clock(scene_root)
	var hydro_mgr := _find_hydro_mgr(scene_root)
	var sim := _find_hydro_sim(scene_root)
	var walk_player := _find_walk_player(scene_root)

	# 1. Suppress HydroLabManager clock delta signal while restoring MarsClock so
	#    jumping across Sols does not erroneously step the old HydroSim forward.
	var had_suppress := false
	if hydro_mgr != null and "_suppress_clock_signal" in hydro_mgr:
		had_suppress = bool(hydro_mgr.get("_suppress_clock_signal"))
		hydro_mgr.set("_suppress_clock_signal", true)

	# 2. Restore MarsClock first so lighting, sky, and sol metadata match the save.
	var clock_v: Variant = world.get("mars_clock", {})
	if mc != null and clock_v is Dictionary and not (clock_v as Dictionary).is_empty():
		var clock_dict := clock_v as Dictionary
		if mc.has_method("deserialize_state"):
			mc.call("deserialize_state", clock_dict)
		else:
			_fallback_deserialize_clock(mc, clock_dict)

	# 3. Restore HydroSim + rebuild all 3D hydro hardware visuals.
	if not hydro_data.is_empty():
		if hydro_mgr != null and hydro_mgr.has_method("apply_loaded_hydro_state"):
			hydro_mgr.call("apply_loaded_hydro_state", hydro_data)
		elif sim != null and sim.has_method("deserialize_state"):
			sim.call("deserialize_state", hydro_data)
			if hydro_mgr != null:
				if hydro_mgr.has_method("rebuild_all_hardware_visuals"):
					hydro_mgr.call("rebuild_all_hardware_visuals")
				if mc != null and hydro_mgr.has_method("bind_mars_clock"):
					hydro_mgr.call("bind_mars_clock", mc)
				var hud_v: Variant = hydro_mgr.get("hud")
				if hud_v is Object and (hud_v as Object).has_method("refresh_status"):
					(hud_v as Object).call("refresh_status")

	# 3B. Restore MartianEconomy from top-level `"economy"` if present (100% backward compatible with old saves!)
	var econ_v: Variant = resolved.get("economy", {})
	if econ_v is Dictionary and not (econ_v as Dictionary).is_empty() and sim != null and "economy" in sim:
		var econ_obj: Variant = sim.get("economy")
		if econ_obj is Object and (econ_obj as Object).has_method("deserialize_state"):
			(econ_obj as Object).call("deserialize_state", econ_v as Dictionary)

	# Re-anchor HydroLabManager clock tracking cleanly & release suppression.
	if hydro_mgr != null:
		if mc != null and hydro_mgr.has_method("bind_mars_clock"):
			hydro_mgr.call("bind_mars_clock", mc)
		if "_suppress_clock_signal" in hydro_mgr:
			hydro_mgr.set("_suppress_clock_signal", had_suppress)

	# 4. Restore SiteBuilder interior switch / door states (if supported).
	var site_v: Variant = world.get("site", {})
	if scene_root != null and scene_root.has_method("deserialize_site_state") and site_v is Dictionary and not (site_v as Dictionary).is_empty():
		scene_root.call("deserialize_site_state", site_v)

	# 5. Restore WalkPlayer position, orientation, and crouch state.
	var player_v: Variant = world.get("player", {})
	if walk_player != null and player_v is Dictionary and not (player_v as Dictionary).is_empty():
		if walk_player.has_method("deserialize_player_state"):
			walk_player.call("deserialize_player_state", player_v)
		else:
			_fallback_deserialize_player(walk_player, player_v)

	return {
		"ok": true,
		"migrated": bool(mig.get("migrated", false)),
		"backup_path": String(mig.get("backup_path", "")),
		"slot_id": String(resolved.get("slot_id", "")),
		"label": String(resolved.get("label", "")),
		"summary": resolved.get("summary", {}),
		"data": resolved,
		"compat": mig.get("compat", {}),
		"error": "",
	}


# ==============================================================================
# ATOMIC DISK I/O (SAVE, LOAD, AUTOSAVE, LIST, DELETE)
# ==============================================================================

static func _atomic_write_text(final_path: String, text: String) -> Error:
	var abs_final := ProjectSettings.globalize_path(final_path)
	var abs_tmp := abs_final + ".tmp"
	var abs_old := abs_final + ".prev_tmp"

	var f := FileAccess.open(abs_tmp, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(text)
	f.flush()
	f.close()

	if not FileAccess.file_exists(abs_tmp):
		return ERR_CANT_CREATE

	# Crash-safe atomic replacement on Windows (handles existing destination cleanly)
	if FileAccess.file_exists(abs_old):
		DirAccess.remove_absolute(abs_old)

	var had_prev := FileAccess.file_exists(abs_final)
	if had_prev:
		var mv_old := DirAccess.rename_absolute(abs_final, abs_old)
		if mv_old != OK:
			# Fallback: overwrite directly if file lock/FS forbids two-stage rename
			var rm_err := DirAccess.remove_absolute(abs_final)
			if rm_err != OK:
				DirAccess.remove_absolute(abs_tmp)
				return rm_err
			had_prev = false

	var mv_new := DirAccess.rename_absolute(abs_tmp, abs_final)
	if mv_new != OK:
		# Restore previous save if final rename failed
		if had_prev and FileAccess.file_exists(abs_old):
			DirAccess.rename_absolute(abs_old, abs_final)
		DirAccess.remove_absolute(abs_tmp)
		return mv_new

	if had_prev and FileAccess.file_exists(abs_old):
		DirAccess.remove_absolute(abs_old)
	return OK


static func save_payload(slot_id: String, payload: Dictionary, save_dir: String = DEFAULT_SAVE_DIR) -> Dictionary:
	var dir_err := ensure_save_dir(save_dir)
	if dir_err != OK:
		return {
			"ok": false,
			"slot_id": sanitize_slot_id(slot_id),
			"path": "",
			"error": "Failed to create save directory '%s' (err %d)" % [save_dir, dir_err],
		}

	var clean_slot := sanitize_slot_id(slot_id)
	var final_path := get_save_path(clean_slot, save_dir)
	var safe_payload: Variant = _sanitize_for_json(payload)
	var json_text := JSON.stringify(safe_payload, "  ", true)
	if json_text.is_empty():
		return {
			"ok": false,
			"slot_id": clean_slot,
			"path": final_path,
			"error": "JSON serialization produced empty output",
		}

	var write_err := _atomic_write_text(final_path, json_text + "\n")
	if write_err != OK:
		return {
			"ok": false,
			"slot_id": clean_slot,
			"path": final_path,
			"error": "Atomic save write failed for '%s' (err %d)" % [final_path, write_err],
		}

	return {
		"ok": true,
		"slot_id": clean_slot,
		"path": final_path,
		"label": String(payload.get("label", clean_slot)),
		"saved_at_utc": String(payload.get("saved_at_utc", "")),
		"summary": payload.get("summary", {}),
		"error": "",
	}


static func save_game(slot_id: String, label: String, scene_root: Node, save_dir: String = DEFAULT_SAVE_DIR) -> Dictionary:
	var payload := collect_scene_state(scene_root, slot_id, label)
	return save_payload(slot_id, payload, save_dir)


static func read_save_file(file_path: String) -> Dictionary:
	## Safely read and parse a save JSON file from disk. Never crashes on corrupt input.
	var abs_path := ProjectSettings.globalize_path(file_path)
	if not FileAccess.file_exists(abs_path):
		return {
			"ok": false,
			"path": file_path,
			"data": {},
			"compat": {
				"status": CompatStatus.CORRUPT,
				"can_load": false,
				"badge": "MISSING",
				"reason": "Save file not found",
				"game_version": "unknown",
				"schema_version": -1,
			},
			"error": "Save file not found: %s" % file_path,
		}

	var f := FileAccess.open(abs_path, FileAccess.READ)
	if f == null:
		return {
			"ok": false,
			"path": file_path,
			"data": {},
			"compat": {
				"status": CompatStatus.CORRUPT,
				"can_load": false,
				"badge": "CORRUPT",
				"reason": "Unable to open save file",
				"game_version": "unknown",
				"schema_version": -1,
			},
			"error": "Unable to open save file: %s" % file_path,
		}

	var raw_text := f.get_as_text()
	f.close()

	if raw_text.strip_edges().is_empty():
		return {
			"ok": false,
			"path": file_path,
			"data": {},
			"compat": {
				"status": CompatStatus.CORRUPT,
				"can_load": false,
				"badge": "CORRUPT",
				"reason": "Corrupt Save File — empty file",
				"game_version": "unknown",
				"schema_version": -1,
			},
			"error": "Corrupt save file (empty): %s" % file_path,
		}

	var parser := JSON.new()
	var parse_err := parser.parse(raw_text)
	if parse_err != OK or not (parser.data is Dictionary):
		var err_msg := parser.get_error_message()
		var err_line := parser.get_error_line()
		return {
			"ok": false,
			"path": file_path,
			"data": {},
			"compat": {
				"status": CompatStatus.CORRUPT,
				"can_load": false,
				"badge": "CORRUPT",
				"reason": "Corrupt Save File — malformed JSON (line %d)" % err_line,
				"game_version": "unknown",
				"schema_version": -1,
			},
			"error": "Malformed JSON in %s (line %d: %s)" % [file_path, err_line, err_msg],
		}

	var data: Dictionary = parser.data as Dictionary
	var compat := check_compatibility(data)
	return {
		"ok": true,
		"path": file_path,
		"data": data,
		"compat": compat,
		"error": "",
	}


static func load_game(slot_id: String, scene_root: Node, save_dir: String = DEFAULT_SAVE_DIR) -> Dictionary:
	var file_path := get_save_path(slot_id, save_dir)
	var read_res := read_save_file(file_path)
	if not bool(read_res.get("ok", false)):
		return {
			"ok": false,
			"slot_id": sanitize_slot_id(slot_id),
			"path": file_path,
			"compat": read_res.get("compat", {}),
			"error": String(read_res.get("error", "Failed to read save file")),
		}

	var data: Dictionary = read_res["data"]
	var apply_res := apply_scene_state(scene_root, data, file_path)
	if not bool(apply_res.get("ok", false)):
		apply_res["slot_id"] = sanitize_slot_id(slot_id)
		apply_res["path"] = file_path
		return apply_res

	# Persist migrated JSON cleanly once migration succeeds (backup already written!)
	if bool(apply_res.get("migrated", false)) and apply_res.get("data") is Dictionary:
		save_payload(slot_id, apply_res["data"] as Dictionary, save_dir)

	apply_res["path"] = file_path
	return apply_res


static func autosave(scene_root: Node, save_dir: String = DEFAULT_SAVE_DIR) -> Dictionary:
	var sol := 1
	var mc := _find_mars_clock(scene_root)
	if mc != null:
		sol = maxi(1, int(mc.get("sol")))
	else:
		var sim := _find_hydro_sim(scene_root)
		if sim != null and sim.has_method("get_current_sol"):
			sol = maxi(1, int(sim.call("get_current_sol")))
	return save_game(AUTOSAVE_SLOT_ID, "Auto-Save (Sol %d)" % sol, scene_root, save_dir)


static func list_saves(save_dir: String = DEFAULT_SAVE_DIR) -> Array[Dictionary]:
	## Scan `save_dir` for all `.json` save files (excluding `.bak.json` backups and `.tmp`),
	## returning metadata + compatibility status sorted newest-first.
	var results: Array[Dictionary] = []
	var abs_dir := ProjectSettings.globalize_path(save_dir)
	if not DirAccess.dir_exists_absolute(abs_dir):
		return results

	var dir := DirAccess.open(abs_dir)
	if dir == null:
		return results

	dir.list_dir_begin()
	var fname := dir.get_next()
	while not fname.is_empty():
		if not dir.current_is_dir():
			var lower := fname.to_lower()
			if lower.ends_with(".json") and not lower.ends_with(".bak.json"):
				var file_path := save_dir + ("/" if not save_dir.ends_with("/") and not save_dir.ends_with("://") else "") + fname
				var abs_file := ProjectSettings.globalize_path(file_path)
				var mod_unix := int(FileAccess.get_modified_time(abs_file))
				var fallback_slot := fname.substr(0, fname.length() - 5)
				var read_res := read_save_file(file_path)
				var compat: Dictionary = read_res.get("compat", {})
				if bool(read_res.get("ok", false)):
					var d: Dictionary = read_res["data"]
					var slot := String(d.get("slot_id", fallback_slot)).strip_edges()
					if slot.is_empty():
						slot = fallback_slot
					var sum_v: Variant = d.get("summary", {})
					var sum_d: Dictionary = sum_v if sum_v is Dictionary else {}
					results.append({
						"slot_id": slot,
						"file_slot_id": fallback_slot,
						"file_name": fname,
						"path": file_path,
						"label": String(d.get("label", slot)),
						"saved_at_utc": String(d.get("saved_at_utc", "")),
						"modified_unix": mod_unix,
						"game_version": String(d.get("game_version", "unknown")),
						"save_schema_version": _parse_schema_int(d.get("save_schema_version", -1)),
						"scene_mode": String(d.get("scene_mode", "mars")),
						"summary": sum_d,
						"compat": compat,
						"can_load": bool(compat.get("can_load", false)),
						"is_autosave": slot == AUTOSAVE_SLOT_ID,
					})
				else:
					results.append({
						"slot_id": fallback_slot,
						"file_slot_id": fallback_slot,
						"file_name": fname,
						"path": file_path,
						"label": fallback_slot + " (Corrupt)",
						"saved_at_utc": "",
						"modified_unix": mod_unix,
						"game_version": "unknown",
						"save_schema_version": -1,
						"scene_mode": "unknown",
						"summary": {},
						"compat": compat,
						"can_load": false,
						"is_autosave": fallback_slot == AUTOSAVE_SLOT_ID,
					})
		fname = dir.get_next()
	dir.list_dir_end()

	results.sort_custom(_compare_save_entries_newest_first)
	return results


static func _compare_save_entries_newest_first(a: Dictionary, b: Dictionary) -> bool:
	var ta := String(a.get("saved_at_utc", ""))
	var tb := String(b.get("saved_at_utc", ""))
	if ta != tb:
		if ta.is_empty():
			return false
		if tb.is_empty():
			return true
		return ta > tb
	var ma := int(a.get("modified_unix", 0))
	var mb := int(b.get("modified_unix", 0))
	if ma != mb:
		return ma > mb
	return String(a.get("slot_id", "")) < String(b.get("slot_id", ""))


static func get_latest_compatible_save(save_dir: String = DEFAULT_SAVE_DIR) -> Dictionary:
	var all_saves := list_saves(save_dir)
	for entry: Dictionary in all_saves:
		if bool(entry.get("can_load", false)):
			return entry
	return {}


static func get_starship_arrival_spawn() -> Dictionary:
	## Exact world spawn pose at the foot of SpaceX Starship (Ship 4)'s external crew lift
	## on the ICON Project Olympus sintered basalt touchdown pad (180.0, 0.54, 300.0),
	## facing out across the pad toward the Arcadia Planitia outpost.
	var dir_outpost: Vector2 = (-STARSHIP_PAD_XZ).normalized()
	var ship_yaw: float = atan2(dir_outpost.x, dir_outpost.y)
	var ship_basis: Basis = Basis(Vector3.UP, ship_yaw)
	var pad_origin: Vector3 = Vector3(STARSHIP_PAD_XZ.x, STARSHIP_PAD_TOP_Y, STARSHIP_PAD_XZ.y)
	var world_pos: Vector3 = pad_origin + ship_basis * STARSHIP_LIFT_EXIT_LOCAL
	# WalkCamera looks along -Basis(UP, _yaw).z = (-sin(yaw), 0, -cos(yaw)); orient toward outpost (0, 0).
	var look_dir: Vector2 = Vector2(-world_pos.x, -world_pos.z).normalized()
	var look_yaw: float = atan2(-look_dir.x, -look_dir.y)
	return {
		"pos": [world_pos.x, world_pos.y, world_pos.z],
		"pos_vec3": world_pos,
		"yaw": look_yaw,
		"pitch": 0.02,
		"crouching": false,
	}


static func save_exists(slot_id: String, save_dir: String = DEFAULT_SAVE_DIR) -> bool:
	var file_path := get_save_path(slot_id, save_dir)
	var abs_path := ProjectSettings.globalize_path(file_path)
	return FileAccess.file_exists(abs_path)


static func delete_save(slot_id: String, save_dir: String = DEFAULT_SAVE_DIR) -> bool:
	var file_path := get_save_path(slot_id, save_dir)
	var abs_path := ProjectSettings.globalize_path(file_path)
	if not FileAccess.file_exists(abs_path):
		return false
	return DirAccess.remove_absolute(abs_path) == OK
