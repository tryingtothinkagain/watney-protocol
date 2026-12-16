"""
HAB-EVA-AIRLOCK-01 — Museum-Grade Hero Habitat EVA Airlock Module (Watney Protocol)
Shared 1x via GlbAssetCache across all 6 Mars Habitats (H1..H6).

100% Pure Procedural Blender 5.3.1 bpy + NumPy + GDI+ Vector Typography 2K PBR Pipeline.
ZERO AI image generation.

EXACT Coordinate Alignment with game/scripts/site/site_builder.gd (_build_airlock_interior)
and game/tests/test_player_movement.gd (handrail & roof-jump colliders):
  - Local Origin (0, 0, 0) == H2_Living / AirlockStatic origin (Godot Y-up, +Z North toward Mars):
      * Mars exterior grade:          y = -0.020 m
      * Interior / porch floor top:   y = +0.190 m (ftop = LIVING_Y + FLOOR_T*0.5 = 0.12 + 0.07)
      * Hab North lavacrete wall:     z in [5.500, 5.800] (SHELL_N, thickness 0.30 m)
      * Inner rough wall opening:     x in [-0.820, +0.820], y in [0.190, 2.450]
      * Inner/Outer clear doorway:    x in [-0.700, +0.700], y in [0.190, 2.330] (1.40 x 2.14 m)
      * Chamber interior:             x in [-1.650, +1.650], y in [0.190, 2.540], z in [5.800, 8.400]
      * Chamber exterior shell:       x in [-1.790, +1.790], z in [5.800, 8.660]
      * Vaulted roof flat crown top:  y = +2.680 m (walkable roof jump corridor x in [-0.85, +0.85])
      * West hollow door pockets:     x in [-2.280, -1.650], z in [5.78..6.04] & [8.16..8.42]
      * East N2/O2 COPV rack:         x in [+1.790, +2.320], y in [0.220, 2.220], z in [6.050, 8.320]
      * Exterior porch deck:          x in [-1.450, +1.450], y = +0.190 m, z in [8.660, 9.720]
      * Sloped EVA access ramp:       x in [-1.280, +1.280], z in [9.720, 11.160], y_top 0.190 -> -0.020 m (8.297 deg)
      * Tubular safety handrails:     x = -1.240 & +1.240 EXACT, porch rail top y = 1.310 m EXACT
      * InnerDoorLeaf closed pivot:   (0.000, 1.260, 5.880), slide travel (-1.420, 0.0, 0.0)
      * OuterDoorLeaf closed pivot:   (0.000, 1.260, 8.320), slide travel (-1.420, 0.0, 0.0)
      * OuterStatusBeacon pivot:      (0.000, 2.510, 8.716)
      * InnerStatusBeacon pivot:      (0.000, 2.510, 5.440)

Budgets strictly enforced:
  - Geometry:  14,000 - 22,000 triangles (strictly triangulated, clean MikkTSpace tangents, 0 warnings)
  - Materials: 6 packed PBR materials (<= 6 budget, 5x 2K PBR + 1x Borosilicate Glass)
"""

import json
import math
import os
import subprocess
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# OUTPUT PATHS (Strictly inside scratch\airlock_hero_stage3\)
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\airlock_hero_stage3"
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
ROOF_CROWN_TOP_Y = FTOP + 2.490  # 2.680 m (matches site_builder crown top 2.68 m)
ROOF_CROWN_BOT_Y = FTOP + 2.350  # 2.540 m
ROOF_EAVE_X = 1.840
ROOF_EAVE_TOP_Y = FTOP + 2.250  # 2.440 m (slope ~15.1 deg matching site_builder 14.9 deg)
ROOF_EAVE_BOT_Y = FTOP + 2.140  # 2.330 m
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
RAMP_INNER_HW = 1.150  # 2.30 m deck width
RAMP_OUTER_HW = 1.275

RAIL_X = 1.240  # EXACT match to site_builder & test_player_movement.gd!
RAIL_H = 1.120  # Porch rail top = FTOP + 1.120 = 1.310 m EXACT!
RAIL_TOP_R = 0.020
RAIL_MID_R = 0.017
RAIL_TOP_CY = FTOP + RAIL_H - RAIL_TOP_R  # 1.290 m (top surface = 1.310 m!)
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
WIN_Y = 0.440  # local door y -> world y = 1.700 m (eye level!)

INNER_BEACON_POS = (0.0, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.020, WALL_IN_Z - FLANGE_D - 0.012)  # (0.0, 2.51, 5.440)
OUTER_BEACON_POS = (0.0, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.020, OUTER_Z1 + 0.056)  # (0.0, 2.51, 8.716)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X East, +Y Up, +Z North]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   glTF export_yup=True maps Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)!
#   Determinant of transform = +1 (preserves right-handedness & triangle winding!).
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
    """Convert top-down pixel rect (px0, py0, px1, py1) to bottom-up Blender/glTF UV rect (u0, v0, u1, v1)."""
    return (px0 / res, 1.0 - py1 / res, px1 / res, 1.0 - py0 / res)


# ---------------------------------------------------------------------------
# EMBEDDED WINDOWS GDI+ 2K VECTOR STENCIL / GAUGE / PLACARD RENDERER
#   100% Pure Procedural Vector Typography (System.Drawing) — ZERO AI!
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

function Draw-PressureGauge($g, $eg, $hg, [float]$cx, [float]$cy, [float]$rad, [string]$title, [string]$unit, [string]$subLabel, [float]$minVal, [float]$maxVal, [float]$needleVal, [string]$ticksCsv, [bool]$greenHigh) {
    # Outer dark gunmetal dial cup + rich matte-parchment instrument face (non-emissive so NEVER blown out in Mars sun!)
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

    # Height map: recessed glass face, raised bezel ring
    $brHBezel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 210, 210, 210))
    $brHFace  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 90, 90, 90))
    $hg.FillEllipse($brHBezel, [float]($cx - $rad), [float]($cy - $rad), [float]($rad * 2), [float]($rad * 2))
    $hg.FillEllipse($brHFace, [float]($cx - $rFace), [float]($cy - $rFace), [float]($rFace * 2), [float]($rFace * 2))

    # Colored operating arcs (sweep from 135 deg to 405 deg clockwise in GDI+ coordinates)
    $rArc = [float]($rFace * 0.78)
    $rectArc = New-Object System.Drawing.RectangleF ([float]($cx - $rArc)), ([float]($cy - $rArc)), ([float]($rArc * 2)), ([float]($rArc * 2))
    $penGreen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 26, 134, 62), 14.0)
    $penAmber = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 198, 128, 18), 14.0)
    $penRedA  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 192, 38, 28), 14.0)
    if ($greenHigh) {
        $g.DrawArc($penRedA,  $rectArc, 135, 45)
        $g.DrawArc($penAmber, $rectArc, 180, 70)
        $g.DrawArc($penGreen, $rectArc, 250, 130)
        $g.DrawArc($penRedA,  $rectArc, 380, 25)
    } else {
        $g.DrawArc($penGreen, $rectArc, 135, 55)
        $g.DrawArc($penAmber, $rectArc, 190, 120)
        $g.DrawArc($penRedA,  $rectArc, 310, 95)
    }

    # Minor & major radial tick marks
    for ($i = 0; $i -le 40; $i++) {
        $t = $i / 40.0
        $angDeg = 135.0 + $t * 270.0
        $angRad = $angDeg * [math]::PI / 180.0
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

    # Major numeric labels around dial (bold, high-contrast black!)
    $ticks = $ticksCsv.Split(",")
    for ($ti = 0; $ti -lt $ticks.Length; $ti++) {
        $t = $ti / [math]::Max(1.0, ($ticks.Length - 1.0))
        $angRad = (135.0 + $t * 270.0) * [math]::PI / 180.0
        $lx = $cx + [math]::Cos($angRad) * ($rFace * 0.50)
        $ly = $cy + [math]::Sin($angRad) * ($rFace * 0.50)
        Draw-Text $g $ticks[$ti] "Consolas" 28 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 14, 18, 22)) ([float]$lx) ([float]$ly)
    }

    # Title, unit & digital callout
    Draw-Text $g $title "Segoe UI" 28 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 16, 20, 26)) $cx ($cy - $rFace * 0.24)
    Draw-Text $g $unit "Consolas" 26 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 18, 76, 108)) $cx ($cy + $rFace * 0.34)
    Draw-Text $g $subLabel "Consolas" 26 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 168, 28, 20)) $cx ($cy + $rFace * 0.57)

    # Crisp crimson Bourdon pointer needle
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
# CREATE 2048x2048 PLACARD + GAUGE + KEYPAD + EMISSIVE ATLAS
# ===========================================================================
$alb = New-Canvas 2048 2048 255 44 48 54
$emi = New-Canvas 2048 2048 255 0 0 0
$hgt = New-Canvas 2048 2048 255 128 128 128
$g  = $alb.g
$eg = $emi.g
$hg = $hgt.g

$colYellow = [System.Drawing.Color]::FromArgb(255, 224, 168, 34)
$colBlack  = [System.Drawing.Color]::FromArgb(255, 24, 26, 30)
$colPlate  = [System.Drawing.Color]::FromArgb(255, 36, 40, 46)
$colPlateL = [System.Drawing.Color]::FromArgb(255, 228, 224, 214)
$colWhite  = [System.Drawing.Color]::FromArgb(255, 242, 240, 234)
$colCyan   = [System.Drawing.Color]::FromArgb(255, 92, 222, 246)
$colGreen  = [System.Drawing.Color]::FromArgb(255, 64, 228, 124)
$colAmber  = [System.Drawing.Color]::FromArgb(255, 248, 164, 42)
$colRed    = [System.Drawing.Color]::FromArgb(255, 226, 62, 48)

$brPlate  = New-Object System.Drawing.SolidBrush($colPlate)
$brPlateL = New-Object System.Drawing.SolidBrush($colPlateL)
$brDark   = New-Object System.Drawing.SolidBrush($colBlack)
$brYellow = New-Object System.Drawing.SolidBrush($colYellow)
$brRed    = New-Object System.Drawing.SolidBrush($colRed)
$penSteel = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 134, 142, 152), 6.0)
$penThin  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 110, 118, 128), 3.0)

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
Draw-Text $g "HAB PRESSURE: 101.3 kPa  |  MARS AMBIENT: 0.6 kPa" "Consolas" 30 ([System.Drawing.FontStyle]::Bold) $colPlateL 510 398
$g.DrawLine($penThin, 72, 434, 948, 434)
Draw-Text $g "1. VERIFY SUIT HELMET LOCK & PLSS TELEMETRY" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 86 476 "Left"
Draw-Text $g "2. SEAL INNER HATCH - ACTIVATE VENT INTERLOCK" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 86 522 "Left"
Draw-Text $g "3. OPEN OUTER HATCH ONLY AT GREEN BEACON (0.6 kPa)" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colPlateL 86 568 "Left"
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
# Color coded gas pills
$brBlueP  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 48, 128, 186))
$brGreenP = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 58, 138, 86))
$g.FillRectangle($brBlueP,  1064, 198, 430, 76)
$g.FillRectangle($brGreenP, 1554, 198, 430, 76)
Draw-Text $g "UPPER COPV: O2 RESERVE" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colWhite 1279 236
Draw-Text $g "LOWER COPV: N2 RECLAIM" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colWhite 1769 236
Draw-Text $g "MAX WORKING PRESS: 20.0 MPa  //  RELIEF: 22.5 MPa" "Consolas" 29 ([System.Drawing.FontStyle]::Bold) $colYellow 1524 322
Draw-Text $g "EQUALIZE RATE: 54.4 kPa/s  |  SCRUBBER PUMP: 28 VDC" "Consolas" 27 ([System.Drawing.FontStyle]::Bold) $colPlateL 1524 374
Draw-Text $g "CLOSE RED/BRASS ISOLATION VALVES BEFORE SERVICE" "Consolas" 27 ([System.Drawing.FontStyle]::Bold) $colPlateL 1524 422
Draw-Text $g "MERIDIAN BASE STANDARDS // MIL-STD-1472 EVA-01" "Consolas" 24 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 168, 174, 182)) 1524 484
Draw-CornerRivets $g $hg 1024 24 1000 516 32 10
$brBlueP.Dispose(); $brGreenP.Dispose()

# ---------------------------------------------------------------------------
# REGION 4 [1024..2024, 564..760]: DOOR LEAF STENCILS (OUTER + INNER)
# ---------------------------------------------------------------------------
$g.FillRectangle($brPlate, 1024, 564, 488, 196)
$g.DrawRectangle($penSteel, 1030, 570, 476, 184)
Draw-HazardBand $g 1036 576 464 34 $colYellow $colBlack 22
Draw-Text $g "EVA HATCH" "Segoe UI" 54 ([System.Drawing.FontStyle]::Bold) $colWhite 1268 652
Draw-Text $g "VERIFY 0.6 kPa // SLIDE WEST" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colYellow 1268 716

$g.FillRectangle($brPlate, 1536, 564, 488, 196)
$g.DrawRectangle($penSteel, 1542, 570, 476, 184)
Draw-HazardBand $g 1548 576 464 34 $colYellow $colBlack 22
Draw-Text $g "PRESSURE HATCH" "Segoe UI" 48 ([System.Drawing.FontStyle]::Bold) $colWhite 1780 652
Draw-Text $g "HAB 101.3 kPa // KEEP CLEAR" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colGreen 1780 716

# ---------------------------------------------------------------------------
# REGION 5 [1024..2024, 780..960]: INTERIOR SUIT CLEAT & MANUAL EQUALIZE LABELS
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
# Manual equalize placard [1752..2024, 780..960]
$g.FillRectangle($brRed, 1752, 780, 272, 180)
$g.DrawRectangle($penSteel, 1758, 786, 260, 168)
Draw-Text $g "MANUAL" "Segoe UI" 40 ([System.Drawing.FontStyle]::Bold) $colWhite 1888 836
Draw-Text $g "EQUALIZE" "Segoe UI" 40 ([System.Drawing.FontStyle]::Bold) $colYellow 1888 886
Draw-Text $g "PULL TO VENT" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colWhite 1888 930

# ---------------------------------------------------------------------------
# REGION 6 [24..1000, 992..2024]: 4x ULTRA-CRISP ANALOG BOURDON PRESSURE GAUGES
#   G1 (HAB 101 kPa):  center (268, 1244), r=228
#   G2 (EVA 0.7 kPa):  center (756, 1244), r=228
#   G3 (N2 20 MPa):    center (268, 1764), r=228
#   G4 (O2 20 MPa):    center (756, 1764), r=228
# ---------------------------------------------------------------------------
Draw-PressureGauge $g $eg $hg 268 1244 228 "HAB CHAMBER" "kPa" "101.3 kPa" 0 120 101.3 "0,20,40,60,80,100,120" $true
Draw-PressureGauge $g $eg $hg 756 1244 228 "MARS EVA"    "kPa" "0.7 kPa"   0 120 0.7   "0,20,40,60,80,100,120" $false
Draw-PressureGauge $g $eg $hg 268 1764 228 "N2 RECLAIM"  "MPa" "18.4 MPa"  0 25  18.4  "0,5,10,15,20,25"       $true
Draw-PressureGauge $g $eg $hg 756 1764 228 "O2 RESERVE"  "MPa" "19.8 MPa"  0 25  19.8  "0,5,10,15,20,25"       $true

