class_name MarsClock
extends Node
## Martian world clock, Keplerian astronomical ephemeris, and atmospheric day/night cycle controller.
## Advances at 3.3 in-game minutes per real second (66% speed) across a 24h 37m Martian sol (1477 minutes).
## Anchored to NASA MRO HiRISE Arcadia Planitia site DTEEC_035690_2240_035189_2240_A01
## (43.82184° N, 206.18077° E, MOLA -3,927.365 m) with Sol 1 arriving 2037-12-17 00:00:00 UTC (JD 2465409.5).

signal time_changed(sol: int, minutes_in_sol: float)
signal sol_changed(new_sol: int)
signal daytime_changed(is_daytime: bool)

const DEFAULT_SOL_LENGTH_MINUTES: float = 1477.0 # 24h 37m = 88620 game seconds (kept for hydro lockstep)
const DEFAULT_TIME_SCALE_MIN_PER_SEC: float = 3.3 # 66% of 5.0 -> 3.3 in-game min/s (~7.46 real min/sol)
const DEFAULT_START_MINUTES: float = 540.0 # Sol 1, 09:00 crisp Martian morning
const SKY_PANORAMA_PATH: String = "res://assets/sky/eso_milky_way_4k.jpg" # ESO / S. Brunier (CC BY 4.0)
const SKY_CUBEMAP_FACE_PATHS: Array[String] = [
	"res://assets/sky/cubemap/px.jpg", # +X (Galactic Center l=0, b=0)
	"res://assets/sky/cubemap/nx.jpg", # -X (Galactic Anticenter l=180, b=0)
	"res://assets/sky/cubemap/py.jpg", # +Y (North Galactic Pole b=+90)
	"res://assets/sky/cubemap/ny.jpg", # -Y (South Galactic Pole b=-90)
	"res://assets/sky/cubemap/pz.jpg", # +Z (Vela/Carina/LMC l=-90, b=0; RIGHT of GC)
	"res://assets/sky/cubemap/nz.jpg", # -Z (Cygnus/Deneb l=+90, b=0; LEFT of GC)
]

# Astronomical & Ephemeris Constants (IAU 2015 / Allison & McEwen 2000 / NASA Mars24 / JPL)
const ARRIVAL_JD_UTC_DEFAULT: float = 2465409.5 # 2037-12-17 00:00:00 UTC
const J2000_JD: float = 2451545.0 # 2000-01-01 12:00:00 TT
const TT_MINUS_UTC_DAYS: float = 69.184 / 86400.0
const MARS_SOL_EARTH_DAYS: float = 1.0274912517 # 88775.244147 s mean Martian solar day
const MARS_TROPICAL_YEAR_SOLS: float = 668.5991
const MARS_OBLIQUITY_DEG: float = 25.1919
const MARS_OBLIQUITY_RAD: float = deg_to_rad(MARS_OBLIQUITY_DEG)
const MARS_ECCENTRICITY: float = 0.09340
const EARTH_OBLIQUITY_J2000_RAD: float = deg_to_rad(23.4392911)

# IAU 2015 Mars North Celestial Pole & Orbital Pole (J2000 ICRS)
const MARS_POLE_RA_DEG: float = 317.68143
const MARS_POLE_DEC_DEG: float = 52.88650
const MARS_ORBIT_INC_DEG: float = 1.849726
const MARS_ORBIT_NODE_DEG: float = 49.558093

# IAU / Hipparcos J2000 Galactic Frame
const GAL_POLE_RA_DEG: float = 192.85948
const GAL_POLE_DEC_DEG: float = 27.12825
const GAL_LON_NCP_DEG: float = 122.93192

# Mars & Moons Physical / Orbital Parameters (NASA JPL / Jacobson 2010)
const MARS_RADIUS_KM: float = 3396.2
const SUN_ANGULAR_RADIUS_AT_MARS_RAD: float = 0.00305 # ~0.175 deg solar limb radius at 1.524 AU

const PHOBOS_SMA_KM: float = 9376.0
const PHOBOS_ECC: float = 0.0151
const PHOBOS_INC_RAD: float = deg_to_rad(1.08)
const PHOBOS_PERIOD_HOURS: float = 7.65384
const PHOBOS_MEAN_MOTION_DEG_PER_DAY: float = 360.0 / (PHOBOS_PERIOD_HOURS / 24.0) # 1128.845 deg/Earth-day
const PHOBOS_RADIUS_KM: float = 11.27
const PHOBOS_VIS_SCALE: float = 1.45 # ~0.26 deg diameter at 43.82° N transit (true physical ~0.18 deg)

const DEIMOS_SMA_KM: float = 23463.0
const DEIMOS_ECC: float = 0.00033
const DEIMOS_INC_RAD: float = deg_to_rad(1.79)
const DEIMOS_PERIOD_HOURS: float = 30.2986
const DEIMOS_MEAN_MOTION_DEG_PER_DAY: float = 360.0 / (DEIMOS_PERIOD_HOURS / 24.0) # 285.1617 deg/Earth-day
const DEIMOS_RADIUS_KM: float = 6.2
const DEIMOS_VIS_SCALE: float = 1.25 # ~0.042 deg diameter crisp sunlit star-like disk

@export var sol_length_minutes: float = DEFAULT_SOL_LENGTH_MINUTES
@export var time_scale_min_per_sec: float = DEFAULT_TIME_SCALE_MIN_PER_SEC
@export var paused: bool = false
@export var site_latitude_deg: float = 43.82184 # Arcadia Planitia HiRISE DTEEC_035690_2240_035189_2240_A01 (43.82184° N, 206.18077° E)
@export var site_longitude_deg: float = 206.18077 # East longitude (equivalent to 153.81923° W)
@export var arrival_jd_utc: float = ARRIVAL_JD_UTC_DEFAULT

var sol: int = 1
var minutes_in_sol: float = DEFAULT_START_MINUTES
var sun_elevation_deg: float = 0.0
var sun_azimuth_deg: float = 0.0
var is_daytime: bool = true

