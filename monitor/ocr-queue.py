import easyocr
import os
from pathlib import Path
from collections import deque
import threading
import time
from datetime import datetime

# 输出文件路径
OUTPUT_FILE_PATH = r"F:\Users\Administrator\Desktop\test.txt"

class TextQueue:
    """文本队列类，用于存储OCR 识别结果的纯文本内容"""

    def __init__(self, max_size=3, queue_id=1, timeout_seconds=3):
        """
        初始化文本队列

        Args:
            max_size (int): 队列最大容量，默认为 3
            queue_id (int): 队列 ID，用于标识不同的队列
            timeout_seconds (int): 超时秒数，默认 3 秒
        """
        self.queue = deque(maxlen=max_size)
        self.max_size = max_size
        self.queue_id = queue_id
        self.timeout_seconds = timeout_seconds
        self.output_count = 0  # 记录输出次数
        self.is_waiting_confirmation = False  # 是否正在等待确认
        self.next_queue = None  # 下一个队列的引用
        self.last_add_time = None  # 最后添加时间
        self.timer_thread = None  # 超时定时器线程
        self.timer_active = False  # 定时器是否激活
        self.processed_files = []  # 记录该队列处理的图片文件路径

    def add_text(self, text, file_path=None):
        """
        向队列中添加纯文本内容

        Args:
            text (str): 识别到的纯文本内容
            file_path (str): 可选，产生该文本的图片文件路径
        """
        if text.strip():  # 只有非空文本才添加
            # 检查添加前队列是否已满
            was_full = len(self.queue) == self.max_size

            self.queue.append(text.strip())
            self.last_add_time = datetime.now()

            # 记录对应的图片文件路径
            if file_path:
                self.processed_files.append(file_path)

            print(f"✓ 队列{self.queue_id}: 文本已添加 ({len(self.queue)}/{self.max_size})")

            # 重置超时定时器
            self.reset_timer()

            # 如果队列刚变满，立即输出队列内容
            if len(self.queue) == self.max_size and not was_full:
                self.output_immediately()
        else:
            print("× 空文本，未添加到队列")

    def reset_timer(self):
        """重置超时定时器"""
        # 取消现有定时器
        self.timer_active = False
        if self.timer_thread and self.timer_thread.is_alive():
            self.timer_thread.join(timeout=0.1)

        # 启动新的定时器（仅当队列不为空且不在等待状态时）
        if self.queue and not self.is_waiting_confirmation:
            self.timer_active = True
            self.timer_thread = threading.Thread(target=self.timeout_check, daemon=True)
            self.timer_thread.start()

    def timeout_check(self):
        """超时检查函数"""
        while self.timer_active and self.last_add_time:
            time.sleep(0.1)  # 短暂休眠以减少 CPU 占用
            elapsed_time = (datetime.now() - self.last_add_time).total_seconds()

            if elapsed_time >= self.timeout_seconds and self.timer_active:
                # 超时，自动发送队列内容
                print(f"\n 队列{self.queue_id}: 超时{self.timeout_seconds}秒，自动发送内容")
                self.output_due_to_timeout()
                break

    def output_immediately(self):
        """立即输出队列内容（队列满时）"""
        self.send_for_processing(immediate=True)

    def output_due_to_timeout(self):
        """因超时而输出队列内容"""
        if self.queue and not self.is_waiting_confirmation:
            self.send_for_processing(timeout=True)

    def send_for_processing(self, immediate=False, timeout=False):
        """发送队列内容给下一功能处理"""
        self.output_count += 1
        self.is_waiting_confirmation = True
        self.timer_active = False  # 停止定时器

        reason = "队列满" if immediate else ("超时" if timeout else "手动")
        print(f"\n{'='*20} 队列{self.queue_id}{reason}时输出 #{self.output_count} {'='*20}")
        self.display_queue_contents()

        # 保存队列内容到文件
        self.save_queue_to_file(reason)

        print("↑↑↑ 已发送给下一功能处理，请等待确认...")
        print("="*60)

    def save_queue_to_file(self, reason):
        """将队列内容保存到指定文件"""
        try:
            # 确保目录存在
            output_dir = os.path.dirname(OUTPUT_FILE_PATH)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)

            # 追加写入文件
            with open(OUTPUT_FILE_PATH, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"\n{'='*50}\n")
                f.write(f"队列{self.queue_id} - {reason}时输出 #{self.output_count}\n")
                f.write(f"时间：{timestamp}\n")
                f.write(f"{'='*50}\n")

                if self.queue:
                    f.write(f"队列内容 (共{len(self.queue)}项):\n")
                    f.write("-" * 30 + "\n")
                    for i, text in enumerate(self.queue, 1):
                        f.write(f"{i}. {text}\n")
                else:
                    f.write("队列为空\n")

                f.write(f"{'='*50}\n\n")

            print(f"队列内容已保存到：{OUTPUT_FILE_PATH}")

        except Exception as e:
            print(f"保存文件时出错：{str(e)}")

    def confirm_received(self):
        """确认收到处理结果，销毁队列"""
        if self.is_waiting_confirmation:
            print(f"✓ 队列{self.queue_id}: 确认收到，队列即将销毁")
            self.is_waiting_confirmation = False
            # 如果有下一个队列，将其设为当前处理队列
            if self.next_queue:
                print(f" 切换到队列{self.next_queue.queue_id}继续处理")
            print("="*60)
            return True
        else:
            print(f"队列{self.queue_id}: 当前没有等待确认的队列")
            return False

    def set_next_queue(self, next_queue):
        """设置下一个队列"""
        self.next_queue = next_queue

    def get_all_texts(self):
        """获取队列中所有文本"""
        return list(self.queue)

    def display_queue_contents(self):
        """显示队列内容"""
        if not self.queue:
            print("队列为空")
            return

        print(f"队列{self.queue_id}内容 (共{len(self.queue)}项):")
        print("-" * 40)
        for i, text in enumerate(self.queue, 1):
            preview = text[:100] + "..." if len(text) > 100 else text
            print(f"{i}. {preview}")

    def is_full(self):
        """检查队列是否已满"""
        return len(self.queue) >= self.max_size

    def is_waiting(self):
        """检查是否正在等待确认"""
        return self.is_waiting_confirmation

    def destroy(self):
        """销毁队列并删除对应的图片文件"""
        self.timer_active = False

        # 删除该队列处理的所有图片文件
        if self.processed_files:
            print(f"\n 开始删除队列{self.queue_id}对应的图片文件...")
            for file_path in self.processed_files:
                try:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                        print(f"  ✓ 已删除：{file_path}")
                    else:
                        print(f"  - 文件不存在：{file_path}")
                except Exception as e:
                    print(f"  × 删除失败 {file_path}: {str(e)}")
            print(f" 共删除 {len(self.processed_files)} 个图片文件\n")

        self.queue.clear()
        self.next_queue = None
        print(f"✗ 队列{self.queue_id}已销毁")

