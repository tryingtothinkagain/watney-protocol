"""
H1 B2 — Callum "Cal" MacLeod (500 V DC Power Microgrid, Heavy Teleops & SCADA/Comms Lead)
AAA Bedroom Polish Hero Prop Pack — Pure-Gemini-Neon Blender 5.3.1 Procedural Modeler & 2K PBR Exporter.

100% Procedural Blender 5.3.1 bmesh + Windows GDI+ 2K Crisp Vector/Maritime Art + NumPy PBR.
ZERO AI image generation. ZERO extra lights.

Outputs:
  - game/assets/props/berths/berth_h1_b2_cal_props.glb
      <= 12,000 tris total, <= 6 packed PBR materials, 6 clean named hero root objects:
      1. WallArt_South_NorthSeaRig  (0.78 x 0.48 m, backplane z=0.0 facing +Z, Velcro Saltire patch)
      2. WallArt_North_LOTOCard     (0.74 x 0.42 m, backplane z=0.0 facing +Z, 3D red padlock & tag)
      3. DeskProp_ThermosAndFluke   (y_min=0.0, scuffed green/stainless thermos + Fluke 87V & coiled leads)
      4. DeskProp_BasaltAndManuals  (y_min=0.0, Arcadia vesicular basalt paperweight + wiring printout + 2 FSP manuals)
      5. BedProp_TartanThrowFolded  (y_min=0.0, sculpted MacLeod tartan wool blanket w/ fringe + hi-vis surveyor cap)
      6. ShelfTop_RadioAndSpool     (y_min=0.0, UHF/VHF radio in dock + braided orange HV cable spool + VDE tool roll)

Coordinate Contract (Godot 4.8 Forward+ via glTF export_yup=True):
  - Godot (gx, gy, gz) -> Blender (bx, by, bz) = (gx, -gz, gy)
  - Under export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)
"""

import json
import math
import os
import subprocess
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_GLB = os.path.join(REPO_ROOT, "game", "assets", "props", "berths", "berth_h1_b2_cal_props.glb")

# Optional debug texture/manifest mirror directory (passed via env var or default scratch)
DEBUG_OUT_DIR = os.environ.get(
    "CAL_BERTH_QA_DIR",
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\berths_qa\h1_b2_cal",
)

os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
if DEBUG_OUT_DIR:
    os.makedirs(os.path.join(DEBUG_OUT_DIR, "textures"), exist_ok=True)
    TEX_WORK_DIR = os.path.join(DEBUG_OUT_DIR, "textures")
else:
    TEX_WORK_DIR = tempfile.mkdtemp(prefix="cal_berth_tex_")


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    """Godot (X right, Y up, Z front) -> Blender (X right, Y back, Z up)."""
    return Vector((float(gx), float(-gz), float(gy)))


