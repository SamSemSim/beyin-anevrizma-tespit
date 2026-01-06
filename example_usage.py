"""
Basit kullanım örneği - Programatik kullanım için
"""
import numpy as np
from dicom_loader import DICOMLoader
from preprocessing import MRIPreprocessor
from aneurysm_detection import AneurysmDetector, AneurysmVisualizer


def example_basic_usage():
    """Temel kullanım örneği"""
    
    # 1. DICOM görüntülerini yükle
    print("DICOM görüntüleri yükleniyor...")
    loader = DICOMLoader('luminatof')
    image_array, metadata = loader.load_series()
    
    print(f"Görüntü boyutu: {image_array.shape}")
    print(f"Spacing: {metadata['spacing']}")
    
    # 2. Preprocessing
    print("\nPreprocessing yapılıyor...")
    preprocessor = MRIPreprocessor(
        target_spacing=(1.0, 1.0, 1.0),
        target_size=None,  # Resize yapma
        intensity_range=(0.0, 1.0),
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
    except:
        # Basit preprocessing
        processed_image = preprocessor.preprocess_from_array(
            image_array,
            spacing=metadata['spacing']
        )
        if hasattr(processed_image, 'numpy'):
            processed_image = processed_image.numpy()
        if len(processed_image.shape) == 4:
            processed_image = processed_image[0]
        processed = {'spacing': (1.0, 1.0, 1.0)}
    
    print(f"İşlenmiş görüntü boyutu: {processed_image.shape}")
    
    # 3. Anevrizma tespiti
    print("\nAnevrizma tespiti yapılıyor...")
    detector = AneurysmDetector(
        min_aneurysm_size=3,
        max_aneurysm_size=50,
        vessel_threshold=0.3,
        dilation_radius=2
    )
    
    results = detector.detect(
        image=processed_image,
        spacing=processed['spacing']
    )
    
    # 4. Sonuçları göster
    print("\nSonuçlar:")
    AneurysmVisualizer.print_report(
        results['aneurysms'],
        results['statistics']
    )
    
    # 5. Görselleştirme (opsiyonel)
    try:
        AneurysmVisualizer.visualize_detection(
            image=processed_image,
            vessel_mask=results['vessel_mask'],
            aneurysm_mask=results['aneurysm_mask'],
            aneurysms=results['aneurysms'],
            spacing=processed['spacing']
        )
    except Exception as e:
        print(f"Görselleştirme hatası: {e}")
    
    return results


def example_custom_parameters():
    """Özel parametrelerle kullanım örneği"""
    
    # Daha hassas tespit için parametreleri ayarla
    loader = DICOMLoader('luminatof')
    image_array, metadata = loader.load_series()
    
    # Daha küçük spacing ile preprocessing
    preprocessor = MRIPreprocessor(
        target_spacing=(0.5, 0.5, 0.5),  # Daha yüksek çözünürlük
        target_size=(256, 256, 256),    # Sabit boyut
        normalize=True
    )
    
    processed = preprocessor.preprocess(
        image_array=image_array,
        spacing=metadata['spacing']
    )
    processed_image = processed['image']
    if hasattr(processed_image, 'numpy'):
        processed_image = processed_image.numpy()
    if len(processed_image.shape) == 4:
        processed_image = processed_image[0]
    
    # Daha hassas tespit parametreleri
    detector = AneurysmDetector(
        min_aneurysm_size=2,      # Daha küçük anevrizmaları da tespit et
        max_aneurysm_size=100,    # Daha büyük anevrizmaları da tespit et
        vessel_threshold=0.25,    # Daha düşük threshold (daha fazla vessel)
        dilation_radius=3         # Daha geniş dilation
    )
    
    results = detector.detect(
        image=processed_image,
        spacing=processed['spacing']
    )
    
    AneurysmVisualizer.print_report(
        results['aneurysms'],
        results['statistics']
    )
    
    return results


if __name__ == '__main__':
    print("="*60)
    print("BASİT KULLANIM ÖRNEĞİ")
    print("="*60)
    
    # Temel kullanım
    results = example_basic_usage()
    
    # Özel parametrelerle kullanım (yorum satırını kaldırarak deneyebilirsiniz)
    # results = example_custom_parameters()

