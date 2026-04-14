import base64
import aiohttp
import json
import logging
from typing import Dict, List, Tuple
import food_bot_config as config

logger = logging.getLogger(__name__)

class FoodAnalyzer:
    """Класс для анализа еды через AI API"""
    
    def __init__(self):
        self.api_key = config.OPENAI_API_KEY
        self.model = config.OPENAI_MODEL
        self.base_url = "https://api.openai.com/v1"
        
        # Если используется альтернативный API
        if config.DEEPSEEK_API_KEY:
            self.api_key = config.DEEPSEEK_API_KEY
            self.base_url = "https://api.deepseek.com/v1"
            self.model = "deepseek-chat"
        elif config.QWEN_API_KEY:
            self.api_key = config.QWEN_API_KEY
            self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
            self.model = "qwen-vl-max"
    
    async def analyze_photo(self, photo_bytes: bytes) -> Dict:
        """
        Анализ фотографии еды
        Возвращает данные о калориях, ингредиентах и рецептах
        """
        # Кодируем изображение в base64
        base64_image = base64.b64encode(photo_bytes).decode('utf-8')
        
        prompt = """Ты профессиональный диетолог и шеф-повар. Проанализируй изображение еды и предоставь информацию в строгом JSON формате без дополнительного текста.

Верни ответ в следующем формате:
{
    "dish_name": "Название блюда",
    "nutrition": {
        "calories": 0,
        "proteins": 0.0,
        "fats": 0.0,
        "carbs": 0.0,
        "weight_grams": 0
    },
    "ingredients": ["ингредиент1", "ингредиент2"],
    "recipes": [
        {
            "name": "Название рецепта 1",
            "description": "Описание как приготовить",
            "cooking_time": "30 минут",
            "difficulty": "легко"
        },
        {
            "name": "Название рецепта 2", 
            "description": "Описание как приготовить",
            "cooking_time": "45 минут",
            "difficulty": "средне"
        }
    ],
    "health_tips": ["совет1", "совет2"]
}

Важно:
- calories - общая калорийность блюда в ккал
- proteins, fats, carbs - содержание в граммах
- weight_grams - примерный вес порции в граммах
- ingredients - список основных ингредиентов
- recipes - 2-3 варианта что можно приготовить из этих ингредиентов (или похожие блюда)
- health_tips - полезные советы по употреблению

Отвечай ТОЛЬКО JSON, без markdown и дополнительного текста."""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 1500,
            "temperature": 0.3
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"API error: {response.status} - {error_text}")
                        return None
                    
                    result = await response.json()
                    content = result['choices'][0]['message']['content']
                    
                    # Извлекаем JSON из ответа
                    json_start = content.find('{')
                    json_end = content.rfind('}') + 1
                    
                    if json_start >= 0 and json_end > json_start:
                        json_str = content[json_start:json_end]
                        data = json.loads(json_str)
                        logger.info(f"Analysis result: {data}")
                        return data
                    else:
                        logger.error("No JSON found in response")
                        return None
                        
        except Exception as e:
            logger.error(f"Error analyzing photo: {e}")
            return None
    
    def format_nutrition_info(self, data: Dict) -> str:
        """Форматирование информации о питательной ценности"""
        nutrition = data.get('nutrition', {})
        
        text = f"🍽️ **{data.get('dish_name', 'Блюдо')}**\n\n"
        text += "📊 **Пищевая ценность:**\n"
        text += f"🔥 Калории: **{nutrition.get('calories', 0)} ккал**\n"
        text += f"🥩 Белки: {nutrition.get('proteins', 0)} г\n"
        text += f"🧈 Жиры: {nutrition.get('fats', 0)} г\n"
        text += f"🍞 Углеводы: {nutrition.get('carbs', 0)} г\n"
        text += f"⚖️ Вес порции: ~{nutrition.get('weight_grams', 0)} г\n\n"
        
        # Индексы
        total = nutrition.get('proteins', 0) + nutrition.get('fats', 0) + nutrition.get('carbs', 0)
        if total > 0:
            text += f"\n📈 БЖУ: {nutrition.get('proteins', 0)*4}/{nutrition.get('fats', 0)*9}/{nutrition.get('carbs', 0)*4} ккал\n"
        
        return text
    
    def format_recipes(self, data: Dict) -> str:
        """Форматирование рецептов"""
        recipes = data.get('recipes', [])
        
        if not recipes:
            return ""
        
        text = "\n👨‍🍳 **Что можно приготовить:**\n\n"
        
        for i, recipe in enumerate(recipes, 1):
            text += f"{i}. **{recipe.get('name', 'Рецепт')}**\n"
            text += f"   {recipe.get('description', '')}\n"
            text += f"   ⏱️ {recipe.get('cooking_time', '?')} | {recipe.get('difficulty', '?')}\n\n"
        
        return text
    
    def format_health_tips(self, data: Dict) -> str:
        """Форматирование советов по здоровью"""
        tips = data.get('health_tips', [])
        
        if not tips:
            return ""
        
        text = "💡 **Полезные советы:**\n"
        for tip in tips[:3]:  # Максимум 3 совета
            text += f"• {tip}\n"
        
        return text


async def test_analysis(photo_path: str):
    """Тестовая функция для проверки анализа"""
    analyzer = FoodAnalyzer()
    
    with open(photo_path, 'rb') as f:
        photo_bytes = f.read()
    
    result = await analyzer.analyze_photo(photo_bytes)
    
    if result:
        print(analyzer.format_nutrition_info(result))
        print(analyzer.format_recipes(result))
        print(analyzer.format_health_tips(result))
    else:
        print("Анализ не удался")
