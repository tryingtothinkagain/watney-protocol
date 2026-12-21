class_name NpcRoutineDebugPanel
extends CanvasLayer
## [F9] NPC Routine Debug Director Panel.
##
## Hidden at startup (visible = false, 0.00 ms when closed).
## Lets the Director select any of the 11 Arcadia Planitia crewmembers (with Hab 2
## realistic crew Keiko, Tessa, and Kwame pinned at top) and command real multi-step
## routines — NPCs physically walk from their current location through doors & stairs
## to perform every step, NEVER teleporting or playing actions in place.

const CREW_ORDER: Array[String] = [
	"keiko", "tessa", "kwame",
	"nadya", "cal", "mateo", "samira",
	"elena", "lukas", "mei", "ollie",
]

var _routines: Node = null
var _selected_crew: String = "keiko"
var _panel: PanelContainer = null
var _crew_dropdown: OptionButton = null
var _quick_btns: Dictionary = {} # cid -> Button
var _status_label: RichTextLabel = null
var _feedback_label: Label = null
var _refresh_accum: float = 0.0
var _prior_captured: bool = true


func setup(routines_node: Node) -> void:
	_routines = routines_node
	name = "NpcRoutineDebugPanel"
	layer = 45
	visible = false
	_build_ui()
	set_process(false)


func _ready() -> void:
	if _panel == null:
		layer = 45
		visible = false
		_build_ui()
	set_process(visible)


func toggle_panel() -> void:
	set_panel_open(not visible)


func set_panel_open(open: bool) -> void:
	if visible == open:
		return
	visible = open
	set_process(open)
	var walk_player := _find_walk_player()
	if open:
		_prior_captured = (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED)
		if walk_player != null:
			walk_player.set("_captured", false)
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_refresh_status()
	else:
		var other_modal := false
		if walk_player != null and walk_player.has_method("_is_modal_open"):
			other_modal = bool(walk_player.call("_is_modal_open"))
		if not other_modal and _prior_captured:
			if walk_player != null:
				walk_player.set("_captured", true)
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func select_crew(cid: String) -> void:
	if cid.is_empty():
		return
	_selected_crew = cid
	if _crew_dropdown != null:
		for i in range(_crew_dropdown.item_count):
			if str(_crew_dropdown.get_item_metadata(i)) == cid:
				_crew_dropdown.select(i)
				break
	for k in _quick_btns.keys():
		var btn: Button = _quick_btns[k] as Button
		if btn != null:
			btn.button_pressed = (str(k) == cid)
	_refresh_status()


func _input(event: InputEvent) -> void:
	if event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo:
			if ke.keycode == KEY_F9:
				toggle_panel()
				get_viewport().set_input_as_handled()
			elif visible and ke.keycode == KEY_ESCAPE:
				set_panel_open(false)
				get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if not visible:
		set_process(false)
		return
	_refresh_accum += delta
	if _refresh_accum >= 0.25:
		_refresh_accum = 0.0
		_refresh_status()


