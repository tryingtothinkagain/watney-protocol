# Generates ultra-crisp 4K antialiased vector industrial aerospace stencil & height overlays
# for MOB-SEV-01 (MERIDIAN // SEV-1 Pressurized Mars Surface Exploration Vehicle)
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Typography — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\mob_sev_01\textures"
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

function Draw-AspectText($g, [string]$txt, [string]$fontName, [float]$size, $style, $brush, [float]$cx, [float]$cy, [float]$scaleX) {
    $state = $g.Save()
    $g.TranslateTransform($cx, $cy)
    $g.ScaleTransform($scaleX, 1.0)
    $f = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $sf = New-Object System.Drawing.StringFormat([System.Drawing.StringFormat]::GenericTypographic)
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $g.DrawString($txt, $f, $brush, 0.0, 0.0, $sf)
    $f.Dispose(); $sf.Dispose()
    $g.Restore($state)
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

function Draw-Rivets($g, $hg, [float]$x, [float]$y, [float]$w, [float]$h, [int]$nx, [int]$ny, [float]$rx, [float]$ry, $colFill) {
    $brCol = New-Object System.Drawing.SolidBrush($colFill)
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(165, 28, 30, 34), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 215, 215, 215))
    $yTop = $y; $yBot = $y + $h; $xL = $x; $xR = $x + $w
    for ($ix = 0; $ix -lt $nx; $ix++) {
        $px = $xL + ($w * $ix / [math]::Max(1, $nx - 1))
        foreach ($py in @($yTop, $yBot)) {
            $g.FillEllipse($brCol, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            $g.DrawEllipse($penDark, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2)) }
        }
    }
    for ($iy = 1; $iy -lt ($ny - 1); $iy++) {
        $py = $yTop + ($h * $iy / [math]::Max(1, $ny - 1))
        foreach ($px in @($xL, $xR)) {
            $g.FillEllipse($brCol, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            $g.DrawEllipse($penDark, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2)) }
        }
    }
    $brCol.Dispose(); $penDark.Dispose(); $brH.Dispose()
}

function Draw-StitchLine($g, $hg, [float]$x1, [float]$y1, [float]$x2, [float]$y2, [float]$width) {
    $penSeamC = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 76, 72, 66), $width)
    $penDash  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(150, 96, 90, 82), ($width * 0.55))
    $penDash.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    $penGrooveH = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 58, 58, 58), ($width * 1.4))
    $penLipH    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 168, 168, 168), ($width * 2.2))

    $g.DrawLine($penSeamC, $x1, $y1, $x2, $y2)
    if ([math]::Abs($x2 - $x1) -gt [math]::Abs($y2 - $y1)) {
        $g.DrawLine($penDash, $x1, $y1 - ($width * 1.6), $x2, $y2 - ($width * 1.6))
        $g.DrawLine($penDash, $x1, $y1 + ($width * 1.6), $x2, $y2 + ($width * 1.6))
    } else {
        $g.DrawLine($penDash, $x1 - ($width * 1.6), $y1, $x2 - ($width * 1.6), $y2)
        $g.DrawLine($penDash, $x1 + ($width * 1.6), $y1, $x2 + ($width * 1.6), $y2)
    }
    if ($null -ne $hg) {
        $hg.DrawLine($penLipH, $x1, $y1, $x2, $y2)
        $hg.DrawLine($penGrooveH, $x1, $y1, $x2, $y2)
    }
    $penSeamC.Dispose(); $penDash.Dispose(); $penGrooveH.Dispose(); $penLipH.Dispose()
}

$brOffWhite  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(248, 228, 225, 218))
$brBetaWhite = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 223, 221, 215))
$brOchre     = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 189, 125, 38))
$brCharcoal  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(248, 28, 31, 36))
$brCharSoft  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(225, 44, 48, 54))
$brDarkRed   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 152, 54, 34))
$penSeam     = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(165, 24, 26, 30), 6.0)
$penGroove   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 60, 60, 60), 7.0)
$penSubtle   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(90, 48, 46, 42), 4.0)
$colRivetTi  = [System.Drawing.Color]::FromArgb(215, 174, 180, 188)
$colSnapBeta = [System.Drawing.Color]::FromArgb(195, 136, 132, 124)

