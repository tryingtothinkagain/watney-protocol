# Generates ultra-crisp 4K/2K antialiased vector aerospace stencils, pressure gauge dials,
# and height overlays for WTR-ROD-01 (Primary 5.8 m Glacial Ice Rodwell) & WTR-MROD-01
# (Pad-Side 3.5 m Micro-Rodwell) via Windows GDI+ System.Drawing.
# 100% Pure Procedural Vector Typography — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\rodwell\textures"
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
    $iMin = -[int][math]::Ceiling($h / ($stripeW * 2.0)) - 3
    $iMax = [int][math]::Ceiling(($w + $h) / ($stripeW * 2.0)) + 3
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
    $brCol = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220, 184, 190, 198))
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(205, 18, 20, 24), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 226, 226, 226))
    $yTop = $y; $yBot = $y + $h; $xL = $x; $xR = $x + $w
    for ($ix = 0; $ix -lt $nx; $ix++) {
        $px = $xL + ($w * $ix / [math]::Max(1, $nx - 1))
        foreach ($py in @($yTop, $yBot)) {
            $g.FillEllipse($brCol, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
            $g.DrawEllipse($penDark, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2)) }
        }
    }
    if ($ny -gt 2) {
        for ($iy = 1; $iy -lt ($ny - 1); $iy++) {
            $py = $yTop + ($h * $iy / [math]::Max(1, $ny - 1))
            foreach ($px in @($xL, $xR)) {
                $g.FillEllipse($brCol, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
                $g.DrawEllipse($penDark, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2))
                if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $r), [float]($py - $r), [float]($r * 2), [float]($r * 2)) }
            }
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

function Draw-BourdonGauge($g, $hg, [float]$cx, [float]$cy, [float]$rad, [string]$title, [string]$unit, [float]$needleDeg, [bool]$darkDial) {
    # Outer metallic bezel
    $brBezel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 68, 72, 78))
    $brRim   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 165, 170, 178))
    $brFace  = if ($darkDial) {
        New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 28, 32, 38))
    } else {
        New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 236, 234, 226))
    }
    $colInk  = if ($darkDial) { [System.Drawing.Color]::FromArgb(255, 232, 230, 224) } else { [System.Drawing.Color]::FromArgb(255, 22, 24, 28) }
    $brInk   = New-Object System.Drawing.SolidBrush($colInk)
    $penInk  = New-Object System.Drawing.Pen($colInk, [float]($rad * 0.025))
    $penRed  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 198, 46, 30), [float]($rad * 0.075))
    $penGrn  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 48, 160, 82), [float]($rad * 0.055))
    $brHBezel = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 224, 224, 224))
    $brHFace  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 92, 92, 92))

    $g.FillEllipse($brBezel, ($cx - $rad * 1.04), ($cy - $rad * 1.04), ($rad * 2.08), ($rad * 2.08))
    $g.FillEllipse($brRim,   ($cx - $rad * 0.96), ($cy - $rad * 0.96), ($rad * 1.92), ($rad * 1.92))
    $g.FillEllipse($brFace,  ($cx - $rad * 0.86), ($cy - $rad * 0.86), ($rad * 1.72), ($rad * 1.72))
    if ($null -ne $hg) {
        $hg.FillEllipse($brHBezel, ($cx - $rad * 1.04), ($cy - $rad * 1.04), ($rad * 2.08), ($rad * 2.08))
        $hg.FillEllipse($brHFace,  ($cx - $rad * 0.86), ($cy - $rad * 0.86), ($rad * 1.72), ($rad * 1.72))
    }

    # Nominal green arc & red warning arc (sweep from 135 deg clockwise over 270 deg)
    $arcR = $rad * 0.72
    $g.DrawArc($penGrn, ($cx - $arcR), ($cy - $arcR), ($arcR * 2), ($arcR * 2), 210, 120)
    $g.DrawArc($penRed, ($cx - $arcR), ($cy - $arcR), ($arcR * 2), ($arcR * 2), 335, 70)

    # 25 tick marks around 270 deg span (135 deg -> 405 deg)
    for ($i = 0; $i -le 24; $i++) {
        $ang = (135.0 + $i * (270.0 / 24.0)) * [math]::PI / 180.0
        $isMaj = ($i % 4 -eq 0)
        $r0 = if ($isMaj) { $rad * 0.62 } else { $rad * 0.70 }
        $r1 = $rad * 0.80
        $p0x = $cx + [math]::Cos($ang) * $r0; $p0y = $cy + [math]::Sin($ang) * $r0
        $p1x = $cx + [math]::Cos($ang) * $r1; $p1y = $cy + [math]::Sin($ang) * $r1
        $tw = if ($isMaj) { [float]($rad * 0.032) } else { [float]($rad * 0.014) }
        $penTick = New-Object System.Drawing.Pen($colInk, $tw)
        $g.DrawLine($penTick, [float]$p0x, [float]$p0y, [float]$p1x, [float]$p1y)
        $penTick.Dispose()
    }

    Draw-CenteredText $g $title "Consolas" ([float]($rad * 0.16)) ([System.Drawing.FontStyle]::Bold) $brInk $cx ($cy - $rad * 0.28)
    Draw-CenteredText $g $unit  "Consolas" ([float]($rad * 0.14)) ([System.Drawing.FontStyle]::Bold) $brInk $cx ($cy + $rad * 0.44)

    # Needle
    $nAng = $needleDeg * [math]::PI / 180.0
    $nx = $cx + [math]::Cos($nAng) * ($rad * 0.68)
    $ny = $cy + [math]::Sin($nAng) * ($rad * 0.68)
    $tx = $cx - [math]::Cos($nAng) * ($rad * 0.18)
    $ty = $cy - [math]::Sin($nAng) * ($rad * 0.18)
    $penNeedle = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 206, 48, 28), [float]($rad * 0.048))
    $penNeedle.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $penNeedle.EndCap   = [System.Drawing.Drawing2D.LineCap]::Triangle
    $g.DrawLine($penNeedle, [float]$tx, [float]$ty, [float]$nx, [float]$ny)
    $g.FillEllipse($brInk, ($cx - $rad * 0.10), ($cy - $rad * 0.10), ($rad * 0.20), ($rad * 0.20))

    $brBezel.Dispose(); $brRim.Dispose(); $brFace.Dispose(); $brInk.Dispose()
    $penInk.Dispose(); $penRed.Dispose(); $penGrn.Dispose(); $penNeedle.Dispose()
    $brHBezel.Dispose(); $brHFace.Dispose()
}

