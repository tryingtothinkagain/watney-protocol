extends SceneTree
## Headless astronomical verification for MarsClock & mars_sky.gdshader:
## - Real Gregorian calendar dates & Allison-McEwen / Mars24 Ls progression over a 668.6-sol Martian year
## - Seasonal daylight length swing at Arcadia Planitia (39.8° N)
## - Topocentric Phobos (rises West, sets East, parallax altitude, Mars shadow eclipse)
## - Topocentric Deimos (rises slowly East, sets West ~2.5 sols later)
## - Keplerian Earth ephemeris (max elongation < 48 deg, synodic phase, conjunction glare fade)
## - Orthonormal sky_to_galactic Basis (det = +1.0, fixed Mars NCP in Cygnus, diurnal + seasonal drift)

const MarsClockScript := preload("res://scripts/world/mars_clock.gd")
const MarsSkyShader := preload("res://shaders/mars_sky.gdshader")


func _init() -> void:
	var failures: Array[String] = []
	_test_calendar_and_seasons_full_martian_year(failures)
	_test_seasonal_daylight_swing_arcadia(failures)
	_test_phobos_west_to_east_and_eclipse(failures)
	_test_deimos_east_to_west_slow_transit(failures)
	_test_earth_keplerian_elongation_and_synodic_cycle(failures)
	_test_sky_to_galactic_orthonormal_and_shader_binding(failures)

	if failures.is_empty():
		print("PASS: all Mars astronomy & ephemeris verification checks succeeded.")
		quit(0)
	else:
		for f in failures:
			push_error("FAIL: " + f)
		quit(1)


func _assert(cond: bool, msg: String, failures: Array[String]) -> void:
	if not cond:
		failures.append(msg)
	else:
		print("  OK: " + msg)


func _basis_max_ortho_error(b: Basis) -> float:
	var prod := b * b.transposed()
	var err := 0.0
	err = maxf(err, absf(prod.x.x - 1.0))
	err = maxf(err, absf(prod.y.y - 1.0))
	err = maxf(err, absf(prod.z.z - 1.0))
	err = maxf(err, absf(prod.x.y))
	err = maxf(err, absf(prod.x.z))
	err = maxf(err, absf(prod.y.x))
	err = maxf(err, absf(prod.y.z))
	err = maxf(err, absf(prod.z.x))
	err = maxf(err, absf(prod.z.y))
	return err


