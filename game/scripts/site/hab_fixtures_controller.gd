class_name HabFixturesController
extends Node3D
## Centralized O(1) Interactive Habitat Fixtures Controller across ALL habs (H1–H6).
##
## Registered in group "hab_fixtures" and manages:
##   - Hinged Berth Wardrobe upper doors ("<hab>:berth<1..4>", +/-78 deg, 0.45 s)
##   - Hinged Galley Fridge upper door + interior light strip ("<hab>", +82 deg, 0.45 s)
##   - Hygiene Pod stall slide doors ("<hab>:hyg_w" / "<hab>:hyg_e", "shower" | "toilet")
##   - Hinged Vacuum Toilet lid (+86 deg upright / 0 deg closed, 0.35 s)
##   - Animated Rainhead Shower Spray + rising steam wisps & draped chrome-peg Bath Towel
##   - Animated Vanity & Galley Gooseneck Faucet Water Streams ("<hab>:hyg_w|hyg_e|galley_sink")
##
## 144 Hz Performance Discipline:
##   - All water streams, steam plumes, fridge lights, and hung towels default to visible = false.
##   - set_process(false) whenever no doors/lids are swinging and no water VFX are running (0.00 ms idle).
##   - All animated meshes & pivots are tagged meta "no_batch" = true and share cached procedural textures.

const WARDROBE_OPEN_DEG := 78.0
const WARDROBE_SWING_SECONDS := 0.45

const FRIDGE_OPEN_DEG := 82.0
const FRIDGE_SWING_SECONDS := 0.45

const TOILET_LID_OPEN_DEG := 86.0
const TOILET_LID_SWING_SECONDS := 0.35

const FAUCET_UV_SCROLL_SPEED := 3.6
const SHOWER_UV_SCROLL_SPEED := 2.8

## Cached shared procedural VFX textures & materials (100% shared GPU buffers across all 6 habs)
static var _vfx_faucet_tex: ImageTexture = null
static var _vfx_shower_tex: ImageTexture = null
static var _vfx_splash_tex: ImageTexture = null
static var _vfx_mist_tex: ImageTexture = null

static var _mat_faucet_core: StandardMaterial3D = null
static var _mat_faucet_sheath: StandardMaterial3D = null
static var _mat_faucet_splash: StandardMaterial3D = null
static var _mat_shower_jet: StandardMaterial3D = null
static var _mat_shower_veil: StandardMaterial3D = null
static var _mat_shower_splash: StandardMaterial3D = null
static var _mat_shower_mist: StandardMaterial3D = null

## O(1) fixture registries
var _wardrobes: Dictionary = {}      # "<hab>:berth<N>" -> Dictionary
var _fridges: Dictionary = {}        # "<hab>" -> Dictionary
var _hygiene_pods: Dictionary = {}   # "<hab>:hyg_w|hyg_e" -> Dictionary
var _faucets: Dictionary = {}        # "<hab>:hyg_w|hyg_e|galley_sink" -> Dictionary

## Active-only tracking sets (zero work when empty!)
var _anim_wardrobes: Dictionary = {}
var _anim_fridges: Dictionary = {}
var _anim_toilet_lids: Dictionary = {}
var _active_showers: Dictionary = {}
var _active_faucets: Dictionary = {}

var _vfx_time: float = 0.0


class FixtureInteractable extends StaticBody3D:
	## Lightweight Layer-2 raycast-only interactable for player-accessible fixtures (e.g. player wardrobe).
	var controller: HabFixturesController = null
	var fixture_kind: String = ""
	var fixture_key: String = ""
	var open_label: String = "Open"
	var close_label: String = "Close"

	func get_prompt_text() -> String:
		if controller == null:
			return ""
		var is_open := false
		if fixture_kind == "wardrobe":
			is_open = controller.is_wardrobe_open(fixture_key)
		elif fixture_kind == "fridge":
			is_open = controller.is_fridge_open(fixture_key)
		return "[F] / Click: %s" % (close_label if is_open else open_label)

	func get_prompt() -> String:
		return get_prompt_text()

	func interact() -> void:
		if controller == null:
			return
		if fixture_kind == "wardrobe":
			var next_open := not controller.is_wardrobe_open(fixture_key)
			controller.set_wardrobe_open(fixture_key, next_open, false)
		elif fixture_kind == "fridge":
			var next_open := not controller.is_fridge_open(fixture_key)
			controller.set_fridge_open(fixture_key, next_open, false)


func _ready() -> void:
	if not is_in_group("hab_fixtures"):
		add_to_group("hab_fixtures")
	set_process(false)


# ==============================================================================
# 1. HINGED BERTH WARDROBE DOORS
# ==============================================================================

func register_wardrobe(key: String, door_l_pivot: Node3D, door_r_pivot: Node3D) -> void:
	if key.is_empty():
		return
	_wardrobes[key] = {
		"door_l": door_l_pivot,
		"door_r": door_r_pivot,
		"open": false,
		"t": 0.0,
		"target": 0.0,
	}
	_apply_wardrobe_pose(_wardrobes[key] as Dictionary)


