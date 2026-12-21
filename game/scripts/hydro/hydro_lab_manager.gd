extends Node3D
## Manages the live H2 Player Lab modular hydroponics bay, basement utility water tap,
## free-form placement Build Mode, dynamic visual syncing, and HUD integration.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const HydroMeshFactoryScript := preload("res://scripts/hydro/hydro_mesh_factory.gd")
const HydroHudScript := preload("res://scripts/hydro/hydro_hud.gd")
const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")
const SaveManagerScript := preload("res://scripts/core/save_manager.gd")
const NpcDialoguePanelScript := preload("res://scripts/ui/npc_dialogue_panel.gd")

const FLOOR_Y := -2.68 # H2 basement floor top (BASEMENT_Y + FLOOR_T * 0.5)
const EARTH_FLOOR_Y := 0.0
const EARTH_LAB_X0 := -10.5
const EARTH_LAB_X1 := 10.5
const EARTH_LAB_Z0 := -6.5
const EARTH_LAB_Z1 := 6.5
const EARTH_LAB_CENTER := Vector3.ZERO
const EARTH_VISUAL_ACTIVE_DIST_SQ := 28.0 * 28.0

@export var earth_tutorial_mode: bool = false:
	set(val):
		earth_tutorial_mode = val
		if earth_tutorial_mode:
			var existing_sink := get_node_or_null("LabUtilitySink")
			if existing_sink != null:
				remove_child(existing_sink)
				existing_sink.queue_free()

# Unified H2 B-03+B-04 Executive Suite Agronomy Lab flush inner cleanroom panel bounds:
# Structural shell x in [0.15..11.00], z in [-5.10..-0.95]; 2.2 cm cleanroom cladding + baseboard
# gives inner faces at x in [0.172..10.978], z in [-5.078..-0.972] (~4 cm crisp finger clearance).
# (Note: H2_CHX_Dehumidifier sits outside the lab on the North basement wall at z = +5.18.)
const LAB_X0 := 0.21
const LAB_X1 := 10.94
const LAB_Z0 := -5.04
const LAB_Z1 := -1.02
const LAB_CORNER_CHAMFER := 0.08
const LAB_CENTER := Vector3(5.55, -1.8, -3.05)
const PREP_BENCH_POS := Vector3(0.56, -1.8, -3.05)
const LAB_VISUAL_ACTIVE_DIST_SQ := 24.0 * 24.0
const PC_SCREEN_ACTIVE_DIST_SQ := 12.0 * 12.0

var sim: HydroSimScript = null
var factory: HydroMeshFactoryScript = null
var hud: HydroHudScript = null
var npc_dialogue_panel: NpcDialoguePanelScript = null
var mars_clock: Node = null
var _crew_interactables_attached: bool = false
var _orientation_signals_bound: bool = false
var _crew_avatar_nodes: Dictionary = {} # npc_id -> Node3D

var _hardware_root: Node3D = null
var _hose_root: Node3D = null
var _rack_nodes: Dictionary = {}   # rack_id -> Node3D
var _dwc_nodes: Dictionary = {}    # dwc_id -> Node3D
var _res_visuals: Dictionary = {}  # res_id -> dict
var _ch_visuals: Dictionary = {}   # ch_id -> dict
var _led_visuals: Dictionary = {}  # led_id -> dict
var _bath_visuals: Dictionary = {} # bath_id -> visuals dict (multiple placeable trays!)
var _rack_sticky_notes: Dictionary = {} # rack_id -> Array[Node3D]
var _bath_sticky_notes: Dictionary = {} # bath_id -> Node3D
var _dwc_sticky_notes: Dictionary = {}  # dwc_id -> Node3D
var _autoclave_visuals: Dictionary = {} # Benchtop steam autoclave visuals
var _pc_visuals: Dictionary = {}   # Full-size 24" Lab Workstation PC live screen visuals
var _rockwool_stack_root: Node3D = null
var _last_rendered_sterile_plugs: int = -1
var _last_rendered_use_basalt: bool = false
var _last_weather_storm_state: String = "CLEAR"
var _audio_options_injected: bool = false
var _ion_photometer_root: Node3D = null
var _last_pc_signature: String = ""
var _bubble_phase: float = 0.0

# Free-form Build Mode state
var build_mode: bool = false
var build_tool: int = 1 # 1=2-Tier Rack, 2=1-Tier Bench, 3=10L Carboy, 4=+Channel, 5=+LED, 6=+Peristaltic, 7=Germination Tray, 8=20L DWC Bucket, 10=40L Dual DWC Tub, 9=Remove
var build_yaw: float = 0.0
var build_snap: bool = true
var _ghost_node: Node3D = null
var _ghost_content: Node3D = null
var _ghost_built_key: String = ""
var _ghost_cache: Dictionary = {}
var _ghost_mat: StandardMaterial3D = null
var _ghost_meter_mat: StandardMaterial3D = null
var _ghost_valid: bool = false
var _ghost_block_reason: String = ""
var _ghost_target_label: String = ""
var _last_build_bar_text: String = ""
var _ghost_world_pos: Vector3 = Vector3.ZERO
var _ghost_target_id: String = ""
var _ghost_bath_mount_kind: String = "floor"
var _ghost_bath_parent_id: String = ""
var _ghost_bath_tier_idx: int = -1
var _ghost_bath_yaw: float = 0.0

var _sync_accum: float = 0.0
var _pc_sync_accum: float = 0.0
var _lab_visuals_dirty: bool = true
var _pc_screen_dirty: bool = true
var _rotor_angle: float = 0.0
var _last_mars_total_min: float = 0.0
var _suppress_clock_signal: bool = false
var _build_ray_query: PhysicsRayQueryParameters3D = null


func _ready() -> void:
	name = "HydroLabManager"
	if not earth_tutorial_mode and get_parent() != null and get_parent().name == "EarthTutorialRoot":
		earth_tutorial_mode = true
	sim = HydroSimScript.new()
	if earth_tutorial_mode:
		sim.earth_mode = true
	factory = HydroMeshFactoryScript.new()
	factory.prewarm_caches()

	_hardware_root = Node3D.new()
	_hardware_root.name = "HydroHardware"
	add_child(_hardware_root)

	_hose_root = Node3D.new()
	_hose_root.name = "HydroHoses"
	add_child(_hose_root)

	_build_fixed_lab_stations()
	_seed_starter_agronomist_layout()
	rebuild_all_hardware_visuals()
	_build_ghost_preview()

	hud = HydroHudScript.new()
	hud.name = "HydroHud"
	add_child(hud)
	hud.setup(sim)
	hud.set_time_callbacks(bunk_skip_synced, set_world_clock_rate, set_world_clock_paused)
	if hud.has_method("set_rack_side_callback"):
		hud.call("set_rack_side_callback", compute_rack_player_side)
	hud.build_mode_requested.connect(func(active: bool):
		if active:
			hud.open_build_catalog()
		else:
			set_build_mode(false)
	)
	hud.build_tool_selected.connect(func(tool_id: int): start_build_tool(tool_id))
	hud.rebuild_visuals_requested.connect(func(): rebuild_all_hardware_visuals())
	if hud.has_signal("visuals_sync_requested"):
		hud.visuals_sync_requested.connect(func(): _sync_all_visuals(0.0))
	if hud.has_signal("autosave_requested"):
		hud.autosave_requested.connect(func(): request_autosave())
	if hud.has_signal("produce_request_fulfilled"):
		hud.produce_request_fulfilled.connect(func(_rid: String, _res: Dictionary):
			refresh_h2_produce_whiteboard()
			_pc_screen_dirty = true
			_sync_pc_screen(true)
		)
	hud.station_viewed.connect(func(_k: String, _tid: String, _aux: int, _sop: int): _sync_pc_screen(true))

	npc_dialogue_panel = NpcDialoguePanelScript.new()
	npc_dialogue_panel.name = "NpcDialoguePanel"
	add_child(npc_dialogue_panel)
	npc_dialogue_panel.setup(sim)
	npc_dialogue_panel.action_executed.connect(func(_nid: String, _aid: String, _res: Dictionary):
		_pc_screen_dirty = true
		_sync_pc_screen(true)
		if hud != null:
			hud.refresh_status()
	)
	if npc_dialogue_panel.has_signal("produce_request_fulfilled"):
		npc_dialogue_panel.produce_request_fulfilled.connect(func(_rid: String, _nid: String, _res: Dictionary):
			refresh_h2_produce_whiteboard()
			_pc_screen_dirty = true
			_sync_pc_screen(true)
		)

	if sim.has_signal("first_sprout_on_mars_achieved"):
		sim.first_sprout_on_mars_achieved.connect(_on_first_sprout_on_mars)
	if sim.economy != null and sim.economy.has_signal("economy_changed"):
		sim.economy.economy_changed.connect(func():
			_pc_screen_dirty = true
			if _is_camera_near(PREP_BENCH_POS, PC_SCREEN_ACTIVE_DIST_SQ):
				_sync_pc_screen(false)
		)
	if sim.economy != null and sim.economy.has_signal("weather_changed"):
		sim.economy.weather_changed.connect(_on_weather_changed)

	_try_auto_bind_mars_clock()
	if mars_clock == null:
		call_deferred("_try_auto_bind_mars_clock")
	if not earth_tutorial_mode:
		call_deferred("attach_crew_npc_interactables")
		call_deferred("_try_bind_orientation_signals")
	call_deferred("_inject_audio_options_into_settings")
	_sync_pc_screen(true)
	print("HydroLabManager ready in %s." % ("Earth TIST Training Bay" if earth_tutorial_mode else "H2 Player Lab"))


func _play_sfx(clip_id: String, world_pos: Vector3 = Vector3.ZERO) -> void:
	if not is_inside_tree():
		return
	var tree := get_tree()
	if tree == null:
		return
	var audio := tree.get_first_node_in_group("watney_audio")
	if audio != null and is_instance_valid(audio) and audio.has_method("play_sfx"):
		audio.call("play_sfx", clip_id, world_pos)


func _on_weather_changed(w_state: Dictionary) -> void:
	_pc_screen_dirty = true
	var st := String(w_state.get("storm_state", "CLEAR"))
	var is_alert := st in ["DUST_WATCH", "DUST_STORM", "SPE_WARNING", "SPE_STORM"] or bool(w_state.get("spe_active", false))
	if is_alert and st != _last_weather_storm_state:
		_play_sfx("sfx_ui_alert_warn")
	_last_weather_storm_state = st
	if hud != null and hud.has_method("refresh_weather_banner"):
		hud.call("refresh_weather_banner")
	if _is_camera_near(PREP_BENCH_POS, PC_SCREEN_ACTIVE_DIST_SQ):
		_sync_pc_screen(false)


func _on_first_sprout_on_mars(info: Dictionary) -> void:
	if earth_tutorial_mode:
		return
	if hud != null and hud.has_method("show_first_sprout_celebration"):
		hud.call("show_first_sprout_celebration", info)
	_pc_screen_dirty = true
	_sync_pc_screen(true)
	if is_inside_tree():
		var tree := get_tree()
		var routines := tree.get_first_node_in_group("hab1_crew_routines") if tree != null else null
		if routines != null and is_instance_valid(routines) and routines.has_method("trigger_first_sprout_gathering"):
			routines.call("trigger_first_sprout_gathering", info)


func _try_bind_orientation_signals() -> bool:
	if earth_tutorial_mode or _orientation_signals_bound or not is_inside_tree():
		return _orientation_signals_bound
	var tree := get_tree()
	if tree == null:
		return false
	var routines := tree.get_first_node_in_group("hab1_crew_routines")
	if routines == null or not is_instance_valid(routines):
		return false
	return bind_orientation_routines(routines)


func bind_orientation_routines(routines: Node) -> bool:
	if routines == null or not is_instance_valid(routines):
		return false
	var bound_any := false
	if routines.has_signal("orientation_stage_changed"):
		if not routines.is_connected("orientation_stage_changed", _on_orientation_stage_changed):
			routines.connect("orientation_stage_changed", _on_orientation_stage_changed)
		bound_any = true
	if routines.has_signal("orientation_completed"):
		if not routines.is_connected("orientation_completed", _on_orientation_completed):
			routines.connect("orientation_completed", _on_orientation_completed)
		bound_any = true
	if bound_any:
		_orientation_signals_bound = true
	return bound_any


func _on_orientation_stage_changed(_stage_id: String, speaker: String, line: String, _target_world: Variant = Vector3.ZERO) -> void:
	if hud != null and hud.has_method("show_orientation_subtitle"):
		hud.call("show_orientation_subtitle", speaker, line)


func _on_orientation_completed(_skipped: bool = false) -> void:
	if hud != null and hud.has_method("hide_orientation_subtitle"):
		hud.call("hide_orientation_subtitle")


func skip_arrival_orientation() -> bool:
	var skipped := false
	if is_inside_tree():
		var tree := get_tree()
		var routines := tree.get_first_node_in_group("hab1_crew_routines") if tree != null else null
		if routines != null and is_instance_valid(routines) and routines.has_method("skip_h2_arrival_orientation"):
			routines.call("skip_h2_arrival_orientation")
			skipped = true
	if hud != null and hud.has_method("hide_orientation_subtitle"):
		hud.call("hide_orientation_subtitle")
		skipped = true
	return skipped


func _unhandled_input(event: InputEvent) -> void:
	if earth_tutorial_mode:
		return
	if event is InputEventKey:
		var kev := event as InputEventKey
		if kev.pressed and not kev.echo and kev.keycode == KEY_K:
			if hud != null and hud.has_method("is_orientation_active") and bool(hud.call("is_orientation_active")) and not is_modal_open():
				skip_arrival_orientation()
				var vp := get_viewport()
				if vp != null:
					vp.set_input_as_handled()


func refresh_h2_produce_whiteboard() -> bool:
	if sim == null or sim.economy == null or not is_inside_tree():
		return false
	var note := String(sim.economy.h2_whiteboard_note).strip_edges()
	if note == "":
		return false
	var tree := get_tree()
	if tree == null or tree.root == null:
		return false
	var targets: Array[Node] = []
	for n in tree.get_nodes_in_group("h2_produce_whiteboard"):
		if is_instance_valid(n) and not (n in targets):
			targets.append(n)
	var by_name := tree.root.find_child("h2_produce_whiteboard", true, false)
	if by_name != null and is_instance_valid(by_name) and not (by_name in targets):
		targets.append(by_name)
	var updated := false
	for t: Node in targets:
		if t.has_method("set_whiteboard_note"):
			t.call("set_whiteboard_note", note)
			updated = true
		elif t is Label3D:
			(t as Label3D).text = note
			updated = true
		elif t is Label:
			(t as Label).text = note
			updated = true
		elif t is RichTextLabel:
			(t as RichTextLabel).text = note
			updated = true
		else:
			var sub_l3d := t.find_child("Label3D", true, false)
			if sub_l3d is Label3D:
				(sub_l3d as Label3D).text = note
				updated = true
			else:
				for c in t.get_children():
					if c is Label3D:
						(c as Label3D).text = note
						updated = true
						break
					elif c is Label:
						(c as Label).text = note
						updated = true
						break
	return updated


