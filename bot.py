import logging
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler,
    ConversationHandler,
    filters,
    ContextTypes
)

import config
from database import Database
from api_handler import RecipeAPI
from keyboards import *

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация
db = Database()
api = RecipeAPI()

# Хранилище временных данных
user_sessions = {}

# ========== ОСНОВНЫЕ КОМАНДЫ ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    db.add_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        "Я - бот с рецептами! Вот что я умею:\n\n"
        "🔍 <b>Поиск рецептов</b> - найду рецепты по названию\n"
        "⭐ <b>Избранное</b> - сохраняй понравившиеся рецепты\n"
        "📊 <b>Рейтинг</b> - оценивай рецепты от 1 до 5 звезд\n"
        "🎥 <b>Видео</b> - показываю видеорецепты, если они есть\n\n"
        "Выбери действие ниже 👇",
        reply_markup=main_menu(),
        parse_mode='HTML'
    )
    return config.SEARCHING

async def search_recipes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало поиска рецептов"""
    await update.message.reply_text(
        "🔍 Введите название блюда для поиска:\n"
        "(например: pasta, pizza, soup)",
        reply_markup=main_menu()
    )
    return config.SEARCHING

async def handle_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка поискового запроса"""
    query = update.message.text.strip()

    if not query:
        await update.message.reply_text("Пожалуйста, введите название блюда.")
        return config.SEARCHING

    await update.message.reply_text("🔎 Ищу рецепты...")

    # Поиск рецептов через API
    recipes = api.search_recipes(query)
    user_id = update.effective_user.id

    if not recipes:
        await update.message.reply_text(
            "😔 Рецепты не найдены. Попробуйте другое название на английском (например, pasta, soup, cake).",
            reply_markup=main_menu()
        )
        return config.SEARCHING

    # Сохраняем найденные рецепты в сессии пользователя
    user_sessions[user_id] = {
        'recipes': recipes,
        'current_index': 0
    }

    # Показываем первый рецепт
    await show_recipe(update, context, user_id)
    return config.SEARCHING

async def show_recipe(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id=None):
    """Показ рецепта"""
    if user_id is None:
        user_id = update.effective_user.id
    
    if user_id not in user_sessions or not user_sessions[user_id]['recipes']:
        if update.callback_query:
            await update.callback_query.message.reply_text(
                "Рецепты не найдены. Попробуйте снова.",
                reply_markup=main_menu()
            )
            await update.callback_query.answer()
        else:
            await update.message.reply_text(
                "Рецепты не найдены. Попробуйте снова.",
                reply_markup=main_menu()
            )
        return
    
    session = user_sessions[user_id]
    recipe_index = session['current_index']
    recipe = session['recipes'][recipe_index]
    
    # Проверяем, есть ли рецепт в избранном
    is_favorite = db.is_favorite(user_id, recipe['id'])
    
    # Форматируем сообщение
    message = api.format_recipe_message(recipe, show_video=True)
    
    # Отправляем фото и описание
    if update.callback_query:
        await update.callback_query.message.reply_photo(
            photo=recipe['image'],
            caption=message,
            reply_markup=recipe_keyboard(recipe['id'], is_favorite),
            parse_mode='HTML'
        )
        await update.callback_query.answer()
    else:
        await update.message.reply_photo(
            photo=recipe['image'],
            caption=message,
            reply_markup=recipe_keyboard(recipe['id'], is_favorite),
            parse_mode='HTML'
        )