func set_wardrobe_open(key: String, open: bool, instant: bool = false) -> void:
	if not _wardrobes.has(key):
		return
	var rec: Dictionary = _wardrobes[key] as Dictionary
	var target := 1.0 if open else 0.0
	rec["open"] = open
	rec["target"] = target
	if instant or is_equal_approx(float(rec["t"]), target):
		rec["t"] = target
		_anim_wardrobes.erase(key)
		_apply_wardrobe_pose(rec)
		_refresh_process_state()
		return
	_anim_wardrobes[key] = true
	set_process(true)


func is_wardrobe_open(key: String) -> bool:
	if not _wardrobes.has(key):
		return false
	return bool((_wardrobes[key] as Dictionary).get("open", false))


func _apply_wardrobe_pose(rec: Dictionary) -> void:
	var ease_t := _smoothstep01(float(rec.get("t", 0.0)))
	var angle := WARDROBE_OPEN_DEG * ease_t
	var dl: Node3D = rec.get("door_l", null) as Node3D
	var dr: Node3D = rec.get("door_r", null) as Node3D
	if dl != null and is_instance_valid(dl):
		# Left door (hinge at -X edge, extends +X) swings outward (+Z) via negative Y rotation
		dl.rotation_degrees.y = -angle
	if dr != null and is_instance_valid(dr):
		# Right door (hinge at +X edge, extends -X) swings outward (+Z) via positive Y rotation
		dr.rotation_degrees.y = angle


# ==============================================================================
# 2. HINGED GALLEY FRIDGE UPPER DOOR & INTERIOR LIGHT STRIP
# ==============================================================================

func register_fridge(hab_name: String, door_pivot: Node3D, interior_light_emissive: Node3D) -> void:
	if hab_name.is_empty():
		return
	_fridges[hab_name] = {
		"door": door_pivot,
		"light": interior_light_emissive,
		"open": false,
		"t": 0.0,
		"target": 0.0,
	}
	_apply_fridge_pose(_fridges[hab_name] as Dictionary)


func set_fridge_open(hab_name: String, open: bool, instant: bool = false) -> void:
	if not _fridges.has(hab_name):
		return
	var rec: Dictionary = _fridges[hab_name] as Dictionary
	var target := 1.0 if open else 0.0
	rec["open"] = open
	rec["target"] = target
	if instant or is_equal_approx(float(rec["t"]), target):
		rec["t"] = target
		_anim_fridges.erase(hab_name)
		_apply_fridge_pose(rec)
		_refresh_process_state()
		return
	_anim_fridges[hab_name] = true
	_apply_fridge_pose(rec) # Light turns on immediately as door starts opening
	set_process(true)


func is_fridge_open(hab_name: String) -> bool:
	if not _fridges.has(hab_name):
		return false
	return bool((_fridges[hab_name] as Dictionary).get("open", false))


func _apply_fridge_pose(rec: Dictionary) -> void:
	var raw_t := float(rec.get("t", 0.0))
	var ease_t := _smoothstep01(raw_t)
	var door: Node3D = rec.get("door", null) as Node3D
	if door != null and is_instance_valid(door):
		# Hinge at North (+Z) edge, door extends -Z; +Y rotation swings cleanly outward into -X galley aisle
		door.rotation_degrees.y = FRIDGE_OPEN_DEG * ease_t
	var light_node: Node3D = rec.get("light", null) as Node3D
	if light_node != null and is_instance_valid(light_node):
		var is_lit := (raw_t > 0.04) or bool(rec.get("open", false))
		light_node.visible = is_lit
		var f_omni := light_node.get_node_or_null("FridgeInteriorOmni") as OmniLight3D
		if f_omni != null:
			var open_e := float(f_omni.get_meta("open_energy", 0.34))
			f_omni.light_energy = (open_e * maxf(ease_t, 0.25)) if is_lit else 0.0


# ==============================================================================
# 3. HYGIENE PODS: STALL DOORS, TOILET LID, SHOWER SPRAY, HUNG TOWEL & FAUCETS
# ==============================================================================

func register_hygiene_pod(pod_key: String, data: Dictionary) -> void:
	if pod_key.is_empty():
		return
	var lid_pivot: Node3D = data.get("toilet_lid_pivot", null) as Node3D
	var spray_root: Node3D = data.get("shower_spray_root", null) as Node3D
	var hung_towel: Node3D = data.get("shower_hung_towel", null) as Node3D
	var vanity_stream: Node3D = data.get("vanity_faucet_stream", null) as Node3D
	var rec := {
		"shower_door": data.get("shower_door", null) as Node3D,
		"toilet_door": data.get("toilet_door", null) as Node3D,
		"toilet_lid_pivot": lid_pivot,
		"toilet_lid_open": false,
		"toilet_lid_t": 0.0,
		"toilet_lid_target": 0.0,
		"shower_spray_root": spray_root,
		"shower_running": false,
		"shower_hung_towel": hung_towel,
		"shower_towel_hung": false,
		"vanity_faucet_stream": vanity_stream,
	}
	_hygiene_pods[pod_key] = rec
	_apply_toilet_lid_pose(rec)
	if spray_root != null and is_instance_valid(spray_root):
		spray_root.visible = false
	if hung_towel != null and is_instance_valid(hung_towel):
		hung_towel.visible = false
	if vanity_stream != null and is_instance_valid(vanity_stream):
		register_faucet(pod_key, vanity_stream)


