# 🌸 Gülse'nin Soru Bahçesi — YKS Hazırlık Sistemi

200.000 sıralama hedefi için özel olarak hazırlanmış; **TYT Matematik**, **YKS Biyoloji** (ve yakında Kimya & Fizik) soru bankalarını, **Sınırsız Temel Matematik Pratik Modu**nu, **Yanlış Defteri**ni ve **Performans Analizi**ni tek bir yerde toplayan kişisel çalışma uygulaması.

---

## ✨ Neler Var?

- **📐 TYT Matematik (21 Konu):** İlk 12 temel konuya ek olarak Problemler, Kümeler, Mantık, Fonksiyonlar, Veri-İstatistik, Sayma/Permütasyon/Kombinasyon, Olasılık, İkinci Dereceden Denklemler ve Polinomlar.
- **🌱 Matematik (Temel) — Sınırsız Üretim Modu:** Her konudan basit, temeli oturtan ve her seferinde farklı sayılarla yeniden üretilen adım adım çözümlü sorular.
- **♾️ Çözdükçe Yenilenen Sistem:** Önce daha önce çözmediğin soruları getirir; test sonunda *"Yeni 10 Soruyla Devam Et"* ile kesintisiz devam edebilirsin.
- **🧬 YKS Biyoloji (6 Ünite):** 700+ soru, 6 soruluk süreli TYT Mini Deneme ve 3 Dakikada Hap Konu Özetleri.
- **📕 Yanlış Soru Defteri & Pekiştirme:** Hata yaptığın sorular otomatik kaydedilir, aralıklı tekrar (spaced repetition) ile pekiştirilir.
- **📊 Performans & Zayıf Konu Analizi:** Haftalık grafik, ders bazlı doğruluk oranı ve zayıf konularda tek tıkla *"Pekiştir 🚀"* butonu.

---

## 🚀 Bilgisayarda Nasıl Çalıştırılır?

Ek bir kütüphane kurmana gerek yok (Python 3.9+ standart kütüphaneleri ile çalışır):

```bash
python3 server.py 8000
```

Ardından tarayıcıdan şu adresi aç:
**http://localhost:8000**

---

## 🐙 İlk Kez GitHub'a Nasıl Yüklenir? (Adım Adım)

> Terminal kullanmak istemiyorsan **[GitHub Desktop](https://desktop.github.com/)** indirip aynı adımları tıklayarak da yapabilirsin!

### 1. GitHub'da Boş Bir Depo (Repo) Aç
1. [github.com](https://github.com) adresinden hesabına gir (yoksa **Sign Up** ile ücretsiz aç).
2. Sağ üstteki **`+`** işaretine tıkla → **New repository** seç.
3. **Repository name** kısmına örneğin `gulse-yks-sistemi` yaz.
4. **Public** veya **Private** (sadece ikinizin görmesi için Private önerilir) seç.
5. *"Initialize this repository with a README"* kutucuğunu **işaretleme**.
6. **Create repository** butonuna bas. Açılan sayfadaki `.git` ile biten adresi kopyala.

### 2. Bilgisayardan İlk Yüklemeyi Yap
Proje klasörünün içinde Terminal'i aç ve şu komutları sırayla yapıştır:

```bash
# 1. Klasöre gir
cd "/Users/mac/Desktop/Yapay Zeka Projeleri/yks-study-system"

# 2. Git'i başlat ve kimliğini tanıt (sadece ilk seferde)
git init
git config user.name "Adın"
git config user.email "eposta@adresin.com"

# 3. Tüm dosyaları ekle ve ilk kaydı (commit) al
git add .
git commit -m "İlk yükleme: Gülse'nin YKS Soru Bahçesi"

# 4. GitHub adresini bağla ve gönder (kendi kullanıcı adını yaz)
git branch -M main
git remote add origin https://github.com/KULLANICI_ADIN/gulse-yks-sistemi.git
git push -u origin main
```

> **Not (Şifre Sorarsa):** GitHub artık normal hesap şifresi kabul etmiyor. Şifre yerine **Personal Access Token** gerekir: GitHub → *Settings* → *Developer settings* → *Personal access tokens* → *Tokens (classic)* → *Generate new token* (`repo` kutusunu işaretle) → oluşan kodu şifre yerine yapıştır.

### 3. Sonradan Yeni Soru / Özellik Ekleyince Nasıl Güncellenir?
Sadece şu 3 satır yeterli:
```bash
git add .
git commit -m "Yeni sorular eklendi"
git push
```
