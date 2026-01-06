# Beyin MR Anevrizma Tespit Sistemi

Bu proje, beyin MR görüntülerinden damarlardaki anevrizmaları tespit etmek için geliştirilmiştir. MONAI ve SimpleITK kütüphaneleri kullanılarak görüntü işleme ve preprocessing işlemleri yapılmaktadır.

## Özellikler

- **DICOM Görüntü Yükleme**: SimpleITK kullanarak DICOM (.IMA) dosyalarını yükleme
- **Preprocessing**: MONAI ile görüntü normalizasyonu, spacing ayarlama ve reshape işlemleri
- **Anevrizma Tespiti**: Damar segmentasyonu ve anevrizma tespiti algoritmaları
- **Görselleştirme**: Tespit sonuçlarının görselleştirilmesi
- **Raporlama**: Detaylı tespit raporları ve istatistikler

## Kurulum

### Gereksinimler

```bash
pip install -r requirements.txt
```

### Gerekli Kütüphaneler

- monai >= 1.3.0
- SimpleITK >= 2.3.0
- numpy >= 1.21.0
- torch >= 1.12.0
- pydicom >= 2.3.0
- scipy >= 1.9.0
- scikit-image >= 0.19.0
- matplotlib >= 3.5.0
- nibabel >= 4.0.0

## Kullanım

### Komut Satırı Kullanımı

```bash
# Temel kullanım
python main.py --dicom_dir luminatof --output_dir output

# Görselleştirme ile
python main.py --dicom_dir luminatof --output_dir output --visualize

# Maskeleri kaydetme
python main.py --dicom_dir luminatof --output_dir output --save_masks

# Özel parametrelerle
python main.py \
    --dicom_dir luminatof \
    --output_dir output \
    --target_spacing 0.5 0.5 0.5 \
    --target_size 256 256 256 \
    --vessel_threshold 0.25 \
    --min_aneurysm_size 2 \
    --max_aneurysm_size 100 \
    --visualize \
    --save_masks
```

### Programatik Kullanım

```python
from dicom_loader import DICOMLoader
from preprocessing import MRIPreprocessor
from aneurysm_detection import AneurysmDetector, AneurysmVisualizer

# 1. DICOM görüntülerini yükle
loader = DICOMLoader('luminatof')
image_array, metadata = loader.load_series()

# 2. Preprocessing
preprocessor = MRIPreprocessor(
    target_spacing=(1.0, 1.0, 1.0),
    normalize=True
)
processed = preprocessor.preprocess(
    image_array=image_array,
    spacing=metadata['spacing']
)

# 3. Anevrizma tespiti
detector = AneurysmDetector(
    min_aneurysm_size=3,
    max_aneurysm_size=50,
    vessel_threshold=0.3
)
results = detector.detect(
    image=processed['image'],
    spacing=processed['spacing']
)

# 4. Sonuçları görüntüle
AneurysmVisualizer.print_report(
    results['aneurysms'],
    results['statistics']
)
```

Daha detaylı örnekler için `example_usage.py` dosyasına bakın.

## Parametreler

### Preprocessing Parametreleri

- `target_spacing`: Hedef voxel spacing (z, y, x) - varsayılan: (1.0, 1.0, 1.0)
- `target_size`: Hedef görüntü boyutu (z, y, x) - varsayılan: None (resize yapılmaz)
- `intensity_range`: Normalize edilecek intensity aralığı - varsayılan: (0.0, 1.0)
- `normalize`: Normalizasyon yapılsın mı - varsayılan: True

### Anevrizma Tespiti Parametreleri

- `min_aneurysm_size`: Minimum anevrizma boyutu (voxel) - varsayılan: 3
- `max_aneurysm_size`: Maksimum anevrizma boyutu (voxel) - varsayılan: 50
- `vessel_threshold`: Vessel segmentation için threshold (0-1) - varsayılan: 0.3
- `dilation_radius`: Morphological dilation radius - varsayılan: 2

## Çıktılar

Sistem aşağıdaki çıktıları üretir:

1. **Konsol Raporu**: Tespit edilen anevrizmaların detaylı bilgileri
2. **Görselleştirme** (`--visualize`): Tespit sonuçlarının görsel gösterimi (PNG)
3. **Maskeler** (`--save_masks`): Vessel ve anevrizma maskeleri (NIfTI formatında)
4. **JSON Raporu**: Tespit sonuçlarının JSON formatında kaydı

## Proje Yapısı

```
.
├── main.py                  # Ana script (komut satırı kullanımı)
├── example_usage.py         # Programatik kullanım örnekleri
├── dicom_loader.py          # DICOM görüntü yükleme modülü
├── preprocessing.py          # Preprocessing ve reshape modülleri
├── aneurysm_detection.py     # Anevrizma tespiti modülü
├── requirements.txt         # Python bağımlılıkları
├── README.md               # Bu dosya
└── luminatof/              # DICOM görüntüleri (örnek)
```

## Notlar

- Bu sistem araştırma amaçlıdır ve klinik kullanım için doğrulanmamıştır
- Tespit sonuçları mutlaka uzman doktorlar tarafından doğrulanmalıdır
- Farklı MR cihazları ve protokolleri için parametrelerin ayarlanması gerekebilir
- Anevrizma tespiti için daha gelişmiş deep learning modelleri entegre edilebilir

## Lisans

Bu proje araştırma amaçlıdır.

## İletişim

Sorularınız için lütfen iletişime geçin.

