class_name EarthTutorialController
extends CanvasLayer
## Orchestrates the 5-station hands-on Earth TIST CEA Pre-Deployment Tutorial
## with Dr. Harlan Reeves, reusing 100% of the live HydroSim, HydroLabManager,
## HydroHud, and WalkCamera stack, with zero-friction early Skip to Mars (Sol 1).

const EarthLabBuilderScript := preload("res://scripts/earth/earth_lab_builder.gd")
const SaveManagerScript := preload("res://scripts/core/save_manager.gd")

signal step_changed(new_step: int)
signal deploy_requested()

const MARS_MAIN_SCENE := "res://scenes/main.tscn"

var current_step: int = 0 # 0=Welcome, 1=Lifecycle, 2=Mixing, 3=SciMethod, 4=Fruiting/Auto, 5=Briefing
var station_ids: Dictionary = {}

# Live step completion flags
var step1_done: bool = false
var step2_mix_done: bool = false
var step2_transplant_done: bool = false
var step3_rack_fixed: bool = false
var step3_potato_fixed: bool = false
var step4_tomato_picked: bool = false
var step4_autoclave_used: bool = false
var step4_doser_inspected: bool = false

# Scene references
var lab_builder: Node3D = null
var walk_player: CharacterBody3D = null
var hydro_mgr: Node3D = null
var sim: Object = null

# Baseline counters captured right after seeding
var _initial_harvest_count: int = 0
var _initial_harvest_g: float = 0.0
var _initial_lifecycle_mature: int = 0
var _initial_calibrations: int = 0
var _initial_tomato_g: float = 0.0
var _initial_autoclave_cycles: int = 0

var _initialized: bool = false
var _eval_accum: float = 0.0
var _vis_sync_accum: float = 0.0
var _toast_timer: float = 0.0

# UI state
var _active_modal: String = "" # "" | "welcome" | "harlan" | "briefing" | "pause"
var _objective_panel: PanelContainer = null
var _obj_step_badge: Label = null
var _obj_title_lbl: Label = null
var _obj_cue_lbl: Label = null
var _obj_checks_box: VBoxContainer = null
var _obj_action_btn: Button = null

var _corner_pill: PanelContainer = null
var _toast_panel: PanelContainer = null
var _toast_lbl: Label = null

var _modal_backdrop: ColorRect = null
var _modal_card: PanelContainer = null
var _modal_eyebrow: Label = null
var _modal_title: Label = null
var _modal_body: RichTextLabel = null
var _modal_btn_row: HBoxContainer = null


func _ready() -> void:
	name = "EarthTutorialController"
	layer = 20
	_build_ui()
	call_deferred("_initialize_earth_lab")


func _initialize_earth_lab() -> void:
	if _initialized:
		return
	var root := get_parent()
	if root == null:
		return

	lab_builder = root.get_node_or_null("EarthLabBuilder") as Node3D
	walk_player = root.get_node_or_null("WalkPlayer") as CharacterBody3D
	hydro_mgr = root.get_node_or_null("HydroLabManager") as Node3D

	if lab_builder != null:
		if lab_builder.has_signal("instructor_interacted") and not lab_builder.is_connected("instructor_interacted", _on_instructor_interacted):
			lab_builder.connect("instructor_interacted", _on_instructor_interacted)
		if lab_builder.has_signal("briefing_desk_interacted") and not lab_builder.is_connected("briefing_desk_interacted", _on_briefing_desk_interacted):
			lab_builder.connect("briefing_desk_interacted", _on_briefing_desk_interacted)

	if hydro_mgr != null:
		if "earth_tutorial_mode" in hydro_mgr:
			hydro_mgr.set("earth_tutorial_mode", true)
		sim = hydro_mgr.get("sim")
		_reposition_fixed_stations_for_earth()
		_seed_earth_stations()
		var hud_obj: Variant = hydro_mgr.get("hud")
		if hud_obj is Object:
			var hud_o := hud_obj as Object
			if hud_o.has_signal("station_viewed") and not hud_o.is_connected("station_viewed", _on_hud_station_viewed):
				hud_o.connect("station_viewed", _on_hud_station_viewed)
			if hud_o.has_method("refresh_status"):
				hud_o.call("refresh_status")

	_position_player_at_earth_spawn()
	_initialized = true
	_refresh_objective_card()
	open_welcome_modal()


func _reposition_fixed_stations_for_earth() -> void:
	if hydro_mgr == null:
		return
	# Relocate HydroLabManager's Mars fixed stations cleanly onto the Earth greenhouse floor (y = 0.0)
	var sink := hydro_mgr.get_node_or_null("LabUtilitySink") as Node3D
	if sink != null:
		sink.position = EarthLabBuilderScript.UTILITY_SINK_POS
		sink.rotation_degrees = Vector3(0.0, 90.0, 0.0)

	var bench := hydro_mgr.get_node_or_null("AgronomistPrepBench") as Node3D
	if bench != null:
		bench.position = EarthLabBuilderScript.PREP_BENCH_POS
		bench.rotation_degrees = Vector3(0.0, 90.0, 0.0)
		var ion_node := hydro_mgr.get_node_or_null("IonPhotometerStation") as Node3D
		if ion_node != null:
			ion_node.position = bench.transform * Vector3(-0.20, 0.898, 0.165)
			ion_node.rotation_degrees = Vector3(0.0, 90.0, 0.0)

	var autoclave := hydro_mgr.get_node_or_null("LabSteamAutoclave") as Node3D
	if autoclave != null:
		autoclave.position = EarthLabBuilderScript.AUTOCLAVE_POS
		autoclave.rotation_degrees = Vector3(0.0, 180.0, 0.0)


