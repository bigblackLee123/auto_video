@echo off
title 视频自动编辑系统 - 命令行模式
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                   视频自动编辑系统 v1.0                       ║
echo ║                  Video Auto Edit System                     ║
echo ║                                                            ║
echo ║  功能: 视频裁切、边框添加、噪声插帧、纹理遮盖、MD5修改        ║
echo ║  支持: GPU加速、异步处理、批量操作                           ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 📋 命令行使用说明：
echo.
echo 基本用法：
echo   python main.py -i input.mp4 -o output.mp4
echo.
echo 高级选项：
echo   --gpu              启用GPU加速
echo   --async            启用异步处理  
echo   --workers N        设置处理线程数
echo   --batch-size N     设置批处理大小
echo   --crop x,y,w,h     设置裁切参数
echo   --border N         设置边框宽度
echo   --noise N          设置噪声强度
echo   --texture          启用纹理遮盖
echo   --md5              修改MD5值
echo.
echo 示例命令：
echo   python main.py -i video.mp4 -o output.mp4 --gpu --crop 50,50,800,600
echo   python main.py -i *.mp4 -o ./output/ --gpu --batch-size 16
echo.
echo ============================================================
echo.

:menu
echo 请选择操作：
echo   1. 处理单个视频文件
echo   2. 批量处理视频文件  
echo   3. 查看帮助信息
echo   4. 运行性能测试
echo   5. 退出
echo.
set /p choice=请输入选项 (1-5): 

if "%choice%"=="1" goto single_file
if "%choice%"=="2" goto batch_process
if "%choice%"=="3" goto show_help
if "%choice%"=="4" goto performance_test
if "%choice%"=="5" goto exit
echo 无效选项，请重新选择
goto menu

:single_file
echo.
echo 📁 单文件处理模式
set /p input_file=请输入视频文件路径: 
set /p output_file=请输入输出文件路径: 
echo.
echo 🚀 开始处理...
python main.py -i "%input_file%" -o "%output_file%" --gpu
echo.
goto menu

:batch_process
echo.
echo 📦 批量处理模式
echo 将处理 input 文件夹中的所有视频文件
echo 结果保存到 output 文件夹
echo.
echo 🚀 开始批量处理...
python main.py -i input/*.mp4 -o output/ --gpu --batch-size 16
echo.
goto menu

:show_help
echo.
echo 📖 详细帮助信息
python main.py --help
echo.
goto menu

:performance_test
echo.
echo ⚡ 运行GPU性能测试...
python test_gpu_compute.py
echo.
goto menu

:exit
echo.
echo 👋 感谢使用视频自动编辑系统！
echo.
pause
exit