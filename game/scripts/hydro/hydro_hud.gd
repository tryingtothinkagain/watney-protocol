extends CanvasLayer
## Clean laboratory HUD & interactive station inspector panels for Modular Hydroponics.
## Keeps normal walkthrough uncluttered; detailed controls appear when inspecting a station or pressing Tab.
## All modal controls update in place (never queue_free'd on refresh ticks or value clicks)
## so stationary cursors reliably hover and activate every button.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")

signal modal_changed(is_open: bool)
signal build_mode_requested(active: bool)
signal build_tool_selected(tool_id: int)
signal rebuild_visuals_requested()
signal visuals_sync_requested()
signal autosave_requested()
signal station_viewed(kind: String, target_id: String, aux_idx: int, sop_idx: int)
signal orientation_skip_requested()
signal produce_request_fulfilled(req_id: String, result: Dictionary)

var sim: HydroSimScript = null
var _bunk_skip_cb: Callable = Callable()
var _clock_rate_cb: Callable = Callable()
var _clock_pause_cb: Callable = Callable()
var _rack_side_cb: Callable = Callable()

# Always-visible compact bottom-left physical carry strip + compact Mars weather pill (zero top-of-screen clutter)
var _carboy_lbl: Label = null
var _carboy_bar: ProgressBar = null
var _weather_pill: PanelContainer = null
var _weather_lbl: Label = null
var _last_weather_sig: String = ""
var _build_bar: PanelContainer = null
var _build_lbl: Label = null
var _edl_hud_pill: PanelContainer = null
var _edl_hud_lbl: Label = null
var _first_sprout_banner: PanelContainer = null
var _first_sprout_title: Label = null
var _first_sprout_body: Label = null
var _first_sprout_dismiss_btn: Button = null
var _orientation_bar: PanelContainer = null
var _orientation_lbl: Label = null
var _orientation_active: bool = false
var _pc_ship06_note: String = ""
var _pc_ship06_note_ok: bool = true
var _pc_req_note: String = ""
var _pc_req_note_ok: bool = true

# Modal inspector panel (opens on station click or Tab)
var _modal_bg: PanelContainer = null
var _back_btn: Button = null
var _modal_title: Label = null
var _modal_body: VBoxContainer = null
var _modal_open: bool = false
var _modal_kind: String = ""
var _modal_target_id: String = ""
var _modal_aux_idx: int = -1
var _last_harvest_text: String = ""
var _last_transplant_note: String = ""
var _bath_selected_idx: int = 0
var _bath_sow_count: int = 14
var _bath_crop_key: String = "lettuce"
var _bath_note: String = ""
var _dwc_note: String = ""
var _selected_sop_idx: int = 0
var _pc_tab: String = "sops" # inbox | market | ship06 | sops | log | inventory | utilities | reference | ops
var _pc_log_filter: String = "all" # all | probe_sample | ion_assay | titration | calibration | harvest
var _pc_ref_crop: String = "lettuce" # lettuce | tomato | potato
var _pc_inbox_selected_id: String = ""
var _pc_inbox_choice_note: String = ""
var _pc_market_note: String = ""
var _pc_market_note_ok: bool = true
var _pc_store_note: String = ""
var _pc_store_note_ok: bool = true
var _pc_econ_strip_refresh_fn: Callable = Callable()
var _photometer_res_id: String = ""
var _photometer_note: String = ""
var _res_ion_note: String = ""
var _dwc_ion_note: String = ""
var _rack_scope_tier: int = -1
var _rack_note: String = ""
var _bunk_skip_note: String = ""
var _rack_inspect_expanded: bool = false
var _rack_inspect_site_flat: int = 0
var _build_icon_cache: Dictionary = {}
var _last_viewed: Dictionary = {"kind": "lab_pc", "target_id": "lab_pc", "aux_idx": -1, "sop_idx": 0}
var _autoclave_note: String = ""
var _prep_note: String = ""
var _rule_edit_id: String = ""
var _inline_cal_note: String = ""
var _ruleset_clip_note: String = ""
var _ruleset_clip_ok: bool = true
var _modal_refresh_fn: Callable = Callable()
var _nav_history: Array[Dictionary] = []

var _refresh_accum: float = 0.0
var _last_water_drawn_tenth: int = -1
var _last_carboy_tenth: int = -1

# Tutorial target-button gentle pulse highlight (zero overhead during normal Mars play)
var _tutorial_highlight_keys: Array[String] = []
var _tutorial_btns: Dictionary = {} # action_key (String) -> Array[Button]
var _tut_pulse_time: float = 0.0
var _tut_hl_style_normal: StyleBoxFlat = null
var _tut_hl_style_hover: StyleBoxFlat = null
var _tut_hl_style_pressed: StyleBoxFlat = null


func setup(p_sim: HydroSimScript) -> void:
	sim = p_sim
	layer = 5
	_build_ui()
	refresh_status()


func set_time_callbacks(bunk_skip_cb: Callable, clock_rate_cb: Callable, clock_pause_cb: Callable) -> void:
	_bunk_skip_cb = bunk_skip_cb
	_clock_rate_cb = clock_rate_cb
	_clock_pause_cb = clock_pause_cb


func set_rack_side_callback(rack_side_cb: Callable) -> void:
	_rack_side_cb = rack_side_cb


func _get_rack_note_side(rack_id: String) -> int:
	if rack_id != "" and _rack_side_cb.is_valid():
		return int(_rack_side_cb.call(rack_id))
	return 1


func _format_tomato_flush_status(p: Dictionary) -> String:
	var hc := int(p.get("harvest_count", 0))
	var max_f := HydroSimScript.TOMATO_MAX_FLUSHES
	var st := String(p.get("stage", ""))
	var tot_g := float(p.get("total_harvested_g", 0.0))
	if not bool(p.get("alive", true)):
		return "Red Robin Tomato · Dead (Clear to replant)"
	if st == "senescent" or hc >= max_f:
		return "Red Robin Tomato · Spent (%d/%d flushes picked · %.0f g total — Clear to replant)" % [mini(hc, max_f), max_f, tot_g]
	if st == "harvestable":
		var hist := (" · %.0f g picked so far" % tot_g) if hc > 0 else ""
		return "Red Robin Tomato · Flush %d/%d · Ready to Pick%s" % [hc + 1, max_f, hist]
	if hc > 0:
		return "Red Robin Tomato · Flush %d/%d · Reflowering (bush kept alive · %.0f g picked)" % [hc + 1, max_f, tot_g]
	return "Red Robin Tomato · Flush 1/%d · %s" % [max_f, sim.describe_plant_stage_visual(p)]


func _format_sol_date_badge(sol_num: int, date_str: String) -> String:
	var clean_d := date_str.strip_edges()
	if sol_num <= 0 and clean_d == "":
		return ""
	var s_n := maxi(1, sol_num)
	if clean_d == "" or clean_d.to_lower() == ("sol %d" % s_n):
		return "Sol %d" % s_n
	return "Sol %d · %s" % [s_n, clean_d]


func is_modal_open() -> bool:
	return _modal_open


func can_navigate_back() -> bool:
	return not _nav_history.is_empty()


func get_nav_history_depth() -> int:
	return _nav_history.size()


func open_station(kind: String, target_id: String = "", aux_idx: int = -1) -> void:
	_nav_history.clear()
	_open_modal_state(kind, target_id, aux_idx, true)


func open_build_catalog() -> void:
	_nav_history.clear()
	_open_modal_state("build_catalog", "build_catalog", -1, true)


func is_build_catalog_open() -> bool:
	return _modal_open and _modal_kind == "build_catalog"


func set_pc_tab(tab_key: String) -> void:
	if not (tab_key in ["inbox", "market", "ship06", "sops", "log", "inventory", "utilities", "reference", "ops"]):
		return
	_pc_tab = tab_key
	station_viewed.emit("lab_pc", _pc_tab, -1, _selected_sop_idx)
	if _modal_open and _modal_kind == "lab_pc":
		_rebuild_modal_contents()


func select_inbox_message(msg_id: String) -> void:
	if msg_id == "":
		return
	_pc_inbox_selected_id = msg_id
	_pc_inbox_choice_note = ""
	if sim != null and sim.economy != null:
		sim.economy.mark_read(msg_id)
	station_viewed.emit("lab_pc", "inbox", -1, _selected_sop_idx)
	if _modal_open and _modal_kind == "lab_pc" and _pc_tab == "inbox":
		_rebuild_modal_contents()


func set_pc_log_filter(filter_key: String) -> void:
	if not (filter_key in ["all", "probe_sample", "ion_assay", "titration", "calibration", "harvest"]):
		return
	_pc_log_filter = filter_key
	station_viewed.emit("lab_pc", "log", -1, _selected_sop_idx)
	if _modal_open and _modal_kind == "lab_pc" and _pc_tab == "log":
		_rebuild_modal_contents()


func set_pc_ref_crop(crop_key: String) -> void:
	var ck := crop_key.strip_edges().to_lower()
	if not (ck in ["lettuce", "tomato", "potato"]):
		return
	_pc_ref_crop = ck
	station_viewed.emit("lab_pc", "reference", -1, _selected_sop_idx)
	if _modal_open and _modal_kind == "lab_pc" and _pc_tab == "reference":
		_rebuild_modal_contents()


func _apply_modal_layout(kind: String) -> void:
	if _modal_bg == null:
		return
	if kind == "lab_pc":
		# Full-screen scientific workstation OS monitor frame (~94% of screen)
		_modal_bg.anchor_left = 0.03
		_modal_bg.anchor_top = 0.03
		_modal_bg.anchor_right = 0.97
		_modal_bg.anchor_bottom = 0.97
		_modal_bg.offset_left = 0
		_modal_bg.offset_top = 0
		_modal_bg.offset_right = 0
		_modal_bg.offset_bottom = 0
		_modal_bg.add_theme_stylebox_override("panel", _make_panel_style(Color(0.042, 0.068, 0.098, 0.97), Color(0.32, 0.78, 0.90)))
	elif kind == "build_catalog":
		# Centered landscape thumbnail catalog popup (~940 x 510)
		_modal_bg.anchor_left = 0.5
		_modal_bg.anchor_top = 0.5
		_modal_bg.anchor_right = 0.5
		_modal_bg.anchor_bottom = 0.5
		_modal_bg.offset_left = -470
		_modal_bg.offset_top = -255
		_modal_bg.offset_right = 470
		_modal_bg.offset_bottom = 255
		_modal_bg.add_theme_stylebox_override("panel", _make_panel_style(Color(0.052, 0.082, 0.105, 0.96), Color(0.34, 0.84, 0.64)))
	else:
		# Standard right-side station inspector panel
		_modal_bg.anchor_left = 1.0
		_modal_bg.anchor_right = 1.0
		_modal_bg.anchor_top = 0.0
		_modal_bg.anchor_bottom = 1.0
		_modal_bg.offset_left = -560
		_modal_bg.offset_right = -18
		_modal_bg.offset_top = 18
		_modal_bg.offset_bottom = -18
		_modal_bg.add_theme_stylebox_override("panel", _make_panel_style(Color(0.06, 0.08, 0.11, 0.94), Color(0.36, 0.68, 0.80)))


func navigate_to_station(kind: String, target_id: String = "", aux_idx: int = -1) -> void:
	var was_open := _modal_open
	if was_open and not (kind == _modal_kind and target_id == _modal_target_id and aux_idx == _modal_aux_idx):
		_nav_history.append({
			"kind": _modal_kind,
			"target_id": _modal_target_id,
			"aux_idx": _modal_aux_idx,
			"title": _modal_title.text if _modal_title != null else "",
		})
	_open_modal_state(kind, target_id, aux_idx, not was_open)


func navigate_back() -> bool:
	while not _nav_history.is_empty():
		var prev: Dictionary = _nav_history.pop_back()
		var p_kind := String(prev.get("kind", ""))
		var p_target := String(prev.get("target_id", ""))
		var p_aux := int(prev.get("aux_idx", -1))
		if _is_station_valid(p_kind, p_target):
			_open_modal_state(p_kind, p_target, p_aux, false)
			return true
	_update_back_button()
	return false


func _open_modal_state(kind: String, target_id: String, aux_idx: int, emit_open: bool) -> void:
	_modal_kind = kind
	_modal_target_id = target_id
	_modal_aux_idx = aux_idx
	_last_harvest_text = ""
	_last_transplant_note = ""
	_ruleset_clip_note = ""
	_ruleset_clip_ok = true
	_photometer_note = ""
	_res_ion_note = ""
	_dwc_ion_note = ""
	_bunk_skip_note = ""
	if kind == "rack":
		_rack_note = ""
		_rack_scope_tier = aux_idx if aux_idx >= 0 else -1
		_rack_inspect_site_flat = 0
	_modal_open = true
	_apply_modal_layout(kind)
	_modal_bg.visible = true
	if kind != "build_catalog":
		_last_viewed = {
			"kind": kind,
			"target_id": target_id,
			"aux_idx": aux_idx,
			"sop_idx": _selected_sop_idx,
		}
		station_viewed.emit(kind, target_id, aux_idx, _selected_sop_idx)
	_update_back_button()
	_rebuild_modal_contents()
	refresh_edl_hud_notice()
	if emit_open and _modal_open:
		modal_changed.emit(true)


func _is_station_valid(kind: String, target_id: String) -> bool:
	if sim == null:
		return false
	match kind:
		"reservoir":
			return sim.reservoirs.has(target_id)
		"dwc_unit":
			return sim.dwc_units.has(target_id)
		"site":
			return sim.channels.has(target_id)
		"light":
			return sim.lights.has(target_id)
		"rack":
			return sim.racks.has(target_id)
		"germination_bath":
			if target_id == "" or target_id == "germination_bath":
				return not sim.germination_baths.is_empty()
			return sim.germination_baths.has(target_id)
		"water_tap", "prep_bench", "lab_pc", "ion_photometer", "autoclave", "lab_control", "build_catalog":
			return true
	return false


func _format_back_label(prev_title: String) -> String:
	var clean := prev_title.strip_edges()
	if clean == "":
		return "< Back"
	if clean.length() > 28:
		var sep_idx := clean.find(" · ")
		if sep_idx > 0 and sep_idx <= 28:
			clean = clean.substr(0, sep_idx).strip_edges()
		else:
			clean = clean.substr(0, 27).strip_edges() + "…"
	return "< Back to %s" % clean


func _update_back_button() -> void:
	if _back_btn == null:
		return
	if _nav_history.is_empty():
		_back_btn.visible = false
		_back_btn.text = "< Back"
		_back_btn.tooltip_text = ""
	else:
		var prev_title := String(_nav_history[_nav_history.size() - 1].get("title", ""))
		_back_btn.text = _format_back_label(prev_title)
		_back_btn.tooltip_text = ("Back to " + prev_title) if prev_title != "" else "Back"
		_back_btn.visible = true


func close_modal() -> void:
	_nav_history.clear()
	_update_back_button()
	_tutorial_btns.clear()
	if not _modal_open:
		return
	_modal_open = false
	_modal_bg.visible = false
	_modal_refresh_fn = Callable()
	refresh_edl_hud_notice()
	modal_changed.emit(false)


func set_tutorial_highlight_actions(keys: Array) -> void:
	_tutorial_highlight_keys.clear()
	for k_v in keys:
		var ks := String(k_v).strip_edges()
		if ks != "" and not (ks in _tutorial_highlight_keys):
			_tutorial_highlight_keys.append(ks)
	if _tutorial_highlight_keys.is_empty():
		_tut_pulse_time = 0.0
	_sync_tutorial_button_highlights()


func get_tutorial_highlight_actions() -> Array[String]:
	return _tutorial_highlight_keys.duplicate()


func _ensure_tutorial_highlight_styles() -> void:
	if _tut_hl_style_normal != null:
		return
	_tut_hl_style_normal = StyleBoxFlat.new()
	_tut_hl_style_normal.bg_color = Color(0.28, 0.20, 0.06, 0.96)
	_tut_hl_style_normal.border_color = Color(0.98, 0.80, 0.30, 0.96)
	_tut_hl_style_normal.set_border_width_all(2)
	_tut_hl_style_normal.set_corner_radius_all(5)
	_tut_hl_style_normal.content_margin_left = 8
	_tut_hl_style_normal.content_margin_right = 8
	_tut_hl_style_normal.content_margin_top = 4
	_tut_hl_style_normal.content_margin_bottom = 4

	_tut_hl_style_hover = _tut_hl_style_normal.duplicate() as StyleBoxFlat
	_tut_hl_style_hover.bg_color = Color(0.44, 0.32, 0.09, 0.98)
	_tut_hl_style_hover.border_color = Color(1.0, 0.94, 0.58, 1.0)

	_tut_hl_style_pressed = _tut_hl_style_normal.duplicate() as StyleBoxFlat
	_tut_hl_style_pressed.bg_color = Color(0.36, 0.25, 0.07, 0.98)
	_tut_hl_style_pressed.border_color = Color(1.0, 0.88, 0.42, 1.0)


func _register_tutorial_btn(btn: Button, action_key: String) -> void:
	if btn == null or action_key == "":
		return
	if not _tutorial_btns.has(action_key):
		var arr: Array[Button] = []
		_tutorial_btns[action_key] = arr
	var list: Array[Button] = _tutorial_btns[action_key]
	if not (btn in list):
		list.append(btn)


func _set_tutorial_btn_highlighted(btn: Button, active: bool) -> void:
	if not is_instance_valid(btn):
		return
	var was_active := bool(btn.get_meta("_tut_hl_active", false))
	if active == was_active:
		return
	btn.set_meta("_tut_hl_active", active)
	if active:
		_ensure_tutorial_highlight_styles()
		btn.add_theme_stylebox_override("normal", _tut_hl_style_normal)
		btn.add_theme_stylebox_override("hover", _tut_hl_style_hover)
		btn.add_theme_stylebox_override("pressed", _tut_hl_style_pressed)
		btn.add_theme_color_override("font_color", Color(1.0, 0.97, 0.84))
		btn.add_theme_color_override("font_hover_color", Color(1.0, 1.0, 0.92))
	else:
		btn.remove_theme_stylebox_override("normal")
		btn.remove_theme_stylebox_override("hover")
		btn.remove_theme_stylebox_override("pressed")
		btn.remove_theme_color_override("font_color")
		btn.remove_theme_color_override("font_hover_color")
		btn.self_modulate = Color(1.0, 1.0, 1.0, 1.0)


func _sync_tutorial_button_highlights() -> void:
	if _tutorial_btns.is_empty():
		return
	var any_active := false
	for action_key: String in _tutorial_btns:
		var want_key := action_key in _tutorial_highlight_keys
		var list: Array = _tutorial_btns[action_key]
		for btn_v in list:
			if not is_instance_valid(btn_v):
				continue
			var btn := btn_v as Button
			var is_active := want_key and not btn.disabled
			_set_tutorial_btn_highlighted(btn, is_active)
			if is_active:
				any_active = true
	if any_active:
		_update_tutorial_button_pulse()


func _update_tutorial_button_pulse() -> void:
	if _tutorial_highlight_keys.is_empty() or _tutorial_btns.is_empty():
		return
	_ensure_tutorial_highlight_styles()
	var t := 0.5 + 0.5 * sin(_tut_pulse_time * 3.2)
	var glow_col := Color(1.0, 0.88, 0.42, 1.0).lerp(Color(1.25, 1.05, 0.55, 1.0), t)
	_tut_hl_style_normal.bg_color = Color(0.24, 0.17, 0.05, 0.96).lerp(Color(0.40, 0.29, 0.08, 0.98), t)
	_tut_hl_style_normal.border_color = Color(0.95, 0.74, 0.24, 0.86).lerp(Color(1.0, 0.93, 0.50, 1.0), t)
	for action_key: String in _tutorial_highlight_keys:
		if not _tutorial_btns.has(action_key):
			continue
		var list: Array = _tutorial_btns[action_key]
		for btn_v in list:
			if not is_instance_valid(btn_v):
				continue
			var btn := btn_v as Button
			var is_active := not btn.disabled
			_set_tutorial_btn_highlighted(btn, is_active)
			if is_active:
				btn.self_modulate = glow_col


func set_build_bar(active: bool, text: String) -> void:
	if _build_bar != null:
		_build_bar.visible = active
		_build_lbl.text = text
	_reposition_orientation_bar()


func _is_main_menu_or_arrival_blocking() -> bool:
	if not is_inside_tree():
		return false
	var tree := get_tree()
	if tree == null or tree.root == null:
		return false
	var menu_ctrl := tree.root.find_child("MainMenuController", true, false)
	if menu_ctrl != null and is_instance_valid(menu_ctrl) and menu_ctrl.has_method("is_menu_or_pause_open"):
		return bool(menu_ctrl.call("is_menu_or_pause_open"))
	return false


func refresh_edl_hud_notice() -> void:
	if _edl_hud_pill == null or _edl_hud_lbl == null:
		return
	if sim == null or not _is_mars_economy_active() or not sim.has_method("get_edl_transit_damage_report"):
		_edl_hud_pill.visible = false
		return
	var edl: Dictionary = sim.get_edl_transit_damage_report()
	var should_show := bool(edl.get("affected", false)) and not bool(edl.get("acknowledged", false))
	if _modal_open or _is_main_menu_or_arrival_blocking() or is_first_sprout_banner_visible():
		should_show = false
	_edl_hud_pill.visible = should_show
	if should_show:
		var lost_n := int(edl.get("crumbled_plugs_lost", 45))
		var total_n := int(edl.get("manifested_plugs", 90))
		var intact_n := int(edl.get("intact_starting_plugs", 45))
		_edl_hud_lbl.text = "EDL CARGO FAULT: %d/%d Earth rockwool plugs crumbled (%d intact) · Open Lab PC to acknowledge" % [
			lost_n, total_n, intact_n
		]
		_reposition_orientation_bar()


func show_first_sprout_celebration(info: Dictionary) -> void:
	if _first_sprout_banner == null:
		return
	var sol_n := maxi(1, int(info.get("sol", 1)))
	var cultivar := String(info.get("cultivar", String(info.get("crop_key", "Crop")).capitalize()))
	var container := String(info.get("container", "H2 Lab"))
	var grant_usd := float(info.get("grant_usd", 25000.0))
	var bonus_kg := float(info.get("ship06_bonus_mass_kg", 25.0))
	var gw_bonus := int(info.get("goodwill_bonus", 8))
	if _first_sprout_title != null:
		_first_sprout_title.text = "TIST MISSION MILESTONE // FIRST TERRESTRIAL PLANT ON MARS"
	if _first_sprout_body != null:
		_first_sprout_body.text = "Sol %d · %s sprouted in %s!\n+%s TIST Press Grant  ·  +%.0f kg SHIP-06 Manifest Quota  ·  +%d Crew Goodwill\nOutpost crew are gathering outside the H2 Lab doorway to celebrate!" % [
			sol_n, cultivar, container, _fmt_usd(grant_usd), bonus_kg, gw_bonus
		]
	_first_sprout_banner.visible = true
	refresh_edl_hud_notice()
	_play_sfx("sfx_ui_beep_ok")


func dismiss_first_sprout_celebration() -> void:
	if _first_sprout_banner != null:
		_first_sprout_banner.visible = false
	refresh_edl_hud_notice()


func is_first_sprout_banner_visible() -> bool:
	return _first_sprout_banner != null and _first_sprout_banner.visible


func _reposition_orientation_bar() -> void:
	var build_vis := _build_bar != null and _build_bar.visible
	var ori_vis := _orientation_bar != null and _orientation_bar.visible
	if _orientation_bar != null:
		_orientation_bar.offset_top = -126 if build_vis else -58
		_orientation_bar.offset_bottom = -84 if build_vis else -18
	if _edl_hud_pill != null:
		if build_vis and ori_vis:
			_edl_hud_pill.offset_top = -168
			_edl_hud_pill.offset_bottom = -136
		elif build_vis:
			_edl_hud_pill.offset_top = -114
			_edl_hud_pill.offset_bottom = -82
		elif ori_vis:
			_edl_hud_pill.offset_top = -98
			_edl_hud_pill.offset_bottom = -66
		else:
			_edl_hud_pill.offset_top = -54
			_edl_hud_pill.offset_bottom = -22


func show_orientation_subtitle(speaker: String, line: String) -> void:
	_orientation_active = true
	if _orientation_bar == null or _orientation_lbl == null:
		return
	var clean_sp := speaker.strip_edges()
	var clean_ln := line.strip_edges()
	if clean_sp != "":
		_orientation_lbl.text = "%s: %s   ·   [K] Skip Tour" % [clean_sp, clean_ln]
	else:
		_orientation_lbl.text = "%s   ·   [K] Skip Tour" % clean_ln
	_reposition_orientation_bar()
	_orientation_bar.visible = not _is_main_menu_or_arrival_blocking()
	_reposition_orientation_bar()


func hide_orientation_subtitle() -> void:
	_orientation_active = false
	if _orientation_bar != null:
		_orientation_bar.visible = false
	_reposition_orientation_bar()


func is_orientation_subtitle_visible() -> bool:
	return _orientation_bar != null and _orientation_bar.visible


func is_orientation_active() -> bool:
	return _orientation_active


func _process(delta: float) -> void:
	if sim == null:
		return
	if _modal_open and not _tutorial_highlight_keys.is_empty() and not _tutorial_btns.is_empty():
		_tut_pulse_time += delta
		_update_tutorial_button_pulse()
	_refresh_accum += delta
	if _refresh_accum >= 0.20:
		_refresh_accum = 0.0
		refresh_status(false)
		_refresh_modal_in_place()


func _refresh_modal_in_place() -> void:
	if _modal_open:
		if _pc_econ_strip_refresh_fn.is_valid():
			_pc_econ_strip_refresh_fn.call()
		if _modal_refresh_fn.is_valid():
			_modal_refresh_fn.call()
			if not _tutorial_highlight_keys.is_empty():
				_sync_tutorial_button_highlights()


func _make_panel_style(bg: Color, border: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(6)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb


func _play_sfx(clip_id: String) -> void:
	if not is_inside_tree():
		return
	var tree := get_tree()
	if tree == null:
		return
	var audio := tree.get_first_node_in_group("watney_audio")
	if audio != null and is_instance_valid(audio) and audio.has_method("play_sfx"):
		audio.call("play_sfx", clip_id)


func _format_weather_badge(w: Dictionary) -> Dictionary:
	var st := String(w.get("storm_state", "CLEAR"))
	var tau := float(w.get("dust_tau", 0.35))
	var rosa_pct := int(round(float(w.get("rosa_output_factor", 1.0)) * 100.0))
	var spe := bool(w.get("spe_active", false)) or st in ["SPE_WARNING", "SPE_STORM"]
	if spe:
		return {
			"text": "48-HR SPE SOLAR STORM — SHELTER IN BASEMENT",
			"bg": Color(0.38, 0.08, 0.07, 0.95),
			"border": Color(1.0, 0.42, 0.28, 0.96),
			"fg": Color(1.0, 0.92, 0.84),
			"alert": true,
		}
	if st == "DUST_STORM":
		return {
			"text": "DUST STORM τ %.2f · ROSA %d%%" % [tau, rosa_pct],
			"bg": Color(0.30, 0.16, 0.05, 0.94),
			"border": Color(0.98, 0.68, 0.24, 0.92),
			"fg": Color(1.0, 0.90, 0.66),
			"alert": true,
		}
	if st == "DUST_WATCH":
		return {
			"text": "DUST WATCH τ %.2f · ROSA %d%%" % [tau, rosa_pct],
			"bg": Color(0.24, 0.15, 0.06, 0.90),
			"border": Color(0.92, 0.68, 0.30, 0.84),
			"fg": Color(0.98, 0.88, 0.66),
			"alert": true,
		}
	return {
		"text": "τ %.2f · ROSA %d%%" % [tau, rosa_pct],
		"bg": Color(0.07, 0.10, 0.13, 0.82),
		"border": Color(0.28, 0.56, 0.66, 0.58),
		"fg": Color(0.76, 0.90, 0.96),
		"alert": false,
	}


func refresh_weather_banner() -> void:
	if _weather_pill == null or _weather_lbl == null:
		return
	if not _is_mars_economy_active():
		_weather_pill.visible = false
		return
	var w: Dictionary = sim.economy.get_weather_state()
	var b := _format_weather_badge(w)
	var txt := String(b["text"])
	_weather_pill.visible = true
	if txt != _last_weather_sig:
		_last_weather_sig = txt
		_weather_lbl.text = txt
		_weather_lbl.add_theme_color_override("font_color", b["fg"])
		_weather_pill.add_theme_stylebox_override("panel", _make_panel_style(b["bg"], b["border"]))
		_weather_pill.offset_left = -16.0
		_weather_pill.offset_right = -16.0
		_weather_pill.reset_size()


func _build_ui() -> void:
	var dark_bg := Color(0.07, 0.09, 0.12, 0.82)
	var accent_border := Color(0.28, 0.56, 0.66, 0.55)

	# --- BOTTOM-RIGHT COMPACT PHYSICAL CARRY INDICATOR (zero overlap with WalkCamera bottom-left hint; zero top alerts) ---
	var carry_panel := PanelContainer.new()
	carry_panel.name = "UtilityCarryPill"
	carry_panel.anchor_left = 1.0
	carry_panel.anchor_right = 1.0
	carry_panel.anchor_top = 1.0
	carry_panel.anchor_bottom = 1.0
	carry_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	carry_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	carry_panel.offset_left = -16
	carry_panel.offset_right = -16
	carry_panel.offset_top = -48
	carry_panel.offset_bottom = -14
	carry_panel.add_theme_stylebox_override("panel", _make_panel_style(dark_bg, accent_border))
	carry_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(carry_panel)

	var cb_row := HBoxContainer.new()
	cb_row.add_theme_constant_override("separation", 8)
	cb_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	carry_panel.add_child(cb_row)

	_carboy_lbl = Label.new()
	_carboy_lbl.add_theme_font_size_override("font_size", 13)
	_carboy_lbl.add_theme_color_override("font_color", Color(0.68, 0.88, 0.98))
	cb_row.add_child(_carboy_lbl)

	_carboy_bar = ProgressBar.new()
	_carboy_bar.min_value = 0.0
	_carboy_bar.max_value = 10.0
	_carboy_bar.show_percentage = false
	_carboy_bar.custom_minimum_size = Vector2(100, 12)
	_carboy_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_carboy_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_carboy_bar.visible = false
	cb_row.add_child(_carboy_bar)

	# --- COMPACT MARS WEATHER & SPACE-WEATHER PILL (bottom-right above Utility Water strip; hidden in Earth mode) ---
	_weather_pill = PanelContainer.new()
	_weather_pill.name = "MarsWeatherPill"
	_weather_pill.anchor_left = 1.0
	_weather_pill.anchor_right = 1.0
	_weather_pill.anchor_top = 1.0
	_weather_pill.anchor_bottom = 1.0
	_weather_pill.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_weather_pill.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_weather_pill.offset_left = -16
	_weather_pill.offset_right = -16
	_weather_pill.offset_top = -86
	_weather_pill.offset_bottom = -54
	_weather_pill.add_theme_stylebox_override("panel", _make_panel_style(dark_bg, accent_border))
	_weather_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_weather_pill.visible = false
	add_child(_weather_pill)

	_weather_lbl = Label.new()
	_weather_lbl.name = "MarsWeatherLabel"
	_weather_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_weather_lbl.add_theme_font_size_override("font_size", 12)
	_weather_lbl.add_theme_color_override("font_color", Color(0.76, 0.90, 0.96))
	_weather_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_weather_pill.add_child(_weather_lbl)

	# --- SUBTLE BOTTOM-CENTER EDL CARGO FAULT ALERT PILL (Mars Sol 1 until acknowledged; zero top-of-screen clutter) ---
	_edl_hud_pill = PanelContainer.new()
	_edl_hud_pill.name = "EdlHudAlertPill"
	_edl_hud_pill.anchor_left = 0.5
	_edl_hud_pill.anchor_right = 0.5
	_edl_hud_pill.anchor_top = 1.0
	_edl_hud_pill.anchor_bottom = 1.0
	_edl_hud_pill.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_edl_hud_pill.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_edl_hud_pill.offset_left = -330
	_edl_hud_pill.offset_right = 330
	_edl_hud_pill.offset_top = -54
	_edl_hud_pill.offset_bottom = -22
	_edl_hud_pill.add_theme_stylebox_override("panel", _make_panel_style(Color(0.24, 0.13, 0.05, 0.90), Color(0.96, 0.68, 0.28, 0.90)))
	_edl_hud_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_edl_hud_pill.visible = false
	add_child(_edl_hud_pill)

	_edl_hud_lbl = Label.new()
	_edl_hud_lbl.name = "EdlHudAlertLabel"
	_edl_hud_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_edl_hud_lbl.add_theme_font_size_override("font_size", 12)
	_edl_hud_lbl.add_theme_color_override("font_color", Color(1.0, 0.92, 0.72))
	_edl_hud_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_edl_hud_pill.add_child(_edl_hud_lbl)

	# --- CELEBRATORY FIRST SPROUT ON MARS TIST MILESTONE BANNER (center-anchored, hidden until triggered) ---
	_first_sprout_banner = PanelContainer.new()
	_first_sprout_banner.name = "FirstSproutBanner"
	_first_sprout_banner.anchor_left = 0.5
	_first_sprout_banner.anchor_right = 0.5
	_first_sprout_banner.anchor_top = 0.5
	_first_sprout_banner.anchor_bottom = 0.5
	_first_sprout_banner.offset_left = -390
	_first_sprout_banner.offset_right = 390
	_first_sprout_banner.offset_top = -220
	_first_sprout_banner.offset_bottom = -86
	_first_sprout_banner.add_theme_stylebox_override("panel", _make_panel_style(Color(0.055, 0.16, 0.11, 0.96), Color(0.46, 0.96, 0.66, 0.98)))
	_first_sprout_banner.visible = false
	add_child(_first_sprout_banner)

	var fs_box := VBoxContainer.new()
	fs_box.add_theme_constant_override("separation", 6)
	_first_sprout_banner.add_child(fs_box)

	var fs_hdr := HBoxContainer.new()
	fs_hdr.add_theme_constant_override("separation", 8)
	fs_box.add_child(fs_hdr)

	_first_sprout_title = Label.new()
	_first_sprout_title.name = "FirstSproutTitleLabel"
	_first_sprout_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_first_sprout_title.add_theme_font_size_override("font_size", 15)
	_first_sprout_title.add_theme_color_override("font_color", Color(0.58, 1.0, 0.74))
	fs_hdr.add_child(_first_sprout_title)

	_first_sprout_dismiss_btn = Button.new()
	_first_sprout_dismiss_btn.name = "DismissFirstSproutBtn"
	_first_sprout_dismiss_btn.text = "Dismiss"
	_first_sprout_dismiss_btn.focus_mode = Control.FOCUS_NONE
	_first_sprout_dismiss_btn.custom_minimum_size = Vector2(88, 28)
	_first_sprout_dismiss_btn.add_theme_stylebox_override("normal", _make_panel_style(Color(0.10, 0.28, 0.20, 0.95), Color(0.48, 0.94, 0.68, 0.92)))
	_first_sprout_dismiss_btn.pressed.connect(dismiss_first_sprout_celebration)
	fs_hdr.add_child(_first_sprout_dismiss_btn)

	_first_sprout_body = Label.new()
	_first_sprout_body.name = "FirstSproutBodyLabel"
	_first_sprout_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_first_sprout_body.add_theme_font_size_override("font_size", 13)
	_first_sprout_body.add_theme_color_override("font_color", Color(0.94, 0.98, 0.94))
	fs_box.add_child(_first_sprout_body)

	# --- NON-BLOCKING ARRIVAL ORIENTATION SUBTITLE BAR (bottom-center, zero overlap with Build Bar) ---
	_orientation_bar = PanelContainer.new()
	_orientation_bar.name = "OrientationSubtitleBar"
	_orientation_bar.anchor_left = 0.5
	_orientation_bar.anchor_right = 0.5
	_orientation_bar.anchor_top = 1.0
	_orientation_bar.anchor_bottom = 1.0
	_orientation_bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_orientation_bar.offset_left = -430
	_orientation_bar.offset_right = 430
	_orientation_bar.offset_top = -58
	_orientation_bar.offset_bottom = -18
	_orientation_bar.add_theme_stylebox_override("panel", _make_panel_style(Color(0.055, 0.088, 0.125, 0.90), Color(0.42, 0.82, 0.92, 0.86)))
	_orientation_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_orientation_bar.visible = false
	add_child(_orientation_bar)

	_orientation_lbl = Label.new()
	_orientation_lbl.name = "OrientationSubtitleLabel"
	_orientation_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_orientation_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_orientation_lbl.add_theme_font_size_override("font_size", 13)
	_orientation_lbl.add_theme_color_override("font_color", Color(0.92, 0.97, 1.0))
	_orientation_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_orientation_bar.add_child(_orientation_lbl)

	# --- BOTTOM-CENTER BUILD MODE BAR ---
	_build_bar = PanelContainer.new()
	_build_bar.anchor_left = 0.5
	_build_bar.anchor_right = 0.5
	_build_bar.anchor_top = 1.0
	_build_bar.anchor_bottom = 1.0
	_build_bar.offset_left = -420
	_build_bar.offset_right = 420
	_build_bar.offset_top = -74
	_build_bar.offset_bottom = -16
	_build_bar.add_theme_stylebox_override("panel", _make_panel_style(Color(0.06, 0.14, 0.12, 0.92), Color(0.32, 0.88, 0.60)))
	_build_bar.visible = false
	_build_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_build_bar)

	_build_lbl = Label.new()
	_build_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_build_lbl.add_theme_font_size_override("font_size", 13)
	_build_lbl.add_theme_color_override("font_color", Color(0.84, 1.0, 0.90))
	_build_bar.add_child(_build_lbl)

	# --- RIGHT-SIDE STATION INSPECTOR MODAL ---
	_modal_bg = PanelContainer.new()
	_modal_bg.anchor_left = 1.0
	_modal_bg.anchor_right = 1.0
	_modal_bg.anchor_top = 0.0
	_modal_bg.anchor_bottom = 1.0
	_modal_bg.offset_left = -560
	_modal_bg.offset_right = -18
	_modal_bg.offset_top = 18
	_modal_bg.offset_bottom = -18
	_modal_bg.add_theme_stylebox_override("panel", _make_panel_style(Color(0.06, 0.08, 0.11, 0.94), Color(0.36, 0.68, 0.80)))
	_modal_bg.visible = false
	add_child(_modal_bg)

	var m_root := VBoxContainer.new()
	m_root.add_theme_constant_override("separation", 8)
	_modal_bg.add_child(m_root)

	var hdr_actions := HBoxContainer.new()
	hdr_actions.add_theme_constant_override("separation", 8)
	m_root.add_child(hdr_actions)

	_back_btn = Button.new()
	_back_btn.text = "< Back"
	_back_btn.focus_mode = Control.FOCUS_NONE
	_back_btn.visible = false
	_back_btn.pressed.connect(navigate_back)
	hdr_actions.add_child(_back_btn)

	var hdr_spacer := Control.new()
	hdr_spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hdr_spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hdr_actions.add_child(hdr_spacer)

	var close_btn := Button.new()
	close_btn.text = "Close [Esc]"
	close_btn.focus_mode = Control.FOCUS_NONE
	close_btn.pressed.connect(close_modal)
	hdr_actions.add_child(close_btn)

	_modal_title = Label.new()
	_modal_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_modal_title.add_theme_font_size_override("font_size", 17)
	_modal_title.add_theme_color_override("font_color", Color(0.75, 0.94, 1.0))
	m_root.add_child(_modal_title)

	m_root.add_child(HSeparator.new())

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	m_root.add_child(scroll)

	var body_pad := MarginContainer.new()
	body_pad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body_pad.add_theme_constant_override("margin_right", 8)
	scroll.add_child(body_pad)

	_modal_body = VBoxContainer.new()
	_modal_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_theme_constant_override("separation", 8)
	body_pad.add_child(_modal_body)


