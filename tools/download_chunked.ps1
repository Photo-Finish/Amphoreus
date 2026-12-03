# Chunked parallel download. The egress here is throttled per connection (~60 KB/s), but
# four connections reached ~285 KB/s aggregate, so a large file is fetched in ranges.
#
#   powershell -ExecutionPolicy Bypass -File tools\download_chunked.ps1 `
#       -Url <url> -Out <path> [-Chunks 8] [-Length <bytes>] [-MaxMinutes 240]
#
# Pass -Length when the host hides content-length behind a redirect (GitHub does for
# release assets). Resume is at chunk level: complete part files are kept.
param(
    [Parameter(Mandatory = $true)][string]$Url,
    [Parameter(Mandatory = $true)][string]$Out,
    [int]$Chunks = 8,
    [long]$Length = 0,
    [int]$MaxMinutes = 240
)
$ErrorActionPreference = 'Stop'
$dir = Split-Path -Parent $Out
if (-not $dir) { $dir = '.' }
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$parts = Join-Path $dir ('.parts_' + [IO.Path]::GetFileName($Out))
New-Item -ItemType Directory -Force -Path $parts | Out-Null

$len = $Length
if ($len -le 0) {
    $head = & curl.exe -sIL --max-time 60 $Url
    $m = $head | Select-String -Pattern 'content-length:\s*(\d+)' -AllMatches
    if ($m) { $len = [long]($m[-1].Matches[-1].Groups[1].Value) }
}
if ($len -le 0) { throw "could not read content-length; pass -Length" }
$chunk = [math]::Ceiling($len / $Chunks)
Write-Host ("downloading {0:N0} MB in {1} chunks of {2:N0} MB" -f ($len/1MB), $Chunks, ($chunk/1MB))

$deadline = (Get-Date).AddMinutes($MaxMinutes)
$jobs = @()
for ($i = 0; $i -lt $Chunks; $i++) {
    $start = [long]$i * $chunk
    if ($start -ge $len) { break }
    $end = [math]::Min($start + $chunk - 1, $len - 1)
    $want = $end - $start + 1
    $part = Join-Path $parts ("part{0:D3}.bin" -f $i)
    if ((Test-Path $part) -and ((Get-Item $part).Length -eq $want)) { continue }
    $jobs += Start-Job -ScriptBlock {
        param($u, $s, $e, $p, $deadline)
        while ((Get-Date) -lt $deadline) {
            & curl.exe -L -s -r "$s-$e" --max-time 3600 -o $p $u 2>$null | Out-Null
            if ((Test-Path $p) -and ((Get-Item $p).Length -eq ($e - $s + 1))) { return $true }
            Start-Sleep -Seconds 15
        }
        return $false
    } -ArgumentList $Url, $start, $end, $part, $deadline
}
if ($jobs.Count -gt 0) {
    $results = $jobs | Wait-Job | Receive-Job
    $jobs | Remove-Job -Force -ErrorAction SilentlyContinue
    if ($results -contains $false) { throw "some chunks did not finish" }
}

$ordered = Get-ChildItem $parts -Filter 'part*.bin' | Sort-Object Name
$outStream = [IO.File]::Create($Out)
try {
    foreach ($p in $ordered) {
        $in = [IO.File]::OpenRead($p.FullName)
        try { $in.CopyTo($outStream) } finally { $in.Dispose() }
    }
} finally { $outStream.Dispose() }

$got = (Get-Item $Out).Length
if ($got -ne $len) { throw "size mismatch: got $got want $len" }
Remove-Item $parts -Recurse -Force -ErrorAction SilentlyContinue
Write-Host ("OK {0} ({1:N0} MB)" -f $Out, ($got/1MB))