func _test_calendar_and_seasons_full_martian_year(failures: Array[String]) -> void:
	print("[Test 1] Arrival UTC date (2037-12-17), Ls & asymmetric Martian seasons over 668.6 sols...")
	var clock = MarsClockScript.new()
	clock.set_time(1, MarsClockScript.DEFAULT_START_MINUTES)

	var dt0: Dictionary = clock.get_earth_date_dict()
	var date_str: String = clock.format_earth_date()
	var ls0: float = clock.get_solar_longitude_deg()
	print("  Sol 1 09:00 -> %s | JD %.4f | %s (Ls %.2f°) | Clock: %s" % [
		date_str, clock.get_julian_date_utc(), clock.get_season_name(), ls0, clock.format_clock_text()
	])

	_assert(date_str == "2037-12-17 UTC", "Sol 1 09:00 anchors to 2037-12-17 UTC (got '%s')" % date_str, failures)
	_assert(int(dt0["year"]) == 2037 and int(dt0["month"]) == 12 and int(dt0["day"]) == 17, "Earth date dict matches 2037-12-17", failures)
	_assert(absf(clock.get_julian_date_utc() - 2465409.8757) < 0.01, "Sol 1 09:00 JD matches 2465409.88 (got %.4f)" % clock.get_julian_date_utc(), failures)
	_assert(clock.get_formatted_time() == "Sol 1  09:00", "Backward-compatible get_formatted_time() preserved ('%s')" % clock.get_formatted_time(), failures)
	_assert(clock.format_clock_text().find("2037-12-17 UTC") >= 0 and clock.format_clock_text().find("Ls ") >= 0, "format_clock_text() displays UTC date & Ls", failures)
	_assert(ls0 > 344.0 and ls0 < 350.0, "2037-12-17 Ls lands in late Northern Winter ~346.6° (got %.2f°)" % ls0, failures)
	_assert(clock.get_season_name() == "Northern Winter", "Sol 1 season is Northern Winter (got '%s')" % clock.get_season_name(), failures)

	# Sweep a full Martian year (669 sols) and count season durations
	var spring_sols := 0
	var summer_sols := 0
	var autumn_sols := 0
	var winter_sols := 0
	for s in range(1, 670):
		clock.set_time(s, 738.5)
		var season: String = clock.get_season_name()
		match season:
			"Northern Spring":
				spring_sols += 1
			"Northern Summer":
				summer_sols += 1
			"Northern Autumn":
				autumn_sols += 1
			"Northern Winter":
				winter_sols += 1

	print("  Full Martian year season lengths (sols): Spring=%d, Summer=%d, Autumn=%d, Winter=%d" % [
		spring_sols, summer_sols, autumn_sols, winter_sols
	])
	var warm_half := spring_sols + summer_sols
	var cold_half := autumn_sols + winter_sols
	_assert(spring_sols >= 188 and spring_sols <= 198, "Northern Spring ~193 sols (got %d)" % spring_sols, failures)
	_assert(summer_sols >= 174 and summer_sols <= 184, "Northern Summer ~179 sols (got %d)" % summer_sols, failures)
	_assert(autumn_sols >= 138 and autumn_sols <= 148, "Northern Autumn ~143 sols (got %d)" % autumn_sols, failures)
	_assert(winter_sols >= 149 and winter_sols <= 159, "Northern Winter ~154 sols (got %d)" % winter_sols, failures)
	_assert(warm_half > cold_half + 65, "Eccentric orbit makes N. Spring+Summer (%d) >> N. Autumn+Winter (%d)" % [warm_half, cold_half], failures)

	# Check exact Ls wrap after 1 tropical Martian year (668.5991 sols)
	var target_total_sols := 0.365606 + MarsClockScript.MARS_TROPICAL_YEAR_SOLS
	var target_sol := int(floor(target_total_sols)) + 1
	var target_min: float = (target_total_sols - floor(target_total_sols)) * float(clock.sol_length_minutes)
	clock.set_time(target_sol, target_min)
	var ls_after: float = clock.get_solar_longitude_deg()
	var d_ls := absf(wrapf(ls_after - ls0, -180.0, 180.0))
	print("  After 668.60 sols -> %s | Ls %.2f° (delta=%.3f°)" % [clock.format_earth_date(), ls_after, d_ls])
	_assert(d_ls < 0.35, "Ls returns to start value after 668.60 sols (delta=%.3f°)" % d_ls, failures)
	var dt1: Dictionary = clock.get_earth_date_dict()
	_assert(int(dt1["year"]) == 2039 and int(dt1["month"]) == 11, "1 Martian year after 2037-12-17 lands in Nov 2039 (got %s)" % clock.format_earth_date(), failures)

	clock.free()


