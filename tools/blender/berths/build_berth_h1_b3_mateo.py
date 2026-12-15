"""
build_berth_h1_b3_mateo.py — AAA Museum-Grade Hero Prop Pack for H1 Berth 3 (Mateo Delgado)
===========================================================================================
100% Pure Gemini Neon Pipeline: Blender 5.3.1 + Windows GDI+ 2K Procedural Art + NumPy PBR
Maps (ZERO AI image generation, ZERO external image downloads).

Exports:
  game/assets/props/berths/berth_h1_b3_mateo_props.glb

Top-Level Exported Nodes (Godot Y-up, +Z front, y_min=0.0 for resting desk/caddy props):
  1. HeroProp_TravelGuitar          — Sculpted 2.2 kg spruce & mahogany compact travel acoustic guitar
  2. HeroProp_GuitarWallBracket     — Separate PEEK & walnut wall cradle (stays visible when guitar leaves!)
  3. WallArt_South_CorpusChristi    — 0.48 x 0.36 m wood-framed Corpus Christi Bay postcard + pinned chord sheet
  4. WallArt_South_SabatierChart    — 0.58 x 0.38 m Sabatier Cryo-ISRU stoichiometry & loop placard
  5. DeskProp_HeadphonesAndLogbook  — Studio over-ear headphones on curved stand + open water logbook + pen
  6. DeskProp_BrickCoastersAndMug   — Pair of raw sintered Martian-brick coasters + terracotta mug + brass capo & picks
  7. Caddy_ToolRollAndWaterBottle   — Rolled canvas string/hex-key pouch + 1 L stainless bottle + desert slippers

Budgets Enforced:
  - Total triangles <= 12,000
  - Packed PBR materials <= 6
  - Zero lights or cameras in exported GLB
"""

import math
import os
import subprocess
import tempfile
import numpy as np
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_GLB = os.path.join(
    REPO_ROOT, "game", "assets", "props", "berths", "berth_h1_b3_mateo_props.glb"
)
SCRATCH_TEX_DIR = os.path.join(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6",
    "scratch",
    "berths_qa",
    "h1_b3_mateo",
    "textures",
)


