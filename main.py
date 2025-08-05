"""
视频自动编辑系统 - 主程序入口
支持命令行和图形界面两种操作模式
"""

import argparse
import asyncio
import logging
import sys
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from config.settings import ConfigManager
from src.video_processor import VideoProcessor

def setup_logging(log_level: str = "INFO") -> None:
    """
    设置日志配置
    
    Args:
        log_level: 日志级别
    """
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('video_processor.log', encoding='utf-8')
        ]
    )

def print_banner():
    """打印程序横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                   视频自动编辑系统 v1.0                        ║
    ║                  Video Auto Edit System                      ║
    ║                                                              ║
    ║  功能: 视频裁切、边框添加、噪声插帧、纹理遮盖、MD5修改           ║
    ║  支持: GPU加速、异步处理、批量操作、GUI界面                     ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

def create_argument_parser() -> argparse.ArgumentParser:
    """
    创建命令行参数解析器
    
    Returns:
        参数解析器
    """
    parser = argparse.ArgumentParser(
        description='视频自动编辑系统 - 支持裁切、边框、噪声、纹理等效果',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 处理单个视频
  python main.py -i input.mp4 -o output.mp4
  
  # 批量处理
  python main.py -i *.mp4 -o ./output/
  
  # 使用自定义配置
  python main.py -i input.mp4 -o output.mp4 -c my_config.json
  
  # 启用特定效果
  python main.py -i input.mp4 -o output.mp4 --crop --border --noise
  
  # GUI模式
  python main.py --gui
        """
    )
    
    # 输入输出参数
    parser.add_argument('-i', '--input', 
                       nargs='+', 
                       help='输入视频文件路径（支持多个文件）')
    
    parser.add_argument('-o', '--output',
                       help='输出路径（文件或目录）')
    
    # 配置参数
    parser.add_argument('-c', '--config',
                       help='配置文件路径')
    
    # 效果开关
    parser.add_argument('--crop', action='store_true',
                       help='启用裁切效果')
    
    parser.add_argument('--border', action='store_true',
                       help='启用边框效果')
    
    parser.add_argument('--noise', action='store_true',
                       help='启用噪声插帧')
    
    parser.add_argument('--texture', action='store_true',
                       help='启用纹理遮盖')
    
    parser.add_argument('--md5', action='store_true',
                       help='启用MD5修改')
    
    # 处理参数
    parser.add_argument('--gpu', action='store_true',
                       help='启用GPU加速')
    
    parser.add_argument('--async-mode', action='store_true',
                       help='启用异步处理模式')
    
    parser.add_argument('--workers', type=int, default=4,
                       help='工作线程数量')
    
    parser.add_argument('--batch-size', type=int, default=4,
                       help='批处理大小')
    
    # 其他参数
    parser.add_argument('--gui', action='store_true',
                       help='启动图形用户界面')
    
    parser.add_argument('--preview', action='store_true',
                       help='预览模式（不保存文件）')
    
    parser.add_argument('--log-level', 
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO',
                       help='日志级别')
    
    parser.add_argument('--version', action='version', version='%(prog)s 1.0.0')
    
    return parser

def validate_arguments(args: argparse.Namespace) -> bool:
    """
    验证命令行参数
    
    Args:
        args: 解析后的参数
        
    Returns:
        是否验证通过
    """
    if args.gui:
        return True
    
    if not args.input:
        print("错误: 必须指定输入文件 (-i/--input)")
        return False
    
    if not args.output and not args.preview:
        print("错误: 必须指定输出路径 (-o/--output) 或启用预览模式 (--preview)")
        return False
    
    # 检查输入文件是否存在
    for input_file in args.input:
        if not Path(input_file).exists():
            print(f"错误: 输入文件不存在: {input_file}")
            return False
    
    return True

def create_config_from_args(args: argparse.Namespace, 
                          base_config: ConfigManager) -> ConfigManager:
    """
    根据命令行参数创建配置
    
    Args:
        args: 命令行参数
        base_config: 基础配置
        
    Returns:
        更新后的配置
    """
    # 更新效果配置
    if args.crop:
        base_config.set('effects.crop.enabled', True)
    
    if args.border:
        base_config.set('effects.border.enabled', True)
    
    if args.noise:
        base_config.set('effects.noise_frame.enabled', True)
    
    if args.texture:
        base_config.set('effects.texture_overlay.enabled', True)
    
    if args.md5:
        base_config.set('md5_modification.enabled', True)
    
    # 更新处理配置
    if args.gpu:
        base_config.set('gpu_acceleration.enabled', True)
    
    if args.workers:
        base_config.set('async_processing.max_workers', args.workers)
    
    if args.batch_size:
        base_config.set('async_processing.batch_size', args.batch_size)
    
    return base_config