def gmat_trs(
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> Matrix:
    """Build Blender transform matrix from Godot TRS (rot_deg = pitch X, yaw Y, roll Z in YXZ order)."""
    rx, ry, rz = (math.radians(a) for a in rot_deg)
    # Godot YXZ Euler -> exact rigid matrix in Godot space, then conjugated into Blender space
    # M_g = R_y(yaw) @ R_x(pitch) @ R_z(roll)
    mg = Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(rz, 4, "Z")
    # Conjugation P: g -> b is P = [[1,0,0],[0,0,-1],[0,1,0]] (det = +1)
    p = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    p_inv = p.transposed()
    mb_rot = p @ mg @ p_inv
    mb_scale = Matrix.Diagonal((float(scale[0]), float(scale[2]), float(scale[1]), 1.0))
    mb_trans = Matrix.Translation(gvec(*pos))
    return mb_trans @ mb_rot @ mb_scale


def uv_px(x0: float, y0: float, x1: float, y1: float, sz: float = 2048.0) -> tuple[float, float, float, float]:
    """Convert GDI+ top-left pixel rect (x0, y0, x1, y1) -> Blender UV rect (u0, v0, u1, v1)."""
    return (x0 / sz, 1.0 - y1 / sz, x1 / sz, 1.0 - y0 / sz)


# ---------------------------------------------------------------------------
# WINDOWS GDI+ 2K CRISP ARTWORK & VECTOR TYPOGRAPHY GENERATOR
# ---------------------------------------------------------------------------
GDI_PS1_SCRIPT = r'''
param([string]$OutPng)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$W = 2048
$H = 2048
$bmp = New-Object System.Drawing.Bitmap($W, $H, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$g.Clear([System.Drawing.Color]::FromArgb(255, 22, 24, 28))

function Col([int]$r, [int]$gr, [int]$b, [int]$a = 255) {
    return [System.Drawing.Color]::FromArgb($a, [math]::Max(0,[math]::Min(255,$r)), [math]::Max(0,[math]::Min(255,$gr)), [math]::Max(0,[math]::Min(255,$b)))
}

function Pt([float]$x, [float]$y) {
    return New-Object System.Drawing.PointF($x, $y)
}

function Draw-Txt($g, [string]$txt, [string]$fontName, [float]$px, $style, $col, [float]$x, [float]$y, [string]$align="Center", [string]$valign="Center") {
    $f = New-Object System.Drawing.Font($fontName, $px, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $br = New-Object System.Drawing.SolidBrush($col)
    $sf = New-Object System.Drawing.StringFormat([System.Drawing.StringFormat]::GenericTypographic)
    $sf.Alignment = [System.Drawing.StringAlignment]::$align
    $sf.LineAlignment = [System.Drawing.StringAlignment]::$valign
    $g.DrawString($txt, $f, $br, $x, $y, $sf)
    $f.Dispose(); $br.Dispose(); $sf.Dispose()
}

function Draw-HazardBand($g, [float]$x, [float]$y, [float]$w, [float]$h, $colA, $colB, [float]$stripeW) {
    $st = $g.Save()
    $g.SetClip((New-Object System.Drawing.RectangleF $x, $y, $w, $h))
    $brA = New-Object System.Drawing.SolidBrush($colA)
    $brB = New-Object System.Drawing.SolidBrush($colB)
    $g.FillRectangle($brA, $x, $y, $w, $h)
    $iMin = -[int][math]::Ceiling($h / ($stripeW * 2.0)) - 2
    $iMax = [int][math]::Ceiling(($w + $h) / ($stripeW * 2.0)) + 2
    for ($i = $iMin; $i -lt $iMax; $i++) {
        $sx = $x + $i * ($stripeW * 2.0)
        $pts = [System.Drawing.PointF[]]@(
            (Pt $sx ($y + $h)),
            (Pt ($sx + $stripeW) ($y + $h)),
            (Pt ($sx + $stripeW + $h) $y),
            (Pt ($sx + $h) $y)
        )
        $g.FillPolygon($brB, $pts)
    }
    $brA.Dispose(); $brB.Dispose()
    $g.Restore($st)
}

function Fill-RoundRect($g, $br, [float]$x, [float]$y, [float]$w, [float]$h, [float]$r) {
    $gp = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2.0
    $gp.AddArc($x, $y, $d, $d, 180, 90)
    $gp.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $gp.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $gp.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $gp.CloseFigure()
    $g.FillPath($br, $gp)
    $gp.Dispose()
}

function Draw-RoundRect($g, $pen, [float]$x, [float]$y, [float]$w, [float]$h, [float]$r) {
    $gp = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2.0
    $gp.AddArc($x, $y, $d, $d, 180, 90)
    $gp.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $gp.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $gp.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $gp.CloseFigure()
    $g.DrawPath($pen, $gp)
    $gp.Dispose()
}

# ===========================================================================
# PANEL A: NORTH SEA OFFSHORE OIL/WIND PLATFORM AT STORMY TWILIGHT
# Region: x=[16..1008], y=[16..616] (992 x 600, aspect 1.653:1)
# ===========================================================================
$stA = $g.Save()
$ax = 16; $ay = 16; $aw = 992; $ah = 600
# Subtle warm gallery mat border around painting
$brMat = New-Object System.Drawing.SolidBrush((Col 235 231 222))
$g.FillRectangle($brMat, $ax, $ay, $aw, $ah)
$brMat.Dispose()

$px = $ax + 26; $py = $ay + 24; $pw = $aw - 52; $ph = $ah - 68
$g.SetClip((New-Object System.Drawing.RectangleF $px, $py, $pw, $ph))

# 1. Dramatic twilight North Sea storm sky gradient
$horY = $py + 328
$skyRect = New-Object System.Drawing.RectangleF $px, $py, $pw, ($horY - $py + 8)
$skyBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.PointF $px, $py),
    (New-Object System.Drawing.PointF $px, ($horY + 8)),
    (Col 11 19 38),
    (Col 195 104 42)
)
$cb = New-Object System.Drawing.Drawing2D.ColorBlend
$cb.Colors = @(
    (Col 10 17 34),
    (Col 20 31 54),
    (Col 36 48 70),
    (Col 74 62 72),
    (Col 168 92 44),
    (Col 238 158 68)
)
$cb.Positions = @(0.0, 0.28, 0.56, 0.76, 0.90, 1.0)
$skyBrush.InterpolationColors = $cb
$g.FillRectangle($skyBrush, $skyRect)
$skyBrush.Dispose()

# Horizon warm twilight glow band (break in North Sea squall)
$glowPath = New-Object System.Drawing.Drawing2D.GraphicsPath
$glowPath.AddEllipse(($px + 200), ($horY - 115), 760, 210)
$pgb = New-Object System.Drawing.Drawing2D.PathGradientBrush($glowPath)
$pgb.CenterColor = Col 255 186 92 175
$pgb.SurroundColors = @((Col 220 110 40 0))
$g.FillPath($pgb, $glowPath)
$pgb.Dispose(); $glowPath.Dispose()

# 2. Brooding layered North Sea storm clouds (with warm amber lower rims!)
$rng = New-Object System.Random(5744)
for ($ci = 0; $ci -lt 26; $ci++) {
    $cx = $px - 80 + $rng.NextDouble() * ($pw + 160)
    $cy = $py + 12 + $rng.NextDouble() * 240
    $cw = 160 + $rng.NextDouble() * 340
    $ch = 36 + $rng.NextDouble() * 88
    # Warm under-rim highlight on lower clouds
    if ($cy -gt ($py + 150)) {
        $brRim = New-Object System.Drawing.SolidBrush((Col 214 128 62 55))
        $g.FillEllipse($brRim, [float]$cx, [float]($cy + 10), [float]$cw, [float]$ch)
        $brRim.Dispose()
    }
    $dark = 14 + [int]($rng.NextDouble() * 26)
    $brCld = New-Object System.Drawing.SolidBrush((Col $dark ($dark + 8) ($dark + 22) (110 + [int]($rng.NextDouble() * 85))))
    $g.FillEllipse($brCld, [float]$cx, [float]$cy, [float]$cw, [float]$ch)
    $brCld.Dispose()
}

# 3. Distant offshore wind turbines on left & far-right horizon
$wtPen = New-Object System.Drawing.Pen((Col 22 30 42 215), 3.0)
$wtPenThin = New-Object System.Drawing.Pen((Col 26 36 48 190), 2.0)
$brRedBcn = New-Object System.Drawing.SolidBrush((Col 255 68 48 235))
$turbines = @(
    @{ x = ($px + 115); h = 76; b = 36; a = 22 },
    @{ x = ($px + 205); h = 58; b = 28; a = 65 },
    @{ x = ($px + 275); h = 42; b = 21; a = 108 },
    @{ x = ($px + 868); h = 52; b = 25; a = 14 }
)
foreach ($wt in $turbines) {
    $wx = [float]$wt.x; $wh = [float]$wt.h; $brLen = [float]$wt.b; $ang0 = [float]$wt.a
    $wyTop = $horY - $wh
    $g.DrawLine($wtPen, $wx, $horY + 4, $wx, $wyTop)
    for ($b = 0; $b -lt 3; $b++) {
        $rad = ($ang0 + $b * 120.0) * [math]::PI / 180.0
        $bx = $wx + [math]::Cos($rad) * $brLen
        $by = $wyTop + [math]::Sin($rad) * $brLen
        $g.DrawLine($wtPenThin, $wx, $wyTop, [float]$bx, [float]$by)
    }
    $g.FillEllipse($brRedBcn, [float]($wx - 2.5), [float]($wyTop - 2.5), 5.0, 5.0)
}
$wtPen.Dispose(); $wtPenThin.Dispose()

# 4. Dark churning North Sea water base gradient
$seaRect = New-Object System.Drawing.RectangleF $px, $horY, $pw, ($py + $ph - $horY + 4)
$seaBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.PointF $px, $horY),
    (New-Object System.Drawing.PointF $px, ($py + $ph)),
    (Col 22 44 58),
    (Col 6 14 22)
)
$g.FillRectangle($seaBrush, $seaRect)
$seaBrush.Dispose()

# Warm amber reflection trail on water from twilight + rig floodlights
for ($ri = 0; $ri -lt 58; $ri++) {
    $t = [float]$ri / 58.0
    $wy = $horY + 3 + $t * $t * ($py + $ph - $horY - 12)
    $spread = 45 + $t * 240
    $rx = ($px + 560) + ($rng.NextDouble() - 0.5) * $spread * 1.4
    $rw = 28 + $rng.NextDouble() * (70 + $t * 140)
    $rh = 2.0 + $t * 5.5
    $alpha = [int](165 * (1.0 - $t * 0.52))
    $brRef = New-Object System.Drawing.SolidBrush((Col 248 (162 + [int]($rng.NextDouble() * 48)) 58 $alpha))
    $g.FillEllipse($brRef, [float]($rx - $rw * 0.5), [float]$wy, [float]$rw, [float]$rh)
    $brRef.Dispose()
}

# 5. HERO NORTH SEA OFFSHORE PLATFORM (Forties Alpha / HVDC Converter Rig)
$rigCx = $px + 565.0
$deckY = $horY - 56.0

# Subtle atmospheric amber halo behind rig from floodlights & flare
$rigGlow = New-Object System.Drawing.Drawing2D.GraphicsPath
$rigGlow.AddEllipse([float]($rigCx - 210), [float]($deckY - 140), 460, 260)
$rgPgb = New-Object System.Drawing.Drawing2D.PathGradientBrush($rigGlow)
$rgPgb.CenterColor = Col 255 178 72 118
$rgPgb.SurroundColors = @((Col 255 130 30 0))
$g.FillPath($rgPgb, $rigGlow)
$rgPgb.Dispose(); $rigGlow.Dispose()

# 4 heavy steel jacket legs + diagonal X-bracing into sea
$brSteelDk = New-Object System.Drawing.SolidBrush((Col 18 24 32))
$brSteelMd = New-Object System.Drawing.SolidBrush((Col 36 46 58))
$brSteelLit = New-Object System.Drawing.SolidBrush((Col 128 96 66))
$penTruss = New-Object System.Drawing.Pen((Col 24 32 42), 3.0)
$penTrussLit = New-Object System.Drawing.Pen((Col 188 136 74 175), 1.8)

$legTops = @(($rigCx - 115), ($rigCx - 42), ($rigCx + 42), ($rigCx + 115))
$legBots = @(($rigCx - 134), ($rigCx - 50), ($rigCx + 50), ($rigCx + 134))
for ($li = 0; $li -lt 4; $li++) {
    $lPts = [System.Drawing.PointF[]]@(
        (Pt ($legTops[$li] - 7) $deckY),
        (Pt ($legTops[$li] + 7) $deckY),
        (Pt ($legBots[$li] + 10) ($horY + 26)),
        (Pt ($legBots[$li] - 10) ($horY + 26))
    )
    $g.FillPolygon($brSteelDk, $lPts)
    # Amber floodlit edge strip on leg
    $g.DrawLine($penTrussLit, [float]($legTops[$li] + 5), [float]$deckY, [float]($legBots[$li] + 7), [float]($horY + 22))
}
# Cross-bracing K/X-trusses between legs
for ($li = 0; $li -lt 3; $li++) {
    $xA1 = [float]$legTops[$li]; $xB1 = [float]$legTops[$li + 1]
    $xA2 = [float]$legBots[$li]; $xB2 = [float]$legBots[$li + 1]
    $g.DrawLine($penTruss, $xA1, $deckY + 6, $xB2, $horY + 14)
    $g.DrawLine($penTruss, $xB1, $deckY + 6, $xA2, $horY + 14)
    $g.DrawLine($penTruss, ($xA1 + $xA2) * 0.5, ($deckY + $horY) * 0.5, ($xB1 + $xB2) * 0.5, ($deckY + $horY) * 0.5)
}

# Main cellar & production decks
$g.FillRectangle($brSteelDk, [float]($rigCx - 142), [float]($deckY - 26), 284, 30)
$g.FillRectangle($brSteelMd, [float]($rigCx - 134), [float]($deckY - 62), 268, 36)
# Amber-lit upper deck rim
$g.FillRectangle($brSteelLit, [float]($rigCx - 134), [float]($deckY - 28), 268, 3)
$g.FillRectangle($brSteelLit, [float]($rigCx - 134), [float]($deckY - 63), 268, 3)

# Living quarters & control block (left side of topside) + glowing warm porthole windows!
$g.FillRectangle($brSteelDk, [float]($rigCx - 128), [float]($deckY - 120), 92, 58)
$g.FillRectangle($brSteelMd, [float]($rigCx - 124), [float]($deckY - 116), 84, 52)
$brWin = New-Object System.Drawing.SolidBrush((Col 255 212 118))
for ($row = 0; $row -lt 3; $row++) {
    for ($col = 0; $col -lt 6; $col++) {
        $g.FillRectangle($brWin, [float]($rigCx - 118 + $col * 13), [float]($deckY - 108 + $row * 14), 7, 6)
    }
}
# Cantilevered Helideck on far left of living block
$heliPts = [System.Drawing.PointF[]]@(
    (Pt ($rigCx - 186) ($deckY - 118)),
    (Pt ($rigCx - 118) ($deckY - 118)),
    (Pt ($rigCx - 126) ($deckY - 108)),
    (Pt ($rigCx - 178) ($deckY - 108))
)
$g.FillPolygon($brSteelMd, $heliPts)
$g.DrawLine($penTruss, [float]($rigCx - 174), [float]($deckY - 108), [float]($rigCx - 126), [float]($deckY - 72))
$brHeliRim = New-Object System.Drawing.SolidBrush((Col 240 190 70))
$g.FillRectangle($brHeliRim, [float]($rigCx - 185), [float]($deckY - 120), 66, 2.5)
$brHeliRim.Dispose()

# Process / HVDC converter hall (right side of topside)
$g.FillRectangle($brSteelDk, [float]($rigCx + 28), [float]($deckY - 104), 98, 42)
$g.FillRectangle($brSteelMd, [float]($rigCx + 34), [float]($deckY - 98), 86, 34)
# Tall exhaust stacks & antenna mast
$g.FillRectangle($brSteelDk, [float]($rigCx + 96), [float]($deckY - 154), 10, 52)
$g.FillRectangle($brSteelDk, [float]($rigCx + 110), [float]($deckY - 146), 8, 44)

# Tall Lattice Drilling Derrick (center)
$derTopY = $deckY - 218.0
$derBotY = $deckY - 60.0
$g.DrawLine($penTruss, [float]($rigCx - 24), [float]$derBotY, [float]($rigCx - 7), [float]$derTopY)
$g.DrawLine($penTruss, [float]($rigCx + 24), [float]$derBotY, [float]($rigCx + 7), [float]$derTopY)
$g.DrawLine($penTrussLit, [float]($rigCx + 22), [float]$derBotY, [float]($rigCx + 6), [float]$derTopY)
for ($di = 0; $di -lt 7; $di++) {
    $t0 = $di / 7.0; $t1 = ($di + 1) / 7.0
    $y0 = $derBotY + ($derTopY - $derBotY) * $t0
    $y1 = $derBotY + ($derTopY - $derBotY) * $t1
    $hw0 = 24.0 * (1.0 - $t0) + 7.0 * $t0
    $hw1 = 24.0 * (1.0 - $t1) + 7.0 * $t1
    $g.DrawLine($penTruss, [float]($rigCx - $hw0), [float]$y0, [float]($rigCx + $hw0), [float]$y0)
    $g.DrawLine($penTruss, [float]($rigCx - $hw0), [float]$y0, [float]($rigCx + $hw1), [float]$y1)
    $g.DrawLine($penTruss, [float]($rigCx + $hw0), [float]$y0, [float]($rigCx - $hw1), [float]$y1)
}
# Red aviation beacon atop derrick
$g.FillEllipse($brRedBcn, [float]($rigCx - 3.5), [float]($derTopY - 6), 7.0, 7.0)

# Pedestal Crane (left)
$g.DrawLine($penTruss, [float]($rigCx - 42), [float]($deckY - 64), [float]($rigCx - 118), [float]($deckY - 175))
$g.DrawLine($penTrussLit, [float]($rigCx - 40), [float]($deckY - 64), [float]($rigCx - 115), [float]($deckY - 175))

# Diagonal Lattice Flare Boom (extending right) + Roaring Amber Gas Flare!
$flX = $rigCx + 225.0
$flY = $deckY - 172.0
$g.DrawLine($penTruss, [float]($rigCx + 116), [float]($deckY - 72), [float]$flX, [float]$flY)
$g.DrawLine($penTruss, [float]($rigCx + 124), [float]($deckY - 62), [float]$flX, [float]$flY)
$g.DrawLine($penTrussLit, [float]($rigCx + 118), [float]($deckY - 70), [float]$flX, [float]$flY)

# Gas flare radial bloom + bright flame core
$flPath = New-Object System.Drawing.Drawing2D.GraphicsPath
$flPath.AddEllipse([float]($flX - 72), [float]($flY - 66), 156, 132)
$flPgb = New-Object System.Drawing.Drawing2D.PathGradientBrush($flPath)
$flPgb.CenterColor = Col 255 190 64 215
$flPgb.SurroundColors = @((Col 255 92 18 0))
$g.FillPath($flPgb, $flPath)
$flPgb.Dispose(); $flPath.Dispose()

$flamePts = [System.Drawing.PointF[]]@(
    (Pt ($flX - 2) ($flY + 2)),
    (Pt ($flX + 12) ($flY - 22)),
    (Pt ($flX + 34) ($flY - 34)),
    (Pt ($flX + 22) ($flY - 6)),
    (Pt ($flX + 6) ($flY + 6))
)
$brFlOut = New-Object System.Drawing.SolidBrush((Col 255 148 36 240))
$brFlIn = New-Object System.Drawing.SolidBrush((Col 255 245 190 255))
$g.FillPolygon($brFlOut, $flamePts)
$g.FillEllipse($brFlIn, [float]($flX + 1), [float]($flY - 12), 14, 14)
$brFlOut.Dispose(); $brFlIn.Dispose()

# Warm Amber Deck Floodlights (glow stars + cones!)
foreach ($lx in @(($rigCx - 110), ($rigCx - 55), ($rigCx - 5), ($rigCx + 42), ($rigCx + 92), ($rigCx + 122))) {
    $ly = $deckY - 36.0
    $flp = New-Object System.Drawing.Drawing2D.GraphicsPath
    $flp.AddEllipse([float]($lx - 26), [float]($ly - 26), 52, 52)
    $fpb = New-Object System.Drawing.Drawing2D.PathGradientBrush($flp)
    $fpb.CenterColor = Col 255 215 110 215
    $fpb.SurroundColors = @((Col 255 155 40 0))
    $g.FillPath($fpb, $flp)
    $fpb.Dispose(); $flp.Dispose()
    $g.FillEllipse($brWin, [float]($lx - 4), [float]($ly - 4), 8, 8)
}

# 6. Foreground Stormy North Sea Swells, Whitecap Spray & Wave Crests
for ($wi = 0; $wi -lt 110; $wi++) {
    $t = [float]$wi / 110.0
    $wy = $horY + 12 + $t * $t * ($py + $ph - $horY - 10)
    $wx = $px - 60 + $rng.NextDouble() * ($pw + 120)
    $ww = 55 + $t * 230 + $rng.NextDouble() * 110
    $wh = 5 + $t * 24
    # Deep trough shadow
    $brSw = New-Object System.Drawing.SolidBrush((Col (8 + [int](10*(1-$t))) (22 + [int](16*(1-$t))) (34 + [int](20*(1-$t))) (155 + [int]($t*70))))
    $g.FillEllipse($brSw, [float]$wx, [float]$wy, [float]$ww, [float]$wh)
    $brSw.Dispose()
    # Foam/amber-tinted crest edge
    $nearRig = [math]::Abs(($wx + $ww * 0.5) - $rigCx) -lt (130 + $t * 140)
    if ($nearRig) {
        $penCr = New-Object System.Drawing.Pen((Col 240 172 86 (115 + [int]($t * 75))), [float](1.4 + $t * 2.2))
    } else {
        $penCr = New-Object System.Drawing.Pen((Col 156 184 202 (85 + [int]($t * 85))), [float](1.2 + $t * 2.0))
    }
    $g.DrawArc($penCr, [float]($wx + 6), [float]($wy - 1), [float]($ww - 12), [float]($wh * 0.8), 195, 150)
    $penCr.Dispose()
}
# Sea spray bursting around jacket legs
for ($si = 0; $si -lt 42; $si++) {
    $sx = ($rigCx - 145) + $rng.NextDouble() * 290
    $sy = $horY + 14 + $rng.NextDouble() * 22
    $sr = 3 + $rng.NextDouble() * 14
    $brSp = New-Object System.Drawing.SolidBrush((Col 214 218 222 (75 + [int]($rng.NextDouble() * 90))))
    $g.FillEllipse($brSp, [float]$sx, [float]$sy, [float]($sr * 1.9), [float]($sr * 0.65))
    $brSp.Dispose()
}

$brSteelDk.Dispose(); $brSteelMd.Dispose(); $brSteelLit.Dispose(); $penTruss.Dispose(); $penTrussLit.Dispose(); $brWin.Dispose(); $brRedBcn.Dispose()
$g.Restore($stA)

# Fine mat bevel rule + museum print caption below painting
$penMat = New-Object System.Drawing.Pen((Col 158 152 142), 2.0)
$g.DrawRectangle($penMat, $px - 1, $py - 1, $pw + 2, $ph + 2)
$penMat.Dispose()
Draw-Txt $g "NORTH SEA  ·  FORTIES SECTOR OFFSHORE HVDC PLATFORM  ·  57°44'N 00°55'E" "Bahnschrift" 17 ([System.Drawing.FontStyle]::Regular) (Col 58 62 70) ($ax + $aw * 0.5) ($ay + $ah - 22)

# ===========================================================================
# PANEL B: 500 V DC PASCHEN-SAFE LOCKOUT / TAGOUT SAFETY BOARD
# Region: x=[1040..2032], y=[16..576] (992 x 560, aspect 1.771:1)
# ===========================================================================
$stB = $g.Save()
$bx = 1040; $by = 16; $bw = 992; $bh = 560
$g.SetClip((New-Object System.Drawing.RectangleF $bx, $by, $bw, $bh))

# Brushed warm-ivory aerospace enamel board base
$brBgB = New-Object System.Drawing.SolidBrush((Col 236 232 220))
$g.FillRectangle($brBgB, $bx, $by, $bw, $bh)
$brBgB.Dispose()

# Outer dark anodized border frame line
$penBdr = New-Object System.Drawing.Pen((Col 26 30 36), 8.0)
$g.DrawRectangle($penBdr, $bx + 4, $by + 4, $bw - 8, $bh - 8)
$penBdr.Dispose()

# Top black/amber diagonal hazard stripe
Draw-HazardBand $g ($bx + 8) ($by + 8) ($bw - 16) 34 (Col 236 168 24) (Col 22 24 28) 26

# Dark charcoal title banner
$brHdr = New-Object System.Drawing.SolidBrush((Col 24 29 36))
$g.FillRectangle($brHdr, $bx + 8, $by + 42, $bw - 16, 78)
$brHdr.Dispose()
Draw-Txt $g "500 V DC PASCHEN-SAFE LOCKOUT / TAGOUT" "Bahnschrift" 41 ([System.Drawing.FontStyle]::Bold) (Col 248 246 240) ($bx + $bw * 0.5) ($by + 82)

# High-contrast amber sub-banner
$brSub = New-Object System.Drawing.SolidBrush((Col 234 166 24))
$g.FillRectangle($brSub, $bx + 8, $by + 120, $bw - 16, 38)
$brSub.Dispose()
Draw-Txt $g "1 BAR N2 SEALED BREAKERS  ·  FSP-1/2/3 MICROGRID" "Bahnschrift" 24 ([System.Drawing.FontStyle]::Bold) (Col 18 20 24) ($bx + $bw * 0.5) ($by + 140)

# Center Single-Line Power Bus Diagram Inset (crisp dark blueprint slate)
$dx = $bx + 24; $dy = $by + 170; $dw = $bw - 48; $dh = 242
$brDiag = New-Object System.Drawing.SolidBrush((Col 22 31 42))
Fill-RoundRect $g $brDiag $dx $dy $dw $dh 8
$brDiag.Dispose()
$penDiagGrid = New-Object System.Drawing.Pen((Col 36 52 70), 1.0)
for ($gx = $dx + 32; $gx -lt ($dx + $dw); $gx += 32) { $g.DrawLine($penDiagGrid, $gx, $dy + 4, $gx, $dy + $dh - 4) }
for ($gy = $dy + 32; $gy -lt ($dy + $dh); $gy += 32) { $g.DrawLine($penDiagGrid, $dx + 4, $gy, $dx + $dw - 4, $gy) }
$penDiagGrid.Dispose()

Draw-Txt $g "ARCADIA-1 HVDC SINGLE-LINE BUS SCHEMATIC" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 136 184 214) ($dx + 18) ($dy + 16) "Near" "Center"
Draw-Txt $g "NOMINAL: +500 V DC  |  PASCHEN MIN: 350 V (6 mbar CO2)" "Consolas" 14 ([System.Drawing.FontStyle]::Bold) (Col 242 184 64) ($dx + $dw - 18) ($dy + 16) "Far" "Center"

# 3 FSP Reactor source boxes + N2 sealed breaker pods -> Bus A / Bus B -> Feeders
$penBusPos = New-Object System.Drawing.Pen((Col 246 172 34), 4.5)
$penBusNeg = New-Object System.Drawing.Pen((Col 82 178 228), 3.5)
$penWire = New-Object System.Drawing.Pen((Col 226 232 238), 2.5)
$brBoxFsp = New-Object System.Drawing.SolidBrush((Col 34 48 64))
$penBoxFsp = New-Object System.Drawing.Pen((Col 238 172 36), 2.2)
$brN2 = New-Object System.Drawing.SolidBrush((Col 28 74 58))
$penN2 = New-Object System.Drawing.Pen((Col 92 214 148), 2.0)

$busAx = $dx + 515.0
$busBx = $dx + 558.0
$g.DrawLine($penBusPos, $busAx, $dy + 36, $busAx, $dy + $dh - 26)
$g.DrawLine($penBusNeg, $busBx, $dy + 36, $busBx, $dy + $dh - 26)
Draw-Txt $g "+500V" "Consolas" 13 ([System.Drawing.FontStyle]::Bold) (Col 246 172 34) $busAx ($dy + $dh - 14)
Draw-Txt $g "0V RTN" "Consolas" 13 ([System.Drawing.FontStyle]::Bold) (Col 82 178 228) $busBx ($dy + $dh - 14)

$fspNames = @("FSP-1 · 40 kWe", "FSP-2 · 40 kWe", "FSP-3 · 40 kWe")
$cbNames = @("CB-101 [1 BAR N2]", "CB-102 [1 BAR N2]", "CB-103 [1 BAR N2]")
for ($fi = 0; $fi -lt 3; $fi++) {
    $fy = $dy + 56.0 + $fi * 62.0
    # Reactor box
    Fill-RoundRect $g $brBoxFsp ($dx + 22) ($fy - 20) 152 40 5
    Draw-RoundRect $g $penBoxFsp ($dx + 22) ($fy - 20) 152 40 5
    Draw-Txt $g $fspNames[$fi] "Bahnschrift" 17 ([System.Drawing.FontStyle]::Bold) (Col 244 244 240) ($dx + 98) $fy
    # Wire to N2 sealed breaker
    $g.DrawLine($penWire, $dx + 174, $fy, $dx + 228, $fy)
    # 1 BAR N2 Sealed Breaker pod
    Fill-RoundRect $g $brN2 ($dx + 228) ($fy - 18) 196 36 5
    Draw-RoundRect $g $penN2 ($dx + 228) ($fy - 18) 196 36 5
    Draw-Txt $g $cbNames[$fi] "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 182 248 206) ($dx + 326) $fy
    # Wire to +500V DC bus
    $g.DrawLine($penBusPos, $dx + 424, $fy, $busAx, $fy)
    $g.FillEllipse((New-Object System.Drawing.SolidBrush((Col 246 172 34))), [float]($busAx - 5), [float]($fy - 5), 10, 10)
}

# Right-hand distribution load feeders
$loads = @("H1 NOC & CREW HAB", "H2 AGRONOMY & LABS", "H3 GEOPHYSICS & FAB", "ISRU SABATIER + RODWELL")
for ($li = 0; $li -lt 4; $li++) {
    $ly = $dy + 48.0 + $li * 47.0
    $g.DrawLine($penBusPos, $busAx, $ly, $dx + 632, $ly)
    $g.DrawLine($penBusNeg, $busBx, $ly + 8, $dx + 632, $ly + 8)
    $g.FillEllipse((New-Object System.Drawing.SolidBrush((Col 246 172 34))), [float]($busAx - 4.5), [float]($ly - 4.5), 9, 9)
    # Isolator box
    $brLd = New-Object System.Drawing.SolidBrush((Col 36 50 66))
    $penLd = New-Object System.Drawing.Pen((Col 124 166 198), 1.8)
    Fill-RoundRect $g $brLd ($dx + 632) ($ly - 13) 288 30 4
    Draw-RoundRect $g $penLd ($dx + 632) ($ly - 13) 288 30 4
    $brLd.Dispose(); $penLd.Dispose()
    Draw-Txt $g $loads[$li] "Bahnschrift" 16 ([System.Drawing.FontStyle]::Bold) (Col 232 238 244) ($dx + 776) ($ly + 2)
}
$penBusPos.Dispose(); $penBusNeg.Dispose(); $penWire.Dispose(); $brBoxFsp.Dispose(); $penBoxFsp.Dispose(); $brN2.Dispose(); $penN2.Dispose()

# Bottom 2-column mandatory LOTO checklist & signoff
$brWarnBox = New-Object System.Drawing.SolidBrush((Col 188 36 30))
Fill-RoundRect $g $brWarnBox ($bx + 24) ($by + 426) 574 112 6
$brWarnBox.Dispose()
$brWarnIn = New-Object System.Drawing.SolidBrush((Col 246 244 238))
Fill-RoundRect $g $brWarnIn ($bx + 30) ($by + 456) 562 76 4
$brWarnIn.Dispose()
Draw-Txt $g "MANDATORY ZERO-ENERGY LOTO PROTOCOL (DO NOT BYPASS)" "Bahnschrift" 18 ([System.Drawing.FontStyle]::Bold) (Col 255 255 255) ($bx + 311) ($by + 441)
Draw-Txt $g "1. CONFIRM N2 CANISTER >= 1.0 BAR BEFORE BREAKER TRIP" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 28 30 34) ($bx + 42) ($by + 472) "Near" "Center"
Draw-Txt $g "2. APPLY PERSONAL RED ANODIZED PADLOCK + SIGNED TAG" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 28 30 34) ($bx + 42) ($by + 494) "Near" "Center"
Draw-Txt $g "3. TEST +500V TO RTN = 0.0 V DC (FLUKE 87V CAT IV)" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 28 30 34) ($bx + 42) ($by + 516) "Near" "Center"

$brSign = New-Object System.Drawing.SolidBrush((Col 30 36 44))
Fill-RoundRect $g $brSign ($bx + 616) ($by + 426) 352 112 6
$brSign.Dispose()
Draw-Txt $g "POWER & SCADA LEAD" "Bahnschrift" 16 ([System.Drawing.FontStyle]::Bold) (Col 238 172 36) ($bx + 792) ($by + 446)
Draw-Txt $g "CALLUM 'CAL' MACLEOD" "Bahnschrift" 24 ([System.Drawing.FontStyle]::Bold) (Col 248 248 246) ($bx + 792) ($by + 476)
Draw-Txt $g "MERIDIAN SITE SERVICES · H1 NOC" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 176 196 212) ($bx + 792) ($by + 506)
Draw-Txt $g "LOCK CLIP MOUNTED BELOW ↓" "Consolas" 13 ([System.Drawing.FontStyle]::Bold) (Col 238 122 86) ($bx + 792) ($by + 526)
$g.Restore($stB)

# ===========================================================================
# PANEL C: TOP TECHNICAL MANUAL COVER ("FSP-40kWe PMAD")
# Region: x=[16..512], y=[640..1310] (496 x 670)
# ===========================================================================
$cx = 16; $cy = 640; $cw = 496; $ch = 670
$brMan1 = New-Object System.Drawing.SolidBrush((Col 34 39 46))
$g.FillRectangle($brMan1, $cx, $cy, $cw, $ch)
$brMan1.Dispose()
# Subtle binder spine left edge band
$brSp1 = New-Object System.Drawing.SolidBrush((Col 24 28 34))
$g.FillRectangle($brSp1, $cx, $cy, 44, $ch)
$brSp1.Dispose()
# Bold safety ochre top band
$brOch = New-Object System.Drawing.SolidBrush((Col 228 156 26))
$g.FillRectangle($brOch, $cx + 44, $cy + 36, $cw - 44, 118)
$g.FillRectangle($brOch, $cx + 44, $cy + $ch - 72, $cw - 44, 24)
$brOch.Dispose()
Draw-Txt $g "MERIDIAN SITE SERVICES  ·  TECHNICAL MANUAL" "Bahnschrift" 18 ([System.Drawing.FontStyle]::Bold) (Col 20 22 26) ($cx + 270) ($cy + 64)
Draw-Txt $g "FSP-40kWe PMAD" "Bahnschrift" 48 ([System.Drawing.FontStyle]::Bold) (Col 18 20 24) ($cx + 270) ($cy + 116)
Draw-Txt $g "500 V DC MICROGRID & PASCHEN-SAFE" "Bahnschrift" 22 ([System.Drawing.FontStyle]::Bold) (Col 238 236 228) ($cx + 270) ($cy + 196)
Draw-Txt $g "1 BAR N2 SEALED SWITCHGEAR HANDBOOK" "Bahnschrift" 19 ([System.Drawing.FontStyle]::Regular) (Col 186 196 208) ($cx + 270) ($cy + 226)
# Crisp white schematic block graphic on cover
$penCov = New-Object System.Drawing.Pen((Col 196 208 220), 2.5)
$g.DrawRectangle($penCov, $cx + 96, $cy + 272, 348, 224)
$g.DrawRectangle($penCov, $cx + 126, $cy + 306, 110, 68)
$g.DrawRectangle($penCov, $cx + 298, $cy + 306, 118, 68)
$g.DrawLine($penCov, $cx + 236, $cy + 340, $cx + 298, $cy + 340)
$g.DrawRectangle($penCov, $cx + 126, $cy + 404, 290, 62)
$g.DrawLine($penCov, $cx + 181, $cy + 374, $cx + 181, $cy + 404)
$g.DrawLine($penCov, $cx + 357, $cy + 374, $cx + 357, $cy + 404)
$penCov.Dispose()
Draw-Txt $g "FSP-1/2/3" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) (Col 236 174 44) ($cx + 181) ($cy + 340)
Draw-Txt $g "1 BAR N2" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) (Col 124 226 164) ($cx + 357) ($cy + 340)
Draw-Txt $g "+500V DC ARCADIA RING BUS" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) (Col 236 240 244) ($cx + 271) ($cy + 435)
Draw-Txt $g "REV 4.2  ·  DOC-PWR-040  ·  C. MACLEOD" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) (Col 214 218 222) ($cx + 270) ($cy + 558)

# ===========================================================================
# PANEL D: BOTTOM TECHNICAL MANUAL COVER ("SCADA / TELEOPS COMMS")
# Region: x=[528..1024], y=[640..1310] (496 x 670)
# ===========================================================================
$dx2 = 528; $dy2 = 640
$brMan2 = New-Object System.Drawing.SolidBrush((Col 24 42 66))
$g.FillRectangle($brMan2, $dx2, $dy2, 496, 670)
$brMan2.Dispose()
$brSp2 = New-Object System.Drawing.SolidBrush((Col 16 28 46))
$g.FillRectangle($brSp2, $dx2, $dy2, 44, 670)
$brSp2.Dispose()
$brStripe2 = New-Object System.Drawing.SolidBrush((Col 44 134 114))
$g.FillRectangle($brStripe2, $dx2 + 44, $dy2 + 44, 452, 108)
$brStripe2.Dispose()
Draw-Txt $g "ARCADIA-1 OPERATIONS  ·  VOL. II" "Bahnschrift" 18 ([System.Drawing.FontStyle]::Bold) (Col 226 244 238) ($dx2 + 270) ($dy2 + 72)
Draw-Txt $g "SCADA & TELEOPS" "Bahnschrift" 44 ([System.Drawing.FontStyle]::Bold) (Col 250 250 248) ($dx2 + 270) ($dy2 + 118)
Draw-Txt $g "UHF/VHF COMMS · FSP TELEMETRY BUS" "Bahnschrift" 20 ([System.Drawing.FontStyle]::Bold) (Col 200 220 236) ($dx2 + 270) ($dy2 + 194)
# Crisp white RF / optical telemetry block diagram on Manual #2 cover
$penSc = New-Object System.Drawing.Pen((Col 176 208 228), 2.2)
$g.DrawRectangle($penSc, $dx2 + 96, $dy2 + 258, 348, 224)
$g.DrawEllipse($penSc, $dx2 + 128, $dy2 + 294, 86, 86)
$g.DrawLine($penSc, $dx2 + 171, $dy2 + 294, $dx2 + 171, $dy2 + 380)
$g.DrawLine($penSc, $dx2 + 128, $dy2 + 337, $dx2 + 214, $dy2 + 337)
$g.DrawRectangle($penSc, $dx2 + 264, $dy2 + 302, 148, 70)
$g.DrawLine($penSc, $dx2 + 214, $dy2 + 337, $dx2 + 264, $dy2 + 337)
# Subtle RF carrier sine wave bar at bottom of cover inset
for ($wi = 0; $wi -lt 14; $wi++) {
    $wx0 = $dx2 + 122 + $wi * 21
    $wy0 = $dy2 + 432 + [math]::Sin($wi * 1.1) * 18
    $wy1 = $dy2 + 432 + [math]::Sin(($wi + 1) * 1.1) * 18
    $g.DrawLine($penSc, [float]$wx0, [float]$wy0, [float]($wx0 + 21), [float]$wy1)
}
$penSc.Dispose()
Draw-Txt $g "446 MHz" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) (Col 126 228 196) ($dx2 + 338) ($dy2 + 337)
Draw-Txt $g "H1 NOC COMMAND BAY · REV 3.1" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) (Col 234 186 72) ($dx2 + 270) ($dy2 + 560)

# ===========================================================================
# PANEL E: OPEN TECHNICAL WIRING PRINTOUT (HELD DOWN BY BASALT COBBLE!)
# Region: x=[1040..2032], y=[600..1310] (992 x 710, aspect 1.397:1)
# ===========================================================================
$ex = 1040; $ey = 600; $ew = 992; $eh = 710
$brPap = New-Object System.Drawing.SolidBrush((Col 214 208 194))
$g.FillRectangle($brPap, $ex, $ey, $ew, $eh)
$brPap.Dispose()

# Fine cyan-blue engineering blueprint grid
$penGridP = New-Object System.Drawing.Pen((Col 164 182 198), 1.4)
for ($gx = $ex + 24; $gx -lt ($ex + $ew - 20); $gx += 28) { $g.DrawLine($penGridP, $gx, $ey + 20, $gx, $ey + $eh - 20) }
for ($gy = $ey + 24; $gy -lt ($ey + $eh - 20); $gy += 28) { $g.DrawLine($penGridP, $ex + 20, $gy, $ex + $ew - 20, $gy) }
$penGridP.Dispose()

# Engineering border & title block
$penInk = New-Object System.Drawing.Pen((Col 30 42 58), 3.0)
$penInkThin = New-Object System.Drawing.Pen((Col 44 64 88), 1.8)
$g.DrawRectangle($penInk, $ex + 24, $ey + 24, $ew - 48, $eh - 48)
$g.DrawRectangle($penInk, $ex + $ew - 344, $ey + $eh - 134, 320, 110)
Draw-Txt $g "DWG: ARC-PWR-500-04  |  SHEET 4 OF 12" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 26 36 50) ($ex + $ew - 184) ($ey + $eh - 108)
Draw-Txt $g "FSP-40kWe PMAD BUS TIE WIRING" "Bahnschrift" 18 ([System.Drawing.FontStyle]::Bold) (Col 22 30 44) ($ex + $ew - 184) ($ey + $eh - 78)
Draw-Txt $g "CHECKED: C. MACLEOD  ·  1 BAR N2" "Consolas" 14 ([System.Drawing.FontStyle]::Bold) (Col 46 64 86) ($ex + $ew - 184) ($ey + $eh - 48)

# Detailed wiring schematic lines, relays, breakers, terminal strips
Draw-Txt $g "500 V DC RING BUS & BREAKER INTERLOCK SCHEMATIC" "Bahnschrift" 24 ([System.Drawing.FontStyle]::Bold) (Col 24 38 56) ($ex + 46) ($ey + 54) "Near" "Center"
for ($row = 0; $row -lt 4; $row++) {
    $ry = $ey + 128 + $row * 116
    $g.DrawLine($penInk, $ex + 56, $ry, $ex + 890, $ry)
    $g.DrawLine($penInkThin, $ex + 56, $ry + 28, $ex + 890, $ry + 28)
    # Schematic component boxes along each rung
    $g.FillRectangle((New-Object System.Drawing.SolidBrush((Col 214 208 194))), $ex + 140, $ry - 22, 124, 44)
    $g.DrawRectangle($penInk, $ex + 140, $ry - 22, 124, 44)
    Draw-Txt $g ("PMAD-0" + ($row + 1)) "Consolas" 17 ([System.Drawing.FontStyle]::Bold) (Col 26 38 54) ($ex + 202) $ry

    $g.FillRectangle((New-Object System.Drawing.SolidBrush((Col 214 208 194))), $ex + 360, $ry - 22, 148, 44)
    $g.DrawRectangle($penInk, $ex + 360, $ry - 22, 148, 44)
    Draw-Txt $g ("CB-10" + ($row + 1) + " N2") "Consolas" 17 ([System.Drawing.FontStyle]::Bold) (Col 26 38 54) ($ex + 434) $ry

    # Breaker contact symbol
    $g.DrawEllipse($penInk, $ex + 592, $ry - 18, 36, 36)
    $g.DrawLine($penInk, $ex + 600, $ry + 10, $ex + 622, $ry - 12)
    Draw-Txt $g ("J" + ($row + 1) + " +500V") "Consolas" 15 ([System.Drawing.FontStyle]::Bold) (Col 36 52 72) ($ex + 748) ($ry - 12)
}
# Vertical tie bus
$g.DrawLine($penInk, $ex + 670, $ey + 106, $ex + 670, $ey + 528)
$g.DrawLine($penInkThin, $ex + 694, $ey + 106, $ex + 694, $ey + 528)

# Red grease-pencil field checkmarks & Cal's handwritten margin note!
$penRed = New-Object System.Drawing.Pen((Col 196 34 28 225), 5.0)
$g.DrawEllipse($penRed, $ex + 344, $ey + 214, 180, 62)
# Checkmark next to CB-102
$g.DrawLine($penRed, $ex + 536, $ey + 242, $ex + 550, $ey + 258)
$g.DrawLine($penRed, $ex + 550, $ey + 258, $ex + 576, $ey + 224)
Draw-Txt $g "N2 = 1.04 BAR OK - CM" "Segoe Print" 20 ([System.Drawing.FontStyle]::Bold) (Col 188 32 26) ($ex + 440) ($ey + 292)
Draw-Txt $g "TESTED SOL 42 · ZERO DRIFT" "Segoe Print" 18 ([System.Drawing.FontStyle]::Bold) (Col 188 32 26) ($ex + 220) ($ey + 610)
# Subtle faint coffee ring smudge near bottom left
$penCof = New-Object System.Drawing.Pen((Col 142 98 62 42), 6.0)
$g.DrawEllipse($penCof, $ex + 72, $ey + 540, 96, 94)
$penCof.Dispose(); $penRed.Dispose(); $penInk.Dispose(); $penInkThin.Dispose()

# ===========================================================================
# PANEL F: MANUAL SPINES (horizontal strips)
# Region: x=[16..1024], y=[1330..1490]
# ===========================================================================
$brSpA = New-Object System.Drawing.SolidBrush((Col 34 39 46))
$g.FillRectangle($brSpA, 16, 1330, 1008, 74)
$brSpA.Dispose()
$brSpA2 = New-Object System.Drawing.SolidBrush((Col 228 156 26))
$g.FillRectangle($brSpA2, 16, 1330, 96, 74)
$g.FillRectangle($brSpA2, 928, 1330, 96, 74)
$brSpA2.Dispose()
Draw-Txt $g "FSP-40kWe PMAD  ·  500V DC MICROGRID  ·  VOL. I" "Bahnschrift" 30 ([System.Drawing.FontStyle]::Bold) (Col 246 244 238) 520 1367

$brSpB = New-Object System.Drawing.SolidBrush((Col 24 42 66))
$g.FillRectangle($brSpB, 16, 1414, 1008, 74)
$brSpB.Dispose()
$brSpB2 = New-Object System.Drawing.SolidBrush((Col 44 134 114))
$g.FillRectangle($brSpB2, 16, 1414, 96, 74)
$g.FillRectangle($brSpB2, 928, 1414, 96, 74)
$brSpB2.Dispose()
Draw-Txt $g "SCADA / TELEOPS COMMS  ·  H1 NOC  ·  VOL. II" "Bahnschrift" 30 ([System.Drawing.FontStyle]::Bold) (Col 242 246 248) 520 1451

# ===========================================================================
# PANEL G: EMBROIDERED SCOTTISH SALTIRE VELCRO PATCH
# Region: x=[16..512], y=[1520..1850] (496 x 330, exact 3:2 flag ratio)
# ===========================================================================
$stG = $g.Save()
$gx = 16; $gy = 1520; $gw = 496; $gh = 330
$g.SetClip((New-Object System.Drawing.RectangleF $gx, $gy, $gw, $gh))
# Authentic Scottish Pantone 300 Royal Blue
$brScot = New-Object System.Drawing.SolidBrush((Col 0 94 184))
$g.FillRectangle($brScot, $gx, $gy, $gw, $gh)
$brScot.Dispose()
# White St. Andrew's Saltire Cross
$penSalt = New-Object System.Drawing.Pen((Col 244 244 240), 66.0)
$g.DrawLine($penSalt, $gx - 10, $gy - 10, $gx + $gw + 10, $gy + $gh + 10)
$g.DrawLine($penSalt, $gx + $gw + 10, $gy - 10, $gx - 10, $gy + $gh + 10)
$penSalt.Dispose()
# Subtle diagonal embroidery stitch lines across entire patch
$penSt = New-Object System.Drawing.Pen((Col 255 255 255 28), 2.0)
for ($sx = $gx - $gh; $sx -lt ($gx + $gw + $gh); $sx += 6) {
    $g.DrawLine($penSt, $sx, $gy, $sx + $gh * 0.45, $gy + $gh)
}
$penSt.Dispose()
# Thick dark-navy merrowed stitched border
$penMer = New-Object System.Drawing.Pen((Col 18 34 62), 20.0)
$g.DrawRectangle($penMer, $gx + 10, $gy + 10, $gw - 20, $gh - 20)
$penMer.Dispose()
$penMerDash = New-Object System.Drawing.Pen((Col 68 98 148), 3.0)
$penMerDash.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dot
$g.DrawRectangle($penMerDash, $gx + 14, $gy + 14, $gw - 28, $gh - 28)
$penMerDash.Dispose()
$g.Restore($stG)

# ===========================================================================
# PANEL H: LOTO RED DANGER HANGING TAG
# Region: x=[540..980], y=[1520..2024] (440 x 504)
# ===========================================================================
$tx = 540; $ty = 1520; $tw = 440; $th = 504
$brTagW = New-Object System.Drawing.SolidBrush((Col 218 214 204))
$g.FillRectangle($brTagW, $tx, $ty, $tw, $th)
$brTagW.Dispose()
$brTagBlk = New-Object System.Drawing.SolidBrush((Col 20 22 26))
$g.FillRectangle($brTagBlk, $tx + 14, $ty + 62, $tw - 28, 134)
$brTagBlk.Dispose()
$brTagRed = New-Object System.Drawing.SolidBrush((Col 206 28 24))
$g.FillEllipse($brTagRed, $tx + 46, $ty + 74, $tw - 92, 110)
$brTagRed.Dispose()
$penTagW = New-Object System.Drawing.Pen((Col 248 248 246), 6.0)
$g.DrawEllipse($penTagW, $tx + 52, $ty + 80, $tw - 104, 98)
$penTagW.Dispose()
Draw-Txt $g "DANGER" "Bahnschrift" 64 ([System.Drawing.FontStyle]::Bold) (Col 255 255 255) ($tx + $tw * 0.5) ($ty + 131)
Draw-Txt $g "DO NOT OPERATE" "Bahnschrift" 44 ([System.Drawing.FontStyle]::Bold) (Col 202 26 22) ($tx + $tw * 0.5) ($ty + 236)
$penLine = New-Object System.Drawing.Pen((Col 40 44 50), 3.0)
$g.DrawLine($penLine, $tx + 28, $ty + 272, $tx + $tw - 28, $ty + 272)
$g.DrawLine($penLine, $tx + 28, $ty + 344, $tx + $tw - 28, $ty + 344)
$g.DrawLine($penLine, $tx + 28, $ty + 412, $tx + $tw - 28, $ty + 412)
$penLine.Dispose()
Draw-Txt $g "LOCKED OUT BY:" "Bahnschrift" 22 ([System.Drawing.FontStyle]::Bold) (Col 42 46 52) ($tx + 36) ($ty + 292) "Near" "Center"
Draw-Txt $g "C. MACLEOD" "Segoe Print" 32 ([System.Drawing.FontStyle]::Bold) (Col 24 58 136) ($tx + $tw * 0.5) ($ty + 324)
Draw-Txt $g "CIRCUIT: 500V DC BUS" "Consolas" 24 ([System.Drawing.FontStyle]::Bold) (Col 24 28 34) ($tx + $tw * 0.5) ($ty + 378)
Draw-Txt $g "MERIDIAN · FSP PMAD" "Bahnschrift" 26 ([System.Drawing.FontStyle]::Bold) (Col 186 28 24) ($tx + $tw * 0.5) ($ty + 456)
# Brass grommet ring near top
$penGrm = New-Object System.Drawing.Pen((Col 186 152 72), 10.0)
$g.DrawEllipse($penGrm, $tx + $tw * 0.5 - 18, $ty + 16, 36, 36)
$penGrm.Dispose()

# ===========================================================================
# PANEL I: INDUSTRIAL DIGITAL MULTIMETER FACEPLATE (FLUKE 87V STYLE)
# Region: x=[1040..1520], y=[1340..2024] (480 x 684)
# ===========================================================================
$fx = 1040; $fy = 1340; $fw = 480; $fh = 684
$brFlY = New-Object System.Drawing.SolidBrush((Col 232 174 22))
$g.FillRectangle($brFlY, $fx, $fy, $fw, $fh)
$brFlY.Dispose()
# Dark bezel around upper half
$brFlD = New-Object System.Drawing.SolidBrush((Col 32 36 42))
Fill-RoundRect $g $brFlD ($fx + 24) ($fy + 22) ($fw - 48) 320 14
$brFlD.Dispose()
# Brand header
Draw-Txt $g "FLUKE 87V  ·  INDUSTRIAL" "Bahnschrift" 25 ([System.Drawing.FontStyle]::Bold) (Col 238 182 32) ($fx + $fw * 0.5) ($fy + 48)
# Crisp backlit sage-LCD window
$brLcd = New-Object System.Drawing.SolidBrush((Col 166 186 154))
Fill-RoundRect $g $brLcd ($fx + 46) ($fy + 74) ($fw - 92) 156 8
$brLcd.Dispose()
$penLcd = New-Object System.Drawing.Pen((Col 20 24 26), 4.0)
Draw-RoundRect $g $penLcd ($fx + 46) ($fy + 74) ($fw - 92) 156 8
$penLcd.Dispose()
Draw-Txt $g "AUTO   DC   1.0 BAR OK" "Consolas" 18 ([System.Drawing.FontStyle]::Bold) (Col 26 38 28) ($fx + $fw * 0.5) ($fy + 98)
Draw-Txt $g "500.2" "Consolas" 86 ([System.Drawing.FontStyle]::Bold) (Col 18 28 22) ($fx + $fw * 0.5 - 26) ($fy + 162)
Draw-Txt $g "V" "Bahnschrift" 44 ([System.Drawing.FontStyle]::Bold) (Col 18 28 22) ($fx + $fw - 88) ($fy + 172)
Draw-Txt $g "CAT IV 600V / CAT III 1000V" "Bahnschrift" 15 ([System.Drawing.FontStyle]::Bold) (Col 196 202 208) ($fx + $fw * 0.5) ($fy + 246)
# Function buttons row
$btnLbls = @("HOLD", "MIN", "RANGE", "REL")
$brBtn = New-Object System.Drawing.SolidBrush((Col 62 68 76))
$brBtnY = New-Object System.Drawing.SolidBrush((Col 236 176 28))
for ($bi = 0; $bi -lt 4; $bi++) {
    $bx0 = $fx + 48 + $bi * 98
    Fill-RoundRect $g $(if ($bi -eq 0) { $brBtnY } else { $brBtn }) $bx0 ($fy + 266) 84 44 10
    Draw-Txt $g $btnLbls[$bi] "Bahnschrift" 18 ([System.Drawing.FontStyle]::Bold) $(if ($bi -eq 0) { Col 20 22 26 } else { Col 238 240 242 }) ($bx0 + 42) ($fy + 288)
}
$brBtn.Dispose(); $brBtnY.Dispose()

# Rotary dial legend ring
$rcx = $fx + $fw * 0.5; $rcy = $fy + 468.0
$brDialBg = New-Object System.Drawing.SolidBrush((Col 36 40 46))
$g.FillEllipse($brDialBg, [float]($rcx - 94), [float]($rcy - 94), 188, 188)
$brDialBg.Dispose()
$dialItems = @(
    @{ lbl = "OFF"; ang = -145 }, @{ lbl = "V~"; ang = -112 }, @{ lbl = "V="; ang = -78 }, @{ lbl = "mV"; ang = -44 },
    @{ lbl = "Ω"; ang = -10 }, @{ lbl = "mA"; ang = 26 }, @{ lbl = "A"; ang = 62 }
)
foreach ($di in $dialItems) {
    $ang = ([float]$di.ang) * [math]::PI / 180.0
    $lx = $rcx + [math]::Cos($ang) * 124.0
    $ly = $rcy + [math]::Sin($ang) * 116.0
    Draw-Txt $g $di.lbl "Bahnschrift" 24 ([System.Drawing.FontStyle]::Bold) (Col 20 22 26) ([float]$lx) ([float]$ly)
}
# Lower jack legend strip
$brJck = New-Object System.Drawing.SolidBrush((Col 28 32 38))
Fill-RoundRect $g $brJck ($fx + 32) ($fy + 586) ($fw - 64) 76 10
$brJck.Dispose()
Draw-Txt $g "10A FUSED        COM        V Ω" "Bahnschrift" 22 ([System.Drawing.FontStyle]::Bold) (Col 240 240 236) ($fx + $fw * 0.5) ($fy + 610)
Draw-Txt $g "1000V MAX  ·  TRUE RMS" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) (Col 236 172 34) ($fx + $fw * 0.5) ($fy + 642)

# ===========================================================================
# PANEL J: RUGGED UHF/VHF TRANSCEIVER FACEPLATE
# Region: x=[1544..2024], y=[1340..2024] (480 x 684)
# ===========================================================================
$rx = 1544; $ry = 1340; $rw = 480; $rh = 684
$brRad = New-Object System.Drawing.SolidBrush((Col 30 34 40))
$g.FillRectangle($brRad, $rx, $ry, $rw, $rh)
$brRad.Dispose()
# Top rugged speaker grille slits
$brSlit = New-Object System.Drawing.SolidBrush((Col 12 14 16))
for ($si = 0; $si -lt 7; $si++) {
    Fill-RoundRect $g $brSlit ($rx + 56) ($ry + 32 + $si * 22) ($rw - 112) 11 5
}
$brSlit.Dispose()
Draw-Txt $g "MERIDIAN  ·  UHF/VHF IP67" "Bahnschrift" 22 ([System.Drawing.FontStyle]::Bold) (Col 214 220 226) ($rx + $rw * 0.5) ($ry + 206)
# Amber-green tactical backlit LCD
$brRLcd = New-Object System.Drawing.SolidBrush((Col 148 122 58))
Fill-RoundRect $g $brRLcd ($rx + 52) ($ry + 234) ($rw - 104) 136 10
$brRLcd.Dispose()
$penRLcd = New-Object System.Drawing.Pen((Col 14 16 18), 5.0)
Draw-RoundRect $g $penRLcd ($rx + 52) ($ry + 234) ($rw - 104) 136 10
$penRLcd.Dispose()
Draw-Txt $g "CH-04  SCADA-NET" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) (Col 22 20 14) ($rx + $rw * 0.5) ($ry + 272)
Draw-Txt $g "446.200 MHz" "Consolas" 36 ([System.Drawing.FontStyle]::Bold) (Col 22 20 14) ($rx + $rw * 0.5) ($ry + 316)
Draw-Txt $g "TX 5W  ·  BAT 98%" "Consolas" 19 ([System.Drawing.FontStyle]::Bold) (Col 36 32 20) ($rx + $rw * 0.5) ($ry + 350)

# Rubberized keypad (3x4 + function keys)
$keys = @("1","2","3","4","5","6","7","8","9","*","0","#")
$brKey = New-Object System.Drawing.SolidBrush((Col 56 62 70))
for ($ki = 0; $ki -lt 12; $ki++) {
    $kr = [int][math]::Floor($ki / 3)
    $kc = $ki % 3
    $kx = $rx + 64 + $kc * 124
    $ky = $ry + 408 + $kr * 62
    Fill-RoundRect $g $brKey $kx $ky 102 46 8
    Draw-Txt $g $keys[$ki] "Bahnschrift" 26 ([System.Drawing.FontStyle]::Bold) (Col 236 240 244) ($kx + 51) ($ky + 23)
}
$brKey.Dispose()

$bmp.Save($OutPng, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
Write-Output "Saved GDI+ 2K Atlas: $OutPng"
'''


# ---------------------------------------------------------------------------
# NUMPY PROCEDURAL PBR SYNTHESIS HELPERS
# ---------------------------------------------------------------------------
def _load_img_rgba(path: str) -> np.ndarray:
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape((h, w, 4))


def _save_packed_png(arr: np.ndarray, path: str, colorspace: str = "sRGB") -> bpy.types.Image:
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


def _tile_noise(h: int, w: int, fy: int, fx: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((fy, fx), dtype=np.float32)
    ys = np.linspace(0, fy, h, endpoint=False)
    xs = np.linspace(0, fx, w, endpoint=False)
    y0 = np.floor(ys).astype(np.int32) % fy
    x0 = np.floor(xs).astype(np.int32) % fx
    y1 = (y0 + 1) % fy
    x1 = (x0 + 1) % fx
    uy = (ys - np.floor(ys))[:, None].astype(np.float32)
    ux = (xs - np.floor(xs))[None, :].astype(np.float32)
    uy = uy * uy * (3.0 - 2.0 * uy)
    ux = ux * ux * (3.0 - 2.0 * ux)
    v00 = grid[y0][:, x0]
    v10 = grid[y0][:, x1]
    v01 = grid[y1][:, x0]
    v11 = grid[y1][:, x1]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def _fbm(h: int, w: int, base_f: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.55
    norm = 0.0
    f = base_f
    for o in range(octaves):
        acc += amp * _tile_noise(h, w, f, f, seed + o * 37)
        norm += amp
        f *= 2
        amp *= 0.5
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1).astype(np.float32)


def _run_gdi_atlas(out_png: str) -> None:
    ps1_path = os.path.join(TEX_WORK_DIR, "_gen_cal_atlas.ps1")
    with open(ps1_path, "w", encoding="utf-8-sig") as fh:
        fh.write(GDI_PS1_SCRIPT)
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1_path, "-OutPng", out_png],
        check=True,
    )