func _inject_audio_options_into_settings() -> void:
	## Safely injects Master / Ambient / SFX Volume sliders & Mute checkbox into WalkPlayer's
	## existing O-key Options panel (zero edits to walk_camera.gd!).
	if _audio_options_injected or not is_inside_tree():
		return
	var p := get_parent()
	if p == null:
		return
	var walk_player := p.get_node_or_null("WalkPlayer")
	if walk_player == null:
		return
	var settings_panel := walk_player.find_child("SettingsPanel", true, false) as PanelContainer
	if settings_panel == null:
		return
	if settings_panel.find_child("AudioMixerSection", true, false) != null:
		_audio_options_injected = true
		return
	var vbox: VBoxContainer = null
	for child in settings_panel.get_children():
		if child is VBoxContainer:
			vbox = child as VBoxContainer
			break
	if vbox == null:
		return

	_audio_options_injected = true
	settings_panel.offset_top = minf(settings_panel.offset_top, -338.0)
	settings_panel.offset_bottom = maxf(settings_panel.offset_bottom, 338.0)

	var sec := VBoxContainer.new()
	sec.name = "AudioMixerSection"
	sec.add_theme_constant_override("separation", 5)
	vbox.add_child(sec)
	sec.add_child(HSeparator.new())

	var hdr_row := HBoxContainer.new()
	hdr_row.add_theme_constant_override("separation", 8)
	sec.add_child(hdr_row)
	var hdr_lbl := Label.new()
	hdr_lbl.text = "Audio Mixer"
	hdr_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hdr_lbl.add_theme_font_size_override("font_size", 14)
	hdr_row.add_child(hdr_lbl)

	var mute_cb := CheckBox.new()
	mute_cb.name = "AudioMuteCheckBox"
	mute_cb.text = "Mute All"
	mute_cb.focus_mode = Control.FOCUS_NONE
	mute_cb.add_theme_font_size_override("font_size", 12)
	hdr_row.add_child(mute_cb)

	var get_audio := func() -> Node:
		if not is_inside_tree():
			return null
		var tr := get_tree()
		return tr.get_first_node_in_group("watney_audio") if tr != null else null

	var sliders := {}
	var val_lbls := {}
	for cfg in [
		["master", "Master Volume", "set_master_volume", 0.85],
		["ambient", "Ambient Volume", "set_ambient_volume", 0.70],
		["sfx", "SFX Volume", "set_sfx_volume", 0.85],
	]:
		var key := String(cfg[0])
		var lbl_txt := String(cfg[1])
		var setter_name := String(cfg[2])
		var def_v := float(cfg[3])

		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		sec.add_child(row)

		var l := Label.new()
		l.text = lbl_txt
		l.custom_minimum_size = Vector2(126, 0)
		l.add_theme_font_size_override("font_size", 12)
		row.add_child(l)

		var sl := HSlider.new()
		sl.name = "AudioSlider_%s" % key
		sl.min_value = 0.0
		sl.max_value = 1.0
		sl.step = 0.05
		sl.value = def_v
		sl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(sl)
		sliders[key] = sl

		var vl := Label.new()
		vl.text = "%d%%" % int(round(def_v * 100.0))
		vl.custom_minimum_size = Vector2(40, 0)
		vl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		vl.add_theme_font_size_override("font_size", 12)
		vl.add_theme_color_override("font_color", Color(0.92, 0.72, 0.46))
		row.add_child(vl)
		val_lbls[key] = vl

		var cap_setter := setter_name
		var cap_vl := vl
		sl.value_changed.connect(func(v: float) -> void:
			cap_vl.text = "%d%%" % int(round(v * 100.0))
			var am: Node = get_audio.call()
			if am != null and am.has_method(cap_setter):
				am.call(cap_setter, v)
		)

	mute_cb.toggled.connect(func(pressed: bool) -> void:
		var am: Node = get_audio.call()
		if am != null and am.has_method("set_muted"):
			am.call("set_muted", pressed)
	)

	var sync_audio_ui := func() -> void:
		var am: Node = get_audio.call()
		if am == null or not am.has_method("get_audio_settings"):
			return
		var st_v: Variant = am.call("get_audio_settings")
		if not (st_v is Dictionary):
			return
		var st := st_v as Dictionary
		for key: String in sliders:
			if st.has(key):
				var v := clampf(float(st[key]), 0.0, 1.0)
				(sliders[key] as HSlider).set_value_no_signal(v)
				(val_lbls[key] as Label).text = "%d%%" % int(round(v * 100.0))
		if st.has("muted"):
			mute_cb.set_pressed_no_signal(bool(st["muted"]))

	sync_audio_ui.call()
	settings_panel.visibility_changed.connect(func() -> void:
		if settings_panel.visible:
			sync_audio_ui.call()
	)


func _try_auto_bind_mars_clock() -> void:
	if mars_clock != null and is_instance_valid(mars_clock):
		return
	var found: Node = null
	var p := get_parent()
	if p != null:
		found = p.get_node_or_null("MarsClock")
		if found == null and "mars_clock" in p:
			var candidate: Variant = p.get("mars_clock")
			if candidate is Node:
				found = candidate as Node
	if found == null and is_inside_tree():
		var tree := get_tree()
		if tree != null and tree.root != null:
			found = tree.root.find_child("MarsClock", true, false)
	if found != null:
		bind_mars_clock(found)


func bind_mars_clock(clock: Node) -> void:
	if mars_clock != null and is_instance_valid(mars_clock):
		if mars_clock.has_signal("time_changed") and mars_clock.is_connected("time_changed", _on_mars_time_changed):
			mars_clock.disconnect("time_changed", _on_mars_time_changed)
	mars_clock = clock
	if mars_clock == null:
		if sim != null:
			sim.mars_clock_linked = false
		return
	_last_mars_total_min = _get_mars_total_minutes(mars_clock)
	_sync_sim_from_mars_clock()
	if mars_clock.has_signal("time_changed") and not mars_clock.is_connected("time_changed", _on_mars_time_changed):
		mars_clock.connect("time_changed", _on_mars_time_changed)
	if hud != null:
		hud.refresh_status()


func _get_mars_total_minutes(clock: Node) -> float:
	var cur_sol := maxi(1, int(clock.get("sol")))
	var cur_min := float(clock.get("minutes_in_sol"))
	var sol_len := maxf(60.0, float(clock.get("sol_length_minutes")))
	return float(cur_sol - 1) * sol_len + cur_min


func _sync_sim_from_mars_clock() -> void:
	if sim == null or mars_clock == null or not is_instance_valid(mars_clock):
		return
	sim.sync_mars_clock(
		int(mars_clock.get("sol")),
		float(mars_clock.get("minutes_in_sol")),
		float(mars_clock.get("sol_length_minutes")),
		float(mars_clock.get("time_scale_min_per_sec")),
		bool(mars_clock.get("paused"))
	)


func _on_mars_time_changed(new_sol: int, new_minutes_in_sol: float) -> void:
	if _suppress_clock_signal or sim == null or mars_clock == null or not is_instance_valid(mars_clock):
		return
	var sol_len := maxf(60.0, float(mars_clock.get("sol_length_minutes")))
	var new_total_min := float(maxi(1, new_sol) - 1) * sol_len + new_minutes_in_sol
	var delta_min := new_total_min - _last_mars_total_min
	_last_mars_total_min = new_total_min
	if delta_min > 0.0:
		sim.advance_world_hours(delta_min / 60.0)
	_sync_sim_from_mars_clock()


func set_world_clock_rate(min_per_sec: float) -> void:
	var rate := maxf(0.0, min_per_sec)
	if mars_clock != null and is_instance_valid(mars_clock):
		mars_clock.set("paused", false)
		mars_clock.set("time_scale_min_per_sec", rate)
		_sync_sim_from_mars_clock()
	elif sim != null:
		sim.paused = false
		sim.time_scale = rate * 60.0


func set_world_clock_paused(is_paused: bool) -> void:
	if mars_clock != null and is_instance_valid(mars_clock):
		mars_clock.set("paused", is_paused)
		_sync_sim_from_mars_clock()
	elif sim != null:
		sim.paused = is_paused


func bunk_skip_synced(hours: float) -> Dictionary:
	if sim == null:
		return {}
	if mars_clock != null and is_instance_valid(mars_clock):
		_sync_sim_from_mars_clock()
	var res: Dictionary = sim.bunk_skip(hours)
	var elapsed_h := float(res.get("elapsed_h", 0.0))
	if mars_clock != null and is_instance_valid(mars_clock) and elapsed_h > 0.0:
		var sol_len := maxf(60.0, float(mars_clock.get("sol_length_minutes")))
		var total_min := _get_mars_total_minutes(mars_clock) + elapsed_h * 60.0
		var new_sol := int(floor(total_min / sol_len)) + 1
		var new_min := fposmod(total_min, sol_len)
		_suppress_clock_signal = true
		mars_clock.call("set_time", new_sol, new_min)
		_last_mars_total_min = _get_mars_total_minutes(mars_clock)
		_suppress_clock_signal = false
		_sync_sim_from_mars_clock()
	if hud != null:
		hud.refresh_status()
	_sync_all_visuals(0.0)
	if elapsed_h > 0.0:
		res["autosaved"] = request_autosave()
	return res


func bunk_skip_sols_synced(sols: float) -> Dictionary:
	return bunk_skip_synced(maxf(sols, 0.0) * HydroSimScript.MARS_SOL_HOURS)


func request_autosave() -> bool:
	## Trigger a rolling disk auto-save in live Mars gameplay (skipped in Earth tutorial & headless tests).
	if earth_tutorial_mode or DisplayServer.get_name() == "headless":
		return false
	if not is_inside_tree():
		return false
	var tree := get_tree()
	var scene_root: Node = tree.current_scene if tree != null else get_parent()
	if scene_root == null:
		scene_root = get_parent()
	if scene_root == null:
		return false
	var res := SaveManagerScript.autosave(scene_root)
	return bool(res.get("ok", false))


func apply_loaded_hydro_state(state: Dictionary) -> bool:
	## Restore HydroSim from a saved dictionary, rebuild all 3D hardware & sticky notes,
	## refresh the 30-pack rockwool stack, re-bind MarsClock, and sync HUD + 24" desk monitor.
	if sim == null or state.is_empty():
		return false
	var ok := bool(sim.deserialize_state(state))
	if not ok:
		return false
	if hud != null and hud.is_modal_open():
		hud.close_modal()
	if npc_dialogue_panel != null and npc_dialogue_panel.is_open():
		npc_dialogue_panel.close()
	if build_mode:
		set_build_mode(false)
	_last_rendered_sterile_plugs = -1
	_last_pc_signature = ""
	rebuild_all_hardware_visuals()
	if mars_clock != null and is_instance_valid(mars_clock):
		bind_mars_clock(mars_clock)
	else:
		_try_auto_bind_mars_clock()
	_sync_all_visuals(0.0)
	_sync_pc_screen(true)
	refresh_h2_produce_whiteboard()
	if hud != null:
		hud.refresh_status()
	return true


func _active_floor_y() -> float:
	return EARTH_FLOOR_Y if earth_tutorial_mode else FLOOR_Y


func _active_lab_center() -> Vector3:
	return EARTH_LAB_CENTER if earth_tutorial_mode else LAB_CENTER


func _active_visual_dist_sq() -> float:
	return EARTH_VISUAL_ACTIVE_DIST_SQ if earth_tutorial_mode else LAB_VISUAL_ACTIVE_DIST_SQ


func is_modal_open() -> bool:
	var hud_open := hud != null and hud.is_modal_open()
	var npc_open := npc_dialogue_panel != null and npc_dialogue_panel.is_open()
	return hud_open or npc_open


func close_any_modal() -> void:
	if npc_dialogue_panel != null and npc_dialogue_panel.is_open():
		npc_dialogue_panel.close()
	if hud != null and hud.is_modal_open():
		hud.close_modal()


func attach_crew_npc_interactables() -> int:
	## Attaches raycast-only (Layer 2) HydroInteractables onto all 11 crew avatars managed by
	## Hab1CrewRoutines without modifying hab1_crew_routines.gd!
	if earth_tutorial_mode or not is_inside_tree():
		return 0
	var tree := get_tree()
	if tree == null:
		return 0
	var routines := tree.get_first_node_in_group("hab1_crew_routines")
	if routines == null or not is_instance_valid(routines):
		return 0

	var attached := 0
	var crew_state_v: Variant = routines.get("_crew_state")
	if crew_state_v is Dictionary and not (crew_state_v as Dictionary).is_empty():
		var cs_dict := crew_state_v as Dictionary
		for cid_v in cs_dict:
			var cid := String(cid_v).strip_edges().to_lower()
			var entry_v: Variant = cs_dict[cid_v]
			if not (entry_v is Dictionary):
				continue
			var node_v: Variant = (entry_v as Dictionary).get("node", null)
			if node_v is Node3D and is_instance_valid(node_v):
				if _attach_single_crew_interactable(cid, node_v as Node3D):
					attached += 1
	else:
		for child in routines.get_children():
			if child is Node3D and String(child.name).begins_with("CrewTPose_"):
				var cid := String(child.name).substr("CrewTPose_".length()).strip_edges().to_lower()
				if _attach_single_crew_interactable(cid, child as Node3D):
					attached += 1

	if _crew_avatar_nodes.size() >= 11:
		_crew_interactables_attached = true
	return _crew_avatar_nodes.size()


func _attach_single_crew_interactable(npc_id: String, avatar_root: Node3D) -> bool:
	if npc_id == "" or avatar_root == null or not is_instance_valid(avatar_root):
		return false
	_crew_avatar_nodes[npc_id] = avatar_root
	if avatar_root.get_node_or_null("CrewInteractable") != null:
		return false
	var inter := HydroInteractableScript.new()
	inter.name = "CrewInteractable"
	# solid = false -> collision_layer = 2 (raycast interact only, zero player/NPC blocking!)
	inter.setup("crew_npc", npc_id, _get_prompt, _on_interact, -1, false)
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.42
	cap.height = 1.85
	cs.shape = cap
	cs.position = Vector3(0.0, 0.95, 0.0)
	inter.add_child(cs)
	avatar_root.add_child(inter)
	return true


func open_npc_dialogue(npc_id: String) -> bool:
	if npc_dialogue_panel == null or sim == null:
		return false
	if hud != null and hud.is_modal_open():
		hud.close_modal()
	var clean_id := npc_id.strip_edges().to_lower()
	var avatar: Node3D = _crew_avatar_nodes.get(clean_id, null) as Node3D
	# Gently turn NPC horizontally toward the player camera without touching Hab1CrewRoutines state
	if avatar != null and is_instance_valid(avatar) and is_inside_tree():
		var vp := get_viewport()
		var cam := vp.get_camera_3d() if vp != null else null
		if cam != null and is_instance_valid(cam):
			var to_cam := cam.global_position - avatar.global_position
			to_cam.y = 0.0
			if to_cam.length_squared() > 0.04:
				avatar.rotation.y = atan2(-to_cam.x, -to_cam.z)
	return npc_dialogue_panel.open_npc(clean_id, avatar)


