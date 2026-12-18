#!/usr/bin/env python3
"""Small offline APK builder for this one fixed Activity.
Emits DEX 035, binary Android XML and APK Signature Scheme v2.
No Android SDK available in the build environment. Standard Gradle source is included separately.
"""
import argparse, hashlib, struct, zlib, zipfile, datetime, os, json
from pathlib import Path
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1]
P32=lambda x:struct.pack("<I",x)
P64=lambda x:struct.pack("<Q",x)
P16=lambda x:struct.pack("<H",x)
NO=0xffffffff
def uleb(n):
 b=bytearray()
 while n>=128:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def align(b,n=4):b.extend(b'\0'*((-len(b))%n))
def chunk(t,hs,data):return struct.pack("<HHI",t,hs,len(data)+8)+data
C="Luz/ula/networkstudio/pro/MainActivity;"
A="Landroid/app/Activity;"; B="Landroid/os/Bundle;"; W="Landroid/view/Window;"; WV="Landroid/webkit/WebView;"; WS="Landroid/webkit/WebSettings;"; WC="Landroid/webkit/WebViewClient;"; CX="Landroid/content/Context;"; V="Landroid/view/View;"; S="Ljava/lang/String;"; Z="Z"; I="I"; Void="V"
URL="file:///android_asset/index.html"
def mk(c,n,r,*p):return (c,n,r,tuple(p))
M=[
 mk(C,"<init>",Void),mk(C,"onCreate",Void,B),mk(A,"<init>",Void),mk(A,"onCreate",Void,B),
 mk(A,"requestWindowFeature",Z,I),mk(A,"getWindow",W),mk(W,"setStatusBarColor",Void,I),mk(W,"setNavigationBarColor",Void,I),mk(W,"setSoftInputMode",Void,I),
 mk(WV,"<init>",Void,CX),mk(WV,"setBackgroundColor",Void,I),mk(WV,"getSettings",WS),
 mk(WS,"setJavaScriptEnabled",Void,Z),mk(WS,"setDomStorageEnabled",Void,Z),mk(WS,"setAllowFileAccess",Void,Z),mk(WS,"setAllowContentAccess",Void,Z),mk(WS,"setAllowFileAccessFromFileURLs",Void,Z),mk(WS,"setAllowUniversalAccessFromFileURLs",Void,Z),
 mk(WC,"<init>",Void),mk(WV,"setWebViewClient",Void,WC),mk(A,"setContentView",Void,V),mk(WV,"loadUrl",Void,S)
]
def dex():
 types=set([C,A]);proto=set();strings={URL,"MainActivity.java"}
 for c,n,r,p in M:
  types.update((c,r,*p));strings.add(n);proto.add((r,p))
 def short(t):return "L" if t.startswith(("L","[")) else t
 strings.update(types);strings.update(short(r)+"".join(short(x) for x in p) for r,p in proto)
 strings=sorted(strings);si={s:i for i,s in enumerate(strings)}
 types=sorted(types,key=si.get);ti={s:i for i,s in enumerate(types)}
 proto=sorted(proto,key=lambda x:(ti[x[0]],tuple(ti[t] for t in x[1])));pi={p:i for i,p in enumerate(proto)}
 methods=sorted(M,key=lambda m:(ti[m[0]],si[m[1]],pi[(m[2],m[3])]))
 mi={m:i for i,m in enumerate(methods)}
 hs=112;so=hs;to=so+4*len(strings);po=to+4*len(types);mo=po+12*len(proto);co=mo+8*len(methods);do=co+32
 b=bytearray(do);maps=[(0,1,0),(1,len(strings),so),(2,len(types),to),(3,len(proto),po),(5,len(methods),mo),(6,1,co)]
 # type lists, deduplicated, each 4-byte aligned
 param_offsets={():0};pstart=None
 for r,p in proto:
  if p and p not in param_offsets:
   align(b);off=len(b);pstart=pstart or off;param_offsets[p]=off
   b+=P32(len(p))+b''.join(P16(ti[t]) for t in p)
 if pstart:maps.append((0x1001,len(param_offsets)-1,pstart))
 # string_data contiguous
 st=len(b);str_off=[]
 for s in strings:
  str_off.append(len(b));b+=uleb(len(s))+s.encode("utf-8")+b"\0"
 maps.append((0x2002,len(strings),st))
 def invoke(op,m,*regs):
  r=list(regs)+[0]*(5-len(regs))
  return [op|(r[4]<<8)|(len(regs)<<12),mi[m],r[0]|r[1]<<4|r[2]<<8|r[3]<<12]
 def con4(reg,n):return [0x12|(reg<<8)|((n&15)<<12)]
 def con16(reg,n):return [0x13|(reg<<8),n&0xffff]
 def con(reg,n):return [0x14|(reg<<8),n&0xffff,(n>>16)&0xffff]
 def result(reg):return [0x0c|reg<<8]
 def new(reg,t):return [0x22|reg<<8,ti[t]]
 def string(reg,t):return [0x1a|reg<<8,si[t]]
 def insns_constructor():return invoke(0x70,mk(A,"<init>",Void),0)+[0x0e]
 def insns_create():
  # v0 WebView, v1 settings, v2 constants, v3 temp, v4 this, v5 bundle
  i=invoke(0x6f,mk(A,"onCreate",Void,B),4,5)
  i+=con4(2,1)+invoke(0x6e,mk(A,"requestWindowFeature",Z,I),4,2)
  i+=invoke(0x6e,mk(A,"getWindow",W),4)+result(0)+con(2,0xff0b1220)
  i+=invoke(0x6e,mk(W,"setStatusBarColor",Void,I),0,2)+invoke(0x6e,mk(W,"setNavigationBarColor",Void,I),0,2)
  i+=con16(2,0x10)+invoke(0x6e,mk(W,"setSoftInputMode",Void,I),0,2)
  i+=new(0,WV)+invoke(0x70,mk(WV,"<init>",Void,CX),0,4)+con(2,0xff0b1220)+invoke(0x6e,mk(WV,"setBackgroundColor",Void,I),0,2)
  i+=invoke(0x6e,mk(WV,"getSettings",WS),0)+result(1)+con4(2,1)
  for n in ["setJavaScriptEnabled","setDomStorageEnabled"]:i+=invoke(0x6e,mk(WS,n,Void,Z),1,2)
  i+=con4(2,0)
  for n in ["setAllowFileAccess","setAllowContentAccess","setAllowFileAccessFromFileURLs","setAllowUniversalAccessFromFileURLs"]:i+=invoke(0x6e,mk(WS,n,Void,Z),1,2)
  i+=new(3,WC)+invoke(0x70,mk(WC,"<init>",Void),3)+invoke(0x6e,mk(WV,"setWebViewClient",Void,WC),0,3)
  i+=invoke(0x6e,mk(A,"setContentView",Void,V),4,0)+string(3,URL)+invoke(0x6e,mk(WV,"loadUrl",Void,S),0,3)+[0x0e]
  return i
 code_offsets={}
 for key,regs,ins,outs,words in [(mk(C,"<init>",Void),1,1,1,insns_constructor()),(mk(C,"onCreate",Void,B),6,2,2,insns_create())]:
  align(b);off=len(b);code_offsets[key]=off;b+=struct.pack("<HHHHII",regs,ins,outs,0,0,len(words))+struct.pack("<"+"H"*len(words),*words)
 maps.append((0x2001,2,min(code_offsets.values())))
 class_data=len(b);b+=uleb(0)+uleb(0)+uleb(1)+uleb(1)
 for key,flags in [(mk(C,"<init>",Void),0x10001),(mk(C,"onCreate",Void,B),0x1)]:b+=uleb(mi[key])+uleb(flags)+uleb(code_offsets[key])
 maps.append((0x2000,1,class_data))
 align(b);map_off=len(b);maps.append((0x1000,1,map_off));maps=sorted(maps,key=lambda x:x[2]);b+=P32(len(maps))
 for t,count,off in maps:b+=struct.pack("<HHII",t,0,count,off)
 # ID tables
 for i,off in enumerate(str_off):struct.pack_into("<I",b,so+4*i,off)
 for i,t in enumerate(types):struct.pack_into("<I",b,to+4*i,si[t])
 for i,(r,p) in enumerate(proto):struct.pack_into("<III",b,po+12*i,si[short(r)+"".join(short(x) for x in p)],ti[r],param_offsets[p])
 for i,(c,n,r,p) in enumerate(methods):struct.pack_into("<HHI",b,mo+8*i,ti[c],pi[(r,p)],si[n])
 struct.pack_into("<8I",b,co,ti[C],0x11,ti[A],0,si["MainActivity.java"],0,class_data,0)
 b[:8]=b"dex\n035\0";struct.pack_into("<20I",b,32,len(b),hs,0x12345678,0,0,map_off,len(strings),so,len(types),to,len(proto),po,0,0,len(methods),mo,1,co,len(b)-do,do)
 b[12:32]=hashlib.sha1(b[32:]).digest();struct.pack_into("<I",b,8,zlib.adler32(b[12:])&NO)
 return bytes(b)
