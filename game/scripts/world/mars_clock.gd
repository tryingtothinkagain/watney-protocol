class_name MarsClock
extends Node
## Martian world clock & atmospheric day/night cycle controller.
## Advances at 3.3 in-game minutes per real second (66% speed) across a 24h 37m Martian sol (1477 minutes).
## Hours/minutes run 00:00..24:36, then roll over cleanly to Sol + 1 at 00:00.

signal time_changed(sol: int, minutes_in_sol: float)
signal sol_changed(new_sol: int)
signal daytime_changed(is_daytime: bool)

const DEFAULT_SOL_LENGTH_MINUTES: float = 1477.0 # 24h 37m = 88620 game seconds
const DEFAULT_TIME_SCALE_MIN_PER_SEC: float = 3.3 # 66% of 5.0 -> 3.3 in-game min/s (~7.46 real min/sol)
const DEFAULT_START_MINUTES: float = 540.0 # Sol 1, 09:00 crisp Martian morning
const SKY_PANORAMA_PATH: String = "res://assets/sky/eso_milky_way_4k.jpg" # ESO / S. Brunier (CC BY 4.0)

@export var sol_length_minutes: float = DEFAULT_SOL_LENGTH_MINUTES
@export var time_scale_min_per_sec: float = DEFAULT_TIME_SCALE_MIN_PER_SEC
@export var paused: bool = false

var sol: int = 1
var minutes_in_sol: float = DEFAULT_START_MINUTES
var sun_elevation_deg: float = 0.0
var sun_azimuth_deg: float = 0.0
var is_daytime: bool = true

var _sun: DirectionalLight3D = null
var _sky_fill_se: DirectionalLight3D = null
var _sky_fill_wsw: DirectionalLight3D = null
var _sky_mat: ShaderMaterial = null
var _env: Environment = null
var _clock_label: Label = null
var _phase_label: Label = null
var _last_displayed_min: int = -1
var _last_is_daytime: bool = true


func setup(
	sun: DirectionalLight3D,
	sky_fill_se: DirectionalLight3D,
	sky_fill_wsw: DirectionalLight3D,
	sky_mat: ShaderMaterial,
	env: Environment,
	start_sol: int = 1,
	start_minutes: float = DEFAULT_START_MINUTES
) -> void:
	_sun = sun
	_sky_fill_se = sky_fill_se
	_sky_fill_wsw = sky_fill_wsw
	_sky_mat = sky_mat
	_env = env
	sol = maxi(1, start_sol)
	minutes_in_sol = fposmod(start_minutes, sol_length_minutes)
	_load_starfield_texture()
	_build_hud()
	_apply_lighting()
	_last_is_daytime = is_daytime
	_update_hud(true)


func _load_starfield_texture() -> void:
	if _sky_mat == null:
		return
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
	_apply_lighting()
	_update_hud(true)
	if sol != old_sol:
		sol_changed.emit(sol)
	if is_daytime != old_day:
		_last_is_daytime = is_daytime
		daytime_changed.emit(is_daytime)
	time_changed.emit(sol, minutes_in_sol)


func get_day_fraction() -> float:
	return clampf(minutes_in_sol / maxf(1.0, sol_length_minutes), 0.0, 1.0)


func get_hours_minutes() -> Vector2i:
	var whole_min := int(floor(minutes_in_sol)) % int(sol_length_minutes)
	return Vector2i(whole_min / 60, whole_min % 60)


func get_formatted_time() -> String:
	var hm := get_hours_minutes()
	return "Sol %d  %02d:%02d" % [sol, hm.x, hm.y]


func _process(delta: float) -> void:
	if paused or delta <= 0.0:
		return
	var prev_sol := sol
	minutes_in_sol += delta * time_scale_min_per_sec
	while minutes_in_sol >= sol_length_minutes:
		minutes_in_sol -= sol_length_minutes
		sol += 1
	_apply_lighting()
	_update_hud(false)
	if sol != prev_sol:
		sol_changed.emit(sol)
	if is_daytime != _last_is_daytime:
		_last_is_daytime = is_daytime
		daytime_changed.emit(is_daytime)
	time_changed.emit(sol, minutes_in_sol)


