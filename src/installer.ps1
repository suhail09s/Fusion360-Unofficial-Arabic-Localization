param(
    [Alias("Restore")]
    [switch]$Uninstall,
    [switch]$Silent,
    [switch]$Rtl,
    [switch]$Force,
    [switch]$UpdateIfChanged,
    [ValidateSet("standard", "pro")]
    [string]$Mode = "pro",
    [string]$FusionRoot = "",
    [string]$OptionsXml = "",
    [string]$BackupBase = "",
    [string]$PrefsJson = "",
    [string]$PreviewPng = "",
    [int]$PreviewTab = 0,
    [switch]$VerifyUiEvents,
    [switch]$HomeTab,
    [switch]$Splash
)

$ErrorActionPreference = "Stop"
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    [Console]::InputEncoding = [System.Text.Encoding]::UTF8
} catch {}

$DataDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $DataDir
$ApplyScript = Join-Path $DataDir "apply_pack.py"

if (-not $PrefsJson) {
    $PrefsJson = Join-Path $env:LOCALAPPDATA "Fusion360-Arabic\terminology_prefs.json"
}

function Test-SmartAppControlEnforced {
    try {
        $reg = Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy" -Name "VerifiedAndReputablePolicyState" -ErrorAction SilentlyContinue
        if ($reg -and [int]$reg.VerifiedAndReputablePolicyState -eq 1) { return $true }
    } catch {}
    return $false
}

function Test-ValidFusionRoot {
    param([string]$PathToCheck)
    if (-not $PathToCheck) { return $false }
    if (-not (Test-Path (Join-Path $PathToCheck "Fusion360.exe"))) { return $false }
    return (Test-Path (Join-Path $PathToCheck "StringTable\en-US")) -or (Test-Path (Join-Path $PathToCheck "StringTable\tr-TR"))
}

function Find-FusionRoot {
    param([string]$Override)
    if ($Override -and (Test-ValidFusionRoot $Override)) {
        return $Override
    }
    $bases = @()
    foreach ($rootEnv in @($env:LOCALAPPDATA, $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramData)) {
        if ($rootEnv) {
            $bases += (Join-Path $rootEnv "Autodesk\webdeploy\production")
        }
    }
    $dirs = @()
    foreach ($prodBase in $bases) {
        if (Test-Path $prodBase) {
            $dirs += Get-ChildItem -Path $prodBase -Directory -ErrorAction SilentlyContinue |
                Where-Object { Test-ValidFusionRoot $_.FullName }
        }
    }
    if ($dirs.Count -gt 0) {
        $sorted = $dirs | Sort-Object { (Get-Item (Join-Path $_.FullName "Fusion360.exe")).LastWriteTime } -Descending
        return $sorted[0].FullName
    }
    return $null
}

function Find-PythonExe {
    param([string]$Root)
    if ($Root) {
        $bundled = Join-Path $Root "Python\python.exe"
        if (Test-Path $bundled) { return $bundled }
    }
    $cmds = Get-Command python -All -ErrorAction SilentlyContinue | Where-Object {
        $_.Source -and ($_.Source -notmatch '\\WindowsApps\\python(\d+(\.\d+)?)?\.exe$')
    }
    if ($cmds) { return ($cmds | Select-Object -First 1).Source }
    return $null
}

function Invoke-ApplyPack {
    param(
        [string]$Action,
        [string]$Root,
        [string]$UseMode = "standard",
        [switch]$UseRtl,
        [switch]$UseForce,
        [switch]$UseHomeTab,
        [switch]$UseSplash
    )
    if (-not $Root) { throw "لم يتم تحديد مجلد تثبيت Autodesk Fusion 360." }
    $py = Find-PythonExe -Root $Root
    if (-not $py) { throw "لم يتم العثور على Python المدمج داخل مجلد Fusion 360." }
    $argsList = @($ApplyScript, $Action, "--fusion-root", $Root)
    if ($Action -eq "install") { $argsList += @("--mode", $UseMode) }
    if ($OptionsXml) { $argsList += @("--options-xml", $OptionsXml) }
    if ($BackupBase) { $argsList += @("--backup-base", $BackupBase) }
    if ($PrefsJson -and $Action -eq "install") { $argsList += @("--prefs-json", $PrefsJson) }
    if ($UseRtl) { $argsList += "--rtl" }
    if ($UseForce) { $argsList += "--force" }
    if ($UseHomeTab) { $argsList += "--home-tab" }
    if ($UseSplash) { $argsList += "--splash" }
    if ($UpdateIfChanged) { $argsList += "--update-if-changed" }

    $prevPyPath = $env:PYTHONPATH
    $prevPyHome = $env:PYTHONHOME
    $prevPyUtf8 = $env:PYTHONUTF8
    $prevPyIo   = $env:PYTHONIOENCODING
    $env:PYTHONPATH = if (Test-Path (Join-Path $DataDir "terminology.py")) { $DataDir } else { $RepoRoot }
    Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue
    $env:PYTHONUTF8 = "1"
    $env:PYTHONIOENCODING = "utf-8"

    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = (& $py @argsList 2>&1 | ForEach-Object { $_.ToString() })
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEap
        if ($null -ne $prevPyPath) { $env:PYTHONPATH = $prevPyPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
        if ($null -ne $prevPyHome) { $env:PYTHONHOME = $prevPyHome }
        if ($null -ne $prevPyUtf8) { $env:PYTHONUTF8 = $prevPyUtf8 } else { Remove-Item Env:PYTHONUTF8 -ErrorAction SilentlyContinue }
        if ($null -ne $prevPyIo)   { $env:PYTHONIOENCODING = $prevPyIo } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue }
    }
    if ($code -ne 0) {
        throw ($out -join "`n")
    }
    return ($out -join "`n")
}

