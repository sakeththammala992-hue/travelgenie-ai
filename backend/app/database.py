"""Persistence: MongoDB Atlas if MONGODB_URI reachable, else local JSON store (same interface)."""
import os, json, threading, uuid
from datetime import datetime, timezone

def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return str(uuid.uuid4())

class JsonDB:
    def __init__(self, path):
        self.path=path; self.lock=threading.Lock()
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path),exist_ok=True)
            with open(path,"w") as f: json.dump({"users":[],"trips":[],"feedback":[]},f)
    def _load(self):
        with open(self.path) as f: return json.load(f)
    def _save(self,d):
        with open(self.path,"w") as f: json.dump(d,f,indent=1)
    def insert(self,coll,doc):
        with self.lock:
            d=self._load(); doc=dict(doc); doc.setdefault("_id",uid()); doc.setdefault("created_at",now())
            d.setdefault(coll,[]).append(doc); self._save(d); return doc
    def find(self,coll,pred=None):
        d=self._load(); rows=d.get(coll,[])
        return [r for r in rows if pred(r)] if pred else list(rows)
    def find_one(self,coll,pred):
        r=self.find(coll,pred); return r[0] if r else None
    def update(self,coll,_id,changes):
        with self.lock:
            d=self._load()
            for r in d.get(coll,[]):
                if r.get("_id")==_id: r.update(changes); r["updated_at"]=now(); self._save(d); return r
        return None
    def delete(self,coll,_id):
        with self.lock:
            d=self._load(); before=len(d.get(coll,[])); d[coll]=[r for r in d.get(coll,[]) if r.get("_id")!=_id]; self._save(d); return len(d[coll])<before

class MongoDB:
    def __init__(self, uri):
        from pymongo import MongoClient
        self.client=MongoClient(uri, serverSelectionTimeoutMS=2500)
        self.client.admin.command("ping")
        dbname=os.getenv("MONGODB_DB","travelgenie")
        self.db=self.client[dbname]
    def insert(self,coll,doc):
        doc=dict(doc); doc.setdefault("_id",uid()); doc.setdefault("created_at",now())
        self.db[coll].insert_one(doc); return doc
    def find(self,coll,pred=None):
        rows=list(self.db[coll].find({},{"_id":0}))
        if not pred: return rows
        # pred is python fn - Mongo path: fetch id too for updates if needed
        rows2=list(self.db[coll].find({}))
        out=[]
        for r in rows2:
            r=dict(r); r["_id"]=str(r["_id"]) if not isinstance(r["_id"],str) else r["_id"]
            if pred(r): out.append(r)
        return out
    def find_one(self,coll,pred):
        r=self.find(coll,pred); return r[0] if r else None
    def update(self,coll,_id,changes):
        self.db[coll].update_one({"_id":_id},{"$set":{**changes,"updated_at":now()}}); return self.find_one(coll,lambda r:r.get("_id")==_id)
    def delete(self,coll,_id): return bool(self.db[coll].delete_one({"_id":_id}).deleted_count)

def get_db():
    uri=os.getenv("MONGODB_URI","")
    if uri:
        try:
            db=MongoDB(uri); print("Connected MongoDB"); return db,"mongo"
        except Exception as e:
            print(f"Mongo unavailable ({e}) -> JSON store fallback")
    base=os.path.join(os.path.dirname(__file__),"..","data_store.json")
    abs_base=os.path.abspath(base)
    if os.getenv("VERCEL") or not os.access(os.path.dirname(abs_base), os.W_OK):
        tmp_path="/tmp/data_store.json"
        if not os.path.exists(tmp_path) and os.path.exists(abs_base):
            import shutil
            shutil.copyfile(abs_base, tmp_path)
        return JsonDB(tmp_path),"json-tmp"
    return JsonDB(abs_base),"json-local"

DB, DB_KIND = get_db()
