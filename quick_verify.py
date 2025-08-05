#!/usr/bin/env python
"""
系统快速验证脚本
验证视频自动编辑系统的基本功能
"""

import sys
import logging
from pathlib import Path

def test_imports():
    """测试模块导入"""
    print("🔍 测试模块导入...")
    
    try:
        # 测试核心模块
        from config.settings import ConfigManager
        print("  ✅ ConfigManager")
        
        from src.video_processor import VideoProcessor
        print("  ✅ VideoProcessor")
        
        from src.utils.gpu_utils import GPUUtils
        print("  ✅ GPUUtils")
        
        from src.effects.crop import CropEffect
        from src.effects.border import BorderEffect
        from src.effects.noise import NoiseEffect
        from src.effects.texture import TextureEffect
        print("  ✅ Effects modules")
        
        # 测试GPU
        gpu_utils = GPUUtils()
        if gpu_utils.gpu_available:
            print("  ✅ GPU加速可用")
            devices = gpu_utils.gpu_devices
            if devices:
                print(f"     GPU: {devices[0]['name']}")
                print(f"     内存: {devices[0]['total_memory'] // 1024 // 1024} MB")
        else:
            print("  ⚠️ GPU不可用，将使用CPU")
        
        # 测试GUI
        try:
            from src.gui.interface import VideoEditGUI
            print("  ✅ GUI界面可用")
        except ImportError as e:
            print(f"  ⚠️ GUI不可用: {e}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 导入失败: {e}")
        return False

def test_config():
    """测试配置系统"""
    print("\n⚙️ 测试配置系统...")
    
    try:
        from config.settings import ConfigManager
        
        config_manager = ConfigManager()
        config = config_manager.config
        
        # 检查关键配置项
        required_sections = [
            "video_processing",
            "effects",
            "performance",
            "gpu_settings"
        ]
        
        for section in required_sections:
            if section in config:
                print(f"  ✅ 配置节: {section}")
            else:
                print(f"  ❌ 缺少配置节: {section}")
                return False
        
        return True
        
    except Exception as e:
        print(f"  ❌ 配置测试失败: {e}")
        return False

def test_video_processor():
    """测试视频处理器"""
    print("\n🎬 测试视频处理器...")
    
    try:
        from config.settings import ConfigManager
        from src.video_processor import VideoProcessor
        
        config_manager = ConfigManager()
        processor = VideoProcessor(config_manager.config)
        
        print("  ✅ 视频处理器初始化成功")
        
        # 检查GPU状态
        if processor.gpu_utils.gpu_available:
            print("  ✅ GPU加速已启用")
        else:
            print("  ⚠️ 使用CPU处理")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 视频处理器测试失败: {e}")
        return False

def check_directories():
    """检查目录结构"""
    print("\n📁 检查目录结构...")
    
    required_dirs = [
        "config",
        "src",
        "src/effects",
        "src/utils",
        "src/gui",
        "input",
        "output",
        "assets",
        "assets/temp"
    ]
    
    all_exists = True
    for dir_path in required_dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"  ✅ {dir_path}/")
        else:
            print(f"  ❌ 缺少目录: {dir_path}/")
            all_exists = False
    
    return all_exists

def check_dependencies():
    """检查依赖包"""
    print("\n📦 检查依赖包...")
    
    required_packages = [
        ("cv2", "OpenCV"),
        ("numpy", "NumPy"),
        ("yaml", "PyYAML"),
        ("tqdm", "tqdm"),
        ("psutil", "psutil"),
        ("aiofiles", "aiofiles"),
        ("ffmpeg", "ffmpeg-python")
    ]
    
    optional_packages = [
        ("cupy", "CuPy (GPU加速)"),
        ("customtkinter", "CustomTkinter (GUI)")
    ]
    
    all_required = True
    
    # 检查必需包
    for package, name in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {name}")
        except ImportError:
            print(f"  ❌ 缺少: {name}")
            all_required = False
    
    # 检查可选包
    for package, name in optional_packages:
        try:
            __import__(package)
            print(f"  ✅ {name}")
        except ImportError:
            print(f"  ⚠️ 可选: {name}")
    
    return all_required

def main():
    """主验证函数"""
    print("🎯 视频自动编辑系统 - 快速验证")
    print("=" * 60)
    
    # 设置简单日志
    logging.basicConfig(level=logging.ERROR)
    
    tests = [
        ("目录结构", check_directories),
        ("依赖包", check_dependencies), 
        ("模块导入", test_imports),
        ("配置系统", test_config),
        ("视频处理器", test_video_processor)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"  ❌ {test_name}测试异常: {e}")
            results.append((test_name, False))
    
    # 总结
    print("\n" + "=" * 60)
    print("📊 验证结果总结:")
    print("-" * 30)
    
    passed = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总计: {passed}/{len(results)} 项测试通过")
    
    if passed == len(results):
        print("\n🎉 所有测试通过！系统可以正常使用。")
        print("\n💡 使用方法:")
        print("  - GUI界面: python main.py --gui")
        print("  - 命令行: python main.py -i input.mp4 -o output.mp4 --gpu")
        print("  - 批处理: run_gui.bat 或 run_cli.bat")
    else:
        print(f"\n⚠️ 有 {len(results) - passed} 项测试失败，请检查相关配置。")
        print("\n🔧 建议操作:")
        print("  - 运行 setup.bat 进行初始化")
        print("  - 安装缺失的依赖包")
        print("  - 检查Python环境配置")

if __name__ == "__main__":
    main()