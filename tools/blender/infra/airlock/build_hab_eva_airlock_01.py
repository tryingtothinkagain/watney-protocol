"""
HAB-EVA-AIRLOCK-01 — Rev 2.0 Museum-Grade Hero Habitat EVA Airlock Module (Watney Protocol)
Shared 1x via GlbAssetCache across all 6 Mars Habitats (H1..H6).

100% Pure Procedural Blender 5.3.1 bpy + NumPy 2K PBR + Embedded GDI+ Vector Typography.
ZERO AI image generation.

REV 2.0 SCIENCE & ENGINEERING UPGRADES (100% Director Approved Spec):
  1. Monolithic CNC-Machined Pressure Hatches (InnerDoorLeaf & OuterDoorLeaf):
     - Single continuous watertight Al-Li 2195 / Ti-6Al-4V billet mesh (ZERO split-slab tile blocks!)
     - Dedicated seamless satin bead-blasted billet region UV_TI_MONOLITH (ZERO grid seams, ZERO rivet polka-dots)
     - Single-piece cast rounded-corner pressure viewport bezel (R = 45 mm fillets, 10 flush perimeter bolts)
     - Inner Hab face (-Z): authentic ISS Quest / Orion CNC-milled recessed orthogrid stiffener pocket (10 mm recess, R = 35 mm corners)
     - Outer Mars face (+Z): monolithic billet + 2 integral 45-deg chamfered horizontal stiffener ribs + smooth 0.50 m lower ochre dust gradient
     - Internalized locking-dog linkage: flush-recessed strike-side stainless D-handle + manual dogging cam lever in cast pocket + 4 edge status pins (ZERO intersecting surface rod!)
  2. Zero-Overlap 45-deg Mitered Structural Collars & Jambs:
     - Single closed continuous 45-deg mitered inverted-U picture-frame collar (uniform y_top = 2.59 m, 160 mm width, 0.000 m coplanar overlap, ZERO "cat ears")
     - Dark gunmetal jamb liners terminate strictly flush at y = 2.330 m; header strictly above (y in [2.330, 2.450 m])
     - Continuous 18 mm recessed dark EPDM/silicone elastomeric expansion boot sealing Hab-side flange into Lavacrete ribs
     - Lintel bolts cleanly shifted to bx = +-0.46, +-0.78 m (well clear of +-0.30 m beacon housing)
  3. Glove-Friendly NASA-STD-3001 RFID & Shrouded Push-Paddle Access Modules (ZERO Numpad! ZERO Static 101.3 kPa!):
     - Both Hab-side (x=+1.16, z=5.438) & Mars-side (x=+1.14, z=8.734) access modules rebuilt with:
       (a) Top unobstructed dark OLED live telemetry bay (driven by site_builder.gd Label3D — zero hardcoded kPa!)
       (b) Center 15-deg sloped 148x98 mm RFID / UWB suit-wrist tap target w/ raised stainless tactile corner bumpers
       (c) Bottom 2x oversized 58x52 mm shrouded glove push-paddles (CYCLE/EQUALIZE + OPEN HATCH) w/ 18 mm anti-bump rails + bottom-corner red flip-guarded manual EMERG VENT/OVERRIDE pull-ring
     - Interior "CHAMBER EQUALIZER" console: zero static "101.3 kPa", aligned OLED header for ChamberAirlockReadout, plus physical 3D anti-bump guard rails framing PRESSURIZE TO HAB (z=7.08) & DEPRESS MARS EVA (z=7.32)
  4. Large-Format Aerospace Hull Skin Sheets (1-2 clean weld seams per 2.6 m bay) & 65-105 kPa HAB CHAMBER Bourdon Dial Green Arc.
  5. Exact Drop-In Parity with site_builder.gd & test_player_movement.gd:
     - 14,000 - 22,000 tris, 6 packed 2K PBR materials, identical bounds, clear openings, handrails, ramp slope, and subnode names/pivots.
"""

import json
import math
import os
import subprocess

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# OUTPUT PATHS (Strictly isolated inside scratch\airlock_hero_rev2\)
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\airlock_hero_rev2"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "hab_eva_airlock_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")

