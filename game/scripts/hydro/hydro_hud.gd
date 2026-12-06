extends CanvasLayer
## Clean laboratory HUD & interactive station inspector panels for Modular Hydroponics.
## Keeps normal walkthrough uncluttered; detailed controls appear when inspecting a station or pressing Tab.
## All modal controls update in place (never queue_free'd on refresh ticks or value clicks)
## so stationary cursors reliably hover and activate every button.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")

signal modal_changed(is_open: bool)
signal build_mode_requested(active: bool)
signal rebuild_visuals_requested()

var sim: HydroSimScript = null
var _bunk_skip_cb: Callable = Callable()
var _clock_rate_cb: Callable = Callable()
var _clock_pause_cb: Callable = Callable()

# Always-visible compact HUD widgets
var _clock_lbl: Label = null
var _power_lbl: Label = null
var _carboy_lbl: Label = null
var _carboy_bar: ProgressBar = null
var _proto_lbl: Label = null
var _alert_panel: PanelContainer = null
var _alert_lbl: Label = null
var _build_bar: PanelContainer = null
var _build_lbl: Label = null

# Modal inspector panel (opens on station click or Tab)
var _modal_bg: PanelContainer = null
var _back_btn: Button = null
var _modal_title: Label = null
var _modal_body: VBoxContainer = null
var _modal_open: bool = false
var _modal_kind: String = ""
var _modal_target_id: String = ""
var _modal_aux_idx: int = -1
var _last_sample_text: String = ""
var _modal_refresh_fn: Callable = Callable()
var _nav_history: Array[Dictionary] = []

var _refresh_accum: float = 0.0


func setup(p_sim: HydroSimScript) -> void:
	sim = p_sim
	layer = 5
	_build_ui()
	refresh_status()


func set_time_callbacks(bunk_skip_cb: Callable, clock_rate_cb: Callable, clock_pause_cb: Callable) -> void:
	_bunk_skip_cb = bunk_skip_cb
	_clock_rate_cb = clock_rate_cb
	_clock_pause_cb = clock_pause_cb


func is_modal_open() -> bool:
	return _modal_open


func can_navigate_back() -> bool:
	return not _nav_history.is_empty()


func get_nav_history_depth() -> int:
	return _nav_history.size()


func open_station(kind: String, target_id: String = "", aux_idx: int = -1) -> void:
	_nav_history.clear()
	_open_modal_state(kind, target_id, aux_idx, true)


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
	_last_sample_text = ""
	_modal_open = true
	_modal_bg.visible = true
	_update_back_button()
	_rebuild_modal_contents()
	if emit_open and _modal_open:
		modal_changed.emit(true)


func _is_station_valid(kind: String, target_id: String) -> bool:
	if sim == null:
		return false
	match kind:
		"reservoir":
			return sim.reservoirs.has(target_id)
		"site":
			return sim.channels.has(target_id)
		"light":
			return sim.lights.has(target_id)
		"rack":
			return sim.racks.has(target_id)
		"water_tap", "prep_bench", "lab_control":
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
	if not _modal_open:
		return
	_modal_open = false
	_modal_bg.visible = false
	_modal_refresh_fn = Callable()
	modal_changed.emit(false)


func set_build_bar(active: bool, text: String) -> void:
	if _build_bar != null:
		_build_bar.visible = active
		_build_lbl.text = text


func _process(delta: float) -> void:
	if sim == null:
		return
	_refresh_accum += delta
	if _refresh_accum >= 0.20:
		_refresh_accum = 0.0
		refresh_status()
		_refresh_modal_in_place()


func _refresh_modal_in_place() -> void:
	if _modal_open and _modal_refresh_fn.is_valid():
		_modal_refresh_fn.call()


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


