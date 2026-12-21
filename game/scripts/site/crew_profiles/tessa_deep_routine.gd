class_name TessaDeepRoutine
extends RefCounted
## Hyper-Detailed Real-World Daily Routine Module for Dr. Tessa Lindholm
## (34, F, Swedish — Analytical Geochemist, Hab 2 B-02, Berth 1, Nordic Geochem)
##
## Produces a strictly contiguous [0.0 .. 1600.0] minute timeline with zero gaps
## and zero overlaps, complete outfit transitions ("sleep", "casual", "work", "gym", "shower"),
## dynamic bed states ("tucked_occupied", "messy", "made", "folded_back"),
## privacy door cues ("", "hyg_w", "hyg_e", "berth"), zero-collision hygiene pod reservations,
## weekday/Sol-7 rest-day branches, deterministic daily variety, and sacred work/lunch pins
## (09:00 = 540.0 in h2_lab_b outfit="work"; 12:15 = 735.0 at Lunch h2_galley_seat_1).


const MY_HYG_SIDE := "hyg_w" # Berth 1 (West side) -> strictly uses H2 West hygiene pod!


static func _hash_u32(a: int, b: int, salt: int) -> int:
	var h: int = (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h)
	return h & 0x7fffffff


static func _rand_unit(sol_index: int, salt: int) -> float:
	return float(_hash_u32(sol_index, 5, salt) % 100000) / 100000.0


static func _blk(
	s: float,
	e: float,
	wp: String,
	label: String,
	pose: String,
	prop: String,
	outfit: String,
	bed_state: String,
	privacy_door: String
) -> Dictionary:
	return {
		"start": s,
		"end": e,
		"wp": wp,
		"label": label,
		"pose": pose,
		"prop": prop,
		"outfit": outfit,
		"bed_state": bed_state,
		"privacy_door": privacy_door,
	}


static func _push(
	blocks: Array[Dictionary],
	end_t: float,
	wp: String,
	label: String,
	pose: String,
	prop: String,
	outfit: String,
	bed_state: String,
	privacy_door: String
) -> float:
	var start_t: float = 0.0 if blocks.is_empty() else float(blocks[blocks.size() - 1]["end"])
	if end_t <= start_t + 0.0001:
		return start_t
	blocks.append(_blk(start_t, end_t, wp, label, pose, prop, outfit, bed_state, privacy_door))
	return end_t


static func _alloc_pod(
	pod_allocator: Callable,
	desired_start: float,
	duration: float,
	fix_a: String = "toilet",
	dur_a: float = -1.0,
	fix_b: String = "vanity",
	dur_b: float = 0.0
) -> Dictionary:
	var eff_da: float = dur_a if dur_a > 0.0 else duration
	var eff_db: float = dur_b if dur_b > 0.0 else maxf(0.0, duration - eff_da)
	var res: Dictionary = {}
	if pod_allocator.is_valid():
		var argc: int = pod_allocator.get_argument_count()
		var raw: Variant = null
		if argc >= 6:
			raw = pod_allocator.call(MY_HYG_SIDE, fix_a, eff_da, fix_b, eff_db, desired_start)
		else:
			raw = pod_allocator.call(desired_start, duration)
		if raw is Dictionary:
			res = raw as Dictionary
	var s0: float = float(res.get("start", desired_start))
	var e0: float = float(res.get("end", s0 + duration))
	if s0 < desired_start:
		s0 = desired_start
	if e0 < s0 + duration - 0.001:
		e0 = s0 + duration
	return {"tag": MY_HYG_SIDE, "start": s0, "end": e0}


