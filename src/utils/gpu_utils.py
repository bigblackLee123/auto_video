"""
GPU加速工具模块
提供GPU检测、内存管理和加速计算功能
"""

import os
import sys
import logging
import psutil
import time
from typing import Optional, List, Dict, Any, Tuple
import numpy as np

try:
    import cupy as cp
    import cupyx.scipy.ndimage as cp_ndimage
    CUPY_AVAILABLE = True
except ImportError:
    CUPY_AVAILABLE = False
    cp = None
    cp_ndimage = None

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

class GPUUtils:
    """GPU工具类 - 优化版本"""
    
    def __init__(self):
        """初始化GPU工具"""
        self.gpu_available = self._check_gpu_availability()
        self.gpu_devices = self._get_gpu_devices()
        self.current_device = 0 if self.gpu_available else None
        
        # 性能优化设置
        self.batch_size = 8
        self.memory_pool = None
        self.pinned_memory_pool = None
        
        if self.gpu_available:
            self._setup_memory_pools()
            self._warmup_gpu()
    
    def _setup_memory_pools(self):
        """设置内存池以提高性能"""
        try:
            # 设置内存池大小
            pool_size = 1024 * 1024 * 1024  # 1GB
            self.memory_pool = cp.get_default_memory_pool()
            self.pinned_memory_pool = cp.get_default_pinned_memory_pool()
            
            # 预分配一些内存
            self._preallocate_memory()
            
        except Exception as e:
            logging.warning(f"内存池设置失败: {e}")
    
    def _preallocate_memory(self):
        """预分配GPU内存以提高性能"""
        try:
            # 预分配一些常用大小的数组
            test_sizes = [(480, 640, 3), (720, 1280, 3), (1080, 1920, 3)]
            for size in test_sizes:
                _ = cp.zeros(size, dtype=cp.float32)
                _ = cp.zeros(size, dtype=cp.uint8)
            
            # 清理预分配的内存
            cp.get_default_memory_pool().free_all_blocks()
            
        except Exception as e:
            logging.warning(f"内存预分配失败: {e}")
    
    def _warmup_gpu(self):
        """GPU预热以提高性能"""
        try:
            # 执行一些简单的GPU操作来预热
            test_array = cp.random.random((100, 100, 3), dtype=cp.float32)
            for _ in range(10):
                _ = cp.sqrt(test_array)
                _ = cp.exp(test_array)
                _ = cp.sin(test_array)
            
            logging.info("GPU预热完成")
            
        except Exception as e:
            logging.warning(f"GPU预热失败: {e}")
    
    def _check_gpu_availability(self) -> bool:
        """检查GPU可用性"""
        if not CUPY_AVAILABLE:
            logging.warning("CuPy未安装，GPU加速不可用")
            return False
            
        try:
            # 尝试创建一个简单的GPU数组
            cp.array([1, 2, 3])
            return True
        except Exception as e:
            logging.warning(f"GPU不可用: {e}")
            return False
    
    def _get_gpu_devices(self) -> List[Dict[str, Any]]:
        """获取可用的GPU设备信息"""
        devices = []
        
        if not self.gpu_available:
            return devices
            
        try:
            device_count = cp.cuda.runtime.getDeviceCount()
            
            for i in range(device_count):
                with cp.cuda.Device(i):
                    try:
                        props = cp.cuda.runtime.getDeviceProperties(i)
                        memory_info = cp.cuda.runtime.memGetInfo()
                        
                        device_info = {
                            'id': i,
                            'name': props.get('name', f'GPU_{i}').decode('utf-8') if isinstance(props.get('name'), bytes) else f'GPU_{i}',
                            'compute_capability': f"{props.get('major', 0)}.{props.get('minor', 0)}",
                            'total_memory': memory_info[1],
                            'free_memory': memory_info[0],
                            'multiprocessor_count': props.get('multiProcessorCount', 0)
                        }
                    except Exception as e:
                        # 简化的设备信息
                        memory_info = cp.cuda.runtime.memGetInfo()
                        device_info = {
                            'id': i,
                            'name': f'CUDA_Device_{i}',
                            'compute_capability': 'Unknown',
                            'total_memory': memory_info[1],
                            'free_memory': memory_info[0],
                            'multiprocessor_count': 0
                        }
                    devices.append(device_info)
                    
        except Exception as e:
            logging.error(f"获取GPU设备信息失败: {e}")
            
        return devices
    
    def set_device(self, device_id: int) -> bool:
        """
        设置当前使用的GPU设备
        
        Args:
            device_id: GPU设备ID
            
        Returns:
            是否设置成功
        """
        if not self.gpu_available:
            logging.warning("GPU不可用，无法设置设备")
            return False
            
        try:
            if device_id >= len(self.gpu_devices):
                logging.error(f"无效的GPU设备ID: {device_id}")
                return False
                
            cp.cuda.Device(device_id).use()
            self.current_device = device_id
            logging.info(f"已设置GPU设备: {device_id}")
            return True
            
        except Exception as e:
            logging.error(f"设置GPU设备失败: {e}")
            return False
    
    def get_memory_info(self) -> Dict[str, int]:
        """
        获取当前GPU设备的内存信息
        
        Returns:
            内存信息字典 {'free': xxx, 'total': xxx, 'used': xxx}
        """
        if not self.gpu_available:
            return {'free': 0, 'total': 0, 'used': 0}
            
        try:
            free, total = cp.cuda.runtime.memGetInfo()
            used = total - free
            
            return {
                'free': free,
                'total': total,
                'used': used
            }
        except Exception as e:
            logging.error(f"获取GPU内存信息失败: {e}")
            return {'free': 0, 'total': 0, 'used': 0}
    
    def clear_memory(self) -> None:
        """清理GPU内存"""
        if self.gpu_available:
            try:
                cp.get_default_memory_pool().free_all_blocks()
                cp.get_default_pinned_memory_pool().free_all_blocks()
                logging.info("GPU内存已清理")
            except Exception as e:
                logging.error(f"GPU内存清理失败: {e}")
    
    def to_gpu(self, array: np.ndarray) -> Any:
        """
        将NumPy数组转换为GPU数组
        
        Args:
            array: NumPy数组
            
        Returns:
            GPU数组或原数组（如果GPU不可用）
        """
        if not self.gpu_available:
            return array
            
        try:
            return cp.asarray(array)
        except Exception as e:
            logging.error(f"数组转换到GPU失败: {e}")
            return array
    
    def to_cpu(self, gpu_array: Any) -> np.ndarray:
        """
        将GPU数组转换为NumPy数组
        
        Args:
            gpu_array: GPU数组
            
        Returns:
            NumPy数组
        """
        if not self.gpu_available or not hasattr(gpu_array, 'get'):
            return np.asarray(gpu_array)
            
        try:
            return gpu_array.get()
        except Exception as e:
            logging.error(f"数组转换到CPU失败: {e}")
            return np.asarray(gpu_array)
    
    def process_batch_gpu(self, images: List[np.ndarray], 
                         operations: List[str], 
                         params: Dict[str, Any] = None) -> List[np.ndarray]:
        """
        批量GPU处理图像
        
        Args:
            images: 图像列表
            operations: 操作列表 ['noise', 'resize', 'blur', etc.]
            params: 操作参数
            
        Returns:
            处理后的图像列表
        """
        if not self.gpu_available or not images:
            return images
            
        try:
            # 转换为GPU数组
            gpu_images = [self.to_gpu(img) for img in images]
            
            # 批量处理
            for operation in operations:
                if operation == 'noise':
                    intensity = params.get('noise_intensity', 0.1) if params else 0.1
                    gpu_images = self._batch_add_noise(gpu_images, intensity)
                elif operation == 'resize':
                    size = params.get('resize_size', (640, 480)) if params else (640, 480)
                    gpu_images = self._batch_resize(gpu_images, size)
                elif operation == 'blur':
                    kernel_size = params.get('blur_kernel', 5) if params else 5
                    gpu_images = self._batch_blur(gpu_images, kernel_size)
                elif operation == 'brightness':
                    factor = params.get('brightness_factor', 1.2) if params else 1.2
                    gpu_images = self._batch_adjust_brightness(gpu_images, factor)
            
            # 转换回CPU
            return [self.to_cpu(img) for img in gpu_images]
            
        except Exception as e:
            logging.error(f"批量GPU处理失败: {e}")
            return images
    
    def _batch_add_noise(self, gpu_images: List[Any], intensity: float) -> List[Any]:
        """批量添加噪声"""
        try:
            results = []
            for img in gpu_images:
                # 转换为float32
                img_float = img.astype(cp.float32)
                
                # 生成噪声
                noise = cp.random.normal(0, intensity * 255, img_float.shape, dtype=cp.float32)
                
                # 添加噪声
                noisy = img_float + noise
                noisy = cp.clip(noisy, 0, 255)
                
                results.append(noisy.astype(cp.uint8))
            
            return results
            
        except Exception as e:
            logging.error(f"批量噪声添加失败: {e}")
            return gpu_images
    
    def _batch_resize(self, gpu_images: List[Any], size: Tuple[int, int]) -> List[Any]:
        """批量缩放"""
        try:
            results = []
            for img in gpu_images:
                height, width = size[1], size[0]
                zoom_y = height / img.shape[0]
                zoom_x = width / img.shape[1]
                
                if len(img.shape) == 3:
                    zoom = [zoom_y, zoom_x, 1]
                else:
                    zoom = [zoom_y, zoom_x]
                    
                resized = cp_ndimage.zoom(img, zoom, order=1)
                results.append(resized)
            
            return results
            
        except Exception as e:
            logging.error(f"批量缩放失败: {e}")
            return gpu_images
    
    def _batch_blur(self, gpu_images: List[Any], kernel_size: int) -> List[Any]:
        """批量模糊"""
        try:
            results = []
            for img in gpu_images:
                # 使用高斯模糊
                blurred = cp_ndimage.gaussian_filter(img, sigma=kernel_size/3)
                results.append(blurred)
            
            return results
            
        except Exception as e:
            logging.error(f"批量模糊失败: {e}")
            return gpu_images
    
    def _batch_adjust_brightness(self, gpu_images: List[Any], factor: float) -> List[Any]:
        """批量调整亮度"""
        try:
            results = []
            for img in gpu_images:
                img_float = img.astype(cp.float32)
                adjusted = img_float * factor
                adjusted = cp.clip(adjusted, 0, 255)
                results.append(adjusted.astype(cp.uint8))
            
            return results
            
        except Exception as e:
            logging.error(f"批量亮度调整失败: {e}")
            return gpu_images
    
    def resize_image_gpu(self, image: np.ndarray, size: tuple, 
                        interpolation: int = cv2.INTER_LINEAR) -> np.ndarray:
        """
        使用GPU加速的图像缩放
        
        Args:
            image: 输入图像
            size: 目标尺寸 (width, height)
            interpolation: 插值方法
            
        Returns:
            缩放后的图像
        """
        if not self.gpu_available:
            # 降级到CPU处理
            return cv2.resize(image, size, interpolation=interpolation)
            
        try:
            gpu_image = self.to_gpu(image)
            
            # 使用CuPy的图像处理功能
            height, width = size[1], size[0]
            zoom_y = height / gpu_image.shape[0]
            zoom_x = width / gpu_image.shape[1]
            
            if len(gpu_image.shape) == 3:
                zoom = [zoom_y, zoom_x, 1]
            else:
                zoom = [zoom_y, zoom_x]
                
            resized = cp_ndimage.zoom(gpu_image, zoom, order=1)
            return self.to_cpu(resized)
            
        except Exception as e:
            logging.error(f"GPU图像缩放失败，降级到CPU: {e}")
            return cv2.resize(image, size, interpolation=interpolation)
    
    def add_noise_gpu(self, image: np.ndarray, intensity: float = 0.1) -> np.ndarray:
        """
        使用GPU加速的噪声添加
        
        Args:
            image: 输入图像
            intensity: 噪声强度
            
        Returns:
            添加噪声后的图像
        """
        if not self.gpu_available:
            # 降级到CPU处理
            noise = np.random.normal(0, intensity * 255, image.shape).astype(np.float32)
            noisy_image = image.astype(np.float32) + noise
            return np.clip(noisy_image, 0, 255).astype(np.uint8)
            
        try:
            gpu_image = self.to_gpu(image.astype(np.float32))
            
            # 在GPU上生成噪声
            noise = cp.random.normal(0, intensity * 255, gpu_image.shape, dtype=cp.float32)
            noisy_image = gpu_image + noise
            noisy_image = cp.clip(noisy_image, 0, 255)
            
            return self.to_cpu(noisy_image).astype(np.uint8)
            
        except Exception as e:
            logging.error(f"GPU噪声添加失败，降级到CPU: {e}")
            noise = np.random.normal(0, intensity * 255, image.shape).astype(np.float32)
            noisy_image = image.astype(np.float32) + noise
            return np.clip(noisy_image, 0, 255).astype(np.uint8)
    
    def get_system_info(self) -> Dict[str, Any]:
        """
        获取系统和GPU信息
        
        Returns:
            系统信息字典
        """
        info = {
            'gpu_available': self.gpu_available,
            'gpu_devices': self.gpu_devices,
            'current_device': self.current_device,
            'system_memory': psutil.virtual_memory().total,
            'system_memory_available': psutil.virtual_memory().available,
            'cpu_count': psutil.cpu_count(),
            'cupy_available': CUPY_AVAILABLE,
            'opencv_available': CV2_AVAILABLE
        }
        
        if self.gpu_available:
            info['gpu_memory'] = self.get_memory_info()
            
        return info
    
    def optimize_batch_size(self, image_size: tuple, 
                           memory_limit_gb: float = 2.0) -> int:
        """
        根据可用内存优化批处理大小
        
        Args:
            image_size: 图像尺寸 (height, width, channels)
            memory_limit_gb: 内存限制（GB）
            
        Returns:
            建议的批处理大小
        """
        if not self.gpu_available:
            # CPU模式下保守估计
            return max(1, int(memory_limit_gb * 0.5))
            
        try:
            memory_info = self.get_memory_info()
            available_memory = memory_info['free'] * 0.8  # 留80%的内存使用
            
            # 估算单个图像占用内存（包括处理过程中的临时数组）
            h, w, c = image_size
            bytes_per_image = h * w * c * 4 * 3  # float32 * 处理倍数
            
            max_batch_size = int(available_memory / bytes_per_image)
            return max(1, min(max_batch_size, 32))  # 限制最大批次为32
            
        except Exception as e:
            logging.error(f"批处理大小优化失败: {e}")
            return 4  # 默认值

# 全局GPU工具实例
gpu_utils = GPUUtils()