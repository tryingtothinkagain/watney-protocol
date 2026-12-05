extends Node3D
## H2 Morning Routine end-to-end test harness.
## Spawns CrewNPC in H2 Berth 1 across from HYGIENE W, runs the full morning
## routine automatically, drives shower spray/steam + sink cues, provides a
## compact status HUD line, and binds F6 (watch NPC) + Shift+F6 (restart test)
## without modifying F1–F5.

const CREW_NPC_SCENE := preload("res://scenes/npc/crew_npc.tscn")

## Exact H2 living-deck coordinates (derived from site_builder.gd, offset_x = 0.0)
## Floor top = LIVING_Y (0.12) + FLOOR_T * 0.5 (0.07) = 0.19 m
const FLOOR_TOP := 0.19

## BERTH 1 (ae574d7 sculpted PBR bedding): x in [-11.0, -4.6], z in [-5.1, -2.475], door at (-4.6, -3.375)
## Platform bed (1.18 x 1.94 m) in far outer & South corner: center (-10.34, -4.06),
## mattress top y = 0.680, duvet top y = 0.740, linen cuff y = 0.771, throw y = 0.770, east pillow x = -10.08 z = -3.36
## Aligned to east/inboard pillow at (-10.02, 0.758, -4.08) so torso clears central lumbar cushion & sculpted duvet cuff
const B1_BED_POS := Vector3(-10.02, 0.758, -4.08)
const B1_BED_YAW := 0.0 # local +Z -> +Z (head/pillows North); local -Z -> -Z (feet South)
const B1_BED_SIT_POS := Vector3(-9.58, FLOOR_TOP, -3.72)
const B1_BEDSIDE_POS := Vector3(-9.25, FLOOR_TOP, -3.55)
const B1_BEDSIDE_YAW := -PI * 0.5 # face +X straight down North walkway toward berth door
const B1_DOOR_POS := Vector3(-4.60, FLOOR_TOP, -3.375)
const WP_B1_DOOR_APPROACH := Vector3(-5.25, FLOOR_TOP, -3.375)

## West Hallway: x in [-4.45, -2.30], center x = -3.375
const WP_HALL_SOUTH := Vector3(-3.40, FLOOR_TOP, -3.375)
const WP_HALL_HYG_APPROACH := Vector3(-2.75, FLOOR_TOP, -2.25)

## HYGIENE W: x in [-2.15, 0.0], z in [-5.1, 0.3], outer door at (-2.15, -2.25)
## Shared wet wall inner face x = -0.15; corridor wall inner face x = -2.00
const HYG_W_OUTER_DOOR_POS := Vector3(-2.15, FLOOR_TOP, -2.25)
const WP_HYG_VESTIBULE := Vector3(-1.52, FLOOR_TOP, -2.25)

## South shower stall: divider z = -3.35, clear doorway x in [-1.958, -1.090], center x = -1.524
const HYG_W_SHOWER_DOOR_POS := Vector3(-1.524, 1.24, -3.284)
const WP_SHOWER_DOOR_APPROACH := Vector3(-1.60, FLOOR_TOP, -2.84)
const WP_SHOWER_INSIDE_HANDLE := Vector3(-1.52, FLOOR_TOP, -3.72)
## Rain mist head at (-0.50, 2.14, -4.25); mixer dial at (-0.235, floor+1.10, -4.25)
const WP_SHOWER_STAND_POS := Vector3(-0.68, FLOOR_TOP, -4.25)
const SHOWER_RAIN_HEAD_POS := Vector3(-0.50, 2.12, -4.25)
const SHOWER_FACE_YAW := -PI * 0.5 # face +X toward shower column/mixer
const SHOWER_DOOR_OUT_YAW := 0.0 # face -Z (South) toward exterior shower door handle
const SHOWER_DOOR_IN_YAW := PI # face +Z (North) toward interior shower door handle

