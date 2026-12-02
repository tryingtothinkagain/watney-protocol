class_name WatneyUnits
extends RefCounted
## Shared SI helpers for crop / ledger math (A2 units table).

const CH2O_KG_PER_MOL := 0.030026
const DENSITY_KG_PER_L := 1.0 ## dilute NFT solution; assumed
const ELEMENTS := ["N", "P", "K", "Ca", "Mg", "S", "Fe"]

## Magnus saturation vapor pressure (kPa) at air temperature °C.
static func saturation_vapor_pressure_kPa(temp_C: float) -> float:
	return 0.6108 * exp((17.27 * temp_C) / (temp_C + 237.3))


static func vpd_kPa(temp_C: float, relative_humidity: float) -> float:
	var rh := clampf(relative_humidity, 0.0, 1.0)
	return saturation_vapor_pressure_kPa(temp_C) * (1.0 - rh)


static func fresh_g(structural_kg: float, tissue_water_kg: float) -> float:
	return (structural_kg + tissue_water_kg) * 1000.0
