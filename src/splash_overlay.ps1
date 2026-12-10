param(
    [Parameter(Mandatory = $true)][string]$TargetsJson,
    [string]$Label = "أوتوديسك فيوجن 360"
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

$items = [System.IO.File]::ReadAllText($TargetsJson, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
foreach ($item in $items) {
    $src = [string]$item.src
    $dst = [string]$item.dst
    if (-not (Test-Path $src)) { continue }

    $bytes = [System.IO.File]::ReadAllBytes($src)
    $ms = New-Object System.IO.MemoryStream(, $bytes)
    $bmp = [System.Drawing.Bitmap]::FromStream($ms)
    $out = New-Object System.Drawing.Bitmap($bmp.Width, $bmp.Height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($out)
    try {
        $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $g.DrawImage($bmp, 0, 0, $bmp.Width, $bmp.Height)

        $fontSize = [Math]::Max(13, [int]($bmp.Height * 0.044))
        $font = New-Object System.Drawing.Font("Segoe UI", $fontSize, [System.Drawing.FontStyle]::Bold)
        $shadowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(180, 0, 0, 0))
        $textBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(240, 255, 255, 255))
        $fmt = New-Object System.Drawing.StringFormat([System.Drawing.StringFormatFlags]::DirectionRightToLeft)
        $fmt.Alignment = [System.Drawing.StringAlignment]::Near

        $rectShadow = New-Object System.Drawing.RectangleF(($bmp.Width * 0.19 + 2), ($bmp.Height * 0.56 + 2), ($bmp.Width * 0.35), ($bmp.Height * 0.14))
        $rectText = New-Object System.Drawing.RectangleF(($bmp.Width * 0.19), ($bmp.Height * 0.56), ($bmp.Width * 0.35), ($bmp.Height * 0.14))
        $g.DrawString($Label, $font, $shadowBrush, $rectShadow, $fmt)
        $g.DrawString($Label, $font, $textBrush, $rectText, $fmt)

        $tmp = "$dst.tmp.png"
        $out.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
        Move-Item -Force -Path $tmp -Destination $dst
    } finally {
        if ($font) { $font.Dispose() }
        if ($shadowBrush) { $shadowBrush.Dispose() }
        if ($textBrush) { $textBrush.Dispose() }
        if ($fmt) { $fmt.Dispose() }
        $g.Dispose()
        $out.Dispose()
        $bmp.Dispose()
        $ms.Dispose()
    }
}
