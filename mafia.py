import telebot
import random
import time
from collections import Counter

# =====================================================================
# НАСТРОЙКА БОТА-МАФИИ
# =====================================================================
MAFIA_TOKEN = "8677809035:AAHfbTCIpTi-xddF2PjDCQpgpqhznU0ferc"
bot = telebot.TeleBot(MAFIA_TOKEN)

game_active = False
game_chat_id = None
game_thread_id = None
players = {}  # {user_id: {"name": имя, "role": роль, "alive": True}}

MIN_PLAYERS = 4

mafia_vote = None
commissar_check = None
doctor_heal = None
day_votes = {}  # {voter_id: target_id}
journalist_targets = []  # Сюда будут сохраняться ID двух выбранных им игроков



# ================= ПРИНУДИТЕЛЬНАЯ ОСТАНОВКА =================
@bot.message_handler(commands=['stop'])
def stop_game(message):
    global game_active, game_chat_id, game_thread_id, players, doctor_heal, journalist_targets
    game_active = False
    game_chat_id = None
    game_thread_id = None
    players.clear()
    doctor_heal = None
    journalist_targets = []

    response_text = (
        "🚨 Игра принудительно остановлена.\n\n"
        "Все участники удалены, можно начинать сбор заново.\n"
        "⚠️ Убедитесь, что вы запустили /start в ЛС у бота: @CrazyCrewMafiaBot"
    )
    bot.send_message(
        chat_id=message.chat.id,
        text=response_text,
        message_thread_id=message.message_thread_id
    )


@bot.message_handler(commands=['mafia'])
def start_mafia_lobby(message):
    global game_active, game_chat_id, game_thread_id, players

    if game_active:
        bot.reply_to(message, "🕵️‍♂️ Игра уже идёт или лобби заполняется! Ожидайте окончания текущего раунда.")
        return

    game_active = True
    players.clear()
    game_chat_id = message.chat.id
    game_thread_id = message.message_thread_id

    markup = telebot.types.InlineKeyboardMarkup()
    btn_join = telebot.types.InlineKeyboardButton(text="🎭 УЧАСТВОВАТЬ", callback_data="mafia_join")
    btn_start = telebot.types.InlineKeyboardButton(text="🎬 НАЧАТЬ ИГРУ", callback_data="mafia_start_game")
    markup.row(btn_join, btn_start)

    text = (
        "🕵️‍♂️🎭 ГОРОД ЗАСЫПАЕТ... ОБЪЯВЛЕН СБОР В МАФИЮ! 🎭🕵️‍♂️\n\n"
        "Альянс CrazyCrew, пришло время узнать, кто скрывается среди нас!\n"
        "Жмите кнопку ниже, чтобы занять место в лобби.\n\n"
        "🟢 Записались: 0 человек"
    )

    bot.send_message(
        chat_id=game_chat_id,
        text=text,
        reply_markup=markup,
        message_thread_id=game_thread_id
    )


