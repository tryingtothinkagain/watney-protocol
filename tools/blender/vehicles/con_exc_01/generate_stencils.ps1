# Generates ultra-crisp 4K/2K antialiased vector industrial aerospace stencil & height overlays
# for CON-EXC-01 (Symmetrical Dual-End NASA KSC IPEx / RASSOR 2.0 Regolith Excavator)
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Graphics — ZERO AI image gen.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_exc_01\textures"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-Canvas([int]$w, [int]$h) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::FromArgb(0, 0, 0, 0))
    return @{ bmp = $bmp; g = $g }
}

function Draw-HazardBand($g, [float]$x, [float]$y, [float]$w, [float]$h, $colA, $colB, [float]$stripeW) {
    $state = $g.Save()
    $g.SetClip((New-Object System.Drawing.RectangleF ([float]$x), ([float]$y), ([float]$w), ([float]$h)))
    $brA = New-Object System.Drawing.SolidBrush($colA)
    $brB = New-Object System.Drawing.SolidBrush($colB)
    $g.FillRectangle($brA, $x, $y, $w, $h)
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
        $g.FillPolygon($brB, $pts)
    }
    $brA.Dispose(); $brB.Dispose()
    $g.Restore($state)
}

function Draw-Rivets($g, $hg, [float]$x, [float]$y, [float]$w, [float]$h, [int]$nx, [int]$ny, [float]$r) {
    $brCol = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(205, 174, 180, 188))
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(195, 18, 20, 24), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 224, 224, 224))
    $yTop = $y
    $yBot = $y + $h
    $xL = $x
    $xR = $x + $w
    for ($ix = 0; $ix -lt $nx; $ix++) {
        $px = $xL + ($w * $ix / [math]::Max(1, $nx - 1))
        foreach ($py in @($yTop, $yBot)) {
            $g.FillEllipse($brCol, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
            $g.DrawEllipse($penDark, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2)) }
        }
    }
    for ($iy = 1; $iy -lt ($ny - 1); $iy++) {
        $py = $yTop + ($h * $iy / [math]::Max(1, $ny - 1))
        foreach ($px in @($xL, $xR)) {
            $g.FillEllipse($brCol, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
            $g.DrawEllipse($penDark, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2)) }
        }
    }
    $brCol.Dispose(); $penDark.Dispose(); $brH.Dispose()
}

function Draw-CenteredText($g, [string]$txt, [string]$fontName, [float]$size, $style, $brush, [float]$cx, [float]$cy) {
    $f = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $sf = New-Object System.Drawing.StringFormat([System.Drawing.StringFormat]::GenericTypographic)
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $g.DrawString($txt, $f, $brush, [float]$cx, [float]$cy, $sf)
    $f.Dispose(); $sf.Dispose()
}

# ==============================================================================
# 1. CHASSIS GUNMETAL 4K ATLAS (4096 x 4096)
#    TL (U 0.00..0.50, V 0.50..1.00): Mid-Chassis Side Placard (MERIDIAN // CON-EXC-01)
#    TR (U 0.50..1.00, V 0.50..1.00): 500V DC Dry-Mate Charge Dock Panel
#    BL (U 0.00..0.50, V 0.00..0.50): General Structural Gunmetal Panel + Rivets
#    BR (U 0.50..1.00, V 0.00..0.50): Special Sub-Tiles (CFRP / Optics / Copper / Rubber)
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$brOffWhite = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(250, 232, 228, 220))
$brOchre    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 194, 128, 36))
$brCharcoal = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(248, 20, 22, 26))
$brDarkPlate= New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(238, 36, 40, 46))
$penSeam    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(215, 14, 16, 20), 6.0)
$penGroove  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 42, 42, 42), 7.0)
$penOchre   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 194, 128, 36), 8.0)

