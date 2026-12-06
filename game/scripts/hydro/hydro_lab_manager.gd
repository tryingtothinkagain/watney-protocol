extends Node3D
## Manages the live H2 Player Lab modular hydroponics bay, basement utility water tap,
## free-form placement Build Mode, dynamic visual syncing, and HUD integration.

const HydroSimScript := preload("res://scripts/hydro/hydro_sim.gd")
const HydroMeshFactoryScript := preload("res://scripts/hydro/hydro_mesh_factory.gd")
const HydroHudScript := preload("res://scripts/hydro/hydro_hud.gd")
const HydroInteractableScript := preload("res://scripts/hydro/hydro_interactable.gd")

const FLOOR_Y := -2.68 # H2 basement floor top (BASEMENT_Y + FLOOR_T * 0.5)

# H2 Player Lab clear interior bounds (keep small wall clearance for comfortable walking)
const LAB_X0 := 5.85
const LAB_X1 := 10.85
const LAB_Z0 := -4.95
const LAB_Z1 := -1.10

var sim: HydroSimScript = null
var factory: HydroMeshFactoryScript = null
var hud: HydroHudScript = null
var mars_clock: Node = null

var _hardware_root: Node3D = null
var _hose_root: Node3D = null
var _rack_nodes: Dictionary = {}   # rack_id -> Node3D
var _res_visuals: Dictionary = {}  # res_id -> dict
var _ch_visuals: Dictionary = {}   # ch_id -> dict
var _led_visuals: Dictionary = {}  # led_id -> dict
var _bath_visuals: Dictionary = {} # bath_id -> visuals dict (multiple placeable trays!)
var _autoclave_visuals: Dictionary = {} # Benchtop steam autoclave visuals
var _bubble_phase: float = 0.0

# Free-form Build Mode state
var build_mode: bool = false
var build_tool: int = 1 # 1=2-Tier Rack, 2=1-Tier Bench, 3=10L Carboy, 4=Add Channel, 5=Add LED, 6=Add Peristaltic, 7=Mini-DWC Tray, 9=Remove
var build_yaw: float = 0.0
var build_snap: bool = true
var _ghost_node: Node3D = null
var _ghost_mat: StandardMaterial3D = null
var _ghost_valid: bool = false
var _ghost_world_pos: Vector3 = Vector3.ZERO
var _ghost_target_id: String = ""
var _ghost_bath_mount_kind: String = "floor"
var _ghost_bath_parent_id: String = ""
var _ghost_bath_tier_idx: int = -1
var _ghost_bath_yaw: float = 0.0

var _sync_accum: float = 0.0
var _rotor_angle: float = 0.0
var _last_mars_total_min: float = 0.0
var _suppress_clock_signal: bool = false


func _ready() -> void:
	name = "HydroLabManager"
	sim = HydroSimScript.new()
	factory = HydroMeshFactoryScript.new()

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
	hud.build_mode_requested.connect(func(active: bool): set_build_mode(active))
	hud.rebuild_visuals_requested.connect(func(): rebuild_all_hardware_visuals())

	_try_auto_bind_mars_clock()
	if mars_clock == null:
		call_deferred("_try_auto_bind_mars_clock")
	print("HydroLabManager ready in H2 Player Lab + Utility Water Tap.")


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
	return res


func is_modal_open() -> bool:
	return hud != null and hud.is_modal_open()


func _build_fixed_lab_stations() -> void:
	# 1. Industrial Stainless Steel Basin Sink on South wall of H2 Player Agronomy Lab
	#    (x=7.35, z=-5.084 facing +Z into room — ergonomic triangle beside West Prep Bench,
	#    leaving East & South-East floor completely open for manual NFT rack placement)
	var sink := factory.build_lab_utility_sink(self, _get_prompt, _on_interact)
	sink.position = Vector3(7.35, FLOOR_Y, -5.084)
	sink.rotation_degrees = Vector3.ZERO

	# 2. Agronomist Prep Bench against the West wall of H2 Player Lab (4 stock jugs, calibration buffers, handheld probe, protocol tablet, open nursery tray slot)
	var bench_info := factory.build_prep_bench(self, _get_prompt, _on_interact)
	var bench: Node3D = bench_info["root"]
	bench.position = Vector3(6.14, FLOOR_Y, -3.05)
	bench.rotation_degrees = Vector3(0.0, 90.0, 0.0)

	# 3. Sculpted Cylindrical Benchtop Steam Autoclave (121 C / 15 psi) in SW lab work triangle beside Prep Bench & Utility Sink
	_autoclave_visuals = factory.build_lab_autoclave(self, _get_prompt, _on_interact)
	var auto_root: Node3D = _autoclave_visuals["root"]
	auto_root.position = Vector3(6.30, FLOOR_Y, -4.82)
	auto_root.rotation_degrees = Vector3.ZERO