os.makedirs(TEX_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# EXACT SITE_BUILDER.GD ARCHITECTURAL CONSTANTS (meters, Godot Y-up)
# ---------------------------------------------------------------------------
FTOP = 0.190
GRADE_Y = -0.020
DECK_H = FTOP - GRADE_Y  # 0.210 m

WALL_IN_Z = 5.500
WALL_T = 0.300
WALL_OUT_Z = WALL_IN_Z + WALL_T  # 5.800
WALL_MID_Z = WALL_IN_Z + WALL_T * 0.5  # 5.650

OPEN_W = 1.640
OPEN_H = 2.260
LINER_T = 0.120
CLEAR_W = OPEN_W - 2.0 * LINER_T  # 1.400
CLEAR_H = OPEN_H - LINER_T  # 2.140
COLLAR_W = 0.160
FLANGE_D = 0.048

CH_Z0 = WALL_OUT_Z  # 5.800
CH_Z1 = 8.400
CH_ZC = (CH_Z0 + CH_Z1) * 0.5  # 7.100
CH_LEN = CH_Z1 - CH_Z0  # 2.600
CH_HW = 1.650
CH_WALL_T = 0.140
CH_OUT_X = CH_HW + CH_WALL_T  # 1.790
CH_WALL_H = 2.180  # top at y = 2.370

OUTER_Z0 = CH_Z1  # 8.400
OUTER_Z1 = 8.660
OUTER_MID = (OUTER_Z0 + OUTER_Z1) * 0.5  # 8.530

ROOF_CROWN_HW = 0.950
ROOF_CROWN_TOP_Y = FTOP + 2.490  # 2.680 m
ROOF_CROWN_BOT_Y = FTOP + 2.350  # 2.540 m
ROOF_Z0 = 5.760
ROOF_Z1 = 8.700

PORCH_Z0 = OUTER_Z1  # 8.660
PORCH_Z1 = 9.720
PORCH_W = 2.900
PORCH_HW = PORCH_W * 0.5  # 1.450

RAMP_Z0 = PORCH_Z1  # 9.720
RAMP_RUN = 1.440
RAMP_Z1 = RAMP_Z0 + RAMP_RUN  # 11.160
RAMP_DROP = FTOP - GRADE_Y  # 0.210
RAMP_LEN = math.hypot(RAMP_RUN, RAMP_DROP)  # 1.45523 m
RAMP_ANG = math.atan2(RAMP_DROP, RAMP_RUN)  # 0.144812 rad (8.2971 deg)
RAMP_ANG_DEG = math.degrees(RAMP_ANG)
RAMP_INNER_HW = 1.150
RAMP_OUTER_HW = 1.275

RAIL_X = 1.240  # EXACT match to site_builder & test_player_movement.gd!
RAIL_H = 1.120  # Porch rail top = FTOP + 1.120 = 1.310 m EXACT!
RAIL_TOP_R = 0.020
RAIL_MID_R = 0.017
RAIL_TOP_CY = FTOP + RAIL_H - RAIL_TOP_R  # 1.290 m
RAIL_MID_CY = FTOP + 0.580  # 0.770 m

HATCH_W = 1.440
HATCH_H = 2.140
HATCH_T = 0.090
HATCH_Y = FTOP + HATCH_H * 0.5  # 1.260 m
INNER_DOOR_POS = (0.0, HATCH_Y, CH_Z0 + 0.080)  # (0.0, 1.260, 5.880)
OUTER_DOOR_POS = (0.0, HATCH_Y, OUTER_Z0 - 0.080)  # (0.0, 1.260, 8.320)
DOOR_TRAVEL = (-1.420, 0.0, 0.0)

WIN_W = 0.480
WIN_H = 0.340
WIN_Y = 0.440
WIN_FILLET_R = 0.045  # 45 mm rounded viewport corner fillets (Comet stress-concentration rule!)

INNER_BEACON_POS = (0.0, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.020, WALL_IN_Z - FLANGE_D - 0.012)  # (0.0, 2.510, 5.440)
OUTER_BEACON_POS = (0.0, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.020, OUTER_Z1 + 0.056)  # (0.0, 2.510, 8.716)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    rx = math.radians(pitch_x_deg)
    ry = math.radians(-roll_z_deg)
    rz = math.radians(yaw_y_deg)
    return Euler((rx, ry, rz), "YXZ")


def px_to_uv(px0: float, py0: float, px1: float, py1: float, res: float = 2048.0) -> tuple[float, float, float, float]:
    return (px0 / res, 1.0 - py1 / res, px1 / res, 1.0 - py0 / res)


# ---------------------------------------------------------------------------
# EMBEDDED WINDOWS GDI+ 2K VECTOR STENCIL / GAUGE / NASA-STD-3001 PANEL RENDERER
#   100% Pure Procedural Vector Typography (System.Drawing) — ZERO AI!
#   ZERO telephone numpad! ZERO hardcoded static 101.3 kPa digits on live consoles!
# ---------------------------------------------------------------------------
STENCIL_PS1_CODE = r'''
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "__OUT_DIR__"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-Canvas([int]$w, [int]$h, [int]$a, [int]$r, [int]$gCol, [int]$b) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::FromArgb($a, $r, $gCol, $b))
    return @{ bmp = $bmp; g = $g }
}

function Draw-Text($g, [string]$txt, [string]$fontName, [float]$size, $style, $color, [float]$cx, [float]$cy, [string]$align="Center") {
    $f = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $br = New-Object System.Drawing.SolidBrush($color)
    $sf = New-Object System.Drawing.StringFormat([System.Drawing.StringFormat]::GenericTypographic)
    if ($align -eq "Left") { $sf.Alignment = [System.Drawing.StringAlignment]::Near }
    elseif ($align -eq "Right") { $sf.Alignment = [System.Drawing.StringAlignment]::Far }
    else { $sf.Alignment = [System.Drawing.StringAlignment]::Center }
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $g.DrawString($txt, $f, $br, $cx, $cy, $sf)
    $f.Dispose(); $br.Dispose(); $sf.Dispose()
}

function Draw-HazardBand($g, [float]$x, [float]$y, [float]$w, [float]$h, $colY, $colK, [float]$stripeW) {
    $st = $g.Save()
    $g.SetClip((New-Object System.Drawing.RectangleF ([float]$x), ([float]$y), ([float]$w), ([float]$h)))
    $brY = New-Object System.Drawing.SolidBrush($colY)
    $brK = New-Object System.Drawing.SolidBrush($colK)
    $g.FillRectangle($brY, $x, $y, $w, $h)
    $iMin = -[int][math]::Ceiling($h / ($stripeW * 2.0)) - 2
    $iMax = [int][math]::Ceiling(($w + $h) / ($stripeW * 2.0)) + 2
    for ($i = $iMin; $i -lt $iMax; $i++) {
        $sx = $x + $i * ($stripeW * 2.0)
        $pts = [System.Drawing.PointF[]]@(
            (New-Object System.Drawing.PointF ([float]$sx), ([float]($y + $h))),
            (New-Object System.Drawing.PointF ([float]($sx + $stripeW)), ([float]($y + $h))),
            (New-Object System.Drawing.PointF ([float]($sx + $stripeW + $h)), ([float]$y)),
            (New-Object System.Drawing.PointF ([float]($sx + $h)), ([float]$y))
        )
        $g.FillPolygon($brK, $pts)
    }
    $brY.Dispose(); $brK.Dispose()
    $g.Restore($st)
}

function Draw-CornerRivets($g, $hg, [float]$x, [float]$y, [float]$w, [float]$h, [float]$inset, [float]$rad) {
    $brFill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 168, 174, 182))
    $penRim = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(220, 32, 36, 42), 3.0)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 225, 225, 225))
    foreach ($px in @(([float]($x + $inset)), ([float]($x + $w - $inset)))) {
        foreach ($py in @(([float]($y + $inset)), ([float]($y + $h - $inset)))) {
            $g.FillEllipse($brFill, [float]($px - $rad), [float]($py - $rad), [float]($rad * 2), [float]($rad * 2))
            $g.DrawEllipse($penRim, [float]($px - $rad), [float]($py - $rad), [float]($rad * 2), [float]($rad * 2))
            $hg.FillEllipse($brH, [float]($px - $rad), [float]($py - $rad), [float]($rad * 2), [float]($rad * 2))
        }
    }
    $brFill.Dispose(); $penRim.Dispose(); $brH.Dispose()
}

function Draw-PressureGauge($g, $eg, $hg, [float]$cx, [float]$cy, [float]$rad, [string]$title, [string]$unit, [string]$subLabel, [float]$minVal, [float]$maxVal, [float]$needleVal, [string]$ticksCsv, [string]$arcMode) {
    $brBezel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 36, 40, 46))
    $brFace  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 202, 198, 188))
    $brDark  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 18, 22, 26))
    $brRed   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 204, 34, 24))
    $penRim  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 68, 74, 82), 8.0)
    $penTick = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 18, 20, 24), 5.0)
    $penSub  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 58, 62, 68), 2.6)

    $g.FillEllipse($brBezel, [float]($cx - $rad), [float]($cy - $rad), [float]($rad * 2), [float]($rad * 2))
    $rFace = [float]($rad * 0.90)
    $g.FillEllipse($brFace, [float]($cx - $rFace), [float]($cy - $rFace), [float]($rFace * 2), [float]($rFace * 2))
    $g.DrawEllipse($penRim, [float]($cx - $rFace), [float]($cy - $rFace), [float]($rFace * 2), [float]($rFace * 2))

    $brHBezel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 210, 210, 210))
    $brHFace  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 90, 90, 90))
    $hg.FillEllipse($brHBezel, [float]($cx - $rad), [float]($cy - $rad), [float]($rad * 2), [float]($rad * 2))
    $hg.FillEllipse($brHFace, [float]($cx - $rFace), [float]($cy - $rFace), [float]($rFace * 2), [float]($rFace * 2))

    $rArc = [float]($rFace * 0.78)
    $rectArc = New-Object System.Drawing.RectangleF ([float]($cx - $rArc)), ([float]($cy - $rArc)), ([float]($rArc * 2)), ([float]($rArc * 2))
    $penGreen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 26, 138, 64), 14.0)
    $penAmber = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 198, 128, 18), 14.0)
    $penRedA  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 192, 38, 28), 14.0)
    if ($arcMode -eq "hab_65_105") {
        # Rev 2.0 Spec: HAB CHAMBER green arc covers 65-105 kPa (exploration 70 kPa + Earth-normal 101 kPa!)
        # 0..120 kPa spans 135..405 deg (2.25 deg/kPa): 65 kPa = 281.25 deg, 105 kPa = 371.25 deg (sweep 90 deg)
        $g.DrawArc($penRedA,  $rectArc, 135.0, 56.25)   # 0..25 kPa
        $g.DrawArc($penAmber, $rectArc, 191.25, 90.0)   # 25..65 kPa
        $g.DrawArc($penGreen, $rectArc, 281.25, 90.0)   # 65..105 kPa (Rev 2.0 widened green band!)
        $g.DrawArc($penRedA,  $rectArc, 371.25, 33.75)  # 105..120 kPa
    } elseif ($arcMode -eq "high_green") {
        $g.DrawArc($penRedA,  $rectArc, 135, 45)
        $g.DrawArc($penAmber, $rectArc, 180, 70)
        $g.DrawArc($penGreen, $rectArc, 250, 130)
        $g.DrawArc($penRedA,  $rectArc, 380, 25)
    } else {
        $g.DrawArc($penGreen, $rectArc, 135, 55)
        $g.DrawArc($penAmber, $rectArc, 190, 120)
        $g.DrawArc($penRedA,  $rectArc, 310, 95)
    }

    for ($i = 0; $i -le 40; $i++) {
        $t = $i / 40.0
        $angRad = (135.0 + $t * 270.0) * [math]::PI / 180.0
        $isMaj = (($i % 8) -eq 0)
        $rIn = if ($isMaj) { $rFace * 0.66 } else { $rFace * 0.75 }
        $rOut = $rFace * 0.87
        $x1 = $cx + [math]::Cos($angRad) * $rIn
        $y1 = $cy + [math]::Sin($angRad) * $rIn
        $x2 = $cx + [math]::Cos($angRad) * $rOut
        $y2 = $cy + [math]::Sin($angRad) * $rOut
        if ($isMaj) { $g.DrawLine($penTick, [float]$x1, [float]$y1, [float]$x2, [float]$y2) }
        else { $g.DrawLine($penSub, [float]$x1, [float]$y1, [float]$x2, [float]$y2) }
    }

    $ticks = $ticksCsv.Split(",")
    for ($ti = 0; $ti -lt $ticks.Length; $ti++) {
        $t = $ti / [math]::Max(1.0, ($ticks.Length - 1.0))
        $angRad = (135.0 + $t * 270.0) * [math]::PI / 180.0
        $lx = $cx + [math]::Cos($angRad) * ($rFace * 0.50)
        $ly = $cy + [math]::Sin($angRad) * ($rFace * 0.50)
        Draw-Text $g $ticks[$ti] "Consolas" 28 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 14, 18, 22)) ([float]$lx) ([float]$ly)
    }

    Draw-Text $g $title "Segoe UI" 28 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 16, 20, 26)) $cx ($cy - $rFace * 0.24)
    Draw-Text $g $unit "Consolas" 26 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 18, 76, 108)) $cx ($cy + $rFace * 0.34)
    Draw-Text $g $subLabel "Consolas" 26 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 168, 28, 20)) $cx ($cy + $rFace * 0.57)

    $frac = [math]::Max(0.0, [math]::Min(1.0, ($needleVal - $minVal) / [math]::Max(0.001, ($maxVal - $minVal))))
    $nRad = (135.0 + $frac * 270.0) * [math]::PI / 180.0
    $nx = $cx + [math]::Cos($nRad) * ($rFace * 0.78)
    $ny = $cy + [math]::Sin($nRad) * ($rFace * 0.78)
    $tx = $cx - [math]::Cos($nRad) * ($rFace * 0.22)
    $ty = $cy - [math]::Sin($nRad) * ($rFace * 0.22)
    $px = -[math]::Sin($nRad) * 8.0
    $py = [math]::Cos($nRad) * 8.0
    $nPts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF ([float]$nx), ([float]$ny)),
        (New-Object System.Drawing.PointF ([float]($cx + $px)), ([float]($cy + $py))),
        (New-Object System.Drawing.PointF ([float]$tx), ([float]$ty)),
        (New-Object System.Drawing.PointF ([float]($cx - $px)), ([float]($cy - $py)))
    )
    $g.FillPolygon($brRed, $nPts)
    $g.FillEllipse($brDark, [float]($cx - 16), [float]($cy - 16), [float]32, [float]32)

    $brBezel.Dispose(); $brFace.Dispose(); $brDark.Dispose(); $brRed.Dispose()
    $penRim.Dispose(); $penTick.Dispose(); $penSub.Dispose()
    $penGreen.Dispose(); $penAmber.Dispose(); $penRedA.Dispose()
    $brHBezel.Dispose(); $brHFace.Dispose()
}

# ===========================================================================
# CREATE 2048x2048 REV 2.0 PLACARD + GAUGE + NASA-STD-3001 ACCESS ATLAS
# ===========================================================================
$alb = New-Canvas 2048 2048 255 34 38 44
$emi = New-Canvas 2048 2048 255 0 0 0
$hgt = New-Canvas 2048 2048 255 128 128 128
$g  = $alb.g
$eg = $emi.g
$hg = $hgt.g

$colYellow = [System.Drawing.Color]::FromArgb(255, 224, 168, 34)
$colBlack  = [System.Drawing.Color]::FromArgb(255, 22, 25, 29)
$colPlate  = [System.Drawing.Color]::FromArgb(255, 34, 38, 44)
$colPlateL = [System.Drawing.Color]::FromArgb(255, 226, 222, 212)
$colWhite  = [System.Drawing.Color]::FromArgb(255, 240, 238, 232)
$colCyan   = [System.Drawing.Color]::FromArgb(255, 84, 218, 244)
$colGreen  = [System.Drawing.Color]::FromArgb(255, 62, 222, 122)
$colAmber  = [System.Drawing.Color]::FromArgb(255, 244, 164, 42)
$colRed    = [System.Drawing.Color]::FromArgb(255, 218, 56, 44)

$brPlate  = New-Object System.Drawing.SolidBrush($colPlate)
$brDark   = New-Object System.Drawing.SolidBrush($colBlack)
$brYellow = New-Object System.Drawing.SolidBrush($colYellow)
$brRed    = New-Object System.Drawing.SolidBrush($colRed)
$penSteel = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 134, 142, 152), 6.0)
$penThin  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 108, 116, 126), 3.0)

# ---------------------------------------------------------------------------
# REGION 1 [24..996, 24..720]: EXTERIOR HERO PLACARD "EVA AIRLOCK // 01"
# ---------------------------------------------------------------------------
$g.FillRectangle($brPlate, 24, 24, 972, 696)
$g.DrawRectangle($penSteel, 30, 30, 960, 684)
Draw-HazardBand $g 36 36 948 86 $colYellow $colBlack 36
$g.FillRectangle($brDark, 36, 128, 948, 122)
Draw-Text $g "EVA AIRLOCK // 01" "Segoe UI" 84 ([System.Drawing.FontStyle]::Bold) $colWhite 510 190
$g.FillRectangle($brYellow, 52, 266, 916, 78)
Draw-Text $g "EQUALIZE BEFORE OPENING" "Segoe UI" 50 ([System.Drawing.FontStyle]::Bold) $colBlack 510 306
Draw-Text $g "HAB NOMINAL: 70-101 kPa  |  MARS AMBIENT: 0.6 kPa" "Consolas" 29 ([System.Drawing.FontStyle]::Bold) $colPlateL 510 398
$g.DrawLine($penThin, 72, 434, 948, 434)
Draw-Text $g "1. VERIFY SUIT HELMET LOCK & PLSS TELEMETRY" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 86 476 "Left"
Draw-Text $g "2. TAP WRIST RFID & SEAL INNER HATCH INTERLOCK" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 86 522 "Left"
Draw-Text $g "3. OPEN OUTER HATCH ONLY AT GREEN BEACON" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 86 568 "Left"
$g.FillRectangle($brRed, 52, 614, 916, 68)
Draw-Text $g "DUAL-HATCH PRESSURE INTERLOCK ACTIVE" "Segoe UI" 36 ([System.Drawing.FontStyle]::Bold) $colWhite 510 648
Draw-CornerRivets $g $hg 24 24 972 696 34 11

# ---------------------------------------------------------------------------
# REGION 2 [24..996, 744..960]: OUTER HEADER CAUTION BANNER
# ---------------------------------------------------------------------------
$g.FillRectangle($brDark, 24, 744, 972, 216)
Draw-HazardBand $g 30 750 130 204 $colYellow $colBlack 28
Draw-HazardBand $g 860 750 130 204 $colYellow $colBlack 28
$g.DrawRectangle($penSteel, 30, 750, 960, 204)
Draw-Text $g "CAUTION" "Segoe UI" 64 ([System.Drawing.FontStyle]::Bold) $colYellow 510 806
Draw-Text $g "PRESSURIZED EVA AIRLOCK" "Segoe UI" 48 ([System.Drawing.FontStyle]::Bold) $colWhite 510 878
Draw-Text $g "CLEAR SLIDING HATCH TRACK" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 510 928

# ---------------------------------------------------------------------------
# REGION 3 [1024..2024, 24..540]: COPV SIDE PLACARD "GAS RECLAIM // N2-O2"
# ---------------------------------------------------------------------------
$g.FillRectangle($brPlate, 1024, 24, 1000, 516)
$g.DrawRectangle($penSteel, 1030, 30, 988, 504)
Draw-HazardBand $g 1036 36 976 58 $colYellow $colBlack 30
Draw-Text $g "EVA AIRLOCK // N2-O2 GAS RECLAIM" "Segoe UI" 48 ([System.Drawing.FontStyle]::Bold) $colWhite 1524 136
$g.DrawLine($penThin, 1060, 174, 1988, 174)
$brBlueP  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 48, 128, 186))
$brGreenP = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 58, 138, 86))
$g.FillRectangle($brBlueP,  1064, 198, 430, 76)
$g.FillRectangle($brGreenP, 1554, 198, 430, 76)
Draw-Text $g "UPPER COPV: O2 RESERVE" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colWhite 1279 236
Draw-Text $g "LOWER COPV: N2 RECLAIM" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colWhite 1769 236
Draw-Text $g "MAX WORKING PRESS: 20.0 MPa  //  RELIEF: 22.5 MPa" "Consolas" 29 ([System.Drawing.FontStyle]::Bold) $colYellow 1524 322
Draw-Text $g "EQUALIZE RATE: 54.4 kPa/s  |  SCRUBBER PUMP: 28 VDC" "Consolas" 27 ([System.Drawing.FontStyle]::Bold) $colPlateL 1524 374
Draw-Text $g "CLOSE RED/BRASS ISOLATION VALVES BEFORE SERVICE" "Consolas" 27 ([System.Drawing.FontStyle]::Bold) $colPlateL 1524 422
Draw-Text $g "MERIDIAN BASE STANDARDS // NASA-STD-3001 EVA-01" "Consolas" 24 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 168, 174, 182)) 1524 484
Draw-CornerRivets $g $hg 1024 24 1000 516 32 10
$brBlueP.Dispose(); $brGreenP.Dispose()

# ---------------------------------------------------------------------------
# REGION 4 [1024..2024, 564..760]: DOOR LEAF PLACARDS (ZERO HARDCODED 101.3 kPa!)
# ---------------------------------------------------------------------------
# Outer Mars Hatch Placard [1024..1512, 564..760]
$g.FillRectangle($brPlate, 1024, 564, 488, 196)
$g.DrawRectangle($penSteel, 1030, 570, 476, 184)
Draw-HazardBand $g 1036 576 464 34 $colYellow $colBlack 22
Draw-Text $g "EVA HATCH" "Segoe UI" 54 ([System.Drawing.FontStyle]::Bold) $colWhite 1268 652
Draw-Text $g "EQUALIZE AMBIENT // SLIDE WEST" "Consolas" 23 ([System.Drawing.FontStyle]::Bold) $colYellow 1268 716

# Inner Hab Hatch Placard [1536..2024, 564..760] — NO hardcoded 101.3 kPa!
$g.FillRectangle($brPlate, 1536, 564, 488, 196)
$g.DrawRectangle($penSteel, 1542, 570, 476, 184)
Draw-HazardBand $g 1548 576 464 34 $colYellow $colBlack 22
Draw-Text $g "PRESSURE HATCH" "Segoe UI" 48 ([System.Drawing.FontStyle]::Bold) $colWhite 1780 652
Draw-Text $g "DUAL INTERLOCK // KEEP CLEAR" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colGreen 1780 716

# ---------------------------------------------------------------------------
# REGION 5 [1024..2024, 780..960]: INTERIOR SUIT CLEATS & MANUAL EQUALIZE LABELS
# ---------------------------------------------------------------------------
$suitNames = @("xEMU SUIT 01", "xEMU SUIT 02", "xEMU SUIT 03")
for ($si = 0; $si -lt 3; $si++) {
    $sx = 1024 + $si * 240
    $g.FillRectangle($brDark, $sx, 780, 224, 180)
    $g.DrawRectangle($penThin, $sx + 4, 784, 216, 172)
    $g.FillRectangle($brYellow, $sx + 8, 788, 208, 42)
    Draw-Text $g $suitNames[$si] "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colBlack ($sx + 112) 810
    Draw-Text $g "PLSS DOCK" "Segoe UI" 24 ([System.Drawing.FontStyle]::Bold) $colWhite ($sx + 92) 868
    Draw-Text $g "28V / O2 / H2O" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $colCyan ($sx + 112) 918
    $brEmC = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 42, 188, 118))
    $eg.FillEllipse($brEmC, [float]($sx + 184), [float]858, [float]20, [float]20)
    $g.FillEllipse($brEmC,  [float]($sx + 184), [float]858, [float]20, [float]20)
    $brEmC.Dispose()
}
$g.FillRectangle($brRed, 1752, 780, 272, 180)
$g.DrawRectangle($penSteel, 1758, 786, 260, 168)
Draw-Text $g "MANUAL" "Segoe UI" 40 ([System.Drawing.FontStyle]::Bold) $colWhite 1888 836
Draw-Text $g "EQUALIZE" "Segoe UI" 40 ([System.Drawing.FontStyle]::Bold) $colYellow 1888 886
Draw-Text $g "PULL TO VENT" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colWhite 1888 930

# ---------------------------------------------------------------------------
# REGION 6 [24..1000, 992..2024]: 4x ULTRA-CRISP ANALOG BOURDON PRESSURE GAUGES
#   HAB CHAMBER widened green arc = 65-105 kPa (Rev 2.0 Spec!)
# ---------------------------------------------------------------------------
Draw-PressureGauge $g $eg $hg 268 1244 228 "HAB CHAMBER" "kPa" "101.3 kPa" 0 120 101.3 "0,20,40,60,80,100,120" "hab_65_105"
Draw-PressureGauge $g $eg $hg 756 1244 228 "MARS EVA"    "kPa" "0.7 kPa"   0 120 0.7   "0,20,40,60,80,100,120" "low_green"
Draw-PressureGauge $g $eg $hg 268 1764 228 "N2 RECLAIM"  "MPa" "18.4 MPa"  0 25  18.4  "0,5,10,15,20,25"       "high_green"
Draw-PressureGauge $g $eg $hg 756 1764 228 "O2 RESERVE"  "MPa" "19.8 MPa"  0 25  19.8  "0,5,10,15,20,25"       "high_green"

# ---------------------------------------------------------------------------
# REGION 7 [1024..1512, 992..1660]: NASA-STD-3001 ACCESS MODULE GRAPHICS (ZERO NUMPAD! ZERO STATIC kPa!)
#   Subregion 7A [1024..1512, 992..1216]: Top Live OLED Telemetry Header (dark unobstructed viewport for Label3D!)
#   Subregion 7B [1024..1512, 1228..1460]: Sloped 15-deg RFID / UWB Suit-Wrist Tap Target (concentric illuminated rings)
#   Subregion 7C [1024..1260, 1472..1660]: Left Shrouded Glove Paddle ("CYCLE / EQUALIZE")
#   Subregion 7D [1276..1512, 1472..1660]: Right Shrouded Glove Paddle ("OPEN HATCH")
# ---------------------------------------------------------------------------
$brScr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 11, 22, 28))
$brScrE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 10, 26, 34))
$penCyan = New-Object System.Drawing.Pen($colCyan, 4.0)
$penCyanDim = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 36, 128, 152), 3.0)
$penGrn = New-Object System.Drawing.Pen($colGreen, 3.0)

# 7A: Top Telemetry OLED Viewport [1024..1512, 992..1216]
$g.FillRectangle($brDark, 1024, 992, 488, 224)
$g.FillRectangle($brYellow, 1034, 1000, 468, 42)
Draw-Text $g "EVA AIRLOCK // ACCESS" "Consolas" 26 ([System.Drawing.FontStyle]::Bold) $colBlack 1268 1021
# Unobstructed deep-dark OLED display window (zero static digits — live Label3D renders cleanly right here!)
$g.FillRectangle($brScr, 1038, 1050, 460, 116)
$eg.FillRectangle($brScrE, 1042, 1054, 452, 108)
$g.DrawRectangle($penCyanDim, 1038, 1050, 460, 116)
# Subtle non-numeric telemetry status pills along bottom micro-bar
$brPill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 42, 48))
$brDotG = New-Object System.Drawing.SolidBrush($colGreen)
$brDotC = New-Object System.Drawing.SolidBrush($colCyan)
$pillLbls = @("INTERLOCK", "SEAL OK", "RECLAIM")
for ($pi = 0; $pi -lt 3; $pi++) {
    $px = 1038 + $pi * 156
    $g.FillRectangle($brPill, $px, 1174, 148, 34)
    $g.FillEllipse($brDotG, [float]($px + 10), [float]1184, [float]14, [float]14)
    $eg.FillEllipse($brDotG, [float]($px + 10), [float]1184, [float]14, [float]14)
    Draw-Text $g $pillLbls[$pi] "Consolas" 19 ([System.Drawing.FontStyle]::Bold) $colCyan ($px + 86) 1191
    Draw-Text $eg $pillLbls[$pi] "Consolas" 19 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 44, 142, 168)) ($px + 86) 1191
}

# 7B: Center Sloped 15-deg RFID / UWB Suit-Wrist Tap Target [1024..1512, 1228..1460]
$g.FillRectangle($brDark, 1024, 1228, 488, 232)
$g.FillRectangle($brScr, 1036, 1240, 464, 208)
$g.DrawRectangle($penCyan, 1038, 1242, 460, 204)
$eg.DrawRectangle($penCyanDim, 1038, 1242, 460, 204)
# Concentric illuminated RFID / UWB contactless waves centered at (1190, 1344) + bold wrist-tap label on right
$rcx = 1168.0; $rcy = 1344.0
foreach ($rr in @(22.0, 44.0, 66.0, 86.0)) {
    $g.DrawEllipse($penCyan, [float]($rcx - $rr), [float]($rcy - $rr), [float]($rr * 2), [float]($rr * 2))
    $eg.DrawEllipse($penCyanDim, [float]($rcx - $rr), [float]($rcy - $rr), [float]($rr * 2), [float]($rr * 2))
}
$g.FillEllipse($brDotC, [float]($rcx - 10), [float]($rcy - 10), [float]20, [float]20)
$eg.FillEllipse($brDotC, [float]($rcx - 10), [float]($rcy - 10), [float]20, [float]20)
Draw-Text $g  "RFID / UWB" "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) $colCyan 1372 1304
Draw-Text $eg "RFID / UWB" "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 58, 178, 208)) 1372 1304
Draw-Text $g  "TAP SUIT WRIST" "Consolas" 25 ([System.Drawing.FontStyle]::Bold) $colWhite 1372 1352
Draw-Text $g  "CONTACTLESS AUTH" "Consolas" 19 ([System.Drawing.FontStyle]::Bold) $colYellow 1372 1396

# 7C: Left Shrouded Glove Push-Paddle [1024..1260, 1472..1660]: CYCLE / EQUALIZE (amber/green)
$brPadAmb  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 226, 152, 32))
$brPadAmbE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 118, 76, 16))
$g.FillRectangle($brPadAmb, 1024, 1472, 236, 188)
$eg.FillRectangle($brPadAmbE, 1034, 1482, 216, 168)
$g.DrawRectangle($penSteel, 1028, 1476, 228, 180)
Draw-Text $g "CYCLE" "Segoe UI" 44 ([System.Drawing.FontStyle]::Bold) $colBlack 1142 1536
Draw-Text $g "EQUALIZE" "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) $colBlack 1142 1598

# 7D: Right Shrouded Glove Push-Paddle [1276..1512, 1472..1660]: OPEN HATCH (cyan/white)
$brPadCyn  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 152, 224, 236))
$brPadCynE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 56, 114, 128))
$g.FillRectangle($brPadCyn, 1276, 1472, 236, 188)
$eg.FillRectangle($brPadCynE, 1286, 1482, 216, 168)
$g.DrawRectangle($penSteel, 1280, 1476, 228, 180)
Draw-Text $g "OPEN" "Segoe UI" 46 ([System.Drawing.FontStyle]::Bold) $colBlack 1394 1536
Draw-Text $g "HATCH" "Segoe UI" 38 ([System.Drawing.FontStyle]::Bold) $colBlack 1394 1598

$brPill.Dispose(); $brDotG.Dispose(); $brDotC.Dispose(); $penCyan.Dispose(); $penCyanDim.Dispose(); $penGrn.Dispose()
$brPadAmb.Dispose(); $brPadAmbE.Dispose(); $brPadCyn.Dispose(); $brPadCynE.Dispose()

# ---------------------------------------------------------------------------
# REGION 8 [1536..2024, 992..1660]: INTERIOR "CHAMBER EQUALIZER" CONSOLE (ZERO HARDCODED 101.3 kPa!)
# ---------------------------------------------------------------------------
$g.FillRectangle($brDark, 1536, 992, 488, 668)
$g.DrawRectangle($penSteel, 1542, 998, 476, 656)
# Upper Live Telemetry OLED Viewport (unobstructed dark bay for ChamberAirlockReadout Label3D!)
$g.FillRectangle($brScr, 1556, 1018, 448, 376)
$eg.FillRectangle($brScrE, 1560, 1022, 440, 368)
$g.FillRectangle($brYellow, 1556, 1018, 448, 52)
Draw-Text $g "CHAMBER EQUALIZER" "Segoe UI" 32 ([System.Drawing.FontStyle]::Bold) $colBlack 1780 1044
# Subtle non-numeric telemetry divider & live indicator icons below Label3D center area
$g.DrawLine($penThin, 1578, 1296, 1982, 1296)
Draw-Text $g  "INTERLOCK: ACTIVE  |  N2/O2 RECLAIM" "Consolas" 21 ([System.Drawing.FontStyle]::Bold) $colCyan 1780 1326
Draw-Text $eg "INTERLOCK: ACTIVE  |  N2/O2 RECLAIM" "Consolas" 21 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 42, 134, 156)) 1780 1326
Draw-Text $g  "GUARDED GLOVE PADDLES BELOW" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $colPlateL 1780 1364

# Lower Guarded Glove Paddles (TO HAB green left / TO MARS EVA amber right)
$brBarG  = New-Object System.Drawing.SolidBrush($colGreen)
$brBarA  = New-Object System.Drawing.SolidBrush($colAmber)
$brBarGE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 104, 52))
$brBarAE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 114, 72, 16))
$g.FillRectangle($brBarG, 1564, 1424, 204, 198)
$eg.FillRectangle($brBarGE, 1572, 1432, 188, 182)
Draw-Text $g "PRESSURIZE" "Segoe UI" 28 ([System.Drawing.FontStyle]::Bold) $colBlack 1666 1486
Draw-Text $g "TO HAB" "Segoe UI" 40 ([System.Drawing.FontStyle]::Bold) $colBlack 1666 1546
$g.FillRectangle($brBarA, 1792, 1424, 204, 198)
$eg.FillRectangle($brBarAE, 1800, 1432, 188, 182)
Draw-Text $g "DEPRESS" "Segoe UI" 28 ([System.Drawing.FontStyle]::Bold) $colBlack 1894 1486
Draw-Text $g "MARS EVA" "Segoe UI" 36 ([System.Drawing.FontStyle]::Bold) $colBlack 1894 1546
$brBarG.Dispose(); $brBarA.Dispose(); $brBarGE.Dispose(); $brBarAE.Dispose(); $brScr.Dispose(); $brScrE.Dispose()

# ---------------------------------------------------------------------------
# REGION 9 [1024..2024, 1684..2024]: EMISSIVE BEACON / FLOOD SCONCE / INDICATOR SWATCHES
# ---------------------------------------------------------------------------
$brAmbL = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 168, 42))
$brGrnL = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 76, 242, 134))
$brWhtL = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 244, 224))
$g.FillRectangle($brAmbL, 1024, 1684, 320, 340); $eg.FillRectangle($brAmbL, 1024, 1684, 320, 340)
$g.FillRectangle($brGrnL, 1364, 1684, 320, 340); $eg.FillRectangle($brGrnL, 1364, 1684, 320, 340)
$g.FillRectangle($brWhtL, 1704, 1684, 320, 340); $eg.FillRectangle($brWhtL, 1704, 1684, 320, 340)
$penFres = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 40, 24, 8), 5.0)
for ($fy = 1696; $fy -lt 2020; $fy += 18) {
    $g.DrawLine($penFres, 1024, $fy, 1684, $fy)
    $hg.DrawLine($penFres, 1024, $fy, 1684, $fy)
}
$brAmbL.Dispose(); $brGrnL.Dispose(); $brWhtL.Dispose(); $penFres.Dispose()

$brPlate.Dispose(); $brDark.Dispose(); $brYellow.Dispose(); $brRed.Dispose()
$penSteel.Dispose(); $penThin.Dispose()

$alb.bmp.Save((Join-Path $outDir "pbr_placards_alb.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$emi.bmp.Save((Join-Path $outDir "pbr_placards_emi.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hgt.bmp.Save((Join-Path $outDir "pbr_placards_hgt.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $alb.bmp.Dispose()
$eg.Dispose(); $emi.bmp.Dispose()
$hg.Dispose(); $hgt.bmp.Dispose()
Write-Output "STENCILS_OK"
'''


# ---------------------------------------------------------------------------
# NUMPY 2K PROCEDURAL PBR TEXTURE SYNTHESIZER (REV 2.0 AEROSPACE BILLET + LARGE-FORMAT SKINS)
# ---------------------------------------------------------------------------
def _tile_noise_2d(h: int, w: int, freq_y: int, freq_x: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((freq_y, freq_x), dtype=np.float32)
    ys = np.linspace(0, freq_y, h, endpoint=False)
    xs = np.linspace(0, freq_x, w, endpoint=False)
    y0 = np.floor(ys).astype(np.int32) % freq_y
    x0 = np.floor(xs).astype(np.int32) % freq_x
    y1 = (y0 + 1) % freq_y
    x1 = (x0 + 1) % freq_x
    fy = (ys - np.floor(ys))[:, None].astype(np.float32)
    fx = (xs - np.floor(xs))[None, :].astype(np.float32)
    uy = fy * fy * (3.0 - 2.0 * fy)
    ux = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0][:, x0]
    v10 = grid[y0][:, x1]
    v01 = grid[y1][:, x0]
    v11 = grid[y1][:, x1]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def _fbm_2d(h: int, w: int, base_freq: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    tot = 0.0
    freq = base_freq
    for i in range(octaves):
        acc += _tile_noise_2d(h, w, freq, freq, seed + i * 97) * amp
        tot += amp
        amp *= 0.5
        freq = min(freq * 2, h // 2)
    return acc / max(tot, 1e-5)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
    dx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(hmap, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm = np.stack((nx * inv_len * 0.5 + 0.5, ny * inv_len * 0.5 + 0.5, nz * inv_len * 0.5 + 0.5), axis=-1)
    return np.clip(nrm, 0.0, 1.0).astype(np.float32)


def _load_png_rgba(path: str) -> np.ndarray:
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape((h, w, 4))


def _save_rgba_png(arr: np.ndarray, path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    h, w = arr.shape[0], arr.shape[1]
    out = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if out.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = out
    else:
        rgba = out
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=(arr.shape[2] == 4))
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def generate_all_2k_pbr_textures() -> dict:
    sz = 2048
    mats = {}

    print("[PBR] Generating Rev 2.0 2K vector stencils, 65-105 kPa gauges & NASA-STD-3001 RFID/paddle graphics...")
    ps1_path = os.path.join(TEX_DIR, "_gen_placards.ps1")
    with open(ps1_path, "w", encoding="utf-8-sig") as fh:
        fh.write(STENCIL_PS1_CODE.replace("__OUT_DIR__", TEX_DIR))
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1_path],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or "STENCILS_OK" not in res.stdout:
        raise RuntimeError(f"Stencil generation failed (rc={res.returncode}):\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    os.remove(ps1_path)

    # -----------------------------------------------------------------------
    # 1. Mat_Airlock_TitaniumHull_2K (2048x2048 Rev 2.0 Billet + Large-Format Aerospace Skin Atlas)
    #    Bottom-up UV layout (v=0 bottom .. v=1 top):
    #      * [u:0.00..0.46, v:0.52..1.00] UV_TI_MONOLITH:
    #            Seamless satin bead-blasted / finely cross-brushed Al-Li 2195 / Ti-6Al-4V billet
    #            (roughness 0.36-0.44, subtle macro mill sheen, ZERO grid seams, ZERO rivet polka-dots!)
    #      * [u:0.46..0.78, v:0.52..1.00] UV_TI_HULL:
    #            Large-format aerospace hull sheets (just 1 clean horizontal butt-weld seam across sheet,
    #            subtle mill-sheet tonal sheen variation, NO busy 4x4 checkerboard or dense rivets!)
    #      * [u:0.00..0.78, v:0.26..0.52] UV_TI_GUN:
    #            Dark satin-anodized aerospace gunmetal (structural ribs, jamb liners, handle pockets, consoles)
    #      * [u:0.00..0.78, v:0.00..0.26] UV_TI_DUST:
    #            Seamless satin billet blending smoothly via v^2.2 into subtle mineral Martian ochre dust
    #            at bottom edge (top edge matches UV_TI_MONOLITH seamlessly -> ZERO hard seam!)
    #      * [u:0.78..1.00, v:0.66..1.00] UV_TI_STEEL: Brushed stainless steel + subtle braided weave
    #      * [u:0.78..1.00, v:0.33..0.66] UV_TI_BRASS: Machined aerospace brass (valves, fittings, bezels)
    #      * [u:0.78..1.00, v:0.00..0.33] UV_TI_EPDM:  Dark matte EPDM / fluorosilicone pressure seal & boot
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Rev 2.0 Mat_Airlock_TitaniumHull_2K (Monolith Billet + Large-Format Hull Sheets)...")
    fbm_lo = _fbm_2d(512, 512, 6, 4, seed=101)
    fbm_lo = np.repeat(np.repeat(fbm_lo, 4, axis=0), 4, axis=1)
    grain_x = _tile_noise_2d(512, 2048, 256, 24, seed=202)
    grain_x = np.repeat(grain_x, 4, axis=0)
    grain_y = _tile_noise_2d(2048, 512, 24, 256, seed=209)
    grain_y = np.repeat(grain_y, 4, axis=1)
    cross_brush = 0.65 * grain_x + 0.35 * grain_y
    fine = _tile_noise_2d(1024, 1024, 256, 256, seed=303)
    fine = np.repeat(np.repeat(fine, 2, axis=0), 2, axis=1)

    u_mono_end = 942   # 0.46 * 2048
    u_strip = 1598     # 0.78 * 2048
    v_mid = 1064       # 0.52 * 2048
    v_gun = 532        # 0.26 * 2048

    alb = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh = np.full((sz, sz), 0.40, dtype=np.float32)
    met = np.full((sz, sz), 0.80, dtype=np.float32)
    hgt = np.full((sz, sz), 0.50, dtype=np.float32) + (cross_brush - 0.5) * 0.025 + (fine - 0.5) * 0.020

    # 1A. UV_TI_MONOLITH [rows 1064..2048, cols 0..942]: Satin bead-blasted / finely cross-brushed Al-Li 2195 billet
    billet_base = np.array([0.555, 0.575, 0.605], dtype=np.float32)
    alb[v_mid:, :u_mono_end] = (
        billet_base
        + (fbm_lo[v_mid:, :u_mono_end, None] - 0.5) * 0.045
        + (cross_brush[v_mid:, :u_mono_end, None] - 0.5) * 0.028
        + (fine[v_mid:, :u_mono_end, None] - 0.5) * 0.015
    )
    rgh[v_mid:, :u_mono_end] = np.clip(0.40 + (fbm_lo[v_mid:, :u_mono_end] - 0.5) * 0.075 + (cross_brush[v_mid:, :u_mono_end] - 0.5) * 0.03, 0.36, 0.44)
    met[v_mid:, :u_mono_end] = 0.80
    hgt[v_mid:, :u_mono_end] = 0.50 + (cross_brush[v_mid:, :u_mono_end] - 0.5) * 0.022 + (fine[v_mid:, :u_mono_end] - 0.5) * 0.016

    # 1B. UV_TI_HULL [rows 1064..2048, cols 942..1598]: Large-format aerospace skin sheets (1 clean horizontal weld seam!)
    alb[v_mid:, u_mono_end:u_strip] = (
        np.array([0.525, 0.548, 0.580], dtype=np.float32)
        + (fbm_lo[v_mid:, u_mono_end:u_strip, None] - 0.5) * 0.055
        + (grain_x[v_mid:, u_mono_end:u_strip, None] - 0.5) * 0.035
    )
    # Subtle mill-sheet tonal sheen difference between upper & lower large sheet across single clean butt weld at row 1556
    weld_y = 1556
    alb[weld_y:, u_mono_end:u_strip] += 0.018
    rgh[v_mid:, u_mono_end:u_strip] = np.clip(0.38 + (fbm_lo[v_mid:, u_mono_end:u_strip] - 0.5) * 0.10, 0.32, 0.48)
    met[v_mid:, u_mono_end:u_strip] = 0.82
    # Single clean machined butt-weld seam groove (3 px crisp shadow line + subtle heat-tint lip)
    hgt[weld_y - 2:weld_y + 2, u_mono_end:u_strip] = 0.24
    alb[weld_y - 2:weld_y + 2, u_mono_end:u_strip] *= 0.68
    rgh[weld_y - 2:weld_y + 2, u_mono_end:u_strip] = 0.62

    # 1C. UV_TI_GUN [rows 532..1064, cols 0..1598]: Satin dark-anodized aerospace gunmetal (clean, zero tile stripes)
    alb[v_gun:v_mid, :u_strip] = (
        np.array([0.20, 0.22, 0.25], dtype=np.float32)
        + (fbm_lo[v_gun:v_mid, :u_strip, None] - 0.5) * 0.040
        + (cross_brush[v_gun:v_mid, :u_strip, None] - 0.5) * 0.022
    )
    rgh[v_gun:v_mid, :u_strip] = np.clip(0.42 + (fbm_lo[v_gun:v_mid, :u_strip] - 0.5) * 0.09, 0.34, 0.52)
    met[v_gun:v_mid, :u_strip] = 0.74

    # 1D. UV_TI_DUST [rows 0..532, cols 0..1598]: Seamless monolithic billet fading smoothly into subtle Martian ochre dust!
    # Top of UV_TI_DUST (row 531) matches UV_TI_MONOLITH color/roughness/metallic identically -> ZERO seam transition!
    v_grad = np.linspace(1.0, 0.0, v_gun, dtype=np.float32)[:, None] ** 2.3
    dust_mask = np.clip(v_grad * 0.54 + (fbm_lo[:v_gun, :u_strip] - 0.48) * 0.24 * np.sqrt(v_grad + 1e-4), 0.0, 0.58)
    base_d = billet_base + (fbm_lo[:v_gun, :u_strip, None] - 0.5) * 0.045 + (cross_brush[:v_gun, :u_strip, None] - 0.5) * 0.025
    ochre_d = np.array([0.52, 0.34, 0.23], dtype=np.float32) + (fbm_lo[:v_gun, :u_strip, None] - 0.5) * 0.06
    alb[:v_gun, :u_strip] = base_d * (1.0 - dust_mask[:, :, None]) + ochre_d * dust_mask[:, :, None]
    rgh[:v_gun, :u_strip] = 0.40 * (1.0 - dust_mask) + 0.92 * dust_mask
    met[:v_gun, :u_strip] = 0.80 * (1.0 - dust_mask) + 0.06 * dust_mask
    hgt[:v_gun, :u_strip] = 0.50 + dust_mask * (fine[:v_gun, :u_strip] - 0.5) * 0.14

    # 1E. Right Hardware Strip [cols 1598..2048]:
    yy_s, xx_s = np.mgrid[1352:2048, u_strip:sz]
    braid = 0.5 * (np.sin((xx_s + yy_s) * 0.42) * np.sin((xx_s - yy_s) * 0.42))
    alb[1352:, u_strip:] = np.array([0.75, 0.77, 0.80], dtype=np.float32) + (grain_x[1352:, u_strip:, None] - 0.5) * 0.05 + braid[:, :, None] * 0.032
    rgh[1352:, u_strip:] = 0.24 + (fbm_lo[1352:, u_strip:] - 0.5) * 0.07
    met[1352:, u_strip:] = 0.94
    hgt[1352:, u_strip:] = 0.50 + braid * 0.12

    alb[676:1352, u_strip:] = np.array([0.76, 0.58, 0.26], dtype=np.float32) + (grain_x[676:1352, u_strip:, None] - 0.5) * 0.06
    rgh[676:1352, u_strip:] = 0.28 + (fbm_lo[676:1352, u_strip:] - 0.5) * 0.09
    met[676:1352, u_strip:] = 0.90

    alb[:676, u_strip:] = np.array([0.085, 0.090, 0.098], dtype=np.float32) + (fbm_lo[:676, u_strip:, None] - 0.5) * 0.025
    rgh[:676, u_strip:] = 0.84 + (fine[:676, u_strip:] - 0.5) * 0.07
    met[:676, u_strip:] = 0.05

    nrm = _height_to_normal_gl(hgt, strength=2.6)
    ao = np.clip(0.78 + (hgt - 0.5) * 0.42, 0.45, 1.0)
    orm = np.stack((ao, np.clip(rgh, 0.14, 0.96), np.clip(met, 0.02, 0.98)), axis=-1)
    mats["titanium"] = (
        _save_rgba_png(alb, os.path.join(TEX_DIR, "pbr_titanium_alb.png"), "sRGB"),
        _save_rgba_png(orm, os.path.join(TEX_DIR, "pbr_titanium_orm.png"), "Non-Color"),
        _save_rgba_png(nrm, os.path.join(TEX_DIR, "pbr_titanium_nrm.png"), "Non-Color"),
    )
    del alb, orm, nrm, hgt, rgh, met

    # -----------------------------------------------------------------------
    # 2. Mat_Airlock_SafetyYellow_2K
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_SafetyYellow_2K (2048x2048)...")
    n_y = _fbm_2d(512, 512, 12, 4, seed=404)
    n_y = np.repeat(np.repeat(n_y, 4, axis=0), 4, axis=1)
    alb_y = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_y = np.full((sz, sz), 0.38, dtype=np.float32) + (n_y - 0.5) * 0.10
    met_y = np.full((sz, sz), 0.16, dtype=np.float32)
    hgt_y = 0.50 + (fine - 0.5) * 0.07 + (n_y - 0.5) * 0.05

    alb_y[1024:, :] = np.array([0.86, 0.62, 0.13], dtype=np.float32) + (n_y[1024:, :, None] - 0.5) * 0.07
    yy_h, xx_h = np.mgrid[512:1024, 0:sz]
    stripe_phase = ((xx_h + yy_h) // 96) % 2
    y_col = np.array([0.86, 0.63, 0.14], dtype=np.float32)
    k_col = np.array([0.11, 0.12, 0.14], dtype=np.float32)
    alb_y[512:1024, :] = np.where(stripe_phase[:, :, None] == 0, y_col, k_col) + (n_y[512:1024, :, None] - 0.5) * 0.05
    rgh_y[512:1024, :] = np.where(stripe_phase == 0, 0.40, 0.56) + (n_y[512:1024, :] - 0.5) * 0.08
    alb_y[:512, :] = np.array([0.74, 0.16, 0.14], dtype=np.float32) + (n_y[:512, :, None] - 0.5) * 0.07
    met_y[:512, :] = 0.62
    rgh_y[:512, :] = 0.30 + (n_y[:512, :] - 0.5) * 0.08

    nrm_y = _height_to_normal_gl(hgt_y, strength=1.8)
    ao_y = np.clip(0.84 + (hgt_y - 0.5) * 0.3, 0.65, 1.0)
    orm_y = np.stack((ao_y, np.clip(rgh_y, 0.18, 0.90), met_y), axis=-1)
    mats["safety_yellow"] = (
        _save_rgba_png(alb_y, os.path.join(TEX_DIR, "pbr_safety_yellow_alb.png"), "sRGB"),
        _save_rgba_png(orm_y, os.path.join(TEX_DIR, "pbr_safety_yellow_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_y, os.path.join(TEX_DIR, "pbr_safety_yellow_nrm.png"), "Non-Color"),
    )
    del alb_y, orm_y, nrm_y, hgt_y, rgh_y, met_y, n_y

    # -----------------------------------------------------------------------
    # 3. Mat_Airlock_CeramicCOPV_2K
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_CeramicCOPV_2K (2048x2048)...")
    n_c = _fbm_2d(512, 512, 10, 4, seed=505)
    n_c = np.repeat(np.repeat(n_c, 4, axis=0), 4, axis=1)
    alb_c = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_c = np.full((sz, sz), 0.54, dtype=np.float32) + (n_c - 0.5) * 0.10
    met_c = np.full((sz, sz), 0.06, dtype=np.float32)
    hgt_c = np.full((sz, sz), 0.50, dtype=np.float32) + (n_c - 0.5) * 0.06

    yy_c, xx_c = np.mgrid[1024:2048, 0:sz]
    helical = 0.5 * (np.sin(xx_c * 0.16 + yy_c * 0.24) + np.sin(xx_c * 0.16 - yy_c * 0.24))
    alb_c[1024:, :] = np.array([0.85, 0.84, 0.81], dtype=np.float32) + (n_c[1024:, :, None] - 0.5) * 0.05 + helical[:, :, None] * 0.018
    hgt_c[1024:, :] = 0.50 + helical * 0.09
    rgh_c[1024:, :] = 0.46 + (n_c[1024:, :] - 0.5) * 0.10
    alb_c[1470:1600, :1024] = np.array([0.20, 0.50, 0.72], dtype=np.float32) + (n_c[1470:1600, :1024, None] - 0.5) * 0.04
    alb_c[1454:1470, :1024] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
    alb_c[1600:1616, :1024] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
    alb_c[1470:1600, 1024:] = np.array([0.24, 0.54, 0.36], dtype=np.float32) + (n_c[1470:1600, 1024:, None] - 0.5) * 0.04
    alb_c[1454:1470, 1024:] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
    alb_c[1600:1616, 1024:] = np.array([0.16, 0.18, 0.21], dtype=np.float32)

    alb_c[:1024, :] = np.array([0.76, 0.75, 0.72], dtype=np.float32) + (n_c[:1024, :, None] - 0.5) * 0.04
    rgh_c[:1024, :] = 0.66 + (n_c[:1024, :] - 0.5) * 0.08
    for py in (512,):
        hgt_c[py - 2:py + 3, :] = 0.26
        alb_c[py - 2:py + 3, :] *= 0.80
    for px in (1024,):
        hgt_c[:1024, px - 2:px + 3] = 0.26
        alb_c[:1024, px - 2:px + 3] *= 0.80

    nrm_c = _height_to_normal_gl(hgt_c, strength=2.5)
    ao_c = np.clip(0.78 + hgt_c * 0.28, 0.50, 1.0)
    orm_c = np.stack((ao_c, np.clip(rgh_c, 0.25, 0.94), met_c), axis=-1)
    mats["ceramic_copv"] = (
        _save_rgba_png(alb_c, os.path.join(TEX_DIR, "pbr_ceramic_copv_alb.png"), "sRGB"),
        _save_rgba_png(orm_c, os.path.join(TEX_DIR, "pbr_ceramic_copv_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_c, os.path.join(TEX_DIR, "pbr_ceramic_copv_nrm.png"), "Non-Color"),
    )
    del alb_c, orm_c, nrm_c, hgt_c, rgh_c, met_c, n_c

    # -----------------------------------------------------------------------
    # 4. Mat_Airlock_GratingSteel_2K
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_GratingSteel_2K (2048x2048)...")
    n_g = _fbm_2d(512, 512, 10, 4, seed=606)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    yy_g, xx_g = np.mgrid[0:sz, 0:sz]

    cell = 64
    lx = (xx_g % cell).astype(np.float32) / cell - 0.5
    ly = (yy_g % cell).astype(np.float32) / cell - 0.5
    row_idx = (yy_g // cell) % 2
    lx_off = (((xx_g + row_idx * (cell // 2)) % cell).astype(np.float32) / cell) - 0.5

    r_hole = np.sqrt((lx_off * 1.15) ** 2 + (ly * 1.45) ** 2)
    is_hole = r_hole < 0.28
    is_collar = (r_hole >= 0.28) & (r_hole < 0.37)
    diam = (np.abs(lx) + np.abs(ly))
    is_rib = (diam > 0.42) & (diam < 0.56)

    hgt_g = np.full((sz, sz), 0.52, dtype=np.float32) + (fine - 0.5) * 0.04
    hgt_g[is_hole] = 0.04
    hgt_g[is_collar] = 0.86
    hgt_g[is_rib] = 0.74

    bar_x = (xx_g[1228:, :] % 32)
    bar_y = (yy_g[1228:, :] % 96)
    is_slot = (bar_x >= 11) & (bar_x < 25) & (bar_y >= 10) & (bar_y < 86)
    hgt_g[1228:, :] = np.where(is_slot, 0.05, 0.72) + (fine[1228:, :] - 0.5) * 0.03

    alb_g = np.zeros((sz, sz, 3), dtype=np.float32)
    steel_base = np.array([0.23, 0.25, 0.28], dtype=np.float32) + (n_g[:, :, None] - 0.5) * 0.06
    steel_hi = np.array([0.44, 0.47, 0.50], dtype=np.float32)
    hole_dark = np.array([0.045, 0.042, 0.045], dtype=np.float32)
    ochre_dust = np.array([0.56, 0.34, 0.22], dtype=np.float32)

    alb_g[:] = steel_base
    alb_g[:1228][is_collar[:1228]] = steel_hi
    alb_g[:1228][is_rib[:1228]] = steel_base[:1228][is_rib[:1228]] * 1.28
    alb_g[:1228][is_hole[:1228]] = hole_dark
    alb_g[1228:][is_slot] = hole_dark * 0.85

    dust_g = np.clip((n_g[:1228, :] - 0.36) * 0.80, 0.0, 0.48)
    dust_g = np.where(is_hole[:1228], dust_g * 0.55, dust_g * 0.40)
    alb_g[:1228] = alb_g[:1228] * (1.0 - dust_g[:, :, None]) + ochre_dust * dust_g[:, :, None]

    rgh_g = np.full((sz, sz), 0.46, dtype=np.float32) + (n_g - 0.5) * 0.14
    rgh_g[:1228][is_collar[:1228]] = 0.28
    rgh_g[:1228][is_hole[:1228]] = 0.94
    rgh_g[:1228] = rgh_g[:1228] * (1.0 - dust_g) + 0.92 * dust_g
    rgh_g[1228:][is_slot] = 0.94

    met_g = np.full((sz, sz), 0.82, dtype=np.float32)
    met_g[:1228][is_hole[:1228]] = 0.08
    met_g[:1228] = met_g[:1228] * (1.0 - dust_g) + 0.08 * dust_g
    met_g[1228:][is_slot] = 0.08

    ao_g = np.clip(0.30 + hgt_g * 0.82, 0.18, 1.0)
    nrm_g = _height_to_normal_gl(hgt_g, strength=4.2)
    orm_g = np.stack((ao_g, np.clip(rgh_g, 0.20, 0.96), np.clip(met_g, 0.04, 0.94)), axis=-1)
    mats["grating"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_grating_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_grating_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_grating_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, hgt_g, rgh_g, met_g, n_g

    # -----------------------------------------------------------------------
    # 5. Mat_Airlock_PlacardsEmissive_2K
    # -----------------------------------------------------------------------
    print("[PBR] Packing Rev 2.0 Mat_Airlock_PlacardsEmissive_2K (2048x2048 w/ emissive map)...")
    p_alb = _load_png_rgba(os.path.join(TEX_DIR, "pbr_placards_alb.png"))[:, :, :3]
    p_emi = _load_png_rgba(os.path.join(TEX_DIR, "pbr_placards_emi.png"))[:, :, :3]
    p_hgt = _load_png_rgba(os.path.join(TEX_DIR, "pbr_placards_hgt.png"))[:, :, 0]
    p_nrm = _height_to_normal_gl(p_hgt, strength=2.4)
    p_rgh = np.full((sz, sz), 0.44, dtype=np.float32) + (fine - 0.5) * 0.05
    p_met = np.full((sz, sz), 0.22, dtype=np.float32)
    p_rgh[:1056, :] = 0.18
    p_met[:1056, :] = 0.08
    p_ao = np.clip(0.86 + (p_hgt - 0.5) * 0.25, 0.68, 1.0)
    p_orm = np.stack((p_ao, p_rgh, p_met), axis=-1)

    mats["placards"] = (
        _save_rgba_png(p_alb, os.path.join(TEX_DIR, "pbr_placards_final_alb.png"), "sRGB"),
        _save_rgba_png(p_orm, os.path.join(TEX_DIR, "pbr_placards_orm.png"), "Non-Color"),
        _save_rgba_png(p_nrm, os.path.join(TEX_DIR, "pbr_placards_nrm.png"), "Non-Color"),
        _save_rgba_png(p_emi, os.path.join(TEX_DIR, "pbr_placards_final_emi.png"), "sRGB"),
    )

    return mats


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN PBR MATERIAL SUITE (EXACTLY 6 MATERIALS <= 6 BUDGET!)
# ---------------------------------------------------------------------------
def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> tuple[list, dict]:
    ao_grp_tree = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, key: str, normal_str: float = 1.0, emissive_str: float = 0.0):
        mat = bpy.data.materials.new(name=name)
        if mat.node_tree is None:
            mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (620, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bundle = tex_suite[key]
        img_alb, img_orm, img_nrm = bundle[0], bundle[1], bundle[2]

        n_alb = nt.nodes.new("ShaderNodeTexImage")
        n_alb.image = img_alb
        n_alb.location = (-360, 280)
        nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

        n_orm = nt.nodes.new("ShaderNodeTexImage")
        n_orm.image = img_orm
        n_orm.location = (-360, 0)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-60, 0)
        nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        gltf_ao = nt.nodes.new("ShaderNodeGroup")
        gltf_ao.node_tree = ao_grp_tree
        gltf_ao.location = (260, -280)
        nt.links.new(sep.outputs["Red"], gltf_ao.inputs["Occlusion"])

        n_nrm = nt.nodes.new("ShaderNodeTexImage")
        n_nrm.image = img_nrm
        n_nrm.location = (-360, -280)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nmap.location = (-40, -280)
        nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if len(bundle) >= 4 and emissive_str > 0.0:
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.image = bundle[3]
            n_emi.location = (-360, -560)
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emissive_str

        return mat

    mat_glass = bpy.data.materials.new(name="Mat_Airlock_BorosilicateGlass")
    if mat_glass.node_tree is None:
        mat_glass.use_nodes = True
    mat_glass.use_backface_culling = False
    if hasattr(mat_glass, "blend_method"):
        mat_glass.blend_method = "BLEND"
    bsdf_g = mat_glass.node_tree.nodes.get("Principled BSDF")
    bsdf_g.inputs["Base Color"].default_value = (0.34, 0.66, 0.74, 1.0)
    bsdf_g.inputs["Metallic"].default_value = 0.12
    bsdf_g.inputs["Roughness"].default_value = 0.05
    bsdf_g.inputs["Alpha"].default_value = 0.22
    if "IOR" in bsdf_g.inputs:
        bsdf_g.inputs["IOR"].default_value = 1.47

    m_dict = {
        "titanium": make_pbr("Mat_Airlock_TitaniumHull_2K", "titanium", normal_str=0.95),
        "yellow": make_pbr("Mat_Airlock_SafetyYellow_2K", "safety_yellow", normal_str=0.85),
        "copv": make_pbr("Mat_Airlock_CeramicCOPV_2K", "ceramic_copv", normal_str=1.00),
        "grating": make_pbr("Mat_Airlock_GratingSteel_2K", "grating", normal_str=1.25),
        "placards": make_pbr("Mat_Airlock_PlacardsEmissive_2K", "placards", normal_str=0.85, emissive_str=1.15),
        "glass": mat_glass,
    }
    mat_list = [m_dict["titanium"], m_dict["yellow"], m_dict["copv"], m_dict["grating"], m_dict["placards"], m_dict["glass"]]
    m_idx = {k: i for i, k in enumerate(["titanium", "yellow", "copv", "grating", "placards", "glass"])}
    return mat_list, m_idx


# ---------------------------------------------------------------------------
# UV SUB-REGIONS (Bottom-Up Blender UV Rects)
# ---------------------------------------------------------------------------
UV_TI_MONOLITH = (0.02, 0.54, 0.44, 0.98)  # Seamless satin Al-Li 2195 / Ti-6Al-4V billet (ZERO grid/rivets!)
UV_TI_HULL = (0.47, 0.54, 0.77, 0.98)      # Large-format aerospace hull cladding (1 clean weld seam!)
UV_TI_GUN = (0.02, 0.28, 0.76, 0.50)       # Dark satin-anodized gunmetal
UV_TI_DUST = (0.02, 0.01, 0.76, 0.25)      # Seamless billet fading smoothly into Martian ochre dust at bottom!
UV_TI_STEEL = (0.80, 0.68, 0.98, 0.98)
UV_TI_BRASS = (0.80, 0.35, 0.98, 0.64)
UV_TI_EPDM = (0.80, 0.02, 0.98, 0.31)

UV_YEL_SOLID = (0.04, 0.54, 0.96, 0.96)
UV_YEL_HAZ = (0.02, 0.26, 0.98, 0.49)
UV_YEL_RED = (0.04, 0.04, 0.96, 0.22)

UV_COPV_O2 = (0.02, 0.52, 0.48, 0.98)
UV_COPV_N2 = (0.52, 0.52, 0.98, 0.98)
UV_COPV_LINER = (0.02, 0.02, 0.98, 0.48)

UV_GRATE_EXT = (0.01, 0.01, 0.99, 0.58)
UV_GRATE_INT = (0.01, 0.61, 0.99, 0.99)

# Exact pixel-mapped UV rects for Mat_Airlock_PlacardsEmissive_2K
UV_PL_EXT_HERO = px_to_uv(24, 24, 996, 720)
UV_PL_HEADER = px_to_uv(24, 744, 996, 960)
UV_PL_COPV = px_to_uv(1024, 24, 2024, 540)
UV_PL_DOOR_OUT = px_to_uv(1024, 564, 1512, 760)
UV_PL_DOOR_IN = px_to_uv(1536, 564, 2024, 760)
UV_PL_SUIT = [
    px_to_uv(1024, 780, 1248, 960),
    px_to_uv(1264, 780, 1488, 960),
    px_to_uv(1504, 780, 1728, 960),
]
UV_PL_MANUAL = px_to_uv(1752, 780, 2024, 960)
UV_GAUGE_HAB = px_to_uv(40, 1016, 496, 1472)
UV_GAUGE_EVA = px_to_uv(528, 1016, 984, 1472)
UV_GAUGE_N2 = px_to_uv(40, 1536, 496, 1992)
UV_GAUGE_O2 = px_to_uv(528, 1536, 984, 1992)

# Rev 2.0 NASA-STD-3001 Access Module Subregions (ZERO numpad, ZERO static kPa!)
UV_ACC_OLED = px_to_uv(1024, 992, 1512, 1216)
UV_ACC_RFID = px_to_uv(1024, 1228, 1512, 1460)
UV_ACC_PAD_CYCLE = px_to_uv(1024, 1472, 1260, 1660)
UV_ACC_PAD_OPEN = px_to_uv(1276, 1472, 1512, 1660)
UV_PL_DECOMP = px_to_uv(1536, 992, 2024, 1660)

UV_EMI_AMBER = px_to_uv(1036, 1696, 1332, 2012)
UV_EMI_GREEN = px_to_uv(1376, 1696, 1672, 2012)
UV_EMI_WHITE = px_to_uv(1716, 1696, 2012, 2012)


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (ALL IN GODOT Y-UP COORDINATES!)
# ---------------------------------------------------------------------------
def _uv_box_project(bm: bmesh.types.BMesh, faces: list, uv_rect: tuple[float, float, float, float]) -> None:
    if not faces:
        return
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    pts = [v.co for f in faces for v in f.verts]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    minz, maxz = min(zs), max(zs)
    rx = max(maxx - minx, 1e-4)
    ry = max(maxy - miny, 1e-4)
    rz = max(maxz - minz, 1e-4)

    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if ax >= ay and ax >= az:
                pu = (c.y - miny) / ry
                pv = (c.z - minz) / rz
            elif ay >= ax and ay >= az:
                pu = (c.x - minx) / rx
                pv = (c.z - minz) / rz
            else:
                pu = (c.x - minx) / rx
                pv = (c.y - miny) / ry
            lp[uv_layer].uv = (u0 + pu * du, v0 + pv * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = UV_TI_HULL,
    bevel: float = 0.0,
    rot_euler_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=gsize(sx, sy, sz), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b = min(bevel, min(sx, sy, sz) * 0.36)
        res = bmesh.ops.bevel(bm, geom=edges, offset=b, segments=1, affect="EDGES", clamp_overlap=True)
        verts = list({v for v in verts if v.is_valid} | {v for v in res.get("verts", []) if v.is_valid})
    if any(abs(a) > 1e-5 for a in rot_euler_g):
        rot_m = geuler_yxz(*rot_euler_g).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot_m, verts=verts)
    bmesh.ops.translate(bm, vec=gvec(*center_g), verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_mitered_u_collar(
    bm: bmesh.types.BMesh,
    inner_hw: float,
    inner_y0: float,
    inner_y1: float,
    collar_w: float,
    z_min: float,
    z_max: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    chamfer: float = 0.008,
) -> list:
    """
    Rev 2.0 Zero-Overlap Single Closed 45-deg Mitered Inverted-U Picture-Frame Collar!
      - Uniform collar_w around left leg, top lintel & right leg -> exact 45-deg miters!
      - Uniform outer y_top = inner_y1 + collar_w -> ZERO protruding 'cat ears'!
      - Literally 0.000 m coplanar overlap (kills top-corner Vulkan Z-fighting completely!).
    """
    ow = inner_hw + collar_w
    oy1 = inner_y1 + collar_w
    # 4 outer (x,y) and 4 inner (x,y) profile stations: 0=BL, 1=TL_miter, 2=TR_miter, 3=BR
    outer_xy = [(-ow, inner_y0), (-ow, oy1), (+ow, oy1), (+ow, inner_y0)]
    inner_xy = [(-inner_hw, inner_y0), (-inner_hw, inner_y1), (+inner_hw, inner_y1), (+inner_hw, inner_y0)]

    # Build watertight closed solid between z_min and z_max, then bevel exposed perimeter edges!
    vb_out = [bm.verts.new(gvec(x, y, z_min)) for (x, y) in outer_xy]
    vb_in = [bm.verts.new(gvec(x, y, z_min)) for (x, y) in inner_xy]
    vf_out = [bm.verts.new(gvec(x, y, z_max)) for (x, y) in outer_xy]
    vf_in = [bm.verts.new(gvec(x, y, z_max)) for (x, y) in inner_xy]

    faces = []
    # 3 non-overlapping 45-deg mitered quads on front (+Z) & back (-Z) faces
    for i in range(3):
        faces.append(bm.faces.new([vf_out[i], vf_in[i], vf_in[i + 1], vf_out[i + 1]]))
        faces.append(bm.faces.new([vb_in[i], vb_out[i], vb_out[i + 1], vb_in[i + 1]]))
        # Outer perimeter wall
        faces.append(bm.faces.new([vb_out[i], vf_out[i], vf_out[i + 1], vb_out[i + 1]]))
        # Inner opening wall
        faces.append(bm.faces.new([vf_in[i], vb_in[i], vb_in[i + 1], vf_in[i + 1]]))
    # Bottom end caps on left & right legs
    faces.append(bm.faces.new([vb_out[0], vb_in[0], vf_in[0], vf_out[0]]))
    faces.append(bm.faces.new([vb_in[3], vb_out[3], vf_out[3], vf_in[3]]))

    bmesh.ops.recalc_face_normals(bm, faces=faces)

    if chamfer > 0.0:
        verts_set = list({v for f in faces for v in f.verts})
        # Bevel ONLY outer/inner perimeter & front/back silhouette edges (avoid diagonal 45-deg miter edges!)
        edges_to_bevel = []
        for e in {e for v in verts_set for e in v.link_edges}:
            v0, v1 = e.verts[0].co, e.verts[1].co
            dx = abs(v0.x - v1.x)
            dz_b = abs(v0.z - v1.z)  # Blender Z == Godot Y
            dy_b = abs(v0.y - v1.y)  # Blender Y == -Godot Z
            # Miter seam edges vary in both X and Godot-Y simultaneously -> skip them so miter stays flat!
            if dx > 1e-4 and dz_b > 1e-4:
                continue
            if dy_b < 1e-4:  # front/back perimeter edges
                edges_to_bevel.append(e)
        res = bmesh.ops.bevel(bm, geom=edges_to_bevel, offset=min(chamfer, abs(z_max - z_min) * 0.35), segments=1, affect="EDGES", clamp_overlap=True)
        all_v = list({v for v in verts_set if v.is_valid} | {v for v in res.get("verts", []) if v.is_valid})
        faces = list({f for v in all_v for f in v.link_faces})

    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def make_rounded_rect_loop(cx: float, cy: float, hw: float, hh: float, r: float, segs_per_corner: int = 5) -> list[tuple[float, float]]:
    """Returns 4*(segs_per_corner+1) CCW points (x, y) tracing a rounded rectangle centered at (cx, cy)."""
    r = min(r, hw * 0.9, hh * 0.9)
    corners = [
        (cx + hw - r, cy + hh - r, 0.0, math.pi * 0.5),             # TR
        (cx - hw + r, cy + hh - r, math.pi * 0.5, math.pi),         # TL
        (cx - hw + r, cy - hh + r, math.pi, math.pi * 1.5),         # BL
        (cx + hw - r, cy - hh + r, math.pi * 1.5, math.pi * 2.0),   # BR
    ]
    pts = []
    for ccx, ccy, a0, a1 in corners:
        for s in range(segs_per_corner + 1):
            a = a0 + (a1 - a0) * (s / segs_per_corner)
            pts.append((ccx + math.cos(a) * r, ccy + math.sin(a) * r))
    return pts


def project_loop_to_rect(cx: float, cy: float, loop_xy: list[tuple[float, float]], x0: float, x1: float, y0: float, y1: float) -> list[tuple[float, float]]:
    """Projects a CCW rounded-rect loop radially from (cx, cy) onto an enclosing rectangle [x0,x1]x[y0,y1] with exact monotonic corner mapping."""
    out = []
    # Exact angles from (cx, cy) to the 4 outer rectangle corners!
    a_tr = math.atan2(y1 - cy, x1 - cx) % (2.0 * math.pi)
    a_tl = math.atan2(y1 - cy, x0 - cx) % (2.0 * math.pi)
    a_bl = math.atan2(y0 - cy, x0 - cx) % (2.0 * math.pi)
    a_br = math.atan2(y0 - cy, x1 - cx) % (2.0 * math.pi)
    corner_targets = [(a_tr, (x1, y1)), (a_tl, (x0, y1)), (a_bl, (x0, y0)), (a_br, (x1, y0))]

    angs = [math.atan2(py - cy, px - cx) % (2.0 * math.pi) for (px, py) in loop_xy]
    # Snap the single loop vertex closest in angle to each of the 4 exact outer rectangle corners!
    snapped = {}
    for target_a, corner_pt in corner_targets:
        best_i = min(range(len(angs)), key=lambda idx: min(abs(angs[idx] - target_a), 2.0 * math.pi - abs(angs[idx] - target_a)))
        snapped[best_i] = corner_pt

    for idx, (px, py) in enumerate(loop_xy):
        if idx in snapped:
            out.append(snapped[idx])
            continue
        dx = px - cx
        dy = py - cy
        ts = []
        if dx > 1e-6:
            ts.append((x1 - cx) / dx)
        elif dx < -1e-6:
            ts.append((x0 - cx) / dx)
        if dy > 1e-6:
            ts.append((y1 - cy) / dy)
        elif dy < -1e-6:
            ts.append((y0 - cy) / dy)
        t = min(ts) if ts else 1.0
        out.append((cx + dx * t, cy + dy * t))
    return out


def add_planar_uv_quad(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    ref_x0: float,
    ref_x1: float,
    ref_y0: float,
    ref_y1: float,
    outward_hint_g: tuple[float, float, float] | None = None,
    smooth: bool = False,
) -> bmesh.types.BMFace:
    """Adds a face with continuous planar (x,y)->(u,v) mapping and mathematically guaranteed outward normal!"""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    pts_b = [gvec(x, y, z) for (x, y, z) in pts_g]
    pts_ordered = list(pts_g)
    if outward_hint_g is not None and len(pts_b) >= 3:
        n_test = (pts_b[1] - pts_b[0]).cross(pts_b[2] - pts_b[0])
        if n_test.dot(gvec(*outward_hint_g)) < 0.0:
            pts_b = list(reversed(pts_b))
            pts_ordered = list(reversed(pts_ordered))
    vs = [bm.verts.new(p) for p in pts_b]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = smooth
    for lp, (x, y, _z) in zip(f.loops, pts_ordered):
        pu = float(np.clip((x - ref_x0) / max(ref_x1 - ref_x0, 1e-5), 0.0, 1.0))
        pv = float(np.clip((y - ref_y0) / max(ref_y1 - ref_y0, 1e-5), 0.0, 1.0))
        lp[uv_layer].uv = (u0 + pu * du, v0 + pv * dv)
    return f


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = UV_TI_STEEL,
    cap_ends: bool = True,
    smooth: bool = True,
) -> list:
    v0 = gvec(*p0_g)
    v1 = gvec(*p1_g)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(z_axis)
    mat_xform = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()

    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat_xform,
    )
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    bmesh.ops.recalc_face_normals(bm, faces=faces)

    uv_layer = bm.loops.layers.uv.verify()
    u0, v0_uv, u1, v1_uv = uv_rect
    du, dv = u1 - u0, v1_uv - v0_uv
    inv_xform = mat_xform.inverted()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth and (abs(f.normal.dot(z_axis)) < 0.85)
        for lp in f.loops:
            loc = inv_xform @ lp.vert.co
            ang = (math.atan2(loc.y, loc.x) / (2.0 * math.pi)) % 1.0
            vt = float(np.clip((loc.z / length) + 0.5, 0.0, 1.0))
            lp[uv_layer].uv = (u0 + ang * du, v0_uv + vt * dv)
    return faces


def add_swept_tube(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_start: bool = True,
    cap_end: bool = True,
    smooth: bool = True,
) -> list:
    if len(pts_g) < 2:
        return []
    pts = [gvec(*p) for p in pts_g]
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    tangents = []
    for i in range(len(pts)):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t1 = (pts[i] - pts[i - 1]).normalized()
            t2 = (pts[i + 1] - pts[i]).normalized()
            t = t1 + t2
            t = t.normalized() if t.length > 1e-5 else t2
        tangents.append(t)

    ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.9 else Vector((1.0, 0.0, 0.0))
    n_cur = tangents[0].cross(ref).normalized()
    b_cur = tangents[0].cross(n_cur).normalized()

    rings = []
    cum_len = [0.0]
    for i in range(1, len(pts)):
        cum_len.append(cum_len[-1] + (pts[i] - pts[i - 1]).length)
    tot_len = max(cum_len[-1], 1e-4)

    for i, p in enumerate(pts):
        if i > 0:
            q = tangents[i - 1].rotation_difference(tangents[i])
            n_cur = (q @ n_cur).normalized()
            b_cur = tangents[i].cross(n_cur).normalized()
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            offset = (n_cur * math.cos(a) + b_cur * math.sin(a)) * radius
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    faces = []
    for i in range(len(rings) - 1):
        va, vb = rings[i], rings[i + 1]
        vt0 = cum_len[i] / tot_len
        vt1 = cum_len[i + 1] / tot_len
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new([va[s], va[ns], vb[ns], vb[s]])
            f.material_index = mat_idx
            f.smooth = smooth
            faces.append(f)
            ut0 = s / segs
            ut1 = (s + 1) / segs
            for lp, uv in zip(
                f.loops,
                [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut0 * du, v0 + vt1 * dv)],
            ):
                lp[uv_layer].uv = uv

    if cap_start:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
        f0.smooth = False
        faces.append(f0)
        _uv_box_project(bm, [f0], uv_rect)
    if cap_end:
        f1 = bm.faces.new(list(rings[-1]))
        f1.material_index = mat_idx
        f1.smooth = False
        faces.append(f1)
        _uv_box_project(bm, [f1], uv_rect)

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def sample_cubic_bezier(p0, p1, p2, p3, steps: int = 8) -> list[tuple[float, float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        z = mt**3 * p0[2] + 3 * mt**2 * t * p1[2] + 3 * mt * t**2 * p2[2] + t**3 * p3[2]
        pts.append((x, y, z))
    return pts


def add_torus_ring(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    r_major: float,
    r_minor: float,
    segs_major: int,
    segs_minor: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    smooth: bool = True,
) -> list:
    c_b = gvec(*center_g)
    n_b = gvec(*normal_g).normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(n_b.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_ref.cross(n_b).normalized()
    ty = n_b.cross(tx).normalized()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    uv_layer = bm.loops.layers.uv.verify()

    rings = []
    for i in range(segs_major):
        a = i * 2.0 * math.pi / segs_major
        rad_dir = tx * math.cos(a) + ty * math.sin(a)
        rc = c_b + rad_dir * r_major
        sub = []
        for j in range(segs_minor):
            b = j * 2.0 * math.pi / segs_minor
            p = rc + (rad_dir * math.cos(b) + n_b * math.sin(b)) * r_minor
            sub.append(bm.verts.new(p))
        rings.append(sub)

    faces = []
    for i in range(segs_major):
        ni = (i + 1) % segs_major
        for j in range(segs_minor):
            nj = (j + 1) % segs_minor
            f = bm.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]])
            f.material_index = mat_idx
            f.smooth = smooth
            faces.append(f)
            uvs = [
                (u0 + (i / segs_major) * du, v0 + (j / segs_minor) * dv),
                (u0 + ((i + 1) / segs_major) * du, v0 + (j / segs_minor) * dv),
                (u0 + ((i + 1) / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
                (u0 + (i / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
            ]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_oriented_placard(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    outward_g: tuple[float, float, float],
    width: float,
    height: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    up_hint_g: tuple[float, float, float] = (0.0, 1.0, 0.0),
) -> None:
    c = Vector(center_g)
    n = Vector(outward_g).normalized()
    up_h = Vector(up_hint_g).normalized()
    right = up_h.cross(n).normalized()
    up = n.cross(right).normalized()

    p_bl = c - right * (width * 0.5) - up * (height * 0.5)
    p_br = c + right * (width * 0.5) - up * (height * 0.5)
    p_tr = c + right * (width * 0.5) + up * (height * 0.5)
    p_tl = c - right * (width * 0.5) + up * (height * 0.5)

    u0, v0, u1, v1 = uv_rect
    vs = [bm.verts.new(gvec(p.x, p.y, p.z)) for p in (p_bl, p_br, p_tr, p_tl)]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
        lp[uv_layer].uv = uv


def add_oriented_disc(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    outward_g: tuple[float, float, float],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    up_hint_g: tuple[float, float, float] = (0.0, 1.0, 0.0),
) -> None:
    c = Vector(center_g)
    n = Vector(outward_g).normalized()
    up_h = Vector(up_hint_g).normalized()
    right = up_h.cross(n).normalized()
    up = n.cross(right).normalized()

    u0, v0, u1, v1 = uv_rect
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.5 * (u1 - u0), 0.5 * (v1 - v0)

    ring_v = []
    ring_uv = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        p = c + (right * ca + up * sa) * radius
        ring_v.append(bm.verts.new(gvec(p.x, p.y, p.z)))
        ring_uv.append((uc + ca * ru, vc + sa * rv))
    f = bm.faces.new(ring_v)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, ring_uv):
        lp[uv_layer].uv = uv


def add_copv_tank(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radius: float,
    cyl_len: float,
    segs_circ: int,
    dome_rings: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    cx, cy, cz = center_g
    half_c = cyl_len * 0.5
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    uv_layer = bm.loops.layers.uv.verify()

    stations = []
    for k in range(dome_rings):
        ang = -math.pi * 0.5 + (math.pi * 0.5) * (k / dome_rings)
        zl = -half_c + math.sin(ang) * radius * 0.85
        rl = max(0.018, math.cos(ang) * radius)
        vf = 0.08 * (k / dome_rings)
        stations.append((zl, rl, vf))
    for k in range(5):
        t = k / 4.0
        zl = -half_c + t * cyl_len
        vf = 0.08 + 0.84 * t
        stations.append((zl, radius, vf))
    for k in range(1, dome_rings + 1):
        ang = (math.pi * 0.5) * (k / dome_rings)
        zl = half_c + math.sin(ang) * radius * 0.85
        rl = max(0.018, math.cos(ang) * radius)
        vf = 0.92 + 0.08 * (k / dome_rings)
        stations.append((zl, rl, vf))

    rings = []
    for zl, rl, _ in stations:
        ring = []
        for s in range(segs_circ):
            a = 2.0 * math.pi * s / segs_circ
            ring.append(bm.verts.new(gvec(cx + math.cos(a) * rl, cy + math.sin(a) * rl, cz + zl)))
        rings.append(ring)

    faces = []
    for i in range(len(rings) - 1):
        va, vb = rings[i], rings[i + 1]
        vt0 = stations[i][2]
        vt1 = stations[i + 1][2]
        for s in range(segs_circ):
            ns = (s + 1) % segs_circ
            f = bm.faces.new([va[s], va[ns], vb[ns], vb[s]])
            f.material_index = mat_idx
            f.smooth = True
            faces.append(f)
            ut0 = s / segs_circ
            ut1 = (s + 1) / segs_circ
            for lp, uv in zip(
                f.loops,
                [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut0 * du, v0 + vt1 * dv)],
            ):
                lp[uv_layer].uv = uv

    f_back = bm.faces.new(list(reversed(rings[0])))
    f_back.material_index = mat_idx
    f_back.smooth = False
    faces.append(f_back)
    f_fwd = bm.faces.new(list(rings[-1]))
    f_fwd.material_index = mat_idx
    f_fwd.smooth = False
    faces.append(f_fwd)
    _uv_box_project(bm, [f_back, f_fwd], uv_rect)
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def add_spoked_handwheel(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    radius: float,
    wheel_mat: int,
    wheel_uv: tuple[float, float, float, float],
    stem_mat: int,
    stem_uv: tuple[float, float, float, float],
    stem_len: float = 0.045,
) -> None:
    c = Vector(center_g)
    n = Vector(normal_g).normalized()
    up_h = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_h.cross(n).normalized()
    ty = n.cross(tx).normalized()

    add_torus_ring(bm, center_g, normal_g, radius, radius * 0.145, 14, 6, wheel_mat, wheel_uv, smooth=True)
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        d = tx * math.cos(a) + ty * math.sin(a)
        add_cyl_between(bm, tuple(c + d * (radius * 0.16)), tuple(c + d * (radius * 0.92)), radius * 0.10, radius * 0.09, 6, wheel_mat, wheel_uv, cap_ends=False)
    add_cyl_between(bm, tuple(c - n * stem_len), tuple(c + n * 0.016), radius * 0.20, radius * 0.22, 8, stem_mat, stem_uv)
    add_cyl_between(bm, tuple(c + n * 0.012), tuple(c + n * 0.026), radius * 0.14, radius * 0.14, 6, stem_mat, stem_uv, smooth=False)


def add_pressure_gauge_3d(
    bm_solid: bmesh.types.BMesh,
    bm_glass: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    outward_g: tuple[float, float, float],
    radius: float,
    depth: float,
    m_idx: dict,
    dial_uv: tuple[float, float, float, float],
) -> None:
    c = Vector(center_g)
    n = Vector(outward_g).normalized()
    add_cyl_between(bm_solid, tuple(c - n * depth), tuple(c), radius, radius * 1.03, 14, m_idx["titanium"], UV_TI_GUN)
    add_torus_ring(bm_solid, tuple(c + n * 0.002), tuple(n), radius * 0.96, radius * 0.10, 14, 6, m_idx["titanium"], UV_TI_BRASS)
    add_oriented_disc(bm_solid, tuple(c + n * 0.001), tuple(n), radius * 0.89, 14, m_idx["placards"], dial_uv)
    add_oriented_disc(bm_glass, tuple(c + n * 0.008), tuple(n), radius * 0.89, 12, m_idx["glass"], (0.1, 0.1, 0.9, 0.9))


def add_prism_extrude_x(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    yz_poly: list[tuple[float, float]],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> list:
    v_l = [bm.verts.new(gvec(x0, y, z)) for (y, z) in yz_poly]
    v_r = [bm.verts.new(gvec(x1, y, z)) for (y, z) in yz_poly]
    n = len(yz_poly)
    faces = [bm.faces.new(list(reversed(v_l))), bm.faces.new(v_r)]
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new([v_l[i], v_l[j], v_r[j], v_r[i]]))
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos_g: tuple[float, float, float],
    outward_g: tuple[float, float, float],
    radius: float,
    height: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = UV_TI_STEEL,
) -> None:
    p0 = Vector(pos_g)
    p1 = p0 + Vector(outward_g).normalized() * height
    add_cyl_between(bm, tuple(p0), tuple(p1), radius, radius * 0.95, 6, mat_idx, uv_rect, smooth=False)


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    return obj


def make_empty(name: str, parent: bpy.types.Object | None, loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.15
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    return obj


# ---------------------------------------------------------------------------
# REV 2.0 HERO BUILDER SECTIONS
# ---------------------------------------------------------------------------
def build_pressure_shell_and_roof(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 1: Zero-Overlap 45-deg Mitered Collars, Clean Jambs, Lavacrete EPDM Boot, Large-Format Hull & Vaulted Roof."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    copv = m_idx["copv"]
    gr = m_idx["grating"]

    # --- 1A. INNER BULKHEAD CASSETTE (z = 5.50..5.80) — STRICT 0.000 m COPLANAR OVERLAP! ---
    liner_d = WALL_T + FLANGE_D * 2.0  # 0.396 m
    # Dark gunmetal vertical jamb liners terminate STRICTLY FLUSH at y = FTOP + CLEAR_H (2.330 m)!
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (CLEAR_W * 0.5 + LINER_T * 0.5), FTOP + CLEAR_H * 0.5, WALL_MID_Z), (LINER_T, CLEAR_H, liner_d), ti, UV_TI_GUN, bevel=0.008)
        # Continuous EPDM compression seal strip
        add_box(bm, (sx * (CLEAR_W * 0.5 + 0.004), FTOP + CLEAR_H * 0.5, WALL_OUT_Z - 0.012), (0.014, CLEAR_H, 0.022), ti, UV_TI_EPDM)
    # Horizontal header liner sits STRICTLY ABOVE y = 2.330 m (y in [2.330, 2.450 m]) -> ZERO corner overlap!
    add_box(bm, (0.0, FTOP + CLEAR_H + LINER_T * 0.5, WALL_MID_Z), (OPEN_W, LINER_T, liner_d), ti, UV_TI_GUN, bevel=0.008)
    add_box(bm, (0.0, FTOP + CLEAR_H + 0.004, WALL_OUT_Z - 0.012), (CLEAR_W, 0.014, 0.022), ti, UV_TI_EPDM)
    # Brushed stainless threshold sill plate
    add_box(bm, (0.0, FTOP + 0.008, WALL_MID_Z), (OPEN_W + COLLAR_W * 2.0, 0.016, liner_d + 0.08), ti, UV_TI_STEEL, bevel=0.003)

    # Single Closed Continuous 45-deg Mitered Inverted-U Collars (Hab-side + Chamber-side) — ZERO "cat ears", ZERO Z-fighting!
    collar_inner_hw = 0.800
    collar_inner_y1 = FTOP + CLEAR_H + 0.100  # 2.430 m -> uniform outer top y = 2.430 + 0.160 = 2.590 m!
    add_mitered_u_collar(bm, collar_inner_hw, FTOP, collar_inner_y1, COLLAR_W, WALL_IN_Z - FLANGE_D, WALL_IN_Z, ti, UV_TI_MONOLITH, chamfer=0.007)
    add_mitered_u_collar(bm, collar_inner_hw, FTOP, collar_inner_y1, COLLAR_W, WALL_OUT_Z, WALL_OUT_Z + FLANGE_D, ti, UV_TI_MONOLITH, chamfer=0.007)

    # Continuous 18 mm Recessed Dark EPDM/Silicone Expansion Boot sealing Hab-side collar cleanly into Lavacrete layers!
    add_mitered_u_collar(bm, collar_inner_hw + COLLAR_W, FTOP, collar_inner_y1 + COLLAR_W, 0.018, WALL_IN_Z - 0.026, WALL_IN_Z + 0.004, ti, UV_TI_EPDM, chamfer=0.003)

    # Perimeter hex bolts on Hab-side mitered flange — lintel bolts shifted cleanly OUTSIDE +-0.30 m beacon bezel!
    bolt_z_in = WALL_IN_Z - FLANGE_D
    for sx in (-1.0, 1.0):
        bx = sx * (collar_inner_hw + COLLAR_W * 0.5)  # +-0.880 m
        for by in (0.24, 0.68, 1.12, 1.56, 2.00, 2.32):
            add_hex_bolt(bm, (bx, FTOP + by, bolt_z_in), (0.0, 0.0, -1.0), 0.017, 0.016, ti)
    for bx in (-0.78, -0.46, +0.46, +0.78):  # Rev 2.0 Spec: strictly outside +-0.30 m beacon housing!
        add_hex_bolt(bm, (bx, collar_inner_y1 + COLLAR_W * 0.5, bolt_z_in), (0.0, 0.0, -1.0), 0.017, 0.016, ti)

    # Lavacrete wall exterior mating collar & dark elastomeric expansion gasket (z = 5.78..5.86)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (CH_OUT_X + 0.025), FTOP + CH_WALL_H * 0.5, WALL_OUT_Z + 0.025), (0.075, CH_WALL_H + 0.16, 0.09), ti, UV_TI_EPDM, bevel=0.008)
    add_box(bm, (0.0, ROOF_CROWN_TOP_Y - 0.02, WALL_OUT_Z + 0.02), (ROOF_CROWN_HW * 2.0 + 0.16, 0.09, 0.09), ti, UV_TI_EPDM, bevel=0.008)

    # --- 1B. SOLID FOUNDATION BASE SKIRT, SUMP PAN & INTERIOR DUST-CAPTURE FLOOR GRATING ---
    plinth_w = CH_OUT_X * 2.0 + 0.10
    plinth_z0, plinth_z1 = WALL_IN_Z, OUTER_Z1
    add_box(bm, (0.0, (GRADE_Y + 0.125) * 0.5, (plinth_z0 + plinth_z1) * 0.5), (plinth_w, 0.145, plinth_z1 - plinth_z0), ti, UV_TI_DUST, bevel=0.010)
    rim_h = FTOP - 0.125
    rim_yc = 0.125 + rim_h * 0.5
    add_box(bm, (0.0, rim_yc, CH_Z0 + 0.10), (CH_OUT_X * 2.0, rim_h, 0.22), ti, UV_TI_GUN)
    add_box(bm, (0.0, rim_yc, CH_Z1 + 0.12), (CH_OUT_X * 2.0, rim_h, 0.30), ti, UV_TI_GUN)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (CH_HW - 0.04), rim_yc, CH_ZC), (0.36, rim_h, CH_LEN), ti, UV_TI_GUN)
    add_box(bm, (0.0, 0.128, CH_ZC), (3.10, 0.016, 2.28), ti, UV_TI_GUN)
    for sz_rib in (6.30, 6.83, 7.37, 7.90):
        add_box(bm, (0.0, 0.148, sz_rib), (2.94, 0.024, 0.036), ti, UV_TI_GUN)
    for gx_div in (-0.49, +0.49):
        add_box(bm, (gx_div, FTOP - 0.008, CH_ZC), (0.036, 0.018, 1.88), ti, UV_TI_GUN)
    for gz_div in (6.78, 7.42):
        add_box(bm, (0.0, FTOP - 0.008, gz_div), (2.92, 0.018, 0.036), ti, UV_TI_GUN)
    for gx in (-0.98, 0.0, +0.98):
        for gz in (6.46, 7.10, 7.74):
            add_box(bm, (gx, FTOP - 0.011, gz), (0.94, 0.022, 0.60), gr, UV_GRATE_INT)
    add_box(bm, (0.0, FTOP + 0.002, CH_Z0 + 0.22), (1.42, 0.005, 0.095), yel, UV_YEL_HAZ)
    add_box(bm, (0.0, FTOP + 0.002, CH_Z1 - 0.22), (1.42, 0.005, 0.095), yel, UV_YEL_HAZ)

    # --- 1C. LARGE-FORMAT PRESSURE CHAMBER SIDE WALLS & HOLLOW ARMORED WEST DOOR POCKETS ---
    skirt_h = 0.52
    upper_h = CH_WALL_H - skirt_h
    e_len = OUTER_Z1 - CH_Z0
    e_zc = (CH_Z0 + OUTER_Z1) * 0.5
    add_box(bm, (CH_HW + CH_WALL_T * 0.5, FTOP + skirt_h * 0.5, e_zc), (CH_WALL_T, skirt_h, e_len), ti, UV_TI_DUST, bevel=0.007)
    add_box(bm, (CH_HW + CH_WALL_T * 0.5, FTOP + skirt_h + upper_h * 0.5, e_zc), (CH_WALL_T, upper_h, e_len), ti, UV_TI_HULL, bevel=0.007)
    add_box(bm, (CH_HW + 0.006, FTOP + 1.26, CH_ZC), (0.020, 1.84, 2.36), copv, UV_COPV_LINER)

    w_len = 2.24
    add_box(bm, (-CH_HW - CH_WALL_T * 0.5, FTOP + skirt_h * 0.5, CH_ZC), (CH_WALL_T, skirt_h, w_len), ti, UV_TI_DUST, bevel=0.007)
    add_box(bm, (-CH_HW - CH_WALL_T * 0.5, FTOP + skirt_h + upper_h * 0.5, CH_ZC), (CH_WALL_T, upper_h, w_len), ti, UV_TI_HULL, bevel=0.007)
    add_box(bm, (-CH_HW - 0.006, FTOP + 1.26, CH_ZC), (0.020, 1.84, 2.20), copv, UV_COPV_LINER)

    # Twin HOLLOW Armored West Door-Pocket Housings (strictly x <= -1.66)
    for pz in (INNER_DOOR_POS[2], OUTER_DOOR_POS[2]):
        p_x0, p_x1 = -2.30, -CH_HW - 0.01
        p_xc = (p_x0 + p_x1) * 0.5
        p_w = p_x1 - p_x0
        for sz_wall in (-1.0, 1.0):
            add_box(bm, (p_xc, FTOP + skirt_h * 0.5, pz + sz_wall * 0.115), (p_w, skirt_h, 0.042), ti, UV_TI_DUST)
            add_box(bm, (p_xc, FTOP + skirt_h + upper_h * 0.5, pz + sz_wall * 0.115), (p_w, upper_h, 0.042), ti, UV_TI_HULL, bevel=0.005)
        add_box(bm, (p_x0 + 0.032, FTOP + CH_WALL_H * 0.5, pz), (0.064, CH_WALL_H + 0.04, 0.275), ti, UV_TI_GUN, bevel=0.009)
        add_box(bm, (p_xc, FTOP + CH_WALL_H + 0.022, pz), (p_w + 0.02, 0.055, 0.275), ti, UV_TI_GUN, bevel=0.007)
        add_box(bm, (p_xc, (GRADE_Y + FTOP) * 0.5, pz), (p_w + 0.02, DECK_H, 0.275), ti, UV_TI_DUST, bevel=0.007)
        for ry_band in (0.55, 1.26, 1.98):
            add_box(bm, (p_xc - 0.02, FTOP + ry_band, pz), (p_w, 0.044, 0.292), ti, UV_TI_GUN)
        for by in (0.45, 1.08, 1.72):
            add_hex_bolt(bm, (p_x0, FTOP + by, pz - 0.07), (-1.0, 0.0, 0.0), 0.014, 0.014, ti)
            add_hex_bolt(bm, (p_x0, FTOP + by, pz + 0.07), (-1.0, 0.0, 0.0), 0.014, 0.014, ti)

    # Inner South bulkhead interior satin billet cladding (zero bare Lavacrete inside chamber!)
    add_box(bm, (1.20, FTOP + CH_WALL_H * 0.5, CH_Z0 + 0.035), (0.94, CH_WALL_H, 0.070), ti, UV_TI_MONOLITH, bevel=0.006)
    add_box(bm, (-1.29, FTOP + CH_WALL_H * 0.5, CH_Z0 + 0.008), (0.76, CH_WALL_H, 0.016), ti, UV_TI_MONOLITH)
    add_box(bm, (0.0, FTOP + 2.40, CH_Z0 + 0.018), (ROOF_CROWN_HW * 2.0 + 0.24, 0.34, 0.036), ti, UV_TI_MONOLITH)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.38, FTOP + 2.25, CH_Z0 + 0.018), (1.16, 0.32, 0.036), ti, UV_TI_MONOLITH, rot_euler_g=(0.0, 0.0, -sx * 15.0))

    # --- 1D. OUTER BULKHEAD WALLS & ZERO-OVERLAP 45-DEG MITERED EXTERIOR COLLAR (z = 8.40..8.66) ---
    wing_w = CH_OUT_X - (CLEAR_W * 0.5)  # 1.09 m
    for sx in (-1.0, 1.0):
        wx = sx * (CLEAR_W * 0.5 + wing_w * 0.5)
        add_box(bm, (wx, FTOP + skirt_h * 0.5, OUTER_MID), (wing_w, skirt_h, OUTER_Z1 - OUTER_Z0), ti, UV_TI_DUST, bevel=0.007)
        add_box(bm, (wx, FTOP + skirt_h + upper_h * 0.5, OUTER_MID), (wing_w, upper_h, OUTER_Z1 - OUTER_Z0), ti, UV_TI_HULL, bevel=0.007)
        # Clean vertical dark gunmetal jamb liners terminating STRICTLY FLUSH at y = 2.330 m!
        add_box(bm, (sx * (CLEAR_W * 0.5 + LINER_T * 0.5), FTOP + CLEAR_H * 0.5, OUTER_MID), (LINER_T, CLEAR_H, 0.30), ti, UV_TI_GUN, bevel=0.008)
        add_box(bm, (sx * (CLEAR_W * 0.5 + 0.004), FTOP + CLEAR_H * 0.5, OUTER_Z0 + 0.015), (0.014, CLEAR_H, 0.022), ti, UV_TI_EPDM)
    # Outer header strictly above y = 2.330 m -> ZERO coplanar jamb/header overlap!
    add_box(bm, (0.0, FTOP + CLEAR_H + 0.145, OUTER_MID), (OPEN_W, 0.29, 0.28), ti, UV_TI_GUN, bevel=0.008)
    add_box(bm, (0.0, FTOP + 2.40, OUTER_MID), (ROOF_CROWN_HW * 2.0 + 0.12, 0.28, 0.26), ti, UV_TI_HULL, bevel=0.008)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.38, FTOP + 2.24, OUTER_MID), (0.98, 0.28, 0.26), ti, UV_TI_HULL, bevel=0.006, rot_euler_g=(0.0, 0.0, -sx * 15.0))
    # Stainless exterior doorway threshold sill
    add_box(bm, (0.0, FTOP + 0.008, OUTER_MID), (OPEN_W + COLLAR_W * 2.0, 0.016, 0.36), ti, UV_TI_STEEL, bevel=0.003)

    # Single Closed Continuous 45-deg Mitered Exterior Mars Flange Collar (ZERO "cat ears", ZERO Z-fighting!)
    add_mitered_u_collar(bm, collar_inner_hw, FTOP, collar_inner_y1, COLLAR_W, OUTER_Z1, OUTER_Z1 + FLANGE_D, ti, UV_TI_GUN, chamfer=0.007)
    ext_bolt_z = OUTER_Z1 + FLANGE_D
    for sx in (-1.0, 1.0):
        bx = sx * (collar_inner_hw + COLLAR_W * 0.5)
        for by in (0.24, 0.64, 1.04, 1.44, 1.84, 2.22):
            add_hex_bolt(bm, (bx, FTOP + by, ext_bolt_z), (0.0, 0.0, 1.0), 0.017, 0.016, ti)
    for bx in (-0.78, -0.46, +0.46, +0.78):  # Strictly clear of +-0.32 m hooded outer status beacon!
        add_hex_bolt(bm, (bx, collar_inner_y1 + COLLAR_W * 0.5, ext_bolt_z), (0.0, 0.0, 1.0), 0.017, 0.016, ti)

    # --- 1E. VAULTED AEROSPACE ROOF, 6 STRUCTURAL HULL RIBS, CORNER LIFT LUGS & ROOF VENT MANIFOLD ---
    roof_len = ROOF_Z1 - ROOF_Z0
    roof_zc = (ROOF_Z0 + ROOF_Z1) * 0.5
    add_box(bm, (0.0, (ROOF_CROWN_BOT_Y + ROOF_CROWN_TOP_Y) * 0.5, roof_zc), (ROOF_CROWN_HW * 2.0, ROOF_CROWN_TOP_Y - ROOF_CROWN_BOT_Y, roof_len), ti, UV_TI_HULL, bevel=0.010)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.38, FTOP + 2.34, roof_zc), (1.02, 0.13, roof_len), ti, UV_TI_HULL, bevel=0.008, rot_euler_g=(0.0, 0.0, -sx * 15.0))
        add_box(bm, (sx * 1.85, FTOP + 2.21, roof_zc), (0.08, 0.08, roof_len + 0.04), ti, UV_TI_GUN, bevel=0.007)

    add_box(bm, (0.0, ROOF_CROWN_TOP_Y + 0.006, roof_zc), (1.42, 0.012, roof_len - 0.24), gr, UV_GRATE_EXT)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.88, ROOF_CROWN_TOP_Y + 0.018, roof_zc), (0.055, 0.036, roof_len - 0.08), yel, UV_YEL_SOLID)

    rib_zs = [5.92, 6.44, 6.96, 7.48, 8.00, 8.54]
    for rz in rib_zs:
        add_box(bm, (0.0, ROOF_CROWN_TOP_Y + 0.004, rz), (ROOF_CROWN_HW * 2.0 + 0.06, 0.044, 0.092), ti, UV_TI_GUN, bevel=0.007)
        for sx in (-1.0, 1.0):
            add_box(bm, (sx * 1.39, FTOP + 2.39, rz), (1.06, 0.14, 0.092), ti, UV_TI_GUN, bevel=0.007, rot_euler_g=(0.0, 0.0, -sx * 15.0))
            if sx > 0.0 or (rz > 6.10 and rz < 8.10):
                add_box(bm, (sx * (CH_OUT_X + 0.030), FTOP + CH_WALL_H * 0.5, rz), (0.078, CH_WALL_H + 0.08, 0.092), ti, UV_TI_GUN, bevel=0.007)
                add_box(bm, (sx * (CH_OUT_X + 0.048), FTOP + 0.14, rz), (0.095, 0.22, 0.115), ti, UV_TI_DUST)

    for sx in (-1.0, 1.0):
        for lz in (6.02, 8.48):
            add_box(bm, (sx * 1.72, FTOP + 2.34, lz), (0.14, 0.16, 0.055), ti, UV_TI_GUN)
            add_torus_ring(bm, (sx * 1.72, FTOP + 2.45, lz), (0.0, 0.0, 1.0), 0.045, 0.014, 10, 6, yel, UV_YEL_SOLID)

    vx, vy, vz = -1.36, FTOP + 2.44, 7.12
    add_box(bm, (vx, vy, vz), (0.42, 0.14, 0.96), ti, UV_TI_GUN, bevel=0.010, rot_euler_g=(0.0, 0.0, 15.0))
    for fi in range(6):
        fz = vz - 0.34 + fi * 0.136
        add_box(bm, (vx - 0.08, vy + 0.07, fz), (0.28, 0.024, 0.062), ti, UV_TI_HULL, rot_euler_g=(22.0, 0.0, 15.0))
    for dvz in (vz - 0.26, vz + 0.26):
        add_cyl_between(bm, (vx + 0.12, vy + 0.01, dvz), (vx + 0.09, vy + 0.13, dvz), 0.052, 0.040, 10, ti, UV_TI_BRASS)
        add_cyl_between(bm, (vx + 0.09, vy + 0.13, dvz), (vx + 0.08, vy + 0.17, dvz), 0.058, 0.048, 10, ti, UV_TI_STEEL)
    vent_curve = sample_cubic_bezier((vx + 0.10, vy + 0.09, vz - 0.26), (vx + 0.13, vy + 0.17, vz - 0.10), (vx + 0.13, vy + 0.17, vz + 0.10), (vx + 0.10, vy + 0.09, vz + 0.26), 5)
    add_swept_tube(bm, vent_curve, 0.018, 8, ti, UV_TI_STEEL)


def build_side_copv_rack_and_plumbing(bm: bmesh.types.BMesh, bm_glass: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 2: East Side N2/O2 Gas-Reclaim COPV Rack, Braided Flex Hoses, Valves & 65-105 kPa Analog Gauges."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    copv = m_idx["copv"]
    pl = m_idx["placards"]

    rack_x0 = CH_OUT_X
    tank_x = CH_OUT_X + 0.245
    tank_zc = 7.04
    tank_r = 0.142
    tank_cyl_len = 1.34
    y_n2 = FTOP + 1.38
    y_o2 = FTOP + 1.80

    for sz_st in (6.44, 7.04, 7.64):
        add_box(bm, (rack_x0 + 0.085, FTOP + 1.56, sz_st), (0.14, 1.04, 0.065), ti, UV_TI_GUN, bevel=0.007)
    cage_x = tank_x + tank_r + 0.065
    for cy_rail in (y_n2 - 0.18, y_o2 + 0.18):
        add_cyl_between(bm, (cage_x, cy_rail, 6.24), (cage_x, cy_rail, 7.90), 0.016, 0.016, 8, ti, UV_TI_GUN)
        for ez in (6.24, 7.90):
            add_cyl_between(bm, (rack_x0 + 0.02, cy_rail, ez), (cage_x, cy_rail, ez), 0.016, 0.016, 8, ti, UV_TI_GUN)
    for ez in (6.24, 7.90):
        add_cyl_between(bm, (cage_x, y_n2 - 0.18, ez), (cage_x, y_o2 + 0.18, ez), 0.016, 0.016, 8, ti, UV_TI_GUN)
        add_cyl_between(bm, (rack_x0 + 0.04, FTOP + 0.22, ez), (cage_x - 0.02, y_n2 - 0.18, ez), 0.018, 0.018, 8, ti, UV_TI_GUN)
        add_box(bm, (rack_x0 + 0.03, FTOP + 0.22, ez), (0.08, 0.10, 0.10), ti, UV_TI_DUST)

    add_copv_tank(bm, (tank_x, y_n2, tank_zc), tank_r, tank_cyl_len, 20, 3, copv, UV_COPV_N2)
    add_copv_tank(bm, (tank_x, y_o2, tank_zc), tank_r, tank_cyl_len, 20, 3, copv, UV_COPV_O2)

    for ty in (y_n2, y_o2):
        add_cyl_between(bm, (tank_x, ty, tank_zc + tank_cyl_len * 0.5 + 0.10), (tank_x, ty, tank_zc + tank_cyl_len * 0.5 + 0.21), 0.048, 0.032, 10, ti, UV_TI_BRASS)
        add_cyl_between(bm, (tank_x, ty, tank_zc - tank_cyl_len * 0.5 - 0.10), (tank_x, ty, tank_zc - tank_cyl_len * 0.5 - 0.17), 0.042, 0.028, 10, ti, UV_TI_STEEL)
        for strap_z in (6.44, 7.04, 7.64):
            add_torus_ring(bm, (tank_x, ty, strap_z), (0.0, 0.0, 1.0), tank_r + 0.008, 0.015, 16, 6, ti, UV_TI_GUN)
            add_box(bm, (tank_x + tank_r + 0.020, ty, strap_z), (0.034, 0.044, 0.034), ti, UV_TI_GUN)
            add_hex_bolt(bm, (tank_x + tank_r + 0.037, ty, strap_z), (1.0, 0.0, 0.0), 0.011, 0.014, ti)

    man_x = rack_x0 + 0.10
    man_z = 8.16
    add_box(bm, (man_x, y_o2 - 0.12, man_z), (0.16, 0.20, 0.26), ti, UV_TI_GUN, bevel=0.009)
    add_box(bm, (man_x, y_n2 - 0.14, man_z), (0.16, 0.20, 0.26), ti, UV_TI_GUN, bevel=0.009)
    add_cyl_between(bm, (man_x + 0.04, y_n2 - 0.04, man_z - 0.04), (man_x + 0.04, y_o2 - 0.22, man_z - 0.04), 0.022, 0.022, 8, ti, UV_TI_STEEL)
    add_cyl_between(bm, (man_x + 0.04, y_n2 - 0.04, man_z + 0.05), (man_x + 0.04, y_o2 - 0.22, man_z + 0.05), 0.018, 0.018, 8, ti, UV_TI_BRASS)
    for uy in (y_n2 - 0.02, y_o2 - 0.24):
        add_cyl_between(bm, (man_x + 0.04, uy - 0.018, man_z - 0.04), (man_x + 0.04, uy + 0.018, man_z - 0.04), 0.032, 0.032, 6, ti, UV_TI_BRASS, smooth=False)

    boss_z = tank_zc + tank_cyl_len * 0.5 + 0.20
    hose_o2 = sample_cubic_bezier((tank_x, y_o2, boss_z), (tank_x + 0.02, y_o2, boss_z + 0.16), (man_x + 0.12, y_o2 - 0.08, man_z - 0.14), (man_x + 0.06, y_o2 - 0.12, man_z - 0.08), 6)
    add_swept_tube(bm, hose_o2, 0.020, 8, ti, UV_TI_STEEL)
    hose_n2 = sample_cubic_bezier((tank_x, y_n2, boss_z), (tank_x + 0.02, y_n2, boss_z + 0.16), (man_x + 0.12, y_n2 - 0.10, man_z - 0.14), (man_x + 0.06, y_n2 - 0.14, man_z - 0.08), 6)
    add_swept_tube(bm, hose_n2, 0.020, 8, ti, UV_TI_STEEL)
    hose_ret = sample_cubic_bezier((man_x + 0.02, y_n2 - 0.24, man_z - 0.04), (man_x + 0.08, y_n2 - 0.44, man_z - 0.06), (rack_x0 + 0.22, FTOP + 0.88, 7.82), (rack_x0 + 0.18, FTOP + 0.84, 7.62), 6)
    add_swept_tube(bm, hose_ret, 0.018, 8, ti, UV_TI_STEEL)
    for pz_pt, py_pt in ((6.38, y_n2 - 0.16), (6.54, y_o2 - 0.16)):
        h_in = sample_cubic_bezier((tank_x, py_pt + 0.16, tank_zc - tank_cyl_len * 0.5 - 0.14), (tank_x - 0.02, py_pt + 0.06, pz_pt - 0.10), (rack_x0 + 0.12, py_pt, pz_pt), (rack_x0 - 0.02, py_pt, pz_pt), 5)
        add_swept_tube(bm, h_in, 0.016, 8, ti, UV_TI_STEEL)
        add_cyl_between(bm, (rack_x0 - 0.01, py_pt, pz_pt), (rack_x0 + 0.05, py_pt, pz_pt), 0.034, 0.034, 6, ti, UV_TI_BRASS, smooth=False)

    add_spoked_handwheel(bm, (man_x + 0.145, y_o2 - 0.12, man_z + 0.02), (1.0, 0.0, 0.0), 0.068, yel, UV_YEL_RED, ti, UV_TI_BRASS, stem_len=0.065)
    add_spoked_handwheel(bm, (man_x + 0.145, y_n2 - 0.14, man_z + 0.02), (1.0, 0.0, 0.0), 0.068, ti, UV_TI_BRASS, ti, UV_TI_STEEL, stem_len=0.065)

    g_nrm = (0.86, 0.05, 0.50)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.125, y_o2 + 0.04, man_z + 0.08), g_nrm, 0.072, 0.046, m_idx, UV_GAUGE_HAB)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.125, y_n2 + 0.02, man_z + 0.08), g_nrm, 0.072, 0.046, m_idx, UV_GAUGE_EVA)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.115, y_o2 + 0.04, man_z - 0.09), (1.0, 0.0, 0.0), 0.056, 0.038, m_idx, UV_GAUGE_O2)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.115, y_n2 + 0.02, man_z - 0.09), (1.0, 0.0, 0.0), 0.056, 0.038, m_idx, UV_GAUGE_N2)

    box_x = rack_x0 + 0.155
    box_y = FTOP + 0.56
    box_z = 7.06
    add_box(bm, (box_x, box_y, box_z), (0.31, 0.62, 1.12), ti, UV_TI_GUN, bevel=0.010)
    for fi in range(8):
        fz = box_z - 0.44 + fi * 0.126
        add_box(bm, (box_x + 0.165, box_y - 0.13, fz), (0.042, 0.24, 0.018), ti, UV_TI_HULL)
    add_box(bm, (box_x + 0.158, box_y + 0.14, box_z), (0.012, 0.30, 0.62), ti, UV_TI_STEEL)
    add_oriented_placard(bm, (box_x + 0.166, box_y + 0.14, box_z), (1.0, 0.0, 0.0), 0.59, 0.28, pl, UV_PL_COPV)