## Center vanity: counter front edge x = -0.65, basin at (-0.42, 1.06, -2.25), mirror x = -0.184
const WP_SHOWER_EXIT_CLEAR := Vector3(-1.52, FLOOR_TOP, -2.55)
const WP_VANITY_STAND_POS := Vector3(-1.00, FLOOR_TOP, -2.25)
const VANITY_FAUCET_SPOUT_POS := Vector3(-0.35, 1.21, -2.25)
const VANITY_FACE_YAW := -PI * 0.5 # face +X toward mirror & sink

## F6 camera viewpoints (collision-free, outside door triggers & NPC path)
const CAM_BERTH1_POS := Vector3(-5.85, FLOOR_TOP, -4.15)
const CAM_HALL_POS := Vector3(-3.38, FLOOR_TOP, -0.35)
const CAM_HYG_WATCH_POS := Vector3(-1.72, FLOOR_TOP, -1.55)

@export var auto_start: bool = true
@export var sleep_duration_sec: float = 30.0
@export var wake_duration_sec: float = 4.8
@export var shower_duration_sec: float = 10.0
@export var brush_duration_sec: float = 10.0

var npc: CharacterBody3D = null
var controller: Node = null
var _shower_fx: Node3D = null
var _sink_fx: Node3D = null
var _hud_layer: CanvasLayer = null
var _hud_label: Label = null

func _ready() -> void:
	name = "NpcMorningTest"
	var auto_watch := false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--sleep-sec="):
			sleep_duration_sec = maxf(0.5, float(arg.substr("--sleep-sec=".length())))
		elif arg == "--watch-npc":
			auto_watch = true
	_spawn_npc()
	_build_fixture_fx()
	_build_compact_hud()
	call_deferred("_configure_shower_door_manual_mode")
	if auto_start:
		start_morning_test()
	if auto_watch:
		call_deferred("teleport_camera_to_watch", true)

func _configure_shower_door_manual_mode() -> void:
	if not is_inside_tree():
		return
	var best: Node3D = null
	var best_d := 1.2
	for d in get_tree().get_nodes_in_group("slide_door"):
		if d is Node3D and is_instance_valid(d):
			var d3 := d as Node3D
			var dist := Vector2(d3.global_position.x - HYG_W_SHOWER_DOOR_POS.x, d3.global_position.z - HYG_W_SHOWER_DOOR_POS.z).length()
			if dist < best_d:
				best_d = dist
				best = d3
	if best != null and best.has_method("set_manual_npc_open"):
		best.call("set_manual_npc_open", true)

func _spawn_npc() -> void:
	var inst := CREW_NPC_SCENE.instantiate()
	npc = inst as CharacterBody3D
	npc.name = "H2_TestCrewNPC"
	add_child(npc)
	controller = npc.get_node_or_null("RoutineController")