async def show_favorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать избранные рецепты"""
    user_id = update.effective_user.id
    favorites = db.get_favorites(user_id)
    
    if not favorites:
        await update.message.reply_text(
            "📭 У вас пока нет избранных рецептов.\n\n"
            "Добавьте рецепты через поиск!",
            reply_markup=main_menu()
        )
        return config.SEARCHING
    
    # Сохраняем избранное в сессии для пагинации
    user_sessions[user_id] = {
        'favorites': favorites,
        'fav_page': 0
    }
    
    await update.message.reply_text(
        f"⭐ <b>Ваши избранные рецепты</b> ({len(favorites)}):\n"
        "Рецепты отсортированы по вашему рейтингу (5⭐ сверху)\n\n"
        "Выберите рецепт для просмотра:",
        reply_markup=favorites_keyboard(favorites, page=0),
        parse_mode='HTML'
    )
    return config.VIEWING_FAVORITES

# ========== CALLBACK ОБРАБОТЧИКИ ==========

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка callback запросов"""
    query = update.callback_query
    user_id = update.effective_user.id
    data = query.data
    
    await query.answer()
    
    # Добавить в избранное
    if data.startswith('add_'):
        recipe_id = data.split('_')[1]
        if user_id in user_sessions and 'recipes' in user_sessions[user_id]:
            recipes = user_sessions[user_id]['recipes']
            recipe = next((r for r in recipes if r['id'] == recipe_id), None)
            if recipe:
                db.add_to_favorites(user_id, recipe_id, recipe)
                await query.message.edit_caption(
                    caption=query.message.caption + "\n\n✅ <b>Добавлено в избранное!</b>",
                    parse_mode='HTML',
                    reply_markup=recipe_keyboard(recipe_id, is_favorite=True)
                )
    
    # Удалить из избранное
    elif data.startswith('remove_'):
        recipe_id = data.split('_')[1]
        db.remove_from_favorites(user_id, recipe_id)
        await query.message.edit_caption(
            caption=query.message.caption + "\n\n❌ <b>Удалено из избранного</b>",
            parse_mode='HTML',
            reply_markup=recipe_keyboard(recipe_id, is_favorite=False)
        )
    
    # Оценить рецепт
    elif data.startswith('rate_'):
        recipe_id = data.split('_')[1]
        await query.message.edit_caption(
            caption=query.message.caption + "\n\n⭐ <b>Оцените этот рецепт:</b>",
            parse_mode='HTML',
            reply_markup=rating_keyboard(recipe_id)
        )
    
    # Установить рейтинг
    elif data.startswith('setrate_'):
        _, recipe_id, rating = data.split('_')
        db.update_rating(user_id, recipe_id, int(rating))
        await query.message.edit_caption(
            caption=query.message.caption + f"\n\n✅ <b>Рейтинг обновлен: {rating}⭐</b>",
            parse_mode='HTML',
            reply_markup=recipe_keyboard(recipe_id, is_favorite=True)
        )
    
    # Показать избранный рецепт
    elif data.startswith('viewfav_'):
        recipe_id = data.split('_')[1]
        if user_id in user_sessions and 'favorites' in user_sessions[user_id]:
            favorites = user_sessions[user_id]['favorites']
            recipe = next((r for r in favorites if r['id'] == recipe_id), None)
            if recipe:
                message = api.format_recipe_message(recipe, show_video=True)
                rating = recipe.get('user_rating', 0)
                if rating > 0:
                    message += f"\n\n⭐ <b>Ваша оценка:</b> {rating}/5"
                await query.message.edit_text(
                    text=message,
                    reply_markup=recipe_keyboard(recipe_id, is_favorite=True),
                    parse_mode='HTML'
                )
    
    # Пагинация избранного
    elif data.startswith('favpage_'):
        page = int(data.split('_')[1])
        if user_id in user_sessions and 'favorites' in user_sessions[user_id]:
            favorites = user_sessions[user_id]['favorites']
            user_sessions[user_id]['fav_page'] = page
            await query.message.edit_text(
                text=f"⭐ <b>Ваши избранные рецепты</b> ({len(favorites)}):\n"
                     "Рецепты отсортированы по вашему рейтингу (5⭐ сверху)\n\n"
                     "Выберите рецепт для просмотра:",
                reply_markup=favorites_keyboard(favorites, page=page),
                parse_mode='HTML'
            )
    
    # Новый поиск
    elif data == 'new_search':
        await query.message.reply_text(
            "🔍 Введите название блюда для поиска:",
            reply_markup=main_menu()
        )
        return config.SEARCHING
    
    # Искать еще
    elif data == 'search_again':
        if user_id in user_sessions and 'recipes' in user_sessions[user_id]:
            session = user_sessions[user_id]
            session['current_index'] += 1
            if session['current_index'] < len(session['recipes']):
                await show_recipe(update, context, user_id)
            else:
                await query.message.reply_text(
                    "📭 Больше рецептов по этому запросу нет.\n"
                    "Попробуйте новый поиск!",
                    reply_markup=main_menu()
                )
                return config.SEARCHING
    
    # Назад к рецепту
    elif data.startswith('back_'):
        recipe_id = data.split('_')[1]
        if user_id in user_sessions and 'recipes' in user_sessions[user_id]:
            recipes = user_sessions[user_id]['recipes']
            recipe = next((r for r in recipes if r['id'] == recipe_id), None)
            if recipe:
                is_favorite = db.is_favorite(user_id, recipe_id)
                message = api.format_recipe_message(recipe, show_video=True)
                await query.message.edit_caption(
                    caption=message,
                    parse_mode='HTML',
                    reply_markup=recipe_keyboard(recipe_id, is_favorite)
                )

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена текущего действия"""
    await update.message.reply_text(
        "Действие отменено. Используйте меню для выбора действия.",
        reply_markup=main_menu()
    )
    return ConversationHandler.END

# ========== ЗАПУСК БОТА ==========

def main():
    """Запуск бота"""
    # Создаем Application
    application = Application.builder().token(config.BOT_TOKEN).build()
    
    # Создаем ConversationHandler
    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler('start', start),
            MessageHandler(filters.Regex('^(🔍 Поиск рецептов)$'), search_recipes),
            MessageHandler(filters.Regex('^(⭐ Мои избранные рецепты)$'), show_favorites)
        ],
        states={
            config.SEARCHING: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search),
                CallbackQueryHandler(handle_callback, pattern='^(search_again|new_search)'),
            ],
            config.VIEWING_FAVORITES: [
                CallbackQueryHandler(handle_callback, pattern='^(viewfav_|favpage_|new_search)'),
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
        allow_reentry=True
    )
    
    # Добавляем обработчики
    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(MessageHandler(
        filters.Regex('^(🔍 Поиск рецептов|⭐ Мои избранные рецепты)$'), 
        search_recipes
    ))
    
    # Запускаем бота
    print("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()