extends Node3D
## Standalone inspection studio & full 13-step Morning Routine Showcase for CrewVisualRig.
## Interactive controls:
##   1-9, 0 : Switch primary animation states (or use HUD buttons for all 14 states)
##   O      : Cycle outfits (sleepwear -> duty_jumpsuit -> shower_wrap -> shower)
##   M      : Play / Stop the full 13-step Morning Routine choreographed showcase
##   Drag LMB : Orbit camera | Mouse Wheel : Zoom | R : Reset camera
##
## CLI capture flags (pass after `--` to godot):
##   --capture-preview=<abs_path.png>   Captures the hero front/3-quarter showcase image.
##   --capture-closeup=<abs_path.png>   Captures the head/shoulders/fabric detail close-up.
##   --capture-audit=<abs_dir>          Captures multi-outfit, towel, feet & collision verification PNGs.
##   --capture-routine=<abs_dir>        Captures all 13 choreographed morning routine steps in the hab diorama.

const CrewVisualRigScene := preload("res://scenes/npc/crew_visual_rig.tscn")

const STATES := [
	"idle",
	"sleep",
	"wake_groggy",
	"walk_groggy",
	"walk",
	"door_open",
	"door_close",
	"undress",
	"shower_valve_on",
	"shower_valve_off",
	"shower",
	"redress_wrap",
	"redress_clothes",
	"brush_teeth",
]

const OUTFITS := [
	"sleepwear",
	"duty_jumpsuit",
	"shower_wrap",
	"shower",
]

var _rig: Node3D = null
var _cam_pivot: Node3D = null
var _camera: Camera3D = null
var _hud: CanvasLayer = null
var _info_label: Label = null
var _routine_label: Label = null
var _studio_root: Node3D = null
var _bed_prop: Node3D = null

# Morning routine diorama props (exact H2 architectural heights)
var _diorama_root: Node3D = null
var _shower_door_panel: Node3D = null
var _shower_valve_dial: Node3D = null
var _shower_spray_node: Node3D = null
var _shower_spray_drops: Array[MeshInstance3D] = []
var _towel_on_hook: MeshInstance3D = null

var _yaw_deg: float = -24.0
var _pitch_deg: float = -6.0
var _dist: float = 2.35
var _target_pos: Vector3 = Vector3(0.0, 0.96, 0.0)
var _dragging: bool = false
var _outfit_idx: int = 0

# Live morning routine player state
var _routine_active: bool = false
var _routine_t: float = 0.0
var _routine_step_idx: int = -1
var _routine_steps: Array[Dictionary] = []
var _spray_active: bool = false
var _spray_time: float = 0.0


func _ready() -> void:
	get_viewport().msaa_3d = Viewport.MSAA_4X
	get_viewport().use_taa = true
	_setup_environment()
	_setup_studio_floor_and_gauge()
	_setup_morning_routine_diorama()
	_define_routine_steps()
	_setup_camera()
	_spawn_rig()
	_build_hud()
	_update_camera()
	_refresh_info()

	# Handle automated CLI screenshot verification if requested
	var args := OS.get_cmdline_user_args()
	var preview_path := ""
	var closeup_path := ""
	var audit_dir := ""
	var routine_dir := ""
	var gait_dir := ""
	var auto_play_routine := false
	for arg in args:
		if arg.begins_with("--capture-preview="):
			preview_path = arg.substr("--capture-preview=".length())
		elif arg.begins_with("--capture-closeup="):
			closeup_path = arg.substr("--capture-closeup=".length())
		elif arg.begins_with("--capture-audit="):
			audit_dir = arg.substr("--capture-audit=".length())
		elif arg.begins_with("--capture-routine="):
			routine_dir = arg.substr("--capture-routine=".length())
		elif arg.begins_with("--capture-gait="):
			gait_dir = arg.substr("--capture-gait=".length())
		elif arg == "--play-routine":
			auto_play_routine = true

	if not preview_path.is_empty() or not closeup_path.is_empty() or not audit_dir.is_empty() or not routine_dir.is_empty() or not gait_dir.is_empty():
		call_deferred("_run_cli_captures", preview_path, closeup_path, audit_dir, routine_dir, gait_dir)
	elif auto_play_routine:
		call_deferred("_start_live_routine")


func _process(delta: float) -> void:
	if _spray_active and _shower_spray_node != null and _shower_spray_node.visible:
		_spray_time += delta
		for i in range(_shower_spray_drops.size()):
			var drop := _shower_spray_drops[i]
			var phase := fmod(_spray_time * 3.4 + float(i) * 0.137, 1.0)
			drop.position.y = lerpf(2.04, 0.08, phase)

	if _routine_active:
		_step_live_routine(delta)


func _setup_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.11, 0.125, 0.145)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.76, 0.80, 0.86)
	env.ambient_light_energy = 0.36
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.90
	env.ssao_enabled = true
	env.ssao_radius = 0.35
	env.ssao_intensity = 0.80

	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	# Warm Mars-hab residential key light
	var key := DirectionalLight3D.new()
	key.name = "KeyLight"
	key.light_color = Color(1.0, 0.94, 0.87)
	key.light_energy = 0.98
	key.shadow_enabled = true
	key.shadow_bias = 0.015
	key.directional_shadow_max_distance = 14.0
	key.look_at_from_position(Vector3(2.4, 3.6, -2.5), Vector3(0.0, 1.0, -0.5), Vector3.UP)
	add_child(key)

	# Cool fill light from front-left
	var fill := OmniLight3D.new()
	fill.name = "FillLight"
	fill.light_color = Color(0.78, 0.87, 1.0)
	fill.light_energy = 0.56
	fill.omni_range = 10.0
	fill.position = Vector3(-2.6, 1.9, -2.0)
	add_child(fill)

	# Subtle warm rim light
	var rim := OmniLight3D.new()
	rim.name = "RimLight"
	rim.light_color = Color(1.0, 0.88, 0.76)
	rim.light_energy = 1.15
	rim.omni_range = 9.0
	rim.position = Vector3(-1.3, 2.3, 2.2)
	add_child(rim)


