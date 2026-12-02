class_name Cultivar
extends RefCounted
## Loads `watney.cultivar.v0` JSON into a flat parameter map (E1 → B5).

var id: String = ""
var model_version: String = ""
var raw: Dictionary = {}
## Flat `key -> float` from `parameters.*.value`.
var p: Dictionary = {}


static func load_from_path(path: String) -> Cultivar:
	var c := Cultivar.new()
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("Cultivar: cannot open %s" % path)
		return c
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("Cultivar: invalid JSON at %s" % path)
		return c
	c._from_dict(parsed)
	return c


func _from_dict(data: Dictionary) -> void:
	raw = data
	id = str(data.get("id", ""))
	model_version = str(data.get("model_version", ""))
	p.clear()
	var params: Variant = data.get("parameters", {})
	if typeof(params) != TYPE_DICTIONARY:
		return
	for key in params.keys():
		var entry: Variant = params[key]
		if typeof(entry) == TYPE_DICTIONARY and entry.has("value"):
			p[key] = float(entry["value"])


func get_f(key: String, fallback: float = 0.0) -> float:
	return float(p.get(key, fallback))