func _seed_starter_agronomist_layout() -> void:
	# Zero pre-placed starter growth shelves: player begins with a clean, open H2 Player Lab
	# (Prep Bench + 1 placeable starter Mini-DWC Tray, SW Steam Autoclave, South-wall Utility Sink)
	# and manually places modular NFT racks, sumps & extra germination trays via Build Mode [B].
	pass


func rebuild_all_hardware_visuals() -> void:
	for c in _hardware_root.get_children():
		c.queue_free()
	for c in _hose_root.get_children():
		c.queue_free()
	_rack_nodes.clear()
	_res_visuals.clear()
	_ch_visuals.clear()
	_led_visuals.clear()
	_bath_visuals.clear()

	# 1. Build Racks
	for rack_id: String in sim.racks:
		var rk: Dictionary = sim.racks[rack_id]
		var rnode := factory.build_rack_visual(_hardware_root, rk, _get_prompt, _on_interact)
		rnode.position = rk["pos"]
		rnode.rotation.y = float(rk["yaw"])
		_rack_nodes[rack_id] = rnode

	# 2. Build Reservoirs (either mounted on their rack's sump deck or standalone on the floor)
	for res_id: String in sim.reservoirs:
		var r: Dictionary = sim.reservoirs[res_id]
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

	# 3. Build NFT Channels on Rack Tiers (3 parallel lanes per shelf: Rear, Center, Front)
	for ch_id: String in sim.channels:
		var ch: Dictionary = sim.channels[ch_id]
		var rid := String(ch["rack_id"])
		if not _rack_nodes.has(rid) or not sim.racks.has(rid):
			continue
		var rk: Dictionary = sim.racks[rid]
		var ti := clampi(int(ch["tier_idx"]), 0, rk["tier_heights"].size() - 1)
		var vis := factory.build_channel_visual(_rack_nodes[rid], ch, float(rk["width_m"]), _get_prompt, _on_interact)
		var vroot: Node3D = vis["root"]
		vroot.position = Vector3(0.0, float(rk["tier_heights"][ti]), float(ch.get("lane_z_m", 0.0)))
		_ch_visuals[ch_id] = vis

	# 4. Build Height-Adjustable LED Bars on Rack Tiers
	for led_id: String in sim.lights:
		var l: Dictionary = sim.lights[led_id]
		var rid := String(l["rack_id"])
		if not _rack_nodes.has(rid) or not sim.racks.has(rid):
			continue
		var rk: Dictionary = sim.racks[rid]
		var ti := clampi(int(l["tier_idx"]), 0, rk["tier_heights"].size() - 1)
		var tray_y := float(rk["tier_heights"][ti])
		var gantry_y := float(rk["tier_heights"][ti + 1]) - 0.06 if (ti + 1 < rk["tier_heights"].size()) else float(rk["height_m"]) - 0.05
		var vis := factory.build_led_bar_visual(_rack_nodes[rid], l, float(rk["width_m"]), gantry_y - tray_y, _get_prompt, _on_interact)
		var vroot: Node3D = vis["root"]
		vroot.position = Vector3(0.0, tray_y, 0.0)
		_led_visuals[led_id] = vis

	# 5. Build All Placed Mini-DWC Germination Trays (Prep Bench, Open Rack Tiers, or Floor Stands)
	for bath_id: String in sim.germination_baths:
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

	# 5. Auto-render tidy black silicone supply & gravity-return hoses from every channel to its assigned reservoir
	_rebuild_auto_hoses()
	_sync_all_visuals(0.0)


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

