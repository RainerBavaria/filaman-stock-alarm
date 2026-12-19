🌐 **English** · [Deutsch](README.de.md)

# 🔔 Stock Alarm for FilaMan

A plugin for [FilaMan](https://github.com/Fire-Devils/filaman-system) that sends you a **Telegram** message when filaments drop below their **minimum stock**, so you know in time what to reorder. You can also ask the bot about your current stock with chat commands.

![Stock Alarm in FilaMan](docs/screenshot-en.png)

> ### ℹ️ Important: only filaments with a minimum stock are monitored
> A filament is monitored **only** if it has a **minimum stock** set or belongs to a **substitute group**.
> If the field is **empty**, the filament is **not monitored** and will never trigger an alert.
> For example, to exclude filaments you won't buy again, just clear their minimum stock.

## Features

- **Minimum stock per filament**: The plugin uses the total of all spools of a filament. Empty and archived spools don't count. New spools without a stored remaining weight count with the filament's net weight, like on the FilaMan dashboard.
- **Substitute groups**: Interchangeable filaments (e.g. black PLA from two brands) share one minimum stock. You only get an alert when their combined stock runs low.
- **Fixed send times, as many as you like**: For each send time you pick the days (*daily, weekdays, weekend* or a single weekday) and a time, e.g. *weekdays 07:30* together with *Saturday 10:00*.
- **Chat commands**: `/status`, `/stock Sunlu PETG`, `/brands`, `/spools`, `/pause 3d` and more. No port forwarding needed.
- **English and German**: The plugin page follows your FilaMan language and switches automatically when you change it. Telegram messages use your FilaMan language too, or a fixed language you choose. Other languages (e.g. French) fall back to English.
- **Instant alert (optional)**: You get a short message right away when a filament newly drops below its minimum.
- **All-clear message (optional)**: You get a message once everything is restocked.
- **Nearly empty spools (optional)**: Spools below their own warning threshold are listed as well.
- **Quiet hours and pause**: No messages during quiet hours (e.g. at night). `/pause` stops the scheduled lists for a while, e.g. while you're on vacation.
- **Clickable links**: If you enter your FilaMan address, every filament in the message opens directly in FilaMan.
- **Minimum stock table**: Set the minimum stock for many filaments at once. Shows the filament number and material, every column is sortable, and you can filter by material and monitoring status. Includes search and "apply to all shown".
- **No duplicate messages**: This holds even when FilaMan runs with several worker processes.

## Disclaimer

This is a **private hobby project**, not an official FilaMan plugin. It is provided as is, without warranty and without guaranteed support. Issues and pull requests are welcome, but answers may take a while. Use at your own risk, and double-check your stock before relying on it for orders.

## Requirements

- FilaMan **2.16.0** or newer (tested with 2.16.0, 2.19.0, 3.1.0, 3.12.2 and 3.13.1)
- The FilaMan container needs internet access to `api.telegram.org`
- A Telegram account

## Installation

1. Download the latest `stock_alarm-x.y.z.zip` from [**Releases**](../../releases).
2. In FilaMan go to **Admin → Plugins → Upload ZIP** and select the file.
3. **Stock Alarm** now shows up in the navigation.

To update, upload the newer ZIP the same way. Your settings are kept.

## Setup

### 1. Create a Telegram bot

1. In Telegram, open a chat with [@BotFather](https://t.me/BotFather).
2. Send `/newbot`, then choose a name and a username (it must end in `bot`).
3. BotFather replies with a **token** like `123456789:AA…`. Copy it.
4. Open your new bot and send it `/start`. Without this first message the bot isn't allowed to write to you.

### 2. Configure the plugin

1. Open FilaMan → **Stock Alarm**.
2. Paste the token into **Telegram bot token**.
3. Click **Find chat** and pick your chat. The chat ID is filled in for you.
4. Under **Send times**, choose when the list should be sent. Add more times with **+ Add time**.
5. Tick **Stock alarm active** and click **Save**.
6. Click **Test message** to check the connection.

> 💡 **Group instead of private chat:** Add the bot to a group, write a message there, then click **Find chat**. Group IDs start with `-`.

### 3. Set minimum stock levels

At the bottom of the plugin page, under **Set minimum stock**, enter a value in grams for each filament. **An empty field means the filament is not monitored.** The *Monitoring* column shows the status of every filament, and the drop-down next to the search lets you show only monitored or only unmonitored filaments.

This is the same field as **"Minimum stock (g)"** in FilaMan's filament editor, so you can maintain it there too.

## Substitute groups

![Substitute groups](docs/groups-en.png)

If you don't care which brand you use for a colour, put the interchangeable filaments into a **substitute group**:

1. On the plugin page, under **Substitute groups**, click **+ New group**.
2. Enter a name (e.g. *Black PLA*) and the minimum stock for the whole group (e.g. 1500 g).
3. Add the filaments with **+ Add filament …**, then click **Save groups**.

How it works:
- The stock of all members is added up. You only get an alert when that total drops below the group's minimum.
- The message lists the group with each member's stock, e.g. `👥 Black PLA (substitute group) · 900 g of 1.5 kg` followed by `Sunlu PLA Black 120 g · Bambu Lab PLA Black 780 g`.
- Members are monitored **only through their group**, so their own minimum stock is ignored and you get no duplicate alerts. In the table they show up as *↳ via group*.
- Each filament can belong to only one group.

## Telegram chat commands

Type `/` in Telegram and the bot shows all commands as a menu, in your language. English and German command names always both work (e.g. `/stock` = `/bestand`).

| Command | What it does |
|---|---|
| `/status` | what is below minimum right now, plus when the next list is due |
| `/stock` *search* | show stock. The search covers manufacturer, name, color and material, and you can combine terms: `/stock PLA`, `/stock Sunlu`, `/stock Bambu Jade` |
| `/brands` | all manufacturers with total stock and how many filaments are below minimum |
| `/brands` *name* | all filaments of one manufacturer, e.g. `/brands sunlu` |
| `/spools` | nearly empty spools still in use, plus empty spools that aren't archived yet (status *empty* or 0 g) |
| `/pause` *duration* | pause the scheduled lists: `/pause 3d`, `/pause 12h`, `/pause 2w`, or just `/pause` (until `/resume`) |
| `/resume` | end the pause |
| `/help` | list all commands |

The bot **only replies in the configured chat** and ignores messages from any other chat. You can turn commands off with **Reply to chat commands**.

## When is which message sent?

| Situation | Message |
|---|---|
| Send time reached and at least one filament below minimum | full list |
| Send time reached and everything is fine | none |
| A filament newly drops below minimum (instant alert on) | short message with just the new filaments |
| Everything restocked (all-clear on) | "✅ All filaments are above their minimum stock again" |
| Send time falls into quiet hours | the list is sent right after the quiet hours end |
| FilaMan was off at the send time | the missed list is sent once after startup |
| Pause active (`/pause`) | no scheduled lists. Missed times are not caught up later, and commands keep working |
| **Send list now** button | sends the current list immediately |

## Language

- **Plugin page:** follows the language you set in FilaMan (*Settings → Language*). It switches automatically, even while the page is open.
- **Telegram messages:** setting *Language of Telegram messages*:
  - *Automatic* (default) uses the FilaMan language of the admin who last saved the alarm settings.
  - *Deutsch* / *English* sets a fixed language.
- **Commands:** English and German names always work. The command menu in Telegram follows the message language.
- Supported: English and German. Other FilaMan languages fall back to English.

## Permissions

| Action | required permission |
|---|---|
| view the page and list | signed in |
| change notification settings, send tests, end pause | `admin:plugins_manage` |
| change minimum stock levels | `filaments:update` |

## Technical details

- **Storage**: Settings and status live in `/app/data/plugin-data/stock_alarm/`, so they survive updates. The bot token is stored with file mode `600`, is never sent back to the UI and never appears in logs.
- **Background threads**: Each FilaMan worker runs two threads. One checks the stock every minute, the other receives commands via Telegram long polling (`getUpdates`). A file lock makes sure only one worker is active. If that worker goes away, another one takes over automatically.
- **Webhooks**: Commands don't work if the bot has a webhook set, because Telegram doesn't allow long polling and webhooks at the same time. Use a dedicated bot just for FilaMan.
- **API** (under `/api/v1/stock-alarm/`):

  | Method | Path | Purpose |
  |---|---|---|
  | GET | `/config` | settings (without the token) |
  | PUT | `/config` | save settings |
  | GET | `/status` | current shortages, last/next message, pause |
  | GET | `/filaments` | all filaments with stock and minimum |
  | POST | `/test` | send a test message |
  | POST | `/send-now` | send the current list now |
  | POST | `/resume` | end the pause |
  | POST | `/detect-chat` | find chats that have messaged the bot |
  | GET | `/groups` | substitute groups |
  | PUT | `/groups` | save substitute groups (replaces all) |

## Troubleshooting

| Problem | Fix |
|---|---|
| "Find chat" finds nothing | Send `/start` to the bot first, then try again. |
| The bot doesn't react to commands | Check that **Reply to chat commands** is on and the chat ID is correct. If another program uses the same bot (e.g. via webhook), create a dedicated bot. |
| `Unauthorized` | The token is wrong or was regenerated in BotFather. |
| `chat not found` / `bot was blocked` | The chat ID is wrong, or the bot was blocked or never started. |
| "Telegram unreachable" | The container has no internet access, or DNS/a proxy is blocking it. |
| A filament is never reported | Is it in a substitute group? Then only the group total counts. Otherwise: does it have a minimum stock? Without one it isn't monitored, as the *Monitoring* column on the plugin page shows. |
| A filament should no longer be reported (e.g. you won't rebuy it) | Clear its minimum stock. |
| No list ever arrives | Check that the alarm is active, send times are set, filaments have a minimum stock and the time zone is right. `/status` also tells you whether a pause is active. |

The plugin page shows the last error at the top. Detailed messages are in the FilaMan log under `stock_alarm`.

## Development

```bash
./scripts/build.sh          # builds dist/stock_alarm-<version>.zip
```

The version lives in `stock_alarm/plugin.json`. To release, bump it, add the changes to `CHANGELOG.md` and create a GitHub release with the tag `v<version>`. The GitHub Action builds the ZIP and attaches it to the release.

## License

[MIT](LICENSE) © RainerBavaria
