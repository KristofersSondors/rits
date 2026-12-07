# Rīts

**Rīts** (*Latvian for "Morning"*) is a dark-mode native Windows desktop newsroom that opens on PC startup to cluster and summarize today's biggest stories across **Tech & AI**, **Latvia & Baltics**, and **World News**.

**[Download Rits.exe (Windows Release)](https://github.com/KristofersSondors/rits/releases/latest)**

<p align="center">
  <img src="./assets/demo.gif" alt="Rīts Demo" width="100%" />
</p>

## Features
- **20 Curated RSS Sources**: Covers Tech & AI (*The Verge, TechCrunch, Ars Technica, WIRED, MIT Tech Review, Engadget, Hacker News*), Latvia (*LSM.lv, Delfi.lv, TVNET.lv, Baltic Times, ERR*), and World (*BBC, Guardian, NPR, Al Jazeera, DW, France 24, Sky News*).
- **Hero Bento + 3-Column Magazine Grid**: Surfaces the biggest multi-source stories at the top with RSS cover images.
- **In-App Article Reader**: Click any story to read 4–6 extracted paragraphs in-app before opening the original site.
- **Windows Startup Toggle & Optional AI Brief**: 1-click startup toggle in Settings, bookmarks in SQLite, and optional Gemini API integration.

## Run from Source
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
