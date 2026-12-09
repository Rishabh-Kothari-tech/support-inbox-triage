# Join the chapter recordings into video/main.mp4 and print the chapter start times for the README.
#
# 1. Put each member's recording in video/raw/, named so they sort in chapter order:
#      video/raw/ch1_problem.mp4, ch2_data_split.mp4, ch3_baseline.mp4, ch4_neural.mp4,
#      ch5_field_samples.mp4, ch6_terms_and_next.mp4   (.mov, .mkv and .webm also work)
#    video/raw/ is in .gitignore: only video/main.mp4 is committed.
# 2. From the repository root, in PowerShell:
#      powershell -ExecutionPolicy Bypass -File video/join_and_compress.ps1
# 3. Copy the printed chapter table into the README's Videos section.
#
# Needs ffmpeg and ffprobe on PATH (winget install Gyan.FFmpeg). Each clip is first re-encoded to the
# same size, frame rate and audio format, so clips from different phones or laptops join cleanly.
# Target: 8 to 10 minutes and below 50 MiB. If the file is larger, run again with -Crf 30 or 32.

param(
    [int]$Crf = 28,
    [string]$RawDir = "video/raw",
    [string]$Out = "video/main.mp4"
)
$ErrorActionPreference = "Stop"

foreach ($tool in "ffmpeg", "ffprobe") {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        throw "$tool is not on PATH. Install it with: winget install Gyan.FFmpeg, then open a new terminal."
    }
}

$clips = Get-ChildItem $RawDir -File | Where-Object { $_.Extension -in ".mp4", ".mov", ".mkv", ".webm" } | Sort-Object Name
if ($clips.Count -eq 0) { throw "No clips found in $RawDir." }

$work = Join-Path $RawDir "_normalised"
New-Item -ItemType Directory -Force $work | Out-Null
$list = Join-Path $work "list.txt"
Remove-Item $list -ErrorAction SilentlyContinue

$start = 0.0
$rows = @()
$n = 0
foreach ($clip in $clips) {
    $n++
    $norm = Join-Path $work ("{0:D2}.mp4" -f $n)
    # Same size (720p), frame rate (30), pixel format and audio (AAC 96k, 48 kHz stereo) for every clip.
    # A clip with no audio track gets a silent one, so the concat step never fails.
    $hasAudio = (& ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 $clip.FullName)
    if ($hasAudio) {
        & ffmpeg -y -loglevel error -i $clip.FullName -vf "scale=-2:720,fps=30,format=yuv420p" `
            -c:v libx264 -crf $Crf -preset slow -c:a aac -b:a 96k -ar 48000 -ac 2 $norm
    } else {
        & ffmpeg -y -loglevel error -i $clip.FullName -f lavfi -i anullsrc=r=48000:cl=stereo -shortest `
            -vf "scale=-2:720,fps=30,format=yuv420p" -c:v libx264 -crf $Crf -preset slow -c:a aac -b:a 96k $norm
    }
    $dur = [double](& ffprobe -v error -show_entries format=duration -of csv=p=0 $norm)
    $rows += [pscustomobject]@{ Chapter = $n; Start = [TimeSpan]::FromSeconds([math]::Floor($start)).ToString("mm\:ss"); Clip = $clip.Name; Seconds = [math]::Round($dur) }
    $start += $dur
    "file '$((Resolve-Path $norm).Path -replace "\\", "/")'" | Add-Content -Encoding ascii $list
}

& ffmpeg -y -loglevel error -f concat -safe 0 -i $list -c copy -movflags +faststart $Out

$sizeMiB = [math]::Round((Get-Item $Out).Length / 1MB, 1)
$total = [TimeSpan]::FromSeconds([math]::Round($start)).ToString("mm\:ss")
Write-Host "Wrote $Out : $total long, $sizeMiB MiB"
if ($sizeMiB -ge 50) { Write-Warning "Above 50 MiB: run again with -Crf 30 or -Crf 32." }
if ($start -lt 480 -or $start -gt 600) { Write-Warning "The brief asks for 8 to 10 minutes; this cut is $total." }

Write-Host "`nChapter table for the README (fill in the member and part for each clip):`n"
Write-Host "| Start | Chapter | Clip | Member and part |"
Write-Host "|---|---|---|---|"
foreach ($r in $rows) { Write-Host ("| {0} | {1} | {2} | |" -f $r.Start, $r.Chapter, $r.Clip) }

Remove-Item -Recurse -Force $work
