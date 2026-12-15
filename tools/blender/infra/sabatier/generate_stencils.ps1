# Generates ultra-crisp 4K antialiased vector industrial aerospace stencils, placards,
# SCADA display panels, and analog Bourdon pressure gauge dials for the Pad-Side
# Sabatier Methalox Propellant Plant & Cryo Tank Farm (ISRU-SAB-01 / LOX-01 / LCH4-01 / DEP-01)
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Typography — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\sabatier\textures"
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

function Draw-WarningTriangle($g, [float]$cx, [float]$cy, [float]$r, $colFill, $colBorder) {
    $pts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF ([float]$cx), ([float]($cy - $r * 0.92))),
        (New-Object System.Drawing.PointF ([float]($cx + $r * 0.88)), ([float]($cy + $r * 0.65))),
        (New-Object System.Drawing.PointF ([float]($cx - $r * 0.88)), ([float]($cy + $r * 0.65)))
    )
    $brF = New-Object System.Drawing.SolidBrush($colFill)
    $penB = New-Object System.Drawing.Pen($colBorder, [float]($r * 0.14))
    $penB.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.FillPolygon($brF, $pts)
    $g.DrawPolygon($penB, $pts)
    $brB = New-Object System.Drawing.SolidBrush($colBorder)
    $g.FillRectangle($brB, [float]($cx - $r * 0.08), [float]($cy - $r * 0.34), [float]($r * 0.16), [float]($r * 0.50))
    $g.FillEllipse($brB, [float]($cx - $r * 0.09), [float]($cy + $r * 0.25), [float]($r * 0.18), [float]($r * 0.18))
    $brF.Dispose(); $penB.Dispose(); $brB.Dispose()
}

function Draw-BourdonGauge($g, [float]$cx, [float]$cy, [float]$r, [string]$label, [string]$unit, [float]$needleDeg) {
    $brRim  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 42, 46, 52))
    $brFace = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 232, 230, 224))
    $brDark = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 25, 30))
    $brRed  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 178, 52, 34))
    $penTick = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 28, 32, 38), [float]($r * 0.032))
    $penSub  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(220, 62, 66, 72), [float]($r * 0.016))
    $penGrn  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(220, 52, 140, 74), [float]($r * 0.09))
    $penAmb  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(230, 192, 126, 36), [float]($r * 0.09))
    $penRed  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(235, 184, 52, 36), [float]($r * 0.09))

    $g.FillEllipse($brRim, [float]($cx - $r), [float]($cy - $r), [float]($r * 2), [float]($r * 2))
    $ri = $r * 0.88
    $g.FillEllipse($brFace, [float]($cx - $ri), [float]($cy - $ri), [float]($ri * 2), [float]($ri * 2))

    # Colored pressure operating arcs (start 135 deg -> sweep 270 deg)
    $ra = $r * 0.72
    $rectA = New-Object System.Drawing.RectangleF ([float]($cx - $ra)), ([float]($cy - $ra)), ([float]($ra * 2)), ([float]($ra * 2))
    $g.DrawArc($penGrn, $rectA, 135.0, 150.0)
    $g.DrawArc($penAmb, $rectA, 285.0, 65.0)
    $g.DrawArc($penRed, $rectA, 350.0, 55.0)

    # Dial ticks
    for ($i = 0; $i -le 20; $i++) {
        $ang = (135.0 + $i * 13.5) * [math]::PI / 180.0
        $isMaj = ($i % 4 -eq 0)
        $r0 = if ($isMaj) { $r * 0.56 } else { $r * 0.65 }
        $r1 = $r * 0.80
        $p = if ($isMaj) { $penTick } else { $penSub }
        $g.DrawLine($p, [float]($cx + [math]::Cos($ang) * $r0), [float]($cy + [math]::Sin($ang) * $r0),
                        [float]($cx + [math]::Cos($ang) * $r1), [float]($cy + [math]::Sin($ang) * $r1))
    }

    Draw-AspectText $g $label "Bahnschrift Condensed" ([float]($r * 0.24)) ([System.Drawing.FontStyle]::Bold) $brDark $cx ([float]($cy - $r * 0.25)) 1.0
    Draw-AspectText $g $unit  "Consolas"              ([float]($r * 0.19)) ([System.Drawing.FontStyle]::Bold) $brDark $cx ([float]($cy + $r * 0.42)) 1.0

    # Needle
    $na = $needleDeg * [math]::PI / 180.0
    $penNeed = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 22, 24, 28), [float]($r * 0.055))
    $penNeed.EndCap = [System.Drawing.Drawing2D.LineCap]::Triangle
    $g.DrawLine($penNeed, [float]($cx - [math]::Cos($na) * $r * 0.16), [float]($cy - [math]::Sin($na) * $r * 0.16),
                          [float]($cx + [math]::Cos($na) * $r * 0.68), [float]($cy + [math]::Sin($na) * $r * 0.68))
    $g.FillEllipse($brRed, [float]($cx - $r * 0.10), [float]($cy - $r * 0.10), [float]($r * 0.20), [float]($r * 0.20))

    $brRim.Dispose(); $brFace.Dispose(); $brDark.Dispose(); $brRed.Dispose()
    $penTick.Dispose(); $penSub.Dispose(); $penGrn.Dispose(); $penAmb.Dispose(); $penRed.Dispose(); $penNeed.Dispose()
}

