import os, requests, base64
from email.message import EmailMessage
from datetime import date,timedelta

def send_notification(doc,recipient,email=True,calendar=False):
    keys=['GOOGLE_CLIENT_ID','GOOGLE_CLIENT_SECRET','GOOGLE_REFRESH_TOKEN']
    if not all(os.getenv(k) for k in keys): raise ValueError('Google OAuth missing')
    if calendar and not doc['due']: raise ValueError('Missing due date')
    r=requests.post('https://oauth2.googleapis.com/token',data=dict(client_id=os.environ[keys[0]],client_secret=os.environ[keys[1]],refresh_token=os.environ[keys[2]],grant_type='refresh_token'),timeout=20); r.raise_for_status(); headers={'Authorization':'Bearer '+r.json()['access_token']}; out={}
    if email:
        m=EmailMessage(); m['To']=recipient;m['Subject']='Thông báo nhiệm vụ: '+doc['number'];m.set_content('Có nhiệm vụ mới trong DOCUMENT 360. Hạn: '+str(doc['due'] or 'Chưa đặt')+'. Vui lòng đăng nhập hệ thống.')
        r=requests.post('https://gmail.googleapis.com/gmail/v1/users/me/messages/send',headers=headers,json={'raw':base64.urlsafe_b64encode(m.as_bytes()).decode()},timeout=20);r.raise_for_status();out['gmail']=r.json()['id']
    if calendar:
        due=date.fromisoformat(doc['due']); r=requests.post('https://www.googleapis.com/calendar/v3/calendars/primary/events',params={'sendUpdates':'all'},headers=headers,json={'summary':'Hạn xử lý '+doc['number'],'start':{'date':str(due)},'end':{'date':str(due+timedelta(days=1))},'attendees':[{'email':recipient}]},timeout=20);r.raise_for_status();out['calendar']=r.json()['id']
    return out