@bot.callback_query_handler(func=lambda call: call.data in ["mafia_join", "mafia_start_game"])
def mafia_lobby_callback(call):
    global game_active, players, game_chat_id, game_thread_id

    if call.data == "mafia_join":
        if not game_active:
            bot.answer_callback_query(call.id, text="❌ Сбор в игру уже закрыт!", show_alert=True)
            return

        user_id = call.from_user.id
        user_name = call.from_user.first_name

        if user_id in players:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже в лобби! Жди начала игры.", show_alert=True)
            return

        players[user_id] = {"name": user_name, "role": None, "alive": True}
        bot.answer_callback_query(call.id, text="✅ Ты успешно записан на игру!")

        player_names = ", ".join([p["name"] for p in players.values()])
        updated_text = (
            "🕵️‍♂️🎭 ГОРОД ЗАСЫПАЕТ... ОБЪЯВЛЕН СБОР В МАФИЮ! 🎭🕵️‍♂️\n\n"
            "Альянс CrazyCrew, пришло время узнать, кто скрывается среди нас!\n"
            "Жмите кнопку ниже, чтобы занять место в лобби.\n\n"
            f"🟢 Записались ({len(players)}): {player_names}"
        )

        markup = telebot.types.InlineKeyboardMarkup()
        btn_join = telebot.types.InlineKeyboardButton(text="🎭 УЧАСТВОВАТЬ", callback_data="mafia_join")
        btn_start = telebot.types.InlineKeyboardButton(text="🎬 НАЧАТЬ ИГРУ", callback_data="mafia_start_game")
        markup.row(btn_join, btn_start)

        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=updated_text,
                reply_markup=markup
            )
        except Exception:
            pass

    elif call.data == "mafia_start_game":
        if len(players) < MIN_PLAYERS:
            bot.answer_callback_query(call.id, text=f"🚨 Нужно минимум {MIN_PLAYERS} игрока для старта!", show_alert=True)
            return

        bot.answer_callback_query(call.id, text="🎬 Игра начинается!")

        # 🎲 РАСПРЕДЕЛЕНИЕ РОЛЕЙ
        user_ids = list(players.keys())
        random.shuffle(user_ids)
        players[user_ids[0]]["role"] = "Мафия"
        players[user_ids[1]]["role"] = "Комиссар"
        players[user_ids[2]]["role"] = "Доктор"
	players[user_ids[3]]["role"] = "Журналист"
        for i in range(4, len(user_ids)):
            players[user_ids[i]]["role"] = "Мирный"

        bot.send_message(
            chat_id=game_chat_id,
            text="🚀 Бот начал раздачу карт! Проверьте ЛС! 👀",
            message_thread_id=game_thread_id
        )

        role_messages = {
            "Мафия": "🥷 Ты — МАФИЯ! Твоя задача — уничтожить честный город ночами и не выдать себя днём. 🔪",
            "Комиссар": "🤠 Ты — КОМИССАР! Ночью ты можешь проверить любого игрока и узнать его роль. 🔍",
            "Доктор": "🚑 Ты — ДОКТОР! Ночью ты можешь спасти одного игрока от выстрела Мафии. 💉",
            "Мирный": "🔹 Ты — МИРНЫЙ ЖИТЕЛЬ! Твоё оружие — логика. Днём ищи Мафию на голосовании! 📑",
            "Журналист": "📑 Ты — ЖУРНАЛИСТ! Твоё оружие — сенсационные сравнения. Ночью выбери двух игроков, и бот тайно сообщит тебе, в одной они команде или в разных! 📰🧐"

        }

        for u_id, p_info in players.items():
            try:
                bot.send_message(chat_id=u_id, text=role_messages[p_info["role"]])
            except Exception:
                bot.send_message(
                    chat_id=game_chat_id,
                    text=f"⚠️ {p_info['name']}, бот не смог отправить тебе роль! Зайди к нему в ЛС и нажми /start.",
                    message_thread_id=game_thread_id
                )

        time.sleep(2)
        start_night_phase()


