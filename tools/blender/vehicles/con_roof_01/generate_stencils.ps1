# Generates ultra-crisp 4K/2K aspect-matched antialiased vector industrial aerospace stencil & height overlays
# for CON-ROOF-01 (NASA Langley LSMS Folding Articulated Truss Crane) via Windows GDI+ System.Drawing.
# 100% Pure Procedural Vector Typography — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_roof_01\textures"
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
    $brCol = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(205, 178, 184, 192))
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(190, 20, 22, 26), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 225, 225, 225))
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

# ==============================================================================
# 1. GUNMETAL SLED & PLACARD 4K ATLAS (4096 x 4096) — ASPECT-MATCHED BANNERS!
#    NOTE: PNG Y=0..4096 maps to UV V=1.0..0.0!
#      Band 1 (PNG Y 0..768  -> UV V 0.8125..1.000, full width U 0..1):
#          5.33:1 WIDE SLED SIDE RAIL BANNER (1.52m x 0.26m = 5.8:1 -> 1:1 CRISP ZERO STRETCH!)
#      Band 2 (PNG Y 768..2048 -> UV V 0.500..0.8125):
#          Left  (X 0..2048    -> U 0.0..0.5, 1.6:1): 400V DC PDU Faceplate
#          Right (X 2048..4096 -> U 0.5..1.0, 1.6:1): ISRU BALLAST CRIB PLACARD (2.3:1 / 1.6:1!)
#      Band 3 (PNG Y 2048..4096 -> UV V 0.000..0.500):
#          Clean brushed anodized aerospace gunmetal plate w/ panel seams, grip ribs & rivets!
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$brOffWhite = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(250, 232, 228, 218))
$brOchre    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 206, 142, 46))
$brCharcoal = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(248, 22, 24, 28))
$brDarkPlate= New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(238, 34, 38, 44))
$brSeam     = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(210, 16, 18, 22), 6.0)
$penGroove  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 48, 48, 48), 7.0)
$penOchre   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 200, 136, 42), 8.0)

