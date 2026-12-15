# Generates ultra-crisp 4K/2K antialiased vector industrial aerospace stencil & height overlays
# for CON-HAUL-01 (Rev 2.1 Meridian Modular EV Skateboard Carrier + 6,000 kg Full-Width Basalt Skip)
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Typography — ZERO AI image generation.
# Pass 2: Exact physical aspect-ratio compensated typography + zero copper-dock overlap + clean facet plates!

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_haul_01\textures"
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

function Draw-Rivets($g, $hg, [float]$x, [float]$y, [float]$w, [float]$h, [int]$nx, [int]$ny, [float]$rx, [float]$ry, $colFill) {
    $brCol = New-Object System.Drawing.SolidBrush($colFill)
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(175, 18, 20, 24), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 220, 220, 220))
    $yTop = $y
    $yBot = $y + $h
    $xL = $x
    $xR = $x + $w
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

# Draws centered text with explicit horizontal pre-compression (scaleX < 1.0) so that when mapped onto
# a wide 3D panel (e.g., 4.2:1 or 6.6:1), the rendered characters have EXACT 1:1 undistorted proportions!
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

$brOffWhite = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(248, 234, 230, 220))
$brOchre    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(250, 202, 136, 42))
$brCharcoal = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(246, 22, 24, 28))
$brCharSoft = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(215, 34, 36, 40))
$penSeam    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(165, 24, 26, 30), 6.0)
$penGroove  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 62, 62, 62), 7.0)
$penSubtle  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 32, 28, 22), 4.0)
$colRivetTi = [System.Drawing.Color]::FromArgb(210, 174, 180, 188)
$colRivetOc = [System.Drawing.Color]::FromArgb(190, 132, 86, 28)

# ==============================================================================
# 1. BASALT SKIP SAFETY-OCHRE 4K ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048 -> U 0..0.5, V 0.5..1): Skip Side Flank Stencil (world quad 1.28 m W x 0.31 m H = 4.1:1!)
#       Pre-compress X by 1/3.6 = 0.28 so glyphs render CRISP & UNSTRETCHED at ~1.1x bold industrial width!
#    TR (2048..4096, 0..2048 -> U 0.5..1, V 0.5..1): Clean Weathered Ochre Folded Plates (ZERO diagonal black streaks!)
#    BL (0..2048, 2048..4096 -> U 0..0.5, V 0..0.5): Basalt-Scoured Dark Interior Liner Plates
#    BR (2048..4096, 2048..4096 -> U 0.5..1, V 0..0.5): Rear Scow Caution Band (world quad ~1.66 m W x 0.42 m H = 3.95:1!)
# ==============================================================================
$cS = New-Canvas 4096 4096
$hS = New-Canvas 4096 4096
$hS.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: SKIP SIDE FLANK STENCIL PANEL (0..2048, 0..2048) ---
$cS.g.DrawRectangle($penSeam, 38, 95, 1972, 1858)
$hS.g.DrawRectangle($penGroove, 38, 95, 1972, 1858)
# Bold top & bottom framing accent bars
$cS.g.FillRectangle($brCharSoft, 68, 160, 1912, 48)
$cS.g.FillRectangle($brCharSoft, 68, 1840, 1912, 42)
# Aspect-compensated razor-sharp industrial stencils! (world aspect ~4.1 -> scaleX = 0.29!)
Draw-AspectText $cS.g "MERIDIAN // HAUL-01" "Franklin Gothic Demi Cond" 560 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 690 0.29
$cS.g.FillRectangle($brCharcoal, 120, 995, 1808, 34)
Draw-AspectText $cS.g "6000 KG MARS CAP · 0.38G" "Bahnschrift Condensed" 355 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1235 0.29
Draw-AspectText $cS.g "4.07 M3 HEAPED BASALT  |  52° ELECTRIC DUMP  |  ISO-LOCK SKIP" "Bahnschrift Condensed" 195 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 1625 0.28
# Rivets (elliptical in texture space -> circular on 4.1:1 panel!)
Draw-Rivets $cS.g $hS.g 72 260 1904 1530 11 4 8 28 $colRivetOc

# --- TR: CLEAN WEATHERED OCHRE PLATES (2048..4096, 0..2048) — subtle rivets only, NO black grid streaks! ---
Draw-Rivets $cS.g $hS.g 2110 72 1924 1904 7 7 9 9 $colRivetOc