# =====================================================================
# НОЧНАЯ ФАЗА
# =====================================================================
def start_night_phase():
    global mafia_vote, commissar_check, doctor_heal, journalist_targets

    mafia_vote = None
    commissar_check = None
    doctor_heal = None
    journalist_targets = []

    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        telebot.types.InlineKeyboardButton(text=p["name"], callback_data=f"night_target_{uid}")
        for uid, p in players.items() if p["alive"]
    ]
    markup.add(*buttons)

    night_text = (
        "🌌 ГОРОД ЗАСЫПАЕТ... НАСТУПАЕТ НОЧЬ! 🌌\n\n"
        "🩸 МАФИЯ, выберите жертву.\n"
        "👁‍🗨 КОМИССАР, выберите игрока для проверки.\n"
        "🚑 ДОКТОР, выберите, кого вы хотите спасти этой ночью!\n"
        "📑 ЖУРНАЛИСТ, выберите двух игроков, чтобы сравнить их команды!\n\n"

        "(Игроки без роли кнопку не трогают!) 👇"
    )

    bot.send_message(
        chat_id=game_chat_id,
        text=night_text,
        reply_markup=markup,
        message_thread_id=game_thread_id
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("night_target_"))
def night_phase_callback(call):
    global mafia_vote, commissar_check, doctor_heal, journalist_targets

    caller_id = call.from_user.id
    target_id = int(call.data.replace("night_target_", ""))

    if caller_id not in players or not players[caller_id]["alive"]:
        bot.answer_callback_query(call.id, text="👻 Призраки не могут голосовать ночью!", show_alert=True)
        return

    role = players[caller_id]["role"]

    if role == "Мафия":
        if mafia_vote:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже сделал выстрел этой ночью!", show_alert=True)
            return
        mafia_vote = target_id
        bot.answer_callback_query(call.id, text=f"🩸 Цель выбрана: {players[target_id]['name']}.", show_alert=True)

    elif role == "Комиссар":
        if commissar_check:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже проверил одного игрока!", show_alert=True)
            return
        commissar_check = target_id
        target_role = players[target_id]["role"]
        bot.answer_callback_query(call.id, text=f"🔍 {players[target_id]['name']} — это {target_role}!", show_alert=True)

    elif role == "Доктор":
        if doctor_heal:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже выбрал, кого спасти!", show_alert=True)
            return
        doctor_heal = target_id
        bot.answer_callback_query(call.id, text=f"🚑 Ты лечишь {players[target_id]['name']}.", show_alert=True)

    # 📑 ХОД ЖУРНАЛИСТА (Вставлять после блока Доктора)
    elif role == "Журналист":
        if target_id in journalist_targets:
            bot.answer_callback_query(call.id, text="⚠️ Вы уже выбрали этого игрока! Выберите другого.", show_alert=True)
            return
            
        # Заносим ID выбранного игрока в список
        journalist_targets.append(target_id)
        
        # Если это только ПЕРВЫЙ выбор
        if len(journalist_targets) == 1:
            bot.answer_callback_query(call.id, text=f"📑 Первый игрок выбран ({players[target_id]['name']}). Теперь выберите второго!", show_alert=True)
            return  # Даем кликнуть второй раз
            
        # Если это ВТОРОЙ выбор — проводим расследование!
        elif len(journalist_targets) == 2:
            id1 = journalist_targets[0]
            id2 = journalist_targets[1]
            
            # Определяем команды (Мафия — сама по себе, остальные — команда Города)
            team1 = "Мафия" if players[id1]["role"] == "Мафия" else "Город"
            team2 = "Мафия" if players[id2]["role"] == "Мафия" else "Город"
            
            # Сравниваем их команды
            if team1 == team2:
                result_text = "📰 ЖУРНАЛИСТСКОЕ РАССЛЕДОВАНИЕ:\n\n🔍 Эти два игрока играют за ОДНУ И ТУ ЖЕ команду! 👀"
            else:
                result_text = "📰 ЖУРНАЛИСТСКОЕ РАССЛЕДОВАНИЕ:\n\n🔍 Эти два игрока играют за РАЗНЫЕ команды! 🎭"
                
            # Тайно отправляем результат Журналисту в личные сообщения
            bot.send_message(chat_id=call.from_user.id, text=result_text, parse_mode='Markdown')
            bot.answer_callback_query(call.id, text="👌 Расследование завершено! Результат отправлен в ЛС.", show_alert=True)


    else:
        bot.answer_callback_query(call.id, text="🔹 Ты мирный житель! Спи до утра. 💤", show_alert=True)
        return

    is_commissar_alive = any(p['alive'] and p['role'] == 'Комиссар' for p in players.values())
    is_doctor_alive = any(p['alive'] and p['role'] == 'Доктор' for p in players.values())
    is_journalist_alive = any(p['alive'] and p['role'] == 'Журналист' for p in players.values())

    mafia_done = mafia_vote is not None
    commissar_done = commissar_check is not None or not is_commissar_alive
    doctor_done = doctor_heal is not None or not is_doctor_alive
    journalist_done = len(journalist_targets) == 2 or not is_journalist_alive

    if mafia_done and commissar_done and doctor_done and journalist_done:
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
        except Exception:
            pass

        start_day_phase()

