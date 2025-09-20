import os
import asyncio
import logging
from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.tl.types import PollAnswer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()

# Получение настроек из .env файла
API_ID = int(str(os.getenv("API_ID")))
API_HASH = os.getenv("API_HASH")
SESSION_NAME = os.getenv("SESSION_NAME", "auto_responder")
TARGET_CHAT_ID = os.getenv("TARGET_CHAT_ID") 
VOTE_DELAY_SECONDS = int(os.getenv("VOTE_DELAY_SECONDS", 5))
VOTE_OPTION_INDEX = int(os.getenv("VOTE_OPTION_INDEX", 0))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))

client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

voted_polls = set()
print(TARGET_CHAT_ID)
@client.on(events.NewMessage(chats=[int(TARGET_CHAT_ID)] if TARGET_CHAT_ID else None))
async def handler(event):
    try:
        chat = await event.get_chat()
        chat_title = getattr(chat, 'title', str(chat.id))
        
        if not hasattr(event.message.media, 'poll') or not event.message.media.poll:
            return
                
        poll = event.message.media.poll
        poll_id = poll.id
            

        if poll_id in voted_polls:
            return
                
        logger.info(f"Обнаружен новый опрос в чате '{chat_title}': {poll.question}")
        
        await asyncio.sleep(VOTE_DELAY_SECONDS)
            
        selected_option = poll.answers[0 if VOTE_OPTION_INDEX >= len(poll.answers) else VOTE_OPTION_INDEX]
        option_text = selected_option.text
            
        for attempt in range(MAX_RETRIES):
            try:
                await client(functions.messages.SendVoteRequest(
                    peer=event.chat_id,
                    msg_id=event.message.id,
                    options=[selected_option.option]
                ))
                    
                voted_polls.add(poll_id)
                
                logger.info(f"✅ Успешно проголосовали в чате '{chat_title}' за вариант #{VOTE_OPTION_INDEX + 1}: '{option_text}'")
                return
            except Exception as e:
                logger.warning(f"Попытка голосования #{attempt + 1} неудачна: {e}")
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(2)  
                
            logger.error(f"❌ Не удалось проголосовать в опросе после {MAX_RETRIES} попыток")
                

    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения: {e}")
            


async def main():
    logger.info("Запуск клиента...")
    async with client:
        await client.run_until_disconnected()


if __name__ == "__main__":
    from telethon.tl import functions
    
    asyncio.run(main())