func _test_seasonal_daylight_swing_arcadia(failures: Array[String]) -> void:
	print("[Test 2] Seasonal daylight lengths & solar arc at Arcadia Planitia (39.8° N)...")
	var clock = MarsClockScript.new()
	_assert(absf(clock.site_latitude_deg - 39.8) < 0.01, "Default site latitude is 39.8° N (Arcadia Planitia)", failures)

	# Locate closest sols to Vernal Equinox (Ls=0), Summer Solstice (Ls=90), Autumnal Equinox (Ls=180), Winter Solstice (Ls=270)
	var best_sol := {0: 1, 90: 1, 180: 1, 270: 1}
	var best_err := {0: 999.0, 90: 999.0, 180: 999.0, 270: 999.0}
	for s in range(1, 670):
		clock.set_time(s, 738.5)
		var ls: float = clock.get_solar_longitude_deg()
		for target in [0, 90, 180, 270]:
			var err := absf(wrapf(ls - float(target), -180.0, 180.0))
			if err < float(best_err[target]):
				best_err[target] = err
				best_sol[target] = s

	clock.set_time(int(best_sol[0]), 738.5)
	var eq_day_h: float = clock.get_daylight_hours()
	var eq_noon_elev: float = clock.sun_elevation_deg

	clock.set_time(int(best_sol[90]), 738.5)
	var sum_day_h: float = clock.get_daylight_hours()
	var sum_noon_elev: float = clock.sun_elevation_deg
	var sum_sunrise: float = clock.get_sunrise_hour()
	var sum_sunset: float = clock.get_sunset_hour()

	clock.set_time(int(best_sol[270]), 738.5)
	var win_day_h: float = clock.get_daylight_hours()
	var win_noon_elev: float = clock.sun_elevation_deg
	var win_sunrise: float = clock.get_sunrise_hour()
	var win_sunset: float = clock.get_sunset_hour()

	print("  Equinox (Sol %d): Day=%.2fh, Noon=%.1f° | Summer (Sol %d): Day=%.2fh (%.2f..%.2fh), Noon=%.1f° | Winter (Sol %d): Day=%.2fh (%.2f..%.2fh), Noon=%.1f°" % [
		int(best_sol[0]), eq_day_h, eq_noon_elev,
		int(best_sol[90]), sum_day_h, sum_sunrise, sum_sunset, sum_noon_elev,
		int(best_sol[270]), win_day_h, win_sunrise, win_sunset, win_noon_elev
	])

	_assert(eq_day_h >= 12.1 and eq_day_h <= 12.5, "Equinox daylight ~12.3h at 39.8° N (got %.2fh)" % eq_day_h, failures)
	_assert(sum_day_h >= 14.8 and sum_day_h <= 15.8, "Northern Summer Solstice daylight ~15.4h (got %.2fh)" % sum_day_h, failures)
	_assert(win_day_h >= 8.8 and win_day_h <= 9.6, "Northern Winter Solstice daylight ~9.2h (got %.2fh)" % win_day_h, failures)
	_assert(sum_day_h - win_day_h > 5.5, "Large genuine seasonal daylight swing (>5.5h, got %.2fh)" % (sum_day_h - win_day_h), failures)
	_assert(absf(sum_noon_elev - 75.4) < 0.8, "Summer solstice noon elevation ~75.4° (got %.1f°)" % sum_noon_elev, failures)
	_assert(absf(win_noon_elev - 25.0) < 0.8, "Winter solstice noon elevation ~25.0° (got %.1f°)" % win_noon_elev, failures)

	# Verify sunrise/sunset hours match actual sun_elevation_deg zero-crossings & E->S->W arc
	clock.set_time(int(best_sol[90]), sum_sunrise * 60.0)
	var sr_dir: Vector3 = clock.get_sun_direction()
	_assert(absf(clock.sun_elevation_deg) < 0.6 and sr_dir.x > 0.7, "Summer sunrise crosses horizon in East (+X, elev=%.2f°, x=%.2f)" % [clock.sun_elevation_deg, sr_dir.x], failures)
	clock.set_time(int(best_sol[90]), 738.5)
	var noon_dir: Vector3 = clock.get_sun_direction()
	_assert(absf(noon_dir.x) < 0.05 and noon_dir.z < -0.1, "Noon sun transits South (-Z, z=%.2f)" % noon_dir.z, failures)
	clock.set_time(int(best_sol[90]), sum_sunset * 60.0)
	var ss_dir: Vector3 = clock.get_sun_direction()
	_assert(absf(clock.sun_elevation_deg) < 0.6 and ss_dir.x < -0.7, "Summer sunset crosses horizon in West (-X, elev=%.2f°, x=%.2f)" % [clock.sun_elevation_deg, ss_dir.x], failures)

	clock.free()