func _build_ui() -> void:
	var dark_bg := Color(0.07, 0.09, 0.12, 0.88)
	var accent_border := Color(0.28, 0.56, 0.66, 0.75)

	# --- TOP-LEFT COMPACT TELEMETRY STRIP ---
	var top_left := PanelContainer.new()
	top_left.anchor_left = 0.0
	top_left.anchor_top = 0.0
	top_left.offset_left = 16
	top_left.offset_top = 14
	top_left.offset_right = 385
	top_left.add_theme_stylebox_override("panel", _make_panel_style(dark_bg, accent_border))
	top_left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(top_left)

	var tl_v := VBoxContainer.new()
	tl_v.add_theme_constant_override("separation", 4)
	tl_v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_left.add_child(tl_v)

	_clock_lbl = Label.new()
	_clock_lbl.add_theme_font_size_override("font_size", 16)
	_clock_lbl.add_theme_color_override("font_color", Color(0.88, 0.96, 1.0))
	tl_v.add_child(_clock_lbl)

	_power_lbl = Label.new()
	_power_lbl.add_theme_font_size_override("font_size", 13)
	_power_lbl.add_theme_color_override("font_color", Color(0.95, 0.84, 0.48))
	tl_v.add_child(_power_lbl)

	var cb_row := HBoxContainer.new()
	cb_row.add_theme_constant_override("separation", 8)
	cb_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tl_v.add_child(cb_row)

	_carboy_lbl = Label.new()
	_carboy_lbl.add_theme_font_size_override("font_size", 13)
	_carboy_lbl.add_theme_color_override("font_color", Color(0.55, 0.85, 1.0))
	cb_row.add_child(_carboy_lbl)

	_carboy_bar = ProgressBar.new()
	_carboy_bar.min_value = 0.0
	_carboy_bar.max_value = 10.0
	_carboy_bar.show_percentage = false
	_carboy_bar.custom_minimum_size = Vector2(120, 12)
	_carboy_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cb_row.add_child(_carboy_bar)

	tl_v.add_child(HSeparator.new())

	_proto_lbl = Label.new()
	_proto_lbl.add_theme_font_size_override("font_size", 12)
	_proto_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_proto_lbl.add_theme_color_override("font_color", Color(0.76, 0.92, 0.82))
	tl_v.add_child(_proto_lbl)

	var hint_lbl := Label.new()
	hint_lbl.text = "[Tab] Lab & Time  ·  [B] Build Mode  ·  [T] Skip +24h  ·  [F6] Lab Spawn"
	hint_lbl.add_theme_font_size_override("font_size", 11)
	hint_lbl.add_theme_color_override("font_color", Color(0.62, 0.70, 0.76))
	tl_v.add_child(hint_lbl)

	# --- TOP-CENTER ALERT BANNER ---
	_alert_panel = PanelContainer.new()
	_alert_panel.anchor_left = 0.5
	_alert_panel.anchor_right = 0.5
	_alert_panel.anchor_top = 0.0
	_alert_panel.offset_left = -280
	_alert_panel.offset_right = 280
	_alert_panel.offset_top = 14
	_alert_panel.add_theme_stylebox_override("panel", _make_panel_style(Color(0.32, 0.08, 0.06, 0.94), Color(1.0, 0.42, 0.30)))
	_alert_panel.visible = false
	add_child(_alert_panel)

	var al_h := HBoxContainer.new()
	al_h.add_theme_constant_override("separation", 10)
	_alert_panel.add_child(al_h)

	_alert_lbl = Label.new()
	_alert_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_alert_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_alert_lbl.add_theme_font_size_override("font_size", 14)
	al_h.add_child(_alert_lbl)

	var dismiss_btn := Button.new()
	dismiss_btn.text = "Ack"
	dismiss_btn.focus_mode = Control.FOCUS_NONE
	dismiss_btn.pressed.connect(func():
		sim.dismiss_alert()
		_alert_panel.visible = false
	)
	al_h.add_child(dismiss_btn)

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
	_modal_bg.offset_left = -460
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
	m_root.add_child(scroll)

	_modal_body = VBoxContainer.new()
	_modal_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_modal_body.add_theme_constant_override("separation", 8)
	scroll.add_child(_modal_body)


func _format_speed_badge() -> String:
	if sim.paused:
		return "PAUSED"
	if sim.mars_clock_linked:
		var r := sim.world_time_scale_min_per_sec
		if absf(r - roundf(r)) < 0.05:
			return "MarsClock · %dm/s" % int(round(r))
		return "MarsClock · %.1fm/s" % r
	return "%dx" % int(sim.time_scale)


func refresh_status() -> void:
	if sim == null:
		return
	var speed_txt := _format_speed_badge()
	_clock_lbl.text = "%s   [%s]" % [sim.format_clock(), speed_txt]
	_power_lbl.text = "Lab Power: %.1f W  ·  Total: %.2f kWh  ·  Yield: %.0f g" % [
		sim.current_power_w, sim.total_energy_kwh, sim.total_harvest_fresh_g
	]
	_carboy_lbl.text = "Carried Carboy: %.1f / %.0f L" % [sim.carboy_water_l, sim.carboy_capacity_l]
	_carboy_bar.value = sim.carboy_water_l

	var active_p: Dictionary = sim.protocols[0]
	for p: Dictionary in sim.protocols:
		if not bool(p["complete"]):
			active_p = p
			break
	var lines: PackedStringArray = [String(active_p["title"])]
	for st: Dictionary in active_p["steps"]:
		var mark := "[✓]" if bool(st["done"]) else "[ ]"
		lines.append(" %s %s" % [mark, String(st["text"])])
	_proto_lbl.text = "\n".join(lines)

	if not sim.active_alert.is_empty():
		_alert_panel.visible = true
		_alert_lbl.text = "ALERT: " + String(sim.active_alert.get("message", ""))
	else:
		_alert_panel.visible = false


