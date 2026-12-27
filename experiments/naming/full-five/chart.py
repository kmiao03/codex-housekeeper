"""Render only the aggregate means and paired intervals, with no session data."""
from pathlib import Path
import csv
from html import escape

dst=Path('aggregate')
rows=list(csv.DictReader((dst/'methods.csv').open(encoding='utf8')))
def label(x,y,s,size=14,color='#173d3b',weight=400,anchor='start'):
    elements.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
def line(x,y,x2,y2,color,width=1):
    elements.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')
def dot(x,y,color):
    elements.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="{color}"/>')
def panel(fname,title,caption):
    global elements
    elements=[f'<svg xmlns="http://www.w3.org/2000/svg" width="970" height="502" viewBox="0 0 970 502" role="img"><title>{escape(title)}</title><rect width="100%" height="100%" rx="15" fill="#f6f8f7"/><g font-family="Segoe UI,Arial,sans-serif">']
    label(24,37,title,23,weight=700)
    label(24,64,caption,15)
    diff=fname=='change'
    def pos(v):
        return round(190+560*((v+1.25)/2.5 if diff else (v-1)/4),2)
    for v in ([-1,-.5,0,.5,1] if diff else [1,2,3,4,5]):
        line(pos(v),102,pos(v),460,'#849d97' if v==0 else '#d2dedb',2 if v==0 else 1)
        label(pos(v),485,str(v),anchor='middle')
    if not diff:
        dot(197,87,'#7c568a')
        label(213,92,'Short input')
        dot(347,87,'#08766e')
        label(363,92,'Full input')
    label(940,92,'Change  [95% CI]' if diff else 'Short  →  Full',weight=600,anchor='end')
    for index,row in enumerate(rows):
        y=125+index*45
        label(22,y+5,row['method'],15,weight=600)
        a,b,d,l,h=[float(row[k]) for k in ['old_rescored','full','delta','low','high']]
        if diff:
            color='#a24c21' if d<0 else '#08766e'
            line(pos(l),y,pos(h),y,color,2)
            for v in (l,h):line(pos(v),y-5,pos(v),y+5,color,2)
            dot(pos(d),y,color)
            label(940,y+5,f"{d:+.2f}  [{l:.2f}, {h:.2f}]",anchor='end')
        else:
            line(pos(a),y,pos(b),y,'#a2b7b2',3)
            dot(pos(a),y-2,'#7c568a')
            dot(pos(b),y+2,'#08766e')
            label(940,y+5,f"{a:.2f}  →  {b:.2f}",anchor='end')
    (dst/(fname+'.svg')).write_text('\n'.join(elements+['</g></svg>']),encoding='utf8')
panel('scores','Short and full titles, judged against the same context','Mean usefulness on a 1–5 scale across 30 chats. Three blinded ratings per distinct title.')
panel('change','Does more context improve the title?','Full minus short. Intervals resample chats in pairs. Values to the right of zero favor full context.')