func _setup_studio_floor_and_gauge() -> void:
	_studio_root = Node3D.new()
	_studio_root.name = "StudioStage"
	add_child(_studio_root)

	# Clean studio floor disk (top exactly at y = 0.000)
	var floor_mesh := CylinderMesh.new()
	floor_mesh.top_radius = 4.5
	floor_mesh.bottom_radius = 4.5
	floor_mesh.height = 0.04
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color(0.24, 0.255, 0.275)
	floor_mat.roughness = 0.78
	var floor_mi := MeshInstance3D.new()
	floor_mi.name = "StudioFloor"
	floor_mi.mesh = floor_mesh
	floor_mi.material_override = floor_mat
	floor_mi.position = Vector3(0.0, -0.02, 0.0)
	_studio_root.add_child(floor_mi)

	# Subtle 1.68 m / 1.568 m height gauge post behind character (+Z)
	var post_mat := StandardMaterial3D.new()
	post_mat.albedo_color = Color(0.38, 0.42, 0.46)
	post_mat.roughness = 0.5
	var post := MeshInstance3D.new()
	var pm := BoxMesh.new()
	pm.size = Vector3(0.025, 1.80, 0.025)
	post.mesh = pm
	post.material_override = post_mat
	post.position = Vector3(0.62, 0.90, 0.45)
	_studio_root.add_child(post)

	for h_val in [1.568, 1.68]:
		var tick := MeshInstance3D.new()
		var tm := BoxMesh.new()
		tm.size = Vector3(0.18, 0.008, 0.012)
		tick.mesh = tm
		var tmat := StandardMaterial3D.new()
		tmat.albedo_color = Color(0.75, 0.82, 0.88) if h_val > 1.6 else Color(0.86, 0.68, 0.40)
		tick.material_override = tmat
		tick.position = Vector3(0.54, h_val, 0.45)
		_studio_root.add_child(tick)

	# Simple mattress reference platform shown only during standalone sleep inspection
	_bed_prop = Node3D.new()
	_bed_prop.name = "MattressRef"
	_bed_prop.visible = false
	_studio_root.add_child(_bed_prop)

	var mat_box := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.92, 0.16, 2.02)
	mat_box.mesh = bm
	var m_mat := StandardMaterial3D.new()
	m_mat.albedo_color = Color(0.68, 0.66, 0.62)
	m_mat.roughness = 0.92
	mat_box.material_override = m_mat
	mat_box.position = Vector3(0.0, -0.08, 0.0)
	_bed_prop.add_child(mat_box)

	var pillow := MeshInstance3D.new()
	var plm := BoxMesh.new()
	plm.size = Vector3(0.56, 0.09, 0.36)
	pillow.mesh = plm
	var p_mat := StandardMaterial3D.new()
	p_mat.albedo_color = Color(0.82, 0.80, 0.76)
	p_mat.roughness = 0.94
	pillow.material_override = p_mat
	pillow.position = Vector3(0.0, 0.025, 0.76)
	_bed_prop.add_child(pillow)


func _make_box(parent: Node3D, box_name: String, size: Vector3, pos: Vector3, color: Color, rough: float = 0.65, metal: float = 0.0, alpha: float = 1.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = box_name
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color.r, color.g, color.b, alpha)
	mat.roughness = rough
	mat.metallic = metal
	if alpha < 0.99:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