# ---------------------------------------------------------------------------
# REGION 7 [1024..1512, 992..1660]: BACKLIT EXTERIOR CONTROL KEYPAD & BADGE PLATE
# ---------------------------------------------------------------------------
$g.FillRectangle($brDark, 1024, 992, 488, 668)
$g.DrawRectangle($penSteel, 1030, 998, 476, 656)
$g.FillRectangle($brYellow, 1044, 1012, 448, 52)
Draw-Text $g "EVA AIRLOCK // ACCESS" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colBlack 1268 1038
# Backlit OLED status display
$brScr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 16, 36, 44))
$g.FillRectangle($brScr, 1052, 1082, 432, 152)
$eg.FillRectangle($brScr, 1052, 1082, 432, 152)
Draw-Text $g  "PRESS: 101.3 kPa" "Consolas" 34 ([System.Drawing.FontStyle]::Bold) $colCyan 1268 1122
Draw-Text $eg "PRESS: 101.3 kPa" "Consolas" 34 ([System.Drawing.FontStyle]::Bold) $colCyan 1268 1122
Draw-Text $g  "EQUALIZE BEFORE OPEN" "Consolas" 26 ([System.Drawing.FontStyle]::Bold) $colAmber 1268 1166
Draw-Text $eg "EQUALIZE BEFORE OPEN" "Consolas" 26 ([System.Drawing.FontStyle]::Bold) $colAmber 1268 1166
Draw-Text $g  "INTERLOCK: SEALED" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colGreen 1268 1206
Draw-Text $eg "INTERLOCK: SEALED" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colGreen 1268 1206
# Illuminated keypad matrix (3x4)
$brKey = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 58, 66, 76))
$brKeyE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 36, 86, 104))
$keys = @("1","2","3","4","5","6","7","8","9","CLR","0","ENT")
for ($kr = 0; $kr -lt 4; $kr++) {
    for ($kc = 0; $kc -lt 3; $kc++) {
        $kx = 1074 + $kc * 134
        $ky = 1262 + $kr * 68
        $g.FillRectangle($brKey, $kx, $ky, 112, 52)
        $eg.FillRectangle($brKeyE, $kx + 6, $ky + 6, 100, 40)
        $lbl = $keys[$kr * 3 + $kc]
        Draw-Text $g  $lbl "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colCyan ($kx + 56) ($ky + 26)
        Draw-Text $eg $lbl "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colCyan ($kx + 56) ($ky + 26)
    }
}
# RFID crew badge tap zone at bottom
$g.DrawRectangle($penThin, 1074, 1546, 386, 86)
Draw-Text $g "TAP EVA SUIT RFID BADGE" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colPlateL 1268 1589
$brKey.Dispose(); $brKeyE.Dispose()

# ---------------------------------------------------------------------------
# REGION 8 [1536..2024, 992..1660]: INTERIOR DECOMPRESSION CONTROL PANEL SCREEN
# ---------------------------------------------------------------------------
$g.FillRectangle($brDark, 1536, 992, 488, 668)
$g.DrawRectangle($penSteel, 1542, 998, 476, 656)
$g.FillRectangle($brScr, 1556, 1018, 448, 376)
$eg.FillRectangle($brScr, 1556, 1018, 448, 376)
Draw-Text $g  "CHAMBER EQUALIZER" "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) $colWhite 1780 1054
Draw-Text $eg "CHAMBER EQUALIZER" "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) $colCyan  1780 1054
Draw-Text $g  "101.3 kPa" "Consolas" 62 ([System.Drawing.FontStyle]::Bold) $colGreen 1780 1124
Draw-Text $eg "101.3 kPa" "Consolas" 62 ([System.Drawing.FontStyle]::Bold) $colGreen 1780 1124
# Segmented illuminated pressure indicator bar
$brBarG = New-Object System.Drawing.SolidBrush($colGreen)
$brBarA = New-Object System.Drawing.SolidBrush($colAmber)
$brBarOff = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 34, 48, 54))
for ($bi = 0; $bi -lt 12; $bi++) {
    $bx = 1578 + $bi * 34
    $brUse = if ($bi -lt 9) { $brBarG } elseif ($bi -lt 11) { $brBarA } else { $brBarOff }
    $g.FillRectangle($brUse, $bx, 1188, 26, 48)
    if ($bi -lt 11) { $eg.FillRectangle($brUse, $bx, 1188, 26, 48) }
}
Draw-Text $g  "0.6 kPa              101.3 kPa" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $colPlateL 1780 1258
Draw-Text $eg "0.6 kPa              101.3 kPa" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $colCyan   1780 1258
Draw-Text $g  "INNER: READY   OUTER: LOCKED" "Consolas" 23 ([System.Drawing.FontStyle]::Bold) $colGreen 1780 1308
Draw-Text $eg "INNER: READY   OUTER: LOCKED" "Consolas" 23 ([System.Drawing.FontStyle]::Bold) $colGreen 1780 1308
Draw-Text $g  "N2/O2 RECLAIM: 98.4% NOMINAL" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $colCyan 1780 1354
Draw-Text $eg "N2/O2 RECLAIM: 98.4% NOMINAL" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $colCyan 1780 1354
# Illuminated lower tactile switches (TO HAB green / TO MARS EVA amber — soft backlight so black text stays razor-sharp!)
$brBarGE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 108, 54))
$brBarAE = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 118, 76, 16))
$g.FillRectangle($brBarG, 1564, 1424, 204, 198)
$eg.FillRectangle($brBarGE, 1572, 1432, 188, 182)
Draw-Text $g "PRESSURIZE" "Segoe UI" 28 ([System.Drawing.FontStyle]::Bold) $colBlack 1666 1486
Draw-Text $g "TO HAB" "Segoe UI" 40 ([System.Drawing.FontStyle]::Bold) $colBlack 1666 1546
$g.FillRectangle($brBarA, 1792, 1424, 204, 198)
$eg.FillRectangle($brBarAE, 1800, 1432, 188, 182)
Draw-Text $g "DEPRESS" "Segoe UI" 28 ([System.Drawing.FontStyle]::Bold) $colBlack 1894 1486
Draw-Text $g "MARS EVA" "Segoe UI" 36 ([System.Drawing.FontStyle]::Bold) $colBlack 1894 1546
$brBarGE.Dispose(); $brBarAE.Dispose()
$brBarG.Dispose(); $brBarA.Dispose(); $brBarOff.Dispose(); $brScr.Dispose()

# ---------------------------------------------------------------------------
# REGION 9 [1024..2024, 1684..2024]: EMISSIVE BEACON / FLOOD SCONCE / INDICATOR SWATCHES
#   [1024..1344, 1684..2024]: Amber Cycle Status Beacon Lens (ribbed Fresnel pattern!)
#   [1364..1684, 1684..2024]: Green Ready Status Beacon Lens
#   [1704..2024, 1684..2024]: Warm-White Armored Flood Sconce / Ceiling Strip LED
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

