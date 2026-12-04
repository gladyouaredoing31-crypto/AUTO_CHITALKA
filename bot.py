import os
import time
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

# --- НАСТРОЙКИ ---
TOKEN = os.getenv("VK_TOKEN")
if not TOKEN:
    raise SystemExit("❌ Ошибка: переменная окружения VK_TOKEN не задана!")

AUTO_REPLY = "🤖 Принято! Хозяин скоро ответит."

# --- ИНИЦИАЛИЗАЦИЯ ---
print("🚀 Запуск бота...")
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkLongPoll(vk_session)

try:
    my_id = vk.users.get()[0]["id"]
    print(f"✅ Бот авторизован. Мой ID: {my_id}")
except Exception as e:
    raise SystemExit(f"❌ Ошибка авторизации: {e}")

# Флаги состояний
autoread_enabled = True
autoreply_enabled = True
processed_msg_ids = set()

def mark_read(peer_id):
    if not autoread_enabled:
        return
    try:
        vk.messages.markAsRead(peer_id=peer_id)
        print(f"  👁️  Прочитано (peer_id: {peer_id})")
    except Exception as e:
        print(f"  ⚠️  Ошибка чтения: {e}")

def send_reply(peer_id, text):
    try:
        vk.messages.send(
            peer_id=peer_id,
            message=text,
            random_id=int(time.time() * 1000) % 2_000_000_000,
        )
        print(f"  ✉️  Отправлено: {text}")
    except Exception as e:
        print(f"  ⚠️  Ошибка отправки: {e}")

def mark_all_unread():
    """Проходит по всем диалогам и дочитывает всё, что накопилось."""
    if not autoread_enabled:
        print("⏸️  Авточитка выключена, пропускаем дочитку при запуске.")
        return

    print("🔍 Проверяем накопленные непрочитанные сообщения...")
    try:
        # Получаем список диалогов, где есть непрочитанные сообщения
        conversations = vk.messages.getConversations(count=200, filter="unread")
        
        if not conversations['items']:
            print("✨ Нет непрочитанных диалогов, всё чисто.")
            return

        for item in conversations['items']:
            peer_id = item['conversation']['peer']['id']
            unread_count = item['conversation']['unread_count']
            
            if unread_count > 0:
                print(f"  📬 Найдено непрочитанное: peer_id={peer_id} (сообщений: {unread_count})")
                try:
                    vk.messages.markAsRead(peer_id=peer_id)
                    print(f"  ✅ Прочитано {unread_count} сообщений")
                except Exception as e:
                    print(f"  ⚠️ Ошибка чтения диалога {peer_id}: {e}")
    except Exception as e:
        print(f"⚠️ Ошибка при массовой дочитке: {e}")

def handle_command(text):
    global autoread_enabled, autoreply_enabled
    text = text.lower().strip()

    if text == ".- авточит":
        autoread_enabled = False
        return "🔴 **Авточитка ВЫКЛЮЧЕНА.**"
    elif text == ".+ авточит":
        autoread_enabled = True
        return "🟢 **Авточитка ВКЛЮЧЕНА.**"
    elif text == ".- автоответ":
        autoreply_enabled = False
        return "🔴 **Автоответчик ВЫКЛЮЧЕН.**"
    elif text == ".+ автоответ":
        autoreply_enabled = True
        return "🟢 **Автоответчик ВКЛЮЧЕН.**"
    elif text == ".статус":
        read_str = "🟢 ВКЛ" if autoread_enabled else "🔴 ВЫКЛ"
        reply_str = "🟢 ВКЛ" if autoreply_enabled else "🔴 ВЫКЛ"
        return f"📊 **Статус бота:**\nАвточитка: {read_str}\nАвтоответчик: {reply_str}"
    elif text == ".тест":
        return "✅ Бот на связи. Всё работает."
    
    return None

def main():
    global autoread_enabled, autoreply_enabled

    # Сначала дочитываем всё, что накопилось до запуска
    mark_all_unread()

    print("⏳ Ожидание новых сообщений...")

    for event in longpoll.listen():
        if event.type != VkEventType.MESSAGE_NEW:
            continue

        peer_id = event.peer_id
        from_id = event.user_id
        msg_id = event.message_id
        text = event.text or ""

        if msg_id in processed_msg_ids:
            continue
        processed_msg_ids.add(msg_id)
        if len(processed_msg_ids) > 1000:
            processed_msg_ids.clear()

        if text.strip() == AUTO_REPLY or text.startswith(("🟢", "🔴", "📊", "✅")):
            continue

        if from_id == my_id:
            cmd_result = handle_command(text)
            if cmd_result:
                send_reply(peer_id, cmd_result)
                print(f"  ⚙️  Команда выполнена: {text}")
            continue

        print(f"\n📩 Новое сообщение от {from_id} (peer_id: {peer_id}): {text}")

        mark_read(peer_id)

        is_dm = (peer_id < 2000000000) and (peer_id == from_id)
        
        if is_dm and autoreply_enabled:
            if not handle_command(text): 
                send_reply(peer_id, AUTO_REPLY)

if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as e:
            print(f"\n💥 Критическая ошибка: {e}")
            print("🔄 Перезапуск через 5 секунд...")
            time.sleep(5)