class QueueManager:
    """队列管理器，负责创建和管理多个队列"""

    def __init__(self, max_size=3, timeout_seconds=3):
        self.max_size = max_size
        self.timeout_seconds = timeout_seconds
        self.current_queue = None
        self.all_queues = []
        self.queue_counter = 0

    def get_current_queue(self):
        """获取当前活动队列，如果不存在则创建新队列"""
        if not self.current_queue:
            self.create_new_queue()
        return self.current_queue

    def create_new_queue(self):
        """创建新的队列"""
        self.queue_counter += 1
        new_queue = TextQueue(
            max_size=self.max_size,
            queue_id=self.queue_counter,
            timeout_seconds=self.timeout_seconds
        )

        # 建立队列链接
        if self.current_queue:
            self.current_queue.set_next_queue(new_queue)

        self.current_queue = new_queue
        self.all_queues.append(new_queue)
        print(f" 创建新队列{new_queue.queue_id}")
        return new_queue

    def handle_queue_full(self, full_queue):
        """处理队列满的情况"""
        print(f"队列{full_queue.queue_id}已满，创建新队列继续处理")
        self.create_new_queue()

def simulate_external_processing(queue_manager):
    """模拟外部处理功能 - 2 秒后自动返回确认"""
    while True:
        # 查找正在等待确认的队列
        waiting_queue = None
        for queue in queue_manager.all_queues:
            if queue.is_waiting():
                waiting_queue = queue
                break

        if waiting_queue:
            print(f"\n 外部处理功能：正在处理队列{waiting_queue.queue_id}的数据...")
            print(" 处理中... (2 秒后自动返回确认)")

            # 模拟 10 秒处理时间
            time.sleep(10)

            print(f" 外部处理功能：队列{waiting_queue.queue_id}处理完成")
            print(" 自动确认收到处理结果...")

            # 自动确认接收并销毁队列
            if waiting_queue.confirm_received():
                # 销毁已处理完成的队列
                waiting_queue.destroy()
                queue_manager.all_queues.remove(waiting_queue)

                # 更新当前队列引用
                if queue_manager.all_queues:
                    queue_manager.current_queue = queue_manager.all_queues[-1]
                else:
                    queue_manager.current_queue = None

                print(f"✓ 队列{waiting_queue.queue_id}已自动处理完成并销毁")

        time.sleep(0.5)  # 检查间隔