# ==============================================================================
# 1. CABIN BETA-CLOTH & STENCILS 4K ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048 -> U 0..0.5, V 0.5..1): Main Cabin Flank (world quad ~2.36 m W x 0.90 m H -> aspect 2.62:1!)
#       - Upper half holds subtle quilted seams around viewports (which protrude cleanly from hull above y=1.80)
#       - Lower-mid band carries the iconic muted safety-ochre #BD7D26 beltline stripe with clean off-white badge gap
#         holding razor-sharp "MERIDIAN // SEV-1" + "ARCADIA EXPLORATION · 70 kPa / 120 kWh"!
#    TR (2048..4096, 0..2048 -> U 0.5..1, V 0.5..1): Clean Quilted Stitched Beta-Cloth Thermal Blankets
#    BL (0..2048, 2048..4096 -> U 0..0.5, V 0..0.5): Aft Bulkhead Warning Plate ("SUITPORT 1 / SUITPORT 2 — VERIFY LATCH")
#    BR (2048..4096, 2048..4096 -> U 0.5..1, V 0..0.5):
#       - BR-Top (y=2048..3072 -> V 0.25..0.50): Muted Safety-Ochre #BD7D26 Beltline/Grab-Bar Trim
#       - BR-Bot (y=3072..4096 -> V 0.00..0.25): Suitport Pressure Gauge Dial + Seal Flange Patina
# ==============================================================================
$cC = New-Canvas 4096 4096
$hC = New-Canvas 4096 4096
$hC.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: MAIN CABIN FLANK STENCIL & OCHRE BELTLINE (0..2048, 0..2048) ---
# World quad spans z in [-1.94, +0.42] (W=2.36 m) x y in [1.44, 2.34] (H=0.90 m) -> aspect 2.62:1!
# Wait: Viewports sit at y=1.98..2.22 (top 30% of quad -> GDI+ y = 180..620)!
# Place ochre beltline + crisp MERIDIAN // SEV-1 cleanly in GDI+ y = 1040..1760 (world y = 1.56..1.88 m)!
# Vertical modular Beta-cloth thermal blanket seams
foreach ($sx in @(18, 682, 1365, 2030)) {
    Draw-StitchLine $cC.g $hC.g $sx 18 $sx 2030 6.5
}
# Horizontal blanket stitch lines
foreach ($sy in @(24, 720, 1995)) {
    Draw-StitchLine $cC.g $hC.g 18 $sy 2030 $sy 5.5
}
# Continuous muted Meridian safety-ochre beltline stripe across left & right segments,
# aligned at y_px = 1365..1635 (V_local = 0.202..0.333 -> world y = 1.555..1.675 m, straight under nose prow!)
$cC.g.FillRectangle($brOchre, 0, 1365, 410, 270)
$cC.g.FillRectangle($brOchre, 1638, 1365, 410, 270)
# Crisp thin charcoal pinstripe framing the beltline & badge bay
$cC.g.FillRectangle($brCharSoft, 0, 1345, 410, 14)
$cC.g.FillRectangle($brCharSoft, 0, 1642, 410, 14)
$cC.g.FillRectangle($brCharSoft, 1638, 1345, 410, 14)
$cC.g.FillRectangle($brCharSoft, 1638, 1642, 410, 14)
$cC.g.FillRectangle($brCharSoft, 432, 1315, 1184, 16)
$cC.g.FillRectangle($brCharSoft, 432, 1672, 1184, 16)

# Razor-sharp aspect-compensated typography (world aspect 2.60:1 -> scaleX = 0.40!)
Draw-AspectText $cC.g "MERIDIAN // SEV-1" "Franklin Gothic Demi Cond" 325 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 1498 0.40
Draw-AspectText $cC.g "ARCADIA EXPLORATION · 70 kPa / 120 kWh" "Bahnschrift Condensed" 165 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 1808 0.40
Draw-AspectText $cC.g "NASA JSC MMSEV-DERIVED · PRESSURIZED CABIN" "Consolas" 88 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 1938 0.40
# Subtle snap fasteners along quilted blanket seams
Draw-Rivets $cC.g $hC.g 44 65 1960 1920 10 5 6 14 $colSnapBeta

# --- TR: CLEAN QUILTED BETA-CLOTH THERMAL BLANKETS (2048..4096, 0..2048) ---
for ($gx = 2048 + 512; $gx -lt 4096; $gx += 512) {
    Draw-StitchLine $cC.g $hC.g $gx 0 $gx 2048 6.0
}
for ($gy = 512; $gy -lt 2048; $gy += 512) {
    Draw-StitchLine $cC.g $hC.g 2048 $gy 4096 $gy 6.0
}
Draw-Rivets $cC.g $hC.g 2100 54 1940 1940 9 9 8 8 $colSnapBeta