def build_glove_access_module(
    bm: bmesh.types.BMesh,
    cx: float,
    wall_z: float,
    face_sign: float,
    m_idx: dict,
    with_dust_hood: bool = False,
) -> None:
    """
    Rev 2.0 NASA-STD-3001 Glove-Friendly RFID + Shrouded Push-Paddle Access Module!
      - ZERO telephone numpad! ZERO hardcoded static kPa!
      - Built cleanly for BOTH Hab-side (face_sign=-1, wall_z=5.500, cx=+1.16)
        and Mars-side (face_sign=+1, wall_z=8.660, cx=+1.14).
      - Height y in [1.280, 1.930] so site_builder.gd live Label3Ds (y=1.84 / 1.86) sit
        DEAD-CENTER inside the unobstructed dark top OLED telemetry viewport!
    """
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    pl = m_idx["placards"]

    # Viewer right vector when facing the access panel:
    #   face_sign = +1 (outward +Z): viewer right = +X
    #   face_sign = -1 (outward -Z): viewer right = -X
    r_sign = face_sign
    mod_d = 0.050
    cz = wall_z + face_sign * (mod_d * 0.5)
    face_z = wall_z + face_sign * mod_d  # 5.450 (Hab) / 8.710 (Mars) -> cleanly behind Label3D (5.430 / 8.746) & min_z >= 5.412!

    # Main beveled dark-anodized housing (W=0.360, H=0.680, y in [1.280, 1.960] -> centers BOTH Hab & Mars Label3Ds inside OLED!)
    add_box(bm, (cx, 1.620, cz), (0.360, 0.680, mod_d), ti, UV_TI_GUN, bevel=0.007)

    if with_dust_hood:
        # Angled Martian dust/sun visor hood overhanging strictly above y = 1.960 m
        add_box(bm, (cx, 1.965, face_z + face_sign * 0.048), (0.382, 0.022, 0.130), ti, UV_TI_GUN, rot_euler_g=(14.0 * face_sign, 0.0, 0.0))
        for sx in (-1.0, 1.0):
            add_box(bm, (cx + sx * 0.178, 1.855, face_z + face_sign * 0.036), (0.020, 0.210, 0.080), ti, UV_TI_GUN)

    # 1. TOP TELEMETRY VIEWPORT (y in [1.770, 1.946], 316 x 176 mm unobstructed dark OLED bay!)
    add_oriented_placard(bm, (cx, 1.858, face_z + face_sign * 0.002), (0.0, 0.0, face_sign), 0.316, 0.172, pl, UV_ACC_OLED)

    # 2. CENTER SLOPED 15-DEG RFID / UWB SUIT-WRIST TAP TARGET (148 x 98 mm, y in [1.565, 1.725])
    rfid_cy = 1.648
    rfid_slope_deg = 15.0
    rfid_rad = math.radians(rfid_slope_deg)
    rfid_n = (0.0, math.sin(rfid_rad), face_sign * math.cos(rfid_rad))
    rfid_up = (0.0, math.cos(rfid_rad), -face_sign * math.sin(rfid_rad))
    add_box(bm, (cx, rfid_cy, face_z + face_sign * 0.008), (0.286, 0.122, 0.020), ti, UV_TI_GUN, rot_euler_g=(-rfid_slope_deg * face_sign, 0.0, 0.0))
    add_oriented_placard(
        bm,
        (cx, rfid_cy + 0.003, face_z + face_sign * 0.020),
        rfid_n,
        0.264,
        0.110,
        pl,
        UV_ACC_RFID,
        up_hint_g=rfid_up,
    )
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx = cx + sx * 0.132
            by = rfid_cy + sy * 0.052
            bz = face_z + face_sign * (0.021 - sy * 0.013)
            add_box(bm, (bx, by, bz), (0.018, 0.014, 0.010), ti, UV_TI_STEEL)

    # 3. BOTTOM CONTROLS (y in [1.310, 1.540]): 2x OVERSIZED SHROUDED GLOVE PUSH-PADDLES + RED MANUAL OVERRIDE!
    pad_y = 1.458
    pad_w = 0.098
    pad_h = 0.084
    pad_d = 0.014
    rail_d = 0.022  # 22 mm deep protective anti-bump side shroud rails!

    paddles = [
        (-0.072 * r_sign, UV_ACC_PAD_CYCLE),
        (+0.072 * r_sign, UV_ACC_PAD_OPEN),
    ]
    for dx_p, uv_p in paddles:
        px = cx + dx_p
        add_box(bm, (px, pad_y, face_z + face_sign * (pad_d * 0.5)), (pad_w, pad_h, pad_d), ti, UV_TI_GUN)
        add_oriented_placard(bm, (px, pad_y, face_z + face_sign * (pad_d + 0.002)), (0.0, 0.0, face_sign), pad_w - 0.008, pad_h - 0.008, pl, uv_p)

    for rx_off in (-0.142, 0.0, +0.142):
        add_box(bm, (cx + rx_off, pad_y, face_z + face_sign * (rail_d * 0.5)), (0.016, pad_h + 0.026, rail_d), ti, UV_TI_STEEL)
    for ry_off in (-0.052, +0.052):
        add_box(bm, (cx, pad_y + ry_off, face_z + face_sign * (rail_d * 0.45)), (0.300, 0.014, rail_d * 0.90), ti, UV_TI_GUN)

    ov_x = cx + 0.078 * r_sign
    ov_y = 1.344
    add_box(bm, (ov_x, ov_y + 0.018, face_z + face_sign * 0.014), (0.118, 0.012, 0.026), yel, UV_YEL_RED)
    for sx in (-1.0, 1.0):
        add_box(bm, (ov_x + sx * 0.054, ov_y, face_z + face_sign * 0.012), (0.012, 0.044, 0.024), yel, UV_YEL_RED)
    add_torus_ring(bm, (ov_x, ov_y - 0.004, face_z + face_sign * 0.016), (0.0, 0.0, face_sign), 0.017, 0.0045, 8, 5, ti, UV_TI_STEEL)
    add_box(bm, (cx - 0.072 * r_sign, ov_y, face_z + face_sign * 0.004), (0.132, 0.046, 0.008), ti, UV_TI_GUN)
    add_oriented_placard(bm, (cx - 0.072 * r_sign, ov_y, face_z + face_sign * 0.010), (0.0, 0.0, face_sign), 0.124, 0.040, pl, UV_PL_MANUAL)


