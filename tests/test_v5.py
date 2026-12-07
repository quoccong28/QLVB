from fastapi.testclient import TestClient
from app.main import app
def test_v5():
    with TestClient(app) as c:
        r=c.post('/api/login',json={'email':'admin@test.local','password':'test-password-123456'})
        h={'Authorization':'Bearer '+r.json()['token']}
        a=c.post('/api/v5/documents',headers=h,json={'kind':'in','subject':'Văn bản nâng cấp'});assert a.status_code==200,a.text
        b=c.post('/api/v5/documents',headers=h,json={'kind':'in','subject':'Văn bản nâng cấp 2'});assert b.status_code==200,b.text
        assert a.json()['number']!=b.json()['number']
        id=a.json()['id']
        r=c.post(f'/api/v5/documents/{id}/attachments',headers=h,files={'f':('sample.pdf',b'%PDF-1.4\n','application/pdf')});assert r.status_code==200,r.text
        aid=r.json()['id']
        assert c.get('/api/v5/attachments/'+aid).status_code==401
        assert c.get('/api/v5/attachments/'+aid,headers=h).content==b'%PDF-1.4\n'
        assert c.get('/api/v5/report',headers=h).status_code==200
        assert c.get('/api/v5/search?q=nâng',headers=h).json()
        assert c.post(f'/api/v5/documents/{id}/notes',headers=h,json={'note':'Bút phê thử'}).status_code==200
        d=c.post('/api/v5/dossiers',headers=h,json={'title':'Hồ sơ thử'}).json()['id']
        assert c.post(f'/api/v5/dossiers/{d}/documents/{id}',headers=h).status_code==200
        assert c.get(f'/api/v5/dossiers/{d}/documents',headers=h).json()[0]['id']==id
        from app.main import engine
        from app.v5 import migrate
        with engine.begin() as conn: migrate(conn);migrate(conn)
        assert c.get('/api/v5/attachments/'+aid,headers=h).content==b'%PDF-1.4\n'
