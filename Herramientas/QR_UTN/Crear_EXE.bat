@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Instala PyInstaller + segno y crea Generar_QR_UTN.exe (un solo archivo, no necesita Python para usarlo).
pip install pyinstaller segno || (echo Fallo pip & pause & exit /b 1)
python -m PyInstaller --onefile --name Generar_QR_UTN qr_utn.py || (echo Fallo PyInstaller & pause & exit /b 1)
copy /y dist\Generar_QR_UTN.exe . >nul
rmdir /s /q build dist 2>nul
del Generar_QR_UTN.spec 2>nul
echo Listo: Generar_QR_UTN.exe (copialo a donde quieras, el logo va incluido).
pause
