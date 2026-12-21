class_name ArticulatedCrewPuppet
extends Node3D
## Lightweight, zero-texture, intention-readable procedural articulated humanoid puppet
## for all 11 Arcadia Planitia crewmembers (<= 0.1 ms total CPU across all 11 crew).
##
## Hierarchical pivot tree:
##   Pelvis -> Torso -> Head (smooth look-at)
##                  -> BackSocket (slung guitar)
##                  -> ShoulderL -> UpperArmL -> ElbowL -> ForearmL -> PropSocketL
##                  -> ShoulderR -> UpperArmR -> ElbowR -> ForearmR -> PropSocketR
##          -> HipL -> ThighL -> KneeL -> ShinL -> FootL
##          -> HipR -> ThighR -> KneeR -> ShinR -> FootR
##   StatusLabel (direct child Label3D for compatibility with Hab1CrewRoutines & tests)

const POSE_IDLE := "IDLE"
const POSE_WALK := "WALK"
const POSE_SIT_DINING := "SIT_DINING"
const POSE_SIT_SOFA := "SIT_SOFA"
const POSE_SIT_GAME := "SIT_GAME"
const POSE_SIT_DESK := "SIT_DESK"
const POSE_WORK_BENCH := "WORK_BENCH"
const POSE_WORK_CNC := "WORK_CNC"
const POSE_WORK_KILN := "WORK_KILN"
const POSE_WORK_LAB := "WORK_LAB"
const POSE_HYGIENE_VANITY := "HYGIENE_VANITY"
const POSE_HYGIENE_SHOWER := "HYGIENE_SHOWER"
const POSE_HYGIENE_TOILET := "HYGIENE_TOILET"
const POSE_COOK_PREP := "COOK_PREP"
const POSE_GYM_TREADMILL := "GYM_TREADMILL"
const POSE_GYM_BIKE := "GYM_BIKE"
const POSE_PLAY_GUITAR := "PLAY_GUITAR"
const POSE_SWEEP := "SWEEP"
const POSE_CARRY_BOX := "CARRY_BOX"
const POSE_SLEEP_SUPINE := "SLEEP_SUPINE"
const POSE_SLEEP := POSE_SLEEP_SUPINE
const POSE_CHAT := "CHAT"
const POSE_CHANGE_CLOTHES := "CHANGE_CLOTHES"
const POSE_MAKE_BED := "MAKE_BED"
const POSE_EAT_MEAL := "EAT_MEAL"
const POSE_WASH_DISHES := "WASH_DISHES"
const POSE_CLEAN_WIPE := "CLEAN_WIPE"
const POSE_GROOM_HAIR := "GROOM_HAIR"
const POSE_TOWEL_DRY := "TOWEL_DRY"
const POSE_STRETCH_WAKE := "STRETCH_WAKE"

const GlbAssetCacheScript := preload("res://scripts/core/glb_asset_cache.gd")
const NpcUltraMaterialsScript := preload("res://scripts/npc/npc_ultra_materials.gd")
const DRINK_CERAMIC_MUG_GLB := "res://assets/props/drinkware/drink_ceramic_mug.glb"
const DRINK_TRAVEL_THERMOS_GLB := "res://assets/props/drinkware/drink_travel_thermos.glb"
const DRINK_SPORTS_BOTTLE_GLB := "res://assets/props/drinkware/drink_sports_bottle.glb"

# AAA 53-bone `rig.game_engine` GLBs with 5 O(1) swappable outfit mesh groups + NpcUltraMaterials
const REALISTIC_CREW_ASSETS := {
	"keiko": {
		"glb": "res://assets/npc/keiko_takahashi.glb",
		"tex_dir": "res://assets/npc/textures/keiko",
		"height": 1.62,
	},
	"tessa": {
		"glb": "res://assets/npc/tessa_lindholm.glb",
		"tex_dir": "res://assets/npc/textures/tessa",
		"height": 1.72,
	},
	"kwame": {
		"glb": "res://assets/npc/kwame_mensah.glb",
		"tex_dir": "res://assets/npc/textures/kwame",
		"height": 1.88,
	},
}

const OUTFIT_MESH_GROUPS := {
	"work": ["Outfit_Work", "Outfit_Shoes_Work"],
	"casual": ["Outfit_Casual", "Outfit_Shoes_Casual"],
	"gym": ["Outfit_Gym", "Outfit_Shoes_Gym"],
	"sleep": ["Outfit_Sleep", "Outfit_Shoes_Sleep"],
	"shower": ["Outfit_Shower"],
}

# Distinct earthy stoneware ceramic glaze tints per crewmember (Cal uses brushed-steel thermos!)
const CREW_MUG_TINTS := {
	"nadya":  Color(0.84, 0.44, 0.26), # Terracotta orange stoneware
	"mateo":  Color(0.32, 0.62, 0.56), # Gulf teal stoneware
	"samira": Color(0.88, 0.85, 0.80), # Warm ivory porcelain
	"keiko":  Color(0.46, 0.60, 0.44), # Matcha sage ceramic
	"tessa":  Color(0.46, 0.64, 0.74), # Nordic fjord blue-gray
	"kwame":  Color(0.78, 0.58, 0.30), # Ochre sandstone glaze
	"elena":  Color(0.68, 0.46, 0.58), # Muted plum stoneware
	"lukas":  Color(0.42, 0.48, 0.56), # Arctic slate ceramic
	"mei":    Color(0.32, 0.28, 0.28), # Hand-fired Martian basalt glaze!
	"ollie":  Color(0.56, 0.60, 0.54), # Matte titanium-olive ceramic
}

# Shared primitive meshes & materials across all 11 puppets (0 extra VRAM textures!)
static var _mesh_cache: Dictionary = {}
static var _mat_cache: Dictionary = {}

# Crew-specific anatomical & visual traits (heights 1.60 - 1.88 m, builds, skin, hair)
const CREW_APPEARANCE := {
	"nadya": {
		"height": 1.74, "shoulder_w": 1.04, "hip_w": 0.98,
		"skin": Color(0.84, 0.68, 0.57), "hair": Color(0.32, 0.18, 0.12), "hair_style": "bun",
		"hab_stripe": Color(0.88, 0.56, 0.16), # H1 Meridian amber
		"hab_trim": Color(0.24, 0.28, 0.34),   # H1 slate
	},
	"cal": {
		"height": 1.84, "shoulder_w": 1.14, "hip_w": 1.02,
		"skin": Color(0.86, 0.70, 0.60), "hair": Color(0.46, 0.28, 0.16), "hair_style": "short_crop",
		"hab_stripe": Color(0.88, 0.56, 0.16),
		"hab_trim": Color(0.24, 0.28, 0.34),
	},
	"mateo": {
		"height": 1.78, "shoulder_w": 1.02, "hip_w": 0.96,
		"skin": Color(0.72, 0.53, 0.40), "hair": Color(0.14, 0.11, 0.09), "hair_style": "wavy_crop",
		"hab_stripe": Color(0.88, 0.56, 0.16),
		"hab_trim": Color(0.24, 0.28, 0.34),
	},
	"samira": {
		"height": 1.68, "shoulder_w": 0.94, "hip_w": 1.00,
		"skin": Color(0.70, 0.52, 0.38), "hair": Color(0.10, 0.09, 0.09), "hair_style": "low_bun",
		"hab_stripe": Color(0.82, 0.16, 0.18), # Meridian Flight Surgeon crimson
		"hab_trim": Color(0.24, 0.28, 0.34),
	},
	"keiko": {
		"height": 1.62, "shoulder_w": 0.90, "hip_w": 0.94,
		"skin": Color(0.85, 0.72, 0.60), "hair": Color(0.09, 0.09, 0.11), "hair_style": "bob",
		"hab_stripe": Color(0.46, 0.68, 0.52), # H2 TIST sage
		"hab_trim": Color(0.16, 0.44, 0.46),   # H2 teal
	},
	"tessa": {
		"height": 1.72, "shoulder_w": 0.94, "hip_w": 0.98,
		"skin": Color(0.89, 0.76, 0.66), "hair": Color(0.76, 0.64, 0.38), "hair_style": "ponytail",
		"hab_stripe": Color(0.46, 0.68, 0.52),
		"hab_trim": Color(0.16, 0.44, 0.46),
	},
	"kwame": {
		"height": 1.88, "shoulder_w": 1.12, "hip_w": 1.00,
		"skin": Color(0.36, 0.24, 0.17), "hair": Color(0.09, 0.08, 0.08), "hair_style": "fade",
		"hab_stripe": Color(0.46, 0.68, 0.52),
		"hab_trim": Color(0.16, 0.44, 0.46),
	},
	"elena": {
		"height": 1.66, "shoulder_w": 0.93, "hip_w": 0.99,
		"skin": Color(0.76, 0.58, 0.44), "hair": Color(0.18, 0.12, 0.09), "hair_style": "bob",
		"hab_stripe": Color(0.24, 0.48, 0.80), # H3 frontier cobalt
		"hab_trim": Color(0.76, 0.36, 0.22),   # H3 terracotta
	},
	"lukas": {
		"height": 1.85, "shoulder_w": 1.06, "hip_w": 0.98,
		"skin": Color(0.86, 0.72, 0.61), "hair": Color(0.42, 0.34, 0.24), "hair_style": "short_part",
		"hab_stripe": Color(0.24, 0.48, 0.80),
		"hab_trim": Color(0.76, 0.36, 0.22),
	},
	"mei": {
		"height": 1.60, "shoulder_w": 0.88, "hip_w": 0.94,
		"skin": Color(0.86, 0.74, 0.62), "hair": Color(0.10, 0.09, 0.10), "hair_style": "high_knot",
		"hab_stripe": Color(0.24, 0.48, 0.80),
		"hab_trim": Color(0.76, 0.36, 0.22),
	},
	"ollie": {
		"height": 1.80, "shoulder_w": 1.08, "hip_w": 1.02,
		"skin": Color(0.85, 0.70, 0.58), "hair": Color(0.38, 0.28, 0.18), "hair_style": "wavy_crop",
		"hab_stripe": Color(0.24, 0.48, 0.80),
		"hab_trim": Color(0.76, 0.36, 0.22),
	},
}

# Articulated joint pivots
var pelvis: Node3D = null
var torso: Node3D = null
var head: Node3D = null
var shoulder_l: Node3D = null
var upper_arm_l: Node3D = null
var elbow_l: Node3D = null
var forearm_l: Node3D = null
var shoulder_r: Node3D = null
var upper_arm_r: Node3D = null
var elbow_r: Node3D = null
var forearm_r: Node3D = null
var hip_l: Node3D = null
var thigh_l: Node3D = null
var knee_l: Node3D = null
var shin_l: Node3D = null
var foot_l: Node3D = null
var hip_r: Node3D = null
var thigh_r: Node3D = null
var knee_r: Node3D = null
var shin_r: Node3D = null
var foot_r: Node3D = null

var prop_socket_r: Node3D = null
var prop_socket_l: Node3D = null
var back_socket: Node3D = null
var status_label: Label3D = null

# Carried prop sub-nodes
var _prop_nodes_r: Dictionary = {} # "mug", "tablet", "core", "broom", "water_bottle", "dish" -> Node3D
var _prop_mug_root: Node3D = null
var _prop_bottle_root: Node3D = null
var _prop_dish_root: Node3D = null
var _prop_guitar_back: Node3D = null
var _prop_guitar_play: Node3D = null
var _prop_box_chest: Node3D = null

# Identity & dimensions
var crew_id: String = ""
var height_m: float = 1.75
var _stand_pelvis_y: float = 0.92
var _scale_y: float = 1.0

# Lightweight runtime pose state
var current_pose: String = POSE_IDLE
var current_prop: String = ""
var current_outfit: String = "work"
var _phase: float = 0.0
var _head_yaw: float = 0.0
var _head_pitch: float = 0.0
var _phase_offset: float = 0.0

# AAA 53-bone `rig.game_engine` GLB runtime state (used by Hab 2 crew: keiko, tessa, kwame)
var _realistic_rig: bool = false
var _rig_root: Node3D = null
var _skeleton: Skeleton3D = null
var _outfit_nodes: Dictionary = {} # outfit_id -> Array[MeshInstance3D]
var _eyes_closed_targets: Array[Dictionary] = [] # [{mesh: MeshInstance3D, idx: int}]
var _smile_targets: Array[Dictionary] = []       # [{mesh: MeshInstance3D, idx: int}]
var _blink_timer: float = 2.6
var _blink_elapsed: float = -1.0
var _blink_dur: float = 0.15
var _blink_seed: int = 1
var _cur_smile: float = 0.10
var _cranium_mirror: Node3D = null