# ---------------------------------------------------------------------------
# EMBEDDED WINDOWS GDI+ 2K ARTWORK GENERATOR (100% REPRODUCIBLE, ZERO AI GEN)
# ---------------------------------------------------------------------------
GDI_PS1_SCRIPT = r"""
param([string]$OutDir)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function New-Canvas([int]$w, [int]$h) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    return @{ bmp = $bmp; g = $g }
}

function Draw-TextAligned($g, [string]$txt, [string]$fontName, [float]$size, $style, $brush, [float]$x, [float]$y, $hAlign, $vAlign) {
    $f = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $sf = New-Object System.Drawing.StringFormat([System.Drawing.StringFormat]::GenericTypographic)
    $sf.Alignment = $hAlign
    $sf.LineAlignment = $vAlign
    $g.DrawString($txt, $f, $brush, [float]$x, [float]$y, $sf)
    $f.Dispose(); $sf.Dispose()
}

function Draw-Centered($g, [string]$txt, [string]$fontName, [float]$size, $style, $brush, [float]$cx, [float]$cy) {
    Draw-TextAligned $g $txt $fontName $size $style $brush $cx $cy ([System.Drawing.StringAlignment]::Center) ([System.Drawing.StringAlignment]::Center)
}

function Draw-Left($g, [string]$txt, [string]$fontName, [float]$size, $style, $brush, [float]$x, [float]$y) {
    Draw-TextAligned $g $txt $fontName $size $style $brush $x $y ([System.Drawing.StringAlignment]::Near) ([System.Drawing.StringAlignment]::Near)
}

function Draw-Arrow($g, $pen, $brush, [float]$x1, [float]$y1, [float]$x2, [float]$y2, [float]$headLen = 14.0) {
    $g.DrawLine($pen, $x1, $y1, $x2, $y2)
    if ($headLen -le 0.1) { return }
    $ang = [math]::Atan2($y2 - $y1, $x2 - $x1)
    $a1 = $ang + [math]::PI * 0.84
    $a2 = $ang - [math]::PI * 0.84
    $pts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF $x2, $y2),
        (New-Object System.Drawing.PointF ([float]($x2 + [math]::Cos($a1) * $headLen)), ([float]($y2 + [math]::Sin($a1) * $headLen))),
        (New-Object System.Drawing.PointF ([float]($x2 + [math]::Cos($a2) * $headLen)), ([float]($y2 + [math]::Sin($a2) * $headLen)))
    )
    $g.FillPolygon($brush, $pts)
}

$c = New-Canvas 2048 2048
$g = $c.g
$g.Clear([System.Drawing.Color]::FromArgb(255, 220, 210, 190))

# --- REGION 1: CORPUS CHRISTI BAY GOLDEN-HOUR SHRIMP BOATS & GULF PALMS POSTCARD ---
$st1 = $g.Save()
$g.SetClip((New-Object System.Drawing.RectangleF 0, 0, 1024, 768))
$brCard = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 224, 212, 188))
$g.FillRectangle($brCard, 0, 0, 1024, 768)

$px0 = 34; $py0 = 30; $pw = 956; $ph = 640
$stPhoto = $g.Save()
$g.SetClip((New-Object System.Drawing.RectangleF $px0, $py0, $pw, $ph))

$skyRect = New-Object System.Drawing.RectangleF $px0, $py0, $pw, 385
$skyGrad = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.PointF $px0, $py0),
    (New-Object System.Drawing.PointF $px0, ($py0 + 385)),
    [System.Drawing.Color]::FromArgb(255, 58, 98, 128),
    [System.Drawing.Color]::FromArgb(255, 226, 146, 72)
)
$cbSky = New-Object System.Drawing.Drawing2D.ColorBlend
$cbSky.Colors = @(
    [System.Drawing.Color]::FromArgb(255, 48, 86, 118),
    [System.Drawing.Color]::FromArgb(255, 108, 118, 122),
    [System.Drawing.Color]::FromArgb(255, 198, 124, 82),
    [System.Drawing.Color]::FromArgb(255, 228, 162, 78),
    [System.Drawing.Color]::FromArgb(255, 240, 198, 114)
)
$cbSky.Positions = @(0.0, 0.30, 0.62, 0.85, 1.0)
$skyGrad.InterpolationColors = $cbSky
$g.FillRectangle($skyGrad, $skyRect)

$cloudData = @(
    @(120, 108, 340, 26, 95, 248, 196, 146),
    @(480, 86, 390, 22, 85, 244, 182, 134),
    @(260, 165, 440, 20, 100, 252, 204, 142),
    @(590, 205, 360, 24, 110, 254, 194, 122),
    @(90, 245, 310, 18, 90, 250, 186, 124),
    @(370, 282, 420, 16, 105, 255, 214, 138)
)
foreach ($cd in $cloudData) {
    $brCl = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb($cd[4], $cd[5], $cd[6], $cd[7]))
    $g.FillEllipse($brCl, [float]$cd[0], [float]$cd[1], [float]$cd[2], [float]$cd[3])
    $brCl.Dispose()
}

$sunCx = 640.0; $sunCy = 358.0
for ($ri = 7; $ri -ge 1; $ri--) {
    $rad = 26.0 * $ri
    $a = [int](18 + (8 - $ri) * 24)
    $brS = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb($a, 255, 236, 174))
    $g.FillEllipse($brS, [float]($sunCx - $rad), [float]($sunCy - $rad), [float]($rad * 2), [float]($rad * 2))
    $brS.Dispose()
}
$brSunCore = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 255, 248, 214))
$g.FillEllipse($brSunCore, [float]($sunCx - 34), [float]($sunCy - 34), 68.0, 68.0)

$brHaze = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(145, 138, 106, 98))
$g.FillRectangle($brHaze, $px0, 396, $pw, 18)
$penBridge = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(140, 112, 86, 84), 3.0)
$penCable = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 120, 94, 90), 1.4)
$g.DrawLine($penBridge, 162, 408, 174, 336)
$g.DrawLine($penBridge, 186, 408, 174, 336)
$g.DrawLine($penBridge, 286, 408, 298, 336)
$g.DrawLine($penBridge, 310, 408, 298, 336)
$g.DrawLine($penBridge, 95, 386, 375, 386)
for ($ci = 1; $ci -le 5; $ci++) {
    $dx = $ci * 16
    $g.DrawLine($penCable, 174, 342, (174 - $dx), 386)
    $g.DrawLine($penCable, 174, 342, (174 + $dx), 386)
    $g.DrawLine($penCable, 298, 342, (298 - $dx), 386)
    $g.DrawLine($penCable, 298, 342, (298 + $dx), 386)
}

$watY = 412
$watH = ($py0 + $ph) - $watY
$watGrad = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.PointF $px0, $watY),
    (New-Object System.Drawing.PointF $px0, ($watY + $watH)),
    [System.Drawing.Color]::FromArgb(255, 224, 152, 92),
    [System.Drawing.Color]::FromArgb(255, 42, 74, 92)
)
$cbWat = New-Object System.Drawing.Drawing2D.ColorBlend
$cbWat.Colors = @(
    [System.Drawing.Color]::FromArgb(255, 232, 166, 98),
    [System.Drawing.Color]::FromArgb(255, 164, 122, 108),
    [System.Drawing.Color]::FromArgb(255, 76, 106, 118),
    [System.Drawing.Color]::FromArgb(255, 40, 68, 86)
)
$cbWat.Positions = @(0.0, 0.25, 0.62, 1.0)
$watGrad.InterpolationColors = $cbWat
$g.FillRectangle($watGrad, $px0, $watY, $pw, $watH)

$rng = New-Object System.Random(2035)
for ($wy = $watY + 4; $wy -lt ($py0 + $ph - 20); $wy += 7) {
    $t = ($wy - $watY) / [float]$watH
    $spread = 35.0 + $t * 170.0
    $ripW = 24.0 + $t * 92.0
    $off = ($rng.NextDouble() - 0.5) * $spread
    $alpha = [int](195 * (1.0 - $t * 0.55))
    $brRip = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb($alpha, 255, 224, 142))
    $g.FillRectangle($brRip, [float]($sunCx + $off - $ripW * 0.5), [float]$wy, [float]$ripW, [float](2.5 + $t * 2.2))
    $brRip.Dispose()
    $rx2 = $px0 + [float]($rng.NextDouble() * ($pw - 80))
    $brWav = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(55, 240, 188, 128))
    $g.FillRectangle($brWav, $rx2, [float]$wy, [float](35 + $rng.Next(60)), 2.0)
    $brWav.Dispose()
}

function Draw-ShrimpBoat($g, [float]$bx, [float]$by, [float]$sc, [int]$dir) {
    $brHull  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 46, 36, 36))
    $brCabin = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 224, 210, 192))
    $brTrim  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 166, 62, 46))
    $brWin   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220, 255, 206, 118))
    $penRig  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(235, 38, 30, 30), [float](3.2 * $sc))
    $penWire = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(185, 52, 40, 38), [float](1.6 * $sc))
    $brRefl  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(90, 34, 28, 30))

    $hullPts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF ($bx - 64 * $sc * $dir), ($by - 18 * $sc)),
        (New-Object System.Drawing.PointF ($bx + 72 * $sc * $dir), ($by - 26 * $sc)),
        (New-Object System.Drawing.PointF ($bx + 54 * $sc * $dir), ($by + 2 * $sc)),
        (New-Object System.Drawing.PointF ($bx - 56 * $sc * $dir), ($by + 2 * $sc))
    )
    $g.FillPolygon($brHull, $hullPts)
    $g.FillRectangle($brTrim, [float]($bx - 56 * $sc), [float]($by - 16 * $sc), [float](116 * $sc), [float](5.5 * $sc))
    $cx1 = $bx + (10 * $sc * $dir) - 24 * $sc
    $g.FillRectangle($brCabin, [float]$cx1, [float]($by - 50 * $sc), [float](48 * $sc), [float](30 * $sc))
    $g.FillRectangle($brTrim, [float]($cx1 - 3 * $sc), [float]($by - 54 * $sc), [float](54 * $sc), [float](6 * $sc))
    $g.FillRectangle($brWin, [float]($cx1 + 8 * $sc), [float]($by - 42 * $sc), [float](12 * $sc), [float](10 * $sc))
    $g.FillRectangle($brWin, [float]($cx1 + 25 * $sc), [float]($by - 42 * $sc), [float](12 * $sc), [float](10 * $sc))

    $mx = $bx - 12 * $sc * $dir
    $mTopY = $by - 122 * $sc
    $g.DrawLine($penRig, $mx, ($by - 16 * $sc), $mx, $mTopY)
    $g.DrawLine($penRig, ($mx - 14 * $sc), ($by - 16 * $sc), $mx, ($by - 102 * $sc))
    $g.DrawLine($penRig, ($mx + 14 * $sc), ($by - 16 * $sc), $mx, ($by - 102 * $sc))
    $g.DrawLine($penRig, $mx, ($by - 28 * $sc), ($mx - 76 * $sc), ($by - 94 * $sc))
    $g.DrawLine($penRig, $mx, ($by - 28 * $sc), ($mx + 68 * $sc), ($by - 90 * $sc))
    $g.DrawLine($penWire, $mx, $mTopY, ($mx - 76 * $sc), ($by - 94 * $sc))
    $g.DrawLine($penWire, $mx, $mTopY, ($mx + 68 * $sc), ($by - 90 * $sc))
    $g.DrawLine($penWire, $mx, $mTopY, ($bx + 64 * $sc * $dir), ($by - 24 * $sc))
    $g.DrawLine($penWire, $mx, $mTopY, ($bx - 60 * $sc * $dir), ($by - 18 * $sc))
    $g.DrawLine($penWire, ($mx - 58 * $sc), ($by - 78 * $sc), ($mx - 42 * $sc), ($by - 38 * $sc))
    $g.DrawLine($penWire, ($mx + 52 * $sc), ($by - 75 * $sc), ($mx + 38 * $sc), ($by - 38 * $sc))

    for ($ri = 0; $ri -lt 5; $ri++) {
        $rw = (118 - $ri * 16) * $sc
        $g.FillRectangle($brRefl, [float]($bx - $rw * 0.5), [float]($by + (5 + $ri * 6) * $sc), [float]$rw, [float](3.5 * $sc))
    }
    $brHull.Dispose(); $brCabin.Dispose(); $brTrim.Dispose(); $brWin.Dispose(); $penRig.Dispose(); $penWire.Dispose(); $brRefl.Dispose()
}

Draw-ShrimpBoat $g 498 486 1.05 1
Draw-ShrimpBoat $g 746 446 0.68 -1

$brShore = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 42, 30, 26))
$shorePts = [System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF $px0, ($py0 + $ph)),
    (New-Object System.Drawing.PointF $px0, 560),
    (New-Object System.Drawing.PointF 195, 578),
    (New-Object System.Drawing.PointF 335, 622),
    (New-Object System.Drawing.PointF 460, ($py0 + $ph))
)
$g.FillPolygon($brShore, $shorePts)

$brPile = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 52, 36, 28))
$g.FillRectangle($brPile, 818, 558, 172, 16)
foreach ($pxP in @(838, 886, 936, 976)) {
    $g.FillRectangle($brPile, $pxP, 540, 14, 130)
}

function Draw-GulfPalm($g, [float]$baseX, [float]$baseY, [float]$topX, [float]$topY, [float]$frondScale) {
    $penTrunk = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(250, 34, 24, 22), [float](18 * $frondScale))
    $penTrunk.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $penTrunk.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $ctrlX = ($baseX + $topX) * 0.5 - 32 * $frondScale
    $ctrlY = ($baseY + $topY) * 0.5
    $g.DrawBezier($penTrunk, $baseX, $baseY, $ctrlX, $ctrlY, $ctrlX, ($topY + 60), $topX, $topY)

    $penStem = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(248, 28, 24, 22), [float](5.5 * $frondScale))
    $penLeaf = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(238, 32, 28, 24), [float](3.0 * $frondScale))
    $angles = @(-2.65, -2.15, -1.65, -1.10, -0.55, -0.10, 0.38, 0.85, 2.75)
    foreach ($a in $angles) {
        $len = (105 + ([math]::Abs([math]::Sin($a * 2.1)) * 38)) * $frondScale
        $ex = $topX + [math]::Cos($a) * $len
        $ey = $topY + [math]::Sin($a) * $len + 36 * $frondScale
        $mx = $topX + [math]::Cos($a) * ($len * 0.52)
        $my = $topY + [math]::Sin($a) * ($len * 0.52) - 14 * $frondScale
        $g.DrawBezier($penStem, $topX, $topY, $mx, $my, $mx, $my, $ex, $ey)
        for ($fi = 2; $fi -le 9; $fi++) {
            $t = $fi / 10.0
            $fx = (1 - $t)*(1 - $t)*$topX + 2*(1 - $t)*$t*$mx + $t*$t*$ex
            $fy = (1 - $t)*(1 - $t)*$topY + 2*(1 - $t)*$t*$my + $t*$t*$ey
            $drop = (22 + 12 * [math]::Sin($t * [math]::PI)) * $frondScale
            $side = if ($ex -ge $topX) { 10 * $frondScale } else { -10 * $frondScale }
            $g.DrawLine($penLeaf, $fx, $fy, ($fx + $side), ($fy + $drop))
        }
    }
    $penTrunk.Dispose(); $penStem.Dispose(); $penLeaf.Dispose()
}

Draw-GulfPalm $g 112 670 198 205 1.18
Draw-GulfPalm $g 62 670 110 315 0.88
Draw-GulfPalm $g 942 670 882 268 0.92

$penGull = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(190, 56, 38, 34), 2.5)
foreach ($gl in @(@(410, 178, 14), @(448, 162, 11), @(562, 148, 10), @(780, 184, 12))) {
    $gx = $gl[0]; $gy = $gl[1]; $gs = $gl[2]
    $g.DrawArc($penGull, ($gx - $gs), $gy, $gs, ($gs * 0.6), 195, 145)
    $g.DrawArc($penGull, $gx, $gy, $gs, ($gs * 0.6), 200, 145)
}

$brFade = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(26, 245, 212, 162))
$g.FillRectangle($brFade, $px0, $py0, $pw, $ph)
$g.Restore($stPhoto)

$penPhotoBorder = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(165, 168, 146, 118), 3.0)
$g.DrawRectangle($penPhotoBorder, $px0, $py0, $pw, $ph)

$brInkBrown = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 82, 54, 40))
$brInkTeal  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(225, 34, 96, 104))
Draw-TextAligned $g "CORPUS CHRISTI BAY, TX" "Georgia" 26 ([System.Drawing.FontStyle]::Bold) $brInkBrown 42 714 ([System.Drawing.StringAlignment]::Near) ([System.Drawing.StringAlignment]::Center)
Draw-TextAligned $g "Gulf Shrimp Fleet at Golden Hour  ·  27.80°N, 97.40°W" "Georgia" 20 ([System.Drawing.FontStyle]::Italic) $brInkTeal 986 714 ([System.Drawing.StringAlignment]::Far) ([System.Drawing.StringAlignment]::Center)
$g.Restore($st1)

# --- REGION 2: SABATIER CRYO-ISRU STOICHIOMETRY & WATER LOOP PLACARD ---
$st2 = $g.Save()
$g.SetClip((New-Object System.Drawing.RectangleF 1024, 0, 1024, 768))
$brVellum = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 214, 206, 188))
$g.FillRectangle($brVellum, 1024, 0, 1024, 768)

$penGridMin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(35, 62, 98, 128), 1.0)
$penGridMaj = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(62, 54, 88, 118), 1.6)
for ($gx = 1048; $gx -lt 2024; $gx += 24) {
    $p = if ((($gx - 1048) % 96) -eq 0) { $penGridMaj } else { $penGridMin }
    $g.DrawLine($p, $gx, 24, $gx, 744)
}
for ($gy = 24; $gy -lt 744; $gy += 24) {
    $p = if ((($gy - 24) % 96) -eq 0) { $penGridMaj } else { $penGridMin }
    $g.DrawLine($p, 1048, $gy, 2024, $gy)
}

$brNavy   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 24, 46, 68))
$brTeal   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 28, 118, 112))
$brAmber  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 204, 116, 36))
$brRust   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 178, 56, 42))
$brWhite  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 248, 246, 240))
$brDark   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 26, 34, 42))
$brNoteBl = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(228, 26, 74, 152))
$brNoteRd = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(228, 174, 38, 34))

$penBorder = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 24, 46, 68), 4.0)
$g.DrawRectangle($penBorder, 1046, 22, 980, 724)
$g.FillRectangle($brNavy, 1046, 22, 980, 96)
$g.FillRectangle($brAmber, 1046, 118, 980, 8)

Draw-Left $g "MERIDIAN SITE SERVICES  ·  H1 B-02 ECLSS & PAD-SIDE ISRU" "Bahnschrift Condensed" 26 ([System.Drawing.FontStyle]::Bold) $brAmber 1072 34
Draw-Left $g "SABATIER CRYO-ISRU  ·  CO2 + 4H2 -> CH4 + 2H2O" "Franklin Gothic Demi Cond" 46 ([System.Drawing.FontStyle]::Regular) $brWhite 1072 64

$brStrip = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220, 232, 224, 206))
$g.FillRectangle($brStrip, 1068, 142, 936, 56)
$penThin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(180, 34, 56, 78), 2.0)
$g.DrawRectangle($penThin, 1068, 142, 936, 56)
Draw-Centered $g "Ru/Al2O3 CATALYST @ 380°C, 4.0 bar  |  ΔH = -165 kJ/mol  |  O2:CH4 = 3.55:1  |  PAD (+100, +310)" "Consolas" 15.5 ([System.Drawing.FontStyle]::Bold) $brDark 1536 170

function Draw-ProcNode($g, [float]$x, [float]$y, [float]$w, [float]$h, $hdrBrush, [string]$title, [string]$sub1, [string]$sub2) {
    $brBox = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(242, 250, 248, 242))
    $penBox = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 28, 44, 62), 2.8)
    $g.FillRectangle($brBox, $x, $y, $w, $h)
    $g.FillRectangle($hdrBrush, $x, $y, $w, 34)
    $g.DrawRectangle($penBox, $x, $y, $w, $h)
    $brW = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 250, 248, 242))
    $brD = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 28, 36, 44))
    Draw-Centered $g $title "Bahnschrift Condensed" 24 ([System.Drawing.FontStyle]::Bold) $brW ($x + $w * 0.5) ($y + 17)
    Draw-Centered $g $sub1 "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $brD ($x + $w * 0.5) ($y + 54)
    Draw-Centered $g $sub2 "Consolas" 15 ([System.Drawing.FontStyle]::Regular) $brD ($x + $w * 0.5) ($y + 78)
    $brBox.Dispose(); $penBox.Dispose(); $brW.Dispose(); $brD.Dispose()
}

Draw-ProcNode $g 1072 230 198 98 $brTeal  "1. RO / ION-EX" "ClO4- < 2 ppb"  "2x1000L CISTERN"
Draw-ProcNode $g 1318 230 198 98 $brTeal  "2. UPA DISTILL" "ROTARY VAPOR"   "88% BRINE REC."
Draw-ProcNode $g 1564 230 198 98 $brNavy  "3. PEM OGA"     "2H2O->2H2+O2"   "12 kg O2 / SOL"
Draw-ProcNode $g 1810 230 194 98 $brAmber "4. H2 CHX 95%"  "TRANSPIRATION"  "CONDENSATE RET."

Draw-ProcNode $g 1072 412 220 100 $brNavy  "MICRO-RODWELL"  "25m BURIED ICE" "MELT FEED +90,+316"
Draw-ProcNode $g 1356 412 276 100 $brRust  "SABATIER REACTOR" "CO2 + 4H2 -> CH4 + 2H2O" "H2O RECYCLE -> OGA"
Draw-ProcNode $g 1696 412 308 100 $brNavy  "CRYO DEPOT LOX/CH4" "LOX 90K | LCH4 111K" "26 m2 Z-93 RADIATOR"

$penPipeTeal  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 24, 124, 118), 4.5)
$penPipeAmber = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 206, 112, 28), 4.5)
$penPipeRust  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 178, 56, 42), 4.5)

Draw-Arrow $g $penPipeTeal  $brTeal  1270 279 1316 279 14
Draw-Arrow $g $penPipeTeal  $brTeal  1516 279 1562 279 14
Draw-Arrow $g $penPipeTeal  $brTeal  1762 279 1808 279 14
$g.DrawLine($penPipeTeal, 1907, 230, 1907, 208)
$g.DrawLine($penPipeTeal, 1907, 208, 1171, 208)
Draw-Arrow $g $penPipeTeal  $brTeal  1171 208 1171 228 13
Draw-Centered $g "95% RECLAIMED CONDENSATE RETURN LOOP (H2 AGRONOMY -> H1 RO)" "Consolas" 15 ([System.Drawing.FontStyle]::Bold) $brTeal 1536 218

Draw-Arrow $g $penPipeAmber $brAmber 1663 328 1663 376 0
$g.DrawLine($penPipeAmber, 1663, 376, 1546, 376)
Draw-Arrow $g $penPipeAmber $brAmber 1546 376 1546 410 14
Draw-Left $g "H2 FEED" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) $brAmber 1676 346

Draw-Arrow $g $penPipeTeal  $brTeal  1292 462 1354 462 14
Draw-Arrow $g $penPipeRust  $brRust  1632 462 1694 462 14
$g.DrawLine($penPipeTeal, 1442, 412, 1442, 362)
$g.DrawLine($penPipeTeal, 1442, 362, 1612, 362)
Draw-Arrow $g $penPipeTeal  $brTeal  1612 362 1612 330 13
Draw-Left $g "2H2O REC." "Consolas" 15 ([System.Drawing.FontStyle]::Bold) $brTeal 1350 374

$g.DrawLine($penThin, 1068, 536, 2004, 536)
Draw-Left $g "NOMINAL DAILY WATER & PROPELLANT BUDGET:" "Bahnschrift Condensed" 23 ([System.Drawing.FontStyle]::Bold) $brNavy 1072 548
Draw-Left $g "• Potable Cisterns (H1-CST-01):  2,000 L  |  Reserve >= 75%" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $brDark 1074 584
Draw-Left $g "• OGA O2 Production (H1-OGA-01): 12.0 kg/sol  (4.2 kWe avg)" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $brDark 1074 612
Draw-Left $g "• H2 CHX Transpiration Capture:  95.2%  (Harlan's NFT loop)" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $brDark 1074 640
Draw-Left $g "• Mars Atm CO2 Compressor:       95.3% CO2 -> 4.0 bar bed" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $brDark 1074 668
Draw-Left $g "• Brine Evap Cake (H1 West):     Perchlorate-locked drums" "Consolas" 17 ([System.Drawing.FontStyle]::Bold) $brDark 1074 696

$stNote = $g.Save()
$g.TranslateTransform(1820, 636)
$g.RotateTransform(-2.4)
$brSticky = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(250, 226, 204, 122))
$penSticky = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(210, 154, 128, 60), 2.5)
$g.FillRectangle($brSticky, -172, -88, 344, 176)
$g.DrawRectangle($penSticky, -172, -88, 344, 176)
Draw-Left $g "MATEO'S SHIFT NOTES:" "Segoe Print" 20 ([System.Drawing.FontStyle]::Bold) $brNoteRd -156 -76
Draw-Left $g "- 1 Airlock cycle = $ O2 lost!" "Segoe Print" 18 ([System.Drawing.FontStyle]::Bold) $brNoteRd -156 -40
Draw-Left $g "  CHECK H1/H2 SEALS!" "Segoe Print" 18 ([System.Drawing.FontStyle]::Bold) $brNoteRd -156 -10
Draw-Left $g "- Check UPA brine pH w/ Tessa" "Segoe Print" 18 ([System.Drawing.FontStyle]::Regular) $brNoteBl -156 22
Draw-Left $g "- Jam session Fri 20:00 Lounge!" "Segoe Print" 18 ([System.Drawing.FontStyle]::Regular) $brNoteBl -156 54
$g.Restore($stNote)

foreach ($cp in @(@(1062, 38), @(2010, 38), @(1062, 730), @(2010, 730))) {
    $g.FillEllipse($brNavy, [float]($cp[0] - 8), [float]($cp[1] - 8), 16.0, 16.0)
}
$g.Restore($st2)

# --- REGION 3: PINNED ACOUSTIC GUITAR CHORD SHEET ---
$st3 = $g.Save()
$g.SetClip((New-Object System.Drawing.RectangleF 0, 768, 768, 1024))
$brPaper = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 218, 208, 186))
$g.FillRectangle($brPaper, 0, 768, 768, 1024)

$penRule = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(105, 86, 122, 154), 2.0)
$penMargin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 176, 68, 64), 2.6)
for ($ry = 860; $ry -lt 1760; $ry += 36) { $g.DrawLine($penRule, 24, $ry, 744, $ry) }
$g.DrawLine($penMargin, 96, 768, 96, 1792)

$brPencil = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(238, 38, 42, 48))
Draw-Centered $g "CORPUS CHRISTI SUNSET" "Segoe Print" 40 ([System.Drawing.FontStyle]::Bold) $brPencil 408 818
Draw-Centered $g "Travel Acoustic  ·  Capo 2  ·  78 BPM  ·  H1 Lounge" "Segoe Print" 22 ([System.Drawing.FontStyle]::Regular) $brNoteBl 408 866

function Draw-ChordBox($g, [float]$cx, [float]$cy, [string]$name, [int[]]$frets) {
    $w = 110.0; $h = 128.0
    $x0 = $cx - $w * 0.5; $y0 = $cy
    $penNut  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 28, 30, 34), 6.0)
    $penWire = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(220, 42, 46, 52), 2.2)
    $brDot   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 28, 34, 42))
    Draw-Centered $g $name "Bahnschrift Condensed" 32 ([System.Drawing.FontStyle]::Bold) $brDot $cx ($y0 - 28)
    $g.DrawLine($penNut, $x0, $y0, ($x0 + $w), $y0)
    for ($fi = 1; $fi -le 4; $fi++) { $fy = $y0 + $fi * ($h / 4.0); $g.DrawLine($penWire, $x0, $fy, ($x0 + $w), $fy) }
    for ($si = 0; $si -lt 6; $si++) {
        $sx = $x0 + $si * ($w / 5.0)
        $g.DrawLine($penWire, $sx, $y0, $sx, ($y0 + $h))
        $fr = $frets[$si]
        if ($fr -gt 0) {
            $dy = $y0 + ($fr - 0.5) * ($h / 4.0)
            $g.FillEllipse($brDot, [float]($sx - 9), [float]($dy - 9), 18.0, 18.0)
        } elseif ($fr -eq 0) {
            $g.DrawEllipse($penWire, [float]($sx - 6), [float]($y0 - 16), 12.0, 12.0)
        } else {
            Draw-Centered $g "x" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) $brDot $sx ($y0 - 10)
        }
    }
    $penNut.Dispose(); $penWire.Dispose(); $brDot.Dispose()
}

Draw-ChordBox $g 186 968 "G"     @(3, 2, 0, 0, 3, 3)
Draw-ChordBox $g 346 968 "Em7"   @(0, 2, 2, 0, 3, 3)
Draw-ChordBox $g 506 968 "Cadd9" @(-1, 3, 2, 0, 3, 3)
Draw-ChordBox $g 656 968 "D/F#"  @(2, 0, 0, 2, 3, 2)

Draw-Left $g "STRUM:  D  -  D  U  -  U  D  U   (warm palm mute)" "Segoe Print" 24 ([System.Drawing.FontStyle]::Bold) $brNoteRd 116 1142
Draw-Left $g "[VERSE]  G  ->  Em7  ->  Cadd9  ->  D/F#" "Segoe Print" 24 ([System.Drawing.FontStyle]::Bold) $brPencil 116 1212
Draw-Left $g "  Red dust settles past the eastern ridge," "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brPencil 116 1262
Draw-Left $g "  Long way south from the harbor bridge..." "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brPencil 116 1304
Draw-Left $g "[CHORUS] Cadd9  ->  G  ->  D/F#  ->  Em7" "Segoe Print" 24 ([System.Drawing.FontStyle]::Bold) $brNoteBl 116 1368
Draw-Left $g "  Hold the loop steady, let the water run," "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brPencil 116 1418
Draw-Left $g "  Blue sunset fading under Arcadia's sun." "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brPencil 116 1460

$penTab = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(185, 58, 62, 68), 1.8)
$tabY0 = 1546
for ($ti = 0; $ti -lt 6; $ti++) { $ty = $tabY0 + $ti * 24; $g.DrawLine($penTab, 120, $ty, 718, $ty) }
Draw-Left $g "e|---3-------3-------3-------2---|" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brPencil 124 1532
Draw-Left $g "B|---3---3---3---3---3---3---3---|" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brPencil 124 1556
Draw-Left $g "G|-----0-------0-------0---2-----|" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brPencil 124 1580
Draw-Left $g "D|-----------------2-----0-------|" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brPencil 124 1604
Draw-Left $g "A|-------2-------3---------------|" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brPencil 124 1628
Draw-Left $g "E|-3-------0---------------------|" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brPencil 124 1652
Draw-Left $g "* Remember extra phosphor-bronze .012 set in caddy!" "Segoe Print" 21 ([System.Drawing.FontStyle]::Italic) $brNoteRd 116 1716
$g.Restore($st3)

# --- REGION 4: OPEN SPIRAL-BOUND WATER MASS-BALANCE LOGBOOK SPREAD ---
$st4 = $g.Save()
$g.SetClip((New-Object System.Drawing.RectangleF 768, 768, 1280, 1280))
$brLedger = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 218, 210, 192))
$g.FillRectangle($brLedger, 768, 768, 1280, 1280)

$spGrad = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.PointF 1368, 768),
    (New-Object System.Drawing.PointF 1448, 768),
    [System.Drawing.Color]::FromArgb(0, 60, 52, 42),
    [System.Drawing.Color]::FromArgb(0, 60, 52, 42)
)
$cbSp = New-Object System.Drawing.Drawing2D.ColorBlend
$cbSp.Colors = @(
    [System.Drawing.Color]::FromArgb(0, 60, 52, 42),
    [System.Drawing.Color]::FromArgb(95, 52, 44, 34),
    [System.Drawing.Color]::FromArgb(0, 60, 52, 42)
)
$cbSp.Positions = @(0.0, 0.5, 1.0)
$spGrad.InterpolationColors = $cbSp
$g.FillRectangle($spGrad, 1368, 768, 80, 1280)

$penLogGrid = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(52, 72, 128, 124), 1.4)
for ($lx = 792; $lx -lt 2024; $lx += 32) { $g.DrawLine($penLogGrid, $lx, 800, $lx, 2016) }
for ($ly = 800; $ly -lt 2016; $ly += 32) { $g.DrawLine($penLogGrid, 792, $ly, 2024, $ly) }

$brHole = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 52, 48, 44))
for ($hy = 836; $hy -lt 2000; $hy += 82) {
    $g.FillEllipse($brHole, 1384, ($hy - 8), 16, 16)
    $g.FillEllipse($brHole, 1416, ($hy - 8), 16, 16)
}

$g.FillRectangle($brTeal, 804, 814, 560, 54)
Draw-Centered $g "H1/H2 WATER MASS-BALANCE LOG" "Bahnschrift Condensed" 32 ([System.Drawing.FontStyle]::Bold) $brWhite 1084 841
Draw-Left $g "LEAD: M. DELGADO  |  UNIT: H1 B-02 ECLSS" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $brDark 812 884
Draw-Left $g "SOL   RO(L)  UPA%  CHX%   OGA(kg)  NET" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $brNavy 812 932
$g.DrawLine($penBorder, 808, 962, 1364, 962)

$rows = @(
    @("112", "148.2", "87.8", "94.9", "11.9", "+0.8"),
    @("113", "151.0", "88.2", "95.3", "12.1", "+1.2"),
    @("114", "146.5", "88.0", "95.1", "12.0", "+0.9"),
    @("115", "154.8", "88.6", "95.6", "12.2", "+1.5"),
    @("116", "149.4", "88.1", "95.0", "11.8", "+0.7"),
    @("117", "152.1", "88.4", "95.4", "12.0", "+1.4"),
    @("118", "150.6", "88.5", "95.5", "12.1", "+1.6")
)
$ry = 982
foreach ($r in $rows) {
    $line = "{0}   {1}  {2}  {3}   {4}    {5}" -f $r[0], $r[1], $r[2], $r[3], $r[4], $r[5]
    Draw-Left $g $line "Segoe Print" 21 ([System.Drawing.FontStyle]::Regular) $brNoteBl 812 $ry
    $ry += 56
}
$g.DrawLine($penThin, 808, 1396, 1364, 1396)
Draw-Left $g "CISTERN A: 962 L   CISTERN B: 948 L" "Consolas" 22 ([System.Drawing.FontStyle]::Bold) $brTeal 814 1420
Draw-Left $g "PAD SABATIER H2O RECOVERY: +2.1 L/SOL" "Consolas" 20 ([System.Drawing.FontStyle]::Bold) $brRust 814 1466
Draw-Left $g "Note: Harlan's H2 lettuce racks" "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brNoteBl 816 1536
Draw-Left $g "transpiration condensate super clean!" "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brNoteBl 816 1580
Draw-Left $g "EC < 18 uS/cm after polishing bed." "Segoe Print" 23 ([System.Drawing.FontStyle]::Regular) $brNoteBl 816 1624
Draw-Left $g "Check Rodwell #2 melt-head Friday." "Segoe Print" 23 ([System.Drawing.FontStyle]::Bold) $brNoteRd 816 1700
Draw-Left $g "Perchlorate RO reject -> Drum #4 OK" "Segoe Print" 22 ([System.Drawing.FontStyle]::Regular) $brDark 816 1756

$g.FillRectangle($brNavy, 1456, 814, 554, 54)
Draw-Centered $g "CHX CONDENSATE & SABATIER TREND" "Bahnschrift Condensed" 31 ([System.Drawing.FontStyle]::Bold) $brWhite 1733 841

$pxA = 1500; $pyA = 1280; $pxB = 1986; $pyB = 924
$penAxis = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(240, 32, 42, 54), 3.5)
$g.DrawLine($penAxis, $pxA, $pyB, $pxA, $pyA)
$g.DrawLine($penAxis, $pxA, $pyA, $pxB, $pyA)
$penDash = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(200, 184, 56, 42), 2.5)
$penDash.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
$g.DrawLine($penDash, $pxA, 1020, $pxB, 1020)
Draw-Left $g "95% TARGET" "Consolas" 18 ([System.Drawing.FontStyle]::Bold) $brNoteRd 1848 994

$penCurve = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 24, 118, 112), 5.0)
$ptsPlot = [System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF 1528, 1140),
    (New-Object System.Drawing.PointF 1602, 1076),
    (New-Object System.Drawing.PointF 1676, 1054),
    (New-Object System.Drawing.PointF 1750, 1004),
    (New-Object System.Drawing.PointF 1824, 1030),
    (New-Object System.Drawing.PointF 1898, 988),
    (New-Object System.Drawing.PointF 1966, 972)
)
$g.DrawLines($penCurve, $ptsPlot)
foreach ($pt in $ptsPlot) { $g.FillEllipse($brTeal, [float]($pt.X - 7), [float]($pt.Y - 7), 14.0, 14.0) }
Draw-Left $g "SOL 112       114       116       118" "Consolas" 18 ([System.Drawing.FontStyle]::Bold) $brDark 1506 1296

Draw-Left $g "PAD-SIDE SABATIER CHECKLIST:" "Bahnschrift Condensed" 26 ([System.Drawing.FontStyle]::Bold) $brNavy 1468 1366
Draw-Left $g "[x] LOX Sphere 1 & 2 subcool: 90.2 K" "Segoe Print" 22 ([System.Drawing.FontStyle]::Regular) $brNoteBl 1472 1412
Draw-Left $g "[x] LCH4 Tank pressure: 3.1 bar" "Segoe Print" 22 ([System.Drawing.FontStyle]::Regular) $brNoteBl 1472 1456
Draw-Left $g "[x] 26 m2 Z-93 glycol valves: OPEN" "Segoe Print" 22 ([System.Drawing.FontStyle]::Regular) $brNoteBl 1472 1500
Draw-Left $g "[ ] Replace OGA desiccant cart Sol 125" "Segoe Print" 22 ([System.Drawing.FontStyle]::Bold) $brNoteRd 1472 1544

$penSketch = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(200, 42, 74, 128), 3.0)
$g.DrawEllipse($penSketch, 1848, 1786, 98, 108)
$g.DrawEllipse($penSketch, 1862, 1726, 70, 74)
$g.DrawEllipse($penSketch, 1880, 1778, 34, 34)
$g.DrawRectangle($penSketch, 1887, 1648, 20, 82)
$g.DrawRectangle($penSketch, 1881, 1620, 32, 28)
Draw-Left $g "New bridge pins?" "Segoe Print" 20 ([System.Drawing.FontStyle]::Italic) $brNoteBl 1640 1774
Draw-Left $g "Picks on brick coaster!" "Segoe Print" 20 ([System.Drawing.FontStyle]::Italic) $brNoteBl 1584 1824
$g.Restore($st4)

$c.bmp.Save("$OutDir\artwork_albedo_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$c.g.Dispose(); $c.bmp.Dispose()

# --- DECALS: ABALONE ROSETTE + WATER BOTTLE BADGE ---
$d = New-Canvas 1024 1024
$dg = $d.g
$dg.Clear([System.Drawing.Color]::FromArgb(0, 0, 0, 0))

$rcx = 256.0; $rcy = 512.0
$penRosDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(250, 26, 18, 14), 5.0)
$penRosGold = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 224, 192, 128), 4.0)
$penRosTeal = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(235, 76, 166, 154), 10.0)
$dg.DrawEllipse($penRosDark, ($rcx - 134), ($rcy - 134), 268, 268)
$dg.DrawEllipse($penRosGold, ($rcx - 127), ($rcy - 127), 254, 254)
$dg.DrawEllipse($penRosTeal, ($rcx - 116), ($rcy - 116), 232, 232)
$dg.DrawEllipse($penRosGold, ($rcx - 104), ($rcy - 104), 208, 208)
$dg.DrawEllipse($penRosDark, ($rcx - 98),  ($rcy - 98),  196, 196)
$penTick = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(220, 244, 226, 184), 2.4)
for ($ai = 0; $ai -lt 72; $ai++) {
    $ang = $ai * [math]::PI * 2.0 / 72.0
    $x1 = $rcx + [math]::Cos($ang) * 109.0
    $y1 = $rcy + [math]::Sin($ang) * 109.0
    $x2 = $rcx + [math]::Cos($ang + 0.05) * 122.0
    $y2 = $rcy + [math]::Sin($ang + 0.05) * 122.0
    $dg.DrawLine($penTick, [float]$x1, [float]$y1, [float]$x2, [float]$y2)
}

$brBadgeW = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 236, 232, 220))
$penBadge = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 236, 232, 220), 3.0)
$dropPath = New-Object System.Drawing.Drawing2D.GraphicsPath
$dropPath.AddBezier(768, 396, 768, 396, 738, 446, 738, 466)
$dropPath.AddArc(738, 436, 60, 60, 180, -180)
$dropPath.AddBezier(798, 466, 798, 446, 768, 396, 768, 396)
$dg.FillPath($brBadgeW, $dropPath)
Draw-Centered $dg "H1-WTR // ECLSS" "Bahnschrift Condensed" 26 ([System.Drawing.FontStyle]::Bold) $brBadgeW 768 538
Draw-Centered $dg "M. DELGADO · 1.0L" "Consolas" 16 ([System.Drawing.FontStyle]::Bold) $brBadgeW 768 574
$dg.DrawLine($penBadge, 686, 514, 850, 514)
$dg.DrawLine($penBadge, 686, 594, 850, 594)

$d.bmp.Save("$OutDir\decals_1k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$d.g.Dispose(); $d.bmp.Dispose()
"""


