@echo off
setlocal

net session >nul 2>&1
if not "%errorlevel%"=="0" (
    powershell.exe -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

netsh advfirewall firewall delete rule name="Creative Library 8787" >nul 2>&1
netsh advfirewall firewall add rule ^
    name="Creative Library 8787" ^
    dir=in ^
    action=allow ^
    protocol=TCP ^
    localport=8787 ^
    profile=public ^
    description="Creative Library local phone upload"

echo.
echo Firewall rule for TCP 8787 has been added.
timeout /t 4 >nul
