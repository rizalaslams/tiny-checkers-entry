# 4KB checkers engine: negamax alpha-beta, iterative deepening, fixed node
# budget, quiescence on captures. No clock, no randomness.
import json,os,sys,urllib.request

E=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")
F="abcdefgh"
Q=range(32)
PC={"b":1,"B":2,"w":3,"W":4}
BUD=20000
NN=HIT=0

def post(p,d):
 q=urllib.request.Request(E+p,json.dumps(d).encode(),{"content-type":"application/json"})
 return json.load(urllib.request.urlopen(q))

# 32 dark squares rank by rank from Black's side (a1 c1 e1 g1 b2 d2 f2 h2...),
# pieces 1/2 black man/king, 3/4 white man/king. NB[s]=(neighbour,jump
# midpoint,landing) per diagonal, black's forward pair first, -1 where off
# board; bounds checked here. MID[32*a+c]: midpoint jumped in a->c.
NB=[];MID={}
for s in Q:
 r=s>>2;c=2*(s&3)+r%2;row=[]
 for dr,dc in(1,-1),(1,1),(-1,-1),(-1,1):
  nr=r+dr;nc=c+dc;m=t=-1
  if 0<=nr<8 and 0<=nc<8:
   m=4*nr+nc//2;fr=nr+dr;fc=nc+dc
   if 0<=fr<8 and 0<=fc<8:t=4*fr+fc//2
  row.append((m,m if t>=0 else-1,t))
  if t>=0:MID[32*s+t]=m
 NB.append(tuple(row))

def caps(b,side,s,path,out):
 # Jump chains from s: maximal only (must go on; crowning ends the chain).
 p=b[s];lo=3-2*side;f=0
 for n,j,t in NB[s][:2] if p==1 else NB[s][2:] if p==3 else NB[s]:
  if t>=0 and lo<=b[j]<=lo+1 and b[t]==0:
   mp=b[j];b[s]=0;b[j]=0
   np=2 if p==1 and t>27 else 4 if p==3 and t<4 else p
   b[t]=np;path.append(t);f=1
   if np==p and caps(b,side,t,path,out):pass
   else:out.append(path[:])
   path.pop();b[t]=0;b[j]=mp;b[s]=p
 return f

def gen(b,side,cq):
 # Legal moves: captures compulsory, longest chains first; cq=1 caps only.
 out=[]
 for s in Q:
  p=b[s]
  if p and(p>2)==side:caps(b,side,s,[s],out)
 if out or cq:
  out.sort(key=len,reverse=True)
  return out
 q=[]
 for s in Q:
  p=b[s]
  if p and(p>2)==side:
   for n,j,t in NB[s][:2] if p==1 else NB[s][2:] if p==3 else NB[s]:
    if n>=0 and b[n]==0:q.append([s,n])
 return q

def do(b,m,side):
 u=[b[m[0]]]
 for k in range(len(m)-1):
  j=MID.get(32*m[k]+m[k+1],-1)
  if j>=0:u.append(b[j]);b[j]=0
  else:u.append(0)
 p=u[0];b[m[0]]=0;e=m[-1]
 if p==1 and e>27:p=2
 elif p==3 and e<4:p=4
 b[e]=p
 return u

def un(b,m,u):
 b[m[0]]=u[0];b[m[-1]]=0
 for k in range(len(m)-1):
  j=MID.get(32*m[k]+m[k+1],-1)
  if j>=0:b[j]=u[k+1]

def ev(b,side):
 # Material (man 100, king 160) + advancement, from the side to move.
 v=0
 for i in Q:
  p=b[i]
  if p==1:v+=100+(i>>2)
  elif p==2:v+=163
  elif p==3:v-=107-(i>>2)
  elif p==4:v-=163
 return v if side==0 else-v

def nx(b,side,d,a,bt,cq=0,qd=4):
 # Negamax (cq=0) and quiescence (cq=1, capture chains only) in one body.
 global NN,HIT
 NN+=1
 if NN>=BUD:HIT=1
 ms=gen(b,side,cq)
 if cq:
  if not ms or qd<1:return ev(b,side)
 elif not ms:return-100000
 elif d<1 or HIT:return nx(b,side,0,a,bt,1)
 best=-100000
 for m in ms:
  u=do(b,m,side)
  if cq:v=-nx(b,1-side,0,-bt,-a,1,qd-1)
  else:v=-nx(b,1-side,d-1,-bt,-a)
  un(b,m,u)
  if v>best:
   best=v
   if v>a:
    a=v
    if a>=bt:break
 return best

def root(b,side):
 # Iterative deepening 2,4,6...; node counter reset per move; a depth cut
 # short by the budget is discarded for the last completed one.
 global NN,HIT
 NN=0
 ms=gen(b,side,0)
 if len(ms)==1:return ms[0]
 best=ms[0];d=2
 while d<17:
  HIT=0;sc=-100000;cur=best
  for m in ms:
   u=do(b,m,side)
   v=-nx(b,1-side,d-1,-100000,-sc)
   un(b,m,u)
   if v>sc:sc=v;cur=m
   if HIT:break
  if HIT:break
  best=cur;d+=2
 return best

def sq(i):
 return F[2*(i&3)+(i>>2)%2]+str((i>>2)+1)

g=post("/game",{})
while g["status"]!="done":
 while g["status"]=="your_move":
  bd=[PC.get(c,0) for c in g["position"].split()[0]]
  h=g["legal_moves"][0]
  side=bd[4*(int(h[1])-1)+F.index(h[0])//2]>2
  mv="".join(sq(i) for i in root(bd,side))
  if mv not in g["legal_moves"]:mv=max(g["legal_moves"],key=len)
  g=post("/move",{"game":g["game"],"move":mv})
 print(f"game {g['game']}: {g['outcome']} by {g['reason']}",file=sys.stderr)
 g=post("/game",{})
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost",file=sys.stderr)
