@echo off
rem Launches the Video Downloader GUI (no console window).
set "SCRIPT=%~dp0Video Downloader.pyw"

rem 1) Preferred: the Python install that has yt-dlp
set "PYW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
if exist "%PYW%" (
    start "" "%PYW%" "%SCRIPT%"
    goto :eof
)

rem 2) pythonw on PATH
where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "%SCRIPT%"
    goto :eof
)

rem 3) Python launcher (windowed)
where pyw >nul 2>&1
if %errorlevel%==0 (
    start "" pyw "%SCRIPT%"
    goto :eof
)

echo Could not find Python. Please install Python from python.org.
pause
