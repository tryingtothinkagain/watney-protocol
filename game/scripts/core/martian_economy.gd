class_name MartianEconomy
extends RefCounted
## Authoritative Martian Outpost Economy, Utility Metering, Produce Grading,
## Player-Set Galley Pricing, Lab PC Inbox, 11-Crew Goodwill/Favors & Ship-6 Manifest Engine.
## Grounded 100% in docs/science/MARS_OUTPOST_COST_ACCOUNTING.md & EARLY_GAME_HOOKS_DESIGN.md.

signal economy_changed
signal inbox_message_received(msg: Dictionary)
signal crew_goodwill_changed(npc_id: String, new_goodwill: int)
signal milestone_triggered(code: String, payload: Dictionary)
signal weather_changed(state: Dictionary)
signal first_sprout_on_mars_achieved(info: Dictionary)
signal crew_produce_request_fulfilled(req_id: String, payload: Dictionary)
signal ship06_manifest_changed(summary: Dictionary)

# ==============================================================================
# MERIDIAN SITE SERVICES CANONICAL TARIFFS (Ax = b Baseline Solved Rates)
# ==============================================================================
const POWER_FISSION_RATE: float = 146.04        # $/kWh nuclear/night FSP baseload
const POWER_BLENDED_RATE: float = 145.46        # $/kWh outpost blended reference
const POWER_ROSA_TOU_RATE: float = 106.63       # $/kWh clear-sky Daytime ROSA surplus (08:00-17:00 LMST)
const ROSA_TOU_START_H: float = 8.0
const ROSA_TOU_END_H: float = 17.0

const WATER_DI_RATE: float = 212.11             # $/L fresh DI utility water makeup
const WATER_CHX_RECOVERY_FRAC: float = 0.95     # 95% transpired water reclaimed via H2 CHX condensate loop
const DUMP_NUTRIENT_COST_PER_L: float = 116.67  # ~$3,500 Hoagland A/B concentrate replacement per 30 L dump

const LEASE_RATE_PER_SOL: float = 11161.0       # $/sol H2 Agronomy Suite pressurized lease
const SUBSIDY_CUTOFF_SOL: int = 60              # TIST Commissioning Grant covers Sols 1..60 utilities & lease

const PLUG_COST_EARTH: float = 227.70           # $/plug volumetric Earth freight (70 kg/m3)
const PLUG_COST_AUTOCLAVED: float = 36.66       # $/plug steam-autoclaved reuse (87% yield)
const PLUG_COST_BASALT: float = 6.46            # $/plug in-situ Martian Basalt Wool (Kwame + Mei + Tessa)

const EARTH_IMPORT_DRY_COST: float = 7027.0     # $/kg Meridian commissary shelf-stable ration
const MERIDIAN_SHADOW_BENCHMARK: float = 9583.0 # $/kg true planet-level Earth shadow cost
const SHIP6_REBATE_PER_KG: float = 2676.0       # $/kg dry-equivalent Ship-6 manifest displacement rebate
const GRADE_C_COMPOST_CREDIT_PER_KG: float = 850.0 # $/kg Keiko mineral-tea salt recovery credit

const INITIAL_CASH_BALANCE: float = 45000.0     # Sol 1 TIST Discretionary Operating Balance
const INSOLVENCY_WARN_BALANCE: float = -100000.0 # Pad 1 SHIP-04 recall warning floor
const FIRST_SPROUT_GRANT_USD: float = 25000.0   # Formal TIST First-Sprout Publicity & Press Grant
const FIRST_SPROUT_BONUS_MASS_KG: float = 25.0  # Bonus SHIP-06 cargo mass allowance for First Sprout on Mars
const SHIP06_BASE_MASS_KG: float = 120.0        # Base player cargo mass allocation on Wave 2 SHIP-06
const SHIP6_FREEZE_SOL: int = 480               # Sol 480 SHIP-06 Manifest Freeze audit
const SHIP06_LOCK_SOL: int = 480                # Hard manifest order lock at Sol 480
const WAVE2_ARRIVAL_SOL: int = 668              # 26-month synodic Wave 2 / SHIP-06 touchdown
const SHIP6_LAUNCH_SOL: int = 864               # Wave 3 Starship arrival/manifest target

const SHIP06_CATALOG: Array[Dictionary] = [
	{
		"id": "seed_lettuce_case",
		"category": "seeds",
		"name": "Waldmann's Green Lettuce Seed Case",
		"mass_kg": 0.4,
		"price_usd": 4200.0,
		"qty_desc": "120 dry seeds",
		"desc": "Vacuum-sealed TIST seed case holding 120 certified dry butterhead lettuce seeds.",
	},
	{
		"id": "seed_tomato_case",
		"category": "seeds",
		"name": "Red Robin Dwarf Tomato Seed Case",
		"mass_kg": 0.5,
		"price_usd": 5800.0,
		"qty_desc": "90 dry seeds",
		"desc": "90 certified dry multi-flush dwarf cherry tomato seeds for DWC fruiting runs.",
	},
	{
		"id": "seed_potato_case",
		"category": "seeds",
		"name": "Norland Potato Mini-Tuber Case",
		"mass_kg": 1.2,
		"price_usd": 7400.0,
		"qty_desc": "60 dry mini-tuber seed units",
		"desc": "60 certified pathogen-free Norland mini-tuber seed units for Air-Gap DWC.",
	},
	{
		"id": "rockwool_case_60",
		"category": "substrates",
		"name": "Grodan Rockwool Case (60 Plugs)",
		"mass_kg": 2.4,
		"price_usd": 9600.0,
		"qty_desc": "60 intact Grodan plugs",
		"desc": "Reinforced shock-foam shipping case delivering 60 sterile Earth rockwool plugs.",
	},
	{
		"id": "nutrient_ab_drum",
		"category": "chemistry",
		"name": "Hoagland A+B Concentrate Drum (10 L)",
		"mass_kg": 12.0,
		"price_usd": 14500.0,
		"qty_desc": "10 L concentrated Hoagland A+B",
		"desc": "Twin 5 L high-purity 100× Hoagland Part A and Part B drums (10 L total).",
	},
	{
		"id": "ph_down_carboy",
		"category": "chemistry",
		"name": "Phosphoric pH-Down Carboy (5 L)",
		"mass_kg": 6.0,
		"price_usd": 6800.0,
		"qty_desc": "5 L phosphoric pH-Down",
		"desc": "5 L lab-grade pH-Down buffer carboy to arrest nitrate alkalinization.",
	},
	{
		"id": "spare_dc_pumps_2x",
		"category": "hardware",
		"name": "Spare Brushless DC Sump Pumps (2×)",
		"mass_kg": 3.5,
		"price_usd": 11200.0,
		"qty_desc": "2× brushless DC sump pumps",
		"desc": "Pair of magnetically coupled brushless DC NFT circulation pumps.",
	},
	{
		"id": "probe_cartridge_kit",
		"category": "sensors",
		"name": "EC/pH Reference Electrode Kit (4×)",
		"mass_kg": 1.8,
		"price_usd": 8400.0,
		"qty_desc": "4× replacement EC/pH reference electrodes",
		"desc": "Four double-junction laboratory EC/pH replacement sensor cartridges.",
	},
	{
		"id": "led_bar_upgrade_kit",
		"category": "hardware",
		"name": "Samsung LM301H High-PPFD LED Bar Kit",
		"mass_kg": 8.5,
		"price_usd": 19500.0,
		"qty_desc": "high-PPFD Samsung LM301H bar set",
		"desc": "High-efficacy linear horticultural LED bar upgrade kit.",
	},
	{
		"id": "dwc_aerator_pack",
		"category": "hardware",
		"name": "Silent Ceramic Air-Stone Manifold Pack (4×)",
		"mass_kg": 4.2,
		"price_usd": 10500.0,
		"qty_desc": "4× silent ceramic air-stone manifolds",
		"desc": "Four micro-pore sintered ceramic DWC oxygenation manifolds.",
	},
]

const CREW_PRODUCE_REQUEST_DEFS: Array[Dictionary] = [
	{
		"id": "req_mateo_dinner",
		"npc_id": "mateo",
		"npc_name": "Mateo Delgado",
		"hab": "H1",
		"title": "H1 Communal Pioneer Dinner",
		"description": "Mateo is organizing a fresh-food Friday dinner for Hab 1's four veterans — crisp lettuce and roasted Norland potatoes.",
		"required_kg": {"lettuce": 0.60, "potato": 0.80},
		"reward_usd": 12000.0,
		"reward_mass_kg": 10.0,
		"goodwill_targets": ["mateo", "nadya", "cal", "samira"],
		"goodwill_delta": 12,
		"morale_note": "Hab 1's communal dinner broke 689 sols of pouch food — H1 pioneer morale surged!",
		"whiteboard_note": "",
	},
	{
		"id": "req_tessa_sourdough",
		"npc_id": "tessa",
		"npc_name": "Dr. Tessa Lindholm",
		"hab": "H2",
		"title": "H2 Sourdough & Vine Tomatoes",
		"description": "Tessa brought a freeze-dried sourdough starter from Uppsala and wants ripe Red Robin tomatoes and butterhead greens for the H2 science wing.",
		"required_kg": {"tomato": 0.75, "lettuce": 0.40},
		"reward_usd": 15000.0,
		"reward_mass_kg": 12.0,
		"goodwill_targets": ["tessa", "keiko", "kwame"],
		"goodwill_delta": 12,
		"morale_note": "Tessa's sourdough bruschetta lit up Hab 2 and updated the live H2 Whiteboard!",
		"whiteboard_note": "H2 LAB NOTE (Tessa): Sourdough + fresh Red Robin tomatoes were unreal — zero perchlorate, peak lycopene!",
	},
	{
		"id": "req_samira_vitamins",
		"npc_id": "samira",
		"npc_name": "Dr. Samira Al-Mansoor",
		"hab": "H1",
		"title": "Flight Surgeon Crew Nutrition Quota",
		"description": "Dr. Al-Mansoor needs a balanced three-crop micronutrient delivery across all three habs to clear her quarterly clinical audit.",
		"required_kg": {"lettuce": 0.80, "tomato": 0.80, "potato": 1.00},
		"reward_usd": 18000.0,
		"reward_mass_kg": 15.0,
		"goodwill_targets": ["samira", "nadya", "cal", "mateo", "keiko", "tessa", "kwame", "elena", "lukas", "mei", "ollie"],
		"goodwill_delta": 8,
		"morale_note": "Outpost clinical nutrition quota passed with flying colors across H1, H2, and H3!",
		"whiteboard_note": "",
	},
	{
		"id": "req_elena_biophilia",
		"npc_id": "elena",
		"npc_name": "Dr. Elena Reyes",
		"hab": "H3",
		"title": "H3 Biophilia & Morale Study",
		"description": "Dr. Reyes needs fresh Martian butterhead greens for Aegis Space Risk's controlled human-factors salivary cortisol trial.",
		"required_kg": {"lettuce": 0.50},
		"reward_usd": 10000.0,
		"reward_mass_kg": 8.0,
		"goodwill_targets": ["elena", "lukas", "mei", "ollie"],
		"goodwill_delta": 12,
		"morale_note": "Aegis Space Risk recorded a measurable cortisol drop across Hab 3 — underwriting approved +8 kg SHIP-06 mass!",
		"whiteboard_note": "",
	},
]

# Airlock buffer-gas & Mars space-weather physics constants
const AIRLOCK_GAS_LOSS_PER_18M3_USD: float = 8583.70 # Mateo's exact 10% unrecovered N2/O2 loss per 18 m3 depressurization
const BASE_DUST_TAU: float = 0.35                    # Clear Arcadia Planitia baseline optical depth
const BASALT_BATCH1_KWH: float = 1500.0 / POWER_ROSA_TOU_RATE # ~14.07 kWh daytime kiln run @ $106.63/kWh = $1,500.00
const BASALT_BATCH2_KWH: float = 1200.0 / POWER_ROSA_TOU_RATE # ~11.25 kWh daytime kiln run @ $106.63/kWh = $1,200.00

const CROP_BENCHMARKS := {
	"lettuce": 9583.0,
	"tomato": 30000.0,
	"potato": 22000.0,
}

const CROP_DRY_EQUIV_FACTOR := {
	# Fresh-to-displaced-Earth-ration equivalent weight ratio (lettuce ~12% dry-equiv, tomato ~18%, potato ~28%)
	"lettuce": 0.14,
	"tomato": 0.18,
	"potato": 0.28,
}

const GRADE_PRICE_MULT := {
	"A": 1.00,
	"B": 0.70,
	"C": 0.00, # Unsellable as human food -> Keiko bio-recovery bin ($850/kg salt credit)
}

const REBATE_MILESTONE_TARGETS: Array[int] = [150, 500, 1200] # kg displaced -> $2,676/kg rebate tranches

const STORE_CATALOG: Array[Dictionary] = [
	{
		"id": "rockwool_pack_30",
		"category": "consumables",
		"name": "Sterile Rockwool Plugs (30-Pack)",
		"base_price": 6831.0, # 30 x $227.70 Earth freight; drops to $193.80 ($6.46/plug) when Basalt Wool unlocked!
		"qty": 30,
		"desc": "30 sterile growing plugs for Mini-DWC germination trays and NFT net cups.",
	},
	{
		"id": "jug_part_a",
		"category": "consumables",
		"name": "4 L Stock Jug · Hoagland Part A",
		"base_price": 1850.0,
		"qty": 4000,
		"desc": "Refills your 4 L 100× Part A concentrate jug (Ca(NO₃)₂ / NH₄ / Fe-EDTA).",
	},
	{
		"id": "jug_part_b",
		"category": "consumables",
		"name": "4 L Stock Jug · Hoagland Part B",
		"base_price": 1850.0,
		"qty": 4000,
		"desc": "Refills your 4 L 100× Part B concentrate jug (KH₂PO₄ / KNO₃ / MgSO₄ / Micros).",
	},
	{
		"id": "jug_ph_down",
		"category": "consumables",
		"name": "4 L Stock Jug · pH Down (0.4M HNO₃)",
		"base_price": 1420.0,
		"qty": 4000,
		"desc": "Refills your 4 L 0.4M nitric acid jug for countering nitrate alkalinization.",
	},
	{
		"id": "jug_ph_up",
		"category": "consumables",
		"name": "4 L Stock Jug · pH Up (0.4M KOH)",
		"base_price": 1420.0,
		"qty": 4000,
		"desc": "Refills your 4 L 0.4M potassium hydroxide jug for acid-cliff buffering recovery.",
	},
	{
		"id": "seed_pack_lettuce",
		"category": "seeds",
		"name": "TIST Seed Packet · Waldmann's Green Lettuce",
		"base_price": 420.0,
		"qty": 60,
		"desc": "60 certified dry butterhead lettuce seeds from TIST cold vault.",
	},
	{
		"id": "seed_pack_tomato",
		"category": "seeds",
		"name": "TIST Seed Packet · Red Robin Dwarf Tomato",
		"base_price": 680.0,
		"qty": 30,
		"desc": "30 certified compact dwarf cherry tomato seeds (4-flush multi-harvest cultivar).",
	},
	{
		"id": "seed_pack_potato",
		"category": "seeds",
		"name": "TIST Seed Pouch · Norland Micro-Tubers",
		"base_price": 950.0,
		"qty": 12,
		"desc": "12 certified disease-free Norland seed-potato propagules for Air-Gap DWC.",
	},
	{
		"id": "hw_rack_1tier",
		"category": "hardware",
		"name": "1-Tier NFT Bench + 20 L Eco Sump",
		"base_price": 8400.0,
		"qty": 1,
		"desc": "1.50×0.76 m 5-4-5 (14-site) bench with low-power 1.8 L/min (9 W) eco sump pump.",
	},
	{
		"id": "hw_rack_2tier",
		"category": "hardware",
		"name": "2-Tier NFT Rack + 30 L Bench Sump",
		"base_price": 14800.0,
		"qty": 1,
		"desc": "1.50×0.76 m vertical 2× 5-4-5 (28-site) rack with 3.6 L/min (18 W) sump pump.",
	},
	{
		"id": "hw_rack_3tier",
		"category": "hardware",
		"name": "3-Tier Fixed-LED Stacked NFT Rack (45-Site)",
		"base_price": 19500.0,
		"qty": 1,
		"requires_unlock": "nadya_3tier_unlocked",
		"desc": "Nadya's CNC 3×15 (45-site) fixed-height stacked rack on a 2-tier footprint (3× lower lease/kg).",
	},
	{
		"id": "hw_germ_tray",
		"category": "hardware",
		"name": "15-Cell Mini-DWC Germination Tray",
		"base_price": 2600.0,
		"qty": 1,
		"desc": "Aerated 15-cell propagation tray with 12 W LED bar and folding floor stand.",
	},
	{
		"id": "hw_dwc_20l",
		"category": "hardware",
		"name": "20 L Air-Gap DWC Bucket + Overhead LED",
		"base_price": 4900.0,
		"qty": 1,
		"desc": "Aerated 20 L DWC vessel with 14 L upper rim air-gap for tomatoes & Norland potatoes.",
	},
	{
		"id": "hw_peristaltic_doser",
		"category": "hardware",
		"name": "4-Head Peristaltic Auto-Dosing Controller",
		"base_price": 6200.0,
		"qty": 1,
		"desc": "Programmable Part A/B/pH-/pH+ rule controller with inline EC/pH probes.",
	},
]

const CREW_ROSTER_META := {
	"nadya": {"name": "Nadya Koroleva", "hab": "H1", "bay": "H1 B-03+B-04 Heavy Shop", "role": "Chief Mechanical & CNC Lead", "init_goodwill": 40},
	"cal": {"name": "Callum \"Cal\" MacLeod", "hab": "H1", "bay": "H1 B-01 Compact NOC", "role": "Power & Nuclear/ISRU Lead", "init_goodwill": 45},
	"mateo": {"name": "Mateo Delgado", "hab": "H1", "bay": "H1 B-02 ECLSS & Water Core", "role": "ECLSS & Water Loop Engineer", "init_goodwill": 48},
	"samira": {"name": "Dr. Samira Al-Mansoor", "hab": "H1", "bay": "H1 N-01 Trauma Medbay", "role": "Flight Surgeon & Crew Health", "init_goodwill": 54},
	"keiko": {"name": "Dr. Keiko Takahashi", "hab": "H2", "bay": "H2 B-01 SynBio & DMM Lab", "role": "Bioregenerative Ecology Lead", "init_goodwill": 56},
	"tessa": {"name": "Dr. Tessa Lindholm", "hab": "H2", "bay": "H2 B-02 Geochem Assay Lab", "role": "Analytical Geochemist", "init_goodwill": 54},
	"kwame": {"name": "Dr. Kwame Mensah", "hab": "H2", "bay": "H2 N-01 Petrology & Core Lab", "role": "Planetary Geologist", "init_goodwill": 52},
	"elena": {"name": "Dr. Elena Reyes", "hab": "H3", "bay": "H3 N-01 Human Factors Bay", "role": "Human Factors & Aegis Risk Lead", "init_goodwill": 50},
	"lukas": {"name": "Dr. Lukas Weber", "hab": "H3", "bay": "H3 B-01 Geophys & Weather Bay", "role": "Atmospheric & Space Weather Lead", "init_goodwill": 50},
	"mei": {"name": "Lin Mei-Hua (\"Mei\")", "hab": "H3", "bay": "H3 B-03+B-04 Kiln Hall", "role": "Basalt Ceramics & Kiln Engineer", "init_goodwill": 50},
	"ollie": {"name": "Owen \"Ollie\" Halvorsen", "hab": "H3", "bay": "H3 B-02 Suits & Controls", "role": "Embedded Firmware & Controls", "init_goodwill": 52},
}

