@echo off
chcp 65001 >nul
echo ============================================================
echo  MongoDB yerel sunucusu baslatma yardimcisi
echo ============================================================
where mongod >nul 2>nul
if errorlevel 1 (
    echo.
    echo mongod komutu bulunamadi. MongoDB Community Server kurulu degil
    echo veya PATH ortam degiskeninde degil.
    echo.
    echo Kurulum icin: https://www.mongodb.com/try/download/community
    echo Winget ile:   winget install MongoDB.Server
    echo Kurulum sonrasi mongod.exe yolunu PATH'e ekleyin veya
    echo asagidaki satirdaki yolu kendi kurulumunuza gore duzenleyin:
    echo   "C:\Program Files\MongoDB\Server\8.0\bin\mongod.exe" --dbpath ".\mongodb_veri"
    pause
    exit /b 1
)
if not exist ".\mongodb_veri" mkdir ".\mongodb_veri"
echo Veri dizini: %cd%\mongodb_veri
echo Sunucu: mongodb://localhost:27017/
echo Kapatmak icin Ctrl+C basiniz.
echo.
mongod --dbpath ".\mongodb_veri" --bind_ip 127.0.0.1 --port 27017