func _build_fixed_lab_stations() -> void:
	# 1. Decorative Stainless Steel Basin Sink on South wall of H2 Player Agronomy Lab
	#    (Deprecated as an interactive station: omitted in Earth tutorial, pure non-interactive
	#    solid decoration in Mars H2 Lab with zero HydroInteractable / hover glow / modal.)
	if not earth_tutorial_mode:
		var sink := factory.build_lab_utility_sink(self, _get_prompt, _on_interact)
		sink.position = Vector3(1.78, FLOOR_Y, -5.084)
		sink.rotation_degrees = Vector3.ZERO
		for sc in sink.get_children():
			if sc is HydroInteractableScript:
				var solid_decor := StaticBody3D.new()
				solid_decor.name = "DecorCollider"
				solid_decor.collision_layer = 1
				solid_decor.collision_mask = 0
				for sub in sc.get_children():
					if sub is CollisionShape3D:
						sc.remove_child(sub)
						solid_decor.add_child(sub)
				sink.remove_child(sc)
				sc.queue_free()
				sink.add_child(solid_decor)

	# 2. Agronomist Prep Bench against the West wall of H2 B-03+B-04 Executive Suite (4 stock jugs, 24" PC workstation, calibration buffers, handheld probe)
	_pc_visuals = factory.build_prep_bench(self, _get_prompt, _on_interact)
	if _pc_visuals.has("pc_viewport") and _pc_visuals["pc_viewport"] is SubViewport:
		(_pc_visuals["pc_viewport"] as SubViewport).positional_shadow_atlas_size = 0
	var bench: Node3D = _pc_visuals["root"]
	bench.position = Vector3(0.56, FLOOR_Y, -3.05)
	bench.rotation_degrees = Vector3(0.0, 90.0, 0.0)

	# Refine Prep Bench upper-left collider to cover rear 4-jug strip (z in [-0.34, +0.02]) + front-left
	# rockwool stack zone (x=-0.76, z=+0.175), leaving front-center-left open for the standalone Ion Photometer.
	const BENCH_TOP_Y := 0.898
	for bc in bench.get_children():
		if bc is HydroInteractableScript and (bc as HydroInteractableScript).kind == "prep_bench":
			var bench_inter := bc as HydroInteractableScript
			for csc in bench_inter.get_children():
				if csc is CollisionShape3D:
					var cs_node := csc as CollisionShape3D
					if cs_node.position.x < -0.2 and cs_node.position.y > 0.95 and cs_node.shape is BoxShape3D:
						var bs_j := cs_node.shape as BoxShape3D
						bs_j.size = Vector3(0.93, 0.34, 0.36)
						cs_node.position = Vector3(-0.485, 0.88 + 0.17, -0.16)
			var cs_rw := CollisionShape3D.new()
			var bs_rw := BoxShape3D.new()
			bs_rw.size = Vector3(0.32, 0.28, 0.28)
			cs_rw.shape = bs_rw
			cs_rw.position = Vector3(-0.76, 0.88 + 0.14, 0.175)
			bench_inter.add_child(cs_rw)

	# 2B. Dynamic 30-Pack Rockwool Tray Stack on Front-Left of Prep Bench (local x=-0.76, y=0.898, z=+0.175; world (6.315, -1.782, -2.29))
	_rockwool_stack_root = Node3D.new()
	_rockwool_stack_root.name = "RockwoolPackStackRoot"
	_rockwool_stack_root.position = Vector3(-0.76, BENCH_TOP_Y, 0.175)
	bench.add_child(_rockwool_stack_root)
	_last_rendered_sterile_plugs = -1
	_sync_rockwool_pack_stack(true)

	# 2C. Standalone Benchtop Multi-Ion Photometer on Front-Center-Left of Prep Bench
	#     (bench local x=-0.20, y=0.898, z=+0.165 -> world (6.305, -1.782, -2.85), OLED facing +X into room)
	#     Sibling of AgronomistPrepBench under HydroLabManager so hover glow & floating tag isolate cleanly!
	_ion_photometer_root = Node3D.new()
	_ion_photometer_root.name = "IonPhotometerStation"
	_ion_photometer_root.position = bench.transform * Vector3(-0.20, BENCH_TOP_Y, 0.165)
	_ion_photometer_root.rotation_degrees = Vector3(0.0, 90.0, 0.0)
	add_child(_ion_photometer_root)
	var ip_mesh := HydroMeshFactoryScript.build_ion_photometer_mesh()
	_ion_photometer_root.add_child(ip_mesh)
	var inter_ip := HydroInteractableScript.new()
	inter_ip.setup("ion_photometer", "ion_photometer", _get_prompt, _on_interact, -1, false)
	var cs_ip := CollisionShape3D.new()
	var bs_ip := BoxShape3D.new()
	bs_ip.size = Vector3(0.32, 0.24, 0.28)
	cs_ip.shape = bs_ip
	cs_ip.position = Vector3(0.0, 0.12, 0.0)
	inter_ip.add_child(cs_ip)
	_ion_photometer_root.add_child(inter_ip)

	# 3. Sculpted Cylindrical Benchtop Steam Autoclave (121 C / 15 psi) in SW lab work triangle beside Prep Bench & Utility Sink
	_autoclave_visuals = factory.build_lab_autoclave(self, _get_prompt, _on_interact)
	var auto_root: Node3D = _autoclave_visuals["root"]
	auto_root.position = Vector3(0.72, FLOOR_Y, -4.82)
	auto_root.rotation_degrees = Vector3.ZERO
	_disable_shadow_recursive(_autoclave_visuals.get("needle", null))
	_disable_shadow_recursive(_autoclave_visuals.get("handwheel", null))


func _seed_starter_agronomist_layout() -> void:
	# Zero pre-placed starter growth shelves: player begins with a clean, open H2 Player Lab
	# (Prep Bench + 1 placeable starter Mini-DWC Tray, SW Steam Autoclave, South-wall Utility Sink)
	# and manually places modular NFT racks, sumps & extra germination trays via Build Mode [B].
	pass


func _mount_rack_visual(rack_id: String) -> void:
	if not sim.racks.has(rack_id):
		return
	var rk: Dictionary = sim.racks[rack_id]
	var rnode := factory.build_rack_visual(_hardware_root, rk, _get_prompt, _on_interact)
	rnode.position = rk["pos"]
	rnode.rotation.y = float(rk["yaw"])
	_rack_nodes[rack_id] = rnode
	var tier_notes_arr: Array[Node3D] = []
	var tiers_n := int(rk.get("tiers", 1))
	for ti in range(tiers_n):
		var sn := HydroMeshFactoryScript.build_sticky_note_node("StickyNote_T%d" % ti, Vector2(0.092, 0.092))
		rnode.add_child(sn)
		tier_notes_arr.append(sn)
	_rack_sticky_notes[rack_id] = tier_notes_arr


func _mount_dwc_visual(dwc_id: String) -> void:
	if not sim.dwc_units.has(dwc_id):
		return
	var u: Dictionary = sim.dwc_units[dwc_id]
	var rid := String(u["reservoir_id"])
	var cid := String(u["channel_id"])
	var lid := String(u["light_id"])
	if not sim.reservoirs.has(rid) or not sim.channels.has(cid) or not sim.lights.has(lid):
		return
	var dvis := factory.build_dwc_bucket_visual(_hardware_root, u, sim.reservoirs[rid], sim.channels[cid], sim.lights[lid], _get_prompt, _on_interact)
	var droot: Node3D = dvis["root"]
	droot.position = u["pos"]
	droot.rotation.y = float(u["yaw"])
	_dwc_nodes[dwc_id] = droot
	_res_visuals[rid] = dvis
	_ch_visuals[cid] = dvis
	_led_visuals[lid] = dvis["led_vis"]
	var is_dual := String(u.get("type", "dwc_20l")) == "dwc_40l"
	var dwc_note_sz := Vector2(0.088, 0.088) if is_dual else Vector2(0.084, 0.084)
	var dwc_sn := HydroMeshFactoryScript.build_sticky_note_node("StickyNote_DWC", dwc_note_sz)
	# Flat on top of bucket lid (y = 0.419, front +Z rotated straight UP +Y so text reads right-side up from front +Z)
	dwc_sn.position = Vector3(0.0, 0.419, 0.065) if is_dual else Vector3(-0.108, 0.419, 0.098)
	dwc_sn.rotation = Vector3(-PI * 0.5, 0.0, 0.0)
	droot.add_child(dwc_sn)
	_dwc_sticky_notes[dwc_id] = dwc_sn
	_disable_shadow_recursive(dvis.get("water_col", null))
	_disable_shadow_recursive(dvis.get("sediment_col", null))
	for rot_n in dvis.get("peri_rotors", []):
		_disable_shadow_recursive(rot_n)


func _mount_reservoir_visual(res_id: String) -> void:
	if not sim.reservoirs.has(res_id):
		return
	var r: Dictionary = sim.reservoirs[res_id]
	if bool(r.get("is_dwc", false)):
		return
	var rid := String(r["rack_id"])
	var parent_node: Node3D = _rack_nodes[rid] if (rid != "" and _rack_nodes.has(rid)) else _hardware_root
	var vis := factory.build_reservoir_visual(parent_node, r, _get_prompt, _on_interact)
	var vroot: Node3D = vis["root"]
	if rid != "" and _rack_nodes.has(rid):
		vroot.position = Vector3(-0.08, 0.125, 0.0)
	else:
		vroot.position = r["pos"]
		vroot.rotation.y = float(r["yaw"])
	_res_visuals[res_id] = vis
	_disable_shadow_recursive(vis.get("water_col", null))
	_disable_shadow_recursive(vis.get("sediment_col", null))
	for rot_n in vis.get("peri_rotors", []):
		_disable_shadow_recursive(rot_n)


func _mount_channel_visual(ch_id: String) -> void:
	if not sim.channels.has(ch_id):
		return
	var ch: Dictionary = sim.channels[ch_id]
	if bool(ch.get("is_dwc", false)):
		return
	var rid := String(ch["rack_id"])
	if not _rack_nodes.has(rid) or not sim.racks.has(rid):
		return
	var rk: Dictionary = sim.racks[rid]
	var ti := clampi(int(ch["tier_idx"]), 0, rk["tier_heights"].size() - 1)
	var vis := factory.build_channel_visual(_rack_nodes[rid], ch, float(rk["width_m"]), _get_prompt, _on_interact)
	var vroot: Node3D = vis["root"]
	vroot.position = Vector3(0.0, float(rk["tier_heights"][ti]), float(ch.get("lane_z_m", 0.0)))
	_ch_visuals[ch_id] = vis


func _mount_led_visual(led_id: String) -> void:
	if not sim.lights.has(led_id):
		return
	var l: Dictionary = sim.lights[led_id]
	if bool(l.get("is_dwc", false)):
		return
	var rid := String(l["rack_id"])
	if not _rack_nodes.has(rid) or not sim.racks.has(rid):
		return
	var rk: Dictionary = sim.racks[rid]
	var ti := clampi(int(l["tier_idx"]), 0, rk["tier_heights"].size() - 1)
	var tray_y := float(rk["tier_heights"][ti])
	var gantry_y := float(rk["tier_heights"][ti + 1]) - 0.06 if (ti + 1 < rk["tier_heights"].size()) else float(rk["height_m"]) - 0.05
	var vis := factory.build_led_bar_visual(_rack_nodes[rid], l, float(rk["width_m"]), gantry_y - tray_y, _get_prompt, _on_interact)
	var vroot: Node3D = vis["root"]
	vroot.position = Vector3(0.0, tray_y, 0.0)
	_led_visuals[led_id] = vis


func _mount_germination_bath_visual(bath_id: String) -> void:
	if not sim.germination_baths.has(bath_id):
		return
	var gb: Dictionary = sim.germination_baths[bath_id]
	var mount_kind := String(gb.get("mount_kind", "floor"))
	var parent_id := String(gb.get("parent_id", ""))
	var parent_node: Node3D = _hardware_root
	var local_pos: Vector3 = gb["pos"]
	var local_yaw: float = float(gb.get("yaw", 0.0))
	if mount_kind == "rack_tier" and _rack_nodes.has(parent_id) and sim.racks.has(parent_id):
		parent_node = _rack_nodes[parent_id]
		var rk: Dictionary = sim.racks[parent_id]
		var ti := clampi(int(gb.get("tier_idx", 0)), 0, rk["tier_heights"].size() - 1)
		local_pos = Vector3(float(gb["pos"].x), float(rk["tier_heights"][ti]) + 0.015, float(gb["pos"].z))
		local_yaw = float(gb.get("yaw", 0.0))
	var bvis := factory.build_germination_bath_visual(parent_node, gb, _get_prompt, _on_interact)
	var broot: Node3D = bvis["root"]
	broot.position = local_pos
	broot.rotation.y = local_yaw
	_bath_visuals[bath_id] = bvis
	var stand_h := 0.72 if mount_kind == "floor" else 0.0
	var tray_sn := HydroMeshFactoryScript.build_sticky_note_node("StickyNote_Tray", Vector2(0.082, 0.082))
	# Front rim of translucent tub (tub_d=0.25 -> front wall z=+0.125), tilted 15 deg upward for effortless reading
	tray_sn.position = Vector3(0.085, stand_h + 0.043, 0.134)
	tray_sn.rotation = Vector3(deg_to_rad(-15.0), 0.0, 0.0)
	broot.add_child(tray_sn)
	_bath_sticky_notes[bath_id] = tray_sn
	_disable_shadow_recursive(bvis.get("water_mesh", null))
	for bm_n in bvis.get("bubbles", []):
		_disable_shadow_recursive(bm_n)


func _refresh_auto_hoses() -> void:
	for c in _hose_root.get_children():
		_hose_root.remove_child(c)
		c.queue_free()
	_rebuild_auto_hoses()


func rebuild_all_hardware_visuals() -> void:
	for c in _hardware_root.get_children():
		_hardware_root.remove_child(c)
		c.queue_free()
	for c in _hose_root.get_children():
		_hose_root.remove_child(c)
		c.queue_free()
	_rack_nodes.clear()
	_dwc_nodes.clear()
	_res_visuals.clear()
	_ch_visuals.clear()
	_led_visuals.clear()
	_bath_visuals.clear()
	_rack_sticky_notes.clear()
	_bath_sticky_notes.clear()
	_dwc_sticky_notes.clear()

	# 1. Build Racks (+ per-tier hand-drawn sticky notes aligned to whichever side the player plants from)
	for rack_id: String in sim.racks:
		_mount_rack_visual(rack_id)

	# 1B. Build Aerated DWC Buckets & Dual DWC Tubs (+ flat top-lid peach sticky note beside upper basket)
	for dwc_id: String in sim.dwc_units:
		_mount_dwc_visual(dwc_id)

	# 2. Build Reservoirs (either mounted on their rack's sump deck or standalone on the floor; skip DWC-backed ones)
	for res_id: String in sim.reservoirs:
		_mount_reservoir_visual(res_id)

	# 3. Build NFT Channels on Rack Tiers (3 parallel lanes per shelf: Rear, Center, Front; skip DWC sites)
	for ch_id: String in sim.channels:
		_mount_channel_visual(ch_id)

	# 4. Build Height-Adjustable LED Bars on Rack Tiers (skip DWC-integrated overhead LEDs)
	for led_id: String in sim.lights:
		_mount_led_visual(led_id)

	# 5. Build All Placed Mini-DWC Germination Trays (Prep Bench, Open Rack Tiers, or Floor Stands)
	for bath_id: String in sim.germination_baths:
		_mount_germination_bath_visual(bath_id)

	# 6. Auto-render tidy black silicone supply & gravity-return hoses from every channel to its assigned reservoir
	_rebuild_auto_hoses()
	_sync_all_visuals(0.0)