func _setup_morning_routine_diorama() -> void:
	## Compact H2-scaled hab suite diorama matching exact site_builder.gd heights:
	##  - Floor at y = 0.000
	##  - Crew bunk mattress top at y = 0.44 m (left: x = -2.05)
	##  - Shower bay with sliding ribbed-HDPE door (handle at y = 1.01 m) & wall mixer dial (y = 1.10 m) (center: x = 0.0)
	##  - Hygiene vanity counter (y = 0.875 m) with sink basin & framed wall mirror (right: x = +1.85)
	_diorama_root = Node3D.new()
	_diorama_root.name = "MorningRoutineDiorama"
	_diorama_root.visible = false
	add_child(_diorama_root)

	# Hab floor slab (top exactly at y = 0.000 m)
	_make_box(_diorama_root, "HabFloor", Vector3(6.4, 0.06, 4.8), Vector3(-0.10, -0.03, -0.45), Color(0.28, 0.295, 0.315), 0.78)
	# Subtle floor tile grid lines for crisp foot-contact readability
	for gx in range(-3, 4):
		_make_box(_diorama_root, "GridX_%d" % gx, Vector3(0.012, 0.002, 4.6), Vector3(float(gx) * 0.9, 0.0005, -0.45), Color(0.20, 0.22, 0.24), 0.85)
	for gz in range(-2, 3):
		_make_box(_diorama_root, "GridZ_%d" % gz, Vector3(6.2, 0.002, 0.012), Vector3(-0.10, 0.0005, float(gz) * 0.9 - 0.45), Color(0.20, 0.22, 0.24), 0.85)

	# Back hab bulkhead wall (z = -2.02)
	_make_box(_diorama_root, "BackWall", Vector3(6.4, 2.50, 0.08), Vector3(-0.10, 1.25, -2.02), Color(0.56, 0.58, 0.60), 0.74)

	# --- STATION 1: Crew Bunk Bed (x = -2.05, mattress top at y = 0.44 m) ---
	var bunk := Node3D.new()
	bunk.name = "CrewBunk"
	bunk.position = Vector3(-2.05, 0.0, 0.28)
	_diorama_root.add_child(bunk)
	# Frame base (y = 0..0.30)
	_make_box(bunk, "BunkFrame", Vector3(0.96, 0.30, 2.04), Vector3(0.0, 0.15, 0.0), Color(0.26, 0.29, 0.33), 0.62, 0.2)
	# Mattress (y = 0.30..0.44 -> top at exact y = 0.44 m)
	_make_box(bunk, "Mattress", Vector3(0.92, 0.14, 1.98), Vector3(0.0, 0.37, 0.0), Color(0.72, 0.71, 0.68), 0.92)
	# Folded slate duvet at foot end
	_make_box(bunk, "BlanketFold", Vector3(0.94, 0.06, 0.56), Vector3(0.0, 0.46, -0.68), Color(0.32, 0.39, 0.45), 0.90)
	# Pillow at +Z headboard end
	_make_box(bunk, "Pillow", Vector3(0.56, 0.09, 0.34), Vector3(0.0, 0.475, 0.76), Color(0.84, 0.83, 0.80), 0.94)
	# Headboard
	_make_box(bunk, "Headboard", Vector3(0.98, 0.92, 0.06), Vector3(0.0, 0.46, 1.03), Color(0.36, 0.39, 0.43), 0.65)

	# --- STATION 2: Shower Stall (centered at x = 0.0, z in [-1.96, -0.82]) ---
	var stall := Node3D.new()
	stall.name = "ShowerStall"
	_diorama_root.add_child(stall)
	# Recessed non-slip floor pan (flush at y = 0.004)
	_make_box(stall, "ShowerPan", Vector3(1.18, 0.008, 1.12), Vector3(0.0, 0.004, -1.38), Color(0.36, 0.40, 0.43), 0.68)
	# Chrome drain grate
	_make_box(stall, "DrainGrate", Vector3(0.14, 0.004, 0.14), Vector3(0.0, 0.009, -1.42), Color(0.58, 0.62, 0.66), 0.32, 0.75)
	# Left & right ceramic-composite stall side walls
	_make_box(stall, "WallLeft", Vector3(0.06, 2.30, 1.16), Vector3(-0.61, 1.15, -1.40), Color(0.68, 0.71, 0.73), 0.50)
	_make_box(stall, "WallRight", Vector3(0.06, 2.30, 1.16), Vector3(0.61, 1.15, -1.40), Color(0.68, 0.71, 0.73), 0.50)
	# Upper header track at z = -0.82
	_make_box(stall, "DoorHeaderTrack", Vector3(1.28, 0.08, 0.08), Vector3(0.0, 2.18, -0.82), Color(0.32, 0.35, 0.38), 0.38, 0.65)
	# Side vertical jamb posts
	_make_box(stall, "DoorJambL", Vector3(0.05, 2.18, 0.06), Vector3(-0.58, 1.09, -0.82), Color(0.34, 0.37, 0.40), 0.42, 0.55)
	_make_box(stall, "DoorJambR", Vector3(0.05, 2.18, 0.06), Vector3(0.58, 1.09, -0.82), Color(0.34, 0.37, 0.40), 0.42, 0.55)

	# Sliding Ribbed-HDPE / Frosted Shower Door Panel (slides along +X from 0.0 closed to +0.66 open)
	_shower_door_panel = Node3D.new()
	_shower_door_panel.name = "ShowerDoorPanel"
	_shower_door_panel.position = Vector3(0.0, 0.0, -0.82)
	stall.add_child(_shower_door_panel)
	# Semi-frosted translucent glass/HDPE panel so we can still see silhouette & door motion cleanly
	_make_box(_shower_door_panel, "DoorGlass", Vector3(1.10, 2.12, 0.024), Vector3(0.0, 1.06, 0.0), Color(0.76, 0.84, 0.88), 0.18, 0.05, 0.38)
	# Aluminum door perimeter frame
	_make_box(_shower_door_panel, "DoorFrameL", Vector3(0.04, 2.12, 0.036), Vector3(-0.54, 1.06, 0.0), Color(0.42, 0.46, 0.50), 0.35, 0.7)
	_make_box(_shower_door_panel, "DoorFrameR", Vector3(0.04, 2.12, 0.036), Vector3(0.54, 1.06, 0.0), Color(0.42, 0.46, 0.50), 0.35, 0.7)
	_make_box(_shower_door_panel, "DoorFrameT", Vector3(1.12, 0.04, 0.036), Vector3(0.0, 2.10, 0.0), Color(0.42, 0.46, 0.50), 0.35, 0.7)
	_make_box(_shower_door_panel, "DoorFrameB", Vector3(1.12, 0.04, 0.036), Vector3(0.0, 0.02, 0.0), Color(0.42, 0.46, 0.50), 0.35, 0.7)
	# Vertical grab handles on BOTH exterior (+Z) and interior (-Z) centered at exact H2 height y = 1.01 m!
	_make_box(_shower_door_panel, "HandleExt", Vector3(0.024, 0.24, 0.024), Vector3(-0.14, 1.01, 0.045), Color(0.76, 0.80, 0.84), 0.24, 0.85)
	_make_box(_shower_door_panel, "HandleInt", Vector3(0.024, 0.24, 0.024), Vector3(-0.14, 1.01, -0.045), Color(0.76, 0.80, 0.84), 0.24, 0.85)

	# Shower Back Wall Chrome Mixer Plate & Rotary Dial at exact H2 height y = 1.10 m!
	_make_box(stall, "MixerPlate", Vector3(0.16, 0.22, 0.02), Vector3(0.14, 1.10, -1.96), Color(0.72, 0.76, 0.80), 0.22, 0.85)
	_shower_valve_dial = Node3D.new()
	_shower_valve_dial.name = "ShowerValveDial"
	_shower_valve_dial.position = Vector3(0.14, 1.10, -1.93)
	stall.add_child(_shower_valve_dial)
	_make_box(_shower_valve_dial, "DialKnob", Vector3(0.065, 0.065, 0.036), Vector3(0.0, 0.0, 0.0), Color(0.84, 0.86, 0.88), 0.18, 0.90)
	_make_box(_shower_valve_dial, "DialLever", Vector3(0.018, 0.070, 0.018), Vector3(0.0, 0.035, 0.015), Color(0.24, 0.58, 0.72), 0.32, 0.40)

	# Overhead Chrome Shower Riser & Rain Head (y = 2.08 m)
	_make_box(stall, "ShowerRiser", Vector3(0.022, 0.98, 0.022), Vector3(0.0, 1.60, -1.95), Color(0.76, 0.80, 0.84), 0.20, 0.88)
	_make_box(stall, "ShowerArm", Vector3(0.022, 0.022, 0.42), Vector3(0.0, 2.09, -1.74), Color(0.76, 0.80, 0.84), 0.20, 0.88)
	_make_box(stall, "ShowerHead", Vector3(0.18, 0.025, 0.18), Vector3(0.0, 2.07, -1.52), Color(0.80, 0.84, 0.88), 0.18, 0.90)

	# Towel Hook at y = 1.44 m on right wall + hanging charcoal towel (hides when Tessa wraps it on!)
	_make_box(stall, "TowelHook", Vector3(0.04, 0.03, 0.04), Vector3(0.56, 1.44, -1.32), Color(0.76, 0.80, 0.84), 0.25, 0.85)
	_towel_on_hook = _make_box(stall, "HangingTowel", Vector3(0.05, 0.56, 0.24), Vector3(0.54, 1.15, -1.32), Color(0.20, 0.23, 0.26), 0.92)

	# Animated Water Spray Streams (visible only when shower valve is ON)
	_shower_spray_node = Node3D.new()
	_shower_spray_node.name = "ShowerSpray"
	_shower_spray_node.visible = false
	stall.add_child(_shower_spray_node)
	var drop_mat := StandardMaterial3D.new()
	drop_mat.albedo_color = Color(0.78, 0.92, 1.0, 0.42)
	drop_mat.roughness = 0.08
	drop_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	drop_mat.emission_enabled = true
	drop_mat.emission = Color(0.65, 0.84, 0.95)
	drop_mat.emission_energy_multiplier = 0.25
	var drop_mesh := BoxMesh.new()
	drop_mesh.size = Vector3(0.006, 0.22, 0.006)
	_shower_spray_drops.clear()
	for i in range(28):
		var angle := float(i) * 2.39996
		var rad := 0.02 + 0.095 * sqrt(float(i) / 28.0)
		var dmi := MeshInstance3D.new()
		dmi.mesh = drop_mesh
		dmi.material_override = drop_mat
		dmi.position = Vector3(cos(angle) * rad, 1.2, -1.52 + sin(angle) * rad)
		dmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_shower_spray_node.add_child(dmi)
		_shower_spray_drops.append(dmi)

	# --- STATION 3: Hygiene Vanity & Mirror (x = +1.85, counter top at exact H2 height y = 0.875 m) ---
	var vanity := Node3D.new()
	vanity.name = "HygieneVanity"
	vanity.position = Vector3(1.85, 0.0, -1.24)
	_diorama_root.add_child(vanity)
	# Cabinet base
	_make_box(vanity, "VanityCabinet", Vector3(0.96, 0.84, 0.54), Vector3(0.0, 0.42, 0.0), Color(0.32, 0.36, 0.40), 0.62)
	# Countertop (top at y = 0.875 m!)
	_make_box(vanity, "VanityCounter", Vector3(1.02, 0.035, 0.58), Vector3(0.0, 0.8575, 0.0), Color(0.76, 0.78, 0.80), 0.36)
	# Recessed basin rim
	_make_box(vanity, "SinkBasin", Vector3(0.46, 0.02, 0.34), Vector3(0.0, 0.876, 0.02), Color(0.86, 0.88, 0.90), 0.16)
	# Chrome faucet gooseneck
	_make_box(vanity, "FaucetPost", Vector3(0.03, 0.16, 0.03), Vector3(0.0, 0.955, -0.18), Color(0.80, 0.84, 0.88), 0.18, 0.90)
	_make_box(vanity, "FaucetSpout", Vector3(0.024, 0.024, 0.13), Vector3(0.0, 1.025, -0.12), Color(0.80, 0.84, 0.88), 0.18, 0.90)
	# Wall-mounted illuminated vanity mirror (y = 1.10..1.78 m)
	_make_box(vanity, "MirrorFrame", Vector3(0.78, 0.72, 0.035), Vector3(0.0, 1.44, -0.26), Color(0.28, 0.31, 0.35), 0.35, 0.65)
	var mirror_glass := _make_box(vanity, "MirrorGlass", Vector3(0.72, 0.66, 0.012), Vector3(0.0, 1.44, -0.24), Color(0.74, 0.82, 0.88), 0.12, 0.32)
	var m_mat := mirror_glass.material_override as StandardMaterial3D
	m_mat.metallic_specular = 0.95
	m_mat.emission_enabled = true
	m_mat.emission = Color(0.32, 0.38, 0.44)
	m_mat.emission_energy_multiplier = 0.35
	# Soft LED vanity light bar above mirror
	var led := _make_box(vanity, "MirrorLED", Vector3(0.66, 0.028, 0.04), Vector3(0.0, 1.83, -0.24), Color(1.0, 0.96, 0.90), 0.2)
	var led_mat := led.material_override as StandardMaterial3D
	led_mat.emission_enabled = true
	led_mat.emission = Color(1.0, 0.95, 0.88)
	led_mat.emission_energy_multiplier = 1.6


