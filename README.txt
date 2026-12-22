CASPER ORGANIZER 1.1
Local Windows file assistant
=============================

GET STARTED
1. Extract the ZIP into a folder (do not run from inside the ZIP).
2. Make sure Python 3.10 or newer with tkinter is installed. A standard
   Windows Python installation from https://www.python.org/downloads/
   includes tkinter. No pip packages or API keys are required.
3. Double-click Start-Casper.bat. Alternatively run:
       py -3 casper.py
4. Try it on a small copied test folder first. Then choose Downloads,
   Desktop, Documents, or any ordinary user folder.
5. Keep "Include subfolders" OFF initially. Press Scan & preview.
   Scanning does not move files.
6. Review the table. Click the Move? column to toggle a file. Double-click
   a row to see its full original and proposed destination paths.
   Click a column header (for example Size) to sort.
7. Press Move selected files and confirm. Files are moved into a new
   "Casper Organized" folder inside EACH selected source folder.
8. To revert, press Undo a batch, choose its timestamped history journal,
   and confirm. Restore works only while original paths are unoccupied
   and moved files have not changed.

VERSION 1.1
- Downloads, Desktop and Documents are no longer blocked just because
  loose manifest files are present. Real version-control roots and nested
  coding project folders remain protected. Scan warnings specify the
  offending path or marker.
- Window fits smaller screens more comfortably.

WHAT IT DOES
- Filename and extension rules prioritize SmartShuttle, TOM/FYP, DevOps,
  semester courses, VEYL, portfolio, client work and personal projects.
  Other supported files are grouped under By File Type.
- Exact duplicate detection compares SHA-256 content hashes of files with
  matching sizes. Duplicate candidates are unselected by default.
- Size sorting highlights the largest eligible files; it is not a disk
  storage analyzer and excludes protected/unsupported entries.
- No accounts, subscriptions, internet access or external APIs.
- No permanent deletion function, no duplicate auto-deletion.
- Never deliberately overwrites an existing file. Conflicting proposed
  names get numeric suffixes; conflicts after preview are skipped.
- Existing code project folders, system/hidden folders, source code
  files, executables, shortcut files and symbolic links/reparse points
  are excluded by conservative rules. ZIP files can move as single files.
- Keeps original and destination paths in a local batch journal:
      %LOCALAPPDATA%\CasperOrganizer\history
  Keep this directory to retain undo. It includes your file paths.

IMPORTANT LIMITATIONS
- It is a rule-based local organizer, not a generative AI agent. Names can
  be ambiguous; review proposed categories before moving important files.
- It does not inspect document content or sort whole folders. It scans
  supported loose files and optionally ordinary subfolders.
- It doesn't need administrator access. Do not use it on Windows system
  folders or an entire disk. Some OneDrive/cloud folders or redirected
  locations may be skipped due to conservative link protection.
- Project detection recognizes common markers, not every possible project.
  Do not enable recursion inside important source, synchronized or shared
  folders unless you understand how the changes affect your files.
- Moving a file may break links, recent-file entries or application
  references. A source backup is recommended before large batches.
- Undo isn't a backup. If a file has changed, an original path is occupied,
  or a crash interrupted a movement journal, Casper leaves the file alone
  and reports a warning. Inspect these files manually.
- The core was tested on sample folders in a Linux environment. The Windows
  launcher and native GUI have not been run on a physical Windows laptop.

DEVELOPER TESTS
Open a terminal in the extracted folder and run:
    py -3 -m unittest -v