# ==============================================================================
# LIVE STATE FIELDS (100% SERIALIZABLE)
# ==============================================================================
var enabled: bool = true # Automatically bypassed when HydroSim.earth_mode == true
var current_sol: int = 1
var last_processed_sol: int = 1
var _sol_hours_accum: float = 0.0

# Operating Account & Shadow-Billing Ledger
var cash_balance: float = INITIAL_CASH_BALANCE
var shadow_billed_total: float = 0.0
var period_power_cost: float = 0.0
var period_water_cost: float = 0.0
var period_lease_cost: float = 0.0
var period_consumables_cost: float = 0.0
var period_dumped_cost: float = 0.0
var period_revenue: float = 0.0
var lifetime_revenue: float = 0.0
var lifetime_expenses: float = 0.0
var insolvency_warning_active: bool = false

# Metered Physical Quantities
var power_kwh_fission: float = 0.0
var power_kwh_rosa: float = 0.0
var water_di_drawn_l: float = 0.0
var water_dumped_l: float = 0.0
var water_transpired_credited_l: float = 0.0
var dumps_count: int = 0

# Graded Produce Inventory (kg) & Pricing
var crop_prices: Dictionary = {
	"lettuce": 8500.0,
	"tomato": 18000.0,
	"potato": 11000.0,
}
var galley_pricing_unlocked: bool = false
var inventory: Dictionary = {}
var harvest_inventory_kg: Dictionary:
	get:
		return get_harvest_inventory_kg()
var total_harvested_kg: Dictionary = {}
var total_sold_kg: Dictionary = {}
var total_composted_kg: float = 0.0
var harvest_count_by_grade: Dictionary = {"A": 0, "B": 0, "C": 0}
var first_sale_sol: int = -1

# Rolling 60-sol harvest history for Ship-6 Manifest Displacement verification
var daily_harvest_history: Array[Dictionary] = []
var rebate_milestones_paid: Dictionary = {"150": false, "500": false, "1200": false}
var total_displaced_kg: float = 0.0
var total_rebates_paid: float = 0.0

# Purchased hardware locker stock & ledger entries
var purchased_hardware: Dictionary = {}
var ledger_entries: Array[Dictionary] = []

# R&D Unlocks, Contracts & Narrative Flags
var unlocks: Dictionary = {}
var crew_state: Dictionary = {}
var messages: Array[Dictionary] = []
var delivered_message_ids: Dictionary = {}
var _first_sow_seen: bool = false
var _first_sprout_seen: bool = false
var _last_elena_tranche_sol: int = 0
var _sim_ref: WeakRef = null

# Phase 2 Mars Environmental Pressure (Dust Opacity tau, 48-hr SPE Solar Storms & Airlock Billing)
var weather_seed: int = 20371217
var dust_tau: float = BASE_DUST_TAU
var storm_state: String = "CLEAR" # CLEAR | DUST_WATCH | DUST_STORM | SPE_WARNING | SPE_STORM
var spe_active: bool = false
var rosa_output_factor: float = 1.0 # [0.25..1.0] Beer-Lambert solar derate during dust storms
var storm_sols_remaining: int = 0
var next_dust_storm_sol: int = 42
var next_spe_storm_sol: int = 68
var airlock_cycles_billed: int = 0
var total_airlock_gas_cost: float = 0.0
var ship6_freeze_evaluated: bool = false
var ship6_freeze_result: Dictionary = {}

# M3 Alpha Progression: EDL Scarcity, Formal First Sprout, SHIP-06 Cart, Crew Requests & Arrival Flags
var edl_crumbled_plugs_lost: int = 45
var edl_transit_notice_acknowledged: bool = false
var first_sprout_recorded: bool = false
var first_sprout_sol: float = 0.0
var first_sprout_crop: String = ""
var first_sprout_container: String = ""
var tist_media_dispatches: Array[Dictionary] = []
var ship06_bonus_mass_kg: float = 0.0
var ship06_orders: Dictionary = {} # item_id -> qty: int
var ship06_committed_usd: float = 0.0
var crew_produce_requests: Dictionary = {} # req_id -> {fulfilled: bool, fulfilled_sol: int}
var h2_whiteboard_note: String = ""
var arrival_shuttle_completed: bool = false
var arrival_orientation_completed: bool = false


func _init(sim_owner: Object = null) -> void:
	if sim_owner != null:
		_sim_ref = weakref(sim_owner)
	reset_state()


func bind_sim(sim_owner: Object) -> void:
	_sim_ref = weakref(sim_owner) if sim_owner != null else null


func _get_sim() -> Object:
	if _sim_ref == null:
		return null
	return _sim_ref.get_ref()


func reset_state() -> void:
	enabled = true
	current_sol = 1
	last_processed_sol = 1
	_sol_hours_accum = 0.0

	cash_balance = INITIAL_CASH_BALANCE
	shadow_billed_total = 0.0
	period_power_cost = 0.0
	period_water_cost = 0.0
	period_lease_cost = 0.0
	period_consumables_cost = 0.0
	period_dumped_cost = 0.0
	period_revenue = 0.0
	lifetime_revenue = 0.0
	lifetime_expenses = 0.0
	insolvency_warning_active = false

	power_kwh_fission = 0.0
	power_kwh_rosa = 0.0
	water_di_drawn_l = 0.0
	water_dumped_l = 0.0
	water_transpired_credited_l = 0.0
	dumps_count = 0

	crop_prices = {
		"lettuce": 8500.0,
		"tomato": 18000.0,
		"potato": 11000.0,
	}
	galley_pricing_unlocked = false
	inventory = {
		"lettuce": {"A": 0.0, "B": 0.0, "C": 0.0},
		"tomato": {"A": 0.0, "B": 0.0, "C": 0.0},
		"potato": {"A": 0.0, "B": 0.0, "C": 0.0},
	}
	total_harvested_kg = {"lettuce": 0.0, "tomato": 0.0, "potato": 0.0}
	total_sold_kg = {"lettuce": 0.0, "tomato": 0.0, "potato": 0.0}
	total_composted_kg = 0.0
	harvest_count_by_grade = {"A": 0, "B": 0, "C": 0}
	first_sale_sol = -1

	daily_harvest_history.clear()
	rebate_milestones_paid = {"150": false, "500": false, "1200": false}
	total_displaced_kg = 0.0
	total_rebates_paid = 0.0

	purchased_hardware.clear()
	ledger_entries.clear()

	unlocks = {
		"rosa_tou_sheet": false,
		"cal_tou_unlocked": false,
		"probe_cable_fixed": false,
		"doser_v2_firmware": false,
		"ollie_doser_v2_unlocked": false,
		"free_baseline_assay_used": false,
		"perchlorate_clearance_signed": false,
		"basalt_sourcing_started": false,
		"kwame_outcrop_sampled": false,
		"basalt_batch1_funded": false,
		"mei_kiln_funded": false,
		"basalt_batch1_assayed": false,
		"basalt_wool_unlocked": false,
		"tessa_leachate_certified": false,
		"transit_bracket_repaired": false,
		"vertical_brackets_unlocked": false,
		"nadya_3tier_unlocked": false,
		"samira_wellness_order": false,
		"elena_cortisol_grant": false,
		"mateo_taco_tomatoes": false,
		"lukas_potato_reserve": false,
		"keiko_compost_credit": false,
		"keiko_compost_unlocked": false,
		"who_eats_first_choice": "",
	}

	weather_seed = 20371217
	dust_tau = BASE_DUST_TAU
	storm_state = "CLEAR"
	spe_active = false
	rosa_output_factor = 1.0
	storm_sols_remaining = 0
	next_dust_storm_sol = 42
	next_spe_storm_sol = 68
	airlock_cycles_billed = 0
	total_airlock_gas_cost = 0.0
	ship6_freeze_evaluated = false
	ship6_freeze_result = {}

	edl_crumbled_plugs_lost = 45
	edl_transit_notice_acknowledged = false
	first_sprout_recorded = false
	first_sprout_sol = 0.0
	first_sprout_crop = ""
	first_sprout_container = ""
	tist_media_dispatches.clear()
	ship06_bonus_mass_kg = 0.0
	ship06_orders.clear()
	ship06_committed_usd = 0.0
	crew_produce_requests.clear()
	for rdef: Dictionary in CREW_PRODUCE_REQUEST_DEFS:
		crew_produce_requests[String(rdef["id"])] = {"fulfilled": false, "fulfilled_sol": 0}
	h2_whiteboard_note = ""
	arrival_shuttle_completed = false
	arrival_orientation_completed = false

	crew_state.clear()
	for cid: String in CREW_ROSTER_META:
		var meta: Dictionary = CREW_ROSTER_META[cid]
		crew_state[cid] = {
			"id": cid,
			"name": String(meta["name"]),
			"hab": String(meta["hab"]),
			"bay": String(meta["bay"]),
			"role": String(meta["role"]),
			"goodwill": int(meta["init_goodwill"]),
			"met": false,
			"favors_completed": [],
		}

	messages.clear()
	delivered_message_ids.clear()
	_first_sow_seen = false
	_first_sprout_seen = false
	_last_elena_tranche_sol = 0

	# Deliver Sol 1 opening inbox dispatches immediately on Mars start
	_check_scheduled_inbox_messages(1)


# ==============================================================================
# UTILITY METERING, SUBSIDY & SOL ROLLOVER
# ==============================================================================

func is_subsidy_active(sol_num: int = -1) -> bool:
	var s := current_sol if sol_num < 0 else sol_num
	return s <= SUBSIDY_CUTOFF_SOL


func is_rosa_tou_hour(lmst_hour: float) -> bool:
	var h := fposmod(lmst_hour, 24.616667)
	return h >= ROSA_TOU_START_H and h < ROSA_TOU_END_H


func _sync_unlock_aliases() -> void:
	## Keep Phase 1 and canonical Phase 2 unlock keys strictly synchronized.
	var pairs := [
		["rosa_tou_sheet", "cal_tou_unlocked"],
		["vertical_brackets_unlocked", "nadya_3tier_unlocked"],
		["doser_v2_firmware", "ollie_doser_v2_unlocked"],
		["basalt_sourcing_started", "kwame_outcrop_sampled"],
		["basalt_batch1_funded", "mei_kiln_funded"],
		["basalt_wool_unlocked", "tessa_leachate_certified"],
		["keiko_compost_credit", "keiko_compost_unlocked"],
	]
	for pair in pairs:
		var a := String(pair[0])
		var b := String(pair[1])
		var active := bool(unlocks.get(a, false)) or bool(unlocks.get(b, false))
		unlocks[a] = active
		unlocks[b] = active


func is_unlock_active(key: String) -> bool:
	_sync_unlock_aliases()
	return bool(unlocks.get(key, false))


func set_unlock(key: String, val: Variant) -> void:
	unlocks[key] = val
	_sync_unlock_aliases()


func get_effective_rosa_rate() -> float:
	## During clear Arcadia skies (rosa_output_factor = 1.0), daytime ROSA bills at $106.63/kWh.
	## During high-tau Dust Storms, solar output derates toward 0.25 and fission baseload fills the gap.
	return lerpf(POWER_FISSION_RATE, POWER_ROSA_TOU_RATE, clampf(rosa_output_factor, 0.25, 1.0))


func get_active_power_rate(lmst_hour: float) -> float:
	return get_effective_rosa_rate() if is_rosa_tou_hour(lmst_hour) else POWER_FISSION_RATE


func get_active_plug_unit_cost(sim_override: Object = null) -> float:
	if is_unlock_active("tessa_leachate_certified"):
		return PLUG_COST_BASALT
	var sim := sim_override if sim_override != null else _get_sim()
	if sim != null:
		var autoclaved := int(sim.get("total_plugs_autoclaved")) if "total_plugs_autoclaved" in sim else 0
		if autoclaved > 0:
			return PLUG_COST_AUTOCLAVED
	return PLUG_COST_EARTH


func get_active_lease_per_sol() -> float:
	var mult := 0.65 if is_unlock_active("nadya_3tier_unlocked") else 1.0
	return LEASE_RATE_PER_SOL * mult


func _record_ledger(kind: String, amount: float, is_shadow: bool, label: String) -> void:
	var sim := _get_sim()
	var clk := "Sol %d" % current_sol
	if sim != null and sim.has_method("format_clock"):
		clk = String(sim.call("format_clock"))
	ledger_entries.append({
		"sol": current_sol,
		"clock": clk,
		"kind": kind,
		"amount": amount,
		"shadow": is_shadow,
		"label": label,
	})
	if ledger_entries.size() > 200:
		ledger_entries = ledger_entries.slice(ledger_entries.size() - 200)


func _check_insolvency() -> void:
	var was := insolvency_warning_active
	insolvency_warning_active = (not is_subsidy_active()) and (cash_balance < INSOLVENCY_WARN_BALANCE)
	if insolvency_warning_active and not was:
		milestone_triggered.emit("INSOLVENCY_WARNING", {
			"cash_balance": cash_balance,
			"threshold": INSOLVENCY_WARN_BALANCE,
			"message": "Operating account fell below -$100,000. Meridian issued a Pad 1 SHIP-04 return notice.",
		})


func record_power_step(kwh: float, lmst_hour: float, dt_h: float, sol_num: int) -> void:
	if not enabled or kwh < 0.0:
		return
	current_sol = maxi(1, sol_num)
	var is_tou := is_rosa_tou_hour(lmst_hour)
	var rate := get_effective_rosa_rate() if is_tou else POWER_FISSION_RATE
	if is_tou:
		power_kwh_rosa += kwh
	else:
		power_kwh_fission += kwh
	var cost := kwh * rate
	if cost > 0.0:
		period_power_cost += cost
		if is_subsidy_active():
			shadow_billed_total += cost
		else:
			cash_balance -= cost
			lifetime_expenses += cost
			_check_insolvency()

	# Pro-rata daily lease accrual across Martian sol hours (24.6167 h/sol)
	var lease_dt := (get_active_lease_per_sol() / (1477.0 / 60.0)) * maxf(dt_h, 0.0)
	if lease_dt > 0.0:
		period_lease_cost += lease_dt
		if is_subsidy_active():
			shadow_billed_total += lease_dt
		else:
			cash_balance -= lease_dt
			lifetime_expenses += lease_dt
			_check_insolvency()

	# Check Sol rollover for scheduled inbox dispatches, standing orders & research tranches
	if current_sol > last_processed_sol:
		for s in range(last_processed_sol + 1, current_sol + 1):
			_on_new_sol(s)
		last_processed_sol = current_sol


func record_water_drawn(liters: float, is_makeup_for_transpiration: bool = false) -> void:
	if not enabled or liters <= 0.0:
		return
	water_di_drawn_l += liters
	# 95% transpired CHX condensate credit reduces billed makeup when replacing transpired water
	var billed_l := liters * (1.0 - WATER_CHX_RECOVERY_FRAC) if is_makeup_for_transpiration else liters
	var cost := billed_l * WATER_DI_RATE
	if cost > 0.0:
		period_water_cost += cost
		if is_subsidy_active():
			shadow_billed_total += cost
		else:
			cash_balance -= cost
			lifetime_expenses += cost
			_check_insolvency()


func record_transpiration_credit(liters: float) -> void:
	if not enabled or liters <= 0.0:
		return
	water_transpired_credited_l += liters * WATER_CHX_RECOVERY_FRAC


func record_sump_dump(liters: float) -> float:
	## Dumping a fouled sump bills full $212.11/L DI water + ~$116.67/L Hoagland concentrate loss!
	## Always impacts real cost accounting (during Sol 1-60 bills shadow + discretionary nutrient loss).
	if not enabled or liters <= 0.05:
		return 0.0
	dumps_count += 1
	water_dumped_l += liters
	var water_loss := liters * WATER_DI_RATE
	var nutrient_loss := liters * DUMP_NUTRIENT_COST_PER_L
	var total_loss := water_loss + nutrient_loss
	period_dumped_cost += total_loss
	period_water_cost += water_loss
	period_consumables_cost += nutrient_loss
	if is_subsidy_active():
		shadow_billed_total += water_loss
		# Discretionary Hoagland stock replacement hits operating account immediately
		cash_balance -= nutrient_loss
		lifetime_expenses += nutrient_loss
		_record_ledger("sump_dump", -nutrient_loss, false, "Sump dump (%.1f L): $%.0f salts lost ($%.0f DI water shadow-billed)" % [liters, nutrient_loss, water_loss])
	else:
		cash_balance -= total_loss
		lifetime_expenses += total_loss
		_record_ledger("sump_dump", -total_loss, false, "Fouled sump dump (%.1f L DI water + Hoagland stock)" % liters)
		_check_insolvency()
	economy_changed.emit()
	return total_loss


func notify_seed_sown() -> void:
	if not enabled:
		return
	if not _first_sow_seen:
		_first_sow_seen = true
		_deliver_message_by_id("evt_rockwool_shock")


func notify_first_mars_sprout(ev: Dictionary) -> void:
	if not enabled or _first_sprout_seen or first_sprout_recorded:
		return
	_first_sprout_seen = true
	first_sprout_recorded = true
	var sol_n := int(ev.get("sol", current_sol))
	var sol_exact := float(ev.get("sol_exact", float(sol_n)))
	var crop_key := String(ev.get("crop_key", "lettuce"))
	var crop_name := String(ev.get("cultivar", "Waldmann's Green Lettuce"))
	var container := String(ev.get("container", ev.get("unit_label", ev.get("unit_id", "H2 Agronomy Lab"))))
	var cell_num := int(ev.get("slot_idx", 0)) + 1

	first_sprout_sol = sol_exact
	first_sprout_crop = crop_key
	first_sprout_container = container

	# Formal TIST Publicity & Press Grant (+$25,000 credits + +25.0 kg bonus SHIP-06 cargo mass + +8 crew goodwill!)
	cash_balance += FIRST_SPROUT_GRANT_USD
	period_revenue += FIRST_SPROUT_GRANT_USD
	lifetime_revenue += FIRST_SPROUT_GRANT_USD
	ship06_bonus_mass_kg += FIRST_SPROUT_BONUS_MASS_KG
	_record_ledger("grant", FIRST_SPROUT_GRANT_USD, false, "TIST Formal First-Sprout Press Grant (Sol %d, +%.0f kg SHIP-06 mass)" % [sol_n, FIRST_SPROUT_BONUS_MASS_KG])

	for cid: String in crew_state:
		adjust_goodwill(cid, 8)

	var headline := "TIST PRESS DISPATCH · FIRST TERRESTRIAL PLANT GERMINATED ON MARS (SOL %d)" % sol_n
	var dispatch := {
		"id": "tist_dispatch_first_sprout",
		"sol": sol_n,
		"sol_exact": sol_exact,
		"crop_key": crop_key,
		"cultivar": crop_name,
		"container": container,
		"slot_idx": cell_num - 1,
		"grant_usd": FIRST_SPROUT_GRANT_USD,
		"bonus_mass_kg": FIRST_SPROUT_BONUS_MASS_KG,
		"headline": headline,
		"summary": "%s broke emergence inside %s (Cell #%d) on Sol %.2f. TIST wired a $25,000 Publicity & Press Grant and Meridian cleared +25.0 kg bonus SHIP-06 cargo mass." % [crop_name, container, cell_num, sol_exact],
	}
	tist_media_dispatches.append(dispatch)

	_deliver_custom_message(
		"evt_first_mars_sprout",
		"Dr. Harlan Reeves · Keiko · Mei",
		"TIST Formal Press Office & H2/H3 Science Wing",
		"FIRST SPROUT ON MARS — Sol %d (%s, Cell #%d)" % [sol_n, crop_name, cell_num],
		"FORMAL TIST MILESTONE LOGGED — Sol %.2f · %s in %s (Cell #%d).\n\n" % [sol_exact, crop_name, container, cell_num] +
		"Crew across H1, H2, and H3 are gathering outside your H2 Agronomy Suite viewport.\n\n" +
		"Dr. Keiko Takahashi (H2 B-01): \"I walked past your viewport and stopped breathing. Real chlorophyll on Mars. Send me a high-res photo before I cry on my bioreactor.\"\n\n" +
		"Lin Mei-Hua (H3 Kiln Hall): \"I already routed a macro frame up the lasercomm to Earth. Half of Starbase and all of Lubbock are staring at two millimeter-wide leaves right now.\"\n\n" +
		"Dr. Harlan Reeves (14m 18s light delay): \"Think about the publicity, kid — TIST's board just approved a formal $25,000 First-Sprout Press Grant AND Meridian unlocked +25.0 kg bonus cargo mass on SHIP-06. Now don't drown it.\"",
		[],
		{
			"sol": sol_n,
			"sol_exact": sol_exact,
			"crop_key": crop_key,
			"container": container,
			"grant_usd": FIRST_SPROUT_GRANT_USD,
			"ship06_bonus_mass_kg": FIRST_SPROUT_BONUS_MASS_KG,
			"goodwill_bonus": 8,
			"crew_rally": true,
		}
	)
	var milestone_info := {
		"code": "FIRST_MARS_SPROUT",
		"sol": sol_n,
		"sol_exact": sol_exact,
		"crop_key": crop_key,
		"cultivar": crop_name,
		"container": container,
		"slot_idx": cell_num - 1,
		"grant_usd": FIRST_SPROUT_GRANT_USD,
		"ship06_bonus_mass_kg": FIRST_SPROUT_BONUS_MASS_KG,
		"goodwill_bonus": 8,
		"crew_rally": true,
		"headline": headline,
		"dispatch": dispatch.duplicate(true),
	}
	milestone_triggered.emit("FIRST_MARS_SPROUT_ECONOMY", milestone_info)
	first_sprout_on_mars_achieved.emit(milestone_info)
	ship06_manifest_changed.emit(get_ship06_manifest_summary())
	economy_changed.emit()


