@echo off
call "%~dp0Build-and-Play.cmd" package
exit /b %errorlevel%