async def process_videos_async(processor: VideoProcessor,
                             input_files: List[str],
                             output_path: str,
                             preview_mode: bool = False) -> None:
    """
    异步处理视频文件
    
    Args:
        processor: 视频处理器
        input_files: 输入文件列表
        output_path: 输出路径
        preview_mode: 预览模式
    """
    def progress_callback(progress: float, current: int, total: int):
        """进度回调函数"""
        percent = progress * 100
        bar_length = 50
        filled_length = int(bar_length * progress)
        bar = '█' * filled_length + '-' * (bar_length - filled_length)
        
        stats = processor.get_processing_stats()
        fps = stats.get('fps', 0)
        eta = stats.get('eta', 0)
        
        print(f'\r进度: |{bar}| {percent:.1f}% ({current}/{total}) '
              f'FPS: {fps:.1f} ETA: {eta:.1f}s', end='', flush=True)
    
    try:
        if len(input_files) == 1 and not Path(output_path).is_dir():
            # 单文件处理
            success = await asyncio.get_event_loop().run_in_executor(
                None, processor.process_video, input_files[0], output_path, progress_callback
            )
            
            if success:
                print(f"\n✅ 处理完成: {output_path}")
            else:
                print(f"\n❌ 处理失败: {input_files[0]}")
        else:
            # 批量处理
            results = await processor.process_videos_async(
                input_files, output_path, progress_callback
            )
            
            success_count = sum(results)
            print(f"\n📊 批量处理完成: {success_count}/{len(results)} 个文件成功")
            
            # 显示详细结果
            for i, (input_file, success) in enumerate(zip(input_files, results)):
                status = "✅" if success else "❌"
                print(f"  {status} {Path(input_file).name}")
    
    except Exception as e:
        print(f"\n❌ 处理过程中出现错误: {e}")
        logging.error(f"异步处理失败: {e}")

def run_gui_mode():
    """运行GUI模式"""
    try:
        from src.gui.interface import VideoEditGUI
        
        app = VideoEditGUI()
        app.run()
        
    except ImportError as e:
        print("❌ GUI依赖未安装，请运行: pip install customtkinter")
        logging.error(f"GUI导入失败: {e}")
    except Exception as e:
        print(f"❌ GUI启动失败: {e}")
        logging.error(f"GUI运行失败: {e}")

def preview_effects(processor: VideoProcessor, input_file: str):
    """预览效果"""
    try:
        import cv2
        
        # 读取第一帧作为预览
        cap = cv2.VideoCapture(input_file)
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            print(f"❌ 无法读取视频文件: {input_file}")
            return
        
        # 生成预览
        previews = processor.preview_effects(frame, ['crop', 'border', 'noise', 'texture', 'all'])
        
        # 显示预览窗口
        for effect_name, preview_frame in previews.items():
            cv2.imshow(f"预览 - {effect_name}", preview_frame)
        
        print("按任意键关闭预览窗口...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        
    except Exception as e:
        print(f"❌ 预览失败: {e}")
        logging.error(f"预览错误: {e}")

async def main():
    """主函数"""
    # 打印横幅
    print_banner()
    
    # 解析命令行参数
    parser = create_argument_parser()
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.log_level)
    
    # GUI模式
    if args.gui:
        run_gui_mode()
        return
    
    # 验证参数
    if not validate_arguments(args):
        parser.print_help()
        sys.exit(1)
    
    try:
        # 加载配置
        config_path = args.config if args.config else None
        config = ConfigManager(config_path)
        
        # 根据命令行参数更新配置
        config = create_config_from_args(args, config)
        
        # 创建视频处理器
        processor = VideoProcessor(config)
        
        # 显示系统信息
        gpu_info = processor.gpu_utils.get_system_info()
        print(f"\n📋 系统信息:")
        print(f"  GPU可用: {'是' if gpu_info['gpu_available'] else '否'}")
        print(f"  CPU核心数: {gpu_info['cpu_count']}")
        print(f"  工作线程数: {config.get('async_processing.max_workers')}")
        
        if gpu_info['gpu_available']:
            print(f"  GPU设备数: {len(gpu_info['gpu_devices'])}")
            for i, device in enumerate(gpu_info['gpu_devices']):
                print(f"    GPU {i}: {device['name']}")
        
        # 预览模式
        if args.preview:
            preview_effects(processor, args.input[0])
            return
        
        # 开始处理
        print(f"\n🚀 开始处理 {len(args.input)} 个文件...")
        
        if args.async_mode:
            await process_videos_async(processor, args.input, args.output)
        else:
            # 同步处理
            for input_file in args.input:
                output_file = args.output
                if Path(output_file).is_dir():
                    output_file = Path(output_file) / f"{Path(input_file).stem}_processed{Path(input_file).suffix}"
                
                def progress_callback(progress: float, current: int, total: int):
                    percent = progress * 100
                    bar_length = 50
                    filled_length = int(bar_length * progress)
                    bar = '█' * filled_length + '-' * (bar_length - filled_length)
                    print(f'\r进度: |{bar}| {percent:.1f}% ({current}/{total})', end='', flush=True)
                
                success = processor.process_video(input_file, output_file, progress_callback)
                
                if success:
                    print(f"\n✅ 处理完成: {output_file}")
                else:
                    print(f"\n❌ 处理失败: {input_file}")
        
        # 显示处理统计
        stats = processor.get_processing_stats()
        print(f"\n📈 处理统计:")
        print(f"  总处理时间: {stats['elapsed_time']:.2f}秒")
        print(f"  平均FPS: {stats['fps']:.2f}")
        print(f"  处理帧数: {stats['processed_frames']}")
        
        # 清理资源
        processor.cleanup()
        
    except KeyboardInterrupt:
        print("\n⏹️  用户中断处理")
    except Exception as e:
        print(f"\n❌ 程序执行失败: {e}")
        logging.error(f"主程序异常: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # 运行主程序
    if sys.platform == "win32":
        # Windows下需要设置事件循环策略
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    asyncio.run(main())