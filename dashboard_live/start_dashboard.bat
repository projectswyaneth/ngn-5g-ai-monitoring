@echo off
cd /d "%~dp0"
title NGN 5G Dashboard - LIVE server (keep open)
echo ================================================
echo   NGN 5G Dashboard - LIVE server
echo ================================================
echo.
echo On THIS laptop open:   http://localhost:8000
echo Keep this window OPEN during the demo.
echo Close it (or Ctrl+C) to stop.
echo ================================================
echo.
py -m http.server 8000 --bind 0.0.0.0
echo.
echo Server stopped. If this closed by mistake, just run this file again.
pause