func _define_routine_steps() -> void:
	## Complete 13-step choreographed morning routine requested by the user:
	##  1. Getting out of bed (sleep -> wake_groggy)
	##  2. Groggily walking over to hygiene area (walk_groggy)
	##  3. Opening the shower door (door_open)
	##  4. Entering the shower (walk_groggy)
	##  5. Closing the door behind her (door_close)
	##  6. Undressing (undress -> outfit="shower")
	##  7. Turning on the shower (shower_valve_on -> spray ON)
	##  8. Cleaning herself (shower)
	##  9. Turning off the shower (shower_valve_off -> spray OFF)
	## 10. Re-dressing herself (redress_wrap -> outfit="shower_wrap")
	## 11. Opening the shower door (door_open)
	## 12. Walking out of the shower to vanity (walk)
	## 13. Brushing her teeth in front of the mirror (brush_teeth)
	_routine_steps = [
		# Note: in _update_camera(), cam_pos = target + (sin(yaw)*h, -sin(pitch)*dist, -cos(yaw)*h).
		# Diorama BackWall is at z = -2.02 and open room is on +Z, so yaw in [135..225] places camera
		# cleanly on the +Z room side looking INTO the bunk, shower stall, and vanity mirror!
		{"id": "01_wake_bed", "title": "1. Getting out of bed", "dur": 4.8, "state": "wake_groggy", "outfit": "sleepwear", "cam_target": Vector3(-1.55, 0.78, 0.15), "cam_yaw": 146.0, "cam_pitch": -14.0, "cam_dist": 2.35},
		{"id": "02_walk_hygiene", "title": "2. Groggily walking to hygiene area", "dur": 2.9, "state": "walk_groggy", "outfit": "sleepwear", "cam_target": Vector3(-0.85, 0.88, -0.25), "cam_yaw": 168.0, "cam_pitch": -10.0, "cam_dist": 2.85},
		{"id": "03_door_open_in", "title": "3. Opening the shower door", "dur": 1.8, "state": "door_open", "outfit": "sleepwear", "cam_target": Vector3(0.05, 0.96, -0.58), "cam_yaw": 152.0, "cam_pitch": -12.0, "cam_dist": 2.35},
		{"id": "04_enter_shower", "title": "4. Entering the shower", "dur": 1.6, "state": "walk_groggy", "outfit": "sleepwear", "cam_target": Vector3(0.05, 0.95, -0.92), "cam_yaw": 154.0, "cam_pitch": -12.0, "cam_dist": 2.45},
		{"id": "05_door_close_in", "title": "5. Closing the door behind her", "dur": 1.8, "state": "door_close", "outfit": "sleepwear", "cam_target": Vector3(0.0, 0.98, -1.04), "cam_yaw": 156.0, "cam_pitch": -12.0, "cam_dist": 2.45},
		{"id": "06_undress", "title": "6. Undressing in shower", "dur": 3.2, "state": "undress", "outfit": "sleepwear", "cam_target": Vector3(0.0, 1.04, -1.35), "cam_yaw": 164.0, "cam_pitch": -12.0, "cam_dist": 2.55},
		{"id": "07_valve_on", "title": "7. Turning on the shower", "dur": 1.6, "state": "shower_valve_on", "outfit": "shower", "cam_target": Vector3(0.05, 1.10, -1.42), "cam_yaw": 156.0, "cam_pitch": -10.0, "cam_dist": 2.35},
		{"id": "08_clean_self", "title": "8. Cleaning herself", "dur": 5.4, "state": "shower", "outfit": "shower", "cam_target": Vector3(0.0, 1.18, -1.42), "cam_yaw": 166.0, "cam_pitch": -8.0, "cam_dist": 2.25},
		{"id": "09_valve_off", "title": "9. Turning off the shower", "dur": 1.4, "state": "shower_valve_off", "outfit": "shower", "cam_target": Vector3(0.05, 1.10, -1.42), "cam_yaw": 156.0, "cam_pitch": -10.0, "cam_dist": 2.35},
		{"id": "10_redress_wrap", "title": "10. Re-dressing in towel wrap", "dur": 3.2, "state": "redress_wrap", "outfit": "shower", "cam_target": Vector3(0.0, 1.00, -1.38), "cam_yaw": 162.0, "cam_pitch": -10.0, "cam_dist": 2.35},
		{"id": "11_door_open_out", "title": "11. Opening the shower door", "dur": 1.8, "state": "door_open", "outfit": "shower_wrap", "cam_target": Vector3(0.0, 0.98, -1.00), "cam_yaw": 154.0, "cam_pitch": -10.0, "cam_dist": 2.40},
		{"id": "12_walk_out", "title": "12. Walking out of shower to vanity", "dur": 2.6, "state": "walk", "outfit": "shower_wrap", "cam_target": Vector3(0.95, 0.90, -0.45), "cam_yaw": 168.0, "cam_pitch": -10.0, "cam_dist": 2.75},
		{"id": "13_brush_teeth", "title": "13. Brushing teeth in front of mirror", "dur": 4.2, "state": "brush_teeth", "outfit": "shower_wrap", "cam_target": Vector3(1.82, 1.24, -0.75), "cam_yaw": 134.0, "cam_pitch": -8.0, "cam_dist": 1.90},
	]


