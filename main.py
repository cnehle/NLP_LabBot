import telebot
import requests
import jsons
from Class_ModelResponse import ModelResponse

# Замените 'YOUR_BOT_TOKEN' на ваш токен от BotFather
API_TOKEN = '8435255554:AAHOm9I6Gmjx_S-NzygpCxbbTcBRK8l_OYs'
bot = telebot.TeleBot(API_TOKEN)

# Словарь для хранения контекста (истории диалогов) для каждого пользователя
# Ключ: user_id, Значение: список сообщений в формате {"role": "...", "content": "..."}
user_contexts = {}

# Команды
@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "Привет! Я ваш Telegram бот с поддержкой контекста.\n"
        "Доступные команды:\n"
        "/start - вывод всех доступных команд\n"
        "/model - выводит название используемой языковой модели\n"
        "/clear - очистить историю диалога\n"
        "Я помню контекст нашего разговора!"
    )
    bot.reply_to(message, welcome_text)

@bot.message_handler(commands=['model'])
def send_model_name(message):
    # Отправляем запрос к LM Studio для получения информации о модели
    response = requests.get('http://localhost:1234/v1/models')

    if response.status_code == 200:
        model_info = response.json()
        model_name = model_info['data'][0]['id']
        bot.reply_to(message, f"Используемая модель: {model_name}")
    else:
        bot.reply_to(message, 'Не удалось получить информацию о модели.')

@bot.message_handler(commands=['clear'])
def clear_context(message):
    user_id = message.from_user.id
    
    if user_id in user_contexts:
        # Сохраняем количество сообщений для информационного ответа
        messages_count = len(user_contexts[user_id])
        # Очищаем контекст
        user_contexts[user_id] = []
        bot.reply_to(message, f"Контекст очищен! Удалено {messages_count} сообщений из истории.")
    else:
        bot.reply_to(message, "У вас еще нет истории диалога для очистки.")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    user_id = message.from_user.id
    user_query = message.text
    
    # 1. Получаем или создаем контекст для пользователя
    if user_id not in user_contexts:
        user_contexts[user_id] = []
    
    # 2. Добавляем новое сообщение пользователя в контекст
    user_contexts[user_id].append({
        "role": "user",
        "content": user_query
    })
    
    # 3. Формируем запрос с ВСЕЙ историей диалога
    request = {
        "messages": user_contexts[user_id],
        "temperature": 0.7,
        "max_tokens": -1
    }
    
    # 4. Отправляем запрос к LM Studio
    response = requests.post(
        'http://localhost:1234/v1/chat/completions',
        json=request
    )

    if response.status_code == 200:
        model_response: ModelResponse = jsons.loads(response.text, ModelResponse)
        bot_response = model_response.choices[0].message.content
        
        # 5. Добавляем ответ ассистента в контекст
        user_contexts[user_id].append({
            "role": "assistant", 
            "content": bot_response
        })
        
        # 6. Отправляем ответ пользователю
        bot.reply_to(message, bot_response)
        
        # (Опционально) Логируем размер контекста для отладки
        print(f"User {user_id}: контекст содержит {len(user_contexts[user_id])} сообщений")
        
    else:
        bot.reply_to(message, 'Произошла ошибка при обращении к модели.')

# Запуск бота
if __name__ == '__main__':
    print("Бот запущен...")
    bot.polling(none_stop=True)