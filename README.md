# 🌤️ Weather Israel MCP Server

MCP Server לתחזית מזג אויר ישראלית עם Playwright ו-Gemini.

## 📌 תיאור

פרויקט זה מממש MCP Server שמאפשר ל-LLM (Gemini) לשלוף תחזיות מזג אויר מאתר weather2day.co.il באמצעות אוטומציה של דפדפן.

## 🛠️ טכנולוגיות

- **MCP SDK** - פרוטוקול התקשורת
- **Playwright** - אוטומציה של דפדפן
- **Gemini API** - מודל LLM של Google
- **Python 3.13+**

## 📦 התקנה

1. התקנת תלויות:
```bash
uv sync
```

2. התקנת Chromium:
```bash
uv run playwright install chromium
```

3. יצירת קובץ `.env`:
```
GEMINI_API_KEY=your_api_key_here
```

## 🚀 הרצה

```bash
python -m uv run host.py
```

## 💬 דוגמאות שימוש

```
מה מזג האוויר בתל אביב?
What's the weather in Jerusalem?
מה התחזית לחיפה?
```

## 🔧 הכלים

1. **open_weather_forecast_israel()** - פותח דפדפן
2. **enter_weather_forecast_city_israel(city)** - מזין עיר
3. **select_weather_forecast_city_israel()** - בוחר עיר
4. **get_weather_page_content()** - מחלץ תחזית

## 🔄 תהליך העבודה

1. Gemini מנתח שאלה
2. פותח דפדפן ונכנס לאתר
3. מזין שם עיר
4. בוחר מהרשימה
5. מחלץ תחזית
6. Gemini מנסח תשובה

## 📚 מבנה

```
MCP/
├── weather_Israel.py    # MCP Server לישראל ⭐
├── weather_USA.py       # MCP Server לארה"ב
├── host.py             # Gemini integration
├── client.py           # MCP Client
└── README.md
```