# Live Astronomical Ephemeris State
var solar_longitude_deg: float = 0.0
var solar_declination_rad: float = 0.0
var solar_declination_deg: float = 0.0
var equation_of_time_deg: float = 0.0 # EOT = alpha_FMS - sun_RA (deg); Mars real analemma ±12.7° (±51 min)
var local_sidereal_time_rad: float = 0.0
var sun_direction: Vector3 = Vector3(0.5, 0.5, -0.5).normalized()
var sky_to_galactic: Basis = Basis.IDENTITY

var earth_direction: Vector3 = Vector3(0.0, -1.0, 0.0)
var earth_phase: float = 0.5
var earth_distance_au: float = 1.5
var earth_elongation_deg: float = 0.0
var earth_magnitude: float = 0.0
var earth_brightness: float = 0.0

var phobos_direction: Vector3 = Vector3(0.0, -1.0, 0.0)
var phobos_distance_km: float = PHOBOS_SMA_KM
var phobos_ang_rad: float = 0.0022
var phobos_true_ang_rad: float = 0.0016
var phobos_eclipse: float = 0.0

var deimos_direction: Vector3 = Vector3(0.0, -1.0, 0.0)
var deimos_distance_km: float = DEIMOS_SMA_KM
var deimos_ang_rad: float = 0.00038
var deimos_true_ang_rad: float = 0.00030
var deimos_eclipse: float = 0.0

# Precomputed fixed celestial reference frame transformations
var _marseq_to_icrs: Basis = Basis.IDENTITY
var _icrs_to_gal_rh: Basis = Basis.IDENTITY
var _marseq_to_gal_shader: Basis = Basis.IDENTITY
var _frames_ready: bool = false

var _sun: DirectionalLight3D = null
var _sky_fill_se: DirectionalLight3D = null
var _sky_fill_wsw: DirectionalLight3D = null
var _sky_mat: ShaderMaterial = null
var _env: Environment = null
var _starfield_cubemap: Cubemap = null
var _clock_label: Label = null
var _date_label: Label = null
var _phase_label: Label = null
var _last_displayed_min: int = -1
var _last_displayed_sol: int = -1
var _last_is_daytime: bool = true
var _apply_accum: float = 0.0
var _last_sun_dir: Vector3 = Vector3.ZERO
var _last_shader_lat_deg: float = -999.0
var _earth_cache_dt: float = -1e18
var _earth_meq_cached: Vector3 = Vector3(0.0, -1.0, 0.0)
var _ce0: float = 0.0
var _se0: float = 0.0
var _tan_sun_rad: float = 0.0


func _init() -> void:
	_init_celestial_frames()
	_update_astronomy()


func _init_celestial_frames() -> void:
	if _frames_ready:
		return
	# 1. Mars Equatorial (X = Mars Northern Vernal Equinox Ls=0, Z = Mars NCP) -> ICRS J2000 (det = +1)
	var ap := deg_to_rad(MARS_POLE_RA_DEG)
	var dp := deg_to_rad(MARS_POLE_DEC_DEG)
	var z_mars := Vector3(cos(dp) * cos(ap), cos(dp) * sin(ap), sin(dp)).normalized()

	var inc_m := deg_to_rad(MARS_ORBIT_INC_DEG)
	var node_m := deg_to_rad(MARS_ORBIT_NODE_DEG)
	var n_orb_ecl := Vector3(sin(inc_m) * sin(node_m), -sin(inc_m) * cos(node_m), cos(inc_m))
	_ce0 = cos(EARTH_OBLIQUITY_J2000_RAD)
	_se0 = sin(EARTH_OBLIQUITY_J2000_RAD)
	_tan_sun_rad = tan(SUN_ANGULAR_RADIUS_AT_MARS_RAD)
	var n_orb_icrs := Vector3(
		n_orb_ecl.x,
		n_orb_ecl.y * _ce0 - n_orb_ecl.z * _se0,
		n_orb_ecl.y * _se0 + n_orb_ecl.z * _ce0
	).normalized()

	var x_mars := z_mars.cross(n_orb_icrs).normalized()
	var y_mars := z_mars.cross(x_mars).normalized()
	# Columns are [x_mars, y_mars, z_mars] so _marseq_to_icrs * v_meq = v_icrs
	_marseq_to_icrs = Basis(x_mars, y_mars, z_mars)

	# 2. ICRS J2000 -> Right-Handed Galactic (X = Galactic Center l=0 b=0, Y = l=90 b=0, Z = GNP b=+90) (det = +1)
	var ag := deg_to_rad(GAL_POLE_RA_DEG)
	var dg := deg_to_rad(GAL_POLE_DEC_DEG)
	var z_gal := Vector3(cos(dg) * cos(ag), cos(dg) * sin(ag), sin(dg)).normalized()
	var z_icrs := Vector3(0.0, 0.0, 1.0)
	var u_ncp := (z_icrs - z_gal * z_icrs.dot(z_gal)).normalized()
	var v_ncp := z_gal.cross(u_ncp).normalized()
	var l_ncp := deg_to_rad(GAL_LON_NCP_DEG)
	var x_gal := (cos(l_ncp) * u_ncp - sin(l_ncp) * v_ncp).normalized()
	var y_gal := z_gal.cross(x_gal).normalized()
	# Rows are [x_gal, y_gal, z_gal] so _icrs_to_gal_rh * v_icrs = v_gal
	_icrs_to_gal_rh = Basis(x_gal, y_gal, z_gal).transposed()

	# 3. Right-Handed Galactic (X_gal, Y_gal, Z_gal) -> Right-Handed Cubemap gdir:
	#    gdir.x = +X_gal (l=0 Galactic Center), gdir.y = +Z_gal (b=+90 NGP), gdir.z = -Y_gal (l=-90 Vela/LMC)
	#    Strictly proper SO(3) rotation (det = +1.0): looking at GC (+X) with NGP up (+Y),
	#    screen-LEFT is -Z (Cygnus l=+90) and screen-RIGHT is +Z (Vela/LMC l=-90) — 100% unmirrored!
	var gal_perm := Basis(
		Vector3(1.0, 0.0, 0.0),
		Vector3(0.0, 0.0, -1.0),
		Vector3(0.0, 1.0, 0.0)
	)
	_marseq_to_gal_shader = gal_perm * _icrs_to_gal_rh * _marseq_to_icrs
	_frames_ready = true


