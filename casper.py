from __future__ import annotations
import os, sys, threading, queue, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from organizer import scan, move_one, undo, DEST, known_folders

BG="#111827"; PANEL="#1e293b"; FG="#e5e7eb"; MUTED="#a7b3c6"; ACCENT="#a78bfa"
STATE=Path(os.environ.get("LOCALAPPDATA",str(Path.home()))) / "CasperOrganizer" / "history"

def human(n):
    for unit in ["B","KB","MB","GB","TB"]:
        if n<1024 or unit=="TB": return f"{n:.1f} {unit}"
        n/=1024

class App:
    def __init__(self,root):
        self.root=root; self.items=[]; self.roots=[]; self.busy=False; self.q=queue.Queue(); self.stop=threading.Event()
        root.title("Casper Organizer 1.1 | Local file assistant")
        root.geometry(f"{min(1220,root.winfo_screenwidth()-70)}x{min(760,root.winfo_screenheight()-110)}+20+20"); root.minsize(850,540); root.configure(bg=BG)
        style=ttk.Style(); style.theme_use("clam")
        style.configure(".",background=BG,foreground=FG,font=("Segoe UI",10))
        style.configure("TFrame",background=BG); style.configure("TLabel",background=BG,foreground=FG)
        style.configure("TButton",background=PANEL,foreground=FG,padding=(10,7),borderwidth=0)
        style.map("TButton",background=[("active","#334155"),("disabled","#182233")],foreground=[("disabled","#768396")])
        style.configure("Accent.TButton",background="#7c3aed",foreground="white",font=("Segoe UI",10,"bold"))
        style.map("Accent.TButton",background=[("active","#8b5cf6"),("disabled","#33244e")])
        style.configure("TCheckbutton",background=BG,foreground=FG); style.map("TCheckbutton",background=[("active",BG)])
        style.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=29,borderwidth=0)
        style.configure("Treeview.Heading",background="#263449",foreground=FG,padding=6,font=("Segoe UI",10,"bold"))
        style.map("Treeview",background=[("selected","#55488a")],foreground=[("selected","white")])
        header=ttk.Frame(root,padding=(24,18)); header.pack(fill="x")
        ttk.Label(header,text="CASPER / ORGANIZER",font=("Segoe UI",22,"bold"),foreground=ACCENT).pack(anchor="w")
        ttk.Label(header,text="Your laptop, organized safely. All files stay on this computer.",foreground=MUTED).pack(anchor="w",pady=(3,0))
        controls=ttk.Frame(root,padding=(24,0,24,10)); controls.pack(fill="x")
        ttk.Label(controls,text="SOURCE FOLDERS",font=("Segoe UI",10,"bold")).pack(anchor="w")
        row=ttk.Frame(controls); row.pack(fill="x",pady=6)
        self.quick=[]
        for name,p in known_folders().items():
            b=ttk.Button(row,text="+ "+name,command=lambda p=p:self.add(p)); b.pack(side="left",padx=(0,5)); self.quick.append(b)
        self.add_btn=ttk.Button(row,text="+ Choose folder",command=self.pick); self.add_btn.pack(side="left",padx=5)
        self.clear_btn=ttk.Button(row,text="Clear folders",command=self.clear); self.clear_btn.pack(side="left",padx=5)
        self.root_label=ttk.Label(controls,text="No folders selected",foreground=MUTED,wraplength=1100); self.root_label.pack(anchor="w")
        opts=ttk.Frame(controls); opts.pack(fill="x",pady=(9,0))
        self.rec=tk.BooleanVar(value=False); self.dups=tk.BooleanVar(value=True)
        self.rec_btn=ttk.Checkbutton(opts,text="Include subfolders (existing file references may break)",variable=self.rec); self.rec_btn.pack(side="left",padx=(0,15))
        self.dup_btn=ttk.Checkbutton(opts,text="Find exact duplicates",variable=self.dups); self.dup_btn.pack(side="left")
        self.scan_btn=ttk.Button(opts,text="Scan & preview",style="Accent.TButton",command=self.start_scan); self.scan_btn.pack(side="right")
        self.cancel_btn=ttk.Button(opts,text="Cancel scan",command=self.stop.set,state="disabled"); self.cancel_btn.pack(side="right",padx=6)
        self.summary=ttk.Label(root,text="No scan yet",font=("Segoe UI",12,"bold"),padding=(24,5)); self.summary.pack(fill="x")
        area=ttk.Frame(root,padding=(24,0)); area.pack(fill="both",expand=True)
        cols=("select","file","category","size","dup","source")
        self.tree=ttk.Treeview(area,columns=cols,show="headings",selectmode="extended")
        for key,label,w in zip(cols,["Move?","File","Destination category","Size","Duplicate","Current location"],[65,260,245,90,100,300]):
            self.tree.heading(key,text=label,command=lambda k=key:self.sort(k)); self.tree.column(key,width=w,minwidth=50,stretch=key in ("file","category","source"))
        self.tree.pack(side="left",fill="both",expand=True); sb=ttk.Scrollbar(area,orient="vertical",command=self.tree.yview); sb.pack(side="right",fill="y"); self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<Button-1>",self.click); self.tree.bind("<Double-1>",self.details)
        bottom=ttk.Frame(root,padding=(24,12)); bottom.pack(fill="x")
        self.all_btn=ttk.Button(bottom,text="Select safe files",command=lambda:self.change_all(True)); self.all_btn.pack(side="left")
        self.none_btn=ttk.Button(bottom,text="Deselect all",command=lambda:self.change_all(False)); self.none_btn.pack(side="left",padx=6)
        self.undo_btn=ttk.Button(bottom,text="Undo a batch",command=self.undo_batch); self.undo_btn.pack(side="right")
        self.apply_btn=ttk.Button(bottom,text="Move selected files",style="Accent.TButton",command=self.apply); self.apply_btn.pack(side="right",padx=8)
        self.status=ttk.Label(root,text="Choose Downloads to begin. No changes happen during a scan.",foreground=MUTED,padding=(24,0,24,12)); self.status.pack(fill="x")
        self.reverse=False; self.set_busy(False); root.after(100,self.poll); root.protocol("WM_DELETE_WINDOW",self.close)
    def set_busy(self,b,scanning=False):
        self.busy=b
        for w in [*self.quick,self.add_btn,self.clear_btn,self.rec_btn,self.dup_btn,self.scan_btn,self.all_btn,self.none_btn,self.undo_btn,self.apply_btn]:
            w.configure(state="disabled" if b else "normal")
        self.cancel_btn.configure(state="normal" if scanning else "disabled")
    def close(self):
        if self.busy: messagebox.showinfo("Please wait","An operation is running. Let it finish before closing.")
        else:self.root.destroy()
    def invalidate(self):
        self.items=[]; self.tree.delete(*self.tree.get_children()); self.summary.configure(text="No scan yet")
    def add(self,p):
        p=Path(p).absolute()
        if not p.is_dir(): messagebox.showwarning("Folder unavailable",str(p)); return
        if any(p==x or p in x.parents or x in p.parents for x in self.roots):
            messagebox.showinfo("Folder overlap","Choose separate, non-overlapping source folders."); return
        self.roots.append(p); self.root_label.configure(text="  •  ".join(map(str,self.roots))); self.invalidate()
    def pick(self):
        p=filedialog.askdirectory(title="Choose a folder to inspect")
        if p:self.add(p)
    def clear(self):
        self.roots=[]; self.invalidate(); self.root_label.configure(text="No folders selected")
    def start_scan(self):
        if not self.roots: messagebox.showinfo("Choose a folder","Start with Downloads or Desktop."); return
        self.invalidate(); self.stop.clear(); self.set_busy(True,True); self.status.configure(text="Scanning…")
        roots=list(self.roots); rec=self.rec.get(); dups=self.dups.get()
        def work():
            try:self.q.put(("scan",scan(roots,rec,dups,lambda s:self.q.put(("status",s)),self.stop.is_set)))
            except Exception as e:self.q.put(("error",str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:
            while True:
                kind,x=self.q.get_nowait()
                if kind=="status": self.status.configure(text=x)
                elif kind=="scan":
                    self.set_busy(False)
                    self.items,skipped,errors=x
                    if self.stop.is_set(): self.invalidate(); self.status.configure(text="Scan canceled; nothing moved."); continue
                    for i,item in enumerate(self.items): self.tree.insert("", "end",iid=str(i),values=self.vals(item))
                    self.update_summary()
                    self.status.configure(text=f"{skipped:,} protected, unsupported, or unscanned entries skipped. {len(errors)} warnings. Double-click a row for full paths.")
                    if errors:messagebox.showwarning("Scan warnings","\n".join(errors[:12]))
                elif kind=="finish":
                    self.set_busy(False); self.invalidate(); self.status.configure(text=x[0]); messagebox.showinfo("Operation result",x[0]+("\n\nWarnings:\n"+"\n".join(x[1][:10]) if x[1] else ""))
                elif kind=="error":self.set_busy(False);self.status.configure(text="Operation stopped.");messagebox.showerror("Error",x)
        except queue.Empty:pass
        self.root.after(100,self.poll)
    def vals(self,item):
        return ("YES" if item.selected else "NO",item.source.name,item.category,human(item.size),item.duplicate,str(item.source.parent))
    def click(self,event):
        if self.busy:return
        if self.tree.identify_region(event.x,event.y)=="cell" and self.tree.identify_column(event.x)=="#1":
            iid=self.tree.identify_row(event.y)
            if iid:
                item=self.items[int(iid)]; item.selected=not item.selected; self.tree.item(iid,values=self.vals(item)); self.update_summary()
                return "break"
    def details(self,event):
        iid=self.tree.identify_row(event.y)
        if iid:
            it=self.items[int(iid)]; messagebox.showinfo("File preview",f"From:\n{it.source}\n\nTo:\n{it.destination}\n\nSize: {human(it.size)}")
    def sort(self,k):
        if self.busy:return
        def key(i):
            it=self.items[int(i)]
            return {"select":it.selected,"file":it.source.name.lower(),"category":it.category,"size":it.size,"dup":it.duplicate,"source":str(it.source.parent)}[k]
        for n,i in enumerate(sorted(self.tree.get_children(),key=key,reverse=self.reverse)): self.tree.move(i,"",n)
        self.reverse=not self.reverse
    def update_summary(self):
        selected=[x for x in self.items if x.selected]
        self.summary.configure(text=f"{len(self.items):,} files found  |  {len(selected):,} selected ({human(sum(x.size for x in selected))})  |  {sum(bool(x.duplicate) for x in self.items):,} duplicate candidates")
    def change_all(self,yes):
        for i,item in enumerate(self.items):
            item.selected=bool(yes and not item.duplicate);self.tree.item(str(i),values=self.vals(item))
        self.update_summary()
    def apply(self):
        chosen=[x for x in self.items if x.selected]
        if not chosen:messagebox.showinfo("Nothing selected","Scan and select the files you want to move.");return
        if not messagebox.askyesno("Confirm file movements",f"Move {len(chosen)} files into '{DEST}' folders within the selected source folders?\n\nFiles will be moved, not deleted. Existing links to their old paths may stop working. You can undo the batch."):return
        self.set_busy(True)
        log=STATE/f"batch-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns()}.jsonl"
        def work():
            count=0; errors=[]
            for i,it in enumerate(chosen):
                try:move_one(it,log);count+=1
                except Exception as e:errors.append(f"{it.source.name}: {e}")
                self.q.put(("status",f"Moving {i+1}/{len(chosen)}…"))
            self.q.put(("finish",(f"Moved {count} files. {len(errors)} warnings. Rescan to refresh.",errors)))
        threading.Thread(target=work,daemon=True).start()
    def undo_batch(self):
        STATE.mkdir(parents=True,exist_ok=True)
        logs=sorted(STATE.glob("batch-*.jsonl"),reverse=True)
        if not logs:messagebox.showinfo("Undo","No movement history found.");return
        log=filedialog.askopenfilename(title="Choose a batch journal to undo (newest first)",initialdir=STATE,filetypes=[("Casper batch","batch-*.jsonl")],initialfile=logs[0].name)
        if not log:return
        if Path(log).parent.resolve()!=STATE.resolve() or not Path(log).name.startswith("batch-"):messagebox.showwarning("Invalid journal","Select a Casper batch from the history folder.");return
        if not messagebox.askyesno("Undo moves","Restore this batch's unchanged files to their original locations? Existing files will not be overwritten."):return
        self.set_busy(True)
        def work():
            try:
                n,errors=undo(Path(log)); self.q.put(("finish",(f"Restored {n} files. {len(errors)} warnings.",errors)))
            except Exception as e:self.q.put(("error",str(e)))
        threading.Thread(target=work,daemon=True).start()

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
