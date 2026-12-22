import tempfile, unittest, os
from unittest.mock import patch
from pathlib import Path
from organizer import scan, move_one, undo, DEST, classify

class TestOrganizer(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/"Downloads"
        self.root.mkdir()
        self.log=Path(self.tmp.name)/"history.jsonl"
    def tearDown(self): self.tmp.cleanup()
    def make(self,name,content=b"sample"):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content);return p
    def test_scan_project_categories_and_protection(self):
        self.make("VEYL-launch.mp4",b"video")
        self.make("FYP_Final.docx",b"document")
        self.make("SmartShuttle.zip",b"archive")
        self.make("lecture.pdf",b"lecture")
        self.make("code.py")
        self.make("repo/package.json")
        self.make("repo/notes.pdf")
        self.make("plain/subfolder/photo.jpg",b"image")
        items,_,_=scan([self.root],recursive=True)
        names={i.source.name:i.category for i in items}
        self.assertEqual(names["VEYL-launch.mp4"],"Freelancing and VEYL/VEYL")
        self.assertEqual(names["FYP_Final.docx"],"University/FYP - TOM")
        self.assertEqual(names["SmartShuttle.zip"],"Software Engineering/SmartShuttle")
        self.assertNotIn("notes.pdf",names)
        self.assertNotIn("code.py",names)
        self.assertIn("photo.jpg",names)
    def test_default_not_recursive(self):
        self.make("nested/photo.jpg")
        self.assertEqual(scan([self.root])[0],[])
    def test_duplicate_detection(self):
        self.make("a.pdf",b"same");self.make("b.pdf",b"same");self.make("c.pdf",b"diff")
        items,_,_=scan([self.root]); duplicates=[i for i in items if i.duplicate]
        self.assertEqual(len(duplicates),2)
        self.assertTrue(all(not i.selected for i in duplicates))
    def test_move_and_undo(self):
        p=self.make("VEYL.mp4",b"sample")
        it=scan([self.root])[0][0]
        move_one(it,self.log)
        self.assertFalse(p.exists()); self.assertEqual(it.destination.read_bytes(),b"sample")
        n,errors=undo(self.log)
        self.assertEqual((n,errors),(1,[])); self.assertEqual(p.read_bytes(),b"sample")
        self.assertEqual(undo(self.log),(0,[]))
    def test_conflict_and_changed_source(self):
        p=self.make("report.pdf")
        it=scan([self.root])[0][0]
        it.destination.parent.mkdir(parents=True);it.destination.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):move_one(it,self.log)
        self.assertEqual(it.destination.read_bytes(),b"existing");self.assertTrue(p.exists())
        it=scan([self.root])[0][0]
        self.assertNotEqual(it.destination.name,"report.pdf")
        p.write_bytes(b"changed file")
        with self.assertRaises(OSError):move_one(it,self.log)
    def test_undo_never_overwrites(self):
        p=self.make("photo.jpg")
        it=scan([self.root])[0][0];move_one(it,self.log);p.write_bytes(b"new")
        n,errors=undo(self.log)
        self.assertEqual(n,0);self.assertTrue(errors);self.assertEqual(p.read_bytes(),b"new")
    def test_undo_changed_destination(self):
        self.make("photo.jpg")
        it=scan([self.root])[0][0];move_one(it,self.log);it.destination.write_bytes(b"changed")
        n,errors=undo(self.log)
        self.assertEqual(n,0);self.assertTrue(errors)
    def test_standard_downloads_with_loose_manifests(self):
        self.make("package.json")
        self.make("requirements.txt")
        self.make("Dockerfile")
        report=self.make("lecture.pdf",b"lecture")
        self.make("nested-repo/package.json")
        self.make("nested-repo/notes.pdf")
        with patch("organizer.known_folders",return_value={"Downloads":self.root}):
            items,_,errors=scan([self.root],recursive=True)
            self.assertEqual(errors,[])
            self.assertEqual([i.source for i in items],[report])
            move_one(items[0],self.log)
            self.assertEqual(undo(self.log),(1,[]))
    def test_real_git_root_still_protected(self):
        (self.root/".git").mkdir()
        self.make("report.pdf")
        with patch("organizer.known_folders",return_value={"Downloads":self.root}):
            items,_,errors=scan([self.root])
            self.assertEqual(items,[])
            self.assertIn("Version-control marker .git",errors[0])
    def test_protected_root_and_links(self):
        repo=self.root/"project";repo.mkdir();(repo/".git").mkdir();(repo/"report.pdf").write_bytes(b"x")
        self.assertEqual(scan([repo])[0],[])
        link=self.root/"linked.pdf"
        try:link.symlink_to(repo/"report.pdf")
        except OSError:return
        self.assertEqual(scan([self.root])[0],[])

if __name__=="__main__":unittest.main(verbosity=2)
