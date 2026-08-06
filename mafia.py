import telebot
import random
import time

# =====================================================================
# НАСТРОЙКА БОТА-МАФИИ (Вставьте ваш токен ниже строго в кавычки!)
# =====================================================================
MAFIA_TOKEN = "8677809035:AAHfbTCIpTi-xddF2PjDCQpgpqhznU0ferc"
bot = telebot.TeleBot(MAFIA_TOKEN)

# Внутренняя память игры
game_active = False
game_chat_id = None
game_thread_id = None
players = {}  # {user_id: {"name": имя, "role": роль, "alive": True}}

# Минимальное количество участников для старта Мафии
MIN_PLAYERS = 3  # Для тестов оставим 3, потом для реальной игры поднимем до 4-5

# ================= ПРИНУДИТЕЛЬНАЯ ОСТАНОВКА =================
@bot.message_handler(commands=['stop'])
def stop_game(message):
    global game_active, game_chat_id, game_thread_id, players
    game_active = False
    game_chat_id = None
    game_thread_id = None
    players.clear()
    
    bot_info = bot.get_me()
    bot_link = f"https://t.me{bot_info.username}"
    
    response_text = (
        "🚨 Игра принудительно остановлена.\n\n"
        "Все участники удалены, можно начинать сбор заново.\n"
        f"⚠️ Пожалуйста, убедитесь, что вы запустили команду '/start' в ЛС у бота: @CrazyCrewMafiaBot"
    )
    bot.send_message(
        chat_id=message.chat.id, 
        text=response_text, 
        message_thread_id=message.message_thread_id, 
        parse_mode='Markdown'
    )

@bot.message_handler(commands=['mafia'])
def start_mafia_lobby(message):
    global game_active, game_chat_id, game_thread_id, players
    
    if game_active:
        bot.reply_to(message, "🕵️‍♂️ **Игра уже идет или лобби заполняется!** Ожидайте окончания текущего раунда.", parse_mode='Markdown')
        return
        
    # Запускаем сбор игроков и намертво привязываемся к текущей Теме чата!
    game_active = True
    players.clear()
    game_chat_id = message.chat.id
    game_thread_id = message.message_thread_id
    
    markup = telebot.types.InlineKeyboardMarkup()
    btn_join = telebot.types.InlineKeyboardButton(text="🎭 УЧАСТВОВАТЬ", callback_data="mafia_join")
    btn_start = telebot.types.InlineKeyboardButton(text="🎬 НАЧАТЬ ИГРУ", callback_data="mafia_start_game")
    markup.row(btn_join, btn_start)
    
    text = (
        "🕵️‍♂️🎭 **ГОРОД ЗАСЫПАЕТ... ОБЪЯВЛЕН СБОР В МАФИЮ!** 🎭🕵️‍♂️\n\n"
        "Альянс CrazyCrew, пришло время узнать, кто скрывается среди нас! "
        "Жмите кнопку ниже, чтобы занять место в лобби.\n\n"
        "🟢 Записались: *0 человек*"
    )
    
    bot.send_message(
        chat_id=game_chat_id,
        text=text,
        reply_markup=markup,
        message_thread_id=game_thread_id,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data in ["mafia_join", "mafia_start_game"])
