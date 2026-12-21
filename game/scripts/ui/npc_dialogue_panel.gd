class_name NpcDialoguePanel
extends CanvasLayer
## Sleek aerospace modal dialogue & favor/R&D interaction panel for all 11 outpost crewmembers.
## Connects directly to HydroSim.economy (MartianEconomy) without mutating Hab1CrewRoutines.

signal modal_changed(is_open: bool)
signal action_executed(npc_id: String, action_id: String, result: Dictionary)
signal produce_request_fulfilled(req_id: String, npc_id: String, result: Dictionary)

var _sim: Object = null
var _is_open: bool = false
var _current_npc_id: String = ""
var _current_npc_node: Node3D = null
var _last_action_note: String = ""
var _last_action_ok: bool = true

var _backdrop: ColorRect = null
var _panel: PanelContainer = null
var _name_lbl: Label = null
var _meta_lbl: Label = null
var _gw_lbl: Label = null
var _gw_bar: ProgressBar = null
var _gw_fill_style: StyleBoxFlat = null
var _sprout_banner: PanelContainer = null
var _sprout_lbl: Label = null
var _greeting_lbl: Label = null
var _favors_lbl: Label = null
var _actions_box: VBoxContainer = null
var _toast_panel: PanelContainer = null
var _toast_lbl: Label = null


const FIRST_SPROUT_LINES := {
	"nadya": "Six hundred sols of grey regolith and steel — and you just grew the first green leaf on Mars. The whole outpost is smiling.",
	"cal": "NOC telemetry just logged a spike in morale across all three habs. That first sprout is worth every kilowatt of ROSA power.",
	"mateo": "You actually sprouted real food on Mars! Tell me the second it's harvestable — I'm already prepping the galley prep table.",
	"samira": "From a flight-surgeon standpoint, watching the crew crowd around your first Martian sprout just did more for cortisol than a month of vitamins.",
	"keiko": "Photosynthesis running inside our own closed-loop ECLSS! The CO₂ drawdown curve from your first sprout is already on my console.",
	"tessa": "I still can't stop grinning — real living cotyledons right down the hall from my mass spec. TIST Earth is going to lose its mind!",
	"kwame": "Green shoots on Arcadia Planitia! Now let's get you local Martian basalt wool so you can scale this across the whole bay.",
	"elena": "Aegis underwriting just upgraded our mission resilience outlook. One tiny Martian sprout and Earth investors are calling nonstop.",
	"lukas": "Even the solar-weather crew came down to see it. First living terrestrial plant on Mars — congratulations, agronomist!",
	"mei": "That sprout is proof we're not just camping on Mars anymore — we're settling in. Let's spin you local basalt plugs to match!",
	"ollie": "Best thing I've ever seen on a telemetry feed! Keep those probes humming — I'll make sure your controllers never miss a beat.",
}


const FAVOR_LABELS := {
	"fix_probe_cable": "Probe Cable Repaired",
	"flash_doser_v2": "Phase-Aware Doser v2.0",
	"free_baseline_assay": "Baseline ICP-OES Assay",
	"sign_perchlorate_clearance": "Perchlorate Clearance",
	"assay_basalt_batch1": "Basalt Batch #1 Assayed",
	"start_basalt_sourcing": "Basalt Cores Delivered",
	"fund_kiln_batch1": "Kiln Batch #1 Spun",
	"fund_kiln_batch2": "Martian Basalt Wool Certified",
	"repair_transit_bracket": "Transit Bracket Repaired",
	"unlock_vertical_brackets": "3-Tier Vertical Brackets",
	"get_rosa_tou_sheet": "Daytime ROSA TOU Sheet",
	"deliver_compost": "Bio-Recovery Compost",
	"unlock_compost_tea": "Compost Mineral-Tea Digester",
	"certify_basalt_leachate": "Basalt Acid-Rinse Certified",
	"samira_wellness_order": "Medbay Wellness Order",
	"elena_cortisol_grant": "Aegis Biophilia Grant",
	"mateo_taco_tomatoes": "Galley Tomato Order",
	"lukas_potato_reserve": "SPE Alerts & Potato Order",
}