# Cached bone indices & rest offsets (zero string lookups in hot loop!)
var _bi_pelvis: int = -1
var _bi_spine01: int = -1
var _bi_spine02: int = -1
var _bi_spine03: int = -1
var _bi_neck01: int = -1
var _bi_head: int = -1
var _bi_clav_l: int = -1
var _bi_uarm_l: int = -1
var _bi_larm_l: int = -1
var _bi_hand_l: int = -1
var _bi_clav_r: int = -1
var _bi_uarm_r: int = -1
var _bi_larm_r: int = -1
var _bi_hand_r: int = -1
var _bi_thigh_l: int = -1
var _bi_calf_l: int = -1
var _bi_foot_l: int = -1
var _bi_thigh_r: int = -1
var _bi_calf_r: int = -1
var _bi_foot_r: int = -1

var _b_pelvis_rest_pos: Vector3 = Vector3(0.0, 0.90, 0.0)
var _b_head_rest_pos: Vector3 = Vector3(0.0, 1.55, 0.0)
var _sk_pel_pos: Vector3 = Vector3(0.0, 0.90, 0.0)
var _sk_pel_rot: Vector3 = Vector3.ZERO
var _sk_tor_rot: Vector3 = Vector3.ZERO
var _sk_sh_l: Vector3 = Vector3.ZERO
var _sk_elb_l: Vector3 = Vector3.ZERO
var _sk_sh_r: Vector3 = Vector3.ZERO
var _sk_elb_r: Vector3 = Vector3.ZERO
var _sk_hp_l: Vector3 = Vector3.ZERO
var _sk_kn_l: Vector3 = Vector3.ZERO
var _sk_hp_r: Vector3 = Vector3.ZERO
var _sk_kn_r: Vector3 = Vector3.ZERO
var _sk_ft_l: Vector3 = Vector3.ZERO
var _sk_ft_r: Vector3 = Vector3.ZERO


func has_realistic_rig() -> bool:
	return _realistic_rig and _skeleton != null


func get_outfit() -> String:
	return current_outfit


func set_outfit(outfit_id: String) -> void:
	var target: String = outfit_id if OUTFIT_MESH_GROUPS.has(outfit_id) else "work"
	current_outfit = target
	if not _realistic_rig or _outfit_nodes.is_empty():
		return
	for key_v in _outfit_nodes.keys():
		var key := str(key_v)
		var is_active := (key == target)
		var arr: Array = _outfit_nodes[key] as Array
		for mi_v in arr:
			if mi_v is MeshInstance3D:
				(mi_v as MeshInstance3D).visible = is_active


func build_puppet(def: Dictionary, crew_idx: int = 0) -> void:
	crew_id = str(def.get("id", "crew"))
	var display_name: String = str(def.get("name", crew_id.capitalize()))
	var suit_col: Color = def.get("color", Color(0.45, 0.50, 0.56)) as Color
	var accent_col: Color = def.get("accent", Color(0.20, 0.24, 0.28)) as Color
	var app: Dictionary = CREW_APPEARANCE.get(crew_id, {}) as Dictionary

	height_m = float(app.get("height", 1.75))
	_scale_y = height_m / 1.76
	_phase_offset = float(crew_idx) * 1.17
	_blink_seed = 17 + crew_idx * 53
	_blink_timer = 1.8 + float(crew_idx % 4) * 0.85

	var foot_h: float = 0.085 * _scale_y
	var shin_len: float = 0.415 * _scale_y
	var thigh_len: float = 0.425 * _scale_y
	_stand_pelvis_y = foot_h + shin_len + thigh_len

	# Hab 2 AAA Realistic 53-bone GLB Path (keiko, tessa, kwame)
	if REALISTIC_CREW_ASSETS.has(crew_id):
		if _build_realistic_rig(display_name, REALISTIC_CREW_ASSETS[crew_id] as Dictionary):
			return

	var sh_scale: float = float(app.get("shoulder_w", 1.0))
	var hip_scale: float = float(app.get("hip_w", 1.0))
	var skin_col: Color = app.get("skin", Color(0.82, 0.66, 0.54)) as Color
	var hair_col: Color = app.get("hair", Color(0.16, 0.13, 0.11)) as Color
	var hair_style: String = str(app.get("hair_style", "short_crop"))
	var stripe_col: Color = app.get("hab_stripe", accent_col) as Color
	var trim_col: Color = app.get("hab_trim", accent_col) as Color

	var torso_h: float = 0.48 * _scale_y
	var upper_arm_len: float = 0.295 * _scale_y
	var forearm_len: float = 0.265 * _scale_y
	var shoulder_half_x: float = 0.205 * sh_scale * _scale_y
	var hip_half_x: float = 0.105 * hip_scale * _scale_y
	var chest_w: float = 0.34 * sh_scale * _scale_y
	var chest_d: float = 0.195 * _scale_y
	var head_r: float = 0.104 * clampf(_scale_y, 0.93, 1.05)

	var mat_suit := _get_mat("suit_" + crew_id, suit_col, 0.68, 0.02)
	var mat_accent := _get_mat("acc_" + crew_id, accent_col, 0.60, 0.05)
	var mat_stripe := _get_mat("stripe_" + stripe_col.to_html(false), stripe_col, 0.52, 0.06)
	var mat_trim := _get_mat("trim_" + trim_col.to_html(false), trim_col, 0.58, 0.05)
	var mat_skin := _get_mat("skin_" + skin_col.to_html(false), skin_col, 0.56, 0.0)
	var mat_hair := _get_mat("hair_" + hair_col.to_html(false), hair_col, 0.72, 0.02)
	var mat_joint := _get_mat("joint_slate", Color(0.20, 0.22, 0.26), 0.46, 0.28)
	var mat_boot := _get_mat("boot_dark", Color(0.16, 0.14, 0.13), 0.74, 0.06)
	var mat_eye := _get_mat("eye_dark", Color(0.10, 0.11, 0.13), 0.28, 0.08)

	# --- PELVIS ---
	pelvis = Node3D.new()
	pelvis.name = "Pelvis"
	pelvis.position = Vector3(0.0, _stand_pelvis_y, 0.0)
	add_child(pelvis)
	_add_part(pelvis, "PelvisMesh", _box_mesh(), Vector3(chest_w * 0.88, 0.14 * _scale_y, chest_d * 0.94), Vector3(0.0, 0.02 * _scale_y, 0.0), mat_accent)
	_add_part(pelvis, "BeltBand", _box_mesh(), Vector3(chest_w * 0.91, 0.042 * _scale_y, chest_d * 0.98), Vector3(0.0, 0.075 * _scale_y, 0.0), mat_joint)

	# --- TORSO ---
	torso = Node3D.new()
	torso.name = "Torso"
	torso.position = Vector3(0.0, 0.085 * _scale_y, 0.0)
	pelvis.add_child(torso)
	_add_part(torso, "TorsoCore", _box_mesh(), Vector3(chest_w * 0.92, torso_h * 0.82, chest_d * 0.94), Vector3(0.0, torso_h * 0.44, 0.0), mat_suit)
	# Tailored shoulder yoke & collar
	_add_part(torso, "ShoulderYoke", _box_mesh(), Vector3(chest_w * 1.06, 0.11 * _scale_y, chest_d * 0.96), Vector3(0.0, torso_h * 0.82, 0.0), mat_trim)
	_add_part(torso, "CollarRing", _cyl_mesh(), Vector3(0.115 * _scale_y, 0.055 * _scale_y, 0.115 * _scale_y), Vector3(0.0, torso_h * 0.95, 0.0), mat_trim)
	# Hab-colored jumpsuit identity chest stripe + side trim
	_add_part(torso, "HabChestStripe", _box_mesh(), Vector3(chest_w * 0.95, 0.068 * _scale_y, chest_d * 0.98), Vector3(0.0, torso_h * 0.62, 0.0), mat_stripe)
	_add_part(torso, "HabChestPatch", _box_mesh(), Vector3(0.075 * _scale_y, 0.045 * _scale_y, 0.014), Vector3(-chest_w * 0.24, torso_h * 0.72, -chest_d * 0.48), mat_stripe)

	# BackSocket (for Mateo's slung acoustic guitar)
	back_socket = Node3D.new()
	back_socket.name = "BackSocket"
	back_socket.position = Vector3(0.02, torso_h * 0.48, chest_d * 0.56)
	back_socket.rotation_degrees = Vector3(0.0, 0.0, -24.0)
	torso.add_child(back_socket)

	# --- HEAD ---
	head = Node3D.new()
	head.name = "Head"
	head.position = Vector3(0.0, torso_h + 0.03 * _scale_y, 0.0)
	torso.add_child(head)
	_add_part(head, "Neck", _cyl_mesh(), Vector3(0.088 * _scale_y, 0.085 * _scale_y, 0.088 * _scale_y), Vector3(0.0, 0.03 * _scale_y, 0.0), mat_skin)
	var head_cy: float = 0.055 * _scale_y + head_r * 1.05
	_add_part(head, "Cranium", _sphere_mesh(), Vector3(head_r * 1.82, head_r * 2.15, head_r * 1.98), Vector3(0.0, head_cy, 0.0), mat_skin)
	# Facial readability markers facing local -Z (nose bridge, brow/eyes, ears)
	_add_part(head, "NoseBridge", _box_mesh(), Vector3(0.024, 0.042, 0.032), Vector3(0.0, head_cy - 0.008, -head_r * 0.98), mat_skin)
	_add_part(head, "EyeL", _box_mesh(), Vector3(0.026, 0.015, 0.012), Vector3(-0.034, head_cy + 0.016, -head_r * 0.92), mat_eye)
	_add_part(head, "EyeR", _box_mesh(), Vector3(0.026, 0.015, 0.012), Vector3(0.034, head_cy + 0.016, -head_r * 0.92), mat_eye)
	_add_part(head, "BrowL", _box_mesh(), Vector3(0.034, 0.010, 0.014), Vector3(-0.035, head_cy + 0.034, -head_r * 0.93), mat_hair)
	_add_part(head, "BrowR", _box_mesh(), Vector3(0.034, 0.010, 0.014), Vector3(0.035, head_cy + 0.034, -head_r * 0.93), mat_hair)
	_build_hair_cap(head, head_cy, head_r, hair_style, mat_hair)

	# --- ARMS (LEFT & RIGHT) ---
	var arm_r: float = 0.044 * _scale_y
	var wrist_r: float = 0.036 * _scale_y
	var arm_l_nodes := _build_arm("L", -shoulder_half_x, torso_h * 0.86, upper_arm_len, forearm_len, arm_r, wrist_r, mat_suit, mat_joint, mat_skin, mat_stripe)
	shoulder_l = arm_l_nodes["shoulder"] as Node3D
	upper_arm_l = arm_l_nodes["upper"] as Node3D
	elbow_l = arm_l_nodes["elbow"] as Node3D
	forearm_l = arm_l_nodes["forearm"] as Node3D
	prop_socket_l = arm_l_nodes["socket"] as Node3D

	var arm_r_nodes := _build_arm("R", shoulder_half_x, torso_h * 0.86, upper_arm_len, forearm_len, arm_r, wrist_r, mat_suit, mat_joint, mat_skin, mat_stripe)
	shoulder_r = arm_r_nodes["shoulder"] as Node3D
	upper_arm_r = arm_r_nodes["upper"] as Node3D
	elbow_r = arm_r_nodes["elbow"] as Node3D
	forearm_r = arm_r_nodes["forearm"] as Node3D
	prop_socket_r = arm_r_nodes["socket"] as Node3D

	# --- LEGS (LEFT & RIGHT) ---
	var thigh_rad: float = 0.064 * _scale_y
	var shin_rad: float = 0.052 * _scale_y
	var leg_l_nodes := _build_leg("L", -hip_half_x, thigh_len, shin_len, foot_h, thigh_rad, shin_rad, mat_accent, mat_joint, mat_boot)
	hip_l = leg_l_nodes["hip"] as Node3D
	thigh_l = leg_l_nodes["thigh"] as Node3D
	knee_l = leg_l_nodes["knee"] as Node3D
	shin_l = leg_l_nodes["shin"] as Node3D
	foot_l = leg_l_nodes["foot"] as Node3D

	var leg_r_nodes := _build_leg("R", hip_half_x, thigh_len, shin_len, foot_h, thigh_rad, shin_rad, mat_accent, mat_joint, mat_boot)
	hip_r = leg_r_nodes["hip"] as Node3D
	thigh_r = leg_r_nodes["thigh"] as Node3D
	knee_r = leg_r_nodes["knee"] as Node3D
	shin_r = leg_r_nodes["shin"] as Node3D
	foot_r = leg_r_nodes["foot"] as Node3D

	# --- CARRIED PERSONAL PROPS ---
	_build_carried_props()

	# --- OVERHEAD STATUS LABEL (direct child for exact backwards compatibility!) ---
	status_label = Label3D.new()
	status_label.name = "StatusLabel"
	status_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	status_label.font_size = 34
	status_label.pixel_size = 0.0044
	status_label.outline_size = 8
	status_label.modulate = Color(0.96, 0.97, 0.98)
	status_label.position = Vector3(0.0, height_m + 0.25, 0.0)
	status_label.text = "%s\nInitializing" % display_name
	add_child(status_label)

	set_activity_pose(POSE_IDLE, 1.0, 0.0, Vector3.INF)


