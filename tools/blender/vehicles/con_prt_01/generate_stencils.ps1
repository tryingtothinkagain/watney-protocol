# Generates ultra-crisp 4K/2K aspect-matched antialiased vector aerospace stencils & height overlays
# for CON-PRT-01 + CON-SINT-01 (Self-Propelled Crawler-Track Martian Lavacrete 3D-Printer Gantry &
# Swappable Microwave Basalt-Sintering Head) via Windows GDI+ System.Drawing.
# 100% Pure Procedural Vector Typography — ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_prt_01\textures"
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
    $brCol = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(215, 186, 192, 200))
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(200, 18, 20, 24), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 228, 228, 228))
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

function Draw-WarningTriangle($g, [float]$cx, [float]$cy, [float]$size, $fillCol, $strokeCol) {
    $h = $size * 0.866
    $pts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF ([float]$cx), ([float]($cy - $h * 0.58))),
        (New-Object System.Drawing.PointF ([float]($cx + $size * 0.54)), ([float]($cy + $h * 0.42))),
        (New-Object System.Drawing.PointF ([float]($cx - $size * 0.54)), ([float]($cy + $h * 0.42)))
    )
    $brF = New-Object System.Drawing.SolidBrush($fillCol)
    $penS = New-Object System.Drawing.Pen($strokeCol, [float]($size * 0.085))
    $penS.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.FillPolygon($brF, $pts)
    $g.DrawPolygon($penS, $pts)
    # Stylized RF wave arcs inside warning triangle
    $penArc = New-Object System.Drawing.Pen($strokeCol, [float]($size * 0.055))
    $dotR = $size * 0.055
    $brS = New-Object System.Drawing.SolidBrush($strokeCol)
    $acy = $cy + $h * 0.16
    $g.FillEllipse($brS, [float]($cx - $dotR), [float]($acy - $dotR), [float]($dotR * 2), [float]($dotR * 2))
    foreach ($rad in @(($size * 0.16), ($size * 0.27))) {
        $g.DrawArc($penArc, [float]($cx - $rad), [float]($acy - $rad), [float]($rad * 2), [float]($rad * 2), -145, 110)
    }
    $brF.Dispose(); $penS.Dispose(); $penArc.Dispose(); $brS.Dispose()
}

# Colors
$colOffWhite  = [System.Drawing.Color]::FromArgb(250, 234, 230, 220)
$colOchre     = [System.Drawing.Color]::FromArgb(252, 200, 134, 42)
$colOchreDim  = [System.Drawing.Color]::FromArgb(245, 189, 125, 38)
$colCharcoal  = [System.Drawing.Color]::FromArgb(250, 20, 22, 26)
$colDarkPlate = [System.Drawing.Color]::FromArgb(244, 34, 38, 44)
$colSilver    = [System.Drawing.Color]::FromArgb(230, 176, 182, 190)
$colRedWarn   = [System.Drawing.Color]::FromArgb(245, 182, 54, 34)

$brOffWhite  = New-Object System.Drawing.SolidBrush($colOffWhite)
$brOchre     = New-Object System.Drawing.SolidBrush($colOchre)
$brCharcoal  = New-Object System.Drawing.SolidBrush($colCharcoal)
$brDarkPlate = New-Object System.Drawing.SolidBrush($colDarkPlate)
$brSilver    = New-Object System.Drawing.SolidBrush($colSilver)
$brRedWarn   = New-Object System.Drawing.SolidBrush($colRedWarn)
$penOchre    = New-Object System.Drawing.Pen($colOchre, 8.0)
$penSilver   = New-Object System.Drawing.Pen($colSilver, 4.0)
$penGroove   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 62, 62, 62), 6.0)
$penDarkLine = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(220, 16, 18, 22), 5.0)
$boldStyle   = [System.Drawing.FontStyle]::Bold
$regStyle    = [System.Drawing.FontStyle]::Regular

