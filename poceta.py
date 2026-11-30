# Poceta agua lluvia - Cabaña Suesca. Modelo paramétrico (mm).
# Genera: poceta.ifc (IFC4) y visor/index.html (WebGL propio, sin librerías).
import json, math, uuid, os

# ---------------- PARÁMETROS (mm) ----------------
Z_CUELLO     = 300    # columna cuadrada de 30 cm (30/11)
ALTO_POCETA  = round((800-450)*0.6)   # -40 % (30/11): 210
ALTO_TOTAL   = Z_CUELLO + ALTO_POCETA  # 660
LADO_POCETA  = 300    # lado exterior arriba (30/11: antes 400)
GRAVA_BAJO_BORDE = 15 # grava de río grande hasta 1,5 cm bajo el borde
LADO_BASE    = 160    # columna cuadrada 16 cm (30/11)
LADO_CUELLO  = 160    # sección en el cruce (30/11: antes 100)
ESP_PARED    = 30     # espesor perpendicular de la pared de la poceta
FONDO_LADO   = 120    # fondo plano interior
TUBO_D       = 48.3   # PVC sanitaria 1 1/2"
TUBO_SALIDA  = 300    # tramo horizontal después del codo
TUBO_Z_SAL   = -200   # profundidad del codo
REJ_D, REJ_E = 100, 8                  # plato de la rejilla
REJ_CUERPO_D, REJ_CUERPO_L = 60, 40
VAR_D        = 6.35   # varilla 1/4"
VAR_OFF      = 50     # distancia del eje a cada varilla (x e y)
VAR_Z0 = 30           # sin pedestal (30/11): arranca con 3 cm de recubrimiento

# ---------------- GEOMETRÍA DERIVADA ----------------
pend = (LADO_POCETA/2 - LADO_CUELLO/2) / (ALTO_TOTAL - Z_CUELLO)      # horiz/vert poceta
off_h = ESP_PARED * math.sqrt(1 + pend**2)
int_top = LADO_POCETA/2 - off_h
z_fondo = ALTO_TOTAL - (int_top - FONDO_LADO/2) / pend
pend_col = (LADO_BASE/2 - LADO_CUELLO/2) / Z_CUELLO
VAR_Z1 = round(z_fondo - 25)

def quad(a, b, c, d): return [a, b, c, a, c, d]

def sq(z, h): return [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)]

def frustum(z0, h0, z1, h1):
    A, B = sq(z0, h0), sq(z1, h1); t = []
    t += quad(A[3], A[2], A[1], A[0]); t += quad(*B)
    for i in range(4):
        j = (i + 1) % 4; t += quad(A[i], A[j], B[j], B[i])
    return t

def box(x0, y0, z0, x1, y1, z1):
    p = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    t = []
    for a,b,c,d in f: t += quad(p[a],p[b],p[c],p[d])
    return t

def cyl(p0, p1, r, n=20):
    p0, p1 = list(p0), list(p1)
    ax = [p1[i]-p0[i] for i in range(3)]; L = math.sqrt(sum(v*v for v in ax)); ax = [v/L for v in ax]
    u = [0,0,1] if abs(ax[2]) < .9 else [1,0,0]
    v1 = [ax[1]*u[2]-ax[2]*u[1], ax[2]*u[0]-ax[0]*u[2], ax[0]*u[1]-ax[1]*u[0]]
    m = math.sqrt(sum(v*v for v in v1)); v1 = [v/m for v in v1]
    v2 = [ax[1]*v1[2]-ax[2]*v1[1], ax[2]*v1[0]-ax[0]*v1[2], ax[0]*v1[1]-ax[1]*v1[0]]
    ring = lambda c: [tuple(c[k] + r*(math.cos(2*math.pi*i/n)*v1[k] + math.sin(2*math.pi*i/n)*v2[k]) for k in range(3)) for i in range(n)]
    A, B = ring(p0), ring(p1); t = []
    for i in range(n):
        j = (i+1) % n
        t += quad(A[i], A[j], B[j], B[i])
        t += [tuple(p0), A[j], A[i]]; t += [tuple(p1), B[i], B[j]]
    return t

def poceta():  # columna + poceta en un solo sólido (una fundida)
    B, O_bot, O_top = sq(0, LADO_BASE/2), sq(Z_CUELLO, LADO_CUELLO/2), sq(ALTO_TOTAL, LADO_POCETA/2)
    I_top, I_bot = sq(ALTO_TOTAL, int_top), sq(z_fondo, FONDO_LADO/2)
    t = quad(B[3], B[2], B[1], B[0]) + quad(*I_bot)
    for i in range(4):
        j = (i+1) % 4
        t += quad(B[i], B[j], O_bot[j], O_bot[i])              # columna
        t += quad(O_bot[i], O_bot[j], O_top[j], O_top[i])      # cara exterior poceta
        t += quad(O_top[i], O_top[j], I_top[j], I_top[i])      # corona
        t += quad(I_top[i], I_top[j], I_bot[j], I_bot[i])      # cara interior
    return t

