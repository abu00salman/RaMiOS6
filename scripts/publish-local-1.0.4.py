#!/usr/bin/env python3
"""Publish the two tested RaMiOS6 packages from iRaMzi's Mac, with source.
Run from the Mac that built them. No phone access, no device data upload.
"""
import gzip, hashlib, io, os, pathlib, re, shutil, subprocess, tarfile, tempfile
from datetime import date

ROOT=pathlib.Path("/Volumes/macminiX/RaM-WebKit6-Build")
LOCAL=ROOT/"RaMiOS6-repo"
PUB=ROOT/"RaMiOS6-Public"
SRC=ROOT/"reverse-source"
REVIEW=ROOT/"RaMiOS6-source-review"
VERSION="1.0.4"
OWNER="abu00salman/RaMiOS6"

def run(*args,cwd=None, capture=False):
    p=subprocess.run(args,cwd=cwd,check=True,stdout=subprocess.PIPE if capture else None)
    return p.stdout if capture else None

def require(condition,message):
    if not condition: raise SystemExit("STOP: "+message)

def sha(data,algorithm="sha256"):
    return hashlib.new(algorithm,data).hexdigest()

def read_ar(path):
    raw=path.read_bytes()
    require(raw.startswith(b"!<arch>\n"),"Invalid DEB: "+str(path))
    out={}; at=8
    while at<len(raw):
        h=raw[at:at+60]; require(len(h)==60 and h[-2:]==b"\x60\n","Invalid ar header")
        n=h[:16].decode().strip().rstrip("/")
        size=int(h[48:58]); at+=60
        out[n]=raw[at:at+size]; at+=size+(size%2)
    require(out.get("debian-binary")==b"2.0\n","Invalid Debian version")
    return out

def read_tar(data):
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
        return {m.name.removeprefix("./"):t.extractfile(m).read() for m in t.getmembers() if m.isfile()}

def pack_meta(path):
    a=read_ar(path)
    return read_tar(a["control.tar.gz"])["control"].decode(),read_tar(a["data.tar.gz"])

def entries(path):
    return [x.strip() for x in path.read_text().strip().split("\n\n") if x.strip()]

require(run("gh","api","user","--jq",".login",capture=True).decode().strip()=="abu00salman","Wrong GitHub account")
require((PUB/".git").is_dir(),"Public checkout missing: "+str(PUB))
require(run("git","-C",str(PUB),"remote","get-url","origin",capture=True).decode().strip().rstrip("/").removesuffix(".git").endswith(OWNER),"Wrong Git origin")
require(not run("git","-C",str(PUB),"status","--porcelain",capture=True).strip(),"Commit or stash local changes first")
run("git","-C",str(PUB),"pull","--ff-only","origin","main")
require(run("git","-C",str(PUB),"branch","--show-current",capture=True).decode().strip()=="main","Expected main branch")
names=["com.iramzi.ramios6.webkit6","com.iramzi.ramios6.pip"]
expected={
 "engine":"d50aeef9fdef3fee290467abbbf72b92067d07f463fe0e81eb490c1edc2010bc",
 "loader":"ae0ffad8dd19567de1daa642997156658978964b6c026fa7d0eed0f81c198f35",
 "broker":"165db62d1de1c92a8705f5cf5614489e9a2ed417422aa75b2602336d7b71331c",
 "pip":"65084ed19bb57bbe83a348c5ffdb8364000a0665248625246b626268632c1202",
}
stanzas=[]; files=[]; loader=None
for pid in names:
    p=LOCAL/"debs"/f"{pid}_{VERSION}_iphoneos-arm.deb"
    require(p.is_file(),"Package missing: "+str(p))
    control, data=pack_meta(p)
    require("Package: "+pid+"\n" in control and "Architecture: iphoneos-arm" in control,"Wrong control metadata")
    prefix="usr/share/ramios6/"+pid+"/"
    allowed={"engine","loader","broker","daemon"} if pid==names[0] else {"pip","filter"}
    require(set(data)=={prefix+n for n in allowed},"Unexpected package payload; refusing to publish")
    for k in allowed & expected.keys():
        require(sha(data[prefix+k])==expected[k],"Tested "+k+" hash mismatch")
    if pid==names[0]: loader=data[prefix+"loader"]
    b=p.read_bytes()
    require(len(b)<95*1024*1024,"Package too large for regular Git")
    stanza=control.strip()+"\n"+f"Filename: ./debs/{p.name}\nSize: {len(b)}\nMD5sum: {sha(b,'md5')}\nSHA1: {sha(b,'sha1')}\nSHA256: {sha(b)}"
    stanzas.append(stanza); files.append(p)
    print("Verified tested package:",p.name)