func _ready() -> void:
	name = "NpcDialoguePanel"
	layer = 16
	_build_ui()


func setup(p_sim: Object) -> void:
	_sim = p_sim


func is_open() -> bool:
	return _is_open


func get_current_npc_id() -> String:
	return _current_npc_id


func _get_economy() -> Object:
	if _sim == null or not ("economy" in _sim):
		return null
	var econ: Variant = _sim.get("economy")
	return econ as Object if econ is Object else null


func open_npc(npc_id: String, npc_node: Node3D = null) -> bool:
	var econ := _get_economy()
	if econ == null or not econ.has_method("get_npc_interaction"):
		return false
	var clean_id := npc_id.strip_edges().to_lower()
	var info_v: Variant = econ.call("get_npc_interaction", clean_id)
	if not (info_v is Dictionary) or not bool((info_v as Dictionary).get("ok", false)):
		return false

	var was_open := _is_open
	_current_npc_id = clean_id
	_current_npc_node = npc_node
	_last_action_note = ""
	_last_action_ok = true
	_is_open = true
	if _backdrop != null:
		_backdrop.visible = true
	if _panel != null:
		_panel.visible = true
	_render_info(info_v as Dictionary)
	if not was_open:
		modal_changed.emit(true)
	return true


func close() -> void:
	if not _is_open:
		return
	_is_open = false
	_current_npc_id = ""
	_current_npc_node = null
	_last_action_note = ""
	if _backdrop != null:
		_backdrop.visible = false
	if _panel != null:
		_panel.visible = false
	modal_changed.emit(false)


func refresh() -> void:
	if not _is_open or _current_npc_id == "":
		return
	var econ := _get_economy()
	if econ == null or not econ.has_method("get_npc_interaction"):
		return
	var info_v: Variant = econ.call("get_npc_interaction", _current_npc_id)
	if info_v is Dictionary and bool((info_v as Dictionary).get("ok", false)):
		_render_info(info_v as Dictionary)


func _make_style(bg: Color, border: Color, border_w: int = 1, radius: int = 6, pad_x: int = 14, pad_y: int = 10) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = pad_x
	sb.content_margin_right = pad_x
	sb.content_margin_top = pad_y
	sb.content_margin_bottom = pad_y
	return sb