func build_morning_routine_steps() -> Array[Dictionary]:
	## Complete 13-step choreographed morning routine inside H2 Berth 1 & HYGIENE W:
	##  1. Sleeping -> Getting out of bed (wake_groggy, sitting on edge rubbing eye, standing up)
	##  2. Groggily walking over to HYGIENE W (walk_groggy)
	##  3. Physically opening the shower door (door_open synced to StallSlideDoor handle)
	##  4. Entering the shower stall (walk_groggy)
	##  5. Physically closing the shower door behind her (door_close synced to StallSlideDoor)
	##  6. Stepping to mixer column & undressing behind closed door (undress -> outfit="shower")
	##  7. Turning on the shower mixer dial (shower_valve_on -> spray & steam ON)
	##  8. Cleaning herself under active rainhead spray (shower)
	##  9. Turning off the shower mixer dial (shower_valve_off -> spray & steam OFF)
	## 10. Re-dressing in form-fitting towel wrap (redress_wrap -> outfit="shower_wrap")
	## 11. Physically opening the shower door to exit (door_open synced to StallSlideDoor)
	## 12. Walking out of the shower to the vanity (walk)
	## 13. Brushing her teeth in front of the vanity mirror (brush_teeth + sink faucet)
	return [
		{
			"type": "sleep",
			"label": "Sleeping (Berth 1)",
			"duration": sleep_duration_sec,
			"bed_pos": B1_BED_POS,
			"bed_yaw": B1_BED_YAW,
			"state": "sleep",
			"outfit": "sleepwear",
		},
		{
			"type": "wake",
			"label": "Getting out of bed",
			"duration": wake_duration_sec,
			"stir_sec": 0.70,
			"sit_sec": 1.95,
			"stand_start_sec": 3.45,
			"stand_end_sec": 4.70,
			"sit_pos": B1_BED_SIT_POS,
			"sit_yaw": B1_BEDSIDE_YAW,
			"stand_pos": B1_BEDSIDE_POS,
			"stand_yaw": B1_BEDSIDE_YAW,
			"state": "wake_groggy",
			"outfit": "sleepwear",
		},
		{
			"type": "move",
			"label": "Groggily walking to hygiene area",
			"state": "walk_groggy",
			"speed": 0.72,
			"arrive_dist": 0.14,
			"final_yaw": SHOWER_DOOR_OUT_YAW,
			"waypoints": [
				WP_B1_DOOR_APPROACH,
				WP_HALL_SOUTH,
				WP_HALL_HYG_APPROACH,
				WP_HYG_VESTIBULE,
				WP_SHOWER_DOOR_APPROACH,
			],
		},
		{
			"type": "door_interact",
			"label": "Opening shower door",
			"state": "door_open",
			"duration": 1.8,
			"door_pos": HYG_W_SHOWER_DOOR_POS,
			"face_yaw": SHOWER_DOOR_OUT_YAW,
			"start_open": 0.0,
			"end_open": 1.0,
			"reverse_anim": false,
		},
		{
			"type": "move",
			"label": "Entering shower stall",
			"state": "walk_groggy",
			"speed": 0.68,
			"arrive_dist": 0.12,
			"final_yaw": SHOWER_DOOR_IN_YAW,
			"waypoints": [
				WP_SHOWER_INSIDE_HANDLE,
			],
		},
		{
			"type": "door_interact",
			"label": "Closing shower stall door",
			"state": "door_close",
			"duration": 1.8,
			"door_pos": HYG_W_SHOWER_DOOR_POS,
			"face_yaw": SHOWER_DOOR_IN_YAW,
			"start_open": 1.0,
			"end_open": 0.0,
			"reverse_anim": true,
		},
		{
			"type": "move",
			"label": "Stepping to shower fixtures",
			"state": "walk_groggy",
			"speed": 0.65,
			"arrive_dist": 0.10,
			"final_yaw": SHOWER_FACE_YAW,
			"waypoints": [
				WP_SHOWER_STAND_POS,
			],
		},
		{
			"type": "interact",
			"label": "Undressing (HYGIENE W)",
			"duration": 3.2,
			"state": "undress",
			"face_yaw": SHOWER_FACE_YAW,
			"outfit_at_sec": 1.55,
			"outfit_mid": "shower",
		},
		{
			"type": "interact",
			"label": "Turning on shower",
			"duration": 1.6,
			"state": "shower_valve_on",
			"face_yaw": SHOWER_FACE_YAW,
			"fx_id": "shower_spray",
			"fx_on_at_sec": 0.85,
			"fx_persist_on_exit": true,
		},
		{
			"type": "interact",
			"label": "Cleaning herself (HYGIENE W)",
			"duration": shower_duration_sec,
			"state": "shower",
			"face_yaw": SHOWER_FACE_YAW,
			"fx_id": "shower_spray",
			"fx_persist_on_exit": true,
		},
		{
			"type": "interact",
			"label": "Turning off shower",
			"duration": 1.4,
			"state": "shower_valve_off",
			"face_yaw": SHOWER_FACE_YAW,
			"fx_id": "shower_spray",
			"fx_off_at_sec": 0.72,
		},
		{
			"type": "interact",
			"label": "Wrapping towel (HYGIENE W)",
			"duration": 3.2,
			"state": "redress_wrap",
			"face_yaw": SHOWER_FACE_YAW,
			"outfit_at_sec": 1.15,
			"outfit_mid": "shower_wrap",
		},
		{
			"type": "move",
			"label": "Stepping to shower door",
			"state": "walk",
			"speed": 0.95,
			"arrive_dist": 0.12,
			"final_yaw": SHOWER_DOOR_IN_YAW,
			"waypoints": [
				WP_SHOWER_INSIDE_HANDLE,
			],
		},
		{
			"type": "door_interact",
			"label": "Opening shower door to exit",
			"state": "door_open",
			"duration": 1.8,
			"door_pos": HYG_W_SHOWER_DOOR_POS,
			"face_yaw": SHOWER_DOOR_IN_YAW,
			"start_open": 0.0,
			"end_open": 1.0,
			"reverse_anim": true,
		},
		{
			"type": "move",
			"label": "Walking out of shower",
			"state": "walk",
			"speed": 1.05,
			"arrive_dist": 0.12,
			"waypoints": [
				WP_SHOWER_EXIT_CLEAR,
			],
		},
		{
			"type": "door_release",
			"label": "Releasing shower stall door",
			"door_pos": HYG_W_SHOWER_DOOR_POS,
		},
		{
			"type": "move",
			"label": "Approaching vanity mirror",
			"state": "walk",
			"speed": 1.05,
			"arrive_dist": 0.10,
			"final_yaw": VANITY_FACE_YAW,
			"waypoints": [
				WP_VANITY_STAND_POS,
			],
		},
		{
			"type": "interact",
			"label": "Brushing teeth in front of mirror",
			"duration": brush_duration_sec,
			"state": "brush_teeth",
			"face_yaw": VANITY_FACE_YAW,
			"fx_id": "sink_faucet",
		},
		{
			"type": "idle",
			"label": "Morning routine complete",
			"state": "idle",
			"face_yaw": VANITY_FACE_YAW,
		},
	]

