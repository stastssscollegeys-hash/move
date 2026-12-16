# archive_to_gdrive.ps1
# Move work folders that have not been touched for N days from C: to Google Drive (G:),
# sorted into category folders. Copy -> verify every file (path + size) -> delete source.
# Settings: archive_to_gdrive.json (same folder). Japanese strings live in the JSON only.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\archive_to_gdrive.ps1 -DryRun
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\archive_to_gdrive.ps1
#   options: -MaxGB 3  (cap per run)   -MinAgeDays 14
param(
    [switch]$DryRun,
    [double]$MaxGB = -1,
    [int]$MinAgeDays = -1
)
$ErrorActionPreference = 'Stop'
$cfgPath = Join-Path $PSScriptRoot 'archive_to_gdrive.json'
$cfg = Get-Content -Raw -Encoding UTF8 $cfgPath | ConvertFrom-Json
if ($MaxGB -lt 0) { $MaxGB = [double]$cfg.max_gb_per_run }
if ($MinAgeDays -lt 0) { $MinAgeDays = [int]$cfg.min_age_days }
$skip = @($cfg.skip_dirs_in_copy)
$cutoff = (Get-Date).AddDays(-$MinAgeDays)

$localLogDir = Join-Path $env:LOCALAPPDATA 'archive_to_gdrive'
New-Item -ItemType Directory -Force $localLogDir | Out-Null
$localLog = Join-Path $localLogDir 'run.log'
function Write-Log([string]$msg) {
    $line = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    Write-Output $line
    if (-not $DryRun) { Add-Content -Path $localLog -Value $line -Encoding UTF8 }
}

if (-not (Test-Path $cfg.dest_root)) {
    $drv = Split-Path -Qualifier $cfg.dest_root
    if (-not (Test-Path $drv)) { Write-Log "STOP: Google Drive ($drv) is not mounted"; exit 1 }
    if (-not $DryRun) { New-Item -ItemType Directory -Force $cfg.dest_root | Out-Null }
}

# list files without descending into skipped dirs (node_modules etc.)
function Get-Files([string]$dir) {
    $out = New-Object System.Collections.Generic.List[System.IO.FileInfo]
    $stack = New-Object System.Collections.Generic.Stack[string]
    $stack.Push($dir)
    while ($stack.Count -gt 0) {
        $d = $stack.Pop()
        foreach ($e in (Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue)) {
            if ($e.PSIsContainer) {
                if ($skip -notcontains $e.Name) { $stack.Push($e.FullName) }
            } else { $out.Add($e) }
        }
    }
    return ,$out
}

function Get-Dest($src, $name, $files) {
    $c = $cfg.categories
    if ($src.mode -eq 'keiba_report') {
        if ($name -match '^(\d{4})(\d{2})\d{2}') {
            return Join-Path $cfg.dest_root (Join-Path $c.keiba (Join-Path $src.keiba_sub (Join-Path ("{0}-{1}" -f $Matches[1], $Matches[2]) $name)))
        }
        return Join-Path $cfg.dest_root (Join-Path $c.keiba (Join-Path $src.keiba_sub (Join-Path $cfg.misc_sub $name)))
    }
    if ($name -like 'ebook-listings-*') {
        $book = $name.Substring('ebook-listings-'.Length)
        return Join-Path $cfg.dest_root (Join-Path $c.book (Join-Path $book $cfg.listings_subfolder))
    }
    $ov = $null
    if ($src.overrides) { $ov = $src.overrides.$name }
    $key = $null
    if ($ov) { $key = $ov }
    elseif ($src.keiba_pattern -and $name -match $src.keiba_pattern) {
        return Join-Path $cfg.dest_root (Join-Path $c.keiba (Join-Path $src.keiba_sub $name))
    }
    elseif ($files | Where-Object { $_.Extension -eq '.docx' } | Select-Object -First 1) { $key = 'book' }
    elseif ($files | Where-Object { $_.Extension -in '.mp4', '.mp3', '.wav', '.mov' -or $_.Name -eq 'package.json' } | Select-Object -First 1) { $key = 'video' }
    else { $key = 'other' }
    return Join-Path $cfg.dest_root (Join-Path $c.$key $name)
}

