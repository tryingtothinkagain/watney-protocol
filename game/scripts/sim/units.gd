class_name WatneyUnits
extends RefCounted
## Display / observation helpers (SIM_API §2). Ledger stays SI.

## Ideal-gas constant. provenance: measured (CODATA)
const R_J_PER_MOL_K: float = 8.314462618

## Dilute NFT density for L↔kg. provenance: assumed (SIM_API §2 Alpha default)
const DENSITY_KG_PER_L: float = 1.0


static func water_L(water_kg: float, density_kg_per_L: float = DENSITY_KG_PER_L) -> float:
	if density_kg_per_L <= 0.0:
		return 0.0
	return water_kg / density_kg_per_L


static func fresh_g(structural_kg: float, tissue_water_kg: float) -> float:
	## Model fresh grams — not oven-dry or market head mass (SIM_API §2).
	return (structural_kg + tissue_water_kg) * 1000.0


static func co2_ppm(co2_mol: float, volume_m3: float, pressure_Pa: float, temp_C: float) -> float:
	## Volume mixing ratio from ideal gas: x_ppm = nRT/(PV) * 1e6.
	## provenance: fitted (ideal-gas conversion of ledger moles + cabin P,V,T)
	if volume_m3 <= 0.0 or pressure_Pa <= 0.0:
		return 0.0
	var temp_k: float = temp_C + 273.15
	if temp_k <= 0.0:
		return 0.0
	return (co2_mol * R_J_PER_MOL_K * temp_k / (pressure_Pa * volume_m3)) * 1.0e6


static func stage_display(alive: bool, stage: String) -> String:
	if not alive:
		return "Dead"
	match stage:
		"germinating":
			return "Sprouting"
		"vegetative":
			return "Growing"
		"harvestable":
			return "Ready to cut"
		"senescent":
			return "Aging"
		_:
			return stage
