@echo off
call "%~dp0Deploy.cmd" -CopyToken
if not errorlevel 1 pause