func _test_phobos_west_to_east_and_eclipse(failures: Array[String]) -> void:
	print("[Test 3] Phobos topocentric West-to-East transit, parallax & Mars shadow umbra eclipse...")
	var clock = MarsClockScript.new()

	# Scan 2 sols at 4-minute resolution to capture a complete rise-to-set transit of Phobos
	var in_transit := false
	var rise_dir := Vector3.ZERO
	var set_dir := Vector3.ZERO
	var peak_alt_deg := -90.0
	var peak_dir := Vector3.ZERO
	var rise_min := 0.0
	var set_min := 0.0
	var min_dist_km := 1e9
	var max_dist_km := 0.0
	var found_complete_transit := false

	for step in range(0, 740):
		var total_m := float(step) * 4.0
		var s := int(floor(total_m / clock.sol_length_minutes)) + 1
		var m := fposmod(total_m, clock.sol_length_minutes)
		clock.set_time(s, m)
		var pd: Vector3 = clock.phobos_direction
		var alt_deg := rad_to_deg(asin(clampf(pd.y, -1.0, 1.0)))

		if not in_transit and alt_deg > 1.0:
			# Only start recording if previous step was below horizon (true rise)
			if step > 0:
				in_transit = true
				rise_dir = pd
				rise_min = total_m
				peak_alt_deg = alt_deg
				peak_dir = pd
				min_dist_km = clock.phobos_distance_km
				max_dist_km = clock.phobos_distance_km
		elif in_transit:
			if alt_deg > peak_alt_deg:
				peak_alt_deg = alt_deg
				peak_dir = pd
			min_dist_km = minf(min_dist_km, clock.phobos_distance_km)
			max_dist_km = maxf(max_dist_km, clock.phobos_distance_km)
			if alt_deg <= 1.0:
				set_dir = pd
				set_min = total_m
				found_complete_transit = true
				break

	var transit_hours := (set_min - rise_min) / 60.0
	print("  Phobos transit: duration=%.2fh | rise.x=%.2f (West) -> peak alt=%.1f° (z=%.2f South) -> set.x=%.2f (East) | dist=%.0f..%.0f km" % [
		transit_hours, rise_dir.x, peak_alt_deg, peak_dir.z, set_dir.x, min_dist_km, max_dist_km
	])

	_assert(found_complete_transit, "Captured complete Phobos rise-to-set transit within 2 sols", failures)
	_assert(rise_dir.x < -0.35, "Phobos rises in the WEST (-X, got x=%.2f)" % rise_dir.x, failures)
	_assert(set_dir.x > 0.35, "Phobos sets in the EAST (+X, got x=%.2f)" % set_dir.x, failures)
	_assert(peak_dir.z < -0.5, "Phobos arcs across the Southern sky (-Z, got z=%.2f)" % peak_dir.z, failures)
	_assert(peak_alt_deg > 26.0 and peak_alt_deg < 40.0, "Topocentric parallax keeps Phobos peak alt ~32-34° at 39.8° N (got %.1f°)" % peak_alt_deg, failures)
	_assert(transit_hours > 2.5 and transit_hours < 5.5, "Phobos above-horizon transit duration ~3.5-4.5h (got %.2fh)" % transit_hours, failures)
	_assert(max_dist_km > min_dist_km + 900.0, "Topocentric distance changes significantly horizon vs transit (%.0f vs %.0f km)" % [max_dist_km, min_dist_km], failures)

	# Verify real Mars shadow umbra eclipse near Vernal Equinox (around Sol 26, Ls ≈ 0°)
	var max_eclipse := 0.0
	var min_eclipse := 1.0
	for step in range(0, 360):
		var total_m := float(step) * 5.0
		var s := 25 + int(floor(total_m / clock.sol_length_minutes))
		var m := fposmod(total_m, clock.sol_length_minutes)
		clock.set_time(s, m)
		max_eclipse = maxf(max_eclipse, clock.phobos_eclipse)
		min_eclipse = minf(min_eclipse, clock.phobos_eclipse)

	print("  Phobos Mars-shadow eclipse range near equinox: min=%.3f, max=%.3f" % [min_eclipse, max_eclipse])
	_assert(max_eclipse > 0.90 and min_eclipse < 0.01, "Phobos enters full Mars umbra eclipse (>0.90) and exits cleanly (0.00)", failures)

	clock.free()


