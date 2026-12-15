# Generates ultra-crisp 4K/2K antialiased vector aerospace stencils, V-funnel alignment chevrons,
# optical AprilTag docking fiducial, and panel rivet height maps for MOB-CRT-01
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Graphics — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\mob_crt_01\textures"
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

$brOffWhite = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(250, 236, 232, 222))
$brPureWht  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 242, 240, 235))
$brOchre    = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 206, 138, 40))
$brCharcoal = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 20, 22, 26))
$brCharSoft = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(224, 34, 38, 44))
$brBlueCryo = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(242, 42, 92, 136))
$penSeam    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(175, 20, 22, 26), 6.0)
$penGroove  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 60, 60, 60), 7.0)
$penSubtle  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 36, 38, 42), 4.0)
$colRivetTi = [System.Drawing.Color]::FromArgb(215, 178, 184, 192)
$colRivetOc = [System.Drawing.Color]::FromArgb(195, 136, 88, 28)

# ==============================================================================
# 1. TRACTOR CHASSIS GUNMETAL 4K ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048 -> U 0..0.5, V 0.5..1):
#       Tractor Side Rail ("MERIDIAN // CART-01" + "18 KWH EV UTILITY · FOLLOW-ME / EVA")
#       World panel: 0.74 m W x 0.16 m H = 4.625:1 -> scaleX = 0.24
#       Center-lower bay reserved cleanly for flush 500V DC copper charge dock!
#    TR-Top (2048..4096, 0..1024 -> U 0.5..1.0, V 0.75..1.00):
#       Rear Coupler Bulkhead ("AUTO-COUPLE 48V · PULL FOR EVA RELEASE")
#       World panel: 0.60 m W x 0.11 m H = 5.45:1 on 2:1 rect -> scaleX = 0.37
#    TR-BL (2048..3072, 1024..2048 -> U 0.50..0.75, V 0.50..0.75):
#       V-Funnel Capture Cone Alignment Chevrons (Ochre & Charcoal pointing UP toward +V throat!)
#    TR-BR (3072..4096, 1024..2048 -> U 0.75..1.00, V 0.50..0.75):
#       Optical 6x6 AprilTag / NASA Docking Fiducial ("TAG-01 · AUTO-DOCK ±5MM")
#    BL (0..2048, 2048..4096 -> U 0..0.5, V 0..0.5): General Dark Gunmetal Titanium
#    BR (2048..4096, 2048..4096 -> U 0.5..1, V 0..0.5): Multi-Trim Sub-Atlas
# ==============================================================================
$cT = New-Canvas 4096 4096
$hT = New-Canvas 4096 4096
$hT.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: TRACTOR SIDE RAIL STENCIL (0..2048, 0..2048) ---
$cT.g.DrawRectangle($penSeam, 28, 86, 1992, 1876)
$hT.g.DrawRectangle($penGroove, 28, 86, 1992, 1876)
$cT.g.FillRectangle($brOchre, 48, 120, 1952, 74)
$cT.g.FillRectangle($brOchre, 48, 1854, 1952, 70)
# Bold upper headline unobstructed ABOVE copper 500V dock!
Draw-AspectText $cT.g "MERIDIAN // CART-01" "Franklin Gothic Demi Cond" 610 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1024 555 0.24
$cT.g.FillRectangle($brOchre, 68, 935, 1912, 36)
# Lower left & right flanking the center copper charge dock (x in 800..1248 reserved for copper dock!)
Draw-AspectText $cT.g "18 KWH EV UTILITY" "Bahnschrift Condensed" 295 ([System.Drawing.FontStyle]::Bold) $brOchre 425 1295 0.24
Draw-AspectText $cT.g "FOLLOW-ME / EVA" "Bahnschrift Condensed" 220 ([System.Drawing.FontStyle]::Bold) $brOffWhite 425 1620 0.24
Draw-AspectText $cT.g "500V DC DRY-MATE" "Bahnschrift Condensed" 295 ([System.Drawing.FontStyle]::Bold) $brOchre 1625 1295 0.24
Draw-AspectText $cT.g "4WS · TI MESH" "Bahnschrift Condensed" 220 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1625 1620 0.24
$cT.g.DrawRectangle($penSubtle, 792, 1020, 464, 790)
Draw-Rivets $cT.g $hT.g 58 242 1932 1560 11 3 7 32 $colRivetTi