# Shared Palette
$colOffWhite  = [System.Drawing.Color]::FromArgb(252, 236, 232, 224)
$colOchre     = [System.Drawing.Color]::FromArgb(252, 198, 132, 42)
$colOchreDim  = [System.Drawing.Color]::FromArgb(250, 189, 125, 38)
$colCharcoal  = [System.Drawing.Color]::FromArgb(252, 18, 20, 24)
$colStencilDk = [System.Drawing.Color]::FromArgb(236, 20, 22, 26)
$colDarkPlate = [System.Drawing.Color]::FromArgb(246, 36, 40, 46)
$colSilver    = [System.Drawing.Color]::FromArgb(238, 184, 190, 198)
$colRedWarn   = [System.Drawing.Color]::FromArgb(248, 190, 54, 34)
$colIceBlue   = [System.Drawing.Color]::FromArgb(245, 96, 168, 210)
$colScadaGrn  = [System.Drawing.Color]::FromArgb(248, 72, 214, 118)

$brOffWhite  = New-Object System.Drawing.SolidBrush($colOffWhite)
$brOchre     = New-Object System.Drawing.SolidBrush($colOchre)
$brCharcoal  = New-Object System.Drawing.SolidBrush($colCharcoal)
$brStencilDk = New-Object System.Drawing.SolidBrush($colStencilDk)
$brDarkPlate = New-Object System.Drawing.SolidBrush($colDarkPlate)
$brSilver    = New-Object System.Drawing.SolidBrush($colSilver)
$brRedWarn   = New-Object System.Drawing.SolidBrush($colRedWarn)
$brIceBlue   = New-Object System.Drawing.SolidBrush($colIceBlue)
$brScadaGrn  = New-Object System.Drawing.SolidBrush($colScadaGrn)

$penOchre    = New-Object System.Drawing.Pen($colOchre, 8.0)
$penSilver   = New-Object System.Drawing.Pen($colSilver, 4.0)
$penGroove   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 62, 62, 62), 6.0)
$penDarkLine = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(228, 16, 18, 22), 5.0)
$penStencil  = New-Object System.Drawing.Pen($colStencilDk, 10.0)
$boldStyle   = [System.Drawing.FontStyle]::Bold
$regStyle    = [System.Drawing.FontStyle]::Regular

