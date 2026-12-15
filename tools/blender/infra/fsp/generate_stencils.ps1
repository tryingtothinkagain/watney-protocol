# Generates razor-sharp 4K/2K antialiased vector industrial aerospace stencils & height overlays
# for PWR-FSP-01 (NASA 40 kWe Fission Surface Power Reactor) + PWR-PMAD-01 (500V DC Paschen-Safe Skid)
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Typography — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\fsp\textures"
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
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(185, 22, 24, 28), 3.0)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 220, 220, 220))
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

function Draw-RadiationTrefoil($g, [float]$cx, [float]$cy, [float]$r, [float]$scaleX, $brBg, $brFg, $penBorder) {
    # Authentic ISO 361 Ionizing Radiation Trefoil (3x 60-degree annular sector blades + center disc)
    $state = $g.Save()
    $g.TranslateTransform($cx, $cy)
    $g.ScaleTransform($scaleX, 1.0)

    # Rounded background triangle/circle badge
    if ($null -ne $brBg) {
        $g.FillEllipse($brBg, [float](-$r * 1.12), [float](-$r * 1.12), [float]($r * 2.24), [float]($r * 2.24))
    }
    if ($null -ne $penBorder) {
        $g.DrawEllipse($penBorder, [float](-$r * 1.12), [float](-$r * 1.12), [float]($r * 2.24), [float]($r * 2.24))
    }

    $rCenter = $r * 0.19
    $rInner  = $r * 0.28
    $rOuter  = $r * 0.92

    # 3 blades centered at 30 deg (top-right in screen Y-down = -30), 150 deg (top-left = -150), 270 deg (bottom = +90)
    # In GDI+ Y-down coordinates: 0 deg = +X right, 90 deg = +Y down, 270 deg = -Y up
    # Standard trefoil has two blades upper-left / upper-right and one blade pointing straight down (+90 deg)!
    $bladeStarts = @(60.0, 180.0, 300.0)
    foreach ($a0 in $bladeStarts) {
        $gp = New-Object System.Drawing.Drawing2D.GraphicsPath
        $gp.AddArc([float](-$rOuter), [float](-$rOuter), [float]($rOuter * 2), [float]($rOuter * 2), [float]$a0, 60.0)
        $gp.AddArc([float](-$rInner), [float](-$rInner), [float]($rInner * 2), [float]($rInner * 2), [float]($a0 + 60.0), -60.0)
        $gp.CloseFigure()
        $g.FillPath($brFg, $gp)
        $gp.Dispose()
    }
    $g.FillEllipse($brFg, [float](-$rCenter), [float](-$rCenter), [float]($rCenter * 2), [float]($rCenter * 2))
    $g.Restore($state)
}

function Draw-HighVoltageTriangle($g, [float]$cx, [float]$cy, [float]$r, [float]$scaleX, $brFill, $brBolt, $penFrame) {
    # Authentic ISO W012 High-Voltage Warning Triangle with crisp lightning bolt polygon
    $state = $g.Save()
    $g.TranslateTransform($cx, $cy)
    $g.ScaleTransform($scaleX, 1.0)

    $triPts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF 0.0, ([float](-$r * 1.04))),
        (New-Object System.Drawing.PointF ([float]($r * 1.08)), ([float]($r * 0.84))),
        (New-Object System.Drawing.PointF ([float](-$r * 1.08)), ([float]($r * 0.84)))
    )
    $penJoin = $penFrame.Clone()
    $penJoin.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.FillPolygon($brFill, $triPts)
    $g.DrawPolygon($penJoin, $triPts)
    $penJoin.Dispose()

    # Crisp vector lightning bolt inside triangle
    $boltPts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF ([float](-$r * 0.04)), ([float](-$r * 0.56))),
        (New-Object System.Drawing.PointF ([float]($r * 0.24)),  ([float](-$r * 0.56))),
        (New-Object System.Drawing.PointF ([float]($r * 0.02)),  ([float](-$r * 0.06))),
        (New-Object System.Drawing.PointF ([float]($r * 0.28)),  ([float](-$r * 0.06))),
        (New-Object System.Drawing.PointF ([float](-$r * 0.16)), ([float]($r * 0.62))),
        (New-Object System.Drawing.PointF ([float](-$r * 0.06)), ([float]($r * 0.12))),
        (New-Object System.Drawing.PointF ([float](-$r * 0.30)), ([float]($r * 0.12)))
    )
    $g.FillPolygon($brBolt, $boltPts)
    $g.Restore($state)
}