func _build_ui() -> void:
	var root_ctrl := Control.new()
	root_ctrl.name = "DebugDirectorRoot"
	root_ctrl.set_anchors_preset(Control.PRESET_FULL_RECT)
	root_ctrl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root_ctrl)

	_panel = PanelContainer.new()
	_panel.name = "DebugDirectorPanel"
	_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	_panel.anchor_left = 1.0
	_panel.anchor_right = 1.0
	_panel.anchor_top = 0.0
	_panel.anchor_bottom = 0.0
	_panel.offset_left = -450.0
	_panel.offset_right = -18.0
	_panel.offset_top = 18.0
	_panel.offset_bottom = 690.0

	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.08, 0.11, 0.92)
	sb.border_color = Color(0.28, 0.56, 0.66, 0.90)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 12
	sb.content_margin_bottom = 12
	_panel.add_theme_stylebox_override("panel", sb)
	root_ctrl.add_child(_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 8)
	_panel.add_child(vbox)

	# Title Row
	var h_title := HBoxContainer.new()
	vbox.add_child(h_title)
	var title := Label.new()
	title.text = "NPC ROUTINE DEBUG DIRECTOR [F9]"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 15)
	title.add_theme_color_override("font_color", Color(0.72, 0.93, 1.0))
	h_title.add_child(title)

	var btn_close := Button.new()
	btn_close.text = "Close"
	btn_close.pressed.connect(func() -> void: set_panel_open(false))
	h_title.add_child(btn_close)

	# Hab 2 Quick-Pick Buttons (Keiko, Tessa, Kwame)
	var h_quick := HBoxContainer.new()
	h_quick.add_theme_constant_override("separation", 6)
	vbox.add_child(h_quick)
	for pair in [["keiko", "Dr. Keiko (H2)"], ["tessa", "Dr. Tessa (H2)"], ["kwame", "Dr. Kwame (H2)"]]:
		var b := Button.new()
		b.text = pair[1]
		b.toggle_mode = true
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var cid_cap: String = pair[0]
		b.pressed.connect(func() -> void: select_crew(cid_cap))
		h_quick.add_child(b)
		_quick_btns[cid_cap] = b

	# Full 11-Crew Selector + Camera Jump
	var h_sel := HBoxContainer.new()
	h_sel.add_theme_constant_override("separation", 6)
	vbox.add_child(h_sel)

	_crew_dropdown = OptionButton.new()
	_crew_dropdown.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for cid in CREW_ORDER:
		var idx := _crew_dropdown.item_count
		_crew_dropdown.add_item(_pretty_crew_label(cid))
		_crew_dropdown.set_item_metadata(idx, cid)
	_crew_dropdown.item_selected.connect(func(idx: int) -> void:
		select_crew(str(_crew_dropdown.get_item_metadata(idx)))
	)
	h_sel.add_child(_crew_dropdown)

	var btn_cam := Button.new()
	btn_cam.text = "Jump Cam Near"
	btn_cam.tooltip_text = "Move player camera nearby to observe selected NPC"
	btn_cam.pressed.connect(_on_jump_camera_near)
	h_sel.add_child(btn_cam)

	# Live Telemetry Card
	var stat_panel := PanelContainer.new()
	var stat_sb := StyleBoxFlat.new()
	stat_sb.bg_color = Color(0.04, 0.055, 0.075, 0.95)
	stat_sb.border_color = Color(0.20, 0.30, 0.36, 0.8)
	stat_sb.set_border_width_all(1)
	stat_sb.set_corner_radius_all(5)
	stat_sb.content_margin_left = 10
	stat_sb.content_margin_right = 10
	stat_sb.content_margin_top = 8
	stat_sb.content_margin_bottom = 8
	stat_panel.add_theme_stylebox_override("panel", stat_sb)
	vbox.add_child(stat_panel)

	_status_label = RichTextLabel.new()
	_status_label.bbcode_enabled = true
	_status_label.fit_content = true
	_status_label.scroll_active = false
	_status_label.custom_minimum_size = Vector2(0, 96)
	_status_label.add_theme_font_size_override("normal_font_size", 13)
	stat_panel.add_child(_status_label)

	# Section Header
	var sec_lbl := Label.new()
	sec_lbl.text = "Command Full Physical Routine (Walks from Current Position):"
	sec_lbl.add_theme_font_size_override("font_size", 12)
	sec_lbl.add_theme_color_override("font_color", Color(0.75, 0.82, 0.88))
	vbox.add_child(sec_lbl)

	# 2-Column Command Grid
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	vbox.add_child(grid)

	var cmds := [
		["Bedtime (Change + Get In)", "bedtime"],
		["Wake & Make Bed", "wake_and_make_bed"],
		["Use Restroom (+Wash)", "use_restroom"],
		["Take Shower (Full)", "take_shower"],
		["Brush Teeth & Groom", "brush_and_groom"],
		["Cook, Eat & Dishes", "cook_and_eat"],
		["Sweep & Wipe Counters", "clean_and_sweep"],
		["Go to Lab / Work", "go_to_lab"],
	]
	for item in cmds:
		var cb := Button.new()
		cb.text = item[0]
		cb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cb.custom_minimum_size = Vector2(0, 32)
		var cmd_id: String = item[1]
		cb.pressed.connect(func() -> void: _send_command(cmd_id, ""))
		grid.add_child(cb)

	# Change Clothes Target Row
	var ch_lbl := Label.new()
	ch_lbl.text = "Walk to Wardrobe & Change Clothes Into:"
	ch_lbl.add_theme_font_size_override("font_size", 12)
	ch_lbl.add_theme_color_override("font_color", Color(0.75, 0.82, 0.88))
	vbox.add_child(ch_lbl)

	var h_out := HBoxContainer.new()
	h_out.add_theme_constant_override("separation", 5)
	vbox.add_child(h_out)
	for o_pair in [["work", "Work"], ["casual", "Casual"], ["gym", "Gym"], ["sleep", "Sleep"], ["shower", "Wrap"]]:
		var ob := Button.new()
		ob.text = o_pair[1]
		ob.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var oid: String = o_pair[0]
		ob.pressed.connect(func() -> void: _send_command("change_clothes", oid))
		h_out.add_child(ob)

	# Resume Live Schedule Button
	var btn_res := Button.new()
	btn_res.text = "Resume Live MarsClock Schedule"
	btn_res.custom_minimum_size = Vector2(0, 34)
	btn_res.pressed.connect(func() -> void: _send_command("resume_schedule", ""))
	vbox.add_child(btn_res)

	_feedback_label = Label.new()
	_feedback_label.text = "Select a crewmember and command any routine."
	_feedback_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_feedback_label.add_theme_font_size_override("font_size", 12)
	_feedback_label.add_theme_color_override("font_color", Color(0.62, 0.90, 0.72))
	vbox.add_child(_feedback_label)

	select_crew(_selected_crew)