# ==============================================================================
# 1. GUNMETAL SKID, INSTRUMENTS & PLACARDS 4K ATLAS (4096 x 4096)
#    PNG Y=0..4096 maps to UV V=1.0..0.0!
#      Band 1L (Y 0..768,    X 0..2048    -> U 0.00..0.50, V 0.8125..1.0000): MERIDIAN // WTR-ROD-01 SKID BANNER
#      Band 1R (Y 0..768,    X 2048..4096 -> U 0.50..1.00, V 0.8125..1.0000): MERIDIAN // WTR-MROD-01 SKID BANNER
#      Band 2L (Y 768..1792, X 0..2048    -> U 0.00..0.50, V 0.5625..0.8125): GLYCOL INSTRUMENT PANEL + 2 BOURDON GAUGES
#          Sub-Gauge 1 (Pressure): X 144..880,   Y 848..1584  -> U 0.035..0.215, V 0.613..0.793
#          Sub-Gauge 2 (Temp)    : X 1168..1904, Y 848..1584  -> U 0.285..0.465, V 0.613..0.793
#      Band 2RT(Y 768..1280, X 2048..4096 -> U 0.50..1.00, V 0.6875..0.8125): TO HAB 1 -> 50mm HEAT-TRACED MANIFOLD
#      Band 2RB(Y 1280..1792,X 2048..4096 -> U 0.50..1.00, V 0.5625..0.6875): CAUTION // PRESSURIZED WELLHEAD & HOT GLYCOL
#      Band 3  (Y 1792..3072 -> V 0.2500..0.5625): CLEAN MACHINED GUNMETAL PLATE + SEAMS + RIVETS
#      Band 4  (Y 3072..4096 -> V 0.0000..0.2500): DUSTY LOWER REGOLITH ZONE (SAND-PADS & LOWER RUNNERS)
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- Band 1L: Primary WTR-ROD-01 Skid & SCADA Banner (2048 x 768, 2.67:1) ---
$cG.g.FillRectangle($brDarkPlate, 20, 20, 2008, 728)
Draw-HazardBand $cG.g 32 32 180 704 $colOchre $colCharcoal 38
Draw-HazardBand $cG.g 1836 32 180 704 $colOchre $colCharcoal 38
$cG.g.DrawRectangle($penOchre, 28, 28, 1992, 712)
$cG.g.DrawRectangle($penSilver, 228, 48, 1592, 672)
$hG.g.DrawRectangle($penGroove, 20, 20, 2008, 728)
Draw-CenteredText $cG.g "MERIDIAN // WTR-ROD-01" "Consolas" 112 $boldStyle $brOffWhite 1024 198
$cG.g.FillRectangle($brOchre, 286, 290, 1476, 8)
Draw-CenteredText $cG.g "GLACIAL ICE RODWELL  ·  1500 L H2O" "Consolas" 72 $boldStyle $brOchre 1024 388
Draw-CenteredText $cG.g "5.8M DRILL DERRICK  |  HOT GLYCOL LANCE  |  250 L/SOL" "Consolas" 46 $boldStyle $brIceBlue 1024 510
Draw-CenteredText $cG.g "ARCADIA PLANITIA  ·  500V DC PASCHEN SCADA  ·  SHIP 1" "Consolas" 38 $regStyle $brSilver 1024 616
Draw-Rivets $cG.g $hG.g 256 76 1536 616 10 4 11

# --- Band 1R: Micro WTR-MROD-01 Skid & SCADA Banner (2048 x 768, 2.67:1) ---
$cG.g.FillRectangle($brDarkPlate, 2068, 20, 2008, 728)
Draw-HazardBand $cG.g 2080 32 180 704 $colOchre $colCharcoal 38
Draw-HazardBand $cG.g 3884 32 180 704 $colOchre $colCharcoal 38
$cG.g.DrawRectangle($penOchre, 2076, 28, 1992, 712)
$cG.g.DrawRectangle($penSilver, 2276, 48, 1592, 672)
$hG.g.DrawRectangle($penGroove, 2068, 20, 2008, 728)
Draw-CenteredText $cG.g "MERIDIAN // WTR-MROD-01" "Consolas" 108 $boldStyle $brOffWhite 3072 198
$cG.g.FillRectangle($brOchre, 2334, 290, 1476, 8)
Draw-CenteredText $cG.g "PAD MICRO-RODWELL  ·  500 L H2O" "Consolas" 72 $boldStyle $brOchre 3072 388
Draw-CenteredText $cG.g "3.5M THERMAL MAST  |  SABATIER H2O FEED  |  45 L/SOL" "Consolas" 46 $boldStyle $brIceBlue 3072 510
Draw-CenteredText $cG.g "OLYMPUS DEPOT  ·  500V DC PASCHEN SCADA  ·  SHIP 2" "Consolas" 38 $regStyle $brSilver 3072 616
Draw-Rivets $cG.g $hG.g 2304 76 1536 616 10 4 11

