import io, os, uuid, hashlib, zipfile, subprocess, tempfile
from datetime import date
from pathlib import Path
from collections import Counter
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from app.main import engine, query, identity, require, document, visible, now, audit, Doc, create, listing
router=APIRouter(prefix='/api/v5')
def uid(): return str(uuid.uuid4())
def migrate(c):
    for s in (Path(__file__).parent/'migrations/005.sql').read_text().split(';'):
        if s.strip(): c.execute(text(s))
    c.execute(text('INSERT INTO schema_versions VALUES (5,:n) ON CONFLICT(version) DO NOTHING'),{'n':now()})
class AutoDoc(BaseModel):
    kind:str
    subject:str=Field(min_length=1,max_length=500)
    agency:str=''
    body:str=''
    due:date|None=None
    confidential:bool=False
@router.post('/documents')
def auto_doc(v:AutoDoc,u=Depends(identity)):
    require(u,'admin','leader','clerk')
    if v.kind not in ('in','out','internal'): raise HTTPException(400)
    year=date.today().year
    with engine.begin() as c:
        while True:
            n=c.execute(text('INSERT INTO counters_v5 VALUES (:k,:y,1) ON CONFLICT(kind,year) DO UPDATE SET n=counters_v5.n+1 RETURNING n'),dict(k=v.kind,y=year)).scalar_one()
            number=f'{year}/{v.kind.upper()}/{n:06d}'
            if not c.execute(text('SELECT id FROM documents WHERE number=:n'),dict(n=number)).first(): break
        id=uid()
        c.execute(text("INSERT INTO documents(id,number,kind,subject,agency,body,due,confidential,owner,created,status) VALUES (:id,:n,:k,:s,:a,:b,:d,:f,:u,:t,'received')"),dict(id=id,n=number,k=v.kind,s=v.subject,a=v.agency,b=v.body,d=v.due.isoformat() if v.due else None,f=int(v.confidential),u=u['id'],t=now()))
        audit(c,u['id'],'v5.create',id)
    return dict(id=id,number=number)
def attachment(id,u):
    rows=query('SELECT * FROM attachments_v5 WHERE id=:id',id=id)
    if not rows: raise HTTPException(404)
    a=rows[0]; document(u,a['document_id']); return a
@router.post('/documents/{id}/attachments')
def upload(id:str,f:UploadFile=File(...),u=Depends(identity)):
    d=document(u,id)
    if u['role']=='staff' and d['assignee']!=u['id']: raise HTTPException(403)
    if d['status'] in ('approved','archived'): raise HTTPException(409,'Hồ sơ đã đóng')
    name=Path(f.filename or '').name[:200]
    ext=Path(name).suffix.lower()
    types={'.pdf':'application/pdf','.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document','.xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}
    if ext not in types: raise HTTPException(415,'Chỉ PDF, DOCX, XLSX')
    data=f.file.read(10*1024*1024+1)
    if not data or len(data)>10*1024*1024: raise HTTPException(413)
    if ext=='.pdf' and not data.startswith(b'%PDF-'): raise HTTPException(415)
    if ext!='.pdf':
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names=z.namelist()
                if sum(i.file_size for i in z.infolist())>80*1024*1024 or len(names)>3000: raise ValueError()
                if ('word/document.xml' if ext=='.docx' else 'xl/workbook.xml') not in names: raise ValueError()
                if any('vbaproject' in x.lower() or 'embeddings/' in x.lower() for x in names): raise ValueError()
        except (ValueError,zipfile.BadZipFile): raise HTTPException(415,'Tệp không hợp lệ')
    aid=uid()
    with engine.begin() as c:
        c.execute(text('INSERT INTO attachments_v5 VALUES (:id,:d,:n,:m,:b,:s,:h,:t,:u)'),dict(id=aid,d=id,n=name,m=types[ext],b=data,s=len(data),h=hashlib.sha256(data).hexdigest(),t=now(),u=u['id']))
        audit(c,u['id'],'attachment.add',aid)
    return {'id':aid}
@router.get('/documents/{id}/attachments')
def attachments(id:str,u=Depends(identity)):
    document(u,id);return query('SELECT id,filename,mime,size,sha256,created FROM attachments_v5 WHERE document_id=:id',id=id)
@router.get('/attachments/{id}')
def download(id:str,u=Depends(identity)):
    a=attachment(id,u)
    return Response(bytes(a['data']),media_type='application/octet-stream',headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(a['filename'],safe=''),'X-Content-Type-Options':'nosniff','Cache-Control':'no-store'})
class Title(BaseModel): title:str=Field(min_length=1,max_length=300)
@router.post('/dossiers')
def dossier(v:Title,u=Depends(identity)):
    require(u,'admin','clerk','leader'); id=uid()
    with engine.begin() as c:
        c.execute(text('INSERT INTO dossiers_v5 VALUES (:id,:t,:u,:n)'),dict(id=id,t=v.title,u=u['id'],n=now()));audit(c,u['id'],'dossier.create',id)
    return {'id':id}
@router.get('/dossiers')
def dossiers(u=Depends(identity)):
    require(u,'admin','clerk','leader'); return query('SELECT * FROM dossiers_v5 ORDER BY created DESC')
@router.post('/dossiers/{id}/documents/{doc}')
def link(id:str,doc:str,u=Depends(identity)):
    require(u,'admin','clerk','leader');document(u,doc)
    if not query('SELECT id FROM dossiers_v5 WHERE id=:id',id=id):raise HTTPException(404)
    with engine.begin() as c:
        c.execute(text('INSERT INTO dossier_docs_v5 VALUES (:id,:d) ON CONFLICT DO NOTHING'),dict(id=id,d=doc));audit(c,u['id'],'dossier.link',id)
    return {'ok':True}
