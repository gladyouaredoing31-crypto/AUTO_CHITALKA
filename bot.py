import os
import time
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

# --- НАСТРОЙКИ ---
TOKEN = os.getenv("VK_TOKEN")
if not TOKEN:
    raise SystemExit("❌ Ошибка: переменная окружения VK_TOKEN не задана!")

# Текст автоответа (можешь менять)
AUTO_REPLY = "🤖 Принято! Хозяин скоро ответит."

# --- ИНИЦИАЛИЗАЦИЯ ---
print("🚀 Запуск бота...")
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkLongPoll(vk_session)

try:
    my_id = vk.users.get()[0]["id"]
    print(f"✅ Бот успешно авторизован. Мой ID: {my_id}")
except Exception as e:
    raise SystemExit(f"❌ Ошибка авторизации (проверь токен!): {e}")

# Флаги состояний
autoread_enabled = True
autoreply_enabled = True

# Хранилище ID обработанных сообщений (защита от дублей)
processed_msg_ids = set()

def mark_read(peer_id):
    """Авточитка"""
    if not autoread_enabled:
        return
    try:
        vk.messages.markAsRead(peer_id=peer_id)
        print(f"  👁️  Прочитано (peer_id: {peer_id})")
    except Exception as e:
        print(f"  ⚠️  Ошибка чтения: {e}")

def send_reply(peer_id, text):
    """Отправка сообщения"""
    try:
        vk.messages.send(
            peer_id=peer_id,
            message=text,
            random_id=int(time.time() * 1000) % 2_000_000_000,
        )
        print(f"  ✉️  Отправлено: {text}")
    except Exception as e:
        print(f"  ⚠️  Ошибка отправки: {e}")

def handle_command(text):
    """Обработка команд управления"""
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
    
    return None

def main():
    global autoread_enabled, autoreply_enabled

    print("⏳ Ожидание новых сообщений...")

    for event in longpoll.listen():
        if event.type != VkEventType.MESSAGE_NEW:
            continue

        peer_id = event.peer_id
        from_id = event.user_id
        msg_id = event.message_id
        text = event.text or ""

        # --- ЗАЩИТА ОТ ДУБЛЕЙ ---
        if msg_id in processed_msg_ids:
            continue
        processed_msg_ids.add(msg_id)
        # Чистим память, чтобы не росла бесконечно (храним последние 1000)
        if len(processed_msg_ids) > 1000:
            processed_msg_ids.clear()

        # --- ЗАЩИТА ОТ ЗАЦИКЛИВАНИЯ ---
        if text.strip() == AUTO_REPLY or text.startswith("🟢") or text.startswith("🔴"):
            continue

        # --- ОБРАБОТКА КОМАНД (ТОЛЬКО ОТ ТЕБЯ) ---
        if from_id == my_id:
            cmd_result = handle_command(text)
            if cmd_result:
                send_reply(peer_id, cmd_result)
                print(f"  ⚙️  Команда выполнена: {text}")
            continue # Если это твоё сообщение (даже не команда) — дальше не идём

        # --- ЕСЛИ ПИШУТ НАМ ---
        print(f"\n📩 Новое сообщение от {from_id} (peer_id: {peer_id}): {text}")

        # 1. Авточитка (работает везде)
        mark_read(peer_id)

        # 2. АВТООТВЕТ (СТРОГО ТОЛЬКО В ЛС)
        # В беседах peer_id > 2000000000. В личке peer_id == from_id.
        is_dm = (peer_id < 2000000000) and (peer_id == from_id)
        
        if is_dm and autoreply_enabled:
            # Чтобы бот не отвечал на команды, если они прилетели в ЛС
            if not handle_command(text): 
                send_reply(peer_id, AUTO_REPLY)
        elif not is_dm:
            print("  🤫 Беседа: прочитано, но молчим (автоответ только в ЛС).")

if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as e:
            print(f"\n💥 Критическая ошибка: {e}")
            print("🔄 Перезапуск через 5 секунд...")
            time.sleep(5)