# --- TL: CHASSIS MID-BAY SIDE PLACARD (0..2048, 0..2048 -> mapped onto unobstructed 0.88 m x 0.22 m bay!) ---
$cG.g.DrawRectangle($penSeam, 44, 120, 1960, 1808)
$hG.g.DrawRectangle($penGroove, 44, 120, 1960, 1808)
$cG.g.FillRectangle($brOchre, 56, 152, 1936, 54)
$cG.g.FillRectangle($brOchre, 56, 1850, 1936, 48)
Draw-CenteredText $cG.g "MERIDIAN // CON-EXC-01" "Franklin Gothic Demi Cond" 205 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1024 660
$cG.g.FillRectangle($brOchre, 130, 865, 1788, 20)
Draw-CenteredText $cG.g "IPEx-CLASS  ·  400V DC  ·  DUAL-DRUM EXCAVATOR" "Bahnschrift Condensed" 98 ([System.Drawing.FontStyle]::Bold) $brOchre 1024 1085
Draw-CenteredText $cG.g "95 KWH STRUCTURAL LI-ION SLAB  //  ZERO HYDRAULICS" "Consolas" 54 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1024 1345
Draw-CenteredText $cG.g "NASA KSC SWAMP WORKS HERITAGE  ·  0.38G ARCADIA SPEC" "Bahnschrift Condensed" 66 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1024 1625
Draw-Rivets $cG.g $hG.g 92 250 1864 1550 9 5 14

# --- TR: 500V DC DRY-MATE CHARGE DOCK PLACARD (2048..4096, 0..2048) ---
$cG.g.FillRectangle($brDarkPlate, 2110, 120, 1924, 1808)
$cG.g.DrawRectangle($penOchre, 2110, 120, 1924, 1808)
$hG.g.DrawRectangle($penGroove, 2110, 120, 1924, 1808)
Draw-HazardBand $cG.g 2140 150 1864 160 ([System.Drawing.Color]::FromArgb(255, 188, 122, 34)) ([System.Drawing.Color]::FromArgb(255, 22, 24, 28)) 64
Draw-HazardBand $cG.g 2140 1738 1864 158 ([System.Drawing.Color]::FromArgb(255, 188, 122, 34)) ([System.Drawing.Color]::FromArgb(255, 22, 24, 28)) 64
Draw-CenteredText $cG.g "500V DC DRY-MATE DOCK" "Franklin Gothic Demi Cond" 152 ([System.Drawing.FontStyle]::Regular) $brOffWhite 3072 520
Draw-CenteredText $cG.g "PASCHEN <= 500V  ·  AUTO-DOCK BUS" "Bahnschrift Condensed" 88 ([System.Drawing.FontStyle]::Bold) $brOchre 3072 740
Draw-CenteredText $cG.g "DE-ENERGIZE PRIOR TO EVA SERVICE" "Consolas" 56 ([System.Drawing.FontStyle]::Bold) $brOffWhite 3072 1545
Draw-Rivets $cG.g $hG.g 2170 350 1804 1340 7 5 14

# --- BL: GENERAL STRUCTURAL GUNMETAL PLATE (0..2048, 2048..4096) ---
for ($gx = 0; $gx -lt 2048; $gx += 512) {
    $cG.g.DrawLine($penSeam, $gx, 2048, $gx, 4096)
    $hG.g.DrawLine($penGroove, $gx, 2048, $gx, 4096)
}
for ($gy = 2048; $gy -lt 4096; $gy += 512) {
    $cG.g.DrawLine($penSeam, 0, $gy, 2048, $gy)
    $hG.g.DrawLine($penGroove, 0, $gy, 2048, $gy)
}
Draw-Rivets $cG.g $hG.g 48 2096 1952 1952 9 9 10

