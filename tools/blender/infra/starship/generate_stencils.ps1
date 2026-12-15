# Generates ultra-crisp 4K antialiased vector industrial aerospace stencil & height overlays
# for LAND-STARSHIP-01 (SpaceX Mars Cargo/Crew Starship Lander "MERIDIAN // SHIP-04")
# via Windows GDI+ System.Drawing. 100% Pure Procedural Vector Typography - ZERO AI image generation.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\starship\textures"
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

function Draw-WarningTriangle($g, [float]$cx, [float]$cy, [float]$radius, [float]$scaleX, [string]$glyph) {
    $state = $g.Save()
    $g.TranslateTransform($cx, $cy)
    $g.ScaleTransform($scaleX, 1.0)
    $h = $radius * 1.732
    $pts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF 0.0, ([float](-$radius * 1.15))),
        (New-Object System.Drawing.PointF ([float]($radius * 1.05)), ([float]($radius * 0.72))),
        (New-Object System.Drawing.PointF ([float](-$radius * 1.05)), ([float]($radius * 0.72)))
    )
    $brFill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(245, 202, 138, 36))
    $penOut = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(250, 22, 24, 28), ([float]($radius * 0.16)))
    $penOut.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.FillPolygon($brFill, $pts)
    $g.DrawPolygon($penOut, $pts)

    $brDark = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(252, 20, 22, 26))
    if ($glyph -eq "BOLT") {
        $bpts = [System.Drawing.PointF[]]@(
            (New-Object System.Drawing.PointF ([float]($radius * 0.06)), ([float](-$radius * 0.56))),
            (New-Object System.Drawing.PointF ([float](-$radius * 0.28)), ([float]($radius * 0.04))),
            (New-Object System.Drawing.PointF ([float]($radius * 0.02)), ([float]($radius * 0.04))),
            (New-Object System.Drawing.PointF ([float](-$radius * 0.14)), ([float]($radius * 0.54))),
            (New-Object System.Drawing.PointF ([float]($radius * 0.30)), ([float](-$radius * 0.08))),
            (New-Object System.Drawing.PointF ([float](-$radius * 0.02)), ([float](-$radius * 0.08)))
        )
        $g.FillPolygon($brDark, $bpts)
    } else {
        # Crisp exclamation mark
        $g.FillRectangle($brDark, [float](-$radius * 0.11), [float](-$radius * 0.52), [float]($radius * 0.22), [float]($radius * 0.64))
        $g.FillEllipse($brDark, [float](-$radius * 0.12), [float]($radius * 0.24), [float]($radius * 0.24), [float]($radius * 0.24))
    }
    $brFill.Dispose(); $penOut.Dispose(); $brDark.Dispose()
    $g.Restore($state)
}

function Draw-PanelRivets($g, $hg, [float]$x, [float]$y, [float]$w, [float]$h, [int]$nx, [int]$ny, [float]$rx, [float]$ry) {
    $brRiv = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(190, 115, 120, 128))
    $penDark = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(170, 24, 26, 30), 2.5)
    $brH = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 200, 200, 200))
    $yTop = $y; $yBot = $y + $h; $xL = $x; $xR = $x + $w
    for ($ix = 0; $ix -lt $nx; $ix++) {
        $px = $xL + ($w * $ix / [math]::Max(1, $nx - 1))
        foreach ($py in @($yTop, $yBot)) {
            $g.FillEllipse($brRiv, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            $g.DrawEllipse($penDark, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2)) }
        }
    }
    for ($iy = 1; $iy -lt ($ny - 1); $iy++) {
        $py = $yTop + ($h * $iy / [math]::Max(1, $ny - 1))
        foreach ($px in @($xL, $xR)) {
            $g.FillEllipse($brRiv, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            $g.DrawEllipse($penDark, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2))
            if ($null -ne $hg) { $hg.FillEllipse($brH, [float]($px - $rx), [float]($py - $ry), [float]($rx * 2), [float]($ry * 2)) }
        }
    }
    $brRiv.Dispose(); $penDark.Dispose(); $brH.Dispose()
}