# Shared Aerospace Meridian Palette
$colOchre     = [System.Drawing.Color]::FromArgb(250, 198, 134, 42)
$colOchreDeep = [System.Drawing.Color]::FromArgb(252, 178, 114, 32)
$colOffWhite  = [System.Drawing.Color]::FromArgb(248, 228, 225, 218)
$colCharcoal  = [System.Drawing.Color]::FromArgb(252, 24, 27, 32)
$colCharSoft  = [System.Drawing.Color]::FromArgb(235, 42, 46, 52)
$colRedSeam   = [System.Drawing.Color]::FromArgb(205, 154, 58, 42)
$colRivetTi   = [System.Drawing.Color]::FromArgb(225, 168, 174, 182)
$colGasket    = [System.Drawing.Color]::FromArgb(215, 22, 24, 28)

$brOchre     = New-Object System.Drawing.SolidBrush($colOchre)
$brOchreDeep = New-Object System.Drawing.SolidBrush($colOchreDeep)
$brOffWhite  = New-Object System.Drawing.SolidBrush($colOffWhite)
$brCharcoal  = New-Object System.Drawing.SolidBrush($colCharcoal)
$brCharSoft  = New-Object System.Drawing.SolidBrush($colCharSoft)
$brRedSeam   = New-Object System.Drawing.SolidBrush($colRedSeam)
$brPanelRec  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(75, 16, 18, 22))
$penSeam     = New-Object System.Drawing.Pen($colGasket, 8.0)
$penSeamFine = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(140, 28, 30, 35), 4.0)
$penGroove   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 52, 52, 52), 9.0)
$penRidge    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 196, 196, 196), 5.0)
$penOchreBox = New-Object System.Drawing.Pen($colOchre, 10.0)
$penCharBox  = New-Object System.Drawing.Pen($colCharcoal, 18.0)

# ==============================================================================
# 1. GUNMETAL SHIELD + PMAD 4K VECTOR STENCIL ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048 -> U 0..0.5, V 0.5..1.0): PMAD Long Side Pressure Panel (+Z / -Z, aspect ~1.06:0.98)
#    TR (2048..4096, 0..2048 -> U 0.5..1.0, V 0.5..1.0): PMAD West End Bulkhead (-X, aspect ~1.22:0.56 -> scaleX=0.46)
#    BL (0..2048, 2048..4096 -> U 0..0.5, V 0..0.5): General Structural Dark Gunmetal Titanium
#    BR (2048..4096, 2048..4096 -> U 0.5..1.0, V 0..0.5): Heavy Ground-Contact Basalt-Dusted Gunmetal
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: PMAD FRONT/REAR BOLTED PRESSURE DOOR (0..2048, 0..2048) ---
# World quad: W = 1.04 m x H = 0.96 m -> aspect 1.083 -> scaleX = 0.923
$cG.g.FillRectangle($brPanelRec, 84, 84, 1880, 1880)
$cG.g.DrawRectangle($penSeam, 76, 76, 1896, 1896)
$hG.g.DrawRectangle($penGroove, 76, 76, 1896, 1896)
$cG.g.DrawRectangle($penSeamFine, 134, 134, 1780, 1780)
$hG.g.DrawRectangle($penRidge, 134, 134, 1780, 1780)
Draw-Rivets $cG.g $hG.g 108 108 1832 1832 9 9 13 13 $colRivetTi

# Subtle top & bottom ochre accent bars
$cG.g.FillRectangle($brOchre, 205, 195, 1638, 34)
$cG.g.FillRectangle($brOchre, 205, 1825, 1638, 34)