def mafia_lobby_callback(call):
    global game_active, players, game_chat_id, game_thread_id, MIN_PLAYERS
    
    # Сценарий 1: Участник жмет кнопку входа в игру
    if call.data == "mafia_join":
        if not game_active:
            bot.answer_callback_query(call.id, text="❌ Сбор в игру уже закрыт!", show_alert=True)
            return
            
        user_id = call.from_user.id
        user_name = call.from_user.first_name
        
        if user_id in players:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже в лобби! Жди начала игры.", show_alert=True)
            return
            
        # Добавляем игрока в базу данных
        players[user_id] = {"name": user_name, "role": None, "alive": True}
        bot.answer_callback_query(call.id, text="✅ Ты успешно записан на игру!", show_alert=False)
        
        # Обновляем список участников прямо в главном сообщении
        player_names = ", ".join([p["name"] for p in players.values()])
        updated_text = (
            "🕵️‍♂️🎭 **ГОРОД ЗАСЫПАЕТ... ОБЪЯВЛЕН СБОР В МАФИЮ!** 🎭🕵️‍♂️\n\n"
            "Альянс CrazyCrew, пришло время узнать, кто скрывается среди нас! "
            "Жмите кнопку ниже, чтобы занять место в лобби.\n\n"
            f"🟢 Записались (*{len(players)}*): {player_names}"
        )
        
        # Возвращаем кнопки на экран
        markup = telebot.types.InlineKeyboardMarkup()
        btn_join = telebot.types.InlineKeyboardButton(text="🎭 УЧАСТВОВАТЬ", callback_data="mafia_join")
        btn_start = telebot.types.InlineKeyboardButton(text="🎬 НАЧАТЬ ИГРУ", callback_data="mafia_start_game")
        markup.row(btn_join, btn_start)
        
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=updated_text,
                reply_markup=markup,
                parse_mode='Markdown'
            )
        except Exception:
            pass
    # Сценарий 2: Создатель лобби нажимает запуск игры
    elif call.data == "mafia_start_game":
        if len(players) < MIN_PLAYERS:
            bot.answer_callback_query(call.id, text=f"🚨 Нужно минимум {MIN_PLAYERS} игрока для старта!", show_alert=True)
            return
            
        game_active = False # Закрываем лобби для новых входов
        bot.answer_callback_query(call.id, text="🎬 Игра начинается!", show_alert=False)
        
        # 🎲 РАСПРЕДЕЛЕНИЕ РОЛЕЙ
        user_ids = list(players.keys())
        random.shuffle(user_ids)
        
        # Назначаем Мафию и Комиссара (в тестовом режиме на 3+ человека)
        players[user_ids[0]]["role"] = "Мафия"
        players[user_ids[1]]["role"] = "Комиссар"
        
        # Все остальные автоматически становятся Мирными жителями
        for i in range(2, len(user_ids)):
            players[user_ids[i]]["role"] = "Мирный"
            
        # 📨 ТАЙНАЯ РАССЫЛКА РОЛЕЙ В ЛИЧКУ УЧАСТНИКАМ
        bot.send_message(chat_id=game_chat_id, text="🚀 Бот начал раздачу карт! Проверьте свои личные сообщения с ботом! 👀", message_thread_id=game_thread_id, parse_mode='Markdown')
        
        for u_id, p_info in players.items():
            role_messages = {
                "Мафия": "🕵️‍♂️ Ты — МАФИЯ! твоя задача — уничтожить честный город ночами и не выдать себя днём. 🔪",
                "Комиссар": "🤠 Ты — КОМИССАР (Шериф)! Ночью ты можешь проверить любого игрока и узнать его скрытую роль. 🔍",
                "Мирный": "🔹 Ты — МИРНЫЙ ЖИТЕЛЬ! Твоё оружие — логика. Днём ищи Мафию на общем голосовании! 🏙️"
            }
            try:
                bot.send_message(chat_id=u_id, text=role_messages[p_info["role"]], parse_mode='Markdown')
            except Exception:
                # Если игрок не запустил бота в личке, пишем предупреждение в группу
                bot.send_message(chat_id=game_chat_id, text=f"⚠️ *{p_info['name']}*, бот не смог отправить тебе роль! Срочно перейди к нему в лс и нажми /start!", message_thread_id=game_thread_id, parse_mode='Markdown')

        time.sleep(2)
        start_night_phase()

# =====================================================================
# НАСТУПЛЕНИЕ НОЧИ И КНОПКИ ХОДОВ
# =====================================================================
def start_night_phase():
    global game_chat_id, game_thread_id, players
    
    # Строим интерактивные кнопки живых игроков для ночных убийств/проверок
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    
    for u_id, p_info in players.items():
        if p_info["alive"]:
            btn = telebot.types.InlineKeyboardButton(text=p_info["name"], callback_data=f"night_target_{u_id}")
            buttons.append(btn)
            
    markup.add(*buttons)
    
    night_text = (
        "🌌 ГОРОД ЗАСЫПАЕТ... НАСТУПАЕТ НОЧЬ! 🌌\n\n"
        "Вся группа альянса CrazyCrew погружается в тишину. Просыпаются тёмные силы. 👀\n\n"
        "🩸 МАФИЯ, выберите жертву для ночного выстрела.\n"
        "🔍 КОМИССАР, выберите игрока для скрытой проверки.\n\n"
        "(Жмите на кнопки имен ниже строго в соответствии со своей ролью! Игроки без роли кнопку не трогают!) 👇"
    )
    
    bot.send_message(
        chat_id=game_chat_id,
        text=night_text,
        reply_markup=markup,
        message_thread_id=game_thread_id,
        parse_mode='Markdown'
    )