# ==============================================================================
# M3 ALPHA: EDL TRANSIT DAMAGE, SHIP-06 REQUISITION CART, SYNODIC CALENDAR & CREW REQUESTS
# ==============================================================================

func get_edl_transit_damage_report() -> Dictionary:
	var sim := _get_sim()
	if sim != null and sim.has_method("get_edl_transit_damage_report"):
		var rep: Dictionary = sim.call("get_edl_transit_damage_report")
		edl_crumbled_plugs_lost = int(rep.get("crumbled_plugs_lost", edl_crumbled_plugs_lost))
		rep["acknowledged"] = edl_transit_notice_acknowledged or bool(rep.get("acknowledged", false))
		return rep
	return {
		"affected": enabled and edl_crumbled_plugs_lost > 0,
		"manifested_plugs": 90,
		"crumbled_plugs_lost": edl_crumbled_plugs_lost if enabled else 0,
		"crumbled_trays_lost": int(edl_crumbled_plugs_lost / 15) if enabled else 0,
		"intact_starting_plugs": maxi(0, 90 - edl_crumbled_plugs_lost),
		"acknowledged": edl_transit_notice_acknowledged,
		"cause": "Cargo Bay 2 EDL vibration fault pulverized 3 propagation trays (45 Grodan plugs) during Ship-05 entry and touchdown.",
		"summary": "45 of 90 manifested Earth rockwool plugs survived EDL intact (45 crumbled in Cargo Bay 2). Comfortable runway for your first 60 sols, but autoclave reuse, Basalt Wool R&D, or SHIP-06 ordering will be essential before Wave 2.",
	}


func acknowledge_edl_transit_notice() -> Dictionary:
	edl_transit_notice_acknowledged = true
	var sim := _get_sim()
	if sim != null and sim.has_method("acknowledge_edl_transit_notice"):
		sim.call("acknowledge_edl_transit_notice")
	economy_changed.emit()
	return get_edl_transit_damage_report()


func is_ship06_manifest_locked(sol_override: float = -1.0) -> bool:
	var s := float(current_sol) if sol_override < 0.0 else sol_override
	return s >= float(SHIP06_LOCK_SOL)


func get_ship06_max_mass_kg() -> float:
	return SHIP06_BASE_MASS_KG + ship06_bonus_mass_kg


func _find_ship06_catalog_item(item_id: String) -> Dictionary:
	for it: Dictionary in SHIP06_CATALOG:
		if String(it["id"]) == item_id:
			return it
	return {}


func get_ship06_used_mass_kg() -> float:
	var total := 0.0
	for item_id: String in ship06_orders:
		var qty := int(ship06_orders[item_id])
		if qty <= 0:
			continue
		var item := _find_ship06_catalog_item(item_id)
		if not item.is_empty():
			total += float(item["mass_kg"]) * float(qty)
	return snappedf(total, 0.01)


func get_ship06_catalog() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for raw: Dictionary in SHIP06_CATALOG:
		var item := raw.duplicate(true)
		var iid := String(item["id"])
		item["ordered_qty"] = int(ship06_orders.get(iid, 0))
		out.append(item)
	return out


func add_ship06_order(item_id: String, qty: int = 1) -> Dictionary:
	if is_ship06_manifest_locked():
		return {"ok": false, "error": "SHIP-06 cargo manifest locked at Sol %d — orders can no longer be modified." % SHIP06_LOCK_SOL}
	var item := _find_ship06_catalog_item(item_id)
	if item.is_empty():
		return {"ok": false, "error": "Unknown SHIP-06 catalog item '%s'." % item_id}
	var n := maxi(1, qty)
	var add_kg := float(item["mass_kg"]) * float(n)
	var max_kg := get_ship06_max_mass_kg()
	var used_kg := get_ship06_used_mass_kg()
	if used_kg + add_kg > max_kg + 1e-4:
		return {
			"ok": false,
			"error": "Exceeds SHIP-06 mass cap (need %.1f kg, only %.1f kg of %.1f kg remaining)." % [add_kg, maxf(0.0, max_kg - used_kg), max_kg],
			"used_kg": used_kg,
			"max_kg": max_kg,
		}
	var cost_usd := float(item["price_usd"]) * float(n)
	if cash_balance < cost_usd - 1e-4:
		return {
			"ok": false,
			"error": "Insufficient credits for SHIP-06 requisition ($%.0f available, need $%.0f)." % [cash_balance, cost_usd],
			"cost_usd": cost_usd,
		}
	cash_balance -= cost_usd
	ship06_committed_usd += cost_usd
	lifetime_expenses += cost_usd
	ship06_orders[item_id] = int(ship06_orders.get(item_id, 0)) + n
	_record_ledger("ship06_order", -cost_usd, false, "SHIP-06 Manifest: +%d× %s (%.1f kg)" % [n, String(item["name"]), add_kg])
	var summary := get_ship06_manifest_summary()
	ship06_manifest_changed.emit(summary)
	economy_changed.emit()
	return {
		"ok": true,
		"item_id": item_id,
		"qty": n,
		"added_kg": add_kg,
		"cost_usd": cost_usd,
		"cash_balance": cash_balance,
		"summary": summary,
	}


func remove_ship06_order(item_id: String, qty: int = 1) -> Dictionary:
	if is_ship06_manifest_locked():
		return {"ok": false, "error": "SHIP-06 cargo manifest locked at Sol %d — committed orders cannot be removed." % SHIP06_LOCK_SOL}
	var item := _find_ship06_catalog_item(item_id)
	if item.is_empty():
		return {"ok": false, "error": "Unknown SHIP-06 catalog item '%s'." % item_id}
	var cur_qty := int(ship06_orders.get(item_id, 0))
	if cur_qty <= 0:
		return {"ok": false, "error": "No '%s' currently on your SHIP-06 manifest." % String(item["name"])}
	var rem_qty := mini(maxi(1, qty), cur_qty)
	var rem_kg := float(item["mass_kg"]) * float(rem_qty)
	var refund_usd := float(item["price_usd"]) * float(rem_qty)
	var left_qty := cur_qty - rem_qty
	if left_qty <= 0:
		ship06_orders.erase(item_id)
	else:
		ship06_orders[item_id] = left_qty
	cash_balance += refund_usd
	ship06_committed_usd = maxf(0.0, ship06_committed_usd - refund_usd)
	lifetime_expenses = maxf(0.0, lifetime_expenses - refund_usd)
	_record_ledger("ship06_refund", refund_usd, false, "SHIP-06 Refund: -%d× %s (%.1f kg freed)" % [rem_qty, String(item["name"]), rem_kg])
	var summary := get_ship06_manifest_summary()
	ship06_manifest_changed.emit(summary)
	economy_changed.emit()
	return {
		"ok": true,
		"item_id": item_id,
		"removed_qty": rem_qty,
		"freed_kg": rem_kg,
		"refunded_usd": refund_usd,
		"cash_balance": cash_balance,
		"summary": summary,
	}


func get_ship06_manifest_summary() -> Dictionary:
	var ordered_items: Array[Dictionary] = []
	var used_kg := 0.0
	var committed := 0.0
	for raw: Dictionary in SHIP06_CATALOG:
		var iid := String(raw["id"])
		var qty := int(ship06_orders.get(iid, 0))
		if qty <= 0:
			continue
		var item_kg := float(raw["mass_kg"]) * float(qty)
		var item_usd := float(raw["price_usd"]) * float(qty)
		used_kg += item_kg
		committed += item_usd
		ordered_items.append({
			"id": iid,
			"name": String(raw["name"]),
			"category": String(raw["category"]),
			"qty": qty,
			"unit_mass_kg": float(raw["mass_kg"]),
			"total_mass_kg": snappedf(item_kg, 0.01),
			"unit_price_usd": float(raw["price_usd"]),
			"total_price_usd": snappedf(item_usd, 0.01),
			"qty_desc": String(raw["qty_desc"]),
		})
	var max_kg := get_ship06_max_mass_kg()
	return {
		"ordered_items": ordered_items,
		"orders_map": ship06_orders.duplicate(true),
		"used_kg": snappedf(used_kg, 0.01),
		"base_kg": SHIP06_BASE_MASS_KG,
		"bonus_kg": snappedf(ship06_bonus_mass_kg, 0.01),
		"max_kg": snappedf(max_kg, 0.01),
		"remaining_kg": snappedf(maxf(0.0, max_kg - used_kg), 0.01),
		"committed_usd": snappedf(committed, 0.01),
		"lock_sol": SHIP06_LOCK_SOL,
		"sols_until_lock": maxi(0, SHIP06_LOCK_SOL - current_sol),
		"locked": is_ship06_manifest_locked(),
	}


func get_synodic_calendar_state(current_sol_override: float = -1.0) -> Dictionary:
	## 26-Month Mars Synodic Window Calendar (Sol 1 Arrival -> Sol 60 Subsidy Cutoff -> Sol 480 SHIP-06 Lock -> Sol 668 Wave 2 Arrival).
	var sol_f := float(current_sol) if current_sol_override < 0.0 else maxf(1.0, current_sol_override)
	var milestones: Array[Dictionary] = [
		{
			"id": "sol_1_arrival",
			"sol": 1,
			"label": "Sol 1 · Ship-05 Arrival",
			"detail": "Touchdown at Arcadia Planitia Pad 2 & H2 Agronomy Suite commissioning.",
			"completed": sol_f >= 1.0,
		},
		{
			"id": "sol_60_funding_cutoff",
			"sol": SUBSIDY_CUTOFF_SOL,
			"label": "Sol 60 · TIST Funding Cutoff",
			"detail": "TIST commissioning grant concludes; Meridian live lease & utility billing begins.",
			"completed": sol_f >= float(SUBSIDY_CUTOFF_SOL),
		},
		{
			"id": "sol_480_manifest_freeze",
			"sol": SHIP06_LOCK_SOL,
			"label": "Sol 480 · SHIP-06 Manifest Freeze",
			"detail": "Earth cargo manifest locks hard for Trans-Mars Injection window.",
			"completed": sol_f >= float(SHIP06_LOCK_SOL),
		},
		{
			"id": "sol_668_wave2_arrival",
			"sol": WAVE2_ARRIVAL_SOL,
			"label": "Sol 668 · Wave 2 Arrival",
			"detail": "SHIP-06 lands at Arcadia Planitia carrying your ordered cargo & Wave 2 crew.",
			"completed": sol_f >= float(WAVE2_ARRIVAL_SOL),
		},
	]
	var completed_badges: Array[String] = []
	var next_ms: Dictionary = {}
	for m: Dictionary in milestones:
		if bool(m["completed"]):
			completed_badges.append(String(m["id"]))
		elif next_ms.is_empty():
			next_ms = m.duplicate(true)
	if first_sprout_recorded:
		completed_badges.append("first_sprout_on_mars")
	if is_unlock_active("tessa_leachate_certified"):
		completed_badges.append("martian_basalt_wool_certified")
	return {
		"current_sol": sol_f,
		"total_synodic_sols": WAVE2_ARRIVAL_SOL,
		"progress_frac": clampf((sol_f - 1.0) / float(WAVE2_ARRIVAL_SOL - 1), 0.0, 1.0),
		"sols_to_funding_cutoff": maxf(0.0, float(SUBSIDY_CUTOFF_SOL) - sol_f),
		"sols_to_manifest_lock": maxf(0.0, float(SHIP06_LOCK_SOL) - sol_f),
		"sols_to_wave2": maxf(0.0, float(WAVE2_ARRIVAL_SOL) - sol_f),
		"subsidy_active": sol_f <= float(SUBSIDY_CUTOFF_SOL),
		"manifest_locked": sol_f >= float(SHIP06_LOCK_SOL),
		"milestones": milestones,
		"next_milestone": next_ms,
		"completed_badges": completed_badges,
	}


func get_harvest_inventory_kg() -> Dictionary:
	var out := {}
	for ck in ["lettuce", "tomato", "potato"]:
		var g: Dictionary = inventory.get(ck, {"A": 0.0, "B": 0.0, "C": 0.0})
		out[ck] = snappedf(float(g.get("A", 0.0)) + float(g.get("B", 0.0)), 0.001)
	return out


func _consume_edible_crop_kg(crop_id: String, kg: float) -> bool:
	var ck := crop_id.strip_edges().to_lower()
	if not inventory.has(ck):
		return false
	var avail_a := float(inventory[ck].get("A", 0.0))
	var avail_b := float(inventory[ck].get("B", 0.0))
	if avail_a + avail_b + 1e-5 < kg:
		return false
	var rem := kg
	var take_a := minf(rem, avail_a)
	inventory[ck]["A"] = maxf(0.0, avail_a - take_a)
	rem -= take_a
	if rem > 0.0:
		var take_b := minf(rem, avail_b)
		inventory[ck]["B"] = maxf(0.0, avail_b - take_b)
	total_sold_kg[ck] = float(total_sold_kg.get(ck, 0.0)) + kg
	return true


func get_crew_produce_requests() -> Array[Dictionary]:
	var stock := get_harvest_inventory_kg()
	var out: Array[Dictionary] = []
	for raw: Dictionary in CREW_PRODUCE_REQUEST_DEFS:
		var rid := String(raw["id"])
		var st: Dictionary = crew_produce_requests.get(rid, {"fulfilled": false, "fulfilled_sol": 0})
		var is_done := bool(st.get("fulfilled", false))
		var req_map: Dictionary = raw["required_kg"]
		var avail_map := {}
		var can_fill := not is_done
		for ck: String in req_map:
			var have := float(stock.get(ck, 0.0))
			avail_map[ck] = have
			if have + 1e-5 < float(req_map[ck]):
				can_fill = false
		var entry := raw.duplicate(true)
		entry["available_kg"] = avail_map
		entry["can_fulfill"] = can_fill
		entry["fulfilled"] = is_done
		entry["fulfilled_sol"] = int(st.get("fulfilled_sol", 0))
		out.append(entry)
	return out


func fulfill_crew_produce_request(req_id: String) -> Dictionary:
	var found: Dictionary = {}
	for raw: Dictionary in CREW_PRODUCE_REQUEST_DEFS:
		if String(raw["id"]) == req_id:
			found = raw
			break
	if found.is_empty():
		return {"ok": false, "error": "Unknown crew produce request '%s'." % req_id}
	var st: Dictionary = crew_produce_requests.get(req_id, {"fulfilled": false, "fulfilled_sol": 0})
	if bool(st.get("fulfilled", false)):
		return {"ok": false, "error": "Crew request '%s' has already been fulfilled." % String(found["title"])}

	var req_map: Dictionary = found["required_kg"]
	var stock := get_harvest_inventory_kg()
	var missing := {}
	for ck: String in req_map:
		var need := float(req_map[ck])
		var have := float(stock.get(ck, 0.0))
		if have + 1e-5 < need:
			missing[ck] = snappedf(need - have, 0.01)
	if not missing.is_empty():
		return {
			"ok": false,
			"error": "Insufficient fresh Grade A/B harvest in storage to fulfill %s." % String(found["title"]),
			"missing_kg": missing,
		}

	# Consume required fresh produce cleanly from harvested inventory
	for ck: String in req_map:
		_consume_edible_crop_kg(ck, float(req_map[ck]))

	var reward_usd := float(found["reward_usd"])
	var reward_mass := float(found["reward_mass_kg"])
	cash_balance += reward_usd
	period_revenue += reward_usd
	lifetime_revenue += reward_usd
	ship06_bonus_mass_kg += reward_mass
	if first_sale_sol < 0:
		first_sale_sol = current_sol

	var gw_delta := int(found.get("goodwill_delta", 10))
	for cid in found.get("goodwill_targets", []):
		adjust_goodwill(String(cid), gw_delta)

	crew_produce_requests[req_id] = {"fulfilled": true, "fulfilled_sol": current_sol}
	var wb_note := String(found.get("whiteboard_note", ""))
	if wb_note != "":
		h2_whiteboard_note = wb_note

	_record_ledger(
		"crew_request",
		reward_usd,
		false,
		"Crew Request Fulfilled: %s (+$%.0f, +%.0f kg SHIP-06)" % [String(found["title"]), reward_usd, reward_mass]
	)
	var payload := {
		"ok": true,
		"req_id": req_id,
		"npc_id": String(found["npc_id"]),
		"title": String(found["title"]),
		"reward_usd": reward_usd,
		"reward_mass_kg": reward_mass,
		"cash_balance": cash_balance,
		"ship06_max_kg": get_ship06_max_mass_kg(),
		"whiteboard_note": wb_note,
		"morale_note": String(found["morale_note"]),
		"note": "Delivered %s — earned +$%.0f and +%.0f kg SHIP-06 cargo mass!" % [String(found["title"]), reward_usd, reward_mass],
	}
	crew_produce_request_fulfilled.emit(req_id, payload)
	ship06_manifest_changed.emit(get_ship06_manifest_summary())
	economy_changed.emit()
	return payload


