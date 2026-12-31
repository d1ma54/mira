import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; R=[]
for t in b.GetTracks():
    if t.GetClass()!='PCB_TRACK': continue
    s,e=t.GetStart(),t.GetEnd(); dx,dy=abs(mm(e.x-s.x)),abs(mm(e.y-s.y))
    if min(dx,dy)>.05: R.append((round(mm(t.GetLength()),2),t.GetNetname().split('/')[-1][:24],t.GetLayerName(),round(mm(s.x),2),round(mm(s.y),2),round(mm(e.x),2),round(mm(e.y),2),round(math.degrees(math.atan2(dy,dx)))))
R.sort(reverse=True); print(sys.argv[1],'slanted',len(R),'sum',round(sum(r[0] for r in R),1),'longer than 0.7:',sum(r[0]>.7 for r in R))
for r in R:
    if r[0]>.7: print('  ',*r)