# Primary Hero Voltage Typography ("500V DC" + "PWR-FSP-01 // 40 kWe")
Draw-AspectText $cG.g "500V DC" "Franklin Gothic Demi Cond" 375 ([System.Drawing.FontStyle]::Regular) $brOchre 1024 460 0.92
Draw-AspectText $cG.g "PWR-FSP-01 // 40 kWe" "Bahnschrift Condensed" 155 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1024 720 0.92
$cG.g.FillRectangle($brOffWhite, 250, 825, 1548, 12)

# Dual Authentic ISO Hazard Emblems (Left: Ionizing Radiation Trefoil, Right: High-Voltage Warning Triangle)
$penTrefBorder = New-Object System.Drawing.Pen($colCharcoal, 22.0)
Draw-RadiationTrefoil $cG.g 645 1175 235 0.92 $brOchre $brCharcoal $penTrefBorder
Draw-HighVoltageTriangle $cG.g 1405 1190 255 0.92 $brOchre $brCharcoal $penTrefBorder
$penTrefBorder.Dispose()

# Crisp bottom safety & Paschen specification lines
$cG.g.FillRectangle($brOchre, 250, 1500, 1548, 12)
Draw-AspectText $cG.g "1 BAR N2 // PASCHEN-SAFE" "Bahnschrift Condensed" 135 ([System.Drawing.FontStyle]::Bold) $brOchre 1024 1620 0.92
Draw-AspectText $cG.g "PRESSURIZED HVDC TRANSFORMER / RECTIFIER SKID" "Bahnschrift Condensed" 74 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1024 1748 0.92

# --- TR: PMAD WEST END PLATE ABOVE CABLE GLANDS (2048..4096, 0..2048) ---
# World quad: W = 1.24 m x H = 0.58 m -> aspect 2.138 -> scaleX = 0.468
$cG.g.FillRectangle($brPanelRec, 2124, 90, 1896, 1868)
$cG.g.DrawRectangle($penSeam, 2116, 82, 1912, 1884)
$hG.g.DrawRectangle($penGroove, 2116, 82, 1912, 1884)
Draw-Rivets $cG.g $hG.g 2158 134 1828 1780 10 5 11 22 $colRivetTi

# Bold top & bottom safety-ochre hazard border strips
$cG.g.FillRectangle($brOchre, 2210, 210, 1724, 64)
$cG.g.FillRectangle($brOchre, 2210, 1780, 1724, 64)

# Razor-sharp FIXED stencil ("1 BAR N2" + "PASCHEN-SAFE" — ZERO typos!)
Draw-AspectText $cG.g "1 BAR N2" "Franklin Gothic Demi Cond" 520 ([System.Drawing.FontStyle]::Regular) $brOchre 3072 645 0.468
$cG.g.FillRectangle($brOffWhite, 2280, 965, 1584, 24)
Draw-AspectText $cG.g "PASCHEN-SAFE" "Franklin Gothic Demi Cond" 415 ([System.Drawing.FontStyle]::Regular) $brOffWhite 3072 1265 0.468
Draw-AspectText $cG.g "HERMETIC DRY NITROGEN · 500V DC HVDC" "Bahnschrift Condensed" 182 ([System.Drawing.FontStyle]::Bold) $brOchre 3072 1620 0.468

# --- BL: GENERAL STRUCTURAL DARK GUNMETAL (0..2048, 2048..4096) ---
for ($gx = 512; $gx -lt 2048; $gx += 512) {
    $cG.g.DrawLine($penSeamFine, $gx, 2048, $gx, 4096)
    $hG.g.DrawLine($penGroove, $gx, 2048, $gx, 4096)
}
for ($gy = 2560; $gy -lt 4096; $gy += 512) {
    $cG.g.DrawLine($penSeamFine, 0, $gy, 2048, $gy)
    $hG.g.DrawLine($penGroove, 0, $gy, 2048, $gy)
}
Draw-Rivets $cG.g $hG.g 72 2120 1904 1904 8 8 10 10 $colRivetTi