func _format_speed_badge() -> String:
	if sim.paused:
		return "PAUSED"
	if sim.mars_clock_linked:
		var r := sim.world_time_scale_min_per_sec
		if absf(r - roundf(r)) < 0.05:
			return "MarsClock · %dm/s" % int(round(r))
		return "MarsClock · %.1fm/s" % r
	return "%dx" % int(sim.time_scale)


func refresh_status(emit_visual_sync: bool = true) -> void:
	if sim == null:
		return
	if _carboy_lbl != null:
		var drawn_tenth := int(round(sim.total_water_drawn_l * 10.0))
		if drawn_tenth != _last_water_drawn_tenth:
			_last_water_drawn_tenth = drawn_tenth
			_carboy_lbl.text = "Utility Water: %.1f L  ·  [B] Build  ·  [Tab] Lab" % sim.total_water_drawn_l
	if _carboy_bar != null:
		var cb_tenth := int(round(sim.carboy_water_l * 10.0))
		if cb_tenth != _last_carboy_tenth:
			_last_carboy_tenth = cb_tenth
			_carboy_bar.value = sim.carboy_water_l
	refresh_weather_banner()
	refresh_edl_hud_notice()
	if _orientation_bar != null and _orientation_active:
		_orientation_bar.visible = not _is_main_menu_or_arrival_blocking()
	if emit_visual_sync:
		visuals_sync_requested.emit()


func _fmt_usd(amount: float, decimals: int = 0) -> String:
	var neg := amount < -0.0001
	var mag := absf(amount)
	var raw := ("%.*f" % [decimals, mag]) if decimals > 0 else ("%d" % int(round(mag)))
	var dot_idx := raw.find(".")
	var int_part := raw if dot_idx < 0 else raw.substr(0, dot_idx)
	var frac_part := "" if dot_idx < 0 else raw.substr(dot_idx)
	var out := ""
	var n := int_part.length()
	for i in range(n):
		if i > 0 and (n - i) % 3 == 0:
			out += ","
		out += int_part[i]
	return ("-$" if neg else "$") + out + frac_part


func _is_mars_economy_active() -> bool:
	return sim != null and sim.economy != null and bool(sim.economy.enabled) and not bool(sim.earth_mode)


func _format_pc_tabs_strip() -> String:
	var tabs: Array = []
	if _is_mars_economy_active():
		var unread := int(sim.economy.get_unread_count())
		var inbox_lbl := ("Inbox (%d)" % unread) if unread > 0 else "Inbox"
		tabs.append(["inbox", inbox_lbl])
		tabs.append(["market", "Market & Econ"])
		tabs.append(["ship06", "SHIP-06 / Calendar"])
	tabs.append(["sops", "TIST Procedures"])
	tabs.append(["log", "Sample Log"])
	tabs.append(["inventory", "Inventory"])
	tabs.append(["utilities", "Utilities"])
	tabs.append(["reference", "Crop Reference"])
	tabs.append(["ops", "Lab Ops"])
	var parts: PackedStringArray = []
	for t in tabs:
		if String(t[0]) == _pc_tab:
			parts.append("[▸ %s]" % String(t[1]))
		else:
			parts.append(" %s " % String(t[1]))
	return "  ".join(parts)


func _sample_log_tag_info(kind: String) -> Dictionary:
	match kind:
		"probe_sample":
			return {"tag": "[SAMPLE]", "col": Color(0.48, 0.90, 1.0)}
		"ion_assay":
			return {"tag": "[ION ASSAY]", "col": Color(0.42, 0.96, 0.86)}
		"titration":
			return {"tag": "[TITRATION]", "col": Color(0.98, 0.80, 0.42)}
		"calibration":
			return {"tag": "[CAL]", "col": Color(0.82, 0.66, 0.98)}
		"harvest":
			return {"tag": "[HARVEST]", "col": Color(0.48, 0.96, 0.64)}
	return {"tag": "[LOG]", "col": Color(0.84, 0.88, 0.92)}


func get_pc_screen_state() -> Dictionary:
	## 1:1 mirror of the active Lab PC OS tab & content for live rendering onto the 24" desk monitor.
	if sim == null:
		return {}
	var header := "TIST · MARTIAN AGRONOMY WORKSTATION OS"
	var tabs_strip := _format_pc_tabs_strip()
	var clock_str := sim.format_clock()
	var footer := "Click PC for Full-Screen Workstation OS  ·  [B] Build Menu  ·  [Tab] Lab Ops"
	var econ_active := _is_mars_economy_active()
	if econ_active:
		var fin: Dictionary = sim.economy.get_financial_summary()
		var cogs_d: Dictionary = fin.get("cogs", {})
		var unread_n := int(fin.get("unread_inbox", 0))
		var grant_s := ("TIST Grant Sols 1–60 (%d left)" % int(cogs_d.get("subsidy_sols_remaining", 0))) if bool(fin.get("subsidy_active", true)) else "LIVE BILLING"
		footer = "Cash: %s  ·  Lettuce COGS: %s/kg vs. %s  ·  %s  ·  Inbox: %d unread" % [
			_fmt_usd(float(fin.get("cash_balance", 0.0))),
			_fmt_usd(float(cogs_d.get("total_per_kg", 0.0))),
			_fmt_usd(float(cogs_d.get("meridian_benchmark", 9583.0))),
			grant_s,
			unread_n,
		]

	if _pc_tab == "inbox":
		if not econ_active:
			return {
				"header": header,
				"badge": "EARTH TRAINING BAY",
				"tabs": tabs_strip,
				"title": "DTN Outpost Inbox",
				"subtitle": "Mars Economy Active Upon Arrival (Sol 1)",
				"body": "Outpost DTN inbox dispatches activate automatically upon Ship-05 arrival at Arcadia Planitia (Sol 1).",
				"footer": footer,
			}
		var msgs: Array[Dictionary] = sim.economy.get_inbox_messages(true)
		var unread := int(sim.economy.get_unread_count())
		var sel_msg: Dictionary = {}
		if _pc_inbox_selected_id != "":
			for m: Dictionary in msgs:
				if String(m.get("id", "")) == _pc_inbox_selected_id:
					sel_msg = m
					break
		var lines: PackedStringArray = []
		if not sel_msg.is_empty():
			lines.append("FROM: %s (%s) · Sol %d" % [String(sel_msg.get("sender", "")), String(sel_msg.get("sender_role", "")), int(sel_msg.get("sol", 1))])
			lines.append("SUBJECT: %s" % String(sel_msg.get("subject", "")))
			var body_txt := String(sel_msg.get("body", "")).replace("\n\n", "\n")
			if body_txt.length() > 360:
				body_txt = body_txt.substr(0, 357) + "..."
			lines.append(body_txt)
		else:
			var max_m := mini(6, msgs.size())
			for i in range(max_m):
				var m: Dictionary = msgs[i]
				var dot := "[NEW]" if not bool(m.get("read", false)) else "[READ]"
				lines.append("%s Sol %d · %s — %s" % [dot, int(m.get("sol", 1)), String(m.get("sender", "")), String(m.get("subject", ""))])
			if lines.is_empty():
				lines.append("No DTN dispatches received yet.")
		return {
			"header": header,
			"badge": ("INBOX · %d UNREAD" % unread) if unread > 0 else ("INBOX · %d TOTAL" % msgs.size()),
			"tabs": tabs_strip,
			"title": "Outpost DTN Inbox",
			"subtitle": "%d unread of %d total dispatches  ·  Click PC to read & reply" % [unread, msgs.size()],
			"body": "\n".join(lines),
			"footer": footer,
		}

	if _pc_tab == "market":
		if not econ_active:
			return {
				"header": header,
				"badge": "EARTH TRAINING BAY",
				"tabs": tabs_strip,
				"title": "Outpost Market & Cost Accounting",
				"subtitle": "Mars Economy Active Upon Arrival (Sol 1)",
				"body": "Meridian Site Services billing, COGS tracking, galley pricing, requisition store, and Ship-06 manifest rebates activate on Sol 1 at Arcadia Planitia.",
				"footer": footer,
			}
		var fin_m: Dictionary = sim.economy.get_financial_summary()
		var cogs_m: Dictionary = fin_m.get("cogs", {})
		var man_m: Dictionary = fin_m.get("manifest", {})
		var inv_m: Dictionary = sim.economy.get_inventory_summary()
		var l_inv: Dictionary = inv_m.get("lettuce", {})
		var t_inv: Dictionary = inv_m.get("tomato", {})
		var p_inv: Dictionary = inv_m.get("potato", {})
		var beats_tag := "BEATING MERIDIAN!" if bool(cogs_m.get("beats_meridian", false)) else "ABOVE MERIDIAN"
		var body_m := "Projected Lettuce COGS: %s/kg vs. Meridian %s/kg (%s)\nLease %s · Power %s (%.0f%% ROSA) · Water %s · Plugs/Salts %s\nCold Storage: Lettuce %.2f kg · Tomato %.2f kg · Potato %.2f kg\nShip-06 (Sol %d): %.2f kg displaced · %.3f m³ freed · %s rebates" % [
			_fmt_usd(float(cogs_m.get("total_per_kg", 0.0))),
			_fmt_usd(float(cogs_m.get("meridian_benchmark", 9583.0))),
			beats_tag,
			_fmt_usd(float(cogs_m.get("lease_per_kg", 0.0))),
			_fmt_usd(float(cogs_m.get("power_per_kg", 0.0))),
			float(cogs_m.get("rosa_tou_fraction", 0.0)) * 100.0,
			_fmt_usd(float(cogs_m.get("water_per_kg", 0.0))),
			_fmt_usd(float(cogs_m.get("plug_salt_per_kg", 0.0))),
			float(l_inv.get("total_kg", 0.0)),
			float(t_inv.get("total_kg", 0.0)),
			float(p_inv.get("total_kg", 0.0)),
			int(man_m.get("ship6_launch_sol", 864)),
			float(man_m.get("total_displaced_kg", 0.0)),
			float(man_m.get("fairing_volume_freed_m3", 0.0)),
			_fmt_usd(float(man_m.get("total_rebates_paid", 0.0))),
		]
		return {
			"header": header,
			"badge": "CASH %s" % _fmt_usd(float(fin_m.get("cash_balance", 0.0))),
			"tabs": tabs_strip,
			"title": "Market, COGS & Requisition Terminal",
			"subtitle": "%s  ·  Shadow Billed: %s" % [String(fin_m.get("subsidy_banner", "")), _fmt_usd(float(fin_m.get("shadow_billed_total", 0.0)))],
			"body": body_m,
			"footer": footer,
		}

	if _pc_tab == "ship06":
		if not econ_active:
			return {
				"header": header,
				"badge": "EARTH TRAINING BAY",
				"tabs": tabs_strip,
				"title": "SHIP-06 Manifest & 26-Month Calendar",
				"subtitle": "Mars Economy Active Upon Arrival (Sol 1)",
				"body": "SHIP-06 supply manifest requisitions and the 668-sol synodic mission timeline activate upon arrival at Arcadia Planitia (Sol 1).",
				"footer": footer,
			}
		var cal_s: Dictionary = sim.economy.get_synodic_calendar_state()
		var man_s: Dictionary = sim.economy.get_ship06_manifest_summary()
		var cur_sol_s := int(cal_s.get("current_sol", 1))
		var locked_s := bool(man_s.get("locked", false))
		var ordered_arr: Array = man_s.get("ordered_items", [])
		var body_s := "Synodic Timeline: Sol %d / %d  (Wave 2 Arrival in %d sols)\nManifest Mass: %.1f / %.1f kg (Base %.0f + Bonus %.0f kg)  ·  Committed: %s\nStatus: %s  ·  Line Items Ordered: %d\nFirst Sprout: %s  ·  Basalt Wool: %s" % [
			cur_sol_s,
			int(cal_s.get("total_synodic_sols", 668)),
			int(cal_s.get("sols_to_wave2", 667)),
			float(man_s.get("used_kg", 0.0)),
			float(man_s.get("max_kg", 120.0)),
			float(man_s.get("base_kg", 120.0)),
			float(man_s.get("bonus_kg", 0.0)),
			_fmt_usd(float(man_s.get("committed_usd", 0.0))),
			"MANIFEST LOCKED (SOL 480)" if locked_s else ("OPEN (%d sols to lock)" % int(man_s.get("sols_until_lock", 479))),
			ordered_arr.size(),
			"ACHIEVED" if bool(sim.economy.first_sprout_recorded) else "PENDING",
			"CERTIFIED" if sim.economy.is_unlock_active("tessa_leachate_certified") else "PENDING",
		]
		return {
			"header": header,
			"badge": "SHIP-06 · %.1f/%.0f KG" % [float(man_s.get("used_kg", 0.0)), float(man_s.get("max_kg", 120.0))],
			"tabs": tabs_strip,
			"title": "SHIP-06 Manifest & 26-Month Synodic Calendar",
			"subtitle": "Sol %d / 668  ·  %s" % [cur_sol_s, "MANIFEST LOCKED" if locked_s else ("%d sols until Sol 480 Lock" % int(man_s.get("sols_until_lock", 479)))],
			"body": body_s,
			"footer": footer,
		}

	if _pc_tab == "log":
		var all_entries: Array[Dictionary] = sim.get_sample_log(true)
		var filtered: Array[Dictionary] = []
		for e in all_entries:
			if _pc_log_filter == "all" or String(e.get("kind", "")) == _pc_log_filter:
				filtered.append(e)
		var filter_names := {
			"all": "All Events",
			"probe_sample": "Probe Samples",
			"ion_assay": "Ion Assays",
			"titration": "Titrations",
			"calibration": "Calibrations",
			"harvest": "Harvests",
		}
		var lines: PackedStringArray = []
		var max_show := mini(7, filtered.size())
		for i in range(max_show):
			var e: Dictionary = filtered[i]
			var ekind := String(e.get("kind", ""))
			var tag := String(_sample_log_tag_info(ekind)["tag"])
			var st_txt := String(e.get("station", ""))
			if ekind == "ion_assay" and e.has("crop_key"):
				st_txt = "%s (%s)" % [st_txt, String(e.get("crop_key", "")).capitalize()]
			lines.append("%s %s · %s — %s" % [
				tag, String(e.get("clock", "")), st_txt, String(e.get("summary", ""))
			])
		if lines.is_empty():
			lines.append("No logged lab entries yet — dip your handheld probe, run an Ion Assay, dose nutrients/pH, calibrate, or weigh a harvest.")
		return {
			"header": header,
			"badge": "LOG · %d ENTRIES" % filtered.size(),
			"tabs": tabs_strip,
			"title": "Sample & Experiment Log",
			"subtitle": "Filter: %s  ·  Showing %d of %d recorded entries (newest first)" % [
				String(filter_names.get(_pc_log_filter, "All Events")), max_show, filtered.size()
			],
			"body": "\n".join(lines),
			"footer": footer,
		}

	if _pc_tab == "inventory":
		var nft_ch_n := 0
		for cid: String in sim.channels:
			if not bool(sim.channels[cid].get("is_dwc", false)):
				nft_ch_n += 1
		var res_n := 0
		for rid: String in sim.reservoirs:
			if not bool(sim.reservoirs[rid].get("is_dwc", false)):
				res_n += 1
		var j_a: Dictionary = sim.jugs["part_a"]
		var j_b: Dictionary = sim.jugs["part_b"]
		var j_dn: Dictionary = sim.jugs["ph_down"]
		var j_up: Dictionary = sim.jugs["ph_up"]
		var body_inv := "Stock Jugs: Part A %.0f mL · Part B %.0f mL · pH-Down %.0f mL · pH-Up %.0f mL\nRockwool: %d Sterile · %d Used · %d Reserve Packs (%d reclaimed)\nHardware: %d Racks · %d NFT Channels · %d Reservoirs · %d DWC Units · %d Trays · %d LEDs\nHarvest Totals: Lettuce %.0f g · Dwarf Tomato %.0f g · Norland Potato %.0f g" % [
			float(j_a["remaining_ml"]), float(j_b["remaining_ml"]), float(j_dn["remaining_ml"]), float(j_up["remaining_ml"]),
			sim.sterile_rockwool_plugs, sim.used_rockwool_plugs, sim.rockwool_reserve_packs, sim.total_plugs_autoclaved,
			sim.racks.size(), nft_ch_n, res_n, sim.dwc_units.size(), sim.germination_baths.size(), sim.lights.size(),
			float(sim.harvest_by_crop.get("lettuce", 0.0)),
			float(sim.harvest_by_crop.get("tomato", 0.0)),
			float(sim.harvest_by_crop.get("potato", 0.0)),
		]
		return {
			"header": header,
			"badge": "INVENTORY · " + clock_str,
			"tabs": tabs_strip,
			"title": "Lab Inventory & Harvest Ledger",
			"subtitle": "Active Living Crops: %d  ·  Total Harvested: %.1f g (%d weighed)" % [sim.plants.size(), sim.total_harvest_fresh_g, sim.total_harvest_count],
			"body": body_inv,
			"footer": footer,
		}

	if _pc_tab == "utilities":
		var u: Dictionary = sim.get_utility_consumption_report()
		var body_u := "POWER: Instant %.1f W  ·  24h Duty Avg %.1f W\nProjected: %.3f kWh/hr  ·  %.2f kWh/day  ·  %.1f kWh/wk  ·  %.1f kWh/mo\nEnergy Used: 1h %.2f · 24h %.2f · 7d %.2f · 30d %.2f · Total %.2f kWh\nWATER Drawn: 1h %.1f · 24h %.1f · 7d %.1f · 30d %.1f · Total %.1f L\nTranspired: %.2f L  ·  Drained/Flushed: %.2f L" % [
			float(u["current_power_w"]), float(u["average_power_w"]),
			float(u["projected_kwh_per_hour"]), float(u["projected_kwh_per_day"]),
			float(u["projected_kwh_per_week"]), float(u["projected_kwh_per_month"]),
			float(u["energy_1h"]), float(u["energy_24h"]), float(u["energy_7d"]), float(u["energy_30d"]), float(u["energy_total"]),
			float(u["water_1h"]), float(u["water_24h"]), float(u["water_7d"]), float(u["water_30d"]), float(u["water_total"]),
			float(u["transpired_total_l"]), float(u["dumped_total_l"]),
		]
		return {
			"header": header,
			"badge": "UTILITIES · " + clock_str,
			"tabs": tabs_strip,
			"title": "Utilities & Consumption Telemetry",
			"subtitle": "Runtime: %.1f h  ·  Breaker: %.1f W  ·  Water Ledger: %.1f L" % [float(u["elapsed_hours"]), float(u["current_power_w"]), float(u["water_total"])],
			"body": body_u,
			"footer": footer,
		}

	if _pc_tab == "reference":
		var ref: Dictionary = sim.get_crop_reference(_pc_ref_crop)
		var sub_ref := "EC %.1f–%.1f dS/m  ·  pH %.1f–%.1f  ·  PPFD %.0f–%.0f µmol/m²/s  ·  Photoperiod %.0f–%.0f h" % [
			float(ref["ec_min"]), float(ref["ec_max"]),
			float(ref["ph_min"]), float(ref["ph_max"]),
			float(ref["ppfd_min"]), float(ref["ppfd_max"]),
			float(ref["photoperiod_min_h"]), float(ref["photoperiod_max_h"]),
		]
		var body_ref := "VPD: %.2f–%.2f kPa  ·  Temp: %.0f–%.0f °C  ·  Cycle: %d–%d days\nExpected Yield: %s\nHardware: %s\nProfile: %s" % [
			float(ref["vpd_min_kpa"]), float(ref["vpd_max_kpa"]),
			float(ref["temp_min_c"]), float(ref["temp_max_c"]),
			int(ref["cycle_days_min"]), int(ref["cycle_days_max"]),
			String(ref["expected_yield_g"]),
			String(ref["recommended_hardware"]),
			String(ref["notes"]),
		]
		return {
			"header": header,
			"badge": "REFERENCE · " + String(ref["short_name"]).to_upper(),
			"tabs": tabs_strip,
			"title": "Crop Reference · %s (%s)" % [String(ref["cultivar"]), String(ref["scientific_name"])],
			"subtitle": sub_ref,
			"body": body_ref,
			"footer": footer,
		}

	if _pc_tab == "ops":
		var body_ops := "Clock Status: %s  (%s)\nH2 Lab HVAC: %.1f °C  ·  RH %.0f%%  ·  VPD %.2f kPa\nCanopy Airflow: %.2f m/s  ·  Cabin CO₂: %.0f ppm\nActive Breaker Draw: %.1f W  ·  Cumulative Energy: %.2f kWh" % [
			clock_str, _format_speed_badge(),
			sim.cabin_temp_c, sim.cabin_rh * 100.0, sim.compute_vpd_kpa(),
			sim.canopy_airflow_m_s, sim.cabin_co2_ppm,
			sim.current_power_w, sim.total_energy_kwh,
		]
		return {
			"header": header,
			"badge": "LAB OPS · " + _format_speed_badge(),
			"tabs": tabs_strip,
			"title": "Lab Operations · MarsClock & H2 HVAC",
			"subtitle": "Temp %.1f °C · RH %.0f%% · VPD %.2f kPa · CO₂ %.0f ppm" % [
				sim.cabin_temp_c, sim.cabin_rh * 100.0, sim.compute_vpd_kpa(), sim.cabin_co2_ppm
			],
			"body": body_ops,
			"footer": footer,
		}

	# Default tab: "sops" -> Active TIST Standard Operating Procedure sheet!
	var idx := clampi(_selected_sop_idx, 0, maxi(0, sim.protocols.size() - 1))
	if sim.protocols.is_empty():
		return {"header": header, "badge": clock_str, "tabs": tabs_strip, "title": "TIST Lab Workstation", "subtitle": "", "body": "Ready.", "footer": footer}
	var sop: Dictionary = sim.protocols[idx]
	var lines: PackedStringArray = []
	var step_num := 1
	for st: Dictionary in sop["steps"]:
		var mark := "[PASS]" if bool(st["done"]) else "[    ]"
		lines.append("%s %d. %s" % [mark, step_num, String(st["text"])])
		step_num += 1
	return {
		"header": header,
		"badge": "COMPLETE" if bool(sop["complete"]) else ("%s · ACTIVE" % String(sop["id"])),
		"tabs": tabs_strip,
		"title": String(sop["title"]),
		"subtitle": String(sop.get("bench_spec", "")),
		"body": "\n".join(lines),
		"footer": footer,
	}


func get_last_viewed_summary() -> Dictionary:
	return get_pc_screen_state()


func _format_reservoir_summary(rr: Dictionary) -> String:
	var lvl := sim.describe_water_level_visual(rr)
	if bool(rr.get("has_manual_reading", false)):
		return "%s · %s · Last (%s): EC %.2f / pH %.2f" % [
			rr["label"], lvl, String(rr["last_measured_clock"]),
			float(rr["last_measured_ec"]), float(rr["last_measured_ph"])
		]
	return "%s · %s · Unmeasured" % [rr["label"], lvl]


# ==============================================================================
# MODAL INSPECTOR BUILDERS (PERSISTENT BUTTONS + IN-PLACE LABEL UPDATES)
# ==============================================================================

func _clear_modal_body() -> void:
	_modal_refresh_fn = Callable()
	_pc_econ_strip_refresh_fn = Callable()
	_tutorial_btns.clear()
	for c in _modal_body.get_children():
		_modal_body.remove_child(c)
		c.queue_free()


func _add_section(title: String, parent: Control = null) -> Label:
	var l := Label.new()
	l.text = title
	l.add_theme_font_size_override("font_size", 14)
	l.add_theme_color_override("font_color", Color(0.58, 0.86, 0.96))
	(parent if parent != null else _modal_body).add_child(l)
	return l


func _add_info(text: String, col: Color = Color(0.86, 0.90, 0.92), parent: Control = null) -> Label:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", 13)
	l.add_theme_color_override("font_color", col)
	(parent if parent != null else _modal_body).add_child(l)
	return l


func _add_btn_row(items: Array, parent: Control = null) -> Array[Button]:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	(parent if parent != null else _modal_body).add_child(h)
	var btns: Array[Button] = []
	for item in items:
		var b := Button.new()
		b.text = String(item[0])
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.focus_mode = Control.FOCUS_NONE
		var cb: Callable = item[1]
		b.pressed.connect(cb)
		h.add_child(b)
		btns.append(b)
	return btns


func _rebuild_modal_contents() -> void:
	_clear_modal_body()
	match _modal_kind:
		"build_catalog":
			_build_catalog_modal()
		"lab_pc":
			_build_lab_pc_modal()
		"ion_photometer":
			_build_ion_photometer_modal()
		"dwc_unit":
			_build_dwc_unit_modal()
		"water_tap":
			_build_water_tap_modal()
		"reservoir":
			_build_reservoir_modal()
		"site":
			_build_channel_site_modal()
		"light":
			_build_light_modal()
		"prep_bench":
			_build_prep_bench_modal()
		"germination_bath":
			_build_germination_bath_modal()
		"autoclave":
			_build_autoclave_modal()
		"rack":
			_build_rack_modal()
		"lab_control":
			_build_lab_control_modal()
	if not _tutorial_highlight_keys.is_empty():
		_sync_tutorial_button_highlights()


# ==============================================================================
# PROCEDURAL HARDWARE THUMBNAIL GENERATOR & LANDSCAPE BUILD MENU
# ==============================================================================

func _img_fill_rect(img: Image, x0: int, y0: int, w: int, h: int, col: Color) -> void:
	var iw := img.get_width()
	var ih := img.get_height()
	for y in range(maxi(0, y0), mini(ih, y0 + h)):
		for x in range(maxi(0, x0), mini(iw, x0 + w)):
			if col.a >= 0.99:
				img.set_pixel(x, y, col)
			else:
				img.set_pixel(x, y, img.get_pixel(x, y).blend(col))


func _img_stroke_rect(img: Image, x0: int, y0: int, w: int, h: int, col: Color, t: int = 1) -> void:
	_img_fill_rect(img, x0, y0, w, t, col)
	_img_fill_rect(img, x0, y0 + h - t, w, t, col)
	_img_fill_rect(img, x0, y0, t, h, col)
	_img_fill_rect(img, x0 + w - t, y0, t, h, col)


func _img_fill_circle(img: Image, cx: int, cy: int, r: int, col: Color) -> void:
	var iw := img.get_width()
	var ih := img.get_height()
	var r2 := r * r
	for y in range(maxi(0, cy - r), mini(ih, cy + r + 1)):
		var dy := y - cy
		for x in range(maxi(0, cx - r), mini(iw, cx + r + 1)):
			var dx := x - cx
			if dx * dx + dy * dy <= r2:
				if col.a >= 0.99:
					img.set_pixel(x, y, col)
				else:
					img.set_pixel(x, y, img.get_pixel(x, y).blend(col))


func _img_draw_thick_line(img: Image, x0: int, y0: int, x1: int, y1: int, r: int, col: Color) -> void:
	var steps := maxi(absi(x1 - x0), absi(y1 - y0))
	if steps == 0:
		_img_fill_circle(img, x0, y0, r, col)
		return
	for i in range(steps + 1):
		var t := float(i) / float(steps)
		var px := int(round(lerpf(float(x0), float(x1), t)))
		var py := int(round(lerpf(float(y0), float(y1), t)))
		_img_fill_circle(img, px, py, r, col)


func _get_build_icon(tool_id: int) -> ImageTexture:
	if _build_icon_cache.has(tool_id):
		return _build_icon_cache[tool_id]
	var w := 96
	var h := 72
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.075, 0.115, 0.145, 1.0))
	# Subtle technical blueprint grid
	var grid_col := Color(0.14, 0.22, 0.28, 0.55)
	for gx in range(16, w, 16):
		_img_fill_rect(img, gx, 0, 1, h, grid_col)
	for gy in range(16, h, 16):
		_img_fill_rect(img, 0, gy, w, 1, grid_col)
	_img_stroke_rect(img, 0, 0, w, h, Color(0.26, 0.48, 0.58, 0.75), 1)

	var alu := Color(0.76, 0.82, 0.88)
	var steel := Color(0.55, 0.62, 0.68)
	var pvc := Color(0.92, 0.95, 0.96)
	var water := Color(0.24, 0.78, 0.96)
	var led_warm := Color(1.0, 0.90, 0.66)
	var led_cone := Color(1.0, 0.92, 0.70, 0.18)
	var leaf := Color(0.32, 0.80, 0.34)
	var dark_tank := Color(0.22, 0.27, 0.33)
	var teal_lid := Color(0.20, 0.54, 0.64)
	var amber := Color(0.96, 0.68, 0.18)

	match tool_id:
		1:
			# 2-Tier NFT Rack + 30L Bench Sump
			_img_fill_rect(img, 18, 8, 4, 56, alu)
			_img_fill_rect(img, 74, 8, 4, 56, alu)
			_img_fill_rect(img, 18, 9, 60, 3, alu)
			# Upper Tier 2 shelf + LED glow
			_img_fill_rect(img, 24, 15, 48, 3, led_warm)
			_img_fill_rect(img, 24, 18, 48, 8, led_cone)
			_img_fill_rect(img, 21, 27, 54, 5, pvc)
			# Lower Tier 1 shelf + LED glow + sprouts
			_img_fill_rect(img, 24, 34, 48, 3, led_warm)
			_img_fill_rect(img, 24, 37, 48, 7, led_cone)
			_img_fill_rect(img, 21, 45, 54, 5, pvc)
			for lx in [29, 41, 53, 65]:
				_img_fill_circle(img, lx, 43, 3, leaf)
			# 30L Bench Sump underneath with cyan water meter
			_img_fill_rect(img, 18, 61, 60, 3, steel)
			_img_fill_rect(img, 27, 51, 34, 11, dark_tank)
			_img_fill_rect(img, 26, 50, 36, 3, teal_lid)
			_img_fill_rect(img, 48, 53, 4, 8, water)
		2:
			# 1-Tier NFT Trial Bench (5-4-5, 14 sites) + 20L Eco Sump (1.8 L/min · 9 W)
			_img_fill_rect(img, 18, 14, 4, 50, alu)
			_img_fill_rect(img, 74, 14, 4, 50, alu)
			_img_fill_rect(img, 18, 15, 60, 3, alu)
			_img_fill_rect(img, 24, 22, 48, 3, led_warm)
			_img_fill_rect(img, 24, 25, 48, 10, led_cone)
			_img_fill_rect(img, 21, 38, 54, 5, pvc)
			for lx in [27, 37, 48, 59, 69]:
				_img_fill_circle(img, lx, 36, 3, leaf)
			# 20L Eco Sump below with sage-teal lid & front cyan water meter
			_img_fill_rect(img, 18, 61, 60, 3, steel)
			_img_fill_rect(img, 29, 52, 30, 10, dark_tank)
			_img_fill_rect(img, 28, 51, 32, 3, Color(0.18, 0.56, 0.44))
			_img_fill_rect(img, 48, 54, 4, 7, water)
		3:
			# Standalone 10L Carboy Loop + External Mag-Drive Pump
			_img_fill_rect(img, 26, 24, 28, 36, Color(0.88, 0.87, 0.82))
			_img_fill_rect(img, 31, 18, 18, 7, Color(0.84, 0.83, 0.78))
			_img_fill_rect(img, 34, 13, 12, 6, teal_lid)
			_img_fill_rect(img, 38, 28, 5, 28, water)
			_img_stroke_rect(img, 37, 27, 7, 30, steel, 1)
			# Side circulation pump
			_img_fill_rect(img, 58, 46, 16, 12, dark_tank)
			_img_fill_circle(img, 66, 48, 2, Color(0.24, 0.96, 0.50))
			_img_fill_rect(img, 54, 51, 5, 3, steel)
		8:
			# 20L Aerated DWC Bucket + Overhead LED
			_img_fill_rect(img, 30, 10, 3, 54, alu)
			_img_fill_rect(img, 63, 10, 3, 54, alu)
			_img_fill_rect(img, 30, 10, 36, 3, alu)
			_img_fill_rect(img, 34, 16, 28, 3, led_warm)
			_img_fill_rect(img, 34, 19, 28, 14, led_cone)
			# Dark bucket + teal lid + upper basket plant + amber rim mark
			_img_fill_rect(img, 34, 38, 28, 25, dark_tank)
			_img_fill_rect(img, 32, 35, 32, 4, teal_lid)
			_img_fill_rect(img, 46, 40, 4, 20, water)
			_img_fill_rect(img, 44, 46, 8, 2, amber)
			_img_fill_circle(img, 48, 31, 5, leaf)
			_img_fill_circle(img, 43, 33, 3, leaf)
			_img_fill_circle(img, 53, 33, 3, leaf)
		10:
			# 40L Dual-Site DWC Tub + Wide Overhead LED
			_img_fill_rect(img, 16, 10, 3, 54, alu)
			_img_fill_rect(img, 77, 10, 3, 54, alu)
			_img_fill_rect(img, 16, 10, 64, 3, alu)
			_img_fill_rect(img, 20, 16, 56, 3, led_warm)
			_img_fill_rect(img, 20, 19, 56, 14, led_cone)
			# Wide dark dual tub + 2 plants + amber sight-glass ring
			_img_fill_rect(img, 20, 38, 56, 25, dark_tank)
			_img_fill_rect(img, 18, 35, 60, 4, teal_lid)
			_img_fill_rect(img, 46, 40, 4, 20, water)
			_img_fill_rect(img, 44, 46, 8, 2, amber)
			for px in [33, 63]:
				_img_fill_circle(img, px, 31, 5, leaf)
				_img_fill_circle(img, px - 5, 33, 3, leaf)
				_img_fill_circle(img, px + 5, 33, 3, leaf)
		7:
			# 15-Cell Mini-DWC Germination Tray on folding stand
			_img_fill_rect(img, 24, 40, 3, 24, steel)
			_img_fill_rect(img, 69, 40, 3, 24, steel)
			_img_fill_rect(img, 24, 54, 48, 2, steel)
			# Translucent water bath tub + propagation LED bar
			_img_fill_rect(img, 22, 31, 52, 11, Color(0.24, 0.62, 0.80))
			_img_stroke_rect(img, 22, 31, 52, 11, Color(0.75, 0.90, 0.96), 1)
			_img_fill_rect(img, 24, 30, 48, 3, dark_tank)
			for sx in [29, 38, 47, 56, 65]:
				_img_fill_circle(img, sx, 28, 2, leaf)
			_img_fill_rect(img, 24, 16, 2, 15, alu)
			_img_fill_rect(img, 70, 16, 2, 15, alu)
			_img_fill_rect(img, 22, 15, 52, 3, led_warm)
			_img_fill_rect(img, 24, 18, 48, 10, led_cone)
		4:
			# 110mm NFT Grow Channel
			_img_fill_rect(img, 10, 34, 76, 12, pvc)
			_img_fill_rect(img, 8, 33, 5, 14, dark_tank)
			_img_fill_rect(img, 83, 33, 5, 14, dark_tank)
			for sx in [20, 34, 48, 62, 76]:
				_img_fill_rect(img, sx - 4, 31, 8, 4, Color(0.16, 0.18, 0.21))
				_img_fill_circle(img, sx, 27, 4, leaf)
			_img_fill_rect(img, 12, 46, 5, 10, steel)
			_img_fill_rect(img, 79, 46, 4, 8, water)
		5:
			# Dual Linear LED Grow-Light Rig
			_img_fill_rect(img, 24, 8, 2, 18, steel)
			_img_fill_rect(img, 70, 8, 2, 18, steel)
			_img_fill_rect(img, 38, 18, 20, 7, dark_tank)
			_img_fill_circle(img, 54, 21, 2, Color(0.24, 0.96, 0.50))
			_img_fill_rect(img, 14, 26, 68, 5, alu)
			_img_fill_rect(img, 16, 31, 64, 4, led_warm)
			_img_fill_rect(img, 18, 35, 60, 26, led_cone)
		6:
			# 4-Head Peristaltic Dosing Controller
			_img_fill_rect(img, 12, 18, 72, 26, dark_tank)
			_img_stroke_rect(img, 12, 18, 72, 26, alu, 2)
			var hcols := [
				Color(0.20, 0.76, 0.92),
				Color(0.95, 0.70, 0.22),
				Color(0.92, 0.30, 0.22),
				Color(0.68, 0.38, 0.88),
			]
			for hi in range(4):
				var cx := 24 + hi * 16
				_img_fill_circle(img, cx, 31, 6, Color(0.75, 0.84, 0.90))
				_img_fill_circle(img, cx, 31, 4, hcols[hi])
				_img_fill_rect(img, cx - 1, 38, 3, 24, hcols[hi])
			_img_fill_circle(img, 78, 22, 2, Color(0.24, 0.96, 0.52))
		9:
			# Remove / Decommission Hardware (Red X)
			var red := Color(0.94, 0.30, 0.26)
			_img_stroke_rect(img, 14, 10, 68, 52, Color(0.70, 0.26, 0.24, 0.70), 2)
			_img_draw_thick_line(img, 28, 18, 68, 54, 3, red)
			_img_draw_thick_line(img, 68, 18, 28, 54, 3, red)
		11:
			# Nadya CNC 3-Tier Fixed-LED Stacked NFT Rack (45 sites + 45L Sump + amber CNC brackets)
			_img_fill_rect(img, 18, 6, 4, 60, alu)
			_img_fill_rect(img, 74, 6, 4, 60, alu)
			_img_fill_rect(img, 18, 6, 60, 3, amber)
			for ty in [16, 30, 44]:
				_img_fill_rect(img, 23, ty - 4, 50, 2, led_warm)
				_img_fill_rect(img, 21, ty, 54, 4, pvc)
				_img_fill_rect(img, 17, ty, 5, 4, amber)
				_img_fill_rect(img, 74, ty, 5, 4, amber)
				for sx in [28, 38, 48, 58, 68]:
					_img_fill_circle(img, sx, ty - 1, 2, leaf)
			_img_fill_rect(img, 24, 53, 44, 12, dark_tank)
			_img_fill_rect(img, 26, 56, 34, 7, water)

	var tex := ImageTexture.create_from_image(img)
	_build_icon_cache[tool_id] = tex
	return tex