# =====================================================================
# ДНЕВНАЯ ФАЗА
# =====================================================================
def start_day_phase():
    global mafia_vote, commissar_check, doctor_heal, day_votes, journalist_targets

    if mafia_vote and mafia_vote in players:
        if mafia_vote == doctor_heal:
            morning_text = (
                "☀️ ДОБРОЕ УТРО, ГОРОД! ☀️\n\n"
                "🕊 Мафия устроила засаду, но ДОКТОР успел спасти жертву! 🚑✨"
            )
        else:
            players[mafia_vote]["alive"] = False
            victim_name = players[mafia_vote]["name"]
            morning_text = (
                "☀️ ДОБРОЕ УТРО, ГОРОД! ☀️\n\n"
                f"❌ Этой ночью мафия убила: {victim_name}."
            )
    else:
        morning_text = "☀️ ДОБРОЕ УТРО! Ночью ничего не произошло. 😎"

    bot.send_message(
        chat_id=game_chat_id,
        text=morning_text,
        message_thread_id=game_thread_id
    )

    mafia_vote = None
    commissar_check = None
    doctor_heal = None
    journalist_targets = []

    if check_game_over():
        return

    day_votes.clear()
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        telebot.types.InlineKeyboardButton(text=p["name"], callback_data=f"day_kick_{uid}")
        for uid, p in players.items() if p["alive"]
    ]
    markup.add(*buttons)

    # Отправляем сообщение Дневного Суда с кнопками голосования
    msg = bot.send_message(
        chat_id=game_chat_id,
        text="⚖️ ДНЕВНОЙ СУД: выберите, кого казнить сегодня!",
        reply_markup=markup,
        message_thread_id=game_thread_id
    )
    
    # 📌 АВТО-ЗАКРЕПЛЕНИЕ: фиксируем это сообщение вверху чата
    try:
        bot.pin_chat_message(chat_id=game_chat_id, message_id=msg.message_id, disable_notification=True)
    except Exception:
        pass

@bot.callback_query_handler(func=lambda call: call.data.startswith("day_kick_"))
def day_phase_callback(call):
    global day_votes, game_active

    caller_id = call.from_user.id
    target_id = int(call.data.replace("day_kick_", ""))

    if caller_id not in players or not players[caller_id]["alive"]:
        bot.answer_callback_query(call.id, text="👻 Призраки не голосуют!", show_alert=True)
        return

    if caller_id in day_votes:
        bot.answer_callback_query(call.id, text="⚠️ Вы уже проголосовали!", show_alert=True)
        return

    day_votes[caller_id] = target_id
    bot.answer_callback_query(call.id, text=f"👌 Голос против {players[target_id]['name']} принят!")

    total_alive = len([p for p in players.values() if p["alive"]])

    if len(day_votes) >= total_alive:
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
        except Exception:
            pass

        votes_list = list(day_votes.values())
        most_voted_target = Counter(votes_list).most_common(1)[0][0]
        players[most_voted_target]["alive"] = False

        bot.send_message(
            chat_id=game_chat_id,
            text=(
                "⚖️ РЕШЕНИЕ ГОРОДА ПРИНЯТО!\n\n"
                f"Казнён игрок {players[most_voted_target]['name']}. "
                f"Его роль: {players[most_voted_target]['role']}! 🕵️‍♂️💀"
            ),
            message_thread_id=game_thread_id
        )

        day_votes.clear()

        # 📌 ОТКРЕПЛЯЕМ старое сообщение дневного суда
        try:
            bot.unpin_chat_message(chat_id=game_chat_id)
        except Exception:
            pass

        if not check_game_over():
            start_night_phase()


def check_game_over():
    global game_active

    mafia_alive = sum(1 for p in players.values() if p["role"] == "Мафия" and p["alive"])
    citizens_alive = sum(1 for p in players.values() if p["role"] != "Мафия" and p["alive"])

    if mafia_alive == 0:
        bot.send_message(
            chat_id=game_chat_id,
            text="🎉 ГОРОД ПОБЕДИЛ! 🎉\n\nВся мафия уничтожена! 🏆",
            message_thread_id=game_thread_id
        )
        game_active = False
        return True
    elif mafia_alive >= citizens_alive:
        bot.send_message(
            chat_id=game_chat_id,
            text="🕵️‍♂️ МАФИЯ ПОБЕДИЛА! 🕵️‍♂️\n\nГород повержен... 🩸",
            message_thread_id=game_thread_id
        )
        game_active = False
        return True
    return False


# =====================================================================
# ЗАПУСК
# =====================================================================
if __name__ == "__main__":
    print("Бот-Мафия запущен...")
    while True:
        try:
            bot.infinity_polling(skip_pending=True)
        except Exception as e:
            print(f"Сбой сети Telegram: {e}. Перезапуск через 10 секунд...")
            time.sleep(10)