# --- BL: AFT BULKHEAD SUITPORT WARNING PLATE (0..2048, 2048..4096) ---
# World quad spans x in [-0.74, +0.74] (W=1.48 m) x y in [2.36, 2.74] (H=0.38 m) -> aspect 3.89:1 -> scaleX = 0.27!
$cC.g.DrawRectangle($penSeam, 32, 2110, 1984, 1924)
$hC.g.DrawRectangle($penGroove, 32, 2110, 1984, 1924)
Draw-HazardBand $cC.g 60 2140 1928 210 ([System.Drawing.Color]::FromArgb(245, 189, 125, 38)) ([System.Drawing.Color]::FromArgb(245, 28, 31, 36)) 62
Draw-AspectText $cC.g "SUITPORT 1 / SUITPORT 2 — VERIFY LATCH" "Franklin Gothic Demi Cond" 370 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 2820 0.27
$cC.g.FillRectangle($brCharSoft, 96, 3095, 1856, 34)
Draw-AspectText $cC.g "EQUALIZE 70 kPa BEFORE UNLOCK · INSPECT DUST SEAL" "Bahnschrift Condensed" 265 ([System.Drawing.FontStyle]::Bold) $brDarkRed 1024 3380 0.27
Draw-AspectText $cC.g "Z-2 / xEMU AFT DOCKING BULKHEAD  |  MERIDIAN // SEV-1" "Bahnschrift Condensed" 195 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 3695 0.27
Draw-HazardBand $cC.g 60 3835 1928 170 ([System.Drawing.Color]::FromArgb(245, 189, 125, 38)) ([System.Drawing.Color]::FromArgb(245, 28, 31, 36)) 62

# --- BR-Top (2048..4096, 2048..3072 -> V 0.25..0.50): MUTED SAFETY-OCHRE #BD7D26 TRIM ---
$cC.g.FillRectangle($brOchre, 2048, 2048, 2048, 1024)
$cC.g.FillRectangle($brCharSoft, 2048, 2052, 2048, 28)
$cC.g.FillRectangle($brCharSoft, 2048, 3040, 2048, 28)
Draw-Rivets $cC.g $hC.g 2110 2120 1920 880 9 3 8 8 $colSnapBeta

# --- BR-Bot (2048..4096, 3072..4096 -> V 0.00..0.25): SUITPORT GAUGE DIAL (LEFT) + DUST SEAL RING (RIGHT) ---
# Left sub-cell (2048..3072, 3072..4096): High-contrast Aerospace 70 kPa Pressure Gauge Dial!
$brDialBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 232, 230, 224))
$penTick  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 24, 26, 30), 12.0)
$penRedA  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 195, 46, 32), 26.0)
$penGrnA  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 48, 140, 74), 26.0)
$cC.g.FillEllipse($brDialBg, 2120, 3144, 880, 880)
$cC.g.DrawArc($penGrnA, 2200, 3224, 720, 720, 145, 175)
$cC.g.DrawArc($penRedA, 2200, 3224, 720, 720, 320, 75)
for ($t = 0; $t -le 12; $t++) {
    $ang = (135.0 + $t * 22.5) * [math]::PI / 180.0
    $x0 = 2560 + [math]::Cos($ang) * 320; $y0 = 3584 + [math]::Sin($ang) * 320
    $x1 = 2560 + [math]::Cos($ang) * 395; $y1 = 3584 + [math]::Sin($ang) * 395
    $cC.g.DrawLine($penTick, [float]$x0, [float]$y0, [float]$x1, [float]$y1)
}
# Needle pointing at 70 kPa nominal!
$penNdl = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 198, 44, 28), 18.0)
$cC.g.DrawLine($penNdl, 2560, 3584, 2740, 3310)
$cC.g.FillEllipse($brCharcoal, 2515, 3539, 90, 90)
Draw-AspectText $cC.g "70 kPa" "Bahnschrift Condensed" 110 ([System.Drawing.FontStyle]::Bold) $brCharcoal 2560 3780 1.0
Draw-AspectText $cC.g "SUIT SEAL" "Bahnschrift Condensed" 72 ([System.Drawing.FontStyle]::Bold) $brCharSoft 2560 3885 1.0
$brDialBg.Dispose(); $penTick.Dispose(); $penRedA.Dispose(); $penGrnA.Dispose(); $penNdl.Dispose()

# Right sub-cell (3072..4096, 3072..4096): Wide Weathered Reddish-Brown Mars Dust-Ring Patina Halo around Suitport Flange!
$penDustOuter = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(130, 146, 82, 48), 96.0)
$penDustInner = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(205, 128, 68, 38), 64.0)
$penSeal = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 34, 38, 44), 48.0)
$cC.g.DrawEllipse($penDustOuter, 3132, 3132, 904, 904)
$cC.g.DrawEllipse($penDustInner, 3180, 3180, 808, 808)
$cC.g.DrawEllipse($penSeal, 3236, 3236, 696, 696)
$hC.g.DrawEllipse($penGroove, 3236, 3236, 696, 696)
$penDustOuter.Dispose(); $penDustInner.Dispose(); $penSeal.Dispose()