# --- BL: INTERIOR WEAR LINER PLATE SEAMS (0..2048, 2048..4096) ---
for ($gx = 512; $gx -lt 2048; $gx += 512) {
    $hS.g.DrawLine($penGroove, $gx, 2048, $gx, 4096)
}
for ($gy = 2560; $gy -lt 4096; $gy += 512) {
    $hS.g.DrawLine($penGroove, 0, $gy, 2048, $gy)
}

# --- BR: REAR SCOW CAUTION BAND (2048..4096, 2048..4096 -> unobstructed center bay 0.94 m W x 0.42 m H = 2.24:1 -> scaleX = 0.48!) ---
$cS.g.DrawRectangle($penSeam, 2092, 2112, 1960, 1920)
$hS.g.DrawRectangle($penGroove, 2092, 2112, 1960, 1920)
Draw-HazardBand $cS.g 2124 2144 1896 240 ([System.Drawing.Color]::FromArgb(245, 192, 128, 38)) ([System.Drawing.Color]::FromArgb(245, 22, 24, 28)) 64
Draw-AspectText $cS.g "CAUTION // 52° DUMP" "Franklin Gothic Demi Cond" 340 ([System.Drawing.FontStyle]::Regular) $brCharcoal 3072 2740 0.48
Draw-AspectText $cS.g "MERIDIAN // HAUL-01" "Bahnschrift Condensed" 265 ([System.Drawing.FontStyle]::Bold) $brCharcoal 3072 3130 0.48
Draw-AspectText $cS.g "6000 KG MARS CAP · KEEP CLEAR" "Bahnschrift Condensed" 195 ([System.Drawing.FontStyle]::Bold) $brCharSoft 3072 3480 0.48
Draw-HazardBand $cS.g 2124 3740 1896 240 ([System.Drawing.Color]::FromArgb(245, 192, 128, 38)) ([System.Drawing.Color]::FromArgb(245, 22, 24, 28)) 64