func setup(
	sun: DirectionalLight3D,
	sky_fill_se: DirectionalLight3D,
	sky_fill_wsw: DirectionalLight3D,
	sky_mat: ShaderMaterial,
	env: Environment,
	start_sol: int = 1,
	start_minutes: float = DEFAULT_START_MINUTES
) -> void:
	_init_celestial_frames()
	_sun = sun
	_sky_fill_se = sky_fill_se
	_sky_fill_wsw = sky_fill_wsw
	_sky_mat = sky_mat
	_env = env
	if _env != null and _env.sky != null:
		# Incremental radiance updates + 128px cubemap avoid full-sky cubemap convolution stalls
		# while keeping the 1440p direct sky shader visually identical.
		_env.sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
		_env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	sol = maxi(1, start_sol)
	minutes_in_sol = fposmod(start_minutes, sol_length_minutes)
	_apply_accum = 0.0
	_last_sun_dir = Vector3.ZERO
	_last_shader_lat_deg = -999.0
	_load_starfield_texture()
	_build_hud()
	_apply_lighting(true)
	_last_is_daytime = is_daytime
	_update_hud(true)


func _load_cubemap_face_image(res_path: String) -> Image:
	var img: Image = null
	# Direct file load works cleanly in both editor and headless CLI without needing .import caches
	var abs_path := ProjectSettings.globalize_path(res_path)
	if FileAccess.file_exists(abs_path):
		var raw := Image.new()
		if raw.load(abs_path) == OK:
			img = raw
	# Fallback to ResourceLoader for exported .pck builds
	if img == null and ResourceLoader.exists(res_path):
		var loaded := ResourceLoader.load(res_path)
		if loaded is Texture2D:
			img = (loaded as Texture2D).get_image()
	if img == null or img.is_empty():
		return null
	if img.is_compressed():
		img.decompress()
	if img.get_format() != Image.FORMAT_RGB8:
		img.convert(Image.FORMAT_RGB8)
	if not img.has_mipmaps():
		img.generate_mipmaps()
	return img


func _load_starfield_texture() -> void:
	if _sky_mat == null:
		return

	# 1. Preferred: Great-Circle EWA 6-face Galactic Cubemap (zero polar distortion, zero seam)
	var faces: Array[Image] = []
	var face_w := -1
	var face_h := -1
	var faces_ok := true
	for path in SKY_CUBEMAP_FACE_PATHS:
		var img := _load_cubemap_face_image(path)
		if img == null:
			faces_ok = false
			break
		if face_w < 0:
			face_w = img.get_width()
			face_h = img.get_height()
		elif img.get_width() != face_w or img.get_height() != face_h:
			faces_ok = false
			break
		faces.append(img)

	if faces_ok and faces.size() == 6:
		var cm := Cubemap.new()
		if cm.create_from_images(faces) == OK:
			_starfield_cubemap = cm
			_sky_mat.set_shader_parameter("starfield_cube", cm)
			_sky_mat.set_shader_parameter("has_starfield_cube", true)
			_sky_mat.set_shader_parameter("has_starfield_tex", false)
			return

	_sky_mat.set_shader_parameter("has_starfield_cube", false)

	# 2. Fallback: 4K equirectangular ESO panorama
	var tex: Texture2D = null
	if ResourceLoader.exists(SKY_PANORAMA_PATH):
		var loaded := ResourceLoader.load(SKY_PANORAMA_PATH)
		if loaded is Texture2D:
			tex = loaded as Texture2D
	if tex == null:
		var abs_path := ProjectSettings.globalize_path(SKY_PANORAMA_PATH)
		if FileAccess.file_exists(abs_path):
			var img := Image.new()
			if img.load(abs_path) == OK:
				img.generate_mipmaps()
				tex = ImageTexture.create_from_image(img)
	if tex != null:
		_sky_mat.set_shader_parameter("starfield_tex", tex)
		_sky_mat.set_shader_parameter("has_starfield_tex", true)
	else:
		_sky_mat.set_shader_parameter("has_starfield_tex", false)


func set_time(new_sol: int, new_minutes_in_sol: float) -> void:
	var old_sol := sol
	var old_day := is_daytime
	sol = maxi(1, new_sol)
	minutes_in_sol = fposmod(new_minutes_in_sol, sol_length_minutes)
	_apply_accum = 0.0
	_apply_lighting(true)
	_update_hud(true)
	if sol != old_sol:
		sol_changed.emit(sol)
	if is_daytime != old_day:
		_last_is_daytime = is_daytime
		daytime_changed.emit(is_daytime)
	time_changed.emit(sol, minutes_in_sol)


func serialize_state() -> Dictionary:
	return {
		"sol": sol,
		"minutes_in_sol": minutes_in_sol,
		"time_scale_min_per_sec": time_scale_min_per_sec,
		"paused": paused,
	}


func deserialize_state(data: Dictionary) -> bool:
	if not (data is Dictionary) or data.is_empty():
		return false
	var target_sol := maxi(1, int(data.get("sol", sol)))
	var target_min := float(data.get("minutes_in_sol", minutes_in_sol))
	if data.has("time_scale_min_per_sec"):
		time_scale_min_per_sec = maxf(0.0, float(data["time_scale_min_per_sec"]))
	if data.has("paused"):
		paused = bool(data["paused"])
	set_time(target_sol, target_min)
	return true


func get_day_fraction() -> float:
	return clampf(minutes_in_sol / maxf(1.0, sol_length_minutes), 0.0, 1.0)


func get_hour_angle_rad() -> float:
	# -PI at local midnight (00:00), 0 at local solar noon (~12:18.5), +PI at next midnight
	return (get_day_fraction() - 0.5) * TAU


func get_hours_minutes() -> Vector2i:
	var whole_min := int(floor(minutes_in_sol)) % int(sol_length_minutes)
	return Vector2i(whole_min / 60, whole_min % 60)