func start_morning_test() -> void:
	if controller == null:
		return
	_configure_shower_door_manual_mode()
	controller.call("set_routine", build_morning_routine_steps(), true)

func restart_morning_test() -> void:
	start_morning_test()
	print("NpcMorningTest: restarted 30s H2 Berth 1 -> HYGIENE W morning test")

func _build_fixture_fx() -> void:
	_shower_fx = _create_shower_fx(SHOWER_RAIN_HEAD_POS)
	add_child(_shower_fx)
	_sink_fx = _create_sink_fx(VANITY_FAUCET_SPOUT_POS)
	add_child(_sink_fx)
	if controller != null:
		controller.call("register_fx", "shower_spray", _shower_fx)
		controller.call("register_fx", "sink_faucet", _sink_fx)

func _create_shower_fx(head_pos: Vector3) -> Node3D:
	## Lightweight water spray + soft steam puff cues (no expensive screen-space refraction)
	var fx_root := Node3D.new()
	fx_root.name = "HygieneW_ShowerFX"
	fx_root.position = head_pos

	# Falling fine mist/water droplets
	var spray := CPUParticles3D.new()
	spray.name = "WaterSpray"
	spray.emitting = false
	spray.amount = 36
	spray.lifetime = 0.62
	spray.explosiveness = 0.0
	spray.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	spray.emission_box_extents = Vector3(0.08, 0.01, 0.08)
	spray.direction = Vector3(-0.18, -1.0, 0.0)
	spray.spread = 14.0
	spray.gravity = Vector3(0.0, -3.71, 0.0)
	spray.initial_velocity_min = 1.6
	spray.initial_velocity_max = 2.1
	var drop_mesh := BoxMesh.new()
	drop_mesh.size = Vector3(0.005, 0.085, 0.005)
	var drop_mat := StandardMaterial3D.new()
	drop_mat.albedo_color = Color(0.80, 0.92, 0.99, 0.38)
	drop_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	drop_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	drop_mesh.material = drop_mat
	spray.mesh = drop_mesh
	spray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_root.add_child(spray)

	# Soft rising warm steam wisps (radial-gradient billboard quads, zero faceted geometry)
	var steam := CPUParticles3D.new()
	steam.name = "SteamWisps"
	steam.position = Vector3(-0.18, -0.85, 0.0)
	steam.emitting = false
	steam.amount = 16
	steam.lifetime = 2.0
	steam.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	steam.emission_box_extents = Vector3(0.28, 0.28, 0.28)
	steam.direction = Vector3(0.0, 1.0, 0.0)
	steam.spread = 32.0
	steam.gravity = Vector3(0.0, 0.14, 0.0)
	steam.initial_velocity_min = 0.14
	steam.initial_velocity_max = 0.30
	var grad := Gradient.new()
	grad.colors = PackedColorArray([
		Color(0.95, 0.97, 1.0, 0.28),
		Color(0.95, 0.97, 1.0, 0.10),
		Color(0.95, 0.97, 1.0, 0.0),
	])
	grad.offsets = PackedFloat32Array([0.0, 0.52, 1.0])
	var grad_tex := GradientTexture2D.new()
	grad_tex.gradient = grad
	grad_tex.fill = GradientTexture2D.FILL_RADIAL
	grad_tex.fill_from = Vector2(0.5, 0.5)
	grad_tex.fill_to = Vector2(0.5, 0.0)
	grad_tex.width = 64
	grad_tex.height = 64
	var steam_mesh := QuadMesh.new()
	steam_mesh.size = Vector2(0.46, 0.46)
	var steam_mat := StandardMaterial3D.new()
	steam_mat.albedo_texture = grad_tex
	steam_mat.albedo_color = Color(1.0, 1.0, 1.0, 0.72)
	steam_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	steam_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	steam_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	steam_mat.billboard_keep_scale = true
	steam_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	steam_mesh.material = steam_mat
	steam.mesh = steam_mesh
	steam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_root.add_child(steam)

	var toggle_script := GDScript.new()
	toggle_script.source_code = """extends Node3D
var is_active: bool = false
func set_active(active: bool) -> void:
	is_active = active
	for c in get_children():
		if c is CPUParticles3D:
			c.emitting = active
"""
	toggle_script.reload()
	fx_root.set_script(toggle_script)
	return fx_root

