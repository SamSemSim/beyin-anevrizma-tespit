"""
DICOM görüntülerini yüklemek için SimpleITK kullanarak loader modülü
"""
import warnings
warnings.filterwarnings('ignore')  # SimpleITK uyarılarını bastır

import os
import SimpleITK as sitk
import numpy as np
from typing import List, Tuple, Optional
import pydicom


class DICOMLoader:
    """DICOM görüntülerini yüklemek ve organize etmek için sınıf"""
    
    def __init__(self, dicom_dir: str):
        """
        Args:
            dicom_dir: DICOM dosyalarının bulunduğu dizin
        """
        self.dicom_dir = dicom_dir
        self.dicom_files = []
        self._load_dicom_files()
    
    def _load_dicom_files(self):
        """DICOM dosyalarını bul ve sırala"""
        if not os.path.exists(self.dicom_dir):
            raise ValueError(f"Dizin bulunamadı: {self.dicom_dir}")
        
        # .IMA dosyalarını bul
        self.dicom_files = [
            os.path.join(self.dicom_dir, f) 
            for f in os.listdir(self.dicom_dir) 
            if f.endswith('.IMA')
        ]
        
        # Instance Number'a göre sırala
        self.dicom_files.sort(key=self._get_instance_number)
        
        print(f"Toplam {len(self.dicom_files)} DICOM dosyası bulundu")
    
    def _get_instance_number(self, filepath: str) -> int:
        """DICOM dosyasından Instance Number'ı al"""
        try:
            ds = pydicom.dcmread(filepath, stop_before_pixels=True)
            return int(getattr(ds, 'InstanceNumber', 0))
        except:
            return 0
    
    def load_series(self) -> Tuple[np.ndarray, dict]:
        """
        Tüm DICOM serisini yükle
        
        Returns:
            image_array: 3D numpy array (z, y, x)
            metadata: Görüntü metadata bilgileri
        """
        if not self.dicom_files:
            raise ValueError("DICOM dosyası bulunamadı")
        
        # SimpleITK ile seriyi yükle
        reader = sitk.ImageSeriesReader()
        reader.SetFileNames(self.dicom_files)
        
        try:
            image = reader.Execute()
        except Exception as e:
            # Alternatif yöntem: tek tek yükle
            print(f"ImageSeriesReader hatası: {e}")
            print("Alternatif yöntemle yükleniyor...")
            image = self._load_series_alternative()
        
        # NumPy array'e çevir
        image_array = sitk.GetArrayFromImage(image)
        
        # Metadata topla
        metadata = {
            'spacing': image.GetSpacing(),
            'origin': image.GetOrigin(),
            'direction': image.GetDirection(),
            'size': image.GetSize(),
            'pixel_type': image.GetPixelIDTypeAsString()
        }
        
        # DICOM metadata bilgileri
        try:
            first_ds = pydicom.dcmread(self.dicom_files[0])
            metadata['patient_id'] = getattr(first_ds, 'PatientID', 'Unknown')
            metadata['study_date'] = getattr(first_ds, 'StudyDate', 'Unknown')
            metadata['modality'] = getattr(first_ds, 'Modality', 'Unknown')
            metadata['series_description'] = getattr(first_ds, 'SeriesDescription', 'Unknown')
        except:
            pass
        
        print(f"Görüntü yüklendi: Shape={image_array.shape}, Spacing={metadata['spacing']}")
        
        return image_array, metadata
    
    def _load_series_alternative(self) -> sitk.Image:
        """Alternatif yükleme yöntemi: dosyaları tek tek yükle ve birleştir"""
        images = []
        spacings = []
        
        for filepath in self.dicom_files:
            try:
                image = sitk.ReadImage(filepath)
                images.append(image)
                spacings.append(image.GetSpacing())
            except Exception as e:
                print(f"Uyarı: {filepath} yüklenemedi: {e}")
                continue
        
        if not images:
            raise ValueError("Hiçbir DICOM dosyası yüklenemedi")
        
        # Tüm görüntüleri birleştir
        combined = sitk.JoinSeries(images)
        
        # Spacing'i ayarla (ortalamayı al)
        avg_spacing = np.mean(spacings, axis=0)
        combined.SetSpacing(avg_spacing)
        
        return combined
    
    def get_single_slice(self, slice_idx: int) -> Tuple[np.ndarray, dict]:
        """
        Tek bir slice yükle
        
        Args:
            slice_idx: Slice indeksi
            
        Returns:
            slice_array: 2D numpy array
            metadata: Slice metadata bilgileri
        """
        if slice_idx < 0 or slice_idx >= len(self.dicom_files):
            raise ValueError(f"Geçersiz slice indeksi: {slice_idx}")
        
        image = sitk.ReadImage(self.dicom_files[slice_idx])
        slice_array = sitk.GetArrayFromImage(image)
        
        # 2D array ise direkt döndür, 3D ise ilk slice'ı al
        if len(slice_array.shape) == 3:
            slice_array = slice_array[0]
        
        metadata = {
            'spacing': image.GetSpacing(),
            'origin': image.GetOrigin(),
            'direction': image.GetDirection(),
            'filepath': self.dicom_files[slice_idx]
        }
        
        return slice_array, metadata