def continuous_monitor_folder(folder_path, languages=['ch_sim', 'en'], queue_manager=None, check_interval=2):
    """
    持续监控文件夹中的新图片并进行 OCR 识别

    Args:
        folder_path (str): 图片文件夹路径
        languages (list): OCR 识别的语言列表
        queue_manager (QueueManager): 队列管理器对象
        check_interval (int): 检查间隔秒数，默认 2 秒
    """
    # 初始化 OCR 阅读器
    reader = easyocr.Reader(languages)

    # 支持的图片格式
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}

    # 获取文件夹路径
    folder = Path(folder_path)

    if not folder.exists():
        print(f"错误：文件夹 '{folder_path}' 不存在，正在创建...")
        folder.mkdir(parents=True, exist_ok=True)
        print(f"已创建文件夹：{folder_path}")

    # 记录已处理的文件
    processed_files = set()

    print(f" 开始持续监控文件夹：{folder_path}")
    print(f" 检查间隔：{check_interval}秒")
    print("按 Ctrl+C 停止监控")
    print("-" * 50)

    try:
        while True:
            # 获取当前文件夹中的所有图片文件
            current_files = set()
            for file_path in folder.iterdir():
                if file_path.is_file() and file_path.suffix.lower() in image_extensions:
                    current_files.add(file_path)

            # 找出新增的文件
            new_files = current_files - processed_files

            if new_files:
                print(f"\n 发现 {len(new_files)} 个新文件:")
                for file_path in new_files:
                    print(f"  - {file_path.name}")

                # 处理新增文件
                for file_path in new_files:
                    print(f"\n正在处理：{file_path.name}")

                    try:
                        # 执行 OCR 识别
                        result = reader.readtext(str(file_path))

                        # 提取文本内容
                        texts = [item[1] for item in result]
                        full_text = '\n'.join(texts)

                        # 获取当前队列并添加文本（同时传递文件路径）
                        if queue_manager and full_text.strip():
                            current_queue = queue_manager.get_current_queue()

                            # 如果当前队列正在等待确认，创建新队列
                            if current_queue.is_waiting():
                                queue_manager.handle_queue_full(current_queue)
                                current_queue = queue_manager.get_current_queue()

                            current_queue.add_text(full_text, str(file_path))

                            # 检查是否刚变满
                            if current_queue.is_full() and not current_queue.is_waiting():
                                queue_manager.handle_queue_full(current_queue)

                        print(f" 识别完成：{file_path.name}")

                        # 标记为已处理
                        processed_files.add(file_path)

                    except Exception as e:
                        print(f" 处理 {file_path.name} 时出错：{str(e)}")

            # 等待下次检查
            time.sleep(check_interval)

    except KeyboardInterrupt:
        print("\n\n 监控已停止")
        return processed_files

def main():
    # 创建队列管理器，设置 3 秒超时
    queue_manager = QueueManager(max_size=3, timeout_seconds=3)

    # 启动外部处理模拟线程
    processing_thread = threading.Thread(
        target=simulate_external_processing,
        args=(queue_manager,),
        daemon=True
    )
    processing_thread.start()

    # 设置要处理的文件夹路径
    folder_path = r'F:\Users\Administrator\Desktop\workspace\skills\monitor\image'

    # 如果用户没有输入路径，使用当前目录下的 images 文件夹
    if not folder_path:
        folder_path = "./images"
        print(f"未指定路径，将使用默认路径：{folder_path}")

    # 执行持续监控
    print(" 启动OCR 持续服务...")
    print("提示：程序将持续运行，实时监控文件夹中的新图片")
    print(" 队列满时会立即发送，3 秒无新消息时也会自动发送")
    print("外部处理功能：2 秒后自动返回确认")
    print(f" 输出文件路径：{OUTPUT_FILE_PATH}")

    try:
        processed_files = continuous_monitor_folder(
            folder_path,
            languages=['ch_sim', 'en'],
            queue_manager=queue_manager,
            check_interval=2
        )

        # 显示最终统计
        print(f"\n 服务统计:")
        print(f"- 总共处理图片：{len(processed_files)} 张")
        print(f"- 创建队列总数：{queue_manager.queue_counter} 个")
        print(f"- 输出文件位置：{OUTPUT_FILE_PATH}")

    except Exception as e:
        print(f"\n 程序出现错误：{str(e)}")

if __name__ == '__main__':
    main()