func _on_new_sol(sol_num: int) -> void:
	current_sol = sol_num
	_check_scheduled_inbox_messages(sol_num)
	# Advance deterministic Mars atmospheric dust-tau & SPE space-weather state machine
	step_mars_weather(sol_num)
	# Fulfill automatic daily standing orders from stocked Grade A/B inventory
	_process_daily_standing_orders()
	# Elena's biophilia research retainer ($4,000 every 10 sols if active and living crops exist)
	if bool(unlocks.get("elena_cortisol_grant", false)) and (sol_num - _last_elena_tranche_sol) >= 10:
		var sim := _get_sim()
		var living := 0
		if sim != null and "plants" in sim:
			for pid in (sim.get("plants") as Dictionary):
				var pl: Dictionary = (sim.get("plants") as Dictionary)[pid]
				if bool(pl.get("alive", false)):
					living += 1
		if living >= 3:
			_last_elena_tranche_sol = sol_num
			cash_balance += 4000.0
			period_revenue += 4000.0
			lifetime_revenue += 4000.0
			_record_ledger("contract", 4000.0, false, "Dr. Elena Reyes — Aegis Biophilia Research Tranche")
	# Check Meridian 27-Year BizDev call (3 sols after first sale OR Sol 32)
	if (first_sale_sol > 0 and sol_num >= first_sale_sol + 3) or sol_num >= 32:
		_deliver_message_by_id("evt_meridian_27_years")
	# Check Sol 60 subsidy transition notice
	if sol_num >= SUBSIDY_CUTOFF_SOL + 1:
		_deliver_message_by_id("evt_sol60_subsidy_ended")
	# Check Sol 480 Wave 3 Ship-06 Manifest Freeze audit
	if sol_num >= SHIP6_FREEZE_SOL and not ship6_freeze_evaluated:
		evaluate_ship6_manifest_freeze()


# ==============================================================================
# MARS WEATHER (DUST OPACITY TAU, 48-HR SPE STORMS) & AIRLOCK GAS-LOSS BILLING
# ==============================================================================

func _weather_hash01(sol_num: int, salt: int) -> float:
	var h: int = (sol_num * 374761393 + salt * 668265263 + weather_seed * 1442695041) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	h = h ^ (h >> 16)
	return float(h % 100000) / 100000.0


func get_weather_state() -> Dictionary:
	return {
		"dust_tau": dust_tau,
		"storm_state": storm_state,
		"spe_active": spe_active,
		"spe_shelter_active": is_spe_shelter_active(),
		"rosa_output_factor": rosa_output_factor,
		"effective_rosa_rate": get_effective_rosa_rate(),
		"storm_sols_remaining": storm_sols_remaining,
		"next_dust_storm_sol": next_dust_storm_sol,
		"next_spe_storm_sol": next_spe_storm_sol,
	}


func is_spe_shelter_active() -> bool:
	return spe_active or storm_state == "SPE_STORM"


func _deliver_lukas_weather_warning(kind: String, impact_sol: int) -> void:
	if kind == "SPE":
		var mid := "evt_lukas_spe_warning_%d" % impact_sol
		_deliver_custom_message(
			mid,
			"Dr. Lukas Weber",
			"H3 B-01 Geophys & Space Weather",
			"48-HR SPE SOLAR STORM WARNING — Impact Sol %d" % impact_sol,
			"ACE / Mars-L1 proton flux monitors just registered an X-class coronal mass ejection aimed straight at Arcadia Planitia.\n\n" +
			("Impact window: Sol %d (48-hour duration). All EVA sorties are suspended during the storm; crew will shelter inside water-jacketed hab cores.\n\n" % impact_sol) +
			"Your basement H2 Agronomy Suite is shielded beneath 2.5 m of sintered regolith, so crops stay safe — verify your water reserves and dosing jugs before the shelter lock engages.",
			[],
			{"weather_event": "SPE_WARNING", "impact_sol": impact_sol}
		)
	else:
		var mid := "evt_lukas_dust_warning_%d" % impact_sol
		_deliver_custom_message(
			mid,
			"Dr. Lukas Weber",
			"H3 B-01 Geophys & Space Weather",
			"48-HR REGIONAL DUST STORM WATCH — Optical Depth Spike Sol %d" % impact_sol,
			("Orbital imagers show a regional dust front sweeping down from Tharsis toward Arcadia Planitia (arrival ~Sol %d).\n\n" % impact_sol) +
			"Expect atmospheric opacity tau to climb from 0.35 toward 2.6–3.4, cutting daytime ROSA solar array output down to 25–38% for several sols.\n\n" +
			"Cal's daytime ROSA power rate will rise temporarily toward nuclear baseload while the dust lingers. Consider trimming LED dimmers on non-critical racks until skies clear.",
			[],
			{"weather_event": "DUST_WATCH", "impact_sol": impact_sol}
		)


func trigger_weather_event(event_type: String, duration_sols: int = 2) -> Dictionary:
	## Deterministic setter for Mars weather / space-weather state (used by schedule & verification tests).
	var et := event_type.strip_edges().to_upper()
	var dur := maxi(1, duration_sols)
	match et:
		"CLEAR":
			storm_state = "CLEAR"
			dust_tau = BASE_DUST_TAU
			spe_active = false
			rosa_output_factor = 1.0
			storm_sols_remaining = 0
		"DUST_WATCH":
			storm_state = "DUST_WATCH"
			dust_tau = 1.15
			spe_active = false
			rosa_output_factor = 0.72
			storm_sols_remaining = dur
			_deliver_lukas_weather_warning("DUST", current_sol + 2)
		"DUST_STORM":
			storm_state = "DUST_STORM"
			dust_tau = 2.95
			spe_active = false
			rosa_output_factor = 0.28
			storm_sols_remaining = dur
		"SPE_WARNING":
			storm_state = "SPE_WARNING"
			dust_tau = maxf(BASE_DUST_TAU, dust_tau)
			spe_active = false
			rosa_output_factor = clampf(exp(-0.42 * maxf(0.0, dust_tau - BASE_DUST_TAU)), 0.25, 1.0)
			storm_sols_remaining = dur
			_deliver_lukas_weather_warning("SPE", current_sol + 2)
		"SPE_STORM":
			storm_state = "SPE_STORM"
			spe_active = true
			storm_sols_remaining = dur
		_:
			return {"ok": false, "error": "Unknown weather event '%s'." % event_type}
	var st := get_weather_state()
	weather_changed.emit(st)
	economy_changed.emit()
	return st


func step_mars_weather(sol_num: int) -> Dictionary:
	## Deterministic daily Mars dust-tau & SPE space-weather progression.
	var prev_state := storm_state
	var prev_spe := spe_active
	var prev_tau := dust_tau

	# Active storm countdown
	if storm_sols_remaining > 0 and (storm_state == "DUST_STORM" or storm_state == "SPE_STORM"):
		storm_sols_remaining -= 1
		if storm_sols_remaining <= 0:
			storm_state = "CLEAR"
			spe_active = false
			dust_tau = BASE_DUST_TAU + lerpf(-0.04, 0.08, _weather_hash01(sol_num, 11))
			rosa_output_factor = 1.0

	# Check SPE Solar Particle Event triggers (highest crew safety priority)
	if sol_num == next_spe_storm_sol - 2 and not spe_active:
		storm_state = "SPE_WARNING"
		_deliver_lukas_weather_warning("SPE", next_spe_storm_sol)
	elif sol_num >= next_spe_storm_sol:
		storm_state = "SPE_STORM"
		spe_active = true
		storm_sols_remaining = 2 # 48-hour SPE shelter duration
		var next_gap := 45 + int(floor(_weather_hash01(sol_num, 23) * 26.0))
		next_spe_storm_sol = sol_num + next_gap
	# Check regional Dust Storm triggers (when not inside an active SPE)
	elif not spe_active:
		if sol_num == next_dust_storm_sol - 2 and storm_state != "DUST_STORM":
			storm_state = "DUST_WATCH"
			dust_tau = 1.15
			rosa_output_factor = 0.72
			_deliver_lukas_weather_warning("DUST", next_dust_storm_sol)
		elif sol_num >= next_dust_storm_sol:
			storm_state = "DUST_STORM"
			dust_tau = lerpf(2.55, 3.45, _weather_hash01(sol_num, 37))
			rosa_output_factor = clampf(exp(-0.46 * (dust_tau - BASE_DUST_TAU)), 0.25, 0.42)
			storm_sols_remaining = 3 + int(floor(_weather_hash01(sol_num, 41) * 3.0))
			var next_dgap := 36 + int(floor(_weather_hash01(sol_num, 47) * 22.0))
			next_dust_storm_sol = sol_num + next_dgap
		elif storm_state == "CLEAR":
			dust_tau = BASE_DUST_TAU + lerpf(-0.05, 0.10, _weather_hash01(sol_num, 53))
			rosa_output_factor = 1.0

	var st := get_weather_state()
	if storm_state != prev_state or spe_active != prev_spe or absf(dust_tau - prev_tau) > 0.02:
		weather_changed.emit(st)
	return st


func record_airlock_cycle_gas_loss(hab_id: String, volume_m3: float = 18.0) -> Dictionary:
	## Bills Mateo's exact unrecovered 10% N2/O2 buffer-gas loss per airlock depressurization
	## ($8,583.70 at 18.0 m3; shadow-billed during Sols 1..60, live operating burn Sol 61+).
	if not enabled:
		return {"ok": false, "cost_usd": 0.0, "shadow_billed": false, "note": "Earth tutorial mode — no Mars airlock billing."}
	var vol := maxf(volume_m3, 0.5)
	var loss_usd := snappedf(AIRLOCK_GAS_LOSS_PER_18M3_USD * (vol / 18.0), 0.01)
	var unrec_m3 := vol * 0.10
	airlock_cycles_billed += 1
	total_airlock_gas_cost += loss_usd
	var is_shadow := is_subsidy_active()
	if is_shadow:
		shadow_billed_total += loss_usd
	else:
		cash_balance -= loss_usd
		lifetime_expenses += loss_usd
		_check_insolvency()
	_record_ledger(
		"airlock_gas_loss",
		-loss_usd,
		is_shadow,
		"Airlock %s depressurization (%.1f m³; %.2f m³ unrecovered N₂/O₂)" % [hab_id, vol, unrec_m3]
	)
	economy_changed.emit()
	return {
		"ok": true,
		"hab_id": hab_id,
		"volume_m3": vol,
		"unrecovered_m3": unrec_m3,
		"cost_usd": loss_usd,
		"shadow_billed": is_shadow,
		"cash_balance": cash_balance,
		"airlock_cycles_billed": airlock_cycles_billed,
		"total_airlock_gas_cost": total_airlock_gas_cost,
	}


func evaluate_ship6_manifest_freeze() -> Dictionary:
	## Sol 480 Wave 3 Ship-06 Manifest Freeze audit: settles final verified cargo-mass
	## displacement rebate bonus and records outpost solvency verdict.
	var total_earned_rebate := total_displaced_kg * SHIP6_REBATE_PER_KG
	var pending_rebate := maxf(0.0, total_earned_rebate - total_rebates_paid)
	var settled_bonus := 0.0
	if not ship6_freeze_evaluated:
		ship6_freeze_evaluated = true
		if pending_rebate > 1.0:
			settled_bonus = snappedf(pending_rebate, 0.01)
			total_rebates_paid += settled_bonus
			cash_balance += settled_bonus
			period_revenue += settled_bonus
			lifetime_revenue += settled_bonus
			_record_ledger(
				"ship6_freeze_bonus",
				settled_bonus,
				false,
				"Sol 480 Ship-06 Manifest Freeze final displacement settlement (%.1f kg displaced)" % total_displaced_kg
			)
		_check_insolvency()
		var qualified := total_displaced_kg >= 150.0
		var solvent := cash_balance >= INSOLVENCY_WARN_BALANCE
		ship6_freeze_result = {
			"evaluated_sol": current_sol,
			"total_displaced_kg": total_displaced_kg,
			"fairing_volume_freed_m3": total_displaced_kg / 306.0,
			"final_rebate_bonus_usd": settled_bonus,
			"total_rebates_paid": total_rebates_paid,
			"cash_balance": cash_balance,
			"manifest_qualified": qualified,
			"solvent": solvent,
			"status": "MANIFEST_LOCKED" if (qualified and solvent) else ("SOLVENT_UNDER_QUOTA" if solvent else "INSOLVENT_RECALL"),
		}
		var verdict_txt := "MANIFEST LOCKED — Ship-06 ration freight officially displaced!" if (qualified and solvent) else (
			"SOLVENT BUT BELOW 150 kg QUOTA — TIST extension under review." if solvent else "INSOLVENT — Meridian issued Pad 1 SHIP-04 return order."
		)
		_deliver_custom_message(
			"evt_ship6_manifest_freeze",
			"Meridian Orbital Logistics & TIST Board",
			"Sol 480 Wave 3 Manifest Freeze Audit",
			"SHIP-06 MANIFEST FREEZE VERDICT — %.1f kg Displaced" % total_displaced_kg,
			"Wave 3 Starship (SHIP-06) cargo manifest has locked at Sol %d.\n\n" % current_sol +
			"Verified Earth Ration Mass Displaced: %.1f kg (%.2f m³ fairing volume freed)\n" % [total_displaced_kg, total_displaced_kg / 306.0] +
			"Final Manifest Rebate Settlement: $%.0f (Lifetime Rebates: $%.0f)\n" % [settled_bonus, total_rebates_paid] +
			"Closing Operating Account: $%.0f\n\nVerdict: %s" % [cash_balance, verdict_txt],
			[],
			ship6_freeze_result.duplicate(true)
		)
		milestone_triggered.emit("SHIP6_MANIFEST_FREEZE", ship6_freeze_result.duplicate(true))
		economy_changed.emit()
	return ship6_freeze_result.duplicate(true)


# ==============================================================================
# LIVE PROJECTED LETTUCE COGS BREAKDOWN ($/kg)
# ==============================================================================

func get_projected_cogs_breakdown(sim_override: Object = null) -> Dictionary:
	## Computes live projected lettuce Cash-OpEx $/kg breakdown reflecting:
	## - Active LED schedule overlap with Daytime ROSA TOU (08:00-17:00 LMST, $106.63 vs $146.04/kWh)
	## - Active rack/tier vertical density + Nadya's vertical brackets
	## - Rockwool source ($227.70 Earth -> $36.66 autoclaved -> $6.46 Martian Basalt Wool)
	## - Zero-dump dosing (Ollie v2.0 firmware) & Keiko compost mineral-tea salt recovery
	var sim := sim_override if sim_override != null else _get_sim()

	# 1. Determine active LED ROSA TOU overlap fraction (0.0..1.0)
	var tou_frac := 0.0
	var led_count := 0
	var active_tiers := 0.0
	if sim != null:
		if "lights" in sim:
			var lights_d: Dictionary = sim.get("lights")
			var total_w_h := 0.0
			var rosa_w_h := 0.0
			for lid in lights_d:
				var l: Dictionary = lights_d[lid]
				if not bool(l.get("enabled", true)):
					continue
				var photo := clampf(float(l.get("photoperiod_h", 16.0)), 0.0, 24.0)
				if photo <= 0.1:
					continue
				var w := float(l.get("rated_watts", 220.0)) * (float(l.get("dimmer_pct", 70.0)) / 100.0)
				if w <= 0.1:
					continue
				led_count += 1
				# Sample photoperiod across 24 hours of sol time to measure exact ROSA 08:00-17:00 overlap
				var start_h := float(l.get("start_hour_lmst", fposmod(6.0 - float(l.get("phase_offset_h", 0.0)), 24.0)))
				var rosa_h := 0.0
				for hh in range(24):
					var sample_h := float(hh) + 0.5
					var rel := fposmod(sample_h - start_h, 24.0)
					if rel < photo and sample_h >= ROSA_TOU_START_H and sample_h < ROSA_TOU_END_H:
						rosa_h += 1.0
				total_w_h += w * photo
				rosa_w_h += w * rosa_h
			if total_w_h > 0.1:
				tou_frac = clampf(rosa_w_h / total_w_h, 0.0, 1.0)
		if "racks" in sim:
			var racks_d: Dictionary = sim.get("racks")
			for rid in racks_d:
				var rk: Dictionary = racks_d[rid]
				active_tiers += float(rk.get("tiers", 1))

	var eff_rosa_rate := get_effective_rosa_rate()
	var eff_power_rate := tou_frac * eff_rosa_rate + (1.0 - tou_frac) * POWER_FISSION_RATE

	# 2. Lease $/kg (Day-1 1-tier = $13,045/kg; scales down cleanly with vertical tiers & Nadya's brackets)
	var eff_tiers := maxf(1.0, active_tiers) * (1.50 if is_unlock_active("nadya_3tier_unlocked") else 1.0)
	var lease_per_kg := 13045.0 / clampf(eff_tiers, 1.0, 4.5)

	# 3. Power $/kg (Day-1 42.7 kWh/kg -> improves with vertical density & ROSA TOU!)
	var kwh_per_kg := lerpf(42.7, 27.6, clampf((eff_tiers - 1.0) / 2.5, 0.0, 1.0))
	var power_per_kg := kwh_per_kg * eff_power_rate

	# 4. Water $/kg (Base 95%-CHX closed loop = $720/kg + avoidable dump allowance unless Ollie v2.0 active)
	var zero_dump := is_unlock_active("ollie_doser_v2_unlocked")
	var water_per_kg := 720.0 + (0.0 if zero_dump else 2780.0)

	# 5. Plug + Salt $/kg (6.06 lettuce heads/kg; Earth $227.70 -> Auto $36.66 -> Basalt $6.46 + Hoagland salts)
	var plug_unit := get_active_plug_unit_cost(sim)
	var plug_per_kg := 6.06 * plug_unit
	var salt_per_kg := 1850.0 if is_unlock_active("keiko_compost_unlocked") else 5006.0
	var plug_salt_per_kg := plug_per_kg + salt_per_kg

	var total_per_kg := lease_per_kg + power_per_kg + water_per_kg + plug_salt_per_kg
	var vs_meridian := total_per_kg - MERIDIAN_SHADOW_BENCHMARK

	return {
		"total_per_kg": total_per_kg,
		"lease_per_kg": lease_per_kg,
		"power_per_kg": power_per_kg,
		"water_per_kg": water_per_kg,
		"plug_salt_per_kg": plug_salt_per_kg,
		"plug_unit_cost": plug_unit,
		"effective_power_rate": eff_power_rate,
		"rosa_tou_fraction": tou_frac,
		"kwh_per_kg": kwh_per_kg,
		"meridian_benchmark": MERIDIAN_SHADOW_BENCHMARK,
		"earth_import_dry": EARTH_IMPORT_DRY_COST,
		"vs_meridian_delta": vs_meridian,
		"beats_meridian": total_per_kg <= MERIDIAN_SHADOW_BENCHMARK,
		"subsidy_active": is_subsidy_active(),
		"subsidy_sols_remaining": maxi(0, SUBSIDY_CUTOFF_SOL - current_sol),
	}


# ==============================================================================
# PRODUCE GRADING (A / B / C), INVENTORY & PLAYER-SET PRICING ENGINE
# ==============================================================================