func get_formatted_time() -> String:
	# Preserved exact format for backward compatibility with hydro_sim.gd & test_hydro_sim.gd
	var hm := get_hours_minutes()
	return "Sol %d  %02d:%02d" % [sol, hm.x, hm.y]


func format_clock_text() -> String:
	var hm := get_hours_minutes()
	return "Sol %d  %02d:%02d  ·  %s  ·  %s (Ls %.1f°)" % [
		sol, hm.x, hm.y, format_earth_date(), get_season_name(), solar_longitude_deg
	]


func get_elapsed_sols() -> float:
	return float(sol - 1) + minutes_in_sol / maxf(1.0, sol_length_minutes)


func get_julian_date_utc() -> float:
	return arrival_jd_utc + get_elapsed_sols() * MARS_SOL_EARTH_DAYS


func get_earth_date_dict() -> Dictionary:
	var jd := get_julian_date_utc()
	var z := int(floor(jd + 0.5))
	var f := (jd + 0.5) - float(z)
	var a := z
	if z >= 2299161:
		var alpha := int(floor((float(z) - 1867216.25) / 36524.25))
		a = z + 1 + alpha - int(floor(float(alpha) / 4.0))
	var b := a + 1524
	var c := int(floor((float(b) - 122.1) / 365.25))
	var d := int(floor(365.25 * float(c)))
	var e := int(floor(float(b - d) / 30.6001))
	var day := b - d - int(floor(30.6001 * float(e)))
	var month := (e - 1) if e < 14 else (e - 13)
	var year := (c - 4716) if month > 2 else (c - 4715)
	var total_sec := clampi(int(floor(f * 86400.0)), 0, 86399)
	var hour := total_sec / 3600
	var minute := (total_sec % 3600) / 60
	var second := total_sec % 60
	return {
		"year": year,
		"month": month,
		"day": day,
		"hour": hour,
		"minute": minute,
		"second": second,
	}


func format_earth_date() -> String:
	var dt := get_earth_date_dict()
	return "%04d-%02d-%02d UTC" % [int(dt["year"]), int(dt["month"]), int(dt["day"])]


func get_solar_longitude_deg() -> float:
	return solar_longitude_deg


func get_solar_declination_rad() -> float:
	return solar_declination_rad


func get_solar_declination_deg() -> float:
	return solar_declination_deg


func get_season_name() -> String:
	var ls := fposmod(solar_longitude_deg, 360.0)
	if ls < 90.0:
		return "Northern Spring"
	elif ls < 180.0:
		return "Northern Summer"
	elif ls < 270.0:
		return "Northern Autumn"
	return "Northern Winter"


func get_short_season_name() -> String:
	var ls := fposmod(solar_longitude_deg, 360.0)
	if ls < 90.0:
		return "N. Spring"
	elif ls < 180.0:
		return "N. Summer"
	elif ls < 270.0:
		return "N. Autumn"
	return "N. Winter"


func get_daylight_hours() -> float:
	var lat_rad := deg_to_rad(site_latitude_deg)
	var cos_h0 := clampf(-tan(lat_rad) * tan(solar_declination_rad), -1.0, 1.0)
	var h0 := acos(cos_h0)
	var sol_hours := sol_length_minutes / 60.0
	return (h0 / PI) * sol_hours


func get_solar_noon_hour() -> float:
	# Apparent solar noon in Local Mean Solar Time (accounts for Mars's real ±51 min Equation of Time)
	var sol_hours := sol_length_minutes / 60.0
	return sol_hours * (0.5 - equation_of_time_deg / 360.0)


func get_sunrise_hour() -> float:
	return get_solar_noon_hour() - get_daylight_hours() * 0.5


func get_sunset_hour() -> float:
	return get_solar_noon_hour() + get_daylight_hours() * 0.5


func get_sun_direction() -> Vector3:
	return sun_direction


func get_local_sidereal_time_rad() -> float:
	return local_sidereal_time_rad


func get_sky_to_galactic_basis() -> Basis:
	return sky_to_galactic


func get_earth_state() -> Dictionary:
	return {
		"dir": earth_direction,
		"phase": earth_phase,
		"distance_au": earth_distance_au,
		"elongation_deg": earth_elongation_deg,
		"magnitude": earth_magnitude,
		"brightness": earth_brightness,
	}


func get_phobos_state() -> Dictionary:
	return {
		"dir": phobos_direction,
		"distance_km": phobos_distance_km,
		"ang_rad": phobos_ang_rad,
		"true_ang_rad": phobos_true_ang_rad,
		"eclipse": phobos_eclipse,
	}


func get_deimos_state() -> Dictionary:
	return {
		"dir": deimos_direction,
		"distance_km": deimos_distance_km,
		"ang_rad": deimos_ang_rad,
		"true_ang_rad": deimos_true_ang_rad,
		"eclipse": deimos_eclipse,
	}


func _process(delta: float) -> void:
	if paused or delta <= 0.0:
		return
	var prev_sol := sol
	minutes_in_sol += delta * time_scale_min_per_sec
	while minutes_in_sol >= sol_length_minutes:
		minutes_in_sol -= sol_length_minutes
		sol += 1
	_apply_accum += delta
	# At Normal/Real-Time speeds (<=5 min/s), sun moves <0.03 deg in 33 ms:
	# 30 Hz sky/lighting updates are visually identical to 144 Hz while cutting per-frame uniform churn &
	# directional shadow-matrix jitter by ~5x. Fast/SkyWatch/Ultra (>5 min/s) update every frame for smooth sweeps.
	var min_interval := 0.033 if time_scale_min_per_sec <= 5.0 else 0.0
	if sol == prev_sol and _apply_accum < min_interval:
		return
	_apply_accum = 0.0
	_apply_lighting(false)
	_update_hud(false)
	if sol != prev_sol:
		sol_changed.emit(sol)
	if is_daytime != _last_is_daytime:
		_last_is_daytime = is_daytime
		daytime_changed.emit(is_daytime)
	time_changed.emit(sol, minutes_in_sol)