# ==============================================================================
# 1. GUNMETAL CHASSIS & PLACARDS 4K ATLAS (4096 x 4096)
#    PNG Y=0..4096 maps to UV V=1.0..0.0!
#      Band 1 (Y 0..640    -> UV V 0.84375..1.000, U 0..1,  6.40:1): MAIN GANTRY BRIDGE BANNER
#      Band 2L(Y 640..1720 -> UV V 0.58008..0.84375, U 0..0.5, 1.90:1): CON-SINT-01 RF HAZARD 2.45 GHz — 35 kW
#      Band 2R(Y 640..1720 -> UV V 0.58008..0.84375, U 0.5..1, 1.90:1): MIXER SILO & AUTO-DOCK PLACARD
#      Band 3L(Y 1720..2260-> UV V 0.44824..0.58008, U 0..0.5, 3.79:1): 500V DC AUTO-DOCK FACEPLATE
#      Band 3R(Y 1720..2260-> UV V 0.44824..0.58008, U 0.5..1, 3.79:1): CRAWLER LEG / TROLLEY BADGE
#      Band 4 (Y 2260..3200-> UV V 0.21875..0.44824): CLEAN GUNMETAL PLATE W/ PANEL SEAMS & RIVETS
#      Band 5 (Y 3200..4096-> UV V 0.00000..0.21875): LOWER BOGIE / DUSTY SPLASH ZONE
# ==============================================================================
$cG = New-Canvas 4096 4096
$hG = New-Canvas 4096 4096
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- Band 1: Main Gantry Truss Banner (4096 x 640, 6.40:1) ---
$cG.g.FillRectangle($brDarkPlate, 24, 24, 4048, 592)
Draw-HazardBand $cG.g 36 36 280 568 $colOchre $colCharcoal 44
Draw-HazardBand $cG.g 3780 36 280 568 $colOchre $colCharcoal 44
$cG.g.DrawRectangle($penOchre, 32, 32, 4032, 576)
$cG.g.DrawRectangle($penSilver, 332, 52, 3432, 536)
$hG.g.DrawRectangle($penGroove, 24, 24, 4048, 592)
Draw-CenteredText $cG.g "MERIDIAN // CON-PRT-01 · CRAWLER LAVACRETE GANTRY" "Consolas" 112 $boldStyle $brOffWhite 2048 238
$cG.g.FillRectangle($brOchre, 440, 344, 3216, 8)
Draw-CenteredText $cG.g "16.5M ZERO-RAIL CRAWLER PORTAL   |   30MM BASALT EXTRUSION   |   ISO QUICK-COUPLER   |   500V DC" "Consolas" 52 $boldStyle $brOchre 2048 426
Draw-CenteredText $cG.g "ARCADIA PLANITIA  ·  0.38G AUTONOMOUS ADDITIVE RIG  ·  UNIT 01  ·  SHIP 1 MANIFEST" "Consolas" 38 $regStyle $brSilver 2048 510
Draw-Rivets $cG.g $hG.g 362 78 3372 484 16 4 12

# --- Band 2 Left: CON-SINT-01 RF HAZARD 2.45 GHz — 35 kW (2048 x 1080, 1.90:1) ---
$x0 = 28; $y0 = 668; $w0 = 1992; $h0 = 1024
$cG.g.FillRectangle($brDarkPlate, $x0, $y0, $w0, $h0)
Draw-HazardBand $cG.g ($x0 + 16) ($y0 + 16) ($w0 - 32) 118 $colOchre $colCharcoal 46
Draw-HazardBand $cG.g ($x0 + 16) ($y0 + $h0 - 134) ($w0 - 32) 118 $colOchre $colCharcoal 46
$cG.g.DrawRectangle($penOchre, ($x0 + 12), ($y0 + 12), ($w0 - 24), ($h0 - 24))
$hG.g.DrawRectangle($penGroove, $x0, $y0, $w0, $h0)
# Top yellow/ochre warning header bar
$cG.g.FillRectangle($brOchre, ($x0 + 54), ($y0 + 166), ($w0 - 108), 182)
Draw-CenteredText $cG.g "DANGER // HIGH-POWER MICROWAVE" "Consolas" 88 $boldStyle $brCharcoal ($x0 + $w0 * 0.5) ($y0 + 257)
# RF warning triangle icon on left + bold text on right
Draw-WarningTriangle $cG.g ($x0 + 310) ($y0 + 595) 310 $colOchre $colCharcoal
Draw-CenteredText $cG.g "RF HAZARD 2.45 GHz — 35 kW" "Consolas" 96 $boldStyle $brOffWhite ($x0 + 1235) ($y0 + 505)
Draw-CenteredText $cG.g "SOLID-STATE MICROWAVE WAVEGUIDE" "Consolas" 64 $boldStyle $brOchre ($x0 + 1235) ($y0 + 625)
Draw-CenteredText $cG.g "CON-SINT-01  ·  BASALT SINTERING HEAD" "Consolas" 56 $boldStyle $brSilver ($x0 + 1225) ($y0 + 738)
Draw-CenteredText $cG.g "MAINTAIN 15M EVA EXCLUSION PERIMETER WHEN ENERGIZED" "Consolas" 44 $regStyle $brOffWhite ($x0 + $w0 * 0.5) ($y0 + 840)
Draw-Rivets $cG.g $hG.g ($x0 + 48) ($y0 + 150) ($w0 - 96) ($h0 - 300) 10 5 11

