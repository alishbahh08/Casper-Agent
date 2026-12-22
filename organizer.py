"""Local, preview-first file organization engine. Standard library only."""
from __future__ import annotations
import hashlib
import os
import re
import stat
import json
import time
from dataclasses import dataclass
from pathlib import Path

DEST = "Casper Organized"
MARKERS = {".git", ".hg", ".svn", "package.json", "pyproject.toml", "requirements.txt", "pom.xml", "build.gradle", "cargo.toml", "go.mod", "composer.json", "makefile", "dockerfile", "compose.yaml", "docker-compose.yml", "jenkinsfile", "pubspec.yaml", "renv.lock", ".project", "cmakelists.txt", "manage.py", "setup.py", "setup.cfg"}
SKIP_DIRS = {"node_modules", "appdata", "program files", "program files (x86)", "windows", "programdata", "venv", "site-packages", "__pycache__", "dist", "build", "vendor", "target", "casper organized", "system volume information", "$recycle.bin"}
CODE = {".py",".pyw",".js",".jsx",".ts",".tsx",".json",".yaml",".yml",".toml",".xml",".html",".htm",".css",".scss",".java",".class",".c",".cpp",".h",".cs",".go",".rs",".php",".rb",".sql",".r",".rmd",".ipynb",".sh",".ps1",".bat",".cmd",".env",".ini",".cfg",".conf",".lock",".sln",".csproj",".jar",".dll",".sys",".exe",".msi",".lnk",".url",".reg",".pem",".key",".pfx",".cer",".apk",".iso",".vhd",".vhdx"}
TYPES = {
 "Documents": {".pdf",".doc",".docx",".odt",".txt",".rtf",".md"},
 "Spreadsheets": {".xlsx",".xls",".csv",".ods"},
 "Presentations": {".pptx",".ppt",".odp"},
 "Images": {".png",".jpg",".jpeg",".webp",".gif",".heic",".tiff",".bmp",".svg"},
 "Videos": {".mp4",".mov",".mkv",".avi",".webm",".m4v"},
 "Audio": {".mp3",".wav",".m4a",".aac",".flac",".ogg"},
 "Archives": {".zip",".rar",".7z",".tar",".gz"},
 "Designs": {".psd",".ai",".fig",".xd",".indd",".blend",".afdesign"},
}
RULES = [
 ("Software Engineering/SmartShuttle", r"smart[\s_-]*shuttle"),
 ("University/FYP - TOM", r"\b(?:fyp|train[\s_-]*optimal[\s_-]*model|tom[\s_-]*(?:proposal|architecture|diagram|report|presentation))\b"),
 ("Software Engineering/DevOps Projects", r"noor[\s_-]*prayer|docker|kubernetes|jenkins|devops|csc418"),
 ("University/Semester 7/Compiler Construction", r"compiler|jflex|parser|first[\s_-]*follow"),
 ("University/Semester 7/Advanced Database", r"advanced[\s_-]*database|csc316|brewlytics|nosql"),
 ("University/Semester 7/Data Science", r"data[\s_-]*sci(?:ence)?|student[\s_-]*performance|linear[\s_-]*regression|\bpocket\b"),
 ("Freelancing and VEYL/VEYL", r"\bveyl\b"),
 ("Freelancing and VEYL/Portfolio", r"portfolio|resume|\bcv\b"),
 ("Freelancing and VEYL/Client Projects", r"summy|halwa[\s_-]*poori|fiverr|upwork|client[\s_-]*"),
 ("University/Lectures and Notes", r"lecture|assignment|quiz|midterm|mock[\s_-]*paper|final[\s_-]*exam|semester"),
 ("Personal/Mama", r"\bmama\b|gift[\s_-]*basket|afza[\s_-]*hijri"),
]
@dataclass
class FileItem:
    source: Path
    destination: Path
    category: str
    size: int
    mtime: int
    duplicate: str = ""
    selected: bool = True

def identity(p):
    s=p.stat()
    return s.st_size,s.st_mtime_ns