def piedra(c, r, n=6, m=8):
    rx, ry, rz = r
    P = lambda i, j: (c[0]+rx*math.sin(math.pi*i/n)*math.cos(2*math.pi*j/m), c[1]+ry*math.sin(math.pi*i/n)*math.sin(2*math.pi*j/m), c[2]+rz*math.cos(math.pi*i/n))
    t = []
    for i in range(n):
        for j in range(m):
            a, b, cc, d = P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1)
            t += [a, b, cc] if i < n-1 else [a, b, cc]
            if 0 < i: t += [a, cc, d]
    return t

import random
random.seed(7)
zg = ALTO_TOTAL - GRAVA_BAJO_BORDE
hg = int_top - pend*GRAVA_BAJO_BORDE
grava_t = [] 
z0g = z_fondo + 8
grava_t += [tuple(v) for v in []]
grava_t = frustum(z0g, FONDO_LADO/2 + pend*8 - 3, zg, hg - 3)
for k in range(22):
    rr = random.uniform(18, 30)
    x, y = random.uniform(-hg+rr, hg-rr), random.uniform(-hg+rr, hg-rr)
    grava_t += piedra((x, y, zg + rr*0.15), (rr, rr*random.uniform(.7, 1), rr*.6))

# Tubo: de la rejilla al codo y salida (+x, por confirmar)
z_tubo_top = z_fondo - REJ_CUERPO_L
piezas = [
 dict(cod="POC", nom="Poceta y columna (una fundida)", mat="Concreto", t=poceta(),
      info={"Lado arriba": f"{LADO_POCETA} mm", "Lado cuello": f"{LADO_CUELLO} mm", "Alto poceta": f"{ALTO_TOTAL-Z_CUELLO} mm", "Lado base columna": f"{LADO_BASE} mm", "Cuello a": f"{Z_CUELLO} mm",
            "Pared": f"{ESP_PARED} mm", "Fondo plano": f"{FONDO_LADO}×{FONDO_LADO} mm a {z_fondo:.0f} mm",
            "Volumen agua al borde": f"{(ALTO_TOTAL-z_fondo)/3*((2*int_top)**2+FONDO_LADO**2+2*int_top*FONDO_LADO)/1e6:.1f} L"}),
 dict(cod="GRA", nom="Grava de río grande", mat="Grava", t=grava_t,
      info={"Tamaño": "1 1/2\" a 2 1/2\" (40-60 mm)", "Nivel": f"{GRAVA_BAJO_BORDE} mm bajo el borde",
            "Volumen": f"{(zg-z0g)/3*((2*hg)**2+(FONDO_LADO+2*pend*8)**2+2*hg*(FONDO_LADO+2*pend*8))/1e6:.1f} L"}),
 dict(cod="REJ", nom="Rejilla metálica", mat="Metal", t=cyl((0,0,z_fondo),(0,0,z_fondo+REJ_E),REJ_D/2)+cyl((0,0,z_tubo_top),(0,0,z_fondo),REJ_CUERPO_D/2),
      info={"Plato": f"Ø{REJ_D} mm", "Salida": "1 1/2\""}),
 dict(cod="TUB", nom="Tubo PVC sanitaria 1 1/2\"", mat="PVC",
      t=cyl((0,0,z_tubo_top),(0,0,TUBO_Z_SAL),TUBO_D/2)+cyl((0,0,TUBO_Z_SAL),(TUBO_SALIDA,0,TUBO_Z_SAL),TUBO_D/2),
      info={"Diámetro ext.": f"{TUBO_D} mm", "Vertical": f"{z_tubo_top-TUBO_Z_SAL:.0f} mm", "Horizontal": f"{TUBO_SALIDA} mm (dirección por confirmar)"}),
]
for k,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
    piezas.append(dict(cod=f"VAR{k+1}", nom="Varilla 1/4\"", mat="Hierro",
        t=cyl((sx*VAR_OFF,sy*VAR_OFF,VAR_Z0),(sx*VAR_OFF,sy*VAR_OFF,VAR_Z1),VAR_D/2,10),
        info={"Largo": f"{VAR_Z1-VAR_Z0} mm", "Recubrimiento en cuello": f"{LADO_CUELLO/2-VAR_OFF-VAR_D/2:.0f} mm"}))

# ---------------- REVISIÓN ----------------
rev = []
def half_ext(z):  # semi-lado exterior del concreto a la altura z
    if z <= Z_CUELLO: return LADO_BASE/2 - pend_col*z
    return LADO_CUELLO/2 + pend*(z - Z_CUELLO)
for z in range(0, VAR_Z1+1, 10):
    c = half_ext(z) - VAR_OFF - VAR_D/2
    if c < 10: rev.append(f"Varilla con recubrimiento {c:.0f} mm a z={z}")
