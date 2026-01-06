# GitHub'a Yükleme Talimatları

## 1. GitHub'da Yeni Repo Oluştur

1. GitHub.com'a git
2. "New repository" butonuna tıkla
3. Repository adı: `beyin-anevrizma-tespit` (veya istediğin isim)
4. Public veya Private seç
5. "Create repository" butonuna tıkla

## 2. Local Repo'yu GitHub'a Bağla

```bash
# GitHub'da oluşturduğun repo'nun URL'ini kullan
git remote add origin https://github.com/KULLANICI_ADI/REPO_ADI.git

# Veya SSH kullanıyorsan:
# git remote add origin git@github.com:KULLANICI_ADI/REPO_ADI.git

# Dosyaları GitHub'a yükle
git branch -M main
git push -u origin main
```

## 3. Alternatif: GitHub CLI ile

```bash
# GitHub CLI kuruluysa
gh repo create beyin-anevrizma-tespit --public --source=. --remote=origin --push
```

## Notlar

- `.gitignore` dosyası DICOM dosyalarını ve output klasörlerini hariç tutuyor
- `luminatof/` klasörü gitignore'da (büyük dosyalar)
- Sadece kaynak kod ve dokümantasyon yüklenecek