static func compute_plant_grade(plant: Dictionary) -> Dictionary:
	## Computes honest physiological produce grade from real plant health & stress telemetry.
	## Grade A: health >= 0.82 & no active tipburn/BER/rot
	## Grade B: health 0.55..0.82 or mild tipburn/bolting (0.70x price)
	## Grade C: health < 0.55 or significant rot/necrosis (unsellable -> Keiko bio-recovery $850/kg)
	var alive := bool(plant.get("alive", true))
	var ck := String(plant.get("crop_key", "lettuce"))
	var stage := String(plant.get("stage", "harvestable"))
	var damage := clampf(float(plant.get("damage", 0.0)), 0.0, 1.0)
	var wilt := clampf(float(plant.get("wilt", 0.0)), 0.0, 1.0)
	var chlor := clampf(maxf(float(plant.get("chlorosis", 0.0)), maxf(float(plant.get("old_leaf_chlorosis", 0.0)), float(plant.get("new_leaf_chlorosis", 0.0)))), 0.0, 1.0)
	var tipburn := clampf(float(plant.get("tipburn", 0.0)), 0.0, 1.0)
	var ber := clampf(float(plant.get("blossom_end_rot", 0.0)), 0.0, 1.0)
	var trot := clampf(float(plant.get("tuber_rot", 0.0)), 0.0, 1.0)
	var rrot := clampf(float(plant.get("root_rot", 0.0)), 0.0, 1.0)

	if not alive:
		return {"grade": "C", "health": 0.0, "reason": "Dead / necrotic biomass (bio-recovery only)"}

	var stress := damage * 0.65 + wilt * 0.25 + chlor * 0.35 + tipburn * 0.45 + ber * 0.70 + trot * 0.85 + rrot * 0.30
	if stage == "bolting":
		stress += 0.24
	var health := clampf(1.0 - stress, 0.0, 1.0)

	# Hard physiological disqualifiers
	if health < 0.55 or trot >= 0.25 or ber >= 0.35 or damage >= 0.45:
		var reason := "Severe rot or tissue necrosis"
		if trot >= 0.25:
			reason = "Anaerobic tuber soft rot (Keiko bio-recovery only)"
		elif ber >= 0.35:
			reason = "Severe Blossom-End Rot (Keiko bio-recovery only)"
		return {"grade": "C", "health": health, "reason": reason}

	if health >= 0.82 and tipburn < 0.12 and ber < 0.08 and trot < 0.08 and stage != "bolting":
		return {"grade": "A", "health": health, "reason": "Crisp premium Grade A Martian produce"}

	var b_reason := "Minor leaf stress or mild physiological blemish"
	if stage == "bolting":
		b_reason = "Mild bolting bitterness (Grade B culinary trim)"
	elif tipburn >= 0.12:
		b_reason = "Mild inner-heart tipburn (Grade B trim)"
	elif ck == "tomato" and ber >= 0.08:
		b_reason = "Mild Blossom-End Rot trimming (Grade B)"
	return {"grade": "B", "health": health, "reason": b_reason}


func record_harvest_yield(crop_id: String, fresh_g: float, plant: Dictionary) -> Dictionary:
	var ck := crop_id.strip_edges().to_lower()
	if not inventory.has(ck):
		inventory[ck] = {"A": 0.0, "B": 0.0, "C": 0.0}
	var grade_info := compute_plant_grade(plant)
	var grade := String(grade_info["grade"])
	var kg := maxf(0.0, fresh_g / 1000.0)
	if not enabled or kg <= 0.0001:
		return {"grade": grade, "health": float(grade_info["health"]), "kg": kg, "reason": String(grade_info["reason"])}

	inventory[ck][grade] = float(inventory[ck].get(grade, 0.0)) + kg
	total_harvested_kg[ck] = float(total_harvested_kg.get(ck, 0.0)) + kg
	harvest_count_by_grade[grade] = int(harvest_count_by_grade.get(grade, 0)) + 1

	# Record into rolling 60-sol Ship-6 Manifest tracker (Grade A & B edible food only)
	if grade != "C":
		var dry_eq := kg * float(CROP_DRY_EQUIV_FACTOR.get(ck, 0.15))
		_record_daily_manifest_harvest(current_sol, kg, dry_eq)

	# Trigger "Who Eats First?" dilemma once cumulative edible Mars harvest reaches 0.5 kg
	var total_edible_kg := 0.0
	for k in total_harvested_kg:
		total_edible_kg += float(total_harvested_kg[k])
	if total_edible_kg >= 0.50:
		_deliver_message_by_id("evt_who_eats_first")

	economy_changed.emit()
	return {
		"grade": grade,
		"health": float(grade_info["health"]),
		"kg": kg,
		"reason": String(grade_info["reason"]),
	}


func set_crop_price(crop_id: String, price_per_kg: float) -> Dictionary:
	var ck := crop_id.strip_edges().to_lower()
	if not CROP_BENCHMARKS.has(ck):
		return {"ok": false, "error": "Unknown crop '%s'." % crop_id}
	crop_prices[ck] = clampf(price_per_kg, 500.0, 100000.0)
	economy_changed.emit()
	return get_pricing_band_info(ck)


func get_pricing_band_info(crop_id: String) -> Dictionary:
	## Evaluates the 4 pricing bands relative to Meridian's shadow benchmark:
	## - loss_leader: < 45% benchmark (huge goodwill, instant 1.5x demand)
	## - crew_friendly: 45-65% benchmark (high 1.2x demand + goodwill + favors)
	## - commercial: 65-92% benchmark (healthy cash, steady demand, neutral goodwill)
	## - overpriced: > 92% benchmark (demand collapses, goodwill penalty)
	var ck := crop_id.strip_edges().to_lower()
	var bench := float(CROP_BENCHMARKS.get(ck, MERIDIAN_SHADOW_BENCHMARK))
	var price := float(crop_prices.get(ck, bench * 0.75))
	var ratio := price / maxf(1.0, bench)
	var band := "commercial"
	var label := "Commercial Margin"
	var demand_mult := 1.0
	var goodwill_delta := 0
	if ratio < 0.45:
		band = "loss_leader"
		label = "Crew Solidarity (Loss-Leader)"
		demand_mult = 1.55
		goodwill_delta = 5
	elif ratio < 0.65:
		band = "crew_friendly"
		label = "Crew-Friendly Fair Price"
		demand_mult = 1.25
		goodwill_delta = 2
	elif ratio <= 0.92:
		band = "commercial"
		label = "Commercial Market Rate"
		demand_mult = 0.90
		goodwill_delta = 0
	else:
		band = "overpriced"
		label = "Overpriced (Commissary Undercuts You)"
		demand_mult = 0.18
		goodwill_delta = -4
	return {
		"ok": true,
		"crop_id": ck,
		"price_per_kg": price,
		"benchmark_per_kg": bench,
		"ratio": ratio,
		"band": band,
		"label": label,
		"demand_mult": demand_mult,
		"goodwill_delta": goodwill_delta,
	}


func get_inventory_summary() -> Dictionary:
	var out := {}
	for ck in inventory:
		var g: Dictionary = inventory[ck]
		out[ck] = {
			"A": float(g.get("A", 0.0)),
			"B": float(g.get("B", 0.0)),
			"C": float(g.get("C", 0.0)),
			"total_kg": float(g.get("A", 0.0)) + float(g.get("B", 0.0)) + float(g.get("C", 0.0)),
		}
	return out


func sell_produce(crop_id: String, grade: String, kg: float, buyer_id: String = "galley") -> Dictionary:
	var ck := crop_id.strip_edges().to_lower()
	var gr := grade.strip_edges().to_upper()
	if not inventory.has(ck) or not (gr in ["A", "B", "C"]):
		return {"ok": false, "error": "Invalid crop or grade."}
	if gr == "C":
		return {"ok": false, "error": "Grade C biomass cannot be sold as human food — send it to Keiko's bio-recovery bin for $850/kg salt credit."}
	var avail := float(inventory[ck].get(gr, 0.0))
	var req_kg := minf(maxf(kg, 0.0), avail)
	if req_kg <= 0.0005:
		return {"ok": false, "error": "No Grade %s %s available in cold storage." % [gr, ck]}

	var band_info := get_pricing_band_info(ck)
	var base_price := float(band_info["price_per_kg"])
	var grade_mult := float(GRADE_PRICE_MULT.get(gr, 1.0))

	# Buyer-specific pricing / stipends
	var eff_price := base_price * grade_mult
	var buyer_label := "Outpost Galley"
	var gw_targets: Array[String] = []
	match buyer_id:
		"samira":
			buyer_label = "Dr. Samira Al-Mansoor (Medbay Wellness)"
			if bool(unlocks.get("perchlorate_clearance_signed", false)):
				eff_price = maxf(eff_price, 6500.0 * grade_mult)
			gw_targets = ["samira", "nadya", "cal", "mateo"]
		"elena":
			buyer_label = "Dr. Elena Reyes (Aegis Risk Study)"
			eff_price = maxf(eff_price, 12000.0 * grade_mult)
			gw_targets = ["elena", "lukas"]
		"mateo":
			buyer_label = "Mateo Delgado (H1 Galley)"
			gw_targets = ["mateo", "nadya", "cal"]
		"lukas":
			buyer_label = "Dr. Lukas Weber (H3 Reserve)"
			gw_targets = ["lukas", "mei", "ollie"]
		_:
			buyer_label = "Outpost Galley"
			# Overpriced galley sales suffer severe demand collapse
			if String(band_info["band"]) == "overpriced":
				req_kg = minf(req_kg, maxf(0.05, avail * float(band_info["demand_mult"])))
			gw_targets = ["nadya", "cal", "mateo", "samira", "keiko", "tessa", "kwame", "elena", "lukas", "mei", "ollie"]

	var gross_usd := req_kg * eff_price
	inventory[ck][gr] = maxf(0.0, avail - req_kg)
	total_sold_kg[ck] = float(total_sold_kg.get(ck, 0.0)) + req_kg
	cash_balance += gross_usd
	period_revenue += gross_usd
	lifetime_revenue += gross_usd
	if first_sale_sol < 0:
		first_sale_sol = current_sol

	# Goodwill reaction scaled by pricing band (and never penalizing targeted stipend contracts)
	var gw_delta := int(band_info["goodwill_delta"])
	if buyer_id != "galley" and gw_delta < 0:
		gw_delta = 1
	if gw_delta != 0:
		for cid in gw_targets:
			adjust_goodwill(cid, gw_delta)

	_record_ledger("sale", gross_usd, false, "Sold %.2f kg Grade %s %s to %s ($%.0f/kg)" % [req_kg, gr, ck, buyer_label, eff_price])
	_check_manifest_rebate_milestones()
	economy_changed.emit()
	return {
		"ok": true,
		"crop_id": ck,
		"grade": gr,
		"sold_kg": req_kg,
		"unit_price": eff_price,
		"revenue_usd": gross_usd,
		"band": String(band_info["band"]),
		"goodwill_delta": gw_delta,
		"buyer": buyer_label,
	}


func compost_grade_c(crop_id: String, kg: float = -1.0) -> Dictionary:
	var ck := crop_id.strip_edges().to_lower()
	if not inventory.has(ck):
		return {"ok": false, "error": "Unknown crop '%s'." % crop_id}
	var avail := float(inventory[ck].get("C", 0.0))
	var take_kg := avail if kg < 0.0 else minf(maxf(kg, 0.0), avail)
	if take_kg <= 0.0005:
		return {"ok": false, "error": "No Grade C %s biomass available for bio-recovery." % ck}
	var credit := take_kg * GRADE_C_COMPOST_CREDIT_PER_KG
	inventory[ck]["C"] = maxf(0.0, avail - take_kg)
	total_composted_kg += take_kg
	cash_balance += credit
	period_revenue += credit
	lifetime_revenue += credit
	unlocks["keiko_compost_credit"] = true
	unlocks["keiko_compost_unlocked"] = true
	adjust_goodwill("keiko", 3)
	_record_ledger("compost_credit", credit, false, "Keiko bio-recovery: %.2f kg Grade C %s -> reclaimed Hoagland salts" % [take_kg, ck])
	economy_changed.emit()
	return {
		"ok": true,
		"crop_id": ck,
		"composted_kg": take_kg,
		"credit_usd": credit,
	}


func _process_daily_standing_orders() -> void:
	# Automatic daily fulfillment for active crew standing orders from Grade A/B stock
	if bool(unlocks.get("samira_wellness_order", false)) and bool(unlocks.get("perchlorate_clearance_signed", false)):
		if float(inventory["lettuce"]["A"]) >= 0.25:
			sell_produce("lettuce", "A", minf(0.50, float(inventory["lettuce"]["A"])), "samira")
	if bool(unlocks.get("mateo_taco_tomatoes", false)):
		if float(inventory["tomato"]["A"]) >= 0.15:
			sell_produce("tomato", "A", minf(0.35, float(inventory["tomato"]["A"])), "mateo")
	if bool(unlocks.get("lukas_potato_reserve", false)):
		if float(inventory["potato"]["A"]) >= 0.25:
			sell_produce("potato", "A", minf(0.50, float(inventory["potato"]["A"])), "lukas")


# ==============================================================================
# EQUIPMENT & CONSUMABLES REQUISITION STORE
# ==============================================================================

func get_store_catalog() -> Array[Dictionary]:
	_sync_unlock_aliases()
	var items: Array[Dictionary] = []
	for raw: Dictionary in STORE_CATALOG:
		var item := raw.duplicate(true)
		var req_ul := String(item.get("requires_unlock", ""))
		var is_locked := req_ul != "" and not is_unlock_active(req_ul)
		item["locked"] = is_locked
		item["lock_reason"] = "" if not is_locked else "Requires Nadya's CNC 3-Tier fabrication unlock in H1 Shop."
		if String(item["id"]) == "rockwool_pack_30":
			var basalt_ready := is_unlock_active("tessa_leachate_certified")
			var plug_p := PLUG_COST_BASALT if basalt_ready else PLUG_COST_EARTH
			item["price"] = snappedf(plug_p * 30.0, 0.01)
			item["unit_plug_cost"] = plug_p
			item["source"] = "Martian Basalt Wool (Mei's Kiln)" if basalt_ready else "Earth Volumetric Freight"
		else:
			item["price"] = float(item["base_price"])
			item["source"] = "Nadya H1 CNC Shop" if String(item["id"]) == "hw_rack_3tier" else "Meridian Outpost Requisition"
		items.append(item)
	return items


func order_martian_basalt_plugs(pack_count: int = 1, sim_override: Object = null) -> Dictionary:
	## Order 30-packs of in-situ spun Martian Basalt Wool plugs from Mei's H3 Kiln Hall
	## at $6.46/plug ($193.80/pack vs $6,831/pack Earth freight). Available as soon as Mei's
	## kiln is funded; plugs used before Tessa certifies the leachate rinse carry +0.18 pH/sol drift.
	_sync_unlock_aliases()
	if not is_unlock_active("mei_kiln_funded"):
		return {"ok": false, "error": "Fund Mei's basalt-spinning kiln run in H3 B-03 first (after Kwame samples outcrop cores)."}
	var packs := maxi(1, pack_count)
	var plugs := packs * 30
	var total_cost := snappedf(float(plugs) * PLUG_COST_BASALT, 0.01)
	if cash_balance < total_cost:
		return {
			"ok": false,
			"error": "Insufficient operating cash ($%.0f available, need $%.2f)." % [cash_balance, total_cost],
			"total_cost": total_cost,
		}
	cash_balance -= total_cost
	period_consumables_cost += total_cost
	lifetime_expenses += total_cost
	var certified := is_unlock_active("tessa_leachate_certified")
	var sim := sim_override if sim_override != null else _get_sim()
	if sim != null and "basalt_wool_plugs" in sim:
		sim.set("basalt_wool_plugs", int(sim.get("basalt_wool_plugs")) + plugs)
		if "use_basalt_plugs" in sim:
			sim.set("use_basalt_plugs", true)
	var cert_tag := "Tessa-certified neutral" if certified else "raw unwashed (+0.18 pH/sol alkaline leachate until Tessa certifies)"
	_record_ledger("purchase", -total_cost, false, "Mei Kiln: %d Martian Basalt Wool plugs ($6.46/plug, %s)" % [plugs, cert_tag])
	_check_insolvency()
	economy_changed.emit()
	return {
		"ok": true,
		"packs": packs,
		"plugs_delivered": plugs,
		"unit_plug_cost": PLUG_COST_BASALT,
		"total_cost": total_cost,
		"certified": certified,
		"cash_balance": cash_balance,
		"note": "Delivered %d Martian Basalt Wool plugs ($%.2f total; %s)." % [plugs, total_cost, cert_tag],
	}


func buy_store_item(item_id: String, sim_override: Object = null) -> Dictionary:
	var catalog := get_store_catalog()
	var found: Dictionary = {}
	for it in catalog:
		if String(it["id"]) == item_id:
			found = it
			break
	if found.is_empty():
		return {"ok": false, "error": "Store item '%s' not found." % item_id}
	if bool(found.get("locked", false)):
		return {"ok": false, "error": String(found.get("lock_reason", "Item is locked."))}

	var price := float(found["price"])
	if cash_balance < price:
		return {
			"ok": false,
			"error": "Insufficient operating cash ($%.0f available, need $%.0f)." % [cash_balance, price],
			"price": price,
		}

	cash_balance -= price
	period_consumables_cost += price
	lifetime_expenses += price

	var sim := sim_override if sim_override != null else _get_sim()
	var note := "Purchased %s for $%.2f." % [String(found["name"]), price]
	match item_id:
		"rockwool_pack_30":
			var basalt_ready := is_unlock_active("tessa_leachate_certified")
			if sim != null:
				if basalt_ready and "basalt_wool_plugs" in sim:
					sim.set("basalt_wool_plugs", int(sim.get("basalt_wool_plugs")) + 30)
					if "use_basalt_plugs" in sim:
						sim.set("use_basalt_plugs", true)
				elif "earth_rockwool_plugs" in sim:
					sim.set("earth_rockwool_plugs", int(sim.get("earth_rockwool_plugs")) + 30)
				elif "sterile_rockwool_plugs" in sim:
					sim.set("sterile_rockwool_plugs", int(sim.get("sterile_rockwool_plugs")) + 30)
			note = "Delivered 30 sterile plugs ($%.2f/plug) to Prep Bench." % float(found.get("unit_plug_cost", PLUG_COST_EARTH))
		"jug_part_a", "jug_part_b", "jug_ph_down", "jug_ph_up":
			var jk := item_id.replace("jug_", "")
			if sim != null and "jugs" in sim:
				var jd: Dictionary = sim.get("jugs")
				if jd.has(jk):
					jd[jk]["remaining_ml"] = float(jd[jk].get("capacity_ml", 4000.0))
			note = "Refilled 4 L %s concentrate jug to 4,000 mL." % jk
		_:
			purchased_hardware[item_id] = int(purchased_hardware.get(item_id, 0)) + int(found.get("qty", 1))

	_record_ledger("purchase", -price, false, "Store: %s" % String(found["name"]))
	_check_insolvency()
	economy_changed.emit()
	return {
		"ok": true,
		"item_id": item_id,
		"price": price,
		"cash_balance": cash_balance,
		"note": note,
	}


# ==============================================================================
# WAVE 3 (SHIP-06, SOL 864) MANIFEST DISPLACEMENT TRACKER
# ==============================================================================

func _record_daily_manifest_harvest(sol_num: int, fresh_kg: float, dry_equiv_kg: float) -> void:
	total_displaced_kg += dry_equiv_kg
	var merged := false
	for entry: Dictionary in daily_harvest_history:
		if int(entry.get("sol", -1)) == sol_num:
			entry["kg"] = float(entry["kg"]) + fresh_kg
			entry["dry_equiv_kg"] = float(entry["dry_equiv_kg"]) + dry_equiv_kg
			merged = true
			break
	if not merged:
		daily_harvest_history.append({"sol": sol_num, "kg": fresh_kg, "dry_equiv_kg": dry_equiv_kg})
	# Keep rolling 90-sol window
	var pruned: Array[Dictionary] = []
	for entry: Dictionary in daily_harvest_history:
		if int(entry.get("sol", 0)) >= sol_num - 90:
			pruned.append(entry)
	daily_harvest_history = pruned
	_check_manifest_rebate_milestones()


func _check_manifest_rebate_milestones() -> void:
	for target_kg in REBATE_MILESTONE_TARGETS:
		var tk := str(target_kg)
		if not bool(rebate_milestones_paid.get(tk, false)) and total_displaced_kg >= float(target_kg):
			rebate_milestones_paid[tk] = true
			var tranche_kg := float(target_kg)
			if target_kg == 500:
				tranche_kg = 350.0
			elif target_kg == 1200:
				tranche_kg = 700.0
			var rebate_usd := tranche_kg * SHIP6_REBATE_PER_KG
			total_rebates_paid += rebate_usd
			cash_balance += rebate_usd
			period_revenue += rebate_usd
			lifetime_revenue += rebate_usd
			_record_ledger("ship6_rebate", rebate_usd, false, "Meridian Ship-06 Manifest Rebate (%d kg displaced milestone)" % target_kg)
			milestone_triggered.emit("SHIP6_REBATE_%d" % target_kg, {
				"target_kg": target_kg,
				"rebate_usd": rebate_usd,
				"total_displaced_kg": total_displaced_kg,
			})