gap = math.hypot(VAR_OFF, VAR_OFF) - TUBO_D/2 - VAR_D/2
if gap < 10: rev.append(f"Varilla a {gap:.0f} mm del tubo")
if VAR_Z1 + 10 > z_fondo: rev.append("Varilla entra a la cavidad")
if REJ_D > FONDO_LADO: rev.append("Rejilla no cabe en el fondo")
pared_cuello = (LADO_CUELLO - TUBO_D)/2
resumen = {"z_fondo": round(z_fondo), "int_lado_arriba": round(2*int_top), "pared_cuello_mm": round(pared_cuello,1),
           "luz_varilla_tubo_mm": round(gap,1), "choques": rev or ["Sin choques"]}
print(json.dumps(resumen, ensure_ascii=False, indent=1))

# ---------------- IFC4 ----------------
def gid():
    c = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"; n = uuid.uuid4().int; s = ""
    for _ in range(22): s = c[n % 64] + s; n //= 64
    return s
L = []; nid = [0]
def e(txt): nid[0] += 1; L.append(f"#{nid[0]}={txt};"); return f"#{nid[0]}"
pt = lambda p: e(f"IFCCARTESIANPOINT(({p[0]:.2f},{p[1]:.2f},{p[2]:.2f}))")
org = pt((0,0,0)); zd = e("IFCDIRECTION((0.,0.,1.))"); xd = e("IFCDIRECTION((1.,0.,0.))")
ax = e(f"IFCAXIS2PLACEMENT3D({org},{zd},{xd})")
ctx = e(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,{ax},$)")
mm = e("IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.)"); un = e(f"IFCUNITASSIGNMENT(({mm}))")
proj = e(f"IFCPROJECT('{gid()}',$,'Suesca - Poceta',$,$,$,$,({ctx}),{un})")
lp = e(f"IFCLOCALPLACEMENT($,{ax})")
site = e(f"IFCSITE('{gid()}',$,'Lote',$,$,{lp},$,$,.ELEMENT.,$,$,$,$,$)")
e(f"IFCRELAGGREGATES('{gid()}',$,$,$,{proj},({site}))")
els = []
for p in piezas:
    ptsmap = {}; faces = []
    tr = p["t"]
    for i in range(0, len(tr), 3):
        ids = []
        for v in tr[i:i+3]:
            k = tuple(round(c, 2) for c in v)
            if k not in ptsmap: ptsmap[k] = pt(k)
            ids.append(ptsmap[k])
        if len(set(ids)) < 3: continue
        lpoly = e(f"IFCPOLYLOOP(({','.join(ids)}))"); fb = e(f"IFCFACEOUTERBOUND({lpoly},.T.)")
        faces.append(e(f"IFCFACE(({fb}))"))
    sh = e(f"IFCCLOSEDSHELL(({','.join(faces)}))"); br = e(f"IFCFACETEDBREP({sh})")
    rep = e(f"IFCSHAPEREPRESENTATION({ctx},'Body','Brep',({br}))"); ps = e(f"IFCPRODUCTDEFINITIONSHAPE($,$,({rep}))")
    cls = {"Grava":"IFCBUILDINGELEMENTPROXY","Concreto":"IFCBUILDINGELEMENTPROXY","Metal":"IFCFLOWTERMINAL","PVC":"IFCFLOWSEGMENT","Hierro":"IFCREINFORCINGBAR"}[p["mat"]]
    if cls == "IFCREINFORCINGBAR":
        el = e(f"IFCREINFORCINGBAR('{gid()}',$,'{p['cod']}','{p['nom']}',$,{lp},{ps},$,$,6.35,$,$,$,.MAIN.,$)")
    elif cls == "IFCBUILDINGELEMENTPROXY":
        el = e(f"IFCBUILDINGELEMENTPROXY('{gid()}',$,'{p['cod']}','{p['nom']}',$,{lp},{ps},$,$)")
    else:
        el = e(f"{cls}('{gid()}',$,'{p['cod']}','{p['nom']}',$,{lp},{ps},$)")
    props = [e(f"IFCPROPERTYSINGLEVALUE('{k}',$,IFCLABEL('{v}'),$)") for k, v in list(p["info"].items()) + [("Material", p["mat"])]]
    pset = e(f"IFCPROPERTYSET('{gid()}',$,'Andres_Pieza',$,({','.join(props)}))")
    e(f"IFCRELDEFINESBYPROPERTIES('{gid()}',$,$,$,({el}),{pset})")
    els.append(el)
e(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{gid()}',$,$,$,({','.join(els)}),{site})")
hdr = "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');\nFILE_NAME('poceta.ifc','2026-11-30T12:00:00',(''),(''),'','','');\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
base = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(base, "poceta.ifc"), "w").write(hdr + "\n".join(L) + "\nENDSEC;\nEND-ISO-10303-21;\n")

# ---------------- VISOR ----------------
data = [dict(cod=p["cod"], nom=p["nom"], mat=p["mat"], info=p["info"],
             v=[round(c, 1) for tri in p["t"] for c in (tri[0], tri[2], -tri[1])]) for p in piezas]
tpl = open(os.path.join(base, "visor_tpl.html")).read()
os.makedirs(os.path.join(base, "visor"), exist_ok=True)
open(os.path.join(base, "visor", "index.html"), "w").write(tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))))
