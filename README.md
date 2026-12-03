# Telegram name clock

## Railway variables
Required: API_ID, API_HASH, SESSION

Optional:
- NAME_TEXT     (default Reza)
- TEMPLATE      (default "{name} | {time}")
- LAST_NAME_TEMPLATE (default empty)
- NAME_FONT     (default bold_italic) one name, a comma list to rotate, or "random"
- CLOCK_FONT    (default negative_circled) e.g. bold, monospace, persian_digits
- ROTATE_MINUTES (default 60) how often to switch when several fonts are listed
- CLOCK_FORMAT  24 or 12
- TIMEZONE      (default Asia/Tehran)

## Live commands (send in Saved Messages)
/help /fonts /preview /font <name> /clockfont <name> /name <text> /template <text> /pause /resume /status
Changes made by commands reset to the Railway variables when the service restarts.

## Away auto-reply
When you have had no activity for OFFLINE_AFTER_MINUTES and someone writes to you in a private chat:
1st message -> one automatic text, later messages -> only an emoji reaction.
Activity = you send a message or read a chat from any device. Groups, channels and bots are ignored.

Optional variables:
- AUTO_REPLY (1/0, default 1)
- AUTO_REPLY_TEXT (use \n for a new line, {name} = sender's first name)
- AUTO_REPLY_EMOJI (default 👍)
- OFFLINE_AFTER_MINUTES (default 10)
- AUTO_REPLY_CONTACTS_ONLY (1/0, default 0)
- AUTO_REPLY_RESET_HOURS (default 12): after this a chat gets a fresh text again

Commands: /autoreply on|off, /autotext <text>, /reaction <emoji>, /offlineafter <min>, /autostatus