func register_faucet(faucet_key: String, stream_root: Node3D) -> void:
	if faucet_key.is_empty() or stream_root == null:
		return
	stream_root.visible = false
	_faucets[faucet_key] = {
		"stream": stream_root,
		"running": false,
	}


func set_stall_door_closed(pod_key: String, stall_kind: String, closed: bool, instant: bool = false) -> void:
	if not _hygiene_pods.has(pod_key):
		return
	var rec: Dictionary = _hygiene_pods[pod_key] as Dictionary
	var norm := stall_kind.strip_edges().to_lower()
	var door: Node3D = null
	if norm == "shower":
		door = rec.get("shower_door", null) as Node3D
	elif norm == "toilet":
		door = rec.get("toilet_door", null) as Node3D
	if door == null or not is_instance_valid(door):
		return

	# Never slam shut on top of the player if the player is standing in the doorway trigger!
	var bodies_near_v: Variant = door.get("_bodies_near")
	var bodies_near := int(bodies_near_v) if bodies_near_v != null else 0
	if closed and bodies_near > 0:
		return

	var target_open := 0.0 if closed else 1.0
	if instant:
		if door.has_method("set_openness"):
			door.call("set_openness", target_open)
		door.set_process(false)
		return

	var cur_open := 0.0
	if door.has_method("get_openness"):
		cur_open = float(door.call("get_openness"))
	door.set("_leave_timer", 0.0)
	door.set("_want_open", not closed)
	if not is_equal_approx(cur_open, target_open):
		door.set_process(true)


func set_toilet_lid_open(pod_key: String, open: bool, instant: bool = false) -> void:
	if not _hygiene_pods.has(pod_key):
		return
	var rec: Dictionary = _hygiene_pods[pod_key] as Dictionary
	var target := 1.0 if open else 0.0
	rec["toilet_lid_open"] = open
	rec["toilet_lid_target"] = target
	if instant or is_equal_approx(float(rec["toilet_lid_t"]), target):
		rec["toilet_lid_t"] = target
		_anim_toilet_lids.erase(pod_key)
		_apply_toilet_lid_pose(rec)
		_refresh_process_state()
		return
	_anim_toilet_lids[pod_key] = true
	set_process(true)


func is_toilet_lid_open(pod_key: String) -> bool:
	if not _hygiene_pods.has(pod_key):
		return false
	return bool((_hygiene_pods[pod_key] as Dictionary).get("toilet_lid_open", false))


func _apply_toilet_lid_pose(rec: Dictionary) -> void:
	var ease_t := _smoothstep01(float(rec.get("toilet_lid_t", 0.0)))
	var pivot: Node3D = rec.get("toilet_lid_pivot", null) as Node3D
	if pivot != null and is_instance_valid(pivot):
		# ToiletLid_Mount orients local +X forward on both West & East pods, so +Z always swings upright!
		pivot.rotation_degrees.z = TOILET_LID_OPEN_DEG * ease_t


func set_shower_running(pod_key: String, active: bool) -> void:
	if not _hygiene_pods.has(pod_key):
		return
	var rec: Dictionary = _hygiene_pods[pod_key] as Dictionary
	rec["shower_running"] = active
	var spray_root: Node3D = rec.get("shower_spray_root", null) as Node3D
	if spray_root != null and is_instance_valid(spray_root):
		spray_root.visible = active
	if active:
		_active_showers[pod_key] = true
		set_process(true)
	else:
		_active_showers.erase(pod_key)
		_refresh_process_state()


func is_shower_running(pod_key: String) -> bool:
	if not _hygiene_pods.has(pod_key):
		return false
	return bool((_hygiene_pods[pod_key] as Dictionary).get("shower_running", false))


func set_shower_towel_hung(pod_key: String, hung: bool, tint: Color = Color(0.84, 0.82, 0.78)) -> void:
	if not _hygiene_pods.has(pod_key):
		return
	var rec: Dictionary = _hygiene_pods[pod_key] as Dictionary
	rec["shower_towel_hung"] = hung
	var towel_node: Node3D = rec.get("shower_hung_towel", null) as Node3D
	if towel_node == null or not is_instance_valid(towel_node):
		return
	towel_node.visible = hung
	if hung and towel_node.has_meta("towel_mat"):
		var tmat: Variant = towel_node.get_meta("towel_mat")
		if tmat is StandardMaterial3D and is_instance_valid(tmat):
			(tmat as StandardMaterial3D).albedo_color = tint
		if towel_node.has_meta("towel_hem_mat"):
			var hmat: Variant = towel_node.get_meta("towel_hem_mat")
			if hmat is StandardMaterial3D and is_instance_valid(hmat):
				(hmat as StandardMaterial3D).albedo_color = tint.darkened(0.16)