$cS.bmp.Save("$outDir\stencil_skip_ochre_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hS.bmp.Save("$outDir\height_skip_ochre_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cS.g.Dispose(); $cS.bmp.Dispose(); $hS.g.Dispose(); $hS.bmp.Dispose()

# ==============================================================================
# 2. EV SKATEBOARD GUNMETAL 4K ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048): Side Structural Rail (world quad 1.32 m W x 0.196 m H = 6.73:1!)
#       CRITICAL FIX: Copper charging port sits in CENTER LOWER half (U 0.41..0.59, GDI+ y 1080..1820)!
#       Place "400V STRUCTURAL PACK — NO STEP" cleanly across UNOBSTRUCTED TOP BAND (GDI+ y 280..860)!
#       Place "MERIDIAN // HAUL-01" on LEFT of dock & "55 KWH · 500V DRY-MATE" on RIGHT of dock!
#       Use scaleX = 0.175 so characters have crisp, natural ~1.1x industrial proportions with ZERO stretching!
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: SKATEBOARD SIDE STRUCTURAL RAIL STENCIL (0..2048, 0..2048) ---
$cG.g.DrawRectangle($penSeam, 28, 90, 1992, 1868)
$hG.g.DrawRectangle($penGroove, 28, 90, 1992, 1868)
$cG.g.FillRectangle($brOchre, 48, 125, 1952, 72)
$cG.g.FillRectangle($brOchre, 48, 1850, 1952, 68)
# UNOBSTRUCTED UPPER BAND (y = 260..920 -> world y = 0.500..0.568, cleanly ABOVE copper dock y = 0.412..0.488!):
Draw-AspectText $cG.g "400V STRUCTURAL PACK — NO STEP" "Franklin Gothic Demi Cond" 520 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1024 575 0.175
$cG.g.FillRectangle($brOchre, 70, 945, 1908, 36)
# LOWER BAND LEFT & RIGHT OF CENTER COPPER DOCK (dock occupies center x in 820..1228!):
Draw-AspectText $cG.g "MERIDIAN // HAUL-01" "Bahnschrift Condensed" 320 ([System.Drawing.FontStyle]::Bold) $brOchre 435 1295 0.175
Draw-AspectText $cG.g "[+] ISO TWIST-LOCK" "Bahnschrift Condensed" 220 ([System.Drawing.FontStyle]::Bold) $brOffWhite 435 1645 0.175
Draw-AspectText $cG.g "55 KWH · 500V DC" "Bahnschrift Condensed" 320 ([System.Drawing.FontStyle]::Bold) $brOchre 1615 1295 0.175
Draw-AspectText $cG.g "ISO TWIST-LOCK [+]" "Bahnschrift Condensed" 220 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1615 1645 0.175
# Subtle dock frame cue behind copper port
$cG.g.DrawRectangle($penSubtle, 810, 1020, 428, 790)
Draw-Rivets $cG.g $hG.g 58 245 1932 1555 12 3 6 38 $colRivetTi

# --- TR: TOP DECK STRUCTURAL GRID & SERVICE PANEL SEAMS (2048..4096, 0..2048) ---
for ($gx = 2048; $gx -lt 4096; $gx += 512) {
    $cG.g.DrawLine($penSubtle, $gx, 0, $gx, 2048)
    $hG.g.DrawLine($penGroove, $gx, 0, $gx, 2048)
}
for ($gy = 0; $gy -lt 2048; $gy += 512) {
    $cG.g.DrawLine($penSubtle, 2048, $gy, 4096, $gy)
    $hG.g.DrawLine($penGroove, 2048, $gy, 4096, $gy)
}
Draw-Rivets $cG.g $hG.g 2104 60 1936 1928 9 9 10 10 $colRivetTi

# --- BL: GENERAL STRUCTURAL GUNMETAL (0..2048, 2048..4096) — subtle rivets only, clean surfaces! ---
Draw-Rivets $cG.g $hG.g 64 2112 1920 1920 7 7 9 9 $colRivetTi

# --- BR: TRIM SUB-ATLAS GROOVES (2048..4096, 2048..4096) ---
Draw-Rivets $cG.g $hG.g 2110 2110 904 904 6 6 9 9 $colRivetTi
for ($i = 0; $i -lt 8; $i++) {
    $ly = 2160 + $i * 105
    $hG.g.DrawLine($penGroove, 3140, $ly, 4020, $ly)
}
for ($i = 0; $i -lt 6; $i++) {
    $ly = 3160 + $i * 145
    $hG.g.DrawLine($penGroove, 2120, $ly, 2990, $ly)
}
$penRadar = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 58, 64, 72), 4.0)
for ($rx = 3136; $rx -lt 4032; $rx += 128) { $cG.g.DrawLine($penRadar, $rx, 3136, $rx, 4032) }
for ($ry = 3136; $ry -lt 4032; $ry += 128) { $cG.g.DrawLine($penRadar, 3136, $ry, 4032, $ry) }
$penRadar.Dispose()

$cG.bmp.Save("$outDir\stencil_skateboard_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save("$outDir\height_skateboard_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

# ==============================================================================
# 3. ACTUATOR BARREL SPEC BAND (2048 x 2048)
# ==============================================================================
$cA = New-Canvas 2048 2048
$hA = New-Canvas 2048 2048
$hA.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$cA.g.FillRectangle($brOchre, 1044, 96, 984, 52)
$cA.g.FillRectangle($brOchre, 1044, 876, 984, 42)
Draw-AspectText $cA.g "ROLLER-SCREW 85 KN" "Franklin Gothic Demi Cond" 92 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1536 390 1.0
Draw-AspectText $cA.g "SINGLE-STAGE · 340MM STROKE" "Bahnschrift Condensed" 62 ([System.Drawing.FontStyle]::Bold) $brOchre 1536 530 1.0
Draw-AspectText $cA.g "BRAYCOTE 601EF · ZERO HYDRAULICS" "Consolas" 36 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1536 660 1.0
for ($ry = 180; $ry -lt 850; $ry += 65) {
    $hA.g.DrawLine($penGroove, 1030, $ry, 2040, $ry)
}

$cA.bmp.Save("$outDir\stencil_actuator_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hA.bmp.Save("$outDir\height_actuator_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cA.g.Dispose(); $cA.bmp.Dispose(); $hA.g.Dispose(); $hA.bmp.Dispose()

$brOffWhite.Dispose(); $brOchre.Dispose(); $brCharcoal.Dispose(); $brCharSoft.Dispose()
$penSeam.Dispose(); $penGroove.Dispose(); $penSubtle.Dispose()
Write-Output "CON_HAUL_01_STENCILS_PASS2_OK"