# --- Band 2L: Glycol Heater Instrument Panel & Dual Analog Bourdon Gauges (2048 x 1024) ---
$cG.g.FillRectangle($brDarkPlate, 20, 788, 2008, 984)
$cG.g.DrawRectangle($penSilver, 36, 804, 1976, 952)
$hG.g.DrawRectangle($penGroove, 20, 788, 2008, 984)
# Left Dial: Glycol Loop Pressure (0-12 BAR), centered at (512, 1216), radius 352
Draw-BourdonGauge $cG.g $hG.g 512 1216 352 "PRESSURE" "BAR" 268 $false
# Right Dial: Glycol Supply Temp (-40..+120 C), centered at (1536, 1216), radius 352
Draw-BourdonGauge $cG.g $hG.g 1536 1216 352 "GLYCOL T" "DEG C" 312 $true
# Center vertical divider & tiny LED readout
$cG.g.FillRectangle($brCharcoal, 926, 868, 196, 680)
$cG.g.DrawRectangle($penOchre, 926, 868, 196, 680)
Draw-CenteredText $cG.g "LOOP" "Consolas" 42 $boldStyle $brOchre 1024 940
Draw-CenteredText $cG.g "RUN" "Consolas" 52 $boldStyle $brScadaGrn 1024 1030
Draw-CenteredText $cG.g "84C" "Consolas" 56 $boldStyle $brOffWhite 1024 1160
Draw-CenteredText $cG.g "5.4" "Consolas" 56 $boldStyle $brIceBlue 1024 1280
Draw-CenteredText $cG.g "BAR" "Consolas" 36 $boldStyle $brSilver 1024 1345
Draw-CenteredText $cG.g "12kW" "Consolas" 44 $boldStyle $brOchre 1024 1465
# Bottom telemetry nameplate strip
$cG.g.FillRectangle($brCharcoal, 76, 1606, 1896, 126)
$cG.g.DrawRectangle($penOchre, 76, 1606, 1896, 126)
Draw-CenteredText $cG.g "HOT GLYCOL CIRCULATION  ·  PLATE HX  ·  PRESSURE REG ACTIVE" "Consolas" 50 $boldStyle $brOffWhite 1024 1669

# --- Band 2RT: TO HAB 1 East Pipeline Manifold Box Placard (2048 x 512, 4.0:1) ---
$cG.g.FillRectangle($brDarkPlate, 2068, 784, 2008, 480)
Draw-HazardBand $cG.g 2080 796 156 456 $colOchre $colCharcoal 32
Draw-HazardBand $cG.g 3908 796 156 456 $colOchre $colCharcoal 32
$cG.g.DrawRectangle($penOchre, 2076, 792, 1992, 464)
$hG.g.DrawRectangle($penGroove, 2068, 784, 2008, 480)
Draw-CenteredText $cG.g "TO HAB 1  -->  50mm H2O LINE" "Consolas" 96 $boldStyle $brOffWhite 3072 958
Draw-CenteredText $cG.g "HEAT-TRACED FOIL INSULATED  ·  +4 C MELTWATER OUTLET" "Consolas" 48 $boldStyle $brOchre 3072 1104
Draw-CenteredText $cG.g "WTR-PIPE-01 INTERFACE FLANGE  ·  MAX 6 BAR" "Consolas" 38 $regStyle $brSilver 3072 1192