func _apply_routine_moment(step_idx: int, local_t: float) -> void:
	## Deterministic placement of Tessa, door, valve, spray & outfit at any (step_idx, local_t).
	## Drives BOTH real-time interactive playback and exact CLI storyboard capture!
	var step := _routine_steps[step_idx]
	var dur: float = step["dur"]
	var u := clampf(local_t / maxf(dur, 0.001), 0.0, 1.0)
	var id: String = step["id"]

	# Default prop states per step
	var door_open_amt := 0.0
	var valve_rot_deg := 0.0
	var spray_on := false
	var towel_hanging := true
	var outfit: String = step["outfit"]
	var pos := Vector3.ZERO
	var yaw_rad := 0.0  # 0 => facing -Z (character forward)

	match id:
		"01_wake_bed":
			# Lying supine on y=0.44 mattress at t=0..0.7, then swinging legs cleanly off the RIGHT (+X) side edge
			# of the bunk so hips rest on mattress edge (x=-1.55) and bare feet plant flat on floor y=0.000!
			var off_u := clampf((local_t - 0.70) / 1.25, 0.0, 1.0)
			var off_s := off_u * off_u * (3.0 - 2.0 * off_u)
			pos = Vector3(lerpf(-2.05, -1.46, off_s), lerpf(0.455, 0.0, off_s), lerpf(0.28, 0.05, off_s))
			yaw_rad = lerpf(0.0, -PI * 0.5, off_s)  # Turns to face +X toward hygiene bay
		"02_walk_hygiene":
			# Walk groggily from bunk side (-1.46, 0, 0.05) to outside shower door (0.0, 0, -0.38)
			if u < 0.84:
				var wu := u / 0.84
				pos = Vector3(lerpf(-1.46, 0.0, wu), 0.0, lerpf(0.05, -0.38, wu))
				yaw_rad = -PI * 0.5 - 0.28  # Angled cleanly toward shower door
			else:
				var tu := (u - 0.84) / 0.16
				pos = Vector3(0.0, 0.0, -0.38)
				yaw_rad = lerpf(-PI * 0.5 - 0.28, 0.0, tu)  # Turn to face shower door (-Z)
		"03_door_open_in":
			pos = Vector3(0.0, 0.0, -0.38)
			yaw_rad = 0.0
			var su := clampf((u - 0.32) / 0.40, 0.0, 1.0)
			door_open_amt = su * su * (3.0 - 2.0 * su)
		"04_enter_shower":
			door_open_amt = 1.0
			if u < 0.76:
				var wu := u / 0.76
				pos = Vector3(0.0, 0.0, lerpf(-0.38, -1.36, wu))
				yaw_rad = 0.0
			else:
				var tu := (u - 0.76) / 0.24
				pos = Vector3(0.0, 0.0, lerpf(-1.36, -1.26, tu))
				yaw_rad = lerpf(0.0, PI, tu)  # Turn around to face +Z door
		"05_door_close_in":
			pos = Vector3(0.0, 0.0, -1.26)
			yaw_rad = PI  # Facing +Z toward door at z=-0.82
			var su := clampf((u - 0.32) / 0.40, 0.0, 1.0)
			door_open_amt = 1.0 - (su * su * (3.0 - 2.0 * su))
		"06_undress":
			pos = Vector3(0.0, 0.0, -1.48)
			yaw_rad = 0.0  # Facing back shower wall (-Z)
			outfit = "sleepwear" if local_t < 1.55 else "shower"
		"07_valve_on":
			pos = Vector3(0.0, 0.0, -1.48)
			yaw_rad = 0.0
			outfit = "shower"
			var vu := clampf((u - 0.34) / 0.34, 0.0, 1.0)
			valve_rot_deg = lerpf(0.0, -58.0, vu)
			spray_on = vu > 0.45
		"08_clean_self":
			pos = Vector3(0.0, 0.0, -1.48)
			yaw_rad = 0.0
			outfit = "shower"
			valve_rot_deg = -58.0
			spray_on = true
		"09_valve_off":
			pos = Vector3(0.0, 0.0, -1.48)
			yaw_rad = 0.0
			outfit = "shower"
			var vu := clampf((u - 0.34) / 0.30, 0.0, 1.0)
			valve_rot_deg = lerpf(-58.0, 0.0, vu)
			spray_on = vu < 0.55
		"10_redress_wrap":
			pos = Vector3(0.0, 0.0, -1.46)
			yaw_rad = 0.0
			var wrapped := local_t >= 1.15
			outfit = "shower_wrap" if wrapped else "shower"
			towel_hanging = not wrapped
		"11_door_open_out":
			pos = Vector3(0.0, 0.0, -1.26)
			yaw_rad = PI  # Facing +Z toward door
			outfit = "shower_wrap"
			towel_hanging = false
			var su := clampf((u - 0.32) / 0.40, 0.0, 1.0)
			door_open_amt = su * su * (3.0 - 2.0 * su)
		"12_walk_out":
			door_open_amt = 1.0
			outfit = "shower_wrap"
			towel_hanging = false
			if u < 0.34:
				var wu := u / 0.34
				pos = Vector3(0.0, 0.0, lerpf(-1.26, -0.35, wu))
				yaw_rad = PI  # Walking out (+Z)
			elif u < 0.88:
				var wu := (u - 0.34) / 0.54
				pos = Vector3(lerpf(0.0, 1.85, wu), 0.0, -0.35)
				yaw_rad = -PI * 0.5  # Walking right (+X) toward vanity
			else:
				var tu := (u - 0.88) / 0.12
				pos = Vector3(1.85, 0.0, lerpf(-0.35, -0.58, tu))
				yaw_rad = lerpf(-PI * 0.5, 0.0, tu)  # Facing vanity mirror (-Z)
		"13_brush_teeth":
			door_open_amt = 1.0
			pos = Vector3(1.85, 0.0, -0.58)
			yaw_rad = 0.0  # Facing vanity mirror (-Z)
			outfit = "shower_wrap"
			towel_hanging = false

	_rig.position = pos
	_rig.rotation = Vector3(0.0, yaw_rad, 0.0)
	_rig.call("set_outfit", outfit)
	if _shower_door_panel != null:
		_shower_door_panel.position.x = door_open_amt * 0.68
	if _shower_valve_dial != null:
		_shower_valve_dial.rotation_degrees.z = valve_rot_deg
	_spray_active = spray_on
	if _shower_spray_node != null:
		_shower_spray_node.visible = spray_on
	if _towel_on_hook != null:
		_towel_on_hook.visible = towel_hanging


func _start_live_routine() -> void:
	_routine_active = true
	_routine_step_idx = 0
	_routine_t = 0.0
	if _studio_root != null:
		_studio_root.visible = false
	if _diorama_root != null:
		_diorama_root.visible = true
	_enter_routine_step(0)


func _stop_live_routine() -> void:
	_routine_active = false
	_routine_step_idx = -1
	_spray_active = false
	if _shower_spray_node != null:
		_shower_spray_node.visible = false
	if _diorama_root != null:
		_diorama_root.visible = false
	if _studio_root != null:
		_studio_root.visible = true
	_rig.transform = Transform3D.IDENTITY
	_target_pos = Vector3(0.0, 0.96, 0.0)
	_yaw_deg = -24.0
	_pitch_deg = -6.0
	_dist = 2.35
	_update_camera()
	if _routine_label != null:
		_routine_label.text = "Press [M] or 'Play Full Routine' for the 13-step Morning Routine Showcase"
	_refresh_info()


