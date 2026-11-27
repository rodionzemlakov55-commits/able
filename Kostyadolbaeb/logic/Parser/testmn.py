from curl_cffi import requests

PROXY_URL = "http://zfmBfUPQsaI7:edvMc0Gwzh3R5YDp@mobpool.proxy.market:10080" # Замените на ПРОВЕРЕННЫЙ мобильный IP

# Полностью согласованные заголовки для Android Chrome 124
HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    # КРИТИЧЕСКИ ВАЖНЫЕ ЗАГОЛОВКИ ДЛЯ МОБИЛЬНОГО CHROME:
    "Sec-CH-UA": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    "Sec-CH-UA-Mobile": "?1",          # ?1 означает "да, это мобильное устройство"
    "Sec-CH-UA-Platform": '"Android"',
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S908B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
}

def test_avito_with_cffi():
    print("🚀 Запрос через curl_cffi с исправленными заголовками...\n")
    
    url = "https://m.avito.ru/kostroma/tovary_dlya_detey_i_igrushki?q=lego"
    
    # Используем Session для автоматического управления куки (Авито их проверяет)
    session = requests.Session()
    
    try:
        response = session.get(
            url, 
            proxies={"http": PROXY_URL, "https": PROXY_URL},
            headers=HEADERS,
            impersonate="chrome124",  # Убедитесь, что у вас свежая версия curl_cffi (>= 0.6)
            timeout=15
        )
        
        # Проверка на блокировку
        if "Доступ ограничен" in response.text or "h-captcha" in response.text or "firewall__title" in response.text or response.status_code == 403:
            print("❌ БЛОКИРОВКА: Авито показывает страницу WAF/Капчи.")
            print("💡 Причина: 1) IP засвечен (дата-центр). 2) Нужна реальная эмуляция браузера.")
            return
            
        if response.status_code == 200:
            print(f"✅ УСПЕХ! Статус ответа: {response.status_code}")
            print(f"📏 Размер ответа: {len(response.text)} байт")
            
            if "lego" in response.text.lower() or "Объявления" in response.text:
                print("🎉 Контент загружен успешно! Прокси и заголовки работают.")
            else:
                print("⚠️ Страница загружена, но контент не соответствует ожиданию.")
                print("Первые 500 символов ответа:", response.text[:500])
        else:
            print(f"⚠️ Неожиданный HTTP-статус: {response.status_code}")
            
    except Exception as e:
        print(f"💥 ОШИБКА СЕТИ: {e}")

if __name__ == "__main__":
    test_avito_with_cffi()