# --- BAND 1: FULL-WIDTH 5.3:1 SLED SIDE RAIL BANNER (X 0..4096, PNG Y 0..768 -> UV V 0.8125..1.0) ---
$cG.g.FillRectangle($brDarkPlate, 40, 32, 4016, 704)
$cG.g.DrawRectangle($brSeam, 40, 32, 4016, 704)
$hG.g.DrawRectangle($penGroove, 40, 32, 4016, 704)
$cG.g.FillRectangle($brOchre, 56, 48, 3984, 38)
$cG.g.FillRectangle($brOchre, 56, 682, 3984, 38)
# Left & right hazard end tabs
Draw-HazardBand $cG.g 56 86 240 596 ([System.Drawing.Color]::FromArgb(255, 196, 130, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 46
Draw-HazardBand $cG.g 3800 86 240 596 ([System.Drawing.Color]::FromArgb(255, 196, 130, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 46
# Razor-sharp 1:1 aspect aerospace main legend
Draw-CenteredText $cG.g "MERIDIAN // CON-ROOF-01" "Franklin Gothic Demi Cond" 248 ([System.Drawing.FontStyle]::Regular) $brOffWhite 2048 255
$cG.g.FillRectangle($brOchre, 420, 395, 3256, 10)
Draw-CenteredText $cG.g "0.38G MAX WLL: 1200 KG   |   NASA-LaRC LSMS FOLDING TRUSS CRANE   |   400V DC" "Bahnschrift Condensed" 96 ([System.Drawing.FontStyle]::Bold) $brOchre 2048 485
Draw-CenteredText $cG.g "[+] ISO TWIST-LOCK   ·   STOWED: 4.60 x 2.70 x 1.44 M   ·   DEPLOYED: 9.0 M REACH / 4.20 M STANCE   ·   ISO TWIST-LOCK [+]" "Consolas" 46 ([System.Drawing.FontStyle]::Bold) $brOffWhite 2048 605
Draw-Rivets $cG.g $hG.g 340 120 3416 530 13 3 12

# --- BAND 2 LEFT: 400V DC UMBILICAL PDU FACEPLATE (X 0..2048, PNG Y 768..2048 -> UV U 0..0.5, V 0.5..0.8125) ---
$cG.g.FillRectangle($brDarkPlate, 56, 816, 1936, 1184)
$cG.g.DrawRectangle($brSeam, 56, 816, 1936, 1184)
$hG.g.DrawRectangle($penGroove, 56, 816, 1936, 1184)
Draw-HazardBand $cG.g 88 848 1872 104 ([System.Drawing.Color]::FromArgb(255, 196, 130, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 52
Draw-CenteredText $cG.g "400V DC UMBILICAL BUS" "Franklin Gothic Demi Cond" 138 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1024 1095
Draw-CenteredText $cG.g "DRY-MATE ONLY  ·  PASCHEN <= 500V  ·  NO HYDRAULICS" "Bahnschrift Condensed" 68 ([System.Drawing.FontStyle]::Bold) $brOchre 1024 1235
for ($i = 0; $i -lt 7; $i++) {
    $ly = 1345 + $i * 68
    $cG.g.FillRectangle($brCharcoal, 220, $ly, 1608, 28)
    $hG.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 52, 52, 52))), 220, $ly, 1608, 28)
}
Draw-CenteredText $cG.g "CON-ROOF-01 PDU  ·  BRAYCOTE 601EF SEALED DRIVES" "Consolas" 46 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1024 1900
Draw-Rivets $cG.g $hG.g 120 990 1808 960 7 4 12

# --- BAND 2 RIGHT: ISRU BALLAST CRIB PLACARD (X 2048..4096, PNG Y 768..2048 -> UV U 0.5..1.0, V 0.5..0.8125) ---
$cG.g.FillRectangle($brDarkPlate, 2104, 816, 1936, 1184)
$cG.g.DrawRectangle($penOchre, 2104, 816, 1936, 1184)
$hG.g.DrawRectangle($penGroove, 2104, 816, 1936, 1184)
Draw-HazardBand $cG.g 2132 844 1880 120 ([System.Drawing.Color]::FromArgb(255, 196, 130, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 58
Draw-HazardBand $cG.g 2132 1852 1880 120 ([System.Drawing.Color]::FromArgb(255, 196, 130, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 58
Draw-CenteredText $cG.g "CAUTION // COUNTERWEIGHT CRITICAL" "Franklin Gothic Demi Cond" 82 ([System.Drawing.FontStyle]::Regular) $brOchre 3072 1060
Draw-CenteredText $cG.g "LOAD 1600 KG ISRU BALLAST" "Franklin Gothic Demi Cond" 146 ([System.Drawing.FontStyle]::Regular) $brOffWhite 3072 1235
Draw-CenteredText $cG.g "LOW TRAY BEFORE UNFOLD" "Franklin Gothic Demi Cond" 146 ([System.Drawing.FontStyle]::Regular) $brOffWhite 3072 1395
$cG.g.FillRectangle($brOchre, 2240, 1505, 1664, 10)
Draw-CenteredText $cG.g "MERIDIAN // CON-ROOF-01   |   0.38G MAX WLL: 1200 KG" "Bahnschrift Condensed" 72 ([System.Drawing.FontStyle]::Bold) $brOchre 3072 1615
Draw-CenteredText $cG.g "VERIFY 4X HELICAL AUGERS LOCKED  ·  DUMP BALLAST PRIOR TO TRANSIT" "Consolas" 40 ([System.Drawing.FontStyle]::Bold) $brOffWhite 3072 1745
Draw-Rivets $cG.g $hG.g 2168 1005 1808 810 7 4 12

# --- BAND 3: GENERAL STRUCTURAL GUNMETAL PLATE (X 0..4096, PNG Y 2048..4096 -> UV V 0.0..0.5) ---
for ($gx = 0; $gx -lt 4096; $gx += 512) {
    $cG.g.DrawLine($brSeam, $gx, 2048, $gx, 4096)
    $hG.g.DrawLine($penGroove, $gx, 2048, $gx, 4096)
}
for ($gy = 2048; $gy -lt 4096; $gy += 512) {
    $cG.g.DrawLine($brSeam, 0, $gy, 4096, $gy)
    $hG.g.DrawLine($penGroove, 0, $gy, 4096, $gy)
}
# Subtle recessed anti-slip walkway deck ribs in left half of Band 3
for ($iy = 2120; $iy -lt 4020; $iy += 48) {
    $hG.g.DrawLine((New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 175, 175, 175), 6.0)), 64, $iy, 1984, $iy)
}
Draw-Rivets $cG.g $hG.g 2110 2110 1924 1924 9 9 10

$cG.bmp.Save("$outDir\stencil_gunmetal_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save("$outDir\height_gunmetal_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

# ==============================================================================
# 2. SAFETY-OCHRE 2K ATLAS (2048 x 2048) — 3 CLEAN ZONES!
#    Zone 1 (PNG Y 0..560    -> UV V 0.726..1.000, 3.6:1): Outrigger Beam Stencil + Hazard Tip
#    Zone 2 (PNG Y 560..1440 -> UV V 0.297..0.726, 2.3:1): Hook Block & Spreader Bar Stencil
#    Zone 3 (PNG Y 1440..2048-> UV V 0.000..0.297):        100% CLEAN SOLID WEATHERED OCHRE (ZERO TEXT!)
#      Used for EVA crank handle, waist collar, auger hex caps, tow pins, trapdoor latch!
# ==============================================================================
$cO = New-Canvas 2048 2048
$hO = New-Canvas 2048 2048
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# Zone 1: Outrigger 3.6:1 wide banner (PNG Y 0..560 -> UV V 0.726..1.0)
Draw-HazardBand $cO.g 1580 40 432 480 ([System.Drawing.Color]::FromArgb(255, 189, 125, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 48
$cO.g.FillRectangle($brCharcoal, 48, 56, 1500, 24)
$cO.g.FillRectangle($brCharcoal, 48, 480, 1500, 24)
Draw-CenteredText $cO.g "OUTRIGGER // 4.20M STANCE" "Franklin Gothic Demi Cond" 126 ([System.Drawing.FontStyle]::Regular) $brCharcoal 800 225
Draw-CenteredText $cO.g "VERIFY AUGER LOCK  ·  0.38G MAX WLL: 1200 KG" "Bahnschrift Condensed" 66 ([System.Drawing.FontStyle]::Bold) $brCharcoal 800 375
Draw-Rivets $cO.g $hO.g 78 108 1440 344 9 2 10

# Zone 2: Hook Block & Spreader Center Plate (PNG Y 580..1410 -> UV V 0.31..0.715)
$cO.g.DrawRectangle($brSeam, 56, 600, 1936, 790)
$hO.g.DrawRectangle($penGroove, 56, 600, 1936, 790)
Draw-HazardBand $cO.g 84 628 1880 105 ([System.Drawing.Color]::FromArgb(255, 189, 125, 38)) ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 50
Draw-CenteredText $cO.g "0.38G MAX WLL: 1200 KG" "Franklin Gothic Demi Cond" 142 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 910
Draw-CenteredText $cO.g "MERIDIAN // CON-ROOF-01  ·  4.40M SPREADER" "Bahnschrift Condensed" 84 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1095
Draw-CenteredText $cO.g "KEEP CLEAR UNDER SUSPENDED ROOF PANEL" "Consolas" 48 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1245
Draw-Rivets $cO.g $hO.g 116 765 1816 580 7 4 11

# Zone 3 (PNG Y 1440..2048 -> UV V 0.0..0.297): Intentionally CLEAN solid weathered ochre (only subtle panel seam)
$hO.g.DrawLine($penGroove, 0, 1744, 2048, 1744)

$cO.bmp.Save("$outDir\stencil_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save("$outDir\height_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()

# ==============================================================================
# 3. WHITE Z-93 THERMAL WINCH COVER 2K ATLAS (2048 x 2048)
#    Top half    (PNG Y 0..768    -> UV V 0.625..1.0): Winch A Hoist + EVA Crank (2.6:1 aspect!)
#    Mid band    (PNG Y 768..1536 -> UV V 0.250..0.625): Winch B Luffing (2.6:1 aspect!)
#    Bottom band (PNG Y 1536..2048-> UV V 0.000..0.250): Clean Z-93 white curved cowl w/ cooling louvers!
# ==============================================================================
$cZ = New-Canvas 2048 2048
$hZ = New-Canvas 2048 2048
$hZ.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$penLightSeam = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(180, 72, 74, 78), 5.0)

# Winch A (PNG Y 0..768 -> UV V 0.625..1.0)
$cZ.g.DrawRectangle($penLightSeam, 48, 40, 1952, 688)
$hZ.g.DrawRectangle($penGroove, 48, 40, 1952, 688)
$cZ.g.FillRectangle($brOchre, 72, 64, 1904, 34)
Draw-CenteredText $cZ.g "WINCH A // HOIST 400V DC" "Franklin Gothic Demi Cond" 132 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 235
Draw-CenteredText $cZ.g "0.38G MAX WLL: 1200 KG  ·  EVA MANUAL CRANK ->" "Bahnschrift Condensed" 78 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 390
Draw-CenteredText $cZ.g "Z-93 THERMAL RADIATOR COATING — DO NOT PAINT" "Consolas" 44 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 510
for ($i = 0; $i -lt 3; $i++) {
    $ly = 568 + $i * 40
    $cZ.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(155, 95, 96, 98))), 220, $ly, 1608, 16)
    $hZ.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 58, 58, 58))), 220, $ly, 1608, 16)
}
Draw-Rivets $cZ.g $hZ.g 100 128 1848 564 8 3 9