func get_manifest_tracker() -> Dictionary:
	var window_kg := 0.0
	var window_dry := 0.0
	for entry: Dictionary in daily_harvest_history:
		if int(entry.get("sol", 0)) > current_sol - 60:
			window_kg += float(entry.get("kg", 0.0))
			window_dry += float(entry.get("dry_equiv_kg", 0.0))
	var rolling_span := float(clampi(current_sol, 1, 60))
	var milestones_out: Array[Dictionary] = []
	for t_kg in REBATE_MILESTONE_TARGETS:
		var paid := bool(rebate_milestones_paid.get(str(t_kg), false))
		milestones_out.append({
			"target_kg": t_kg,
			"paid": paid,
			"progress_frac": clampf(total_displaced_kg / float(t_kg), 0.0, 1.0),
		})
	return {
		"ship6_launch_sol": SHIP6_LAUNCH_SOL,
		"sols_until_ship6": maxi(0, SHIP6_LAUNCH_SOL - current_sol),
		"rolling_60sol_fresh_kg_per_sol": window_kg / rolling_span,
		"rolling_60sol_dry_kg_per_sol": window_dry / rolling_span,
		"total_displaced_kg": total_displaced_kg,
		"fairing_volume_freed_m3": total_displaced_kg / 306.0, # 306 kg/m3 NASA BVAD packed ration density
		"rebate_rate_per_kg": SHIP6_REBATE_PER_KG,
		"total_rebates_paid": total_rebates_paid,
		"milestones": milestones_out,
		"review_gates": [
			{"sol": 180, "label": "Sol 180 TIST Commissioning Audit", "passed": current_sol >= 180 and total_displaced_kg >= 5.0},
			{"sol": 360, "label": "Sol 360 Mid-Tour Scaling Review", "passed": current_sol >= 360 and total_displaced_kg >= 50.0},
			{"sol": 480, "label": "Sol 480 Ship-06 Manifest Freeze", "passed": current_sol >= 480 and total_displaced_kg >= 150.0},
		],
	}


# ==============================================================================
# LAB PC INBOX MESSAGE ENGINE (8 AUTHENTIC CANONICAL DISPATCHES)
# ==============================================================================

func _check_scheduled_inbox_messages(sol_num: int) -> void:
	if sol_num >= 1:
		_deliver_message_by_id("sol1_cal_tariff")
		_deliver_message_by_id("sol1_meridian_dare")
	if sol_num >= 2:
		_deliver_message_by_id("sol2_samira_clearance")
	if sol_num >= 3:
		_deliver_message_by_id("sol3_harlan_touchdown")
	if sol_num >= 5:
		_deliver_message_by_id("evt_rockwool_shock")


func _deliver_custom_message(
	msg_id: String,
	sender: String,
	sender_role: String,
	subject: String,
	body: String,
	choices: Array = [],
	meta: Dictionary = {}
) -> bool:
	if delivered_message_ids.has(msg_id):
		return false
	delivered_message_ids[msg_id] = true
	var entry := {
		"id": msg_id,
		"sol": current_sol,
		"sender": sender,
		"sender_role": sender_role,
		"subject": subject,
		"body": body,
		"read": false,
		"choices": choices,
		"chosen_id": "",
		"meta": meta,
	}
	messages.append(entry)
	inbox_message_received.emit(entry)
	economy_changed.emit()
	return true


func _deliver_message_by_id(msg_id: String) -> bool:
	if delivered_message_ids.has(msg_id):
		return false
	match msg_id:
		"sol1_cal_tariff":
			return _deliver_custom_message(
				msg_id,
				"Callum \"Cal\" MacLeod",
				"H1 B-01 Compact NOC · Power Lead",
				"Meter Live: $146.04 Fission vs. $106.63 Daytime ROSA",
				"Welcome to Arcadia Planitia, Texas. Your H2 Executive Suite breaker is hot.\n\n" +
				"Two numbers to memorize before you flip a single grow bar on: nighttime nuclear baseload bills at $146.04/kWh. Clear-sky Arcadia daylight (08:00–17:00 LMST) on ROSA solar surplus drops your tariff 26.7% to $106.63/kWh.\n\n" +
				"Drop by H1 B-01 NOC when you want the load schedule sheet. Leave LEDs burning over empty aluminum at midnight and I will pull your basement breaker myself."
			)
		"sol1_meridian_dare":
			return _deliver_custom_message(
				msg_id,
				"Meridian Site Services Billing",
				"Open-Book Outpost Accounting",
				"H2 Suite Lease Notice & $29,167/kg Shadow Benchmark",
				"Per TIST Tenant Agreement (Wave 2), your H2 Agronomy Suite pressurized lease ($11,161/sol), metered electricity, and DI water ($212.11/L) are covered under the TIST Commissioning Grant through Sol 60.\n\n" +
				"Your Lab PC Shadow P&L displays live unsubsidized costs in real time. At baseline 1-tier density with Earth-shipped plugs, local lettuce runs roughly $29,167/kg vs. our $7,027/kg commissary rations ($9,583/kg shadow cost). Beginning Sol 61, utility and lease billing converts to live cash deductions.\n\n" +
				"If you genuinely displace Earth ration mass on Wave 3 (Ship-06), Meridian pays $2,676/kg in verified manifest rebates."
			)
		"sol2_samira_clearance":
			return _deliver_custom_message(
				msg_id,
				"Dr. Samira Al-Mansoor",
				"H1 N-01 Trauma Medbay · Flight Surgeon",
				"Biosecurity Clearance & $6,500/kg Medical Wellness Stipend",
				"Four of us in Hab 1 have been eating irradiated foil pouches for 689 sols. Crew micronutrient and morale markers are holding, barely, and fresh greens would help immediately.\n\n" +
				"My medbay wellness budget can guarantee $6,500/kg on verified Grade A harvests as soon as Dr. Tessa Lindholm (H2 B-02) signs off your first baseline water and perchlorate clearance."
			)
		"sol3_harlan_touchdown":
			return _deliver_custom_message(
				msg_id,
				"Dr. Harlan Reeves (14m 18s Delay)",
				"TIST CEA Program Director · Lubbock, TX",
				"RE: Touchdown — Check Crate #3 Immediately",
				"Glad Ship-05 set down clean on Pad 2. Quick heads-up from Starbase manifest QA:\n\n" +
				"1) Your handheld EC/pH probe took a hard EDL solder jolt in transit — check it against your Prep Bench pH 7.00 / 4.01 buffers before trusting a single reading, and ask Ollie Halvorsen in H3 B-02 to check the cable shield.\n" +
				"2) Crate #3 shipped one 30-pack light on sterile rockwool, and Dr. Tessa Lindholm next door in H2 B-02 offered a free baseline ICP assay for her new neighbor.\n\n" +
				"Get dry seeds wet first. Everything else follows."
			)
		"evt_rockwool_shock":
			return _deliver_custom_message(
				msg_id,
				"Meridian Supply Requisition",
				"Starship Dimensional-Weight Notice",
				"Volumetric Freight Alert: $227.70 per Earth Rockwool Plug",
				"Heads-up on your consumables restock ledger: sterile Earth basalt rockwool packs weigh only 0.85 kg, but at 70 kg/m³ bulk density Starship volumetric tariff charges 1.79× dimensional weight — $227.70 per plug ($6,831 per 30-pack).\n\n" +
				"Tip: Reuse harvested plugs in your 121 °C benchtop Steam Autoclave ($36.66/plug, 87% survival), or talk to Dr. Kwame Mensah (H2 N-01) and Lin Mei-Hua (H3 Kiln Hall) about spinning rockwool locally from Martian basalt."
			)
		"evt_who_eats_first":
			return _deliver_custom_message(
				msg_id,
				"Dr. Elena Reyes & Dr. Samira Al-Mansoor",
				"Competing First-Harvest Requests",
				"Who Eats First? — First Fresh Mars Harvest Offers",
				"Word spread across all three habs that you weighed your first fresh Mars harvest. Two offers just hit your desk:\n\n" +
				"OPTION A — Dr. Elena Reyes (H3 Aegis Risk Study): Offers a $12,000/kg full research buyout to run a controlled salivary-cortisol baseline across Hab 3. Maximum cash ahead of the Sol 60 cliff.\n\n" +
				"OPTION B — Hab 1 Pioneer Dinner (Samira, Nadya, Cal, Mateo): Sell half the batch at cost ($4,500/kg) for Friday dinner in Hab 1's lounge — ending 689 sols of pouch food and breaking the Wave 1 / Wave 2 divide immediately (Nadya moves your brackets to the front of her CNC queue!).",
				[
					{"id": "elena_buyout", "label": "Accept Elena's $12,000/kg Aegis Study Buyout (+Cash)"},
					{"id": "h1_pioneer_dinner", "label": "Host Hab 1 Pioneer Dinner at $4,500/kg (+H1 Goodwill & CNC Priority)"},
				]
			)
		"evt_meridian_27_years":
			galley_pricing_unlocked = true
			return _deliver_custom_message(
				msg_id,
				"Meridian Commercial BizDev",
				"Earth HQ · Commercial Operations",
				"RE: H2 Hydroponics Output — 27 Goddamn Years",
				"Wow — our oxygen consumption rates and our commissary pouch sales both ticked down right after the Texas agronomist landed. Wonder what's going on over there?\n\n" +
				"Look, I'm not mad, I'm actually curious. Do you know how competent you have to be to make a Martian outpost break even? If growing salad locally beat Starship lift, we'd have built a greenhouse on Wave 0. We ran NASA BVAD and Ho et al. (2022) — payback was 27 goddamn years.\n\n" +
				"So go ahead: open galley pricing is now live on your Lab PC. Set your $/kg price, find out where the market clears, and let's see if your lettuce survives Month Two without TIST propping up your meter. Sincerely — good luck."
			)
		"evt_sol60_subsidy_ended":
			return _deliver_custom_message(
				msg_id,
				"Meridian Site Services Billing",
				"Sol 61 Live Operating Transition",
				"TIST Commissioning Grant Concluded — Live Billing Active",
				"Sol 60 has concluded. Your H2 Agronomy Suite pressurized lease, metered electricity ($146.04 fission / $106.63 daytime ROSA), and DI water ($212.11/L) now deduct live from your operating balance. Keep your account above -$100,000 to maintain Pad 1 tenure through Ship-06."
			)
	return false


func get_inbox_messages(newest_first: bool = true) -> Array[Dictionary]:
	if not newest_first:
		return messages.duplicate(true)
	var rev: Array[Dictionary] = []
	for i in range(messages.size() - 1, -1, -1):
		rev.append(messages[i].duplicate(true))
	return rev


func get_unread_count() -> int:
	var n := 0
	for m: Dictionary in messages:
		if not bool(m.get("read", false)):
			n += 1
	return n


func mark_read(msg_id: String) -> bool:
	for m: Dictionary in messages:
		if String(m.get("id", "")) == msg_id:
			if not bool(m.get("read", false)):
				m["read"] = true
				economy_changed.emit()
			return true
	return false


func resolve_choice(msg_id: String, choice_id: String) -> Dictionary:
	for m: Dictionary in messages:
		if String(m.get("id", "")) != msg_id:
			continue
		if String(m.get("chosen_id", "")) != "":
			return {"ok": false, "error": "Decision already resolved (%s)." % String(m["chosen_id"])}
		m["read"] = true
		if msg_id == "evt_who_eats_first":
			var batch_kg := maxf(0.50, float(inventory["lettuce"]["A"]) + float(inventory["lettuce"]["B"]))
			if choice_id == "elena_buyout":
				m["chosen_id"] = "elena_buyout"
				unlocks["who_eats_first_choice"] = "elena_buyout"
				unlocks["elena_cortisol_grant"] = true
				_last_elena_tranche_sol = current_sol
				var take_kg := minf(batch_kg, 1.2)
				var payout := take_kg * 12000.0
				_consume_edible_lettuce(take_kg)
				cash_balance += payout
				period_revenue += payout
				lifetime_revenue += payout
				if first_sale_sol < 0:
					first_sale_sol = current_sol
				adjust_goodwill("elena", 16)
				adjust_goodwill("nadya", -4)
				_record_ledger("contract", payout, false, "First Harvest: Dr. Elena Reyes $12,000/kg Aegis Study Buyout")
				economy_changed.emit()
				return {"ok": true, "choice_id": choice_id, "payout_usd": payout, "note": "Elena wired $%.0f for the Aegis cortisol study. Hab 1 pioneers noticed, though." % payout}
			elif choice_id == "h1_pioneer_dinner":
				m["chosen_id"] = "h1_pioneer_dinner"
				unlocks["who_eats_first_choice"] = "h1_pioneer_dinner"
				var take_kg := minf(batch_kg, 1.2)
				var payout := take_kg * 4500.0
				_consume_edible_lettuce(take_kg)
				cash_balance += payout
				period_revenue += payout
				lifetime_revenue += payout
				if first_sale_sol < 0:
					first_sale_sol = current_sol
				# Massive Hab 1 goodwill boost + Nadya shop queue priority!
				for h1_id in ["nadya", "cal", "mateo", "samira"]:
					adjust_goodwill(h1_id, 18)
				adjust_goodwill("elena", 2)
				_record_ledger("sale", payout, false, "First Harvest: Hab 1 Pioneer Dinner ($4,500/kg solidarity price)")
				economy_changed.emit()
				return {"ok": true, "choice_id": choice_id, "payout_usd": payout, "note": "Hab 1 broke 689 sols of pouch food ($%.0f). Nadya moved your brackets to the front of her CNC queue!" % payout}
			return {"ok": false, "error": "Unknown choice '%s' for evt_who_eats_first." % choice_id}
		m["chosen_id"] = choice_id
		economy_changed.emit()
		return {"ok": true, "choice_id": choice_id}
	return {"ok": false, "error": "Message '%s' not found." % msg_id}


func _consume_edible_lettuce(kg: float) -> void:
	var rem := kg
	var take_a := minf(rem, float(inventory["lettuce"]["A"]))
	inventory["lettuce"]["A"] = maxf(0.0, float(inventory["lettuce"]["A"]) - take_a)
	rem -= take_a
	if rem > 0.0:
		var take_b := minf(rem, float(inventory["lettuce"]["B"]))
		inventory["lettuce"]["B"] = maxf(0.0, float(inventory["lettuce"]["B"]) - take_b)
	total_sold_kg["lettuce"] = float(total_sold_kg.get("lettuce", 0.0)) + kg


# ==============================================================================
# 11-CREW GOODWILL, CONTEXT DIALOGUE & FAVOR QUEST STATE MACHINE
# ==============================================================================

func adjust_goodwill(npc_id: String, delta: int) -> int:
	if not crew_state.has(npc_id):
		return 0
	var c: Dictionary = crew_state[npc_id]
	var prev := int(c["goodwill"])
	var next := clampi(prev + delta, 0, 100)
	c["goodwill"] = next
	if next != prev:
		crew_goodwill_changed.emit(npc_id, next)
	return next


func get_all_crew_status() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for cid: String in CREW_ROSTER_META:
		if crew_state.has(cid):
			out.append((crew_state[cid] as Dictionary).duplicate(true))
	return out


func get_npc_interaction(npc_id: String) -> Dictionary:
	## Returns context-reactive greeting, goodwill status, and currently available playable actions
	## for any of the 11 crew members (used directly by Stage 2's clickable NPC dialogue panel!).
	var id := npc_id.strip_edges().to_lower()
	if not crew_state.has(id):
		return {"ok": false, "error": "Unknown crew member '%s'." % npc_id}
	var c: Dictionary = crew_state[id]
	c["met"] = true
	var gw := int(c["goodwill"])
	var band := String(get_pricing_band_info("lettuce")["band"])
	var greeting := _build_npc_greeting(id, gw, band)
	var actions := _build_npc_actions(id, gw)
	return {
		"ok": true,
		"npc_id": id,
		"name": String(c["name"]),
		"hab": String(c["hab"]),
		"bay": String(c["bay"]),
		"role": String(c["role"]),
		"goodwill": gw,
		"greeting": greeting,
		"actions": actions,
		"favors_completed": (c.get("favors_completed", []) as Array).duplicate(),
	}


