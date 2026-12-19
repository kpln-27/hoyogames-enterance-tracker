from app.bot import keyboards as kb
from app.bot import messages as msg


async def start(message, help_requested=False):
    await message.answer(
        msg.INTRO + ("\n\n" + msg.HELP if help_requested else ""), reply_markup=kb.menu
    )
