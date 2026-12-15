import asyncio, sys, os
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import GetMe
from aiogram.types import CallbackQuery, Chat, Message, MessageEntity, Update, User
import bot as B

class Fake(BaseSession):
    def __init__(s): super().__init__(); s.sent = []
    async def close(s): pass
    async def stream_content(s, *a, **k): yield b""
    async def make_request(s, bot, method, timeout=None):
        if isinstance(method, GetMe): return User(id=9, is_bot=True, first_name="B", username="b")
        t = getattr(method, "text", None) or getattr(method, "caption", None)
        if t is not None:
            s.sent.append((t, getattr(method, "reply_markup", None)))
            return Message(message_id=1, date=datetime.now(), chat=Chat(id=1, type="private"), text=t)
        return True

async def main():
    sess = Fake(); bot = Bot("1:T", session=sess)
    from aiogram import Dispatcher
    dp = Dispatcher(); dp.include_router(B.router)
    u = User(id=1, is_bot=False, first_name="U"); ch = Chat(id=1, type="private")
    m = Message(message_id=1, date=datetime.now(), chat=ch, from_user=u, text="/start", entities=[MessageEntity(type="bot_command", offset=0, length=6)])
    await dp.feed_update(bot, Update(update_id=1, message=m))
    text, kb = sess.sent[-1]
    assert "PRIME" in text and "@sekir_suport" in text
    datas = [b.callback_data or b.url for r in kb.inline_keyboard for b in r]
    assert {"own", "c:clothes", "c:tech", "c:other", "https://t.me/sekir_suport"} <= set(datas), datas
    for d in ["c:clothes", "c:tech", "c:other", "own", "menu"]:
        n = len(sess.sent)
        cb = CallbackQuery(id="1", from_user=u, chat_instance="x", data=d, message=Message(message_id=2, date=datetime.now(), chat=ch, text="x"))
        await dp.feed_update(bot, Update(update_id=2, callback_query=cb))
        assert len(sess.sent) > n, d
        t, k = sess.sent[-1]
        if d.startswith("c:"):
            assert "Замовити" in str(k) and "t.me/sekir_suport" in str(k)
    print("OK", len(sess.sent))
asyncio.run(main())