# Preserve the original upstream attribution and the actual modified source.
require((SRC/".git").exists(),"Missing source checkout")
license_path=SRC/"LICENSE"
require(license_path.exists() and "GNU GENERAL PUBLIC LICENSE" in license_path.read_text(),"Upstream license missing")
old_guard="/private/var/mobile/Library/Preferences/com.aronsz26.webkit6.safari.guard.plist"
guards=set(x.decode() for x in re.findall(rb'(?:/private)?/var/mobile/Library/Safari/[A-Za-z0-9_.-]+\.plist',loader))
guard_named={x for x in guards if "guard" in x.lower()}
if guard_named: guards=guard_named
require(len(guards)==1,"Cannot identify the tested loader guard path. Do not publish an untraceable binary; inspect strings and fix source first.")
guard=next(iter(guards))
print("Verified guard path from tested loader:",guard)
tracked=run("git","-C",str(SRC),"ls-files","-z",capture=True).decode().split("\0")
untracked=run("git","-C",str(SRC),"ls-files","--others","--exclude-standard","-z",capture=True).decode().split("\0")
source_files=set(x for x in tracked if x)
source_files.update(x for x in untracked if x.startswith(("app/","safari/","loader/","core/","scripts/")) and pathlib.Path(x).suffix.lower() in {".c",".cc",".cpp",".h",".hpp",".m",".mm",".sh",".py",".cmake",".txt",".json",".patch"})
commit=run("git","-C",str(SRC),"rev-parse","HEAD",capture=True).decode().strip()
patch=run("git","-C",str(SRC),"diff","--binary","HEAD",capture=True)
if (REVIEW/"webkit6-changes.patch").exists():
    require((REVIEW/"webkit6-changes.patch").read_bytes()==patch,"Source changed since package snapshot; use matching source first")
scripts=["RaM-WebKit6-Reverse-0.4.sh","RaM-WebKit6-0.5-Player.sh","RaM-WebKit6-0.6-ClassicPlayer.sh","RaM-WebKit6-0.7-NativeTest.sh","RaM-WebKit6-0.8-NativePlus.sh","RaM-WebKit6-0.9-TVProClassic.sh","RaMiOS6-1.0.2-NativePiP.sh","RaMiOS6-1.0.3-PiPControls.sh","RaMiOS6-1.0.4-ClassicPiP.sh","RaMiOS6-Repo-1.0.4.sh"]
helpers=[ROOT/"reverse-0.4/broker.c",ROOT/"ramios6-1.0.4-classic-pip/RaMGlobalPiP.m",ROOT/"reverse-0.4/env.sh"]
for p in helpers: require(p.is_file(),"Source missing: "+str(p))
for n in ("RaM-WebKit6-Reverse-0.4.sh","RaMiOS6-1.0.2-NativePiP.sh","RaMiOS6-1.0.4-ClassicPiP.sh","RaMiOS6-Repo-1.0.4.sh"):
    require((pathlib.Path.home()/"Downloads"/n).is_file(),"Build recipe missing: "+n)

