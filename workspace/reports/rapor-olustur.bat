@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dijital fiyat etiketi raporu Word dosyasina dönüştürülüyor...
python build_docx.py
if errorlevel 1 (
  echo.
  echo HATA: Python calistirilamadi. Python 3 ve gerekli paketlerin kurulu oldugundan emin olun:
  echo   python -m pip install python-docx matplotlib
  pause
  exit /b 1
)
echo.
echo Islem tamamlandi: rapor-dijital-fiyat-etiketi-2026-12-14.docx
pause