func _build_realistic_rig(display_name: String, asset_cfg: Dictionary) -> bool:
	var glb_path: String = str(asset_cfg.get("glb", ""))
	var tex_dir: String = str(asset_cfg.get("tex_dir", ""))
	if glb_path.is_empty():
		return false

	var rig_inst: Node3D = GlbAssetCacheScript.instantiate_glb(glb_path)
	if rig_inst == null:
		push_warning("ArticulatedCrewPuppet: failed to load realistic GLB '%s' for %s; falling back to procedural puppet" % [glb_path, crew_id])
		return false

	_realistic_rig = true
	height_m = float(asset_cfg.get("height", height_m))
	_scale_y = height_m / 1.76

	_rig_root = Node3D.new()
	_rig_root.name = "RealisticRigRoot"
	add_child(_rig_root)
	rig_inst.name = "Model"
	_rig_root.add_child(rig_inst)

	# Apply calibrated NpcUltraMaterials (skin SSS, eyes, Marschner hair, matte PBR fabrics!)
	NpcUltraMaterialsScript.apply(rig_inst, tex_dir)

	# Locate Skeleton3D, outfit mesh groups & facial blendshape targets in a single traversal
	_outfit_nodes.clear()
	for ok_v in OUTFIT_MESH_GROUPS.keys():
		_outfit_nodes[str(ok_v)] = [] as Array[MeshInstance3D]
	_eyes_closed_targets.clear()
	_smile_targets.clear()

	var mesh_to_outfit: Dictionary = {}
	for ok_v in OUTFIT_MESH_GROUPS.keys():
		var ok := str(ok_v)
		for mname_v in (OUTFIT_MESH_GROUPS[ok] as Array):
			mesh_to_outfit[str(mname_v)] = ok

	var stack: Array[Node] = [rig_inst]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is Skeleton3D and _skeleton == null:
			_skeleton = cur as Skeleton3D
		elif cur is MeshInstance3D:
			var mi := cur as MeshInstance3D
			if mesh_to_outfit.has(mi.name):
				var okey: String = str(mesh_to_outfit[mi.name])
				(_outfit_nodes[okey] as Array).append(mi)
			if mi.mesh != null:
				var ec_idx: int = mi.find_blend_shape_by_name("eyes_closed")
				if ec_idx >= 0:
					_eyes_closed_targets.append({"mesh": mi, "idx": ec_idx})
				var sm_idx: int = mi.find_blend_shape_by_name("smile_warm")
				if sm_idx >= 0:
					_smile_targets.append({"mesh": mi, "idx": sm_idx})
		for ch in cur.get_children():
			stack.append(ch)

	if _skeleton == null:
		push_warning("ArticulatedCrewPuppet: no Skeleton3D in '%s' for %s" % [glb_path, crew_id])
		_rig_root.queue_free()
		_rig_root = null
		_realistic_rig = false
		return false

	# Cache 53-bone `rig.game_engine` indices & rest origins (0 string lookups in _process!)
	_bi_pelvis = _skeleton.find_bone("pelvis")
	_bi_spine01 = _skeleton.find_bone("spine_01")
	_bi_spine02 = _skeleton.find_bone("spine_02")
	_bi_spine03 = _skeleton.find_bone("spine_03")
	_bi_neck01 = _skeleton.find_bone("neck_01")
	_bi_head = _skeleton.find_bone("head")
	_bi_clav_l = _skeleton.find_bone("clavicle_l")
	_bi_uarm_l = _skeleton.find_bone("upperarm_l")
	_bi_larm_l = _skeleton.find_bone("lowerarm_l")
	_bi_hand_l = _skeleton.find_bone("hand_l")
	_bi_clav_r = _skeleton.find_bone("clavicle_r")
	_bi_uarm_r = _skeleton.find_bone("upperarm_r")
	_bi_larm_r = _skeleton.find_bone("lowerarm_r")
	_bi_hand_r = _skeleton.find_bone("hand_r")
	_bi_thigh_l = _skeleton.find_bone("thigh_l")
	_bi_calf_l = _skeleton.find_bone("calf_l")
	_bi_foot_l = _skeleton.find_bone("foot_l")
	_bi_thigh_r = _skeleton.find_bone("thigh_r")
	_bi_calf_r = _skeleton.find_bone("calf_r")
	_bi_foot_r = _skeleton.find_bone("foot_r")

	if _bi_pelvis >= 0:
		_b_pelvis_rest_pos = _skeleton.get_bone_global_rest(_bi_pelvis).origin
	if _bi_head >= 0:
		_b_head_rest_pos = _skeleton.get_bone_global_rest(_bi_head).origin
	_sk_pel_pos = _b_pelvis_rest_pos

	# One-time defensive skin-weight sanitizer for Outfit_* meshes (fixes stray arm-bone weights on lower pant legs in-memory!)
	for ok_v in _outfit_nodes.keys():
		for mi_v in (_outfit_nodes[ok_v] as Array):
			if mi_v is MeshInstance3D:
				_sanitize_outfit_skin_weights(mi_v as MeshInstance3D, _skeleton)

	# Lightweight invisible mirror pivots preserving 100% compatibility with test_crew_routines_and_lighting.gd
	# (Pelvis, Cranium, HipL, etc. are synced live to Skeleton3D poses!)
	pelvis = Node3D.new()
	pelvis.name = "Pelvis"
	pelvis.position = _b_pelvis_rest_pos
	add_child(pelvis)

	torso = Node3D.new()
	torso.name = "Torso"
	pelvis.add_child(torso)

	back_socket = Node3D.new()
	back_socket.name = "BackSocket"
	torso.add_child(back_socket)

	head = Node3D.new()
	head.name = "Head"
	head.position = _b_head_rest_pos - _b_pelvis_rest_pos
	torso.add_child(head)

	_cranium_mirror = Node3D.new()
	_cranium_mirror.name = "Cranium"
	_cranium_mirror.position = Vector3(0.0, 0.075, 0.0)
	head.add_child(_cranium_mirror)

	shoulder_l = _make_mirror("ShoulderL", torso)
	upper_arm_l = _make_mirror("UpperArmL", shoulder_l)
	elbow_l = _make_mirror("ElbowL", upper_arm_l)
	forearm_l = _make_mirror("ForearmL", elbow_l)

	shoulder_r = _make_mirror("ShoulderR", torso)
	upper_arm_r = _make_mirror("UpperArmR", shoulder_r)
	elbow_r = _make_mirror("ElbowR", upper_arm_r)
	forearm_r = _make_mirror("ForearmR", elbow_r)

	hip_l = _make_mirror("HipL", pelvis)
	thigh_l = _make_mirror("ThighL", hip_l)
	knee_l = _make_mirror("KneeL", thigh_l)
	shin_l = _make_mirror("ShinL", knee_l)
	foot_l = _make_mirror("FootL", shin_l)

	hip_r = _make_mirror("HipR", pelvis)
	thigh_r = _make_mirror("ThighR", hip_r)
	knee_r = _make_mirror("KneeR", thigh_r)
	shin_r = _make_mirror("ShinR", knee_r)
	foot_r = _make_mirror("FootR", shin_r)

	# Mount PropSocketR / PropSocketL directly onto live BoneAttachment3D hand bones!
	if _bi_hand_r >= 0:
		var ba_r := BoneAttachment3D.new()
		ba_r.name = "HandAttachmentR"
		ba_r.bone_name = "hand_r"
		_skeleton.add_child(ba_r)
		prop_socket_r = Node3D.new()
		prop_socket_r.name = "PropSocketR"
		prop_socket_r.position = Vector3(-0.015, -0.045, -0.055)
		ba_r.add_child(prop_socket_r)
	else:
		prop_socket_r = _make_mirror("PropSocketR", forearm_r)

	if _bi_hand_l >= 0:
		var ba_l := BoneAttachment3D.new()
		ba_l.name = "HandAttachmentL"
		ba_l.bone_name = "hand_l"
		_skeleton.add_child(ba_l)
		prop_socket_l = Node3D.new()
		prop_socket_l.name = "PropSocketL"
		prop_socket_l.position = Vector3(0.015, -0.045, -0.055)
		ba_l.add_child(prop_socket_l)
	else:
		prop_socket_l = _make_mirror("PropSocketL", forearm_l)

	_build_carried_props()
	set_outfit("work")

	# Direct child overhead StatusLabel (same API as procedural puppets)
	status_label = Label3D.new()
	status_label.name = "StatusLabel"
	status_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	status_label.font_size = 34
	status_label.pixel_size = 0.0044
	status_label.outline_size = 8
	status_label.modulate = Color(0.96, 0.97, 0.98)
	status_label.position = Vector3(0.0, height_m + 0.25, 0.0)
	status_label.text = "%s\nInitializing" % display_name
	add_child(status_label)

	set_activity_pose(POSE_IDLE, 1.0, 0.0, Vector3.INF)
	return true


func _make_mirror(n_name: String, parent: Node3D) -> Node3D:
	var n := Node3D.new()
	n.name = n_name
	parent.add_child(n)
	return n


func _sanitize_outfit_skin_weights(mi: MeshInstance3D, skel: Skeleton3D) -> void:
	## Repairs any stray arm-bone vertex weights accidentally assigned to lower pant legs (y < 0.65 m)
	## once at load time (zero runtime overhead, preserves original materials & blendshapes).
	if mi == null or mi.mesh == null or skel == null:
		return
	if not (mi.mesh is ArrayMesh):
		return
	var arm_bones: Dictionary = {}
	for bname in ["upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r"]:
		var bi: int = skel.find_bone(bname)
		if bi >= 0:
			arm_bones[bi] = true
	if arm_bones.is_empty() or _bi_calf_l < 0 or _bi_calf_r < 0:
		return

	var src_mesh: ArrayMesh = mi.mesh as ArrayMesh
	var surf_cnt: int = src_mesh.get_surface_count()
	var needs_rebuild: bool = false
	var cached_surfs: Array[Dictionary] = []

	for si in range(surf_cnt):
		var arrs: Array = src_mesh.surface_get_arrays(si)
		var verts: PackedVector3Array = arrs[Mesh.ARRAY_VERTEX] as PackedVector3Array
		var bones: PackedInt32Array = arrs[Mesh.ARRAY_BONES] as PackedInt32Array
		var weights: PackedFloat32Array = arrs[Mesh.ARRAY_WEIGHTS] as PackedFloat32Array
		var mat: Material = src_mesh.surface_get_material(si)
		var prim: Mesh.PrimitiveType = src_mesh.surface_get_primitive_type(si)
		var modified: bool = false
		if not verts.is_empty() and not bones.is_empty() and bones.size() == weights.size():
			var bpc: int = bones.size() / verts.size()
			for vi in range(verts.size()):
				var v: Vector3 = verts[vi]
				if v.y >= 0.65:
					continue
				for k in range(bpc):
					var idx_bw: int = vi * bpc + k
					if weights[idx_bw] > 0.001 and arm_bones.has(bones[idx_bw]):
						var target_bi: int = (_bi_thigh_l if v.y >= 0.48 else _bi_calf_l) if v.x < 0.0 else (_bi_thigh_r if v.y >= 0.48 else _bi_calf_r)
						if target_bi >= 0:
							bones[idx_bw] = target_bi
							modified = true
		if modified:
			arrs[Mesh.ARRAY_BONES] = bones
			needs_rebuild = true
		cached_surfs.append({"arrs": arrs, "mat": mat, "prim": prim, "override": mi.get_surface_override_material(si)})

	if not needs_rebuild:
		return
	var new_mesh := ArrayMesh.new()
	for si in range(cached_surfs.size()):
		var sd: Dictionary = cached_surfs[si]
		new_mesh.add_surface_from_arrays(sd["prim"] as Mesh.PrimitiveType, sd["arrs"] as Array)
		if sd["mat"] != null:
			new_mesh.surface_set_material(si, sd["mat"] as Material)
	mi.mesh = new_mesh
	for si in range(cached_surfs.size()):
		var ov: Material = cached_surfs[si]["override"] as Material
		if ov != null:
			mi.set_surface_override_material(si, ov)