# --- Band 2 Right: MIXER SILO & CON-HAUL-01 INTERFACE PLACARD (2048 x 1080, 1.90:1) ---
$x1 = 2076; $y1 = 668; $w1 = 1992; $h1 = 1024
$cG.g.FillRectangle($brDarkPlate, $x1, $y1, $w1, $h1)
Draw-HazardBand $cG.g ($x1 + 16) ($y1 + 16) ($w1 - 32) 108 $colOchre $colCharcoal 44
$cG.g.DrawRectangle($penOchre, ($x1 + 12), ($y1 + 12), ($w1 - 24), ($h1 - 24))
$hG.g.DrawRectangle($penGroove, $x1, $y1, $w1, $h1)
Draw-CenteredText $cG.g "MERIDIAN // MIXER SILO" "Consolas" 122 $boldStyle $brOchre ($x1 + $w1 * 0.5) ($y1 + 240)
$cG.g.FillRectangle($brOffWhite, ($x1 + 110), ($y1 + 334), ($w1 - 220), 8)
Draw-CenteredText $cG.g "HEATED MLI BASALT HOPPER" "Consolas" 102 $boldStyle $brOffWhite ($x1 + $w1 * 0.5) ($y1 + 448)
Draw-CenteredText $cG.g "92% ARCADIA BASALT  +  8% CON-BIND-03" "Consolas" 68 $boldStyle $brSilver ($x1 + $w1 * 0.5) ($y1 + 585)
$cG.g.FillRectangle($brOchre, ($x1 + 96), ($y1 + 690), ($w1 - 192), 148)
Draw-CenteredText $cG.g "CON-HAUL-01 INTAKE + 500V DOCK" "Consolas" 78 $boldStyle $brCharcoal ($x1 + $w1 * 0.5) ($y1 + 764)
Draw-CenteredText $cG.g "CANTILEVER CRAWLER MOUNT  ·  TRACE-HEATED +18 C" "Consolas" 52 $regStyle $brSilver ($x1 + $w1 * 0.5) ($y1 + 935)
Draw-Rivets $cG.g $hG.g ($x1 + 48) ($y1 + 144) ($w1 - 96) ($h1 - 186) 10 5 11

# --- Band 3 Left: 500V DC AUTO-DOCK FACEPLATE (2048 x 540, 3.79:1) ---
$x2 = 24; $y2 = 1744; $w2 = 2000; $h2 = 492
$cG.g.FillRectangle($brDarkPlate, $x2, $y2, $w2, $h2)
Draw-HazardBand $cG.g ($x2 + 16) ($y2 + 16) 170 ($h2 - 32) $colOchre $colCharcoal 32
Draw-HazardBand $cG.g ($x2 + $w2 - 186) ($y2 + 16) 170 ($h2 - 32) $colOchre $colCharcoal 32
$cG.g.DrawRectangle($penOchre, ($x2 + 10), ($y2 + 10), ($w2 - 20), ($h2 - 20))
$hG.g.DrawRectangle($penGroove, $x2, $y2, $w2, $h2)
Draw-CenteredText $cG.g "500V DC DRY-MATE AUTO-DOCK" "Consolas" 96 $boldStyle $brOchre ($x2 + $w2 * 0.5) ($y2 + 168)
Draw-CenteredText $cG.g "CON-HAUL-01 AUTONOMOUS CHARGE & TELEMETRY" "Consolas" 54 $boldStyle $brOffWhite ($x2 + $w2 * 0.5) ($y2 + 305)
Draw-CenteredText $cG.g "PASCHEN RATED <= 500V DC  ·  SPRING SELF-ALIGNING" "Consolas" 42 $regStyle $brSilver ($x2 + $w2 * 0.5) ($y2 + 402)
Draw-Rivets $cG.g $hG.g ($x2 + 210) ($y2 + 36) ($w2 - 420) ($h2 - 72) 10 3 10

