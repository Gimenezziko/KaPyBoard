@echo off
chcp 65001 >nul
title KaPyBoard
cd /d "%~dp0projects"
where py >nul 2>nul
if %errorlevel%==0 (py -3 main.py) else (python main.py)
if errorlevel 1 pause
