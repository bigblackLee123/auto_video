"""
异步处理工具模块
提供批量处理、进度监控和异步任务管理功能
"""

import asyncio
import aiofiles
import logging
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from pathlib import Path
from typing import List, Callable, Any, Optional, Union, Dict
import psutil
from tqdm.asyncio import tqdm
import threading

class AsyncUtils:
    """异步处理工具类"""
    
    def __init__(self, max_workers: Optional[int] = None, 
                 use_processes: bool = False):
        """
        初始化异步工具
        
        Args:
            max_workers: 最大工作线程数，默认为CPU核心数
            use_processes: 是否使用进程池而不是线程池
        """
        self.max_workers = max_workers or min(8, psutil.cpu_count())
        self.use_processes = use_processes
        self.executor = None
        self._setup_executor()
        
    def _setup_executor(self):
        """设置执行器"""
        if self.use_processes:
            self.executor = ProcessPoolExecutor(max_workers=self.max_workers)
        else:
            self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
    
    async def process_files_batch(self, 
                                 file_paths: List[Union[str, Path]],
                                 process_func: Callable,
                                 batch_size: int = 4,
                                 show_progress: bool = True,
                                 **kwargs) -> List[Any]:
        """
        批量异步处理文件
        
        Args:
            file_paths: 文件路径列表
            process_func: 处理函数
            batch_size: 批处理大小
            show_progress: 是否显示进度条
            **kwargs: 传递给处理函数的额外参数
            
        Returns:
            处理结果列表
        """
        results = []
        total_files = len(file_paths)
        
        # 分批处理
        batches = [file_paths[i:i + batch_size] 
                  for i in range(0, total_files, batch_size)]
        
        if show_progress:
            progress_bar = tqdm(total=total_files, desc="处理文件")
        
        for batch in batches:
            # 创建任务列表
            tasks = []
            for file_path in batch:
                task = self.run_in_executor(process_func, file_path, **kwargs)
                tasks.append(task)
            
            # 等待批次完成
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果和异常
            for i, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    logging.error(f"处理文件失败 {batch[i]}: {result}")
                    results.append(None)
                else:
                    results.append(result)
                
                if show_progress:
                    progress_bar.update(1)
        
        if show_progress:
            progress_bar.close()
            
        return results
    
    async def run_in_executor(self, func: Callable, *args, **kwargs) -> Any:
        """
        在执行器中运行函数
        
        Args:
            func: 要执行的函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            函数执行结果
        """
        loop = asyncio.get_event_loop()
        
        # 包装函数以支持关键字参数
        def wrapper():
            return func(*args, **kwargs)
            
        return await loop.run_in_executor(self.executor, wrapper)
    
    async def monitor_memory_usage(self, 
                                  threshold_percent: float = 80.0,
                                  check_interval: float = 1.0) -> None:
        """
        监控内存使用情况
        
        Args:
            threshold_percent: 内存使用阈值百分比
            check_interval: 检查间隔（秒）
        """
        while True:
            memory = psutil.virtual_memory()
            if memory.percent > threshold_percent:
                logging.warning(f"内存使用率过高: {memory.percent:.1f}%")
                
                # 建议垃圾回收
                import gc
                gc.collect()
                
            await asyncio.sleep(check_interval)
    
    async def process_with_retry(self, 
                               func: Callable,
                               max_retries: int = 3,
                               delay: float = 1.0,
                               *args, **kwargs) -> Any:
        """
        带重试机制的函数执行
        
        Args:
            func: 要执行的函数
            max_retries: 最大重试次数
            delay: 重试延迟（秒）
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            函数执行结果
        """
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return await self.run_in_executor(func, *args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    logging.warning(f"第{attempt + 1}次尝试失败，{delay}秒后重试: {e}")
                    await asyncio.sleep(delay)
                    delay *= 2  # 指数退避
                else:
                    logging.error(f"所有尝试都失败了: {e}")
                    
        raise last_exception
    
    async def read_file_async(self, file_path: Union[str, Path]) -> bytes:
        """
        异步读取文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容
        """
        async with aiofiles.open(file_path, 'rb') as f:
            return await f.read()
    
    async def write_file_async(self, file_path: Union[str, Path], 
                              content: bytes) -> None:
        """
        异步写入文件
        
        Args:
            file_path: 文件路径
            content: 文件内容
        """
        # 确保目录存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
    
    def schedule_periodic_task(self, 
                              func: Callable,
                              interval: float,
                              *args, **kwargs) -> asyncio.Task:
        """
        调度周期性任务
        
        Args:
            func: 要执行的函数
            interval: 执行间隔（秒）
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            任务对象
        """
        async def periodic_wrapper():
            while True:
                try:
                    await self.run_in_executor(func, *args, **kwargs)
                except Exception as e:
                    logging.error(f"周期性任务执行失败: {e}")
                await asyncio.sleep(interval)
        
        return asyncio.create_task(periodic_wrapper())
    
    async def process_with_semaphore(self, 
                                   semaphore: asyncio.Semaphore,
                                   func: Callable,
                                   *args, **kwargs) -> Any:
        """
        使用信号量控制并发的函数执行
        
        Args:
            semaphore: 信号量对象
            func: 要执行的函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            函数执行结果
        """
        async with semaphore:
            return await self.run_in_executor(func, *args, **kwargs)
    
    def cleanup(self):
        """清理资源"""
        if self.executor:
            self.executor.shutdown(wait=True)
            self.executor = None

class ProgressTracker:
    """进度跟踪器"""
    
    def __init__(self, total: int, description: str = "处理中"):
        """
        初始化进度跟踪器
        
        Args:
            total: 总数量
            description: 描述信息
        """
        self.total = total
        self.current = 0
        self.description = description
        self.start_time = time.time()
        self.progress_bar = tqdm(total=total, desc=description)
        
    def update(self, amount: int = 1):
        """
        更新进度
        
        Args:
            amount: 增加的数量
        """
        self.current += amount
        self.progress_bar.update(amount)
        
    def set_description(self, description: str):
        """
        设置描述信息
        
        Args:
            description: 新的描述信息
        """
        self.description = description
        self.progress_bar.set_description(description)
        
    def get_eta(self) -> Optional[float]:
        """
        获取预估剩余时间
        
        Returns:
            预估剩余时间（秒）
        """
        if self.current == 0:
            return None
            
        elapsed = time.time() - self.start_time
        rate = self.current / elapsed
        remaining = self.total - self.current
        
        return remaining / rate if rate > 0 else None
    
    def close(self):
        """关闭进度条"""
        self.progress_bar.close()

class TaskManager:
    """异步任务管理器"""
    
    def __init__(self):
        """初始化任务管理器"""
        self.tasks: Dict[str, asyncio.Task] = {}
        self.results: Dict[str, Any] = {}
        
    def add_task(self, name: str, coro) -> None:
        """
        添加任务
        
        Args:
            name: 任务名称
            coro: 协程对象
        """
        task = asyncio.create_task(coro)
        self.tasks[name] = task
        
    async def wait_for_task(self, name: str) -> Any:
        """
        等待指定任务完成
        
        Args:
            name: 任务名称
            
        Returns:
            任务结果
        """
        if name not in self.tasks:
            raise ValueError(f"任务不存在: {name}")
            
        result = await self.tasks[name]
        self.results[name] = result
        return result
    
    async def wait_all(self) -> Dict[str, Any]:
        """
        等待所有任务完成
        
        Returns:
            所有任务的结果字典
        """
        if not self.tasks:
            return {}
            
        results = await asyncio.gather(*self.tasks.values(), return_exceptions=True)
        
        for (name, task), result in zip(self.tasks.items(), results):
            if isinstance(result, Exception):
                logging.error(f"任务 {name} 失败: {result}")
                self.results[name] = None
            else:
                self.results[name] = result
                
        return self.results
    
    def cancel_task(self, name: str) -> bool:
        """
        取消指定任务
        
        Args:
            name: 任务名称
            
        Returns:
            是否成功取消
        """
        if name in self.tasks:
            self.tasks[name].cancel()
            return True
        return False
    
    def cancel_all(self) -> None:
        """取消所有任务"""
        for task in self.tasks.values():
            task.cancel()
        self.tasks.clear()

# 全局异步工具实例
async_utils = AsyncUtils()