func _build_catalog_modal() -> void:
	_modal_title.text = "Build Mode Catalog — Select Hardware"

	var pick := func(tool_id: int):
		close_modal()
		build_tool_selected.emit(tool_id)

	var default_hint := "Hover any module for specs · Left-Click places · [R] Rotate 90° · [G] Snap · [Right-Click] Return Here · [Esc] Exit"
	var hover_bar := _add_info(default_hint, Color(0.76, 0.94, 0.86))

	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 8)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(grid)

	var card_style := _make_panel_style(Color(0.08, 0.12, 0.16, 0.92), Color(0.28, 0.52, 0.62, 0.72))
	var card_hover := _make_panel_style(Color(0.11, 0.18, 0.22, 0.98), Color(0.42, 0.90, 0.72, 0.95))
	var card_pressed := _make_panel_style(Color(0.14, 0.24, 0.26, 0.98), Color(0.54, 0.98, 0.80, 1.0))
	var card_locked := _make_panel_style(Color(0.09, 0.10, 0.12, 0.84), Color(0.38, 0.34, 0.30, 0.65))

	var r3_unlocked := bool(sim.earth_mode) or sim.economy == null or sim.economy.is_unlock_active("nadya_3tier_unlocked")
	var r3_desc := "Nadya CNC 3-Tier · 45 sites (3×15) · 45L sump · 3 fixed-height slim LEDs (594 W, -35% lease/kg)." if r3_unlocked else "LOCKED — Unlock via Nadya Koroleva (H1 Shop · 65 Goodwill) for 45-slot CNC 3-Tier Stacked LED Rack ($19,500)."

	var catalog_items := [
		["2-Tier NFT Rack", "1.50×0.76 m · 2× 5-4-5 (28 sites) · 30L bench sump w/ 3.6 L/min (18 W) pump · Tier 1 220W LED included.", 1, false],
		["1-Tier NFT Bench", "1.50×0.76 m · 5-4-5 (14 sites) · Low-power 20L eco sump w/ 1.8 L/min (9 W) pump · Half the pump wattage.", 2, false],
		["3-Tier Stacked Rack" if r3_unlocked else "3-Tier Rack [Locked]", r3_desc, 11, not r3_unlocked],
		["10L Carboy Loop", "Standalone 10L secondary reservoir for split A/B chemistry trials.", 3, false],
		["20L DWC Bucket", "1 upper basket + air-stone pump + 110W overhead LED · 14 L upper rim line.", 8, false],
		["40L Dual DWC Tub", "2 upper baskets + dual air-stones + 190W overhead LED · 28 L upper rim line.", 10, false],
		["Germination Tray", "15-cell aerated Mini-DWC tray · Snaps to open rack tiers or deploys its own floor stand.", 7, false],
		["NFT Channel", "Aim at Rack · Mounts the next open 110 mm NFT gully lane on a rack tier.", 4, false],
		["Dual LED Rig", "Aim at Rack · Hangs a 220W height-adjustable linear LED rig on the next unlit tier.", 5, false],
		["4-Head Doser", "Aim at Rack, Sump, or DWC · Bolts on a programmable 4-head peristaltic dosing controller.", 6, false],
		["Remove Module", "Aim at Hardware · Decommissions racks, DWC units, reservoirs, channels, LEDs, or trays.", 9, false],
	]

	for item in catalog_items:
		var short_name := String(item[0])
		var desc := String(item[1])
		var tid := int(item[2])
		var is_locked := bool(item[3])
		var btn := Button.new()
		btn.name = "BuildCard_%d" % tid
		btn.text = short_name
		btn.icon = _get_build_icon(tid)
		btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		btn.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		btn.tooltip_text = desc
		btn.disabled = is_locked
		btn.custom_minimum_size = Vector2(180, 108)
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.focus_mode = Control.FOCUS_NONE
		btn.add_theme_font_size_override("font_size", 13)
		btn.add_theme_color_override("font_color", Color(0.92, 0.96, 0.98))
		btn.add_theme_stylebox_override("normal", card_locked if is_locked else card_style)
		btn.add_theme_stylebox_override("disabled", card_locked)
		btn.add_theme_stylebox_override("hover", card_hover)
		btn.add_theme_stylebox_override("pressed", card_pressed)
		btn.pressed.connect(func(): pick.call(tid))
		btn.mouse_entered.connect(func():
			hover_bar.text = "%s — %s" % [short_name, desc]
			hover_bar.add_theme_color_override("font_color", Color(0.98, 0.64, 0.42) if is_locked else Color(0.96, 0.92, 0.62))
		)
		btn.mouse_exited.connect(func():
			hover_bar.text = default_hint
			hover_bar.add_theme_color_override("font_color", Color(0.76, 0.94, 0.86))
		)
		grid.add_child(btn)


# ==============================================================================
# FULL-SCREEN LAB WORKSTATION PC OS (5 TABS + 1:1 DESK MONITOR MIRROR)
# ==============================================================================

func _make_pc_card(parent: Control, bg: Color = Color(0.065, 0.10, 0.135, 0.92), border: Color = Color(0.24, 0.50, 0.62, 0.70)) -> VBoxContainer:
	var pc := PanelContainer.new()
	pc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pc.add_theme_stylebox_override("panel", _make_panel_style(bg, border))
	parent.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	pc.add_child(vb)
	return vb


func _build_lab_pc_modal() -> void:
	_modal_title.text = "TIST · Martian Agronomy Workstation OS"

	var econ_active := _is_mars_economy_active()
	var inbox_tab_btn: Button = null

	# Live Economy Telemetry Strip (always visible at top of Lab PC OS in Mars mode)
	if econ_active:
		var strip_panel := PanelContainer.new()
		strip_panel.name = "LiveEconomyStrip"
		strip_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		strip_panel.add_theme_stylebox_override("panel", _make_panel_style(Color(0.055, 0.095, 0.130, 0.96), Color(0.32, 0.72, 0.84, 0.82)))
		_modal_body.add_child(strip_panel)

		var strip_row := HBoxContainer.new()
		strip_row.add_theme_constant_override("separation", 14)
		strip_panel.add_child(strip_row)

		var cash_lbl := Label.new()
		cash_lbl.name = "StripCashLabel"
		cash_lbl.add_theme_font_size_override("font_size", 14)
		strip_row.add_child(cash_lbl)

		var cogs_col := VBoxContainer.new()
		cogs_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cogs_col.add_theme_constant_override("separation", 3)
		strip_row.add_child(cogs_col)

		var cogs_lbl := Label.new()
		cogs_lbl.name = "StripCogsLabel"
		cogs_lbl.add_theme_font_size_override("font_size", 13)
		cogs_col.add_child(cogs_lbl)

		var cogs_bar := ProgressBar.new()
		cogs_bar.name = "StripCogsBar"
		cogs_bar.min_value = 0.0
		cogs_bar.max_value = 100.0
		cogs_bar.show_percentage = false
		cogs_bar.custom_minimum_size = Vector2(200, 10)
		var cb_bg := StyleBoxFlat.new()
		cb_bg.bg_color = Color(0.10, 0.14, 0.19, 0.95)
		cb_bg.set_corner_radius_all(4)
		cogs_bar.add_theme_stylebox_override("background", cb_bg)
		var cb_fill := StyleBoxFlat.new()
		cb_fill.bg_color = Color(0.94, 0.64, 0.26, 1.0)
		cb_fill.set_corner_radius_all(4)
		cogs_bar.add_theme_stylebox_override("fill", cb_fill)
		cogs_col.add_child(cogs_bar)

		var grant_lbl := Label.new()
		grant_lbl.name = "StripGrantLabel"
		grant_lbl.add_theme_font_size_override("font_size", 12)
		strip_row.add_child(grant_lbl)

		var pc_weather_panel := PanelContainer.new()
		pc_weather_panel.name = "StripWeatherPill"
		var pc_weather_lbl := Label.new()
		pc_weather_lbl.name = "StripWeatherLabel"
		pc_weather_lbl.add_theme_font_size_override("font_size", 12)
		pc_weather_panel.add_child(pc_weather_lbl)
		strip_row.add_child(pc_weather_panel)

		var inbox_badge_btn := Button.new()
		inbox_badge_btn.name = "StripInboxBadgeBtn"
		inbox_badge_btn.focus_mode = Control.FOCUS_NONE
		inbox_badge_btn.custom_minimum_size = Vector2(126, 30)
		inbox_badge_btn.add_theme_font_size_override("font_size", 12)
		inbox_badge_btn.pressed.connect(func(): set_pc_tab("inbox"))
		strip_row.add_child(inbox_badge_btn)

		var unread_style := _make_panel_style(Color(0.36, 0.22, 0.08, 0.96), Color(0.98, 0.76, 0.34, 0.95))
		var read_style := _make_panel_style(Color(0.08, 0.14, 0.19, 0.92), Color(0.28, 0.54, 0.66, 0.78))

		var update_strip := func():
			if not _is_mars_economy_active():
				return
			var fin: Dictionary = sim.economy.get_financial_summary()
			var cogs: Dictionary = fin.get("cogs", {})
			var cash := float(fin.get("cash_balance", 0.0))
			cash_lbl.text = "Cash: %s" % _fmt_usd(cash)
			cash_lbl.add_theme_color_override("font_color", Color(0.98, 0.44, 0.38) if cash < 0.0 else Color(0.46, 0.96, 0.68))

			var total_kg := float(cogs.get("total_per_kg", 0.0))
			var bench := float(cogs.get("meridian_benchmark", 9583.0))
			var beats := bool(cogs.get("beats_meridian", false))
			cogs_lbl.text = "Projected Lettuce COGS: %s/kg vs. Meridian %s/kg%s" % [
				_fmt_usd(total_kg), _fmt_usd(bench),
				"  [BEATING MERIDIAN!]" if beats else ""
			]
			cogs_lbl.add_theme_color_override("font_color", Color(0.46, 0.98, 0.66) if beats else Color(0.98, 0.84, 0.48))
			var eff_pct := clampf((bench / maxf(1.0, total_kg)) * 100.0, 6.0, 100.0)
			cogs_bar.value = eff_pct
			cb_fill.bg_color = Color(0.30, 0.88, 0.56, 1.0) if beats else Color(0.92, 0.60, 0.24, 1.0)

			if bool(fin.get("insolvency_warning_active", false)):
				grant_lbl.text = "INSOLVENCY WARNING (< -$100k)"
				grant_lbl.add_theme_color_override("font_color", Color(1.0, 0.40, 0.36))
			elif bool(fin.get("subsidy_active", true)):
				var rem_s := int(cogs.get("subsidy_sols_remaining", 0))
				grant_lbl.text = "TIST Grant: Sols 1–60 (%d sols left)" % rem_s
				grant_lbl.add_theme_color_override("font_color", Color(0.58, 0.88, 0.98))
			else:
				grant_lbl.text = "Live Meridian Billing Active"
				grant_lbl.add_theme_color_override("font_color", Color(0.96, 0.72, 0.40))

			var unread := int(fin.get("unread_inbox", 0))
			var wb := _format_weather_badge(fin.get("weather", sim.economy.get_weather_state()))
			pc_weather_lbl.text = String(wb["text"])
			pc_weather_lbl.add_theme_color_override("font_color", wb["fg"])
			pc_weather_panel.add_theme_stylebox_override("panel", _make_panel_style(wb["bg"], wb["border"]))
			inbox_badge_btn.text = ("Inbox (%d unread)" % unread) if unread > 0 else "Inbox (0 unread)"
			inbox_badge_btn.add_theme_stylebox_override("normal", unread_style if unread > 0 else read_style)
			inbox_badge_btn.add_theme_color_override("font_color", Color(1.0, 0.95, 0.80) if unread > 0 else Color(0.76, 0.88, 0.94))
			if inbox_tab_btn != null and is_instance_valid(inbox_tab_btn):
				var base_t := ("Inbox (%d)" % unread) if unread > 0 else "Inbox"
				inbox_tab_btn.text = ("▸ " + base_t) if _pc_tab == "inbox" else base_t

		_pc_econ_strip_refresh_fn = update_strip
		update_strip.call()

		# Sol 1 EDL Transit-Crumbled Rockwool Notice (dismissible card inside Lab PC)
		if sim != null and sim.has_method("get_edl_transit_damage_report"):
			var edl: Dictionary = sim.get_edl_transit_damage_report()
			if bool(edl.get("affected", false)) and not bool(edl.get("acknowledged", false)):
				var edl_panel := PanelContainer.new()
				edl_panel.name = "EdlTransitBanner"
				edl_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				edl_panel.add_theme_stylebox_override("panel", _make_panel_style(Color(0.24, 0.13, 0.05, 0.96), Color(0.98, 0.70, 0.28, 0.94)))
				_modal_body.add_child(edl_panel)

				var edl_row := HBoxContainer.new()
				edl_row.add_theme_constant_override("separation", 12)
				edl_panel.add_child(edl_row)

				var edl_txt_col := VBoxContainer.new()
				edl_txt_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				edl_txt_col.add_theme_constant_override("separation", 3)
				edl_row.add_child(edl_txt_col)

				var lost_n := int(edl.get("crumbled_plugs_lost", 45))
				var total_n := int(edl.get("manifested_plugs", 90))
				var intact_n := int(edl.get("intact_starting_plugs", 45))
				var edl_title := Label.new()
				edl_title.text = "CARGO BAY 2 EDL VIBRATION FAULT — ROCKWOOL TRANSIT DAMAGE"
				edl_title.add_theme_font_size_override("font_size", 13)
				edl_title.add_theme_color_override("font_color", Color(1.0, 0.86, 0.52))
				edl_txt_col.add_child(edl_title)

				var edl_body := Label.new()
				edl_body.name = "EdlTransitBodyLabel"
				edl_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
				edl_body.text = "%d/%d Earth rockwool plugs crumbled in transit (%d intact plugs left). Partner with Kwame → Mei → Tessa for Martian Basalt Wool or requisition replacements on SHIP-06." % [
					lost_n, total_n, intact_n
				]
				edl_body.add_theme_font_size_override("font_size", 12)
				edl_body.add_theme_color_override("font_color", Color(0.98, 0.94, 0.84))
				edl_txt_col.add_child(edl_body)

				var ack_btn := Button.new()
				ack_btn.name = "AckEdlNoticeBtn"
				ack_btn.text = "Acknowledge"
				ack_btn.focus_mode = Control.FOCUS_NONE
				ack_btn.custom_minimum_size = Vector2(118, 34)
				ack_btn.size_flags_vertical = Control.SIZE_SHRINK_CENTER
				ack_btn.add_theme_stylebox_override("normal", _make_panel_style(Color(0.36, 0.22, 0.08, 0.98), Color(1.0, 0.80, 0.36, 0.96)))
				ack_btn.add_theme_color_override("font_color", Color(1.0, 0.96, 0.86))
				var on_ack_edl := func():
					if sim != null and sim.has_method("acknowledge_edl_transit_notice"):
						sim.acknowledge_edl_transit_notice()
					_play_sfx("sfx_ui_beep_ok")
					edl_panel.visible = false
					refresh_edl_hud_notice()
					station_viewed.emit("lab_pc", _pc_tab, -1, _selected_sop_idx)
				ack_btn.pressed.connect(on_ack_edl)
				edl_row.add_child(ack_btn)
	else:
		_add_info("Earth TIST Training Bay — Mars Outpost Economy & DTN Inbox Activate Upon Arrival (Sol 1).", Color(0.68, 0.86, 0.94))

	# Top Workstation OS Navigation Bar
	var os_tabs: Array = []
	if econ_active:
		var unread_init := int(sim.economy.get_unread_count())
		os_tabs.append(["inbox", ("Inbox (%d)" % unread_init) if unread_init > 0 else "Inbox"])
		os_tabs.append(["market", "Market & Econ"])
		os_tabs.append(["ship06", "SHIP-06 / Calendar"])
	os_tabs.append(["sops", "TIST Procedures"])
	os_tabs.append(["log", "Sample Log"])
	os_tabs.append(["inventory", "Inventory"])
	os_tabs.append(["utilities", "Utilities"])
	os_tabs.append(["reference", "Crop Reference"])
	os_tabs.append(["ops", "Lab Ops"])

	var tab_row := HBoxContainer.new()
	tab_row.add_theme_constant_override("separation", 5)
	_modal_body.add_child(tab_row)

	var active_tab_style := _make_panel_style(Color(0.12, 0.30, 0.38, 0.98), Color(0.45, 0.92, 0.98, 1.0))
	var idle_tab_style := _make_panel_style(Color(0.07, 0.11, 0.15, 0.92), Color(0.24, 0.44, 0.54, 0.72))
	var unread_tab_style := _make_panel_style(Color(0.28, 0.18, 0.07, 0.94), Color(0.95, 0.72, 0.30, 0.90))
	for t in os_tabs:
		var tkey := String(t[0])
		var tname := String(t[1])
		var b := Button.new()
		b.name = "PcTab_%s" % tkey
		b.text = ("▸ " + tname) if tkey == _pc_tab else tname
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", 13)
		var tab_sb := active_tab_style if tkey == _pc_tab else (unread_tab_style if (tkey == "inbox" and econ_active and int(sim.economy.get_unread_count()) > 0) else idle_tab_style)
		b.add_theme_stylebox_override("normal", tab_sb)
		b.pressed.connect(func(): set_pc_tab(tkey))
		tab_row.add_child(b)
		if tkey == "inbox":
			inbox_tab_btn = b

	_modal_body.add_child(HSeparator.new())

	match _pc_tab:
		"inbox":
			_build_pc_tab_inbox()
		"market":
			_build_pc_tab_market()
		"ship06":
			_build_pc_tab_ship06()
		"log":
			_build_pc_tab_log()
		"inventory":
			_build_pc_tab_inventory()
		"utilities":
			_build_pc_tab_utilities()
		"reference":
			_build_pc_tab_reference()
		"ops":
			_build_pc_tab_ops()
		_:
			_build_pc_tab_sops()


func _build_pc_tab_inbox() -> void:
	if not _is_mars_economy_active():
		_add_info("Mars Economy & DTN Outpost Inbox are active upon landing at Arcadia Planitia (Sol 1).", Color(0.80, 0.90, 0.96))
		return

	var msgs: Array[Dictionary] = sim.economy.get_inbox_messages(true)
	var unread_cnt := int(sim.economy.get_unread_count())
	_add_info("Outpost DTN & Inter-Hab Mail — %d unread of %d total dispatches. Select a dispatch on the left to read and respond." % [unread_cnt, msgs.size()], Color(0.72, 0.90, 0.96))

	var split := HBoxContainer.new()
	split.add_theme_constant_override("separation", 12)
	split.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(split)

	# Left Pane: Message List
	var left_card := _make_pc_card(split, Color(0.055, 0.085, 0.118, 0.95), Color(0.24, 0.50, 0.62, 0.72))
	left_card.size_flags_stretch_ratio = 0.38
	var left_parent := left_card.get_parent() as Control
	if left_parent != null:
		left_parent.size_flags_stretch_ratio = 0.38
		left_parent.custom_minimum_size = Vector2(310, 440)

	_add_section("Dispatches (%d)" % msgs.size(), left_card)
	var list_scroll := ScrollContainer.new()
	list_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	list_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left_card.add_child(list_scroll)

	var list_box := VBoxContainer.new()
	list_box.name = "InboxListBox"
	list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_box.add_theme_constant_override("separation", 6)
	list_scroll.add_child(list_box)

	var sel_style := _make_panel_style(Color(0.11, 0.26, 0.34, 0.98), Color(0.45, 0.92, 0.98, 1.0))
	var unread_style := _make_panel_style(Color(0.14, 0.13, 0.08, 0.95), Color(0.92, 0.70, 0.28, 0.88))
	var read_style := _make_panel_style(Color(0.07, 0.10, 0.14, 0.92), Color(0.22, 0.38, 0.48, 0.65))

	var selected_msg: Dictionary = {}
	for m: Dictionary in msgs:
		var mid := String(m.get("id", ""))
		var is_sel := (mid == _pc_inbox_selected_id)
		var is_read := bool(m.get("read", false))
		if is_sel:
			selected_msg = m
		var btn := Button.new()
		btn.name = "InboxMsg_%s" % mid
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		btn.focus_mode = Control.FOCUS_NONE
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var dot_prefix := "● " if not is_read else "  "
		var choice_tag := ""
		var ch_arr: Array = m.get("choices", [])
		if not ch_arr.is_empty():
			choice_tag = "  [DECISION]" if String(m.get("chosen_id", "")) == "" else "  [RESOLVED]"
		btn.text = "%sSol %d · %s%s\n%s" % [dot_prefix, int(m.get("sol", 1)), String(m.get("sender", "")), choice_tag, String(m.get("subject", ""))]
		btn.add_theme_font_size_override("font_size", 12)
		btn.add_theme_color_override("font_color", Color(1.0, 0.96, 0.84) if not is_read else Color(0.84, 0.90, 0.94))
		btn.add_theme_stylebox_override("normal", sel_style if is_sel else (unread_style if not is_read else read_style))
		var target_mid := mid
		btn.pressed.connect(func(): select_inbox_message(target_mid))
		list_box.add_child(btn)

	if msgs.is_empty():
		_add_info("No dispatches in inbox yet.", Color(0.76, 0.82, 0.86), list_box)

	# Right Pane: Reader & Interactive Choices
	var right_card := _make_pc_card(split, Color(0.06, 0.095, 0.132, 0.96), Color(0.28, 0.60, 0.74, 0.78))
	var right_parent := right_card.get_parent() as Control
	if right_parent != null:
		right_parent.size_flags_stretch_ratio = 0.62
		right_parent.custom_minimum_size = Vector2(460, 440)

	if selected_msg.is_empty():
		_add_section("Select a Dispatch", right_card)
		_add_info("Choose any message on the left to read the full transmission and log it as read.", Color(0.78, 0.86, 0.90), right_card)
	else:
		var subj_lbl := _add_section(String(selected_msg.get("subject", "")), right_card)
		subj_lbl.add_theme_font_size_override("font_size", 16)
		subj_lbl.add_theme_color_override("font_color", Color(0.95, 0.98, 1.0))
		_add_info("From: %s  (%s)  ·  Received Sol %d" % [
			String(selected_msg.get("sender", "")),
			String(selected_msg.get("sender_role", "")),
			int(selected_msg.get("sol", 1)),
		], Color(0.58, 0.86, 0.96), right_card)
		right_card.add_child(HSeparator.new())

		var body_lbl := _add_info(String(selected_msg.get("body", "")), Color(0.92, 0.94, 0.96), right_card)
		body_lbl.name = "InboxBodyLabel"
		body_lbl.add_theme_font_size_override("font_size", 14)

		var choices: Array = selected_msg.get("choices", [])
		if not choices.is_empty():
			right_card.add_child(HSeparator.new())
			var chosen_id := String(selected_msg.get("chosen_id", ""))
			if chosen_id == "":
				_add_section("Decision Required", right_card)
				var sel_mid := String(selected_msg.get("id", ""))
				for ch_v in choices:
					if not (ch_v is Dictionary):
						continue
					var ch_d := ch_v as Dictionary
					var cid := String(ch_d.get("id", ""))
					var clbl := String(ch_d.get("label", cid))
					var cbtn := Button.new()
					cbtn.name = "InboxChoice_%s" % cid
					cbtn.text = clbl
					cbtn.focus_mode = Control.FOCUS_NONE
					cbtn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
					cbtn.custom_minimum_size = Vector2(0, 38)
					cbtn.add_theme_font_size_override("font_size", 13)
					cbtn.add_theme_stylebox_override("normal", _make_panel_style(Color(0.10, 0.28, 0.24, 0.96), Color(0.42, 0.90, 0.72, 0.92)))
					cbtn.add_theme_stylebox_override("hover", _make_panel_style(Color(0.14, 0.38, 0.32, 0.98), Color(0.56, 0.98, 0.82, 1.0)))
					var cap_mid := sel_mid
					var cap_cid := cid
					var on_choose := func():
						var rres: Dictionary = sim.economy.resolve_choice(cap_mid, cap_cid)
						_pc_inbox_choice_note = String(rres.get("note", rres.get("error", "")))
						_play_sfx("sfx_ui_beep_ok" if bool(rres.get("ok", false)) else "sfx_ui_alert_warn")
						refresh_status()
						station_viewed.emit("lab_pc", "inbox", -1, _selected_sop_idx)
						_rebuild_modal_contents()
					cbtn.pressed.connect(on_choose)
					right_card.add_child(cbtn)
			else:
				var chosen_label := chosen_id
				for ch_v in choices:
					if ch_v is Dictionary and String((ch_v as Dictionary).get("id", "")) == chosen_id:
						chosen_label = String((ch_v as Dictionary).get("label", chosen_id))
						break
				var resolved_card := _make_pc_card(right_card, Color(0.08, 0.22, 0.16, 0.94), Color(0.42, 0.90, 0.66, 0.88))
				_add_info("DECISION LOGGED: %s" % chosen_label, Color(0.68, 0.98, 0.80), resolved_card)

		if _pc_inbox_choice_note != "":
			_add_info(_pc_inbox_choice_note, Color(0.98, 0.86, 0.48), right_card)


