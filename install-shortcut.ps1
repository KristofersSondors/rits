$ErrorActionPreference = "Stop"

$appDir = "C:\Users\user2\Desktop\rits"
$pythonw = Join-Path $appDir ".venv\Scripts\pythonw.exe"
$mainPy = Join-Path $appDir "main.py"
$iconPath = Join-Path $appDir "assets\icon.ico"

$wsh = New-Object -ComObject WScript.Shell

function Make-Shortcut($path) {
    $sc = $wsh.CreateShortcut($path)
    $sc.TargetPath = $pythonw
    $sc.Arguments = "`"$mainPy`""
    $sc.WorkingDirectory = $appDir
    $sc.IconLocation = "$iconPath,0"
    $sc.Description = "Rīts — Daily Morning News Brief"
    $sc.Save()
}

# Desktop, Start Menu, and Windows Startup shortcuts
Make-Shortcut "C:\Users\user2\Desktop\Rīts.lnk"
Make-Shortcut (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Rīts.lnk")
Make-Shortcut (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\Rīts.lnk")

Write-Output "Installed Rīts Desktop, Start Menu, and Windows Startup shortcuts!"
