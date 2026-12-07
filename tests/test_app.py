import os,tempfile
os.environ.update(APP_SECRET='test-secret-'+'x'*40,ADMIN_EMAIL='admin@test.local',ADMIN_PASSWORD='test-password-123456',DATABASE_URL='sqlite:///'+tempfile.mktemp(suffix='.db'))
from fastapi.testclient import TestClient
from app.main import app

def test_workflow():
    with TestClient(app) as c:
        def auth(email,pw='test-password-123456'):
            r=c.post('/api/login',json={'email':email,'password':pw}); assert r.status_code==200,r.text;return {'Authorization':'Bearer '+r.json()['token']}
        a=auth('admin@test.local'); assert c.get('/api/documents').status_code==401
        def add(email,role):
            r=c.post('/api/users',headers=a,json={'email':email,'password':'test-password-123456','role':role,'department':'A'});assert r.status_code==200,r.text;return r.json()['id']
        staff=add('staff@test.local','staff');add('leader@test.local','leader');add('other@test.local','staff')
        s=auth('staff@test.local'); l=auth('leader@test.local'); o=auth('other@test.local')
        doc={'number':'01','kind':'in','subject':'Văn bản thử','confidential':True,'due':'2030-01-01'}
        assert c.post('/api/documents',headers=s,json=doc).status_code==403
        r=c.post('/api/documents',headers=a,json=doc);assert r.status_code==200,r.text;id=r.json()['id']; path=f'/api/documents/{id}'
        assert c.get(path+'/history',headers=o).status_code==404
        assert c.post(path+'/ai',headers=a).status_code==403
        assert c.post(path+'/transition',headers=a,json={'action':'approve'}).status_code==409
        for h,action in [(l,'assign'),(s,'submit'),(l,'review'),(a,'approve'),(a,'archive')]:
            r=c.post(path+'/transition',headers=h,json={'action':action,'assignee':staff});assert r.status_code==200,r.text
        assert c.get('/api/dashboard',headers=s).json()['kpi_ontime']==100
        assert c.get('/api/documents',headers=o).json()==[]
        assert c.get('/api/export/xlsx',headers=a).content[:2]==b'PK'
        assert c.get('/api/export/pdf',headers=a).content[:4]==b'%PDF'
        assert c.get('/api/audit',headers=s).status_code==403