# ---------------------------------------------------------------------------
# 6 SHARED PBR MATERIALS (PACKED INTO GLB!)
# ---------------------------------------------------------------------------
def build_pbr_suite() -> dict:
    tex = {}

    # -----------------------------------------------------------------------
    # 1. Mat_Cal_WallArt_2K (2048x2048 GDI+ Maritime Art, LOTO Board, Manuals,
    #    Wiring Printout, Saltire Patch, Danger Tag, Fluke Face, Radio Face)
    # -----------------------------------------------------------------------
    print("[PBR 1/6] Generating 2K Windows GDI+ WallArt/Graphic Atlas...")
    raw_atlas_png = os.path.join(TEX_WORK_DIR, "cal_wallart_gdi_raw.png")
    _run_gdi_atlas(raw_atlas_png)
    alb_art = _load_img_rgba(raw_atlas_png)[:, :, :3]

    # Subtle physical surface micro-grain + roughness/metallic variation per panel
    h_art, w_art = alb_art.shape[:2]
    grain = _fbm(512, 512, 16, 4, seed=201)
    grain = np.repeat(np.repeat(grain, 4, axis=0), 4, axis=1)

    ao_art = np.ones((h_art, w_art), dtype=np.float32)
    rgh_art = np.full((h_art, w_art), 0.58, dtype=np.float32) + (grain - 0.5) * 0.08
    met_art = np.zeros((h_art, w_art), dtype=np.float32)
    hmap_art = (grain - 0.5) * 0.14

    # Note: row 0 = bottom (GDI+ y=2047), row 2047 = top (GDI+ y=0)!
    # Panel A (North Sea Painting, GDI+ y=16..616 -> rows 1432..2032, x=16..1008): satin photo paper
    rgh_art[1432:2032, 16:1008] = 0.34 + (grain[1432:2032, 16:1008] - 0.5) * 0.05
    # Panel B (LOTO Board, GDI+ y=16..576 -> rows 1472..2032, x=1040..2032): satin anodized enamel
    rgh_art[1472:2032, 1040:2032] = 0.40 + (grain[1472:2032, 1040:2032] - 0.5) * 0.05
    met_art[1472:2032, 1040:2032] = 0.14
    # Panel E (Paper wiring printout, GDI+ y=600..1310 -> rows 738..1448, x=1040..2032): matte paper
    rgh_art[738:1448, 1040:2032] = 0.84 + (grain[738:1448, 1040:2032] - 0.5) * 0.06
    # Panel G (Saltire embroidered patch, GDI+ y=1520..1850 -> rows 198..528, x=16..512): woven embroidery relief!
    yy, xx = np.mgrid[198:528, 16:512]
    stitch = np.sin((xx * 1.15 + yy * 0.55) * 0.65) * 0.5 + 0.5
    rgh_art[198:528, 16:512] = 0.86
    hmap_art[198:528, 16:512] = stitch * 0.65
    # Panel I & J (Fluke LCD & Radio LCD): glossy glass over screen areas
    rgh_art[0:708, 1040:2032] = 0.36
    # Fluke LCD sub-box (GDI+ x=1086..1474, y=1414..1570 -> rows 478..634)
    rgh_art[478:634, 1086:1474] = 0.10
    # Radio LCD sub-box (GDI+ x=1596..1972, y=1574..1710 -> rows 338..474)
    rgh_art[338:474, 1596:1972] = 0.12

    # Slightly modulate albedo with ultra-subtle paper/paint grain so it looks tactile, never flat plastic
    alb_art = np.clip(alb_art * (0.97 + grain[:, :, None] * 0.06), 0.0, 1.0)
    orm_art = np.stack((ao_art, np.clip(rgh_art, 0.06, 0.96), np.clip(met_art, 0.0, 1.0)), axis=-1)
    nrm_art = _height_to_normal_gl(hmap_art, strength=2.2)

    tex["wallart"] = (
        _save_packed_png(alb_art, os.path.join(TEX_WORK_DIR, "mat_cal_wallart_alb.png"), "sRGB"),
        _save_packed_png(orm_art, os.path.join(TEX_WORK_DIR, "mat_cal_wallart_orm.png"), "Non-Color"),
        _save_packed_png(nrm_art, os.path.join(TEX_WORK_DIR, "mat_cal_wallart_nrm.png"), "Non-Color"),
    )
    del alb_art, orm_art, nrm_art, hmap_art, grain

    # -----------------------------------------------------------------------
    # 2. Mat_Cal_Hardware_2K (1024x1024 — 4-Quadrant Industrial Hardware Atlas)
    #    Q1 (TL, V:0.5..1.0, U:0.0..0.5): Scuffed Hammertone Heritage Green Thermos Enamel
    #    Q2 (TR, V:0.5..1.0, U:0.5..1.0): Anisotropic Brushed 316L Stainless Steel
    #    Q3 (BL, V:0.0..0.5, U:0.0..0.5): Left=Anodized Charcoal Frame, Right=Knurled Black Rubber
    #    Q4 (BR, V:0.0..0.5, U:0.5..1.0): Safety Yellow | Anodized/Rubber Red | Braided HV Orange Cable
    # -----------------------------------------------------------------------
    print("[PBR 2/6] Synthesizing Hardware Atlas (Hammertone Green, Brushed Steel, Rubber, Braided HV Orange)...")
    sz = 1024
    half = sz // 2
    alb_hw = np.zeros((sz, sz, 3), dtype=np.float32)
    ao_hw = np.ones((sz, sz), dtype=np.float32)
    rgh_hw = np.full((sz, sz), 0.45, dtype=np.float32)
    met_hw = np.zeros((sz, sz), dtype=np.float32)
    h_hw = np.zeros((sz, sz), dtype=np.float32)

    # Q1 (rows 512..1024, cols 0..512): Stanley Hammertone Heritage Green + realistic scuffed steel wear!
    ham = _fbm(half, half, 28, 4, seed=301)
    dimple = _tile_noise(half, half, 48, 48, seed=302)
    scuff_n = _fbm(half, half, 8, 4, seed=303)
    scuff_mask = np.clip((scuff_n - 0.72) * 7.5, 0.0, 1.0)
    # Also wear band along very bottom/top edges of thermos texture
    yy_q1 = np.linspace(0.0, 1.0, half, dtype=np.float32)[:, None]
    edge_wear = np.clip((np.abs(yy_q1 - 0.5) - 0.40) * 6.0, 0.0, 1.0) * np.clip((scuff_n - 0.48) * 3.0, 0.0, 1.0)
    wear = np.clip(scuff_mask + edge_wear * 0.65, 0.0, 1.0)
    green_base = np.array([0.115, 0.255, 0.175], dtype=np.float32)[None, None, :] * (0.88 + ham[:, :, None] * 0.24)
    steel_bare = np.array([0.66, 0.69, 0.72], dtype=np.float32)[None, None, :]
    alb_hw[half:, :half] = green_base * (1.0 - wear[:, :, None]) + steel_bare * wear[:, :, None]
    rgh_hw[half:, :half] = (0.35 + (dimple - 0.5) * 0.10) * (1.0 - wear) + 0.26 * wear
    met_hw[half:, :half] = 0.22 * (1.0 - wear) + 0.88 * wear
    h_hw[half:, :half] = dimple * 0.38 * (1.0 - wear) - wear * 0.15

    # Q2 (rows 512..1024, cols 512..1024): Brushed 316L Stainless Steel
    streak = _tile_noise(half, half, 12, 180, seed=304)
    streak2 = _tile_noise(half, half, 6, 96, seed=305)
    brush = streak * 0.6 + streak2 * 0.4
    alb_hw[half:, half:] = np.array([0.74, 0.76, 0.79], dtype=np.float32)[None, None, :] * (0.90 + brush[:, :, None] * 0.18)
    rgh_hw[half:, half:] = 0.22 + (brush - 0.5) * 0.10
    met_hw[half:, half:] = 0.93
    h_hw[half:, half:] = brush * 0.22

    # Q3 (rows 0..512, cols 0..512): Left half = Anodized Matte Charcoal Frame; Right half = Knurled Black TPU Rubber
    q3_n = _fbm(half, half, 20, 3, seed=306)
    # Left sub-zone (cols 0..256): matte anodized aluminum
    alb_hw[:half, :256] = np.array([0.105, 0.115, 0.132], dtype=np.float32)[None, None, :] * (0.90 + q3_n[:, :256, None] * 0.20)
    rgh_hw[:half, :256] = 0.36 + (q3_n[:, :256] - 0.5) * 0.08
    met_hw[:half, :256] = 0.62
    h_hw[:half, :256] = q3_n[:, :256] * 0.12
    # Right sub-zone (cols 256..512): knurled dark industrial rubber/polymer
    ky, kx = np.mgrid[0:half, 0:256]
    knurl = (np.sin((kx + ky) * 0.42) * np.sin((kx - ky) * 0.42)) * 0.5 + 0.5
    alb_hw[:half, 256:half] = np.array([0.075, 0.080, 0.088], dtype=np.float32)[None, None, :] * (0.90 + knurl[:, :, None] * 0.18)
    rgh_hw[:half, 256:half] = 0.72 + (1.0 - knurl) * 0.12
    met_hw[:half, 256:half] = 0.04
    h_hw[:half, 256:half] = knurl * 0.45

    # Q4 (rows 0..512, cols 512..1024): 3 vertical strips!
    #   Strip A (cols 512..682): Fluke Safety Yellow ABS (#E6A612)
    #   Strip B (cols 682..852): Top=Anodized LOTO Red Padlock, Bottom=Matte Signal Red Probe/Grip
    #   Strip C (cols 852..1024): Braided Safety-Orange Shielded HV Cable!
    n_q4 = _fbm(half, half, 18, 3, seed=307)
    # Strip A: Fluke Safety Yellow
    alb_hw[:half, 512:682] = np.array([0.88, 0.62, 0.06], dtype=np.float32)[None, None, :] * (0.94 + n_q4[:, :170, None] * 0.10)
    rgh_hw[:half, 512:682] = 0.34
    met_hw[:half, 512:682] = 0.03
    h_hw[:half, 512:682] = n_q4[:, :170] * 0.08
    # Strip B: Signal Red (top half = anodized aluminum padlock, bottom half = rubberized probe/VDE grip)
    alb_hw[:half, 682:852] = np.array([0.74, 0.10, 0.09], dtype=np.float32)[None, None, :] * (0.93 + n_q4[:, 170:340, None] * 0.12)
    rgh_hw[256:half, 682:852] = 0.28
    met_hw[256:half, 682:852] = 0.72  # Anodized aluminum LOTO padlock!
    rgh_hw[:256, 682:852] = 0.56
    met_hw[:256, 682:852] = 0.03      # Molded red probe & VDE handle grip!
    h_hw[:half, 682:852] = n_q4[:, 170:340] * 0.10
    # Strip C: Braided Safety-Orange Shielded HV Test Cable!
    cy_b, cx_b = np.mgrid[0:half, 0:172]
    b1 = np.sin((cx_b * 0.45 + cy_b * 0.45)) * 0.5 + 0.5
    b2 = np.sin((cx_b * 0.45 - cy_b * 0.45)) * 0.5 + 0.5
    braid = np.maximum(b1, b2)
    alb_hw[:half, 852:1024] = np.array([0.90, 0.33, 0.06], dtype=np.float32)[None, None, :] * (0.76 + braid[:, :, None] * 0.32)
    rgh_hw[:half, 852:1024] = 0.52 + (1.0 - braid) * 0.22
    met_hw[:half, 852:1024] = 0.06
    h_hw[:half, 852:1024] = braid * 0.72

    orm_hw = np.stack((ao_hw, np.clip(rgh_hw, 0.08, 0.96), np.clip(met_hw, 0.0, 1.0)), axis=-1)
    nrm_hw = _height_to_normal_gl(h_hw, strength=2.6)
    tex["hardware"] = (
        _save_packed_png(alb_hw, os.path.join(TEX_WORK_DIR, "mat_cal_hardware_alb.png"), "sRGB"),
        _save_packed_png(orm_hw, os.path.join(TEX_WORK_DIR, "mat_cal_hardware_orm.png"), "Non-Color"),
        _save_packed_png(nrm_hw, os.path.join(TEX_WORK_DIR, "mat_cal_hardware_nrm.png"), "Non-Color"),
    )
    del alb_hw, orm_hw, nrm_hw, h_hw

    # -----------------------------------------------------------------------
    # 3. Mat_Cal_TartanWool_2K (2048x2048 — Authentic Scottish MacLeod
    #    Green-Navy-Gold 2x2 Diagonal Twill Woven Tartan Wool + Fringe!)
    # -----------------------------------------------------------------------
    print("[PBR 3/6] Weaving 2K Scottish MacLeod Green-Navy-Gold Twill Tartan Wool...")
    ts = 1024  # 1024 with crisp 2x2 twill threads (super sharp on 0.38 m blanket -> ~0.37 mm per pixel!)
    # Symmetric tartan sett pattern (period = 256 px -> 4 repeats across blanket texture)
    period = 256
    col_green = np.array([0.075, 0.235, 0.145], dtype=np.float32)   # Deep Highland Pine Green
    col_navy  = np.array([0.065, 0.120, 0.215], dtype=np.float32)   # North Sea Navy
    col_black = np.array([0.055, 0.065, 0.080], dtype=np.float32)   # Charcoal Black Check
    col_gold  = np.array([0.840, 0.620, 0.125], dtype=np.float32)   # Clan MacLeod Scottish Gold!
    col_red   = np.array([0.560, 0.120, 0.105], dtype=np.float32)   # Fine Highland Crimson Overcheck

    sett = np.zeros((period, 3), dtype=np.float32)
    for i in range(period):
        # Mirror symmetrically around half-period (128)
        d = i if i < 128 else (255 - i)
        if d < 5:
            sett[i] = col_gold
        elif d < 12:
            sett[i] = col_black
        elif d < 16:
            sett[i] = col_gold
        elif d < 52:
            sett[i] = col_green
        elif d < 57:
            sett[i] = col_black
        elif d < 61:
            sett[i] = col_red
        elif d < 66:
            sett[i] = col_black
        elif d < 104:
            sett[i] = col_navy
        elif d < 114:
            sett[i] = col_black
        elif d < 121:
            sett[i] = col_gold
        else:
            sett[i] = col_black

    idx_x = np.arange(ts) % period
    idx_y = np.arange(ts) % period
    warp = sett[idx_x][None, :, :]  # vertical threads
    weft = sett[idx_y][:, None, :]  # horizontal threads

    # Authentic 2x2 diagonal twill weave: 2 over, 2 under, shifted by 1 per row!
    yy_t, xx_t = np.mgrid[0:ts, 0:ts]
    twill_phase = (xx_t + yy_t) % 4
    is_warp = (twill_phase < 2).astype(np.float32)[:, :, None]
    # Soft thread cross-section shading
    warp_shade = 0.86 + 0.14 * np.sin((xx_t % 2) * math.pi + 0.8)
    weft_shade = 0.86 + 0.14 * np.sin((yy_t % 2) * math.pi + 0.8)
    wool_fuzz = _fbm(ts, ts, 48, 3, seed=401)
    alb_t = (warp * warp_shade[:, :, None] * is_warp + weft * weft_shade[:, :, None] * (1.0 - is_warp))
    alb_t = np.clip(alb_t * (0.90 + wool_fuzz[:, :, None] * 0.22), 0.0, 1.0)

    # Fine diagonal twill + fuzz height map for tactile woven wool normal!
    h_t = is_warp[:, :, 0] * 0.55 + (1.0 - is_warp[:, :, 0]) * 0.25 + wool_fuzz * 0.30
    ao_t = 0.88 + 0.12 * h_t
    rgh_t = np.clip(0.88 + (wool_fuzz - 0.5) * 0.10, 0.78, 0.97)
    met_t = np.zeros((ts, ts), dtype=np.float32)

    orm_t = np.stack((ao_t, rgh_t, met_t), axis=-1)
    nrm_t = _height_to_normal_gl(h_t, strength=2.4)
    tex["tartan"] = (
        _save_packed_png(alb_t, os.path.join(TEX_WORK_DIR, "mat_cal_tartan_alb.png"), "sRGB"),
        _save_packed_png(orm_t, os.path.join(TEX_WORK_DIR, "mat_cal_tartan_orm.png"), "Non-Color"),
        _save_packed_png(nrm_t, os.path.join(TEX_WORK_DIR, "mat_cal_tartan_nrm.png"), "Non-Color"),
    )
    del alb_t, orm_t, nrm_t, h_t, wool_fuzz

    # -----------------------------------------------------------------------
    # 4. Mat_Cal_Textiles_1K (1024x1024 — High-Vis Surveyor Cap Ripstop +
    #    Reflective Band + Waxed Canvas Tool Roll + Cream Manual Page Edges)
    # -----------------------------------------------------------------------
    print("[PBR 4/6] Synthesizing Textiles Atlas (High-Vis Cap, Reflective Band, Waxed Canvas, Paper Edges)...")
    alb_tx = np.zeros((sz, sz, 3), dtype=np.float32)
    ao_tx = np.ones((sz, sz), dtype=np.float32)
    rgh_tx = np.full((sz, sz), 0.82, dtype=np.float32)
    met_tx = np.zeros((sz, sz), dtype=np.float32)
    h_tx = np.zeros((sz, sz), dtype=np.float32)

    ty_m, tx_m = np.mgrid[0:half, 0:half]
    ripstop = ((tx_m % 12 == 0) | (ty_m % 12 == 0)).astype(np.float32) * 0.35 + (np.sin(tx_m * 0.8) * np.sin(ty_m * 0.8)) * 0.15
    n_tx = _fbm(half, half, 24, 3, seed=501)

    # TL (rows 512..1024, cols 0..512): High-Vis Fluorescent Lime-Yellow Surveyor Ripstop
    alb_tx[half:, :half] = np.array([0.82, 0.86, 0.14], dtype=np.float32)[None, None, :] * (0.92 + n_tx[:, :, None] * 0.12 - ripstop[:, :, None] * 0.06)
    rgh_tx[half:, :half] = 0.78
    h_tx[half:, :half] = ripstop * 0.45

    # BL (rows 0..512, cols 0..512): Top=Reflective 3M Silver Trim Band; Bottom=Navy Cap Visor Fabric
    alb_tx[256:half, :half] = np.array([0.80, 0.83, 0.86], dtype=np.float32)[None, None, :] * (0.94 + n_tx[256:, :, None] * 0.10)
    rgh_tx[256:half, :half] = 0.24
    met_tx[256:half, :half] = 0.78  # Retroreflective silver surveyor stripe!
    h_tx[256:half, :half] = ripstop[256:, :] * 0.20

    alb_tx[:256, :half] = np.array([0.10, 0.14, 0.21], dtype=np.float32)[None, None, :] * (0.90 + n_tx[:256, :, None] * 0.16)
    rgh_tx[:256, :half] = 0.84
    h_tx[:256, :half] = ripstop[:256, :] * 0.42

    # TR (rows 512..1024, cols 512..1024): Rugged Olive-Khaki Waxed Duck Canvas (Tool Roll)
    canv = (np.sin(tx_m * 0.65) * 0.5 + np.sin(ty_m * 0.65) * 0.5) * 0.5 + 0.5
    alb_tx[half:, half:] = np.array([0.27, 0.26, 0.20], dtype=np.float32)[None, None, :] * (0.86 + n_tx[:, :, None] * 0.20 + canv[:, :, None] * 0.08)
    rgh_tx[half:, half:] = 0.86
    h_tx[half:, half:] = canv * 0.55 + n_tx * 0.25

    # BR (rows 0..512, cols 512..1024): Stacked Cream Technical Manual Paper Edge Block
    lines_y = (np.sin(ty_m * 1.45) * 0.5 + 0.5) * 0.6 + (np.sin(ty_m * 0.37) * 0.5 + 0.5) * 0.4
    alb_tx[:half, half:] = np.array([0.88, 0.85, 0.78], dtype=np.float32)[None, None, :] * (0.88 + lines_y[:, :, None] * 0.14)
    rgh_tx[:half, half:] = 0.88
    h_tx[:half, half:] = lines_y * 0.45

    orm_tx = np.stack((ao_tx, np.clip(rgh_tx, 0.12, 0.96), np.clip(met_tx, 0.0, 1.0)), axis=-1)
    nrm_tx = _height_to_normal_gl(h_tx, strength=2.2)
    tex["textiles"] = (
        _save_packed_png(alb_tx, os.path.join(TEX_WORK_DIR, "mat_cal_textiles_alb.png"), "sRGB"),
        _save_packed_png(orm_tx, os.path.join(TEX_WORK_DIR, "mat_cal_textiles_orm.png"), "Non-Color"),
        _save_packed_png(nrm_tx, os.path.join(TEX_WORK_DIR, "mat_cal_textiles_nrm.png"), "Non-Color"),
    )
    del alb_tx, orm_tx, nrm_tx, h_tx

    # -----------------------------------------------------------------------
    # 5. Mat_Cal_BasaltRock_1K (512x512 — Dark Arcadia Vesicular Basalt Cobble)
    # -----------------------------------------------------------------------
    print("[PBR 5/6] Synthesizing Arcadia Planitia Vesicular Basalt Rock PBR...")
    bs = 512
    n_rock = _fbm(bs, bs, 10, 5, seed=601)
    # Procedural volcanic gas vesicles (circular pitted pores!)
    rng_b = np.random.default_rng(602)
    vesicles = np.zeros((bs, bs), dtype=np.float32)
    yy_b, xx_b = np.mgrid[0:bs, 0:bs]
    for _ in range(180):
        vx = rng_b.uniform(0, bs)
        vy = rng_b.uniform(0, bs)
        vr = rng_b.uniform(2.5, 11.0)
        # Toroidal distance for seamless wrapping
        dx = np.minimum(np.abs(xx_b - vx), bs - np.abs(xx_b - vx))
        dy = np.minimum(np.abs(yy_b - vy), bs - np.abs(yy_b - vy))
        d2 = (dx * dx + dy * dy) / (vr * vr)
        pit = np.clip(1.0 - d2, 0.0, 1.0) ** 1.6
        vesicles = np.maximum(vesicles, pit)

    h_rock = np.clip(n_rock * 0.72 - vesicles * 0.58 + 0.25, 0.0, 1.0)
    dark_basalt = np.array([0.115, 0.112, 0.120], dtype=np.float32)[None, None, :] * (0.75 + n_rock[:, :, None] * 0.50)
    mars_dust = np.array([0.46, 0.24, 0.14], dtype=np.float32)[None, None, :]
    dust_mask = np.clip(vesicles * 0.65 + np.clip(0.45 - n_rock, 0.0, 1.0) * 0.55, 0.0, 0.58)
    alb_rock = dark_basalt * (1.0 - dust_mask[:, :, None]) + mars_dust * dust_mask[:, :, None]
    ao_rock = np.clip(1.0 - vesicles * 0.55, 0.35, 1.0)
    rgh_rock = np.clip(0.76 + dust_mask * 0.20 - (n_rock - 0.5) * 0.18, 0.52, 0.96)
    met_rock = np.full((bs, bs), 0.04, dtype=np.float32)

    orm_rock = np.stack((ao_rock, rgh_rock, met_rock), axis=-1)
    nrm_rock = _height_to_normal_gl(h_rock, strength=4.2)
    tex["basalt"] = (
        _save_packed_png(alb_rock, os.path.join(TEX_WORK_DIR, "mat_cal_basalt_alb.png"), "sRGB"),
        _save_packed_png(orm_rock, os.path.join(TEX_WORK_DIR, "mat_cal_basalt_orm.png"), "Non-Color"),
        _save_packed_png(nrm_rock, os.path.join(TEX_WORK_DIR, "mat_cal_basalt_nrm.png"), "Non-Color"),
    )
    del alb_rock, orm_rock, nrm_rock, h_rock, vesicles

    # -----------------------------------------------------------------------
    # 6. Mat_Cal_Indicators_Emissive (128x64 — Tiny Charger LEDs, ZERO shadow lights!)
    #    Left: Soft Green READY LED, Right: Warm Amber TX/CHARGE LED
    # -----------------------------------------------------------------------
    print("[PBR 6/6] Synthesizing Micro-LED Indicator Strip...")
    led_arr = np.zeros((64, 128, 3), dtype=np.float32)
    led_arr[:, :64] = np.array([0.18, 0.92, 0.36], dtype=np.float32)
    led_arr[:, 64:] = np.array([0.98, 0.62, 0.16], dtype=np.float32)
    tex["led"] = _save_packed_png(led_arr, os.path.join(TEX_WORK_DIR, "mat_cal_led.png"), "sRGB")

    return tex


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex: dict) -> list[bpy.types.Material]:
    ao_tree = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, key: str, normal_str: float = 1.0, double_sided: bool = False) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (600, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        img_alb, img_orm, img_nrm = tex[key]
        n_alb = nt.nodes.new("ShaderNodeTexImage")
        n_alb.image = img_alb
        n_alb.location = (-360, 260)
        nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

        n_orm = nt.nodes.new("ShaderNodeTexImage")
        n_orm.image = img_orm
        n_orm.location = (-360, 0)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-60, 0)
        nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        ao = nt.nodes.new("ShaderNodeGroup")
        ao.node_tree = ao_tree
        ao.location = (260, -260)
        nt.links.new(sep.outputs["Red"], ao.inputs["Occlusion"])

        n_nrm = nt.nodes.new("ShaderNodeTexImage")
        n_nrm.image = img_nrm
        n_nrm.location = (-360, -280)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nmap.location = (-40, -280)
        nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    mat_led = bpy.data.materials.new(name="Mat_Cal_Indicators_Emissive")
    mat_led.use_nodes = True
    nt_l = mat_led.node_tree
    nt_l.nodes.clear()
    out_l = nt_l.nodes.new("ShaderNodeOutputMaterial")
    bsdf_l = nt_l.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_l.inputs["Roughness"].default_value = 0.20
    bsdf_l.inputs["Metallic"].default_value = 0.05
    bsdf_l.inputs["Emission Strength"].default_value = 1.8
    nt_l.links.new(bsdf_l.outputs["BSDF"], out_l.inputs["Surface"])
    n_led = nt_l.nodes.new("ShaderNodeTexImage")
    n_led.image = tex["led"]
    n_led.interpolation = "Closest"
    nt_l.links.new(n_led.outputs["Color"], bsdf_l.inputs["Base Color"])
    nt_l.links.new(n_led.outputs["Color"], bsdf_l.inputs["Emission Color"])

    return [
        make_pbr("Mat_Cal_WallArt_2K", "wallart", normal_str=0.85, double_sided=False),     # 0
        make_pbr("Mat_Cal_Hardware_2K", "hardware", normal_str=1.05, double_sided=False),   # 1
        make_pbr("Mat_Cal_TartanWool_2K", "tartan", normal_str=1.15, double_sided=False),   # 2
        make_pbr("Mat_Cal_Textiles_1K", "textiles", normal_str=1.00, double_sided=True),    # 3
        make_pbr("Mat_Cal_BasaltRock_1K", "basalt", normal_str=1.30, double_sided=False),   # 4
        mat_led,                                                                             # 5
    ]


