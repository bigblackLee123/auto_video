"""
MD5工具模块
提供视频文件MD5值修改功能
"""

import hashlib
import os
import random
import struct
from pathlib import Path
from typing import Optional, Union
import logging

class MD5Utils:
    """MD5处理工具类"""
    
    @staticmethod
    def calculate_md5(file_path: Union[str, Path]) -> str:
        """
        计算文件的MD5值
        
        Args:
            file_path: 文件路径
            
        Returns:
            MD5哈希值
        """
        hash_md5 = hashlib.md5()
        
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logging.error(f"计算MD5失败: {e}")
            return ""
    
    @staticmethod
    def modify_md5_by_metadata(file_path: Union[str, Path], 
                              output_path: Optional[Union[str, Path]] = None) -> bool:
        """
        通过修改元数据来改变文件MD5值
        
        Args:
            file_path: 源文件路径
            output_path: 输出文件路径，如果为None则覆盖原文件
            
        Returns:
            是否成功
        """
        try:
            import ffmpeg
            
            input_path = str(file_path)
            output_file = str(output_path) if output_path else input_path + "_temp"
            
            # 生成随机元数据
            random_comment = f"Generated_{random.randint(100000, 999999)}"
            random_title = f"Video_{random.randint(1000, 9999)}"
            
            # 使用FFmpeg添加元数据
            stream = ffmpeg.input(input_path)
            stream = ffmpeg.output(
                stream,
                output_file,
                **{
                    'metadata:g:0': f'title={random_title}',
                    'metadata:g:1': f'comment={random_comment}',
                    'metadata:g:2': f'creation_time={random.randint(1000000000, 2000000000)}',
                    'c': 'copy'  # 复制流而不重新编码
                }
            )
            
            ffmpeg.run(stream, overwrite_output=True, quiet=True)
            
            # 如果没有指定输出路径，替换原文件
            if output_path is None:
                os.replace(output_file, input_path)
                
            logging.info(f"MD5修改成功: {file_path}")
            return True
            
        except Exception as e:
            logging.error(f"MD5修改失败: {e}")
            return False
    
    @staticmethod
    def modify_md5_by_padding(file_path: Union[str, Path],
                             output_path: Optional[Union[str, Path]] = None,
                             padding_size: int = 1024) -> bool:
        """
        通过在文件末尾添加填充数据来改变MD5值
        
        Args:
            file_path: 源文件路径
            output_path: 输出文件路径
            padding_size: 填充数据大小（字节）
            
        Returns:
            是否成功
        """
        try:
            input_path = Path(file_path)
            output_file = Path(output_path) if output_path else input_path.with_suffix(f".modified{input_path.suffix}")
            
            # 生成随机填充数据
            padding_data = os.urandom(padding_size)
            
            # 复制原文件并添加填充
            with open(input_path, 'rb') as src, open(output_file, 'wb') as dst:
                dst.write(src.read())
                dst.write(padding_data)
            
            # 如果没有指定输出路径，替换原文件
            if output_path is None:
                input_path.unlink()
                output_file.rename(input_path)
                
            logging.info(f"MD5填充修改成功: {file_path}")
            return True
            
        except Exception as e:
            logging.error(f"MD5填充修改失败: {e}")
            return False
    
    @staticmethod
    def modify_md5_smart(file_path: Union[str, Path],
                        output_path: Optional[Union[str, Path]] = None,
                        method: str = "metadata") -> bool:
        """
        智能选择MD5修改方法
        
        Args:
            file_path: 源文件路径
            output_path: 输出文件路径
            method: 修改方法 ("metadata", "padding", "auto")
            
        Returns:
            是否成功
        """
        if method == "metadata":
            return MD5Utils.modify_md5_by_metadata(file_path, output_path)
        elif method == "padding":
            return MD5Utils.modify_md5_by_padding(file_path, output_path)
        elif method == "auto":
            # 先尝试元数据方法，失败则使用填充方法
            if MD5Utils.modify_md5_by_metadata(file_path, output_path):
                return True
            else:
                return MD5Utils.modify_md5_by_padding(file_path, output_path)
        else:
            logging.error(f"未知的MD5修改方法: {method}")
            return False
    
    @staticmethod
    def verify_md5_change(original_path: Union[str, Path], 
                         modified_path: Union[str, Path]) -> bool:
        """
        验证MD5值是否已改变
        
        Args:
            original_path: 原始文件路径
            modified_path: 修改后文件路径
            
        Returns:
            MD5值是否不同
        """
        original_md5 = MD5Utils.calculate_md5(original_path)
        modified_md5 = MD5Utils.calculate_md5(modified_path)
        
        return original_md5 != modified_md5 and original_md5 != "" and modified_md5 != ""