"""Generate the illustrated Czech companion with vector diagrams. No network."""
from pathlib import Path
import math,os,re,csv,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from duel import error


W,H=A4
M=39
R=W-M
C=R-M
NAV='#102E36'
INK='#17343D'
TEXT='#233F48'
SUB='#47646C'
TEAL='#006C61'
PALE='#E5F3EB'
MINT='#AEE7BD'
MUT='#B9D7D3'
GOLD='#FFC577'
BROWN='#9C4B13'
AMBER='#FFF0D9'
BLUE='#2B5487'
RED='#A03021'
RULE='#D0DFDC'
OFF='#F5F6F1'
WHITE='#FFFFFF'
PAGES=17
fontroot=Path(os.environ.get('DEJAVU_DIR','/usr/share/fonts/truetype/dejavu'))
for alias,name in [('R','DejaVuSans'),('B','DejaVuSans-Bold'),('M','DejaVuSansMono'),('MB','DejaVuSansMono-Bold')]:
    pdfmetrics.registerFont(TTFont(alias,str(fontroot/(name+'.ttf'))))
def readcsv(name):
    with open('results/'+name+'.csv') as stream:return list(csv.DictReader(stream))
def num(x,prec=2):
    return f'{float(x):,.{prec}f}'.replace(',',' ').replace('.',',')
def col(h):return HexColor(h)
def width(t,font,size):return pdfmetrics.stringWidth(str(t),font,size)
def text(x,y,t,size=10,font='R',color=INK,align='left',limit=None):
    t=str(t)
    span=width(t,font,size)
    if limit is not None:assert span<=limit,(page,t,span,limit)
    x=x-({'left':0,'center':.5,'right':1}[align])*span
    assert x>=0 and x+span<=W+.01 and y+size<H,(page,t,x,y,size,span)
    pdf.setFillColor(col(color));pdf.setFont(font,size)
    pdf.drawString(x,H-y-size*.79,t)
def box(x,y,w,h,tone=OFF,radius=0):
    pdf.setFillColor(col(tone))
    pdf.roundRect(x,H-y-h,w,h,radius,fill=1,stroke=0)
def line(x1,y1,x2,y2,tone=RULE,w=.75):
    pdf.setStrokeColor(col(tone));pdf.setLineWidth(w);pdf.line(x1,H-y1,x2,H-y2)
def circle(x,y,r,stroke,fill=None,w=1):
    pdf.setLineWidth(w);pdf.setStrokeColor(col(stroke))
    if fill:pdf.setFillColor(col(fill))
    pdf.circle(x,H-y,r,fill=int(bool(fill)),stroke=1)
def dot(x,y,r,tone):circle(x,y,r,tone,tone,.1)
def para(x,y,s,w=C,sz=10.4,lead=15.3,tone=TEXT,font='R',bottom=None):
    s=re.sub(r'(?<!\S)([VvKkSsZzUuAaIiOo]) ',r'\1~',s)
    s=s.replace(' %','~%').replace(' °','~°').replace(' kBT','~kBT').replace(' ns','~ns')
    s=re.sub(r'(?<=\d) (?=\d{3}(?!\d))','~',s)
    words=s.split()
    row=''
    for word in words+['']:
        candidate=(row+' '+word).strip()
        if row and (not word or width(candidate.replace('~',' '),font,sz)>w):
            text(x,y,row.replace('~',' '),sz,font,tone,limit=w+.01)
            y+=lead;row=''
        row=(row+' '+word).strip()
    if bottom:assert y<=bottom+.01,(page,'overrun',y,bottom,s)
    return y
def label(x,y,t,tone=TEAL):
    text(x,y,t,9,'MB',tone)
def title(y,s,size=25):
    text(M,y,s,size,'B',NAV,limit=C)
def sub(x,y,s,size=13.2):
    text(x,y,s,size,'B',INK,limit=R-x)
def header(n,topic,heading,lead):
    global page
    page=n
    pdf.bookmarkPage('page'+str(n))
    pdf.addOutlineEntry(heading,'page'+str(n),level=0,closed=False)
    label(M,26,'14   /   '+topic.upper())
    text(R,26,'LET’S BREAK COMPUTER SCIENCE',8.8,'MB',SUB,'right')
    line(M,45,R,45)
    title(62,heading,23.5)
    return para(M,102,lead,sz=11.2,lead=16.5,tone=SUB)
def finish(foot):
    line(M,785,R,785)
    text(M,798,foot,8,'R',SUB,limit=C-61)
    text(R,798,f'{page:02} / {PAGES:02}',8.5,'MB',TEAL,'right')
    pdf.showPage()
def panel(y,h,title_,copy,bg=PALE,sz=10.1):
    box(M,y,C,h,bg,9)
    text(M+15,y+13,title_,11.4,'B',TEAL if bg==PALE else BROWN,limit=C-30)
    para(M+15,y+34,copy,C-30,sz,14.4,bottom=y+h-4)
def table(y,cols,rows,weights,rh=27,sz=9.7,marks=(),fs=8.7):
    starts=[M]
    for v in weights:starts.append(starts[-1]+C*v/sum(weights))
    for j,row in enumerate([cols]+rows):
        hi=j-1 in marks
        box(M,y,C,rh,NAV if j==0 else PALE if hi else (OFF if j%2 else WHITE))
        for i,k in enumerate(row):
            a=starts[i]+8 if i==0 else starts[i+1]-8
            f='B' if j==0 or i==0 or hi else 'R'
            size=fs if j==0 else sz
            text(a,y+(rh-size)*.5,k,size,f,WHITE if j==0 else (TEAL if hi else INK),
                 'left' if i==0 else 'right',starts[i+1]-starts[i]-15)
        y+=rh
    line(M,y,R,y)
    return y
def wheel(x,y,r,n,p,light=False):
    inp=GOLD if light else BROWN
    edge='#63938F' if light else '#83B9AE'
    fixed=MINT if light else TEAL
    ring=WHITE if light else NAV
    circle(x,y,r,edge,w=1.6)
    for k in range(n):
        xx=x+math.sin(2*math.pi*k/n)*r;yy=y-math.cos(2*math.pi*k/n)*r
        if k==p:
            line(x,y,xx,yy,inp,2.2);dot(xx,yy,5,inp)
        else:dot(xx,yy,2.5,fixed)
    dot(x,y,2,ring)