func _seed_earth_stations() -> void:
	if sim == null or hydro_mgr == null:
		return
	var positions := EarthLabBuilderScript.get_station_positions()
	if sim.has_method("seed_earth_tutorial_showcase"):
		var res: Variant = sim.call("seed_earth_tutorial_showcase", positions)
		if res is Dictionary:
			station_ids = (res as Dictionary).duplicate(true)

	# Mount an armed 4-Head Peristaltic Controller on Station 4's Tomato DWC too
	# so Station 4 visually showcases Fruiting + Automation right beside the Steam Autoclave!
	var tom_res_id := String(station_ids.get("tomato_res_id", ""))
	if tom_res_id != "" and sim.has_method("install_peristaltic"):
		sim.call("install_peristaltic", tom_res_id, true)
		if sim.has_method("set_peristaltic_enabled"):
			sim.call("set_peristaltic_enabled", tom_res_id, true)

	if hydro_mgr.has_method("rebuild_all_hardware_visuals"):
		hydro_mgr.call("rebuild_all_hardware_visuals")
	if hydro_mgr.has_method("_sync_all_visuals"):
		hydro_mgr.call("_sync_all_visuals", 0.0)
	if hydro_mgr.has_method("_sync_pc_screen"):
		hydro_mgr.call("_sync_pc_screen", true)

	_capture_initial_baselines()


func _capture_initial_baselines() -> void:
	if sim == null:
		return
	_initial_harvest_count = int(sim.get("total_harvest_count"))
	_initial_harvest_g = float(sim.get("total_harvest_fresh_g"))
	_initial_calibrations = int(sim.get("handheld_calibrations_done"))
	var hbc: Variant = sim.get("harvest_by_crop")
	_initial_tomato_g = float((hbc as Dictionary).get("tomato", 0.0)) if hbc is Dictionary else 0.0
	var ac: Variant = sim.get("autoclave")
	_initial_autoclave_cycles = int((ac as Dictionary).get("cycles_completed", 0)) if ac is Dictionary else 0
	_initial_lifecycle_mature = _count_mature_on_rack(String(station_ids.get("lifecycle_rack_id", "")))


func _position_player_at_earth_spawn() -> void:
	if walk_player == null:
		return
	walk_player.global_position = EarthLabBuilderScript.PLAYER_SPAWN_POS
	walk_player.velocity = Vector3.ZERO
	walk_player.set("_yaw", 0.0)
	walk_player.set("_pitch", -0.05)
	walk_player.set("_cached_gravity", 9.81)
	if "jump_velocity" in walk_player:
		walk_player.set("jump_velocity", 4.4)
	var pivot := walk_player.get_node_or_null("Pivot") as Node3D
	if pivot != null:
		pivot.rotation = Vector3(-0.05, 0.0, 0.0)
		pivot.reset_physics_interpolation()
	walk_player.reset_physics_interpolation()


# ==============================================================================
# RUNTIME LOOP, PROGRESS DETECTION & INPUT
# ==============================================================================

func _process(delta: float) -> void:
	if _toast_timer > 0.0 and _toast_panel != null:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			_toast_panel.visible = false
		elif _toast_timer < 0.6:
			_toast_panel.modulate.a = clampf(_toast_timer / 0.6, 0.0, 1.0)

	if not _initialized:
		return

	_eval_accum += delta
	if _eval_accum >= 0.25:
		_eval_accum = 0.0
		evaluate_progress()

	# Keep all greenhouse visuals live even when standing on the far West end (>16m from Mars LAB_CENTER)
	if hydro_mgr != null and not _is_hydro_earth_mode():
		_vis_sync_accum += delta
		if _vis_sync_accum >= 0.16:
			var dt := _vis_sync_accum
			_vis_sync_accum = 0.0
			if hydro_mgr.has_method("_sync_all_visuals"):
				hydro_mgr.call("_sync_all_visuals", dt)


func _input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var kev := event as InputEventKey
	if not kev.pressed or kev.echo:
		return

	# F8 quick Skip to Mars shortcut (always responsive unless typing in an input)
	if kev.keycode == KEY_F8:
		if _active_modal == "pause" or current_step == 0 or current_step == 5:
			deploy_to_mars()
		else:
			open_pause_menu()
		get_viewport().set_input_as_handled()
		return

	if kev.keycode == KEY_ESCAPE:
		if _active_modal == "pause":
			close_modal()
			get_viewport().set_input_as_handled()
			return
		if _active_modal == "welcome":
			start_training()
			get_viewport().set_input_as_handled()
			return
		if _active_modal != "":
			close_modal()
			get_viewport().set_input_as_handled()
			return

		# If HydroHud modal, Build Mode, or WalkPlayer Settings is open, let them handle Esc cleanly!
		if _is_external_ui_open():
			return

		open_pause_menu()
		get_viewport().set_input_as_handled()


func _is_hydro_earth_mode() -> bool:
	if hydro_mgr == null or not ("earth_tutorial_mode" in hydro_mgr):
		return false
	var v: Variant = hydro_mgr.get("earth_tutorial_mode")
	return v is bool and (v as bool)


func _is_external_ui_open() -> bool:
	if hydro_mgr != null:
		if hydro_mgr.has_method("is_modal_open") and bool(hydro_mgr.call("is_modal_open")):
			return true
		if "build_mode" in hydro_mgr:
			var bm: Variant = hydro_mgr.get("build_mode")
			if bm is bool and (bm as bool):
				return true
	if walk_player != null and "_settings_open" in walk_player:
		var so: Variant = walk_player.get("_settings_open")
		if so is bool and (so as bool):
			return true
	return false