$brPlate.Dispose(); $brPlateL.Dispose(); $brDark.Dispose(); $brYellow.Dispose(); $brRed.Dispose()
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
# NUMPY 2K PROCEDURAL PBR TEXTURE SYNTHESIZER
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
    ny = dy  # OpenGL +Y up (matches Blender image bottom-up row storage)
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
    """Generates all 5 procedural 2K (2048x2048) PBR texture sets + vector placards/gauges."""
    sz = 2048
    mats = {}

    # Run embedded PowerShell GDI+ vector stencil/gauge generator first
    print("[PBR] Generating 2K vector stencils, analog gauges & backlit consoles via GDI+...")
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
    # 1. Mat_Airlock_TitaniumHull_2K (2048x2048 Multi-Region Aerospace Metal Atlas)
    #    Bottom-up UV layout (v=0 bottom .. v=1 top):
    #      * [u:0.00..0.75, v:0.50..1.00]: Brushed aerospace titanium hull panels w/ panel seams & countersunk rivets
    #      * [u:0.00..0.75, v:0.25..0.50]: Dark anodized gunmetal structural ribs, jambs, manifold blocks
    #      * [u:0.00..0.75, v:0.00..0.25]: Martian ochre lower-skirt dust weathering gradient over titanium
    #      * [u:0.75..1.00, v:0.65..1.00]: Brushed bright stainless steel (grab bars, flex hoses, bolt heads)
    #      * [u:0.75..1.00, v:0.32..0.65]: Brushed machined brass (valve bodies, AN fittings, gauge cups)
    #      * [u:0.75..1.00, v:0.00..0.32]: Dark EPDM pressure seal rubber & matte anodized hardware
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_TitaniumHull_2K (2048x2048)...")
    fbm_lo = _fbm_2d(512, 512, 8, 4, seed=101)
    fbm_lo = np.repeat(np.repeat(fbm_lo, 4, axis=0), 4, axis=1)
    grain_x = _tile_noise_2d(512, 2048, 256, 32, seed=202)
    grain_x = np.repeat(grain_x, 4, axis=0)
    fine = _tile_noise_2d(1024, 1024, 256, 256, seed=303)
    fine = np.repeat(np.repeat(fine, 2, axis=0), 2, axis=1)

    alb = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh = np.full((sz, sz), 0.36, dtype=np.float32)
    met = np.full((sz, sz), 0.82, dtype=np.float32)
    hgt = np.full((sz, sz), 0.50, dtype=np.float32) + (grain_x - 0.5) * 0.05 + (fine - 0.5) * 0.03

    # Base titanium [u<0.75, v>=0.50 -> rows 1024..2048, cols 0..1536]
    u_split = 1536
    alb[1024:, :u_split] = np.array([0.52, 0.545, 0.58], dtype=np.float32) + (fbm_lo[1024:, :u_split, None] - 0.5) * 0.07 + (grain_x[1024:, :u_split, None] - 0.5) * 0.05
    rgh[1024:, :u_split] = 0.34 + (fbm_lo[1024:, :u_split] - 0.5) * 0.14 + (grain_x[1024:, :u_split] - 0.5) * 0.06
    met[1024:, :u_split] = 0.80

    # Panel seams & recessed rivets across titanium hull region
    panel_xs = [0, 384, 768, 1152, 1532]
    panel_ys = [1024, 1280, 1536, 1792, 2044]
    # Subtle per-panel tonal variation (authentic machined aerospace sheets)
    rng_p = np.random.default_rng(77)
    for yi in range(len(panel_ys) - 1):
        for xi in range(len(panel_xs) - 1):
            y0, y1 = panel_ys[yi], panel_ys[yi + 1]
            x0, x1 = panel_xs[xi], panel_xs[xi + 1]
            tint = float(rng_p.uniform(-0.035, 0.035))
            alb[y0:y1, x0:x1] += tint
            rgh[y0:y1, x0:x1] += float(rng_p.uniform(-0.04, 0.04))
            # Rivet rows inset 22 px from panel edges
            for rx in range(x0 + 24, x1 - 18, 48):
                for ry in (y0 + 18, y1 - 18):
                    yy, xx = np.ogrid[max(0, ry - 5):min(sz, ry + 6), max(0, rx - 5):min(sz, rx + 6)]
                    d2 = (yy - ry) ** 2 + (xx - rx) ** 2
                    m_in = d2 <= 12
                    m_rim = (d2 > 12) & (d2 <= 22)
                    sl_y = slice(max(0, ry - 5), min(sz, ry + 6))
                    sl_x = slice(max(0, rx - 5), min(sz, rx + 6))
                    hgt[sl_y, sl_x][m_in] = 0.72
                    hgt[sl_y, sl_x][m_rim] = 0.28
                    alb[sl_y, sl_x][m_rim] *= 0.62
            for ry in range(y0 + 54, y1 - 36, 48):
                for rx in (x0 + 18, x1 - 18):
                    yy, xx = np.ogrid[max(0, ry - 5):min(sz, ry + 6), max(0, rx - 5):min(sz, rx + 6)]
                    d2 = (yy - ry) ** 2 + (xx - rx) ** 2
                    m_in = d2 <= 12
                    m_rim = (d2 > 12) & (d2 <= 22)
                    sl_y = slice(max(0, ry - 5), min(sz, ry + 6))
                    sl_x = slice(max(0, rx - 5), min(sz, rx + 6))
                    hgt[sl_y, sl_x][m_in] = 0.72
                    hgt[sl_y, sl_x][m_rim] = 0.28
                    alb[sl_y, sl_x][m_rim] *= 0.62

    for px in panel_xs:
        x0, x1 = max(0, px - 3), min(u_split, px + 4)
        hgt[1024:, x0:x1] = 0.14
        alb[1024:, x0:x1] *= 0.45
        rgh[1024:, x0:x1] = 0.72
    for py in panel_ys:
        y0, y1 = max(1024, py - 3), min(sz, py + 4)
        hgt[y0:y1, :u_split] = 0.14
        alb[y0:y1, :u_split] *= 0.45
        rgh[y0:y1, :u_split] = 0.72

    # Dark anodized gunmetal [u<0.75, v in 0.25..0.50 -> rows 512..1024]
    alb[512:1024, :u_split] = np.array([0.21, 0.23, 0.26], dtype=np.float32) + (fbm_lo[512:1024, :u_split, None] - 0.5) * 0.05 + (grain_x[512:1024, :u_split, None] - 0.5) * 0.03
    rgh[512:1024, :u_split] = 0.42 + (fbm_lo[512:1024, :u_split] - 0.5) * 0.12
    met[512:1024, :u_split] = 0.74
    for py in (512, 682, 852, 1020):
        hgt[max(512, py - 2):min(1024, py + 3), :u_split] = 0.18
        alb[max(512, py - 2):min(1024, py + 3), :u_split] *= 0.58

    # Lower-skirt Martian ochre dust weathering [u<0.75, v in 0.00..0.25 -> rows 0..512]
    # Natural windblown dust patina: soft mineral ochre near ground fading seamlessly into matching brushed titanium!
    v_grad = np.linspace(1.0, 0.0, 512, dtype=np.float32)[:, None] ** 2.1
    dust_mask = np.clip(v_grad * 0.56 + (fbm_lo[:512, :u_split] - 0.48) * 0.28 * np.sqrt(v_grad + 1e-4), 0.0, 0.62)
    base_skirt = np.array([0.52, 0.545, 0.58], dtype=np.float32) + (fbm_lo[:512, :u_split, None] - 0.5) * 0.07 + (grain_x[:512, :u_split, None] - 0.5) * 0.05
    ochre_col = np.array([0.52, 0.34, 0.23], dtype=np.float32) + (fbm_lo[:512, :u_split, None] - 0.5) * 0.07
    alb[:512, :u_split] = base_skirt * (1.0 - dust_mask[:, :, None]) + ochre_col * dust_mask[:, :, None]
    rgh[:512, :u_split] = 0.36 * (1.0 - dust_mask) + 0.92 * dust_mask
    met[:512, :u_split] = 0.80 * (1.0 - dust_mask) + 0.06 * dust_mask
    hgt[:512, :u_split] += dust_mask * (fine[:512, :u_split] - 0.5) * 0.14
    # Match vertical panel seams into lower skirt so panels look continuous!
    for px in panel_xs:
        x0, x1 = max(0, px - 3), min(u_split, px + 4)
        hgt[:512, x0:x1] = 0.16
        alb[:512, x0:x1] *= 0.52

    # Right strip [u>=0.75 -> cols 1536..2048]:
    #   Top [rows 1332..2048]: Brushed stainless steel + subtle diagonal braid ripple for flex hoses!
    yy_s, xx_s = np.mgrid[1332:2048, u_split:sz]
    braid = 0.5 * (np.sin((xx_s + yy_s) * 0.42) * np.sin((xx_s - yy_s) * 0.42))
    alb[1332:, u_split:] = np.array([0.74, 0.76, 0.79], dtype=np.float32) + (grain_x[1332:, u_split:, None] - 0.5) * 0.06 + braid[:, :, None] * 0.035
    rgh[1332:, u_split:] = 0.24 + (fbm_lo[1332:, u_split:] - 0.5) * 0.08
    met[1332:, u_split:] = 0.94
    hgt[1332:, u_split:] = 0.50 + braid * 0.14
    #   Mid [rows 660..1332]: Brushed aerospace brass (valves, AN fittings)
    alb[660:1332, u_split:] = np.array([0.76, 0.58, 0.26], dtype=np.float32) + (grain_x[660:1332, u_split:, None] - 0.5) * 0.07
    rgh[660:1332, u_split:] = 0.28 + (fbm_lo[660:1332, u_split:] - 0.5) * 0.10
    met[660:1332, u_split:] = 0.90
    #   Bottom [rows 0..660]: Dark EPDM pressure seal rubber & matte dark hardware
    alb[:660, u_split:] = np.array([0.09, 0.095, 0.105], dtype=np.float32) + (fbm_lo[:660, u_split:, None] - 0.5) * 0.03
    rgh[:660, u_split:] = 0.82 + (fine[:660, u_split:] - 0.5) * 0.08
    met[:660, u_split:] = 0.06

    nrm = _height_to_normal_gl(hgt, strength=3.4)
    ao = np.clip(0.72 + hgt * 0.36, 0.38, 1.0)
    orm = np.stack((ao, np.clip(rgh, 0.14, 0.96), np.clip(met, 0.02, 0.98)), axis=-1)
    mats["titanium"] = (
        _save_rgba_png(alb, os.path.join(TEX_DIR, "pbr_titanium_alb.png"), "sRGB"),
        _save_rgba_png(orm, os.path.join(TEX_DIR, "pbr_titanium_orm.png"), "Non-Color"),
        _save_rgba_png(nrm, os.path.join(TEX_DIR, "pbr_titanium_nrm.png"), "Non-Color"),
    )
    del alb, orm, nrm, hgt, rgh, met

    # -----------------------------------------------------------------------
    # 2. Mat_Airlock_SafetyYellow_2K (2048x2048 Powder-Coated Safety Yellow, Hazard Stripes & Red Valve Anodize)
    #      * [v:0.50..1.00]: Industrial powder-coated safety yellow (handrails, boot-scraper trim)
    #      * [v:0.25..0.50]: Crisp diagonal yellow/charcoal aerospace hazard chevron stripe band
    #      * [v:0.00..0.25]: Anodized crimson-red emergency isolation valve / manual dump handle
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_SafetyYellow_2K (2048x2048)...")
    n_y = _fbm_2d(512, 512, 12, 4, seed=404)
    n_y = np.repeat(np.repeat(n_y, 4, axis=0), 4, axis=1)
    alb_y = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_y = np.full((sz, sz), 0.38, dtype=np.float32) + (n_y - 0.5) * 0.12
    met_y = np.full((sz, sz), 0.16, dtype=np.float32)
    hgt_y = 0.50 + (fine - 0.5) * 0.08 + (n_y - 0.5) * 0.06

    # Top half: Powder-coated safety yellow (#DF9F1F) with subtle realistic micro-scuffing
    alb_y[1024:, :] = np.array([0.86, 0.62, 0.13], dtype=np.float32) + (n_y[1024:, :, None] - 0.5) * 0.08
    # Mid band [512..1024]: Crisp 45-deg diagonal black/yellow hazard stripes
    yy_h, xx_h = np.mgrid[512:1024, 0:sz]
    stripe_phase = ((xx_h + yy_h) // 96) % 2
    y_col = np.array([0.86, 0.63, 0.14], dtype=np.float32)
    k_col = np.array([0.11, 0.12, 0.14], dtype=np.float32)
    alb_y[512:1024, :] = np.where(stripe_phase[:, :, None] == 0, y_col, k_col) + (n_y[512:1024, :, None] - 0.5) * 0.05
    rgh_y[512:1024, :] = np.where(stripe_phase == 0, 0.40, 0.56) + (n_y[512:1024, :] - 0.5) * 0.08
    # Bottom band [0..512]: Anodized crimson-red valve handwheels & manual emergency handle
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
    # 3. Mat_Airlock_CeramicCOPV_2K (2048x2048 Filament-Wound Matte Ceramic-White COPV + Interior Liners)
    #      * [v:0.50..1.00]: Filament-wound ceramic-white composite COPV with subtle helical overwrap + color ID bands
    #          - [u:0.00..0.50, v:0.50..1.00]: O2 Reserve COPV (ceramic white + aerospace sky-blue center band)
    #          - [u:0.50..1.00, v:0.50..1.00]: N2 Reclaim COPV (ceramic white + sage-green center band)
    #      * [v:0.00..0.50]: Warm matte ceramic-titanium interior vestibule acoustic liner panels & anodized aluminum
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_CeramicCOPV_2K (2048x2048)...")
    n_c = _fbm_2d(512, 512, 10, 4, seed=505)
    n_c = np.repeat(np.repeat(n_c, 4, axis=0), 4, axis=1)
    alb_c = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_c = np.full((sz, sz), 0.54, dtype=np.float32) + (n_c - 0.5) * 0.10
    met_c = np.full((sz, sz), 0.06, dtype=np.float32)
    hgt_c = np.full((sz, sz), 0.50, dtype=np.float32) + (n_c - 0.5) * 0.06

    # Top half: helical filament-wound COPV shell
    yy_c, xx_c = np.mgrid[1024:2048, 0:sz]
    helical = 0.5 * (np.sin(xx_c * 0.16 + yy_c * 0.24) + np.sin(xx_c * 0.16 - yy_c * 0.24))
    alb_c[1024:, :] = np.array([0.85, 0.84, 0.81], dtype=np.float32) + (n_c[1024:, :, None] - 0.5) * 0.05 + helical[:, :, None] * 0.018
    hgt_c[1024:, :] = 0.50 + helical * 0.09
    rgh_c[1024:, :] = 0.46 + (n_c[1024:, :] - 0.5) * 0.10
    # O2 Aerospace Blue ID stripe band (left half, mid-length band rows 1460..1620)
    alb_c[1470:1600, :1024] = np.array([0.20, 0.50, 0.72], dtype=np.float32) + (n_c[1470:1600, :1024, None] - 0.5) * 0.04
    alb_c[1454:1470, :1024] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
    alb_c[1600:1616, :1024] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
    # N2 Reclaim Sage-Green ID stripe band (right half, mid-length band rows 1460..1620)
    alb_c[1470:1600, 1024:] = np.array([0.24, 0.54, 0.36], dtype=np.float32) + (n_c[1470:1600, 1024:, None] - 0.5) * 0.04
    alb_c[1454:1470, 1024:] = np.array([0.16, 0.18, 0.21], dtype=np.float32)
    alb_c[1600:1616, 1024:] = np.array([0.16, 0.18, 0.21], dtype=np.float32)

    # Bottom half: Interior acoustic ceramic-composite wall liner panels (warm off-white/stone #C8C4BC)
    alb_c[:1024, :] = np.array([0.75, 0.74, 0.71], dtype=np.float32) + (n_c[:1024, :, None] - 0.5) * 0.05
    rgh_c[:1024, :] = 0.66 + (n_c[:1024, :] - 0.5) * 0.08
    # Quilted/ribbed acoustic seams every 256 px
    for py in range(0, 1024, 256):
        hgt_c[max(0, py - 3):min(1024, py + 4), :] = 0.22
        alb_c[max(0, py - 3):min(1024, py + 4), :] *= 0.76
    for px in range(0, sz, 512):
        hgt_c[:1024, max(0, px - 3):min(sz, px + 4)] = 0.22
        alb_c[:1024, max(0, px - 3):min(sz, px + 4)] *= 0.76

    nrm_c = _height_to_normal_gl(hgt_c, strength=2.6)
    ao_c = np.clip(0.76 + hgt_c * 0.30, 0.48, 1.0)
    orm_c = np.stack((ao_c, np.clip(rgh_c, 0.25, 0.94), met_c), axis=-1)
    mats["ceramic_copv"] = (
        _save_rgba_png(alb_c, os.path.join(TEX_DIR, "pbr_ceramic_copv_alb.png"), "sRGB"),
        _save_rgba_png(orm_c, os.path.join(TEX_DIR, "pbr_ceramic_copv_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_c, os.path.join(TEX_DIR, "pbr_ceramic_copv_nrm.png"), "Non-Color"),
    )
    del alb_c, orm_c, nrm_c, hgt_c, rgh_c, met_c, n_c

    # -----------------------------------------------------------------------
    # 4. Mat_Airlock_GratingSteel_2K (2048x2048 Perforated Diamond/Slotted Anti-Slip Steel Grating + Mars Dust)
    #      * [v:0.00..0.60]: Exterior perforated anti-slip ramp & porch deck grating w/ subtle ochre regolith dust
    #      * [v:0.60..1.00]: Cleaner interior vestibule dust-capture bar grating
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Airlock_GratingSteel_2K (2048x2048)...")
    n_g = _fbm_2d(512, 512, 10, 4, seed=606)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    yy_g, xx_g = np.mgrid[0:sz, 0:sz]

    # Perforated diamond/slotted pattern (crisp 64x64 cell grid = 32 cells across 2K!)
    cell = 64
    lx = (xx_g % cell).astype(np.float32) / cell - 0.5
    ly = (yy_g % cell).astype(np.float32) / cell - 0.5
    # Offset alternate rows for authentic aerospace diamond anti-slip punched grate
    row_idx = (yy_g // cell) % 2
    lx_off = (((xx_g + row_idx * (cell // 2)) % cell).astype(np.float32) / cell) - 0.5

    # Punched circular/diamond perforation holes + raised anti-slip gripper lugs
    r_hole = np.sqrt((lx_off * 1.15) ** 2 + (ly * 1.45) ** 2)
    is_hole = r_hole < 0.28
    is_collar = (r_hole >= 0.28) & (r_hole < 0.37)
    # Raised diamond traction bars between holes
    diam = (np.abs(lx) + np.abs(ly))
    is_rib = (diam > 0.42) & (diam < 0.56)

    hgt_g = np.full((sz, sz), 0.52, dtype=np.float32) + (fine - 0.5) * 0.04
    hgt_g[is_hole] = 0.04
    hgt_g[is_collar] = 0.86
    hgt_g[is_rib] = 0.74

    # Interior upper strip [rows 1228..2048]: linear slotted bar grating for dust-capture floor
    bar_x = (xx_g[1228:, :] % 32)
    bar_y = (yy_g[1228:, :] % 96)
    is_slot = (bar_x >= 11) & (bar_x < 25) & (bar_y >= 10) & (bar_y < 86)
    hgt_g[1228:, :] = np.where(is_slot, 0.05, 0.72) + (fine[1228:, :] - 0.5) * 0.03

    alb_g = np.zeros((sz, sz, 3), dtype=np.float32)
    steel_base = np.array([0.23, 0.25, 0.28], dtype=np.float32) + (n_g[:, :, None] - 0.5) * 0.06
    steel_hi = np.array([0.44, 0.47, 0.50], dtype=np.float32)
    hole_dark = np.array([0.045, 0.042, 0.045], dtype=np.float32)
    ochre_dust = np.array([0.58, 0.34, 0.21], dtype=np.float32)

    alb_g[:] = steel_base
    alb_g[:1228][is_collar[:1228]] = steel_hi
    alb_g[:1228][is_rib[:1228]] = steel_base[:1228][is_rib[:1228]] * 1.28
    alb_g[:1228][is_hole[:1228]] = hole_dark
    alb_g[1228:][is_slot] = hole_dark * 0.85

    # Subtle ochre Martian regolith settled into exterior grating crevices & ramp edges
    dust_g = np.clip((n_g[:1228, :] - 0.36) * 0.85, 0.0, 0.52)
    dust_g = np.where(is_hole[:1228], dust_g * 0.60, dust_g * 0.45)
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
    # 5. Mat_Airlock_PlacardsEmissive_2K (2048x2048 Albedo + ORM + Normal + Emissive)
    # -----------------------------------------------------------------------
    print("[PBR] Packing Mat_Airlock_PlacardsEmissive_2K (2048x2048 w/ emissive map)...")
    p_alb = _load_png_rgba(os.path.join(TEX_DIR, "pbr_placards_alb.png"))[:, :, :3]
    p_emi = _load_png_rgba(os.path.join(TEX_DIR, "pbr_placards_emi.png"))[:, :, :3]
    p_hgt = _load_png_rgba(os.path.join(TEX_DIR, "pbr_placards_hgt.png"))[:, :, 0]
    p_nrm = _height_to_normal_gl(p_hgt, strength=2.4)
    # Subtle metallic matte anodized plate finish; glossy glass on gauges & OLED displays!
    p_rgh = np.full((sz, sz), 0.44, dtype=np.float32) + (fine - 0.5) * 0.05
    p_met = np.full((sz, sz), 0.22, dtype=np.float32)
    # Bottom half (rows 0..1056 in bottom-up coords -> gauges, keypad, consoles, beacons): glossier glass/lens
    p_rgh[:1056, :] = 0.16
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

    # 6. Tinted thick borosilicate porthole & gauge cover glass (cast_shadow = OFF in Godot)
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
        "titanium": make_pbr("Mat_Airlock_TitaniumHull_2K", "titanium", normal_str=1.05),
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
UV_TI_HULL = (0.02, 0.52, 0.73, 0.98)
UV_TI_GUN = (0.02, 0.27, 0.73, 0.48)
UV_TI_DUST = (0.02, 0.01, 0.73, 0.24)
UV_TI_STEEL = (0.77, 0.67, 0.98, 0.98)
UV_TI_BRASS = (0.77, 0.34, 0.98, 0.63)
UV_TI_EPDM = (0.77, 0.02, 0.98, 0.30)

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
UV_PL_KEYPAD = px_to_uv(1024, 992, 1512, 1660)
UV_PL_DECOMP = px_to_uv(1536, 992, 2024, 1660)
UV_EMI_AMBER = px_to_uv(1036, 1696, 1332, 2012)
UV_EMI_GREEN = px_to_uv(1376, 1696, 1672, 2012)
UV_EMI_WHITE = px_to_uv(1716, 1696, 2012, 2012)


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (ALL IN GODOT Y-UP COORDINATES!)
# ---------------------------------------------------------------------------
def _uv_box_project(bm: bmesh.types.BMesh, faces: list, uv_rect: tuple[float, float, float, float], tile_world: float = 0.0) -> None:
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
            if tile_world > 0.0:
                if ax >= ay and ax >= az:
                    pu = ((c.y - miny) / tile_world) % 1.0
                    pv = ((c.z - minz) / tile_world) % 1.0
                elif ay >= ax and ay >= az:
                    pu = ((c.x - minx) / tile_world) % 1.0
                    pv = ((c.z - minz) / tile_world) % 1.0
                else:
                    pu = ((c.x - minx) / tile_world) % 1.0
                    pv = ((c.y - miny) / tile_world) % 1.0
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
    """Sweeps a smooth parallel-transport circular tube along a 3D polyline (for curved handrails & braided flex hoses!)."""
    if len(pts_g) < 2:
        return []
    pts = [gvec(*p) for p in pts_g]
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    # Parallel-transport Frenet frames along polyline
    tangents = []
    for i in range(len(pts)):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t1 = (pts[i] - pts[i - 1]).normalized()
            t2 = (pts[i + 1] - pts[i]).normalized()
            t = (t1 + t2)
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
    """Creates a mathematically guaranteed non-mirrored, right-side-up, outward-facing stencil quad."""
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
    """Creates a right-side-up non-mirrored circular gauge dial disc."""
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
    """Builds a smooth filament-wound composite COPV pressure vessel aligned along Godot Z with hemispherical domes."""
    cx, cy, cz = center_g
    half_c = cyl_len * 0.5
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    uv_layer = bm.loops.layers.uv.verify()

    # Build axial profile stations (z_local, r_local, v_frac)
    stations = []
    # Rear dome (-Z)
    for k in range(dome_rings):
        ang = -math.pi * 0.5 + (math.pi * 0.5) * (k / dome_rings)
        zl = -half_c + math.sin(ang) * radius * 0.85
        rl = max(0.018, math.cos(ang) * radius)
        vf = 0.08 * (k / dome_rings)
        stations.append((zl, rl, vf))
    # Cylinder body (4 rings so stripe band maps cleanly)
    for k in range(5):
        t = k / 4.0
        zl = -half_c + t * cyl_len
        vf = 0.08 + 0.84 * t
        stations.append((zl, radius, vf))
    # Front dome (+Z)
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
            px = cx + math.cos(a) * rl
            py = cy + math.sin(a) * rl
            pz = cz + zl
            ring.append(bm.verts.new(gvec(px, py, pz)))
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

    # End caps on polar bosses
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
    """Adds a genuine 3D spoked aerospace isolation handwheel (torus rim + 4 spokes + boss + stem)."""
    c = Vector(center_g)
    n = Vector(normal_g).normalized()
    up_h = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_h.cross(n).normalized()
    ty = n.cross(tx).normalized()

    # Outer torus rim
    add_torus_ring(bm, center_g, normal_g, radius, radius * 0.145, 14, 6, wheel_mat, wheel_uv, smooth=True)
    # 4 spokes
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        d = tx * math.cos(a) + ty * math.sin(a)
        p_in = c + d * (radius * 0.16)
        p_out = c + d * (radius * 0.92)
        add_cyl_between(bm, tuple(p_in), tuple(p_out), radius * 0.10, radius * 0.09, 6, wheel_mat, wheel_uv, cap_ends=False)
    # Central hub + hex stem nut + stem back into valve body
    p_stem0 = c - n * stem_len
    p_stem1 = c + n * 0.016
    add_cyl_between(bm, tuple(p_stem0), tuple(p_stem1), radius * 0.20, radius * 0.22, 8, stem_mat, stem_uv)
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
    """Adds a 3D machined Bourdon gauge cup + angled bezel + readable 2K dial + thin borosilicate cover glass."""
    c = Vector(center_g)
    n = Vector(outward_g).normalized()
    p_back = c - n * depth
    # Brass/gunmetal cylindrical body
    add_cyl_between(bm_solid, tuple(p_back), tuple(c), radius, radius * 1.03, 14, m_idx["titanium"], UV_TI_GUN)
    # Chrome/brass front bezel torus lip
    add_torus_ring(bm_solid, tuple(c + n * 0.002), tuple(n), radius * 0.96, radius * 0.10, 14, 6, m_idx["titanium"], UV_TI_BRASS)
    # Crisp 2K printed dial face recessed slightly behind bezel
    add_oriented_disc(bm_solid, tuple(c + n * 0.001), tuple(n), radius * 0.89, 14, m_idx["placards"], dial_uv)
    # Protective clear borosilicate gauge cover glass (cast_shadow = OFF!)
    add_oriented_disc(bm_glass, tuple(c + n * 0.008), tuple(n), radius * 0.89, 12, m_idx["glass"], (0.1, 0.1, 0.9, 0.9))


def add_prism_extrude_x(
    bm: bmesh.types.BMesh,
    x0: float,
    x1: float,
    yz_poly: list[tuple[float, float]],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> list:
    """Extrudes a 2D (y, z) polygon across [x0, x1] in Godot space (ideal for flush ground-mating ramp wedges!)."""
    v_l = [bm.verts.new(gvec(x0, y, z)) for (y, z) in yz_poly]
    v_r = [bm.verts.new(gvec(x1, y, z)) for (y, z) in yz_poly]
    n = len(yz_poly)
    faces = []
    f_l = bm.faces.new(list(reversed(v_l)))
    f_r = bm.faces.new(v_r)
    faces.extend([f_l, f_r])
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
# HERO BUILDER SECTIONS
# ---------------------------------------------------------------------------
def build_pressure_shell_and_roof(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 1: Sculpted Titanium Pressure Shell, Lavacrete Mating Collar, Door Pockets & Vaulted Roof."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    copv = m_idx["copv"]
    gr = m_idx["grating"]

    # --- 1A. INNER BULKHEAD CASSETTE (z = 5.50..5.80, mating into SHELL_N lavacrete wall) ---
    liner_d = WALL_T + FLANGE_D * 2.0  # 0.396 m
    # Jambs & header leaving clear opening x in [-0.70, +0.70], y in [0.19, 2.33]
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (OPEN_W * 0.5 - LINER_T * 0.5), FTOP + OPEN_H * 0.5, WALL_MID_Z), (LINER_T, OPEN_H, liner_d), ti, UV_TI_GUN, bevel=0.012)
        # EPDM inner compression seal strip
        add_box(bm, (sx * (CLEAR_W * 0.5 + 0.004), FTOP + CLEAR_H * 0.5, WALL_OUT_Z - 0.012), (0.014, CLEAR_H, 0.022), ti, UV_TI_EPDM)
    add_box(bm, (0.0, FTOP + OPEN_H - LINER_T * 0.5, WALL_MID_Z), (OPEN_W, LINER_T, liner_d), ti, UV_TI_GUN, bevel=0.012)
    add_box(bm, (0.0, FTOP + CLEAR_H + 0.004, WALL_OUT_Z - 0.012), (CLEAR_W, 0.014, 0.022), ti, UV_TI_EPDM)
    # Brushed stainless threshold sill plate
    add_box(bm, (0.0, FTOP + 0.008, WALL_MID_Z), (OPEN_W + COLLAR_W * 2.0, 0.016, liner_d + 0.08), ti, UV_TI_STEEL, bevel=0.004)

    # Bolted inner & chamber-side flange collars around lavacrete rough opening
    for face_z in (WALL_IN_Z - FLANGE_D * 0.5, WALL_OUT_Z + FLANGE_D * 0.5):
        for sx in (-1.0, 1.0):
            add_box(
                bm,
                (sx * (OPEN_W * 0.5 + COLLAR_W * 0.5 - 0.02), FTOP + (OPEN_H + COLLAR_W) * 0.5, face_z),
                (COLLAR_W, OPEN_H + COLLAR_W, FLANGE_D),
                ti,
                UV_TI_HULL,
                bevel=0.010,
            )
        add_box(
            bm,
            (0.0, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.02, face_z),
            (OPEN_W + COLLAR_W * 2.0, COLLAR_W, FLANGE_D),
            ti,
            UV_TI_HULL,
            bevel=0.010,
        )
    # Perimeter hex bolts on Hab-side inner flange
    bolt_z_in = WALL_IN_Z - FLANGE_D
    for sx in (-1.0, 1.0):
        bx = sx * (OPEN_W * 0.5 + COLLAR_W * 0.5 - 0.02)
        for by in (0.24, 0.68, 1.12, 1.56, 2.00, 2.34):
            add_hex_bolt(bm, (bx, FTOP + by, bolt_z_in), (0.0, 0.0, -1.0), 0.018, 0.018, ti)
    for bx in (-0.64, -0.32, 0.32, 0.64):
        add_hex_bolt(bm, (bx, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.02, bolt_z_in), (0.0, 0.0, -1.0), 0.018, 0.018, ti)

    # Lavacrete wall exterior mating collar & dark elastomeric expansion gasket (z = 5.78..5.86)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (CH_OUT_X + 0.025), FTOP + CH_WALL_H * 0.5, WALL_OUT_Z + 0.025), (0.075, CH_WALL_H + 0.16, 0.09), ti, UV_TI_EPDM, bevel=0.008)
    add_box(bm, (0.0, ROOF_CROWN_TOP_Y - 0.02, WALL_OUT_Z + 0.02), (ROOF_CROWN_HW * 2.0 + 0.16, 0.09, 0.09), ti, UV_TI_EPDM, bevel=0.008)

    # --- 1B. SOLID FOUNDATION BASE SKIRT, SUMP PAN & INTERIOR DUST-CAPTURE FLOOR GRATING ---
    # Lower concrete/steel plinth slab down to Mars grade (y = -0.02..+0.13) + dust-weathered perimeter skirt!
    plinth_w = CH_OUT_X * 2.0 + 0.10  # 3.68 m
    plinth_z0, plinth_z1 = WALL_IN_Z, OUTER_Z1
    add_box(bm, (0.0, (GRADE_Y + 0.125) * 0.5, (plinth_z0 + plinth_z1) * 0.5), (plinth_w, 0.145, plinth_z1 - plinth_z0), ti, UV_TI_DUST, bevel=0.012)
    # Recessed sump pan rim framing the interior floor grating (flush top y = FTOP = 0.190)
    rim_h = FTOP - 0.125  # 0.065 m
    rim_yc = 0.125 + rim_h * 0.5
    add_box(bm, (0.0, rim_yc, CH_Z0 + 0.10), (CH_OUT_X * 2.0, rim_h, 0.22), ti, UV_TI_GUN, bevel=0.006)
    add_box(bm, (0.0, rim_yc, CH_Z1 + 0.12), (CH_OUT_X * 2.0, rim_h, 0.30), ti, UV_TI_GUN, bevel=0.006)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (CH_HW - 0.04), rim_yc, CH_ZC), (0.36, rim_h, CH_LEN), ti, UV_TI_GUN, bevel=0.006)
    # Visible dark sump pan floor & ribs underneath the grating (y = 0.135)
    add_box(bm, (0.0, 0.128, CH_ZC), (3.10, 0.016, 2.28), ti, UV_TI_GUN)
    for sz_rib in (6.30, 6.83, 7.37, 7.90):
        add_box(bm, (0.0, 0.148, sz_rib), (2.94, 0.024, 0.036), ti, UV_TI_GUN)
    # Flush stainless T-divider frames between modular grating panels
    for gx_div in (-0.49, +0.49):
        add_box(bm, (gx_div, FTOP - 0.008, CH_ZC), (0.036, 0.018, 1.88), ti, UV_TI_GUN)
    for gz_div in (6.78, 7.42):
        add_box(bm, (0.0, FTOP - 0.008, gz_div), (2.92, 0.018, 0.036), ti, UV_TI_GUN)
    # Modular perforated metal dust-capture floor grating panels flush at y = FTOP (0.190)
    for gx in (-0.98, 0.0, +0.98):
        for gz in (6.46, 7.10, 7.74):
            add_box(bm, (gx, FTOP - 0.011, gz), (0.94, 0.022, 0.60), gr, UV_GRATE_INT)
    # Yellow hazard floor threshold stripes inside both doorways (flush at y = 0.191)
    add_box(bm, (0.0, FTOP + 0.002, CH_Z0 + 0.22), (1.42, 0.005, 0.095), yel, UV_YEL_HAZ)
    add_box(bm, (0.0, FTOP + 0.002, CH_Z1 - 0.22), (1.42, 0.005, 0.095), yel, UV_YEL_HAZ)

    # --- 1C. PRESSURE CHAMBER SIDE WALLS & HOLLOW ARMORED WEST DOOR POCKETS ---
    # Split vertically so lower 0.55 m gets Martian dust-skirt weathering UV_TI_DUST and upper gets crisp titanium!
    skirt_h = 0.52
    upper_h = CH_WALL_H - skirt_h
    # East exterior pressure wall (full length z = 5.80..8.66)
    e_len = OUTER_Z1 - CH_Z0  # 2.86 m
    e_zc = (CH_Z0 + OUTER_Z1) * 0.5
    add_box(bm, (CH_HW + CH_WALL_T * 0.5, FTOP + skirt_h * 0.5, e_zc), (CH_WALL_T, skirt_h, e_len), ti, UV_TI_DUST, bevel=0.008)
    add_box(bm, (CH_HW + CH_WALL_T * 0.5, FTOP + skirt_h + upper_h * 0.5, e_zc), (CH_WALL_T, upper_h, e_len), ti, UV_TI_HULL, bevel=0.008)
    # Interior ceramic-white ribbed liner panels along East wall
    add_box(bm, (CH_HW + 0.006, FTOP + 1.26, CH_ZC), (0.020, 1.84, 2.36), copv, UV_COPV_LINER, bevel=0.004)

    # West exterior pressure wall (seals tightly between the two hollow sliding-door pockets: z = 5.98..8.22 -> zero slivers!)
    w_len = 2.24
    add_box(bm, (-CH_HW - CH_WALL_T * 0.5, FTOP + skirt_h * 0.5, CH_ZC), (CH_WALL_T, skirt_h, w_len), ti, UV_TI_DUST, bevel=0.008)
    add_box(bm, (-CH_HW - CH_WALL_T * 0.5, FTOP + skirt_h + upper_h * 0.5, CH_ZC), (CH_WALL_T, upper_h, w_len), ti, UV_TI_HULL, bevel=0.008)
    add_box(bm, (-CH_HW - 0.006, FTOP + 1.26, CH_ZC), (0.020, 1.84, 2.20), copv, UV_COPV_LINER, bevel=0.004)

    # Twin HOLLOW Armored West Door-Pocket Housings (Inner @ z=5.88, Outer @ z=8.32)
    # Interior cavity clears x in [-2.22, -1.65], y in [0.18, 2.35], z in [pz-0.095, pz+0.095]!
    # Kept strictly at x <= -1.66 so ZERO pocket ribs ever protrude inside the chamber!
    for pz in (INNER_DOOR_POS[2], OUTER_DOOR_POS[2]):
        p_x0, p_x1 = -2.30, -CH_HW - 0.01
        p_xc = (p_x0 + p_x1) * 0.5
        p_w = p_x1 - p_x0  # 0.64 m
        # Front & back pocket walls in matching brushed titanium (leaving 0.19 m hollow slot in Z!)
        for sz_wall in (-1.0, 1.0):
            add_box(bm, (p_xc, FTOP + skirt_h * 0.5, pz + sz_wall * 0.115), (p_w, skirt_h, 0.042), ti, UV_TI_DUST)
            add_box(bm, (p_xc, FTOP + skirt_h + upper_h * 0.5, pz + sz_wall * 0.115), (p_w, upper_h, 0.042), ti, UV_TI_HULL, bevel=0.005)
        # Outer West pocket endcap (solid sealed cap at x = -2.28)
        add_box(bm, (p_x0 + 0.032, FTOP + CH_WALL_H * 0.5, pz), (0.064, CH_WALL_H + 0.04, 0.275), ti, UV_TI_GUN, bevel=0.010)
        # Top cap & bottom dust-weathered base plinth under pocket
        add_box(bm, (p_xc, FTOP + CH_WALL_H + 0.022, pz), (p_w + 0.02, 0.055, 0.275), ti, UV_TI_GUN, bevel=0.008)
        add_box(bm, (p_xc, (GRADE_Y + FTOP) * 0.5, pz), (p_w + 0.02, DECK_H, 0.275), ti, UV_TI_DUST, bevel=0.008)
        # Horizontal machined dark-gunmetal stiffener bands (strictly exterior x <= -1.67!)
        for ry_band in (0.55, 1.26, 1.98):
            add_box(bm, (p_xc - 0.02, FTOP + ry_band, pz), (p_w, 0.044, 0.292), ti, UV_TI_GUN)
        for by in (0.45, 1.08, 1.72):
            add_hex_bolt(bm, (p_x0, FTOP + by, pz - 0.07), (-1.0, 0.0, 0.0), 0.014, 0.014, ti)
            add_hex_bolt(bm, (p_x0, FTOP + by, pz + 0.07), (-1.0, 0.0, 0.0), 0.014, 0.014, ti)

    # Inner South bulkhead interior titanium cladding (East solid return wing + slim West cladding panel behind inner door track @ z=5.80..5.816 + full vaulted upper spandrel!)
    add_box(bm, (1.20, FTOP + CH_WALL_H * 0.5, CH_Z0 + 0.035), (0.94, CH_WALL_H, 0.070), ti, UV_TI_HULL, bevel=0.006)
    add_box(bm, (-1.29, FTOP + CH_WALL_H * 0.5, CH_Z0 + 0.008), (0.76, CH_WALL_H, 0.016), ti, UV_TI_HULL)
    # Full vaulted upper spandrel closing chamber top against SHELL_N (zero bare lavacrete inside!)
    add_box(bm, (0.0, FTOP + 2.40, CH_Z0 + 0.018), (ROOF_CROWN_HW * 2.0 + 0.14, 0.34, 0.036), ti, UV_TI_HULL)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.38, FTOP + 2.25, CH_Z0 + 0.018), (0.96, 0.26, 0.036), ti, UV_TI_HULL, rot_euler_g=(0.0, 0.0, -sx * 15.0))

    # --- 1D. OUTER BULKHEAD WALLS & BOLTED TITANIUM DOORWAY COLLAR (z = 8.40..8.66) ---
    wing_w = CH_OUT_X - (OPEN_W * 0.5 - LINER_T)  # 1.79 - 0.70 = 1.09 m
    for sx in (-1.0, 1.0):
        wx = sx * (CLEAR_W * 0.5 + wing_w * 0.5)
        add_box(bm, (wx, FTOP + skirt_h * 0.5, OUTER_MID), (wing_w, skirt_h, OUTER_Z1 - OUTER_Z0), ti, UV_TI_DUST, bevel=0.008)
        add_box(bm, (wx, FTOP + skirt_h + upper_h * 0.5, OUTER_MID), (wing_w, upper_h, OUTER_Z1 - OUTER_Z0), ti, UV_TI_HULL, bevel=0.008)
        # Jamb liner + EPDM seal inside outer doorway opening
        add_box(bm, (sx * (CLEAR_W * 0.5 + LINER_T * 0.5), FTOP + OPEN_H * 0.5, OUTER_MID), (LINER_T, OPEN_H, 0.30), ti, UV_TI_GUN, bevel=0.010)
        add_box(bm, (sx * (CLEAR_W * 0.5 + 0.004), FTOP + CLEAR_H * 0.5, OUTER_Z0 + 0.015), (0.014, CLEAR_H, 0.022), ti, UV_TI_EPDM)
    # Outer header bulkhead & full vaulted spandrel infill (zero daylight slivers under sloped shoulders!)
    add_box(bm, (0.0, FTOP + CLEAR_H + 0.16, OUTER_MID), (OPEN_W, 0.32, 0.28), ti, UV_TI_GUN, bevel=0.010)
    add_box(bm, (0.0, FTOP + 2.38, OUTER_MID), (ROOF_CROWN_HW * 2.0 + 0.12, 0.30, 0.26), ti, UV_TI_HULL, bevel=0.008)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.38, FTOP + 2.24, OUTER_MID), (0.98, 0.28, 0.26), ti, UV_TI_HULL, bevel=0.006, rot_euler_g=(0.0, 0.0, -sx * 15.0))
    # Stainless exterior doorway threshold sill
    add_box(bm, (0.0, FTOP + 0.008, OUTER_MID), (OPEN_W + COLLAR_W * 2.0, 0.016, 0.36), ti, UV_TI_STEEL, bevel=0.004)
    # Heavy bolted exterior flange collar around outer hatch + 3D hex bolts
    ext_fl_z = OUTER_Z1 + 0.024
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (OPEN_W * 0.5 + COLLAR_W * 0.5 - 0.02), FTOP + (OPEN_H + COLLAR_W) * 0.5, ext_fl_z), (COLLAR_W, OPEN_H + COLLAR_W, 0.048), ti, UV_TI_GUN, bevel=0.008)
        bx = sx * (OPEN_W * 0.5 + COLLAR_W * 0.5 - 0.02)
        for by in (0.24, 0.64, 1.04, 1.44, 1.84, 2.22):
            add_hex_bolt(bm, (bx, FTOP + by, ext_fl_z + 0.024), (0.0, 0.0, 1.0), 0.018, 0.018, ti)
    add_box(bm, (0.0, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.02, ext_fl_z), (OPEN_W + COLLAR_W * 2.0, COLLAR_W, 0.048), ti, UV_TI_GUN, bevel=0.008)
    for bx in (-0.72, -0.44, 0.44, 0.72):
        add_hex_bolt(bm, (bx, FTOP + OPEN_H + COLLAR_W * 0.5 - 0.02, ext_fl_z + 0.024), (0.0, 0.0, 1.0), 0.018, 0.018, ti)

    # --- 1E. VAULTED AEROSPACE ROOF, 6 STRUCTURAL HULL RIBS, CORNER LIFT LUGS & ROOF VENT MANIFOLD ---
    roof_len = ROOF_Z1 - ROOF_Z0  # 2.94 m
    roof_zc = (ROOF_Z0 + ROOF_Z1) * 0.5  # 7.23 m
    # Central flat crown roof deck (top EXACTLY at y = 2.680 m for smooth roof-jumping!)
    add_box(bm, (0.0, (ROOF_CROWN_BOT_Y + ROOF_CROWN_TOP_Y) * 0.5, roof_zc), (ROOF_CROWN_HW * 2.0, ROOF_CROWN_TOP_Y - ROOF_CROWN_BOT_Y, roof_len), ti, UV_TI_HULL, bevel=0.012)
    # Sloped chamfered roof shoulders (left & right, exact 15 deg slope down to cornice drip edge)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.38, FTOP + 2.34, roof_zc), (1.02, 0.13, roof_len), ti, UV_TI_HULL, bevel=0.010, rot_euler_g=(0.0, 0.0, -sx * 15.0))
        # Machined gutter cornice drip-edge along roof eave
        add_box(bm, (sx * 1.85, FTOP + 2.21, roof_zc), (0.08, 0.08, roof_len + 0.04), ti, UV_TI_GUN, bevel=0.008)

    # Top walkable anti-slip roof walkway strips + low-profile edge toe-lips (keeps jump corridor x in [-0.85, +0.85] clean!)
    add_box(bm, (0.0, ROOF_CROWN_TOP_Y + 0.006, roof_zc), (1.42, 0.012, roof_len - 0.24), gr, UV_GRATE_EXT)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.88, ROOF_CROWN_TOP_Y + 0.018, roof_zc), (0.055, 0.036, roof_len - 0.08), yel, UV_YEL_SOLID)

    # 6 Deep Chamfered External Structural Hull Ribs wrapping walls + shoulders + roof crown!
    rib_zs = [5.92, 6.44, 6.96, 7.48, 8.00, 8.54]
    for rz in rib_zs:
        # Roof crown rib (low-profile 24 mm above crown so WalkPlayer steps effortlessly across!)
        add_box(bm, (0.0, ROOF_CROWN_TOP_Y + 0.004, rz), (ROOF_CROWN_HW * 2.0 + 0.06, 0.044, 0.092), ti, UV_TI_GUN, bevel=0.007)
        for sx in (-1.0, 1.0):
            # Sloped shoulder rib
            add_box(bm, (sx * 1.39, FTOP + 2.39, rz), (1.06, 0.14, 0.092), ti, UV_TI_GUN, bevel=0.007, rot_euler_g=(0.0, 0.0, -sx * 15.0))
            # Vertical side wall structural I-rib (skip West side where door pockets sit at z=5.92, 8.54 -> keep clean!)
            if sx > 0.0 or (rz > 6.10 and rz < 8.10):
                add_box(bm, (sx * (CH_OUT_X + 0.030), FTOP + CH_WALL_H * 0.5, rz), (0.078, CH_WALL_H + 0.08, 0.092), ti, UV_TI_GUN, bevel=0.007)
                # Bolted gusset knee bracket at bottom of each rib
                add_box(bm, (sx * (CH_OUT_X + 0.048), FTOP + 0.14, rz), (0.095, 0.22, 0.115), ti, UV_TI_DUST)

    # 4 Bolted Corner Aerospace Lift Lugs (on roof eave corners!)
    for sx in (-1.0, 1.0):
        for lz in (6.02, 8.48):
            add_box(bm, (sx * 1.72, FTOP + 2.34, lz), (0.14, 0.16, 0.055), ti, UV_TI_GUN)
            add_torus_ring(bm, (sx * 1.72, FTOP + 2.45, lz), (0.0, 0.0, 1.0), 0.045, 0.014, 10, 6, yel, UV_YEL_SOLID)

    # Roof-Mounted Pressure-Relief Vent Manifold (sleek profile on West sloped shoulder x=-1.15..-1.65, y <= 2.81 m!)
    vx, vy, vz = -1.36, FTOP + 2.44, 7.12
    add_box(bm, (vx, vy, vz), (0.42, 0.14, 0.96), ti, UV_TI_GUN, bevel=0.012, rot_euler_g=(0.0, 0.0, 15.0))
    # Louvered Martian dust-excluding vent hood fins
    for fi in range(6):
        fz = vz - 0.34 + fi * 0.136
        add_box(bm, (vx - 0.08, vy + 0.07, fz), (0.28, 0.024, 0.062), ti, UV_TI_HULL, rot_euler_g=(22.0, 0.0, 15.0))
    # Twin low-profile spring-loaded brass/titanium pressure-relief valve domes + curved vent pipe
    for dvz in (vz - 0.26, vz + 0.26):
        add_cyl_between(bm, (vx + 0.12, vy + 0.01, dvz), (vx + 0.09, vy + 0.13, dvz), 0.052, 0.040, 10, ti, UV_TI_BRASS)
        add_cyl_between(bm, (vx + 0.09, vy + 0.13, dvz), (vx + 0.08, vy + 0.17, dvz), 0.058, 0.048, 10, ti, UV_TI_STEEL)
    vent_curve = sample_cubic_bezier((vx + 0.10, vy + 0.09, vz - 0.26), (vx + 0.13, vy + 0.17, vz - 0.10), (vx + 0.13, vy + 0.17, vz + 0.10), (vx + 0.10, vy + 0.09, vz + 0.26), 5)
    add_swept_tube(bm, vent_curve, 0.018, 8, ti, UV_TI_STEEL)


