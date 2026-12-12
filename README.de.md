# turing-export

🇬🇧 [English version](README.md) – *bei Abweichungen gilt die englische Fassung.*

Ein [Claude-Code](https://code.claude.com/docs)-Skill, der die Kursseiten des Turing College **AI Engineering** in kompakte, gut lesbare **Lernübersichten (PDF + Markdown)** verwandelt – eine pro Part und eine für das Sprint-Projekt, in der Sprache deiner Wahl.

Für jeden Part eines Sprints:

1. **liest** er die Kursseite – nur lesend, es wird nichts abgeschickt;
2. **prüft** er die **externen Links** (Artikel, Dokus, Paper) und arbeitet nützliche Inhalte in die Übersicht ein – Links, die sich wirklich lohnen, werden als **LESENSWERT** markiert;
3. **schreibt** er eine **Lernübersicht** – gekürzt, aber verständlich, mit Hinweisboxen (Pflicht-/optionale Übungen, Projektbezug, Fallstricke), Glossar und Linkliste;
4. **erzeugt** er ein **PDF** und legt die Markdown-Quelle und den Original-Kurstext daneben.

```
turing-exports/
├── Sprint 2/
│   ├── Sprint 2 - 01 - Turing College - Introduction to LangChain and Chains.pdf
│   ├── Sprint 2 - 02 - Turing College - Retrieval-Augmented Generation (RAG).pdf
│   ├── Sprint 2 - Projekt - Turing College - Building Applications with AI.pdf
│   ├── _markdown/  ← bearbeitbare Quelle jedes PDFs
│   ├── _sources/   ← Original-Kurstext + Bewertung der Links
│   └── _stats/     ← Zeit und Verbrauch jedes Laufs (JSON)
└── turing-export-stats.json  ← alle Läufe im Überblick
```

> **Nur für den persönlichen Gebrauch.** Die Kursinhalte gehören dem Turing College. Nutze die Exporte für dein eigenes Lernen und teile sie nicht öffentlich.

**Schnellstart:** installieren (2 Schritte, siehe unten) → neue Claude-Code-Session starten → `/turing-export` eingeben → die zwei Einrichtungsfragen beantworten.

---

## 1. Voraussetzungen

| Du brauchst | Hinweise |
|---|---|
| [Claude Code](https://code.claude.com/docs) | CLI, Desktop-App oder VS-Code-Extension, mit Claude-Abo oder API-Konto |
| **Google Chrome, Microsoft Edge oder Chromium** installiert | immer nötig – damit werden die PDFs unsichtbar im Hintergrund gedruckt, auch wenn du sonst einen anderen Browser nutzt ([warum](#warum-braucht-es-chrome-oder-edge)) |
| Einen Turing-College-Account | im Browser bei intra.turingcollege.com einloggen |
| *Optional:* die Extension [Claude in Chrome](https://claude.com/chrome) | Claude liest die Kursseiten dann selbst. Ohne sie speicherst du die Seiten selbst (ca. 30 Sekunden pro Seite) – siehe [Bedienung](#4-bedienung) |

**Windows:** Edge ist vorinstalliert – nichts zu tun. **macOS / Linux:** Wenn du nur Safari oder Firefox nutzt, installiere einmal [Google Chrome](https://www.google.com/chrome/) (oder Chromium); öffnen musst du ihn nie.

Python wird ebenfalls gebraucht, darum kümmert sich aber **uv** (Installation in Schritt 2) – inklusive Python selbst, falls es fehlt.

## 2. Installation (2 Schritte)

**Schritt 1 – Skill-Ordner holen:** in deinen persönlichen Skills-Ordner, und zwar **unter dem Namen `turing-export`**. Am einfachsten geht das per `git clone` (braucht [Git](https://git-scm.com/downloads)). Ohne Git lädst du die ZIP-Datei von GitHub herunter und kopierst den Ordner – den, in dem `SKILL.md` direkt liegt.

Wo ist dein Skills-Ordner?

| Dein Setup | Skills-Ordner |
|---|---|
| Standard | `.claude/skills` in deinem Benutzerordner (`~/.claude/skills`, Windows: `C:\Users\<du>\.claude\skills`) |
| Du hast Claudes Ordner woanders abgelegt (Umgebungsvariable `CLAUDE_CONFIG_DIR` ist gesetzt) | `skills` in diesem Ordner, z. B. `D:\KI\Claude\config\skills` |

Die Befehle unten finden den richtigen Ordner selbst: Sie nehmen `CLAUDE_CONFIG_DIR`, wenn die Variable gesetzt ist, sonst den Standardordner.

### Am einfachsten: `git clone`

macOS / Linux (Terminal) oder Git Bash:

```bash
SKILLS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
mkdir -p "$SKILLS"
git clone https://github.com/mw-itworks/turing-export.git "$SKILLS/turing-export"
```

Windows (PowerShell):

```powershell
$skills = if ($env:CLAUDE_CONFIG_DIR) { "$env:CLAUDE_CONFIG_DIR\skills" } else { "$HOME\.claude\skills" }
New-Item -ItemType Directory -Force $skills | Out-Null
git clone https://github.com/mw-itworks/turing-export.git "$skills\turing-export"
```

Zum Aktualisieren später `git pull` im Ordner `turing-export` ausführen. Danach weiter mit Schritt 2 unten.

### Ohne Git: ZIP-Download

Klicke auf der GitHub-Seite auf **Code → Download ZIP** und entpacke die Datei. Der entpackte Ordner heißt `turing-export-main`.

**Schritt 2 – [uv](https://docs.astral.sh/uv/) installieren:** ein kleines Werkzeug, das die Python-Skripte ausführt und alles Nötige automatisch installiert.

### macOS / Linux (Terminal)

Im Ordner ausführen, in dem der entpackte Skill-Ordner liegt (hier `turing-export-main` – so nennt GitHub ihn; passe den Namen an, falls deiner anders heißt). Hast du `git clone` benutzt, lass „Schritt 1“ in den Befehlen weg und führe nur die uv-Zeile aus:

```bash
# Schritt 1: Skill kopieren
SKILLS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
mkdir -p "$SKILLS"
cp -r turing-export-main "$SKILLS/turing-export"
echo "Installed to: $SKILLS/turing-export"

# Schritt 2: uv installieren (überspringen, wenn `uv --version` schon funktioniert)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Windows (PowerShell)

```powershell
# Schritt 1: Skill kopieren
$skills = if ($env:CLAUDE_CONFIG_DIR) { "$env:CLAUDE_CONFIG_DIR\skills" } else { "$HOME\.claude\skills" }
New-Item -ItemType Directory -Force $skills | Out-Null
Copy-Item -Recurse turing-export-main "$skills\turing-export"
"Installed to: $skills\turing-export"

# Schritt 2: uv installieren (überspringen, wenn `uv --version` schon funktioniert)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

> Hast du `CLAUDE_CONFIG_DIR` nur in einer App gesetzt (nicht als System- oder Benutzer-Umgebungsvariable), sieht das Terminal die Variable nicht – dann kopiere den Ordner von Hand nach `<dein Claude-Ordner>/skills/turing-export`.

### Installation prüfen

Öffne ein **neues** Terminalfenster (damit uv gefunden wird) und starte den Renderer aus dem oben ausgegebenen Ordner (`Installed to: …`):

```bash
uv run "<installierter Ordner>/scripts/render.py" --help
```

Beim ersten Mal lädt uv die Python-Pakete und zeigt dann die Hilfe des Renderers an – dann ist alles bereit.

Danach **eine neue Claude-Code-Session starten** (bzw. die CLI neu starten). Skills werden beim Sessionstart geladen; bei Eingabe von `/turing-export` sollte der Skill nun vorgeschlagen werden.

<details>
<summary>Alternativen: ohne uv, nur für ein Projekt</summary>

- **Ohne uv:** Python 3.9+ installieren und `python3 -m pip install -r "<installierter Ordner>/requirements.txt"` ausführen (Windows: `python -m pip …`). Bricht pip mit *externally-managed-environment* ab (häufig unter macOS mit Homebrew und unter aktuellem Linux), nimm stattdessen uv.
- **Nur für ein Projekt:** den Ordner stattdessen nach `.claude/skills/turing-export` innerhalb des Projektordners legen. Der Skill steht dann nur zur Verfügung, wenn Claude Code in diesem Projekt gestartet wird.

</details>

## 3. Erster Start: deine Einstellungen

Beim ersten `/turing-export` stellt Claude zwei Fragen:

1. **Sprache** der Lernübersichten – z. B. Deutsch oder Englisch (andere Sprachen gehen auch).
2. **Ausgabeordner** – wohin die PDFs kommen. Am einfachsten: `~/turing-exports` (ein Ordner in deinem Benutzerordner) oder ein vollständiger Pfad wie `D:/Lernen/Turing`. Ein relativer Pfad wie `./turing-exports` entsteht in dem Ordner, in dem du Claude Code startest – und wechselt damit.

Die Antworten werden in `config.yaml` im Skill-Ordner gespeichert und ab dann automatisch genutzt. Du kannst die Datei jederzeit bearbeiten – alle Optionen:

```yaml
language: "German"             # Sprache der Lernübersichten
output_dir: "~/turing-exports" # Ausgabeordner ("~" = Benutzerordner)
check_links: true              # externe Links auswerten (langsamer, aber reichhaltigere Übersichten; verbraucht etwas
                               # zusätzliches Kontingent, auf dem kleinen, günstigen Modell Haiku)
code_variant: "Python"         # Python- oder TypeScript-Codebeispiele behalten
```

## 4. Bedienung

Es gibt zwei Wege, Claude die Kursseiten zu geben. Alles danach – Link-Prüfung, Lernübersicht, PDF – ist gleich.

### Option A: mit Claude in Chrome (automatisch)

1. Chrome ist offen, du bist bei Turing College eingeloggt, und die Extension Claude in Chrome ist mit **demselben Claude-Account** angemeldet wie Claude Code.
2. Claude Code mit Chrome verbinden:
   - **CLI:** mit `claude --chrome` starten oder in einer laufenden Session `/chrome` eingeben (dort lässt es sich auch dauerhaft einschalten).
   - **VS Code:** `/chrome` eingeben und „Enabled by default“ einschalten.
   - **Desktop-App:** nutzt die verbundene Extension direkt.
3. `/turing-export` eingeben. Claude öffnet den Kurs in einem neuen Tab, ermittelt den aktuellen Sprint und arbeitet dessen Parts ab.

Voraussetzungen der Extension: ein bezahlter Claude-Plan (Pro, Max, Team oder Enterprise) mit Anmeldung über `/login` – nicht mit API-Key, nicht über Bedrock/Vertex und nicht in WSL. Details: [Claude Code with Chrome](https://code.claude.com/docs/en/chrome).

**Was in deinem Browser passiert – bitte lesen:**

- Claude arbeitet in **deinem echten Chrome mit deinem eigenen Login**. Es öffnet eigene Tabs, liest die Kursseiten und führt ein paar kleine JavaScript-Snippets aus, die nur eingeklappte Abschnitte öffnen und Text und Links einsammeln.
- Auf Turing College wird **nur gelesen**: Es wird nie etwas abgeschickt, kein Quiz beantwortet und nichts als erledigt markiert. Passwörter werden nie eingegeben – bei einer Login-Seite oder einem CAPTCHA hält Claude an und fragt dich.
- Chrome fragt eventuell, ob **Claude in Chrome auf einer Seite** (z. B. intra.turingcollege.com) arbeiten darf – erlaube es.
- Lass Chrome offen und **klicke während des Exports nicht in Claudes Tabs herum**.

### Option B: aus gespeicherten Seiten (ohne Extension)

1. Öffne jede Part-Seite des Sprints und die Projektseite auf intra.turingcollege.com. Eingeklappte Code-Panels dürfen zu bleiben – sie sind in der gespeicherten Datei enthalten.
2. Speichere jede Seite mit **Strg+S** (macOS: **Cmd+S**) als **„Webseite, vollständig“** (Chrome/Edge) bzw. **„Webseite, komplett“** (Firefox) in einen gemeinsamen Ordner, z. B. `~/turing-exports/inbox`.
   - Gib jeder Seite **einen eigenen Dateinamen** (`part1.html`, `part2.html`, `project.html`, …) – die Browser schlagen für alle Kursseiten denselben Namen vor. Sprint und Part liest der Skill aus der Seite selbst.
   - Funktioniert mit Chrome, Edge und Firefox. **Nicht mit Safari** (speichert `.webarchive`-Dateien) – auf dem Mac zum Speichern Chrome, Edge oder Firefox nehmen.
3. Eingeben:

   ```
   /turing-export from ~/turing-exports/inbox
   ```

Ist Claude in Chrome nicht verfügbar, wechselt der Skill von selbst in diesen Modus und erklärt die Schritte. Einschränkung: Externe Seiten, die nur per JavaScript laden, lassen sich in diesem Modus nicht lesen – sie werden als Lücke vermerkt.

### Befehle

Die Befehlswörter bleiben englisch.

| Befehl | Was passiert |
|---|---|
| `/turing-export` | Alle Parts + Projekt des aktuellen Sprints. Vorhandene PDFs werden übersprungen. |
| `/turing-export part 3` | Nur Part 3 (`part 2,4` für mehrere) |
| `/turing-export project` | Nur das Sprint-Projekt |
| `/turing-export redo part 1` | Erzeugt Part 1 neu, auch wenn das PDF schon existiert |
| `/turing-export rebuild` | Schreibt Übersichten und PDFs aus den gespeicherten Quellen neu – ohne Kurs neu zu lesen und ohne Link-Prüfung (z. B. nach `in English` oder einem Skill-Update) |
| `/turing-export sprint 1` | Ein früherer Sprint statt des aktuellen; kombinierbar, z. B. `sprint 1 part 3 redo` |
| `/turing-export in English` | Dieser Lauf auf Englisch – deine gespeicherte Einstellung bleibt |
| `/turing-export to ~/Desktop/notizen` | Dieser Lauf in einen anderen Ordner |
| `/turing-export no-links` | Schneller: listet die externen Links auf, ohne sie auszuwerten |
| `/turing-export typescript` | Behält die TypeScript- statt der Python-Codebeispiele |
| `/turing-export https://intra.turingcollege.com/hardskills/...` | Startet bei einer bestimmten Kursseite (Option A) |
| `/turing-export from <Ordner>` | Nutzt gespeicherte Seiten (Option B) |

Optionen lassen sich kombinieren, z. B. `/turing-export part 2 in French no-links`.

#### Frühere Sprints, `redo` und `rebuild`

- **`sprint <n>`** – Ohne diese Angabe exportiert der Skill den Sprint, der in Chrome gerade aktiv ist. Mit `sprint 1` holt er sich über die Sprint-Reiter der Seitenleiste den genannten Sprint, auch wenn du längst weiter bist. Alle anderen Angaben beziehen sich dann auf diesen Sprint: `sprint 1 part 3` erzeugt nur Part 3 von Sprint 1, `sprint 1 project` nur dessen Projekt. Die Seitenleiste zeigt nur die Sprints des aktuellen Moduls; für ältere Module gibst du stattdessen die URL einer Kursseite mit.
- **`redo`** – Erzeugt vorhandene PDFs neu und macht dabei alles noch einmal: Kursseite lesen, Links prüfen, Übersicht schreiben, rendern. Sinnvoll, wenn sich der Kursinhalt geändert hat.
- **`rebuild`** – Erzeugt Übersichten und PDFs neu, liest aber **nicht** den Kurs und prüft **keine** Links, sondern nutzt die in `_sources/` gespeicherten Originaltexte und Linkbewertungen. Das ist deutlich schneller und günstiger und braucht kein Chrome. Sinnvoll nach einem Sprachwechsel (`rebuild in English`), nach einem Skill-Update oder wenn dir eine Übersicht nicht gefällt. Fehlt für einen Part die Originaldatei, wird er normal erfasst.

| Ziel | Befehl |
|---|---|
| Part 3 von Sprint 1 komplett neu, inklusive Kursseite und Links | `/turing-export sprint 1 part 3 redo` |
| Ganzen Sprint 1 auf Englisch neu, ohne Kurs neu zu lesen | `/turing-export sprint 1 rebuild in English` |
| Nur das Projekt des aktuellen Sprints neu schreiben | `/turing-export project rebuild` |

**Zeit:** Ein kompletter Sprint mit 7 PDFs dauert etwa 15 Minuten (gemessen: 13 Minuten für Sprint 1). Seite lesen, Links prüfen und Übersicht schreiben laufen teilweise parallel, sodass etwa alle 2 Minuten ein PDF fertig wird.

**Nutzungskontingent:** Ein Export zählt wie jede andere Arbeit gegen das Kontingent deines Claude-Plans. Gemessen für Sprint 1 (6 Parts + Projekt, mit Link-Prüfung): knapp **ein Drittel eines 5-Stunden-Kontingents im Pro-Plan** (29 %). Max-Pläne haben entsprechend mehr Luft. Ist dein Kontingent schon gut ausgeschöpft, exportiere jetzt nur einzelne Parts und den Rest später.

**Unsicher? Klein anfangen:** Starte zuerst `/turing-export part 1` und beobachte die Nutzungsanzeige deines Plans.

**Verbrauch senken:** `part <n>` (nur einzelne Parts), `no-links` (keine Link-Prüfung), `rebuild` (kein Kurslesen und keine Link-Prüfung – der günstigste Weg, Übersichten neu zu erzeugen; gemessen für Sprint 1: etwa 5 Minuten und unter einem Fünftel eines 5-Stunden-Kontingents im Pro-Plan).

**Freigabe-Abfragen:** Claude Code fragt (je nach Berechtigungsmodus), bevor es Befehle ausführt, Dateien schreibt oder Webseiten abruft. Erlaube das für diesen Skill – er führt nur seine eigenen Skripte im Skill-Ordner aus, schreibt in deinen Ausgabeordner und ruft die verlinkten Seiten ab.

## 5. Gut zu wissen

- **Datenschutz:** Der Text der Kursseiten und der geprüften externen Links geht zur Zusammenfassung an Claude – so, als würdest du ihn in einen Chat einfügen.
- **Modelle:** Claudes Hauptmodell koordiniert nur. Kursseiten lesen und Übersichten schreiben laufen auf Sonnet, die Link-Prüfung auf Haiku; ein kleines Skript ruft die verlinkten Seiten vorher ab und entfernt Menüs, Footer und Cookie-Banner, sodass die Modelle nur reinen Text lesen.
- **Videos** werden aufgelistet, aber nicht zusammengefasst (kein Transkript); sie werden in der Übersicht als Lücke vermerkt.
- **Statistik:** Jeder Lauf speichert Zeit und Verbrauch pro Part und Schritt (Seite lesen, Links prüfen, Übersicht schreiben, rendern) in `Sprint <n>/_stats/run-<Datum>_<Uhrzeit>.json`; `turing-export-stats.json` im Ausgabeordner sammelt alle Läufe. Die Verbrauchszahlen stammen aus Claude Codes eigenen Sitzungsprotokollen und umfassen alles, auch die Hauptsitzung.
- **Übersicht nachbearbeiten:** die Markdown-Datei in `_markdown/` ändern und Claude bitten: *„Erzeuge das PDF für Sprint 2 Part 3 neu“*.
- **Änderungen am Kurs:** Der Skill hängt vom aktuellen Aufbau der Turing-College-Seiten ab. Ändert Turing ihn, kann das Lesen scheitern – bitte melden.

### Warum braucht es Chrome oder Edge?

Der Renderer druckt die Lernübersicht mit einem unsichtbar im Hintergrund laufenden Browser als PDF (`--headless --print-to-pdf`). Das bieten nur Chromium-Browser (Chrome, Edge, Chromium) als einfachen Befehl. Firefox und Safari können das nicht – sie ließen sich nur über zusätzliche Automatisierungswerkzeuge (geckodriver/Selenium, safaridriver) nutzen, was die Installation deutlich komplizierter machen würde. Mit welchem Browser du die Kursseiten liest oder speicherst, ist egal.

## 6. Fehlersuche

| Problem | Lösung |
|---|---|
| `/turing-export` wird nicht vorgeschlagen | Der Ordner muss genau `turing-export` heißen, `SKILL.md` direkt enthalten (nicht in einem Unterordner) und in dem Skills-Ordner liegen, den Claude Code tatsächlich nutzt (`CLAUDE_CONFIG_DIR` prüfen, siehe Schritt 1). Neue Session starten. |
| `uv: command not found` | Nach der uv-Installation ein neues Terminalfenster öffnen oder den Rechner neu starten. |
| „Missing Python packages“ | uv installieren (Schritt 2) oder den pip-Befehl aus den Alternativen ausführen. |
| „No Chrome, Edge or Chromium found“ | Google Chrome installieren (macOS/Linux) – Windows hat immer Edge. Liegt der Browser an einem ungewöhnlichen Ort, die Umgebungsvariable `TURING_EXPORT_BROWSER` auf seinen Pfad setzen. |
| Bericht meldet „code reconstructed“ für einen Part | Der Filter der Extension hat das Auslesen einiger Code-Blöcke blockiert (er reagiert z. B. auf API-Key-Platzhalter). Claude hat die Einrückung aus dem Seitentext wiederhergestellt; bei verschachteltem Code kann sie falsch sein. Für exakten Code die Kursseite mit Strg+S / Cmd+S („Webseite, vollständig“) speichern und `/turing-export sprint <n> part <m> redo from <Ordner>` ausführen. |
| „Browser extension is not connected“ | `/chrome` eingeben → neu verbinden. Prüfen, ob die Extension mit demselben Claude-Account angemeldet ist wie Claude Code (`/status` zeigt die Organisation). Oder Option B nutzen. |
| Eine gespeicherte Seite wird „nicht erkannt“ | Erneut als „Webseite, vollständig“ aus Chrome, Edge oder Firefox speichern – eingeloggt und mit sichtbarer Seitenleiste. |
| Falsche Sprache oder falscher Ordner | `config.yaml` im Skill-Ordner bearbeiten oder löschen, um die Einrichtungsfragen erneut zu bekommen. |

## 7. Aktualisieren und deinstallieren

- **Aktualisieren:** die Dateien im installierten Ordner `turing-export` (siehe [Schritt 1](#2-installation-2-schritte)) durch die neue Version ersetzen, aber **deine `config.yaml` behalten**. Neue Session starten.
- **Deinstallieren:** den installierten Ordner `turing-export` löschen. Deine Exporte bleiben, wo sie sind.

## Dateien

| Datei | Zweck |
|---|---|
| `SKILL.md` | Anweisungen, denen Claude bei `/turing-export` folgt |
| `scripts/render.py` | Markdown → PDF (alle Einstellungen als Kommandozeilen-Flags, siehe `--help`) |
| `scripts/style.css` | Layout der PDFs |
| `scripts/extract.js` | Kleine, nur lesende Snippets, mit denen Claude in Chrome die Kursseiten liest |
| `scripts/html2md.py` | Liest gespeicherte Kursseiten (Option B) |
| `scripts/fetch_links.py` | Ruft die verlinkten Seiten eines Parts parallel als reinen Text für die Link-Prüfung ab |
| `scripts/stats.py` | Speichert Zeit und Verbrauch jedes Laufs |
| `config.example.yaml` | Vorlage für deine persönliche `config.yaml` |
| `requirements.txt` | Python-Pakete (`markdown`, `pygments`, `trafilatura`, `pypdf`) – nur ohne uv nötig |
| `.gitignore` | Erlaubnisliste: Git erfasst nur die Dateien oben – deine `config.yaml`, Exporte und gespeicherte Kursseiten können nicht versehentlich committet werden |
| `LICENSE` | MIT-Lizenz |
| `README.md` / `README.de.md` | Diese Anleitung auf Englisch / Deutsch |