# --- BR: HEAVY GROUND-CONTACT GUNMETAL PLINTH & PIT COLLAR (2048..4096, 2048..4096) ---
for ($gx = 2560; $gx -lt 4096; $gx += 512) {
    $cG.g.DrawLine($penSeam, $gx, 2048, $gx, 4096)
    $hG.g.DrawLine($penGroove, $gx, 2048, $gx, 4096)
}
Draw-Rivets $cG.g $hG.g 2128 2140 1888 1860 8 6 12 12 $colRivetTi

$cG.bmp.Save("$outDir\stencil_gunmetal_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save("$outDir\height_gunmetal_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

# ==============================================================================
# 2. Z-93 THERMAL RADIATOR PANEL 4K ATLAS (4096 x 4096)
#    Left Half (0..2048, 0..4096 -> U 0.0..0.5, V 0.0..1.0): Ribbed Heat-Pipe Radiator Petal
#       - 18 radial heat-pipe micro-channel ribs
#       - 2 concentric transverse heat-pipe header bars (V=0.36 & V=0.72 -> GDI+ y=2620 & y=1145)
#       - Subtle terracotta-red & crisp off-white thermal expansion seam bands along edges & joints!
#    Right Half (2048..4096, 0..4096 -> U 0.5..1.0, V 0.0..1.0): Apex Hub Dome & Clean Matte Z-93 Trim
# ==============================================================================
$cZ = New-Canvas 4096 4096
$hZ = New-Canvas 4096 4096
$hZ.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$penHeatPipeGroove = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(135, 152, 148, 142), 5.0)
$penHeatPipeH      = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 68, 68, 68), 8.0)
$penHeatPipeCrown  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 186, 186, 186), 14.0)
$penRedExp         = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(210, 158, 54, 38), 16.0)
$penWhiteExp       = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(235, 240, 238, 234), 10.0)
$penHdrDark        = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(185, 76, 80, 86), 24.0)
$penHdrLight       = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 212, 212, 212), 26.0)

# 16 fine longitudinal heat-pipe radiator tubes across petal width (x = 96..1952)
for ($i = 0; $i -lt 16; $i++) {
    $px = 112.0 + $i * 121.6
    # Soft raised crown along tube center in heightmap
    $hZ.g.DrawLine($penHeatPipeCrown, [float]$px, 48, [float]$px, 4048)
    # Recessed weld seam between tubes
    $sx = $px + 60.8
    if ($i -lt 15) {
        $cZ.g.DrawLine($penHeatPipeGroove, [float]$sx, 48, [float]$sx, 4048)
        $hZ.g.DrawLine($penHeatPipeH, [float]$sx, 48, [float]$sx, 4048)
    }
}

# Subtle red/white thermal expansion seams along radial petal borders
$cZ.g.DrawLine($penRedExp, 42, 0, 42, 4096)
$cZ.g.DrawLine($penWhiteExp, 60, 0, 60, 4096)
$cZ.g.DrawLine($penRedExp, 2006, 0, 2006, 4096)
$cZ.g.DrawLine($penWhiteExp, 1988, 0, 1988, 4096)

# 2 Concentric Heat-Pipe Header Lines & Red/White Thermal Expansion Joints (V=0.72 -> y=1145; V=0.36 -> y=2620)
foreach ($hy in @(1145, 2620)) {
    $cZ.g.DrawLine($penHdrDark, 24, $hy, 2024, $hy)
    $hZ.g.DrawLine($penHdrLight, 24, $hy, 2024, $hy)
    # Thin terracotta-red & crisp white thermal expansion tape bordering header seam
    $cZ.g.DrawLine($penRedExp, 48, ($hy - 26), 2000, ($hy - 26))
    $cZ.g.DrawLine($penWhiteExp, 48, ($hy + 26), 2000, ($hy + 26))
}
# Outer rim & inner hub flange border lines
$cZ.g.DrawLine($penHdrDark, 0, 46, 2048, 46)
$cZ.g.DrawLine($penRedExp, 24, 72, 2024, 72)
$cZ.g.DrawLine($penHdrDark, 0, 4050, 2048, 4050)
Draw-Rivets $cZ.g $hZ.g 88 100 1872 3896 6 12 7 7 ([System.Drawing.Color]::FromArgb(190, 146, 148, 152))