func is_shower_towel_hung(pod_key: String) -> bool:
	if not _hygiene_pods.has(pod_key):
		return false
	return bool((_hygiene_pods[pod_key] as Dictionary).get("shower_towel_hung", false))


func set_faucet_running(faucet_key: String, active: bool) -> void:
	if not _faucets.has(faucet_key):
		return
	var rec: Dictionary = _faucets[faucet_key] as Dictionary
	rec["running"] = active
	var stream_root: Node3D = rec.get("stream", null) as Node3D
	if stream_root != null and is_instance_valid(stream_root):
		stream_root.visible = active
	if active:
		_active_faucets[faucet_key] = true
		set_process(true)
	else:
		_active_faucets.erase(faucet_key)
		_refresh_process_state()


func is_faucet_running(faucet_key: String) -> bool:
	if not _faucets.has(faucet_key):
		return false
	return bool((_faucets[faucet_key] as Dictionary).get("running", false))


# ==============================================================================
# 4. SAFE CLEANUP & DISCRETE TIME-SKIP RESET
# ==============================================================================

func reset_all_active_vfx() -> void:
	## Immediately turns off all active water streams, showers, hung towels, open wardrobes,
	## open fridges, raised toilet lids, and closes unoccupied stall doors cleanly on time-skips or loads.
	for wkey: String in _wardrobes.keys():
		set_wardrobe_open(wkey, false, true)
	for fhab: String in _fridges.keys():
		set_fridge_open(fhab, false, true)
	for pkey: String in _hygiene_pods.keys():
		set_shower_running(pkey, false)
		set_shower_towel_hung(pkey, false)
		set_toilet_lid_open(pkey, false, true)
		set_stall_door_closed(pkey, "shower", true, true)
		set_stall_door_closed(pkey, "toilet", true, true)
	for fkey: String in _faucets.keys():
		set_faucet_running(fkey, false)
	_anim_wardrobes.clear()
	_anim_fridges.clear()
	_anim_toilet_lids.clear()
	_active_showers.clear()
	_active_faucets.clear()
	set_process(false)


# ==============================================================================
# 5. QUERY HELPERS
# ==============================================================================

func get_wardrobe_keys() -> Array[String]:
	var out: Array[String] = []
	for k in _wardrobes.keys():
		out.append(String(k))
	out.sort()
	return out


func get_fridge_keys() -> Array[String]:
	var out: Array[String] = []
	for k in _fridges.keys():
		out.append(String(k))
	out.sort()
	return out


func get_hygiene_pod_keys() -> Array[String]:
	var out: Array[String] = []
	for k in _hygiene_pods.keys():
		out.append(String(k))
	out.sort()
	return out


func get_faucet_keys() -> Array[String]:
	var out: Array[String] = []
	for k in _faucets.keys():
		out.append(String(k))
	out.sort()
	return out


func get_active_animation_count() -> int:
	return (
		_anim_wardrobes.size()
		+ _anim_fridges.size()
		+ _anim_toilet_lids.size()
		+ _active_showers.size()
		+ _active_faucets.size()
	)


# ==============================================================================
# 6. ACTIVE-ONLY _process (0.00 ms WHEN IDLE!)
# ==============================================================================

