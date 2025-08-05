"""
视频自动编辑系统核心模块
提供视频处理、效果应用和GPU加速功能
"""

from .video_processor import VideoProcessor
from .effects import *
from .utils import *

__version__ = "1.0.0"
__author__ = "Video Auto Edit Team"

__all__ = [
    'VideoProcessor',
    'CropEffect',
    'BorderEffect', 
    'NoiseEffect',
    'TextureEffect',
    'MD5Utils',
    'GPUUtils',
    'AsyncUtils'
]