$cG.bmp.Save("$outDir\stencil_gunmetal_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save("$outDir\height_gunmetal_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

# ==============================================================================
# 2. SAFETY-OCHRE 2K ATLAS (2048 x 2048) — 3 STRICT NON-OVERLAPPING BANDS!
#    Band A (Y 0..800    -> UV V 0.61..1.00): Arm Side Stencil Plate (U 0.00..0.78) + Hazard Chevrons (U 0.80..0.98)
#    Band B (Y 820..1500 -> UV V 0.27..0.60): LANCE Blade Top Stencil Plate (MERIDIAN // LANCE 2.40M TI-6AL-4V)
#    Band C (Y 1536..2048-> UV V 0.00..0.25): 100% CLEAN SOLID WEATHERED OCHRE (ZERO TEXT!) for hubs, rails, lugs!
# ==============================================================================
$cO = New-Canvas 2048 2048
$hO = New-Canvas 2048 2048
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# Band A: Arm Flank Stencil (X 0..1600, Y 40..760) + Hazard Band (X 1640..2000, Y 40..760)
Draw-HazardBand $cO.g 1640 40 360 720 ([System.Drawing.Color]::FromArgb(255, 184, 120, 34)) ([System.Drawing.Color]::FromArgb(255, 20, 22, 26)) 52
$cO.g.FillRectangle($brCharcoal, 50, 70, 1520, 24)
$cO.g.FillRectangle($brCharcoal, 50, 710, 1520, 24)
Draw-CenteredText $cO.g "MERIDIAN // CON-EXC-01" "Franklin Gothic Demi Cond" 132 ([System.Drawing.FontStyle]::Regular) $brCharcoal 810 300
Draw-CenteredText $cO.g "IPEx-CLASS · 400V DC  |  RIGID 1.15M ARM" "Bahnschrift Condensed" 72 ([System.Drawing.FontStyle]::Bold) $brCharcoal 810 475
Draw-CenteredText $cO.g "COUNTER-ROTATING SPIRAL DRUMS — KEEP CLEAR" "Consolas" 40 ([System.Drawing.FontStyle]::Bold) $brCharcoal 810 610
Draw-Rivets $cO.g $hO.g 80 120 1460 560 8 3 10

# Band B: LANCE Grading Blade Stencil Header (X 50..1998, Y 840..1480)
$cO.g.DrawRectangle($penSeam, 50, 840, 1948, 640)
$hO.g.DrawRectangle($penGroove, 50, 840, 1948, 640)
Draw-HazardBand $cO.g 80 866 1888 86 ([System.Drawing.Color]::FromArgb(255, 184, 120, 34)) ([System.Drawing.Color]::FromArgb(255, 20, 22, 26)) 46
Draw-CenteredText $cO.g "LANCE GRADING BLADE // 2.40M TI-6AL-4V" "Franklin Gothic Demi Cond" 98 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 1140
Draw-CenteredText $cO.g "QUICK-PIN FRONT MOUNT  ·  USE REAR DRUM BALLAST (+525 KG)" "Bahnschrift Condensed" 62 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1320
Draw-Rivets $cO.g $hO.g 100 980 1848 460 8 3 10

# Band C (Y 1536..2048): Intentionally completely blank (transparent) so base ochre metal shows clean!

$cO.bmp.Save("$outDir\stencil_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save("$outDir\height_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()

# ==============================================================================
# 3. WHITE Z-93 THERMAL RADIATOR TOP DECK 2K ATLAS (2048 x 2048)
# ==============================================================================
$cZ = New-Canvas 2048 2048
$hZ = New-Canvas 2048 2048
$hZ.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$penLightSeam = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(200, 68, 72, 78), 7.0)

$cZ.g.DrawRectangle($penLightSeam, 54, 54, 1940, 1940)
$hZ.g.DrawRectangle($penGroove, 54, 54, 1940, 1940)
$cZ.g.DrawLine($penLightSeam, 1024, 54, 1024, 1994)
$hZ.g.DrawLine($penGroove, 1024, 54, 1024, 1994)
foreach ($ry in @(700, 1348)) {
    $cZ.g.DrawLine($penLightSeam, 54, $ry, 1994, $ry)
    $hZ.g.DrawLine($penGroove, 54, $ry, 1994, $ry)
}
foreach ($px in @(54, 1024)) {
    foreach ($py in @(54, 700, 1348)) {
        Draw-Rivets $cZ.g $hZ.g ($px + 44) ($py + 44) 882 558 5 4 9
    }
}
$cZ.g.FillRectangle($brOchre, 140, 102, 1768, 24)
$cZ.g.FillRectangle($brOchre, 140, 1922, 1768, 24)
Draw-CenteredText $cZ.g "Z-93 THERMAL RADIATOR DECK // DO NOT OBSTRUCT" "Bahnschrift Condensed" 68 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 375
Draw-CenteredText $cZ.g "MERIDIAN // CON-EXC-01   ·   NO STEP" "Franklin Gothic Demi Cond" 82 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 1024
Draw-CenteredText $cZ.g "PASSIVE ZENITH HEAT REJECTION  ·  95 KWH STRUCTURAL PACK" "Consolas" 44 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1670

$cZ.bmp.Save("$outDir\stencil_z93_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hZ.bmp.Save("$outDir\height_z93_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cZ.g.Dispose(); $cZ.bmp.Dispose(); $hZ.g.Dispose(); $hZ.bmp.Dispose()

# ==============================================================================
# 4. NASA KSC IPEx DRUM END-CAP DOUBLE-SPIRAL SEAM OVERLAY (1024 x 1024)
#    100% Authentic Flight Hardware (Pages 3, 4, 14, 19):
#    NO mirrored spinning text — PURE iconic bold double-spiral etched baffle groove,
#    countersunk spiral tack-rivets, perimeter bolt circle, & subtle technical index ticks!
# ==============================================================================
$cD = New-Canvas 1024 1024
$hD = New-Canvas 1024 1024
$hD.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$cx = 512.0
$cy = 512.0
$penSpiralDark   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(242, 14, 16, 20), 13.0)
$penSpiralGroove = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 24, 24, 24), 14.0)
$penSpiralRim    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(185, 185, 192, 202), 3.5)
$brBolt          = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 175, 182, 190))
$penBoltRing     = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(215, 22, 24, 28), 2.5)
$brBoltH         = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 236, 236, 236))