func _process(delta: float) -> void:
	var dt := minf(delta, 0.1)
	_vfx_time += dt

	# 1. Swinging berth wardrobe doors
	if not _anim_wardrobes.is_empty():
		var w_step := dt / WARDROBE_SWING_SECONDS
		var w_done: Array[String] = []
		for wkey: String in _anim_wardrobes.keys():
			var rec: Dictionary = _wardrobes[wkey] as Dictionary
			var cur := float(rec["t"])
			var tgt := float(rec["target"])
			cur = move_toward(cur, tgt, w_step)
			rec["t"] = cur
			_apply_wardrobe_pose(rec)
			if is_equal_approx(cur, tgt):
				w_done.append(wkey)
		for k in w_done:
			_anim_wardrobes.erase(k)

	# 2. Swinging galley fridge upper doors
	if not _anim_fridges.is_empty():
		var f_step := dt / FRIDGE_SWING_SECONDS
		var f_done: Array[String] = []
		for fhab: String in _anim_fridges.keys():
			var rec: Dictionary = _fridges[fhab] as Dictionary
			var cur := float(rec["t"])
			var tgt := float(rec["target"])
			cur = move_toward(cur, tgt, f_step)
			rec["t"] = cur
			_apply_fridge_pose(rec)
			if is_equal_approx(cur, tgt):
				f_done.append(fhab)
		for k in f_done:
			_anim_fridges.erase(k)

	# 3. Pivoting hygiene toilet lids
	if not _anim_toilet_lids.is_empty():
		var l_step := dt / TOILET_LID_SWING_SECONDS
		var l_done: Array[String] = []
		for pkey: String in _anim_toilet_lids.keys():
			var rec: Dictionary = _hygiene_pods[pkey] as Dictionary
			var cur := float(rec["toilet_lid_t"])
			var tgt := float(rec["toilet_lid_target"])
			cur = move_toward(cur, tgt, l_step)
			rec["toilet_lid_t"] = cur
			_apply_toilet_lid_pose(rec)
			if is_equal_approx(cur, tgt):
				l_done.append(pkey)
		for k in l_done:
			_anim_toilet_lids.erase(k)

	# 4. Animated faucet water streams (only when >= 1 faucet is active)
	if not _active_faucets.is_empty():
		_ensure_vfx_materials()
		if _mat_faucet_core != null:
			_mat_faucet_core.uv1_offset.y = fposmod(_mat_faucet_core.uv1_offset.y - dt * FAUCET_UV_SCROLL_SPEED, 1.0)
		if _mat_faucet_sheath != null:
			_mat_faucet_sheath.uv1_offset.y = fposmod(_mat_faucet_sheath.uv1_offset.y - dt * (FAUCET_UV_SCROLL_SPEED * 1.25), 1.0)
		var pulse := 1.0 + 0.11 * sin(_vfx_time * 16.0)
		for fkey: String in _active_faucets.keys():
			var rec: Dictionary = _faucets[fkey] as Dictionary
			var sroot: Node3D = rec.get("stream", null) as Node3D
			if sroot != null and is_instance_valid(sroot):
				var splash := sroot.get_node_or_null("SplashDisc") as Node3D
				if splash != null:
					splash.scale = Vector3(pulse, 1.0, pulse)
					splash.rotation.y = _vfx_time * 2.4

	# 5. Animated shower rainhead spray + rising steam wisps (only when >= 1 shower is active)
	if not _active_showers.is_empty():
		_ensure_vfx_materials()
		if _mat_shower_jet != null:
			_mat_shower_jet.uv1_offset.y = fposmod(_mat_shower_jet.uv1_offset.y - dt * SHOWER_UV_SCROLL_SPEED, 1.0)
		if _mat_shower_veil != null:
			_mat_shower_veil.uv1_offset.y = fposmod(_mat_shower_veil.uv1_offset.y - dt * (SHOWER_UV_SCROLL_SPEED * 0.72), 1.0)
		var sh_pulse := 1.0 + 0.08 * sin(_vfx_time * 12.5)
		for pkey: String in _active_showers.keys():
			var rec: Dictionary = _hygiene_pods[pkey] as Dictionary
			var sroot: Node3D = rec.get("shower_spray_root", null) as Node3D
			if sroot != null and is_instance_valid(sroot):
				var splash := sroot.get_node_or_null("DrainSplash") as Node3D
				if splash != null:
					splash.scale = Vector3(sh_pulse, 1.0, sh_pulse)
					splash.rotation.y = -_vfx_time * 1.6
				var mist_grp := sroot.get_node_or_null("MistGroup") as Node3D
				if mist_grp != null:
					for mi_i in range(mist_grp.get_child_count()):
						var wisp := mist_grp.get_child(mi_i) as Node3D
						if wisp != null:
							var phase := float(mi_i) * 2.094 + _vfx_time * 0.75
							var base_y := float(wisp.get_meta("base_y", -1.10))
							wisp.position.y = base_y + fposmod(phase * 0.16, 0.38)
							var sc := 0.92 + 0.14 * sin(phase * 1.3)
							wisp.scale = Vector3(sc, 1.0, sc)

	_refresh_process_state()


func _refresh_process_state() -> void:
	var need_proc := (
		not _anim_wardrobes.is_empty()
		or not _anim_fridges.is_empty()
		or not _anim_toilet_lids.is_empty()
		or not _active_showers.is_empty()
		or not _active_faucets.is_empty()
	)
	if is_processing() != need_proc:
		set_process(need_proc)


static func _smoothstep01(t: float) -> float:
	var x := clampf(t, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)


# ==============================================================================
# 7. SHARED PROCEDURAL WATER VFX & LAYER-2 INTERACTABLE BUILDERS
# ==============================================================================

func build_interactable(
	parent: Node3D,
	node_name: String,
	pos: Vector3,
	box_size: Vector3,
	fixture_kind: String,
	fixture_key: String,
	open_label: String,
	close_label: String
) -> StaticBody3D:
	var body := FixtureInteractable.new()
	body.name = node_name
	body.controller = self
	body.fixture_kind = fixture_kind
	body.fixture_key = fixture_key
	body.open_label = open_label
	body.close_label = close_label
	body.collision_layer = 2
	body.collision_mask = 0
	body.position = pos
	parent.add_child(body)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = box_size
	cs.shape = shape
	body.add_child(cs)
	return body