# ---------------------------------------------------------------------------
# PROCEDURAL NUMPY PBR TEXTURE & NORMAL MAP ENGINE (6 PACKED MATERIALS)
# ---------------------------------------------------------------------------
def _ensure_gdi_art(tex_dir: str):
    os.makedirs(tex_dir, exist_ok=True)
    ps1_path = os.path.join(tex_dir, "_gen_mateo_gdi.ps1")
    with open(ps1_path, "w", encoding="utf-8-sig") as f:
        f.write(GDI_PS1_SCRIPT)
    res = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1_path, "-OutDir", tex_dir],
        capture_output=True,
        text=True,
        check=True,
    )
    if res.stdout.strip():
        print("[GDI+]", res.stdout.strip())


def _hash_noise_2d(h: int, w: int, scale_y: float, scale_x: float, seed: int) -> np.ndarray:
    """Fast tileable bilinear value noise in [0, 1] using pure NumPy."""
    rng = np.random.default_rng(seed)
    gh = max(2, int(round(scale_y)))
    gw = max(2, int(round(scale_x)))
    grid = rng.random((gh, gw), dtype=np.float32)
    ys = np.linspace(0.0, gh, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0.0, gw, w, endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32) % gh
    x0 = np.floor(xs).astype(np.int32) % gw
    y1 = (y0 + 1) % gh
    x1 = (x0 + 1) % gw
    fy = (ys - np.floor(ys))[:, None]
    fx = (xs - np.floor(xs))[None, :]
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]
    return (c00 * (1 - fx) + c10 * fx) * (1 - fy) + (c01 * (1 - fx) + c11 * fx) * fy


def _fbm(h: int, w: int, sy: float, sx: float, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for i in range(octaves):
        acc += amp * _hash_noise_2d(h, w, sy * (2 ** i), sx * (2 ** i), seed + i * 97)
        norm += amp
        amp *= 0.5
    return acc / max(1e-6, norm)


def _height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert [0,1] heightmap to OpenGL tangent-space normal RGBA in [0,1]."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = -gy  # Blender/glTF OpenGL +Y up normal map (image buffer row 0 is bottom in bpy.data.images!)
    nz = np.ones_like(height)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgba = np.empty((height.shape[0], height.shape[1], 4), dtype=np.float32)
    rgba[..., 0] = nx * inv_l * 0.5 + 0.5
    rgba[..., 1] = ny * inv_l * 0.5 + 0.5
    rgba[..., 2] = nz * inv_l * 0.5 + 0.5
    rgba[..., 3] = 1.0
    return rgba


def _np_to_blender_image(name: str, rgba: np.ndarray, is_srgb: bool = True) -> bpy.types.Image:
    """Create a packed Blender Image from (H, W, 4) float32 array (row 0 = bottom, V=0)."""
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
    img.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).astype(np.float32).ravel())
    img.pack()
    return img


def _load_png_as_np(path: str) -> np.ndarray:
    """Load PNG via Blender Image API into (H, W, 4) float32 array (row 0 = bottom, V=0)."""
    tmp = bpy.data.images.load(path, check_existing=False)
    w, h = tmp.size
    arr = np.empty(h * w * 4, dtype=np.float32)
    tmp.pixels.foreach_get(arr)
    bpy.data.images.remove(tmp)
    return arr.reshape((h, w, 4))


def _srgb_to_arr(rgb_tuple):
    return np.array(rgb_tuple, dtype=np.float32)