func _create_sink_fx(spout_pos: Vector3) -> Node3D:
	var fx_root := Node3D.new()
	fx_root.name = "HygieneW_SinkFX"
	fx_root.position = spout_pos
	var stream := CPUParticles3D.new()
	stream.name = "FaucetStream"
	stream.emitting = false
	stream.amount = 10
	stream.lifetime = 0.26
	stream.direction = Vector3(0.0, -1.0, 0.0)
	stream.spread = 3.0
	stream.gravity = Vector3(0.0, -3.71, 0.0)
	stream.initial_velocity_min = 0.55
	stream.initial_velocity_max = 0.70
	var s_mesh := BoxMesh.new()
	s_mesh.size = Vector3(0.009, 0.045, 0.009)
	var s_mat := StandardMaterial3D.new()
	s_mat.albedo_color = Color(0.76, 0.90, 0.98, 0.50)
	s_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	s_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s_mesh.material = s_mat
	stream.mesh = s_mesh
	stream.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fx_root.add_child(stream)

	var toggle_script := GDScript.new()
	toggle_script.source_code = """extends Node3D
var is_active: bool = false
func set_active(active: bool) -> void:
	is_active = active
	for c in get_children():
		if c is CPUParticles3D:
			c.emitting = active
"""
	toggle_script.reload()
	fx_root.set_script(toggle_script)
	return fx_root