func _process(delta: float) -> void:
	if sim == null:
		return
	if mars_clock != null and is_instance_valid(mars_clock):
		# World time progression is driven continuously by MarsClock.time_changed
		_sync_sim_from_mars_clock()
	else:
		sim.tick_realtime(delta)
	_sync_accum += delta
	if _sync_accum >= 0.12:
		var dt := _sync_accum
		_sync_accum = 0.0
		_sync_all_visuals(dt)

	if build_mode:
		_update_build_ghost()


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
		wcol.visible = frac > 0.01
		var turb := clampf(float(r.get("turbidity", 0.0)), 0.0, 1.0)
		var ppt_g := float(r.get("precipitate_g", 0.0))
		var nut_t := clampf(float(r["ec_ds_m"]) / 1.4, 0.0, 1.0)
		var base_col := Color(0.20, 0.66, 0.94).lerp(Color(0.24, 0.78, 0.62), nut_t)
		# Milky-white cloudiness when A+B concentrate precipitates CaSO4/Ca3(PO4)2
		var liq_col := base_col.lerp(Color(0.92, 0.94, 0.95), clampf(turb * 1.15, 0.0, 1.0))
		if wcol.visible:
			var h: float = maxf(0.015, float(v["sg_max_h"]) * frac)
			wcol.scale = Vector3(1.0, frac, 1.0)
			wcol.position.y = float(v["sg_base_y"]) + h * 0.5
			var wmat: StandardMaterial3D = v["water_mat"]
			wmat.albedo_color = liq_col
			wmat.emission = liq_col
			wmat.emission_energy_multiplier = lerpf(0.35, 0.55, turb)

		# Visible chalky white sediment layer at bottom of sight glass & top inspection window
		if v.has("sediment_col") and v["sediment_col"] != null:
			var scol: MeshInstance3D = v["sediment_col"]
			var sed_frac := clampf(ppt_g / 6.0, 0.0, 1.0)
			scol.visible = ppt_g >= 0.08
			if scol.visible:
				var sh := maxf(0.012, float(v["sg_max_h"]) * 0.35 * maxf(0.18, sed_frac))
				scol.scale = Vector3(1.0, maxf(0.18, sed_frac), 1.0)
				scol.position.y = float(v["sg_base_y"]) + sh * 0.5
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
		bar_node.position.y = bar_y

		# Stretch vertical suspension cables cleanly from gantry down to bar top
		var cable_len := maxf(0.02, float(v["gantry_y"]) - (bar_y + 0.03))
		for cmi: MeshInstance3D in v["cables"]:
			var cm := cmi.mesh as CylinderMesh
			if cm != null:
				cm.height = cable_len
			cmi.position.y = bar_y + 0.03 + cable_len * 0.5

		var is_on := sim.is_light_on_now(l)
		var dim := (float(l["dimmer_pct"]) / 100.0) if is_on else 0.0
		var dmat: StandardMaterial3D = v["diode_mat"]
		dmat.emission_enabled = is_on
		dmat.emission_energy_multiplier = 0.4 + dim * 2.6
		dmat.albedo_color = Color(1.0, 0.92, 0.86) if is_on else Color(0.32, 0.34, 0.36)
		for spot: SpotLight3D in v["spots"]:
			spot.visible = is_on
			spot.light_energy = dim * 0.88
		if v.has("driver_led_mat"):
			var drv_mat: StandardMaterial3D = v["driver_led_mat"]
			var dcol := Color(0.26, 0.96, 0.52) if is_on else Color(0.88, 0.52, 0.18)
			drv_mat.albedo_color = dcol
			drv_mat.emission = dcol

	# 3. Sync Every Living Lettuce Plant Mesh & NFT Channel Flow Indicator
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
		for i in range(mini(pnodes.size(), int(ch["site_count"]))):
			var pid := String(ch["site_plants"][i])
			var pdata: Dictionary = sim.plants[pid] if (pid != "" and sim.plants.has(pid)) else {}
			factory.update_plant_visual(pnodes[i], pvis_arr[i], pdata)

	# 4. Sync All Placed Mini-DWC Germination Trays (independent water, air bubbles, LEDs, 15 plugs)
	_bubble_phase += dt * 3.2
	for bath_id: String in _bath_visuals:
		if not sim.germination_baths.has(bath_id):
			continue
		var bvis: Dictionary = _bath_visuals[bath_id]
		var gb: Dictionary = sim.germination_baths[bath_id]
		var wfrac := clampf(float(gb.get("water_l", 0.0)) / maxf(float(gb.get("capacity_l", 4.0)), 1.0), 0.0, 1.0)
		var wmesh: MeshInstance3D = bvis["water_mesh"]
		wmesh.visible = wfrac > 0.02
		if wmesh.visible:
			var wh := maxf(0.008, float(bvis["water_max_h"]) * wfrac)
			wmesh.scale = Vector3(1.0, wfrac, 1.0)
			wmesh.position.y = 0.008 + wh * 0.5

		var air_on := bool(gb.get("aerator_on", false))
		var light_on := bool(gb.get("light_on", false))
		var air_led: StandardMaterial3D = bvis["air_led_mat"]
		var acol := Color(0.24, 0.95, 0.52) if air_on else Color(0.75, 0.22, 0.16)
		air_led.albedo_color = acol
		air_led.emission = acol
		air_led.emission_energy_multiplier = 1.6 if air_on else 0.45

		var lmat: StandardMaterial3D = bvis["light_mat"]
		lmat.emission_energy_multiplier = 2.0 if light_on else 0.04
		lmat.albedo_color = Color(1.0, 0.96, 0.90) if light_on else Color(0.32, 0.34, 0.36)

		var bubbling := air_on and float(gb.get("water_l", 0.0)) >= 0.45
		var bubbles: Array = bvis["bubbles"]
		for bi in range(bubbles.size()):
			var bm: MeshInstance3D = bubbles[bi]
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
			(sn["plug"] as Node3D).visible = st != "empty"
			var sp: Node3D = sn["sprout"]
			sp.visible = st in ["sprouting", "rooted"]
			if sp.visible:
				var sc := 1.25 if st == "rooted" else 0.78
				sp.scale = Vector3(sc, sc, sc)
			(sn["roots"] as Node3D).visible = st == "rooted"

	# 5. Sync Benchtop Steam Autoclave (live analog Bourdon pressure needle, cycle LED & locked handwheel)
	if not _autoclave_visuals.is_empty():
		var ac: Dictionary = sim.autoclave
		var psi := clampf(float(ac.get("pressure_psi", 0.0)), 0.0, 18.0)
		var needle: Node3D = _autoclave_visuals["needle"]
		# Sweep clockwise from +120 deg (0 psi, left stop) to -110 deg (15+ psi, red zone)
		needle.rotation_degrees.z = lerpf(120.0, -110.0, clampf(psi / 16.0, 0.0, 1.0))
		var hw: Node3D = _autoclave_visuals["handwheel"]
		hw.rotation_degrees.z = lerpf(hw.rotation_degrees.z, 45.0 if bool(ac.get("door_locked", false)) else 0.0, clampf(dt * 6.0, 0.0, 1.0))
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
		lmat_ac.albedo_color = ac_col
		lmat_ac.emission = ac_col
		lmat_ac.emission_energy_multiplier = ac_en


