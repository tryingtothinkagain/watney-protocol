extends CanvasLayer
## Minimal M1 instrument readouts. Shows only get_observation payloads — no ledger dump.

const Instruments = preload("res://scripts/instruments/m1_instruments.gd")

@export var system_id: String = "lab_nft_a"
@export var plant_id: String = "p1"

var sim: Node = null

@onready var _status: Label = %StatusLabel
@onready var _clock: Label = %ClockLabel
@onready var _limits: Label = %LimitsLabel
@onready var _tank: Label = %TankLabel
@onready var _atmo: Label = %AtmoLabel
@onready var _cond: Label = %CondensateLabel
@onready var _plant: Label = %PlantLabel
@onready var _inv: Label = %InvLabel


func _ready() -> void:
	if sim == null:
		sim = get_parent().get_node_or_null("Sim")
	_wire_buttons()
	_refresh()


func _process(_delta: float) -> void:
	_refresh()


func _wire_buttons() -> void:
	%BtnTank.pressed.connect(func() -> void: _activate("tank_gauge", {"system_id": system_id}))
	%BtnCo2.pressed.connect(func() -> void: _activate("co2_meter", {"system_id": system_id}))
	%BtnCondensate.pressed.connect(func() -> void: _activate("condensate_panel", {"system_id": system_id}))
	%BtnPlant.pressed.connect(func() -> void: _activate("plant_inspector", {"plant_id": plant_id}))
	%BtnInv.pressed.connect(func() -> void: _activate("inventory_panel", {}))


func _activate(instrument_id: String, ctx: Dictionary) -> void:
	if sim == null:
		_status.text = "No Sim"
		return
	var r: Dictionary = Instruments.activate(sim, instrument_id, ctx)
	if r.get("ok", false):
		_status.text = "Active: %s" % Instruments.CATALOG[instrument_id]["label"]
	else:
		_status.text = "Instrument failed: %s" % str(r.get("error", "?"))


func _refresh() -> void:
	if sim == null:
		return
	_clock.text = _fmt_always("clock", sim.get_observation("clock"))
	_limits.text = _fmt_always("limits", sim.get_observation("limits"))
	_tank.text = _fmt_gated("Tank", "sys/%s/tank" % system_id, sim.get_observation("sys/%s/tank" % system_id))
	_atmo.text = _fmt_gated("Atmosphere", "sys/%s/atmosphere" % system_id, sim.get_observation("sys/%s/atmosphere" % system_id))
	_cond.text = _fmt_gated("Condensate", "sys/%s/condensate" % system_id, sim.get_observation("sys/%s/condensate" % system_id))
	_plant.text = _fmt_gated("Plant", "plant/%s" % plant_id, sim.get_observation("plant/%s" % plant_id))
	_inv.text = _fmt_gated("Inventory", "inv/summary", sim.get_observation("inv/summary"))


func _fmt_always(title: String, payload: Variant) -> String:
	if payload == null:
		return "%s: (unavailable)" % title
	return "%s: %s" % [title, JSON.stringify(payload)]


func _fmt_gated(title: String, path: String, payload: Variant) -> String:
	if payload == null:
		return "%s [%s]: no reading (instrument required)" % [title, path]
	# Never print raw moles / full ledger keys — only observation fields.
	return "%s: %s" % [title, JSON.stringify(payload)]