# Outer radial panel seam circle + inner hub flange groove
$cD.g.DrawEllipse($penSpiralDark, 48, 48, 928, 928)
$hD.g.DrawEllipse($penSpiralGroove, 48, 48, 928, 928)
$cD.g.DrawEllipse($penSpiralDark, 326, 326, 372, 372)
$hD.g.DrawEllipse($penSpiralGroove, 326, 326, 372, 372)

# Two 180-deg symmetric Archimedean spiral baffle seams coiling smoothly from outer volute r=462 -> hub r=168!
for ($lobe = 0; $lobe -lt 2; $lobe++) {
    $baseAng = $lobe * [math]::PI
    $pts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    $nSeg = 72
    for ($k = 0; $k -le $nSeg; $k++) {
        $t = $k / [double]$nSeg
        # Coils matching internal spiral baffle curve (1.18 * PI inward!)
        $ang = $baseAng + $t * (1.22 * [math]::PI)
        $rad = 456.0 - (456.0 - 168.0) * $t
        $px = [float]($cx + [math]::Cos($ang) * $rad)
        $py = [float]($cy + [math]::Sin($ang) * $rad)
        $pts.Add((New-Object System.Drawing.PointF $px, $py))
    }
    $ptArr = $pts.ToArray()
    $cD.g.DrawLines($penSpiralDark, $ptArr)
    $cD.g.DrawLines($penSpiralRim, $ptArr)
    $hD.g.DrawLines($penSpiralGroove, $ptArr)

    # Recessed countersunk fasteners stepping cleanly along the spiral seam (exact NASA IPEx look!)
    for ($k = 4; $k -lt $nSeg - 2; $k += 6) {
        $p = $ptArr[$k]
        $cD.g.FillEllipse($brBolt, [float]($p.X - 9), [float]($p.Y - 9), 18.0, 18.0)
        $cD.g.DrawEllipse($penBoltRing, [float]($p.X - 9), [float]($p.Y - 9), 18.0, 18.0)
        $hD.g.FillEllipse($brBoltH, [float]($p.X - 9), [float]($p.Y - 9), 18.0, 18.0)
    }
}

# Perimeter bolt circle (16 countersunk fasteners)
for ($bi = 0; $bi -lt 16; $bi++) {
    $ang = $bi * (2.0 * [math]::PI) / 16.0
    $px = [float]($cx + [math]::Cos($ang) * 418.0)
    $py = [float]($cy + [math]::Sin($ang) * 418.0)
    $cD.g.FillEllipse($brBolt, [float]($px - 9), [float]($py - 9), 18.0, 18.0)
    $cD.g.DrawEllipse($penBoltRing, [float]($px - 9), [float]($py - 9), 18.0, 18.0)
    $hD.g.FillEllipse($brBoltH, [float]($px - 9), [float]($py - 9), 18.0, 18.0)
}

# Subtle muted safety-ochre index arcs around drive hub collar (symmetric, zero text mirroring!)
$penOchreThin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(225, 192, 126, 36), 8.0)
$cD.g.DrawArc($penOchreThin, 290, 290, 444, 444, -40, 80)
$cD.g.DrawArc($penOchreThin, 290, 290, 444, 444, 140, 80)

$cD.bmp.Save("$outDir\stencil_drum_endcap_1k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hD.bmp.Save("$outDir\height_drum_endcap_1k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cD.g.Dispose(); $cD.bmp.Dispose(); $hD.g.Dispose(); $hD.bmp.Dispose()

Write-Host "[STENCILS] Regenerated Pass-2 crisp 4K/2K vector stencils for CON-EXC-01"
