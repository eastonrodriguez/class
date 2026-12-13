@echo off
setlocal
pushd "%~dp0" || exit /b 1
if /i "%~1"=="stop" goto stop
if /i "%~1"=="rotate" goto rotate
if not "%~1"=="" (
  echo Usage: lab.cmd [rotate^|stop]
  exit /b 2
)
wsl -d Ubuntu -- bash lab.sh start || exit /b 1
wsl -d Ubuntu -- bash verify.sh || exit /b 1
for /f "delims=" %%D in ('wsl -d Ubuntu -- bash -c "wslpath -w ~/.local/share/c2-identity-lab"') do set "labState=%%D"
if not defined labState exit /b 1
python windows-client.py "%labState%\windows" --root "%labState%\ca\root.pem"
exit /b %errorlevel%
:rotate
wsl -d Ubuntu -- bash rotation-demo.sh
exit /b %errorlevel%
:stop
wsl -d Ubuntu -- bash lab.sh down
exit /b %errorlevel%
