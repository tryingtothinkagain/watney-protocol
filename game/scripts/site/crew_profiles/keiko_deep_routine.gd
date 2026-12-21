class_name KeikoDeepRoutine
extends RefCounted
## Dr. Keiko Takahashi — Hyper-Detailed Real-Human Daily Routine Profile (Hab 2, Berth 2, H2 B-01 Bio-ECLSS).
##
## Produces a strictly contiguous 0.0..1600.0 min timeline with zero overlaps and zero gaps,
## complete wardrobe transitions (sleep / gym / shower / casual / work), zero-collision hygiene
## pod allocation, bed state progression (tucked_occupied -> messy -> made -> folded_back -> tucked_occupied),
## privacy door signals ("hyg_w", "hyg_e", "berth"), Weekday Bio-ECLSS multi-station shifts,
## rotating galley cook/dish duties, 3-window gym + shower rituals, and Sol-7 Rest Day housekeeping.

const HAB_ID := "H2_PLAYER"
const MY_HYG_SIDE := "hyg_w" # Berth 2 (West side) -> strictly uses H2 West hygiene pod!
const END_OF_TIMELINE := 1600.0


static func _hash_u32(a: int, b: int, salt: int) -> int:
	var h: int = (a * 73856093) ^ (b * 19349663) ^ (salt * 83492791)
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h)
	return h & 0x7fffffff


static func _rand_unit(sol_index: int, salt: int) -> float:
	return float(_hash_u32(sol_index, 402, salt) % 100000) / 100000.0