static func build_faucet_stream_node(node_name: String, spout_tip_pos: Vector3, stream_len: float) -> Node3D:
	## Builds a lightweight, hidden-by-default animated faucet water column + basin splash ripple.
	_ensure_vfx_materials()
	var root := Node3D.new()
	root.name = node_name
	root.position = spout_tip_pos
	root.visible = false

	var core := MeshInstance3D.new()
	core.name = "WaterCore"
	var core_cm := CylinderMesh.new()
	core_cm.top_radius = 0.0062
	core_cm.bottom_radius = 0.0046
	core_cm.height = stream_len
	core_cm.radial_segments = 10
	core_cm.rings = 1
	core_cm.cap_top = false
	core_cm.cap_bottom = false
	core.mesh = core_cm
	core.material_override = _mat_faucet_core
	core.position = Vector3(0.0, -stream_len * 0.5, 0.0)
	core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	core.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	core.set_meta("no_batch", true)
	root.add_child(core)

	var sheath := MeshInstance3D.new()
	sheath.name = "WaterAeratedSheath"
	var sh_cm := CylinderMesh.new()
	sh_cm.top_radius = 0.0090
	sh_cm.bottom_radius = 0.0076
	sh_cm.height = stream_len * 0.98
	sh_cm.radial_segments = 10
	sh_cm.rings = 1
	sh_cm.cap_top = false
	sh_cm.cap_bottom = false
	sheath.mesh = sh_cm
	sheath.material_override = _mat_faucet_sheath
	sheath.position = Vector3(0.0, -stream_len * 0.5, 0.0)
	sheath.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sheath.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	sheath.set_meta("no_batch", true)
	root.add_child(sheath)

	var splash := MeshInstance3D.new()
	splash.name = "SplashDisc"
	var sp_pm := PlaneMesh.new()
	sp_pm.size = Vector2(0.095, 0.095)
	splash.mesh = sp_pm
	splash.material_override = _mat_faucet_splash
	splash.position = Vector3(0.0, -stream_len + 0.005, 0.0)
	splash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	splash.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	splash.set_meta("no_batch", true)
	root.add_child(splash)

	return root


static func build_shower_spray_node(node_name: String, rainhead_pos: Vector3, floor_drop: float = 1.91) -> Node3D:
	## Builds a crisp, hidden-by-default cascading rainhead water spray cone + 16 droplet jets + rising steam ribbons.
	_ensure_vfx_materials()
	var root := Node3D.new()
	root.name = node_name
	root.position = rainhead_pos
	root.visible = false

	# 1. Outer cascading translucent rain veil cone
	var veil := MeshInstance3D.new()
	veil.name = "RainVeilCone"
	var veil_cm := CylinderMesh.new()
	veil_cm.top_radius = 0.082
	veil_cm.bottom_radius = 0.215
	veil_cm.height = floor_drop
	veil_cm.radial_segments = 16
	veil_cm.rings = 1
	veil_cm.cap_top = false
	veil_cm.cap_bottom = false
	veil.mesh = veil_cm
	veil.material_override = _mat_shower_veil
	veil.position = Vector3(0.0, -floor_drop * 0.5, 0.0)
	veil.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	veil.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	veil.set_meta("no_batch", true)
	root.add_child(veil)

	# 2. Combined 16-jet cascading droplet filaments (SINGLE ArrayMesh draw call!)
	var jets_mi := MeshInstance3D.new()
	jets_mi.name = "RainheadJets"
	jets_mi.mesh = _build_shower_jets_mesh(floor_drop)
	jets_mi.material_override = _mat_shower_jet
	jets_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	jets_mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	jets_mi.set_meta("no_batch", true)
	root.add_child(jets_mi)

	# 3. Floor splash ring under rainhead
	var splash := MeshInstance3D.new()
	splash.name = "DrainSplash"
	var sp_pm := PlaneMesh.new()
	sp_pm.size = Vector2(0.48, 0.48)
	splash.mesh = sp_pm
	splash.material_override = _mat_shower_splash
	splash.position = Vector3(0.0, -floor_drop + 0.014, 0.0)
	splash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	splash.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	splash.set_meta("no_batch", true)
	root.add_child(splash)

	# 4. Subtle rising warm steam ribbons inside the shower stall
	var mist_grp := Node3D.new()
	mist_grp.name = "MistGroup"
	root.add_child(mist_grp)
	var wisp_qm := QuadMesh.new()
	wisp_qm.size = Vector2(0.56, 0.84)
	var wisp_defs := [
		[Vector3(0.0, -1.28, 0.0), 0.35],
		[Vector3(0.06, -1.12, -0.05), 1.40],
		[Vector3(-0.05, -1.20, 0.06), 2.45],
	]
	for wi in range(wisp_defs.size()):
		var wdef: Array = wisp_defs[wi]
		var wpos: Vector3 = wdef[0] as Vector3
		var wyaw: float = float(wdef[1])
		var wmi := MeshInstance3D.new()
		wmi.name = "SteamRibbon_%d" % wi
		wmi.mesh = wisp_qm
		wmi.material_override = _mat_shower_mist
		wmi.position = wpos
		wmi.rotation.y = wyaw
		wmi.set_meta("base_y", wpos.y)
		wmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		wmi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		wmi.set_meta("no_batch", true)
		mist_grp.add_child(wmi)

	return root


