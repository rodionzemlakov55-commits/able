import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Импортируем ваш модуль работы с БД (имя может отличаться, проверьте ваш код)
from system.Bd import porster 

async def main():
    print("🔍 Ищем последние находки для search_id = 1...\n")
    
    try:
        # Эта функция должна быть в вашем storage.py. 
        # Если она называется иначе (например, get_notifications), поправьте имя.
        # Если её нет, мы сделаем прямой SQL-запрос ниже.
        results = await porster.get_notifications_by_search_id(1) 
        
        if not results:
            print("⚠️ В базе пока пусто. Возможно, парсер ничего не нашел или таблица называется иначе.")
            return
            
        for item in results:
            print(f"📦 {item.get('title', 'Без названия')}")
            print(f"💰 {item.get('price', 'Цена не указана')} ₽")
            print(f"🔗 {item.get('url', 'Нет ссылки')}\n")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        print("💡 Попробуйте посмотреть через sqlite3 напрямую, как описано выше.")

if __name__ == "__main__":
    asyncio.run(main())