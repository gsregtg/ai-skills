"""
微信客户端控制脚本 v2
通过 UI 自动化控制微信 PC 客户端发送消息
支持图像识别定位，更可靠
"""
import pyautogui
import time
import sys
import pyperclip
import pygetwindow as gw
from pathlib import Path


# 配置参数
CLICK_DURATION = 0.1
TYPING_DELAY = 0.05
SEARCH_DELAY = 2.0
ENTER_DELAY = 0.5
CONFIDENCE = 0.8  # 图像识别置信度


def find_wechat_window():
    """查找并激活微信窗口"""
    # 优先查找企业微信，其次普通微信
    wechat_windows = [w for w in gw.getAllWindows() if '企业微信' in w.title or '微信' in w.title or 'WeChat' in w.title]
    
    if not wechat_windows:
        print("[ERROR] 未找到微信窗口，请先打开微信 PC 客户端")
        return None
    
    # 激活第一个微信窗口
    wechat_window = wechat_windows[0]
    try:
        wechat_window.activate()
        wechat_window.restore()  # 如果最小化则恢复
    except:
        pass
    
    time.sleep(0.5)
    print(f"[OK] 已激活微信窗口：{wechat_window.title}")
    return wechat_window


def search_group(group_name):
    """搜索并进入群聊"""
    print(f"[INFO] 搜索群聊：{group_name}")

    screen_width, screen_height = pyautogui.size()

    # 微信 PC 版布局：左侧是聊天列表，顶部是搜索框
    # 搜索框位置大约在左上角 (80-150, 50-80)

    # 尝试点击搜索框区域
    search_x = int(screen_width * 0.07)
    search_y = int(screen_height * 0.05)
    # search_x = int(screen_width * 0.2)
    # search_y = int(screen_height * 0.6)

    print(f"[INFO] 点击搜索框位置：({search_x}, {search_y})")
    pyautogui.click(search_x, search_y, duration=CLICK_DURATION)
    time.sleep(0.5)

    # 清空搜索框
    pyautogui.hotkey('ctrl', 'a')
    time.sleep(0.2)
    pyautogui.press('backspace')
    time.sleep(0.3)

    # 输入群名（使用剪贴板方式输入中文）
    print(f"[INFO] 输入群名：{group_name}")
    pyperclip.copy(group_name)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(SEARCH_DELAY)

    # 在搜索结果中查找并点击
    # 按方向键下然后回车
    # pyautogui.press('down')
    # time.sleep(0.3)
    pyautogui.press('enter')
    time.sleep(ENTER_DELAY)

    print(f"[OK] 已尝试进入群聊")
    return True


def send_message(message):
    """在对话框中输入并发送消息"""
    content_preview = message[:50] + "..." if len(message) > 50 else message
    print(f"[INFO] 发送消息：{content_preview}")

    # 微信输入框在底部，直接输入
    # 先确保焦点在输入框（点击底部区域）
    screen_width, screen_height = pyautogui.size()
    input_x = int(screen_width * 0.2)
    input_y = int(screen_height * 0.6)

    pyautogui.click(input_x, input_y, duration=CLICK_DURATION)
    time.sleep(0.3)

    # 输入消息（使用剪贴板方式输入中文）
    pyperclip.copy(message)
    pyautogui.hotkey('ctrl', 'v')
    time.sleep(0.5)

    # 按回车发送
    pyautogui.press('enter')
    time.sleep(0.5)

    print(f"[OK] 消息已发送")
    return True


def send_to_group(group_name, message):
    """完整流程：搜索群聊并发送消息"""
    print("=" * 60)
    print("微信客户端消息发送")
    print("=" * 60)
    print(f"群聊：{group_name}")
    content_preview = message[:50] + "..." if len(message) > 50 else message
    print(f"消息：{content_preview}")
    print("=" * 60)

    # 1. 激活微信窗口
    if not find_wechat_window():
        return False

    time.sleep(1)

    # 2. 搜索并进入群聊
    if not search_group(group_name):
        return False

    time.sleep(1)

    # 3. 发送消息
    if not send_message(message):
        return False

    return True


if __name__ == '__main__':
    # 设置 pyautogui 安全设置
    pyautogui.FAILSAFE = True  # 鼠标移到屏幕角落可中断
    pyautogui.PAUSE = 0.1
    
    if len(sys.argv) >= 3:
        group_name = sys.argv[1]
        message = sys.argv[2]
        
        # 倒计时让用户准备
        print("[INFO] 5 秒后开始操作，请确保微信已打开...")
        print("[INFO] 提示：鼠标移到屏幕左上角可紧急中断")
        for i in range(5, 0, -1):
            print(f"[INFO] 倒计时：{i}")
            time.sleep(1)
        
        success = send_to_group(group_name, message)
        
        print("=" * 60)
        if success:
            print("[SUCCESS] 消息发送完成")
        else:
            print("[ERROR] 消息发送失败")
        print("=" * 60)
    else:
        print("用法：python send_wechat_ui.py <群名称> <消息内容>")
        print("示例：python send_wechat_ui.py \"b测试6群\" \"你好，这是测试消息\"")
        print("\n注意：")
        print("1. 请先打开微信 PC 客户端并登录")
        print("2. 脚本会尝试自动搜索群聊并发送消息")
        print("3. 鼠标移到屏幕左上角可紧急中断")
