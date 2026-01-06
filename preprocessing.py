"""
MONAI kullanarak görüntü preprocessing ve reshape işlemleri
"""
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)  # MONAI deprecation uyarılarını bastır

import numpy as np
import torch
from monai.transforms import (
    Compose,
    Spacing,
    Orientation,
    ScaleIntensityRange,
    Resize,
    NormalizeIntensity,
    EnsureChannelFirst
)
from monai.data import MetaTensor
from typing import Tuple, Optional, Dict
import SimpleITK as sitk


class MRIPreprocessor:
    """MR görüntüleri için preprocessing pipeline"""
    
    def __init__(
        self,
        target_spacing: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        target_size: Optional[Tuple[int, int, int]] = None,
        intensity_range: Tuple[float, float] = (0.0, 1.0),
        normalize: bool = True
    ):
        """
        Args:
            target_spacing: Hedef voxel spacing (z, y, x) veya (y, x, z)
            target_size: Hedef görüntü boyutu (z, y, x). None ise resize yapılmaz
            intensity_range: Normalize edilecek intensity aralığı
            normalize: Normalizasyon yapılsın mı
        """
        self.target_spacing = target_spacing
        self.target_size = target_size
        self.intensity_range = intensity_range
        self.normalize = normalize
        
        # Preprocessing pipeline oluştur
        self.transforms = self._create_transforms()
    
    def _create_transforms(self):
        """MONAI transform pipeline'ı oluştur"""
        transforms_list = []
        
        # Channel ekle (MONAI channel-first bekler)
        # channel_dim=None: otomatik tespit, channel_dim=-1: son eksene ekle
        transforms_list.append(EnsureChannelFirst(channel_dim=-1))
        
        # Orientation düzelt (RAS+ standardına çevir)
        # labels=None: MONAI'nin yeni versiyonunda otomatik tespit eder
        try:
            transforms_list.append(Orientation(axcodes="RAS", labels=None))
        except:
            # Eski versiyon için
            transforms_list.append(Orientation(axcodes="RAS"))
        
        # Spacing ayarla
        transforms_list.append(Spacing(pixdim=self.target_spacing, mode="bilinear"))
        
        # Intensity normalization
        if self.normalize:
            # Önce intensity range'i ayarla
            transforms_list.append(
                ScaleIntensityRange(
                    a_min=None,  # Otomatik min bul
                    a_max=None,  # Otomatik max bul
                    b_min=self.intensity_range[0],
                    b_max=self.intensity_range[1],
                    clip=True
                )
            )
            transforms_list.append(NormalizeIntensity(nonzero=True, channel_wise=False))
        
        # Resize (eğer target_size belirtilmişse)
        if self.target_size is not None:
            transforms_list.append(Resize(spatial_size=self.target_size, mode="trilinear"))
        
        return Compose(transforms_list)
    
    def preprocess(
        self,
        image_array: np.ndarray,
        spacing: Tuple[float, float, float],
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        direction: Tuple[float, ...] = None
    ) -> Dict:
        """
        Görüntüyü preprocess et
        
        Args:
            image_array: 3D numpy array (z, y, x) veya (y, x, z)
            spacing: Voxel spacing (z, y, x) veya (y, x, z)
            origin: Görüntü origin koordinatı
            direction: Görüntü direction matrix
            
        Returns:
            Dict containing:
                - 'image': Preprocessed tensor (1, D, H, W)
                - 'original_shape': Orijinal görüntü boyutu
                - 'processed_shape': İşlenmiş görüntü boyutu
                - 'spacing': Yeni spacing
                - 'metadata': Diğer metadata bilgileri
        """
        # Görüntüyü MetaTensor'a çevir (spacing bilgisi için)
        if direction is None:
            direction = np.eye(3).flatten()
        
        # SimpleITK Image oluştur
        sitk_image = sitk.GetImageFromArray(image_array)
        sitk_image.SetSpacing(spacing)
        sitk_image.SetOrigin(origin)
        sitk_image.SetDirection(direction)
        
        # MONAI için dictionary formatına çevir
        data_dict = {
            'image': sitk_image,
            'spacing': spacing,
            'origin': origin
        }
        
        # Transform uygula
        transformed = self.transforms(data_dict)
        
        # Sonuçları topla
        result = {
            'image': transformed['image'],
            'original_shape': image_array.shape,
            'processed_shape': tuple(transformed['image'].shape[1:]),  # Channel hariç
            'spacing': self.target_spacing,
            'metadata': {
                'original_spacing': spacing,
                'target_spacing': self.target_spacing,
                'normalized': self.normalize
            }
        }
        
        return result
    
    def preprocess_from_array(
        self,
        image_array: np.ndarray,
        spacing: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    ) -> torch.Tensor:
        """
        Basit preprocessing: sadece array'den tensor'a çevir ve normalize et
        
        Args:
            image_array: 3D numpy array
            spacing: Voxel spacing
            
        Returns:
            Preprocessed tensor (1, D, H, W)
        """
        # Channel ekle
        if len(image_array.shape) == 3:
            image_array = np.expand_dims(image_array, axis=0)
        
        # Normalize
        if self.normalize:
            image_min = image_array.min()
            image_max = image_array.max()
            if image_max > image_min:
                image_array = (image_array - image_min) / (image_max - image_min)
                image_array = image_array * (self.intensity_range[1] - self.intensity_range[0]) + self.intensity_range[0]
        
        # Tensor'a çevir
        tensor = torch.from_numpy(image_array).float()
        
        return tensor


class Reshaper:
    """Görüntü reshape işlemleri için yardımcı sınıf"""
    
    @staticmethod
    def reshape_to_target(
        image: np.ndarray,
        target_shape: Tuple[int, int, int],
        mode: str = 'trilinear'
    ) -> np.ndarray:
        """
        Görüntüyü hedef boyuta reshape et
        
        Args:
            image: 3D numpy array
            target_shape: Hedef boyut (z, y, x)
            mode: Interpolation modu ('nearest', 'trilinear', 'bilinear')
            
        Returns:
            Reshaped image array
        """
        from scipy.ndimage import zoom
        
        # Zoom faktörlerini hesapla
        zoom_factors = [
            target_shape[i] / image.shape[i]
            for i in range(3)
        ]
        
        # Interpolation order
        order = 0 if mode == 'nearest' else 1 if mode == 'bilinear' else 3
        
        # Resize
        resized = zoom(image, zoom_factors, order=order, mode='constant', cval=0.0)
        
        return resized
    
    @staticmethod
    def pad_to_target(
        image: np.ndarray,
        target_shape: Tuple[int, int, int],
        mode: str = 'constant',
        constant_value: float = 0.0
    ) -> np.ndarray:
        """
        Görüntüyü padding ile hedef boyuta getir
        
        Args:
            image: 3D numpy array
            target_shape: Hedef boyut
            mode: Padding modu ('constant', 'edge', 'reflect')
            constant_value: Constant padding için değer
            
        Returns:
            Padded image array
        """
        from numpy import pad
        
        # Her eksen için padding miktarını hesapla
        pad_width = []
        for i in range(3):
            diff = target_shape[i] - image.shape[i]
            if diff > 0:
                pad_before = diff // 2
                pad_after = diff - pad_before
                pad_width.append((pad_before, pad_after))
            else:
                pad_width.append((0, 0))
        
        # Padding uygula
        padded = pad(image, pad_width, mode=mode, constant_values=constant_value)
        
        # Eğer hedef boyuttan büyükse crop et
        if padded.shape != target_shape:
            slices = tuple(slice(0, target_shape[i]) for i in range(3))
            padded = padded[slices]
        
        return padded