func evaluate_progress() -> void:
	## Inspect live HydroSim state to auto-advance tutorial steps when objectives are completed.
	if sim == null:
		return
	var changed := false

	# Step 1: Harvest mature Day-28 butterhead lettuce from Station 1 Lifecycle Rack
	var life_rack_id := String(station_ids.get("lifecycle_rack_id", ""))
	if not step1_done:
		var harvested_now := int(sim.get("total_harvest_count")) > _initial_harvest_count
		var mature_dropped := _count_mature_on_rack(life_rack_id) < _initial_lifecycle_mature and float(sim.get("total_harvest_fresh_g")) > _initial_harvest_g + 0.1
		if harvested_now or mature_dropped:
			step1_done = true
			changed = true
			if current_step <= 1:
				_advance_to_step(2, "Step 1 Complete! Crisp butterhead harvested — head to Station 2 for Mixing & Transplanting.")

	# Step 2: Fill & dose Station 2 Mixing Bench sump OR transplant ready seedlings from Starter Tray
	var mix_rack_id := String(station_ids.get("mix_rack_id", ""))
	var mix_res_id := String(station_ids.get("mix_res_id", ""))
	var reservoirs_dict: Variant = sim.get("reservoirs")
	if reservoirs_dict is Dictionary and (reservoirs_dict as Dictionary).has(mix_res_id):
		var mr: Dictionary = (reservoirs_dict as Dictionary)[mix_res_id]
		var dosed_any := float(mr.get("ec_ds_m", 0.0)) >= 0.45
		var jugs_d: Variant = sim.get("jugs")
		if not dosed_any and jugs_d is Dictionary:
			var jd := jugs_d as Dictionary
			if jd.has("part_a") and float((jd["part_a"] as Dictionary).get("dosed_ml", 0.0)) > 0.5:
				dosed_any = true
			elif jd.has("part_b") and float((jd["part_b"] as Dictionary).get("dosed_ml", 0.0)) > 0.5:
				dosed_any = true
		if float(mr.get("water_l", 0.0)) >= 4.0 and dosed_any:
			if not step2_mix_done:
				step2_mix_done = true
				changed = true

	if _count_living_on_rack(mix_rack_id) >= 1:
		if not step2_transplant_done:
			step2_transplant_done = true
			changed = true

	if (step2_mix_done or step2_transplant_done) and current_step == 2:
		_advance_to_step(3, "Step 2 Complete! Nice bench work — head to Station 3 for the Scientific Method exam.")

	# Step 3: Calibrate drifted probe & fix diag_rack pH < 6.5 OR drain diag_potato_dwc below 14.0 L
	var diag_res_id := String(station_ids.get("diag_res_id", ""))
	var diag_pot_res_id := String(station_ids.get("diag_potato_res_id", ""))
	if reservoirs_dict is Dictionary:
		var rd := reservoirs_dict as Dictionary
		if rd.has(diag_res_id):
			var dr: Dictionary = rd[diag_res_id]
			if int(sim.get("handheld_calibrations_done")) > _initial_calibrations and float(dr.get("ph", 7.5)) < 6.5:
				if not step3_rack_fixed:
					step3_rack_fixed = true
					changed = true
		if rd.has(diag_pot_res_id):
			var pr: Dictionary = rd[diag_pot_res_id]
			if float(pr.get("water_l", 18.0)) < 14.0:
				if not step3_potato_fixed:
					step3_potato_fixed = true
					changed = true

	if (step3_rack_fixed or step3_potato_fixed) and current_step == 3:
		var msg := "Step 3 Complete! Real measurements beat guesswork — head to Station 4 (Fruiting & Automation)."
		if step3_rack_fixed and step3_potato_fixed:
			msg = "Step 3 Complete (BONUS: Both rigs fixed)! Head to Station 4 (Fruiting & Automation)."
		_advance_to_step(4, msg)

	# Step 4: Pick Flush 1 of Red Robin Tomato DWC OR run 121 C Steam Autoclave OR inspect 4-Head Doser
	var hbc_v: Variant = sim.get("harvest_by_crop")
	if hbc_v is Dictionary and float((hbc_v as Dictionary).get("tomato", 0.0)) > _initial_tomato_g + 0.1:
		if not step4_tomato_picked:
			step4_tomato_picked = true
			changed = true
	else:
		var tom_dwc_id := String(station_ids.get("tomato_dwc_id", ""))
		if _dwc_has_harvest_count(tom_dwc_id, 1):
			if not step4_tomato_picked:
				step4_tomato_picked = true
				changed = true

	var ac_v: Variant = sim.get("autoclave")
	if ac_v is Dictionary:
		var ac := ac_v as Dictionary
		if String(ac.get("state", "idle")) != "idle" or int(ac.get("cycles_completed", 0)) > _initial_autoclave_cycles:
			if not step4_autoclave_used:
				step4_autoclave_used = true
				changed = true

	if (step4_tomato_picked or step4_autoclave_used or step4_doser_inspected) and current_step == 4:
		_advance_to_step(5, "Step 4 Complete! Meet Dr. Harlan Reeves at Station 5 for your Arcadia Planitia Mission Briefing.")

	if changed:
		_refresh_objective_card()


func _advance_to_step(next_step: int, toast_msg: String) -> void:
	if next_step == current_step:
		return
	current_step = next_step
	_refresh_objective_card()
	if toast_msg != "":
		show_toast(toast_msg)
	step_changed.emit(current_step)


func _on_hud_station_viewed(kind: String, target_id: String, _aux_idx: int, _sop_idx: int) -> void:
	if current_step < 4 or sim == null:
		return
	var tom_res_id := String(station_ids.get("tomato_res_id", ""))
	var tom_dwc_id := String(station_ids.get("tomato_dwc_id", ""))
	var life_res_id := String(station_ids.get("lifecycle_res_id", ""))
	if (kind == "reservoir" and (target_id == tom_res_id or target_id == life_res_id)) or (kind == "dwc_unit" and target_id == tom_dwc_id):
		if not step4_doser_inspected:
			step4_doser_inspected = true
			evaluate_progress()
			_refresh_objective_card()


