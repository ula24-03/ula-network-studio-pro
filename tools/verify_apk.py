#!/usr/bin/env python3
"""Verify the produced APK archive, signature, AXML and basic DEX structure.
Does not execute ART, replace apksigner, or claim an on-device installation."""
import hashlib,json,struct,sys,zipfile,zlib
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
u16=lambda b,o:struct.unpack_from("<H",b,o)[0]
u32=lambda b,o:struct.unpack_from("<I",b,o)[0]
u64=lambda b,o:struct.unpack_from("<Q",b,o)[0]
def unpack_lp(b,o=0):
 n=u32(b,o);assert o+4+n<=len(b);return b[o+4:o+4+n],o+4+n
def seq(b):
 out=[];o=0
 while o<len(b):v,o=unpack_lp(b,o);out.append(v)
 assert o==len(b);return out
def digest(sections):
 d=[]
 for a in sections:
  for i in range(0,len(a),1048576):
   p=a[i:i+1048576];d.append(hashlib.sha256(bytes([165])+struct.pack("<I",len(p))+p).digest())
 return hashlib.sha256(bytes([90])+struct.pack("<I",len(d))+b"".join(d)).digest()
def signverify(raw):
 e=raw.rfind(b"PK\x05\x06");assert e>=0 and e+22+u16(raw,e+20)==len(raw)
 cd=u32(raw,e+16);assert raw[cd-16:cd]==b"APK Sig Block 42"
 l=u64(raw,cd-24);off=cd-l-8;assert u64(raw,off)==l
 cursor=off+8;v2=None
 while cursor<cd-24:
  n=u64(raw,cursor);assert n>=4 and cursor+8+n<=cd-24;idx=u32(raw,cursor+8)
  if idx==0x7109871a:v2=raw[cursor+12:cursor+8+n]
  cursor+=8+n
 assert cursor==cd-24 and v2
 signers=seq(seq(v2)[0]);assert len(signers)==1
 signer=seq(signers[0]);assert len(signer)==3
 signed,sigs,public=signer;digests,certs,attrs=seq(signed);assert not attrs
 cert=x509.load_der_x509_certificate(seq(certs)[0]);key=cert.public_key()
 assert public==key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
 sig=seq(sigs)[0];d=seq(digests)[0];assert u32(sig,0)==u32(d,0)==0x0103
 sigbytes,o=unpack_lp(sig,4);assert o==len(sig)
 key.verify(sigbytes,signed,padding.PKCS1v15(),hashes.SHA256())
 stored,o=unpack_lp(d,4);assert o==len(d)
 eocd=bytearray(raw[e:]);struct.pack_into("<I",eocd,16,off)
 assert stored==digest([raw[:off],raw[cd:e],eocd]),"APK content digest mismatch"
 return cert.subject.rfc4514_string(),hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest()
def read_uleb(b,o):
 n=0
 for k in range(5):
  x=b[o];o+=1;n|=(x&127)<<(7*k)
  if not x&128:return n,o
 raise ValueError("ULEB too long")
def verify_dex(b):
 assert b[:8]==b"dex\n035\0";assert u32(b,8)==zlib.adler32(b[12:])&0xffffffff
 assert b[12:32]==hashlib.sha1(b[32:]).digest()
 assert u32(b,32)==len(b) and u32(b,36)==112 and u32(b,40)==0x12345678
 h=struct.unpack_from("<20I",b,32);_,_,_,_,_,mapoff,ns,so,nt,to,np,po,nf,fo,nm,mo,nc,co,ds,do=h
 assert nc==1 and ds+do==len(b) and all(off%4==0 for off in [so,to,po,mo,co,do,mapoff])
 strings=[]
 for i in range(ns):
  off=u32(b,so+4*i);l,o=read_uleb(b,off);s=b[o:b.index(0,o)].decode("utf8");assert len(s)==l;strings.append(s)
 assert strings==sorted(strings)
 typeids=[u32(b,to+i*4) for i in range(nt)];assert typeids==sorted(set(typeids))
 types=[strings[x] for x in typeids];protos=[]
 for i in range(np):
  short,r,p=struct.unpack_from("<III",b,po+i*12);params=tuple(u16(b,p+4+2*j) for j in range(u32(b,p))) if p else ();protos.append((r,params))
 assert protos==sorted(protos)
 methods=[struct.unpack_from("<HHI",b,mo+i*8) for i in range(nm)]
 assert methods==sorted(methods,key=lambda m:(m[0],m[2],m[1]))
 c,flags,super_,interfaces,src,ann,cld,static=struct.unpack_from("<8I",b,co)
 assert types[c]=="Luz/ula/networkstudio/pro/MainActivity;" and types[super_]=="Landroid/app/Activity;"
 assert interfaces==ann==static==0
 o=cld;counts=[]
 for _ in range(4):n,o=read_uleb(b,o);counts.append(n)
 assert counts==[0,0,1,1]
 declared=[]
 for j in range(2):
  mid,o=read_uleb(b,o);fl,o=read_uleb(b,o);code,o=read_uleb(b,o)
  assert code%4==0 and mid<nm and methods[mid][0]==c
  regs,ins,outs,tries,debug,words=struct.unpack_from("<HHHHII",b,code);assert regs>=ins and tries==debug==0
  start=code+16;end=start+2*words;assert end<=len(b)
  insns=[u16(b,start+2*i) for i in range(words)];i=0
  while i<len(insns):
   op=insns[i]&255
   if op in [0x70,0x6e,0x6f]:
    assert i+2<len(insns)
    method=insns[i+1];assert method<nm;argc=insns[i]>>12
    rr=insns[i+2];reg=[rr&15,(rr>>4)&15,(rr>>8)&15,(rr>>12)&15,(insns[i]>>8)&15][:argc]
    assert all(r<regs for r in reg)
    assert argc==len(protos[methods[method][1]][1])+1 and argc<=outs
    i+=3
   elif op in [0x1a,0x22,0x13]:assert i+1<len(insns);i+=2
   elif op==0x14:assert i+2<len(insns);i+=3
   elif op in [0x0e,0x0c,0x12]:i+=1
   else:raise AssertionError(f"unexpected opcode {op:#x}")
  assert i==words and insns[-1]==0x0e
  declared.append(strings[methods[mid][2]])
 assert declared==["<init>","onCreate"]
 maps=[struct.unpack_from("<HHII",b,mapoff+4+i*12) for i in range(u32(b,mapoff))]
 assert len({t for t,_,_,_ in maps})==len(maps)
 assert [off for _,_,_,off in maps]==sorted(off for _,_,_,off in maps)
 assert all(0<=off<len(b) for _,_,_,off in maps)
 return {"class":types[c],"methods":len(methods),"defined":declared,"dex_bytes":len(b)}
