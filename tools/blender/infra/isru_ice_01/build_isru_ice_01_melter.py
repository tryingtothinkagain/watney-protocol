r"""
ISRU-ICE-01 — Permafrost Ice Melter & Slurry Processor (Watney Protocol D-035 Hero Infra Asset)
100% Pure Procedural Blender 5.3.1 bpy + NumPy 2K PBR + Embedded Windows GDI+ Vector Typography.
ZERO AI image generation. ZERO repository edits (strictly isolated in scratch\isru_ice_01_hero\).

EXACT ENGINEERING & DIMENSIONAL CONTRACT (Godot 4.8 Forward+, glTF export_yup=True):
  - Origin: Centered at (0, 0, 0), strictly floor-flush y_min = 0.0000 m on Mars grade!
  - Overall Bounds: X in [-4.80, +4.80] (9.60 m E-W) x Z in [-3.20, +3.20] (6.40 m N-S) x Y in [0.00, 3.85] (3.85 m H)
  - Triangle Budget: 14,000 - 22,000 tris (triangulated with MikkTSpace tangents)
  - Material Budget: <= 6 packed 2K PBR materials (matching GlbAssetCache compression budget)
  - Coordinate Mapping: Godot (gx, gy, gz) [+X East, +Y Up, +Z North] <-> Blender (bx, by, bz) = (gx, -gz, gy)

FUNCTIONAL SUBSYSTEMS:
  1. Heavy Modular Ti-6Al-4V / Structural Steel Skid (9.6 x 6.4 m):
     - Full W-flange I-beam chassis, 4 corner telescoping leveling jacks w/ wide Martian sand-pads at y = 0.0000 m
     - Safety-yellow perimeter catwalk handrails on South/North service lanes, grated access steps, lifting lugs
  2. East Grizzly Feed Hopper & 200 mbar Double-Flap Pressure Airlock (x in [+2.35, +4.78], facing East +X):
     - Slanted AR400 hardened-steel 3.4 x 2.4 m dump hopper (rim y = 1.15 m clearing CON-HAUL-01 52-deg dump lip!)
     - Heavy 100 mm steel grizzly cobble-bar grate dusted with Martian regolith/frost + permafrost fill bed
     - Yellow-black chevron dump guide bumpers & wheel-stops + motorized dual-flap elastomeric pressure lock housing
  3. Syltherm-XLT Jacketed Rotary Melt Auger Drum (dia 1.35 m x 4.40 m, x in [-2.20, +2.20], y = 1.85 m):
     - Quilted crinkled Gold Kapton MLI + Pyrogel aerogel blanket w/ 6 stainless retention straps & turnbuckles
     - Heavy cast trunnion drive rings + twin roller cradles, harmonic-drive electric gearmotor on East end
     - Bolted pressure inspection hatches + overhead pipe bridge + West-facing FSP-3 Syltherm-XLT supply/return
       pipe flanges (orange supply / blue return w/ crimson-red & brass isolation handwheels at x = -4.75, z = 0.0)
  4. Gravity Settling Sump, Dual Hydrocyclone Separator Tower & Dewatering Screen (x in [-4.45, -2.10]):
     - Baffled settling tank + slurry recirculation pump + twin conical stainless/dark-steel hydrocyclones
     - Inclined vibrating 50 um dewatering screen deck w/ coil isolation springs & eccentric exciter motors
     - Insulated vertical vapor-recovery condenser stack w/ radial cooling fins (exact top nozzle y_top = 3.8500 m!)
     - North-facing Dry Tailings Rotary Airlock Discharge Chute (z = +3.150 m toward Tailings Pad!)
  5. South-Facing Meltwater Manifold & Backlit SCADA Telemetry Cabinet (z = -3.150 m):
     - Duplex 50 um stainless filter canisters + insulated 50 mm meltwater outlet flange pointing South (-Z)
     - 4x legible analog Bourdon gauges (200 mbar STEAM LOCK, 155 C SYLTHERM IN, 85 C RETURN, 50 um FILTRATE)
       under dedicated ISRU_GaugeGlass (cast_shadow = OFF)
     - Crisp 2K GDI+ backlit SCADA display & aerospace stenciling:
       ISRU-ICE-01 // PERMAFROST MELTER | 65 kWth FSP-3 CO-GEN · SYLTHERM-XLT |
       200 mbar CLOSED VAPOR LOCK | CAUTION HOT THERMAL FLUID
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
# OUTPUT PATHS (Strictly isolated inside scratch\isru_ice_01_hero\)
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\isru_ice_01_hero"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "isru_ice_01_melter.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
REPO_TERRAIN_PBR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\terrain\pbr"

os.makedirs(TEX_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# KEY ENGINEERING CONSTANTS & EXACT SOCKET COORDINATES (Godot Y-up, meters)
# ---------------------------------------------------------------------------
DECK_Y = 0.560            # Top surface of skid grating deck
SKID_X0, SKID_X1 = -4.52, +4.52
SKID_Z0, SKID_Z1 = -2.54, +2.54

DRUM_X0, DRUM_X1 = -2.20, +2.20
DRUM_Y = 1.850
DRUM_R = 0.675            # Diameter = 1.350 m exact

HOPPER_RIM_Y = 1.150      # Clears CON-HAUL-01 52-deg rear dump lip!
HOPPER_X0, HOPPER_X1 = +2.40, +4.70
HOPPER_Z0, HOPPER_Z1 = -1.70, +1.70

# Exact interface sockets (recorded in pivot_manifest.json!)
SOCKET_SYLTHERM_SUPPLY_W = (-4.750, 0.540, -0.220)   # Orange 155 C Supply IN from FSP-3
SOCKET_SYLTHERM_RETURN_W = (-4.750, 0.540, +0.220)   # Blue 85 C Return OUT to FSP-3
SOCKET_SYLTHERM_MID_W    = (-4.750, 0.540, 0.000)    # Centerline of West FSP-3 thermal header
SOCKET_MELTWATER_OUT_S   = (-2.180, 0.640, -3.150)   # South 50 mm insulated filtrate flange -> 2x25 m3 Bladders
SOCKET_TAILINGS_CHUTE_N  = (-3.150, 0.920, +3.150)   # North Dry Tailings discharge lip -> Tailings Pad
SOCKET_STEAM_VENT_TOP    = (-3.960, 3.850, -1.660)   # Exact y_top = 3.8500 m vapor condenser vent nozzle!
SOCKET_STATUS_BEACON     = (-3.960, 3.680, -1.220)   # Side-mounted status beacon (strictly below 3.85 m vent!)
SOCKET_HOPPER_TARGET_E   = (+3.650, 1.150, 0.000)    # Center of East Grizzly dump apron opening


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    return Euler((math.radians(pitch_x_deg), math.radians(-roll_z_deg), math.radians(yaw_y_deg)), "YXZ")


def px_to_uv(px0: float, py0: float, px1: float, py1: float, res: float = 2048.0) -> tuple[float, float, float, float]:
    """Converts GDI+ top-down pixel rect (px0,py0)-(px1,py1) into Blender bottom-up UV rect (u0,v0,u1,v1)."""
    return (px0 / res, 1.0 - py1 / res, px1 / res, 1.0 - py0 / res)


# ---------------------------------------------------------------------------
# EMBEDDED WINDOWS GDI+ 2K VECTOR STENCIL / SCADA / BOURDON GAUGE GENERATOR
#   100% Pure Procedural System.Drawing Vector Graphics — ZERO AI!
# ---------------------------------------------------------------------------
GDI_PS1_SCRIPT = r'''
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

function Draw-RivetRow($g, [float]$x0, [float]$y0, [float]$w, [float]$h, [float]$inset, [float]$rad) {
    $brS = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 195, 200, 206))
    $pD  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 42, 46, 52), 2.5)
    $rxList = @(($x0 + $inset), ($x0 + $w - $inset), ($x0 + $inset), ($x0 + $w - $inset))
    $ryList = @(($y0 + $inset), ($y0 + $inset), ($y0 + $h - $inset), ($y0 + $h - $inset))
    for ($ri = 0; $ri -lt 4; $ri++) {
        $px = [float]$rxList[$ri]
        $py = [float]$ryList[$ri]
        $g.FillEllipse($brS, [float]($px - $rad), [float]($py - $rad), [float]($rad * 2), [float]($rad * 2))
        $g.DrawEllipse($pD,  [float]($px - $rad), [float]($py - $rad), [float]($rad * 2), [float]($rad * 2))
    }
    $brS.Dispose(); $pD.Dispose()
}

function Draw-BourdonGauge(
    $g, $gEmi,
    [float]$cx, [float]$cy, [float]$R,
    [string]$titleLine1, [string]$titleLine2, [string]$unitStr, [string]$readoutTag,
    [float]$minVal, [float]$maxVal, [float]$needleVal,
    [float]$arc1Start, [float]$arc1End, $arc1Col,
    [float]$arc2Start, [float]$arc2End, $arc2Col,
    [int]$majorTicks, [int]$minorPerMajor
) {
    # Crisp aerospace instrument dial face (warm anti-glare ivory so ACES never blooms out fine ticks!)
    $brRim = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 25, 30))
    $brFace = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 220, 215, 202))
    $brInner = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 206, 201, 188))
    $g.FillEllipse($brRim, $cx - $R, $cy - $R, $R * 2, $R * 2)
    $g.FillEllipse($brFace, $cx - $R * 0.93, $cy - $R * 0.93, $R * 1.86, $R * 1.86)
    $g.FillEllipse($brInner, $cx - $R * 0.56, $cy - $R * 0.56, $R * 1.12, $R * 1.12)

    # Subtle dial backlight ring on emissive map (gentle cyan-white halo, zero bloom!)
    $pEmi = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 38, 54, 62), [float]($R * 0.065))
    $gEmi.DrawEllipse($pEmi, $cx - $R * 0.87, $cy - $R * 0.87, $R * 1.74, $R * 1.74)
    $pEmi.Dispose()

    # Sweep angle convention: 270 deg span from 135 deg (bottom-left) clockwise to 405 deg (bottom-right)
    $startDeg = 135.0
    $spanDeg  = 270.0
    $arcR = $R * 0.77
    $arcRect = New-Object System.Drawing.RectangleF ([float]($cx - $arcR)), ([float]($cy - $arcR)), ([float]($arcR * 2)), ([float]($arcR * 2))

    if ($arc1End -gt $arc1Start) {
        $a0 = $startDeg + (($arc1Start - $minVal) / ($maxVal - $minVal)) * $spanDeg
        $sw = (($arc1End - $arc1Start) / ($maxVal - $minVal)) * $spanDeg
        $p1 = New-Object System.Drawing.Pen($arc1Col, [float]($R * 0.095))
        $g.DrawArc($p1, $arcRect, [float]$a0, [float]$sw)
        $p1.Dispose()
    }
    if ($arc2End -gt $arc2Start) {
        $a0 = $startDeg + (($arc2Start - $minVal) / ($maxVal - $minVal)) * $spanDeg
        $sw = (($arc2End - $arc2Start) / ($maxVal - $minVal)) * $spanDeg
        $p2 = New-Object System.Drawing.Pen($arc2Col, [float]($R * 0.095))
        $g.DrawArc($p2, $arcRect, [float]$a0, [float]$sw)
        $p2.Dispose()
    }

    # Outer graduated scale circle
    $pScale = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 32, 36, 42), 3.0)
    $g.DrawEllipse($pScale, $cx - $R * 0.83, $cy - $R * 0.83, $R * 1.66, $R * 1.66)

    # Major & Minor Ticks + Crisp Numbers
    $totalMinor = $majorTicks * $minorPerMajor
    $pMaj = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 14, 17, 22), 6.5)
    $pMin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 42, 46, 52), 3.2)
    $colInk = [System.Drawing.Color]::FromArgb(255, 14, 17, 22)

    for ($i = 0; $i -le $totalMinor; $i++) {
        $frac = $i / [float]$totalMinor
        $angDeg = $startDeg + $frac * $spanDeg
        $angRad = $angDeg * [math]::PI / 180.0
        $ca = [math]::Cos($angRad)
        $sa = [math]::Sin($angRad)
        $isMaj = (($i % $minorPerMajor) -eq 0)
        $rOut = $R * 0.83
        $rIn  = if ($isMaj) { $R * 0.66 } else { $R * 0.74 }
        $penT = if ($isMaj) { $pMaj } else { $pMin }
        $g.DrawLine($penT, [float]($cx + $ca * $rIn), [float]($cy + $sa * $rIn), [float]($cx + $ca * $rOut), [float]($cy + $sa * $rOut))

        if ($isMaj) {
            $valNum = [math]::Round($minVal + $frac * ($maxVal - $minVal))
            $rLbl = $R * 0.545
            $lx = $cx + $ca * $rLbl
            $ly = $cy + $sa * $rLbl
            Draw-Text $g ("$valNum") "Segoe UI" ($R * 0.130) ([System.Drawing.FontStyle]::Bold) $colInk $lx $ly "Center"
        }
    }

    # Crisp Non-Overlapping Unit & Dial Identification (bold contrast for 1080p macro legibility!)
    Draw-Text $g $unitStr    "Consolas" ($R * 0.120) ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 28, 34, 42)) $cx ($cy - $R * 0.27) "Center"
    Draw-Text $g $titleLine1 "Segoe UI" ($R * 0.140) ([System.Drawing.FontStyle]::Bold) $colInk $cx ($cy + $R * 0.24) "Center"
    Draw-Text $g $titleLine2 "Segoe UI" ($R * 0.115) ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 32, 38, 46)) $cx ($cy + $R * 0.385) "Center"

    # Bold high-contrast nominal readout pill at bottom of dial
    $pillW = $R * 1.08
    $pillH = $R * 0.235
    $brPill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 16, 20, 26))
    $g.FillRectangle($brPill, [float]($cx - $pillW * 0.5), [float]($cy + $R * 0.50), [float]$pillW, [float]$pillH)
    Draw-Text $g $readoutTag "Consolas" ($R * 0.126) ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 255, 210, 68)) $cx ($cy + $R * 0.618) "Center"

    # Crimson Bourdon Needle + Counterweight + Brass Center Boss
    $nFrac = [math]::Min([math]::Max(($needleVal - $minVal) / ($maxVal - $minVal), 0.0), 1.0)
    $nRad = ($startDeg + $nFrac * $spanDeg) * [math]::PI / 180.0
    $nc = [math]::Cos($nRad); $ns = [math]::Sin($nRad)
    $px = -$ns; $py = $nc

    $tipX = $cx + $nc * ($R * 0.77); $tipY = $cy + $ns * ($R * 0.77)
    $tailX = $cx - $nc * ($R * 0.22); $tailY = $cy - $ns * ($R * 0.22)
    $wBase = $R * 0.048
    $nPts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF ([float]$tipX), ([float]$tipY)),
        (New-Object System.Drawing.PointF ([float]($cx + $px * $wBase)), ([float]($cy + $py * $wBase))),
        (New-Object System.Drawing.PointF ([float]$tailX), ([float]$tailY)),
        (New-Object System.Drawing.PointF ([float]($cx - $px * $wBase)), ([float]($cy - $py * $wBase)))
    )
    $brNeedle = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 208, 34, 28))
    $brCap    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 34, 38, 44))
    $brBoss   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 205, 168, 86))
    $g.FillPolygon($brNeedle, $nPts)
    $g.FillEllipse($brCap,  $cx - $R * 0.095, $cy - $R * 0.095, $R * 0.19, $R * 0.19)
    $g.FillEllipse($brBoss, $cx - $R * 0.045, $cy - $R * 0.045, $R * 0.09, $R * 0.09)

    $brRim.Dispose(); $brFace.Dispose(); $brInner.Dispose(); $pScale.Dispose()
    $pMaj.Dispose(); $pMin.Dispose(); $brPill.Dispose(); $brNeedle.Dispose(); $brCap.Dispose(); $brBoss.Dispose()
}

# ===========================================================================
# 1. SCADA / PLACARDS / 4x BOURDON GAUGES 2K ATLAS (Albedo + Emissive)
# ===========================================================================
$cAlb = New-Canvas 2048 2048 255 28 31 36
$cEmi = New-Canvas 2048 2048 255 0 0 0
$g = $cAlb.g
$ge = $cEmi.g

$colYel   = [System.Drawing.Color]::FromArgb(255, 232, 166, 36)
$colOchre = [System.Drawing.Color]::FromArgb(255, 224, 146, 26)
$colBlk   = [System.Drawing.Color]::FromArgb(255, 20, 23, 27)
$colWht   = [System.Drawing.Color]::FromArgb(255, 240, 238, 230)
$colRed   = [System.Drawing.Color]::FromArgb(255, 204, 42, 34)
$colOrg   = [System.Drawing.Color]::FromArgb(255, 228, 96, 28)
$colBlu   = [System.Drawing.Color]::FromArgb(255, 42, 132, 198)
$colGrn   = [System.Drawing.Color]::FromArgb(255, 44, 186, 94)
$colCyan  = [System.Drawing.Color]::FromArgb(255, 72, 224, 214)

$DEG  = [string][char]0x00B0
$MU   = [string][char]0x00B5
$DOT  = [string][char]0x00B7
$SUP3 = [string][char]0x00B3
$MUL  = [string][char]0x00D7

# ---------------------------------------------------------------------------
# REGION A [px 20, 20 .. 2028, 410]: HERO PLANT NAMEPLATE BANNER
# ---------------------------------------------------------------------------
$brO = New-Object System.Drawing.SolidBrush($colOchre)
$brK = New-Object System.Drawing.SolidBrush($colBlk)
$pK6 = New-Object System.Drawing.Pen($colBlk, 8.0)
$pK3 = New-Object System.Drawing.Pen($colBlk, 4.0)

$g.FillRectangle($brO, 20, 20, 2008, 390)
$g.DrawRectangle($pK6, 32, 32, 1984, 366)
Draw-HazardBand $g 36 36 1976 34 $colYel $colBlk 28
Draw-HazardBand $g 36 360 1976 34 $colYel $colBlk 28
$g.DrawLine($pK3, 72, 222, 1976, 222)
$g.DrawLine($pK3, 72, 294, 1976, 294)

Draw-Text $g "ISRU-ICE-01 // PERMAFROST MELTER" "Segoe UI" 92 ([System.Drawing.FontStyle]::Bold) $colBlk 1024 142 "Center"
Draw-Text $g ("65 kWth FSP-3 CO-GEN  $DOT  SYLTHERM-XLT") "Consolas" 46 ([System.Drawing.FontStyle]::Bold) $colBlk 1024 258 "Center"
Draw-Text $g ("200 mbar CLOSED VAPOR LOCK  $DOT  50 ${MU}m FILTRATE RECOVERY  $DOT  ARCADIA PLANITIA") "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) $colBlk 1024 328 "Center"
Draw-RivetRow $g 20 20 2008 390 22 9

# ---------------------------------------------------------------------------
# REGION B [px 20, 430 .. 1010, 740]: CAUTION HOT THERMAL FLUID PLACARD
# ---------------------------------------------------------------------------
$g.FillRectangle($brK, 20, 430, 990, 310)
Draw-HazardBand $g 28 438 974 44 $colYel $colBlk 26
Draw-HazardBand $g 28 688 974 44 $colYel $colBlk 26
$brWarn = New-Object System.Drawing.SolidBrush($colRed)
$g.FillRectangle($brWarn, 44, 492, 942, 72)
Draw-Text $g "CAUTION HOT THERMAL FLUID" "Segoe UI" 50 ([System.Drawing.FontStyle]::Bold) $colWht 515 528 "Center"
Draw-Text $g ("155 ${DEG}C SYLTHERM-XLT SUPPLY (ORANGE)  /  85 ${DEG}C RETURN (BLUE)") "Consolas" 26 ([System.Drawing.FontStyle]::Bold) $colYel 515 602 "Center"
Draw-Text $g ("65 kWth FSP-3 NUCLEAR CO-GEN LOOP  $DOT  ISOLATE VALVES BEFORE EVA") "Segoe UI" 25 ([System.Drawing.FontStyle]::Bold) $colWht 515 650 "Center"
Draw-RivetRow $g 20 430 990 310 20 8
$brWarn.Dispose()

# ---------------------------------------------------------------------------
# REGION C [px 1030, 430 .. 2028, 740]: EAST HOPPER & VAPOR LOCK PLACARD
# ---------------------------------------------------------------------------
$g.FillRectangle($brK, 1030, 430, 998, 310)
Draw-HazardBand $g 1038 438 982 40 $colYel $colBlk 26
$pY4 = New-Object System.Drawing.Pen($colYel, 5.0)
$g.DrawRectangle($pY4, 1044, 490, 970, 236)
Draw-Text $g "200 mbar CLOSED VAPOR LOCK" "Segoe UI" 52 ([System.Drawing.FontStyle]::Bold) $colYel 1529 544 "Center"
Draw-Text $g ("EAST GRIZZLY HOPPER  $DOT  CON-HAUL-01 FEED APRON") "Consolas" 30 ([System.Drawing.FontStyle]::Bold) $colWht 1529 612 "Center"
Draw-Text $g ("MAX 100 mm COBBLE GRATE  $DOT  DUAL-FLAP PRESSURE SEAL") "Segoe UI" 27 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 195, 202, 210)) 1529 668 "Center"
Draw-RivetRow $g 1030 430 998 310 20 8
$pY4.Dispose()

# ---------------------------------------------------------------------------
# REGION D [px 20, 760 .. 1010, 1480]: BACKLIT SCADA TELEMETRY SCREEN (EMISSIVE!)
# ---------------------------------------------------------------------------
$sx0 = 20; $sy0 = 760; $sw = 990; $sh = 720
$brScadaBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 10, 18, 24))
$brScadaEmi = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 8, 16, 22))
$g.FillRectangle($brScadaBg, $sx0, $sy0, $sw, $sh)
$ge.FillRectangle($brScadaEmi, $sx0 + 10, $sy0 + 10, $sw - 20, $sh - 20)

# Draw SCADA HMI identically onto BOTH Albedo and Emissive so it glows crisply in Godot ACES!
foreach ($ctx in @($g, $ge)) {
    $pFrame = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 46, 152, 168), 4.0)
    $pGrid  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 22, 54, 68), 2.0)
    $brHdr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 18, 48, 62))
    $brCard = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 14, 28, 38))
    $brBarG = New-Object System.Drawing.SolidBrush($colGrn)
    $brBarO = New-Object System.Drawing.SolidBrush($colOrg)
    $brBarB = New-Object System.Drawing.SolidBrush($colBlu)
    $brBarC = New-Object System.Drawing.SolidBrush($colCyan)

    $ctx.DrawRectangle($pFrame, $sx0 + 14, $sy0 + 14, $sw - 28, $sh - 28)
    $ctx.FillRectangle($brHdr, $sx0 + 18, $sy0 + 18, $sw - 36, 72)
    Draw-Text $ctx "ISRU-ICE-01 // SCADA TELEMETRY" "Consolas" 38 ([System.Drawing.FontStyle]::Bold) $colCyan ($sx0 + 36) ($sy0 + 54) "Left"
    # Live NOMINAL status badge
    $ctx.FillRectangle($brBarG, $sx0 + 760, $sy0 + 32, 198, 44)
    Draw-Text $ctx ("ONLINE $DOT NOMINAL") "Consolas" 21 ([System.Drawing.FontStyle]::Bold) $colBlk ($sx0 + 859) ($sy0 + 54) "Center"

    # Left Column: 4 Key Process Parameter Cards
    $cTitles = @("STEAM VAPOR LOCK", "FSP-3 SYLTHERM IN", "SYLTHERM RETURN", "50 ${MU}m FILTRATE")
    $cVals   = @("200.4 mbar", "155.2 ${DEG}C", "85.1 ${DEG}C", "428 L/hr")
    $cSubs   = @("DUAL-FLAP SEALED", "65.0 kWth CO-GEN", "dT = 70.1 K OK", "TO SURGE BLADDERS")
    $cFracs  = @(0.72, 0.84, 0.54, 0.78)
    $cBrs    = @($brBarG, $brBarO, $brBarB, $brBarC)
    for ($ci = 0; $ci -lt 4; $ci++) {
        $cy0 = $sy0 + 108 + $ci * 138
        $ctx.FillRectangle($brCard, $sx0 + 30, $cy0, 456, 122)
        $ctx.DrawRectangle($pGrid,  $sx0 + 30, $cy0, 456, 122)
        Draw-Text $ctx $cTitles[$ci] "Segoe UI" 22 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 165, 206, 220)) ($sx0 + 46) ($cy0 + 26) "Left"
        Draw-Text $ctx $cVals[$ci] "Consolas" 42 ([System.Drawing.FontStyle]::Bold) $colWht ($sx0 + 46) ($cy0 + 68) "Left"
        Draw-Text $ctx $cSubs[$ci] "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $colYel ($sx0 + 470) ($cy0 + 68) "Right"
        # Bar gauge
        $ctx.FillRectangle($brHdr, $sx0 + 46, $cy0 + 98, 424, 14)
        $ctx.FillRectangle($cBrs[$ci], $sx0 + 46, $cy0 + 98, [float](424.0 * $cFracs[$ci]), 14)
    }

    # Right Column: Live P&ID Schematic & Drum Thermal Curve
    $rx0 = $sx0 + 506; $ry0 = $sy0 + 108; $rw = 454; $rh = 330
    $ctx.FillRectangle($brCard, $rx0, $ry0, $rw, $rh)
    $ctx.DrawRectangle($pGrid,  $rx0, $ry0, $rw, $rh)
    Draw-Text $ctx ("PROCESS FLOW $DOT MELT & CYCLONE") "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $colCyan ($rx0 + 227) ($ry0 + 26) "Center"

    # Schematic boxes: Hopper -> Lock -> Drum -> Cyclone -> Bladders
    $pLineO = New-Object System.Drawing.Pen($colOrg, 4.0)
    $pLineB = New-Object System.Drawing.Pen($colBlu, 4.0)
    $pLineC = New-Object System.Drawing.Pen($colCyan, 4.0)
    $ctx.DrawRectangle($pLineO, $rx0 + 26, $ry0 + 70, 96, 62)
    Draw-Text $ctx "FSP-3" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $colOrg ($rx0 + 74) ($ry0 + 101) "Center"
    $ctx.DrawRectangle($pFrame, $rx0 + 168, $ry0 + 64, 134, 74)
    Draw-Text $ctx "MELT DRUM" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $colYel ($rx0 + 235) ($ry0 + 92) "Center"
    Draw-Text $ctx "4.8 RPM" "Consolas" 18 ([System.Drawing.FontStyle]::Bold) $colWht ($rx0 + 235) ($ry0 + 118) "Center"
    $ctx.DrawRectangle($pLineC, $rx0 + 340, $ry0 + 70, 90, 62)
    Draw-Text $ctx "HOPPER" "Consolas" 19 ([System.Drawing.FontStyle]::Bold) $colWht ($rx0 + 385) ($ry0 + 101) "Center"

    $ctx.DrawLine($pLineO, $rx0 + 122, $ry0 + 88, $rx0 + 168, $ry0 + 88)
    $ctx.DrawLine($pLineB, $rx0 + 122, $ry0 + 116, $rx0 + 168, $ry0 + 116)
    $ctx.DrawLine($pLineC, $rx0 + 302, $ry0 + 101, $rx0 + 340, $ry0 + 101)

    # Lower schematic: Hydrocyclone + Condenser + Dewatering
    $ctx.DrawRectangle($pLineC, $rx0 + 44, $ry0 + 190, 148, 66)
    Draw-Text $ctx "HYDROCYCLONE" "Consolas" 18 ([System.Drawing.FontStyle]::Bold) $colCyan ($rx0 + 118) ($ry0 + 214) "Center"
    Draw-Text $ctx "2x CONE OK" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $colGrn ($rx0 + 118) ($ry0 + 238) "Center"
    $ctx.DrawRectangle($pFrame, $rx0 + 244, $ry0 + 190, 178, 66)
    Draw-Text $ctx "VAPOR CONDENSER" "Consolas" 18 ([System.Drawing.FontStyle]::Bold) $colWht ($rx0 + 333) ($ry0 + 214) "Center"
    Draw-Text $ctx "200 mbar SEAL" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $colGrn ($rx0 + 333) ($ry0 + 238) "Center"
    $ctx.DrawLine($pLineC, $rx0 + 205, $ry0 + 138, $rx0 + 118, $ry0 + 190)
    $ctx.DrawLine($pLineC, $rx0 + 265, $ry0 + 138, $rx0 + 333, $ry0 + 190)
    Draw-Text $ctx "TAILINGS CHUTE: DRY 2.4% H2O   |   BLADDERS: 64%" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) $colYel ($rx0 + 227) ($ry0 + 296) "Center"

    # Bottom-Right: Thermal Trend Sparkline Graph
    $gy0 = $sy0 + 454; $gh = 190
    $ctx.FillRectangle($brCard, $rx0, $gy0, $rw, $gh)
    $ctx.DrawRectangle($pGrid,  $rx0, $gy0, $rw, $gh)
    Draw-Text $ctx "THERMAL & RECOVERY TREND (24 SOL)" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $colCyan ($rx0 + 227) ($gy0 + 24) "Center"
    for ($gi = 1; $gi -le 3; $gi++) {
        $ctx.DrawLine($pGrid, $rx0 + 18, $gy0 + 36 + $gi * 36, $rx0 + $rw - 18, $gy0 + 36 + $gi * 36)
    }
    $ptsO = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    $ptsC = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    for ($k = 0; $k -le 20; $k++) {
        $px = $rx0 + 22 + ($rw - 44) * ($k / 20.0)
        $yo = $gy0 + 78 + [math]::Sin($k * 0.55) * 14.0
        $yc = $gy0 + 126 + [math]::Cos($k * 0.45) * 18.0
        $ptsO.Add((New-Object System.Drawing.PointF ([float]$px), ([float]$yo)))
        $ptsC.Add((New-Object System.Drawing.PointF ([float]$px), ([float]$yc)))
    }
    $ctx.DrawLines($pLineO, $ptsO.ToArray())
    $ctx.DrawLines($pLineC, $ptsC.ToArray())

    $pFrame.Dispose(); $pGrid.Dispose(); $brHdr.Dispose(); $brCard.Dispose()
    $brBarG.Dispose(); $brBarO.Dispose(); $brBarB.Dispose(); $brBarC.Dispose()
    $pLineO.Dispose(); $pLineB.Dispose(); $pLineC.Dispose()
}
$brScadaBg.Dispose(); $brScadaEmi.Dispose()

# ---------------------------------------------------------------------------
# REGION E [px 1030, 760 .. 2028, 1040]: MELTWATER & TAILINGS SUB-PLACARDS
# ---------------------------------------------------------------------------
# E1 [1030, 760 .. 1520, 1040]: 50 um FILTRATE OUTLET (South Manifold)
$g.FillRectangle($brK, 1030, 760, 490, 280)
$brBlu = New-Object System.Drawing.SolidBrush($colBlu)
$g.FillRectangle($brBlu, 1042, 772, 466, 62)
Draw-Text $g ("50 ${MU}m FILTRATE OUTLET") "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) $colWht 1275 803 "Center"
Draw-Text $g "50 mm INSULATED H2O LINE" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $colYel 1275 882 "Center"
Draw-Text $g ("TO 2${MUL}25 m${SUP3} MLI SURGE BLADDERS") "Segoe UI" 25 ([System.Drawing.FontStyle]::Bold) $colWht 1275 940 "Center"
Draw-Text $g ("PRESSURE: 1.8 bar  $DOT  +14 ${DEG}C") "Consolas" 24 ([System.Drawing.FontStyle]::Bold) $colCyan 1275 994 "Center"
Draw-RivetRow $g 1030 760 490 280 16 7
$brBlu.Dispose()

# E2 [1538, 760 .. 2028, 1040]: NORTH DRY TAILINGS DISCHARGE CHUTE
$g.FillRectangle($brK, 1538, 760, 490, 280)
Draw-HazardBand $g 1546 768 474 38 $colYel $colBlk 22
Draw-HazardBand $g 1546 994 474 38 $colYel $colBlk 22
Draw-Text $g "DRY TAILINGS DISCHARGE" "Segoe UI" 33 ([System.Drawing.FontStyle]::Bold) $colYel 1783 848 "Center"
Draw-Text $g "ROTARY AIRLOCK VALVE" "Consolas" 27 ([System.Drawing.FontStyle]::Bold) $colWht 1783 904 "Center"
Draw-Text $g ("KEEP CLEAR $DOT MOVING VANES") "Segoe UI" 25 ([System.Drawing.FontStyle]::Bold) $colRed 1783 956 "Center"
Draw-RivetRow $g 1538 760 490 280 16 7

# ---------------------------------------------------------------------------
# REGION F [px 1030, 1060 .. 2028, 1480]: EMISSIVE STATUS LAMPS & E-STOP PLATE
# ---------------------------------------------------------------------------
# Green Beacon/LED [1040..1340, 1080..1460]
$brLG = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 42, 232, 108))
$brLA = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 172, 28))
$brLR = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 240, 48, 38))
foreach ($ctx in @($g, $ge)) {
    $ctx.FillRectangle($brLG, 1040, 1080, 300, 380)
    $ctx.FillRectangle($brLA, 1365, 1080, 300, 380)
    $ctx.FillRectangle($brLR, 1690, 1080, 320, 380)
}
$brLG.Dispose(); $brLA.Dispose(); $brLR.Dispose()

# ---------------------------------------------------------------------------
# REGION G [px 0, 1500 .. 2048, 2048]: 4x HIGH-RES 480x480 ANALOG BOURDON GAUGES!
#   Gauge 1 (cx=256,  cy=1774, R=232): 200 mbar STEAM LOCK
#   Gauge 2 (cx=768,  cy=1774, R=232): 155 C SYLTHERM IN
#   Gauge 3 (cx=1280, cy=1774, R=232): 85 C RETURN
#   Gauge 4 (cx=1792, cy=1774, R=232): 50 um FILTRATE
# ---------------------------------------------------------------------------
Draw-BourdonGauge $g $ge 256  1774 232 "STEAM LOCK"  "mbar abs"    "PRESSURE"  "200 mbar LOCK"   0 400 200  160 250 $colGrn 320 400 $colRed 8 5
Draw-BourdonGauge $g $ge 768  1774 232 "SYLTHERM IN" ("${DEG}C HOT") "SUPPLY"  ("155 ${DEG}C IN")  0 200 155  130 170 $colGrn 175 200 $colRed 8 5
Draw-BourdonGauge $g $ge 1280 1774 232 "RETURN"      ("${DEG}C LOOP") "THERMAL" ("85 ${DEG}C RET") 0 200 85   60  110 $colBlu 150 200 $colRed 8 5
Draw-BourdonGauge $g $ge 1792 1774 232 "FILTRATE"    "kPa dP"      "FILTER"    ("50 ${MU}m FILT")  0 100 28   10  60  $colGrn 75  100 $colRed 5 4

$cAlb.bmp.Save((Join-Path $outDir "gdi_scada_placards_alb.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cEmi.bmp.Save((Join-Path $outDir "gdi_scada_placards_emi.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$brO.Dispose(); $brK.Dispose(); $pK6.Dispose(); $pK3.Dispose()
$cAlb.g.Dispose(); $cAlb.bmp.Dispose()
$cEmi.g.Dispose(); $cEmi.bmp.Dispose()

# ===========================================================================
# 2. GOLD KAPTON MLI FOIL-PRINTED DRUM STENCIL OVERLAY (2048x2048 transparent)
# ===========================================================================
$cMli = New-Canvas 2048 2048 0 0 0 0
$gm = $cMli.g
$brInkK = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 22, 20, 18))
$brInkY = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 232, 168, 38))
$pInkK  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(235, 22, 20, 18), 6.0)

# Horizontal drum stencil strip across mid-upper gold zone (GDI py in [420..880] -> Blender V in [0.57..0.79])
$gm.FillRectangle($brInkK, 180, 470, 1688, 74)
Draw-Text $gm "ISRU-ICE-01 // PERMAFROST MELTER" "Segoe UI" 54 ([System.Drawing.FontStyle]::Bold) $colYel 1024 507 "Center"
$gm.DrawLine($pInkK, 180, 566, 1868, 566)
Draw-Text $gm ("65 kWth FSP-3 CO-GEN  $DOT  SYLTHERM-XLT ROTARY MELT DRUM") "Consolas" 42 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(240, 20, 18, 16)) 1024 612 "Center"
Draw-Text $gm ("200 mbar CLOSED VAPOR LOCK  $DOT  CAUTION HOT THERMAL FLUID (155 ${DEG}C)") "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(240, 20, 18, 16)) 1024 666 "Center"
$gm.DrawLine($pInkK, 180, 704, 1868, 704)

# Silver Pyrogel lower band stencil (GDI py in [1640..1920] -> Blender V in [0.06..0.20])
Draw-Text $gm ("VAPOR RECOVERY CONDENSER  $DOT  200 mbar") "Consolas" 40 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(230, 24, 28, 34)) 1024 1760 "Center"
Draw-Text $gm "SYLTHERM-XLT INSULATED PROCESS LINE" "Consolas" 32 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(220, 32, 36, 42)) 1024 1828 "Center"

$cMli.bmp.Save((Join-Path $outDir "gdi_kapton_stencil.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$brInkK.Dispose(); $brInkY.Dispose(); $pInkK.Dispose()
$cMli.g.Dispose(); $cMli.bmp.Dispose()

Write-Output "GDI_STENCILS_OK"
'''


# ---------------------------------------------------------------------------
# PROCEDURAL 2K PBR TEXTURE SUITE (EXACTLY 6 PACKED MATERIALS!)
# ---------------------------------------------------------------------------
def _load_img_rgba(path: str, target_w: int = 0, target_h: int = 0) -> np.ndarray | None:
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    arr = buf.reshape((h, w, 4))
    if target_w > 0 and target_h > 0 and (w != target_w or h != target_h):
        ys = np.linspace(0, h - 1, target_h)
        xs = np.linspace(0, w - 1, target_w)
        y0 = np.floor(ys).astype(np.int32)
        x0 = np.floor(xs).astype(np.int32)
        y1 = np.minimum(y0 + 1, h - 1)
        x1 = np.minimum(x0 + 1, w - 1)
        wy = (ys - y0)[:, None, None].astype(np.float32)
        wx = (xs - x0)[None, :, None].astype(np.float32)
        top = arr[y0][:, x0] * (1.0 - wx) + arr[y0][:, x1] * wx
        bot = arr[y1][:, x0] * (1.0 - wx) + arr[y1][:, x1] * wx
        arr = top * (1.0 - wy) + bot * wy
    return arr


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


def _fbm_2d(h: int, w: int, base_f: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.55
    norm = 0.0
    f = base_f
    for o in range(octaves):
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 17)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1).astype(np.float32)


def _generate_gdi_stencils() -> None:
    ps1_path = os.path.join(BASE_DIR, "generate_stencils.ps1")
    with open(ps1_path, "w", encoding="utf-8-sig") as fh:
        fh.write(GDI_PS1_SCRIPT.replace("__OUT_DIR__", TEX_DIR))
    print("[GDI+] Running embedded Windows GDI+ 2K vector stencil & Bourdon gauge renderer...")
    res = subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", ps1_path],
        capture_output=True, text=True, check=True
    )
    print(f"[GDI+] {res.stdout.strip()}")


def synthesize_all_2k_pbr_textures() -> dict:
    """Synthesizes 5 procedural 2K PBR texture bundles (+ 1 borosilicate glass mat = 6 materials total!)."""
    _generate_gdi_stencils()
    mats = {}
    sz = 2048
    mars_dust = np.array([0.52, 0.30, 0.19], dtype=np.float32)
    cc0_reg = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_albedo.jpg"), 1024, 1024)
    reg_2k = np.repeat(np.repeat(cc0_reg[:, :, :3], 2, axis=0), 2, axis=1) * 0.90 if cc0_reg is not None else np.broadcast_to(mars_dust[None, None, :], (sz, sz, 3))

    fbm_lo = np.repeat(np.repeat(_fbm_2d(512, 512, 8, 4, seed=11), 4, axis=0), 4, axis=1)
    fine = np.repeat(np.repeat(_fbm_2d(512, 512, 24, 3, seed=23), 4, axis=0), 4, axis=1)
    brush_x = np.repeat(np.repeat(_tile_noise_2d(512, 128, 256, 12, seed=37), 4, axis=0), 16, axis=1)

    # -----------------------------------------------------------------------
    # 1. Mat_ISRU_TiSteel_2K (2048x2048 — Multi-Zone Aerospace Structural Atlas)
    #   Bottom-up row layout (V=0 bottom, V=1 top):
    #     Left [cols 0..1536]:
    #       V 0.68..1.00 (rows 1392..2048): Brushed 316L Stainless Steel (hydrocyclones, pipes, straps, bolts)
    #       V 0.36..0.68 (rows 736..1392) : Dark Gunmetal Ti-6Al-4V Structural Frame & Cast Trunnions
    #       V 0.00..0.36 (rows 0..736)    : Heavy Martian Basalt/Ochre Dust-Patina Lower Skid & Sand-Pads
    #     Right [cols 1536..2048]:
    #       V 0.66..1.00 (rows 1352..2048): Frost-Crusted Hardened AR400 Hopper Wear Steel + Ice Grit
    #       V 0.33..0.66 (rows 676..1352) : Machined Brass / Bronze (valves, gauge bezels, fittings)
    #       V 0.00..0.33 (rows 0..676)    : Dark Ribbed EPDM Elastomer Seals & Braided Armor Hose
    # -----------------------------------------------------------------------
    print("[PBR 1/5] Synthesizing Mat_ISRU_TiSteel_2K (2048x2048)...")
    alb = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh = np.full((sz, sz), 0.42, dtype=np.float32)
    met = np.full((sz, sz), 0.78, dtype=np.float32)
    hgt = np.full((sz, sz), 0.50, dtype=np.float32)

    u_split = 1536
    # 1A. Brushed 316L Stainless [rows 1392..2048, cols 0..1536]
    alb[1392:, :u_split] = np.array([0.74, 0.76, 0.79], dtype=np.float32) + (fbm_lo[1392:, :u_split, None] - 0.5) * 0.07 + (brush_x[1392:, :u_split, None] - 0.5) * 0.045
    rgh[1392:, :u_split] = 0.27 + (fbm_lo[1392:, :u_split] - 0.5) * 0.10
    met[1392:, :u_split] = 0.92
    hgt[1392:, :u_split] = 0.50 + (brush_x[1392:, :u_split] - 0.5) * 0.14

    # 1B. Dark Gunmetal Ti-6Al-4V [rows 736..1392, cols 0..1536]
    sub_dust_g = np.clip((fbm_lo[736:1392, :u_split] - 0.62) * 0.48, 0.0, 0.16)
    g_base = np.array([0.215, 0.232, 0.258], dtype=np.float32) + (fbm_lo[736:1392, :u_split, None] - 0.5) * 0.06 + (brush_x[736:1392, :u_split, None] - 0.5) * 0.03
    alb[736:1392, :u_split] = g_base * (1.0 - sub_dust_g[:, :, None]) + mars_dust * sub_dust_g[:, :, None]
    rgh[736:1392, :u_split] = 0.42 + sub_dust_g * 0.45 + (fine[736:1392, :u_split] - 0.5) * 0.08
    met[736:1392, :u_split] = 0.74 - sub_dust_g * 0.62
    hgt[736:1392, :u_split] = 0.50 + (fine[736:1392, :u_split] - 0.5) * 0.14 + sub_dust_g * 0.18

    # 1C. Dusty Lower Skid & Sand-Pads [rows 0..736, cols 0..1536]
    v_low = np.linspace(0.0, 1.0, 736, dtype=np.float32)[:, None]
    dust_m = np.clip((1.0 - v_low * 0.88) * (0.45 + fbm_lo[:736, :u_split] * 0.75), 0.18, 0.86)
    base_d = np.array([0.21, 0.225, 0.245], dtype=np.float32) + (fbm_lo[:736, :u_split, None] - 0.5) * 0.05
    alb[:736, :u_split] = base_d * (1.0 - dust_m[:, :, None]) + reg_2k[:736, :u_split] * dust_m[:, :, None]
    rgh[:736, :u_split] = 0.44 * (1.0 - dust_m) + 0.94 * dust_m
    met[:736, :u_split] = 0.72 * (1.0 - dust_m) + 0.04 * dust_m
    hgt[:736, :u_split] = 0.50 + dust_m * (fine[:736, :u_split] - 0.5) * 0.32

    # 1D. Frost-Crusted Hardened AR400 Wear Steel [rows 1352..2048, cols 1536..2048]
    frost_n = fine[1352:, u_split:]
    frost_mask = np.clip((frost_n - 0.50) * 2.2, 0.0, 0.62)
    reg_mask = np.clip((fbm_lo[1352:, u_split:] - 0.45) * 1.4, 0.0, 0.48) * (1.0 - frost_mask * 0.6)
    ar_steel = np.array([0.32, 0.34, 0.37], dtype=np.float32) + (brush_x[1352:, u_split:, None] - 0.5) * 0.08
    frost_c = np.array([0.84, 0.90, 0.96], dtype=np.float32)
    ar_mix = ar_steel * (1.0 - reg_mask[:, :, None]) + mars_dust * reg_mask[:, :, None]
    alb[1352:, u_split:] = ar_mix * (1.0 - frost_mask[:, :, None]) + frost_c * frost_mask[:, :, None]
    rgh[1352:, u_split:] = np.clip(0.42 + reg_mask * 0.45 + frost_mask * 0.30, 0.30, 0.94)
    met[1352:, u_split:] = np.clip(0.76 - reg_mask * 0.68 - frost_mask * 0.72, 0.04, 0.85)
    hgt[1352:, u_split:] = 0.50 + (frost_n - 0.5) * 0.28 + frost_mask * 0.22

    # 1E. Machined Brass / Bronze [rows 676..1352, cols 1536..2048]
    alb[676:1352, u_split:] = np.array([0.78, 0.60, 0.27], dtype=np.float32) + (brush_x[676:1352, u_split:, None] - 0.5) * 0.06
    rgh[676:1352, u_split:] = 0.28 + (fbm_lo[676:1352, u_split:] - 0.5) * 0.08
    met[676:1352, u_split:] = 0.91
    hgt[676:1352, u_split:] = 0.50 + (brush_x[676:1352, u_split:] - 0.5) * 0.12

    # 1F. Dark Ribbed EPDM Elastomer / Bellows [rows 0..676, cols 1536..2048]
    yy_e, xx_e = np.mgrid[0:676, 0:(sz - u_split)]
    rib = 0.5 + 0.5 * np.sin(yy_e * 0.19)
    alb[:676, u_split:] = np.array([0.085, 0.092, 0.102], dtype=np.float32) * (0.78 + 0.36 * rib[:, :, None]) + (fine[:676, u_split:, None] - 0.5) * 0.025
    rgh[:676, u_split:] = 0.82 + (1.0 - rib) * 0.10
    met[:676, u_split:] = 0.05
    hgt[:676, u_split:] = 0.35 + rib * 0.35

    nrm = _height_to_normal_gl(hgt, strength=3.0)
    ao = np.clip(0.82 + (hgt - 0.5) * 0.38, 0.50, 1.0)
    orm = np.stack((ao, np.clip(rgh, 0.16, 0.96), np.clip(met, 0.02, 0.96)), axis=-1)
    mats["tisteel"] = (
        _save_rgba_png(alb, os.path.join(TEX_DIR, "pbr_tisteel_alb.png"), "sRGB"),
        _save_rgba_png(orm, os.path.join(TEX_DIR, "pbr_tisteel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm, os.path.join(TEX_DIR, "pbr_tisteel_nrm.png"), "Non-Color"),
    )
    del alb, orm, nrm, hgt, rgh, met

    # -----------------------------------------------------------------------
    # 2. Mat_ISRU_GoldMLI_2K (2048x2048 — Quilted Gold Kapton MLI + Silver Pyrogel)
    #   V 0.28..1.00: Faceted crinkled Gold Kapton MLI + quilted diamond Pyrogel stitching + drum stencils
    #   V 0.00..0.28: Crinkled Silver Pyrogel / Z-93 thermal condenser wrap + pipe stencils
    # -----------------------------------------------------------------------
    print("[PBR 2/5] Synthesizing Mat_ISRU_GoldMLI_2K (2048x2048)...")
    yy, xx = np.mgrid[0:sz, 0:sz]
    u_k = (xx / float(sz)).astype(np.float32)
    v_k = (yy / float(sz)).astype(np.float32)
    w1 = np.repeat(np.repeat(_tile_noise_2d(512, 512, 12, 12, seed=201), 4, axis=0), 4, axis=1) * 0.14
    w2 = np.repeat(np.repeat(_tile_noise_2d(512, 512, 24, 24, seed=202), 4, axis=0), 4, axis=1) * 0.08

    f1 = np.abs(((u_k * 16.0 + v_k * 14.0 + w1 * 7.5) % 1.0) * 2.0 - 1.0)
    f2 = np.abs(((u_k * 19.0 - v_k * 15.0 + w2 * 8.5) % 1.0) * 2.0 - 1.0)
    f3 = np.abs(((u_k * 37.0 + v_k * 31.0 + w1 * 11.0) % 1.0) * 2.0 - 1.0)
    f4 = np.abs(((u_k * 53.0 - v_k * 47.0 + w2 * 10.0) % 1.0) * 2.0 - 1.0)
    crinkle = np.minimum(f1, f2) * 0.46 + np.maximum(f1, f2) * 0.24 + f3 * 0.18 + f4 * 0.12

    qd1 = np.abs(((u_k * 14.0 + v_k * 14.0) % 1.0) - 0.5) * 2.0
    qd2 = np.abs(((u_k * 14.0 - v_k * 14.0) % 1.0) - 0.5) * 2.0
    quilt_pillow = np.sqrt(np.clip(np.minimum(qd1, qd2), 0.0, 1.0)) * 0.24
    quilt_seam = ((qd1 < 0.036) | (qd2 < 0.036)).astype(np.float32) * (v_k >= 0.28).astype(np.float32)
    tape_lap = (((xx % 512) < 10) | ((yy % 512) < 10)).astype(np.float32)

    h_k = (crinkle * 0.76 + quilt_pillow) * (1.0 - tape_lap * 0.52) + tape_lap * 0.55 - quilt_seam * 0.28

    gold_c = np.array([0.86, 0.64, 0.20], dtype=np.float32)[None, None, :] * (0.72 + 0.46 * crinkle[:, :, None])
    gold_c *= (1.0 - quilt_seam[:, :, None] * 0.24)
    silv_c = np.array([0.80, 0.82, 0.86], dtype=np.float32)[None, None, :] * (0.76 + 0.40 * crinkle[:, :, None])
    is_silv = (v_k < 0.28).astype(np.float32)[:, :, None]
    foil_base = gold_c * (1.0 - is_silv) + silv_c * is_silv

    dust_k = np.clip((0.22 - crinkle) * 0.90 + np.clip((0.38 - v_k) / 0.12, 0.0, 1.0) * (v_k >= 0.28).astype(np.float32) * 0.24, 0.0, 0.36)
    alb_k = foil_base * (1.0 - dust_k[:, :, None]) + mars_dust * dust_k[:, :, None]

    st_k = _load_img_rgba(os.path.join(TEX_DIR, "gdi_kapton_stencil.png"), sz, sz)
    ink_a = st_k[:, :, 3] if st_k is not None else np.zeros((sz, sz), dtype=np.float32)
    if st_k is not None:
        ink_mod = np.clip(0.84 + 0.20 * crinkle[:, :, None], 0.74, 1.0)
        alb_k = alb_k * (1.0 - ink_a[:, :, None]) + (st_k[:, :, :3] * ink_mod) * ink_a[:, :, None]

    nrm_k = _height_to_normal_gl(h_k, strength=6.4)
    ao_k = np.clip(0.76 + crinkle * 0.24 - quilt_seam * 0.20, 0.50, 1.0)
    rgh_k = np.clip(0.24 + (1.0 - crinkle) * 0.15 + dust_k * 0.48 + ink_a * 0.38, 0.16, 0.90)
    met_k = np.clip(0.89 - dust_k * 0.78 - ink_a * 0.78, 0.06, 0.94)
    orm_k = np.stack((ao_k, rgh_k, met_k), axis=-1)
    mats["goldmli"] = (
        _save_rgba_png(alb_k, os.path.join(TEX_DIR, "pbr_goldmli_alb.png"), "sRGB"),
        _save_rgba_png(orm_k, os.path.join(TEX_DIR, "pbr_goldmli_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_k, os.path.join(TEX_DIR, "pbr_goldmli_nrm.png"), "Non-Color"),
    )
    del alb_k, orm_k, nrm_k, st_k, f1, f2, f3, f4, w1, w2, crinkle, qd1, qd2

    # -----------------------------------------------------------------------
    # 3. Mat_ISRU_SafetyPipes_2K (2048x2048 — Safety Yellow, Hazard Chevrons,
    #    Thermal Orange Supply, Process Blue Return, Crimson Red Valve Paint)
    # -----------------------------------------------------------------------
    print("[PBR 3/5] Synthesizing Mat_ISRU_SafetyPipes_2K (2048x2048)...")
    alb_s = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_s = np.full((sz, sz), 0.38, dtype=np.float32) + (fbm_lo - 0.5) * 0.10
    met_s = np.full((sz, sz), 0.18, dtype=np.float32)
    hgt_s = 0.50 + (fine - 0.5) * 0.08 + (fbm_lo - 0.5) * 0.05

    # V 0.72..1.00 (rows 1474..2048): Safety Yellow-Ochre
    alb_s[1474:, :] = np.array([0.88, 0.64, 0.12], dtype=np.float32) + (fbm_lo[1474:, :, None] - 0.5) * 0.07
    # V 0.48..0.72 (rows 982..1474): 45-deg Yellow-Black Hazard Chevrons
    yy_h, xx_h = np.mgrid[982:1474, 0:sz]
    sp = ((xx_h + yy_h) // 84) % 2
    alb_s[982:1474, :] = np.where(sp[:, :, None] == 0, np.array([0.88, 0.64, 0.12], dtype=np.float32), np.array([0.10, 0.11, 0.13], dtype=np.float32)) + (fbm_lo[982:1474, :, None] - 0.5) * 0.05
    rgh_s[982:1474, :] = np.where(sp == 0, 0.38, 0.55)
    # V 0.24..0.48 (rows 492..982): Left = Thermal Orange (Syltherm Supply 155 C), Right = Process Blue (Return 85 C)
    alb_s[492:982, :1024] = np.array([0.86, 0.34, 0.08], dtype=np.float32) + (fbm_lo[492:982, :1024, None] - 0.5) * 0.07
    alb_s[492:982, 1024:] = np.array([0.14, 0.44, 0.72], dtype=np.float32) + (fbm_lo[492:982, 1024:, None] - 0.5) * 0.07
    rgh_s[492:982, :] = 0.34 + (fbm_lo[492:982, :] - 0.5) * 0.08
    met_s[492:982, :] = 0.24
    # Subtle circumferential insulation seam lines on orange/blue pipe jackets
    for pr in range(492, 982, 64):
        hgt_s[pr:pr + 3, :] = 0.32
        alb_s[pr:pr + 3, :] *= 0.82
    # V 0.00..0.24 (rows 0..492): Crimson Red (isolation valve handwheels, E-stop)
    alb_s[:492, :] = np.array([0.76, 0.14, 0.12], dtype=np.float32) + (fbm_lo[:492, :, None] - 0.5) * 0.07
    met_s[:492, :] = 0.52
    rgh_s[:492, :] = 0.30 + (fbm_lo[:492, :] - 0.5) * 0.08

    nrm_s = _height_to_normal_gl(hgt_s, strength=2.0)
    ao_s = np.clip(0.86 + (hgt_s - 0.5) * 0.32, 0.65, 1.0)
    orm_s = np.stack((ao_s, np.clip(rgh_s, 0.18, 0.90), met_s), axis=-1)
    mats["safety"] = (
        _save_rgba_png(alb_s, os.path.join(TEX_DIR, "pbr_safety_alb.png"), "sRGB"),
        _save_rgba_png(orm_s, os.path.join(TEX_DIR, "pbr_safety_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_s, os.path.join(TEX_DIR, "pbr_safety_nrm.png"), "Non-Color"),
    )
    del alb_s, orm_s, nrm_s, hgt_s, rgh_s, met_s

    # -----------------------------------------------------------------------
    # 4. Mat_ISRU_GratingDeck_2K (2048x2048)
    #   V 0.50..1.00 (rows 1024..2048): Perforated Diamond-Tread Catwalk Grating w/ dust patina
    #   V 0.00..0.50 (rows 0..1024)   : Left = Woven 50 um Stainless Dewatering Screen Mesh
    #                                   Right = Frost-Flecked Permafrost Ice-Regolith Fines Bed
    # -----------------------------------------------------------------------
    print("[PBR 4/5] Synthesizing Mat_ISRU_GratingDeck_2K (2048x2048)...")
    alb_d = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_d = np.full((sz, sz), 0.52, dtype=np.float32)
    met_d = np.full((sz, sz), 0.72, dtype=np.float32)
    hgt_d = np.full((sz, sz), 0.50, dtype=np.float32)

    # Top half: Industrial Catwalk Diamond-Plate & Perforated Bar Grating
    yg, xg = np.mgrid[0:1024, 0:sz]
    bar_x = ((xg % 32) < 8).astype(np.float32)
    bar_y = ((yg % 64) < 8).astype(np.float32)
    grate_metal = np.maximum(bar_x, bar_y)
    d_dust = np.clip((fbm_lo[1024:, :] - 0.54) * 0.95, 0.0, 0.35)
    g_hi = np.array([0.34, 0.36, 0.39], dtype=np.float32)[None, None, :] * (1.0 - d_dust[:, :, None]) + mars_dust * d_dust[:, :, None]
    g_lo = np.array([0.075, 0.080, 0.090], dtype=np.float32)[None, None, :]
    alb_d[1024:, :] = g_lo * (1.0 - grate_metal[:, :, None]) + g_hi * grate_metal[:, :, None]
    hgt_d[1024:, :] = 0.18 + grate_metal * 0.74
    rgh_d[1024:, :] = 0.85 * (1.0 - grate_metal) + (0.42 + d_dust * 0.45) * grate_metal
    met_d[1024:, :] = 0.15 * (1.0 - grate_metal) + (0.82 - d_dust * 0.65) * grate_metal

    # Bottom-left [rows 0..1024, cols 0..1024]: Fine Woven 50 um Stainless Dewatering Screen
    ym, xm = np.mgrid[0:1024, 0:1024]
    w_mesh = 0.5 + 0.25 * np.sin(xm * 0.75) + 0.25 * np.sin(ym * 0.75)
    slurry_streak = np.clip((fbm_lo[:1024, :1024] - 0.48) * 1.15, 0.0, 0.48)
    s_col = np.array([0.62, 0.65, 0.69], dtype=np.float32) * (0.78 + 0.34 * w_mesh[:, :, None])
    wet_basalt = np.array([0.22, 0.17, 0.14], dtype=np.float32)
    alb_d[:1024, :1024] = s_col * (1.0 - slurry_streak[:, :, None]) + wet_basalt * slurry_streak[:, :, None]
    hgt_d[:1024, :1024] = 0.35 + w_mesh * 0.42
    rgh_d[:1024, :1024] = 0.34 * (1.0 - slurry_streak) + 0.68 * slurry_streak
    met_d[:1024, :1024] = 0.86 * (1.0 - slurry_streak) + 0.08 * slurry_streak

    # Bottom-right [rows 0..1024, cols 1024..2048]: Permafrost Ice-Regolith Clods & Frost Fines (for Hopper Bed!)
    ice_f = np.clip((fine[:1024, 1024:] - 0.52) * 2.5, 0.0, 0.85)
    reg_dark = reg_2k[:1024, 1024:] * 0.65
    ice_col = np.array([0.82, 0.89, 0.96], dtype=np.float32)
    alb_d[:1024, 1024:] = reg_dark * (1.0 - ice_f[:, :, None]) + ice_col * ice_f[:, :, None]
    hgt_d[:1024, 1024:] = 0.25 + fbm_lo[:1024, 1024:] * 0.45 + fine[:1024, 1024:] * 0.30
    rgh_d[:1024, 1024:] = 0.92 * (1.0 - ice_f) + 0.38 * ice_f
    met_d[:1024, 1024:] = 0.03

    nrm_d = _height_to_normal_gl(hgt_d, strength=4.2)
    ao_d = np.clip(0.55 + hgt_d * 0.48, 0.42, 1.0)
    orm_d = np.stack((ao_d, np.clip(rgh_d, 0.20, 0.96), np.clip(met_d, 0.02, 0.92)), axis=-1)
    mats["grating"] = (
        _save_rgba_png(alb_d, os.path.join(TEX_DIR, "pbr_grating_alb.png"), "sRGB"),
        _save_rgba_png(orm_d, os.path.join(TEX_DIR, "pbr_grating_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_d, os.path.join(TEX_DIR, "pbr_grating_nrm.png"), "Non-Color"),
    )
    del alb_d, orm_d, nrm_d, hgt_d, rgh_d, met_d

    # -----------------------------------------------------------------------
    # 5. Mat_ISRU_SCADA_Placards_2K (2048x2048 — GDI+ Vector Stencils + SCADA + 4x Gauges + Emissive)
    # -----------------------------------------------------------------------
    print("[PBR 5/5] Synthesizing Mat_ISRU_SCADA_Placards_2K (2048x2048 w/ Emissive)...")
    pl_alb_raw = _load_img_rgba(os.path.join(TEX_DIR, "gdi_scada_placards_alb.png"), sz, sz)
    pl_emi_raw = _load_img_rgba(os.path.join(TEX_DIR, "gdi_scada_placards_emi.png"), sz, sz)
    alb_p = pl_alb_raw[:, :, :3] if pl_alb_raw is not None else np.full((sz, sz, 3), 0.15, dtype=np.float32)
    emi_p = pl_emi_raw[:, :, :3] if pl_emi_raw is not None else np.zeros((sz, sz, 3), dtype=np.float32)

    # Subtle micro-grain on painted placards while keeping SCADA screen & gauges spotless & razor-sharp!
    em_mask = (np.max(emi_p, axis=-1) > 0.04).astype(np.float32)
    v_p = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    is_gauge_row = (v_p < 0.27).astype(np.float32)
    clean_zone = np.maximum(em_mask, is_gauge_row)
    alb_p = np.clip(alb_p + (1.0 - clean_zone[:, :, None]) * (fine[:, :, None] - 0.5) * 0.025, 0.0, 1.0)

    hgt_p = 0.50 + (1.0 - clean_zone) * (fine - 0.5) * 0.08
    nrm_p = _height_to_normal_gl(hgt_p, strength=1.2)
    ao_p = np.full((sz, sz), 0.95, dtype=np.float32)
    rgh_p = np.clip(0.38 * (1.0 - clean_zone) + 0.18 * em_mask + 0.28 * is_gauge_row, 0.14, 0.72)
    met_p = np.clip(0.14 * (1.0 - clean_zone) + 0.04 * clean_zone, 0.02, 0.24)
    orm_p = np.stack((ao_p, rgh_p, met_p), axis=-1)

    mats["placards"] = (
        _save_rgba_png(alb_p, os.path.join(TEX_DIR, "pbr_scada_placards_alb.png"), "sRGB"),
        _save_rgba_png(orm_p, os.path.join(TEX_DIR, "pbr_scada_placards_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_p, os.path.join(TEX_DIR, "pbr_scada_placards_nrm.png"), "Non-Color"),
        _save_rgba_png(emi_p, os.path.join(TEX_DIR, "pbr_scada_placards_emi.png"), "sRGB"),
    )
    del alb_p, emi_p, orm_p, nrm_p, hgt_p
    return mats


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> tuple[list, dict]:
    """Creates EXACTLY 6 glTF-clean packed 2K PBR materials (matching GlbAssetCache <= 6 budget!)."""
    ao_grp_tree = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, key: str, normal_str: float = 0.90, emissive_str: float = 0.0):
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
        n_alb.location = (-380, 280)
        nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

        n_orm = nt.nodes.new("ShaderNodeTexImage")
        n_orm.image = img_orm
        n_orm.location = (-380, 0)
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
        n_nrm.location = (-380, -280)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nmap.location = (-40, -280)
        nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if len(bundle) >= 4 and emissive_str > 0.0:
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.image = bundle[3]
            n_emi.location = (-380, -560)
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emissive_str
        return mat

    # Material 6: Translucent Borosilicate Gauge & SCADA Protective Glass (cast_shadow = OFF!)
    mat_glass = bpy.data.materials.new(name="Mat_ISRU_GaugeGlass")
    if mat_glass.node_tree is None:
        mat_glass.use_nodes = True
    mat_glass.use_backface_culling = False
    if hasattr(mat_glass, "blend_method"):
        mat_glass.blend_method = "BLEND"
    bsdf_g = mat_glass.node_tree.nodes.get("Principled BSDF")
    bsdf_g.inputs["Base Color"].default_value = (0.70, 0.88, 0.94, 1.0)
    bsdf_g.inputs["Metallic"].default_value = 0.06
    bsdf_g.inputs["Roughness"].default_value = 0.04
    bsdf_g.inputs["Alpha"].default_value = 0.09
    if "IOR" in bsdf_g.inputs:
        bsdf_g.inputs["IOR"].default_value = 1.47

    m_dict = {
        "tisteel": make_pbr("Mat_ISRU_TiSteel_2K", "tisteel", normal_str=0.92),
        "goldmli": make_pbr("Mat_ISRU_GoldMLI_2K", "goldmli", normal_str=1.08),
        "safety": make_pbr("Mat_ISRU_SafetyPipes_2K", "safety", normal_str=0.82),
        "grating": make_pbr("Mat_ISRU_GratingDeck_2K", "grating", normal_str=1.18),
        "placards": make_pbr("Mat_ISRU_SCADA_Placards_2K", "placards", normal_str=0.55, emissive_str=1.25),
        "glass": mat_glass,
    }
    keys = ["tisteel", "goldmli", "safety", "grating", "placards", "glass"]
    mat_list = [m_dict[k] for k in keys]
    m_idx = {k: i for i, k in enumerate(keys)}
    return mat_list, m_idx


# ---------------------------------------------------------------------------
# UV ATLAS REGIONS (100% Synced to Procedural Texture Suite & GDI+ Script!)
# ---------------------------------------------------------------------------
# 1. Mat_ISRU_TiSteel_2K
UV_TI_STAINLESS = (0.02, 0.70, 0.73, 0.98)
UV_TI_GUNMETAL  = (0.02, 0.38, 0.73, 0.66)
UV_TI_DUSTY     = (0.02, 0.02, 0.73, 0.34)
UV_TI_AR400     = (0.77, 0.68, 0.98, 0.98)
UV_TI_BRASS     = (0.77, 0.35, 0.98, 0.64)
UV_TI_EPDM      = (0.77, 0.02, 0.98, 0.31)

# 2. Mat_ISRU_GoldMLI_2K
UV_MLI_GOLD_CLEAN   = (0.02, 0.30, 0.98, 0.56)
UV_MLI_GOLD_STENCIL = (0.06, 0.56, 0.94, 0.80)
UV_MLI_SILVER_CLEAN = (0.02, 0.02, 0.98, 0.10)
UV_MLI_SILVER_LABEL = (0.06, 0.06, 0.94, 0.22)

# 3. Mat_ISRU_SafetyPipes_2K
UV_SAF_YELLOW = (0.04, 0.75, 0.96, 0.97)
UV_SAF_HAZARD = (0.02, 0.50, 0.98, 0.70)
UV_SAF_ORANGE = (0.03, 0.26, 0.47, 0.46)
UV_SAF_BLUE   = (0.53, 0.26, 0.97, 0.46)
UV_SAF_RED    = (0.04, 0.03, 0.96, 0.21)

# 4. Mat_ISRU_GratingDeck_2K
UV_GRATE_DECK   = (0.02, 0.52, 0.98, 0.98)
UV_GRATE_SCREEN = (0.02, 0.02, 0.48, 0.48)
UV_GRATE_ICEBED = (0.52, 0.02, 0.98, 0.48)

# 5. Mat_ISRU_SCADA_Placards_2K (exact GDI+ pixel coordinates!)
UV_PL_HERO_BANNER = px_to_uv(20, 20, 2028, 410)
UV_PL_HOT_FLUID   = px_to_uv(20, 430, 1010, 740)
UV_PL_HOPPER_LOCK = px_to_uv(1030, 430, 2028, 740)
UV_PL_SCADA_HMI   = px_to_uv(20, 760, 1010, 1480)
UV_PL_FILTRATE    = px_to_uv(1030, 760, 1520, 1040)
UV_PL_TAILINGS    = px_to_uv(1538, 760, 2028, 1040)
UV_EMI_GREEN      = px_to_uv(1055, 1095, 1325, 1445)
UV_EMI_AMBER      = px_to_uv(1380, 1095, 1650, 1445)
UV_EMI_RED        = px_to_uv(1705, 1095, 1995, 1445)

UV_GAUGE_STEAM    = px_to_uv(24, 1542, 488, 2006)
UV_GAUGE_SYL_IN   = px_to_uv(536, 1542, 1000, 2006)
UV_GAUGE_SYL_RET  = px_to_uv(1048, 1542, 1512, 2006)
UV_GAUGE_FILTRATE = px_to_uv(1560, 1542, 2024, 2006)


# ---------------------------------------------------------------------------
# HARD-SURFACE BMESH GEOMETRY PRIMITIVES (ALL IN GODOT Y-UP COORDINATES!)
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
    uv_rect: tuple[float, float, float, float],
    bevel: float = 0.0,
    rot_euler_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=gsize(sx, sy, sz), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b = min(bevel, min(sx, sy, sz) * 0.34)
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


def add_ibeam_x(
    bm: bmesh.types.BMesh,
    x0: float, x1: float, y_bot: float, y_top: float, zc: float, width: float,
    mat_idx: int, uv_rect: tuple[float, float, float, float]
) -> None:
    """True W-flange structural I-beam spanning X in [x0, x1]."""
    xc = 0.5 * (x0 + x1)
    lx = x1 - x0
    h = y_top - y_bot
    tf = max(0.026, h * 0.14)
    tw = max(0.024, width * 0.22)
    add_box(bm, (xc, y_bot + tf * 0.5, zc), (lx, tf, width), mat_idx, uv_rect)
    add_box(bm, (xc, y_top - tf * 0.5, zc), (lx, tf, width), mat_idx, uv_rect)
    add_box(bm, (xc, 0.5 * (y_bot + y_top), zc), (lx, h - 2.0 * tf, tw), mat_idx, uv_rect)


def add_ibeam_z(
    bm: bmesh.types.BMesh,
    xc: float, y_bot: float, y_top: float, z0: float, z1: float, width: float,
    mat_idx: int, uv_rect: tuple[float, float, float, float]
) -> None:
    """True W-flange structural I-beam spanning Z in [z0, z1]."""
    zc = 0.5 * (z0 + z1)
    lz = z1 - z0
    h = y_top - y_bot
    tf = max(0.026, h * 0.14)
    tw = max(0.024, width * 0.22)
    add_box(bm, (xc, y_bot + tf * 0.5, zc), (width, tf, lz), mat_idx, uv_rect)
    add_box(bm, (xc, y_top - tf * 0.5, zc), (width, tf, lz), mat_idx, uv_rect)
    add_box(bm, (xc, 0.5 * (y_bot + y_top), zc), (tw, h - 2.0 * tf, lz), mat_idx, uv_rect)


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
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
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=mat_xform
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


def add_swept_pipe(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_start: bool = True,
    cap_end: bool = True,
) -> list:
    """Smooth mitered circular swept pipe along a 3D polyline in Godot coordinates."""
    if len(pts_g) < 2:
        return []
    pts_b = [gvec(*p) for p in pts_g]
    rings = []
    tangents = []
    for i in range(len(pts_b)):
        if i == 0:
            t = (pts_b[1] - pts_b[0]).normalized()
        elif i == len(pts_b) - 1:
            t = (pts_b[-1] - pts_b[-2]).normalized()
        else:
            t = ((pts_b[i] - pts_b[i - 1]).normalized() + (pts_b[i + 1] - pts_b[i]).normalized()).normalized()
            if t.length < 1e-4:
                t = (pts_b[i + 1] - pts_b[i]).normalized()
        tangents.append(t)

    # Parallel-transport frame along polyline so pipe never twists!
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.9 else Vector((1.0, 0.0, 0.0))
    nx = up_ref.cross(tangents[0]).normalized()
    ny = tangents[0].cross(nx).normalized()
    frames = [(nx, ny)]
    for i in range(1, len(tangents)):
        q = tangents[i - 1].rotation_difference(tangents[i])
        nx = (q @ nx).normalized()
        ny = tangents[i].cross(nx).normalized()
        frames.append((nx, ny))

    for p, (fx, fy) in zip(pts_b, frames):
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(p + (fx * math.cos(a) + fy * math.sin(a)) * radius))
        rings.append(ring)

    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    uv_layer = bm.loops.layers.uv.verify()
    faces = []
    n_rings = len(rings)
    for r in range(n_rings - 1):
        vt0 = r / (n_rings - 1)
        vt1 = (r + 1) / (n_rings - 1)
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new([rings[r][s], rings[r][ns], rings[r + 1][ns], rings[r + 1][s]])
            f.material_index = mat_idx
            f.smooth = True
            faces.append(f)
            ut0 = s / segs
            ut1 = (s + 1) / segs
            for lp, uv in zip(
                f.loops,
                [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt0 * dv),
                 (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut0 * du, v0 + vt1 * dv)],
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
            for lp, uv in zip(
                f.loops,
                [(u0 + (i / segs_major) * du, v0 + (j / segs_minor) * dv),
                 (u0 + ((i + 1) / segs_major) * du, v0 + (j / segs_minor) * dv),
                 (u0 + ((i + 1) / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
                 (u0 + (i / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv)],
            ):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_bolted_flange(
    bm: bmesh.types.BMesh,
    face_center_g: tuple[float, float, float],
    outward_g: tuple[float, float, float],
    r_pipe: float,
    r_flange: float,
    thick: float,
    n_bolts: int,
    mat_flange: int,
    uv_flange: tuple[float, float, float, float],
    mat_bolt: int,
    uv_bolt: tuple[float, float, float, float],
    segs: int = 14,
) -> None:
    """ANSI bolted pipe flange with recessed bore shadow & hex perimeter bolts."""
    c = Vector(face_center_g)
    n = Vector(outward_g).normalized()
    up_h = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_h.cross(n).normalized()
    ty = n.cross(tx).normalized()

    # Main flange disc (extends backward from face_center_g along -n so face_center_g is exact mating plane!)
    add_cyl_between(bm, tuple(c - n * thick), tuple(c), r_flange, r_flange, segs, mat_flange, uv_flange, smooth=True)
    # Raised mating gasket lip
    add_cyl_between(bm, tuple(c - n * 0.004), tuple(c + n * 0.008), r_pipe * 1.18, r_pipe * 1.15, segs, mat_bolt, uv_bolt, smooth=True)
    # Perimeter hex bolts
    r_bc = 0.5 * (r_pipe + r_flange) + (r_flange - r_pipe) * 0.12
    bolt_r = max(0.011, (r_flange - r_pipe) * 0.22)
    for k in range(n_bolts):
        a = 2.0 * math.pi * k / n_bolts + math.pi / n_bolts
        bp = c + (tx * math.cos(a) + ty * math.sin(a)) * r_bc
        add_cyl_between(bm, tuple(bp - n * (thick + 0.012)), tuple(bp + n * 0.016), bolt_r, bolt_r * 0.94, 6, mat_bolt, uv_bolt, smooth=False)


def add_spoked_handwheel(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    radius: float,
    wheel_mat: int,
    wheel_uv: tuple[float, float, float, float],
    stem_mat: int,
    stem_uv: tuple[float, float, float, float],
    stem_len: float = 0.085,
) -> None:
    c = Vector(center_g)
    n = Vector(normal_g).normalized()
    up_h = Vector((0.0, 1.0, 0.0)) if abs(n.y) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_h.cross(n).normalized()
    ty = n.cross(tx).normalized()

    add_torus_ring(bm, center_g, normal_g, radius, radius * 0.14, 12, 5, wheel_mat, wheel_uv, smooth=True)
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        d = tx * math.cos(a) + ty * math.sin(a)
        add_cyl_between(bm, tuple(c + d * (radius * 0.16)), tuple(c + d * (radius * 0.93)), radius * 0.095, radius * 0.085, 6, wheel_mat, wheel_uv, cap_ends=False)
    add_cyl_between(bm, tuple(c - n * stem_len), tuple(c + n * 0.022), radius * 0.18, radius * 0.20, 8, stem_mat, stem_uv)
    add_cyl_between(bm, tuple(c + n * 0.018), tuple(c + n * 0.036), radius * 0.13, radius * 0.13, 6, stem_mat, stem_uv, smooth=False)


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
    """Guaranteed outward normal & un-mirrored text for any facing direction in Godot Y-up!"""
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


def add_bourdon_gauge_3d(
    bm_solid: bmesh.types.BMesh,
    bm_glass: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    outward_g: tuple[float, float, float],
    radius: float,
    depth: float,
    m_idx: dict,
    dial_uv: tuple[float, float, float, float],
) -> None:
    """Deep cylindrical Bourdon gauge housing w/ brass bezel, crisp dial & GaugeGlass cover!"""
    c = Vector(center_g)
    n = Vector(outward_g).normalized()
    # Cylindrical gunmetal gauge case
    add_cyl_between(bm_solid, tuple(c - n * depth), tuple(c), radius, radius * 1.03, 12, m_idx["tisteel"], UV_TI_GUNMETAL)
    # Machined brass front bezel ring
    add_torus_ring(bm_solid, tuple(c + n * 0.003), tuple(n), radius * 0.96, radius * 0.10, 12, 5, m_idx["tisteel"], UV_TI_BRASS)
    # Crisp printed dial face
    add_oriented_disc(bm_solid, tuple(c + n * 0.002), tuple(n), radius * 0.90, 12, m_idx["placards"], dial_uv)
    # Borosilicate GaugeGlass cover pane (separate mesh so cast_shadow = OFF!)
    add_oriented_disc(bm_glass, tuple(c + n * 0.011), tuple(n), radius * 0.90, 12, m_idx["glass"], (0.1, 0.1, 0.9, 0.9))
    # Bottom brass pressure stem & hex nut
    add_cyl_between(bm_solid, (c.x, c.y - radius * 1.02, c.z - n.z * depth * 0.5),
                    (c.x, c.y - radius * 1.55, c.z - n.z * depth * 0.5), 0.014, 0.014, 6, m_idx["tisteel"], UV_TI_BRASS, smooth=False)


def add_lifting_lug(
    bm: bmesh.types.BMesh,
    pos_g: tuple[float, float, float],
    axis_g: str,
    m_idx: dict,
) -> None:
    """Heavy aerospace padeye lifting lug w/ yellow shackle ring & brass clevis pin."""
    x, y, z = pos_g
    # Base gusset plate
    add_box(bm, (x, y + 0.06, z), (0.18, 0.12, 0.12) if axis_g == "z" else (0.12, 0.12, 0.18), m_idx["tisteel"], UV_TI_GUNMETAL)
    # Yellow padeye torus ring
    norm = (0.0, 0.0, 1.0) if axis_g == "z" else (1.0, 0.0, 0.0)
    add_torus_ring(bm, (x, y + 0.17, z), norm, 0.075, 0.022, 10, 5, m_idx["safety"], UV_SAF_YELLOW)
    # Brass clevis pin
    p0 = (x, y + 0.17, z - 0.045) if axis_g == "z" else (x - 0.045, y + 0.17, z)
    p1 = (x, y + 0.17, z + 0.045) if axis_g == "z" else (x + 0.045, y + 0.17, z)
    add_cyl_between(bm, p0, p1, 0.018, 0.018, 6, m_idx["tisteel"], UV_TI_BRASS)


# ---------------------------------------------------------------------------
# SUBSYSTEM 1: HEAVY MODULAR TI-6AL-4V / STRUCTURAL STEEL SKID & CATWALKS
# ---------------------------------------------------------------------------
def build_skid_jacks_catwalks(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    ti = m_idx["tisteel"]
    saf = m_idx["safety"]
    gr = m_idx["grating"]

    # 1. Main Longitudinal W-Flange I-Beams (y in [0.22, 0.54 m], x in [-4.52, +4.52])
    for zb in (-2.46, -1.24, +1.24, +2.46):
        add_ibeam_x(bm, SKID_X0, SKID_X1, 0.22, 0.54, zb, 0.18, ti, UV_TI_DUSTY if abs(zb) > 2.0 else UV_TI_GUNMETAL)

    # 2. Transverse Cross W-Flange I-Beams (z in [-2.46, +2.46])
    for xb in (-4.44, -3.20, -2.18, -1.10, +0.00, +1.10, +2.28, +3.45, +4.44):
        add_ibeam_z(bm, xb, 0.24, 0.52, -2.44, +2.44, 0.16, ti, UV_TI_GUNMETAL)

    # 3. Skid End Bumpers & Heavy Perimeter Rub-Rails (with hazard corner chevrons!)
    add_box(bm, (-4.52, 0.38, 0.0), (0.09, 0.32, 5.06), ti, UV_TI_DUSTY, bevel=0.01)
    add_box(bm, (+4.52, 0.38, 0.0), (0.09, 0.32, 5.06), ti, UV_TI_DUSTY, bevel=0.01)
    # Perimeter safety-yellow kickplate toe-boards along South & North catwalk edges
    add_box(bm, (-1.08, 0.62, -2.53), (6.72, 0.12, 0.028), saf, UV_SAF_HAZARD)
    add_box(bm, (+0.12, 0.62, +2.53), (4.42, 0.12, 0.028), saf, UV_SAF_HAZARD)

    # 4. Perforated Anti-Slip Steel Catwalk Decking (y in [0.54, 0.575])
    # Full main work deck West & Center (x in [-4.48, +2.36], z in [-2.52, +2.52])
    add_box(bm, (-1.06, 0.558, 0.0), (6.84, 0.036, 5.02), gr, UV_GRATE_DECK)
    # East structural under-hopper deck apron (x in [+2.36, +4.48], z in [-2.46, +2.46])
    add_box(bm, (+3.42, 0.548, 0.0), (2.12, 0.032, 4.88), ti, UV_TI_DUSTY)

    # 5. Four Corner Telescoping Leveling Jacks w/ Wide Martian Sand-Pads (STRICTLY y_min = 0.0000 m!)
    jack_corners = [
        (-4.34, -2.72), (-4.34, +2.72),
        (+4.34, -2.72), (+4.34, +2.72),
    ]
    for jx, jz in jack_corners:
        sx = -1.0 if jx < 0 else 1.0
        sz = -1.0 if jz < 0 else 1.0
        # Wide chamfered circular Martian sand-pad strictly flush at y = 0.0000 m! (R = 0.44 -> outer x=+-4.78, z=+-3.16)
        add_cyl_between(bm, (jx, 0.0000, jz), (jx, 0.048, jz), 0.44, 0.41, 12, ti, UV_TI_DUSTY)
        add_cyl_between(bm, (jx, 0.048, jz), (jx, 0.095, jz), 0.34, 0.17, 10, ti, UV_TI_DUSTY)
        # 4 radial stiffening ribs on sand-pad
        for ka in range(4):
            ang = ka * math.pi * 0.5 + math.pi * 0.25
            rx = jx + math.cos(ang) * 0.22
            rz = jz + math.sin(ang) * 0.22
            add_box(bm, (rx, 0.068, rz), (0.28, 0.045, 0.036), ti, UV_TI_GUNMETAL, rot_euler_g=(0.0, math.degrees(ang), 0.0))
        # Spherical ball-socket knuckle & chrome telescoping piston rod
        add_cyl_between(bm, (jx, 0.095, jz), (jx, 0.165, jz), 0.11, 0.11, 8, ti, UV_TI_GUNMETAL)
        add_cyl_between(bm, (jx, 0.165, jz), (jx, 0.460, jz), 0.072, 0.072, 10, ti, UV_TI_STAINLESS)
        # Heavy dark-steel outer hydraulic jack cylinder + yellow safety collar + top drive nut
        add_cyl_between(bm, (jx, 0.360, jz), (jx, 1.040, jz), 0.118, 0.118, 10, ti, UV_TI_GUNMETAL)
        add_cyl_between(bm, (jx, 0.900, jz), (jx, 1.010, jz), 0.126, 0.126, 10, saf, UV_SAF_YELLOW)
        add_cyl_between(bm, (jx, 1.040, jz), (jx, 1.115, jz), 0.065, 0.065, 6, ti, UV_TI_BRASS, smooth=False)
        # Heavy welded outrigger gusset box linking jack barrel cleanly back into corner I-beam!
        add_box(bm, (jx - sx * 0.18, 0.42, jz - sz * 0.16), (0.46, 0.30, 0.38), ti, UV_TI_GUNMETAL)
        add_cyl_between(bm, (jx, 0.92, jz), (jx - sx * 0.34, 0.54, jz - sz * 0.30), 0.042, 0.042, 6, ti, UV_TI_GUNMETAL)

    # 6. Four Heavy Corner Lifting Lugs (Padeyes)
    for lx in (-4.42, +4.42):
        for lz in (-2.44, +2.44):
            add_lifting_lug(bm, (lx, 0.55, lz), "z", m_idx)

    # 7. Safety-Yellow Perimeter Catwalk Handrails (South & North service lanes)
    def build_rail_run(xs_posts: list[float], z_rail: float) -> None:
        y_top = DECK_Y + 1.06  # 1.62 m
        y_mid = DECK_Y + 0.54  # 1.10 m
        for xp in xs_posts:
            # Bolted base flange
            add_box(bm, (xp, DECK_Y + 0.015, z_rail), (0.095, 0.030, 0.095), ti, UV_TI_GUNMETAL)
            # Dark gunmetal vertical stanchion post
            add_cyl_between(bm, (xp, DECK_Y + 0.025, z_rail), (xp, y_top, z_rail), 0.020, 0.020, 6, ti, UV_TI_GUNMETAL)
            # Yellow clamp knuckles
            add_cyl_between(bm, (xp, y_mid - 0.022, z_rail), (xp, y_mid + 0.022, z_rail), 0.028, 0.028, 6, saf, UV_SAF_YELLOW)
            add_cyl_between(bm, (xp, y_top - 0.022, z_rail), (xp, y_top + 0.022, z_rail), 0.028, 0.028, 6, saf, UV_SAF_YELLOW)
        # Continuous horizontal yellow tubular top & mid rails
        add_cyl_between(bm, (xs_posts[0] - 0.02, y_top, z_rail), (xs_posts[-1] + 0.02, y_top, z_rail), 0.022, 0.022, 6, saf, UV_SAF_YELLOW)
        add_cyl_between(bm, (xs_posts[0] - 0.02, y_mid, z_rail), (xs_posts[-1] + 0.02, y_mid, z_rail), 0.018, 0.018, 6, saf, UV_SAF_YELLOW)

    # South railing: West segment [-4.38..-2.62] (clear of Meltwater Manifold), Mid segment [-0.36..+1.05] (SCADA sits at -1.75..-0.45), East stub [+1.95..+2.36]
    build_rail_run([-4.38, -3.50, -2.65], -2.50)
    build_rail_run([-0.35, +0.35, +1.05], -2.50)
    build_rail_run([+1.95, +2.35], -2.50)
    # North railing: Center segment [-2.05..+1.15] (clear of NW Tailings Chute), East stub [+2.02..+2.36]
    build_rail_run([-2.05, -1.00, +0.05, +1.15], +2.50)
    build_rail_run([+2.02, +2.35], +2.50)

    # 8. Grated Steel Access Steps (South & North, stringer feet flush at y = 0.0000 m!)
    def build_access_stairs(x_center: float, z_deck_edge: float, dir_z: float, width: float = 0.86) -> None:
        hw = width * 0.5
        z_bot = z_deck_edge + dir_z * 0.56  # Foot outer edge = 3.08 + 0.07 = +-3.15 m (strictly inside +-3.20!)
        # 2 sloped steel side stringers + floor-flush base feet at y = 0.0000 m!
        for sx in (-1.0, 1.0):
            x_s = x_center + sx * hw
            # Ground footpad strictly y = 0.0000
            add_box(bm, (x_s, 0.016, z_bot), (0.09, 0.032, 0.14), ti, UV_TI_DUSTY)
            # Sloped stringer beam
            add_cyl_between(bm, (x_s, 0.04, z_bot), (x_s, DECK_Y - 0.04, z_deck_edge), 0.038, 0.038, 6, ti, UV_TI_GUNMETAL, smooth=False)
            # Angled safety-yellow stair handrail
            add_cyl_between(bm, (x_s, 0.02, z_bot), (x_s, 0.96, z_bot), 0.018, 0.018, 6, ti, UV_TI_GUNMETAL)
            add_cyl_between(bm, (x_s, 0.96, z_bot), (x_s, DECK_Y + 1.06, z_deck_edge), 0.021, 0.021, 6, saf, UV_SAF_YELLOW)
            add_cyl_between(bm, (x_s, 0.52, z_bot), (x_s, DECK_Y + 0.54, z_deck_edge), 0.017, 0.017, 6, saf, UV_SAF_YELLOW)
        # 3 perforated grated stair treads w/ yellow anti-slip nosing strip
        for si in range(3):
            ty = 0.12 + si * 0.165
            tz = z_bot - dir_z * (0.08 + si * 0.175)
            add_box(bm, (x_center, ty, tz), (width - 0.04, 0.032, 0.18), gr, UV_GRATE_DECK)
            add_box(bm, (x_center, ty + 0.006, tz + dir_z * 0.088), (width - 0.04, 0.022, 0.022), saf, UV_SAF_YELLOW)

    build_access_stairs(+1.50, -2.52, -1.0, width=0.86)
    build_access_stairs(+1.58, +2.52, +1.0, width=0.84)


# ---------------------------------------------------------------------------
# SUBSYSTEM 2: EAST GRIZZLY FEED HOPPER & 200 mbar DOUBLE-FLAP PRESSURE LOCK
# ---------------------------------------------------------------------------
def build_east_hopper_and_airlock(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    ti = m_idx["tisteel"]
    saf = m_idx["safety"]
    gr = m_idx["grating"]
    pl = m_idx["placards"]

    # 1. Slanted AR400 Hardened-Steel 3.4 m (N-S) x 2.3 m (E-W) Dump Hopper
    #    East rim strictly y = 1.150 m (clears CON-HAUL-01 52-deg rear dump lip!)
    #    Side spill cheeks rise slightly westward to y = 1.48 m so permafrost funnels cleanly in!
    x_top_e, x_top_w = 4.68, 2.46
    z_top_s, z_top_n = -1.68, +1.68
    x_bot_e, x_bot_w = 4.08, 2.86
    z_bot_s, z_bot_n = -0.78, +0.78
    y_bot = 0.62
    y_rim_e = HOPPER_RIM_Y     # 1.150 m exact!
    y_rim_w = 1.46             # Elevated West backsplash lip

    def add_hopper_wall(p0, p1, p2, p3, thick: float, mat_i: int, uv_r) -> None:
        """Builds a solid thickened slanted steel hopper plate between 4 Godot corners."""
        v_pts = [Vector(p) for p in (p0, p1, p2, p3)]
        n_out = (v_pts[1] - v_pts[0]).cross(v_pts[2] - v_pts[0]).normalized()
        pts_in = [p - n_out * thick for p in v_pts]
        vo = [bm.verts.new(gvec(p.x, p.y, p.z)) for p in v_pts]
        vi = [bm.verts.new(gvec(p.x, p.y, p.z)) for p in pts_in]
        fs = [
            bm.faces.new(vo),
            bm.faces.new(list(reversed(vi))),
            bm.faces.new([vo[0], vi[0], vi[1], vo[1]]),
            bm.faces.new([vo[1], vi[1], vi[2], vo[2]]),
            bm.faces.new([vo[2], vi[2], vi[3], vo[3]]),
            bm.faces.new([vo[3], vi[3], vi[0], vo[0]]),
        ]
        for f in fs:
            f.material_index = mat_i
            f.smooth = False
        bmesh.ops.recalc_face_normals(bm, faces=fs)
        _uv_box_project(bm, fs, uv_r)

    # 4 Slanted Hopper Chute Plates
    # East front apron wall (low dump lip y = 1.150 m!)
    add_hopper_wall((x_bot_e, y_bot, z_bot_s), (x_bot_e, y_bot, z_bot_n),
                    (x_top_e, y_rim_e, z_top_n), (x_top_e, y_rim_e, z_top_s), 0.055, ti, UV_TI_GUNMETAL)
    # West backsplash wall
    add_hopper_wall((x_bot_w, y_bot, z_bot_n), (x_bot_w, y_bot, z_bot_s),
                    (x_top_w, y_rim_w, z_top_s), (x_top_w, y_rim_w, z_top_n), 0.055, ti, UV_TI_GUNMETAL)
    # South slanted cheek wall
    add_hopper_wall((x_bot_w, y_bot, z_bot_s), (x_bot_e, y_bot, z_bot_s),
                    (x_top_e, y_rim_e, z_top_s), (x_top_w, y_rim_w, z_top_s), 0.055, ti, UV_TI_GUNMETAL)
    # North slanted cheek wall
    add_hopper_wall((x_bot_e, y_bot, z_bot_n), (x_bot_w, y_bot, z_bot_n),
                    (x_top_w, y_rim_w, z_top_n), (x_top_e, y_rim_e, z_top_n), 0.055, ti, UV_TI_GUNMETAL)

    # Heavy AR400 Wear-Liner Rim Collar (yellow-black hazard trim along East dump lip!)
    add_box(bm, (x_top_e + 0.01, y_rim_e - 0.035, 0.0), (0.09, 0.075, 3.44), saf, UV_SAF_HAZARD, bevel=0.01)
    add_box(bm, (x_top_w - 0.01, y_rim_w - 0.035, 0.0), (0.09, 0.075, 3.44), ti, UV_TI_AR400, bevel=0.01)
    for sz_s in (-1.0, 1.0):
        add_cyl_between(bm, (x_top_w, y_rim_w - 0.03, sz_s * 1.69), (x_top_e, y_rim_e - 0.03, sz_s * 1.69), 0.045, 0.045, 6, saf, UV_SAF_YELLOW, smooth=False)

    # External welded vertical gusset buttresses supporting hopper onto East skid I-beams
    for gz in (-1.20, -0.45, +0.45, +1.20):
        add_box(bm, (4.38, 0.80, gz), (0.28, 0.56, 0.055), ti, UV_TI_DUSTY)
    for gx in (2.82, 3.50, 4.18):
        for sz_s in (-1.0, 1.0):
            add_box(bm, (gx, 0.84, sz_s * 1.28), (0.06, 0.62, 0.42), ti, UV_TI_GUNMETAL)

    # Frost-Crusted Permafrost Ice-Regolith Fines Bed nested inside lower hopper throat (no hollow void!)
    add_box(bm, (3.50, 0.88, 0.0), (1.36, 0.24, 1.72), gr, UV_GRATE_ICEBED, bevel=0.04)

    # 2. Heavy 100 mm Steel Grizzly Cobble-Bar Grate (16 parallel wear-steel bars dusted w/ frost/regolith!)
    #    Sloped gently from West (y=1.34) down to East dump lip (y=1.12)
    n_bars = 16
    for bi in range(n_bars):
        zb = -1.50 + bi * (3.00 / (n_bars - 1))  # ~200 mm pitch, ~140 mm bar spacing -> 100-120 mm clear cobble slot!
        add_cyl_between(bm, (x_top_w + 0.06, 1.35, zb), (x_top_e - 0.06, 1.125, zb), 0.034, 0.034, 6, ti, UV_TI_AR400, smooth=False)
    # 3 Heavy Transverse Grizzly Tie-Bars & Spacer Sleeves
    for tx_f in (0.22, 0.52, 0.82):
        gx_t = x_top_w + tx_f * (x_top_e - x_top_w)
        gy_t = 1.35 + tx_f * (1.125 - 1.35) - 0.030
        add_cyl_between(bm, (gx_t, gy_t, -1.62), (gx_t, gy_t, +1.62), 0.024, 0.024, 8, ti, UV_TI_GUNMETAL)

    # 3. Yellow-Black Chevron Dump Guide Bumpers & Hauler Wheel-Stops (East Face x = +4.65..+4.78, flush y = 0.0000!)
    #    Ground-level hauler rear-tire stop rail strictly sitting on y = 0.0000 m!
    add_box(bm, (4.70, 0.14, 0.0), (0.16, 0.28, 3.56), saf, UV_SAF_HAZARD, bevel=0.018)
    add_box(bm, (4.60, 0.04, 0.0), (0.34, 0.08, 3.68), ti, UV_TI_DUSTY)
    # Twin Vertical Corner Dump-Guide Bollards flanking hopper mouth (gunmetal post + bold yellow bumper collars!)
    for sz_s in (-1.0, 1.0):
        add_box(bm, (4.68, 0.62, sz_s * 1.88), (0.16, 1.24, 0.18), ti, UV_TI_GUNMETAL, bevel=0.012)
        add_box(bm, (4.68, 1.04, sz_s * 1.88), (0.18, 0.22, 0.20), saf, UV_SAF_YELLOW)
        add_box(bm, (4.68, 0.56, sz_s * 1.88), (0.18, 0.16, 0.20), saf, UV_SAF_YELLOW)
        add_box(bm, (4.68, 0.03, sz_s * 1.88), (0.24, 0.06, 0.26), ti, UV_TI_DUSTY)
        # Amber guide reflector cap on bollard top
        add_box(bm, (4.68, 1.26, sz_s * 1.88), (0.14, 0.06, 0.16), pl, UV_EMI_AMBER)

    # Sculpted Frost-Crusted Permafrost Cobble Chunks resting on/between the Grizzly Bars!
    for cx_c, cy_c, cz_c, sc_c, ry_c in [
        (3.85, 1.23, -0.72, (0.24, 0.14, 0.19), 22.0),
        (3.42, 1.28, +0.48, (0.28, 0.16, 0.22), -35.0),
        (4.12, 1.20, +0.12, (0.22, 0.13, 0.18), 48.0),
        (3.15, 1.32, -0.25, (0.25, 0.15, 0.21), 15.0),
    ]:
        add_box(bm, (cx_c, cy_c, cz_c), sc_c, gr, UV_GRATE_ICEBED, bevel=0.045, rot_euler_g=(14.0, ry_c, 8.0))

    # 4. Motorized 200 mbar Double-Flap Elastomeric Pressure Airlock Housing (x in [+2.15, +3.02])
    #    Seals the atmospheric Mars grizzly hopper from the pressurized 200 mbar rotary melt drum!
    #    Lower horizontal transfer box under hopper throat -> inclined pressure-lock throat -> Drum East Inlet!
    add_box(bm, (3.12, 0.72, 0.0), (0.98, 0.34, 0.96), ti, UV_TI_GUNMETAL, bevel=0.02)
    # Main Double-Flap Pressure Lock Chamber (angled 28 deg upward from hopper throat into Drum East end x=+2.20, y=1.85)
    add_box(bm, (2.58, 1.46, 0.0), (0.76, 1.18, 0.92), ti, UV_TI_GUNMETAL, bevel=0.025)
    # Upper & Lower Bolted Elastomeric EPDM Pressure-Seal Collar Bands (the "Double-Flap" stages!)
    for y_flap in (1.14, 1.72):
        add_box(bm, (2.58, y_flap, 0.0), (0.84, 0.12, 1.00), ti, UV_TI_EPDM, bevel=0.01)
        add_box(bm, (2.58, y_flap + 0.075, 0.0), (0.86, 0.036, 1.02), ti, UV_TI_STAINLESS)
        add_box(bm, (2.58, y_flap - 0.075, 0.0), (0.86, 0.036, 1.02), ti, UV_TI_STAINLESS)
        # Pinch-zone yellow-black stripe on flap housing ribs
        add_box(bm, (2.58, y_flap, -0.515), (0.68, 0.06, 0.025), saf, UV_SAF_HAZARD)
        add_box(bm, (2.58, y_flap, +0.515), (0.68, 0.06, 0.025), saf, UV_SAF_HAZARD)

        # Dual External Motorized Flap Actuators & Crank Linkages (South & North sides of each flap stage!)
        for sz_a in (-1.0, 1.0):
            # Actuator cylinder body
            add_cyl_between(bm, (2.58, y_flap, sz_a * 0.50), (2.58, y_flap, sz_a * 0.80), 0.088, 0.082, 10, ti, UV_TI_GUNMETAL)
            add_cyl_between(bm, (2.58, y_flap, sz_a * 0.78), (2.58, y_flap, sz_a * 0.88), 0.094, 0.094, 10, saf, UV_SAF_YELLOW)
            # Counterweight / flap position indicator arm
            add_cyl_between(bm, (2.58, y_flap, sz_a * 0.88), (2.76, y_flap - 0.12, sz_a * 0.90), 0.024, 0.024, 8, ti, UV_TI_STAINLESS)
            add_cyl_between(bm, (2.76, y_flap - 0.12, sz_a * 0.86), (2.76, y_flap - 0.12, sz_a * 0.94), 0.055, 0.055, 10, ti, UV_TI_BRASS)

    # Flanged Sealed Transition Breeching into East Face of Rotary Melt Auger Drum (x = +2.20, y = 1.85)
    add_cyl_between(bm, (2.55, 1.82, 0.0), (2.18, DRUM_Y, 0.0), 0.42, 0.46, 16, ti, UV_TI_STAINLESS)
    add_bolted_flange(bm, (2.22, DRUM_Y, 0.0), (-1.0, 0.0, 0.0), 0.44, 0.54, 0.055, 12, ti, UV_TI_GUNMETAL, ti, UV_TI_STAINLESS, segs=16)

    # Steam Pressure Equalization Line looping from Drum Dome to Double-Flap Interspace (200 mbar balance!)
    add_swept_pipe(bm, [(2.58, 1.44, -0.46), (2.58, 1.44, -0.68), (2.58, 2.38, -0.68), (1.92, 2.52, -0.22)], 0.030, 8, ti, UV_TI_STAINLESS)

    # Crisp GDI+ Hopper & 200 mbar Vapor Lock Placard mounted on East-South cheek (clearly legible in Hero 3/4 view!)
    add_box(bm, (3.48, 0.96, -1.68), (1.12, 0.36, 0.036), ti, UV_TI_GUNMETAL, bevel=0.008)
    add_oriented_placard(bm, (3.48, 0.96, -1.702), (0.0, 0.0, -1.0), 1.06, 0.32, pl, UV_PL_HOPPER_LOCK)


# ---------------------------------------------------------------------------
# SUBSYSTEM 3: SYLTHERM-XLT JACKETED ROTARY MELT AUGER DRUM & FSP-3 FLANGES
# ---------------------------------------------------------------------------
def build_rotary_melt_drum_and_fsp_flanges(bm: bmesh.types.BMesh, m_idx: dict) -> None:
    ti = m_idx["tisteel"]
    mli = m_idx["goldmli"]
    saf = m_idx["safety"]
    pl = m_idx["placards"]

    # 1. Quilted Crinkled Gold Kapton MLI + Pyrogel Jacketed Rotary Drum (dia 1.35 m x 4.40 m, x in [-2.20, +2.20])
    #    Built as multi-station pillowed cylinder with crisp crimp indents under each retention strap!
    strap_xs = [-1.85, -1.10, -0.35, +0.35, +1.10, +1.85]
    # Axial profile stations (x, radius_scale)
    x_stations = [-2.16, -2.08]
    r_scales   = [0.92, 0.985]
    for k in range(len(strap_xs)):
        sx = strap_xs[k]
        x_stations.extend([sx - 0.05, sx, sx + 0.05])
        r_scales.extend([1.005, 0.978, 1.005])
        if k < len(strap_xs) - 1:
            mx = 0.5 * (sx + strap_xs[k + 1])
            x_stations.append(mx)
            r_scales.append(1.015)  # Subtle pillowed aerogel loft between straps!
    x_stations.extend([+2.08, +2.16])
    r_scales.extend([0.985, 0.92])

    segs_c = 22
    rings = []
    for xs, rs in zip(x_stations, r_scales):
        r_loc = DRUM_R * rs
        ring = []
        for s in range(segs_c):
            # Angle starting at South-bottom (-Z) so stencil wraps cleanly across South-facing side!
            ang = -math.pi * 0.5 + 2.0 * math.pi * s / segs_c
            gy = DRUM_Y + math.sin(ang) * r_loc
            gz = -math.cos(ang) * r_loc
            ring.append(bm.verts.new(gvec(xs, gy, gz)))
        rings.append(ring)

    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = UV_MLI_GOLD_CLEAN
    du, dv = u1 - u0, v1 - v0
    drum_faces = []
    for r in range(len(rings) - 1):
        ut0 = (x_stations[r] - DRUM_X0) / (DRUM_X1 - DRUM_X0)
        ut1 = (x_stations[r + 1] - DRUM_X0) / (DRUM_X1 - DRUM_X0)
        for s in range(segs_c):
            ns = (s + 1) % segs_c
            f = bm.faces.new([rings[r][s], rings[r + 1][s], rings[r + 1][ns], rings[r][ns]])
            f.material_index = mli
            f.smooth = True
            drum_faces.append(f)
            vt0 = s / segs_c
            vt1 = (s + 1) / segs_c
            # Map upper-South drum shoulder (strictly ABOVE the two inspection hatches!) onto Gold MLI stencil!
            if 0.34 <= (0.5 * (vt0 + vt1)) <= 0.50 and 0.14 <= (0.5 * (ut0 + ut1)) <= 0.86:
                su0, sv0, su1, sv1 = UV_MLI_GOLD_STENCIL
                # Map u left-to-right when viewed from South (-Z) -> viewer's left is +X, right is -X!
                lu0 = su0 + (1.0 - (ut0 - 0.14) / 0.72) * (su1 - su0)
                lu1 = su0 + (1.0 - (ut1 - 0.14) / 0.72) * (su1 - su0)
                lv0 = sv0 + ((vt0 - 0.34) / 0.16) * (sv1 - sv0)
                lv1 = sv0 + ((vt1 - 0.34) / 0.16) * (sv1 - sv0)
                uvs = [(lu0, lv0), (lu1, lv0), (lu1, lv1), (lu0, lv1)]
            else:
                uvs = [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt0 * dv),
                       (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut0 * du, v0 + vt1 * dv)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=drum_faces)

    # Heavy Stainless Bolted End Bulkheads (West x=-2.20 & East x=+2.20)
    add_cyl_between(bm, (-2.22, DRUM_Y, 0.0), (-2.12, DRUM_Y, 0.0), DRUM_R * 0.94, DRUM_R * 0.97, 20, ti, UV_TI_STAINLESS)
    add_cyl_between(bm, (+2.12, DRUM_Y, 0.0), (+2.22, DRUM_Y, 0.0), DRUM_R * 0.97, DRUM_R * 0.94, 20, ti, UV_TI_STAINLESS)

    # 2. Six Stainless Steel MLI Retention Straps w/ Tensioning Turnbuckle Clasps
    for sx in strap_xs:
        add_cyl_between(bm, (sx - 0.024, DRUM_Y, 0.0), (sx + 0.024, DRUM_Y, 0.0), DRUM_R * 1.016, DRUM_R * 1.016, 22, ti, UV_TI_STAINLESS)
        # Tensioning buckle latch block on South-lower side
        add_box(bm, (sx, DRUM_Y - 0.18, -(DRUM_R + 0.022)), (0.065, 0.12, 0.055), ti, UV_TI_GUNMETAL)
        add_cyl_between(bm, (sx, DRUM_Y - 0.23, -(DRUM_R + 0.04)), (sx, DRUM_Y - 0.13, -(DRUM_R + 0.04)), 0.014, 0.014, 6, ti, UV_TI_BRASS)

    # 3. Heavy Cast Trunnion Drive Rings (x = -1.48 & +1.48) + Paired Roller Cradles anchored to Skid!
    for tx in (-1.48, +1.48):
        # Thick machined steel tire ring encircling drum
        add_cyl_between(bm, (tx - 0.11, DRUM_Y, 0.0), (tx + 0.11, DRUM_Y, 0.0), 0.742, 0.742, 22, ti, UV_TI_GUNMETAL)
        add_cyl_between(bm, (tx - 0.13, DRUM_Y, 0.0), (tx - 0.10, DRUM_Y, 0.0), 0.768, 0.768, 22, ti, UV_TI_STAINLESS)
        add_cyl_between(bm, (tx + 0.10, DRUM_Y, 0.0), (tx + 0.13, DRUM_Y, 0.0), 0.768, 0.768, 22, ti, UV_TI_STAINLESS)
        # Paired Trunnion Support Rollers (at +-38 deg below centerline -> z = +-0.58, y = 1.10)
        for sz_r in (-1.0, 1.0):
            rz = sz_r * 0.58
            ry = 1.11
            add_cyl_between(bm, (tx - 0.10, ry, rz), (tx + 0.10, ry, rz), 0.215, 0.215, 14, ti, UV_TI_STAINLESS)
            add_cyl_between(bm, (tx - 0.16, ry, rz), (tx + 0.16, ry, rz), 0.068, 0.068, 8, ti, UV_TI_GUNMETAL)
            # Twin Pillow-Block Bearing Pedestals + Bolted A-Frame Saddle Base resting on DECK_Y = 0.56!
            for dx_b in (-0.145, +0.145):
                add_box(bm, (tx + dx_b, 0.84, rz), (0.095, 0.56, 0.34), ti, UV_TI_GUNMETAL)
            add_box(bm, (tx, 0.62, rz), (0.44, 0.12, 0.52), ti, UV_TI_DUSTY)
        # Central cross-tie beam linking South & North trunnion cradles
        add_box(bm, (tx, 0.70, 0.0), (0.32, 0.26, 0.92), ti, UV_TI_GUNMETAL)

    # 4. East-End Machined Girth Gear Ring (x = +1.96) + Harmonic-Drive Electric Gearmotor!
    gx_ring = +1.96
    add_cyl_between(bm, (gx_ring - 0.075, DRUM_Y, 0.0), (gx_ring + 0.075, DRUM_Y, 0.0), 0.755, 0.755, 20, ti, UV_TI_GUNMETAL)
    for gt in range(16):
        a = 2.0 * math.pi * gt / 16
        add_box(bm, (gx_ring, DRUM_Y + math.sin(a) * 0.768, math.cos(a) * 0.768), (0.13, 0.045, 0.045), ti, UV_TI_STAINLESS, rot_euler_g=(math.degrees(a), 0.0, 0.0))

    # Harmonic-Drive Electric Gearmotor Assembly on East-South Deck (x in [+1.25, +2.06], z = -1.04)
    # Heavy motor pedestal anchored on DECK_Y = 0.56
    add_box(bm, (1.66, 0.80, -1.02), (0.86, 0.48, 0.54), ti, UV_TI_GUNMETAL)
    # Harmonic reduction gearbox housing coupled up to pinion gear meshing girth ring!
    add_cyl_between(bm, (1.84, 1.24, -0.94), (2.06, 1.24, -0.94), 0.21, 0.19, 12, ti, UV_TI_GUNMETAL)
    add_cyl_between(bm, (1.88, 1.24, -0.94), (2.04, 1.38, -0.68), 0.13, 0.13, 10, ti, UV_TI_STAINLESS)  # Pinion shaft shroud
    # Finned Electric Drive Motor Barrel (x in [+1.26, +1.84], y = 1.24, z = -0.94)
    add_cyl_between(bm, (1.26, 1.24, -0.94), (1.84, 1.24, -0.94), 0.20, 0.20, 12, ti, UV_TI_GUNMETAL)
    for fi in range(8):
        fa = 2.0 * math.pi * fi / 8
        add_box(bm, (1.55, 1.24 + math.sin(fa) * 0.215, -0.94 + math.cos(fa) * 0.215), (0.48, 0.024, 0.024), ti, UV_TI_STAINLESS, rot_euler_g=(math.degrees(fa), 0.0, 0.0))
    # Motor cooling fan cowl (safety yellow) & top HV terminal box
    add_cyl_between(bm, (1.16, 1.24, -0.94), (1.27, 1.24, -0.94), 0.195, 0.205, 12, saf, UV_SAF_YELLOW)
    add_box(bm, (1.56, 1.50, -0.94), (0.20, 0.14, 0.18), ti, UV_TI_GUNMETAL)

    # 5. Two Bolted Pressure Inspection Hatches on South Face of Drum (x = -0.72 & +0.72)
    for hx in (-0.72, +0.72):
        # Angled slightly upward (22 deg) facing South (-Z)
        hy = DRUM_Y + 0.24
        hz = -(DRUM_R * 0.93)
        # Flanged hatch collar protruding cleanly through Gold MLI
        add_cyl_between(bm, (hx, hy - 0.03, hz + 0.08), (hx, hy + 0.025, hz - 0.085), 0.23, 0.21, 12, ti, UV_TI_STAINLESS)
        # Dark EPDM seal ring & domed bolted cover lid
        add_cyl_between(bm, (hx, hy + 0.025, hz - 0.085), (hx, hy + 0.038, hz - 0.108), 0.215, 0.215, 12, ti, UV_TI_EPDM)
        add_cyl_between(bm, (hx, hy + 0.038, hz - 0.108), (hx, hy + 0.056, hz - 0.138), 0.22, 0.185, 12, ti, UV_TI_GUNMETAL)
        # Yellow safety swing-bar handle & 6 perimeter bolts
        add_cyl_between(bm, (hx - 0.10, hy + 0.068, hz - 0.155), (hx + 0.10, hy + 0.068, hz - 0.155), 0.016, 0.016, 6, saf, UV_SAF_YELLOW)
        for kb in range(6):
            ba = 2.0 * math.pi * kb / 6
            bx = hx + math.cos(ba) * 0.175
            by = hy + 0.045 + math.sin(ba) * 0.160
            bz = hz - 0.125 + math.sin(ba) * 0.055
            add_cyl_between(bm, (bx, by, bz), (bx, by + 0.008, bz - 0.022), 0.014, 0.013, 6, ti, UV_TI_BRASS, smooth=False)

    # 6. Overhead Structural Pipe Bridge & Hero South Gantry Banner (clean light aerospace frame!)
    #    4 slender stanchions at x = -2.14, +2.14; z = -1.48, +1.48 rising to y = 3.04 m
    for px in (-2.14, +2.14):
        for pz in (-1.48, +1.48):
            add_box(bm, (px, 1.80, pz), (0.11, 2.48, 0.11), ti, UV_TI_GUNMETAL, bevel=0.01)
            add_box(bm, (px, DECK_Y + 0.04, pz), (0.20, 0.08, 0.20), ti, UV_TI_DUSTY)
        # Transverse top portal beam
        add_box(bm, (px, 3.00, 0.0), (0.11, 0.11, 3.08), ti, UV_TI_GUNMETAL, bevel=0.01)
    # Longitudinal top side rails (safety yellow trim!)
    for pz in (-1.48, +1.48):
        add_box(bm, (0.0, 3.00, pz), (4.38, 0.10, 0.10), ti, UV_TI_GUNMETAL, bevel=0.01)
        add_box(bm, (0.0, 3.07, pz), (4.38, 0.042, 0.045), saf, UV_SAF_YELLOW)
    # Diagonal top wind-bracing struts
    add_cyl_between(bm, (-2.10, 3.00, -1.42), (-0.70, 3.00, +1.42), 0.025, 0.025, 6, ti, UV_TI_STAINLESS)
    add_cyl_between(bm, (+2.10, 3.00, -1.42), (+0.70, 3.00, +1.42), 0.025, 0.025, 6, ti, UV_TI_STAINLESS)

    # Prominent Overhead Hero Plant Nameplate mounted on South Portal Beam (legible from East 3/4 & South views!)
    add_box(bm, (0.18, 2.86, -1.53), (2.54, 0.52, 0.055), ti, UV_TI_GUNMETAL, bevel=0.01)
    add_oriented_placard(bm, (0.18, 2.86, -1.562), (0.0, 0.0, -1.0), 2.44, 0.46, pl, UV_PL_HERO_BANNER)
    # Second Hero Banner on North Portal Beam for 360-degree legibility!
    add_box(bm, (0.18, 2.86, +1.53), (2.54, 0.52, 0.055), ti, UV_TI_GUNMETAL, bevel=0.01)
    add_oriented_placard(bm, (0.18, 2.86, +1.562), (0.0, 0.0, +1.0), 2.44, 0.46, pl, UV_PL_HERO_BANNER)

    # 7. West-Facing FSP-3 Syltherm-XLT Thermal Supply (Orange) & Return (Blue) Pipe Flanges at x = -4.75, z = 0.0!
    #    Orange Supply IN  : (-4.750, 0.540, -0.220) w/ Crimson-Red isolation handwheel
    #    Blue   Return OUT : (-4.750, 0.540, +0.220) w/ Machined Brass isolation handwheel
    # Heavy bolted West thermal manifold bulkhead support bracket anchored to West I-beam
    add_box(bm, (-4.52, 0.54, 0.0), (0.12, 0.46, 0.96), ti, UV_TI_GUNMETAL, bevel=0.012)
    add_box(bm, (-4.38, 0.30, 0.0), (0.28, 0.16, 0.88), ti, UV_TI_DUSTY)

    # Orange Syltherm-XLT Supply Flange & Pipe Loop -> West Rotary Union on Drum!
    sx_f, sy_f, sz_f = SOCKET_SYLTHERM_SUPPLY_W
    add_bolted_flange(bm, (sx_f, sy_f, sz_f), (-1.0, 0.0, 0.0), 0.082, 0.145, 0.042, 8, ti, UV_TI_GUNMETAL, ti, UV_TI_STAINLESS)
    # Valve body + Crimson-Red isolation handwheel facing upward/West-outward!
    add_cyl_between(bm, (-4.71, sy_f, sz_f), (-4.28, sy_f, sz_f), 0.082, 0.082, 12, saf, UV_SAF_ORANGE)
    add_cyl_between(bm, (-4.42, sy_f - 0.06, sz_f), (-4.42, sy_f + 0.18, sz_f), 0.075, 0.055, 10, ti, UV_TI_STAINLESS)
    add_spoked_handwheel(bm, (-4.42, sy_f + 0.28, sz_f), (0.0, 1.0, 0.0), 0.155, saf, UV_SAF_RED, ti, UV_TI_BRASS, stem_len=0.11)
    # Swept insulated Orange Supply Pipe routing cleanly outside Settling Tank South wall (z = -0.99, ZERO clipping!)
    add_swept_pipe(bm, [
        (-4.30, sy_f, sz_f),
        (-4.22, 0.82, -0.58),
        (-4.22, 1.98, -0.99),
        (-2.42, 1.98, -0.99),
        (-2.36, DRUM_Y + 0.13, -0.14),
        (-2.20, DRUM_Y + 0.13, -0.14),
    ], 0.072, 8, saf, UV_SAF_ORANGE)

    # Blue Syltherm-XLT Return Flange & Pipe Loop <- West Rotary Union on Drum!
    rx_f, ry_f, rz_f = SOCKET_SYLTHERM_RETURN_W
    add_bolted_flange(bm, (rx_f, ry_f, rz_f), (-1.0, 0.0, 0.0), 0.082, 0.145, 0.042, 8, ti, UV_TI_GUNMETAL, ti, UV_TI_STAINLESS)
    add_cyl_between(bm, (-4.71, ry_f, rz_f), (-4.28, ry_f, rz_f), 0.082, 0.082, 12, saf, UV_SAF_BLUE)
    add_cyl_between(bm, (-4.42, ry_f - 0.06, rz_f), (-4.42, ry_f + 0.18, rz_f), 0.075, 0.055, 10, ti, UV_TI_STAINLESS)
    add_spoked_handwheel(bm, (-4.42, ry_f + 0.28, rz_f), (0.0, 1.0, 0.0), 0.155, ti, UV_TI_BRASS, ti, UV_TI_STAINLESS, stem_len=0.11)
    # Swept insulated Blue Return Pipe stacked neatly below Orange Supply outside Settling Tank wall (z = -0.99, ZERO clipping!)
    add_swept_pipe(bm, [
        (-4.30, ry_f, rz_f),
        (-4.22, 0.72, +0.22),
        (-4.22, 1.72, -0.99),
        (-2.42, 1.72, -0.99),
        (-2.36, DRUM_Y - 0.13, +0.14),
        (-2.20, DRUM_Y - 0.13, +0.14),
    ], 0.072, 8, saf, UV_SAF_BLUE)
    # Twin Stainless Pipe-Rack Standoff Clamps anchoring Orange/Blue headers cleanly to Settling Tank South face!
    for cx_p in (-3.80, -3.05):
        add_box(bm, (cx_p, 1.85, -0.95), (0.06, 0.42, 0.18), ti, UV_TI_STAINLESS)

    # Dual Rotary Thermal Union Hub mounted on West Drum Endcap (x = -2.38..-2.20)
    add_cyl_between(bm, (-2.44, DRUM_Y, 0.0), (-2.18, DRUM_Y, 0.0), 0.26, 0.29, 14, ti, UV_TI_STAINLESS)
    add_bolted_flange(bm, (-2.44, DRUM_Y, 0.0), (-1.0, 0.0, 0.0), 0.18, 0.28, 0.045, 8, ti, UV_TI_GUNMETAL, ti, UV_TI_BRASS)

    # Crisp CAUTION HOT THERMAL FLUID Placard mounted directly above West FSP-3 Flange Header (facing West -X!)
    add_box(bm, (-4.46, 1.24, 0.0), (0.045, 0.34, 1.02), ti, UV_TI_GUNMETAL, bevel=0.008)
    add_oriented_placard(bm, (-4.488, 1.24, 0.0), (-1.0, 0.0, 0.0), 0.96, 0.30, pl, UV_PL_HOT_FLUID)
    # Support stanchions holding West placard onto bulkhead
    for pz_s in (-0.38, +0.38):
        add_cyl_between(bm, (-4.46, 0.72, pz_s), (-4.46, 1.08, pz_s), 0.020, 0.020, 6, ti, UV_TI_GUNMETAL)


# ---------------------------------------------------------------------------
# SUBSYSTEM 4: GRAVITY SETTLING SUMP, DUAL HYDROCYCLONE TOWER, DEWATERING
#              SCREEN, VAPOR CONDENSER STACK (y_top = 3.8500 m) & TAILINGS CHUTE
# ---------------------------------------------------------------------------
def build_west_separator_condenser_and_tailings(bm: bmesh.types.BMesh, bm_beacon: bmesh.types.BMesh, m_idx: dict) -> None:
    ti = m_idx["tisteel"]
    mli = m_idx["goldmli"]
    saf = m_idx["safety"]
    gr = m_idx["grating"]
    pl = m_idx["placards"]

    # 1. Baffled Gravity Settling Sump Tank (x in [-4.05, -2.50], z in [-0.88, +0.58], y in [0.58, 1.56])
    add_box(bm, (-3.28, 1.07, -0.15), (1.52, 0.96, 1.44), ti, UV_TI_GUNMETAL, bevel=0.022)
    # Bolted Stainless Top Cover Plate & Vertical Side Stiffener Ribs
    add_box(bm, (-3.28, 1.57, -0.15), (1.58, 0.048, 1.50), ti, UV_TI_STAINLESS, bevel=0.008)
    for rx in (-3.85, -3.28, -2.72):
        add_box(bm, (rx, 1.07, -0.89), (0.06, 0.88, 0.06), ti, UV_TI_STAINLESS)
        add_box(bm, (rx, 1.07, +0.59), (0.06, 0.88, 0.06), ti, UV_TI_STAINLESS)
    # Slurry feed duct from Drum West lower discharge into Settling Sump
    add_cyl_between(bm, (-2.20, 1.38, -0.15), (-2.52, 1.24, -0.15), 0.16, 0.17, 12, ti, UV_TI_STAINLESS)
    # Centrifugal Slurry Recirculation Pump beside Sump (x = -2.84, z = -1.22, y = 0.58..1.06)
    add_box(bm, (-2.84, 0.66, -1.24), (0.64, 0.16, 0.44), ti, UV_TI_GUNMETAL)
    add_cyl_between(bm, (-2.84, 0.90, -1.16), (-2.84, 0.90, -1.34), 0.21, 0.21, 14, ti, UV_TI_STAINLESS)  # Pump volute
    add_cyl_between(bm, (-2.68, 0.90, -1.25), (-2.38, 0.90, -1.25), 0.15, 0.15, 12, ti, UV_TI_GUNMETAL)   # Drive motor
    # Vertical Slurry Feed Riser -> Twin Hydrocyclone Feed Header!
    add_swept_pipe(bm, [
        (-2.84, 1.06, -1.25),
        (-2.84, 2.86, -1.25),
        (-2.84, 2.86, -0.42),
    ], 0.064, 10, ti, UV_TI_STAINLESS)

    # 2. Dual Conical Hydrocyclone Separator Tower (x in [-3.72, -2.72], z in [-0.72, +0.42], y in [1.58, 3.28])
    #    Rigid 4-post open aerospace frame atop settling sump supporting twin conical hydrocyclones!
    for fx in (-3.76, -2.70):
        for fz in (-0.72, +0.34):
            add_cyl_between(bm, (fx, 1.56, fz), (fx, 3.16, fz), 0.036, 0.036, 8, ti, UV_TI_GUNMETAL)
    # Top collar ring beam
    for fz in (-0.72, +0.34):
        add_box(bm, (-3.23, 3.14, fz), (1.14, 0.07, 0.07), ti, UV_TI_GUNMETAL)
    for fx in (-3.76, -2.70):
        add_box(bm, (fx, 3.14, -0.19), (0.07, 0.07, 1.14), ti, UV_TI_GUNMETAL)

    # Twin Precision Conical Hydrocyclones (West-South & East-North pair at x = -3.48 and -2.96, z = -0.18)
    for cx_h in (-3.48, -2.96):
        cz_h = -0.18
        # Upper cylindrical vortex finder barrel (y = 2.52..3.04, R = 0.215)
        add_cyl_between(bm, (cx_h, 2.52, cz_h), (cx_h, 3.04, cz_h), 0.215, 0.215, 14, ti, UV_TI_STAINLESS)
        # Bolted upper flange & top overflow bonnet
        add_bolted_flange(bm, (cx_h, 3.05, cz_h), (0.0, 1.0, 0.0), 0.14, 0.255, 0.038, 8, ti, UV_TI_GUNMETAL, ti, UV_TI_BRASS, segs=12)
        add_cyl_between(bm, (cx_h, 2.50, cz_h), (cx_h, 2.55, cz_h), 0.245, 0.245, 14, ti, UV_TI_GUNMETAL)
        # Long Precision Tapered Hydrocyclone Cone (y = 1.76..2.52, R = 0.215 -> 0.055!)
        add_cyl_between(bm, (cx_h, 1.76, cz_h), (cx_h, 2.52, cz_h), 0.056, 0.212, 14, ti, UV_TI_STAINLESS)
        # Wear-liner clamp collar midway down cone
        add_cyl_between(bm, (cx_h, 2.12, cz_h), (cx_h, 2.17, cz_h), 0.145, 0.155, 12, ti, UV_TI_GUNMETAL)
        # Ceramic Apex Underflow Spigot Nozzle (y = 1.62..1.76)
        add_cyl_between(bm, (cx_h, 1.62, cz_h), (cx_h, 1.76, cz_h), 0.044, 0.068, 10, saf, UV_SAF_YELLOW)
        # Tangential Involute Feed Stub from Riser Header
        add_cyl_between(bm, (cx_h + 0.14, 2.86, cz_h - 0.26), (cx_h + 0.14, 2.86, cz_h + 0.04), 0.056, 0.056, 8, ti, UV_TI_STAINLESS)
        # Top Gooseneck Clarified Meltwater Overflow Pipe arcing smoothly down toward South 50 um Filters!
        add_swept_pipe(bm, [
            (cx_h, 3.05, cz_h),
            (cx_h, 3.28, cz_h),
            (cx_h, 3.34, cz_h - 0.16),
            (cx_h, 3.24, cz_h - 0.36),
            (cx_h, 2.40, cz_h - 0.42),
        ], 0.052, 8, saf, UV_SAF_BLUE)

    # Common Slurry Feed Distribution Manifold linking both hydrocyclones
    add_cyl_between(bm, (-3.60, 2.86, -0.44), (-2.76, 2.86, -0.44), 0.068, 0.068, 10, ti, UV_TI_STAINLESS)
    # Common Clarified Overflow Header piping down into South Duplex 50 um Filter Skid (x = -2.18, z = -2.42)
    add_swept_pipe(bm, [
        (-3.48, 2.40, -0.60),
        (-2.60, 2.40, -0.60),
        (-2.40, 2.15, -1.65),
        (-2.40, 1.56, -2.28),
        (-2.18, 1.56, -2.28),
    ], 0.056, 8, saf, UV_SAF_BLUE)

    # 3. Inclined Vibrating Dewatering Screen Deck (x in [-3.82, -2.48], z in [+0.48, +2.10], y in [1.14, 1.62])
    #    Sloped +13 deg in geuler_yxz -> tilts cleanly DOWNWARD toward North (+Z) tailings rotary airlock!
    scr_cx = -3.15
    scr_cz = +1.30
    scr_cy = 1.42
    pitch_scr = +13.0  # Positive X-pitch tilts South (-Z) UP and North (+Z) DOWN!
    # Screen trough side cheek plates (dark steel w/ yellow vibration trim)
    for dx_s in (-0.64, +0.64):
        add_box(bm, (scr_cx + dx_s, scr_cy + 0.08, scr_cz), (0.055, 0.28, 1.62), ti, UV_TI_GUNMETAL, rot_euler_g=(pitch_scr, 0.0, 0.0))
        add_box(bm, (scr_cx + dx_s, scr_cy + 0.23, scr_cz), (0.065, 0.042, 1.62), saf, UV_SAF_YELLOW, rot_euler_g=(pitch_scr, 0.0, 0.0))
    # Woven 50 um Stainless Dewatering Screen Mesh Surface (Mat_ISRU_GratingDeck_2K!)
    add_box(bm, (scr_cx, scr_cy, scr_cz), (1.24, 0.045, 1.58), gr, UV_GRATE_SCREEN, rot_euler_g=(pitch_scr, 0.0, 0.0))
    # Stainless filtrate underpan draining recovered water back into Settling Sump
    add_box(bm, (scr_cx, scr_cy - 0.14, scr_cz), (1.18, 0.10, 1.48), ti, UV_TI_STAINLESS, rot_euler_g=(pitch_scr, 0.0, 0.0))
    # 4 Isolation Spring Pedestals strictly mated flush into underside of tilted vibrating cheek frames!
    sin_p = math.sin(math.radians(pitch_scr))
    for sx_p in (-0.58, +0.58):
        for sz_p in (-0.58, +0.58):
            # Exact underside Y of the tilted screen cheek at offset sz_p:
            y_seat = scr_cy - 0.06 - sz_p * sin_p
            add_cyl_between(bm, (scr_cx + sx_p, DECK_Y, scr_cz + sz_p), (scr_cx + sx_p, y_seat - 0.17, scr_cz + sz_p), 0.062, 0.055, 8, ti, UV_TI_GUNMETAL)
            # Top & bottom steel spring cap plates
            add_cyl_between(bm, (scr_cx + sx_p, y_seat - 0.18, scr_cz + sz_p), (scr_cx + sx_p, y_seat - 0.155, scr_cz + sz_p), 0.072, 0.072, 8, ti, UV_TI_STAINLESS)
            add_cyl_between(bm, (scr_cx + sx_p, y_seat - 0.025, scr_cz + sz_p), (scr_cx + sx_p, y_seat + 0.02, scr_cz + sz_p), 0.072, 0.072, 8, ti, UV_TI_STAINLESS)
            # Helical coil vibration isolation spring stack strictly spanning [y_seat - 0.155 .. y_seat - 0.025] (ZERO air gap!)
            for ci in range(3):
                add_torus_ring(bm, (scr_cx + sx_p, y_seat - 0.135 + ci * 0.045, scr_cz + sz_p), (0.0, 1.0, 0.0), 0.052, 0.015, 8, 5, saf, UV_SAF_YELLOW)
    # Overhead Cross-Bridge & Dual Counter-Rotating Eccentric Exciter Motors!
    add_box(bm, (scr_cx, scr_cy + 0.34, scr_cz - 0.12), (1.36, 0.09, 0.16), ti, UV_TI_GUNMETAL)
    for dx_m in (-0.34, +0.34):
        add_cyl_between(bm, (scr_cx + dx_m - 0.14, scr_cy + 0.44, scr_cz - 0.12), (scr_cx + dx_m + 0.14, scr_cy + 0.44, scr_cz - 0.12), 0.095, 0.095, 10, saf, UV_SAF_ORANGE)
    # Sloped Feed Launder Funnel from Twin Hydrocyclone Apexes DOWN onto South end of Screen Deck
    add_box(bm, (scr_cx, 1.56, +0.26), (1.02, 0.12, 0.76), ti, UV_TI_STAINLESS, rot_euler_g=(+16.0, 0.0, 0.0))

    # 4. Insulated Vertical Vapor-Recovery Condenser Stack (EXACT y_top = 3.8500 m!)
    vx, vy_top, vz = SOCKET_STEAM_VENT_TOP  # (-3.960, 3.850, -1.660)
    # Bolted Base Flange Skirt anchored on West Deck (DECK_Y = 0.56)
    add_cyl_between(bm, (vx, DECK_Y, vz), (vx, 0.82, vz), 0.36, 0.31, 14, ti, UV_TI_GUNMETAL)
    # Main Insulated Silver-Pyrogel Cylindrical Condenser Column (clean crinkled silver wrap, zero stretched text!)
    add_cyl_between(bm, (vx, 0.82, vz), (vx, 3.26, vz), 0.295, 0.295, 16, mli, UV_MLI_SILVER_CLEAN)
    # 5 Stainless Steel Retention Bands around Condenser Stack
    for y_band in (1.05, 1.58, 2.12, 2.66, 3.16):
        add_cyl_between(bm, (vx, y_band - 0.022, vz), (vx, y_band + 0.022, vz), 0.308, 0.308, 16, ti, UV_TI_STAINLESS)
    # 8 Radial Aluminum Condenser Heat-Rejection Fin Blades (upper jacket y = 1.72..3.06!)
    for kf in range(8):
        fa = 2.0 * math.pi * kf / 8
        fx = vx + math.cos(fa) * 0.355
        fz = vz + math.sin(fa) * 0.355
        add_box(bm, (fx, 2.39, fz), (0.14, 1.28, 0.018), ti, UV_TI_STAINLESS, rot_euler_g=(0.0, -math.degrees(fa), 0.0))
    # Upper Tapered Stainless Condenser Dome & Demister Collar (y = 3.26..3.72)
    add_cyl_between(bm, (vx, 3.26, vz), (vx, 3.54, vz), 0.295, 0.145, 14, ti, UV_TI_STAINLESS)
    add_bolted_flange(bm, (vx, 3.56, vz), (0.0, 1.0, 0.0), 0.125, 0.185, 0.036, 8, ti, UV_TI_GUNMETAL, ti, UV_TI_BRASS, segs=12)
    # Final Machined Vent Nozzle terminating STRICTLY at y_top = 3.8500 m!
    add_cyl_between(bm, (vx, 3.56, vz), (vx, vy_top - 0.035, vz), 0.122, 0.122, 14, ti, UV_TI_STAINLESS)
    # Flared nozzle rim (exact top plane = vy_top = 3.8500 m!)
    add_cyl_between(bm, (vx, vy_top - 0.035, vz), (vx, vy_top, vz), 0.122, 0.142, 14, ti, UV_TI_GUNMETAL)
    # Dark interior throat shadow disc slightly recessed below nozzle lip
    add_oriented_disc(bm, (vx, vy_top - 0.018, vz), (0.0, 1.0, 0.0), 0.112, 12, ti, UV_TI_EPDM, up_hint_g=(1.0, 0.0, 0.0))
    # Overhead Insulated Vapor Transfer Line from Rotary Melt Drum Top Dome -> Condenser Stack!
    add_swept_pipe(bm, [
        (-0.85, DRUM_Y + DRUM_R - 0.02, 0.0),
        (-0.85, 3.16, 0.0),
        (-2.20, 3.16, -0.78),
        (-3.58, 3.16, -1.48),
        (vx, 3.16, vz),
    ], 0.088, 10, mli, UV_MLI_SILVER_CLEAN)

    # Side-Mounted Status Beacon Mast & Emissive Lens Dome (strictly below 3.85 m so vent is highest point!)
    bx, by, bz = SOCKET_STATUS_BEACON
    add_cyl_between(bm, (vx, 3.44, vz), (bx, 3.44, bz), 0.026, 0.026, 8, ti, UV_TI_GUNMETAL)
    add_cyl_between(bm, (bx, 3.44, bz), (bx, by - 0.04, bz), 0.032, 0.058, 10, ti, UV_TI_GUNMETAL)
    # Beacon emissive dome built into separate ISRU_StatusBeacon mesh (so controller can toggle amber/green cleanly!)
    add_cyl_between(bm_beacon, (0.0, -0.04, 0.0), (0.0, +0.065, 0.0), 0.066, 0.056, 12, pl, UV_EMI_GREEN)
    add_cyl_between(bm_beacon, (0.0, +0.065, 0.0), (0.0, +0.095, 0.0), 0.056, 0.022, 12, pl, UV_EMI_GREEN)

    # 5. North-Facing Dry Tailings Rotary Airlock Discharge Chute (exact lip z = +3.150 m toward Tailings Pad!)
    tx_c = SOCKET_TAILINGS_CHUTE_N[0]  # -3.150
    # Support Portal Frame at North Edge (z = +2.38, resting on DECK_Y = 0.56)
    for dx_p in (-0.52, +0.52):
        add_box(bm, (tx_c + dx_p, 0.96, +2.34), (0.10, 0.80, 0.14), ti, UV_TI_GUNMETAL)
    # Heavy Cylindrical Rotary-Vane Star-Valve Airlock Housing (axis along X, z = +2.36, y = 1.24)
    add_cyl_between(bm, (tx_c - 0.36, 1.24, +2.36), (tx_c + 0.36, 1.24, +2.36), 0.24, 0.24, 16, ti, UV_TI_GUNMETAL)
    add_cyl_between(bm, (tx_c - 0.40, 1.24, +2.36), (tx_c - 0.35, 1.24, +2.36), 0.27, 0.27, 16, ti, UV_TI_STAINLESS)
    add_cyl_between(bm, (tx_c + 0.35, 1.24, +2.36), (tx_c + 0.40, 1.24, +2.36), 0.27, 0.27, 16, ti, UV_TI_STAINLESS)
    # Direct-coupled Rotary Airlock Gearmotor on East end of valve
    add_cyl_between(bm, (tx_c + 0.40, 1.24, +2.36), (tx_c + 0.72, 1.24, +2.36), 0.13, 0.12, 12, saf, UV_SAF_YELLOW)
    # Feed funnel linking North end of Dewatering Screen into Rotary Valve top
    add_box(bm, (tx_c, 1.44, +2.24), (0.94, 0.26, 0.46), ti, UV_TI_STAINLESS)
    # Angled Cantilevered Dry Tailings Discharge Chute sloping +24 deg DOWNWARD toward North (+Z) to z = +3.150 m!
    add_box(bm, (tx_c, 0.90, +2.76), (0.68, 0.045, 0.80), ti, UV_TI_AR400, rot_euler_g=(+24.0, 0.0, 0.0))
    # Chute side spill-cheeks + hazard yellow-black outer lip band!
    for dx_w in (-0.34, +0.34):
        add_box(bm, (tx_c + dx_w, 1.02, +2.76), (0.042, 0.24, 0.80), ti, UV_TI_GUNMETAL, rot_euler_g=(+24.0, 0.0, 0.0))
    add_box(bm, (tx_c, 0.74, +3.13), (0.74, 0.09, 0.04), saf, UV_SAF_HAZARD)
    # Hanging dark EPDM dust-curtain baffle at chute exit
    add_box(bm, (tx_c, 0.86, +3.08), (0.64, 0.20, 0.022), ti, UV_TI_EPDM)
    # Crisp DRY TAILINGS DISCHARGE Placard facing North (+Z) above chute!
    add_box(bm, (tx_c, 1.56, +2.52), (0.76, 0.34, 0.036), ti, UV_TI_GUNMETAL, bevel=0.008)
    add_oriented_placard(bm, (tx_c, 1.56, +2.542), (0.0, 0.0, +1.0), 0.72, 0.30, pl, UV_PL_TAILINGS)


# ---------------------------------------------------------------------------
# SUBSYSTEM 5: SOUTH-FACING MELTWATER MANIFOLD, BACKLIT SCADA TELEMETRY CABINET
#              & 4x LEGIBLE ANALOG BOURDON GAUGES UNDER GAUGEGLASS!
# ---------------------------------------------------------------------------
def build_south_scada_gauges_and_meltwater_manifold(
    bm_solid: bmesh.types.BMesh,
    bm_glass: bmesh.types.BMesh,
    m_idx: dict,
) -> None:
    ti = m_idx["tisteel"]
    mli = m_idx["goldmli"]
    saf = m_idx["safety"]
    pl = m_idx["placards"]
    gl = m_idx["glass"]

    # =======================================================================
    # A. BACKLIT SCADA TELEMETRY CABINET (x in [-1.74, -0.44], z_front = -2.68, facing South -Z!)
    # =======================================================================
    sc_x = -1.09
    sc_z_front = -2.68
    sc_w = 1.32
    sc_d = 0.44
    sc_z_ctr = sc_z_front + sc_d * 0.5  # -2.46

    # Sturdy Twin Cabinet Stanchion Legs bolted to South Skid Edge (DECK_Y = 0.56 -> y = 0.92)
    for dx_l in (-0.54, +0.54):
        add_box(bm_solid, (sc_x + dx_l, 0.74, sc_z_ctr), (0.11, 0.36, 0.34), ti, UV_TI_GUNMETAL, bevel=0.01)
        add_box(bm_solid, (sc_x + dx_l, DECK_Y + 0.02, sc_z_ctr), (0.18, 0.04, 0.42), ti, UV_TI_DUSTY)

    # Main IP66 Dust-Sealed Aerospace NEMA Cabinet Enclosure (y in [0.90, 2.28])
    add_box(bm_solid, (sc_x, 1.59, sc_z_ctr), (sc_w, 1.38, sc_d), ti, UV_TI_GUNMETAL, bevel=0.018)
    # Brushed Stainless Perimeter Door Frame Trim & Protective Sloped Dust/Sun Visor Hood!
    add_box(bm_solid, (sc_x, 2.28, sc_z_front - 0.09), (sc_w + 0.08, 0.045, 0.24), ti, UV_TI_STAINLESS, bevel=0.008, rot_euler_g=(10.0, 0.0, 0.0))
    for dx_v in (-sc_w * 0.5 - 0.02, +sc_w * 0.5 + 0.02):
        add_box(bm_solid, (sc_x + dx_v, 1.98, sc_z_front - 0.05), (0.032, 0.62, 0.12), ti, UV_TI_STAINLESS)
    # Stainless EVA Grab-Rail Bar across cabinet lower lip
    add_cyl_between(bm_solid, (sc_x - 0.58, 0.96, sc_z_front - 0.09), (sc_x + 0.58, 0.96, sc_z_front - 0.09), 0.016, 0.016, 8, saf, UV_SAF_YELLOW)
    for dx_g in (-0.55, +0.55):
        add_cyl_between(bm_solid, (sc_x + dx_g, 0.96, sc_z_front), (sc_x + dx_g, 0.96, sc_z_front - 0.09), 0.015, 0.015, 6, ti, UV_TI_GUNMETAL)

    # 1. Top Hero Plant Nameplate Banner across Cabinet Brow (y = 2.10, w = 1.24 m x h = 0.25 m)
    add_box(bm_solid, (sc_x, 2.11, sc_z_front - 0.010), (1.26, 0.27, 0.020), ti, UV_TI_STAINLESS)
    add_oriented_placard(bm_solid, (sc_x, 2.11, sc_z_front - 0.024), (0.0, 0.0, -1.0), 1.22, 0.24, pl, UV_PL_HERO_BANNER)

    # 2. Main Backlit Emissive SCADA Telemetry Display (viewer's LEFT when facing South cabinet: x = sc_x + 0.17!)
    scr_x = sc_x + 0.17
    scr_y = 1.65
    scr_w, scr_h = 0.78, 0.54
    # Chamfered dark screen bezel frame
    add_box(bm_solid, (scr_x, scr_y, sc_z_front - 0.008), (scr_w + 0.05, scr_h + 0.05, 0.020), ti, UV_TI_EPDM, bevel=0.006)
    # Crisp Backlit Emissive SCADA HMI Face
    add_oriented_placard(bm_solid, (scr_x, scr_y, sc_z_front - 0.020), (0.0, 0.0, -1.0), scr_w, scr_h, pl, UV_PL_SCADA_HMI)
    # Protective Borosilicate Glass Cover Pane over SCADA screen (separate GaugeGlass mesh, cast_shadow = OFF!)
    add_oriented_placard(bm_glass, (scr_x, scr_y, sc_z_front - 0.028), (0.0, 0.0, -1.0), scr_w + 0.01, scr_h + 0.01, gl, (0.05, 0.05, 0.95, 0.95))

    # 3. Right Control Column (viewer's RIGHT: x = sc_x - 0.44): Pilot Lamps, Rotary Selector, Red E-STOP & Hot Fluid Warning!
    ctrl_x = sc_x - 0.44
    # 3 Illuminated Emissive Pilot Status Lamps (left-to-right on screen: Green RUN / Amber VAPOR LOCK / Red ALARM)
    for lx_off, lamp_uv in ((+0.10, UV_EMI_GREEN), (0.00, UV_EMI_AMBER), (-0.10, UV_EMI_RED)):
        add_cyl_between(bm_solid, (ctrl_x + lx_off, 1.85, sc_z_front), (ctrl_x + lx_off, 1.85, sc_z_front - 0.022), 0.028, 0.026, 10, ti, UV_TI_STAINLESS)
        add_cyl_between(bm_solid, (ctrl_x + lx_off, 1.85, sc_z_front - 0.020), (ctrl_x + lx_off, 1.85, sc_z_front - 0.042), 0.022, 0.016, 10, pl, lamp_uv)

    # Shrouded Red Mushroom E-STOP Button w/ Yellow Guard Collar (x = ctrl_x - 0.07, y = 1.66)
    add_box(bm_solid, (ctrl_x - 0.07, 1.66, sc_z_front - 0.012), (0.11, 0.11, 0.024), saf, UV_SAF_YELLOW, bevel=0.006)
    add_cyl_between(bm_solid, (ctrl_x - 0.07, 1.66, sc_z_front - 0.022), (ctrl_x - 0.07, 1.66, sc_z_front - 0.056), 0.022, 0.036, 12, saf, UV_SAF_RED)
    # Heavy Stainless Rotary Mode Switch beside E-STOP (x = ctrl_x + 0.08, y = 1.66)
    add_cyl_between(bm_solid, (ctrl_x + 0.08, 1.66, sc_z_front - 0.008), (ctrl_x + 0.08, 1.66, sc_z_front - 0.036), 0.036, 0.032, 12, ti, UV_TI_GUNMETAL)
    add_box(bm_solid, (ctrl_x + 0.08, 1.66, sc_z_front - 0.045), (0.022, 0.076, 0.022), saf, UV_SAF_YELLOW, rot_euler_g=(0.0, 0.0, 32.0))

    # CAUTION HOT THERMAL FLUID Warning Placard directly on SCADA lower-right panel (razor-sharp in Macro shot!)
    add_box(bm_solid, (ctrl_x, 1.46, sc_z_front - 0.008), (0.36, 0.155, 0.016), ti, UV_TI_GUNMETAL)
    add_oriented_placard(bm_solid, (ctrl_x, 1.46, sc_z_front - 0.018), (0.0, 0.0, -1.0), 0.34, 0.140, pl, UV_PL_HOT_FLUID)

    # =======================================================================
    # B. 4x LEGIBLE ANALOG BOURDON GAUGES ON LOWER INSTRUMENT MANIFOLD HEADER
    #    Left-to-Right for South viewer (+X -> -X):
    #    1) 200 mbar STEAM LOCK   2) 155 C SYLTHERM IN
    #    3) 85 C RETURN           4) 50 um FILTRATE
    # =======================================================================
    # Brushed Stainless Tubular Gauge Manifold Header Rail right underneath the 4 gauges
    add_cyl_between(bm_solid, (sc_x - 0.58, 1.00, sc_z_front - 0.06), (sc_x + 0.58, 1.00, sc_z_front - 0.06), 0.032, 0.032, 10, ti, UV_TI_STAINLESS)
    for dx_b in (-0.54, +0.54):
        add_box(bm_solid, (sc_x + dx_b, 1.00, sc_z_front - 0.03), (0.045, 0.08, 0.07), ti, UV_TI_GUNMETAL)

    gauge_specs = [
        (sc_x + 0.465, UV_GAUGE_STEAM),
        (sc_x + 0.155, UV_GAUGE_SYL_IN),
        (sc_x - 0.155, UV_GAUGE_SYL_RET),
        (sc_x - 0.465, UV_GAUGE_FILTRATE),
    ]
    for gx, g_uv in gauge_specs:
        # Tilt gauges 8 deg upward toward viewer for museum-grade readability & specular glass glint!
        add_bourdon_gauge_3d(
            bm_solid, bm_glass,
            center_g=(gx, 1.175, sc_z_front - 0.068),
            outward_g=(0.0, 0.14, -0.99),
            radius=0.098,
            depth=0.064,
            m_idx=m_idx,
            dial_uv=g_uv,
        )

    # =======================================================================
    # C. SOUTH-FACING INSULATED 50 mm STAINLESS MELTWATER MANIFOLD (z_flange = -3.150 m!)
    #    Points directly South (-Z) toward the 2x25 m3 Gold-MLI Water Surge Bladders!
    # =======================================================================
    mx, my, mz_flange = SOCKET_MELTWATER_OUT_S  # (-2.180, 0.640, -3.150)

    # Duplex 50 um Stainless Polishing Filter Vessels mounted just inside South edge (x = -2.38 & -1.98, z = -2.28)
    for fx_f in (mx - 0.18, mx + 0.18):
        add_cyl_between(bm_solid, (fx_f, DECK_Y, -2.28), (fx_f, 1.44, -2.28), 0.115, 0.115, 12, ti, UV_TI_STAINLESS)
        add_cyl_between(bm_solid, (fx_f, 1.40, -2.28), (fx_f, 1.48, -2.28), 0.132, 0.132, 12, ti, UV_TI_GUNMETAL)  # Clamp ring
        add_cyl_between(bm_solid, (fx_f, 1.48, -2.28), (fx_f, 1.56, -2.28), 0.115, 0.045, 10, ti, UV_TI_STAINLESS)  # Dome cap
        # Blue process collar band marking 50 um Meltwater Filtrate
        add_cyl_between(bm_solid, (fx_f, 1.16, -2.28), (fx_f, 1.24, -2.28), 0.120, 0.120, 12, saf, UV_SAF_BLUE)
        # Filter bottom base flange
        add_box(bm_solid, (fx_f, DECK_Y + 0.025, -2.28), (0.26, 0.05, 0.26), ti, UV_TI_GUNMETAL)

    # Cross-header linking Duplex Filters down to South 50 mm Meltwater Outlet Pipe
    add_cyl_between(bm_solid, (mx - 0.18, 0.84, -2.28), (mx + 0.18, 0.84, -2.28), 0.044, 0.044, 10, ti, UV_TI_STAINLESS)
    add_swept_pipe(bm_solid, [
        (mx, 0.84, -2.28),
        (mx, 0.64, -2.42),
        (mx, my, -2.68),
        (mx, my, mz_flange + 0.04),
    ], 0.044, 12, mli, UV_MLI_SILVER_CLEAN)  # Insulated 50 mm meltwater pipe w/ silver Pyrogel wrap!

    # Inline Stainless Isolation Valve + Crimson-Red Spoked Handwheel on South Meltwater Line!
    add_cyl_between(bm_solid, (mx, my, -2.76), (mx, my, -2.92), 0.062, 0.062, 12, ti, UV_TI_STAINLESS)
    add_cyl_between(bm_solid, (mx, my, -2.84), (mx, my + 0.18, -2.84), 0.048, 0.036, 10, ti, UV_TI_STAINLESS)
    add_spoked_handwheel(bm_solid, (mx, my + 0.27, -2.84), (0.0, 1.0, 0.0), 0.135, saf, UV_SAF_RED, ti, UV_TI_BRASS, stem_len=0.10)

    # Bolted ANSI 6-Bolt Stainless Outlet Flange strictly at (-2.180, 0.640, -3.150) facing South (-Z)!
    add_bolted_flange(bm_solid, (mx, my, mz_flange), (0.0, 0.0, -1.0), 0.044, 0.102, 0.036, 6, ti, UV_TI_STAINLESS, ti, UV_TI_BRASS)

    # Grounded Pipe Support Pedestal under South Meltwater Outlet (foot flush at y = 0.0000 m!)
    add_box(bm_solid, (mx, 0.025, -2.98), (0.28, 0.050, 0.24), ti, UV_TI_DUSTY)
    add_cyl_between(bm_solid, (mx, 0.04, -2.98), (mx, my - 0.04, -2.98), 0.038, 0.038, 8, ti, UV_TI_GUNMETAL)
    add_box(bm_solid, (mx, my - 0.055, -2.98), (0.14, 0.045, 0.10), ti, UV_TI_GUNMETAL)

    # Crisp 50 um FILTRATE OUTLET Placard mounted cleanly on Duplex Filter Bracket facing South (-Z)!
    add_box(bm_solid, (mx, 1.18, -2.50), (0.58, 0.34, 0.032), ti, UV_TI_GUNMETAL, bevel=0.006)
    add_oriented_placard(bm_solid, (mx, 1.18, -2.520), (0.0, 0.0, -1.0), 0.54, 0.30, pl, UV_PL_FILTRATE)
    # Capillary tubing linking Filter Differential Pressure & Steam Lock straight into Gauge Header!
    add_swept_pipe(bm_solid, [(mx + 0.18, 1.38, -2.28), (mx + 0.36, 1.38, -2.56), (sc_x - 0.56, 1.00, sc_z_front - 0.06)], 0.012, 6, ti, UV_TI_BRASS)


# ---------------------------------------------------------------------------
# MESH FINALIZATION (Triangulation + MikkTSpace-ready Clean Normals) & EXPORT
# ---------------------------------------------------------------------------
def make_empty(name: str, parent: bpy.types.Object | None, loc_g: tuple[float, float, float]) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    return obj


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
    # Pre-verify clean MikkTSpace tangent computation on active UV map!
    if mesh.uv_layers:
        mesh.calc_tangents(uvmap=mesh.uv_layers.active.name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    return obj


def build_isru_ice_01_melter() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = synthesize_all_2k_pbr_textures()
    mat_list, m_idx = create_materials(tex_suite)

    root_empty = make_empty("ISRU_ICE_01_Root", None, (0.0, 0.0, 0.0))

    bm_skid = bmesh.new()
    bm_hopper = bmesh.new()
    bm_drum = bmesh.new()
    bm_sep = bmesh.new()
    bm_scada = bmesh.new()
    bm_glass = bmesh.new()
    bm_beacon = bmesh.new()

    print("[GEO 1/5] Building Modular Ti-6Al-4V I-Beam Skid, 4 Telescoping Jacks/Sand-Pads, Handrails & Steps...")
    build_skid_jacks_catwalks(bm_skid, m_idx)

    print("[GEO 2/5] Building East Grizzly Feed Hopper (rim y=1.15m) & 200 mbar Double-Flap Pressure Lock...")
    build_east_hopper_and_airlock(bm_hopper, m_idx)

    print("[GEO 3/5] Building Quilted Gold Kapton MLI Rotary Melt Auger Drum, Gearmotor & West FSP-3 Flanges...")
    build_rotary_melt_drum_and_fsp_flanges(bm_drum, m_idx)

    print("[GEO 4/5] Building Settling Sump, Dual Hydrocyclone Tower, Dewatering Screen, Condenser (3.85m) & Tailings Chute...")
    build_west_separator_condenser_and_tailings(bm_sep, bm_beacon, m_idx)

    print("[GEO 5/5] Building South Meltwater Manifold, Backlit SCADA Cabinet & 4x Bourdon Gauges under GaugeGlass...")
    build_south_scada_gauges_and_meltwater_manifold(bm_scada, bm_glass, m_idx)

    finalize_mesh_obj("ISRU_Skid_Chassis", bm_skid, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("ISRU_EastHopper_Airlock", bm_hopper, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("ISRU_RotaryMeltDrum_MLI", bm_drum, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("ISRU_Hydrocyclone_Condenser", bm_sep, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("ISRU_SCADA_MeltwaterManifold", bm_scada, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("ISRU_GaugeGlass", bm_glass, mat_list, root_empty, (0.0, 0.0, 0.0))
    finalize_mesh_obj("ISRU_StatusBeacon", bm_beacon, mat_list, root_empty, SOCKET_STATUS_BEACON)

    bpy.context.view_layer.update()

    # Exact verification telemetry & pivot_manifest.json export
    total_tris = 0
    used_mats = set()
    subnode_stats = {}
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
            "cast_shadow_recommended": "OFF" if ("Glass" in obj.name or "Beacon" in obj.name) else "ON",
        }

    bounds_pass = (
        g_min[0] >= -4.805 and g_max[0] <= +4.805
        and abs(g_min[1]) <= 0.0005 and abs(g_max[1] - 3.8500) <= 0.002
        and g_min[2] >= -3.205 and g_max[2] <= +3.205
    )

    manifest = {
        "asset": "ISRU-ICE-01",
        "glb_filename": "isru_ice_01_melter.glb",
        "display_name": "Permafrost Ice Melter & Slurry Processor (65 kWth FSP-3 Co-Gen)",
        "world_site_xz": [-84.0, 21.5],
        "origin_contract": "Centered at (0,0,0), strictly floor-flush y_min = 0.0000 m on Mars grade.",
        "total_tris": total_tris,
        "tri_budget": [14000, 22000],
        "tri_budget_pass": 14000 <= total_tris <= 22000,
        "material_count": len(used_mats),
        "material_budget_max": 6,
        "material_budget_pass": len(used_mats) <= 6,
        "materials": sorted(used_mats),
        "overall_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
            "envelope_target": {"x": [-4.80, 4.80], "y": [0.00, 3.85], "z": [-3.20, 3.20]},
            "bounds_pass": bounds_pass,
        },
        "sockets_godot": {
            "Condenser_SteamVent_Top": [round(v, 4) for v in SOCKET_STEAM_VENT_TOP],
            "FSP3_Syltherm_Supply_West": [round(v, 4) for v in SOCKET_SYLTHERM_SUPPLY_W],
            "FSP3_Syltherm_Return_West": [round(v, 4) for v in SOCKET_SYLTHERM_RETURN_W],
            "FSP3_Syltherm_Header_Mid_West": [round(v, 4) for v in SOCKET_SYLTHERM_MID_W],
            "Meltwater_50mm_Outlet_South": [round(v, 4) for v in SOCKET_MELTWATER_OUT_S],
            "DryTailings_RotaryChute_North": [round(v, 4) for v in SOCKET_TAILINGS_CHUTE_N],
            "EastGrizzly_DumpTarget_Center": [round(v, 4) for v in SOCKET_HOPPER_TARGET_E],
            "ISRU_StatusBeacon_Pivot": [round(v, 4) for v in SOCKET_STATUS_BEACON],
        },
        "wave2_construction_controller_notes": {
            "steam_particles_local_offset": [round(v, 4) for v in SOCKET_STEAM_VENT_TOP],
            "glass_nodes_disable_shadows": ["ISRU_GaugeGlass", "ISRU_StatusBeacon"],
            "hopper_east_rim_y_m": HOPPER_RIM_Y,
            "rotary_drum_diameter_m": round(DRUM_R * 2.0, 3),
            "rotary_drum_length_m": round(DRUM_X1 - DRUM_X0, 3),
        },
        "subnodes": subnode_stats,
    }

    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 84)
    print(f"[ISRU-ICE-01] TOTAL TRIS     : {total_tris:,} (budget 14,000 - 22,000) -> PASS={manifest['tri_budget_pass']}")
    print(f"[ISRU-ICE-01] MATERIALS      : {len(used_mats)} (budget <= 6): {sorted(used_mats)}")
    print(f"[ISRU-ICE-01] OVERALL BOUNDS : min={manifest['overall_bounds_godot']['min']} max={manifest['overall_bounds_godot']['max']} size={manifest['overall_bounds_godot']['size']}")
    print(f"[ISRU-ICE-01] BOUNDS PASS    : {bounds_pass}")
    print(f"[ISRU-ICE-01] STEAM VENT TOP : {manifest['sockets_godot']['Condenser_SteamVent_Top']}")
    for sname, sinfo in subnode_stats.items():
        print(f"   - {sname:28s}: {sinfo['tris']:6,d} tris | min={sinfo['aabb_min_godot']} max={sinfo['aabb_max_godot']}")
    print("=" * 84)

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
    print(f"[ISRU-ICE-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_isru_ice_01_melter()
