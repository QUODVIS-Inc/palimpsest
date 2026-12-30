import pathlib,zipfile,tarfile,hashlib,json,csv,time,statistics
ROOT=pathlib.Path(__file__).resolve().parent
raw=ROOT/"raw"; data=ROOT/"corpora"; data.mkdir(exist_ok=True)
summary={}
def hashfile(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while x:=f.read(1<<20):h.update(x)
 return h.hexdigest()
for archive in [raw/"govdocs-641.zip",raw/"govdocs-638.zip",raw/"Python-3.12.10.tgz"]:
 if not archive.exists():continue
 dataset=archive.name.split('.')[0] if archive.suffix==".zip" else "cpython-3.12.10"
 d=data/dataset;d.mkdir(exist_ok=True); records=[]
 def write(name,src):
  index=len(records);p=d/f"{index:06d}.bin";h=hashlib.sha256();size=0
  with p.open("wb") as dst:
   while chunk:=src.read(1<<20):dst.write(chunk);h.update(chunk);size+=len(chunk)
  records.append((p.name,name,size,h.hexdigest()))
 if archive.suffix==".zip":
  with zipfile.ZipFile(archive) as z:
   for info in sorted(z.infolist(),key=lambda i:i.filename):
    if not info.is_dir():
     with z.open(info) as f:write(info.filename,f)
 else:
  with tarfile.open(archive,"r:gz") as t:
   # Sort by archive member name deterministically. Opening untrusted files as bytes only.
   for m in sorted((x for x in t.getmembers() if x.isfile()),key=lambda x:x.name):
    with t.extractfile(m) as f:write(m.name,f)
 with (ROOT/"results"/f"{dataset}_manifest.csv").open("w",newline="") as f:
  w=csv.writer(f);w.writerow(["id","source_member","size","sha256"]);w.writerows(records)
 assert len(records)==len(list(d.glob("*.bin")))
 summary[dataset]={"archive":archive.name,"archive_sha256":hashfile(archive),"records":len(records),"bytes":sum(x[2] for x in records),"median":statistics.median(x[2] for x in records)}
 print(dataset,summary[dataset],flush=True)
(ROOT/"results/corpus_summary.json").write_text(json.dumps(summary,indent=2))