func _build_hair_cap(parent: Node3D, cy: float, r: float, style: String, mat: Material) -> void:
	# Base fitted hair silhouette over crown & back of skull
	_add_part(parent, "HairCap", _sphere_mesh(), Vector3(r * 1.94, r * 1.50, r * 2.02), Vector3(0.0, cy + r * 0.42, r * 0.14), mat)
	match style:
		"bun":
			_add_part(parent, "HairBun", _sphere_mesh(), Vector3(r * 0.95, r * 0.90, r * 0.95), Vector3(0.0, cy + r * 0.25, r * 1.15), mat)
		"low_bun":
			_add_part(parent, "HairLowBun", _sphere_mesh(), Vector3(r * 0.92, r * 0.85, r * 0.90), Vector3(0.0, cy - r * 0.22, r * 1.08), mat)
		"high_knot":
			_add_part(parent, "HairKnot", _sphere_mesh(), Vector3(r * 0.86, r * 0.86, r * 0.86), Vector3(0.0, cy + r * 0.95, r * 0.62), mat)
		"ponytail":
			var pt := _add_part(parent, "HairPonytail", _cyl_mesh(), Vector3(r * 0.56, r * 1.65, r * 0.56), Vector3(0.0, cy - r * 0.40, r * 1.12), mat)
			pt.rotation.x = 0.22
		"bob":
			_add_part(parent, "HairBobL", _box_mesh(), Vector3(r * 0.45, r * 1.45, r * 1.25), Vector3(-r * 0.86, cy - r * 0.18, r * 0.18), mat)
			_add_part(parent, "HairBobR", _box_mesh(), Vector3(r * 0.45, r * 1.45, r * 1.25), Vector3(r * 0.86, cy - r * 0.18, r * 0.18), mat)
			_add_part(parent, "HairBobBack", _box_mesh(), Vector3(r * 1.75, r * 1.42, r * 0.55), Vector3(0.0, cy - r * 0.20, r * 0.82), mat)
		"wavy_crop":
			_add_part(parent, "HairCrest", _box_mesh(), Vector3(r * 1.65, r * 0.58, r * 1.65), Vector3(0.0, cy + r * 0.92, -r * 0.05), mat)
		"short_part":
			_add_part(parent, "HairPart", _box_mesh(), Vector3(r * 1.68, r * 0.46, r * 1.62), Vector3(r * 0.08, cy + r * 0.90, -r * 0.06), mat)
		"fade":
			_add_part(parent, "HairTopFade", _cyl_mesh(), Vector3(r * 1.56, r * 0.45, r * 1.62), Vector3(0.0, cy + r * 0.92, 0.0), mat)
		_:
			pass


func _build_arm(
	side: String, sx: float, sy: float, u_len: float, f_len: float,
	arm_r: float, wrist_r: float, mat_suit: Material, mat_joint: Material, mat_skin: Material, mat_stripe: Material
) -> Dictionary:
	var sh := Node3D.new()
	sh.name = "Shoulder" + side
	sh.position = Vector3(sx, sy, 0.0)
	torso.add_child(sh)
	_add_part(sh, "ShoulderCap" + side, _sphere_mesh(), Vector3(arm_r * 2.2, arm_r * 2.2, arm_r * 2.2), Vector3.ZERO, mat_joint)

	var ua := Node3D.new()
	ua.name = "UpperArm" + side
	sh.add_child(ua)
	_add_part(ua, "UpperArmMesh" + side, _cyl_mesh(), Vector3(arm_r * 2.0, u_len, arm_r * 2.0), Vector3(0.0, -u_len * 0.5, 0.0), mat_suit)
	_add_part(ua, "SleeveStripe" + side, _cyl_mesh(), Vector3(arm_r * 2.08, 0.036, arm_r * 2.08), Vector3(0.0, -u_len * 0.28, 0.0), mat_stripe)

	var elb := Node3D.new()
	elb.name = "Elbow" + side
	elb.position = Vector3(0.0, -u_len, 0.0)
	ua.add_child(elb)
	_add_part(elb, "ElbowJoint" + side, _sphere_mesh(), Vector3(arm_r * 1.75, arm_r * 1.75, arm_r * 1.75), Vector3.ZERO, mat_joint)

	var fa := Node3D.new()
	fa.name = "Forearm" + side
	elb.add_child(fa)
	_add_part(fa, "ForearmMesh" + side, _cyl_mesh(), Vector3(wrist_r * 2.05, f_len, wrist_r * 2.05), Vector3(0.0, -f_len * 0.5, 0.0), mat_suit)
	_add_part(fa, "HandMesh" + side, _box_mesh(), Vector3(0.056, 0.095, 0.036), Vector3(0.0, -f_len - 0.042, 0.0), mat_skin)

	var sock := Node3D.new()
	sock.name = "PropSocket" + side
	sock.position = Vector3(0.0, -f_len - 0.055, -0.025)
	fa.add_child(sock)

	return {"shoulder": sh, "upper": ua, "elbow": elb, "forearm": fa, "socket": sock}


func _build_leg(
	side: String, hx: float, t_len: float, s_len: float, f_h: float,
	thigh_rad: float, shin_rad: float, mat_pants: Material, mat_joint: Material, mat_boot: Material
) -> Dictionary:
	var hip := Node3D.new()
	hip.name = "Hip" + side
	hip.position = Vector3(hx, -0.025 * _scale_y, 0.0)
	pelvis.add_child(hip)
	_add_part(hip, "HipJoint" + side, _sphere_mesh(), Vector3(thigh_rad * 1.85, thigh_rad * 1.85, thigh_rad * 1.85), Vector3.ZERO, mat_joint)

	var th := Node3D.new()
	th.name = "Thigh" + side
	hip.add_child(th)
	_add_part(th, "ThighMesh" + side, _cyl_mesh(), Vector3(thigh_rad * 2.0, t_len, thigh_rad * 2.0), Vector3(0.0, -t_len * 0.5, 0.0), mat_pants)

	var kn := Node3D.new()
	kn.name = "Knee" + side
	kn.position = Vector3(0.0, -t_len, 0.0)
	th.add_child(kn)
	_add_part(kn, "KneeJoint" + side, _sphere_mesh(), Vector3(shin_rad * 2.0, shin_rad * 2.0, shin_rad * 2.0), Vector3.ZERO, mat_joint)

	var shn := Node3D.new()
	shn.name = "Shin" + side
	kn.add_child(shn)
	_add_part(shn, "ShinMesh" + side, _cyl_mesh(), Vector3(shin_rad * 2.0, s_len, shin_rad * 2.0), Vector3(0.0, -s_len * 0.5, 0.0), mat_pants)

	var ft := Node3D.new()
	ft.name = "Foot" + side
	ft.position = Vector3(0.0, -s_len, 0.0)
	shn.add_child(ft)
	_add_part(ft, "BootMesh" + side, _box_mesh(), Vector3(0.098, f_h, 0.235), Vector3(0.0, -f_h * 0.5, -0.045), mat_boot)

	return {"hip": hip, "thigh": th, "knee": kn, "shin": shn, "foot": ft}