def build_side_copv_rack_and_plumbing(bm: bmesh.types.BMesh, bm_glass: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 2: Museum-Grade East Side N2/O2 Gas-Reclaim COPV Rack, Braided Flex Hoses, Valves & Analog Gauges."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    copv = m_idx["copv"]
    pl = m_idx["placards"]

    rack_x0 = CH_OUT_X  # 1.790
    tank_x = CH_OUT_X + 0.245  # 2.035 m
    tank_zc = 7.04
    tank_r = 0.142
    tank_cyl_len = 1.34  # total w/ hemispherical domes ~1.58 m (z in 6.25..7.83)
    y_n2 = FTOP + 1.38  # 1.57 m (lower N2 reclaim COPV)
    y_o2 = FTOP + 1.80  # 1.99 m (upper O2 reserve COPV)

    # --- 2A. MACHINED ALUMINUM CRADLE FRAME & STRUCTURAL SUPPORT STRUTS ---
    # 3 vertical shock-isolated rack stanchions bolted to hull ribs
    for sz_st in (6.44, 7.04, 7.64):
        add_box(bm, (rack_x0 + 0.085, FTOP + 1.56, sz_st), (0.14, 1.04, 0.065), ti, UV_TI_GUN, bevel=0.008)
    # Protective tubular bumper cage framing COPV tanks against EVA tool bumps
    cage_x = tank_x + tank_r + 0.065  # 2.242 m
    for cy_rail in (y_n2 - 0.18, y_o2 + 0.18):
        add_cyl_between(bm, (cage_x, cy_rail, 6.24), (cage_x, cy_rail, 7.90), 0.016, 0.016, 8, ti, UV_TI_GUN)
        for ez in (6.24, 7.90):
            add_cyl_between(bm, (rack_x0 + 0.02, cy_rail, ez), (cage_x, cy_rail, ez), 0.016, 0.016, 8, ti, UV_TI_GUN)
    for ez in (6.24, 7.90):
        add_cyl_between(bm, (cage_x, y_n2 - 0.18, ez), (cage_x, y_o2 + 0.18, ez), 0.016, 0.016, 8, ti, UV_TI_GUN)
        # Diagonal machined support struts cleanly flanking the scrubber box & landing dead-center in cage lower corners!
        add_cyl_between(bm, (rack_x0 + 0.04, FTOP + 0.22, ez), (cage_x - 0.02, y_n2 - 0.18, ez), 0.018, 0.018, 8, ti, UV_TI_GUN)
        add_box(bm, (rack_x0 + 0.03, FTOP + 0.22, ez), (0.08, 0.10, 0.10), ti, UV_TI_DUST)

    # --- 2B. TWIN FILAMENT-WOUND COMPOSITE COPV TANKS ---
    # Lower COPV: N2 RECLAIM (sage-green ID band)
    add_copv_tank(bm, (tank_x, y_n2, tank_zc), tank_r, tank_cyl_len, 20, 3, copv, UV_COPV_N2)
    # Upper COPV: O2 RESERVE (sky-blue ID band)
    add_copv_tank(bm, (tank_x, y_o2, tank_zc), tank_r, tank_cyl_len, 20, 3, copv, UV_COPV_O2)

    # Polar titanium bosses, anodized mounting saddle clamp straps & tension bolts
    for ty in (y_n2, y_o2):
        # Forward (+Z) & rear (-Z) machined titanium/brass polar bosses
        add_cyl_between(bm, (tank_x, ty, tank_zc + tank_cyl_len * 0.5 + 0.10), (tank_x, ty, tank_zc + tank_cyl_len * 0.5 + 0.21), 0.048, 0.032, 10, ti, UV_TI_BRASS)
        add_cyl_between(bm, (tank_x, ty, tank_zc - tank_cyl_len * 0.5 - 0.10), (tank_x, ty, tank_zc - tank_cyl_len * 0.5 - 0.17), 0.042, 0.028, 10, ti, UV_TI_STEEL)
        # 3 machined cradle clamp straps per tank
        for strap_z in (6.44, 7.04, 7.64):
            add_torus_ring(bm, (tank_x, ty, strap_z), (0.0, 0.0, 1.0), tank_r + 0.008, 0.015, 16, 6, ti, UV_TI_GUN)
            # Tension lug + hex bolt on outward side of clamp
            add_box(bm, (tank_x + tank_r + 0.020, ty, strap_z), (0.034, 0.044, 0.034), ti, UV_TI_GUN)
            add_hex_bolt(bm, (tank_x + tank_r + 0.037, ty, strap_z), (1.0, 0.0, 0.0), 0.011, 0.014, ti)

    # --- 2C. TWIN MANIFOLD BLOCKS, BRAIDED FLEX HOSES, SPOKED HANDWHEELS & 2K ANALOG PRESSURE GAUGES ---
    man_x = rack_x0 + 0.10  # 1.89 m
    man_z = 8.16
    # Upper & lower machined aluminum manifold junction blocks bolted to East bulkhead
    add_box(bm, (man_x, y_o2 - 0.12, man_z), (0.16, 0.20, 0.26), ti, UV_TI_GUN, bevel=0.010)
    add_box(bm, (man_x, y_n2 - 0.14, man_z), (0.16, 0.20, 0.26), ti, UV_TI_GUN, bevel=0.010)
    # Inter-manifold equalizer transfer riser tube + brass hex unions
    add_cyl_between(bm, (man_x + 0.04, y_n2 - 0.04, man_z - 0.04), (man_x + 0.04, y_o2 - 0.22, man_z - 0.04), 0.022, 0.022, 8, ti, UV_TI_STEEL)
    add_cyl_between(bm, (man_x + 0.04, y_n2 - 0.04, man_z + 0.05), (man_x + 0.04, y_o2 - 0.22, man_z + 0.05), 0.018, 0.018, 8, ti, UV_TI_BRASS)
    for uy in (y_n2 - 0.02, y_o2 - 0.24):
        add_cyl_between(bm, (man_x + 0.04, uy - 0.018, man_z - 0.04), (man_x + 0.04, uy + 0.018, man_z - 0.04), 0.032, 0.032, 6, ti, UV_TI_BRASS, smooth=False)

    # Curved stainless braided flex hoses connecting COPV polar bosses -> manifold blocks!
    boss_z = tank_zc + tank_cyl_len * 0.5 + 0.20  # 7.91 m
    hose_o2 = sample_cubic_bezier((tank_x, y_o2, boss_z), (tank_x + 0.02, y_o2, boss_z + 0.16), (man_x + 0.12, y_o2 - 0.08, man_z - 0.14), (man_x + 0.06, y_o2 - 0.12, man_z - 0.08), 6)
    add_swept_tube(bm, hose_o2, 0.020, 8, ti, UV_TI_STEEL)
    hose_n2 = sample_cubic_bezier((tank_x, y_n2, boss_z), (tank_x + 0.02, y_n2, boss_z + 0.16), (man_x + 0.12, y_n2 - 0.10, man_z - 0.14), (man_x + 0.06, y_n2 - 0.14, man_z - 0.08), 6)
    add_swept_tube(bm, hose_n2, 0.020, 8, ti, UV_TI_STEEL)
    # Lower return braided hose from manifold -> scrubber pump box below
    hose_ret = sample_cubic_bezier((man_x + 0.02, y_n2 - 0.24, man_z - 0.04), (man_x + 0.08, y_n2 - 0.44, man_z - 0.06), (rack_x0 + 0.22, FTOP + 0.88, 7.82), (rack_x0 + 0.18, FTOP + 0.84, 7.62), 6)
    add_swept_tube(bm, hose_ret, 0.018, 8, ti, UV_TI_STEEL)
    # Bulkhead pass-through equalizer tubes feeding directly into chamber interior at z=6.38 & 6.54
    for pz_pt, py_pt in ((6.38, y_n2 - 0.16), (6.54, y_o2 - 0.16)):
        h_in = sample_cubic_bezier((tank_x, py_pt + 0.16, tank_zc - tank_cyl_len * 0.5 - 0.14), (tank_x - 0.02, py_pt + 0.06, pz_pt - 0.10), (rack_x0 + 0.12, py_pt, pz_pt), (rack_x0 - 0.02, py_pt, pz_pt), 5)
        add_swept_tube(bm, h_in, 0.016, 8, ti, UV_TI_STEEL)
        add_cyl_between(bm, (rack_x0 - 0.01, py_pt, pz_pt), (rack_x0 + 0.05, py_pt, pz_pt), 0.034, 0.034, 6, ti, UV_TI_BRASS, smooth=False)

    # Color-coded spoked isolation handwheels (Red O2 Emergency Shutoff + Brass N2 Equalize Valve)
    add_spoked_handwheel(bm, (man_x + 0.145, y_o2 - 0.12, man_z + 0.02), (1.0, 0.0, 0.0), 0.068, yel, UV_YEL_RED, ti, UV_TI_BRASS, stem_len=0.065)
    add_spoked_handwheel(bm, (man_x + 0.145, y_n2 - 0.14, man_z + 0.02), (1.0, 0.0, 0.0), 0.068, ti, UV_TI_BRASS, ti, UV_TI_STEEL, stem_len=0.065)

    # 2x Readable 2K Analog Bourdon Pressure Gauges (angled +X/+Z 3/4 so crisp in BOTH 3/4 and macro shots!)
    g_nrm = (0.86, 0.05, 0.50)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.125, y_o2 + 0.04, man_z + 0.08), g_nrm, 0.072, 0.046, m_idx, UV_GAUGE_HAB)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.125, y_n2 + 0.02, man_z + 0.08), g_nrm, 0.072, 0.046, m_idx, UV_GAUGE_EVA)
    # Secondary tank pressure gauges facing straight +X on the rear regulator bosses
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.115, y_o2 + 0.04, man_z - 0.09), (1.0, 0.0, 0.0), 0.056, 0.038, m_idx, UV_GAUGE_O2)
    add_pressure_gauge_3d(bm, bm_glass, (man_x + 0.115, y_n2 + 0.02, man_z - 0.09), (1.0, 0.0, 0.0), 0.056, 0.038, m_idx, UV_GAUGE_N2)

    # --- 2D. LOWER FINNED VACUUM SCRUBBER / GAS-RECLAIM COMPRESSOR BOX & 2K PLACARD ---
    box_x = rack_x0 + 0.155
    box_y = FTOP + 0.56  # 0.75 m
    box_z = 7.06
    add_box(bm, (box_x, box_y, box_z), (0.31, 0.62, 1.12), ti, UV_TI_GUN, bevel=0.012)
    # 8 vertical anodized radiator cooling fins along lower half of compressor box
    for fi in range(8):
        fz = box_z - 0.44 + fi * 0.126
        add_box(bm, (box_x + 0.165, box_y - 0.13, fz), (0.042, 0.24, 0.018), ti, UV_TI_HULL)
    # Crisp 2K stenciled service placard bolted cleanly to upper half of scrubber housing (facing +X)
    add_box(bm, (box_x + 0.158, box_y + 0.14, box_z), (0.012, 0.30, 0.62), ti, UV_TI_STEEL)
    add_oriented_placard(bm, (box_x + 0.166, box_y + 0.14, box_z), (1.0, 0.0, 0.0), 0.59, 0.28, pl, UV_PL_COPV)


