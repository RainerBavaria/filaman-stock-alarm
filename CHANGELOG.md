# Changelog

## [1.6.0] – 2026-12-19
### Neu / New
- **Ersatzgruppen:** Austauschbare Filamente (z. B. PLA Schwarz von Sunlu und Bambu Lab) bekommen einen gemeinsamen Mindestbestand. Gemeldet wird nur, wenn die Summe aller Mitglieder darunter fällt. Mitglieder werden nur über ihre Gruppe überwacht, ihr eigener Mindestbestand wird dann ignoriert. Gruppen legst du auf der Plugin-Seite an. Telegram-Nachrichten, `/status`, `/bestand` und `/hersteller` berücksichtigen sie, und die Entwarnung kommt erst, wenn auch alle Gruppen wieder ausreichend Bestand haben.
  *Substitute groups: interchangeable filaments share one minimum stock; alerts only when the members' combined stock drops below it. Members are monitored only through their group. Managed on the plugin page; respected by messages, `/status`, `/stock`, `/brands` and the all-clear.*
- Neue API: `GET/PUT /api/v1/stock-alarm/groups`. *New API endpoints for groups.*

## [1.5.3] – 2026-12-01
### Behoben / Fixed
- „Chat finden“ mit einem neu eingegebenen, noch nicht gespeicherten Token zeigt keine Chats des alten Bots mehr an. Das ergänzt den Fix aus 1.5.2.
  *"Find chat" with a newly entered, not yet saved token no longer lists chats of the previous bot (completes the 1.5.2 token-change fix).*
- Getestet mit FilaMan 2.16.0, 2.19.0 und 3.1.0. *Tested with FilaMan 2.16.0, 2.19.0 and 3.1.0.*