# --- Band 3 Right: CRAWLER LEG & TROLLEY SIDE BADGE (2048 x 540, 3.79:1) ---
$x3 = 2072; $y3 = 1744; $w3 = 2000; $h3 = 492
$cG.g.FillRectangle($brDarkPlate, $x3, $y3, $w3, $h3)
Draw-HazardBand $cG.g ($x3 + 16) ($y3 + 16) 170 ($h3 - 32) $colOchre $colCharcoal 32
Draw-HazardBand $cG.g ($x3 + $w3 - 186) ($y3 + 16) 170 ($h3 - 32) $colOchre $colCharcoal 32
$cG.g.DrawRectangle($penOchre, ($x3 + 10), ($y3 + 10), ($w3 - 20), ($h3 - 20))
$hG.g.DrawRectangle($penGroove, $x3, $y3, $w3, $h3)
Draw-CenteredText $cG.g "CON-PRT-01 // CRAWLER DRIVE" "Consolas" 96 $boldStyle $brOffWhite ($x3 + $w3 * 0.5) ($y3 + 168)
Draw-CenteredText $cG.g "HARMONIC HUBS · LASER GROUND-INDEX · ZERO HYDRAULICS" "Consolas" 50 $boldStyle $brOchre ($x3 + $w3 * 0.5) ($y3 + 305)
Draw-CenteredText $cG.g "ELECTROMECHANICAL LEVELING JACKS  ·  13.7 kPa GROUND PRESSURE" "Consolas" 40 $regStyle $brSilver ($x3 + $w3 * 0.5) ($y3 + 402)
Draw-Rivets $cG.g $hG.g ($x3 + 210) ($y3 + 36) ($w3 - 420) ($h3 - 72) 10 3 10

# --- Band 4: Machined aerospace gunmetal panel seams & rivet grid (Y 2260..3200) ---
for ($gx = 0; $gx -le 4096; $gx += 512) {
    $cG.g.DrawLine($penDarkLine, $gx, 2260, $gx, 3200)
    $hG.g.DrawLine($penGroove, $gx, 2260, $gx, 3200)
}
foreach ($gy in @(2260, 2730, 3200)) {
    $cG.g.DrawLine($penDarkLine, 0, $gy, 4096, $gy)
    $hG.g.DrawLine($penGroove, 0, $gy, 4096, $gy)
}
for ($bx = 0; $bx -lt 8; $bx++) {
    Draw-Rivets $cG.g $hG.g ($bx * 512 + 28) 2288 456 414 6 4 7
    Draw-Rivets $cG.g $hG.g ($bx * 512 + 28) 2758 456 414 6 4 7
}