func _on_instructor_interacted() -> void:
	if current_step == 0:
		open_welcome_modal()
	elif current_step >= 5:
		open_briefing_modal()
	else:
		open_harlan_dialogue_modal()


func _on_briefing_desk_interacted() -> void:
	open_briefing_modal()


# ==============================================================================
# PUBLIC ACTIONS & SCENE TRANSITIONS
# ==============================================================================

func start_training() -> void:
	if current_step == 0:
		current_step = 1
		step_changed.emit(current_step)
	close_modal()
	_refresh_objective_card()
	show_toast("Station 1 awaits on your left — click the 2-Tier Lifecycle Rack to harvest ripe butterhead!")


func deploy_to_mars() -> void:
	## Hand off cleanly to Mars Arrival (Sol 1) in res://scenes/main.tscn.
	SaveManagerScript.skip_menu_on_next_boot = true
	SaveManagerScript.show_mars_arrival_card = true
	close_modal()
	deploy_requested.emit()
	var tree := get_tree()
	if tree != null:
		tree.change_scene_to_file(MARS_MAIN_SCENE)


func return_to_main_menu() -> void:
	SaveManagerScript.skip_menu_on_next_boot = false
	SaveManagerScript.show_mars_arrival_card = false
	close_modal()
	var tree := get_tree()
	if tree != null:
		tree.change_scene_to_file(MARS_MAIN_SCENE)


func _get_save_manager() -> Node:
	var tree := get_tree()
	if tree == null or tree.root == null:
		return null
	return tree.root.get_node_or_null("SaveManager")


func show_toast(msg: String) -> void:
	if _toast_panel == null or _toast_lbl == null:
		return
	_toast_lbl.text = msg
	_toast_panel.visible = true
	_toast_panel.modulate.a = 1.0
	_toast_timer = 4.6


# ==============================================================================
# SIM INSPECTION HELPERS
# ==============================================================================

func _count_mature_on_rack(rack_id: String) -> int:
	if sim == null or rack_id == "":
		return 0
	var chs: Variant = sim.get("channels")
	var plts: Variant = sim.get("plants")
	if not (chs is Dictionary and plts is Dictionary):
		return 0
	var count := 0
	for cid: String in (chs as Dictionary):
		var ch: Dictionary = (chs as Dictionary)[cid]
		if String(ch.get("rack_id", "")) != rack_id:
			continue
		for pid_v in ch.get("site_plants", []):
			var pid := String(pid_v)
			if pid != "" and (plts as Dictionary).has(pid):
				var p: Dictionary = (plts as Dictionary)[pid]
				if bool(p.get("alive", false)) and String(p.get("stage", "")) == "harvestable":
					count += 1
	return count


func _count_living_on_rack(rack_id: String) -> int:
	if sim == null or rack_id == "":
		return 0
	var chs: Variant = sim.get("channels")
	var plts: Variant = sim.get("plants")
	if not (chs is Dictionary and plts is Dictionary):
		return 0
	var count := 0
	for cid: String in (chs as Dictionary):
		var ch: Dictionary = (chs as Dictionary)[cid]
		if String(ch.get("rack_id", "")) != rack_id:
			continue
		for pid_v in ch.get("site_plants", []):
			var pid := String(pid_v)
			if pid != "" and (plts as Dictionary).has(pid):
				var p: Dictionary = (plts as Dictionary)[pid]
				if bool(p.get("alive", false)):
					count += 1
	return count


func _dwc_has_harvest_count(dwc_id: String, min_flushes: int) -> bool:
	if sim == null or dwc_id == "":
		return false
	var dwcs: Variant = sim.get("dwc_units")
	var chs: Variant = sim.get("channels")
	var plts: Variant = sim.get("plants")
	if not (dwcs is Dictionary and chs is Dictionary and plts is Dictionary):
		return false
	if not (dwcs as Dictionary).has(dwc_id):
		return false
	var ch_id := String((dwcs as Dictionary)[dwc_id].get("channel_id", ""))
	if not (chs as Dictionary).has(ch_id):
		return false
	for pid_v in (chs as Dictionary)[ch_id].get("site_plants", []):
		var pid := String(pid_v)
		if pid != "" and (plts as Dictionary).has(pid):
			if int((plts as Dictionary)[pid].get("harvest_count", 0)) >= min_flushes:
				return true
	return false


# ==============================================================================
# MODAL MANAGEMENT (WELCOME, HARLAN DIALOGUE, BRIEFING, PAUSE)
# ==============================================================================

func _set_modal_lock(locked: bool) -> void:
	if _modal_backdrop != null:
		_modal_backdrop.visible = locked
	if walk_player != null and is_instance_valid(walk_player):
		if locked:
			walk_player.set("_captured", false)
			walk_player.set_physics_process(false)
			if DisplayServer.get_name() != "headless":
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		else:
			walk_player.set_physics_process(true)
			if not _is_external_ui_open():
				walk_player.set("_captured", true)
				if DisplayServer.get_name() != "headless":
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func close_modal() -> void:
	_active_modal = ""
	_set_modal_lock(false)


func _clear_modal_buttons() -> void:
	if _modal_btn_row == null:
		return
	for c in _modal_btn_row.get_children():
		c.queue_free()