def cover():
    global page
    page=1
    pdf.bookmarkPage('page1');pdf.addOutlineEntry('Verdikt','page1',level=0)
    box(0,0,W,279,NAV)
    label(M,31,'LET’S BREAK COMPUTER SCIENCE   /   POKUS 14',MINT)
    text(R,31,'15. 12. 2026',9,'MB',MUT,'right')
    line(M,53,R,53,'#42636B')
    text(M,79,'Musí mít paměť',32,'B',WHITE)
    text(M,122,'jen dvě polohy?',32,'B',WHITE)
    wheel(472,133,66,8,1,True)
    wheel(472,133,33,4,3,True)
    para(M,202,'Začni tím, co se musí po každém pohybu stát. Teprve potom se ptej, jaká hmota to zvládne a kolik energie bude stát poznat výsledek.',C,12.1,17.4,MUT,bottom=267)
    label(M,306,'TŘI PŘESNÉ HRANICE PRO PŘÍMKY A KRUHY')
    for j,(num_,little,words) in enumerate([('9','přímých os','Dvě z nich sdílejí čas a jednu schůzku.'),('5','kruhů','Čtyři nesou dvojice značek. Pátý určuje čas.'),('6','prvků při šumu','Přesné minimum pro úplný odečet v pásmu na straně 6.')]):
        x=M+j*176
        text(x,334,num_,32,'B',TEAL)
        text(x,379,little,12,'B',INK)
        para(x,401,words,151,9.3,13.4,SUB,bottom=461)
    line(M,462,R,462)
    sub(M,482,'Kde se objeví skutečná výhoda')
    y=para(M,508,'Pět kruhů vynutí ukazatel času. Čistě sinusové jamky při původních mezích na pěti kruzích selžou. Slabá složka o velikosti 1/120 změní tvar pole natolik, že stejných pět kruhů projde. Na stranách 10 až 12 ukazujeme, proč se přesto může vyplatit přidat šestý prvek.',bottom=586)
    panel(597,95,'Podmíněný výsledek po započtení logiky','Při úplném odečtu a šumu η = 0,8 stojí šestice se zkráceným krokem o 4,11 % méně než zkrácená přímá B11. Pro samotný dnešek vyšla v našem ceníku nejlépe kombinace obou tvarů. Její náskok 1,11 % může snadno vymazat klidový odběr.')
    para(M,714,'V balíčku jsou úplné důkazy, výpočty a samostatná česká laboratoř. Reálné odečty Ember pocházejí z dřívějšího výzkumu. Spotřebu navržených zařízení jsme na hardwaru neměřili.',C,9.6,14.1,SUB,bottom=775)
    finish('Geometrie stavů    /    Model, měření a důkaz jsou rozlišeny v každé části.')
def graph():
    y=header(2,'Chování','Co musí hmota rozlišit','Osm míst se opakuje dokola. Kdykoli smíme posunout čas o jeden krok nebo přepnout jedno místo vůči dnešku. Jedinou odpovědí zařízení je „Je teď obsazeno?“')
    assert y<163
    box(M,165,C,91,NAV,10)
    for j in range(8):
        x=M+16+j*(C-24)/8
        box(x,182,51,39,MINT if j<2 else '#30515A',5)
        text(x+25.5,194,'●' if j<2 else '○',12,'B',NAV if j<2 else WHITE,'center')
        text(x+25.5,231,'teď' if not j else '+'+str(j),8.6,'MB',MUT,'center')
    sub(M,276,'Proč pět kruhů')
    para(M,301,'Dnešní a zítřejší místo jsou obsazená. Odtud vede osm úprav, jedna cesta do dalšího okamžiku a jedna z doložené minulosti. Deset různých sousedů potřebuje deset směrů. Kruh má dva. Čtyři kruhy nestačí ani s tisíci polohami.',bottom=368)
    for j in range(5):wheel(M+47+105*j,411,29,4 if j<4 else 8,[0,1,0,3,2][j])
    para(M,456,'Na každém ze čtyř kruhů postupně leží „obě volná“, „jen první“, „obě obsazená“, „jen druhé“. Změna jedné značky vede o jednu sousední polohu. Pátý kruh obíhá osm míst počátku čtení. Tím je mez dosažena.',C,10.1,14.6,bottom=523)
    sub(M,535,'Proč se znovu objeví jedenáct')
    y=para(M,560,'Od téhož středu dosáhneme dvěma kroky 28 dvojic úprav, 16 úprav o okamžik dřív nebo později a dvou bodů v čase. Všech 46 konců je různých. Jediný krok přepne stranu jednoho předělu na přímce nebo jednoho páru protilehlých předělů na sudém kruhu.',bottom=639)
    panel(650,105,'Deset rozlišení dává jen 45 dvojic','Návrat přes tentýž předěl by nás vrátil do výchozího stavu. Na 46 odlišných konců je proto nutných alespoň jedenáct rozlišení. Neurčují počet pohyblivých těles. Pět kruhů řešení Mix má dvanáct fyzických prahů.')
    finish('Úplný důkaz obsahují DUKAZ.md a PET.md. Kroky z historie nevyžadují příkaz pro vracení času.')
