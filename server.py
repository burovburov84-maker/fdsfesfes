# server.py - полная версия для Railway
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
import random
import time
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-here')
CORS(app, origins="*")

# Хранилище (в реальном проекте используйте БД)
chat_history = {}
active_chats = {}

# База ответов бота
BOT_RESPONSES = {
    "greeting": ["Здравствуйте! Я виртуальный помощник Cleaner ksayton. Чем могу помочь?"],
    "not_working": ["Попробуйте запустить приложение от имени администратора."],
    "scan_issues": ["Проверьте настройки фильтра размера во вкладке «Настройки»."],
    "delete_issues": ["Файл может быть занят другой программой."],
    "analytics_info": ["Аналитика показывает процентное соотношение типов файлов."],
    "boost_info": ["Быстрая очистка удаляет временные файлы и кэш."],
    "thanks": ["Рад был помочь! Обращайтесь ещё!"]
}

KEYWORDS_MAP = {
    "greeting": ["привет", "здравствуй", "добрый"],
    "not_working": ["не работает", "ошибка", "завис"],
    "scan_issues": ["сканирование", "скан", "поиск"],
    "delete_issues": ["не удаляется", "удалить"],
    "analytics_info": ["аналитика", "категории"],
    "boost_info": ["очистка", "temp"],
    "thanks": ["спасибо", "благодарю"]
}

def analyze_message(text):
    text_clean = text.lower().strip()
    for intent, keywords in KEYWORDS_MAP.items():
        for kw in keywords:
            if kw in text_clean:
                return intent
    return None

def get_bot_response(message):
    intent = analyze_message(message)
    if intent and intent in BOT_RESPONSES:
        return random.choice(BOT_RESPONSES[intent])
    return None

@app.route('/')
def index():
    return render_template('admin_panel.html')

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

@app.route('/api/chat', methods=['POST'])
def chat_api():
    data = request.json
    user_id = data.get('user_id', 'default')
    message = data.get('message', '')
    is_specialist = data.get('is_specialist', False)
    
    print(f"📩 [{user_id}] {'Специалист' if is_specialist else 'Пользователь'}: {message}")
    
    if not message:
        return jsonify({'error': 'Empty message'}), 400
    
    # Инициализация
    if user_id not in chat_history:
        chat_history[user_id] = []
        active_chats[user_id] = {
            'status': 'active',
            'specialist': None,
            'last_message': time.time()
        }
    
    # Сохраняем сообщение
    sender = 'user' if not is_specialist else 'specialist'
    chat_history[user_id].append({
        'sender': sender,
        'message': message,
        'timestamp': datetime.now().isoformat()
    })
    
    # Если сообщение от пользователя
    if not is_specialist:
        # Проверяем специалиста
        if active_chats[user_id].get('specialist'):
            return jsonify({
                'waiting': True
            })
        else:
            response = get_bot_response(message)
            if response:
                chat_history[user_id].append({
                    'sender': 'bot',
                    'message': response,
                    'timestamp': datetime.now().isoformat()
                })
                return jsonify({
                    'response': response,
                    'is_bot': True
                })
            else:
                return jsonify({
                    'no_response': True
                })
    
    return jsonify({'status': 'ok'})

@app.route('/api/get_history/<user_id>', methods=['GET'])
def get_history(user_id):
    history = chat_history.get(user_id, [])
    return jsonify({'history': history})

@app.route('/api/get_active_chats', methods=['GET'])
def get_active_chats():
    chats = []
    for user_id, data in active_chats.items():
        if data['status'] == 'active':
            history = chat_history.get(user_id, [])
            last_msg = history[-1]['message'] if history else ''
            chats.append({
                'user_id': user_id,
                'specialist': data.get('specialist'),
                'message_count': len(history),
                'preview': last_msg[:50] if last_msg else 'Нет сообщений'
            })
    return jsonify({'chats': chats})

@app.route('/api/assign_specialist', methods=['POST'])
def assign_specialist():
    data = request.json
    user_id = data.get('user_id')
    specialist = data.get('specialist')
    
    print(f"👤 Назначение специалиста {specialist} на чат {user_id}")
    
    if user_id in active_chats:
        active_chats[user_id]['specialist'] = specialist
        
        # Добавляем приветствие от специалиста в историю
        chat_history[user_id].append({
            'sender': 'specialist',
            'message': f"Здравствуйте! Я {specialist}. Чем могу помочь?",
            'timestamp': datetime.now().isoformat()
        })
        
        return jsonify({'status': 'ok'})
    return jsonify({'error': 'Chat not found'}), 404

@app.route('/api/close_chat/<user_id>', methods=['POST'])
def close_chat(user_id):
    if user_id in active_chats:
        active_chats[user_id]['status'] = 'closed'
        return jsonify({'status': 'ok'})
    return jsonify({'error': 'Chat not found'}), 404

if __name__ == '__main__':
    # Railway сам задает порт через переменную окружения
    port = int(os.environ.get('PORT', 5000))
    print(f"🚀 Сервер запускается на порту {port}")
    print(f"📱 Откройте админ-панель: http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)