func _solve_kepler(mean_anom_rad: float, ecc: float) -> float:
	var m := wrapf(mean_anom_rad, -PI, PI)
	var e_anom := m + ecc * sin(m) * (1.0 + ecc * cos(m))
	for _i in range(6):
		var f_val := e_anom - ecc * sin(e_anom) - m
		var fp := 1.0 - ecc * cos(e_anom)
		e_anom -= f_val / fp
	return e_anom


func _planet_heliocentric_icrs_au(
	a_au: float,
	ecc: float,
	inc_deg: float,
	mean_lon_deg: float,
	lon_peri_deg: float,
	node_deg: float
) -> Vector3:
	var omega := deg_to_rad(lon_peri_deg - node_deg)
	var node := deg_to_rad(node_deg)
	var inc := deg_to_rad(inc_deg)
	var m_rad := deg_to_rad(mean_lon_deg - lon_peri_deg)
	var e_anom := _solve_kepler(m_rad, ecc)
	var x_orb := a_au * (cos(e_anom) - ecc)
	var y_orb := a_au * sqrt(maxf(0.0, 1.0 - ecc * ecc)) * sin(e_anom)

	var co := cos(omega)
	var so := sin(omega)
	var cn := cos(node)
	var sn := sin(node)
	var ci := cos(inc)
	var si := sin(inc)

	var x_ecl := (co * cn - so * sn * ci) * x_orb + (-so * cn - co * sn * ci) * y_orb
	var y_ecl := (co * sn + so * cn * ci) * x_orb + (-so * sn + co * cn * ci) * y_orb
	var z_ecl := (so * si) * x_orb + (co * si) * y_orb

	return Vector3(
		x_ecl,
		y_ecl * _ce0 - z_ecl * _se0,
		y_ecl * _se0 + z_ecl * _ce0
	)


func _compute_mars_eclipse(moon_pos_meq_km: Vector3, sun_dir_meq: Vector3) -> float:
	# Exact cylindrical/conical Mars umbra + penumbra shadow check
	var along := -moon_pos_meq_km.dot(sun_dir_meq)
	if along <= 0.0:
		return 0.0
	var perp := (moon_pos_meq_km + sun_dir_meq * along).length()
	var cone_spread := along * _tan_sun_rad
	var r_umbra := maxf(0.0, MARS_RADIUS_KM - cone_spread)
	var r_penumbra := MARS_RADIUS_KM + cone_spread
	return 1.0 - smoothstep(r_umbra, r_penumbra, perp)