# Android framework resource IDs for manifest attributes.
ATTR={"label":0x01010001,"name":0x01010003,"exported":0x01010010,"configChanges":0x0101001f,"minSdkVersion":0x0101020c,"versionCode":0x0101021b,"versionName":0x0101021c,"targetSdkVersion":0x01010270,"allowBackup":0x01010280}
URI="http://schemas.android.com/apk/res/android"
PKG="uz.ula.networkstudio.pro"
def axml():
 strings=list(sorted(ATTR,key=ATTR.get))
 def idx(s):
  if s not in strings:strings.append(s)
  return strings.index(s)
 for s in ["android",URI,"manifest","package",PKG,"100","1.0.0","uses-sdk","26","34","application","ULA Network Studio Pro","false","activity",PKG+".MainActivity","true","keyboardHidden|orientation|screenLayout|screenSize|smallestScreenSize","intent-filter","action","android.intent.action.MAIN","category","android.intent.category.LAUNCHER"]:idx(s)
 # attributes (namespace, name, type, value, optional raw string)
 def astr(n,v,ns=True):return (idx(URI) if ns else NO,idx(n),3,idx(v),idx(v))
 def anum(n,v,typ=0x10,raw=NO):return(idx(URI),idx(n),typ,v,raw)
 def node(t,data,line=1):return struct.pack("<HHIII",t,16,16+len(data),line,NO)+data
 def start(n,attrs=()):
  attrs=sorted(attrs,key=lambda a:ATTR.get(strings[a[1]],0))
  data=struct.pack("<IIHHHHHH",NO,idx(n),20,20,len(attrs),0,0,0)
  for ns,nm,t,v,raw in attrs:data+=struct.pack("<IIIHBBI",ns,nm,raw,8,0,t,v)
  return node(0x102,data)
 def end(n):return node(0x103,struct.pack("<II",NO,idx(n)))
 nsb=struct.pack("<II",idx("android"),idx(URI))
 xml=node(0x100,nsb)
 xml+=start("manifest",[astr("package",PKG,False),anum("versionCode",100),astr("versionName","1.0.0")])
 xml+=start("uses-sdk",[anum("minSdkVersion",26),anum("targetSdkVersion",34)])+end("uses-sdk")
 xml+=start("application",[astr("label","ULA Network Studio Pro"),anum("allowBackup",0,0x12)])
 xml+=start("activity",[astr("name",PKG+".MainActivity"),anum("exported",0xffffffff,0x12),anum("configChanges",0xda0,0x11)])
 xml+=start("intent-filter")+start("action",[astr("name","android.intent.action.MAIN")])+end("action")+start("category",[astr("name","android.intent.category.LAUNCHER")])+end("category")+end("intent-filter")
 xml+=end("activity")+end("application")+end("manifest")+node(0x101,nsb)
 offsets=[];data=bytearray()
 def n8(n):return bytes([n]) if n<128 else bytes([(n>>8)|128,n&255])
 for s in strings:
  raw=s.encode("utf-8");offsets.append(len(data));data+=n8(len(s.encode("utf-16-le"))//2)+n8(len(raw))+raw+b"\0"
 align(data);sp=struct.pack("<HHI5I",1,28,28+4*len(strings)+len(data),len(strings),0,0x100,28+4*len(strings),0)+b"".join(P32(i) for i in offsets)+data
 rm=chunk(0x180,8,b"".join(P32(ATTR[s]) for s in strings[:len(ATTR)]))
 return chunk(3,8,sp+rm+xml)
def lp(b):return P32(len(b))+b
def apk_digest(sections):
 chunks=[]
 for s in sections:
  for i in range(0,len(s),1<<20):
   p=s[i:i+(1<<20)];chunks.append(hashlib.sha256(b"\xa5"+P32(len(p))+p).digest())
 return hashlib.sha256(b"\x5a"+P32(len(chunks))+b"".join(chunks)).digest()
def keypair(p):
 if p.exists():key=serialization.load_pem_private_key(p.read_bytes(),password=None)
 else:
  key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
  p.write_bytes(key.private_bytes(Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));os.chmod(p,0o600)
 cert_file=p.with_suffix(".cer")
 if cert_file.exists():cert=x509.load_der_x509_certificate(cert_file.read_bytes())
 else:
  name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"ULA Network Studio Development"),x509.NameAttribute(NameOID.ORGANIZATION_NAME,"ULA")])
  now=datetime.datetime.now(datetime.timezone.utc)
  cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1)).not_valid_after(now+datetime.timedelta(days=3650)).sign(key,hashes.SHA256()))
  cert_file.write_bytes(cert.public_bytes(Encoding.DER))
 return key,cert