$colCharcoal = [System.Drawing.Color]::FromArgb(252, 24, 27, 32)
$colCharSoft = [System.Drawing.Color]::FromArgb(238, 42, 46, 52)
$colOchre    = [System.Drawing.Color]::FromArgb(252, 189, 125, 38)
$colOchreDim = [System.Drawing.Color]::FromArgb(250, 166, 108, 32)
$colWhite    = [System.Drawing.Color]::FromArgb(250, 228, 226, 220)
$colRedHaz   = [System.Drawing.Color]::FromArgb(245, 168, 46, 30)
$colBolt     = [System.Drawing.Color]::FromArgb(235, 138, 144, 152)

$brCharcoal  = New-Object System.Drawing.SolidBrush($colCharcoal)
$brCharSoft  = New-Object System.Drawing.SolidBrush($colCharSoft)
$brOchre     = New-Object System.Drawing.SolidBrush($colOchre)
$brWhite     = New-Object System.Drawing.SolidBrush($colWhite)
$brRedHaz    = New-Object System.Drawing.SolidBrush($colRedHaz)
$brBolt      = New-Object System.Drawing.SolidBrush($colBolt)

# ==============================================================================
# 1. SAFETY-OCHRE PLACARD & HAZARD ATLAS (4096 x 4096) -> Mat_SafetyOchre_Hazard_4K
#    Note on Blender UV -> GDI+ pixel coords:
#      Blender V=1.0 is GDI+ y=0 (TOP). Blender V=0.0 is GDI+ y=4096 (BOTTOM).
#      - Top Half (y=0..2048 -> V 0.50..1.00): Main ISRU-SAB-01 // METHALOX Placard!
#        World quad aspect ~ 1.48 m W x 0.44 m H = 3.36:1 -> on 4096x2048 (2.0:1), scaleX = 0.60!
#      - Bot-Left (x=0..2048, y=2048..4096 -> U 0..0.5, V 0..0.5): Clean weathered Safety-Ochre enamel
#      - Bot-Right (x=2048..4096, y=2048..4096 -> U 0.5..1.0, V 0..0.5):
#          * Top band (y=2048..2760 -> V 0.326..0.500): Diagonal Hazard Chevron Strip
#          * Lower plaque (y=2760..4096 -> V 0.000..0.326): "EXPLOSIVE CH4 / LOX — NO IGNITION" Warning Sign
# ==============================================================================
$cO = New-Canvas 4096 4096
$hO = New-Canvas 4096 4096
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- TOP HALF: ISRU-SAB-01 // METHALOX HERO PLACARD (0..4096, 0..2048) ---
$cO.g.FillRectangle($brOchre, 0, 0, 4096, 2048)
$penBorder = New-Object System.Drawing.Pen($colCharcoal, 42.0)
$penInner  = New-Object System.Drawing.Pen($colCharSoft, 14.0)
$cO.g.DrawRectangle($penBorder, 54, 54, 3988, 1940)
$cO.g.DrawRectangle($penInner, 118, 118, 3860, 1812)

