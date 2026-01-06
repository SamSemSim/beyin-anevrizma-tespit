"""
Beyin damarlarındaki anevrizmaları tespit etmek için modül
"""
import numpy as np
from skimage import morphology, measure
from scipy import ndimage
from typing import List, Dict, Tuple, Optional
import matplotlib.pyplot as plt


class AneurysmDetector:
    """Anevrizma tespiti için temel sınıf"""
    
    def __init__(
        self,
        min_aneurysm_size: int = 3,
        max_aneurysm_size: int = 50,
        vessel_threshold: float = 0.3,
        dilation_radius: int = 2
    ):
        """
        Args:
            min_aneurysm_size: Minimum anevrizma boyutu (voxel)
            max_aneurysm_size: Maksimum anevrizma boyutu (voxel)
            vessel_threshold: Vessel segmentation için threshold
            dilation_radius: Morphological dilation radius
        """
        self.min_aneurysm_size = min_aneurysm_size
        self.max_aneurysm_size = max_aneurysm_size
        self.vessel_threshold = vessel_threshold
        self.dilation_radius = dilation_radius
    
    def detect(
        self,
        image: np.ndarray,
        spacing: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    ) -> Dict:
        """
        Anevrizmaları tespit et
        
        Args:
            image: 3D MR görüntüsü (normalize edilmiş)
            spacing: Voxel spacing
            
        Returns:
            Dict containing:
                - 'aneurysms': Tespit edilen anevrizmalar listesi
                - 'vessel_mask': Vessel segmentation maskesi
                - 'aneurysm_mask': Anevrizma maskesi
                - 'statistics': İstatistikler
        """
        # 1. Vessel segmentation
        vessel_mask = self._segment_vessels(image)
        
        # 2. Anevrizma tespiti
        aneurysm_mask, aneurysms = self._detect_aneurysms(
            image, vessel_mask, spacing
        )
        
        # 3. İstatistikler
        statistics = self._calculate_statistics(
            aneurysms, spacing
        )
        
        return {
            'aneurysms': aneurysms,
            'vessel_mask': vessel_mask,
            'aneurysm_mask': aneurysm_mask,
            'statistics': statistics
        }
    
    def _segment_vessels(
        self,
        image: np.ndarray
    ) -> np.ndarray:
        """
        Damarları segment et
        
        Args:
            image: 3D MR görüntüsü
            
        Returns:
            Binary vessel mask
        """
        # Geliştirilmiş vessel segmentation
        # 1. Adaptive threshold: Otsu veya percentile tabanlı
        threshold = np.percentile(image, (1 - self.vessel_threshold) * 100)
        vessel_mask = image > threshold
        
        # 2. Morphological operations ile gürültüyü temizle
        # Opening: küçük gürültüleri kaldır
        vessel_mask = morphology.binary_opening(
            vessel_mask,
            footprint=morphology.ball(max(1, self.dilation_radius // 2))
        )
        
        # Küçük bileşenleri kaldır
        vessel_mask = morphology.remove_small_objects(
            vessel_mask, min_size=self.min_aneurysm_size
        )
        
        # Closing operation ile boşlukları doldur
        vessel_mask = morphology.binary_closing(
            vessel_mask, 
            footprint=morphology.ball(self.dilation_radius)
        )
        
        # 3. İsteğe bağlı: Gaussian smoothing sonrası threshold
        # Daha pürüzsüz segmentasyon için
        
        return vessel_mask.astype(np.uint8)
    
    def _detect_aneurysms(
        self,
        image: np.ndarray,
        vessel_mask: np.ndarray,
        spacing: Tuple[float, float, float]
    ) -> Tuple[np.ndarray, List[Dict]]:
        """
        Anevrizmaları tespit et
        
        Anevrizmalar genellikle:
        - Damar yapısından daha geniş bölgeler
        - Yuvarlak/sferik şekiller
        - Yüksek intensity değerleri
        
        Args:
            image: 3D MR görüntüsü
            vessel_mask: Vessel segmentation maskesi
            spacing: Voxel spacing
            
        Returns:
            aneurysm_mask: Binary aneurysm mask
            aneurysms: Tespit edilen anevrizmalar listesi
        """
        # Vessel maskesini genişlet (anevrizmalar vessel'ların genişlemesi)
        dilated_vessel = morphology.binary_dilation(
            vessel_mask,
            footprint=morphology.ball(self.dilation_radius + 1)
        )
        
        # Anevrizma adayları: vessel'dan daha geniş bölgeler
        aneurysm_candidates = dilated_vessel & (~vessel_mask)
        
        # Intensity threshold (anevrizmalar genellikle yüksek intensity)
        intensity_threshold = np.percentile(image[vessel_mask > 0], 75)
        aneurysm_candidates = aneurysm_candidates & (image > intensity_threshold)
        
        # Connected components analizi
        labeled_mask, num_features = measure.label(
            aneurysm_candidates, connectivity=3, return_num=True
        )
        
        aneurysms = []
        aneurysm_mask = np.zeros_like(image, dtype=np.uint8)
        
        for i in range(1, num_features + 1):
            component_mask = (labeled_mask == i)
            component_size = np.sum(component_mask)
            
            # Boyut filtresi
            if component_size < self.min_aneurysm_size:
                continue
            if component_size > self.max_aneurysm_size:
                continue
            
            # Şekil analizi (anevrizmalar genellikle yuvarlaktır)
            properties = measure.regionprops(component_mask.astype(int))
            if not properties:
                continue
            
            prop = properties[0]
            
            # Sphericity kontrolü (yuvarlaklık)
            # Sphericity = (36π * V^2)^(1/3) / S
            volume = prop.area
            
            # Daha doğru surface area hesaplama
            # 3D binary mask için surface area: edge voxel sayısı
            # Edge voxel: en az bir komşusu background olan voxel
            try:
                # 3D için edge detection
                # Dilate edilmiş mask - orijinal mask = edge
                dilated = ndimage.binary_dilation(component_mask)
                edge_mask = dilated & (~component_mask)
                # Surface area = edge voxel sayısı (yaklaşık)
                surface_area = np.sum(edge_mask)
                
                # Alternatif: bbox tabanlı yaklaşım
                if surface_area == 0:
                    # Bounding box yüzey alanı
                    bbox = prop.bbox
                    dims = [bbox[3]-bbox[0], bbox[4]-bbox[1], bbox[5]-bbox[2]]
                    # Yüzey alanı = 2*(xy + xz + yz)
                    surface_area = 2 * (dims[0]*dims[1] + dims[0]*dims[2] + dims[1]*dims[2])
            except:
                # Fallback: volume tabanlı yaklaşım (küre)
                # Küre için: S = (36π * V^2)^(1/3)
                surface_area = (36 * np.pi * volume**2)**(1/3) if volume > 0 else 1
            
            # Sphericity hesapla (0-1 aralığı, 1 = mükemmel küre)
            if surface_area > 0 and volume > 0:
                sphericity = (36 * np.pi * volume**2)**(1/3) / surface_area
                sphericity = min(1.0, max(0.0, sphericity))
            else:
                sphericity = 0.0
            
            # Eccentricity kontrolü (düşük eccentricity = yuvarlak)
            try:
                eccentricity = prop.eccentricity
            except:
                eccentricity = 1.0
            
            # Anevrizma kriterleri
            # - Yeterince yuvarlak (sphericity > 0.3 veya eccentricity < 0.9)
            # - Yeterli boyutta
            is_aneurysm = (
                (sphericity > 0.3 or eccentricity < 0.9) and
                (volume >= self.min_aneurysm_size) and
                (volume <= self.max_aneurysm_size)
            )
            
            if is_aneurysm:
                # Centroid koordinatları
                centroid = prop.centroid
                
                # Fiziksel boyutlar (mm)
                physical_size = np.array([
                    prop.bbox[3] - prop.bbox[0],
                    prop.bbox[4] - prop.bbox[1],
                    prop.bbox[5] - prop.bbox[2]
                ]) * np.array(spacing)
                
                # Ortalama intensity
                mean_intensity = np.mean(image[component_mask])
                
                # Confidence score hesapla (0-1 aralığı)
                # Yüksek sphericity, düşük eccentricity, uygun boyut = yüksek confidence
                sphericity_score = min(1.0, sphericity / 0.7)  # 0.7+ = mükemmel
                eccentricity_score = 1.0 - eccentricity  # Düşük eccentricity = iyi
                size_score = 1.0 - abs(volume - (self.min_aneurysm_size + self.max_aneurysm_size) / 2) / \
                            ((self.max_aneurysm_size - self.min_aneurysm_size) / 2)
                size_score = max(0.0, min(1.0, size_score))
                
                # Weighted average
                confidence = (0.4 * sphericity_score + 
                             0.3 * eccentricity_score + 
                             0.3 * size_score)
                
                aneurysm_info = {
                    'id': len(aneurysms) + 1,
                    'centroid': centroid,  # (z, y, x)
                    'volume_voxels': volume,
                    'volume_mm3': volume * np.prod(spacing),
                    'size_mm': physical_size,
                    'max_diameter_mm': np.max(physical_size),
                    'mean_intensity': mean_intensity,
                    'sphericity': sphericity,
                    'eccentricity': eccentricity,
                    'confidence': confidence,
                    'bbox': prop.bbox
                }
                
                aneurysms.append(aneurysm_info)
                aneurysm_mask[component_mask] = 1
        
        return aneurysm_mask, aneurysms
    
    def _calculate_statistics(
        self,
        aneurysms: List[Dict],
        spacing: Tuple[float, float, float]
    ) -> Dict:
        """İstatistikleri hesapla"""
        if not aneurysms:
            return {
                'count': 0,
                'total_volume_mm3': 0.0,
                'mean_size_mm': 0.0,
                'max_size_mm': 0.0
            }
        
        volumes = [a['volume_mm3'] for a in aneurysms]
        sizes = [a['max_diameter_mm'] for a in aneurysms]
        
        return {
            'count': len(aneurysms),
            'total_volume_mm3': sum(volumes),
            'mean_volume_mm3': np.mean(volumes),
            'mean_size_mm': np.mean(sizes),
            'max_size_mm': np.max(sizes),
            'min_size_mm': np.min(sizes)
        }


class AneurysmVisualizer:
    """Anevrizma tespit sonuçlarını görselleştirme"""
    
    @staticmethod
    def visualize_detection(
        image: np.ndarray,
        vessel_mask: np.ndarray,
        aneurysm_mask: np.ndarray,
        aneurysms: List[Dict],
        spacing: Tuple[float, float, float],
        save_path: Optional[str] = None
    ):
        """
        Tespit sonuçlarını görselleştir
        
        Args:
            image: Orijinal görüntü
            vessel_mask: Vessel maskesi
            aneurysm_mask: Anevrizma maskesi
            aneurysms: Tespit edilen anevrizmalar
            spacing: Voxel spacing
            save_path: Kaydetmek için dosya yolu (opsiyonel)
        """
        # En büyük anevrizmanın olduğu slice'ı bul
        if aneurysms:
            largest_aneurysm = max(aneurysms, key=lambda x: x['volume_mm3'])
            center_slice = int(largest_aneurysm['centroid'][0])
        else:
            center_slice = image.shape[0] // 2
        
        # Görselleştirme için slice'ları al
        # Tüm anevrizmaları kapsayacak şekilde slice'lar seç
        if aneurysms:
            all_slices = [int(a['centroid'][0]) for a in aneurysms]
            min_slice = max(0, min(all_slices) - 3)
            max_slice = min(image.shape[0] - 1, max(all_slices) + 3)
            # 5 slice seç (eşit aralıklı)
            if max_slice > min_slice:
                slice_indices = list(np.linspace(min_slice, max_slice, 5, dtype=int))
            else:
                slice_indices = [min_slice]
        else:
            slice_indices = [
                max(0, center_slice - 5),
                center_slice,
                min(image.shape[0] - 1, center_slice + 5)
            ]
        
        num_slices = len(slice_indices)
        fig, axes = plt.subplots(num_slices, 3, figsize=(15, 5*num_slices))
        if num_slices == 1:
            axes = axes.reshape(1, -1)
        
        for i, slice_idx in enumerate(slice_indices):
            # Orijinal görüntü
            axes[i, 0].imshow(image[slice_idx], cmap='gray')
            axes[i, 0].set_title(f'Original Slice {slice_idx}')
            axes[i, 0].axis('off')
            
            # Vessel maskesi overlay
            axes[i, 1].imshow(image[slice_idx], cmap='gray')
            axes[i, 1].imshow(vessel_mask[slice_idx], alpha=0.3, cmap='Blues')
            axes[i, 1].set_title(f'Vessels Slice {slice_idx}')
            axes[i, 1].axis('off')
            
            # Anevrizma maskesi overlay
            axes[i, 2].imshow(image[slice_idx], cmap='gray')
            axes[i, 2].imshow(aneurysm_mask[slice_idx], alpha=0.5, cmap='Reds')
            
            # Anevrizma centroid'lerini işaretle
            for aneurysm in aneurysms:
                if abs(aneurysm['centroid'][0] - slice_idx) < 2:
                    # Confidence'a göre renk: yüksek = yeşil, düşük = kırmızı
                    confidence = aneurysm.get('confidence', 0.5)
                    color = 'green' if confidence > 0.7 else 'yellow' if confidence > 0.4 else 'red'
                    axes[i, 2].plot(
                        aneurysm['centroid'][2],
                        aneurysm['centroid'][1],
                        'o', color=color, markersize=12, 
                        markeredgecolor='white', markeredgewidth=2,
                        label=f"A#{aneurysm['id']} (conf:{confidence:.2f})"
                    )
                    # ID ve confidence yaz
                    axes[i, 2].text(
                        aneurysm['centroid'][2] + 5,
                        aneurysm['centroid'][1] - 5,
                        f"#{aneurysm['id']}\n{confidence:.2f}",
                        color='white', fontsize=8, weight='bold',
                        bbox=dict(boxstyle='round', facecolor='black', alpha=0.7)
                    )
            
            axes[i, 2].set_title(f'Aneurysms Slice {slice_idx}')
            axes[i, 2].axis('off')
        
        plt.tight_layout()
        
        if save_path:
            try:
                plt.savefig(save_path, dpi=150, bbox_inches='tight')
                print(f"Gorsellestirme kaydedildi: {save_path}")
            except Exception as e:
                print(f"Gorsellestirme kaydetme hatasi: {e}")
            finally:
                plt.close(fig)  # Memory leak önleme
        else:
            try:
                plt.show()
            except:
                plt.close(fig)
    
    @staticmethod
    def print_report(aneurysms: List[Dict], statistics: Dict):
        """Tespit raporunu yazdır"""
        print("\n" + "="*60)
        print("ANEVRİZMA TESPİT RAPORU")
        print("="*60)
        print(f"\nToplam Tespit Edilen Anevrizma: {statistics['count']}")
        
        if statistics['count'] > 0:
            print(f"\nGenel İstatistikler:")
            print(f"  - Toplam Hacim: {statistics['total_volume_mm3']:.2f} mm³")
            print(f"  - Ortalama Hacim: {statistics['mean_volume_mm3']:.2f} mm³")
            print(f"  - Ortalama Çap: {statistics['mean_size_mm']:.2f} mm")
            print(f"  - Maksimum Çap: {statistics['max_size_mm']:.2f} mm")
            print(f"  - Minimum Çap: {statistics['min_size_mm']:.2f} mm")
            
            # Confidence'a göre sırala (yüksekten düşüğe)
            sorted_aneurysms = sorted(aneurysms, key=lambda x: x.get('confidence', 0.5), reverse=True)
            
            print(f"\nDetaylı Bilgiler (Confidence'a göre sıralı):")
            for i, aneurysm in enumerate(sorted_aneurysms, 1):
                confidence = aneurysm.get('confidence', 0.5)
                conf_label = "YUKSEK" if confidence > 0.7 else "ORTA" if confidence > 0.4 else "DUSUK"
                print(f"\n  Anevrizma #{aneurysm['id']} (Confidence: {confidence:.2f} - {conf_label}):")
                print(f"    - Konum (z, y, x): ({aneurysm['centroid'][0]:.1f}, "
                      f"{aneurysm['centroid'][1]:.1f}, {aneurysm['centroid'][2]:.1f})")
                print(f"    - Hacim: {aneurysm['volume_mm3']:.2f} mm³")
                print(f"    - Maksimum Çap: {aneurysm['max_diameter_mm']:.2f} mm")
                print(f"    - Boyutlar (z, y, x): ({aneurysm['size_mm'][0]:.2f}, "
                      f"{aneurysm['size_mm'][1]:.2f}, {aneurysm['size_mm'][2]:.2f}) mm")
                print(f"    - Ortalama Intensity: {aneurysm['mean_intensity']:.2f}")
                print(f"    - Sphericity: {aneurysm['sphericity']:.3f}")
                print(f"    - Eccentricity: {aneurysm.get('eccentricity', 0):.3f}")
        else:
            print("\nAnevrizma tespit edilmedi.")
        
        print("\n" + "="*60 + "\n")