def v2_sign(data,key,cert):
 e=data.rfind(b"PK\x05\x06");assert e>=0
 eo=bytearray(data[e:]);cd=struct.unpack_from("<I",eo,16)[0];assert cd<e
 first=data[:cd];central=data[cd:e]
 digest=apk_digest([first,central,eo])
 alg=P32(0x0103);signed=lp(lp(alg+lp(digest)))+lp(lp(cert.public_bytes(Encoding.DER)))+lp(b"")
 sig=key.sign(signed,padding.PKCS1v15(),hashes.SHA256())
 signer=lp(signed)+lp(lp(alg+lp(sig)))+lp(key.public_key().public_bytes(Encoding.DER,PublicFormat.SubjectPublicKeyInfo))
 value=lp(lp(signer));pair=P64(4+len(value))+P32(0x7109871a)+value
 size=len(pair)+24;block=P64(size)+pair+P64(size)+b"APK Sig Block 42"
 struct.pack_into("<I",eo,16,cd+len(block))
 return first+block+central+eo
def build(out,keypath):
 out.parent.mkdir(parents=True,exist_ok=True)
 import io
 tmp=io.BytesIO()
 with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  z.writestr("AndroidManifest.xml",axml());z.writestr("classes.dex",dex())
  for p in (ROOT/"app/src/main/assets").rglob("*"):
   if p.is_file():z.write(p,"assets/"+p.relative_to(ROOT/"app/src/main/assets").as_posix())
 key,cert=keypair(keypath);out.write_bytes(v2_sign(tmp.getvalue(),key,cert));print(out, out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);ap.add_argument("--key",type=Path,required=True);args=ap.parse_args();build(args.out,args.key)