func _build_ui() -> void:
	_backdrop = ColorRect.new()
	_backdrop.name = "DialogueBackdrop"
	_backdrop.anchor_left = 0.0
	_backdrop.anchor_top = 0.0
	_backdrop.anchor_right = 1.0
	_backdrop.anchor_bottom = 1.0
	_backdrop.color = Color(0.02, 0.035, 0.055, 0.56)
	_backdrop.visible = false
	add_child(_backdrop)

	_panel = PanelContainer.new()
	_panel.name = "NpcDialogueCard"
	_panel.anchor_left = 0.5
	_panel.anchor_top = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_bottom = 0.5
	_panel.offset_left = -370
	_panel.offset_top = -300
	_panel.offset_right = 370
	_panel.offset_bottom = 300
	_panel.visible = false
	_panel.add_theme_stylebox_override("panel", _make_style(
		Color(0.052, 0.078, 0.112, 0.96),
		Color(0.38, 0.78, 0.90, 0.92),
		2, 10, 22, 18
	))
	add_child(_panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	_panel.add_child(root)

	# Header Row
	var hdr := HBoxContainer.new()
	hdr.add_theme_constant_override("separation", 10)
	root.add_child(hdr)

	var title_col := VBoxContainer.new()
	title_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_col.add_theme_constant_override("separation", 2)
	hdr.add_child(title_col)

	_name_lbl = Label.new()
	_name_lbl.name = "NpcNameLabel"
	_name_lbl.add_theme_font_size_override("font_size", 20)
	_name_lbl.add_theme_color_override("font_color", Color(0.95, 0.98, 1.0))
	title_col.add_child(_name_lbl)

	_meta_lbl = Label.new()
	_meta_lbl.name = "NpcMetaLabel"
	_meta_lbl.add_theme_font_size_override("font_size", 13)
	_meta_lbl.add_theme_color_override("font_color", Color(0.56, 0.84, 0.94))
	title_col.add_child(_meta_lbl)

	var close_btn := Button.new()
	close_btn.name = "CloseDialogueBtn"
	close_btn.text = "Close [Esc]"
	close_btn.focus_mode = Control.FOCUS_NONE
	close_btn.custom_minimum_size = Vector2(104, 34)
	close_btn.add_theme_stylebox_override("normal", _make_style(Color(0.12, 0.17, 0.23, 0.95), Color(0.42, 0.56, 0.68, 0.85), 1, 6, 12, 6))
	close_btn.add_theme_stylebox_override("hover", _make_style(Color(0.18, 0.25, 0.34, 0.98), Color(0.58, 0.84, 0.96, 0.96), 1, 6, 12, 6))
	close_btn.pressed.connect(close)
	hdr.add_child(close_btn)

	# Goodwill Bar Row
	var gw_row := HBoxContainer.new()
	gw_row.add_theme_constant_override("separation", 10)
	root.add_child(gw_row)

	_gw_lbl = Label.new()
	_gw_lbl.name = "NpcGoodwillLabel"
	_gw_lbl.custom_minimum_size = Vector2(150, 0)
	_gw_lbl.add_theme_font_size_override("font_size", 13)
	_gw_lbl.add_theme_color_override("font_color", Color(0.86, 0.92, 0.96))
	gw_row.add_child(_gw_lbl)

	_gw_bar = ProgressBar.new()
	_gw_bar.name = "NpcGoodwillBar"
	_gw_bar.min_value = 0.0
	_gw_bar.max_value = 100.0
	_gw_bar.show_percentage = false
	_gw_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_gw_bar.custom_minimum_size = Vector2(0, 14)
	_gw_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var bg_sb := StyleBoxFlat.new()
	bg_sb.bg_color = Color(0.10, 0.14, 0.20, 0.95)
	bg_sb.set_corner_radius_all(5)
	_gw_bar.add_theme_stylebox_override("background", bg_sb)
	_gw_fill_style = StyleBoxFlat.new()
	_gw_fill_style.bg_color = Color(0.32, 0.84, 0.62, 1.0)
	_gw_fill_style.set_corner_radius_all(5)
	_gw_bar.add_theme_stylebox_override("fill", _gw_fill_style)
	gw_row.add_child(_gw_bar)

	root.add_child(HSeparator.new())

	# Celebratory First Sprout Banner (shown when first terrestrial plant sprouted on Mars)
	_sprout_banner = PanelContainer.new()
	_sprout_banner.name = "NpcFirstSproutBanner"
	_sprout_banner.visible = false
	_sprout_banner.add_theme_stylebox_override("panel", _make_style(
		Color(0.08, 0.22, 0.14, 0.96),
		Color(0.42, 0.94, 0.62, 0.92),
		1, 7, 14, 10
	))
	root.add_child(_sprout_banner)

	_sprout_lbl = Label.new()
	_sprout_lbl.name = "NpcFirstSproutLabel"
	_sprout_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_sprout_lbl.add_theme_font_size_override("font_size", 13)
	_sprout_lbl.add_theme_color_override("font_color", Color(0.86, 1.0, 0.88))
	_sprout_banner.add_child(_sprout_lbl)

	# Context-Reactive Greeting Quote Card
	var quote_card := PanelContainer.new()
	quote_card.add_theme_stylebox_override("panel", _make_style(
		Color(0.075, 0.115, 0.158, 0.95),
		Color(0.30, 0.62, 0.76, 0.72),
		1, 8, 16, 14
	))
	root.add_child(quote_card)

	_greeting_lbl = Label.new()
	_greeting_lbl.name = "NpcGreetingLabel"
	_greeting_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_greeting_lbl.add_theme_font_size_override("font_size", 15)
	_greeting_lbl.add_theme_color_override("font_color", Color(0.95, 0.96, 0.92))
	quote_card.add_child(_greeting_lbl)

	# Completed Favors Strip
	_favors_lbl = Label.new()
	_favors_lbl.name = "NpcFavorsLabel"
	_favors_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_favors_lbl.add_theme_font_size_override("font_size", 12)
	_favors_lbl.add_theme_color_override("font_color", Color(0.48, 0.92, 0.68))
	_favors_lbl.visible = false
	root.add_child(_favors_lbl)

	# Toast Banner (result feedback on action click)
	_toast_panel = PanelContainer.new()
	_toast_panel.name = "NpcActionToast"
	_toast_panel.visible = false
	_toast_panel.add_theme_stylebox_override("panel", _make_style(
		Color(0.09, 0.24, 0.18, 0.95),
		Color(0.42, 0.92, 0.68, 0.90),
		1, 6, 12, 8
	))
	root.add_child(_toast_panel)

	_toast_lbl = Label.new()
	_toast_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_toast_lbl.add_theme_font_size_override("font_size", 13)
	_toast_lbl.add_theme_color_override("font_color", Color(0.92, 1.0, 0.95))
	_toast_panel.add_child(_toast_lbl)

	# Favors & R&D Actions Section
	var act_hdr := Label.new()
	act_hdr.text = "CREW COLLABORATION · FAVORS & R&D ACTIONS"
	act_hdr.add_theme_font_size_override("font_size", 12)
	act_hdr.add_theme_color_override("font_color", Color(0.60, 0.86, 0.96))
	root.add_child(act_hdr)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(scroll)

	_actions_box = VBoxContainer.new()
	_actions_box.name = "NpcActionsBox"
	_actions_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_actions_box.add_theme_constant_override("separation", 8)
	scroll.add_child(_actions_box)


func _render_info(info: Dictionary) -> void:
	var npc_id := String(info.get("npc_id", ""))
	var npc_name := String(info.get("name", npc_id.capitalize()))
	var hab := String(info.get("hab", ""))
	var bay := String(info.get("bay", ""))
	var role := String(info.get("role", ""))
	var gw := int(info.get("goodwill", 50))
	var greeting := String(info.get("greeting", ""))
	var favors: Array = info.get("favors_completed", [])
	var actions: Array = info.get("actions", [])

	_name_lbl.text = npc_name
	_meta_lbl.text = "%s  ·  %s  (%s)" % [role, bay, hab]
	_gw_lbl.text = "Crew Goodwill: %d / 100" % gw
	_gw_bar.value = float(gw)
	if gw >= 60:
		_gw_fill_style.bg_color = Color(0.30, 0.86, 0.58, 1.0)
	elif gw >= 40:
		_gw_fill_style.bg_color = Color(0.92, 0.72, 0.30, 1.0)
	else:
		_gw_fill_style.bg_color = Color(0.92, 0.42, 0.34, 1.0)

	_greeting_lbl.text = "\"%s\"" % greeting

	# Celebratory First Sprout on Mars banner whenever first_sprout_recorded is true
	var econ := _get_economy()
	var sprout_recorded := econ != null and bool(econ.get("first_sprout_recorded"))
	if _sprout_banner != null and _sprout_lbl != null:
		if sprout_recorded:
			var sp_sol := int(round(float(econ.get("first_sprout_sol"))))
			var sp_crop := String(econ.get("first_sprout_crop")).capitalize()
			var sp_line := String(FIRST_SPROUT_LINES.get(npc_id, "First terrestrial plant sprouted on Mars — the whole crew is celebrating!"))
			_sprout_lbl.text = "FIRST SPROUT ON MARS (SOL %d · %s): \"%s\"" % [maxi(1, sp_sol), sp_crop.to_upper() if sp_crop != "" else "CROP", sp_line]
			_sprout_banner.visible = true
		else:
			_sprout_banner.visible = false

	if favors.is_empty():
		_favors_lbl.visible = false
	else:
		var badges: PackedStringArray = []
		for f_v in favors:
			var fk := String(f_v)
			badges.append("✓ %s" % String(FAVOR_LABELS.get(fk, fk.replace("_", " ").capitalize())))
		_favors_lbl.text = "Completed Collaborations: " + "   ·   ".join(badges)
		_favors_lbl.visible = true

	if _last_action_note != "":
		_toast_panel.visible = true
		_toast_lbl.text = _last_action_note
		if _last_action_ok:
			_toast_panel.add_theme_stylebox_override("panel", _make_style(Color(0.09, 0.24, 0.18, 0.95), Color(0.42, 0.92, 0.68, 0.90), 1, 6, 12, 8))
			_toast_lbl.add_theme_color_override("font_color", Color(0.92, 1.0, 0.95))
		else:
			_toast_panel.add_theme_stylebox_override("panel", _make_style(Color(0.28, 0.10, 0.10, 0.95), Color(0.96, 0.48, 0.40, 0.90), 1, 6, 12, 8))
			_toast_lbl.add_theme_color_override("font_color", Color(1.0, 0.90, 0.88))
	else:
		_toast_panel.visible = false

	for c in _actions_box.get_children():
		_actions_box.remove_child(c)
		c.queue_free()

	# Named Crew Produce Request Card (Mateo, Tessa, Samira, Elena)
	var has_produce_req := false
	if econ != null and econ.has_method("get_crew_produce_requests"):
		var reqs_v: Variant = econ.call("get_crew_produce_requests")
		if reqs_v is Array:
			for req_v in (reqs_v as Array):
				if not (req_v is Dictionary):
					continue
				var req := req_v as Dictionary
				if String(req.get("npc_id", "")).strip_edges().to_lower() != npc_id:
					continue
				has_produce_req = true
				_add_produce_request_card(req, npc_id)

	if actions.is_empty() and not has_produce_req:
		var empty_lbl := Label.new()
		empty_lbl.text = "No open collaboration requests right now — check back as your outpost grows or after new Lab PC dispatches."
		empty_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		empty_lbl.add_theme_font_size_override("font_size", 13)
		empty_lbl.add_theme_color_override("font_color", Color(0.72, 0.80, 0.86))
		_actions_box.add_child(empty_lbl)
		return

	for act_v in actions:
		if not (act_v is Dictionary):
			continue
		var act := act_v as Dictionary
		var aid := String(act.get("id", ""))
		var albl := String(act.get("label", aid))
		var cost_usd := float(act.get("cost_usd", 0.0))
		var avail := bool(act.get("available", false))
		var reason := String(act.get("reason", ""))

		var row_box := VBoxContainer.new()
		row_box.add_theme_constant_override("separation", 3)
		_actions_box.add_child(row_box)

		var btn := Button.new()
		btn.name = "NpcAction_%s" % aid
		btn.text = albl if cost_usd <= 0.01 or albl.find("$") >= 0 else ("%s ($%.0f)" % [albl, cost_usd])
		btn.disabled = not avail
		btn.focus_mode = Control.FOCUS_NONE
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.custom_minimum_size = Vector2(0, 40)
		btn.add_theme_font_size_override("font_size", 14)
		if avail:
			btn.add_theme_stylebox_override("normal", _make_style(Color(0.10, 0.28, 0.24, 0.96), Color(0.42, 0.90, 0.72, 0.92), 1, 6, 14, 8))
			btn.add_theme_stylebox_override("hover", _make_style(Color(0.14, 0.38, 0.32, 0.98), Color(0.56, 0.98, 0.82, 1.0), 2, 6, 14, 8))
			btn.add_theme_color_override("font_color", Color(0.95, 1.0, 0.97))
		else:
			btn.add_theme_stylebox_override("disabled", _make_style(Color(0.10, 0.12, 0.16, 0.85), Color(0.28, 0.32, 0.38, 0.65), 1, 6, 14, 8))
			btn.add_theme_color_override("font_disabled_color", Color(0.58, 0.62, 0.68))

		var act_id_captured := aid
		var npc_id_captured := npc_id
		var on_press := func() -> void:
			_execute_action(npc_id_captured, act_id_captured)
		btn.pressed.connect(on_press)
		row_box.add_child(btn)

		if not avail and reason != "":
			var r_lbl := Label.new()
			r_lbl.text = "Locked: %s" % reason
			r_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			r_lbl.add_theme_font_size_override("font_size", 12)
			r_lbl.add_theme_color_override("font_color", Color(0.92, 0.72, 0.44))
			row_box.add_child(r_lbl)


func _add_produce_request_card(req: Dictionary, npc_id: String) -> void:
	var req_id := String(req.get("id", ""))
	var title := String(req.get("title", "Fresh Produce Request"))
	var desc := String(req.get("description", ""))
	var fulfilled := bool(req.get("fulfilled", false))
	var can_fulfill := bool(req.get("can_fulfill", false))
	var reward_usd := float(req.get("reward_usd", 0.0))
	var reward_kg := float(req.get("reward_mass_kg", 0.0))
	var gw_delta := int(req.get("goodwill_delta", 0))
	var req_kg: Dictionary = req.get("required_kg", {})
	var avail_kg: Dictionary = req.get("available_kg", {})

	var card := PanelContainer.new()
	card.name = "NpcProduceRequestCard_%s" % req_id
	card.add_theme_stylebox_override("panel", _make_style(
		Color(0.07, 0.18, 0.14, 0.96) if fulfilled else Color(0.075, 0.12, 0.165, 0.96),
		Color(0.42, 0.92, 0.64, 0.90) if fulfilled else Color(0.95, 0.74, 0.34, 0.88),
		1, 7, 12, 10
	))
	_actions_box.add_child(card)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 5)
	card.add_child(vb)

	var t_lbl := Label.new()
	t_lbl.text = "FRESH HARVEST REQUEST · %s" % title
	t_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	t_lbl.add_theme_font_size_override("font_size", 13)
	t_lbl.add_theme_color_override("font_color", Color(0.54, 0.98, 0.72) if fulfilled else Color(0.98, 0.86, 0.50))
	vb.add_child(t_lbl)

	if desc != "":
		var d_lbl := Label.new()
		d_lbl.text = desc
		d_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d_lbl.add_theme_font_size_override("font_size", 12)
		d_lbl.add_theme_color_override("font_color", Color(0.86, 0.92, 0.95))
		vb.add_child(d_lbl)

	var req_parts: PackedStringArray = []
	for ck_v in req_kg.keys():
		var ck := String(ck_v)
		var need := float(req_kg.get(ck, 0.0))
		var have := float(avail_kg.get(ck, 0.0))
		var mark := "✓" if (fulfilled or have + 0.0005 >= need) else "·"
		req_parts.append("%s: %.2f / %.2f kg %s" % [ck.capitalize(), have, need, mark])

	var detail_lbl := Label.new()
	detail_lbl.text = "Needed: %s\nReward: +$%.0f · +%.0f kg SHIP-06 Manifest · +%d Goodwill" % [
		"  |  ".join(req_parts), reward_usd, reward_kg, gw_delta
	]
	detail_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail_lbl.add_theme_font_size_override("font_size", 12)
	detail_lbl.add_theme_color_override("font_color", Color(0.76, 0.92, 0.98))
	vb.add_child(detail_lbl)

	if fulfilled:
		var done_lbl := Label.new()
		var f_sol := int(req.get("fulfilled_sol", 1))
		done_lbl.text = "✓ DELIVERED ON SOL %d" % maxi(1, f_sol)
		done_lbl.add_theme_font_size_override("font_size", 12)
		done_lbl.add_theme_color_override("font_color", Color(0.52, 0.98, 0.70))
		vb.add_child(done_lbl)
	else:
		var dbtn := Button.new()
		dbtn.name = "NpcDeliverReq_%s" % req_id
		dbtn.text = "Deliver Fresh Harvest (+$%.0f · +%.0f kg SHIP-06)" % [reward_usd, reward_kg] if can_fulfill else "Deliver Fresh Harvest (Insufficient Fresh Stock)"
		dbtn.disabled = not can_fulfill
		dbtn.focus_mode = Control.FOCUS_NONE
		dbtn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		dbtn.custom_minimum_size = Vector2(0, 36)
		dbtn.add_theme_font_size_override("font_size", 13)
		if can_fulfill:
			dbtn.add_theme_stylebox_override("normal", _make_style(Color(0.10, 0.30, 0.22, 0.96), Color(0.44, 0.94, 0.68, 0.95), 1, 6, 12, 6))
			dbtn.add_theme_stylebox_override("hover", _make_style(Color(0.14, 0.40, 0.30, 0.98), Color(0.60, 1.0, 0.80, 1.0), 2, 6, 12, 6))
			dbtn.add_theme_color_override("font_color", Color(0.96, 1.0, 0.96))
		else:
			dbtn.add_theme_stylebox_override("disabled", _make_style(Color(0.10, 0.12, 0.16, 0.85), Color(0.28, 0.32, 0.38, 0.65), 1, 6, 12, 6))
			dbtn.add_theme_color_override("font_disabled_color", Color(0.58, 0.62, 0.68))
		var cap_req_id := req_id
		var cap_npc_id := npc_id
		var on_deliver := func() -> void:
			_fulfill_produce_request(cap_req_id, cap_npc_id)
		dbtn.pressed.connect(on_deliver)
		vb.add_child(dbtn)