# Right Half: Z-93 Hub Cap Gore Panels + Technical Stamp
for ($gx = 2560; $gx -lt 4096; $gx += 512) {
    $cZ.g.DrawLine($penHeatPipeGroove, $gx, 0, $gx, 4096)
    $hZ.g.DrawLine($penHeatPipeH, $gx, 0, $gx, 4096)
}
for ($gy = 512; $gy -lt 4096; $gy += 512) {
    $cZ.g.DrawLine($penHeatPipeGroove, 2048, $gy, 4096, $gy)
    $hZ.g.DrawLine($penHeatPipeH, 2048, $gy, 4096, $gy)
}
Draw-AspectText $cZ.g "Z-93 THERMAL RADIATOR · 460 K" "Bahnschrift Condensed" 88 ([System.Drawing.FontStyle]::Bold) $brCharSoft 3072 1024 1.0
Draw-AspectText $cZ.g "NASA FSP 40 kWe · NO STEP" "Bahnschrift Condensed" 76 ([System.Drawing.FontStyle]::Bold) $brRedSeam 3072 1140 1.0

$cZ.bmp.Save("$outDir\stencil_z93_rad_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hZ.bmp.Save("$outDir\height_z93_rad_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cZ.g.Dispose(); $cZ.bmp.Dispose(); $hZ.g.Dispose(); $hZ.bmp.Dispose()
$penHeatPipeGroove.Dispose(); $penHeatPipeH.Dispose(); $penHeatPipeCrown.Dispose()
$penRedExp.Dispose(); $penWhiteExp.Dispose(); $penHdrDark.Dispose(); $penHdrLight.Dispose()

# ==============================================================================
# 3. SAFETY-OCHRE MAST RADIATION PLACARD + 1 BAR N2 GAUGE DIAL 2K ATLAS (2048 x 2048)
#    TL (0..1024, 0..1024 -> U 0.0..0.5, V 0.5..1.0): Mast Radiation Hazard Placard (W=0.52 x H=0.36 -> aspect 1.44 -> scaleX=0.69)
#    BL-L (0..512, 1024..1536 -> U 0.0..0.25, V 0.25..0.50): 1.0 BAR N2 Paschen Pressure Sight-Gauge Dial
#    BL-R (512..1024, 1024..2048 -> U 0.25..0.50, V 0.0..0.50): Diagonal Safety-Ochre / Charcoal Hazard Stripe
#    TR (1024..2048, 0..1024 -> U 0.5..1.0, V 0.5..1.0): Clean Solid Muted Safety-Ochre Trim
#    BR (1024..2048, 1024..2048 -> U 0.5..1.0, V 0.0..0.5): Glazed Ivory Ceramic Insulator Band
# ==============================================================================
$cH = New-Canvas 2048 2048
$hH = New-Canvas 2048 2048
$hH.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: MAST RADIATION HAZARD PLACARD ---
$cH.g.FillRectangle($brOchre, 0, 0, 1024, 1024)
$cH.g.DrawRectangle($penCharBox, 26, 26, 972, 972)
$hH.g.DrawRectangle($penGroove, 26, 26, 972, 972)
$cH.g.FillRectangle($brCharcoal, 42, 42, 940, 175)
Draw-AspectText $cH.g "CAUTION — RADIATION" "Franklin Gothic Demi Cond" 132 ([System.Drawing.FontStyle]::Regular) $brOchre 512 132 0.69
Draw-RadiationTrefoil $cH.g 512 480 215 0.69 $null $brCharcoal $null
$cH.g.FillRectangle($brCharcoal, 42, 745, 940, 235)
Draw-AspectText $cH.g "PWR-FSP-01 // 40 kWe" "Bahnschrift Condensed" 112 ([System.Drawing.FontStyle]::Bold) $brOffWhite 512 818 0.69
Draw-AspectText $cH.g "STAY OUTSIDE BERM" "Bahnschrift Condensed" 92 ([System.Drawing.FontStyle]::Bold) $brOchre 512 922 0.69
Draw-Rivets $cH.g $hH.g 56 56 912 912 2 2 14 14 $colRivetTi

# --- BL-Left: 1.0 BAR N2 BOURDON PRESSURE GAUGE DIAL (0..512, 1024..1536 -> U 0..0.25, V 0.25..0.50) ---
$brDialBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 236, 234, 228))
$penTick  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 24, 26, 30), 8.0)
$penGrnA  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 42, 148, 72), 18.0)
$penRedA  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 198, 48, 32), 18.0)
$penNdl   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 198, 42, 28), 11.0)
$cH.g.FillRectangle($brCharcoal, 0, 1024, 512, 512)
$cH.g.FillEllipse($brDialBg, 28, 1052, 456, 456)
$cH.g.DrawArc($penGrnA, 68, 1092, 376, 376, 180, 140)
$cH.g.DrawArc($penRedA, 68, 1092, 376, 376, 135, 45)
for ($t = 0; $t -le 10; $t++) {
    $ang = (135.0 + $t * 27.0) * [math]::PI / 180.0
    $x0 = 256 + [math]::Cos($ang) * 165; $y0 = 1280 + [math]::Sin($ang) * 165
    $x1 = 256 + [math]::Cos($ang) * 206; $y1 = 1280 + [math]::Sin($ang) * 206
    $cH.g.DrawLine($penTick, [float]$x0, [float]$y0, [float]$x1, [float]$y1)
}
$cH.g.DrawLine($penNdl, 256, 1280, 325, 1130)
$cH.g.FillEllipse($brCharcoal, 232, 1256, 48, 48)
Draw-AspectText $cH.g "1.0 BAR" "Bahnschrift Condensed" 62 ([System.Drawing.FontStyle]::Bold) $brCharcoal 256 1380 1.0
Draw-AspectText $cH.g "DRY N2" "Bahnschrift Condensed" 42 ([System.Drawing.FontStyle]::Bold) $brCharSoft 256 1435 1.0
$brDialBg.Dispose(); $penTick.Dispose(); $penGrnA.Dispose(); $penRedA.Dispose(); $penNdl.Dispose()