static func _blk(
	s: float,
	e: float,
	wp: String,
	label: String,
	pose: String,
	prop: String,
	outfit: String,
	bed_state: String,
	privacy_door: String = ""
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


static func _reserve_pod(
	pod_allocator: Callable,
	hab: String,
	desired_start: float,
	duration: float,
	fix_a: String = "toilet",
	dur_a: float = -1.0,
	fix_b: String = "vanity",
	dur_b: float = 0.0
) -> Dictionary:
	var eff_da: float = dur_a if dur_a > 0.0 else duration
	var eff_db: float = dur_b if dur_b > 0.0 else maxf(0.0, duration - eff_da)
	if pod_allocator.is_valid():
		var argc: int = pod_allocator.get_argument_count()
		var res: Variant = null
		if argc >= 6:
			res = pod_allocator.call(MY_HYG_SIDE, fix_a, eff_da, fix_b, eff_db, desired_start)
		elif argc == 2:
			res = pod_allocator.call(desired_start, duration)
		else:
			res = pod_allocator.call(hab, desired_start, duration)
		if res is Dictionary:
			var d: Dictionary = res as Dictionary
			var st: float = float(d.get("start", desired_start))
			var en: float = float(d.get("end", st + duration))
			return {"tag": MY_HYG_SIDE, "start": st, "end": maxf(st + 0.5, en)}
	return {"tag": MY_HYG_SIDE, "start": desired_start, "end": desired_start + duration}


static func _hab_prefix(hab: String) -> String:
	if hab == "H2_PLAYER" or hab == "H2":
		return "h2_"
	if hab == "H3":
		return "h3_"
	return ""


static func _splice_block(blocks: Array[Dictionary], sub: Dictionary) -> Array[Dictionary]:
	var ss: float = float(sub["start"])
	var se: float = float(sub["end"])
	if se <= ss + 0.001:
		return blocks
	var out: Array[Dictionary] = []
	var inserted: bool = false
	for b in blocks:
		var bs: float = float(b["start"])
		var be: float = float(b["end"])
		if be <= ss + 0.0001:
			out.append(b)
		elif bs >= se - 0.0001:
			if not inserted:
				out.append(sub)
				inserted = true
			out.append(b)
		else:
			if bs < ss - 0.0001:
				var left: Dictionary = b.duplicate()
				left["end"] = ss
				out.append(left)
			if not inserted:
				out.append(sub)
				inserted = true
			if be > se + 0.0001:
				var right: Dictionary = b.duplicate()
				right["start"] = se
				out.append(right)
	if not inserted:
		out.append(sub)
	return out


static func _append_step(
	blocks: Array[Dictionary],
	cur_t: float,
	dur: float,
	wp: String,
	label: String,
	pose: String,
	prop: String,
	outfit: String,
	bed_state: String,
	privacy_door: String = ""
) -> float:
	if dur <= 0.001:
		return cur_t
	var next_t: float = cur_t + dur
	blocks.append(_blk(cur_t, next_t, wp, label, pose, prop, outfit, bed_state, privacy_door))
	return next_t


static func _append_shower_ritual(
	blocks: Array[Dictionary],
	cur_t: float,
	pod_allocator: Callable,
	shower_label: String,
	from_outfit: String,
	to_outfit: String,
	to_label: String,
	bed_state: String
) -> float:
	# 1. Walk to Berth 2 wardrobe & wrap into waffle bath towel
	cur_t = _append_step(
		blocks, cur_t, 2.0,
		"h2_berth_keiko_wardrobe", "Grabbing Bath Wrap",
		"CHANGE_CLOTHES", "towel", "shower", bed_state, "berth"
	)
	# 2. Zero-collision West-side per-fixture reservation: 7.0 min shower + 3.0 min vanity dry & comb hair
	var slot: Dictionary = _reserve_pod(pod_allocator, HAB_ID, cur_t, 10.0, "shower", 7.0, "vanity", 3.0)
	var sh_start: float = float(slot["start"])
	var sh_end: float = float(slot["end"])
	var tag: String = str(slot["tag"])
	if sh_start > cur_t + 0.15:
		blocks.append(_blk(
			cur_t, sh_start, "h2_berth_keiko_side", "Waiting for Hygiene Pod",
			"IDLE", "towel", "shower", bed_state, ""
		))
		cur_t = sh_start
	var shower_dur: float = minf(7.0, maxf(4.0, (sh_end - cur_t) * 0.70))
	var dry_dur: float = maxf(1.5, (sh_end - cur_t) - shower_dur)
	cur_t = _append_step(
		blocks, cur_t, shower_dur,
		"h2_" + tag + "_shower", shower_label,
		"HYGIENE_SHOWER", "", "shower", bed_state, tag
	)
	cur_t = _append_step(
		blocks, cur_t, dry_dur,
		"h2_" + tag + "_vanity", "Towel Drying & Combing Hair",
		"TOWEL_DRY", "towel", "shower", bed_state, tag
	)
	# 3. Return to Berth 2 wardrobe to dress into target outfit
	cur_t = _append_step(
		blocks, cur_t, 3.0,
		"h2_berth_keiko_wardrobe", to_label,
		"CHANGE_CLOTHES", "", to_outfit, bed_state, "berth"
	)
	return cur_t


static func _normalize_contiguous(blocks: Array[Dictionary]) -> Array[Dictionary]:
	var clean: Array[Dictionary] = []
	for b in blocks:
		var s: float = float(b["start"])
		var e: float = float(b["end"])
		if e <= s + 0.0005:
			continue
		var item: Dictionary = b.duplicate()
		item["start"] = s
		item["end"] = e
		clean.append(item)
	clean.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["start"]) < float(b["start"]))
	if clean.is_empty():
		return [_blk(0.0, END_OF_TIMELINE, "h2_berth_keiko", "Sleeping", "SLEEP_SUPINE", "", "sleep", "tucked_occupied", "")]
	clean[0]["start"] = 0.0
	for i in range(clean.size() - 1):
		var cur_e: float = float(clean[i]["end"])
		var nxt_s: float = float(clean[i + 1]["start"])
		if absf(cur_e - nxt_s) > 0.0001:
			clean[i]["end"] = nxt_s
	var final_out: Array[Dictionary] = []
	for b in clean:
		if float(b["end"]) > float(b["start"]) + 0.0005:
			final_out.append(b)
	final_out[0]["start"] = 0.0
	final_out[final_out.size() - 1]["end"] = END_OF_TIMELINE
	return final_out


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

	# Respect Sol-7 sleep-in (+50 min) if caller passed base weekday wake_min (< 375.0)
	var eff_wake: float = wake_min
	if is_rest_day and eff_wake < 375.0:
		eff_wake = wake_min + 50.0
	eff_wake = clampf(eff_wake, 280.0, 460.0)
	var eff_bed: float = clampf(bed_min, 1295.0, 1410.0)

	var gym_win_id: int = int(gym_window.get("window", 0))
	if is_rest_day and gym_win_id in [1, 2]:
		gym_win_id = 0
	var is_bfast_cook: bool = (str(galley_roster.get("bfast_cook", "")) == "keiko")
	var is_dinner_cook: bool = (str(galley_roster.get("dinner_cook", "")) == "keiko")
	var is_dinner_dish: bool = (str(galley_roster.get("dinner_dish", "")) == "keiko")
	var is_evening_gym: bool = (rec_choice == "GYM" or gym_win_id == 3)

	# =========================================================================
	# 1. PRE-WAKE SLEEP & MORNING WAKE STRETCH
	# =========================================================================
	blocks.append(_blk(0.0, eff_wake, "h2_berth_keiko", "Sleeping", "SLEEP_SUPINE", "", "sleep", "tucked_occupied", ""))
	var cur_t: float = _append_step(
		blocks, eff_wake, 2.0,
		"h2_berth_keiko_side", "Waking Up & Stretching",
		"STRETCH_WAKE", "", "sleep", "messy", ""
	)

	# =========================================================================
	# 2. MORNING TOILET & HYGIENE (ZERO-COLLISION POD ALLOCATION)
	# =========================================================================
	var toilet_dur: float = 3.5 + _rand_unit(sol_index, 121) * 1.0 # 3.5..4.5 min
	var vanity_dur: float = 4.0
	var hair_dur: float = 2.0
	var m_hyg_tot: float = toilet_dur + vanity_dur + hair_dur
	var m_slot: Dictionary = _reserve_pod(pod_allocator, HAB_ID, cur_t, m_hyg_tot, "toilet", toilet_dur, "vanity", vanity_dur + hair_dur)
	var m_start: float = float(m_slot["start"])
	var m_tag: String = str(m_slot["tag"])
	if m_start > cur_t + 0.5:
		blocks.append(_blk(
			cur_t, m_start, "h2_galley_coffee", "Warm Water Sip (HYG Full)",
			"IDLE", "mug", "sleep", "messy", ""
		))
		cur_t = m_start
	elif m_start > cur_t + 0.001:
		blocks[blocks.size() - 1]["end"] = m_start
		cur_t = m_start

	cur_t = _append_step(
		blocks, cur_t, toilet_dur,
		"h2_" + m_tag + "_toilet", "Morning Restroom",
		"HYGIENE_TOILET", "", "sleep", "messy", m_tag
	)
	cur_t = _append_step(
		blocks, cur_t, vanity_dur,
		"h2_" + m_tag + "_vanity", "Washing Face & Brushing Teeth",
		"HYGIENE_VANITY", "toothbrush", "sleep", "messy", m_tag
	)
	cur_t = _append_step(
		blocks, cur_t, hair_dur,
		"h2_" + m_tag + "_vanity", "Brushing & Combing Bob Hair",
		"GROOM_HAIR", "", "sleep", "messy", m_tag
	)

	# =========================================================================
	# 3. BACK TO BERTH 2 — MAKING BED CRISP & GETTING DRESSED
	# =========================================================================
	cur_t = _append_step(
		blocks, cur_t, 2.5,
		"h2_berth_keiko_side", "Making Bed",
		"MAKE_BED", "", "sleep", "made", ""
	)
	var morning_gym: bool = (gym_win_id == 1)
	cur_t = _append_step(
		blocks, cur_t, 3.0,
		"h2_berth_keiko_wardrobe",
		"Changing into Gym Gear" if morning_gym else "Changing into Casual Wear",
		"CHANGE_CLOTHES", "", "gym" if morning_gym else "casual", "made", "berth"
	)

	# =========================================================================
	# 4. OPTIONAL MORNING GYM (WINDOW 1) + BATH WRAP + SHOWER + CASUAL DRESS
	# =========================================================================
	if morning_gym:
		var g1_start: float = maxf(cur_t + 2.0, float(gym_window.get("start", 390.0)))
		var g1_end: float = maxf(g1_start + 32.0, float(gym_window.get("end", 436.0)))
		blocks.append(_blk(
			cur_t, g1_start, "h2_galley_sink", "Pre-Workout Hydration",
			"IDLE", "water_bottle", "gym", "made", ""
		))
		cur_t = g1_start
		var g1_wp: String = str(gym_window.get("wp", "bsmt_gym_treadmill"))
		var g1_pose: String = str(gym_window.get("pose", "GYM_TREADMILL" if g1_wp.contains("treadmill") else "GYM_BIKE"))
		var g1_lbl: String = str(gym_window.get("lbl", "H1 Gym (Morning Run)" if g1_wp.contains("treadmill") else "H1 Gym (Morning Cycle)"))
		blocks.append(_blk(cur_t, g1_end, g1_wp, g1_lbl, g1_pose, "", "gym", "made", ""))
		cur_t = g1_end
		cur_t = _append_shower_ritual(
			blocks, cur_t, pod_allocator,
			"Post-Gym Shower", "gym", "casual", "Changing into Casual Wear", "made"
		)

	# =========================================================================
	# 5. MORNING TEA, BREAKFAST PREP, SEATED MEAL, DISHES & MOSS CHECK (CASUAL)
	# =========================================================================
	cur_t = _append_step(
		blocks, cur_t, 3.0,
		"h2_galley_coffee", "Whisking Matcha Tea",
		"COOK_PREP", "mug", "casual", "made", ""
	)
	if is_bfast_cook and not morning_gym:
		cur_t = _append_step(
			blocks, cur_t, 3.5,
			"h2_galley_fridge", "Gathering Breakfast Ingredients",
			"IDLE", "dish", "casual", "made", ""
		)
		cur_t = _append_step(
			blocks, cur_t, 11.0,
			"h2_galley_stove", "Cooking Breakfast",
			"COOK_PREP", "dish", "casual", "made", ""
		)
	var bfast_dur: float = 34.0 if is_rest_day else (20.0 + _rand_unit(sol_index, 151) * 4.5)
	# Guarantee weekday morning shift starts comfortably before 09:00 (540.0)!
	if not is_rest_day:
		bfast_dur = minf(bfast_dur, maxf(14.0, 518.0 - cur_t))
	cur_t = _append_step(
		blocks, cur_t, bfast_dur,
		"h2_galley_seat_0", "Communal Brunch" if is_rest_day else "Breakfast",
		"EAT_MEAL", "mug", "casual", "made", ""
	)
	cur_t = _append_step(
		blocks, cur_t, 3.0,
		"h2_galley_sink", "Rinsing Breakfast Bowl",
		"WASH_DISHES", "dish", "casual", "made", ""
	)
	cur_t = _append_step(
		blocks, cur_t, 3.5,
		"h2_keiko_terrarium", "Morning Moss Terrarium Check",
		"WORK_BENCH", "water_bottle", "casual", "made", ""
	)

	# =========================================================================
	# 6. DAYTIME: WEEKDAY BIO-ECLSS SHIFT (WORK) OR SOL-7 REST DAY (CASUAL)
	# =========================================================================
	var lunch_seat_start: float = 716.0 + (_rand_unit(sol_index, 202) * 6.0 - 3.0) # 713..719
	var lunch_prep_start: float = lunch_seat_start - 7.0 # 2.0 handwash + 2.0 fridge + 3.0 stove
	var lunch_end: float = lunch_seat_start + 31.0 + _rand_unit(sol_index, 212) * 4.0 # 744..754 (always covers 735.0!)

	var dinner_start: float = 1094.0 + (_rand_unit(sol_index, 303) * 6.0 - 3.0) # 1091..1097
	var dinner_end: float = 1134.0
	var dinner_cook_start: float = (dinner_start - 20.0) if is_dinner_cook else dinner_start

	var am_toilet_target: float = 650.0 + _rand_unit(sol_index, 621) * 14.0 # 650..664
	var pm_toilet_target: float = 956.0 + _rand_unit(sol_index, 629) * 10.0 # 956..966

	if is_rest_day:
		# Sol-7 Rest Day: ALL day in casual wear, zero lab coat, zero noisy lab gear!
		var dust_end: float = cur_t + 16.0
		cur_t = _append_step(
			blocks, cur_t, 16.0,
			"h2_berth_keiko_desk", "Dusting Berth & Shelves",
			"CLEAN_WIPE", "sponge", "casual", "made", ""
		)
		cur_t = _append_step(
			blocks, cur_t, 18.0,
			"h2_common_center", "Sweeping Hab Commons",
			"SWEEP", "broom", "casual", "made", ""
		)
		cur_t = _append_step(
			blocks, cur_t, 2.5,
			"h2_galley_sink", "Washing Hands",
			"HYGIENE_VANITY", "", "casual", "made", ""
		)
		if cur_t < lunch_prep_start:
			blocks.append(_blk(
				cur_t, lunch_prep_start, "h2_berth_keiko_desk", "Earth Video-Mail (Kyoto Family)",
				"SIT_DESK", "tablet", "casual", "made", ""
			))
			cur_t = lunch_prep_start

		# Lunch sequence (casual)
		cur_t = _append_step(blocks, cur_t, 2.0, "h2_galley_sink", "Pre-Lunch Handwash", "HYGIENE_VANITY", "", "casual", "made", "")
		cur_t = _append_step(blocks, cur_t, 2.0, "h2_galley_fridge", "Grabbing Miso & Greens Bowl", "IDLE", "dish", "casual", "made", "")
		cur_t = _append_step(blocks, cur_t, 3.0, "h2_galley_stove", "Heating Miso & Greens Bowl", "COOK_PREP", "dish", "casual", "made", "")
		blocks.append(_blk(cur_t, lunch_end, "h2_galley_seat_0", "Lunch", "EAT_MEAL", "mug", "casual", "made", ""))
		cur_t = lunch_end
		cur_t = _append_step(blocks, cur_t, 2.5, "h2_galley_sink", "Rinsing Lunch Bowl", "WASH_DISHES", "dish", "casual", "made", "")

		# Relaxed afternoon: Moss Terrarium -> Visiting H1 Friends -> optional evening shower
		var rest_shower: bool = (sol_index % 2 == 0 and not is_evening_gym)
		var pm_end: float = (dinner_cook_start - 18.0) if rest_shower else dinner_cook_start
		var mid_pm: float = (cur_t + pm_end) * 0.5
		blocks.append(_blk(cur_t, mid_pm, "h2_keiko_terrarium", "Sol-7 Moss Terrarium Care", "WORK_BENCH", "water_bottle", "casual", "made", ""))
		blocks.append(_blk(mid_pm, pm_end, "lounge_entry", "Visiting H1 Friends", "CHAT", "mug", "casual", "made", ""))
		cur_t = pm_end
		if rest_shower:
			cur_t = _append_shower_ritual(
				blocks, cur_t, pod_allocator,
				"Evening Shower", "casual", "casual", "Changing into Fresh Casual Wear", "made"
			)
		if cur_t < dinner_cook_start:
			blocks.append(_blk(cur_t, dinner_cook_start, "h2_lounge_read", "Pre-Dinner Reading", "SIT_SOFA", "mug", "casual", "made", ""))
			cur_t = dinner_cook_start

		# Splice AM & PM Restroom + Mandatory Handwash cleanly into rest day
		for t_req: float in [maxf(dust_end + 25.0, am_toilet_target), pm_toilet_target]:
			var r_slot: Dictionary = _reserve_pod(pod_allocator, HAB_ID, t_req, 5.0, "toilet", 3.0, "vanity", 2.0)
			var rs: float = float(r_slot["start"])
			var re: float = float(r_slot["end"])
			var rtag: String = str(r_slot["tag"])
			if rs < lunch_prep_start - 6.0 or (rs > lunch_end + 5.0 and re < pm_end - 5.0):
				blocks = _splice_block(blocks, _blk(rs, rs + 3.0, "h2_" + rtag + "_toilet", "Restroom Break", "HYGIENE_TOILET", "", "casual", "made", rtag))
				blocks = _splice_block(blocks, _blk(rs + 3.0, re, "h2_" + rtag + "_vanity", "Handwash (Vanity)", "HYGIENE_VANITY", "", "casual", "made", rtag))
	else:
		# Weekday Shift: Put on Bio-ECLSS Lab Coat!
		cur_t = _append_step(
			blocks, cur_t, 3.0,
			"h2_berth_keiko_wardrobe", "Putting On Bio-ECLSS Lab Coat",
			"CHANGE_CLOTHES", "", "work", "made", "berth"
		)

		# Morning Shift A (STRICTLY covers 09:00 = 540.0 in h2_lab_a, outfit="work"!)
		var m_split1: float = 576.0 + float(_hash_u32(sol_index, 0, 613) % 14) # 576..589
		var am_break_s: float = 610.0 + float(sol_index % 3) * 3.0 # 610..616
		var am_break_e: float = am_break_s + 8.0
		var m_split2: float = 644.0

		blocks.append(_blk(cur_t, m_split1, "h2_lab_a", "H2 B-01 SynBio/DMM Prep", "WORK_LAB", "tablet", "work", "made", ""))
		blocks.append(_blk(m_split1, am_break_s, "h2_keiko_bsc", "H2 B-01 Bio-Safety Cabinet Pipetting", "WORK_LAB", "tablet", "work", "made", ""))
		blocks.append(_blk(am_break_s, am_break_e, "h2_keiko_terrarium", "Matcha & Moss Misting", "WORK_BENCH", "mug", "work", "made", ""))
		blocks.append(_blk(am_break_e, m_split2, "h2_keiko_bsc", "H2 B-01 Bio-Safety Cabinet Assay", "WORK_LAB", "tablet", "work", "made", ""))
		blocks.append(_blk(m_split2, lunch_prep_start, "h2_keiko_cryo", "H2 B-01 Cryo Culture Bank Logging", "WORK_LAB", "tablet", "work", "made", ""))
		cur_t = lunch_prep_start

		# Lunch Sequence (work lab coat -> pre-lunch handwash -> fridge -> stove -> seated Lunch covering 735.0 -> dish rinse!)
		cur_t = _append_step(blocks, cur_t, 2.0, "h2_galley_sink", "Pre-Lunch Handwash", "HYGIENE_VANITY", "", "work", "made", "")
		cur_t = _append_step(blocks, cur_t, 2.0, "h2_galley_fridge", "Grabbing Miso & Greens Bowl", "IDLE", "dish", "work", "made", "")
		cur_t = _append_step(blocks, cur_t, 3.0, "h2_galley_stove", "Heating Miso & Greens Bowl", "COOK_PREP", "dish", "work", "made", "")
		blocks.append(_blk(cur_t, lunch_end, "h2_galley_seat_0", "Lunch", "EAT_MEAL", "mug", "work", "made", ""))
		cur_t = lunch_end
		cur_t = _append_step(blocks, cur_t, 2.5, "h2_galley_sink", "Rinsing Lunch Bowl", "WASH_DISHES", "dish", "work", "made", "")

		# Afternoon Shift A (752..845, covers 800.0) & Cross-Hab Collaboration (845..945, covers 910.0)
		var a_split1: float = 845.0
		var a_split2: float = 945.0
		blocks.append(_blk(cur_t, a_split1, "h2_lab_a", "H2 B-01 Bioreactor Feed", "WORK_LAB", "tablet", "work", "made", ""))
		var collab_wp: String = "bsmt_util_w"
		var collab_lbl: String = "H1 Bio-ECLSS Sync"
		if collab_mode == 1:
			collab_wp = "h2_player_doorway" # Strictly outside player lab!
			collab_lbl = "H2 Compost Drop (Doorway)"
		elif collab_mode == 2:
			collab_wp = "h2_lab_b"
			collab_lbl = "H2 B-02 Sync w/ Tessa"
		blocks.append(_blk(a_split1, a_split2, collab_wp, collab_lbl, "CHAT", "tablet", "work", "made", ""))
		cur_t = a_split2

		# Afternoon Tea & Moss check (945..953)
		cur_t = _append_step(blocks, cur_t, 8.0, "h2_keiko_terrarium", "Afternoon Tea & Moss Check", "WORK_BENCH", "mug", "work", "made", "")

		# Determine End-of-Shift Ritual (Window 2 Pre-Dinner Gym vs Evening Shower vs Standard Change)
		var predinner_gym: bool = (gym_win_id == 2 and not is_dinner_cook)
		var evening_shower: bool = ((not predinner_gym) and (not morning_gym) and (not is_evening_gym) and (sol_index % 2 == 0))

		var shift_end: float = dinner_cook_start - 10.0
		if predinner_gym:
			shift_end = minf(shift_end, float(gym_window.get("start", 990.0)) - 3.5)
		elif evening_shower:
			shift_end = dinner_cook_start - 19.0

		var sanitize_dur: float = 8.0
		if shift_end > cur_t + sanitize_dur + 4.0:
			blocks.append(_blk(cur_t, shift_end - sanitize_dur, "h2_keiko_bsc", "H2 B-01 Bio-ECLSS Wrap", "WORK_LAB", "tablet", "work", "made", ""))
			blocks.append(_blk(shift_end - sanitize_dur, shift_end, "h2_keiko_bsc", "Bio-ECLSS Bench Sanitization", "CLEAN_WIPE", "sponge", "work", "made", ""))
		else:
			blocks.append(_blk(cur_t, shift_end, "h2_keiko_bsc", "Bio-ECLSS Bench Sanitization", "CLEAN_WIPE", "sponge", "work", "made", ""))
		cur_t = shift_end

		# Splice AM & PM Workday Restrooms (3.0 min toilet + 2.0 min mandatory handwash!)
		var am_slot: Dictionary = _reserve_pod(pod_allocator, HAB_ID, am_toilet_target, 5.0, "toilet", 3.0, "vanity", 2.0)
		var am_s: float = float(am_slot["start"])
		var am_e: float = float(am_slot["end"])
		var am_tag: String = str(am_slot["tag"])
		if am_e < lunch_prep_start - 2.0:
			blocks = _splice_block(blocks, _blk(am_s, am_s + 3.0, "h2_" + am_tag + "_toilet", "Restroom Break", "HYGIENE_TOILET", "", "work", "made", am_tag))
			blocks = _splice_block(blocks, _blk(am_s + 3.0, am_e, "h2_" + am_tag + "_vanity", "Handwash (Vanity)", "HYGIENE_VANITY", "", "work", "made", am_tag))

		var pm_slot: Dictionary = _reserve_pod(pod_allocator, HAB_ID, pm_toilet_target, 5.0, "toilet", 3.0, "vanity", 2.0)
		var pm_s: float = float(pm_slot["start"])
		var pm_e: float = float(pm_slot["end"])
		var pm_tag: String = str(pm_slot["tag"])
		if pm_s > a_split2 + 7.5 and pm_e < shift_end - 2.0:
			blocks = _splice_block(blocks, _blk(pm_s, pm_s + 3.0, "h2_" + pm_tag + "_toilet", "Restroom Break", "HYGIENE_TOILET", "", "work", "made", pm_tag))
			blocks = _splice_block(blocks, _blk(pm_s + 3.0, pm_e, "h2_" + pm_tag + "_vanity", "Handwash (Vanity)", "HYGIENE_VANITY", "", "work", "made", pm_tag))

		# Execute End-of-Shift Changing / Gym / Shower Ritual
		if predinner_gym:
			cur_t = _append_step(
				blocks, cur_t, 3.0,
				"h2_berth_keiko_wardrobe", "Changing into Gym Gear",
				"CHANGE_CLOTHES", "", "gym", "made", "berth"
			)
			var g2_start: float = maxf(cur_t, float(gym_window.get("start", 990.0)))
			var g2_end: float = maxf(g2_start + 38.0, float(gym_window.get("end", 1036.0)))
			if g2_start > cur_t + 0.1:
				blocks.append(_blk(cur_t, g2_start, "h2_galley_sink", "Pre-Workout Hydration", "IDLE", "water_bottle", "gym", "made", ""))
				cur_t = g2_start
			var g2_wp: String = str(gym_window.get("wp", "bsmt_gym_bike"))
			var g2_pose: String = str(gym_window.get("pose", "GYM_BIKE" if g2_wp.contains("bike") else ("GYM_TREADMILL" if g2_wp.contains("treadmill") else "WORK_BENCH")))
			var g2_lbl: String = str(gym_window.get("lbl", "H1 Gym (Pre-Dinner Workout)"))
			blocks.append(_blk(cur_t, g2_end, g2_wp, g2_lbl, g2_pose, "", "gym", "made", ""))
			cur_t = g2_end
			cur_t = _append_shower_ritual(
				blocks, cur_t, pod_allocator,
				"Post-Gym Shower", "gym", "casual", "Changing into Casual Wear", "made"
			)
		elif evening_shower:
			cur_t = _append_shower_ritual(
				blocks, cur_t, pod_allocator,
				"Evening Shower", "work", "casual", "Changing into Casual Wear", "made"
			)
		else:
			cur_t = _append_step(
				blocks, cur_t, 3.0,
				"h2_berth_keiko_wardrobe", "Hanging Up Lab Coat & Changing",
				"CHANGE_CLOTHES", "", "casual", "made", "berth"
			)

		if cur_t < dinner_cook_start:
			blocks.append(_blk(
				cur_t, dinner_cook_start, "h2_keiko_terrarium", "Pre-Dinner Unwind",
				"IDLE", "mug", "casual", "made", ""
			))
			cur_t = dinner_cook_start

	# =========================================================================
	# 7. DINNER COOK / SEATED DINNER / CLEANUP (ALL IN CASUAL!)
	# =========================================================================
	if is_dinner_cook:
		cur_t = _append_step(blocks, cur_t, 2.0, "h2_galley_sink", "Pre-Cooking Handwash", "HYGIENE_VANITY", "", "casual", "made", "")
		cur_t = _append_step(blocks, cur_t, 4.0, "h2_galley_fridge", "Gathering Dinner Ingredients", "IDLE", "dish", "casual", "made", "")
		var cook_dur: float = maxf(10.0, dinner_start - cur_t)
		cur_t = _append_step(blocks, cur_t, cook_dur, "h2_galley_stove", "Cooking Dinner", "COOK_PREP", "dish", "casual", "made", "")
	elif cur_t < dinner_start:
		blocks.append(_blk(cur_t, dinner_start, "h2_lounge_entry", "Pre-Dinner Chat", "CHAT", "mug", "casual", "made", ""))
		cur_t = dinner_start

	var actual_dinner_end: float = maxf(cur_t + 26.0, dinner_end)
	blocks.append(_blk(cur_t, actual_dinner_end, "h2_galley_seat_0", "Dinner", "EAT_MEAL", "mug", "casual", "made", ""))
	cur_t = actual_dinner_end

	if is_dinner_dish:
		cur_t = _append_step(blocks, cur_t, 8.5, "h2_galley_sink", "Washing Dinner Dishes", "WASH_DISHES", "dish", "casual", "made", "")
		cur_t = _append_step(blocks, cur_t, 3.5, "h2_galley_stove", "Wiping Galley Counter", "CLEAN_WIPE", "sponge", "casual", "made", "")
		cur_t = _append_step(blocks, cur_t, 3.5, "h2_common_center", "Sweeping Galley Floor", "SWEEP", "broom", "casual", "made", "")
	else:
		cur_t = _append_step(blocks, cur_t, 2.0, "h2_galley_sink", "Rinsing Dinner Plate", "WASH_DISHES", "dish", "casual", "made", "")

	# =========================================================================
	# 8. EVENING RECREATION (GYM W3 / CARDS / TV_MOVIES / READING & MOSS TEA)
	# =========================================================================
	var wind_down_start: float = minf(1288.0, eff_bed - 24.0)
	if is_evening_gym:
		var g3_change_s: float = maxf(cur_t + 2.0, 1161.0)
		blocks.append(_blk(cur_t, g3_change_s, "h2_lounge_entry", "Evening Chat", "CHAT", "water_bottle", "casual", "made", ""))
		cur_t = _append_step(
			blocks, g3_change_s, 3.0,
			"h2_berth_keiko_wardrobe", "Changing into Gym Gear",
			"CHANGE_CLOTHES", "", "gym", "made", "berth"
		)
		var g3_end: float = maxf(cur_t + 42.0, float(gym_window.get("end", 1218.0)))
		var g3_wp: String = str(gym_window.get("wp", "bsmt_gym_treadmill" if (sol_index % 2 == 0) else "bsmt_gym_bike"))
		var g3_pose: String = str(gym_window.get("pose", "GYM_TREADMILL" if g3_wp.contains("treadmill") else "GYM_BIKE"))
		var g3_lbl: String = str(gym_window.get("lbl", "H1 Gym (Evening Run)" if g3_wp.contains("treadmill") else "H1 Gym (Evening Cycle)"))
		blocks.append(_blk(cur_t, g3_end, g3_wp, g3_lbl, g3_pose, "", "gym", "made", ""))
		cur_t = g3_end
		cur_t = _append_shower_ritual(
			blocks, cur_t, pod_allocator,
			"Post-Gym Shower", "gym", "casual", "Changing into Casual Wear", "made"
		)
		if cur_t < wind_down_start:
			blocks.append(_blk(cur_t, wind_down_start, "h2_lounge_read", "Post-Workout Relax", "SIT_SOFA", "water_bottle", "casual", "made", ""))
			cur_t = wind_down_start
	elif rec_choice == "CARDS":
		blocks.append(_blk(cur_t, wind_down_start, "h2_galley_seat_0", "Playing Cards", "SIT_GAME", "", "casual", "made", ""))
		cur_t = wind_down_start
	elif rec_choice == "TV_MOVIES":
		cur_t = _append_step(blocks, cur_t, 4.0, "h2_galley_coffee", "Steeping Evening Hojicha Tea", "COOK_PREP", "mug", "casual", "made", "")
		blocks.append(_blk(cur_t, wind_down_start, "h2_lounge_tv_1", "Lounge TV / Movie", "SIT_SOFA", "mug", "casual", "made", ""))
		cur_t = wind_down_start
	else:
		cur_t = _append_step(blocks, cur_t, 4.5, "h2_galley_coffee", "Steeping Evening Hojicha Tea", "COOK_PREP", "mug", "casual", "made", "")
		if _rand_unit(sol_index, 409) < 0.48:
			var terr_end: float = minf(wind_down_start - 25.0, cur_t + 36.0)
			blocks.append(_blk(cur_t, terr_end, "h2_keiko_terrarium", "Tending Moss Terrarium", "WORK_BENCH", "water_bottle", "casual", "made", ""))
			blocks.append(_blk(terr_end, wind_down_start, "h2_lounge_read", "Evening Reading", "SIT_SOFA", "mug", "casual", "made", ""))
		else:
			var read_wp: String = "h2_berth_keiko_desk" if (_rand_unit(sol_index, 404) < 0.50) else "h2_lounge_read"
			var read_pose: String = "SIT_DESK" if read_wp == "h2_berth_keiko_desk" else "SIT_SOFA"
			blocks.append(_blk(cur_t, wind_down_start, read_wp, "Evening Reading", read_pose, "mug", "casual", "made", ""))
		cur_t = wind_down_start

	# =========================================================================
	# 9. BEDTIME WIND-DOWN, PRE-BED HYGIENE, PAJAMAS, SHEETS & SLEEP
	# =========================================================================
	var prebed_req: float = maxf(cur_t + 4.0, eff_bed - 11.8) # 2.8 toilet + 4.5 skincare/teeth + 3.0 pajamas + 1.5 sheets
	var pb_slot: Dictionary = _reserve_pod(pod_allocator, HAB_ID, prebed_req, 7.3, "toilet", 2.8, "vanity", 4.5)
	var pb_start: float = float(pb_slot["start"])
	var pb_end: float = float(pb_slot["end"])
	var pb_tag: String = str(pb_slot["tag"])

	if pb_start > cur_t + 0.1:
		blocks.append(_blk(
			cur_t, pb_start, "h2_berth_keiko_desk", "Quiet Journaling & Wind Down",
			"SIT_DESK", "tablet", "casual", "made", ""
		))
		cur_t = pb_start

	var pb_toilet_d: float = minf(2.8, maxf(1.8, (pb_end - cur_t) * 0.38))
	var pb_vanity_d: float = maxf(2.5, (pb_end - cur_t) - pb_toilet_d)
	cur_t = _append_step(
		blocks, cur_t, pb_toilet_d,
		"h2_" + pb_tag + "_toilet", "Pre-Bed Restroom",
		"HYGIENE_TOILET", "", "casual", "made", pb_tag
	)
	cur_t = _append_step(
		blocks, cur_t, pb_vanity_d,
		"h2_" + pb_tag + "_vanity", "Brushing Teeth & Evening Skincare",
		"HYGIENE_VANITY", "toothbrush", "casual", "made", pb_tag
	)
	cur_t = _append_step(
		blocks, cur_t, 3.0,
		"h2_berth_keiko_wardrobe", "Changing into Pajamas",
		"CHANGE_CLOTHES", "", "sleep", "made", "berth"
	)
	# Bedtime: directly enter sleep block — Hab1CrewRoutines plays atomic 4.6 s `get_into_bed`
	# choreography (peels sheet back 0.0-1.4 s -> climbs in -> pulls blanket over chest -> tucked_occupied!)
	blocks.append(_blk(
		cur_t, END_OF_TIMELINE, "h2_berth_keiko", "Sleeping",
		"SLEEP_SUPINE", "", "sleep", "tucked_occupied", "berth"
	))

	return _normalize_contiguous(blocks)