func _send_command(cmd_id: String, arg: String) -> void:
	var r := _resolve_routines()
	if r == null:
		_feedback_label.text = "Hab1CrewRoutines not found."
		return
	var ok := false
	if r.has_method("command_crew_routine"):
		ok = bool(r.call("command_crew_routine", _selected_crew, cmd_id, arg))
	if ok:
		var suffix := (" (%s)" % arg) if not arg.is_empty() else ""
		_feedback_label.text = "Commanded %s -> %s%s" % [_selected_crew.capitalize(), cmd_id, suffix]
	else:
		_feedback_label.text = "Failed command '%s' for %s." % [cmd_id, _selected_crew]
	_refresh_status()


func _on_jump_camera_near() -> void:
	var r := _resolve_routines()
	var wp := _find_walk_player()
	if r == null or wp == null:
		return
	if not r.has_method("get_crew_node"):
		return
	var cn: Node3D = r.call("get_crew_node", _selected_crew) as Node3D
	if cn == null:
		return
	var p: Vector3 = cn.global_position
	# Pick a clean nearby aisle offset on the same deck (avoiding walls by stepping toward hab center X/Z!)
	var hab_cx := 0.0
	if p.x < -15.0:
		hab_cx = -30.0
	elif p.x > 15.0:
		hab_cx = 30.0
	var lx := p.x - hab_cx
	var dx := 1.75 if lx < 0.0 else -1.75
	if absf(lx) < 2.2:
		dx = 0.0
	var dz := 1.65 if p.z < 1.5 else -1.65
	var cam_spot := Vector3(
		clampf(p.x + dx, hab_cx - 9.2, hab_cx + 9.2),
		p.y + 0.15,
		clampf(p.z + dz, -4.5, 4.6)
	)
	wp.global_position = cam_spot
	# Aim WalkPlayer toward the NPC
	var to_npc := (p + Vector3(0.0, 1.35, 0.0)) - (cam_spot + Vector3(0.0, 1.65, 0.0))
	var flat_len := sqrt(to_npc.x * to_npc.x + to_npc.z * to_npc.z)
	if flat_len > 0.05:
		wp.rotation.y = atan2(-to_npc.x, -to_npc.z)
		var cam := wp.find_child("Camera3D", true, false) as Camera3D
		if cam != null:
			cam.rotation.x = clampf(atan2(to_npc.y, flat_len), -1.1, 1.1)
	if wp.has_method("_sync_camera_transform"):
		wp.call("_sync_camera_transform", false)
	var main_root := get_tree().current_scene
	if main_root != null and main_root.has_method("_update_hab_light_culling"):
		main_root.call("_update_hab_light_culling", true)
	_feedback_label.text = "Jumped near %s (%.1f, %.1f, %.1f)" % [_selected_crew.capitalize(), p.x, p.y, p.z]