func _update_astronomy() -> void:
	_init_celestial_frames()
	var jd_utc := get_julian_date_utc()
	var dt_j2000 := (jd_utc - J2000_JD) + TT_MINUS_UTC_DAYS

	# 1. Allison & McEwen (2000) / NASA Mars24 Solar Longitude Ls
	var m_deg := fposmod(19.3870 + 0.52402075 * dt_j2000, 360.0)
	var alpha_fms_deg := fposmod(270.3863 + 0.52403840 * dt_j2000, 360.0)
	var pbs_deg := (
		0.0071 * cos(deg_to_rad(0.985626 * dt_j2000 / 2.2353 + 49.409))
		+ 0.0057 * cos(deg_to_rad(0.985626 * dt_j2000 / 2.7543 + 168.173))
		+ 0.0039 * cos(deg_to_rad(0.985626 * dt_j2000 / 1.1177 + 191.837))
		+ 0.0037 * cos(deg_to_rad(0.985626 * dt_j2000 / 15.7866 + 21.736))
		+ 0.0021 * cos(deg_to_rad(0.985626 * dt_j2000 / 2.1354 + 15.704))
		+ 0.0020 * cos(deg_to_rad(0.985626 * dt_j2000 / 2.4694 + 95.528))
		+ 0.0018 * cos(deg_to_rad(0.985626 * dt_j2000 / 32.8493 + 49.095))
	)
	var m_rad := deg_to_rad(m_deg)
	var e_anom := _solve_kepler(m_rad, MARS_ECCENTRICITY)
	var true_anom := 2.0 * atan2(
		sqrt(1.0 + MARS_ECCENTRICITY) * sin(e_anom * 0.5),
		sqrt(1.0 - MARS_ECCENTRICITY) * cos(e_anom * 0.5)
	)
	var eq_center_deg := rad_to_deg(wrapf(true_anom - m_rad, -PI, PI)) + pbs_deg
	solar_longitude_deg = fposmod(alpha_fms_deg + eq_center_deg, 360.0)

	# 2. Solar Declination & Mars Equatorial Sun Coordinates
	var ls_rad := deg_to_rad(solar_longitude_deg)
	solar_declination_rad = asin(clampf(sin(MARS_OBLIQUITY_RAD) * sin(ls_rad), -1.0, 1.0))
	solar_declination_deg = rad_to_deg(solar_declination_rad)
	var sun_ra_mars := fposmod(atan2(cos(MARS_OBLIQUITY_RAD) * sin(ls_rad), cos(ls_rad)), TAU)
	var sun_meq := Vector3(
		cos(solar_declination_rad) * cos(sun_ra_mars),
		cos(solar_declination_rad) * sin(sun_ra_mars),
		sin(solar_declination_rad)
	).normalized()

	# 3. Local Mean Solar Hour Angle & Exact Constant-Rate Mars Local Sidereal Time (LST)
	#    Using Fictitious Mean Sun (alpha_FMS) guarantees Mars's sidereal rotation rate is strictly
	#    constant at 360° × (88775.244 / 88642.663) = 360.53844° per sol (1 + 1/668.5991 rev/sol)
	#    while producing Mars's real ±51-minute Equation of Time (analemma).
	var hour_angle := get_hour_angle_rad()
	equation_of_time_deg = wrapf(alpha_fms_deg - rad_to_deg(sun_ra_mars), -180.0, 180.0)
	local_sidereal_time_rad = fposmod(deg_to_rad(alpha_fms_deg) + hour_angle, TAU)

	# 4. Strictly Right-Handed Local Mars Horizontal -> Mars Equatorial (SO(3), det = +1.0):
	#    North = +Z (H2 airlock side; Mars NCP at (0, sin lat, +cos lat) in Cygnus),
	#    South = -Z (Sun/Phobos/Deimos transit arc), Up = +Y,
	#    East = North × Up = -X (screen LEFT facing South, screen RIGHT facing North),
	#    West = +X (screen RIGHT facing South, screen LEFT facing North).
	#    Guarantees: CCW star rotation looking North at NCP, Left-to-Right transit facing South,
	#    and 100% unmirrored constellations across the entire skybox!
	var lat_rad := deg_to_rad(site_latitude_deg)
	var cl := cos(lat_rad)
	var sl := sin(lat_rad)
	var u_east := Vector3(-1.0, 0.0, 0.0)
	var u_merid := Vector3(0.0, cl, -sl) # South meridian on Mars celestial equator
	var u_pole := Vector3(0.0, sl, cl) # Mars North Celestial Pole due North (+Z), alt = lat

	var c_lst := cos(local_sidereal_time_rad)
	var s_lst := sin(local_sidereal_time_rad)
	var row0 := -s_lst * u_east + c_lst * u_merid
	var row1 := c_lst * u_east + s_lst * u_merid
	var row2 := u_pole
	var horiz_to_marseq := Basis(row0, row1, row2).transposed() # Proper SO(3) rotation, det = +1.0
	var marseq_to_horiz := horiz_to_marseq.transposed()

	# 5. Orthonormal Sky-to-Galactic Rotation Matrix (SO(3), det = +1.0)
	sky_to_galactic = (_marseq_to_gal_shader * horiz_to_marseq).orthonormalized()

	# 6. Local Sun Direction, Elevation & Standard Compass Azimuth (0=N +Z, 90=E -X, 180=S -Z, 270=W +X)
	sun_direction = (marseq_to_horiz * sun_meq).normalized()
	sun_elevation_deg = rad_to_deg(asin(clampf(sun_direction.y, -1.0, 1.0)))
	sun_azimuth_deg = fposmod(rad_to_deg(atan2(-sun_direction.x, sun_direction.z)), 360.0)
	is_daytime = sun_elevation_deg > 0.0

	# 7. Earth Ephemeris (Standish JPL J2000 Keplerian elements -> ICRS -> Mars Local Horizontal)
	#    Heliocentric Earth/Mars orbits move <0.003 deg over 7 minutes, so cache the Mars-Equatorial vector
	#    & photometry for 0.005 Earth-days while rotating into local horizontal every update.
	if absf(dt_j2000 - _earth_cache_dt) > 0.005:
		_earth_cache_dt = dt_j2000
		var t_cent := dt_j2000 / 36525.0
		var r_earth_icrs := _planet_heliocentric_icrs_au(
			1.00000261 + 0.00000562 * t_cent,
			0.01671123 - 0.00004392 * t_cent,
			-0.00001531 - 0.01294668 * t_cent,
			100.46457166 + 35999.37244981 * t_cent,
			102.93768193 + 0.32327364 * t_cent,
			0.0
		)
		var r_mars_icrs := _planet_heliocentric_icrs_au(
			1.52371034 + 0.00001847 * t_cent,
			0.09339410 + 0.00007882 * t_cent,
			1.84969142 - 0.00813131 * t_cent,
			-4.55343205 + 19140.30268499 * t_cent,
			-23.94362959 + 0.44441088 * t_cent,
			49.55953891 - 0.29257343 * t_cent
		)
		var r_m2e_icrs := r_earth_icrs - r_mars_icrs
		earth_distance_au = maxf(0.01, r_m2e_icrs.length())
		var u_earth_icrs := r_m2e_icrs / earth_distance_au
		_earth_meq_cached = (_marseq_to_icrs.transposed() * u_earth_icrs).normalized()

		var v_es := -r_earth_icrs.normalized()
		var v_em := (-r_m2e_icrs).normalized()
		var cos_phase := clampf(v_es.dot(v_em), -1.0, 1.0)
		var phase_angle := acos(cos_phase)
		earth_phase = 0.5 * (1.0 + cos_phase)

		var u_mars_to_sun_icrs := -r_mars_icrs.normalized()
		var elong_rad := acos(clampf(u_earth_icrs.dot(u_mars_to_sun_icrs), -1.0, 1.0))
		earth_elongation_deg = rad_to_deg(elong_rad)

		var phi_lambert := maxf((sin(phase_angle) + (PI - phase_angle) * cos(phase_angle)) / PI, 1e-4)
		var r_earth_au := maxf(0.5, r_earth_icrs.length())
		var flux_ratio := phi_lambert / (r_earth_au * r_earth_au * earth_distance_au * earth_distance_au)
		earth_magnitude = -3.99 - 2.5 * (log(flux_ratio) / log(10.0))
		# Convert visual magnitude (~+1.5 dim to -2.6 brilliant pale-blue star) + solar conjunction glare fade
		var mag_t := clampf((1.5 - earth_magnitude) / 4.2, 0.0, 1.25)
		var solar_glare_fade := smoothstep(deg_to_rad(5.0), deg_to_rad(13.5), elong_rad)
		earth_brightness = mag_t * solar_glare_fade
	earth_direction = (marseq_to_horiz * _earth_meq_cached).normalized()

	# 8. Observer Topocentric Surface Position on Mars in Mars Equatorial (km)
	var p_obs_meq := Vector3(cl * c_lst, cl * s_lst, sl) * MARS_RADIUS_KM

	# 9. Phobos Topocentric Ephemeris (prograde 7.65384h -> rises WEST, sets EAST!)
	var node_p := fposmod(deg_to_rad(164.9 - 0.435 * dt_j2000), TAU)
	var lon_p := fposmod(deg_to_rad(92.47 + PHOBOS_MEAN_MOTION_DEG_PER_DAY * dt_j2000), TAU)
	var u_p := lon_p - node_p
	var r_p_km := PHOBOS_SMA_KM * (1.0 - PHOBOS_ECC * cos(u_p))
	var p_phobos_meq := Vector3(
		r_p_km * (cos(node_p) * cos(u_p) - sin(node_p) * sin(u_p) * cos(PHOBOS_INC_RAD)),
		r_p_km * (sin(node_p) * cos(u_p) + cos(node_p) * sin(u_p) * cos(PHOBOS_INC_RAD)),
		r_p_km * (sin(u_p) * sin(PHOBOS_INC_RAD))
	)
	var v_topo_p := p_phobos_meq - p_obs_meq
	phobos_distance_km = maxf(100.0, v_topo_p.length())
	phobos_direction = (marseq_to_horiz * (v_topo_p / phobos_distance_km)).normalized()
	phobos_true_ang_rad = atan(PHOBOS_RADIUS_KM / phobos_distance_km)
	phobos_ang_rad = phobos_true_ang_rad * PHOBOS_VIS_SCALE
	phobos_eclipse = _compute_mars_eclipse(p_phobos_meq, sun_meq)

	# 10. Deimos Topocentric Ephemeris (prograde 30.2986h -> rises slowly EAST, sets WEST!)
	var node_d := fposmod(deg_to_rad(24.5 - 0.018 * dt_j2000), TAU)
	var lon_d := fposmod(deg_to_rad(281.6 + DEIMOS_MEAN_MOTION_DEG_PER_DAY * dt_j2000), TAU)
	var u_d := lon_d - node_d
	var r_d_km := DEIMOS_SMA_KM * (1.0 - DEIMOS_ECC * cos(u_d))
	var p_deimos_meq := Vector3(
		r_d_km * (cos(node_d) * cos(u_d) - sin(node_d) * sin(u_d) * cos(DEIMOS_INC_RAD)),
		r_d_km * (sin(node_d) * cos(u_d) + cos(node_d) * sin(u_d) * cos(DEIMOS_INC_RAD)),
		r_d_km * (sin(u_d) * sin(DEIMOS_INC_RAD))
	)
	var v_topo_d := p_deimos_meq - p_obs_meq
	deimos_distance_km = maxf(100.0, v_topo_d.length())
	deimos_direction = (marseq_to_horiz * (v_topo_d / deimos_distance_km)).normalized()
	deimos_true_ang_rad = atan(DEIMOS_RADIUS_KM / deimos_distance_km)
	deimos_ang_rad = deimos_true_ang_rad * DEIMOS_VIS_SCALE
	deimos_eclipse = _compute_mars_eclipse(p_deimos_meq, sun_meq)