$cC.bmp.Save("$outDir\stencil_cabin_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hC.bmp.Save("$outDir\height_cabin_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cC.g.Dispose(); $cC.bmp.Dispose(); $hC.g.Dispose(); $hC.bmp.Dispose()

# ==============================================================================
# 2. EV SKATEBOARD GUNMETAL 4K ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048): Side Structural Rail ("120 kWh EV STRUCTURAL PACK · 500V DC — NO STEP")
#    TR (2048..4096, 0..2048): Top Deck Grid
#    BL (0..2048, 2048..4096): General Dark Gunmetal Titanium
#    BR (2048..4096, 2048..4096): Trim Sub-Atlas (Al/Ti, Z-93 Radiator, Gold Kapton MLI, Radar Optics)
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: SKATEBOARD SIDE RAIL STENCIL (0..2048, 0..2048) ---
# World quad spans 0.40 m W x 0.19 m H -> aspect 2.10:1 -> scaleX = 0.48 (razor-sharp undistorted!)
$cG.g.DrawRectangle($penSeam, 28, 90, 1992, 1868)
$hG.g.DrawRectangle($penGroove, 28, 90, 1992, 1868)
$cG.g.FillRectangle($brOchre, 48, 125, 1952, 72)
$cG.g.FillRectangle($brOchre, 48, 1850, 1952, 68)
Draw-AspectText $cG.g "120 kWh EV PACK" "Franklin Gothic Demi Cond" 395 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1024 615 0.48
$cG.g.FillRectangle($brOchre, 70, 985, 1908, 36)
Draw-AspectText $cG.g "500V DC · NO STEP" "Bahnschrift Condensed" 275 ([System.Drawing.FontStyle]::Bold) $brOchre 1024 1455 0.48
Draw-Rivets $cG.g $hG.g 58 245 1932 1555 8 3 8 18 $colRivetTi

# --- TR: TOP DECK GRID (2048..4096, 0..2048) ---
for ($gx = 2048; $gx -lt 4096; $gx += 512) {
    $cG.g.DrawLine($penSubtle, $gx, 0, $gx, 2048)
    $hG.g.DrawLine($penGroove, $gx, 0, $gx, 2048)
}
for ($gy = 0; $gy -lt 2048; $gy += 512) {
    $cG.g.DrawLine($penSubtle, 2048, $gy, 4096, $gy)
    $hG.g.DrawLine($penGroove, 2048, $gy, 4096, $gy)
}
Draw-Rivets $cG.g $hG.g 2104 60 1936 1928 9 9 10 10 $colRivetTi

# --- BL: GENERAL STRUCTURAL GUNMETAL (0..2048, 2048..4096) ---
Draw-Rivets $cG.g $hG.g 64 2112 1920 1920 7 7 9 9 $colRivetTi

# --- BR: TRIM SUB-ATLAS GROOVES ---
# BR-TL (Al/Ti): rivets
Draw-Rivets $cG.g $hG.g 2110 2110 904 904 6 6 9 9 $colRivetTi
# BR-TR (Z-93 Thermal Radiator Panel): clean thermal heat-pipe panel channels!
$penRad = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(120, 145, 142, 136), 4.0)
for ($i = 0; $i -lt 9; $i++) {
    $ly = 2128 + $i * 104
    $cG.g.DrawLine($penRad, 3110, $ly, 4050, $ly)
    $hG.g.DrawLine($penGroove, 3110, $ly, 4050, $ly)
}
$cG.g.DrawLine($penRad, 3584, 2090, 3584, 3030)
$hG.g.DrawLine($penGroove, 3584, 2090, 3584, 3030)
$penRad.Dispose()
# BR-BR (Radar / Optics micro-grid)
$penRadar = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 58, 64, 72), 4.0)
for ($rx = 3136; $rx -lt 4032; $rx += 128) { $cG.g.DrawLine($penRadar, $rx, 3136, $rx, 4032) }
for ($ry = 3136; $ry -lt 4032; $ry += 128) { $cG.g.DrawLine($penRadar, 3136, $ry, 4032, $ry) }
$penRadar.Dispose()

$cG.bmp.Save("$outDir\stencil_skateboard_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save("$outDir\height_skateboard_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

$brOffWhite.Dispose(); $brBetaWhite.Dispose(); $brOchre.Dispose(); $brCharcoal.Dispose()
$brCharSoft.Dispose(); $brDarkRed.Dispose(); $penSeam.Dispose(); $penGroove.Dispose(); $penSubtle.Dispose()
Write-Output "MOB_SEV_01_STENCILS_OK"
