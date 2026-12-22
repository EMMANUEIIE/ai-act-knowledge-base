"""Prépare les 5 extraits de docs/ à partir du PDF consolidé officiel de l'AI Act (EUR-Lex, en français).

Usage : python3 outils/preparer_pdf.py <pdf_consolide> <dossier_de_sortie>
Dépendances : pypdf, pdftotext (poppler).

Les numéros de pages ci-dessous valent pour la version du 27.7.2026 (CELEX 02024R1689-20260727).
Pour une autre version, les mettre à jour : le script s'arrête si un article attendu manque.

Césures : dans le PDF officiel, un mot coupé en fin de ligne porte un trait d'union invisible
(U+00AD) que n8n supprime à la lecture. Le script le fait lire comme « ¬ » (texte sous-jacent
seulement, l'aspect des pages ne change pas). Le nœud Code de n8n recolle ensuite les mots.
"""
import os,re,subprocess,sys,pypdf
from pypdf.generic import StreamObject,NameObject
SRC=sys.argv[1]; OUT=os.path.join(sys.argv[2],'')
txt=subprocess.run(['pdftotext','-layout',SRC,'-'],capture_output=True,text=True).stdout.replace('\u00ad\n','').split('\f')
def heads(p):
    L=[l.strip() for l in txt[p-1].split('\n')]; o=[]
    for i,l in enumerate(L):
        if re.fullmatch(r'Article (premier|\d+( (bis|ter|quater|quinquies))?)|ANNEXE [IVX]+',l):
            n=[]
            for x in L[i+1:]:
                if not x or x.startswith('▼'):
                    if n: break
                    continue
                if re.match(r'\d+\.\s|Aux fins',x): break
                n.append(x)
            t=re.sub(r'\s+',' ',' '.join(n)).replace('\u00ad ','').replace('\u00ad','')
            o.append((l,t[:150]))
    return o
def key(h): return h.replace('premier','1')
R=lambda a,b:list(range(a,b+1))
F={
'AI_Act_Overview.pdf':("Objet, champ d'application, définitions, entrée en vigueur et calendrier (art. 1-4 bis, 111-113)",R(1,13)+R(124,127),['1','2','3','4','4 bis','111','112','113'],[]),
'AI_Act_Risk_Classification.pdf':("Classification des risques (art. 5, 6, 7, annexes I, II, III)",R(13,20)+R(128,133),['5','6','7'],['I','II','III']),
'AI_Act_High_Risk_Obligations.pdf':("Obligations des systèmes d'IA à haut risque et évaluation de la conformité (art. 8-27, 40-49, annexes IV-VIII)",R(20,40)+R(49,59)+R(134,142),[str(i) for i in R(8,27)+R(40,49)],['IV','V','VI','VII','VIII']),
'AI_Act_Transparency_Requirements.pdf':("Obligations de transparence (art. 50 et 52)",R(59,62),['50','52'],[]),
'AI_Act_Penalties_Enforcement.pdf':("Gouvernance, contrôle de l'application et sanctions (art. 64-70, 74-94, 99-101)",R(79,86)+R(90,112)+R(115,120),[str(i) for i in R(64,70)+R(74,94)+R(99,101)]+['75 bis','75 ter','75 quater','75 quinquies'],[]),
}
r=pypdf.PdfReader(SRC)
vus=set(); marques=0
for p in r.pages:
    for ref in (p['/Resources'].get('/Font') or {}).values():
        police=ref.get_object()
        if id(police) in vus or '/ToUnicode' not in police: continue
        vus.add(id(police))
        table=police['/ToUnicode'].get_data()
        neuve,n=re.subn(rb'(<[0-9A-Fa-f]+>\s*)<00AD>',rb'\1<00AC>',table,flags=re.I)
        if n:
            flux=StreamObject(); flux.set_data(neuve); police[NameObject('/ToUnicode')]=flux; marques+=n
assert marques,'aucune césure trouvée : vérifier le PDF source'
for f,(title,pages,arts,ann) in F.items():
    w=pypdf.PdfWriter()
    for p in pages: w.add_page(r.pages[p-1])
    want={'Article '+a for a in arts}|{'ANNEXE '+a for a in ann}; got=set()
    for i,p in enumerate(pages):
        for h,t in heads(p):
            if key(h) in want and key(h) not in got:
                got.add(key(h)); w.add_outline_item(f'{h} – {t}'.strip(' –'),i)
    assert got==want,(f,want-got)
    w.add_metadata({'/Title':'Règlement (UE) 2024/1689 – '+title,'/Author':'Office des publications de l’Union européenne (extrait)','/Subject':'Extrait de la version consolidée du 27.7.2026 (CELEX 02024R1689-20260727), intégrant le règlement (UE) 2026/1744'})
    w.compress_identical_objects(remove_unreferenced=True)
    w.write(OUT+f); print(f,len(pages))