# ==============================================================================
# FIRST-PERSON PROMPTS & INTERACTIONS (OBSERVABLE PHYSICAL CUES ONLY)
# ==============================================================================

func _get_prompt(kind: String, target_id: String, aux_index: int) -> String:
	match kind:
		"water_tap":
			return "[Click / F] Lab Stainless Utility Sink  (Carboy: %.1f / %.0f L)" % [sim.carboy_water_l, sim.carboy_capacity_l]
		"germination_bath":
			if sim.germination_baths.has(target_id):
				var gb: Dictionary = sim.germination_baths[target_id]
				var c := sim.count_bath_stages(target_id)
				var air_txt := "Bubbling" if bool(gb.get("aerator_on", false)) else "Aerator OFF"
				return "[Click / F] %s  (%s · %d Rooted · %d Sprouting)" % [String(gb["label"]), air_txt, int(c["rooted"]), int(c["sprouting"])]
		"autoclave":
			return "[Click / F] Benchtop Steam Autoclave  (%s · %.0f °C · %.1f psi)" % [
				sim.describe_autoclave_state(), float(sim.autoclave.get("temp_c", 23.0)), float(sim.autoclave.get("pressure_psi", 0.0))
			]
		"prep_bench":
			return "[Click / F] Agronomist Prep Bench  (4 Stock Jugs, %d Sterile Plugs, Buffers & Protocols)" % sim.sterile_rockwool_plugs
		"reservoir":
			if sim.reservoirs.has(target_id):
				var r: Dictionary = sim.reservoirs[target_id]
				var p_txt := "FAULT" if bool(r["pump_fault"]) else ("ON" if bool(r["pump_on"]) else "OFF")
				var clar := " · Milky/Cloudy" if float(r.get("turbidity", 0.0)) >= 0.15 else ""
				return "[Click / F] %s  (Sight glass: %s%s · Pump %s)" % [
					r["label"], sim.describe_water_level_visual(r), clar, p_txt
				]
		"site":
			if sim.channels.has(target_id):
				var ch: Dictionary = sim.channels[target_id]
				var pid := String(ch["site_plants"][aux_index])
				if pid != "" and sim.plants.has(pid):
					var p: Dictionary = sim.plants[pid]
					return "[Click / F] %s · Site #%d: %s (%s)" % [
						ch["label"], aux_index + 1, sim.describe_plant_short(p), sim.describe_plant_foliage_visual(p)
					]
				return "[Click / F] %s · Site #%d: Empty Net Cup" % [ch["label"], aux_index + 1]
		"light":
			if sim.lights.has(target_id):
				var l: Dictionary = sim.lights[target_id]
				return "[Click / F] %s  (%s · %.0f%% · %.2fm)" % [
					l["label"], ("ON" if bool(l["enabled"]) else "OFF"), float(l["dimmer_pct"]), float(l["height_above_tray_m"])
				]
		"rack":
			if sim.racks.has(target_id):
				return "[Click / F] %s (Manage Tiers & Channels)" % sim.racks[target_id]["label"]
	return "[Click / F] Inspect"