static func _append_shower_ritual(
	blocks: Array[Dictionary],
	pod_allocator: Callable,
	from_outfit: String,
	to_outfit: String,
	to_change_label: String,
	shower_label: String,
	wait_label: String,
	bed_state: String
) -> float:
	var cur: float = float(blocks[blocks.size() - 1]["end"])
	# Step 1: Berth 1 Wardrobe — undress & wrap in oatmeal-linen bath towel
	cur = _push(
		blocks, cur + 2.5, "h2_berth_tessa_wardrobe",
		"Wrapping Bath Towel" if from_outfit != "shower" else "Grabbing Fresh Towel",
		"CHANGE_CLOTHES", "towel", "shower", bed_state, "berth"
	)
	# Step 2: Zero-collision West-side per-fixture reservation (7.0 min shower + 3.0 min towel dry & retie ponytail)
	var sh_slot: Dictionary = _alloc_pod(pod_allocator, cur, 10.0, "shower", 7.0, "vanity", 3.0)
	var sh_s: float = float(sh_slot["start"])
	var sh_e: float = float(sh_slot["end"])
	var sh_tag: String = str(sh_slot["tag"])
	if sh_s > cur + 0.5:
		cur = _push(
			blocks, sh_s, "h2_berth_tessa_side", wait_label,
			"IDLE", "towel", "shower", bed_state, ""
		)
	elif sh_s > cur + 0.0001:
		blocks[blocks.size() - 1]["end"] = sh_s
		cur = sh_s
	cur = _push(
		blocks, cur + 7.0, "h2_" + sh_tag + "_shower", shower_label,
		"HYGIENE_SHOWER", "", "shower", bed_state, sh_tag
	)
	cur = _push(
		blocks, maxf(cur + 3.0, sh_e), "h2_" + sh_tag + "_vanity", "Towel Dry & Retie Ponytail",
		"TOWEL_DRY", "towel", "shower", bed_state, sh_tag
	)
	# Step 3: Back to Berth 1 Wardrobe — change into target outfit
	cur = _push(
		blocks, cur + 3.0, "h2_berth_tessa_wardrobe", to_change_label,
		"CHANGE_CLOTHES", "", to_outfit, bed_state, "berth"
	)
	return cur


static func _append_restroom_stop(
	blocks: Array[Dictionary],
	pod_allocator: Callable,
	toilet_dur: float,
	vanity_dur: float,
	toilet_label: String,
	vanity_label: String,
	outfit: String,
	bed_state: String,
	wait_wp: String,
	wait_label: String,
	wait_pose: String,
	wait_prop: String,
	max_end_guard: float = -1.0
) -> float:
	var cur: float = float(blocks[blocks.size() - 1]["end"])
	var total_dur: float = toilet_dur + vanity_dur
	var slot: Dictionary = _alloc_pod(pod_allocator, cur, total_dur, "toilet", toilet_dur, "vanity", vanity_dur)
	var s0: float = float(slot["start"])
	var e0: float = float(slot["end"])
	var tag: String = str(slot["tag"])
	if max_end_guard > 0.0 and e0 > max_end_guard:
		return cur
	if s0 > cur + 0.5:
		cur = _push(blocks, s0, wait_wp, wait_label, wait_pose, wait_prop, outfit, bed_state, "")
	elif s0 > cur + 0.0001:
		blocks[blocks.size() - 1]["end"] = s0
		cur = s0
	cur = _push(blocks, cur + toilet_dur, "h2_" + tag + "_toilet", toilet_label, "HYGIENE_TOILET", "", outfit, bed_state, tag)
	cur = _push(blocks, maxf(cur + vanity_dur, e0), "h2_" + tag + "_vanity", vanity_label, "HYGIENE_VANITY", "", outfit, bed_state, tag)
	return cur


