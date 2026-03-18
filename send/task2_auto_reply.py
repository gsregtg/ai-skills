"""
任务 2 - AI 顾问自动回复系统
获取群消息 → 分析是否需要回复 → 通过微信客户端发送回复
"""
import subprocess
import json
import sys
from pathlib import Path


def run_script(script_path, workdir=None):
    """运行 Python 脚本并返回输出"""
    try:
        result = subprocess.run(
            ['python', script_path],
            cwd=workdir,
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=30
        )
        return result.stdout, result.stderr, result.returncode
    except Exception as e:
        return "", str(e), -1


def get_latest_messages():
    """获取最新的群消息"""
    obtain_dir = Path(r"F:\Users\Administrator\Desktop\workspace\skills\obtain-analyze")

    # 运行 mysql_script.py 获取消息
    stdout, stderr, code = run_script('mysql_script.py', workdir=str(obtain_dir))

    if code != 0:
        print(f"[ERROR] 获取消息失败：{stderr}")
        return None

    # 查找最新生成的 JSON 文件
    json_files = list(obtain_dir.glob('messages_*.json'))
    if not json_files:
        print("[ERROR] 未找到消息文件")
        return None

    # 获取最新的 JSON 文件
    latest_file = max(json_files, key=lambda f: f.stat().st_mtime)

    with open(latest_file, 'r', encoding='utf-8') as f:
        messages = json.load(f)

    return messages


def analyze_messages(messages):
    """分析消息，判断是否需要回复"""
    if not messages or len(messages) == 0:
        return None, "没有消息"

    # 获取最新消息（第一条）
    latest_msg = messages[0]
    content = latest_msg.get('msg_content', '')

    # AI 顾问相关关键词
    ai_keywords = [
        'AI', 'ai', '人工智能', '数据', '中台', '数字化', '系统',
        '技术', '架构', '平台', '算法', '模型', '智能', '自动化',
        '如何', '怎么', '什么', '建议', '方案', '怎么', '如何',
        '难点', '要点', '问题', '咨询', '请教', '请问'
    ]

    # 检查是否包含 AI 顾问相关关键词
    is_ai_related = any(keyword in content for keyword in ai_keywords)

    # 检查是否是问候或闲聊（不需要回复）
    greeting_keywords = ['你好', '早', '好', '在吗', '在干什么', '干嘛', 'hello', 'hi']
    is_greeting = any(keyword in content for keyword in greeting_keywords)

    if is_greeting and not is_ai_related:
        return None, "问候/闲聊，不需要回复"

    if is_ai_related:
        return latest_msg, "AI 顾问相关问题，需要回复"

    return None, "非 AI 顾问相关问题，不需要回复"


def generate_reply(message):
    """根据消息内容生成回复"""
    return "感谢提问！马上回答您的问题，请稍后……"


def send_reply(group_name, reply_content):
    """通过微信客户端发送回复"""
    send_dir = Path(r"F:\Users\Administrator\Desktop\workspace\skills\send")
    script_path = send_dir / 'send_wechat_ui.py'

    # 运行发送脚本
    result = subprocess.run(
        ['python', str(script_path), group_name, reply_content],
        cwd=str(send_dir),
        capture_output=True,
        text=True,
        encoding='utf-8',
        timeout=15
    )

    return result.returncode == 0, result.stdout


def main():
    print("=" * 60)
    print("任务 2 - AI 顾问自动回复系统")
    print("=" * 60)

    # 1. 获取消息
    print("\n[步骤 1] 获取群消息...")
    messages = get_latest_messages()

    if not messages:
        print("[ERROR] 获取消息失败")
        return

    print(f"[OK] 获取到 {len(messages)} 条消息")

    # 2. 分析消息
    print("\n[步骤 2] 分析消息...")
    latest_msg, analysis = analyze_messages(messages)
    print(f"[INFO] 分析结果：{analysis}")

    if not latest_msg:
        print("[INFO] 不需要回复")
        return

    # 3. 生成回复
    print("\n[步骤 3] 生成回复...")
    group_name = latest_msg.get('chatroom_name', '')
    reply_content = generate_reply(latest_msg)
    print(f"[OK] 已生成回复内容")

    # 4. 发送回复
    print("\n[步骤 4] 发送回复...")
    success, output = send_reply(group_name, reply_content)

    if success:
        print("[SUCCESS] 回复已发送")
    else:
        print(f"[ERROR] 发送失败：{output}")

    print("=" * 60)


if __name__ == '__main__':
    main()