func _on_interact(kind: String, target_id: String, aux_index: int) -> void:
	if build_mode:
		return
	hud.open_station(kind, target_id, aux_index)


# ==============================================================================
# FREE-FORM MODULAR BUILD MODE (B KEY)
# ==============================================================================

func set_build_mode(active: bool) -> void:
	build_mode = active
	if _ghost_node != null:
		_ghost_node.visible = active
	_update_build_bar_text()


func _build_ghost_preview() -> void:
	_ghost_node = Node3D.new()
	_ghost_node.name = "BuildGhost"
	_ghost_node.visible = false
	add_child(_ghost_node)

	_ghost_mat = StandardMaterial3D.new()
	_ghost_mat.albedo_color = Color(0.25, 0.95, 0.55, 0.38)
	_ghost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ghost_mat.emission_enabled = true
	_ghost_mat.emission = Color(0.25, 0.95, 0.55)
	_ghost_mat.emission_energy_multiplier = 0.6

	var mi := MeshInstance3D.new()
	mi.name = "GhostMesh"
	var bm := BoxMesh.new()
	bm.size = Vector3(1.50, 2.08, 0.65)
	mi.mesh = bm
	mi.material_override = _ghost_mat
	mi.position = Vector3(0.0, 1.04, 0.0)
	_ghost_node.add_child(mi)


func _update_build_bar_text() -> void:
	var names := {
		1: "1: 2-Tier NFT Rack + 30L Sump",
		2: "2: 1-Tier Trial Bench + 10L Carboy",
		3: "3: Standalone 10L Carboy Loop",
		4: "4: Mount NFT Channel (aim at Rack)",
		5: "5: Hang LED Bar (aim at Rack)",
		6: "6: Bolt 4-Head Peristaltic Doser (aim at Reservoir)",
		7: "7: Mini-DWC Germination Tray (Bench / Open Rack Tier / Floor Stand)",
		9: "X: Remove Module (aim at Hardware)",
	}
	var snap_txt := "SNAP 0.1m" if build_snap else "FREE-FORM"
	hud.set_build_bar(build_mode, "BUILD MODE [%s]  ·  Selected: %s\n[1] 2-Tier Rack  [2] 1-Tier Bench  [3] 10L Carboy  [4] +Channel  [5] +LED  [6] +Peristaltic  [7] +Germination Tray  [X] Remove  |  [R] Rotate  [G] Snap  [Click] Place  [B] Exit" % [
		snap_txt, names.get(build_tool, "")
	])