# --- TR-TOP: REAR COUPLER BULKHEAD SIGN (2048..4096, 0..1024) ---
$cT.g.FillRectangle($brCharcoal, 2068, 36, 2008, 952)
$cT.g.DrawRectangle($penSeam, 2068, 36, 2008, 952)
$hT.g.DrawRectangle($penGroove, 2068, 36, 2008, 952)
Draw-HazardBand $cT.g 2088 56 1968 156 ([System.Drawing.Color]::FromArgb(248, 204, 136, 38)) ([System.Drawing.Color]::FromArgb(250, 20, 22, 26)) 52
Draw-AspectText $cT.g "AUTO-COUPLE 48V · PULL FOR EVA RELEASE" "Franklin Gothic Demi Cond" 285 ([System.Drawing.FontStyle]::Regular) $brOffWhite 3072 440 0.37
Draw-AspectText $cT.g "V-FUNNEL SELF-ALIGN ±120MM  |  DRY-MATE POWER/DATA" "Bahnschrift Condensed" 175 ([System.Drawing.FontStyle]::Bold) $brOchre 3072 715 0.37
Draw-HazardBand $cT.g 2088 812 1968 156 ([System.Drawing.Color]::FromArgb(248, 204, 136, 38)) ([System.Drawing.Color]::FromArgb(250, 20, 22, 26)) 52

# --- TR-BL: V-FUNNEL ALIGNMENT CHEVRONS (2048..3072, 1024..2048) ---
# Drawn so bright ochre/charcoal chevrons point UPWARD (toward low GDI+ y = high Blender V = coupler throat!)
$cT.g.FillRectangle($brCharcoal, 2048, 1024, 1024, 1024)
$cT.g.FillRectangle($brOchre, 2076, 1052, 968, 968)
# 4 bold charcoal directional chevron arrows pointing toward y=1024 (throat!)
for ($ci = 0; $ci -lt 4; $ci++) {
    $cy = 1130 + $ci * 225
    $pts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF 2110, ($cy + 145)),
        (New-Object System.Drawing.PointF 2560, ($cy + 0)),
        (New-Object System.Drawing.PointF 3010, ($cy + 145)),
        (New-Object System.Drawing.PointF 3010, ($cy + 245)),
        (New-Object System.Drawing.PointF 2560, ($cy + 100)),
        (New-Object System.Drawing.PointF 2110, ($cy + 245))
    )
    $cT.g.FillPolygon($brCharcoal, $pts)
}
# Crisp dark framing border & centerline alignment stripe
$penThickChar = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(252, 20, 22, 26), 28.0)
$cT.g.DrawRectangle($penThickChar, 2072, 1048, 976, 976)
$penCenterWht = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(230, 238, 234, 224), 16.0)
$cT.g.DrawLine($penCenterWht, 2560, 1068, 2560, 2004)
$penThickChar.Dispose(); $penCenterWht.Dispose()
Draw-Rivets $cT.g $hT.g 2106 1082 908 908 5 5 10 10 $colRivetTi

# --- TR-BR: OPTICAL APRILTAG / NASA DOCKING FIDUCIAL (3072..4096, 1024..2048) ---
# Quiet bright matte-white background + thick black 8x8 AprilTag matrix + precision corner crosshairs!
$cT.g.FillRectangle($brPureWht, 3072, 1024, 1024, 1024)
$penTagFrame = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 18, 20, 24), 18.0)
$cT.g.DrawRectangle($penTagFrame, 3098, 1050, 972, 972)
$penTagFrame.Dispose()

