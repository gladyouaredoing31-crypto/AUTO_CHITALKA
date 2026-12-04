import os
import time
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

# --- НАСТРОЙКИ ---
TOKEN = os.getenv("VK_TOKEN")  # токен берём из переменной окружения
if not TOKEN:
    raise SystemExit("Ошибка: переменная окружения VK_TOKEN не задана")

# Текст ответа на ЛЮБОЕ сообщение (можешь менять)
AUTO_REPLY = "Принято. Отвечу, как смогу."

# --- ИНИЦИАЛИЗАЦИЯ ---
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkLongPoll(vk_session)

# Узнаём свой id, чтобы игнорировать собственные сообщения
my_id = vk.users.get()[0]["id"]
print(f"Бот запущен. Мой id: {my_id}")


def mark_read(peer_id):
    """Авточиталка: помечает переписку прочитанной."""
    try:
        vk.messages.markAsRead(peer_id=peer_id)
        print(f"  -> прочитано (peer_id={peer_id})")
    except Exception as e:
        print(f"  -> ошибка чтения: {e}")


def send_reply(peer_id, text):
    """Отправка ответа."""
    try:
        vk.messages.send(
            peer_id=peer_id,
            message=text,
            random_id=int(time.time() * 1000) % 2_000_000_000,
        )
        print(f"  -> отправлено: {text}")
    except Exception as e:
        print(f"  -> ошибка отправки: {e}")


def main():
    for event in longpoll.listen():
        if event.type != VkEventType.MESSAGE_NEW:
            continue
        if not event.to_me:
            continue

        peer_id = event.peer_id
        from_id = event.user_id
        text = event.text or ""

        # Игнорим себя
        if from_id == my_id:
            continue

        print(f"Сообщение от {from_id}: {text}")

        # 1. Авточиталка
        mark_read(peer_id)

        # 2. Автоответчик — отвечает на всё
        send_reply(peer_id, AUTO_REPLY)


if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as e:
            print(f"Критическая ошибка, перезапуск через 5 сек: {e}")
            time.sleep(5)
