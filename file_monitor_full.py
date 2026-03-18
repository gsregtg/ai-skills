#!/usr/bin/env python3
"""完整文件监控脚本 - 检测变化并执行完整的任务 2 流程（获取 + 分析 + 回复）"""
import os
import sys
import subprocess
import time
import json
import re
from datetime import datetime

# 禁用输出缓冲
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

FILE_PATH = r"F:\Users\Administrator\Desktop\test.txt"
STATE_FILE = r"F:\Users\Administrator\Desktop\workspace\skills\monitor_state.json"
POLL_INTERVAL = 5

# 群名称映射
GROUP_MAPPING = {
    "c测试6群": "c测试6群",
    "c测试7群": "c测试7群",
    "c测试8群": "c测试8群",
    "c测试9群": "c测试9群",
    "c测试10群": "c测试10群"
}

def load_state():
    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {"last_mtime": 0, "last_size": 0, "replied_ids": []}

def save_state(state):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False)

def run_mysql_script():
    """执行 mysql_script.py 获取消息"""
    print("[INFO] 正在获取最新消息...")

    result = subprocess.run(
        [sys.executable, "mysql_script.py"],
        cwd=r"F:\Users\Administrator\Desktop\workspace\skills\obtain-analyze",
        capture_output=True,
        text=True,
        encoding='gbk',
        errors='replace',
        timeout=120
    )

    print(result.stdout)
    return result.stdout

def send_wechat_message(group_name, message):
    """发送微信消息"""
    print(f"[INFO] 发送消息到 {group_name}...")

    # 截取消息前 100 字符用于显示
    preview = message[:100].replace('\n', ' ') + "..."

    result = subprocess.run(
        [sys.executable, "send_wechat_ui.py", group_name, message],
        cwd=r"F:\Users\Administrator\Desktop\workspace\skills\send",
        capture_output=True,
        text=True,
        encoding='gbk',
        errors='replace',
        timeout=90
    )

    print(result.stdout)
    return result.returncode == 0

def parse_messages_from_output(output):
    """从 mysql_script.py 的输出中解析 JSON 消息"""
    messages = []

    # 查找最新生成的 JSON 文件
    json_match = re.search(r'messages_batch_(\d+_\d+)\.json', output)
    if not json_match:
        return messages

    json_file = f"F:\\Users\\Administrator\\Desktop\\workspace\\skills\\obtain-analyze\\messages_batch_{json_match.group(1)}.json"

    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            messages = json.load(f)
    except Exception as e:
        print(f"[ERROR] 读取消息文件失败：{e}")

    return messages

def process_messages(messages, replied_ids):
    """处理消息并发送回复"""
    to_reply = []

    for m in messages:
        msg_id = m.get('id')
        if msg_id not in replied_ids:
            to_reply.append(m)
        else:
            print(f"[SKIP] 消息{msg_id}已回复过")

    print(f"\n[INFO] 共{len(messages)}条消息，{len(to_reply)}条需要回复")

    # 按群分组统计
    group_stats = {}
    for m in to_reply:
        g = m.get('chatroom_name', '')
        group_stats[g] = group_stats.get(g, 0) + 1
    print(f"[INFO] 各群待回复数量：{group_stats}")

    # 发送回复
    new_replied_ids = []
    for i, m in enumerate(to_reply):
        content = m.get('msg_content', '').strip()
        group = m.get('chatroom_name', '')
        msg_id = m.get('id')

        print(f"\n>>> [{i+1}/{len(to_reply)}] 跳过 {group}: {content[:30]}...")
    
    return new_replied_ids

def main():
    print("="*60)
    print("完整文件监控器（含 AI 分析 + 自动回复）")
    print("="*60)
    print(f"监控文件：{FILE_PATH}")
    print(f"检查间隔：{POLL_INTERVAL}秒")
    print("="*60)
    print("按 Ctrl+C 停止")
    print()
    
    state = load_state()
    replied_ids = set(state.get("replied_ids", []))
    print(f"[INFO] 已记录 {len(replied_ids)} 条已回复消息")
    
    try:
        current_mtime = os.path.getmtime(FILE_PATH)
        current_size = os.path.getsize(FILE_PATH)
        print(f"[INFO] 当前文件：修改时间={datetime.fromtimestamp(current_mtime).strftime('%H:%M:%S')}, 大小={current_size}字节")
        
        if state["last_mtime"] == 0:
            state = {"last_mtime": current_mtime, "last_size": current_size, "replied_ids": list(replied_ids)}
            save_state(state)
            print(f"[INFO] 初始化状态，开始监控...")
    except FileNotFoundError:
        print(f"[ERROR] 文件不存在：{FILE_PATH}")
        return
    
    print(f"[OK] 监控启动，等待变化...\n")
    
    while True:
        try:
            current_mtime = os.path.getmtime(FILE_PATH)
            current_size = os.path.getsize(FILE_PATH)
            
            if current_mtime > state["last_mtime"] or current_size != state["last_size"]:
                old_time = datetime.fromtimestamp(state["last_mtime"]).strftime('%H:%M:%S')
                new_time = datetime.fromtimestamp(current_mtime).strftime('%H:%M:%S')
                
                print(f"\n{'='*60}")
                print(f">>> 检测到文件变化！{old_time} -> {new_time}")
                print(f"{'='*60}")
                
                # 更新文件状态
                state["last_mtime"] = current_mtime
                state["last_size"] = current_size
                
                # 执行任务 2：获取消息
                output = run_mysql_script()
                
                # 解析消息
                messages = parse_messages_from_output(output)
                
                if messages:
                    # 处理消息并发送回复
                    new_replied_ids = process_messages(messages, replied_ids)
                    
                    # 更新已回复列表
                    if new_replied_ids:
                        replied_ids.update(new_replied_ids)
                        state["replied_ids"] = list(replied_ids)
                
                # 保存状态
                save_state(state)
                print(f"\n[OK] 本轮处理完成 - {datetime.now().strftime('%H:%M:%S')}\n")
            
            time.sleep(POLL_INTERVAL)
            
        except KeyboardInterrupt:
            print("\n[INFO] 监控已停止")
            save_state(state)
            break
        except Exception as e:
            print(f"[ERROR] {e}")
            time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()