# Authentic asymmetric 6x6 AprilTag data pattern inside 8x8 black-bordered tag (centered at x=3584, y=1475)
$tagRows = @(
    "11111111",
    "10110011",
    "11001001",
    "10101101",
    "10010111",
    "11100011",
    "10111001",
    "11111111"
)
$cell = 84
$tagX0 = 3584 - ($cell * 4)
$tagY0 = 1126
for ($r = 0; $r -lt 8; $r++) {
    for ($c = 0; $c -lt 8; $c++) {
        if ($tagRows[$r][$c] -eq '1') {
            $cT.g.FillRectangle($brCharcoal, $tagX0 + $c * $cell, $tagY0 + $r * $cell, $cell + 1, $cell + 1)
        }
    }
}
# Precision orange-ochre optical alignment crosshairs at 4 corners & center tick marks
$penCross = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(252, 202, 128, 32), 10.0)
foreach ($cx in @(3156, 4012)) {
    foreach ($cy in @(1108, 1824)) {
        $cT.g.DrawLine($penCross, ($cx - 24), $cy, ($cx + 24), $cy)
        $cT.g.DrawLine($penCross, $cx, ($cy - 24), $cx, ($cy + 24))
    }
}
$penCross.Dispose()
# Bottom alignment readout bar
$cT.g.FillRectangle($brCharcoal, 3136, 1848, 896, 132)
Draw-AspectText $cT.g "TAG-01 // AUTO-DOCK ±5MM" "Franklin Gothic Demi Cond" 74 ([System.Drawing.FontStyle]::Regular) $brPureWht 3584 1914 0.94

# --- BL: GENERAL STRUCTURAL GUNMETAL RIVETS (0..2048, 2048..4096) ---
Draw-Rivets $cT.g $hT.g 64 2112 1920 1920 7 7 9 9 $colRivetTi

# --- BR: TRIM SUB-ATLAS GROOVES (2048..4096, 2048..4096) ---
Draw-Rivets $cT.g $hT.g 2110 2110 904 904 6 6 9 9 $colRivetTi
for ($i = 0; $i -lt 8; $i++) {
    $ly = 2160 + $i * 105
    $hT.g.DrawLine($penGroove, 3140, $ly, 4020, $ly)
}
for ($i = 0; $i -lt 6; $i++) {
    $ly = 3160 + $i * 145
    $hT.g.DrawLine($penGroove, 2120, $ly, 2990, $ly)
}
$penRadar = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(145, 58, 64, 72), 4.0)
for ($rx = 3136; $rx -lt 4032; $rx += 128) { $cT.g.DrawLine($penRadar, $rx, 3136, $rx, 4032) }
for ($ry = 3136; $ry -lt 4032; $ry += 128) { $cT.g.DrawLine($penRadar, 3136, $ry, 4032, $ry) }
$penRadar.Dispose()

