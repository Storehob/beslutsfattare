# Design: Beslutsfattare – KTH/SCI delegationsordning

**Datum:** 2026-05-26  
**Status:** Godkänd  
**Syfte:** Enkelt CLI-verktyg för att slå upp vem som fattar ett givet beslut enligt KTH:s och SCI:s delegationsordningar.

---

## Bakgrund

KTH:s och SCI:s styrning regleras i fyra dokument:
- **Delegationsordning för KTH** (~92 K tecken) – Rektor, Prorektor, Universitetsdirektör, Skolchef, Vicerektor, Fakultetsråd, Fakultetsnämnd, Säkerhetsskyddschef, forskningsavtal, exportkontroll
- **Arbets- och delegationsordning för SCI-skolan** (~33 K tecken) – Skolchef, Prefekt, Avdelningschef, GA, FA, FFA, JMLA
- **Arbets- och delegationsordning för verksamhetsstödet** (~57 K tecken)
- **Arbetsordning vid KTH** (~75 K tecken) – övergripande styrning

Totalt ~65 000 tokens – ryms i Claudes kontextfönster med prompt caching.

---

## Arkitektur

```
beslutsfattare/
├── beslutsfattare.py       ← interaktivt CLI-skript (huvudingång)
├── extract_pdfs.py         ← engångsskript: PDF → .txt
├── data/
│   ├── delegationsordning-kth.txt
│   ├── sci-arbets-delegationsordning.txt
│   ├── verksamhetsstodet.txt
│   └── arbetsordning-kth.txt
└── .env                    ← ANTHROPIC_API_KEY (ej i git)
```

### Flöde

1. `extract_pdfs.py` körs en gång och extraherar alla fyra PDF:er till `data/`
2. `beslutsfattare.py` startas, läser alla fyra textfiler till minnet
3. Interaktiv loop: användaren skriver en fråga → Claude API anropas → svar visas
4. Dokumenttexten cachas via Anthropic SDK:s prompt caching (sparar ~90 % på tokens)

---

## Komponenter

### extract_pdfs.py
- Använder `pdfminer.six` (redan installerat)
- Extraherar text från varje PDF, sparar till `data/`
- Rapporterar tydligt om en fil misslyckas

### beslutsfattare.py
- Laddar `.env` med `python-dotenv`
- Läser alla fyra `.txt`-filer vid start
- Skapar Anthropic-klient med `anthropic` SDK
- Interaktiv loop med `input()`
- Skickar fråga till `claude-haiku-4-5-20251001` med prompt caching på dokumenttexten
- Visar strukturerat svar

### Systemprompt (svenska)
```
Du är expert på KTH:s och SCI:s delegationsordningar. Din uppgift är att 
identifiera vem som beslutar om ett givet ärende. 

Svara alltid i detta format:
👤 Beslutsfattare:   [roll/titel]
🔁 Vidaredelegering: [Ja / Nej / Ja (upp till X kr) / Ej angivet]
📄 Källa:            [dokumentnamn, avsnitt]
💬 Motivering:       [kort citat eller förklaring]

Om beslutet berörs av flera nivåer, lista alla.
Om frågan faller utanför dokumentens scope, svara: 
"Kan inte besvara – frågan täcks inte av dessa dokument."
```

---

## Utdataformat

```
─────────────────────────────────────────────────
👤 Beslutsfattare:   Prefekt
🔁 Vidaredelegering: Nej
📄 Källa:            SCI arbets- och delegationsordning, avsnitt 3.2.2
💬 Motivering:       "Anställning som postdoktor enligt avtal om
                      tidsbegränsad anställning..." beslutas av prefekt.
─────────────────────────────────────────────────
```

---

## Felhantering

| Situation | Beteende |
|-----------|----------|
| Fråga utanför scope | Claude svarar tydligt att frågan inte täcks |
| Saknad API-nyckel | Felmeddelande: "Sätt ANTHROPIC_API_KEY i .env-filen" |
| Otydlig fråga (flera nivåer) | Claude listar alla relevanta beslutsfattare |
| PDF-extraktion misslyckas | extract_pdfs.py rapporterar vilken fil |

---

## Tekniska val

- **Modell:** `claude-haiku-4-5-20251001` – snabb och billig för uppslagningstjänst
- **Prompt caching:** Dokumenttexten läggs i `cache_control`-block → varje ny fråga kostar bara frågetokens, inte dokumenttokens
- **Språk:** Python 3, inga externa ramverk utöver `anthropic` och `python-dotenv`
- **Interaktivt läge:** Loop tills användaren skriver `avsluta`

---

## Beroenden

```
anthropic>=0.40.0
pdfminer.six>=20221105
python-dotenv>=1.0.0
```

---

## Avgränsningar

- Täcker bara de fyra befintliga dokumenten – uppdateras inte automatiskt när dokumenten revideras
- Inget minne mellan sessioner
- Inget webb-UI