func _test_deimos_east_to_west_slow_transit(failures: Array[String]) -> void:
	print("[Test 4] Deimos topocentric slow East-to-West transit (~2.5 sols above horizon)...")
	var clock = MarsClockScript.new()

	var was_below := false
	var in_transit := false
	var rise_dir := Vector3.ZERO
	var set_dir := Vector3.ZERO
	var peak_alt_deg := -90.0
	var rise_min := 0.0
	var set_min := 0.0
	var found_transit := false
	var sample_ang_deg := 0.0

	for step in range(0, 600): # 600 * 25 min = ~10.1 sols
		var total_m := float(step) * 25.0
		var s := int(floor(total_m / clock.sol_length_minutes)) + 1
		var m := fposmod(total_m, clock.sol_length_minutes)
		clock.set_time(s, m)
		var dd: Vector3 = clock.deimos_direction
		var alt_deg := rad_to_deg(asin(clampf(dd.y, -1.0, 1.0)))

		if alt_deg <= 0.0:
			if in_transit:
				set_dir = dd
				set_min = total_m
				found_transit = true
				break
			was_below = true
		elif was_below and not in_transit:
			in_transit = true
			rise_dir = dd
			rise_min = total_m
			peak_alt_deg = alt_deg
		elif in_transit:
			if alt_deg > peak_alt_deg:
				peak_alt_deg = alt_deg
				sample_ang_deg = rad_to_deg(clock.deimos_true_ang_rad) * 2.0

	var transit_sols: float = (set_min - rise_min) / float(clock.sol_length_minutes)
	print("  Deimos transit: duration=%.2f sols | rise.x=%.2f (East) -> peak alt=%.1f° -> set.x=%.2f (West) | true diam=%.3f°" % [
		transit_sols, rise_dir.x, peak_alt_deg, set_dir.x, sample_ang_deg
	])

	_assert(found_transit, "Captured complete Deimos rise-to-set transit", failures)
	_assert(rise_dir.x > 0.45, "Deimos rises in the EAST (+X, got x=%.2f)" % rise_dir.x, failures)
	_assert(set_dir.x < -0.45, "Deimos sets in the WEST (-X, got x=%.2f)" % set_dir.x, failures)
	_assert(transit_sols > 1.8 and transit_sols < 3.0, "Deimos stays above horizon ~2.4 sols (got %.2f sols)" % transit_sols, failures)
	_assert(sample_ang_deg > 0.025 and sample_ang_deg < 0.055, "Deimos true angular diameter ~0.034° (got %.3f°)" % sample_ang_deg, failures)

	clock.free()