func _refresh_status() -> void:
	if _status_label == null:
		return
	var r := _resolve_routines()
	if r == null or not r.has_method("get_crew_debug_snapshot"):
		_status_label.text = "[color=#aaaaaa]Waiting for Hab1CrewRoutines...[/color]"
		return
	var snap: Array = r.call("get_crew_debug_snapshot") as Array
	for item_v in snap:
		var d: Dictionary = item_v as Dictionary
		if str(d.get("crew_id", "")) == _selected_crew:
			var ov_cmd := str(d.get("override_cmd", ""))
			var ov_step := str(d.get("override_step", ""))
			var act_seq := str(d.get("active_action", ""))
			var mod_tags: Array[String] = []
			if bool(d.get("pants_lowered", false)):
				mod_tags.append("PANTS_DOWN")
			if bool(d.get("shower_active", false)):
				mod_tags.append("SHOWER_MODEST")
			var mod_str := (" [" + ", ".join(mod_tags) + "]") if not mod_tags.is_empty() else ""
			var pos_v: Vector3 = d.get("world_pos", Vector3.ZERO) as Vector3
			_status_label.text = (
				"[b]%s[/b] (%s)  |  Room: [color=#9bd8ff]%s[/color]\n"
				+ "Activity: %s  |  Outfit: [color=#ffe08a]%s[/color]%s\n"
				+ "ActionSeq: [color=#88f0b8]%s[/color]\n"
				+ "Override: [color=#ffbe76]%s[/color]  Pos: (%.1f, %.1f, %.1f)"
			) % [
				str(d.get("display_name", _selected_crew)),
				str(d.get("hab", "")),
				str(d.get("room", "")),
				str(d.get("activity", "")),
				str(d.get("outfit", "")),
				mod_str,
				act_seq if not act_seq.is_empty() else "(none)",
				("%s: %s" % [ov_cmd, ov_step]) if not ov_cmd.is_empty() else "Live MarsClock",
				pos_v.x, pos_v.y, pos_v.z
			]
			return


func _resolve_routines() -> Node:
	if _routines != null and is_instance_valid(_routines):
		return _routines
	if is_inside_tree():
		var nodes := get_tree().get_nodes_in_group("outpost_crew_routines")
		if not nodes.is_empty():
			_routines = nodes[0]
			return _routines
	return null


func _find_walk_player() -> Node3D:
	if not is_inside_tree():
		return null
	var root_n := get_tree().current_scene
	if root_n != null:
		var wp := root_n.get_node_or_null("WalkPlayer") as Node3D
		if wp != null:
			return wp
	return null


static func _pretty_crew_label(cid: String) -> String:
	match cid:
		"keiko": return "Dr. Keiko Takahashi (H2)"
		"tessa": return "Dr. Tessa Lindholm (H2)"
		"kwame": return "Dr. Kwame Mensah (H2)"
		"nadya": return "Nadya Koroleva (H1)"
		"cal": return "Callum MacLeod (H1)"
		"mateo": return "Mateo Delgado (H1)"
		"samira": return "Dr. Samira Al-Mansoor (H1)"
		"elena": return "Dr. Elena Reyes (H3)"
		"lukas": return "Dr. Lukas Weber (H3)"
		"mei": return "Lin Mei-Hua (H3)"
		"ollie": return "Owen Halvorsen (H3)"
		_: return cid.capitalize()
