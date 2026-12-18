import os,time,secrets,threading
from flask import Flask,request,jsonify,send_from_directory
app=Flask(__name__,static_folder='public'); lock=threading.RLock()
raw=[('Where did the modern Christmas tree tradition develop?','France|Germany|Canada|Spain',1),('Which reindeer has a red nose?','Dasher|Comet|Rudolph|Cupid',2),('What date is Boxing Day?','24 Dec|25 Dec|26 Dec|31 Dec',2),('What plant is associated with a Christmas kiss?','Ivy|Mistletoe|Rose|Fern',1),('What colour are holly berries usually?','Blue|Red|Purple|White',1),('How many days are in the traditional Twelve Days of Christmas?','10|11|12|13',2),('Which film features Kevin McCallister?','Elf|Home Alone|Frozen|The Grinch',1),('Who is Buddy in a Christmas comedy?','An elf|A snowman|A reindeer|A toy',0),('Which character lives near Whoville?','Scrooge|Grinch|Olaf|Rudolph',1),('Which film features a magical train to the North Pole?','Frozen|Polar Express|Elf|Klaus',1),('Who is visited by Christmas ghosts?','Scrooge|Buddy|Kevin|Santa',0),('Which animated film features a snowman named Olaf?','Klaus|Frozen|Shrek|Moana',1),('Which song features a one-horse open sleigh?','Silent Night|Jingle Bells|White Christmas|Joy to the World',1),('Which song is about a red-nosed reindeer?','Let It Snow|Rudolph the Red-Nosed Reindeer|Deck the Halls|Silver Bells',1),('Which song title mentions a snowman named Frosty?','Frosty the Snowman|Silent Night|Blue Christmas|Noel',0),('Which singer released All I Want for Christmas Is You in 1994?','Adele|Mariah Carey|Taylor Swift|Cher',1),('Which duo originally released Last Christmas?','ABBA|Wham!|Queen|Daft Punk',1),('Which carol title describes a quiet evening?','Jingle Bells|Silent Night|Deck the Halls|Joy to the World',1),('🎅 🛷 🦌','Santa’s sleigh|Snowball fight|Christmas dinner|Ice skating',0),('🏠 👦 🎄','Elf|Home Alone|Frozen|Klaus',1),('⛄ 🎩 🥕','Gingerbread man|Snowman|Santa|Nutcracker',1),('🍪 🥛 🎅','Christmas pudding|Treats for Santa|Carolling|Gift wrapping',1),('🔔 🔔 🎶','Silent Night|Jingle Bells|White Christmas|Last Christmas',1),('🦌 🔴 👃','Dasher|Rudolph|Comet|Cupid',1),('What is a traditional candy cane shape?','Circle|Hook|Triangle|Square',1),('What is traditionally hung by the fireplace?','Stockings|Shoes|Hats|Scarves',0),('Which season is Christmas in Singapore?','Winter|Summer|Tropical year-round|Autumn',2),('What is the name of Santa’s home in popular folklore?','South Pole|North Pole|Equator|Moon',1),('Which spice is common in gingerbread?','Ginger|Cumin|Basil|Dill',0),('What date is Christmas Eve?','23 Dec|24 Dec|25 Dec|26 Dec',1)]
rounds=['Christmas Trivia','Christmas Movies','Christmas Songs','Emoji Challenge','Lightning Round']; players={}; game={'phase':'lobby','i':-1,'start':0,'end':0,'pin':str(secrets.randbelow(900000)+100000)}; password=os.environ.get('HOST_PASSWORD') or secrets.token_urlsafe(12)
print('Host password:',password,flush=True)
def board(): return sorted([{'name':p['name'],'score':p['score'],'correct':p['correct']} for p in players.values()],key=lambda p:(-p['score'],-p['correct'],p['name']))
def tick():
 if game['phase']=='question' and time.time()>=game['end']: game['phase']='reveal'
@app.get('/')
def index(): return send_from_directory('public','index.html')
@app.get('/state')
def state():
 with lock:
  tick(); i=game['i']; p=players.get(request.args.get('token')); host=request.headers.get('X-Host')==password; d={'phase':game['phase'],'i':i,'count':len(players),'remaining':max(0,game['end']-time.time()),'board':board(),'pin':game['pin'] if host else None,'answered':sum(i in x['answers'] for x in players.values()),'me':None if not p else {'name':p['name'],'score':p['score'],'answer':p['answers'].get(i)}}
  if i>=0:
   q,a,c=raw[i]; d.update(q=q,options=a.split('|'),round=rounds[i//6],correct=c if game['phase'] in ('reveal','finished') else None)
  return jsonify(d)
@app.post('/join')
def join():
 d=request.get_json(); name=str(d.get('name','')).strip()[:24]
 with lock:
  if game['phase']!='lobby' or len(players)>=50 or str(d.get('pin'))!=game['pin'] or not name or any(p['name'].casefold()==name.casefold() for p in players.values()): return jsonify(error='Cannot join: check PIN, unique name, lobby and capacity.'),400
  t=secrets.token_urlsafe(24); players[t]={'name':name,'score':0,'correct':0,'answers':{}}; return jsonify(token=t)
@app.post('/answer')
def answer():
 d=request.get_json()
 with lock:
  tick(); p=players.get(d.get('token')); i=game['i']; a=d.get('answer')
  if not p or game['phase']!='question' or d.get('i')!=i or i in p['answers'] or type(a)!=int or not 0<=a<4:return jsonify(error='Answer closed or already submitted.'),400
  p['answers'][i]=a
  if a==raw[i][2]:p['correct']+=1;p['score']+=(1000+int(500*max(0,game['end']-time.time())/(game['end']-game['start'])))*(2 if i>=24 else 1)
  return jsonify(ok=True)
@app.post('/host')
def host():
 if request.headers.get('X-Host')!=password:return jsonify(error='Invalid host password'),403
 with lock:
  tick(); action=request.get_json().get('action')
  if action=='reset':players.clear();game.update(phase='lobby',i=-1,start=0,end=0,pin=str(secrets.randbelow(900000)+100000))
  elif action=='reveal' and game['phase']=='question':game['phase']='reveal'
  elif action=='next' and game['phase'] in ('lobby','reveal'):
   if game['i']==29:game['phase']='finished'
   else:
    game['i']+=1;game['phase']='question';game['start']=time.time();game['end']=game['start']+(10 if game['i']>=24 else 20)
  else:return jsonify(error='Action not available'),400
  return jsonify(ok=True)