func handle_build_key(keycode: int) -> bool:
	if keycode == KEY_B:
		if is_modal_open():
			hud.close_modal()
		set_build_mode(not build_mode)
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
		bunk_skip_synced(24.0)
		return true

	if not build_mode:
		return false

	match keycode:
		KEY_1: build_tool = 1; _update_build_bar_text(); return true
		KEY_2: build_tool = 2; _update_build_bar_text(); return true
		KEY_3: build_tool = 3; _update_build_bar_text(); return true
		KEY_4: build_tool = 4; _update_build_bar_text(); return true
		KEY_5: build_tool = 5; _update_build_bar_text(); return true
		KEY_6: build_tool = 6; _update_build_bar_text(); return true
		KEY_7: build_tool = 7; _update_build_bar_text(); return true
		KEY_X: build_tool = 9; _update_build_bar_text(); return true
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


func _floor_pos_clear_for_footprint(hit_p: Vector3, half_x: float, half_z: float) -> bool:
	var in_lab := (hit_p.x - half_x >= LAB_X0 + 0.55) and (hit_p.x + half_x <= LAB_X1) and (hit_p.z - half_z >= LAB_Z0) and (hit_p.z + half_z <= LAB_Z1)
	var blocks_door := absf(hit_p.x - 8.36) < (0.65 + half_x) and (hit_p.z + half_z > -1.75)
	var blocks_sink := absf(hit_p.x - 7.35) < (0.42 + half_x) and (hit_p.z - half_z < -4.38)
	var blocks_autoclave := absf(hit_p.x - 6.30) < (0.34 + half_x) and absf(hit_p.z - (-4.82)) < (0.32 + half_z)
	if not in_lab or blocks_door or blocks_sink or blocks_autoclave:
		return false
	# Keep clear of existing floor-placed racks and floor-stand germination trays
	for rid: String in sim.racks:
		var rk: Dictionary = sim.racks[rid]
		var rp: Vector3 = rk["pos"]
		var rswap := absf(sin(float(rk["yaw"]))) > 0.5
		var rhx := (float(rk["depth_m"]) if rswap else float(rk["width_m"])) * 0.5 + 0.05
		var rhz := (float(rk["width_m"]) if rswap else float(rk["depth_m"])) * 0.5 + 0.05
		if absf(hit_p.x - rp.x) < (half_x + rhx) and absf(hit_p.z - rp.z) < (half_z + rhz):
			return false
	for bid: String in sim.germination_baths:
		var gb: Dictionary = sim.germination_baths[bid]
		if String(gb.get("mount_kind", "")) == "floor":
			var bp: Vector3 = gb["pos"]
			if absf(hit_p.x - bp.x) < (half_x + 0.25) and absf(hit_p.z - bp.z) < (half_z + 0.21):
				return false
	return true