func _test_earth_keplerian_elongation_and_synodic_cycle(failures: Array[String]) -> void:
	print("[Test 5] Earth Keplerian 3D ephemeris across a full Earth-Mars synodic cycle (~760 sols)...")
	var clock = MarsClockScript.new()

	var max_elong := 0.0
	var min_elong := 180.0
	var min_dist := 99.0
	var max_dist := 0.0
	var min_phase := 1.0
	var max_phase := 0.0
	var max_bright := 0.0
	var min_bright_conj := 10.0
	var max_dir_sep_err := 0.0

	for s in range(1, 780, 5):
		clock.set_time(s, 738.5)
		var elong: float = clock.earth_elongation_deg
		var dir_sep := rad_to_deg(acos(clampf(clock.earth_direction.dot(clock.sun_direction), -1.0, 1.0)))
		max_dir_sep_err = maxf(max_dir_sep_err, absf(dir_sep - elong))
		max_elong = maxf(max_elong, elong)
		min_elong = minf(min_elong, elong)
		min_dist = minf(min_dist, clock.earth_distance_au)
		max_dist = maxf(max_dist, clock.earth_distance_au)
		min_phase = minf(min_phase, clock.earth_phase)
		max_phase = maxf(max_phase, clock.earth_phase)
		max_bright = maxf(max_bright, clock.earth_brightness)
		if elong < 6.0:
			min_bright_conj = minf(min_bright_conj, clock.earth_brightness)

	clock.set_time(1, MarsClockScript.DEFAULT_START_MINUTES)
	print("  Sol 1 (2037-12-17) Earth: elong=%.1f°, dist=%.2f AU, phase=%.2f, mag=%.2f, bright=%.2f" % [
		clock.earth_elongation_deg, clock.earth_distance_au, clock.earth_phase, clock.earth_magnitude, clock.earth_brightness
	])
	print("  Synodic sweep: elong=%.1f..%.1f°, dist=%.2f..%.2f AU, phase=%.2f..%.2f, max_bright=%.2f, sun-earth dir match err=%.2f°" % [
		min_elong, max_elong, min_dist, max_dist, min_phase, max_phase, max_bright, max_dir_sep_err
	])

	_assert(max_elong > 38.0 and max_elong < 48.0, "Earth maximum elongation from Mars in realistic 38-48° band (got %.1f°)" % max_elong, failures)
	_assert(min_dist > 0.35 and min_dist < 0.72 and max_dist > 2.35 and max_dist < 2.72, "Earth-Mars distance spans realistic 0.37-2.68 AU (got %.2f..%.2f AU)" % [min_dist, max_dist], failures)
	_assert(min_phase < 0.05 and max_phase > 0.95, "Earth cycles smoothly through full synodic phases (%.2f..%.2f)" % [min_phase, max_phase], failures)
	_assert(max_bright > 0.75, "Earth shines brightly at greatest elongation (bright=%.2f)" % max_bright, failures)
	_assert(min_bright_conj < 0.15, "Earth dims cleanly in solar glare at conjunction (bright=%.2f)" % min_bright_conj, failures)
	_assert(max_dir_sep_err < 0.75, "earth_dir and sun_dir angular separation matches Keplerian elongation (max err=%.2f°)" % max_dir_sep_err, failures)

	clock.free()