static func build_deep_schedule(
	sol_index: int,
	wake_min: float,
	bed_min: float,
	pod_allocator: Callable,
	galley_roster: Dictionary,
	gym_window: Dictionary,
	rec_choice: String,
	collab_mode: int,
	is_rest_day: bool
) -> Array[Dictionary]:
	var blocks: Array[Dictionary] = []

	# Effective wake time: Sol-7 Rest Day sleeps in +50 min (guards against double-adding if caller pre-shifted!)
	var eff_wake: float = (wake_min + 50.0) if (is_rest_day and wake_min < 384.0) else wake_min
	eff_wake = clampf(eff_wake, 300.0, 455.0)
	var eff_bed: float = clampf(bed_min, 1300.0, 1420.0)

	var is_bfast_cook: bool = (str(galley_roster.get("bfast_cook", "")) == "tessa")
	var is_dinner_cook: bool = (str(galley_roster.get("dinner_cook", "")) == "tessa")
	var is_dinner_dish: bool = (str(galley_roster.get("dinner_dish", "")) == "tessa")

	var gym_win_id: int = int(gym_window.get("window", 0))
	var has_w1_gym: bool = (not is_rest_day) and (gym_win_id == 1)
	var has_w2_gym: bool = (not is_rest_day) and (gym_win_id == 2)
	var has_w3_gym: bool = (rec_choice == "GYM") or (gym_win_id == 3)

	var gym_wp: String = str(gym_window.get("wp", ""))
	if gym_wp.is_empty():
		var gslot: int = int(gym_window.get("slot", 0))
		gym_wp = "bsmt_gym_treadmill" if gslot == 0 else ("bsmt_gym_bike" if gslot == 1 else "bsmt_gym_rack")
	var gym_pose: String = str(gym_window.get("pose", ""))
	if gym_pose.is_empty():
		gym_pose = "GYM_TREADMILL" if gym_wp == "bsmt_gym_treadmill" else ("GYM_BIKE" if gym_wp == "bsmt_gym_bike" else "WORK_BENCH")
	var gym_lbl: String = str(gym_window.get("lbl", gym_window.get("label", "")))
	if gym_lbl.is_empty():
		gym_lbl = "H1 Gym (T2 Treadmill Run)" if gym_wp == "bsmt_gym_treadmill" else ("H1 Gym (Spin Cycle)" if gym_wp == "bsmt_gym_bike" else "H1 Gym (Resistive Rack)")

	# =========================================================================
	# 1. PRE-WAKE SLEEP (0.0 .. eff_wake) & WAKING UP (2.0 min)
	# =========================================================================
	var cur: float = _push(
		blocks, eff_wake, "h2_berth_tessa", "Sleeping",
		"SLEEP_SUPINE", "", "sleep", "tucked_occupied", ""
	)
	cur = _push(
		blocks, cur + 2.0, "h2_berth_tessa_side", "Waking Up & Stretching",
		"STRETCH_WAKE", "", "sleep", "messy", ""
	)

	# =========================================================================
	# 2. MORNING TOILET, HYGIENE & HIGH PONYTAIL (pod_allocator zero-collision!)
	# =========================================================================
	var m_toilet_dur: float = 3.5 + _rand_unit(sol_index, 117) * 1.0 # 3.5..4.5 min
	var m_vanity_dur: float = 4.0
	var m_hair_dur: float = 2.0
	var m_slot: Dictionary = _alloc_pod(pod_allocator, cur, m_toilet_dur + m_vanity_dur + m_hair_dur, "toilet", m_toilet_dur, "vanity", m_vanity_dur + m_hair_dur)
	var m_s: float = float(m_slot["start"])
	var m_e: float = float(m_slot["end"])
	var m_tag: String = str(m_slot["tag"])

	if m_s > cur + 0.5:
		cur = _push(
			blocks, m_s, "h2_tessa_coffee", "Starting Morning Kettle (Pod Busy)",
			"IDLE", "mug", "sleep", "messy", ""
		)
	elif m_s > cur + 0.0001:
		blocks[blocks.size() - 1]["end"] = m_s
		cur = m_s

	cur = _push(
		blocks, cur + m_toilet_dur, "h2_" + m_tag + "_toilet", "Morning Restroom",
		"HYGIENE_TOILET", "", "sleep", "messy", m_tag
	)
	cur = _push(
		blocks, cur + m_vanity_dur, "h2_" + m_tag + "_vanity", "Handwash, Face Splash & Brushing Teeth",
		"HYGIENE_VANITY", "toothbrush", "sleep", "messy", m_tag
	)
	cur = _push(
		blocks, maxf(cur + m_hair_dur, m_e), "h2_" + m_tag + "_vanity", "Tying Ponytail",
		"GROOM_HAIR", "", "sleep", "messy", m_tag
	)

	# =========================================================================
	# 3. BACK TO BERTH 1: MAKING BED, CHANGING CLOTHES & FEEDING SOURDOUGH
	# =========================================================================
	cur = _push(
		blocks, cur + 2.5, "h2_berth_tessa_side", "Making Bed",
		"MAKE_BED", "", "sleep", "made", ""
	)
	var post_wake_outfit: String = "gym" if has_w1_gym else "casual"
	cur = _push(
		blocks, cur + 3.0, "h2_berth_tessa_wardrobe",
		"Changing into Running Gear" if has_w1_gym else "Changing into Knit Sweater",
		"CHANGE_CLOTHES", "", post_wake_outfit, "made", "berth"
	)
	cur = _push(
		blocks, cur + 3.0, "h2_berth_tessa_desk", "Feeding Sourdough Starter",
		"WORK_BENCH", "", post_wake_outfit, "made", ""
	)

	# =========================================================================
	# 4. OPTIONAL WINDOW-1 MORNING GYM + POST-RUN SHOWER RITUAL
	# =========================================================================
	if has_w1_gym:
		var g1_s: float = maxf(cur + 3.0, float(gym_window.get("start", 390.0)))
		var g1_e: float = clampf(float(gym_window.get("end", g1_s + 46.0)), g1_s + 30.0, 452.0)
		cur = _push(
			blocks, g1_s, "h2_galley_sink", "Pre-Run Hydration",
			"IDLE", "water_bottle", "gym", "made", ""
		)
		cur = _push(
			blocks, g1_e, gym_wp, gym_lbl,
			gym_pose, "", "gym", "made", ""
		)
		cur = _append_shower_ritual(
			blocks, pod_allocator,
			"gym", "casual", "Changing into Knit Sweater",
			"Post-Run Shower", "Post-Run Cool Down (Pod Busy)", "made"
		)

	# =========================================================================
	# 5. V60 POUR-OVER COFFEE, BREAKFAST PREP, EATING & DISH RINSE (casual!)
	# =========================================================================
	cur = _push(
		blocks, cur + 4.0, "h2_tessa_coffee", "Pouring V60 Coffee",
		"COOK_PREP", "mug", "casual", "made", ""
	)
	if is_bfast_cook:
		cur = _push(
			blocks, cur + 3.5, "h2_galley_fridge", "Gathering Breakfast Ingredients",
			"IDLE", "dish", "casual", "made", ""
		)
		cur = _push(
			blocks, cur + 11.5, "h2_galley_stove", "Cooking Sourdough Breakfast",
			"COOK_PREP", "dish", "casual", "made", ""
		)
	var bfast_dur: float = 38.0 if is_rest_day else (20.0 + _rand_unit(sol_index, 151) * 4.0)
	if not is_rest_day:
		# Protect sacred 09:00 = 540.0 h2_lab_b pin (leaving 3 min rinse + 3 min wardrobe + 4 min buffer)
		bfast_dur = minf(bfast_dur, maxf(14.0, 526.0 - cur))
	cur = _push(
		blocks, cur + bfast_dur, "h2_galley_seat_1",
		"Communal Brunch" if is_rest_day else "Breakfast",
		"EAT_MEAL", "mug", "casual", "made", ""
	)
	cur = _push(
		blocks, cur + 3.0, "h2_galley_sink", "Rinsing V60 & Plate",
		"WASH_DISHES", "dish", "casual", "made", ""
	)

	# =========================================================================
	# 6. LUNCH & DINNER SCHEDULE ANCHORS
	# =========================================================================
	var lunch_seat_s: float = 716.0 + (_rand_unit(sol_index, 202) * 8.0 - 4.0) # 712..720
	var lunch_prep_s: float = lunch_seat_s - 7.0                              # 3.0 fridge + 4.0 stove
	var lunch_end: float = lunch_seat_s + 30.0 + _rand_unit(sol_index, 212) * 4.0 # 742..754 (always covers 735.0!)

	var dinner_s: float = 1094.0 + (_rand_unit(sol_index, 303) * 6.0 - 3.0)   # 1091..1097
	var dinner_e: float = 1134.0
	var dinner_prep_s: float = (dinner_s - 20.0) if is_dinner_cook else dinner_s

	# =========================================================================
	# 7. DAYTIME BRANCH: SOL-7 REST DAY vs WEEKDAY GEOCHEM LAB SHIFT
	# =========================================================================
	if is_rest_day:
		# Sol-7 Morning Galley Deep-Clean (WASH_DISHES + CLEAN_WIPE)
		cur = _push(
			blocks, cur + 18.0, "h2_galley_sink", "Sol-7 Galley Deep-Clean (Dishes)",
			"WASH_DISHES", "dish", "casual", "made", ""
		)
		cur = _push(
			blocks, cur + 14.0, "h2_galley_stove", "Sol-7 Galley Deep-Clean (Counters)",
			"CLEAN_WIPE", "sponge", "casual", "made", ""
		)
		# Earth Video-Mail Part 1 -> AM Restroom -> Earth Video-Mail Part 2
		var am_rest_t: float = clampf(625.0 + _rand_unit(sol_index, 221) * 18.0, cur + 20.0, lunch_prep_s - 25.0)
		cur = _push(
			blocks, am_rest_t, "h2_berth_tessa_desk", "Earth Video-Mail",
			"SIT_DESK", "tablet", "casual", "made", ""
		)
		cur = _append_restroom_stop(
			blocks, pod_allocator, 3.2, 2.0,
			"Restroom Break", "Handwash (Vanity)", "casual", "made",
			"h2_berth_tessa_desk", "Earth Video-Mail", "SIT_DESK", "tablet",
			lunch_prep_s - 4.0
		)
		cur = _push(
			blocks, lunch_prep_s, "h2_berth_tessa_desk", "Earth Video-Mail",
			"SIT_DESK", "tablet", "casual", "made", ""
		)

		# Lunch Sequence (casual, strictly covers 735.0!)
		cur = _push(blocks, lunch_prep_s + 3.0, "h2_galley_fridge", "Lunch Prep (Ingredients)", "IDLE", "dish", "casual", "made", "")
		cur = _push(blocks, lunch_seat_s, "h2_galley_stove", "Heating Lunch", "COOK_PREP", "dish", "casual", "made", "")
		cur = _push(blocks, lunch_end, "h2_galley_seat_1", "Lunch", "EAT_MEAL", "mug", "casual", "made", "")
		cur = _push(blocks, cur + 2.5, "h2_galley_sink", "Rinsing Lunch Plate", "WASH_DISHES", "dish", "casual", "made", "")

		# Afternoon Sourdough Bake (Shaping & Scoring at coffee/bread counter -> Baking at galley stove)
		var bake_mid: float = cur + 58.0
		var bake_end: float = bake_mid + 64.0
		cur = _push(blocks, bake_mid, "h2_tessa_coffee", "Sol-7 Sourdough Shaping & Scoring", "COOK_PREP", "dish", "casual", "made", "")
		cur = _push(blocks, bake_end, "h2_galley_stove", "Sol-7 Sourdough Bake", "COOK_PREP", "dish", "casual", "made", "")

		# PM Restroom + Lounge Reading until evening shower / dinner prep
		var pm_rest_t: float = clampf(952.0 + _rand_unit(sol_index, 241) * 16.0, cur + 15.0, dinner_prep_s - 35.0)
		cur = _push(blocks, pm_rest_t, "h2_lounge_read", "Sol-7 Lounge Reading", "SIT_SOFA", "mug", "casual", "made", "")
		cur = _append_restroom_stop(
			blocks, pod_allocator, 3.0, 2.0,
			"Restroom Break", "Handwash (Vanity)", "casual", "made",
			"h2_lounge_read", "Sol-7 Lounge Reading", "SIT_SOFA", "mug",
			dinner_prep_s - 25.0
		)

		var rest_evening_shower: bool = (sol_index % 2 == 1) and (not has_w3_gym)
		if rest_evening_shower:
			var sh_start_target: float = dinner_prep_s - 20.0
			if sh_start_target > cur + 2.0:
				cur = _push(blocks, sh_start_target, "h2_lounge_read", "Sol-7 Lounge Reading", "SIT_SOFA", "mug", "casual", "made", "")
			cur = _append_shower_ritual(
				blocks, pod_allocator,
				"casual", "casual", "Changing into Fresh Knit Sweater",
				"Evening Shower", "Waiting for Shower Pod", "made"
			)
		if dinner_prep_s > cur + 0.5:
			cur = _push(blocks, dinner_prep_s, "h2_lounge_read", "Sol-7 Lounge Reading", "SIT_SOFA", "mug", "casual", "made", "")
		elif dinner_prep_s > cur + 0.0001:
			blocks[blocks.size() - 1]["end"] = dinner_prep_s
			cur = dinner_prep_s
	else:
		# --- WEEKDAY: Change into Lab Coat ("work") BEFORE shift! ---
		cur = _push(
			blocks, cur + 3.0, "h2_berth_tessa_wardrobe", "Changing into Geochem Lab Coat",
			"CHANGE_CLOTHES", "", "work", "made", "berth"
		)

		# Morning Shift A: ICP-OES Assay at h2_lab_b (STRICTLY covers 09:00 = 540.0 in outfit="work"!)
		var m_split1: float = 578.0 + float(_hash_u32(sol_index, 1, 613) % 14) # 578..591
		cur = _push(blocks, m_split1, "h2_lab_b", "H2 B-02 ICP-OES Assay", "WORK_LAB", "tablet", "work", "made", "")
		# Morning Shift B: Acid Fume Hood Digestion
		cur = _push(blocks, 614.0, "h2_tessa_scrubber", "H2 B-02 Acid Fume Hood", "WORK_LAB", "tablet", "work", "made", "")
		# AM V60 Coffee & Sourdough Check
		cur = _push(blocks, 623.0, "h2_tessa_coffee", "V60 Coffee & Sourdough Check", "WORK_BENCH", "mug", "work", "made", "")
		# Return to Fume Hood Digestion before AM Restroom
		var am_rest_req: float = 652.0 + _rand_unit(sol_index, 621) * 10.0 # 652..662
		cur = _push(blocks, am_rest_req, "h2_tessa_scrubber", "Acid Digestion Calibration", "WORK_LAB", "tablet", "work", "made", "")
		# AM Restroom + Handwash (pod_allocator)
		cur = _append_restroom_stop(
			blocks, pod_allocator, 3.0, 2.0,
			"Restroom Break", "Handwash (Vanity)", "work", "made",
			"h2_tessa_dropoff", "H2 B-02 Sample Dropoff", "WORK_LAB", "tablet",
			lunch_prep_s - 4.0
		)
		# Sample Dropoff Check until Lunch Prep
		cur = _push(blocks, lunch_prep_s, "h2_tessa_dropoff", "H2 B-02 Sample Dropoff", "WORK_LAB", "tablet", "work", "made", "")

		# Lunch Sequence (work outfit, strictly covers 12:15 = 735.0!)
		cur = _push(blocks, lunch_prep_s + 3.0, "h2_galley_fridge", "Lunch Prep (Ingredients)", "IDLE", "dish", "work", "made", "")
		cur = _push(blocks, lunch_seat_s, "h2_galley_stove", "Heating Lunch", "COOK_PREP", "dish", "work", "made", "")
		cur = _push(blocks, lunch_end, "h2_galley_seat_1", "Lunch", "EAT_MEAL", "mug", "work", "made", "")
		cur = _push(blocks, cur + 2.5, "h2_galley_sink", "Rinsing Lunch Plate", "WASH_DISHES", "dish", "work", "made", "")

		# Afternoon Shift A: ICP-OES Run (strictly covers 800.0!)
		cur = _push(blocks, 845.0, "h2_lab_b", "H2 B-02 ICP-OES Run", "WORK_LAB", "tablet", "work", "made", "")
		# Afternoon Shift B: Core Splits w/ Kwame (strictly covers 910.0!)
		var kwame_lbl: String = "Core Splits w/ Kwame" if (collab_mode != 2) else "Basalt Leachate Sync w/ Kwame"
		cur = _push(blocks, 940.0, "h2_lab_n01", kwame_lbl, "WORK_LAB", "core", "work", "made", "")
		# PM Produce Whiteboard Check
		cur = _push(blocks, 949.0, "h2_tessa_whiteboard", "Checking Produce Whiteboard", "IDLE", "mug", "work", "made", "")
		# PM Restroom + Handwash (pod_allocator)
		cur = _append_restroom_stop(
			blocks, pod_allocator, 3.0, 2.0,
			"Restroom Break", "Handwash (Vanity)", "work", "made",
			"h2_tessa_scrubber", "Glassware Rinse & Hood Wipe-Down", "CLEAN_WIPE", "sponge",
			982.0 if has_w2_gym else (dinner_prep_s - 24.0)
		)

		# End-of-Shift Lab Cleanup -> Pre-Dinner Gym / Evening Shower / Casual Wardrobe Change!
		if has_w2_gym:
			var g2_s: float = maxf(cur + 12.0, float(gym_window.get("start", 990.0)))
			var g2_e: float = clampf(float(gym_window.get("end", g2_s + 44.0)), g2_s + 30.0, dinner_prep_s - 22.0)
			cur = _push(blocks, g2_s - 3.0, "h2_tessa_scrubber", "Glassware Rinse & Hood Wipe-Down", "CLEAN_WIPE", "sponge", "work", "made", "")
			cur = _push(blocks, g2_s, "h2_berth_tessa_wardrobe", "Changing into Running Gear", "CHANGE_CLOTHES", "", "gym", "made", "berth")
			cur = _push(blocks, g2_e, gym_wp, gym_lbl, gym_pose, "", "gym", "made", "")
			cur = _append_shower_ritual(
				blocks, pod_allocator,
				"gym", "casual", "Changing into Knit Sweater & Slippers",
				"Post-Run Shower", "Post-Run Cool Down (Pod Busy)", "made"
			)
		elif (sol_index % 2 == 1) and (not has_w1_gym) and (not has_w3_gym):
			var sh_cut: float = dinner_prep_s - 20.0
			cur = _push(blocks, sh_cut, "h2_tessa_scrubber", "Glassware Rinse & Hood Wipe-Down", "CLEAN_WIPE", "sponge", "work", "made", "")
			cur = _append_shower_ritual(
				blocks, pod_allocator,
				"work", "casual", "Changing into Knit Sweater & Slippers",
				"Evening Shower", "Waiting for Shower Pod", "made"
			)
		else:
			var ch_cut: float = dinner_prep_s - 5.0
			cur = _push(blocks, ch_cut, "h2_tessa_scrubber", "Glassware Rinse & Hood Wipe-Down", "CLEAN_WIPE", "sponge", "work", "made", "")
			cur = _push(blocks, cur + 3.0, "h2_berth_tessa_wardrobe", "Changing into Knit Sweater & Slippers", "CHANGE_CLOTHES", "", "casual", "made", "berth")

		if dinner_prep_s > cur + 0.5:
			cur = _push(blocks, dinner_prep_s, "h2_tessa_coffee", "Checking Sourdough Proof", "IDLE", "mug", "casual", "made", "")
		elif dinner_prep_s > cur + 0.0001:
			blocks[blocks.size() - 1]["end"] = dinner_prep_s
			cur = dinner_prep_s

	# =========================================================================
	# 8. DINNER COOK / EAT / CLEANUP (ALL in outfit="casual"!)
	# =========================================================================
	if is_dinner_cook:
		cur = _push(blocks, cur + 2.0, "h2_galley_sink", "Washing Hands Before Cooking", "HYGIENE_VANITY", "", "casual", "made", "")
		cur = _push(blocks, cur + 4.0, "h2_galley_fridge", "Dinner Prep (Ingredients)", "IDLE", "dish", "casual", "made", "")
		cur = _push(blocks, maxf(cur + 14.0, dinner_s), "h2_galley_stove", "Cooking Dinner", "COOK_PREP", "dish", "casual", "made", "")

	cur = _push(blocks, maxf(cur + 30.0, dinner_e), "h2_galley_seat_1", "Dinner", "EAT_MEAL", "mug", "casual", "made", "")

	if is_dinner_dish:
		cur = _push(blocks, cur + 8.5, "h2_galley_sink", "Washing Dinner Dishes", "WASH_DISHES", "dish", "casual", "made", "")
		cur = _push(blocks, cur + 3.5, "h2_galley_stove", "Wiping Galley Counter & Stove", "CLEAN_WIPE", "sponge", "casual", "made", "")
		cur = _push(blocks, cur + 3.5, "h2_common_center", "Sweeping Galley Floor", "SWEEP", "broom", "casual", "made", "")
	else:
		cur = _push(blocks, cur + 2.0, "h2_galley_sink", "Rinsing Dinner Plate", "WASH_DISHES", "dish", "casual", "made", "")

	# =========================================================================
	# 9. EVENING RECREATION (cur .. 1284.0)
	# =========================================================================
	var wind_down_s: float = 1284.0
	if has_w3_gym:
		var g3_s: float = maxf(cur + 4.0, float(gym_window.get("start", 1165.0)))
		var g3_e: float = clampf(float(gym_window.get("end", 1220.0)), g3_s + 35.0, 1235.0)
		if g3_s - 3.0 > cur + 0.5:
			cur = _push(blocks, g3_s - 3.0, "h2_lounge_entry", "Evening Chat Before Run", "CHAT", "water_bottle", "casual", "made", "")
		cur = _push(blocks, g3_s, "h2_berth_tessa_wardrobe", "Changing into Running Gear", "CHANGE_CLOTHES", "", "gym", "made", "berth")
		cur = _push(blocks, g3_e, gym_wp, gym_lbl, gym_pose, "", "gym", "made", "")
		cur = _append_shower_ritual(
			blocks, pod_allocator,
			"gym", "casual", "Changing into Knit Sweater & Slippers",
			"Post-Run Shower", "Post-Run Cool Down (Pod Busy)", "made"
		)
		if wind_down_s > cur + 0.5:
			cur = _push(blocks, wind_down_s, "h2_lounge_read", "Post-Run Herbal Tea & Relax", "SIT_SOFA", "mug", "casual", "made", "")
	elif rec_choice == "CARDS":
		cur = _push(blocks, wind_down_s, "h2_galley_seat_1", "Playing Cards", "SIT_GAME", "", "casual", "made", "")
	elif rec_choice == "TV_MOVIES":
		cur = _push(blocks, wind_down_s, "h2_lounge_tv_2", "Lounge TV / Movie", "SIT_SOFA", "mug", "casual", "made", "")
	else:
		# Deterministic Nordic evening variety: whiteboard update + lounge reading / berth journal
		if sol_index % 2 == 1 and cur + 14.0 < wind_down_s - 20.0:
			cur = _push(blocks, cur + 12.0, "h2_tessa_whiteboard", "Updating Produce Whiteboard", "WORK_BENCH", "", "casual", "made", "")
		var read_in_berth: bool = (_rand_unit(sol_index, 404) < 0.45)
		cur = _push(
			blocks, wind_down_s,
			"h2_berth_tessa_desk" if read_in_berth else "h2_lounge_read",
			"Reading & Lab Notes" if read_in_berth else "Evening Lounge Reading",
			"SIT_DESK" if read_in_berth else "SIT_SOFA",
			"mug", "casual", "made", ""
		)

	# =========================================================================
	# 10. BEDTIME WIND-DOWN, PRE-BED HYGIENE, PAJAMAS, SHEETS & SLEEP
	# =========================================================================
	var pb_toilet_dur: float = 2.8
	var pb_vanity_dur: float = 4.5
	var pb_hyg_dur: float = pb_toilet_dur + pb_vanity_dur # 7.3 min
	# Leave room for 7.3 min hygiene + 3.0 min pajamas + 1.5 min sheets = 11.8 min right before eff_bed!
	var pb_req: float = maxf(cur + 6.0, eff_bed - 12.0)
	var pb_slot: Dictionary = _alloc_pod(pod_allocator, pb_req, pb_hyg_dur, "toilet", pb_toilet_dur, "vanity", pb_vanity_dur)
	var pb_s: float = float(pb_slot["start"])
	var pb_e: float = float(pb_slot["end"])
	var pb_tag: String = str(pb_slot["tag"])

	cur = _push(
		blocks, pb_s, "h2_berth_tessa_desk", "Quiet Reading & Geochem Notebook",
		"SIT_DESK", "", "casual", "made", ""
	)
	cur = _push(
		blocks, cur + pb_toilet_dur, "h2_" + pb_tag + "_toilet", "Pre-Bed Restroom",
		"HYGIENE_TOILET", "", "casual", "made", pb_tag
	)
	cur = _push(
		blocks, maxf(cur + pb_vanity_dur, pb_e), "h2_" + pb_tag + "_vanity", "Brushing Teeth & Letting Hair Down",
		"HYGIENE_VANITY", "toothbrush", "casual", "made", pb_tag
	)
	cur = _push(
		blocks, cur + 3.0, "h2_berth_tessa_wardrobe", "Changing into Pajamas",
		"CHANGE_CLOTHES", "", "sleep", "made", "berth"
	)
	# Bedtime: directly enter sleep block — Hab1CrewRoutines plays atomic 4.6 s `get_into_bed`
	# choreography (peels sheet back 0.0-1.4 s -> climbs in -> pulls blanket over chest -> tucked_occupied!)
	cur = _push(
		blocks, 1600.0, "h2_berth_tessa", "Sleeping",
		"SLEEP_SUPINE", "", "sleep", "tucked_occupied", "berth"
	)

	return blocks