# ==============================================================================
# MODAL INSPECTOR BUILDERS (PERSISTENT BUTTONS + IN-PLACE LABEL UPDATES)
# ==============================================================================

func _clear_modal_body() -> void:
	_modal_refresh_fn = Callable()
	for c in _modal_body.get_children():
		_modal_body.remove_child(c)
		c.queue_free()


func _add_section(title: String) -> void:
	var l := Label.new()
	l.text = title
	l.add_theme_font_size_override("font_size", 14)
	l.add_theme_color_override("font_color", Color(0.58, 0.86, 0.96))
	_modal_body.add_child(l)


func _add_info(text: String, col: Color = Color(0.86, 0.90, 0.92)) -> Label:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", 13)
	l.add_theme_color_override("font_color", col)
	_modal_body.add_child(l)
	return l


func _add_btn_row(items: Array) -> Array[Button]:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	_modal_body.add_child(h)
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
		"rack":
			_build_rack_modal()
		"lab_control":
			_build_lab_control_modal()


func _build_water_tap_modal() -> void:
	_modal_title.text = "Basement Utility Water Outlet"
	_add_info("Reclaimed habitat water loop (23.0 °C · pH ~6.8 · EC 0.06 dS/m).\nDraw measured volumes into your graduated 10 L carboy and carry it back to the Player Lab.")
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
		["Empty Carboy to Drain", func(): sim.empty_carboy(); refresh_status(); update_fn.call()],
	])