# Subtle dark header & footer accent rules
$cO.g.FillRectangle($brCharcoal, 220, 1345, 3656, 24)
# Corner bolt heads (visual + height relief)
$brHHi = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 224, 224, 224))
$penHLo = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 58, 58, 58), 22.0)
$hO.g.DrawRectangle($penHLo, 54, 54, 3988, 1940)
foreach ($bx in @(185, 3911)) {
    foreach ($by in @(185, 1863)) {
        $cO.g.FillEllipse($brCharcoal, $bx - 48, $by - 48, 96, 96)
        $cO.g.FillEllipse($brBolt,     $bx - 36, $by - 36, 72, 72)
        $hO.g.FillEllipse($brHHi,      $bx - 42, $by - 42, 84, 84)
    }
}

# Crisp aspect-compensated aerospace typography (world 3.36:1 vs UV 2.0:1 -> scaleX = 0.62)
Draw-AspectText $cO.g "ISRU-SAB-01" "Franklin Gothic Demi Cond" 610 ([System.Drawing.FontStyle]::Regular) $brCharcoal 2048 590 0.66
Draw-AspectText $cO.g "METHALOX"    "Franklin Gothic Demi Cond" 470 ([System.Drawing.FontStyle]::Regular) $brCharcoal 2048 1105 0.72
Draw-AspectText $cO.g "MERIDIAN // ARCADIA SABATIER + SOEC · 2,200 kg" "Bahnschrift Condensed" 205 ([System.Drawing.FontStyle]::Bold) $brCharcoal 2048 1585 0.64
Draw-AspectText $cO.g "NASA BVAD FLIGHT SKID · CO2 + 4H2 -> CH4 + 2H2O" "Consolas" 120 ([System.Drawing.FontStyle]::Bold) $brCharSoft 2048 1805 0.66

# --- BOT-RIGHT: HAZARD CHEVRONS + EXPLOSIVE CH4/LOX PLAQUE ---
Draw-HazardBand $cO.g 2048 2048 2048 640 $colOchre $colCharcoal 140
# Lower warning plaque (x=2048..4096, y=2688..4096 -> U 0.5..1.0, V 0.0..0.344)
$cO.g.FillRectangle($brCharcoal, 2048, 2688, 2048, 1408)
$cO.g.FillRectangle($brOchre,    2108, 2748, 1928, 1288)
$cO.g.FillRectangle($brCharcoal, 2148, 2788, 1848, 340)
Draw-WarningTriangle $cO.g 2320 2958 115 $colOchre $colCharcoal
Draw-AspectText $cO.g "CAUTION · CRYOGENIC HAZARD" "Franklin Gothic Demi Cond" 175 ([System.Drawing.FontStyle]::Regular) $brOchre 3150 2958 0.85
Draw-AspectText $cO.g "EXPLOSIVE CH4 / LOX" "Franklin Gothic Demi Cond" 240 ([System.Drawing.FontStyle]::Regular) $brCharcoal 3072 3400 0.88
Draw-AspectText $cO.g "NO IGNITION · MAINTAIN 280 m IBD" "Bahnschrift Condensed" 145 ([System.Drawing.FontStyle]::Bold) $brCharcoal 3072 3740 0.85
Draw-AspectText $cO.g "PRESSURIZED 90 K / 111 K PROPELLANT FARM" "Consolas" 86 ([System.Drawing.FontStyle]::Bold) $brCharSoft 3072 3930 0.88

