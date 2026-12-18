#!/bin/bash
# Gülse'nin Soru Bahçesi - Tek Tıkla Güncelleme (İlerleme Korunur)
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "🔄 Yeni güncellemeler kontrol ediliyor..."
git pull

if [ $? -eq 0 ]; then
    echo "✅ Güncelleme tamamlandı! Çözdüğün sorular ve istatistiklerin korundu."
    echo "🌸 Şimdi 'başlat.command' ile uygulamayı açabilirsin."
else
    echo "⚠️ Güncelleme sırasında bir sorun oluştu. İnternet bağlantını kontrol et."
fi

echo ""
read -n 1 -s -r -p "Kapatmak için bir tuşa bas..."
echo ""