def build_exterior_controls_beacon_and_placards(
    bm: bmesh.types.BMesh,
    bm_outer_beacon: bmesh.types.BMesh,
    bm_inner_beacon: bmesh.types.BMesh,
    m_idx: dict,
) -> None:
    """Section 3: Sculpted Hooded LED Cycle Beacon, Armored Flood Sconce, Backlit Keypad & 2K Placards."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    pl = m_idx["placards"]

    # --- 3A. SCULPTED HOODED LED CYCLE BEACON (above outer hatch @ y=2.51, z=8.716) ---
    bx, by, bz = OUTER_BEACON_POS
    # Backplate + side cheeks + overhanging angled Martian dust visor hood
    add_box(bm, (bx, by, OUTER_Z1 + 0.042), (0.64, 0.115, 0.038), ti, UV_TI_GUN, bevel=0.006)
    add_box(bm, (bx, by + 0.056, OUTER_Z1 + 0.110), (0.66, 0.022, 0.145), ti, UV_TI_GUN, bevel=0.005, rot_euler_g=(12.0, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.315, by + 0.004, OUTER_Z1 + 0.092), (0.024, 0.105, 0.115), ti, UV_TI_GUN, bevel=0.004)
    # Protective stainless wire-guard ribs across beacon lens
    for gx in (-0.18, 0.0, +0.18):
        add_cyl_between(bm, (gx, by - 0.036, bz + 0.034), (gx, by + 0.036, bz + 0.034), 0.005, 0.005, 6, ti, UV_TI_STEEL)
    # Separate OuterStatusBeacon lens mesh (pivoted at OUTER_BEACON_POS -> local (0,0,0)!)
    add_box(bm_outer_beacon, (0.0, 0.0, 0.0), (0.52, 0.052, 0.034), pl, UV_EMI_AMBER, bevel=0.006)

    # --- 3B. BOLTED ARMORED EXTERIOR FLOOD SCONCE (above beacon @ y=2.66, z=8.76) ---
    add_box(bm, (0.0, FTOP + 2.47, OUTER_Z1 + 0.085), (0.48, 0.082, 0.145), ti, UV_TI_GUN, bevel=0.010, rot_euler_g=(18.0, 0.0, 0.0))
    # Cooling fins on top of flood sconce
    for fx in (-0.16, -0.08, 0.0, 0.08, 0.16):
        add_box(bm, (fx, FTOP + 2.51, OUTER_Z1 + 0.09), (0.014, 0.026, 0.11), ti, UV_TI_HULL)
    # Warm-white emissive downward-angled flood LED emitter face
    add_oriented_placard(bm, (0.0, FTOP + 2.435, OUTER_Z1 + 0.115), (0.0, -0.58, 0.81), 0.38, 0.044, pl, UV_EMI_WHITE, up_hint_g=(0.0, 0.81, 0.58))

    # --- 3C. INNER HEADER STATUS BEACON BEZEL & LENS (Hab-side @ y=2.51, z=5.440) ---
    add_box(bm, (0.0, INNER_BEACON_POS[1], WALL_IN_Z - FLANGE_D - 0.002), (0.60, 0.090, 0.030), ti, UV_TI_GUN, bevel=0.006)
    add_box(bm_inner_beacon, (0.0, 0.0, 0.0), (0.52, 0.044, 0.024), pl, UV_EMI_GREEN, bevel=0.004)

    # --- 3D. RECESSED BACKLIT EXTERIOR CONTROL KEYPAD & BADGE PLATE (East of outer hatch @ x=+1.14) ---
    # Sized so site_builder.gd's mars_readout (1.14, 1.67, 8.744) & AirlockBtn_mars_side (1.14, 1.47, 8.738) align cleanly!
    kx, ky, kz = 1.14, FTOP + 1.38, OUTER_Z1 + 0.036
    # Heavy beveled armored enclosure
    add_box(bm, (kx, ky, kz), (0.36, 0.52, 0.072), ti, UV_TI_GUN, bevel=0.010)
    # Angled dust/sun visor hood overhanging top of keypad
    add_box(bm, (kx, ky + 0.255, kz + 0.050), (0.38, 0.024, 0.135), ti, UV_TI_GUN, bevel=0.005, rot_euler_g=(14.0, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        add_box(bm, (kx + sx * 0.175, ky + 0.14, kz + 0.042), (0.022, 0.22, 0.088), ti, UV_TI_GUN, bevel=0.004)
    # Recessed backlit keypad + OLED + RFID graphic face (at z = OUTER_Z1 + 0.074 -> 8.734 m)
    add_oriented_placard(bm, (kx, ky, kz + 0.038), (0.0, 0.0, 1.0), 0.31, 0.45, pl, UV_PL_KEYPAD)
    # Guarded push-button collar bezel around lower action switch + armored vertical cable conduit
    add_cyl_between(bm, (kx, ky + 0.26, OUTER_Z1 + 0.025), (kx, FTOP + 2.26, OUTER_Z1 + 0.025), 0.016, 0.016, 8, ti, UV_TI_STEEL)
    for cz in (FTOP + 1.82, FTOP + 2.08):
        add_box(bm, (kx, cz, OUTER_Z1 + 0.026), (0.056, 0.028, 0.036), ti, UV_TI_GUN, bevel=0.003)

    # --- 3E. INNER HAB-SIDE CONTROL CONSOLE BEZEL (facing -Z into H2 living room @ x=+1.16) ---
    hx, hy, hz = 1.16, FTOP + 1.38, WALL_IN_Z - 0.030
    add_box(bm, (hx, hy, hz), (0.35, 0.48, 0.060), ti, UV_TI_GUN, bevel=0.008)
    add_oriented_placard(bm, (hx, hy, hz - 0.032), (0.0, 0.0, -1.0), 0.30, 0.42, pl, UV_PL_KEYPAD)

    # --- 3F. CRISP 2K STENCILED EXTERIOR PLACARDS & HAZARD TRIM ---
    # West outer bulkhead hero placard: "EVA AIRLOCK // 01 — EQUALIZE BEFORE OPENING"
    px, py, pz = -1.24, FTOP + 1.36, OUTER_Z1 + 0.010
    add_box(bm, (px, py, pz), (0.68, 0.49, 0.018), ti, UV_TI_STEEL, bevel=0.004)
    add_oriented_placard(bm, (px, py, pz + 0.011), (0.0, 0.0, 1.0), 0.65, 0.46, pl, UV_PL_EXT_HERO)
    # Header caution banner on outer door header lintel cleanly BELOW the hooded status beacon (y=2.365, beacon bottom y=2.45 -> ZERO overlap!)
    add_box(bm, (0.0, FTOP + 2.185, ext_z := OUTER_Z1 + 0.046), (1.06, 0.118, 0.014), ti, UV_TI_GUN)
    add_oriented_placard(bm, (0.0, FTOP + 2.185, ext_z + 0.009), (0.0, 0.0, 1.0), 1.02, 0.108, pl, UV_PL_HEADER)
    # Lower corner yellow/black directional caution hazard bumper strips on outer bulkhead flanks
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.24, FTOP + 0.24, OUTER_Z1 + 0.010), (0.68, 0.11, 0.018), yel, UV_YEL_HAZ, bevel=0.003)


def build_ramp_porch_and_handrails(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 4: Perforated Anti-Slip Porch, Boot-Scraper Grate, Beveled Steel Ramp & Exact Tubular Yellow Handrails."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    gr = m_idx["grating"]

    # --- 4A. EXTERIOR PORCH DECK & RECESSED MARTIAN REGOLITH BOOT-SCRAPER GRATE (z = 8.66..9.72) ---
    porch_len = PORCH_Z1 - PORCH_Z0  # 1.06 m
    porch_zc = (PORCH_Z0 + PORCH_Z1) * 0.5  # 9.19 m

    # Heavy beveled steel perimeter frame & dust-weathered structural base skirt down to Mars grade (-0.02 m)
    add_box(bm, (0.0, (GRADE_Y + 0.115) * 0.5, porch_zc), (PORCH_W - 0.14, 0.135, porch_len - 0.06), ti, UV_TI_DUST)
    # Side C-channel porch stringer beams + corner anchor gussets
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (PORCH_HW - 0.045), (GRADE_Y + FTOP) * 0.5, porch_zc), (0.090, DECK_H, porch_len), ti, UV_TI_GUN, bevel=0.007)
        # Yellow hazard edge stripe along porch outer fascia
        add_box(bm, (sx * (PORCH_HW + 0.004), FTOP - 0.045, porch_zc), (0.012, 0.065, porch_len - 0.08), yel, UV_YEL_HAZ)
    # Front porch nose beam at z = 9.72
    add_box(bm, (0.0, (GRADE_Y + FTOP) * 0.5, PORCH_Z1 - 0.035), (PORCH_W, DECK_H, 0.070), ti, UV_TI_GUN)

    # Perforated anti-slip porch deck plates flanking the central boot-scraper grate (flush top y = FTOP = 0.190)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.09, FTOP - 0.018, porch_zc), (0.62, 0.036, porch_len - 0.06), gr, UV_GRATE_EXT)
    add_box(bm, (0.0, FTOP - 0.018, 9.46), (1.56, 0.036, 0.48), gr, UV_GRATE_EXT)

    # RECESSED MARTIAN REGOLITH BOOT-SCRAPER GRATE right at outer threshold (x in [-0.76, +0.76], z in [8.74, 9.20])
    add_box(bm, (0.0, 0.132, 8.97), (1.52, 0.024, 0.46), ti, UV_TI_DUST)
    for bz_trim in (8.73, 9.21):
        add_box(bm, (0.0, FTOP - 0.008, bz_trim), (1.56, 0.020, 0.032), yel, UV_YEL_SOLID)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.768, FTOP - 0.008, 8.97), (0.032, 0.020, 0.49), yel, UV_YEL_SOLID)
    # 11 genuine 3D angled hardened-steel boot-scraper bars spanning x in [-0.74, +0.74]!
    for bi in range(11):
        bz_bar = 8.765 + bi * 0.041
        add_box(bm, (0.0, FTOP - 0.014, bz_bar), (1.48, 0.032, 0.010), ti, UV_TI_STEEL, rot_euler_g=(-12.0, 0.0, 0.0))
    for bx_tie in (-0.48, 0.0, +0.48):
        add_box(bm, (bx_tie, FTOP - 0.032, 8.97), (0.016, 0.018, 0.44), ti, UV_TI_GUN)

    # --- 4B. SLOPED AEROSPACE PERFORATED ANTI-SLIP EVA RAMP (z = 9.72..11.16, y = 0.190 -> -0.020 FLUSH ON GRADE!) ---
    ramp_zc = (RAMP_Z0 + RAMP_Z1) * 0.5  # 10.440 m
    ramp_top_mid_y = (FTOP + GRADE_Y) * 0.5  # 0.085 m

    # Wedge-profile perforated anti-slip ramp deck sitting FLUSH on Mars grade y = -0.020 m at toe (ZERO underground protrusion!)
    add_prism_extrude_x(
        bm,
        -RAMP_INNER_HW,
        +RAMP_INNER_HW,
        [(GRADE_Y, RAMP_Z0), (FTOP, RAMP_Z0), (GRADE_Y + 0.012, RAMP_Z1), (GRADE_Y, RAMP_Z1)],
        gr,
        UV_GRATE_EXT,
    )
    # Beveled steel side C-channel stringers + raised safety curbs (wedge base flush at GRADE_Y = -0.020!)
    for sx in (-1.0, 1.0):
        sx0 = sx * RAMP_INNER_HW
        sx1 = sx * RAMP_OUTER_HW
        xa, xb = min(sx0, sx1), max(sx0, sx1)
        # Main sloped side stringer web flush at y = -0.020 bottom, raised +0.068 m above deck as protective curb!
        add_prism_extrude_x(
            bm,
            xa,
            xb,
            [(GRADE_Y, RAMP_Z0), (FTOP + 0.068, RAMP_Z0), (GRADE_Y + 0.068, RAMP_Z1), (GRADE_Y, RAMP_Z1)],
            ti,
            UV_TI_GUN,
        )
        # Yellow safety edge kick-rail strip along inner edge of stringer
        add_box(
            bm,
            (sx * (RAMP_INNER_HW + 0.008), ramp_top_mid_y + 0.042, ramp_zc),
            (0.024, 0.044, RAMP_LEN - 0.06),
            yel,
            UV_YEL_HAZ,
            rot_euler_g=(RAMP_ANG_DEG, 0.0, 0.0),
        )

    # 8 Transverse perforated anti-slip traction tread cleats across the ramp surface
    for ti_idx in range(8):
        frac = (ti_idx + 0.5) / 8.0
        tz = RAMP_Z0 + frac * RAMP_RUN
        ty = FTOP - frac * RAMP_DROP + 0.004
        add_box(bm, (0.0, ty, tz), (RAMP_INNER_HW * 2.0 - 0.08, 0.010, 0.032), ti, UV_TI_STEEL, rot_euler_g=(RAMP_ANG_DEG, 0.0, 0.0))

    # Chamfered regolith-mating apron toe wedge flush at Mars grade (z = 11.16..11.28, y = -0.020)
    add_prism_extrude_x(
        bm,
        -RAMP_OUTER_HW,
        +RAMP_OUTER_HW,
        [(GRADE_Y, RAMP_Z1), (GRADE_Y + 0.018, RAMP_Z1), (GRADE_Y, RAMP_Z1 + 0.10)],
        ti,
        UV_TI_DUST,
    )

    # --- 4C. TUBULAR YELLOW-ANODIZED SAFETY HANDRAILS WITH CURVED END RETURNS (EXACT X = +-1.240, Y_TOP = 1.310!) ---
    z_front_post = RAMP_Z1 - 0.060  # 11.100 m
    y_front_deck = FTOP - ((z_front_post - RAMP_Z0) / RAMP_RUN) * RAMP_DROP  # -0.01125 m
    y_front_top = y_front_deck + RAIL_H - RAIL_TOP_R  # 1.08875 m
    y_front_mid = y_front_deck + 0.580  # 0.56875 m

    for sx in (-1.0, 1.0):
        rx = sx * RAIL_X  # EXACT -1.240 & +1.240 m!

        # 3 Bolted tubular stanchions per side with square anchor baseplates + 4 corner bolts + rail T-collars
        stanchions = [
            (PORCH_Z0 + 0.100, FTOP, RAIL_TOP_CY),
            (PORCH_Z1 - 0.040, FTOP, RAIL_TOP_CY),
            (z_front_post, y_front_deck + 0.052, y_front_top - 0.085),
        ]
        for sz_p, y_base, y_top_p in stanchions:
            # Square bolted baseplate + 4 hex anchor bolts
            add_box(bm, (rx, y_base + 0.010, sz_p), (0.115, 0.020, 0.115), ti, UV_TI_GUN)
            for bx_o in (-0.038, +0.038):
                for bz_o in (-0.038, +0.038):
                    add_hex_bolt(bm, (rx + bx_o, y_base + 0.020, sz_p + bz_o), (0.0, 1.0, 0.0), 0.008, 0.010, ti)
            # Heavy tubular dark-steel stanchion post
            add_cyl_between(bm, (rx, y_base + 0.018, sz_p), (rx, y_top_p, sz_p), 0.022, 0.020, 10, ti, UV_TI_GUN)
            # Machined rail clamp T-collars at mid & top bar heights
            mid_y_here = (y_front_mid if sz_p > 10.5 else RAIL_MID_CY)
            add_cyl_between(bm, (rx, mid_y_here - 0.028, sz_p), (rx, mid_y_here + 0.028, sz_p), 0.027, 0.027, 8, ti, UV_TI_STEEL)
            if sz_p < 10.5:
                add_cyl_between(bm, (rx, y_top_p - 0.030, sz_p), (rx, y_top_p + 0.014, sz_p), 0.027, 0.027, 8, ti, UV_TI_STEEL)

        # Continuous smooth swept TOP yellow-anodized tubular handrail (r = 0.020 m):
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
            cz_e = (z_front_post - r_bend) + math.sin(ang) * r_bend
            cy_e = (y_front_top - r_bend) + math.cos(ang) * r_bend
            top_pts.append((rx, cy_e, cz_e))
        add_swept_tube(bm, top_pts, RAIL_TOP_R, 10, yel, UV_YEL_SOLID, cap_start=False, cap_end=False)

        # Continuous smooth swept MID yellow-anodized tubular handrail (r = 0.017 m)
        mid_pts = [
            (rx, RAIL_MID_CY, PORCH_Z0),
            (rx, RAIL_MID_CY, PORCH_Z1 - 0.06),
            (rx, RAIL_MID_CY - 0.004, PORCH_Z1),
            (rx, RAIL_MID_CY - 0.015, PORCH_Z1 + 0.06),
            (rx, y_front_mid, z_front_post),
        ]
        add_swept_tube(bm, mid_pts, RAIL_MID_R, 8, yel, UV_YEL_SOLID, cap_start=False, cap_end=False)

        # Bolted circular bulkhead wall flanges where top & mid rails terminate at z = 8.66
        for ry_fl in (RAIL_TOP_CY, RAIL_MID_CY):
            add_cyl_between(bm, (rx, ry_fl, PORCH_Z0 - 0.002), (rx, ry_fl, PORCH_Z0 + 0.024), 0.048, 0.044, 10, ti, UV_TI_GUN)
            add_cyl_between(bm, (rx, ry_fl, PORCH_Z0 + 0.022), (rx, ry_fl, PORCH_Z0 + 0.045), 0.028, 0.026, 8, ti, UV_TI_STEEL)


def build_interior_vestibule(bm: bmesh.types.BMesh, bm_glass: bmesh.types.BMesh, m_idx: dict) -> None:
    """Section 5: Interior EVA Vestibule — xEMU Suit Cleats, Umbilical Ports, Bench, Decomp Console & Grab Bars."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    copv = m_idx["copv"]
    gr = m_idx["grating"]
    pl = m_idx["placards"]

    # --- 5A. INTERIOR STRUCTURAL WALL RIBS, COVE TRIM & OVERHEAD LED TROUGH HOUSING ---
    for rz in (6.44, 7.10, 7.76):
        for sx in (-1.0, 1.0):
            add_box(bm, (sx * (CH_HW - 0.024), FTOP + 1.12, rz), (0.048, 2.08, 0.068), ti, UV_TI_GUN)
        # Overhead ceiling structural rib arch across vault
        add_box(bm, (0.0, ROOF_CROWN_BOT_Y - 0.022, rz), (1.84, 0.046, 0.068), ti, UV_TI_GUN)
    # Recessed overhead light trough housing (frames AirlockController's dynamic c_tube @ y=2.51, z=7.10)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.11, ROOF_CROWN_BOT_Y - 0.026, CH_ZC), (0.026, 0.056, 1.32), ti, UV_TI_GUN)
    for sz_cap in (-1.0, 1.0):
        add_box(bm, (0.0, ROOF_CROWN_BOT_Y - 0.026, CH_ZC + sz_cap * 0.65), (0.24, 0.056, 0.032), ti, UV_TI_GUN)
    # Subtle warm-white architectural ceiling light diffuser lens inset at top of trough
    add_oriented_placard(bm, (0.0, ROOF_CROWN_BOT_Y - 0.006, CH_ZC), (0.0, -1.0, 0.0), 0.18, 1.24, pl, UV_EMI_WHITE, up_hint_g=(0.0, 0.0, 1.0))

    # --- 5B. STAINLESS CEILING GRAB HANDLES & VERTICAL DOORWAY ASSIST GRAB BARS ---
    # Twin overhead ceiling stainless EVA grab bars (x = +-0.56, y = 2.38, z = 6.38..7.82)
    for sx in (-1.0, 1.0):
        gx = sx * 0.56
        add_cyl_between(bm, (gx, FTOP + 2.19, 6.38), (gx, FTOP + 2.19, 7.82), 0.016, 0.016, 8, ti, UV_TI_STEEL)
        for gz_st in (6.44, 7.10, 7.76):
            add_cyl_between(bm, (gx, FTOP + 2.19, gz_st), (gx, ROOF_CROWN_BOT_Y - 0.01, gz_st), 0.013, 0.016, 6, ti, UV_TI_GUN)
            add_box(bm, (gx, ROOF_CROWN_BOT_Y - 0.012, gz_st), (0.068, 0.020, 0.068), ti, UV_TI_GUN)
    # 4 vertical stainless doorway assist grab handles flanking both inner & outer hatches (interior face)
    for sx in (-1.0, 1.0):
        gx = sx * 0.84
        # Outer bulkhead interior assist handles (z = 8.38)
        add_cyl_between(bm, (gx, FTOP + 1.02, OUTER_Z0 - 0.052), (gx, FTOP + 1.56, OUTER_Z0 - 0.052), 0.015, 0.015, 8, ti, UV_TI_STEEL)
        for gy_s in (1.04, 1.54):
            add_cyl_between(bm, (gx, FTOP + gy_s, OUTER_Z0 - 0.052), (gx, FTOP + gy_s, OUTER_Z0 + 0.005), 0.013, 0.016, 6, ti, UV_TI_GUN)
        # Inner East assist handle (avoiding West inner door slide path!)
        if sx > 0.0:
            add_cyl_between(bm, (gx, FTOP + 1.02, CH_Z0 + 0.11), (gx, FTOP + 1.56, CH_Z0 + 0.11), 0.015, 0.015, 8, ti, UV_TI_STEEL)
            for gy_s in (1.04, 1.54):
                add_cyl_between(bm, (gx, FTOP + gy_s, CH_Z0 + 0.055), (gx, FTOP + gy_s, CH_Z0 + 0.11), 0.013, 0.016, 6, ti, UV_TI_GUN)

    # --- 5C. WEST INTERIOR WALL: CANTILEVERED DONNING BENCH, 3x xEMU SUIT CLEATS & UMBILICAL CHARGE PORTS ---
    wx = -CH_HW  # -1.650 m
    # Cantilevered perforated aluminum EVA suit-donning bench (y = 0.63, z = 6.32..7.88)
    add_box(bm, (wx + 0.19, FTOP + 0.44, CH_ZC), (0.36, 0.044, 1.54), ti, UV_TI_GUN, bevel=0.006)
    add_box(bm, (wx + 0.19, FTOP + 0.464, CH_ZC), (0.31, 0.012, 1.48), gr, UV_GRATE_INT)
    # 3 heavy gusset wall-mount brackets & boot stowage rail underneath
    for bz in (6.46, 7.10, 7.74):
        add_box(bm, (wx + 0.15, FTOP + 0.30, bz), (0.28, 0.036, 0.042), ti, UV_TI_GUN, rot_euler_g=(0.0, 0.0, 32.0))
        add_cyl_between(bm, (wx + 0.31, FTOP + 0.02, bz), (wx + 0.31, FTOP + 0.42, bz), 0.018, 0.018, 8, ti, UV_TI_STEEL)
    add_cyl_between(bm, (wx + 0.24, FTOP + 0.10, 6.42), (wx + 0.24, FTOP + 0.10, 7.78), 0.012, 0.012, 6, ti, UV_TI_STEEL)

    # Heavy machined horizontal xEMU PLSS mounting rail (y = 1.84, z = 6.26..7.94)
    add_box(bm, (wx + 0.045, FTOP + 1.66, CH_ZC), (0.070, 0.095, 1.66), ti, UV_TI_GUN)
    add_cyl_between(bm, (wx + 0.095, FTOP + 1.66, 6.28), (wx + 0.095, FTOP + 1.66, 7.92), 0.016, 0.016, 8, ti, UV_TI_STEEL)

    # 3 Sculpted xEMU Suit Cleats + Stenciled Bay Plates + Recessed Umbilical Charge Ports & Coiled Hoses
    suit_zs = (6.54, 7.10, 7.66)
    for idx, sz_s in enumerate(suit_zs):
        # Twin sculpted suit-docking shoulder claws + padded collar cradle
        add_box(bm, (wx + 0.125, FTOP + 1.66, sz_s), (0.14, 0.072, 0.16), ti, UV_TI_HULL)
        for dz_c in (-0.068, +0.068):
            add_box(bm, (wx + 0.215, FTOP + 1.675, sz_s + dz_c), (0.11, 0.042, 0.032), ti, UV_TI_STEEL)
            add_box(bm, (wx + 0.265, FTOP + 1.705, sz_s + dz_c), (0.026, 0.068, 0.030), yel, UV_YEL_SOLID)
        # Helmet ring rest above cleat
        add_torus_ring(bm, (wx + 0.15, FTOP + 1.92, sz_s), (0.0, 1.0, 0.0), 0.095, 0.012, 12, 6, ti, UV_TI_EPDM)
        add_cyl_between(bm, (wx + 0.02, FTOP + 1.92, sz_s), (wx + 0.07, FTOP + 1.92, sz_s), 0.014, 0.014, 6, ti, UV_TI_GUN)

        # Recessed Umbilical Power / O2 / Cooling-Water Charge Port Panel (y = 1.26)
        add_box(bm, (wx + 0.038, FTOP + 1.16, sz_s), (0.064, 0.28, 0.24), ti, UV_TI_GUN)
        # 2K Stenciled bay ID plate ("xEMU SUIT 01..03 // PLSS DOCK // 28V O2 H2O") facing +X into vestibule
        add_oriented_placard(bm, (wx + 0.072, FTOP + 1.20, sz_s), (1.0, 0.0, 0.0), 0.20, 0.16, pl, UV_PL_SUIT[idx])
        # Twin machined quick-disconnect umbilical sockets (blue O2 / silver 28V)
        for dz_u, uv_u in ((-0.055, UV_TI_BRASS), (+0.055, UV_TI_STEEL)):
            add_cyl_between(bm, (wx + 0.068, FTOP + 1.06, sz_s + dz_u), (wx + 0.105, FTOP + 1.06, sz_s + dz_u), 0.022, 0.018, 8, ti, uv_u)
        # Draped flexible dark umbilical hose loop tucked neatly under charge dock
        umb_pts = sample_cubic_bezier(
            (wx + 0.10, FTOP + 1.06, sz_s - 0.055),
            (wx + 0.18, FTOP + 0.80, sz_s - 0.085),
            (wx + 0.18, FTOP + 0.78, sz_s + 0.085),
            (wx + 0.10, FTOP + 1.06, sz_s + 0.055),
            6,
        )
        add_swept_tube(bm, umb_pts, 0.013, 6, ti, UV_TI_EPDM)

    # --- 5D. EAST INTERIOR WALL: EQUALIZER PIPING, DECOMPRESSION CONTROL PANEL, GAUGES & MANUAL DUMP VALVE ---
    ex = CH_HW  # +1.650 m
    # Vertical stainless O2/N2 equalizer manifold risers (z = 6.36 & 6.52) with pipe clamps & spoked handwheels
    for idx_p, pz_pipe in enumerate((6.36, 6.52)):
        add_cyl_between(bm, (ex - 0.058, FTOP + 0.04, pz_pipe), (ex - 0.058, FTOP + 2.24, pz_pipe), 0.024, 0.024, 8, ti, UV_TI_STEEL)
        for cy_cl in (0.45, 1.15, 1.85):
            add_box(bm, (ex - 0.032, FTOP + cy_cl, pz_pipe), (0.064, 0.036, 0.066), ti, UV_TI_GUN)
        wh_mat, wh_uv = (ti, UV_TI_BRASS) if idx_p == 0 else (yel, UV_YEL_RED)
        add_spoked_handwheel(bm, (ex - 0.115, FTOP + 1.32, pz_pipe), (-1.0, 0.0, 0.0), 0.058, wh_mat, wh_uv, ti, UV_TI_STEEL, stem_len=0.052)

    # Interior Decompression Control Panel (centered at z = 7.20 matching site_builder.gd lines 2609-2636!)
    cx_p = ex - 0.038
    cz_p = CH_ZC + 0.10  # 7.20 m
    add_box(bm, (cx_p, FTOP + 1.36, cz_p), (0.076, 0.64, 0.56), ti, UV_TI_GUN, bevel=0.008)
    add_box(bm, (cx_p - 0.020, FTOP + 1.68, cz_p), (0.110, 0.024, 0.58), ti, UV_TI_HULL)
    add_oriented_placard(bm, (cx_p - 0.040, FTOP + 1.36, cz_p), (-1.0, 0.0, 0.0), 0.48, 0.58, pl, UV_PL_DECOMP)
    # Slim open-frame tactile button guard rails strictly BELOW the illuminated button pads (zero text occlusion!)
    add_box(bm, (cx_p - 0.048, FTOP + 1.075, cz_p), (0.028, 0.016, 0.48), ti, UV_TI_STEEL)
    add_box(bm, (cx_p - 0.048, FTOP + 1.180, cz_p), (0.024, 0.165, 0.014), ti, UV_TI_GUN)

    # Twin Interior Analog Chamber Pressure Gauges (101 kPa HAB & 0.7 kPa EVA) next to console at z = 6.76
    add_pressure_gauge_3d(bm, bm_glass, (ex - 0.052, FTOP + 1.62, 6.76), (-1.0, 0.0, 0.0), 0.068, 0.044, m_idx, UV_GAUGE_HAB)
    add_pressure_gauge_3d(bm, bm_glass, (ex - 0.052, FTOP + 1.42, 6.76), (-1.0, 0.0, 0.0), 0.068, 0.044, m_idx, UV_GAUGE_EVA)

    # Emergency Manual Equalize Dump-Valve T-Handle & Red Placard (z = 7.76)
    add_box(bm, (ex - 0.036, FTOP + 1.36, 7.78), (0.068, 0.34, 0.26), ti, UV_TI_GUN)
    add_oriented_placard(bm, (ex - 0.072, FTOP + 1.44, 7.78), (-1.0, 0.0, 0.0), 0.22, 0.14, pl, UV_PL_MANUAL)
    add_cyl_between(bm, (ex - 0.060, FTOP + 1.28, 7.78), (ex - 0.135, FTOP + 1.28, 7.78), 0.012, 0.012, 6, ti, UV_TI_STEEL)
    add_cyl_between(bm, (ex - 0.135, FTOP + 1.28, 7.70), (ex - 0.135, FTOP + 1.28, 7.86), 0.016, 0.016, 8, yel, UV_YEL_RED)


