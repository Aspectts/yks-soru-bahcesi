#!/bin/bash
# Gülse'nin Soru Bahçesi Tek Tıkla Başlatıcı
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "🌸 Gülse'nin YKS Soru Bahçesi Başlatılıyor..."
echo "📍 Adres: http://localhost:8000"

# Python sunucusunu başlat
python3 -u server.py 8000 &
PID=$!

sleep 1

# Tarayıcıyı otomatik aç
open "http://localhost:8000"

echo "Sunucuyu kapatmak için bu pencereyi kapatabilirsiniz (veya Ctrl+C)."
wait $PID
