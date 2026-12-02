class_name M1Instruments
extends RefCounted
## M1 instrument catalog. Presentation calls observe_grant; never reads ledger directly.

## instrument_id -> human label + which observation path(s) it unlocks.
## Paths use {system_id} / {plant_id} placeholders filled at activate time.

const CATALOG: Dictionary = {
	"tank_gauge": {
		"label": "Tank gauge",
		"paths": ["sys/{system_id}/tank"],
	},
	"co2_meter": {
		"label": "CO₂ meter",
		"paths": ["sys/{system_id}/atmosphere"],
	},
	"condensate_panel": {
		"label": "Condensate panel",
		"paths": ["sys/{system_id}/condensate"],
	},
	"plant_inspector": {
		"label": "Plant inspector",
		"paths": ["plant/{plant_id}"],
	},
	"inventory_panel": {
		"label": "Inventory",
		"paths": ["inv/summary"],
	},
}


static func resolve_paths(instrument_id: String, ctx: Dictionary) -> Array[String]:
	var out: Array[String] = []
	if not CATALOG.has(instrument_id):
		return out
	var templates: Array = CATALOG[instrument_id]["paths"]
	for t in templates:
		var path: String = String(t)
		path = path.replace("{system_id}", String(ctx.get("system_id", "")))
		path = path.replace("{plant_id}", String(ctx.get("plant_id", "")))
		if path.contains("{"):
			continue
		out.append(path)
	return out


static func activate(sim: Node, instrument_id: String, ctx: Dictionary = {}) -> Dictionary:
	if not CATALOG.has(instrument_id):
		return {"ok": false, "error": "not_found", "paths": []}
	var granted: Array[String] = []
	for path in resolve_paths(instrument_id, ctx):
		var r: Dictionary = sim.apply_command("observe_grant", {
			"path": path,
			"instrument_id": instrument_id,
		})
		if not r.get("ok", false):
			return {"ok": false, "error": r.get("error", "gated"), "paths": granted}
		granted.append(path)
	return {"ok": true, "error": null, "paths": granted}
