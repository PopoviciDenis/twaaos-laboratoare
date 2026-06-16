# Laborator 06 - Gemini CLI, agenți și skill-uri

## 1. Instalare și autentificare

Gemini CLI necesită Node.js 18 LTS sau mai nou. Pașii folosiți:

```bash
node --version
npm --version
npm install -g @google/gemini-cli
gemini --version
gemini
```

La prima pornire se alege autentificarea cu Google sau cu API Key.

## 2. Skill-uri folosite

Au fost pregătite skill-uri în folderul `.gemini/skills/`:

- `traductor.md` - skill simplu pentru traducere automată.
- `deep-researcher.md` - skill convertit/adaptat pentru Gemini CLI.
- `brainstorming.md` - skill pentru analiză și design înainte de implementare.

Skill-urile Gemini sunt fișiere Markdown cu frontmatter YAML:

```yaml
---
name: nume-skill
description: descriere + când trebuie folosit
---
```

## 3. Comparație Claude Code vs Gemini CLI

| Aspect | Claude Code | Gemini CLI |
|---|---|---|
| Format | Markdown cu YAML frontmatter | Markdown cu YAML frontmatter |
| Director global | `~/.claude/skills/` | `~/.gemini/skills/` |
| Director local | `.claude/skills/` | `.gemini/skills/` |
| Invocare | `/skill-name` | `/skill-name` |
| Descriere | de obicei scurtă | mai detaliată, include „Use when...” |
| Tool-uri | menționate generic | recomandat să fie menționate explicit |

Concluzie: structura este asemănătoare, dar Gemini CLI pune mai mult accent pe descrierea clară a momentului în care skill-ul trebuie activat și pe menționarea explicită a tool-urilor.

## 4. Comandă personalizată TOML

A fost creată comanda `.gemini/commands/doc/functie.toml`, invocabilă prin:

```text
/doc:functie nume_functie
```

Scopul comenzii este să caute o funcție Python și să genereze documentație tip Google Style docstring.

## 5. Agent headless

A fost creat scriptul `scripts/raport-zilnic.sh`, care poate fi rulat pentru generarea unui raport zilnic din modificările Git:

```bash
bash scripts/raport-zilnic.sh
```

Scriptul folosește Gemini CLI în mod non-interactiv, cu output JSON.