func _add_modal_button(text: String, cb: Callable, primary: bool = false, accent_amber: bool = false) -> Button:
	var b := Button.new()
	b.text = text
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.custom_minimum_size = Vector2(0, 42)
	b.add_theme_font_size_override("font_size", 15)
	var sb := StyleBoxFlat.new()
	sb.set_corner_radius_all(7)
	sb.set_border_width_all(1)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	if accent_amber:
		sb.bg_color = Color(0.58, 0.28, 0.12, 0.96)
		sb.border_color = Color(0.96, 0.68, 0.36, 0.98)
		b.add_theme_color_override("font_color", Color(1.0, 0.97, 0.92))
	elif primary:
		sb.bg_color = Color(0.12, 0.44, 0.38, 0.96)
		sb.border_color = Color(0.40, 0.88, 0.76, 0.95)
		b.add_theme_color_override("font_color", Color(0.96, 1.0, 0.98))
	else:
		sb.bg_color = Color(0.16, 0.20, 0.26, 0.94)
		sb.border_color = Color(0.38, 0.45, 0.54, 0.80)
		b.add_theme_color_override("font_color", Color(0.90, 0.93, 0.97))
	b.add_theme_stylebox_override("normal", sb)
	var hsb := sb.duplicate() as StyleBoxFlat
	hsb.bg_color = sb.bg_color.lightened(0.14)
	b.add_theme_stylebox_override("hover", hsb)
	b.pressed.connect(cb)
	_modal_btn_row.add_child(b)
	return b


func open_welcome_modal() -> void:
	_active_modal = "welcome"
	_modal_eyebrow.text = "TIST CEA TRAINING BAY · SPRING 2037 · EARTH PROLOGUE"
	_modal_title.text = "Dr. Harlan Reeves — Welcome to the Big Damn Lab"
	_modal_body.text = (
		"\"Morning! Take a good deep breath of free Texas air and enjoy the daylight — "
		+ "in a few weeks [b]Ship 4[/b] puts you down in [b]Arcadia Planitia[/b], where every watt, every liter of water, "
		+ "and every basalt plug carries a real Martian price tag.\"\n\n"
		+ "\"I've got five live training bays running right here on real TIST hardware so you can get your hands wet "
		+ "before launch: crop lifecycles, clean A/B mixing, scientific-method troubleshooting on two sick rigs, "
		+ "multi-flush tomatoes with peristaltic automation, and your off-the-record Arcadia briefing.\"\n\n"
		+ "[color=#9ec4d8]Already know your hydroponics or playtesting? You can skip straight to Ship 4 arrival on Mars (Sol 1) right now or anytime via [b]F8[/b] / [b]Esc[/b].[/color]"
	)
	_clear_modal_buttons()
	_add_modal_button("Begin Hands-On Training (~5–10 min)", start_training, true, false)
	_add_modal_button("Skip Tutorial → Board Ship 4 (Mars Sol 1)", deploy_to_mars, false, true)
	_set_modal_lock(true)


func open_harlan_dialogue_modal() -> void:
	_active_modal = "harlan"
	_modal_eyebrow.text = "DR. HARLAN REEVES · TIST SENIOR CEA INSTRUCTOR"
	match current_step:
		1:
			_modal_title.text = "Step 1 · Lifecycle & First Harvest (Station 1)"
			_modal_body.text = (
				"\"Walk over to [b]Station 1[/b] on the left. That 2-tier NFT rack shows Waldmann's Green butterhead "
				+ "at Day 3, Day 14, and [b]14 plump Day-28 heads[/b] on the top shelf.\"\n\n"
				+ "\"Click the rack and run [b]Harvest All Mature[/b]. Always pay attention to leaf posture and stage — "
				+ "good growers read their canopy before they ever touch a meter.\""
			)
		2:
			_modal_title.text = "Step 2 · Clean Mixing & Transplanting (Station 2)"
			_modal_body.text = (
				"\"[b]Station 2[/b] is your blank bench and a floor-standing germination tray full of rooted lettuce plugs "
				+ "(check the mint sticky note).\"\n\n"
				+ "\"Fill the sump cleanly, turn the pump ON, dose [b]Part A[/b], let it circulate, then add [b]Part B[/b] — "
				+ "never dump concentrated A and B into stagnant water unless you love scrubbing milky gypsum fallout out of pumps! "
				+ "Then transplant those rooted plugs into the open channels.\""
			)
		3:
			_modal_title.text = "Step 3 · The Scientific Method (Station 3 — Exam Bay)"
			_modal_body.text = (
				"\"Now for the lesson that'll actually save your skin on Mars. [b]Station 3[/b] has two sick rigs:\n"
				+ "  • A yellowing lettuce shelf whose probe cheerfully claims [b]pH 6.4[/b] (classic immobile Fe-EDTA chlorosis!).\n"
				+ "  • A Norland potato Air-Gap DWC bucket that isn't happy — check its waterline against the [b]14.0 L amber rim[/b]!\"\n\n"
				+ "\"[b]Never trust an uncalibrated probe.[/b] Walk over to the West Prep Bench, check your handheld probe in the "
				+ "pH 7.00 / 4.01 calibration buffers, calibrate it, and fix at least one rig (or fix BOTH for bragging rights!).\""
			)
		4:
			_modal_title.text = "Step 4 · Fruiting Crops & Automation (Station 4)"
			_modal_body.text = (
				"\"Head over to [b]Station 4[/b] in the South-East bay. You've got a ripe [b]Red Robin Dwarf Tomato[/b] in "
				+ "aerated 20 L DWC with an armed [b]4-Head Peristaltic Doser[/b], plus our [b]121 °C Steam Autoclave[/b] right beside it.\"\n\n"
				+ "\"Pick Flush 1 of those cherry tomatoes — notice the bush stays alive for Flush 2–4! — or load used rockwool plugs "
				+ "into the autoclave. On Mars, sterilizing plugs at $37 beats buying landed Earth rockwool at $228 every single time.\""
			)
		_:
			open_briefing_modal()
			return

	_clear_modal_buttons()
	_add_modal_button("Got It — Back to Training", close_modal, true, false)
	_add_modal_button("Open Arcadia Briefing (Station 5)", open_briefing_modal, false, false)
	_add_modal_button("Skip → Board Ship 4 (Mars Sol 1)", deploy_to_mars, false, true)
	_set_modal_lock(true)


