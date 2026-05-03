"""
Parkify — Smart Parking System
Install : pip install customtkinter matplotlib reportlab numpy
Run     : python parkify.py   |   Login: admin / admin123
"""
import customtkinter as ctk
import sqlite3, tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
import matplotlib; matplotlib.use("TkAgg")
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors as RC
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.units import inch

# ═══════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════
TOTAL_SLOTS   = 20
RATE_PER_HOUR = [40]   # mutable

# ── Neon Midnight palette ──────────────────────────────
C = dict(
    bg      = "#07080F",   # near-black navy
    panel   = "#0D0F1A",   # deep navy panel
    card    = "#111827",   # card surface
    card2   = "#151E2E",   # alt card
    border  = "#1E2D40",   # subtle border
    accent  = "#00FFB2",   # neon mint  ← PRIMARY
    accent2 = "#FF3CAC",   # hot pink   ← SECONDARY
    accent3 = "#FFAA00",   # golden     ← TERTIARY
    blue    = "#4CC9F0",   # sky blue
    purple  = "#7B2FBE",   # deep purple
    green   = "#00FFB2",   # same as accent
    red     = "#FF4D6D",
    yellow  = "#FFAA00",
    orange  = "#FF6B35",
    pink    = "#FF3CAC",
    teal    = "#00B4D8",
    text    = "#E8F4FF",
    dim     = "#3D5A80",
    ev      = "#4CC9F0",
    hc      = "#FFAA00",
)
RAMP=["#00FFB2","#FF3CAC","#4CC9F0","#FFAA00","#7B2FBE","#FF6B35","#FF4D6D","#00B4D8"]
SLOT_META={i:("hc" if i<=2 else ("ev" if i<=4 else "regular")) for i in range(1,TOTAL_SLOTS+1)}

# ═══════════════════════════════════════════════════════
#  DATABASE
# ═══════════════════════════════════════════════════════
con=sqlite3.connect("parkify.db"); cur=con.cursor()
cur.executescript("""
CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,password TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parking(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot INTEGER NOT NULL,vehicle TEXT,owner TEXT,phone TEXT,
    time_in TEXT,time_out TEXT,amount REAL);
CREATE TABLE IF NOT EXISTS notifications(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    msg TEXT,kind TEXT,ts TEXT,seen INTEGER DEFAULT 0);
""")
cur.execute("INSERT OR IGNORE INTO users VALUES('admin','admin123')")
con.commit()

def db(q,p=()):   cur.execute(q,p); con.commit()
def one(q,p=()):  return cur.execute(q,p).fetchone()
def many(q,p=()): return cur.execute(q,p).fetchall()

def add_notif(msg,kind="info"):
    db("INSERT INTO notifications(msg,kind,ts)VALUES(?,?,?)",(msg,kind,now_s()))

