import os
import time
import pyautogui
from PIL import ImageGrab

# ======================== 1. 配置参数（可按需修改） ========================
# 点击坐标
CLICK1_X = 27  # 第一次双击的X坐标
CLICK1_Y = 110  # 第一次双击的Y坐标
CLICK2_X = 186  # 第二次单击的X坐标
CLICK2_Y = 126  # 第二次单击的Y坐标

# 裁剪坐标
CROP_X = 330
CROP_Y = 22
CROP_WIDTH = 170
CROP_HEIGHT = 60

# 颜色检测区域坐标
DETECT_X1 = 45
DETECT_Y1 = 100
DETECT_X2 = 55
DETECT_Y2 = 110

# 红色阈值设置 (RGB格式)
RED_THRESHOLD = 200  # 红色通道最小值
GREEN_THRESHOLD = 100  # 绿色通道最大值
BLUE_THRESHOLD = 100   # 蓝色通道最大值

# 循环检测间隔时间（秒）
DETECTION_INTERVAL = 0.5

# 保存路径（自动检查文件夹是否存在）
SAVE_DIR = r"F:\Users\Administrator\Desktop\workspace\skills\monitor\image"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)


# ======================== 2. 核心功能函数 ========================
def left_click(x: int, y: int):
    """模拟左键单击（与原PowerShell逻辑对齐）"""
    pyautogui.moveTo(x, y)
    time.sleep(0.05)  # 对应原脚本的50ms延迟
    pyautogui.mouseDown(button='left')
    pyautogui.mouseUp(button='left')


def left_double_click(x: int, y: int):
    """模拟左键双击（与原PowerShell自定义方法逻辑对齐）"""
    pyautogui.moveTo(x, y)
    time.sleep(0.05)
    # 第一次单击
    pyautogui.mouseDown(button='left')
    pyautogui.mouseUp(button='left')
    time.sleep(0.5)  # 双击间隔500ms
    # 第二次单击
    pyautogui.mouseDown(button='left')
    pyautogui.mouseUp(button='left')


def capture_and_crop(save_path: str):
    """截图并裁剪指定区域，保存到指定路径"""
    # 截取整个屏幕
    screen = ImageGrab.grab()
    # 裁剪指定区域 (x, y, x+width, y+height)
    cropped = screen.crop((CROP_X, CROP_Y, CROP_X + CROP_WIDTH, CROP_Y + CROP_HEIGHT))
    # 保存图片
    cropped.save(save_path, format='PNG')


def detect_red_in_region() -> bool:
    """检测指定区域内是否存在红色"""
    # 截取检测区域
    region = ImageGrab.grab(bbox=(DETECT_X1, DETECT_Y1, DETECT_X2, DETECT_Y2))

    # 遍历像素点检测红色
    width, height = region.size
    for x in range(width):
        for y in range(height):
            r, g, b = region.getpixel((x, y))
            # 判断是否为红色 (红>阈值 且 绿蓝<阈值)
            if r > RED_THRESHOLD and g < GREEN_THRESHOLD and b < BLUE_THRESHOLD:
                return True
    return False


# ======================== 3. 核心循环执行 ========================
if __name__ == "__main__":
    # 禁用pyautogui的鼠标移动速度限制（可选，提升操作流畅度）
    pyautogui.PAUSE = 0.0

    print(" 启动持续监测模式...")
    print(f" 监测区域: ({DETECT_X1},{DETECT_Y1})-({DETECT_X2},{DETECT_Y2})")
    print(f" 检测间隔: {DETECTION_INTERVAL}秒")
    print("按下 Ctrl+C 可以停止程序\n")

    screenshot_counter = 1  # 截图计数器

    try:
        while True:  # 无限循环
            try:
                # 检测指定区域是否存在红色
                if detect_red_in_region():
                    print(f"[{time.strftime('%H:%M:%S')}] 🔍 检测到红色区域，执行操作...")

                    # 执行点击操作
                    left_double_click(CLICK1_X, CLICK1_Y)
                    print(f"   点击坐标 ({CLICK1_X}, {CLICK1_Y})")
                    time.sleep(0.1)
                    left_double_click(CLICK1_X, CLICK1_Y)
                    print(f"   双击坐标 ({CLICK1_X}, {CLICK1_Y})")
                    time.sleep(0.3)

                    left_click(CLICK2_X, CLICK2_Y)
                    print(f"   点击坐标 ({CLICK2_X}, {CLICK2_Y})")
                    time.sleep(1.0)

                    # 截图+裁剪+保存
                    save_path = os.path.join(SAVE_DIR, f"screenshot_{screenshot_counter}.png")
                    capture_and_crop(save_path)
                    print(f"   截图保存成功：{save_path}")

                    left_click(CLICK2_X, CLICK2_Y)
                    print(f"   点击坐标 ({CLICK2_X}, {CLICK2_Y})")
                    time.sleep(1.0)

                    screenshot_counter += 1
                else:
                    print(f"[{time.strftime('%H:%M:%S')}]  未检测到红色区域")

                # 等待下次检测
                time.sleep(DETECTION_INTERVAL)

            except Exception as e:
                print(f"[{time.strftime('%H:%M:%S')}]  操作执行失败：{str(e)}")
                time.sleep(DETECTION_INTERVAL)  # 出错时也等待后再重试

    except KeyboardInterrupt:
        print("\n\n 程序已被用户中断")
        print(f"总共执行了 {screenshot_counter - 1} 次截图操作")
        print("程序结束")
