from telegram import (
    ReplyKeyboardMarkup, 
    InlineKeyboardMarkup, 
    InlineKeyboardButton,
    KeyboardButton
)

# Главное меню
def main_menu():
    return ReplyKeyboardMarkup([
        [KeyboardButton("🔍 Поиск рецептов")],
        [KeyboardButton("⭐ Мои избранные рецепты")]
    ], resize_keyboard=True)

# Клавиатура для рецепта
def recipe_keyboard(recipe_id, is_favorite=False):
    buttons = []
    
    if is_favorite:
        buttons.append([InlineKeyboardButton(
            "❌ Удалить из избранного", 
            callback_data=f"remove_{recipe_id}"
        )])
        buttons.append([InlineKeyboardButton(
            "⭐ Оценить рецепт", 
            callback_data=f"rate_{recipe_id}"
        )])
    else:
        buttons.append([InlineKeyboardButton(
            "⭐ Добавить в избранное", 
            callback_data=f"add_{recipe_id}"
        )])
    
    buttons.append([InlineKeyboardButton(
        "🔍 Искать ещё", 
        callback_data="search_again"
    )])
    
    return InlineKeyboardMarkup(buttons)

# Клавиатура для оценки
def rating_keyboard(recipe_id):
    buttons = []
    row = []
    
    for i in range(1, 6):
        row.append(InlineKeyboardButton(
            f"{i} ⭐", 
            callback_data=f"setrate_{recipe_id}_{i}"
        ))
        if i % 3 == 0:
            buttons.append(row)
            row = []
    
    if row:
        buttons.append(row)
    
    buttons.append([InlineKeyboardButton(
        "◀️ Назад к рецепту", 
        callback_data=f"back_{recipe_id}"
    )])
    
    return InlineKeyboardMarkup(buttons)

# Клавиатура для избранных рецептов
def favorites_keyboard(recipes, page=0, per_page=5):
    buttons = []
    
    # Текущая страница
    start_idx = page * per_page
    end_idx = start_idx + per_page
    current_recipes = recipes[start_idx:end_idx]
    
    for recipe in current_recipes:
        rating = recipe.get('user_rating', 0)
        rating_stars = "⭐" * rating + "☆" * (5 - rating) if rating > 0 else "Без оценки"
        buttons.append([InlineKeyboardButton(
            f"{recipe['name']} ({rating_stars})", 
            callback_data=f"viewfav_{recipe['id']}"
        )])
    
    # Навигация
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(
            "◀️ Предыдущие", 
            callback_data=f"favpage_{page-1}"
        ))
    if end_idx < len(recipes):
        nav_buttons.append(InlineKeyboardButton(
            "Следующие ▶️", 
            callback_data=f"favpage_{page+1}"
        ))
    
    if nav_buttons:
        buttons.append(nav_buttons)
    
    buttons.append([InlineKeyboardButton(
        "🔍 Новый поиск", 
        callback_data="new_search"
    )])
    
    return InlineKeyboardMarkup(buttons)