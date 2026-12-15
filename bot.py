"""PRIME — бот зі списками магазинів. Дані читаються з shops.json на кожен запит:
змінили файл — бот одразу показує нове, перезапуск не потрібен."""
import asyncio
import html
import json
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

load_dotenv()
HERE = Path(__file__).parent
SUPPORT = os.getenv("SUPPORT_USERNAME", "sekir_suport").lstrip("@")
SUPPORT_URL = f"https://t.me/{SUPPORT}"
LOGO = next((p for p in (HERE / "logo.png", HERE / "logo.jpg") if p.exists()), HERE / "logo.png")  # логотип у привітанні
e = html.escape

WELCOME = (
    "👋 Вас вітає сервіс <b>PRIME</b>!\n\n"
    "Тут ви можете переглянути список магазинів, які ми беремо в роботу.\n\n"
    f"За всіма додатковими питаннями пишіть в лс: @{SUPPORT}"
)
YOUR_SHOP = (
    "🏪 <b>Ваш Shop</b>\n\n"
    "Хочете замовити з магазину, якого немає у списках? Напишіть нам і скиньте:\n"
    "📍 гео (країну відправки)\n"
    "🔗 лінк на магазин"
)


def load() -> dict:
    return json.loads((HERE / "shops.json").read_text(encoding="utf-8"))["categories"]


def main_menu(cats: dict) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="🏪 Ваш Shop", callback_data="own")]]
    keys = list(cats)
    for i in range(0, len(keys), 2):
        rows.append([InlineKeyboardButton(text=cats[k]["title"], callback_data=f"c:{k}") for k in keys[i : i + 2]])
    rows.append([InlineKeyboardButton(text="💬 Проконсультуватися", url=SUPPORT_URL)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🛒 Замовити", url=SUPPORT_URL)],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="menu")],
        ]
    )


def format_shop(s: dict) -> str:
    label = f"<b>{e(s['name'])}</b>"
    name = f'<a href="{e(s["url"])}">{label}</a>' if s.get("url") else label
    parts = [p for p in (s.get("flags"), f"до {e(s['max'])}" if s.get("max") else "", f"{e(s['days'])} дн." if s.get("days") else "") if p]
    return f"▪️ {name}\n    {' · '.join(parts)}"


def chunks(title: str, shops: list[dict], limit: int = 3800) -> list[str]:
    out, cur = [], f"<b>{e(title)}</b>\n<i>🌍 — весь світ · «до» — максимальна сума замовлення</i>\n"
    for s in shops:
        line = "\n\n" + format_shop(s)
        if len(cur) + len(line) > limit:
            out.append(cur)
            cur = f"<b>{e(title)}</b> (продовження)\n"
        cur += line
    out.append(cur)
    return out


async def send_menu(target: Message) -> None:
    cats = load()
    if LOGO.exists():
        await target.answer_photo(FSInputFile(LOGO), caption=WELCOME, reply_markup=main_menu(cats))
    else:
        await target.answer(WELCOME, reply_markup=main_menu(cats))


from aiogram import Router  # noqa: E402

router = Router()


@router.message(CommandStart())
async def start(m: Message):
    await send_menu(m)


@router.callback_query(F.data == "menu")
async def cb_menu(cb: CallbackQuery):
    await cb.answer()
    await send_menu(cb.message)


@router.callback_query(F.data == "own")
async def cb_own(cb: CallbackQuery):
    await cb.answer()
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"✉️ Написати @{SUPPORT}", url=SUPPORT_URL)],
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="menu")],
        ]
    )
    await cb.message.answer(YOUR_SHOP, reply_markup=kb)


@router.callback_query(F.data.startswith("c:"))
async def cb_category(cb: CallbackQuery):
    await cb.answer()
    cat = load().get(cb.data[2:])
    if not cat:
        return
    parts = chunks(cat["title"], cat["shops"])
    for i, text in enumerate(parts):
        last = i == len(parts) - 1
        await cb.message.answer(text, reply_markup=order_kb() if last else None, disable_web_page_preview=True)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("Задайте BOT_TOKEN (токен від @BotFather) у .env")
    bot = Bot(token, default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True))
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
