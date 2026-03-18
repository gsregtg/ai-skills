import json
import mysql.connector
from datetime import datetime, timedelta

config = json.load(open('config.json', 'r', encoding='utf-8'))
robot_id = config['ROBOT_ID']
robot_name = config['ROBOT_NAME']

# 建立数据库连接
_connection_errors_shown = False  # 全局标志，用于控制错误信息显示


def get_connection():
    """
    建立数据库连接，支持重试机制
    :return: 数据库连接对象
    """
    import time
    global _connection_errors_shown
    max_retries = 3
    retry_delay = 2  # 秒

    for attempt in range(max_retries):
        try:
            conn = mysql.connector.connect(
                host="sh-cdb-5ct04rmy.sql.tencentcdb.com",
                port=61459,
                user="developing_roll_dev",
                passwd="developing_roll_dev",
                database="mydatabase",
                connect_timeout=10,  # 设置连接超时时间
                buffered=False,  # 禁用缓冲查询（核心：强制每次读取完整结果）
                autocommit=True,  # 自动提交事务，避免未提交导致的状态残留
                consume_results=True  # 自动消费未读取的结果集（mysql-connector 8.0+ 支持）
            )
            # 额外保险：显式重置连接状态
            conn.reset_session()  # 清空连接的所有残留状态（如未读结果、事务）
            _connection_errors_shown = False  # 重置错误标志
            return conn
        except mysql.connector.Error as e:
            if not _connection_errors_shown:
                print(f" 数据库连接中...")
                _connection_errors_shown = True
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                return None
    return None


def test():
    mydb = get_connection()
    try:
        # 测试：获取每个群的最新 5 条消息
        target_chatroom_names = [
            'c测试6群',
            'c测试7群',
            'c测试8群',
            'c测试9群',
            'c测试10群'
        ]

        all_messages = []

        with mydb.cursor(dictionary=True, buffered=False) as mycursor:
            # 对每个群分别获取最新 5 条消息
            for chatroom_name in target_chatroom_names:
                query = """
                    SELECT id, chatroom_name, sender_name, msg_content, send_time 
                    FROM session_record 
                    WHERE chatroom_name = %s
                    ORDER BY send_time DESC
                    LIMIT 5
                """
                mycursor.execute(query, (chatroom_name,))
                messages = mycursor.fetchall()
                all_messages.extend(messages)
                print(f"  - {chatroom_name}: 获取到 {len(messages)} 条消息")

        messages = all_messages

        print(f"\n=== {len(target_chatroom_names)} 个群的最新消息（共{len(messages)}条）===")

        # 将消息存储到 JSON 文件
        import json
        from datetime import datetime

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # 文件名包含所有群的标识
        filename = f'messages_batch_{timestamp}.json'

        # 转换为可序列化的格式（处理 datetime 对象）
        serializable_messages = []
        for msg in messages:
            msg_dict = {
                'id': msg['id'],
                'chatroom_name': msg['chatroom_name'],
                'sender_name': msg['sender_name'],
                'msg_content': msg['msg_content'],
                'send_time': msg['send_time'].strftime('%Y-%m-%d %H:%M:%S') if msg['send_time'] else None
            }
            serializable_messages.append(msg_dict)

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(serializable_messages, f, ensure_ascii=False, indent=2)

        print(f"\n消息已保存到文件：{filename}")
        print(f"共保存 {len(serializable_messages)} 条消息")

        # 按群统计消息数量
        chatroom_stats = {}
        for msg in serializable_messages:
            room_name = msg['chatroom_name']
            chatroom_stats[room_name] = chatroom_stats.get(room_name, 0) + 1

        print(f"\n各群消息数量统计:")
        for room_name, count in sorted(chatroom_stats.items()):
            print(f"  {room_name}: {count}条")

        # 打印部分消息预览
        print(f"\n最新消息预览:")
        for msg in messages:
            print(
                f"[{msg['chatroom_name']}] 消息 ID：{msg['id']} | 发送人：{msg['sender_name']} | 内容：{msg['msg_content']} | 时间：{msg['send_time']}")

    except Exception as e:
        print(f"发生错误：{str(e)}")
    finally:
        mydb.close()  # 确保连接关闭


if __name__ == '__main__':
    test()