func _build_pc_tab_market() -> void:
	if not _is_mars_economy_active():
		_add_info("Mars Outpost Market, Cost Accounting, Requisition Store & Ship-06 Manifest Tracker activate upon Ship-05 arrival (Sol 1).", Color(0.80, 0.90, 0.96))
		return

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		station_viewed.emit("lab_pc", "market", -1, _selected_sop_idx)
		if _pc_econ_strip_refresh_fn.is_valid():
			_pc_econ_strip_refresh_fn.call()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# ROW 1: COGS Breakdown (Left) + Crop Pricing Sliders (Right)
	var row1 := HBoxContainer.new()
	row1.add_theme_constant_override("separation", 12)
	row1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(row1)

	var cogs_card := _make_pc_card(row1, Color(0.06, 0.10, 0.14, 0.95), Color(0.32, 0.72, 0.84, 0.80))
	_add_section("Live Projected Lettuce COGS ($/kg)", cogs_card)
	var cogs_head_lbl := _add_info("", Color(0.98, 0.88, 0.54), cogs_card)
	var cogs_bar := ProgressBar.new()
	cogs_bar.min_value = 0.0
	cogs_bar.max_value = 100.0
	cogs_bar.show_percentage = false
	cogs_bar.custom_minimum_size = Vector2(0, 14)
	var mcb_bg := StyleBoxFlat.new()
	mcb_bg.bg_color = Color(0.10, 0.14, 0.19, 0.95)
	mcb_bg.set_corner_radius_all(5)
	cogs_bar.add_theme_stylebox_override("background", mcb_bg)
	var mcb_fill := StyleBoxFlat.new()
	mcb_fill.bg_color = Color(0.92, 0.62, 0.24, 1.0)
	mcb_fill.set_corner_radius_all(5)
	cogs_bar.add_theme_stylebox_override("fill", mcb_fill)
	cogs_card.add_child(cogs_bar)

	var cogs_lines_lbl := _add_info("", Color(0.86, 0.92, 0.95), cogs_card)
	var rosa_btn := Button.new()
	rosa_btn.name = "ApplyRosaTouBtn"
	rosa_btn.text = "Apply Daytime ROSA TOU (08:00–17:00 · $106.63/kWh)"
	rosa_btn.focus_mode = Control.FOCUS_NONE
	rosa_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rosa_btn.add_theme_stylebox_override("normal", _make_panel_style(Color(0.10, 0.28, 0.24, 0.96), Color(0.42, 0.92, 0.68, 0.92)))
	rosa_btn.add_theme_stylebox_override("hover", _make_panel_style(Color(0.14, 0.38, 0.32, 0.98), Color(0.56, 0.98, 0.80, 1.0)))
	var apply_rosa_cb := func():
		var cnt := sim.apply_rosa_daytime_tou_schedule(9.0)
		_pc_market_note_ok = true
		_play_sfx("sfx_ui_beep_ok")
		if cnt > 0:
			_pc_market_note = "Shifted %d LED rig(s) onto clear-sky Daytime ROSA TOU (08:00–17:00 LMST · $106.63/kWh)." % cnt
		else:
			_pc_market_note = "Daytime ROSA TOU preset ready — place LED grow rigs to lock onto the $106.63/kWh solar window."
		do_refresh.call()
	rosa_btn.pressed.connect(apply_rosa_cb)
	cogs_card.add_child(rosa_btn)
	var pnl_lbl := _add_info("", Color(0.74, 0.86, 0.92), cogs_card)

	var price_card := _make_pc_card(row1, Color(0.06, 0.10, 0.14, 0.95), Color(0.32, 0.72, 0.84, 0.80))
	_add_section("Galley Crop Pricing ($/kg)", price_card)
	var price_unlock_lbl := _add_info("", Color(0.76, 0.88, 0.94), price_card)

	var crop_meta := [
		["lettuce", "Buttercrunch Lettuce", 9583.0, 13000.0],
		["tomato", "Red Robin Tomato", 30000.0, 40000.0],
		["potato", "Norland Potato", 22000.0, 30000.0],
	]
	var price_hdr_lbls: Dictionary = {}
	var price_band_lbls: Dictionary = {}
	var price_sliders: Dictionary = {}
	for cm in crop_meta:
		var ck := String(cm[0])
		var cname := String(cm[1])
		var max_p := float(cm[3])
		var cur_p := float(sim.economy.crop_prices.get(ck, float(cm[2]) * 0.75))

		var p_hdr := _add_info("", Color(0.94, 0.96, 0.98), price_card)
		price_hdr_lbls[ck] = p_hdr

		var sl := HSlider.new()
		sl.name = "PriceSlider_%s" % ck
		sl.min_value = 500.0
		sl.max_value = max_p
		sl.step = 100.0
		sl.value = clampf(cur_p, 500.0, max_p)
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var cap_ck := ck
		sl.value_changed.connect(func(v: float):
			sim.economy.set_crop_price(cap_ck, v)
			do_refresh.call()
		)
		price_card.add_child(sl)
		price_sliders[ck] = sl

		var b_lbl := _add_info("", Color(0.74, 0.90, 0.80), price_card)
		b_lbl.add_theme_font_size_override("font_size", 12)
		price_band_lbls[ck] = b_lbl

	# ROW 2: Graded Produce Storage (Left) + Wave 3 Ship-06 Manifest Tracker (Right)
	var row2 := HBoxContainer.new()
	row2.add_theme_constant_override("separation", 12)
	row2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(row2)

	var inv_card := _make_pc_card(row2, Color(0.06, 0.10, 0.13, 0.95), Color(0.32, 0.74, 0.56, 0.78))
	_add_section("Graded Produce Cold Storage (Grade A / B / C)", inv_card)
	var market_note_lbl := _add_info("", Color(0.98, 0.86, 0.48), inv_card)
	var inv_lbls: Dictionary = {}
	var inv_btns: Dictionary = {}
	for cm in crop_meta:
		var ck := String(cm[0])
		var cname := String(cm[1])
		inv_lbls[ck] = _add_info("", Color(0.88, 0.94, 0.90), inv_card)
		var cap_ck := ck
		var sell_a_cb := func():
			var avail := float(sim.economy.inventory.get(cap_ck, {}).get("A", 0.0))
			var sres: Dictionary = sim.economy.sell_produce(cap_ck, "A", avail, "galley")
			_pc_market_note_ok = bool(sres.get("ok", false))
			if _pc_market_note_ok:
				_pc_market_note = "Sold %.2f kg Grade A %s for %s (%s)." % [float(sres["sold_kg"]), cname, _fmt_usd(float(sres["revenue_usd"])), String(sres["buyer"])]
			else:
				_pc_market_note = String(sres.get("error", "No Grade A stock."))
			do_refresh.call()
		var sell_b_cb := func():
			var avail := float(sim.economy.inventory.get(cap_ck, {}).get("B", 0.0))
			var sres: Dictionary = sim.economy.sell_produce(cap_ck, "B", avail, "galley")
			_pc_market_note_ok = bool(sres.get("ok", false))
			if _pc_market_note_ok:
				_pc_market_note = "Sold %.2f kg Grade B %s (70%%) for %s." % [float(sres["sold_kg"]), cname, _fmt_usd(float(sres["revenue_usd"]))]
			else:
				_pc_market_note = String(sres.get("error", "No Grade B stock."))
			do_refresh.call()
		var comp_c_cb := func():
			var cres: Dictionary = sim.economy.compost_grade_c(cap_ck, -1.0)
			_pc_market_note_ok = bool(cres.get("ok", false))
			if _pc_market_note_ok:
				_pc_market_note = "Composted %.2f kg Grade C %s → +%s Keiko Hoagland salt credit." % [float(cres["composted_kg"]), cname, _fmt_usd(float(cres["credit_usd"]))]
			else:
				_pc_market_note = String(cres.get("error", "No Grade C stock."))
			do_refresh.call()
		var rbtns := _add_btn_row([
			["Sell Grade A", sell_a_cb],
			["Sell Grade B (70%)", sell_b_cb],
			["Compost Grade C ($850/kg)", comp_c_cb],
		], inv_card)
		rbtns[0].name = "SellBtn_%s_A" % ck
		rbtns[1].name = "SellBtn_%s_B" % ck
		rbtns[2].name = "CompostBtn_%s" % ck
		inv_btns[ck] = rbtns

	var man_card := _make_pc_card(row2, Color(0.06, 0.095, 0.14, 0.95), Color(0.42, 0.68, 0.92, 0.78))
	_add_section("Wave 3 (SHIP-06 · Sol 864) Manifest Displacement", man_card)
	var man_summary_lbl := _add_info("", Color(0.86, 0.92, 0.96), man_card)
	var milestone_bars: Array[Dictionary] = []
	var ms_bg_sb := StyleBoxFlat.new()
	ms_bg_sb.bg_color = Color(0.10, 0.14, 0.20, 0.95)
	ms_bg_sb.set_corner_radius_all(4)
	var ms_fill_sb := StyleBoxFlat.new()
	ms_fill_sb.bg_color = Color(0.36, 0.78, 0.96, 1.0)
	ms_fill_sb.set_corner_radius_all(4)
	for target_kg in [150, 500, 1200]:
		var m_lbl := _add_info("", Color(0.76, 0.90, 0.96), man_card)
		m_lbl.add_theme_font_size_override("font_size", 12)
		var m_bar := ProgressBar.new()
		m_bar.min_value = 0.0
		m_bar.max_value = 100.0
		m_bar.show_percentage = false
		m_bar.custom_minimum_size = Vector2(0, 10)
		m_bar.add_theme_stylebox_override("background", ms_bg_sb)
		m_bar.add_theme_stylebox_override("fill", ms_fill_sb)
		man_card.add_child(m_bar)
		milestone_bars.append({"target": target_kg, "lbl": m_lbl, "bar": m_bar})
	var gates_lbl := _add_info("", Color(0.80, 0.88, 0.92), man_card)
	gates_lbl.add_theme_font_size_override("font_size", 12)

	# ROW 3: Requisition Store (Left) + Financial Ledger (Right)
	var row3 := HBoxContainer.new()
	row3.add_theme_constant_override("separation", 12)
	row3.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(row3)

	var store_card := _make_pc_card(row3, Color(0.06, 0.095, 0.13, 0.95), Color(0.78, 0.62, 0.30, 0.76))
	_add_section("Meridian & Outpost Requisition Store", store_card)
	var store_note_lbl := _add_info("", Color(0.68, 0.98, 0.78), store_card)

	# Dedicated Mei Kiln In-Situ Martian Basalt Wool Order Strip ($193.80 / 30-pack · $6.46/plug)
	var basalt_panel := _make_pc_card(store_card, Color(0.075, 0.13, 0.115, 0.95), Color(0.36, 0.80, 0.62, 0.82))
	var basalt_info_lbl := _add_info("", Color(0.84, 0.96, 0.88), basalt_panel)
	basalt_info_lbl.add_theme_font_size_override("font_size", 12)
	var order_basalt_btn := Button.new()
	order_basalt_btn.name = "OrderBasaltPackBtn"
	order_basalt_btn.text = "Order Martian Basalt Wool ($193.80 / 30-pack · $6.46/plug)"
	order_basalt_btn.focus_mode = Control.FOCUS_NONE
	order_basalt_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	order_basalt_btn.add_theme_font_size_override("font_size", 12)
	var order_basalt_cb := func():
		var bres: Dictionary = sim.economy.order_martian_basalt_plugs(1, sim)
		_pc_store_note_ok = bool(bres.get("ok", false))
		_pc_store_note = String(bres.get("note", bres.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if _pc_store_note_ok else "sfx_ui_alert_warn")
		do_refresh.call()
	order_basalt_btn.pressed.connect(order_basalt_cb)
	basalt_panel.add_child(order_basalt_btn)

	var store_rows: Dictionary = {}
	for item: Dictionary in sim.economy.get_store_catalog():
		var iid := String(item["id"])
		var srow := HBoxContainer.new()
		srow.add_theme_constant_override("separation", 8)
		store_card.add_child(srow)
		var ilbl := Label.new()
		ilbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		ilbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		ilbl.add_theme_font_size_override("font_size", 12)
		srow.add_child(ilbl)
		var bbtn := Button.new()
		bbtn.name = "StoreBuy_%s" % iid
		bbtn.focus_mode = Control.FOCUS_NONE
		bbtn.custom_minimum_size = Vector2(114, 30)
		bbtn.add_theme_font_size_override("font_size", 12)
		var cap_iid := iid
		var buy_cb := func():
			var bres: Dictionary = sim.economy.buy_store_item(cap_iid)
			_pc_store_note_ok = bool(bres.get("ok", false))
			_pc_store_note = String(bres.get("note", bres.get("error", "")))
			_play_sfx("sfx_ui_beep_ok" if _pc_store_note_ok else "sfx_ui_alert_warn")
			do_refresh.call()
		bbtn.pressed.connect(buy_cb)
		srow.add_child(bbtn)
		store_rows[iid] = {"lbl": ilbl, "btn": bbtn}

	var ledger_card := _make_pc_card(row3, Color(0.055, 0.085, 0.118, 0.95), Color(0.28, 0.54, 0.66, 0.74))
	_add_section("Outpost Financial Ledger (Recent Entries)", ledger_card)
	var ledger_lbl := _add_info("", Color(0.84, 0.90, 0.94), ledger_card)
	ledger_lbl.add_theme_font_size_override("font_size", 12)

	# ROW 4: Named Crew Produce Requests Board (fresh harvest stock + direct delivery)
	var update_reqs_fn := _build_crew_produce_requests_card(_modal_body, do_refresh)

	var update_fn := func():
		if not _is_mars_economy_active():
			return
		var fin: Dictionary = sim.economy.get_financial_summary()
		var cogs: Dictionary = fin.get("cogs", {})
		var total_kg := float(cogs.get("total_per_kg", 0.0))
		var bench := float(cogs.get("meridian_benchmark", 9583.0))
		var dry_imp := float(cogs.get("earth_import_dry", 7027.0))
		var beats := bool(cogs.get("beats_meridian", false))
		var delta_m := float(cogs.get("vs_meridian_delta", 0.0))
		cogs_head_lbl.text = "%s/kg  (Meridian Shadow %s/kg · Earth Dry %s/kg)\n%s" % [
			_fmt_usd(total_kg), _fmt_usd(bench), _fmt_usd(dry_imp),
			("BEATING MERIDIAN BY %s/kg!" % _fmt_usd(absf(delta_m))) if beats else ("%s/kg above Meridian shadow break-even" % _fmt_usd(delta_m))
		]
		cogs_head_lbl.add_theme_color_override("font_color", Color(0.46, 0.98, 0.66) if beats else Color(0.98, 0.84, 0.48))
		cogs_bar.value = clampf((bench / maxf(1.0, total_kg)) * 100.0, 6.0, 100.0)
		mcb_fill.bg_color = Color(0.30, 0.88, 0.56, 1.0) if beats else Color(0.92, 0.60, 0.24, 1.0)
		cogs_lines_lbl.text = "• Suite Lease:  %s/kg\n• Grow Power:   %s/kg  ($%.2f/kWh eff · %.0f%% Daytime ROSA)\n• Loop Water:   %s/kg  (95%% CHX recovery)\n• Plugs & Salt: %s/kg  ($%.2f/plug)" % [
			_fmt_usd(float(cogs.get("lease_per_kg", 0.0))),
			_fmt_usd(float(cogs.get("power_per_kg", 0.0))),
			float(cogs.get("effective_power_rate", 146.04)),
			float(cogs.get("rosa_tou_fraction", 0.0)) * 100.0,
			_fmt_usd(float(cogs.get("water_per_kg", 0.0))),
			_fmt_usd(float(cogs.get("plug_salt_per_kg", 0.0))),
			float(cogs.get("plug_unit_cost", 227.70)),
		]
		var air_cycles := int(fin.get("airlock_cycles_billed", 0))
		var air_cost := float(fin.get("total_airlock_gas_cost", 0.0))
		var sol60_tag := ("TIST Grant Active (Sol %d / 60)" % int(fin.get("current_sol", 1))) if bool(fin.get("subsidy_active", true)) else "Sol 60 Cutoff Passed — Live Meridian Billing"
		pnl_lbl.text = "Period P&L (%s)\nRevenue: %s · Shadow Billed: %s\nPower: %s · Water: %s · Lease: %s · Dumps: %s\nAirlock Gas Loss: %s (%d cycle%s)" % [
			sol60_tag,
			_fmt_usd(float(fin.get("period_revenue", 0.0))),
			_fmt_usd(float(fin.get("shadow_billed_total", 0.0))),
			_fmt_usd(float(fin.get("period_power_cost", 0.0))),
			_fmt_usd(float(fin.get("period_water_cost", 0.0))),
			_fmt_usd(float(fin.get("period_lease_cost", 0.0))),
			_fmt_usd(float(fin.get("period_dumped_cost", 0.0))),
			_fmt_usd(air_cost), air_cycles, "" if air_cycles == 1 else "s",
		]

		price_unlock_lbl.text = "Open Galley Pricing LIVE — set $/kg to balance cash flow vs. crew goodwill." if bool(fin.get("galley_pricing_unlocked", false)) else "Galley Pricing Preview — live orders open after first harvest (sliders active now)."
		for cm in crop_meta:
			var ck := String(cm[0])
			var cname := String(cm[1])
			var bi: Dictionary = sim.economy.get_pricing_band_info(ck)
			var p_val := float(bi.get("price_per_kg", 0.0))
			var b_val := float(bi.get("benchmark_per_kg", 9583.0))
			var band := String(bi.get("band", "commercial"))
			var gw_d := int(bi.get("goodwill_delta", 0))
			(price_hdr_lbls[ck] as Label).text = "%s:  %s/kg  (Benchmark %s/kg)" % [cname, _fmt_usd(p_val), _fmt_usd(b_val)]
			var bl := price_band_lbls[ck] as Label
			bl.text = "Band: %s  ·  Demand %.2f×  ·  Crew Goodwill %s%d" % [
				String(bi.get("label", "")),
				float(bi.get("demand_mult", 1.0)),
				"+" if gw_d > 0 else "", gw_d,
			]
			var bcol := Color(0.96, 0.82, 0.44)
			if band == "loss_leader":
				bcol = Color(0.46, 0.90, 1.0)
			elif band == "crew_friendly":
				bcol = Color(0.46, 0.96, 0.66)
			elif band == "overpriced":
				bcol = Color(0.98, 0.46, 0.40)
			bl.add_theme_color_override("font_color", bcol)
			var sl_c := price_sliders[ck] as HSlider
			if not is_equal_approx(sl_c.value, p_val):
				sl_c.set_value_no_signal(clampf(p_val, sl_c.min_value, sl_c.max_value))

		market_note_lbl.visible = _pc_market_note != ""
		market_note_lbl.text = _pc_market_note
		market_note_lbl.add_theme_color_override("font_color", Color(0.56, 0.96, 0.72) if _pc_market_note_ok else Color(0.98, 0.52, 0.44))

		var inv_sum: Dictionary = sim.economy.get_inventory_summary()
		for cm in crop_meta:
			var ck := String(cm[0])
			var cname := String(cm[1])
			var g: Dictionary = inv_sum.get(ck, {})
			var ga := float(g.get("A", 0.0))
			var gb := float(g.get("B", 0.0))
			var gc := float(g.get("C", 0.0))
			(inv_lbls[ck] as Label).text = "%s — Grade A: %.2f kg · Grade B: %.2f kg · Grade C: %.2f kg" % [cname, ga, gb, gc]
			var rbs: Array = inv_btns[ck]
			(rbs[0] as Button).disabled = ga <= 0.0005
			(rbs[1] as Button).disabled = gb <= 0.0005
			(rbs[2] as Button).disabled = gc <= 0.0005

		var man: Dictionary = fin.get("manifest", {})
		man_summary_lbl.text = "Launch Countdown: %d sols until SHIP-06 (Sol %d)\nRolling 60-Sol Output: %.3f kg/sol fresh\nTotal Displaced Mass: %.2f kg  ·  Fairing Freed: %.3f m³\nRebates Paid ($2,676/kg): %s" % [
			int(man.get("sols_until_ship6", 863)),
			int(man.get("ship6_launch_sol", 864)),
			float(man.get("rolling_60sol_fresh_kg_per_sol", 0.0)),
			float(man.get("total_displaced_kg", 0.0)),
			float(man.get("fairing_volume_freed_m3", 0.0)),
			_fmt_usd(float(man.get("total_rebates_paid", 0.0))),
		]
		var ms_list: Array = man.get("milestones", [])
		for idx_m in range(mini(ms_list.size(), milestone_bars.size())):
			var md: Dictionary = ms_list[idx_m]
			var ui_m: Dictionary = milestone_bars[idx_m]
			var tgt := int(md.get("target_kg", 150))
			var frac := float(md.get("progress_frac", 0.0))
			var paid := bool(md.get("paid", false))
			(ui_m["lbl"] as Label).text = "%d kg Displaced Rebate Tranche: %.1f%%%s" % [tgt, frac * 100.0, "  [PAID]" if paid else ""]
			(ui_m["bar"] as ProgressBar).value = frac * 100.0
		var g_lines: PackedStringArray = []
		for rg_v in man.get("review_gates", []):
			var rg: Dictionary = rg_v
			g_lines.append("%s %s" % ["[PASS]" if bool(rg.get("passed", false)) else "[PENDING]", String(rg.get("label", ""))])
		if bool(fin.get("ship6_freeze_evaluated", false)):
			var fr: Dictionary = fin.get("ship6_freeze_result", {})
			g_lines.append("Sol 480 SHIP-06 Freeze: %s (%s)" % [
				"LOCKED" if bool(fr.get("passed", false)) else "MISSED",
				String(fr.get("summary", "Evaluated at Sol 480")),
			])
		else:
			var sols_to_480 := maxi(0, 480 - int(fin.get("current_sol", 1)))
			g_lines.append("Sol 480 SHIP-06 Manifest Freeze: %d sols remaining" % sols_to_480)
		gates_lbl.text = "Review Gates:\n" + "\n".join(g_lines)

		store_note_lbl.visible = _pc_store_note != ""
		store_note_lbl.text = _pc_store_note
		store_note_lbl.add_theme_color_override("font_color", Color(0.56, 0.96, 0.72) if _pc_store_note_ok else Color(0.98, 0.52, 0.44))

		var cur_cash := float(fin.get("cash_balance", 0.0))
		var mei_funded := sim.economy.is_unlock_active("mei_kiln_funded")
		var tessa_cert := sim.economy.is_unlock_active("tessa_leachate_certified")
		var cert_badge := "Tessa Certified ✓ (Zero pH Drift)" if tessa_cert else "Uncertified (+0.18 pH/sol — Ask Tessa in H2 B-02)"
		if mei_funded:
			basalt_info_lbl.text = "Mei's Kiln Hall — Martian Basalt Wool (Stock: %d basalt · %d Earth)\nStatus: %s" % [
				int(sim.basalt_wool_plugs), int(sim.earth_rockwool_plugs), cert_badge
			]
			basalt_info_lbl.add_theme_color_override("font_color", Color(0.50, 0.98, 0.70) if tessa_cert else Color(0.98, 0.84, 0.46))
			order_basalt_btn.disabled = cur_cash < 193.80
			order_basalt_btn.text = "Order Martian Basalt Wool ($193.80 / 30-pack · $6.46/plug)"
		else:
			basalt_info_lbl.text = "Mei's Kiln Hall — In-Situ Martian Basalt Wool ($6.46/plug vs. $227.70 Earth)\nLocked: Ask Kwame (H2 N-01) for basalt cores, then fund Mei's Kiln (H3 B-03)."
			basalt_info_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))
			order_basalt_btn.disabled = true
			order_basalt_btn.text = "Order Martian Basalt Wool [Fund Mei's Kiln First]"

		var basalt_on := tessa_cert
		for item: Dictionary in sim.economy.get_store_catalog():
			var iid := String(item["id"])
			if not store_rows.has(iid):
				continue
			var ui_r: Dictionary = store_rows[iid]
			var price := float(item.get("price", 0.0))
			var is_locked := bool(item.get("locked", false))
			var lock_reason := String(item.get("lock_reason", ""))
			var src_tag := String(item.get("source", ""))
			var extra := "  [LOCAL BASALT $6.46/plug!]" if (iid == "rockwool_pack_30" and basalt_on) else ("  [%s]" % src_tag if (iid == "rockwool_pack_30" or iid == "hw_rack_3tier") else "")
			var lock_line := ("\nLOCKED: %s" % lock_reason) if (is_locked and lock_reason != "") else ""
			var ilbl := ui_r["lbl"] as Label
			ilbl.text = "%s%s\n%s%s" % [String(item.get("name", "")), extra, String(item.get("desc", "")), lock_line]
			if is_locked:
				ilbl.add_theme_color_override("font_color", Color(0.68, 0.66, 0.62))
			elif iid == "rockwool_pack_30" and basalt_on:
				ilbl.add_theme_color_override("font_color", Color(0.52, 0.98, 0.72))
			else:
				ilbl.add_theme_color_override("font_color", Color(0.88, 0.92, 0.95))
			var bbtn := ui_r["btn"] as Button
			bbtn.text = "Locked" if is_locked else ("Buy %s" % _fmt_usd(price))
			bbtn.disabled = is_locked or cur_cash < price

		var led: Array = sim.economy.ledger_entries
		if led.is_empty():
			ledger_lbl.text = "No cash transactions logged yet. Operating utilities and lease are covered by the TIST Grant through Sol 60."
		else:
			var l_lines: PackedStringArray = []
			var start_i := maxi(0, led.size() - 14)
			for i in range(led.size() - 1, start_i - 1, -1):
				var le: Dictionary = led[i]
				var amt := float(le.get("amount", 0.0))
				var sign_s := "+" if amt >= 0.0 else ""
				var sh_s := " [SHADOW]" if bool(le.get("shadow", false)) else ""
				l_lines.append("%s  ·  %s%s%s  —  %s" % [
					String(le.get("clock", "Sol %d" % int(le.get("sol", 1)))),
					sign_s, _fmt_usd(amt), sh_s, String(le.get("label", ""))
				])
			ledger_lbl.text = "\n".join(l_lines)

		if update_reqs_fn.is_valid():
			update_reqs_fn.call()

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_crew_produce_requests_card(parent: Control, do_refresh: Callable) -> Callable:
	var req_card := _make_pc_card(parent, Color(0.06, 0.10, 0.135, 0.95), Color(0.36, 0.80, 0.64, 0.80))
	req_card.name = "CrewProduceRequestsCard"
	_add_section("Named Crew Fresh Produce Requests (Cash + SHIP-06 Manifest Bonus Mass)", req_card)
	var stock_lbl := _add_info("", Color(0.76, 0.94, 0.86), req_card)
	stock_lbl.name = "HarvestStockLabel"
	var req_note_lbl := _add_info("", Color(0.98, 0.86, 0.48), req_card)
	req_note_lbl.name = "CrewProduceRequestNote"

	var req_grid := GridContainer.new()
	req_grid.columns = 2
	req_grid.add_theme_constant_override("h_separation", 10)
	req_grid.add_theme_constant_override("v_separation", 8)
	req_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	req_card.add_child(req_grid)

	var req_ui: Dictionary = {}
	var initial_reqs: Array = sim.economy.get_crew_produce_requests() if sim.economy.has_method("get_crew_produce_requests") else []
	for req_v in initial_reqs:
		if not (req_v is Dictionary):
			continue
		var req := req_v as Dictionary
		var rid := String(req.get("id", ""))
		var box := _make_pc_card(req_grid, Color(0.07, 0.11, 0.15, 0.94), Color(0.28, 0.54, 0.66, 0.72))
		var hdr_l := _add_info("", Color(0.96, 0.94, 0.82), box)
		hdr_l.add_theme_font_size_override("font_size", 13)
		var desc_l := _add_info(String(req.get("description", "")), Color(0.82, 0.88, 0.92), box)
		desc_l.add_theme_font_size_override("font_size", 12)
		var prog_l := _add_info("", Color(0.72, 0.92, 0.96), box)
		prog_l.add_theme_font_size_override("font_size", 12)

		var dbtn := Button.new()
		dbtn.name = "DeliverReqBtn_%s" % rid
		dbtn.text = "Deliver Fresh Harvest"
		dbtn.focus_mode = Control.FOCUS_NONE
		dbtn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		dbtn.custom_minimum_size = Vector2(0, 32)
		dbtn.add_theme_font_size_override("font_size", 12)
		var cap_rid := rid
		var deliver_cb := func():
			if sim == null or sim.economy == null or not sim.economy.has_method("fulfill_crew_produce_request"):
				return
			var res: Dictionary = sim.economy.fulfill_crew_produce_request(cap_rid)
			_pc_req_note_ok = bool(res.get("ok", false))
			_pc_req_note = String(res.get("morale_note", res.get("note", res.get("error", ""))))
			if _pc_req_note_ok and _pc_req_note == "":
				_pc_req_note = "Delivered fresh harvest for %s!" % String(res.get("title", cap_rid))
			_play_sfx("sfx_ui_beep_ok" if _pc_req_note_ok else "sfx_ui_alert_warn")
			if _pc_req_note_ok:
				produce_request_fulfilled.emit(cap_rid, res)
			if do_refresh.is_valid():
				do_refresh.call()
		dbtn.pressed.connect(deliver_cb)
		box.add_child(dbtn)
		req_ui[rid] = {"hdr": hdr_l, "prog": prog_l, "btn": dbtn}

	var update_reqs := func():
		if not _is_mars_economy_active():
			return
		var inv_kg: Dictionary = sim.economy.get_harvest_inventory_kg() if sim.economy.has_method("get_harvest_inventory_kg") else {}
		stock_lbl.text = "Available Edible Fresh Stock (Grade A + B):  Lettuce %.2f kg  ·  Tomato %.2f kg  ·  Potato %.2f kg" % [
			float(inv_kg.get("lettuce", 0.0)),
			float(inv_kg.get("tomato", 0.0)),
			float(inv_kg.get("potato", 0.0)),
		]
		req_note_lbl.visible = _pc_req_note != ""
		req_note_lbl.text = _pc_req_note
		req_note_lbl.add_theme_color_override("font_color", Color(0.56, 0.96, 0.72) if _pc_req_note_ok else Color(0.98, 0.52, 0.44))

		var cur_reqs: Array = sim.economy.get_crew_produce_requests() if sim.economy.has_method("get_crew_produce_requests") else []
		for req_v in cur_reqs:
			if not (req_v is Dictionary):
				continue
			var req := req_v as Dictionary
			var rid := String(req.get("id", ""))
			if not req_ui.has(rid):
				continue
			var ui_d: Dictionary = req_ui[rid]
			var fulfilled := bool(req.get("fulfilled", false))
			var can_f := bool(req.get("can_fulfill", false))
			var r_usd := float(req.get("reward_usd", 0.0))
			var r_kg := float(req.get("reward_mass_kg", 0.0))
			var gw_d := int(req.get("goodwill_delta", 0))
			var hdr_l := ui_d["hdr"] as Label
			hdr_l.text = "%s (%s · %s) — %s%s" % [
				String(req.get("npc_name", "")),
				String(req.get("hab", "")),
				String(req.get("title", "")),
				"DELIVERED" if fulfilled else "OPEN",
				(" [Sol %d]" % maxi(1, int(req.get("fulfilled_sol", 1)))) if fulfilled else "",
			]
			hdr_l.add_theme_color_override("font_color", Color(0.52, 0.98, 0.70) if fulfilled else Color(0.98, 0.88, 0.54))

			var req_kg: Dictionary = req.get("required_kg", {})
			var avail_kg: Dictionary = req.get("available_kg", {})
			var parts: PackedStringArray = []
			for ck_v in req_kg.keys():
				var ck := String(ck_v)
				var need := float(req_kg.get(ck, 0.0))
				var have := float(avail_kg.get(ck, 0.0))
				var mark := "✓" if (fulfilled or have + 0.0005 >= need) else "·"
				parts.append("%s %.2f/%.2f kg %s" % [ck.capitalize(), have, need, mark])
			(ui_d["prog"] as Label).text = "Requires: %s\nReward: +%s · +%.0f kg SHIP-06 Mass · +%d Goodwill" % [
				"  |  ".join(parts), _fmt_usd(r_usd), r_kg, gw_d
			]

			var dbtn := ui_d["btn"] as Button
			if fulfilled:
				dbtn.text = "✓ Delivered (Sol %d)" % maxi(1, int(req.get("fulfilled_sol", 1)))
				dbtn.disabled = true
			elif can_f:
				dbtn.text = "Deliver Fresh Harvest (+%s · +%.0f kg SHIP-06)" % [_fmt_usd(r_usd), r_kg]
				dbtn.disabled = false
			else:
				dbtn.text = "Deliver Fresh Harvest (Need More Fresh Stock)"
				dbtn.disabled = true

	update_reqs.call()
	return update_reqs


func _build_pc_tab_ship06() -> void:
	if not _is_mars_economy_active():
		_add_info("SHIP-06 Resupply Manifest & 26-Month Synodic Mission Calendar activate upon Ship-05 arrival at Arcadia Planitia (Sol 1).", Color(0.80, 0.90, 0.96))
		return

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		station_viewed.emit("lab_pc", "ship06", -1, _selected_sop_idx)
		if _pc_econ_strip_refresh_fn.is_valid():
			_pc_econ_strip_refresh_fn.call()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# 1. 26-MONTH SYNODIC MISSION TIMELINE CARD
	var cal_card := _make_pc_card(_modal_body, Color(0.055, 0.095, 0.140, 0.96), Color(0.38, 0.76, 0.94, 0.84))
	cal_card.name = "SynodicTimelineCard"
	_add_section("26-Month Synodic Mission Timeline (Sol 1 Arrival → Sol 668 Wave 2 Arrival)", cal_card)
	var cal_head_lbl := _add_info("", Color(0.92, 0.96, 1.0), cal_card)
	cal_head_lbl.name = "SynodicHeaderLabel"

	var cal_bar := ProgressBar.new()
	cal_bar.name = "SynodicProgressBar"
	cal_bar.min_value = 0.0
	cal_bar.max_value = 100.0
	cal_bar.show_percentage = false
	cal_bar.custom_minimum_size = Vector2(0, 14)
	var cal_bg := StyleBoxFlat.new()
	cal_bg.bg_color = Color(0.10, 0.14, 0.20, 0.95)
	cal_bg.set_corner_radius_all(5)
	cal_bar.add_theme_stylebox_override("background", cal_bg)
	var cal_fill := StyleBoxFlat.new()
	cal_fill.bg_color = Color(0.36, 0.82, 0.96, 1.0)
	cal_fill.set_corner_radius_all(5)
	cal_bar.add_theme_stylebox_override("fill", cal_fill)
	cal_card.add_child(cal_bar)

	var ms_row := HBoxContainer.new()
	ms_row.name = "SynodicMilestonesRow"
	ms_row.add_theme_constant_override("separation", 8)
	cal_card.add_child(ms_row)
	var ms_labels: Array[Label] = []
	for _i in range(4):
		var m_card := _make_pc_card(ms_row, Color(0.07, 0.11, 0.15, 0.92), Color(0.24, 0.46, 0.58, 0.72))
		var ml := _add_info("", Color(0.84, 0.90, 0.94), m_card)
		ml.add_theme_font_size_override("font_size", 12)
		ms_labels.append(ml)

	var badge_row := HBoxContainer.new()
	badge_row.name = "SynodicBadgesRow"
	badge_row.add_theme_constant_override("separation", 8)
	cal_card.add_child(badge_row)
	var badge_defs := [
		["first_sprout_on_mars", "First Sprout"],
		["martian_basalt_wool_certified", "Basalt Wool"],
		["sol_60_funding_cutoff", "Sol 60"],
		["sol_480_manifest_lock", "SHIP-06 Locked"],
	]
	var badge_panels: Dictionary = {}
	for bd in badge_defs:
		var bkey := String(bd[0])
		var btxt := String(bd[1])
		var bp := PanelContainer.new()
		bp.name = "MilestoneBadge_%s" % bkey
		bp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var bl := Label.new()
		bl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		bl.add_theme_font_size_override("font_size", 12)
		bp.add_child(bl)
		badge_row.add_child(bp)
		badge_panels[bkey] = {"panel": bp, "lbl": bl, "label": btxt}

	# 2. INTERACTIVE SHIP-06 REQUISITION CART
	var cart_card := _make_pc_card(_modal_body, Color(0.06, 0.095, 0.135, 0.96), Color(0.78, 0.62, 0.30, 0.80))
	cart_card.name = "Ship06CartCard"
	_add_section("SHIP-06 Earth-to-Mars Supply Manifest Requisition Cart (Locks Sol 480)", cart_card)

	var locked_banner := PanelContainer.new()
	locked_banner.name = "Ship06LockedBanner"
	locked_banner.visible = false
	locked_banner.add_theme_stylebox_override("panel", _make_panel_style(Color(0.30, 0.12, 0.08, 0.96), Color(0.98, 0.56, 0.32, 0.94)))
	var locked_lbl := Label.new()
	locked_lbl.text = "MANIFEST LOCKED (SOL 480) — SHIP-06 cargo manifest is frozen for Earth launch preparation."
	locked_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	locked_lbl.add_theme_font_size_override("font_size", 13)
	locked_lbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.72))
	locked_banner.add_child(locked_lbl)
	cart_card.add_child(locked_banner)

	var mass_lbl := _add_info("", Color(0.88, 0.94, 0.98), cart_card)
	mass_lbl.name = "Ship06MassSummaryLabel"

	var mass_bar := ProgressBar.new()
	mass_bar.name = "Ship06MassBar"
	mass_bar.min_value = 0.0
	mass_bar.max_value = 100.0
	mass_bar.show_percentage = false
	mass_bar.custom_minimum_size = Vector2(0, 12)
	var mb_bg := StyleBoxFlat.new()
	mb_bg.bg_color = Color(0.10, 0.14, 0.20, 0.95)
	mb_bg.set_corner_radius_all(4)
	mass_bar.add_theme_stylebox_override("background", mb_bg)
	var mb_fill := StyleBoxFlat.new()
	mb_fill.bg_color = Color(0.42, 0.88, 0.64, 1.0)
	mb_fill.set_corner_radius_all(4)
	mass_bar.add_theme_stylebox_override("fill", mb_fill)
	cart_card.add_child(mass_bar)

	var cart_note_lbl := _add_info("", Color(0.68, 0.96, 0.78), cart_card)
	cart_note_lbl.name = "Ship06CartNoteLabel"

	var cart_grid := GridContainer.new()
	cart_grid.columns = 2
	cart_grid.add_theme_constant_override("h_separation", 10)
	cart_grid.add_theme_constant_override("v_separation", 6)
	cart_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cart_card.add_child(cart_grid)

	var cart_rows: Dictionary = {}
	var catalog: Array = sim.economy.get_ship06_catalog()
	for item_v in catalog:
		if not (item_v is Dictionary):
			continue
		var item := item_v as Dictionary
		var iid := String(item.get("id", ""))
		var row_card := _make_pc_card(cart_grid, Color(0.07, 0.105, 0.145, 0.94), Color(0.24, 0.44, 0.56, 0.70))
		var top_h := HBoxContainer.new()
		top_h.add_theme_constant_override("separation", 8)
		row_card.add_child(top_h)

		var ilbl := Label.new()
		ilbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		ilbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		ilbl.add_theme_font_size_override("font_size", 12)
		top_h.add_child(ilbl)

		var rem_btn := Button.new()
		rem_btn.name = "Ship06Rem_%s" % iid
		rem_btn.text = "−"
		rem_btn.focus_mode = Control.FOCUS_NONE
		rem_btn.custom_minimum_size = Vector2(34, 30)
		var qty_lbl := Label.new()
		qty_lbl.name = "Ship06Qty_%s" % iid
		qty_lbl.custom_minimum_size = Vector2(46, 0)
		qty_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		qty_lbl.add_theme_font_size_override("font_size", 13)
		var add_btn := Button.new()
		add_btn.name = "Ship06Add_%s" % iid
		add_btn.text = "+"
		add_btn.focus_mode = Control.FOCUS_NONE
		add_btn.custom_minimum_size = Vector2(34, 30)

		var cap_iid := iid
		var on_add := func():
			var ares: Dictionary = sim.economy.add_ship06_order(cap_iid, 1)
			_pc_ship06_note_ok = bool(ares.get("ok", false))
			if _pc_ship06_note_ok:
				_pc_ship06_note = "Added 1× %s (+%.1f kg · -%s)." % [String(item.get("name", cap_iid)), float(ares.get("added_kg", 0.0)), _fmt_usd(float(ares.get("cost_usd", 0.0)))]
			else:
				_pc_ship06_note = String(ares.get("error", "Unable to add order."))
			_play_sfx("sfx_ui_beep_ok" if _pc_ship06_note_ok else "sfx_ui_alert_warn")
			do_refresh.call()
		var on_rem := func():
			var rres: Dictionary = sim.economy.remove_ship06_order(cap_iid, 1)
			_pc_ship06_note_ok = bool(rres.get("ok", false))
			if _pc_ship06_note_ok:
				_pc_ship06_note = "Removed 1× %s (freed %.1f kg · refunded +%s)." % [String(item.get("name", cap_iid)), float(rres.get("freed_kg", 0.0)), _fmt_usd(float(rres.get("refunded_usd", 0.0)))]
			else:
				_pc_ship06_note = String(rres.get("error", "Nothing to remove."))
			_play_sfx("sfx_ui_beep_ok" if _pc_ship06_note_ok else "sfx_ui_alert_warn")
			do_refresh.call()
		add_btn.pressed.connect(on_add)
		rem_btn.pressed.connect(on_rem)

		top_h.add_child(rem_btn)
		top_h.add_child(qty_lbl)
		top_h.add_child(add_btn)
		cart_rows[iid] = {"lbl": ilbl, "qty": qty_lbl, "add": add_btn, "rem": rem_btn}

	# 3. NAMED CREW PRODUCE REQUESTS BOARD (earns bonus SHIP-06 mass & cash!)
	var update_reqs_fn := _build_crew_produce_requests_card(_modal_body, do_refresh)

	var badge_done_sb := _make_panel_style(Color(0.08, 0.24, 0.16, 0.96), Color(0.42, 0.94, 0.64, 0.94))
	var badge_wait_sb := _make_panel_style(Color(0.08, 0.11, 0.15, 0.90), Color(0.28, 0.36, 0.44, 0.72))

	var update_fn := func():
		if not _is_mars_economy_active():
			return
		var cal: Dictionary = sim.economy.get_synodic_calendar_state()
		var cur_sol := int(cal.get("current_sol", 1))
		var tot_sols := int(cal.get("total_synodic_sols", 668))
		var next_ms: Dictionary = cal.get("next_milestone", {})
		var next_str := ("Next Milestone: %s (Sol %d)" % [String(next_ms.get("label", "")), int(next_ms.get("sol", 668))]) if not next_ms.is_empty() else "Synodic Cycle Complete!"
		cal_head_lbl.text = "Current Marker: Sol %d of %d (%.1f%%)  ·  %s  ·  Wave 2 Arrival in %d sols" % [
			cur_sol, tot_sols, float(cal.get("progress_frac", 0.0)) * 100.0, next_str, int(cal.get("sols_to_wave2", 0))
		]
		cal_bar.value = clampf(float(cal.get("progress_frac", 0.0)) * 100.0, 1.0, 100.0)

		var milestones: Array = cal.get("milestones", [])
		var next_id := String(next_ms.get("id", ""))
		for mi in range(mini(milestones.size(), ms_labels.size())):
			var md: Dictionary = milestones[mi]
			var is_done := bool(md.get("completed", false))
			var is_next := String(md.get("id", "")) == next_id
			var tag := "[DONE]" if is_done else ("[NEXT]" if is_next else "[UPCOMING]")
			var ml := ms_labels[mi]
			ml.text = "%s Sol %d\n%s\n%s" % [tag, int(md.get("sol", 1)), String(md.get("label", "")), String(md.get("detail", ""))]
			ml.add_theme_color_override("font_color", Color(0.52, 0.98, 0.70) if is_done else (Color(0.98, 0.86, 0.48) if is_next else Color(0.76, 0.84, 0.90)))

		var badges_done: Array = cal.get("completed_badges", [])
		for bkey: String in badge_panels:
			var bd_ui: Dictionary = badge_panels[bkey]
			var earned := bkey in badges_done
			var bp := bd_ui["panel"] as PanelContainer
			var bl := bd_ui["lbl"] as Label
			bp.add_theme_stylebox_override("panel", badge_done_sb if earned else badge_wait_sb)
			bl.text = ("✓ " + String(bd_ui["label"])) if earned else ("○ " + String(bd_ui["label"]))
			bl.add_theme_color_override("font_color", Color(0.62, 1.0, 0.76) if earned else Color(0.66, 0.74, 0.80))

		var man: Dictionary = sim.economy.get_ship06_manifest_summary()
		var locked := bool(man.get("locked", false))
		var used_kg := float(man.get("used_kg", 0.0))
		var base_kg := float(man.get("base_kg", 120.0))
		var bonus_kg := float(man.get("bonus_kg", 0.0))
		var max_kg := maxf(1.0, float(man.get("max_kg", 120.0)))
		var rem_kg := float(man.get("remaining_kg", 0.0))
		var committed := float(man.get("committed_usd", 0.0))
		var cur_cash := float(sim.economy.cash_balance)
		locked_banner.visible = locked
		mass_lbl.text = "Manifest Mass: %.1f / %.1f kg  (Base %.0f kg + Earned Bonus %.0f kg · %.1f kg free)  ·  Committed: %s  ·  Cash: %s  ·  %s" % [
			used_kg, max_kg, base_kg, bonus_kg, rem_kg, _fmt_usd(committed), _fmt_usd(cur_cash),
			"MANIFEST LOCKED (SOL 480)" if locked else ("Locks in %d sols (Sol %d)" % [int(man.get("sols_until_lock", 0)), int(man.get("lock_sol", 480))])
		]
		var pct := clampf((used_kg / max_kg) * 100.0, 0.0, 100.0)
		mass_bar.value = pct
		mb_fill.bg_color = Color(0.96, 0.56, 0.28, 1.0) if locked else (Color(0.96, 0.76, 0.30, 1.0) if pct > 85.0 else Color(0.40, 0.88, 0.64, 1.0))

		cart_note_lbl.visible = _pc_ship06_note != ""
		cart_note_lbl.text = _pc_ship06_note
		cart_note_lbl.add_theme_color_override("font_color", Color(0.56, 0.96, 0.72) if _pc_ship06_note_ok else Color(0.98, 0.52, 0.44))

		for item_v in sim.economy.get_ship06_catalog():
			if not (item_v is Dictionary):
				continue
			var item := item_v as Dictionary
			var iid := String(item.get("id", ""))
			if not cart_rows.has(iid):
				continue
			var ui_r: Dictionary = cart_rows[iid]
			var qty := int(item.get("ordered_qty", 0))
			var mass_i := float(item.get("mass_kg", 0.0))
			var price_i := float(item.get("price_usd", 0.0))
			var ilbl := ui_r["lbl"] as Label
			ilbl.text = "%s  [%.1f kg · %s]\n%s" % [
				String(item.get("name", iid)), mass_i, _fmt_usd(price_i), String(item.get("desc", ""))
			]
			ilbl.add_theme_color_override("font_color", Color(0.60, 0.98, 0.76) if qty > 0 else Color(0.86, 0.92, 0.96))
			var ql := ui_r["qty"] as Label
			ql.text = "Qty %d" % qty
			ql.add_theme_color_override("font_color", Color(0.60, 0.98, 0.76) if qty > 0 else Color(0.72, 0.78, 0.84))
			var add_b := ui_r["add"] as Button
			var rem_b := ui_r["rem"] as Button
			add_b.disabled = locked or (used_kg + mass_i > max_kg + 0.0001) or (cur_cash < price_i)
			rem_b.disabled = locked or qty <= 0

		if update_reqs_fn.is_valid():
			update_reqs_fn.call()

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_pc_tab_log() -> void:
	_add_info("Reverse-chronological laboratory notebook recording handheld probe dips, 15 mL multi-ion photometer assays, manual titrations, probe calibrations, and weighed harvests.", Color(0.72, 0.90, 0.96))

	var filters := [
		["all", "All"],
		["probe_sample", "Probe Samples"],
		["ion_assay", "Ion Assays"],
		["titration", "Titrations"],
		["calibration", "Calibrations"],
		["harvest", "Harvests"],
	]
	var f_row := HBoxContainer.new()
	f_row.add_theme_constant_override("separation", 6)
	_modal_body.add_child(f_row)
	var active_f := _make_panel_style(Color(0.12, 0.30, 0.24, 0.96), Color(0.42, 0.94, 0.68, 1.0))
	var idle_f := _make_panel_style(Color(0.07, 0.11, 0.15, 0.92), Color(0.24, 0.44, 0.54, 0.70))
	for f in filters:
		var fkey := String(f[0])
		var fname := String(f[1])
		var fb := Button.new()
		fb.text = ("▸ " + fname) if fkey == _pc_log_filter else fname
		fb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		fb.focus_mode = Control.FOCUS_NONE
		fb.add_theme_stylebox_override("normal", active_f if fkey == _pc_log_filter else idle_f)
		fb.pressed.connect(func(): set_pc_log_filter(fkey))
		f_row.add_child(fb)

	var summary_lbl := _add_info("", Color(0.86, 0.92, 0.95))
	var log_card := _make_pc_card(_modal_body)
	var list_box := VBoxContainer.new()
	list_box.add_theme_constant_override("separation", 5)
	log_card.add_child(list_box)

	var last_sig_holder: Array[String] = [""]
	var update_fn := func():
		var all_entries: Array[Dictionary] = sim.get_sample_log(true)
		var filtered: Array[Dictionary] = []
		for e in all_entries:
			if _pc_log_filter == "all" or String(e.get("kind", "")) == _pc_log_filter:
				filtered.append(e)
		var sig := "%s:%d:%s" % [
			_pc_log_filter,
			filtered.size(),
			String(filtered[0].get("clock", "")) + String(filtered[0].get("summary", "")) if not filtered.is_empty() else ""
		]
		summary_lbl.text = "Recorded Lab Events: %d matching (%d total in notebook)" % [filtered.size(), all_entries.size()]
		if sig == last_sig_holder[0]:
			return
		last_sig_holder[0] = sig
		for c in list_box.get_children():
			list_box.remove_child(c)
			c.queue_free()
		if filtered.is_empty():
			_add_info("No entries match this filter yet. Dip your handheld probe, run a 15 mL Ion Assay, dose nutrients/pH, run a calibration, or weigh a harvest to populate the notebook.", Color(0.76, 0.82, 0.86), list_box)
			return
		var show_n := mini(60, filtered.size())
		for i in range(show_n):
			var e: Dictionary = filtered[i]
			var ekind := String(e.get("kind", ""))
			var info := _sample_log_tag_info(ekind)
			var row := HBoxContainer.new()
			row.add_theme_constant_override("separation", 8)
			list_box.add_child(row)

			var tag_l := Label.new()
			tag_l.text = String(info["tag"])
			tag_l.custom_minimum_size = Vector2(104, 0)
			tag_l.add_theme_font_size_override("font_size", 12)
			tag_l.add_theme_color_override("font_color", info["col"])
			row.add_child(tag_l)

			var clk_l := Label.new()
			clk_l.text = String(e.get("clock", ""))
			clk_l.custom_minimum_size = Vector2(118, 0)
			clk_l.add_theme_font_size_override("font_size", 12)
			clk_l.add_theme_color_override("font_color", Color(0.70, 0.80, 0.86))
			row.add_child(clk_l)

			var st_txt := String(e.get("station", ""))
			if ekind == "ion_assay" and e.has("crop_key"):
				st_txt = "%s (%s)" % [st_txt, String(e.get("crop_key", "")).capitalize()]
			var txt_l := Label.new()
			txt_l.text = "%s — %s" % [st_txt, String(e.get("summary", ""))]
			txt_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			txt_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			txt_l.add_theme_font_size_override("font_size", 13)
			txt_l.add_theme_color_override("font_color", Color(0.90, 0.94, 0.96))
			row.add_child(txt_l)

	_modal_refresh_fn = update_fn
	update_fn.call()