func _build_compact_hud() -> void:
	_hud_layer = CanvasLayer.new()
	_hud_layer.name = "NpcRoutineHUD"
	add_child(_hud_layer)
	var panel := PanelContainer.new()
	panel.anchor_left = 0.0
	panel.anchor_top = 1.0
	panel.anchor_right = 0.0
	panel.anchor_bottom = 1.0
	panel.offset_left = 16
	panel.offset_top = -156
	panel.offset_right = 660
	panel.offset_bottom = -126
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_layer.add_child(panel)

	_hud_label = Label.new()
	_hud_label.add_theme_font_size_override("font_size", 14)
	_hud_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_label.text = "NPC [H2 Berth 1] · Initializing…  |  F6 watch  ·  F7 restart test"
	panel.add_child(_hud_label)

func _process(_delta: float) -> void:
	if _hud_label == null or controller == null:
		return
	var s: Dictionary = controller.call("get_status_summary")
	var label := str(s.get("step_label", "Idle"))
	var st := str(s.get("state_name", "idle"))
	var dur := float(s.get("duration", 0.0))
	var el := float(s.get("elapsed", 0.0))
	var timer_txt := ""
	if dur > 0.0:
		timer_txt = " · %.1f / %.1fs" % [minf(el, dur), dur]
	elif bool(s.get("waiting_for_door", false)):
		timer_txt = " · waiting on door"
	elif not bool(s.get("completed", false)):
		timer_txt = " · %.1fs" % el
	_hud_label.text = "NPC [H2 Berth 1] · %s [%s]%s  |  F6 watch  ·  F7 restart test" % [
		label,
		st,
		timer_txt,
	]

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F6:
			if event.shift_pressed:
				restart_morning_test()
				teleport_camera_to_watch(true)
			else:
				teleport_camera_to_watch(false)
		elif event.keycode == KEY_F7:
			if event.shift_pressed:
				get_tree().reload_current_scene()
			else:
				restart_morning_test()
				teleport_camera_to_watch(true)

func teleport_camera_to_watch(force_berth: bool = false) -> void:
	var player := get_tree().root.find_child("WalkPlayer", true, false) as CharacterBody3D
	if player == null:
		return
	for n in get_tree().get_nodes_in_group("review_living"):
		if n is Node3D:
			(n as Node3D).visible = true

	var cam_pos := CAM_BERTH1_POS
	var look_target := B1_BED_POS + Vector3(0.0, 0.25, 0.0)
	if not force_berth and npc != null:
		var nx := npc.global_position.x
		if nx < -4.6:
			cam_pos = CAM_BERTH1_POS
			look_target = npc.global_position + Vector3(0.0, 0.85, 0.0)
		elif nx < -2.15:
			cam_pos = CAM_HALL_POS
			look_target = npc.global_position + Vector3(0.0, 1.0, 0.0)
		else:
			cam_pos = CAM_HYG_WATCH_POS
			look_target = npc.global_position + Vector3(0.0, 1.0, 0.0)

	var eye_pos := cam_pos + Vector3(0.0, 1.55, 0.0)
	var to_target := look_target - eye_pos
	var horiz := Vector2(to_target.x, to_target.z).length()
	var yaw := atan2(-to_target.x, -to_target.z)
	var pitch := clampf(atan2(to_target.y, maxf(horiz, 0.01)), -1.2, 1.2)

	player.global_position = cam_pos
	player.velocity = Vector3.ZERO
	player.set("_yaw", yaw)
	player.set("_pitch", pitch)
	var piv := player.get_node_or_null("Pivot") as Node3D
	if piv != null:
		piv.rotation = Vector3(pitch, yaw, 0.0)
	print("NpcMorningTest: F6 camera at ", cam_pos, " watching ", look_target)