# Material indices
M_ART = 0
M_HW = 1
M_TARTAN = 2
M_TEX = 3
M_BASALT = 4
M_LED = 5

# Clean UV atlas constants
UV_ART_RIG      = uv_px(16, 16, 1008, 616)
UV_ART_LOTO     = uv_px(1040, 16, 2032, 576)
UV_ART_MAN1     = uv_px(16, 640, 512, 1310)
UV_ART_MAN2     = uv_px(528, 640, 1024, 1310)
UV_ART_PRINTOUT = uv_px(1040, 600, 2032, 1310)
UV_ART_SPINE1   = uv_px(16, 1330, 1024, 1404)
UV_ART_SPINE2   = uv_px(16, 1414, 1024, 1488)
UV_ART_SALTIRE  = uv_px(16, 1520, 512, 1850)
UV_ART_TAG      = uv_px(540, 1520, 980, 2024)
UV_ART_FLUKE    = uv_px(1040, 1340, 1520, 2024)
UV_ART_RADIO    = uv_px(1544, 1340, 2024, 2024)

UV_HW_GREEN     = (0.04, 0.54, 0.46, 0.96)
UV_HW_STEEL     = (0.54, 0.54, 0.96, 0.96)
UV_HW_ANODIZED  = (0.03, 0.04, 0.22, 0.46)
UV_HW_RUBBER    = (0.28, 0.04, 0.47, 0.46)
UV_HW_YELLOW    = (0.52, 0.04, 0.65, 0.46)
UV_HW_RED_METAL = (0.68, 0.28, 0.81, 0.46)
UV_HW_RED_RUB   = (0.68, 0.04, 0.81, 0.22)
UV_HW_ORANGE    = (0.85, 0.04, 0.98, 0.46)