func _fulfill_produce_request(req_id: String, npc_id: String) -> void:
	var econ := _get_economy()
	if econ == null or not econ.has_method("fulfill_crew_produce_request"):
		return
	var res_v: Variant = econ.call("fulfill_crew_produce_request", req_id)
	var res: Dictionary = res_v as Dictionary if res_v is Dictionary else {}
	_last_action_ok = bool(res.get("ok", false))
	_last_action_note = String(res.get("morale_note", res.get("note", res.get("error", ""))))
	if _last_action_ok and _last_action_note == "":
		_last_action_note = "Delivered fresh harvest for %s!" % String(res.get("title", req_id))
	_play_audio_sfx("sfx_ui_beep_ok" if _last_action_ok else "sfx_ui_alert_warn")
	produce_request_fulfilled.emit(req_id, npc_id, res)
	action_executed.emit(npc_id, req_id, res)
	refresh()


func _play_audio_sfx(clip_id: String) -> void:
	if not is_inside_tree():
		return
	var tree := get_tree()
	if tree == null:
		return
	var audio := tree.get_first_node_in_group("watney_audio")
	if audio != null and is_instance_valid(audio) and audio.has_method("play_sfx"):
		audio.call("play_sfx", clip_id)


func _execute_action(npc_id: String, action_id: String) -> void:
	var econ := _get_economy()
	if econ == null or not econ.has_method("execute_npc_action"):
		return
	var res_v: Variant = econ.call("execute_npc_action", npc_id, action_id, _sim)
	var res: Dictionary = res_v as Dictionary if res_v is Dictionary else {}
	_last_action_ok = bool(res.get("ok", false))
	_last_action_note = String(res.get("note", res.get("error", "")))
	_play_audio_sfx("sfx_ui_beep_ok" if _last_action_ok else "sfx_ui_alert_warn")
	action_executed.emit(npc_id, action_id, res)
	refresh()