# ═══════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════
def now_s(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def pretty(s):
    if not s: return "—"
    try:    return datetime.strptime(s,"%Y-%m-%d %H:%M:%S").strftime("%d %b  %H:%M")
    except: return s

def calc_bill(t):
    sec=max(0,(datetime.now()-datetime.strptime(t,"%Y-%m-%d %H:%M:%S")).total_seconds())
    hrs=max(1,int(sec//3600)+(1 if sec%3600>0 else 0))
    return hrs,round(hrs*RATE_PER_HOUR[0],2)

def ease(t):     return t*t*(3-2*t)
def ease_out(t): return 1-(1-t)**3
def lerp(a,b,t): return a+(b-a)*t

def hex2rgb(h):
    h=h.lstrip("#")
    return int(h[0:2],16)/255,int(h[2:4],16)/255,int(h[4:6],16)/255

def lerp_hex(c1,c2,t):
    r1,g1,b1=hex2rgb(c1); r2,g2,b2=hex2rgb(c2)
    return "#{:02x}{:02x}{:02x}".format(
        int(lerp(r1,r2,t)*255),int(lerp(g1,g2,t)*255),int(lerp(b1,b2,t)*255))

def unread_count():
    r=one("SELECT COUNT(*) FROM notifications WHERE seen=0"); return r[0] if r else 0

# ═══════════════════════════════════════════════════════
#  APP ROOT
# ═══════════════════════════════════════════════════════
ctk.set_appearance_mode("dark"); ctk.set_default_color_theme("blue")
root=ctk.CTk(); root.title("Parkify"); root.geometry("1280x760")
root.minsize(1024,640); root.configure(fg_color=C["bg"])

# ═══════════════════════════════════════════════════════
#  ANIMATION ENGINE  — 60 fps via after()
# ═══════════════════════════════════════════════════════
def tween(ms,fn,done=None,delay=0,efn=None):
    steps=max(1,ms//16); c=[0]
    ef=efn or ease
    def tick():
        c[0]+=1; t=ef(min(1.0,c[0]/steps)); fn(t)
        if c[0]<steps: root.after(16,tick)
        elif done:     done()
    root.after(max(0,delay),tick)

def fade_in(w,ms=180):
    ov=ctk.CTkFrame(w,fg_color=C["bg"],corner_radius=0)
    ov.place(relx=0,rely=0,relwidth=1,relheight=1)
    tween(ms,lambda t:ov.place_configure(relwidth=max(0,1-t)),
          done=lambda:ov.destroy() if ov.winfo_exists() else None)

def slide_up(w,ms=220,offset=40):
    """Animate widget sliding up into place."""
    # store original y via pack info isn't reliable; use place trick on outer
    pass   # handled per-widget where needed

def count_up(lbl,target,ms=700,pre="",suf=""):
    tween(ms,lambda t:lbl.configure(text=f"{pre}{int(target*t)}{suf}"),
          done=lambda:lbl.configure(text=f"{pre}{int(target)}{suf}"))

def pulse(w,c1,c2,cycles=2,ms=360):
    half=ms//2; steps=max(1,half//16); total=[cycles*2*steps]; ctr=[0]; fwd=[True]
    def tick():
        if not total[0]: return
        if not w.winfo_exists(): return
        total[0]-=1; ctr[0]+=1
        t=(ctr[0]%steps)/steps
        if not fwd[0]: t=1-t
        try: w.configure(fg_color=lerp_hex(c1,c2,ease(t)))
        except: return
        if ctr[0]%steps==0: fwd[0]=not fwd[0]
        if total[0]>0: root.after(16,tick)
        else:
            try: w.configure(fg_color=c1)
            except: pass
    tick()

# ═══════════════════════════════════════════════════════
#  WIDGET FACTORIES
# ═══════════════════════════════════════════════════════
def L(p,text,sz=11,bold=False,col=None,**kw):
    return ctk.CTkLabel(p,text=text,
        font=("SF Pro Display" if False else "Helvetica",sz,"bold" if bold else "normal"),
        text_color=col or C["text"],**kw)

def E(p,var=None,ph="",pw=None,w_=None):
    kw={}
    if w_: kw["width"]=w_
    return ctk.CTkEntry(p,textvariable=var,placeholder_text=ph,
        show=pw or "",height=44,corner_radius=12,
        fg_color=C["card2"],border_color=C["border"],border_width=1,
        text_color=C["text"],font=("Helvetica",12),**kw)

def Btn(p,text,cmd,bg=None,fg=None,w=None,h=44,hover=None,**kw):
    _bg=bg or C["accent"]
    _fg=fg or ("#07080F" if _bg==C["accent"] else "#fff")
    _hov=hover or lerp_hex(_bg,"#ffffff",0.15)
    k2=dict(text=text,command=cmd,height=h,corner_radius=12,
            fg_color=_bg,hover_color=_hov,text_color=_fg,
            font=("Helvetica",12,"bold"))
    if w: k2["width"]=w
    return ctk.CTkButton(p,**k2,**kw)

def Card(p,color=None,radius=16,**kw):
    return ctk.CTkFrame(p,fg_color=color or C["card"],corner_radius=radius,**kw)

def GlowCard(p,glow_color=None,**kw):
    """Card with colored border glow."""
    return ctk.CTkFrame(p,fg_color=C["card"],corner_radius=16,
                        border_width=1,border_color=glow_color or C["border"],**kw)

def HR(p,padx=20,pady=8):
    ctk.CTkFrame(p,fg_color=C["border"],height=1).pack(fill="x",padx=padx,pady=pady)

def Badge(p,text,color):
    f=ctk.CTkFrame(p,fg_color=color,corner_radius=10,height=22)
    f.pack_propagate(False)
    L(f,text,9,bold=True,col="#07080F").pack(expand=True,padx=8)
    return f

# ═══════════════════════════════════════════════════════
#  TREEVIEW
# ═══════════════════════════════════════════════════════
_tvinit=[False]
def Tree(parent,cols,widths,rows):
    if not _tvinit[0]:
        s=ttk.Style(); s.theme_use("clam")
        s.configure("P.Treeview",background=C["card"],foreground=C["text"],
            fieldbackground=C["card"],borderwidth=0,rowheight=32,font=("Helvetica",11))
        s.configure("P.Treeview.Heading",background=C["panel"],foreground=C["dim"],
            borderwidth=0,font=("Helvetica",10,"bold"))
        s.map("P.Treeview",background=[("selected",C["accent"])],
              foreground=[("selected","#07080F")])
        _tvinit[0]=True
    outer=tk.Frame(parent,bg=C["card"])
    outer.pack(fill="both",expand=True,padx=4,pady=4)
    sb=ttk.Scrollbar(outer,orient="vertical")
    tv=ttk.Treeview(outer,columns=cols,show="headings",yscrollcommand=sb.set,style="P.Treeview")
    sb.configure(command=tv.yview)
    for c,w in zip(cols,widths):
        tv.heading(c,text=c); tv.column(c,width=w,minwidth=w,anchor="w")
    for r in rows: tv.insert("","end",values=r)
    sb.pack(side="right",fill="y"); tv.pack(side="left",fill="both",expand=True)
    return tv

# ═══════════════════════════════════════════════════════
#  ANIMATED TOAST
# ═══════════════════════════════════════════════════════
_toast_y_offset=[0]
def toast(msg,kind="info"):
    clr={"info":C["blue"],"ok":C["accent"],"err":C["red"],"warn":C["yellow"]}.get(kind,C["blue"])
    icon={"info":"●","ok":"✓","err":"✕","warn":"▲"}.get(kind,"●")
    tw,th=380,60
    sw=root.winfo_screenwidth(); sh=root.winfo_screenheight()
    _toast_y_offset[0]=(_toast_y_offset[0]+66)%200
    ey=sh-th-70-_toast_y_offset[0]

    w=ctk.CTkToplevel(root)
    w.overrideredirect(True); w.attributes("-topmost",True)
    w.configure(fg_color=C["card2"])
    w.geometry(f"{tw}x{th}+{sw}+{ey}")
    # border flash
    ctk.CTkFrame(w,fg_color=clr,width=5,corner_radius=0).pack(side="left",fill="y")
    ib=ctk.CTkFrame(w,fg_color=clr,width=32,height=32,corner_radius=16)
    ib.pack(side="left",padx=(10,6),pady=14); ib.pack_propagate(False)
    L(ib,icon,12,bold=True,col="#07080F").pack(expand=True)
    L(w,msg,11,col=C["text"]).pack(side="left",padx=6,pady=10)

    ex=sw-tw-20
    tween(200,lambda t:w.geometry(f"{tw}x{th}+{int(sw+(ex-sw)*t)}+{ey}")
          if w.winfo_exists() else None)
    def out():
        tween(200,lambda t:w.geometry(f"{tw}x{th}+{int(ex+(sw-ex)*t)}+{ey}")
              if w.winfo_exists() else None,
              done=lambda:w.destroy() if w.winfo_exists() else None)
    root.after(2800,out)

# ═══════════════════════════════════════════════════════
#  DIALOG — fixed size, no clip bug
# ═══════════════════════════════════════════════════════
class Dlg(ctk.CTkToplevel):
    def __init__(self,title,w=460,h=420):
        super().__init__(root)
        self.title(title); self.resizable(False,False)
        self.configure(fg_color=C["panel"])
        self.grab_set(); self.lift(); self.focus_force()
        px=root.winfo_rootx()+root.winfo_width()//2-w//2
        py=root.winfo_rooty()+root.winfo_height()//2-h//2
        self.geometry(f"{w}x{h}+{px}+{py}")
        # neon header
        hdr=ctk.CTkFrame(self,fg_color=C["accent"],height=58,corner_radius=0)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        dot=ctk.CTkFrame(hdr,fg_color=C["bg"],width=32,height=32,corner_radius=16)
        dot.pack(side="left",padx=(18,10),pady=13); dot.pack_propagate(False)
        L(dot,"P",13,bold=True,col=C["accent"]).pack(expand=True)
        L(hdr,title,14,bold=True,col="#07080F").pack(side="left",pady=18)
        self.body=ctk.CTkFrame(self,fg_color="transparent")
        self.body.pack(fill="both",expand=True,padx=22,pady=14)

# ═══════════════════════════════════════════════════════
#  SPLASH — animated neon
# ═══════════════════════════════════════════════════════
def show_splash():
    s=ctk.CTkToplevel(root); s.overrideredirect(True); s.attributes("-topmost",True)
    s.configure(fg_color=C["bg"])
    sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
    W,H=460,280; s.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")

    # icon
    il=L(s,"🅿",76,bold=True,col=C["accent"]); il.pack(pady=(30,2))
    L(s,"Parkify",28,bold=True).pack()
    L(s,"Smart Parking Management System",10,col=C["dim"]).pack(pady=4)

    bar=ctk.CTkProgressBar(s,width=320,fg_color=C["card"],
        progress_color=C["accent"],corner_radius=6,height=8)
    bar.set(0); bar.pack(pady=16)
    pct=L(s,"Loading…",9,col=C["dim"]); pct.pack()

    cyc=[C["accent"],C["pink"],C["blue"],C["yellow"],C["accent"]]; ci=[0]
    def pulse_icon():
        if not s.winfo_exists(): return
        ci[0]=(ci[0]+1)%len(cyc)
        il.configure(text_color=cyc[ci[0]])
        root.after(220,pulse_icon)
    pulse_icon()

    def tick(v=0.0):
        if not s.winfo_exists(): return
        if v>1.0: s.destroy(); return
        bar.set(v); pct.configure(text=f"{int(v*100)}%")
        s.after(12,tick,round(v+0.025,3))
    s.after(50,tick)

root.after(80,show_splash)

# ═══════════════════════════════════════════════════════
#  PAGE ROUTER  — clean destroy prevents ghost frames
# ═══════════════════════════════════════════════════════
_cur=[None]; _ca=[None]; _anims=[]
_rate_lbl=[None]   # sidebar rate label ref

def stop_anims():
    for a in _anims:
        try: a.event_source.stop()
        except: pass
    _anims.clear()

def go(fn):
    stop_anims()
    if _cur[0]:
        try:
            if _cur[0].winfo_exists(): _cur[0].destroy()
        except: pass
    _cur[0]=None
    pg=ctk.CTkFrame(_ca[0],fg_color="transparent")
    pg.pack(fill="both",expand=True)
    _cur[0]=pg; fn(pg); fade_in(pg,160)

# ═══════════════════════════════════════════════════════
#  LOGIN
# ═══════════════════════════════════════════════════════
_lf=ctk.CTkFrame(root,fg_color=C["bg"])
_lf.place(relx=0,rely=0,relwidth=1,relheight=1)
_df=[None]

def build_login():
    for w in _lf.winfo_children(): w.destroy()

    # Left brand panel
    left=ctk.CTkFrame(_lf,fg_color=C["panel"],width=400,corner_radius=0)
    left.pack(side="left",fill="y"); left.pack_propagate(False)

    # animated neon line at top of left
    top_line=ctk.CTkFrame(left,fg_color=C["accent"],height=4,corner_radius=0)
    top_line.pack(fill="x")

    ctk.CTkFrame(left,fg_color="transparent").pack(expand=True)

    # big icon with ring
    ring=ctk.CTkFrame(left,fg_color="transparent",width=110,height=110,corner_radius=55)
    ring.pack(); ring.pack_propagate(False)
    ring_inner=ctk.CTkFrame(ring,fg_color=C["accent"],width=100,height=100,corner_radius=50)
    ring_inner.place(relx=0.05,rely=0.05); ring_inner.pack_propagate(False)
    il=L(ring_inner,"🅿",46,bold=True,col="#07080F"); il.pack(expand=True)

    L(left,"Parkify",30,bold=True,col=C["text"]).pack(pady=(12,4))
    L(left,"Smart Parking Management",11,col=C["dim"]).pack()

    ctk.CTkFrame(left,fg_color=C["border"],height=1).pack(fill="x",padx=40,pady=24)

    feats=[("🟢","Real-time slot monitoring"),("⚡","Auto billing & checkout"),
           ("📈","Animated trend analytics"),("📄","PDF report export"),
           ("🔔","Smart notifications"),("💡","Live price management")]
    for i,(ico,txt) in enumerate(feats):
        row=ctk.CTkFrame(left,fg_color="transparent"); row.pack(anchor="w",padx=44,pady=3)
        L(row,ico,12).pack(side="left",padx=(0,8))
        lb=L(row,txt,11,col=C["bg"]); lb.pack(side="left")
        root.after(380+i*100,lambda l=lb:l.configure(text_color=C["dim"]))

    ctk.CTkFrame(left,fg_color="transparent").pack(expand=True)

    # bottom stats row
    stats_row=ctk.CTkFrame(left,fg_color=C["card"],corner_radius=12)
    stats_row.pack(fill="x",padx=24,pady=16)
    for txt,val,col_ in [("Slots",str(TOTAL_SLOTS),C["accent"]),
                          ("Rate",f"₹{RATE_PER_HOUR[0]}/hr",C["pink"]),
                          ("EV",str(2),C["blue"])]:
        sc=ctk.CTkFrame(stats_row,fg_color="transparent"); sc.pack(side="left",expand=True,pady=12)
        L(sc,val,16,bold=True,col=col_).pack()
        L(sc,txt,9,col=C["dim"]).pack()

    # icon colour cycle
    cyc=[C["accent"],C["pink"],C["blue"],C["yellow"]]; ci=[0]
    def spin():
        if not root.winfo_exists(): return
        ci[0]=(ci[0]+1)%len(cyc)
        ring_inner.configure(fg_color=cyc[ci[0]])
        root.after(900,spin)
    root.after(1200,spin)

    # Right login card
    right=ctk.CTkFrame(_lf,fg_color=C["bg"])
    right.pack(side="right",fill="both",expand=True)
    box=ctk.CTkFrame(right,fg_color=C["card"],corner_radius=20,width=420,height=480)
    box.place(relx=0.5,rely=0.62,anchor="center"); box.pack_propagate(False)
    tween(380,lambda t:box.place_configure(rely=lerp(0.62,0.5,t),anchor="center"),delay=150)

    # top accent bar + icon
    ctk.CTkFrame(box,fg_color=C["accent"],height=5,corner_radius=0).pack(fill="x")
    badge_row=ctk.CTkFrame(box,fg_color="transparent"); badge_row.pack(pady=(22,6))
    pill=ctk.CTkFrame(badge_row,fg_color=C["accent"],corner_radius=22,width=64,height=32)
    pill.pack(); pill.pack_propagate(False)
    L(pill,"PARKIFY",9,bold=True,col="#07080F").pack(expand=True)

    L(box,"Welcome Back",22,bold=True).pack(pady=(4,3))
    L(box,"Sign in to your dashboard",10,col=C["dim"]).pack(pady=(0,20))

    u_v,p_v,e_v=ctk.StringVar(),ctk.StringVar(),ctk.StringVar()
    entries=[]
    for label,var,ph,pw in [("Username",u_v,"admin",None),
                             ("Password",p_v,"••••••••","•")]:
        frm=ctk.CTkFrame(box,fg_color="transparent"); frm.pack(fill="x",padx=36,pady=(0,4))
        L(frm,label,10,col=C["dim"]).pack(anchor="w",pady=(0,3))
        ent=E(frm,var=var,ph=ph,pw=pw); ent.pack(fill="x"); entries.append(ent)

    e_lbl=ctk.CTkLabel(box,textvariable=e_v,text_color=C["red"],
        font=("Helvetica",10)); e_lbl.pack(pady=(4,0))

    login_btn=Btn(box,"Sign In  →",lambda:None,bg=C["accent"])
    login_btn.pack(fill="x",padx=36,pady=14)
    L(box,"admin / admin123",9,col=C["dim"]).pack()

    def do_login(ev=None):
        u,p=u_v.get().strip(),p_v.get().strip()
        if not u or not p:
            e_v.set("⚠  Please fill both fields")
            pulse(login_btn,C["accent"],C["red"],cycles=2,ms=280); return
        if one("SELECT 1 FROM users WHERE username=? AND password=?",(u,p)):
            pulse(login_btn,C["accent"],C["accent"],cycles=1,ms=180)
            root.after(280,lambda:[_lf.place_forget(),build_dash()])
        else:
            e_v.set("✕  Invalid credentials")
            pulse(login_btn,C["accent"],C["red"],cycles=3,ms=180)

    login_btn.configure(command=do_login)
    entries[1].bind("<Return>",do_login)
    entries[0].bind("<Return>",lambda e:entries[1].focus())
    entries[0].focus()

build_login()

# ═══════════════════════════════════════════════════════
#  DASHBOARD SHELL
# ═══════════════════════════════════════════════════════
def build_dash():
    if _df[0] and _df[0].winfo_exists(): _df[0].destroy()
    df=ctk.CTkFrame(root,fg_color=C["bg"]); df.place(relx=0,rely=0,relwidth=1,relheight=1)
    _df[0]=df

    # ── Sidebar ──────────────────────────────────────
    side=ctk.CTkFrame(df,fg_color=C["panel"],width=220,corner_radius=0)
    side.pack(side="left",fill="y"); side.pack_propagate(False)

    # Logo
    logo=ctk.CTkFrame(side,fg_color=C["accent"],height=70,corner_radius=0)
    logo.pack(fill="x"); logo.pack_propagate(False)
    logo_in=ctk.CTkFrame(logo,fg_color="transparent"); logo_in.pack(expand=True)
    L(logo_in,"🅿  Parkify",17,bold=True,col="#07080F").pack()
    L(logo_in,"Smart Parking",8,col="#07080F").pack()

    # live clock in sidebar
    clock_f=ctk.CTkFrame(side,fg_color=C["card"],corner_radius=10)
    clock_f.pack(fill="x",padx=12,pady=10)
    clock_lbl=L(clock_f,"",13,bold=True,col=C["accent"]); clock_lbl.pack(pady=(6,2))
    date_lbl=L(clock_f,"",9,col=C["dim"]); date_lbl.pack(pady=(0,6))
    def tick_clock():
        if not clock_lbl.winfo_exists(): return
        clock_lbl.configure(text=datetime.now().strftime("%H:%M:%S"))
        date_lbl.configure(text=datetime.now().strftime("%a, %d %b %Y"))
        root.after(1000,tick_clock)
    tick_clock()

    L(side,"MENU",8,col=C["dim"]).pack(anchor="w",padx=16,pady=(4,4))

    _ca[0]=ctk.CTkFrame(df,fg_color=C["bg"]); _ca[0].pack(side="right",fill="both",expand=True)
    _act=[None]

    NAV=[("⊞   Dashboard",page_home),("🅿   Parking",page_parking),
         ("☰   History",page_history),("◈   Analytics",page_analytics),
         ("🔔   Notifications",page_notifications),
         ("↓   Reports",page_reports),("⚙   Settings",page_settings)]
    first=[None]

    def nav(fn,b):
        if _act[0] and _act[0].winfo_exists():
            _act[0].configure(fg_color="transparent",text_color=C["dim"])
        b.configure(fg_color=C["accent"],text_color="#07080F"); _act[0]=b; go(fn)

    for i,(lbl_txt,fn) in enumerate(NAV):
        b=ctk.CTkButton(side,text=lbl_txt,anchor="w",fg_color="transparent",
            hover_color=C["border"],text_color=C["dim"],font=("Helvetica",12),
            height=44,corner_radius=12,command=lambda:None)
        b.configure(command=lambda f=fn,_b=b:nav(f,_b))
        b.pack(fill="x",padx=8,pady=2)
        if first[0] is None: first[0]=(fn,b)

    ctk.CTkFrame(side,fg_color="transparent").pack(expand=True)
    ctk.CTkFrame(side,fg_color=C["border"],height=1).pack(fill="x",padx=12)

    inf=ctk.CTkFrame(side,fg_color="transparent"); inf.pack(pady=10)
    rl=L(inf,f"₹{RATE_PER_HOUR[0]}/hr",13,bold=True,col=C["accent"]); rl.pack()
    _rate_lbl[0]=rl
    L(inf,f"{TOTAL_SLOTS} slots",9,col=C["dim"]).pack()

    fn,b=first[0]; nav(fn,b)

# ═══════════════════════════════════════════════════════
#  PAGE HEADER
# ═══════════════════════════════════════════════════════
def page_hdr(parent,title,subtitle=""):
    bar=ctk.CTkFrame(parent,fg_color=C["panel"],corner_radius=0,height=66)
    bar.pack(fill="x"); bar.pack_propagate(False)
    ctk.CTkFrame(bar,fg_color=C["accent"],width=5,corner_radius=0).pack(side="left",fill="y")
    inner=ctk.CTkFrame(bar,fg_color="transparent"); inner.pack(side="left",padx=18,pady=12)
    L(inner,title,19,bold=True).pack(anchor="w")
    if subtitle: L(inner,subtitle,9,col=C["dim"]).pack(anchor="w")
    # right: time
    tr=ctk.CTkFrame(bar,fg_color="transparent"); tr.pack(side="right",padx=20)
    L(tr,datetime.now().strftime("%H:%M"),16,bold=True,col=C["accent"]).pack(anchor="e")
    L(tr,datetime.now().strftime("%d %b %Y"),9,col=C["dim"]).pack(anchor="e")
    return bar

# ═══════════════════════════════════════════════════════
#  PAGE: HOME
# ═══════════════════════════════════════════════════════
def page_home(pg):
    page_hdr(pg,"Dashboard","Live parking overview")
    sc=ctk.CTkScrollableFrame(pg,fg_color="transparent",
        scrollbar_button_color=C["border"],scrollbar_button_hover_color=C["accent"])
    sc.pack(fill="both",expand=True)

    occ=one("SELECT COUNT(*) FROM parking WHERE time_out IS NULL")[0]
    free=TOTAL_SLOTS-occ
    rev=one("SELECT COALESCE(SUM(amount),0) FROM parking WHERE amount IS NOT NULL")[0] or 0
    txn=one("SELECT COUNT(*) FROM parking")[0]
    today_rev=one("SELECT COALESCE(SUM(amount),0) FROM parking WHERE amount IS NOT NULL AND substr(time_in,1,10)=?",(datetime.now().strftime("%Y-%m-%d"),))[0] or 0
    today_bk=one("SELECT COUNT(*) FROM parking WHERE substr(time_in,1,10)=?",(datetime.now().strftime("%Y-%m-%d"),))[0]

    # ── Stat tiles row 1 ──
    g=ctk.CTkFrame(sc,fg_color="transparent"); g.pack(fill="x",padx=16,pady=14)
    for i in range(4): g.columnconfigure(i,weight=1)

    tiles=[
        ("🏢",  "Total Slots",  TOTAL_SLOTS, "Capacity",                   C["blue"],   "#0D1E3A"),
        ("🔴",  "Occupied",     occ,          f"{occ/TOTAL_SLOTS*100:.0f}% used", C["red"],    "#3A0D14"),
        ("🟢",  "Available",    free,         "Ready to book",              C["accent"], "#003A25"),
        ("💰",  "Revenue",      int(rev),     f"{txn} transactions",        C["yellow"], "#3A2D00"),
    ]
    for col,(ico,title,val,sub,color,bg_tint) in enumerate(tiles):
        f=ctk.CTkFrame(g,fg_color=bg_tint,corner_radius=16,
            border_width=1,border_color=color); f.grid(row=0,column=col,padx=8,pady=4,sticky="ew")
        ctk.CTkFrame(f,fg_color=color,height=3,corner_radius=0).pack(fill="x")
        body=ctk.CTkFrame(f,fg_color="transparent"); body.pack(fill="x",padx=16,pady=12)
        row1=ctk.CTkFrame(body,fg_color="transparent"); row1.pack(fill="x")
        L(row1,ico,20).pack(side="left")
        vl=L(row1,"0",30,bold=True,col=color); vl.pack(side="right")
        L(body,title,11,bold=True,col=C["text"]).pack(anchor="w",pady=(4,0))
        L(body,sub,9,col=C["dim"]).pack(anchor="w")
        pre="₹" if title=="Revenue" else ""
        root.after(col*80,lambda l=vl,v=val,p=pre:count_up(l,v,650,pre=p))

    # ── Today stats row ──
    g2=ctk.CTkFrame(sc,fg_color="transparent"); g2.pack(fill="x",padx=16,pady=(0,8))
    for i in range(3): g2.columnconfigure(i,weight=1)
    today_tiles=[
        ("📅","Today's Revenue",f"₹{today_rev:.0f}","Today so far",C["pink"],"#3A0028"),
        ("🚗","Today's Bookings",str(today_bk),"Vehicles parked",C["purple"],"#1A0A3A"),
        ("⚡","EV Slots",str(sum(1 for i in range(1,TOTAL_SLOTS+1) if SLOT_META[i]=="ev")),"Electric vehicle bays",C["blue"],"#0A1A3A"),
    ]
    for col,(ico,title,val,sub,color,bg_tint) in enumerate(today_tiles):
        f=ctk.CTkFrame(g2,fg_color=bg_tint,corner_radius=14,
            border_width=1,border_color=color); f.grid(row=0,column=col,padx=8,pady=4,sticky="ew")
        ctk.CTkFrame(f,fg_color=color,height=3,corner_radius=0).pack(fill="x")
        b2=ctk.CTkFrame(f,fg_color="transparent"); b2.pack(padx=16,pady=10,fill="x")
        r=ctk.CTkFrame(b2,fg_color="transparent"); r.pack(fill="x")
        L(r,ico,18).pack(side="left")
        L(r,val,22,bold=True,col=color).pack(side="right")
        L(b2,title,10,bold=True,col=C["text"]).pack(anchor="w",pady=(2,0))
        L(b2,sub,9,col=C["dim"]).pack(anchor="w")

    # ── Mini occupancy bar ──
    HR(sc)
    obar_frame=ctk.CTkFrame(sc,fg_color="transparent"); obar_frame.pack(fill="x",padx=16,pady=(0,8))
    L(obar_frame,"Occupancy",11,bold=True).pack(anchor="w",padx=4)
    bar_bg=ctk.CTkFrame(obar_frame,fg_color=C["card"],height=14,corner_radius=7)
    bar_bg.pack(fill="x",padx=4,pady=6)
    pct=occ/TOTAL_SLOTS if TOTAL_SLOTS else 0
    bar_fill=ctk.CTkFrame(bar_bg,fg_color=C["red"] if pct>0.8 else C["yellow"] if pct>0.5 else C["accent"],
        height=14,corner_radius=7,width=4)
    bar_fill.place(relx=0,rely=0,relwidth=0,relheight=1)
    tween(700,lambda t:bar_fill.place_configure(relwidth=pct*t))

    # ── Recent transactions ──
    HR(sc)
    L(sc,"Recent Transactions",14,bold=True).pack(anchor="w",padx=20,pady=(4,8))
    wrap=Card(sc); wrap.pack(fill="x",padx=20,pady=(0,16),ipady=2)
    raw=many("SELECT slot,vehicle,owner,time_in,time_out,amount FROM parking ORDER BY id DESC LIMIT 10")
    rows=[(f"P{r[0]:02d}",r[1] or"—",r[2] or"—",pretty(r[3]),pretty(r[4]),
           f"₹{r[5]:.0f}" if r[5] is not None else "Active") for r in raw]
    Tree(wrap,["Slot","Vehicle","Owner","In","Out","Amount"],[80,140,140,150,150,100],rows)

# ═══════════════════════════════════════════════════════
#  PAGE: PARKING SLOTS
# ═══════════════════════════════════════════════════════
def page_parking(pg):
    page_hdr(pg,"Parking Slots","Tap a slot to book or check out")

    # quick stats bar
    qbar=ctk.CTkFrame(pg,fg_color=C["panel"],height=48); qbar.pack(fill="x"); qbar.pack_propagate(False)
    _occ_now=one("SELECT COUNT(*) FROM parking WHERE time_out IS NULL")[0]
    _free_now=TOTAL_SLOTS-_occ_now
    _rev_today=one("SELECT COALESCE(SUM(amount),0) FROM parking WHERE amount IS NOT NULL AND substr(time_in,1,10)=?",(datetime.now().strftime("%Y-%m-%d"),))[0] or 0
    for txt,val,col_ in [("🔴 Occupied",str(_occ_now),C["red"]),
                          ("🟢 Free",str(_free_now),C["accent"]),
                          ("💰 Today",f"₹{_rev_today:.0f}",C["yellow"]),
                          ("📋 Rate",f"₹{RATE_PER_HOUR[0]}/hr",C["blue"])]:
        qf=ctk.CTkFrame(qbar,fg_color="transparent"); qf.pack(side="left",padx=20,pady=8)
        L(qf,txt,9,col=C["dim"]).pack(anchor="w")
        L(qf,val,12,bold=True,col=col_).pack(anchor="w")

    # search bar
    sf=ctk.CTkFrame(pg,fg_color="transparent"); sf.pack(fill="x",padx=20,pady=(8,4))
    sv=ctk.StringVar()
    E(sf,var=sv,ph="🔍  Filter by slot…").pack(side="left",fill="x",expand=True)

    leg=ctk.CTkFrame(pg,fg_color="transparent"); leg.pack(anchor="w",padx=20,pady=(4,6))
    for txt,clr in [("Free",C["accent"]),("Occupied",C["red"]),("♿ HC",C["hc"]),("⚡ EV",C["ev"])]:
        ctk.CTkFrame(leg,fg_color=clr,width=12,height=12,corner_radius=4).pack(side="left",padx=(0,5))
        L(leg,txt,10,col=C["dim"]).pack(side="left",padx=(0,18))

    COLS=5
    sc=ctk.CTkScrollableFrame(pg,fg_color="transparent",
        scrollbar_button_color=C["border"],scrollbar_button_hover_color=C["accent"])
    sc.pack(fill="both",expand=True,padx=14,pady=(0,14))
    for c in range(COLS): sc.columnconfigure(c,weight=1)

    def refresh():
        for w in sc.winfo_children(): w.destroy()
        for c in range(COLS): sc.columnconfigure(c,weight=1)
        occupied={r[0] for r in many("SELECT slot FROM parking WHERE time_out IS NULL")}
        filt=sv.get().strip().lower()
        for i in range(1,TOTAL_SLOTS+1):
            if filt and filt not in f"p{i:02d}": continue
            st=SLOT_META[i]; is_occ=i in occupied
            icon="♿" if st=="hc" else("⚡" if st=="ev" else("🚗" if is_occ else ""))
            if is_occ:     bg,hov,tc=C["red"],"#C0001A","#fff"
            elif st=="hc": bg,hov,tc=C["hc"],"#C07800","#07080F"
            elif st=="ev": bg,hov,tc=C["ev"],"#0090BB","#07080F"
            else:          bg,hov,tc=C["accent"],"#00CC88","#07080F"

            b=ctk.CTkButton(sc,text=f"{icon} P{i:02d}\n{'OCCUPIED' if is_occ else 'FREE'}",
                width=130,height=90,corner_radius=18,fg_color=bg,hover_color=hov,
                text_color=tc,font=("Helvetica",12,"bold"),
                border_width=1,border_color=bg,
                command=lambda s=i,o=is_occ:(_checkout_dlg(s,refresh) if o else _book_dlg(s,refresh)))
            b.grid(row=(i-1)//COLS,column=(i-1)%COLS,padx=10,pady=10,sticky="ew")
            b.configure(fg_color=C["border"],text_color=C["dim"])
            root.after(i*25,lambda _b=b,_bg=bg,_tc=tc:(
                _b.configure(fg_color=_bg,text_color=_tc) if _b.winfo_exists() else None))

    sv.trace_add("write",lambda *_:refresh()); refresh()

def _book_dlg(slot,on_done):
    d=Dlg(f"Book  P{slot:02d}",w=460,h=440)
    v_v,o_v,p_v=ctk.StringVar(),ctk.StringVar(),ctk.StringVar()
    for label,var,ph in [("Vehicle Number *",v_v,"e.g. TN01AB1234"),
                          ("Owner Name",o_v,"Full name"),
                          ("Phone",p_v,"10-digit number")]:
        L(d.body,label,10,col=C["dim"]).pack(anchor="w")
        E(d.body,var=var,ph=ph).pack(fill="x",pady=(2,10))
    ok=Btn(d.body,"✓  Confirm Booking",lambda:None,bg=C["accent"]); ok.pack(fill="x",pady=(8,0))
    def confirm():
        veh=v_v.get().strip().upper()
        if not veh: pulse(ok,C["accent"],C["red"]); toast("Vehicle number required","err"); return
        db("INSERT INTO parking(slot,vehicle,owner,phone,time_in) VALUES(?,?,?,?,?)",
           (slot,veh,o_v.get().strip(),p_v.get().strip(),now_s()))
        add_notif(f"P{slot:02d} booked — {veh}","ok")
        toast(f"P{slot:02d} booked — {veh}","ok"); d.destroy(); on_done()
    ok.configure(command=confirm)

def _checkout_dlg(slot,on_done):
    rec=one("SELECT id,vehicle,owner,phone,time_in FROM parking WHERE slot=? AND time_out IS NULL",(slot,))
    if not rec: toast("No active booking","err"); return
    hrs,amt=calc_bill(rec[4])
    d=Dlg(f"Checkout  P{slot:02d}",w=480,h=510)
    for label,val in [("Vehicle",rec[1] or"—"),("Owner",rec[2] or"—"),
                       ("Phone",rec[3] or"—"),("Checked In",pretty(rec[4])),
                       ("Duration",f"{hrs} hour(s)"),("Amount Due",f"₹{amt:.0f}")]:
        row=ctk.CTkFrame(d.body,fg_color=C["card2"],corner_radius=8); row.pack(fill="x",pady=2)
        rr=ctk.CTkFrame(row,fg_color="transparent"); rr.pack(fill="x",padx=12,pady=5)
        L(rr,label+":",10,col=C["dim"]).pack(side="left")
        L(rr,val,11,bold=True,col=C["yellow"] if label=="Amount Due" else C["text"]).pack(side="right")
    ok=Btn(d.body,f"✓  Collect ₹{amt:.0f} & Release",lambda:None,bg=C["yellow"],fg="#07080F")
    ok.pack(fill="x",pady=(10,0))
    def confirm():
        tout=now_s()
        db("UPDATE parking SET time_out=?,amount=? WHERE id=?",(tout,amt,rec[0]))
        add_notif(f"P{slot:02d} released — ₹{amt:.0f} collected","ok")
        # Print receipt to file
        try:
            fname=f"Receipt_P{slot:02d}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            lines_=[
                "="*36,
                "         PARKIFY RECEIPT",
                "="*36,
                f"  Slot     : P{slot:02d}",
                f"  Vehicle  : {rec[1] or '—'}",
                f"  Owner    : {rec[2] or '—'}",
                f"  Phone    : {rec[3] or '—'}",
                f"  In       : {pretty(rec[4])}",
                f"  Out      : {pretty(tout)}",
                f"  Duration : {hrs} hour(s)",
                f"  Rate     : ₹{RATE_PER_HOUR[0]}/hr",
                "-"*36,
                f"  TOTAL    : Rs.{amt:.0f}",
                "="*36,
                f"  {datetime.now().strftime('%d %b %Y  %H:%M')}",
                "  Thank you! Drive safe.",
                "="*36,
            ]
            open(fname,"w",encoding="utf-8").write("\n".join(lines_))
        except: pass
        toast(f"P{slot:02d} released  ·  ₹{amt:.0f} collected","ok"); d.destroy(); on_done()
    ok.configure(command=confirm)

# ═══════════════════════════════════════════════════════
#  PAGE: HISTORY
# ═══════════════════════════════════════════════════════
def page_history(pg):
    page_hdr(pg,"Transaction History","All parking records")
    # Currently active tab toggle
    mode=ctk.StringVar(value="all")
    tab_row=ctk.CTkFrame(pg,fg_color="transparent"); tab_row.pack(fill="x",padx=20,pady=(8,4))
    for lbl_,val_ in [("All Records","all"),("Currently Parked","active"),("Completed","done")]:
        b=ctk.CTkButton(tab_row,text=lbl_,width=150,height=34,corner_radius=8,
            fg_color=C["accent"] if mode.get()==val_ else C["card"],
            text_color="#07080F" if mode.get()==val_ else C["dim"],
            font=("Helvetica",11,"bold"),
            command=lambda v=val_,m=mode:[m.set(v),reload()])
        b.pack(side="left",padx=4)
    sf=ctk.CTkFrame(pg,fg_color="transparent"); sf.pack(fill="x",padx=20,pady=(0,4))
    q_v=ctk.StringVar()
    E(sf,var=q_v,ph="🔍  Search vehicle or owner…").pack(side="left",fill="x",expand=True)
    Btn(sf,"Search",lambda:reload(),w=110,h=44).pack(side="left",padx=(10,0))
    wrap=Card(pg); wrap.pack(fill="both",expand=True,padx=20,pady=(0,20))
    holder=[None]
    def reload():
        if holder[0]:
            try:
                if holder[0].winfo_exists(): holder[0].destroy()
            except: pass
        holder[0]=None
        q=q_v.get().strip(); m=mode.get()
        base="SELECT id,slot,vehicle,owner,phone,time_in,time_out,amount FROM parking"
        if m=="active":   filt=" WHERE time_out IS NULL"
        elif m=="done":   filt=" WHERE time_out IS NOT NULL"
        else:             filt=""
        if q:
            sep=" AND" if filt else " WHERE"
            raw=many(base+filt+sep+" (vehicle LIKE ? OR owner LIKE ?) ORDER BY id DESC LIMIT 100",(f"%{q}%",f"%{q}%"))
        else:
            raw=many(base+filt+" ORDER BY id DESC LIMIT 100")
        rows=[(r[0],f"P{r[1]:02d}",r[2] or"—",r[3] or"—",r[4] or"—",
               pretty(r[5]),pretty(r[6]),f"₹{r[7]:.0f}" if r[7] is not None else "Active") for r in raw]
        inner=tk.Frame(wrap,bg=C["card"]); inner.pack(fill="both",expand=True); holder[0]=inner
        Tree(inner,["#","Slot","Vehicle","Owner","Phone","In","Out","Amount"],
             [44,64,130,120,105,148,148,90],rows)
    reload()

# ═══════════════════════════════════════════════════════
#  PAGE: NOTIFICATIONS  (new feature)
# ═══════════════════════════════════════════════════════
def page_notifications(pg):
    page_hdr(pg,"Notifications","System alerts and booking events")
    # mark all seen
    db("UPDATE notifications SET seen=1")

    act_bar=ctk.CTkFrame(pg,fg_color="transparent"); act_bar.pack(fill="x",padx=20,pady=8)
    Btn(act_bar,"Clear All",lambda:[db("DELETE FROM notifications"),reload_notifs()],
        bg=C["red"],fg="#fff",w=120,h=38).pack(side="right")

    wrap=Card(pg); wrap.pack(fill="both",expand=True,padx=20,pady=(0,20))
    holder=[None]
    def reload_notifs():
        if holder[0]:
            try:
                if holder[0].winfo_exists(): holder[0].destroy()
            except: pass
        rows=many("SELECT msg,kind,ts FROM notifications ORDER BY id DESC LIMIT 80")
        inner=ctk.CTkScrollableFrame(wrap,fg_color="transparent",
            scrollbar_button_color=C["border"]); inner.pack(fill="both",expand=True)
        holder[0]=inner
        if not rows:
            L(inner,"No notifications yet",12,col=C["dim"]).pack(pady=40); return
        for i,(msg,kind,ts) in enumerate(rows):
            clr={"ok":C["accent"],"err":C["red"],"warn":C["yellow"],"info":C["blue"]}.get(kind,C["dim"])
            icon={"ok":"✓","err":"✕","warn":"▲","info":"ℹ"}.get(kind,"●")
            row=ctk.CTkFrame(inner,fg_color=C["card2"],corner_radius=10)
            row.pack(fill="x",pady=3,padx=4)
            dot=ctk.CTkFrame(row,fg_color=clr,width=8,corner_radius=4)
            dot.pack(side="left",fill="y",padx=(10,0),pady=10)
            ri=ctk.CTkFrame(row,fg_color="transparent"); ri.pack(side="left",padx=12,pady=10,fill="x",expand=True)
            L(ri,f"{icon}  {msg}",11,col=C["text"]).pack(anchor="w")
            L(ri,pretty(ts),9,col=C["dim"]).pack(anchor="w")
    reload_notifs()

# ═══════════════════════════════════════════════════════
#  PAGE: ANALYTICS
# ═══════════════════════════════════════════════════════
def page_analytics(pg):
    page_hdr(pg,"Analytics & Trends","Animated live charts")
    tab_bar=ctk.CTkFrame(pg,fg_color=C["panel"],corner_radius=0)
    tab_bar.pack(fill="x")
    ctk.CTkFrame(tab_bar,fg_color=C["border"],height=1).pack(fill="x")
    tf=ctk.CTkFrame(tab_bar,fg_color="transparent"); tf.pack(anchor="w",padx=14,pady=8)
    chart_area=Card(pg); chart_area.pack(fill="both",expand=True,padx=20,pady=14)
    tab_btns={}; cur_tab=[None]

    def set_tab(kind):
        if cur_tab[0]==kind: return
        cur_tab[0]=kind
        for k,b in tab_btns.items():
            b.configure(fg_color=C["accent"] if k==kind else "transparent",
                        text_color="#07080F" if k==kind else C["dim"])
        for w in chart_area.winfo_children(): w.destroy()
        stop_anims(); _draw_chart(kind,chart_area)

    TABS=[("🟢 Usage","usage"),("📊 Bookings","daily"),("💰 Revenue","revenue"),
          ("📈 Trend","trend"),("🏆 Top","top"),("⏱ Hourly","hourly")]
    for label,kind in TABS:
        b=ctk.CTkButton(tf,text=label,width=130,height=32,corner_radius=8,
            fg_color="transparent",hover_color=C["border"],text_color=C["dim"],
            font=("Helvetica",11,"bold"),command=lambda k=kind:set_tab(k))
        b.pack(side="left",padx=3); tab_btns[kind]=b
    set_tab("usage")

# ── chart engine ─────────────────────────────────────
def _ax(fig,title="",ylabel="",grid="y"):
    ax=fig.add_subplot(111,facecolor=C["card"])
    for sp in ax.spines.values(): sp.set_color(C["border"])
    ax.tick_params(colors=C["dim"],labelsize=9)
    if grid: ax.grid(axis=grid,color=C["border"],linestyle="--",linewidth=0.5,alpha=0.4); ax.set_axisbelow(True)
    if title: ax.set_title(title,color=C["text"],fontsize=12,fontweight="bold",pad=12)
    if ylabel: ax.set_ylabel(ylabel,color=C["dim"],fontsize=9)
    return ax

def _fig2(rows=1):
    fig=Figure(figsize=(9,4.4 if rows==1 else 4.8),facecolor=C["card"])
    fig.patch.set_facecolor(C["card"]); return fig

def _cv(fig,parent):
    cv=FigureCanvasTkAgg(fig,master=parent); cv.draw()
    cv.get_tk_widget().configure(bg=C["card"])
    cv.get_tk_widget().pack(fill="both",expand=True,padx=6,pady=6); return cv

def _draw_chart(kind,parent):
    F=44

    # ── USAGE ────────────────────────────────────────
    if kind=="usage":
        occ=one("SELECT COUNT(*) FROM parking WHERE time_out IS NULL")[0]
        free=TOTAL_SLOTS-occ
        ev_o=one("SELECT COUNT(*) FROM parking WHERE time_out IS NULL AND slot IN(3,4)")[0]
        hc_o=one("SELECT COUNT(*) FROM parking WHERE time_out IS NULL AND slot IN(1,2)")[0]
        reg_o=max(0,occ-ev_o-hc_o)

        fig=_fig2(); fig.clear()
        ax1=fig.add_subplot(121,facecolor=C["card"]); ax1.axis("off")
        ax2=fig.add_subplot(122,facecolor=C["card"])
        for sp in ax2.spines.values(): sp.set_color(C["border"])
        ax2.tick_params(colors=C["dim"],labelsize=9)
        ax2.grid(axis="y",color=C["border"],linestyle="--",linewidth=0.5,alpha=0.4); ax2.set_axisbelow(True)

        raw_s=[reg_o,ev_o,hc_o,free]; raw_l=["Regular","EV","Handicap","Free"]
        raw_c=[C["accent"],C["ev"],C["hc"],C["card2"]]
        filt=[(s,l,c) for s,l,c in zip(raw_s,raw_l,raw_c) if s>0] or [(1,"Free",C["accent"])]
        sz,lb,cl=zip(*filt)

        ax1.set_xlim(-1.2,1.2); ax1.set_ylim(-1.5,1.2); ax1.set_aspect("equal")
        center_txt=ax1.text(0,0,f"{occ}\nOcc.",ha="center",va="center",color=C["text"],
            fontsize=14,fontweight="bold",linespacing=1.5,zorder=10)
        ax1.set_title("Slot Utilisation",color=C["text"],fontsize=12,fontweight="bold",pad=8)
        handles=[mpatches.Patch(color=c,label=f"{l} ({s})") for l,s,c in zip(lb,sz,cl)]
        ax1.legend(handles=handles,loc="lower center",fontsize=8,facecolor=C["panel"],
            edgecolor=C["border"],labelcolor=C["text"],ncol=2,bbox_to_anchor=(0.5,-0.1))
        ws=[None]
        def make_w(t):
            if ws[0]:
                for p in ws[0]: p.remove()
            start=90; patches=[]
            for s,c in zip(sz,cl):
                ang=360*t*s/sum(sz)
                p=mpatches.Wedge((0,0),0.88,start-ang,start,width=0.4,
                    facecolor=c,edgecolor=C["card"],linewidth=2,zorder=2)
                ax1.add_patch(p); patches.append(p); start-=ang
            ws[0]=patches

        cats=["Regular\n5-20","EV\n3-4","HC\n1-2"]; tots=[TOTAL_SLOTS-4,2,2]
        occ_v=[reg_o,ev_o,hc_o]; free_v=[t-o for t,o in zip(tots,occ_v)]
        x=np.arange(3)
        bf=ax2.bar(x,[0]*3,color=[C["accent"],C["ev"],C["hc"]],alpha=0.2,width=0.5,zorder=1)
        bo=ax2.bar(x,[0]*3,bottom=[0]*3,color=[C["accent"],C["ev"],C["hc"]],width=0.5,zorder=2)
        ax2.set_xticks(x); ax2.set_xticklabels(cats,color=C["dim"],fontsize=9)
        ax2.set_title("By Type",color=C["text"],fontsize=12,fontweight="bold",pad=8)
        cv=_cv(fig,parent)
        def af(fr):
            t=ease(min(1.0,fr/F)); make_w(t)
            for b1,b2,fv,ov in zip(bf,bo,free_v,occ_v):
                b1.set_height(fv*t); b2.set_height(ov*t); b2.set_y(fv*t)
            cv.draw_idle()
        a=FuncAnimation(fig,af,frames=F+3,interval=16,blit=False,repeat=False)
        _anims.append(a); fig.tight_layout(pad=2)

    # ── DAILY BOOKINGS ───────────────────────────────
    elif kind=="daily":
        data=many("SELECT substr(time_in,1,10),COUNT(*) FROM parking GROUP BY substr(time_in,1,10) ORDER BY 1 ASC LIMIT 14")
        fig=_fig2(); ax=_ax(fig,"Daily Bookings","Count")
        cv=_cv(fig,parent)
        if not data:
            ax.text(0.5,0.5,"No data yet",ha="center",va="center",color=C["dim"],fontsize=13,transform=ax.transAxes); cv.draw(); return
        x=np.arange(len(data)); y=[d[1] for d in data]
        xlabels=[d[0][5:] for d in data]; clrs=[RAMP[i%len(RAMP)] for i in range(len(x))]
        bars=ax.bar(x,[0]*len(x),color=clrs,width=0.62,zorder=2,edgecolor=C["bg"],linewidth=1,alpha=0.9)
        ax.set_xticks(x); ax.set_xticklabels(xlabels,color=C["dim"],fontsize=9,rotation=30,ha="right")
        ax.set_ylim(0,max(y)*1.4)
        vl=[ax.text(b.get_x()+b.get_width()/2,0,"",ha="center",color=C["text"],fontsize=10,fontweight="bold",va="bottom") for b in bars]
        def af(fr):
            t=ease(min(1.0,fr/F))
            for bar,yi,v in zip(bars,y,vl):
                h=yi*t; bar.set_height(h)
                v.set_position((bar.get_x()+bar.get_width()/2,h+0.04))
                v.set_text(str(int(h)) if t>0.07 else "")
            cv.draw_idle()
        a=FuncAnimation(fig,af,frames=F+3,interval=16,blit=False,repeat=False)
        _anims.append(a); fig.tight_layout(pad=2)

    # ── REVENUE ─────────────────────────────────────
    elif kind=="revenue":
        data=many("SELECT substr(time_in,1,10),COALESCE(SUM(amount),0) FROM parking WHERE amount IS NOT NULL GROUP BY substr(time_in,1,10) ORDER BY 1 ASC LIMIT 14")
        fig=_fig2(); ax=_ax(fig,"Daily Revenue","₹")
        cv=_cv(fig,parent)
        if not data or all(d[1]==0 for d in data):
            ax.text(0.5,0.5,"No revenue yet",ha="center",va="center",color=C["dim"],fontsize=13,transform=ax.transAxes); cv.draw(); return
        x=np.arange(len(data)); y=np.array([d[1] for d in data])
        xlabels=[d[0][5:] for d in data]
        ax.set_xticks(x); ax.set_xticklabels(xlabels,color=C["dim"],fontsize=9,rotation=30,ha="right")
        ax.set_ylim(0,y.max()*1.35)
        ln,=ax.plot([],[],color=C["pink"],lw=2.5,zorder=3)
        dots=ax.scatter([],[],color=C["pink"],s=60,zorder=4,edgecolors=C["bg"],linewidths=1.5)
        fill=[None]
        vl=[ax.text(xi,yi+y.max()*0.04,f"₹{yi:.0f}",ha="center",color=C["pink"],fontsize=8,fontweight="bold",alpha=0) for xi,yi in zip(x,y)]
        ax.text(0.98,0.96,f"Total ₹{y.sum():.0f}",transform=ax.transAxes,ha="right",va="top",
            color=C["yellow"],fontsize=11,fontweight="bold",
            bbox=dict(facecolor=C["card2"],edgecolor=C["border"],boxstyle="round,pad=0.4"))
        def af(fr):
            t=ease(min(1.0,fr/F)); n=max(1,int(t*len(x)))
            xs=x[:n]; ys=y[:n]; ln.set_data(xs,ys); dots.set_offsets(np.c_[xs,ys])
            if fill[0]: fill[0].remove()
            fill[0]=ax.fill_between(xs,ys,color=C["pink"],alpha=0.18,zorder=1)
            for k,v in enumerate(vl): v.set_alpha(1.0 if k<n else 0)
            cv.draw_idle()
        a=FuncAnimation(fig,af,frames=F+3,interval=16,blit=False,repeat=False)
        _anims.append(a); fig.tight_layout(pad=2)

    # ── TREND ───────────────────────────────────────
    elif kind=="trend":
        today=datetime.now().date()
        days=[(today-timedelta(days=13-i)) for i in range(14)]
        ds=[d.strftime("%Y-%m-%d") for d in days]
        xlabels=[d.strftime("%d/%m") for d in days]
        rv_map={r[0]:r[1] for r in many("SELECT substr(time_in,1,10),COALESCE(SUM(amount),0) FROM parking WHERE amount IS NOT NULL GROUP BY substr(time_in,1,10)")}
        bk_map={r[0]:r[1] for r in many("SELECT substr(time_in,1,10),COUNT(*) FROM parking GROUP BY substr(time_in,1,10)")}
        rv=np.array([rv_map.get(d,0) for d in ds],dtype=float)
        bk=np.array([bk_map.get(d,0) for d in ds],dtype=float)
        x=np.arange(14)

        fig=Figure(figsize=(9,4.8),facecolor=C["card"]); fig.patch.set_facecolor(C["card"])
        ax1=fig.add_subplot(211,facecolor=C["card"]); ax2=fig.add_subplot(212,facecolor=C["card"])
        fig.subplots_adjust(hspace=0.6)
        for ax in [ax1,ax2]:
            for sp in ax.spines.values(): sp.set_color(C["border"])
            ax.tick_params(colors=C["dim"],labelsize=8)
            ax.grid(color=C["border"],linestyle="--",linewidth=0.5,alpha=0.4); ax.set_axisbelow(True)
            ax.set_xticks(x); ax.set_xticklabels(xlabels,rotation=35,ha="right",color=C["dim"],fontsize=8)
        ax1.set_title("Revenue Trend — 14 days",color=C["text"],fontsize=11,fontweight="bold",pad=8)
        ax2.set_title("Booking Trend — 14 days",color=C["text"],fontsize=11,fontweight="bold",pad=8)
        ax1.set_ylabel("₹",color=C["dim"],fontsize=9); ax2.set_ylabel("Bookings",color=C["dim"],fontsize=9)
        ax1.set_ylim(0,max(rv.max(),1)*1.35); ax2.set_ylim(0,max(bk.max(),1)*1.35)
        ln1,=ax1.plot([],[],color=C["accent"],lw=2.2,zorder=3); fl1=[None]
        ma=np.convolve(rv,np.ones(7)/7,mode="same") if rv.sum()>0 else np.zeros(14)
        ma_ln,=ax1.plot([],[],color=C["yellow"],lw=1.5,ls="--",zorder=4,label="7d avg")
        ax1.legend(facecolor=C["panel"],edgecolor=C["border"],labelcolor=C["dim"],fontsize=8,loc="upper left")
        bars2=ax2.bar(x,[0]*14,color=C["blue"],alpha=0.25,width=0.6,zorder=1)
        ln2,=ax2.plot([],[],color=C["blue"],lw=2.2,zorder=3); fl2=[None]
        cv=_cv(fig,parent)
        def af(fr):
            t=ease(min(1.0,fr/F)); n=max(1,int(t*14)); xs=x[:n]
            ln1.set_data(xs,rv[:n])
            if fl1[0]: fl1[0].remove()
            fl1[0]=ax1.fill_between(xs,rv[:n],color=C["accent"],alpha=0.18,zorder=1)
            if n>=3: ma_ln.set_data(xs,ma[:n])
            for k,b in enumerate(bars2): b.set_height(bk[k]*t)
            ln2.set_data(xs,bk[:n])
            if fl2[0]: fl2[0].remove()
            fl2[0]=ax2.fill_between(xs,bk[:n],color=C["blue"],alpha=0.15,zorder=1)
            cv.draw_idle()
        a=FuncAnimation(fig,af,frames=F+3,interval=16,blit=False,repeat=False)
        _anims.append(a)

    # ── TOP VEHICLES ────────────────────────────────
    elif kind=="top":
        data=many("SELECT vehicle,COUNT(*) c,COALESCE(SUM(amount),0) r FROM parking WHERE vehicle IS NOT NULL GROUP BY vehicle ORDER BY c DESC LIMIT 8")
        fig=_fig2()
        ax=fig.add_subplot(111,facecolor=C["card"])
        for sp in ax.spines.values(): sp.set_color(C["border"])
        ax.tick_params(colors=C["dim"],labelsize=9)
        ax.grid(axis="x",color=C["border"],linestyle="--",linewidth=0.5,alpha=0.4); ax.set_axisbelow(True)
        ax.set_title("Top Vehicles by Visits",color=C["text"],fontsize=12,fontweight="bold",pad=12)
        cv=_cv(fig,parent)
        if not data:
            ax.text(0.5,0.5,"No data yet",ha="center",va="center",color=C["dim"],fontsize=13,transform=ax.transAxes); cv.draw(); return
        vehs=[d[0] for d in data]; counts=[d[1] for d in data]; revs=[d[2] for d in data]
        y=np.arange(len(vehs)); clrs=[RAMP[i%len(RAMP)] for i in range(len(y))]
        bars=ax.barh(y,[0]*len(y),color=clrs,height=0.55,zorder=2,edgecolor=C["bg"],linewidth=1)
        ax.set_yticks(y); ax.set_yticklabels(vehs,color=C["text"],fontsize=10)
        ax.invert_yaxis(); ax.set_xlim(0,max(counts)*1.5)
        clbls=[ax.text(0,yi,"",va="center",color="#07080F",fontsize=10,fontweight="bold") for yi in y]
        rlbls=[ax.text(0,yi,"",va="center",color=C["dim"],fontsize=8) for yi in y]
        def af(fr):
            t=ease(min(1.0,fr/F))
            for bar,cnt,rev,cl,rl in zip(bars,counts,revs,clbls,rlbls):
                w=cnt*t; bar.set_width(w)
                cl.set_position((w/2,bar.get_y()+bar.get_height()/2)); cl.set_text(str(int(w)) if t>0.06 else "")
                rl.set_position((w+0.06,bar.get_y()+bar.get_height()/2)); rl.set_text(f"  ₹{rev:.0f}" if t>0.5 else "")
            cv.draw_idle()
        a=FuncAnimation(fig,af,frames=F+3,interval=16,blit=False,repeat=False)
        _anims.append(a); fig.tight_layout(pad=2)

    # ── HOURLY HEATMAP ───────────────────────────────
    elif kind=="hourly":
        data=many("SELECT strftime('%H',time_in),COUNT(*) FROM parking GROUP BY strftime('%H',time_in)")
        fig=_fig2()
        ax=fig.add_subplot(111,facecolor=C["card"]); _ax(fig,"Hourly Booking Heatmap","Count",grid="")
        ax=fig.axes[0]
        cv=_cv(fig,parent)
        hours_data=np.zeros(24)
        for row in data:
            try: hours_data[int(row[0])]=row[1]
            except: pass
        if hours_data.sum()==0:
            ax.text(0.5,0.5,"No data yet",ha="center",va="center",color=C["dim"],fontsize=13,transform=ax.transAxes); cv.draw(); return
        x=np.arange(24); clrs=[RAMP[i%len(RAMP)] for i in range(24)]
        # colour by intensity
        mx=hours_data.max(); intensity_clrs=[]
        for h in hours_data:
            t_=h/mx if mx>0 else 0
            intensity_clrs.append(lerp_hex(C["border"],C["accent"],t_))
        bars=ax.bar(x,[0]*24,color=intensity_clrs,width=0.8,zorder=2,edgecolor=C["bg"],linewidth=0.5)
        ax.set_xticks(x); ax.set_xticklabels([f"{h:02d}" for h in range(24)],color=C["dim"],fontsize=8)
        ax.set_ylim(0,max(hours_data)*1.4); ax.set_xlabel("Hour of Day",color=C["dim"],fontsize=9)
        ax.grid(axis="y",color=C["border"],linestyle="--",linewidth=0.5,alpha=0.4); ax.set_axisbelow(True)
        def af(fr):
            t=ease(min(1.0,fr/F))
            for bar,h in zip(bars,hours_data): bar.set_height(h*t)
            cv.draw_idle()
        a=FuncAnimation(fig,af,frames=F+3,interval=16,blit=False,repeat=False)
        _anims.append(a); fig.tight_layout(pad=2)

# ═══════════════════════════════════════════════════════
#  PAGE: REPORTS
# ═══════════════════════════════════════════════════════
def page_reports(pg):
    page_hdr(pg,"Reports","Export transaction data to PDF")
    def export_pdf():
        raw=many("SELECT id,slot,vehicle,owner,phone,time_in,time_out,amount FROM parking ORDER BY id DESC")
        fname=f"Parkify_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        doc=SimpleDocTemplate(fname,pagesize=A4,leftMargin=.5*inch,rightMargin=.5*inch,topMargin=.6*inch,bottomMargin=.5*inch)
        styles=getSampleStyleSheet()
        T=ParagraphStyle("T",parent=styles["Title"],fontSize=17,textColor=RC.HexColor(C["accent"]),spaceAfter=4)
        S=ParagraphStyle("S",parent=styles["Normal"],fontSize=9,textColor=RC.grey,spaceAfter=16)
        total=sum(r[7] or 0 for r in raw)
        data=[["#","Slot","Vehicle","Owner","Phone","In","Out","Amount"]]
        for r in raw:
            data.append([str(r[0]),f"P{r[1]:02d}",r[2] or"—",r[3] or"—",r[4] or"—",
                pretty(r[5]),pretty(r[6]),f"₹{r[7]:.0f}" if r[7] else"Active"])
        data.append(["","","","","","","TOTAL",f"₹{total:.0f}"])
        table=Table(data,repeatRows=1,colWidths=[.3*inch,.5*inch,.85*inch,.95*inch,.85*inch,1.2*inch,1.2*inch,.75*inch])
        table.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),RC.HexColor(C["panel"])),("TEXTCOLOR",(0,0),(-1,0),RC.HexColor(C["accent"])),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,0),9),
            ("ROWBACKGROUNDS",(0,1),(-1,-2),[RC.HexColor(C["card"]),RC.HexColor(C["panel"])]),
            ("TEXTCOLOR",(0,1),(-1,-1),RC.HexColor(C["text"])),("FONTSIZE",(0,1),(-1,-1),8),
            ("GRID",(0,0),(-1,-1),.3,RC.HexColor(C["border"])),
            ("FONTNAME",(0,-1),(-1,-1),"Helvetica-Bold"),("TEXTCOLOR",(-1,-1),(-1,-1),RC.HexColor(C["yellow"])),
            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
        ]))
        doc.build([Paragraph("Parkify — Transaction Report",T),
            Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}  ·  {len(raw)} records  ·  Total ₹{total:.0f}",S),
            Spacer(1,8),table])
        toast(f"Saved: {fname}","ok")

    def export_csv():
        import csv as _csv
        raw=many("SELECT id,slot,vehicle,owner,phone,time_in,time_out,amount FROM parking ORDER BY id DESC")
        fname=f"Parkify_Data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(fname,"w",newline="",encoding="utf-8") as f:
            w=_csv.writer(f)
            w.writerow(["#","Slot","Vehicle","Owner","Phone","Time In","Time Out","Amount"])
            for r in raw:
                w.writerow([r[0],f"P{r[1]:02d}",r[2] or"",r[3] or"",r[4] or"",r[5] or"",r[6] or"",r[7] or""])
        toast(f"CSV saved: {fname}","ok")

    def export_summary():
        raw=many("SELECT id,slot,vehicle,owner,phone,time_in,time_out,amount FROM parking ORDER BY id DESC")
        total=sum(r[7] or 0 for r in raw)
        active=sum(1 for r in raw if r[6] is None)
        fname=f"Parkify_Summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        lines_=[
            "="*44,"          PARKIFY SUMMARY REPORT","="*44,
            f"  Generated : {datetime.now().strftime('%d %B %Y  %H:%M')}",
            f"  Total Transactions : {len(raw)}",
            f"  Currently Active   : {active}",
            f"  Total Revenue      : Rs.{total:.0f}",
            f"  Rate               : Rs.{RATE_PER_HOUR[0]}/hr",
            f"  Total Slots        : {TOTAL_SLOTS}",
            "="*44,
        ]
        open(fname,"w",encoding="utf-8").write("\n".join(lines_))
        toast(f"Summary saved: {fname}","ok")

    sc=ctk.CTkScrollableFrame(pg,fg_color="transparent",
        scrollbar_button_color=C["border"],scrollbar_button_hover_color=C["accent"])
    sc.pack(fill="both",expand=True)

    for title,sub,cmd,color in [
        ("📄  Full PDF Report","All transactions with totals — styled PDF",export_pdf,C["accent"]),
        ("📊  Export CSV","Raw data spreadsheet — open in Excel",export_csv,C["blue"]),
        ("📋  Summary Report","Quick text summary — total revenue & stats",export_summary,C["purple"]),
    ]:
        c=Card(sc); c.pack(fill="x",padx=20,pady=8)
        ctk.CTkFrame(c,fg_color=color,height=3,corner_radius=0).pack(fill="x")
        inner=ctk.CTkFrame(c,fg_color="transparent"); inner.pack(side="left",padx=20,pady=16,fill="x",expand=True)
        L(inner,title,14,bold=True).pack(anchor="w")
        L(inner,sub,10,col=C["dim"]).pack(anchor="w")
        Btn(c,"Export →",cmd,bg=color,fg="#07080F" if color==C["accent"] else "#fff",w=130,h=40).pack(side="right",padx=20)

