# GitHub'da Repo Oluşturma Adımları

## Hızlı Adımlar

1. **GitHub'a Git:**
   - https://github.com/new adresine git
   - Veya GitHub'da sağ üstteki "+" butonuna tıkla → "New repository"

2. **Repo Bilgileri:**
   - **Repository name:** `beyin-anevrizma-tespit`
   - **Description:** `Beyin MR görüntülerinden anevrizma tespit sistemi - Improved version with confidence scores`
   - **Public** veya **Private** seç (istediğin gibi)
   - ⚠️ **ÖNEMLİ:** "Initialize this repository with a README" seçeneğini **İŞARETLEME** (zaten dosyalarımız var)

3. **Create repository** butonuna tıkla

4. **Sonra bu komutu çalıştır:**
   ```bash
   git push -u origin main
   ```

## Alternatif: Farklı İsim İstersen

Eğer repo adını farklı yapmak istersen, remote'u güncelle:
```bash
git remote set-url origin https://github.com/samsemsim/YENI_REPO_ADI.git
git push -u origin main
```

## Mevcut Durum

✅ Remote eklendi: `https://github.com/samsemsim/beyin-anevrizma-tespit.git`
✅ Branch: `main`
✅ 3 commit hazır
⏳ Sadece GitHub'da repo oluşturman gerekiyor!

