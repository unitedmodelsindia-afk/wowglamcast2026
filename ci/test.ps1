$ErrorActionPreference = "Continue"
$D = "C:\CF_test"
Remove-Item "$env:TEMP\cineforge_url.txt" -ErrorAction SilentlyContinue
# block all outbound for the test: dead proxy env + firewall
netsh advfirewall set allprofiles firewallpolicy blockinbound,blockoutbound | Out-Null
Start-Process cmd.exe -ArgumentList "/c","`"$D\START_CineForge.cmd`""
$u = $null
for ($i=0; $i -lt 60; $i++) { Start-Sleep 1; if (Test-Path "$env:TEMP\cineforge_url.txt") { $u = (Get-Content "$env:TEMP\cineforge_url.txt" -Raw).Trim(); if ($u) { break } } }
$r = @{ url = $u }
"URL: $u"
if ($u) {
  $base = $u.TrimEnd('/')
  for ($i=0; $i -lt 30; $i++) { try { $s = Invoke-RestMethod "$base/api/status" -NoProxy; if ($s.ready) { break } } catch {} ; Start-Sleep 1 }
  $r.status = $s; "STATUS: $($s | ConvertTo-Json -Compress)"
  & "$D\bin\ffmpeg.exe" -hide_banner -loglevel error -f lavfi -i testsrc2=size=1280x720:rate=30 -f lavfi -i sine -t 4 -c:v libx264 -pix_fmt yuv420p -c:a aac -y C:\t.mp4
  $up = curl.exe -s --noproxy "*" -F "file=@C:\t.mp4" "$base/api/upload"
  "UPLOAD: $up"; $r.upload = $up
  try { $c = $up | ConvertFrom-Json
    $set = @{ lightdir="left"; lightcolor="warm"; fps24=$true; bars=$false; upscale4k=$false }
    $body = @{ clip=$c.id; time=1; settings=$set; original=$true } | ConvertTo-Json -Compress
    Invoke-WebRequest "$base/api/preview" -Method Post -Body $body -NoProxy -OutFile C:\prev.jpg; "PREVIEW bytes: $((Get-Item C:\prev.jpg).Length)"; $r.preview = (Get-Item C:\prev.jpg).Length
  } catch { "preview err $_" }
  $edge = Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*--app=*" }
  $r.app_window = [bool]$edge; "APP WINDOW: $([bool]$edge)"
  Add-Type -AssemblyName System.Windows.Forms,System.Drawing
  Start-Sleep 4
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object System.Drawing.Bitmap $b.Width,$b.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size); $bmp.Save("$PWD\cf_window.png")
  $edge | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep 5
  $r.exits_on_close = -not (Get-Process CineForge -ErrorAction SilentlyContinue); "EXITS ON CLOSE: $($r.exits_on_close)"
}
netsh advfirewall set allprofiles firewallpolicy blockinbound,allowoutbound | Out-Null
$r | ConvertTo-Json -Depth 5 | Set-Content result.json