$cT.bmp.Save("$outDir\stencil_tractor_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hT.bmp.Save("$outDir\height_tractor_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cT.g.Dispose(); $cT.bmp.Dispose(); $hT.g.Dispose(); $hT.bmp.Dispose()

# ==============================================================================
# 2. TRAILER 6061-AL & STAINLESS 4K ATLAS (4096 x 4096)
#    TL (0..2048, 0..2048 -> U 0..0.5, V 0.5..1):
#       Trailer Side Placard ("ISO PAYLOAD DECK — CORE DRILL / COPV" + "MERIDIAN // CRT-TRL-01")
#       World panel: 0.90 m W x 0.11 m H = 8.18:1 -> scaleX = 0.145
#    TR (2048..4096, 0..2048 -> U 0.5..1, V 0.5..1): Brushed Stainless Steel (Core-Drill & 4x Vacuum Tubes)
#    BL (0..2048, 2048..4096 -> U 0..0.5, V 0..0.5): Brushed 6061-T6 Structural Aluminum Deck & Rails
#    BR (2048..4096, 2048..4096 -> U 0.5..1, V 0..0.5): Dusty Regolith-Weathered Landing Pad & Axles
# ==============================================================================
$cR = New-Canvas 4096 4096
$hR = New-Canvas 4096 4096
$hR.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: TRAILER SIDE RAIL PLACARD (0..2048, 0..2048) ---
$cR.g.DrawRectangle($penSeam, 26, 92, 1996, 1864)
$hR.g.DrawRectangle($penGroove, 26, 92, 1996, 1864)
$cR.g.FillRectangle($brCharcoal, 46, 130, 1956, 86)
$cR.g.FillRectangle($brOchre, 46, 1834, 1956, 86)
Draw-AspectText $cR.g "ISO PAYLOAD DECK — CORE DRILL / COPV" "Franklin Gothic Demi Cond" 510 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 680 0.145
$cR.g.FillRectangle($brCharcoal, 86, 1040, 1876, 40)
Draw-AspectText $cR.g "MERIDIAN // CRT-TRL-01  ·  2.25x1.35M ISO TWIST-LOCK  ·  1200 KG MARS" "Bahnschrift Condensed" 295 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 1465 0.145
Draw-Rivets $cR.g $hR.g 60 280 1928 1480 12 3 5 40 $colRivetTi

# --- TR: STAINLESS VACUUM CORE TUBE COLLAR LINES & SUBTLE SEAMS ---
for ($gy = 256; $gy -lt 2048; $gy += 512) {
    $hR.g.DrawLine($penGroove, 2048, $gy, 4096, $gy)
}

# --- BL: CLEAN BRUSHED 6061-T6 ANODIZED ALUMINUM (ZERO blocky tile grid seams on tubes!) ---
Draw-Rivets $cR.g $hR.g 80 2128 1888 1888 5 5 6 6 $colRivetTi

$cR.bmp.Save("$outDir\stencil_trailer_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hR.bmp.Save("$outDir\height_trailer_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cR.g.Dispose(); $cR.bmp.Dispose(); $hR.g.Dispose(); $hR.bmp.Dispose()

# ==============================================================================
# 3. SAFETY-OCHRE EQUIPMENT CRATE & CRYO BOX 2K ATLAS (2048 x 2048)
#    TL (0..1024, 0..1024 -> U 0..0.5, V 0.5..1): Safety-Ochre Equipment Crate Front/Side Stencil (1.5:1 -> scaleX=0.68)
#    TR (1024..2048, 0..1024 -> U 0.5..1, V 0.5..1): Clean Weathered Safety-Ochre (Lever, Crate Ribs, Accents)
#    BL (0..1024, 1024..2048 -> U 0..0.5, V 0..0.5): Matte-White Z-93 Cold-Sample Cryo Box (1.3:1 -> scaleX=0.78)
#    BR (1024..2048, 1024..2048 -> U 0.5..1, V 0..0.5): Safety-Ochre / Charcoal Hazard Warning Band
# ==============================================================================
$cO = New-Canvas 2048 2048
$hO = New-Canvas 2048 2048
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TL: OCHRE CRATE STENCIL (0..1024, 0..1024) ---
$cO.g.DrawRectangle($penSeam, 34, 44, 956, 936)
$hO.g.DrawRectangle($penGroove, 34, 44, 956, 936)
$cO.g.FillRectangle($brCharcoal, 62, 92, 900, 44)
$cO.g.FillRectangle($brCharcoal, 62, 886, 900, 40)
Draw-AspectText $cO.g "CORE DRILL KIT" "Franklin Gothic Demi Cond" 170 ([System.Drawing.FontStyle]::Regular) $brCharcoal 512 340 0.68
$cO.g.FillRectangle($brCharcoal, 96, 476, 832, 18)
Draw-AspectText $cO.g "MERIDIAN // CART-01" "Bahnschrift Condensed" 112 ([System.Drawing.FontStyle]::Bold) $brCharcoal 512 605 0.68
Draw-AspectText $cO.g "2.0M AUGER · ARCADIA BASALT/ICE" "Bahnschrift Condensed" 74 ([System.Drawing.FontStyle]::Bold) $brCharSoft 512 760 0.68
Draw-Rivets $cO.g $hO.g 74 166 876 686 6 4 7 10 $colRivetOc

# --- TR: CLEAN WEATHERED OCHRE SOLID ---
Draw-Rivets $cO.g $hO.g 1084 64 900 900 5 5 7 7 $colRivetOc

# --- BL: WHITE INSULATED COLD-SAMPLE BOX (0..1024, 1024..2048) ---
$cO.g.DrawRectangle($penSeam, 34, 1068, 956, 936)
$hO.g.DrawRectangle($penGroove, 34, 1068, 956, 936)
$cO.g.FillRectangle($brBlueCryo, 62, 1118, 900, 68)
$cO.g.FillRectangle($brBlueCryo, 62, 1890, 900, 52)
Draw-AspectText $cO.g "COLD SAMPLE" "Franklin Gothic Demi Cond" 165 ([System.Drawing.FontStyle]::Regular) $brCharcoal 512 1368 0.78
Draw-AspectText $cO.g "-80°C VACUUM SEAL" "Bahnschrift Condensed" 108 ([System.Drawing.FontStyle]::Bold) $brBlueCryo 512 1555 0.78
Draw-AspectText $cO.g "Z-93 CRYO INSULATED · MERIDIAN" "Bahnschrift Condensed" 66 ([System.Drawing.FontStyle]::Bold) $brCharSoft 512 1735 0.78

# --- BR: SAFETY-OCHRE / CHARCOAL HAZARD BAND (1024..2048, 1024..2048) ---
Draw-HazardBand $cO.g 1024 1024 1024 1024 ([System.Drawing.Color]::FromArgb(248, 204, 136, 38)) ([System.Drawing.Color]::FromArgb(250, 20, 22, 26)) 72

$cO.bmp.Save("$outDir\stencil_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save("$outDir\height_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()

# ==============================================================================
# 4. ACTUATOR DROP-LEG JACK SPEC BAND (2048 x 2048)
# ==============================================================================
$cA = New-Canvas 2048 2048
$hA = New-Canvas 2048 2048
$hA.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$cA.g.FillRectangle($brOchre, 1044, 96, 984, 52)
$cA.g.FillRectangle($brOchre, 1044, 876, 984, 42)
Draw-AspectText $cA.g "DROP-JACK 15 KN · 48V" "Franklin Gothic Demi Cond" 90 ([System.Drawing.FontStyle]::Regular) $brOffWhite 1536 390 1.0
Draw-AspectText $cA.g "AUTO-LEVEL LANDING LEG" "Bahnschrift Condensed" 64 ([System.Drawing.FontStyle]::Bold) $brOchre 1536 530 1.0
Draw-AspectText $cA.g "PFPE SEALED · SELF-LOCKING" "Consolas" 38 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1536 660 1.0
for ($ry = 180; $ry -lt 850; $ry += 65) {
    $hA.g.DrawLine($penGroove, 1030, $ry, 2040, $ry)
}

$cA.bmp.Save("$outDir\stencil_actuator_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hA.bmp.Save("$outDir\height_actuator_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cA.g.Dispose(); $cA.bmp.Dispose(); $hA.g.Dispose(); $hA.bmp.Dispose()

$brOffWhite.Dispose(); $brPureWht.Dispose(); $brOchre.Dispose(); $brCharcoal.Dispose(); $brCharSoft.Dispose(); $brBlueCryo.Dispose()
$penSeam.Dispose(); $penGroove.Dispose(); $penSubtle.Dispose()
Write-Output "MOB_CRT_01_STENCILS_OK"