def build_exterior_controls_beacon_and_placards(
    bm: bmesh.types.BMesh,
    bm_outer_beacon: bmesh.types.BMesh,
    bm_inner_beacon: bmesh.types.BMesh,
    m_idx: dict,
) -> None:
    """Section 3: Hooded Status Beacons, Flood Sconce, Rev 2.0 Glove Access Modules & 2K Placards."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    pl = m_idx["placards"]

    # --- 3A. SCULPTED HOODED LED CYCLE BEACON (above outer hatch @ y=2.51, z=8.716) ---
    bx, by, bz = OUTER_BEACON_POS
    add_box(bm, (bx, by, OUTER_Z1 + 0.042), (0.60, 0.112, 0.038), ti, UV_TI_GUN, bevel=0.006)
    add_box(bm, (bx, by + 0.054, OUTER_Z1 + 0.108), (0.62, 0.022, 0.142), ti, UV_TI_GUN, bevel=0.004, rot_euler_g=(12.0, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.295, by + 0.004, OUTER_Z1 + 0.090), (0.024, 0.102, 0.112), ti, UV_TI_GUN)
    for gx in (-0.18, 0.0, +0.18):
        add_cyl_between(bm, (gx, by - 0.036, bz + 0.034), (gx, by + 0.036, bz + 0.034), 0.005, 0.005, 6, ti, UV_TI_STEEL)
    add_box(bm_outer_beacon, (0.0, 0.0, 0.0), (0.52, 0.052, 0.034), pl, UV_EMI_AMBER, bevel=0.005)

    # --- 3B. BOLTED ARMORED EXTERIOR FLOOD SCONCE (y=2.66, z=8.76) ---
    add_box(bm, (0.0, FTOP + 2.47, OUTER_Z1 + 0.085), (0.48, 0.082, 0.145), ti, UV_TI_GUN, bevel=0.008, rot_euler_g=(18.0, 0.0, 0.0))
    for fx in (-0.16, -0.08, 0.0, 0.08, 0.16):
        add_box(bm, (fx, FTOP + 2.51, OUTER_Z1 + 0.09), (0.014, 0.026, 0.11), ti, UV_TI_HULL)
    add_oriented_placard(bm, (0.0, FTOP + 2.435, OUTER_Z1 + 0.115), (0.0, -0.58, 0.81), 0.38, 0.044, pl, UV_EMI_WHITE, up_hint_g=(0.0, 0.81, 0.58))

    # --- 3C. INNER HEADER STATUS BEACON BEZEL & LENS (Hab-side @ y=2.51, z=5.440) ---
    add_box(bm, (0.0, INNER_BEACON_POS[1], WALL_IN_Z - FLANGE_D - 0.002), (0.58, 0.088, 0.028), ti, UV_TI_GUN, bevel=0.005)
    add_box(bm_inner_beacon, (0.0, 0.0, 0.0), (0.52, 0.044, 0.024), pl, UV_EMI_GREEN, bevel=0.004)

    # --- 3D. REV 2.0 GLOVE-FRIENDLY RFID + SHROUDED PUSH-PADDLE ACCESS MODULES (MARS-SIDE & HAB-SIDE!) ---
    build_glove_access_module(bm, 1.14, OUTER_Z1, +1.0, m_idx, with_dust_hood=True)
    # Armored vertical conduit above Mars-side access module
    add_cyl_between(bm, (1.14, 1.94, OUTER_Z1 + 0.024), (1.14, FTOP + 2.26, OUTER_Z1 + 0.024), 0.016, 0.016, 8, ti, UV_TI_STEEL)
    for cy_c in (2.06, 2.24):
        add_box(bm, (1.14, cy_c, OUTER_Z1 + 0.026), (0.056, 0.026, 0.034), ti, UV_TI_GUN)

    build_glove_access_module(bm, 1.16, WALL_IN_Z, -1.0, m_idx, with_dust_hood=False)

    # --- 3E. CRISP 2K STENCILED EXTERIOR PLACARDS & HAZARD TRIM ---
    px, py, pz = -1.24, FTOP + 1.36, OUTER_Z1 + 0.010
    add_box(bm, (px, py, pz), (0.68, 0.49, 0.018), ti, UV_TI_STEEL)
    add_oriented_placard(bm, (px, py, pz + 0.011), (0.0, 0.0, 1.0), 0.65, 0.46, pl, UV_PL_EXT_HERO)
    ext_z = OUTER_Z1 + 0.046
    add_box(bm, (0.0, FTOP + 2.185, ext_z), (1.06, 0.118, 0.014), ti, UV_TI_GUN)
    add_oriented_placard(bm, (0.0, FTOP + 2.185, ext_z + 0.009), (0.0, 0.0, 1.0), 1.02, 0.108, pl, UV_PL_HEADER)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.24, FTOP + 0.24, OUTER_Z1 + 0.010), (0.68, 0.11, 0.018), yel, UV_YEL_HAZ)


def build_ramp_porch_and_handrails(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 4: Perforated Anti-Slip Porch, Boot-Scraper Grate, Flush-Grade Ramp & Exact Tubular Yellow Handrails."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    gr = m_idx["grating"]

    porch_len = PORCH_Z1 - PORCH_Z0
    porch_zc = (PORCH_Z0 + PORCH_Z1) * 0.5
    add_box(bm, (0.0, (GRADE_Y + 0.115) * 0.5, porch_zc), (PORCH_W - 0.14, 0.135, porch_len - 0.06), ti, UV_TI_DUST)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (PORCH_HW - 0.045), (GRADE_Y + FTOP) * 0.5, porch_zc), (0.090, DECK_H, porch_len), ti, UV_TI_GUN, bevel=0.007)
        add_box(bm, (sx * (PORCH_HW + 0.004), FTOP - 0.045, porch_zc), (0.012, 0.065, porch_len - 0.08), yel, UV_YEL_HAZ)
    add_box(bm, (0.0, (GRADE_Y + FTOP) * 0.5, PORCH_Z1 - 0.035), (PORCH_W, DECK_H, 0.070), ti, UV_TI_GUN)

    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.09, FTOP - 0.018, porch_zc), (0.62, 0.036, porch_len - 0.06), gr, UV_GRATE_EXT)
    add_box(bm, (0.0, FTOP - 0.018, 9.46), (1.56, 0.036, 0.48), gr, UV_GRATE_EXT)

    # Recessed Regolith Boot-Scraper Grate
    add_box(bm, (0.0, 0.132, 8.97), (1.52, 0.024, 0.46), ti, UV_TI_DUST)
    for bz_trim in (8.73, 9.21):
        add_box(bm, (0.0, FTOP - 0.008, bz_trim), (1.56, 0.020, 0.032), yel, UV_YEL_SOLID)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.768, FTOP - 0.008, 8.97), (0.032, 0.020, 0.49), yel, UV_YEL_SOLID)
    for bi in range(11):
        bz_bar = 8.765 + bi * 0.041
        add_box(bm, (0.0, FTOP - 0.014, bz_bar), (1.48, 0.032, 0.010), ti, UV_TI_STEEL, rot_euler_g=(-12.0, 0.0, 0.0))
    for bx_tie in (-0.48, 0.0, +0.48):
        add_box(bm, (bx_tie, FTOP - 0.032, 8.97), (0.016, 0.018, 0.44), ti, UV_TI_GUN)

    # Flush-Grade Sloped EVA Access Ramp (exact 8.2971 deg slope, bottom flush at y = -0.020 m)
    ramp_zc = (RAMP_Z0 + RAMP_Z1) * 0.5
    ramp_top_mid_y = (FTOP + GRADE_Y) * 0.5
    add_prism_extrude_x(bm, -RAMP_INNER_HW, +RAMP_INNER_HW, [(GRADE_Y, RAMP_Z0), (FTOP, RAMP_Z0), (GRADE_Y + 0.012, RAMP_Z1), (GRADE_Y, RAMP_Z1)], gr, UV_GRATE_EXT)
    for sx in (-1.0, 1.0):
        xa, xb = min(sx * RAMP_INNER_HW, sx * RAMP_OUTER_HW), max(sx * RAMP_INNER_HW, sx * RAMP_OUTER_HW)
        add_prism_extrude_x(bm, xa, xb, [(GRADE_Y, RAMP_Z0), (FTOP + 0.068, RAMP_Z0), (GRADE_Y + 0.068, RAMP_Z1), (GRADE_Y, RAMP_Z1)], ti, UV_TI_GUN)
        add_box(bm, (sx * (RAMP_INNER_HW + 0.008), ramp_top_mid_y + 0.042, ramp_zc), (0.024, 0.044, RAMP_LEN - 0.06), yel, UV_YEL_HAZ, rot_euler_g=(RAMP_ANG_DEG, 0.0, 0.0))
    for ti_idx in range(8):
        frac = (ti_idx + 0.5) / 8.0
        tz = RAMP_Z0 + frac * RAMP_RUN
        ty = FTOP - frac * RAMP_DROP + 0.004
        add_box(bm, (0.0, ty, tz), (RAMP_INNER_HW * 2.0 - 0.08, 0.010, 0.032), ti, UV_TI_STEEL, rot_euler_g=(RAMP_ANG_DEG, 0.0, 0.0))
    add_prism_extrude_x(bm, -RAMP_OUTER_HW, +RAMP_OUTER_HW, [(GRADE_Y, RAMP_Z1), (GRADE_Y + 0.018, RAMP_Z1), (GRADE_Y, RAMP_Z1 + 0.10)], ti, UV_TI_DUST)

    # Exact Tubular Yellow Safety Handrails (x = +-1.240, porch top y = 1.310 m EXACT!)
    z_front_post = RAMP_Z1 - 0.060
    y_front_deck = FTOP - ((z_front_post - RAMP_Z0) / RAMP_RUN) * RAMP_DROP
    y_front_top = y_front_deck + RAIL_H - RAIL_TOP_R
    y_front_mid = y_front_deck + 0.580

    for sx in (-1.0, 1.0):
        rx = sx * RAIL_X
        stanchions = [
            (PORCH_Z0 + 0.100, FTOP, RAIL_TOP_CY),
            (PORCH_Z1 - 0.040, FTOP, RAIL_TOP_CY),
            (z_front_post, y_front_deck + 0.052, y_front_top - 0.085),
        ]
        for sz_p, y_base, y_top_p in stanchions:
            add_box(bm, (rx, y_base + 0.010, sz_p), (0.115, 0.020, 0.115), ti, UV_TI_GUN)
            for bx_o in (-0.038, +0.038):
                for bz_o in (-0.038, +0.038):
                    add_hex_bolt(bm, (rx + bx_o, y_base + 0.020, sz_p + bz_o), (0.0, 1.0, 0.0), 0.008, 0.010, ti)
            add_cyl_between(bm, (rx, y_base + 0.018, sz_p), (rx, y_top_p, sz_p), 0.022, 0.020, 10, ti, UV_TI_GUN)
            mid_y_here = (y_front_mid if sz_p > 10.5 else RAIL_MID_CY)
            add_cyl_between(bm, (rx, mid_y_here - 0.028, sz_p), (rx, mid_y_here + 0.028, sz_p), 0.027, 0.027, 8, ti, UV_TI_STEEL)
            if sz_p < 10.5:
                add_cyl_between(bm, (rx, y_top_p - 0.030, sz_p), (rx, y_top_p + 0.014, sz_p), 0.027, 0.027, 8, ti, UV_TI_STEEL)

        r_bend = 0.085
        top_pts = [
            (rx, RAIL_TOP_CY, PORCH_Z0),
            (rx, RAIL_TOP_CY, PORCH_Z0 + 0.12),
            (rx, RAIL_TOP_CY, PORCH_Z1 - 0.08),
            (rx, RAIL_TOP_CY - 0.004, PORCH_Z1),
            (rx, RAIL_TOP_CY - 0.016, PORCH_Z1 + 0.08),
            (rx, y_front_top + r_bend * math.sin(RAMP_ANG) + 0.005, z_front_post - r_bend),
        ]
        for k in range(1, 6):
            ang = (math.pi * 0.5) * (k / 5.0)
            top_pts.append((rx, (y_front_top - r_bend) + math.cos(ang) * r_bend, (z_front_post - r_bend) + math.sin(ang) * r_bend))
        add_swept_tube(bm, top_pts, RAIL_TOP_R, 10, yel, UV_YEL_SOLID, cap_start=False, cap_end=False)

        mid_pts = [
            (rx, RAIL_MID_CY, PORCH_Z0),
            (rx, RAIL_MID_CY, PORCH_Z1 - 0.06),
            (rx, RAIL_MID_CY - 0.004, PORCH_Z1),
            (rx, RAIL_MID_CY - 0.015, PORCH_Z1 + 0.06),
            (rx, y_front_mid, z_front_post),
        ]
        add_swept_tube(bm, mid_pts, RAIL_MID_R, 8, yel, UV_YEL_SOLID, cap_start=False, cap_end=False)

        for ry_fl in (RAIL_TOP_CY, RAIL_MID_CY):
            add_cyl_between(bm, (rx, ry_fl, PORCH_Z0 - 0.002), (rx, ry_fl, PORCH_Z0 + 0.024), 0.048, 0.044, 10, ti, UV_TI_GUN)
            add_cyl_between(bm, (rx, ry_fl, PORCH_Z0 + 0.022), (rx, ry_fl, PORCH_Z0 + 0.045), 0.028, 0.026, 8, ti, UV_TI_STEEL)


def build_interior_vestibule(bm: bmesh.types.BMesh, bm_glass: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 5: Interior EVA Vestibule — xEMU Suit Docks, Bench, Guarded CHAMBER EQUALIZER Console & Grab Bars."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    gr = m_idx["grating"]
    pl = m_idx["placards"]

    # Interior ribs & overhead luminaire trough
    for rz in (6.44, 7.10, 7.76):
        for sx in (-1.0, 1.0):
            add_box(bm, (sx * (CH_HW - 0.024), FTOP + 1.12, rz), (0.048, 2.08, 0.068), ti, UV_TI_GUN)
        add_box(bm, (0.0, ROOF_CROWN_BOT_Y - 0.022, rz), (1.84, 0.046, 0.068), ti, UV_TI_GUN)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.11, ROOF_CROWN_BOT_Y - 0.026, CH_ZC), (0.026, 0.056, 1.32), ti, UV_TI_GUN)
    for sz_cap in (-1.0, 1.0):
        add_box(bm, (0.0, ROOF_CROWN_BOT_Y - 0.026, CH_ZC + sz_cap * 0.65), (0.24, 0.056, 0.032), ti, UV_TI_GUN)
    add_oriented_placard(bm, (0.0, ROOF_CROWN_BOT_Y - 0.006, CH_ZC), (0.0, -1.0, 0.0), 0.18, 1.24, pl, UV_EMI_WHITE, up_hint_g=(0.0, 0.0, 1.0))

    # Overhead stainless ceiling grab bars & doorway assist handles
    for sx in (-1.0, 1.0):
        gx = sx * 0.56
        add_cyl_between(bm, (gx, FTOP + 2.19, 6.38), (gx, FTOP + 2.19, 7.82), 0.016, 0.016, 8, ti, UV_TI_STEEL)
        for gz_st in (6.44, 7.10, 7.76):
            add_cyl_between(bm, (gx, FTOP + 2.19, gz_st), (gx, ROOF_CROWN_BOT_Y - 0.01, gz_st), 0.013, 0.016, 6, ti, UV_TI_GUN)
            add_box(bm, (gx, ROOF_CROWN_BOT_Y - 0.012, gz_st), (0.068, 0.020, 0.068), ti, UV_TI_GUN)
    for sx in (-1.0, 1.0):
        gx = sx * 0.84
        add_cyl_between(bm, (gx, FTOP + 1.02, OUTER_Z0 - 0.052), (gx, FTOP + 1.56, OUTER_Z0 - 0.052), 0.015, 0.015, 8, ti, UV_TI_STEEL)
        for gy_s in (1.04, 1.54):
            add_cyl_between(bm, (gx, FTOP + gy_s, OUTER_Z0 - 0.052), (gx, FTOP + gy_s, OUTER_Z0 + 0.005), 0.013, 0.016, 6, ti, UV_TI_GUN)
        if sx > 0.0:
            add_cyl_between(bm, (gx, FTOP + 1.02, CH_Z0 + 0.11), (gx, FTOP + 1.56, CH_Z0 + 0.11), 0.015, 0.015, 8, ti, UV_TI_STEEL)
            for gy_s in (1.04, 1.54):
                add_cyl_between(bm, (gx, FTOP + gy_s, CH_Z0 + 0.055), (gx, FTOP + gy_s, CH_Z0 + 0.11), 0.013, 0.016, 6, ti, UV_TI_GUN)

    # West interior wall: donning bench, 3x xEMU suit cleats & umbilical charge ports
    wx = -CH_HW
    add_box(bm, (wx + 0.19, FTOP + 0.44, CH_ZC), (0.36, 0.044, 1.54), ti, UV_TI_GUN, bevel=0.006)
    add_box(bm, (wx + 0.19, FTOP + 0.464, CH_ZC), (0.31, 0.012, 1.48), gr, UV_GRATE_INT)
    for bz in (6.46, 7.10, 7.74):
        add_box(bm, (wx + 0.15, FTOP + 0.30, bz), (0.28, 0.036, 0.042), ti, UV_TI_GUN, rot_euler_g=(0.0, 0.0, 32.0))
        add_cyl_between(bm, (wx + 0.31, FTOP + 0.02, bz), (wx + 0.31, FTOP + 0.42, bz), 0.018, 0.018, 8, ti, UV_TI_STEEL)
    add_cyl_between(bm, (wx + 0.24, FTOP + 0.10, 6.42), (wx + 0.24, FTOP + 0.10, 7.78), 0.012, 0.012, 6, ti, UV_TI_STEEL)

    add_box(bm, (wx + 0.045, FTOP + 1.66, CH_ZC), (0.070, 0.095, 1.66), ti, UV_TI_GUN)
    add_cyl_between(bm, (wx + 0.095, FTOP + 1.66, 6.28), (wx + 0.095, FTOP + 1.66, 7.92), 0.016, 0.016, 8, ti, UV_TI_STEEL)

    for idx, sz_s in enumerate((6.54, 7.10, 7.66)):
        add_box(bm, (wx + 0.125, FTOP + 1.66, sz_s), (0.14, 0.072, 0.16), ti, UV_TI_MONOLITH)
        for dz_c in (-0.068, +0.068):
            add_box(bm, (wx + 0.215, FTOP + 1.675, sz_s + dz_c), (0.11, 0.042, 0.032), ti, UV_TI_STEEL)
            add_box(bm, (wx + 0.265, FTOP + 1.705, sz_s + dz_c), (0.026, 0.068, 0.030), yel, UV_YEL_SOLID)
        add_torus_ring(bm, (wx + 0.15, FTOP + 1.92, sz_s), (0.0, 1.0, 0.0), 0.095, 0.012, 12, 6, ti, UV_TI_EPDM)
        add_cyl_between(bm, (wx + 0.02, FTOP + 1.92, sz_s), (wx + 0.07, FTOP + 1.92, sz_s), 0.014, 0.014, 6, ti, UV_TI_GUN)
        add_box(bm, (wx + 0.038, FTOP + 1.16, sz_s), (0.064, 0.28, 0.24), ti, UV_TI_GUN)
        add_oriented_placard(bm, (wx + 0.072, FTOP + 1.20, sz_s), (1.0, 0.0, 0.0), 0.20, 0.16, pl, UV_PL_SUIT[idx])
        for dz_u, uv_u in ((-0.055, UV_TI_BRASS), (+0.055, UV_TI_STEEL)):
            add_cyl_between(bm, (wx + 0.068, FTOP + 1.06, sz_s + dz_u), (wx + 0.105, FTOP + 1.06, sz_s + dz_u), 0.022, 0.018, 8, ti, uv_u)
        umb_pts = sample_cubic_bezier((wx + 0.10, FTOP + 1.06, sz_s - 0.055), (wx + 0.18, FTOP + 0.80, sz_s - 0.085), (wx + 0.18, FTOP + 0.78, sz_s + 0.085), (wx + 0.10, FTOP + 1.06, sz_s + 0.055), 6)
        add_swept_tube(bm, umb_pts, 0.013, 6, ti, UV_TI_EPDM)

    # East interior wall: equalizer risers, Rev 2.0 Guarded CHAMBER EQUALIZER console, twin analog gauges & manual dump valve
    ex = CH_HW
    for idx_p, pz_pipe in enumerate((6.36, 6.52)):
        add_cyl_between(bm, (ex - 0.058, FTOP + 0.04, pz_pipe), (ex - 0.058, FTOP + 2.24, pz_pipe), 0.024, 0.024, 8, ti, UV_TI_STEEL)
        for cy_cl in (0.45, 1.15, 1.85):
            add_box(bm, (ex - 0.032, FTOP + cy_cl, pz_pipe), (0.064, 0.036, 0.066), ti, UV_TI_GUN)
        wh_mat, wh_uv = (ti, UV_TI_BRASS) if idx_p == 0 else (yel, UV_YEL_RED)
        add_spoked_handwheel(bm, (ex - 0.115, FTOP + 1.32, pz_pipe), (-1.0, 0.0, 0.0), 0.058, wh_mat, wh_uv, ti, UV_TI_STEEL, stem_len=0.052)

    # Rev 2.0 Interior "CHAMBER EQUALIZER" Console (face at x = 1.572, z = 7.20, y in [1.22, 2.18]):
    #   - Yellow "CHAMBER EQUALIZER" banner sits at y = 2.09..2.15, leaving dark OLED bay y = 1.76..2.08
    #     so site_builder.gd's 3-line ChamberAirlockReadout (y = 1.97) sits DEAD-CENTER with zero header overlap!
    #   - Lower two glove paddles sit dead-center on site_builder.gd buttons to_hab (z=7.08, y=1.37) & to_eva (z=7.32, y=1.37)!
    cx_p = ex - 0.038  # 1.612 m -> face at 1.612 - 0.040 = 1.572 m EXACT!
    cz_p = CH_ZC + 0.10  # 7.20 m
    add_box(bm, (cx_p, 1.700, cz_p), (0.076, 0.960, 0.560), ti, UV_TI_GUN, bevel=0.008)
    add_box(bm, (cx_p - 0.022, 2.185, cz_p), (0.115, 0.024, 0.580), ti, UV_TI_MONOLITH)
    add_oriented_placard(bm, (cx_p - 0.040, 1.700, cz_p), (-1.0, 0.0, 0.0), 0.490, 0.900, pl, UV_PL_DECOMP)

    # Physical 3D Anti-Bump Guard Cage framing TO HAB (z=7.08, y=1.37) & TO MARS EVA (z=7.32, y=1.37) glove paddles!
    g_face_x = cx_p - 0.040  # 1.572 m
    rail_depth = 0.032       # 32 mm deep anti-bump PLSS guard cage!
    for gz_bar in (cz_p - 0.242, cz_p, cz_p + 0.242):
        add_box(bm, (g_face_x - rail_depth * 0.5, 1.405, gz_bar), (rail_depth, 0.285, 0.018), ti, UV_TI_STEEL)
    for gy_bar in (1.262, 1.548):
        add_box(bm, (g_face_x - rail_depth * 0.5, gy_bar, cz_p), (rail_depth, 0.016, 0.502), ti, UV_TI_GUN)
    add_cyl_between(bm, (g_face_x - 0.042, 1.262, cz_p - 0.242), (g_face_x - 0.042, 1.262, cz_p + 0.242), 0.009, 0.009, 8, ti, UV_TI_STEEL)

    # Twin Interior Analog Chamber Pressure Gauges (101.3 kPa HAB w/ 65-105 kPa green arc & 0.7 kPa EVA)
    add_pressure_gauge_3d(bm, bm_glass, (ex - 0.052, FTOP + 1.64, 6.76), (-1.0, 0.0, 0.0), 0.068, 0.044, m_idx, UV_GAUGE_HAB)
    add_pressure_gauge_3d(bm, bm_glass, (ex - 0.052, FTOP + 1.44, 6.76), (-1.0, 0.0, 0.0), 0.068, 0.044, m_idx, UV_GAUGE_EVA)

    # Emergency Manual Equalize Dump-Valve T-Handle & Red Placard (z = 7.78)
    add_box(bm, (ex - 0.036, FTOP + 1.36, 7.78), (0.068, 0.34, 0.26), ti, UV_TI_GUN)
    add_oriented_placard(bm, (ex - 0.072, FTOP + 1.44, 7.78), (-1.0, 0.0, 0.0), 0.22, 0.14, pl, UV_PL_MANUAL)
    add_cyl_between(bm, (ex - 0.060, FTOP + 1.28, 7.78), (ex - 0.135, FTOP + 1.28, 7.78), 0.012, 0.012, 6, ti, UV_TI_STEEL)
    add_cyl_between(bm, (ex - 0.135, FTOP + 1.28, 7.70), (ex - 0.135, FTOP + 1.28, 7.86), 0.016, 0.016, 8, yel, UV_YEL_RED)


def build_monolithic_sliding_pressure_hatch(
    bm_door: bmesh.types.BMesh,
    bm_glass: bmesh.types.BMesh,
    m_idx: dict,
    is_outer: bool,
) -> None:
    """
    Section 6 (REV 2.0 FIRST-PRINCIPLES MONOLITHIC CNC-MACHINED Al-Li 2195 / Ti-6Al-4V BILLET HATCH):
      - Single continuous watertight billet mesh (ZERO 5-slab checkerboard blocks, ZERO bathroom tiles!)
      - Continuous planar UV mapping onto seamless satin billet UV_TI_MONOLITH (and smooth lower Martian ochre dust
        fade along bottom 0.50 m of outer Mars face — ZERO hard seam!)
      - Single-piece cast rounded-corner pressure viewport bezel (R = 45 mm corner fillets + 10 flush perimeter bolts)
      - Inner Hab face (-Z on InnerDoorLeaf): genuine 10 mm CNC-milled recessed orthogrid pocket (R = 35 mm corners)
      - Outer Mars face (+Z on OuterDoorLeaf): 2 integral 45-deg chamfered machined horizontal stiffener ribs
      - Internalized locking-dog linkage: flush-recessed stainless D-handle + manual dogging cam lever in strike-side
        cast pocket + 4 low-profile perimeter lock-dog edge pins (ZERO intersecting surface latch rod!)
    """
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    pl = m_idx["placards"]

    hw = HATCH_W * 0.5   # 0.720 m
    hh = HATCH_H * 0.5   # 1.070 m
    ht = HATCH_T * 0.5   # 0.045 m
    y_split = 0.100      # Internal seamless triangulation split between viewport zone & lower orthogrid/dust zone

    # --- 6A. UPPER MONOLITHIC ZONE (y in [+0.100, +1.070]) WITH GENUINE R = 45 mm ROUNDED VIEWPORT CUTOUT ---
    win_loop = make_rounded_rect_loop(0.0, WIN_Y, WIN_W * 0.5, WIN_H * 0.5, WIN_FILLET_R, segs_per_corner=4)
    out_up_loop = project_loop_to_rect(0.0, WIN_Y, win_loop, -hw, +hw, y_split, +hh)
    n_w = len(win_loop)

    for i in range(n_w):
        j = (i + 1) % n_w
        wx0, wy0 = win_loop[i]
        wx1, wy1 = win_loop[j]
        ox0, oy0 = out_up_loop[i]
        ox1, oy1 = out_up_loop[j]
        # Front (+Z) upper monolithic billet quad — GUARANTEED +Z outward normal!
        add_planar_uv_quad(bm_door, [(wx0, wy0, +ht), (ox0, oy0, +ht), (ox1, oy1, +ht), (wx1, wy1, +ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, 0.0, +1.0))
        # Back (-Z) upper monolithic billet quad — GUARANTEED -Z outward normal!
        add_planar_uv_quad(bm_door, [(ox0, oy0, -ht), (wx0, wy0, -ht), (wx1, wy1, -ht), (ox1, oy1, -ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, 0.0, -1.0))
        # Inner viewport reveal tunnel wall (facing inward toward window center (0, WIN_Y)!)
        mid_wx, mid_wy = 0.5 * (wx0 + wx1), 0.5 * (wy0 + wy1)
        in_n = (-mid_wx, WIN_Y - mid_wy, 0.0)
        add_planar_uv_quad(bm_door, [(wx0, wy0, -ht), (wx0, wy0, +ht), (wx1, wy1, +ht), (wx1, wy1, -ht)], ti, UV_TI_GUN, -hw, +hw, -hh, +hh, outward_hint_g=in_n)
        # Outer slab perimeter edge walls (skip bottom y == y_split seam!)
        if not (abs(oy0 - y_split) < 1e-4 and abs(oy1 - y_split) < 1e-4):
            mid_ox, mid_oy = 0.5 * (ox0 + ox1), 0.5 * (oy0 + oy1)
            out_n = (mid_ox, mid_oy - WIN_Y, 0.0)
            add_planar_uv_quad(bm_door, [(ox0, oy0, +ht), (ox0, oy0, -ht), (ox1, oy1, -ht), (ox1, oy1, +ht)], ti, UV_TI_GUN, -hw, +hw, -hh, +hh, outward_hint_g=out_n)

    # --- 6B. LOWER MONOLITHIC ZONE (y in [-1.070, +0.100]) ---
    # +Z Face: GUARANTEED +Z outward normal (zero backface culling!)
    if is_outer:
        y_dust_top = -hh + 0.500
        add_planar_uv_quad(bm_door, [(-hw, -hh, +ht), (+hw, -hh, +ht), (+hw, y_dust_top, +ht), (-hw, y_dust_top, +ht)], ti, UV_TI_DUST, -hw, +hw, -hh, y_dust_top, outward_hint_g=(0.0, 0.0, +1.0))
        add_planar_uv_quad(bm_door, [(-hw, y_dust_top, +ht), (+hw, y_dust_top, +ht), (+hw, y_split, +ht), (-hw, y_split, +ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, 0.0, +1.0))
    else:
        add_planar_uv_quad(bm_door, [(-hw, -hh, +ht), (+hw, -hh, +ht), (+hw, y_split, +ht), (-hw, y_split, +ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, 0.0, +1.0))

    # -Z Face: GUARANTEED -Z outward normal!
    if not is_outer:
        p_cx, p_cy = -0.060, -0.350
        p_hw, p_hh = 0.420, 0.340
        p_r = 0.035
        p_z_floor = -ht + 0.011
        p_outer_loop = make_rounded_rect_loop(p_cx, p_cy, p_hw, p_hh, p_r, segs_per_corner=4)
        p_inner_loop = make_rounded_rect_loop(p_cx, p_cy, p_hw - 0.012, p_hh - 0.012, max(0.020, p_r - 0.010), segs_per_corner=4)
        p_rect_loop = project_loop_to_rect(p_cx, p_cy, p_outer_loop, -hw, +hw, -hh, y_split)
        n_p = len(p_outer_loop)

        for i in range(n_p):
            j = (i + 1) % n_p
            rx0, ry0 = p_rect_loop[i]
            rx1, ry1 = p_rect_loop[j]
            ox0, oy0 = p_outer_loop[i]
            ox1, oy1 = p_outer_loop[j]
            ix0, iy0 = p_inner_loop[i]
            ix1, iy1 = p_inner_loop[j]
            add_planar_uv_quad(bm_door, [(rx0, ry0, -ht), (ox0, oy0, -ht), (ox1, oy1, -ht), (rx1, ry1, -ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, 0.0, -1.0))
            mid_px, mid_py = 0.5 * (ox0 + ox1), 0.5 * (oy0 + oy1)
            cham_n = (p_cx - mid_px, p_cy - mid_py, -0.5)
            add_planar_uv_quad(bm_door, [(ox0, oy0, -ht), (ix0, iy0, p_z_floor), (ix1, iy1, p_z_floor), (ox1, oy1, -ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=cham_n)
            add_planar_uv_quad(
                bm_door,
                [(ix0, iy0, p_z_floor), (p_cx, p_cy, p_z_floor), (ix1, iy1, p_z_floor)],
                ti,
                UV_TI_MONOLITH,
                -hw,
                +hw,
                -hh,
                +hh,
                outward_hint_g=(0.0, 0.0, -1.0),
            )

        rib_z_c = p_z_floor - 0.0045
        add_box(bm_door, (p_cx, p_cy, rib_z_c), (p_hw * 2.0 - 0.022, 0.032, 0.009), ti, UV_TI_MONOLITH, bevel=0.003)
        for dx_r in (-0.155, +0.155):
            add_box(bm_door, (p_cx + dx_r, p_cy, rib_z_c), (0.032, p_hh * 2.0 - 0.022, 0.009), ti, UV_TI_MONOLITH, bevel=0.003)
            add_cyl_between(bm_door, (p_cx + dx_r, p_cy, p_z_floor), (p_cx + dx_r, p_cy, p_z_floor - 0.0095), 0.034, 0.028, 12, ti, UV_TI_MONOLITH)
    else:
        add_planar_uv_quad(bm_door, [(+hw, -hh, -ht), (-hw, -hh, -ht), (-hw, y_split, -ht), (+hw, y_split, -ht)], ti, UV_TI_MONOLITH, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, 0.0, -1.0))

    # Outer lower perimeter edge walls (GUARANTEED outward normals!)
    add_planar_uv_quad(bm_door, [(-hw, -hh, +ht), (-hw, y_split, +ht), (-hw, y_split, -ht), (-hw, -hh, -ht)], ti, UV_TI_GUN, -hw, +hw, -hh, +hh, outward_hint_g=(-1.0, 0.0, 0.0))
    add_planar_uv_quad(bm_door, [(+hw, y_split, +ht), (+hw, -hh, +ht), (+hw, -hh, -ht), (+hw, y_split, -ht)], ti, UV_TI_GUN, -hw, +hw, -hh, +hh, outward_hint_g=(+1.0, 0.0, 0.0))
    add_planar_uv_quad(bm_door, [(+hw, -hh, +ht), (-hw, -hh, +ht), (-hw, -hh, -ht), (+hw, -hh, -ht)], ti, UV_TI_GUN, -hw, +hw, -hh, +hh, outward_hint_g=(0.0, -1.0, 0.0))

    # Continuous Perimeter Fluorosilicone / EPDM Compression Seal Lip
    add_box(bm_door, (0.0, +hh + 0.004, 0.0), (HATCH_W + 0.012, 0.010, HATCH_T * 0.72), ti, UV_TI_EPDM)
    add_box(bm_door, (0.0, -hh - 0.004, 0.0), (HATCH_W + 0.012, 0.010, HATCH_T * 0.72), ti, UV_TI_EPDM)
    for sx in (-1.0, 1.0):
        add_box(bm_door, (sx * (hw + 0.004), 0.0, 0.0), (0.010, HATCH_H, HATCH_T * 0.72), ti, UV_TI_EPDM)

    # --- 6C. ROUNDED-CORNER BOROSILICATE VIEWPORT GLASS (R = 42 mm, separate node -> cast_shadow = OFF!) ---
    glass_loop = make_rounded_rect_loop(0.0, WIN_Y, WIN_W * 0.5 - 0.006, WIN_H * 0.5 - 0.006, WIN_FILLET_R - 0.003, segs_per_corner=4)
    g_vf = [bm_glass.verts.new(gvec(x, y, +0.010)) for (x, y) in glass_loop]
    g_vb = [bm_glass.verts.new(gvec(x, y, -0.010)) for (x, y) in glass_loop]
    f_gf = bm_glass.faces.new(g_vf)
    f_gb = bm_glass.faces.new(list(reversed(g_vb)))
    f_gf.material_index = m_idx["glass"]
    f_gb.material_index = m_idx["glass"]
    _uv_box_project(bm_glass, [f_gf, f_gb], (0.1, 0.1, 0.9, 0.9))

    # --- 6D. SINGLE-PIECE CAST ROUNDED-CORNER VIEWPORT BEZEL (R = 45 mm) + 10 FLUSH PERIMETER BOLTS ON BOTH FACES ---
    bez_in = make_rounded_rect_loop(0.0, WIN_Y, WIN_W * 0.5 - 0.002, WIN_H * 0.5 - 0.002, WIN_FILLET_R, segs_per_corner=4)
    bez_mid = make_rounded_rect_loop(0.0, WIN_Y, WIN_W * 0.5 + 0.036, WIN_H * 0.5 + 0.036, WIN_FILLET_R + 0.022, segs_per_corner=4)
    bez_out = make_rounded_rect_loop(0.0, WIN_Y, WIN_W * 0.5 + 0.048, WIN_H * 0.5 + 0.048, WIN_FILLET_R + 0.028, segs_per_corner=4)
    n_b = len(bez_in)

    for face in (-1.0, 1.0):
        z0 = face * ht
        z1 = face * (ht + 0.016)
        z2 = face * (ht + 0.005)
        for i in range(n_b):
            j = (i + 1) % n_b
            ix0, iy0 = bez_in[i]
            ix1, iy1 = bez_in[j]
            mx0, my0 = bez_mid[i]
            mx1, my1 = bez_mid[j]
            ox0, oy0 = bez_out[i]
            ox1, oy1 = bez_out[j]
            rad_x = 0.5 * (ox0 + ox1)
            rad_y = 0.5 * (oy0 + oy1) - WIN_Y
            add_planar_uv_quad(bm_door, [(ix0, iy0, z1), (mx0, my0, z1), (mx1, my1, z1), (ix1, iy1, z1)], ti, UV_TI_GUN, -0.35, +0.35, WIN_Y - 0.25, WIN_Y + 0.25, outward_hint_g=(0.0, 0.0, face))
            add_planar_uv_quad(bm_door, [(mx0, my0, z1), (ox0, oy0, z2), (ox1, oy1, z2), (mx1, my1, z1)], ti, UV_TI_GUN, -0.35, +0.35, WIN_Y - 0.25, WIN_Y + 0.25, outward_hint_g=(rad_x, rad_y, face * 0.6))
            add_planar_uv_quad(bm_door, [(ox0, oy0, z2), (ox0, oy0, z0), (ox1, oy1, z0), (ox1, oy1, z2)], ti, UV_TI_GUN, -0.35, +0.35, WIN_Y - 0.25, WIN_Y + 0.25, outward_hint_g=(rad_x, rad_y, 0.0))
            add_planar_uv_quad(bm_door, [(ix0, iy0, z0), (ix0, iy0, z1), (ix1, iy1, z1), (ix1, iy1, z0)], ti, UV_TI_GUN, -0.35, +0.35, WIN_Y - 0.25, WIN_Y + 0.25, outward_hint_g=(-rad_x, -rad_y, 0.0))

        # 10 Flush Countersunk Perimeter Torx/Hex Bolts evenly distributed around rounded viewport bezel!
        bolt_pts = [
            (-0.18, WIN_Y + 0.192), (0.0, WIN_Y + 0.192), (+0.18, WIN_Y + 0.192),
            (-0.18, WIN_Y - 0.192), (0.0, WIN_Y - 0.192), (+0.18, WIN_Y - 0.192),
            (-0.262, WIN_Y + 0.068), (-0.262, WIN_Y - 0.068),
            (+0.262, WIN_Y + 0.068), (+0.262, WIN_Y - 0.068),
        ]
        for bxp, byp in bolt_pts:
            add_hex_bolt(bm_door, (bxp, byp, z1), (0.0, 0.0, face), 0.008, 0.004, ti, UV_TI_STEEL)

        # --- 6E. FACE-SPECIFIC INTEGRAL RIBS, INTERNALIZED FLUSH D-HANDLE + CAM LEVER & PLACARDS ---
        fz = face * ht
        if is_outer and face > 0.0:
            # Outer Mars Face (+Z): 2 subtle integral machined horizontal stiffener ribs (10 mm proud, 45-deg chamfered!)
            # Terminating at x = +0.34 cleanly clear of strike-side cast handle pocket (x in [+0.41, +0.57])!
            for ry_rib in (+0.070, -0.600):
                add_box(bm_door, (-0.130, ry_rib, fz + 0.0055), (0.980, 0.052, 0.011), ti, UV_TI_MONOLITH, bevel=0.004)
            # Outer Mars Hatch Placard centered cleanly between the two integral ribs
            add_box(bm_door, (-0.110, -0.265, fz + 0.003), (0.560, 0.215, 0.006), ti, UV_TI_GUN)
            add_oriented_placard(bm_door, (-0.110, -0.265, fz + 0.007), (0.0, 0.0, +1.0), 0.540, 0.198, pl, UV_PL_DOOR_OUT)
        elif (not is_outer) and face < 0.0:
            # Inner Hab Face (-Z): Bolted safety placard cleanly below the CNC orthogrid pocket (NO hardcoded 101.3 kPa!)
            add_box(bm_door, (-0.060, -0.810, fz - 0.003), (0.540, 0.180, 0.006), ti, UV_TI_GUN)
            add_oriented_placard(bm_door, (-0.060, -0.810, fz - 0.007), (0.0, 0.0, -1.0), 0.520, 0.165, pl, UV_PL_DOOR_IN)
        else:
            # Chamber-facing interior side of each door: clean monolithic placard centered below viewport
            add_box(bm_door, (-0.060, -0.240, fz + face * 0.003), (0.540, 0.200, 0.006), ti, UV_TI_GUN)
            add_oriented_placard(bm_door, (-0.060, -0.240, fz + face * 0.007), (0.0, 0.0, face), 0.520, 0.184, pl, UV_PL_DOOR_IN)

        # Subtle lower diagonal hazard kickplate strip (bottom edge y = -0.965)
        add_box(bm_door, (0.0, -hh + 0.105, fz + face * 0.003), (HATCH_W - 0.12, 0.068, 0.006), yel, UV_YEL_HAZ)

        # INTERNALIZED LOCKING-DOG HARDWARE (ZERO intersecting surface rod!):
        # Flush-recessed cast pocket on strike side (x = +0.505, y = -0.06) housing:
        #   1) Recessed brushed-stainless ergonomic D-handle (total depth <= 26 mm -> clears SHELL_N & pockets!)
        #   2) Machined manual dogging cam lever w/ amber lock-status indicator dot
        px_h = 0.505
        py_h = -0.060
        # 4-sided chamfered cast bezel frame enclosing dark pocket cavity (zero coplanar intersection with ribs!)
        add_box(bm_door, (px_h, py_h, fz + face * 0.003), (0.140, 0.360, 0.006), ti, UV_TI_EPDM)
        for dy_f in (-0.178, +0.178):
            add_box(bm_door, (px_h, py_h + dy_f, fz + face * 0.007), (0.162, 0.020, 0.014), ti, UV_TI_GUN)
        for dx_f in (-0.072, +0.072):
            add_box(bm_door, (px_h + dx_f, py_h, fz + face * 0.007), (0.020, 0.340, 0.014), ti, UV_TI_GUN)

        # Upper pocket: Flush-recessed Stainless D-Handle (y in [-0.01, +0.11])
        hd_z = fz + face * 0.022
        add_cyl_between(bm_door, (px_h, py_h + 0.030, hd_z), (px_h, py_h + 0.145, hd_z), 0.010, 0.010, 8, ti, UV_TI_STEEL)
        for hy_d in (py_h + 0.035, py_h + 0.140):
            add_cyl_between(bm_door, (px_h, hy_d, fz + face * 0.004), (px_h, hy_d, hd_z), 0.009, 0.010, 6, ti, UV_TI_GUN)

        # Lower pocket: Machined Manual Dogging Cam Lever on circular pivot boss (y = -0.155)
        cam_y = py_h - 0.090
        add_cyl_between(bm_door, (px_h, cam_y, fz + face * 0.004), (px_h, cam_y, fz + face * 0.022), 0.026, 0.024, 10, ti, UV_TI_GUN)
        # Sculpted cam throw arm angled cleanly inside pocket
        add_cyl_between(bm_door, (px_h, cam_y, fz + face * 0.019), (px_h - 0.028, cam_y - 0.068, fz + face * 0.023), 0.009, 0.011, 8, ti, UV_TI_STEEL)
        add_cyl_between(bm_door, (px_h - 0.028, cam_y - 0.068, fz + face * 0.018), (px_h - 0.028, cam_y - 0.068, fz + face * 0.028), 0.014, 0.014, 8, yel, UV_YEL_SOLID)

        # 4 Low-Profile Perimeter Lock-Dog Status Pins cleanly at door edges (ZERO long rods!)
        for sx_d in (-1.0, 1.0):
            for dy_d in (-0.72, +0.72):
                add_box(bm_door, (sx_d * 0.655, dy_d, fz + face * 0.006), (0.072, 0.044, 0.012), ti, UV_TI_GUN)
                add_cyl_between(bm_door, (sx_d * 0.665, dy_d, fz + face * 0.008), (sx_d * 0.665, dy_d, fz + face * 0.015), 0.010, 0.010, 6, ti, UV_TI_BRASS, smooth=False)

    # DO NOT call recalc_face_normals across disconnected door quads — every single quad already has exact outward winding!
    bm_door.normal_update()


# ---------------------------------------------------------------------------
# MAIN BUILD, VERIFICATION & GLB EXPORT
# ---------------------------------------------------------------------------
def build_hab_eva_airlock_01() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = generate_all_2k_pbr_textures()
    mat_list, m_idx = create_materials(tex_suite)

    root_empty = make_empty("HabEvaAirlock_Root", None, (0.0, 0.0, 0.0))

    bm_static = bmesh.new()
    bm_static_glass = bmesh.new()
    bm_outer_beacon = bmesh.new()
    bm_inner_beacon = bmesh.new()

    print("[GEO] Building Rev 2.0 Zero-Overlap 45-deg Mitered Collars, Large-Format Hull & Vaulted Roof...")
    build_pressure_shell_and_roof(bm_static, m_idx)

    print("[GEO] Building East N2/O2 COPV Rack, Braided Flex Hoses, Valves & 65-105 kPa Analog Gauges...")
    build_side_copv_rack_and_plumbing(bm_static, bm_static_glass, m_idx)

    print("[GEO] Building Hooded Beacons, Flood Sconce & NASA-STD-3001 RFID/Push-Paddle Access Modules...")
    build_exterior_controls_beacon_and_placards(bm_static, bm_outer_beacon, bm_inner_beacon, m_idx)

    print("[GEO] Building Perforated Anti-Slip Porch, Boot-Scraper Grate, Flush Ramp & Exact Tubular Handrails...")
    build_ramp_porch_and_handrails(bm_static, m_idx)

    print("[GEO] Building Interior EVA Vestibule (Dust Grating, xEMU Suit Docks & Guarded CHAMBER EQUALIZER)...")
    build_interior_vestibule(bm_static, bm_static_glass, m_idx)

    finalize_mesh_obj("Airlock_Shell_Static", bm_static, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("Airlock_GaugeGlass", bm_static_glass, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("OuterStatusBeacon", bm_outer_beacon, mat_list, root_empty, OUTER_BEACON_POS)
    finalize_mesh_obj("InnerStatusBeacon", bm_inner_beacon, mat_list, root_empty, INNER_BEACON_POS)

    print("[GEO] Building Rev 2.0 Monolithic CNC-Machined InnerDoorLeaf (Orthogrid) & OuterDoorLeaf (Chamfered Ribs)...")
    bm_in_door = bmesh.new()
    bm_in_glass = bmesh.new()
    build_monolithic_sliding_pressure_hatch(bm_in_door, bm_in_glass, m_idx, is_outer=False)
    inner_door_obj = finalize_mesh_obj("InnerDoorLeaf", bm_in_door, mat_list, root_empty, INNER_DOOR_POS)
    finalize_mesh_obj("InnerDoorGlass", bm_in_glass, mat_list, inner_door_obj, (0.0, 0.0, 0.0))

    bm_out_door = bmesh.new()
    bm_out_glass = bmesh.new()
    build_monolithic_sliding_pressure_hatch(bm_out_door, bm_out_glass, m_idx, is_outer=True)
    outer_door_obj = finalize_mesh_obj("OuterDoorLeaf", bm_out_door, mat_list, root_empty, OUTER_DOOR_POS)
    finalize_mesh_obj("OuterDoorGlass", bm_out_glass, mat_list, outer_door_obj, (0.0, 0.0, 0.0))

    bpy.context.view_layer.update()

    total_tris = 0
    subnode_stats = {}
    used_mats = set()
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        total_tris += n_tris
        used_idx = {p.material_index for p in mesh.polygons}
        for idx_m in used_idx:
            if idx_m < len(mesh.materials) and mesh.materials[idx_m] is not None:
                used_mats.add(mesh.materials[idx_m].name)

        mw = obj.matrix_world
        omin = [1e9, 1e9, 1e9]
        omax = [-1e9, -1e9, -1e9]
        for v in mesh.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            for ax, val in enumerate((gx, gy, gz)):
                omin[ax] = min(omin[ax], val)
                omax[ax] = max(omax[ax], val)
                g_min[ax] = min(g_min[ax], val)
                g_max[ax] = max(g_max[ax], val)
        loc_b = obj.location
        subnode_stats[obj.name] = {
            "tris": n_tris,
            "local_pivot_godot": [round(loc_b.x, 4), round(loc_b.z, 4), round(-loc_b.y, 4)],
            "aabb_min_godot": [round(x, 4) for x in omin],
            "aabb_max_godot": [round(x, 4) for x in omax],
            "aabb_size_godot": [round(omax[i] - omin[i], 4) for i in range(3)],
            "cast_shadow_recommended": "OFF" if "Glass" in obj.name or "Beacon" in obj.name else "DOUBLE_SIDED",
        }

    manifest = {
        "asset": "HAB-EVA-AIRLOCK-01",
        "revision": "Rev 2.0",
        "glb_filename": "hab_eva_airlock_01.glb",
        "display_name": "Pressurized Habitat EVA Airlock Module Rev 2.0 (Shared H1..H6)",
        "coordinate_origin": "Matches site_builder.gd H2_Living / AirlockStatic origin (0,0,0) directly; zero placement offset needed.",
        "total_tris": total_tris,
        "tri_budget": [14000, 22000],
        "tri_budget_pass": 14000 <= total_tris <= 22000,
        "material_count": len(used_mats),
        "material_budget_max": 6,
        "materials": sorted(used_mats),
        "rev2_engineering_highlights": [
            "Monolithic CNC-machined Al-Li 2195 / Ti-6Al-4V pressure hatches with seamless UV_TI_MONOLITH billet",
            "Single-piece rounded-corner cast viewport bezels (R=45 mm corner fillets) + 10 flush countersunk perimeter bolts",
            "Inner Hab door face: genuine 11 mm recessed CNC orthogrid stiffener pocket (R=35 mm inner corners)",
            "Outer Mars door face: 2 integral 45-deg chamfered horizontal stiffener ribs + seamless 0.50 m lower Martian dust patina",
            "Internalized locking-dog linkage: flush-recessed stainless D-handle + manual dogging cam lever + 4 perimeter edge status pins",
            "Zero-overlap 45-deg mitered inverted-U doorway collars + 18 mm Hab-side EPDM expansion boot + flush y=2.330 m jamb liners",
            "Glove-friendly NASA-STD-3001 access modules (unobstructed live OLED bay + 15-deg sloped RFID/UWB wrist tap + 2x shrouded push-paddles + red manual override; ZERO numpad, ZERO hardcoded kPa)",
            "Guarded interior CHAMBER EQUALIZER console w/ 3D PLSS anti-bump rails + live OLED bay (ZERO hardcoded 101.3 kPa)",
            "Large-format aerospace exterior hull skin sheets + widened 65-105 kPa HAB CHAMBER Bourdon gauge green arc",
        ],
        "overall_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "site_builder_alignment": {
            "hab_north_lavacrete_wall_z": [WALL_IN_Z, WALL_OUT_Z],
            "floor_top_y": FTOP,
            "mars_grade_y": GRADE_Y,
            "inner_clear_opening_godot": {"min": [-0.70, FTOP, WALL_IN_Z], "max": [+0.70, round(FTOP + CLEAR_H, 4), WALL_OUT_Z]},
            "outer_clear_opening_godot": {"min": [-0.70, FTOP, OUTER_Z0], "max": [+0.70, round(FTOP + CLEAR_H, 4), OUTER_Z1]},
            "vaulted_roof_walkable_crown_y": ROOF_CROWN_TOP_Y,
            "porch_deck_bounds_godot": {"min": [-PORCH_HW, GRADE_Y, PORCH_Z0], "max": [PORCH_HW, FTOP, PORCH_Z1]},
            "ramp_bounds_godot": {"min": [-RAMP_OUTER_HW, GRADE_Y, RAMP_Z0], "max": [RAMP_OUTER_HW, FTOP, RAMP_Z1], "slope_deg": round(RAMP_ANG_DEG, 4)},
            "handrail_west_centerline_x": -RAIL_X,
            "handrail_east_centerline_x": +RAIL_X,
            "handrail_porch_top_surface_y": round(RAIL_TOP_CY + RAIL_TOP_R, 4),
            "handrail_ramp_midpoint_top_y": round((FTOP + GRADE_Y) * 0.5 + RAIL_H, 4),
            "inner_door_closed_pivot": list(INNER_DOOR_POS),
            "outer_door_closed_pivot": list(OUTER_DOOR_POS),
            "door_slide_open_travel": list(DOOR_TRAVEL),
            "west_door_pocket_clearance_x": [-2.22, -CH_HW],
            "outer_status_beacon_pivot": list(OUTER_BEACON_POS),
            "inner_status_beacon_pivot": list(INNER_BEACON_POS),
            "glass_nodes_disable_shadows": ["Airlock_GaugeGlass", "InnerDoorGlass", "OuterDoorGlass"],
        },
        "subnodes": subnode_stats,
    }

    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 82)
    print(f"[HAB-EVA-AIRLOCK-01 REV 2.0] TOTAL TRIS     : {total_tris:,} (budget 14,000 - 22,000)")
    print(f"[HAB-EVA-AIRLOCK-01 REV 2.0] MATERIALS      : {len(used_mats)} (budget <= 6): {sorted(used_mats)}")
    print(f"[HAB-EVA-AIRLOCK-01 REV 2.0] OVERALL BOUNDS : min={manifest['overall_bounds_godot']['min']} max={manifest['overall_bounds_godot']['max']}")
    for sname, sinfo in subnode_stats.items():
        print(f"   - {sname:22s}: {sinfo['tris']:6,d} tris | pivot={sinfo['local_pivot_godot']} | min={sinfo['aabb_min_godot']} max={sinfo['aabb_max_godot']}")
    print("=" * 82)

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_extras=True,
    )
    print(f"[HAB-EVA-AIRLOCK-01 REV 2.0] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_hab_eva_airlock_01()
