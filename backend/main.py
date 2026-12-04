import os, json, asyncio, threading, uuid
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel, Field
from risk import assess
import psycopg
from psycopg.types.json import Jsonb
import paho.mqtt.client as mqtt

DB=os.environ['DATABASE_URL']
lock=threading.RLock()
def now(): return datetime.now(timezone.utc).isoformat()
class Telemetry(BaseModel):
    temp:float=Field(ge=-50,le=80); humidity:float=Field(ge=0,le=100)
    heart:float=Field(ge=0,le=250); water:float=Field(ge=0,le=100); battery:float=Field(ge=0,le=100)
    fatigue:float=Field(ge=0,le=100); inactivity:float=Field(ge=0,le=1440)
    lat:float=Field(ge=-90,le=90); lon:float=Field(ge=-180,le=180)
    hazard:bool=False; connected:bool=True; scenario:str='normal'; robot:str='ready'; wind:float=Field(default=12,ge=0,le=200)
class Command(BaseModel):
    scenario:str='normal'; overrides:dict[str,float|bool|str]=Field(default_factory=dict)
class Action(BaseModel):
    id:str=Field(default_factory=lambda:str(uuid.uuid4())); kind:str; value:str=''; timestamp:str=Field(default_factory=now)
base=dict(temp=32,humidity=18,heart=78,water=85,battery=95,fatigue=15,inactivity=0,lat=-24.728,lon=15.368,hazard=False,connected=True,scenario='normal',robot='ready',wind=12)
state={'telemetry':base,'risk':assess(base),'updated':None,'incidents':[],'tasks':{},'history':[],'message':'','broker':False,'scenario':'normal'}
def db(sql,args=(),fetch=False):
    with psycopg.connect(DB) as c:
        with c.cursor() as cur:
            cur.execute(sql,args)
            return cur.fetchall() if fetch else None

def incident(key,reason,severity):
    if any(i['key']==key and i['status']!='resolved' for i in state['incidents']): return
    state['incidents'].insert(0,dict(id=str(uuid.uuid4()),key=key,reason=reason,severity=severity,status='open',timestamp=now()))
def persist():
    db('INSERT INTO snapshots(id, data) VALUES (1,%s) ON CONFLICT(id) DO UPDATE SET data=excluded.data',(Jsonb(state),))
def on_connect(client, userdata, flags, reason_code, properties):
    client.subscribe('sentinel/telemetry'); state['broker']=True

def on_disconnect(client, userdata, flags, reason_code, properties): state['broker']=False

def on_message(client, userdata, msg):
    try:
        d=Telemetry.model_validate_json(msg.payload).model_dump()
        with lock:
            state['scenario']=d['scenario']
            if not d['connected']:
                state['telemetry']={**state['telemetry'],'connected':False}
                incident('disconnect','Explorer communication lost','warning')
            else:
                state['telemetry']=d; state['updated']=now(); state['risk']=assess(d)
                state['history']=(state['history']+[{'time':state['updated'],'temp':d['temp'],'heart':d['heart'],'water':d['water'],'lat':d['lat'],'lon':d['lon']}])[-90:]
                for reason in state['risk']['reasons']: incident(reason,reason,state['risk']['level'])
                db('INSERT INTO telemetry(data) VALUES (%s)',(Jsonb(d),))
            persist()
    except Exception as exc: print('Telemetry rejected:',exc,flush=True)
client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect=on_connect; client.on_disconnect=on_disconnect; client.on_message=on_message
@asynccontextmanager
async def lifespan(app):
    db('CREATE TABLE IF NOT EXISTS snapshots(id int primary key, data jsonb); CREATE TABLE IF NOT EXISTS telemetry(id bigserial primary key, created timestamptz default now(), data jsonb); CREATE TABLE IF NOT EXISTS actions(id text primary key, data jsonb)')
    rows=db('SELECT data FROM snapshots WHERE id=1',fetch=True)
    if rows: state.update(rows[0][0]); state['broker']=False
    client.connect_async(os.getenv('MQTT_HOST','mqtt'),1883,30); client.loop_start()
    yield
    client.disconnect(); client.loop_stop()
app=FastAPI(title='Explorer Sentinel',lifespan=lifespan)
@app.get('/api/state')
def snapshot():
    with lock: return json.loads(json.dumps(state))
@app.get('/api/health')
def health(): return {'status':'ok','mqtt':state['broker']}
@app.post('/api/scenario')
def scenario(cmd:Command):
    if cmd.scenario not in ['normal','heat','water','inactive','equipment','hazard','blackout','compound','manual']: raise HTTPException(400,'Unknown scenario')
    if not state['broker']: raise HTTPException(503,'MQTT not connected')
    try: Telemetry.model_validate({**base,**cmd.overrides})
    except Exception: raise HTTPException(422,'Invalid override')
    client.publish('sentinel/control',cmd.model_dump_json(),qos=1)
    return {'accepted':True}
@app.post('/api/action')
def action(a:Action):
    with lock:
        if db('SELECT id FROM actions WHERE id=%s',(a.id,),True): return {'ok':True,'duplicate':True}
        if a.kind=='sos': incident('sos:'+a.id,'Manual SOS from explorer','critical')
        elif a.kind=='task': state['tasks'][a.value]=not state['tasks'].get(a.value,False)
        elif a.kind=='checkin': state['message']='Explorer confirmed responsiveness at '+now()
        elif a.kind=='message': state['message']=a.value[:500]
        elif a.kind in ['ack','resolve']:
            item=next((i for i in state['incidents'] if i['id']==a.value),None)
            if not item: raise HTTPException(404,'Incident missing')
            item['status']='acknowledged' if a.kind=='ack' else 'resolved'
        else: raise HTTPException(400,'Unknown action')
        db('INSERT INTO actions(id,data) VALUES (%s,%s)',(a.id,Jsonb(a.model_dump())))
        persist(); return {'ok':True}
@app.websocket('/ws')
async def ws(socket:WebSocket):
    await socket.accept()
    try:
        while True:
            await socket.send_json(snapshot()); await asyncio.sleep(1)
    except (WebSocketDisconnect,RuntimeError): pass
