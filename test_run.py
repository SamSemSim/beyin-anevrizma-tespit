"""
Test script - Hızlı test için
"""
import os
import sys

# Çalışma dizinini ayarla
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)
sys.path.insert(0, script_dir)

print("="*60)
print("TEST BASLATILIYOR...")
print("="*60)
print(f"Çalışma dizini: {os.getcwd()}")
print()

try:
    # 1. Import testleri
    print("1. Modül import testleri...")
    from dicom_loader import DICOMLoader
    from preprocessing import MRIPreprocessor
    from aneurysm_detection import AneurysmDetector, AneurysmVisualizer
    print("   [OK] Tum moduller basariyla import edildi")
    
    # 2. DICOM yükleme testi
    print("\n2. DICOM görüntüleri yükleniyor...")
    dicom_dir = 'luminatof'
    if not os.path.exists(dicom_dir):
        print(f"   [HATA] Dizin bulunamadi: {dicom_dir}")
        sys.exit(1)
    
    loader = DICOMLoader(dicom_dir)
    image_array, metadata = loader.load_series()
    print(f"   [OK] Goruntu yuklendi: {image_array.shape}")
    print(f"   [OK] Spacing: {metadata['spacing']}")
    
    # 3. Preprocessing testi
    print("\n3. Preprocessing yapılıyor...")
    preprocessor = MRIPreprocessor(
        target_spacing=(1.0, 1.0, 1.0),
        target_size=None,
        normalize=True
    )
    
    try:
        processed = preprocessor.preprocess(
            image_array=image_array,
            spacing=metadata['spacing'],
            origin=metadata.get('origin', (0.0, 0.0, 0.0))
        )
        processed_image = processed['image']
        if hasattr(processed_image, 'numpy'):
            processed_image = processed_image.numpy()
        if len(processed_image.shape) == 4:
            processed_image = processed_image[0]
        spacing = processed['spacing']
    except Exception as e:
        print(f"   [UYARI] MONAI preprocessing hatasi: {e}")
        print("   Basit preprocessing deneniyor...")
        processed_image = preprocessor.preprocess_from_array(
            image_array,
            spacing=metadata['spacing']
        )
        if hasattr(processed_image, 'numpy'):
            processed_image = processed_image.numpy()
        if len(processed_image.shape) == 4:
            processed_image = processed_image[0]
        spacing = (1.0, 1.0, 1.0)
    
    print(f"   [OK] Preprocessing tamamlandi: {processed_image.shape}")
    
    # 4. Anevrizma tespiti
    print("\n4. Anevrizma tespiti yapılıyor...")
    detector = AneurysmDetector(
        min_aneurysm_size=3,
        max_aneurysm_size=50,
        vessel_threshold=0.3,
        dilation_radius=2
    )
    
    results = detector.detect(
        image=processed_image,
        spacing=spacing
    )
    
    print(f"   [OK] Tespit tamamlandi")
    print(f"   [OK] Tespit edilen anevrizma: {results['statistics']['count']}")
    
    # 5. Rapor
    print("\n5. Sonuçlar:")
    AneurysmVisualizer.print_report(
        results['aneurysms'],
        results['statistics']
    )
    
    # 6. Çıktı dizini oluştur
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)
    
    # 7. Görselleştirme (opsiyonel - matplotlib sorun çıkarırsa atla)
    try:
        print("\n6. Görselleştirme oluşturuluyor...")
        vis_path = os.path.join(output_dir, 'aneurysm_detection.png')
        AneurysmVisualizer.visualize_detection(
            image=processed_image,
            vessel_mask=results['vessel_mask'],
            aneurysm_mask=results['aneurysm_mask'],
            aneurysms=results['aneurysms'],
            spacing=spacing,
            save_path=vis_path
        )
        print(f"   [OK] Gorsellestirme kaydedildi: {vis_path}")
    except Exception as e:
        print(f"   [UYARI] Gorsellestirme hatasi (atlaniyor): {e}")
    
    # 8. JSON kaydet
    try:
        import json
        results_dict = {
            'statistics': results['statistics'],
            'aneurysms': [
                {
                    'id': a['id'],
                    'centroid': list(a['centroid']),
                    'volume_mm3': float(a['volume_mm3']),
                    'max_diameter_mm': float(a['max_diameter_mm']),
                    'size_mm': [float(x) for x in a['size_mm']],
                    'mean_intensity': float(a['mean_intensity'])
                }
                for a in results['aneurysms']
            ]
        }
        json_path = os.path.join(output_dir, 'results.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(results_dict, f, indent=2, ensure_ascii=False)
        print(f"   [OK] Sonuclar kaydedildi: {json_path}")
    except Exception as e:
        print(f"   [UYARI] JSON kaydetme hatasi: {e}")
    
    print("\n" + "="*60)
    print("TEST BASARILI!")
    print("="*60)
    
except Exception as e:
    print(f"\n[HATA] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

