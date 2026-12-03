"""Away auto-reply for a Telegram user account.

While you are away (no activity for OFFLINE_AFTER_MINUTES) and someone writes to you
in a private chat:
  1st message  -> one automatic text ("I'm not here right now")
  later ones   -> only an emoji reaction, no more texts

"Away" is detected from your own activity, because Telegram does not tell a
userbot whether you are online: sending a message from any device, or reading a
chat on another device, counts as activity.
"""
import asyncio
import os
import random
import time

from telethon import events
from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import ReactionEmoji


DEFAULT_TEXT = (
    "سلام {name}، وقت بخیر.\n"
    "پیام شما دریافت شد. در حال حاضر در دسترس نیستم و در اولین فرصت پاسخ می‌دهم.\n"
    "از صبوری شما سپاسگزارم."
)


def _flag(name, default):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self):
        self.enabled = _flag("AUTO_REPLY", "1")
        self.text = os.environ.get("AUTO_REPLY_TEXT", DEFAULT_TEXT).replace("\\n", "\n")
        self.emoji = os.environ.get("AUTO_REPLY_EMOJI", "👍")
        self.offline_after = int(os.environ.get("OFFLINE_AFTER_MINUTES", "10")) * 60
        self.contacts_only = _flag("AUTO_REPLY_CONTACTS_ONLY", "0")
        # After this many hours a chat gets a fresh text again.
        self.reset_after = int(os.environ.get("AUTO_REPLY_RESET_HOURS", "12")) * 3600


S = Settings()

last_activity = 0.0          # 0 = unknown, treated as away until activity is seen
replied = {}                 # chat_id -> time of the automatic text
pending = {}                 # chat_id -> until when our own outgoing message is ignored


def mark_active():
    global last_activity
    last_activity = time.time()


def is_active():
    return (time.time() - last_activity) < S.offline_after


HELP = (
    "/autoreply on|off - turn the away auto-reply on or off\n"
    "/autotext <text> - the automatic message ({name} = their first name, can be multi-line)\n"
    "/autotext default - restore the default professional text\n"
    "/reaction <emoji> - emoji used for later messages\n"
    "/offlineafter <minutes> - minutes of inactivity before you count as away\n"
    "/autostatus - show auto-reply settings"
)


def handle_command(cmd, arg):
    """Return a reply text for an auto-reply command, or None if cmd is not ours."""
    if cmd == "autoreply":
        if arg.lower() in ("on", "off"):
            S.enabled = arg.lower() == "on"
            return f"Auto-reply: {'on' if S.enabled else 'off'}"
        return "Usage: /autoreply on  or  /autoreply off"
    if cmd == "autotext":
        if arg.lower() == "default":
            S.text = DEFAULT_TEXT
            return f"Auto text restored:\n{DEFAULT_TEXT}"
        if arg:
            S.text = arg
            return f"Auto text set:\n{arg}"
        return "Usage: /autotext I'm away right now"
    if cmd == "reaction":
        if arg:
            S.emoji = arg.split()[0]
            return f"Reaction: {S.emoji}"
        return "Usage: /reaction 👍"
    if cmd == "offlineafter":
        if arg.isdigit() and int(arg) > 0:
            S.offline_after = int(arg) * 60
            return f"Away after {arg} minutes of inactivity"
        return "Usage: /offlineafter 10"
    if cmd == "autostatus":
        state = "active (will not reply)" if is_active() else "away (will reply)"
        return (
            f"auto-reply: {'on' if S.enabled else 'off'}\n"
            f"now: {state}\n"
            f"away after: {S.offline_after // 60} min\n"
            f"reaction: {S.emoji}\n"
            f"contacts only: {S.contacts_only}\n"
            f"text: {S.text}"
        )
    return None


def render_text(sender):
    """Fill {name}; if the name is unknown, drop it and the space before it."""
    name = (getattr(sender, "first_name", "") or "").strip()
    text = S.text.replace("{name}", name) if name else S.text.replace(" {name}", "").replace("{name}", "")
    return text.strip()


def setup(client, log):
    async def react(event):
        try:
            peer = await event.get_input_chat()
            await client(SendReactionRequest(
                peer=peer, msg_id=event.id, reaction=[ReactionEmoji(emoticon=S.emoji)]
            ))
            log(f"Reacted {S.emoji} in chat {event.chat_id}")
        except Exception as e:  # flood wait, emoji not allowed, deleted message...
            log("Reaction failed:", repr(e))

    @client.on(events.NewMessage(outgoing=True))
    async def on_outgoing(event):
        # Ignore the automatic texts this script sends itself.
        if pending.get(event.chat_id, 0) > time.time():
            return
        mark_active()
        if event.is_private:
            # You answered this person yourself: next time they get a fresh text.
            replied.pop(event.chat_id, None)

    @client.on(events.MessageRead(inbox=True))
    async def on_read(event):
        # You read messages on another device.
        mark_active()

    @client.on(events.NewMessage(incoming=True))
    async def on_incoming(event):
        if not S.enabled or not event.is_private or is_active():
            return

        sender = await event.get_sender()
        if (
            sender is None
            or getattr(sender, "bot", False)
            or getattr(sender, "is_self", False)
            or sender.id == 777000  # Telegram service notifications
        ):
            return
        if S.contacts_only and not getattr(sender, "contact", False):
            return

        chat = event.chat_id
        last = replied.get(chat)

        if last and time.time() - last < S.reset_after:
            await react(event)
            return

        # First message while away: claim the chat first so a quick second
        # message gets a reaction instead of a second text.
        replied[chat] = time.time()
        await asyncio.sleep(random.uniform(2, 5))
        if is_active():
            replied.pop(chat, None)
            return
        try:
            pending[chat] = time.time() + 15
            await client.send_message(chat, render_text(sender))
            log(f"Auto-reply sent in chat {chat}")
        except Exception as e:
            replied.pop(chat, None)
            log("Auto-reply failed:", repr(e))
