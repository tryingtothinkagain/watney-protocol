extends Node3D
## M1 stub: owns Sim + instrument panel. Presentation never stores ledger truth.

const SimScript = preload("res://scripts/sim/sim.gd")
const PanelScene = preload("res://scenes/instruments/instrument_panel.tscn")

var sim: Node


func _ready() -> void:
	sim = SimScript.new()
	sim.name = "Sim"
	add_child(sim)
	_bootstrap_m1_demo_state()
	var panel: CanvasLayer = PanelScene.instantiate()
	panel.sim = sim
	panel.system_id = "lab_nft_a"
	panel.plant_id = "p1"
	add_child(panel)
	print("Watney Protocol — C5 instruments online (gated observations only)")


func _bootstrap_m1_demo_state() -> void:
	## Demo stocks so instruments have something to show. Explicit source credits (SIM_API).
	sim.seed_tutorial_water(50.0)
	sim.seed_tutorial_nutrient_mol(10.0)
	sim.apply_command("inventory_add_water", {"kg": 40.0})
	sim.apply_command("inventory_add_nutrient", {"E": "N", "mol": 2.0})
	sim.apply_command("system_create", {"system_id": "lab_nft_a", "kind": "nft"})
	sim.apply_command("fill_system_water", {"system_id": "lab_nft_a", "kg": 20.0})
	sim.apply_command("dose_system", {"system_id": "lab_nft_a", "E": "N", "mol": 1.0})
	sim.apply_command("system_set_pump", {"system_id": "lab_nft_a", "on": true})
	sim.apply_command("system_set_light", {"system_id": "lab_nft_a", "on": true})
	sim.apply_command("plant_sow", {"plant_id": "p1", "system_id": "lab_nft_a", "crop_id": "lettuce"})
	sim.post_tissue_water("p1", 0.05)
	## Cabin CO₂ for atmosphere readout. provenance: placeholder demo seed
	sim.seed_cabin_co2_mol(0.8)