$cO.bmp.Save((Join-Path $outDir "stencil_ochre_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save((Join-Path $outDir "height_ochre_4k.png"),  [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()
$penBorder.Dispose(); $penInner.Dispose(); $brHHi.Dispose(); $penHLo.Dispose()

# ==============================================================================
# 2. GOLD-MLI LOX EQUATORIAL BAND & STENCIL OVERLAY (4096 x 4096) -> Mat_Quilted_Gold_MLI_4K
#    - BL-Top (y=2048..3072 -> V 0.25..0.50): Sleek Brushed Silver-Al / Z-93 Equatorial Tension Strap
#      (clean aerospace clamping belt w/ bolted splice plates & subtle safety-ochre pinstripes — NO colliding text!)
#    - BL-Bot (y=3072..4096 -> V 0.00..0.25): Dedicated High-Contrast "LOX-01" Tank Stencil Placard
#      mounted squarely between the 4 CFRP legs!
# ==============================================================================
$cG = New-Canvas 4096 4096
# BL-Top: Clean Brushed Titanium/Z-93 Structural Equatorial Tension Belt
$brBand = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 206, 208, 212))
$cG.g.FillRectangle($brBand, 0, 2048, 2048, 1024)
$cG.g.FillRectangle($brCharSoft, 0, 2048, 2048, 68)
$cG.g.FillRectangle($brCharSoft, 0, 3004, 2048, 68)
$cG.g.FillRectangle($brOchre,    0, 2116, 2048, 44)
$cG.g.FillRectangle($brOchre,    0, 2960, 2048, 44)
# Subtle aerospace tension-strap splice plates & rivet rows
foreach ($cx in @(120, 1024, 1928)) {
    $cG.g.FillRectangle($brCharSoft, $cx - 42, 2170, 84, 780)
    foreach ($cy in @(2275, 2465, 2655, 2845)) {
        $cG.g.FillEllipse($brBolt, $cx - 24, $cy - 24, 48, 48)
    }
}
Draw-AspectText $cG.g "CRYOGENIC LOX · 90 K · ZBO MLI" "Bahnschrift Condensed" 165 ([System.Drawing.FontStyle]::Bold) $brCharSoft 572 2560 0.56
Draw-AspectText $cG.g "ISRU-LOX-01 · 10.5 t OXIDIZER"  "Bahnschrift Condensed" 165 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1476 2560 0.56

# BL-Bot: Direct High-Contrast "LOX-01" Tank Badge Placard (aspect ~ 2.2:1 -> scaleX = 0.92, bold & balanced!)
$brBadgeBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(242, 226, 223, 216))
$cG.g.FillRectangle($brBadgeBg, 64, 3124, 1920, 912)
$penB2 = New-Object System.Drawing.Pen($colCharcoal, 32.0)
$cG.g.DrawRectangle($penB2, 64, 3124, 1920, 912)
$cG.g.FillRectangle($brOchre, 80, 3140, 1888, 132)
Draw-AspectText $cG.g "ISRU-LOX-01 // ZBO CRYO SPHERE" "Bahnschrift Condensed" 88 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 3206 0.92
Draw-AspectText $cG.g "LOX-01" "Franklin Gothic Demi Cond" 460 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 3555 0.94
Draw-AspectText $cG.g "LIQUID OXYGEN · 90 K · 10.5 t" "Bahnschrift Condensed" 132 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 3910 0.88

$cG.bmp.Save((Join-Path $outDir "stencil_gold_mli_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $brBand.Dispose(); $brBadgeBg.Dispose(); $penB2.Dispose()

# ==============================================================================
# 3. SILVER-MLI LCH4 TANK STENCIL OVERLAY (4096 x 4096) -> Mat_Quilted_Silver_MLI_4K
#    - BL-Top (y=2048..3072 -> V 0.25..0.50): Crisp Balanced "LCH4-01 // FLAMMABLE CRYO" Placard
#    - BL-Bot (y=3072..4096 -> V 0.00..0.25): Clean Z-93 Matte-White Thermal Saddle Band (zero squished text!)
# ==============================================================================
$cS = New-Canvas 4096 4096
# BL-Top: Clean High-Contrast Flank Placard on Silver MLI (world ~ 1.62 m W x 0.78 m H -> aspect 2.08:1 vs UV 2:1 -> scaleX=0.96!)
$brSBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(244, 228, 229, 231))
$cS.g.FillRectangle($brSBg, 56, 2104, 1936, 912)
$penB3 = New-Object System.Drawing.Pen($colCharcoal, 32.0)
$cS.g.DrawRectangle($penB3, 56, 2104, 1936, 912)
$cS.g.FillRectangle($brOchre, 72, 2120, 1904, 148)
Draw-WarningTriangle $cS.g 196 2194 58 $colCharcoal $colOchre
Draw-WarningTriangle $cS.g 1852 2194 58 $colCharcoal $colOchre
Draw-AspectText $cS.g "FLAMMABLE CRYO · METHANE FUEL" "Bahnschrift Condensed" 98 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 2194 0.94
Draw-AspectText $cS.g "LCH4-01" "Franklin Gothic Demi Cond" 435 ([System.Drawing.FontStyle]::Regular) $brCharcoal 1024 2545 0.96
Draw-AspectText $cS.g "EXPLOSIVE LCH4 · 111 K · 7.0 t · NO IGNITION" "Bahnschrift Condensed" 116 ([System.Drawing.FontStyle]::Bold) $brRedHaz 1024 2895 0.90

# BL-Bot: Clean Matte Z-93 Thermal Saddle Band w/ crisp dark edge trim
$brZ93 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 223, 221, 215))
$cS.g.FillRectangle($brZ93, 0, 3072, 2048, 1024)
$cS.g.FillRectangle($brCharSoft, 0, 3072, 2048, 72)
$cS.g.FillRectangle($brCharSoft, 0, 4024, 2048, 72)
$cS.g.FillRectangle($brOchre,    0, 3144, 2048, 36)
$cS.g.FillRectangle($brOchre,    0, 3988, 2048, 36)