func _enter_routine_step(idx: int) -> void:
	_routine_step_idx = idx
	_routine_t = 0.0
	var step := _routine_steps[idx]
	_rig.call("set_outfit", step["outfit"])
	_rig.call("play_state", step["state"], 0.18)
	if step["state"] == "walk_groggy":
		_rig.call("set_move_speed", 0.72)
	elif step["state"] == "walk":
		_rig.call("set_move_speed", 1.15)
	_apply_routine_moment(idx, 0.0)
	if _routine_label != null:
		_routine_label.text = "Morning Routine: %s" % step["title"]
	_refresh_info()


func _step_live_routine(delta: float) -> void:
	if _routine_step_idx < 0 or _routine_step_idx >= _routine_steps.size():
		_stop_live_routine()
		return
	var step := _routine_steps[_routine_step_idx]
	_routine_t += delta
	_apply_routine_moment(_routine_step_idx, _routine_t)

	# Smoothly glide camera to frame active station unless user is orbiting
	if not _dragging:
		_target_pos = _target_pos.lerp(step["cam_target"], clampf(delta * 3.5, 0.0, 1.0))
		_yaw_deg = lerpf(_yaw_deg, step["cam_yaw"], clampf(delta * 3.0, 0.0, 1.0))
		_pitch_deg = lerpf(_pitch_deg, step["cam_pitch"], clampf(delta * 3.0, 0.0, 1.0))
		_dist = lerpf(_dist, step["cam_dist"], clampf(delta * 3.0, 0.0, 1.0))
		_update_camera()

	if _routine_t >= float(step["dur"]):
		var next_idx := _routine_step_idx + 1
		if next_idx < _routine_steps.size():
			_enter_routine_step(next_idx)
		else:
			# Loop back to step 0 cleanly after finishing toothbrushing
			_enter_routine_step(0)


func _setup_camera() -> void:
	_cam_pivot = Node3D.new()
	_cam_pivot.name = "CameraPivot"
	add_child(_cam_pivot)

	_camera = Camera3D.new()
	_camera.name = "PreviewCamera"
	_camera.fov = 36.0
	_camera.near = 0.05
	_camera.far = 50.0
	_cam_pivot.add_child(_camera)


func _spawn_rig() -> void:
	_rig = CrewVisualRigScene.instantiate()
	_rig.name = "TessaRig"
	add_child(_rig)
	_rig.call("set_outfit", OUTFITS[_outfit_idx])
	_rig.call("play_state", "idle", 0.0)


func _build_hud() -> void:
	_hud = CanvasLayer.new()
	_hud.name = "PreviewHUD"
	add_child(_hud)

	var panel := PanelContainer.new()
	panel.position = Vector2(16, 16)
	_hud.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	panel.add_child(vbox)

	var title := Label.new()
	title.text = "Watney Protocol — Dr. Tessa Lindholm (1.68 m, 14 Animations)"
	vbox.add_child(title)

	_info_label = Label.new()
	vbox.add_child(_info_label)

	_routine_label = Label.new()
	_routine_label.text = "Press [M] or 'Play Full Routine' for the 13-step Morning Routine Showcase"
	vbox.add_child(_routine_label)

	# Row 1 of states (7 clips)
	var state_row1 := HBoxContainer.new()
	vbox.add_child(state_row1)
	for i in range(0, 7):
		var st: String = STATES[i]
		var btn := Button.new()
		btn.text = "%d:%s" % [i + 1, st]
		btn.pressed.connect(func() -> void: _select_state(st))
		state_row1.add_child(btn)

	# Row 2 of states (7 clips)
	var state_row2 := HBoxContainer.new()
	vbox.add_child(state_row2)
	for i in range(7, STATES.size()):
		var st: String = STATES[i]
		var btn := Button.new()
		btn.text = st
		btn.pressed.connect(func() -> void: _select_state(st))
		state_row2.add_child(btn)

	var outfit_row := HBoxContainer.new()
	vbox.add_child(outfit_row)
	for oi in range(OUTFITS.size()):
		var oid: String = OUTFITS[oi]
		var btn := Button.new()
		btn.text = oid
		btn.pressed.connect(func() -> void: _select_outfit(oi))
		outfit_row.add_child(btn)

	var routine_btn := Button.new()
	routine_btn.text = "Play Full 13-Step Routine (M)"
	routine_btn.pressed.connect(func() -> void:
		if _routine_active:
			_stop_live_routine()
		else:
			_start_live_routine()
	)
	outfit_row.add_child(routine_btn)


func _select_state(st: String) -> void:
	if _rig == null:
		return
	if _routine_active:
		_stop_live_routine()
	_rig.call("play_state", st, 0.20)
	var on_bed := (st == "sleep")
	if _bed_prop != null:
		_bed_prop.visible = on_bed
	if on_bed:
		_rig.transform = _rig.call("get_bed_pose_offset")
		_target_pos = Vector3(0.0, 0.24, 0.0)
	else:
		_rig.transform = Transform3D.IDENTITY
		_target_pos = Vector3(0.0, 0.96, 0.0)
	_update_camera()
	_refresh_info()


func _select_outfit(idx: int) -> void:
	_outfit_idx = posmod(idx, OUTFITS.size())
	if _rig != null:
		_rig.call("set_outfit", OUTFITS[_outfit_idx])
	_refresh_info()


func _refresh_info() -> void:
	if _info_label == null or _rig == null:
		return
	var stats: Dictionary = _rig.call("get_mesh_stats")
	var st: String = _rig.call("get_current_state")
	var of: String = _rig.call("get_current_outfit")
	var eh: float = _rig.call("get_eye_height")
	_info_label.text = "State: %s | Outfit: %s | EyeH: %.3fm | Active: %d tris, %d draws, %d bones" % [
		st, of, eh,
		int(stats.get("active_tris", 0)),
		int(stats.get("active_draw_calls", 0)),
		int(stats.get("bone_count", 0)),
	]


