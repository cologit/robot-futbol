@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (py -3 qr_utn.py %* & goto fin)
where python >nul 2>nul && (python qr_utn.py %* & goto fin)
echo No encuentro Python. Instalalo desde https://www.python.org/downloads/ (marca "Add python.exe to PATH")
echo o usa el .exe generado con Crear_EXE.bat en otra PC.
pause
:fin