$cS.bmp.Save((Join-Path $outDir "stencil_silver_mli_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cS.g.Dispose(); $cS.bmp.Dispose(); $brSBg.Dispose(); $penB3.Dispose(); $brZ93.Dispose()

# ==============================================================================
# 4. Z-93 26 m2 RADIATOR STENCIL OVERLAY (4096 x 4096) -> Mat_Z93_Radiator_4K
#    - Left Half (x=0..2048, y=0..4096 -> U 0..0.5, V 0..1.0): Ribbed Cassette Panel
#      Top clear fascia band y=0..480 (V 0.88..1.00) & Bottom clear fascia band y=3640..4096 (V 0.00..0.11)
#      are UNRIBBED in 3D so text reads 100% RAZOR-SHARP with ZERO rib clipping!
# ==============================================================================
$cR = New-Canvas 4096 4096
$brRText = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(232, 38, 42, 48))
$brROchre = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 189, 125, 38))
# Top clear unribbed header band (y=80..440)
$cR.g.FillRectangle($brROchre, 110, 310, 1828, 26)
Draw-AspectText $cR.g "ISRU-DEP-01 // Z-93 RADIATOR" "Franklin Gothic Demi Cond" 132 ([System.Drawing.FontStyle]::Regular) $brRText 1024 205 0.78
Draw-AspectText $cR.g "26 m2 PROCESS HEAT REJECTION · 350 K" "Bahnschrift Condensed" 82 ([System.Drawing.FontStyle]::Bold) $brRText 1024 398 0.78

# Bottom clear unribbed footer band (y=3680..4020)
$cR.g.FillRectangle($brROchre, 110, 3710, 1828, 20)
Draw-AspectText $cR.g "HOT GLYCOL HEADER · DO NOT OBSTRUCT" "Bahnschrift Condensed" 102 ([System.Drawing.FontStyle]::Bold) $brRText 1024 3860 0.76