func _update_camera() -> void:
	if _cam_pivot == null or _camera == null:
		return
	# Character faces -Z, so camera looking from -Z toward target sees her FRONT
	var yaw := deg_to_rad(_yaw_deg)
	var pitch := deg_to_rad(_pitch_deg)
	var horiz := cos(pitch) * _dist
	var cam_pos := _target_pos + Vector3(
		sin(yaw) * horiz,
		-sin(pitch) * _dist,
		-cos(yaw) * horiz
	)
	_camera.look_at_from_position(cam_pos, _target_pos, Vector3.UP)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_dist = clampf(_dist - 0.18, 0.55, 6.0)
			_update_camera()
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_dist = clampf(_dist + 0.18, 0.55, 6.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		var mm := event as InputEventMouseMotion
		_yaw_deg -= mm.relative.x * 0.45
		_pitch_deg = clampf(_pitch_deg - mm.relative.y * 0.35, -65.0, 35.0)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		var ke := event as InputEventKey
		if ke.keycode >= KEY_1 and ke.keycode <= KEY_9:
			var idx := int(ke.keycode - KEY_1)
			if idx < STATES.size():
				_select_state(STATES[idx])
		elif ke.keycode == KEY_O:
			_select_outfit(_outfit_idx + 1)
		elif ke.keycode == KEY_M:
			if _routine_active:
				_stop_live_routine()
			else:
				_start_live_routine()
		elif ke.keycode == KEY_R:
			_yaw_deg = -24.0
			_pitch_deg = -6.0
			_dist = 2.35
			_target_pos = Vector3(0.0, 0.96, 0.0)
			_update_camera()


# ---------------------------------------------------------------------------
# Automated Screenshot Verification Helpers (CLI)
# ---------------------------------------------------------------------------
func _wait_frames(count: int) -> void:
	for _i in range(count):
		await get_tree().process_frame


func _save_viewport(path: String) -> void:
	var dir := path.get_base_dir()
	if not dir.is_empty():
		DirAccess.make_dir_recursive_absolute(dir)
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(path)
	print("Saved screenshot: %s (err=%d, %dx%d)" % [path, err, img.get_width(), img.get_height()])


func _run_cli_captures(preview_path: String, closeup_path: String, audit_dir: String, routine_dir: String, gait_dir: String = "") -> void:
	if _hud != null:
		_hud.visible = false

	# Warm up TAA & Forward+ shader pipeline and measure sustained GPU FPS
	await _wait_frames(18)
	var t0 := Time.get_ticks_usec()
	const BENCH_FRAMES := 60
	await _wait_frames(BENCH_FRAMES)
	var elapsed_s := float(Time.get_ticks_usec() - t0) / 1_000_000.0
	var avg_fps := float(BENCH_FRAMES) / maxf(elapsed_s, 0.0001)
	var avg_ms := (elapsed_s * 1000.0) / float(BENCH_FRAMES)
	print("GPU_BENCH: %.1f FPS (%.2f ms/frame over %d frames, %dx%d, MSAA4x+TAA)" % [
		avg_fps, avg_ms, BENCH_FRAMES,
		get_viewport().size.x, get_viewport().size.y,
	])

	if not preview_path.is_empty():
		await _capture_preview_shot(preview_path)
	if not closeup_path.is_empty():
		await _capture_closeup_shot(closeup_path)
	if not audit_dir.is_empty():
		await _capture_audit_shots(audit_dir)
	if not routine_dir.is_empty():
		await _capture_routine_shots(routine_dir)
	if not gait_dir.is_empty():
		await _capture_gait_shots(gait_dir)

	get_tree().quit(0)


func _capture_preview_shot(out_path: String) -> void:
	if _studio_root != null:
		_studio_root.visible = true
	if _diorama_root != null:
		_diorama_root.visible = false
	_rig.call("set_outfit", "sleepwear")
	_rig.call("play_state", "idle", 0.0)
	var ap := _rig.get("_anim_player") as AnimationPlayer
	if ap != null:
		ap.seek(0.25, true)
		ap.pause()
	_rig.transform = Transform3D.IDENTITY
	_yaw_deg = -22.0
	_pitch_deg = -3.0
	_dist = 2.82
	_target_pos = Vector3(0.0, 0.86, 0.0)
	_update_camera()
	await _wait_frames(14)
	_save_viewport(out_path)


func _capture_closeup_shot(out_path: String) -> void:
	if _studio_root != null:
		_studio_root.visible = true
	if _diorama_root != null:
		_diorama_root.visible = false
	_rig.call("set_outfit", "sleepwear")
	_rig.call("play_state", "idle", 0.0)
	var ap := _rig.get("_anim_player") as AnimationPlayer
	if ap != null:
		ap.seek(0.25, true)
		ap.pause()
	_rig.transform = Transform3D.IDENTITY
	_yaw_deg = -16.0
	_pitch_deg = -2.0
	_dist = 0.82
	_target_pos = Vector3(0.0, 1.50, 0.0)
	_update_camera()
	await _wait_frames(14)
	_save_viewport(out_path)


func _capture_audit_shots(out_dir: String) -> void:
	if _studio_root != null:
		_studio_root.visible = true
	if _diorama_root != null:
		_diorama_root.visible = false

	var shots := [
		# [filename, outfit, state, seek_t, yaw, pitch, dist, target_y, on_bed]
		["01_face_smooth_closeup.png", "sleepwear", "idle", 0.25, -16.0, -2.0, 0.78, 1.51, false],
		["02_towel_front_3q.png", "shower_wrap", "idle", 0.25, -24.0, -4.0, 2.30, 0.92, false],
		["03_towel_side_fit.png", "shower_wrap", "idle", 0.25, -78.0, -4.0, 2.25, 0.94, false],
		["04_feet_floor_idle.png", "sleepwear", "idle", 0.25, -35.0, -8.0, 1.05, 0.16, false],
		["05_feet_floor_walk.png", "sleepwear", "walk", 0.16, -68.0, -6.0, 1.25, 0.20, false],
		["06_wake_eyerub_closeup.png", "sleepwear", "wake_groggy", 2.70, -34.0, -6.0, 1.35, 1.05, false],
		["07_shower_wash_closeup.png", "shower_wrap", "shower", 0.80, -32.0, -4.0, 1.55, 1.24, false],
		["08_brush_teeth_closeup.png", "shower_wrap", "brush_teeth", 0.45, -34.0, -4.0, 1.30, 1.38, false],
		["09_duty_jumpsuit.png", "duty_jumpsuit", "idle", 0.25, -24.0, -4.0, 2.55, 0.90, false],
	]

	var ap := _rig.get("_anim_player") as AnimationPlayer
	for s in shots:
		var fname: String = s[0]
		var outfit: String = s[1]
		var st: String = s[2]
		var seek_t: float = s[3]
		_rig.call("set_outfit", outfit)
		_rig.call("play_state", st, 0.0)
		var on_bed: bool = s[8]
		if _bed_prop != null:
			_bed_prop.visible = on_bed
		_rig.transform = _rig.call("get_bed_pose_offset") if on_bed else Transform3D.IDENTITY
		if ap != null:
			ap.seek(seek_t, true)
			ap.pause()
		_yaw_deg = s[4]
		_pitch_deg = s[5]
		_dist = s[6]
		_target_pos = Vector3(0.0, s[7], 0.0)
		_update_camera()
		await _wait_frames(12)
		_save_viewport(out_dir.path_join(fname))

	for oid in OUTFITS:
		_rig.call("set_outfit", oid)
		await _wait_frames(2)
		var stats: Dictionary = _rig.call("get_mesh_stats")
		print("OUTFIT_STATS %s: %s" % [oid, JSON.stringify(stats)])


func _capture_routine_shots(out_dir: String) -> void:
	## Captures all 13 choreographed steps of the full morning routine inside the H2 diorama!
	if _studio_root != null:
		_studio_root.visible = false
	if _diorama_root != null:
		_diorama_root.visible = true

	# [step_idx, local_t, filename, cam_target, cam_yaw, cam_pitch, cam_dist]
	# All diorama cameras sit on the open +Z room side (yaw in [125..220]) looking cleanly INTO the hab!
	var key_frames := [
		[0, 2.70, "01_wake_bed_eyerub.png", Vector3(-1.55, 0.72, 0.08), 144.0, -10.0, 2.20],
		[1, 1.30, "02_walk_groggy.png", Vector3(-0.78, 0.86, -0.18), 166.0, -8.0, 2.55],
		[2, 0.96, "03_door_open_in.png", Vector3(0.06, 0.96, -0.60), 148.0, -10.0, 2.25],
		[3, 0.58, "04_enter_shower.png", Vector3(0.05, 0.95, -0.92), 152.0, -10.0, 2.35],
		[4, 0.96, "05_door_close_in.png", Vector3(0.0, 0.98, -1.04), 154.0, -10.0, 2.35],
		[5, 1.05, "06_undress.png", Vector3(0.0, 1.04, -1.35), 162.0, -10.0, 2.45],
		[6, 0.86, "07_valve_on.png", Vector3(0.06, 1.12, -1.44), 152.0, -8.0, 2.25],
		[7, 0.82, "08_clean_self.png", Vector3(0.0, 1.18, -1.42), 166.0, -8.0, 2.15],
		[8, 0.68, "09_valve_off.png", Vector3(0.06, 1.12, -1.44), 152.0, -8.0, 2.25],
		[9, 1.85, "10_redress_wrap.png", Vector3(0.0, 1.00, -1.38), 160.0, -8.0, 2.25],
		[10, 0.96, "11_door_open_out.png", Vector3(0.0, 0.98, -1.04), 150.0, -10.0, 2.35],
		[11, 1.45, "12_walk_out_vanity.png", Vector3(0.85, 0.90, -0.45), 166.0, -8.0, 2.65],
		[12, 0.45, "13_brush_teeth_mirror.png", Vector3(1.85, 1.24, -0.82), 130.0, -8.0, 1.80],
	]

	var ap := _rig.get("_anim_player") as AnimationPlayer
	for kf in key_frames:
		var sidx: int = kf[0]
		var lt: float = kf[1]
		var fname: String = kf[2]
		var step := _routine_steps[sidx]
		_rig.call("play_state", step["state"], 0.0)
		_apply_routine_moment(sidx, lt)
		if ap != null:
			var anim_len: float = _rig.call("get_animation_length", step["state"])
			ap.seek(fmod(lt, maxf(anim_len, 0.01)), true)
			ap.pause()
		_target_pos = kf[3]
		_yaw_deg = kf[4]
		_pitch_deg = kf[5]
		_dist = kf[6]
		_update_camera()
		await _wait_frames(12)
		_save_viewport(out_dir.path_join(fname))


func _capture_gait_shots(out_dir: String) -> void:
	## Captures 8 evenly spaced frames of the full stride cycle from Side + 3/4 views
	## plus barefoot/towel checks to verify natural human gait & 0 mm ground contact.
	if _studio_root != null:
		_studio_root.visible = true
	if _diorama_root != null:
		_diorama_root.visible = false
	if _bed_prop != null:
		_bed_prop.visible = false
	for ch in _studio_root.get_children():
		if ch.name != "StudioFloor" and ch != _bed_prop:
			ch.visible = false

	# Add crisp 0.25m floor stride grid lines at y = 0.0004 for ground-contact readability
	var gait_grid := Node3D.new()
	gait_grid.name = "GaitFloorGrid"
	_studio_root.add_child(gait_grid)
	for gi in range(-8, 9):
		var col := Color(0.50, 0.56, 0.62) if gi % 4 == 0 else Color(0.34, 0.37, 0.40)
		_make_box(gait_grid, "GZ_%d" % gi, Vector3(2.2, 0.001, 0.008), Vector3(0.0, 0.0005, float(gi) * 0.25), col, 0.85)
	for gi in range(-4, 5):
		_make_box(gait_grid, "GX_%d" % gi, Vector3(0.008, 0.001, 4.0), Vector3(float(gi) * 0.25, 0.0005, 0.0), Color(0.32, 0.35, 0.38), 0.85)

	var ap := _rig.get("_anim_player") as AnimationPlayer
	_rig.transform = Transform3D.IDENTITY

	# 1) 8 frames of normal walk (duty_jumpsuit with shoes): Side profile (yaw=-90)
	_rig.call("set_outfit", "duty_jumpsuit")
	_rig.call("play_state", "walk", 0.0)
	var walk_len: float = maxf(float(_rig.call("get_animation_length", "walk")), 0.01)
	for i in range(8):
		var u := float(i) / 8.0
		if ap != null:
			ap.seek(u * walk_len, true)
			ap.pause()
		_yaw_deg = -90.0
		_pitch_deg = -2.0
		_dist = 2.95
		_target_pos = Vector3(0.0, 0.86, 0.0)
		_update_camera()
		await _wait_frames(8)
		_save_viewport(out_dir.path_join("walk_side_%02d.png" % i))

	# 2) 8 frames of normal walk (duty_jumpsuit): 3/4 view (yaw=-38)
	for i in range(8):
		var u := float(i) / 8.0
		if ap != null:
			ap.seek(u * walk_len, true)
			ap.pause()
		_yaw_deg = -38.0
		_pitch_deg = -4.0
		_dist = 2.90
		_target_pos = Vector3(0.0, 0.86, 0.0)
		_update_camera()
		await _wait_frames(8)
		_save_viewport(out_dir.path_join("walk_3q_%02d.png" % i))

	# 3) 4 frames of walk_groggy (sleepwear barefoot): side + 3/4
	_rig.call("set_outfit", "sleepwear")
	_rig.call("play_state", "walk_groggy", 0.0)
	var groggy_len: float = maxf(float(_rig.call("get_animation_length", "walk_groggy")), 0.01)
	for i in range(4):
		var u := float(i) / 4.0
		if ap != null:
			ap.seek(u * groggy_len, true)
			ap.pause()
		_yaw_deg = -75.0
		_pitch_deg = -3.0
		_dist = 2.85
		_target_pos = Vector3(0.0, 0.86, 0.0)
		_update_camera()
		await _wait_frames(8)
		_save_viewport(out_dir.path_join("groggy_side_%02d.png" % i))

	# 4) 2 frames of shower_wrap walk (checking towel clearance & barefoot ground contact)
	_rig.call("set_outfit", "shower_wrap")
	_rig.call("play_state", "walk", 0.0)
	for i in range(2):
		var u := 0.0 if i == 0 else 0.375
		if ap != null:
			ap.seek(u * walk_len, true)
			ap.pause()
		_yaw_deg = -48.0
		_pitch_deg = -4.0
		_dist = 2.65
		_target_pos = Vector3(0.0, 0.86, 0.0)
		_update_camera()
		await _wait_frames(8)
		_save_viewport(out_dir.path_join("towel_walk_%02d.png" % i))

	gait_grid.queue_free()