# Winch B (PNG Y 768..1536 -> UV V 0.25..0.625)
$cZ.g.DrawRectangle($penLightSeam, 48, 808, 1952, 688)
$hZ.g.DrawRectangle($penGroove, 48, 808, 1952, 688)
$cZ.g.FillRectangle($brOchre, 72, 832, 1904, 34)
Draw-CenteredText $cZ.g "WINCH B // BOOM LUFFING" "Franklin Gothic Demi Cond" 132 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 1003
Draw-CenteredText $cZ.g "MERIDIAN // CON-ROOF-01  ·  LSMS TENSION DRIVE" "Bahnschrift Condensed" 78 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1158
Draw-CenteredText $cZ.g "Z-93 THERMAL RADIATOR COATING — DO NOT PAINT" "Consolas" 44 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1278
for ($i = 0; $i -lt 3; $i++) {
    $ly = 1336 + $i * 40
    $cZ.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(155, 95, 96, 98))), 220, $ly, 1608, 16)
    $hZ.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 58, 58, 58))), 220, $ly, 1608, 16)
}
Draw-Rivets $cZ.g $hZ.g 100 896 1848 564 8 3 9

# Clean Z-93 louver band (PNG Y 1536..2048 -> UV V 0.0..0.25)
for ($i = 0; $i -lt 6; $i++) {
    $ly = 1600 + $i * 64
    $cZ.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(120, 108, 110, 114))), 140, $ly, 1768, 20)
    $hZ.g.FillRectangle((New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 68, 68, 68))), 140, $ly, 1768, 20)
}

