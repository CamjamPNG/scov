param(
    [ValidateSet('install','probe','stats')] [string]$Task,
    [ValidateSet('graphics','media','engine','core','all')] [string]$Shard
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
if ($Task -eq 'install') {
    $name = 'sccache-v0.22.0-x86_64-pc-windows-msvc'
    $archive = Join-Path $env:RUNNER_TEMP 'sccache.zip'
    Invoke-WebRequest "https://github.com/mozilla/sccache/releases/download/v0.22.0/$name.zip" -OutFile $archive
    if ((Get-FileHash $archive).Hash -ne '4a66f4175d9492f1b8912113713a4656521f90b9b3cd0189e2ce0f5ccd16ce7d') {
        throw 'sccache digest mismatch'
    }
    Expand-Archive $archive -DestinationPath $env:RUNNER_TEMP
    $bin = Join-Path $env:RUNNER_TEMP $name
    & "$bin\sccache.exe" --version
    $bin >> $env:GITHUB_PATH
    return
}

if ($Task -eq 'probe') {
    $targets = if ($Shard -eq 'all') { 'graphics','media','engine','core' } else { $Shard }
    $work = New-Item -ItemType Directory -Path D:\scov-probe
    Push-Location $work
    try {
        foreach ($part in $targets) {
            "int scov_$part() { return $($part.Length); }" | Set-Content "$part.cpp" -Encoding ascii
            sccache clang-cl.exe /nologo /c "$part.cpp" "/Fo$part.obj"
            if (!(Test-Path "$part.obj")) { throw "Missing $part.obj" }
        }
        if ($Shard -eq 'all') {
            # Link and run code from all four workers without CRT dependencies.
            $decl = ($targets | ForEach-Object { "int scov_$_();" }) -join ' '
            $sum = ($targets | ForEach-Object { "scov_$_()" }) -join '+'
            "$decl extern `"C`" int entry(){return ($sum)==23 ? 0 : 1;}" | Set-Content main.cpp -Encoding ascii
            clang-cl.exe /nologo /c main.cpp
            lld-link.exe /nodefaultlib /entry:entry /subsystem:console /out:probe.exe main.obj graphics.obj media.obj engine.obj core.obj
            .\probe.exe
        }
    } finally { Pop-Location }
}
sccache --show-stats
$stats = (sccache --show-stats --stats-format=json | ConvertFrom-Json).stats
$hits = ($stats.cache_hits.counts.PSObject.Properties.Value | Measure-Object -Sum).Sum
$writes = $stats.cache_writes
sccache --stop-server
"Compiler cache ($Shard) hits=$hits writes=$writes" >> $env:GITHUB_STEP_SUMMARY
if ($Task -eq 'probe' -and $Shard -eq 'all' -and $hits -ne 4) { throw 'Expected four cross-runner hits' }
if ($Shard -ne 'all') {
    if (!$writes) { throw 'No cacheable output was produced' }
    $bytes = (Get-ChildItem $env:SCCACHE_DIR -File -Recurse -Force | Measure-Object Length -Sum).Sum
    $limit = if ($Task -eq 'probe') { 8MB } else { 1GB }
    if (!$bytes -or $bytes -gt $limit) { throw "Unexpected worker cache size $bytes" }
}