# --- BL-Bot & Right: Diagonal Hazard Stripes ---
Draw-HazardBand $cH.g 0 1536 1024 512 $colOchre $colCharcoal 64
Draw-HazardBand $cH.g 512 1024 512 512 $colOchre $colCharcoal 64

# --- TR: Solid Safety-Ochre Trim ---
$cH.g.FillRectangle($brOchre, 1024, 0, 1024, 1024)

# --- BR: Glazed Ivory Ceramic Insulator Shed Ribs ---
$brCer = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 224, 218, 206))
$cH.g.FillRectangle($brCer, 1024, 1024, 1024, 1024)
$penCerGroove = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 130, 124, 116), 12.0)
for ($cy = 1088; $cy -lt 2048; $cy += 128) {
    $cH.g.DrawLine($penCerGroove, 1024, $cy, 2048, $cy)
    $hH.g.DrawLine($penGroove, 1024, $cy, 2048, $cy)
}
$brCer.Dispose(); $penCerGroove.Dispose()

$cH.bmp.Save("$outDir\stencil_hazard_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hH.bmp.Save("$outDir\height_hazard_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cH.g.Dispose(); $cH.bmp.Dispose(); $hH.g.Dispose(); $hH.bmp.Dispose()

$brOchre.Dispose(); $brOchreDeep.Dispose(); $brOffWhite.Dispose(); $brCharcoal.Dispose(); $brCharSoft.Dispose()
$brRedSeam.Dispose(); $brPanelRec.Dispose(); $penSeam.Dispose(); $penSeamFine.Dispose()
$penGroove.Dispose(); $penRidge.Dispose(); $penOchreBox.Dispose(); $penCharBox.Dispose()

Write-Output "PWR_FSP_01_STENCILS_OK"