def build_sliding_pressure_hatch(
    bm_door: bmesh.types.BMesh,
    bm_glass: bmesh.types.BMesh,
    m_idx: dict,
    is_outer: bool,
) -> None:
    """Section 6: Detailed Sliding Pressure Hatch Leaf (centered at local (0,0,0), exact 1.44 x 2.14 x 0.09 m)."""
    ti = m_idx["titanium"]
    yel = m_idx["yellow"]
    pl = m_idx["placards"]

    w, h, t = HATCH_W, HATCH_H, HATCH_T  # 1.44, 2.14, 0.09
    win_w, win_h, win_y = WIN_W, WIN_H, WIN_Y  # 0.48, 0.34, +0.44

    bot_h = (h * 0.5 + win_y) - win_h * 0.5  # 1.34 m
    top_h = (h * 0.5 - win_y) - win_h * 0.5  # 0.46 m
    side_w = (w - win_w) * 0.5  # 0.48 m

    # 4 Solid Chamfered Aerospace Titanium Door Panels leaving REAL see-through porthole cutout!
    bot_uv = UV_TI_DUST if is_outer else UV_TI_HULL
    # Lower panel split so exterior lower kick zone has subtle Martian ochre dust weathering!
    add_box(bm_door, (0.0, -h * 0.5 + 0.24, 0.0), (w, 0.48, t), ti, bot_uv, bevel=0.008)
    add_box(bm_door, (0.0, -h * 0.5 + 0.48 + (bot_h - 0.48) * 0.5, 0.0), (w, bot_h - 0.48, t), ti, UV_TI_HULL, bevel=0.008)
    add_box(bm_door, (0.0, h * 0.5 - top_h * 0.5, 0.0), (w, top_h, t), ti, UV_TI_HULL, bevel=0.008)
    for sx in (-1.0, 1.0):
        add_box(bm_door, (sx * (win_w * 0.5 + side_w * 0.5), win_y, 0.0), (side_w, win_h, t), ti, UV_TI_HULL, bevel=0.008)

    # Perimeter EPDM inflatable pressure seal gasket around all 4 edges of hatch leaf
    add_box(bm_door, (0.0, h * 0.5 + 0.003, 0.0), (w + 0.012, 0.012, t * 0.72), ti, UV_TI_EPDM)
    add_box(bm_door, (0.0, -h * 0.5 - 0.003, 0.0), (w + 0.012, 0.012, t * 0.72), ti, UV_TI_EPDM)
    for sx in (-1.0, 1.0):
        add_box(bm_door, (sx * (w * 0.5 + 0.003), 0.0, 0.0), (0.012, h, t * 0.72), ti, UV_TI_EPDM)

    # Separate Borosilicate Double-Pane Armored Viewport Glass (placed in bm_glass -> cast_shadow = OFF!)
    add_box(bm_glass, (0.0, win_y, 0.0), (win_w - 0.012, win_h - 0.012, 0.020), m_idx["glass"], (0.1, 0.1, 0.9, 0.9))

    # Both faces: Chamfered porthole frames w/ hex bolts, recessed stiffeners, locking dogs, grab bars, kickplates & stencils
    for face in (-1.0, 1.0):
        fz = face * (t * 0.5)
        # Heavy bolted porthole viewport bezel (4-sided + corner bolts)
        bz = fz + face * 0.010
        add_box(bm_door, (0.0, win_y + win_h * 0.5 + 0.024, bz), (win_w + 0.105, 0.048, 0.024), ti, UV_TI_GUN)
        add_box(bm_door, (0.0, win_y - win_h * 0.5 - 0.024, bz), (win_w + 0.105, 0.048, 0.024), ti, UV_TI_GUN)
        for sx in (-1.0, 1.0):
            add_box(bm_door, (sx * (win_w * 0.5 + 0.024), win_y, bz), (0.048, win_h + 0.016, 0.024), ti, UV_TI_GUN)
        # 8 hex fasteners around porthole bezel per face
        for bxp in (-0.23, 0.0, +0.23):
            for byp in (win_y + win_h * 0.5 + 0.024, win_y - win_h * 0.5 - 0.024):
                add_hex_bolt(bm_door, (bxp, byp, bz + face * 0.012), (0.0, 0.0, face), 0.009, 0.008, ti)
        for bxp in (-0.264, +0.264):
            add_hex_bolt(bm_door, (bxp, win_y, bz + face * 0.012), (0.0, 0.0, face), 0.009, 0.008, ti)

        # Horizontal pressed structural stiffener ribs
        add_box(bm_door, (0.0, 0.04, fz + face * 0.008), (w - 0.16, 0.056, 0.018), ti, UV_TI_GUN)
        add_box(bm_door, (0.0, -0.58, fz + face * 0.008), (w - 0.16, 0.048, 0.016), ti, UV_TI_GUN)
        # Lower hazard chevron kickplate
        add_box(bm_door, (0.0, -h * 0.5 + 0.19, fz + face * 0.007), (w - 0.10, 0.082, 0.014), yel, UV_YEL_HAZ)

        # Geared mechanical dogging gearbox + vertical stainless latch rod + 4 articulated perimeter locking dogs!
        add_box(bm_door, (0.46, -0.04, fz + face * 0.014), (0.125, 0.28, 0.028), ti, UV_TI_GUN, bevel=0.005)
        add_cyl_between(bm_door, (0.56, -0.84, fz + face * 0.014), (0.56, +0.84, fz + face * 0.014), 0.011, 0.011, 6, ti, UV_TI_STEEL)
        # 4 Mechanical Locking Dog Cam-Clamps along strike edge (+X) and guide edge (-X)
        for dy_dog in (-0.72, +0.72):
            add_box(bm_door, (0.61, dy_dog, fz + face * 0.014), (0.14, 0.068, 0.026), ti, UV_TI_STEEL)
            add_cyl_between(bm_door, (0.56, dy_dog, fz), (0.56, dy_dog, fz + face * 0.032), 0.018, 0.018, 6, ti, UV_TI_BRASS)
            add_box(bm_door, (-0.61, dy_dog, fz + face * 0.012), (0.11, 0.064, 0.022), ti, UV_TI_GUN)

        # Sculpted Stainless Tubular Pull/Grab Bar on strike side (+X) — exact <= 78 mm half-depth clears SHELL_N & pockets!
        bar_z = fz + face * 0.022
        add_cyl_between(bm_door, (0.45, -0.24, bar_z), (0.45, +0.16, bar_z), 0.011, 0.011, 8, ti, UV_TI_STEEL)
        for hy_b in (-0.22, +0.14):
            add_cyl_between(bm_door, (0.45, hy_b, fz + face * 0.008), (0.45, hy_b, bar_z), 0.010, 0.011, 6, ti, UV_TI_GUN)

        # Crisp 2K Stenciled Door Placard centered below porthole window
        uv_door_pl = UV_PL_DOOR_OUT if (is_outer and face > 0.0) else UV_PL_DOOR_IN
        add_oriented_placard(bm_door, (-0.06, -0.24, fz + face * 0.004), (0.0, 0.0, face), 0.56, 0.22, pl, uv_door_pl)


