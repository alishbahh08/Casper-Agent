<div align="center">

<img src="assets/casper-orb.png" alt="Casper — an iridescent glass orb" width="100%" />

<h1>C A S P E R</h1>

Your intelligent desktop companion.

<img src="https://img.shields.io/badge/Windows-11294A?style=flat-square&logo=windows&logoColor=60A5FA" alt="Windows" />
<img src="https://img.shields.io/badge/v1.1-123728?style=flat-square&color=123728&labelColor=123728" alt="Version 1.1" />
<img src="https://img.shields.io/badge/Productivity-33234E?style=flat-square" alt="Productivity" />

[Overview](#meet-casper) · [Installation](#installation-guide) · [Architecture](#architecture) · [Developer](#developer)

</div>

## Meet Casper

A personal desktop assistant designed to organize your digital life. Casper combines local, rule-based automation with a review-first workflow — no accounts, API keys, or additional Python packages required.

<table>
<tr>
<td width="50%" valign="top">

### Folder organization
Classify loose files by project and file type.

</td>
<td width="50%" valign="top">

### Duplicate detection
Find identical files using SHA-256 content hashes.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### Scan & preview
Review and select proposed movements before applying them.

</td>
<td width="50%" valign="top">

### Undo & protection
Restore eligible moved files and help protect coding projects.

</td>
</tr>
</table>

## Installation guide

<details>
<summary><strong>01 — Get Casper</strong></summary>

Download or clone the repository:

```bash
git clone https://github.com/alishbahh08/Casper-Agent.git
cd Casper-Agent
```

</details>

<details>
<summary><strong>02 — Install Python</strong></summary>

Install [Python 3.10 or newer](https://www.python.org/downloads/) with Tkinter enabled. No extra pip packages are required.

</details>

<details>
<summary><strong>03 — Launch the desktop assistant</strong></summary>

Double-click `Start-Casper.bat` on Windows, or use:

```powershell
py -3 casper.py
```

Start with a copied test folder, preview the changes, then move only the files you've selected.

</details>

## Architecture

```mermaid
flowchart TD
    A[Choose folder] --> B[Scan and classify]
    B --> C[Detect exact duplicates]
    C --> D[Preview proposed destinations]
    D --> E{Confirm selected files?}
    E -->|Yes| F[Move selected files]
    E -->|No| D
    F --> G[Record local undo history]
```

<details>
<summary><strong>Technology stack</strong></summary>

- Python 3.10+
- Tkinter desktop interface
- pathlib and local filesystem operations
- SHA-256 exact duplicate detection
- unittest automated tests
- Windows batch launcher

</details>

<details>
<summary><strong>Project structure</strong></summary>

```text
Casper-Agent/
├── assets/
│   └── casper-orb.png
├── casper.py
├── organizer.py
├── test_organizer.py
├── Start-Casper.bat
├── README.md
└── README.txt
```

</details>

<details>
<summary><strong>Privacy and safety</strong></summary>

Casper processes files locally and has no permanent deletion feature. It uses conservative rules to protect common code projects and avoids deliberately overwriting files. Undo depends on the original path being available and the moved file remaining unchanged. Review proposed actions and maintain backups before large moves.

Casper v1.1 is a rule-based organizer, not a generative AI agent.

</details>

<details>
<summary><strong>Developer tests</strong></summary>

```powershell
py -3 -m unittest -v
```

The core was tested against sample folders in a Linux environment; the native Windows GUI and launcher have not been tested on a physical Windows laptop.

</details>

---

<div align="center">

## Developer

**Alishbah Tanoli**  
Software Engineer

[GitHub](https://github.com/alishbahh08) · [Email](mailto:tanolialishba.88@gmail.com)

**Organize smarter. Stay focused.**

</div>
