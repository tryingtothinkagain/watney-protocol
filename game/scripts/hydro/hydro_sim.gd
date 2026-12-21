class_name HydroSim
extends RefCounted
## Authoritative granular hydroponics & plant physiology simulation.
## Physical units: L, kg, mol, mmol, mL, W, kWh, umol/m2/s (PPFD), dS/m (EC), pH, mg/L (DO), C, g.
## Reference chemistry: NASA BPC modified 1/2-strength Hoagland/Arnon (Wheeler 2020) via 3-jug stocks.

signal state_changed
signal first_mars_sprout(event: Dictionary)
signal first_sprout_on_mars_achieved(info: Dictionary)

const MartianEconomyScript := preload("res://scripts/core/martian_economy.gd")

const SAVE_SCHEMA := "watney.hydro_sim"
const SAVE_VERSION := 1
const GERM_BASE_EMERGE_H := 28.0 # Median dry-seed emergence (~28h); vigorous outlier emerges ~7-10h earlier!
const GERM_BASE_ROOTED_H := 70.0 # Median radicle rooting (~70h; all staggered siblings rooted by ~75h)

const ELEMENTS: Array[String] = ["N", "P", "K", "Ca", "Mg", "S", "Fe"]
const ION_ASSAY_SAMPLE_L: float = 0.015 # 15 mL physical water draw per benchtop Multi-Ion Photometer assay
const ELEMENT_MOLAR_MASS_G_PER_MOL := {
	"N": 14.007,
	"P": 30.974,
	"K": 39.098,
	"Ca": 40.078,
	"Mg": 24.305,
	"S": 32.065,
	"Fe": 55.845,
}
const ELEMENT_LABELS := {
	"N": "Nitrate / Total N (N)",
	"P": "Phosphate (P)",
	"K": "Potassium (K)",
	"Ca": "Calcium (Ca)",
	"Mg": "Magnesium (Mg)",
	"S": "Sulfate (S)",
	"Fe": "Iron (Fe)",
}
# Crop-specific target elemental bands (ppm = mg/L) aligned to HydroSim modified 1/2-Hoagland & crop EC bands
const ION_TARGET_RANGES_PPM := {
	"lettuce": {
		"N": [80.0, 150.0],
		"P": [12.0, 25.0],
		"K": [90.0, 165.0],
		"Ca": [75.0, 140.0],
		"Mg": [18.0, 36.0],
		"S": [24.0, 48.0],
		"Fe": [2.0, 5.0],
	},
	"tomato": {
		"N": [120.0, 230.0],
		"P": [18.0, 38.0],
		"K": [140.0, 260.0],
		"Ca": [120.0, 210.0],
		"Mg": [28.0, 55.0],
		"S": [36.0, 72.0],
		"Fe": [3.5, 7.5],
	},
	"potato": {
		"N": [110.0, 210.0],
		"P": [16.0, 35.0],
		"K": [125.0, 240.0],
		"Ca": [105.0, 195.0],
		"Mg": [25.0, 50.0],
		"S": [32.0, 65.0],
		"Fe": [3.0, 6.8],
	},
}

# 100x stock concentrations (mol of element per L of concentrate; divide by 1000 for mol/mL)
# 10 mL/L Part A + 10 mL/L Part B => 7.5 mM N (92% NO3- / 8% NH4+), 0.5 mM P, 3.0 mM K, 2.5 mM Ca, 1.0 mM Mg, 1.0 mM S, 60 uM Fe.
const STOCK_PART_A := {
	"N": 0.500,   # Ca(NO3)2 + ~12% NH4NO3 -> supplies 8% NH4+ of total A+B nitrogen
	"Ca": 0.250,
	"Fe": 0.006,  # Fe-EDTA chelate -> 60 uM at 10 mL/L (locks out above pH 6.3)
}
const STOCK_PART_A_NH4_MOLAR := 0.060 # 0.060 M NH4+ in 100x Part A (~0.60 mM NH4+ at 10 mL/L)
const STOCK_PART_B := {
	"N": 0.250,   # KNO3
	"P": 0.050,   # KH2PO4
	"K": 0.300,   # KNO3 + KH2PO4
	"Mg": 0.100,  # MgSO4
	"S": 0.100,   # MgSO4
}
# 0.4 M HNO3 nitric acid (pH-Down): 1 mol H+ and 1 mol NO3- per mol HNO3
const STOCK_PH_DOWN_MOLAR := 0.400
# 0.4 M KOH potassium hydroxide (pH-Up): 1 mol OH- and 1 mol K+ per mol KOH
const STOCK_PH_UP_MOLAR := 0.400

# Reclaimed utility water baseline chemistry (per L of makeup water)
const UTILITY_WATER_ALK_MEQ_L := 0.62     # ~0.62 meq/L bicarbonate alkalinity (pH ~6.78)
const UTILITY_WATER_DIC_MOL_L := 0.00085  # 0.85 mM total dissolved inorganic carbon
const UTILITY_WATER_BALLAST_MOL_L := 0.00055 # 0.55 mM NaCl-equivalent ballast salts (~0.062 dS/m)

# Limiting molar ionic conductivities at 25 C -> dS/m per mM (with Debye-Huckel activity ~0.90)
const ION_CONDUCTIVITY_DS_PER_MM := {
	"N": 0.0714,   # NO3- (NH4+ ~0.0735 is virtually identical)
	"P": 0.0360,   # H2PO4-
	"K": 0.0735,   # K+
	"Ca": 0.1190,  # Ca2+
	"Mg": 0.1060,  # Mg2+
	"S": 0.1600,   # SO4 2-
	"Fe": 0.0500,  # minor chelate contribution
}
const BALLAST_CONDUCTIVITY_DS_PER_MM := 0.1264 # Na+ (0.0501) + Cl- (0.0763)
const EC_ACTIVITY_FACTOR := 0.90

# Lettuce ('Waldmann's Green' butterhead) physiological constants (Wheeler 2020 / NASA BPC)
const SITE_FOOTPRINT_M2 := 0.05338     # Hexagonal packing cell: d_y=0.215m * s=0.2483m (~18.7 plants/m2)
const SLA_M2_PER_KG_LEAF := 48.0       # Specific leaf area
const BEER_K := 0.65                   # Canopy light extinction coefficient
const BASE_RUE_KG_PER_MOL_PAR := 0.00074 # Gross dry assimilate per mol intercepted PAR (hits ~150-190g at Day 28-30)
const GROWTH_RESP_EFFICIENCY := 0.78   # ~22% growth respiration (photosynthesis -> structural dry mass)
const TURGOR_WATER_PER_DRY := 18.5     # ~94.9% fresh moisture for crisp butterhead lettuce
const LETTUCE_T_BASE_C := 4.0          # Thermal time base temperature (Cornell CEA / Wheeler)

# Reference calibration standards physically staged on Prep Bench
const CAL_STD_PH_NEUTRAL := 7.00
const CAL_STD_PH_ACID := 4.01
const CAL_STD_EC_DS_M := 1.413

# Optimal 2D hexagonal (triangular) circle packing for 3 parallel NFT channels per rack shelf:
# Adjacent channels spaced by d_y = 0.215 m across shelf depth; along-channel hole pitch s = (2 / sqrt(3)) * d_y
# with the center channel staggered by s / 2 so every plant has equal 6-neighbor distance (~0.2483 m).
const HEX_CHANNELS_PER_TIER := 3
const HEX_LANE_SPACING_M := 0.215
const HEX_SITE_PITCH_M := 0.24826061575 # 2.0 / sqrt(3.0) * 0.215
const HEX_LANE_NAMES: Array[String] = ["Rear", "Center", "Front"]
const LINEAR_LED_SAMPLES := 13
const LINEAR_LED_BEAM_M := 1.6          # Horticultural downward Lambertian + linear reflector lobe exponent
const TARGET_TISSUE_MOL_PER_KG_DRY := {
	"N": 3.10,    # ~4.3% dry mass N
	"P": 0.22,    # ~0.68% P
	"K": 1.45,    # ~5.7% K
	"Ca": 0.38,   # ~1.5% Ca
	"Mg": 0.18,   # ~0.44% Mg
	"S": 0.12,    # ~0.38% S
	"Fe": 0.0045, # ~250 ppm Fe
}

# Crop library & agronomic reference manual (provenance: Wheeler NASA BPC / Cornell CEA / extension CEA ranges)
const CROP_SPECS := {
	"lettuce": {
		"key": "lettuce",
		"cultivar": "Waldmann's Green Lettuce",
		"scientific_name": "Lactuca sativa",
		"short_name": "Lettuce",
		"ideal_system": "NFT or DWC",
		"ec_min": 1.0,
		"ec_max": 1.5,
		"ph_min": 5.5,
		"ph_max": 6.2,
		"ppfd_min": 200.0,
		"ppfd_max": 350.0,
		"photoperiod_min_h": 14.0,
		"photoperiod_max_h": 16.0,
		"photoperiod_rec_h": 16.0,
		"vpd_min_kpa": 0.65,
		"vpd_max_kpa": 1.10,
		"temp_min_c": 18.0,
		"temp_max_c": 24.0,
		"cycle_days_min": 26,
		"cycle_days_max": 30,
		"expected_yield_g": "110–220 g fresh butterhead per site",
		"footprint_m2": 0.05338,
		"sla_m2_kg": 48.0,
		"rue_kg_mol": 0.00074,
		"turgor_water": 18.5,
		"init_dry_kg": 0.000048,
		"uses_plug": true,
		"propagation": "Sow sterile basalt rockwool plugs in a lit, aerated Mini-DWC Germination Tray (~72 h / 3 days to white root tips), then transplant into NFT channels or DWC.",
		"stage_timeline": [
			"Day 0–3: Germination & radicle rooting in Mini-DWC tray",
			"Day 5–14: Young leaf rosette expansion (steady vegetative N & Ca uptake)",
			"Day 15–25: Butterhead heading & inner heart expansion (peak Ca tipburn sensitivity)",
			"Day 26–30: Harvestable butterhead (110+ g); >38–42 days or >25 °C triggers bolting",
		],
		"nutrient_profile": "Balanced vegetative ½-strength Hoagland (EC 1.0–1.4 dS/m). Strong nitrate (NO₃⁻) and calcium (Ca²⁺) uptake during rosette-to-heading expansion. Part A supplies ~8% NH₄⁺ (briefly acidifying), after which dominant NO₃⁻ uptake releases OH⁻/HCO₃⁻ and causes steady upward pH drift. Keep pH ≤ 6.2 to prevent Fe-EDTA lockout in young inner leaves.",
		"recommended_hardware": "110 mm 3-lane hex-packed NFT Rack (20–30 L sump, ≥ 0.45 L/min per channel) or aerated DWC bucket. Linear twin-bar LED at 0.30–0.40 m height for uniform 200–350 µmol/m²/s PPFD.",
		"failure_modes": [
			"Ca Tipburn (brown/black inner heart leaf tips): caused by low VPD (< 0.55 kPa / high RH), stagnant canopy airflow (< 0.20 m/s), or excessive DLI (> 20.5 mol/m²/d) starving inner leaves of xylem-borne Ca.",
			"Fe-EDTA Lockout (pale yellow young inner leaves): develops above pH 6.3 as chelated iron hydrolyzes out of solution.",
			"NFT Pump-Off Desiccation: thin film dries within ~3.5 hours without circulation, causing rapid wilt and necrosis.",
			"Pythium Root Rot (tan/brown slimy roots & mid-day wilt in wet channels): colonizes warm (> 24.5 °C) or hypoxic (< 5.2 mg/L DO) shared sumps.",
			"Premature Bolting: sustained cabin temp > 25 °C or photoperiod > 18 h accelerates thermal time into bitter flower stalks.",
		],
		"notes": "Fast ~26–30 day butterhead crop. Thrives in 110 mm NFT channels or DWC. Watch low VPD / stagnant airflow (Ca tipburn) and high pH (> 6.3 Fe lockout).",
	},
	"tomato": {
		"key": "tomato",
		"cultivar": "Red Robin Dwarf Tomato",
		"scientific_name": "Solanum lycopersicum",
		"short_name": "Dwarf Tomato",
		"ideal_system": "Aerated 20L/40L DWC Vessel (clogs narrow NFT)",
		"ec_min": 1.5,
		"ec_max": 2.4,
		"ph_min": 5.6,
		"ph_max": 6.3,
		"ppfd_min": 300.0,
		"ppfd_max": 520.0,
		"photoperiod_min_h": 14.0,
		"photoperiod_max_h": 18.0,
		"photoperiod_rec_h": 16.0,
		"vpd_min_kpa": 0.70,
		"vpd_max_kpa": 1.20,
		"temp_min_c": 20.0,
		"temp_max_c": 26.0,
		"cycle_days_min": 48,
		"cycle_days_max": 56,
		"expected_yield_g": "120–260 g ripe cherry fruit per plant",
		"footprint_m2": 0.115,
		"sla_m2_kg": 28.0,
		"rue_kg_mol": 0.00095,
		"turgor_water": 10.5,
		"init_dry_kg": 0.00018,
		"uses_plug": true,
		"propagation": "Transplant a rooted tomato plug from a Mini-DWC Germination Tray, or direct-seed a sterile basalt rockwool net cup into an aerated 20L/40L DWC vessel.",
		"stage_timeline": [
			"Day 0–6: Seedling plug establishment in aerated DWC",
			"Day 6–18: Compact bushy vegetative canopy (EC 1.4–1.8 dS/m)",
			"Day 18–30: Yellow blossom flowering & fruit set (step EC up to 1.8–2.2 dS/m)",
			"Day 30–46: Green cherry tomato truss expansion (peak K & Ca xylem demand)",
			"Day 48–56: Ripe red Red Robin cherry tomatoes ready to harvest",
		],
		"nutrient_profile": "High-demand fruiting profile (EC 1.5–2.4 dS/m). Early vegetative phase prioritizes N and Ca for stem/leaf structure; flowering and fruiting trigger a major surge in K (fruit sugar/turgor) and Ca (cell wall integrity). Heavy NO₃⁻ uptake drives steady alkaline pH climb — monitor and titrate with 0.4M HNO₃ or commission a staggered 4-Head Peristaltic controller.",
		"recommended_hardware": "20L Single DWC Bucket or 40L Dual DWC Tub with Air-Stone pump ON continuously and overhead LED set to 300–520 µmol/m²/s PPFD. Do NOT plant in 110 mm NFT channels.",
		"failure_modes": [
			"NFT Gully Root Clogging: dense woody fruiting root balls choke narrow 110 mm NFT channels, starving downstream flow and oxygen.",
			"Blossom-End Rot (dark leathery sunken patches on fruit bottoms): immobile Ca²⁺ xylem starvation into expanding fruit triggered by low VPD (< 0.55 kPa), Ca depletion, or osmotic stress (EC > 2.45 dS/m).",
			"Air-Stone Hypoxia & Pythium: turning off DWC aeration drops dissolved O₂ sharply under heavy root respiration, triggering root browning and mid-day wilt.",
		],
		"notes": "Compact determinate cherry tomato (~48–56 days). Heavy K/Ca demand and large root ball — thrives in aerated 20L/40L DWC; clogs narrow NFT gullies. Watch low Ca/VPD (Blossom-End Rot).",
	},
	"potato": {
		"key": "potato",
		"cultivar": "Norland Potato",
		"scientific_name": "Solanum tuberosum",
		"short_name": "Potato",
		"ideal_system": "Air-Gap 20L/40L DWC Vessel",
		"ec_min": 1.4,
		"ec_max": 2.2,
		"ph_min": 5.4,
		"ph_max": 6.0,
		"ppfd_min": 320.0,
		"ppfd_max": 550.0,
		"photoperiod_min_h": 12.0,
		"photoperiod_max_h": 16.0,
		"photoperiod_rec_h": 14.0,
		"vpd_min_kpa": 0.65,
		"vpd_max_kpa": 1.15,
		"temp_min_c": 18.0,
		"temp_max_c": 23.0,
		"cycle_days_min": 52,
		"cycle_days_max": 65,
		"expected_yield_g": "180–400 g clean Norland tubers per plant",
		"footprint_m2": 0.140,
		"sla_m2_kg": 24.0,
		"rue_kg_mol": 0.00110,
		"turgor_water": 4.2,
		"init_dry_kg": 0.0022, # seed tuber piece (~12g fresh)
		"uses_plug": false,
		"propagation": "Plant a certified Norland seed-potato eye directly into the dry, dark upper basket of an Air-Gap DWC vessel (no rockwool plug required).",
		"stage_timeline": [
			"Day 0–5: Seed-potato eye sprouting in dark upper basket",
			"Day 5–16: Leafy haulm growth & lower root extension into aerated solution",
			"Day 16–28: Stolon hooking & early tuber initiation (hold 12–16 h photoperiod)",
			"Day 28–52: Active tuber bulking in humid air gap (peak K & P starch partitioning)",
			"Day 52–65: Mature reddish-tan Norland tubers ready to harvest",
		],
		"nutrient_profile": "Moderate-to-high EC (1.4–2.2 dS/m) with slightly acidic pH (5.4–6.0). Vegetative haulm builds canopy on N/Ca; stolon initiation (~Day 16) and tuber bulking (~Day 28+) heavily draw K and P for starch synthesis. NO₃⁻ uptake drives upward pH drift over multi-week runs; periodic flush or balanced dosing prevents NaCl ballast buildup.",
		"recommended_hardware": "Air-Gap 20L DWC Bucket (keep waterline at 8–13.5 L, strictly below the 14 L upper basket rim) or 40L Dual DWC Tub (keep below the 28 L basket rim) with Air-Stone ON continuously and 12–16 h LED photoperiod.",
		"failure_modes": [
			"Submerged Tuber Lenticel Hypoxia & Soft Rot: filling above the 14 L rim (20L bucket) or 28 L rim (40L tub) drowns developing tubers, producing swollen white bumps on tuber skin followed by mushy dark brown anaerobic decay.",
			"Long-Day Tuber Suppression: photoperiods above 17 h shift assimilate into leafy haulm at the expense of tuber bulking.",
			"NFT Gully Mismatch: narrow 110 mm NFT channels lack a dark air-gap tuber chamber and quickly clog with dense root/stolon mats.",
		],
		"notes": "Early-maturing Norland tuber crop (~52–65 days). Keep DWC waterline below the upper basket rim (below 14 L in 20L bucket, below 28 L in 40L tub) so lower roots drink while tubers develop in humid air. 12–16 h photoperiod maximizes tuber bulking.",
	},
}


func get_crop_reference(crop_key: String) -> Dictionary:
	## Return a deep-copied agronomic reference sheet for the Lab PC Reference Manual.
	var ck := _normalize_crop_key(crop_key)
	return (CROP_SPECS[ck] as Dictionary).duplicate(true)


func get_all_crop_references() -> Array[Dictionary]:
	## Return all crop reference sheets in canonical curriculum order (Lettuce, Tomato, Potato).
	var out: Array[Dictionary] = []
	for ck in ["lettuce", "tomato", "potato"]:
		out.append((CROP_SPECS[ck] as Dictionary).duplicate(true))
	return out

# Clock & time control
const MARS_SOL_HOURS := 1477.0 / 60.0 # Exact 24h 37m Martian sol (24.616667 h)
const MARS_POWER_USD_PER_KWH: float = 145.46 # Solved Mars nuclear/solar outpost electricity cost ($/kWh)
const MARS_WATER_USD_PER_L: float = 212.11   # Solved Mars ISRU glacier ice-mining water cost ($/L)
const MIX_SAFE_THRESHOLD_ML: float = 2.0     # Safe residual concentrate threshold for zero gypsum precipitation
const ARRIVAL_JD_UTC := 2465409.5 # Sol 1 = 2037-12-17 00:00:00 UTC (matches MarsClock)
const MARS_SOL_EARTH_DAYS := 1.0274912517
const SHORT_MONTH_NAMES: Array[String] = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
const TOMATO_MAX_FLUSHES: int = 4 # Red Robin dwarf tomato produces up to 4 successive cherry fruit flushes per bush
var sim_hours: float = 0.0
var paused: bool = false
var time_scale: float = 1.0 # 1.0 = real-time, 60.0 = 1 min/s, 600.0 = 10 min/s, 3600.0 = 1 hr/s
var _accum_hours: float = 0.0

# Optional live link to Martian world clock (MarsClock: 24h 37m sol, 3.3 in-game min/s default = 66% speed)
var mars_clock_linked: bool = false
var world_sol: int = 1
var world_minutes_in_sol: float = 540.0
var world_sol_length_min: float = 1477.0
var world_time_scale_min_per_sec: float = 3.3

# Ambient cabin conditions (pressurized H2 Player Lab; or Earth TIST Training Greenhouse when earth_mode == true)
var earth_mode: bool = false:
	set(val):
		earth_mode = val
		if economy != null:
			economy.enabled = not earth_mode
		if earth_mode and transit_probe_drift and sim_hours < 0.01:
			transit_probe_drift = false
			handheld_probe["ph_drift"] = 0.0
			handheld_probe["last_calibrated_clock"] = "Earth Bay Cal (Sol 1)"
		if earth_mode:
			edl_crumbled_plugs_lost = 0
			if economy != null:
				economy.edl_crumbled_plugs_lost = 0
var cabin_temp_c: float = 23.0
var cabin_rh: float = 0.65
var cabin_co2_ppm: float = 1000.0
var canopy_airflow_m_s: float = 0.35 # Downward laminar canopy airflow (m/s; <0.18 risks Ca tipburn)

# Live Martian Outpost Economy, Utility Metering, Inbox & 11-Crew Favor Engine (bypassed in Earth mode)
var economy: MartianEconomyScript = null

# Sol 1 Mars EDL landing jolt transit probe drift (-0.65 pH until calibrated or repaired by Ollie; OFF in Earth mode)
var transit_probe_drift: bool = true

# Player manual water carrier (graduated 10 L carboy)
var carboy_capacity_l: float = 10.0
var carboy_water_l: float = 0.0

# Physical 4 L nutrient & pH stock jugs on prep bench (remaining mL)
var jugs: Dictionary = {
	"part_a": {"name": "Part A (Ca/NO3/NH4/Fe-EDTA)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
	"part_b": {"name": "Part B (P/K/Mg/S)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
	"ph_down": {"name": "pH Down (0.4M HNO3)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
	"ph_up": {"name": "pH Up (0.4M KOH)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
}

# Handheld EC/pH/Temp probe calibration drift state (calibrated against Prep Bench buffer bottles)
var handheld_probe: Dictionary = {
	"ph_drift": -0.65,          # Sol 1 Ship-05 EDL transit jolt offset (-0.65 pH until bench calibrated or Ollie solder fix!)
	"ec_drift_factor": 1.0,     # multiplicative EC scale drift (true_ec * ec_drift_factor)
	"dips_since_cal": 0,
	"hours_since_cal": 0.0,
	"last_calibrated_clock": "EDL Transit Drift (Uncalibrated)",
	"last_buffer_check": {},    # frozen reading when dipped into pH 7.00 / 4.01 / EC 1.413 bench standards
}

# PPFD cache invalidation flag (rebuilt lazily only when racks/channels/lights change)
var _ppfd_cache_dirty: bool = true

# Ledgers (mass, water, power, harvest)
const UTILITY_HISTORY_MAX_HOURS := 720.0 # 30-day rolling hourly utility ledger
const SAMPLE_LOG_MAX_ENTRIES := 200
var _utility_history: Array[Dictionary] = [] # [{h: float, water_l: float, energy_kwh: float}]
var sample_log: Array[Dictionary] = [] # [{sim_h, clock, kind, station, summary, ec, ph, temp_c, ...}]
var total_water_drawn_l: float = 0.0
var total_water_dumped_l: float = 0.0
var total_transpired_l: float = 0.0
var total_energy_kwh: float = 0.0
var current_power_w: float = 0.0
var total_harvest_fresh_g: float = 0.0
var total_harvest_dry_g: float = 0.0
var total_harvest_count: int = 0
var harvest_by_crop: Dictionary = {"lettuce": 0.0, "tomato": 0.0, "potato": 0.0}
var manual_readings_taken: int = 0
var manual_reading_times_h: Array[float] = []
var manual_ph_doses: int = 0
var handheld_calibrations_done: int = 0
var acid_cliff_observed: bool = false
var manual_ph_up_recoveries: int = 0
var acid_cliff_recovered_verified: bool = false

# Rockwool plug consumable & Benchtop Steam Autoclave constants
const ROCKWOOL_PACK_SIZE := 30
const MANIFESTED_EARTH_PLUGS := 90
const DEFAULT_EDL_CRUMBLED_PLUGS := 45       # 3 trays pulverized by Cargo Bay 2 EDL vibration fault on Ship-05
const INITIAL_STERILE_PLUGS := 45            # 45 intact Earth rockwool plugs remaining out of 90 manifested
const INITIAL_RESERVE_PACKS := 6
const AUTOCLAVE_CAPACITY := 30
const AUTOCLAVE_CYCLE_MIN := 30.0          # 30 in-game min on MarsClock (7m heat, 16m 121C/15psi hold, 7m vent)
const AUTOCLAVE_WATER_PER_CYCLE_L := 0.35  # distilled/utility water consumed for steam generation
const AUTOCLAVE_WATER_CAPACITY_L := 2.0
const AUTOCLAVE_HEAT_WATTS := 950.0
const AUTOCLAVE_HOLD_WATTS := 320.0
const AUTOCLAVE_VENT_WATTS := 15.0
const AUTOCLAVE_YIELD_RATIO := 0.87        # ~87% basalt rockwool survival (13% root-bound/crumbled fiber attrition)

# Rockwool & Martian Basalt Wool plug consumable inventory
var earth_rockwool_plugs: int = INITIAL_STERILE_PLUGS
var basalt_wool_plugs: int = 0
var use_basalt_plugs: bool = false
var edl_crumbled_plugs_lost: int = DEFAULT_EDL_CRUMBLED_PLUGS
var edl_transit_notice_acknowledged: bool = false
var rockwool_plugs: int:
	get:
		return sterile_rockwool_plugs
	set(val):
		sterile_rockwool_plugs = val
var sterile_rockwool_plugs: int:
	get:
		return earth_rockwool_plugs + basalt_wool_plugs
	set(val):
		var target := maxi(0, val)
		var cur := earth_rockwool_plugs + basalt_wool_plugs
		var delta := target - cur
		if delta > 0:
			if use_basalt_plugs and economy != null and economy.is_unlock_active("tessa_leachate_certified"):
				basalt_wool_plugs += delta
			else:
				earth_rockwool_plugs += delta
		elif delta < 0:
			var rem := -delta
			if use_basalt_plugs:
				var take_b := mini(rem, basalt_wool_plugs)
				basalt_wool_plugs -= take_b
				rem -= take_b
				earth_rockwool_plugs = maxi(0, earth_rockwool_plugs - rem)
			else:
				var take_e := mini(rem, earth_rockwool_plugs)
				earth_rockwool_plugs -= take_e
				rem -= take_e
				basalt_wool_plugs = maxi(0, basalt_wool_plugs - rem)
var used_rockwool_plugs: int = 0
var rockwool_reserve_packs: int = INITIAL_RESERVE_PACKS
var total_plugs_autoclaved: int = 0
var total_plugs_discarded_attrition: int = 0

# Keiko (H2 B-01) Compost Mineral-Tea Nutrient Recovery state
var compost_biomass_kg: float = 0.0
var compost_tea_ml: float = 0.0
var total_compost_tea_dosed_ml: float = 0.0

# 4-head peristaltic dosing ruleset clipboard schema & in-session buffer
const DOSING_RULESET_SCHEMA := "watney.dosing_ruleset"
const DOSING_RULESET_VERSION := 1
const DOSING_RULESET_MAX_RULES := 64
var has_copied_dosing_ruleset: bool = false
var copied_dosing_ruleset_json: String = ""

# Hardware graph
var racks: Dictionary = {}             # rack_id -> dict
var dwc_units: Dictionary = {}         # dwc_id -> dict (20L single & 40L dual aerated DWC buckets)
var reservoirs: Dictionary = {}        # res_id -> dict
var channels: Dictionary = {}          # ch_id -> dict
var lights: Dictionary = {}            # light_id -> dict
var plants: Dictionary = {}            # plant_id -> dict
var germination_baths: Dictionary = {} # bath_id -> dict (multiple independent placeable 15-cell trays)
var germination_bath: Dictionary = {}  # primary alias to first placed tray (backwards compat)
var autoclave: Dictionary = {}         # benchtop 121 C / 15 psi steam autoclave state

var _next_id: int = 1
var _bath_seq: int = 1
var _germ_batch_seq: int = 1
var alerts: Array[Dictionary] = []
var active_alert: Dictionary = {}

# Historic "First Sprout on Mars" milestone (strictly Mars only; suppressed in Earth training bay)
var first_mars_sprout_logged: bool = false
var first_mars_sprout_sol: int = 0
var first_mars_sprout_hour: float = -1.0
var first_mars_sprout_unit_id: String = ""
var first_mars_sprout_slot_idx: int = -1
var first_mars_sprout_crop: String = ""
var first_sprout_recorded: bool = false
var first_sprout_sol: float = 0.0
var first_sprout_crop: String = ""
var first_sprout_container: String = ""

# University Sponsor Protocol tracker
var protocols: Array[Dictionary] = []


func _init() -> void:
	economy = MartianEconomyScript.new(self)
	economy.enabled = not earth_mode
	if economy != null:
		economy.reset_state()
		economy.enabled = not earth_mode
	_init_autoclave()
	_init_germination_bath()
	_init_protocols()


func _init_autoclave() -> void:
	autoclave = {
		"state": "idle", # idle | heating | sterilizing | venting | complete
		"loaded_plugs": 0,
		"sterilized_yield": 0,
		"discarded_attrition": 0,
		"water_l": 1.0, # primed steam reservoir (refillable up to 2.0 L from carboy)
		"water_capacity_l": AUTOCLAVE_WATER_CAPACITY_L,
		"temp_c": cabin_temp_c,
		"pressure_psi": 0.0,
		"elapsed_min": 0.0,
		"cycle_duration_min": AUTOCLAVE_CYCLE_MIN,
		"door_locked": false,
		"active_watts": 0.0,
		"cycles_completed": 0,
		"last_unload_note": "",
	}


func _sync_primary_bath_alias() -> void:
	if germination_baths.is_empty():
		germination_bath = {}
	else:
		var keys := germination_baths.keys()
		keys.sort()
		germination_bath = germination_baths[keys[0]]


func _init_germination_bath() -> void:
	# Clean Prep Bench start (no pre-placed germination tray on the desk;
	# players place independent germination trays via Build Mode [B] wherever they want).
	germination_baths.clear()
	germination_bath = {}


func add_germination_bath(
	pos: Vector3,
	yaw: float = 0.0,
	mount_kind: String = "floor",
	parent_id: String = "",
	tier_idx: int = -1,
	initial_water_l: float = 0.0
) -> String:
	var id := "bath_%d" % _bath_seq
	var label := "Mini-DWC Tray #%d" % _bath_seq
	_bath_seq += 1
	var slots: Array[Dictionary] = []
	for i in range(15):
		slots.append({
			"idx": i,
			"state": "empty", # empty | dormant | sprouting | rooted
			"cultivar": "Waldmann's Green Lettuce",
			"age_h": 0.0,
			"progress_h": 0.0,
			"germ_offset_h": 0.0,
			"germ_progress": 0.0,
			"visual_seed": 0,
			"height_scale": 1.0,
			"yaw_rad": 0.0,
			"tilt_deg": 4.0,
			"leaf_spread": 1.0,
			"sown_sol": 0,
			"sown_clock": "",
			"sown_date": "",
			"sown_sim_h": -1.0,
		})
	var bath := {
		"id": id,
		"label": label,
		"pos": pos,
		"yaw": yaw,
		"mount_kind": mount_kind, # bench | rack_tier | floor
		"parent_id": parent_id,
		"tier_idx": tier_idx,
		"capacity_l": 4.0,
		"water_l": clampf(initial_water_l, 0.0, 4.0),
		"temp_c": cabin_temp_c,
		"ec_ds_m": 0.35, # mild starter-bath mineral conductivity
		"ph": 5.90,
		"aerator_on": false,
		"aerator_watts": 2.5,
		"light_on": false,
		"light_watts": 12.0,
		"slot_count": 15,
		"slots": slots,
		"started_sol": 0,
		"started_date": "",
		# Frozen manual handheld probe snapshot (no magic live numbers)
		"has_manual_reading": false,
		"last_measured_ec": -1.0,
		"last_measured_ph": -1.0,
		"last_measured_temp": -1.0,
		"last_measured_clock": "",
	}
	germination_baths[id] = bath
	_sync_primary_bath_alias()
	_recompute_instant_power()
	return id


func remove_germination_bath(bath_id: String) -> bool:
	if not germination_baths.has(bath_id):
		return false
	var bath: Dictionary = germination_baths[bath_id]
	total_water_dumped_l += float(bath.get("water_l", 0.0))
	for s: Dictionary in bath.get("slots", []):
		if String(s.get("state", "empty")) != "empty":
			used_rockwool_plugs += 1
	germination_baths.erase(bath_id)
	_sync_primary_bath_alias()
	_recompute_instant_power()
	return true


func restock_rockwool_pack() -> Dictionary:
	## Open one sealed 30-plug pack of sterile basalt rockwool from bulk agronomy reserves.
	if rockwool_reserve_packs <= 0:
		return {"ok": false, "added": 0, "reason": "Bulk rockwool reserves are empty — sterilize used plugs in the benchtop steam autoclave."}
	rockwool_reserve_packs -= 1
	sterile_rockwool_plugs += ROCKWOOL_PACK_SIZE
	return {"ok": true, "added": ROCKWOOL_PACK_SIZE, "reason": ""}


func _gen_id(prefix: String) -> String:
	var id := "%s_%d" % [prefix, _next_id]
	_next_id += 1
	return id


# ==============================================================================
# HARDWARE CREATION / MODULAR ASSEMBLY
# ==============================================================================

func set_use_basalt_plugs(enabled: bool) -> void:
	use_basalt_plugs = enabled


func get_edl_transit_damage_report() -> Dictionary:
	## Sol 1 Ship-05 EDL manifest damage notice: 3 propagation trays (45 Earth rockwool plugs)
	## pulverized by Cargo Bay 2 vibration during entry/descent/landing, leaving 45 intact plugs.
	var lost := 0 if earth_mode else edl_crumbled_plugs_lost
	return {
		"affected": (not earth_mode) and lost > 0,
		"manifested_plugs": MANIFESTED_EARTH_PLUGS,
		"crumbled_plugs_lost": lost,
		"crumbled_trays_lost": int(lost / 15),
		"intact_starting_plugs": INITIAL_STERILE_PLUGS,
		"current_earth_plugs": earth_rockwool_plugs,
		"current_basalt_plugs": basalt_wool_plugs,
		"current_total_plugs": sterile_rockwool_plugs,
		"acknowledged": edl_transit_notice_acknowledged,
		"cause": "Cargo Bay 2 EDL vibration fault pulverized 3 propagation trays (45 Grodan plugs) during Ship-05 entry and touchdown.",
		"summary": "45 of 90 manifested Earth rockwool plugs survived EDL intact (45 crumbled in Cargo Bay 2). Sufficient runway for your first 60 sols, but autoclave recovery, Basalt Wool R&D, or SHIP-06 restocking will be needed before Wave 2.",
	}


func acknowledge_edl_transit_notice() -> Dictionary:
	if not edl_transit_notice_acknowledged:
		edl_transit_notice_acknowledged = true
		if economy != null:
			economy.edl_transit_notice_acknowledged = true
		_append_sample_log(
			"transit_manifest",
			"Ship-05 Cargo Bay 2",
			"EDL Manifest Audit: 45 of 90 Earth rockwool plugs survived intact (45 pulverized in transit)."
		)
	return get_edl_transit_damage_report()


func _consume_sterile_plug() -> Dictionary:
	## Consumes 1 sterile growing plug from Martian Basalt Wool or Earth Rockwool inventory.
	if sterile_rockwool_plugs <= 0:
		return {"ok": false, "plug_material": "earth", "plug_certified": true}
	var pick_basalt := (use_basalt_plugs and basalt_wool_plugs > 0) or (earth_rockwool_plugs <= 0 and basalt_wool_plugs > 0)
	if pick_basalt:
		basalt_wool_plugs = maxi(0, basalt_wool_plugs - 1)
		var cert := true
		if economy != null and not earth_mode:
			cert = economy.is_unlock_active("tessa_leachate_certified")
		return {"ok": true, "plug_material": "basalt", "plug_certified": cert}
	earth_rockwool_plugs = maxi(0, earth_rockwool_plugs - 1)
	return {"ok": true, "plug_material": "earth", "plug_certified": true}


func add_rack(rack_type: String, pos: Vector3, yaw: float) -> String:
	var id := _gen_id("rack")
	var norm_type := "nft_3tier" if (rack_type == "nft_3tier" or rack_type == "rack_3tier") else rack_type
	var tiers := 3 if norm_type == "nft_3tier" else (2 if norm_type == "rack_2tier" else 1)
	var width_m := 1.50 # Same 1.50 x 0.76 m floor footprint across 1-tier, 2-tier, and Nadya's 3-tier stacked rack
	var depth_m := 0.76 # Fits 3 parallel NFT channels (d_y=0.215m) + rear plumbing corridor
	var height_m := 2.18 if tiers == 3 else (2.08 if tiers == 2 else 1.56)
	var tier_heights: Array[float] = []
	if tiers == 3:
		tier_heights = [0.58, 1.12, 1.66]
	elif tiers == 2:
		tier_heights = [0.76, 1.44]
	else:
		tier_heights = [0.84]
	var lbl := "3-Tier Stacked NFT Rack" if tiers == 3 else ("2-Tier NFT Rack" if tiers == 2 else "1-Tier Trial Bench")
	racks[id] = {
		"id": id,
		"type": norm_type,
		"label": lbl + " #" + str(racks.size() + 1),
		"pos": pos,
		"yaw": yaw,
		"tiers": tiers,
		"width_m": width_m,
		"depth_m": depth_m,
		"height_m": height_m,
		"tier_heights": tier_heights,
		"fixed_led_height": tiers == 3,
		"tou_daytime_only": false,
		"tier_notes": {}, # tier_idx (int) -> {started_sol, started_date, crop_key, side (+1/-1)}
	}
	return id


func build_complete_nft_3tier_rack(pos: Vector3, yaw: float = 0.0) -> Dictionary:
	## Assemble Nadya's CNC-fabricated 3-Tier Fixed-Height Stacked LED NFT Rack:
	## 45 lettuce slots (3 tiers x 15 sites = 3x5-5-5), 45L high-flow sump (5.4 L/min = 0.60 L/min/ch),
	## and 3 fixed-height slim LED fixtures (3 x 198 W = 594 W rated = 1.35x of a 2-tier rack!).
	if not earth_mode and economy != null and not economy.is_unlock_active("nadya_3tier_unlocked"):
		return {"ok": false, "error": "Unlock Nadya's CNC 3-Tier Fixed-LED Rack in H1 Shop first."}
	var rk_id := add_rack("nft_3tier", pos, yaw)
	var res_id := add_reservoir("sump_45l", rk_id, Vector3.ZERO, 0.0)
	var ch_ids: Array[String] = []
	var led_ids: Array[String] = []
	for ti in range(3):
		var tier_chs := add_tier_channels(rk_id, ti, res_id)
		for cid in tier_chs:
			ch_ids.append(cid)
		led_ids.append(add_light(rk_id, ti, 198.0, 2))
	var total_sites := 0
	for cid in ch_ids:
		total_sites += int(channels[cid]["site_count"])
	_recompute_instant_power()
	return {
		"ok": true,
		"rack_id": rk_id,
		"reservoir_id": res_id,
		"channel_ids": ch_ids,
		"light_ids": led_ids,
		"site_count": total_sites,
	}


func add_reservoir(size_type: String, rack_id: String, pos: Vector3, yaw: float = 0.0) -> String:
	var id := _gen_id("res")
	var is_dwc := (size_type == "dwc_20l" or size_type == "dwc_40l")
	var cap_l := 30.0
	var pump_w := 18.0
	var flow_lpm := 3.6
	var label_prefix := "30L Bench Sump"
	var air_gap_max_l := 0.0
	var min_root_water_l := 0.0
	match size_type:
		"sump_45l":
			cap_l = 45.0
			pump_w = 22.0
			flow_lpm = 5.4
			label_prefix = "45L 3-Tier Sump"
		"sump_30l":
			cap_l = 30.0
			pump_w = 18.0
			flow_lpm = 3.6
			label_prefix = "30L Bench Sump"
		"sump_20l":
			cap_l = 20.0
			pump_w = 9.0
			flow_lpm = 1.8
			label_prefix = "20L Eco Sump"
		"dwc_20l":
			cap_l = 20.0
			pump_w = 4.5
			flow_lpm = 1.8
			label_prefix = "20L DWC Bucket"
			air_gap_max_l = 14.0
			min_root_water_l = 4.0
		"dwc_40l":
			cap_l = 40.0
			pump_w = 7.0
			flow_lpm = 3.2
			label_prefix = "40L Dual DWC Tub"
			air_gap_max_l = 28.0
			min_root_water_l = 8.0
		_:
			cap_l = 10.0
			pump_w = 9.0
			flow_lpm = 1.4
			label_prefix = "10L Trial Carboy"
	var ions := {}
	for e in ELEMENTS:
		ions[e] = 0.0
	reservoirs[id] = {
		"id": id,
		"type": size_type,
		"is_dwc": is_dwc,
		"dwc_id": "",
		"air_gap_max_l": air_gap_max_l,
		"min_root_water_l": min_root_water_l,
		"label": label_prefix + " #" + str(reservoirs.size() + 1),
		"rack_id": rack_id,
		"pos": pos,
		"yaw": yaw,
		"capacity_l": cap_l,
		"water_l": 0.0,
		"temp_c": cabin_temp_c,
		"ions_mol": ions,
		"nh4_mol": 0.0,            # ammonium fraction of ions_mol["N"] (uptake acidifies solution)
		"dic_mol": 0.0,            # dissolved inorganic carbon (H2CO3/HCO3-/CO3 2-)
		"ballast_mol": 0.0,        # non-essential NaCl-equivalent ballast salts from reclaimed water
		"alkalinity_meq": 0.0,     # physical carbonate + phosphate alkalinity (meq)
		"ph": 6.8,
		"ec_ds_m": 0.0,
		"do_mg_l": 8.2,
		"precipitate_g": 0.0,      # insoluble CaSO4 / Ca3(PO4)2 chalky floor & intake sediment (g)
		"turbidity": 0.0,          # 0..1 visible milky-white cloudiness from A+B precipitation
		"unmixed_a_ml": 0.0,       # recently dosed Part A concentrate still circulating/diluting
		"unmixed_b_ml": 0.0,       # recently dosed Part B concentrate still circulating/diluting
		"last_dose_a_h": -999.0,
		"last_dose_b_h": -999.0,
		"intake_fouling": 0.0,     # 0..0.65 flow loss from chalky precipitate & biofilm
		"effective_flow_lpm": flow_lpm,
		"pythium_load": 0.0,       # 0..1 warm/hypoxic root-rot pathogen pressure in shared sump
		"pump_on": false,
		"pump_watts": pump_w,
		"pump_flow_lpm": flow_lpm,
		"pump_wear_h": 0.0,
		"pump_dry_h": 0.0,
		"pump_fault": false,
		"peristaltic_installed": false,
		"peristaltic_enabled": false,
		"doser_firmware_v2": false,
		"doser_v2_active_phase": "",
		"peristaltic_poll_interval_min": 30.0,
		"peristaltic_last_poll_h": -999.0,
		"peristaltic_target_ec": 1.20,
		"peristaltic_target_ph": 5.80,
		"peristaltic_tube_wear": 0.0, # 0..100 %
		"peristaltic_active_w": 0.0,
		"peristaltic_dosed_a_ml": 0.0,
		"peristaltic_dosed_b_ml": 0.0,
		"peristaltic_dosed_ph_ml": 0.0,
		"peristaltic_dosed_ph_up_ml": 0.0,
		"peristaltic_head_active": [false, false, false, false], # [Part A, Part B, pH Down, pH Up]
		"dosing_rules": [],        # Explicit user-configured trigger -> action dosing rules
		"inline_ph_drift": 0.0,    # inline controller probe pH offset (reads true_ph + inline_ph_drift)
		"inline_ec_drift_factor": 1.0, # inline controller probe EC multiplier
		"inline_hours_since_cal": 0.0,
		"inline_last_cal_clock": "Factory Cal",
		"last_ph_before_dose": 6.8,
		"ph_drift_observed": false,
		# Point-in-time manual handheld probe snapshot (stays frozen until player hand-measures again)
		"has_manual_reading": false,
		"last_measured_ec": -1.0,
		"last_measured_ph": -1.0,
		"last_measured_temp": -1.0,
		"last_measured_do": -1.0,
		"last_measured_ions_mm": {},
		"last_measured_clock": "",
		"last_measured_sim_h": -1.0,
		# Frozen benchtop Multi-Ion Photometer / Ion Chromatograph assay snapshot (15 mL sample draw)
		"last_ion_assay": {},
	}
	_recompute_solution_state(reservoirs[id])
	return id


func get_lane_z_offset(lane_idx: int) -> float:
	var clamped := clampi(lane_idx, 0, HEX_CHANNELS_PER_TIER - 1)
	return (float(clamped) - 1.0) * HEX_LANE_SPACING_M


func compute_hex_site_offsets(len_x: float, lane_idx: int, forced_count: int = -1) -> Array[float]:
	var offsets: Array[float] = []
	var usable_half := maxf(0.18, len_x * 0.5 - 0.095)
	var is_center := (lane_idx % 2) == 1
	var pitch := HEX_SITE_PITCH_M
	if forced_count > 0:
		if forced_count == 1:
			offsets.append(0.0)
			return offsets
		var fit_pitch := minf(pitch, (usable_half * 2.0) / float(forced_count - 1))
		var half_span := float(forced_count - 1) * 0.5 * fit_pitch
		for i in range(forced_count):
			offsets.append(-half_span + float(i) * fit_pitch)
		return offsets
	if is_center:
		# Staggered by exact s/2 relative to outer lanes -> +/-0.5s, +/-1.5s, ...
		var k := 0
		while (float(k) + 0.5) * pitch <= usable_half + 0.002:
			k += 1
		var pairs := maxi(1, k)
		for i in range(pairs * 2):
			var pos_x := (float(i) - (float(pairs) - 0.5)) * pitch
			offsets.append(pos_x)
	else:
		# Outer lanes (Rear & Front) -> 0, +/-s, +/-2s, ...
		var k := 0
		while float(k + 1) * pitch <= usable_half + 0.002:
			k += 1
		var half_n := maxi(1, k)
		for i in range(-half_n, half_n + 1):
			offsets.append(float(i) * pitch)
	return offsets


func _find_next_free_lane(rack_id: String, tier_idx: int) -> int:
	for li in range(HEX_CHANNELS_PER_TIER):
		var used := false
		for cid: String in channels:
			var ch: Dictionary = channels[cid]
			if ch["rack_id"] == rack_id and int(ch["tier_idx"]) == tier_idx and int(ch.get("lane_idx", 0)) == li:
				used = true
				break
		if not used:
			return li
	return 1


func add_channel(rack_id: String, tier_idx: int, reservoir_id: String, site_count: int = -1, lane_idx: int = -1) -> String:
	var id := _gen_id("ch")
	var chosen_lane := lane_idx if lane_idx >= 0 else _find_next_free_lane(rack_id, tier_idx)
	chosen_lane = clampi(chosen_lane, 0, HEX_CHANNELS_PER_TIER - 1)
	var rack_w := float(racks[rack_id]["width_m"]) if racks.has(rack_id) else 1.50
	var len_x := rack_w - 0.14
	var x_offsets := compute_hex_site_offsets(len_x, chosen_lane, site_count)
	var final_count := x_offsets.size()
	var site_plant_ids: Array[String] = []
	for _i in range(final_count):
		site_plant_ids.append("")
	var lane_name := HEX_LANE_NAMES[chosen_lane]
	channels[id] = {
		"id": id,
		"label": "NFT T%d %s #%d" % [tier_idx + 1, lane_name, channels.size() + 1],
		"rack_id": rack_id,
		"tier_idx": tier_idx,
		"lane_idx": chosen_lane,
		"lane_name": lane_name,
		"lane_z_m": get_lane_z_offset(chosen_lane),
		"site_pitch_m": HEX_SITE_PITCH_M,
		"site_x_offsets": x_offsets,
		"reservoir_id": reservoir_id,
		"site_count": final_count,
		"site_plants": site_plant_ids,
		"root_wetness": 0.0, # 0..1 (recirculating thin film)
		"holdup_l": 0.65,
		"flow_lpm": 0.0,
		"cached_light_id": "",
		"cached_site_ppfd": PackedFloat32Array(),
	}
	invalidate_ppfd_cache()
	return id


func add_tier_channels(rack_id: String, tier_idx: int, reservoir_id: String) -> Array[String]:
	var ids: Array[String] = []
	var is_3tier := racks.has(rack_id) and String(racks[rack_id].get("type", "")) == "nft_3tier"
	var forced_sites := 5 if is_3tier else -1 # 3-tier stacked rack fits 5-5-5 (15 sites/tier -> 45 total)
	for li in range(HEX_CHANNELS_PER_TIER):
		var exists := false
		for cid: String in channels:
			var ch: Dictionary = channels[cid]
			if ch["rack_id"] == rack_id and int(ch["tier_idx"]) == tier_idx and int(ch.get("lane_idx", 0)) == li:
				exists = true
				break
		if not exists:
			ids.append(add_channel(rack_id, tier_idx, reservoir_id, forced_sites, li))
	return ids


func add_light(rack_id: String, tier_idx: int, rated_watts: float = 220.0, bar_count: int = 2) -> String:
	var id := _gen_id("led")
	var rack_w := float(racks[rack_id]["width_m"]) if racks.has(rack_id) else 1.50
	var is_fixed := racks.has(rack_id) and bool(racks[rack_id].get("fixed_led_height", false))
	var eff_watts := rated_watts
	if is_fixed and absf(rated_watts - 220.0) < 0.01:
		eff_watts = 198.0 # 3 x 198 W = 594 W rated = exact 1.35x of 2-tier's 440 W
	var bar_len := maxf(0.60, rack_w - 0.16)
	var bc := clampi(bar_count, 1, 2)
	var bar_zs: Array[float] = []
	if bc == 2:
		bar_zs = [-0.165, 0.165]
	else:
		bar_zs = [0.0]
	lights[id] = {
		"id": id,
		"label": ("Fixed Slim LED T%d #%d" if is_fixed else "Linear LED Rig T%d #%d") % [tier_idx + 1, lights.size() + 1],
		"rack_id": rack_id,
		"tier_idx": tier_idx,
		"rated_watts": eff_watts,
		"bar_count": bc,
		"bar_length_m": bar_len,
		"bar_z_offsets": bar_zs,
		"efficacy_umol_per_j": 2.65, # Samsung LM301H-class horticultural linear LEDs
		"dimmer_pct": 70.0,          # ~154 W on 220 W twin-bar rig -> ~310 umol/m2/s across all 3 hex lanes
		"height_above_tray_m": 0.30 if is_fixed else 0.34, # fixed 0.30 m on nft_3tier; 0.18..0.65 m adjustable otherwise
		"fixed_height": is_fixed,
		"tou_daytime_only": false,
		"photoperiod_h": 16.0,       # 16h on / 8h off
		"phase_offset_h": 0.0,
		"enabled": true,
		"operating_h": 0.0,
	}
	invalidate_ppfd_cache()
	return id


func invalidate_ppfd_cache() -> void:
	_ppfd_cache_dirty = true


func add_dwc_bucket(dwc_type: String, pos: Vector3, yaw: float = 0.0) -> String:
	## Place an aerated Deep Water Culture (DWC) bucket/tub with integrated air-stone pump,
	## upper net-pot / potato tuber air-gap basket, and height-adjustable overhead horticultural LED.
	var dtype := "dwc_40l" if dwc_type == "dwc_40l" else "dwc_20l"
	var is_dual := dtype == "dwc_40l"
	var id := _gen_id("dwc")
	var label := ("40L Dual DWC Tub" if is_dual else "20L DWC Bucket") + " #" + str(dwc_units.size() + 1)

	var res_id := add_reservoir(dtype, "", pos, yaw)
	var r: Dictionary = reservoirs[res_id]
	r["dwc_id"] = id
	r["label"] = label

	var ch_id := _gen_id("ch")
	var site_cnt := 2 if is_dual else 1
	var site_xs: Array[float] = []
	if is_dual:
		site_xs = [-0.21, 0.21]
	else:
		site_xs = [0.0]
	var site_plants: Array[String] = []
	for _i in range(site_cnt):
		site_plants.append("")
	channels[ch_id] = {
		"id": ch_id,
		"label": label + " Lid Sites",
		"is_dwc": true,
		"dwc_id": id,
		"rack_id": id,
		"tier_idx": 0,
		"lane_idx": 0,
		"lane_name": "DWC",
		"lane_z_m": 0.0,
		"site_pitch_m": 0.42,
		"site_x_offsets": site_xs,
		"reservoir_id": res_id,
		"site_count": site_cnt,
		"site_plants": site_plants,
		"root_wetness": 0.0,
		"holdup_l": 0.0,
		"flow_lpm": 0.0,
		"nft_clog": 0.0,
		"cached_light_id": "",
		"cached_site_ppfd": PackedFloat32Array(),
	}

	var led_id := _gen_id("led")
	lights[led_id] = {
		"id": led_id,
		"label": label + " Overhead LED",
		"is_dwc": true,
		"dwc_id": id,
		"rack_id": id,
		"tier_idx": 0,
		"rated_watts": 190.0 if is_dual else 110.0,
		"bar_count": 1,
		"bar_length_m": 0.84 if is_dual else 0.40,
		"bar_z_offsets": [0.0],
		"efficacy_umol_per_j": 2.65,
		"dimmer_pct": 85.0,
		"height_above_tray_m": 0.42,
		"fixed_height": false,
		"tou_daytime_only": false,
		"photoperiod_h": 16.0,
		"phase_offset_h": 0.0,
		"enabled": true,
		"operating_h": 0.0,
	}

	dwc_units[id] = {
		"id": id,
		"type": dtype,
		"label": label,
		"pos": pos,
		"yaw": yaw,
		"width_m": 0.88 if is_dual else 0.44,
		"depth_m": 0.48 if is_dual else 0.44,
		"height_m": 1.32,
		"capacity_l": float(r["capacity_l"]),
		"air_gap_max_l": float(r["air_gap_max_l"]),
		"min_root_water_l": float(r["min_root_water_l"]),
		"site_count": site_cnt,
		"reservoir_id": res_id,
		"channel_id": ch_id,
		"light_id": led_id,
		"tou_daytime_only": false,
		"started_sol": 0,
		"started_date": "",
		"crop_key": "",
	}
	invalidate_ppfd_cache()
	_recompute_instant_power()
	return id


func remove_dwc_bucket(dwc_id: String) -> void:
	if not dwc_units.has(dwc_id):
		return
	var u: Dictionary = dwc_units[dwc_id]
	var ch_id := String(u.get("channel_id", ""))
	var led_id := String(u.get("light_id", ""))
	var res_id := String(u.get("reservoir_id", ""))
	if ch_id != "":
		remove_channel(ch_id)
	if led_id != "":
		remove_light(led_id)
	if res_id != "":
		remove_reservoir(res_id)
	dwc_units.erase(dwc_id)
	invalidate_ppfd_cache()
	_recompute_instant_power()


func get_dwc_waterline_status(res_id: String) -> Dictionary:
	if not reservoirs.has(res_id):
		return {"zone": "dry", "label": "Unknown", "water_l": 0.0, "air_gap_max_l": 14.0, "min_root_l": 4.0}
	var r: Dictionary = reservoirs[res_id]
	var wl := float(r["water_l"])
	var cap := float(r["capacity_l"])
	var max_gap := float(r.get("air_gap_max_l", cap * 0.70))
	var min_root := float(r.get("min_root_water_l", cap * 0.20))
	var zone := "air_gap_ok"
	var lbl := "Waterline below %.0f L upper basket rim (air gap open)" % max_gap
	if wl <= 0.15:
		zone = "dry"
		lbl = "Empty vessel"
	elif wl < min_root:
		zone = "low"
		lbl = "Low level (below %.0f L lower root zone)" % min_root
	elif wl > max_gap + 0.5:
		zone = "submerged"
		lbl = "Waterline above %.0f L upper basket rim (upper basket submerged)" % max_gap
	return {
		"zone": zone,
		"label": lbl,
		"water_l": wl,
		"capacity_l": cap,
		"air_gap_max_l": max_gap,
		"min_root_l": min_root,
	}


func remove_rack(rack_id: String) -> void:
	if not racks.has(rack_id):
		return
	var ch_del: Array[String] = []
	for ch_id: String in channels:
		if channels[ch_id]["rack_id"] == rack_id:
			ch_del.append(ch_id)
	for ch_id in ch_del:
		remove_channel(ch_id)
	var led_del: Array[String] = []
	for led_id: String in lights:
		if lights[led_id]["rack_id"] == rack_id:
			led_del.append(led_id)
	for led_id in led_del:
		lights.erase(led_id)
	var res_del: Array[String] = []
	for res_id: String in reservoirs:
		if reservoirs[res_id]["rack_id"] == rack_id:
			res_del.append(res_id)
	for res_id in res_del:
		remove_reservoir(res_id)
	var bath_del: Array[String] = []
	for bid: String in germination_baths:
		if String(germination_baths[bid].get("parent_id", "")) == rack_id:
			bath_del.append(bid)
	for bid in bath_del:
		remove_germination_bath(bid)
	racks.erase(rack_id)
	_recompute_instant_power()


func remove_reservoir(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	total_water_dumped_l += float(r["water_l"])
	for ch_id: String in channels:
		if channels[ch_id]["reservoir_id"] == res_id:
			channels[ch_id]["reservoir_id"] = ""
	reservoirs.erase(res_id)
	_recompute_instant_power()


func remove_channel(ch_id: String) -> void:
	if not channels.has(ch_id):
		return
	var ch: Dictionary = channels[ch_id]
	var is_dwc_c := bool(ch.get("is_dwc", false))
	var rack_id := String(ch.get("rack_id", ""))
	var tier_idx := int(ch.get("tier_idx", 0))
	var dwc_id := String(ch.get("dwc_id", ""))
	for pid: String in ch["site_plants"]:
		if pid != "" and plants.has(pid):
			plants.erase(pid)
			used_rockwool_plugs += 1
	channels.erase(ch_id)
	if is_dwc_c and dwc_id != "":
		_refresh_dwc_started_meta(dwc_id)
	elif rack_id != "":
		_refresh_rack_tier_note(rack_id, tier_idx)
	invalidate_ppfd_cache()


func remove_light(led_id: String) -> void:
	lights.erase(led_id)
	invalidate_ppfd_cache()
	_recompute_instant_power()


func assign_channel_reservoir(ch_id: String, res_id: String) -> bool:
	if not channels.has(ch_id):
		return false
	if res_id != "" and not reservoirs.has(res_id):
		return false
	channels[ch_id]["reservoir_id"] = res_id
	return true


# ==============================================================================
# PLAYER ACTIONS (WATER, JUGS, PUMP, PERISTALTIC, PLANTS, LIGHTS)
# ==============================================================================

func draw_utility_water(liters: float) -> float:
	var room := maxf(0.0, carboy_capacity_l - carboy_water_l)
	var drawn := clampf(liters, 0.0, room)
	carboy_water_l += drawn
	total_water_drawn_l += drawn
	if drawn > 0.0:
		_record_utility_sample(drawn, 0.0)
		if economy != null and not earth_mode:
			economy.record_water_drawn(drawn, false)
	_evaluate_protocols()
	return drawn


func empty_carboy() -> void:
	total_water_dumped_l += carboy_water_l
	carboy_water_l = 0.0


func fill_reservoir_utility(res_id: String, liters: float) -> float:
	## Alpha ergonomic utility-line / infinite-pitcher direct fill: draws reclaimed habitat water
	## straight into any reservoir or DWC bucket with exact water-ledger & alkalinity/ballast accounting.
	if not reservoirs.has(res_id):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	var room := maxf(0.0, float(r["capacity_l"]) - float(r["water_l"]))
	var amount := minf(maxf(liters, 0.0), room)
	if amount <= 1e-6:
		return 0.0
	total_water_drawn_l += amount
	_record_utility_sample(amount, 0.0)
	if economy != null and not earth_mode:
		economy.record_water_drawn(amount, false)
	r["water_l"] = float(r["water_l"]) + amount
	r["alkalinity_meq"] = float(r["alkalinity_meq"]) + amount * UTILITY_WATER_ALK_MEQ_L
	r["dic_mol"] = float(r.get("dic_mol", 0.0)) + amount * UTILITY_WATER_DIC_MOL_L
	r["ballast_mol"] = float(r.get("ballast_mol", 0.0)) + amount * UTILITY_WATER_BALLAST_MOL_L
	_recompute_solution_state(r)
	_evaluate_protocols()
	return amount


func drain_reservoir_water(res_id: String, liters: float) -> float:
	## Drain a controlled volume of solution from a reservoir or DWC bucket (e.g. to lower a DWC
	## waterline below the potato tuber air-gap line). Removes dissolved ions proportionally.
	if not reservoirs.has(res_id):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	var cur := float(r["water_l"])
	var drained := minf(maxf(liters, 0.0), cur)
	if drained <= 1e-6:
		return 0.0
	var keep_frac := clampf((cur - drained) / maxf(cur, 1e-6), 0.0, 1.0)
	total_water_dumped_l += drained
	r["water_l"] = maxf(0.0, cur - drained)
	r["alkalinity_meq"] = float(r["alkalinity_meq"]) * keep_frac
	r["nh4_mol"] = float(r.get("nh4_mol", 0.0)) * keep_frac
	r["dic_mol"] = float(r.get("dic_mol", 0.0)) * keep_frac
	r["ballast_mol"] = float(r.get("ballast_mol", 0.0)) * keep_frac
	r["unmixed_a_ml"] = float(r.get("unmixed_a_ml", 0.0)) * keep_frac
	r["unmixed_b_ml"] = float(r.get("unmixed_b_ml", 0.0)) * keep_frac
	for e in ELEMENTS:
		r["ions_mol"][e] = float(r["ions_mol"][e]) * keep_frac
	_recompute_solution_state(r)
	_evaluate_protocols()
	return drained


func pour_carboy_into_reservoir(res_id: String, liters: float) -> float:
	if not reservoirs.has(res_id):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	var room := maxf(0.0, float(r["capacity_l"]) - float(r["water_l"]))
	var amount := minf(minf(maxf(liters, 0.0), carboy_water_l), room)
	if amount <= 1e-6:
		return 0.0
	carboy_water_l -= amount
	r["water_l"] = float(r["water_l"]) + amount
	# Habitat reclaimed utility water carries bicarbonate alkalinity (~0.62 meq/L -> pH ~6.78),
	# dissolved inorganic carbon (0.85 mM), and non-essential NaCl-equivalent ballast salts (0.55 mM).
	r["alkalinity_meq"] = float(r["alkalinity_meq"]) + amount * UTILITY_WATER_ALK_MEQ_L
	r["dic_mol"] = float(r.get("dic_mol", 0.0)) + amount * UTILITY_WATER_DIC_MOL_L
	r["ballast_mol"] = float(r.get("ballast_mol", 0.0)) + amount * UTILITY_WATER_BALLAST_MOL_L
	_recompute_solution_state(r)
	_evaluate_protocols()
	return amount


func dump_reservoir(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	var dumped_vol := float(r["water_l"])
	total_water_dumped_l += dumped_vol
	if economy != null and not earth_mode and dumped_vol > 0.05:
		economy.record_sump_dump(dumped_vol)
	r["water_l"] = 0.0
	r["alkalinity_meq"] = 0.0
	r["nh4_mol"] = 0.0
	r["dic_mol"] = 0.0
	r["ballast_mol"] = 0.0
	r["precipitate_g"] = 0.0
	r["turbidity"] = 0.0
	r["unmixed_a_ml"] = 0.0
	r["unmixed_b_ml"] = 0.0
	r["intake_fouling"] = 0.0
	r["pythium_load"] = 0.0
	r["effective_flow_lpm"] = float(r["pump_flow_lpm"])
	for e in ELEMENTS:
		r["ions_mol"][e] = 0.0
	_recompute_solution_state(r)


func _check_ab_precipitation(r: Dictionary) -> float:
	## Physical CaSO4·2H2O / Ca3(PO4)2 precipitation when unmixed Part A and Part B concentrates
	## collide (dosed back-to-back without circulation mixing, stagnant pump-off tank, or low water).
	var ua := float(r.get("unmixed_a_ml", 0.0))
	var ub := float(r.get("unmixed_b_ml", 0.0))
	var vol := float(r["water_l"])
	var overlap := minf(ua, ub)
	if overlap <= MIX_SAFE_THRESHOLD_ML:
		return 0.0

	var pump_running := bool(r["pump_on"]) and not bool(r["pump_fault"])
	# Severe precipitation if low volume (< 2.5 L), stagnant pump-off tank, or high local concentrate overlap
	var low_vol_boost := 1.0 if vol >= 2.5 else clampf(2.5 / maxf(vol, 0.2), 1.0, 3.0)
	var stagnant_boost := 1.0 if pump_running else 1.45
	var conc_frac := clampf((overlap / maxf(vol * 2.2, 0.6)) * low_vol_boost * stagnant_boost, 0.22, 1.0)
	var ppt_yield := clampf(0.42 + 0.48 * conc_frac, 0.42, 0.90)

	var ca_want := overlap * 0.001 * float(STOCK_PART_A["Ca"]) * ppt_yield
	var ca_ppt := minf(float(r["ions_mol"]["Ca"]), ca_want)
	if ca_ppt <= 1e-9:
		return 0.0
	# Gypsum (CaSO4·2H2O) + dicalcium phosphate (CaHPO4) / Ca3(PO4)2 precipitate lock out Ca, P, and S
	var p_ppt := minf(float(r["ions_mol"]["P"]), ca_ppt * 0.22)
	var s_ppt := minf(float(r["ions_mol"]["S"]), ca_ppt * 0.55)
	r["ions_mol"]["Ca"] = maxf(0.0, float(r["ions_mol"]["Ca"]) - ca_ppt)
	r["ions_mol"]["P"] = maxf(0.0, float(r["ions_mol"]["P"]) - p_ppt)
	r["ions_mol"]["S"] = maxf(0.0, float(r["ions_mol"]["S"]) - s_ppt)

	# Molar mass CaSO4·2H2O ≈ 172.17 g/mol
	var ppt_g := ca_ppt * 172.17 + p_ppt * 136.06
	r["precipitate_g"] = float(r.get("precipitate_g", 0.0)) + ppt_g
	var turb_add := clampf((ppt_g / maxf(vol * 0.08, 0.4)) * 0.55, 0.16, 0.92)
	r["turbidity"] = clampf(float(r.get("turbidity", 0.0)) + turb_add, 0.0, 1.0)
	r["intake_fouling"] = clampf(float(r["precipitate_g"]) / 10.0, 0.0, 0.65)
	r["effective_flow_lpm"] = float(r["pump_flow_lpm"]) * (1.0 - float(r["intake_fouling"]))
	r["unmixed_a_ml"] = maxf(0.0, ua - overlap)
	r["unmixed_b_ml"] = maxf(0.0, ub - overlap)
	return ppt_g


func dose_reservoir_from_jug(res_id: String, jug_key: String, ml: float, is_manual: bool = true, eval_protocols: bool = true) -> float:
	if not reservoirs.has(res_id) or not jugs.has(jug_key):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	if float(r["water_l"]) <= 0.05:
		return 0.0
	var jug: Dictionary = jugs[jug_key]
	var actual_ml := minf(maxf(ml, 0.0), float(jug["remaining_ml"]))
	if actual_ml <= 1e-6:
		return 0.0
	jug["remaining_ml"] = float(jug["remaining_ml"]) - actual_ml
	jug["dosed_ml"] = float(jug["dosed_ml"]) + actual_ml
	var vol_l := actual_ml * 0.001
	var ph_before := float(r["ph"])

	if jug_key == "part_a":
		for e in STOCK_PART_A:
			r["ions_mol"][e] = float(r["ions_mol"][e]) + float(STOCK_PART_A[e]) * vol_l
		r["nh4_mol"] = minf(float(r["ions_mol"]["N"]), float(r.get("nh4_mol", 0.0)) + STOCK_PART_A_NH4_MOLAR * vol_l)
		# Slight acidic salt hydrolysis
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) - actual_ml * 0.015
		r["unmixed_a_ml"] = float(r.get("unmixed_a_ml", 0.0)) + actual_ml
		r["last_dose_a_h"] = sim_hours
		_check_ab_precipitation(r)
	elif jug_key == "part_b":
		for e in STOCK_PART_B:
			r["ions_mol"][e] = float(r["ions_mol"][e]) + float(STOCK_PART_B[e]) * vol_l
		# KH2PO4 mildly acidifies toward pH ~6.1
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) - actual_ml * 0.015
		r["unmixed_b_ml"] = float(r.get("unmixed_b_ml", 0.0)) + actual_ml
		r["last_dose_b_h"] = sim_hours
		_check_ab_precipitation(r)
	elif jug_key == "ph_down":
		var mol_hno3 := STOCK_PH_DOWN_MOLAR * vol_l
		# Real stoichiometry: 1 mol HNO3 = 1 mol H+ (1000 meq) + 1 mol NO3-
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) - mol_hno3 * 1000.0
		r["ions_mol"]["N"] = float(r["ions_mol"]["N"]) + mol_hno3
		if is_manual:
			manual_ph_doses += 1
	elif jug_key == "ph_up":
		var mol_koh := STOCK_PH_UP_MOLAR * vol_l
		# Real stoichiometry: 1 mol KOH = 1 mol OH- (+1000 meq) + 1 mol K+
		r["alkalinity_meq"] = float(r["alkalinity_meq"]) + mol_koh * 1000.0
		r["ions_mol"]["K"] = float(r["ions_mol"]["K"]) + mol_koh
		if is_manual:
			manual_ph_doses += 1

	_recompute_solution_state(r)
	if is_manual and (jug_key == "ph_down" or jug_key == "ph_up"):
		if jug_key == "ph_up":
			var ph_after := float(r["ph"])
			if (ph_before < 5.45 and ph_after > ph_before) or (acid_cliff_observed and ph_after >= 5.50 and ph_after <= 6.20):
				manual_ph_up_recoveries += 1
		_append_sample_log(
			"titration",
			String(r["label"]),
			"Dosed %.1f mL %s" % [actual_ml, String(jug["name"])],
			-1.0,
			-1.0,
			-1.0,
			{"jug_key": jug_key, "dose_ml": actual_ml, "res_id": res_id}
		)
	if eval_protocols:
		_evaluate_protocols()
	return actual_ml


func set_pump_on(res_id: String, on: bool) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	if on and bool(r["pump_fault"]):
		return
	r["pump_on"] = on
	_recompute_instant_power()
	_evaluate_protocols()


func repair_pump(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["pump_fault"] = false
	r["pump_dry_h"] = 0.0
	r["pump_wear_h"] = 0.0


func trigger_pump_fault(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["pump_fault"] = true
	r["pump_on"] = false
	_recompute_instant_power()


func install_peristaltic(res_id: String, installed: bool) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["peristaltic_installed"] = installed
	if installed:
		var rules: Array = r.get("dosing_rules", [])
		if rules.is_empty():
			reset_starter_dosing_rules(res_id)
	else:
		r["peristaltic_enabled"] = false
		r["peristaltic_active_w"] = 0.0
		r["peristaltic_head_active"] = [false, false, false, false]
	_recompute_instant_power()
	_evaluate_protocols()


func reset_starter_dosing_rules(res_id: String) -> void:
	## Populate an explicit, editable starter rule template when mounting a peristaltic controller.
	## Part B includes a 6-minute stagger delay after Part A so circulating water dilutes Part A first.
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	r["dosing_rules"] = []
	var tec := float(r.get("peristaltic_target_ec", 1.20))
	var tph := float(r.get("peristaltic_target_ph", 5.80))
	add_dosing_rule(res_id, "ec", "<", maxf(0.40, tec - 0.05), "part_a", 15.0, 20.0, 0.0, true)
	add_dosing_rule(res_id, "ec", "<", maxf(0.40, tec - 0.05), "part_b", 15.0, 20.0, 6.0, true)
	add_dosing_rule(res_id, "ph", ">", minf(7.50, tph + 0.20), "ph_down", 2.0, 15.0, 0.0, true)
	add_dosing_rule(res_id, "ph", "<", maxf(4.20, tph - 0.30), "ph_up", 2.0, 15.0, 0.0, true)


func add_dosing_rule(res_id: String, metric: String, op: String, threshold: float, channel: String, dose_ml: float, cooldown_min: float, delay_min: float = 0.0, enabled: bool = true) -> String:
	if not reservoirs.has(res_id):
		return ""
	var m := metric.to_lower()
	if m != "ec" and m != "ph":
		m = "ec"
	var cmp := "<" if op == "<" else ">"
	var ch := channel.to_lower()
	if not (ch in ["part_a", "part_b", "ph_down", "ph_up"]):
		ch = "part_a"
	var thr := clampf(threshold, 0.10, 4.00) if m == "ec" else clampf(threshold, 3.50, 8.50)
	var rid := _gen_id("rule")
	var rule := {
		"id": rid,
		"enabled": enabled,
		"metric": m,
		"op": cmp,
		"threshold": thr,
		"channel": ch,
		"dose_ml": clampf(dose_ml, 0.5, 250.0),
		"cooldown_min": clampf(cooldown_min, 0.0, 720.0),
		"delay_min": clampf(delay_min, 0.0, 180.0),
		"last_fired_h": -999.0,
		"pending_since_h": -1.0,
		"fired_count": 0,
	}
	var rules: Array = reservoirs[res_id]["dosing_rules"]
	rules.append(rule)
	return rid


func update_dosing_rule(res_id: String, rule_id: String, patch: Dictionary) -> bool:
	if not reservoirs.has(res_id):
		return false
	var rules: Array = reservoirs[res_id].get("dosing_rules", [])
	for rule: Dictionary in rules:
		if String(rule.get("id", "")) == rule_id:
			if patch.has("enabled"):
				rule["enabled"] = bool(patch["enabled"])
			if patch.has("metric"):
				var m := String(patch["metric"]).to_lower()
				if m == "ec" or m == "ph":
					rule["metric"] = m
			if patch.has("op"):
				rule["op"] = "<" if String(patch["op"]) == "<" else ">"
			if patch.has("threshold"):
				var is_ec := String(rule["metric"]) == "ec"
				rule["threshold"] = clampf(float(patch["threshold"]), 0.10, 4.00) if is_ec else clampf(float(patch["threshold"]), 3.50, 8.50)
			if patch.has("channel"):
				var ch := String(patch["channel"]).to_lower()
				if ch in ["part_a", "part_b", "ph_down", "ph_up"]:
					rule["channel"] = ch
			if patch.has("dose_ml"):
				rule["dose_ml"] = clampf(float(patch["dose_ml"]), 0.5, 250.0)
			if patch.has("cooldown_min"):
				rule["cooldown_min"] = clampf(float(patch["cooldown_min"]), 0.0, 720.0)
			if patch.has("delay_min"):
				rule["delay_min"] = clampf(float(patch["delay_min"]), 0.0, 180.0)
			return true
	return false


func remove_dosing_rule(res_id: String, rule_id: String) -> bool:
	if not reservoirs.has(res_id):
		return false
	var rules: Array = reservoirs[res_id].get("dosing_rules", [])
	for i in range(rules.size()):
		if String((rules[i] as Dictionary).get("id", "")) == rule_id:
			rules.remove_at(i)
			return true
	return false


func clear_dosing_rules(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	reservoirs[res_id]["dosing_rules"] = []


func export_dosing_ruleset(res_id: String) -> Dictionary:
	## Export a reservoir's complete 4-head peristaltic dosing ruleset as a clean,
	## deep-copied, schema-versioned dictionary (excluding per-reservoir runtime timers).
	if not reservoirs.has(res_id):
		return {}
	var r: Dictionary = reservoirs[res_id]
	var src_rules: Array = r.get("dosing_rules", [])
	var out_rules: Array[Dictionary] = []
	for rule: Dictionary in src_rules:
		var m := String(rule.get("metric", "ec")).to_lower()
		if m != "ec" and m != "ph":
			m = "ec"
		var op := "<" if String(rule.get("op", "<")) == "<" else ">"
		var ch := String(rule.get("channel", "part_a")).to_lower()
		if not (ch in ["part_a", "part_b", "ph_down", "ph_up"]):
			ch = "part_a"
		var thr := float(rule.get("threshold", 1.15 if m == "ec" else 5.80))
		thr = clampf(thr, 0.10, 4.00) if m == "ec" else clampf(thr, 3.50, 8.50)
		out_rules.append({
			"metric": m,
			"op": op,
			"threshold": snappedf(thr, 0.001),
			"channel": ch,
			"dose_ml": snappedf(clampf(float(rule.get("dose_ml", 10.0)), 0.5, 250.0), 0.01),
			"cooldown_min": snappedf(clampf(float(rule.get("cooldown_min", 15.0)), 0.0, 720.0), 0.01),
			"delay_min": snappedf(clampf(float(rule.get("delay_min", 0.0)), 0.0, 180.0), 0.01),
			"enabled": bool(rule.get("enabled", true)),
		})
	return {
		"schema": DOSING_RULESET_SCHEMA,
		"version": DOSING_RULESET_VERSION,
		"rules": out_rules,
	}


func export_dosing_ruleset_json(res_id: String) -> String:
	var payload := export_dosing_ruleset(res_id)
	if payload.is_empty():
		return ""
	return JSON.stringify(payload)


func _is_valid_finite_number(v: Variant) -> bool:
	var t := typeof(v)
	if t != TYPE_INT and t != TYPE_FLOAT:
		return false
	var f := float(v)
	return not is_nan(f) and not is_inf(f)


func validate_dosing_ruleset_payload(payload: Variant) -> Dictionary:
	## Validate and normalize a JSON string or Dictionary into a deep-copied array of dosing rules.
	## Rejects malformed JSON, wrong schema/version, invalid enums, or non-numeric fields.
	var data: Dictionary = {}
	if typeof(payload) == TYPE_STRING:
		var raw := String(payload).strip_edges()
		if raw == "":
			return {"ok": false, "reason": "Clipboard is empty.", "rules": []}
		var json := JSON.new()
		if json.parse(raw) != OK or typeof(json.data) != TYPE_DICTIONARY:
			return {"ok": false, "reason": "Clipboard does not contain a valid dosing ruleset.", "rules": []}
		data = json.data
	elif typeof(payload) == TYPE_DICTIONARY:
		data = payload
	else:
		return {"ok": false, "reason": "Invalid dosing ruleset payload.", "rules": []}

	if String(data.get("schema", "")) != DOSING_RULESET_SCHEMA:
		return {"ok": false, "reason": "Clipboard JSON is not a dosing ruleset.", "rules": []}
	var ver_v: Variant = data.get("version", -1)
	if not _is_valid_finite_number(ver_v) or int(ver_v) != DOSING_RULESET_VERSION or float(ver_v) != float(DOSING_RULESET_VERSION):
		return {"ok": false, "reason": "Unsupported dosing ruleset version.", "rules": []}
	if not data.has("rules") or typeof(data["rules"]) != TYPE_ARRAY:
		return {"ok": false, "reason": "Dosing ruleset is missing a rules array.", "rules": []}

	var raw_rules: Array = data["rules"]
	if raw_rules.size() > DOSING_RULESET_MAX_RULES:
		return {"ok": false, "reason": "Dosing ruleset exceeds maximum of %d rules." % DOSING_RULESET_MAX_RULES, "rules": []}

	var normalized: Array[Dictionary] = []
	for idx in range(raw_rules.size()):
		var item: Variant = raw_rules[idx]
		if typeof(item) != TYPE_DICTIONARY:
			return {"ok": false, "reason": "Rule #%d is malformed." % (idx + 1), "rules": []}
		var d: Dictionary = item
		if typeof(d.get("metric", null)) != TYPE_STRING:
			return {"ok": false, "reason": "Rule #%d has invalid metric." % (idx + 1), "rules": []}
		var m := String(d["metric"]).to_lower()
		if m != "ec" and m != "ph":
			return {"ok": false, "reason": "Rule #%d metric must be 'ec' or 'ph'." % (idx + 1), "rules": []}

		if typeof(d.get("op", null)) != TYPE_STRING:
			return {"ok": false, "reason": "Rule #%d has invalid operator." % (idx + 1), "rules": []}
		var op := String(d["op"])
		if op != "<" and op != ">":
			return {"ok": false, "reason": "Rule #%d operator must be '<' or '>'." % (idx + 1), "rules": []}

		if typeof(d.get("channel", null)) != TYPE_STRING:
			return {"ok": false, "reason": "Rule #%d has invalid channel." % (idx + 1), "rules": []}
		var ch := String(d["channel"]).to_lower()
		if not (ch in ["part_a", "part_b", "ph_down", "ph_up"]):
			return {"ok": false, "reason": "Rule #%d has unknown dosing channel." % (idx + 1), "rules": []}

		if not _is_valid_finite_number(d.get("threshold", null)):
			return {"ok": false, "reason": "Rule #%d has invalid threshold." % (idx + 1), "rules": []}
		if not _is_valid_finite_number(d.get("dose_ml", null)):
			return {"ok": false, "reason": "Rule #%d has invalid dose_ml." % (idx + 1), "rules": []}
		if not _is_valid_finite_number(d.get("cooldown_min", null)):
			return {"ok": false, "reason": "Rule #%d has invalid cooldown_min." % (idx + 1), "rules": []}

		var delay_v: Variant = d.get("delay_min", 0.0)
		if not _is_valid_finite_number(delay_v):
			return {"ok": false, "reason": "Rule #%d has invalid delay_min." % (idx + 1), "rules": []}

		var enabled_v: Variant = d.get("enabled", true)
		if typeof(enabled_v) != TYPE_BOOL:
			return {"ok": false, "reason": "Rule #%d has invalid enabled flag." % (idx + 1), "rules": []}

		var thr := clampf(float(d["threshold"]), 0.10, 4.00) if m == "ec" else clampf(float(d["threshold"]), 3.50, 8.50)
		normalized.append({
			"metric": m,
			"op": op,
			"threshold": thr,
			"channel": ch,
			"dose_ml": clampf(float(d["dose_ml"]), 0.5, 250.0),
			"cooldown_min": clampf(float(d["cooldown_min"]), 0.0, 720.0),
			"delay_min": clampf(float(delay_v), 0.0, 180.0),
			"enabled": bool(enabled_v),
		})

	return {"ok": true, "version": DOSING_RULESET_VERSION, "rules": normalized}


func import_dosing_ruleset(res_id: String, payload: Variant) -> Dictionary:
	## Validate and replace a target reservoir's dosing ruleset from a JSON string or Dictionary.
	## Performs a full deep copy with fresh IDs and reset runtime timers; leaves jugs, probe state,
	## calibration, wear, and water chemistry completely untouched.
	if not reservoirs.has(res_id):
		return {"ok": false, "reason": "Target reservoir not found.", "count": 0}
	var check := validate_dosing_ruleset_payload(payload)
	if not bool(check.get("ok", false)):
		return {"ok": false, "reason": String(check.get("reason", "Invalid dosing ruleset.")), "count": 0}

	var validated_rules: Array = check["rules"]
	reservoirs[res_id]["dosing_rules"] = []
	for rule: Dictionary in validated_rules:
		add_dosing_rule(
			res_id,
			String(rule["metric"]),
			String(rule["op"]),
			float(rule["threshold"]),
			String(rule["channel"]),
			float(rule["dose_ml"]),
			float(rule["cooldown_min"]),
			float(rule["delay_min"]),
			bool(rule["enabled"])
		)
	return {"ok": true, "count": validated_rules.size()}


func copy_dosing_ruleset_to_session(res_id: String) -> Dictionary:
	## Copy a reservoir's complete ruleset into the in-session clipboard buffer and return JSON.
	if not reservoirs.has(res_id):
		return {"ok": false, "reason": "Source reservoir not found.", "count": 0, "json": ""}
	var payload := export_dosing_ruleset(res_id)
	var json_str := JSON.stringify(payload)
	has_copied_dosing_ruleset = true
	copied_dosing_ruleset_json = json_str
	var cnt: int = (payload["rules"] as Array).size()
	return {"ok": true, "count": cnt, "json": json_str}


func paste_dosing_ruleset_from_sources(res_id: String, external_clipboard_text: String = "") -> Dictionary:
	## Paste a ruleset into target reservoir, preferring valid JSON from the OS clipboard when
	## present and falling back cleanly to the in-session copied ruleset otherwise.
	if not reservoirs.has(res_id):
		return {"ok": false, "reason": "Target reservoir not found.", "count": 0, "source": ""}
	var ext_trimmed := external_clipboard_text.strip_edges()
	if ext_trimmed != "":
		var ext_check := validate_dosing_ruleset_payload(ext_trimmed)
		if bool(ext_check.get("ok", false)):
			var res := import_dosing_ruleset(res_id, ext_trimmed)
			res["source"] = "clipboard"
			return res
	if has_copied_dosing_ruleset and copied_dosing_ruleset_json != "":
		var ses_res := import_dosing_ruleset(res_id, copied_dosing_ruleset_json)
		ses_res["source"] = "session"
		return ses_res
	if ext_trimmed != "":
		var err_check := validate_dosing_ruleset_payload(ext_trimmed)
		return {"ok": false, "reason": String(err_check.get("reason", "Clipboard does not contain a valid dosing ruleset.")), "count": 0, "source": ""}
	return {"ok": false, "reason": "No copied dosing ruleset in clipboard.", "count": 0, "source": ""}


func set_peristaltic_poll_interval(res_id: String, minutes: float) -> void:
	if not reservoirs.has(res_id):
		return
	reservoirs[res_id]["peristaltic_poll_interval_min"] = clampf(minutes, 5.0, 180.0)


func set_peristaltic_enabled(res_id: String, enabled: bool) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	if not bool(r["peristaltic_installed"]):
		return
	var was_enabled := bool(r["peristaltic_enabled"])
	r["peristaltic_enabled"] = enabled
	if enabled and not was_enabled:
		r["peristaltic_last_poll_h"] = -999.0
	if not enabled:
		r["peristaltic_active_w"] = 0.0
		r["peristaltic_head_active"] = [false, false, false, false]
	_recompute_instant_power()
	_evaluate_protocols()


func configure_peristaltic(res_id: String, enabled: bool, target_ec: float, target_ph: float) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	if not bool(r["peristaltic_installed"]):
		return
	var was_enabled := bool(r["peristaltic_enabled"])
	r["peristaltic_enabled"] = enabled
	if enabled and not was_enabled:
		r["peristaltic_last_poll_h"] = -999.0
	r["peristaltic_target_ec"] = clampf(target_ec, 0.4, 2.4)
	r["peristaltic_target_ph"] = clampf(target_ph, 4.8, 7.0)
	if (r.get("dosing_rules", []) as Array).is_empty():
		reset_starter_dosing_rules(res_id)
	_recompute_instant_power()
	_evaluate_protocols()


func replace_peristaltic_tubes(res_id: String) -> void:
	if not reservoirs.has(res_id):
		return
	reservoirs[res_id]["peristaltic_tube_wear"] = 0.0


func get_handheld_measured_ec(true_ec: float) -> float:
	var factor := float(handheld_probe.get("ec_drift_factor", 1.0))
	return maxf(0.0, true_ec * factor)


func get_handheld_measured_ph(true_ph: float) -> float:
	var offset := float(handheld_probe.get("ph_drift", 0.0))
	return clampf(true_ph + offset, 0.0, 14.0)


func get_inline_measured_ec(r: Dictionary) -> float:
	var factor := float(r.get("inline_ec_drift_factor", 1.0))
	return maxf(0.0, float(r.get("ec_ds_m", 0.0)) * factor)


func get_inline_measured_ph(r: Dictionary) -> float:
	var offset := float(r.get("inline_ph_drift", 0.0))
	return clampf(float(r.get("ph", 7.0)) + offset, 0.0, 14.0)


func check_handheld_probe_in_buffers() -> Dictionary:
	## Dip the handheld probe into the physical Prep Bench reference buffer bottles
	## (pH 7.00, pH 4.01, EC 1.413 mS/cm) to observe calibration drift without magic numbers.
	var snap := {
		"ph_700_read": get_handheld_measured_ph(CAL_STD_PH_NEUTRAL),
		"ph_401_read": get_handheld_measured_ph(CAL_STD_PH_ACID),
		"ec_1413_read": get_handheld_measured_ec(CAL_STD_EC_DS_M),
		"clock": format_clock(),
	}
	handheld_probe["last_buffer_check"] = snap
	return snap


func calibrate_handheld_probe() -> Dictionary:
	## 2-point pH (7.00 / 4.01) + 1-point EC (1.413 mS/cm) calibration against Prep Bench standards.
	transit_probe_drift = false
	handheld_probe["ph_drift"] = 0.0
	handheld_probe["ec_drift_factor"] = 1.0
	handheld_probe["dips_since_cal"] = 0
	handheld_probe["hours_since_cal"] = 0.0
	handheld_probe["last_calibrated_clock"] = format_clock()
	handheld_calibrations_done += 1
	_append_sample_log(
		"calibration",
		"Prep Bench Calibration",
		"2-point pH (7.00 / 4.01) & EC (1.413 mS/cm) handheld probe calibration"
	)
	_evaluate_protocols()
	return check_handheld_probe_in_buffers()


func check_inline_probes_in_buffers(res_id: String) -> Dictionary:
	if not reservoirs.has(res_id):
		return {}
	var r: Dictionary = reservoirs[res_id]
	return {
		"ph_700_read": clampf(CAL_STD_PH_NEUTRAL + float(r.get("inline_ph_drift", 0.0)), 0.0, 14.0),
		"ph_401_read": clampf(CAL_STD_PH_ACID + float(r.get("inline_ph_drift", 0.0)), 0.0, 14.0),
		"ec_1413_read": maxf(0.0, CAL_STD_EC_DS_M * float(r.get("inline_ec_drift_factor", 1.0))),
		"clock": format_clock(),
	}


func calibrate_inline_probes(res_id: String) -> bool:
	if not reservoirs.has(res_id):
		return false
	var r: Dictionary = reservoirs[res_id]
	r["inline_ph_drift"] = 0.0
	r["inline_ec_drift_factor"] = 1.0
	r["inline_hours_since_cal"] = 0.0
	r["inline_last_cal_clock"] = format_clock()
	_append_sample_log(
		"calibration",
		String(r["label"]),
		"Inline 4-head controller pH/EC probes calibrated",
		-1.0,
		-1.0,
		-1.0,
		{"res_id": res_id}
	)
	return true


func set_cabin_climate(temp_c: float, rh: float, co2_ppm: float, airflow_m_s: float = -1.0) -> void:
	cabin_temp_c = clampf(temp_c, 12.0, 36.0)
	cabin_rh = clampf(rh, 0.20, 0.98)
	cabin_co2_ppm = clampf(co2_ppm, 250.0, 2500.0)
	if airflow_m_s >= 0.0:
		canopy_airflow_m_s = clampf(airflow_m_s, 0.05, 1.20)


func compute_vpd_kpa(temp_c: float = -999.0, rh: float = -1.0) -> float:
	var tc := cabin_temp_c if temp_c < -100.0 else temp_c
	var rhum := cabin_rh if rh < 0.0 else rh
	var es := 0.6108 * exp((17.27 * tc) / (tc + 237.3))
	return maxf(0.04, es * (1.0 - clampf(rhum, 0.10, 0.99)))


func refill_jug(jug_key: String) -> float:
	if not jugs.has(jug_key):
		return 0.0
	var j: Dictionary = jugs[jug_key]
	var cap := float(j["capacity_ml"])
	var added := maxf(0.0, cap - float(j["remaining_ml"]))
	j["remaining_ml"] = cap
	return added


func refill_all_jugs() -> void:
	for jk: String in jugs:
		refill_jug(jk)


func set_light_params(led_id: String, enabled: bool, height_m: float, dimmer_pct: float, photoperiod_h: float) -> void:
	if not lights.has(led_id):
		return
	var l: Dictionary = lights[led_id]
	l["enabled"] = enabled
	if not bool(l.get("fixed_height", false)):
		l["height_above_tray_m"] = clampf(height_m, 0.18, 0.65)
	l["dimmer_pct"] = clampf(dimmer_pct, 0.0, 100.0)
	l["photoperiod_h"] = clampf(photoperiod_h, 0.0, 24.0)
	invalidate_ppfd_cache()
	_recompute_instant_power()
	_evaluate_protocols()


func get_current_lmst_hour() -> float:
	if mars_clock_linked:
		return world_minutes_in_sol / 60.0
	return fposmod(9.0 + sim_hours, MARS_SOL_HOURS)


func set_light_schedule(led_id: String, start_hour_lmst: float, photoperiod_h: float = -1.0) -> void:
	## Align a grow-light rig's photoperiod start hour in Local Mean Solar Time (0..24 LMST).
	## Shifting start_hour_lmst to 8.0 aligns with Cal's 08:00-17:00 Daytime ROSA TOU ($106.63/kWh).
	if not lights.has(led_id):
		return
	var l: Dictionary = lights[led_id]
	var start_h := fposmod(start_hour_lmst, 24.0)
	l["start_hour_lmst"] = start_h
	l["phase_offset_h"] = 6.0 - start_h
	if photoperiod_h >= 0.0:
		l["photoperiod_h"] = clampf(photoperiod_h, 0.0, 24.0)
	_recompute_instant_power()


func apply_rosa_daytime_tou_schedule(photoperiod_h: float = 9.0) -> int:
	## Shift all enabled grow lights to Cal's clear-sky Daytime ROSA TOU window (start 08:00 LMST).
	var updated := 0
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		if bool(l.get("enabled", true)):
			set_light_schedule(led_id, 8.0, photoperiod_h)
			updated += 1
	return updated


func set_unit_tou_daytime(unit_id: String, enabled: bool) -> Dictionary:
	## Cal (H1 NOC) Daytime ROSA TOU Photoperiod Scheduling (-26.7% power cost: $106.63 vs $145.46/kWh).
	## Shifts the rack or DWC unit's grow lights strictly inside 08:00-17:00 LMST clear-sky solar surplus.
	if enabled and not earth_mode and economy != null and not economy.is_unlock_active("cal_tou_unlocked"):
		return {"ok": false, "error": "Unlock Cal's Daytime ROSA TOU schedule sheet in H1 B-01 NOC first."}
	var target_unit: Dictionary = {}
	var unit_kind := ""
	if racks.has(unit_id):
		target_unit = racks[unit_id]
		unit_kind = "rack"
	elif dwc_units.has(unit_id):
		target_unit = dwc_units[unit_id]
		unit_kind = "dwc"
	else:
		return {"ok": false, "error": "Unit '%s' not found (expected rack or DWC ID)." % unit_id}

	target_unit["tou_daytime_only"] = enabled
	var lights_updated := 0
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		var matches := (String(l.get("rack_id", "")) == unit_id) or (String(l.get("dwc_id", "")) == unit_id)
		if not matches:
			continue
		l["tou_daytime_only"] = enabled
		if enabled:
			if not l.has("prev_photoperiod_h"):
				l["prev_photoperiod_h"] = float(l.get("photoperiod_h", 16.0))
			if not l.has("prev_start_hour_lmst"):
				l["prev_start_hour_lmst"] = float(l.get("start_hour_lmst", 6.0))
			set_light_schedule(led_id, 8.0, minf(float(l.get("photoperiod_h", 16.0)), 9.0))
		else:
			var restore_start := float(l.get("prev_start_hour_lmst", 6.0))
			var restore_photo := float(l.get("prev_photoperiod_h", 16.0))
			set_light_schedule(led_id, restore_start, restore_photo)
		lights_updated += 1
	_recompute_instant_power()
	return {
		"ok": true,
		"unit_id": unit_id,
		"unit_kind": unit_kind,
		"tou_daytime_only": enabled,
		"lights_updated": lights_updated,
		"note": "Daytime ROSA TOU (08:00–17:00 LMST, $106.63/kWh) %s on %s." % ["ENABLED" if enabled else "DISABLED", String(target_unit.get("label", unit_id))],
	}


func set_reservoir_doser_v2(res_id: String, enabled: bool) -> Dictionary:
	## Ollie (H3 B-02) Phase-Aware 4-Head Peristaltic Doser v2.0 Firmware.
	## Auto-enforces gypsum mixing cooldown between Part A & Part B and adapts EC + A:B ratios by crop growth stage.
	if not reservoirs.has(res_id):
		return {"ok": false, "error": "Reservoir '%s' not found." % res_id}
	if enabled and not earth_mode and economy != null and not economy.is_unlock_active("ollie_doser_v2_unlocked"):
		return {"ok": false, "error": "Unlock Ollie's v2.0 Phase-Aware Doser Firmware in H3 B-02 first."}
	var r: Dictionary = reservoirs[res_id]
	if enabled and not bool(r.get("peristaltic_installed", false)):
		return {"ok": false, "error": "Install a 4-Head Peristaltic Controller on this vessel first."}
	r["doser_firmware_v2"] = enabled
	var prof := get_reservoir_v2_crop_profile(res_id)
	if enabled:
		r["doser_v2_active_phase"] = String(prof["phase_label"])
		r["peristaltic_target_ec"] = float(prof["target_ec"])
		r["peristaltic_target_ph"] = float(prof["target_ph"])
	else:
		r["doser_v2_active_phase"] = ""
	return {
		"ok": true,
		"res_id": res_id,
		"doser_firmware_v2": enabled,
		"profile": prof,
	}


func get_reservoir_v2_crop_profile(res_id: String) -> Dictionary:
	## Inspects living crops served by res_id and returns Ollie v2.0 stage-adaptive target EC, pH, and Part A/B dosing multipliers.
	var crop_counts := {"lettuce": 0, "tomato": 0, "potato": 0}
	var dominant_stage := "vegetative"
	var repro_votes := 0
	var total_living := 0
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		if String(ch.get("reservoir_id", "")) != res_id:
			continue
		for pid: String in ch.get("site_plants", []):
			if pid == "" or not plants.has(pid):
				continue
			var pl: Dictionary = plants[pid]
			if not bool(pl.get("alive", false)):
				continue
			total_living += 1
			var ck := String(pl.get("crop_key", "lettuce"))
			crop_counts[ck] = int(crop_counts.get(ck, 0)) + 1
			var stg := String(pl.get("stage", "vegetative"))
			if stg in ["flowering", "fruiting", "harvestable", "stolon", "tuberizing"]:
				repro_votes += 1
	var dom_crop := "lettuce"
	var best_n := -1
	for ck in ["tomato", "potato", "lettuce"]:
		var n := int(crop_counts.get(ck, 0))
		if n > best_n and n > 0:
			best_n = n
			dom_crop = ck
	var is_repro := total_living > 0 and repro_votes * 2 >= total_living
	if dom_crop == "tomato":
		if is_repro:
			dominant_stage = "fruiting"
			return {
				"crop_key": "tomato", "stage": dominant_stage, "phase_label": "Tomato Fruiting (High Ca / Anti-BER)",
				"target_ec": 2.15, "target_ph": 5.95, "acid_band": 6.20, "part_a_ratio": 1.30, "part_b_ratio": 1.05,
			}
		return {
			"crop_key": "tomato", "stage": "vegetative", "phase_label": "Tomato Vegetative",
			"target_ec": 1.75, "target_ph": 5.90, "acid_band": 6.15, "part_a_ratio": 1.05, "part_b_ratio": 1.00,
		}
	elif dom_crop == "potato":
		if is_repro:
			dominant_stage = "tuberizing"
			return {
				"crop_key": "potato", "stage": dominant_stage, "phase_label": "Potato Tuber Bulking (High K/P)",
				"target_ec": 2.05, "target_ph": 5.75, "acid_band": 6.00, "part_a_ratio": 0.85, "part_b_ratio": 1.30,
			}
		return {
			"crop_key": "potato", "stage": "vegetative", "phase_label": "Potato Vegetative",
			"target_ec": 1.60, "target_ph": 5.80, "acid_band": 6.05, "part_a_ratio": 1.00, "part_b_ratio": 1.05,
		}
	return {
		"crop_key": "lettuce", "stage": "vegetative", "phase_label": "Lettuce Vegetative (Balanced 1/2-Hoagland)",
		"target_ec": 1.25, "target_ph": 5.85, "acid_band": 6.05, "part_a_ratio": 1.00, "part_b_ratio": 1.00,
	}


# ==============================================================================
# KEIKO (H2 B-01) COMPOST MINERAL-TEA NUTRIENT RECOVERY
# ==============================================================================

func _resolve_unit_reservoir_id(unit_id: String) -> String:
	if reservoirs.has(unit_id):
		return unit_id
	if dwc_units.has(unit_id):
		return String(dwc_units[unit_id].get("reservoir_id", ""))
	if channels.has(unit_id):
		return String(channels[unit_id].get("reservoir_id", ""))
	if racks.has(unit_id):
		for rid: String in reservoirs:
			if String(reservoirs[rid].get("rack_id", "")) == unit_id:
				return rid
		for cid: String in channels:
			if String(channels[cid].get("rack_id", "")) == unit_id:
				var cr := String(channels[cid].get("reservoir_id", ""))
				if cr != "" and reservoirs.has(cr):
					return cr
	return ""


func compost_harvest_waste(unit_id: String = "") -> Dictionary:
	## Collect pruned stems, root mats, dead plants, and senescent foliage into Keiko's compost bin.
	if not earth_mode and economy != null and not economy.is_unlock_active("keiko_compost_unlocked"):
		return {"ok": false, "error": "Unlock Keiko's Compost Mineral-Tea Digester in H2 B-01 first."}
	var target_chs: Array[String] = []
	if unit_id == "":
		for cid: String in channels:
			target_chs.append(cid)
	elif racks.has(unit_id):
		target_chs = get_rack_channels(unit_id, -1)
	elif dwc_units.has(unit_id):
		target_chs.append(String(dwc_units[unit_id].get("channel_id", "")))
	elif channels.has(unit_id):
		target_chs.append(unit_id)
	else:
		return {"ok": false, "error": "Unit '%s' not found." % unit_id}

	var collected_kg := 0.0
	var cleared_dead := 0
	var living_trimmed := 0
	for cid in target_chs:
		if not channels.has(cid):
			continue
		var ch: Dictionary = channels[cid]
		for i in range(int(ch["site_count"])):
			var pid := String(ch["site_plants"][i])
			if pid == "" or not plants.has(pid):
				continue
			var pl: Dictionary = plants[pid]
			var alive := bool(pl.get("alive", false))
			var stg := String(pl.get("stage", ""))
			if not alive or stg == "senescent":
				var mass_kg := maxf(0.06, float(pl.get("dry_kg", 0.0)) + float(pl.get("tissue_water_kg", 0.0)))
				collected_kg += mass_kg
				clear_site(cid, i)
				cleared_dead += 1
			else:
				# Routine lower-leaf & root-mat pruning yields ~0.04 kg wet trim per mature living plant
				living_trimmed += 1
				collected_kg += 0.04

	# Also sweep Grade C biomass from cold storage when running lab-wide sweep
	if unit_id == "" and economy != null:
		for ck in ["lettuce", "tomato", "potato"]:
			var g_c := float((economy.inventory.get(ck, {}) as Dictionary).get("C", 0.0))
			if g_c > 0.001:
				economy.inventory[ck]["C"] = 0.0
				collected_kg += g_c

	if collected_kg <= 0.001:
		return {"ok": false, "collected_kg": 0.0, "compost_biomass_kg": compost_biomass_kg, "cleared_dead": 0, "error": "No compostable biomass or dead plants found on this unit."}

	compost_biomass_kg += collected_kg
	return {
		"ok": true,
		"collected_kg": collected_kg,
		"compost_biomass_kg": compost_biomass_kg,
		"cleared_dead": cleared_dead,
		"living_trimmed": living_trimmed,
		"note": "Collected %.2f kg organic waste into Keiko's compost bin (total %.2f kg)." % [collected_kg, compost_biomass_kg],
	}


func brew_compost_tea(biomass_kg: float = -1.0) -> Dictionary:
	## Aerobically mineralize accumulated compost biomass into concentrated Keiko Mineral Tea
	## (600 mL nutrient tea per 1.0 kg wet biomass) for dosing back into hydroponic sumps.
	if not earth_mode and economy != null and not economy.is_unlock_active("keiko_compost_unlocked"):
		return {"ok": false, "error": "Unlock Keiko's Compost Mineral-Tea Digester in H2 B-01 first."}
	var take_kg := compost_biomass_kg if biomass_kg < 0.0 else minf(maxf(biomass_kg, 0.0), compost_biomass_kg)
	if take_kg < 0.02:
		return {"ok": false, "error": "Need at least 0.02 kg of composted biomass to brew Mineral Tea (current %.2f kg)." % compost_biomass_kg}
	compost_biomass_kg = maxf(0.0, compost_biomass_kg - take_kg)
	var brewed_ml := take_kg * 600.0
	compost_tea_ml += brewed_ml
	_append_sample_log("compost_tea", "Keiko B-01 Digester", "Brewed %.0f mL Keiko Mineral Tea from %.2f kg biomass" % [brewed_ml, take_kg])
	return {
		"ok": true,
		"used_biomass_kg": take_kg,
		"brewed_ml": brewed_ml,
		"compost_tea_ml": compost_tea_ml,
		"compost_biomass_kg": compost_biomass_kg,
		"note": "Brewed %.0f mL Keiko Mineral Tea (stock: %.0f mL)." % [brewed_ml, compost_tea_ml],
	}


func dose_compost_tea(unit_id: String, ml: float) -> Dictionary:
	## Dose brewed Keiko Mineral Tea into a reservoir, rack sump, or DWC bucket — restoring
	## real bio-mineralized N, P, K, Ca, Mg, Fe, and B ions while trimming Earth Hoagland spend!
	if not earth_mode and economy != null and not economy.is_unlock_active("keiko_compost_unlocked"):
		return {"ok": false, "error": "Unlock Keiko's Compost Mineral-Tea Digester in H2 B-01 first."}
	var res_id := _resolve_unit_reservoir_id(unit_id)
	if res_id == "" or not reservoirs.has(res_id):
		return {"ok": false, "error": "No reservoir found for unit '%s'." % unit_id}
	var r: Dictionary = reservoirs[res_id]
	if float(r["water_l"]) <= 0.15:
		return {"ok": false, "error": "Fill reservoir with water before dosing Keiko Mineral Tea."}
	var req_ml := minf(maxf(ml, 0.0), compost_tea_ml)
	if req_ml <= 0.5:
		return {"ok": false, "error": "No brewed Keiko Mineral Tea available (brew compost waste first)."}

	compost_tea_ml = maxf(0.0, compost_tea_ml - req_ml)
	total_compost_tea_dosed_ml += req_ml
	var liters := req_ml / 1000.0
	# Balanced mineralized plant-ash / aerobic digestate molar concentrations (mol/L of concentrated tea)
	var tea_mol_per_l := {
		"N": 0.180,
		"P": 0.028,
		"K": 0.115,
		"Ca": 0.045,
		"Mg": 0.024,
		"Fe": 0.0012,
		"B": 0.0004,
	}
	var added_mmol := {}
	for e in ELEMENTS:
		var dmol := float(tea_mol_per_l.get(e, 0.0)) * liters
		r["ions_mol"][e] = float(r["ions_mol"][e]) + dmol
		added_mmol[e] = dmol * 1000.0
	# Gentle chelated tea adds tiny fraction of ammonium (~8% of N) and negligible gypsum risk
	r["nh4_mol"] = float(r.get("nh4_mol", 0.0)) + float(tea_mol_per_l["N"]) * liters * 0.08
	r["water_l"] = minf(float(r["capacity_l"]), float(r["water_l"]) + liters)
	_recompute_solution_state(r)
	_append_sample_log("compost_tea", String(r["label"]), "Dosed %.0f mL Keiko Mineral Tea -> EC %.2f dS/m, pH %.2f" % [req_ml, float(r["ec_ds_m"]), float(r["ph"])], float(r["ec_ds_m"]), float(r["ph"]), float(r["temp_c"]))
	return {
		"ok": true,
		"res_id": res_id,
		"dosed_ml": req_ml,
		"compost_tea_ml": compost_tea_ml,
		"ec_ds_m": float(r["ec_ds_m"]),
		"ph": float(r["ph"]),
		"ions_added_mmol": added_mmol,
		"note": "Dosed %.0f mL Keiko Mineral Tea into %s (EC %.2f dS/m)." % [req_ml, String(r["label"]), float(r["ec_ds_m"])],
	}


func _normalize_crop_key(crop_key: String) -> String:
	var k := crop_key.strip_edges().to_lower()
	if CROP_SPECS.has(k):
		return k
	if k.find("tomato") >= 0:
		return "tomato"
	if k.find("potato") >= 0:
		return "potato"
	return "lettuce"


func _tier_has_any_plants(rack_id: String, tier_idx: int) -> bool:
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		if bool(ch.get("is_dwc", false)):
			continue
		if String(ch.get("rack_id", "")) != rack_id or int(ch.get("tier_idx", 0)) != tier_idx:
			continue
		for pid: String in ch["site_plants"]:
			if pid != "" and plants.has(pid):
				return true
	return false


func _set_tier_note_if_needed(rack_id: String, tier_idx: int, crop_key: String, note_side: int = 1, was_empty: bool = false) -> void:
	if not racks.has(rack_id):
		return
	var rk: Dictionary = racks[rack_id]
	var notes: Dictionary = rk.get("tier_notes", {})
	var side := -1 if note_side < 0 else 1
	if was_empty or not notes.has(tier_idx) or (notes[tier_idx] as Dictionary).is_empty():
		notes[tier_idx] = {
			"started_sol": get_current_sol(),
			"started_date": format_short_date(),
			"crop_key": _normalize_crop_key(crop_key),
			"side": side,
		}
		rk["tier_notes"] = notes


func _refresh_rack_tier_note(rack_id: String, tier_idx: int) -> void:
	if not racks.has(rack_id):
		return
	var rk: Dictionary = racks[rack_id]
	var notes: Dictionary = rk.get("tier_notes", {})
	if not _tier_has_any_plants(rack_id, tier_idx):
		notes.erase(tier_idx)
		rk["tier_notes"] = notes


func _refresh_dwc_started_meta(dwc_id: String) -> void:
	if not dwc_units.has(dwc_id):
		return
	var u: Dictionary = dwc_units[dwc_id]
	var ch_id := String(u.get("channel_id", ""))
	if ch_id == "" or not channels.has(ch_id):
		u["started_sol"] = 0
		u["started_date"] = ""
		u["crop_key"] = ""
		return
	var ch: Dictionary = channels[ch_id]
	var earliest_sol := 0
	var earliest_date := ""
	var earliest_crop := ""
	var earliest_age := -1.0
	for pid: String in ch["site_plants"]:
		if pid != "" and plants.has(pid):
			var pl: Dictionary = plants[pid]
			var age := float(pl.get("age_h", 0.0))
			if earliest_sol == 0 or age > earliest_age:
				earliest_age = age
				earliest_sol = int(pl.get("planted_sol", get_current_sol()))
				earliest_date = String(pl.get("planted_date", format_short_date()))
				earliest_crop = String(pl.get("crop_key", "lettuce"))
	if earliest_sol == 0:
		u["started_sol"] = 0
		u["started_date"] = ""
		u["crop_key"] = ""
	else:
		if int(u.get("started_sol", 0)) <= 0:
			u["started_sol"] = earliest_sol
			u["started_date"] = earliest_date
		u["crop_key"] = earliest_crop


func seed_site(ch_id: String, site_idx: int, crop_key: String = "lettuce", note_side: int = 1) -> String:
	if not channels.has(ch_id):
		return ""
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return ""
	if String(ch["site_plants"][site_idx]) != "":
		return ""
	var is_dwc_c := bool(ch.get("is_dwc", false))
	var rack_id := String(ch.get("rack_id", ""))
	var tier_idx := int(ch.get("tier_idx", 0))
	var dwc_id := String(ch.get("dwc_id", ""))
	var tier_was_empty := (not is_dwc_c and rack_id != "" and not _tier_has_any_plants(rack_id, tier_idx))
	var dwc_was_empty := false
	if is_dwc_c and dwc_id != "" and dwc_units.has(dwc_id):
		dwc_was_empty = int(dwc_units[dwc_id].get("started_sol", 0)) <= 0

	var ck := _normalize_crop_key(crop_key)
	var spec: Dictionary = CROP_SPECS[ck]
	var pid := _gen_id("plt")
	var init_dry_kg := float(spec["init_dry_kg"])
	var res_mol := {}
	for e in ELEMENTS:
		res_mol[e] = init_dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e])
	var leaf_f := 0.86 if ck == "lettuce" else (0.58 if ck == "tomato" else 0.50)
	var root_f := 0.10 if ck == "lettuce" else (0.20 if ck == "tomato" else 0.16)
	var stem_f := 0.04 if ck == "lettuce" else (0.22 if ck == "tomato" else 0.34)
	var cur_sol := get_current_sol()
	var cur_date := format_short_date()
	var p_vseed := _sim_hash_int("%s_%s_%d" % [ch_id, pid, site_idx], 17)
	var p_germ_off := lerpf(-8.5, 10.0, _sim_hash01(pid, 31))
	plants[pid] = {
		"id": pid,
		"channel_id": ch_id,
		"site_idx": site_idx,
		"crop_key": ck,
		"cultivar": String(spec["cultivar"]),
		"alive": true,
		"age_h": 0.0,
		"germ_offset_h": p_germ_off,
		"germ_progress": 0.0,
		"visual_seed": p_vseed,
		"height_scale": lerpf(0.88, 1.14, _sim_hash01(pid, 37)),
		"yaw_rad": _sim_hash01(pid, 41) * TAU,
		"tilt_deg": lerpf(2.0, 8.0, _sim_hash01(pid, 43)),
		"leaf_spread": lerpf(0.86, 1.16, _sim_hash01(pid, 47)),
		"flush_age_h": 0.0,         # Hours elapsed in current tomato fruiting flush
		"harvest_count": 0,         # Number of completed harvest flushes (multi-harvest tomatoes up to 4)
		"total_harvested_g": 0.0,   # Cumulative fresh yield harvested from this plant (g)
		"gdd_c_h": 0.0,             # thermal time degree-hours above 4 C base
		"dli_24h": 0.0,             # rolling 24h Daily Light Integral (mol/m2/d)
		"stage": "germinating",
		"dry_kg": init_dry_kg,
		"leaf_frac": leaf_f,
		"root_frac": root_f,
		"stem_frac": stem_f,
		"tissue_water_kg": init_dry_kg * float(spec["turgor_water"]),
		"fruit_dry_kg": 0.0,        # Dwarf tomato fruit biomass (kg dry)
		"fruit_fresh_g": 0.0,       # Dwarf tomato edible fruit mass (g fresh)
		"tuber_dry_kg": 0.0,        # Norland potato tuber biomass (kg dry)
		"tuber_fresh_g": 0.0,       # Norland potato edible tuber mass (g fresh)
		"blossom_end_rot": 0.0,     # 0..1 Tomato immobile Ca xylem fruit necrosis
		"tuber_submersion": 0.0,    # 0..1 Potato tuber-zone waterlogging fraction
		"tuber_rot": 0.0,           # 0..1 Potato lenticel hypertrophy & anaerobic soft rot
		"nft_root_clog": 0.0,       # 0..1 Large fruiting/tuber root ball choking narrow 110mm NFT gully
		"nutrients_mol": res_mol,
		"chlorosis": 0.0,           # 0..1 combined summary (max of old/new chlorosis)
		"old_leaf_chlorosis": 0.0,  # 0..1 mobile N uniform outer-leaf yellowing
		"mg_interveinal": 0.0,      # 0..1 mobile Mg older-leaf interveinal yellowing
		"marginal_scorch": 0.0,     # 0..1 mobile K older-leaf brown margin scorch
		"purple_tint": 0.0,         # 0..1 mobile P stunted dark/purplish outer leaves
		"new_leaf_chlorosis": 0.0,  # 0..1 immobile Fe inner young-leaf yellowing (high pH lockout)
		"tipburn": 0.0,             # 0..1 immobile Ca inner-heart necrotic brown leaf tips (low VPD/airflow/Ca)
		"ec_claw": 0.0,             # 0..1 high-EC osmotic dark cupped/clawed foliage
		"root_rot": 0.0,            # 0..1 Pythium root browning/slime (0=white, 0.3=tan, 0.6+=dark brown slimy)
		"wilt": 0.0,                # 0..1 turgor loss (dry film, hypoxia, or Pythium root rot)
		"damage": 0.0,              # 0..1 permanent necrosis
		"last_ppfd": 0.0,
		"last_transp_l_h": 0.0,
		"limiting_factor": "germinating",
		"planted_clock": format_clock(),
		"planted_sol": cur_sol,
		"planted_date": cur_date,
		"plug_material": "earth",
		"plug_certified": true,
	}
	ch["site_plants"][site_idx] = pid
	if is_dwc_c and dwc_id != "" and dwc_units.has(dwc_id):
		if dwc_was_empty:
			dwc_units[dwc_id]["started_sol"] = cur_sol
			dwc_units[dwc_id]["started_date"] = cur_date
			dwc_units[dwc_id]["crop_key"] = ck
		else:
			_refresh_dwc_started_meta(dwc_id)
	elif rack_id != "":
		_set_tier_note_if_needed(rack_id, tier_idx, ck, note_side, tier_was_empty)
	if economy != null and not earth_mode:
		economy.notify_seed_sown()
	_evaluate_protocols()
	return pid


func seed_dwc_site(dwc_id: String, site_idx: int, crop_key: String) -> Dictionary:
	## Plant directly into a DWC bucket basket:
	## - "potato": plants a certified Norland seed-potato eye directly into the dry upper tuber basket (no rockwool needed).
	## - "tomato" / "lettuce": uses a rooted plug from any germination tray if available, else consumes 1 sterile rockwool plug directly.
	if not dwc_units.has(dwc_id):
		return {"ok": false, "reason": "DWC unit not found."}
	var u: Dictionary = dwc_units[dwc_id]
	var ch_id := String(u["channel_id"])
	if not channels.has(ch_id):
		return {"ok": false, "reason": "DWC planting collar not found."}
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return {"ok": false, "reason": "Invalid DWC site index."}
	if String(ch["site_plants"][site_idx]) != "":
		return {"ok": false, "reason": "DWC basket is already occupied."}
	var ck := _normalize_crop_key(crop_key)
	var source_note := ""
	var plug_mat := "earth"
	var plug_cert := true
	if ck == "potato":
		source_note = "Planted Norland seed tuber in upper air-gap basket."
	else:
		# Prefer matching rooted plug from germination tray if one exists; otherwise direct-sow with a sterile plug
		var plug := take_rooted_plug_from_bath("", ck)
		if bool(plug.get("ok", false)):
			plug_mat = String(plug.get("plug_material", "earth"))
			plug_cert = bool(plug.get("plug_certified", true))
			source_note = "Transplanted rooted %s plug from %s." % [CROP_SPECS[ck]["short_name"], String(plug["bath_label"])]
		else:
			var used_plug := _consume_sterile_plug()
			if not bool(used_plug.get("ok", false)):
				return {"ok": false, "reason": "No sterile rockwool plugs left — open a reserve pack or autoclave used plugs."}
			plug_mat = String(used_plug.get("plug_material", "earth"))
			plug_cert = bool(used_plug.get("plug_certified", true))
			source_note = "Direct-seeded %s in sterile %s net cup." % [CROP_SPECS[ck]["short_name"], "Martian basalt wool" if plug_mat == "basalt" else "basalt rockwool"]
	var pid := seed_site(ch_id, site_idx, ck)
	if pid != "" and plants.has(pid):
		plants[pid]["plug_material"] = plug_mat
		plants[pid]["plug_certified"] = plug_cert
	return {"ok": pid != "", "plant_id": pid, "crop_key": ck, "plug_material": plug_mat, "note": source_note}


func seed_all_empty(ch_id: String, crop_key: String = "lettuce") -> int:
	if not channels.has(ch_id):
		return 0
	var ch: Dictionary = channels[ch_id]
	var count := 0
	for i in range(int(ch["site_count"])):
		if String(ch["site_plants"][i]) == "":
			if seed_site(ch_id, i, crop_key) != "":
				count += 1
	return count


func harvest_site(ch_id: String, site_idx: int) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false}
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return {"ok": false}
	var pid := String(ch["site_plants"][site_idx])
	if pid == "" or not plants.has(pid):
		return {"ok": false}
	var p: Dictionary = plants[pid]
	var ck := String(p.get("crop_key", "lettuce"))
	var alive := bool(p["alive"])
	var dry_g := float(p["dry_kg"]) * 1000.0
	var edible_fresh_g := 0.0
	var quality_note := ""
	if ck == "tomato":
		var fruit_g := float(p.get("fruit_fresh_g", 0.0))
		var ber := float(p.get("blossom_end_rot", 0.0))
		dry_g = float(p.get("fruit_dry_kg", 0.0)) * 1000.0
		edible_fresh_g = fruit_g * clampf(1.0 - ber * 0.75 - float(p["damage"]) * 0.5, 0.0, 1.0) if alive else 0.0
		if ber >= 0.25:
			quality_note = "Blossom-End Rot cut usable tomato yield."
	elif ck == "potato":
		var tuber_g := float(p.get("tuber_fresh_g", 0.0))
		var trot := float(p.get("tuber_rot", 0.0))
		dry_g = float(p.get("tuber_dry_kg", 0.0)) * 1000.0
		edible_fresh_g = tuber_g * clampf(1.0 - trot * 0.90 - float(p["damage"]) * 0.4, 0.0, 1.0) if alive else 0.0
		if trot >= 0.20:
			quality_note = "Submerged tuber soft rot severely degraded harvestable potatoes."
	else:
		var fresh_g := (float(p["dry_kg"]) + float(p["tissue_water_kg"])) * 1000.0
		edible_fresh_g = fresh_g * (1.0 - float(p["damage"]) * 0.7) if alive else 0.0

	var hc_before := int(p.get("harvest_count", 0))
	var is_multi_tomato_pick := (ck == "tomato" and alive and edible_fresh_g >= 5.0 and hc_before < TOMATO_MAX_FLUSHES and String(p.get("stage", "")) != "senescent")

	var grade_info := MartianEconomyScript.compute_plant_grade(p)
	if alive and edible_fresh_g >= 5.0:
		total_harvest_fresh_g += edible_fresh_g
		total_harvest_dry_g += dry_g
		total_harvest_count += 1
		harvest_by_crop[ck] = float(harvest_by_crop.get(ck, 0.0)) + edible_fresh_g
		p["harvest_count"] = hc_before + 1
		p["total_harvested_g"] = float(p.get("total_harvested_g", 0.0)) + edible_fresh_g
		if economy != null and not earth_mode:
			grade_info = economy.record_harvest_yield(ck, edible_fresh_g, p)
			if economy.is_unlock_active("keiko_compost_unlocked"):
				# Retain ~18% inedible roots & outer stem trim for Keiko's mineral-tea digester
				compost_biomass_kg += (edible_fresh_g / 1000.0) * 0.18
	var harvest_grade := String(grade_info.get("grade", "B"))
	var harvest_health := float(grade_info.get("health", 0.8))
	var harvest_grade_reason := String(grade_info.get("reason", ""))

	if alive and (edible_fresh_g >= 5.0 or ck != "tomato"):
		var cult := String(p.get("cultivar", CROP_SPECS.get(ck, {}).get("cultivar", ck)))
		var flush_tag := (" [Flush %d/%d]" % [int(p["harvest_count"]), TOMATO_MAX_FLUSHES]) if is_multi_tomato_pick else ""
		var q_suffix := (" · " + quality_note) if quality_note != "" else ""
		_append_sample_log(
			"harvest",
			String(ch["label"]),
			"%s%s [Grade %s] — %.1f g fresh (%.2f g dry)%s" % [cult, flush_tag, harvest_grade, edible_fresh_g, dry_g, q_suffix],
			-1.0,
			-1.0,
			-1.0,
			{
				"crop_key": ck,
				"cultivar": cult,
				"fresh_g": edible_fresh_g,
				"dry_g": dry_g,
				"grade": harvest_grade,
				"grade_health": harvest_health,
				"grade_reason": harvest_grade_reason,
				"quality_note": quality_note,
				"harvest_count": int(p.get("harvest_count", 0)),
			}
		)

	# Multi-harvest Red Robin Dwarf Tomato: pick cherry fruit while keeping bush alive for up to 4 flushes!
	if is_multi_tomato_pick:
		var hc_now := int(p["harvest_count"])
		var picked_fruit_dry := float(p.get("fruit_dry_kg", 0.0))
		p["dry_kg"] = maxf(0.010, float(p["dry_kg"]) - picked_fruit_dry)
		var spec_t: Dictionary = CROP_SPECS["tomato"]
		p["tissue_water_kg"] = minf(float(p["tissue_water_kg"]), float(p["dry_kg"]) * float(spec_t["turgor_water"]))
		p["fruit_dry_kg"] = 0.0
		p["fruit_fresh_g"] = 0.0
		p["blossom_end_rot"] = 0.0
		p["flush_age_h"] = 0.0
		if hc_now >= TOMATO_MAX_FLUSHES:
			p["stage"] = "senescent"
		else:
			p["stage"] = "flowering"
		_evaluate_protocols()
		return {
			"ok": true,
			"crop_key": ck,
			"fresh_g": edible_fresh_g,
			"dry_g": dry_g,
			"grade": harvest_grade,
			"grade_health": harvest_health,
			"grade_reason": harvest_grade_reason,
			"alive": true,
			"kept_alive": true,
			"harvest_count": hc_now,
			"max_flushes": TOMATO_MAX_FLUSHES,
			"stage": String(p["stage"]),
			"used_plug_recovered": false,
			"quality_note": quality_note,
		}

	# Destructive harvest (Lettuce / Potato) or pulling dead / spent / zero-fruit plant
	ch["site_plants"][site_idx] = ""
	plants.erase(pid)
	var recovered_plug := bool(CROP_SPECS.get(ck, {}).get("uses_plug", true))
	if recovered_plug:
		used_rockwool_plugs += 1
	if bool(ch.get("is_dwc", false)):
		_refresh_dwc_started_meta(String(ch.get("dwc_id", "")))
	else:
		_refresh_rack_tier_note(String(ch.get("rack_id", "")), int(ch.get("tier_idx", 0)))
	_evaluate_protocols()
	return {
		"ok": true,
		"crop_key": ck,
		"fresh_g": edible_fresh_g,
		"dry_g": dry_g,
		"grade": harvest_grade,
		"grade_health": harvest_health,
		"grade_reason": harvest_grade_reason,
		"alive": alive,
		"kept_alive": false,
		"harvest_count": int(p.get("harvest_count", 0)),
		"used_plug_recovered": recovered_plug,
		"quality_note": quality_note,
	}


func harvest_plant(plant_id: String) -> Dictionary:
	if not plants.has(plant_id):
		return {"ok": false}
	var p: Dictionary = plants[plant_id]
	return harvest_site(String(p["channel_id"]), int(p["site_idx"]))


func clear_site(ch_id: String, site_idx: int) -> Dictionary:
	## Pull and remove any plant (living, senescent, or dead) from a site, recycling its rockwool plug
	## and clearing tier / DWC sticky-note metadata when the shelf or vessel becomes empty.
	if not channels.has(ch_id):
		return {"ok": false, "reason": "Channel not found."}
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return {"ok": false, "reason": "Invalid site index."}
	var pid := String(ch["site_plants"][site_idx])
	if pid == "" or not plants.has(pid):
		return {"ok": false, "reason": "Site is already empty."}
	var p: Dictionary = plants[pid]
	var ck := String(p.get("crop_key", "lettuce"))
	var was_alive := bool(p.get("alive", false))
	ch["site_plants"][site_idx] = ""
	plants.erase(pid)
	var recovered_plug := bool(CROP_SPECS.get(ck, {}).get("uses_plug", true))
	if recovered_plug:
		used_rockwool_plugs += 1
	if bool(ch.get("is_dwc", false)):
		_refresh_dwc_started_meta(String(ch.get("dwc_id", "")))
	else:
		_refresh_rack_tier_note(String(ch.get("rack_id", "")), int(ch.get("tier_idx", 0)))
	_evaluate_protocols()
	return {
		"ok": true,
		"crop_key": ck,
		"was_alive": was_alive,
		"used_plug_recovered": recovered_plug,
	}


func clear_plant(plant_id: String) -> Dictionary:
	if not plants.has(plant_id):
		return {"ok": false, "reason": "Plant not found."}
	var p: Dictionary = plants[plant_id]
	return clear_site(String(p["channel_id"]), int(p["site_idx"]))


func harvest_channel_mature(ch_id: String) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false, "harvested_count": 0, "total_fresh_g": 0.0, "by_crop": {}, "note": "Channel not found."}
	var ch: Dictionary = channels[ch_id]
	var count := 0
	var total_g := 0.0
	var by_crop := {}
	for i in range(int(ch["site_count"])):
		var pid := String(ch["site_plants"][i])
		if pid == "" or not plants.has(pid):
			continue
		var pl: Dictionary = plants[pid]
		if bool(pl["alive"]) and String(pl.get("stage", "")) == "harvestable":
			var res := harvest_site(ch_id, i)
			if bool(res.get("ok", false)):
				count += 1
				var fg := float(res.get("fresh_g", 0.0))
				var ck := String(res.get("crop_key", "lettuce"))
				total_g += fg
				by_crop[ck] = float(by_crop.get(ck, 0.0)) + fg
	if count == 0:
		return {"ok": false, "harvested_count": 0, "total_fresh_g": 0.0, "by_crop": {}, "note": "No harvest-ready plants in this channel."}
	return {
		"ok": true,
		"harvested_count": count,
		"total_fresh_g": total_g,
		"by_crop": by_crop,
		"note": "Harvested %d plant%s (%.1f g fresh)." % [count, "s" if count != 1 else "", total_g],
	}


func harvest_dwc_unit(dwc_id: String) -> Dictionary:
	if not dwc_units.has(dwc_id):
		return {"ok": false, "harvested_count": 0, "total_fresh_g": 0.0, "by_crop": {}, "note": "DWC unit not found."}
	return harvest_channel_mature(String(dwc_units[dwc_id]["channel_id"]))


func clear_dwc_unit(dwc_id: String) -> Dictionary:
	if not dwc_units.has(dwc_id):
		return {"ok": false, "cleared_count": 0, "note": "DWC unit not found."}
	var ch_id := String(dwc_units[dwc_id]["channel_id"])
	if not channels.has(ch_id):
		return {"ok": false, "cleared_count": 0, "note": "DWC planting collar not found."}
	var ch: Dictionary = channels[ch_id]
	var cleared := 0
	for i in range(int(ch["site_count"])):
		if String(ch["site_plants"][i]) != "":
			if bool(clear_site(ch_id, i).get("ok", false)):
				cleared += 1
	return {
		"ok": cleared > 0,
		"cleared_count": cleared,
		"note": ("Cleared %d site%s." % [cleared, "s" if cleared != 1 else ""]) if cleared > 0 else "DWC unit is already empty.",
	}


# ==============================================================================
# UNIFIED RACK / SHELF BULK OPERATIONS (ALL 3 HEX CHANNELS AS ONE UNIT)
# ==============================================================================

func get_rack_channels(rack_id: String, tier_idx: int = -1) -> Array[String]:
	## Return all NFT channel IDs belonging to rack_id (filtered by tier_idx when tier_idx >= 0),
	## ordered cleanly by tier ascending then lane ascending (Rear, Center, Front).
	var entries: Array[Dictionary] = []
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		if bool(ch.get("is_dwc", false)):
			continue
		if String(ch.get("rack_id", "")) != rack_id:
			continue
		var ti := int(ch.get("tier_idx", 0))
		if tier_idx >= 0 and ti != tier_idx:
			continue
		entries.append({"id": ch_id, "tier": ti, "lane": int(ch.get("lane_idx", 0))})
	entries.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if int(a["tier"]) != int(b["tier"]):
			return int(a["tier"]) < int(b["tier"])
		if int(a["lane"]) != int(b["lane"]):
			return int(a["lane"]) < int(b["lane"])
		return String(a["id"]) < String(b["id"])
	)
	var out: Array[String] = []
	for e in entries:
		out.append(String(e["id"]))
	return out


func get_rack_crop_summary(rack_id: String, tier_idx: int = -1) -> Dictionary:
	## Aggregate occupancy, health, maturity, crop counts & sticky-note metadata across all 3 hex lanes
	## of a tier (or across all tiers of a rack when tier_idx == -1).
	var ch_ids := get_rack_channels(rack_id, tier_idx)
	var total_sites := 0
	var occupied := 0
	var living := 0
	var dead := 0
	var mature := 0
	var senescent := 0
	var crops := {}
	for cid in ch_ids:
		var ch: Dictionary = channels[cid]
		total_sites += int(ch["site_count"])
		for pid: String in ch["site_plants"]:
			if pid != "" and plants.has(pid):
				occupied += 1
				var pl: Dictionary = plants[pid]
				var ck := String(pl.get("crop_key", "lettuce"))
				crops[ck] = int(crops.get(ck, 0)) + 1
				if bool(pl["alive"]):
					living += 1
					var st := String(pl.get("stage", ""))
					if st == "harvestable":
						mature += 1
					elif st == "senescent":
						senescent += 1
				else:
					dead += 1
	var started_sol := 0
	var started_date := ""
	var note_side := 1
	if racks.has(rack_id):
		var notes: Dictionary = racks[rack_id].get("tier_notes", {})
		if tier_idx >= 0:
			var tn: Dictionary = notes.get(tier_idx, {})
			if not tn.is_empty():
				started_sol = int(tn.get("started_sol", 0))
				started_date = String(tn.get("started_date", ""))
				note_side = int(tn.get("side", 1))
		else:
			var keys := notes.keys()
			keys.sort()
			for tk in keys:
				var tn: Dictionary = notes[tk]
				if tn.is_empty():
					continue
				var s_sol := int(tn.get("started_sol", 0))
				if s_sol > 0 and (started_sol == 0 or s_sol < started_sol):
					started_sol = s_sol
					started_date = String(tn.get("started_date", ""))
					note_side = int(tn.get("side", 1))
	return {
		"total_sites": total_sites,
		"occupied": occupied,
		"empty": maxi(0, total_sites - occupied),
		"living": living,
		"dead": dead,
		"mature": mature,
		"senescent": senescent,
		"crops": crops,
		"started_sol": started_sol,
		"started_date": started_date,
		"note_side": note_side,
	}


func transplant_rack_from_bath(rack_id: String, bath_id: String = "", tier_idx: int = -1, crop_filter: String = "", note_side: int = 1) -> Dictionary:
	## Fill empty sites across all 3 hex channels of a tier (or all tiers of a rack when tier_idx == -1)
	## from ready rooted seedlings in bath_id (or automatically scanning all ready trays when bath_id == "").
	## Records tier sticky-note metadata (started_sol, started_date, crop_key, side) whenever a previously empty tier receives plants.
	if not racks.has(rack_id):
		return {"ok": false, "transplanted": 0, "note": "Rack not found."}
	var ch_ids := get_rack_channels(rack_id, tier_idx)
	if ch_ids.is_empty():
		return {"ok": false, "transplanted": 0, "note": "No NFT channels installed on this rack/tier."}
	var req_crop := _normalize_crop_key(crop_filter) if crop_filter.strip_edges() != "" else ""
	var empty_sites := 0
	var moved := 0
	for cid in ch_ids:
		var ch: Dictionary = channels[cid]
		for i in range(int(ch["site_count"])):
			if String(ch["site_plants"][i]) != "":
				continue
			empty_sites += 1
			var plug := take_rooted_plug_from_bath(bath_id, req_crop)
			if not bool(plug.get("ok", false)):
				break
			var ck := String(plug.get("crop_key", "lettuce"))
			if seed_site(cid, i, ck, note_side) != "":
				moved += 1
	if moved == 0:
		if empty_sites == 0:
			return {"ok": false, "transplanted": 0, "note": "All planting sites on this shelf are already occupied."}
		return {"ok": false, "transplanted": 0, "note": "No rooted seedlings ready in placed Mini-DWC Germination Trays."}
	return {
		"ok": true,
		"transplanted": moved,
		"note": "Transplanted %d rooted seedling%s across rack." % [moved, "s" if moved != 1 else ""],
	}


func harvest_rack_mature(rack_id: String, tier_idx: int = -1) -> Dictionary:
	## Harvest ALL harvest-ready plants across all 3 hex channels on a tier (or across the entire rack when tier_idx == -1) in one call.
	## Respects multi-harvest tomatoes and clears tier sticky-note metadata when a tier becomes empty.
	if not racks.has(rack_id):
		return {"ok": false, "harvested_count": 0, "total_fresh_g": 0.0, "by_crop": {}, "note": "Rack not found."}
	var ch_ids := get_rack_channels(rack_id, tier_idx)
	if ch_ids.is_empty():
		return {"ok": false, "harvested_count": 0, "total_fresh_g": 0.0, "by_crop": {}, "note": "No NFT channels on this rack."}
	var count := 0
	var total_g := 0.0
	var by_crop := {}
	for cid in ch_ids:
		var ch: Dictionary = channels[cid]
		for i in range(int(ch["site_count"])):
			var pid := String(ch["site_plants"][i])
			if pid == "" or not plants.has(pid):
				continue
			var pl: Dictionary = plants[pid]
			if bool(pl["alive"]) and String(pl.get("stage", "")) == "harvestable":
				var res := harvest_site(cid, i)
				if bool(res.get("ok", false)):
					count += 1
					var fg := float(res.get("fresh_g", 0.0))
					var ck := String(res.get("crop_key", "lettuce"))
					total_g += fg
					by_crop[ck] = float(by_crop.get(ck, 0.0)) + fg
	if count == 0:
		return {"ok": false, "harvested_count": 0, "total_fresh_g": 0.0, "by_crop": {}, "note": "No mature plants ready to harvest on this rack."}
	return {
		"ok": true,
		"harvested_count": count,
		"total_fresh_g": total_g,
		"by_crop": by_crop,
		"note": "Harvested %d mature plant%s (%.1f g fresh)." % [count, "s" if count != 1 else "", total_g],
	}


func clear_rack_dead(rack_id: String, tier_idx: int = -1) -> Dictionary:
	## Remove ALL dead plants across all 3 hex channels on a tier (or across the entire rack when tier_idx == -1) in one call.
	if not racks.has(rack_id):
		return {"ok": false, "cleared_count": 0, "note": "Rack not found."}
	var ch_ids := get_rack_channels(rack_id, tier_idx)
	var cleared := 0
	for cid in ch_ids:
		var ch: Dictionary = channels[cid]
		for i in range(int(ch["site_count"])):
			var pid := String(ch["site_plants"][i])
			if pid != "" and plants.has(pid) and not bool(plants[pid]["alive"]):
				if bool(clear_site(cid, i).get("ok", false)):
					cleared += 1
	return {
		"ok": cleared > 0,
		"cleared_count": cleared,
		"note": ("Cleared %d dead plant%s and recovered rockwool plugs." % [cleared, "s" if cleared != 1 else ""]) if cleared > 0 else "No dead plants to clear on this rack.",
	}


func clear_rack_all(rack_id: String, tier_idx: int = -1) -> Dictionary:
	## Clear ALL plants (living, senescent, and dead) across all 3 hex channels on a tier (or entire rack) in one call.
	if not racks.has(rack_id):
		return {"ok": false, "cleared_count": 0, "note": "Rack not found."}
	var ch_ids := get_rack_channels(rack_id, tier_idx)
	var cleared := 0
	for cid in ch_ids:
		var ch: Dictionary = channels[cid]
		for i in range(int(ch["site_count"])):
			if String(ch["site_plants"][i]) != "":
				if bool(clear_site(cid, i).get("ok", false)):
					cleared += 1
	return {
		"ok": cleared > 0,
		"cleared_count": cleared,
		"note": ("Cleared all %d plant%s and recycled rockwool plugs." % [cleared, "s" if cleared != 1 else ""]) if cleared > 0 else "Rack is already empty.",
	}


# ==============================================================================
# PLACEABLE MULTI-TRAY MINI-DWC GERMINATION BATHS & BENCHTOP STEAM AUTOCLAVE
# ==============================================================================

func _resolve_bath(bath_id: String = "") -> Dictionary:
	if bath_id != "" and germination_baths.has(bath_id):
		return germination_baths[bath_id]
	if not germination_bath.is_empty():
		return germination_bath
	if not germination_baths.is_empty():
		_sync_primary_bath_alias()
		return germination_bath
	return {}


func _refresh_bath_started_meta(gb: Dictionary) -> void:
	var earliest_sim := 1.0e18
	var earliest_sol := 0
	var earliest_date := ""
	for s: Dictionary in gb.get("slots", []):
		if String(s.get("state", "empty")) == "empty":
			continue
		var sh := float(s.get("sown_sim_h", -1.0))
		var ssol := int(s.get("sown_sol", 0))
		if earliest_sol == 0 or (sh >= 0.0 and sh < earliest_sim):
			earliest_sim = sh if sh >= 0.0 else 0.0
			earliest_sol = ssol if ssol > 0 else get_current_sol()
			earliest_date = String(s.get("sown_date", ""))
	gb["started_sol"] = earliest_sol
	gb["started_date"] = earliest_date


static func _sim_hash_int(key: String, salt: int = 0) -> int:
	var h: int = 2166136261 ^ (salt * 16777619)
	for i in range(key.length()):
		h = int(((h ^ key.unicode_at(i)) * 16777619) & 0x7FFFFFFF)
	h = int(((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF)
	return h


static func _sim_hash01(key: String, salt: int = 0) -> float:
	return float(_sim_hash_int(key, salt) & 0xFFFF) / 65535.0


func _apply_slot_bio_variance(s: Dictionary, batch_key: String, slot_idx: int, germ_offset_h: float) -> void:
	var skey := "%s_s%d" % [batch_key, slot_idx]
	s["germ_offset_h"] = germ_offset_h
	s["germ_progress"] = 0.0
	s["visual_seed"] = _sim_hash_int(skey, 11)
	s["height_scale"] = lerpf(0.88, 1.14, _sim_hash01(skey, 23))
	s["yaw_rad"] = _sim_hash01(skey, 29) * TAU
	s["tilt_deg"] = lerpf(2.0, 8.0, _sim_hash01(skey, 37))
	s["leaf_spread"] = lerpf(0.86, 1.16, _sim_hash01(skey, 43))


func _record_first_mars_sprout(unit_id: String, slot_idx: int, crop_key: String) -> void:
	## Triggered once on the exact tick the very first dry seed visibly breaks emergence on Mars.
	## Strictly skipped in Earth TIST Training Bay (earth_mode == true).
	if earth_mode or first_mars_sprout_logged or first_sprout_recorded:
		return
	var ck := _normalize_crop_key(crop_key)
	var spec: Dictionary = CROP_SPECS.get(ck, CROP_SPECS["lettuce"])
	var crop_name := String(spec.get("cultivar", ck.capitalize()))
	var sol_int := get_current_sol()
	var sol_exact := float(sol_int) + clampf(world_minutes_in_sol / maxf(60.0, world_sol_length_min), 0.0, 0.999) if mars_clock_linked else (1.0 + sim_hours / MARS_SOL_HOURS)

	var unit_label := unit_id
	if germination_baths.has(unit_id):
		unit_label = String(germination_baths[unit_id].get("label", unit_id))
	elif channels.has(unit_id):
		unit_label = String(channels[unit_id].get("label", unit_id))
	elif dwc_units.has(unit_id):
		unit_label = String(dwc_units[unit_id].get("label", unit_id))

	first_mars_sprout_logged = true
	first_mars_sprout_sol = sol_int
	first_mars_sprout_hour = sim_hours
	first_mars_sprout_unit_id = unit_id
	first_mars_sprout_slot_idx = slot_idx
	first_mars_sprout_crop = ck

	first_sprout_recorded = true
	first_sprout_sol = sol_exact
	first_sprout_crop = ck
	first_sprout_container = unit_label

	var msg := "Sol %d · %s (%s, Cell #%d): First terrestrial plant ever germinated on Mars!" % [
		first_mars_sprout_sol, crop_name, unit_label, slot_idx + 1
	]
	_append_sample_log(
		"milestone",
		unit_label,
		msg,
		0.0,
		0.0,
		cabin_temp_c,
		{
			"code": "FIRST_MARS_SPROUT",
			"unit_id": unit_id,
			"container": unit_label,
			"slot_idx": slot_idx,
			"crop_key": ck,
			"sol": first_mars_sprout_sol,
			"sol_exact": sol_exact,
			"sim_h": first_mars_sprout_hour,
			"grant_usd": MartianEconomyScript.FIRST_SPROUT_GRANT_USD,
			"ship06_bonus_mass_kg": MartianEconomyScript.FIRST_SPROUT_BONUS_MASS_KG,
		}
	)
	_push_alert("FIRST_MARS_SPROUT", msg, true, unit_id)
	var ev_payload := {
		"code": "FIRST_MARS_SPROUT",
		"sol": first_mars_sprout_sol,
		"sol_exact": sol_exact,
		"hour": first_mars_sprout_hour,
		"unit_id": unit_id,
		"unit_label": unit_label,
		"container": unit_label,
		"slot_idx": slot_idx,
		"crop_key": ck,
		"cultivar": crop_name,
		"grant_usd": MartianEconomyScript.FIRST_SPROUT_GRANT_USD,
		"ship06_bonus_mass_kg": MartianEconomyScript.FIRST_SPROUT_BONUS_MASS_KG,
		"crew_rally": true,
		"message": msg,
	}
	if economy != null and not earth_mode:
		economy.notify_first_mars_sprout(ev_payload)
	first_mars_sprout.emit(ev_payload)
	first_sprout_on_mars_achieved.emit(ev_payload)


func sow_bath_slot(slot_idx: int, bath_id: String = "", crop_key: String = "lettuce") -> bool:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty() or sterile_rockwool_plugs <= 0:
		return false
	var slots: Array = gb.get("slots", [])
	if slot_idx < 0 or slot_idx >= slots.size():
		return false
	var s: Dictionary = slots[slot_idx]
	if String(s["state"]) != "empty":
		return false
	var ck := _normalize_crop_key(crop_key)
	if ck == "potato":
		ck = "lettuce" # Potatoes are started from seed tubers in Air-Gap DWC baskets, not 15-cell rockwool trays
	var consumed := _consume_sterile_plug()
	if not bool(consumed.get("ok", false)):
		return false
	s["state"] = "dormant"
	s["crop_key"] = ck
	s["cultivar"] = String(CROP_SPECS[ck]["cultivar"])
	s["plug_material"] = String(consumed.get("plug_material", "earth"))
	s["plug_certified"] = bool(consumed.get("plug_certified", true))
	s["age_h"] = 0.0
	s["progress_h"] = 0.0
	s["sown_sol"] = get_current_sol()
	s["sown_clock"] = format_clock()
	s["sown_date"] = format_short_date()
	s["sown_sim_h"] = sim_hours
	# Assign deterministic biological variance; ensure single-click sowing still has one vigorous early pioneer
	var has_hero := false
	for other: Dictionary in slots:
		if other != s and String(other.get("state", "empty")) != "empty" and float(other.get("germ_offset_h", 0.0)) <= -7.0:
			has_hero = true
			break
	_germ_batch_seq += 1
	var bkey := "%s_single_%d" % [String(gb["id"]), _germ_batch_seq]
	var off_h := lerpf(-10.0, -8.4, _sim_hash01(bkey, 7)) if not has_hero else lerpf(-1.0, 15.5, _sim_hash01(bkey, 13))
	_apply_slot_bio_variance(s, bkey, slot_idx, off_h)
	_refresh_bath_started_meta(gb)
	if economy != null and not earth_mode:
		economy.notify_seed_sown()
	return true


func sow_bath_count(count: int, bath_id: String = "", crop_key: String = "lettuce") -> int:
	## Manually load and sow N sterile rockwool plugs (1..15), clamped cleanly to both
	## empty cells in the tray and available sterile_rockwool_plugs inventory.
	## For batches of 2+ seeds, shapes biological germination offsets so ONE vigorous outlier
	## seed emerges noticeably FIRST (~7-10h ahead of #2), with siblings staggering organically!
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return 0
	var target := clampi(count, 0, int(gb.get("slot_count", 15)))
	var sown_indices: Array[int] = []
	var slots: Array = gb.get("slots", [])
	for i in range(slots.size()):
		if sown_indices.size() >= target or sterile_rockwool_plugs <= 0:
			break
		if String((slots[i] as Dictionary).get("state", "empty")) == "empty":
			if sow_bath_slot(i, String(gb["id"]), crop_key):
				sown_indices.append(i)
	if sown_indices.size() >= 2:
		_germ_batch_seq += 1
		var bkey := "%s_batch_%d" % [String(gb["id"]), _germ_batch_seq]
		# Pick one definite vigorous Hero pioneer index across the sown batch
		var hero_rank := int(floor(_sim_hash01(bkey, 99) * float(sown_indices.size()))) % sown_indices.size()
		var hero_slot_idx := sown_indices[hero_rank]
		var sib_entries: Array[Dictionary] = []
		for idx in sown_indices:
			if idx == hero_slot_idx:
				continue
			sib_entries.append({"idx": idx, "k": _sim_hash01(bkey, 200 + idx)})
		sib_entries.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["k"]) < float(b["k"]))
		# Assign Hero: -10.5..-8.5 h (emerges ~17.5-19.5h -> 7.0-9.5h strictly before runner-up #2!)
		var hero_off := lerpf(-10.5, -8.5, _sim_hash01(bkey, 101))
		_apply_slot_bio_variance(slots[hero_slot_idx], bkey, hero_slot_idx, hero_off)
		# Assign remaining siblings stratified across -1.2..+16.0 h (staggering naturally over ~17h)
		var n_sib := sib_entries.size()
		for r in range(n_sib):
			var s_idx := int(sib_entries[r]["idx"])
			var t := float(r) / float(maxi(1, n_sib - 1)) if n_sib > 1 else 0.25
			var jitter := lerpf(-0.35, 0.35, _sim_hash01(bkey, 300 + s_idx))
			var sib_off := maxf(-1.4, lerpf(-1.1, 15.8, t) + jitter)
			_apply_slot_bio_variance(slots[s_idx], bkey, s_idx, sib_off)
	return sown_indices.size()


func sow_all_empty_bath_slots(bath_id: String = "", crop_key: String = "lettuce") -> int:
	return sow_bath_count(15, bath_id, crop_key)


func clear_bath_slot(slot_idx: int, bath_id: String = "", return_used_plug: bool = true) -> void:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return
	var slots: Array = gb.get("slots", [])
	if slot_idx < 0 or slot_idx >= slots.size():
		return
	var s: Dictionary = slots[slot_idx]
	if return_used_plug and String(s.get("state", "empty")) != "empty":
		used_rockwool_plugs += 1
	s["state"] = "empty"
	s["age_h"] = 0.0
	s["progress_h"] = 0.0
	s["germ_offset_h"] = 0.0
	s["germ_progress"] = 0.0
	s["visual_seed"] = 0
	s["height_scale"] = 1.0
	s["yaw_rad"] = 0.0
	s["tilt_deg"] = 4.0
	s["leaf_spread"] = 1.0
	s["sown_sol"] = 0
	s["sown_clock"] = ""
	s["sown_date"] = ""
	s["sown_sim_h"] = -1.0
	_refresh_bath_started_meta(gb)


func fill_bath_utility(liters: float, bath_id: String = "") -> float:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return 0.0
	var cap := float(gb["capacity_l"])
	var cur := float(gb["water_l"])
	var room := maxf(0.0, cap - cur)
	var amount := minf(maxf(liters, 0.0), room)
	if amount <= 1e-6:
		return 0.0
	total_water_drawn_l += amount
	_record_utility_sample(amount, 0.0)
	if economy != null and not earth_mode:
		economy.record_water_drawn(amount, false)
	gb["water_l"] = cur + amount
	_evaluate_protocols()
	return amount


func pour_carboy_into_bath(liters: float, bath_id: String = "") -> float:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return 0.0
	var cap := float(gb["capacity_l"])
	var cur := float(gb["water_l"])
	var room := maxf(0.0, cap - cur)
	var amount := minf(minf(maxf(liters, 0.0), carboy_water_l), room)
	if amount <= 1e-6:
		return 0.0
	carboy_water_l -= amount
	gb["water_l"] = cur + amount
	return amount


func set_bath_aerator(on: bool, bath_id: String = "") -> void:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return
	gb["aerator_on"] = on
	_recompute_instant_power()


func set_bath_light(on: bool, bath_id: String = "") -> void:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return
	gb["light_on"] = on
	_recompute_instant_power()


func record_bath_handheld_reading(bath_id: String = "") -> Dictionary:
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return {}
	manual_readings_taken += 1
	manual_reading_times_h.append(sim_hours)
	handheld_probe["dips_since_cal"] = int(handheld_probe.get("dips_since_cal", 0)) + 1
	var ts_clock := format_clock()
	gb["has_manual_reading"] = true
	gb["last_measured_ec"] = get_handheld_measured_ec(float(gb["ec_ds_m"]))
	gb["last_measured_ph"] = get_handheld_measured_ph(float(gb["ph"]))
	gb["last_measured_temp"] = float(gb["temp_c"])
	gb["last_measured_clock"] = ts_clock
	var m_ec := float(gb["last_measured_ec"])
	var m_ph := float(gb["last_measured_ph"])
	var m_t := float(gb["last_measured_temp"])
	_append_sample_log(
		"probe_sample",
		String(gb["label"]),
		"EC %.2f dS/m · pH %.2f · %.1f °C" % [m_ec, m_ph, m_t],
		m_ec,
		m_ph,
		m_t,
		{"bath_id": String(gb["id"]), "water_l": float(gb["water_l"])}
	)
	_evaluate_protocols()
	return {
		"ec_ds_m": float(gb["last_measured_ec"]),
		"ph": float(gb["last_measured_ph"]),
		"temp_c": float(gb["last_measured_temp"]),
		"clock": ts_clock,
	}


func count_bath_stages(bath_id: String = "") -> Dictionary:
	var counts := {"empty": 0, "dormant": 0, "sprouting": 0, "rooted": 0}
	var gb := _resolve_bath(bath_id)
	if gb.is_empty():
		return counts
	for s: Dictionary in gb.get("slots", []):
		var st := String(s.get("state", "empty"))
		counts[st] = int(counts.get(st, 0)) + 1
	return counts


func count_all_bath_stages() -> Dictionary:
	var counts := {"empty": 0, "dormant": 0, "sprouting": 0, "rooted": 0}
	for bid: String in germination_baths:
		for s: Dictionary in germination_baths[bid].get("slots", []):
			var st := String(s.get("state", "empty"))
			counts[st] = int(counts.get(st, 0)) + 1
	return counts


func count_rooted_bath_plugs(bath_id: String = "") -> int:
	if bath_id != "":
		if not germination_baths.has(bath_id):
			return 0
		var n_one := 0
		for s: Dictionary in germination_baths[bath_id].get("slots", []):
			if String(s.get("state", "empty")) == "rooted":
				n_one += 1
		return n_one
	# Total rooted plugs available across ALL placed germination trays
	var n_all := 0
	for bid: String in germination_baths:
		for s: Dictionary in germination_baths[bid].get("slots", []):
			if String(s.get("state", "empty")) == "rooted":
				n_all += 1
	return n_all


func find_first_bath_with_rooted() -> String:
	var keys := germination_baths.keys()
	keys.sort()
	for bid in keys:
		if count_rooted_bath_plugs(String(bid)) > 0:
			return String(bid)
	return String(keys[0]) if not keys.is_empty() else ""


func take_rooted_plug_from_bath(preferred_bath_id: String = "", required_crop_key: String = "") -> Dictionary:
	var order: Array[String] = []
	if preferred_bath_id != "" and germination_baths.has(preferred_bath_id):
		order.append(preferred_bath_id)
	var keys := germination_baths.keys()
	keys.sort()
	for k in keys:
		var ks := String(k)
		if not order.has(ks):
			order.append(ks)

	for bid in order:
		var gb: Dictionary = germination_baths[bid]
		var slots: Array = gb.get("slots", [])
		for i in range(slots.size()):
			var s: Dictionary = slots[i]
			if String(s.get("state", "empty")) == "rooted":
				var cult := String(s.get("cultivar", "Waldmann's Green Lettuce"))
				var ck := _normalize_crop_key(String(s.get("crop_key", cult)))
				if required_crop_key != "" and ck != _normalize_crop_key(required_crop_key):
					continue
				# Moving plug into channel/DWC preserves physical plug (do not add to used_rockwool_plugs)
				var h_sc := float(s.get("height_scale", 1.0))
				var y_rad := float(s.get("yaw_rad", 0.0))
				var t_deg := float(s.get("tilt_deg", 4.0))
				var l_spr := float(s.get("leaf_spread", 1.0))
				var p_mat := String(s.get("plug_material", "earth"))
				var p_cert := bool(s.get("plug_certified", true))
				clear_bath_slot(i, bid, false)
				return {
					"ok": true, "bath_id": bid, "bath_label": String(gb["label"]),
					"slot_idx": i, "cultivar": cult, "crop_key": ck,
					"height_scale": h_sc, "yaw_rad": y_rad, "tilt_deg": t_deg, "leaf_spread": l_spr,
					"plug_material": p_mat, "plug_certified": p_cert,
				}
	return {"ok": false}


func transplant_from_bath(ch_id: String, site_idx: int, preferred_bath_id: String = "", note_side: int = 1) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false, "reason": "Channel not found."}
	var ch: Dictionary = channels[ch_id]
	if site_idx < 0 or site_idx >= int(ch["site_count"]):
		return {"ok": false, "reason": "Invalid site index."}
	if String(ch["site_plants"][site_idx]) != "":
		return {"ok": false, "reason": "Site is already occupied."}
	var plug := take_rooted_plug_from_bath(preferred_bath_id)
	if not bool(plug.get("ok", false)):
		return {
			"ok": false,
			"reason": "No rooted plugs ready in any placed Mini-DWC Germination Tray. Place a tray via Build Mode [B], sow seeds, and wait for white root tips before transplanting.",
		}
	var ck := String(plug.get("crop_key", "lettuce"))
	var pid := seed_site(ch_id, site_idx, ck, note_side)
	if pid != "" and plants.has(pid):
		# Transplanted plug is already rooted & emerged (transfer biological visual traits cleanly!)
		plants[pid]["germ_progress"] = 1.0
		if plug.has("height_scale"):
			plants[pid]["height_scale"] = float(plug["height_scale"])
		if plug.has("yaw_rad"):
			plants[pid]["yaw_rad"] = float(plug["yaw_rad"])
		if plug.has("tilt_deg"):
			plants[pid]["tilt_deg"] = float(plug["tilt_deg"])
		if plug.has("leaf_spread"):
			plants[pid]["leaf_spread"] = float(plug["leaf_spread"])
		if plug.has("plug_material"):
			plants[pid]["plug_material"] = String(plug["plug_material"])
		if plug.has("plug_certified"):
			plants[pid]["plug_certified"] = bool(plug["plug_certified"])
	return {
		"ok": pid != "",
		"plant_id": pid,
		"crop_key": ck,
		"bath_id": String(plug["bath_id"]),
		"bath_label": String(plug["bath_label"]),
		"bath_slot_idx": int(plug["slot_idx"]),
	}


func transplant_all_from_bath(ch_id: String, preferred_bath_id: String = "", note_side: int = 1) -> Dictionary:
	if not channels.has(ch_id):
		return {"ok": false, "transplanted": 0, "reason": "Channel not found."}
	var ch: Dictionary = channels[ch_id]
	var empty_sites := 0
	var moved := 0
	for i in range(int(ch["site_count"])):
		if String(ch["site_plants"][i]) == "":
			empty_sites += 1
			var res := transplant_from_bath(ch_id, i, preferred_bath_id, note_side)
			if bool(res.get("ok", false)):
				moved += 1
			else:
				break
	if moved == 0 and empty_sites > 0:
		return {
			"ok": false,
			"transplanted": 0,
			"reason": "No rooted plugs ready in any placed Mini-DWC Germination Tray. Start seeds in a germination tray until white root tips emerge before loading NFT channels.",
		}
	return {"ok": moved > 0, "transplanted": moved, "reason": ""}


func transplant_to_channel(ch_id: String, preferred_bath_id: String = "", note_side: int = 1) -> Dictionary:
	return transplant_all_from_bath(ch_id, preferred_bath_id, note_side)


func describe_bath_water_visual(bath_id: String = "") -> String:
	var gb := _resolve_bath(bath_id)
	var wl := float(gb.get("water_l", 0.0))
	var cap := maxf(float(gb.get("capacity_l", 4.0)), 1.0)
	var frac := clampf(wl / cap, 0.0, 1.0)
	if wl <= 0.15:
		return "Dry tub (plugs dry)"
	if wl < 0.80:
		return "Low (below plug bases — refill)"
	if frac < 0.72:
		return "Good contact level"
	return "Full (plug bases submerged)"


func describe_bath_slot_visual(s: Dictionary) -> String:
	match String(s.get("state", "empty")):
		"empty":
			return "Empty tray cell"
		"dormant":
			return "Dormant seed in moist rockwool plug"
		"sprouting":
			return "Sprouting (green cotyledons emerging)"
		"rooted":
			return "Rooted (white root tips below plug — ready for NFT)"
	return "Empty"


func describe_bath_slot_short(s: Dictionary) -> String:
	match String(s.get("state", "empty")):
		"dormant":
			return "Dormant"
		"sprouting":
			return "Sprout"
		"rooted":
			return "Rooted"
	return "Empty"


func _step_germination_bath(dt_h: float) -> float:
	var total_w := 0.0
	for bid: String in germination_baths:
		var gb: Dictionary = germination_baths[bid]
		var air_on := bool(gb.get("aerator_on", false))
		var light_on := bool(gb.get("light_on", false))
		if air_on:
			total_w += float(gb.get("aerator_watts", 2.5))
		if light_on:
			total_w += float(gb.get("light_watts", 12.0))

		var wl := float(gb.get("water_l", 0.0))
		if wl > 0.0:
			var evap := (0.012 if light_on else 0.006) * dt_h
			wl = maxf(0.0, wl - evap)
			gb["water_l"] = wl

		var target_t := cabin_temp_c + (0.4 if light_on else 0.0)
		gb["temp_c"] = lerpf(float(gb.get("temp_c", cabin_temp_c)), target_t, clampf(dt_h * 0.25, 0.0, 1.0))

		var has_contact := wl >= 0.60
		var rate := 0.0
		if has_contact:
			rate = (1.0 if air_on else 0.35) * (1.0 if light_on else 0.55)

		var has_uncert_basalt := false
		var tessa_certified := earth_mode or (economy != null and economy.is_unlock_active("tessa_leachate_certified"))
		for s: Dictionary in gb.get("slots", []):
			var st := String(s.get("state", "empty"))
			if st == "empty":
				continue
			if String(s.get("plug_material", "earth")) == "basalt" and not bool(s.get("plug_certified", true)) and not tessa_certified:
				has_uncert_basalt = true
			s["age_h"] = float(s.get("age_h", 0.0)) + dt_h
			if rate > 0.0:
				var prog := float(s.get("progress_h", 0.0)) + dt_h * rate
				s["progress_h"] = prog
				var off_h := float(s.get("germ_offset_h", 0.0))
				var emerge_h := maxf(6.0, GERM_BASE_EMERGE_H + off_h)
				var rooted_h := maxf(emerge_h + 18.0, GERM_BASE_ROOTED_H + clampf(off_h * 0.30, -7.0, 4.5))
				var gp := 0.0
				if prog >= emerge_h:
					gp = clampf(0.05 + ((prog - emerge_h) / maxf(18.0, rooted_h - emerge_h)) * 0.95, 0.05, 1.25)
				s["germ_progress"] = gp
				# Biological staggered germination: Dormant -> Sprouting (cracking -> cotyledons -> true leaves) -> Rooted
				if prog >= rooted_h:
					s["state"] = "rooted"
				elif prog >= emerge_h:
					s["state"] = "sprouting"
				else:
					s["state"] = "dormant"
				if gp >= 0.05 and not earth_mode and not first_mars_sprout_logged:
					_record_first_mars_sprout(bid, int(s.get("idx", 0)), String(s.get("crop_key", "lettuce")))
		if has_contact and has_uncert_basalt:
			gb["ph"] = clampf(float(gb.get("ph", 6.0)) + (0.18 / MARS_SOL_HOURS) * dt_h, 4.0, 8.6)
	return total_w


# ==============================================================================
# BENCHTOP STEAM AUTOCLAVE (121 C / 15 PSI BASALT ROCKWOOL STERILIZATION)
# ==============================================================================

func fill_autoclave_utility(liters: float) -> float:
	var cap := float(autoclave.get("water_capacity_l", AUTOCLAVE_WATER_CAPACITY_L))
	var cur := float(autoclave.get("water_l", 0.0))
	var room := maxf(0.0, cap - cur)
	var amount := minf(maxf(liters, 0.0), room)
	if amount <= 1e-6:
		return 0.0
	total_water_drawn_l += amount
	_record_utility_sample(amount, 0.0)
	if economy != null and not earth_mode:
		economy.record_water_drawn(amount, false)
	autoclave["water_l"] = cur + amount
	_evaluate_protocols()
	return amount


func pour_carboy_into_autoclave(liters: float) -> float:
	var cap := float(autoclave.get("water_capacity_l", AUTOCLAVE_WATER_CAPACITY_L))
	var cur := float(autoclave.get("water_l", 0.0))
	var room := maxf(0.0, cap - cur)
	var amount := minf(minf(maxf(liters, 0.0), carboy_water_l), room)
	if amount <= 1e-6:
		return 0.0
	carboy_water_l -= amount
	autoclave["water_l"] = cur + amount
	return amount


func load_autoclave_plugs(count: int) -> int:
	if String(autoclave.get("state", "idle")) != "idle" or bool(autoclave.get("door_locked", false)):
		return 0
	var cur := int(autoclave.get("loaded_plugs", 0))
	var room := maxi(0, AUTOCLAVE_CAPACITY - cur)
	var to_load := mini(mini(maxi(count, 0), used_rockwool_plugs), room)
	if to_load <= 0:
		return 0
	used_rockwool_plugs -= to_load
	autoclave["loaded_plugs"] = cur + to_load
	autoclave["last_unload_note"] = ""
	return to_load


func start_autoclave_cycle() -> Dictionary:
	var st := String(autoclave.get("state", "idle"))
	if st != "idle":
		return {"ok": false, "reason": "Autoclave chamber must be idle (unload completed batch first)."}
	var loaded := int(autoclave.get("loaded_plugs", 0))
	if loaded <= 0:
		return {"ok": false, "reason": "Load used rockwool plugs into the chamber first."}
	if float(autoclave.get("water_l", 0.0)) < AUTOCLAVE_WATER_PER_CYCLE_L - 1e-5:
		return {"ok": false, "reason": "Steam boiler needs at least %.2f L of water (pour from carboy)." % AUTOCLAVE_WATER_PER_CYCLE_L}

	autoclave["water_l"] = maxf(0.0, float(autoclave["water_l"]) - AUTOCLAVE_WATER_PER_CYCLE_L)
	autoclave["state"] = "heating"
	autoclave["door_locked"] = true
	autoclave["elapsed_min"] = 0.0
	autoclave["sterilized_yield"] = 0
	autoclave["discarded_attrition"] = 0
	autoclave["active_watts"] = AUTOCLAVE_HEAT_WATTS
	autoclave["last_unload_note"] = ""
	_recompute_instant_power()
	return {"ok": true, "reason": ""}


func unload_autoclave_chamber() -> Dictionary:
	if bool(autoclave.get("door_locked", false)):
		return {"ok": false, "recovered": 0, "discarded": 0, "reason": "Door interlock engaged — wait for 121 °C steam vent & depressurization."}
	var st := String(autoclave.get("state", "idle"))
	var loaded := int(autoclave.get("loaded_plugs", 0))
	if st == "complete":
		var rec := int(autoclave.get("sterilized_yield", 0))
		var disc := int(autoclave.get("discarded_attrition", 0))
		sterile_rockwool_plugs += rec
		total_plugs_autoclaved += rec
		total_plugs_discarded_attrition += disc
		autoclave["loaded_plugs"] = 0
		autoclave["sterilized_yield"] = 0
		autoclave["discarded_attrition"] = 0
		autoclave["state"] = "idle"
		autoclave["elapsed_min"] = 0.0
		var note := "Unloaded %d sterile basalt rockwool plug%s (%d crumbled/root-bound fiber%s discarded)." % [
			rec, ("s" if rec != 1 else ""), disc, ("s" if disc != 1 else "")
		]
		autoclave["last_unload_note"] = note
		return {"ok": true, "recovered": rec, "discarded": disc, "note": note}
	elif st == "idle" and loaded > 0:
		used_rockwool_plugs += loaded
		autoclave["loaded_plugs"] = 0
		var note := "Removed %d unsterilized plug%s back to used bin." % [loaded, ("s" if loaded != 1 else "")]
		autoclave["last_unload_note"] = note
		return {"ok": true, "recovered": 0, "discarded": 0, "returned_used": loaded, "note": note}
	return {"ok": false, "recovered": 0, "discarded": 0, "reason": "Chamber is already empty."}


func describe_autoclave_state() -> String:
	match String(autoclave.get("state", "idle")):
		"idle":
			var ld := int(autoclave.get("loaded_plugs", 0))
			return "Standby (%d / %d loaded)" % [ld, AUTOCLAVE_CAPACITY] if ld > 0 else "Standby (chamber empty)"
		"heating":
			return "Heating & Steam Purge (door locked)"
		"sterilizing":
			return "Sterilizing Hold — 121 °C / 15 psi (door locked)"
		"venting":
			return "Venting Steam & Depressurizing (door locked)"
		"complete":
			return "Cycle Complete — %d sterile plugs ready to unload" % int(autoclave.get("sterilized_yield", 0))
	return "Standby"


func _step_autoclave(dt_h: float) -> float:
	var st := String(autoclave.get("state", "idle"))
	var dur := float(autoclave.get("cycle_duration_min", AUTOCLAVE_CYCLE_MIN))
	if st == "idle" or st == "complete":
		autoclave["active_watts"] = 0.0
		autoclave["pressure_psi"] = 0.0
		autoclave["door_locked"] = false
		autoclave["temp_c"] = lerpf(float(autoclave.get("temp_c", cabin_temp_c)), cabin_temp_c, clampf(dt_h * 2.5, 0.0, 1.0))
		return 0.0

	var elapsed := float(autoclave.get("elapsed_min", 0.0)) + dt_h * 60.0
	autoclave["elapsed_min"] = minf(elapsed, dur)

	if elapsed >= dur:
		var loaded := int(autoclave.get("loaded_plugs", 0))
		var rec := maxi(1, int(round(float(loaded) * AUTOCLAVE_YIELD_RATIO))) if loaded > 0 else 0
		rec = mini(rec, loaded)
		var disc := maxi(0, loaded - rec)
		autoclave["state"] = "complete"
		autoclave["door_locked"] = false
		autoclave["temp_c"] = 45.0
		autoclave["pressure_psi"] = 0.0
		autoclave["sterilized_yield"] = rec
		autoclave["discarded_attrition"] = disc
		autoclave["cycles_completed"] = int(autoclave.get("cycles_completed", 0)) + 1
		autoclave["active_watts"] = 0.0
		return 0.0

	# Phase 1 (0..7 min): Heat-up & air purge to 121 C / 15 psi
	if elapsed < 7.0:
		var f := clampf(elapsed / 7.0, 0.0, 1.0)
		autoclave["state"] = "heating"
		autoclave["door_locked"] = true
		autoclave["temp_c"] = lerpf(cabin_temp_c, 121.0, f)
		autoclave["pressure_psi"] = lerpf(0.0, 15.0, pow(f, 1.4))
		autoclave["active_watts"] = AUTOCLAVE_HEAT_WATTS
		return AUTOCLAVE_HEAT_WATTS

	# Phase 2 (7..23 min): Pressurized saturated-steam sterilization hold at 121 C / 15 psi
	if elapsed < 23.0:
		autoclave["state"] = "sterilizing"
		autoclave["door_locked"] = true
		autoclave["temp_c"] = 121.0
		autoclave["pressure_psi"] = 15.0
		autoclave["active_watts"] = AUTOCLAVE_HOLD_WATTS
		return AUTOCLAVE_HOLD_WATTS

	# Phase 3 (23..30 min): Controlled steam exhaust vent & depressurization
	var vf := clampf((elapsed - 23.0) / maxf(dur - 23.0, 1.0), 0.0, 1.0)
	autoclave["state"] = "venting"
	autoclave["door_locked"] = true
	autoclave["temp_c"] = lerpf(121.0, 48.0, vf)
	autoclave["pressure_psi"] = lerpf(15.0, 0.0, vf)
	autoclave["active_watts"] = AUTOCLAVE_VENT_WATTS
	return AUTOCLAVE_VENT_WATTS


func _append_sample_log(kind: String, station: String, summary: String, ec: float = -1.0, ph: float = -1.0, temp_c: float = -1.0, extra: Dictionary = {}) -> void:
	var entry := {
		"sim_h": sim_hours,
		"clock": format_clock(),
		"kind": kind,
		"station": station,
		"summary": summary,
		"ec": ec,
		"ph": ph,
		"temp_c": temp_c,
	}
	for k in extra:
		entry[k] = extra[k]
	sample_log.append(entry)
	while sample_log.size() > SAMPLE_LOG_MAX_ENTRIES:
		sample_log.remove_at(0)


func get_sample_log(newest_first: bool = true) -> Array[Dictionary]:
	## Return recorded lab notebook / sample log entries (newest-first by default for Lab PC display).
	var out: Array[Dictionary] = []
	if newest_first:
		for i in range(sample_log.size() - 1, -1, -1):
			out.append(sample_log[i])
	else:
		for item: Dictionary in sample_log:
			out.append(item)
	return out


func get_distinct_day_readings_count() -> int:
	## Greedily count handheld probe samples spaced strictly more than 25.0 sim hours apart.
	## The first logged reading always counts as Day 1.
	if manual_reading_times_h.is_empty():
		return 0
	var count := 0
	var last_counted_t := -1.0e9
	for t_v in manual_reading_times_h:
		var t := float(t_v)
		if count == 0 or (t - last_counted_t) > 25.0:
			count += 1
			last_counted_t = t
	return count


func record_handheld_reading(res_id: String) -> Dictionary:
	if not reservoirs.has(res_id):
		return {}
	manual_readings_taken += 1
	manual_reading_times_h.append(sim_hours)
	var r: Dictionary = reservoirs[res_id]
	handheld_probe["dips_since_cal"] = int(handheld_probe.get("dips_since_cal", 0)) + 1
	# Dipping into cloudy/precipitated or high-EC tanks accelerates subtle probe junction fouling
	var turb := float(r.get("turbidity", 0.0))
	if turb > 0.20:
		handheld_probe["ph_drift"] = clampf(float(handheld_probe["ph_drift"]) + 0.012 * turb, -1.2, 1.2)
		handheld_probe["ec_drift_factor"] = clampf(float(handheld_probe["ec_drift_factor"]) - 0.008 * turb, 0.72, 1.25)

	var ion_mm := {}
	var vol := maxf(float(r["water_l"]), 1e-6)
	for e in ELEMENTS:
		ion_mm[e] = (float(r["ions_mol"][e]) / vol) * 1000.0 if float(r["water_l"]) > 0.01 else 0.0
	var ts_clock := format_clock()
	var m_ec := get_handheld_measured_ec(float(r["ec_ds_m"]))
	var m_ph := get_handheld_measured_ph(float(r["ph"]))
	var m_temp := float(r["temp_c"])
	var m_do := float(r["do_mg_l"])
	r["has_manual_reading"] = true
	r["last_measured_ec"] = m_ec
	r["last_measured_ph"] = m_ph
	r["last_measured_temp"] = m_temp
	r["last_measured_do"] = m_do
	r["last_measured_ions_mm"] = ion_mm.duplicate()
	r["last_measured_clock"] = ts_clock
	r["last_measured_sim_h"] = sim_hours

	if float(r["water_l"]) > 0.15:
		if m_ph < 5.35 or float(r["ph"]) < 5.35:
			acid_cliff_observed = true
		elif acid_cliff_observed and manual_ph_up_recoveries >= 1 and m_ph >= 5.48 and m_ph <= 6.15 and float(r["ph"]) >= 5.40 and float(r["ph"]) <= 6.25:
			acid_cliff_recovered_verified = true

	_append_sample_log(
		"probe_sample",
		String(r["label"]),
		"EC %.2f dS/m · pH %.2f · %.1f °C · DO %.1f mg/L" % [m_ec, m_ph, m_temp, m_do],
		m_ec,
		m_ph,
		m_temp,
		{"do_mg_l": m_do, "water_l": float(r["water_l"]), "res_id": res_id}
	)
	_evaluate_protocols()
	return {
		"water_l": float(r["water_l"]),
		"capacity_l": float(r["capacity_l"]),
		"ec_ds_m": m_ec,
		"ph": m_ph,
		"temp_c": m_temp,
		"do_mg_l": m_do,
		"ions_mm": ion_mm,
		"clock": ts_clock,
		"sim_h": sim_hours,
	}


func get_ion_target_ranges(crop_key: String = "lettuce") -> Dictionary:
	## Return deep-copied target ppm [min, max] bands for all 7 tracked elements (N, P, K, Ca, Mg, S, Fe).
	var ck := _normalize_crop_key(crop_key)
	var src: Dictionary = ION_TARGET_RANGES_PPM.get(ck, ION_TARGET_RANGES_PPM["lettuce"])
	return src.duplicate(true)


func _detect_reservoir_crop_key(res_id: String) -> String:
	## Determine the dominant living crop served by this reservoir (NFT channels or DWC vessel).
	## Defaults to "lettuce" when empty.
	var counts := {}
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		if String(ch.get("reservoir_id", "")) != res_id:
			continue
		for pid: String in ch.get("site_plants", []):
			if pid != "" and plants.has(pid) and bool(plants[pid].get("alive", false)):
				var ck := String(plants[pid].get("crop_key", "lettuce"))
				counts[ck] = int(counts.get(ck, 0)) + 1
	if counts.is_empty():
		return "lettuce"
	var best_ck := "lettuce"
	var best_n := -1
	for ck_k in counts:
		var n := int(counts[ck_k])
		if n > best_n:
			best_n = n
			best_ck = String(ck_k)
	return _normalize_crop_key(best_ck)


func run_ion_assay(res_id: String) -> Dictionary:
	## Draw a 15 mL physical water sample from a reservoir/DWC vessel and run a benchtop
	## Multi-Ion Photometer / Ion Chromatograph assay across all 7 tracked elements (N, P, K, Ca, Mg, S, Fe).
	## Strictly No-Magic: stores a frozen timestamped snapshot in r["last_ion_assay"] and appends to sample_log.
	if not reservoirs.has(res_id):
		return {"ok": false, "error": "Reservoir not found."}
	var r: Dictionary = reservoirs[res_id]
	var cur_vol := float(r["water_l"])
	if cur_vol < 0.05:
		return {"ok": false, "error": "Reservoir has insufficient solution for a 15 mL ion assay."}

	# Capture pre-draw concentration values before withdrawing 15 mL proportionally
	var n_mol_pre := float(r["ions_mol"]["N"])
	var nh4_mol_pre := float(r.get("nh4_mol", 0.0))
	var ballast_mol_pre := float(r.get("ballast_mol", 0.0))
	var crop_key := _detect_reservoir_crop_key(res_id)
	var targets := get_ion_target_ranges(crop_key)
	var ppm_map := {}
	var mm_map := {}
	var status_map := {}

	for e in ELEMENTS:
		var c_mm := (float(r["ions_mol"][e]) / cur_vol) * 1000.0
		var raw_ppm := c_mm * float(ELEMENT_MOLAR_MASS_G_PER_MOL[e])
		var step := 0.01 if e == "Fe" else 0.1
		var ppm_val := snappedf(maxf(0.0, raw_ppm), step)
		ppm_map[e] = ppm_val
		mm_map[e] = snappedf(maxf(0.0, c_mm), 0.001)
		var band: Array = targets[e]
		var lo := float(band[0])
		var hi := float(band[1])
		if ppm_val < lo:
			status_map[e] = "LOW"
		elif ppm_val > hi:
			status_map[e] = "HIGH"
		else:
			status_map[e] = "OK"

	var nh4_pct := snappedf((nh4_mol_pre / maxf(n_mol_pre, 1e-9)) * 100.0, 0.1) if n_mol_pre > 1e-9 else 0.0
	var ballast_ppm := snappedf(((ballast_mol_pre / cur_vol) * 1000.0) * 58.44, 0.1)

	# Physically withdraw 15 mL (0.015 L) of mixed solution, preserving concentrations (EC/pH unchanged)
	var sample_l := minf(ION_ASSAY_SAMPLE_L, cur_vol)
	var keep_frac := clampf((cur_vol - sample_l) / maxf(cur_vol, 1e-6), 0.0, 1.0)
	total_water_dumped_l += sample_l
	r["water_l"] = maxf(0.0, cur_vol - sample_l)
	r["alkalinity_meq"] = float(r["alkalinity_meq"]) * keep_frac
	r["nh4_mol"] = nh4_mol_pre * keep_frac
	r["dic_mol"] = float(r.get("dic_mol", 0.0)) * keep_frac
	r["ballast_mol"] = ballast_mol_pre * keep_frac
	r["unmixed_a_ml"] = float(r.get("unmixed_a_ml", 0.0)) * keep_frac
	r["unmixed_b_ml"] = float(r.get("unmixed_b_ml", 0.0)) * keep_frac
	for e in ELEMENTS:
		r["ions_mol"][e] = float(r["ions_mol"][e]) * keep_frac
	_recompute_solution_state(r)

	var ts_clock := format_clock()
	var summary := "N %.0f · P %.1f · K %.0f · Ca %.0f · Mg %.1f · S %.1f · Fe %.2f ppm" % [
		float(ppm_map["N"]),
		float(ppm_map["P"]),
		float(ppm_map["K"]),
		float(ppm_map["Ca"]),
		float(ppm_map["Mg"]),
		float(ppm_map["S"]),
		float(ppm_map["Fe"]),
	]
	var assay := {
		"ok": true,
		"res_id": res_id,
		"res_label": String(r["label"]),
		"crop_key": crop_key,
		"sim_h": sim_hours,
		"clock": ts_clock,
		"sample_ml": sample_l * 1000.0,
		"ec": float(r["ec_ds_m"]),
		"ph": float(r["ph"]),
		"temp_c": float(r["temp_c"]),
		"do_mg_l": float(r["do_mg_l"]),
		"ppm": ppm_map,
		"ions_mm": mm_map,
		"targets": targets,
		"status": status_map,
		"nh4_pct": nh4_pct,
		"ballast_ppm": ballast_ppm,
		"summary": summary,
	}
	r["last_ion_assay"] = assay.duplicate(true)
	_append_sample_log(
		"ion_assay",
		String(r["label"]),
		summary,
		float(r["ec_ds_m"]),
		float(r["ph"]),
		float(r["temp_c"]),
		{
			"res_id": res_id,
			"crop_key": crop_key,
			"sample_ml": sample_l * 1000.0,
			"ppm": ppm_map.duplicate(),
			"targets": targets.duplicate(true),
			"status": status_map.duplicate(),
			"nh4_pct": nh4_pct,
			"ballast_ppm": ballast_ppm,
		}
	)
	_evaluate_protocols()
	return assay


func describe_water_level_visual(r: Dictionary) -> String:
	var cap := maxf(float(r.get("capacity_l", 10.0)), 1.0)
	var frac := clampf(float(r.get("water_l", 0.0)) / cap, 0.0, 1.0)
	if frac <= 0.015:
		return "Empty"
	if frac < 0.18:
		return "Very low (<1/4)"
	if frac < 0.38:
		return "~1/4 full"
	if frac < 0.62:
		return "~1/2 full"
	if frac < 0.85:
		return "~3/4 full"
	if frac < 0.96:
		return "Nearly full"
	return "Full"


func describe_water_clarity_visual(r: Dictionary) -> String:
	if float(r.get("water_l", 0.0)) <= 0.05:
		return "Dry tank"
	var turb := float(r.get("turbidity", 0.0))
	if turb >= 0.45:
		return "Milky-white cloudy (opaque suspended haze)"
	if turb >= 0.15:
		return "Noticeably cloudy / milky haze"
	if turb >= 0.05:
		return "Slightly hazy"
	return "Crystal clear"


func describe_tank_sediment_visual(r: Dictionary) -> String:
	var ppt_g := float(r.get("precipitate_g", 0.0))
	if ppt_g >= 2.5:
		return "Heavy white chalky sediment coating tank floor & pump intake"
	if ppt_g >= 0.45:
		return "White chalky residue settling on tank floor & intake screen"
	if ppt_g >= 0.08:
		return "Faint white mineral dusting on tank bottom"
	return "Clean tank floor & clear intake screen"


func describe_root_film_visual(ch: Dictionary) -> String:
	if bool(ch.get("is_dwc", false)):
		var res_id := String(ch.get("reservoir_id", ""))
		if res_id != "" and reservoirs.has(res_id):
			var st := get_dwc_waterline_status(res_id)
			var air_on := bool(reservoirs[res_id]["pump_on"]) and not bool(reservoirs[res_id]["pump_fault"])
			return "%s · Air-Stone %s" % [String(st["label"]), "Bubbling" if air_on else "OFF (still water)"]
		return "DWC Vessel"
	var wet := float(ch.get("root_wetness", 0.0))
	var flow := float(ch.get("flow_lpm", 0.0))
	if float(ch.get("nft_clog", 0.0)) >= 0.35:
		return "Dense root mass obstructing channel flow"
	if wet >= 0.60:
		if flow > 0.01 and flow < 0.45:
			return "Weak trickle (restricted flow)"
		return "Active flowing film"
	if wet >= 0.20:
		return "Damp / draining"
	return "Dry gully (no flow)"


func describe_plant_roots_visual(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Collapsed, dark, withered roots"
	var rot := float(p.get("root_rot", 0.0))
	var base := "Healthy pearly-white fibrous roots"
	if rot >= 0.50:
		base = "Dark brown, slimy, decaying roots (foul odor)"
	elif rot >= 0.20:
		base = "Dull tan roots, slightly slick/mucilaginous"
	var ck := String(p.get("crop_key", "lettuce"))
	if ck == "potato":
		var trot := float(p.get("tuber_rot", 0.0))
		var tsub := float(p.get("tuber_submersion", 0.0))
		if trot >= 0.45:
			return base + " · Soft, dark brown mushy tubers with wet surface decay"
		if trot >= 0.15 or tsub >= 0.15:
			return base + " · Wet tubers with swollen white bumps on tuber skin"
		if float(p.get("tuber_fresh_g", 0.0)) >= 15.0:
			return base + " · Firm reddish-tan tubers developing in upper basket"
		return base + " · White stolons extending across upper basket"
	if float(p.get("nft_root_clog", 0.0)) >= 0.30:
		return base + " · Dense root mat tightly filling channel width"
	return base


func describe_plant_stage_visual(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Dead / desiccated"
	var ck := String(p.get("crop_key", "lettuce"))
	var st := String(p.get("stage", "germinating"))
	if ck == "tomato":
		var hc := int(p.get("harvest_count", 0))
		var flush_sfx := (" (Flush %d/%d)" % [mini(hc + 1, TOMATO_MAX_FLUSHES), TOMATO_MAX_FLUSHES]) if hc > 0 else ""
		match st:
			"germinating": return "Tomato seedling plug"
			"vegetative": return "Bushy dwarf tomato foliage"
			"flowering": return "Yellow tomato blossoms open" + flush_sfx
			"fruiting": return "Green cherry tomatoes swelling on trusses" + flush_sfx
			"harvestable": return "Ripe red Red Robin tomatoes ready to pick" + flush_sfx
			"senescent": return "Spent dwarf tomato bush (all %d flushes harvested)" % TOMATO_MAX_FLUSHES
	elif ck == "potato":
		match st:
			"germinating": return "Sprouting seed-potato eye"
			"vegetative": return "Leafy potato haulm establishing"
			"tuber_initiation": return "Stolon hooking & early tuber initiation"
			"bulking": return "Active tuber bulking in air-gap basket"
			"harvestable": return "Mature Norland potatoes ready to harvest"
	match st:
		"germinating":
			return "Sprouted seedling plug"
		"rosette":
			return "Young leaf rosette"
		"heading":
			return "Expanding butterhead"
		"harvestable":
			return "Full harvestable head"
		"bolting":
			return "Bolting / elongated bitter stalk"
	return "Growing"


func describe_plant_foliage_visual(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Brown, brittle, collapsed foliage"
	var cues: PackedStringArray = []
	var wilt := float(p.get("wilt", 0.0))
	var old_chlor := float(p.get("old_leaf_chlorosis", 0.0))
	var mg_iv := float(p.get("mg_interveinal", 0.0))
	var k_scorch := float(p.get("marginal_scorch", 0.0))
	var p_purple := float(p.get("purple_tint", 0.0))
	var new_chlor := float(p.get("new_leaf_chlorosis", 0.0))
	var tipburn := float(p.get("tipburn", 0.0))
	var ec_claw := float(p.get("ec_claw", 0.0))
	var ber := float(p.get("blossom_end_rot", 0.0))
	var trot := float(p.get("tuber_rot", 0.0))
	var damage := float(p.get("damage", 0.0))

	if wilt >= 0.45:
		cues.append("heavily wilted / drooping")
	elif wilt >= 0.16:
		cues.append("mid-day soft wilt / drooping")
	if old_chlor >= 0.35:
		cues.append("older outer leaves uniformly yellowing")
	elif old_chlor >= 0.16:
		cues.append("older outer leaves paling")
	if mg_iv >= 0.28:
		cues.append("older leaves yellowing between dark veins")
	if k_scorch >= 0.25:
		cues.append("outer leaf margins scorched tan/brown")
	if p_purple >= 0.25:
		cues.append("stunted dark/purplish older leaves")
	if new_chlor >= 0.30:
		cues.append("young inner leaves pale yellow between veins")
	elif new_chlor >= 0.15:
		cues.append("young inner leaves slightly pale")
	if tipburn >= 0.28:
		cues.append("inner young heart leaf tips brown/black necrotic")
	elif tipburn >= 0.12:
		cues.append("faint browning on inner heart leaf tips")
	if ber >= 0.22:
		cues.append("sunken dark leathery patches on blossom ends of fruit")
	if trot >= 0.22:
		cues.append("dull flagging foliage with sour odor near basket lid")
	if ec_claw >= 0.30:
		cues.append("dark glossy cupped/clawed leaves")
	if damage >= 0.30:
		cues.append("visible necrotic patches")
	if cues.is_empty():
		return "Crisp, upright emerald-green foliage"
	return ", ".join(cues).capitalize()


func describe_plant_short(p: Dictionary) -> String:
	if not bool(p.get("alive", true)):
		return "Dead"
	if float(p.get("wilt", 0.0)) >= 0.35:
		return "Wilted"
	match String(p.get("stage", "germinating")):
		"germinating":
			return "Sprout"
		"rosette":
			return "Rosette"
		"vegetative":
			return "Veg"
		"heading":
			return "Heading"
		"flowering":
			return "Flowering"
		"fruiting":
			return "Fruiting"
		"tuber_initiation":
			return "Stolons"
		"bulking":
			return "Bulking"
		"harvestable":
			return "Mature"
		"senescent":
			return "Spent"
		"bolting":
			return "Bolting"
	return "Plant"


# ==============================================================================
# PHYSICS / OPTICS / CHEMISTRY HELPERS
# ==============================================================================

func is_light_on_now(led: Dictionary) -> bool:
	if not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return false
	var photo := float(led["photoperiod_h"])
	if photo <= 0.01:
		return false
	if bool(led.get("tou_daytime_only", false)):
		# Cal's Daytime ROSA TOU schedule locks grow bars strictly inside 08:00-17:00 LMST
		var lmst_h := get_current_lmst_hour()
		var win_len := clampf(photo, 0.0, 9.0)
		return lmst_h >= 8.0 and lmst_h < (8.0 + win_len)
	if photo >= 23.99:
		return true
	if mars_clock_linked:
		var sol_hours := maxf(1.0, world_sol_length_min / 60.0)
		# Align default 16h photoperiod to Martian daytime (06:00 -> 22:00 sol time)
		var hour_of_sol := fposmod((world_minutes_in_sol / 60.0) - 6.0 + float(led["phase_offset_h"]), sol_hours)
		return hour_of_sol < photo
	var hour_of_day := fposmod(sim_hours + float(led["phase_offset_h"]), 24.0)
	return hour_of_day < photo


func get_light_power_w(led: Dictionary) -> float:
	if not is_light_on_now(led):
		return 0.0
	return float(led["rated_watts"]) * (float(led["dimmer_pct"]) / 100.0)


func get_light_for_channel(ch: Dictionary) -> Dictionary:
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		if l["rack_id"] == ch["rack_id"] and int(l["tier_idx"]) == int(ch["tier_idx"]):
			return l
	return {}


func compute_point_ppfd(led: Dictionary, local_x: float, local_z: float, ignore_photoperiod: bool = true) -> float:
	## True 3D line-segment linear LED source physics:
	## Integrates downward Lambertian/reflector irradiance over N evenly spaced sub-emitters
	## along every physical bar segment A -> B, normalized to the fixture's real PPF (umol/s).
	if led.is_empty():
		return 18.0
	if not ignore_photoperiod and not is_light_on_now(led):
		return 0.0
	if not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return 18.0 if ignore_photoperiod else 0.0

	var watts := float(led["rated_watts"]) * (float(led["dimmer_pct"]) / 100.0)
	if watts <= 0.01:
		return 0.0
	var total_ppf := watts * float(led["efficacy_umol_per_j"]) # real total fixture umol/s
	var h := clampf(float(led["height_above_tray_m"]), 0.18, 0.65)
	var bar_len := float(led.get("bar_length_m", 1.34))
	var bar_zs: Array = led.get("bar_z_offsets", [0.0])
	if bar_zs.is_empty():
		bar_zs = [0.0]

	var n_sub := LINEAR_LED_SAMPLES
	var phi_elem := total_ppf / float(bar_zs.size() * n_sub)
	var m := LINEAR_LED_BEAM_M
	# Exact normalized angular intensity constant for downward lobe I(theta) = ((m + 1) / (2 * PI)) * cos^m(theta)
	var lobe_norm := (m + 1.0) / TAU
	var exp_r := m + 3.0
	var h_pow := pow(h, m + 1.0)
	var x_a := -bar_len * 0.5
	var x_b := bar_len * 0.5

	var ppfd_sum := 0.0
	for bz_v in bar_zs:
		var bz := float(bz_v)
		var dz := local_z - bz
		var dz2_h2 := dz * dz + h * h
		for k in range(n_sub):
			var t := (float(k) + 0.5) / float(n_sub)
			var ex := lerpf(x_a, x_b, t)
			var dx := local_x - ex
			var r := sqrt(dx * dx + dz2_h2)
			ppfd_sum += phi_elem * lobe_norm * h_pow / pow(r, exp_r)
	return maxf(0.0, ppfd_sum)


func _ensure_ppfd_cache() -> void:
	if not _ppfd_cache_dirty:
		return
	_ppfd_cache_dirty = false
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var led := get_light_for_channel(ch)
		var n := maxi(int(ch["site_count"]), 1)
		var arr := PackedFloat32Array()
		arr.resize(n)
		if led.is_empty():
			ch["cached_light_id"] = ""
			for i in range(n):
				arr[i] = 18.0
		else:
			ch["cached_light_id"] = String(led["id"])
			var x_offsets: Array = ch.get("site_x_offsets", [])
			var sz := float(ch.get("lane_z_m", 0.0))
			var enabled_now := bool(led["enabled"]) and float(led["dimmer_pct"]) > 0.1
			for i in range(n):
				if not enabled_now:
					arr[i] = 18.0
				else:
					var sx := 0.0
					if not x_offsets.is_empty():
						sx = float(x_offsets[clampi(i, 0, x_offsets.size() - 1)])
					else:
						var frac := 0.5 if n <= 1 else float(i) / float(n - 1)
						sx = lerpf(-0.57, 0.57, frac)
					arr[i] = compute_point_ppfd(led, sx, sz, true)
		ch["cached_site_ppfd"] = arr


func compute_site_ppfd(ch: Dictionary, site_idx: int, ignore_photoperiod: bool = false) -> float:
	_ensure_ppfd_cache()
	var lid := String(ch.get("cached_light_id", ""))
	if lid != "" and lights.has(lid):
		if not ignore_photoperiod and not is_light_on_now(lights[lid]):
			return 0.0
	var arr: PackedFloat32Array = ch.get("cached_site_ppfd", PackedFloat32Array())
	if not arr.is_empty():
		return arr[clampi(site_idx, 0, arr.size() - 1)]
	return 18.0


func compute_channel_center_ppfd(led: Dictionary) -> float:
	if led.is_empty() or not bool(led["enabled"]) or float(led["dimmer_pct"]) <= 0.1:
		return 0.0
	return compute_point_ppfd(led, 0.0, 0.0, true)


func _solve_carbonate_phosphate_ph(alk_eq_l: float, dic_m: float, p_m: float) -> float:
	## 6-iteration bracketed Newton-Raphson solver for real open/closed carbonate + phosphate
	## charge balance: Alk(pH) = DIC*(a1 + 2*a2) + P_T*b2 + Kw/H - H.
	## Naturally exhibits strong buffering near pH 6.2..7.2 AND the real steep low-pH acid cliff (<5.3)!
	var kw := 1.0e-14
	var ka1 := 4.47e-7  # pKa1(H2CO3) = 6.35
	var ka2 := 4.68e-11 # pKa2(HCO3-) = 10.33
	var kp2 := 6.31e-8  # pKa2(H2PO4-) = 7.20
	var dic := maxf(dic_m, 0.00012) # minimum dissolved cabin CO2 even in pure water
	var pt := maxf(p_m, 0.0)

	var lo := 3.2
	var hi := 9.2
	var ph := clampf(6.2 + alk_eq_l * 1200.0, 3.6, 8.6)
	var ln10 := log(10.0)
	for _it in range(7):
		var h := pow(10.0, -ph)
		var denom := h * h + h * ka1 + ka1 * ka2
		var a1 := (h * ka1) / denom
		var a2 := (ka1 * ka2) / denom
		var b2 := kp2 / (h + kp2)
		var f := dic * (a1 + 2.0 * a2) + pt * b2 + (kw / h) - h - alk_eq_l
		if absf(f) < 1.0e-7:
			break
		if f < 0.0:
			lo = ph
		else:
			hi = ph
		# Analytic derivative dAlk/dpH = -ln(10) * h * dAlk/dh (strictly positive everywhere)
		var da1_dh := ka1 * (ka1 * ka2 - h * h) / (denom * denom)
		var da2_dh := -ka1 * ka2 * (2.0 * h + ka1) / (denom * denom)
		var db2_dh := -kp2 / ((h + kp2) * (h + kp2))
		var df_dh := dic * (da1_dh + 2.0 * da2_dh) + pt * db2_dh - (kw / (h * h)) - 1.0
		var df_dph := -ln10 * h * df_dh
		var next_ph := ph - f / maxf(df_dph, 1.0e-12)
		if next_ph <= lo or next_ph >= hi or is_nan(next_ph):
			ph = 0.5 * (lo + hi)
		else:
			ph = next_ph
	return clampf(ph, 3.2, 9.2)


func _compute_ph_avail_packed(ph: float) -> PackedFloat32Array:
	## Hoisted per-reservoir pH availability array aligned to ELEMENTS = [N, P, K, Ca, Mg, S, Fe].
	var arr := PackedFloat32Array()
	arr.resize(7)
	# N, K, S (indices 0, 2, 5)
	var base_avail := 0.55 if (ph < 4.8 or ph > 7.4) else 1.0
	arr[0] = base_avail
	arr[2] = base_avail
	arr[5] = base_avail
	# P (index 1)
	var p_av := 1.0
	if ph > 6.6:
		p_av = clampf(1.0 - (ph - 6.6) * 0.55, 0.18, 1.0)
	elif ph < 5.0:
		p_av = clampf(1.0 - (5.0 - ph) * 0.45, 0.25, 1.0)
	arr[1] = p_av
	# Ca, Mg (indices 3, 4)
	var camg_av := 1.0
	if ph < 5.4:
		camg_av = clampf(1.0 - (5.4 - ph) * 0.55, 0.18, 1.0)
	elif ph > 7.4:
		camg_av = 0.65
	arr[3] = camg_av
	arr[4] = camg_av
	# Fe-EDTA (index 6): chelates hydrolyze sharply above pH 6.3 -> severe lockout above pH 7.1
	var fe_av := 1.0
	if ph > 6.3:
		fe_av = clampf(1.0 - (ph - 6.3) * 1.10, 0.01, 1.0)
	elif ph < 4.5:
		fe_av = 0.70
	arr[6] = fe_av
	return arr


func _recompute_solution_state(r: Dictionary) -> void:
	var vol := float(r["water_l"])
	if vol <= 0.01:
		r["ec_ds_m"] = 0.0
		r["ph"] = 7.0
		return

	# Exact ionic EC from conserved nutrient pools + accumulated NaCl-equivalent ballast salts
	var ec_raw := 0.0
	for e in ELEMENTS:
		var c_mm := (float(r["ions_mol"][e]) / vol) * 1000.0
		ec_raw += c_mm * float(ION_CONDUCTIVITY_DS_PER_MM[e])
	var ballast_mm := (float(r.get("ballast_mol", 0.0)) / vol) * 1000.0
	ec_raw += ballast_mm * BALLAST_CONDUCTIVITY_DS_PER_MM
	r["ec_ds_m"] = ec_raw * EC_ACTIVITY_FACTOR

	# Physical carbonate + phosphate equilibrium pH (with real low-pH acid titration cliff)
	var alk_eq_l := (float(r["alkalinity_meq"]) / vol) * 0.001
	var dic_m := float(r.get("dic_mol", vol * UTILITY_WATER_DIC_MOL_L)) / vol
	var p_m := float(r["ions_mol"]["P"]) / vol
	r["ph"] = _solve_carbonate_phosphate_ph(alk_eq_l, dic_m, p_m)


func _recompute_instant_power() -> void:
	var w := 0.0
	for led_id: String in lights:
		w += get_light_power_w(lights[led_id])
	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		if bool(r["pump_on"]) and not bool(r["pump_fault"]):
			w += float(r["pump_watts"])
		if bool(r["peristaltic_installed"]):
			w += 3.5 + float(r["peristaltic_active_w"])
	for bid: String in germination_baths:
		var gb: Dictionary = germination_baths[bid]
		if bool(gb.get("aerator_on", false)):
			w += float(gb.get("aerator_watts", 2.5))
		if bool(gb.get("light_on", false)):
			w += float(gb.get("light_watts", 12.0))
	w += float(autoclave.get("active_watts", 0.0))
	current_power_w = w


func _record_utility_sample(water_l: float, energy_kwh: float, sample_h: float = -1.0) -> void:
	if water_l <= 0.0 and energy_kwh <= 0.0:
		return
	var ts := sim_hours if sample_h < 0.0 else maxf(0.0, sample_h)
	var bucket_h := floorf(ts)
	if not _utility_history.is_empty():
		var last: Dictionary = _utility_history[_utility_history.size() - 1]
		if absf(float(last["h"]) - bucket_h) < 0.01:
			last["water_l"] = float(last["water_l"]) + water_l
			last["energy_kwh"] = float(last["energy_kwh"]) + energy_kwh
		elif bucket_h > float(last["h"]):
			_utility_history.append({"h": bucket_h, "water_l": water_l, "energy_kwh": energy_kwh})
		else:
			var merged := false
			for i in range(_utility_history.size() - 1, -1, -1):
				var entry: Dictionary = _utility_history[i]
				if absf(float(entry["h"]) - bucket_h) < 0.01:
					entry["water_l"] = float(entry["water_l"]) + water_l
					entry["energy_kwh"] = float(entry["energy_kwh"]) + energy_kwh
					merged = true
					break
			if not merged:
				_utility_history.append({"h": bucket_h, "water_l": water_l, "energy_kwh": energy_kwh})
	else:
		_utility_history.append({"h": bucket_h, "water_l": water_l, "energy_kwh": energy_kwh})

	_prune_utility_history()


func _prune_utility_history() -> void:
	var cutoff := sim_hours - UTILITY_HISTORY_MAX_HOURS
	while not _utility_history.is_empty() and (float(_utility_history[0]["h"]) + 1.0) < cutoff:
		_utility_history.remove_at(0)


func _sum_utility_window(window_h: float) -> Dictionary:
	var w_sum := 0.0
	var e_sum := 0.0
	var win_start := sim_hours - window_h
	for entry: Dictionary in _utility_history:
		var b0 := float(entry["h"])
		var b1 := b0 + 1.0
		if b1 <= win_start:
			continue
		var frac := 1.0
		if b0 < win_start:
			frac = clampf(b1 - win_start, 0.0, 1.0)
		w_sum += float(entry["water_l"]) * frac
		e_sum += float(entry["energy_kwh"]) * frac
	return {"water_l": w_sum, "energy_kwh": e_sum}


func _compute_duty_average_power_w() -> float:
	## 24-hour duty-cycle average steady electrical load (accounts for LED photoperiod schedules).
	var w := 0.0
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		if bool(l["enabled"]) and float(l["dimmer_pct"]) > 0.1:
			var duty := clampf(float(l["photoperiod_h"]) / 24.0, 0.0, 1.0)
			w += float(l["rated_watts"]) * (float(l["dimmer_pct"]) / 100.0) * duty
	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		if bool(r["pump_on"]) and not bool(r["pump_fault"]):
			w += float(r["pump_watts"])
		if bool(r["peristaltic_installed"]):
			w += 3.5
	for bid: String in germination_baths:
		var gb: Dictionary = germination_baths[bid]
		if bool(gb.get("aerator_on", false)):
			w += float(gb.get("aerator_watts", 2.5))
		if bool(gb.get("light_on", false)):
			w += float(gb.get("light_watts", 12.0))
	return w


func get_utility_consumption_report() -> Dictionary:
	## Rolling Water (L) & Electricity (W / kWh) consumption telemetry across 1h, 24h, 7d, 30d & All-Time.
	_recompute_instant_power()
	_prune_utility_history()
	var avg_w := _compute_duty_average_power_w()
	var s_1h := _sum_utility_window(1.0)
	var s_24h := _sum_utility_window(24.0)
	var s_7d := _sum_utility_window(168.0)
	var s_30d := _sum_utility_window(720.0)
	return {
		"current_power_w": current_power_w,
		"average_power_w": avg_w,
		"projected_kwh_per_hour": avg_w / 1000.0,
		"projected_kwh_per_day": (avg_w * 24.0) / 1000.0,
		"projected_kwh_per_week": (avg_w * 168.0) / 1000.0,
		"projected_kwh_per_month": (avg_w * 720.0) / 1000.0,
		"water_1h": float(s_1h["water_l"]),
		"water_24h": float(s_24h["water_l"]),
		"water_7d": float(s_7d["water_l"]),
		"water_30d": float(s_30d["water_l"]),
		"water_total": total_water_drawn_l,
		"energy_1h": float(s_1h["energy_kwh"]),
		"energy_24h": float(s_24h["energy_kwh"]),
		"energy_7d": float(s_7d["energy_kwh"]),
		"energy_30d": float(s_30d["energy_kwh"]),
		"energy_total": total_energy_kwh,
		"transpired_total_l": total_transpired_l,
		"dumped_total_l": total_water_dumped_l,
		"elapsed_hours": sim_hours,
	}


# ==============================================================================
# SIMULATION STEPPING & BUNK SKIP WITH ALERT INTERRUPTS
# ==============================================================================

func sync_mars_clock(sol: int, minutes_in_sol: float, sol_length_min: float, rate_min_per_sec: float, is_paused: bool) -> void:
	mars_clock_linked = true
	world_sol = maxi(1, sol)
	world_sol_length_min = maxf(60.0, sol_length_min)
	world_minutes_in_sol = fposmod(minutes_in_sol, world_sol_length_min)
	world_time_scale_min_per_sec = maxf(0.0, rate_min_per_sec)
	paused = is_paused
	time_scale = world_time_scale_min_per_sec * 60.0
	_recompute_instant_power()


func advance_world_hours(delta_h: float) -> void:
	if delta_h <= 0.0:
		_recompute_instant_power()
		return
	_accum_hours += delta_h
	while _accum_hours >= 1.0:
		_accum_hours -= 1.0
		step_hour(1.0)
	# Step continuously in ~1-minute slices (~0.015h = ~0.18s real time at 5 min/s) for smooth live progression
	if _accum_hours >= 0.015:
		var step := _accum_hours
		_accum_hours = 0.0
		step_hour(step)
	else:
		_recompute_instant_power()


func tick_realtime(delta_s: float) -> void:
	if paused or time_scale <= 0.0:
		_recompute_instant_power()
		return
	var dh := (delta_s * time_scale) / 3600.0
	_accum_hours += dh
	# Step in crisp hourly increments for deterministic chemistry/growth; advance partial clock smoothly
	while _accum_hours >= 1.0:
		_accum_hours -= 1.0
		step_hour(1.0)
	if _accum_hours >= 0.05 and time_scale >= 60.0:
		var step := _accum_hours
		_accum_hours = 0.0
		step_hour(step)
	else:
		_recompute_instant_power()


func bunk_skip(hours: float) -> Dictionary:
	var target_h := maxf(hours, 0.0)
	var elapsed := 0.0
	var interrupted := false
	var interrupt_reason := ""
	var initial_alerts := alerts.size()

	while elapsed < target_h:
		var dt := minf(1.0, target_h - elapsed)
		step_hour(dt)
		elapsed += dt
		if alerts.size() > initial_alerts:
			var latest: Dictionary = alerts[alerts.size() - 1]
			if bool(latest.get("interrupt", false)):
				interrupted = true
				interrupt_reason = String(latest.get("message", "Lab alert"))
				active_alert = latest
				break

	return {
		"requested_h": target_h,
		"elapsed_h": elapsed,
		"interrupted": interrupted,
		"reason": interrupt_reason,
	}


func bunk_skip_sols(sols: float) -> Dictionary:
	## Advance simulation by a multiple of Martian sols (1 sol = 24h 37m = 1477/60 h).
	return bunk_skip(maxf(sols, 0.0) * MARS_SOL_HOURS)


func step_hour(dt_h: float) -> void:
	if dt_h <= 0.0:
		return
	sim_hours += dt_h
	if mars_clock_linked:
		world_minutes_in_sol += dt_h * 60.0
		while world_minutes_in_sol >= world_sol_length_min:
			world_minutes_in_sol -= world_sol_length_min
			world_sol += 1

	_ensure_ppfd_cache()

	# Hoist cabin-wide climate modifiers once per step (zero redundant per-plant exp/pow work)
	var vpd_kpa := compute_vpd_kpa(cabin_temp_c, cabin_rh)
	var f_co2 := clampf((cabin_co2_ppm / (cabin_co2_ppm + 380.0)) / (1000.0 / 1380.0), 0.25, 1.20)
	var f_temp := clampf(1.0 - pow((cabin_temp_c - 22.5) / 14.0, 2.0), 0.15, 1.0)

	# Gradual deterministic handheld probe calibration drift over time (~+0.037 pH/week, -1.7% EC/week)
	handheld_probe["hours_since_cal"] = float(handheld_probe.get("hours_since_cal", 0.0)) + dt_h
	handheld_probe["ph_drift"] = clampf(float(handheld_probe.get("ph_drift", 0.0)) + 0.00022 * dt_h, -1.2, 1.2)
	handheld_probe["ec_drift_factor"] = clampf(float(handheld_probe.get("ec_drift_factor", 1.0)) - 0.00010 * dt_h, 0.72, 1.25)

	# 1. Accumulate power for lights, all placed mini-DWC germination trays, and benchtop steam autoclave
	var step_w := 0.0
	step_w += _step_germination_bath(dt_h)
	step_w += _step_autoclave(dt_h)
	var light_on_cache := {}
	for led_id: String in lights:
		var l: Dictionary = lights[led_id]
		var on_now := is_light_on_now(l)
		light_on_cache[led_id] = on_now
		var lw := float(l["rated_watts"]) * (float(l["dimmer_pct"]) / 100.0) if on_now else 0.0
		step_w += lw
		if lw > 0.0:
			l["operating_h"] = float(l["operating_h"]) + dt_h

	# Pre-count connected channels and living root dry biomass per reservoir (1 linear pass)
	var res_ch_count := {}
	var res_root_kg := {}
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var rid := String(ch["reservoir_id"])
		if rid == "" or not reservoirs.has(rid):
			continue
		res_ch_count[rid] = int(res_ch_count.get(rid, 0)) + 1
		var rkg := float(res_root_kg.get(rid, 0.0))
		for pid: String in ch["site_plants"]:
			if pid != "" and plants.has(pid):
				var pl: Dictionary = plants[pid]
				if bool(pl["alive"]):
					rkg += float(pl["dry_kg"]) * float(pl["root_frac"])
		res_root_kg[rid] = rkg

	# 2. Update reservoirs: pumps, mixing, turbidity, thermal mass, Benson-Krause DO/BOD, Pythium, inline drift, rule doser
	var ph_avail_by_res := {}
	var default_ph_avail := _compute_ph_avail_packed(7.0)
	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		r["peristaltic_active_w"] = 0.0
		r["peristaltic_head_active"] = [false, false, false, false]
		var vol := float(r["water_l"])
		var has_water := vol > 0.15
		var pump_running := bool(r["pump_on"]) and not bool(r["pump_fault"])

		if pump_running:
			step_w += float(r["pump_watts"])
			r["pump_wear_h"] = float(r["pump_wear_h"]) + dt_h
			if not has_water:
				r["pump_dry_h"] = float(r["pump_dry_h"]) + dt_h
				if float(r["pump_dry_h"]) >= 2.0:
					r["pump_fault"] = true
					r["pump_on"] = false
					pump_running = false
					_push_alert("pump_dry_fault", "%s pump seized from running dry!" % r["label"], true, res_id)
			else:
				r["pump_dry_h"] = maxf(0.0, float(r["pump_dry_h"]) - dt_h * 0.5)

		# Effective pump hydraulics (degraded by chalky precipitate intake fouling)
		var fouling := clampf(float(r.get("precipitate_g", 0.0)) / 10.0, 0.0, 0.65)
		r["intake_fouling"] = fouling
		var eff_flow := float(r["pump_flow_lpm"]) * (1.0 - fouling)
		r["effective_flow_lpm"] = eff_flow
		var n_ch := maxi(1, int(res_ch_count.get(res_id, 1)))
		var flow_per_ch := (eff_flow / float(n_ch)) if (pump_running and has_water) else 0.0

		# Concentrate mixing dilution (fast ~1.4 min tau when pump runs; near-stagnant when pump off)
		var mix_tau := 0.024 if (pump_running and has_water and vol >= 1.5) else 6.0
		var mix_decay := exp(-dt_h / mix_tau)
		r["unmixed_a_ml"] = float(r.get("unmixed_a_ml", 0.0)) * mix_decay
		r["unmixed_b_ml"] = float(r.get("unmixed_b_ml", 0.0)) * mix_decay
		if float(r["unmixed_a_ml"]) < 0.05:
			r["unmixed_a_ml"] = 0.0
		if float(r["unmixed_b_ml"]) < 0.05:
			r["unmixed_b_ml"] = 0.0

		# Suspended milky turbidity settles slowly onto floor, but circulating flow keeps fine haze visible
		var ppt_g := float(r.get("precipitate_g", 0.0))
		var turb_floor := clampf(ppt_g * 0.14, 0.0, 0.65) if (pump_running and has_water) else clampf(ppt_g * 0.05, 0.0, 0.25)
		var cur_turb := float(r.get("turbidity", 0.0))
		r["turbidity"] = lerpf(cur_turb, maxf(turb_floor, cur_turb * 0.0), clampf(dt_h * 0.08, 0.0, 1.0)) if cur_turb > turb_floor else lerpf(cur_turb, turb_floor, clampf(dt_h * 0.20, 0.0, 1.0))

		# Volume-scaled solution thermal inertia (smaller tanks swing temperature faster)
		var target_t := cabin_temp_c + (0.65 if (pump_running and has_water) else 0.0)
		var thermal_rate := clampf(dt_h * (6.0 / maxf(vol, 3.0)), 0.0, 1.0)
		r["temp_c"] = lerpf(float(r["temp_c"]), target_t, thermal_rate)

		# Benson-Krause freshwater O2 saturation (mg/L) + Q10=2 root/microbial BOD + flow/air-stone reaeration
		var tc := float(r["temp_c"])
		var sat_do := clampf(14.62 - 0.3898 * tc + 0.006969 * tc * tc - 0.00005897 * tc * tc * tc, 5.0, 12.5)
		var root_kg := float(res_root_kg.get(res_id, 0.0))
		var q10 := pow(2.0, (tc - 20.0) / 10.0)
		var bod_rate := ((root_kg * 1000.0 * 2.4 + 0.06 * maxf(vol, 1.0)) * q10) / maxf(vol, 1.0)
		var is_dwc_res := bool(r.get("is_dwc", false))
		var reaerate_k := 0.03
		if is_dwc_res:
			reaerate_k = 1.65 if (pump_running and has_water) else 0.035
		else:
			reaerate_k = (0.32 + 1.18 * clampf(flow_per_ch / 0.80, 0.0, 1.4)) if (pump_running and has_water) else 0.03
		var do_now := float(r["do_mg_l"])
		if has_water:
			var eq_do := clampf(sat_do - (bod_rate / maxf(reaerate_k, 0.04)), 0.4, sat_do)
			r["do_mg_l"] = clampf(lerpf(do_now, eq_do, clampf(dt_h * (reaerate_k + 0.10), 0.0, 1.0)), 0.3, sat_do)
		else:
			r["do_mg_l"] = 0.0

		# Pythium root-rot pathogen dynamics: warm (>24.5 C) and/or low-DO (<5.0 mg/L) tanks colonize rapidly
		var cur_pyth := float(r.get("pythium_load", 0.0))
		var do_cur := float(r["do_mg_l"])
		var pyth_drive := 0.0
		if has_water:
			if tc > 24.5:
				pyth_drive += (tc - 24.5) * 0.0055
			if do_cur < 5.2:
				pyth_drive += (5.2 - do_cur) * 0.0045
			if not pump_running and tc > 22.0:
				pyth_drive += 0.0035
			if pyth_drive > 0.0:
				var growth_boost := 1.0 + cur_pyth * 2.5
				r["pythium_load"] = clampf(cur_pyth + pyth_drive * growth_boost * dt_h, 0.0, 1.0)
			elif tc <= 22.0 and do_cur >= 7.2 and pump_running:
				r["pythium_load"] = maxf(0.0, cur_pyth - 0.0015 * dt_h)

		# Inline peristaltic probe calibration drift (faster in warm/cloudy/high-EC tanks)
		if bool(r["peristaltic_installed"]):
			step_w += 3.5 # controller standby
			if has_water:
				var dirty_mult := 1.0 + float(r.get("turbidity", 0.0)) * 3.0 + (0.6 if tc > 25.0 else 0.0)
				r["inline_hours_since_cal"] = float(r.get("inline_hours_since_cal", 0.0)) + dt_h
				r["inline_ph_drift"] = clampf(float(r.get("inline_ph_drift", 0.0)) + 0.00028 * dirty_mult * dt_h, -1.2, 1.2)
				r["inline_ec_drift_factor"] = clampf(float(r.get("inline_ec_drift_factor", 1.0)) - 0.00012 * dirty_mult * dt_h, 0.72, 1.25)
			if bool(r["peristaltic_enabled"]) and has_water and float(r["peristaltic_tube_wear"]) < 100.0:
				var dosed_any := _run_peristaltic_step(r, dt_h, pump_running)
				if dosed_any:
					r["peristaltic_active_w"] = 14.0
					step_w += 14.0

		ph_avail_by_res[res_id] = _compute_ph_avail_packed(float(r["ph"]))

	# 3. Update NFT channel film wetness & step every living plant
	var transp_before := total_transpired_l
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var res_id := String(ch["reservoir_id"])
		var has_flow := false
		var r: Dictionary = {}
		var ch_flow := 0.0
		var ph_avail: PackedFloat32Array = default_ph_avail
		if res_id != "" and reservoirs.has(res_id):
			r = reservoirs[res_id]
			if bool(r["pump_on"]) and not bool(r["pump_fault"]) and float(r["water_l"]) > 0.15:
				has_flow = true
				var n_ch := maxi(1, int(res_ch_count.get(res_id, 1)))
				ch_flow = float(r.get("effective_flow_lpm", r["pump_flow_lpm"])) / float(n_ch)
			ph_avail = ph_avail_by_res.get(res_id, default_ph_avail)
		ch["flow_lpm"] = ch_flow

		var prev_wet := float(ch["root_wetness"])
		var is_dwc_ch := bool(ch.get("is_dwc", false))
		if is_dwc_ch:
			# Deep Water Culture: roots hang directly in static/aerated bath — stays wet as long as waterline >= min_root_water_l
			# (even if air pump fails, roots stay wet and suffer DO hypoxia instead of rapid 3.5h NFT desiccation!)
			var dwc_vol := float(r.get("water_l", 0.0)) if not r.is_empty() else 0.0
			var min_rl := float(r.get("min_root_water_l", 4.0)) if not r.is_empty() else 4.0
			var target_dwc_wet := clampf(dwc_vol / maxf(min_rl, 1.0), 0.0, 1.0)
			ch["root_wetness"] = lerpf(prev_wet, target_dwc_wet, clampf(dt_h * 1.2, 0.0, 1.0))
			if prev_wet >= 0.55 and float(ch["root_wetness"]) < 0.55 and _channel_has_living_plants(ch):
				_push_alert("dwc_low_water", "%s waterline dropped below hanging roots (%.1f L left)!" % [ch["label"], dwc_vol], true, ch_id)
		else:
			# Check for oversized tomato/potato root balls clogging narrow 110mm NFT gully
			var max_clog := 0.0
			for pid_c: String in ch["site_plants"]:
				if pid_c != "" and plants.has(pid_c):
					max_clog = maxf(max_clog, float(plants[pid_c].get("nft_root_clog", 0.0)))
			ch["nft_clog"] = max_clog
			ch_flow *= (1.0 - max_clog * 0.65)
			ch["flow_lpm"] = ch_flow
			if has_flow:
				# Optimal NFT film requires >= ~0.45 L/min/channel; starved flow limits equilibrium wetness
				var target_wet := clampf(ch_flow / 0.50, 0.35, 1.0)
				ch["root_wetness"] = lerpf(prev_wet, target_wet, clampf(dt_h * 1.5, 0.0, 1.0)) if prev_wet > target_wet else minf(target_wet, prev_wet + dt_h * 1.5)
			else:
				# NFT thin film has almost zero root buffer — drains & dries within ~3.5 hours!
				ch["root_wetness"] = maxf(0.0, prev_wet - dt_h * 0.28)
				if prev_wet >= 0.45 and float(ch["root_wetness"]) < 0.45 and _channel_has_living_plants(ch):
					_push_alert("nft_dry_roots", "%s has no NFT flow — roots are drying rapidly!" % ch["label"], true, ch_id)

		var cached_lid := String(ch.get("cached_light_id", ""))
		var led_on_now := (cached_lid == "") or bool(light_on_cache.get(cached_lid, false))
		var ch_photoperiod := float(lights[cached_lid]["photoperiod_h"]) if (cached_lid != "" and lights.has(cached_lid)) else 12.0
		var cached_ppfds: PackedFloat32Array = ch.get("cached_site_ppfd", PackedFloat32Array())

		for site_idx in range(int(ch["site_count"])):
			var pid := String(ch["site_plants"][site_idx])
			if pid != "" and plants.has(pid):
				var site_ppfd := 0.0
				if led_on_now:
					site_ppfd = cached_ppfds[site_idx] if site_idx < cached_ppfds.size() else 18.0
				_step_plant(plants[pid], ch, r, dt_h, ph_avail, site_ppfd, vpd_kpa, f_co2, f_temp, ch_photoperiod)

	# 4. Recompute reservoir chemistry, uncertified basalt wool CaO/FeO leachate drift & critical alerts
	var tessa_certified_now := earth_mode or (economy != null and economy.is_unlock_active("tessa_leachate_certified"))
	var res_has_uncert_basalt := {}
	if not tessa_certified_now:
		for ch_id_b: String in channels:
			var ch_b: Dictionary = channels[ch_id_b]
			var rid_b := String(ch_b.get("reservoir_id", ""))
			if rid_b == "":
				continue
			for pid_b: String in ch_b.get("site_plants", []):
				if pid_b != "" and plants.has(pid_b):
					var pl_b: Dictionary = plants[pid_b]
					if bool(pl_b.get("alive", false)) and String(pl_b.get("plug_material", "earth")) == "basalt" and not bool(pl_b.get("plug_certified", true)):
						res_has_uncert_basalt[rid_b] = true
						break

	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		var old_ph := float(r["ph"])
		_recompute_solution_state(r)
		# Raw uncertified Martian Basalt Wool leaches mild CaO/FeO alkalinity (+0.18 pH/sol) until Tessa certifies rinse protocol!
		if bool(res_has_uncert_basalt.get(res_id, false)) and float(r["water_l"]) > 0.15:
			var vol_b := float(r["water_l"])
			var cur_ph_b := float(r["ph"])
			var target_ph_b := minf(8.4, cur_ph_b + (0.18 / MARS_SOL_HOURS) * dt_h)
			if target_ph_b > cur_ph_b + 1e-5:
				var dic_m_b := float(r.get("dic_mol", vol_b * UTILITY_WATER_DIC_MOL_L)) / vol_b
				var p_m_b := float(r["ions_mol"]["P"]) / vol_b
				var alk_lo := float(r["alkalinity_meq"])
				var alk_hi := alk_lo + maxf(0.25, vol_b * 0.45)
				for _it in range(14):
					var alk_mid := 0.5 * (alk_lo + alk_hi)
					var ph_mid := _solve_carbonate_phosphate_ph((alk_mid / vol_b) * 0.001, dic_m_b, p_m_b)
					if ph_mid < target_ph_b:
						alk_lo = alk_mid
					else:
						alk_hi = alk_mid
				r["alkalinity_meq"] = 0.5 * (alk_lo + alk_hi)
				_recompute_solution_state(r)
		if float(r["water_l"]) > 0.15 and float(r["ph"]) > old_ph + 0.002:
			if float(r["ph"]) >= 6.25 and _reservoir_has_living_plants(res_id):
				r["ph_drift_observed"] = true
		if _reservoir_has_living_plants(res_id):
			if float(r["water_l"]) <= 0.35:
				_push_alert("dry_tank", "%s is nearly dry (%.2f L left)!" % [r["label"], float(r["water_l"])], true, res_id)
			elif float(r["ph"]) >= 6.85 or float(r["ph"]) <= 4.75:
				_push_alert("ph_critical", "%s pH drifted out of safe band (pH %.2f)!" % [r["label"], float(r["ph"])], true, res_id)

	var step_kwh := (step_w * dt_h) / 1000.0
	current_power_w = step_w
	total_energy_kwh += step_kwh
	if step_kwh > 0.0:
		_record_utility_sample(0.0, step_kwh, maxf(0.0, sim_hours - dt_h * 0.5))
	else:
		_prune_utility_history()
	if economy != null and not earth_mode:
		var transp_step := maxf(0.0, total_transpired_l - transp_before)
		if transp_step > 0.0:
			economy.record_transpiration_credit(transp_step)
		economy.record_power_step(step_kwh, get_current_lmst_hour(), dt_h, get_current_sol())
	_evaluate_protocols()


func _run_peristaltic_step(r: Dictionary, dt_h: float, pump_running: bool) -> bool:
	## Explicit rule-based action-trigger peristaltic dosing controller with configurable probe polling cadence.
	## Reads the reservoir's inline EC/pH probes (including calibration drift!) on each poll interval
	## (default 30 min) or while any enabled rule is finishing an active stagger delay, and fires each
	## enabled user-configured IF <metric> <op> <threshold> THEN DOSE <channel> <mL> rule,
	## respecting per-rule cooldowns, stagger/mixing delays, dry jugs, and tubing wear.
	var dosed := false
	var head_active: Array[bool] = [false, false, false, false]
	r["peristaltic_head_active"] = head_active
	var vol := float(r["water_l"])
	if vol <= 0.15 or dt_h <= 0.0:
		return false
	var wear := float(r["peristaltic_tube_wear"])
	if wear >= 100.0:
		return false

	var rules: Array = r.get("dosing_rules", [])
	if rules.is_empty():
		return false

	var poll_interval_min := clampf(float(r.get("peristaltic_poll_interval_min", 30.0)), 5.0, 180.0)
	var last_poll_h := float(r.get("peristaltic_last_poll_h", -999.0))
	var poll_due := (sim_hours - last_poll_h) * 60.0 >= poll_interval_min - 0.01
	var has_pending := false
	for rule_chk: Dictionary in rules:
		if bool(rule_chk.get("enabled", true)) and float(rule_chk.get("pending_since_h", -1.0)) >= 0.0:
			has_pending = true
			break
	if not poll_due and not has_pending:
		return false
	if poll_due:
		r["peristaltic_last_poll_h"] = sim_hours

	# Silicone tubing wear gradually degrades delivery efficiency (1.0 -> 0.65 before 100% rupture)
	var wear_eff := lerpf(1.0, 0.65, clampf(wear / 100.0, 0.0, 1.0))
	# Evaluate rules against the controller's inline probes (which drift if not calibrated!)
	var measured_ec := get_inline_measured_ec(r)
	var measured_ph := get_inline_measured_ph(r)

	# Ollie (H3 B-02) v2.0 Phase-Aware Doser Firmware:
	# (a) Auto-enforces gypsum mixing cooldown between Part A & Part B (zero gypsum precipitate!),
	# (b) Adapts target EC, pH upper band, and Part A/B dose ratios automatically to dominant crop growth stage!
	var v2_active := bool(r.get("doser_firmware_v2", false))
	var v2_profile: Dictionary = {}
	if v2_active:
		v2_profile = get_reservoir_v2_crop_profile(String(r["id"]))
		r["doser_v2_active_phase"] = String(v2_profile["phase_label"])
		r["peristaltic_target_ec"] = float(v2_profile["target_ec"])
		r["peristaltic_target_ph"] = float(v2_profile["target_ph"])
	var fired_a_this_step := false
	var fired_b_this_step := false

	for rule: Dictionary in rules:
		if not bool(rule.get("enabled", true)):
			rule["pending_since_h"] = -1.0
			continue
		if not poll_due and float(rule.get("pending_since_h", -1.0)) < 0.0:
			continue
		var metric := String(rule.get("metric", "ec"))
		var op := String(rule.get("op", "<"))
		var thr := float(rule.get("threshold", 1.15))
		var ch_key := String(rule.get("channel", "part_a"))
		var dose_ml := float(rule.get("dose_ml", 10.0))
		var cd_min := float(rule.get("cooldown_min", 15.0))
		var delay_min := float(rule.get("delay_min", 0.0))

		if v2_active:
			if metric == "ec" and op == "<":
				thr = float(v2_profile["target_ec"])
			elif metric == "ph" and op == ">":
				thr = float(v2_profile["acid_band"])
			if ch_key == "part_a":
				dose_ml *= float(v2_profile["part_a_ratio"])
			elif ch_key == "part_b":
				dose_ml *= float(v2_profile["part_b_ratio"])
				# Auto-enforce at least 6 min circulation mixing cooldown between Part A and Part B
				delay_min = maxf(delay_min, 6.0)

		# Cooldown lockout check (minutes since this rule last fired)
		var since_fire_min := (sim_hours - float(rule.get("last_fired_h", -999.0))) * 60.0
		if since_fire_min < cd_min - 0.01:
			continue

		var val := measured_ec if metric == "ec" else measured_ph
		var triggered := (val < thr) if op == "<" else (val > thr)
		if not triggered:
			rule["pending_since_h"] = -1.0
			continue

		# Ollie v2.0 Gypsum Mixing Safety Interlock: never collide unmixed Part A and Part B!
		if v2_active and (ch_key == "part_a" or ch_key == "part_b"):
			var opp_unmixed := float(r.get("unmixed_a_ml", 0.0)) if ch_key == "part_b" else float(r.get("unmixed_b_ml", 0.0))
			var opp_fired := fired_a_this_step if ch_key == "part_b" else fired_b_this_step
			if opp_unmixed > MIX_SAFE_THRESHOLD_ML or opp_fired:
				if not pump_running or vol < 1.5:
					# Refuse A/B dosing into stagnant tank where concentrate cannot mix safely
					continue
				var safe_wait_h := maxf(6.0, delay_min) / 60.0
				if dt_h + 1e-6 >= safe_wait_h:
					# Coarse bunk-skip tick: circulation pump clears unmixed opposite concentrate before dosing!
					var mix_clear := exp(-safe_wait_h / 0.024)
					r["unmixed_a_ml"] = float(r.get("unmixed_a_ml", 0.0)) * mix_clear
					r["unmixed_b_ml"] = float(r.get("unmixed_b_ml", 0.0)) * mix_clear
					if float(r["unmixed_a_ml"]) < MIX_SAFE_THRESHOLD_ML:
						r["unmixed_a_ml"] = 0.0
					if float(r["unmixed_b_ml"]) < MIX_SAFE_THRESHOLD_ML:
						r["unmixed_b_ml"] = 0.0
				else:
					# Fine live tick: hold pending until real circulation mixing drops opposite concentrate < 2.0 mL!
					if float(rule.get("pending_since_h", -1.0)) < 0.0:
						rule["pending_since_h"] = sim_hours
					continue

		# Stagger / mixing delay check:
		# On fine live ticks (dt_h < delay), count real elapsed sim minutes in pending_since_h.
		# On coarse bunk-skip ticks (dt_h >= delay), apply circulation mixing decay for delay_min
		# before firing so properly staggered Part A + Part B rules mix cleanly at all time scales!
		if delay_min > 0.01:
			var delay_h := delay_min / 60.0
			if dt_h + 1e-6 >= delay_h:
				if pump_running and vol >= 1.5 and (ch_key == "part_a" or ch_key == "part_b"):
					var mix_f := exp(-delay_h / 0.024)
					r["unmixed_a_ml"] = float(r.get("unmixed_a_ml", 0.0)) * mix_f
					r["unmixed_b_ml"] = float(r.get("unmixed_b_ml", 0.0)) * mix_f
			else:
				var p_since := float(rule.get("pending_since_h", -1.0))
				if p_since < 0.0:
					rule["pending_since_h"] = sim_hours
					continue
				if (sim_hours - p_since) * 60.0 < delay_min - 0.01:
					continue

		# Execute physical dose against real chemistry engine (no hidden black-box overrides!)
		var head_idx := 0
		var wear_rate := 0.004
		match ch_key:
			"part_a":
				head_idx = 0
				wear_rate = 0.004
			"part_b":
				head_idx = 1
				wear_rate = 0.004
			"ph_down":
				head_idx = 2
				wear_rate = 0.006
			"ph_up":
				head_idx = 3
				wear_rate = 0.006

		var actual := dose_reservoir_from_jug(r["id"], ch_key, dose_ml * wear_eff, false, false)
		if actual > 0.0:
			dosed = true
			head_active[head_idx] = true
			if ch_key == "part_a":
				fired_a_this_step = true
			elif ch_key == "part_b":
				fired_b_this_step = true
			rule["last_fired_h"] = sim_hours
			rule["pending_since_h"] = -1.0
			rule["fired_count"] = int(rule.get("fired_count", 0)) + 1
			r["peristaltic_tube_wear"] = minf(100.0, float(r["peristaltic_tube_wear"]) + actual * wear_rate)
			match ch_key:
				"part_a":
					r["peristaltic_dosed_a_ml"] = float(r.get("peristaltic_dosed_a_ml", 0.0)) + actual
				"part_b":
					r["peristaltic_dosed_b_ml"] = float(r.get("peristaltic_dosed_b_ml", 0.0)) + actual
				"ph_down":
					r["peristaltic_dosed_ph_ml"] = float(r.get("peristaltic_dosed_ph_ml", 0.0)) + actual
				"ph_up":
					r["peristaltic_dosed_ph_up_ml"] = float(r.get("peristaltic_dosed_ph_up_ml", 0.0)) + actual
			# Re-sample inline probes after firing so subsequent rules on the same step see updated chemistry
			# (except EC rules staggered at delay 0 still fire if EC remains below threshold -> emergent A+B collision!)
			if ch_key == "ph_down" or ch_key == "ph_up":
				measured_ph = get_inline_measured_ph(r)

	r["peristaltic_head_active"] = head_active
	return dosed


func _step_plant(p: Dictionary, ch: Dictionary, r: Dictionary, dt_h: float, ph_avail: PackedFloat32Array, ppfd: float, vpd_kpa: float, f_co2: float, f_temp: float, photoperiod_h: float) -> void:
	if not bool(p["alive"]):
		return

	var age_h := float(p["age_h"]) + dt_h
	p["age_h"] = age_h
	var age_days := age_h / 24.0
	var p_gp := float(p.get("germ_progress", 0.0))
	if p_gp < 1.0:
		var p_emerge_h := maxf(8.0, GERM_BASE_EMERGE_H + float(p.get("germ_offset_h", 0.0)))
		if age_h >= p_emerge_h:
			p_gp = clampf(0.05 + ((age_h - p_emerge_h) / 48.0) * 0.95, 0.05, 1.0)
			p["germ_progress"] = p_gp
			if p_gp >= 0.05 and not earth_mode and not first_mars_sprout_logged:
				_record_first_mars_sprout(String(ch["id"]), int(p.get("site_idx", 0)), String(p.get("crop_key", "lettuce")))
	p["last_ppfd"] = ppfd

	# Rolling 24h Daily Light Integral (mol/m2/d)
	var inst_dli := ppfd * 0.0864
	p["dli_24h"] = lerpf(float(p.get("dli_24h", 14.0)), inst_dli, clampf(dt_h / 24.0, 0.0, 1.0))

	# Thermal time GDD above 4 C base (accelerated by heat >25 C or long-day photoperiod >18 h -> premature bolting!)
	var bolt_mult := 1.0
	if cabin_temp_c > 25.0:
		bolt_mult += (cabin_temp_c - 25.0) * 0.28
	if photoperiod_h > 18.0:
		bolt_mult += (photoperiod_h - 18.0) * 0.14
	p["gdd_c_h"] = float(p.get("gdd_c_h", 0.0)) + maxf(0.0, cabin_temp_c - LETTUCE_T_BASE_C) * dt_h * bolt_mult

	var wet := float(ch["root_wetness"])
	var has_solution := (not r.is_empty()) and float(r["water_l"]) > 0.15 and wet > 0.15
	var ph := float(r.get("ph", 7.0)) if has_solution else 7.0
	var ec := float(r.get("ec_ds_m", 0.0)) if has_solution else 0.0
	var do_mg := float(r.get("do_mg_l", 0.0)) if has_solution else 0.0
	var pyth_load := float(r.get("pythium_load", 0.0)) if has_solution else 0.0

	# 1. Pythium root rot progression (spreads across channels sharing a warm/hypoxic sump!)
	var root_rot := float(p.get("root_rot", 0.0))
	if has_solution and pyth_load > 0.12:
		var rot_rate := (pyth_load - 0.10) * 0.035
		root_rot = clampf(root_rot + rot_rate * dt_h, 0.0, 1.0)
	elif has_solution and pyth_load < 0.05 and do_mg >= 6.8 and float(r.get("temp_c", 23.0)) <= 22.5:
		root_rot = maxf(0.0, root_rot - 0.004 * dt_h)
	p["root_rot"] = root_rot
	var f_root_health := clampf(1.0 - root_rot * 0.85, 0.10, 1.0)

	# 2. Acute NFT root-dryness, hypoxia & Pythium mid-day wilt stress
	var water_stress := 0.0
	if wet < 0.55:
		water_stress = clampf((0.55 - wet) / 0.55, 0.0, 1.0)
	if has_solution and do_mg < 3.8:
		water_stress = maxf(water_stress, clampf((3.8 - do_mg) / 3.8, 0.0, 1.0))
	# Pythium rotted roots cannot supply mid-day transpirational demand EVEN IN WET CHANNELS!
	if root_rot > 0.25:
		var midday_demand := 0.35 + 0.65 * clampf(ppfd / 260.0, 0.0, 1.2) * clampf(vpd_kpa / 0.85, 0.4, 1.6)
		water_stress = maxf(water_stress, clampf((root_rot - 0.22) * 1.15 * midday_demand, 0.0, 0.95))

	if water_stress > 0.05:
		p["wilt"] = minf(1.0, float(p["wilt"]) + dt_h * (0.18 + water_stress * 0.32))
		if float(p["wilt"]) > 0.55:
			# Acute dry-film desiccation kills quickly (~18h); wet-channel Pythium wilt declines over ~2-3 sols
			var dmg_rate := 0.060 if wet < 0.40 else 0.014
			p["damage"] = minf(1.0, float(p["damage"]) + dt_h * dmg_rate * water_stress)
	else:
		p["wilt"] = maxf(0.0, float(p["wilt"]) - dt_h * 0.35)

	if float(p["damage"]) >= 0.95:
		p["alive"] = false
		p["stage"] = "dead"
		p["limiting_factor"] = "desiccation / root failure"
		return

	# 3. Leaf area & Beer-Lambert PAR interception (crop-specific canopy parameters)
	var crop_key := String(p.get("crop_key", "lettuce"))
	var spec: Dictionary = CROP_SPECS.get(crop_key, CROP_SPECS["lettuce"])
	var fp_m2 := float(spec["footprint_m2"])
	var sla_val := float(spec["sla_m2_kg"])
	var rue_val := float(spec["rue_kg_mol"])
	var turgor_val := float(spec["turgor_water"])
	var is_dwc_site := bool(ch.get("is_dwc", false))

	# Real-world system-mismatch failure modes:
	# - Large tomato/potato root balls progressively clog narrow 110mm NFT gullies!
	if not is_dwc_site and (crop_key == "tomato" or crop_key == "potato"):
		var clog_target := clampf((float(p["dry_kg"]) - 0.004) / 0.020, 0.0, 0.85)
		p["nft_root_clog"] = lerpf(float(p.get("nft_root_clog", 0.0)), clog_target, clampf(dt_h * 0.06, 0.0, 1.0))
		if float(p["nft_root_clog"]) > 0.35:
			f_root_health *= (1.0 - float(p["nft_root_clog"]) * 0.45)
			_push_alert("nft_root_clog", "%s %s roots are clogging the narrow NFT channel — fruiting/tuber crops belong in DWC!" % [ch["label"], String(spec["short_name"])], false, ch["id"])
	else:
		p["nft_root_clog"] = 0.0

	var dry_kg := float(p["dry_kg"])
	var leaf_dry_kg := dry_kg * float(p["leaf_frac"]) * (1.0 - float(p["damage"]) * 0.65)
	var leaf_area_m2 := maxf(leaf_dry_kg * sla_val, 0.00025)
	var lai := leaf_area_m2 / fp_m2
	var f_int := 1.0 - exp(-BEER_K * lai)
	var par_mol_m2 := ppfd * 1.0e-6 * 3600.0 * dt_h
	var intercepted_mol := par_mol_m2 * fp_m2 * f_int

	# 4. Smooth Michaelis-Menten / saturating light response + photoinhibition + EC osmotic modifier
	var f_light := 1.0
	if ppfd > 0.0:
		if crop_key == "lettuce":
			# Smooth mild saturation above 320 umol/m2/s, photoinhibition above 440
			var sat_ratio := (ppfd / (ppfd + 190.0)) / (300.0 / 490.0)
			f_light = clampf(sat_ratio, 0.25, 1.12)
			if ppfd > 420.0:
				f_light *= maxf(0.60, 1.0 - (ppfd - 420.0) / 650.0)
		else:
			# Fruiting tomatoes & bulking potatoes utilize brighter PPFD (320-550 umol/m2/s)
			var sat_hi := (ppfd / (ppfd + 260.0)) / (400.0 / 660.0)
			f_light = clampf(sat_hi, 0.22, 1.25)
			if ppfd > 620.0:
				f_light *= maxf(0.65, 1.0 - (ppfd - 620.0) / 700.0)

	var ec_hi := 1.85 if crop_key == "lettuce" else (2.60 if crop_key == "tomato" else 2.40)
	var ec_lo := 0.40 if crop_key == "lettuce" else 0.70
	var f_ec := 1.0
	if ec > ec_hi:
		f_ec = clampf(1.0 - (ec - ec_hi) * 0.45, 0.20, 1.0)
	elif ec < ec_lo:
		f_ec = clampf(0.35 + ec / ec_lo * 0.65, 0.35, 1.0)

	# 5. Active root nutrient uptake (hoisted ph_avail, conserved pools, NH4+:NO3- pH balance!)
	var vol_l := float(r.get("water_l", 0.0)) if has_solution else 0.0
	var uptake_n_mol := 0.0
	if has_solution and vol_l > 0.15 and float(p["wilt"]) < 0.80:
		var root_scale := maxf(dry_kg, 0.00015) * (1.0 - float(p["wilt"]) * 0.55) * f_root_health
		var r_ions: Dictionary = r["ions_mol"]
		var p_nuts: Dictionary = p["nutrients_mol"]
		for ei in range(7):
			var e := ELEMENTS[ei]
			var target_mol := dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e])
			var cur_mol := float(p_nuts[e])
			var max_store := target_mol * 1.25
			if cur_mol < max_store:
				var avail_pool := float(r_ions[e])
				if avail_pool <= 1e-12:
					continue
				var conc_mm := (avail_pool / vol_l) * 1000.0
				var km_mm := 0.015 if ei == 6 else (0.12 if ei == 1 else 0.60)
				var mm_frac := conc_mm / (conc_mm + km_mm)
				var demand := (max_store - cur_mol) * 0.24 * dt_h
				var cap := root_scale * float(TARGET_TISSUE_MOL_PER_KG_DRY[e]) * 0.38 * dt_h
				var wanted := minf(demand, cap) * mm_frac * ph_avail[ei]
				var taken := minf(wanted, avail_pool)
				if taken > 0.0:
					r_ions[e] = avail_pool - taken
					p_nuts[e] = cur_mol + taken
					if ei == 0:
						uptake_n_mol = taken
		# NH4+:NO3- root pH balance:
		# Roots absorb NH4+ preferentially (~1.8x), extruding H+ (-0.95 meq/mmol NH4+);
		# NO3- uptake extrudes OH-/HCO3- (+0.42 meq/mmol NO3-).
		if uptake_n_mol > 0.0:
			var nh4_pool := float(r.get("nh4_mol", 0.0))
			var total_n_before := float(r["ions_mol"]["N"]) + uptake_n_mol
			var nh4_share := clampf((nh4_pool / maxf(total_n_before, 1e-9)) * 1.8, 0.0, 1.0)
			var taken_nh4 := minf(nh4_pool, uptake_n_mol * nh4_share)
			var taken_no3 := maxf(0.0, uptake_n_mol - taken_nh4)
			r["nh4_mol"] = maxf(0.0, nh4_pool - taken_nh4)
			r["alkalinity_meq"] = float(r["alkalinity_meq"]) + (taken_no3 * 0.42 - taken_nh4 * 0.95) * 1000.0

	# 6. Nutrient sufficiency (Liebig minimum) & Mobile vs. Immobile visual diagnostics
	var min_nut := 1.0
	var lim_elem := "light"
	var ratios: PackedFloat32Array = PackedFloat32Array()
	ratios.resize(7)
	var p_nuts2: Dictionary = p["nutrients_mol"]
	for ei in range(7):
		var e := ELEMENTS[ei]
		var target := maxf(dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e]), 1e-12)
		var ratio := clampf(float(p_nuts2[e]) / target, 0.0, 1.0)
		ratios[ei] = ratio
		var f_e := clampf((ratio - 0.25) / 0.65, 0.08, 1.0)
		if f_e < min_nut:
			min_nut = f_e
			lim_elem = e

	var n_ratio := ratios[0]
	var p_ratio := ratios[1]
	var k_ratio := ratios[2]
	var ca_ratio := ratios[3]
	var mg_ratio := ratios[4]
	var fe_ratio := ratios[6]

	# Mobile nutrient symptoms (appear on OLDER OUTER leaves first):
	var symptom_lerp := clampf(dt_h * 0.07, 0.0, 1.0)
	p["old_leaf_chlorosis"] = lerpf(float(p.get("old_leaf_chlorosis", 0.0)), clampf(1.0 - n_ratio / 0.72, 0.0, 1.0), symptom_lerp)
	p["mg_interveinal"] = lerpf(float(p.get("mg_interveinal", 0.0)), clampf(1.0 - mg_ratio / 0.68, 0.0, 1.0), symptom_lerp)
	p["marginal_scorch"] = lerpf(float(p.get("marginal_scorch", 0.0)), clampf(1.0 - k_ratio / 0.72, 0.0, 1.0), symptom_lerp)
	p["purple_tint"] = lerpf(float(p.get("purple_tint", 0.0)), clampf(1.0 - p_ratio / 0.68, 0.0, 1.0), symptom_lerp)
	# Immobile nutrient symptoms (appear on YOUNG INNER heart leaves first):
	p["new_leaf_chlorosis"] = lerpf(float(p.get("new_leaf_chlorosis", 0.0)), clampf(1.0 - fe_ratio / 0.72, 0.0, 1.0), symptom_lerp)
	p["chlorosis"] = maxf(float(p["old_leaf_chlorosis"]), float(p["new_leaf_chlorosis"]))
	# High EC osmotic clawing
	var ec_claw_t := clampf((ec - (ec_hi + 0.10)) / 1.0, 0.0, 1.0)
	p["ec_claw"] = lerpf(float(p.get("ec_claw", 0.0)), ec_claw_t, symptom_lerp)

	# 7. Net dry biomass growth (strictly conserved photosynthesis - growth & maintenance respiration; NO free-mass boost!)
	var f_wilt := clampf(1.0 - float(p["wilt"]) * 0.9, 0.0, 1.0)
	var growth_kg := intercepted_mol * rue_val * GROWTH_RESP_EFFICIENCY * f_light * f_co2 * f_temp * f_ec * min_nut * f_wilt * f_root_health
	var resp_q10 := pow(2.0, (cabin_temp_c - 22.0) / 10.0)
	var resp_kg := dry_kg * 0.00055 * resp_q10 * dt_h
	var net_dry := maxf(-dry_kg * 0.02, growth_kg - resp_kg)
	p["dry_kg"] = maxf(0.000010, dry_kg + net_dry)

	# 8. VPD- & airflow-driven stomatal transpiration (pulls pure water -> concentrates nutrient & ballast salts!)
	var vpd_factor := clampf(vpd_kpa / 0.88, 0.16, 1.85)
	var airflow_factor := clampf(0.55 + canopy_airflow_m_s * 1.25, 0.45, 1.35)
	var transp_rate_l_per_m2_h := (0.009 + 0.088 * (ppfd / 300.0)) * vpd_factor * airflow_factor * f_wilt * f_ec * f_root_health
	var transp_l := transp_rate_l_per_m2_h * fp_m2 * f_int * dt_h
	p["last_transp_l_h"] = transp_l / maxf(dt_h, 1e-6)

	if has_solution and vol_l > 0.15:
		var actual_transp := minf(transp_l, maxf(0.0, float(r["water_l"]) - 0.05))
		r["water_l"] = float(r["water_l"]) - actual_transp
		total_transpired_l += actual_transp

		# Tissue water matches structural growth (pulled from reservoir)
		var target_tw := float(p["dry_kg"]) * turgor_val * (1.0 - float(p["wilt"]) * 0.35)
		var tw_delta := target_tw - float(p["tissue_water_kg"])
		if tw_delta > 0.0:
			var pulled := minf(tw_delta, maxf(0.0, float(r["water_l"]) - 0.05))
			r["water_l"] = float(r["water_l"]) - pulled
			p["tissue_water_kg"] = float(p["tissue_water_kg"]) + pulled
		else:
			p["tissue_water_kg"] = maxf(0.0, target_tw)
	else:
		p["tissue_water_kg"] = maxf(0.0, float(p["tissue_water_kg"]) * (1.0 - 0.06 * dt_h))

	# 9. Crop-Specific Organ Partitioning & Real-World Physiological Failure Modes
	var prev_stage := String(p["stage"])
	if crop_key == "tomato":
		# Dwarf Tomato: vegetative -> flowering -> fruiting -> harvestable (up to 4 flushes!), with Blossom-End Rot (BER)
		var hc := int(p.get("harvest_count", 0))
		if hc >= TOMATO_MAX_FLUSHES:
			p["stage"] = "senescent"
			return
		p["flush_age_h"] = float(p.get("flush_age_h", 0.0)) + dt_h
		var flush_days := float(p["flush_age_h"]) / 24.0
		var is_regrowth := hc >= 1
		if is_regrowth:
			# Mature bush regrows fresh truss: ~3d flowering -> ~10-11d fruit filling -> ripe red cherry harvest!
			if net_dry > 0.0 and (prev_stage == "fruiting" or prev_stage == "harvestable" or flush_days >= 2.5):
				var part_regrow := 0.68 if (prev_stage == "fruiting" or prev_stage == "harvestable") else 0.35
				p["fruit_dry_kg"] = float(p.get("fruit_dry_kg", 0.0)) + net_dry * part_regrow
		else:
			if net_dry > 0.0 and (prev_stage == "fruiting" or prev_stage == "harvestable" or age_days >= 28.0):
				var part_fruit := 0.52 if (prev_stage == "fruiting" or prev_stage == "harvestable") else 0.25
				p["fruit_dry_kg"] = float(p.get("fruit_dry_kg", 0.0)) + net_dry * part_fruit
		# Cherry tomato is ~93% moisture (~14.3x dry mass)
		p["fruit_fresh_g"] = float(p.get("fruit_dry_kg", 0.0)) * 14.3 * 1000.0
		# Blossom-End Rot (BER): Ca xylem starvation into expanding fruit under low VPD, low Ca, or high EC!
		var ber_pressure := 0.0
		if float(p["fruit_fresh_g"]) >= 8.0:
			if ca_ratio < 0.72:
				ber_pressure += (0.72 - ca_ratio) * 1.25
			if vpd_kpa < 0.55:
				ber_pressure += (0.55 - vpd_kpa) * 1.40
			if ec > 2.45:
				ber_pressure += (ec - 2.45) * 0.65
		if ber_pressure > 0.06:
			p["blossom_end_rot"] = minf(1.0, float(p.get("blossom_end_rot", 0.0)) + dt_h * 0.012 * ber_pressure)
		var fg := float(p["fruit_fresh_g"])
		if is_regrowth:
			if fg >= 115.0 or (fg >= 65.0 and flush_days >= 11.0):
				p["stage"] = "harvestable"
			elif fg >= 8.0 or flush_days >= 3.5:
				p["stage"] = "fruiting"
			else:
				p["stage"] = "flowering"
		else:
			if fg >= 140.0 or (fg >= 65.0 and age_days >= 46.0):
				p["stage"] = "harvestable"
			elif fg >= 10.0 or age_days >= 30.0:
				p["stage"] = "fruiting"
			elif age_days >= 18.0 or float(p["dry_kg"]) >= 0.006:
				p["stage"] = "flowering"
			elif age_days >= 6.0 or float(p["dry_kg"]) >= 0.0012:
				p["stage"] = "vegetative"
			else:
				p["stage"] = "germinating"
		if prev_stage != "harvestable" and String(p["stage"]) == "harvestable":
			var f_lbl := (" (Flush %d/%d)" % [hc + 1, TOMATO_MAX_FLUSHES]) if hc > 0 else ""
			_push_alert("harvest_ready", "%s Red Robin dwarf tomatoes ripened%s (%.0f g fruit)!" % [ch["label"], f_lbl, fg], true, ch["id"])
		return

	if crop_key == "potato":
		# Norland Potato: Air-Gap DWC tuberization + submersion lenticel hypertrophy / soft rot!
		var max_gap := float(r.get("air_gap_max_l", 14.0)) if not r.is_empty() else 14.0
		var sub := 0.0
		if not is_dwc_site:
			# Narrow NFT gully has no dry dark tuber air-gap!
			sub = 0.85 if has_solution else 0.0
		elif not r.is_empty() and float(r["water_l"]) > max_gap + 0.5:
			sub = clampf((float(r["water_l"]) - max_gap) / 3.5, 0.0, 1.0)
		p["tuber_submersion"] = sub

		# Photoperiod tuberization response: 10..16h triggers strong stolon bulking; >18h suppresses tuber partitioning
		var photo_tuber := 1.0
		if photoperiod_h > 17.0:
			photo_tuber = clampf(1.0 - (photoperiod_h - 17.0) * 0.11, 0.25, 1.0)
		if net_dry > 0.0 and age_days >= 16.0:
			var part_tuber := (0.64 if age_days >= 28.0 else 0.32) * photo_tuber * (1.0 - sub * 0.45)
			p["tuber_dry_kg"] = float(p.get("tuber_dry_kg", 0.0)) + net_dry * part_tuber
		# Potato tuber is ~79% moisture (~4.8x dry mass)
		p["tuber_fresh_g"] = float(p.get("tuber_dry_kg", 0.0)) * 4.8 * 1000.0

		# Submerged tubers suffocate -> lenticel hypertrophy & anaerobic Pectobacterium soft rot!
		var prev_trot := float(p.get("tuber_rot", 0.0))
		if sub > 0.05 and age_days >= 10.0:
			var rot_step := dt_h * 0.026 * sub * (1.0 + (0.45 if float(r.get("temp_c", 22.0)) > 23.5 else 0.0))
			p["tuber_rot"] = clampf(prev_trot + rot_step, 0.0, 1.0)
			if prev_trot < 0.15 and float(p["tuber_rot"]) >= 0.15:
				_push_alert("potato_tuber_rot", "%s potato tubers are submerged above the %.0f L air-gap line — lenticel hypoxia & soft rot! Drain water below %.0f L." % [ch["label"], max_gap, max_gap], true, ch["id"])
			if float(p["tuber_rot"]) >= 0.85:
				p["damage"] = minf(1.0, float(p["damage"]) + dt_h * 0.015)
		var tg := float(p["tuber_fresh_g"])
		if tg >= 320.0 or (tg >= 150.0 and age_days >= 52.0):
			p["stage"] = "harvestable"
		elif tg >= 35.0 or age_days >= 28.0:
			p["stage"] = "bulking"
		elif age_days >= 16.0:
			p["stage"] = "tuber_initiation"
		elif age_days >= 5.0:
			p["stage"] = "vegetative"
		else:
			p["stage"] = "germinating"
		if prev_stage != "harvestable" and String(p["stage"]) == "harvestable":
			_push_alert("harvest_ready", "%s Norland potatoes reached harvestable size (%.0f g tubers)!" % [ch["label"], tg], true, ch["id"])
		return

	# 9B. Lettuce Ca Xylem Mass-Flow Tipburn (inner young heart leaves starve of Ca under low VPD / high RH / stagnant airflow!)
	var tipburn_pressure := 0.0
	var active_expansion := dry_kg >= 0.00025 and growth_kg > 0.0
	if active_expansion:
		# Low VPD (< 0.52 kPa, e.g. high cabin RH >= 80%) or stagnant airflow (< 0.18 m/s) collapses xylem Ca flow
		if vpd_kpa < 0.55:
			tipburn_pressure += ((0.55 - vpd_kpa) / 0.35) * (1.25 if String(p["stage"]) == "heading" else 0.75)
		if canopy_airflow_m_s < 0.20:
			tipburn_pressure += ((0.20 - canopy_airflow_m_s) / 0.15) * 0.85
		if float(p.get("dli_24h", 0.0)) > 20.5:
			tipburn_pressure += (float(p["dli_24h"]) - 20.5) * 0.18
	if ca_ratio < 0.68:
		tipburn_pressure += (0.68 - ca_ratio) * 0.85
	if ppfd > 430.0:
		tipburn_pressure += (ppfd - 430.0) / 350.0
	if ec > 2.0:
		tipburn_pressure += (ec - 2.0) * 0.45
	if tipburn_pressure > 0.05:
		p["tipburn"] = minf(1.0, float(p["tipburn"]) + dt_h * 0.018 * tipburn_pressure)
	else:
		p["tipburn"] = maxf(0.0, float(p["tipburn"]) - dt_h * 0.004)

	# 10. Stage progression (realistic ~28-30 day lettuce cycle + GDD thermal/photoperiod bolting)
	var fresh_g := (float(p["dry_kg"]) + float(p["tissue_water_kg"])) * 1000.0
	var gdd := float(p.get("gdd_c_h", 0.0))
	if gdd >= 19200.0 or age_days >= 42.0:
		p["stage"] = "bolting"
	elif fresh_g >= 110.0 or (fresh_g >= 80.0 and age_days >= 26.0):
		p["stage"] = "harvestable"
	elif fresh_g >= 20.0 or age_days >= 15.0:
		p["stage"] = "heading"
	elif fresh_g >= 2.2 or age_days >= 5.0:
		p["stage"] = "rosette"
	else:
		p["stage"] = "germinating"

	if prev_stage != "harvestable" and String(p["stage"]) == "harvestable":
		_push_alert("harvest_ready", "%s lettuce reached harvestable maturity (%.0f g)!" % [ch["label"], fresh_g], true, ch["id"])


func _channel_has_living_plants(ch: Dictionary) -> bool:
	for pid: String in ch["site_plants"]:
		if pid != "" and plants.has(pid) and bool(plants[pid]["alive"]):
			return true
	return false


func _reservoir_has_living_plants(res_id: String) -> bool:
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		if ch["reservoir_id"] == res_id and _channel_has_living_plants(ch):
			return true
	return false


func _push_alert(code: String, message: String, interrupt: bool, source_id: String) -> void:
	# Deduplicate identical alerts within 4 sim hours
	for i in range(alerts.size() - 1, maxi(-1, alerts.size() - 8), -1):
		var a: Dictionary = alerts[i]
		if a["code"] == code and a["source_id"] == source_id and (sim_hours - float(a["time_h"])) < 4.0:
			return
	var entry := {
		"code": code,
		"message": message,
		"interrupt": interrupt,
		"source_id": source_id,
		"time_h": sim_hours,
	}
	alerts.append(entry)
	active_alert = entry


func dismiss_alert() -> void:
	active_alert = {}


# ==============================================================================
# TEXAS INSTITUTE FOR SCIENCE AND TECHNOLOGY (TIST) — LAB PROCEDURES (SOPs)
# ==============================================================================

func _init_protocols() -> void:
	protocols = [
		{
			"id": "TIST-SOP-101",
			"title": "SOP-101 · Baseline ½-Hoagland NFT Commissioning (Lettuce)",
			"sponsor": "Texas Institute for Science and Technology · Martian Agronomy Div.",
			"objective": "Commission your first recirculating NFT bench on reclaimed habitat water and grow a full channel of Waldmann's Green butterhead lettuce to harvest.",
			"bench_spec": "Target EC: 1.0–1.4 dS/m  ·  Target pH: 5.5–6.1  ·  Canopy PPFD: 200–350 µmol/m²/s  ·  Photoperiod: 16 h  ·  Cycle: ~26–30 sols",
			"walkthrough_notes": "1. Open Build Mode [B] and place a 2-Tier or 1-Tier NFT Rack plus a Mini-DWC Germination Tray.\n2. Fill the germination tray (~2.6 L), turn its aerator & light ON, and sow lettuce plugs (wait ~3 sols / 72 h for white root tips).\n3. Fill the rack sump (at least 10 L; 20–30 L buffers pH better), turn the circulation pump ON, dose Part A (10 mL/L), let water circulate for several minutes, then dose equal Part B (10 mL/L) to reach EC 1.0–1.4 dS/m cleanly.\n4. Dip your handheld probe and titrate with 0.4M HNO₃ pH-Down until pH sits between 5.5 and 6.1.\n5. Transplant rooted plugs to fill EVERY site on an entire lit NFT channel (verify LED height/dimmer gives 200–350 µmol/m²/s).\n6. Keep sump water, EC (1.0–1.4 dS/m), and pH (5.5–6.1) maintained across ~26–30 sols (use bunk sol-skip in Lab Ops [Tab]; Rosette ~Sol 5, Heading ~Sol 15, Harvestable ~Sol 26–30), then harvest and weigh at least 80 g.",
			"steps": [
				{"id": "draw_water", "text": "Draw at least 10 L of reclaimed habitat utility water into your sump or lab vessels", "done": false},
				{"id": "fill_sump", "text": "Place a 2-Tier or 1-Tier NFT Rack [B], fill its sump (at least 10 L), turn pump ON, dose Part A, circulate to mix, then dose equal Part B (EC 1.0–1.4 dS/m)", "done": false},
				{"id": "set_ph", "text": "Dip your handheld probe and titrate with 0.4M HNO₃ pH-Down until pH sits between 5.5 and 6.1 with circulation pump ON", "done": false},
				{"id": "seed_channel", "text": "Place a Mini-DWC Germination Tray [B] (~2.6 L, aerator & light ON), root lettuce plugs (~3 sols), and transplant to fill every site on an entire lit NFT channel (200–400 µmol/m²/s)", "done": false},
				{"id": "harvest_baseline", "text": "Maintain water, EC (1.0–1.4 dS/m), and pH (5.5–6.1) for ~26–30 sols, then harvest and weigh at least 80 g of mature lettuce", "done": false},
			],
			"complete": false,
		},
		{
			"id": "TIST-SOP-102",
			"title": "SOP-102 · Nitrate Alkalinization, Probe Discipline & 4-Head Automation",
			"sponsor": "Texas Institute for Science and Technology · Martian Agronomy Div.",
			"objective": "Establish multi-sol handheld sampling discipline, counter nitrate-driven pH climb with nitric acid, and commission staggered 4-head peristaltic automation.",
			"bench_spec": "Default Probe Poll Cadence: 30 min  ·  Stagger Part B at least 5 min after Part A (prevents milky CaSO₄ precipitation)  ·  Sample across 3 separate sols (> 25 h apart).",
			"walkthrough_notes": "1. Dip your handheld probe into a reservoir or bath across 3 separate sols of a run — each counted sample must be spaced strictly more than 25 sim hours apart so you observe real multi-sol drift.\n2. As plants absorb nitrate (NO₃⁻), roots release OH⁻/HCO₃⁻ and push pH upward; manually dose 0.4M HNO₃ pH-Down to restore pH 5.5–6.1.\n3. Open any reservoir or DWC console, mount the 4-Head Peristaltic Dosing Controller, verify Part B has a stagger delay of at least 5 min after Part A (starter template uses 6 min), and enable automation. The controller samples inline probes every 30 min (configurable) and executes pending staggered doses cleanly.",
			"steps": [
				{"id": "take_readings", "text": "Log manual handheld pH/EC probe readings across 3 separate sols of a run (each > 25 hours apart)", "done": false},
				{"id": "counter_drift", "text": "Observe nitrate-driven pH climb and manually dose 0.4M HNO₃ pH-Down to restore pH 5.5–6.1", "done": false},
				{"id": "test_peristaltic", "text": "Mount and enable a 4-Head Peristaltic Dosing Controller on any reservoir or DWC unit (stagger Part B at least 5 min after Part A)", "done": false},
			],
			"complete": false,
		},
		{
			"id": "TIST-SOP-103",
			"title": "SOP-103 · Sensor Calibration & Parallel Split-Loop Control",
			"sponsor": "Texas Institute for Science and Technology · Martian Agronomy Div.",
			"objective": "Verify and zero handheld probe calibration drift against Prep Bench buffer standards, then operate at least two isolated nutrient loops simultaneously.",
			"bench_spec": "Prep Bench Buffer Standards: pH 7.00 / 4.01 & EC 1.413 mS/cm  ·  Independent sumps/DWC vessels isolate chemistry, dissolved O₂, and root-rot outbreaks.",
			"walkthrough_notes": "1. Both handheld and inline EC/pH probes drift over multi-sol runs (faster in cloudy or warm tanks). Inspect the Prep Bench Calibration station, verify probe readings in the pH 7.00, pH 4.01, and EC 1.413 buffer standards, and run a 2-point handheld calibration.\n2. Commission at least 2 independent active reservoirs or DWC vessels with pumps/air-stones ON and living crops simultaneously so a single failure cannot contaminate the entire lab.\n3. Keep both loops topped off, balanced, and calibrated across their growth cycles until cumulative weighed harvest reaches at least 250 g.",
			"steps": [
				{"id": "cal_probe", "text": "Verify probe accuracy against the Prep Bench buffer standards (pH 7.00 / 4.01 & EC 1.413) and run a 2-point handheld calibration", "done": false},
				{"id": "two_loops", "text": "Operate at least 2 independent active reservoirs or DWC units with living crops simultaneously (isolates chemistry & pathogens)", "done": false},
				{"id": "harvest_200g", "text": "Maintain both loops across their growth cycles and deliver at least 250 g cumulative fresh harvest", "done": false},
			],
			"complete": false,
		},
		{
			"id": "TIST-SOP-201",
			"title": "SOP-201 · Fruiting Trial: Red Robin Dwarf Tomato (DWC)",
			"sponsor": "Texas Institute for Science and Technology · Martian Agronomy Div.",
			"objective": "Grow ripe Red Robin dwarf cherry tomatoes in aerated Deep Water Culture (preventing NFT channel clogging) while maintaining xylem calcium transport.",
			"bench_spec": "Target EC: 1.5–2.4 dS/m  ·  pH: 5.6–6.3  ·  PPFD: 300–520 µmol/m²/s  ·  Air-Stone ON  ·  VPD ≥ 0.60 kPa  ·  Cycle: ~48–55 sols",
			"walkthrough_notes": "1. Open Build Mode [B], place a 20L or 40L Aerated DWC unit, fill with 12–16 L (20L bucket) or 24–32 L (40L tub), and turn its Air-Stone ON immediately.\n2. Mix Part A first (14–16 mL/L), circulate to dilute, then add equal Part B to reach EC 1.5–2.4 dS/m; titrate pH to 5.6–6.3 with 0.4M HNO₃. Verify overhead LED delivers 300–520 µmol/m²/s PPFD (16 h photoperiod).\n3. Plant Red Robin Dwarf Tomato into the DWC basket. Maintain VPD ≥ 0.60 kPa and plentiful Ca during fruiting to prevent dark leathery Blossom-End Rot.\n4. Timeline milestones: Vegetative ~Sol 6, Yellow Blossoms ~Sol 18–20, Green Fruit Trusses ~Sol 30–34, Ripe Red Tomatoes ~Sol 48–55. Keep water topped off and harvest at least 60 g ripe fruit.",
			"steps": [
				{"id": "place_dwc", "text": "Place a 20L or 40L Aerated DWC unit [B], fill water above the lower root zone, and turn its Air-Stone ON", "done": false},
				{"id": "plant_tomato", "text": "Mix EC 1.5–2.4 dS/m & pH 5.6–6.3 (PPFD 300–520 µmol/m²/s) and plant Red Robin Dwarf Tomato in the aerated DWC vessel (EC at least 1.2 dS/m)", "done": false},
				{"id": "harvest_tomato", "text": "Maintain aeration, EC, and VPD ≥ 0.60 kPa (~48–55 sols; flowering ~Sol 18–20, fruiting ~Sol 30–34), then harvest at least 60 g ripe fruit", "done": false},
			],
			"complete": false,
		},
		{
			"id": "TIST-SOP-202",
			"title": "SOP-202 · Air-Gap Tuberization Trial: Norland Potato (DWC)",
			"sponsor": "Texas Institute for Science and Technology · Martian Agronomy Div.",
			"objective": "Produce firm, clean Norland tubers in Air-Gap DWC by keeping lower roots submerged in aerated solution while holding the upper tuber basket in humid air.",
			"bench_spec": "20L DWC Waterline: 8–13.5 L (below 14 L amber basket rim; below 28 L in 40L tub)  ·  EC: 1.4–2.2 dS/m  ·  pH: 5.4–6.0  ·  Photoperiod: 12–16 h  ·  Cycle: ~52–65 sols",
			"walkthrough_notes": "1. Open Build Mode [B] and place a 20L (or 40L) Aerated DWC unit. Fill strictly BELOW the upper basket rim (8–13.5 L in a 20L bucket; 16–27 L in a 40L tub) so lower fibrous roots drink while the upper tuber basket stays dry and humid.\n2. Turn Air-Stone ON, mix Part A then Part B to EC 1.4–2.2 dS/m, titrate pH to 5.4–6.0, and set LED to 320–550 µmol/m²/s PPFD on a 12–16 h photoperiod (> 17 h suppresses tuber bulking).\n3. Plant a Norland seed potato eye in the upper basket. Never top off above the 14 L (20L) or 28 L (40L) rim — submerging tubers triggers swollen white bumps and soft rot.\n4. Timeline milestones: Leafy Haulm ~Sol 5–16, Stolon Initiation ~Sol 16–18, Tuber Bulking ~Sol 28+, Mature Tubers ~Sol 52–65. Harvest at least 150 g healthy tubers.",
			"steps": [
				{"id": "plant_potato", "text": "Fill a 20L DWC bucket to 8–13.5 L (below 14 L rim), turn Air-Stone ON, mix EC 1.4–2.2 dS/m & pH 5.4–6.0, set 12–16 h photoperiod, and plant a Norland seed potato", "done": false},
				{"id": "hold_air_gap", "text": "Keep waterline strictly below the 14 L basket rim (28 L in 40L tub) through stolon initiation (~Sol 16–18) and tuber bulking (~Sol 28+)", "done": false},
				{"id": "harvest_potato", "text": "Maintain air-gap waterline and nutrients (~52–65 sols), then harvest at least 150 g healthy Norland tubers", "done": false},
			],
			"complete": false,
		},
		{
			"id": "TIST-SOP-104",
			"title": "SOP-104 · Acid-Cliff Buffering & pH-Up Recovery",
			"sponsor": "Texas Institute for Science and Technology · Martian Agronomy Div.",
			"objective": "Observe carbonate alkalinity collapse below pH 5.3 (the acid titration cliff) and practice controlled recovery using 0.4M KOH pH-Up.",
			"bench_spec": "Carbonate Buffer Zone: pH 6.2–7.2 (pKa₁ = 6.35)  ·  Acid Cliff: below pH 5.35  ·  Recovery Stock: 0.4M KOH pH-Up (adds OH⁻ + K⁺)  ·  Restore Band: pH 5.5–6.1",
			"walkthrough_notes": "WHY THIS MATTERS: Reclaimed habitat water carries bicarbonate buffer (~0.62 meq/L) that resists early acid additions near pH 6.2–7.0. Once that buffer is exhausted below pH 5.3, tiny acid doses — or low-alkalinity glacial ice meltwater and ammonium/bio-nitrification acidification — plunge pH steeply off the acid cliff (< 4.7), locking out Ca²⁺/Mg²⁺ and burning roots.\n1. Use any filled 10L carboy, bench sump, or DWC vessel (recommended: an unplanted 10L trial vessel). Dose 0.4M HNO₃ pH-Down incrementally (e.g., ~7–10 mL in 10 L) until carbonate buffering breaks and pH plunges below 5.35.\n2. Dip your handheld probe into the vessel to observe and log the acid-cliff drop (< 5.35) in your Lab Notebook.\n3. Manually dose 0.4M KOH pH-Up in small 1–2 mL increments to restore carbonate alkalinity without overshooting above pH 6.2 (note that KOH also adds K⁺).\n4. Dip your handheld probe again once pH settles cleanly back inside the 5.5–6.1 operating band to verify recovery.",
			"steps": [
				{"id": "observe_acid_drop", "text": "Log a handheld probe reading on a reservoir or DWC vessel whose solution has dropped below pH 5.35 (acid-cliff zone)", "done": false},
				{"id": "dose_ph_up", "text": "Dose 0.4M KOH pH-Up manually to arrest the acid drop and raise solution alkalinity", "done": false},
				{"id": "recover_ph_band", "text": "Restore that vessel's pH cleanly back into the 5.5–6.1 operating band and verify with a handheld probe reading", "done": false},
			],
			"complete": false,
		},
	]


func _evaluate_protocols() -> void:
	var has_mixed := false
	var has_ph_pump := false
	var has_seeded_lit := false
	var has_peristaltic := false
	var active_crop_loops := 0
	var has_active_dwc := false
	var has_tomato_dwc := false
	var has_potato_dwc := false
	var has_potato_air_gap := false

	for res_id: String in reservoirs:
		var r: Dictionary = reservoirs[res_id]
		var wl := float(r["water_l"])
		var ec := float(r["ec_ds_m"])
		var ph := float(r["ph"])
		var is_dwc_r := bool(r.get("is_dwc", false))
		if wl >= 9.5 and ec >= 0.95 and ec <= 1.55 and float(r["ions_mol"]["Ca"]) > 0.001 and float(r["ions_mol"]["K"]) > 0.001:
			has_mixed = true
		if wl >= 9.5 and ph >= 5.5 and ph <= 6.15 and bool(r["pump_on"]):
			has_ph_pump = true
		if bool(r["peristaltic_installed"]) and bool(r["peristaltic_enabled"]):
			has_peristaltic = true
		if wl >= 1.0 and bool(r["pump_on"]) and _reservoir_has_living_plants(res_id):
			active_crop_loops += 1
		if is_dwc_r and wl >= float(r.get("min_root_water_l", 4.0)) and bool(r["pump_on"]) and not bool(r["pump_fault"]):
			has_active_dwc = true

	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var is_dwc_c := bool(ch.get("is_dwc", false))
		var res_id := String(ch["reservoir_id"])
		var r_ch: Dictionary = reservoirs[res_id] if (res_id != "" and reservoirs.has(res_id)) else {}
		var alive_n := 0
		for pid: String in ch["site_plants"]:
			if pid != "" and plants.has(pid) and bool(plants[pid]["alive"]):
				var pl: Dictionary = plants[pid]
				alive_n += 1
				var ck := String(pl.get("crop_key", "lettuce"))
				if is_dwc_c and ck == "tomato" and not r_ch.is_empty() and bool(r_ch["pump_on"]) and float(r_ch["ec_ds_m"]) >= 1.15:
					has_tomato_dwc = true
				if is_dwc_c and ck == "potato" and not r_ch.is_empty() and bool(r_ch["pump_on"]):
					has_potato_dwc = true
					var st_name := String(pl.get("stage", ""))
					var st_wl := get_dwc_waterline_status(res_id)
					if String(st_wl["zone"]) == "air_gap_ok" and (st_name == "tuber_initiation" or st_name == "bulking" or st_name == "harvestable"):
						has_potato_air_gap = true
		var total_sites := int(ch["site_count"])
		if not is_dwc_c and total_sites > 0 and alive_n == total_sites:
			var ppfd := compute_site_ppfd(ch, mini(2, total_sites - 1), true)
			if ppfd >= 200.0 and ppfd <= 400.0:
				has_seeded_lit = true

	# Update TIST-SOP-101
	var p1: Dictionary = protocols[0]
	for st: Dictionary in p1["steps"]:
		match st["id"]:
			"draw_water":
				if total_water_drawn_l >= 9.5:
					st["done"] = true
			"fill_sump":
				if has_mixed:
					st["done"] = true
			"set_ph":
				if has_ph_pump:
					st["done"] = true
			"seed_channel":
				if has_seeded_lit:
					st["done"] = true
			"harvest_baseline":
				if float(harvest_by_crop.get("lettuce", 0.0)) >= 80.0 or total_harvest_fresh_g >= 80.0:
					st["done"] = true
	p1["complete"] = _all_steps_done(p1["steps"])

	# Update TIST-SOP-102
	var p2: Dictionary = protocols[1]
	var distinct_day_readings := get_distinct_day_readings_count()
	for st: Dictionary in p2["steps"]:
		match st["id"]:
			"take_readings":
				if distinct_day_readings >= 3:
					st["done"] = true
			"counter_drift":
				if manual_ph_doses >= 1:
					st["done"] = true
			"test_peristaltic":
				if has_peristaltic:
					st["done"] = true
	p2["complete"] = _all_steps_done(p2["steps"])

	# Update TIST-SOP-103
	var p3: Dictionary = protocols[2]
	for st: Dictionary in p3["steps"]:
		match st["id"]:
			"cal_probe":
				if handheld_calibrations_done >= 1:
					st["done"] = true
			"two_loops":
				if active_crop_loops >= 2:
					st["done"] = true
			"harvest_200g":
				if total_harvest_fresh_g >= 250.0:
					st["done"] = true
	p3["complete"] = _all_steps_done(p3["steps"])

	# Update TIST-SOP-201 (Dwarf Tomato DWC)
	if protocols.size() > 3:
		var p4: Dictionary = protocols[3]
		for st: Dictionary in p4["steps"]:
			match st["id"]:
				"place_dwc":
					if has_active_dwc:
						st["done"] = true
				"plant_tomato":
					if has_tomato_dwc:
						st["done"] = true
				"harvest_tomato":
					if float(harvest_by_crop.get("tomato", 0.0)) >= 60.0:
						st["done"] = true
		p4["complete"] = _all_steps_done(p4["steps"])

	# Update TIST-SOP-202 (Norland Potato Air-Gap DWC)
	if protocols.size() > 4:
		var p5: Dictionary = protocols[4]
		for st: Dictionary in p5["steps"]:
			match st["id"]:
				"plant_potato":
					if has_potato_dwc:
						st["done"] = true
				"hold_air_gap":
					if has_potato_air_gap:
						st["done"] = true
				"harvest_potato":
					if float(harvest_by_crop.get("potato", 0.0)) >= 150.0:
						st["done"] = true
		p5["complete"] = _all_steps_done(p5["steps"])

	# Update TIST-SOP-104 (Acid-Cliff Buffering & pH-Up Recovery)
	if protocols.size() > 5:
		var p6: Dictionary = protocols[5]
		for st: Dictionary in p6["steps"]:
			match st["id"]:
				"observe_acid_drop":
					if acid_cliff_observed:
						st["done"] = true
				"dose_ph_up":
					if manual_ph_up_recoveries >= 1:
						st["done"] = true
				"recover_ph_band":
					if acid_cliff_recovered_verified:
						st["done"] = true
		p6["complete"] = _all_steps_done(p6["steps"])


func _all_steps_done(steps: Array) -> bool:
	for st: Dictionary in steps:
		if not bool(st["done"]):
			return false
	return true


func get_current_sol() -> int:
	if mars_clock_linked:
		return maxi(1, world_sol)
	return int(floor(sim_hours / MARS_SOL_HOURS)) + 1


func format_short_date() -> String:
	## Return compact Earth calendar date (e.g. "Dec 17") matching MarsClock when linked,
	## or "Sol N" fallback when running standalone without MarsClock.
	if not mars_clock_linked:
		return "Sol %d" % get_current_sol()
	var elapsed_sols := float(maxi(1, world_sol) - 1) + (world_minutes_in_sol / maxf(world_sol_length_min, 1.0))
	var jd := ARRIVAL_JD_UTC + elapsed_sols * MARS_SOL_EARTH_DAYS
	var z := int(floor(jd + 0.5))
	var a := z
	if z >= 2299161:
		var alpha := int(floor((float(z) - 1867216.25) / 36524.25))
		a = z + 1 + alpha - int(floor(float(alpha) / 4.0))
	var b := a + 1524
	var c := int(floor((float(b) - 122.1) / 365.25))
	var d := int(floor(365.25 * float(c)))
	var e := int(floor(float(b - d) / 30.6001))
	var day := b - d - int(floor(30.6001 * float(e)))
	var month := clampi((e - 1) if e < 14 else (e - 13), 1, 12)
	return "%s %d" % [SHORT_MONTH_NAMES[month], day]


func format_clock() -> String:
	if mars_clock_linked:
		var whole_min := int(floor(world_minutes_in_sol)) % int(maxf(1.0, world_sol_length_min))
		var hour := whole_min / 60
		var minute := whole_min % 60
		return "Sol %d · %02d:%02d" % [world_sol, hour, minute]
	var day := int(floor(sim_hours / 24.0)) + 1
	var hour := int(floor(fposmod(sim_hours, 24.0)))
	var minute := int(floor(fposmod(sim_hours * 60.0, 60.0)))
	return "Day %d · %02d:%02d" % [day, hour, minute]


# ==============================================================================
# LOSSLESS SERIALIZATION (SAVE / LOAD) & EARTH TIST TUTORIAL SHOWCASE SEED
# ==============================================================================

static func _to_json_safe(v: Variant) -> Variant:
	match typeof(v):
		TYPE_VECTOR3:
			var vec3: Vector3 = v
			return [vec3.x, vec3.y, vec3.z]
		TYPE_VECTOR2:
			var vec2: Vector2 = v
			return [vec2.x, vec2.y]
		TYPE_PACKED_FLOAT32_ARRAY:
			var out_f32: Array = []
			for x in (v as PackedFloat32Array):
				out_f32.append(0.0 if (is_nan(x) or is_inf(x)) else float(x))
			return out_f32
		TYPE_PACKED_FLOAT64_ARRAY:
			var out_f64: Array = []
			for x in (v as PackedFloat64Array):
				out_f64.append(0.0 if (is_nan(x) or is_inf(x)) else float(x))
			return out_f64
		TYPE_PACKED_INT32_ARRAY:
			var out_i32: Array = []
			for x in (v as PackedInt32Array):
				out_i32.append(int(x))
			return out_i32
		TYPE_PACKED_STRING_ARRAY:
			var out_s: Array = []
			for x in (v as PackedStringArray):
				out_s.append(String(x))
			return out_s
		TYPE_ARRAY:
			var out_a: Array = []
			for item in (v as Array):
				out_a.append(_to_json_safe(item))
			return out_a
		TYPE_DICTIONARY:
			var out_d: Dictionary = {}
			var src_d: Dictionary = v
			for k in src_d:
				out_d[str(k)] = _to_json_safe(src_d[k])
			return out_d
		TYPE_FLOAT:
			var fv := float(v)
			return 0.0 if (is_nan(fv) or is_inf(fv)) else fv
		_:
			return v


static func _vec3_from_variant(v: Variant, fallback: Vector3 = Vector3.ZERO) -> Vector3:
	if v is Vector3:
		return v
	if v is Array:
		var arr: Array = v
		if arr.size() >= 3:
			return Vector3(float(arr[0]), float(arr[1]), float(arr[2]))
	return fallback


static func _to_float_array(v: Variant) -> Array[float]:
	var out: Array[float] = []
	if v is Array:
		for item in (v as Array):
			out.append(float(item))
	return out


static func _to_string_array(v: Variant) -> Array[String]:
	var out: Array[String] = []
	if v is Array:
		for item in (v as Array):
			out.append(String(item))
	return out


static func _to_bool_array(v: Variant, expected_size: int = -1) -> Array[bool]:
	var out: Array[bool] = []
	if v is Array:
		for item in (v as Array):
			out.append(bool(item))
	if expected_size > 0:
		while out.size() < expected_size:
			out.append(false)
		if out.size() > expected_size:
			out.resize(expected_size)
	return out


static func _to_dict_array(v: Variant) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if v is Array:
		for item in (v as Array):
			if item is Dictionary:
				out.append((item as Dictionary).duplicate(true))
	return out


static func _to_packed_float32(v: Variant) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	if v is PackedFloat32Array:
		return (v as PackedFloat32Array).duplicate()
	if v is Array:
		var arr: Array = v
		out.resize(arr.size())
		for i in range(arr.size()):
			out[i] = float(arr[i])
	return out


func reset_state() -> void:
	## Reset all simulation collections, ledgers, consumables, probes, and SOP progress to a clean baseline.
	earth_mode = false
	sim_hours = 0.0
	paused = false
	time_scale = 1.0
	_accum_hours = 0.0
	mars_clock_linked = false
	world_sol = 1
	world_minutes_in_sol = 540.0
	world_sol_length_min = 1477.0
	world_time_scale_min_per_sec = 3.3
	cabin_temp_c = 23.0
	cabin_rh = 0.65
	cabin_co2_ppm = 1000.0
	canopy_airflow_m_s = 0.35
	carboy_capacity_l = 10.0
	carboy_water_l = 0.0
	jugs = {
		"part_a": {"name": "Part A (Ca/NO3/NH4/Fe-EDTA)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
		"part_b": {"name": "Part B (P/K/Mg/S)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
		"ph_down": {"name": "pH Down (0.4M HNO3)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
		"ph_up": {"name": "pH Up (0.4M KOH)", "remaining_ml": 4000.0, "capacity_ml": 4000.0, "dosed_ml": 0.0},
	}
	transit_probe_drift = not earth_mode
	handheld_probe = {
		"ph_drift": -0.65 if transit_probe_drift else 0.0,
		"ec_drift_factor": 1.0,
		"dips_since_cal": 0,
		"hours_since_cal": 0.0,
		"last_calibrated_clock": "EDL Transit Drift (Uncalibrated)" if transit_probe_drift else "Factory Cal (Sol 1)",
		"last_buffer_check": {},
	}
	_ppfd_cache_dirty = true
	_utility_history.clear()
	sample_log.clear()
	total_water_drawn_l = 0.0
	total_water_dumped_l = 0.0
	total_transpired_l = 0.0
	total_energy_kwh = 0.0
	current_power_w = 0.0
	total_harvest_fresh_g = 0.0
	total_harvest_dry_g = 0.0
	total_harvest_count = 0
	harvest_by_crop = {"lettuce": 0.0, "tomato": 0.0, "potato": 0.0}
	manual_readings_taken = 0
	manual_reading_times_h.clear()
	manual_ph_doses = 0
	handheld_calibrations_done = 0
	acid_cliff_observed = false
	manual_ph_up_recoveries = 0
	acid_cliff_recovered_verified = false
	earth_rockwool_plugs = INITIAL_STERILE_PLUGS
	basalt_wool_plugs = 0
	use_basalt_plugs = false
	edl_crumbled_plugs_lost = 0 if earth_mode else DEFAULT_EDL_CRUMBLED_PLUGS
	edl_transit_notice_acknowledged = false
	used_rockwool_plugs = 0
	rockwool_reserve_packs = INITIAL_RESERVE_PACKS
	total_plugs_autoclaved = 0
	total_plugs_discarded_attrition = 0
	compost_biomass_kg = 0.0
	compost_tea_ml = 0.0
	total_compost_tea_dosed_ml = 0.0
	has_copied_dosing_ruleset = false
	copied_dosing_ruleset_json = ""
	racks.clear()
	dwc_units.clear()
	reservoirs.clear()
	channels.clear()
	lights.clear()
	plants.clear()
	_next_id = 1
	_bath_seq = 1
	_germ_batch_seq = 1
	alerts.clear()
	active_alert = {}
	first_mars_sprout_logged = false
	first_mars_sprout_sol = 0
	first_mars_sprout_hour = -1.0
	first_mars_sprout_unit_id = ""
	first_mars_sprout_slot_idx = -1
	first_mars_sprout_crop = ""
	first_sprout_recorded = false
	first_sprout_sol = 0.0
	first_sprout_crop = ""
	first_sprout_container = ""
	if economy != null:
		economy.reset_state()
		economy.enabled = not earth_mode
	_init_autoclave()
	_init_germination_bath()
	_init_protocols()


func serialize_state() -> Dictionary:
	## Serialize complete HydroSim state into pure JSON-safe primitives (Vector3 -> [x,y,z],
	## PackedFloat32Array -> Array[float], integer dictionary keys like tier_notes -> String keys).
	var proto_progress: Array = []
	for p: Dictionary in protocols:
		var steps_done: Dictionary = {}
		for st: Dictionary in p.get("steps", []):
			steps_done[String(st.get("id", ""))] = bool(st.get("done", false))
		proto_progress.append({
			"id": String(p.get("id", "")),
			"complete": bool(p.get("complete", false)),
			"steps_done": steps_done,
		})

	return {
		"schema": SAVE_SCHEMA,
		"version": SAVE_VERSION,
		"earth_mode": earth_mode,
		"sim_hours": sim_hours,
		"paused": paused,
		"time_scale": time_scale,
		"accum_hours": _accum_hours,
		"mars_clock_linked": mars_clock_linked,
		"world_sol": world_sol,
		"world_minutes_in_sol": world_minutes_in_sol,
		"world_sol_length_min": world_sol_length_min,
		"world_time_scale_min_per_sec": world_time_scale_min_per_sec,
		"next_id": _next_id,
		"bath_seq": _bath_seq,
		"germ_batch_seq": _germ_batch_seq,
		"first_mars_sprout_logged": first_mars_sprout_logged,
		"first_mars_sprout_sol": first_mars_sprout_sol,
		"first_mars_sprout_hour": first_mars_sprout_hour,
		"first_mars_sprout_unit_id": first_mars_sprout_unit_id,
		"first_mars_sprout_slot_idx": first_mars_sprout_slot_idx,
		"first_mars_sprout_crop": first_mars_sprout_crop,
		"first_sprout_recorded": first_sprout_recorded,
		"first_sprout_sol": first_sprout_sol,
		"first_sprout_crop": first_sprout_crop,
		"first_sprout_container": first_sprout_container,
		"edl_crumbled_plugs_lost": edl_crumbled_plugs_lost,
		"edl_transit_notice_acknowledged": edl_transit_notice_acknowledged,
		"cabin_temp_c": cabin_temp_c,
		"cabin_rh": cabin_rh,
		"cabin_co2_ppm": cabin_co2_ppm,
		"canopy_airflow_m_s": canopy_airflow_m_s,
		"carboy_capacity_l": carboy_capacity_l,
		"carboy_water_l": carboy_water_l,
		"jugs": _to_json_safe(jugs),
		"handheld_probe": _to_json_safe(handheld_probe),
		"sterile_rockwool_plugs": sterile_rockwool_plugs,
		"earth_rockwool_plugs": earth_rockwool_plugs,
		"basalt_wool_plugs": basalt_wool_plugs,
		"use_basalt_plugs": use_basalt_plugs,
		"used_rockwool_plugs": used_rockwool_plugs,
		"rockwool_reserve_packs": rockwool_reserve_packs,
		"total_plugs_autoclaved": total_plugs_autoclaved,
		"total_plugs_discarded_attrition": total_plugs_discarded_attrition,
		"compost_biomass_kg": compost_biomass_kg,
		"compost_tea_ml": compost_tea_ml,
		"total_compost_tea_dosed_ml": total_compost_tea_dosed_ml,
		"autoclave": _to_json_safe(autoclave),
		"has_copied_dosing_ruleset": has_copied_dosing_ruleset,
		"copied_dosing_ruleset_json": copied_dosing_ruleset_json,
		"utility_history": _to_json_safe(_utility_history),
		"sample_log": _to_json_safe(sample_log),
		"total_water_drawn_l": total_water_drawn_l,
		"total_water_dumped_l": total_water_dumped_l,
		"total_transpired_l": total_transpired_l,
		"total_energy_kwh": total_energy_kwh,
		"current_power_w": current_power_w,
		"total_harvest_fresh_g": total_harvest_fresh_g,
		"total_harvest_dry_g": total_harvest_dry_g,
		"total_harvest_count": total_harvest_count,
		"harvest_by_crop": _to_json_safe(harvest_by_crop),
		"manual_readings_taken": manual_readings_taken,
		"manual_reading_times_h": _to_json_safe(manual_reading_times_h),
		"manual_ph_doses": manual_ph_doses,
		"handheld_calibrations_done": handheld_calibrations_done,
		"acid_cliff_observed": acid_cliff_observed,
		"manual_ph_up_recoveries": manual_ph_up_recoveries,
		"acid_cliff_recovered_verified": acid_cliff_recovered_verified,
		"racks": _to_json_safe(racks),
		"dwc_units": _to_json_safe(dwc_units),
		"reservoirs": _to_json_safe(reservoirs),
		"channels": _to_json_safe(channels),
		"lights": _to_json_safe(lights),
		"plants": _to_json_safe(plants),
		"germination_baths": _to_json_safe(germination_baths),
		"alerts": _to_json_safe(alerts),
		"active_alert": _to_json_safe(active_alert),
		"protocols_progress": proto_progress,
		"transit_probe_drift": transit_probe_drift,
		"economy": economy.serialize_state() if economy != null else {},
	}


func deserialize_state(data: Dictionary) -> bool:
	## Restore HydroSim state from a dictionary produced by serialize_state() (including after JSON round-trip).
	## Uses defensive .get() fallbacks so older saves missing new fields load cleanly without crashes.
	if not (data is Dictionary) or data.is_empty():
		return false

	reset_state()

	earth_mode = bool(data.get("earth_mode", false))
	sim_hours = float(data.get("sim_hours", 0.0))
	paused = bool(data.get("paused", false))
	time_scale = float(data.get("time_scale", 1.0))
	_accum_hours = float(data.get("accum_hours", 0.0))
	mars_clock_linked = bool(data.get("mars_clock_linked", false))
	world_sol = maxi(1, int(data.get("world_sol", 1)))
	world_minutes_in_sol = float(data.get("world_minutes_in_sol", 540.0))
	world_sol_length_min = maxf(60.0, float(data.get("world_sol_length_min", 1477.0)))
	world_time_scale_min_per_sec = maxf(0.0, float(data.get("world_time_scale_min_per_sec", 3.3)))
	_next_id = maxi(1, int(data.get("next_id", 1)))
	_bath_seq = maxi(1, int(data.get("bath_seq", 1)))
	_germ_batch_seq = maxi(1, int(data.get("germ_batch_seq", 1)))
	first_mars_sprout_logged = bool(data.get("first_mars_sprout_logged", false))
	first_mars_sprout_sol = int(data.get("first_mars_sprout_sol", 0))
	first_mars_sprout_hour = float(data.get("first_mars_sprout_hour", -1.0))
	first_mars_sprout_unit_id = String(data.get("first_mars_sprout_unit_id", ""))
	first_mars_sprout_slot_idx = int(data.get("first_mars_sprout_slot_idx", -1))
	first_mars_sprout_crop = String(data.get("first_mars_sprout_crop", ""))
	first_sprout_recorded = bool(data.get("first_sprout_recorded", first_mars_sprout_logged))
	first_sprout_sol = float(data.get("first_sprout_sol", float(first_mars_sprout_sol)))
	first_sprout_crop = String(data.get("first_sprout_crop", first_mars_sprout_crop))
	first_sprout_container = String(data.get("first_sprout_container", first_mars_sprout_unit_id))
	edl_crumbled_plugs_lost = maxi(0, int(data.get("edl_crumbled_plugs_lost", 0 if earth_mode else DEFAULT_EDL_CRUMBLED_PLUGS)))
	edl_transit_notice_acknowledged = bool(data.get("edl_transit_notice_acknowledged", false))
	transit_probe_drift = bool(data.get("transit_probe_drift", false))

	cabin_temp_c = clampf(float(data.get("cabin_temp_c", 23.0)), 12.0, 36.0)
	cabin_rh = clampf(float(data.get("cabin_rh", 0.65)), 0.20, 0.98)
	cabin_co2_ppm = clampf(float(data.get("cabin_co2_ppm", 1000.0)), 250.0, 2500.0)
	canopy_airflow_m_s = clampf(float(data.get("canopy_airflow_m_s", 0.35)), 0.05, 1.20)
	carboy_capacity_l = maxf(1.0, float(data.get("carboy_capacity_l", 10.0)))
	carboy_water_l = clampf(float(data.get("carboy_water_l", 0.0)), 0.0, carboy_capacity_l)

	# Stock jugs (defensive merge per jug key)
	var raw_jugs: Variant = data.get("jugs", null)
	if raw_jugs is Dictionary:
		for jk in jugs:
			if (raw_jugs as Dictionary).has(jk) and (raw_jugs as Dictionary)[jk] is Dictionary:
				var sj: Dictionary = (raw_jugs as Dictionary)[jk]
				jugs[jk]["remaining_ml"] = maxf(0.0, float(sj.get("remaining_ml", jugs[jk]["remaining_ml"])))
				jugs[jk]["capacity_ml"] = maxf(1.0, float(sj.get("capacity_ml", jugs[jk]["capacity_ml"])))
				jugs[jk]["dosed_ml"] = maxf(0.0, float(sj.get("dosed_ml", 0.0)))

	# Handheld probe drift & calibration state
	var raw_probe: Variant = data.get("handheld_probe", null)
	if raw_probe is Dictionary:
		var sp: Dictionary = raw_probe
		handheld_probe["ph_drift"] = clampf(float(sp.get("ph_drift", 0.0)), -1.5, 1.5)
		handheld_probe["ec_drift_factor"] = clampf(float(sp.get("ec_drift_factor", 1.0)), 0.5, 1.5)
		handheld_probe["dips_since_cal"] = maxi(0, int(sp.get("dips_since_cal", 0)))
		handheld_probe["hours_since_cal"] = maxf(0.0, float(sp.get("hours_since_cal", 0.0)))
		handheld_probe["last_calibrated_clock"] = String(sp.get("last_calibrated_clock", "Factory Cal (Sol 1)"))
		var lbc: Variant = sp.get("last_buffer_check", {})
		handheld_probe["last_buffer_check"] = (lbc as Dictionary).duplicate(true) if lbc is Dictionary else {}

	# Rockwool, Martian Basalt Wool, Keiko compost tea & autoclave (100% legacy save compatible!)
	if data.has("earth_rockwool_plugs") or data.has("basalt_wool_plugs"):
		earth_rockwool_plugs = maxi(0, int(data.get("earth_rockwool_plugs", INITIAL_STERILE_PLUGS)))
		basalt_wool_plugs = maxi(0, int(data.get("basalt_wool_plugs", 0)))
	else:
		earth_rockwool_plugs = maxi(0, int(data.get("sterile_rockwool_plugs", INITIAL_STERILE_PLUGS)))
		basalt_wool_plugs = 0
	use_basalt_plugs = bool(data.get("use_basalt_plugs", false))
	used_rockwool_plugs = maxi(0, int(data.get("used_rockwool_plugs", 0)))
	rockwool_reserve_packs = maxi(0, int(data.get("rockwool_reserve_packs", INITIAL_RESERVE_PACKS)))
	total_plugs_autoclaved = maxi(0, int(data.get("total_plugs_autoclaved", 0)))
	total_plugs_discarded_attrition = maxi(0, int(data.get("total_plugs_discarded_attrition", 0)))
	compost_biomass_kg = maxf(0.0, float(data.get("compost_biomass_kg", 0.0)))
	compost_tea_ml = maxf(0.0, float(data.get("compost_tea_ml", 0.0)))
	total_compost_tea_dosed_ml = maxf(0.0, float(data.get("total_compost_tea_dosed_ml", 0.0)))
	var raw_ac: Variant = data.get("autoclave", null)
	if raw_ac is Dictionary:
		var sac: Dictionary = raw_ac
		for k in autoclave:
			if sac.has(k):
				autoclave[k] = sac[k]
		autoclave["loaded_plugs"] = maxi(0, int(autoclave.get("loaded_plugs", 0)))
		autoclave["sterilized_yield"] = maxi(0, int(autoclave.get("sterilized_yield", 0)))
		autoclave["discarded_attrition"] = maxi(0, int(autoclave.get("discarded_attrition", 0)))
		autoclave["cycles_completed"] = maxi(0, int(autoclave.get("cycles_completed", 0)))
		autoclave["water_l"] = maxf(0.0, float(autoclave.get("water_l", 1.0)))
		autoclave["temp_c"] = float(autoclave.get("temp_c", cabin_temp_c))
		autoclave["pressure_psi"] = maxf(0.0, float(autoclave.get("pressure_psi", 0.0)))
		autoclave["elapsed_min"] = maxf(0.0, float(autoclave.get("elapsed_min", 0.0)))
		autoclave["active_watts"] = maxf(0.0, float(autoclave.get("active_watts", 0.0)))
		autoclave["door_locked"] = bool(autoclave.get("door_locked", false))

	has_copied_dosing_ruleset = bool(data.get("has_copied_dosing_ruleset", false))
	copied_dosing_ruleset_json = String(data.get("copied_dosing_ruleset_json", ""))

	# Ledgers & sample logs
	_utility_history = _to_dict_array(data.get("utility_history", []))
	sample_log = _to_dict_array(data.get("sample_log", []))
	total_water_drawn_l = maxf(0.0, float(data.get("total_water_drawn_l", 0.0)))
	total_water_dumped_l = maxf(0.0, float(data.get("total_water_dumped_l", 0.0)))
	total_transpired_l = maxf(0.0, float(data.get("total_transpired_l", 0.0)))
	total_energy_kwh = maxf(0.0, float(data.get("total_energy_kwh", 0.0)))
	current_power_w = maxf(0.0, float(data.get("current_power_w", 0.0)))
	total_harvest_fresh_g = maxf(0.0, float(data.get("total_harvest_fresh_g", 0.0)))
	total_harvest_dry_g = maxf(0.0, float(data.get("total_harvest_dry_g", 0.0)))
	total_harvest_count = maxi(0, int(data.get("total_harvest_count", 0)))
	var raw_hbc: Variant = data.get("harvest_by_crop", null)
	if raw_hbc is Dictionary:
		for ck in (raw_hbc as Dictionary):
			harvest_by_crop[String(ck)] = float((raw_hbc as Dictionary)[ck])
	manual_readings_taken = maxi(0, int(data.get("manual_readings_taken", 0)))
	manual_reading_times_h = _to_float_array(data.get("manual_reading_times_h", []))
	manual_ph_doses = maxi(0, int(data.get("manual_ph_doses", 0)))
	handheld_calibrations_done = maxi(0, int(data.get("handheld_calibrations_done", 0)))
	acid_cliff_observed = bool(data.get("acid_cliff_observed", false))
	manual_ph_up_recoveries = maxi(0, int(data.get("manual_ph_up_recoveries", 0)))
	acid_cliff_recovered_verified = bool(data.get("acid_cliff_recovered_verified", false))

	# 1. Racks (restore Vector3 pos, Array[float] tier_heights, and int-keyed tier_notes!)
	var raw_racks: Variant = data.get("racks", null)
	if raw_racks is Dictionary:
		for rk_k in (raw_racks as Dictionary):
			var rk_id := String(rk_k)
			var src: Dictionary = ((raw_racks as Dictionary)[rk_k] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", rk_id))
			src["pos"] = _vec3_from_variant(src.get("pos", Vector3.ZERO))
			src["yaw"] = float(src.get("yaw", 0.0))
			src["tiers"] = int(src.get("tiers", 1))
			src["fixed_led_height"] = bool(src.get("fixed_led_height", int(src["tiers"]) >= 3))
			src["tou_daytime_only"] = bool(src.get("tou_daytime_only", false))
			src["tier_heights"] = _to_float_array(src.get("tier_heights", [0.84]))
			var restored_notes: Dictionary = {}
			var raw_notes: Variant = src.get("tier_notes", {})
			if raw_notes is Dictionary:
				for tk in (raw_notes as Dictionary):
					var tv: Variant = (raw_notes as Dictionary)[tk]
					if tv is Dictionary and not (tv as Dictionary).is_empty():
						var tnd: Dictionary = tv
						restored_notes[int(tk)] = {
							"started_sol": int(tnd.get("started_sol", 1)),
							"started_date": String(tnd.get("started_date", "")),
							"crop_key": String(tnd.get("crop_key", "lettuce")),
							"side": -1 if int(tnd.get("side", 1)) < 0 else 1,
						}
			src["tier_notes"] = restored_notes
			racks[rk_id] = src

	# 2. DWC Units
	var raw_dwcs: Variant = data.get("dwc_units", null)
	if raw_dwcs is Dictionary:
		for dk in (raw_dwcs as Dictionary):
			var dwc_id := String(dk)
			var src: Dictionary = ((raw_dwcs as Dictionary)[dk] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", dwc_id))
			src["pos"] = _vec3_from_variant(src.get("pos", Vector3.ZERO))
			src["yaw"] = float(src.get("yaw", 0.0))
			src["site_count"] = int(src.get("site_count", 1))
			src["tou_daytime_only"] = bool(src.get("tou_daytime_only", false))
			src["started_sol"] = int(src.get("started_sol", 0))
			src["started_date"] = String(src.get("started_date", ""))
			src["crop_key"] = String(src.get("crop_key", ""))
			dwc_units[dwc_id] = src

	# 3. Reservoirs
	var raw_res: Variant = data.get("reservoirs", null)
	if raw_res is Dictionary:
		for rk in (raw_res as Dictionary):
			var res_id := String(rk)
			var src: Dictionary = ((raw_res as Dictionary)[rk] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", res_id))
			src["pos"] = _vec3_from_variant(src.get("pos", Vector3.ZERO))
			src["yaw"] = float(src.get("yaw", 0.0))
			src["is_dwc"] = bool(src.get("is_dwc", false))
			src["pump_on"] = bool(src.get("pump_on", false))
			src["pump_fault"] = bool(src.get("pump_fault", false))
			src["peristaltic_installed"] = bool(src.get("peristaltic_installed", false))
			src["peristaltic_enabled"] = bool(src.get("peristaltic_enabled", false))
			src["doser_firmware_v2"] = bool(src.get("doser_firmware_v2", false))
			src["doser_v2_active_phase"] = String(src.get("doser_v2_active_phase", ""))
			src["peristaltic_poll_interval_min"] = clampf(float(src.get("peristaltic_poll_interval_min", 30.0)), 5.0, 180.0)
			src["peristaltic_last_poll_h"] = float(src.get("peristaltic_last_poll_h", -999.0))
			src["peristaltic_head_active"] = _to_bool_array(src.get("peristaltic_head_active", [false, false, false, false]), 4)
			var ions: Dictionary = {}
			var raw_ions: Variant = src.get("ions_mol", {})
			for e in ELEMENTS:
				ions[e] = float((raw_ions as Dictionary).get(e, 0.0)) if raw_ions is Dictionary else 0.0
			src["ions_mol"] = ions
			if not (src.get("dosing_rules", null) is Array):
				src["dosing_rules"] = []
			if not (src.get("last_measured_ions_mm", null) is Dictionary):
				src["last_measured_ions_mm"] = {}
			if not (src.get("last_ion_assay", null) is Dictionary):
				src["last_ion_assay"] = {}
			reservoirs[res_id] = src

	# 4. Channels
	var raw_chs: Variant = data.get("channels", null)
	if raw_chs is Dictionary:
		for ck in (raw_chs as Dictionary):
			var ch_id := String(ck)
			var src: Dictionary = ((raw_chs as Dictionary)[ck] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", ch_id))
			src["tier_idx"] = int(src.get("tier_idx", 0))
			src["lane_idx"] = int(src.get("lane_idx", 0))
			src["site_count"] = int(src.get("site_count", 0))
			src["site_x_offsets"] = _to_float_array(src.get("site_x_offsets", []))
			src["site_plants"] = _to_string_array(src.get("site_plants", []))
			src["cached_site_ppfd"] = _to_packed_float32(src.get("cached_site_ppfd", []))
			channels[ch_id] = src

	# 5. Lights
	var raw_lights: Variant = data.get("lights", null)
	if raw_lights is Dictionary:
		for lk in (raw_lights as Dictionary):
			var led_id := String(lk)
			var src: Dictionary = ((raw_lights as Dictionary)[lk] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", led_id))
			src["tier_idx"] = int(src.get("tier_idx", 0))
			src["bar_count"] = int(src.get("bar_count", 2))
			src["bar_z_offsets"] = _to_float_array(src.get("bar_z_offsets", [0.0]))
			src["fixed_height"] = bool(src.get("fixed_height", false))
			src["tou_daytime_only"] = bool(src.get("tou_daytime_only", false))
			src["enabled"] = bool(src.get("enabled", true))
			lights[led_id] = src

	# 6. Plants
	var raw_plants: Variant = data.get("plants", null)
	if raw_plants is Dictionary:
		for pk in (raw_plants as Dictionary):
			var pid := String(pk)
			var src: Dictionary = ((raw_plants as Dictionary)[pk] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", pid))
			src["site_idx"] = int(src.get("site_idx", 0))
			src["alive"] = bool(src.get("alive", true))
			src["harvest_count"] = maxi(0, int(src.get("harvest_count", 0)))
			src["total_harvested_g"] = maxf(0.0, float(src.get("total_harvested_g", 0.0)))
			src["flush_age_h"] = maxf(0.0, float(src.get("flush_age_h", 0.0)))
			src["planted_sol"] = maxi(1, int(src.get("planted_sol", 1)))
			src["planted_date"] = String(src.get("planted_date", "Sol 1"))
			src["plug_material"] = String(src.get("plug_material", "earth"))
			src["plug_certified"] = bool(src.get("plug_certified", true))
			src["germ_offset_h"] = float(src.get("germ_offset_h", 0.0))
			src["germ_progress"] = float(src.get("germ_progress", 1.0 if String(src.get("stage", "germinating")) != "germinating" else 0.5))
			src["visual_seed"] = int(src.get("visual_seed", _sim_hash_int(pid, 17)))
			src["height_scale"] = float(src.get("height_scale", 1.0))
			src["yaw_rad"] = float(src.get("yaw_rad", 0.0))
			src["tilt_deg"] = float(src.get("tilt_deg", 4.0))
			src["leaf_spread"] = float(src.get("leaf_spread", 1.0))
			var pnuts: Dictionary = {}
			var raw_pn: Variant = src.get("nutrients_mol", {})
			for e in ELEMENTS:
				pnuts[e] = float((raw_pn as Dictionary).get(e, 0.0)) if raw_pn is Dictionary else 0.0
			src["nutrients_mol"] = pnuts
			plants[pid] = src

	# 7. Germination Baths
	var raw_baths: Variant = data.get("germination_baths", null)
	if raw_baths is Dictionary:
		for bk in (raw_baths as Dictionary):
			var bid := String(bk)
			var src: Dictionary = ((raw_baths as Dictionary)[bk] as Dictionary).duplicate(true)
			src["id"] = String(src.get("id", bid))
			src["pos"] = _vec3_from_variant(src.get("pos", Vector3.ZERO))
			src["yaw"] = float(src.get("yaw", 0.0))
			src["tier_idx"] = int(src.get("tier_idx", -1))
			src["slot_count"] = int(src.get("slot_count", 15))
			src["aerator_on"] = bool(src.get("aerator_on", false))
			src["light_on"] = bool(src.get("light_on", false))
			src["started_sol"] = int(src.get("started_sol", 0))
			src["started_date"] = String(src.get("started_date", ""))
			var restored_slots: Array[Dictionary] = []
			var raw_slots: Variant = src.get("slots", [])
			if raw_slots is Array:
				for si in range((raw_slots as Array).size()):
					var sd_v: Variant = (raw_slots as Array)[si]
					if sd_v is Dictionary:
						var sd: Dictionary = (sd_v as Dictionary).duplicate(true)
						sd["idx"] = int(sd.get("idx", si))
						sd["germ_offset_h"] = float(sd.get("germ_offset_h", 0.0))
						sd["germ_progress"] = float(sd.get("germ_progress", 1.0 if String(sd.get("state", "empty")) == "rooted" else (0.45 if String(sd.get("state", "empty")) == "sprouting" else 0.0)))
						sd["visual_seed"] = int(sd.get("visual_seed", _sim_hash_int("%s_r%d" % [bid, si], 11)))
						sd["height_scale"] = float(sd.get("height_scale", 1.0))
						sd["yaw_rad"] = float(sd.get("yaw_rad", 0.0))
						sd["tilt_deg"] = float(sd.get("tilt_deg", 4.0))
						sd["leaf_spread"] = float(sd.get("leaf_spread", 1.0))
						sd["sown_sol"] = int(sd.get("sown_sol", 0))
						sd["sown_clock"] = String(sd.get("sown_clock", ""))
						sd["sown_date"] = String(sd.get("sown_date", ""))
						sd["sown_sim_h"] = float(sd.get("sown_sim_h", -1.0))
						sd["plug_material"] = String(sd.get("plug_material", "earth"))
						sd["plug_certified"] = bool(sd.get("plug_certified", true))
						restored_slots.append(sd)
			src["slots"] = restored_slots
			germination_baths[bid] = src
	_sync_primary_bath_alias()

	# 8. Alerts & Protocol historical progress
	alerts = _to_dict_array(data.get("alerts", []))
	var raw_aa: Variant = data.get("active_alert", {})
	active_alert = (raw_aa as Dictionary).duplicate(true) if raw_aa is Dictionary else {}

	var raw_pp: Variant = data.get("protocols_progress", null)
	if raw_pp is Array:
		var by_id := {}
		for item in (raw_pp as Array):
			if item is Dictionary:
				by_id[String((item as Dictionary).get("id", ""))] = item
		for p: Dictionary in protocols:
			var pid := String(p.get("id", ""))
			if by_id.has(pid):
				var saved_p: Dictionary = by_id[pid]
				var sdone: Variant = saved_p.get("steps_done", {})
				if sdone is Dictionary:
					for st: Dictionary in p.get("steps", []):
						var sid := String(st.get("id", ""))
						if (sdone as Dictionary).has(sid):
							st["done"] = bool((sdone as Dictionary)[sid])
				p["complete"] = _all_steps_done(p["steps"])

	# 8B. Martian Economy state (defensive fallback if loading an older save without "economy")
	if economy != null:
		var raw_eco: Variant = data.get("economy", null)
		if raw_eco is Dictionary and not (raw_eco as Dictionary).is_empty():
			economy.deserialize_state(raw_eco as Dictionary)
		economy.enabled = not earth_mode

	# 9. Recompute all derived physics & caches
	for res_id: String in reservoirs:
		_recompute_solution_state(reservoirs[res_id])
	invalidate_ppfd_cache()
	_ensure_ppfd_cache()
	_recompute_instant_power()
	_evaluate_protocols()
	state_changed.emit()
	return true


func get_save_summary() -> Dictionary:
	## Compact summary metadata for Load Save menu cards.
	var living := 0
	var mature := 0
	var dead := 0
	for pid: String in plants:
		var p: Dictionary = plants[pid]
		if bool(p.get("alive", true)):
			living += 1
			if String(p.get("stage", "")) == "harvestable":
				mature += 1
		else:
			dead += 1
	var done_sops := 0
	for sop: Dictionary in protocols:
		if bool(sop.get("complete", false)):
			done_sops += 1
	return {
		"living_plants": living,
		"mature_plants": mature,
		"dead_plants": dead,
		"total_harvest_g": total_harvest_fresh_g,
		"racks": racks.size(),
		"dwc_units": dwc_units.size(),
		"germination_baths": germination_baths.size(),
		"protocols_completed": done_sops,
		"protocols_total": protocols.size(),
		"sol": get_current_sol(),
		"earth_mode": earth_mode,
		"cash_balance": economy.cash_balance if economy != null else 45000.0,
		"unread_inbox": economy.get_unread_count() if economy != null else 0,
		"storm_state": economy.storm_state if economy != null else "CLEAR",
		"dust_tau": economy.dust_tau if economy != null else 0.35,
		"first_sprout_recorded": first_sprout_recorded,
		"ship06_used_kg": economy.get_ship06_used_mass_kg() if economy != null else 0.0,
		"ship06_max_kg": economy.get_ship06_max_mass_kg() if economy != null else 120.0,
	}


func _extract_station_pose(station_positions: Dictionary, key: String, default_pos: Vector3, default_yaw: float = 0.0) -> Dictionary:
	if station_positions.has(key):
		var v: Variant = station_positions[key]
		if v is Vector3:
			return {"pos": v, "yaw": default_yaw}
		if v is Dictionary:
			var d: Dictionary = v
			return {
				"pos": _vec3_from_variant(d.get("pos", default_pos), default_pos),
				"yaw": float(d.get("yaw", default_yaw)),
			}
	return {"pos": default_pos, "yaw": default_yaw}


func _titrate_to_target_ph(res_id: String, target_ph: float) -> void:
	if not reservoirs.has(res_id):
		return
	var r: Dictionary = reservoirs[res_id]
	var cur_ph := float(r["ph"])
	if cur_ph > target_ph:
		var guard := 0
		while float(r["ph"]) > target_ph + 0.02 and guard < 120:
			var step_ml := 1.0 if (float(r["ph"]) - target_ph) > 0.35 else 0.25
			dose_reservoir_from_jug(res_id, "ph_down", step_ml, false, false)
			guard += 1
	elif cur_ph < target_ph:
		var guard := 0
		while float(r["ph"]) < target_ph - 0.02 and guard < 120:
			var step_ml := 1.5 if (target_ph - float(r["ph"])) > 0.35 else 0.30
			dose_reservoir_from_jug(res_id, "ph_up", step_ml, false, false)
			guard += 1


func _configure_seeded_plant(pid: String, dry_kg: float, age_h: float, stage: String, crop_key: String, fe_ratio: float = 1.0) -> void:
	if not plants.has(pid):
		return
	var p: Dictionary = plants[pid]
	var spec: Dictionary = CROP_SPECS[crop_key]
	p["dry_kg"] = dry_kg
	p["age_h"] = age_h
	p["stage"] = stage
	p["tissue_water_kg"] = dry_kg * float(spec["turgor_water"])
	p["gdd_c_h"] = maxf(0.0, cabin_temp_c - LETTUCE_T_BASE_C) * age_h
	for e in ELEMENTS:
		var mult := fe_ratio if e == "Fe" else 1.05
		p["nutrients_mol"][e] = dry_kg * float(TARGET_TISSUE_MOL_PER_KG_DRY[e]) * mult


func get_mix_wait_remaining_min(res_id: String) -> float:
	## Return in-game minutes remaining until unmixed Part A / Part B concentrate dilutes below
	## MIX_SAFE_THRESHOLD_ML (2.0 mL), using the reservoir's real physical circulation mixing tau.
	## Returns 0.0 when it is safe to add the companion nutrient stock jug with zero gypsum precipitation.
	if not reservoirs.has(res_id):
		return 0.0
	var r: Dictionary = reservoirs[res_id]
	var unmixed := maxf(float(r.get("unmixed_a_ml", 0.0)), float(r.get("unmixed_b_ml", 0.0)))
	if unmixed <= MIX_SAFE_THRESHOLD_ML:
		return 0.0
	var vol := float(r.get("water_l", 0.0))
	var has_water := vol > 0.15
	var pump_running := bool(r.get("pump_on", false)) and not bool(r.get("pump_fault", false))
	var mix_tau_h := 0.024 if (pump_running and has_water and vol >= 1.5) else 6.0
	return maxf(0.0, mix_tau_h * log(unmixed / MIX_SAFE_THRESHOLD_ML) * 60.0)


func compute_stations_mars_operating_cost(res_ids: Array, light_ids: Array) -> Dictionary:
	## Compute live Mars outpost operating cost (power + ISRU water only, per solved OUTPOST_UNIT_ECONOMICS)
	## for a specified set of reservoirs and grow lights — updates live as players toggle pumps, lights,
	## dimmers, photoperiods, 4-head dosers, or water levels!
	var led_w := 0.0
	var led_kwh_sol := 0.0
	var active_leds := 0
	var seen_lights := {}
	for lid_v in light_ids:
		var lid := String(lid_v)
		if seen_lights.has(lid) or not lights.has(lid):
			continue
		seen_lights[lid] = true
		var l: Dictionary = lights[lid]
		var dimmer := float(l.get("dimmer_pct", 0.0))
		var photo_h := clampf(float(l.get("photoperiod_h", 16.0)), 0.0, MARS_SOL_HOURS)
		if bool(l.get("enabled", false)) and dimmer > 0.1 and photo_h > 0.01:
			active_leds += 1
			var rated_w := float(l.get("rated_watts", l.get("max_watts", 220.0)))
			var w := rated_w * (dimmer / 100.0)
			led_w += w
			led_kwh_sol += (w * photo_h) / 1000.0

	var pump_w := 0.0
	var pump_kwh_sol := 0.0
	var doser_w := 0.0
	var doser_kwh_sol := 0.0
	var water_fill_l := 0.0
	var active_pumps := 0
	var active_dosers := 0
	var res_set := {}
	for rid_v in res_ids:
		var rid := String(rid_v)
		if res_set.has(rid) or not reservoirs.has(rid):
			continue
		res_set[rid] = true
		var r: Dictionary = reservoirs[rid]
		water_fill_l += maxf(0.0, float(r.get("water_l", 0.0)))
		if bool(r.get("pump_on", false)) and not bool(r.get("pump_fault", false)):
			active_pumps += 1
			var pw := float(r.get("pump_watts", 14.0))
			pump_w += pw
			pump_kwh_sol += (pw * MARS_SOL_HOURS) / 1000.0
		if bool(r.get("peristaltic_installed", false)):
			var armed := bool(r.get("peristaltic_enabled", false))
			if armed:
				active_dosers += 1
			var dw := 4.0 if armed else 3.5 # 3.5 W controller standby + ~0.5 W average dosing pulse when armed
			doser_w += dw
			doser_kwh_sol += (dw * MARS_SOL_HOURS) / 1000.0

	# Estimate daily stomatal transpiration (L/sol) for all living plants fed by these reservoirs
	_ensure_ppfd_cache()
	var vpd_kpa := compute_vpd_kpa(cabin_temp_c, cabin_rh)
	var vpd_factor := clampf(vpd_kpa / 0.88, 0.16, 1.85)
	var airflow_factor := clampf(0.55 + canopy_airflow_m_s * 1.25, 0.45, 1.35)
	var water_l_per_sol := 0.0
	for ch_id: String in channels:
		var ch: Dictionary = channels[ch_id]
		var rid := String(ch.get("reservoir_id", ""))
		if not res_set.has(rid):
			continue
		var r: Dictionary = reservoirs[rid]
		var vol_l := float(r.get("water_l", 0.0))
		if vol_l <= 0.15:
			continue
		var ec := float(r.get("ec_ds_m", 0.0))
		var led := get_light_for_channel(ch)
		var led_on := (not led.is_empty()) and bool(led.get("enabled", false)) and float(led.get("dimmer_pct", 0.0)) > 0.1
		var photo_h := clampf(float(led.get("photoperiod_h", 16.0)), 0.0, MARS_SOL_HOURS) if led_on else 0.0
		var dark_h := maxf(0.0, MARS_SOL_HOURS - photo_h)
		var sp: Array = ch.get("site_plants", [])
		for si in range(sp.size()):
			var pid := String(sp[si])
			if pid == "" or not plants.has(pid):
				continue
			var p: Dictionary = plants[pid]
			if not bool(p.get("alive", false)):
				continue
			var ck := String(p.get("crop_key", "lettuce"))
			var spec: Dictionary = CROP_SPECS.get(ck, CROP_SPECS["lettuce"])
			var fp_m2 := float(spec["footprint_m2"])
			var sla_val := float(spec["sla_m2_kg"])
			var dry_kg := float(p.get("dry_kg", 0.0001))
			var leaf_dry := dry_kg * float(p.get("leaf_frac", 0.7)) * (1.0 - float(p.get("damage", 0.0)) * 0.65)
			var lai := maxf(leaf_dry * sla_val, 0.00025) / maxf(fp_m2, 1e-4)
			var f_int := 1.0 - exp(-BEER_K * lai)
			var f_wilt := clampf(1.0 - float(p.get("wilt", 0.0)) * 0.9, 0.0, 1.0)
			var f_root := clampf(1.0 - float(p.get("root_rot", 0.0)) * 0.85, 0.10, 1.0)
			var ec_hi := 1.85 if ck == "lettuce" else (2.60 if ck == "tomato" else 2.40)
			var ec_lo := 0.40 if ck == "lettuce" else 0.70
			var f_ec := 1.0
			if ec > ec_hi:
				f_ec = clampf(1.0 - (ec - ec_hi) * 0.45, 0.20, 1.0)
			elif ec < ec_lo:
				f_ec = clampf(0.35 + ec / ec_lo * 0.65, 0.35, 1.0)
			var ppfd_day := compute_site_ppfd(ch, si, true) if led_on else 18.0
			var rate_day := (0.009 + 0.088 * (ppfd_day / 300.0)) * vpd_factor * airflow_factor * f_wilt * f_ec * f_root
			var rate_night := 0.009 * vpd_factor * airflow_factor * f_wilt * f_ec * f_root
			water_l_per_sol += (rate_day * photo_h + rate_night * dark_h) * fp_m2 * f_int

	var total_w := led_w + pump_w + doser_w
	var kwh_per_sol := led_kwh_sol + pump_kwh_sol + doser_kwh_sol
	var power_usd_per_sol := kwh_per_sol * MARS_POWER_USD_PER_KWH
	var water_usd_per_sol := water_l_per_sol * MARS_WATER_USD_PER_L
	var water_fill_usd := water_fill_l * MARS_WATER_USD_PER_L
	var total_usd_per_sol := power_usd_per_sol + water_usd_per_sol
	var total_usd_per_month := total_usd_per_sol * 30.0
	return {
		"led_w": led_w,
		"pump_w": pump_w,
		"doser_w": doser_w,
		"total_w": total_w,
		"kwh_per_sol": kwh_per_sol,
		"power_usd_per_sol": power_usd_per_sol,
		"water_l_per_sol": water_l_per_sol,
		"water_usd_per_sol": water_usd_per_sol,
		"water_fill_l": water_fill_l,
		"water_fill_usd": water_fill_usd,
		"total_usd_per_sol": total_usd_per_sol,
		"total_usd_per_month": total_usd_per_month,
		"active_leds": active_leds,
		"active_pumps": active_pumps,
		"active_dosers": active_dosers,
	}


func _extract_station_pose_multi(station_positions: Dictionary, keys: Array[String], default_pos: Vector3, default_yaw: float = 0.0) -> Dictionary:
	for k in keys:
		if station_positions.has(k):
			return _extract_station_pose(station_positions, k, default_pos, default_yaw)
	return {"pos": default_pos, "yaw": default_yaw}


func _seed_earth_potato_dwc(pos: Vector3, yaw: float, water_l: float, tuber_submersion: float, tuber_rot: float) -> Dictionary:
	var dwc_id := add_dwc_bucket("dwc_20l", pos, yaw)
	var res_id := String(dwc_units[dwc_id]["reservoir_id"])
	var ch_id := String(dwc_units[dwc_id]["channel_id"])
	var led_id := String(dwc_units[dwc_id]["light_id"])
	fill_reservoir_utility(res_id, water_l)
	set_pump_on(res_id, true)
	# Scale Part A/B linearly with fill volume so Control (12 L) & Test (17.8 L) have IDENTICAL EC & pH!
	var dose_ml := water_l * 14.0
	dose_reservoir_from_jug(res_id, "part_a", dose_ml, false, false)
	reservoirs[res_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(res_id, "part_b", dose_ml, false, false)
	reservoirs[res_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(res_id, 5.75)
	channels[ch_id]["root_wetness"] = 1.0
	var pid := seed_site(ch_id, 0, "potato")
	_configure_seeded_plant(pid, 0.042, 960.0, "bulking", "potato")
	plants[pid]["tuber_dry_kg"] = 0.036
	plants[pid]["tuber_fresh_g"] = 0.036 * 4.8 * 1000.0
	plants[pid]["tuber_submersion"] = tuber_submersion
	plants[pid]["tuber_rot"] = tuber_rot
	return {"dwc_id": dwc_id, "res_id": res_id, "ch_id": ch_id, "led_id": led_id, "plant_id": pid}


func _seed_earth_tomato_dwc(pos: Vector3, yaw: float) -> Dictionary:
	var dwc_id := add_dwc_bucket("dwc_20l", pos, yaw)
	var res_id := String(dwc_units[dwc_id]["reservoir_id"])
	var ch_id := String(dwc_units[dwc_id]["channel_id"])
	var led_id := String(dwc_units[dwc_id]["light_id"])
	fill_reservoir_utility(res_id, 14.0)
	set_pump_on(res_id, true)
	dose_reservoir_from_jug(res_id, "part_a", 215.0, false, false)
	reservoirs[res_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(res_id, "part_b", 215.0, false, false)
	reservoirs[res_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(res_id, 5.90)
	channels[ch_id]["root_wetness"] = 1.0
	var pid := seed_site(ch_id, 0, "tomato")
	_configure_seeded_plant(pid, 0.036, 1248.0, "harvestable", "tomato")
	plants[pid]["fruit_dry_kg"] = 0.0125
	plants[pid]["fruit_fresh_g"] = 0.0125 * 14.3 * 1000.0
	plants[pid]["harvest_count"] = 0
	plants[pid]["blossom_end_rot"] = 0.0
	return {"dwc_id": dwc_id, "res_id": res_id, "ch_id": ch_id, "led_id": led_id, "plant_id": pid}


func seed_earth_tutorial_showcase(station_positions: Dictionary = {}) -> Dictionary:
	## Reset HydroSim and populate the live 5-station Earth TIST Training Greenhouse showcase
	## running 100% real HydroSim physics, chemistry, probes, controlled science-fair variables,
	## and a live Mars Operating Cost Demo Bay.
	reset_state()
	earth_mode = true
	cabin_temp_c = 22.0
	cabin_rh = 0.58
	cabin_co2_ppm = 1000.0
	canopy_airflow_m_s = 0.35
	var cur_sol := get_current_sol()
	var cur_date := format_short_date()
	var cur_clk := format_clock()

	# -------------------------------------------------------------------------
	# Station 1: NFT Lifecycle + Autoclave (2-Tier NFT, NO 4-head doser!)
	# -------------------------------------------------------------------------
	var p_life := _extract_station_pose(station_positions, "lifecycle_rack", Vector3(-6.0, 0.0, -3.5), 0.0)
	var lifecycle_rack_id := add_rack("rack_2tier", p_life["pos"], p_life["yaw"])
	var lifecycle_res_id := add_reservoir("sump_30l", lifecycle_rack_id, Vector3.ZERO, 0.0)
	fill_reservoir_utility(lifecycle_res_id, 28.0)
	set_pump_on(lifecycle_res_id, true)
	dose_reservoir_from_jug(lifecycle_res_id, "part_a", 280.0, false, false)
	reservoirs[lifecycle_res_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(lifecycle_res_id, "part_b", 280.0, false, false)
	reservoirs[lifecycle_res_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(lifecycle_res_id, 5.90)
	var life_t0_chs := add_tier_channels(lifecycle_rack_id, 0, lifecycle_res_id)
	var life_t1_chs := add_tier_channels(lifecycle_rack_id, 1, lifecycle_res_id)
	add_light(lifecycle_rack_id, 0, 220.0, 2)
	add_light(lifecycle_rack_id, 1, 220.0, 2)

	# Tier 0: 7 Day-3 seedlings + 7 Day-14 mid-rosettes side-by-side
	var idx_t0 := 0
	for cid in life_t0_chs:
		var ch: Dictionary = channels[cid]
		ch["root_wetness"] = 1.0
		ch["flow_lpm"] = 0.60
		for si in range(int(ch["site_count"])):
			var pid := seed_site(cid, si, "lettuce", 1)
			if idx_t0 < 7:
				_configure_seeded_plant(pid, 0.00018, 72.0, "germinating", "lettuce")
			else:
				_configure_seeded_plant(pid, 0.00145, 336.0, "rosette", "lettuce")
			idx_t0 += 1

	# Tier 1: 14 plump Day-28 mature butterhead lettuce heads ready for 1-click Harvest All Mature
	for cid in life_t1_chs:
		var ch: Dictionary = channels[cid]
		ch["root_wetness"] = 1.0
		ch["flow_lpm"] = 0.60
		for si in range(int(ch["site_count"])):
			var pid := seed_site(cid, si, "lettuce", 1)
			_configure_seeded_plant(pid, 0.0082, 672.0, "harvestable", "lettuce")
	racks[lifecycle_rack_id]["tier_notes"] = {
		0: {"started_sol": cur_sol, "started_date": cur_date, "crop_key": "lettuce", "side": 1},
		1: {"started_sol": cur_sol, "started_date": cur_date, "crop_key": "lettuce", "side": 1},
	}

	# -------------------------------------------------------------------------
	# Station 2: Mixing Chemistry, Gypsum Precipitation & Countdown
	# -------------------------------------------------------------------------
	var p_mix := _extract_station_pose(station_positions, "mix_rack", Vector3(-2.5, 0.0, -3.5), 0.0)
	var mix_rack_id := add_rack("rack_1tier", p_mix["pos"], p_mix["yaw"])
	var mix_res_id := add_reservoir("sump_20l", mix_rack_id, Vector3.ZERO, 0.0)
	add_tier_channels(mix_rack_id, 0, mix_res_id)
	add_light(mix_rack_id, 0, 220.0, 2)

	var p_tray := _extract_station_pose(station_positions, "starter_tray", Vector3(-1.3, 0.0, -3.2), 0.0)
	var starter_tray_id := add_germination_bath(p_tray["pos"], p_tray["yaw"], "floor", "", -1, 2.6)
	set_bath_aerator(true, starter_tray_id)
	set_bath_light(true, starter_tray_id)
	var tray_slots: Array = germination_baths[starter_tray_id]["slots"]
	for i in range(14):
		var sl: Dictionary = tray_slots[i]
		sl["state"] = "rooted"
		sl["crop_key"] = "lettuce"
		sl["cultivar"] = String(CROP_SPECS["lettuce"]["cultivar"])
		sl["age_h"] = 96.0
		sl["progress_h"] = 96.0
		_apply_slot_bio_variance(sl, "earth_starter_tray", i, lerpf(-8.0, 12.0, float(i) / 14.0))
		sl["germ_progress"] = 1.0
		sl["sown_sol"] = cur_sol
		sl["sown_clock"] = cur_clk
		sl["sown_date"] = cur_date
		sl["sown_sim_h"] = 0.0
	germination_baths[starter_tray_id]["started_sol"] = cur_sol
	germination_baths[starter_tray_id]["started_date"] = cur_date

	# -------------------------------------------------------------------------
	# Station 3: Calibration & Plant Diagnostics (Sick Lettuce Rack, pH ~7.25, drift -0.85)
	# -------------------------------------------------------------------------
	var p_diag := _extract_station_pose(station_positions, "diag_rack", Vector3(1.5, 0.0, -3.5), 0.0)
	var diag_rack_id := add_rack("rack_1tier", p_diag["pos"], p_diag["yaw"])
	var diag_res_id := add_reservoir("sump_20l", diag_rack_id, Vector3.ZERO, 0.0)
	fill_reservoir_utility(diag_res_id, 18.0)
	set_pump_on(diag_res_id, true)
	dose_reservoir_from_jug(diag_res_id, "part_a", 180.0, false, false)
	reservoirs[diag_res_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(diag_res_id, "part_b", 180.0, false, false)
	reservoirs[diag_res_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(diag_res_id, 7.25)
	reservoirs[diag_res_id]["inline_ph_drift"] = -0.85
	reservoirs[diag_res_id]["inline_ec_drift_factor"] = 1.0
	handheld_probe["ph_drift"] = -0.85
	handheld_probe["ec_drift_factor"] = 1.0
	handheld_probe["last_calibrated_clock"] = "Overdue Cal"
	var diag_chs := add_tier_channels(diag_rack_id, 0, diag_res_id)
	add_light(diag_rack_id, 0, 220.0, 2)
	for cid in diag_chs:
		var ch: Dictionary = channels[cid]
		ch["root_wetness"] = 1.0
		ch["flow_lpm"] = 0.60
		for si in range(int(ch["site_count"])):
			var pid := seed_site(cid, si, "lettuce", 1)
			_configure_seeded_plant(pid, 0.0024, 432.0, "heading", "lettuce", 0.20)
			plants[pid]["new_leaf_chlorosis"] = 0.72
			plants[pid]["chlorosis"] = 0.72

	# -------------------------------------------------------------------------
	# Station 4: Controlled Science-Fair Experiment (Control 12L vs Test 17.8L) + Unarmed 4-Head Doser
	# -------------------------------------------------------------------------
	var p_ctrl := _extract_station_pose(station_positions, "sci_control_dwc", Vector3(4.8, 0.0, -3.4), 0.0)
	var sci_ctrl := _seed_earth_potato_dwc(p_ctrl["pos"], p_ctrl["yaw"], 12.0, 0.0, 0.0)
	var sci_control_dwc_id := String(sci_ctrl["dwc_id"])
	var sci_control_res_id := String(sci_ctrl["res_id"])

	var p_test := _extract_station_pose_multi(station_positions, ["sci_test_dwc", "diag_potato_dwc"], Vector3(5.8, 0.0, -3.4), 0.0)
	var sci_test := _seed_earth_potato_dwc(p_test["pos"], p_test["yaw"], 17.8, 0.80, 0.24)
	var sci_test_dwc_id := String(sci_test["dwc_id"])
	var sci_test_res_id := String(sci_test["res_id"])

	var p_doser := _extract_station_pose(station_positions, "sci_doser_rack", Vector3(5.3, 0.0, -1.2), 0.0)
	var sci_doser_rack_id := add_rack("rack_1tier", p_doser["pos"], p_doser["yaw"])
	var sci_doser_res_id := add_reservoir("sump_20l", sci_doser_rack_id, Vector3.ZERO, 0.0)
	fill_reservoir_utility(sci_doser_res_id, 18.0)
	set_pump_on(sci_doser_res_id, true)
	dose_reservoir_from_jug(sci_doser_res_id, "part_a", 180.0, false, false)
	reservoirs[sci_doser_res_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(sci_doser_res_id, "part_b", 180.0, false, false)
	reservoirs[sci_doser_res_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(sci_doser_res_id, 5.90)
	install_peristaltic(sci_doser_res_id, true)
	set_peristaltic_enabled(sci_doser_res_id, false) # Starts UNARMED so player opens, inspects & arms it!
	var doser_chs := add_tier_channels(sci_doser_rack_id, 0, sci_doser_res_id)
	add_light(sci_doser_rack_id, 0, 220.0, 2)
	for cid in doser_chs:
		var ch: Dictionary = channels[cid]
		ch["root_wetness"] = 1.0
		ch["flow_lpm"] = 0.60
		for si in range(int(ch["site_count"])):
			var pid := seed_site(cid, si, "lettuce", 1)
			_configure_seeded_plant(pid, 0.0022, 360.0, "rosette", "lettuce")

	# -------------------------------------------------------------------------
	# Station 5: Live Mars Operating Cost Demo Bay (2 NFT Racks + 2 Tomatoes + 2 Potatoes)
	# -------------------------------------------------------------------------
	var econ_rack_ids: Array[String] = []
	var econ_dwc_ids: Array[String] = []
	var econ_res_ids: Array[String] = []
	var econ_light_ids: Array[String] = []

	# 5A. econ_rack_1: 2-Tier NFT Rack with armed 4-Head Peristaltic Doser + lush lettuce
	var p_er1 := _extract_station_pose(station_positions, "econ_rack_1", Vector3(-5.0, 0.0, 2.2), PI)
	var econ_rack_1_id := add_rack("rack_2tier", p_er1["pos"], p_er1["yaw"])
	var econ_res_1_id := add_reservoir("sump_30l", econ_rack_1_id, Vector3.ZERO, 0.0)
	fill_reservoir_utility(econ_res_1_id, 28.0)
	set_pump_on(econ_res_1_id, true)
	dose_reservoir_from_jug(econ_res_1_id, "part_a", 280.0, false, false)
	reservoirs[econ_res_1_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(econ_res_1_id, "part_b", 280.0, false, false)
	reservoirs[econ_res_1_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(econ_res_1_id, 5.90)
	install_peristaltic(econ_res_1_id, true)
	set_peristaltic_enabled(econ_res_1_id, true)
	var er1_t0 := add_tier_channels(econ_rack_1_id, 0, econ_res_1_id)
	var er1_t1 := add_tier_channels(econ_rack_1_id, 1, econ_res_1_id)
	var er1_l0 := add_light(econ_rack_1_id, 0, 220.0, 2)
	var er1_l1 := add_light(econ_rack_1_id, 1, 220.0, 2)
	for cid in er1_t0 + er1_t1:
		var ch: Dictionary = channels[cid]
		ch["root_wetness"] = 1.0
		ch["flow_lpm"] = 0.60
		for si in range(int(ch["site_count"])):
			var pid := seed_site(cid, si, "lettuce", 1)
			_configure_seeded_plant(pid, 0.0045, 480.0, "heading", "lettuce")
	econ_rack_ids.append(econ_rack_1_id)
	econ_res_ids.append(econ_res_1_id)
	econ_light_ids.append(er1_l0)
	econ_light_ids.append(er1_l1)

	# 5B. econ_rack_2: 1-Tier Trial Bench + lush lettuce
	var p_er2 := _extract_station_pose(station_positions, "econ_rack_2", Vector3(-2.6, 0.0, 2.2), PI)
	var econ_rack_2_id := add_rack("rack_1tier", p_er2["pos"], p_er2["yaw"])
	var econ_res_2_id := add_reservoir("sump_20l", econ_rack_2_id, Vector3.ZERO, 0.0)
	fill_reservoir_utility(econ_res_2_id, 18.0)
	set_pump_on(econ_res_2_id, true)
	dose_reservoir_from_jug(econ_res_2_id, "part_a", 180.0, false, false)
	reservoirs[econ_res_2_id]["unmixed_a_ml"] = 0.0
	dose_reservoir_from_jug(econ_res_2_id, "part_b", 180.0, false, false)
	reservoirs[econ_res_2_id]["unmixed_b_ml"] = 0.0
	_titrate_to_target_ph(econ_res_2_id, 5.90)
	var er2_t0 := add_tier_channels(econ_rack_2_id, 0, econ_res_2_id)
	var er2_l0 := add_light(econ_rack_2_id, 0, 220.0, 2)
	for cid in er2_t0:
		var ch: Dictionary = channels[cid]
		ch["root_wetness"] = 1.0
		ch["flow_lpm"] = 0.60
		for si in range(int(ch["site_count"])):
			var pid := seed_site(cid, si, "lettuce", 1)
			_configure_seeded_plant(pid, 0.0038, 432.0, "heading", "lettuce")
	econ_rack_ids.append(econ_rack_2_id)
	econ_res_ids.append(econ_res_2_id)
	econ_light_ids.append(er2_l0)

	# 5C. 2 Red Robin Dwarf Tomatoes (ripe Flush 1/4 cherry tomatoes!) + 2 Air-Gap Norland Potatoes (12 L!)
	var p_et1 := _extract_station_pose_multi(station_positions, ["econ_tomato_1", "tomato_dwc"], Vector3(-0.6, 0.0, 2.2), PI)
	var et1 := _seed_earth_tomato_dwc(p_et1["pos"], p_et1["yaw"])
	var p_et2 := _extract_station_pose(station_positions, "econ_tomato_2", Vector3(0.4, 0.0, 2.2), PI)
	var et2 := _seed_earth_tomato_dwc(p_et2["pos"], p_et2["yaw"])
	var p_ep1 := _extract_station_pose(station_positions, "econ_potato_1", Vector3(1.5, 0.0, 2.2), PI)
	var ep1 := _seed_earth_potato_dwc(p_ep1["pos"], p_ep1["yaw"], 12.0, 0.0, 0.0)
	var p_ep2 := _extract_station_pose(station_positions, "econ_potato_2", Vector3(2.5, 0.0, 2.2), PI)
	var ep2 := _seed_earth_potato_dwc(p_ep2["pos"], p_ep2["yaw"], 12.0, 0.0, 0.0)

	for d_info: Dictionary in [et1, et2, ep1, ep2]:
		econ_dwc_ids.append(String(d_info["dwc_id"]))
		econ_res_ids.append(String(d_info["res_id"]))
		econ_light_ids.append(String(d_info["led_id"]))

	# Clean starting ledgers & Earth training consumables (90 sterile, 0 used so harvesting Station 1 produces exact 14 for Autoclave!)
	for jk in jugs:
		jugs[jk]["remaining_ml"] = float(jugs[jk]["capacity_ml"])
		jugs[jk]["dosed_ml"] = 0.0
	sterile_rockwool_plugs = 90
	used_rockwool_plugs = 0
	rockwool_reserve_packs = INITIAL_RESERVE_PACKS
	total_water_drawn_l = 0.0
	total_water_dumped_l = 0.0
	total_transpired_l = 0.0
	total_energy_kwh = 0.0
	_utility_history.clear()
	sample_log.clear()
	alerts.clear()
	active_alert = {}

	invalidate_ppfd_cache()
	_ensure_ppfd_cache()
	_recompute_instant_power()
	_evaluate_protocols()
	state_changed.emit()

	return {
		"lifecycle_rack_id": lifecycle_rack_id,
		"lifecycle_res_id": lifecycle_res_id,
		"mix_rack_id": mix_rack_id,
		"mix_res_id": mix_res_id,
		"starter_tray_id": starter_tray_id,
		"diag_rack_id": diag_rack_id,
		"diag_res_id": diag_res_id,
		"sci_control_dwc_id": sci_control_dwc_id,
		"sci_control_res_id": sci_control_res_id,
		"sci_test_dwc_id": sci_test_dwc_id,
		"sci_test_res_id": sci_test_res_id,
		"sci_doser_rack_id": sci_doser_rack_id,
		"sci_doser_res_id": sci_doser_res_id,
		"econ_rack_1_id": econ_rack_1_id,
		"econ_rack_2_id": econ_rack_2_id,
		"econ_tomato_1_id": String(et1["dwc_id"]),
		"econ_tomato_2_id": String(et2["dwc_id"]),
		"econ_potato_1_id": String(ep1["dwc_id"]),
		"econ_potato_2_id": String(ep2["dwc_id"]),
		"econ_res_ids": econ_res_ids,
		"econ_light_ids": econ_light_ids,
		"econ_rack_ids": econ_rack_ids,
		"econ_dwc_ids": econ_dwc_ids,
		# Backward-compatible aliases for legacy callers
		"diag_potato_dwc_id": sci_test_dwc_id,
		"diag_potato_res_id": sci_test_res_id,
		"tomato_dwc_id": String(et1["dwc_id"]),
		"tomato_res_id": String(et1["res_id"]),
	}