func _build_carried_props() -> void:
	# 1. Pure-Blender Hollow Ceramic Mug (or Cal's Brushed-Steel Travel Thermos!) via GlbAssetCache
	var prop_mug := Node3D.new()
	prop_mug.name = "CarryMug"
	prop_mug.visible = false
	prop_socket_r.add_child(prop_mug)
	_prop_mug_root = prop_mug

	var is_cal := (crew_id == "cal")
	var vessel_path := DRINK_TRAVEL_THERMOS_GLB if is_cal else DRINK_CERAMIC_MUG_GLB
	var vessel_glb: Node3D = GlbAssetCacheScript.instantiate_glb(vessel_path)
	if vessel_glb != null:
		vessel_glb.name = "ThermosVisual" if is_cal else "MugVisual"
		if is_cal:
			# Cal grips the mid-barrel of his 18.6 cm brushed-steel travel thermos cleanly upright
			vessel_glb.position = Vector3(0.0, -0.088, -0.022)
			vessel_glb.rotation = Vector3.ZERO
		else:
			# Ceramic mug origin y=0 at bottom, height=0.098 m, handle along +X.
			# rot_y = -PI/2 maps +X handle -> +Z (back into fingers/palm) with barrel cleanly forward (-Z)!
			vessel_glb.position = Vector3(0.0, -0.050, -0.048)
			vessel_glb.rotation = Vector3(0.0, -PI * 0.5, 0.0)
		prop_mug.add_child(vessel_glb)

		# Keep 144 Hz shadow budget zero-cost & apply lightweight per-crew stoneware glaze tint (shares cached mesh & textures!)
		var tint_col: Color = CREW_MUG_TINTS.get(crew_id, Color(0.84, 0.48, 0.28)) as Color
		var stack: Array[Node] = [vessel_glb]
		while not stack.is_empty():
			var cur: Node = stack.pop_back()
			if cur is MeshInstance3D:
				var mi := cur as MeshInstance3D
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				if mi.name == "LiquidSurface":
					mi.visible = true
				elif not is_cal and mi.name == "MugBody":
					var base_mat: Material = mi.get_active_material(0)
					if base_mat is StandardMaterial3D:
						var tinted_mat := (base_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
						tinted_mat.albedo_color = tint_col
						mi.set_surface_override_material(0, tinted_mat)
			for ch in cur.get_children():
				stack.append(ch)
	else:
		# Graceful fallback if drinkware GLB missing
		var mug_mat := _get_mat("mug_cal" if is_cal else "mug_ceramic", Color(0.74, 0.78, 0.82) if is_cal else Color(0.86, 0.46, 0.24), 0.28, 0.78 if is_cal else 0.05)
		var coffee_mat := _get_mat("coffee_black", Color(0.08, 0.05, 0.03), 0.14, 0.05)
		var mug_h := 0.186 if is_cal else 0.098
		_add_part(prop_mug, "MugBody", _cyl_mesh(), Vector3(0.082, mug_h, 0.082), Vector3(0.0, -0.01, -0.04), mug_mat)
		_add_part(prop_mug, "CoffeeTop", _cyl_mesh(), Vector3(0.070, 0.008, 0.070), Vector3(0.0, mug_h * 0.42 - 0.01, -0.04), coffee_mat)
	_prop_nodes_r["mug"] = prop_mug

	# 2. Rugged Field Datapad / Clipboard
	var prop_tab := Node3D.new()
	prop_tab.name = "CarryTablet"
	prop_tab.visible = false
	prop_socket_r.add_child(prop_tab)
	var tab_body := _get_mat("tab_body", Color(0.14, 0.16, 0.20), 0.42, 0.15)
	var tab_scr := _get_mat("tab_scr", Color(0.14, 0.34, 0.44), 0.22, 0.05, Color(0.24, 0.76, 0.90), 0.85)
	_add_part(prop_tab, "TabChassis", _box_mesh(), Vector3(0.20, 0.022, 0.27), Vector3(-0.04, 0.0, -0.08), tab_body)
	_add_part(prop_tab, "TabScreen", _box_mesh(), Vector3(0.165, 0.008, 0.225), Vector3(-0.04, 0.012, -0.08), tab_scr)
	_prop_nodes_r["tablet"] = prop_tab

	# 3. Basalt Rock Core Specimen (Kwame / Mei / Tessa rockwool arc!)
	var prop_core := Node3D.new()
	prop_core.name = "CarryCore"
	prop_core.visible = false
	prop_socket_r.add_child(prop_core)
	var core_rock := _get_mat("core_basalt", Color(0.28, 0.25, 0.24), 0.88, 0.02)
	var core_vein := _get_mat("core_evap", Color(0.74, 0.68, 0.60), 0.72, 0.0)
	_add_part(prop_core, "CoreCyl", _cyl_mesh(), Vector3(0.068, 0.24, 0.068), Vector3(0.0, 0.0, -0.02), core_rock)
	_add_part(prop_core, "CoreVein", _cyl_mesh(), Vector3(0.071, 0.032, 0.071), Vector3(0.0, 0.025, -0.02), core_vein)
	_prop_nodes_r["core"] = prop_core

	# 4. Stage 5 Cleanout Push Broom
	var prop_broom := Node3D.new()
	prop_broom.name = "CarryBroom"
	prop_broom.visible = false
	prop_socket_r.add_child(prop_broom)
	var wood_m := _get_mat("broom_wood", Color(0.58, 0.42, 0.26), 0.62, 0.0)
	var brist_m := _get_mat("broom_bristle", Color(0.76, 0.56, 0.22), 0.85, 0.0)
	_add_part(prop_broom, "BroomShaft", _cyl_mesh(), Vector3(0.026, 1.32, 0.026), Vector3(0.0, -0.24, -0.05), wood_m)
	_add_part(prop_broom, "BroomHead", _box_mesh(), Vector3(0.36, 0.085, 0.09), Vector3(0.0, -0.90, -0.05), brist_m)
	_prop_nodes_r["broom"] = prop_broom

	# 4b. Hydration Sports Water Bottle (shared GlbAssetCache GLB, 0 extra VRAM!)
	var prop_bottle := Node3D.new()
	prop_bottle.name = "CarryWaterBottle"
	prop_bottle.visible = false
	prop_socket_r.add_child(prop_bottle)
	_prop_bottle_root = prop_bottle
	var bottle_glb: Node3D = GlbAssetCacheScript.instantiate_glb(DRINK_SPORTS_BOTTLE_GLB)
	if bottle_glb != null:
		bottle_glb.name = "WaterBottleVisual"
		bottle_glb.position = Vector3(0.0, -0.095, -0.022)
		prop_bottle.add_child(bottle_glb)
		var b_stack: Array[Node] = [bottle_glb]
		while not b_stack.is_empty():
			var cur_b: Node = b_stack.pop_back()
			if cur_b is MeshInstance3D:
				var bmi := cur_b as MeshInstance3D
				bmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				if bmi.name == "LiquidSurface":
					bmi.visible = true
			for ch_b in cur_b.get_children():
				b_stack.append(ch_b)
	else:
		var bot_m := _get_mat("bottle_fallback", Color(0.24, 0.54, 0.72), 0.32, 0.05)
		_add_part(prop_bottle, "BottleFallback", _cyl_mesh(), Vector3(0.072, 0.21, 0.072), Vector3(0.0, -0.01, -0.025), bot_m)
	_prop_nodes_r["water_bottle"] = prop_bottle

	# 4c. Ceramic Meal Bowl / Galley Tray (zero-VRAM shared primitives for meal prep & dish duty!)
	var prop_dish := Node3D.new()
	prop_dish.name = "CarryDish"
	prop_dish.visible = false
	prop_socket_r.add_child(prop_dish)
	_prop_dish_root = prop_dish
	var dish_cer_m := _get_mat("dish_ceramic", Color(0.88, 0.86, 0.82), 0.30, 0.02)
	var dish_food_m := _get_mat("dish_meal", Color(0.56, 0.40, 0.24), 0.68, 0.0)
	_add_part(prop_dish, "DishBowl", _cyl_mesh(), Vector3(0.18, 0.042, 0.18), Vector3(-0.02, 0.015, -0.075), dish_cer_m)
	_add_part(prop_dish, "DishFood", _cyl_mesh(), Vector3(0.145, 0.016, 0.145), Vector3(-0.02, 0.032, -0.075), dish_food_m)
	_prop_nodes_r["dish"] = prop_dish

	# 4d. Folded Terry Hand Towel (hygiene / towel-dry / gym sweat towel, zero extra VRAM!)
	var prop_towel := Node3D.new()
	prop_towel.name = "CarryTowel"
	prop_towel.visible = false
	prop_socket_r.add_child(prop_towel)
	var towel_m := _get_mat("prop_towel", Color(0.84, 0.86, 0.82), 0.94, 0.0)
	_add_part(prop_towel, "TowelFold", _box_mesh(), Vector3(0.14, 0.028, 0.17), Vector3(-0.01, -0.02, -0.045), towel_m)
	_prop_nodes_r["towel"] = prop_towel

	# 4e. Galley / Housekeeping Scrub Sponge (zero extra VRAM!)
	var prop_sponge := Node3D.new()
	prop_sponge.name = "CarrySponge"
	prop_sponge.visible = false
	prop_socket_r.add_child(prop_sponge)
	var spg_y := _get_mat("prop_sponge_y", Color(0.90, 0.78, 0.26), 0.86, 0.0)
	var spg_g := _get_mat("prop_sponge_g", Color(0.18, 0.48, 0.24), 0.92, 0.0)
	_add_part(prop_sponge, "SpongeFoam", _box_mesh(), Vector3(0.095, 0.028, 0.068), Vector3(0.0, -0.01, -0.04), spg_y)
	_add_part(prop_sponge, "SpongeScrub", _box_mesh(), Vector3(0.096, 0.010, 0.069), Vector3(0.0, 0.008, -0.04), spg_g)
	_prop_nodes_r["sponge"] = prop_sponge

	# 4f. Personal Toothbrush (morning / evening vanity brushing, zero extra VRAM!)
	var prop_tb := Node3D.new()
	prop_tb.name = "CarryToothbrush"
	prop_tb.visible = false
	prop_socket_r.add_child(prop_tb)
	var tb_h := _get_mat("prop_tb_handle", Color(0.24, 0.62, 0.68), 0.36, 0.04)
	var tb_b := _get_mat("prop_tb_bristle", Color(0.94, 0.96, 0.97), 0.72, 0.0)
	_add_part(prop_tb, "TBHandle", _box_mesh(), Vector3(0.012, 0.165, 0.012), Vector3(0.0, 0.02, -0.03), tb_h)
	_add_part(prop_tb, "TBBristle", _box_mesh(), Vector3(0.014, 0.026, 0.018), Vector3(0.0, 0.095, -0.038), tb_b)
	_prop_nodes_r["toothbrush"] = prop_tb

	# 5. Stage 6 Fitout Flat-Pack Crate (mounted on Torso front for two-handed carry)
	_prop_box_chest = Node3D.new()
	_prop_box_chest.name = "CarryBox"
	_prop_box_chest.visible = false
	_prop_box_chest.position = Vector3(0.0, 0.19 * _scale_y, -0.34)
	torso.add_child(_prop_box_chest)
	var box_m := _get_mat("fitout_crate", Color(0.64, 0.50, 0.34), 0.78, 0.0)
	var tape_m := _get_mat("fitout_tape", Color(0.84, 0.76, 0.56), 0.50, 0.0)
	_add_part(_prop_box_chest, "CrateBody", _box_mesh(), Vector3(0.42, 0.30, 0.32), Vector3.ZERO, box_m)
	_add_part(_prop_box_chest, "CrateTape", _box_mesh(), Vector3(0.43, 0.045, 0.33), Vector3.ZERO, tape_m)

	# 6. Mateo's Acoustic Guitar (slung on BackSocket when walking, front-held when PLAY_GUITAR!)
	if crew_id == "mateo":
		_prop_guitar_back = _build_guitar_mesh("CarryGuitarBack")
		_prop_guitar_back.visible = false
		back_socket.add_child(_prop_guitar_back)

		_prop_guitar_play = _build_guitar_mesh("CarryGuitarPlay")
		_prop_guitar_play.visible = false
		_prop_guitar_play.position = Vector3(0.04, 0.14 * _scale_y, -0.22)
		_prop_guitar_play.rotation_degrees = Vector3(8.0, 12.0, 68.0)
		torso.add_child(_prop_guitar_play)


func _build_guitar_mesh(node_name: String) -> Node3D:
	var g := Node3D.new()
	g.name = node_name
	var wood_m := _get_mat("gtr_wood", Color(0.68, 0.44, 0.24), 0.42, 0.04)
	var neck_m := _get_mat("gtr_neck", Color(0.18, 0.14, 0.12), 0.55, 0.02)
	var hole_m := _get_mat("gtr_hole", Color(0.06, 0.05, 0.04), 0.80, 0.0)
	_add_part(g, "GuitarLower", _cyl_mesh(), Vector3(0.33, 0.085, 0.33), Vector3(0.0, -0.18, 0.0), wood_m).rotation.x = PI * 0.5
	_add_part(g, "GuitarUpper", _cyl_mesh(), Vector3(0.25, 0.085, 0.25), Vector3(0.0, 0.0, 0.0), wood_m).rotation.x = PI * 0.5
	_add_part(g, "GuitarHole", _cyl_mesh(), Vector3(0.085, 0.012, 0.085), Vector3(0.0, -0.06, -0.044), hole_m).rotation.x = PI * 0.5
	_add_part(g, "GuitarNeck", _box_mesh(), Vector3(0.052, 0.48, 0.026), Vector3(0.0, 0.29, 0.0), neck_m)
	return g


func set_carried_prop(prop_kind: String) -> void:
	if current_prop == prop_kind:
		return
	current_prop = prop_kind
	_sync_prop_visibility()


func _sync_prop_visibility() -> void:
	for k: String in _prop_nodes_r.keys():
		var pn: Node3D = _prop_nodes_r[k] as Node3D
		if pn != null:
			pn.visible = (current_prop == k)
	if _prop_box_chest != null:
		_prop_box_chest.visible = (current_prop == "box" or current_pose == POSE_CARRY_BOX)
	if _prop_guitar_back != null and _prop_guitar_play != null:
		var has_gtr := (current_prop == "guitar")
		var playing := (has_gtr and current_pose == POSE_PLAY_GUITAR)
		_prop_guitar_play.visible = playing
		_prop_guitar_back.visible = (has_gtr and not playing)


func set_status_text(txt: String) -> void:
	if status_label != null and status_label.text != txt:
		status_label.text = txt


func set_activity_pose(pose_id: String, dt: float, speed: float = 0.0, look_target: Vector3 = Vector3.INF) -> void:
	var prev_pose := current_pose
	current_pose = pose_id
	if prev_pose != pose_id and (crew_id == "mateo" or pose_id == POSE_CARRY_BOX or prev_pose == POSE_CARRY_BOX):
		_sync_prop_visibility()

	var rate: float = 2.2
	match pose_id:
		POSE_WALK:
			rate = clampf(speed, 0.5, 2.5) * 5.6
		POSE_GYM_TREADMILL:
			rate = 10.2
		POSE_GYM_BIKE:
			rate = 6.8
		POSE_HYGIENE_VANITY:
			rate = 7.2
		POSE_GROOM_HAIR:
			rate = 5.2
		POSE_TOWEL_DRY:
			rate = 5.6
		POSE_COOK_PREP, POSE_WASH_DISHES:
			rate = 4.8
		POSE_CLEAN_WIPE:
			rate = 4.6
		POSE_MAKE_BED:
			rate = 3.6
		POSE_CHANGE_CLOTHES:
			rate = 3.2
		POSE_STRETCH_WAKE:
			rate = 1.6
		POSE_EAT_MEAL:
			rate = 2.4
		POSE_HYGIENE_TOILET:
			rate = 1.4
		POSE_PLAY_GUITAR:
			rate = 5.4
		POSE_SWEEP:
			rate = 3.8
		POSE_SLEEP_SUPINE, "SLEEP":
			rate = 0.85
		_:
			rate = 2.4
	_phase += maxf(0.0, dt) * rate
	var t: float = _phase + _phase_offset
	var s1: float = sin(t)
	var c1: float = cos(t)
	var s2: float = sin(t * 2.0)

	# Target joint transforms (local -Z is forward; +X rot swings downward limbs FORWARD!)
	var pel_pos := Vector3(0.0, _stand_pelvis_y, 0.0)
	var pel_rot := Vector3.ZERO
	var tor_rot := Vector3.ZERO
	var sh_l := Vector3(0.05, 0.0, -0.07)
	var elb_l := Vector3(0.18, 0.0, 0.0)
	var sh_r := Vector3(0.05, 0.0, 0.07)
	var elb_r := Vector3(0.18, 0.0, 0.0)
	var hp_l := Vector3.ZERO
	var kn_l := Vector3.ZERO
	var hp_r := Vector3.ZERO
	var kn_r := Vector3.ZERO
	var ft_l := Vector3.ZERO
	var ft_r := Vector3.ZERO
	var base_head_pitch: float = 0.0
	var base_head_yaw: float = 0.0

	match pose_id:
		POSE_WALK:
			var amp: float = clampf(speed / 1.25, 0.45, 1.15)
			pel_pos.y = _stand_pelvis_y + absf(s1) * 0.026 * amp
			tor_rot = Vector3(-0.05 * amp, -s1 * 0.065 * amp, 0.0)
			hp_l = Vector3(s1 * 0.44 * amp, 0.0, 0.0)
			hp_r = Vector3(-s1 * 0.44 * amp, 0.0, 0.0)
			kn_l = Vector3(-maxf(0.0, -c1) * 0.58 * amp - 0.06, 0.0, 0.0)
			kn_r = Vector3(-maxf(0.0, c1) * 0.58 * amp - 0.06, 0.0, 0.0)
			sh_l = Vector3(-s1 * 0.38 * amp, 0.0, -0.06)
			elb_l = Vector3(0.24 + maxf(0.0, -s1) * 0.22 * amp, 0.0, 0.0)
			if current_prop == "mug" or current_prop == "tablet" or current_prop == "core" or current_prop == "water_bottle" or current_prop == "dish":
				sh_r = Vector3(0.46 + s1 * 0.06, 0.0, 0.06)
				elb_r = Vector3(0.98 + c1 * 0.05, 0.0, 0.0)
			else:
				sh_r = Vector3(s1 * 0.38 * amp, 0.0, 0.06)
				elb_r = Vector3(0.24 + maxf(0.0, s1) * 0.22 * amp, 0.0, 0.0)

		POSE_SIT_DINING:
			pel_pos = Vector3(0.0, 0.51 * _scale_y, 0.04)
			tor_rot = Vector3(-0.07, 0.0, 0.0)
			hp_l = Vector3(1.48, 0.0, -0.05)
			hp_r = Vector3(1.48, 0.0, 0.05)
			kn_l = Vector3(-1.48, 0.0, 0.0)
			kn_r = Vector3(-1.48, 0.0, 0.0)
			sh_l = Vector3(0.54, 0.0, -0.08)
			elb_l = Vector3(1.06, 0.0, 0.0)
			var sip: float = maxf(0.0, sin(t * 0.45))
			sh_r = Vector3(0.62 + sip * 0.42, 0.0, 0.06)
			elb_r = Vector3(1.10 + sip * 0.52, 0.0, 0.0)
			base_head_pitch = -0.10 + sip * 0.08

		POSE_SIT_SOFA:
			pel_pos = Vector3(0.0, 0.46 * _scale_y, 0.06)
			tor_rot = Vector3(0.18, s1 * 0.03, 0.0)
			hp_l = Vector3(1.36, 0.0, -0.08)
			hp_r = Vector3(1.36, 0.0, 0.08)
			kn_l = Vector3(-1.22, 0.0, 0.0)
			kn_r = Vector3(-1.22, 0.0, 0.0)
			sh_l = Vector3(0.32, 0.0, -0.14)
			elb_l = Vector3(0.88, 0.0, 0.0)
			sh_r = Vector3(0.32, 0.0, 0.14)
			elb_r = Vector3(0.88, 0.0, 0.0)
			base_head_yaw = sin(t * 0.35) * 0.14

		POSE_SIT_GAME:
			pel_pos = Vector3(0.0, 0.51 * _scale_y, 0.04)
			tor_rot = Vector3(-0.16, sin(t * 0.5) * 0.06, 0.0)
			hp_l = Vector3(1.48, 0.0, -0.06)
			hp_r = Vector3(1.48, 0.0, 0.06)
			kn_l = Vector3(-1.48, 0.0, 0.0)
			kn_r = Vector3(-1.48, 0.0, 0.0)
			sh_l = Vector3(0.64, 0.0, -0.10)
			elb_l = Vector3(1.22, 0.0, 0.0)
			var play_card: float = maxf(0.0, sin(t * 0.72))
			sh_r = Vector3(0.68 + play_card * 0.36, 0.0, 0.08)
			elb_r = Vector3(1.12 - play_card * 0.34, 0.0, 0.0)
			base_head_pitch = -0.22
			base_head_yaw = sin(t * 0.42) * 0.18

		POSE_SIT_DESK:
			pel_pos = Vector3(0.0, 0.51 * _scale_y, 0.04)
			tor_rot = Vector3(-0.11, 0.0, 0.0)
			hp_l = Vector3(1.48, 0.0, -0.05)
			hp_r = Vector3(1.48, 0.0, 0.05)
			kn_l = Vector3(-1.48, 0.0, 0.0)
			kn_r = Vector3(-1.48, 0.0, 0.0)
			sh_l = Vector3(0.58 + s2 * 0.05, 0.0, -0.07)
			elb_l = Vector3(1.18 + c1 * 0.08, 0.0, 0.0)
			sh_r = Vector3(0.58 - s2 * 0.05, 0.0, 0.07)
			elb_r = Vector3(1.18 - c1 * 0.08, 0.0, 0.0)
			base_head_pitch = -0.14
			base_head_yaw = sin(t * 0.55) * 0.14

		POSE_WORK_BENCH:
			tor_rot = Vector3(-0.15, sin(t * 0.5) * 0.05, 0.0)
			sh_l = Vector3(0.66 + s1 * 0.08, 0.0, -0.08)
			elb_l = Vector3(0.96 + c1 * 0.12, 0.0, 0.0)
			sh_r = Vector3(0.70 - s1 * 0.12, 0.0, 0.08)
			elb_r = Vector3(0.92 - c1 * 0.14, 0.0, 0.0)
			base_head_pitch = -0.20

		POSE_WORK_CNC:
			tor_rot = Vector3(-0.10, sin(t * 0.45) * 0.08, 0.0)
			sh_l = Vector3(0.62, 0.0, -0.10)
			elb_l = Vector3(1.12, 0.0, 0.0)
			sh_r = Vector3(0.76 + s1 * 0.16, 0.0, 0.08)
			elb_r = Vector3(0.86 + c1 * 0.16, 0.0, 0.0)
			base_head_pitch = -0.14
			base_head_yaw = sin(t * 0.65) * 0.22

		POSE_WORK_KILN:
			tor_rot = Vector3(-0.13, sin(t * 0.6) * 0.09, 0.0)
			hp_l = Vector3(0.06, 0.0, -0.06)
			hp_r = Vector3(-0.06, 0.0, 0.06)
			sh_l = Vector3(0.56 + c1 * 0.08, 0.0, -0.12)
			elb_l = Vector3(0.88, 0.0, 0.0)
			sh_r = Vector3(0.74 + s1 * 0.14, 0.0, 0.10)
			elb_r = Vector3(0.84 + s2 * 0.12, 0.0, 0.0)
			base_head_pitch = -0.16

		POSE_WORK_LAB:
			tor_rot = Vector3(-0.15, 0.0, 0.0)
			sh_l = Vector3(0.72, 0.0, -0.08)
			elb_l = Vector3(1.22, 0.0, 0.0)
			sh_r = Vector3(0.74 + s2 * 0.07, 0.0, 0.06)
			elb_r = Vector3(1.16 + sin(t * 3.1) * 0.15, 0.0, 0.0)
			base_head_pitch = -0.22

		POSE_HYGIENE_VANITY:
			tor_rot = Vector3(-0.14, sin(t * 0.35) * 0.04, 0.0)
			sh_l = Vector3(0.46, 0.0, -0.10)
			elb_l = Vector3(0.78, 0.0, 0.0)
			# Brisk recognizable brushing-teeth / face-washing right-arm stroke toward chin!
			sh_r = Vector3(1.16 + s1 * 0.08, 0.0, 0.08)
			elb_r = Vector3(1.62 + c1 * 0.18, 0.0, 0.0)
			base_head_pitch = -0.08 + s1 * 0.03

		POSE_HYGIENE_SHOWER:
			tor_rot = Vector3(0.04, sin(t * 0.5) * 0.06, 0.0)
			# Both hands raised washing hair / shoulders under rainhead
			sh_l = Vector3(1.72 + s1 * 0.24, 0.0, -0.24)
			elb_l = Vector3(1.52 + c1 * 0.20, 0.0, 0.0)
			sh_r = Vector3(1.72 - s1 * 0.24, 0.0, 0.24)
			elb_r = Vector3(1.52 - c1 * 0.20, 0.0, 0.0)
			base_head_pitch = 0.18

		POSE_HYGIENE_TOILET:
			# Compact seated posture on North vacuum toilet cubicle (suppresses player look_target for privacy!)
			pel_pos = Vector3(0.0, 0.45 * _scale_y, 0.04)
			tor_rot = Vector3(-0.12, 0.0, 0.0)
			hp_l = Vector3(1.48, 0.0, -0.06)
			hp_r = Vector3(1.48, 0.0, 0.06)
			kn_l = Vector3(-1.52, 0.0, 0.0)
			kn_r = Vector3(-1.52, 0.0, 0.0)
			sh_l = Vector3(0.44, 0.0, -0.06)
			elb_l = Vector3(0.84, 0.0, 0.0)
			sh_r = Vector3(0.44, 0.0, 0.06)
			elb_r = Vector3(0.84, 0.0, 0.0)
			base_head_pitch = -0.14

		POSE_COOK_PREP:
			# Rhythmic two-hand stir / chop / dish-wash forearm cadence at galley stove or sink
			tor_rot = Vector3(-0.15, sin(t * 0.55) * 0.05, 0.0)
			sh_l = Vector3(0.62 + s1 * 0.07, 0.0, -0.10)
			elb_l = Vector3(1.04 + c1 * 0.14, 0.0, 0.0)
			sh_r = Vector3(0.72 + s2 * 0.12, 0.0, 0.08)
			elb_r = Vector3(1.12 + c1 * 0.22, 0.0, 0.0)
			base_head_pitch = -0.22

		POSE_GYM_TREADMILL:
			pel_pos.y = _stand_pelvis_y + absf(s1) * 0.055
			tor_rot = Vector3(-0.15, -s1 * 0.11, 0.0)
			hp_l = Vector3(s1 * 0.68, 0.0, 0.0)
			hp_r = Vector3(-s1 * 0.68, 0.0, 0.0)
			kn_l = Vector3(-maxf(0.0, -c1) * 1.05 - 0.12, 0.0, 0.0)
			kn_r = Vector3(-maxf(0.0, c1) * 1.05 - 0.12, 0.0, 0.0)
			sh_l = Vector3(-s1 * 0.68, 0.0, -0.08)
			elb_l = Vector3(1.48, 0.0, 0.0)
			sh_r = Vector3(s1 * 0.68, 0.0, 0.08)
			elb_r = Vector3(1.48, 0.0, 0.0)

		POSE_GYM_BIKE:
			pel_pos = Vector3(0.0, 0.62 * _scale_y, 0.04)
			tor_rot = Vector3(-0.34, 0.0, 0.0)
			hp_l = Vector3(0.82 + s1 * 0.52, 0.0, -0.04)
			kn_l = Vector3(-1.02 - c1 * 0.48, 0.0, 0.0)
			hp_r = Vector3(0.82 - s1 * 0.52, 0.0, 0.04)
			kn_r = Vector3(-1.02 + c1 * 0.48, 0.0, 0.0)
			sh_l = Vector3(0.96, 0.0, -0.08)
			elb_l = Vector3(0.32, 0.0, 0.0)
			sh_r = Vector3(0.96, 0.0, 0.08)
			elb_r = Vector3(0.32, 0.0, 0.0)
			base_head_pitch = 0.18

		POSE_PLAY_GUITAR:
			pel_pos = Vector3(0.0, 0.48 * _scale_y, 0.05)
			tor_rot = Vector3(0.06, 0.06, 0.0)
			hp_l = Vector3(1.38, 0.0, -0.08)
			hp_r = Vector3(1.38, 0.0, 0.08)
			kn_l = Vector3(-1.26, 0.0, 0.0)
			kn_r = Vector3(-1.26, 0.0, 0.0)
			# Left hand fretting guitar neck, right forearm strumming!
			sh_l = Vector3(0.58 + sin(t * 0.4) * 0.08, 0.0, -0.26)
			elb_l = Vector3(1.34, 0.0, 0.0)
			sh_r = Vector3(0.46, 0.0, 0.14)
			elb_r = Vector3(1.18 + s1 * 0.30, 0.0, 0.0)
			base_head_pitch = -0.10 + absf(s1) * 0.05

		POSE_SWEEP:
			tor_rot = Vector3(-0.22, s1 * 0.24, 0.0)
			hp_l = Vector3(0.10, 0.0, -0.07)
			hp_r = Vector3(-0.10, 0.0, 0.07)
			sh_l = Vector3(0.72 + s1 * 0.22, 0.0, -0.14)
			elb_l = Vector3(0.76 - s1 * 0.16, 0.0, 0.0)
			sh_r = Vector3(0.58 - s1 * 0.22, 0.0, 0.12)
			elb_r = Vector3(0.88 + s1 * 0.16, 0.0, 0.0)
			base_head_pitch = -0.26

		POSE_CARRY_BOX:
			tor_rot = Vector3(0.07, 0.0, 0.0)
			sh_l = Vector3(0.68, 0.0, -0.16)
			elb_l = Vector3(1.28, 0.0, 0.0)
			sh_r = Vector3(0.68, 0.0, 0.16)
			elb_r = Vector3(1.28, 0.0, 0.0)

		POSE_SLEEP_SUPINE, "SLEEP":
			# Supine face-up lengthwise along local +Z (pel_rot.x = +PI/2 maps +Y spine -> +Z head-on-pillow,
			# and -Z chest/face -> +Y facing ceiling!). Mattress top is ftop + 0.490 m (duvet top +0.550 m,
			# pillow center +0.555 m / top +0.628 m). Root sits at exact berth bed center (bed_cx, ftop, bed_cz).
			var sleep_z_off: float = clampf(0.72 - 0.760 * _scale_y, -0.06, 0.04)
			pel_pos = Vector3(0.0, 0.575, sleep_z_off)
			pel_rot = Vector3(PI * 0.5, 0.0, 0.0)
			# Subtle slow breathing ribcage lift, nestled snugly onto duvet/mattress
			tor_rot = Vector3(-0.02 + 0.016 * s1, 0.0, 0.0)
			# Natural relaxed supine leg posture resting cleanly on duvet (zero overhang)
			hp_l = Vector3(0.10, 0.0, -0.06)
			hp_r = Vector3(0.07, 0.0, 0.06)
			kn_l = Vector3(-0.18, 0.0, 0.0)
			kn_r = Vector3(-0.13, 0.0, 0.0)
			ft_l = Vector3(-0.24, 0.0, 0.0)
			ft_r = Vector3(-0.20, 0.0, 0.0)
			# Both arms resting comfortably flat along duvet (zero arms sticking up in the air!)
			sh_l = Vector3(0.02, 0.0, -0.10)
			elb_l = Vector3(0.08, 0.0, 0.06)
			sh_r = Vector3(0.04, 0.0, 0.12)
			elb_r = Vector3(0.10, 0.0, -0.12)
			# Slight pillow-cradled head elevation (-X pitch lifts cranium gently onto pillow!)
			base_head_pitch = -0.12
			base_head_yaw = 0.08 * sin(_phase_offset)

		POSE_CHAT:
			tor_rot = Vector3(-0.03, sin(t * 0.55) * 0.07, 0.0)
			sh_l = Vector3(0.46 + maxf(0.0, s1) * 0.34, 0.0, -0.14)
			elb_l = Vector3(1.08 + maxf(0.0, s1) * 0.24, 0.0, 0.0)
			sh_r = Vector3(0.52 + maxf(0.0, -s1) * 0.36, 0.0, 0.14)
			elb_r = Vector3(1.12 + maxf(0.0, -s1) * 0.24, 0.0, 0.0)
			base_head_pitch = sin(t * 1.45) * 0.09
			base_head_yaw = sin(t * 0.6) * 0.08

		POSE_STRETCH_WAKE:
			tor_rot = Vector3(0.09 + 0.04 * s1, sin(t * 0.4) * 0.05, 0.0)
			sh_l = Vector3(2.25 + 0.14 * s1, 0.0, -0.22)
			elb_l = Vector3(0.46 - 0.10 * s1, 0.0, 0.0)
			sh_r = Vector3(2.25 + 0.14 * s1, 0.0, 0.22)
			elb_r = Vector3(0.46 - 0.10 * s1, 0.0, 0.0)
			base_head_pitch = 0.16

		POSE_CHANGE_CLOTHES:
			tor_rot = Vector3(-0.06, sin(t * 0.85) * 0.14, 0.0)
			sh_l = Vector3(0.84 + s1 * 0.24, 0.0, -0.16)
			elb_l = Vector3(1.38 + c1 * 0.22, 0.0, 0.0)
			sh_r = Vector3(0.88 - s1 * 0.24, 0.0, 0.16)
			elb_r = Vector3(1.42 - c1 * 0.22, 0.0, 0.0)
			base_head_pitch = -0.16

		POSE_MAKE_BED:
			tor_rot = Vector3(-0.24 + s1 * 0.04, sin(t * 0.7) * 0.08, 0.0)
			hp_l = Vector3(0.06, 0.0, -0.04)
			hp_r = Vector3(0.06, 0.0, 0.04)
			kn_l = Vector3(-0.10, 0.0, 0.0)
			kn_r = Vector3(-0.10, 0.0, 0.0)
			sh_l = Vector3(0.76 + s1 * 0.14, -0.16, -0.06)
			elb_l = Vector3(0.74 - c1 * 0.12, 0.0, 0.0)
			sh_r = Vector3(0.80 - s1 * 0.14, 0.16, 0.06)
			elb_r = Vector3(0.76 + c1 * 0.12, 0.0, 0.0)
			base_head_pitch = -0.26

		POSE_EAT_MEAL:
			pel_pos = Vector3(0.0, 0.51 * _scale_y, 0.04)
			tor_rot = Vector3(-0.09, 0.0, 0.0)
			hp_l = Vector3(1.48, 0.0, -0.05)
			hp_r = Vector3(1.48, 0.0, 0.05)
			kn_l = Vector3(-1.48, 0.0, 0.0)
			kn_r = Vector3(-1.48, 0.0, 0.0)
			sh_l = Vector3(0.56, 0.0, -0.08)
			elb_l = Vector3(1.08, 0.0, 0.0)
			var bite: float = maxf(0.0, sin(t * 0.65))
			sh_r = Vector3(0.66 + bite * 0.44, 0.0, 0.06)
			elb_r = Vector3(1.14 + bite * 0.54, 0.0, 0.0)
			base_head_pitch = -0.14 + bite * 0.08

		POSE_WASH_DISHES:
			tor_rot = Vector3(-0.18, sin(t * 0.5) * 0.05, 0.0)
			sh_l = Vector3(0.72 + s1 * 0.08, 0.0, -0.12)
			elb_l = Vector3(1.16 + c1 * 0.14, 0.0, 0.0)
			sh_r = Vector3(0.78 + s2 * 0.10, 0.0, 0.10)
			elb_r = Vector3(1.22 + c1 * 0.20, 0.0, 0.0)
			base_head_pitch = -0.26

		POSE_CLEAN_WIPE:
			tor_rot = Vector3(-0.14, sin(t * 0.75) * 0.12, 0.0)
			sh_l = Vector3(0.42, 0.0, -0.10)
			elb_l = Vector3(0.84, 0.0, 0.0)
			sh_r = Vector3(0.84 + s1 * 0.18, 0.0, 0.10 + c1 * 0.20)
			elb_r = Vector3(0.78 + c1 * 0.16, 0.0, 0.0)
			base_head_pitch = -0.18

		POSE_GROOM_HAIR:
			tor_rot = Vector3(-0.04, sin(t * 0.45) * 0.05, 0.0)
			sh_l = Vector3(1.48 + s1 * 0.10, 0.0, -0.24)
			elb_l = Vector3(1.60, 0.0, 0.0)
			sh_r = Vector3(1.58 + s1 * 0.18, 0.0, 0.24)
			elb_r = Vector3(1.66 + c1 * 0.20, 0.0, 0.0)
			base_head_pitch = 0.04

		POSE_TOWEL_DRY:
			tor_rot = Vector3(-0.04, sin(t * 0.65) * 0.06, 0.0)
			sh_l = Vector3(0.46 + s1 * 0.12, -0.18, -0.06)
			elb_l = Vector3(1.06 + c1 * 0.12, 0.0, 0.0)
			sh_r = Vector3(0.54 - s1 * 0.12, 0.22, 0.06)
			elb_r = Vector3(1.16 - c1 * 0.12, 0.0, 0.0)
			base_head_pitch = -0.04

		_:
			# POSE_IDLE (gentle breathing + holding mug/bottle/dish/tablet cleanly if equipped)
			tor_rot = Vector3(sin(t * 0.7) * 0.018, 0.0, 0.0)
			if current_prop == "mug" or current_prop == "tablet" or current_prop == "core" or current_prop == "water_bottle" or current_prop == "dish":
				sh_r = Vector3(0.36, 0.28, 0.02)
				elb_r = Vector3(1.12, 0.0, 0.0)

	# Smooth Head Look-At (workstation, chat partner, or nearby player; privacy suppressed in sleep/shower/toilet/changing!)
	var is_supine := (pose_id == POSE_SLEEP_SUPINE or pose_id == "SLEEP")
	var suppress_look := (is_supine or pose_id == POSE_HYGIENE_SHOWER or pose_id == POSE_HYGIENE_TOILET or pose_id == POSE_CHANGE_CLOTHES)
	var target_yaw: float = base_head_yaw
	var target_pitch: float = base_head_pitch
	if not suppress_look and look_target != Vector3.INF and is_inside_tree():
		var head_ref_y: float = (_b_head_rest_pos.y if _realistic_rig else (pelvis.position.y + 0.56 * _scale_y))
		var head_world: Vector3 = global_position + Vector3(0.0, head_ref_y, 0.0)
		var delta_w: Vector3 = look_target - head_world
		var flat_len_sq: float = delta_w.x * delta_w.x + delta_w.z * delta_w.z
		if flat_len_sq > 0.04:
			var desired_world_yaw: float = atan2(-delta_w.x, -delta_w.z)
			var rel_yaw: float = wrapf(desired_world_yaw - global_rotation.y, -PI, PI)
			if absf(rel_yaw) < 1.35:
				target_yaw = clampf(rel_yaw, -0.88, 0.88)
				target_pitch = clampf(atan2(delta_w.y, sqrt(flat_len_sq)), -0.38, 0.36)

	var blend: float = 1.0 if (dt <= 0.0 or dt >= 0.45) else clampf(1.0 - exp(-dt * 11.0), 0.0, 1.0)
	var head_blend: float = 1.0 if (dt <= 0.0 or dt >= 0.45) else clampf(1.0 - exp(-dt * 8.0), 0.0, 1.0)
	_head_yaw = lerpf(_head_yaw, target_yaw, head_blend)
	_head_pitch = lerpf(_head_pitch, target_pitch, head_blend)

	if _realistic_rig and _skeleton != null:
		_apply_realistic_skeleton_pose(
			pose_id, is_supine, dt, blend, s1,
			pel_pos, pel_rot, tor_rot,
			sh_l, elb_l, sh_r, elb_r,
			hp_l, kn_l, hp_r, kn_r, ft_l, ft_r
		)
		return

	# Procedural articulated mannequin update (H1 & H3 crew)
	pelvis.position = pelvis.position.lerp(pel_pos, blend)
	pelvis.rotation = pelvis.rotation.lerp(pel_rot, blend)
	torso.rotation = torso.rotation.lerp(tor_rot, blend)
	shoulder_l.rotation = shoulder_l.rotation.lerp(sh_l, blend)
	elbow_l.rotation = elbow_l.rotation.lerp(elb_l, blend)
	shoulder_r.rotation = shoulder_r.rotation.lerp(sh_r, blend)
	elbow_r.rotation = elbow_r.rotation.lerp(elb_r, blend)
	hip_l.rotation = hip_l.rotation.lerp(hp_l, blend)
	knee_l.rotation = knee_l.rotation.lerp(kn_l, blend)
	hip_r.rotation = hip_r.rotation.lerp(hp_r, blend)
	knee_r.rotation = knee_r.rotation.lerp(kn_r, blend)
	foot_l.rotation = foot_l.rotation.lerp(ft_l, blend)
	foot_r.rotation = foot_r.rotation.lerp(ft_r, blend)
	head.rotation = Vector3(_head_pitch, _head_yaw, 0.0)

	# Keep carried mug, travel thermos, water bottle & meal dish level with gravity!
	var arm_pitch_x: float = torso.rotation.x + shoulder_r.rotation.x + elbow_r.rotation.x
	if _prop_mug_root != null and _prop_mug_root.visible:
		_prop_mug_root.rotation = Vector3(-arm_pitch_x, 0.0, 0.0)
	if _prop_bottle_root != null and _prop_bottle_root.visible:
		_prop_bottle_root.rotation = Vector3(-arm_pitch_x, 0.0, 0.0)
	if _prop_dish_root != null and _prop_dish_root.visible:
		_prop_dish_root.rotation = Vector3(-arm_pitch_x, 0.0, 0.0)


func _apply_realistic_skeleton_pose(
	pose_id: String, is_supine: bool, dt: float, blend: float, s1: float,
	pel_pos: Vector3, pel_rot: Vector3, tor_rot: Vector3,
	sh_l: Vector3, elb_l: Vector3, sh_r: Vector3, elb_r: Vector3,
	hp_l: Vector3, kn_l: Vector3, hp_r: Vector3, kn_r: Vector3, ft_l: Vector3, ft_r: Vector3
) -> void:
	## Fast, zero-allocation 53-bone `rig.game_engine` pose & blendshape driver.
	## All 53 rest bones have identity global basis (-Z forward, +Y up, -X left, +X right) in A-pose!
	var target_pel_pos: Vector3
	var target_pel_rot: Vector3 = pel_rot
	var target_tor_rot: Vector3 = tor_rot
	var t_sh_l: Vector3 = sh_l
	var t_elb_l: Vector3 = elb_l
	var t_sh_r: Vector3 = sh_r
	var t_elb_r: Vector3 = elb_r
	var t_hp_l: Vector3 = hp_l
	var t_kn_l: Vector3 = kn_l
	var t_hp_r: Vector3 = hp_r
	var t_kn_r: Vector3 = kn_r
	var t_ft_l: Vector3 = ft_l
	var t_ft_r: Vector3 = ft_r

	if is_supine:
		# Exact alignment under HabBedController Bedding_TuckedOccupied (covers z in [-0.96, +0.43], y_top ~ 0.778 m)
		# with cranium centered cleanly in Pillows_Occupied cradle (z = +0.715 m, y_cradle ~ 0.545 m)!
		var spine_to_cranium: float = (_b_head_rest_pos.y + 0.075) - _b_pelvis_rest_pos.y
		var pel_z: float = 0.715 - spine_to_cranium
		target_pel_pos = Vector3(0.0, 0.548, pel_z)
		target_pel_rot = Vector3(PI * 0.5, 0.0, 0.0)
		target_tor_rot = Vector3(-0.015 + 0.012 * s1, 0.0, 0.0)
		# Arms tucked flat at sides UNDER duvet (zero shoulder/hand poke-through!)
		t_sh_l = Vector3(-0.05, 0.0, 0.14)
		t_elb_l = Vector3(0.05, 0.0, 0.0)
		t_sh_r = Vector3(-0.05, 0.0, -0.14)
		t_elb_r = Vector3(0.05, 0.0, 0.0)
		# Legs relaxed flat under duvet with plantarflexed toes so boots/feet never poke through foot of sheet!
		t_hp_l = Vector3(0.04, 0.0, 0.02)
		t_hp_r = Vector3(0.03, 0.0, -0.02)
		t_kn_l = Vector3(-0.09, 0.0, 0.0)
		t_kn_r = Vector3(-0.07, 0.0, 0.0)
		t_ft_l = Vector3(-0.46, 0.0, 0.0)
		t_ft_r = Vector3(-0.44, 0.0, 0.0)
	else:
		# Map standing/seated pelvis height proportionally onto this character's exact skeleton leg length
		var pel_y_ratio: float = _b_pelvis_rest_pos.y / maxf(0.1, _stand_pelvis_y)
		if pel_pos.y < _stand_pelvis_y - 0.05:
			target_pel_pos = Vector3(_b_pelvis_rest_pos.x, pel_pos.y * pel_y_ratio, _b_pelvis_rest_pos.z + pel_pos.z)
		else:
			target_pel_pos = Vector3(_b_pelvis_rest_pos.x, _b_pelvis_rest_pos.y + (pel_pos.y - _stand_pelvis_y), _b_pelvis_rest_pos.z + pel_pos.z)

	_sk_pel_pos = _sk_pel_pos.lerp(target_pel_pos, blend)
	_sk_pel_rot = _sk_pel_rot.lerp(target_pel_rot, blend)
	_sk_tor_rot = _sk_tor_rot.lerp(target_tor_rot, blend)
	_sk_sh_l = _sk_sh_l.lerp(t_sh_l, blend)
	_sk_elb_l = _sk_elb_l.lerp(t_elb_l, blend)
	_sk_sh_r = _sk_sh_r.lerp(t_sh_r, blend)
	_sk_elb_r = _sk_elb_r.lerp(t_elb_r, blend)
	_sk_hp_l = _sk_hp_l.lerp(t_hp_l, blend)
	_sk_kn_l = _sk_kn_l.lerp(t_kn_l, blend)
	_sk_hp_r = _sk_hp_r.lerp(t_hp_r, blend)
	_sk_kn_r = _sk_kn_r.lerp(t_kn_r, blend)
	_sk_ft_l = _sk_ft_l.lerp(t_ft_l, blend)
	_sk_ft_r = _sk_ft_r.lerp(t_ft_r, blend)

	# 1. Pelvis + 3-segment organic spine distribution
	if _bi_pelvis >= 0:
		_skeleton.set_bone_pose_position(_bi_pelvis, _sk_pel_pos)
		_skeleton.set_bone_pose_rotation(_bi_pelvis, Quaternion.from_euler(_sk_pel_rot))
	if _bi_spine01 >= 0:
		_skeleton.set_bone_pose_rotation(_bi_spine01, Quaternion.from_euler(_sk_tor_rot * 0.25))
	if _bi_spine02 >= 0:
		_skeleton.set_bone_pose_rotation(_bi_spine02, Quaternion.from_euler(_sk_tor_rot * 0.35))
	if _bi_spine03 >= 0:
		_skeleton.set_bone_pose_rotation(_bi_spine03, Quaternion.from_euler(_sk_tor_rot * 0.40))

	# 2. Neck + Head smooth look-at / pillow tilt
	var h_pitch: float = -0.15 if is_supine else _head_pitch
	var h_yaw: float = _head_yaw
	if _bi_neck01 >= 0:
		_skeleton.set_bone_pose_rotation(_bi_neck01, Quaternion.from_euler(Vector3(h_pitch * 0.38, h_yaw * 0.35, 0.0)))
	if _bi_head >= 0:
		_skeleton.set_bone_pose_rotation(_bi_head, Quaternion.from_euler(Vector3(h_pitch * 0.62, h_yaw * 0.65, 0.0)))

	# 3. Arms: split A-pose adduction across clavicle (22%) + upperarm (78%) AND conjugate lowerarm
	# by Q_adduct.inverse() * Q_elb * Q_adduct so elbows ALWAYS bend purely in true sagittal plane (ZERO sideways splay)!
	const CLAV_ADDUCT_Z: float = 0.12
	const UARM_ADDUCT_Z: float = 0.48
	const TOTAL_ADDUCT_Z: float = CLAV_ADDUCT_Z + UARM_ADDUCT_Z
	const ELBOW_REST_BEND: float = 0.56

	var q_add_l := Quaternion(Vector3.BACK, TOTAL_ADDUCT_Z)
	var q_add_r := Quaternion(Vector3.BACK, -TOTAL_ADDUCT_Z)
	var q_clav_l := Quaternion(Vector3.BACK, CLAV_ADDUCT_Z)
	var q_clav_r := Quaternion(Vector3.BACK, -CLAV_ADDUCT_Z)
	var q_uadd_l := Quaternion(Vector3.BACK, UARM_ADDUCT_Z)
	var q_uadd_r := Quaternion(Vector3.BACK, -UARM_ADDUCT_Z)

	if _bi_clav_l >= 0:
		_skeleton.set_bone_pose_rotation(_bi_clav_l, q_clav_l)
	if _bi_uarm_l >= 0:
		var q_des_ul := Quaternion.from_euler(_sk_sh_l)
		_skeleton.set_bone_pose_rotation(_bi_uarm_l, q_clav_l.inverse() * q_des_ul * q_clav_l * q_uadd_l)
	if _bi_larm_l >= 0:
		var l_flex: float = (_sk_elb_l.x - ELBOW_REST_BEND) * 0.85
		var q_des_el := Quaternion.from_euler(Vector3(l_flex, 0.0, _sk_elb_l.z))
		_skeleton.set_bone_pose_rotation(_bi_larm_l, q_add_l.inverse() * q_des_el * q_add_l)

	if _bi_clav_r >= 0:
		_skeleton.set_bone_pose_rotation(_bi_clav_r, q_clav_r)
	if _bi_uarm_r >= 0:
		var q_des_ur := Quaternion.from_euler(_sk_sh_r)
		_skeleton.set_bone_pose_rotation(_bi_uarm_r, q_clav_r.inverse() * q_des_ur * q_clav_r * q_uadd_r)
	if _bi_larm_r >= 0:
		var r_flex: float = (_sk_elb_r.x - ELBOW_REST_BEND) * 0.85
		var q_des_er := Quaternion.from_euler(Vector3(r_flex, 0.0, _sk_elb_r.z))
		_skeleton.set_bone_pose_rotation(_bi_larm_r, q_add_r.inverse() * q_des_er * q_add_r)

	# 4. Legs: keep natural rest stance in standing poses (zero thigh cloth shear!), gentle adduction only in supine sleep!
	var leg_add_z: float = 0.05 if is_supine else 0.0
	if _bi_thigh_l >= 0:
		_skeleton.set_bone_pose_rotation(_bi_thigh_l, Quaternion.from_euler(Vector3(_sk_hp_l.x, _sk_hp_l.y, leg_add_z + _sk_hp_l.z)))
	if _bi_calf_l >= 0:
		_skeleton.set_bone_pose_rotation(_bi_calf_l, Quaternion.from_euler(Vector3(_sk_kn_l.x, 0.0, 0.0)))
	if _bi_foot_l >= 0:
		_skeleton.set_bone_pose_rotation(_bi_foot_l, Quaternion.from_euler(_sk_ft_l))
	if _bi_thigh_r >= 0:
		_skeleton.set_bone_pose_rotation(_bi_thigh_r, Quaternion.from_euler(Vector3(_sk_hp_r.x, _sk_hp_r.y, -leg_add_z + _sk_hp_r.z)))
	if _bi_calf_r >= 0:
		_skeleton.set_bone_pose_rotation(_bi_calf_r, Quaternion.from_euler(Vector3(_sk_kn_r.x, 0.0, 0.0)))
	if _bi_foot_r >= 0:
		_skeleton.set_bone_pose_rotation(_bi_foot_r, Quaternion.from_euler(_sk_ft_r))

	# 5. Natural randomized blinking & warm micro-expression blendshapes
	var blink_w: float = 0.0
	if is_supine:
		blink_w = 1.0
	else:
		if dt > 0.0:
			if _blink_elapsed >= 0.0:
				_blink_elapsed += dt
				if _blink_elapsed >= _blink_dur:
					_blink_elapsed = -1.0
					_blink_seed = (_blink_seed * 1103515245 + 12345) & 0x7fffffff
					_blink_timer = 2.8 + float(_blink_seed % 280) * 0.01
				else:
					var u: float = _blink_elapsed / _blink_dur
					blink_w = sin(u * PI)
			else:
				_blink_timer -= dt
				if _blink_timer <= 0.0:
					_blink_elapsed = 0.0
	for ec in _eyes_closed_targets:
		(ec["mesh"] as MeshInstance3D).set_blend_shape_value(int(ec["idx"]), blink_w)

	var target_smile: float = 0.08
	if pose_id == POSE_CHAT or pose_id == POSE_EAT_MEAL or pose_id == POSE_SIT_DINING or pose_id == POSE_SIT_GAME or pose_id == POSE_SIT_SOFA:
		target_smile = 0.30
	elif not is_supine:
		target_smile = 0.12
	_cur_smile = lerpf(_cur_smile, target_smile, clampf(blend * 0.6, 0.05, 1.0))
	for sm in _smile_targets:
		(sm["mesh"] as MeshInstance3D).set_blend_shape_value(int(sm["idx"]), _cur_smile)

	# 6. Keep carried drinkware & meal bowls strictly level with gravity on live BoneAttachment3D!
	if is_inside_tree():
		var level_basis := Basis.from_euler(Vector3(0.0, global_rotation.y, 0.0))
		if _prop_mug_root != null and _prop_mug_root.visible:
			_prop_mug_root.global_basis = level_basis
		if _prop_bottle_root != null and _prop_bottle_root.visible:
			_prop_bottle_root.global_basis = level_basis
		if _prop_dish_root != null and _prop_dish_root.visible:
			_prop_dish_root.global_basis = level_basis

	# 7. Sync lightweight Pelvis / Head / Cranium / HipL mirror pivots from live Skeleton3D global poses!
	if _bi_pelvis >= 0 and pelvis != null:
		var gp_pel: Transform3D = _skeleton.get_bone_global_pose(_bi_pelvis)
		pelvis.position = gp_pel.origin
		pelvis.basis = gp_pel.basis
	if _bi_head >= 0 and head != null and pelvis != null:
		var gp_head: Transform3D = _skeleton.get_bone_global_pose(_bi_head)
		var local_head: Transform3D = pelvis.transform.affine_inverse() * gp_head
		head.transform = local_head
	if hip_l != null:
		hip_l.rotation = _sk_hp_l
	if hip_r != null:
		hip_r.rotation = _sk_hp_r


func get_pose_id() -> String:
	return current_pose


# ---------------------------------------------------------------------------
# SHARED PRIMITIVE MESH & MATERIAL HELPERS (ZERO DUPLICATE MESHES / ZERO VRAM!)
# ---------------------------------------------------------------------------

func _add_part(parent: Node3D, part_name: String, mesh: Mesh, scl: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = part_name
	mi.mesh = mesh
	mi.scale = scl
	mi.position = pos
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi


static func _box_mesh() -> BoxMesh:
	if not _mesh_cache.has("box"):
		var m := BoxMesh.new()
		m.size = Vector3.ONE
		_mesh_cache["box"] = m
	return _mesh_cache["box"] as BoxMesh


static func _cyl_mesh() -> CylinderMesh:
	if not _mesh_cache.has("cyl"):
		var m := CylinderMesh.new()
		m.top_radius = 0.5
		m.bottom_radius = 0.5
		m.height = 1.0
		m.radial_segments = 10
		m.rings = 1
		_mesh_cache["cyl"] = m
	return _mesh_cache["cyl"] as CylinderMesh


static func _sphere_mesh() -> SphereMesh:
	if not _mesh_cache.has("sphere"):
		var m := SphereMesh.new()
		m.radius = 0.5
		m.height = 1.0
		m.radial_segments = 10
		m.rings = 6
		_mesh_cache["sphere"] = m
	return _mesh_cache["sphere"] as SphereMesh


static func _get_mat(key: String, col: Color, rough: float, metal: float, em_col: Color = Color.BLACK, em_energy: float = 0.0) -> StandardMaterial3D:
	if _mat_cache.has(key):
		return _mat_cache[key] as StandardMaterial3D
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metal
	if em_energy > 0.0:
		m.emission_enabled = true
		m.emission = em_col
		m.emission_energy_multiplier = em_energy
	_mat_cache[key] = m
	return m
