import struct,os,re
b=open("stock-raw","rb").read()
ph,=struct.unpack_from("<I",b,28); pe,pn=struct.unpack_from("<HH",b,42)
seg=[(v,o,fs) for t,o,v,_,fs,*_ in (struct.unpack_from("<8I",b,ph+i*pe) for i in range(pn)) if t==1]
va=lambda o:next(v+o-so for v,so,fs in seg if so<=o<so+fs); off=lambda a:next((so+a-v for v,so,fs in seg if v<=a<v+fs),None)
got=0
for name in ("lanovo-surface","liblanovo-camshim.so","lanovo-camera","lanovo-asr","lanovo-pryon","lanovo-airplay"):
    full=("payload/api27/"+name).encode()
    for m in re.finditer(re.escape(full),b):
        key=struct.pack("<II",va(m.start()),len(full)); i=b.find(key)
        while i>0:
            p,l=struct.unpack_from("<II",b,i+8); o=off(p)
            if o and b[o:o+4]==b"\x7fELF":
                d=b[o:o+l]; os.makedirs("lnv/internal/parts/payload/api27",exist_ok=True); open("lnv/internal/parts/payload/api27/"+name,"wb").write(d)
                dv="dev-"+name; print(name,l,"same as on display" if os.path.exists(dv) and open(dv,"rb").read()==d else "embedded only"); i=-1; break
            i=b.find(key,i+1)