func _apply_lighting() -> void:
	# Solar arc over 24h 37m sol: midnight = 00:00, sunrise ≈ 06:09, noon ≈ 12:18, sunset ≈ 18:28
	var frac := get_day_fraction()
	var hour_angle := (frac - 0.5) * TAU # -PI at midnight, 0 at solar noon, +PI at next midnight

	# Realistic mid-latitude (~28 deg N) Martian solar arc sweeping East (+X) -> South (-Z) -> West (-X)
	var lat := deg_to_rad(28.0)
	var elev_sin := cos(lat) * cos(hour_angle)
	var elev_rad := asin(clampf(elev_sin, -1.0, 1.0))
	sun_elevation_deg = rad_to_deg(elev_rad)

	# Sun vector pointing FROM world origin TOWARD the sun in the sky:
	# Rising in East (+X) at morning (hour_angle = -PI/2), arcing South (-Z) at noon, setting West (-X)
	var sun_dir := Vector3(
		-sin(hour_angle),
		cos(lat) * cos(hour_angle),
		-sin(lat) * cos(hour_angle)
	).normalized()
	sun_azimuth_deg = fposmod(rad_to_deg(atan2(sun_dir.x, -sun_dir.z)), 360.0)
	is_daytime = sun_elevation_deg > 0.0

	# Smooth atmospheric factors
	var day_t := smoothstep(-2.0, 18.0, sun_elevation_deg) # 0 at night, 1 in full daylight
	var direct_t := smoothstep(0.15, 14.0, sun_elevation_deg) # 0 at/below horizon so sun never shoots upward
	var twilight_t := smoothstep(-10.0, 0.0, sun_elevation_deg) * (1.0 - smoothstep(4.0, 22.0, sun_elevation_deg))
	var star_t := 1.0 - smoothstep(-9.0, 3.0, sun_elevation_deg)
	var horizon_vis := smoothstep(-1.5, 2.5, sun_elevation_deg)

	# 1. Primary Mars Sun (disabled cleanly whenever sun <= 0.15 deg above horizon so zero floor bleed!)
	if _sun != null:
		if sun_elevation_deg > 0.15:
			_sun.visible = true
			# DirectionalLight3D shines along its local -Z axis -> look from sun_dir toward origin
			_sun.look_at_from_position(sun_dir * 40.0, Vector3.ZERO, Vector3.UP)
			var sun_col_low := Color(1.0, 0.68, 0.44)
			var sun_col_mid := Color(1.0, 0.94, 0.86)
			_sun.light_color = sun_col_low.lerp(sun_col_mid, smoothstep(2.0, 28.0, sun_elevation_deg))
			_sun.light_energy = 1.42 * direct_t
		else:
			_sun.visible = false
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
		_sky_fill_se.visible = energy_se > 0.005

	if _sky_fill_wsw != null:
		var fill2_col := Color(0.62, 0.50, 0.56).lerp(Color(0.96, 0.76, 0.60), day_t)
		_sky_fill_wsw.light_color = fill2_col
		var energy_wsw := 0.10 * twilight_t + 0.68 * day_t
		_sky_fill_wsw.light_energy = energy_wsw
		_sky_fill_wsw.visible = energy_wsw > 0.01

	# 3. Martian procedural sky shader (butterscotch midday -> dusty amber/blue-glow sunset -> starry night)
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

		_sky_mat.set_shader_parameter("hour_angle", hour_angle)
		_sky_mat.set_shader_parameter("site_latitude_rad", lat)
		_sky_mat.set_shader_parameter("mars_obliquity_rad", deg_to_rad(25.19))
		_sky_mat.set_shader_parameter("sky_top_color", sky_top)
		_sky_mat.set_shader_parameter("sky_horizon_color", sky_hor)
		_sky_mat.set_shader_parameter("ground_bottom_color", gbot_night.lerp(gbot_day, day_t))
		_sky_mat.set_shader_parameter("ground_horizon_color", g_hor)
		_sky_mat.set_shader_parameter("sun_direction", sun_dir)
		_sky_mat.set_shader_parameter("sun_disc_color", Color(0.84, 0.90, 1.0).lerp(Color(1.0, 0.94, 0.84), day_t))
		_sky_mat.set_shader_parameter("sun_visibility", horizon_vis)
		_sky_mat.set_shader_parameter("sunset_factor", twilight_t)
		_sky_mat.set_shader_parameter("star_visibility", star_t)

	# Keep global unshadowed ambient strictly 0.0 at all hours so sealed dark habs never leak
	if _env != null:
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
	panel.offset_left = -196
	panel.offset_top = 14
	panel.offset_right = -14
	panel.offset_bottom = 68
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

	_phase_label = Label.new()
	_phase_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_phase_label.add_theme_font_size_override("font_size", 11)
	_phase_label.add_theme_color_override("font_color", Color(0.84, 0.64, 0.48))
	_phase_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(_phase_label)


func _update_hud(force: bool) -> void:
	var whole_min := int(floor(minutes_in_sol))
	if not force and whole_min == _last_displayed_min:
		return
	_last_displayed_min = whole_min
	if _clock_label != null:
		_clock_label.text = get_formatted_time()
	if _phase_label != null:
		var phase_txt := "NIGHT"
		if sun_elevation_deg >= 12.0:
			phase_txt = "MARS DAY  ·  %d°" % int(round(sun_elevation_deg))
		elif sun_elevation_deg > -6.0:
			phase_txt = ("DAWN" if minutes_in_sol < sol_length_minutes * 0.5 else "DUSK") + "  ·  %d°" % int(round(sun_elevation_deg))
		else:
			phase_txt = "MARS NIGHT"
		_phase_label.text = phase_txt