@router.get('/dossiers/{id}/documents')
def contents(id:str,u=Depends(identity)):
    require(u,'admin','clerk','leader'); return query('SELECT d.* FROM documents d JOIN dossier_docs_v5 l ON d.id=l.document_id WHERE l.dossier_id=:id',id=id)
class Note(BaseModel): note:str=Field(min_length=1,max_length=4000)
@router.post('/documents/{id}/notes')
def note(id:str,v:Note,u=Depends(identity)):
    require(u,'admin','leader');document(u,id)
    with engine.begin() as c:
        c.execute(text('INSERT INTO notes_v5 VALUES (:id,:d,:u,:n,:t)'),dict(id=uid(),d=id,u=u['id'],n=v.note,t=now()));audit(c,u['id'],'note.add',id)
    return {'ok':True}
@router.get('/documents/{id}/notes')
def notes(id:str,u=Depends(identity)):
    document(u,id);return query('SELECT * FROM notes_v5 WHERE document_id=:id ORDER BY created',id=id)
@router.post('/departments')
def department(v:Title,u=Depends(identity)):
    require(u,'admin'); id=uid()
    with engine.begin() as c:
        c.execute(text('INSERT INTO departments_v5 VALUES (:id,:n) ON CONFLICT(name) DO NOTHING'),dict(id=id,n=v.title));audit(c,u['id'],'department.create',v.title)
    return query('SELECT * FROM departments_v5 WHERE name=:n',n=v.title)[0]
@router.get('/departments')
def departments(u=Depends(identity)):
    return query('SELECT * FROM departments_v5 ORDER BY name')
class Profile(BaseModel): position:str=Field(min_length=1,max_length=200); department_id:str
@router.put('/profiles/{id}')
def profile(id:str,v:Profile,u=Depends(identity)):
    require(u,'admin')
    if not query('SELECT id FROM users WHERE id=:id',id=id) or not query('SELECT id FROM departments_v5 WHERE id=:id',id=v.department_id):raise HTTPException(404)
    with engine.begin() as c:
        c.execute(text('INSERT INTO profiles_v5 VALUES (:id,:p,:d) ON CONFLICT(user_id) DO UPDATE SET position=excluded.position,department_id=excluded.department_id'),dict(id=id,p=v.position,d=v.department_id));audit(c,u['id'],'profile.update',id)
    return {'ok':True}
class Target(BaseModel): position:str; target:int=Field(ge=0,le=100)
@router.put('/kpi')
def target(v:Target,u=Depends(identity)):
    require(u,'admin')
    with engine.begin() as c:
        c.execute(text('INSERT INTO kpi_targets_v5 VALUES (:p,:t) ON CONFLICT(position) DO UPDATE SET target=excluded.target'),dict(p=v.position,t=v.target));audit(c,u['id'],'kpi.target',v.position)
    return {'ok':True}
@router.get('/report')
def report(start:date|None=None,end:date|None=None,u=Depends(identity)):
    if start and end and start>end:raise HTTPException(400)
    ds=[d for d in listing('',u) if (not start or d['created'][:10]>=str(start)) and (not end or d['created'][:10]<=str(end))]
    groups={}
    for d in ds:
        key=d['assignee'] or 'unassigned'
        g=groups.setdefault(key,{'total':0,'completed':0,'measured':0,'ontime':0})
        g['total']+=1
        if d['completed']:
            g['completed']+=1
            if d['due']:
                g['measured']+=1;g['ontime']+=int(d['completed'][:10]<=d['due'])
    profiles={p['user_id']:p for p in query('SELECT * FROM profiles_v5')}
    targets={t['position']:t['target'] for t in query('SELECT * FROM kpi_targets_v5')}
    for k,g in groups.items():
        p=profiles.get(k,{});g['position']=p.get('position');g['target']=targets.get(g['position']);g['kpi']=round(100*g['ontime']/g['measured'],2) if g['measured'] else None
    return dict(total=len(ds),by_kind=dict(Counter(d['kind'] for d in ds)),by_status=dict(Counter(d['status'] for d in ds)),by_month=dict(Counter(d['created'][:7] for d in ds)),by_assignee=groups)
@router.get('/search')
def search(q:str,u=Depends(identity)):
    terms=q.lower().split()[:10]
    if not terms:return []
    ds=listing('',u)
    ranked=[]
    for d in ds:
        s=' '.join(str(d.get(k) or '') for k in ('number','subject','agency','body')).lower()
        score=sum(s.count(t) for t in terms)
        if score:ranked.append((score,d))
    return [d for _,d in sorted(ranked,key=lambda x:x[0],reverse=True)[:100]]
@router.post('/attachments/{id}/ocr')
def ocr(id:str,u=Depends(identity)):
    a=attachment(id,u)
    if a['mime']!='application/pdf':raise HTTPException(415)
    if os.getenv('ENABLE_LOCAL_OCR')!='yes':raise HTTPException(503,'OCR chưa bật')
    try:
        with tempfile.TemporaryDirectory() as p:
            src=Path(p)/'file.pdf';src.write_bytes(bytes(a['data']))
            prefix=Path(p)/'page'
            subprocess.run(['pdftoppm','-f','1','-l','3','-r','150','-png',str(src),str(prefix)],check=True,timeout=30,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            output=[]
            for page in sorted(Path(p).glob('page-*.png')):
                output.append(subprocess.check_output(['tesseract',str(page),'stdout','-l','vie+eng'],timeout=30,stderr=subprocess.DEVNULL).decode())
            return {'text':'\n'.join(output)[:30000],'max_pages':3}
    except (OSError,subprocess.SubprocessError):raise HTTPException(422,'OCR không thành công')