# Переменные для хранения ночных решений
mafia_vote = None
commissar_check = None

@bot.callback_query_handler(func=lambda call: call.data.startswith("night_target_"))
def night_phase_callback(call):
    global mafia_vote, commissar_check, players, game_chat_id, game_thread_id
    
    caller_id = call.from_user.id
    target_id = int(call.data.replace("night_target_", ""))
    
    # Защита: проверяем, живой ли игрок нажал на кнопку
    if caller_id not in players or not players[caller_id]["alive"]:
        bot.answer_callback_query(call.id, text="👻 Призраки не могут голосовать ночью!", show_alert=True)
        return
        
    role = players[caller_id]["role"]
    
    # 🩸 ХОД МАФИИ
    if role == "Мафия":
        if mafia_vote:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже сделал свой выстрел этой ночью!", show_alert=True)
            return
        mafia_vote = target_id
        bot.answer_callback_query(call.id, text=f"🩸 Цель выбрана! Твой выстрел летит в {players[target_id]['name']}.", show_alert=True)
        
    # 🔍 ХОД КОМИССАРА
    elif role == "Комиссар":
        if commissar_check:
            bot.answer_callback_query(call.id, text="⚠️ Ты уже проверил одного игрока!", show_alert=True)
            return
        commissar_check = target_id
        target_role = players[target_id]["role"]
        bot.answer_callback_query(call.id, text=f"🔍 Результат проверки: {players[target_id]['name']} — это {target_role}!", show_alert=True)
        
    else:
        bot.answer_callback_query(call.id, text="🔹 Ты мирный житель! Крепко спи до утра и не трогай кнопки. 💤", show_alert=True)
        return

    # Если Мафия и Комиссар сделали свои ходы (или мафия одна в тестовом режиме) — наступает Утро!
    if mafia_vote and (commissar_check or len(players) < 4):
        # Удаляем ночные кнопки из группы
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
        except Exception:
            pass
        start_day_phase()

# =====================================================================
# НАСТУПЛЕНИЕ УТРА И ДНЕВНОЙ СУД
# =====================================================================
def start_day_phase():
    global mafia_vote, commissar_check, players, game_chat_id, game_thread_id
    
    victim_name = "Никто"
    if mafia_vote and mafia_vote in players:
        players[mafia_vote]["alive"] = False
        victim_name = players[mafia_vote]["name"]
        
    bot.send_message(
        chat_id=game_chat_id,
        text=f"☀️ **ДОБРОЕ УТРО, ГОРОД! ВСЕ ПРОСЫПАЮТСЯ!** ☀️\n\nЭтой ночью мафия устроила засаду. 🩸\n\n❌ Город потерял бойца альянса: **{victim_name}**.\n\nПрямо сейчас объявляется Дневной Суд! Обсудите в чате, кто ведёт себя подозрительно, и проголосуйте на кнопках ниже! 👇",
        message_thread_id=game_thread_id,
        parse_mode='Markdown'
    )
    
    # Сбрасываем ночные голоса
    mafia_vote = None
    commissar_check = None
    
    # Проверяем условия окончания игры перед голосованием
    if check_game_over():
        return
        
    # Выводим кнопки голосования для выживших жителей
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for u_id, p_info in players.items():
        if p_info["alive"]:
            btn = telebot.types.InlineKeyboardButton(text=f"⚖️ {p_info['name']}", callback_data=f"day_kick_{u_id}")
            buttons.append(btn)
    markup.add(*buttons)
    
    bot.send_message(
        chat_id=game_chat_id,
        text="⚖️ **ГОЛОСОВАНИЕ КЛАНА CRAZYCREW:**\nВыберите игрока, которого вы хотите казнить на городском суде!",
        reply_markup=markup,
        message_thread_id=game_thread_id,
        parse_mode='Markdown'
    )

