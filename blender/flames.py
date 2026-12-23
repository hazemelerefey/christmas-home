# flame positions shared by lights, props and the app (Blender coords)
import json
sc=[]  # sconces: position on wall, normal
S=[((2.52,2.8,1.78),(0,-1)),((-2.35,2.8,1.78),(0,-1)),((-2.9,-2.35,1.78),(1,0)),((3.1,-.55,1.78),(-1,0)),((3.1,1.80,1.78),(-1,0))]
arms=[(-.105,.115,.155),(.105,.115,.155),(0,.150,.215)]
fl=[]
for (p,n) in S:
    t=(-n[1],n[0])
    for (s,o,z) in arms: fl.append((p[0]+t[0]*s+n[0]*o,p[1]+t[1]*s+n[1]*o,p[2]+z+.035))
mantel=[(.26-.10,2.14,1.26+.335),(.26,2.14,1.26+.40),(.26+.10,2.14,1.26+.335),(.60,2.12,1.26+.165),(.70,2.17,1.26+.215),(.795,2.11,1.26+.135)]
tea=[(.42,1.60,.14+.045),(.66,1.53,.14+.045),(1.52,1.56,.14+.05)]
json.dump(dict(sconces=S,arms=arms,sconce=fl,mantel=mantel,tea=tea),open('/home/user/xmas/build/flames.json','w'))