$colCharcoal = [System.Drawing.Color]::FromArgb(245, 24, 27, 32)
$colCharSoft = [System.Drawing.Color]::FromArgb(220, 42, 46, 52)
$colOchre    = [System.Drawing.Color]::FromArgb(248, 189, 125, 38)
$colOffWhite = [System.Drawing.Color]::FromArgb(242, 224, 222, 216)
$colDanger   = [System.Drawing.Color]::FromArgb(232, 165, 48, 32)

$brCharcoal  = New-Object System.Drawing.SolidBrush($colCharcoal)
$brCharSoft  = New-Object System.Drawing.SolidBrush($colCharSoft)
$brOchre     = New-Object System.Drawing.SolidBrush($colOchre)
$brOffWhite  = New-Object System.Drawing.SolidBrush($colOffWhite)
$brDanger    = New-Object System.Drawing.SolidBrush($colDanger)
$penSeam     = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(58, 42, 46, 54), 3.5)
$penSeamBox  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(135, 32, 36, 42), 4.5)
$penGroove   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 86, 86, 86), 4.5)
$penWeldHi   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 162, 162, 162), 9.0)

# ==============================================================================
# 1. STAINLESS 304L 4K STENCIL & PANEL HEIGHT OVERLAY (4096 x 4096)
#    UV layout (remember Blender V=0 is image bottom y=4096, V=1 is image top y=0!):
#    - Left half (x 0..2048 -> U 0.00..0.50, V 0.00..1.00): Main 50 m Hull Cylinder & Ogive
#        Mapped over y in [2.40, 50.00] (47.6 m tall) x leeward arc (-92..+92 deg -> ~14.4 m wide)
#        -> Aspect ratio of leeward half = 14.4 m W / 47.6 m H -> scaleX ~ 1.65 for undistorted text!
#        Wait: Upper mid-hull stencil sits around y = 19.5..22.8 m (V = (y-2.4)/47.6 = 0.36..0.43 -> GDI+ y = 2335..2620)
#        AND high forward barrel stencil sits around y = 32.5..35.0 m (V = 0.63..0.68 -> GDI+ y = 1290..1510)
#    - Top-Right (x 2048..4096, y 0..2048 -> U 0.50..1.00, V 0.50..1.00):
#        DEDICATED HIGH-RES LOWER SKIRT STENCIL PLATE (curved leeward arc y = 2.80..7.80 m, H = 5.00 m,
#        az in [-26 deg, +26 deg], arc W = 4.084 m -> world aspect W/H = 0.817 -> scaleX = 1.224!)
#        Contains razor-sharp "MERIDIAN // SHIP-04" + twin aerospace warning triangles + "CRYOGENIC QD // LOX · LCH4"
#        + weld/panel hatch seams!
#    - Bot-Right Sub-Quadrants (x 2048..4096, y 2048..4096 -> U 0.50..1.00, V 0.00..0.50):
#        * C1 (x 2048..3072, y 2048..3072 -> U 0.50..0.75, V 0.25..0.50):
#          Pressurized Crew-Hab Bulkhead Hatch Placard & Interior Structural Ribs
#        * C2 (x 3072..4096, y 2048..3072 -> U 0.75..1.00, V 0.25..0.50): Clean chrome/stainless piston rod
#        * C3 (x 2048..3072, y 3072..4096 -> U 0.50..0.75, V 0.00..0.25): Cargo bay anti-slip deck plate
#        * C4 (x 3072..4096, y 3072..4096 -> U 0.75..1.00, V 0.00..0.25): Basalt-dusted landing footpad steel
# ==============================================================================
$cS = New-Canvas 4096 4096
$hS = New-Canvas 4096 4096
$hS.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# --- LEFT HALF: MAIN HULL UPPER-MID STENCIL & RING WELD BANDS (x 0..2048) ---
# Horizontal 1.8 m ring weld lines across V in [0..1] (26 rings over 47.6 m -> every 155 px!)
for ($ri = 1; $ri -lt 26; $ri++) {
    $wy = [float](4096.0 - ($ri * 4096.0 / 26.44))
    if ($wy -gt 40 -and $wy -lt 4060) {
        $hS.g.DrawLine($penWeldHi, 0, $wy, 2048, $wy)
        $hS.g.DrawLine($penGroove, 0, $wy, 2048, $wy)
        $cS.g.DrawLine($penSeam, 0, $wy, 2048, $wy)
    }
}
# Vertical circumferential sheet splice seams on 304L rings (staggered per ring)
for ($ri = 0; $ri -lt 26; $ri++) {
    $y0 = [float](4096.0 - (($ri + 1) * 4096.0 / 26.44))
    $y1 = [float](4096.0 - ($ri * 4096.0 / 26.44))
    $off = if (($ri % 2) -eq 0) { 340 } else { 680 }
    for ($sx = $off; $sx -lt 2040; $sx += 682) {
        $cS.g.DrawLine($penSeam, $sx, [math]::Max(0, $y0), $sx, [math]::Min(4096, $y1))
        $hS.g.DrawLine($penGroove, $sx, [math]::Max(0, $y0), $sx, [math]::Min(4096, $y1))
    }
}