func _build_npc_greeting(id: String, gw: int, lettuce_band: String) -> String:
	var sim := _get_sim()
	var sprout_done := _first_sprout_seen or (sim != null and "first_mars_sprout_logged" in sim and bool(sim.get("first_mars_sprout_logged")))
	var fed_h1 := String(unlocks.get("who_eats_first_choice", "")) == "h1_pioneer_dinner"

	if lettuce_band == "overpriced" and galley_pricing_unlocked:
		match id:
			"nadya":
				return "At those galley prices I'll eat Meridian's foil kale and bill you full $11,898/hr shop rates, Texas."
			"cal":
				return "You're charging more than Meridian's break-even pouch food while running on my reactors. Bold strategy."
			_:
				return "Fresh greens are great, but the crew noticed your galley price is steeper than Meridian's commissary."

	match id:
		"nadya":
			if bool(unlocks["vertical_brackets_unlocked"]):
				return "Fixed-height 3-tier brackets are bolted and squared. That cuts your H2 lease drag by 35%. Keep the salad coming."
			if fed_h1:
				return "Best Friday dinner in 689 sols, Texas. You earned front-of-line priority in my CNC shop."
			if sprout_done:
				return "Okay, Texas. One leaf on Mars. Let's see if it survives Month One without blowing my reactor margin."
			return "Don't lean on the lathe. If your Texas salad burns more power than it saves on Ship-06, I'm welding your breaker shut."
		"cal":
			if bool(unlocks["rosa_tou_sheet"]):
				return "Run your LED photoperiod inside 08:00–17:00 LMST clear-sky ROSA surplus and you stay on $106.63/kWh. Don't waste fission at midnight."
			if sprout_done:
				return "Heard something green popped up downstairs. Keep it on daytime ROSA surplus so it doesn't eat my BESS reserve."
			return "You've got a live meter downstairs: $146.04/kWh on nuclear baseload, $106.63/kWh on daytime ROSA solar. Want the load sheet?"
		"mateo":
			if bool(unlocks["mateo_taco_tomatoes"]):
				return "H2 CHX is returning 95% of your plant transpiration straight back to the loop. Bring me ripe cherry tomatoes for Tuesday tacos."
			if dumps_count > 0:
				return "My flowmeter just logged a sump dump down the grey drain — $212.11 a liter plus your salts. Talk to Ollie before dumping another tank."
			return "Keep H2 humidity clean and my CHX loop credits 95% of your transpiration water back. Just don't dump a fouled 30 L sump."
		"samira":
			if bool(unlocks["samira_wellness_order"]):
				return "Clinical wellness standing order is active at $6,500/kg for clean Grade A greens. H1's crew morale metrics jumped overnight."
			if bool(unlocks["perchlorate_clearance_signed"]):
				return "Tessa signed off your baseline perchlorate clearance! Ready to activate the medbay's $6,500/kg fresh produce stipend?"
			return "689 sols of pouch rations wear down even tough pioneers. Have Tessa sign your baseline water assay so I can clear medbay funds."
		"keiko":
			if bool(unlocks["keiko_compost_credit"]):
				return "My anaerobic digester loves your pruned roots and Grade C leaves — mineral-tea salt recovery is already trimming your Hoagland burn."
			if sprout_done:
				return "I still can't get over that first green sprout in H2. Whenever you have dead stems or Grade C trim, bring it here instead of trash."
			return "Don't trash culled biomass! My DMM bioreactor turns Grade C trim and dead roots into reclaimed Hoagland salts ($850/kg credit)."
		"tessa":
			if bool(unlocks["basalt_wool_unlocked"]):
				return "Batch #2 basalt leachate passed ICP-OES clean — zero perchlorate, minimal alkaline drift. $6.46 plugs on Mars!"
			if bool(unlocks["basalt_batch1_funded"]) and not bool(unlocks["basalt_batch1_assayed"]):
				return "Mei dropped off Basalt Wool Batch #1. Let me run an ICP-OES leachate check — I bet raw CaO/FeO is spiking pH."
			if sprout_done:
				return "Historic germination right next door! Let me know when you need a baseline water assay or perchlorate clearance for Samira."
			return "Harlan emailed about your EDL-drifted probe. Neighbors get their first 50 mL ICP-OES water check free."
		"kwame":
			if bool(unlocks["basalt_wool_unlocked"]):
				return "High-plagioclase Arcadia basalt turned into $6.46 hydroponic wool! Beats paying $227.70 to ship Earth air."
			if bool(unlocks["basalt_sourcing_started"]):
				return "Core samples from the north ridge are already stacked outside Mei's kiln in H3 B-03. Go fund her daytime kiln run!"
			return "You're paying $227.70 per rockwool plug on a planet made of basalt?! Say the word and I'll pull high-plagioclase core feedstock for Mei."
		"elena":
			if bool(unlocks["elena_cortisol_grant"]):
				return "Aegis Space Risk loves the biophilia data — $4,000 research tranches clear every 10 sols while your bays stay active."
			if sprout_done:
				return "Crew cortisol dipped measurably the afternoon that first sprout broke surface. Want to partner on an Aegis research retainer?"
			return "I run the Aegis Space Risk human-factors study in H3. Fresh local produce isn't luxury — it's measurable error reduction."
		"lukas":
			if bool(unlocks["lukas_potato_reserve"]):
				return "48-hour SPE and dust-opacity alerts are piped straight to your Lab PC. Save your first Norland potatoes for H3!"
			return "I track orbital dust opacity (tau) and solar particle events. When dust hits ROSA output, you'll want warning — and I'll buy your potatoes."
		"mei":
			if bool(unlocks["basalt_wool_unlocked"]):
				return "Crucible spinner is dialed in! Every 30-pack of sterile Martian Basalt Wool in your store is now $193.80 ($6.46/plug)."
			if bool(unlocks["basalt_batch1_assayed"]):
				return "Tessa's ICP scan nailed the CaO flux ratio. Fund $1,200 of daytime ROSA kiln power and I'll spin certified Batch #2 wool!"
			if bool(unlocks["basalt_batch1_funded"]):
				return "Batch #1 spun clean, but take a swatch to Tessa in H2 B-02 for ICP leachate testing before putting live roots in it."
			if bool(unlocks["basalt_sourcing_started"]):
				return "Kwame delivered prime high-plagioclase basalt! Cover $1,500 of daytime ROSA kiln electricity and I'll fire up the 1,350 °C spinner."
			return "Need spun Martian basalt wool? Have Kwame in H2 N-01 pull low-iron plagioclase feedstock first, then bring it to my kiln."
		"ollie":
			if bool(unlocks["doser_v2_firmware"]):
				return "Phase-Aware Doser v2.0 firmware is live — zero-dump balance protection active. Ping me if any probe cable acts up."
			if bool(unlocks["probe_cable_fixed"]):
				return "Your probe harness solder joint is rock solid now. Build some goodwill (%d/60) and I'll flash Phase-Aware Doser v2.0 firmware." % gw
			return "Harlan warned me Ship-05's landing rattled your handheld probe shield. Hand it here — five-minute micro-solder fix, zero charge."
	return "Good to see you in the hab."


func _build_npc_actions(id: String, gw: int) -> Array[Dictionary]:
	var actions: Array[Dictionary] = []
	match id:
		"ollie":
			if not bool(unlocks["probe_cable_fixed"]):
				actions.append({"id": "fix_probe_cable", "label": "Solder EDL-Damaged Probe Cable (Free)", "cost_usd": 0.0, "available": true, "reason": ""})
			if not bool(unlocks["doser_v2_firmware"]):
				var ok_gw := gw >= 60
				actions.append({"id": "flash_doser_v2", "label": "Flash Phase-Aware Doser v2.0 Firmware", "cost_usd": 0.0, "available": ok_gw, "reason": "" if ok_gw else "Requires Ollie goodwill at least 60 (current %d)." % gw})
		"tessa":
			if not bool(unlocks["free_baseline_assay_used"]):
				actions.append({"id": "free_baseline_assay", "label": "Run Free Neighbor Baseline ICP Water Assay", "cost_usd": 0.0, "available": true, "reason": ""})
			if not bool(unlocks["perchlorate_clearance_signed"]):
				actions.append({"id": "sign_perchlorate_clearance", "label": "Certify Perchlorate Clearance (Unlocks Samira $6,500/kg)", "cost_usd": 0.0, "available": true, "reason": ""})
			if bool(unlocks["basalt_batch1_funded"]) and not bool(unlocks["basalt_batch1_assayed"]):
				actions.append({"id": "assay_basalt_batch1", "label": "Assay Mei's Basalt Wool Batch #1 (CaO/FeO Leachate)", "cost_usd": 0.0, "available": true, "reason": ""})
			if is_unlock_active("mei_kiln_funded") and not is_unlock_active("tessa_leachate_certified"):
				actions.append({"id": "certify_basalt_leachate", "label": "Certify Basalt Acid-Rinse Protocol (Zero pH Drift)", "cost_usd": 0.0, "available": true, "reason": ""})
		"kwame":
			if not bool(unlocks["basalt_sourcing_started"]):
				actions.append({"id": "start_basalt_sourcing", "label": "Source High-Plagioclase Basalt Cores for Mei's Kiln", "cost_usd": 0.0, "available": true, "reason": ""})
		"mei":
			if bool(unlocks["basalt_sourcing_started"]) and not bool(unlocks["basalt_batch1_funded"]):
				actions.append({"id": "fund_kiln_batch1", "label": "Fund Daytime Kiln Power — Basalt Batch #1 ($1,500)", "cost_usd": 1500.0, "available": cash_balance >= 1500.0, "reason": "" if cash_balance >= 1500.0 else "Requires $1,500 operating cash."})
			elif bool(unlocks["basalt_batch1_assayed"]) and not bool(unlocks["basalt_wool_unlocked"]):
				actions.append({"id": "fund_kiln_batch2", "label": "Fund Kiln Batch #2 — Unlock $6.46/plug Basalt Wool ($1,200)", "cost_usd": 1200.0, "available": cash_balance >= 1200.0, "reason": "" if cash_balance >= 1200.0 else "Requires $1,200 operating cash."})
		"nadya":
			if not bool(unlocks["transit_bracket_repaired"]):
				actions.append({"id": "repair_transit_bracket", "label": "Repair Ship-05 Transit Rack Bracket", "cost_usd": 0.0, "available": true, "reason": ""})
			if not bool(unlocks["vertical_brackets_unlocked"]):
				var ok_n := gw >= 65
				actions.append({"id": "unlock_vertical_brackets", "label": "Fabricate 3-Tier Vertical LED Brackets (-35% Lease/kg)", "cost_usd": 0.0, "available": ok_n, "reason": "" if ok_n else "Requires Nadya goodwill at least 65 (current %d)." % gw})
		"cal":
			if not bool(unlocks["rosa_tou_sheet"]):
				actions.append({"id": "get_rosa_tou_sheet", "label": "Get Daytime ROSA TOU Schedule Sheet ($106.63/kWh)", "cost_usd": 0.0, "available": true, "reason": ""})
		"keiko":
			if not is_unlock_active("keiko_compost_unlocked"):
				actions.append({"id": "unlock_compost_tea", "label": "Activate Keiko's Compost Mineral-Tea Digester", "cost_usd": 0.0, "available": true, "reason": ""})
			var grade_c_kg := float(inventory["lettuce"]["C"]) + float(inventory["tomato"]["C"]) + float(inventory["potato"]["C"])
			actions.append({"id": "deliver_compost", "label": "Deliver Grade C Biomass for Salt Recovery ($850/kg)", "cost_usd": 0.0, "available": grade_c_kg > 0.001, "reason": "" if grade_c_kg > 0.001 else "No Grade C biomass in storage."})
		"samira":
			if not bool(unlocks["samira_wellness_order"]):
				var ok_s := bool(unlocks["perchlorate_clearance_signed"])
				actions.append({"id": "samira_wellness_order", "label": "Activate $6,500/kg Medbay Wellness Standing Order", "cost_usd": 0.0, "available": ok_s, "reason": "" if ok_s else "Requires Tessa's perchlorate clearance first."})
		"elena":
			if not bool(unlocks["elena_cortisol_grant"]):
				actions.append({"id": "elena_cortisol_grant", "label": "Sign Aegis Biophilia Study ($4,000 / 10 Sols)", "cost_usd": 0.0, "available": true, "reason": ""})
		"mateo":
			if not bool(unlocks["mateo_taco_tomatoes"]):
				actions.append({"id": "mateo_taco_tomatoes", "label": "Accept Standing Cherry Tomato Galley Order", "cost_usd": 0.0, "available": true, "reason": ""})
		"lukas":
			if not bool(unlocks["lukas_potato_reserve"]):
				actions.append({"id": "lukas_potato_reserve", "label": "Subscribe to 48-hr SPE Alerts & Potato Standing Order", "cost_usd": 0.0, "available": true, "reason": ""})
	return actions