# Обработчик дневного голосования
day_votes = {} # {target_id: количество_голосов}

@bot.callback_query_handler(func=lambda call: call.data.startswith("day_kick_"))
def day_phase_callback(call):
    global day_votes, players, game_chat_id, game_thread_id, game_active
    
    caller_id = call.from_user.id
    target_id = int(call.data.replace("day_kick_", ""))
    
    # Защита: проверяем, живой ли игрок нажал на кнопку
    if caller_id not in players or not players[caller_id]["alive"]:
        bot.answer_callback_query(call.id, text="👻 Призраки не могут голосовать на суде!", show_alert=True)
        return

    # Проверяем, не голосовал ли этот игрок уже ранее в этот день
    # Для этого временно переопределим структуру day_votes: будем хранить {кто_проголосовал: за_кого}
    if caller_id in day_votes:
        bot.answer_callback_query(call.id, text="⚠️ Вы уже отдали свой голос сегодня!", show_alert=True)
        return

    # Засчитываем голос игрока
    day_votes[caller_id] = target_id
    bot.answer_callback_query(call.id, text=f"👌 Ваш голос против {players[target_id]['name']} принят!")

    # Считаем, сколько всего ЖИВЫХ игроков сейчас в игре
    total_alive = len([p for p in players.values() if p["alive"]])
    
    # Проверяем, все ли живые игроки проголосовали
    if len(day_votes) >= total_alive:
        # Убираем кнопки голосования из чата, так как все сделали выбор
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
        except Exception:
            pass

        # Подсчитываем, против кого проголосовало больше всего человек
        from collections import Counter
        votes_list = list(day_votes.values())
        most_voted_target = Counter(votes_list).most_common(1)[0][0]

        # Казним игрока, набравшего большинство голосов
        players[most_voted_target]["alive"] = False
        
        bot.send_message(
            chat_id=game_chat_id,
            text=f"⚖️ **РЕШЕНИЕ ГОРОДА ПРИНЯТО!**\n\nБольшинство проголосовало против игрока **{players[most_voted_target]['name']}**. Жители срывают с него маску... Это был: **{players[most_voted_target]['role']}**! 🕵️‍♂️💀",
            message_thread_id=game_thread_id,
            parse_mode='Markdown'
        )
        
        # Очищаем словарь голосов для следующего дня
        day_votes.clear()
        
        # СЮДА нужно вставить вызов вашей функции начала НОЧИ, например:
        # start_night_phase() 

    
    time.sleep(2)
    
    if not check_game_over():
        # Если игра продолжается, наступает новая Ночь!
        start_night_phase()

def check_game_over():
    global players, game_chat_id, game_thread_id, game_active
    
    mafia_alive = sum(1 for p in players.values() if p["role"] == "Мафия" and p["alive"])
    citizens_alive = sum(1 for p in players.values() if p["role"] != "Мафия" and p["alive"])
    
    if mafia_alive == 0:
        bot.send_message(chat_id=game_chat_id, text="🎉 ГОРОД ПОБЕДИЛ! 🎉\n\nВся мафия уничтожена! Честные бойцы CrazyCrew могут спать спокойно!🏆", message_thread_id=game_thread_id, parse_mode='Markdown')
        game_active = False
        return True
    elif mafia_alive >= citizens_alive:
        bot.send_message(chat_id=game_chat_id, text="🕵️‍♂️ МАФИЯ ПОБЕДИЛА! 🕵️‍♂️\n\nТёмные силы полностью захватили власть в чате CrazyCrew! Город повержен... 🩸😭", message_thread_id=game_thread_id, parse_mode='Markdown')
        game_active = False
        return True
    return False

# =====================================================================
# НЕУБИВАЕМЫЙ ЦИКЛ ЗАПУСКА НА СЕРВЕРЕ
# =====================================================================
if __name__ == "__main__":
    print("Бот-Мафия успешно запущен на серверах GitHub Actions...")
    while True:
        try:
            bot.infinity_polling(skip_pending=True)
        except Exception as e:
            print(f"Сбой сети Telegram: {e}. Перезапуск через 10 секунд...")
            time.sleep(10)
#