func open_briefing_modal() -> void:
	_active_modal = "briefing"
	_modal_eyebrow.text = "STATION 5 · SHIP 4 PRE-DEPLOYMENT MISSION BRIEFING"
	_modal_title.text = "Arcadia Planitia (39.8° N, 202.1° E) — What You're Flying Into"
	_modal_body.text = (
		"[b]1. THE SITE — ARCADIA PLANITIA (-4.0 km MOLA · LATE NORTHERN WINTER)[/b]\n"
		+ "Outside temperature averages [b]-60 °C[/b], sitting atop shallow buried glacial ice sheets. "
		+ "Ship 4 launches [b]2037-06-25[/b] and touches down on the sintered-regolith pad on [b]2037-12-17 (Sol 1)[/b].\n\n"
		+ "[b]2. THE OUTPOST & CREW (12 PEOPLE ACROSS H1 / H2 / H3)[/b]\n"
		+ "Wave 1's four builders — [b]Nadya, Cal, Mateo, and Dr. Samira[/b] in Hab 1 — spent 26 dusty months printing H1–H3, "
		+ "berming three 40 kWe fission reactors, and drilling the glacial ice rodwell. You fly out with [b]Wave 2[/b] into "
		+ "Hab 2's 20 m² subterranean basement lab with a 2-year TIST feasibility mandate before [b]Ship 5 (2039)[/b].\n\n"
		+ "[b]3. ECONOMIC REALITY CHECK — MERIDIAN SITE SERVICES (OPEN-BOOK MATH)[/b]\n"
		+ "  • Electricity:  Earth [color=#7be3b0]$0.10 / kWh[/color]  →  Mars [color=#ffab6b][b]$145.46 / kWh[/b][/color] (amortized fission + solar)\n"
		+ "  • DI Water:     Earth [color=#7be3b0]$0.002 / L[/color]   →  Mars [color=#ffab6b][b]$212.00 / L[/b][/color] (glacial ice rodwell + power)\n"
		+ "  • Rockwool:     Earth [color=#7be3b0]$0.15 / plug[/color] →  Mars [color=#ffab6b][b]$228 / plug[/b][/color] landed vs. [color=#7be3b0][b]$37 / plug[/b][/color] autoclaved!\n\n"
		+ "[i]\"Meridian isn't out to get you — their math is dead right, and they're carrying a multi-billion-dollar mortgage on Mars. "
		+ "Keep your probes calibrated, don't waste a drop, and make Mars pencil out.\" — Dr. Harlan Reeves[/i]"
	)
	_clear_modal_buttons()
	_add_modal_button("Board Ship 4 → Deploy to Mars (Sol 1)", deploy_to_mars, false, true)
	_add_modal_button("Stay in Earth Lab (Keep Practicing)", close_modal, false, false)
	_set_modal_lock(true)


func open_pause_menu() -> void:
	_active_modal = "pause"
	_modal_eyebrow.text = "EARTH TRAINING BAY · PAUSED"
	_modal_title.text = "TIST Pre-Deployment Training Menu"
	_modal_body.text = (
		"You are currently in the [b]TIST Earth CEA Training Greenhouse (Spring 2037)[/b].\n\n"
		+ "Use [b]WASD[/b] to walk, [b]Click / F[/b] to interact with stations or Dr. Harlan Reeves, "
		+ "[b]O[/b] for mouse sensitivity & controls, or jump straight to Mars Arrival (Sol 1) anytime."
	)
	_clear_modal_buttons()
	_add_modal_button("Resume Training", close_modal, true, false)
	_add_modal_button("Options", func() -> void:
		close_modal()
		if walk_player != null and walk_player.has_method("set_settings_open"):
			walk_player.call("set_settings_open", true)
	, false, false)
	_add_modal_button("Skip to Mars Arrival (Sol 1)", deploy_to_mars, false, true)
	_add_modal_button("Return to Main Menu", return_to_main_menu, false, false)
	_set_modal_lock(true)


# ==============================================================================
# UI CONSTRUCTION & LIVE OBJECTIVE CARD REFRESH
# ==============================================================================

