import os
import time
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

# --- НАСТРОЙКИ ---
TOKEN = os.getenv("VK_TOKEN")
if not TOKEN:
    raise SystemExit("Ошибка: переменная окружения VK_TOKEN не задана")

AUTO_REPLY = "Принято. Отвечу, как смогу."

# --- ИНИЦИАЛИЗАЦИЯ ---
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkLongPoll(vk_session)

my_id = vk.users.get()[0]["id"]
print(f"Бот запущен. Мой ID: {my_id}")

# Состояния
autoread_enabled = True
autoreply_enabled = True

def mark_read(peer_id):
    if not autoread_enabled:
        return
    try:
        vk.messages.markAsRead(peer_id=peer_id)
    except Exception as e:
        print(f"  -> ошибка чтения: {e}")

def send_reply(peer_id, text):
    try:
        vk.messages.send(
            peer_id=peer_id,
            message=text,
            random_id=int(time.time() * 1000) % 2_000_000_000,
        )
    except Exception as e:
        print(f"  -> ошибка отправки: {e}")

def handle_command(text):
    """Обработка команд хозяина."""
    global autoread_enabled, autoreply_enabled
    text = text.lower().strip()

    if text == ".- авточит":
        autoread_enabled = False
        return "Авточитка ВЫКЛЮЧЕНА."
    elif text == ".+ авточит":
        autoread_enabled = True
        return "Авточитка ВКЛЮЧЕНА."
    elif text == ".- автоответ":
        autoreply_enabled = False
        return "Автоответчик ВЫКЛЮЧЕН."
    elif text == ".+ автоответ":
        autoreply_enabled = True
        return "Автоответчик ВКЛЮЧЕН."
    
    return None

def main():
    global autoread_enabled, autoreply_enabled

    # Флаг, чтобы понимать, что сообщение отправили мы сами
    for event in longpoll.listen():
        if event.type != VkEventType.MESSAGE_NEW:
            continue

        peer_id = event.peer_id
        from_id = event.user_id
        text = event.text or ""

        # Защита от зацикливания: если текст сообщения - это наш автоответ, пропускаем
        if text.strip() == AUTO_REPLY:
            continue

        # Если сообщение от нас (from_id == my_id) и это команда -> обрабатываем
        if from_id == my_id:
            cmd_result = handle_command(text)
            if cmd_result:
                send_reply(peer_id, cmd_result)
                print(f"Команда выполнена: {text}")
            continue # После обработки своих сообщений идем дальше

        # Если это не мы и это не команда, то:
        
        # 1. Авточитка (работает для всех, если включена)
        mark_read(peer_id)

        # 2. Автоответчик (только для ЛС, не для бесед)
        # peer_id < 2000000000 означает, что это личные сообщения
        is_dm = peer_id < 2000000000
        
        if is_dm and autoreply_enabled:
            # Чтобы бот не спамил в ответ на команды
            if not handle_command(text): 
                send_reply(peer_id, AUTO_REPLY)
                print(f"Ответил в ЛС (peer_id={peer_id})")

if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as e:
            print(f"Критическая ошибка, перезапуск через 5 сек: {e}")
            time.sleep(5)