func _build_reservoir_modal() -> void:
	if not sim.reservoirs.has(_modal_target_id):
		close_modal()
		return
	var r: Dictionary = sim.reservoirs[_modal_target_id]
	_modal_title.text = String(r["label"])

	# 1. Water volume & manual pour
	_add_section("1 · Water Fill (Manual from Utility Carboy)")
	var water_lbl := _add_info("", Color(0.58, 0.88, 1.0))
	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	_add_btn_row([
		["Pour +2 L", func(): sim.pour_carboy_into_reservoir(_modal_target_id, 2.0); do_refresh.call()],
		["Pour +5 L", func(): sim.pour_carboy_into_reservoir(_modal_target_id, 5.0); do_refresh.call()],
		["Pour All Carboy", func(): sim.pour_carboy_into_reservoir(_modal_target_id, sim.carboy_water_l); do_refresh.call()],
	])
	_add_btn_row([
		["Dump / Flush Tank", func(): sim.dump_reservoir(_modal_target_id); do_refresh.call()],
	])

	# 2. 3-Jug Manual Dosing
	_modal_body.add_child(HSeparator.new())
	_add_section("2 · 3-Jug Manual Nutrient Dosing (100× ½-Hoagland)")
	_add_info("Target modified ½-Hoagland: 10 mL/L Part A + 10 mL/L Part B (~1.2 dS/m), then titrate pH to 5.6–6.0 with 0.4M HNO₃.")
	var jug_lbls: Dictionary = {}
	for jkey in ["part_a", "part_b", "ph_down"]:
		jug_lbls[jkey] = _add_info("", Color(0.92, 0.88, 0.72))
		var jk: String = jkey
		if jk == "ph_down":
			_add_btn_row([
				["+1 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 1.0); do_refresh.call()],
				["+3 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 3.0); do_refresh.call()],
				["+10 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 10.0); do_refresh.call()],
			])
		else:
			_add_btn_row([
				["+10 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 10.0); do_refresh.call()],
				["+50 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 50.0); do_refresh.call()],
				["+100 mL", func(): sim.dose_reservoir_from_jug(_modal_target_id, jk, 100.0); do_refresh.call()],
			])

	# 3. Handheld Meter Reading
	_modal_body.add_child(HSeparator.new())
	_add_section("3 · Handheld pH / EC / Ion Meter")
	var sample_cb := func():
		var s := sim.record_handheld_reading(_modal_target_id)
		var ions: Dictionary = s["ions_mm"]
		_last_sample_text = "EC: %.2f dS/m  ·  pH: %.2f  ·  Temp: %.1f °C  ·  DO: %.1f mg/L\nIons (mM): N %.2f · P %.2f · K %.2f · Ca %.2f · Mg %.2f · S %.2f · Fe %.3f" % [
			float(s["ec_ds_m"]), float(s["ph"]), float(s["temp_c"]), float(s["do_mg_l"]),
			float(ions["N"]), float(ions["P"]), float(ions["K"]), float(ions["Ca"]), float(ions["Mg"]), float(ions["S"]), float(ions["Fe"])
		]
		do_refresh.call()
	_add_btn_row([["Take Handheld Probe Sample", sample_cb]])
	var meter_lbl := _add_info("", Color(0.76, 0.82, 0.86))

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

	# 5. Optional 3-Head Peristaltic Dosing Bank
	_modal_body.add_child(HSeparator.new())
	_add_section("5 · 3-Head Peristaltic Auto-Dosing Bank (A / B / HNO₃)")
	var peri_installed := bool(r["peristaltic_installed"])
	var peri_lbl: Label = null
	var peri_toggle_btn: Button = null
	if not peri_installed:
		_add_info("Not mounted. Bolt on a 3-head peristaltic pump bank to automatically hold target EC & pH directly from the bench jugs.")
		var mount_peri_cb := func():
			sim.install_peristaltic(_modal_target_id, true)
			_rebuild_modal_contents()
		_add_btn_row([["Mount 3-Head Peristaltic Bank (+3.5W standby)", mount_peri_cb]])
	else:
		peri_lbl = _add_info("", Color(0.68, 0.92, 0.78))
		var peri_toggle_cb := func():
			sim.configure_peristaltic(_modal_target_id, not bool(r["peristaltic_enabled"]), float(r["peristaltic_target_ec"]), float(r["peristaltic_target_ph"]))
			do_refresh.call()
		var peri_btns := _add_btn_row([
			["Enable Auto-Dose", peri_toggle_cb],
			["Replace Silicone Tubes", func(): sim.replace_peristaltic_tubes(_modal_target_id); do_refresh.call()],
			["Unmount", func(): sim.install_peristaltic(_modal_target_id, false); _rebuild_modal_contents()],
		])
		peri_toggle_btn = peri_btns[0]
		var ec_cb := func(v: float):
			sim.configure_peristaltic(_modal_target_id, bool(r["peristaltic_enabled"]), v, float(r["peristaltic_target_ph"]))
			do_refresh.call()
		var ph_cb := func(v: float):
			sim.configure_peristaltic(_modal_target_id, bool(r["peristaltic_enabled"]), float(r["peristaltic_target_ec"]), v)
			do_refresh.call()
		_add_slider("Target EC (dS/m)", 0.5, 2.2, 0.05, float(r["peristaltic_target_ec"]), ec_cb)
		_add_slider("Target pH", 5.0, 6.8, 0.05, float(r["peristaltic_target_ph"]), ph_cb)

	var update_fn := func():
		if not sim.reservoirs.has(_modal_target_id):
			close_modal()
			return
		var cur: Dictionary = sim.reservoirs[_modal_target_id]
		if bool(cur["peristaltic_installed"]) != peri_installed:
			_rebuild_modal_contents()
			return
		water_lbl.text = "Tank Volume: %.2f / %.0f L   |   Carried Carboy: %.2f L" % [
			float(cur["water_l"]), float(cur["capacity_l"]), sim.carboy_water_l
		]
		for jk: String in jug_lbls:
			var j: Dictionary = sim.jugs[jk]
			(jug_lbls[jk] as Label).text = "%s — %.0f mL left" % [j["name"], float(j["remaining_ml"])]
		if _last_sample_text != "":
			meter_lbl.text = _last_sample_text
			meter_lbl.add_theme_color_override("font_color", Color(0.55, 0.96, 0.72))
		else:
			meter_lbl.text = "Live inline check: EC %.2f dS/m  ·  pH %.2f  ·  DO %.1f mg/L  (click Take Sample to log for Protocol U-102)" % [
				float(cur["ec_ds_m"]), float(cur["ph"]), float(cur["do_mg_l"])
			]
			meter_lbl.add_theme_color_override("font_color", Color(0.76, 0.82, 0.86))
		var faulted := bool(cur["pump_fault"])
		var p_state := "FAULTED (Dry-Run Seized)" if faulted else ("RUNNING" if bool(cur["pump_on"]) else "OFF")
		pump_lbl.text = "Status: %s   |   Runtime: %.0f h" % [p_state, float(cur["pump_wear_h"])]
		pump_lbl.add_theme_color_override("font_color", Color(0.95, 0.42, 0.35) if faulted else Color(0.55, 0.96, 0.65))
		pump_btn.text = "Repair / Swap Impeller" if faulted else ("Turn Pump OFF" if bool(cur["pump_on"]) else "Turn Pump ON")
		fault_btn.visible = not faulted
		if peri_installed and peri_lbl != null:
			peri_lbl.text = "Installed · Tubing Wear: %.1f%% · Target EC %.2f dS/m · Target pH %.2f" % [
				float(cur["peristaltic_tube_wear"]), float(cur["peristaltic_target_ec"]), float(cur["peristaltic_target_ph"])
			]
			if peri_toggle_btn != null:
				peri_toggle_btn.text = "Disable Auto-Dose" if bool(cur["peristaltic_enabled"]) else "Enable Auto-Dose"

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

	# Quick batch actions for the whole 6-site channel
	var harvest_all_cb := func():
		for i in range(int(ch["site_count"])):
			var spid := String(ch["site_plants"][i])
			if spid != "" and sim.plants.has(spid) and String(sim.plants[spid]["stage"]) in ["harvestable", "bolting"]:
				sim.harvest_site(_modal_target_id, i)
		do_refresh.call()
	_add_btn_row([
		["Seed All Empty Sites", func(): sim.seed_all_empty(_modal_target_id); do_refresh.call()],
		["Harvest All Mature", harvest_all_cb],
	])

	# Selected site detailed physiology readout
	_modal_body.add_child(HSeparator.new())
	var site_hdr := Label.new()
	site_hdr.add_theme_font_size_override("font_size", 14)
	site_hdr.add_theme_color_override("font_color", Color(0.58, 0.86, 0.96))
	_modal_body.add_child(site_hdr)
	var ppfd_lbl := _add_info("", Color(1.0, 0.88, 0.56))
	var plant_lbl := _add_info("", Color(0.68, 0.96, 0.72))
	var stress_lbl := _add_info("", Color(0.92, 0.82, 0.58))
	var site_action_cb := func():
		var idx := clampi(_modal_aux_idx, 0, int(ch["site_count"]) - 1)
		var pid := String(ch["site_plants"][idx])
		if pid == "" or not sim.plants.has(pid):
			sim.seed_site(_modal_target_id, idx)
		else:
			sim.harvest_site(_modal_target_id, idx)
		do_refresh.call()
	var site_action_btn := _add_btn_row([["Plant Lettuce Plug Here", site_action_cb]])[0]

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
		loop_lbl.text = "Plumbed Loop: %s   |   NFT Film Wetness: %d%%" % [res_lbl, int(round(float(cur_ch["root_wetness"]) * 100.0))]

		site_hdr.text = "Site #%d Microclimate & Physiology" % (idx + 1)
		var ppfd_now := sim.compute_site_ppfd(cur_ch, idx, true)
		var led := sim.get_light_for_channel(cur_ch)
		var dli := ppfd_now * float(led.get("photoperiod_h", 16.0)) * 3600.0 * 1e-6 if not led.is_empty() else 0.0
		ppfd_lbl.text = "Canopy PPFD (lights on): %.0f µmol/m²/s   ·   DLI: %.1f mol/m²/d" % [ppfd_now, dli]
		inspect_res_btn.visible = has_res
		if has_res:
			inspect_res_btn.text = "Inspect %s" % res_lbl
		inspect_led_btn.visible = not led.is_empty()
		if not led.is_empty():
			inspect_led_btn.text = "Adjust %s" % String(led["label"])

		var pid := String(cur_ch["site_plants"][idx])
		if pid == "" or not sim.plants.has(pid):
			plant_lbl.text = "Empty net cup — ready for a Waldmann's Green butterhead lettuce plug."
			plant_lbl.add_theme_color_override("font_color", Color(0.86, 0.90, 0.92))
			stress_lbl.visible = false
			site_action_btn.text = "Plant Lettuce Plug Here"
		else:
			var p: Dictionary = sim.plants[pid]
			var fresh_g := (float(p["dry_kg"]) + float(p["tissue_water_kg"])) * 1000.0
			var dry_g := float(p["dry_kg"]) * 1000.0
			plant_lbl.text = "Cultivar: %s\nStage: %s   ·   Age: %.1f days\nFresh Mass: %.1f g   ·   Dry Mass: %.2f g\nDiagnosis: %s" % [
				p["cultivar"], String(p["stage"]).to_upper(), float(p["age_h"]) / 24.0, fresh_g, dry_g, p["limiting_factor"]
			]
			plant_lbl.add_theme_color_override("font_color", Color(0.68, 0.96, 0.72) if bool(p["alive"]) else Color(0.95, 0.42, 0.35))
			stress_lbl.visible = true
			stress_lbl.text = "Stress markers — Chlorosis: %d%% · Tipburn: %d%% · Wilt: %d%% · Necrosis: %d%%" % [
				int(round(float(p["chlorosis"]) * 100.0)),
				int(round(float(p["tipburn"]) * 100.0)),
				int(round(float(p["wilt"]) * 100.0)),
				int(round(float(p["damage"]) * 100.0)),
			]
			site_action_btn.text = "Harvest / Clear Site"

		for i in range(site_btns.size()):
			var spid := String(cur_ch["site_plants"][i])
			var sel := "▸" if i == idx else ""
			if spid != "" and sim.plants.has(spid):
				var fg := (float(sim.plants[spid]["dry_kg"]) + float(sim.plants[spid]["tissue_water_kg"])) * 1000.0
				site_btns[i].text = "%s#%d\n%.0fg" % [sel, i + 1, fg]
			else:
				site_btns[i].text = "%s#%d\nEmpty" % [sel, i + 1]

		for rid: String in res_btns:
			if not sim.reservoirs.has(rid):
				continue
			var rr: Dictionary = sim.reservoirs[rid]
			var prefix := "● " if rid == res_id else "○ "
			(res_btns[rid] as Button).text = "%s%s (%.1f L · EC %.2f · pH %.2f)" % [
				prefix, rr["label"], float(rr["water_l"]), float(rr["ec_ds_m"]), float(rr["ph"])
			]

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
	_add_info("Lettuce target: 250–350 µmol/m²/s (DLI 14–18). Lowering height raises peak PPFD but increases edge falloff and tipburn risk >430 µmol/m²/s.")

	var refresh_holder: Array[Callable] = [Callable()]
	var do_refresh := func():
		refresh_status()
		if refresh_holder[0].is_valid():
			refresh_holder[0].call()

	var power_cb := func():
		sim.set_light_params(_modal_target_id, not bool(l["enabled"]), float(l["height_above_tray_m"]), float(l["dimmer_pct"]), float(l["photoperiod_h"]))
		do_refresh.call()
	var power_btn: Button = _add_btn_row([["Power: ON", power_cb]])[0]

	var update_stats := func():
		if not sim.lights.has(_modal_target_id):
			close_modal()
			return
		var cur: Dictionary = sim.lights[_modal_target_id]
		var cp := sim.compute_channel_center_ppfd(cur)
		var dli_v := cp * float(cur["photoperiod_h"]) * 3600.0 * 1e-6
		var dw := float(cur["rated_watts"]) * (float(cur["dimmer_pct"]) / 100.0) if bool(cur["enabled"]) else 0.0
		var kwh_d := (dw * float(cur["photoperiod_h"])) / 1000.0
		stats_lbl.text = "Rated %.0f W (%.2f µmol/J) · Operating: %.0f h\nActive Draw: %.1f W  ·  Daily Energy: %.2f kWh/day\nCenter Canopy PPFD: %.0f µmol/m²/s  ·  DLI: %.1f mol/m²/d" % [
			float(cur["rated_watts"]), float(cur["efficacy_umol_per_j"]), float(cur["operating_h"]),
			dw, kwh_d, cp, dli_v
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
	_add_slider("Lamp Height Above Tray (m)", 0.18, 0.65, 0.02, float(l["height_above_tray_m"]), h_cb)
	_add_slider("Dimmer Output (%)", 0.0, 100.0, 5.0, float(l["dimmer_pct"]), dim_cb)
	_add_slider("Photoperiod (hours/day)", 0.0, 24.0, 1.0, float(l["photoperiod_h"]), photo_cb)

	_modal_refresh_fn = update_stats
	update_stats.call()


func _build_prep_bench_modal() -> void:
	_modal_title.text = "Agronomist Prep Bench & Sponsor Protocols"
	_add_section("3-Jug Stock Inventory")
	var jug_lbls: Dictionary = {}
	for jkey in ["part_a", "part_b", "ph_down"]:
		jug_lbls[jkey] = _add_info("")

	_modal_body.add_child(HSeparator.new())
	_add_section("Earth University Sponsor Protocols")
	var proto_blocks: Array = []
	for p: Dictionary in sim.protocols:
		var title_l := _add_info("", Color(0.75, 0.92, 1.0))
		var step_ls: Array[Label] = []
		for _st in p["steps"]:
			step_ls.append(_add_info(""))
		proto_blocks.append({"title": title_l, "steps": step_ls})

	var update_fn := func():
		for jk: String in jug_lbls:
			var j: Dictionary = sim.jugs[jk]
			(jug_lbls[jk] as Label).text = "• %s: %.0f / %.0f mL remaining (%.0f mL dosed)" % [
				j["name"], float(j["remaining_ml"]), float(j["capacity_ml"]), float(j["dosed_ml"])
			]
		for pi in range(sim.protocols.size()):
			var p: Dictionary = sim.protocols[pi]
			var blk: Dictionary = proto_blocks[pi]
			var badge := " [COMPLETE]" if bool(p["complete"]) else ""
			var tl: Label = blk["title"]
			tl.text = String(p["title"]) + badge
			tl.add_theme_color_override("font_color", Color(0.52, 0.96, 0.68) if bool(p["complete"]) else Color(0.75, 0.92, 1.0))
			var sls: Array = blk["steps"]
			for si in range(p["steps"].size()):
				var st: Dictionary = p["steps"][si]
				var sl: Label = sls[si]
				sl.text = ("  [✓] " if bool(st["done"]) else "  [ ] ") + String(st["text"])
				sl.add_theme_color_override("font_color", Color(0.68, 0.88, 0.72) if bool(st["done"]) else Color(0.82, 0.84, 0.86))

	_modal_refresh_fn = update_fn
	update_fn.call()


func _build_rack_modal() -> void:
	if not sim.racks.has(_modal_target_id):
		close_modal()
		return
	var rk: Dictionary = sim.racks[_modal_target_id]
	_modal_title.text = String(rk["label"])
	_add_info("Modular extruded aluminum frame (%d tier%s · %.2f m × %.2f m).\nAdd or inspect channels, LED bars, and sumps right on this frame:" % [
		int(rk["tiers"]), ("s" if int(rk["tiers"]) > 1 else ""), float(rk["width_m"]), float(rk["depth_m"])
	])

	var default_res := ""
	var rack_reservoirs: Array[String] = []
	for rid: String in sim.reservoirs:
		if sim.reservoirs[rid]["rack_id"] == _modal_target_id:
			rack_reservoirs.append(rid)
			if default_res == "":
				default_res = rid
	if default_res == "" and not sim.reservoirs.is_empty():
		default_res = sim.reservoirs.keys()[0]

	for ti in range(int(rk["tiers"])):
		_modal_body.add_child(HSeparator.new())
		_add_section("Tier %d (Height %.2f m)" % [ti + 1, float(rk["tier_heights"][ti])])
		var ch_id := ""
		for cid: String in sim.channels:
			if sim.channels[cid]["rack_id"] == _modal_target_id and int(sim.channels[cid]["tier_idx"]) == ti:
				ch_id = cid
				break
		var led_id := ""
		for lid: String in sim.lights:
			if sim.lights[lid]["rack_id"] == _modal_target_id and int(sim.lights[lid]["tier_idx"]) == ti:
				led_id = lid
				break
		var tier_i := ti
		if ch_id == "":
			var add_ch_cb := func():
				sim.add_channel(_modal_target_id, tier_i, default_res, 6)
				rebuild_visuals_requested.emit()
				_rebuild_modal_contents()
			_add_btn_row([["+ Mount 6-Site NFT Channel", add_ch_cb]])
		else:
			var target_cid := ch_id
			var inspect_ch_cb := func(): navigate_to_station("site", target_cid, 0)
			_add_btn_row([["Inspect %s" % sim.channels[target_cid]["label"], inspect_ch_cb]])
		if led_id == "":
			var add_led_cb := func():
				sim.add_light(_modal_target_id, tier_i, 140.0)
				rebuild_visuals_requested.emit()
				_rebuild_modal_contents()
			_add_btn_row([["+ Hang Adjustable LED Bar (140W)", add_led_cb]])
		else:
			var target_lid := led_id
			var adjust_led_cb := func(): navigate_to_station("light", target_lid)
			_add_btn_row([["Adjust %s" % sim.lights[target_lid]["label"], adjust_led_cb]])

	var res_btns: Dictionary = {}
	if not rack_reservoirs.is_empty():
		_modal_body.add_child(HSeparator.new())
		_add_section("Frame Reservoirs / Sumps")
		for rid: String in rack_reservoirs:
			var target_rid := rid
			var inspect_res_cb := func(): navigate_to_station("reservoir", target_rid)
			res_btns[target_rid] = _add_btn_row([["", inspect_res_cb]])[0]

	var update_fn := func():
		if not sim.racks.has(_modal_target_id):
			close_modal()
			return
		for rid: String in res_btns:
			if sim.reservoirs.has(rid):
				var rr: Dictionary = sim.reservoirs[rid]
				(res_btns[rid] as Button).text = "Inspect %s (%.1f L · EC %.2f · pH %.2f)" % [
					rr["label"], float(rr["water_l"]), float(rr["ec_ds_m"]), float(rr["ph"])
				]
	_modal_refresh_fn = update_fn
	update_fn.call()


func _do_bunk_skip(hours: float) -> void:
	if _bunk_skip_cb.is_valid():
		_bunk_skip_cb.call(hours)
	else:
		sim.bunk_skip(hours)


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
			["Live (5m/s)", func(): _do_set_clock_rate_min_per_sec(5.0); do_refresh.call()],
			["Fast (30m/s)", func(): _do_set_clock_rate_min_per_sec(30.0); do_refresh.call()],
			["Turbo (120m/s)", func(): _do_set_clock_rate_min_per_sec(120.0); do_refresh.call()],
		])
	else:
		_add_btn_row([
			["Pause", func(): _do_set_clock_paused(true); do_refresh.call()],
			["1x", func(): sim.paused = false; sim.time_scale = 1.0; do_refresh.call()],
			["60x", func(): sim.paused = false; sim.time_scale = 60.0; do_refresh.call()],
			["600x", func(): sim.paused = false; sim.time_scale = 600.0; do_refresh.call()],
			["3600x", func(): sim.paused = false; sim.time_scale = 3600.0; do_refresh.call()],
		])

	_add_section("Bunk Skip (Syncs MarsClock · Auto-Interrupts on Alerts)")
	_add_btn_row([
		["+6 Hours", func(): _do_bunk_skip(6.0); do_refresh.call()],
		["+24 Hours", func(): _do_bunk_skip(24.0); do_refresh.call()],
		["+3 Days", func(): _do_bunk_skip(72.0); do_refresh.call()],
		["+7 Days", func(): _do_bunk_skip(168.0); do_refresh.call()],
	])

	_modal_body.add_child(HSeparator.new())
	_add_section("Modular Construction")
	var build_cb := func():
		close_modal()
		build_mode_requested.emit(true)
	_add_btn_row([["Enter Free-Form Build Mode [B]", build_cb]])

	_modal_body.add_child(HSeparator.new())
	_add_section("Power, Water & Biomass Ledger")
	var ledger_lbl := _add_info("")

	_modal_body.add_child(HSeparator.new())
	_add_section("Quick Jump to Active Reservoirs")
	var res_btns: Dictionary = {}
	for rid: String in sim.reservoirs:
		var target_rid := rid
		var jump_cb := func(): navigate_to_station("reservoir", target_rid)
		res_btns[rid] = _add_btn_row([["", jump_cb]])[0]

	var update_fn := func():
		clock_info.text = "%s  |  Status: %s" % [sim.format_clock(), _format_speed_badge()]
		ledger_lbl.text = "Instant Power Draw: %.1f W\nCumulative Energy: %.2f kWh\nUtility Water Drawn: %.2f L\nCrop Transpiration: %.2f L\nDumped / Flushed: %.2f L\nHarvested Lettuce: %.1f g fresh (%.2f g dry · %d heads)" % [
			sim.current_power_w, sim.total_energy_kwh,
			sim.total_water_drawn_l, sim.total_transpired_l, sim.total_water_dumped_l,
			sim.total_harvest_fresh_g, sim.total_harvest_dry_g, sim.total_harvest_count,
		]
		for rid: String in res_btns:
			if sim.reservoirs.has(rid):
				var rr: Dictionary = sim.reservoirs[rid]
				(res_btns[rid] as Button).text = "%s · %.1f L · EC %.2f · pH %.2f" % [
					rr["label"], float(rr["water_l"]), float(rr["ec_ds_m"]), float(rr["ph"])
				]

	refresh_holder[0] = update_fn
	_modal_refresh_fn = update_fn
	update_fn.call()


func _add_slider(label_text: String, min_v: float, max_v: float, step_v: float, cur_v: float, on_change: Callable) -> void:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	_modal_body.add_child(box)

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