func _build_ui() -> void:
	# 1. Compact Top-Left Instructor Objective Card (zero center-crosshair obstruction!)
	_objective_panel = PanelContainer.new()
	_objective_panel.name = "InstructorObjectiveCard"
	_objective_panel.anchor_left = 0.0
	_objective_panel.anchor_top = 0.0
	_objective_panel.anchor_right = 0.0
	_objective_panel.anchor_bottom = 0.0
	_objective_panel.offset_left = 18
	_objective_panel.offset_top = 18
	_objective_panel.offset_right = 412
	_objective_panel.offset_bottom = 240
	var card_sb := StyleBoxFlat.new()
	card_sb.bg_color = Color(0.06, 0.09, 0.13, 0.88)
	card_sb.border_color = Color(0.28, 0.76, 0.68, 0.78)
	card_sb.set_border_width_all(1)
	card_sb.border_width_left = 4
	card_sb.set_corner_radius_all(8)
	card_sb.content_margin_left = 14
	card_sb.content_margin_right = 14
	card_sb.content_margin_top = 10
	card_sb.content_margin_bottom = 10
	_objective_panel.add_theme_stylebox_override("panel", card_sb)
	add_child(_objective_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	_objective_panel.add_child(vbox)

	_obj_step_badge = Label.new()
	_obj_step_badge.add_theme_font_size_override("font_size", 11)
	_obj_step_badge.add_theme_color_override("font_color", Color(0.48, 0.88, 0.78))
	vbox.add_child(_obj_step_badge)

	_obj_title_lbl = Label.new()
	_obj_title_lbl.add_theme_font_size_override("font_size", 15)
	_obj_title_lbl.add_theme_color_override("font_color", Color(0.96, 0.98, 1.0))
	_obj_title_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_obj_title_lbl)

	_obj_cue_lbl = Label.new()
	_obj_cue_lbl.add_theme_font_size_override("font_size", 12)
	_obj_cue_lbl.add_theme_color_override("font_color", Color(0.78, 0.85, 0.91))
	_obj_cue_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(_obj_cue_lbl)

	_obj_checks_box = VBoxContainer.new()
	_obj_checks_box.add_theme_constant_override("separation", 3)
	vbox.add_child(_obj_checks_box)

	var quick_row := HBoxContainer.new()
	quick_row.add_theme_constant_override("separation", 8)
	vbox.add_child(quick_row)

	_obj_action_btn = Button.new()
	_obj_action_btn.text = "Talk to Harlan"
	_obj_action_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_obj_action_btn.add_theme_font_size_override("font_size", 12)
	_obj_action_btn.pressed.connect(func() -> void:
		if current_step >= 5:
			open_briefing_modal()
		else:
			open_harlan_dialogue_modal()
	)
	quick_row.add_child(_obj_action_btn)

	var skip_small := Button.new()
	skip_small.text = "Skip → Mars (Sol 1)"
	skip_small.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	skip_small.add_theme_font_size_override("font_size", 12)
	skip_small.pressed.connect(deploy_to_mars)
	quick_row.add_child(skip_small)

	# 2. Persistent Top-Right Compact Skip/Menu Pill
	_corner_pill = PanelContainer.new()
	_corner_pill.name = "SkipHintPill"
	_corner_pill.anchor_left = 1.0
	_corner_pill.anchor_top = 0.0
	_corner_pill.anchor_right = 1.0
	_corner_pill.anchor_bottom = 0.0
	_corner_pill.offset_left = -315
	_corner_pill.offset_top = 18
	_corner_pill.offset_right = -18
	_corner_pill.offset_bottom = 52
	var pill_sb := StyleBoxFlat.new()
	pill_sb.bg_color = Color(0.06, 0.09, 0.13, 0.82)
	pill_sb.border_color = Color(0.90, 0.60, 0.30, 0.65)
	pill_sb.set_border_width_all(1)
	pill_sb.set_corner_radius_all(8)
	pill_sb.content_margin_left = 12
	pill_sb.content_margin_right = 12
	pill_sb.content_margin_top = 6
	pill_sb.content_margin_bottom = 6
	_corner_pill.add_theme_stylebox_override("panel", pill_sb)
	add_child(_corner_pill)

	var pill_lbl := Label.new()
	pill_lbl.text = "[F8] Skip to Mars (Sol 1)  ·  [Esc] Menu"
	pill_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pill_lbl.add_theme_font_size_override("font_size", 12)
	pill_lbl.add_theme_color_override("font_color", Color(0.95, 0.86, 0.72))
	pill_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_corner_pill.add_child(pill_lbl)

	# 3. Non-Blocking Top-Center Progress Toast
	_toast_panel = PanelContainer.new()
	_toast_panel.name = "EarthTutorialToast"
	_toast_panel.anchor_left = 0.5
	_toast_panel.anchor_top = 0.0
	_toast_panel.anchor_right = 0.5
	_toast_panel.anchor_bottom = 0.0
	_toast_panel.offset_left = -310
	_toast_panel.offset_top = 18
	_toast_panel.offset_right = 310
	_toast_panel.offset_bottom = 58
	_toast_panel.visible = false
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tsb := StyleBoxFlat.new()
	tsb.bg_color = Color(0.08, 0.24, 0.20, 0.92)
	tsb.border_color = Color(0.42, 0.92, 0.74, 0.85)
	tsb.set_border_width_all(1)
	tsb.set_corner_radius_all(8)
	tsb.content_margin_left = 16
	tsb.content_margin_right = 16
	tsb.content_margin_top = 8
	tsb.content_margin_bottom = 8
	_toast_panel.add_theme_stylebox_override("panel", tsb)
	add_child(_toast_panel)

	_toast_lbl = Label.new()
	_toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_lbl.add_theme_font_size_override("font_size", 13)
	_toast_lbl.add_theme_color_override("font_color", Color(0.95, 1.0, 0.97))
	_toast_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_panel.add_child(_toast_lbl)

	# 4. Centered Modal Card (Welcome / Harlan Dialogue / Arcadia Briefing / Pause)
	_modal_backdrop = ColorRect.new()
	_modal_backdrop.name = "EarthModalBackdrop"
	_modal_backdrop.anchor_left = 0.0
	_modal_backdrop.anchor_top = 0.0
	_modal_backdrop.anchor_right = 1.0
	_modal_backdrop.anchor_bottom = 1.0
	_modal_backdrop.color = Color(0.02, 0.04, 0.07, 0.56)
	_modal_backdrop.visible = false
	_modal_backdrop.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_modal_backdrop)

	var center := CenterContainer.new()
	center.anchor_left = 0.0
	center.anchor_top = 0.0
	center.anchor_right = 1.0
	center.anchor_bottom = 1.0
	_modal_backdrop.add_child(center)

	_modal_card = PanelContainer.new()
	_modal_card.custom_minimum_size = Vector2(720, 320)
	var msb := StyleBoxFlat.new()
	msb.bg_color = Color(0.07, 0.10, 0.14, 0.96)
	msb.border_color = Color(0.36, 0.80, 0.72, 0.86)
	msb.set_border_width_all(2)
	msb.set_corner_radius_all(12)
	msb.content_margin_left = 26
	msb.content_margin_right = 26
	msb.content_margin_top = 22
	msb.content_margin_bottom = 22
	_modal_card.add_theme_stylebox_override("panel", msb)
	center.add_child(_modal_card)

	var mvbox := VBoxContainer.new()
	mvbox.add_theme_constant_override("separation", 12)
	_modal_card.add_child(mvbox)

	_modal_eyebrow = Label.new()
	_modal_eyebrow.add_theme_font_size_override("font_size", 12)
	_modal_eyebrow.add_theme_color_override("font_color", Color(0.92, 0.68, 0.36))
	mvbox.add_child(_modal_eyebrow)

	_modal_title = Label.new()
	_modal_title.add_theme_font_size_override("font_size", 22)
	_modal_title.add_theme_color_override("font_color", Color(0.97, 0.99, 1.0))
	_modal_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	mvbox.add_child(_modal_title)

	mvbox.add_child(HSeparator.new())

	_modal_body = RichTextLabel.new()
	_modal_body.bbcode_enabled = true
	_modal_body.fit_content = true
	_modal_body.scroll_active = false
	_modal_body.custom_minimum_size = Vector2(660, 140)
	_modal_body.add_theme_font_size_override("normal_font_size", 15)
	_modal_body.add_theme_font_size_override("bold_font_size", 15)
	_modal_body.add_theme_font_size_override("italics_font_size", 14)
	_modal_body.add_theme_color_override("default_color", Color(0.88, 0.92, 0.96))
	mvbox.add_child(_modal_body)

	_modal_btn_row = HBoxContainer.new()
	_modal_btn_row.add_theme_constant_override("separation", 12)
	mvbox.add_child(_modal_btn_row)