UV_TEX_HIVIS    = (0.04, 0.54, 0.46, 0.96)
UV_TEX_REFLECT  = (0.04, 0.28, 0.46, 0.46)
UV_TEX_NAVY     = (0.04, 0.04, 0.46, 0.22)
UV_TEX_CANVAS   = (0.54, 0.54, 0.96, 0.96)
UV_TEX_PAGES    = (0.54, 0.04, 0.96, 0.46)

UV_TARTAN_FULL  = (0.0, 0.0, 1.0, 1.0)
UV_BASALT_FULL  = (0.0, 0.0, 1.0, 1.0)
UV_LED_GREEN    = (0.12, 0.15, 0.38, 0.85)
UV_LED_AMBER    = (0.62, 0.15, 0.88, 0.85)


# ---------------------------------------------------------------------------
# BMESH GEOMETRY PRIMITIVES (ALL IN GODOT COORDS, AUTO-UV, CLEAN SMOOTHING)
# ---------------------------------------------------------------------------
def _assign_box_uv(bm: bmesh.types.BMesh, faces: list, uv_rect: tuple[float, float, float, float], tile: float = 1.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    if not faces:
        return
    pts = [v.co for f in faces for v in f.verts]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    sx = max(max_x - min_x, 1e-5)
    sy = max(max_y - min_y, 1e-5)
    sz = max(max_z - min_z, 1e-5)
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                tu = (c.x - min_x) / sx
                tv = (c.y - min_y) / sy
            elif ax >= ay:
                tu = (c.y - min_y) / sy
                tv = (c.z - min_z) / sz
            else:
                tu = (c.x - min_x) / sx
                tv = (c.z - min_z) / sz
            if tile != 1.0:
                tu = (tu * tile) % 1.0
                tv = (tv * tile) % 1.0
            lp[uv_layer].uv = (u0 + tu * du, v0 + tv * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
    bevel_segs: int = 1,
    smooth: bool = False,
) -> list:
    prev_verts = set(bm.verts)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    # Scale in Blender space (sx, sz, sy)
    bmesh.ops.scale(bm, vec=Vector((size[0], size[2], size[1])), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=min(bevel, min(size) * 0.42),
            offset_type="OFFSET",
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        verts = [v for v in bm.verts if v not in prev_verts]
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    _assign_box_uv(bm, faces, uv_rect)
    xform = gmat_trs(center, rot_deg)
    bmesh.ops.transform(bm, matrix=xform, verts=verts)
    return faces


def add_uv_quad(
    bm: bmesh.types.BMesh,
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    xform: Matrix | None = None,
    preserve_normals: list | None = None,
) -> bmesh.types.BMFace:
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    pts = [gvec(*p_bl), gvec(*p_br), gvec(*p_tr), gvec(*p_tl)]
    if xform is not None:
        pts = [xform @ p for p in pts]
    # Intended outward normal from (BL -> BR) x (BL -> TR)
    intended_n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if intended_n.length > 1e-8:
        intended_n.normalize()
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = False
    f.normal_update()
    if intended_n.length > 0.5 and f.normal.dot(intended_n) < 0.0:
        f.normal_flip()
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    if preserve_normals is not None:
        preserve_normals.append((f, intended_n))
    return f


def add_lathe_y(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    cap_bottom: bool = True,
    cap_top: bool = True,
    smooth: bool = True,
) -> list:
    """Create a lathed solid around Godot +Y axis from [(radius, y), ...]."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    xform = gmat_trs(pos, rot_deg)
    rings = []
    n_rings = len(profile_ry)
    for ri, (r, y) in enumerate(profile_ry):
        ring = []
        for si in range(segs):
            ang = (si / segs) * math.tau
            gx = math.cos(ang) * r
            gz = math.sin(ang) * r
            ring.append(bm.verts.new(xform @ gvec(gx, y, gz)))
        rings.append(ring)

    faces = []
    for ri in range(n_rings - 1):
        tv0 = ri / max(n_rings - 1, 1)
        tv1 = (ri + 1) / max(n_rings - 1, 1)
        for si in range(segs):
            sn = (si + 1) % segs
            tu0 = si / segs
            tu1 = (si + 1) / segs
            # Winding so normal faces outward in Blender space
            v_a = rings[ri][si]
            v_b = rings[ri][sn]
            v_c = rings[ri + 1][sn]
            v_d = rings[ri + 1][si]
            f = bm.faces.new([v_a, v_d, v_c, v_b])
            f.material_index = mat_idx
            f.smooth = smooth
            uvs = [
                (u0 + tu0 * du, v0 + tv0 * dv),
                (u0 + tu0 * du, v0 + tv1 * dv),
                (u0 + tu1 * du, v0 + tv1 * dv),
                (u0 + tu1 * du, v0 + tv0 * dv),
            ]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
            faces.append(f)

    if cap_bottom and profile_ry[0][0] > 1e-5:
        fc = bm.faces.new(rings[0])
        fc.material_index = mat_idx
        fc.smooth = False
        for lp in fc.loops:
            lp[uv_layer].uv = ((u0 + u1) * 0.5, v0 + 0.05 * dv)
        faces.append(fc)
    if cap_top and profile_ry[-1][0] > 1e-5:
        fc = bm.faces.new(list(reversed(rings[-1])))
        fc.material_index = mat_idx
        fc.smooth = False
        for lp in fc.loops:
            lp[uv_layer].uv = ((u0 + u1) * 0.5, v1 - 0.05 * dv)
        faces.append(fc)
    return faces


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap: bool = True,
) -> list:
    v0 = gvec(*p0)
    v1 = gvec(*p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-6:
        return []
    z_axis = dv.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    ring0, ring1 = [], []
    for si in range(segs):
        ang = (si / segs) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        d_vec = x_axis * ca + y_axis * sa
        ring0.append(bm.verts.new(v0 + d_vec * r0))
        ring1.append(bm.verts.new(v1 + d_vec * r1))

    uv_layer = bm.loops.layers.uv.verify()
    u0, v_0, u1, v_1 = uv_rect
    du, dvv = u1 - u0, v_1 - v_0
    faces = []
    for si in range(segs):
        sn = (si + 1) % segs
        f = bm.faces.new([ring0[si], ring0[sn], ring1[sn], ring1[si]])
        f.material_index = mat_idx
        f.smooth = True
        tu0, tu1 = si / segs, (si + 1) / segs
        for lp, uv in zip(f.loops, [(u0 + tu0 * du, v_0), (u0 + tu1 * du, v_0), (u0 + tu1 * du, v_1), (u0 + tu0 * du, v_1)]):
            lp[uv_layer].uv = uv
        faces.append(f)
    if cap:
        f0 = bm.faces.new(list(reversed(ring0)))
        f1 = bm.faces.new(ring1)
        for fc in (f0, f1):
            fc.material_index = mat_idx
            fc.smooth = False
            for lp in fc.loops:
                lp[uv_layer].uv = ((u0 + u1) * 0.5, (v_0 + v_1) * 0.5)
            faces.append(fc)
    return faces


def add_tube_along(
    bm: bmesh.types.BMesh,
    pts_godot: list[tuple[float, float, float]],
    radius: float,
    radial_segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    closed: bool = False,
    cap_ends: bool = True,
) -> list:
    """Sweep a smooth parallel-transport circular tube along a 3D polyline in Godot space."""
    pts = [gvec(*p) for p in pts_godot]
    n = len(pts)
    if n < 2:
        return []
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    # Parallel-transport frames so tubes never twist/pinch!
    tangents = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tangents.append(t.normalized() if t.length > 1e-7 else Vector((0, 0, 1)))

    ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.92 else Vector((1, 0, 0))
    normal = tangents[0].cross(ref).normalized()
    binorm = tangents[0].cross(normal).normalized()

    rings = []
    for i in range(n):
        t = tangents[i]
        if i > 0:
            # Project previous normal perpendicular to new tangent
            normal = normal - t * normal.dot(t)
            if normal.length < 1e-6:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                normal = t.cross(ref)
            normal.normalize()
            binorm = t.cross(normal).normalized()
        ring = []
        for s in range(radial_segs):
            ang = (s / radial_segs) * math.tau
            off = (normal * math.cos(ang) + binorm * math.sin(ang)) * radius
            ring.append(bm.verts.new(pts[i] + off))
        rings.append(ring)

    faces = []
    seg_count = n if closed else (n - 1)
    for i in range(seg_count):
        inext = (i + 1) % n
        tv0 = i / max(seg_count, 1)
        tv1 = (i + 1) / max(seg_count, 1)
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            tu0, tu1 = s / radial_segs, (s + 1) / radial_segs
            f = bm.faces.new([rings[i][s], rings[i][sn], rings[inext][sn], rings[inext][s]])
            f.material_index = mat_idx
            f.smooth = True
            for lp, uv in zip(
                f.loops,
                [(u0 + tu0 * du, v0 + tv0 * dv), (u0 + tu1 * du, v0 + tv0 * dv), (u0 + tu1 * du, v0 + tv1 * dv), (u0 + tu0 * du, v0 + tv1 * dv)],
            ):
                lp[uv_layer].uv = uv
            faces.append(f)

    if not closed and cap_ends:
        for fc in (bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])):
            fc.material_index = mat_idx
            fc.smooth = False
            for lp in fc.loops:
                lp[uv_layer].uv = ((u0 + u1) * 0.5, (v0 + v1) * 0.5)
            faces.append(fc)
    return faces


def finalize_prop(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    ensure_y_min_zero: bool = False,
    preserve_normals: list | None = None,
) -> bpy.types.Object:
    # Only recalculate normals on closed solid faces; NEVER let recalc flip open graphic quads!
    preserved_set = {f for f, _ in preserve_normals} if preserve_normals else set()
    solid_faces = [f for f in bm.faces if f not in preserved_set]
    if solid_faces:
        bmesh.ops.recalc_face_normals(bm, faces=solid_faces)
    if preserve_normals:
        for f, intended_n in preserve_normals:
            if f.is_valid and intended_n.length > 0.5:
                f.normal_update()
                if f.normal.dot(intended_n) < 0.0:
                    f.normal_flip()
    if ensure_y_min_zero:
        # In Blender coords, Godot Y == Blender Z! Shift so min(v.co.z) == 0.0000 exactly!
        min_z = min(v.co.z for v in bm.verts)
        if abs(min_z) > 1e-6:
            bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, -min_z)), verts=bm.verts)
    # Triangulate cleanly before mesh conversion so glTF exports crisp MikkTSpace tangents for all normal maps!
    bmesh.ops.triangulate(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for m in mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    return obj


# ---------------------------------------------------------------------------
# HERO PROP 1: WallArt_South_NorthSeaRig (0.78 x 0.48 m, z=0.0 backplane facing +Z)
# ---------------------------------------------------------------------------
def build_wallart_south_north_sea_rig(mats: list[bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    pn: list = []
    W, H = 0.78, 0.48
    frame_w = 0.032
    frame_d = 0.026

    # Recessed dark backing board (backplane strictly at z = 0.000!)
    add_box(bm, (0.0, 0.0, 0.004), (W - 0.008, H - 0.008, 0.008), M_HW, UV_HW_ANODIZED)

    # 4 Beveled matte anodized aluminum frame rails (z in [0.000, 0.026])
    # Top & Bottom horizontal rails
    add_box(bm, (0.0, +H * 0.5 - frame_w * 0.5, frame_d * 0.5), (W, frame_w, frame_d), M_HW, UV_HW_ANODIZED, bevel=0.0035, bevel_segs=2)
    add_box(bm, (0.0, -H * 0.5 + frame_w * 0.5, frame_d * 0.5), (W, frame_w, frame_d), M_HW, UV_HW_ANODIZED, bevel=0.0035, bevel_segs=2)
    # Left & Right vertical rails
    inner_h = H - 2.0 * frame_w
    add_box(bm, (-W * 0.5 + frame_w * 0.5, 0.0, frame_d * 0.5), (frame_w, inner_h + 0.002, frame_d), M_HW, UV_HW_ANODIZED, bevel=0.0035, bevel_segs=2)
    add_box(bm, (+W * 0.5 - frame_w * 0.5, 0.0, frame_d * 0.5), (frame_w, inner_h + 0.002, frame_d), M_HW, UV_HW_ANODIZED, bevel=0.0035, bevel_segs=2)

    # Subtle brushed-steel inner fillet lip around painting opening
    inner_w = W - 2.0 * frame_w
    lip_d = 0.018
    add_box(bm, (0.0, +inner_h * 0.5 - 0.003, lip_d * 0.5), (inner_w, 0.006, lip_d), M_HW, UV_HW_STEEL)
    add_box(bm, (0.0, -inner_h * 0.5 + 0.003, lip_d * 0.5), (inner_w, 0.006, lip_d), M_HW, UV_HW_STEEL)
    add_box(bm, (-inner_w * 0.5 + 0.003, 0.0, lip_d * 0.5), (0.006, inner_h, lip_d), M_HW, UV_HW_STEEL)
    add_box(bm, (+inner_w * 0.5 - 0.003, 0.0, lip_d * 0.5), (0.006, inner_h, lip_d), M_HW, UV_HW_STEEL)

    # Crisp 2K North Sea Offshore Rig painting + museum mat plane (z = +0.013 facing +Z)
    aw = (inner_w - 0.008) * 0.5
    ah = (inner_h - 0.008) * 0.5
    add_uv_quad(
        bm,
        (-aw, -ah, 0.013),
        (+aw, -ah, 0.013),
        (+aw, +ah, 0.013),
        (-aw, +ah, 0.013),
        M_ART,
        UV_ART_RIG,
        preserve_normals=pn,
    )

    # Tiny Velcroed Scottish Saltire flag patch pinned neatly on the right bevel!
    # Patch size: 0.068 x 0.045 m, angled -3.5 deg for natural hand-pinned Velcro authenticity
    patch_x = +W * 0.5 - 0.036
    patch_y = -0.095
    patch_z = frame_d + 0.0032
    # Dark Velcro hook-and-loop backing pad
    add_box(bm, (patch_x, patch_y, frame_d + 0.0012), (0.070, 0.047, 0.0024), M_HW, UV_HW_RUBBER, rot_deg=(0.0, 0.0, -3.5))
    # Embroidered cloth patch body + crisp front Saltire UV face
    add_box(bm, (patch_x, patch_y, patch_z), (0.066, 0.044, 0.0032), M_HW, UV_HW_ANODIZED, rot_deg=(0.0, 0.0, -3.5), bevel=0.001, bevel_segs=1)
    p_xf = gmat_trs((patch_x, patch_y, patch_z + 0.0020), (0.0, 0.0, -3.5))
    add_uv_quad(
        bm,
        (-0.0325, -0.0215, 0.0),
        (+0.0325, -0.0215, 0.0),
        (+0.0325, +0.0215, 0.0),
        (-0.0325, +0.0215, 0.0),
        M_ART,
        UV_ART_SALTIRE,
        xform=p_xf,
        preserve_normals=pn,
    )

    return finalize_prop("WallArt_South_NorthSeaRig", bm, mats, ensure_y_min_zero=False, preserve_normals=pn)


# ---------------------------------------------------------------------------
# HERO PROP 2: WallArt_North_LOTOCard (0.74 x 0.42 m, z=0.0 backplane facing +Z)
# ---------------------------------------------------------------------------
def build_wallart_north_loto_card(mats: list[bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    pn: list = []
    W, H = 0.74, 0.42
    board_d = 0.014

    # 4 corner brushed-steel mounting standoff pucks (backplane flush at z = 0.000!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx = sx * (W * 0.5 - 0.028)
            cy = sy * (H * 0.5 - 0.024)
            add_cyl_between(bm, (cx, cy, 0.0), (cx, cy, board_d + 0.006), 0.009, 0.008, 12, M_HW, UV_HW_STEEL)

    # Heavy beveled anodized aluminum aerospace safety board backing (z in [0.004, 0.016])
    add_box(bm, (0.0, 0.0, 0.010), (W, H, 0.012), M_HW, UV_HW_ANODIZED, bevel=0.003, bevel_segs=2)

    # Crisp 2K vector LOTO Safety Graphic Face (z = 0.0168 facing +Z)
    gw = (W - 0.018) * 0.5
    gh = (H - 0.018) * 0.5
    add_uv_quad(
        bm,
        (-gw, -gh, 0.0168),
        (+gw, -gh, 0.0168),
        (+gw, +gh, 0.0168),
        (-gw, +gh, 0.0168),
        M_ART,
        UV_ART_LOTO,
        preserve_normals=pn,
    )

    # Lower steel LOTO lock-rail clip bracket mounted on lower-right face (below signoff block)
    clip_x = +0.215
    clip_y = -H * 0.5 - 0.002
    add_box(bm, (clip_x, clip_y + 0.012, 0.022), (0.068, 0.024, 0.014), M_HW, UV_HW_STEEL, bevel=0.002)
    # Bent stainless steel lower clip eye tab
    add_box(bm, (clip_x, clip_y - 0.008, 0.032), (0.028, 0.024, 0.005), M_HW, UV_HW_STEEL, bevel=0.001)
    # Lock clip pin bar
    add_cyl_between(bm, (clip_x - 0.014, clip_y - 0.010, 0.032), (clip_x + 0.014, clip_y - 0.010, 0.032), 0.0035, 0.0035, 10, M_HW, UV_HW_STEEL)

    # Miniature 3D Red Anodized Aluminum LOTO Padlock hanging naturally from the lower clip!
    lock_x = clip_x
    lock_z = 0.033
    # Curved stainless steel U-shackle looping over the clip pin
    shackle_pts = []
    shackle_top_y = clip_y - 0.006
    shackle_bot_y = clip_y - 0.048
    shackle_r = 0.0115
    shackle_pts.append((lock_x - shackle_r, shackle_bot_y, lock_z))
    for i in range(11):
        ang = math.pi - (i / 10.0) * math.pi  # pi -> 0 (left up over arch to right)
        sx = lock_x + math.cos(ang) * shackle_r
        sy = shackle_top_y - shackle_r + math.sin(ang) * shackle_r
        shackle_pts.append((sx, sy, lock_z))
    shackle_pts.append((lock_x + shackle_r, shackle_bot_y, lock_z))
    add_tube_along(bm, shackle_pts, 0.0028, 8, M_HW, UV_HW_STEEL)

    # Red anodized aluminum LOTO padlock body (0.038 W x 0.046 H x 0.019 D) with ribbed grip
    body_cy = shackle_bot_y - 0.022
    add_box(bm, (lock_x, body_cy, lock_z), (0.038, 0.046, 0.019), M_HW, UV_HW_RED_METAL, bevel=0.0035, bevel_segs=2)
    # Dark keyway collar at bottom + subtle brushed silver brand plate on front
    add_cyl_between(bm, (lock_x, body_cy - 0.024, lock_z), (lock_x, body_cy - 0.020, lock_z), 0.006, 0.006, 10, M_HW, UV_HW_STEEL)
    add_box(bm, (lock_x, body_cy + 0.002, lock_z + 0.0098), (0.028, 0.014, 0.0012), M_HW, UV_HW_STEEL)

    # Laminated Red & White "DANGER DO NOT OPERATE" Tag hanging slightly angled beside padlock!
    tag_x = clip_x + 0.046
    tag_y = body_cy - 0.008
    tag_z = lock_z + 0.004
    # Nylon zip-tie loop linking clip to tag grommet
    add_tube_along(
        bm,
        [(clip_x + 0.010, clip_y - 0.010, lock_z), (clip_x + 0.028, clip_y - 0.020, tag_z), (tag_x - 0.004, tag_y + 0.036, tag_z)],
        0.0016,
        6,
        M_HW,
        UV_HW_RUBBER,
    )
    # Thin rigid laminated tag card (0.056 W x 0.072 H) with front + back crisp DANGER graphic!
    t_xf = gmat_trs((tag_x, tag_y, tag_z), (4.0, -8.0, 9.0))
    add_box(bm, (tag_x, tag_y, tag_z), (0.056, 0.072, 0.0016), M_HW, UV_HW_RED_RUB, rot_deg=(4.0, -8.0, 9.0))
    add_uv_quad(
        bm,
        (-0.0275, -0.0355, +0.0010),
        (+0.0275, -0.0355, +0.0010),
        (+0.0275, +0.0355, +0.0010),
        (-0.0275, +0.0355, +0.0010),
        M_ART,
        UV_ART_TAG,
        xform=t_xf,
        preserve_normals=pn,
    )
    add_uv_quad(
        bm,
        (+0.0275, -0.0355, -0.0010),
        (-0.0275, -0.0355, -0.0010),
        (-0.0275, +0.0355, -0.0010),
        (+0.0275, +0.0355, -0.0010),
        M_ART,
        UV_ART_TAG,
        xform=t_xf,
        preserve_normals=pn,
    )

    return finalize_prop("WallArt_North_LOTOCard", bm, mats, ensure_y_min_zero=False, preserve_normals=pn)


# ---------------------------------------------------------------------------
# HERO PROP 3: DeskProp_ThermosAndFluke (resting flush y_min = 0.0)
#   Anchor in H1 B2: (desk_cx + 0.50, desk_top_y, in_z0 + 0.28)
#   Spatial clearance verified against existing ceramic mug at (+0.05, -0.03),
#   leather desk mat (x <= +0.08, z >= -0.02), and desk right edge (+0.22)!
# ---------------------------------------------------------------------------
def build_deskprop_thermos_and_fluke(mats: list[bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    pn: list = []

    # =======================================================================
    # 3A. ICONIC HEAVY-DUTY HAMMERTONE GREEN & STAINLESS VACUUM THERMOS
    #     Placed at (+0.145, 0.0, -0.115) — back-right walnut desk, clear of mug & monitor!
    # =======================================================================
    tx, tz = +0.145, -0.115
    # Bottom brushed stainless base foot skirt
    add_lathe_y(
        bm,
        [(0.041, 0.000), (0.045, 0.004), (0.0465, 0.018), (0.0455, 0.022)],
        24,
        M_HW,
        UV_HW_STEEL,
        pos=(tx, 0.0, tz),
    )
    # Main scuffed hammertone green vacuum flask cylinder (with iconic upper/lower bead grooves)
    add_lathe_y(
        bm,
        [
            (0.0455, 0.022),
            (0.0470, 0.028),
            (0.0470, 0.048),
            (0.0455, 0.052),
            (0.0470, 0.056),
            (0.0470, 0.178),
            (0.0455, 0.182),
            (0.0470, 0.186),
            (0.0465, 0.196),
            (0.0405, 0.214),
        ],
        24,
        M_HW,
        UV_HW_GREEN,
        pos=(tx, 0.0, tz),
    )
    # Brushed stainless steel shoulder collar + threaded neck ring
    add_lathe_y(
        bm,
        [(0.0405, 0.214), (0.0425, 0.220), (0.0425, 0.228), (0.0400, 0.232)],
        24,
        M_HW,
        UV_HW_STEEL,
        pos=(tx, 0.0, tz),
    )
    # Ribbed insulated cup-lid (stainless outer shell + textured grip flutes + green dome crown!)
    add_lathe_y(
        bm,
        [(0.0418, 0.230), (0.0432, 0.234), (0.0430, 0.272), (0.0405, 0.278), (0.036, 0.280)],
        24,
        M_HW,
        UV_HW_STEEL,
        pos=(tx, 0.0, tz),
    )
    # 12 fine vertical grip ribs around the insulated cup-lid
    for ri in range(12):
        ang = (ri / 12.0) * math.tau
        rx = tx + math.cos(ang) * 0.0428
        rz = tz + math.sin(ang) * 0.0428
        add_box(bm, (rx, 0.254, rz), (0.0026, 0.032, 0.0026), M_HW, UV_HW_STEEL, rot_deg=(0.0, -math.degrees(ang), 0.0))
    # Dark polymer thermal bumper ring on cup crown
    add_lathe_y(
        bm,
        [(0.036, 0.280), (0.033, 0.283), (0.015, 0.284)],
        20,
        M_HW,
        UV_HW_RUBBER,
        pos=(tx, 0.0, tz),
    )

    # Fold-down steel bail handle + riveted green/steel mounting brackets on -X side (angled toward desk center)
    h_yaw = math.radians(-140.0)
    ux, uz = math.cos(h_yaw), math.sin(h_yaw)
    for hy in (0.068, 0.168):
        bx = tx + ux * 0.049
        bz = tz + uz * 0.049
        add_box(bm, (bx, hy, bz), (0.014, 0.018, 0.014), M_HW, UV_HW_STEEL, rot_deg=(0.0, -math.degrees(h_yaw), 0.0), bevel=0.002)
    # Sculpted curved steel D-handle tube + black rubberized grip sleeve!
    handle_pts = [
        (tx + ux * 0.052, 0.168, tz + uz * 0.052),
        (tx + ux * 0.072, 0.164, tz + uz * 0.072),
        (tx + ux * 0.078, 0.150, tz + uz * 0.078),
        (tx + ux * 0.078, 0.086, tz + uz * 0.078),
        (tx + ux * 0.072, 0.072, tz + uz * 0.072),
        (tx + ux * 0.052, 0.068, tz + uz * 0.052),
    ]
    add_tube_along(bm, handle_pts, 0.0042, 8, M_HW, UV_HW_STEEL)
    # Dark knurled grip sleeve along middle of bail handle
    add_cyl_between(
        bm,
        (tx + ux * 0.078, 0.090, tz + uz * 0.078),
        (tx + ux * 0.078, 0.146, tz + uz * 0.078),
        0.0068,
        0.0068,
        10,
        M_HW,
        UV_HW_RUBBER,
    )

    # =======================================================================
    # 3B. INDUSTRIAL FLUKE 87V DIGITAL MULTIMETER + COILED RED/BLACK PROBES
    #     Placed at (+0.138, 0.0, +0.132), yawed -12 deg, tilted slightly up (+14 deg)
    #     on its built-in rear kickstand so the crisp "500.2 V DC" LCD reads clearly!
    # =======================================================================
    fx, fz = +0.138, +0.132
    f_yaw = -12.0
    f_pitch = 16.0  # Tilted slightly toward user seated at desk (+Z)!
    fw, fl, ft = 0.088, 0.168, 0.036

    # Pivot bottom-front edge of tilted multimeter cleanly at y = 0.0
    # Compute tilted body center so lowest corner sits on y = 0.001
    sin_p = math.sin(math.radians(f_pitch))
    cos_p = math.cos(math.radians(f_pitch))
    f_cy = (fl * 0.5) * sin_p + (ft * 0.5) * cos_p + 0.001
    f_xf = gmat_trs((fx, f_cy, fz), (f_pitch, f_yaw, 0.0))

    # Rear fold-out black rubber kickstand propping the multimeter up from y = 0.0
    ks_top = f_xf @ gvec(0.0, -ft * 0.45, -fl * 0.25)
    ks_bot = gvec(fx - 0.005, 0.002, fz - 0.062)
    # Convert back to Godot coords for add_cyl_between: Blender (bx, by, bz) -> Godot (bx, bz, -by)
    ks_top_g = (ks_top.x, ks_top.z, -ks_top.y)
    ks_bot_g = (ks_bot.x, ks_bot.z, -ks_bot.y)
    for ox in (-0.022, +0.022):
        add_cyl_between(bm, (ks_top_g[0] + ox, ks_top_g[1], ks_top_g[2]), (ks_bot_g[0] + ox, 0.003, ks_bot_g[2]), 0.0032, 0.0032, 8, M_HW, UV_HW_RUBBER)
    add_cyl_between(bm, (ks_bot_g[0] - 0.022, 0.003, ks_bot_g[2]), (ks_bot_g[0] + 0.022, 0.003, ks_bot_g[2]), 0.0034, 0.0034, 8, M_HW, UV_HW_RUBBER)

    # Molded protective black rubber outer holster bumper
    add_box(bm, (fx, f_cy, fz), (fw + 0.008, ft, fl + 0.008), M_HW, UV_HW_RUBBER, rot_deg=(f_pitch, f_yaw, 0.0), bevel=0.006, bevel_segs=2)
    # Iconic Fluke safety-yellow inner body casing protruding slightly on front face
    y_off_local = gvec(0.0, +0.003, 0.0)
    y_off_world = (f_xf.to_3x3() @ y_off_local)
    fc_y = (fx + y_off_world.x, f_cy + y_off_world.z, fz - y_off_world.y)
    add_box(bm, fc_y, (fw - 0.002, ft - 0.002, fl - 0.004), M_HW, UV_HW_YELLOW, rot_deg=(f_pitch, f_yaw, 0.0), bevel=0.004, bevel_segs=2)

    # Crisp 2K Fluke 87V Faceplate Quad ("500.2 V DC", rotary dial legends, buttons) on top (+Y) face
    face_y = ft * 0.5 + 0.0034
    add_uv_quad(
        bm,
        (-fw * 0.46, face_y, +fl * 0.46),
        (+fw * 0.46, face_y, +fl * 0.46),
        (+fw * 0.46, face_y, -fl * 0.46),
        (-fw * 0.46, face_y, -fl * 0.46),
        M_ART,
        UV_ART_FLUKE,
        xform=f_xf,
        preserve_normals=pn,
    )

    # 3D Raised Rotary Selector Knob + Tactile Pointer Ridge!
    knob_center_b = f_xf @ gvec(0.0, face_y + 0.004, +0.028)
    knob_c_g = (knob_center_b.x, knob_center_b.z, -knob_center_b.y)
    add_lathe_y(
        bm,
        [(0.017, 0.0), (0.016, 0.007), (0.013, 0.009)],
        16,
        M_HW,
        UV_HW_RUBBER,
        pos=(knob_c_g[0], knob_c_g[1] - 0.003, knob_c_g[2]),
        rot_deg=(f_pitch, f_yaw, 0.0),
    )
    # Selector thumb pointer bar turned to "V=" (DC Voltage)
    add_box(bm, (knob_c_g[0], knob_c_g[1] + 0.006, knob_c_g[2]), (0.005, 0.009, 0.026), M_HW, UV_HW_ANODIZED, rot_deg=(f_pitch, f_yaw - 18.0, 0.0), bevel=0.001)

    # 3 Shrouded Input Banana Jacks at bottom of Fluke face (10A, COM, VΩ)
    jack_coords = []
    for ji, jx in enumerate((-0.024, 0.0, +0.024)):
        jb = f_xf @ gvec(jx, face_y, +fl * 0.39)
        jg = (jb.x, jb.z, -jb.y)
        jack_coords.append(jg)
        j_uv = UV_HW_RED_RUB if ji != 1 else UV_HW_RUBBER
        add_lathe_y(bm, [(0.0055, 0.0), (0.0055, 0.006), (0.0035, 0.006)], 10, M_HW, j_uv, pos=jg, rot_deg=(f_pitch, f_yaw, 0.0))

    # Coiled Red (+500V) & Black (COM) Test Probe Leads looping cleanly onto open front-right desk!
    # Stays inside local_x in [+0.088, +0.195], local_z in [+0.20, +0.30] -> ZERO desk-mat/edge overlap!
    j_com = jack_coords[1]
    j_v   = jack_coords[2]

    # Black COM lead: exits COM jack, curves forward-left into neat resting coil, ends at black probe handle!
    blk_pts = [
        j_com,
        (j_com[0] - 0.004, j_com[1] + 0.014, j_com[2] + 0.018),
        (0.118, 0.004, 0.236),
        (0.094, 0.0035, 0.258),
        (0.100, 0.0035, 0.292),
        (0.134, 0.0035, 0.300),
        (0.162, 0.0035, 0.284),
        (0.154, 0.004, 0.258),
        (0.122, 0.005, 0.252),
    ]
    add_tube_along(bm, blk_pts, 0.0023, 7, M_HW, UV_HW_RUBBER)
    # Ergonomic Black Test Probe Handle + Stainless Needle Tip resting on desk!
    add_cyl_between(bm, (0.122, 0.006, 0.252), (0.088, 0.006, 0.272), 0.0048, 0.0054, 10, M_HW, UV_HW_RUBBER)
    add_cyl_between(bm, (0.088, 0.006, 0.272), (0.084, 0.006, 0.274), 0.0072, 0.0045, 10, M_HW, UV_HW_RUBBER)  # finger guard
    add_cyl_between(bm, (0.084, 0.006, 0.274), (0.072, 0.005, 0.281), 0.0014, 0.0005, 8, M_HW, UV_HW_STEEL)   # needle tip

    # Red VΩ lead: exits VΩ jack, loops cleanly into outer coil, ends at red probe handle!
    red_pts = [
        j_v,
        (j_v[0] + 0.006, j_v[1] + 0.014, j_v[2] + 0.018),
        (0.172, 0.004, 0.232),
        (0.192, 0.0035, 0.256),
        (0.184, 0.0035, 0.292),
        (0.148, 0.0035, 0.306),
        (0.112, 0.004, 0.296),
        (0.118, 0.0055, 0.274),
        (0.148, 0.006, 0.270),
    ]
    add_tube_along(bm, red_pts, 0.0023, 7, M_HW, UV_HW_RED_RUB)
    # Ergonomic Red Test Probe Handle + Finger Guard + Stainless Needle Tip!
    add_cyl_between(bm, (0.148, 0.006, 0.270), (0.182, 0.006, 0.256), 0.0048, 0.0054, 10, M_HW, UV_HW_RED_RUB)
    add_cyl_between(bm, (0.182, 0.006, 0.256), (0.186, 0.006, 0.254), 0.0072, 0.0045, 10, M_HW, UV_HW_RED_RUB)
    add_cyl_between(bm, (0.186, 0.006, 0.254), (0.198, 0.005, 0.249), 0.0014, 0.0005, 8, M_HW, UV_HW_STEEL)

    return finalize_prop("DeskProp_ThermosAndFluke", bm, mats, ensure_y_min_zero=True, preserve_normals=pn)


# ---------------------------------------------------------------------------
# HERO PROP 4: DeskProp_BasaltAndManuals (resting flush y_min = 0.0)
#   Anchor in H1 B2: (desk_cx - 0.46, desk_top_y, in_z0 + 0.42)
#   Clean open walnut footprint: local_x in [-0.23, +0.17], local_z in [-0.17, +0.16]
# ---------------------------------------------------------------------------
def _add_ring_manual(
    bm: bmesh.types.BMesh,
    center_xz: tuple[float, float],
    y_bot: float,
    w: float,
    d: float,
    h: float,
    yaw_deg: float,
    cover_uv: tuple[float, float, float, float],
    spine_uv: tuple[float, float, float, float],
    board_uv: tuple[float, float, float, float],
    pn: list,
) -> None:
    cx, cz = center_xz
    cy = y_bot + h * 0.5
    xf = gmat_trs((cx, cy, cz), (0.0, yaw_deg, 0.0))

    # Bottom hardcover board + Top hardcover board
    bt = 0.0032
    add_box(bm, (cx, y_bot + bt * 0.5, cz), (w, bt, d), M_HW, board_uv, rot_deg=(0.0, yaw_deg, 0.0), bevel=0.0008)
    add_box(bm, (cx, y_bot + h - bt * 0.5, cz), (w, bt, d), M_HW, board_uv, rot_deg=(0.0, yaw_deg, 0.0), bevel=0.0008)

    # Cream page block recessed 4 mm inside cover edges
    pg_h = h - bt * 2.0
    add_box(bm, (cx, cy, cz), (w - 0.008, pg_h, d - 0.008), M_TEX, UV_TEX_PAGES, rot_deg=(0.0, yaw_deg, 0.0))

    # Rounded left binder spine (+X is right edge, -X is spine edge facing desk-left!)
    # Wait: let's put spine on +Z (front edge? No, spine on -X so cover reads right-side-up from +Z!)
    sp_b = xf @ gvec(-w * 0.5, 0.0, 0.0)
    sp_g = (sp_b.x, sp_b.z, -sp_b.y)
    add_box(bm, sp_g, (0.006, h, d), M_HW, board_uv, rot_deg=(0.0, yaw_deg, 0.0), bevel=0.002)

    # Crisp 2K Front Cover graphic quad on top (+Y) face!
    add_uv_quad(
        bm,
        (-w * 0.49, +h * 0.5 + 0.0006, +d * 0.49),
        (+w * 0.49, +h * 0.5 + 0.0006, +d * 0.49),
        (+w * 0.49, +h * 0.5 + 0.0006, -d * 0.49),
        (-w * 0.49, +h * 0.5 + 0.0006, -d * 0.49),
        M_ART,
        cover_uv,
        xform=xf,
        preserve_normals=pn,
    )
    # Crisp 2K Spine graphic on front-facing edge (-X side facing outward)
    add_uv_quad(
        bm,
        (-w * 0.5 - 0.0034, -h * 0.44, -d * 0.48),
        (-w * 0.5 - 0.0034, -h * 0.44, +d * 0.48),
        (-w * 0.5 - 0.0034, +h * 0.44, +d * 0.48),
        (-w * 0.5 - 0.0034, +h * 0.44, -d * 0.48),
        M_ART,
        spine_uv,
        xform=xf,
        preserve_normals=pn,
    )

    # 3 External brushed-steel ring-binder spine rivets / exposed D-ring wire arches on spine!
    for rz in (-d * 0.32, 0.0, +d * 0.32):
        ring_pts = []
        for si in range(9):
            ang = -math.pi * 0.55 + (si / 8.0) * (math.pi * 1.10)
            lx = -w * 0.5 - math.cos(ang) * 0.009
            ly = math.sin(ang) * (h * 0.42)
            pb = xf @ gvec(lx, ly, rz)
            ring_pts.append((pb.x, pb.z, -pb.y))
        add_tube_along(bm, ring_pts, 0.0018, 6, M_HW, UV_HW_STEEL)

    # Staggered colored index divider tabs peeking neatly out the right (+X) page edge!
    tab_uvs = (UV_HW_YELLOW, UV_HW_ORANGE, UV_HW_RED_RUB)
    for ti, tz_off in enumerate((-0.075, -0.015, +0.048)):
        tb = xf @ gvec(+w * 0.5 + 0.004, (ti - 1) * 0.005, tz_off)
        add_box(bm, (tb.x, tb.z, -tb.y), (0.012, 0.0022, 0.036), M_HW, tab_uvs[ti], rot_deg=(0.0, yaw_deg, 0.0))


def build_deskprop_basalt_and_manuals(mats: list[bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    pn: list = []

    # 1. Two thick ring-bound FSP-40kWe PMAD technical manuals stacked slightly askew on left!
    #    Center at (-0.118, -0.025), footprint stays strictly in local_x in [-0.23, +0.005], local_z in [-0.165, +0.115]!
    _add_ring_manual(
        bm,
        center_xz=(-0.118, -0.025),
        y_bot=0.0,
        w=0.205,
        d=0.265,
        h=0.032,
        yaw_deg=6.0,
        cover_uv=UV_ART_MAN2,
        spine_uv=UV_ART_SPINE2,
        board_uv=UV_HW_ANODIZED,
        pn=pn,
    )
    _add_ring_manual(
        bm,
        center_xz=(-0.114, -0.028),
        y_bot=0.0325,
        w=0.200,
        d=0.258,
        h=0.028,
        yaw_deg=-4.5,
        cover_uv=UV_ART_MAN1,
        spine_uv=UV_ART_SPINE1,
        board_uv=UV_HW_ANODIZED,
        pn=pn,
    )

    # 2. Open Technical Wiring Printout (subdivided curled sheet resting at (+0.052, +0.048), yaw -11 deg)
    #    Footprint: local_x in [-0.06, +0.165], local_z in [-0.045, +0.145] — completely off desk mat (+0.20)!
    pw, pd = 0.215, 0.155
    nx, nz = 8, 6
    p_xf = gmat_trs((+0.052, 0.0008, +0.048), (0.0, -11.0, 0.0))
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = UV_ART_PRINTOUT
    du, dv = u1 - u0, v1 - v0

    # Top and bottom faces of subtly curled paper sheet (thickness 0.8 mm so zero backface artifact)
    grid_top = []
    grid_bot = []
    for iz in range(nz + 1):
        row_t, row_b = [], []
        fz = iz / nz  # 0 = top/back (-Z), 1 = bottom/front (+Z)
        lz = -pd * 0.5 + fz * pd
        for ix in range(nx + 1):
            fx = ix / nx  # 0 = left (-X), 1 = right (+X)
            lx = -pw * 0.5 + fx * pw
            # Gentle realistic paper curl at front-left & front-right corners, flat under basalt cobble at (+0.035, -0.015)
            curl_fl = max(0.0, (1.0 - fx) * fz - 0.35) ** 2 * 0.022
            curl_fr = max(0.0, fx * fz - 0.42) ** 2 * 0.014
            curl_bl = max(0.0, (1.0 - fx) * (1.0 - fz) - 0.45) ** 2 * 0.010
            ly = curl_fl + curl_fr + curl_bl
            row_t.append(bm.verts.new(p_xf @ gvec(lx, ly + 0.0008, lz)))
            row_b.append(bm.verts.new(p_xf @ gvec(lx, ly, lz)))
        grid_top.append(row_t)
        grid_bot.append(row_b)

    for iz in range(nz):
        tv_top = 1.0 - (iz / nz)
        tv_bot = 1.0 - ((iz + 1) / nz)
        for ix in range(nx):
            tu0 = ix / nx
            tu1 = (ix + 1) / nx
            # Upward (+Y = Blender +Z) printed wiring schematic face!
            ft = bm.faces.new([grid_top[iz + 1][ix], grid_top[iz + 1][ix + 1], grid_top[iz][ix + 1], grid_top[iz][ix]])
            ft.material_index = M_ART
            ft.smooth = True
            for lp, uv in zip(
                ft.loops,
                [(u0 + tu0 * du, v0 + tv_bot * dv), (u0 + tu1 * du, v0 + tv_bot * dv), (u0 + tu1 * du, v0 + tv_top * dv), (u0 + tu0 * du, v0 + tv_top * dv)],
            ):
                lp[uv_layer].uv = uv
            pn.append((ft, Vector((0.0, 0.0, 1.0))))
            # Underside (-Y = Blender -Z) white paper face!
            fb = bm.faces.new([grid_bot[iz][ix], grid_bot[iz][ix + 1], grid_bot[iz + 1][ix + 1], grid_bot[iz + 1][ix]])
            fb.material_index = M_TEX
            fb.smooth = True
            for lp in fb.loops:
                lp[uv_layer].uv = (0.72, 0.25)
            pn.append((fb, Vector((0.0, 0.0, -1.0))))

    # 3. Sculpted Faceted Dark Arcadia Vesicular Basalt Cobble Paperweight
    #    Holding down the upper-right area of the wiring printout at (+0.088, 0.0018, +0.022)!
    bm_rock = bmesh.new()
    bmesh.ops.create_icosphere(bm_rock, subdivisions=3, radius=1.0)
    rng_r = np.random.default_rng(7712)
    # Generate 10 random fracture planes to create authentic angular wind-faceted ventifact Mars basalt!
    planes = []
    for _ in range(11):
        d = rng_r.normal(size=3)
        d = d / max(np.linalg.norm(d), 1e-6)
        dist = rng_r.uniform(0.68, 0.92)
        planes.append((Vector((d[0], d[1], d[2])), dist))

    for v in bm_rock.verts:
        p = v.co.copy()
        # Directional ventifact facet flattening + organic angular wobble
        for n_p, dist in planes:
            proj = p.dot(n_p)
            if proj > dist:
                p -= n_p * (proj - dist) * 0.82
        # Multi-frequency volcanic craggy roughness
        wob = (
            0.08 * math.sin(p.x * 5.2 + 0.7) * math.cos(p.y * 4.8)
            + 0.06 * math.sin(p.z * 6.4 - 1.2) * math.cos(p.x * 5.5)
            + 0.03 * math.sin((p.x + p.y + p.z) * 11.0)
        )
        p *= (1.0 + wob)
        # Scale to realistic cobble paperweight: 0.094 m X x 0.058 m Y (Blender Z) x 0.076 m Z (Blender Y)
        p.x *= 0.049
        p.y *= 0.040
        p.z *= 0.032
        # Slightly flatten underside so cobble sits naturally and stably on printout!
        if p.z < -0.020:
            p.z = -0.020 + (p.z + 0.020) * 0.15
        v.co = p

    # Shift rock bottom to y = 0.0018 (resting flush on top of printout paper!) and place at (+0.088, _, +0.022)
    r_min_z = min(v.co.z for v in bm_rock.verts)
    bmesh.ops.translate(bm_rock, vec=Vector((+0.088, -0.022, 0.0018 - r_min_z)), verts=bm_rock.verts)

    # Spherical-ish triplanar UV for vesicular basalt texture + crisp faceted shading!
    uv_r = bm_rock.loops.layers.uv.verify()
    for f in bm_rock.faces:
        f.material_index = M_BASALT
        f.smooth = False  # Crisp angular volcanic facets!
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_r].uv = (c.x * 8.5 + 0.5, c.y * 8.5 + 0.5)
            elif ax >= ay:
                lp[uv_r].uv = (c.y * 8.5 + 0.5, c.z * 8.5 + 0.5)
            else:
                lp[uv_r].uv = (c.x * 8.5 + 0.5, c.z * 8.5 + 0.5)

    # Merge bm_rock into bm cleanly via temp mesh
    tmp_m = bpy.data.meshes.new("_tmp_rock")
    bm_rock.to_mesh(tmp_m)
    bm_rock.free()
    bm.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)

    return finalize_prop("DeskProp_BasaltAndManuals", bm, mats, ensure_y_min_zero=True, preserve_normals=pn)


# ---------------------------------------------------------------------------
# HERO PROP 5: BedProp_TartanThrowFolded (resting flush y_min = 0.0)
#   Anchor in H1 B2: Caddy low bench at (caddy_cx, caddy_top_y, in_z0 + 0.19)
#   Bench top: local_x in [-0.38, +0.38], local_z in [-0.18, +0.18], clear headroom 0.474 m!
# ---------------------------------------------------------------------------
def _add_folded_cloth_layer(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    yaw_deg: float,
    seed_phase: float,
    nx: int = 12,
    nz: int = 10,
    ny: int = 3,
) -> None:
    """Create a plump, organically creased folded wool blanket layer with clean tartan UVs."""
    w, h, d = size
    bm_l = bmesh.new()
    # Create subdivided box grid manually for smooth organic pillowing & continuous tartan UV wrapping!
    bmesh.ops.create_cube(bm_l, size=1.0)
    bmesh.ops.subdivide_edges(bm_l, edges=list(bm_l.edges), cuts=5, use_grid_fill=True)

    uv_l = bm_l.loops.layers.uv.verify()
    for v in bm_l.verts:
        # Normalized cube coords in [-0.5, +0.5]
        px, py_b, pz_b = v.co.x, v.co.y, v.co.z
        # Soft superellipsoid edge rounding (so edges look like plump folded wool, NEVER sharp boxes!)
        r_edge = math.sqrt(min(1.0, (abs(px) * 2.0) ** 4 + (abs(py_b) * 2.0) ** 4))
        edge_drop = (1.0 - max(0.0, r_edge - 0.65) * 0.55)
        # Gentle cloth ripples & hand-folded organic undulation
        ripple = (
            0.0038 * math.sin(px * 11.0 + seed_phase) * math.cos(py_b * 8.0)
            + 0.0026 * math.cos((px - py_b) * 15.0 + seed_phase * 1.7)
        )
        # Slightly rounder spine along -X folded edge
        spine_bulge = 1.0 + 0.10 * max(0.0, 0.3 - (px + 0.5))
        x_out = px * w + 0.004 * math.sin(py_b * 9.0 + seed_phase)
        y_out = py_b * d + 0.003 * math.cos(px * 10.0 + seed_phase)
        z_out = pz_b * h * edge_drop * spine_bulge + (ripple if pz_b > 0.0 else ripple * 0.2)
        v.co = Vector((x_out, y_out, z_out))

    # Assign continuous woven tartan UVs (scale = 1.35 repeats across width so plaid scale looks authentic!)
    for f in bm_l.faces:
        f.material_index = M_TARTAN
        f.smooth = True
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_l].uv = ((c.x / w + 0.5) * 1.35 + seed_phase * 0.04, (c.y / d + 0.5) * 0.95)
            elif ax >= ay:
                lp[uv_l].uv = ((c.y / d + 0.5) * 0.95, (c.z / h + 0.5) * 0.18 + 0.2)
            else:
                lp[uv_l].uv = ((c.x / w + 0.5) * 1.35, (c.z / h + 0.5) * 0.18 + 0.5)

    xf = gmat_trs(center, (0.0, yaw_deg, 0.0))
    bmesh.ops.transform(bm_l, matrix=xf, verts=bm_l.verts)

    tmp_m = bpy.data.meshes.new("_tmp_cloth")
    bm_l.to_mesh(tmp_m)
    bm_l.free()
    bm.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)


def build_bedprop_tartan_throw_folded(mats: list[bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    pn: list = []

    # =======================================================================
    # 5A. NEATLY FOLDED SCOTTISH MACLEOD GREEN-NAVY-GOLD TARTAN WOOL BLANKET
    #     Placed on left two-thirds of low bench: (-0.125, 0.0, +0.008)
    # =======================================================================
    bx, bz = -0.125, +0.008
    # 3 plump stacked folded layers with natural soft wool fold lips!
    _add_folded_cloth_layer(bm, (bx, 0.017, bz), (0.370, 0.034, 0.250), yaw_deg=2.0, seed_phase=0.4)
    _add_folded_cloth_layer(bm, (bx + 0.003, 0.049, bz - 0.002), (0.362, 0.033, 0.244), yaw_deg=0.5, seed_phase=2.1)
    _add_folded_cloth_layer(bm, (bx - 0.002, 0.080, bz + 0.003), (0.354, 0.031, 0.238), yaw_deg=-1.8, seed_phase=4.0)

    # Subtle recessed U-fold wool spine tuck (matching green-navy zone, no gold cylinder caps!)
    add_cyl_between(bm, (bx - 0.178, 0.033, bz - 0.106), (bx - 0.178, 0.033, bz + 0.106), 0.016, 0.016, 10, M_TARTAN, (0.14, 0.14, 0.36, 0.36))
    add_cyl_between(bm, (bx + 0.174, 0.065, bz - 0.102), (bx + 0.174, 0.065, bz + 0.102), 0.015, 0.015, 10, M_TARTAN, (0.14, 0.14, 0.36, 0.36))

    # 16 Sculpted Twisted Wool Fringe Tassels draped naturally off the right (+X) folded edge onto the bench!
    rng_f = np.random.default_rng(819)
    for fi in range(16):
        fz = bz - 0.106 + (fi / 15.0) * 0.212
        fx0 = bx + 0.172
        wiggle = float(rng_f.uniform(-0.008, 0.008))
        drop_len = float(rng_f.uniform(0.036, 0.050))
        y_start = 0.020 if fi % 2 == 0 else 0.048
        pts = [
            (fx0, y_start, fz),
            (fx0 + 0.016, y_start * 0.55, fz + wiggle * 0.4),
            (fx0 + 0.032, 0.004, fz + wiggle),
            (fx0 + drop_len, 0.003, fz + wiggle * 1.4),
        ]
        # Alternate dark pine green, highland navy, and gold accent tassels
        u_pick = (0.01, 0.01, 0.018, 0.018) if fi % 5 == 0 else ((0.12, 0.12, 0.18, 0.18) if fi % 2 == 0 else (0.30, 0.30, 0.36, 0.36))
        add_tube_along(bm, pts, 0.0022, 5, M_TARTAN, u_pick)

    # =======================================================================
    # 5B. SPARE HIGH-VIS SURVEYOR WORK CAP resting beside blanket on right!
    #     Placed at (+0.228, 0.0, -0.010), yawed +26 deg so curved navy visor bill
    #     & Scottish Saltire forehead emblem project cleanly forward-right (+Z/+X)!
    # =======================================================================
    cx, cz = +0.228, -0.010
    cap_yaw = +26.0
    c_xf = gmat_trs((cx, 0.0, cz), (0.0, cap_yaw, 0.0))

    # Sculpted 6-panel domed high-vis lime-yellow surveyor baseball cap crown (sleek low-profile 0.092 m tall!)
    bm_cap = bmesh.new()
    segs_c = 18
    rings_c = 7
    cap_rings = []
    for ri in range(rings_c):
        phi = (ri / (rings_c - 1)) * (math.pi * 0.49)
        rad = math.cos(phi)
        y_h = math.sin(phi) * 0.092
        ring = []
        for si in range(segs_c):
            ang = (si / segs_c) * math.tau
            gx = math.sin(ang) * 0.090 * rad
            gz = math.cos(ang) * 0.102 * rad
            panel_ridge = 1.0 - 0.020 * abs(math.sin(ang * 3.0))
            ring.append(bm_cap.verts.new(c_xf @ gvec(gx * panel_ridge, y_h + 0.002, gz * panel_ridge)))
        cap_rings.append(ring)

    uv_c = bm_cap.loops.layers.uv.verify()
    # Lower rim band (ri == 0) = retroreflective silver surveyor stripe; upper crown = hi-vis lime-yellow ripstop!
    for ri in range(rings_c - 1):
        is_band = (ri == 0)
        u0, v0, u1, v1 = UV_TEX_REFLECT if is_band else UV_TEX_HIVIS
        du, dv = u1 - u0, v1 - v0
        for si in range(segs_c):
            sn = (si + 1) % segs_c
            f = bm_cap.faces.new([cap_rings[ri][si], cap_rings[ri][sn], cap_rings[ri + 1][sn], cap_rings[ri + 1][si]])
            f.material_index = M_TEX
            f.smooth = True
            for lp, (tu, tv) in zip(f.loops, [(si / segs_c, 0.1), ((si + 1) / segs_c, 0.1), ((si + 1) / segs_c, 0.9), (si / segs_c, 0.9)]):
                lp[uv_c].uv = (u0 + tu * du, v0 + tv * dv)
    f_top = bm_cap.faces.new(cap_rings[-1])
    f_top.material_index = M_TEX
    f_top.smooth = True
    for lp in f_top.loops:
        lp[uv_c].uv = (0.25, 0.75)

    # Prominent Curved Rigid Navy Surveyor Visor Bill extending forward (+0.076 m in cap local +Z!)
    v_segs = 9
    v_rows = 4
    v_top_grid = []
    v_bot_grid = []
    for vr in range(v_rows):
        t = vr / (v_rows - 1)
        rt_row, rb_row = [], []
        for vs in range(v_segs):
            s = -1.0 + 2.0 * (vs / (v_segs - 1))
            ang = s * math.radians(56.0)
            base_x = math.sin(ang) * 0.089
            base_z = math.cos(ang) * 0.100
            tip_scale = 1.0 - 0.16 * t * t
            gx = base_x * tip_scale
            gz = base_z + t * 0.076 * math.cos(ang * 0.68)
            # Classic curved baseball-cap bill arch across width (s^2 drop) + slight upward lift at center
            gy = 0.024 * (1.0 - s * s * 0.88) * t + 0.010 * (1.0 - t)
            rt_row.append(bm_cap.verts.new(c_xf @ gvec(gx, gy + 0.0045, gz)))
            rb_row.append(bm_cap.verts.new(c_xf @ gvec(gx, gy, gz)))
        v_top_grid.append(rt_row)
        v_bot_grid.append(rb_row)

    u0, v0, u1, v1 = UV_TEX_NAVY
    du, dv = u1 - u0, v1 - v0
    for vr in range(v_rows - 1):
        for vs in range(v_segs - 1):
            ft = bm_cap.faces.new([v_top_grid[vr][vs], v_top_grid[vr + 1][vs], v_top_grid[vr + 1][vs + 1], v_top_grid[vr][vs + 1]])
            fb = bm_cap.faces.new([v_bot_grid[vr][vs + 1], v_bot_grid[vr + 1][vs + 1], v_bot_grid[vr + 1][vs], v_bot_grid[vr][vs]])
            for f in (ft, fb):
                f.material_index = M_TEX
                f.smooth = True
                for lp in f.loops:
                    lp[uv_c].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)
    for vs in range(v_segs - 1):
        fe = bm_cap.faces.new([v_top_grid[-1][vs], v_bot_grid[-1][vs], v_bot_grid[-1][vs + 1], v_top_grid[-1][vs + 1]])
        fe.material_index = M_TEX
        fe.smooth = True
        for lp in fe.loops:
            lp[uv_c].uv = (UV_TEX_REFLECT[0] + 0.1, UV_TEX_REFLECT[1] + 0.1)

    tmp_cap = bpy.data.meshes.new("_tmp_cap")
    bm_cap.to_mesh(tmp_cap)
    bm_cap.free()
    bm.from_mesh(tmp_cap)
    bpy.data.meshes.remove(tmp_cap)

    # Top crown squatchee button + small Saltire emblem patch on front forehead of cap!
    btn_b = c_xf @ gvec(0.0, 0.095, 0.0)
    add_lathe_y(bm, [(0.0085, 0.0), (0.0075, 0.004), (0.002, 0.0055)], 10, M_TEX, UV_TEX_NAVY, pos=(btn_b.x, btn_b.z, -btn_b.y))
    em_xf = c_xf @ gmat_trs((0.0, 0.048, 0.091), (-24.0, 0.0, 0.0))
    add_uv_quad(
        bm,
        (-0.019, -0.013, 0.0),
        (+0.019, -0.013, 0.0),
        (+0.019, +0.013, 0.0),
        (-0.019, +0.013, 0.0),
        M_ART,
        UV_ART_SALTIRE,
        xform=em_xf,
        preserve_normals=pn,
    )

    return finalize_prop("BedProp_TartanThrowFolded", bm, mats, ensure_y_min_zero=True, preserve_normals=pn)


# ---------------------------------------------------------------------------
# HERO PROP 6: ShelfTop_RadioAndSpool (resting flush y_min = 0.0)
#   Anchor in H1 B2: Top of desk-left bookcase at (shelf_cx, ftop + 1.90, in_z0 + 0.19)
#   Usable footprint: local_x in [-0.36, +0.36], local_z in [-0.14, +0.15], headroom > 0.58 m!
# ---------------------------------------------------------------------------
def build_shelftop_radio_and_spool(mats: list[bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    pn: list = []

    # =======================================================================
    # 6A. RUGGED HANDHELD UHF/VHF SITE TRANSCEIVER IN DESKTOP CHARGING CRADLE
    #     Placed on left of bookcase top: (-0.215, 0.0, +0.025), yawed +16 deg
    # =======================================================================
    rx, rz = -0.215, +0.025
    r_yaw = +16.0
    r_xf = gmat_trs((rx, 0.0, rz), (0.0, r_yaw, 0.0))

    # Weighted desktop drop-in charging dock base
    add_box(bm, (rx, 0.018, rz), (0.094, 0.036, 0.088), M_HW, UV_HW_ANODIZED, rot_deg=(0.0, r_yaw, 0.0), bevel=0.005, bevel_segs=2)
    # Front lip wall of cradle with tiny green READY charging LED!
    f_lip_b = r_xf @ gvec(0.0, 0.032, +0.032)
    add_box(bm, (f_lip_b.x, f_lip_b.z, -f_lip_b.y), (0.082, 0.030, 0.018), M_HW, UV_HW_RUBBER, rot_deg=(0.0, r_yaw, 0.0), bevel=0.003)
    led_b = r_xf @ gvec(+0.022, 0.024, +0.042)
    add_box(bm, (led_b.x, led_b.z, -led_b.y), (0.008, 0.004, 0.003), M_LED, UV_LED_GREEN, rot_deg=(0.0, r_yaw, 0.0))

    # Rugged IP67 Handheld UHF/VHF Radio seated cleanly in dock (tilted 8 deg back!)
    rad_pitch = -8.0
    rad_c_b = r_xf @ gvec(0.0, 0.094, -0.002)
    rad_c_g = (rad_c_b.x, rad_c_b.z, -rad_c_b.y)
    rad_xf = gmat_trs(rad_c_g, (rad_pitch, r_yaw, 0.0))

    # Main rubberized black chassis + armored corner ribs + safety-yellow side PTT bumper!
    add_box(bm, rad_c_g, (0.066, 0.146, 0.038), M_HW, UV_HW_RUBBER, rot_deg=(rad_pitch, r_yaw, 0.0), bevel=0.005, bevel_segs=2)
    # High-vis yellow emergency PTT / Grip accent bar on left side
    ptt_b = rad_xf @ gvec(-0.034, +0.022, 0.0)
    add_box(bm, (ptt_b.x, ptt_b.z, -ptt_b.y), (0.006, 0.036, 0.018), M_HW, UV_HW_YELLOW, rot_deg=(rad_pitch, r_yaw, 0.0), bevel=0.0015)

    # Crisp 2K Radio Faceplate Quad (speaker grille, amber LCD "CH-04 SCADA / 446.200 MHz", keypad)
    add_uv_quad(
        bm,
        (-0.028, -0.065, +0.0195),
        (+0.028, -0.065, +0.0195),
        (+0.028, +0.065, +0.0195),
        (-0.028, +0.065, +0.0195),
        M_ART,
        UV_ART_RADIO,
        xform=rad_xf,
        preserve_normals=pn,
    )

    # Top rotary channel & volume knobs + tiny amber TX indicator dot
    for kx, kr, kh in ((+0.004, 0.008, 0.018), (+0.022, 0.007, 0.015)):
        kb = rad_xf @ gvec(kx, +0.072, 0.0)
        add_lathe_y(bm, [(kr, 0.0), (kr * 0.92, kh)], 12, M_HW, UV_HW_ANODIZED, pos=(kb.x, kb.z, -kb.y), rot_deg=(rad_pitch, r_yaw, 0.0))
    tx_b = rad_xf @ gvec(-0.006, +0.073, +0.012)
    add_box(bm, (tx_b.x, tx_b.z, -tx_b.y), (0.005, 0.004, 0.005), M_LED, UV_LED_AMBER, rot_deg=(rad_pitch, r_yaw, 0.0))

    # Tapered flexible UHF/VHF whip antenna rising smoothly to y ~ 0.295 m!
    ant_b = rad_xf @ gvec(-0.020, +0.072, -0.004)
    add_lathe_y(
        bm,
        [(0.0075, 0.0), (0.0070, 0.016), (0.0048, 0.024), (0.0036, 0.090), (0.0024, 0.138), (0.0034, 0.144), (0.001, 0.148)],
        10,
        M_HW,
        UV_HW_RUBBER,
        pos=(ant_b.x, ant_b.z, -ant_b.y),
        rot_deg=(rad_pitch, r_yaw, 0.0),
    )

    # =======================================================================
    # 6B. FLANGED SPOOL OF BRAIDED ORANGE SHIELDED HV TEST CABLE
    #     Standing upright on compact steel wire-frame reel stand at (+0.015, 0.0, -0.005)
    #     High-readability circular industrial silhouette from eye level looking up!
    # =======================================================================
    sx, sz = +0.015, -0.005
    s_yaw = -12.0
    s_xf = gmat_trs((sx, 0.0, sz), (0.0, s_yaw, 0.0))
    reel_r = 0.088
    reel_cy = 0.102
    reel_w = 0.096

    # Compact tubular brushed-steel reel cradle A-frame stand (resting flush at y = 0.0!)
    for side in (-1.0, +1.0):
        lx = side * (reel_w * 0.5 + 0.012)
        p_fr = s_xf @ gvec(lx, 0.004, +0.068)
        p_bk = s_xf @ gvec(lx, 0.004, -0.068)
        p_ax = s_xf @ gvec(lx, reel_cy, 0.0)
        pts_a = [
            (p_bk.x, p_bk.z, -p_bk.y),
            (p_ax.x, p_ax.z, -p_ax.y),
            (p_fr.x, p_fr.z, -p_fr.y),
            (p_bk.x, p_bk.z, -p_bk.y),
        ]
        add_tube_along(bm, pts_a, 0.0042, 7, M_HW, UV_HW_STEEL)
    # Cross-axle & bottom tie bars
    for (ax_y, ax_z) in ((reel_cy, 0.0), (0.004, +0.068), (0.004, -0.068)):
        pa = s_xf @ gvec(-(reel_w * 0.5 + 0.014), ax_y, ax_z)
        pb = s_xf @ gvec(+(reel_w * 0.5 + 0.014), ax_y, ax_z)
        add_cyl_between(bm, (pa.x, pa.z, -pa.y), (pb.x, pb.z, -pb.y), 0.0048, 0.0048, 10, M_HW, UV_HW_STEEL)

    # Twin flanged dark anodized spool cheeks (aligned along local X axle!)
    for side in (-1.0, +1.0):
        cx0 = side * (reel_w * 0.5 - 0.004)
        cx1 = side * (reel_w * 0.5 + 0.004)
        pa = s_xf @ gvec(cx0, reel_cy, 0.0)
        pb = s_xf @ gvec(cx1, reel_cy, 0.0)
        add_cyl_between(bm, (pa.x, pa.z, -pa.y), (pb.x, pb.z, -pb.y), reel_r, reel_r, 22, M_HW, UV_HW_ANODIZED)
        # Hub boss ring
        pc = s_xf @ gvec(cx1 + side * 0.004, reel_cy, 0.0)
        add_cyl_between(bm, (pb.x, pb.z, -pb.y), (pc.x, pc.z, -pc.y), 0.024, 0.020, 14, M_HW, UV_HW_STEEL)

    # Tightly wound layers of Braided Safety-Orange Shielded HV Test Cable!
    # 7 sculpted toroidal wraps spanning between the flanges so the coiled grooves catch light cleanly!
    coil_r = 0.069
    wire_r = 0.0076
    n_wraps = 7
    for wi in range(n_wraps):
        lx = -0.036 + (wi / (n_wraps - 1)) * 0.072
        ring_pts = []
        for si in range(20):
            ang = (si / 20.0) * math.tau
            p = s_xf @ gvec(lx, reel_cy + math.sin(ang) * coil_r, math.cos(ang) * coil_r)
            ring_pts.append((p.x, p.z, -p.y))
        add_tube_along(bm, ring_pts, wire_r, 7, M_HW, UV_HW_ORANGE, closed=True)

    # Loose orange HV pigtail lead trailing off front of reel onto bookcase top with red HV boot connector!
    pigtail_local = [
        (+0.036, reel_cy - 0.020, +coil_r),
        (+0.052, 0.048, +0.095),
        (+0.068, 0.012, +0.108),
        (+0.092, 0.007, +0.096),
    ]
    pigtail_g = []
    for lp in pigtail_local:
        pb = s_xf @ gvec(*lp)
        pigtail_g.append((pb.x, pb.z, -pb.y))
    add_tube_along(bm, pigtail_g, 0.0048, 7, M_HW, UV_HW_ORANGE)
    # Red insulated HV banana boot + brass/steel tip at end of pigtail
    b0 = s_xf @ gvec(+0.092, 0.007, +0.096)
    b1 = s_xf @ gvec(+0.114, 0.007, +0.088)
    b2 = s_xf @ gvec(+0.126, 0.007, +0.084)
    add_cyl_between(bm, (b0.x, b0.z, -b0.y), (b1.x, b1.z, -b1.y), 0.0072, 0.0062, 10, M_HW, UV_HW_RED_RUB)
    add_cyl_between(bm, (b1.x, b1.z, -b1.y), (b2.x, b2.z, -b2.y), 0.0028, 0.0022, 8, M_HW, UV_HW_STEEL)

    # =======================================================================
    # 6C. INSULATED VDE 1000V ELECTRICIAN SCREWDRIVER ROLL (WAXED CANVAS)
    #     Placed on right of bookcase top: (+0.235, 0.0, +0.025), yawed -18 deg
    # =======================================================================
    tx, tz = +0.235, +0.025
    t_yaw = -18.0
    t_xf = gmat_trs((tx, 0.0, tz), (0.0, t_yaw, 0.0))

    # Rolled waxed-canvas tool bundle lying horizontally (radius ~0.036 m, length ~0.165 m along Z!)
    # Sculpted softly squashed oval cylinder resting at y = 0.0
    p_back = t_xf @ gvec(0.0, 0.034, -0.078)
    p_front = t_xf @ gvec(0.0, 0.034, +0.072)
    add_cyl_between(bm, (p_back.x, p_back.z, -p_back.y), (p_front.x, p_front.z, -p_front.y), 0.035, 0.037, 16, M_TEX, UV_TEX_CANVAS)
    # Outer folded canvas overlap flap lip on side
    fl_b = t_xf @ gvec(+0.026, 0.044, -0.003)
    add_box(bm, (fl_b.x, fl_b.z, -fl_b.y), (0.018, 0.036, 0.146), M_TEX, UV_TEX_CANVAS, rot_deg=(0.0, t_yaw, -24.0), bevel=0.004)
    # Dark cinched webbing strap & steel buckle wrapping the middle of the roll!
    st0 = t_xf @ gvec(0.0, 0.034, -0.012)
    st1 = t_xf @ gvec(0.0, 0.034, +0.010)
    add_cyl_between(bm, (st0.x, st0.z, -st0.y), (st1.x, st1.z, -st1.y), 0.0385, 0.0385, 16, M_HW, UV_HW_RUBBER)
    bk_b = t_xf @ gvec(0.0, 0.072, -0.001)
    add_box(bm, (bk_b.x, bk_b.z, -bk_b.y), (0.024, 0.007, 0.026), M_HW, UV_HW_STEEL, rot_deg=(0.0, t_yaw, 0.0), bevel=0.0015)

    # 4 Distinct Insulated VDE 1000V Red/Yellow Screwdriver Handles peeking out front (+Z) of canvas roll!
    drv_offsets = [
        (-0.020, 0.044, +0.068, +0.118),
        (-0.002, 0.052, +0.070, +0.128),
        (+0.016, 0.046, +0.068, +0.120),
        (+0.008, 0.024, +0.066, +0.110),
    ]
    for dx_o, dy_o, z_in, z_out in drv_offsets:
        # Red insulated VDE cushion grip handle
        h0 = t_xf @ gvec(dx_o, dy_o, z_in)
        h1 = t_xf @ gvec(dx_o, dy_o, z_out - 0.014)
        h2 = t_xf @ gvec(dx_o, dy_o, z_out)
        add_cyl_between(bm, (h0.x, h0.z, -h0.y), (h1.x, h1.z, -h1.y), 0.0095, 0.0108, 10, M_HW, UV_HW_RED_RUB)
        # Yellow VDE safety collar + dome end cap
        add_cyl_between(bm, (h1.x, h1.z, -h1.y), (h2.x, h2.z, -h2.y), 0.0104, 0.0075, 10, M_HW, UV_HW_YELLOW)
        # Insulated blade tip peeking subtly out rear (-Z) pocket
        r0 = t_xf @ gvec(dx_o * 0.7, dy_o, -0.076)
        r1 = t_xf @ gvec(dx_o * 0.7, dy_o, -0.104)
        add_cyl_between(bm, (r0.x, r0.z, -r0.y), (r1.x, r1.z, -r1.y), 0.0028, 0.0022, 8, M_HW, UV_HW_STEEL)

    return finalize_prop("ShelfTop_RadioAndSpool", bm, mats, ensure_y_min_zero=True, preserve_normals=pn)


# ---------------------------------------------------------------------------
# METRICS & EXPORT
# ---------------------------------------------------------------------------
def measure_metrics(objs: list[bpy.types.Object]) -> dict:
    total_tris = 0
    used_mats = set()
    per_obj = {}
    for obj in objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        total_tris += tris
        for poly in mesh.polygons:
            if poly.material_index < len(mesh.materials) and mesh.materials[poly.material_index] is not None:
                used_mats.add(mesh.materials[poly.material_index].name)
        # Bounds in Godot coords: (bx, bz, -by)
        gpts = [(v.co.x, v.co.z, -v.co.y) for v in mesh.vertices]
        gmin = [round(min(p[i] for p in gpts), 4) for i in range(3)]
        gmax = [round(max(p[i] for p in gpts), 4) for i in range(3)]
        gsize = [round(gmax[i] - gmin[i], 4) for i in range(3)]
        per_obj[obj.name] = {
            "tris": tris,
            "bounds_godot_min": gmin,
            "bounds_godot_max": gmax,
            "size_godot": gsize,
        }
    return {
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "props": per_obj,
    }


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex = build_pbr_suite()
    mats = create_materials(tex)

    objs = [
        build_wallart_south_north_sea_rig(mats),
        build_wallart_north_loto_card(mats),
        build_deskprop_thermos_and_fluke(mats),
        build_deskprop_basalt_and_manuals(mats),
        build_bedprop_tartan_throw_folded(mats),
        build_shelftop_radio_and_spool(mats),
    ]

    metrics = measure_metrics(objs)
    print("=" * 78)
    print(f"[H1 B2 CAL MACLEOD] TOTAL TRIS : {metrics['total_tris']:,} (budget <= 12,000)")
    print(f"[H1 B2 CAL MACLEOD] MATERIALS  : {metrics['material_count']} (budget <= 6) -> {metrics['materials']}")
    for pname, info in metrics["props"].items():
        print(f"  - {pname:28s}: {info['tris']:5d} tris | min={info['bounds_godot_min']} max={info['bounds_godot_max']} size={info['size_godot']}")
    print("=" * 78)

    if metrics["total_tris"] > 12000:
        raise RuntimeError(f"Triangle budget exceeded: {metrics['total_tris']} > 12000!")
    if metrics["material_count"] > 6:
        raise RuntimeError(f"Material budget exceeded: {metrics['material_count']} > 6!")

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
    size_mb = round(os.path.getsize(OUT_GLB) / (1024 * 1024), 2)
    metrics["glb_path"] = OUT_GLB
    metrics["glb_size_mb"] = size_mb
    print(f"[H1 B2 CAL MACLEOD] Exported GLB -> {OUT_GLB} ({size_mb} MB)")

    if DEBUG_OUT_DIR:
        manifest_path = os.path.join(DEBUG_OUT_DIR, "metrics_h1_b2_cal.json")
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, indent=2)


if __name__ == "__main__":
    main()