## [1.5.2] – 2026-12-01
Behebt die drei Hinweise aus dem Katalog-Review. *Fixes the three points from the catalog review (#325).*
### Behoben / Fixed
- **Neue Spulen ohne Restgewicht** zählen jetzt mit dem Netto-Gewicht des Filaments statt mit 0 g, so wie im Dashboard ab FilaMan 3. Das verhindert Fehlalarme.
  *New spools without a stored remaining weight now count with the filament's net weight instead of 0 g (matches the FilaMan 3 dashboard), preventing false alerts.*
- **Die Entwarnung geht in Ruhezeit oder Pause nicht mehr verloren.** Sie wird jetzt danach gesendet.
  *The all-clear message is no longer lost during quiet hours or a pause; it is sent afterwards.*
- **Telegram-Offset bei Tokenwechsel:** Update-Offset und gesehene Chats werden verworfen, wenn sich der Bot ändert. So gehen keine Befehle an den neuen Bot verloren.
  *Update offset and seen chats are reset when the bot token changes, so no commands to the new bot are lost.*
- Getestet mit FilaMan 3.1.0. *Tested with FilaMan 3.1.0.*

## [1.5.1] – 2026-11-30
### Geändert / Changed
- README: Hinweis „privates Hobbyprojekt, ohne Gewähr“. *README: hobby project disclaimer.*
- Beispieladresse `http://filaman.local:8083` statt einer echten IP im Eingabefeld und in den Screenshots. *Example address instead of a real IP in the input placeholder and screenshots.*

## [1.5.0] – 2026-11-30
### Neu / New
- Tabelle „Mindestbestände festlegen“: Spalte **#** (Filament-Nummer, verlinkt) und eigene Spalte **Material**.
  *Minimum stock table: filament number column (linked) and a separate material column.*
- **Materialfilter** (PLA, PETG, ABS …, mit Anzahl) neben dem Überwachungsfilter. Die Suche findet auch Filament-Nummern.
  *Material filter with counts; search also matches filament numbers.*
- **Alle Spalten sortierbar:** 1. Klick aufsteigend, 2. Klick absteigend, 3. Klick aus. Die letzte Sortierung bleibt gespeichert.
  *All columns sortable (asc → desc → off); the last sort order is remembered.*

## [1.4.1] – 2026-11-30
### Geändert / Changed
- `/spulen` (`/spools`) zeigt jetzt zusätzlich **leere, noch nicht archivierte Spulen** (Status „Leer“ oder 0 g) als eigenen Abschnitt. Die automatischen Listen bleiben unverändert.
  *`/spools` now also lists empty spools that aren't archived yet (status "empty" or 0 g) in a separate section. Scheduled lists are unchanged.*
- Das Befehlsmenü in Telegram wird automatisch aktualisiert, wenn sich Befehle oder Beschreibungen ändern.
  *The Telegram command menu is refreshed automatically when commands or descriptions change.*

## [1.4.0] – 2026-11-29
### Neu / New
- **Deutsch und Englisch:** Die Plugin-Seite folgt der FilaMan-Sprache und wechselt bei einer Sprachänderung automatisch mit. Telegram-Nachrichten, Befehlsmenü und Fehlermeldungen sind ebenfalls zweisprachig. Andere Sprachen fallen auf Englisch zurück.
  *English and German: the plugin page follows the FilaMan language and switches automatically; Telegram messages, command menu and errors are bilingual. Other languages fall back to English.*
- Neue Einstellung „Sprache der Telegram-Nachrichten“: Automatisch (FilaMan-Sprache des Einrichters), Deutsch oder English.
  *New setting "Language of Telegram messages": automatic (FilaMan language of the admin), German or English.*
- Englische Befehlsnamen: `/stock`, `/brands`, `/spools`, `/resume`, `/help`. Die deutschen funktionieren weiter.
  *English command names; German ones keep working.*
### Behoben / Fixed
- Die Meldungen „alles ok“ und „Entwarnung“ sprechen jetzt von „überwachten“ Filamenten.
  *"All good" and all-clear messages now say "monitored filaments".*

## [1.3.0] – 2026-11-29
### Geändert / Changed
- Klarer Hinweis: Nur Filamente mit Mindestbestand werden überwacht, ein leeres Feld bedeutet nicht überwacht. Dazu gibt es eine neue Spalte „Überwachung“, einen Filter (alle / überwachte / nicht überwachte) und einen Zähler. Der Hinweis steht auch in `/hilfe` und `/bestand`.
  *Clear notice that only filaments with a minimum stock are monitored (empty = not monitored); new monitoring column, filter and counter; also in `/hilfe` and `/bestand`.*
- Plugin-Name und Beschreibung in FilaMan sind jetzt auf Englisch („Stock Alarm“), damit es mehr Leute finden.
  *Plugin name and description in FilaMan are now English ("Stock Alarm").*
- Die Markierung „eingestellt“ in der Tabelle ist entfernt, weil sie missverständlich war.
  *Removed the ambiguous "eingestellt" (discontinued) tag from the table.*

## [1.2.0] – 2026-11-29
### Neu / New
- Telegram-Befehle: `/status`, `/bestand <Suche>` (Hersteller, Name, Farbe, Material – kombinierbar), `/hersteller [Name]`, `/spulen`, `/pause [Dauer]`, `/weiter`, `/hilfe` – mit Befehlsmenü in Telegram. Antworten nur im eingetragenen Chat.
  *Telegram chat commands with command menu; replies only in the configured chat.*
- Pause der automatischen Listen per `/pause`, Anzeige und „Pause aufheben“ auf der Plugin-Seite.
  *Pause scheduled lists via `/pause`; shown on the plugin page with an "end pause" button.*
- README zweisprachig (Englisch/Deutsch). *Bilingual README.*
### Behoben / Fixed
- Plugin-Meldungen erscheinen jetzt im FilaMan-Log (FilaMans Migration hatte den Logger beim Start abgeschaltet).
  *Plugin log messages now show up in the FilaMan log.*
- Getestet mit FilaMan 2.19.0. *Tested with FilaMan 2.19.0.*

## [1.1.0] – 2026-11-29
### Geändert
- Statt eines Stunden-Intervalls gibt es jetzt **feste Sendezeiten**. Jede besteht aus Tagen (täglich, werktags, Wochenende oder ein einzelner Wochentag) und einer Uhrzeit. Du kannst beliebig viele davon anlegen.
- Verpasste Sendezeiten, etwa weil FilaMan aus war oder Ruhezeit herrschte, werden einmal nachgeholt.
- Neue oder geänderte Sendezeiten lösen beim Speichern keinen nachträglichen Versand aus.

## [1.0.0] – 2026-11-29
### Neu
- Erste Version: Telegram-Benachrichtigung bei unterschrittenem Mindestbestand
- Optional: Sofortmeldung, Entwarnung, fast leere Einzelspulen, Ruhezeit, anklickbare Links
- Tabelle zum Festlegen der Mindestbestände