func _update_build_ghost() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or _ghost_node == null:
		return
	var origin := cam.global_position
	var fwd := -cam.global_transform.basis.z
	_ghost_valid = false
	_ghost_target_id = ""

	# Tool 7: Placeable Mini-DWC Germination Tray (Bench slot -> Open Rack Tier -> Lab Floor Stand)
	if build_tool == 7:
		var mi := _ghost_node.get_node("GhostMesh") as MeshInstance3D
		var space := get_world_3d().direct_space_state
		var q := PhysicsRayQueryParameters3D.create(origin, origin + fwd * 4.5, 2)
		var hit := space.intersect_ray(q)
		if not hit.is_empty():
			var col: Object = hit.get("collider", null)
			if col is HydroInteractableScript:
				var hi := col as HydroInteractableScript
				if hi.kind == "prep_bench":
					var free := _is_bench_tray_slot_free()
					_ghost_bath_mount_kind = "bench"
					_ghost_bath_parent_id = "prep_bench"
					_ghost_bath_tier_idx = -1
					_ghost_world_pos = Vector3(6.18, FLOOR_Y + 0.898, -3.33)
					_ghost_bath_yaw = PI * 0.5
					var bsz := Vector3(0.40, 0.26, 0.30)
					(mi.mesh as BoxMesh).size = bsz
					mi.position = Vector3(0.0, bsz.y * 0.5, 0.0)
					_ghost_node.position = _ghost_world_pos
					_ghost_node.rotation.y = _ghost_bath_yaw
					_ghost_node.visible = true
					_ghost_valid = free
					_set_ghost_color(_ghost_valid)
					return
				elif hi.kind == "rack" and _rack_nodes.has(hi.target_id):
					var slot := _find_open_rack_tray_slot(hi.target_id)
					var rnode: Node3D = _rack_nodes[hi.target_id]
					var bsz := Vector3(0.40, 0.26, 0.30)
					(mi.mesh as BoxMesh).size = bsz
					mi.position = Vector3(0.0, bsz.y * 0.5, 0.0)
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
					else:
						_ghost_node.position = rnode.global_position + Vector3(0.0, 0.90, 0.0)
						_ghost_node.rotation.y = rnode.rotation.y
						_ghost_node.visible = true
						_ghost_valid = false
					_set_ghost_color(_ghost_valid)
					return

		# Otherwise place on Lab Floor on its compact ergonomic propagation stand
		if fwd.y >= -0.04:
			_ghost_node.visible = false
			return
		var t_f := (FLOOR_Y - origin.y) / fwd.y
		if t_f < 0.6 or t_f > 6.5:
			_ghost_node.visible = false
			return
		var hit_f := origin + fwd * t_f
		if build_snap:
			hit_f.x = snappedf(hit_f.x, 0.10)
			hit_f.z = snappedf(hit_f.z, 0.10)
		hit_f.y = FLOOR_Y
		var fsz := Vector3(0.46, 0.98, 0.36)
		(mi.mesh as BoxMesh).size = fsz
		mi.position = Vector3(0.0, fsz.y * 0.5, 0.0)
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
		_ghost_valid = _floor_pos_clear_for_footprint(hit_f, fhx, fhz)
		_set_ghost_color(_ghost_valid)
		return

	# Floor-placed modules (1, 2, 3)
	if build_tool in [1, 2, 3]:
		if fwd.y >= -0.04:
			_ghost_node.visible = false
			return
		var t := (FLOOR_Y - origin.y) / fwd.y
		if t < 0.6 or t > 6.5:
			_ghost_node.visible = false
			return
		var hit_p := origin + fwd * t
		if build_snap:
			hit_p.x = snappedf(hit_p.x, 0.10)
			hit_p.z = snappedf(hit_p.z, 0.10)
		hit_p.y = FLOOR_Y
		_ghost_world_pos = hit_p

		var sz := Vector3(1.50, 2.08, 0.76)
		if build_tool == 2:
			sz = Vector3(1.30, 1.56, 0.76)
		elif build_tool == 3:
			sz = Vector3(0.42, 0.44, 0.42)
		var mi := _ghost_node.get_node("GhostMesh") as MeshInstance3D
		(mi.mesh as BoxMesh).size = sz
		mi.position = Vector3(0.0, sz.y * 0.5, 0.0)
		_ghost_node.position = hit_p
		_ghost_node.rotation.y = build_yaw
		_ghost_node.visible = true

		# Validate inside Player Lab bounds + keep clear of prep bench, autoclave, south-wall sink & door swing
		var rot_swap := absf(sin(build_yaw)) > 0.5
		var half_x := (sz.z if rot_swap else sz.x) * 0.5
		var half_z := (sz.x if rot_swap else sz.z) * 0.5
		_ghost_valid = _floor_pos_clear_for_footprint(hit_p, half_x, half_z)
		_set_ghost_color(_ghost_valid)
	else:
		# Targeted attachment / removal (4=Channel, 5=LED, 6=Peristaltic, 9=Remove)
		_ghost_node.visible = false
		var space := get_world_3d().direct_space_state
		var q := PhysicsRayQueryParameters3D.create(origin, origin + fwd * 4.2, 2)
		var hit := space.intersect_ray(q)
		if not hit.is_empty():
			var col: Object = hit.get("collider", null)
			if col is HydroInteractableScript:
				var hi := col as HydroInteractableScript
				if build_tool in [4, 5] and hi.kind == "rack":
					_ghost_target_id = hi.target_id
					_ghost_valid = true
				elif build_tool == 6 and hi.kind == "reservoir":
					_ghost_target_id = hi.target_id
					_ghost_valid = true
				elif build_tool == 9 and hi.kind in ["rack", "reservoir", "site", "light", "germination_bath"]:
					_ghost_target_id = hi.kind + ":" + hi.target_id
					_ghost_valid = true


