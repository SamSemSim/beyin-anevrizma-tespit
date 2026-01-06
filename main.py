"""
Beyin MR görüntülerinden anevrizma tespiti için ana script
"""
import warnings
warnings.filterwarnings('ignore')  # Tüm uyarıları bastır (SimpleITK, MONAI vb.)

import os
import argparse
import numpy as np
from dicom_loader import DICOMLoader
from preprocessing import MRIPreprocessor, Reshaper
from aneurysm_detection import AneurysmDetector, AneurysmVisualizer


def main():
    parser = argparse.ArgumentParser(
        description='Beyin MR görüntülerinden anevrizma tespiti'
    )
    parser.add_argument(
        '--dicom_dir',
        type=str,
        default='luminatof',
        help='DICOM dosyalarının bulunduğu dizin'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        default='output',
        help='Çıktı dosyalarının kaydedileceği dizin'
    )
    parser.add_argument(
        '--target_spacing',
        type=float,
        nargs=3,
        default=[1.0, 1.0, 1.0],
        help='Hedef voxel spacing (z y x)'
    )
    parser.add_argument(
        '--target_size',
        type=int,
        nargs=3,
        default=None,
        help='Hedef görüntü boyutu (z y x). Belirtilmezse resize yapılmaz'
    )
    parser.add_argument(
        '--vessel_threshold',
        type=float,
        default=0.3,
        help='Vessel segmentation için threshold (0-1)'
    )
    parser.add_argument(
        '--min_aneurysm_size',
        type=int,
        default=3,
        help='Minimum anevrizma boyutu (voxel)'
    )
    parser.add_argument(
        '--max_aneurysm_size',
        type=int,
        default=50,
        help='Maksimum anevrizma boyutu (voxel)'
    )
    parser.add_argument(
        '--visualize',
        action='store_true',
        help='Görselleştirme yap'
    )
    parser.add_argument(
        '--save_masks',
        action='store_true',
        help='Maskeleri kaydet'
    )
    
    args = parser.parse_args()
    
    # Çıktı dizinini oluştur
    os.makedirs(args.output_dir, exist_ok=True)
    
    print("="*60)
    print("BEYİN MR ANEVRİZMA TESPİT SİSTEMİ")
    print("="*60)
    print(f"\nDICOM Dizini: {args.dicom_dir}")
    print(f"Çıktı Dizini: {args.output_dir}")
    print(f"Hedef Spacing: {args.target_spacing}")
    if args.target_size:
        print(f"Hedef Boyut: {args.target_size}")
    print()
    
    # 1. DICOM görüntülerini yükle
    print("1. DICOM görüntüleri yükleniyor...")
    try:
        loader = DICOMLoader(args.dicom_dir)
        image_array, metadata = loader.load_series()
        print(f"   [OK] Goruntu yuklendi: {image_array.shape}")
        print(f"   [OK] Spacing: {metadata['spacing']}")
        if 'patient_id' in metadata:
            print(f"   [OK] Hasta ID: {metadata['patient_id']}")
    except Exception as e:
        print(f"   [HATA] Hata: {e}")
        return
    
    # 2. Preprocessing
    print("\n2. Preprocessing yapılıyor...")
    preprocessor = MRIPreprocessor(
        target_spacing=tuple(args.target_spacing),
        target_size=tuple(args.target_size) if args.target_size else None,
        intensity_range=(0.0, 1.0),
        normalize=True
    )
    
    # Önce basit preprocessing kullan (MONAI sorunlu)
    print("   Basit preprocessing kullaniliyor...")
    try:
        processed_image = preprocessor.preprocess_from_array(
            image_array,
            spacing=metadata['spacing']
        )
        if isinstance(processed_image, np.ndarray):
            pass
        else:
            processed_image = processed_image.numpy()
        if len(processed_image.shape) == 4:
            processed_image = processed_image[0]
        
        processed = {
            'spacing': tuple(args.target_spacing),
            'processed_shape': processed_image.shape,
            'original_shape': image_array.shape
        }
        
        print(f"   [OK] Preprocessing tamamlandi")
        print(f"   [OK] Orijinal boyut: {processed['original_shape']}")
        print(f"   [OK] Islenmis boyut: {processed['processed_shape']}")
        print(f"   [OK] Yeni spacing: {processed['spacing']}")
    except Exception as e:
        print(f"   [HATA] Preprocessing hatasi: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 3. Anevrizma tespiti
    print("\n3. Anevrizma tespiti yapılıyor...")
    try:
        detector = AneurysmDetector(
            min_aneurysm_size=args.min_aneurysm_size,
            max_aneurysm_size=args.max_aneurysm_size,
            vessel_threshold=args.vessel_threshold,
            dilation_radius=2
        )
        
        results = detector.detect(
            image=processed_image,
            spacing=processed['spacing']
        )
        
        print(f"   [OK] Tespit tamamlandi")
        print(f"   [OK] Tespit edilen anevrizma sayisi: {results['statistics']['count']}")
    except Exception as e:
        print(f"   [HATA] Tespit hatasi: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 4. Sonuçları görselleştir ve raporla
    print("\n4. Sonuçlar hazırlanıyor...")
    
    # Rapor yazdır
    AneurysmVisualizer.print_report(
        results['aneurysms'],
        results['statistics']
    )
    
    # Görselleştirme
    if args.visualize:
        print("   Görselleştirme oluşturuluyor...")
        try:
            vis_path = os.path.join(args.output_dir, 'aneurysm_detection.png')
            AneurysmVisualizer.visualize_detection(
                image=processed_image,
                vessel_mask=results['vessel_mask'],
                aneurysm_mask=results['aneurysm_mask'],
                aneurysms=results['aneurysms'],
                spacing=processed['spacing'],
                save_path=vis_path
            )
            print(f"   [OK] Gorsellestirme kaydedildi: {vis_path}")
        except Exception as e:
            print(f"   [HATA] Gorsellestirme hatasi: {e}")
    
    # Maskeleri kaydet
    if args.save_masks:
        print("   Maskeler kaydediliyor...")
        try:
            import nibabel as nib
            
            # Vessel maskesi
            vessel_nii = nib.Nifti1Image(
                results['vessel_mask'].astype(np.uint8),
                affine=np.eye(4)
            )
            vessel_path = os.path.join(args.output_dir, 'vessel_mask.nii.gz')
            nib.save(vessel_nii, vessel_path)
            print(f"   [OK] Vessel maskesi kaydedildi: {vessel_path}")
            
            # Anevrizma maskesi
            aneurysm_nii = nib.Nifti1Image(
                results['aneurysm_mask'].astype(np.uint8),
                affine=np.eye(4)
            )
            aneurysm_path = os.path.join(args.output_dir, 'aneurysm_mask.nii.gz')
            nib.save(aneurysm_nii, aneurysm_path)
            print(f"   [OK] Anevrizma maskesi kaydedildi: {aneurysm_path}")
        except Exception as e:
            print(f"   [HATA] Mask kaydetme hatasi: {e}")
    
    # Sonuçları JSON olarak kaydet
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
                    'mean_intensity': float(a['mean_intensity']),
                    'confidence': float(a.get('confidence', 0.5)),
                    'sphericity': float(a.get('sphericity', 0.0)),
                    'eccentricity': float(a.get('eccentricity', 1.0))
                }
                for a in results['aneurysms']
            ]
        }
        json_path = os.path.join(args.output_dir, 'results.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(results_dict, f, indent=2, ensure_ascii=False)
        print(f"   [OK] Sonuclar kaydedildi: {json_path}")
    except Exception as e:
        print(f"   [HATA] JSON kaydetme hatasi: {e}")
    
    print("\n" + "="*60)
    print("İŞLEM TAMAMLANDI")
    print("="*60)


if __name__ == '__main__':
    main()