func execute_npc_action(npc_id: String, action_id: String, sim_override: Object = null) -> Dictionary:
	var id := npc_id.strip_edges().to_lower()
	if not crew_state.has(id):
		return {"ok": false, "error": "Unknown crew member '%s'." % npc_id}
	var c: Dictionary = crew_state[id]
	c["met"] = true
	var sim := sim_override if sim_override != null else _get_sim()
	var gw := int(c["goodwill"])

	match action_id:
		"fix_probe_cable":
			if id != "ollie" or bool(unlocks["probe_cable_fixed"]):
				return {"ok": false, "error": "Probe cable already repaired."}
			unlocks["probe_cable_fixed"] = true
			if sim != null and sim.has_method("calibrate_handheld_probe"):
				sim.call("calibrate_handheld_probe")
			adjust_goodwill("ollie", 10)
			_mark_favor_done("ollie", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Ollie resoldered the EDL-jolted probe shield and zeroed transit pH drift! (+10 Ollie goodwill)"}

		"flash_doser_v2":
			if id != "ollie" or is_unlock_active("ollie_doser_v2_unlocked"):
				return {"ok": false, "error": "Doser v2.0 firmware already installed."}
			if gw < 60:
				return {"ok": false, "error": "Requires Ollie goodwill at least 60 (current %d)." % gw}
			set_unlock("ollie_doser_v2_unlocked", true)
			adjust_goodwill("ollie", 8)
			_mark_favor_done("ollie", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Phase-Aware Doser v2.0 firmware flashed! Auto-enforces gypsum mixing cooldown & adapts EC/A:B by crop stage."}

		"free_baseline_assay":
			if id != "tessa" or bool(unlocks["free_baseline_assay_used"]):
				return {"ok": false, "error": "Free neighbor baseline assay already completed."}
			unlocks["free_baseline_assay_used"] = true
			adjust_goodwill("tessa", 8)
			_mark_favor_done("tessa", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Tessa ran a free 7-ion ICP-OES baseline check on your H2 reclaimed utility tap — clean DI baseline confirmed."}

		"sign_perchlorate_clearance":
			if id != "tessa" or bool(unlocks["perchlorate_clearance_signed"]):
				return {"ok": false, "error": "Perchlorate clearance already signed."}
			unlocks["perchlorate_clearance_signed"] = true
			adjust_goodwill("tessa", 6)
			adjust_goodwill("samira", 6)
			_mark_favor_done("tessa", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Tessa signed off your H2 perchlorate-free clearance! Samira's $6,500/kg medbay wellness stipend is now eligible."}

		"start_basalt_sourcing":
			if id != "kwame" or is_unlock_active("kwame_outcrop_sampled"):
				return {"ok": false, "error": "Basalt sourcing already started."}
			set_unlock("kwame_outcrop_sampled", true)
			adjust_goodwill("kwame", 10)
			adjust_goodwill("mei", 5)
			_mark_favor_done("kwame", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Kwame delivered high-plagioclase Arcadia basalt cores to Mei's H3 Kiln Hall! Visit Mei to fund Batch #1."}

		"fund_kiln_batch1":
			if id != "mei" or not is_unlock_active("kwame_outcrop_sampled") or is_unlock_active("mei_kiln_funded"):
				return {"ok": false, "error": "Batch #1 requires Kwame's basalt cores and cannot be funded twice."}
			var kiln_cost1 := snappedf(BASALT_BATCH1_KWH * POWER_ROSA_TOU_RATE, 0.01) # Exact $1,500.00 (14.07 kWh @ $106.63/kWh)
			if cash_balance < kiln_cost1:
				return {"ok": false, "error": "Need $%.0f operating cash for daytime ROSA kiln electricity (%.1f kWh)." % [kiln_cost1, BASALT_BATCH1_KWH]}
			cash_balance -= kiln_cost1
			period_consumables_cost += kiln_cost1
			lifetime_expenses += kiln_cost1
			power_kwh_rosa += BASALT_BATCH1_KWH
			set_unlock("mei_kiln_funded", true)
			adjust_goodwill("mei", 8)
			_mark_favor_done("mei", action_id)
			_record_ledger("rd_funding", -kiln_cost1, false, "Mei Kiln Hall — Basalt Batch #1 (%.1f kWh daytime ROSA @ $106.63/kWh)" % BASALT_BATCH1_KWH)
			economy_changed.emit()
			return {"ok": true, "kiln_kwh": BASALT_BATCH1_KWH, "cost_usd": kiln_cost1, "note": "Mei spun Basalt Wool Batch #1 (%.1f kWh @ $106.63/kWh = $%.0f)! Bring a sample to Dr. Tessa Lindholm (H2 B-02) to certify leachate rinse." % [BASALT_BATCH1_KWH, kiln_cost1]}

		"assay_basalt_batch1":
			if id != "tessa" or not is_unlock_active("mei_kiln_funded") or bool(unlocks["basalt_batch1_assayed"]):
				return {"ok": false, "error": "Requires Mei's Basalt Batch #1 sample first."}
			unlocks["basalt_batch1_assayed"] = true
			adjust_goodwill("tessa", 8)
			adjust_goodwill("mei", 6)
			_mark_favor_done("tessa", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Tessa diagnosed a +0.18 pH/sol CaO/FeO alkaline leachate drift in raw Batch #1 and drafted the acid-rinse & flux correction protocol!"}

		"certify_basalt_leachate":
			if id != "tessa" or not is_unlock_active("mei_kiln_funded") or is_unlock_active("tessa_leachate_certified"):
				return {"ok": false, "error": "Requires Mei's basalt kiln batch first, or leachate rinse is already certified."}
			unlocks["basalt_batch1_assayed"] = true
			set_unlock("tessa_leachate_certified", true)
			adjust_goodwill("tessa", 10)
			adjust_goodwill("mei", 8)
			adjust_goodwill("kwame", 6)
			_mark_favor_done("tessa", action_id)
			milestone_triggered.emit("BASALT_WOOL_UNLOCKED", {"plug_cost": PLUG_COST_BASALT})
			economy_changed.emit()
			return {"ok": true, "note": "Tessa certified the Martian Basalt Wool acid-rinse leachate protocol! Zero alkaline drift — $6.46/plug certified."}

		"fund_kiln_batch2":
			if id != "mei" or not bool(unlocks["basalt_batch1_assayed"]) or is_unlock_active("tessa_leachate_certified"):
				return {"ok": false, "error": "Requires Tessa's Batch #1 leachate diagnosis first."}
			var kiln_cost2 := snappedf(BASALT_BATCH2_KWH * POWER_ROSA_TOU_RATE, 0.01) # Exact $1,200.00 (11.25 kWh @ $106.63/kWh)
			if cash_balance < kiln_cost2:
				return {"ok": false, "error": "Need $%.0f operating cash for Batch #2 kiln electricity (%.1f kWh)." % [kiln_cost2, BASALT_BATCH2_KWH]}
			cash_balance -= kiln_cost2
			period_consumables_cost += kiln_cost2
			lifetime_expenses += kiln_cost2
			power_kwh_rosa += BASALT_BATCH2_KWH
			set_unlock("tessa_leachate_certified", true)
			adjust_goodwill("mei", 12)
			adjust_goodwill("kwame", 10)
			adjust_goodwill("tessa", 8)
			_mark_favor_done("mei", action_id)
			_record_ledger("rd_funding", -kiln_cost2, false, "Mei Kiln Hall — Certified Martian Basalt Wool Batch #2 (%.1f kWh ROSA)" % BASALT_BATCH2_KWH)
			milestone_triggered.emit("BASALT_WOOL_UNLOCKED", {"plug_cost": PLUG_COST_BASALT})
			economy_changed.emit()
			return {"ok": true, "kiln_kwh": BASALT_BATCH2_KWH, "cost_usd": kiln_cost2, "note": "BREAKTHROUGH! Martian Basalt Wool certified at $6.46/plug (-97.2% vs. $227.70 Earth freight)!"}

		"repair_transit_bracket":
			if id != "nadya" or bool(unlocks["transit_bracket_repaired"]):
				return {"ok": false, "error": "Transit rack bracket already repaired."}
			unlocks["transit_bracket_repaired"] = true
			adjust_goodwill("nadya", 8)
			_mark_favor_done("nadya", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Nadya machined a replacement bracket for your Ship-05 rack frame. (+8 Nadya goodwill)"}

		"unlock_vertical_brackets":
			if id != "nadya" or is_unlock_active("nadya_3tier_unlocked"):
				return {"ok": false, "error": "Vertical LED brackets already unlocked."}
			if gw < 65:
				return {"ok": false, "error": "Requires Nadya goodwill at least 65 (current %d)." % gw}
			set_unlock("nadya_3tier_unlocked", true)
			adjust_goodwill("nadya", 10)
			_mark_favor_done("nadya", action_id)
			milestone_triggered.emit("VERTICAL_BRACKETS_UNLOCKED", {"lease_discount": 0.35})
			economy_changed.emit()
			return {"ok": true, "note": "Nadya waived CNC labor and unlocked the 3-Tier Fixed-LED Stacked NFT Rack (45 sites, -35% suite lease overhead)!"}

		"get_rosa_tou_sheet":
			if id != "cal" or is_unlock_active("cal_tou_unlocked"):
				return {"ok": false, "error": "ROSA TOU schedule sheet already unlocked."}
			set_unlock("cal_tou_unlocked", true)
			adjust_goodwill("cal", 8)
			_mark_favor_done("cal", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Cal uploaded the Daytime ROSA TOU schedule (08:00–17:00 LMST, $106.63/kWh) to your Lab PC!"}

		"unlock_compost_tea":
			if id != "keiko" or is_unlock_active("keiko_compost_unlocked"):
				return {"ok": false, "error": "Keiko's Compost Mineral-Tea digester is already active."}
			set_unlock("keiko_compost_unlocked", true)
			adjust_goodwill("keiko", 10)
			_mark_favor_done("keiko", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Keiko connected your H2 waste bin to her B-01 digester! Compost harvest waste, brew Mineral Tea, and dose N/P/K/Ca/Mg back into sumps."}

		"deliver_compost":
			if id != "keiko":
				return {"ok": false, "error": "Compost delivery is handled by Dr. Keiko Takahashi."}
			var total_credit := 0.0
			var total_kg := 0.0
			for ck in ["lettuce", "tomato", "potato"]:
				if float(inventory[ck]["C"]) > 0.0005:
					var res := compost_grade_c(ck, -1.0)
					if bool(res.get("ok", false)):
						total_credit += float(res["credit_usd"])
						total_kg += float(res["composted_kg"])
			if total_kg <= 0.0005:
				return {"ok": false, "error": "No Grade C biomass available in storage."}
			_mark_favor_done("keiko", action_id)
			return {"ok": true, "credit_usd": total_credit, "composted_kg": total_kg, "note": "Keiko recovered $%.0f in Hoagland salts from %.2f kg Grade C biomass!" % [total_credit, total_kg]}

		"samira_wellness_order":
			if id != "samira" or bool(unlocks["samira_wellness_order"]):
				return {"ok": false, "error": "Medbay wellness standing order already active."}
			if not bool(unlocks["perchlorate_clearance_signed"]):
				return {"ok": false, "error": "Requires Tessa's perchlorate clearance first."}
			unlocks["samira_wellness_order"] = true
			adjust_goodwill("samira", 10)
			_mark_favor_done("samira", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Samira's $6,500/kg Medbay Wellness standing order is now active!"}

		"elena_cortisol_grant":
			if id != "elena" or bool(unlocks["elena_cortisol_grant"]):
				return {"ok": false, "error": "Aegis biophilia study already active."}
			unlocks["elena_cortisol_grant"] = true
			_last_elena_tranche_sol = current_sol
			adjust_goodwill("elena", 8)
			_mark_favor_done("elena", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Signed Aegis Biophilia Study — pays $4,000 every 10 sols while your bays remain active."}

		"mateo_taco_tomatoes":
			if id != "mateo" or bool(unlocks["mateo_taco_tomatoes"]):
				return {"ok": false, "error": "Mateo's tomato standing order already active."}
			unlocks["mateo_taco_tomatoes"] = true
			adjust_goodwill("mateo", 8)
			_mark_favor_done("mateo", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Mateo's standing cherry tomato galley order is now active!"}

		"lukas_potato_reserve":
			if id != "lukas" or bool(unlocks["lukas_potato_reserve"]):
				return {"ok": false, "error": "Lukas's potato order & SPE alert subscription already active."}
			unlocks["lukas_potato_reserve"] = true
			adjust_goodwill("lukas", 10)
			_mark_favor_done("lukas", action_id)
			economy_changed.emit()
			return {"ok": true, "note": "Subscribed to Lukas's 48-hour SPE storm & dust-tau alerts + Norland potato standing order!"}

	return {"ok": false, "error": "Unknown action '%s' for %s." % [action_id, id]}


func _mark_favor_done(npc_id: String, action_id: String) -> void:
	if not crew_state.has(npc_id):
		return
	var arr: Array = crew_state[npc_id].get("favors_completed", [])
	if not arr.has(action_id):
		arr.append(action_id)
	crew_state[npc_id]["favors_completed"] = arr


# ==============================================================================
# DASHBOARD SUMMARY & LOSSLESS JSON SERIALIZATION
# ==============================================================================

func get_financial_summary(sim_override: Object = null) -> Dictionary:
	return {
		"enabled": enabled,
		"current_sol": current_sol,
		"cash_balance": cash_balance,
		"subsidy_active": is_subsidy_active(),
		"subsidy_cutoff_sol": SUBSIDY_CUTOFF_SOL,
		"subsidy_banner": "COVERED BY TIST COMMISSIONING GRANT (SOLS 1–60)" if is_subsidy_active() else "LIVE MERIDIAN OPERATING BILLING ACTIVE",
		"shadow_billed_total": shadow_billed_total,
		"period_power_cost": period_power_cost,
		"period_water_cost": period_water_cost,
		"period_lease_cost": period_lease_cost,
		"period_consumables_cost": period_consumables_cost,
		"period_dumped_cost": period_dumped_cost,
		"period_revenue": period_revenue,
		"lifetime_revenue": lifetime_revenue,
		"lifetime_expenses": lifetime_expenses,
		"power_kwh_fission": power_kwh_fission,
		"power_kwh_rosa": power_kwh_rosa,
		"water_di_drawn_l": water_di_drawn_l,
		"water_dumped_l": water_dumped_l,
		"water_transpired_credited_l": water_transpired_credited_l,
		"insolvency_warning_active": insolvency_warning_active,
		"unread_inbox": get_unread_count(),
		"galley_pricing_unlocked": galley_pricing_unlocked,
		"weather": get_weather_state(),
		"airlock_cycles_billed": airlock_cycles_billed,
		"total_airlock_gas_cost": total_airlock_gas_cost,
		"ship6_freeze_evaluated": ship6_freeze_evaluated,
		"ship6_freeze_result": ship6_freeze_result.duplicate(true),
		"edl_transit_damage": get_edl_transit_damage_report(),
		"first_sprout_recorded": first_sprout_recorded,
		"first_sprout_sol": first_sprout_sol,
		"first_sprout_crop": first_sprout_crop,
		"first_sprout_container": first_sprout_container,
		"ship06_manifest": get_ship06_manifest_summary(),
		"synodic_calendar": get_synodic_calendar_state(),
		"crew_produce_requests": get_crew_produce_requests(),
		"h2_whiteboard_note": h2_whiteboard_note,
		"arrival_shuttle_completed": arrival_shuttle_completed,
		"arrival_orientation_completed": arrival_orientation_completed,
		"cogs": get_projected_cogs_breakdown(sim_override),
		"manifest": get_manifest_tracker(),
	}


func serialize_state() -> Dictionary:
	_sync_unlock_aliases()
	return {
		"enabled": enabled,
		"current_sol": current_sol,
		"last_processed_sol": last_processed_sol,
		"cash_balance": cash_balance,
		"shadow_billed_total": shadow_billed_total,
		"period_power_cost": period_power_cost,
		"period_water_cost": period_water_cost,
		"period_lease_cost": period_lease_cost,
		"period_consumables_cost": period_consumables_cost,
		"period_dumped_cost": period_dumped_cost,
		"period_revenue": period_revenue,
		"lifetime_revenue": lifetime_revenue,
		"lifetime_expenses": lifetime_expenses,
		"insolvency_warning_active": insolvency_warning_active,
		"power_kwh_fission": power_kwh_fission,
		"power_kwh_rosa": power_kwh_rosa,
		"water_di_drawn_l": water_di_drawn_l,
		"water_dumped_l": water_dumped_l,
		"water_transpired_credited_l": water_transpired_credited_l,
		"dumps_count": dumps_count,
		"crop_prices": crop_prices.duplicate(true),
		"galley_pricing_unlocked": galley_pricing_unlocked,
		"inventory": inventory.duplicate(true),
		"total_harvested_kg": total_harvested_kg.duplicate(true),
		"total_sold_kg": total_sold_kg.duplicate(true),
		"total_composted_kg": total_composted_kg,
		"harvest_count_by_grade": harvest_count_by_grade.duplicate(true),
		"first_sale_sol": first_sale_sol,
		"daily_harvest_history": daily_harvest_history.duplicate(true),
		"rebate_milestones_paid": rebate_milestones_paid.duplicate(true),
		"total_displaced_kg": total_displaced_kg,
		"total_rebates_paid": total_rebates_paid,
		"purchased_hardware": purchased_hardware.duplicate(true),
		"ledger_entries": ledger_entries.duplicate(true),
		"unlocks": unlocks.duplicate(true),
		"crew_state": crew_state.duplicate(true),
		"messages": messages.duplicate(true),
		"delivered_message_ids": delivered_message_ids.duplicate(true),
		"first_sow_seen": _first_sow_seen,
		"first_sprout_seen": _first_sprout_seen,
		"last_elena_tranche_sol": _last_elena_tranche_sol,
		"weather_seed": weather_seed,
		"dust_tau": dust_tau,
		"storm_state": storm_state,
		"spe_active": spe_active,
		"rosa_output_factor": rosa_output_factor,
		"storm_sols_remaining": storm_sols_remaining,
		"next_dust_storm_sol": next_dust_storm_sol,
		"next_spe_storm_sol": next_spe_storm_sol,
		"airlock_cycles_billed": airlock_cycles_billed,
		"total_airlock_gas_cost": total_airlock_gas_cost,
		"ship6_freeze_evaluated": ship6_freeze_evaluated,
		"ship6_freeze_result": ship6_freeze_result.duplicate(true),
		"edl_crumbled_plugs_lost": edl_crumbled_plugs_lost,
		"edl_transit_notice_acknowledged": edl_transit_notice_acknowledged,
		"first_sprout_recorded": first_sprout_recorded,
		"first_sprout_sol": first_sprout_sol,
		"first_sprout_crop": first_sprout_crop,
		"first_sprout_container": first_sprout_container,
		"tist_media_dispatches": tist_media_dispatches.duplicate(true),
		"ship06_bonus_mass_kg": ship06_bonus_mass_kg,
		"ship06_orders": ship06_orders.duplicate(true),
		"ship06_committed_usd": ship06_committed_usd,
		"crew_produce_requests": crew_produce_requests.duplicate(true),
		"h2_whiteboard_note": h2_whiteboard_note,
		"arrival_shuttle_completed": arrival_shuttle_completed,
		"arrival_orientation_completed": arrival_orientation_completed,
	}


func deserialize_state(data: Dictionary) -> bool:
	if not (data is Dictionary) or data.is_empty():
		return false
	reset_state()
	enabled = bool(data.get("enabled", true))
	current_sol = maxi(1, int(data.get("current_sol", 1)))
	last_processed_sol = maxi(1, int(data.get("last_processed_sol", current_sol)))
	cash_balance = float(data.get("cash_balance", INITIAL_CASH_BALANCE))
	shadow_billed_total = maxf(0.0, float(data.get("shadow_billed_total", 0.0)))
	period_power_cost = maxf(0.0, float(data.get("period_power_cost", 0.0)))
	period_water_cost = maxf(0.0, float(data.get("period_water_cost", 0.0)))
	period_lease_cost = maxf(0.0, float(data.get("period_lease_cost", 0.0)))
	period_consumables_cost = maxf(0.0, float(data.get("period_consumables_cost", 0.0)))
	period_dumped_cost = maxf(0.0, float(data.get("period_dumped_cost", 0.0)))
	period_revenue = maxf(0.0, float(data.get("period_revenue", 0.0)))
	lifetime_revenue = maxf(0.0, float(data.get("lifetime_revenue", 0.0)))
	lifetime_expenses = maxf(0.0, float(data.get("lifetime_expenses", 0.0)))
	insolvency_warning_active = bool(data.get("insolvency_warning_active", false))

	power_kwh_fission = maxf(0.0, float(data.get("power_kwh_fission", 0.0)))
	power_kwh_rosa = maxf(0.0, float(data.get("power_kwh_rosa", 0.0)))
	water_di_drawn_l = maxf(0.0, float(data.get("water_di_drawn_l", 0.0)))
	water_dumped_l = maxf(0.0, float(data.get("water_dumped_l", 0.0)))
	water_transpired_credited_l = maxf(0.0, float(data.get("water_transpired_credited_l", 0.0)))
	dumps_count = maxi(0, int(data.get("dumps_count", 0)))

	var raw_prices: Variant = data.get("crop_prices", null)
	if raw_prices is Dictionary:
		for k in crop_prices:
			if (raw_prices as Dictionary).has(k):
				crop_prices[k] = float((raw_prices as Dictionary)[k])
	galley_pricing_unlocked = bool(data.get("galley_pricing_unlocked", false))

	var raw_inv: Variant = data.get("inventory", null)
	if raw_inv is Dictionary:
		for ck in (raw_inv as Dictionary):
			var g_v: Variant = (raw_inv as Dictionary)[ck]
			if g_v is Dictionary:
				inventory[String(ck)] = {
					"A": maxf(0.0, float((g_v as Dictionary).get("A", 0.0))),
					"B": maxf(0.0, float((g_v as Dictionary).get("B", 0.0))),
					"C": maxf(0.0, float((g_v as Dictionary).get("C", 0.0))),
				}

	var raw_th: Variant = data.get("total_harvested_kg", null)
	if raw_th is Dictionary:
		for ck in (raw_th as Dictionary):
			total_harvested_kg[String(ck)] = maxf(0.0, float((raw_th as Dictionary)[ck]))
	var raw_ts: Variant = data.get("total_sold_kg", null)
	if raw_ts is Dictionary:
		for ck in (raw_ts as Dictionary):
			total_sold_kg[String(ck)] = maxf(0.0, float((raw_ts as Dictionary)[ck]))
	total_composted_kg = maxf(0.0, float(data.get("total_composted_kg", 0.0)))

	var raw_hg: Variant = data.get("harvest_count_by_grade", null)
	if raw_hg is Dictionary:
		for g in ["A", "B", "C"]:
			harvest_count_by_grade[g] = maxi(0, int((raw_hg as Dictionary).get(g, 0)))
	first_sale_sol = int(data.get("first_sale_sol", -1))

	daily_harvest_history.clear()
	var raw_dh: Variant = data.get("daily_harvest_history", [])
	if raw_dh is Array:
		for item in (raw_dh as Array):
			if item is Dictionary:
				daily_harvest_history.append({
					"sol": int((item as Dictionary).get("sol", 1)),
					"kg": float((item as Dictionary).get("kg", 0.0)),
					"dry_equiv_kg": float((item as Dictionary).get("dry_equiv_kg", 0.0)),
				})

	var raw_rm: Variant = data.get("rebate_milestones_paid", null)
	if raw_rm is Dictionary:
		for k in rebate_milestones_paid:
			if (raw_rm as Dictionary).has(k):
				rebate_milestones_paid[k] = bool((raw_rm as Dictionary)[k])
	total_displaced_kg = maxf(0.0, float(data.get("total_displaced_kg", 0.0)))
	total_rebates_paid = maxf(0.0, float(data.get("total_rebates_paid", 0.0)))

	purchased_hardware.clear()
	var raw_phw: Variant = data.get("purchased_hardware", null)
	if raw_phw is Dictionary:
		for k in (raw_phw as Dictionary):
			purchased_hardware[String(k)] = int((raw_phw as Dictionary)[k])

	ledger_entries.clear()
	var raw_le: Variant = data.get("ledger_entries", [])
	if raw_le is Array:
		for item in (raw_le as Array):
			if item is Dictionary:
				ledger_entries.append((item as Dictionary).duplicate(true))

	var raw_ul: Variant = data.get("unlocks", null)
	if raw_ul is Dictionary:
		for k in unlocks:
			if (raw_ul as Dictionary).has(k):
				unlocks[k] = (raw_ul as Dictionary)[k]
	_sync_unlock_aliases()

	var raw_crew: Variant = data.get("crew_state", null)
	if raw_crew is Dictionary:
		for cid in crew_state:
			if (raw_crew as Dictionary).has(cid) and (raw_crew as Dictionary)[cid] is Dictionary:
				var sc: Dictionary = (raw_crew as Dictionary)[cid]
				crew_state[cid]["goodwill"] = clampi(int(sc.get("goodwill", crew_state[cid]["goodwill"])), 0, 100)
				crew_state[cid]["met"] = bool(sc.get("met", false))
				var favs: Variant = sc.get("favors_completed", [])
				crew_state[cid]["favors_completed"] = (favs as Array).duplicate() if favs is Array else []

	messages.clear()
	var raw_msgs: Variant = data.get("messages", [])
	if raw_msgs is Array:
		for item in (raw_msgs as Array):
			if item is Dictionary:
				messages.append((item as Dictionary).duplicate(true))
	delivered_message_ids.clear()
	var raw_dids: Variant = data.get("delivered_message_ids", null)
	if raw_dids is Dictionary:
		for k in (raw_dids as Dictionary):
			delivered_message_ids[String(k)] = bool((raw_dids as Dictionary)[k])
	for m: Dictionary in messages:
		var mid := String(m.get("id", ""))
		if mid != "":
			delivered_message_ids[mid] = true

	_first_sow_seen = bool(data.get("first_sow_seen", false))
	_first_sprout_seen = bool(data.get("first_sprout_seen", false))
	_last_elena_tranche_sol = int(data.get("last_elena_tranche_sol", 0))

	weather_seed = int(data.get("weather_seed", 20371217))
	dust_tau = clampf(float(data.get("dust_tau", BASE_DUST_TAU)), 0.10, 6.0)
	storm_state = String(data.get("storm_state", "CLEAR"))
	spe_active = bool(data.get("spe_active", false))
	rosa_output_factor = clampf(float(data.get("rosa_output_factor", 1.0)), 0.25, 1.0)
	storm_sols_remaining = maxi(0, int(data.get("storm_sols_remaining", 0)))
	next_dust_storm_sol = maxi(1, int(data.get("next_dust_storm_sol", 42)))
	next_spe_storm_sol = maxi(1, int(data.get("next_spe_storm_sol", 68)))
	airlock_cycles_billed = maxi(0, int(data.get("airlock_cycles_billed", 0)))
	total_airlock_gas_cost = maxf(0.0, float(data.get("total_airlock_gas_cost", 0.0)))
	ship6_freeze_evaluated = bool(data.get("ship6_freeze_evaluated", false))
	var raw_s6: Variant = data.get("ship6_freeze_result", {})
	ship6_freeze_result = (raw_s6 as Dictionary).duplicate(true) if raw_s6 is Dictionary else {}

	edl_crumbled_plugs_lost = maxi(0, int(data.get("edl_crumbled_plugs_lost", 45)))
	edl_transit_notice_acknowledged = bool(data.get("edl_transit_notice_acknowledged", false))
	first_sprout_recorded = bool(data.get("first_sprout_recorded", _first_sprout_seen))
	first_sprout_sol = float(data.get("first_sprout_sol", 0.0))
	first_sprout_crop = String(data.get("first_sprout_crop", ""))
	first_sprout_container = String(data.get("first_sprout_container", ""))
	tist_media_dispatches.clear()
	var raw_tmd: Variant = data.get("tist_media_dispatches", [])
	if raw_tmd is Array:
		for item in (raw_tmd as Array):
			if item is Dictionary:
				tist_media_dispatches.append((item as Dictionary).duplicate(true))
	ship06_bonus_mass_kg = maxf(0.0, float(data.get("ship06_bonus_mass_kg", 0.0)))
	ship06_orders.clear()
	var raw_s06o: Variant = data.get("ship06_orders", null)
	if raw_s06o is Dictionary:
		for k in (raw_s06o as Dictionary):
			var q := maxi(0, int((raw_s06o as Dictionary)[k]))
			if q > 0:
				ship06_orders[String(k)] = q
	ship06_committed_usd = maxf(0.0, float(data.get("ship06_committed_usd", 0.0)))
	var raw_cpr: Variant = data.get("crew_produce_requests", null)
	if raw_cpr is Dictionary:
		for rid in crew_produce_requests:
			if (raw_cpr as Dictionary).has(rid) and (raw_cpr as Dictionary)[rid] is Dictionary:
				var rs: Dictionary = (raw_cpr as Dictionary)[rid]
				crew_produce_requests[rid] = {
					"fulfilled": bool(rs.get("fulfilled", false)),
					"fulfilled_sol": maxi(0, int(rs.get("fulfilled_sol", 0))),
				}
	h2_whiteboard_note = String(data.get("h2_whiteboard_note", ""))
	arrival_shuttle_completed = bool(data.get("arrival_shuttle_completed", false))
	arrival_orientation_completed = bool(data.get("arrival_orientation_completed", false))
	economy_changed.emit()
	return true