func _get_sorted_protocol_indices() -> Array[int]:
	var order: Array[int] = []
	for i in range(sim.protocols.size()):
		order.append(i)
	order.sort_custom(func(a: int, b: int) -> bool:
		return String(sim.protocols[a].get("id", "")) < String(sim.protocols[b].get("id", ""))
	)
	return order


func _build_pc_tab_sops() -> void:
	_add_info("Texas Institute for Science and Technology — Martian Agronomy Division  ·  Active tab & SOP stay live 1:1 on your 24\" desk monitor.", Color(0.70, 0.88, 0.95))

	# SOP Selector Strip sorted by official SOP ID (SOP-101, 102, 103, 104, 201, 202)
	var sorted_indices := _get_sorted_protocol_indices()
	var tab_btns: Array[Button] = []
	var sop_row := HBoxContainer.new()
	sop_row.name = "SOPTabRow"
	sop_row.add_theme_constant_override("separation", 6)
	_modal_body.add_child(sop_row)
	for pi in sorted_indices:
		var b := Button.new()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.focus_mode = Control.FOCUS_NONE
		var target_pi := pi
		b.pressed.connect(func():
			_selected_sop_idx = target_pi
			station_viewed.emit("lab_pc", "sops", -1, _selected_sop_idx)
			_rebuild_modal_contents()
		)
		sop_row.add_child(b)
		tab_btns.append(b)

	var idx := clampi(_selected_sop_idx, 0, maxi(0, sim.protocols.size() - 1))
	if sim.protocols.is_empty():
		return
	var sop: Dictionary = sim.protocols[idx]

	var hdr_card := _make_pc_card(_modal_body)
	var doc_hdr := _add_info("", Color(0.58, 0.94, 0.98), hdr_card)
	doc_hdr.add_theme_font_size_override("font_size", 15)
	var obj_lbl := _add_info("", Color(0.90, 0.93, 0.95), hdr_card)
	var spec_lbl := _add_info("", Color(0.96, 0.84, 0.48), hdr_card)

	var split := HBoxContainer.new()
	split.add_theme_constant_override("separation", 12)
	split.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(split)

	# Left column: Numbered Procedure Verification Checklist
	var left_card := _make_pc_card(split)
	_add_section("Procedure Verification Checklist", left_card)
	var step_lbls: Array[Label] = []
	for _st in sop["steps"]:
		step_lbls.append(_add_info("", Color(0.86, 0.90, 0.92), left_card))

	# Right column: Walkthrough Notes Box
	var right_card := _make_pc_card(split, Color(0.055, 0.095, 0.12, 0.95), Color(0.32, 0.68, 0.62, 0.72))
	_add_section("Bench Walkthrough Notes", right_card)
	var notes_lbl := _add_info("", Color(0.84, 0.94, 0.90), right_card)

	var update_fn := func():
		for bi in range(tab_btns.size()):
			var pi: int = sorted_indices[bi]
			var tp: Dictionary = sim.protocols[pi]
			var short_id := String(tp["id"]).replace("TIST-", "")
			var sel := "▸ " if pi == idx else ""
			var chk := " ✓" if bool(tp["complete"]) else ""
			tab_btns[bi].text = sel + short_id + chk
		var cur_sop: Dictionary = sim.protocols[idx]
		var status_str := "VERIFIED COMPLETE" if bool(cur_sop["complete"]) else "IN PROGRESS"
		doc_hdr.text = "%s  —  [%s]\nSponsor: %s" % [String(cur_sop["title"]), status_str, String(cur_sop.get("sponsor", "TIST"))]
		doc_hdr.add_theme_color_override("font_color", Color(0.46, 0.96, 0.64) if bool(cur_sop["complete"]) else Color(0.58, 0.94, 0.98))
		obj_lbl.text = "Objective: " + String(cur_sop.get("objective", ""))
		spec_lbl.text = "Bench Parameters: " + String(cur_sop.get("bench_spec", ""))
		notes_lbl.text = String(cur_sop.get("walkthrough_notes", ""))
		for si in range(cur_sop["steps"].size()):
			var st: Dictionary = cur_sop["steps"][si]
			var sl := step_lbls[si]
			var tag := "[PASS]" if bool(st["done"]) else "[PENDING]"
			sl.text = "%s  Step %d: %s" % [tag, si + 1, String(st["text"])]
			sl.add_theme_color_override("font_color", Color(0.56, 0.94, 0.66) if bool(st["done"]) else Color(0.84, 0.87, 0.90))

	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_pc_tab_inventory() -> void:
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 12)
	cols.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(cols)

	var left_col := VBoxContainer.new()
	left_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_col.add_theme_constant_override("separation", 10)
	cols.add_child(left_col)

	var right_col := VBoxContainer.new()
	right_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_col.add_theme_constant_override("separation", 10)
	cols.add_child(right_col)

	# Stock Jugs Card
	var jug_card := _make_pc_card(left_col)
	_add_section("4-Jug Nutrient & pH Stock Inventory", jug_card)
	var jug_lbls: Dictionary = {}
	for jk in ["part_a", "part_b", "ph_down", "ph_up"]:
		jug_lbls[jk] = _add_info("", Color(0.92, 0.90, 0.78), jug_card)

	# Basalt Rockwool Card
	var rw_card := _make_pc_card(left_col)
	_add_section("Basalt Rockwool Substrate Inventory", rw_card)
	var rw_lbl := _add_info("", Color(0.76, 0.94, 0.82), rw_card)

	# Deployed Hardware Card
	var hw_card := _make_pc_card(right_col)
	_add_section("Deployed Modular Hardware Inventory", hw_card)
	var hw_lbl := _add_info("", Color(0.76, 0.90, 0.98), hw_card)

	# Harvest Totals by Crop Card
	var harv_card := _make_pc_card(right_col)
	_add_section("Weighed Harvest Ledger (By Crop)", harv_card)
	var harv_lbl := _add_info("", Color(0.62, 0.96, 0.72), harv_card)

	var update_fn := func():
		for jk: String in jug_lbls:
			var j: Dictionary = sim.jugs[jk]
			(jug_lbls[jk] as Label).text = "• %s: %.0f / %.0f mL remaining  (%.0f mL dosed)" % [
				String(j["name"]), float(j["remaining_ml"]), float(j["capacity_ml"]), float(j["dosed_ml"])
			]
		rw_lbl.text = "Sterile Plugs Ready: %d\nUsed Plugs (Awaiting Autoclave): %d\nSealed Reserve Packs: %d packs (%d plugs)\nLifetime Autoclave Reclaimed: %d plugs  ·  Fiber Attrition Discarded: %d" % [
			sim.sterile_rockwool_plugs,
			sim.used_rockwool_plugs,
			sim.rockwool_reserve_packs,
			sim.rockwool_reserve_packs * HydroSimScript.ROCKWOOL_PACK_SIZE,
			sim.total_plugs_autoclaved,
			sim.total_plugs_discarded_attrition,
		]
		var nft_chs := 0
		for cid: String in sim.channels:
			if not bool(sim.channels[cid].get("is_dwc", false)):
				nft_chs += 1
		var res_non_dwc := 0
		for rid: String in sim.reservoirs:
			if not bool(sim.reservoirs[rid].get("is_dwc", false)):
				res_non_dwc += 1
		hw_lbl.text = "NFT Racks & Trial Benches: %d\n110 mm NFT Channels: %d\nStandalone / Rack Reservoirs: %d\nAerated DWC Vessels (20L/40L): %d\nMini-DWC Germination Trays: %d\nHorticultural LED Grow Rigs: %d\nActive Living Plants: %d" % [
			sim.racks.size(), nft_chs, res_non_dwc, sim.dwc_units.size(),
			sim.germination_baths.size(), sim.lights.size(), sim.plants.size()
		]
		harv_lbl.text = "Total Weighed Harvest: %.1f g fresh  (%d harvests · %.1f g dry)\n• Waldmann's Green Lettuce: %.1f g\n• Red Robin Dwarf Tomato: %.1f g\n• Norland Potato: %.1f g" % [
			sim.total_harvest_fresh_g, sim.total_harvest_count, sim.total_harvest_dry_g,
			float(sim.harvest_by_crop.get("lettuce", 0.0)),
			float(sim.harvest_by_crop.get("tomato", 0.0)),
			float(sim.harvest_by_crop.get("potato", 0.0)),
		]

	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_pc_tab_utilities() -> void:
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 14)
	cols.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(cols)

	# Left Card: Electricity & Power Breaker
	var elec_card := _make_pc_card(cols, Color(0.06, 0.095, 0.135, 0.95), Color(0.86, 0.72, 0.34, 0.75))
	_add_section("Electricity & Habitat Breaker Telemetry", elec_card)
	var elec_inst := _add_info("", Color(1.0, 0.90, 0.56), elec_card)
	elec_card.add_child(HSeparator.new())
	var elec_proj := _add_info("", Color(0.86, 0.93, 0.98), elec_card)
	elec_card.add_child(HSeparator.new())
	var elec_actual := _add_info("", Color(0.76, 0.94, 0.84), elec_card)

	# Right Card: Reclaimed Habitat Water
	var water_card := _make_pc_card(cols, Color(0.06, 0.10, 0.14, 0.95), Color(0.30, 0.76, 0.94, 0.78))
	_add_section("Reclaimed Habitat Water Telemetry", water_card)
	var water_actual := _add_info("", Color(0.62, 0.90, 1.0), water_card)
	water_card.add_child(HSeparator.new())
	var water_balance := _add_info("", Color(0.82, 0.94, 0.92), water_card)

	var update_fn := func():
		var rep: Dictionary = sim.get_utility_consumption_report()
		elec_inst.text = "Instant Breaker Draw: %.1f W\n24h Duty-Cycle Average: %.1f W  (Elapsed Runtime: %.1f h)" % [
			float(rep["current_power_w"]), float(rep["average_power_w"]), float(rep["elapsed_hours"])
		]
		elec_proj.text = "Projected Consumption Rates:\n• Per Hour: %.3f kWh/hr\n• Per Day (24h): %.2f kWh/day\n• Per Week (7d): %.2f kWh/wk\n• Per Month (30d): %.1f kWh/mo" % [
			float(rep["projected_kwh_per_hour"]),
			float(rep["projected_kwh_per_day"]),
			float(rep["projected_kwh_per_week"]),
			float(rep["projected_kwh_per_month"]),
		]
		elec_actual.text = "Actual Energy Consumed:\n• Last 1 Hour: %.3f kWh\n• Last 24 Hours: %.2f kWh\n• Last 7 Days: %.2f kWh\n• Last 30 Days: %.2f kWh\n• All-Time Total: %.2f kWh" % [
			float(rep["energy_1h"]), float(rep["energy_24h"]),
			float(rep["energy_7d"]), float(rep["energy_30d"]), float(rep["energy_total"]),
		]
		water_actual.text = "Actual Utility Water Drawn:\n• Last 1 Hour: %.2f L\n• Last 24 Hours: %.2f L\n• Last 7 Days: %.2f L\n• Last 30 Days: %.2f L\n• All-Time Drawn: %.2f L" % [
			float(rep["water_1h"]), float(rep["water_24h"]),
			float(rep["water_7d"]), float(rep["water_30d"]), float(rep["water_total"]),
		]
		water_balance.text = "Hydroponic Water Mass Balance:\n• Plant Transpiration Total: %.2f L\n• Drained / Flushed Total: %.2f L" % [
			float(rep["transpired_total_l"]), float(rep["dumped_total_l"])
		]

	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_pc_tab_reference() -> void:
	var refs: Array[Dictionary] = sim.get_all_crop_references()
	var sub_row := HBoxContainer.new()
	sub_row.add_theme_constant_override("separation", 8)
	_modal_body.add_child(sub_row)

	var active_sub := _make_panel_style(Color(0.12, 0.32, 0.24, 0.96), Color(0.42, 0.94, 0.68, 1.0))
	var idle_sub := _make_panel_style(Color(0.07, 0.11, 0.14, 0.92), Color(0.24, 0.44, 0.54, 0.70))
	for r in refs:
		var ck := String(r["key"])
		var b := Button.new()
		b.text = ("▸ " if ck == _pc_ref_crop else "") + String(r["cultivar"])
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_stylebox_override("normal", active_sub if ck == _pc_ref_crop else idle_sub)
		b.pressed.connect(func(): set_pc_ref_crop(ck))
		sub_row.add_child(b)

	var ref: Dictionary = sim.get_crop_reference(_pc_ref_crop)

	var hdr := _make_pc_card(_modal_body)
	var title_l := _add_info("%s  (%s)  —  Ideal System: %s" % [
		String(ref["cultivar"]), String(ref["scientific_name"]), String(ref["ideal_system"])
	], Color(0.56, 0.96, 0.74), hdr)
	title_l.add_theme_font_size_override("font_size", 15)

	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 12)
	cols.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(cols)

	# Left column: Environmental & Chemistry Specs + Propagation + Recommended Hardware
	var left_v := VBoxContainer.new()
	left_v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left_v.add_theme_constant_override("separation", 10)
	cols.add_child(left_v)

	var env_card := _make_pc_card(left_v)
	_add_section("Target Environmental & Solution Ranges", env_card)
	_add_info("• Nutrient EC: %.1f–%.1f dS/m\n• Solution pH: %.1f–%.1f\n• Canopy PPFD: %.0f–%.0f µmol/m²/s\n• Photoperiod: %.0f–%.0f h/day (Recommended: %.0f h)\n• Cabin VPD: %.2f–%.2f kPa\n• Cabin Temperature: %.0f–%.0f °C\n• Crop Cycle Duration: %d–%d days\n• Expected Edible Yield: %s" % [
		float(ref["ec_min"]), float(ref["ec_max"]),
		float(ref["ph_min"]), float(ref["ph_max"]),
		float(ref["ppfd_min"]), float(ref["ppfd_max"]),
		float(ref["photoperiod_min_h"]), float(ref["photoperiod_max_h"]), float(ref["photoperiod_rec_h"]),
		float(ref["vpd_min_kpa"]), float(ref["vpd_max_kpa"]),
		float(ref["temp_min_c"]), float(ref["temp_max_c"]),
		int(ref["cycle_days_min"]), int(ref["cycle_days_max"]),
		String(ref["expected_yield_g"]),
	], Color(0.92, 0.94, 0.96), env_card)

	var hw_card := _make_pc_card(left_v)
	_add_section("Propagation & Recommended Hardware", hw_card)
	_add_info("Propagation: " + String(ref["propagation"]), Color(0.84, 0.92, 0.96), hw_card)
	_add_info("Hardware: " + String(ref["recommended_hardware"]), Color(0.96, 0.86, 0.56), hw_card)

	# Right column: Stage Timeline + Nutrient Uptake Profile + Failure Modes
	var right_v := VBoxContainer.new()
	right_v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_v.add_theme_constant_override("separation", 10)
	cols.add_child(right_v)

	var stage_card := _make_pc_card(right_v)
	_add_section("Growth Stage Timeline", stage_card)
	var st_lines: PackedStringArray = []
	for s_line in ref.get("stage_timeline", []):
		st_lines.append("• " + String(s_line))
	_add_info("\n".join(st_lines), Color(0.84, 0.95, 0.88), stage_card)

	var nut_card := _make_pc_card(right_v)
	_add_section("Nutrient Uptake & Solution Chemistry Profile", nut_card)
	_add_info(String(ref["nutrient_profile"]), Color(0.88, 0.92, 0.95), nut_card)

	var fail_card := _make_pc_card(right_v, Color(0.09, 0.075, 0.085, 0.94), Color(0.82, 0.44, 0.36, 0.72))
	_add_section("Real-World Physiological Failure Modes", fail_card)
	var fm_lines: PackedStringArray = []
	for fm in ref.get("failure_modes", []):
		fm_lines.append("• " + String(fm))
	_add_info("\n".join(fm_lines), Color(0.96, 0.82, 0.76), fail_card)


func _build_pc_tab_ops() -> void:
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 14)
	cols.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_child(cols)

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# Left Card: MarsClock & Bunk Skip
	var time_card := _make_pc_card(cols)
	_add_section("World Clock Sync (MarsClock · 24h 37m Sol)", time_card)
	var clock_info := _add_info("", Color(0.75, 0.94, 1.0), time_card)
	if sim.mars_clock_linked:
		_add_btn_row([
			["Pause", func(): _do_set_clock_paused(true); do_refresh.call()],
			["Live (3.3m/s)", func(): _do_set_clock_rate_min_per_sec(3.3); do_refresh.call()],
			["Fast (20m/s)", func(): _do_set_clock_rate_min_per_sec(20.0); do_refresh.call()],
			["Turbo (80m/s)", func(): _do_set_clock_rate_min_per_sec(80.0); do_refresh.call()],
		], time_card)
	else:
		_add_btn_row([
			["Pause", func(): _do_set_clock_paused(true); do_refresh.call()],
			["1x", func(): sim.paused = false; sim.time_scale = 1.0; do_refresh.call()],
			["60x", func(): sim.paused = false; sim.time_scale = 60.0; do_refresh.call()],
			["600x", func(): sim.paused = false; sim.time_scale = 600.0; do_refresh.call()],
			["3600x", func(): sim.paused = false; sim.time_scale = 3600.0; do_refresh.call()],
		], time_card)

	time_card.add_child(HSeparator.new())
	_add_section("Bunk Time-Skip (Martian Sols · Syncs MarsClock)", time_card)
	_add_btn_row([
		["+¼ Sol", func(): _do_bunk_skip_sols(0.25); do_refresh.call()],
		["+1 Sol", func(): _do_bunk_skip_sols(1.0); do_refresh.call()],
		["+3 Sols", func(): _do_bunk_skip_sols(3.0); do_refresh.call()],
		["+7 Sols", func(): _do_bunk_skip_sols(7.0); do_refresh.call()],
	], time_card)
	var pc_skip_note_lbl := _add_info("", Color(0.55, 0.96, 0.72), time_card)

	# Right Card: H2 Lab HVAC & Canopy Airflow
	var hvac_card := _make_pc_card(cols)
	_add_section("H2 Lab HVAC & Canopy Airflow", hvac_card)
	var climate_lbl := _add_info("", Color(0.76, 0.92, 0.96), hvac_card)
	_add_slider("Cabin Temp (°C)", 16.0, 32.0, 0.5, sim.cabin_temp_c, func(v: float):
		sim.set_cabin_climate(v, sim.cabin_rh, sim.cabin_co2_ppm, sim.canopy_airflow_m_s)
		do_refresh.call()
	, hvac_card)
	_add_slider("Relative Humidity (%)", 30.0, 95.0, 1.0, sim.cabin_rh * 100.0, func(v: float):
		sim.set_cabin_climate(sim.cabin_temp_c, v / 100.0, sim.cabin_co2_ppm, sim.canopy_airflow_m_s)
		do_refresh.call()
	, hvac_card)
	_add_slider("Canopy Airflow Fan (m/s)", 0.05, 0.80, 0.05, sim.canopy_airflow_m_s, func(v: float):
		sim.set_cabin_climate(sim.cabin_temp_c, sim.cabin_rh, sim.cabin_co2_ppm, v)
		do_refresh.call()
	, hvac_card)
	_add_slider("Cabin CO₂ (ppm)", 400.0, 1600.0, 50.0, sim.cabin_co2_ppm, func(v: float):
		sim.set_cabin_climate(sim.cabin_temp_c, sim.cabin_rh, v, sim.canopy_airflow_m_s)
		do_refresh.call()
	, hvac_card)

	var update_fn := func():
		clock_info.text = "%s  |  Status: %s" % [sim.format_clock(), _format_speed_badge()]
		pc_skip_note_lbl.visible = _bunk_skip_note != ""
		pc_skip_note_lbl.text = _bunk_skip_note
		climate_lbl.text = "Temp: %.1f °C · RH: %.0f%% · VPD: %.2f kPa · Airflow: %.2f m/s · CO₂: %.0f ppm" % [
			sim.cabin_temp_c, sim.cabin_rh * 100.0, sim.compute_vpd_kpa(), sim.canopy_airflow_m_s, sim.cabin_co2_ppm
		]

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


# ==============================================================================
# BENCHTOP MULTI-ION PHOTOMETER & REUSABLE 7-ELEMENT ASSAY DISPLAY (STRICT NO-MAGIC)
# ==============================================================================

func _create_ion_assay_panel(parent: Control) -> Dictionary:
	## Build persistent in-place 7-ion assay readout (N, P, K, Ca, Mg, S, Fe).
	## Strictly No-Magic: callers pass only r.get("last_ion_assay", {}) frozen snapshots.
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", _make_panel_style(Color(0.055, 0.088, 0.118, 0.92), Color(0.24, 0.56, 0.66, 0.72)))
	parent.add_child(card)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	card.add_child(vb)

	var note_lbl := Label.new()
	note_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note_lbl.add_theme_font_size_override("font_size", 12)
	note_lbl.add_theme_color_override("font_color", Color(0.98, 0.78, 0.42))
	note_lbl.visible = false
	vb.add_child(note_lbl)

	var meta_lbl := Label.new()
	meta_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	meta_lbl.add_theme_font_size_override("font_size", 12)
	meta_lbl.add_theme_color_override("font_color", Color(0.76, 0.84, 0.88))
	vb.add_child(meta_lbl)

	var table_box := VBoxContainer.new()
	table_box.add_theme_constant_override("separation", 3)
	vb.add_child(table_box)

	var elem_rows := {}
	for e: String in HydroSimScript.ELEMENTS:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		table_box.add_child(row)

		var name_l := Label.new()
		name_l.text = String(HydroSimScript.ELEMENT_LABELS.get(e, e))
		name_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		name_l.add_theme_font_size_override("font_size", 12)
		name_l.add_theme_color_override("font_color", Color(0.86, 0.91, 0.95))
		row.add_child(name_l)

		var val_l := Label.new()
		val_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		val_l.custom_minimum_size = Vector2(188, 0)
		val_l.add_theme_font_size_override("font_size", 12)
		val_l.add_theme_color_override("font_color", Color(0.94, 0.96, 0.98))
		row.add_child(val_l)

		var st_l := Label.new()
		st_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		st_l.custom_minimum_size = Vector2(54, 0)
		st_l.add_theme_font_size_override("font_size", 12)
		row.add_child(st_l)

		elem_rows[e] = {"val": val_l, "status": st_l}

	var chem_lbl := Label.new()
	chem_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	chem_lbl.add_theme_font_size_override("font_size", 12)
	chem_lbl.add_theme_color_override("font_color", Color(0.72, 0.86, 0.90))
	vb.add_child(chem_lbl)

	return {
		"card": card,
		"note_lbl": note_lbl,
		"meta_lbl": meta_lbl,
		"table_box": table_box,
		"elem_rows": elem_rows,
		"chem_lbl": chem_lbl,
	}


func _update_ion_assay_panel(panel: Dictionary, assay: Dictionary, note_text: String = "") -> void:
	var note_lbl: Label = panel["note_lbl"]
	var meta_lbl: Label = panel["meta_lbl"]
	var table_box: VBoxContainer = panel["table_box"]
	var elem_rows: Dictionary = panel["elem_rows"]
	var chem_lbl: Label = panel["chem_lbl"]

	note_lbl.visible = note_text != ""
	note_lbl.text = note_text

	if assay.is_empty() or not bool(assay.get("ok", false)):
		meta_lbl.text = "No ion assay on record. Run a 15 mL assay here or at the benchtop Ion Photometer."
		meta_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))
		table_box.visible = false
		chem_lbl.visible = false
		return

	var crop_disp := String(assay.get("crop_key", "lettuce")).capitalize()
	meta_lbl.text = "Assayed: %s  ·  Profile: %s\nAt Assay: EC %.2f dS/m  ·  pH %.2f  ·  Temp %.1f °C  ·  DO %.1f mg/L" % [
		String(assay.get("clock", "")),
		crop_disp,
		float(assay.get("ec", 0.0)),
		float(assay.get("ph", 0.0)),
		float(assay.get("temp_c", 0.0)),
		float(assay.get("do_mg_l", 0.0)),
	]
	meta_lbl.add_theme_color_override("font_color", Color(0.54, 0.94, 0.84))
	table_box.visible = true
	chem_lbl.visible = true

	var ppm_map: Dictionary = assay.get("ppm", {})
	var targets: Dictionary = assay.get("targets", {})
	var status_map: Dictionary = assay.get("status", {})

	for e: String in HydroSimScript.ELEMENTS:
		if not elem_rows.has(e):
			continue
		var rinfo: Dictionary = elem_rows[e]
		var val_l: Label = rinfo["val"]
		var st_l: Label = rinfo["status"]
		var p_val := float(ppm_map.get(e, 0.0))
		var band: Array = targets.get(e, [0.0, 0.0])
		var lo := float(band[0]) if band.size() >= 2 else 0.0
		var hi := float(band[1]) if band.size() >= 2 else 0.0
		if e == "Fe":
			val_l.text = "%.2f ppm  (%.1f–%.1f)" % [p_val, lo, hi]
		elif e == "P" or e == "Mg" or e == "S":
			val_l.text = "%.1f ppm  (%.0f–%.0f)" % [p_val, lo, hi]
		else:
			val_l.text = "%.1f ppm  (%.0f–%.0f)" % [p_val, lo, hi]

		var st := String(status_map.get(e, "OK"))
		st_l.text = "[%s]" % st
		if st == "LOW":
			st_l.add_theme_color_override("font_color", Color(0.98, 0.76, 0.34))
		elif st == "HIGH":
			st_l.add_theme_color_override("font_color", Color(0.98, 0.48, 0.42))
		else:
			st_l.add_theme_color_override("font_color", Color(0.45, 0.96, 0.62))

	chem_lbl.text = "NH₄⁺ Share of N: %.1f%%  ·  Ballast Salts: %.1f ppm  ·  Sample Drawn: %.0f mL" % [
		float(assay.get("nh4_pct", 0.0)),
		float(assay.get("ballast_ppm", 0.0)),
		float(assay.get("sample_ml", HydroSimScript.ION_ASSAY_SAMPLE_L * 1000.0)),
	]