function Add-Record($srcDir, $dest, $n, $mb, $newest) {
    $csv = Join-Path $cfg.dest_root $cfg.log_csv_name
    if (-not (Test-Path $csv)) { Set-Content -Path $csv -Value $cfg.log_header -Encoding UTF8 }
    $row = '{0},"{1}","{2}",{3},{4},{5}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm'), $srcDir, $dest, $n, $mb, $newest.ToString('yyyy-MM-dd')
    Add-Content -Path $csv -Value $row -Encoding UTF8
}

$capBytes = $MaxGB * 1GB
$moved = 0L; $count = 0; $plan = 0L
Write-Log ("start  DryRun={0}  MaxGB={1}  MinAgeDays={2}" -f $DryRun.IsPresent, $MaxGB, $MinAgeDays)

foreach ($src in $cfg.sources) {
    if (-not (Test-Path -LiteralPath $src.path)) { Write-Log "skip source (missing): $($src.path)"; continue }
    $keep = @($src.keep)
    $dirs = Get-ChildItem -LiteralPath $src.path -Directory -Force | Sort-Object LastWriteTime
    foreach ($d in $dirs) {
        if ($keep -contains $d.Name) { continue }
        if ($src.move_pattern -and $d.Name -notmatch $src.move_pattern) { continue }
        $files = Get-Files $d.FullName
        if ($files.Count -eq 0) { $newest = $d.LastWriteTime } else { $newest = ($files | Measure-Object LastWriteTime -Maximum).Maximum }
        if ($newest -gt $cutoff) { continue }
        $bytes = [long](($files | Measure-Object Length -Sum).Sum)
        $mb = [math]::Round($bytes / 1MB)
        $dest = Get-Dest $src $d.Name $files

        if ($DryRun) {
            $plan += $bytes
            Write-Output ("PLAN {0,7}MB  {1}  {2}`n       -> {3}" -f $mb, $newest.ToString('yyyy-MM-dd'), $d.FullName, $dest)
            continue
        }
        if ($moved + $bytes -gt $capBytes -and $count -gt 0) { Write-Log "cap reached ($MaxGB GB) - rest next run"; break }
        # Drive streams through a local cache on C:, so keep room for it
        $cFree = (Get-PSDrive C).Free
        if ($cFree - $bytes -lt [double]$cfg.min_c_free_gb_after * 1GB) {
            Write-Log ("skip (C: free {0:N1}GB too low for {1}MB): {2}" -f ($cFree / 1GB), $mb, $d.FullName); continue
        }

        New-Item -ItemType Directory -Force $dest | Out-Null
        $rcArgs = @($d.FullName, $dest, '/E', '/COPY:DT', '/DCOPY:T', '/R:2', '/W:5', '/NP', '/NFL', '/NDL', '/NJH', '/NJS', '/XD') + $skip
        & robocopy @rcArgs | Out-Null
        $rc = $LASTEXITCODE
        if ($rc -ge 8) { Write-Log "ERROR robocopy=$rc, source kept: $($d.FullName)"; continue }

        # verify: every source file exists at dest with the same size
        $bad = 0
        foreach ($f in $files) {
            $rel = $f.FullName.Substring($d.FullName.Length).TrimStart('\')
            $t = Join-Path $dest $rel
            if (-not (Test-Path -LiteralPath $t)) { $bad++; continue }
            if ((Get-Item -LiteralPath $t -Force).Length -ne $f.Length) { $bad++ }
        }
        if ($bad -gt 0) { Write-Log "ERROR verify failed ($bad files), source kept: $($d.FullName)"; continue }

        Remove-Item -LiteralPath $d.FullName -Recurse -Force
        Add-Record $d.FullName $dest $files.Count $mb $newest
        $moved += $bytes; $count++
        Write-Log ("moved {0,6}MB  {1} -> {2}" -f $mb, $d.FullName, $dest)
    }
}
if ($DryRun) { Write-Output ("TOTAL planned: {0:N2} GB" -f ($plan / 1GB)) }
else { Write-Log ("done: {0} folders, {1:N2} GB" -f $count, ($moved / 1GB)) }