def unpack_axml(b):
 assert u16(b,0)==3 and u16(b,2)==8 and u32(b,4)==len(b)
 strings=[];nodes=[];o=8;stack=[]
 def len8(a,j):
  n=a[j];return (((n&127)<<8)|a[j+1],j+2) if n&128 else (n,j+1)
 while o<len(b):
  ty,hs,size=struct.unpack_from("<HHI",b,o);assert hs>=8 and size>=hs and o+size<=len(b)
  if ty==1:
   cnt,styles,flags,ss,sty=struct.unpack_from("<5I",b,o+8);assert flags&0x100 and styles==0
   for i in range(cnt):
    j=o+ss+u32(b,o+28+i*4);_,j=len8(b,j);n,j=len8(b,j);strings.append(b[j:j+n].decode("utf8"))
  elif ty==0x102:
   ns,name,astart,asize,acount,_,_,_=struct.unpack_from("<IIHHHHHH",b,o+16);assert asize==20
   attrs={}
   for i in range(acount):
    p=o+16+astart+i*asize;ns,nm,raw,sz,z,t,v=struct.unpack_from("<IIIHBBI",b,p)
    assert sz==8 and z==0;attrs[strings[nm]]=strings[v] if t==3 else v
   tag=strings[name];stack.append(tag);nodes.append((tag,attrs))
  elif ty==0x103:
   tag=strings[u32(b,o+20)];assert stack.pop()==tag
  o+=size
 assert not stack and o==len(b)
 manifest=dict(nodes)["manifest"];sdk=dict(nodes)["uses-sdk"];act=dict(nodes)["activity"]
 assert manifest["package"]=="uz.ula.networkstudio.pro" and manifest["versionName"]=="1.0.0"
 assert sdk["minSdkVersion"]==26 and sdk["targetSdkVersion"]==34
 assert act["name"]==manifest["package"]+".MainActivity" and act["exported"]!=0
 assert dict(nodes)["action"]["name"]=="android.intent.action.MAIN" and dict(nodes)["category"]["name"]=="android.intent.category.LAUNCHER"
 assert not any(tag=="uses-permission" for tag,attrs in nodes)
 return {"package":manifest["package"],"version":manifest["versionName"],"minSdk":sdk["minSdkVersion"],"targetSdk":sdk["targetSdkVersion"],"permissions":[]}
def verify(p):
 raw=p.read_bytes();cert,fingerprint=signverify(raw)
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  for f in ["AndroidManifest.xml","classes.dex","assets/index.html","assets/engine.js"]:assert f in z.namelist()
  manifest=unpack_axml(z.read("AndroidManifest.xml"));dex=verify_dex(z.read("classes.dex"))
  html=z.read("assets/index.html").decode("utf8");assert '<script src="engine.js"></script>' in html and "const engine=ULAEngine" in html
 return {"apk":p.name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"apk_v2_signature":"verified RSA signature and full-content digest","certificate":cert,"certificate_sha256":fingerprint,"manifest":manifest,"dex":dex,"zip_crc":"OK","android_install_test":"not performed"}
if __name__=="__main__":print(json.dumps(verify(Path(sys.argv[1])),indent=2))
