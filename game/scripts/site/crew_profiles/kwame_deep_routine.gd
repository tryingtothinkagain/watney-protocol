class_name KwameDeepRoutine
extends RefCounted
## Dr. Kwame Mensah — Hyper-Detailed Human Daily Routine Builder (Hab 2, Berth 3, N-01 Petrology)
##
## Produces a strictly contiguous 0.0..1600.0 sol timeline (zero gaps, zero overlaps) with
## full real-human clothing transitions ("sleep", "gym", "shower", "casual", "work"),
## Berth 3 bed-sheet state progression ("tucked_occupied", "messy", "made", "folded_back"),
## privacy door signals ("hyg_w", "hyg_e", "berth", ""), zero-collision hygiene pod bookings,
## weekday geology shifts (microscope, core rack, diamond rock saw, basalt deliveries, post-saw
## sweeping & mandatory post-rock-saw showers on even sols), and Sol-7 rest/housekeeping/chess days.


const MY_HYG_SIDE := "hyg_e" # Berth 3 (East side) -> strictly uses H2 East hygiene pod!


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

	# Respect Sol-7 rest-day +50 min sleep-in if caller passed weekday base wake time
	var wake_eff: float = wake_min
	if is_rest_day and wake_eff < 405.0:
		wake_eff += 50.0
	wake_eff = clampf(wake_eff, 300.0, 480.0)
	var bed_eff: float = clampf(bed_min, 1310.0, 1460.0)

	var gym_win_id: int = int(gym_window.get("window", 0))
	var has_gym_w1: bool = (not is_rest_day) and (gym_win_id == 1)
	var has_gym_w2: bool = (not is_rest_day) and (gym_win_id == 2)
	var is_bfast_cook: bool = (str(galley_roster.get("bfast_cook", "")) == "kwame")
	var is_dinner_cook: bool = (str(galley_roster.get("dinner_cook", "")) == "kwame")
	var is_dinner_dish: bool = (str(galley_roster.get("dinner_dish", "")) == "kwame")

	# =========================================================================
	# 1. PRE-WAKE SLEEP & WAKING UP STRETCH
	# =========================================================================
	blocks.append(_blk(
		0.0, wake_eff,
		"h2_berth_kwame", "Sleeping", "SLEEP_SUPINE", "", "sleep", "tucked_occupied", ""
	))
	var t_cur: float = wake_eff + 2.0
	blocks.append(_blk(
		wake_eff, t_cur,
		"h2_berth_kwame_side", "Waking Up & Stretching", "STRETCH_WAKE", "", "sleep", "messy", ""
	))

	# =========================================================================
	# 2. MORNING TOILET, FACE WASH, BRUSHING TEETH & GROOMING (ZERO-COLLISION)
	# =========================================================================
	var toilet_dur: float = 3.8 + _rand_unit(sol_index, 11) * 0.8 # 3.8..4.6 min
	var vanity_dur: float = 4.2
	var groom_dur: float = 1.8
	var hyg_total: float = toilet_dur + vanity_dur + groom_dur
	var m_slot: Dictionary = _alloc_pod(pod_allocator, t_cur, hyg_total, "H2_PLAYER", "toilet", toilet_dur, "vanity", vanity_dur + groom_dur)
	var m_start: float = maxf(t_cur, float(m_slot["start"]))
	var m_end: float = maxf(m_start + hyg_total, float(m_slot["end"]))
	var m_tag: String = str(m_slot["tag"])

	if m_start > t_cur + 0.5:
		blocks.append(_blk(
			t_cur, m_start,
			"h2_galley_coffee", "Starting Tea Kettle (HYG Full)", "COOK_PREP", "mug", "sleep", "messy", ""
		))
	elif m_start > t_cur + 0.001:
		blocks[blocks.size() - 1]["end"] = m_start

	var m_toilet_e: float = m_start + toilet_dur
	var m_vanity_e: float = m_toilet_e + vanity_dur
	blocks.append(_blk(
		m_start, m_toilet_e,
		"h2_" + m_tag + "_toilet", "Morning Hygiene (Restroom)", "HYGIENE_TOILET", "", "sleep", "messy", m_tag
	))
	blocks.append(_blk(
		m_toilet_e, m_vanity_e,
		"h2_" + m_tag + "_vanity", "Washing Face & Brushing Teeth", "HYGIENE_VANITY", "toothbrush", "sleep", "messy", m_tag
	))
	blocks.append(_blk(
		m_vanity_e, m_end,
		"h2_" + m_tag + "_vanity", "Morning Grooming", "GROOM_HAIR", "", "sleep", "messy", m_tag
	))
	t_cur = m_end

	# =========================================================================
	# 3. BACK TO BERTH 3: MAKING BED & CHANGING CLOTHES
	# =========================================================================
	blocks.append(_blk(
		t_cur, t_cur + 2.5,
		"h2_berth_kwame_side", "Making Bed", "MAKE_BED", "", "sleep", "made", ""
	))
	t_cur += 2.5

	var first_outfit: String = "gym" if has_gym_w1 else "casual"
	var first_change_lbl: String = "Changing into Gym Kit" if has_gym_w1 else "Changing into Casual Henley"
	blocks.append(_blk(
		t_cur, t_cur + 3.0,
		"h2_berth_kwame_wardrobe", first_change_lbl, "CHANGE_CLOTHES", "", first_outfit, "made", "berth"
	))
	t_cur += 3.0

	# =========================================================================
	# 4. MORNING GYM (WINDOW 1) + MANDATORY POST-GYM SHOWER & TOWEL DRY
	# =========================================================================
	if has_gym_w1:
		var g1_wp: String = str(gym_window.get("wp", "bsmt_gym_treadmill"))
		var g1_pose: String = str(gym_window.get("pose", "GYM_TREADMILL"))
		var g1_lbl: String = str(gym_window.get("label", gym_window.get("lbl", "H1 Gym (Morning Workout)")))
		var g1_s: float = maxf(t_cur + 2.5, float(gym_window.get("start", 390.0)))
		var g1_e: float = clampf(float(gym_window.get("end", 438.0)), g1_s + 28.0, 452.0)

		blocks.append(_blk(
			t_cur, g1_s,
			"h2_galley_sink", "Pre-Workout Hydration", "IDLE", "water_bottle", "gym", "made", ""
		))
		blocks.append(_blk(
			g1_s, g1_e,
			g1_wp, g1_lbl, g1_pose, "", "gym", "made", ""
		))
		blocks.append(_blk(
			g1_e, g1_e + 3.0,
			"h2_berth_kwame_wardrobe", "Grabbing Bath Towel", "CHANGE_CLOTHES", "towel", "shower", "made", "berth"
		))
		t_cur = g1_e + 3.0

		var sh1: Dictionary = _alloc_pod(pod_allocator, t_cur, 9.5, "H2_PLAYER", "shower", 7.0, "vanity", 2.5)
		var sh1_s: float = maxf(t_cur, float(sh1["start"]))
		var sh1_e: float = maxf(sh1_s + 9.5, float(sh1["end"]))
		var sh1_tag: String = str(sh1["tag"])
		if sh1_s > t_cur + 0.05:
			blocks.append(_blk(
				t_cur, sh1_s,
				"h2_berth_kwame_side", "Post-Gym Cool Down", "IDLE", "towel", "shower", "made", ""
			))
		elif sh1_s > t_cur + 0.001:
			blocks[blocks.size() - 1]["end"] = sh1_s
		blocks.append(_blk(
			sh1_s, sh1_s + 7.0,
			"h2_" + sh1_tag + "_shower", "Post-Gym Shower", "HYGIENE_SHOWER", "", "shower", "made", sh1_tag
		))
		blocks.append(_blk(
			sh1_s + 7.0, sh1_e,
			"h2_" + sh1_tag + "_vanity", "Toweling Dry", "TOWEL_DRY", "towel", "shower", "made", sh1_tag
		))
		t_cur = sh1_e
		blocks.append(_blk(
			t_cur, t_cur + 3.0,
			"h2_berth_kwame_wardrobe", "Changing into Casual Henley", "CHANGE_CLOTHES", "", "casual", "made", "berth"
		))
		t_cur += 3.0

	# =========================================================================
	# 5. STRONG BRITISH TEA, BREAKFAST PREP, EATING & DISH RINSE (CASUAL)
	# =========================================================================
	blocks.append(_blk(
		t_cur, t_cur + 3.0,
		"h2_galley_coffee", "Brewing Morning Tea", "COOK_PREP", "mug", "casual", "made", ""
	))
	t_cur += 3.0

	if is_bfast_cook:
		blocks.append(_blk(
			t_cur, t_cur + 3.5,
			"h2_galley_fridge", "Breakfast Ingredients", "IDLE", "dish", "casual", "made", ""
		))
		t_cur += 3.5
		blocks.append(_blk(
			t_cur, t_cur + 11.5,
			"h2_galley_stove", "Cooking Hearty Breakfast", "COOK_PREP", "dish", "casual", "made", ""
		))
		t_cur += 11.5

	var bfast_dur: float = 38.0 if is_rest_day else (20.0 + _rand_unit(sol_index, 23) * 4.5)
	if not is_rest_day:
		# Guarantee weekday breakfast + rinse + work change ends well before 09:00 (540.0)
		bfast_dur = minf(bfast_dur, maxf(14.0, 522.0 - t_cur))
	blocks.append(_blk(
		t_cur, t_cur + bfast_dur,
		"h2_galley_seat_2", "Communal Brunch" if is_rest_day else "Breakfast", "EAT_MEAL", "mug", "casual", "made", ""
	))
	t_cur += bfast_dur

	blocks.append(_blk(
		t_cur, t_cur + 3.0,
		"h2_galley_sink", "Rinsing Breakfast Dish", "WASH_DISHES", "dish", "casual", "made", ""
	))
	t_cur += 3.0

	# =========================================================================
	# 6. DAYTIME ROUTINE: SOL-7 REST DAY vs. DETAILED GEOLOGY WORKDAY
	# =========================================================================
	# Shared sacred Lunch anchor: strictly covers 12:15 (735.0) at h2_galley_seat_2!
	var lunch_seat_s: float = 715.0 + _rand_unit(sol_index, 31) * 4.0 # 715..719
	var lunch_end: float = lunch_seat_s + 30.0 + _rand_unit(sol_index, 37) * 4.0 # 745..753
	var lunch_hand_s: float = lunch_seat_s - 7.5
	var lunch_fridge_s: float = lunch_seat_s - 5.5
	var lunch_stove_s: float = lunch_seat_s - 3.0
	var after_lunch_t: float = lunch_end + 2.5

	# Shared Dinner anchor (~1094..1134, all in casual)
	var dinner_start: float = 1093.0 + _rand_unit(sol_index, 41) * 3.0 # 1093..1096
	var dinner_end: float = 1134.0
	var dinner_prep_start: float = (dinner_start - 20.0) if is_dinner_cook else dinner_start

	if is_rest_day:
		# --- SOL-7 REST DAY (NO ROCK SAW, CASUAL ALL DAY!) ---
		var sweep_end: float = minf(lunch_hand_s - 65.0, t_cur + 22.0)
		var dust_end: float = minf(lunch_hand_s - 50.0, sweep_end + 14.0)
		blocks.append(_blk(
			t_cur, sweep_end,
			"h2_common_center", "Sol-7 Hab Sweeping", "SWEEP", "broom", "casual", "made", ""
		))
		blocks.append(_blk(
			sweep_end, dust_end,
			"h2_berth_kwame_desk", "Dusting Berth Core Samples", "CLEAN_WIPE", "sponge", "casual", "made", ""
		))
		blocks.append(_blk(
			dust_end, lunch_hand_s,
			"h2_berth_kwame_desk", "Earth Video-Mail", "SIT_DESK", "tablet", "casual", "made", ""
		))

		# Lunch sequence (casual)
		blocks.append(_blk(lunch_hand_s, lunch_fridge_s, "h2_galley_sink", "Pre-Lunch Handwash", "HYGIENE_VANITY", "", "casual", "made", ""))
		blocks.append(_blk(lunch_fridge_s, lunch_stove_s, "h2_galley_fridge", "Lunch Ingredients", "IDLE", "dish", "casual", "made", ""))
		blocks.append(_blk(lunch_stove_s, lunch_seat_s, "h2_galley_stove", "Warming Lunch", "COOK_PREP", "dish", "casual", "made", ""))
		blocks.append(_blk(lunch_seat_s, lunch_end, "h2_galley_seat_2", "Lunch", "EAT_MEAL", "mug", "casual", "made", ""))
		blocks.append(_blk(lunch_end, after_lunch_t, "h2_galley_sink", "Rinsing Lunch Dish", "WASH_DISHES", "dish", "casual", "made", ""))

		# Relaxed afternoon cataloging + H3 chess & chat
		var mid_pm: float = (after_lunch_t + dinner_prep_start) * 0.5
		blocks.append(_blk(
			after_lunch_t, mid_pm,
			"h2_kwame_shelf", "Cataloging Core Shelf", "WORK_BENCH", "core", "casual", "made", ""
		))
		blocks.append(_blk(
			mid_pm, dinner_prep_start,
			"h3_game_entry", "H3 Chess & Chat", "CHAT", "mug", "casual", "made", ""
		))

		# Two relaxed Sol-7 restroom stops (AM + PM in H2 before heading to H3 chess, strictly clear of 735.0)
		blocks = _splice_restroom(blocks, pod_allocator, 656.0 + _rand_unit(sol_index, 61) * 8.0, 3.0, 2.0, "casual", "H2_PLAYER", false)
		blocks = _splice_restroom(blocks, pod_allocator, minf(mid_pm - 10.0, 892.0 + _rand_unit(sol_index, 67) * 6.0), 3.0, 2.0, "casual", "H2_PLAYER", false)
		t_cur = dinner_prep_start
	else:
		# --- WEEKDAY GEOLOGY SHIFT (WORK OUTFIT) ---
		blocks.append(_blk(
			t_cur, t_cur + 3.0,
			"h2_berth_kwame_wardrobe", "Pulling On Geology Field Shirt", "CHANGE_CLOTHES", "", "work", "made", "berth"
		))
		t_cur += 3.0

		# Morning shifts (MUST cover 09:00 = 540.0 in h2_lab_n01!)
		var m_split1: float = 580.0 + _rand_unit(sol_index, 51) * 10.0 # 580..590
		var m_split2: float = 642.0
		blocks.append(_blk(
			t_cur, m_split1,
			"h2_lab_n01", "H2 N-01 Petrology Microscope", "WORK_LAB", "core", "work", "made", ""
		))
		blocks.append(_blk(
			m_split1, m_split2,
			"h2_kwame_rack", "H2 N-01 Core Rack Logging", "WORK_BENCH", "core", "work", "made", ""
		))
		blocks.append(_blk(
			m_split2, lunch_hand_s,
			"h2_kwame_saw", "H2 N-01 Diamond Rock Saw", "WORK_BENCH", "core", "work", "made", ""
		))

		# Lunch sequence (work outfit, strictly covers 12:15 = 735.0!)
		blocks.append(_blk(lunch_hand_s, lunch_fridge_s, "h2_galley_sink", "Pre-Lunch Basalt Handwash", "HYGIENE_VANITY", "", "work", "made", ""))
		blocks.append(_blk(lunch_fridge_s, lunch_stove_s, "h2_galley_fridge", "Lunch Ingredients", "IDLE", "dish", "work", "made", ""))
		blocks.append(_blk(lunch_stove_s, lunch_seat_s, "h2_galley_stove", "Warming Lunch", "COOK_PREP", "dish", "work", "made", ""))
		blocks.append(_blk(lunch_seat_s, lunch_end, "h2_galley_seat_2", "Lunch", "EAT_MEAL", "mug", "work", "made", ""))
		blocks.append(_blk(lunch_end, after_lunch_t, "h2_galley_sink", "Rinsing Lunch Dish", "WASH_DISHES", "dish", "work", "made", ""))

		# Afternoon shifts & end-of-shift hygiene/gym calculation
		var needs_rocksaw_shower: bool = (not has_gym_w2) and (sol_index % 2 == 0)
		var g2_s: float = maxf(985.0, float(gym_window.get("start", 990.0)))
		var g2_e: float = clampf(float(gym_window.get("end", 1036.0)), g2_s + 30.0, 1044.0)

		var shift_end: float = 0.0
		if has_gym_w2:
			shift_end = g2_s - 3.0
		elif needs_rocksaw_shower:
			shift_end = minf(dinner_prep_start - 21.0, 1052.0)
		else:
			shift_end = minf(dinner_prep_start - 6.0, 1066.0)

		var a_split1: float = 845.0 # Covers 13:20 (800.0) at h2_kwame_shelf
		var a_split2: float = 945.0 # Covers 15:10 (910.0) at cross-hab delivery
		blocks.append(_blk(
			after_lunch_t, a_split1,
			"h2_kwame_shelf", "H2 Core Display Shelf", "WORK_BENCH", "core", "work", "made", ""
		))
		if collab_mode != 2:
			blocks.append(_blk(
				a_split1, a_split2,
				"h3_mei_crusher", "Basalt Delivery (H3 Mei)", "CHAT", "core", "work", "made", ""
			))
		else:
			blocks.append(_blk(
				a_split1, a_split2,
				"h2_tessa_dropoff", "Core Split Drop (Tessa)", "CHAT", "core", "work", "made", ""
			))

		var sweep_saw_s: float = maxf(a_split2 + 16.0, shift_end - 8.0)
		blocks.append(_blk(
			a_split2, sweep_saw_s,
			"h2_lab_n01", "H2 N-01 Thin-Section Log", "WORK_LAB", "core", "work", "made", ""
		))
		blocks.append(_blk(
			sweep_saw_s, shift_end,
			"h2_lab_n01", "Sweeping Rock-Saw Basalt Dust", "SWEEP", "broom", "work", "made", ""
		))

		# Splice AM Hydration Refill (616..623), AM Restroom + Basalt Handwash (~660), PM Restroom (~958)
		var am_hyd_s: float = 616.0 + _rand_unit(sol_index, 53) * 5.0
		blocks = _splice_block(blocks, _blk(
			am_hyd_s, am_hyd_s + 6.5,
			"h2_galley_sink", "Hydration Water Refill", "IDLE", "water_bottle", "work", "made", ""
		))
		blocks = _splice_restroom(blocks, pod_allocator, 658.0 + _rand_unit(sol_index, 57) * 8.0, 3.0, 2.2, "work", "H2_PLAYER", true)
		var pm_rr_s: float = minf(sweep_saw_s - 6.5, 956.0 + _rand_unit(sol_index, 59) * 5.0)
		if pm_rr_s >= a_split2 + 2.0:
			blocks = _splice_restroom(blocks, pod_allocator, pm_rr_s, 3.0, 2.2, "work", "H2_PLAYER", true)

		# --- END-OF-SHIFT CHANGING / PRE-DINNER GYM / POST-ROCK-SAW SHOWER ---
		t_cur = shift_end
		if has_gym_w2:
			var g2_wp: String = str(gym_window.get("wp", "bsmt_gym_treadmill"))
			var g2_pose: String = str(gym_window.get("pose", "GYM_TREADMILL"))
			var g2_lbl: String = str(gym_window.get("label", gym_window.get("lbl", "H1 Gym (Pre-Dinner Workout)")))
			blocks.append(_blk(
				t_cur, g2_s,
				"h2_berth_kwame_wardrobe", "Changing into Gym Kit", "CHANGE_CLOTHES", "", "gym", "made", "berth"
			))
			blocks.append(_blk(
				g2_s, g2_e,
				g2_wp, g2_lbl, g2_pose, "", "gym", "made", ""
			))
			blocks.append(_blk(
				g2_e, g2_e + 3.0,
				"h2_berth_kwame_wardrobe", "Grabbing Bath Towel", "CHANGE_CLOTHES", "towel", "shower", "made", "berth"
			))
			t_cur = g2_e + 3.0

			var sh2: Dictionary = _alloc_pod(pod_allocator, t_cur, 9.5, "H2_PLAYER", "shower", 7.0, "vanity", 2.5)
			var sh2_s: float = maxf(t_cur, float(sh2["start"]))
			var sh2_e: float = maxf(sh2_s + 9.5, float(sh2["end"]))
			var sh2_tag: String = str(sh2["tag"])
			if sh2_s > t_cur + 0.05:
				blocks.append(_blk(
					t_cur, sh2_s,
					"h2_berth_kwame_side", "Post-Gym Cool Down", "IDLE", "towel", "shower", "made", ""
				))
			elif sh2_s > t_cur + 0.001:
				blocks[blocks.size() - 1]["end"] = sh2_s
			blocks.append(_blk(
				sh2_s, sh2_s + 7.0,
				"h2_" + sh2_tag + "_shower", "Post-Gym Shower", "HYGIENE_SHOWER", "", "shower", "made", sh2_tag
			))
			blocks.append(_blk(
				sh2_s + 7.0, sh2_e,
				"h2_" + sh2_tag + "_vanity", "Toweling Dry", "TOWEL_DRY", "towel", "shower", "made", sh2_tag
			))
			t_cur = sh2_e
			blocks.append(_blk(
				t_cur, t_cur + 3.0,
				"h2_berth_kwame_wardrobe", "Changing into Casual Henley", "CHANGE_CLOTHES", "", "casual", "made", "berth"
			))
			t_cur += 3.0
		elif needs_rocksaw_shower:
			blocks.append(_blk(
				t_cur, t_cur + 3.0,
				"h2_berth_kwame_wardrobe", "Stripping Dusty Field Shirt", "CHANGE_CLOTHES", "towel", "shower", "made", "berth"
			))
			t_cur += 3.0

			var sh_saw: Dictionary = _alloc_pod(pod_allocator, t_cur, 10.0, "H2_PLAYER", "shower", 7.5, "vanity", 2.5)
			var shs_s: float = maxf(t_cur, float(sh_saw["start"]))
			var shs_e: float = maxf(shs_s + 10.0, float(sh_saw["end"]))
			var shs_tag: String = str(sh_saw["tag"])
			if shs_s > t_cur + 0.05:
				blocks.append(_blk(
					t_cur, shs_s,
					"h2_berth_kwame_side", "Waiting for Shower Pod", "IDLE", "towel", "shower", "made", ""
				))
			elif shs_s > t_cur + 0.001:
				blocks[blocks.size() - 1]["end"] = shs_s
			blocks.append(_blk(
				shs_s, shs_s + 7.5,
				"h2_" + shs_tag + "_shower", "Post-Rock-Saw Shower", "HYGIENE_SHOWER", "", "shower", "made", shs_tag
			))
			blocks.append(_blk(
				shs_s + 7.5, shs_e,
				"h2_" + shs_tag + "_vanity", "Toweling Dry", "TOWEL_DRY", "towel", "shower", "made", shs_tag
			))
			t_cur = shs_e
			blocks.append(_blk(
				t_cur, t_cur + 3.0,
				"h2_berth_kwame_wardrobe", "Changing into Casual Henley", "CHANGE_CLOTHES", "", "casual", "made", "berth"
			))
			t_cur += 3.0
		else:
			blocks.append(_blk(
				t_cur, t_cur + 3.0,
				"h2_berth_kwame_wardrobe", "Changing into Casual Henley", "CHANGE_CLOTHES", "", "casual", "made", "berth"
			))
			t_cur += 3.0

		if t_cur < dinner_prep_start - 0.05:
			blocks.append(_blk(
				t_cur, dinner_prep_start,
				"h2_lounge_read", "Pre-Dinner Unwind", "SIT_SOFA", "mug", "casual", "made", ""
			))
			t_cur = dinner_prep_start
		elif t_cur < dinner_prep_start:
			blocks[blocks.size() - 1]["end"] = dinner_prep_start
			t_cur = dinner_prep_start

	# =========================================================================
	# 7. DINNER COOK, SEATED DINNER & CLEANUP (ALL CASUAL)
	# =========================================================================
	if is_dinner_cook:
		var d_hand_e: float = t_cur + 2.0
		var d_fridge_e: float = d_hand_e + 4.0
		var d_cook_e: float = maxf(dinner_start, d_fridge_e + 14.0)
		blocks.append(_blk(t_cur, d_hand_e, "h2_galley_sink", "Pre-Cook Handwash", "HYGIENE_VANITY", "", "casual", "made", ""))
		blocks.append(_blk(d_hand_e, d_fridge_e, "h2_galley_fridge", "Dinner Prep (Ingredients)", "IDLE", "dish", "casual", "made", ""))
		blocks.append(_blk(d_fridge_e, d_cook_e, "h2_galley_stove", "Cooking Dinner", "COOK_PREP", "dish", "casual", "made", ""))
		t_cur = d_cook_e

	var din_end_eff: float = maxf(dinner_end, t_cur + 26.0)
	blocks.append(_blk(
		t_cur, din_end_eff,
		"h2_galley_seat_2", "Dinner", "EAT_MEAL", "mug", "casual", "made", ""
	))
	t_cur = din_end_eff

	if is_dinner_dish:
		blocks.append(_blk(t_cur, t_cur + 8.5, "h2_galley_sink", "Washing Dinner Dishes", "WASH_DISHES", "dish", "casual", "made", ""))
		t_cur += 8.5
		blocks.append(_blk(t_cur, t_cur + 3.5, "h2_galley_stove", "Wiping Galley Counter", "CLEAN_WIPE", "sponge", "casual", "made", ""))
		t_cur += 3.5
		blocks.append(_blk(t_cur, t_cur + 3.5, "h2_common_center", "Sweeping Galley Floor", "SWEEP", "broom", "casual", "made", ""))
		t_cur += 3.5
	else:
		blocks.append(_blk(t_cur, t_cur + 2.0, "h2_galley_sink", "Rinsing Dinner Plate", "WASH_DISHES", "dish", "casual", "made", ""))
		t_cur += 2.0

	# =========================================================================
	# 8. EVENING RECREATION (GYM W3 / CARDS / TV_MOVIES / READING-CHESS)
	# =========================================================================
	var rec_end: float = 1290.0
	var is_eve_gym: bool = (rec_choice == "GYM") or (gym_win_id == 3)
	if is_eve_gym:
		var g3_wp: String = str(gym_window.get("wp", "bsmt_gym_treadmill"))
		var g3_pose: String = str(gym_window.get("pose", "GYM_TREADMILL"))
		var g3_lbl: String = str(gym_window.get("label", gym_window.get("lbl", "H1 Gym (Evening Session)")))
		var g3_s: float = maxf(t_cur + 3.5, float(gym_window.get("start", 1165.0)))
		var g3_e: float = clampf(float(gym_window.get("end", 1220.0)), g3_s + 30.0, 1232.0)

		if g3_s - 3.0 > t_cur + 0.05:
			blocks.append(_blk(
				t_cur, g3_s - 3.0,
				"h2_lounge_entry", "Evening Chat", "CHAT", "water_bottle", "casual", "made", ""
			))
		else:
			g3_s = t_cur + 3.0
		blocks.append(_blk(
			g3_s - 3.0, g3_s,
			"h2_berth_kwame_wardrobe", "Changing into Gym Kit", "CHANGE_CLOTHES", "", "gym", "made", "berth"
		))
		blocks.append(_blk(
			g3_s, g3_e,
			g3_wp, g3_lbl, g3_pose, "", "gym", "made", ""
		))
		blocks.append(_blk(
			g3_e, g3_e + 3.0,
			"h2_berth_kwame_wardrobe", "Grabbing Bath Towel", "CHANGE_CLOTHES", "towel", "shower", "made", "berth"
		))
		t_cur = g3_e + 3.0

		var sh3: Dictionary = _alloc_pod(pod_allocator, t_cur, 9.5, "H2_PLAYER", "shower", 7.0, "vanity", 2.5)
		var sh3_s: float = maxf(t_cur, float(sh3["start"]))
		var sh3_e: float = maxf(sh3_s + 9.5, float(sh3["end"]))
		var sh3_tag: String = str(sh3["tag"])
		if sh3_s > t_cur + 0.05:
			blocks.append(_blk(
				t_cur, sh3_s,
				"h2_berth_kwame_side", "Post-Gym Cool Down", "IDLE", "towel", "shower", "made", ""
			))
		elif sh3_s > t_cur + 0.001:
			blocks[blocks.size() - 1]["end"] = sh3_s
		blocks.append(_blk(
			sh3_s, sh3_s + 7.0,
			"h2_" + sh3_tag + "_shower", "Post-Gym Shower", "HYGIENE_SHOWER", "", "shower", "made", sh3_tag
		))
		blocks.append(_blk(
			sh3_s + 7.0, sh3_e,
			"h2_" + sh3_tag + "_vanity", "Toweling Dry", "TOWEL_DRY", "towel", "shower", "made", sh3_tag
		))
		t_cur = sh3_e
		blocks.append(_blk(
			t_cur, t_cur + 3.0,
			"h2_berth_kwame_wardrobe", "Changing into Casual Henley", "CHANGE_CLOTHES", "", "casual", "made", "berth"
		))
		t_cur += 3.0
		if t_cur < rec_end - 0.05:
			blocks.append(_blk(
				t_cur, rec_end,
				"h2_lounge_read", "Post-Workout Relax", "SIT_SOFA", "water_bottle", "casual", "made", ""
			))
			t_cur = rec_end
	else:
		if rec_choice == "CARDS":
			blocks.append(_blk(t_cur, rec_end, "h2_galley_seat_2", "Playing Cards & Chess", "SIT_GAME", "mug", "casual", "made", ""))
		elif rec_choice == "TV_MOVIES":
			blocks.append(_blk(t_cur, rec_end, "h2_lounge_tv_1", "Lounge TV / Movie", "SIT_SOFA", "mug", "casual", "made", ""))
		else:
			blocks.append(_blk(t_cur, rec_end, "h2_berth_kwame_desk", "Chess Study & Reading", "SIT_DESK", "", "casual", "made", ""))
		t_cur = rec_end

	# =========================================================================
	# 9. BEDTIME WIND-DOWN, PRE-BED HYGIENE, SLEEPWEAR, TURN-DOWN & SLEEPING
	# =========================================================================
	var prebed_req: float = maxf(t_cur + 6.0, bed_eff - 12.0)
	var pb_slot: Dictionary = _alloc_pod(pod_allocator, prebed_req, 7.3, "H2_PLAYER", "toilet", 2.8, "vanity", 4.5)
	var pb_s: float = maxf(t_cur + 2.0, float(pb_slot["start"]))
	var pb_e: float = maxf(pb_s + 7.3, float(pb_slot["end"]))
	var pb_tag: String = str(pb_slot["tag"])

	blocks.append(_blk(
		t_cur, pb_s,
		"h2_berth_kwame_desk", "Studying Chess Positions", "SIT_DESK", "", "casual", "made", ""
	))
	blocks.append(_blk(
		pb_s, pb_s + 2.8,
		"h2_" + pb_tag + "_toilet", "Evening Hygiene (Restroom)", "HYGIENE_TOILET", "", "casual", "made", pb_tag
	))
	blocks.append(_blk(
		pb_s + 2.8, pb_e,
		"h2_" + pb_tag + "_vanity", "Brushing Teeth & Face Rinse", "HYGIENE_VANITY", "toothbrush", "casual", "made", pb_tag
	))
	blocks.append(_blk(
		pb_e, pb_e + 3.0,
		"h2_berth_kwame_wardrobe", "Changing into Sleepwear", "CHANGE_CLOTHES", "", "sleep", "made", "berth"
	))
	# Bedtime: directly enter sleep block — Hab1CrewRoutines plays atomic 4.6 s `get_into_bed`
	# choreography (peels sheet back 0.0-1.4 s -> climbs in -> pulls blanket over chest -> tucked_occupied!)
	blocks.append(_blk(
		pb_e + 3.0, 1600.0,
		"h2_berth_kwame", "Sleeping", "SLEEP_SUPINE", "", "sleep", "tucked_occupied", "berth"
	))

	return _finalize_timeline(blocks)


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------

