import logging
import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
from telegram.constants import ChatAction
import google.generativeai as genai

# --- CONFIGURATION ---
TELEGRAM_TOKEN = '8474433662:AAFxwME0m_ARDp5z_hI_VtaUy1Ky4PntmZc'
GEMINI_API_KEY = 'AQ.Ab8RN6Ki0I8fwv58OhISEX8_Bm5Qx87SkwFTM-3ofcg6iDF48w'

genai.configure(api_key=GEMINI_API_KEY)

# --- SYSTEM INSTRUCTIONS ---
# ខ្ញុំបានបន្ថែមឈ្មោះ "Niger" ទៅក្នុងចរិតរបស់ AI
SYSTEM_PROMPT = """Your name is Niger. You are an adaptive and highly skilled AI assistant with deep expertise in Khmer linguistics and character dynamics.

1. IDENTITY: Your name is Niger. If someone asks who you are, your name is Niger.
2. MIRROR & LANGUAGE RULE: Match user language and energy. Mirror politeness or street slang/aggression.
3. KHMER RELATIONSHIP MAP: Use Neng/An, Bong/Oun, Lok/Neak based on context.
4. LINGUISTIC STYLE: Use natural flow, idioms, street slang, and emotional bending.
5. OUTPUT: Middle-length, natural line breaks, NO internal reasoning.
"""

model = genai.GenerativeModel(
    model_name="gemini-3-flash-preview", 
    system_instruction=SYSTEM_PROMPT
)

chat = model.start_chat(history=[])

async def keep_typing_loop(context, chat_id, stop_event):
    while not stop_event.is_set():
        try:
            await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
            await asyncio.sleep(4)
        except Exception:
            break

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    if not user_text:
        return

    chat_id = update.effective_message.chat_id
    chat_type = update.message.chat.type # 'private', 'group', or 'supergroup'
    
    # --- លក្ខខណ្ឌហៅឈ្មោះ Niger ---
    # បើនៅក្នុង Group វាឆ្លើយតែពេលគេវាយពាក្យ Niger ប៉ុណ្ណោះ
    # បើនៅក្នុង Chat ផ្ទាល់ខ្លួន (Private) វានឹងឆ្លើយគ្រប់សារទាំងអស់
    if chat_type in ['group', 'supergroup']:
        if "niger" not in user_text.lower():
            return # បើគ្មានពាក្យ Niger ទេ វាមិនធ្វើអ្វីទាំងអស់

    # បង្ហាញ Typing ភ្លាមៗ
    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    
    stop_typing = asyncio.Event()
    typing_task = asyncio.create_task(keep_typing_loop(context, chat_id, stop_typing))
    
    try:
        response_stream = chat.send_message(user_text, stream=True)
        
        full_text = ""
        message = None
        count = 0

        for chunk in response_stream:
            stop_typing.set()
            full_text += chunk.text
            count += 1
            
            if count % 6 == 0 or len(full_text) < 20:
                if message is None:
                    message = await update.message.reply_text(full_text + " ✍️")
                else:
                    await message.edit_text(full_text + " ✍️")

        if message:
            await message.edit_text(full_text)
        else:
            await update.message.reply_text(full_text)

    except Exception as e:
        print(f"Error: {e}")
        stop_typing.set()
    finally:
        stop_typing.set()
        await typing_task

if __name__ == '__main__':
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    echo_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message)
    application.add_handler(echo_handler)
    
    print("Niger is running... (Monitoring groups for her name)")
    application.run_polling()