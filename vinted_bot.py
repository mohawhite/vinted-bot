#!/usr/bin/env python3
"""
Bot Telegram pour générer des annonces Vinted
Utilise Google Gemini pour générer le contenu
"""

import logging
import google.generativeai as genai
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ─── Configuration ────────────────────────────────────────────────────────────
TELEGRAM_TOKEN = "8266661936:AAEbk7hmV_cgr8NDCIKLIUW3uTJr7dr063Q"
GEMINI_API_KEY = "AIzaSyCSl94Ani9WYcHMNVRr-dbbRhuEFTjC39Q"

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── Etapes de la conversation ────────────────────────────────────────────────
ARTICLE, ETAT, TAILLE, PRIX, MARQUE = range(5)

# ─── Prompt Gemini ────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """Tu es un particulier qui vend ses affaires sur Vinted.
Tu génères des annonces courtes, naturelles et efficaces pour vendre rapidement.

Règles STRICTES :
- AUCUN emoji dans le texte
- Ton naturel, comme un vrai particulier (pas trop formel, pas du marketing)
- Titre accrocheur et court (max 10 mots)
- Description concise de 3-5 lignes
- Mentionne toujours : envoi rapide et soigné
- Termine TOUJOURS par des hashtags pertinents sur une ligne séparée
- Format hashtags : #mot1 #mot2 #mot3 (entre 5 et 8 hashtags)
- Ne mets PAS de prix dans le texte (il sera affiché séparément sur Vinted)

Format de sortie EXACT (respecte ces sections) :

TITRE :
[titre de l'annonce]

DESCRIPTION :
[description naturelle]
Envoi rapide et soigné.

[hashtags]
"""

# ─── Générateur d'annonce ─────────────────────────────────────────────────────
async def generate_annonce(article: str, etat: str, taille: str, prix: str, marque: str) -> str:
    user_input = f"""
Article : {article}
Marque : {marque if marque else 'non précisée'}
État : {etat}
Taille : {taille if taille else 'non précisée'}
Prix souhaité : {prix} euros
"""
    try:
        response = model.generate_content(
            SYSTEM_PROMPT + "\n\nGénère une annonce pour cet article :\n" + user_input
        )
        return response.text
    except Exception as e:
        logger.error(f"Erreur Gemini: {e}")
        return "Erreur lors de la génération. Réessaie dans quelques secondes."


# ─── Handlers ─────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Bienvenue sur le générateur d'annonces Vinted !\n\n"
        "Tape /nouvelle pour créer une annonce.\n"
        "Tape /aide pour plus d'infos."
    )


async def aide(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Comment utiliser ce bot :\n\n"
        "1. Tape /nouvelle\n"
        "2. Reponds aux questions (article, état, taille, prix, marque)\n"
        "3. Recois ton annonce prete a copier-coller sur Vinted\n\n"
        "L'annonce sera : naturelle, sans emoji, avec hashtags et mention envoi rapide."
    )


async def nouvelle_annonce(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "Quel article tu vends ? (ex: jean slim, veste en cuir, robe florale...)"
    )
    return ARTICLE


async def get_article(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["article"] = update.message.text.strip()

    keyboard = [
        [InlineKeyboardButton("Neuf avec etiquette", callback_data="Neuf avec etiquette")],
        [InlineKeyboardButton("Neuf sans etiquette", callback_data="Neuf sans etiquette")],
        [InlineKeyboardButton("Tres bon etat", callback_data="Tres bon etat")],
        [InlineKeyboardButton("Bon etat", callback_data="Bon etat")],
        [InlineKeyboardButton("Satisfaisant", callback_data="Satisfaisant")],
    ]
    await update.message.reply_text(
        "Quel est l'etat de l'article ?",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return ETAT


async def get_etat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["etat"] = query.data
    await query.edit_message_text(f"Etat : {query.data}")
    await query.message.reply_text(
        "Quelle taille ? (ex: S, M, L, 38, 42, unique... tape 'skip' si pas de taille)"
    )
    return TAILLE


async def get_taille(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    val = update.message.text.strip()
    context.user_data["taille"] = "" if val.lower() == "skip" else val
    await update.message.reply_text("Quel est ton prix de vente en euros ? (juste le chiffre, ex: 25)")
    return PRIX


async def get_prix(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["prix"] = update.message.text.strip()
    await update.message.reply_text(
        "Quelle marque ? (tape 'skip' si pas de marque)"
    )
    return MARQUE


async def get_marque(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    val = update.message.text.strip()
    context.user_data["marque"] = "" if val.lower() == "skip" else val

    await update.message.reply_text("Generation de ton annonce en cours...")

    annonce = await generate_annonce(
        article=context.user_data["article"],
        etat=context.user_data["etat"],
        taille=context.user_data["taille"],
        prix=context.user_data["prix"],
        marque=context.user_data["marque"],
    )

    await update.message.reply_text(
        "Voici ton annonce, copie-colle sur Vinted :\n\n" + "─" * 30 + "\n\n" + annonce + "\n\n" + "─" * 30
    )

    keyboard = [[
        InlineKeyboardButton("Generer une nouvelle version", callback_data="regenerer"),
        InlineKeyboardButton("Nouvelle annonce", callback_data="nouvelle"),
    ]]
    await update.message.reply_text(
        "Que veux-tu faire ?",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return ConversationHandler.END


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    if query.data == "regenerer":
        await query.edit_message_text("Regeneration en cours...")
        annonce = await generate_annonce(
            article=context.user_data.get("article", ""),
            etat=context.user_data.get("etat", ""),
            taille=context.user_data.get("taille", ""),
            prix=context.user_data.get("prix", ""),
            marque=context.user_data.get("marque", ""),
        )
        await query.message.reply_text(
            "Nouvelle version :\n\n" + "─" * 30 + "\n\n" + annonce + "\n\n" + "─" * 30
        )
        keyboard = [[
            InlineKeyboardButton("Generer une nouvelle version", callback_data="regenerer"),
            InlineKeyboardButton("Nouvelle annonce", callback_data="nouvelle"),
        ]]
        await query.message.reply_text(
            "Que veux-tu faire ?",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif query.data == "nouvelle":
        await query.edit_message_text("Ok, nouvelle annonce !")
        context.user_data.clear()
        await query.message.reply_text(
            "Quel article tu vends ? (ex: jean slim, veste en cuir, robe florale...)"
        )
        return ARTICLE

    return ConversationHandler.END


async def annuler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Annulation. Tape /nouvelle pour recommencer.")
    return ConversationHandler.END


# ─── Main ─────────────────────────────────────────────────────────────────────
def main() -> None:
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("nouvelle", nouvelle_annonce)],
        states={
            ARTICLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_article)],
            ETAT: [CallbackQueryHandler(get_etat)],
            TAILLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_taille)],
            PRIX: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_prix)],
            MARQUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_marque)],
        },
        fallbacks=[CommandHandler("annuler", annuler)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(button_handler))

    logger.info("Bot demarre...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
