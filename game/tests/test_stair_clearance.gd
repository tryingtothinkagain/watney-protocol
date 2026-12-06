extends SceneTree
## Verifies under-stair MEP collider clearances and full CharacterBody3D capsule
## stair traversal (up & down, centerline + side lanes) across H1, H2, and H3.

var _failures := 0


func _assert(cond: bool, msg: String) -> void:
	if cond:
		print("  OK: ", msg)
	else:
		push_error("FAIL: " + msg)
		print("  FAIL: ", msg)
		_failures += 1


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)

	for _i in range(4):
		await physics_frame

	var sb := scene
	var player := scene.get_node("WalkPlayer") as CharacterBody3D
	_assert(sb != null and player != null, "Loaded Main (SiteBuilder) and WalkPlayer from main.tscn")
	if sb == null or player == null:
		quit(1)
		return

	# Disable user input polling on WalkCamera during deterministic physics walk
	player.set_physics_process(false)
	player.set_process(false)
	player.set_process_input(false)
	player.set_process_unhandled_input(false)

	var sd: Dictionary = sb.call("_stair_dims")
	var living_top: float = float(sd.living_top)
	var basement_top: float = float(sd.basement_top)
	var drop: float = float(sd.drop)
	var start_x: float = float(sd.start_x)
	var end_x: float = float(sd.end_x)
	var run_len: float = end_x - start_x
	var stair_z: float = float(sd.z)

	print("[Test 1] Under-stair MEP collider clearance audit across H1, H2, H3...")
	var mep_nodes: Array[Node] = []
	_collect_by_name(sb, "UnderStairMEP", mep_nodes)
	_assert(mep_nodes.size() == 3, "Found 3 UnderStairMEP roots (H1/H2/H3), got %d" % mep_nodes.size())

	var min_ramp_margin := 999.0
	var total_mep_cols := 0
	for mep: Node in mep_nodes:
		var hab_x := _hab_origin_x(mep)
		var cols: Array[CollisionShape3D] = []
		_collect_colliders(mep, cols)
		total_mep_cols += cols.size()
		for c: CollisionShape3D in cols:
			var bs := c.shape as BoxShape3D
			if bs == null:
				continue
			var gpos: Vector3 = c.global_position
			var half: Vector3 = bs.size * 0.5
			var lx0 := (gpos.x - half.x) - hab_x
			var lx1 := (gpos.x + half.x) - hab_x
			var y1 := gpos.y + half.y
			var z0 := gpos.z - half.z
			var z1 := gpos.z + half.z
			_assert(z0 >= 0.78 and z1 <= 1.92, "Hab %.0f collider z=[%.2f..%.2f] stays inside stair alcove" % [hab_x, z0, z1])
			_assert(lx1 <= 0.45, "Hab %.0f collider x_max=%.2f stays clear of stair foot (%.2f)" % [hab_x, lx1, end_x])
			if lx1 > start_x:
				var ramp_y_at_x1 := living_top - ((lx1 - start_x) / run_len) * drop
				var margin := ramp_y_at_x1 - y1
				min_ramp_margin = minf(min_ramp_margin, margin)
				_assert(margin >= 0.30, "Hab %.0f collider (x=[%.2f..%.2f], top=%.2f) clears ramp (%.2f) by %.2f m >= 0.30 m" % [hab_x, lx0, lx1, y1, ramp_y_at_x1, margin])
			else:
				_assert(y1 <= -0.35, "Hab %.0f west-alcove collider top=%.2f stays well below basement ceiling (-0.15)" % [hab_x, y1])
	print("  Checked %d under-stair colliders; minimum clearance below stair ramp = %.3f m" % [total_mep_cols, min_ramp_margin])

	print("[Test 2] Real CharacterBody3D capsule stair climb & descent across H1, H2, H3...")
	var dt := 1.0 / 60.0
	var grav := 18.0
	var speed := 4.2
	for hab_x: float in [-30.0, 0.0, 30.0]:
		for lane_z: float in [stair_z - 0.18, stair_z, stair_z + 0.18]:
			# --- Climb UP: basement -> living ---
			player.global_position = Vector3(hab_x + 1.55, basement_top + 0.02, lane_z)
			player.velocity = Vector3.ZERO
			var hit_mep_up := false
			for _step in range(180):
				if not player.is_on_floor():
					player.velocity.y -= grav * dt
				else:
					player.velocity.y = 0.0
				player.velocity.x = -speed
				player.velocity.z = 0.0
				player.move_and_slide()
				if _collided_with_mep(player):
					hit_mep_up = true
				await physics_frame
				if player.global_position.x <= hab_x - 1.45 and player.global_position.y >= living_top - 0.05:
					break
			_assert(not hit_mep_up, "Hab %.0f z=%.2f UP climb never touched any UnderStairMEP collider" % [hab_x, lane_z])
			_assert(
				player.global_position.x <= hab_x - 1.40 and player.global_position.y >= living_top - 0.05,
				"Hab %.0f z=%.2f UP climb reached living landing (end pos=%s)" % [hab_x, lane_z, str(player.global_position)]
			)

			# --- Descend DOWN: living -> basement ---
			player.global_position = Vector3(hab_x - 1.45, living_top + 0.02, lane_z)
			player.velocity = Vector3.ZERO
			var hit_mep_dn := false
			for _step in range(180):
				if not player.is_on_floor():
					player.velocity.y -= grav * dt
				else:
					player.velocity.y = 0.0
				player.velocity.x = speed
				player.velocity.z = 0.0
				player.move_and_slide()
				if _collided_with_mep(player):
					hit_mep_dn = true
				await physics_frame
				if player.global_position.x >= hab_x + 1.50 and player.global_position.y <= basement_top + 0.06:
					break
			_assert(not hit_mep_dn, "Hab %.0f z=%.2f DOWN descent never touched any UnderStairMEP collider" % [hab_x, lane_z])
			_assert(
				player.global_position.x >= hab_x + 1.45 and player.global_position.y <= basement_top + 0.06,
				"Hab %.0f z=%.2f DOWN descent reached basement floor (end pos=%s)" % [hab_x, lane_z, str(player.global_position)]
			)

	if _failures == 0:
		print("PASS: all under-stair clearance & H1/H2/H3 stair traversal checks succeeded.")
		quit(0)
	else:
		print("FAILED: %d check(s) failed." % _failures)
		quit(1)


func _collect_by_name(n: Node, target: String, out: Array[Node]) -> void:
	if n.name == target:
		out.append(n)
	for ch in n.get_children():
		_collect_by_name(ch, target, out)


func _collect_colliders(n: Node, out: Array[CollisionShape3D]) -> void:
	if n is CollisionShape3D:
		out.append(n as CollisionShape3D)
	for ch in n.get_children():
		_collect_colliders(ch, out)


func _hab_origin_x(n: Node) -> float:
	var cur := n
	while cur != null:
		if cur is Node3D and absf((cur as Node3D).position.x) > 10.0:
			return (cur as Node3D).position.x
		cur = cur.get_parent()
	return 0.0


func _collided_with_mep(body: CharacterBody3D) -> bool:
	for i in range(body.get_slide_collision_count()):
		var col := body.get_slide_collision(i)
		var obj := col.get_collider()
		if obj is Node:
			var cur: Node = obj as Node
			while cur != null:
				if cur.name == "UnderStairMEP":
					return true
				cur = cur.get_parent()
	return false