func _refresh_objective_card() -> void:
	if _obj_step_badge == null:
		return
	for c in _obj_checks_box.get_children():
		c.queue_free()

	match current_step:
		0:
			_obj_step_badge.text = "TIST EARTH LAB · ORIENTATION"
			_obj_title_lbl.text = "Welcome to TIST CEA Training"
			_obj_cue_lbl.text = "Dr. Harlan Reeves is waiting right ahead. Start hands-on training or skip directly to Mars Sol 1."
			_add_check_line(false, "Choose Training or Skip to Mars (Sol 1)")
			_obj_action_btn.text = "Open Welcome"
		1:
			_obj_step_badge.text = "TIST EARTH LAB · STEP 1 / 5"
			_obj_title_lbl.text = "Station 1 · Lifecycle & First Harvest"
			_obj_cue_lbl.text = "Walk to the NW 2-Tier Lifecycle Rack (Day 3 sprouts, Day 14 rosettes, 14 ripe Day 28 heads)."
			_add_check_line(step1_done, "Harvest mature butterhead lettuce (1-click Harvest All Mature)")
			_obj_action_btn.text = "Talk to Harlan"
		2:
			_obj_step_badge.text = "TIST EARTH LAB · STEP 2 / 5"
			_obj_title_lbl.text = "Station 2 · Mixing & Transplanting"
			_obj_cue_lbl.text = "Practice clean utility fill, Part A → circulate → Part B dosing, and transplanting from the mint-labeled tray."
			_add_check_line(step2_mix_done, "Fill & dose Station 2 Mixing Bench sump (A then B)")
			_add_check_line(step2_transplant_done, "OR transplant rooted seedlings into Station 2 rack")
			_obj_action_btn.text = "Talk to Harlan"
		3:
			_obj_step_badge.text = "TIST EARTH LAB · STEP 3 / 5 · SCIENTIFIC METHOD"
			_obj_title_lbl.text = "Station 3 · Diagnose & Fix Sick Rigs"
			_obj_cue_lbl.text = "Check buffers at West Prep Bench! Fix at least ONE sick rig (fix BOTH for bonus honors)."
			_add_check_line(step3_rack_fixed, "Calibrate drifted probe & lower sick lettuce pH < 6.5")
			_add_check_line(step3_potato_fixed, "Drain overfilled Norland Potato DWC below 14.0 L rim")
			if step3_rack_fixed and step3_potato_fixed:
				_add_check_line(true, "★ BONUS: Both Station 3 rigs diagnosed & fixed!")
			_obj_action_btn.text = "Harlan's Hint"
		4:
			_obj_step_badge.text = "TIST EARTH LAB · STEP 4 / 5"
			_obj_title_lbl.text = "Station 4 · Fruiting Crops & Automation"
			_obj_cue_lbl.text = "Visit the SE bay: ripe Red Robin Dwarf Tomato DWC, 4-Head Peristaltic Doser & 121 °C Steam Autoclave."
			_add_check_line(step4_tomato_picked, "Pick Flush 1 Red Robin Tomatoes (bush stays alive!)")
			_add_check_line(step4_autoclave_used, "OR run the 121 °C Steam Autoclave")
			_add_check_line(step4_doser_inspected, "OR inspect the 4-Head Peristaltic Controller")
			_obj_action_btn.text = "Talk to Harlan"
		_:
			_obj_step_badge.text = "TIST EARTH LAB · STEP 5 / 5 · READY TO LAUNCH"
			_obj_title_lbl.text = "Station 5 · Arcadia Planitia Briefing"
			_obj_cue_lbl.text = "Click Dr. Harlan Reeves or the SW Arcadia Briefing Desk to review Mars economics and board Ship 4!"
			_add_check_line(true, "Steps 1–4 TIST CEA Hands-On Checkout Complete")
			if step3_rack_fixed and step3_potato_fixed:
				_add_check_line(true, "★ Diagnostic Honors: Both Station 3 rigs solved")
			_add_check_line(false, "Open Mission Briefing & Board Ship 4 (Mars Sol 1)")
			_obj_action_btn.text = "Open Mission Briefing"

	_objective_panel.reset_size()


func _add_check_line(done: bool, text: String) -> void:
	var lbl := Label.new()
	lbl.text = ("%s  %s" % ["☑" if done else "☐", text])
	lbl.add_theme_font_size_override("font_size", 12)
	lbl.add_theme_color_override("font_color", Color(0.46, 0.94, 0.68) if done else Color(0.92, 0.94, 0.97))
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_obj_checks_box.add_child(lbl)