function Load-TerminologyCatalog {
    param([string]$Root)
    $catFile = Join-Path $DataDir "terminology_catalog.json"
    if (Test-Path $catFile) {
        return ([System.IO.File]::ReadAllText($catFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json).terms
    }
    $termPy = if (Test-Path (Join-Path $DataDir "terminology.py")) { Join-Path $DataDir "terminology.py" } else { Join-Path $RepoRoot "terminology.py" }
    $py = Find-PythonExe -Root $Root
    if ($py -and (Test-Path $termPy)) {
        $pyParent = Split-Path -Parent $termPy
        $prevPyPath = $env:PYTHONPATH
        $prevPyHome = $env:PYTHONHOME
        $env:PYTHONPATH = $pyParent
        Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue
        $tmpCat = [System.IO.Path]::GetTempFileName()
        $env:F360_CAT_OUT = $tmpCat
        try {
            & $py -c "import os; from pathlib import Path; import terminology; terminology.export_catalog_json(Path(os.environ['F360_CAT_OUT']))" | Out-Null
            if ($LASTEXITCODE -eq 0 -and (Test-Path $tmpCat)) {
                return ([System.IO.File]::ReadAllText($tmpCat, [System.Text.Encoding]::UTF8) | ConvertFrom-Json).terms
            }
        } finally {
            Remove-Item Env:F360_CAT_OUT -ErrorAction SilentlyContinue
            if ($null -ne $prevPyPath) { $env:PYTHONPATH = $prevPyPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
            if ($null -ne $prevPyHome) { $env:PYTHONHOME = $prevPyHome }
            Remove-Item $tmpCat -ErrorAction SilentlyContinue
        }
    }
    return @()
}

function Load-UserPrefs {
    if (-not (Test-Path $PrefsJson)) { return @{} }
    try {
        $raw = [System.IO.File]::ReadAllText($PrefsJson, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
        $ht = @{}
        foreach ($prop in $raw.PSObject.Properties) {
            $ht[$prop.Name] = [string]$prop.Value
        }
        return $ht
    } catch {
        return @{}
    }
}

function Save-UserPrefs {
    param([hashtable]$Prefs, [array]$Catalog)
    $dir = Split-Path -Parent $PrefsJson
    if ($dir -and -not (Test-Path $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    $clean = @{}
    foreach ($t in $Catalog) {
        $tid = $t.id
        if ($Prefs.ContainsKey($tid) -and $Prefs[$tid] -and ($Prefs[$tid] -ne $t.default)) {
            $clean[$tid] = $Prefs[$tid]
        }
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $jsonOut = if ($clean.Count -eq 0) { "{}" } else { ($clean | ConvertTo-Json -Depth 3) }
    $tmp = "$PrefsJson.tmp"
    [System.IO.File]::WriteAllText($tmp, $jsonOut, $utf8NoBom)
    Move-Item -Force $tmp $PrefsJson
}

if ($Silent) {
    $root = Find-FusionRoot -Override $FusionRoot
    if (-not $root) {
        Write-Error "Fusion 360 installation not found."
        exit 1
    }
    if ($Uninstall) {
        $res = Invoke-ApplyPack -Action "uninstall" -Root $root
    } else {
        $res = Invoke-ApplyPack -Action "install" -Root $root -UseMode $Mode -UseRtl:$Rtl -UseForce:$Force -UseHomeTab:$HomeTab -UseSplash:$Splash
    }
    Write-Output $res
    exit 0
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()
if ($VerifyUiEvents) {
    [System.Windows.Forms.Application]::SetUnhandledExceptionMode([System.Windows.Forms.UnhandledExceptionMode]::ThrowException)
}

$script:CurrentRoot = Find-FusionRoot -Override $FusionRoot
$script:Catalog = Load-TerminologyCatalog -Root $script:CurrentRoot
$script:UserPrefs = Load-UserPrefs

$bgDark = [System.Drawing.Color]::FromArgb(24, 26, 31)
$bgCard = [System.Drawing.Color]::FromArgb(32, 35, 42)
$bgRow  = [System.Drawing.Color]::FromArgb(38, 42, 50)
$bgRowMod = [System.Drawing.Color]::FromArgb(32, 52, 48)
$fgMain = [System.Drawing.Color]::FromArgb(240, 242, 245)
$fgSub  = [System.Drawing.Color]::FromArgb(170, 178, 190)
$accent = [System.Drawing.Color]::FromArgb(0, 120, 212)

$form = New-Object System.Windows.Forms.Form
$form.Text = "تعريب Autodesk Fusion 360"
$form.Size = New-Object System.Drawing.Size(690, 610)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.RightToLeft = [System.Windows.Forms.RightToLeft]::Yes
$form.RightToLeftLayout = $true
$form.BackColor = $bgDark
$form.ForeColor = $fgMain
$form.Font = New-Object System.Drawing.Font("Segoe UI", 10.5)

$titleLbl = New-Object System.Windows.Forms.Label
$titleLbl.Text = "حزمة اللغة العربية لبرنامج Autodesk Fusion 360"
$titleLbl.Font = New-Object System.Drawing.Font("Segoe UI", 13.5, [System.Drawing.FontStyle]::Bold)
$titleLbl.Location = New-Object System.Drawing.Point(20, 12)
$titleLbl.Size = New-Object System.Drawing.Size(635, 32)
$form.Controls.Add($titleLbl)

$tabs = New-Object System.Windows.Forms.TabControl
$tabs.Location = New-Object System.Drawing.Point(20, 50)
$tabs.Size = New-Object System.Drawing.Size(635, 510)
$tabs.Font = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($tabs)

# ======================== TAB 1: التثبيت والإعدادات ========================
$tabInstall = New-Object System.Windows.Forms.TabPage
$tabInstall.Text = "التثبيت والإعدادات"
$tabInstall.BackColor = $bgDark
$tabInstall.ForeColor = $fgMain
$tabInstall.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$tabs.TabPages.Add($tabInstall)

$lblPathTitle = New-Object System.Windows.Forms.Label
$lblPathTitle.Text = "مجلد برنامج Fusion 360:"
$lblPathTitle.Location = New-Object System.Drawing.Point(18, 14)
$lblPathTitle.Size = New-Object System.Drawing.Size(592, 22)
$tabInstall.Controls.Add($lblPathTitle)

$txtPath = New-Object System.Windows.Forms.TextBox
$txtPath.ReadOnly = $true
$txtPath.BackColor = $bgCard
$txtPath.ForeColor = $fgMain
$txtPath.BorderStyle = "FixedSingle"
$txtPath.RightToLeft = [System.Windows.Forms.RightToLeft]::No
$txtPath.Text = if ($script:CurrentRoot) { $script:CurrentRoot } else { "لم يتم العثور على مجلد Fusion 360 تلقائيًا — حدّده يدويًا" }
$txtPath.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$txtPath.Location = New-Object System.Drawing.Point(132, 40)
$txtPath.Size = New-Object System.Drawing.Size(478, 26)
$tabInstall.Controls.Add($txtPath)

$btnBrowse = New-Object System.Windows.Forms.Button
$btnBrowse.Text = "تحديد يدوي..."
$btnBrowse.BackColor = [System.Drawing.Color]::FromArgb(55, 60, 70)
$btnBrowse.ForeColor = $fgMain
$btnBrowse.FlatStyle = "Flat"
$btnBrowse.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$btnBrowse.Location = New-Object System.Drawing.Point(18, 39)
$btnBrowse.Size = New-Object System.Drawing.Size(104, 28)
$tabInstall.Controls.Add($btnBrowse)

$lblCurrentState = New-Object System.Windows.Forms.Label
$lblCurrentState.Location = New-Object System.Drawing.Point(18, 74)
$lblCurrentState.Size = New-Object System.Drawing.Size(592, 24)
$lblCurrentState.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$lblCurrentState.ForeColor = [System.Drawing.Color]::FromArgb(140, 205, 255)
$tabInstall.Controls.Add($lblCurrentState)

$grpMode = New-Object System.Windows.Forms.GroupBox
$grpMode.Text = "اختر نسخة التثبيت"
$grpMode.Font = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
$grpMode.ForeColor = $fgMain
$grpMode.Location = New-Object System.Drawing.Point(18, 108)
$grpMode.Size = New-Object System.Drawing.Size(592, 162)
$tabInstall.Controls.Add($grpMode)

$radStandard = New-Object System.Windows.Forms.RadioButton
$radStandard.Text = "النسخة الآمنة / المحدودة Safe (بدون تعديل DLL — متوافقة مع Smart App Control)"
$radStandard.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$radStandard.Location = New-Object System.Drawing.Point(16, 30)
$radStandard.Size = New-Object System.Drawing.Size(560, 26)
$radStandard.Checked = ($Mode -ne "pro")
$grpMode.Controls.Add($radStandard)

$lblStdNote = New-Object System.Windows.Forms.Label
$lblStdNote.Text = "الفرق الوحيد: تبقى بيئة التصنيع (Manufacture) بالإنجليزية؛ باقي القوائم معرّبة بالكامل."
$lblStdNote.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$lblStdNote.ForeColor = $fgSub
$lblStdNote.Location = New-Object System.Drawing.Point(34, 58)
$lblStdNote.Size = New-Object System.Drawing.Size(540, 22)
$grpMode.Controls.Add($lblStdNote)

$radPro = New-Object System.Windows.Forms.RadioButton
$radPro.Text = "النسخة الكاملة Complete (تعريب كامل يشمل التصنيع عبر NaNeuCAM10.dll — افتراضي)"
$radPro.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$radPro.Location = New-Object System.Drawing.Point(16, 90)
$radPro.Size = New-Object System.Drawing.Size(560, 26)
$radPro.Checked = ($Mode -eq "pro")
$grpMode.Controls.Add($radPro)

$script:SacEnforced = Test-SmartAppControlEnforced
$lblProNote = New-Object System.Windows.Forms.Label
if ($script:SacEnforced) {
    $lblProNote.Text = "تنبيه: Smart App Control مفعّل وقد يمنع NaNeuCAM10.dll المعدّل (يُفضّل الآمنة / المحدودة)."
    $lblProNote.ForeColor = [System.Drawing.Color]::FromArgb(255, 195, 110)
} else {
    $lblProNote.Text = "الفرق الوحيد عن الآمنة: تعريب بيئة التصنيع (Manufacture)؛ ViewCube والسحابة بالإنجليزية دائمًا."
    $lblProNote.ForeColor = [System.Drawing.Color]::FromArgb(140, 215, 175)
}
$lblProNote.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$lblProNote.Location = New-Object System.Drawing.Point(34, 118)
$lblProNote.Size = New-Object System.Drawing.Size(540, 24)
$grpMode.Controls.Add($lblProNote)

$chkRtl = New-Object System.Windows.Forms.CheckBox
$chkRtl.Text = "تفعيل عكس اتجاه النوافذ بالكامل (RTL) — تجريبي"
$chkRtl.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$chkRtl.Location = New-Object System.Drawing.Point(18, 280)
$chkRtl.Size = New-Object System.Drawing.Size(580, 22)
$chkRtl.Checked = $Rtl
$tabInstall.Controls.Add($chkRtl)

$chkHomeTab = New-Object System.Windows.Forms.CheckBox
$chkHomeTab.Text = "تعريب صفحة البداية المحلية (Home Tab) — اختياري"
$chkHomeTab.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$chkHomeTab.Location = New-Object System.Drawing.Point(18, 302)
$chkHomeTab.Size = New-Object System.Drawing.Size(580, 22)
$chkHomeTab.Checked = $true
$tabInstall.Controls.Add($chkHomeTab)

$chkSplash = New-Object System.Windows.Forms.CheckBox
$chkSplash.Text = "إضافة شعار عربي على شاشة الإقلاع (أوتوديسك فيوجن 360) — اختياري"
$chkSplash.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$chkSplash.Location = New-Object System.Drawing.Point(18, 324)
$chkSplash.Size = New-Object System.Drawing.Size(580, 22)
$chkSplash.Checked = $true
$tabInstall.Controls.Add($chkSplash)

$chkAutoUpdate = New-Object System.Windows.Forms.CheckBox
$chkAutoUpdate.Text = "إعادة تطبيق التعريب تلقائيًا عند تسجيل الدخول بعد تحديثات Fusion"
$chkAutoUpdate.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$chkAutoUpdate.Location = New-Object System.Drawing.Point(18, 346)
$chkAutoUpdate.Size = New-Object System.Drawing.Size(580, 22)
$chkAutoUpdate.Checked = $false
$tabInstall.Controls.Add($chkAutoUpdate)

$lblTermsSummary = New-Object System.Windows.Forms.Label
$lblTermsSummary.Location = New-Object System.Drawing.Point(18, 370)
$lblTermsSummary.Size = New-Object System.Drawing.Size(592, 18)
$lblTermsSummary.Font = New-Object System.Drawing.Font("Segoe UI", 8.5)
$lblTermsSummary.ForeColor = $fgSub
$tabInstall.Controls.Add($lblTermsSummary)

$statusLbl = New-Object System.Windows.Forms.Label
$statusLbl.Text = if ($script:CurrentRoot) { "الحالة: جاهز للتثبيت" } else { "تنبيه: يرجى تحديد مجلد Fusion 360 أولاً ثم المتابعة." }
$statusLbl.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$statusLbl.ForeColor = if ($script:CurrentRoot) { [System.Drawing.Color]::FromArgb(120, 200, 255) } else { [System.Drawing.Color]::FromArgb(255, 200, 110) }
$statusLbl.Location = New-Object System.Drawing.Point(18, 390)
$statusLbl.Size = New-Object System.Drawing.Size(592, 22)
$tabInstall.Controls.Add($statusLbl)

$btnInstall = New-Object System.Windows.Forms.Button
$btnInstall.Text = "تثبيت / تحديث التعريب"
$btnInstall.Font = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
$btnInstall.BackColor = $accent
$btnInstall.ForeColor = [System.Drawing.Color]::White
$btnInstall.FlatStyle = "Flat"
$btnInstall.Location = New-Object System.Drawing.Point(18, 414)
$btnInstall.Size = New-Object System.Drawing.Size(192, 42)
$tabInstall.Controls.Add($btnInstall)

$btnUninstall = New-Object System.Windows.Forms.Button
$btnUninstall.Text = "إزالة التعريب واستعادة الأصل"
$btnUninstall.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$btnUninstall.BackColor = [System.Drawing.Color]::FromArgb(55, 59, 68)
$btnUninstall.ForeColor = [System.Drawing.Color]::White
$btnUninstall.FlatStyle = "Flat"
$btnUninstall.Location = New-Object System.Drawing.Point(216, 414)
$btnUninstall.Size = New-Object System.Drawing.Size(182, 42)
$tabInstall.Controls.Add($btnUninstall)

$btnLaunchFusion = New-Object System.Windows.Forms.Button
$btnLaunchFusion.Text = "تشغيل Fusion"
$btnLaunchFusion.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$btnLaunchFusion.BackColor = [System.Drawing.Color]::FromArgb(35, 86, 75)
$btnLaunchFusion.ForeColor = [System.Drawing.Color]::White
$btnLaunchFusion.FlatStyle = "Flat"
$btnLaunchFusion.Location = New-Object System.Drawing.Point(404, 414)
$btnLaunchFusion.Size = New-Object System.Drawing.Size(96, 42)
$btnLaunchFusion.Enabled = [bool]$script:CurrentRoot
$tabInstall.Controls.Add($btnLaunchFusion)

$btnOpenBackup = New-Object System.Windows.Forms.Button
$btnOpenBackup.Text = "نسخ إحتياطية"
$btnOpenBackup.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$btnOpenBackup.BackColor = [System.Drawing.Color]::FromArgb(45, 49, 58)
$btnOpenBackup.ForeColor = $fgSub
$btnOpenBackup.FlatStyle = "Flat"
$btnOpenBackup.Location = New-Object System.Drawing.Point(506, 414)
$btnOpenBackup.Size = New-Object System.Drawing.Size(104, 42)
$tabInstall.Controls.Add($btnOpenBackup)

# ======================== TAB 2: المصطلحات الشائعة ========================
$tabTerms = New-Object System.Windows.Forms.TabPage
$tabTerms.Text = "المصطلحات الشائعة"
$tabTerms.BackColor = $bgDark
$tabTerms.ForeColor = $fgMain
$tabTerms.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$tabs.TabPages.Add($tabTerms)

$lblTermIntro = New-Object System.Windows.Forms.Label
$lblTermIntro.Text = "اختر المسمّى العربي الأنسب لأكثر مصطلحات Fusion 360 تكرارًا (يُحفظ ويُطبَّق عند التثبيت):"
$lblTermIntro.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$lblTermIntro.ForeColor = $fgSub
$lblTermIntro.Location = New-Object System.Drawing.Point(14, 10)
$lblTermIntro.Size = New-Object System.Drawing.Size(598, 24)
$tabTerms.Controls.Add($lblTermIntro)

$txtSearch = New-Object System.Windows.Forms.TextBox
$txtSearch.BackColor = $bgCard
$txtSearch.ForeColor = $fgMain
$txtSearch.BorderStyle = "FixedSingle"
$txtSearch.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$txtSearch.Location = New-Object System.Drawing.Point(420, 40)
$txtSearch.Size = New-Object System.Drawing.Size(192, 26)
$tabTerms.Controls.Add($txtSearch)

$lblSearchHint = New-Object System.Windows.Forms.Label
$lblSearchHint.Text = "بحث:"
$lblSearchHint.Location = New-Object System.Drawing.Point(382, 43)
$lblSearchHint.Size = New-Object System.Drawing.Size(36, 22)
$lblSearchHint.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$tabTerms.Controls.Add($lblSearchHint)

$cmbCat = New-Object System.Windows.Forms.ComboBox
$cmbCat.DropDownStyle = "DropDownList"
$cmbCat.BackColor = $bgCard
$cmbCat.ForeColor = $fgMain
$cmbCat.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$cmbCat.Location = New-Object System.Drawing.Point(188, 40)
$cmbCat.Size = New-Object System.Drawing.Size(185, 26)
[void]$cmbCat.Items.Add("الكل")
$catsAdded = New-Object System.Collections.Generic.HashSet[string]
foreach ($t in $script:Catalog) {
    if ($catsAdded.Add([string]$t.category)) {
        [void]$cmbCat.Items.Add([string]$t.category)
    }
}
$cmbCat.SelectedIndex = 0
$tabTerms.Controls.Add($cmbCat)

$btnPresetDefault = New-Object System.Windows.Forms.Button
$btnPresetDefault.Text = "عربي تقني (افتراضي)"
$btnPresetDefault.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$btnPresetDefault.BackColor = [System.Drawing.Color]::FromArgb(48, 53, 64)
$btnPresetDefault.ForeColor = $fgMain
$btnPresetDefault.FlatStyle = "Flat"
$btnPresetDefault.Location = New-Object System.Drawing.Point(14, 39)
$btnPresetDefault.Size = New-Object System.Drawing.Size(164, 28)
$tabTerms.Controls.Add($btnPresetDefault)

$btnPresetWorkshop = New-Object System.Windows.Forms.Button
$btnPresetWorkshop.Text = "نمط الورش الدارج (سكتش / فيلت / تولباث)"
$btnPresetWorkshop.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$btnPresetWorkshop.BackColor = [System.Drawing.Color]::FromArgb(35, 86, 75)
$btnPresetWorkshop.ForeColor = [System.Drawing.Color]::White
$btnPresetWorkshop.FlatStyle = "Flat"
$btnPresetWorkshop.Location = New-Object System.Drawing.Point(14, 72)
$btnPresetWorkshop.Size = New-Object System.Drawing.Size(248, 28)
$tabTerms.Controls.Add($btnPresetWorkshop)

$btnExportTerms = New-Object System.Windows.Forms.Button
$btnExportTerms.Text = "تصدير..."
$btnExportTerms.Font = New-Object System.Drawing.Font("Segoe UI", 8.5)
$btnExportTerms.BackColor = [System.Drawing.Color]::FromArgb(48, 53, 64)
$btnExportTerms.ForeColor = $fgMain
$btnExportTerms.FlatStyle = "Flat"
$btnExportTerms.Location = New-Object System.Drawing.Point(268, 72)
$btnExportTerms.Size = New-Object System.Drawing.Size(68, 28)
$tabTerms.Controls.Add($btnExportTerms)

$btnImportTerms = New-Object System.Windows.Forms.Button
$btnImportTerms.Text = "استيراد..."
$btnImportTerms.Font = New-Object System.Drawing.Font("Segoe UI", 8.5)
$btnImportTerms.BackColor = [System.Drawing.Color]::FromArgb(48, 53, 64)
$btnImportTerms.ForeColor = $fgMain
$btnImportTerms.FlatStyle = "Flat"
$btnImportTerms.Location = New-Object System.Drawing.Point(342, 72)
$btnImportTerms.Size = New-Object System.Drawing.Size(68, 28)
$tabTerms.Controls.Add($btnImportTerms)

$lblTermModCount = New-Object System.Windows.Forms.Label
$lblTermModCount.Location = New-Object System.Drawing.Point(416, 76)
$lblTermModCount.Size = New-Object System.Drawing.Size(196, 22)
$lblTermModCount.Font = New-Object System.Drawing.Font("Segoe UI", 9)
$lblTermModCount.ForeColor = [System.Drawing.Color]::FromArgb(140, 215, 175)
$tabTerms.Controls.Add($lblTermModCount)

$pnlTerms = New-Object System.Windows.Forms.Panel
$pnlTerms.AutoScroll = $true
$pnlTerms.BackColor = $bgCard
$pnlTerms.BorderStyle = "FixedSingle"
$pnlTerms.Location = New-Object System.Drawing.Point(14, 108)
$pnlTerms.Size = New-Object System.Drawing.Size(598, 345)
$tabTerms.Controls.Add($pnlTerms)

$script:TermRows = @()
$script:SuppressTermEvents = $false

function Update-TermSummary {
    $mod = 0
    foreach ($t in $script:Catalog) {
        $tid = $t.id
        if ($script:UserPrefs.ContainsKey($tid) -and ($script:UserPrefs[$tid] -ne $t.default)) {
            $mod++
        }
    }
    $lblTermModCount.Text = "عدد المصطلحات المخصّصة: $mod من $($script:Catalog.Count)"
    $lblTermsSummary.Text = if ($mod -gt 0) {
        "المصطلحات الشائعة: تم تخصيص $mod مصطلحًا من تبويب المصطلحات الشائعة."
    } else {
        "المصطلحات الشائعة: استخدام القاموس العربي التقني الافتراضي (يمكنك التخصيص من التبويب الثاني)."
    }
}

function Refresh-InstallStatus {
    if (-not $script:CurrentRoot) {
        $lblCurrentState.Text = "الحالة الحالية: بانتظار تحديد مجلد Fusion 360"
        return
    }
    try {
        $stJson = Invoke-ApplyPack -Action "status" -Root $script:CurrentRoot
        $st = $stJson | ConvertFrom-Json
        if ($st.installed -and $st.manifest) {
            $mMode = if ($st.manifest.mode -eq "pro") { "الكاملة (Complete + CAM DLL)" } else { "الآمنة / المحدودة (Safe بدون DLL)" }
            $cTerms = if ($null -ne $st.manifest.custom_terms_count) { $st.manifest.custom_terms_count } else { 0 }
            $lblCurrentState.Text = "التثبيت الحالي: مفعّل | النسخة: $mMode | مصطلحات مخصصة: $cTerms"
            $lblCurrentState.ForeColor = [System.Drawing.Color]::FromArgb(110, 230, 140)
        } else {
            $lblCurrentState.Text = "التثبيت الحالي: غير معرّب (النسخة الأصلية)"
            $lblCurrentState.ForeColor = [System.Drawing.Color]::FromArgb(165, 195, 225)
        }
    } catch {
        $lblCurrentState.Text = "التثبيت الحالي: تعذّر فحص الحالة"
    }
}

function Build-TermRows {
    $pnlTerms.SuspendLayout()
    foreach ($t in $script:Catalog) {
        $row = New-Object System.Windows.Forms.Panel
        $row.Size = New-Object System.Drawing.Size(566, 46)
        $row.BackColor = $bgRow
        $row.Margin = New-Object System.Windows.Forms.Padding(0)

        $lblEn = New-Object System.Windows.Forms.Label
        $lblEn.Text = "$($t.en)  ($($t.freq)×)"
        $lblEn.RightToLeft = [System.Windows.Forms.RightToLeft]::No
        $lblEn.TextAlign = [System.Drawing.ContentAlignment]::MiddleLeft
        $lblEn.Font = New-Object System.Drawing.Font("Segoe UI", 9.5, [System.Drawing.FontStyle]::Bold)
        $lblEn.ForeColor = $fgMain
        $lblEn.Location = New-Object System.Drawing.Point(344, 4)
        $lblEn.Size = New-Object System.Drawing.Size(212, 22)
        $row.Controls.Add($lblEn)

        $lblCat = New-Object System.Windows.Forms.Label
        $lblCat.Text = [string]$t.category
        $lblCat.Font = New-Object System.Drawing.Font("Segoe UI", 8)
        $lblCat.ForeColor = $fgSub
        $lblCat.Location = New-Object System.Drawing.Point(344, 26)
        $lblCat.Size = New-Object System.Drawing.Size(212, 16)
        $row.Controls.Add($lblCat)

        $cmb = New-Object System.Windows.Forms.ComboBox
        $cmb.DropDownStyle = "DropDownList"
        $cmb.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
        $cmb.BackColor = [System.Drawing.Color]::FromArgb(26, 29, 36)
        $cmb.ForeColor = $fgMain
        $cmb.Location = New-Object System.Drawing.Point(12, 10)
        $cmb.Size = New-Object System.Drawing.Size(320, 26)
        foreach ($opt in $t.options) { [void]$cmb.Items.Add([string]$opt) }

        $selVal = if ($script:UserPrefs.ContainsKey($t.id)) { $script:UserPrefs[$t.id] } else { [string]$t.default }
        $idx = $cmb.Items.IndexOf($selVal)
        $cmb.SelectedIndex = if ($idx -ge 0) { $idx } else { 0 }
        if ($selVal -ne $t.default) { $row.BackColor = $bgRowMod }

        $cmb.Tag = @{ Term = $t; Row = $row }
        $cmb.Add_SelectedIndexChanged({
            if ($script:SuppressTermEvents) { return }
            $meta = $this.Tag
            if (-not $meta) { return }
            $termRef = $meta.Term
            $rowRef = $meta.Row
            $chosen = [string]$this.SelectedItem
            if ($chosen -eq $termRef.default) {
                $script:UserPrefs.Remove($termRef.id)
                $rowRef.BackColor = $bgRow
            } else {
                $script:UserPrefs[$termRef.id] = $chosen
                $rowRef.BackColor = $bgRowMod
            }
            Save-UserPrefs -Prefs $script:UserPrefs -Catalog $script:Catalog
            Update-TermSummary
        })
        $row.Controls.Add($cmb)

        $pnlTerms.Controls.Add($row)
        $script:TermRows += [PSCustomObject]@{ Term = $t; Panel = $row; Combo = $cmb }
    }
    $pnlTerms.ResumeLayout()
}

function Filter-TermRows {
    $q = $txtSearch.Text.Trim().ToLowerInvariant()
    $cat = [string]$cmbCat.SelectedItem
    $pnlTerms.SuspendLayout()
    $pnlTerms.AutoScrollPosition = New-Object System.Drawing.Point(0, 0)
    $y = 6
    foreach ($item in $script:TermRows) {
        $t = $item.Term
        $matchCat = ($cat -eq "الكل") -or ($t.category -eq $cat)
        $matchSearch = (-not $q) -or ($t.en.ToLowerInvariant().Contains($q)) -or (($t.options -join " ").Contains($q))
        if ($matchCat -and $matchSearch) {
            $item.Panel.Visible = $true
            $item.Panel.Location = New-Object System.Drawing.Point(8, $y)
            $y += 50
        } else {
            $item.Panel.Visible = $false
        }
    }
    $pnlTerms.ResumeLayout()
}

Build-TermRows
Filter-TermRows
Update-TermSummary
Refresh-InstallStatus

$txtSearch.Add_TextChanged({ Filter-TermRows })
$cmbCat.Add_SelectedIndexChanged({ Filter-TermRows })

$btnPresetDefault.Add_Click({
    $script:SuppressTermEvents = $true
    try {
        $script:UserPrefs.Clear()
        foreach ($item in $script:TermRows) {
            $item.Combo.SelectedIndex = 0
            $item.Panel.BackColor = $bgRow
        }
        Save-UserPrefs -Prefs $script:UserPrefs -Catalog $script:Catalog
        Update-TermSummary
    } finally {
        $script:SuppressTermEvents = $false
    }
})

$btnExportTerms.Add_Click({
    Save-UserPrefs -Prefs $script:UserPrefs -Catalog $script:Catalog
    $sfd = New-Object System.Windows.Forms.SaveFileDialog
    $sfd.Filter = "JSON Files (*.json)|*.json"
    $sfd.FileName = "fusion360-arabic-terminology.json"
    if ($sfd.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        Copy-Item -Path $PrefsJson -Destination $sfd.FileName -Force
        [System.Windows.Forms.MessageBox]::Show("تم تصدير ملف المصطلحات بنجاح.", "تصدير") | Out-Null
    }
})

$btnImportTerms.Add_Click({
    $ofd = New-Object System.Windows.Forms.OpenFileDialog
    $ofd.Filter = "JSON Files (*.json)|*.json"
    if ($ofd.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        try {
            $raw = [System.IO.File]::ReadAllText($ofd.FileName, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
            $script:SuppressTermEvents = $true
            $script:UserPrefs.Clear()
            foreach ($p in $raw.PSObject.Properties) {
                $script:UserPrefs[$p.Name] = [string]$p.Value
            }
            foreach ($item in $script:TermRows) {
                $tid = $item.Term.id
                $val = if ($script:UserPrefs.ContainsKey($tid)) { $script:UserPrefs[$tid] } else { [string]$item.Term.default }
                $idx = $item.Combo.Items.IndexOf($val)
                $item.Combo.SelectedIndex = if ($idx -ge 0) { $idx } else { 0 }
                $item.Panel.BackColor = if ($val -ne $item.Term.default) { $bgRowMod } else { $bgRow }
            }
            Save-UserPrefs -Prefs $script:UserPrefs -Catalog $script:Catalog
            Update-TermSummary
            [System.Windows.Forms.MessageBox]::Show("تم استيراد ملف المصطلحات بنجاح.", "استيراد") | Out-Null
        } catch {
            [System.Windows.Forms.MessageBox]::Show("تعذر قراءة ملف JSON المختار.", "خطأ") | Out-Null
        } finally {
            $script:SuppressTermEvents = $false
        }
    }
})

$btnPresetWorkshop.Add_Click({
    $script:SuppressTermEvents = $true
    try {
        foreach ($item in $script:TermRows) {
            $t = $item.Term
            $w = [string]$t.workshop
            $idx = $item.Combo.Items.IndexOf($w)
            if ($idx -ge 0) { $item.Combo.SelectedIndex = $idx }
            if ($w -ne $t.default) {
                $script:UserPrefs[$t.id] = $w
                $item.Panel.BackColor = $bgRowMod
            } else {
                $script:UserPrefs.Remove($t.id)
                $item.Panel.BackColor = $bgRow
            }
        }
        Save-UserPrefs -Prefs $script:UserPrefs -Catalog $script:Catalog
        Update-TermSummary
    } finally {
        $script:SuppressTermEvents = $false
    }
})

$btnBrowse.Add_Click({
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = "اختر مجلد إصدار Fusion 360 (يحتوي على Fusion360.exe ومجلد StringTable)"
    if ($script:CurrentRoot -and (Test-Path $script:CurrentRoot)) { $dlg.SelectedPath = $script:CurrentRoot }
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        if (Test-ValidFusionRoot $dlg.SelectedPath) {
            $script:CurrentRoot = $dlg.SelectedPath
            $txtPath.Text = $script:CurrentRoot
            $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(120, 200, 255)
            $statusLbl.Text = "الحالة: جاهز للتثبيت"
            Refresh-InstallStatus
        } else {
            [System.Windows.Forms.MessageBox]::Show(
                "المجلد المختار لا يحتوي على ملفات Fusion 360 (Fusion360.exe ومجلد StringTable).",
                "مسار غير صالح",
                [System.Windows.Forms.MessageBoxButtons]::OK,
                [System.Windows.Forms.MessageBoxIcon]::Warning
            ) | Out-Null
        }
    }
})

$btnLaunchFusion.Add_Click({
    if ($script:CurrentRoot) {
        $exe = Join-Path $script:CurrentRoot "Fusion360.exe"
        if (Test-Path $exe) { Start-Process $exe }
    }
})

$btnOpenBackup.Add_Click({
    $bk = if ($BackupBase) { $BackupBase } else { Join-Path $env:LOCALAPPDATA "Fusion360-Arabic\backups" }
    if (-not (Test-Path $bk)) { New-Item -ItemType Directory -Force -Path $bk | Out-Null }
    Start-Process explorer.exe $bk
})

function Sync-AutoUpdateTask {
    param([bool]$Enable, [string]$SelectedMode, [bool]$UseRtl, [bool]$UseHome, [bool]$UseSplash = $false)
    $taskName = "Fusion360-Arabic-AutoUpdate"
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        if (-not $Enable) {
            & schtasks.exe /Query /TN $taskName >$null 2>$null
            if ($LASTEXITCODE -eq 0) {
                & schtasks.exe /Delete /TN $taskName /F >$null 2>$null
            }
            return $true
        }
        $extra = @("-Silent", "-UpdateIfChanged", "-Mode", $SelectedMode)
        if ($UseRtl) { $extra += "-Rtl" }
        if ($UseHome) { $extra += "-HomeTab" }
        if ($UseSplash) { $extra += "-Splash" }
        $psExe = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
        if (-not (Test-Path $psExe)) { $psExe = "powershell.exe" }
        $cmd = "`"$psExe`" -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`" " + ($extra -join " ")
        & schtasks.exe /Create /TN $taskName /SC ONLOGON /F /TR $cmd >$null 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

function Check-RunningFusion {
    $procNames = @("Fusion360","AcCoreConsole","QtWebEngineProcess","AdCefWebBrowser","FusionLauncher","Streamer")
    $running = Get-Process -Name $procNames -ErrorAction SilentlyContinue
    if ($running) {
        $hasStreamer = $running | Where-Object { $_.ProcessName -eq "Streamer" }
        $msg = if ($hasStreamer) {
            "برنامج Fusion 360 أو مثبّت التحديثات (Streamer) قيد التشغيل حاليًا. يُفضّل إغلاقهما قبل التعديل. هل تريد إغلاقهما الآن؟"
        } else {
            "برنامج Fusion 360 قيد التشغيل حاليًا. يُفضَّل إغلاقه قبل التعديل لتجنب قفل الملفات. هل تريد إغلاقه الآن؟"
        }
        $ans = [System.Windows.Forms.MessageBox]::Show(
            $msg,
            "Fusion 360 قيد التشغيل",
            [System.Windows.Forms.MessageBoxButtons]::YesNo,
            [System.Windows.Forms.MessageBoxIcon]::Warning,
            [System.Windows.Forms.MessageBoxDefaultButton]::Button1,
            [System.Windows.Forms.MessageBoxOptions]::RightAlign -bor [System.Windows.Forms.MessageBoxOptions]::RtlReading
        )
        if ($ans -eq [System.Windows.Forms.DialogResult]::Yes) {
            $running | Stop-Process -Force -ErrorAction SilentlyContinue
            for ($i = 0; $i -lt 10; $i++) {
                Start-Sleep -Milliseconds 500
                if (-not (Get-Process -Name $procNames -ErrorAction SilentlyContinue)) { break }
            }
            return $true
        }
        return $false
    }
    return $true
}

$btnInstall.Add_Click({
    if (-not $script:CurrentRoot) {
        [System.Windows.Forms.MessageBox]::Show("يرجى تحديد مجلد Fusion 360 أولاً.", "تنبيه") | Out-Null
        return
    }
    $selectedMode = if ($radPro.Checked) { "pro" } else { "standard" }
    if ($selectedMode -eq "pro" -and $script:SacEnforced) {
        $sacAsk = [System.Windows.Forms.MessageBox]::Show(
            "ميزة Smart App Control مفعّلة في Windows 11 على جهازك وقد تمنع تحميل NaNeuCAM10.dll بعد تعديله.`nيُنصح باختيار النسخة الآمنة / المحدودة (Safe). هل تريد المتابعة بالنسخة الكاملة على أي حال؟",
            "تحذير Smart App Control",
            [System.Windows.Forms.MessageBoxButtons]::YesNo,
            [System.Windows.Forms.MessageBoxIcon]::Warning,
            [System.Windows.Forms.MessageBoxDefaultButton]::Button2,
            [System.Windows.Forms.MessageBoxOptions]::RightAlign -bor [System.Windows.Forms.MessageBoxOptions]::RtlReading
        )
        if ($sacAsk -ne [System.Windows.Forms.DialogResult]::Yes) { return }
    }
    if (-not (Check-RunningFusion)) { return }
    Save-UserPrefs -Prefs $script:UserPrefs -Catalog $script:Catalog
    $btnInstall.Enabled = $false
    $btnUninstall.Enabled = $false
    $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(120, 200, 255)
    $statusLbl.Text = "جارٍ تطبيق حزمة اللغة العربية والمصطلحات المختارة..."
    $form.Refresh()
    $useHome = $chkHomeTab.Checked
    $useSplash = $chkSplash.Checked
    try {
        try {
            $jsonOut = Invoke-ApplyPack -Action "install" -Root $script:CurrentRoot -UseMode $selectedMode -UseRtl:$chkRtl.Checked -UseHomeTab:$useHome -UseSplash:$useSplash
        } catch {
            $errMsg = $_.Exception.Message
            if ($errMsg -match "BACKUP_CORRUPT") {
                $ask = [System.Windows.Forms.MessageBox]::Show(
                    "ملف النسخ الاحتياطي أو السجل تالف أو غير مكتمل. هل تريد فرض إعادة التثبيت؟",
                    "تأكيد التثبيت الإجباري",
                    [System.Windows.Forms.MessageBoxButtons]::YesNo,
                    [System.Windows.Forms.MessageBoxIcon]::Warning,
                    [System.Windows.Forms.MessageBoxDefaultButton]::Button2,
                    [System.Windows.Forms.MessageBoxOptions]::RightAlign -bor [System.Windows.Forms.MessageBoxOptions]::RtlReading
                )
                if ($ask -eq [System.Windows.Forms.DialogResult]::Yes) {
                    $jsonOut = Invoke-ApplyPack -Action "install" -Root $script:CurrentRoot -UseMode $selectedMode -UseRtl:$chkRtl.Checked -UseHomeTab:$useHome -UseSplash:$useSplash -UseForce
                } else {
                    $statusLbl.Text = "تم إلغاء العملية."
                    return
                }
            } elseif ($errMsg -match "FILE_LOCKED") {
                throw "بعض ملفات Fusion 360 قيد الاستخدام حاليًا. أغلق البرنامج بالكامل وأعد المحاولة."
            } elseif ($errMsg -match "WRITE_PERMISSION_DENIED|LOW_DISK_SPACE") {
                throw $errMsg
            } else {
                throw
            }
        }
        [void](Sync-AutoUpdateTask -Enable:$chkAutoUpdate.Checked -SelectedMode $selectedMode -UseRtl:$chkRtl.Checked -UseHome:$useHome -UseSplash:$useSplash)
        $resObj = $null
        try { $resObj = ($jsonOut -split "`n" | Where-Object { $_ -match '^\s*\{' } | Select-Object -Last 1) | ConvertFrom-Json } catch {}
        $covText = if ($resObj -and $resObj.counts) {
            " (XML: $($resObj.counts.xml_labels) | CAM: $($resObj.counts.cam_messages) | Qt: $($resObj.counts.qm_entries) | Home: $($resObj.counts.home_tab))"
        } else { "" }
        $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(110, 230, 140)
        $statusLbl.Text = "تم التثبيت بنجاح!$covText"
        $btnLaunchFusion.Enabled = [bool]$script:CurrentRoot
        Refresh-InstallStatus
    } catch {
        $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(255, 120, 120)
        $statusLbl.Text = "حدث خطأ: " + $_.Exception.Message
    } finally {
        $btnInstall.Enabled = $true
        $btnUninstall.Enabled = $true
    }
})

$btnUninstall.Add_Click({
    if (-not $script:CurrentRoot) {
        [System.Windows.Forms.MessageBox]::Show("يرجى تحديد مجلد Fusion 360 أولاً.", "تنبيه") | Out-Null
        return
    }
    if (-not (Check-RunningFusion)) { return }
    $btnInstall.Enabled = $false
    $btnUninstall.Enabled = $false
    $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(120, 200, 255)
    $statusLbl.Text = "جارٍ استعادة الملفات الأصلية..."
    $form.Refresh()
    try {
        $jsonOut = Invoke-ApplyPack -Action "uninstall" -Root $script:CurrentRoot
        [void](Sync-AutoUpdateTask -Enable:$false -SelectedMode "standard" -UseRtl:$false -UseHome:$false -UseSplash:$false)
        $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(110, 230, 140)
        $statusLbl.Text = "تمت استعادة الإعدادات والملفات الأصلية بنجاح."
        Refresh-InstallStatus
    } catch {
        $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(255, 120, 120)
        $statusLbl.Text = "حدث خطأ: " + $_.Exception.Message
    } finally {
        $btnInstall.Enabled = $true
        $btnUninstall.Enabled = $true
    }
})

if ($VerifyUiEvents) {
    $form.StartPosition = "Manual"
    $form.Location = New-Object System.Drawing.Point(-32000, -32000)
    $form.ShowInTaskbar = $false
    $form.Show()
    [System.Windows.Forms.Application]::DoEvents()
    $renderRow = $script:TermRows | Where-Object { $_.Term.id -eq "render" } | Select-Object -First 1
    if (-not $renderRow) { throw "Missing render row in TermRows" }
    $renderRow.Combo.SelectedIndex = 2
    [System.Windows.Forms.Application]::DoEvents()
    if (-not (Test-Path $PrefsJson)) { throw "PrefsJson not saved after ComboBox change" }
    $saved = [System.IO.File]::ReadAllText($PrefsJson, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    if (-not $saved.render) { throw "render key missing in saved PrefsJson" }
    $btnPresetWorkshop.PerformClick()
    [System.Windows.Forms.Application]::DoEvents()
    $btnPresetDefault.PerformClick()
    [System.Windows.Forms.Application]::DoEvents()
    Sync-AutoUpdateTask -Enable:$false -SelectedMode "standard" -UseRtl:$false -UseHome:$false
    $form.Close()
    exit 0
}

if ($PreviewPng) {
    if ($PreviewTab -ge 0 -and $PreviewTab -lt $tabs.TabPages.Count) {
        $tabs.SelectedIndex = $PreviewTab
    }
    $form.StartPosition = "Manual"
    $form.Location = New-Object System.Drawing.Point(-32000, -32000)
    $form.ShowInTaskbar = $false
    $form.Show()
    [System.Windows.Forms.Application]::DoEvents()
    $bmp = New-Object System.Drawing.Bitmap($form.Width, $form.Height)
    $form.DrawToBitmap($bmp, (New-Object System.Drawing.Rectangle(0, 0, $form.Width, $form.Height)))
    $bmp.Save($PreviewPng, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    $form.Close()
    exit 0
}

if ($Uninstall) {
    $form.Add_Shown({ $btnUninstall.PerformClick() })
}

[void]$form.ShowDialog()