$cG.bmp.Save((Join-Path $outDir "stencil_gunmetal_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save((Join-Path $outDir "height_gunmetal_4k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

# ==============================================================================
# 2. SAFETY-OCHRE TRIM & CRAWLER WARNING 2K ATLAS (2048 x 2048)
#    Top Strip    (Y 0..512   -> UV V 0.75..1.00): Diagonal Black/Ochre Hazard Chevrons
#    Mid Strip    (Y 512..1024-> UV V 0.50..0.75): CAUTION // AUTONOMOUS CRAWLER TRACK
#    Bottom Half  (Y 1024..2048->UV V 0.00..0.50): Panel seams & rivets on clean weathered ochre
# ==============================================================================
$cO = New-Canvas 2048 2048
$hO = New-Canvas 2048 2048
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

Draw-HazardBand $cO.g 0 0 2048 512 $colOchreDim $colCharcoal 64
$cO.g.DrawLine($penDarkLine, 0, 512, 2048, 512)
$hO.g.DrawLine($penGroove, 0, 512, 2048, 512)

# Mid strip warning banner
$cO.g.FillRectangle($brCharcoal, 24, 540, 2000, 456)
$cO.g.FillRectangle($brOchre, 48, 564, 1952, 408)
$cO.g.DrawRectangle($penDarkLine, 68, 584, 1912, 368)
Draw-CenteredText $cO.g "CAUTION // AUTONOMOUS CRAWLER TRACK" "Consolas" 84 $boldStyle $brCharcoal 1024 700
Draw-CenteredText $cO.g "KEEP CLEAR DURING X-GANTRY TRAVERSE  ·  OPTICAL INDEX ACTIVE" "Consolas" 46 $boldStyle $brCharcoal 1024 832
Draw-Rivets $cO.g $hO.g 92 606 1864 324 12 3 9

# Bottom half panel grooves & rivets
for ($ox = 0; $ox -le 2048; $ox += 512) {
    $cO.g.DrawLine($penDarkLine, $ox, 1024, $ox, 2048)
    $hO.g.DrawLine($penGroove, $ox, 1024, $ox, 2048)
}
$cO.g.DrawLine($penDarkLine, 0, 1536, 2048, 1536)
$hO.g.DrawLine($penGroove, 0, 1536, 2048, 1536)
for ($bx = 0; $bx -lt 4; $bx++) {
    Draw-Rivets $cO.g $hO.g ($bx * 512 + 28) 1052 456 456 6 5 7
    Draw-Rivets $cO.g $hO.g ($bx * 512 + 28) 1564 456 456 6 5 7
}

$cO.bmp.Save((Join-Path $outDir "stencil_ochre_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save((Join-Path $outDir "height_ochre_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()

# ==============================================================================
# 3. WHITE Z-93 THERMAL RADIATOR 2K ATLAS (2048 x 2048)
#    Top Band    (Y 0..880    -> UV V 0.570..1.000): CON-SINT-01 35 kW Microwave ATCS Cooling Lid
#    Mid Band    (Y 880..1760 -> UV V 0.140..0.570): North Leg 500V DC SiC Inverter Zenith Radiator Deck
#    Bottom Strip(Y 1760..2048-> UV V 0.000..0.140): Clean matte-white Z-93 ceramic rim / bevel strip!
# ==============================================================================
$cZ = New-Canvas 2048 2048
$hZ = New-Canvas 2048 2048
$hZ.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

$penSubtle = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(140, 72, 76, 82), 4.0)
$penLouver = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 92, 92, 92), 5.0)

# --- Top Band: CON-SINT-01 Microwave Sinterer Zenith Z-93 Cooling Lid (Y 0..880) ---
# Text placed cleanly in Front & Aft outer bands (outside the central 0.38 m ISO pedestal!)
$cZ.g.DrawRectangle($penDarkLine, 42, 36, 1964, 808)
$hZ.g.DrawRectangle($penGroove, 42, 36, 1964, 808)
for ($ly = 104; $ly -le 780; $ly += 52) {
    $cZ.g.DrawLine($penSubtle, 78, $ly, 1970, $ly)
    $hZ.g.DrawLine($penLouver, 78, $ly, 1970, $ly)
}
$brZMask = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 228, 225, 218))
# Upper (North) margin label strip
$cZ.g.FillRectangle($brZMask, 160, 72, 1728, 178)
$cZ.g.DrawRectangle($penDarkLine, 160, 72, 1728, 178)
Draw-HazardBand $cZ.g 172 82 1704 38 $colOchre $colCharcoal 28
Draw-CenteredText $cZ.g "CON-SINT-01 // 2.45 GHz MICROWAVE SINTER HEAD" "Consolas" 66 $boldStyle $brCharcoal 1024 184
# Lower (South) margin label strip
$cZ.g.FillRectangle($brZMask, 160, 628, 1728, 178)
$cZ.g.DrawRectangle($penDarkLine, 160, 628, 1728, 178)
Draw-CenteredText $cZ.g "Z-93 THERMAL RADIATOR · 35 kW — DO NOT OBSTRUCT" "Consolas" 62 $boldStyle $brRedWarn 1024 690
Draw-HazardBand $cZ.g 172 756 1704 38 $colOchre $colCharcoal 28
Draw-Rivets $cZ.g $hZ.g 68 62 1912 756 12 5 10

# --- Mid Band: North Leg 500V DC SiC Inverter Zenith Radiator Deck (Y 880..1760) ---
$cZ.g.DrawRectangle($penDarkLine, 42, 916, 1964, 808)
$hZ.g.DrawRectangle($penGroove, 42, 916, 1964, 808)
for ($ly = 984; $ly -le 1660; $ly += 52) {
    $cZ.g.DrawLine($penSubtle, 78, $ly, 1970, $ly)
    $hZ.g.DrawLine($penLouver, 78, $ly, 1970, $ly)
}
$cZ.g.FillRectangle($brZMask, 200, 1116, 1648, 408)
$cZ.g.DrawRectangle($penDarkLine, 200, 1116, 1648, 408)
Draw-HazardBand $cZ.g 212 1128 1624 56 $colOchre $colCharcoal 32
Draw-CenteredText $cZ.g "MERIDIAN // CON-PRT-01 POWER BAY" "Consolas" 78 $boldStyle $brCharcoal 1024 1254
Draw-CenteredText $cZ.g "500V DC SiC INVERTER · Z-93 RADIATOR" "Consolas" 64 $boldStyle $brCharcoal 1024 1358
Draw-CenteredText $cZ.g "HIGH VOLTAGE HVDC BUS  ·  KEEP ZENITH CLEAR OF REGOLITH" "Consolas" 42 $boldStyle $brRedWarn 1024 1456
Draw-Rivets $cZ.g $hZ.g 68 942 1912 756 12 5 10

$cZ.bmp.Save((Join-Path $outDir "stencil_z93_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$hZ.bmp.Save((Join-Path $outDir "height_z93_2k.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$cZ.g.Dispose(); $cZ.bmp.Dispose(); $hZ.g.Dispose(); $hZ.bmp.Dispose()

Write-Output "CON-PRT-01 + CON-SINT-01 vector stencils & heightmaps generated successfully in $outDir"
