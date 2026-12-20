@echo off
rem  Double-click to open the MakerBot Material Patcher GUI (offline).
cd /d "%~dp0"
where pythonw >nul 2>nul && ( start "" pythonw "%~dp0makerbot_material_gui.py" ) || ( python "%~dp0makerbot_material_gui.py" )