static func _build_shower_jets_mesh(floor_drop: float) -> ArrayMesh:
	## Packs 16 splayed crossed-ribbon water jets into ONE lightweight ArrayMesh (64 quads = 128 tris total!).
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring_defs := [
		{"count": 6, "r_top": 0.032, "r_bot": 0.090, "phase": 0.0, "half_w": 0.0055},
		{"count": 10, "r_top": 0.074, "r_bot": 0.188, "phase": 0.314, "half_w": 0.0062},
	]
	for rdef: Dictionary in ring_defs:
		var cnt: int = int(rdef["count"])
		var r_top: float = float(rdef["r_top"])
		var r_bot: float = float(rdef["r_bot"])
		var phase: float = float(rdef["phase"])
		var hw: float = float(rdef["half_w"])
		for i in range(cnt):
			var ang := phase + float(i) * TAU / float(cnt)
			var ca := cos(ang)
			var sa := sin(ang)
			var top_p := Vector3(ca * r_top, 0.0, sa * r_top)
			var bot_p := Vector3(ca * r_bot, -floor_drop, sa * r_bot)
			var v_off := float((i * 37) % 100) * 0.01
			# Two orthogonal crossed vertical ribbons per jet so it reads crisp from EVERY camera angle!
			for card_i in range(2):
				var cang := ang + float(card_i) * PI * 0.5
				var side := Vector3(cos(cang), 0.0, sin(cang)) * hw
				var nrm := Vector3(-sin(cang), 0.0, cos(cang))
				var p0 := top_p - side
				var p1 := top_p + side
				var p2 := bot_p + side * 1.45
				var p3 := bot_p - side * 1.45
				st.set_normal(nrm); st.set_uv(Vector2(0.0, v_off)); st.add_vertex(p0)
				st.set_normal(nrm); st.set_uv(Vector2(1.0, v_off)); st.add_vertex(p1)
				st.set_normal(nrm); st.set_uv(Vector2(1.0, v_off + 1.0)); st.add_vertex(p2)
				st.set_normal(nrm); st.set_uv(Vector2(0.0, v_off)); st.add_vertex(p0)
				st.set_normal(nrm); st.set_uv(Vector2(1.0, v_off + 1.0)); st.add_vertex(p2)
				st.set_normal(nrm); st.set_uv(Vector2(0.0, v_off + 1.0)); st.add_vertex(p3)
	return st.commit()