# Crisp upper-barrel identification stencil right above the cargo bay at y = 32.8 m
# Centered cleanly inside ring band between weld seams y=1305 and y=1460 -> y_center = 1382 (zero seam overlap!)
# Wait: weld seam ri=17 is at 4096 - 17*154.917 = 1462.4; ri=18 is at 1307.5; ri=16 is at 1617.3!
# Place MERIDIAN // SHIP-04 cleanly inside [1320..1450] and subline cleanly inside [1475..1585]!
$cS.g.FillRectangle($brOchre, 410, 1326, 1228, 10)
Draw-AspectText $cS.g "MERIDIAN // SHIP-04" "Bahnschrift" 78 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 1396 1.38
Draw-AspectText $cS.g "ARCADIA PLANITIA CARGO / CREW" "Bahnschrift Condensed" 42 ([System.Drawing.FontStyle]::Bold) $brCharSoft 1024 1528 1.38
$cS.g.FillRectangle($brCharSoft, 510, 1574, 1028, 7)

# --- TOP-RIGHT: DEDICATED LOWER SKIRT HIGH-RES STENCIL PLATE (x 2048..4096, y 0..2048) ---
# Mapped cleanly to leeward curved skirt strip: y in [2.80, 7.80] (H = 5.00 m), az in [-26 deg, +26 deg] (arc W = 4.084 m)
# Exact pixel aspect: W_world / H_world = 4.084 / 5.000 = 0.8168 -> scaleX = 1.224!
# Subtle horizontal ring weld seams on lower skirt (y_world = 3.65, 5.95, 7.60 m -> clean of all labels!)
foreach ($yw in @(3.65, 5.95, 7.60)) {
    $gy = [float](2048.0 * (7.80 - $yw) / 5.00)
    $hS.g.DrawLine($penWeldHi, 2048, $gy, 4096, $gy)
    $hS.g.DrawLine($penGroove, 2048, $gy, 4096, $gy)
    $cS.g.DrawLine($penSeam, 2048, $gy, 4096, $gy)
}
# Vertical sheet seams framing outer flanks cleanly away from text/triangles
foreach ($gx in @(2200, 3960)) {
    $cS.g.DrawLine($penSeam, $gx, 0, $gx, 2048)
    $hS.g.DrawLine($penGroove, $gx, 0, $gx, 2048)
}

# HERO LOWER-SKIRT STENCIL: EXACT "MERIDIAN // SHIP-04" (ZERO TYPOS!)
# Centered over front archway (x = 3072 -> az = 0 deg, y = 415 -> y_world = 6.78 m)
$cS.g.FillRectangle($brOchre, 2300, 286, 1544, 22)
Draw-AspectText $cS.g "MERIDIAN // SHIP-04" "Bahnschrift" 144 ([System.Drawing.FontStyle]::Bold) $brCharcoal 3072 426 1.18
Draw-AspectText $cS.g "SPACEX STARSHIP V3 · ARCADIA PLANITIA LANDER" "Bahnschrift Condensed" 64 ([System.Drawing.FontStyle]::Bold) $brCharSoft 3072 554 1.18
$cS.g.FillRectangle($brCharSoft, 2300, 616, 1544, 12)

# Twin crisp warning triangles & aerospace technical stencils flanking the lower bay & QD panel
Draw-WarningTriangle $cS.g 2520 1210 122 1.22 "BOLT"
Draw-AspectText $cS.g "CAUTION" "Bahnschrift" 48 ([System.Drawing.FontStyle]::Bold) $brCharcoal 2520 1370 1.22
Draw-AspectText $cS.g "CRYO / EXHAUST ZONE" "Bahnschrift Condensed" 36 ([System.Drawing.FontStyle]::Bold) $brCharSoft 2520 1425 1.22