func _build_ion_photometer_modal() -> void:
	_modal_title.text = "Benchtop Multi-Ion Photometer"
	_add_info("Inline EC meters measure total dissolved salts, whereas a 15 mL colorimetric Ion Photometer assay resolves all 7 individual elements (N, P, K, Ca, Mg, S, Fe) against crop target bands and logs every reading to the Lab PC Sample Log.", Color(0.74, 0.92, 0.96))

	var res_ids: Array[String] = []
	for rid: String in sim.reservoirs:
		res_ids.append(rid)
	res_ids.sort()

	if res_ids.is_empty():
		_add_section("Active Reservoirs & DWC Vessels")
		_add_info("No reservoirs or DWC vessels are currently placed in the lab. Enter Build Mode [B] to place an NFT rack sump or DWC bucket first.", Color(0.84, 0.88, 0.90))
		_modal_refresh_fn = Callable()
		return

	if _photometer_res_id == "" or not sim.reservoirs.has(_photometer_res_id):
		_photometer_res_id = res_ids[0]

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	var run_for_res := func(rid: String):
		_photometer_res_id = rid
		var res := sim.run_ion_assay(rid)
		if bool(res.get("ok", false)):
			_photometer_note = "15 mL colorimetric assay complete for %s — logged to Lab PC Sample Log." % String(res.get("res_label", rid))
		else:
			_photometer_note = String(res.get("error", "Unable to run ion assay."))
		do_refresh.call()

	_add_section("1 · Select Reservoir or DWC Vessel & Run 15 mL Assay")
	var active_style := _make_panel_style(Color(0.10, 0.28, 0.34, 0.96), Color(0.42, 0.92, 0.96, 1.0))
	var idle_style := _make_panel_style(Color(0.07, 0.11, 0.15, 0.92), Color(0.24, 0.44, 0.54, 0.72))

	var sel_btns: Dictionary = {}
	for rid: String in res_ids:
		var target_rid := rid
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		_modal_body.add_child(row)

		var sel_btn := Button.new()
		sel_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sel_btn.focus_mode = Control.FOCUS_NONE
		var select_cb := func():
			_photometer_res_id = target_rid
			_photometer_note = ""
			do_refresh.call()
		sel_btn.pressed.connect(select_cb)
		row.add_child(sel_btn)
		sel_btns[target_rid] = sel_btn

		var run_btn := Button.new()
		run_btn.text = "Run 15 mL Assay"
		run_btn.custom_minimum_size = Vector2(142, 0)
		run_btn.focus_mode = Control.FOCUS_NONE
		var assay_cb := func():
			run_for_res.call(target_rid)
		run_btn.pressed.connect(assay_cb)
		row.add_child(run_btn)

	_modal_body.add_child(HSeparator.new())
	_add_section("2 · Last Measured 7-Ion Breakdown (Frozen Assay Snapshot)")
	var sel_hdr_lbl := _add_info("", Color(0.92, 0.96, 0.98))
	var assay_panel := _create_ion_assay_panel(_modal_body)

	var run_selected_cb := func():
		if _photometer_res_id != "" and sim.reservoirs.has(_photometer_res_id):
			run_for_res.call(_photometer_res_id)
	_add_btn_row([
		["Run 15 mL Ion Assay on Selected Vessel", run_selected_cb],
	])

	var update_fn := func():
		if sim.reservoirs.size() != res_ids.size():
			_rebuild_modal_contents()
			return
		for rid: String in res_ids:
			if not sim.reservoirs.has(rid):
				_rebuild_modal_contents()
				return
			var rr: Dictionary = sim.reservoirs[rid]
			var is_sel := rid == _photometer_res_id
			var sb: Button = sel_btns[rid]
			var last_a: Dictionary = rr.get("last_ion_assay", {})
			var stamp := (" · " + String(last_a.get("clock", ""))) if bool(last_a.get("ok", false)) else " · Unassayed"
			sb.text = ("%s%s (%.1f L%s)" % [("▸ " if is_sel else ""), String(rr["label"]), float(rr["water_l"]), stamp])
			sb.add_theme_stylebox_override("normal", active_style if is_sel else idle_style)

		if not sim.reservoirs.has(_photometer_res_id):
			_photometer_res_id = res_ids[0]
		var cur_r: Dictionary = sim.reservoirs[_photometer_res_id]
		var kind_tag := "Aerated DWC Vessel" if bool(cur_r.get("is_dwc", false)) else "NFT Reservoir Sump"
		sel_hdr_lbl.text = "Selected Vessel: %s  (%s · %.1f / %.0f L)" % [
			String(cur_r["label"]), kind_tag, float(cur_r["water_l"]), float(cur_r["capacity_l"])
		]
		var frozen_assay: Dictionary = cur_r.get("last_ion_assay", {})
		_update_ion_assay_panel(assay_panel, frozen_assay, _photometer_note)

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_dwc_unit_modal() -> void:
	if not sim.dwc_units.has(_modal_target_id):
		close_modal()
		return
	var u: Dictionary = sim.dwc_units[_modal_target_id]
	var res_id := String(u["reservoir_id"])
	var ch_id := String(u["channel_id"])
	var led_id := String(u["light_id"])
	var cap_l := float(u["capacity_l"])
	var gap_max := float(u["air_gap_max_l"])
	var opt_gap := gap_max - 1.5
	_dwc_note = ""
	_modal_title.text = String(u["label"])

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# 1. Physical Water Level & Upper Basket Rim (Strict No-Magic — neutral physical cues only)
	_add_section("1 · Vessel Water Level (Upper Basket Rim = %.0f L)" % gap_max)
	var wl_lbl := _add_info("", Color(0.58, 0.88, 1.0))
	var fill_rim_cb := func():
		var cur_w := float(sim.reservoirs[res_id]["water_l"])
		if cur_w < opt_gap:
			sim.fill_reservoir_utility(res_id, opt_gap - cur_w)
		elif cur_w > opt_gap:
			sim.drain_reservoir_water(res_id, cur_w - opt_gap)
		do_refresh.call()
	_add_btn_row([
		["+2 L", func(): sim.fill_reservoir_utility(res_id, 2.0); do_refresh.call()],
		["+5 L", func(): sim.fill_reservoir_utility(res_id, 5.0); do_refresh.call()],
		["Fill Below Rim (%.0f L)" % opt_gap, fill_rim_cb],
		["Fill Full (%.0f L)" % cap_l, func(): sim.fill_reservoir_utility(res_id, cap_l); do_refresh.call()],
	])
	var dwc_drain_btns := _add_btn_row([
		["Drain -2 L", func(): sim.drain_reservoir_water(res_id, 2.0); do_refresh.call()],
		["Drain -5 L", func(): sim.drain_reservoir_water(res_id, 5.0); do_refresh.call()],
		["Flush & Scrub Bucket", func(): sim.dump_reservoir(res_id); do_refresh.call()],
	])
	_register_tutorial_btn(dwc_drain_btns[0], "dwc_drain")
	_register_tutorial_btn(dwc_drain_btns[1], "dwc_drain")

	# 2. Planting Baskets & Visual Crop Inspection (Multi-Harvest Tomato Flush + Clear Support)
	_modal_body.add_child(HSeparator.new())
	_add_section("2 · Upper Baskets — Plant, Pick Flushes & Clear")
	var dwc_started_lbl := _add_info("", Color(0.96, 0.88, 0.56))
	var ch: Dictionary = sim.channels[ch_id]
	var site_cnt := int(ch["site_count"])
	var site_lbls: Array[Label] = []
	var site_plant_rows: Array[HBoxContainer] = []
	var site_action_rows: Array[HBoxContainer] = []
	var site_harvest_btns: Array[Button] = []
	var site_clear_btns: Array[Button] = []

	for si in range(site_cnt):
		var sidx := si
		var sl := _add_info("", Color(0.72, 0.96, 0.78))
		site_lbls.append(sl)

		var prow := HBoxContainer.new()
		prow.add_theme_constant_override("separation", 6)
		_modal_body.add_child(prow)
		for crop_pair in [["Plant Dwarf Tomato", "tomato"], ["Plant Seed Potato", "potato"], ["Plant Lettuce", "lettuce"]]:
			var b := Button.new()
			b.text = String(crop_pair[0])
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			b.focus_mode = Control.FOCUS_NONE
			var ck := String(crop_pair[1])
			var seed_cb := func():
				var sres := sim.seed_dwc_site(_modal_target_id, sidx, ck)
				_dwc_note = String(sres.get("note", sres.get("reason", "")))
				do_refresh.call()
			b.pressed.connect(seed_cb)
			prow.add_child(b)
		site_plant_rows.append(prow)

		var arow := HBoxContainer.new()
		arow.add_theme_constant_override("separation", 6)
		_modal_body.add_child(arow)

		var harvest_basket_cb := func():
			var cur_c: Dictionary = sim.channels[ch_id]
			var pid := String(cur_c["site_plants"][sidx])
			if pid == "" or not sim.plants.has(pid):
				return
			var hres := sim.harvest_plant(pid)
			if bool(hres.get("ok", false)):
				_play_sfx("sfx_harvest_snip")
				var qn := String(hres.get("quality_note", ""))
				var ck_h := String(hres.get("crop_key", ""))
				var flush_note := ""
				if ck_h == "tomato" and sim.plants.has(pid):
					var p_after: Dictionary = sim.plants[pid]
					var hc_a := int(p_after.get("harvest_count", 0))
					if String(p_after.get("stage", "")) == "senescent":
						flush_note = " — Flush %d/%d complete (bush spent; Pull/Clear to replant)" % [hc_a, HydroSimScript.TOMATO_MAX_FLUSHES]
					else:
						flush_note = " — Flush %d/%d picked (bush stays alive & reflowering!)" % [hc_a, HydroSimScript.TOMATO_MAX_FLUSHES]
				_dwc_note = "Weighed Harvest (%s): %.1f g fresh%s%s" % [
					ck_h.capitalize(), float(hres.get("fresh_g", 0.0)),
					(" — " + qn) if qn != "" else "", flush_note
				]
			else:
				_dwc_note = String(hres.get("reason", "Not ready to harvest yet."))
			do_refresh.call()
		var hbtn := Button.new()
		hbtn.text = "Harvest & Weigh Basket #%d" % (si + 1)
		hbtn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hbtn.focus_mode = Control.FOCUS_NONE
		hbtn.pressed.connect(harvest_basket_cb)
		arow.add_child(hbtn)

		var clear_basket_cb := func():
			var cur_c: Dictionary = sim.channels[ch_id]
			var pid := String(cur_c["site_plants"][sidx])
			if pid == "" or not sim.plants.has(pid):
				return
			var cres := sim.clear_plant(pid)
			if bool(cres.get("ok", false)):
				_dwc_note = "Pulled & cleared Basket #%d%s." % [
					sidx + 1, " (+1 used rockwool plug recovered)" if bool(cres.get("used_plug_recovered", false)) else ""
				]
			do_refresh.call()
		var cbtn := Button.new()
		cbtn.text = "Pull / Clear Plant"
		cbtn.custom_minimum_size = Vector2(148, 0)
		cbtn.focus_mode = Control.FOCUS_NONE
		cbtn.pressed.connect(clear_basket_cb)
		arow.add_child(cbtn)

		site_action_rows.append(arow)
		site_harvest_btns.append(hbtn)
		site_clear_btns.append(cbtn)

	var dwc_bulk_row: HBoxContainer = null
	if site_cnt > 1:
		var bulk_harv_dwc_cb := func():
			var hr := sim.harvest_dwc_unit(_modal_target_id)
			if bool(hr.get("ok", false)) and int(hr.get("harvested_count", 0)) > 0:
				_play_sfx("sfx_harvest_snip")
			_dwc_note = String(hr.get("note", ""))
			do_refresh.call()
		var bulk_clr_dwc_cb := func():
			var cr := sim.clear_dwc_unit(_modal_target_id)
			_dwc_note = String(cr.get("note", ""))
			do_refresh.call()
		var b_btns := _add_btn_row([
			["Harvest All Ripe", bulk_harv_dwc_cb],
			["Clear All Baskets", bulk_clr_dwc_cb],
		])
		dwc_bulk_row = b_btns[0].get_parent() as HBoxContainer

	var dwc_note_lbl := _add_info("", Color(0.98, 0.84, 0.50))

	# 3. Air-Stone Pump, Nutrients, Probe & Overhead LED
	_modal_body.add_child(HSeparator.new())
	_add_section("3 · Air-Stone Pump, Chemistry & Overhead LED")
	var air_lbl := _add_info("", Color(0.55, 0.96, 0.65))
	var air_toggle_cb := func():
		var rr: Dictionary = sim.reservoirs[res_id]
		if bool(rr["pump_fault"]):
			sim.repair_pump(res_id)
		else:
			sim.set_pump_on(res_id, not bool(rr["pump_on"]))
		do_refresh.call()
	var air_row_btns := _add_btn_row([
		["Turn Air-Stone ON", air_toggle_cb],
		["Hand-Measure (EC/pH/Temp)", func(): sim.record_handheld_reading(res_id); do_refresh.call()],
	])
	var air_btn: Button = air_row_btns[0]
	_register_tutorial_btn(air_row_btns[1], "res_manual_read")
	var meter_lbl := _add_info("", Color(0.76, 0.82, 0.86))

	_add_btn_row([
		["+50 mL Part A", func(): sim.dose_reservoir_from_jug(res_id, "part_a", 50.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
		["+50 mL Part B", func(): sim.dose_reservoir_from_jug(res_id, "part_b", 50.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
		["+3 mL pH-Down", func(): sim.dose_reservoir_from_jug(res_id, "ph_down", 3.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
		["+3 mL pH-Up", func(): sim.dose_reservoir_from_jug(res_id, "ph_up", 3.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
	])
	_add_btn_row([
		["Full Reservoir & 4-Head Peristaltic Rules", func(): navigate_to_station("reservoir", res_id)],
		["Adjust Overhead LED", func(): navigate_to_station("light", led_id)],
	])

	# 3B. Phase 2 Upgrades: Cal Daytime ROSA TOU & Keiko Compost Mineral-Tea
	var dwc_tou_cb := func():
		var cur_tou := bool(sim.dwc_units[_modal_target_id].get("tou_daytime_only", false))
		var tres: Dictionary = sim.set_unit_tou_daytime(_modal_target_id, not cur_tou)
		_dwc_note = String(tres.get("note", tres.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if bool(tres.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var dwc_tou_btn: Button = _add_btn_row([["Daytime ROSA TOU (08:00–17:00 · $106.63/kWh)", dwc_tou_cb]])[0]
	dwc_tou_btn.name = "DaytimeROSA_TOUBtn"
	var dwc_tou_hint := _add_info("", Color(0.94, 0.78, 0.44))
	dwc_tou_hint.add_theme_font_size_override("font_size", 12)

	var dwc_keiko_box := VBoxContainer.new()
	dwc_keiko_box.name = "KeikoCompostControls"
	dwc_keiko_box.add_theme_constant_override("separation", 4)
	_modal_body.add_child(dwc_keiko_box)
	var dwc_keiko_lbl := _add_info("", Color(0.58, 0.94, 0.72), dwc_keiko_box)
	dwc_keiko_lbl.add_theme_font_size_override("font_size", 12)
	var dwc_compost_cb := func():
		var res := sim.compost_harvest_waste(_modal_target_id)
		_dwc_note = String(res.get("note", res.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if bool(res.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var dwc_brew_cb := func():
		var res := sim.brew_compost_tea()
		_dwc_note = String(res.get("note", res.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if bool(res.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var dwc_dose_tea_cb := func():
		var res := sim.dose_compost_tea(_modal_target_id, 100.0)
		_dwc_note = String(res.get("note", res.get("error", "")))
		_play_sfx("sfx_peristaltic_dose" if bool(res.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var dwc_keiko_btns := _add_btn_row([
		["Compost Harvest Waste", dwc_compost_cb],
		["Brew Mineral Tea", dwc_brew_cb],
		["Dose Mineral Tea (+100 mL)", dwc_dose_tea_cb],
	], dwc_keiko_box)
	var dwc_brew_btn: Button = dwc_keiko_btns[1]
	var dwc_tea_btn: Button = dwc_keiko_btns[2]

	# 4. Benchtop Multi-Ion Assay (15 mL frozen 7-element snapshot — strictly No-Magic)
	_modal_body.add_child(HSeparator.new())
	_add_section("4 · Ion Assay (15 mL · 7-Element Breakdown)")
	var run_dwc_ion_cb := func():
		var res := sim.run_ion_assay(res_id)
		if bool(res.get("ok", false)):
			_dwc_ion_note = "15 mL ion assay logged to Lab PC Sample Log."
		else:
			_dwc_ion_note = String(res.get("error", "Unable to run ion assay."))
		do_refresh.call()
	_add_btn_row([["Run Ion Assay (15 mL)", run_dwc_ion_cb]])
	var dwc_ion_panel := _create_ion_assay_panel(_modal_body)

	var update_fn := func():
		if not sim.dwc_units.has(_modal_target_id) or not sim.reservoirs.has(res_id):
			close_modal()
			return
		var cur_r: Dictionary = sim.reservoirs[res_id]
		var wl_st := sim.get_dwc_waterline_status(res_id)
		wl_lbl.text = "Volume: %.1f / %.0f L  ·  %s\nClarity: %s  ·  Sediment: %s" % [
			float(cur_r["water_l"]), cap_l, String(wl_st["label"]),
			sim.describe_water_clarity_visual(cur_r), sim.describe_tank_sediment_visual(cur_r)
		]
		var z := String(wl_st["zone"])
		if z == "low" or z == "dry":
			wl_lbl.add_theme_color_override("font_color", Color(0.94, 0.82, 0.46))
		else:
			wl_lbl.add_theme_color_override("font_color", Color(0.58, 0.88, 1.0))

		var cur_u: Dictionary = sim.dwc_units[_modal_target_id]
		var dwc_sol := int(cur_u.get("started_sol", 0))
		var dwc_badge := _format_sol_date_badge(dwc_sol, String(cur_u.get("started_date", "")))
		dwc_started_lbl.visible = dwc_badge != ""
		if dwc_badge != "":
			dwc_started_lbl.text = "Lid Tag · Started: %s" % dwc_badge

		var cur_ch: Dictionary = sim.channels[ch_id]
		var any_occ := false
		for si in range(site_cnt):
			var pid := String(cur_ch["site_plants"][si])
			if pid == "" or not sim.plants.has(pid):
				site_lbls[si].text = "Basket #%d: Empty — select a crop to plant below." % (si + 1)
				site_lbls[si].add_theme_color_override("font_color", Color(0.84, 0.88, 0.90))
				site_plant_rows[si].visible = true
				site_action_rows[si].visible = false
			else:
				any_occ = true
				var p: Dictionary = sim.plants[pid]
				var p_ck := String(p.get("crop_key", "lettuce"))
				var p_st := String(p.get("stage", ""))
				var p_alive := bool(p.get("alive", false))
				var p_badge := _format_sol_date_badge(int(p.get("planted_sol", 0)), String(p.get("planted_date", "")))
				var planted_line := ("\nPlanted: %s" % p_badge) if p_badge != "" else ""
				var extra_line := ("\n" + _format_tomato_flush_status(p)) if p_ck == "tomato" else ""
				site_lbls[si].text = "Basket #%d — %s%s\nVisual Stage: %s\nFoliage: %s\nRoots / Upper Basket: %s%s" % [
					si + 1, String(p["cultivar"]), extra_line, sim.describe_plant_stage_visual(p),
					sim.describe_plant_foliage_visual(p), sim.describe_plant_roots_visual(p), planted_line
				]
				if not p_alive:
					site_lbls[si].add_theme_color_override("font_color", Color(0.95, 0.42, 0.35))
				elif p_st == "senescent":
					site_lbls[si].add_theme_color_override("font_color", Color(0.94, 0.78, 0.44))
				else:
					site_lbls[si].add_theme_color_override("font_color", Color(0.66, 0.96, 0.72))
				site_plant_rows[si].visible = false
				site_action_rows[si].visible = true
				var hbtn: Button = site_harvest_btns[si]
				if p_ck == "tomato":
					var hc := int(p.get("harvest_count", 0))
					var max_f := HydroSimScript.TOMATO_MAX_FLUSHES
					if not p_alive:
						hbtn.text = "Harvest Ripe Tomatoes (Dead)"
						hbtn.disabled = true
					elif p_st == "senescent" or hc >= max_f:
						hbtn.text = "Spent (%d/%d Flushes Picked)" % [mini(hc, max_f), max_f]
						hbtn.disabled = true
					elif p_st == "harvestable":
						hbtn.text = "Harvest Ripe Tomatoes (Flush %d/%d)" % [hc + 1, max_f]
						hbtn.disabled = false
					else:
						hbtn.text = "Harvest Ripe Tomatoes (Flush %d/%d · Ripening)" % [hc + 1, max_f]
						hbtn.disabled = true
				else:
					hbtn.text = "Harvest & Weigh Basket #%d" % (si + 1)
					hbtn.disabled = not p_alive
		if dwc_bulk_row != null:
			dwc_bulk_row.visible = any_occ

		dwc_note_lbl.visible = _dwc_note != ""
		dwc_note_lbl.text = _dwc_note

		var faulted := bool(cur_r["pump_fault"])
		var air_on := bool(cur_r["pump_on"]) and not faulted
		air_lbl.text = "Air-Stone Aerator: %s (%.1f W)  ·  4-Head Doser: %s" % [
			"FAULTED" if faulted else ("BUBBLING" if air_on else "OFF"),
			float(cur_r["pump_watts"]),
			("ENABLED" if bool(cur_r["peristaltic_enabled"]) else "STANDBY") if bool(cur_r["peristaltic_installed"]) else "Not Mounted"
		]
		air_lbl.add_theme_color_override("font_color", Color(0.55, 0.96, 0.65) if air_on else Color(0.86, 0.88, 0.90))
		air_btn.text = "Repair Air Pump" if faulted else ("Turn Air-Stone OFF" if air_on else "Turn Air-Stone ON")

		if bool(cur_r.get("has_manual_reading", false)):
			meter_lbl.text = "Last Probe (%s): EC %.2f dS/m · pH %.2f · Temp %.1f °C" % [
				String(cur_r["last_measured_clock"]), float(cur_r["last_measured_ec"]),
				float(cur_r["last_measured_ph"]), float(cur_r["last_measured_temp"])
			]
			meter_lbl.add_theme_color_override("font_color", Color(0.55, 0.96, 0.72))
		else:
			meter_lbl.text = "Unmeasured — dip handheld probe to read EC, pH & water temp."
			meter_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))

		_update_ion_assay_panel(dwc_ion_panel, cur_r.get("last_ion_assay", {}), _dwc_ion_note)

		var cal_ok := bool(sim.earth_mode) or sim.economy == null or sim.economy.is_unlock_active("cal_tou_unlocked")
		var cur_tou := bool(cur_u.get("tou_daytime_only", false))
		dwc_tou_btn.disabled = not cal_ok
		dwc_tou_btn.text = ("Daytime ROSA TOU (08:00–17:00 · $106.63/kWh): %s" % ("ON" if cur_tou else "OFF")) if cal_ok else "Daytime ROSA TOU (08:00–17:00 · $106.63/kWh) [Locked]"
		dwc_tou_hint.visible = not cal_ok
		dwc_tou_hint.text = "Unlock via Cal (H1 B-01 NOC)"

		var keiko_ok := sim.economy != null and sim.economy.is_unlock_active("keiko_compost_unlocked")
		dwc_keiko_box.visible = keiko_ok
		if keiko_ok:
			dwc_keiko_lbl.text = "Keiko Compost Mineral-Tea — Biomass: %.2f kg  ·  Mineral Tea Stock: %.0f mL" % [sim.compost_biomass_kg, sim.compost_tea_ml]
			dwc_brew_btn.disabled = sim.compost_biomass_kg < 0.02
			dwc_tea_btn.disabled = sim.compost_tea_ml < 1.0

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_water_tap_modal() -> void:
	_modal_title.text = "Lab Stainless Utility Sink"
	_add_info("Reclaimed habitat water line (pressurized lab utility sink).\nFill or drain your graduated 10 L carboy right inside the Agronomy Lab.")
	_add_section("Carried Graduated Carboy")
	var fill_lbl := _add_info("", Color(0.58, 0.88, 1.0))

	var update_fn := func():
		fill_lbl.text = "Current fill: %.2f / %.0f L   (Total drawn: %.1f L)" % [
			sim.carboy_water_l, sim.carboy_capacity_l, sim.total_water_drawn_l
		]
	_modal_refresh_fn = update_fn
	update_fn.call()

	_add_btn_row([
		["+2 L", func(): sim.draw_utility_water(2.0); refresh_status(); update_fn.call()],
		["+5 L", func(): sim.draw_utility_water(5.0); refresh_status(); update_fn.call()],
		["Fill Carboy (10 L)", func(): sim.draw_utility_water(10.0); refresh_status(); update_fn.call()],
	])
	_add_btn_row([
		["Empty Carboy Down Sink Drain", func(): sim.empty_carboy(); refresh_status(); update_fn.call()],
	])


func _build_reservoir_modal() -> void:
	if not sim.reservoirs.has(_modal_target_id):
		close_modal()
		return
	var r: Dictionary = sim.reservoirs[_modal_target_id]
	_modal_title.text = String(r["label"])

	# 1. Water volume & direct Alpha utility fill / drain (zero 10L-carboy walking tedium)
	_add_section("1 · Water Fill (Lab Utility Line / Direct Pitcher)")
	var water_lbl := _add_info("", Color(0.58, 0.88, 1.0))
	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	var cap_l := float(r["capacity_l"])
	var fill_btns := _add_btn_row([
		["+5 L", func(): sim.fill_reservoir_utility(_modal_target_id, 5.0); do_refresh.call()],
		["+10 L", func(): sim.fill_reservoir_utility(_modal_target_id, 10.0); do_refresh.call()],
		["Fill Full (%.0f L)" % cap_l, func(): sim.fill_reservoir_utility(_modal_target_id, cap_l); do_refresh.call()],
	])
	_register_tutorial_btn(fill_btns[1], "res_fill")
	_register_tutorial_btn(fill_btns[2], "res_fill")
	var drain_btns := _add_btn_row([
		["Drain -5 L", func(): sim.drain_reservoir_water(_modal_target_id, 5.0); do_refresh.call()],
		["Dump / Flush & Scrub Tank", func(): sim.dump_reservoir(_modal_target_id); do_refresh.call()],
	])
	_register_tutorial_btn(drain_btns[1], "res_flush")

	# 2. 4-Jug Manual Dosing (Part A / Part B / pH-Down / pH-Up)
	_modal_body.add_child(HSeparator.new())
	_add_section("2 · 4-Jug Manual Nutrient & pH Dosing (100× ½-Hoagland)")
	_add_info("Mix Part A into circulating water and let it dilute before adding Part B — dosing undiluted A + B together causes milky CaSO₄ precipitation!")
	var jug_lbls: Dictionary = {}
	for jkey in ["part_a", "part_b", "ph_down", "ph_up"]:
		jug_lbls[jkey] = _add_info("", Color(0.92, 0.88, 0.72))
		var jk: String = jkey
		if jk == "ph_down" or jk == "ph_up":
			var ph_btns := _add_btn_row([
				["+1 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 1.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
				["+3 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 3.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
				["+10 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 10.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
			])
			if jk == "ph_down":
				for pb: Button in ph_btns:
					_register_tutorial_btn(pb, "res_dose_ph_down")
		else:
			var npk_btns := _add_btn_row([
				["+10 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 10.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
				["+50 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 50.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
				["+100 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 100.0); _play_sfx("sfx_peristaltic_dose"); do_refresh.call()],
			])
			if jk == "part_a":
				_register_tutorial_btn(npk_btns[1], "res_dose_a")
			elif jk == "part_b":
				_register_tutorial_btn(npk_btns[1], "res_dose_b")

	# 3. Handheld Probe Manual Measurement (point-in-time frozen snapshot only — no magic live EC/pH!)
	_modal_body.add_child(HSeparator.new())
	_add_section("3 · Handheld Probe (Manual Measurement)")
	var sample_cb := func():
		sim.record_handheld_reading(_modal_target_id)
		do_refresh.call()
	var sample_btns := _add_btn_row([["Hand-Measure (EC / pH / Temp)", sample_cb]])
	_register_tutorial_btn(sample_btns[0], "res_manual_read")
	var meter_lbl := _add_info("", Color(0.76, 0.82, 0.86))

	# 3B. Multi-Ion Photometer Assay (15 mL frozen 7-element snapshot — strictly No-Magic)
	_modal_body.add_child(HSeparator.new())
	_add_section("3B · Ion Assay (15 mL · Multi-Ion Photometer)")
	var run_res_ion_cb := func():
		var res := sim.run_ion_assay(_modal_target_id)
		if bool(res.get("ok", false)):
			_res_ion_note = "15 mL ion assay logged to Lab PC Sample Log."
		else:
			_res_ion_note = String(res.get("error", "Unable to run ion assay."))
		do_refresh.call()
	_add_btn_row([["Run Ion Assay (15 mL)", run_res_ion_cb]])
	var res_ion_panel := _create_ion_assay_panel(_modal_body)

	# 4. Circulation Pump
	_modal_body.add_child(HSeparator.new())
	_add_section("4 · Mag-Drive Circulation Pump (%.0f W · %.1f L/min)" % [float(r["pump_watts"]), float(r["pump_flow_lpm"])])
	var pump_lbl := _add_info("", Color(0.55, 0.96, 0.65))
	var pump_btn: Button = null
	var fault_btn: Button = null
	var pump_toggle_cb := func():
		if bool(r["pump_fault"]):
			sim.repair_pump(_modal_target_id)
		else:
			sim.set_pump_on(_modal_target_id, not bool(r["pump_on"]))
		do_refresh.call()
	var fault_cb := func():
		sim.trigger_pump_fault(_modal_target_id)
		do_refresh.call()
	var p_btns := _add_btn_row([
		["Turn Pump ON", pump_toggle_cb],
		["Simulate Fault", fault_cb],
	])
	pump_btn = p_btns[0]
	fault_btn = p_btns[1]
	_register_tutorial_btn(pump_btn, "res_pump_toggle")

	# 5. Optional 4-Head Rule-Based Peristaltic Auto-Dosing Controller
	_modal_body.add_child(HSeparator.new())
	_add_section("5 · 4-Head Peristaltic Dosing Controller (Rule Triggers)")
	var peri_installed := bool(r["peristaltic_installed"])
	var peri_lbl: Label = null
	var peri_toggle_btn: Button = null
	var doser_v2_btn: Button = null
	var doser_v2_lbl: Label = null
	var inline_cal_lbl: Label = null
	var ruleset_clip_lbl: Label = null
	var rule_row_lbls: Dictionary = {}
	var rule_toggle_btns: Dictionary = {}
	var ch_names := {
		"part_a": "Part A (Ca/N/Fe)",
		"part_b": "Part B (P/K/Mg/S)",
		"ph_down": "pH-Down (Acid)",
		"ph_up": "pH-Up (Base)",
	}

	if not peri_installed:
		_add_info("Not mounted. Bolt on a 4-head peristaltic pump controller (Part A / Part B / pH-Down / pH-Up) and program explicit IF <metric> <op> <threshold> → DOSE rules.")
		var mount_peri_cb := func():
			sim.install_peristaltic(_modal_target_id, true)
			_rule_edit_id = ""
			_inline_cal_note = ""
			_rebuild_modal_contents()
		_add_btn_row([["Mount 4-Head Peristaltic Controller (+3.5W standby)", mount_peri_cb]])
	else:
		peri_lbl = _add_info("", Color(0.68, 0.92, 0.78))
		var peri_toggle_cb := func():
			sim.set_peristaltic_enabled(_modal_target_id, not bool(r["peristaltic_enabled"]))
			do_refresh.call()
		var peri_btns := _add_btn_row([
			["Enable Controller", peri_toggle_cb],
			["Replace Silicone Tubes", func(): sim.replace_peristaltic_tubes(_modal_target_id); do_refresh.call()],
			["Unmount", func(): sim.install_peristaltic(_modal_target_id, false); _rule_edit_id = ""; _ruleset_clip_note = ""; _rebuild_modal_contents()],
		])
		peri_toggle_btn = peri_btns[0]
		_register_tutorial_btn(peri_toggle_btn, "peristaltic_arm")

		# Ollie v2.0 Phase-Aware Doser Firmware (stage-adaptive EC/pH + gypsum-safe interlock)
		var doser_v2_cb := func():
			var cur_v2 := bool(sim.reservoirs[_modal_target_id].get("doser_firmware_v2", false))
			var vres: Dictionary = sim.set_reservoir_doser_v2(_modal_target_id, not cur_v2)
			if bool(vres.get("ok", false)):
				_inline_cal_note = "Ollie v2.0 Phase-Aware Firmware %s." % ("ENABLED" if not cur_v2 else "DISABLED")
				_play_sfx("sfx_ui_beep_ok")
			else:
				_inline_cal_note = String(vres.get("error", "Unlock via Ollie (H3 B-02)"))
				_play_sfx("sfx_ui_alert_warn")
			do_refresh.call()
		doser_v2_btn = _add_btn_row([["Ollie v2.0 Phase-Aware Firmware: OFF", doser_v2_cb]])[0]
		doser_v2_btn.name = "OllieDoserV2Btn"
		doser_v2_lbl = _add_info("", Color(0.56, 0.94, 0.84))
		doser_v2_lbl.add_theme_font_size_override("font_size", 12)

		# Probe Check Interval (default 30 min) so solutions mix cleanly between doses
		var poll_row := HBoxContainer.new()
		poll_row.add_theme_constant_override("separation", 8)
		_modal_body.add_child(poll_row)
		var poll_lbl := Label.new()
		poll_lbl.text = "Probe Check Interval (min):"
		poll_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		poll_lbl.add_theme_font_size_override("font_size", 13)
		poll_lbl.add_theme_color_override("font_color", Color(0.84, 0.90, 0.94))
		poll_row.add_child(poll_lbl)
		var poll_spin := SpinBox.new()
		poll_spin.name = "ProbePollSpinBox"
		poll_spin.min_value = 5.0
		poll_spin.max_value = 180.0
		poll_spin.step = 5.0
		poll_spin.suffix = " min"
		poll_spin.value = float(r.get("peristaltic_poll_interval_min", 30.0))
		poll_spin.custom_minimum_size = Vector2(118, 0)
		poll_spin.tooltip_text = "How often the controller samples inline EC/pH probes (default 30 min) so solutions mix thoroughly between doses."
		poll_spin.value_changed.connect(func(val: float):
			sim.set_peristaltic_poll_interval(_modal_target_id, val)
			do_refresh.call()
		)
		poll_row.add_child(poll_spin)

		# Inline controller probe calibration against bench buffer standards
		var check_inline_cb := func():
			var chk := sim.check_inline_probes_in_buffers(_modal_target_id)
			if not chk.is_empty():
				_inline_cal_note = "Inline Buffer Dip (%s): pH 7.00 -> %.2f · pH 4.01 -> %.2f · EC 1.413 -> %.3f dS/m" % [
					String(chk["clock"]), float(chk["ph_700_read"]), float(chk["ph_401_read"]), float(chk["ec_1413_read"])
				]
			do_refresh.call()
		var cal_inline_cb := func():
			sim.calibrate_inline_probes(_modal_target_id)
			_inline_cal_note = "Inline pH & EC probes 2-point calibrated at %s." % sim.format_clock()
			do_refresh.call()
		var inline_cal_btns := _add_btn_row([
			["Dip Inline Probes in Buffers", check_inline_cb],
			["Calibrate Inline Probes", cal_inline_cb],
		])
		_register_tutorial_btn(inline_cal_btns[1], "peristaltic_cal")
		inline_cal_lbl = _add_info("", Color(0.76, 0.88, 0.96))

		# Full Ruleset Copy / Paste across reservoirs (in-session + OS clipboard JSON)
		var copy_ruleset_cb := func():
			var cres := sim.copy_dosing_ruleset_to_session(_modal_target_id)
			if bool(cres.get("ok", false)):
				var json_str := String(cres.get("json", ""))
				if DisplayServer.has_feature(DisplayServer.FEATURE_CLIPBOARD):
					DisplayServer.clipboard_set(json_str)
				var cnt := int(cres.get("count", 0))
				_ruleset_clip_ok = true
				if cnt == 0:
					_ruleset_clip_note = "Copied 0 rules (empty ruleset) to clipboard."
				else:
					_ruleset_clip_note = "Copied %d %s to clipboard." % [cnt, "rule" if cnt == 1 else "rules"]
			else:
				_ruleset_clip_ok = false
				_ruleset_clip_note = String(cres.get("reason", "Failed to copy ruleset."))
			do_refresh.call()
		var paste_ruleset_cb := func():
			var ext_clip := ""
			if DisplayServer.has_feature(DisplayServer.FEATURE_CLIPBOARD):
				ext_clip = DisplayServer.clipboard_get()
			var pres := sim.paste_dosing_ruleset_from_sources(_modal_target_id, ext_clip)
			if bool(pres.get("ok", false)):
				var cnt := int(pres.get("count", 0))
				_rule_edit_id = ""
				_ruleset_clip_ok = true
				if cnt == 0:
					_ruleset_clip_note = "Pasted 0 rules (ruleset cleared)."
				else:
					_ruleset_clip_note = "Pasted %d %s (timers reset)." % [cnt, "rule" if cnt == 1 else "rules"]
				_rebuild_modal_contents()
			else:
				_ruleset_clip_ok = false
				_ruleset_clip_note = String(pres.get("reason", "Invalid ruleset in clipboard."))
				do_refresh.call()
		_add_btn_row([
			["Copy Ruleset", copy_ruleset_cb],
			["Paste Ruleset", paste_ruleset_cb],
		])
		ruleset_clip_lbl = _add_info("", Color(0.62, 0.94, 0.74))

		# Configured Trigger -> Action Rules
		_add_info("Configured Trigger → Action Rules (stagger Part B ≥ 5 min after Part A to avoid A+B precipitation):", Color(0.84, 0.88, 0.92))
		var rules: Array = r.get("dosing_rules", [])
		if rules.is_empty():
			_add_info("No rules configured yet — add a trigger rule below.", Color(0.78, 0.76, 0.68))
		for rule: Dictionary in rules:
			var rid_k := String(rule.get("id", ""))
			var rbox := HBoxContainer.new()
			rbox.add_theme_constant_override("separation", 4)
			_modal_body.add_child(rbox)

			var tbtn := Button.new()
			tbtn.custom_minimum_size = Vector2(44, 0)
			tbtn.focus_mode = Control.FOCUS_NONE
			var toggle_rule_id := rid_k
			tbtn.pressed.connect(func():
				for rr_i: Dictionary in sim.reservoirs[_modal_target_id]["dosing_rules"]:
					if String(rr_i["id"]) == toggle_rule_id:
						sim.update_dosing_rule(_modal_target_id, toggle_rule_id, {"enabled": not bool(rr_i["enabled"])})
						break
				do_refresh.call()
			)
			rbox.add_child(tbtn)
			rule_toggle_btns[rid_k] = tbtn

			var rlbl := Label.new()
			rlbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			rlbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			rlbl.add_theme_font_size_override("font_size", 12)
			rbox.add_child(rlbl)
			rule_row_lbls[rid_k] = rlbl

			var ebtn := Button.new()
			ebtn.text = "Edit"
			ebtn.focus_mode = Control.FOCUS_NONE
			var edit_rule_id := rid_k
			ebtn.pressed.connect(func():
				_rule_edit_id = edit_rule_id
				_rebuild_modal_contents()
			)
			rbox.add_child(ebtn)

			var dbtn := Button.new()
			dbtn.text = "×"
			dbtn.focus_mode = Control.FOCUS_NONE
			var del_rule_id := rid_k
			dbtn.pressed.connect(func():
				sim.remove_dosing_rule(_modal_target_id, del_rule_id)
				if _rule_edit_id == del_rule_id:
					_rule_edit_id = ""
				_rebuild_modal_contents()
			)
			rbox.add_child(dbtn)

		# Rule Editor / Creator Form
		var editing_rule: Dictionary = {}
		if _rule_edit_id != "":
			for rule: Dictionary in rules:
				if String(rule.get("id", "")) == _rule_edit_id:
					editing_rule = rule
					break
			if editing_rule.is_empty():
				_rule_edit_id = ""

		var form_title := ("Edit Automation Rule (%s)" % _rule_edit_id) if not editing_rule.is_empty() else "Add New Automation Rule"
		_add_info(form_title, Color(0.62, 0.88, 1.0))

		# Row 1: Plain-English Sensor Condition ("IF <Sensor> <drops below / rises above> <Threshold>")
		var row1 := HBoxContainer.new()
		row1.add_theme_constant_override("separation", 6)
		_modal_body.add_child(row1)

		var if_lbl := Label.new()
		if_lbl.text = "IF"
		if_lbl.add_theme_font_size_override("font_size", 13)
		if_lbl.add_theme_color_override("font_color", Color(0.58, 0.88, 0.98))
		row1.add_child(if_lbl)

		var metric_opt := OptionButton.new()
		metric_opt.add_item("Nutrient Strength (EC)", 0)
		metric_opt.add_item("Acidity / Alkalinity (pH)", 1)
		metric_opt.selected = 1 if String(editing_rule.get("metric", "ec")) == "ph" else 0
		metric_opt.tooltip_text = "Choose which inline sensor triggers this dosing head."
		metric_opt.focus_mode = Control.FOCUS_NONE
		row1.add_child(metric_opt)

		var op_opt := OptionButton.new()
		op_opt.add_item("drops below (<)", 0)
		op_opt.add_item("rises above (>)", 1)
		op_opt.selected = 1 if String(editing_rule.get("op", "<")) == ">" else 0
		op_opt.focus_mode = Control.FOCUS_NONE
		row1.add_child(op_opt)

		var thr_spin := SpinBox.new()
		thr_spin.min_value = 0.10
		thr_spin.max_value = 8.50
		thr_spin.step = 0.05
		thr_spin.value = float(editing_rule.get("threshold", 1.15))
		thr_spin.suffix = " pH" if metric_opt.selected == 1 else " dS/m"
		thr_spin.tooltip_text = "Target sensor value that activates this rule."
		thr_spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row1.add_child(thr_spin)
		metric_opt.item_selected.connect(func(sel_i: int):
			thr_spin.suffix = " pH" if sel_i == 1 else " dS/m"
		)

		# Row 2: Plain-English Pump Action ("THEN Pump <Head>")
		var row_act := HBoxContainer.new()
		row_act.add_theme_constant_override("separation", 6)
		_modal_body.add_child(row_act)

		var then_lbl := Label.new()
		then_lbl.text = "THEN Pump"
		then_lbl.add_theme_font_size_override("font_size", 13)
		then_lbl.add_theme_color_override("font_color", Color(0.62, 0.96, 0.72))
		row_act.add_child(then_lbl)

		var ch_opt := OptionButton.new()
		var ch_keys := ["part_a", "part_b", "ph_down", "ph_up"]
		for ci in range(ch_keys.size()):
			ch_opt.add_item("Head %d: %s" % [ci + 1, String(ch_names[ch_keys[ci]])], ci)
		var cur_ch_idx := ch_keys.find(String(editing_rule.get("channel", "part_a")))
		ch_opt.selected = maxi(0, cur_ch_idx)
		ch_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		ch_opt.focus_mode = Control.FOCUS_NONE
		row_act.add_child(ch_opt)

		# Row 3: Unclipped 3-Column Numeric Inputs (Labels above SpinBoxes — NEVER long SpinBox.prefix!)
		var row2 := HBoxContainer.new()
		row2.add_theme_constant_override("separation", 8)
		_modal_body.add_child(row2)

		var col_dose := VBoxContainer.new()
		col_dose.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col_dose.add_theme_constant_override("separation", 2)
		row2.add_child(col_dose)
		var dose_lbl := Label.new()
		dose_lbl.text = "Dose Size (mL)"
		dose_lbl.add_theme_font_size_override("font_size", 12)
		dose_lbl.add_theme_color_override("font_color", Color(0.82, 0.88, 0.92))
		col_dose.add_child(dose_lbl)
		var dose_spin := SpinBox.new()
		dose_spin.suffix = " mL"
		dose_spin.min_value = 0.5
		dose_spin.max_value = 200.0
		dose_spin.step = 0.5
		dose_spin.value = float(editing_rule.get("dose_ml", 15.0))
		dose_spin.tooltip_text = "How many milliliters of concentrate this pump head injects per trigger."
		dose_spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col_dose.add_child(dose_spin)

		var col_cd := VBoxContainer.new()
		col_cd.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col_cd.add_theme_constant_override("separation", 2)
		row2.add_child(col_cd)
		var cd_lbl := Label.new()
		cd_lbl.text = "Wait Between Doses (min)"
		cd_lbl.add_theme_font_size_override("font_size", 12)
		cd_lbl.add_theme_color_override("font_color", Color(0.82, 0.88, 0.92))
		col_cd.add_child(cd_lbl)
		var cd_spin := SpinBox.new()
		cd_spin.suffix = " min"
		cd_spin.min_value = 0.0
		cd_spin.max_value = 240.0
		cd_spin.step = 5.0
		cd_spin.value = float(editing_rule.get("cooldown_min", 20.0))
		cd_spin.tooltip_text = "Minimum mixing cooldown before this rule can fire again (prevents overshooting EC/pH)."
		cd_spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col_cd.add_child(cd_spin)

		var col_delay := VBoxContainer.new()
		col_delay.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col_delay.add_theme_constant_override("separation", 2)
		row2.add_child(col_delay)
		var delay_lbl := Label.new()
		delay_lbl.text = "Stagger Delay (min)"
		delay_lbl.add_theme_font_size_override("font_size", 12)
		delay_lbl.add_theme_color_override("font_color", Color(0.82, 0.88, 0.92))
		col_delay.add_child(delay_lbl)
		var delay_spin := SpinBox.new()
		delay_spin.suffix = " min"
		delay_spin.min_value = 0.0
		delay_spin.max_value = 60.0
		delay_spin.step = 1.0
		delay_spin.value = float(editing_rule.get("delay_min", 0.0))
		delay_spin.tooltip_text = "Wait time after trigger before pumping. Set Part B ≥ 5 min after Part A so concentrates dilute before meeting!"
		delay_spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		col_delay.add_child(delay_spin)

		var save_rule_cb := func():
			var m_str := "ph" if metric_opt.selected == 1 else "ec"
			var op_str := ">" if op_opt.selected == 1 else "<"
			var ch_str: String = String(ch_keys[clampi(ch_opt.selected, 0, ch_keys.size() - 1)])
			if _rule_edit_id != "":
				sim.update_dosing_rule(_modal_target_id, _rule_edit_id, {
					"metric": m_str,
					"op": op_str,
					"threshold": thr_spin.value,
					"channel": ch_str,
					"dose_ml": dose_spin.value,
					"cooldown_min": cd_spin.value,
					"delay_min": delay_spin.value,
				})
				_rule_edit_id = ""
			else:
				sim.add_dosing_rule(_modal_target_id, m_str, op_str, thr_spin.value, ch_str, dose_spin.value, cd_spin.value, delay_spin.value, true)
			_rebuild_modal_contents()

		var form_btns := [
			[("Save Rule" if _rule_edit_id != "" else "+ Add Rule"), save_rule_cb],
			["Reset Starter Rules", func(): sim.reset_starter_dosing_rules(_modal_target_id); _rule_edit_id = ""; _rebuild_modal_contents()],
		]
		if _rule_edit_id != "":
			form_btns.append(["Cancel Edit", func(): _rule_edit_id = ""; _rebuild_modal_contents()])
		_add_btn_row(form_btns)

	var update_fn := func():
		if not sim.reservoirs.has(_modal_target_id):
			close_modal()
			return
		var cur: Dictionary = sim.reservoirs[_modal_target_id]
		if bool(cur["peristaltic_installed"]) != peri_installed:
			_rebuild_modal_contents()
			return
		water_lbl.text = "Volume: %.1f / %.0f L (%s)  |  Total Utility Drawn: %.1f L\nWater Clarity: %s\nTank Floor & Intake: %s" % [
			float(cur["water_l"]), float(cur["capacity_l"]), sim.describe_water_level_visual(cur), sim.total_water_drawn_l,
			sim.describe_water_clarity_visual(cur),
			sim.describe_tank_sediment_visual(cur),
		]
		for jk: String in jug_lbls:
			var j: Dictionary = sim.jugs[jk]
			(jug_lbls[jk] as Label).text = "%s — %.0f mL left" % [j["name"], float(j["remaining_ml"])]
		if bool(cur.get("has_manual_reading", false)):
			meter_lbl.text = "Last Measured (%s):\nEC: %.2f dS/m  ·  pH: %.2f  ·  Temp: %.1f °C\n(Frozen handheld probe reading — dip probe again to update)" % [
				String(cur["last_measured_clock"]),
				float(cur["last_measured_ec"]),
				float(cur["last_measured_ph"]),
				float(cur["last_measured_temp"]),
			]
			meter_lbl.add_theme_color_override("font_color", Color(0.55, 0.96, 0.72))
		else:
			meter_lbl.text = "Unmeasured — no handheld probe reading recorded yet.\nClick Hand-Measure (EC / pH / Temp) to dip your probe."
			meter_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))
		_update_ion_assay_panel(res_ion_panel, cur.get("last_ion_assay", {}), _res_ion_note)
		var faulted := bool(cur["pump_fault"])
		var fouling := float(cur.get("intake_fouling", 0.0))
		var flow_note := "  ·  Flow restricted (chalky intake buildup)" if fouling >= 0.12 else ""
		var p_state := "FAULTED (Dry-Run Seized)" if faulted else ("RUNNING" if bool(cur["pump_on"]) else "OFF")
		pump_lbl.text = "Status: %s   |   Runtime: %.0f h%s" % [p_state, float(cur["pump_wear_h"]), flow_note]
		pump_lbl.add_theme_color_override("font_color", Color(0.95, 0.42, 0.35) if faulted else (Color(0.96, 0.78, 0.36) if fouling >= 0.12 else Color(0.55, 0.96, 0.65)))
		pump_btn.text = "Repair / Swap Impeller" if faulted else ("Turn Pump OFF" if bool(cur["pump_on"]) else "Turn Pump ON")
		fault_btn.visible = not faulted
		if peri_installed and peri_lbl != null:
			var cur_rules: Array = cur.get("dosing_rules", [])
			var active_n := 0
			for rr_c: Dictionary in cur_rules:
				if bool(rr_c.get("enabled", true)):
					active_n += 1
			peri_lbl.text = "Installed · %d/%d Rules Active · Poll: %.0f min · Tubing Wear: %.1f%% · Inline Cal: %s" % [
				active_n, cur_rules.size(), float(cur.get("peristaltic_poll_interval_min", 30.0)), float(cur["peristaltic_tube_wear"]), String(cur.get("inline_last_cal_clock", "Factory Cal"))
			]
			if peri_toggle_btn != null:
				peri_toggle_btn.text = "Disable Controller" if bool(cur["peristaltic_enabled"]) else "Enable Controller"
			if doser_v2_btn != null and doser_v2_lbl != null:
				var ollie_ok := bool(sim.earth_mode) or sim.economy == null or sim.economy.is_unlock_active("ollie_doser_v2_unlocked")
				var v2_on := bool(cur.get("doser_firmware_v2", false))
				doser_v2_btn.disabled = not ollie_ok
				doser_v2_btn.text = ("Ollie v2.0 Phase-Aware Firmware: %s" % ("ON" if v2_on else "OFF")) if ollie_ok else "Ollie v2.0 Phase-Aware Firmware [Locked]"
				if not ollie_ok:
					doser_v2_lbl.text = "Unlock via Ollie (H3 B-02)"
					doser_v2_lbl.add_theme_color_override("font_color", Color(0.94, 0.78, 0.44))
				elif v2_on:
					var prof: Dictionary = sim.get_reservoir_v2_crop_profile(_modal_target_id)
					doser_v2_lbl.text = "Active Profile: %s · Target EC %.2f / pH %.2f · Part A %.2f× / Part B %.2f× · Gypsum Safe" % [
						String(prof.get("phase_label", "Lettuce Vegetative")),
						float(prof.get("target_ec", 1.25)),
						float(prof.get("target_ph", 5.85)),
						float(prof.get("part_a_ratio", 1.0)),
						float(prof.get("part_b_ratio", 1.0)),
					]
					doser_v2_lbl.add_theme_color_override("font_color", Color(0.50, 0.98, 0.78))
				else:
					doser_v2_lbl.text = "Standby — Enable v2.0 for automatic crop-stage EC/pH ratios & gypsum-safe Part A/B stagger."
					doser_v2_lbl.add_theme_color_override("font_color", Color(0.74, 0.84, 0.90))
			if inline_cal_lbl != null:
				inline_cal_lbl.visible = _inline_cal_note != ""
				inline_cal_lbl.text = _inline_cal_note
			if ruleset_clip_lbl != null:
				ruleset_clip_lbl.visible = _ruleset_clip_note != ""
				ruleset_clip_lbl.text = _ruleset_clip_note
				ruleset_clip_lbl.add_theme_color_override("font_color", Color(0.62, 0.94, 0.74) if _ruleset_clip_ok else Color(0.98, 0.56, 0.44))
			for rr_d: Dictionary in cur_rules:
				var rid_k := String(rr_d.get("id", ""))
				var en := bool(rr_d.get("enabled", true))
				if rule_toggle_btns.has(rid_k):
					(rule_toggle_btns[rid_k] as Button).text = "ON" if en else "OFF"
				if rule_row_lbls.has(rid_k):
					var is_ec := String(rr_d["metric"]) == "ec"
					var m_disp := "Nutrient EC" if is_ec else "Solution pH"
					var op_disp := "drops below" if String(rr_d["op"]) == "<" else "rises above"
					var unit_s := " dS/m" if is_ec else ""
					var ch_disp := String(ch_names.get(String(rr_d["channel"]), String(rr_d["channel"])))
					var stagger_s := (" · Stagger +%dm" % int(round(float(rr_d["delay_min"])))) if float(rr_d["delay_min"]) > 0.1 else ""
					var lbl_node: Label = rule_row_lbls[rid_k]
					lbl_node.text = "IF %s %s %.2f%s → Pump %.1f mL %s (Wait %.0fm%s · Fired %d×)" % [
						m_disp, op_disp, float(rr_d["threshold"]), unit_s,
						float(rr_d["dose_ml"]), ch_disp, float(rr_d["cooldown_min"]), stagger_s,
						int(rr_d.get("fired_count", 0))
					]
					lbl_node.add_theme_color_override("font_color", Color(0.82, 0.96, 0.86) if en else Color(0.55, 0.58, 0.62))

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_channel_site_modal() -> void:
	if not sim.channels.has(_modal_target_id):
		close_modal()
		return
	var ch: Dictionary = sim.channels[_modal_target_id]
	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	var loop_lbl := _add_info("", Color(0.62, 0.88, 1.0))

	var inspect_res_cb := func():
		if not sim.channels.has(_modal_target_id):
			return
		var cur_rid := String(sim.channels[_modal_target_id]["reservoir_id"])
		if cur_rid != "" and sim.reservoirs.has(cur_rid):
			navigate_to_station("reservoir", cur_rid)
	var inspect_led_cb := func():
		if not sim.channels.has(_modal_target_id):
			return
		var cur_led := sim.get_light_for_channel(sim.channels[_modal_target_id])
		if not cur_led.is_empty():
			navigate_to_station("light", String(cur_led["id"]))
	var link_btns := _add_btn_row([
		["Inspect Plumbed Reservoir", inspect_res_cb],
		["Adjust Tier LED Bar", inspect_led_cb],
	])
	var inspect_res_btn: Button = link_btns[0]
	var inspect_led_btn: Button = link_btns[1]

	# Quick batch actions for this channel
	var transplant_all_cb := func():
		var rid_side := _get_rack_note_side(String(ch.get("rack_id", "")))
		var tres := sim.transplant_all_from_bath(_modal_target_id, "", rid_side)
		if bool(tres.get("ok", false)):
			var moved := int(tres.get("transplanted", 0))
			_last_transplant_note = "Transplanted %d rooted plug%s from placed Mini-DWC germination trays." % [moved, ("s" if moved != 1 else "")]
		else:
			_last_transplant_note = String(tres.get("reason", "No rooted plugs ready in any placed Mini-DWC Germination Tray."))
		do_refresh.call()
	var harvest_all_cb := func():
		var hres := sim.harvest_channel_mature(_modal_target_id)
		if bool(hres.get("ok", false)):
			_last_harvest_text = String(hres.get("note", ""))
		else:
			_last_harvest_text = String(hres.get("note", "No harvest-ready plants in this channel."))
		do_refresh.call()
	_add_btn_row([
		["Transplant Rooted Plugs", transplant_all_cb],
		["Harvest All Mature", harvest_all_cb],
	])

	# Selected site visual inspection (observable traits only — no hidden growing mass or stress numbers)
	_modal_body.add_child(HSeparator.new())
	var site_hdr := Label.new()
	site_hdr.add_theme_font_size_override("font_size", 14)
	site_hdr.add_theme_color_override("font_color", Color(0.58, 0.86, 0.96))
	_modal_body.add_child(site_hdr)
	var plant_lbl := _add_info("", Color(0.68, 0.96, 0.72))
	var transplant_lbl := _add_info("", Color(0.98, 0.78, 0.45))
	var harvest_lbl := _add_info("", Color(0.98, 0.88, 0.56))
	var site_action_cb := func():
		var idx := clampi(_modal_aux_idx, 0, int(ch["site_count"]) - 1)
		var pid := String(ch["site_plants"][idx])
		if pid == "" or not sim.plants.has(pid):
			var rid_side := _get_rack_note_side(String(ch.get("rack_id", "")))
			var tres := sim.transplant_from_bath(_modal_target_id, idx, "", rid_side)
			if bool(tres.get("ok", false)):
				_last_transplant_note = "Transplanted rooted plug from %s into Site #%d." % [
					String(tres.get("bath_label", "Mini-DWC Tray")), idx + 1
				]
			else:
				_last_transplant_note = String(tres.get("reason", "No rooted plugs ready in any Mini-DWC Tray."))
		else:
			var hres := sim.harvest_site(_modal_target_id, idx)
			if bool(hres.get("ok", false)):
				_last_harvest_text = "Weighed Harvest (Site #%d): %.1f g fresh" % [idx + 1, float(hres.get("fresh_g", 0.0))]
			else:
				_last_harvest_text = String(hres.get("reason", "Not ready to harvest."))
		do_refresh.call()
	var site_clear_cb := func():
		var idx := clampi(_modal_aux_idx, 0, int(ch["site_count"]) - 1)
		var cres := sim.clear_site(_modal_target_id, idx)
		if bool(cres.get("ok", false)):
			_last_harvest_text = "Pulled & cleared Site #%d%s." % [
				idx + 1, " (+1 used rockwool plug recovered)" if bool(cres.get("used_plug_recovered", false)) else ""
			]
		do_refresh.call()
	var open_tray_cb := func():
		var bid: String = sim.find_first_bath_with_rooted()
		if bid != "":
			navigate_to_station("germination_bath", bid)
		else:
			_last_transplant_note = "No Mini-DWC Germination Trays placed — enter Build Mode [B] -> [7] to place one."
			do_refresh.call()
	var site_action_row := _add_btn_row([
		["Transplant Rooted Plug Here", site_action_cb],
		["Pull / Clear Plant", site_clear_cb],
		["Open Mini-DWC Tray", open_tray_cb],
	])
	var site_action_btn: Button = site_action_row[0]
	var site_clear_btn: Button = site_action_row[1]

	# Site selector strip for this channel
	_modal_body.add_child(HSeparator.new())
	_add_section("All Sites on This Channel")
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 4)
	_modal_body.add_child(row)
	var site_btns: Array[Button] = []
	for i in range(int(ch["site_count"])):
		var b := Button.new()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.focus_mode = Control.FOCUS_NONE
		var sidx := i
		b.pressed.connect(func(): _modal_aux_idx = sidx; do_refresh.call())
		row.add_child(b)
		site_btns.append(b)

	# Reassign loop plumbing to any reservoir (zero cable clutter, instant A/B experiments!)
	_modal_body.add_child(HSeparator.new())
	_add_section("Reassign Loop Reservoir (A/B Split Experiments)")
	var res_btns: Dictionary = {}
	for rid: String in sim.reservoirs:
		var target_rid := rid
		var assign_cb := func():
			sim.assign_channel_reservoir(_modal_target_id, target_rid)
			rebuild_visuals_requested.emit()
			do_refresh.call()
		res_btns[rid] = _add_btn_row([["", assign_cb]])[0]

	var update_fn := func():
		if not sim.channels.has(_modal_target_id):
			close_modal()
			return
		var cur_ch: Dictionary = sim.channels[_modal_target_id]
		var idx := clampi(_modal_aux_idx, 0, int(cur_ch["site_count"]) - 1)
		_modal_title.text = "%s — Site #%d" % [cur_ch["label"], idx + 1]
		var res_id := String(cur_ch["reservoir_id"])
		var has_res := res_id != "" and sim.reservoirs.has(res_id)
		var res_lbl := String(sim.reservoirs[res_id]["label"]) if has_res else "UNCONNECTED"
		loop_lbl.text = "Plumbed Loop: %s   |   Root Film Check: %s" % [res_lbl, sim.describe_root_film_visual(cur_ch)]

		site_hdr.text = "Site #%d Visual Inspection" % (idx + 1)
		var led := sim.get_light_for_channel(cur_ch)
		inspect_res_btn.visible = has_res
		if has_res:
			inspect_res_btn.text = "Inspect %s" % res_lbl
		inspect_led_btn.visible = not led.is_empty()
		if not led.is_empty():
			inspect_led_btn.text = "Adjust %s" % String(led["label"])

		var pid := String(cur_ch["site_plants"][idx])
		var rooted_avail := sim.count_rooted_bath_plugs()
		var n_trays := sim.germination_baths.size()
		if pid == "" or not sim.plants.has(pid):
			if rooted_avail > 0:
				plant_lbl.text = "Empty net cup — %d rooted plug%s ready across %d germination tray%s for transplant." % [
					rooted_avail, ("s" if rooted_avail != 1 else ""), n_trays, ("s" if n_trays != 1 else "")
				]
			else:
				plant_lbl.text = "Empty net cup — NFT's thin water film requires started roots first.\nSow sterile rockwool plugs in any Mini-DWC Germination Tray and wait for white root tips."
			plant_lbl.add_theme_color_override("font_color", Color(0.86, 0.90, 0.92))
			site_action_btn.text = "Transplant Rooted Plug (%d Ready)" % rooted_avail
			site_action_btn.disabled = false
			site_clear_btn.visible = false
		else:
			var p: Dictionary = sim.plants[pid]
			var p_ck := String(p.get("crop_key", "lettuce"))
			var flush_line := ("\n" + _format_tomato_flush_status(p)) if p_ck == "tomato" else ""
			plant_lbl.text = "Cultivar: %s%s\nVisual Stage: %s\nFoliage & Turgor: %s\nRoot Inspection: %s\nPlanted: %s" % [
				p["cultivar"],
				flush_line,
				sim.describe_plant_stage_visual(p),
				sim.describe_plant_foliage_visual(p),
				sim.describe_plant_roots_visual(p),
				String(p.get("planted_clock", "Logged")),
			]
			plant_lbl.add_theme_color_override("font_color", Color(0.68, 0.96, 0.72) if bool(p["alive"]) else Color(0.95, 0.42, 0.35))
			if p_ck == "tomato":
				var hc := int(p.get("harvest_count", 0))
				var max_f := HydroSimScript.TOMATO_MAX_FLUSHES
				site_action_btn.text = "Harvest Ripe Tomatoes (Flush %d/%d)" % [mini(hc + 1, max_f), max_f]
				site_action_btn.disabled = (not bool(p["alive"])) or (String(p.get("stage", "")) != "harvestable")
			else:
				site_action_btn.text = "Harvest & Weigh Site"
				site_action_btn.disabled = not bool(p["alive"])
			site_clear_btn.visible = true

		transplant_lbl.visible = _last_transplant_note != ""
		transplant_lbl.text = _last_transplant_note
		harvest_lbl.visible = _last_harvest_text != ""
		harvest_lbl.text = _last_harvest_text

		for i in range(site_btns.size()):
			var spid := String(cur_ch["site_plants"][i])
			var sel := "▸" if i == idx else ""
			if spid != "" and sim.plants.has(spid):
				site_btns[i].text = "%s#%d\n%s" % [sel, i + 1, sim.describe_plant_short(sim.plants[spid])]
			else:
				site_btns[i].text = "%s#%d\nEmpty" % [sel, i + 1]

		for rid: String in res_btns:
			if not sim.reservoirs.has(rid):
				continue
			var rr: Dictionary = sim.reservoirs[rid]
			var prefix := "● " if rid == res_id else "○ "
			(res_btns[rid] as Button).text = prefix + _format_reservoir_summary(rr)

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_light_modal() -> void:
	if not sim.lights.has(_modal_target_id):
		close_modal()
		return
	var l: Dictionary = sim.lights[_modal_target_id]
	_modal_title.text = String(l["label"])

	var stats_lbl := _add_info("", Color(1.0, 0.90, 0.62))
	_add_info("Adjust physical mounting height, dimmer output, and photoperiod timer for this linear LED rig.")

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	var power_cb := func():
		sim.set_light_params(_modal_target_id, not bool(l["enabled"]), float(l["height_above_tray_m"]), float(l["dimmer_pct"]), float(l["photoperiod_h"]))
		do_refresh.call()
	var power_btn: Button = _add_btn_row([["Power: ON", power_cb]])[0]
	_register_tutorial_btn(power_btn, "led_dimmer")

	var update_stats := func():
		if not sim.lights.has(_modal_target_id):
			close_modal()
			return
		var cur: Dictionary = sim.lights[_modal_target_id]
		var dw := float(cur["rated_watts"]) * (float(cur["dimmer_pct"]) / 100.0) if bool(cur["enabled"]) else 0.0
		var kwh_d := (dw * float(cur["photoperiod_h"])) / 1000.0
		var bc := int(cur.get("bar_count", 2))
		var blen := float(cur.get("bar_length_m", 1.34))
		stats_lbl.text = "Linear Rig: %d× %.2f m bars · Rated %.0f W (%.2f µmol/J)\nActive Draw: %.1f W  ·  Scheduled: %.2f kWh/day  ·  Run: %.0f h" % [
			bc, blen, float(cur["rated_watts"]), float(cur["efficacy_umol_per_j"]),
			dw, kwh_d, float(cur["operating_h"])
		]
		power_btn.text = "Power: ON (Click to Turn OFF)" if bool(cur["enabled"]) else "Power: OFF (Click to Turn ON)"

	refresh_holder[0] = update_stats

	var h_cb := func(v: float):
		sim.set_light_params(_modal_target_id, bool(l["enabled"]), v, float(l["dimmer_pct"]), float(l["photoperiod_h"]))
		do_refresh.call()
	var dim_cb := func(v: float):
		sim.set_light_params(_modal_target_id, bool(l["enabled"]), float(l["height_above_tray_m"]), v, float(l["photoperiod_h"]))
		do_refresh.call()
	var photo_cb := func(v: float):
		sim.set_light_params(_modal_target_id, bool(l["enabled"]), float(l["height_above_tray_m"]), float(l["dimmer_pct"]), v)
		do_refresh.call()
	var is_fixed_h := bool(l.get("fixed_height", false))
	if is_fixed_h:
		var fixed_lbl := _add_info("Lamp Height: Fixed CNC Bracket (Nadya 3-Tier · %.2f m)" % float(l["height_above_tray_m"]), Color(0.56, 0.92, 0.88))
		fixed_lbl.name = "FixedHeightBracketLabel"
	else:
		_add_slider("Lamp Height Above Tray (m)", 0.18, 0.65, 0.02, float(l["height_above_tray_m"]), h_cb)
	_add_slider("Dimmer Output (%)", 0.0, 100.0, 5.0, float(l["dimmer_pct"]), dim_cb)
	_add_slider("Photoperiod (hours/day)", 0.0, 24.0, 1.0, float(l["photoperiod_h"]), photo_cb)

	_modal_refresh_fn = update_stats
	update_stats.call()


func _build_prep_bench_modal() -> void:
	_modal_title.text = "Agronomist Prep Bench"
	_prep_note = ""

	# Placed Mini-DWC Germination Trays summary (physical items only — Lab PC & Autoclave are separate physical stations)
	var tray_keys := sim.germination_baths.keys()
	tray_keys.sort()
	var tray_btns: Dictionary = {}
	if not tray_keys.is_empty():
		_add_section("Placed Mini-DWC Germination Trays (%d)" % tray_keys.size())
		for bid_v in tray_keys:
			var bid := String(bid_v)
			var target_bid := bid
			tray_btns[bid] = _add_btn_row([["", func(): navigate_to_station("germination_bath", target_bid)]])[0]
		_modal_body.add_child(HSeparator.new())

	_add_section("Basalt Rockwool Plug Inventory & Reserve Packs")
	var plug_lbl := _add_info("", Color(0.76, 0.94, 0.80))
	var prep_note_lbl := _add_info("", Color(0.98, 0.84, 0.52))
	var restock_cb := func():
		var rres: Dictionary = sim.restock_rockwool_pack()
		if bool(rres.get("ok", false)):
			_prep_note = "Opened fresh bulk pack: +%d sterile basalt rockwool plugs added to bench bin." % int(rres["added"])
		else:
			_prep_note = String(rres.get("reason", "No reserve packs left."))
		refresh_status()
		_refresh_modal_in_place()
	var toggle_bench_basalt_cb := func():
		sim.set_use_basalt_plugs(not bool(sim.use_basalt_plugs))
		_play_sfx("sfx_ui_beep_ok")
		refresh_status()
		_refresh_modal_in_place()
	var bench_plug_btns := _add_btn_row([
		["Open Fresh 30-Plug Pack from Reserve", restock_cb],
		["Plug Media: Earth Rockwool", toggle_bench_basalt_cb],
	])
	var bench_basalt_btn: Button = bench_plug_btns[1]
	bench_basalt_btn.name = "BasaltPlugToggleBtn"

	_modal_body.add_child(HSeparator.new())
	_add_section("4-Jug Stock Inventory")
	var jug_lbls: Dictionary = {}
	for jkey in ["part_a", "part_b", "ph_down", "ph_up"]:
		jug_lbls[jkey] = _add_info("")
	_add_btn_row([
		["Refill All Stock Jugs from Lab Reserve (4 L)", func(): sim.refill_all_jugs(); refresh_status(); _refresh_modal_in_place()],
	])

	_modal_body.add_child(HSeparator.new())
	_add_section("Probe Calibration Standards (pH 7.00 / 4.01 · EC 1.413 mS/cm)")
	_add_info("Dip your handheld probe into the bench reference buffer bottles to verify accuracy and catch sensor drift.")
	var cal_lbl := _add_info("", Color(0.76, 0.88, 0.96))
	var cal_btns := _add_btn_row([
		["Dip Handheld Probe in Standards", func(): sim.check_handheld_probe_in_buffers(); refresh_status(); _refresh_modal_in_place()],
		["2-Point Calibrate Handheld Probe", func(): sim.calibrate_handheld_probe(); refresh_status(); _refresh_modal_in_place()],
	])
	_register_tutorial_btn(cal_btns[1], "cal_handheld")

	var update_fn := func():
		for bid: String in tray_btns:
			if sim.germination_baths.has(bid):
				var gb: Dictionary = sim.germination_baths[bid]
				var c := sim.count_bath_stages(bid)
				(tray_btns[bid] as Button).text = "%s (%s) — %d Rooted · %d Sprout · %d Empty" % [
					String(gb["label"]), String(gb.get("mount_kind", "bench")).replace("_", " ").capitalize(),
					int(c["rooted"]), int(c["sprouting"]), int(c["empty"])
				]
		var tessa_cert_p := sim.economy != null and sim.economy.is_unlock_active("tessa_leachate_certified")
		var b_cert_s := (" [Tessa Certified ✓]" if tessa_cert_p else " [Uncertified +0.18 pH/sol]") if int(sim.basalt_wool_plugs) > 0 else ""
		plug_lbl.text = "Sterile Plugs Ready: %d Earth Rockwool · %d Martian Basalt Wool%s (Total: %d)\nUsed Plugs Bin: %d  ·  Bulk Agronomy Reserves: %d sealed packs (%d plugs)" % [
			int(sim.earth_rockwool_plugs), int(sim.basalt_wool_plugs), b_cert_s, sim.sterile_rockwool_plugs,
			sim.used_rockwool_plugs, sim.rockwool_reserve_packs, sim.rockwool_reserve_packs * HydroSimScript.ROCKWOOL_PACK_SIZE,
		]
		bench_basalt_btn.disabled = int(sim.basalt_wool_plugs) <= 0 and not bool(sim.use_basalt_plugs)
		bench_basalt_btn.text = "Active Plug: Martian Basalt Wool" if bool(sim.use_basalt_plugs) else "Active Plug: Earth Rockwool"
		prep_note_lbl.visible = _prep_note != ""
		prep_note_lbl.text = _prep_note
		for jk: String in jug_lbls:
			var j: Dictionary = sim.jugs[jk]
			(jug_lbls[jk] as Label).text = "• %s: %.0f / %.0f mL remaining (%.0f mL dosed)" % [
				j["name"], float(j["remaining_ml"]), float(j["capacity_ml"]), float(j["dosed_ml"])
			]
		var snap: Dictionary = sim.handheld_probe.get("last_buffer_check", {})
		var last_cal := String(sim.handheld_probe.get("last_calibrated_clock", "Factory Cal"))
		if snap.is_empty():
			cal_lbl.text = "Last Calibrated: %s\nNo buffer check logged yet — dip handheld probe in bench standards to check reading." % last_cal
		else:
			cal_lbl.text = "Last Calibrated: %s  |  Buffer Dip (%s):\npH 7.00 Buffer -> reads %.2f  ·  pH 4.01 Buffer -> reads %.2f\nEC 1.413 mS/cm Standard -> reads %.3f dS/m" % [
				last_cal, String(snap["clock"]),
				float(snap["ph_700_read"]), float(snap["ph_401_read"]), float(snap["ec_1413_read"])
			]

	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_germination_bath_modal() -> void:
	var target_bid := _modal_target_id
	if target_bid == "" or target_bid == "germination_bath" or not sim.germination_baths.has(target_bid):
		target_bid = sim.find_first_bath_with_rooted()
	if target_bid == "" or not sim.germination_baths.has(target_bid):
		_modal_title.text = "Mini-DWC Germination Trays"
		_add_info("No Mini-DWC Germination Trays are currently placed. Enter Build Mode [B] and press [7] to place independent germination trays on the Prep Bench, open rack tiers, or lab floor.")
		return

	_bath_note = ""
	var gb0: Dictionary = sim.germination_baths[target_bid]
	_modal_title.text = "%s — 15-Cell Propagation Bath" % String(gb0["label"])
	_add_info("Start lettuce seeds in sterile basalt rockwool plugs over aerated starter water until white root tips emerge, then transplant rooted plugs into NFT channels. Place additional trays via Build Mode [B] -> [7] or remove with [X].")

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# 1. Bath Water & Physical Switches (Direct Utility Fill)
	_add_section("1 · Bath Water, Micro Air-Pump & Propagation Light")
	var water_lbl := _add_info("", Color(0.58, 0.88, 1.0))
	var fill_opt_bath_cb := func():
		var need := maxf(0.0, 2.6 - float(sim.germination_baths[target_bid].get("water_l", 0.0)))
		sim.fill_bath_utility(need, target_bid)
		do_refresh.call()
	_add_btn_row([
		["Fill +1.0 L", func(): sim.fill_bath_utility(1.0, target_bid); do_refresh.call()],
		["Fill Optimal (2.6 L)", fill_opt_bath_cb],
	])
	var sw_btns := _add_btn_row([
		["Micro Air-Pump: OFF", func(): sim.set_bath_aerator(not bool(sim.germination_baths[target_bid].get("aerator_on", false)), target_bid); do_refresh.call()],
		["Propagation LED: OFF", func(): sim.set_bath_light(not bool(sim.germination_baths[target_bid].get("light_on", false)), target_bid); do_refresh.call()],
	])
	var air_btn: Button = sw_btns[0]
	var light_btn: Button = sw_btns[1]

	# 2. Optional Handheld Probe Snapshot (strict No-Magic frozen snapshot)
	_modal_body.add_child(HSeparator.new())
	_add_section("2 · Handheld Probe Check (Manual Snapshot)")
	_add_btn_row([
		["Hand-Measure Bath (EC / pH / Temp)", func(): sim.record_bath_handheld_reading(target_bid); do_refresh.call()],
	])
	var meter_lbl := _add_info("", Color(0.76, 0.82, 0.86))

	# 3. Manual Seeding Count (1..15) + Sowing Timestamps & Rockwool Inventory
	_modal_body.add_child(HSeparator.new())
	_add_section("3 · Manual Seeding & 15-Cell Propagation Tray (5×3)")
	var started_lbl := _add_info("", Color(0.96, 0.88, 0.56))
	var stock_lbl := _add_info("", Color(0.78, 0.92, 0.96))
	var summary_lbl := _add_info("", Color(0.72, 0.96, 0.76))
	var batch_lbl := _add_info("", Color(0.78, 0.94, 0.88))
	var bath_note_lbl := _add_info("", Color(0.98, 0.80, 0.46))

	var do_sow_n := func(req_n: int):
		var c_before := sim.count_bath_stages(target_bid)
		var empty_n := int(c_before["empty"])
		var avail_n := sim.sterile_rockwool_plugs
		var sown := sim.sow_bath_count(req_n, target_bid, _bath_crop_key)
		if sown > 0:
			var clamp_note := ""
			if sown < req_n:
				clamp_note = " (clamped by %s)" % ("empty cells" if empty_n < avail_n else "sterile rockwool stock")
			var cname := String(HydroSimScript.CROP_SPECS[_bath_crop_key]["short_name"])
			_bath_note = "Sowed %d %s rockwool plug%s%s." % [sown, cname, ("s" if sown != 1 else ""), clamp_note]
		elif empty_n <= 0:
			_bath_note = "Tray is already full (0 empty cells)."
		else:
			_bath_note = "Out of sterile rockwool plugs — sterilize used plugs in the Steam Autoclave or open a reserve pack at the Prep Bench."
		do_refresh.call()

	# Seed Cultivar Selector (Lettuce or Dwarf Tomato; Potatoes start from seed tubers in Air-Gap DWC!)
	var crop_row := HBoxContainer.new()
	crop_row.add_theme_constant_override("separation", 6)
	_modal_body.add_child(crop_row)
	var crop_lbl := Label.new()
	crop_lbl.text = "Seed Cultivar:"
	crop_lbl.add_theme_font_size_override("font_size", 13)
	crop_row.add_child(crop_lbl)
	var crop_opt := OptionButton.new()
	crop_opt.add_item("Waldmann's Green Lettuce (NFT/DWC)", 0)
	crop_opt.add_item("Red Robin Dwarf Tomato (DWC recommended)", 1)
	crop_opt.selected = 1 if _bath_crop_key == "tomato" else 0
	crop_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	crop_opt.focus_mode = Control.FOCUS_NONE
	crop_opt.item_selected.connect(func(sel_i: int): _bath_crop_key = "tomato" if sel_i == 1 else "lettuce"; do_refresh.call())
	crop_row.add_child(crop_opt)

	var bath_basalt_cb := func():
		sim.set_use_basalt_plugs(not bool(sim.use_basalt_plugs))
		_play_sfx("sfx_ui_beep_ok")
		do_refresh.call()
	var bath_basalt_btn: Button = _add_btn_row([["Active Plug: Earth Rockwool", bath_basalt_cb]])[0]
	bath_basalt_btn.name = "BathBasaltPlugToggleBtn"

	# Count stepper row (1..15) + plain static Sow button
	var cnt_row := HBoxContainer.new()
	cnt_row.add_theme_constant_override("separation", 6)
	_modal_body.add_child(cnt_row)
	var cnt_lbl := Label.new()
	cnt_lbl.text = "Manual Plug Count (1–15):"
	cnt_lbl.add_theme_font_size_override("font_size", 13)
	cnt_row.add_child(cnt_lbl)

	var count_spin := SpinBox.new()
	count_spin.min_value = 1
	count_spin.max_value = 15
	count_spin.step = 1
	count_spin.value = clampi(_bath_sow_count, 1, 15)
	count_spin.custom_minimum_size = Vector2(76, 0)
	count_spin.value_changed.connect(func(v: float): _bath_sow_count = int(round(v)))
	cnt_row.add_child(count_spin)

	var sow_n_btn := Button.new()
	sow_n_btn.text = "Sow"
	sow_n_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sow_n_btn.focus_mode = Control.FOCUS_NONE
	var sow_manual_cb := func():
		count_spin.apply()
		_bath_sow_count = clampi(int(round(count_spin.value)), 1, 15)
		do_sow_n.call(_bath_sow_count)
	sow_n_btn.pressed.connect(sow_manual_cb)
	cnt_row.add_child(sow_n_btn)

	# Quick seeding presets (+1, +7, +14 full 3-channel NFT shelf, Fill)
	_add_btn_row([
		["Sow +1", func(): do_sow_n.call(1)],
		["Sow +7", func(): do_sow_n.call(7)],
		["Sow +14 (1 Shelf)", func(): do_sow_n.call(14)],
		["Fill Empty", func(): do_sow_n.call(15)],
	])

	var cell_btns: Array[Button] = []
	for row_i in range(3):
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 4)
		_modal_body.add_child(h)
		for col_i in range(5):
			var sidx := col_i * 3 + row_i
			var b := Button.new()
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			b.focus_mode = Control.FOCUS_NONE
			var target_idx := sidx
			b.pressed.connect(func(): _bath_selected_idx = target_idx; do_refresh.call())
			h.add_child(b)
			cell_btns.append(b)

	var sel_lbl := _add_info("", Color(0.86, 0.90, 0.92))
	var cell_act_btn: Button = _add_btn_row([["Sow Lettuce Seed in Cell", func():
		if not sim.germination_baths.has(target_bid):
			return
		var slots: Array = sim.germination_baths[target_bid].get("slots", [])
		var idx := clampi(_bath_selected_idx, 0, slots.size() - 1)
		if String(slots[idx].get("state", "empty")) == "empty":
			if not sim.sow_bath_slot(idx, target_bid, _bath_crop_key):
				_bath_note = "Out of sterile rockwool plugs — autoclave used plugs or open a reserve pack."
			else:
				_bath_note = ""
		else:
			sim.clear_bath_slot(idx, target_bid, true)
			_bath_note = "Pulled plug from Cell #%d -> +1 used rockwool plug for Autoclave." % (idx + 1)
		do_refresh.call()
	]])[0]

	var update_fn := func():
		if not sim.germination_baths.has(target_bid):
			close_modal()
			return
		var gb: Dictionary = sim.germination_baths[target_bid]
		var air_on := bool(gb.get("aerator_on", false))
		var light_on := bool(gb.get("light_on", false))
		water_lbl.text = "Tub Level: %s  (4 L bath)  |  Carried Carboy: %.2f L\nAir-Stone: %s  ·  Propagation Bar: %s" % [
			sim.describe_bath_water_visual(target_bid),
			sim.carboy_water_l,
			("Bubbling (2.5 W)" if (air_on and float(gb.get("water_l", 0.0)) >= 0.45) else ("ON — tub dry" if air_on else "OFF")),
			("ON (12 W)" if light_on else "OFF"),
		]
		air_btn.text = "Micro Air-Pump: ON (Turn OFF)" if air_on else "Micro Air-Pump: OFF (Turn ON)"
		light_btn.text = "Propagation LED: ON (Turn OFF)" if light_on else "Propagation LED: OFF (Turn ON)"

		if bool(gb.get("has_manual_reading", false)):
			meter_lbl.text = "Last Measured (%s): EC %.2f dS/m · pH %.2f · Temp %.1f °C (Frozen snapshot)" % [
				String(gb["last_measured_clock"]),
				float(gb["last_measured_ec"]),
				float(gb["last_measured_ph"]),
				float(gb["last_measured_temp"]),
			]
			meter_lbl.add_theme_color_override("font_color", Color(0.55, 0.96, 0.72))
		else:
			meter_lbl.text = "Unmeasured — dip handheld probe if you want to check bath EC, pH, or temperature."
			meter_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))

		var counts := sim.count_bath_stages(target_bid)
		var tray_start_sol := int(gb.get("started_sol", 0))
		var tray_start_badge := _format_sol_date_badge(tray_start_sol, String(gb.get("started_date", "")))
		if tray_start_badge != "":
			started_lbl.text = "Tray Started: %s" % tray_start_badge
			started_lbl.add_theme_color_override("font_color", Color(0.96, 0.88, 0.56))
		else:
			started_lbl.text = "Tray Started: Empty — sow sterile rockwool plugs below."
			started_lbl.add_theme_color_override("font_color", Color(0.74, 0.80, 0.84))

		var tessa_cert_b := sim.economy != null and sim.economy.is_unlock_active("tessa_leachate_certified")
		var b_tag := (" [Tessa Certified ✓]" if tessa_cert_b else " [Uncertified +0.18 pH/sol]") if int(sim.basalt_wool_plugs) > 0 else ""
		stock_lbl.text = "Sterile Plugs: %d Earth · %d Basalt Wool%s (Total %d)  ·  %d Used (Autoclave)" % [
			int(sim.earth_rockwool_plugs), int(sim.basalt_wool_plugs), b_tag,
			sim.sterile_rockwool_plugs, sim.used_rockwool_plugs,
		]
		bath_basalt_btn.disabled = int(sim.basalt_wool_plugs) <= 0 and not bool(sim.use_basalt_plugs)
		bath_basalt_btn.text = "Active Plug Media: Martian Basalt Wool ($6.46)" if bool(sim.use_basalt_plugs) else "Active Plug Media: Earth Rockwool ($227.70)"
		summary_lbl.text = "Tray Status: %d Rooted (NFT-ready) · %d Sprouting · %d Dormant · %d Empty" % [
			int(counts["rooted"]), int(counts["sprouting"]), int(counts["dormant"]), int(counts["empty"])
		]

		# Group active plugs by sowing batch (crop + sown_sol + sown_clock + stage) with exact planting timestamps & age!
		var slots: Array = gb.get("slots", [])
		var batch_order: Array[String] = []
		var batch_map: Dictionary = {}
		for s_it in slots:
			var s_st := String(s_it.get("state", "empty"))
			if s_st == "empty":
				continue
			var s_ck := String(s_it.get("crop_key", "lettuce"))
			var s_sol := int(s_it.get("sown_sol", 0))
			var s_clk := String(s_it.get("sown_clock", ""))
			var bkey := "%s|%d|%s|%s" % [s_ck, s_sol, s_clk, s_st]
			if not batch_map.has(bkey):
				batch_order.append(bkey)
				batch_map[bkey] = {
					"crop_key": s_ck,
					"sown_sol": s_sol,
					"sown_clock": s_clk,
					"sown_sim_h": float(s_it.get("sown_sim_h", sim.sim_hours)),
					"state": s_st,
					"count": 0,
				}
			batch_map[bkey]["count"] = int(batch_map[bkey]["count"]) + 1
		if batch_order.is_empty():
			batch_lbl.visible = false
		else:
			var blines: PackedStringArray = ["Planted Batches:"]
			for bk in batch_order:
				var bd: Dictionary = batch_map[bk]
				var cname := String(HydroSimScript.CROP_SPECS.get(String(bd["crop_key"]), {}).get("short_name", String(bd["crop_key"]).capitalize()))
				var age_h := maxf(0.0, sim.sim_hours - float(bd["sown_sim_h"]))
				var st_raw := String(bd["state"])
				var st_disp := "READY TO TRANSPLANT" if st_raw == "rooted" else ("Sprouting" if st_raw == "sprouting" else "Dormant")
				var clk_s := String(bd["sown_clock"]).strip_edges()
				var sol_s := int(bd["sown_sol"])
				var when_s := clk_s
				if sol_s > 0:
					var hm_idx := clk_s.find("·")
					if hm_idx >= 0:
						when_s = "Sol %d (%s)" % [sol_s, clk_s.substr(hm_idx + 1).strip_edges()]
					elif clk_s != "":
						when_s = "Sol %d (%s)" % [sol_s, clk_s]
					else:
						when_s = "Sol %d" % sol_s
				elif when_s == "":
					when_s = "Logged"
				blines.append("  • %s ×%d · Sown %s · %.1fh old · %s" % [cname, int(bd["count"]), when_s, age_h, st_disp])
			batch_lbl.visible = true
			batch_lbl.text = "\n".join(blines)

		bath_note_lbl.visible = _bath_note != ""
		bath_note_lbl.text = _bath_note

		var idx := clampi(_bath_selected_idx, 0, slots.size() - 1)
		for row_i in range(3):
			for col_i in range(5):
				var sidx := col_i * 3 + row_i
				var btn_i := row_i * 5 + col_i
				var s: Dictionary = slots[sidx]
				var sel := "▸" if sidx == idx else ""
				cell_btns[btn_i].text = "%s#%d\n%s" % [sel, sidx + 1, sim.describe_bath_slot_short(s)]

		var cur_s: Dictionary = slots[idx]
		var st := String(cur_s.get("state", "empty"))
		if st == "empty":
			sel_lbl.text = "Cell #%d: Empty tray cell — sow 1 sterile rockwool plug here." % (idx + 1)
			cell_act_btn.text = "Sow 1 Sterile Plug in Cell #%d" % (idx + 1)
		else:
			var cur_age := maxf(0.0, sim.sim_hours - float(cur_s.get("sown_sim_h", sim.sim_hours)))
			var cur_sol := int(cur_s.get("sown_sol", 0))
			var cur_clk := String(cur_s.get("sown_clock", "Logged"))
			var sown_disp := ("Sol %d · %s" % [cur_sol, cur_clk]) if (cur_sol > 0 and cur_clk.find("Sol") < 0) else cur_clk
			sel_lbl.text = "Cell #%d (%s)\nVisual Stage: %s\nSown: %s  (%.1fh old)" % [
				idx + 1, String(cur_s.get("cultivar", "Lettuce")),
				sim.describe_bath_slot_visual(cur_s),
				sown_disp, cur_age,
			]
			cell_act_btn.text = "Pull Plug from Cell #%d (-> Used Bin)" % (idx + 1)

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_autoclave_modal() -> void:
	_modal_title.text = "Benchtop Steam Autoclave (121 °C · 15 psi)"
	_add_info("Saturated-steam pressure sterilizer for reclaiming used basalt rockwool plugs (kills Pythium & root pathogens). ~87% survival yield per cycle; crumbled/root-bound fibers are discarded on unload.")
	_autoclave_note = ""

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# 1. Chamber Telemetry & Analog Gauge State
	_add_section("1 · Pressure Chamber & Steam Boiler")
	var status_lbl := _add_info("", Color(0.62, 0.90, 1.0))
	var boiler_lbl := _add_info("", Color(0.76, 0.88, 0.96))
	_add_btn_row([
		["Fill +0.5 L Steam Water", func(): sim.fill_autoclave_utility(0.5); do_refresh.call()],
		["Fill Steam Boiler (2.0 L)", func(): sim.fill_autoclave_utility(2.0); do_refresh.call()],
	])

	# 2. Rockwool Batch Loading (up to 30 used plugs)
	_modal_body.add_child(HSeparator.new())
	_add_section("2 · Used Basalt Rockwool Batch (Max 30 Plugs)")
	var inv_lbl := _add_info("", Color(0.78, 0.94, 0.80))
	var load_btns := _add_btn_row([
		["Load +5 Used", func(): sim.load_autoclave_plugs(5); do_refresh.call()],
		["Load +15 Used", func(): sim.load_autoclave_plugs(15); do_refresh.call()],
		["Load All (Max 30)", func(): sim.load_autoclave_plugs(HydroSimScript.AUTOCLAVE_CAPACITY); do_refresh.call()],
	])
	for lb: Button in load_btns:
		_register_tutorial_btn(lb, "autoclave_load")

	# 3. Sterilization Cycle Control (MarsClock-driven 30 min)
	_modal_body.add_child(HSeparator.new())
	_add_section("3 · 121 °C / 15 psi Steam Sterilization Cycle (30 min)")
	var on_start_cycle := func():
		var sres: Dictionary = sim.start_autoclave_cycle()
		if not bool(sres.get("ok", false)):
			_autoclave_note = String(sres.get("reason", "Cannot start cycle."))
		else:
			_autoclave_note = "Door handwheel locked — heating chamber to 121 °C / 15 psi on MarsClock."
		do_refresh.call()
	var on_unload_chamber := func():
		var ures: Dictionary = sim.unload_autoclave_chamber()
		if bool(ures.get("ok", false)):
			_autoclave_note = String(ures.get("note", "Chamber unloaded."))
		else:
			_autoclave_note = String(ures.get("reason", "Door locked."))
		do_refresh.call()
	var cycle_btns := _add_btn_row([
		["Start 121 °C Cycle (30 min · 0.35 L)", on_start_cycle],
		["Unload Chamber", on_unload_chamber],
	])
	var start_btn: Button = cycle_btns[0]
	var unload_btn: Button = cycle_btns[1]
	_register_tutorial_btn(start_btn, "autoclave_start")
	var note_lbl := _add_info("", Color(0.98, 0.84, 0.50))

	var update_fn := func():
		var ac: Dictionary = sim.autoclave
		var st := String(ac.get("state", "idle"))
		var locked := bool(ac.get("door_locked", false))
		var elapsed := float(ac.get("elapsed_min", 0.0))
		var dur := float(ac.get("cycle_duration_min", HydroSimScript.AUTOCLAVE_CYCLE_MIN))
		status_lbl.text = "Phase: %s\nBourdon Gauge: %.1f °C  ·  %.1f psi  |  Door: %s\nCycle Timer: %.1f / %.0f min  ·  Draw: %.0f W  ·  Completed Cycles: %d" % [
			sim.describe_autoclave_state(),
			float(ac.get("temp_c", sim.cabin_temp_c)),
			float(ac.get("pressure_psi", 0.0)),
			("LOCKED (PRESSURIZED)" if locked else "UNLOCKED"),
			elapsed, dur,
			float(ac.get("active_watts", 0.0)),
			int(ac.get("cycles_completed", 0)),
		]
		if st == "sterilizing":
			status_lbl.add_theme_color_override("font_color", Color(0.98, 0.56, 0.42))
		elif st == "complete":
			status_lbl.add_theme_color_override("font_color", Color(0.50, 0.96, 0.66))
		else:
			status_lbl.add_theme_color_override("font_color", Color(0.62, 0.90, 1.0))

		boiler_lbl.text = "Steam Boiler Water: %.2f / %.1f L  (0.35 L per cycle)  |  Carried Carboy: %.2f L" % [
			float(ac.get("water_l", 0.0)), float(ac.get("water_capacity_l", 2.0)), sim.carboy_water_l
		]
		var loaded := int(ac.get("loaded_plugs", 0))
		inv_lbl.text = "Chamber Basket: %d / %d used plugs loaded\nLab Sterile Plugs: %d  ·  Used Bin: %d  ·  Lifetime Reclaimed: %d (Attrition: %d)" % [
			loaded, HydroSimScript.AUTOCLAVE_CAPACITY,
			sim.sterile_rockwool_plugs, sim.used_rockwool_plugs,
			sim.total_plugs_autoclaved, sim.total_plugs_discarded_attrition,
		]
		var can_load := (st == "idle") and (not locked) and (sim.used_rockwool_plugs > 0) and (loaded < HydroSimScript.AUTOCLAVE_CAPACITY)
		for lb: Button in load_btns:
			lb.disabled = not can_load
		start_btn.disabled = (st != "idle") or (loaded <= 0) or (float(ac.get("water_l", 0.0)) < HydroSimScript.AUTOCLAVE_WATER_PER_CYCLE_L - 1e-5)
		unload_btn.disabled = locked or (st != "complete" and loaded <= 0)
		unload_btn.text = ("Unload %d Sterile Plugs" % int(ac.get("sterilized_yield", 0))) if st == "complete" else "Unload Chamber"

		var show_note := _autoclave_note if _autoclave_note != "" else String(ac.get("last_unload_note", ""))
		note_lbl.visible = show_note != ""
		note_lbl.text = show_note

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_rack_modal() -> void:
	if not sim.racks.has(_modal_target_id):
		close_modal()
		return
	var rk: Dictionary = sim.racks[_modal_target_id]
	var tiers_n := int(rk["tiers"])
	if tiers_n <= 1:
		_rack_scope_tier = -1
	elif _rack_scope_tier >= tiers_n:
		_rack_scope_tier = -1
	_modal_title.text = String(rk["label"])

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	# 1. Unified Rack / Shelf Crop Control (All 3 hex rows managed as a single rack!)
	_add_section("1 · Unified Rack Crop Control (All 3 Rows as One Unit)")

	var scope_active_sb := _make_panel_style(Color(0.10, 0.30, 0.24, 0.96), Color(0.42, 0.94, 0.68, 1.0))
	var scope_idle_sb := _make_panel_style(Color(0.07, 0.11, 0.15, 0.92), Color(0.24, 0.44, 0.54, 0.72))
	var scope_btns: Array[Dictionary] = []
	if tiers_n > 1:
		var scope_row := HBoxContainer.new()
		scope_row.add_theme_constant_override("separation", 6)
		_modal_body.add_child(scope_row)
		var scope_specs := [[-1, "Whole Rack (All Tiers)"]]
		for ti in range(tiers_n):
			scope_specs.append([ti, "Tier %d" % (ti + 1)])
		for sp in scope_specs:
			var t_val := int(sp[0])
			var t_lbl := String(sp[1])
			var sb := Button.new()
			sb.text = t_lbl
			sb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			sb.focus_mode = Control.FOCUS_NONE
			var set_scope_cb := func():
				_rack_scope_tier = t_val
				_rack_inspect_site_flat = 0
				do_refresh.call()
			sb.pressed.connect(set_scope_cb)
			scope_row.add_child(sb)
			scope_btns.append({"tier": t_val, "label": t_lbl, "btn": sb})

	var crop_summary_lbl := _add_info("", Color(0.76, 0.95, 0.82))
	var flow_summary_lbl := _add_info("", Color(0.62, 0.88, 1.0))

	var do_rack_transplant := func():
		var side := _get_rack_note_side(_modal_target_id)
		var res := sim.transplant_rack_from_bath(_modal_target_id, "", _rack_scope_tier, "", side)
		_rack_note = String(res.get("note", ""))
		do_refresh.call()
	var do_rack_harvest := func():
		var res := sim.harvest_rack_mature(_modal_target_id, _rack_scope_tier)
		if bool(res.get("ok", false)) and int(res.get("harvested_count", 0)) > 0:
			_play_sfx("sfx_harvest_snip")
		_rack_note = String(res.get("note", ""))
		do_refresh.call()
	var do_rack_clear_dead := func():
		var res := sim.clear_rack_dead(_modal_target_id, _rack_scope_tier)
		_rack_note = String(res.get("note", ""))
		do_refresh.call()
	var do_rack_clear_all := func():
		var res := sim.clear_rack_all(_modal_target_id, _rack_scope_tier)
		_rack_note = String(res.get("note", ""))
		do_refresh.call()

	var bulk_row1 := _add_btn_row([
		["Transplant Ready Seedlings", do_rack_transplant],
		["Harvest All Mature (0 ready)", do_rack_harvest],
	])
	var transplant_btn: Button = bulk_row1[0]
	var harvest_btn: Button = bulk_row1[1]
	_register_tutorial_btn(transplant_btn, "transplant_rack")
	_register_tutorial_btn(harvest_btn, "harvest_rack_mature")

	var bulk_row2 := _add_btn_row([
		["Clear All Dead (0 dead)", do_rack_clear_dead],
		["Clear All Plants (0 total)", do_rack_clear_all],
	])
	var clear_dead_btn: Button = bulk_row2[0]
	var clear_all_btn: Button = bulk_row2[1]

	var rack_note_lbl := _add_info("", Color(0.98, 0.84, 0.48))

	# 1B. Phase 2 Upgrades: Cal Daytime ROSA TOU Photoperiod & Keiko Compost Mineral-Tea
	var rack_tou_cb := func():
		var cur_tou := bool(sim.racks[_modal_target_id].get("tou_daytime_only", false))
		var tres: Dictionary = sim.set_unit_tou_daytime(_modal_target_id, not cur_tou)
		_rack_note = String(tres.get("note", tres.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if bool(tres.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var rack_tou_btn: Button = _add_btn_row([["Daytime ROSA TOU (08:00–17:00 · $106.63/kWh)", rack_tou_cb]])[0]
	rack_tou_btn.name = "DaytimeROSA_TOUBtn"
	var rack_tou_hint := _add_info("", Color(0.94, 0.78, 0.44))
	rack_tou_hint.add_theme_font_size_override("font_size", 12)

	var rack_keiko_box := VBoxContainer.new()
	rack_keiko_box.name = "KeikoCompostControls"
	rack_keiko_box.add_theme_constant_override("separation", 4)
	_modal_body.add_child(rack_keiko_box)
	var rack_keiko_lbl := _add_info("", Color(0.58, 0.94, 0.72), rack_keiko_box)
	rack_keiko_lbl.add_theme_font_size_override("font_size", 12)
	var rack_compost_cb := func():
		var res := sim.compost_harvest_waste(_modal_target_id)
		_rack_note = String(res.get("note", res.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if bool(res.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var rack_brew_cb := func():
		var res := sim.brew_compost_tea()
		_rack_note = String(res.get("note", res.get("error", "")))
		_play_sfx("sfx_ui_beep_ok" if bool(res.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var rack_dose_tea_cb := func():
		var res := sim.dose_compost_tea(_modal_target_id, 100.0)
		_rack_note = String(res.get("note", res.get("error", "")))
		_play_sfx("sfx_peristaltic_dose" if bool(res.get("ok", false)) else "sfx_ui_alert_warn")
		do_refresh.call()
	var rack_keiko_btns := _add_btn_row([
		["Compost Harvest Waste", rack_compost_cb],
		["Brew Mineral Tea", rack_brew_cb],
		["Dose Mineral Tea (+100 mL)", rack_dose_tea_cb],
	], rack_keiko_box)
	var rack_brew_btn: Button = rack_keiko_btns[1]
	var rack_tea_btn: Button = rack_keiko_btns[2]

	# 2. Collapsible Per-Plant Symptom Inspector (inspect any site across all 3 rows in place!)
	_modal_body.add_child(HSeparator.new())
	var toggle_insp_cb := func():
		_rack_inspect_expanded = not _rack_inspect_expanded
		do_refresh.call()
	var insp_toggle_btn: Button = _add_btn_row([["Show Per-Plant Symptom Inspector", toggle_insp_cb]])[0]

	var insp_box := VBoxContainer.new()
	insp_box.add_theme_constant_override("separation", 6)
	insp_box.visible = _rack_inspect_expanded
	_modal_body.add_child(insp_box)

	var nav_row := HBoxContainer.new()
	nav_row.add_theme_constant_override("separation", 6)
	insp_box.add_child(nav_row)
	var prev_site_btn := Button.new()
	prev_site_btn.text = "< Prev Plant"
	prev_site_btn.focus_mode = Control.FOCUS_NONE
	var prev_cb := func():
		_rack_inspect_site_flat -= 1
		do_refresh.call()
	prev_site_btn.pressed.connect(prev_cb)
	nav_row.add_child(prev_site_btn)

	var insp_pos_lbl := Label.new()
	insp_pos_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	insp_pos_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	insp_pos_lbl.add_theme_font_size_override("font_size", 13)
	insp_pos_lbl.add_theme_color_override("font_color", Color(0.76, 0.90, 0.96))
	nav_row.add_child(insp_pos_lbl)

	var next_site_btn := Button.new()
	next_site_btn.text = "Next Plant >"
	next_site_btn.focus_mode = Control.FOCUS_NONE
	var next_cb := func():
		_rack_inspect_site_flat += 1
		do_refresh.call()
	next_site_btn.pressed.connect(next_cb)
	nav_row.add_child(next_site_btn)

	var insp_detail_lbl := _add_info("", Color(0.74, 0.94, 0.80), insp_box)
	var cur_insp_pid: Array[String] = [""]
	var insp_harv_cb := func():
		if cur_insp_pid[0] != "" and sim.plants.has(cur_insp_pid[0]):
			var hr := sim.harvest_plant(cur_insp_pid[0])
			_rack_note = ("Weighed Harvest: %.1f g fresh" % float(hr.get("fresh_g", 0.0))) if bool(hr.get("ok", false)) else String(hr.get("reason", "Not ready to harvest."))
			do_refresh.call()
	var insp_clr_cb := func():
		if cur_insp_pid[0] != "" and sim.plants.has(cur_insp_pid[0]):
			var cr := sim.clear_plant(cur_insp_pid[0])
			if bool(cr.get("ok", false)):
				_rack_note = "Pulled & cleared plant%s." % (" (+1 used rockwool plug recovered)" if bool(cr.get("used_plug_recovered", false)) else "")
			do_refresh.call()
	var insp_act_row := HBoxContainer.new()
	insp_act_row.add_theme_constant_override("separation", 6)
	insp_box.add_child(insp_act_row)
	var insp_harv_btn := Button.new()
	insp_harv_btn.text = "Harvest Selected Plant"
	insp_harv_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	insp_harv_btn.focus_mode = Control.FOCUS_NONE
	insp_harv_btn.pressed.connect(insp_harv_cb)
	insp_act_row.add_child(insp_harv_btn)
	var insp_clr_btn := Button.new()
	insp_clr_btn.text = "Pull / Clear Plant"
	insp_clr_btn.custom_minimum_size = Vector2(148, 0)
	insp_clr_btn.focus_mode = Control.FOCUS_NONE
	insp_clr_btn.pressed.connect(insp_clr_cb)
	insp_act_row.add_child(insp_clr_btn)

	# 3. Rack Hardware, LEDs, Sump & Individual Lane Drill-Down
	var default_res := ""
	var rack_reservoirs: Array[String] = []
	for rid: String in sim.reservoirs:
		if sim.reservoirs[rid]["rack_id"] == _modal_target_id:
			rack_reservoirs.append(rid)
			if default_res == "":
				default_res = rid
	if default_res == "" and not sim.reservoirs.is_empty():
		default_res = sim.reservoirs.keys()[0]

	var res_btns: Dictionary = {}
	if not rack_reservoirs.is_empty():
		_modal_body.add_child(HSeparator.new())
		_add_section("2 · Frame Reservoirs / Sumps & Overhead LEDs")
		for rid: String in rack_reservoirs:
			var target_rid := rid
			var inspect_res_cb := func(): navigate_to_station("reservoir", target_rid)
			res_btns[target_rid] = _add_btn_row([["", inspect_res_cb]])[0]
	else:
		_modal_body.add_child(HSeparator.new())
		_add_section("2 · Frame Hardware, Overhead LEDs & Individual Lanes")

	for ti in range(tiers_n):
		var tier_channels: Array[String] = sim.get_rack_channels(_modal_target_id, ti)
		var led_id := ""
		for lid: String in sim.lights:
			if sim.lights[lid]["rack_id"] == _modal_target_id and int(sim.lights[lid]["tier_idx"]) == ti:
				led_id = lid
				break
		var tier_i := ti
		_add_info("Tier %d (Height %.2f m · %d/3 Hex NFT Lanes)" % [ti + 1, float(rk["tier_heights"][ti]), tier_channels.size()], Color(0.70, 0.82, 0.88))
		if led_id == "":
			var add_led_cb := func():
				sim.add_light(_modal_target_id, tier_i, 220.0, 2)
				rebuild_visuals_requested.emit()
				_rebuild_modal_contents()
			_add_btn_row([["+ Hang Dual Linear LED Rig (220W)", add_led_cb]])
		else:
			var target_lid := led_id
			var adjust_led_cb := func(): navigate_to_station("light", target_lid)
			_add_btn_row([["Adjust %s" % sim.lights[target_lid]["label"], adjust_led_cb]])
		if tier_channels.is_empty():
			var add_all_cb := func():
				sim.add_tier_channels(_modal_target_id, tier_i, default_res)
				rebuild_visuals_requested.emit()
				_rebuild_modal_contents()
			_add_btn_row([["+ Mount 3 Hex-Packed NFT Channels (14 Sites)", add_all_cb]])
		elif tier_channels.size() < HydroSimScript.HEX_CHANNELS_PER_TIER:
			var add_lane_cb := func():
				sim.add_channel(_modal_target_id, tier_i, default_res)
				rebuild_visuals_requested.emit()
				_rebuild_modal_contents()
			_add_btn_row([["+ Mount Next NFT Lane (%d/3)" % [tier_channels.size() + 1], add_lane_cb]])
		if not tier_channels.is_empty():
			var lane_row_specs: Array = []
			for cid in tier_channels:
				var target_cid := cid
				var inspect_ch_cb := func(): navigate_to_station("site", target_cid, 0)
				lane_row_specs.append(["Inspect %s" % sim.channels[target_cid]["label"], inspect_ch_cb])
			_add_btn_row(lane_row_specs)

	var update_fn := func():
		if not sim.racks.has(_modal_target_id):
			close_modal()
			return
		for sb_e in scope_btns:
			var is_sel := int(sb_e["tier"]) == _rack_scope_tier
			var sb: Button = sb_e["btn"]
			sb.text = ("▸ " + String(sb_e["label"])) if is_sel else String(sb_e["label"])
			sb.add_theme_stylebox_override("normal", scope_active_sb if is_sel else scope_idle_sb)

		var summ: Dictionary = sim.get_rack_crop_summary(_modal_target_id, _rack_scope_tier)
		var total_s := int(summ["total_sites"])
		var occ := int(summ["occupied"])
		var empty_s := int(summ["empty"])
		var living := int(summ["living"])
		var dead := int(summ["dead"])
		var mature := int(summ["mature"])
		var senescent := int(summ["senescent"])
		var crops: Dictionary = summ["crops"]
		var started_badge := _format_sol_date_badge(int(summ["started_sol"]), String(summ["started_date"]))
		var ready_plugs := sim.count_rooted_bath_plugs()

		var crop_parts: PackedStringArray = []
		for ck_k: String in crops:
			var cname := String(HydroSimScript.CROP_SPECS.get(ck_k, {}).get("short_name", ck_k.capitalize()))
			crop_parts.append("%s ×%d" % [cname, int(crops[ck_k])])
		var crop_line := ("Crops: " + " · ".join(crop_parts)) if not crop_parts.is_empty() else "Crops: None planted"
		var start_line := ("  ·  Started: %s" % started_badge) if started_badge != "" else ""
		var spent_part := (" · Spent: %d" % senescent) if senescent > 0 else ""

		# Show tomato multi-harvest flush summary when tomatoes are present on this rack
		var ch_ids := sim.get_rack_channels(_modal_target_id, _rack_scope_tier)
		var tom_flush_note := ""
		var flow_str := "No NFT channels mounted"
		var plumbed_res_name := "Unconnected"
		var occupied_list: Array[Dictionary] = []
		for cid in ch_ids:
			var ch_d: Dictionary = sim.channels[cid]
			if flow_str == "No NFT channels mounted":
				flow_str = sim.describe_root_film_visual(ch_d)
				var ch_rid := String(ch_d.get("reservoir_id", ""))
				if ch_rid != "" and sim.reservoirs.has(ch_rid):
					plumbed_res_name = String(sim.reservoirs[ch_rid]["label"])
			for si in range(int(ch_d["site_count"])):
				var pid := String(ch_d["site_plants"][si])
				if pid != "" and sim.plants.has(pid):
					var pl: Dictionary = sim.plants[pid]
					occupied_list.append({"ch_label": String(ch_d["label"]), "site_idx": si, "pid": pid})
					if tom_flush_note == "" and String(pl.get("crop_key", "")) == "tomato":
						tom_flush_note = "\n" + _format_tomato_flush_status(pl)

		crop_summary_lbl.text = "Sites: %d / %d occupied (%d empty)%s\nLiving: %d · Mature: %d · Dead: %d%s\n%s%s" % [
			occ, total_s, empty_s, start_line, living, mature, dead, spent_part, crop_line, tom_flush_note
		]
		flow_summary_lbl.text = "Channels: %d lanes · Flow: %s · Sump: %s" % [ch_ids.size(), flow_str, plumbed_res_name]

		transplant_btn.text = "Transplant Ready Seedlings (+fill %d empty · %d ready)" % [empty_s, ready_plugs]
		transplant_btn.disabled = (empty_s <= 0) or (ready_plugs <= 0)
		harvest_btn.text = "Harvest All Mature (%d ready)" % mature
		harvest_btn.disabled = (mature <= 0)
		clear_dead_btn.text = "Clear All Dead (%d dead)" % dead
		clear_dead_btn.disabled = (dead <= 0)
		clear_all_btn.text = "Clear All Plants (%d total)" % occ
		clear_all_btn.disabled = (occ <= 0)

		rack_note_lbl.visible = _rack_note != ""
		rack_note_lbl.text = _rack_note

		insp_toggle_btn.text = ("%s Per-Plant Symptom Inspector (%d occupied)" % [("Hide" if _rack_inspect_expanded else "Show"), occupied_list.size()])
		insp_box.visible = _rack_inspect_expanded
		if _rack_inspect_expanded:
			if occupied_list.is_empty():
				cur_insp_pid[0] = ""
				insp_pos_lbl.text = "0 / 0 plants"
				insp_detail_lbl.text = "No plants in selected scope. Transplant rooted seedlings from a Mini-DWC tray above."
				insp_detail_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))
				prev_site_btn.disabled = true
				next_site_btn.disabled = true
				insp_act_row.visible = false
			else:
				var n_occ := occupied_list.size()
				_rack_inspect_site_flat = posmod(_rack_inspect_site_flat, n_occ)
				var entry: Dictionary = occupied_list[_rack_inspect_site_flat]
				var pid := String(entry["pid"])
				cur_insp_pid[0] = pid
				var p: Dictionary = sim.plants[pid]
				var p_ck := String(p.get("crop_key", "lettuce"))
				var p_alive := bool(p.get("alive", false))
				var p_flush := ("\n" + _format_tomato_flush_status(p)) if p_ck == "tomato" else ""
				insp_pos_lbl.text = "Plant %d / %d · %s Site #%d" % [_rack_inspect_site_flat + 1, n_occ, String(entry["ch_label"]), int(entry["site_idx"]) + 1]
				insp_detail_lbl.text = "Cultivar: %s%s\nVisual Stage: %s\nFoliage: %s\nRoots: %s\nPlanted: %s" % [
					String(p["cultivar"]), p_flush,
					sim.describe_plant_stage_visual(p),
					sim.describe_plant_foliage_visual(p),
					sim.describe_plant_roots_visual(p),
					String(p.get("planted_clock", "Logged")),
				]
				insp_detail_lbl.add_theme_color_override("font_color", Color(0.68, 0.96, 0.74) if p_alive else Color(0.95, 0.42, 0.35))
				prev_site_btn.disabled = n_occ <= 1
				next_site_btn.disabled = n_occ <= 1
				insp_act_row.visible = true
				if p_ck == "tomato":
					var hc := int(p.get("harvest_count", 0))
					var max_f := HydroSimScript.TOMATO_MAX_FLUSHES
					insp_harv_btn.text = "Harvest Ripe Tomatoes (Flush %d/%d)" % [mini(hc + 1, max_f), max_f]
					insp_harv_btn.disabled = (not p_alive) or (String(p.get("stage", "")) != "harvestable")
				else:
					insp_harv_btn.text = "Harvest Selected Plant"
					insp_harv_btn.disabled = not p_alive

		for rid: String in res_btns:
			if sim.reservoirs.has(rid):
				var rr: Dictionary = sim.reservoirs[rid]
				(res_btns[rid] as Button).text = "Inspect " + _format_reservoir_summary(rr)

		var cur_rk: Dictionary = sim.racks[_modal_target_id]
		var cal_ok_r := bool(sim.earth_mode) or sim.economy == null or sim.economy.is_unlock_active("cal_tou_unlocked")
		var cur_tou_r := bool(cur_rk.get("tou_daytime_only", false))
		rack_tou_btn.disabled = not cal_ok_r
		rack_tou_btn.text = ("Daytime ROSA TOU (08:00–17:00 · $106.63/kWh): %s" % ("ON" if cur_tou_r else "OFF")) if cal_ok_r else "Daytime ROSA TOU (08:00–17:00 · $106.63/kWh) [Locked]"
		rack_tou_hint.visible = not cal_ok_r
		rack_tou_hint.text = "Unlock via Cal (H1 B-01 NOC)"

		var keiko_ok_r := sim.economy != null and sim.economy.is_unlock_active("keiko_compost_unlocked")
		rack_keiko_box.visible = keiko_ok_r
		if keiko_ok_r:
			rack_keiko_lbl.text = "Keiko Compost Mineral-Tea — Biomass: %.2f kg  ·  Mineral Tea Stock: %.0f mL" % [sim.compost_biomass_kg, sim.compost_tea_ml]
			rack_brew_btn.disabled = sim.compost_biomass_kg < 0.02
			rack_tea_btn.disabled = sim.compost_tea_ml < 1.0

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _do_bunk_skip(hours: float, label_hint: String = "") -> void:
	var res: Dictionary = {}
	var did_cb := false
	if _bunk_skip_cb.is_valid():
		did_cb = true
		var raw: Variant = _bunk_skip_cb.call(hours)
		if raw is Dictionary:
			res = raw as Dictionary
	else:
		res = sim.bunk_skip(hours)
		autosave_requested.emit()
	var elapsed_h := float(res.get("elapsed_h", 0.0))
	var interrupted := bool(res.get("interrupted", false))
	var autosaved := bool(res.get("autosaved", false))
	var tag := label_hint if label_hint != "" else ("+%.1fh" % elapsed_h)
	if interrupted:
		var ireason := String(res.get("reason", "Lab alert triggered"))
		_bunk_skip_note = "Skip stopped early after %.1fh (%s)%s" % [elapsed_h, ireason, (" · Auto-saved" if autosaved else "")]
	elif elapsed_h > 0.0:
		_bunk_skip_note = "Skipped %s%s" % [tag, (" · Auto-saved" if autosaved else (" · Synced" if did_cb else ""))]


func _do_bunk_skip_sols(sols: float) -> void:
	var lbl := "+¼ Sol" if is_equal_approx(sols, 0.25) else ("+1 Sol" if is_equal_approx(sols, 1.0) else ("+%.0f Sols" % sols))
	_do_bunk_skip(maxf(sols, 0.0) * HydroSimScript.MARS_SOL_HOURS, lbl)


func _do_set_clock_paused(is_paused: bool) -> void:
	if _clock_pause_cb.is_valid():
		_clock_pause_cb.call(is_paused)
	else:
		sim.paused = is_paused


func _do_set_clock_rate_min_per_sec(min_per_sec: float) -> void:
	if _clock_rate_cb.is_valid():
		_clock_rate_cb.call(min_per_sec)
	else:
		sim.paused = false
		sim.time_scale = min_per_sec * 60.0


func _build_lab_control_modal() -> void:
	_modal_title.text = "Lab Operations · Time & Ledgers"

	_add_section("World Clock Sync (MarsClock · 24h 37m Sol)")
	var clock_info := _add_info("", Color(0.75, 0.94, 1.0))
	if sim.mars_clock_linked:
		_add_info("Hydroponics plants, transpiration, EC/pH, pumps, and LED photoperiods advance automatically with Martian world time.", Color(0.70, 0.84, 0.88))
	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	if sim.mars_clock_linked:
		_add_btn_row([
			["Pause", func(): _do_set_clock_paused(true); do_refresh.call()],
			["Live (3.3m/s)", func(): _do_set_clock_rate_min_per_sec(3.3); do_refresh.call()],
			["Fast (20m/s)", func(): _do_set_clock_rate_min_per_sec(20.0); do_refresh.call()],
			["Turbo (80m/s)", func(): _do_set_clock_rate_min_per_sec(80.0); do_refresh.call()],
		])
	else:
		_add_btn_row([
			["Pause", func(): _do_set_clock_paused(true); do_refresh.call()],
			["1x", func(): sim.paused = false; sim.time_scale = 1.0; do_refresh.call()],
			["60x", func(): sim.paused = false; sim.time_scale = 60.0; do_refresh.call()],
			["600x", func(): sim.paused = false; sim.time_scale = 600.0; do_refresh.call()],
			["3600x", func(): sim.paused = false; sim.time_scale = 3600.0; do_refresh.call()],
		])

	_add_section("Bunk Skip (Martian Sols · Syncs MarsClock)")
	_add_btn_row([
		["+¼ Sol", func(): _do_bunk_skip_sols(0.25); do_refresh.call()],
		["+1 Sol", func(): _do_bunk_skip_sols(1.0); do_refresh.call()],
		["+3 Sols", func(): _do_bunk_skip_sols(3.0); do_refresh.call()],
		["+7 Sols", func(): _do_bunk_skip_sols(7.0); do_refresh.call()],
	])
	var skip_note_lbl := _add_info("", Color(0.55, 0.96, 0.72))

	_modal_body.add_child(HSeparator.new())
	_add_section("Modular Construction, Propagation & Sterilization")
	var build_cb := func():
		close_modal()
		build_mode_requested.emit(true)
	_add_btn_row([
		["Enter Build Mode [B]", build_cb],
		["Steam Autoclave", func(): navigate_to_station("autoclave", "autoclave")],
		["Prep Bench", func(): navigate_to_station("prep_bench", "prep_bench")],
	])
	var lab_tray_btns: Dictionary = {}
	var lab_tray_keys := sim.germination_baths.keys()
	lab_tray_keys.sort()
	for bid_v in lab_tray_keys:
		var bid := String(bid_v)
		var target_bid := bid
		lab_tray_btns[bid] = _add_btn_row([["", func(): navigate_to_station("germination_bath", target_bid)]])[0]

	_modal_body.add_child(HSeparator.new())
	_add_section("H2 Lab HVAC & Canopy Airflow")
	var climate_lbl := _add_info("", Color(0.76, 0.92, 0.96))
	_add_slider("Cabin Temp (°C)", 16.0, 32.0, 0.5, sim.cabin_temp_c, func(v: float):
		sim.set_cabin_climate(v, sim.cabin_rh, sim.cabin_co2_ppm, sim.canopy_airflow_m_s)
		do_refresh.call()
	)
	_add_slider("Relative Humidity (%)", 30.0, 95.0, 1.0, sim.cabin_rh * 100.0, func(v: float):
		sim.set_cabin_climate(sim.cabin_temp_c, v / 100.0, sim.cabin_co2_ppm, sim.canopy_airflow_m_s)
		do_refresh.call()
	)
	_add_slider("Canopy Airflow Fan (m/s)", 0.05, 0.80, 0.05, sim.canopy_airflow_m_s, func(v: float):
		sim.set_cabin_climate(sim.cabin_temp_c, sim.cabin_rh, sim.cabin_co2_ppm, v)
		do_refresh.call()
	)
	_add_slider("Cabin CO₂ (ppm)", 400.0, 1600.0, 50.0, sim.cabin_co2_ppm, func(v: float):
		sim.set_cabin_climate(sim.cabin_temp_c, sim.cabin_rh, v, sim.canopy_airflow_m_s)
		do_refresh.call()
	)

	_modal_body.add_child(HSeparator.new())
	_add_section("Utility Meters & Weighed Harvest Log")
	var ledger_lbl := _add_info("")

	_modal_body.add_child(HSeparator.new())
	_add_section("Reservoirs (Last Hand-Measured Readings)")
	var res_btns: Dictionary = {}
	if sim.reservoirs.is_empty():
		_add_info("No growth shelves or reservoirs placed yet — enter Build Mode [B] to place your first modular NFT rack.", Color(0.76, 0.84, 0.88))
	for rid: String in sim.reservoirs:
		var target_rid := rid
		var jump_cb := func(): navigate_to_station("reservoir", target_rid)
		res_btns[rid] = _add_btn_row([["", jump_cb]])[0]

	var update_fn := func():
		clock_info.text = "%s  |  Status: %s" % [sim.format_clock(), _format_speed_badge()]
		skip_note_lbl.visible = _bunk_skip_note != ""
		skip_note_lbl.text = _bunk_skip_note
		climate_lbl.text = "Temp: %.1f °C · RH: %.0f%% · VPD: %.2f kPa · Airflow: %.2f m/s · CO₂: %.0f ppm" % [
			sim.cabin_temp_c, sim.cabin_rh * 100.0, sim.compute_vpd_kpa(), sim.canopy_airflow_m_s, sim.cabin_co2_ppm
		]
		ledger_lbl.text = "Breaker Draw: %.1f W  ·  Electrical Meter: %.2f kWh\nUtility Water Drawn: %.2f L  ·  Rockwool: %d Sterile / %d Used / %d Packs\nAutoclave: %s\nHarvest Totals: %.1f g fresh (Lettuce %.0fg · Tomato %.0fg · Potato %.0fg)" % [
			sim.current_power_w, sim.total_energy_kwh,
			sim.total_water_drawn_l, sim.sterile_rockwool_plugs, sim.used_rockwool_plugs, sim.rockwool_reserve_packs,
			sim.describe_autoclave_state(),
			sim.total_harvest_fresh_g,
			float(sim.harvest_by_crop.get("lettuce", 0.0)),
			float(sim.harvest_by_crop.get("tomato", 0.0)),
			float(sim.harvest_by_crop.get("potato", 0.0)),
		]
		for bid: String in lab_tray_btns:
			if sim.germination_baths.has(bid):
				var gb: Dictionary = sim.germination_baths[bid]
				var c := sim.count_bath_stages(bid)
				(lab_tray_btns[bid] as Button).text = "%s — %d Rooted · %d Sprout · %d Empty" % [
					String(gb["label"]), int(c["rooted"]), int(c["sprouting"]), int(c["empty"])
				]
		for rid: String in res_btns:
			if sim.reservoirs.has(rid):
				var rr: Dictionary = sim.reservoirs[rid]
				(res_btns[rid] as Button).text = _format_reservoir_summary(rr)

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _add_slider(label_text: String, min_v: float, max_v: float, step_v: float, cur_v: float, on_change: Callable, parent: Control = null) -> void:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	(parent if parent != null else _modal_body).add_child(box)

	var lbl := Label.new()
	lbl.text = "%s: %.2f" % [label_text, cur_v]
	lbl.add_theme_font_size_override("font_size", 13)
	box.add_child(lbl)

	var sl := HSlider.new()
	sl.min_value = min_v
	sl.max_value = max_v
	sl.step = step_v
	sl.value = cur_v
	sl.value_changed.connect(func(val: float):
		lbl.text = "%s: %.2f" % [label_text, val]
		on_change.call(val)
	)
	box.add_child(sl)