# ---------------------------------------------------------------------------
# MAIN BUILD, VERIFICATION & GLB EXPORT
# ---------------------------------------------------------------------------
def build_hab_eva_airlock_01() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = generate_all_2k_pbr_textures()
    mat_list, m_idx = create_materials(tex_suite)

    root_empty = make_empty("HabEvaAirlock_Root", None, (0.0, 0.0, 0.0))

    # Static architectural & mechanical meshes
    bm_static = bmesh.new()
    bm_static_glass = bmesh.new()
    bm_outer_beacon = bmesh.new()
    bm_inner_beacon = bmesh.new()

    print("[GEO] Building Titanium Pressure Shell, Bulkheads, Door Pockets & Vaulted Roof...")
    build_pressure_shell_and_roof(bm_static, m_idx)

    print("[GEO] Building East N2/O2 COPV Rack, Braided Flex Hoses, Valves & Analog Gauges...")
    build_side_copv_rack_and_plumbing(bm_static, bm_static_glass, m_idx)

    print("[GEO] Building Hooded Status Beacon, Flood Sconce, Backlit Keypad & 2K Placards...")
    build_exterior_controls_beacon_and_placards(bm_static, bm_outer_beacon, bm_inner_beacon, m_idx)

    print("[GEO] Building Perforated Anti-Slip Porch, Boot-Scraper Grate, Ramp & Exact Tubular Handrails...")
    build_ramp_porch_and_handrails(bm_static, m_idx)

    print("[GEO] Building Interior EVA Vestibule (Dust Grating, xEMU Suit Cleats, Umbilicals & Decomp Panel)...")
    build_interior_vestibule(bm_static, bm_static_glass, m_idx)

    finalize_mesh_obj("Airlock_Shell_Static", bm_static, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("Airlock_GaugeGlass", bm_static_glass, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("OuterStatusBeacon", bm_outer_beacon, mat_list, root_empty, OUTER_BEACON_POS)
    finalize_mesh_obj("InnerStatusBeacon", bm_inner_beacon, mat_list, root_empty, INNER_BEACON_POS)

    # Matching detailed Sliding Pressure Hatches (pivoted at EXACT site_builder.gd closed positions!)
    print("[GEO] Building InnerDoorLeaf & OuterDoorLeaf Sliding Pressure Hatches w/ Porthole Glass...")
    bm_in_door = bmesh.new()
    bm_in_glass = bmesh.new()
    build_sliding_pressure_hatch(bm_in_door, bm_in_glass, m_idx, is_outer=False)
    inner_door_obj = finalize_mesh_obj("InnerDoorLeaf", bm_in_door, mat_list, root_empty, INNER_DOOR_POS)
    finalize_mesh_obj("InnerDoorGlass", bm_in_glass, mat_list, inner_door_obj, (0.0, 0.0, 0.0))

    bm_out_door = bmesh.new()
    bm_out_glass = bmesh.new()
    build_sliding_pressure_hatch(bm_out_door, bm_out_glass, m_idx, is_outer=True)
    outer_door_obj = finalize_mesh_obj("OuterDoorLeaf", bm_out_door, mat_list, root_empty, OUTER_DOOR_POS)
    finalize_mesh_obj("OuterDoorGlass", bm_out_glass, mat_list, outer_door_obj, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # VERIFY TRIANGLE BUDGET, MATERIALS, TANGENTS & EXACT GODOT AABB MANIFEST
    # -----------------------------------------------------------------------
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
        # Prune unused material slots per mesh so every subnode is clean in Godot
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
        "glb_filename": "hab_eva_airlock_01.glb",
        "display_name": "Pressurized Habitat EVA Airlock Module (Shared H1..H6)",
        "coordinate_origin": "Matches site_builder.gd H2_Living / AirlockStatic origin (0,0,0) directly; zero placement offset needed.",
        "total_tris": total_tris,
        "tri_budget": [14000, 22000],
        "tri_budget_pass": 14000 <= total_tris <= 22000,
        "material_count": len(used_mats),
        "material_budget_max": 6,
        "materials": sorted(used_mats),
        "overall_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "site_builder_alignment": {
            "hab_north_lavacrete_wall_z": [WALL_IN_Z, WALL_OUT_Z],
            "floor_top_y": FTOP,
            "mars_grade_y": GRADE_Y,
            "inner_clear_opening_godot": {"min": [-0.70, FTOP, WALL_IN_Z], "max": [+0.70, FTOP + CLEAR_H, WALL_OUT_Z]},
            "outer_clear_opening_godot": {"min": [-0.70, FTOP, OUTER_Z0], "max": [+0.70, FTOP + CLEAR_H, OUTER_Z1]},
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

    print("=" * 80)
    print(f"[HAB-EVA-AIRLOCK-01] TOTAL TRIS     : {total_tris:,} (target 14,000 - 22,000)")
    print(f"[HAB-EVA-AIRLOCK-01] MATERIALS      : {len(used_mats)} (budget <= 6): {sorted(used_mats)}")
    print(f"[HAB-EVA-AIRLOCK-01] OVERALL BOUNDS : min={manifest['overall_bounds_godot']['min']} max={manifest['overall_bounds_godot']['max']}")
    for sname, sinfo in subnode_stats.items():
        print(f"   - {sname:22s}: {sinfo['tris']:6,d} tris | pivot={sinfo['local_pivot_godot']} | min={sinfo['aabb_min_godot']} max={sinfo['aabb_max_godot']}")
    print("=" * 80)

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
    print(f"[HAB-EVA-AIRLOCK-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_hab_eva_airlock_01()