# --- Band 2RB: Wellhead / Glycol Safety Warning Placard (2048 x 512, 4.0:1) ---
$cG.g.FillRectangle($brDarkPlate, 2068, 1296, 2008, 480)
Draw-HazardBand $cG.g 2080 1308 1984 72 $colOchre $colCharcoal 38
$cG.g.DrawRectangle($penOchre, 2076, 1304, 1992, 464)
$hG.g.DrawRectangle($penGroove, 2068, 1296, 2008, 480)
Draw-CenteredText $cG.g "CAUTION // HOT GLYCOL & PRESSURIZED WELLHEAD" "Consolas" 68 $boldStyle $brOchre 3072 1468
Draw-CenteredText $cG.g "GLACIAL RODWELL CAVITY SEAL  ·  DO NOT OPEN UNDER PRESSURE" "Consolas" 46 $boldStyle $brOffWhite 3072 1588
Draw-CenteredText $cG.g "PROPYLENE GLYCOL +85 C  ·  TRACE-HEATED UMBILICAL REEL" "Consolas" 40 $regStyle $brSilver 3072 1690

# --- Band 3: Machined Aerospace Gunmetal Plate Seams & Rivet Grid (Y 1792..3072) ---
for ($gx = 0; $gx -le 4096; $gx += 512) {
    $cG.g.DrawLine($penDarkLine, $gx, 1792, $gx, 3072)
    $hG.g.DrawLine($penGroove, $gx, 1792, $gx, 3072)
}
foreach ($gy in @(1792, 2432, 3072)) {
    $cG.g.DrawLine($penDarkLine, 0, $gy, 4096, $gy)
    $hG.g.DrawLine($penGroove, 0, $gy, 4096, $gy)
}
for ($bx = 0; $bx -lt 8; $bx++) {
    Draw-Rivets $cG.g $hG.g ($bx * 512 + 28) 1824 456 576 6 5 7
    Draw-Rivets $cG.g $hG.g ($bx * 512 + 28) 2464 456 576 6 5 7
}

