🌐 [English](README.md) · **Deutsch**

# 🔔 Bestandsalarm für FilaMan

Ein Plugin für [FilaMan](https://github.com/Fire-Devils/filaman-system), das dir per **Telegram** meldet, wenn Filamente unter ihren **Mindestbestand** fallen. So weißt du rechtzeitig, was du nachbestellen musst. Außerdem kannst du den Bot per Befehl nach dem aktuellen Bestand fragen.

![Bestandsalarm in FilaMan](docs/screenshot-brand.png)

> ### ℹ️ Wichtig: Überwacht werden nur Filamente mit Mindestbestand
> Ein Filament wird **nur** überwacht, wenn bei ihm ein **Mindestbestand** eingetragen ist oder es zu einer **Ersatzgruppe** gehört.
> Ist das Feld **leer**, wird das Filament **nicht überwacht** und es kommt nie ein Alarm.
> So schließt du z. B. Filamente aus, die du nicht mehr nachkaufen willst: einfach den Mindestbestand leeren.

## Funktionen

- **Mindestbestand pro Filament**: Das Plugin rechnet mit der Summe aller Spulen eines Filaments. Leere und archivierte Spulen zählen nicht mit. Neue Spulen ohne gespeichertes Restgewicht zählen mit dem Netto-Gewicht des Filaments, so wie im FilaMan-Dashboard.
- **Ersatzgruppen**: Austauschbare Filamente (z. B. PLA Schwarz von zwei Herstellern) bekommen einen gemeinsamen Mindestbestand. Du wirst nur gewarnt, wenn ihr gemeinsamer Bestand knapp wird.
- **Feste Sendezeiten, beliebig viele**: Für jede Sendezeit wählst du die Tage (*täglich, werktags, Wochenende* oder ein einzelner Wochentag) und eine Uhrzeit. So geht zum Beispiel *werktags 07:30* zusammen mit *Samstag 10:00*.
- **Befehle im Chat**: `/status`, `/bestand Sunlu PETG`, `/hersteller`, `/spulen`, `/pause 3d` und weitere. Dafür ist keine Portfreigabe nötig.
- **Deutsch und Englisch**: Die Plugin-Seite folgt deiner FilaMan-Sprache und wechselt automatisch mit. Die Telegram-Nachrichten nutzen ebenfalls die FilaMan-Sprache oder eine fest eingestellte. Andere Sprachen (z. B. Französisch) fallen auf Englisch zurück.
- **Sofortmeldung (optional)**: Fällt ein Filament neu unter sein Minimum, kommt sofort eine kurze Nachricht.
- **Entwarnung (optional)**: Du bekommst eine Nachricht, sobald wieder alles aufgefüllt ist.
- **Fast leere Einzelspulen (optional)**: Spulen unter ihrer eigenen Warnschwelle werden zusätzlich aufgelistet.
- **Ruhezeit und Pause**: In der Ruhezeit (z. B. nachts) gehen keine Nachrichten raus. Mit `/pause` stellst du die automatischen Listen vorübergehend ab, z. B. im Urlaub.
- **Anklickbare Links**: Mit hinterlegter FilaMan-Adresse öffnet jedes Filament in der Nachricht direkt in FilaMan.
- **Tabelle für Mindestbestände**: Hier setzt du die Mindestbestände für viele Filamente auf einmal. Die Tabelle zeigt Filament-Nummer und Material, alle Spalten sind sortierbar, und du kannst nach Material und Überwachung filtern. Dazu gibt es eine Suche und die Funktion „für alle angezeigten setzen“.
- **Keine doppelten Nachrichten**: Das gilt auch, wenn FilaMan mit mehreren Worker-Prozessen läuft.

### So sieht die Nachricht aus

```
⚠️ FilaMan – Mindestbestand unterschritten

2 Filamente unter Mindestbestand:
• Bambu Lab PLA Matte (Charcoal, PLA)
   80 g von 1 kg – es fehlen 920 g, 1 Spule
• Bambu Lab PLA Basic (Jade White, PLA)
   320 g von 1 kg – es fehlen 680 g, 2 Spulen

FilaMan öffnen
```

## Hinweis

Das ist ein **privates Hobbyprojekt** und kein offizielles FilaMan-Plugin. Es wird so bereitgestellt, wie es ist, ohne Gewähr und ohne garantierten Support. Issues und Pull Requests sind willkommen, Antworten können aber dauern. Die Nutzung erfolgt auf eigenes Risiko. Verlass dich bei Bestellungen nicht blind darauf, sondern prüf deinen Bestand im Zweifel selbst.

## Voraussetzungen

- FilaMan **2.16.0** oder neuer (getestet mit 2.16.0, 2.19.0, 3.1.0, 3.12.2 und 3.13.1)
- Der FilaMan-Container braucht Internetzugang zu `api.telegram.org`
- Ein Telegram-Konto

## Installation

1. Lade unter [**Releases**](../../releases) die neueste `stock_alarm-x.y.z.zip` herunter.
2. Öffne FilaMan → **Admin → Plugins → ZIP hochladen** und wähle die Datei aus.
3. Danach steht **Stock Alarm** in der Navigation.

Für ein Update lädst du einfach das neuere ZIP auf demselben Weg hoch. Deine Einstellungen bleiben erhalten.

## Einrichtung

### 1. Telegram-Bot anlegen

1. Öffne in Telegram den Chat mit [@BotFather](https://t.me/BotFather).
2. Sende `/newbot`, vergib einen Namen und einen Benutzernamen (muss auf `bot` enden).
3. BotFather antwortet mit einem **Token** wie `123456789:AA…`. Kopiere ihn.
4. Öffne deinen neuen Bot und sende ihm `/start`. Ohne diese erste Nachricht darf der Bot dir nicht schreiben.

### 2. Plugin konfigurieren

1. FilaMan → **Stock Alarm**
2. Trage den **Telegram-Bot-Token** ein.
3. Klicke auf **Chat finden** und wähle deinen Chat aus. Die Chat-ID wird dann automatisch eingetragen.
4. Lege unter **Sendezeiten** fest, wann die Liste kommen soll. Mit **+ Weitere Zeit** fügst du weitere Termine hinzu.
5. Setze das Häkchen bei **Bestandsalarm aktiv** und klicke auf **Speichern**.
6. Prüfe die Verbindung mit **Testnachricht**.

> 💡 **Gruppe statt Privatchat:** Füge den Bot einer Gruppe hinzu, schreib dort eine Nachricht und klick dann auf **Chat finden**. Gruppen-IDs beginnen mit `-`.

### 3. Mindestbestände festlegen

Unten auf der Plugin-Seite unter **Mindestbestände festlegen** trägst du pro Filament einen Wert in Gramm ein. **Ein leeres Feld bedeutet: Dieses Filament wird nicht überwacht.** Die Spalte „Überwachung“ zeigt dir für jedes Filament, ob es überwacht wird, und über das Auswahlfeld neben der Suche siehst du nur die überwachten oder nur die nicht überwachten Filamente.

Das ist dasselbe Feld wie **„Mindestbestand (g)“** im Filament-Editor von FilaMan. Du kannst den Wert also auch dort pflegen.

## Ersatzgruppen

![Ersatzgruppen](docs/groups-de.png)

Ist dir bei einer Farbe egal, von welchem Hersteller das Filament kommt, fasst du die austauschbaren Filamente zu einer **Ersatzgruppe** zusammen:

1. Klick auf der Plugin-Seite unter **Ersatzgruppen** auf **+ Neue Gruppe**.
2. Gib einen Namen ein (z. B. *PLA Schwarz*) und den Mindestbestand für die ganze Gruppe (z. B. 1500 g).
3. Füge die Filamente über **+ Filament hinzufügen …** hinzu und klick auf **Gruppen speichern**.

So funktioniert es:
- Der Bestand aller Mitglieder wird zusammengezählt. Gemeldet wird nur, wenn diese Summe unter den Mindestbestand der Gruppe fällt.
- Die Nachricht nennt die Gruppe und den Bestand jedes Mitglieds, z. B. `👥 PLA Schwarz (Ersatzgruppe) · 900 g von 1,5 kg` und darunter `Sunlu PLA Black 120 g · Bambu Lab PLA Black 780 g`.
- Mitglieder werden **nur über ihre Gruppe** überwacht. Ihr eigener Mindestbestand wird dann ignoriert, doppelte Meldungen gibt es also nicht. In der Tabelle stehen sie als *↳ über Gruppe*.
- Jedes Filament kann nur in einer Gruppe sein.

## Befehle im Telegram-Chat

Wenn du in Telegram `/` tippst, zeigt dir der Bot alle Befehle als Menü an, in deiner Sprache. Deutsche und englische Befehlsnamen funktionieren immer beide (z. B. `/bestand` = `/stock`, `/hersteller` = `/brands`, `/spulen` = `/spools`, `/weiter` = `/resume`, `/hilfe` = `/help`).

| Befehl | Was er macht |
|---|---|
| `/status` | was gerade unter Mindestbestand ist, plus wann die nächste Liste kommt |
| `/bestand` *Suche* | Bestand anzeigen. Die Suche geht über Hersteller, Name, Farbe und Material, und mehrere Begriffe lassen sich kombinieren: `/bestand PLA`, `/bestand Sunlu`, `/bestand Bambu Jade` |
| `/hersteller` | alle Hersteller mit Gesamtbestand und Anzahl der Filamente unter Minimum |
| `/hersteller` *Name* | alle Filamente eines Herstellers, z. B. `/hersteller sunlu` |
| `/spulen` | fast leere Spulen, die noch in Gebrauch sind, plus leere Spulen, die noch nicht archiviert sind (Status *Leer* oder 0 g) |
| `/pause` *Dauer* | automatische Listen pausieren: `/pause 3d`, `/pause 12h`, `/pause 2w` oder `/pause` ohne Dauer (dann bis `/weiter`) |
| `/weiter` | Pause beenden |
| `/hilfe` | Übersicht aller Befehle |

Der Bot antwortet **nur im eingetragenen Chat**. Nachrichten aus anderen Chats ignoriert er. Abschalten lassen sich die Befehle über **Befehle im Chat beantworten**.

## Wann kommt welche Nachricht?

| Situation | Nachricht |
|---|---|
| Sendezeit erreicht und mindestens ein Filament unter Minimum | komplette Liste |
| Sendezeit erreicht und alles ok | keine |
| Filament fällt neu unter Minimum (Sofortmeldung an) | kurze Meldung, nur mit den neuen Filamenten |
| Alles wieder aufgefüllt (Entwarnung an) | „✅ Alle Filamente liegen wieder über ihrem Mindestbestand“ |
| Sendezeit fällt in die Ruhezeit | Die Liste kommt direkt nach Ende der Ruhezeit |
| FilaMan war zur Sendezeit aus | Die verpasste Liste kommt einmal nach dem Start |
| Pause aktiv (`/pause`) | keine automatischen Listen. Verpasste Termine werden nicht nachgeholt, Befehle funktionieren weiter |
| Button **Liste jetzt senden** | sofort die aktuelle Liste |

## Sprache

- **Plugin-Seite:** folgt der Sprache, die du in FilaMan eingestellt hast (*Einstellungen → Sprache*). Sie wechselt automatisch, auch wenn die Seite gerade offen ist.
- **Telegram-Nachrichten:** Einstellung *Sprache der Telegram-Nachrichten*:
  - *Automatisch* (Standard) nimmt die FilaMan-Sprache des Admins, der die Alarm-Einstellungen zuletzt gespeichert hat.
  - *Deutsch* / *English* stellt eine feste Sprache ein.
- **Befehle:** Deutsche und englische Namen funktionieren immer. Das Befehlsmenü in Telegram folgt der Nachrichtensprache.
- Unterstützt werden Deutsch und Englisch. Andere FilaMan-Sprachen fallen auf Englisch zurück.

## Berechtigungen

| Aktion | benötigtes Recht |
|---|---|
| Seite und Liste ansehen | angemeldet |
| Benachrichtigung einstellen, Test senden, Pause aufheben | `admin:plugins_manage` |
| Mindestbestände ändern | `filaments:update` |

## Technische Details

- **Speicherort**: Einstellungen und Status liegen unter `/app/data/plugin-data/stock_alarm/` und überstehen damit Updates. Der Bot-Token liegt dort mit den Dateirechten `600` und wird nie an die Oberfläche zurückgegeben. Er taucht auch nicht in den Logs auf.
- **Hintergrund-Threads**: Pro FilaMan-Worker laufen zwei Threads. Der eine prüft den Bestand jede Minute, der andere empfängt die Befehle per Telegram-Long-Polling (`getUpdates`). Per Datei-Lock arbeitet immer nur ein Worker. Fällt dieser weg, übernimmt automatisch ein anderer.
- **Webhooks**: Ist für den Bot ein Webhook gesetzt, funktionieren die Befehle nicht. Long-Polling und Webhooks schließen sich bei Telegram gegenseitig aus. Benutze deshalb einen eigenen Bot nur für FilaMan.
- **API** (unter `/api/v1/stock-alarm/`):

  | Methode | Pfad | Zweck |
  |---|---|---|
  | GET | `/config` | Einstellungen (ohne Token) |
  | PUT | `/config` | Einstellungen speichern |
  | GET | `/status` | aktuelle Unterschreitungen, letzte/nächste Nachricht, Pause |
  | GET | `/filaments` | alle Filamente mit Bestand und Mindestbestand |
  | POST | `/test` | Testnachricht senden |
  | POST | `/send-now` | aktuelle Liste sofort senden |
  | POST | `/resume` | Pause aufheben |
  | POST | `/detect-chat` | Chats ermitteln, die dem Bot geschrieben haben |
  | GET | `/groups` | Ersatzgruppen |
  | PUT | `/groups` | Ersatzgruppen speichern (ersetzt alle) |

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| „Chat finden“ zeigt nichts an | Sende dem Bot zuerst `/start` und versuch es dann nochmal. |
| Bot reagiert nicht auf Befehle | Prüfe, ob **Befehle im Chat beantworten** an ist und ob die Chat-ID stimmt. Nutzt ein anderes Programm denselben Bot, z. B. per Webhook, leg einen eigenen Bot an. |
| `Unauthorized` | Der Token ist falsch oder wurde bei BotFather neu erzeugt. |
| `chat not found` / `bot was blocked` | Die Chat-ID stimmt nicht, oder der Bot wurde blockiert bzw. nie gestartet. |
| „Telegram nicht erreichbar“ | Der Container hat keinen Internetzugang, oder DNS bzw. Proxy blockieren die Verbindung. |
| Ein Filament wird nie gemeldet | Ist es in einer Ersatzgruppe? Dann zählt nur die Summe der Gruppe. Sonst: Ist ein Mindestbestand eingetragen? Ohne Mindestbestand wird es nicht überwacht. Das zeigt die Spalte „Überwachung“ auf der Plugin-Seite. |
| Ein Filament soll nicht mehr gemeldet werden (z. B. kaufst du es nicht nach) | Mindestbestand leeren. |
| Es kommt nie eine Liste | Prüfe, ob der Alarm aktiv ist, ob Sendezeiten eingetragen sind, ob für Filamente ein Mindestbestand gesetzt ist und ob die Zeitzone stimmt. Mit `/status` siehst du, ob eine Pause aktiv ist. |

Den letzten Fehler zeigt die Plugin-Seite oben an. Ausführliche Meldungen stehen im FilaMan-Log unter `stock_alarm`.

## Entwicklung

```bash
./scripts/build.sh          # baut dist/stock_alarm-<version>.zip
```

Die Version steht in `stock_alarm/plugin.json`. Für ein Release erhöhst du sie, trägst die Änderungen in `CHANGELOG.md` ein und legst auf GitHub ein Release mit dem Tag `v<version>` an. Die GitHub-Action baut das ZIP und hängt es an das Release an.

## Lizenz

[MIT](LICENSE) © RainerBavaria