$cZ.bmp.Save("$outDir\stencil_z93_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hZ.bmp.Save("$outDir\height_z93_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cZ.g.Dispose(); $cZ.bmp.Dispose(); $hZ.g.Dispose(); $hZ.bmp.Dispose()

# ==============================================================================
# 4. WOVEN ISRU BALLAST BAG STENCIL (1024 x 1024)
# ==============================================================================
$cB = New-Canvas 1024 1024
$brBagInk = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(220, 38, 36, 34))
$brBagAcc = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(218, 174, 102, 30))
$cB.g.FillRectangle($brBagAcc, 80, 310, 864, 24)
$cB.g.FillRectangle($brBagAcc, 80, 690, 864, 24)
Draw-CenteredText $cB.g "MERIDIAN ISRU" "Franklin Gothic Demi Cond" 112 ([System.Drawing.FontStyle]::Regular) $brBagInk 512 435
Draw-CenteredText $cB.g "BASALT BALLAST · 250 KG" "Bahnschrift Condensed" 76 ([System.Drawing.FontStyle]::Bold) $brBagInk 512 575
$cB.bmp.Save("$outDir\stencil_bag_1k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cB.g.Dispose(); $cB.bmp.Dispose()

$brOffWhite.Dispose(); $brOchre.Dispose(); $brCharcoal.Dispose(); $brDarkPlate.Dispose()
$brSeam.Dispose(); $penGroove.Dispose(); $penOchre.Dispose(); $penLightSeam.Dispose()
$brBagInk.Dispose(); $brBagAcc.Dispose()
Write-Output "STENCILS_PASS2_OK"