$cG.bmp.Save((Join-Path $outDir "stencil_gunmetal_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save((Join-Path $outDir "height_gunmetal_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

# ==============================================================================
# 2. QUILTED GOLD-KAPTON & SILVER-MLI 4K STENCIL OVERLAY (4096 x 4096)
#    Transparent alpha except crisp dark-charcoal foil-printed markings!
#      Top Left  (Y 655..1802, X 0..2048    -> U 0.00..0.50, V 0.56..0.84): WTR-ROD-01 1500 L H2O
#      Top Right (Y 655..1802, X 2048..4096 -> U 0.50..1.00, V 0.56..0.84): WTR-MROD-01 500 L H2O
#      Bot Left  (Y 3276..4016, X 0..2048   -> U 0.00..0.50, V 0.02..0.20): -> TO HAB 1 -> 50mm H2O
#      Bot Right (Y 3276..4016, X 2048..4096-> U 0.50..1.00, V 0.02..0.20): -> TO SABATIER -> 50mm H2O
# ==============================================================================
$cK = New-Canvas 4096 4096

# --- Primary 1500 L Buffer Tank Foil Stencil (U 0.00..0.50, V 0.56..0.84) ---
# Subtle crisp aerospace corner bracket frame (transparent interior so gold MLI crinkle shines!)
$cK.g.DrawRectangle($penStencil, 130, 740, 1788, 976)
$cK.g.FillRectangle($brStencilDk, 130, 740, 1788, 132)
Draw-CenteredText $cK.g "MERIDIAN // WTR-ROD-01" "Consolas" 96 $boldStyle $brOchre 1024 806
Draw-CenteredText $cK.g "1500 L H2O" "Consolas" 244 $boldStyle $brStencilDk 1024 1110
$cK.g.FillRectangle($brStencilDk, 220, 1280, 1608, 12)
Draw-CenteredText $cK.g "MELTWATER BUFFER  ·  +4 C HEATED" "Consolas" 82 $boldStyle $brStencilDk 1024 1396
Draw-CenteredText $cK.g "GLACIAL RODWELL  ·  ARCADIA PLANITIA" "Consolas" 62 $boldStyle $brStencilDk 1024 1534
Draw-CenteredText $cK.g "CAP 1,500 L  |  MLI KAPTON THERMAL WRAP" "Consolas" 46 $boldStyle $brStencilDk 1024 1646

# --- Micro 500 L Buffer Tank Foil Stencil (U 0.50..1.00, V 0.56..0.84) ---
$cK.g.DrawRectangle($penStencil, 2178, 740, 1788, 976)
$cK.g.FillRectangle($brStencilDk, 2178, 740, 1788, 132)
Draw-CenteredText $cK.g "MERIDIAN // WTR-MROD-01" "Consolas" 92 $boldStyle $brOchre 3072 806
Draw-CenteredText $cK.g "500 L H2O" "Consolas" 256 $boldStyle $brStencilDk 3072 1110
$cK.g.FillRectangle($brStencilDk, 2268, 1280, 1608, 12)
Draw-CenteredText $cK.g "PAD MICRO-RODWELL  ·  +4 C BUFFER" "Consolas" 80 $boldStyle $brStencilDk 3072 1396
Draw-CenteredText $cK.g "SABATIER WATER FEED  ·  45 L/SOL" "Consolas" 64 $boldStyle $brStencilDk 3072 1534
Draw-CenteredText $cK.g "CAP 500 L  |  MLI KAPTON THERMAL WRAP" "Consolas" 46 $boldStyle $brStencilDk 3072 1646

# --- Silver-MLI Heat-Traced Pipe Stencil Bands (Y 3276..4016 -> V 0.02..0.20) ---
# Left half: -> TO HAB 1 -> (repeated cleanly at 2 circumferential angles so readable from top & sides!)
foreach ($pyBase in @(3390, 3760)) {
    $cK.g.FillRectangle($brStencilDk, 96, ($pyBase - 86), 1856, 12)
    $cK.g.FillRectangle($brStencilDk, 96, ($pyBase + 74), 1856, 12)
    Draw-CenteredText $cK.g "--->  TO HAB 1  --->   50mm H2O" "Consolas" 86 $boldStyle $brStencilDk 1024 $pyBase
}
# Right half: -> TO SABATIER ->
foreach ($pyBase in @(3390, 3760)) {
    $cK.g.FillRectangle($brStencilDk, 2144, ($pyBase - 86), 1856, 12)
    $cK.g.FillRectangle($brStencilDk, 2144, ($pyBase + 74), 1856, 12)
    Draw-CenteredText $cK.g "--->  TO SABATIER  --->  50mm H2O" "Consolas" 82 $boldStyle $brStencilDk 3072 $pyBase
}

$cK.bmp.Save((Join-Path $outDir "stencil_kapton_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cK.g.Dispose(); $cK.bmp.Dispose()

# ==============================================================================
# 3. SAFETY-OCHRE 2K ATLAS (2048 x 2048)
#    Top Strip    (Y 0..512    -> V 0.750..1.000): Diagonal Charcoal/Ochre Hazard Chevrons
#    Mid Left     (Y 512..1152 -> U 0.00..0.50, V 0.4375..0.750): HOT GLYCOL // GLACIAL RODWELL
#    Mid Right    (Y 512..1152 -> U 0.50..1.00, V 0.4375..0.750): ROTARY TOP-DRIVE // THERMAL LANCE
#    Bottom Band  (Y 1152..2048-> V 0.000..0.4375): Weathered Ochre Aerospace Panels & Rivets
# ==============================================================================
$cO = New-Canvas 2048 2048
$hO = New-Canvas 2048 2048
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

Draw-HazardBand $cO.g 0 0 2048 512 $colOchreDim $colCharcoal 64
$cO.g.DrawLine($penDarkLine, 0, 512, 2048, 512)
$hO.g.DrawLine($penGroove, 0, 512, 2048, 512)

# Mid Left: HOT GLYCOL // GLACIAL RODWELL (1024 x 640, 1.60:1)
$cO.g.DrawRectangle($penDarkLine, 26, 538, 972, 588)
$hO.g.DrawRectangle($penGroove, 26, 538, 972, 588)
Draw-HazardBand $cO.g 38 550 948 58 $colCharcoal $colOchreDim 32
Draw-CenteredText $cO.g "HOT GLYCOL" "Consolas" 126 $boldStyle $brCharcoal 512 718
$cO.g.FillRectangle($brCharcoal, 86, 804, 852, 10)
Draw-CenteredText $cO.g "GLACIAL RODWELL" "Consolas" 82 $boldStyle $brCharcoal 512 894
Draw-CenteredText $cO.g "12 kWe HEATER  ·  +85 C CLOSED LOOP" "Consolas" 40 $boldStyle $brCharcoal 512 986
Draw-CenteredText $cO.g "CAUTION: PRESSURIZED THERMAL FLUID" "Consolas" 32 $boldStyle $brCharcoal 512 1044
Draw-Rivets $cO.g $hO.g 58 634 908 468 6 4 8

# Mid Right: ROTARY TOP-DRIVE // THERMAL LANCE (1024 x 640, 1.60:1)
$cO.g.DrawRectangle($penDarkLine, 1050, 538, 972, 588)
$hO.g.DrawRectangle($penGroove, 1050, 538, 972, 588)
Draw-HazardBand $cO.g 1062 550 948 58 $colCharcoal $colOchreDim 32
Draw-CenteredText $cO.g "TOP-DRIVE" "Consolas" 126 $boldStyle $brCharcoal 1536 718
$cO.g.FillRectangle($brCharcoal, 1110, 804, 852, 10)
Draw-CenteredText $cO.g "ROTARY / LANCE" "Consolas" 82 $boldStyle $brCharcoal 1536 894
Draw-CenteredText $cO.g "WTR-ROD-01  ·  BRUSHLESS 500V DC" "Consolas" 40 $boldStyle $brCharcoal 1536 986
Draw-CenteredText $cO.g "KEEP CLEAR OF ROTATING DRILL STEM" "Consolas" 32 $boldStyle $brCharcoal 1536 1044
Draw-Rivets $cO.g $hO.g 1082 634 908 468 6 4 8

# Bottom Band: Panel grooves & rivets
for ($ox = 0; $ox -le 2048; $ox += 512) {
    $cO.g.DrawLine($penDarkLine, $ox, 1152, $ox, 2048)
    $hO.g.DrawLine($penGroove, $ox, 1152, $ox, 2048)
}
$cO.g.DrawLine($penDarkLine, 0, 1600, 2048, 1600)
$hO.g.DrawLine($penGroove, 0, 1600, 2048, 1600)
for ($bx = 0; $bx -lt 4; $bx++) {
    Draw-Rivets $cO.g $hO.g ($bx * 512 + 28) 1180 456 392 6 4 7
    Draw-Rivets $cO.g $hO.g ($bx * 512 + 28) 1628 456 392 6 4 7
}

$cO.bmp.Save((Join-Path $outDir "stencil_ochre_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save((Join-Path $outDir "height_ochre_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()

# ==============================================================================
# 4. WHITE Z-93 THERMAL COVER STENCIL 2K ATLAS (2048 x 2048)
#    Top Half    (Y 0..1024    -> V 0.500..1.000): Transparent (Procedural Crystalline Frost Collar!)
#    Bottom Half (Y 1024..2048 -> V 0.000..0.500): Matte White Z-93 Glycol Heater Thermal Cover Lid
# ==============================================================================
$cZ = New-Canvas 2048 2048
$hZ = New-Canvas 2048 2048
$hZ.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$penSubtle = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(140, 72, 76, 82), 4.0)
$penLouver = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 92, 92, 92), 5.0)

$cZ.g.DrawRectangle($penDarkLine, 42, 1066, 1964, 940)
$hZ.g.DrawRectangle($penGroove, 42, 1066, 1964, 940)
for ($ly = 1136; $ly -le 1940; $ly += 54) {
    $cZ.g.DrawLine($penSubtle, 78, $ly, 1970, $ly)
    $hZ.g.DrawLine($penLouver, 78, $ly, 1970, $ly)
}
$brZMask = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 228, 225, 218))
$cZ.g.FillRectangle($brZMask, 200, 1290, 1648, 492)
$cZ.g.DrawRectangle($penDarkLine, 200, 1290, 1648, 492)
Draw-HazardBand $cZ.g 212 1302 1624 58 $colOchre $colCharcoal 34
Draw-CenteredText $cZ.g "HOT GLYCOL // THERMAL COVER" "Consolas" 84 $boldStyle $brCharcoal 1024 1468
Draw-CenteredText $cZ.g "Z-93 RADIATION SHIELD · +85 C LOOP" "Consolas" 62 $boldStyle $brCharcoal 1024 1592
Draw-CenteredText $cZ.g "KEEP CLEAR OF REGOLITH  ·  MERIDIAN RODWELL" "Consolas" 44 $boldStyle $brRedWarn 1024 1706
Draw-Rivets $cZ.g $hZ.g 72 1096 1904 880 12 6 10

$cZ.bmp.Save((Join-Path $outDir "stencil_z93_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hZ.bmp.Save((Join-Path $outDir "height_z93_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cZ.g.Dispose(); $cZ.bmp.Dispose(); $hZ.g.Dispose(); $hZ.bmp.Dispose()

Write-Output "WTR-ROD-01 + WTR-MROD-01 vector stencils, gauges & heightmaps generated successfully in $outDir"