Draw-WarningTriangle $cS.g 3020 1210 122 1.22 "BANG"
Draw-AspectText $cS.g "WALKWAY CLEAR" "Bahnschrift" 44 ([System.Drawing.FontStyle]::Bold) $brCharcoal 3020 1370 1.22
Draw-AspectText $cS.g "RAPTOR BAY ACCESS" "Bahnschrift Condensed" 36 ([System.Drawing.FontStyle]::Bold) $brCharSoft 3020 1425 1.22

# Dedicated QD header plaque cleanly above the open hinged blast cover at az = +14.8 deg (x = 3658, y = 740 -> y_world = 5.99 m)
$cS.g.FillRectangle($brCharcoal, 3325, 655, 670, 165)
Draw-HazardBand $cS.g 3325 655 670 28 $colOchre $colCharcoal 28
Draw-AspectText $cS.g "CRYOGENIC QD PANEL" "Bahnschrift" 48 ([System.Drawing.FontStyle]::Bold) $brOffWhite 3660 726 1.18
Draw-AspectText $cS.g "LOX  //  LCH4  ·  90 K" "Consolas" 38 ([System.Drawing.FontStyle]::Bold) $brOchre 3660 786 1.18

# Left-skirt avionics access hatch outline & rivets (below y=3.65 weld line!)
$cS.g.DrawRectangle($penSeamBox, 2240, 1715, 560, 290)
$hS.g.DrawRectangle($penGroove, 2240, 1715, 560, 290)
Draw-PanelRivets $cS.g $hS.g 2265 1740 510 240 8 4 6 7
Draw-AspectText $cS.g "ECS / GND PWR ACCESS" "Consolas" 28 ([System.Drawing.FontStyle]::Bold) $brCharSoft 2520 1860 1.22

# --- BOT-RIGHT C1: CARGO BAY CREW-HAB BULKHEAD HATCH PLACARD (x 2048..3072, y 2048..3072) ---
# Mapped onto the pressurized crew-hab bulkhead door panel inside the cargo bay (1:1 aspect)
$cS.g.DrawRectangle($penSeamBox, 2088, 2088, 944, 944)
$hS.g.DrawRectangle($penGroove, 2088, 2088, 944, 944)
Draw-PanelRivets $cS.g $hS.g 2116 2116 888 888 10 10 7 7
Draw-HazardBand $cS.g 2140 2150 840 58 $colOchre $colCharcoal 42
$cS.g.FillRectangle($brCharcoal, 2140, 2225, 840, 210)
Draw-AspectText $cS.g "PRESSURIZED CREW HAB" "Bahnschrift" 68 ([System.Drawing.FontStyle]::Bold) $brOffWhite 2560 2290 1.0
Draw-AspectText $cS.g "DECK 2 AIRLOCK // 70 kPa N2-O2" "Bahnschrift Condensed" 48 ([System.Drawing.FontStyle]::Bold) $brOchre 2560 2375 1.0
Draw-AspectText $cS.g "EQUALIZE BEFORE OPENING" "Consolas" 38 ([System.Drawing.FontStyle]::Bold) $brDanger 2560 2890 1.0
Draw-HazardBand $cS.g 2140 2940 840 52 $colOchre $colCharcoal 42