def relief_page():
    y=header(4,'Geometrie','Jeden bod se dvěma úlohami','Když se konce přímky nespojí, zkusíme dvě přímky zkřížit. Bod na jejich ploše může jediným sousedním pohybem změnit poslední značku, nebo posunout čas.')
    assert y<165
    data=readcsv('relief'); x0=M+9;top=178;size=14
    box(M,169,242,242,NAV,7)
    root=0
    for i,r in enumerate(data):
        x=x0+(i%16)*size;y=top+(i//16)*size
        special={0:GOLD,int(data[root]['edit']):'#E5C5FD',int(data[root]['tick']):MINT}
        fill=special.get(i,'#416A6D' if r['mark']=='1' else '#21434C')
        box(x,y,size-1,size-1,fill,1.3)
        text(x+6.6,y+3,r['phase'],8.2,'MB' if i in special else 'M',NAV if i in special else WHITE,'center')
    xx=M+260;ww=R-xx
    sub(xx,174,'Jak číst plochu')
    y=para(xx,201,'Číslo p říká, odkud čteme. Poslední značku určí parita x + y + p. Ostatních sedm značek drží sedm krátkých přímek.',ww,10,14.6,bottom=279)
    for j,(tone,copy) in enumerate([(GOLD,'Začínáme v levém horním rohu.'),('#D5A9F2','Vpravo je stejné číslo. Změní se pouze poslední značka.'),('#64BA91','Dolů přibude jedna. Parita se nezmění, protože roste p i poloha.')]):
        yy=282+40*j
        dot(xx+5,yy+5,4.2,tone)
        para(xx+17,yy,copy,ww-17,9.2,12.5,bottom=yy+40)
    sub(M,438,'Devět os je obecné minimum')
    para(M,464,'V konečné soustavě existuje nejvyšší dosažený součet souřadnic. Z takového místa se dá pouze sestupovat. Osm úprav vyžaduje osm směrů. Kdyby bylo os přesně osm, nahoře by mohl být pouze plný nebo prázdný rozvrh. Důkaz po vrstvách pak vynutí sestup bez konce. Konstrukce na ploše ukazuje, že devět os stačí.',C,10.1,14.7,bottom=549)
    para(M,558,'Při omezení na tři, čtyři nebo osm poloh na osu máme obecně meze 9 až 10. U oddělené časové části je deset přesné minimum. U tří poloh jsme vyloučili i sdílení s libovolným počtem pevných značek, pokud se musí rozlišit všechny jejich kombinace s fází.',C,9.8,14.2,SUB,bottom=630)
    panel(646,112,'Konstrukce je důkazem možnosti. V provozu selže.','Plocha vyžaduje 37 prahů a 299 LUT4. Při η = 1 a λ = 0 dosahuje nejhorší chyba odečtu polohy 83,55 %. I když odpustíme všechny záměny zachovávající rozvrh, průměrná chyba rozvrhu činí 82,40 %. Průměrná chyba odpovědi právě teď je 27,33 %.',AMBER)
    finish('DUKAZ.md a KRATKE.md    /    relief16.txt    /    Všech 294 912 přechodů plochy bylo ověřeno.')
def corner_page():
    y=header(3,'Vynucený pohyb','Čas se na pěti kruzích nemůže ohnout','Necháme dvě sousední schůzky běžet stále dokola. Kdyby se ve druhém kroku pohnul jiný prvek než v prvním, vznikl by v prostoru čtvrtý roh čtverce.')
    assert y<163
    box(M,166,224,210,NAV,10)
    x=M+50;xx=M+162
    line(x,317,x,219,MINT,2.4)
    line(x,219,xx,219,MINT,2.4)
    line(x-4,267,x,260,MINT,2)
    line(x+4,267,x,260,MINT,2)
    line(x+54,215,x+61,219,MINT,2)
    line(x+54,223,x+61,219,MINT,2)
    pdf.setDash(4,4);line(x,317,xx,317,GOLD,1.8);line(xx,317,xx,219,GOLD,1.8);pdf.setDash()
    for a,b,tag,dy in [(x,317,'Předtím',15),(x,219,'Teď',-24),(xx,219,'Potom',-24)]:
        dot(a,b,5,MINT);text(a,b+dy,tag,10.6,'B',WHITE,'center')
    dot(xx,317,14,NAV);circle(xx,317,13,GOLD,w=1.5)
    text(xx,310,'?',14,'B',GOLD,'center')
    text(xx,344,'Společný bod',9,'B',GOLD,'center')
    x=M+247
    sub(x,170,'Devět možností z každé strany',12.6)
    para(x,194,'Přes přítomnost už jedna cesta vede. Co zbývá na ostatních devět směrů? Dole jsou všechny přípustné rozvrhy. Dnešek je vždy vlevo.',R-x,9.3,13.2,bottom=248)
    for j in [0,1]:
        a=x+140*j
        text(a,252,['Z dřívějšího','Z pozdějšího'][j],9,'B',SUB)
        mark=[6,129][j]
        for i,v in enumerate([mark^(1<<k) for k in range(8)]+[[12,192][j]]):
            for k in range(8):
                box(a+14*k,271+11.7*i,12,7.4,TEAL if (v>>k)&1 else '#D6E4DF',1)
    sub(M,401,'Žádný rozvrh není v obou sloupcích')
    para(M,427,'Čtvrtý roh by musel být sousedem obou bodů. Protože všechny směry už mají předepsaný význam, musel by nést dvě různé budoucnosti. Proto se oba posuny musejí odehrát na stejné ose. U dvou sousedních schůzek to platí při každém dalším kroku. Počet poloh tohoto kruhu je násobek osmi.',C,10.1,14.7,bottom=505)
    sub(M,512,'Zbývají čtyři dvojice')
    para(M,537,'Podél nalezeného kruhu se počet schůzek nemění. Všech osm ostatních směrů proto mění obsazenost. Když obejdeme čtverec dvou úprav, protilehlé strany musejí přepínat stejné místo. Z toho vychází, že každý z dalších čtyř kruhů střídá právě dvě místa. Obě úpravy se musejí za oběh objevit suděkrát.',C,10.1,14.4,bottom=622)
    panel(636,117,'Výsledek platí i pro delší kruhy a pro různé podoby rozvrhu','Čtyři délky jsou dělitelné čtyřmi, pátá osmi. K získání této struktury jsme potřebovali jen úlohu a omezení pohybu. Při celkovém okně 260 kBT a šumu η = 1 už nejbližší potřebná dvojice na pěti kruzích dává chybu aspoň 1,592 × 10⁻⁹. Tepelné pootočení smíme při této dolní mezi dokonce znát.')
    finish('PET.md    /    Kontrola čtvrtého rohu v laboratoři platí pro 192 z 256 rozvrhů.')
def theorem_page():
    y=header(6,'Mez bez předepsaného ukazatele','Kdy šest prvků opravdu stačí','Co když dáme přímkám volnost zvolit si význam všech poloh? Stačí správně určit rozvrh. Uznáme i záměnu dvou fyzických poloh se stejnou budoucností.')
    assert y<164
    box(M,164,C,131,NAV,9)
    text(M+16,179,'0,995  ≤  η  ≤  1,007',23,'B',MINT)
    para(M+16,218,'V tomto pásmu není jediný pevný odečet celé budoucnosti dost spolehlivý na žádném počtu popsaných přímek. Pět kruhů též nestačí. Pět čtyřpolohových kruhů a jedna přímá dvojice už projdou. Minimum je šest.',C-32,10.7,15.2,WHITE,bottom=285)
    sub(M,317,'Odkud se bere omezení')
    para(M,343,'Na devíti osách je potřeba alespoň dvanáct předělů. Při nejrovnoměrnějším rozdělení mají tři osy dva předěly, šest po jednom. Součet čtverců 18 už v ideálních středech při η = 1 překročí rozpočet. Po započtení tepla zůstanou v pásmu jen možnosti s jedenácti nebo dvanácti přímými dvojicemi.',C,10,14.4,bottom=420)
    para(M,425,'Každý rozvrh má osm úprav a většinou i dva sousedy v čase. I se skrytou historií vyjde v průměru aspoň 9,9765625 potřebných sousedů. U každé dvojice započteme jen chyby v úzkém pásu mezi nimi a daleko od všech ostatních předělů. Ani po tomto omezení přímky neprojdou.',C,10,14.4,bottom=505)
    table(515,['Zkouška jediného odečtu','Šum η','Mez chyby'],[
        ['Všechny popsané přímky','0,995','> 1 × 10⁻⁹'],
        ['Všechny popsané přímky','1,000','> 1,2 × 10⁻⁹'],
        ['C4 při přesném natočení','1,000','< 7,76 × 10⁻¹⁰'],
        ['C4 při přesném natočení','1,007','< 9,95 × 10⁻¹⁰']],[2.5,.9,1.6],23.5,9.4,(2,3))
    para(M,650,'Podmínky jsou nezávislé prvky v tepelné rovnováze, stejné celkové okno, omezená tuhost a nezávislá gaussovská chyba každé složky. Na přímce jsou rozteče pravidelné, jamky na jedné ose souměrné a stejné. Polohu měříme přímo, u krajních bodů se signál nasytí. Kruhy jsou pravidelné.',C,9.7,13.8,SUB,bottom=722)
    para(M,727,'Změna tvaru dráhy, délky měření nebo rozsahu dotazu může výsledek obrátit.',C,9.7,14,TEAL,'B',bottom=772)
    finish('PRIMKY.md    /    Racionální kontrola mezí na přímkách a celočíselný odhad pro C4 s 8 192 úseky.')
def noise_plot(top):
    box(M,top,C,224,OFF,8)
    x=lambda v:M+49+(C-74)*(v-.9)/.2
    y=lambda v:top+16+(1-(math.log10(v)+14)/9)*147
    box(x(.995),top+16,x(1.007)-x(.995),147,'#D6EBD8')
    for p in [-14,-12,-9,-7,-5]:
        yy=y(10.**p)
        text(M+39,yy-3.4,'1e'+str(p),8.4,'M',RED if p==-9 else SUB,'right')
        if p==-9:pdf.setDash(4,3)
        line(x(.9),yy,x(1.1),yy,RED if p==-9 else RULE,1 if p==-9 else .65)
        pdf.setDash()
    for v in [.9,.95,1.,1.05,1.1]:
        text(x(v),top+172,num(v,2),8.5,'M',SUB,'center')
        if v==1:line(x(v),top+16,x(v),top+163,'#A7BEBC',.75)
    for j,(d,tone,desc) in enumerate([('B11',BLUE,'Přímka  B11'),('C4',TEAL,'Čtyři polohy  C4'),('Arc11',BROWN,'Dva póly  Arc11')]):
        q=pdf.beginPath()
        for i in range(101):
            eta=.9+.002*i
            tx=x(eta);ty=y(error(d,50.,eta))
            assert top<ty<top+165,(d,ty)
            (q.lineTo if i else q.moveTo)(tx,H-ty)
        pdf.setStrokeColor(col(tone));pdf.setLineWidth(2.1);pdf.drawPath(q,stroke=1,fill=0)
        dot(x(1.),y(error(d,50.,1.)),3.3,tone)
        xx=M+23+157*j
        line(xx,top+202,xx+16,top+202,tone,2.4)
        text(xx+22,top+197,desc,9,'B',tone,limit=140)
def read_page():
    y=header(5,'Rozlišitelnost','Malý posun, velký rozdíl','Měříme jednou celou ustálenou polohu. Všem dáváme stejný rozpočet signálu, stejné limity tuhosti a stejný šum η na každou měřenou složku. Na grafu je výška bariéry 50 kBT.')
    assert y<158
    noise_plot(164)
    para(M,400,'Vodorovně roste šum η. Svislá osa je logaritmus pravděpodobnosti chyby. Přerušovaná čára vyznačuje požadavek 10⁻⁹. Zelené pásmo vysvětluje další strana. Body označují η = 1.',C,9.3,13.4,SUB,bottom=447)
    table(456,['Dráha','Chyba při η = 1','Mez η','Odchylka při η = 1'],[
       ['B11, přímá','1,922 × 10⁻⁹','0,98086','bez úhlu'],
       ['C4, čtyři polohy','7,709 × 10⁻¹⁰','1,00731','1,05°'],
       ['Arc11, dva póly','4,746 × 10⁻¹¹','1,07122','15,96°']],[1.6,1.3,1.,1.5],27,9.7,(1,))
    sub(M,584,'Přímce jsme dovolili i jiné tvary důlků')
    para(M,608,'Pod danou mezí tuhosti nemůže symetrický důlek udržet částici těsněji než odpovídající parabolická jamka. Ani s libovolným rozdělením amplitud mezi jedenáct přímek pak neklesne chyba úplného odečtu B11 při η = 1 pod 1,6648 × 10⁻⁹.',C,10.2,14.7,bottom=672)
    para(M,683,'Na oblouku se malé pootočení u pólu projeví v průmětu až ve druhém řádu. Tím se dá zlepšit i čtení dvou stavů. Tato výhoda je vykoupena delší cestou a citlivostí na způsob vedení. Geometrie dráhy je stejně důležitá jako počet poloh.',C,10.2,14.7,bottom=766)
    finish('DRAHY.md    /    strict_read.csv    /    Mez pro B11 předpokládá přímý odečet se saturací na koncích.')
def prices_page():
    y=header(7,'Pohon a cena','Vítěz záleží na podmínkách','Všem čtyřem sestavám dovolíme stejný největší sklon, tuhost, sílu a délku impulzu 1,571 ns. Měříme jedenáct složek a používáme jedenáct prahů. Za pohyb platíme podle délky skutečné dráhy.')
    assert y<166
    box(M,173,C,102,NAV,9)
    for j,(tag,val,txt) in enumerate([('B11','11 přímek','47 LUT4'),('C4','5 kruhů + 1 osa','37 LUT4'),('Arc11','11 oblouků','47 LUT4'),('Ring11','11 kruhů','31 LUT4')]):
        x=M+16+j*127
        text(x,191,tag,15.2,'B',MINT)
        text(x,219,val,9.5,'R',WHITE)
        text(x,241,txt,9.3,'MB',GOLD)
    sub(M,296,'Když každý další průchod stojí třetinu prvního')
    para(M,321,'Tuto cenu označujeme λ = ⅓. Vyčerpáme shodný rozpočet 550 kBT na připnutí. U Ring11 lze obě polohy vyměnit krokem stále stejným směrem. Druhý průchod ale sníží dostupnou výšku bariéry na 37,5 kBT. Překročí tím povolenou chybovost při držení.',bottom=392)
    bills=readcsv('duel')
    def item(name,eta,adaptive):
        row=next(r for r in bills if r['design']==name and float(r['lam'])==1/3 and float(r['eta'])==eta and float(r['angle'])==0 and (r['adaptive']=='True')==adaptive)
        return num(float(row['total'])/1000) if row['ok']=='True' else ('únik' if float(row['saddle_hi'])>1e-9 else 'odečet')
    table(403,['Sestava','Pevně, η = 0,8','Pevně, η = 1','Plynule, η = 1'],
          [[d,item(d,.8,False),item(d,1.,False),item(d,1.,True)] for d in ['B11','C4','Arc11','Ring11']],
          [1.,1.5,1.3,1.5],26,9.6,(1,))
    para(M,545,'V tisících kBT na příkaz. Slovo místo čísla označuje první nesplněnou podmínku. Při plynulém měření se účtuje potřebná doba integrace, včetně prodloužení u B11.',C,9.2,13.2,SUB,bottom=590)
    panel(599,92,'Kde výsledek přestane platit','Při η = 1 vyřadí C4 chyba natočení 1,1°. Pokud je další sedlo zdarma a čas čtení lze měnit, zvítězí Ring11. Když se každé sedlo platí celé a η = 0,8, vyhraje při pevném čtení B11.',AMBER)
    para(M,710,'Při η = 0,8 a λ = ⅓ vymaže výhodu C4 proti B11 dodatečných 3,55 × 10⁻¹⁷ J na požadavek. I drobný rozdíl v klidovém odběru může rozhodnout. Neznámé položky musí změřit prototyp.',C,9.5,13.8,SUB,bottom=769)
    finish('duel.csv a duel_cross.csv    /    V ceně je pohon, elektronika, dva odečty, zachycení i reference.')
def wide_page():
    y=header(8,'Širší srovnání','Co se ztratí při počítání prvků','V prvním modelu dostal každý prvek jeden díl připnutí bez limitu maximální tuhosti. Posun trval 1 ns. Částici po pulzu zachytilo nejbližší dno. To je volnější podmínka než na předchozí straně.')
    assert y<170
    rows=[]
    for r in readcsv('summary'):
        if r['protocol']!='full':continue
        d=r['design']
        q=next(rec for rec in readcsv('geometry') if rec['design']==d)
        phys=next(rec for rec in readcsv('physics') if rec['design']==d and rec['rule']=='pin')
        rows.append(['Reliéf' if d=='Relief' else d,q['elements'],r['thresholds'],r['LUT4'],num(phys['signal_noise_limit'],4),
                     num(float(r['model_cost_kBT'])/1000,1) if r['passed']=='True' else 'mimo mez'])
    table(178,['Návrh','Prvky','Prahy','LUT4','Mez η','Tis. kBT'],rows,[1.15,.84,.83,.8,.99,1.23],25.3,9.6,(6,))
    para(M,445,'Pevná doba čtení, λ = 0, η = 0,8. Mez η platí pro odečet. Nedokládá bezpečné držení nebo pohyb. P3, P4 a P8 používají pro čas postupně obvody 3 × 3, 4 × 2 a 8 × 2.',C,9.4,13.5,SUB,bottom=498)
    sub(M,505,'Kde se mění nejlevnější vyhovující řešení')
    para(M,529,'Při λ = 0 vede Mix do η = 0,90530. Pak C4 do 1,04280. Při λ = 1, kdy každé sedlo stojí samostatně, vede P3 do 0,80491, potom B11 do 0,98086. Při ještě vyšším šumu nevyhoví žádný z těchto devíti návrhů. Delší placený odečet výsledek opět mění.',C,10.3,14.9,bottom=606)
    panel(615,97,'Kam se podělo původních 31 LUT4?','Vlastní zařízení z pokusu 13 se znovu vešlo do 31 LUT4 a 11 klopných obvodů. Zde mají všichni navíc rozhraní pro fyzické snímače, odmítnutí a směrové požadavky. Proto má srovnatelná B11 v této tabulce 47 LUT4.')
    para(M,731,'Cena logiky využívá i změny výstupů vážené počtem připojených vstupů. Z počtu LUT samotného spotřebu nelze vyčíst.',C,9.2,13.5,SUB,bottom=775)
    finish('MODEL.md    /    results/summary.csv    /    Přesné průsečíky a mezní hodnoty jsou ve frontiers.csv.')
def thermal_page():
    y=header(9,'Tepelná zkouška','Jak daleko se smí těleso zatoulat?','Na vrcholu mezi dvěma důlky se ještě může vrátit. Uvažujme ztrátu už při prvním dotyku tohoto vrcholu, nebo až po dosažení sousedního dna. Rozdíl dokáže změnit pořadí.')
    assert y<165
    box(M,169,C,157,OFF,8)
    x0=M+39;span=C-78;low=292
    seen=pdf.beginPath()
    for i in range(361):
        u=i/360
        x=x0+span*u
        yy=low-81*math.sin(math.pi*u)**2
        (seen.lineTo if i else seen.moveTo)(x,H-yy)
    pdf.setStrokeColor(col(TEAL));pdf.setLineWidth(2.6);pdf.drawPath(seen,stroke=1,fill=0)
    pdf.setDash(3,3);line(W/2,212,W/2,low,'#9DADAB');pdf.setDash()
    dot(x0,low,5,TEAL);dot(W/2,211,5,BROWN);dot(x0+span,low,5,BLUE)
    text(W/2,184,'Sedlo',10.5,'B',BROWN,'center')
    text(x0,305,'Výchozí dno',8.9,'B',TEAL,'center')
    text(x0+span-10,305,'Sousední dno',8.9,'B',BLUE,'center')
    sub(M,350,'Nepovolíme libovolně prudké stěny')
    para(M,375,'U sinusové jamky vyžaduje kratší rozteč při stejné hloubce větší tuhost. Srovnejme nejmenší potřebnou tuhost s přímou B11 při výšce 50 kBT. Rozsah dovolíme libovolně přerozdělit mezi jednotlivé prvky. Samotné držení má vydržet sekundu s chybou nejvýš 10⁻⁹.',C,10.1,14.7,bottom=447)
    groups=readcsv('material_limits')
    def item(name,event):
        row=next(r for r in groups if r['design']==name and r['event']==event)
        return num((float(row['lower_cap'])+float(row['sufficient_cap']))/2,4)+'×'
    table(452,['Uspořádání','Až sousední minimum','Už první sedlo'],
          [[d,item(d,'minimum'),item(d,'saddle')] for d in ['B11','P3','C4','Mix','Rotor']],
          [1.12,1.66,1.38],24,9.5,(3,))
    para(M,611,'U Mixu s přerozdělenými roztečemi vychází při stejném limitu tuhosti jako u B11 riziko dosažení sousedního dna 5,93 × 10⁻¹⁰. Riziko prvního dotyku sedla je 1,186 × 10⁻⁹. Druhý požadavek při stejné tuhosti nesplní ani po dalším přerozdělení.',C,10.1,14.5,bottom=678)
    panel(685,79,'Délka impulzu nestačí k určení rychlosti','V základním režimu vychází konzervativní doba pro zachycení u Mixu do 184 ns a u B11 do 385 ns. K tomu patří řízení, ustálení a vlastní čtení.',AMBER,9.9)
    finish('ZACHYCENI.md    /    Meze pro sinusové důlky jsou odvozené bez předpokladu exponenciálního úniku.')
def material_page():
    y=header(10,'Dvanáct předělů','Kolik dovolí sama látka','Na přímkách potřebujeme jedenáct rozhraní mezi polohami. Jakmile mají být dvě z nich za sebou, musíme jich mít aspoň dvanáct. Změna tvaru okolí odebere jednu potřebnou možnost.')
    assert y<165
    box(M,165,204,174,NAV,8)
    x=M+42
    for j in range(3):
        yy=210+j*44
        line(x,yy,x+105,yy,'#7FA8A5',1)
        if j:line(x,yy-44,x,yy,MUT,1);line(x+105,yy-44,x+105,yy,MUT,1)
    for X,Y,U,V in [(x,298,x+105,298),(x+105,298,x+105,210),(x+105,210,x,210),(x,210,x,254)]:
        line(X,Y,U,V,MINT,2.5)
    for xx,yy,t in [(x,298,'X'),(x+105,298,'Y'),(x+105,254,'Q'),(x+105,210,'Z'),(x,210,'W'),(x,254,'?')]:
        dot(xx,yy,12,GOLD if t=='?' else MINT)
        text(xx,yy-4.1,t,10,'B',NAV,'center')
    label(M+14,176,'TŘI PATRA',MUT)
    x=M+222
    sub(x,171,'Dva nároky na stejnou polohu',12.1)
    para(x,198,'Devět samostatných předělů a dva za sebou vytvoří tři patra. Na kraji má bod deset sousedů, uprostřed jedenáct. Čas a osm úprav u vhodného rozvrhu potřebují deset různých směrů.',R-x,9.7,14.4,bottom=269)
    para(x,270,'Když čas vede podél kraje X → Y, pokračuje nutně přes Q k protějšímu okraji Z. Návrat z W pak vynutí dva různé rozvrhy na místě otazníku.',R-x,9.7,14.4,bottom=341)
    para(M,353,'Ani přesun času do prostředního patra nestačí. Dvě úpravy vedoucí na okraj vyřadí po dvou posunech dva různé sousedy tam, kde smí chybět jediný. Na deseti přímkách proto vychází nejmenší možný součet čtverců počtu předělů 8 × 1 + 2 × 4 = 16.',C,10.1,14.6,bottom=423)
    sub(M,432,'Zvedneme společný strop sklonu i křivosti')
    table(462,['Dosažitelný počet','Tvar jamky','Ještě nelze','Už lze'],[
        ['Pět s kruhy','Sinus','1,00412×','1,00413×'],
        ['Pět s kruhy','Volný','0,89763×','0,89764×'],
        ['Deset přímek','Sinus','1,25108×','1,25109×'],
        ['Deset přímek','Volný','1,06829×','1,06830×']],[1.55,1.08,1.09,1.05],24,9.7,(1,3))
    para(M,596,'Při pevném okně 260, šumu 0,70 a sekundě klidu. Čtení, první sedlo i pohyb mají každý limit 10⁻⁹. Pulz nejvýš 1,12 ns při stejné maximální síle. Volný tvar znamená souměrnou jamku s rostoucí energií od dna k sedlu. Rozteče na každé dráze jsou pravidelné.',C,9.8,14.1,SUB,bottom=664)
    panel(673,89,'Proč jde vyloučit celou rodinu profilů','Síla od dna i od sedla smí růst jen omezeně. V každém bodě tedy známe její největší možnou hodnotu. Ani integrál této nejpříznivější síly při původních mezích na deseti přímkách nestačí.',PALE,9.8)
    finish('REZY.md    /    HMOTA.md    /    TVAR.md    /    Racionální a celočíselné kontroly obou stran.')
def field_page():
    y=header(11,'Úprava pole','Slabá vlna změní výsledek','Pětice kruhů má společnou rozteč 0,921 referenční vzdálenosti. Přidáme druhou prostorovou složku s třetinovou periodou a opačným znaménkem. Má jen 1/120 původní amplitudy.')
    assert y<162
    x=.8481691282
    box(M,161,C,205,NAV,8)
    label(M+17,176,'SÍLA NA CESTĚ OD DNA K SEDLU',MINT)
    text(R-17,176,'Maximální síla',9,'B',GOLD,'right')
    pdf.setDash(3,3)
    line(M+20,202,R-20,202,GOLD,.7)
    pdf.setDash()
    line(M+20,331,R-20,331,SUB,1)
    for j,(a,h) in enumerate([(5280/119,44/119),(50*x,0)]):
        pts=pdf.beginPath()
        for i in range(301):
            v=math.pi*i/300
            f=(a*math.sin(v)-3*h*math.sin(3*v))/(50*math.sqrt(x))
            (pts.lineTo if i else pts.moveTo)(M+20+(C-40)*i/300,H-331+129*f)
        if j:pdf.setDash(5,3)
        pdf.setStrokeColor(col(GOLD if j else MINT));pdf.setLineWidth(1.7 if j else 2.8)
        pdf.drawPath(pts,stroke=1,fill=0)
        pdf.setDash()
    text(M+20,341,'Dno',9,'B',WHITE)
    text(R-20,341,'Sedlo',9,'B',WHITE,'right')
    text(W/2,305,'Čistý sinus je vyznačen přerušovaně',9,'R',GOLD,'center')
    para(M,381,'Plocha pod křivkou je výška bariéry. Čistý sinus vyčerpá mez tuhosti dřív, než využije všechnu dovolenou sílu. Příměs přesune sklon ke středu dráhy. Bariéra vzroste ze 42,41 na 44 kBT. Využijeme 98,76 % dovolené síly a 96,78 % tuhosti.',C,10.1,14.5,bottom=446)
    table(457,['Zkouška na pěti kruzích','Co sledujeme','Mez chyby'],[
        ['Sinus, stejná rozteč','Držení','≥ 1,482 × 10⁻⁹'],
        ['Příměs, šum 0,80','Příkaz','≤ 8,780 × 10⁻¹⁰'],
        ['Obě amplitudy ±1 %, šum 0,79','Příkaz','≤ 8,966 × 10⁻¹⁰'],
        ['O 4 % delší pohon','Zachycení','≥ 1,187 × 10⁻⁹'],
        ['Snímač mimo o 5°, šum 0,70','Jeden předěl','≥ 1,991 × 10⁻⁹']],[2.25,1.14,1.28],24.5,9.4,(1,2))
    para(M,620,'Příkaz zahrnuje dvě úplná měření, první dotyk sedla za sekundu klidu a pohyb včetně návratu. Prodloužený pulz vyřadí návrh i při dokonalém snímači. Platí pro tlumenou difuzi s ustálením uvnitř důlku, pevným vedením a správnými povely.',C,9.8,14.2,bottom=682)
    panel(688,76,'Jiná cena se může skrývat v samotném zdroji','Opačné příspěvky k výšce jamky se odečtou. Za jejich vytvoření platíme obě absolutní velikosti. Na připnutí tak potřebujeme 507,05 z dostupných 550 kBT.',AMBER,9.8)
    finish('TVAR.md    /    wave.py a wavefront.py    /    Každý číselný výrok v tabulce je jednostranná mez.')
def shorter_page():
    y=header(12,'Návrat k ceně','Proč se vyplatil šestý prvek','Stejné napěťové okno určuje, kolik signálu máme k dispozici. Není povinné ho využít celé. Dáme tedy tutéž možnost zkrátit krok přímé referenci i čtyřpolohovým kruhům.')
    assert y<163
    src=json.loads(Path('results/compact.json').read_text())
    price=json.loads(Path('results/wave_cost.json').read_text())
    b,c=[r['full_signal_cost'] for r in src['cases']]
    table(167,['Zkouška při šumu 0,8','Prvky','LUT4','Příkaz nejvýš','Cena v kBT'],[
        ['B11, kratší dráha','11','47','2,674 × 10⁻¹⁰',num(b,1)],
        ['C4, kratší dráha','6','37','6,392 × 10⁻¹⁰',num(c,1)],
        ['Mix, společný povel','5','34','8,780 × 10⁻¹⁰',num(price['shared_total'],1)]],
        [1.73,.63,.58,1.25,1.08],28,9.5,(1,))
    para(M,297,'Pulz má 1,12 ns. Šestice i přímá B11 mají rozteč 0,943 a bariéru 44,5 kBT. Platí za celé okno, i když je nevyužijí. Mix si ponechá výhodu tvaru ze dvou vln. Všechny tři splní i jeden společný rozpočet chyb 10⁻⁹ na příkaz.',C,10.1,14.7,bottom=364)
    sub(M,374,'Kdy se změní pořadí podle ceny zdroje?')
    box(M,403,C,139,OFF,8)
    u=lambda v:M+20+(C-40)*(v-7000)/2500
    v1=src['Mix_beats_compact6_below']
    v2=src['Mix_cannot_beat_compact6_above']
    v3=src['second_field']
    for l,r,t in [(7000,v1,TEAL),(v1,v2,GOLD),(v2,9500,BLUE)]:
        box(u(l),459,u(r)-u(l),18,t)
    for v in [v1,v2]:
        line(u(v),445,u(v),479,INK,.7)
        text(u(v),428,num(v,0),10,'MB',INK,'center')
    line(u(v3),454,u(v3),489,INK,1)
    text(u(v3),494,'Model 8 737',9.2,'B',INK,'center')
    text(u(7000),434,'Vede pětice',9.3,'B',TEAL)
    text(u(9500),434,'Vede šestice',9.3,'B',BLUE,'right')
    text(u(7000),516,'Příplatek za druhý zdroj v kBT na příkaz',9,'R',SUB)
    para(M,557,'Pod 7 821 kBT pětice v tomto uspořádání vyhrává. Nad 8 502,23 už šestici nedohoní ani jiným rozdělením roztečí při stejném řízení. Uvnitř oranžového intervalu zůstává možnost lepšího návrhu. V modelu platíme druhé reference, spínání, zatížení a podporu sedel.',C,10.1,14.6,bottom=628)
    panel(640,96,'O 4,11 % levnější než přímá B11 při stejných cenách','Náskok šestice vůči přímé referenci vymaže dodatečná rozdílová spotřeba přibližně 3,76 × 10⁻¹⁷ J na požadavek při 300 K. Se samostatnými povely pro druhé pole by pětice prohrála i s přímou B11.',PALE,9.9)
    para(M,750,'Jde o model nákladů se stejným snímačovým rozhraním. Spotřebu musí ověřit měření.',C,9.4,12.5,SUB,'B',bottom=778)
    finish('TVAR.md    /    compact.py    /    Ceny zahrnují odečty, rozhodnutí, zátěže i pohyb.')
def selection_page():
    y=header(13,'Výběr místa','Když natočení doručí dotaz','Kolik práce udělá samotné umístění předmětů? Podívejme se na polohu, která současně drží čas a vede signál ke správné značce. Místo výpočtu součtu se složí dvě otočení.')
    assert y<162
    box(M,166,224,225,NAV,10)
    x=M+112;yy=278
    for j in range(8):
        xx=x+81*math.sin(math.pi*j/4)
        y=yy-81*math.cos(math.pi*j/4)
        fill=MINT if j==0 else GOLD if j==3 else '#34545A'
        if j in (0,3):line(x,yy,xx,y,fill,3.8)
        dot(xx,y,17,fill)
        text(xx,y-5.3,j,11,'MB',NAV if j in (0,3) else WHITE,'center')
    dot(x,yy,21,NAV);circle(x,yy,21,GOLD,w=1.5)
    text(x,yy-5.6,'+3',12,'MB',GOLD,'center')
    xx=M+245;w=R-xx
    sub(xx,176,'Osm pevných přijímačů')
    para(xx,204,'Vstup „za tři kroky“ míří na třetí místo od přítomnosti. Po otočení o jeden krok tentýž vstup zasáhne čtvrtý přijímač. Systém nemusí vracet číslo natočení.',w,10,14.7,bottom=289)
    para(xx,294,'Všem povolíme číst jen potřebná místa. Za tuto změnu platíme i u B11. Čas postupuje také u prázdného a plného rozvrhu, protože jejich rozpoznání by vyžadovalo další pozorování.',w,10,14.7,bottom=390)
    sub(M,419,'Rozhoduje odběr nezasažených přijímačů')
    para(M,446,'Pevná doba měření, η = 0,8 a λ = 0. Elektronickému výběru vévodí Rotor s osmi pevnými značkami a úhlovým ukazatelem. Sektor4 místo čtení úhlu zaměří jeden z osmi přijímačů. Značky ukládá po dvojicích na čtyřech kruzích.',C,10.1,14.5,bottom=508)
    for j,(name,val,tone) in enumerate([('Sektor4, spí sedm',152.7655,TEAL),('Rotor',180.4126,BLUE),('Sektor4, bdí všech osm',245.3211,BROWN)]):
        y=529+28*j
        text(M,y,name,9.6,'B',INK,limit=150)
        box(M+157,y+1,287*val/250,10.5,tone,3.5)
        text(R,y,num(val,2),9.6,'MB',tone,'right')
    para(M,621,'Tisíce kBT na příkaz. Čtyřpolohové řešení vyhraje, pokud každý nezasažený přijímač stojí méně než 29,87 % energie aktivního. Při nulovém odběru nečinných přijímačů je o 15,32 % levnější než Rotor. Při plném o 35,98 % dražší.',C,9.8,14.1,SUB,bottom=682)
    panel(686,78,'Co tento nápad vyřadí','Při prostupnosti 80 %, neaktivních okrajích po 2° a čtyřnásobném tření je riziko zásahu a odečtu 5,24 × 10⁻⁹. Nižší cena už nepomůže.',AMBER)
    finish('VYBER.md    /    Rozvaděč je fyzikální návrh. Jeho přenos ani odběr jsme na prototypu nezměřili.')
def focus_page():
    y=header(14,'Místní odečet','Kolik měření stačí na dnešek?','Nejdřív zjistíme, odkud číst. Po pohybu odečteme jedinou značku pro dnešek. Při úpravě se předem podíváme i na měněné místo, pokud jeho poloha určuje směr pohybu.')
    assert y<165
    data=[r for r in readcsv('focus_best') if r['adaptive']=='False' and float(r['eta'])==1 and float(r['lam'])==1/3 and float(r['deg'])==0]
    best=next(r for r in data if r['design']=='BQ')
    tour=list(map(int,best['positions'].split()))
    box(M,169,C,123,NAV,10)
    label(M+16,184,'ČAS NA KRUHU A PŘÍMCE    /    OSM PO SOBĚ JDOUCÍCH POLOH',MINT)
    for i,v in enumerate(tour):
        x=M+31+63*i
        wheel(x,234,15,4,[0,1,3,2].index(v&3),True)
        line(x+24,219,x+24,249,MUT,1.3)
        dot(x+24,219 if v>=4 else 249,4.2,GOLD)
        dot(x+24,249 if v>=4 else 219,2.4,MUT)
        text(x+9,264,i,10,'MB',WHITE,'center')
    para(M,309,'Celý oběh střídá pootočení kruhu o čtvrt otáčky a přesun mezi konci přímky. Vždy se pohne jediný z obou prvků. Kruh se nikdy nemusí vracet. Čas postupuje také u prázdného a plného rozvrhu, protože se nedíváme na všechna místa.',C,10.1,14.4,bottom=374)
    sub(M,381,'Každému návrhu dovolíme zvolit vlastní oběh')
    para(M,404,'První písmeno určuje značky, druhé pohyb času. B jsou přímé dvojice. Q sdružuje značky do čtyřpolohových kruhů, pro čas používá kruh a dvojici nahoře. Při η = 1 a λ = ⅓ mají všechny tyto sestavy jedenáct instalovaných prahů.',C,10,14.4,bottom=462)
    rows=[]
    for r in data:
        if r['design'] in ('BB','BQ','QQ'):
            rows.append([r['design'],r['units'],r['actuators'],r['lut4'],num(r['thresholds_used'],2),num(float(r['union'])*1.e10,3),num(float(r['nominal'])/1000)])
    table(471,['Tvar','Prvků','Směrů','LUT4','Čtení','Riziko × 10¹⁰','Tis. kBT'],rows,[.7,.73,.75,.66,.72,1.25,1.1],24,9.3,(1,),8.3)
    para(M,578,'Čtení udává průměr použitých prahů při devíti stejně častých příkazech. Na riziko přidělujeme společnou mez 10⁻⁹ pro oba odečty, držení a pohyb dohromady. V ceně je krátké zachycení tří znamének času i každého povolení směru.',C,9.5,13.7,SUB,bottom=642)
    panel(649,112,'BQ vede o 1,11 %. To je jen 8,10 × 10⁻¹⁸ J na příkaz.','Stačí rozdílová spotřeba v této výši a výhoda je pryč. Při ceně jednoho směru pod 347,89 kBT vítězí BB. Při ceně nad 1 826,56 kBT vítězí QQ. Mezi těmito hodnotami je nejlevnější kombinace BQ. Ostatní ceny jsme neměnili.')
    finish('OBEH.md    /    16 fyzikálních variant, 9 způsobů zapojení, 117 mapovaných obvodů a 12 oběhů.')
def demand_page():
    y=header(15,'Provoz','Co rozhodne při stejném šumu','Všech šestnáct sestav ponecháme beze změny. Dovolíme jen jinou četnost a pořadí příkazů. Každá sestava musí zvládnout i ten nejméně častý požadavek.')
    assert y<162
    slices=[r for r in readcsv('demand_ranges') if float(r['lam'])==1/3]
    label(M,172,'PODÍL ČASOVÝCH KROKŮ MEZI PŘÍKAZY')
    xx=M+114
    def x(p):return xx+(R-xx)*float(p)
    for j in range(5):
        t=x(j/4);line(t,210,t,342,RULE,.7)
        text(t,196,str(25*j)+' %',8.4,'MB',SUB,'center' if j<4 else 'right')
    for j,(key,label_) in enumerate([('alternating','Časté střídání'),('iid','Nezávislé'),('bursts','Dlouhé úseky')]):
        a=216+j*43
        text(M,a+10,label_,9.5,'B',INK,limit=108)
        for r in slices:
            if r['mode']!=key:continue
            u,v=x(r['lo']),x(r['hi'])
            tone=TEAL if r['design']=='BQ' else BROWN if r['tour']=='3' else BLUE
            box(u,a,v-u,30,tone)
            text((u+v)/2,a+10,r['design']+' · '+r['tour'],9.6,'MB',WHITE,'center')
    pdf.setDash(2.5,2.5);line(x(.38),210,x(.38),342,NAV,1.4);pdf.setDash()
    text(x(.38),347,'38 %',9,'MB',INK,'center')
    para(M,372,'Číslo je zvolený oběh času. Při stejných 38 % časových kroků vyhrává u nezávislých příkazů sestava QQ. Při dlouhých sériích vítězí BQ. Rozdíl mezi souvislými úseky a střídáním vzniká i přepínáním na rozhraní mezi příkazy.',C,10.1,14.5,bottom=438)
    sub(M,442,'Když každý další příkaz vybíráme nezávisle')
    rows=[]
    for r in readcsv('demand_cases'):
        if r['mode']!='iid' or float(r['lam'])!=1/3 or float(r['p']) not in [1/9,.5,.9]:continue
        rows.append([num(100*float(r['p']))+' %']+[num(float(r[key])/1000,2) for key in ('BB','BQ','QQ')]+[num(100*float(r['gain_vs_BB']))+' %'])
    table(472,['Podíl času','BB','BQ','QQ','Úspora vůči BB'],rows,[1.15,.85,.85,.85,1.4],24.5,9.6,(2,))
    para(M,584,'Ceny v tisících kBT na příkaz. Výchozí polohy i různá místa úprav mají rovnoměrné rozdělení, η = 1 a λ = ⅓. Součet započtených rizik musí být nejvýše 10⁻⁹. Nezapočítali jsme neznámou poruchovost řídicí elektroniky.',C,9.6,13.8,SUB,bottom=646)
    panel(653,108,'Když všechna sedla stojí stejně, vítězí přímé dvojice','Při λ = 1 vyjde v tomto modelu nejlevněji BB na celém rozsahu četností i jejich střídání. Citlivost na provoz má smysl zkoumat společně s cenou vytváření dalších stabilních poloh.',AMBER)
    finish('OBEH.md    /    demand.py    /    Dolní obálka nákladů v závislosti na četnosti i pořadí příkazů.')
def network_page():
    y=header(16,'Větvení','Stačila by jedna částice?','Co když se v každé jamce může dráha rozvětvit? Dovolíme zrnku cestovat po pevné síti. Každá jamka teď znamená celý rozvrh. Jediným příkazem projdeme jeden průchod, případně zůstaneme stát.')
    assert y<164
    box(M,170,232,218,NAV,9)
    cx,cy=M+116,279
    def badge(x,y,v,tone):
        box(x-20,y-8,40,16,tone,4)
        for k in range(8):dot(x+(k-3.5)*4.3,y,1.65,NAV if v>>k&1 else '#83ACAB')
    for i in range(10):
        v=3^(1<<i) if i<8 else [129,6][i-8]
        theta=(i+1)*math.pi/5
        x=cx+88*math.sin(theta);w=cy-86*math.cos(theta)
        tone=MINT if i<8 else GOLD if i==8 else MUT
        if i==9:pdf.setDash(3,3)
        line(cx,cy,x,w,tone,1.2);pdf.setDash()
        badge(x,w,v,tone)
    badge(cx,cy,3,WHITE)
    xx=M+253
    sub(xx,177,'Osm úprav a dva směry času')
    para(xx,204,'Ve středu jsou obsazena dvě sousední místa. Dnešek je vždy vlevo. Zeleně jsou zobrazeny úpravy, oranžově cesta k dalšímu dni. Přerušovaná cesta přichází z minulosti.',R-xx,9.6,14,bottom=282)
    para(xx,290,'V celém kalendáři potřebujeme alespoň 256 jamek a 1 277 různých průchodů. V jediné rovině by se mimo jamky musely křížit alespoň 713krát. Ve třech rozměrech lze cesty oddělit.',R-xx,9.6,14,bottom=382)
    sub(M,410,'Složitost přešla do tvaru krajiny')
    para(M,436,'Uvažujme stejně dlouhé větve s referenční délkou. Když každý další průchod stojí třetinu prvního, rozpočet 550 kBT stačí na výšku bariéry jen 1,29 kBT. Pravděpodobnost dosažení některého vrcholu během sekundy přesáhne 99,9999 %.',C,10.2,14.8,bottom=504)
    table(513,['Cena dalšího průchodu','Výška v kBT','Riziko za 1 s','Držení'],[
         ['Společný zdroj','50,000','≤ 1,50 × 10⁻¹³','vyhoví'],
         ['0,95 %','41,914','≤ 4,08 × 10⁻¹⁰','vyhoví'],
         ['1,00 %','39,971','≥ 2,71 × 10⁻⁹','selže']],[2.,1.15,1.42,.84],24.4,9.4,(1,))
    para(M,623,'Jde o sinusové průchody s rovnovážnou výchozí polohou. Při skutečném přepnutí by se musela jedna ze sousedních cest vybrat a ostatní dočasně uzavřít.',C,9.5,13.7,SUB,bottom=667)
    panel(673,89,'Zkusili jsme každé jamce přiřadit vlastní čidlo','V tomto návrhu stojí obsluha ještě před pohybem 6,28 milionu kBT. K ovládání 2 302 směrů jsme potřebovali celkem 2 964 LUT4 v sedmnácti blocích. Každý typ bloku jsme umístili a propojili samostatně.',AMBER,9.7)
    finish('CASTICE.md    /    Výsledek platí pro pevné cesty mezi dvěma jamkami bez dalších výhybek po cestě.')
def evidence_page():
    y=header(17,'Kontroly','Co už víme ze skutečného čipu','Prahy nastavíme na prvním čipu Ember a přeneseme beze změny na druhý. Bereme rovnoměrně rozložené cíle. Z každé adresy pochází šestnáct časově blízkých odečtů.')
    assert y<155
    tab=[]
    for r in readcsv('ember'):
        if r['chip']!='2':continue
        tab.append([r['q'],r['errors']+' / '+r['n'],num(100*float(r['worst']))+' %',r['hit_groups']+' / '+r['groups']])
    table(167,['Polohy','Chybné odečty','Nejhorší poloha','Zasažené adresy'],tab,[.85,1.40,1.6,1.45],26,9.7,(3,))
    para(M,314,'Nula chyb na malém souboru nepotvrzuje spolehlivost jedna ku miliardě. U osmi hladin selhalo 75 z 2 176 odečtů. Tato data vypovídají o čtení vodivosti. Neříkají nic o energii navrženého pohonu nebo chybě úhlových prvků.',C,10.1,14.6,bottom=381)
    label(M,394,'CO JSME MOHLI OVĚŘIT LOKÁLNĚ')
    for j,(val,description) in enumerate([('737 280','kontrol příkazů v devíti geometrických návrzích'),('142 × 3','mapovaných návrhů a bloků, každý se třemi rozmístěními'),('180 661','ověřených kroků ve třech důkazech vyloučení krátkých os'),('108 000','dalších rozdělení fyzických roztečí v numerické kontrole')]):
        y=426+28*j;text(M,y,val,11,'MB',TEAL);text(M+100,y,description,9.5,'R',INK,limit=C-100)
    line(M,540,R,540)
    sub(M,560,'Další měření, které by změnilo závěr')
    para(M,588,'U téhož materiálu změřit tvar potenciálu, rozptyl odečtu, rozdělení dosažených poloh po impulzu a energii ze stejného napájecího rozhraní včetně klidového příkonu. U rozvaděče navíc změřit ztráty a přeslechy ve všech 64 kombinacích natočení a vstupu.',C,10.1,14.6,bottom=655)
    panel(664,81,'Otevři hmota.html ze stažené složky','Laboratoř funguje bez připojení. README.md obsahuje postup spuštění kódu. Zdroj odečtů je Anjiang Wei a kol., PBA, ICCAD 2023. Licence je v adresáři ember.')
    para(M,755,'Z malého kalendáře nelze odvodit procento nevyužitého výkonu datacenter.',C,9.2,12.5,SUB,'B',bottom=776)
    finish('Lokální výzkumný balíček    /    14-state-geometry    /    15. prosince 2026')
def generate():
    global pdf
    pdf=Canvas('experiment-14.pdf',pagesize=A4,invariant=1,pageCompression=1)
    pdf.setTitle('Musí mít paměť jen dvě polohy? | Pokus 14')
    pdf.setAuthor('Let’s break computer science')
    pdf.setSubject('Kalendář odvozený z pohybu, energie a šumu')
    for fn in [cover,graph,corner_page,relief_page,read_page,theorem_page,prices_page,wide_page,thermal_page,material_page,field_page,shorter_page,selection_page,focus_page,demand_page,network_page,evidence_page]:fn()
    pdf.save()
if __name__=='__main__':generate()