$cR.bmp.Save((Join-Path $outDir "stencil_z93_rad_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cR.g.Dispose(); $cR.bmp.Dispose(); $brRText.Dispose(); $brROchre.Dispose()

# ==============================================================================
# 5. GUNMETAL FRAME: SCADA FASCIA + 4 BOURDON PRESSURE GAUGES (4096 x 4096)
#    -> Bot-Right quadrant (x=2048..4096, y=2048..4096 -> U 0.5..1.0, V 0..0.5)
#      * Sub-TL (x=2048..3072, y=2048..3072 -> U 0.50..0.75, V 0.25..0.50): 4x Bourdon Pressure Gauges (2x2 grid!)
#      * Sub-TR (x=3072..4096, y=2048..3072 -> U 0.75..1.00, V 0.25..0.50): SCADA Avionics Cabinet Front Door
#      * Sub-Bot (x=2048..4096, y=3072..4096 -> U 0.50..1.00, V 0.00..0.25): Process Valve ID & Manifold Legend
# ==============================================================================
$cM = New-Canvas 4096 4096

# 2x2 Bourdon Pressure Gauges (each 512x512 cell inside x=2048..3072, y=2048..3072)
Draw-BourdonGauge $cM.g 2304 2304 232 "SABATIER" "bar" 255.0
Draw-BourdonGauge $cM.g 2816 2304 232 "SOEC O2"  "bar" 290.0
Draw-BourdonGauge $cM.g 2304 2816 232 "CO2 CRYO" "kPa" 210.0
Draw-BourdonGauge $cM.g 2816 2816 232 "GLYCOL"   "bar" 240.0

# SCADA Cabinet Front Fascia (x=3072..4096, y=2048..3072 -> U 0.75..1.00, V 0.25..0.50)
$brCab = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 62, 66, 74))
$brScr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 16, 28, 32))
$brTeal = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 76, 198, 172))
$penCab = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 28, 31, 36), 16.0)
$cM.g.FillRectangle($brCab, 3072, 2048, 1024, 1024)
$cM.g.DrawRectangle($penCab, 3098, 2074, 972, 972)
# Header strip
$cM.g.FillRectangle($brOchre, 3120, 2096, 928, 110)
Draw-AspectText $cM.g "SCADA // ISRU-SAB-01" "Franklin Gothic Demi Cond" 74 ([System.Drawing.FontStyle]::Regular) $brCharcoal 3584 2152 0.92
# Telemetry screen bezel + bold readable readout graphics
$cM.g.FillRectangle($brCharcoal, 3132, 2236, 900, 444)
$cM.g.FillRectangle($brScr,      3156, 2260, 852, 396)
Draw-AspectText $cM.g "SABATIER NOMINAL 348 K" "Consolas" 56 ([System.Drawing.FontStyle]::Bold) $brTeal  3582 2334 0.96
Draw-AspectText $cM.g "LOX 90.2K   LCH4 111.4K" "Consolas" 52 ([System.Drawing.FontStyle]::Bold) $brTeal  3582 2426 0.94
Draw-AspectText $cM.g "SOEC 18.4 kWe  O/F 3.50" "Consolas" 52 ([System.Drawing.FontStyle]::Bold) $brOchre 3582 2518 0.94
Draw-AspectText $cM.g "RAD REJECT 27.6 kWth OK" "Consolas" 50 ([System.Drawing.FontStyle]::Bold) $brTeal  3582 2608 0.94
# 3 Warning triangles & switch labels below screen (matching Panel 02 side cabinet!)
Draw-WarningTriangle $cM.g 3290 2845 78 $colOchre $colCharcoal
Draw-WarningTriangle $cM.g 3584 2845 78 $colOchre $colCharcoal
Draw-WarningTriangle $cM.g 3878 2845 78 $colOchre $colCharcoal
Draw-AspectText $cM.g "500V DC · HIGH TEMP · CRYO VENT" "Bahnschrift Condensed" 54 ([System.Drawing.FontStyle]::Bold) $brWhite 3584 2990 0.92

# Sub-Bot: Valve & Manifold Tag Strip
$cM.g.FillRectangle($brCharcoal, 2048, 3072, 2048, 1024)
$cM.g.FillRectangle($brOchre,    2096, 3120, 1952, 928)
Draw-AspectText $cM.g "GLYCOL ISOLATION · V-101 / V-102 / V-103" "Franklin Gothic Demi Cond" 135 ([System.Drawing.FontStyle]::Regular) $brCharcoal 3072 3410 0.78
Draw-AspectText $cM.g "350 K PROCESS RADIATOR HEADER — LOCKOUT BEFORE EVA" "Bahnschrift Condensed" 96 ([System.Drawing.FontStyle]::Bold) $brCharcoal 3072 3750 0.76

$cM.bmp.Save((Join-Path $outDir "stencil_gunmetal_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cM.g.Dispose(); $cM.bmp.Dispose()
$brCab.Dispose(); $brScr.Dispose(); $brTeal.Dispose(); $penCab.Dispose()

$brCharcoal.Dispose(); $brCharSoft.Dispose(); $brOchre.Dispose(); $brWhite.Dispose(); $brRedHaz.Dispose(); $brBolt.Dispose()
Write-Host "[STENCILS] Generated 5 ultra-crisp 4K GDI+ vector stencil overlays in $outDir"
