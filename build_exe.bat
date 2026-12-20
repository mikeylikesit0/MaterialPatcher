@echo off
rem  Build the standalone Windows exe (requires: pip install pyinstaller)
cd /d "%~dp0"
python -m PyInstaller --onefile --noconsole --noconfirm ^
  --icon "spool.ico" --add-data "spool.ico;." ^
  --name MakerBotMaterialPatcher ^
  makerbot_material_gui.py
rmdir /s /q build 2>nul
del MakerBotMaterialPatcher.spec 2>nul
echo.
echo Done. See dist\MakerBotMaterialPatcher.exe