def _get_or_create_gltf_ao_group():
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def _make_pbr_mat(name: str, img_alb, img_orm, img_nrm, normal_str: float = 0.85, double_sided: bool = False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    n_alb = nt.nodes.new("ShaderNodeTexImage")
    n_alb.image = img_alb
    nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

    n_orm = nt.nodes.new("ShaderNodeTexImage")
    n_orm.image = img_orm
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    ao_grp = nt.nodes.new("ShaderNodeGroup")
    ao_grp.node_tree = _get_or_create_gltf_ao_group()
    nt.links.new(sep.outputs["Red"], ao_grp.inputs["Occlusion"])

    n_nrm = nt.nodes.new("ShaderNodeTexImage")
    n_nrm.image = img_nrm
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = normal_str
    nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_all_6_materials(tex_dir: str) -> dict:
    """Synthesize all 6 packed PBR materials (Albedo + ORM + Normal)."""
    _ensure_gdi_art(tex_dir)
    art_np = _load_png_as_np(os.path.join(tex_dir, "artwork_albedo_2k.png"))
    decals_np = _load_png_as_np(os.path.join(tex_dir, "decals_1k.png"))

    # =========================================================================
    # MAT 1: Mat_GuitarWood_2K (1024x1024 quadrants: TL Spruce Soundboard+Rosette,
    #        TR Satin Honduran Mahogany, BL Dark Indian Rosewood, BR Cream Maple/Bone)
    # =========================================================================
    N = 1024
    half = N // 2
    alb = np.ones((N, N, 4), dtype=np.float32)
    orm = np.ones((N, N, 4), dtype=np.float32)  # R=AO, G=Rough, B=Metal
    hgt = np.full((N, N), 0.5, dtype=np.float32)

    # Quadrant TL (V in [0.5..1.0], U in [0.0..0.5] -> rows [half:N], cols [0:half]):
    # Bookmatched Sitka spruce acoustic soundboard with fine vertical grain & warm sunburst!
    ys, xs = np.mgrid[0:half, 0:half].astype(np.float32) / float(half)
    # Mirror-bookmatched grain across U center (xs = 0.5)
    xm = np.abs(xs - 0.5) * 2.0
    spruce_f = _fbm(half, half, 6, 42, 4, 101)
    spruce_silk = np.sin(xs * 260.0 + spruce_f * 4.5) * 0.5 + 0.5
    spruce_med = _fbm(half, half, 18, 6, 3, 107)
    # Rich warm golden-amber aged Sitka spruce with vintage sunburst perimeter shading!
    rad_sb = np.sqrt(((xs - 0.5) * 1.15) ** 2 + ((ys - 0.45) * 1.05) ** 2)
    sunburst = np.clip((rad_sb - 0.28) / 0.36, 0.0, 1.0) ** 1.55
    c_sp_light = _srgb_to_arr((0.76, 0.55, 0.28))
    c_sp_grain = _srgb_to_arr((0.60, 0.39, 0.17))
    c_sp_edge  = _srgb_to_arr((0.30, 0.13, 0.05))
    sp_col = c_sp_light * (1.0 - 0.34 * spruce_silk[..., None]) + c_sp_grain * (0.34 * spruce_silk[..., None])
    sp_col = sp_col * (0.93 + 0.12 * spruce_med[..., None])
    sp_col = sp_col * (1.0 - 0.58 * sunburst[..., None]) + c_sp_edge * (0.58 * sunburst[..., None])

    # Composite GDI+ abalone/herringbone rosette onto soundboard center (xs=0.5, ys=0.635)!
    # Rosette in decals_np is left half (cols 0:512, rows 0:1024 -> centered at col 256, row 512)
    ros_crop = decals_np[256:768, 0:512, :]  # 512x512 centered
    # Map rosette onto soundboard region around (cx=256, cy=int(half*0.64)) at radius ~95 px
    r_sz = 236
    ry0 = int(half * 0.64) - r_sz // 2
    rx0 = half // 2 - r_sz // 2
    idx_r = np.linspace(0, 511, r_sz).astype(np.int32)
    ros_small = ros_crop[idx_r[:, None], idx_r[None, :], :]
    ra = ros_small[..., 3:4]
    y_sl = slice(max(0, ry0), min(half, ry0 + r_sz))
    x_sl = slice(max(0, rx0), min(half, rx0 + r_sz))
    sy_sl = slice(max(0, -ry0), max(0, -ry0) + (y_sl.stop - y_sl.start))
    sx_sl = slice(max(0, -rx0), max(0, -rx0) + (x_sl.stop - x_sl.start))
    sp_col[y_sl, x_sl] = sp_col[y_sl, x_sl] * (1.0 - ra[sy_sl, sx_sl]) + ros_small[sy_sl, sx_sl, :3] * ra[sy_sl, sx_sl]

    # Subtle tortoiseshell acoustic teardrop pickguard to lower-right of sound hole!
    pg_dx = (xs - 0.68) / 0.14
    pg_dy = (ys - 0.44) / 0.21
    # Carved cutout around rosette
    d_hole = np.sqrt((xs - 0.5) ** 2 + (ys - 0.64) ** 2)
    pg_mask = ((pg_dx ** 2 + pg_dy ** 2) < 1.0) & (d_hole > 0.175) & (xs > 0.53)
    tort_n = _fbm(half, half, 14, 14, 4, 131)
    tort_col = _srgb_to_arr((0.14, 0.04, 0.02)) * (1.0 - tort_n[..., None]) + _srgb_to_arr((0.46, 0.16, 0.05)) * (tort_n[..., None] ** 1.6)
    sp_col[pg_mask] = tort_col[pg_mask]

    alb[half:N, 0:half, :3] = sp_col
    orm[half:N, 0:half, 0] = 0.96
    orm[half:N, 0:half, 1] = np.where(pg_mask, 0.16, 0.28 + 0.06 * spruce_silk)  # warm satin-gloss lacquer!
    orm[half:N, 0:half, 2] = 0.0
    hgt[half:N, 0:half] = 0.5 + 0.06 * spruce_silk + np.where(pg_mask, 0.10, 0.0)

    # Quadrant TR (V in [0.5..1.0], U in [0.5..1.0]): Satin Honduran Mahogany / Walnut
    mah_f = _fbm(half, half, 8, 28, 4, 201)
    mah_ring = np.sin(xs * 85.0 + mah_f * 9.0) * 0.5 + 0.5
    mah_pore = _fbm(half, half, 45, 16, 3, 209)
    mah_col = _srgb_to_arr((0.36, 0.16, 0.08)) * (1.0 - 0.42 * mah_ring[..., None]) + _srgb_to_arr((0.20, 0.08, 0.04)) * (0.42 * mah_ring[..., None])
    mah_col *= (0.88 + 0.18 * mah_pore[..., None])
    alb[half:N, half:N, :3] = mah_col
    orm[half:N, half:N, 0] = 0.94
    orm[half:N, half:N, 1] = 0.34 + 0.08 * (1.0 - mah_pore)
    orm[half:N, half:N, 2] = 0.0
    hgt[half:N, half:N] = 0.5 + 0.08 * mah_ring + 0.05 * mah_pore

    # Quadrant BL (V in [0.0..0.5], U in [0.0..0.5]): Dark Oiled Indian Rosewood (fretboard, bridge)
    ros_f = _fbm(half, half, 10, 32, 4, 301)
    ros_stripe = np.sin(xs * 64.0 + ros_f * 7.5) * 0.5 + 0.5
    ros_col = _srgb_to_arr((0.13, 0.07, 0.05)) * (1.0 - 0.45 * ros_stripe[..., None]) + _srgb_to_arr((0.06, 0.03, 0.02)) * (0.45 * ros_stripe[..., None])
    alb[0:half, 0:half, :3] = ros_col
    orm[0:half, 0:half, 0] = 0.92
    orm[0:half, 0:half, 1] = 0.46 + 0.10 * ros_stripe
    orm[0:half, 0:half, 2] = 0.0
    hgt[0:half, 0:half] = 0.5 + 0.10 * ros_stripe

    # Quadrant BR (V in [0.0..0.5], U in [0.5..1.0]): Cream Maple Binding / Bone Nut & Saddle / Warm Driftwood
    map_f = _fbm(half, half, 10, 22, 3, 401)
    map_col = _srgb_to_arr((0.88, 0.80, 0.64)) * (0.92 + 0.10 * map_f[..., None])
    alb[0:half, half:N, :3] = map_col
    orm[0:half, half:N, 0] = 0.97
    orm[0:half, half:N, 1] = 0.32 + 0.06 * map_f
    orm[0:half, half:N, 2] = 0.0
    hgt[0:half, half:N] = 0.5 + 0.04 * map_f

    mat_wood = _make_pbr_mat(
        "Mat_GuitarWood_2K",
        _np_to_blender_image("Tex_GuitarWood_Alb", alb, True),
        _np_to_blender_image("Tex_GuitarWood_ORM", orm, False),
        _np_to_blender_image("Tex_GuitarWood_Nrm", _height_to_normal(hgt, 2.2), False),
        normal_str=0.65,
    )

    # =========================================================================
    # MAT 2: Mat_ArtworkPrints_2K (2048x2048 GDI+ Albedo + 1024x1024 Paper Grain ORM/Nrm)
    # =========================================================================
    paper_n = _fbm(512, 512, 48, 48, 4, 501)
    art_orm = np.ones((512, 512, 4), dtype=np.float32)
    art_orm[..., 0] = 0.98
    art_orm[..., 1] = 0.68 + 0.10 * paper_n  # matte archival paper / semi-gloss laminated chart
    # Make top-right Sabatier laminated chart slightly glossier (rows 256..512, cols 256..512)
    art_orm[320:512, 256:512, 1] = 0.34 + 0.06 * paper_n[320:512, 256:512]
    art_orm[..., 2] = 0.0
    mat_art = _make_pbr_mat(
        "Mat_ArtworkPrints_2K",
        _np_to_blender_image("Tex_ArtworkPrints_Alb", art_np, True),
        _np_to_blender_image("Tex_ArtworkPrints_ORM", art_orm, False),
        _np_to_blender_image("Tex_ArtworkPrints_Nrm", _height_to_normal(paper_n, 1.4), False),
        normal_str=0.30,
        double_sided=True,
    )

    # =========================================================================
    # MAT 3: Mat_Metals_2K (512x512 4 quadrants: TL Brushed Stainless,
    #        TR Polished Chrome/Nickel, BL Aged Brushed Brass/Bronze, BR Anodized Gunmetal)
    # =========================================================================
    M = 512
    mh = M // 2
    m_alb = np.ones((M, M, 4), dtype=np.float32)
    m_orm = np.ones((M, M, 4), dtype=np.float32)
    m_hgt = np.full((M, M), 0.5, dtype=np.float32)
    brush = _fbm(mh, mh, 4, 72, 3, 601)
    fine = _fbm(mh, mh, 32, 32, 3, 613)

    # TL: Brushed Aerospace Stainless Steel
    m_alb[mh:M, 0:mh, :3] = _srgb_to_arr((0.76, 0.78, 0.80)) * (0.93 + 0.10 * brush[..., None])
    m_orm[mh:M, 0:mh, 0] = 0.96
    m_orm[mh:M, 0:mh, 1] = 0.24 + 0.10 * brush
    m_orm[mh:M, 0:mh, 2] = 0.96
    m_hgt[mh:M, 0:mh] = 0.5 + 0.08 * brush

    # TR: Polished Chrome / Nickel-Silver (tuners, frets, TRS collar)
    m_alb[mh:M, mh:M, :3] = _srgb_to_arr((0.88, 0.89, 0.91)) * (0.96 + 0.04 * fine[..., None])
    m_orm[mh:M, mh:M, 0] = 0.98
    m_orm[mh:M, mh:M, 1] = 0.11 + 0.04 * fine
    m_orm[mh:M, mh:M, 2] = 0.99
    m_hgt[mh:M, mh:M] = 0.5 + 0.02 * fine

    # BL: Warm Brushed Brass & Phosphor-Bronze (capo, strings, buckles, pushpins, TRS plug)
    m_alb[0:mh, 0:mh, :3] = _srgb_to_arr((0.84, 0.65, 0.30)) * (0.90 + 0.14 * brush[..., None])
    m_orm[0:mh, 0:mh, 0] = 0.95
    m_orm[0:mh, 0:mh, 1] = 0.22 + 0.12 * brush
    m_orm[0:mh, 0:mh, 2] = 0.94
    m_hgt[0:mh, 0:mh] = 0.5 + 0.07 * brush

    # BR: Anodized Matte Dark Gunmetal Aluminum (headphone cups, Sabatier frame)
    m_alb[0:mh, mh:M, :3] = _srgb_to_arr((0.18, 0.20, 0.23)) * (0.92 + 0.12 * fine[..., None])
    m_orm[0:mh, mh:M, 0] = 0.94
    m_orm[0:mh, mh:M, 1] = 0.36 + 0.08 * fine
    m_orm[0:mh, mh:M, 2] = 0.82
    m_hgt[0:mh, mh:M] = 0.5 + 0.04 * fine

    mat_metals = _make_pbr_mat(
        "Mat_Metals_2K",
        _np_to_blender_image("Tex_Metals_Alb", m_alb, True),
        _np_to_blender_image("Tex_Metals_ORM", m_orm, False),
        _np_to_blender_image("Tex_Metals_Nrm", _height_to_normal(m_hgt, 2.0), False),
        normal_str=0.45,
    )

    # =========================================================================
    # MAT 4: Mat_StudioMattePEEK_2K (1024x1024 4 quadrants:
    #        TL 3D-Printed PEEK, TR Stitched Studio Leatherette,
    #        BL Meridian Teal Silicone + Water-Drop Badge, BR Tortoiseshell/Coffee Gloss)
    # =========================================================================
    P = 1024
    ph = P // 2
    p_alb = np.ones((P, P, 4), dtype=np.float32)
    p_orm = np.ones((P, P, 4), dtype=np.float32)
    p_hgt = np.full((P, P), 0.5, dtype=np.float32)

    # TL: Matte 3D-Printed Charcoal PEEK (subtle horizontal FDM print layer lines!)
    py_grid = np.linspace(0, 1, ph, dtype=np.float32)[:, None]
    peek_layers = np.sin(py_grid * 380.0) * 0.5 + 0.5
    peek_n = _fbm(ph, ph, 24, 24, 3, 701)
    p_alb[ph:P, 0:ph, :3] = _srgb_to_arr((0.15, 0.16, 0.17)) * (0.90 + 0.12 * peek_n[..., None] + 0.04 * peek_layers[..., None])
    p_orm[ph:P, 0:ph, 0] = 0.93
    p_orm[ph:P, 0:ph, 1] = 0.54 + 0.08 * peek_n
    p_orm[ph:P, 0:ph, 2] = 0.04
    p_hgt[ph:P, 0:ph] = 0.5 + 0.08 * peek_layers + 0.04 * peek_n

    # TR: Pebble-Grain Dark Espresso/Black Studio Leatherette (headphones, straps, cable)
    leath_n = _fbm(ph, ph, 64, 64, 4, 719)
    leath_c = _srgb_to_arr((0.09, 0.08, 0.08)) * (0.82 + 0.28 * leath_n[..., None])
    p_alb[ph:P, ph:P, :3] = leath_c
    p_orm[ph:P, ph:P, 0] = 0.90
    p_orm[ph:P, ph:P, 1] = 0.44 + 0.14 * (1.0 - leath_n)
    p_orm[ph:P, ph:P, 2] = 0.02
    p_hgt[ph:P, ph:P] = 0.5 + 0.16 * leath_n

    # BL: Meridian Teal Matte Silicone + Composited GDI+ "H1-WTR // ECLSS" Water-Drop Badge!
    sil_n = _fbm(ph, ph, 36, 36, 3, 733)
    teal_bg = _srgb_to_arr((0.11, 0.42, 0.39)) * (0.93 + 0.10 * sil_n[..., None])
    # Right half of decals_np (cols 512:1024, rows 256:768 -> 512x512 badge!)
    badge = decals_np[256:768, 512:1024, :]
    ba = badge[..., 3:4]
    teal_bg = teal_bg * (1.0 - ba) + badge[..., :3] * ba
    p_alb[0:ph, 0:ph, :3] = teal_bg
    p_orm[0:ph, 0:ph, 0] = 0.95
    p_orm[0:ph, 0:ph, 1] = 0.62 - 0.12 * ba[..., 0] + 0.06 * sil_n
    p_orm[0:ph, 0:ph, 2] = 0.0
    p_hgt[0:ph, 0:ph] = 0.5 + 0.04 * sil_n + 0.05 * ba[..., 0]

    # BR: Split vertically — Left side (U 0.5..0.75) Dark Gloss Coffee; Right side (U 0.75..1.0) Amber Tortoiseshell Picks
    t_n = _fbm(ph, ph, 14, 14, 4, 751)
    coffee_c = _srgb_to_arr((0.08, 0.04, 0.02)) * (0.85 + 0.25 * t_n[..., None])
    tort_c = _srgb_to_arr((0.20, 0.07, 0.02)) * (1.0 - t_n[..., None]) + _srgb_to_arr((0.68, 0.34, 0.08)) * (t_n[..., None] ** 1.3)
    p_alb[0:ph, ph:ph + ph // 2, :3] = coffee_c[:, :ph // 2]
    p_alb[0:ph, ph + ph // 2:P, :3] = tort_c[:, ph // 2:]
    p_orm[0:ph, ph:ph + ph // 2, 0] = 0.96
    p_orm[0:ph, ph:ph + ph // 2, 1] = 0.07  # glossy hot black coffee!
    p_orm[0:ph, ph + ph // 2:P, 0] = 0.96
    p_orm[0:ph, ph + ph // 2:P, 1] = 0.22  # glossy celluloid guitar picks!
    p_orm[0:ph, ph:P, 2] = 0.0
    p_hgt[0:ph, ph:P] = 0.5 + 0.03 * t_n

    mat_peek = _make_pbr_mat(
        "Mat_StudioMattePEEK_2K",
        _np_to_blender_image("Tex_PEEK_Alb", p_alb, True),
        _np_to_blender_image("Tex_PEEK_ORM", p_orm, False),
        _np_to_blender_image("Tex_PEEK_Nrm", _height_to_normal(p_hgt, 2.2), False),
        normal_str=0.60,
    )

    # =========================================================================
    # MAT 5: Mat_MarsCeramicBrick_2K (512x512 Left=Raw Sintered Martian Basalt Brick,
    #        Right=Hand-Thrown Warm Terracotta Glazed Ceramic with unglazed clay foot!)
    # =========================================================================
    B = 512
    bh = B // 2
    b_alb = np.ones((B, B, 4), dtype=np.float32)
    b_orm = np.ones((B, B, 4), dtype=np.float32)
    b_hgt = np.full((B, B), 0.5, dtype=np.float32)

    # Left half (U 0..0.5): Raw Sintered Martian Basalt Brick (0 kg Earth!)
    br_coarse = _fbm(B, bh, 18, 9, 4, 801)
    br_fine   = _fbm(B, bh, 84, 42, 3, 811)
    br_pits   = (_hash_noise_2d(B, bh, 90, 45, 821) < 0.14).astype(np.float32)
    c_rust = _srgb_to_arr((0.46, 0.21, 0.13))
    c_bas  = _srgb_to_arr((0.24, 0.14, 0.11))
    c_dust = _srgb_to_arr((0.64, 0.34, 0.20))
    brick_c = c_bas * (1.0 - br_coarse[..., None]) + c_rust * br_coarse[..., None]
    brick_c = brick_c * (0.85 + 0.25 * br_fine[..., None]) + c_dust * (0.14 * (br_fine[..., None] ** 2))
    brick_c *= (1.0 - 0.35 * br_pits[..., None])
    b_alb[:, 0:bh, :3] = brick_c
    b_orm[:, 0:bh, 0] = 0.92 - 0.25 * br_pits
    b_orm[:, 0:bh, 1] = 0.86 + 0.08 * br_fine
    b_orm[:, 0:bh, 2] = 0.02
    b_hgt[:, 0:bh] = 0.5 + 0.22 * br_coarse + 0.16 * br_fine - 0.28 * br_pits

    # Right half (U 0.5..1.0): Warm Terracotta Glazed Ceramic Mug (V < 0.16 unglazed raw clay foot!)
    yv = np.linspace(0.0, 1.0, B, dtype=np.float32)[:, None]
    throw_rings = np.sin(yv * 95.0) * 0.5 + 0.5
    glaze_speck = _fbm(B, bh, 32, 16, 4, 851)
    foot_blend = np.clip((yv - 0.14) / 0.05, 0.0, 1.0)  # 0 = raw sandy clay foot, 1 = glazed terracotta!
    c_clay = _srgb_to_arr((0.64, 0.49, 0.37)) * (0.90 + 0.16 * glaze_speck[..., None])
    # Warm kiln-reactive terracotta glaze transitioning to deeper roasted ochre near rim
    c_terra = _srgb_to_arr((0.72, 0.33, 0.19)) * (1.0 - 0.24 * yv[..., None]) + _srgb_to_arr((0.52, 0.22, 0.14)) * (0.24 * yv[..., None])
    c_terra = c_terra * (0.90 + 0.18 * glaze_speck[..., None])
    # Cream drip band right near rim (yv > 0.88)
    rim_band = np.clip((yv - 0.87) / 0.08, 0.0, 1.0)
    c_terra = c_terra * (1.0 - 0.32 * rim_band[..., None]) + _srgb_to_arr((0.84, 0.72, 0.56)) * (0.32 * rim_band[..., None])
    mug_c = c_clay * (1.0 - foot_blend[..., None]) + c_terra * foot_blend[..., None]
    b_alb[:, bh:B, :3] = mug_c
    b_orm[:, bh:B, 0] = 0.96
    b_orm[:, bh:B, 1] = 0.82 * (1.0 - foot_blend) + (0.19 + 0.07 * glaze_speck) * foot_blend
    b_orm[:, bh:B, 2] = 0.0
    b_hgt[:, bh:B] = 0.5 + 0.07 * throw_rings + 0.05 * glaze_speck

    mat_brick_cer = _make_pbr_mat(
        "Mat_MarsCeramicBrick_2K",
        _np_to_blender_image("Tex_BrickCer_Alb", b_alb, True),
        _np_to_blender_image("Tex_BrickCer_ORM", b_orm, False),
        _np_to_blender_image("Tex_BrickCer_Nrm", _height_to_normal(b_hgt, 2.8), False),
        normal_str=0.80,
    )

    # =========================================================================
    # MAT 6: Mat_DesertTextiles_2K (512x512 Left=Waxed Desert-Tan Canvas Tool Roll,
    #        Right=Terracotta & Sand Striped Desert-Weave Slippers + Cork Outsole)
    # =========================================================================
    T = 512
    th = T // 2
    t_alb = np.ones((T, T, 4), dtype=np.float32)
    t_orm = np.ones((T, T, 4), dtype=np.float32)
    t_hgt = np.full((T, T), 0.5, dtype=np.float32)

    ty, tx = np.mgrid[0:T, 0:th].astype(np.float32)
    weave = (np.sin(tx * 1.35) * np.cos(ty * 1.35)) * 0.5 + 0.5
    canv_n = _fbm(T, th, 12, 6, 4, 901)
    canv_c = _srgb_to_arr((0.56, 0.48, 0.35)) * (0.86 + 0.18 * canv_n[..., None] + 0.08 * weave[..., None])
    t_alb[:, 0:th, :3] = canv_c
    t_orm[:, 0:th, 0] = 0.93
    t_orm[:, 0:th, 1] = 0.78 + 0.10 * (1.0 - weave)
    t_orm[:, 0:th, 2] = 0.0
    t_hgt[:, 0:th] = 0.5 + 0.16 * weave + 0.06 * canv_n

    # Right half: Bottom band (V < 0.25) = Warm Cork/Rubber Outsole; Top (V >= 0.25) = Mateo Terracotta/Sand Desert-Weave!
    v_tex = ty / float(T)
    u_tex = tx / float(th)
    stripe_phase = (v_tex * 14.0) % 1.0
    weave_knit = (np.sin(tx * 0.95) * np.sin(ty * 1.55)) * 0.5 + 0.5
    c_sand  = _srgb_to_arr((0.68, 0.58, 0.45))
    c_terra = _srgb_to_arr((0.68, 0.32, 0.20))
    c_denim = _srgb_to_arr((0.20, 0.28, 0.40))
    slip_c = np.where((stripe_phase < 0.46)[..., None], c_sand, np.where((stripe_phase < 0.84)[..., None], c_terra, c_denim))
    slip_c = slip_c * (0.88 + 0.16 * weave_knit[..., None])
    cork_n = _fbm(T, th, 44, 22, 4, 937)
    cork_c = _srgb_to_arr((0.48, 0.36, 0.24)) * (0.82 + 0.28 * cork_n[..., None])
    is_cork = (v_tex < 0.24)
    t_alb[:, th:T, :3] = np.where(is_cork[..., None], cork_c, slip_c)
    t_orm[:, th:T, 0] = 0.92
    t_orm[:, th:T, 1] = np.where(is_cork, 0.84, 0.88)
    t_orm[:, th:T, 2] = 0.0
    t_hgt[:, th:T] = np.where(is_cork, 0.5 + 0.18 * cork_n, 0.5 + 0.20 * weave_knit)

    mat_textiles = _make_pbr_mat(
        "Mat_DesertTextiles_2K",
        _np_to_blender_image("Tex_Textiles_Alb", t_alb, True),
        _np_to_blender_image("Tex_Textiles_ORM", t_orm, False),
        _np_to_blender_image("Tex_Textiles_Nrm", _height_to_normal(t_hgt, 2.5), False),
        normal_str=0.75,
    )

    return {
        "wood": mat_wood,
        "art": mat_art,
        "metals": mat_metals,
        "peek": mat_peek,
        "brick_cer": mat_brick_cer,
        "textiles": mat_textiles,
    }


# ---------------------------------------------------------------------------
# BMESH GEOMETRY HELPERS (WITH CLEAN ATLAS UV MAPPING & SMOOTH SHADING)
# ---------------------------------------------------------------------------
def _set_uv_rect(bm: bmesh.types.BMesh, faces, u0: float, v0: float, u1: float, v1: float, axis: str = "box"):
    uv_layer = bm.loops.layers.uv.verify()
    if not faces:
        return
    xs, ys, zs = [], [], []
    for f in faces:
        for v in f.verts:
            xs.append(v.co.x); ys.append(v.co.y); zs.append(v.co.z)
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    zmin, zmax = min(zs), max(zs)
    dx = max(1e-6, xmax - xmin)
    dy = max(1e-6, ymax - ymin)
    dz = max(1e-6, zmax - zmin)

    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if axis == "front_xz":
                # Front faces -Y: U left->right (+X), V bottom->top (+Z)
                tu = (co.x - xmin) / dx
                tv = (co.z - zmin) / dz
            elif axis == "top_xy":
                # Top faces +Z: U left->right (+X), V bottom(-Y)->top(+Y) so readable from -Y!
                tu = (co.x - xmin) / dx
                tv = (co.y - ymin) / dy
            elif axis == "cyl_z":
                ang = math.atan2(co.y - (ymin + ymax) * 0.5, co.x - (xmin + xmax) * 0.5)
                # Put U=0.5 at front (-Y, ang=-pi/2)
                tu = ((ang + math.pi * 1.5) % (2.0 * math.pi)) / (2.0 * math.pi)
                tv = (co.z - zmin) / dz
            else:  # triplanar box projection
                if az >= ax and az >= ay:
                    tu = (co.x - xmin) / dx
                    tv = (co.y - ymin) / dy
                elif ay >= ax:
                    tu = (co.x - xmin) / dx
                    tv = (co.z - zmin) / dz
                else:
                    tu = (co.y - ymin) / dy
                    tv = (co.z - zmin) / dz
            loop[uv_layer].uv = (u0 + tu * (u1 - u0), v0 + tv * (v1 - v0))


def _add_part(bm: bmesh.types.BMesh, geom_fn, mat_idx: int, uv_rect, uv_mode="box", smooth=True, xform: Matrix = None):
    before_f = set(bm.faces)
    before_v = set(bm.verts)
    geom_fn(bm)
    new_f = [f for f in bm.faces if f not in before_f]
    new_v = [v for v in bm.verts if v not in before_v]
    if xform is not None:
        bmesh.ops.transform(bm, matrix=xform, verts=new_v)
    bmesh.ops.recalc_face_normals(bm, faces=new_f)
    for f in new_f:
        f.material_index = mat_idx
        f.smooth = smooth
    _set_uv_rect(bm, new_f, uv_rect[0], uv_rect[1], uv_rect[2], uv_rect[3], axis=uv_mode)
    return new_f, new_v


def _bm_box(bm, sx, sy, sz, bevel_w=0.0, bevel_seg=1):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
    if bevel_w > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=bevel_seg, affect="EDGES", clamp_overlap=True)


def _bm_cyl(bm, r1, r2, depth, segs=18, cap=True):
    bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth
    )


def _bm_sphere(bm, rx, ry, rz, u_segs=16, v_segs=10):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    bmesh.ops.scale(bm, vec=(rx, ry, rz), verts=res["verts"])


def _bm_tube_along_curve(bm, pts, radii, ring_segs=12, cap_ends=True, closed=False):
    """Sweep a smooth circular/elliptical tube along a 3D polyline."""
    n = len(pts)
    rings = []
    prev_up = Vector((0.0, 0.0, 1.0))
    for i in range(n):
        p = Vector(pts[i])
        if closed:
            t = (Vector(pts[(i + 1) % n]) - Vector(pts[(i - 1) % n])).normalized()
        elif i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(pts[n - 2])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        if abs(t.dot(prev_up)) > 0.94:
            ref = Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        else:
            ref = prev_up
        side = t.cross(ref).normalized()
        up = side.cross(t).normalized()
        prev_up = up

        r_val = radii[i] if (isinstance(radii, list) and len(radii) == n) else radii
        rx, ry = (r_val[0], r_val[1]) if isinstance(r_val, (list, tuple)) else (r_val, r_val)
        ring = []
        for s in range(ring_segs):
            a = 2.0 * math.pi * s / ring_segs
            vco = p + side * (math.cos(a) * rx) + up * (math.sin(a) * ry)
            ring.append(bm.verts.new(vco))
        rings.append(ring)

    cnt = n if closed else n - 1
    for i in range(cnt):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(ring_segs):
            s1 = (s + 1) % ring_segs
            bm.faces.new((r0[s], r0[s1], r1[s1], r1[s]))
    if cap_ends and not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def _bm_lathe(bm, profile_rz, segs=24, cap_bot=True, cap_top=False):
    """Revolve list of (r, z) points around Z axis."""
    rings = []
    for r, z in profile_rz:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            s1 = (s + 1) % segs
            bm.faces.new((r0[s], r0[s1], r1[s1], r1[s]))
    if cap_bot and profile_rz[0][0] > 1e-5:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and profile_rz[-1][0] > 1e-5:
        bm.faces.new(rings[-1])


def _finalize_object(name: str, bm: bmesh.types.BMesh, mats_list: list) -> bpy.types.Object:
    """Create a Blender mesh object with all shared materials assigned and clean triangulated MikkTSpace tangents."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats_list:
        mesh.materials.append(m)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# UV Atlas Shortcuts
UV_SPRUCE     = (0.015, 0.515, 0.485, 0.985)
UV_MAHOGANY   = (0.520, 0.520, 0.980, 0.980)
UV_ROSEWOOD   = (0.020, 0.020, 0.480, 0.480)
UV_MAPLE_BONE = (0.520, 0.020, 0.980, 0.480)

UV_ART_BAY     = (0.002, 0.627, 0.498, 0.998)
UV_ART_SABATIER= (0.502, 0.627, 0.998, 0.998)
UV_ART_CHORDS  = (0.002, 0.127, 0.373, 0.623)
UV_ART_LOGBOOK = (0.382, 0.008, 0.992, 0.618)

UV_STAINLESS  = (0.04, 0.54, 0.46, 0.96)
UV_CHROME     = (0.54, 0.54, 0.96, 0.96)
UV_BRASS      = (0.04, 0.04, 0.46, 0.46)
UV_GUNMETAL   = (0.54, 0.04, 0.96, 0.46)

UV_PEEK       = (0.04, 0.54, 0.46, 0.96)
UV_LEATHER    = (0.54, 0.54, 0.96, 0.96)
UV_TEAL_BADGE = (0.02, 0.02, 0.48, 0.48)
UV_TEAL_SOLID = (0.03, 0.03, 0.12, 0.12)
UV_COFFEE     = (0.54, 0.04, 0.72, 0.46)
UV_TORT_PICK  = (0.78, 0.04, 0.96, 0.46)

UV_MARS_BRICK = (0.03, 0.03, 0.47, 0.97)
UV_TERRACOTTA = (0.53, 0.02, 0.97, 0.98)

UV_CANVAS     = (0.03, 0.03, 0.47, 0.97)
UV_SLIP_WEAVE = (0.53, 0.27, 0.97, 0.97)
UV_SLIP_CORK  = (0.53, 0.02, 0.97, 0.22)


# ---------------------------------------------------------------------------
# PROP 1: HeroProp_TravelGuitar (Sculpted 2.2 kg Compact Travel Acoustic!)
#   Front faces -Y_b (Godot +Z_g); after yaw=PI on North wall faces -Z into room!
#   Body back at Y_b=+0.056 (4.6 cm clear of North wall at Y_b=+0.102); front at Y_b=-0.030.
# ---------------------------------------------------------------------------
def _guitar_contour_xy(t_norm: float) -> tuple:
    """True luthier acoustic guitar figure-8 half-width & Z from tailblock (0) to neck heel (1).
    Measured Taylor GS Mini / compact travel acoustic (body H=0.415 m, lower bout=0.324 m,
    graceful waist=0.200 m, upper bout=0.252 m) via smooth Catmull-Rom spline interpolation."""
    z = -0.390 + 0.415 * t_norm
    if t_norm <= 0.0001 or t_norm >= 0.9999:
        return 0.0, z
    # Real measured luthier half-width stations (t_norm, half_width_m) for a lush rounded figure-8!
    stations = [
        (0.000, 0.000),
        (0.015, 0.052),
        (0.045, 0.094),
        (0.095, 0.130),
        (0.165, 0.154),
        (0.245, 0.162),  # plump lower bout peak (32.4 cm wide)
        (0.340, 0.155),
        (0.440, 0.132),
        (0.540, 0.105),
        (0.605, 0.098),  # graceful pinched waist (19.6 cm wide — 2.3x sound hole!)
        (0.675, 0.107),
        (0.760, 0.123),
        (0.835, 0.126),  # rounded upper bout peak (25.2 cm wide)
        (0.905, 0.114),
        (0.955, 0.088),
        (0.985, 0.052),
        (1.000, 0.000),
    ]
    # Locate segment & evaluate smooth Hermite / Catmull-Rom blend
    idx = 0
    for k in range(len(stations) - 1):
        if stations[k][0] <= t_norm <= stations[k + 1][0]:
            idx = k
            break
    t0, w0 = stations[idx]
    t1, w1 = stations[idx + 1]
    u = (t_norm - t0) / max(1e-6, t1 - t0)
    # Estimate smooth tangents from neighbors (monotonic-safe)
    if idx == 0:
        m0 = (w1 - w0) / max(1e-6, t1 - t0)
    else:
        tp, wp = stations[idx - 1]
        m0 = (w1 - wp) / max(1e-6, t1 - tp)
    if idx + 2 >= len(stations):
        m1 = (w1 - w0) / max(1e-6, t1 - t0)
    else:
        tn, wn = stations[idx + 2]
        m1 = (wn - w0) / max(1e-6, tn - t0)
    dt = t1 - t0
    h00 = 2 * u**3 - 3 * u**2 + 1
    h10 = u**3 - 2 * u**2 + u
    h01 = -2 * u**3 + 3 * u**2
    h11 = u**3 - u**2
    w = max(0.0, h00 * w0 + h10 * dt * m0 + h01 * w1 + h11 * dt * m1)
    return w, z


def build_hero_travel_guitar(mats_list, M_IDX):
    bm = bmesh.new()
    y_front = -0.030
    y_back = +0.056
    hole_cz = -0.124
    hole_r = 0.042

    # Build clean 64-point closed figure-8 outer contour (CCW in XZ looking from -Y)
    n_side = 32
    # Sample denser near bottom & top curves via cosine spacing
    ts = [0.5 * (1.0 - math.cos(math.pi * i / n_side)) for i in range(n_side + 1)]
    contour = []
    # Right side bottom->top (+X)
    for i in range(n_side + 1):
        w, z = _guitar_contour_xy(ts[i])
        if i == 0:
            contour.append((0.0, z))
        elif i == n_side:
            contour.append((0.0, z))
        else:
            contour.append((+w, z))
    # Left side top->bottom (-X)
    for i in range(n_side - 1, 0, -1):
        w, z = _guitar_contour_xy(ts[i])
        contour.append((-w, z))
    n_c = len(contour)  # 48 points around figure-8!

    # 1. Soundboard with REAL circular sound hole (radial bridge from hole ring to outer figure-8!)
    #    PLUS recessed dark interior soundbox cavity!
    f_soundboard = []
    f_binding = []
    f_sides = []
    f_back = []
    f_interior = []

    v_outer_f = [bm.verts.new((x, y_front, z)) for (x, z) in contour]
    v_outer_b = [bm.verts.new((x, y_back, z)) for (x, z) in contour]
    # Cream maple beveled edge binding rings (inset slightly from outer rim)
    v_bind_f = [bm.verts.new((x * 0.965, y_front - 0.0015, -0.18 + (z + 0.18) * 0.975)) for (x, z) in contour]
    v_bind_b = [bm.verts.new((x * 0.965, y_back + 0.0015, -0.18 + (z + 0.18) * 0.975)) for (x, z) in contour]

    # Sound hole inner ring aligned angularly with outer contour around (0, hole_cz)!
    v_hole_f = []
    v_hole_in = []
    for (x, z) in contour:
        ang = math.atan2(z - hole_cz, x)
        hx = math.cos(ang) * hole_r
        hz = hole_cz + math.sin(ang) * hole_r
        v_hole_f.append(bm.verts.new((hx, y_front - 0.0015, hz)))
        v_hole_in.append(bm.verts.new((hx, y_front + 0.006, hz)))

    v_cavity_ctr = bm.verts.new((0.0, y_back - 0.006, hole_cz))
    v_back_ctr = bm.verts.new((0.0, y_back + 0.004, -0.18))  # subtle arched back!

    # Connect soundboard, binding, sides, interior cavity, and arched mahogany back
    for i in range(n_c):
        j = (i + 1) % n_c
        # Soundboard front (faces -Y)
        f_soundboard.append(bm.faces.new((v_bind_f[i], v_bind_f[j], v_hole_f[j], v_hole_f[i])))
        # Sound hole spruce bevel edge
        f_interior.append(bm.faces.new((v_hole_f[i], v_hole_f[j], v_hole_in[j], v_hole_in[i])))
        # Dark interior floor of soundbox visible through sound hole
        f_interior.append(bm.faces.new((v_hole_in[i], v_hole_in[j], v_cavity_ctr)))
        # Cream maple top & back edge binding bevels
        f_binding.append(bm.faces.new((v_outer_f[i], v_outer_f[j], v_bind_f[j], v_bind_f[i])))
        f_binding.append(bm.faces.new((v_bind_b[i], v_bind_b[j], v_outer_b[j], v_outer_b[i])))
        # Mahogany bent ribs (sides)
        f_sides.append(bm.faces.new((v_outer_b[i], v_outer_b[j], v_outer_f[j], v_outer_f[i])))
        # Arched mahogany back
        f_back.append(bm.faces.new((v_bind_b[j], v_bind_b[i], v_back_ctr)))

    bmesh.ops.recalc_face_normals(bm, faces=f_soundboard + f_binding + f_sides + f_back + f_interior)
    uv_layer = bm.loops.layers.uv.verify()

    # Exact UV map for soundboard so GDI+ abalone rosette centers right on (0, hole_cz)!
    # In Mat_GuitarWood_2K TL quadrant: U in [0.0, 0.5], V in [0.5, 1.0].
    # Rosette center was painted at xs=0.50 (U=0.25), ys=0.64 (V=0.5 + 0.32 = 0.82) with inner radius ~0.095 in quadrant!
    # Our sound hole has radius 0.042 m -> scale factor = 0.094 / 0.042 = 2.238 quadrant-units/meter -> 1.119 UV-units/meter!
    uv_scale = 1.11
    for f in f_soundboard:
        f.material_index = M_IDX["wood"]
        f.smooth = True
        for loop in f.loops:
            co = loop.vert.co
            u = 0.25 + co.x * uv_scale
            v = 0.82 + (co.z - hole_cz) * uv_scale
            loop[uv_layer].uv = (max(0.01, min(0.49, u)), max(0.51, min(0.99, v)))

    for f in f_binding:
        f.material_index = M_IDX["wood"]
        f.smooth = True
    _set_uv_rect(bm, f_binding, *UV_MAPLE_BONE, axis="box")

    for f in f_sides + f_back:
        f.material_index = M_IDX["wood"]
        f.smooth = True
    _set_uv_rect(bm, f_sides + f_back, *UV_MAHOGANY, axis="box")

    for f in f_interior:
        f.material_index = M_IDX["wood"]
        f.smooth = True
    _set_uv_rect(bm, f_interior, *UV_ROSEWOOD, axis="box")

    # 2. Sculpted Dark Rosewood Bridge + Compensated Bone Saddle + 6 Cream Bridge Pins!
    bridge_z = -0.258
    _add_part(
        bm, lambda b: _bm_box(b, 0.132, 0.011, 0.028, 0.0025, 1),
        M_IDX["wood"], UV_ROSEWOOD, "box", True,
        Matrix.Translation((0.0, y_front - 0.0055, bridge_z))
    )
    # Wing tapers on bridge
    for sx in (-1.0, 1.0):
        _add_part(
            bm, lambda b: _bm_box(b, 0.036, 0.007, 0.020, 0.002, 1),
            M_IDX["wood"], UV_ROSEWOOD, "box", True,
            Matrix.Translation((sx * 0.068, y_front - 0.0035, bridge_z))
        )
    # Compensated cream bone saddle (slightly angled!)
    _add_part(
        bm, lambda b: _bm_box(b, 0.066, 0.011, 0.0035, 0.0008, 1),
        M_IDX["wood"], UV_MAPLE_BONE, "box", True,
        Matrix.Translation((0.0, y_front - 0.010, bridge_z + 0.006)) @ Matrix.Rotation(math.radians(-3.5), 4, "Y")
    )
    # 6 Bridge pins
    for si in range(6):
        px = -0.024 + si * (0.048 / 5.0)
        _add_part(
            bm, lambda b: _bm_cyl(b, 0.0024, 0.0018, 0.006, segs=8),
            M_IDX["wood"], UV_MAPLE_BONE, "box", True,
            Matrix.Translation((px, y_front - 0.012, bridge_z - 0.004)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        )

    # 3. Sculpted Mahogany Neck, Tapered Neck Heel & Oiled Rosewood Fretboard!
    #    Neck runs from body joint Z=0.015 up to bone nut Z=0.348 (fretboard extends over top to Z=-0.068!)
    # Sculpted curved heel at body joint
    _add_part(
        bm, lambda b: _bm_cyl(b, 0.024, 0.014, 0.072, segs=12),
        M_IDX["wood"], UV_MAHOGANY, "box", True,
        Matrix.Translation((0.0, y_front + 0.036, 0.024)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    )
    # Tapered mahogany D-profile neck shaft (loft 4 rings from Z=0.015 to Z=0.348)
    neck_z = [0.015, 0.12, 0.24, 0.348]
    neck_hw = [0.027, 0.025, 0.023, 0.0215]
    neck_d  = [0.022, 0.0195, 0.0185, 0.0175]
    n_arc = 9
    n_rings = []
    for k in range(len(neck_z)):
        ring = []
        hw, nd, zk = neck_hw[k], neck_d[k], neck_z[k]
        # Flat front under fretboard (y = y_front - 0.003), rounded D-back toward +Y
        for s in range(n_arc):
            ang = math.pi * s / (n_arc - 1)  # 0 (+X) -> pi (-X) across +Y back
            vx = math.cos(ang) * hw
            vy = (y_front - 0.003) + math.sin(ang) * nd
            ring.append(bm.verts.new((vx, vy, zk)))
        n_rings.append(ring)
    f_neck = []
    for k in range(len(n_rings) - 1):
        r0, r1 = n_rings[k], n_rings[k + 1]
        for s in range(n_arc):
            s1 = (s + 1) % n_arc
            f_neck.append(bm.faces.new((r0[s], r1[s], r1[s1], r0[s1])))
    f_neck.append(bm.faces.new(list(reversed(n_rings[0]))))
    f_neck.append(bm.faces.new(n_rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=f_neck)
    for f in f_neck:
        f.material_index = M_IDX["wood"]
        f.smooth = True
    _set_uv_rect(bm, f_neck, *UV_MAHOGANY, axis="box")

    # Rosewood tapered fretboard (Z from -0.068 over soundboard up to Z=0.348 nut)
    fb_z0, fb_z1 = -0.068, 0.348
    fb_w0, fb_w1 = 0.0285, 0.0215
    fb_yf = y_front - 0.0085
    fb_yb = y_front - 0.0025
    fb_v = [
        bm.verts.new((-fb_w0, fb_yf, fb_z0)), bm.verts.new((+fb_w0, fb_yf, fb_z0)),
        bm.verts.new((+fb_w1, fb_yf, fb_z1)), bm.verts.new((-fb_w1, fb_yf, fb_z1)),
        bm.verts.new((-fb_w0, fb_yb, fb_z0)), bm.verts.new((+fb_w0, fb_yb, fb_z0)),
        bm.verts.new((+fb_w1, fb_yb, fb_z1)), bm.verts.new((-fb_w1, fb_yb, fb_z1)),
    ]
    f_fb = [
        bm.faces.new((fb_v[0], fb_v[1], fb_v[2], fb_v[3])),
        bm.faces.new((fb_v[7], fb_v[6], fb_v[5], fb_v[4])),
        bm.faces.new((fb_v[0], fb_v[3], fb_v[7], fb_v[4])),
        bm.faces.new((fb_v[1], fb_v[5], fb_v[6], fb_v[2])),
        bm.faces.new((fb_v[0], fb_v[4], fb_v[5], fb_v[1])),
        bm.faces.new((fb_v[3], fb_v[2], fb_v[6], fb_v[7])),
    ]
    bmesh.ops.recalc_face_normals(bm, faces=f_fb)
    for f in f_fb:
        f.material_index = M_IDX["wood"]
        f.smooth = False
    _set_uv_rect(bm, f_fb, *UV_ROSEWOOD, axis="front_xz")

    # Bone Nut at Z = 0.349
    _add_part(
        bm, lambda b: _bm_box(b, 0.044, 0.007, 0.0045, 0.0008, 1),
        M_IDX["wood"], UV_MAPLE_BONE, "box", True,
        Matrix.Translation((0.0, fb_yf - 0.001, 0.349))
    )

    # 18 Raised Nickel-Silver Fret Wires (true 12th-root-of-2 equal temperament spacing! Scale L = 0.600 m!)
    scale_len = 0.600
    for fr in range(1, 19):
        dist_from_nut = scale_len * (1.0 - 2.0 ** (-fr / 12.0))
        fz = 0.348 - dist_from_nut
        if fz < fb_z0 + 0.006:
            break
        t_fb = (fz - fb_z0) / (fb_z1 - fb_z0)
        fw = (fb_w0 + (fb_w1 - fb_w0) * t_fb) * 1.96
        _add_part(
            bm, lambda b, w=fw: _bm_box(b, w, 0.0022, 0.0016),
            M_IDX["metals"], UV_CHROME, "box", False,
            Matrix.Translation((0.0, fb_yf - 0.0009, fz))
        )
    # Pearloid fret position dot inlays (frets 3, 5, 7, 9, 12 double, 15)
    for fr in (3, 5, 7, 9, 12, 15):
        z_hi = 0.348 - scale_len * (1.0 - 2.0 ** (-(fr - 1) / 12.0))
        z_lo = 0.348 - scale_len * (1.0 - 2.0 ** (-fr / 12.0))
        zm = 0.5 * (z_hi + z_lo)
        xs_dot = (-0.009, 0.009) if fr == 12 else (0.0,)
        for dx in xs_dot:
            _add_part(
                bm, lambda b: _bm_cyl(b, 0.0024, 0.0024, 0.0012, segs=8),
                M_IDX["wood"], UV_MAPLE_BONE, "box", True,
                Matrix.Translation((dx, fb_yf - 0.0006, zm)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )

    # 4. Angled Acoustic Headstock (tilted +11 deg back toward +Y) + 6 Chrome Tuning Machines!
    hs_tilt = Matrix.Translation((0.0, y_front - 0.001, 0.350)) @ Matrix.Rotation(math.radians(-11.0), 4, "X")
    # Tapered paddle headstock slab (mahogany core + dark rosewood face veneer)
    hs_v = [
        bm.verts.new((-0.022, -0.006, 0.0)),   bm.verts.new((+0.022, -0.006, 0.0)),
        bm.verts.new((+0.035, -0.006, 0.124)), bm.verts.new((-0.035, -0.006, 0.124)),
        bm.verts.new((-0.022, +0.008, 0.0)),   bm.verts.new((+0.022, +0.008, 0.0)),
        bm.verts.new((+0.035, +0.008, 0.124)), bm.verts.new((-0.035, +0.008, 0.124)),
    ]
    bmesh.ops.transform(bm, matrix=hs_tilt, verts=hs_v)
    f_hs_front = [bm.faces.new((hs_v[0], hs_v[1], hs_v[2], hs_v[3]))]
    f_hs_body = [
        bm.faces.new((hs_v[7], hs_v[6], hs_v[5], hs_v[4])),
        bm.faces.new((hs_v[0], hs_v[3], hs_v[7], hs_v[4])),
        bm.faces.new((hs_v[1], hs_v[5], hs_v[6], hs_v[2])),
        bm.faces.new((hs_v[0], hs_v[4], hs_v[5], hs_v[1])),
        bm.faces.new((hs_v[3], hs_v[2], hs_v[6], hs_v[7])),
    ]
    bmesh.ops.recalc_face_normals(bm, faces=f_hs_front + f_hs_body)
    for f in f_hs_front:
        f.material_index = M_IDX["wood"]; f.smooth = False
    _set_uv_rect(bm, f_hs_front, *UV_ROSEWOOD, axis="front_xz")
    for f in f_hs_body:
        f.material_index = M_IDX["wood"]; f.smooth = False
    _set_uv_rect(bm, f_hs_body, *UV_MAHOGANY, axis="box")

    # 6 Chrome Tuning Pegs (3 left, 3 right: string capstan post + rear gear housing + oval tuning button!)
    tuner_posts_world = []
    for side in (-1.0, 1.0):
        for ti in range(3):
            tz = 0.030 + ti * 0.034
            tx = side * (0.0175 + ti * 0.0032)
            p_post = hs_tilt @ Vector((tx, -0.013, tz))
            tuner_posts_world.append((side, ti, p_post))
            # Capstan post projecting forward (-Y)
            _add_part(
                bm, lambda b: _bm_cyl(b, 0.0032, 0.0032, 0.022, segs=10),
                M_IDX["metals"], UV_CHROME, "box", True,
                hs_tilt @ Matrix.Translation((tx, -0.010, tz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )
            # Rear gear housing box
            _add_part(
                bm, lambda b: _bm_box(b, 0.013, 0.011, 0.015, 0.0015, 1),
                M_IDX["metals"], UV_CHROME, "box", True,
                hs_tilt @ Matrix.Translation((tx, +0.013, tz))
            )
            # Side tuner stem + oval chrome button
            btn_x = side * (0.035 + ti * 0.0035)
            _add_part(
                bm, lambda b: _bm_cyl(b, 0.0020, 0.0020, 0.022, segs=8),
                M_IDX["metals"], UV_CHROME, "box", True,
                hs_tilt @ Matrix.Translation((btn_x - side * 0.007, +0.012, tz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            )
            _add_part(
                bm, lambda b: _bm_sphere(b, 0.0085, 0.0035, 0.0062, u_segs=10, v_segs=6),
                M_IDX["metals"], UV_CHROME, "box", True,
                hs_tilt @ Matrix.Translation((btn_x + side * 0.005, +0.012, tz))
            )

    # 5. Six Fine Phosphor-Bronze Wound Guitar Strings (bridge pin -> saddle -> nut -> tuning post!)
    #    Strings ordered low-E (left, -X) to high-e (right, +X)
    post_order = [
        tuner_posts_world[0][2],  # L-bottom -> Low E
        tuner_posts_world[1][2],  # L-mid    -> A
        tuner_posts_world[2][2],  # L-top    -> D
        tuner_posts_world[5][2],  # R-top    -> G
        tuner_posts_world[4][2],  # R-mid    -> B
        tuner_posts_world[3][2],  # R-bottom -> High e
    ]
    for si in range(6):
        frac = si / 5.0
        xb = -0.024 + frac * 0.048
        xn = -0.0175 + frac * 0.0350
        # Slight gauge taper (bass strings slightly thicker so they read cleanly!)
        sr = 0.00115 - frac * 0.00038
        pts = [
            Vector((xb, y_front - 0.012, bridge_z - 0.003)),
            Vector((xb, y_front - 0.0145, bridge_z + 0.006)),
            Vector((xn, fb_yf - 0.0038, 0.349)),
            post_order[si],
        ]
        _add_part(
            bm, lambda b, p=pts, r=sr: _bm_tube_along_curve(b, p, r, ring_segs=6, cap_ends=False),
            M_IDX["metals"], UV_BRASS, "box", True
        )

    # Brass End-Pin / Strap Button at bottom tail of body
    _add_part(
        bm, lambda b: _bm_cyl(b, 0.0045, 0.0065, 0.012, segs=10),
        M_IDX["metals"], UV_BRASS, "box", True,
        Matrix.Translation((0.0, (y_front + y_back) * 0.5, -0.386))
    )

    return _finalize_object("HeroProp_TravelGuitar", bm, mats_list)


# ---------------------------------------------------------------------------
# PROP 1B: HeroProp_GuitarWallBracket (Mounted separately on berth_root so it
#          STAYS ON THE NORTH WALL when H1_Mateo_GuitarWallMount hides!)
#   Wall plane is at Blender Y_b = +0.102 (Godot Z_g = -0.102).
# ---------------------------------------------------------------------------
def build_hero_guitar_wall_bracket(mats_list, M_IDX):
    bm = bmesh.new()
    wall_y = +0.102

    # 1. Chamfered Walnut Shield Wall Backplate (behind headstock at Z=+0.345)
    _add_part(
        bm, lambda b: _bm_box(b, 0.088, 0.020, 0.128, 0.005, 2),
        M_IDX["wood"], UV_MAHOGANY, "box", True,
        Matrix.Translation((0.0, wall_y - 0.008, 0.346))
    )
    # Two countersunk brushed-brass mounting screws
    for sz in (-0.044, +0.044):
        _add_part(
            bm, lambda b: _bm_cyl(b, 0.0052, 0.0052, 0.004, segs=12),
            M_IDX["metals"], UV_BRASS, "box", True,
            Matrix.Translation((0.0, wall_y - 0.019, 0.346 + sz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        )

    # 2. 3D-Printed Dark PEEK Cantilevered Stem + Swivel Collar
    _add_part(
        bm, lambda b: _bm_cyl(b, 0.016, 0.013, 0.014, segs=14),
        M_IDX["peek"], UV_PEEK, "box", True,
        Matrix.Translation((0.0, wall_y - 0.024, 0.346)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    )
    _add_part(
        bm, lambda b: _bm_box(b, 0.018, 0.076, 0.020, 0.004, 1),
        M_IDX["peek"], UV_PEEK, "box", True,
        Matrix.Translation((0.0, wall_y - 0.064, 0.346))
    )

    # 3. Sculpted Rubberized PEEK U-Yoke cradling the guitar neck right below headstock flare!
    yoke_pts = [
        Vector((-0.029, -0.044, 0.354)),
        Vector((-0.032, -0.026, 0.347)),
        Vector((-0.028, -0.004, 0.345)),
        Vector((-0.016, +0.008, 0.345)),
        Vector((0.000,  +0.012, 0.346)),
        Vector((+0.016, +0.008, 0.345)),
        Vector((+0.028, -0.004, 0.345)),
        Vector((+0.032, -0.026, 0.347)),
        Vector((+0.029, -0.044, 0.354)),
    ]
    _add_part(
        bm, lambda b: _bm_tube_along_curve(b, yoke_pts, 0.0072, ring_segs=10, cap_ends=True),
        M_IDX["peek"], UV_LEATHER, "box", True
    )

    # 4. Lower Soft Wall Bumper Stand-Off Pad behind guitar body (Z=-0.18, touches back at Y=+0.058)
    _add_part(
        bm, lambda b: _bm_cyl(b, 0.018, 0.022, 0.044, segs=14),
        M_IDX["peek"], UV_PEEK, "box", True,
        Matrix.Translation((0.0, wall_y - 0.021, -0.18)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    )
    _add_part(
        bm, lambda b: _bm_cyl(b, 0.020, 0.020, 0.008, segs=14),
        M_IDX["peek"], UV_LEATHER, "box", True,
        Matrix.Translation((0.0, 0.060, -0.18)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    )

    return _finalize_object("HeroProp_GuitarWallBracket", bm, mats_list)


# ---------------------------------------------------------------------------
# PROP 2: WallArt_South_CorpusChristi (0.48 x 0.36 m Warm Wood Frame +
#         Golden-Hour Corpus Christi Bay Postcard + Pinned Guitar Chord Sheet!)
#   Front faces -Y_b (Godot +Z_g). South wall plane at Y_b = +0.022!
# ---------------------------------------------------------------------------
def build_wallart_corpus_christi(mats_list, M_IDX):
    bm = bmesh.new()
    w, h = 0.48, 0.36
    fw = 0.024
    wall_y = +0.022
    depth = 0.028  # Y from +0.024 (into wall) to -0.004 (proud)
    yc = wall_y - depth * 0.5 + 0.002

    # 4 Beveled Warm Mahogany/Walnut Gallery Frame Rails
    _add_part(bm, lambda b: _bm_box(b, w, depth, fw, 0.003, 1), M_IDX["wood"], UV_MAHOGANY, "box", True,
              Matrix.Translation((0.0, yc, +h * 0.5 - fw * 0.5)))
    _add_part(bm, lambda b: _bm_box(b, w, depth, fw, 0.003, 1), M_IDX["wood"], UV_MAHOGANY, "box", True,
              Matrix.Translation((0.0, yc, -h * 0.5 + fw * 0.5)))
    _add_part(bm, lambda b: _bm_box(b, fw, depth, h - 2 * fw + 0.004, 0.003, 1), M_IDX["wood"], UV_MAHOGANY, "box", True,
              Matrix.Translation((-w * 0.5 + fw * 0.5, yc, 0.0)))
    _add_part(bm, lambda b: _bm_box(b, fw, depth, h - 2 * fw + 0.004, 0.003, 1), M_IDX["wood"], UV_MAHOGANY, "box", True,
              Matrix.Translation((+w * 0.5 - fw * 0.5, yc, 0.0)))

    # Recessed Warm Maple Inner Liner Lip
    iw, ih = w - 2 * fw, h - 2 * fw
    _add_part(bm, lambda b: _bm_box(b, iw + 0.006, 0.010, ih + 0.006), M_IDX["wood"], UV_MAPLE_BONE, "box", False,
              Matrix.Translation((0.0, wall_y - 0.011, 0.0)))

    # Crisp 2K GDI+ Corpus Christi Bay Postcard Print Quad (facing -Y -> Godot +Z!)
    pw, ph = iw, ih
    py = wall_y - 0.017
    v0 = bm.verts.new((-pw * 0.5, py, -ph * 0.5))
    v1 = bm.verts.new((+pw * 0.5, py, -ph * 0.5))
    v2 = bm.verts.new((+pw * 0.5, py, +ph * 0.5))
    v3 = bm.verts.new((-pw * 0.5, py, +ph * 0.5))
    f_art = bm.faces.new((v0, v1, v2, v3))  # normal points -Y!
    bmesh.ops.recalc_face_normals(bm, faces=[f_art])
    if f_art.normal.y > 0:
        f_art.normal_flip()
    f_art.material_index = M_IDX["art"]
    f_art.smooth = False
    _set_uv_rect(bm, [f_art], *UV_ART_BAY, axis="front_xz")

    # Small Pinned Acoustic Guitar Chord Sheet beside frame (+X side, clear of Sabatier chart on -X & bookcase!)
    sw, sh = 0.155, 0.205
    sx_c, sz_c = +0.335, -0.015
    tilt = Matrix.Translation((sx_c, wall_y - 0.002, sz_c)) @ Matrix.Rotation(math.radians(-2.8), 4, "Y")
    nx, nz = 6, 8
    grid_v = []
    for iz in range(nz + 1):
        row = []
        vz = -0.5 + iz / nz  # -0.5 bottom .. +0.5 top
        # Realistic slight paper curl away from wall near bottom corners!
        curl_z = max(0.0, (0.38 - vz)) ** 1.7
        for ix in range(nx + 1):
            vx = -0.5 + ix / nx
            curl_x = 0.25 + 0.75 * abs(vx * 2.0) ** 1.3
            y_off = -0.002 - 0.0085 * curl_z * curl_x
            row.append(bm.verts.new(tilt @ Vector((vx * sw, y_off, vz * sh))))
        grid_v.append(row)

    f_sheet = []
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0_s, u1, v1_s = UV_ART_CHORDS
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((grid_v[iz][ix], grid_v[iz][ix + 1], grid_v[iz + 1][ix + 1], grid_v[iz + 1][ix]))
            if f.normal.y > 0:
                f.normal_flip()
            f.material_index = M_IDX["art"]
            f.smooth = True
            f_sheet.append(f)
            # Direct exact parametric UVs so tilted curl never distorts text!
            coords = [
                (ix / nx, iz / nz),
                ((ix + 1) / nx, iz / nz),
                ((ix + 1) / nx, (iz + 1) / nz),
                (ix / nx, (iz + 1) / nz),
            ]
            for loop, (cu, cv) in zip(f.loops, coords):
                loop[uv_layer].uv = (u0 + cu * (u1 - u0), v0_s + cv * (v1_s - v0_s))

    # Two Turned Brass Pushpins / Magnets pinning the top corners of the chord sheet!
    for px_s in (-sw * 0.40, +sw * 0.40):
        pin_xf = tilt @ Matrix.Translation((px_s, -0.0055, +sh * 0.44)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
        _add_part(bm, lambda b: _bm_cyl(b, 0.0058, 0.0046, 0.007, segs=12), M_IDX["metals"], UV_BRASS, "box", True, pin_xf)

    return _finalize_object("WallArt_South_CorpusChristi", bm, mats_list)


# ---------------------------------------------------------------------------
# PROP 3: WallArt_South_SabatierChart (0.58 x 0.38 m Engineering Stoichiometry Placard)
#   Front faces -Y_b (Godot +Z_g). South wall plane at Y_b = +0.022!
# ---------------------------------------------------------------------------
def build_wallart_sabatier_chart(mats_list, M_IDX):
    bm = bmesh.new()
    w, h = 0.58, 0.38
    fw = 0.013
    wall_y = +0.022
    depth = 0.018
    yc = wall_y - depth * 0.5 + 0.002

    # Anodized Gunmetal Slim Aerospace Frame
    _add_part(bm, lambda b: _bm_box(b, w, depth, fw, 0.002, 1), M_IDX["metals"], UV_GUNMETAL, "box", True,
              Matrix.Translation((0.0, yc, +h * 0.5 - fw * 0.5)))
    _add_part(bm, lambda b: _bm_box(b, w, depth, fw, 0.002, 1), M_IDX["metals"], UV_GUNMETAL, "box", True,
              Matrix.Translation((0.0, yc, -h * 0.5 + fw * 0.5)))
    _add_part(bm, lambda b: _bm_box(b, fw, depth, h - 2 * fw + 0.004, 0.002, 1), M_IDX["metals"], UV_GUNMETAL, "box", True,
              Matrix.Translation((-w * 0.5 + fw * 0.5, yc, 0.0)))
    _add_part(bm, lambda b: _bm_box(b, fw, depth, h - 2 * fw + 0.004, 0.002, 1), M_IDX["metals"], UV_GUNMETAL, "box", True,
              Matrix.Translation((+w * 0.5 - fw * 0.5, yc, 0.0)))
    # Solid backing plate
    _add_part(bm, lambda b: _bm_box(b, w - 0.01, 0.006, h - 0.01), M_IDX["metals"], UV_GUNMETAL, "box", False,
              Matrix.Translation((0.0, wall_y - 0.005, 0.0)))

    # Crisp 2K GDI+ Sabatier Cryo-ISRU Stoichiometry Placard Front Face
    pw, ph = w - 2 * fw, h - 2 * fw
    py = wall_y - 0.0145
    v0 = bm.verts.new((-pw * 0.5, py, -ph * 0.5))
    v1 = bm.verts.new((+pw * 0.5, py, -ph * 0.5))
    v2 = bm.verts.new((+pw * 0.5, py, +ph * 0.5))
    v3 = bm.verts.new((-pw * 0.5, py, +ph * 0.5))
    f_art = bm.faces.new((v0, v1, v2, v3))
    if f_art.normal.y > 0:
        f_art.normal_flip()
    f_art.material_index = M_IDX["art"]
    f_art.smooth = False
    _set_uv_rect(bm, [f_art], *UV_ART_SABATIER, axis="front_xz")

    # 4 Machined Brushed-Stainless Corner Standoff Caps
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            _add_part(
                bm, lambda b: _bm_cyl(b, 0.0062, 0.0058, 0.008, segs=12),
                M_IDX["metals"], UV_STAINLESS, "box", True,
                Matrix.Translation((sx * (w * 0.5 - 0.022), wall_y - 0.0175, sz * (h * 0.5 - 0.022)))
                @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )

    return _finalize_object("WallArt_South_SabatierChart", bm, mats_list)


# ---------------------------------------------------------------------------
# PROP 4: DeskProp_HeadphonesAndLogbook (y_min = 0.0 -> Blender z_min = 0.0!)
#   Studio Over-Ear Monitoring Headphones on Curved Walnut/Aluminum Stand +
#   Open Spiral-Bound Water Mass-Balance Logbook + Ballpoint Pen!
# ---------------------------------------------------------------------------
def build_deskprop_headphones_and_logbook(mats_list, M_IDX):
    bm = bmesh.new()

    # --- A. CURVED WALNUT & BRUSHED-ALUMINUM HEADPHONE STAND + STUDIO HEADPHONES ---
    # Placed at local (+0.125, +0.035, 0.0) in Blender -> Godot (+0.125, 0.0, -0.035), yaw -28 deg!
    hp_xf = Matrix.Translation((+0.125, +0.035, 0.0)) @ Matrix.Rotation(math.radians(-28.0), 4, "Z")

    # Chamfered walnut weighted base (z in [0.000, 0.016])
    base_prof = [(0.062, 0.000), (0.064, 0.003), (0.063, 0.013), (0.058, 0.016), (0.014, 0.0165)]
    _add_part(bm, lambda b: _bm_lathe(b, base_prof, segs=24, cap_bot=True, cap_top=True),
              M_IDX["wood"], UV_MAHOGANY, "box", True, hp_xf)
    # Brushed stainless stem collar
    _add_part(bm, lambda b: _bm_cyl(b, 0.014, 0.011, 0.014, segs=16),
              M_IDX["metals"], UV_STAINLESS, "box", True,
              hp_xf @ Matrix.Translation((0.0, +0.018, 0.021)))

    # Sweeping curved brushed-aluminum stand upright (rises to z=0.252)
    stem_pts = [
        Vector((0.0, +0.018, 0.016)),
        Vector((0.0, +0.030, 0.075)),
        Vector((0.0, +0.036, 0.145)),
        Vector((0.0, +0.022, 0.215)),
        Vector((0.0, +0.002, 0.248)),
    ]
    _add_part(bm, lambda b: _bm_tube_along_curve(b, stem_pts, (0.0075, 0.0045), ring_segs=10, cap_ends=True),
              M_IDX["metals"], UV_STAINLESS, "box", True, hp_xf)

    # Curved walnut top headphone saddle cradle at z=0.248
    cradle_pts = [
        Vector((-0.034, 0.0, 0.240)),
        Vector((-0.018, 0.0, 0.249)),
        Vector((0.000,  0.0, 0.252)),
        Vector((+0.018, 0.0, 0.249)),
        Vector((+0.034, 0.0, 0.240)),
    ]
    _add_part(bm, lambda b: _bm_tube_along_curve(b, cradle_pts, (0.006, 0.016), ring_segs=10, cap_ends=True),
              M_IDX["wood"], UV_MAHOGANY, "box", True, hp_xf)

    # SCULPTED STUDIO OVER-EAR HEADPHONES resting naturally on the cradle!
    # 1. Arched Padded Leatherette Headband (from left slider at X=-0.082, Z=0.175 over crown Z=0.264 to X=+0.082)
    hb_pts = []
    n_hb = 13
    for i in range(n_hb):
        a = math.radians(168.0 - i * (156.0 / (n_hb - 1)))  # 168 deg (-X) -> 12 deg (+X)
        hx = math.cos(a) * 0.084
        hz = 0.168 + math.sin(a) * 0.098
        hb_pts.append(Vector((hx, 0.0, hz)))
    _add_part(bm, lambda b: _bm_tube_along_curve(b, hb_pts, (0.0155, 0.0085), ring_segs=8, cap_ends=True),
              M_IDX["peek"], UV_LEATHER, "box", True, hp_xf)

    # 2. Twin Brushed-Steel Adjustment Sliders, Yoke Forks, Elliptical Earcups & Plush Memory-Foam Earpads!
    for sx in (-1.0, 1.0):
        # Metal slider + curved fork down to earcup center (X = sx*0.062, Z = 0.118)
        fork_pts = [
            Vector((sx * 0.082, 0.0, 0.180)),
            Vector((sx * 0.086, 0.0, 0.150)),
            Vector((sx * 0.082, 0.0, 0.120)),
        ]
        _add_part(bm, lambda b, p=fork_pts: _bm_tube_along_curve(b, p, (0.0038, 0.0065), ring_segs=6, cap_ends=True),
                  M_IDX["metals"], UV_STAINLESS, "box", True, hp_xf)
        # Pivot hinge barrel
        _add_part(bm, lambda b: _bm_cyl(b, 0.0065, 0.0065, 0.018, segs=8),
                  M_IDX["metals"], UV_CHROME, "box", True,
                  hp_xf @ Matrix.Translation((sx * 0.084, 0.0, 0.152)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))

        # Earcup coordinate frame (angled gently inward at bottom like real resting headphones!)
        cup_xf = (
            hp_xf
            @ Matrix.Translation((sx * 0.062, 0.0, 0.112))
            @ Matrix.Rotation(sx * math.radians(14.0), 4, "Y")
        )
        # Outer anodized gunmetal acoustic housing (contoured elliptical shell)
        _add_part(bm, lambda b: _bm_sphere(b, 0.018, 0.036, 0.044, u_segs=14, v_segs=8),
                  M_IDX["metals"], UV_GUNMETAL, "box", True,
                  cup_xf @ Matrix.Translation((sx * 0.012, 0.0, 0.0)))
        # Machined brushed-silver studio trim ring on outer shell!
        ring_pts = [
            Vector((sx * 0.025, math.cos(2 * math.pi * k / 14) * 0.027, math.sin(2 * math.pi * k / 14) * 0.034))
            for k in range(14)
        ]
        _add_part(bm, lambda b, p=ring_pts: _bm_tube_along_curve(b, p, 0.0026, ring_segs=5, closed=True),
                  M_IDX["metals"], UV_CHROME, "box", True, cup_xf)
        # Plush toroidal elliptical memory-foam earpad (resting inward toward -sx!)
        pad_pts = [
            Vector((-sx * 0.004, math.cos(2 * math.pi * k / 16) * 0.031, math.sin(2 * math.pi * k / 16) * 0.040))
            for k in range(16)
        ]
        _add_part(bm, lambda b, p=pad_pts: _bm_tube_along_curve(b, p, (0.0115, 0.0125), ring_segs=8, closed=True),
                  M_IDX["peek"], UV_LEATHER, "box", True, cup_xf)
        # Inner dark driver acoustic grille disc
        _add_part(bm, lambda b: _bm_cyl(b, 0.026, 0.026, 0.004, segs=12),
                  M_IDX["peek"], UV_PEEK, "box", True,
                  cup_xf @ Matrix.Translation((-sx * 0.001, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y") @ Matrix.Diagonal((1.0, 1.0, 1.25, 1.0)))

    # Coiled studio cable resting cleanly on desk around walnut base (z >= 0.0025) + 6.35mm gold TRS plug!
    coil_pts = []
    for k in range(26):
        t = k / 25.0
        ang = t * 2.0 * math.pi * 1.45 - 0.6
        rad = 0.068 + 0.008 * math.sin(t * math.pi)
        cx = math.cos(ang) * rad
        cy = math.sin(ang) * rad
        cz = 0.0030 + 0.001 * (k % 2)
        coil_pts.append(Vector((cx, cy, cz)))
    _add_part(bm, lambda b: _bm_tube_along_curve(b, coil_pts, 0.0026, ring_segs=5, cap_ends=True),
              M_IDX["peek"], UV_LEATHER, "box", True, hp_xf)
    # 6.35mm Studio TRS Plug (knurled collar + brass tip) at cable end
    plug_p = coil_pts[-1]
    plug_dir = (coil_pts[-1] - coil_pts[-2]).normalized()
    plug_ang = math.atan2(plug_dir.y, plug_dir.x)
    plug_xf = hp_xf @ Matrix.Translation((plug_p.x, plug_p.y, 0.0055)) @ Matrix.Rotation(plug_ang, 4, "Z") @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    _add_part(bm, lambda b: _bm_cyl(b, 0.0052, 0.0046, 0.024, segs=10), M_IDX["metals"], UV_GUNMETAL, "box", True, plug_xf)
    _add_part(bm, lambda b: _bm_cyl(b, 0.0031, 0.0026, 0.024, segs=10), M_IDX["metals"], UV_BRASS, "box", True,
              plug_xf @ Matrix.Translation((0.0, 0.0, 0.022)))

    # --- B. OPEN SPIRAL-BOUND WATER MASS-BALANCE LOGBOOK ---
    # Placed at local (-0.040, -0.045, 0.0) in Blender -> Godot (-0.040, 0.0, +0.045), angled +10 deg!
    log_xf = Matrix.Translation((-0.040, -0.045, 0.0)) @ Matrix.Rotation(math.radians(+10.0), 4, "Z")
    pw, ph = 0.106, 0.158  # each page 10.6 x 15.8 cm -> full spread 22.0 x 15.8 cm!
    spine_gap = 0.005

    # Hardcover dark teal-slate cover boards underneath left & right pages (z in [0.000, 0.003])
    for side in (-1.0, 1.0):
        _add_part(
            bm, lambda b: _bm_box(b, pw + 0.006, ph + 0.008, 0.003, 0.0008, 1),
            M_IDX["peek"], UV_PEEK, "box", True,
            log_xf @ Matrix.Translation((side * (spine_gap + pw * 0.5), 0.0, 0.0015))
        )

    # Gently arched open left & right page blocks with crisp 2K GDI+ Water Mass-Balance Spread UVs!
    u_l0, v_b0, u_r1, v_b1 = UV_ART_LOGBOOK
    u_mid = 0.5 * (u_l0 + u_r1)
    uv_layer = bm.loops.layers.uv.verify()

    for side_idx, side in enumerate((-1.0, 1.0)):
        nx_p, ny_p = 6, 2
        # Build top arched page surface + extruded bottom thickness block down to z=0.003
        top_grid = []
        bot_grid = []
        for iy in range(ny_p + 1):
            ty = iy / ny_p  # 0 = bottom (-Y, closest to viewer), 1 = top (+Y)
            py = (ty - 0.5) * ph
            row_t, row_b = [], []
            for ix in range(nx_p + 1):
                tx = ix / nx_p  # 0 = inner spine, 1 = outer edge
                px = side * (spine_gap + tx * pw)
                # Natural open-book page arch: dips near spine, arches up gently, settles at outer edge!
                arch = 0.0055 * math.sin(tx * math.pi) * (1.0 - 0.15 * tx)
                pz_top = 0.0075 + 0.0035 * tx + arch
                row_t.append(bm.verts.new(log_xf @ Vector((px, py, pz_top))))
                row_b.append(bm.verts.new(log_xf @ Vector((px, py, 0.003))))
            top_grid.append(row_t)
            bot_grid.append(row_b)

        # Top readable pages
        for iy in range(ny_p):
            for ix in range(nx_p):
                if side < 0:
                    verts_q = (top_grid[iy][ix + 1], top_grid[iy][ix], top_grid[iy + 1][ix], top_grid[iy + 1][ix + 1])
                    us = [u_l0 + (1.0 - (ix + 1) / nx_p) * (u_mid - u_l0),
                          u_l0 + (1.0 - ix / nx_p) * (u_mid - u_l0),
                          u_l0 + (1.0 - ix / nx_p) * (u_mid - u_l0),
                          u_l0 + (1.0 - (ix + 1) / nx_p) * (u_mid - u_l0)]
                else:
                    verts_q = (top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix])
                    us = [u_mid + (ix / nx_p) * (u_r1 - u_mid),
                          u_mid + ((ix + 1) / nx_p) * (u_r1 - u_mid),
                          u_mid + ((ix + 1) / nx_p) * (u_r1 - u_mid),
                          u_mid + (ix / nx_p) * (u_r1 - u_mid)]
                vs = [v_b0 + (iy / ny_p) * (v_b1 - v_b0),
                      v_b0 + (iy / ny_p) * (v_b1 - v_b0),
                      v_b0 + ((iy + 1) / ny_p) * (v_b1 - v_b0),
                      v_b0 + ((iy + 1) / ny_p) * (v_b1 - v_b0)]
                f = bm.faces.new(verts_q)
                if f.normal.z < 0:
                    f.normal_flip()
                f.material_index = M_IDX["art"]
                f.smooth = True
                for loop, u_val, v_val in zip(f.loops, us, vs):
                    loop[uv_layer].uv = (u_val, v_val)

        # Paper page-block edge walls (outer, top, bottom -> cream paper corner of artwork atlas)
        edge_faces = []
        for iy in range(ny_p):
            edge_faces.append(bm.faces.new((bot_grid[iy][nx_p], bot_grid[iy + 1][nx_p], top_grid[iy + 1][nx_p], top_grid[iy][nx_p])))
        for ix in range(nx_p):
            edge_faces.append(bm.faces.new((bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix])))
            edge_faces.append(bm.faces.new((bot_grid[ny_p][ix + 1], bot_grid[ny_p][ix], top_grid[ny_p][ix], top_grid[ny_p][ix + 1])))
        bmesh.ops.recalc_face_normals(bm, faces=edge_faces)
        for f in edge_faces:
            f.material_index = M_IDX["art"]
            f.smooth = False
        _set_uv_rect(bm, edge_faces, 0.02, 0.02, 0.12, 0.10, axis="box")

    # 11 Metallic Wire-O Spiral Binding Rings running down the center spine!
    for ri in range(11):
        ry = -ph * 0.45 + ri * (ph * 0.90 / 10.0)
        ring_pts = [
            Vector((math.cos(2 * math.pi * k / 8) * 0.0072, ry, 0.0095 + math.sin(2 * math.pi * k / 8) * 0.0072))
            for k in range(8)
        ]
        _add_part(bm, lambda b, p=ring_pts: _bm_tube_along_curve(b, p, 0.0011, ring_segs=4, closed=True),
                  M_IDX["metals"], UV_STAINLESS, "box", True, log_xf)

    # --- C. BALLPOINT PEN resting diagonally across the right open logbook page! ---
    pen_xf = (
        log_xf
        @ Matrix.Translation((+0.062, -0.022, 0.0195))
        @ Matrix.Rotation(math.radians(-24.0), 4, "Z")
        @ Matrix.Rotation(math.radians(90.0), 4, "X")
    )
    # Teal grip barrel
    _add_part(bm, lambda b: _bm_cyl(b, 0.0046, 0.0044, 0.102, segs=12), M_IDX["peek"], UV_TEAL_SOLID, "box", True, pen_xf)
    # Tapered chrome writing cone + nib
    _add_part(bm, lambda b: _bm_cyl(b, 0.0044, 0.0010, 0.024, segs=12), M_IDX["metals"], UV_CHROME, "box", True,
              pen_xf @ Matrix.Translation((0.0, 0.0, -0.063)))
    # Chrome click plunger & pocket clip
    _add_part(bm, lambda b: _bm_cyl(b, 0.0032, 0.0030, 0.014, segs=10), M_IDX["metals"], UV_CHROME, "box", True,
              pen_xf @ Matrix.Translation((0.0, 0.0, +0.058)))
    _add_part(bm, lambda b: _bm_box(b, 0.0022, 0.004, 0.042, 0.0005, 1), M_IDX["metals"], UV_CHROME, "box", True,
              pen_xf @ Matrix.Translation((0.0, -0.0056, +0.028)))

    return _finalize_object("DeskProp_HeadphonesAndLogbook", bm, mats_list)


# ---------------------------------------------------------------------------
# PROP 5: DeskProp_BrickCoastersAndMug (y_min = 0.0 -> Blender z_min = 0.0!)
#   Pair of Raw Sintered Martian-Brick Coasters (0 kg Earth!) +
#   Warm Terracotta Glazed Ceramic Mug + Clip-On Brass Guitar Capo & 3 Picks!
# ---------------------------------------------------------------------------
def build_deskprop_brick_coasters_and_mug(mats_list, M_IDX):
    bm = bmesh.new()

    # 1. Pair of Raw Sintered Martian-Basalt Brick Coasters (0 kg Earth! Slightly chipped beveled slabs)
    def add_martian_coaster(cx, cy, size_xy, thick, yaw_deg, seed_val):
        rng = np.random.default_rng(seed_val)
        c_xf = Matrix.Translation((cx, cy, thick * 0.5)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        before_v = set(bm.verts)
        f_c, v_c = _add_part(
            bm, lambda b: _bm_box(b, size_xy, size_xy, thick, 0.0022, 2),
            M_IDX["brick_cer"], UV_MARS_BRICK, "box", True, c_xf
        )
        # Subtle organic hand-sintered surface micro-relief (never lifting below z=0.0!)
        for v in v_c:
            if v.co.z > 0.002:
                v.co.x += float(rng.normal(0.0, 0.00045))
                v.co.y += float(rng.normal(0.0, 0.00045))
                v.co.z += float(rng.normal(0.0, 0.00025))
            else:
                v.co.z = 0.0

    # Coaster 1: local (-0.045, -0.105) -> Godot (-0.045, 0, +0.105) -> 19.7 cm clear of generic mug & 5.1 cm clear of mouse!
    add_martian_coaster(-0.045, -0.105, 0.094, 0.0115, +5.0, 1001)
    # Coaster 2: local (+0.075, +0.025) -> Godot (+0.075, 0, -0.025) -> cleanly clear of both mouse & generic mug!
    add_martian_coaster(+0.075, +0.025, 0.090, 0.0110, -14.0, 1002)

    # 2. Artisan Wheel-Thrown Warm Terracotta Glazed Ceramic Mug resting squarely on Coaster 1 (z=0.0115)
    mug_xf = Matrix.Translation((-0.045, -0.105, 0.0115)) @ Matrix.Rotation(math.radians(-32.0), 4, "Z")
    # Smooth lathe profile: raw clay foot ring -> softly belly-swelled glazed body -> rolled lip -> recessed interior
    mug_prof = [
        (0.032, 0.000),
        (0.034, 0.004),
        (0.036, 0.012),  # unglazed stoneware foot transition
        (0.040, 0.032),
        (0.041, 0.064),
        (0.039, 0.090),
        (0.0405, 0.096), # subtle rolled ceramic rim lip
        (0.0385, 0.099),
        (0.0355, 0.096),
        (0.0345, 0.072), # interior wall down past coffee meniscus
    ]
    _add_part(bm, lambda b: _bm_lathe(b, mug_prof, segs=24, cap_bot=True, cap_top=False),
              M_IDX["brick_cer"], UV_TERRACOTTA, "cyl_z", True, mug_xf)

    # Sculpted curved C-loop ceramic mug handle (+X side)
    h_pts = [
        Vector((0.037, 0.0, 0.077)),
        Vector((0.056, 0.0, 0.076)),
        Vector((0.064, 0.0, 0.062)),
        Vector((0.063, 0.0, 0.040)),
        Vector((0.053, 0.0, 0.025)),
        Vector((0.036, 0.0, 0.024)),
    ]
    _add_part(bm, lambda b: _bm_tube_along_curve(b, h_pts, (0.0052, 0.0068), ring_segs=10, cap_ends=False),
              M_IDX["brick_cer"], (0.62, 0.35, 0.88, 0.72), "box", True, mug_xf)

    # Glossy dark freshly-brewed coffee liquid meniscus inside mug (z=0.084)
    _add_part(bm, lambda b: _bm_cyl(b, 0.0352, 0.0352, 0.002, segs=20),
              M_IDX["peek"], UV_COFFEE, "box", True,
              mug_xf @ Matrix.Translation((0.0, 0.0, 0.084)))

    # 3. Sculpted Clip-On Brushed Brass Guitar Capo resting on Coaster 2 (z=0.0110)
    capo_xf = Matrix.Translation((+0.068, +0.032, 0.0110)) @ Matrix.Rotation(math.radians(+36.0), 4, "Z")
    # Upper brass fretboard clamp bar
    _add_part(bm, lambda b: _bm_box(b, 0.056, 0.011, 0.007, 0.002, 1),
              M_IDX["metals"], UV_BRASS, "box", True,
              capo_xf @ Matrix.Translation((0.008, 0.0, 0.013)))
    # Dark silicone rubber fretboard cushion pad underneath bar
    _add_part(bm, lambda b: _bm_box(b, 0.050, 0.008, 0.004, 0.001, 1),
              M_IDX["peek"], UV_LEATHER, "box", True,
              capo_xf @ Matrix.Translation((0.009, 0.0, 0.008)))
    # Curved lower neck-wrap jaw & hinged spring-squeeze lever handles (resting on coaster!)
    jaw_pts = [
        Vector((+0.026, 0.0, 0.004)),
        Vector((+0.004, 0.0, 0.003)),
        Vector((-0.018, 0.0, 0.006)),
        Vector((-0.024, 0.0, 0.013)),
        Vector((-0.016, 0.0, 0.014)),
    ]
    _add_part(bm, lambda b: _bm_tube_along_curve(b, jaw_pts, (0.0040, 0.0052), ring_segs=8, cap_ends=True),
              M_IDX["metals"], UV_BRASS, "box", True, capo_xf)
    # Twin ergonomic brass trigger squeeze handles sticking left (-X)
    _add_part(bm, lambda b: _bm_box(b, 0.038, 0.008, 0.005, 0.0015, 1),
              M_IDX["metals"], UV_BRASS, "box", True,
              capo_xf @ Matrix.Translation((-0.036, -0.007, 0.006)) @ Matrix.Rotation(math.radians(16.0), 4, "Z"))
    _add_part(bm, lambda b: _bm_box(b, 0.034, 0.008, 0.005, 0.0015, 1),
              M_IDX["metals"], UV_BRASS, "box", True,
              capo_xf @ Matrix.Translation((-0.035, +0.008, 0.012)) @ Matrix.Rotation(math.radians(-18.0), 4, "Z"))
    # Pivot hinge pin
    _add_part(bm, lambda b: _bm_cyl(b, 0.0035, 0.0035, 0.014, segs=10),
              M_IDX["metals"], UV_CHROME, "box", True,
              capo_xf @ Matrix.Translation((-0.018, 0.0, 0.009)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))

    # 4. Three Beveled Teardrop Acoustic Guitar Picks resting on Coaster 2!
    def add_guitar_pick(px, py, pz, yaw_deg, pitch_deg, mat_key, uv_r):
        # Classic teardrop guitar pick outline (26 x 30 mm, 1.4 mm thick)
        pts_2d = [
            (0.000, -0.015), (0.008, -0.005), (0.013, 0.006),
            (0.010, 0.013), (0.000, 0.015), (-0.010, 0.013),
            (-0.013, 0.006), (-0.008, -0.005)
        ]
        xf = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z") @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        def make_pick(b):
            vb = [b.verts.new((x, y, 0.0)) for (x, y) in pts_2d]
            vt = [b.verts.new((x * 0.94, y * 0.94, 0.0018)) for (x, y) in pts_2d]
            b.faces.new(list(reversed(vb)))
            b.faces.new(vt)
            for k in range(len(pts_2d)):
                k1 = (k + 1) % len(pts_2d)
                b.faces.new((vb[k], vb[k1], vt[k1], vt[k]))
        _add_part(bm, make_pick, M_IDX[mat_key], uv_r, "box", True, xf)

    add_guitar_pick(+0.096, +0.004, 0.0110, +24.0, 0.0, "peek", UV_TORT_PICK)   # Tortoiseshell pick
    add_guitar_pick(+0.079, -0.004, 0.0112, -38.0, 2.5, "wood", UV_MAPLE_BONE)  # Cream pearloid pick
    add_guitar_pick(+0.056, +0.006, 0.0110, +72.0, 0.0, "peek", UV_TEAL_SOLID)  # Meridian teal pick!

    return _finalize_object("DeskProp_BrickCoastersAndMug", bm, mats_list)


# ---------------------------------------------------------------------------
# PROP 6: Caddy_ToolRollAndWaterBottle (y_min = 0.0 -> Blender z_min = 0.0!)
#   Resting flush on South-wall low bench (0.76 W x 0.36 D, headroom 0.47 m):
#   - Brushed stainless 1.0 L insulated water bottle with teal ECLSS badge
#   - Rolled waxed-canvas guitar-string/hex-key pouch + leather cinch straps + peeking bronze strings & hex keys
#   - Spare pair of folded/paired desert-weave hab slippers
# ---------------------------------------------------------------------------
def build_caddy_toolroll_and_bottle(mats_list, M_IDX):
    bm = bmesh.new()

    # --- A. BRUSHED STAINLESS 1.0 L INSULATED WATER BOTTLE ---
    # Placed at (-0.24, +0.03, 0.0) -> Godot (-0.24, 0.0, -0.03), height 0.248 m
    bot_xf = Matrix.Translation((-0.24, +0.03, 0.0))
    # Stainless insulated flask body (bottom rounded heel -> cylindrical body -> tapered shoulder -> neck)
    bot_prof = [
        (0.038, 0.000),
        (0.043, 0.005),
        (0.0435, 0.168),
        (0.041, 0.184),
        (0.030, 0.204),
        (0.028, 0.214),
    ]
    _add_part(bm, lambda b: _bm_lathe(b, bot_prof, segs=20, cap_bot=True, cap_top=True),
              M_IDX["metals"], UV_STAINLESS, "cyl_z", True, bot_xf)

    # Meridian Teal Silicone Grip Sleeve Band around mid-body with "H1-WTR // ECLSS" Water-Drop Badge facing -Y!
    sleeve_prof = [(0.0446, 0.042), (0.0448, 0.146)]
    _add_part(bm, lambda b: _bm_lathe(b, sleeve_prof, segs=20, cap_bot=False, cap_top=False),
              M_IDX["peek"], UV_TEAL_BADGE, "cyl_z", True, bot_xf)
    # Top/bottom sleeve bevel rims
    for rz in (0.042, 0.146):
        _add_part(bm, lambda b: _bm_cyl(b, 0.0446, 0.0446, 0.003, segs=20),
                  M_IDX["peek"], UV_TEAL_SOLID, "box", True, bot_xf @ Matrix.Translation((0.0, 0.0, rz)))

    # Matte Dark PEEK Wide-Mouth Screw Lid + Hinged Carry Loop!
    lid_prof = [(0.0305, 0.212), (0.0315, 0.215), (0.0315, 0.236), (0.0285, 0.240)]
    _add_part(bm, lambda b: _bm_lathe(b, lid_prof, segs=18, cap_bot=True, cap_top=True),
              M_IDX["peek"], UV_PEEK, "box", True, bot_xf)
    # Stainless trim collar ring on cap
    _add_part(bm, lambda b: _bm_cyl(b, 0.0318, 0.0318, 0.004, segs=18),
              M_IDX["metals"], UV_STAINLESS, "box", True, bot_xf @ Matrix.Translation((0.0, 0.0, 0.216)))
    # Pivoted carry handle loop arched over lid
    loop_pts = [
        Vector((-0.029, 0.0, 0.228)),
        Vector((-0.033, 0.0, 0.244)),
        Vector((-0.018, 0.0, 0.256)),
        Vector((+0.018, 0.0, 0.256)),
        Vector((+0.033, 0.0, 0.244)),
        Vector((+0.029, 0.0, 0.228)),
    ]
    _add_part(bm, lambda b: _bm_tube_along_curve(b, loop_pts, 0.0038, ring_segs=8, cap_ends=True),
              M_IDX["peek"], UV_PEEK, "box", True, bot_xf)

    # --- B. ROLLED WAXED-CANVAS GUITAR-STRING & HEX-KEY TOOL ROLL ---
    # Placed at (-0.035, -0.01, 0.0) -> Godot (-0.035, 0.0, +0.01), angled +8 deg!
    roll_xf = Matrix.Translation((-0.035, -0.01, 0.0)) @ Matrix.Rotation(math.radians(+8.0), 4, "Z")
    r_len = 0.200
    r_rad_y = 0.041
    r_rad_z = 0.033  # gently gravity-settled oval cross-section resting flat on bench!

    # Main rolled canvas bundle with realistic tucked flap ridge along top-front!
    roll_rings = []
    n_x, n_th = 6, 14
    for ix in range(n_x + 1):
        t = ix / n_x
        px = (t - 0.5) * r_len
        # Slight cinch-waist compression where the 2 leather straps squeeze at t=0.27 & t=0.73!
        cinch = 1.0 - 0.11 * math.exp(-((t - 0.27) / 0.075) ** 2) - 0.11 * math.exp(-((t - 0.73) / 0.075) ** 2)
        ring = []
        for s in range(n_th):
            a = 2.0 * math.pi * s / n_th
            # Subtle spiral outer-flap step at angle ~-0.6 rad
            flap = 1.0 + (0.06 if (a > 5.2 or a < 0.4) else 0.0)
            vy = math.cos(a) * r_rad_y * cinch * flap
            vz = r_rad_z + math.sin(a) * r_rad_z * cinch * flap
            vz = max(0.0025, vz)  # leaves exact room for cinch strap bottom flush at z=0.000!
            ring.append(bm.verts.new(roll_xf @ Vector((px, vy, vz))))
        roll_rings.append(ring)

    f_roll = []
    for ix in range(n_x):
        r0, r1 = roll_rings[ix], roll_rings[ix + 1]
        for s in range(n_th):
            s1 = (s + 1) % n_th
            f_roll.append(bm.faces.new((r0[s], r1[s], r1[s1], r0[s1])))
    # Recessed spiral-rolled inner cloth end caps
    for end_idx, sx in ((0, -1.0), (n_x, +1.0)):
        c_end = bm.verts.new(roll_xf @ Vector((sx * (r_len * 0.5 - 0.010), 0.0, r_rad_z)))
        r_e = roll_rings[end_idx]
        for s in range(n_th):
            s1 = (s + 1) % n_th
            if sx < 0:
                f_roll.append(bm.faces.new((r_e[s1], r_e[s], c_end)))
            else:
                f_roll.append(bm.faces.new((r_e[s], r_e[s1], c_end)))
    bmesh.ops.recalc_face_normals(bm, faces=f_roll)
    for f in f_roll:
        f.material_index = M_IDX["textiles"]
        f.smooth = True
    _set_uv_rect(bm, f_roll, *UV_CANVAS, axis="box")

    # Twin Dark Leather Cinch Straps + Brushed Brass D-Ring Buckles at t=0.27 & t=0.73!
    for sx in (-0.046, +0.046):
        strap_pts = [
            Vector((sx, math.cos(2 * math.pi * k / 14) * (r_rad_y * 0.94), max(0.0032, r_rad_z + math.sin(2 * math.pi * k / 14) * (r_rad_z * 0.94))))
            for k in range(14)
        ]
        _, v_st = _add_part(bm, lambda b, p=strap_pts: _bm_tube_along_curve(b, p, (0.0068, 0.0026), ring_segs=6, closed=True),
                            M_IDX["peek"], UV_LEATHER, "box", True, roll_xf)
        for v in v_st:
            if v.co.z < 0.0:
                v.co.z = 0.0
        # Brushed brass buckle frame sitting cleanly on top-front of strap
        _add_part(bm, lambda b: _bm_box(b, 0.018, 0.014, 0.005, 0.001, 1),
                  M_IDX["metals"], UV_BRASS, "box", True,
                  roll_xf @ Matrix.Translation((sx, -0.014, r_rad_z * 1.82)) @ Matrix.Rotation(math.radians(-22.0), 4, "X"))

    # Peeking out of the right end of the canvas roll: Coiled Phosphor-Bronze String Ring + 2 Chrome Hex Keys!
    str_coil_pts = [
        Vector((+r_len * 0.5 + 0.016 + math.cos(2 * math.pi * k / 18) * 0.022,
                -0.006 + math.sin(2 * math.pi * k / 18) * 0.016,
                0.014 + math.sin(2 * math.pi * k / 18) * 0.012))
        for k in range(18)
    ]
    _add_part(bm, lambda b: _bm_tube_along_curve(b, str_coil_pts, 0.0014, ring_segs=6, closed=True),
              M_IDX["metals"], UV_BRASS, "box", True, roll_xf)
    # 2 L-shaped Chrome Truss-Rod / Bridge Hex Allen Keys peeking out of right pouch end
    for ki, (ky, kz, kr, rot_x) in enumerate(((+0.012, 0.024, 0.0022, 18.0), (+0.004, 0.036, 0.0017, -28.0))):
        hk_pts = [
            Vector((+r_len * 0.5 - 0.025, ky, kz)),
            Vector((+r_len * 0.5 + 0.032, ky, kz)),
            Vector((+r_len * 0.5 + 0.034, ky + math.cos(math.radians(rot_x)) * 0.016, kz + math.sin(math.radians(rot_x)) * 0.016)),
        ]
        _add_part(bm, lambda b, p=hk_pts, r=kr: _bm_tube_along_curve(b, p, r, ring_segs=6, cap_ends=True),
                  M_IDX["metals"], UV_CHROME, "box", False, roll_xf)

    # --- C. SPARE PAIR OF ERGONOMIC DESERT-WEAVE HAB SLIPPERS ---
    # Placed at (+0.20, -0.01, 0.0) -> cleanly inside bench X in [+0.09..+0.33], Y in [-0.14..+0.13]!
    def add_hab_slipper(cx, cy, yaw_deg, mirror_x=1.0):
        sl_xf = Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        # Ergonomic foot-sole contour (length 0.245 m along Y, width ~0.092 m along X)
        n_s = 20
        sole_outline = []
        for k in range(n_s):
            a = 2.0 * math.pi * k / n_s
            # Y: -0.122 (toe forward -Y) to +0.122 (heel +Y)
            sy = math.sin(a) * 0.122
            # Wider forefoot near toe (-Y), gently pinched arch, rounded heel (+Y)
            t_foot = (sy + 0.122) / 0.244  # 0=toe, 1=heel
            w_scale = 0.044 * (1.08 - 0.24 * t_foot + 0.14 * math.sin(t_foot * math.pi))
            # Subtle ergonomic medial arch curve
            arch_shift = mirror_x * 0.005 * math.sin(t_foot * math.pi)
            sx = math.cos(a) * w_scale + arch_shift
            sole_outline.append((sx, sy))

        # Cork/rubber outsole (z in [0.000, 0.013])
        vb = [bm.verts.new(sl_xf @ Vector((x, y, 0.000))) for (x, y) in sole_outline]
        vt = [bm.verts.new(sl_xf @ Vector((x * 0.96, y * 0.98, 0.013))) for (x, y) in sole_outline]
        f_sole = [bm.faces.new(list(reversed(vb))), bm.faces.new(vt)]
        for k in range(n_s):
            k1 = (k + 1) % n_s
            f_sole.append(bm.faces.new((vb[k], vb[k1], vt[k1], vt[k])))
        bmesh.ops.recalc_face_normals(bm, faces=f_sole)
        for f in f_sole:
            f.material_index = M_IDX["textiles"]
            f.smooth = True
        _set_uv_rect(bm, f_sole, *UV_SLIP_CORK, axis="box")

        # Sculpted Terracotta-and-Sand Desert-Weave Upper Vamp (arching softly over forefoot Y in [-0.118, +0.028]!)
        vamp_rows = 5
        vamp_cols = 7
        vg_out = []
        vg_in = []
        for ir in range(vamp_rows + 1):
            tr = ir / vamp_rows  # 0=closed toe tip (-0.118), 1=open instep throat (+0.025)
            py = -0.118 + tr * 0.142
            # Dome height rises smoothly from 0.013 at toe tip to 0.048 at instep arch!
            dome_h = 0.013 + 0.039 * (math.sin(min(1.0, tr * 1.15) * math.pi * 0.5) ** 0.72)
            # Half-width follows forefoot contour
            hw = 0.043 * math.sin(max(0.12, min(0.95, 0.12 + tr * 0.72)) * math.pi)
            row_o, row_i = [], []
            for ic in range(vamp_cols + 1):
                ang = math.pi * ic / vamp_cols  # 0 (+X) -> pi (-X) over top
                vx = math.cos(ang) * hw + mirror_x * 0.004 * tr
                vz = 0.012 + math.sin(ang) * (dome_h - 0.012)
                row_o.append(bm.verts.new(sl_xf @ Vector((vx, py, vz))))
                row_i.append(bm.verts.new(sl_xf @ Vector((vx * 0.88, py, max(0.013, vz - 0.005)))))
            vg_out.append(row_o)
            vg_in.append(row_i)

        f_vamp = []
        for ir in range(vamp_rows):
            for ic in range(vamp_cols):
                f_vamp.append(bm.faces.new((vg_out[ir][ic], vg_out[ir][ic + 1], vg_out[ir + 1][ic + 1], vg_out[ir + 1][ic])))
                f_vamp.append(bm.faces.new((vg_in[ir][ic + 1], vg_in[ir][ic], vg_in[ir + 1][ic], vg_in[ir + 1][ic + 1])))
        # Close thick rolled cuff at open instep throat (ir = vamp_rows)
        for ic in range(vamp_cols):
            f_vamp.append(bm.faces.new((vg_out[vamp_rows][ic], vg_out[vamp_rows][ic + 1], vg_in[vamp_rows][ic + 1], vg_in[vamp_rows][ic])))
        bmesh.ops.recalc_face_normals(bm, faces=f_vamp)
        for f in f_vamp:
            f.material_index = M_IDX["textiles"]
            f.smooth = True
        _set_uv_rect(bm, f_vamp, *UV_SLIP_WEAVE, axis="top_xy")

    # Left & Right slippers tucked side-by-side organically on the right side of the bench
    add_hab_slipper(+0.155, -0.008, +7.0, mirror_x=+1.0)
    add_hab_slipper(+0.268, -0.014, -5.0, mirror_x=-1.0)

    return _finalize_object("Caddy_ToolRollAndWaterBottle", bm, mats_list)


# ---------------------------------------------------------------------------
# MAIN BUILD, BUDGET AUDIT & GLB EXPORT
# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_dir = SCRATCH_TEX_DIR if os.path.exists(os.path.dirname(os.path.dirname(SCRATCH_TEX_DIR))) else tempfile.mkdtemp(prefix="mateo_tex_")
    mats_dict = build_all_6_materials(tex_dir)
    mat_keys = ["wood", "art", "metals", "peek", "brick_cer", "textiles"]
    mats_list = [mats_dict[k] for k in mat_keys]
    M_IDX = {k: i for i, k in enumerate(mat_keys)}

    objs = [
        build_hero_travel_guitar(mats_list, M_IDX),
        build_hero_guitar_wall_bracket(mats_list, M_IDX),
        build_wallart_corpus_christi(mats_list, M_IDX),
        build_wallart_sabatier_chart(mats_list, M_IDX),
        build_deskprop_headphones_and_logbook(mats_list, M_IDX),
        build_deskprop_brick_coasters_and_mug(mats_list, M_IDX),
        build_caddy_toolroll_and_bottle(mats_list, M_IDX),
    ]

    # Audit triangles, materials & resting prop Z_min (Godot Y_min)!
    total_tris = 0
    print("\n=== H1 B3 MATEO DELGADO HERO PROP PACK AUDIT ===")
    for obj in objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        total_tris += tris
        zs = [v.co.z for v in mesh.vertices]
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        print(
            f"  {obj.name:<32s} | tris={tris:5d} | "
            f"X=[{min(xs):+.3f},{max(xs):+.3f}] Y_b=[{min(ys):+.3f},{max(ys):+.3f}] Z_up=[{min(zs):+.4f},{max(zs):+.4f}]"
        )
        # Assert resting props sit strictly flush at z_min = 0.000!
        if obj.name.startswith(("DeskProp_", "Caddy_")):
            assert abs(min(zs)) < 0.001, f"{obj.name} z_min={min(zs):.5f} != 0.0!"

    mat_count = len(bpy.data.materials)
    print(f"TOTAL TRIANGLES : {total_tris} / 12000")
    print(f"TOTAL MATERIALS : {mat_count} / 6")
    assert total_tris <= 12000, f"Exceeded 12,000 tri budget: {total_tris}!"
    assert mat_count <= 6, f"Exceeded 6 material budget: {mat_count}!"

    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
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
    size_mb = os.path.getsize(OUT_GLB) / (1024 * 1024)
    print(f"EXPORTED GLB    : {OUT_GLB} ({size_mb:.2f} MB)")
    print("BUILD_BERTH_H1_B3_MATEO_OK")


if __name__ == "__main__":
    main()
