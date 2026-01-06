# GitHub'a Yükleme Komutları

## Git Config Ayarları
✅ Kullanıcı adı: samsemsim
✅ Email: semih.isik@agu.edu.tr

## GitHub'da Repo Oluştur

1. https://github.com/new adresine git
2. Repository name: `beyin-anevrizma-tespit` (veya istediğin isim)
3. Public veya Private seç
4. "Create repository" butonuna tıkla

## Local Repo'yu GitHub'a Bağla ve Yükle

```bash
# GitHub'da oluşturduğun repo'yu bağla
git remote add origin https://github.com/samsemsim/beyin-anevrizma-tespit.git

# Branch'i main olarak değiştir (GitHub'ın yeni standardı)
git branch -M main

# Dosyaları GitHub'a yükle
git push -u origin main
```

## Alternatif: SSH Kullanıyorsan

```bash
git remote add origin git@github.com:samsemsim/beyin-anevrizma-tespit.git
git branch -M main
git push -u origin main
```

## Mevcut Durum

- ✅ Git repo başlatıldı
- ✅ Tüm dosyalar commit edildi
- ✅ .gitignore hazır (DICOM dosyaları hariç)
- ✅ 2 commit var:
  1. Initial commit (tüm kod)
  2. GitHub setup instructions

## Sonraki Adımlar

1. GitHub'da repo oluştur
2. Yukarıdaki komutları çalıştır
3. Repo hazır! 🎉