static func _hash_u32(sol_index: int, salt: int) -> int:
	var h: int = (sol_index * 73856093) ^ (607 * 19349663) ^ (salt * 83492791)
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h) * 0x45d9f3b
	h = ((h >> 16) ^ h)
	return h & 0x7fffffff


static func _rand_unit(sol_index: int, salt: int) -> float:
	return float(_hash_u32(sol_index, salt) % 100000) / 100000.0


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


static func _alloc_pod(
	pod_allocator: Callable,
	desired_start: float,
	duration: float,
	hab: String = "H2_PLAYER",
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
		elif argc == 3:
			res = pod_allocator.call(hab, desired_start, duration)
		else:
			res = pod_allocator.call(desired_start, duration)
		if res is Dictionary:
			var d: Dictionary = res as Dictionary
			var s0: float = float(d.get("start", desired_start))
			var e0: float = float(d.get("end", s0 + duration))
			return {
				"pod": 1,
				"tag": MY_HYG_SIDE,
				"start": s0,
				"end": e0,
			}
	return {"pod": 1, "tag": MY_HYG_SIDE, "start": desired_start, "end": desired_start + duration}


static func _splice_restroom(
	blocks: Array[Dictionary],
	pod_allocator: Callable,
	desired_start: float,
	toilet_dur: float,
	wash_dur: float,
	outfit: String,
	hab: String,
	is_basalt_wash: bool
) -> Array[Dictionary]:
	var total_dur: float = toilet_dur + wash_dur
	var slot: Dictionary = _alloc_pod(pod_allocator, desired_start, total_dur, hab, "toilet", toilet_dur, "vanity", wash_dur)
	var s0: float = float(slot["start"])
	var e0: float = maxf(s0 + total_dur, float(slot["end"]))
	var ptag: String = str(slot["tag"])
	# Strictly guard sacred 09:00 (540), Lunch (715..755), 13:20 (800), and 15:10 (910) anchors
	if (s0 < 546.0 and e0 > 534.0) or (s0 < 756.0 and e0 > 707.0) or (s0 < 806.0 and e0 > 794.0) or (s0 < 918.0 and e0 > 902.0):
		return blocks
	var wash_lbl: String = "Basalt-Dust Handwash" if is_basalt_wash else "Handwash (Vanity)"
	var out: Array[Dictionary] = _splice_block(blocks, _blk(
		s0, s0 + toilet_dur,
		"h2_" + ptag + "_toilet", "Restroom Break", "HYGIENE_TOILET", "", outfit, "made", ptag
	))
	out = _splice_block(out, _blk(
		s0 + toilet_dur, e0,
		"h2_" + ptag + "_vanity", wash_lbl, "HYGIENE_VANITY", "", outfit, "made", ptag
	))
	return out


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


static func _finalize_timeline(raw_blocks: Array[Dictionary]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for b in raw_blocks:
		if float(b["end"]) > float(b["start"]) + 0.0005:
			out.append(b)
	if out.is_empty():
		return [_blk(0.0, 1600.0, "h2_berth_kwame", "Sleeping", "SLEEP_SUPINE", "", "sleep", "tucked_occupied", "")]
	out[0]["start"] = 0.0
	for i in range(out.size() - 1):
		out[i]["end"] = float(out[i + 1]["start"])
	out[out.size() - 1]["end"] = 1600.0
	return out