func _disable_shadow_recursive(node: Variant) -> void:
	if node == null or not (node is Node):
		return
	if node is GeometryInstance3D:
		(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in (node as Node).get_children():
		_disable_shadow_recursive(c)


func _rebuild_auto_hoses() -> void:
	## Route every NFT channel's gravity drain downcomer and pressurized feed riser cleanly
	## along the rear rack plane (z = -depth/2 + 0.06, well behind all lower channels, lettuce
	## canopies, and LED bars) down into the service zone below Tier 1 before turning into the sump.
	var feed_mat := factory.pbr_mat("rubber", Color(0.11, 0.12, 0.14))
	var drain_mat := factory.pbr_mat("hdpe", Color(0.32, 0.36, 0.40))
	var tee_mat := factory.pbr_mat("anodized_alu", Color(0.24, 0.27, 0.30))

	for ch_id: String in sim.channels:
		var ch: Dictionary = sim.channels[ch_id]
		var res_id := String(ch["reservoir_id"])
		if res_id == "" or not _ch_visuals.has(ch_id) or not _res_visuals.has(res_id):
			continue
		var rack_id := String(ch["rack_id"])
		if not sim.racks.has(rack_id) or not _rack_nodes.has(rack_id):
			continue
		var rk: Dictionary = sim.racks[rack_id]
		var res_data: Dictionary = sim.reservoirs[res_id]
		var rack_node: Node3D = _rack_nodes[rack_id]
		var res_root: Node3D = _res_visuals[res_id]["root"]
		var rack_xform := _node_world_xform(rack_node)
		var res_xform := _node_world_xform(res_root)

		var ti := clampi(int(ch["tier_idx"]), 0, rk["tier_heights"].size() - 1)
		var lane_idx := clampi(int(ch.get("lane_idx", 1)), 0, 2)
		var lane_z := float(ch.get("lane_z_m", 0.0))
		var tray_y := float(rk["tier_heights"][ti])
		var low_tier_y := float(rk["tier_heights"][0])
		var len_x := float(rk["width_m"]) - 0.14
		var rack_d := float(rk["depth_m"])
		# Rear manifold plane sits strictly behind Rear channel (-0.215 - 0.056 = -0.271) and inside rear rail
		var rear_z := -rack_d * 0.5 + 0.048
		var drain_x := -len_x * 0.5 + 0.03
		var feed_x := len_x * 0.5 - 0.02

		# Exact local outlet heights underneath the 1.4 deg sloped channel (clear below gully bottoms & above lower LED)
		var slope_dy := sin(deg_to_rad(1.4)) * (len_x * 0.5 - 0.03)
		var drain_y := tray_y - slope_dy - 0.088
		var feed_y := tray_y + slope_dy - 0.078

		# Service manifold plane sits safely below Tier 1 underside (0.76 - 0.04 = 0.72) and just above sump lid (~0.50)
		var service_y := minf(low_tier_y - 0.21, 0.55)
		var same_rack := String(res_data["rack_id"]) == rack_id
		var is_sump := float(res_data["capacity_l"]) >= 25.0
		var slot_idx := ti * 3 + lane_idx

		# --- 1. GRAVITY DRAIN DOWNCOMER ---
		# Jog under the shelf plane to rear_z, then drop vertically down the rear rack backplane with clean X staggering
		var manifold_x := drain_x - float(slot_idx) * 0.015
		var d_p0 := rack_xform * Vector3(drain_x, drain_y, lane_z)
		var d_p1 := rack_xform * Vector3(drain_x, drain_y, rear_z)
		var d_p2 := rack_xform * Vector3(manifold_x, drain_y, rear_z)
		var d_p3 := rack_xform * Vector3(manifold_x, service_y, rear_z)

		var drain_port_local := Vector3(-0.14 if is_sump else -0.02, 0.37 if is_sump else 0.36, -0.08 if is_sump else -0.03)
		var d_end := res_xform * drain_port_local
		var d_above_end := Vector3(d_end.x, maxf(d_end.y + 0.06, rack_xform.origin.y + service_y), d_end.z)

		var drain_pts: Array[Vector3] = [d_p0, d_p1]
		if slot_idx > 0:
			drain_pts.append(d_p2)
		drain_pts.append(d_p3)
		if same_rack:
			var d_rear_align := rack_xform * Vector3(-0.22 if is_sump else -0.10, service_y, rear_z)
			drain_pts.append(d_rear_align)
			drain_pts.append(d_above_end)
			drain_pts.append(d_end)
		else:
			# Cross-rack / standalone floor carboy: drop along rear of rack to low level, then route across floor
			var low_y := 0.14
			var d_floor := rack_xform * Vector3(manifold_x, low_y, rear_z)
			var d_res_low := Vector3(d_end.x, rack_xform.origin.y + low_y, d_end.z)
			drain_pts.append(d_floor)
			drain_pts.append(d_res_low)
			drain_pts.append(d_end)
		factory.add_curved_hose(_hose_root, drain_pts, 0.009, drain_mat)
		factory.add_cyl(_hose_root, 0.014, 0.014, 0.020, d_p2 if slot_idx > 0 else d_p1, tee_mat, Vector3.ZERO, 10)

		# --- 2. PRESSURIZED SUPPLY RISER HOSE ---
		var supply_x := feed_x + float(slot_idx) * 0.012
		var pump_out_local := Vector3(0.368 if is_sump else 0.148, 0.17, 0.0)
		var f_start := res_xform * pump_out_local
		var f_end := rack_xform * Vector3(feed_x, feed_y, lane_z)
		var f_rear_top := rack_xform * Vector3(supply_x, feed_y, rear_z)
		var f_rear_bot := rack_xform * Vector3(supply_x, 0.22, rear_z)

		var feed_pts: Array[Vector3] = [f_start]
		if same_rack:
			var f_pump_rear := rack_xform * Vector3(0.30 if is_sump else 0.10, 0.22, rear_z)
			feed_pts.append(Vector3(f_start.x, rack_xform.origin.y + 0.22, f_start.z))
			feed_pts.append(f_pump_rear)
			feed_pts.append(f_rear_bot)
			feed_pts.append(f_rear_top)
			if slot_idx > 0:
				feed_pts.append(rack_xform * Vector3(feed_x, feed_y, rear_z))
			feed_pts.append(f_end)
		else:
			var f_low := Vector3(f_start.x, rack_xform.origin.y + 0.12, f_start.z)
			var f_rack_low := rack_xform * Vector3(supply_x, 0.12, rear_z)
			feed_pts.append(f_low)
			feed_pts.append(f_rack_low)
			feed_pts.append(f_rear_top)
			if slot_idx > 0:
				feed_pts.append(rack_xform * Vector3(feed_x, feed_y, rear_z))
			feed_pts.append(f_end)
		factory.add_curved_hose(_hose_root, feed_pts, 0.006, feed_mat)


func _node_world_xform(n: Node3D) -> Transform3D:
	var xf := n.transform
	var p := n.get_parent()
	while p is Node3D and p != self:
		xf = (p as Node3D).transform * xf
		p = p.get_parent()
	return xf


# ==============================================================================
# REALTIME TICK & VISUAL SYNC
# ==============================================================================

func _is_camera_near(target_pos: Vector3, max_dist_sq: float) -> bool:
	var vp := get_viewport()
	if vp == null:
		return true
	var cam := vp.get_camera_3d()
	if cam == null or not is_instance_valid(cam):
		return true
	return cam.global_position.distance_squared_to(target_pos) <= max_dist_sq


func _process(delta: float) -> void:
	if sim == null:
		return
	if mars_clock == null or not is_instance_valid(mars_clock):
		sim.tick_realtime(delta)
	_sync_accum += delta
	_pc_sync_accum += delta
	var lab_ctr := _active_lab_center()
	var lab_dist_sq := _active_visual_dist_sq()
	if _sync_accum >= 0.12:
		var dt := _sync_accum
		_sync_accum = 0.0
		if _is_camera_near(lab_ctr, lab_dist_sq):
			_sync_all_visuals(dt)
			_lab_visuals_dirty = false
		else:
			_lab_visuals_dirty = true
	elif _lab_visuals_dirty and _is_camera_near(lab_ctr, lab_dist_sq):
		_lab_visuals_dirty = false
		_sync_all_visuals(0.0)
	elif not sim.plants.is_empty() and _is_camera_near(lab_ctr, lab_dist_sq):
		_update_plant_breathing_visuals()

	if not earth_tutorial_mode and not _crew_interactables_attached:
		attach_crew_npc_interactables()
		if not _orientation_signals_bound:
			_try_bind_orientation_signals()

	if build_mode:
		_update_build_ghost()


func _build_channel_breathing_env(ch_id: String, ch: Dictionary, vpd_kpa: float) -> Dictionary:
	var led: Dictionary = sim.get_light_for_channel(ch)
	var cycle_len_h := maxf(1.0, float(sim.world_sol_length_min) / 60.0) if sim.mars_clock_linked else 24.0
	var phase_off := float(led.get("phase_offset_h", 0.0))
	var cycle_hour: float
	if sim.mars_clock_linked:
		cycle_hour = fposmod((float(sim.world_minutes_in_sol) / 60.0) - 6.0 + phase_off, cycle_len_h)
	else:
		cycle_hour = fposmod(float(sim.sim_hours) + phase_off, 24.0)
	var light_en := (not led.is_empty()) and bool(led.get("enabled", false)) and float(led.get("dimmer_pct", 0.0)) > 0.1
	var photo_h := float(led.get("photoperiod_h", 16.0)) if not led.is_empty() else 0.0
	var dim_frac := clampf(float(led.get("dimmer_pct", 0.0)) / 100.0, 0.0, 1.0) if light_en else 0.0
	var base_seed := float(abs(ch_id.hash()) % 997) * 0.13
	return {
		"sim_hours": float(sim.sim_hours),
		"cycle_hour": cycle_hour,
		"cycle_len_h": cycle_len_h,
		"photoperiod_h": photo_h,
		"light_enabled": light_en,
		"light_dimmer_frac": dim_frac,
		"vpd_kpa": vpd_kpa,
		"root_wetness": clampf(float(ch.get("root_wetness", 1.0)), 0.0, 1.0),
		"site_seed": base_seed,
	}


func _update_plant_breathing_visuals() -> void:
	## Smooth per-frame circadian nyctinasty, transpiration turgor & circumnutation animation
	## so plants breathe organically at full framerate across Normal, Fast, Sky Watch & Ultra speeds.
	if sim == null or factory == null or _ch_visuals.is_empty():
		return
	var vpd_kpa := float(sim.compute_vpd_kpa())
	for ch_id: String in _ch_visuals:
		if not sim.channels.has(ch_id):
			continue
		var ch: Dictionary = sim.channels[ch_id]
		var v: Dictionary = _ch_visuals[ch_id]
		var pnodes: Array = v["plant_nodes"]
		var pvis_arr: Array = v["plant_visuals"]
		var env: Dictionary = _build_channel_breathing_env(ch_id, ch, vpd_kpa)
		var base_seed := float(env["site_seed"])
		for i in range(mini(pnodes.size(), int(ch["site_count"]))):
			var pid := String(ch["site_plants"][i])
			if pid == "" or not sim.plants.has(pid):
				continue
			var pdata: Dictionary = sim.plants[pid]
			env["site_seed"] = base_seed + float(i) * 1.37
			factory.apply_plant_breathing(pnodes[i], pvis_arr[i], pdata, env)


func _sync_all_visuals(dt: float) -> void:
	_rotor_angle += dt * 4.5

	# 1. Sync Reservoirs (water sight-glass column, pump LED, peristaltic bank visibility & rotor spin, floating tag)
	for res_id: String in _res_visuals:
		if not sim.reservoirs.has(res_id):
			continue
		var r: Dictionary = sim.reservoirs[res_id]
		var v: Dictionary = _res_visuals[res_id]
		var frac := clampf(float(r["water_l"]) / maxf(float(r["capacity_l"]), 1.0), 0.0, 1.0)
		var wcol: MeshInstance3D = v["water_col"]
		var wcol_vis := frac > 0.01
		if wcol.visible != wcol_vis:
			wcol.visible = wcol_vis
		var turb := clampf(float(r.get("turbidity", 0.0)), 0.0, 1.0)
		var ppt_g := float(r.get("precipitate_g", 0.0))
		var nut_t := clampf(float(r["ec_ds_m"]) / 1.4, 0.0, 1.0)
		var base_col := Color(0.20, 0.66, 0.94).lerp(Color(0.24, 0.78, 0.62), nut_t)
		# Milky-white cloudiness when A+B concentrate precipitates CaSO4/Ca3(PO4)2
		var liq_col := base_col.lerp(Color(0.92, 0.94, 0.95), clampf(turb * 1.15, 0.0, 1.0))
		if wcol.visible:
			var h: float = maxf(0.015, float(v["sg_max_h"]) * frac)
			var wy: float = float(v["sg_base_y"]) + h * 0.5
			if absf(wcol.scale.y - frac) > 0.0005:
				wcol.scale = Vector3(1.0, frac, 1.0)
			if absf(wcol.position.y - wy) > 0.0005:
				wcol.position.y = wy
			var wmat: StandardMaterial3D = v["water_mat"]
			if wmat.albedo_color != liq_col:
				wmat.albedo_color = liq_col
				wmat.emission = liq_col
			var wem := lerpf(0.35, 0.55, turb)
			if absf(wmat.emission_energy_multiplier - wem) > 0.005:
				wmat.emission_energy_multiplier = wem

		# Visible chalky white sediment layer at bottom of sight glass & top inspection window
		if v.has("sediment_col") and v["sediment_col"] != null:
			var scol: MeshInstance3D = v["sediment_col"]
			var sed_frac := clampf(ppt_g / 6.0, 0.0, 1.0)
			var scol_vis := ppt_g >= 0.08
			if scol.visible != scol_vis:
				scol.visible = scol_vis
			if scol.visible:
				var sf := maxf(0.18, sed_frac)
				var sh := maxf(0.012, float(v["sg_max_h"]) * 0.35 * sf)
				var sy := float(v["sg_base_y"]) + sh * 0.5
				if absf(scol.scale.y - sf) > 0.0005:
					scol.scale = Vector3(1.0, sf, 1.0)
				if absf(scol.position.y - sy) > 0.0005:
					scol.position.y = sy
		if v.has("lid_window_mat") and v["lid_window_mat"] != null:
			var lwmat: StandardMaterial3D = v["lid_window_mat"]
			lwmat.albedo_color = liq_col if frac > 0.01 else Color(0.14, 0.17, 0.20)
			lwmat.emission = lwmat.albedo_color
			lwmat.emission_energy_multiplier = lerpf(0.22, 0.50, turb) if frac > 0.01 else 0.02
		if v.has("lid_sediment_mesh") and v["lid_sediment_mesh"] != null:
			(v["lid_sediment_mesh"] as MeshInstance3D).visible = ppt_g >= 0.45

		var pled_mat: StandardMaterial3D = v["pump_led_mat"]
		var pcol := Color(0.95, 0.22, 0.16)
		if bool(r["pump_fault"]):
			pcol = Color(1.0, 0.15, 0.10)
		elif bool(r["pump_on"]):
			pcol = Color(0.24, 0.95, 0.45)
		pled_mat.albedo_color = pcol
		pled_mat.emission = pcol

		var proot: Node3D = v["peri_root"]
		proot.visible = bool(r["peristaltic_installed"])
		if proot.visible:
			var peri_on := bool(r["peristaltic_enabled"]) and float(r["peristaltic_tube_wear"]) < 100.0
			var head_active: Array = r.get("peristaltic_head_active", [false, false, false, false])
			var any_active := false
			var rotors: Array = v["peri_rotors"]
			for hi in range(mini(rotors.size(), head_active.size())):
				if peri_on and bool(head_active[hi]):
					(rotors[hi] as Node3D).rotation.z = _rotor_angle
					any_active = true
			var plmat: StandardMaterial3D = v["peri_led_mat"]
			var p_led_col := Color(0.24, 0.95, 0.55) if any_active else (Color(0.20, 0.62, 0.85) if peri_on else Color(0.88, 0.64, 0.18))
			plmat.albedo_color = p_led_col
			plmat.emission = p_led_col

	# 2. Sync LED Bars (real vertical height, dynamic suspension cables, dimmer glow, photoperiod on/off)
	for led_id: String in _led_visuals:
		if not sim.lights.has(led_id):
			continue
		var l: Dictionary = sim.lights[led_id]
		var v: Dictionary = _led_visuals[led_id]
		var bar_node: Node3D = v["bar_node"]
		var h: float = float(l["height_above_tray_m"])
		var max_h: float = maxf(0.20, float(v["gantry_y"]) - 0.06)
		var bar_y: float = clampf(h, 0.18, max_h)
		if absf(bar_node.position.y - bar_y) > 0.0005:
			bar_node.position.y = bar_y

		# Stretch vertical suspension cables cleanly from gantry down to bar top (only rebuild mesh if height changed!)
		var cable_len := maxf(0.02, float(v["gantry_y"]) - (bar_y + 0.03))
		var cable_y := bar_y + 0.03 + cable_len * 0.5
		for cmi: MeshInstance3D in v["cables"]:
			var cm := cmi.mesh as CylinderMesh
			if cm != null and absf(cm.height - cable_len) > 0.0005:
				cm.height = cable_len
			if absf(cmi.position.y - cable_y) > 0.0005:
				cmi.position.y = cable_y

		var is_on := sim.is_light_on_now(l)
		var dim := (float(l["dimmer_pct"]) / 100.0) if is_on else 0.0
		var dmat: StandardMaterial3D = v["diode_mat"]
		if dmat.emission_enabled != is_on:
			dmat.emission_enabled = is_on
		var target_em := 0.4 + dim * 2.6
		if absf(dmat.emission_energy_multiplier - target_em) > 0.005:
			dmat.emission_energy_multiplier = target_em
		var target_dcol := Color(1.0, 0.92, 0.86) if is_on else Color(0.32, 0.34, 0.36)
		if dmat.albedo_color != target_dcol:
			dmat.albedo_color = target_dcol
		for spot: SpotLight3D in v["spots"]:
			if spot.visible != is_on:
				spot.visible = is_on
			var spot_en := dim * 0.88
			if absf(spot.light_energy - spot_en) > 0.005:
				spot.light_energy = spot_en
		if v.has("driver_led_mat"):
			var drv_mat: StandardMaterial3D = v["driver_led_mat"]
			var dcol := Color(0.26, 0.96, 0.52) if is_on else Color(0.88, 0.52, 0.18)
			drv_mat.albedo_color = dcol
			drv_mat.emission = dcol

	# 3. Sync Every Living Plant Mesh (growth, chlorosis/deficiency, circadian breathing) & NFT Flow Indicator
	var vpd_kpa_now := float(sim.compute_vpd_kpa())
	for ch_id: String in _ch_visuals:
		if not sim.channels.has(ch_id):
			continue
		var ch: Dictionary = sim.channels[ch_id]
		var v: Dictionary = _ch_visuals[ch_id]
		if v.has("flow_led_mat"):
			var fmat: StandardMaterial3D = v["flow_led_mat"]
			var wet := float(ch["root_wetness"])
			var fcol := Color(0.20, 0.88, 1.0) if wet >= 0.50 else (Color(0.95, 0.65, 0.18) if wet >= 0.15 else Color(0.68, 0.20, 0.16))
			fmat.albedo_color = fcol
			fmat.emission = fcol
			fmat.emission_energy_multiplier = 1.6 if wet >= 0.50 else 0.7
		var pnodes: Array = v["plant_nodes"]
		var pvis_arr: Array = v["plant_visuals"]
		var env: Dictionary = _build_channel_breathing_env(ch_id, ch, vpd_kpa_now)
		var base_seed := float(env["site_seed"])
		for i in range(mini(pnodes.size(), int(ch["site_count"]))):
			var pid := String(ch["site_plants"][i])
			var pdata: Dictionary = sim.plants[pid] if (pid != "" and sim.plants.has(pid)) else {}
			env["site_seed"] = base_seed + float(i) * 1.37
			factory.update_plant_visual(pnodes[i], pvis_arr[i], pdata, env)

	# 4. Sync All Placed Mini-DWC Germination Trays (independent water, air bubbles, LEDs, 15 plugs)
	_bubble_phase += dt * 3.2
	for bath_id: String in _bath_visuals:
		if not sim.germination_baths.has(bath_id):
			continue
		var bvis: Dictionary = _bath_visuals[bath_id]
		var gb: Dictionary = sim.germination_baths[bath_id]
		var wfrac := clampf(float(gb.get("water_l", 0.0)) / maxf(float(gb.get("capacity_l", 4.0)), 1.0), 0.0, 1.0)
		var wmesh: MeshInstance3D = bvis["water_mesh"]
		var wmesh_vis := wfrac > 0.02
		if wmesh.visible != wmesh_vis:
			wmesh.visible = wmesh_vis
		if wmesh.visible:
			var wh := maxf(0.008, float(bvis["water_max_h"]) * wfrac)
			var wy := 0.008 + wh * 0.5
			if absf(wmesh.scale.y - wfrac) > 0.0005:
				wmesh.scale = Vector3(1.0, wfrac, 1.0)
			if absf(wmesh.position.y - wy) > 0.0005:
				wmesh.position.y = wy

		var air_on := bool(gb.get("aerator_on", false))
		var light_on := bool(gb.get("light_on", false))
		var air_led: StandardMaterial3D = bvis["air_led_mat"]
		var acol := Color(0.24, 0.95, 0.52) if air_on else Color(0.75, 0.22, 0.16)
		if air_led.albedo_color != acol:
			air_led.albedo_color = acol
			air_led.emission = acol
		var aem := 1.6 if air_on else 0.45
		if absf(air_led.emission_energy_multiplier - aem) > 0.005:
			air_led.emission_energy_multiplier = aem

		var lmat: StandardMaterial3D = bvis["light_mat"]
		var lem := 2.0 if light_on else 0.04
		if absf(lmat.emission_energy_multiplier - lem) > 0.005:
			lmat.emission_energy_multiplier = lem
		var lcol := Color(1.0, 0.96, 0.90) if light_on else Color(0.32, 0.34, 0.36)
		if lmat.albedo_color != lcol:
			lmat.albedo_color = lcol

		var bubbling := air_on and float(gb.get("water_l", 0.0)) >= 0.45
		var bubbles: Array = bvis["bubbles"]
		for bi in range(bubbles.size()):
			var bm: MeshInstance3D = bubbles[bi]
			if bm.visible != bubbling:
				bm.visible = bubbling
			if bubbling:
				var cyc := fposmod(_bubble_phase + float(bi) * 0.37, 1.0)
				bm.position.y = 0.022 + cyc * maxf(0.015, float(bvis["water_max_h"]) * wfrac - 0.018)

		var slot_nodes: Array = bvis["slots"]
		var slots: Array = gb.get("slots", [])
		for si in range(mini(slot_nodes.size(), slots.size())):
			var sn: Dictionary = slot_nodes[si]
			var sd: Dictionary = slots[si]
			var st := String(sd.get("state", "empty"))
			if st != "empty" and factory != null:
				factory.ensure_bath_slot_visuals(sn, st)
			var plug_n: Node3D = sn.get("plug", null) as Node3D
			var plug_vis := st != "empty"
			if plug_n != null:
				if plug_n.visible != plug_vis:
					plug_n.visible = plug_vis
				if plug_vis:
					HydroMeshFactoryScript.update_bath_slot_plug_material(sn, sd)
			var dseed: Node3D = sn.get("dormant_seed", null) as Node3D
			if dseed != null:
				var dseed_vis := (st == "dormant")
				if dseed.visible != dseed_vis:
					dseed.visible = dseed_vis
			var srig: Dictionary = sn.get("sprout_rig", {}) as Dictionary
			if not srig.is_empty() and factory != null:
				factory.update_hero_sprout_rig(srig, sd)
			else:
				var sp: Node3D = sn.get("sprout", null) as Node3D
				if sp != null:
					var sp_vis := st in ["sprouting", "rooted"]
					if sp.visible != sp_vis:
						sp.visible = sp_vis
			var roots_n: Node3D = sn.get("roots", null) as Node3D
			if roots_n != null:
				var roots_vis := st == "rooted"
				if roots_n.visible != roots_vis:
					roots_n.visible = roots_vis

	# 5. Sync Benchtop Steam Autoclave (live analog Bourdon pressure needle, cycle LED & locked handwheel)
	if not _autoclave_visuals.is_empty():
		var ac: Dictionary = sim.autoclave
		var psi := clampf(float(ac.get("pressure_psi", 0.0)), 0.0, 18.0)
		var needle: Node3D = _autoclave_visuals["needle"]
		# Sweep clockwise from +120 deg (0 psi, left stop) to -110 deg (15+ psi, red zone)
		var target_needle_z := lerpf(120.0, -110.0, clampf(psi / 16.0, 0.0, 1.0))
		if absf(needle.rotation_degrees.z - target_needle_z) > 0.05:
			needle.rotation_degrees.z = target_needle_z
		var hw: Node3D = _autoclave_visuals["handwheel"]
		var target_hw_z := 45.0 if bool(ac.get("door_locked", false)) else 0.0
		if absf(hw.rotation_degrees.z - target_hw_z) > 0.05:
			hw.rotation_degrees.z = lerpf(hw.rotation_degrees.z, target_hw_z, clampf(dt * 6.0, 0.0, 1.0))
		var lmat_ac: StandardMaterial3D = _autoclave_visuals["led_mat"]
		var ac_st := String(ac.get("state", "idle"))
		var ac_col := Color(0.24, 0.62, 0.92)
		var ac_en := 0.75
		match ac_st:
			"heating":
				ac_col = Color(0.96, 0.66, 0.16)
				ac_en = 1.8
			"sterilizing":
				ac_col = Color(0.96, 0.24, 0.14)
				ac_en = 2.2
			"venting":
				ac_col = Color(0.94, 0.78, 0.20)
				ac_en = 1.6
			"complete":
				ac_col = Color(0.24, 0.94, 0.48)
				ac_en = 2.0
		if lmat_ac.albedo_color != ac_col:
			lmat_ac.albedo_color = ac_col
			lmat_ac.emission = ac_col
		if absf(lmat_ac.emission_energy_multiplier - ac_en) > 0.005:
			lmat_ac.emission_energy_multiplier = ac_en

	# 6. Sync Dynamic 30-Pack Rockwool Tray Stack on Prep Bench (rebuilds only when sterile plug count changes)
	_sync_rockwool_pack_stack(false)

	# 6B. Sync Hand-Drawn 3D Sticky Notes on NFT Rack Tiers, Germination Trays & DWC Bucket Lids (O(1) cached!)
	_sync_sticky_notes()

	# 7. Sync Live 24" Desk PC Screen (re-renders SubViewport only when text changes!)
	_sync_pc_screen(false)


func compute_rack_player_side(rack_id: String) -> int:
	## Determine which side (+1 = front +Z, -1 = rear -Z) of a rack the active camera is standing on
	## so hand-drawn tier sticky notes stick to the exact side the player planted from!
	if not _rack_nodes.has(rack_id):
		return 1
	var rnode: Node3D = _rack_nodes[rack_id]
	if rnode == null or not is_instance_valid(rnode) or not rnode.is_inside_tree():
		return 1
	var vp := get_viewport()
	if vp == null:
		return 1
	var cam := vp.get_camera_3d()
	if cam == null or not is_instance_valid(cam):
		return 1
	var local_cam := rnode.to_local(cam.global_position)
	return 1 if local_cam.z >= 0.0 else -1


func _format_sticky_crop_header(crops: Dictionary, fallback: String = "") -> String:
	if crops.is_empty():
		return fallback
	if crops.size() > 1:
		return "MIXED"
	var ck := String(crops.keys()[0]).to_lower()
	match ck:
		"lettuce":
			return "LETTUCE"
		"tomato":
			return "TOMATO"
		"potato":
			return "POTATO"
	return ck.to_upper()


func _format_sticky_date(sol_num: int, date_str: String) -> String:
	var clean_d := date_str.strip_edges()
	if sol_num <= 0 and clean_d == "":
		return ""
	var s_n := maxi(1, sol_num)
	if clean_d == "" or clean_d.to_lower() == ("sol %d" % s_n):
		return "SOL %d" % s_n
	return "SOL %d · %s" % [s_n, clean_d.to_upper()]


func _sync_sticky_notes() -> void:
	if sim == null:
		return
	# 1. NFT Rack Tier Sticky Notes (yellow, aligned to player's planting side +Z / -Z on the tier rail)
	for rack_id: String in _rack_sticky_notes:
		if not sim.racks.has(rack_id):
			continue
		var rk: Dictionary = sim.racks[rack_id]
		var w := float(rk.get("width_m", 1.50))
		var d := float(rk.get("depth_m", 0.76))
		var tier_hs: Array = rk.get("tier_heights", [0.76])
		var notes_arr: Array = _rack_sticky_notes[rack_id]
		for ti in range(notes_arr.size()):
			var sn: Node3D = notes_arr[ti]
			if sn == null or not is_instance_valid(sn):
				continue
			var summ: Dictionary = sim.get_rack_crop_summary(rack_id, ti)
			var occ := int(summ.get("occupied", 0))
			if occ <= 0:
				HydroMeshFactoryScript.update_sticky_note_node(sn, "", "")
				continue
			var side := int(summ.get("note_side", 1))
			var th := float(tier_hs[ti]) if ti < tier_hs.size() else 0.76
			var note_x := maxf(0.20, w * 0.5 - 0.16)
			var note_y := th - 0.068
			var note_z := d * 0.5 - 0.007 # 8 mm proud of outer horizontal frame rail (z = d/2 - 0.015)
			if side >= 0:
				sn.position = Vector3(note_x, note_y, note_z)
				sn.rotation = Vector3.ZERO
			else:
				sn.position = Vector3(-note_x, note_y, -note_z)
				sn.rotation = Vector3(0.0, PI, 0.0)
			var crops: Dictionary = summ.get("crops", {})
			var hdr := _format_sticky_crop_header(crops, "RACK")
			var dt_txt := _format_sticky_date(int(summ.get("started_sol", 0)), String(summ.get("started_date", "")))
			var sub_txt := "%d SITES" % occ
			if hdr == "TOMATO":
				var max_flush := 1
				for cid in sim.get_rack_channels(rack_id, ti):
					for pid: String in sim.channels[cid]["site_plants"]:
						if pid != "" and sim.plants.has(pid):
							var pl: Dictionary = sim.plants[pid]
							if String(pl.get("crop_key", "")) == "tomato":
								var fl := mini(HydroSimScript.TOMATO_MAX_FLUSHES, int(pl.get("harvest_count", 0)) + 1)
								max_flush = maxi(max_flush, fl)
				sub_txt = "FLUSH #%d" % max_flush
			HydroMeshFactoryScript.update_sticky_note_node(sn, hdr, dt_txt, sub_txt, "yellow", "%s_t%d" % [rack_id, ti])

	# 2. Mini-DWC Germination Tray Sticky Notes (mint, stuck on front rim tilted 15 deg upward)
	for bath_id: String in _bath_sticky_notes:
		var sn: Node3D = _bath_sticky_notes[bath_id]
		if sn == null or not is_instance_valid(sn) or not sim.germination_baths.has(bath_id):
			continue
		var gb: Dictionary = sim.germination_baths[bath_id]
		var slots: Array = gb.get("slots", [])
		var occ := 0
		var crops := {}
		for s in slots:
			if String(s.get("state", "empty")) != "empty":
				occ += 1
				var ck := String(s.get("crop_key", "lettuce"))
				crops[ck] = int(crops.get(ck, 0)) + 1
		if occ <= 0:
			HydroMeshFactoryScript.update_sticky_note_node(sn, "", "")
			continue
		var hdr := _format_sticky_crop_header(crops, "TRAY")
		var dt_txt := _format_sticky_date(int(gb.get("started_sol", 0)), String(gb.get("started_date", "")))
		var sub_txt := "%d PLUG%s" % [occ, "S" if occ != 1 else ""]
		HydroMeshFactoryScript.update_sticky_note_node(sn, hdr, dt_txt, sub_txt, "mint", bath_id)

	# 3. 20L / 40L DWC Bucket Lid Sticky Notes (peach, flat on top of bucket lid beside basket)
	for dwc_id: String in _dwc_sticky_notes:
		var sn: Node3D = _dwc_sticky_notes[dwc_id]
		if sn == null or not is_instance_valid(sn) or not sim.dwc_units.has(dwc_id):
			continue
		var u: Dictionary = sim.dwc_units[dwc_id]
		var ch_id := String(u.get("channel_id", ""))
		if not sim.channels.has(ch_id):
			HydroMeshFactoryScript.update_sticky_note_node(sn, "", "")
			continue
		var ch: Dictionary = sim.channels[ch_id]
		var occ := 0
		var crops := {}
		var max_flush := 1
		for pid: String in ch.get("site_plants", []):
			if pid != "" and sim.plants.has(pid):
				occ += 1
				var pl: Dictionary = sim.plants[pid]
				var ck := String(pl.get("crop_key", "lettuce"))
				crops[ck] = int(crops.get(ck, 0)) + 1
				if ck == "tomato":
					max_flush = maxi(max_flush, mini(HydroSimScript.TOMATO_MAX_FLUSHES, int(pl.get("harvest_count", 0)) + 1))
		if occ <= 0:
			HydroMeshFactoryScript.update_sticky_note_node(sn, "", "")
			continue
		var hdr := _format_sticky_crop_header(crops, "DWC")
		var dt_txt := _format_sticky_date(int(u.get("started_sol", 0)), String(u.get("started_date", "")))
		var is_dual := String(u.get("type", "dwc_20l")) == "dwc_40l"
		var sub_txt := ("FLUSH #%d" % max_flush) if hdr == "TOMATO" else ("DWC 40L" if is_dual else "DWC 20L")
		HydroMeshFactoryScript.update_sticky_note_node(sn, hdr, dt_txt, sub_txt, "peach", dwc_id)


func _sync_rockwool_pack_stack(force: bool = false) -> void:
	if _rockwool_stack_root == null or not is_instance_valid(_rockwool_stack_root) or sim == null:
		return
	var cur_plugs := maxi(0, int(sim.sterile_rockwool_plugs))
	var use_basalt := bool(sim.use_basalt_plugs) and int(sim.basalt_wool_plugs) > 0
	if not force and cur_plugs == _last_rendered_sterile_plugs and use_basalt == _last_rendered_use_basalt:
		return
	_last_rendered_sterile_plugs = cur_plugs
	_last_rendered_use_basalt = use_basalt
	for c in _rockwool_stack_root.get_children():
		_rockwool_stack_root.remove_child(c)
		c.queue_free()
	var stack_mesh := HydroMeshFactoryScript.build_rockwool_pack_stack(cur_plugs, use_basalt)
	_rockwool_stack_root.add_child(stack_mesh)


func _sync_pc_screen(force: bool = false) -> void:
	if _pc_visuals.is_empty() or hud == null or sim == null:
		return
	if not force:
		var bench_pos := PREP_BENCH_POS
		if earth_tutorial_mode and _pc_visuals.has("root") and _pc_visuals["root"] is Node3D:
			bench_pos = (_pc_visuals["root"] as Node3D).global_position + Vector3(0.0, 1.0, 0.0)
		var pc_dist_sq := EARTH_VISUAL_ACTIVE_DIST_SQ if earth_tutorial_mode else PC_SCREEN_ACTIVE_DIST_SQ
		if not _is_camera_near(bench_pos, pc_dist_sq):
			_pc_screen_dirty = true
			return
		# Cap live 24" desk monitor SubViewport redraws to <= 2 Hz even under 20x/60x time warp
		if not _pc_screen_dirty and _pc_sync_accum < 0.50:
			return
	_pc_sync_accum = 0.0
	_pc_screen_dirty = false
	var snap: Dictionary = hud.get_pc_screen_state() if hud.has_method("get_pc_screen_state") else hud.get_last_viewed_summary()
	if snap.is_empty():
		return
	var sig := "%s|%s|%s|%s|%s|%s" % [
		String(snap.get("header", "")),
		String(snap.get("badge", "")),
		String(snap.get("tabs", "")),
		String(snap.get("title", "")),
		String(snap.get("subtitle", "")),
		String(snap.get("body", "")),
	]
	if not force and sig == _last_pc_signature:
		return
	_last_pc_signature = sig
	(_pc_visuals["pc_header_lbl"] as Label).text = String(snap.get("header", ""))
	(_pc_visuals["pc_badge_lbl"] as Label).text = String(snap.get("badge", ""))
	if _pc_visuals.has("pc_tabs_lbl") and _pc_visuals["pc_tabs_lbl"] != null:
		(_pc_visuals["pc_tabs_lbl"] as Label).text = String(snap.get("tabs", ""))
	(_pc_visuals["pc_title_lbl"] as Label).text = String(snap.get("title", ""))
	(_pc_visuals["pc_sub_lbl"] as Label).text = String(snap.get("subtitle", ""))
	(_pc_visuals["pc_body_lbl"] as Label).text = String(snap.get("body", ""))
	(_pc_visuals["pc_footer_lbl"] as Label).text = String(snap.get("footer", ""))
	var vp: SubViewport = _pc_visuals["pc_viewport"]
	if vp != null:
		vp.render_target_update_mode = SubViewport.UPDATE_ONCE


# ==============================================================================
# FIRST-PERSON PROMPTS & INTERACTIONS (CONCISE OBJECT NAMES · ZERO MAGIC)
# ==============================================================================

func _get_prompt(kind: String, target_id: String, aux_index: int) -> String:
	match kind:
		"water_tap":
			return "Lab Utility Sink"
		"lab_pc":
			return "Lab Workstation PC"
		"ion_photometer":
			return "Ion Photometer"
		"dwc_unit":
			if sim.dwc_units.has(target_id):
				return String(sim.dwc_units[target_id]["label"])
		"germination_bath":
			if sim.germination_baths.has(target_id):
				return String(sim.germination_baths[target_id]["label"])
		"autoclave":
			return "Benchtop Steam Autoclave"
		"prep_bench":
			return "Agronomist Prep Bench"
		"reservoir":
			if sim.reservoirs.has(target_id):
				return String(sim.reservoirs[target_id]["label"])
		"site":
			if sim.channels.has(target_id):
				var ch_p: Dictionary = sim.channels[target_id]
				var rid_p := String(ch_p.get("rack_id", ""))
				if rid_p != "" and sim.racks.has(rid_p):
					var rk_p: Dictionary = sim.racks[rid_p]
					if int(rk_p.get("tiers", 1)) > 1:
						return "%s · Tier %d" % [String(rk_p["label"]), int(ch_p.get("tier_idx", 0)) + 1]
					return String(rk_p["label"])
				return "%s · Site #%d" % [String(ch_p["label"]), aux_index + 1]
		"light":
			if sim.lights.has(target_id):
				return String(sim.lights[target_id]["label"])
		"crew_npc":
			if sim != null and sim.economy != null and sim.economy.crew_state.has(target_id):
				var c_meta: Dictionary = sim.economy.crew_state[target_id]
				return "%s — %s · %s · [Click/F] Talk" % [
					String(c_meta.get("name", target_id.capitalize())),
					String(c_meta.get("hab", "")),
					String(c_meta.get("role", "Crew")),
				]
			return "%s · [Click/F] Talk" % target_id.capitalize()
		"rack":
			if sim.racks.has(target_id):
				return String(sim.racks[target_id]["label"])
	return "Inspect"


func _on_interact(kind: String, target_id: String, aux_index: int) -> void:
	if build_mode:
		return
	if kind == "crew_npc":
		open_npc_dialogue(target_id)
		return
	# Unify all 3 hex NFT rows on a rack into a single rack interaction so planting, harvesting & clearing take 1 click!
	if kind == "site" and sim.channels.has(target_id):
		var ch_i: Dictionary = sim.channels[target_id]
		var rid_i := String(ch_i.get("rack_id", ""))
		if rid_i != "" and sim.racks.has(rid_i):
			hud.open_station("rack", rid_i, -1)
			return
	hud.open_station(kind, target_id, aux_index)


# ==============================================================================
# FREE-FORM MODULAR BUILD MODE (B KEY)
# ==============================================================================

func set_build_mode(active: bool) -> void:
	build_mode = active
	if not active:
		_ghost_valid = false
		_ghost_block_reason = ""
		_ghost_target_label = ""
		_ghost_target_id = ""
	if _ghost_node != null:
		_ghost_node.visible = active
		if active:
			_ensure_ghost_mesh(build_tool, "floor")
	_last_build_bar_text = ""
	_update_build_bar_text()


func return_to_build_catalog() -> void:
	set_build_mode(false)
	if hud != null:
		hud.open_build_catalog()


func start_build_tool(tool_id: int) -> void:
	if hud != null and hud.is_build_catalog_open():
		hud.close_modal()
	build_tool = tool_id
	_ghost_built_key = ""
	_ghost_block_reason = ""
	_ghost_target_label = ""
	set_build_mode(true)


func _build_ghost_preview() -> void:
	_ghost_node = Node3D.new()
	_ghost_node.name = "BuildGhost"
	_ghost_node.visible = false
	add_child(_ghost_node)

	_ghost_content = Node3D.new()
	_ghost_content.name = "GhostContent"
	_ghost_node.add_child(_ghost_content)

	_ghost_mat = StandardMaterial3D.new()
	_ghost_mat.albedo_color = Color(0.24, 0.95, 0.56, 0.36)
	_ghost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ghost_mat.emission_enabled = true
	_ghost_mat.emission = Color(0.22, 0.92, 0.54)
	_ghost_mat.emission_energy_multiplier = 0.55
	_ghost_mat.cull_mode = BaseMaterial3D.CULL_DISABLED

	# Highlighted front-meter material (makes the bench sump / DWC sight-glass water meter side unmistakable!)
	_ghost_meter_mat = StandardMaterial3D.new()
	_ghost_meter_mat.albedo_color = Color(0.32, 0.92, 1.0, 0.78)
	_ghost_meter_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ghost_meter_mat.emission_enabled = true
	_ghost_meter_mat.emission = Color(0.32, 0.92, 1.0)
	_ghost_meter_mat.emission_energy_multiplier = 1.65


func _ghostify_subtree(node: Node) -> void:
	## Recursively strip physics colliders/lights from a real hardware mesh preview
	## and apply translucent holographic ghost materials (highlighting front water meters!).
	var children := node.get_children()
	for child in children:
		if child is CollisionObject3D or child is Light3D or child is SubViewport:
			child.queue_free()
			continue
		if child is Node3D and not (child as Node3D).visible:
			child.queue_free()
			continue
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if mi.has_meta("ghost_front_meter") and bool(mi.get_meta("ghost_front_meter")):
				mi.material_override = _ghost_meter_mat
			else:
				mi.material_override = _ghost_mat
		_ghostify_subtree(child)


func _ensure_ghost_mesh(tool_id: int, mount_kind: String = "floor") -> void:
	if _ghost_content == null:
		return
	var norm_mk := "rack_tier" if (tool_id == 7 and mount_kind == "rack_tier") else "floor"
	var key := "%d:%s" % [tool_id, norm_mk]
	if key == _ghost_built_key:
		return
	_ghost_built_key = key

	# Reuse cached ghost preview subtrees (0.005 ms instant toggle vs 5-50 ms rebuild on every switch!)
	for k: String in _ghost_cache:
		var cached_n: Node3D = _ghost_cache[k] as Node3D
		if cached_n != null and is_instance_valid(cached_n):
			cached_n.visible = (k == key)
	if _ghost_cache.has(key) and is_instance_valid(_ghost_cache[key]):
		return

	var holder := Node3D.new()
	holder.name = "Ghost_" + key.replace(":", "_")
	_ghost_content.add_child(holder)

	var dummy_cb := func(_a = null, _b = null, _c = null): return ""
	match tool_id:
		1:
			# Full 2-Tier NFT Rack + 30L Bench Sump (with front water sight-glass highlighted!) + Tier 1 channels & LED
			var rk := {"id": "ghost_rk", "width_m": 1.50, "depth_m": 0.76, "height_m": 2.08, "tier_heights": [0.76, 1.44]}
			var rnode := factory.build_rack_visual(holder, rk, dummy_cb, dummy_cb)
			var rvis := factory.build_reservoir_visual(rnode, {"id": "ghost_res", "capacity_l": 30.0, "rack_id": "ghost_rk", "peristaltic_installed": false}, dummy_cb, dummy_cb)
			(rvis["root"] as Node3D).position = Vector3(-0.08, 0.125, 0.0)
			for li in range(3):
				var ch_d := {"id": "ghost_ch_%d" % li, "site_count": 5, "site_x_offsets": sim.compute_hex_site_offsets(1.36, li)}
				var cvis := factory.build_channel_visual(rnode, ch_d, 1.50, dummy_cb, dummy_cb)
				(cvis["root"] as Node3D).position = Vector3(0.0, 0.76, sim.get_lane_z_offset(li))
			var lvis := factory.build_led_bar_visual(rnode, {"id": "ghost_led", "bar_length_m": 1.34, "bar_z_offsets": [-0.165, 0.165]}, 1.50, 0.62, dummy_cb, dummy_cb)
			(lvis["root"] as Node3D).position = Vector3(0.0, 0.76, 0.0)
			(lvis["bar_node"] as Node3D).position.y = 0.34
		2:
			# Full 1-Tier Trial Bench (5-4-5, 14 sites) + 20L Eco Sump (1.8 L/min · 9 W) + Tier 1 channels & LED
			var rk := {"id": "ghost_rk", "width_m": 1.50, "depth_m": 0.76, "height_m": 1.56, "tier_heights": [0.84]}
			var rnode := factory.build_rack_visual(holder, rk, dummy_cb, dummy_cb)
			var rvis := factory.build_reservoir_visual(rnode, {"id": "ghost_res", "capacity_l": 20.0, "rack_id": "ghost_rk", "peristaltic_installed": false}, dummy_cb, dummy_cb)
			(rvis["root"] as Node3D).position = Vector3(-0.08, 0.125, 0.0)
			for li in range(3):
				var ch_d := {"id": "ghost_ch_%d" % li, "site_count": 5, "site_x_offsets": sim.compute_hex_site_offsets(1.36, li)}
				var cvis := factory.build_channel_visual(rnode, ch_d, 1.50, dummy_cb, dummy_cb)
				(cvis["root"] as Node3D).position = Vector3(0.0, 0.84, sim.get_lane_z_offset(li))
			var lvis := factory.build_led_bar_visual(rnode, {"id": "ghost_led", "bar_length_m": 1.34, "bar_z_offsets": [-0.165, 0.165]}, 1.50, 0.67, dummy_cb, dummy_cb)
			(lvis["root"] as Node3D).position = Vector3(0.0, 0.84, 0.0)
			(lvis["bar_node"] as Node3D).position.y = 0.34
		3:
			factory.build_reservoir_visual(holder, {"id": "ghost_res", "capacity_l": 10.0, "rack_id": "", "peristaltic_installed": false}, dummy_cb, dummy_cb)
		7:
			factory.build_germination_bath_visual(holder, {"id": "ghost_bath", "mount_kind": norm_mk}, dummy_cb, dummy_cb)
		8:
			var du := {"id": "ghost_dwc", "type": "dwc_20l", "reservoir_id": "gr", "channel_id": "gc", "light_id": "gl"}
			var dr := {"id": "gr", "capacity_l": 20.0, "peristaltic_installed": false}
			var dc := {"id": "gc", "site_x_offsets": [0.0]}
			var dl := {"id": "gl", "bar_length_m": 0.40, "bar_z_offsets": [0.0]}
			var dvis := factory.build_dwc_bucket_visual(holder, du, dr, dc, dl, dummy_cb, dummy_cb)
			((dvis["led_vis"] as Dictionary)["bar_node"] as Node3D).position.y = 0.42
		10:
			var du := {"id": "ghost_dwc40", "type": "dwc_40l", "reservoir_id": "gr", "channel_id": "gc", "light_id": "gl"}
			var dr := {"id": "gr", "capacity_l": 40.0, "peristaltic_installed": false}
			var dc := {"id": "gc", "site_x_offsets": [-0.21, 0.21]}
			var dl := {"id": "gl", "bar_length_m": 0.84, "bar_z_offsets": [0.0]}
			var dvis := factory.build_dwc_bucket_visual(holder, du, dr, dc, dl, dummy_cb, dummy_cb)
			((dvis["led_vis"] as Dictionary)["bar_node"] as Node3D).position.y = 0.42
		11:
			# Nadya's CNC 3-Tier Fixed-Height Stacked LED NFT Rack (45 slots, 45L sump, 3 fixed LEDs)
			var rk3 := {"id": "ghost_rk3", "type": "nft_3tier", "tiers": 3, "width_m": 1.50, "depth_m": 0.76, "height_m": 2.18, "tier_heights": [0.58, 1.12, 1.66]}
			var rnode3 := factory.build_rack_visual(holder, rk3, dummy_cb, dummy_cb)
			var rvis3 := factory.build_reservoir_visual(rnode3, {"id": "ghost_res45", "capacity_l": 45.0, "rack_id": "ghost_rk3", "peristaltic_installed": false}, dummy_cb, dummy_cb)
			(rvis3["root"] as Node3D).position = Vector3(-0.08, 0.125, 0.0)
			for ti3 in range(3):
				var ty3 := float(rk3["tier_heights"][ti3])
				for li3 in range(3):
					var ch3 := {"id": "ghost_ch3_%d_%d" % [ti3, li3], "site_count": 5, "site_x_offsets": sim.compute_hex_site_offsets(1.36, li3)}
					var cvis3 := factory.build_channel_visual(rnode3, ch3, 1.50, dummy_cb, dummy_cb)
					(cvis3["root"] as Node3D).position = Vector3(0.0, ty3, sim.get_lane_z_offset(li3))
				var g_h3 := (float(rk3["tier_heights"][ti3 + 1]) - 0.06 - ty3) if ti3 < 2 else (2.18 - 0.05 - ty3)
				var lvis3 := factory.build_led_bar_visual(rnode3, {"id": "ghost_led3_%d" % ti3, "bar_length_m": 1.34, "bar_z_offsets": [-0.165, 0.165], "fixed_height": true}, 1.50, g_h3, dummy_cb, dummy_cb)
				(lvis3["root"] as Node3D).position = Vector3(0.0, ty3, 0.0)
				(lvis3["bar_node"] as Node3D).position.y = 0.30
	_ghostify_subtree(holder)
	_ghost_cache[key] = holder


func _update_build_bar_text() -> void:
	var names := {
		1: "2-Tier NFT Rack + 30L Sump · 3.6 L/min, 18 W (Bright Cyan = Front Water Meter)",
		2: "1-Tier NFT Bench + 20L Eco Sump · 1.8 L/min, 9 W (Bright Cyan = Front Water Meter)",
		11: "Nadya 3-Tier Stacked NFT Rack · 45 Sites · 45L Sump · Fixed LEDs",
		3: "Standalone 10L Carboy Loop",
		4: "Mount NFT Channel (Aim at Rack)",
		5: "Hang Dual Linear LED Rig (Aim at Rack)",
		6: "Bolt 4-Head Peristaltic Doser (Aim at Rack, Sump, or DWC)",
		7: "15-Cell Mini-DWC Germination Tray (Open Rack Tier or Floor Stand)",
		8: "20L Aerated DWC Bucket + Overhead LED",
		10: "40L Dual-Site DWC Tub + Overhead LED",
		9: "Remove / Decommission Hardware (Aim at Module)",
	}
	var snap_txt := "SNAP 0.1m" if build_snap else "FREE-FORM"
	var line1 := "PLACING [%s]: %s" % [snap_txt, names.get(build_tool, "")]
	if not _ghost_valid and _ghost_block_reason != "":
		line1 += "   |   BLOCKED: %s" % _ghost_block_reason
	elif _ghost_valid and _ghost_target_label != "":
		line1 += "   |   %s" % _ghost_target_label
	var txt := "%s\n[Left-Click] Place  ·  [R] Rotate 90°  ·  [G] Snap  ·  [Right-Click] Build Menu  ·  [Esc / B] Exit" % line1
	if txt != _last_build_bar_text or not build_mode:
		_last_build_bar_text = txt
		hud.set_build_bar(build_mode, txt)


func handle_build_key(keycode: int) -> bool:
	if keycode == KEY_B:
		if build_mode:
			set_build_mode(false)
			return true
		if is_modal_open():
			hud.close_modal()
		else:
			hud.open_build_catalog()
		return true
	if keycode == KEY_TAB:
		if build_mode:
			set_build_mode(false)
		if is_modal_open():
			hud.close_modal()
		else:
			hud.open_station("lab_control")
		return true
	if keycode == KEY_T and not is_modal_open():
		bunk_skip_sols_synced(1.0)
		return true

	if not build_mode:
		return false

	match keycode:
		KEY_R: build_yaw = wrapf(build_yaw + PI * 0.5, -PI, PI); return true
		KEY_G: build_snap = not build_snap; _update_build_bar_text(); return true
		KEY_ESCAPE: set_build_mode(false); return true
	return false


func _is_bench_tray_slot_free() -> bool:
	for bid: String in sim.germination_baths:
		if String(sim.germination_baths[bid].get("mount_kind", "")) == "bench":
			return false
	return true


func _find_open_rack_tray_slot(rack_id: String) -> Dictionary:
	if not sim.racks.has(rack_id):
		return {}
	var rk: Dictionary = sim.racks[rack_id]
	var tiers := int(rk["tiers"])
	var tier_heights: Array = rk["tier_heights"]
	# Up to 3 germination trays side-by-side on any rack tier that has no NFT channels
	var x_slots := [-0.44, 0.0, 0.44]
	for ti in range(tiers):
		var has_ch := false
		for cid: String in sim.channels:
			var ch: Dictionary = sim.channels[cid]
			if ch["rack_id"] == rack_id and int(ch["tier_idx"]) == ti:
				has_ch = true
				break
		if has_ch:
			continue
		for sx in x_slots:
			var taken := false
			for bid: String in sim.germination_baths:
				var gb: Dictionary = sim.germination_baths[bid]
				if String(gb.get("mount_kind", "")) == "rack_tier" and String(gb.get("parent_id", "")) == rack_id and int(gb.get("tier_idx", -1)) == ti:
					if absf(float((gb["pos"] as Vector3).x) - sx) < 0.22:
						taken = true
						break
			if not taken:
				var local_p := Vector3(sx, float(tier_heights[ti]) + 0.015, 0.0)
				return {"tier_idx": ti, "local_pos": local_p}
	return {}


func _boxes_overlap(ax0: float, ax1: float, az0: float, az1: float, bx0: float, bx1: float, bz0: float, bz1: float) -> bool:
	return ax0 < bx1 and ax1 > bx0 and az0 < bz1 and az1 > bz0


func _floor_pos_clear_for_footprint(hit_p: Vector3, half_x: float, half_z: float) -> Dictionary:
	var x0 := hit_p.x - half_x
	var x1 := hit_p.x + half_x
	var z0 := hit_p.z - half_z
	var z1 := hit_p.z + half_z

	var bx0 := EARTH_LAB_X0 if earth_tutorial_mode else LAB_X0
	var bx1 := EARTH_LAB_X1 if earth_tutorial_mode else LAB_X1
	var bz0 := EARTH_LAB_Z0 if earth_tutorial_mode else LAB_Z0
	var bz1 := EARTH_LAB_Z1 if earth_tutorial_mode else LAB_Z1

	if x0 < bx0:
		return {"ok": false, "reason": "Too close to West lab wall"}
	if x1 > bx1:
		return {"ok": false, "reason": "Too close to East lab wall"}
	if z0 < bz0:
		return {"ok": false, "reason": "Too close to South lab wall"}
	if z1 > bz1:
		return {"ok": false, "reason": "Too close to North lab wall"}

	if not earth_tutorial_mode:
		# Tight corner cove clearance matching the 0.15 m curved terracotta corner fillets
		if (x0 - LAB_X0) + (z0 - LAB_Z0) < LAB_CORNER_CHAMFER:
			return {"ok": false, "reason": "Clips SW wall corner"}
		if (LAB_X1 - x1) + (z0 - LAB_Z0) < LAB_CORNER_CHAMFER:
			return {"ok": false, "reason": "Clips SE wall corner"}
		if (x0 - LAB_X0) + (LAB_Z1 - z1) < LAB_CORNER_CHAMFER:
			return {"ok": false, "reason": "Clips NW wall corner"}
		if (LAB_X1 - x1) + (LAB_Z1 - z1) < LAB_CORNER_CHAMFER:
			return {"ok": false, "reason": "Clips NE wall corner"}

		# Exact Mars H2 B-03+B-04 Executive Suite fixed station & dual spine doorway footprints
		if _boxes_overlap(x0, x1, z0, z1, 0.18, 0.94, -4.02, -2.08):
			return {"ok": false, "reason": "Overlaps Agronomist Prep Bench"}
		if _boxes_overlap(x0, x1, z0, z1, 1.44, 2.12, -5.10, -4.50):
			return {"ok": false, "reason": "Overlaps Lab Utility Sink"}
		if _boxes_overlap(x0, x1, z0, z1, 0.40, 1.04, -5.08, -4.52):
			return {"ok": false, "reason": "Overlaps Steam Autoclave"}
		if _boxes_overlap(x0, x1, z0, z1, 2.21, 3.37, -1.72, -0.90):
			return {"ok": false, "reason": "Blocks West Lab Doorway clearance"}
		if _boxes_overlap(x0, x1, z0, z1, 7.78, 8.94, -1.72, -0.90):
			return {"ok": false, "reason": "Blocks East Lab Doorway clearance"}

	# Existing floor-placed hardware footprints
	for rid: String in sim.racks:
		var rk: Dictionary = sim.racks[rid]
		var rp: Vector3 = rk["pos"]
		var rswap := absf(sin(float(rk["yaw"]))) > 0.5
		var rhx := (float(rk["depth_m"]) if rswap else float(rk["width_m"])) * 0.5 + 0.04
		var rhz := (float(rk["width_m"]) if rswap else float(rk["depth_m"])) * 0.5 + 0.04
		if _boxes_overlap(x0, x1, z0, z1, rp.x - rhx, rp.x + rhx, rp.z - rhz, rp.z + rhz):
			return {"ok": false, "reason": "Overlaps %s" % String(rk["label"])}
	for did: String in sim.dwc_units:
		var du: Dictionary = sim.dwc_units[did]
		var dp: Vector3 = du["pos"]
		var dswap := absf(sin(float(du["yaw"]))) > 0.5
		var dhx := (float(du["depth_m"]) if dswap else float(du["width_m"])) * 0.5 + 0.04
		var dhz := (float(du["width_m"]) if dswap else float(du["depth_m"])) * 0.5 + 0.04
		if _boxes_overlap(x0, x1, z0, z1, dp.x - dhx, dp.x + dhx, dp.z - dhz, dp.z + dhz):
			return {"ok": false, "reason": "Overlaps %s" % String(du["label"])}
	for bid: String in sim.germination_baths:
		var gb: Dictionary = sim.germination_baths[bid]
		if String(gb.get("mount_kind", "")) == "floor":
			var bp: Vector3 = gb["pos"]
			var bswap := absf(sin(float(gb.get("yaw", 0.0)))) > 0.5
			var bhx := (0.18 if bswap else 0.23) + 0.03
			var bhz := (0.23 if bswap else 0.18) + 0.03
			if _boxes_overlap(x0, x1, z0, z1, bp.x - bhx, bp.x + bhx, bp.z - bhz, bp.z + bhz):
				return {"ok": false, "reason": "Overlaps %s" % String(gb["label"])}
	for res_id: String in sim.reservoirs:
		var r: Dictionary = sim.reservoirs[res_id]
		if String(r.get("rack_id", "")) == "" and not bool(r.get("is_dwc", false)):
			var cp: Vector3 = r["pos"]
			if _boxes_overlap(x0, x1, z0, z1, cp.x - 0.22, cp.x + 0.22, cp.z - 0.22, cp.z + 0.22):
				return {"ok": false, "reason": "Overlaps %s" % String(r["label"])}
	return {"ok": true, "reason": ""}


func resolve_targeted_build_hit(kind: String, target_id: String) -> Dictionary:
	## Resolve targeted attachment/removal tools (4=+Channel, 5=+LED, 6=+Peristaltic, 9=Remove).
	if build_tool == 4 and kind == "rack" and sim.racks.has(target_id):
		var rk: Dictionary = sim.racks[target_id]
		var slot := _find_free_channel_slot(target_id, int(rk["tiers"]))
		if slot.x >= 0:
			return {"ok": true, "target_id": target_id, "label": "Target: %s (Click to mount NFT Channel)" % String(rk["label"]), "reason": ""}
		return {"ok": false, "target_id": "", "label": "", "reason": "%s has all NFT lanes filled" % String(rk["label"])}
	if build_tool == 5 and kind == "rack" and sim.racks.has(target_id):
		var rk: Dictionary = sim.racks[target_id]
		var free_t := _find_free_light_tier(target_id, int(rk["tiers"]))
		if free_t >= 0:
			return {"ok": true, "target_id": target_id, "label": "Target: %s Tier %d (Click to hang LED Rig)" % [String(rk["label"]), free_t + 1], "reason": ""}
		return {"ok": false, "target_id": "", "label": "", "reason": "%s already has LEDs on all tiers" % String(rk["label"])}
	if build_tool == 6:
		var resolved_res := ""
		if kind == "reservoir" and sim.reservoirs.has(target_id):
			resolved_res = target_id
		elif kind == "dwc_unit" and sim.dwc_units.has(target_id):
			resolved_res = String(sim.dwc_units[target_id]["reservoir_id"])
		elif kind == "rack" and sim.racks.has(target_id):
			resolved_res = _find_rack_reservoir_strict(target_id)
			if resolved_res == "":
				return {"ok": false, "target_id": "", "label": "", "reason": "%s has no mounted sump/reservoir" % String(sim.racks[target_id]["label"])}
		if resolved_res != "" and sim.reservoirs.has(resolved_res):
			var rr: Dictionary = sim.reservoirs[resolved_res]
			if bool(rr.get("peristaltic_installed", false)):
				return {"ok": false, "target_id": "", "label": "", "reason": "%s already has a 4-Head Doser mounted" % String(rr["label"])}
			return {
				"ok": true,
				"target_id": resolved_res,
				"label": "Target: %s (Click to bolt 4-Head Doser)" % String(rr["label"]),
				"reason": "",
			}
		return {"ok": false, "target_id": "", "label": "", "reason": "Aim at a Rack, Sump, Carboy, or DWC unit"}
	if build_tool == 9 and kind in ["rack", "reservoir", "dwc_unit", "site", "light", "germination_bath"]:
		var clean_lbl := _get_prompt(kind, target_id, 0)
		return {"ok": true, "target_id": kind + ":" + target_id, "label": "Target: %s (Click to remove)" % clean_lbl, "reason": ""}
	return {"ok": false, "target_id": "", "label": "", "reason": ""}


func _update_build_ghost() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or _ghost_node == null:
		return
	var origin := cam.global_position
	var fwd := -cam.global_transform.basis.z
	_ghost_valid = false
	_ghost_target_id = ""
	_ghost_block_reason = ""
	_ghost_target_label = ""

	# Tool 7: Placeable Mini-DWC Germination Tray (Open Rack Tier or Lab Floor Stand; desk stays clean for PC!)
	if build_tool == 7:
		var space := get_world_3d().direct_space_state
		if _build_ray_query == null:
			_build_ray_query = PhysicsRayQueryParameters3D.new()
			_build_ray_query.collision_mask = 2
		_build_ray_query.from = origin
		_build_ray_query.to = origin + fwd * 4.5
		var hit := space.intersect_ray(_build_ray_query)
		if not hit.is_empty():
			var col: Object = hit.get("collider", null)
			if col is HydroInteractableScript:
				var hi := col as HydroInteractableScript
				if hi.kind == "rack" and _rack_nodes.has(hi.target_id):
					var slot := _find_open_rack_tray_slot(hi.target_id)
					var rnode: Node3D = _rack_nodes[hi.target_id]
					_ensure_ghost_mesh(7, "rack_tier")
					if not slot.is_empty():
						var lp: Vector3 = slot["local_pos"]
						_ghost_bath_mount_kind = "rack_tier"
						_ghost_bath_parent_id = hi.target_id
						_ghost_bath_tier_idx = int(slot["tier_idx"])
						_ghost_world_pos = lp
						_ghost_bath_yaw = 0.0
						_ghost_node.position = rnode.to_global(lp)
						_ghost_node.rotation.y = rnode.rotation.y
						_ghost_node.visible = true
						_ghost_valid = true
						_ghost_target_label = "Snap: %s Tier %d" % [String(sim.racks[hi.target_id]["label"]), int(slot["tier_idx"]) + 1]
					else:
						_ghost_node.position = rnode.global_position + Vector3(0.0, 0.90, 0.0)
						_ghost_node.rotation.y = rnode.rotation.y
						_ghost_node.visible = true
						_ghost_valid = false
						_ghost_block_reason = "No open rack tier without NFT channels"
					_set_ghost_color(_ghost_valid)
					_update_build_bar_text()
					return

		# Otherwise place on Lab Floor on its compact ergonomic propagation stand
		if fwd.y >= -0.04:
			_ghost_node.visible = false
			_ghost_block_reason = "Aim downward at the lab floor or an open rack tier"
			_update_build_bar_text()
			return
		var fy_tray := _active_floor_y()
		var t_f := (fy_tray - origin.y) / fwd.y
		if t_f < 0.6 or t_f > 6.5:
			_ghost_node.visible = false
			_ghost_block_reason = "Out of placement reach"
			_update_build_bar_text()
			return
		var hit_f := origin + fwd * t_f
		if build_snap:
			hit_f.x = snappedf(hit_f.x, 0.10)
			hit_f.z = snappedf(hit_f.z, 0.10)
		hit_f.y = fy_tray
		_ensure_ghost_mesh(7, "floor")
		var fsz := Vector3(0.46, 0.98, 0.36)
		_ghost_bath_mount_kind = "floor"
		_ghost_bath_parent_id = ""
		_ghost_bath_tier_idx = -1
		_ghost_world_pos = hit_f
		_ghost_bath_yaw = build_yaw
		_ghost_node.position = hit_f
		_ghost_node.rotation.y = build_yaw
		_ghost_node.visible = true
		var fswap := absf(sin(build_yaw)) > 0.5
		var fhx := (fsz.z if fswap else fsz.x) * 0.5
		var fhz := (fsz.x if fswap else fsz.z) * 0.5
		var chk_f := _floor_pos_clear_for_footprint(hit_f, fhx, fhz)
		_ghost_valid = bool(chk_f["ok"])
		_ghost_block_reason = String(chk_f["reason"])
		_set_ghost_color(_ghost_valid)
		_update_build_bar_text()
		return

	# Floor-placed modules (1=2-Tier Rack, 2=1-Tier Bench, 11=Nadya 3-Tier Stacked Rack, 3=10L Carboy, 8=20L DWC Bucket, 10=40L Dual DWC Tub)
	if build_tool in [1, 2, 3, 8, 10, 11]:
		if fwd.y >= -0.04:
			_ghost_node.visible = false
			_ghost_block_reason = "Aim downward at the lab floor"
			_update_build_bar_text()
			return
		var fy_mod := _active_floor_y()
		var t := (fy_mod - origin.y) / fwd.y
		if t < 0.6 or t > 6.5:
			_ghost_node.visible = false
			_ghost_block_reason = "Out of placement reach"
			_update_build_bar_text()
			return
		var hit_p := origin + fwd * t
		if build_snap:
			hit_p.x = snappedf(hit_p.x, 0.10)
			hit_p.z = snappedf(hit_p.z, 0.10)
		hit_p.y = fy_mod
		_ghost_world_pos = hit_p

		var sz := Vector3(1.50, 2.08, 0.76)
		match build_tool:
			2: sz = Vector3(1.50, 1.56, 0.76)
			3: sz = Vector3(0.42, 0.44, 0.42)
			8: sz = Vector3(0.48, 1.32, 0.46)
			10: sz = Vector3(0.90, 1.32, 0.50)
			11: sz = Vector3(1.50, 2.18, 0.76)
		_ensure_ghost_mesh(build_tool, "floor")
		_ghost_node.position = hit_p
		_ghost_node.rotation.y = build_yaw
		_ghost_node.visible = true

		# Validate inside Player Lab bounds + keep clear of prep bench, autoclave, south-wall sink & door swing
		var rot_swap := absf(sin(build_yaw)) > 0.5
		var half_x := (sz.z if rot_swap else sz.x) * 0.5
		var half_z := (sz.x if rot_swap else sz.z) * 0.5
		var chk := _floor_pos_clear_for_footprint(hit_p, half_x, half_z)
		_ghost_valid = bool(chk["ok"])
		_ghost_block_reason = String(chk["reason"])
		if _ghost_valid and build_tool == 11 and not earth_tutorial_mode and sim.economy != null and not sim.economy.is_unlock_active("nadya_3tier_unlocked"):
			_ghost_valid = false
			_ghost_block_reason = "Unlock Nadya's 3-Tier CNC Rack in H1 Shop first"
		_set_ghost_color(_ghost_valid)
		_update_build_bar_text()
	else:
		# Targeted attachment / removal (4=Channel, 5=LED, 6=Peristaltic, 9=Remove)
		_ghost_node.visible = false
		var space := get_world_3d().direct_space_state
		if _build_ray_query == null:
			_build_ray_query = PhysicsRayQueryParameters3D.new()
			_build_ray_query.collision_mask = 2
		_build_ray_query.from = origin
		_build_ray_query.to = origin + fwd * 4.2
		var hit := space.intersect_ray(_build_ray_query)
		if not hit.is_empty():
			var col: Object = hit.get("collider", null)
			if col is HydroInteractableScript:
				var hi := col as HydroInteractableScript
				var tres := resolve_targeted_build_hit(hi.kind, hi.target_id)
				_ghost_valid = bool(tres["ok"])
				_ghost_target_id = String(tres["target_id"])
				_ghost_target_label = String(tres["label"])
				_ghost_block_reason = String(tres["reason"])
		_update_build_bar_text()


func _set_ghost_color(ok: bool) -> void:
	var c := Color(0.24, 0.95, 0.56, 0.34) if ok else Color(0.95, 0.25, 0.20, 0.36)
	_ghost_mat.albedo_color = c
	_ghost_mat.emission = Color(c.r, c.g, c.b)
	if _ghost_meter_mat != null:
		var mc := Color(0.28, 0.94, 1.0, 0.82) if ok else Color(1.0, 0.52, 0.28, 0.82)
		_ghost_meter_mat.albedo_color = mc
		_ghost_meter_mat.emission = Color(mc.r, mc.g, mc.b)


func try_build_action() -> bool:
	if not build_mode or not _ghost_valid:
		return false
	match build_tool:
		1:
			var rk := sim.add_rack("rack_2tier", _ghost_world_pos, build_yaw)
			var res := sim.add_reservoir("sump_30l", rk, Vector3.ZERO, 0.0)
			var chs := sim.add_tier_channels(rk, 0, res)
			var led := sim.add_light(rk, 0, 220.0, 2)
			_mount_rack_visual(rk)
			_mount_reservoir_visual(res)
			for cid: String in chs:
				_mount_channel_visual(cid)
			_mount_led_visual(led)
			_refresh_auto_hoses()
			_sync_all_visuals(0.0)
			return true
		2:
			var rk := sim.add_rack("rack_1tier", _ghost_world_pos, build_yaw)
			var res := sim.add_reservoir("sump_20l", rk, Vector3.ZERO, 0.0)
			var chs := sim.add_tier_channels(rk, 0, res)
			var led := sim.add_light(rk, 0, 220.0, 2)
			_mount_rack_visual(rk)
			_mount_reservoir_visual(res)
			for cid: String in chs:
				_mount_channel_visual(cid)
			_mount_led_visual(led)
			_refresh_auto_hoses()
			_sync_all_visuals(0.0)
			return true
		3:
			var res := sim.add_reservoir("carboy_10l", "", _ghost_world_pos, build_yaw)
			_mount_reservoir_visual(res)
			_sync_all_visuals(0.0)
			return true
		4:
			if sim.racks.has(_ghost_target_id):
				var rk: Dictionary = sim.racks[_ghost_target_id]
				var slot := _find_free_channel_slot(_ghost_target_id, int(rk["tiers"]))
				if slot.x >= 0:
					var res_id := _find_rack_reservoir(_ghost_target_id)
					var ch_id := sim.add_channel(_ghost_target_id, slot.x, res_id, -1, slot.y)
					_mount_channel_visual(ch_id)
					_refresh_auto_hoses()
					_sync_all_visuals(0.0)
					return true
		5:
			if sim.racks.has(_ghost_target_id):
				var rk: Dictionary = sim.racks[_ghost_target_id]
				var free_tier := _find_free_light_tier(_ghost_target_id, int(rk["tiers"]))
				if free_tier >= 0:
					var led_id := sim.add_light(_ghost_target_id, free_tier, 220.0, 2)
					_mount_led_visual(led_id)
					_sync_all_visuals(0.0)
					return true
		6:
			if sim.reservoirs.has(_ghost_target_id):
				sim.install_peristaltic(_ghost_target_id, true)
				_sync_all_visuals(0.0)
				return true
		7:
			var bath_id := sim.add_germination_bath(_ghost_world_pos, _ghost_bath_yaw, _ghost_bath_mount_kind, _ghost_bath_parent_id, _ghost_bath_tier_idx, 0.0)
			_mount_germination_bath_visual(bath_id)
			_sync_all_visuals(0.0)
			return true
		8:
			var dwc_id := sim.add_dwc_bucket("dwc_20l", _ghost_world_pos, build_yaw)
			_mount_dwc_visual(dwc_id)
			_sync_all_visuals(0.0)
			return true
		10:
			var dwc_id := sim.add_dwc_bucket("dwc_40l", _ghost_world_pos, build_yaw)
			_mount_dwc_visual(dwc_id)
			_sync_all_visuals(0.0)
			_play_sfx("sfx_ui_beep_ok")
			return true
		11:
			var r3: Dictionary = sim.build_complete_nft_3tier_rack(_ghost_world_pos, build_yaw)
			if bool(r3.get("ok", false)):
				_mount_rack_visual(String(r3["rack_id"]))
				_mount_reservoir_visual(String(r3["reservoir_id"]))
				for cid: String in r3["channel_ids"]:
					_mount_channel_visual(cid)
				for lid: String in r3["light_ids"]:
					_mount_led_visual(lid)
				_refresh_auto_hoses()
				_sync_all_visuals(0.0)
				_play_sfx("sfx_ui_beep_ok")
				return true
			_ghost_block_reason = String(r3.get("error", "Unable to place 3-Tier Stacked NFT Rack"))
			_play_sfx("sfx_ui_alert_warn")
			_update_build_bar_text()
			return false
		9:
			var parts := _ghost_target_id.split(":")
			if parts.size() == 2:
				var kind := parts[0]
				var tid := parts[1]
				match kind:
					"rack":
						sim.remove_rack(tid)
						rebuild_all_hardware_visuals()
					"reservoir":
						sim.remove_reservoir(tid)
						rebuild_all_hardware_visuals()
					"dwc_unit":
						var u_old: Dictionary = sim.dwc_units.get(tid, {})
						sim.remove_dwc_bucket(tid)
						var droot: Node3D = _dwc_nodes.get(tid, null) as Node3D
						if droot != null and is_instance_valid(droot):
							if droot.get_parent() != null:
								droot.get_parent().remove_child(droot)
							droot.queue_free()
						_dwc_nodes.erase(tid)
						_dwc_sticky_notes.erase(tid)
						_res_visuals.erase(String(u_old.get("reservoir_id", "")))
						_ch_visuals.erase(String(u_old.get("channel_id", "")))
						_led_visuals.erase(String(u_old.get("light_id", "")))
						_sync_all_visuals(0.0)
					"site":
						sim.remove_channel(tid)
						rebuild_all_hardware_visuals()
					"light":
						sim.remove_light(tid)
						var lvis: Dictionary = _led_visuals.get(tid, {})
						var lroot: Node3D = lvis.get("root", null) as Node3D
						if lroot != null and is_instance_valid(lroot):
							if lroot.get_parent() != null:
								lroot.get_parent().remove_child(lroot)
							lroot.queue_free()
						_led_visuals.erase(tid)
						_sync_all_visuals(0.0)
					"germination_bath":
						sim.remove_germination_bath(tid)
						var bvis: Dictionary = _bath_visuals.get(tid, {})
						var broot: Node3D = bvis.get("root", null) as Node3D
						if broot != null and is_instance_valid(broot):
							if broot.get_parent() != null:
								broot.get_parent().remove_child(broot)
							broot.queue_free()
						_bath_visuals.erase(tid)
						_bath_sticky_notes.erase(tid)
						_sync_all_visuals(0.0)
					_:
						rebuild_all_hardware_visuals()
				return true
	return false


func _find_free_channel_slot(rack_id: String, tiers: int) -> Vector2i:
	for ti in range(tiers):
		for li in range(HydroSimScript.HEX_CHANNELS_PER_TIER):
			var used := false
			for cid: String in sim.channels:
				var ch: Dictionary = sim.channels[cid]
				if ch["rack_id"] == rack_id and int(ch["tier_idx"]) == ti and int(ch.get("lane_idx", 0)) == li:
					used = true
					break
			if not used:
				return Vector2i(ti, li)
	return Vector2i(-1, -1)


func _find_free_light_tier(rack_id: String, tiers: int) -> int:
	for ti in range(tiers):
		var used := false
		for lid: String in sim.lights:
			if sim.lights[lid]["rack_id"] == rack_id and int(sim.lights[lid]["tier_idx"]) == ti:
				used = true
				break
		if not used:
			return ti
	return -1


func _find_rack_reservoir_strict(rack_id: String) -> String:
	for rid: String in sim.reservoirs:
		if String(sim.reservoirs[rid].get("rack_id", "")) == rack_id:
			return rid
	return ""


func _find_rack_reservoir(rack_id: String) -> String:
	var strict_id := _find_rack_reservoir_strict(rack_id)
	if strict_id != "":
		return strict_id
	return sim.reservoirs.keys()[0] if not sim.reservoirs.is_empty() else ""