with tempfile.TemporaryDirectory(prefix="ramios6-release-") as tmp:
    staging=pathlib.Path(tmp)/"source"
    staging.mkdir()
    tree=staging/"WebKit6"
    for n in sorted(source_files):
        p=SRC/n
        if not p.exists(): continue
        require(not p.is_symlink(),"Review source symlink: "+n)
        require(not any(part.lower() in {".env",".git","credentials","secrets","token"} for part in pathlib.Path(n).parts),"Unexpected private filename in source: "+n)
        require(p.is_file(),"Not a file: "+n)
        dest=tree/n
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,dest)
    guardfile=tree/"loader/WebKit6.m"
    require(guardfile.is_file(),"Missing loader source")
    ss=guardfile.read_text()
    if old_guard in ss: ss=ss.replace(old_guard,guard,1)
    else: require(guard in ss,"Guard modification not found in source")
    guardfile.write_text(ss)
    (staging/"upstream-commit.txt").write_text(commit+"\nhttps://github.com/aronsz26/WebKit6\n")
    (staging/"working-tree.patch").write_bytes(patch)
    shutil.copy2(license_path,staging/"LICENSE")
    recipes=staging/"build-recipes"; recipes.mkdir()
    for n in scripts:
        p=pathlib.Path.home()/"Downloads"/n
        if p.is_file(): shutil.copy2(p,recipes/n)
    for p in helpers: shutil.copy2(p,recipes/p.name)
    # Preserve local runtime compatibility patches that were used in the ARMv7 build.
    llvm=ROOT/"work/sources/llvm-project-23.1.1"
    for n in ("libcxx/src/include/aligned_alloc.h","libcxx/src/atomic.cpp","libcxx/src/chrono.cpp","libcxx/src/filesystem/filesystem_clock.cpp","libcxx/src/filesystem/operations.cpp","libcxx/src/filesystem/time_utils.h","libcxx/LICENSE.TXT"):
        p=llvm/n
        if p.is_file():
            q=staging/"runtime-overlay"/n; q.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,q)
    readme="""# RaMiOS6 1.0.4 source
Unofficial modified build of WebKit6 by aronsz26, base v1.1.2, GPL-3.0.
Original project: https://github.com/aronsz26/WebKit6
The upstream commit is recorded in upstream-commit.txt. WebKit6 contains the
working source snapshot and original license and dependency manifests.
working-tree.patch records local changes. The loader source includes the
guard-file path change observed in the tested binary. The original tested
source and recipes for RaM's reverse broker and Global PiP are in build-recipes.
The runtime-overlay records local legacy runtime source changes.
Use the existing ARMv7 build toolchain and legacy SDK from Apple's authorized
developer distribution; the proprietary SDK/compiler/linker are not included.
Refer to upstream build instructions and manifests for external source dependencies.
Local build paths in the recipes are Mac-specific; adapt them when rebuilding.
These are experimental packages tested on a single iPhone 5/iOS 6.1.3.
No device token, password, IPTV account, device database, or Apple SDK is included.
The snapshot has not been independently rebuilt bit-for-bit from a clean machine.
"""
    (staging/"README.md").write_text(readme)
    archive=pathlib.Path(tmp)/"RaMiOS6-1.0.4-source.tar.gz"
    with tarfile.open(archive,"w:gz",compresslevel=6) as t:
        t.add(staging,arcname="RaMiOS6-1.0.4-source")
    require(archive.stat().st_size<95*1024*1024,"Source archive too large for GitHub; split it before publishing")
    print("Source archive:",archive.stat().st_size,"bytes")
    dest=PUB/"source"/archive.name
    shutil.copy2(archive,dest)
    shutil.copy2(staging/"LICENSE",PUB/"source"/"WebKit6-LICENSE")
    (PUB/"source"/"RaMiOS6-1.0.4-SOURCE.md").write_text(readme)
    for p in files: shutil.copy2(p,PUB/"debs"/p.name)
    all_entries=[s for s in entries(PUB/"Packages") if not any(s.startswith("Package: "+pid+"\n") for pid in names)]
    all_entries+=stanzas
    content=("\n\n".join(all_entries)+"\n\n").encode()
    (PUB/"Packages").write_bytes(content)
    (PUB/"Packages.gz").write_bytes(gzip.compress(content,mtime=0))
    release="Origin: RaMiOS6\nLabel: RaMiOS6\nSuite: stable\nVersion: 1.0.4\nCodename: stable\nArchitectures: iphoneos-arm\nDescription: RaMiOS6 by iRaMzi\n"
    for label,alg in (("MD5Sum","md5"),("SHA1","sha1"),("SHA256","sha256")):
        release+=label+":\n"
        for n in ("Packages","Packages.gz"):
            b=(PUB/n).read_bytes();release+=f" {sha(b,alg)} {len(b)} {n}\n"
    (PUB/"Release").write_text(release)
    cards=[("TV Pro iOS 6","com.iramzi.tvpro.ios6_0.1.0_iphoneos-arm.deb"),("RaMiOS6 WebKit6 1.0.4",files[0].name),("RaMiOS6 Global PiP 1.0.4",files[1].name)]
    links="".join(f'<li><a href="debs/{fn}">{name} — DEB</a></li>' for name,fn in cards)
    (PUB/"index.html").write_text('<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RaMiOS6</title><style>body{font:16px Arial,sans-serif;background:#edf2f8;color:#20324a;max-width:650px;margin:35px auto;padding:18px}a{color:#165b99}li{margin:14px 0}small{color:#444}</style><h1>RaMiOS6</h1><p>Developed by iRaMzi</p><p>Add this URL to Cydia.</p><ul>'+links+'<li><a href="ipa/TVPro-iOS6-0.1.ipa">TV Pro IPA</a></li><li><a href="source/RaMiOS6-1.0.4-source.tar.gz">WebKit6 and RaMiOS6 source</a></li></ul><p>Official upstream: <a href="https://github.com/aronsz26/WebKit6">WebKit6 by aronsz26</a>. Experimental iOS 6 beta; WebKit6 1.1.2 required for the RaM overlay. Back up before testing.</p></html>')
    run("python3",str(PUB/"scripts/update-descriptions.py"),str(PUB))
    run("git","-C",str(PUB),"add","Packages","Packages.gz","Release","index.html","depictions","source/"+archive.name,"source/WebKit6-LICENSE","source/RaMiOS6-1.0.4-SOURCE.md",*[str(pathlib.Path("debs")/p.name) for p in files])
    print("\n=== Release ready ===")
    run("git","-C",str(PUB),"diff","--cached","--stat")
    print("Only the listed packages, source and index will be published. No phone access performed.")
    print("Review the source archive and build recipes for completeness and private data before entering PUBLISH:",dest)
    if input("Type PUBLISH to publish the tested beta packages and source: ").strip()!="PUBLISH":
        raise SystemExit("Staged locally; nothing pushed.")
    run("git","-C",str(PUB),"-c","user.name=iRaMzi","-c","user.email=45781023+abu00salman@users.noreply.github.com","commit","-m","Publish tested RaMiOS6 WebKit6 and Global PiP 1.0.4 with source")
    run("git","-C",str(PUB),"push","origin","main")
print("=== RaMiOS6 1.0.4 PUBLISHED ===")
print("https://abu00salman.github.io/RaMiOS6/")
