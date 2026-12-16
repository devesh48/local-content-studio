# FFmpeg recipes for Lord - run in Windows PowerShell (normal, not Administrator)
# Examples (from the folder containing this script):
#   .\ffmpeg-recipes.ps1 -Action clip      -InputFile "D:\Videos\stream.mp4" -Start 120 -Duration 45
#   .\ffmpeg-recipes.ps1 -Action vertical  -InputFile "D:\Videos\clip.mp4"
#   .\ffmpeg-recipes.ps1 -Action thumbnail -InputFile "D:\Videos\clip.mp4" -Start 5
#   .\ffmpeg-recipes.ps1 -Action audio     -InputFile "D:\Videos\stream.mp4"
#   .\ffmpeg-recipes.ps1 -Action compress  -InputFile "D:\Videos\big.mp4"
# Safety: outputs go to .\ffmpeg-output\ and existing files are never overwritten.

param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("clip", "vertical", "thumbnail", "audio", "compress")]
    [string]$Action,

    [Parameter(Mandatory = $true)]
    [string]$InputFile,

    [double]$Start = 0,
    [double]$Duration = 30
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "ffmpeg not found. Install it manually and add C:\ffmpeg\bin to your user Path, then open a new PowerShell window."
    exit 1
}
if (-not (Test-Path $InputFile)) {
    Write-Host "Input file not found: $InputFile"
    exit 1
}

$outDir = Join-Path $PSScriptRoot "ffmpeg-output"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$base = [System.IO.Path]::GetFileNameWithoutExtension($InputFile)
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"

switch ($Action) {
    "clip" {
        $out = Join-Path $outDir "$base-clip-$stamp.mp4"
        ffmpeg -n -ss $Start -i $InputFile -t $Duration -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 160k $out
    }
    "vertical" {
        $out = Join-Path $outDir "$base-vertical-$stamp.mp4"
        # Blurred-fill 9:16: background is a blurred scaled copy, foreground fits inside.
        $filter = "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:5[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2"
        ffmpeg -n -i $InputFile -filter_complex $filter -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 160k $out
    }
    "thumbnail" {
        $out = Join-Path $outDir "$base-thumb-$stamp.jpg"
        ffmpeg -n -ss $Start -i $InputFile -frames:v 1 -q:v 2 $out
    }
    "audio" {
        $out = Join-Path $outDir "$base-audio-$stamp.m4a"
        ffmpeg -n -i $InputFile -vn -c:a aac -b:a 192k $out
    }
    "compress" {
        $out = Join-Path $outDir "$base-compressed-$stamp.mp4"
        ffmpeg -n -i $InputFile -c:v libx264 -preset slow -crf 23 -c:a aac -b:a 128k $out
    }
}

if ($LASTEXITCODE -ne 0) {
    Write-Host "ffmpeg failed with exit code $LASTEXITCODE. Read the error above and send it to Jarvis."
    exit $LASTEXITCODE
}
Write-Host "Done: $out"