$cS.bmp.Save("$outDir\stencil_stainless_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hS.bmp.Save("$outDir\height_stainless_4k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cS.g.Dispose(); $cS.bmp.Dispose(); $hS.g.Dispose(); $hS.bmp.Dispose()

# ==============================================================================
# 2. SAFETY OCHRE & ELEVATOR STENCIL OVERLAY (2048 x 2048)
#    Top half (y 0..1024 -> V 0.5..1.0): Elevator guardrails / toe-kick stencil + hazard stripes
#    Bot half (y 1024..2048 -> V 0.0..0.5): Clean weathered safety-ochre & gantry crane warning bands
# ==============================================================================
$cO = New-Canvas 2048 2048
$hO = New-Canvas 2048 2048
$hO.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# Top-left (x 0..1024, y 0..1024 -> U 0..0.5, V 0.5..1.0): Elevator toe-kickplate stencil (world 2.8m W x 0.36m H -> aspect ~7.8:1 -> scaleX=0.22!)
# Wait: let's map the elevator front fascia banner (2.4 m x 0.36 m -> aspect 6.67:1) across FULL top band x 0..2048, y 120..520 (aspect 5.12:1 -> scaleX=0.78!)
Draw-HazardBand $cO.g 0 0 2048 118 $colOchre $colCharcoal 72
$cO.g.FillRectangle($brCharcoal, 180, 155, 1688, 250)
Draw-AspectText $cO.g "CREW / CARGO ELEVATOR  //  MAX 1,200 KG  ·  4 SUITED" "Bahnschrift" 76 ([System.Drawing.FontStyle]::Bold) $brOffWhite 1024 282 0.78
Draw-HazardBand $cO.g 0 435 2048 118 $colOchre $colCharcoal 72

# Mid-band (y 580..1024): Gantry crane boom warning stencil ("SWL 5,000 KG // GANTRY HOIST")
Draw-HazardBand $cO.g 0 600 2048 86 $colOchre $colCharcoal 64
Draw-AspectText $cO.g "OVERHEAD GANTRY HOIST  //  SWL 5,000 KG  ·  SHIP-04" "Bahnschrift" 74 ([System.Drawing.FontStyle]::Bold) $brCharcoal 1024 795 0.85
Draw-HazardBand $cO.g 0 905 2048 86 $colOchre $colCharcoal 64

# Bottom half (y 1024..2048 -> V 0.0..0.5): Clean safety-ochre with subtle panel bolts & seams
$hO.g.DrawLine($penGroove, 0, 1024, 2048, 1024)
$hO.g.DrawLine($penGroove, 0, 1536, 2048, 1536)
$cO.g.DrawLine($penSeam, 0, 1536, 2048, 1536)
Draw-PanelRivets $cO.g $hO.g 48 1060 1952 940 16 6 6 6

$cO.bmp.Save("$outDir\stencil_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hO.bmp.Save("$outDir\height_ochre_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cO.g.Dispose(); $cO.bmp.Dispose(); $hO.g.Dispose(); $hO.bmp.Dispose()

# ==============================================================================
# 3. GUNMETAL HARDWARE & QD VALVE PLACARD OVERLAY (2048 x 2048)
#    Top-Left (0..1024, 0..1024 -> U 0..0.5, V 0.5..1.0): Recessed QD bay backplate w/ LOX / LCH4 port labels
#    Top-Right (1024..2048, 0..1024 -> U 0.5..1.0, V 0.5..1.0): Clean gunmetal panel w/ bolt seams
# ==============================================================================
$cG = New-Canvas 2048 2048
$hG = New-Canvas 2048 2048
$hG.g.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))

# QD backplate crisp stencils (LOX on left, LCH4 on right, purge warning at bottom)
$cG.g.DrawRectangle($penSeam, 32, 32, 960, 960)
$hG.g.DrawRectangle($penGroove, 32, 32, 960, 960)
Draw-PanelRivets $cG.g $hG.g 58 58 908 908 10 10 7 7
$cG.g.FillRectangle($brOchre, 74, 84, 380, 74)
$cG.g.FillRectangle($brOchre, 570, 84, 380, 74)
Draw-AspectText $cG.g "LOX  90 K" "Bahnschrift" 54 ([System.Drawing.FontStyle]::Bold) $brCharcoal 264 121 1.0
Draw-AspectText $cG.g "LCH4  111 K" "Bahnschrift" 54 ([System.Drawing.FontStyle]::Bold) $brCharcoal 760 121 1.0
Draw-AspectText $cG.g "PURGE N2 BEFORE DEMATE" "Consolas" 38 ([System.Drawing.FontStyle]::Bold) $brOffWhite 512 910 1.0

$cG.bmp.Save("$outDir\stencil_gunmetal_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$hG.bmp.Save("$outDir\height_gunmetal_2k.png", [System.Drawing.Imaging.ImageFormat]::Png)
$cG.g.Dispose(); $cG.bmp.Dispose(); $hG.g.Dispose(); $hG.bmp.Dispose()

Write-Host "[STENCILS] Generated 4K stainless + 2K ochre + 2K gunmetal vector stencils in $outDir"