func _test_sky_to_galactic_orthonormal_and_shader_binding(failures: Array[String]) -> void:
	print("[Test 6] sky_to_galactic orthonormality (det=+1), fixed Mars NCP in Cygnus, diurnal+seasonal drift & shader uniforms...")
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = MarsSkyShader

	var clock = MarsClockScript.new()
	root.add_child(clock)
	clock.setup(null, null, null, sky_mat, null, 1, MarsClockScript.DEFAULT_START_MINUTES)

	var lat_rad := deg_to_rad(clock.site_latitude_deg)
	var mars_ncp_world := Vector3(0.0, sin(lat_rad), cos(lat_rad)).normalized()

	var max_det_err := 0.0
	var max_ortho_err := 0.0
	var max_ncp_drift := 0.0
	var ncp_gal_ref: Vector3 = (clock.get_sky_to_galactic_basis() * mars_ncp_world).normalized()
	var ncp_l_deg := fposmod(rad_to_deg(atan2(ncp_gal_ref.z, ncp_gal_ref.x)), 360.0)
	var ncp_b_deg := rad_to_deg(asin(clampf(ncp_gal_ref.y, -1.0, 1.0)))
	print("  Mars North Celestial Pole in Galactic coords: l=%.2f°, b=%.2f° (IAU Cygnus exact: l=93.19°, b=+3.27°)" % [ncp_l_deg, ncp_b_deg])

	for s in [1, 85, 190, 340, 520, 668]:
		for m in [0.0, 360.0, 738.5, 1110.0]:
			clock.set_time(s, m)
			var b: Basis = clock.get_sky_to_galactic_basis()
			max_det_err = maxf(max_det_err, absf(b.determinant() - 1.0))
			max_ortho_err = maxf(max_ortho_err, _basis_max_ortho_error(b))
			var ncp_gal := (b * mars_ncp_world).normalized()
			max_ncp_drift = maxf(max_ncp_drift, ncp_gal.distance_to(ncp_gal_ref))

	_assert(max_det_err < 1e-4, "sky_to_galactic determinant == +1.0 across all sols/hours (max err=%.6f)" % max_det_err, failures)
	_assert(max_ortho_err < 1e-4, "sky_to_galactic is strictly orthonormal (max |B*B^T - I|=%.6f)" % max_ortho_err, failures)
	_assert(max_ncp_drift < 1e-4, "Mars North Celestial Pole stays fixed on the sky across all rotations (drift=%.6f)" % max_ncp_drift, failures)
	_assert(absf(ncp_l_deg - 93.19) < 0.25 and absf(ncp_b_deg - 3.27) < 0.25, "Mars NCP maps to exact IAU Cygnus galactic position (l=%.2f°, b=%.2f°)" % [ncp_l_deg, ncp_b_deg], failures)

	# Verify diurnal rotation (6h shift) AND seasonal sky drift (same local time, 1 sol later & 180 sols later)
	clock.set_time(1, 0.0)
	var z_sol1: Vector3 = (clock.get_sky_to_galactic_basis() * Vector3.UP).normalized()
	clock.set_time(1, 369.25) # +1/4 sol
	var z_qsol: Vector3 = (clock.get_sky_to_galactic_basis() * Vector3.UP).normalized()
	var diurnal_deg := rad_to_deg(acos(clampf(z_sol1.dot(z_qsol), -1.0, 1.0)))

	clock.set_time(2, 0.0) # +1 sol same local midnight
	var z_sol2: Vector3 = (clock.get_sky_to_galactic_basis() * Vector3.UP).normalized()
	var per_sol_drift_deg := rad_to_deg(acos(clampf(z_sol1.dot(z_sol2), -1.0, 1.0)))

	clock.set_time(335, 0.0) # half a Martian year later at midnight -> opposite constellations overhead!
	var z_halfyr: Vector3 = (clock.get_sky_to_galactic_basis() * Vector3.UP).normalized()
	var halfyr_shift_deg := rad_to_deg(acos(clampf(z_sol1.dot(z_halfyr), -1.0, 1.0)))

	print("  Zenith sky rotation: 1/4-sol=%.1f° | 1-sol seasonal drift=%.3f° | half-year midnight shift=%.1f°" % [
		diurnal_deg, per_sol_drift_deg, halfyr_shift_deg
	])
	_assert(diurnal_deg > 50.0 and diurnal_deg < 85.0, "Diurnal rotation sweeps zenith across sky over 1/4 sol (%.1f°)" % diurnal_deg, failures)
	_assert(per_sol_drift_deg > 0.25 and per_sol_drift_deg < 0.70, "Night sky drifts ~0.4-0.6° per sol seasonally (%.3f°)" % per_sol_drift_deg, failures)
	_assert(halfyr_shift_deg > 85.0, "Opposite constellations appear overhead half a Martian year later (%.1f°)" % halfyr_shift_deg, failures)

	# Verify all required shader parameters bound cleanly on ShaderMaterial
	var bound_basis: Variant = sky_mat.get_shader_parameter("sky_to_galactic")
	_assert(bound_basis is Basis and absf((bound_basis as Basis).determinant() - 1.0) < 1e-4, "sky_to_galactic Basis bound cleanly to mars_sky.gdshader", failures)
	_assert(bool(sky_mat.get_shader_parameter("has_starfield_cube")) and sky_mat.get_shader_parameter("starfield_cube") is Cubemap, "6-face Galactic Cubemap bound cleanly to mars_sky.gdshader", failures)
	_assert(sky_mat.get_shader_parameter("earth_dir") is Vector3, "earth_dir bound to mars_sky.gdshader", failures)
	_assert(sky_mat.get_shader_parameter("phobos_dir") is Vector3, "phobos_dir bound to mars_sky.gdshader", failures)
	_assert(sky_mat.get_shader_parameter("deimos_dir") is Vector3, "deimos_dir bound to mars_sky.gdshader", failures)
	_assert(float(sky_mat.get_shader_parameter("phobos_ang_rad")) > 0.001, "phobos_ang_rad positive on mars_sky.gdshader", failures)
	_assert(float(sky_mat.get_shader_parameter("deimos_ang_rad")) > 0.0001, "deimos_ang_rad positive on mars_sky.gdshader", failures)

	root.remove_child(clock)
	clock.free()