def unsafe_link(p):
    try:
        s=p.lstat()
        return p.is_symlink() or bool(getattr(s,"st_file_attributes",0) & getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",1024))
    except OSError:
        return True

def hidden(p):
    try:
        return p.name.startswith(".") or bool(getattr(p.lstat(),"st_file_attributes",0) & 6)
    except OSError:
        return True

def known_folders():
    names={"Desktop":"Desktop","Downloads":"{374DE290-123F-4565-9164-39C4925E467B}","Documents":"Personal"}
    out={}
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            for label,v in names.items():
                try: out[label]=Path(os.path.expandvars(winreg.QueryValueEx(k,v)[0]))
                except OSError: pass
    except (ImportError,OSError): pass
    return {k:out.get(k,Path.home()/k) for k in names}

def container_paths():
    # Standard personal folders can contain loose project manifest downloads
    # without themselves being project directories.
    home=Path.home()
    return {str(p.absolute()).casefold() for p in (*known_folders().values(),home,*home.parents)}

def project_reason(p, containers=None):
    containers=container_paths() if containers is None else containers
    try:
        if str(p.absolute()).casefold() in containers:
            # Genuine version-control roots remain protected even here.
            for name in (".git",".hg",".svn"):
                marker=p/name
                if marker.exists() or marker.is_symlink():
                    return f"Version-control marker {name} in {p}"
            return None
        names={x.name.lower() for x in p.iterdir()}
        match=sorted((names & MARKERS) | {x for x in names if x.endswith((".sln",".csproj",".rproj"))})
        if match: return f"Project marker {match[0]} in {p}"
        return None
    except OSError as e:
        return f"Cannot inspect folder {p}: {e}"

def project(p, containers=None):
    return project_reason(p, containers) is not None

def root_problem(p, containers=None):
    if not p.is_dir(): return f"Folder does not exist or cannot be accessed: {p}"
    if p.parent==p: return "Whole-drive scans are disabled; choose a personal folder."
    if any(x.lower() in SKIP_DIRS for x in p.parts): return f"System or protected directory: {p}"
    for a in (p,*p.parents):
        if unsafe_link(a):
            return f"Linked, cloud-reparse or inaccessible path: {a}. Choose an ordinary local folder."
    containers=container_paths() if containers is None else containers
    for a in (p,*p.parents):
        if a.parent!=a:
            reason=project_reason(a,containers)
            if reason: return reason
    return None

def disallowed_root(p):
    return root_problem(p) is not None

def classify(p):
    ext=p.suffix.lower()
    if p.name.lower() in MARKERS or ext in CODE or ext not in set().union(*TYPES.values()):
        return None
    # Classify by project first, then by media type. Ambiguous names remain generic.
    stem=re.sub(r"[_-]+"," ",p.stem.lower())
    for category, pattern in RULES:
        if re.search(pattern,stem):
            return category
    return next(("By File Type/"+k for k,v in TYPES.items() if ext in v),None)

def unique_target(path, reserved):
    candidate=path
    i=2
    while candidate.exists() or candidate.is_symlink() or str(candidate).casefold() in reserved:
        candidate=path.with_name(f"{path.stem} ({i}){path.suffix}")
        i+=1
    reserved.add(str(candidate).casefold())
    return candidate

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def scan(roots, recursive=False, duplicates=True, report=lambda s:None, canceled=lambda:False):
    items=[]; skipped=0; errors=[]; reserved=set(); seen=set()
    own=Path(__file__).resolve().parent
    containers=container_paths()
    for raw in roots:
        root=Path(raw).absolute()
        reason=root_problem(root,containers)
        if reason:
            errors.append(reason)
            continue
        stack=[root]
        while stack and not canceled():
            folder=stack.pop()
            if folder!=root and (folder.name.lower() in SKIP_DIRS or hidden(folder) or unsafe_link(folder) or project(folder,containers) or folder==own):
                skipped+=1; continue
            try: entries=sorted(folder.iterdir(),key=lambda p:p.name.casefold())
            except OSError as e: errors.append(str(e)); continue
            for p in entries:
                if canceled(): break
                if unsafe_link(p) or hidden(p): skipped+=1; continue
                if p.is_dir():
                    if recursive: stack.append(p)
                    else: skipped+=1
                    continue
                if not p.is_file() or p.parent==own: skipped+=1; continue
                key=str(p).casefold()
                if key in seen: continue
                seen.add(key)
                cat=classify(p)
                if not cat: skipped+=1; continue
                try: size,mt=identity(p)
                except OSError as e: errors.append(str(e)); continue
                dest=unique_target(root/DEST/Path(cat)/p.name,reserved)
                items.append(FileItem(p,dest,cat,size,mt))
            report(f"Scanning… {len(items):,} eligible files")
    if duplicates and not canceled():
        sizes={}
        for item in items: sizes.setdefault(item.size,[]).append(item)
        groups=0
        for size, group in sizes.items():
            if canceled(): break
            if len(group)<2: continue
            hashes={}
            for item in group:
                if canceled(): break
                try:
                    h=digest(item.source)
                    if identity(item.source)==(item.size,item.mtime):
                        hashes.setdefault(h,[]).append(item)
                except OSError as e: errors.append(str(e))
            for same in hashes.values():
                if len(same)>1:
                    groups+=1
                    for item in same: item.duplicate=f"Group {groups}"; item.selected=False
            report(f"Checking duplicates… {groups} groups")
    return items,skipped,errors

def append_event(log, event):
    log.parent.mkdir(parents=True,exist_ok=True)
    with log.open("a",encoding="utf-8") as f:
        f.write(json.dumps(event,ensure_ascii=False)+"\n"); f.flush(); os.fsync(f.fileno())

def guard_destination(p):
    for parent in p.parents:
        if parent.exists() and unsafe_link(parent):
            raise OSError(f"Destination crosses link: {parent}")
    if p.exists() or p.is_symlink():
        raise FileExistsError(f"Destination already exists: {p}")

def move_one(item,log):
    src,dst=item.source,item.destination
    reason=root_problem(src.parent)
    if reason or unsafe_link(src):
        raise OSError(reason or "Source is linked or missing")
    if identity(src)!=(item.size,item.mtime):
        raise OSError("Source changed after scan; rescan first")
    guard_destination(dst)
    dst.parent.mkdir(parents=True,exist_ok=True)
    guard_destination(dst)
    event={"kind":"intent","source":str(src),"destination":str(dst),"size":item.size,"mtime":item.mtime,"id":str(time.time_ns())}
    append_event(log,event)
    # Same-volume rename: no copy, no permanent deletion. Windows rename refuses existing destination.
    os.rename(src,dst)
    append_event(log,{"kind":"moved","id":event["id"]})

def undo(log):
    events=[]
    with log.open(encoding="utf-8") as f:
        for line in f:
            try: events.append(json.loads(line))
            except json.JSONDecodeError: continue
    done={e["id"] for e in events if e["kind"]=="undone"}
    moved={e["id"] for e in events if e["kind"]=="moved"}
    count=0; errors=[]
    for e in reversed(events):
        if e["kind"]!="intent" or e["id"] in done: continue
        src,dst=Path(e["source"]),Path(e["destination"])
        try:
            if src.exists() and not dst.exists():
                if e["id"] not in moved: continue
                raise OSError("Original exists; moved file missing")
            if src.exists() or src.is_symlink():
                raise FileExistsError("Original path occupied; refusing overwrite")
            if e["id"] not in moved:
                raise OSError("Incomplete move record; inspect both paths manually")
            if unsafe_link(dst) or any(unsafe_link(a) for a in dst.parents) or identity(dst)!=(e["size"],e["mtime"]):
                raise OSError("Moved file missing, linked or changed; left in place")
            guard_destination(src)
            src.parent.mkdir(parents=True,exist_ok=True)
            guard_destination(src)
            os.rename(dst,src)
            append_event(log,{"kind":"undone","id":e["id"]}); count+=1
        except OSError as err: errors.append(f"{dst}: {err}")
    return count,errors