static func _ensure_vfx_materials() -> void:
	if _mat_faucet_core != null and is_instance_valid(_mat_faucet_core):
		return

	# 1. Aerated faucet stream streak texture (32x64, seamless vertical wrap)
	var f_img := Image.create(32, 64, false, Image.FORMAT_RGBA8)
	for y in range(64):
		var ty := float(y) / 64.0
		for x in range(32):
			var tx := float(x) / 32.0
			var wave := 0.5 + 0.5 * sin((ty * 3.0 + sin(tx * TAU) * 0.15) * TAU)
			var sparkle := 0.5 + 0.5 * sin((ty * 7.0 + tx * 2.0) * TAU)
			var bright := clampf(0.76 + 0.24 * wave * sparkle, 0.0, 1.0)
			var alpha := clampf(0.56 + 0.34 * wave, 0.0, 1.0)
			f_img.set_pixel(x, y, Color(0.78 * bright + 0.22, 0.92 * bright + 0.08, 1.0, alpha))
	_vfx_faucet_tex = ImageTexture.create_from_image(f_img)

	# 2. Shower droplet streak texture (32x128, crisp broken falling water droplets)
	var s_img := Image.create(32, 128, false, Image.FORMAT_RGBA8)
	for y in range(128):
		var ty := float(y) / 128.0
		for x in range(32):
			var tx := float(x) / 32.0
			var edge_fade := sin(tx * PI)
			edge_fade = pow(maxf(edge_fade, 0.0), 0.65)
			var drop1 := pow(maxf(0.5 + 0.5 * sin((ty * 6.0 + tx * 1.0) * TAU), 0.0), 2.4)
			var drop2 := pow(maxf(0.5 + 0.5 * sin((ty * 11.0 - tx * 2.0 + 0.35) * TAU), 0.0), 3.0)
			var streak := clampf(0.28 + 0.72 * maxf(drop1, drop2), 0.0, 1.0)
			var a := clampf(edge_fade * streak * 0.92, 0.0, 1.0)
			s_img.set_pixel(x, y, Color(0.86, 0.95, 1.0, a))
	_vfx_shower_tex = ImageTexture.create_from_image(s_img)

	# 3. Radial splash ripple texture (64x64)
	var sp_img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in range(64):
		var dy := (float(y) / 63.0) * 2.0 - 1.0
		for x in range(64):
			var dx := (float(x) / 63.0) * 2.0 - 1.0
			var r := sqrt(dx * dx + dy * dy)
			var falloff := clampf(1.0 - r, 0.0, 1.0)
			var ring := 0.5 + 0.5 * cos(r * 16.0)
			var a := clampf(falloff * falloff * (0.45 + 0.55 * ring) * 0.78, 0.0, 1.0)
			sp_img.set_pixel(x, y, Color(0.88, 0.96, 1.0, a))
	_vfx_splash_tex = ImageTexture.create_from_image(sp_img)

	# 4. Soft rising warm steam wisp texture (64x64)
	var m_img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in range(64):
		var dy := (float(y) / 63.0) * 2.0 - 1.0
		for x in range(64):
			var dx := (float(x) / 63.0) * 2.0 - 1.0
			var r := sqrt(dx * dx + dy * dy * 0.85)
			var soft := pow(clampf(1.0 - r, 0.0, 1.0), 1.8)
			var swirl := 0.65 + 0.35 * sin((dx * 2.5 + dy * 3.0) * PI)
			m_img.set_pixel(x, y, Color(0.95, 0.97, 1.0, clampf(soft * swirl * 0.24, 0.0, 1.0)))
	_vfx_mist_tex = ImageTexture.create_from_image(m_img)

	# Materials
	_mat_faucet_core = StandardMaterial3D.new()
	_mat_faucet_core.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_faucet_core.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_faucet_core.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_faucet_core.albedo_texture = _vfx_faucet_tex
	_mat_faucet_core.albedo_color = Color(0.84, 0.95, 1.0, 0.80)
	_mat_faucet_core.roughness = 0.06
	_mat_faucet_core.metallic = 0.04
	_mat_faucet_core.emission_enabled = true
	_mat_faucet_core.emission = Color(0.58, 0.84, 0.98)
	_mat_faucet_core.emission_energy_multiplier = 0.38
	_mat_faucet_core.uv1_scale = Vector3(1.0, 1.6, 1.0)

	_mat_faucet_sheath = StandardMaterial3D.new()
	_mat_faucet_sheath.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_faucet_sheath.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_faucet_sheath.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_faucet_sheath.albedo_texture = _vfx_faucet_tex
	_mat_faucet_sheath.albedo_color = Color(0.92, 0.98, 1.0, 0.42)
	_mat_faucet_sheath.roughness = 0.05
	_mat_faucet_sheath.emission_enabled = true
	_mat_faucet_sheath.emission = Color(0.72, 0.90, 1.0)
	_mat_faucet_sheath.emission_energy_multiplier = 0.30
	_mat_faucet_sheath.uv1_scale = Vector3(1.5, 2.2, 1.0)

	_mat_faucet_splash = StandardMaterial3D.new()
	_mat_faucet_splash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_faucet_splash.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_faucet_splash.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_faucet_splash.albedo_texture = _vfx_splash_tex
	_mat_faucet_splash.albedo_color = Color(0.90, 0.97, 1.0, 0.72)
	_mat_faucet_splash.roughness = 0.08
	_mat_faucet_splash.emission_enabled = true
	_mat_faucet_splash.emission = Color(0.65, 0.86, 0.98)
	_mat_faucet_splash.emission_energy_multiplier = 0.32

	_mat_shower_jet = StandardMaterial3D.new()
	_mat_shower_jet.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_shower_jet.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_shower_jet.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_shower_jet.albedo_texture = _vfx_shower_tex
	_mat_shower_jet.albedo_color = Color(0.86, 0.95, 1.0, 0.74)
	_mat_shower_jet.roughness = 0.06
	_mat_shower_jet.emission_enabled = true
	_mat_shower_jet.emission = Color(0.62, 0.85, 0.98)
	_mat_shower_jet.emission_energy_multiplier = 0.35
	_mat_shower_jet.uv1_scale = Vector3(1.0, 4.5, 1.0)

	_mat_shower_veil = StandardMaterial3D.new()
	_mat_shower_veil.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_shower_veil.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_shower_veil.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_shower_veil.albedo_texture = _vfx_shower_tex
	_mat_shower_veil.albedo_color = Color(0.88, 0.96, 1.0, 0.30)
	_mat_shower_veil.roughness = 0.12
	_mat_shower_veil.emission_enabled = true
	_mat_shower_veil.emission = Color(0.68, 0.86, 0.96)
	_mat_shower_veil.emission_energy_multiplier = 0.22
	_mat_shower_veil.uv1_scale = Vector3(3.0, 3.2, 1.0)

	_mat_shower_splash = StandardMaterial3D.new()
	_mat_shower_splash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_shower_splash.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_shower_splash.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_shower_splash.albedo_texture = _vfx_splash_tex
	_mat_shower_splash.albedo_color = Color(0.88, 0.96, 1.0, 0.60)
	_mat_shower_splash.roughness = 0.10
	_mat_shower_splash.emission_enabled = true
	_mat_shower_splash.emission = Color(0.60, 0.82, 0.96)
	_mat_shower_splash.emission_energy_multiplier = 0.25

	_mat_shower_mist = StandardMaterial3D.new()
	_mat_shower_mist.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat_shower_mist.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mat_shower_mist.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_mat_shower_mist.albedo_texture = _vfx_mist_tex
	_mat_shower_mist.albedo_color = Color(0.95, 0.97, 1.0, 0.42)
	_mat_shower_mist.roughness = 0.95
	_mat_shower_mist.emission_enabled = true
	_mat_shower_mist.emission = Color(0.82, 0.90, 0.96)
	_mat_shower_mist.emission_energy_multiplier = 0.16
