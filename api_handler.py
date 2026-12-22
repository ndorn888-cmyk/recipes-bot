import requests
import config

class RecipeAPI:
    def __init__(self):
        self.base_url = config.API_CONFIG['themealdb']['base_url']
    
    def search_recipes(self, query):
        """Поиск рецептов по названию"""
        url = f"{self.base_url}{config.API_CONFIG['themealdb']['search']}{query}"
        try:
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get('meals'):
                return self._format_recipes(data['meals'])
            return []
        except Exception as e:
            print(f"API Error: {e}")
            return []
    
    def get_random_recipe(self):
        """Получение случайного рецепта"""
        url = f"{self.base_url}{config.API_CONFIG['themealdb']['random']}"
        try:
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get('meals'):
                return self._format_recipes(data['meals'])[0]
            return None
        except Exception as e:
            print(f"API Error: {e}")
            return None
    
    def _format_recipes(self, meals):
        """Форматирование данных рецептов из API"""
        formatted_recipes = []
        
        for meal in meals:
            # Сбор ингредиентов
            ingredients = []
            for i in range(1, 21):
                ingredient = meal.get(f'strIngredient{i}')
                measure = meal.get(f'strMeasure{i}')
                if ingredient and ingredient.strip():
                    ingredients.append(f"• {measure} {ingredient}")
            
            recipe = {
                'id': meal['idMeal'],
                'name': meal['strMeal'],
                'category': meal['strCategory'],
                'area': meal['strArea'],
                'instructions': meal['strInstructions'],
                'image': meal['strMealThumb'],
                'video': meal['strYoutube'],
                'ingredients': ingredients,
                'source': meal.get('strSource', '')
            }
            formatted_recipes.append(recipe)
        
        return formatted_recipes
    
    def format_recipe_message(self, recipe, show_video=True):
        """Форматирование рецепта для отправки в Telegram"""
        # Ограничиваем длину инструкции
        instructions = recipe['instructions']
        if len(instructions) > 1000:
            instructions = instructions[:1000] + "..."
        
        message = (
            f"🍽 <b>{recipe['name']}</b>\n"
            f"📁 Категория: {recipe['category']}\n"
            f"📍 Кухня: {recipe['area']}\n\n"
            f"<b>Ингредиенты:</b>\n" + "\n".join(recipe['ingredients'][:10]) + 
            (f"\n... и ещё {len(recipe['ingredients']) - 10} ингредиентов" 
             if len(recipe['ingredients']) > 10 else "") + "\n\n"
            f"<b>Инструкция:</b>\n{instructions}\n"
        )
        
        if recipe['video'] and show_video:
            message += f"\n🎥 <b>Видеорецепт:</b>\n{recipe['video']}"
        
        if recipe['source']:
            message += f"\n\n🔗 <b>Источник:</b>\n{recipe['source']}"
        
        return message