func _apply_lighting(force: bool = false) -> void:
	_update_astronomy()

	var hour_angle := get_hour_angle_rad()
	var lat := deg_to_rad(site_latitude_deg)
	var sun_dir := sun_direction

	# Smooth atmospheric factors
	var day_t := smoothstep(-2.0, 18.0, sun_elevation_deg) # 0 at night, 1 in full daylight
	var direct_t := smoothstep(0.15, 14.0, sun_elevation_deg) # 0 at/below horizon so sun never shoots upward
	var twilight_t := smoothstep(-10.0, 0.0, sun_elevation_deg) * (1.0 - smoothstep(4.0, 22.0, sun_elevation_deg))
	var star_t := 1.0 - smoothstep(-9.0, 3.0, sun_elevation_deg)
	var horizon_vis := smoothstep(-1.5, 2.5, sun_elevation_deg)

	# 1. Primary Mars Sun (disabled cleanly whenever sun <= 0.15 deg above horizon so zero floor bleed!)
	if _sun != null:
		if sun_elevation_deg > 0.15:
			if not _sun.visible:
				_sun.visible = true
			if force or _last_sun_dir == Vector3.ZERO or sun_dir.dot(_last_sun_dir) < 0.9999995:
				_last_sun_dir = sun_dir
				var up_hint := Vector3.UP if absf(sun_dir.y) < 0.995 else Vector3.FORWARD
				_sun.look_at_from_position(sun_dir * 40.0, Vector3.ZERO, up_hint)
			var sun_col_low := Color(1.0, 0.68, 0.44)
			var sun_col_mid := Color(1.0, 0.94, 0.86)
			_sun.light_color = sun_col_low.lerp(sun_col_mid, smoothstep(2.0, 28.0, sun_elevation_deg))
			_sun.light_energy = 1.42 * direct_t
		else:
			if _sun.visible:
				_sun.visible = false
			if _sun.light_energy != 0.0:
				_sun.light_energy = 0.0

	# 2. Shadow-casting Martian sky-dome bounce fills (smoothly fade to ultra-subtle night starlight;
	#    all cast shadows so sealed unlit hab interiors remain 100% pitch black at all hours!)
	if _sky_fill_se != null:
		var fill_day_col := Color(0.98, 0.78, 0.62)
		var fill_twi_col := Color(0.66, 0.56, 0.64)
		var fill_night_col := Color(0.46, 0.54, 0.76)
		var col_se := fill_night_col.lerp(fill_twi_col, smoothstep(-10.0, 0.0, sun_elevation_deg))
		col_se = col_se.lerp(fill_day_col, day_t)
		_sky_fill_se.light_color = col_se
		var energy_se := 0.11 + 0.22 * twilight_t + 0.80 * day_t
		_sky_fill_se.light_energy = energy_se
		var vis_se := energy_se > 0.005
		if _sky_fill_se.visible != vis_se:
			_sky_fill_se.visible = vis_se

	if _sky_fill_wsw != null:
		var fill2_col := Color(0.62, 0.50, 0.56).lerp(Color(0.96, 0.76, 0.60), day_t)
		_sky_fill_wsw.light_color = fill2_col
		var energy_wsw := 0.10 * twilight_t + 0.68 * day_t
		_sky_fill_wsw.light_energy = energy_wsw
		var vis_wsw := energy_wsw > 0.01
		if _sky_fill_wsw.visible != vis_wsw:
			_sky_fill_wsw.visible = vis_wsw

	# 3. Martian procedural sky shader (butterscotch midday -> dusty amber/blue-glow sunset -> starry night + Earth/Phobos/Deimos)
	if _sky_mat != null:
		var top_night := Color(0.010, 0.013, 0.026)
		var top_twi := Color(0.15, 0.15, 0.24)
		var top_day := Color(0.56, 0.36, 0.25)
		var sky_top := top_night.lerp(top_twi, smoothstep(-10.0, -0.5, sun_elevation_deg))
		sky_top = sky_top.lerp(top_day, day_t)

		var hor_night := Color(0.022, 0.024, 0.038)
		var hor_twi := Color(0.64, 0.35, 0.24)
		var hor_day := Color(0.84, 0.57, 0.38)
		var sky_hor := hor_night.lerp(hor_twi, smoothstep(-9.0, 0.5, sun_elevation_deg))
		sky_hor = sky_hor.lerp(hor_day, day_t)

		var gbot_night := Color(0.012, 0.011, 0.016)
		var gbot_day := Color(0.45, 0.26, 0.16)
		var ghor_night := Color(0.020, 0.018, 0.024)
		var ghor_twi := Color(0.42, 0.23, 0.16)
		var ghor_day := Color(0.76, 0.50, 0.33)
		var g_hor := ghor_night.lerp(ghor_twi, smoothstep(-9.0, 0.5, sun_elevation_deg)).lerp(ghor_day, day_t)

		if force or site_latitude_deg != _last_shader_lat_deg:
			_last_shader_lat_deg = site_latitude_deg
			_sky_mat.set_shader_parameter("site_latitude_rad", lat)
			_sky_mat.set_shader_parameter("mars_obliquity_rad", MARS_OBLIQUITY_RAD)
		_sky_mat.set_shader_parameter("hour_angle", hour_angle)
		_sky_mat.set_shader_parameter("sky_to_galactic", sky_to_galactic)
		_sky_mat.set_shader_parameter("sky_top_color", sky_top)
		_sky_mat.set_shader_parameter("sky_horizon_color", sky_hor)
		_sky_mat.set_shader_parameter("ground_bottom_color", gbot_night.lerp(gbot_day, day_t))
		_sky_mat.set_shader_parameter("ground_horizon_color", g_hor)
		_sky_mat.set_shader_parameter("sun_direction", sun_dir)
		_sky_mat.set_shader_parameter("sun_disc_color", Color(0.84, 0.90, 1.0).lerp(Color(1.0, 0.94, 0.84), day_t))
		_sky_mat.set_shader_parameter("sun_visibility", horizon_vis)
		_sky_mat.set_shader_parameter("sunset_factor", twilight_t)
		_sky_mat.set_shader_parameter("star_visibility", star_t)

		# Celestial bodies (Earth, Phobos, Deimos)
		_sky_mat.set_shader_parameter("earth_dir", earth_direction)
		_sky_mat.set_shader_parameter("earth_phase", earth_phase)
		_sky_mat.set_shader_parameter("earth_brightness", earth_brightness)
		_sky_mat.set_shader_parameter("phobos_dir", phobos_direction)
		_sky_mat.set_shader_parameter("phobos_ang_rad", phobos_ang_rad)
		_sky_mat.set_shader_parameter("phobos_eclipse", phobos_eclipse)
		_sky_mat.set_shader_parameter("deimos_dir", deimos_direction)
		_sky_mat.set_shader_parameter("deimos_ang_rad", deimos_ang_rad)
		_sky_mat.set_shader_parameter("deimos_eclipse", deimos_eclipse)

	# Keep global unshadowed ambient strictly 0.0 at all hours so sealed dark habs never leak
	if _env != null and _env.ambient_light_energy != 0.0:
		_env.ambient_light_energy = 0.0


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "MarsClockHUD"
	layer.layer = 5
	add_child(layer)

	var panel := PanelContainer.new()
	panel.anchor_left = 1.0
	panel.anchor_top = 0.0
	panel.anchor_right = 1.0
	panel.anchor_bottom = 0.0
	panel.offset_left = -278
	panel.offset_top = 14
	panel.offset_right = -14
	panel.offset_bottom = 86
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.08, 0.09, 0.12, 0.78)
	sb.border_color = Color(0.72, 0.42, 0.25, 0.55)
	sb.border_width_left = 1
	sb.border_width_top = 1
	sb.border_width_right = 1
	sb.border_width_bottom = 1
	sb.corner_radius_top_left = 6
	sb.corner_radius_top_right = 6
	sb.corner_radius_bottom_left = 6
	sb.corner_radius_bottom_right = 6
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	panel.add_theme_stylebox_override("panel", sb)
	layer.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 1)
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(vbox)

	_clock_label = Label.new()
	_clock_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_clock_label.add_theme_font_size_override("font_size", 18)
	_clock_label.add_theme_color_override("font_color", Color(0.97, 0.93, 0.88))
	_clock_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_clock_label)

	_date_label = Label.new()
	_date_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_date_label.add_theme_font_size_override("font_size", 11)
	_date_label.add_theme_color_override("font_color", Color(0.76, 0.82, 0.90))
	_date_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_date_label)

	_phase_label = Label.new()
	_phase_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_phase_label.add_theme_font_size_override("font_size", 11)
	_phase_label.add_theme_color_override("font_color", Color(0.84, 0.64, 0.48))
	_phase_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_phase_label)


func _update_hud(force: bool) -> void:
	var whole_min := int(floor(minutes_in_sol))
	if not force and whole_min == _last_displayed_min and sol == _last_displayed_sol:
		return
	_last_displayed_min = whole_min
	_last_displayed_sol = sol
	if _clock_label != null:
		_clock_label.text = get_formatted_time()
	if _date_label != null:
		_date_label.text = "%s  ·  %s (Ls %.1f°)" % [
			format_earth_date(),
			get_short_season_name(),
			solar_longitude_deg,
		]
	if _phase_label != null:
		var phase_txt := "MARS NIGHT"
		if sun_elevation_deg >= 12.0:
			phase_txt = "MARS DAY  ·  %d°" % int(round(sun_elevation_deg))
		elif sun_elevation_deg > -6.0:
			phase_txt = ("DAWN" if minutes_in_sol < sol_length_minutes * 0.5 else "DUSK") + "  ·  %d°" % int(round(sun_elevation_deg))
		_phase_label.text = "%s  ·  Day %.1fh" % [phase_txt, get_daylight_hours()]