func _set_ghost_color(ok: bool) -> void:
	var c := Color(0.24, 0.95, 0.55, 0.36) if ok else Color(0.95, 0.25, 0.20, 0.38)
	_ghost_mat.albedo_color = c
	_ghost_mat.emission = Color(c.r, c.g, c.b)


func try_build_action() -> bool:
	if not build_mode or not _ghost_valid:
		return false
	match build_tool:
		1:
			var rk := sim.add_rack("rack_2tier", _ghost_world_pos, build_yaw)
			var res := sim.add_reservoir("sump_30l", rk, Vector3.ZERO, 0.0)
			sim.add_tier_channels(rk, 0, res)
			sim.add_light(rk, 0, 220.0, 2)
			rebuild_all_hardware_visuals()
			return true
		2:
			var rk := sim.add_rack("rack_1tier", _ghost_world_pos, build_yaw)
			var res := sim.add_reservoir("carboy_10l", rk, Vector3.ZERO, 0.0)
			sim.add_tier_channels(rk, 0, res)
			sim.add_light(rk, 0, 220.0, 2)
			rebuild_all_hardware_visuals()
			return true
		3:
			sim.add_reservoir("carboy_10l", "", _ghost_world_pos, build_yaw)
			rebuild_all_hardware_visuals()
			return true
		4:
			if sim.racks.has(_ghost_target_id):
				var rk: Dictionary = sim.racks[_ghost_target_id]
				var slot := _find_free_channel_slot(_ghost_target_id, int(rk["tiers"]))
				if slot.x >= 0:
					var res_id := _find_rack_reservoir(_ghost_target_id)
					sim.add_channel(_ghost_target_id, slot.x, res_id, -1, slot.y)
					rebuild_all_hardware_visuals()
					return true
		5:
			if sim.racks.has(_ghost_target_id):
				var rk: Dictionary = sim.racks[_ghost_target_id]
				var free_tier := _find_free_light_tier(_ghost_target_id, int(rk["tiers"]))
				if free_tier >= 0:
					sim.add_light(_ghost_target_id, free_tier, 220.0, 2)
					rebuild_all_hardware_visuals()
					return true
		6:
			if sim.reservoirs.has(_ghost_target_id):
				sim.install_peristaltic(_ghost_target_id, true)
				_sync_all_visuals(0.0)
				return true
		7:
			sim.add_germination_bath(_ghost_world_pos, _ghost_bath_yaw, _ghost_bath_mount_kind, _ghost_bath_parent_id, _ghost_bath_tier_idx, 0.0)
			rebuild_all_hardware_visuals()
			return true
		9:
			var parts := _ghost_target_id.split(":")
			if parts.size() == 2:
				match parts[0]:
					"rack": sim.remove_rack(parts[1])
					"reservoir": sim.remove_reservoir(parts[1])
					"site": sim.remove_channel(parts[1])
					"light": sim.remove_light(parts[1])
					"germination_bath": sim.remove_germination_bath(parts[1])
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


func _find_rack_reservoir(rack_id: String) -> String:
	for rid: String in sim.reservoirs:
		if sim.reservoirs[rid]["rack_id"] == rack_id:
			return rid
	return sim.reservoirs.keys()[0] if not sim.reservoirs.is_empty() else ""