# ═══════════════════════════════════════════════════════
#  PAGE: SETTINGS
# ═══════════════════════════════════════════════════════
def page_settings(pg):
    page_hdr(pg,"Settings","System configuration")
    sc=ctk.CTkScrollableFrame(pg,fg_color="transparent",
        scrollbar_button_color=C["border"],scrollbar_button_hover_color=C["accent"])
    sc.pack(fill="both",expand=True)

    # ── Change Password ──────────────────────────────
    c=Card(sc); c.pack(fill="x",padx=20,pady=12)
    ctk.CTkFrame(c,fg_color=C["accent"],height=3,corner_radius=0).pack(fill="x")
    L(c,"🔐  Change Password",14,bold=True).pack(anchor="w",padx=20,pady=(14,10))
    old_v,new_v,con_v=ctk.StringVar(),ctk.StringVar(),ctk.StringVar()
    for label,var in [("Current Password",old_v),("New Password",new_v),("Confirm New",con_v)]:
        L(c,label,10,col=C["dim"]).pack(anchor="w",padx=20)
        E(c,var=var,pw="•").pack(fill="x",padx=20,pady=(2,8))
    def chpwd():
        cp=one("SELECT password FROM users WHERE username='admin'")[0]
        if old_v.get()!=cp:           toast("Current password wrong","err");  return
        if new_v.get()!=con_v.get():  toast("Passwords don't match","err");   return
        if len(new_v.get())<4:        toast("Min 4 characters","warn");       return
        db("UPDATE users SET password=? WHERE username='admin'",(new_v.get(),))
        toast("Password updated!","ok"); old_v.set(""); new_v.set(""); con_v.set("")
    Btn(c,"Update Password",chpwd,w=180,h=40).pack(anchor="w",padx=20,pady=(0,16))

    # ── Live Price Setting ───────────────────────────
    c2=Card(sc); c2.pack(fill="x",padx=20,pady=8)
    ctk.CTkFrame(c2,fg_color=C["yellow"],height=3,corner_radius=0).pack(fill="x")
    L(c2,"💰  Pricing",14,bold=True).pack(anchor="w",padx=20,pady=(14,10))
    cur_row=ctk.CTkFrame(c2,fg_color=C["card2"],corner_radius=10); cur_row.pack(fill="x",padx=20,pady=(0,10))
    L(cur_row,"Current Rate",10,col=C["dim"]).pack(anchor="w",padx=14,pady=(8,0))
    cur_lbl=L(cur_row,f"₹{RATE_PER_HOUR[0]} / hour",18,bold=True,col=C["yellow"]); cur_lbl.pack(anchor="w",padx=14,pady=(0,8))

    inp_row=ctk.CTkFrame(c2,fg_color="transparent"); inp_row.pack(fill="x",padx=20,pady=(0,8))
    L(inp_row,"New Rate (₹/hr):",11,col=C["dim"]).pack(side="left")
    rate_var=ctk.StringVar(value=str(RATE_PER_HOUR[0]))
    rate_ent=E(inp_row,var=rate_var,w_=110); rate_ent.pack(side="left",padx=(10,10))

    def save_rate():
        try:
            val=int(rate_var.get().strip())
            if val<=0: toast("Rate must be > 0","warn"); return
            if val>9999: toast("Too high","warn"); return
            RATE_PER_HOUR[0]=val
            cur_lbl.configure(text=f"₹{val} / hour")
            if _rate_lbl[0] and _rate_lbl[0].winfo_exists():
                _rate_lbl[0].configure(text=f"₹{val}/hr")
            toast(f"Rate updated to ₹{val}/hr ","ok")
        except ValueError: toast("Enter a valid number","err")

    Btn(inp_row,"Save Rate",save_rate,w=120,h=40,bg=C["yellow"],fg="#07080F").pack(side="left")
    L(c2,"⚠  Applies to all future checkouts.",9,col=C["dim"]).pack(anchor="w",padx=20,pady=(0,14))

    # ── System Info ──────────────────────────────────
    c3=Card(sc); c3.pack(fill="x",padx=20,pady=8)
    ctk.CTkFrame(c3,fg_color=C["blue"],height=3,corner_radius=0).pack(fill="x")
    L(c3,"ℹ  System Info",14,bold=True).pack(anchor="w",padx=20,pady=(14,10))
    total_txn=one("SELECT COUNT(*) FROM parking")[0]
    total_rev=one("SELECT COALESCE(SUM(amount),0) FROM parking WHERE amount IS NOT NULL")[0] or 0
    for label,val in [("Total Transactions",str(total_txn)),
                      ("Total Revenue",f"₹{total_rev:.0f}"),
                      ("Parking Slots",str(TOTAL_SLOTS)),
                      ("EV Slots","2  (P03, P04)"),
                      ("Handicap Slots","2  (P01, P02)"),
                      ("Version","Parkify v5.0")]:
        row=ctk.CTkFrame(c3,fg_color=C["card2"],corner_radius=8); row.pack(fill="x",padx=20,pady=2)
        L(row,label,10,col=C["dim"]).pack(side="left",padx=14,pady=8)
        L(row,val,11,bold=True,col=C["text"]).pack(side="right",padx=14)
    ctk.CTkFrame(c3,fg_color="transparent",height=8).pack()

    # ── Logout ───────────────────────────────────────
    HR(sc)
    def logout():
        stop_anims()
        if _df[0] and _df[0].winfo_exists(): _df[0].destroy()
        _df[0]=None; _cur[0]=None
        _lf.place(relx=0,rely=0,relwidth=1,relheight=1); build_login()
    Btn(sc,"🚪  Logout",logout,bg=C["red"],fg="#fff",w=160,h=42).pack(anchor="w",padx=20,pady=12)

# ═══════════════════════════════════════════════════════
#  RUN
# ═══════════════════════════════════════════════════════
root.mainloop()
