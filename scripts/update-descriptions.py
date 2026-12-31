#!/usr/bin/env python3
"""Refresh bilingual Cydia metadata and static package pages; no binaries modified."""
import gzip, hashlib, html, pathlib, re, sys

ROOT=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else pathlib.Path(__file__).resolve().parent.parent
BASE="https://abu00salman.github.io/RaMiOS6/"
# TV Pro is private beta until the owner explicitly approves release.
TVPRO_APPROVED=(ROOT/"TVPRO_RELEASE_APPROVED").is_file()
PACKAGES={
 "com.iramzi.tvpro.ios6":{
  "name":"TV Pro iOS 6","version":"0.1.0","slug":"tvpro",
  "short":"Native IPTV player for iOS 6 / مشغل IPTV أصلي",
  "en":"Import your own M3U playlists, play compatible HLS and MP4 streams, search channels and save favorites. Uses the native iOS video player.",
  "ar":"مشغل IPTV أصلي باستخدام UIKit، يدعم استيراد قوائم M3U الخاصة بك وتشغيل فيديو HLS وMP4 المتوافق، والبحث عن القنوات وحفظ المفضلة.",
  "os":"iOS 6.0–6.1.6 (targeted; ARMv7). Built successfully; playback and device coverage are not yet fully verified.",
  "osar":"مستهدف لنظام iOS 6.0–6.1.6 بمعمارية ARMv7. نجح البناء؛ لم يكتمل اختبار التشغيل على الأجهزة.",
  "devices":"Target devices: iPhone 3GS/4/4S/5, iPad 2/3/4 and iPad mini (1st gen), iPod touch 4th/5th gen. Not all tested; performance and compatibility may vary.",
  "devicesar":"أجهزة مستهدفة وليست مؤكدة: iPhone 3GS و4 و4S و5، وiPad 2 و3 و4 وmini الجيل الأول، وiPod touch الجيل الرابع والخامس. السلاسة والتوافق قد يختلفان.",
  "requires":"Jailbroken device or suitable installation method; authorized media source only.",
  "requiresar":"جهاز مهيأ لتثبيت التطبيق، ومصدر بث مصرح به.",
 },
 "com.iramzi.ramios6.webkit6":{
  "name":"RaMiOS6 WebKit6","version":"1.0.4","slug":"webkit6",
  "short":"Modern browsing and media fixes / إصلاح تصفح وفيديو سفاري",
  "en":"Unofficial WebKit6 1.1.2 overlay: fixes the loader guard, adds the local reverse media broker for compatible video streams, and includes the RaM classic fullscreen player and aspect controls.",
  "ar":"تعديل غير رسمي على WebKit6 1.1.2: إصلاح تحميل المحرك، ودعم الفيديو عبر وسيط محلي، ومشغل RaM الكلاسيكي والتحكم في ملاءمة الصورة وملء الشاشة.",
  "os":"Tested on iOS 6.1.3 only. Other iOS 6 releases are not verified.",
  "osar":"اختُبر على iOS 6.1.3 فقط؛ بقية إصدارات iOS 6 غير مؤكدة.",
  "devices":"Tested: iPhone 5 (iPhone5,2). Other devices, including iPhone 4/4S and iPads, are not verified.",
  "devicesar":"الجهاز المختبر: iPhone 5 (iPhone5,2). لم يثبت التوافق على iPhone 4 أو 4S أو أجهزة iPad.",
  "requires":"Install on a jailbroken device with MobileSubstrate and original WebKit6 exactly 1.1.2. Install this package first, then RaMiOS6 Global PiP if desired. Close and reopen Safari. After both packages are installed, respring once. No new Home Screen icon is expected; the changes appear inside Safari. Back up before installing.",
  "requiresar":"يتطلب جيلبريك وMobileSubstrate وWebKit6 الأصلي إصدار 1.1.2 تحديدًا. ثبّت هذه الحزمة أولًا، ثم Global PiP إذا أردت. أغلق Safari بالكامل وافتحه مجددًا. بعد تثبيت الحزمتين نفّذ Respring مرة واحدة. لن تظهر أيقونة جديدة لأن التعديل يعمل داخل Safari. خذ نسخة احتياطية قبل التثبيت.",
 },
 "com.iramzi.ramios6.pip":{
  "name":"RaMiOS6 Global PiP","version":"1.0.4","slug":"pip",
  "short":"Floating video for iOS 6 / صورة داخل صورة",
  "en":"Experimental global floating video window for the RaM-modified Safari player. Drag or resize the window, play/pause, seek and adjust the video view using compact controls.",
  "ar":"نافذة فيديو عائمة تجريبية خارج Safari مع مشغل RaM؛ تتيح السحب وتغيير الحجم والتشغيل والإيقاف والتقديم والتأخير وضبط عرض الفيديو.",
  "os":"Tested on iOS 6.1.3 only; other iOS versions are unverified.",
  "osar":"اختُبر على iOS 6.1.3 فقط، والإصدارات الأخرى غير مؤكدة.",
  "devices":"Tested: iPhone 5 (iPhone5,2). Other iPhone, iPad and iPod models are not verified.",
  "devicesar":"الجهاز المختبر: iPhone 5 (iPhone5,2). لا يوجد تأكيد لبقية الأجهزة.",
  "requires":"Install RaMiOS6 WebKit6 1.0.4 first, then Global PiP. Respring once after installation. Open Safari, play a compatible video, enter the fullscreen player and tap the PiP button. No separate Home Screen icon is expected. If PiP is missing, close Safari completely, respring, reopen and retry. Not system-wide PiP for every app.",
  "requiresar":"ثبّت RaMiOS6 WebKit6 1.0.4 أولًا ثم Global PiP. نفّذ Respring مرة واحدة بعد التثبيت، وافتح Safari وشغّل فيديو متوافقًا، ثم افتح المشغل بملء الشاشة واضغط زر PiP. لن تظهر أيقونة مستقلة. إذا لم يظهر الزر فأغلق Safari بالكامل ونفّذ Respring ثم أعد فتحه وجرب. لا يدعم جميع التطبيقات تلقائيًا.",
 },
}

def description(m):
    return "Description: "+m["short"]+"\n "+m["en"]+"\n .\n "+m["ar"]+"\n .\n "+m["os"]+"\n "+m["devices"]+"\n "+m["requires"]+"\n .\n "+m["osar"]+"\n "+m["devicesar"]+"\n "+m["requiresar"]

def metadata(text):
    out=[]; available={}
    for entry in re.split(r"\n\s*\n",text.strip()):
        if not entry: continue
        pid=re.search(r"^Package:\s*(\S+)",entry,re.M)
        if pid and pid.group(1) in PACKAGES:
            pid=pid.group(1)
            if pid=="com.iramzi.tvpro.ios6" and not TVPRO_APPROVED: continue
            m=PACKAGES[pid]
            entry=re.sub(r"^Description:.*(?:\n[ \t].*)*",lambda _:description(m),entry,flags=re.M)
            entry=re.sub(r"^Depiction:.*\n?","",entry,flags=re.M)
            entry=entry.strip()+"\nDepiction: "+BASE+"depictions/"+m["slug"]+".html"
            file=re.search(r"^Filename:\s*(.+)$",entry,re.M)
            if file:
                path=file.group(1).removeprefix("./")
                if (ROOT/path).is_file(): available[pid]=path
        out.append(entry)
    return ("\n\n".join(out)+"\n\n" if out else ""),available

CSS="""body{margin:0;background:#f2f5f8;color:#203147;font:16px Arial,sans-serif;line-height:1.55}main{max-width:720px;margin:0 auto;padding:24px 15px}h1{font-size:29px;margin:0 0 3px}h2{font-size:21px;margin:5px 0}h3{font-size:16px;margin:12px 0 0}p{margin:7px 0}article{background:white;border:1px solid #d5dfe9;border-radius:9px;padding:16px;margin:12px 0}a{color:#165b99}small{color:#526579}.tag{display:inline-block;background:#e8eef5;border-radius:4px;padding:2px 6px;font-size:13px}.rtl{direction:rtl;text-align:right}hr{border:0;border-top:1px solid #d5dfe9;margin:15px 0}.download{display:inline-block;padding:9px 12px;border-radius:6px;background:#245a87;color:white;text-decoration:none;margin:6px 0}"""
def page(title,body):
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>'+CSS+'</style><main>'+body+'</main></html>\n'
def card(pid,m,available,detail=False):
    e=html.escape
    version=m["version"]
    link=available.get(pid)
    status="Available / متاح" if link else "Not published / لم ينشر بعد"
    prefix="../" if detail else ""
    s='<article><span class="tag">'+e(version)+" · "+e(status)+'</span><h2>'+e(m["name"])+'</h2><p>'+e(m["en"])+'</p><p class="rtl">'+e(m["ar"])+'</p><hr><h3>Compatibility / التوافق</h3><p>'+e(m["os"])+'</p><p>'+e(m["devices"])+'</p><p class="rtl">'+e(m["osar"])+'</p><p class="rtl">'+e(m["devicesar"])+'</p><h3>Requirements / المتطلبات</h3><p>'+e(m["requires"])+'</p><p class="rtl">'+e(m["requiresar"])+'</p>'
    if link:s+='<a class="download" href="'+prefix+e(link)+'">Download DEB / تحميل</a>'
    if link and pid=="com.iramzi.tvpro.ios6" and (ROOT/"ipa/TVPro-iOS6-0.1.ipa").exists():s+=' <a href="'+prefix+'ipa/TVPro-iOS6-0.1.ipa">IPA</a>'
    if not detail:s+='<p><a href="depictions/'+m["slug"]+'.html">Package details / تفاصيل الأداة</a></p>'
    return s+'</article>'

text,available=metadata((ROOT/"Packages").read_text())
(ROOT/"Packages").write_text(text,encoding="utf-8")
(ROOT/"Packages.gz").write_bytes(gzip.compress(text.encode("utf-8"),mtime=0))
if (ROOT/"Packages.bz2").exists():
    import bz2
    (ROOT/"Packages.bz2").write_bytes(bz2.compress(text.encode("utf-8")))
release=(ROOT/"Release").read_text()
header=re.split(r"^(?:MD5Sum|SHA1|SHA256|SHA512):\s*$",release,1,flags=re.M)[0].rstrip()+"\n"
header=re.sub(r"^Origin:.*$", "Origin: RaM-iOS6", header, flags=re.M)
header=re.sub(r"^Label:.*$", "Label: RaM-iOS6", header, flags=re.M)
header=re.sub(r"^Description:.*$", "Description: RaM-iOS6 by iRaMzi", header, flags=re.M)
files=[name for name in ("Packages","Packages.gz","Packages.bz2") if (ROOT/name).exists()]
for label,algorithm in (("MD5Sum","md5"),("SHA1","sha1"),("SHA256","sha256")):
    header+=label+":\n"
    for name in files:
        b=(ROOT/name).read_bytes();header+=f" {hashlib.new(algorithm,b).hexdigest()} {len(b)} {name}\n"
(ROOT/"Release").write_text(header)
(ROOT/"depictions").mkdir(exist_ok=True)
intro='<h1>RaM-iOS6</h1><p><small>Developed by iRaMzi · iOS 6 legacy repository</small></p><p>Cydia: <a href="'+BASE+'">'+BASE+'</a></p><p class="rtl">أدوات لإحياء iOS 6. حالة التوافق موضحة لكل حزمة، والأجهزة غير المختبرة ليست مضمونة.</p>'
body=intro
for pid,m in PACKAGES.items():
    if pid=="com.iramzi.tvpro.ios6" and not TVPRO_APPROVED:
        (ROOT/"depictions"/"tvpro.html").unlink(missing_ok=True)
        continue
    body+=card(pid,m,available)
    (ROOT/"depictions"/(m["slug"]+".html")).write_text(page(m["name"],'<p><a href="../">RaM-iOS6</a></p>'+card(pid,m,available,True)),encoding="utf-8")
body+='<p><small>Upstream WebKit6 by <a href="https://github.com/aronsz26/WebKit6">aronsz26</a>. RaMiOS6 is an independent, unofficial modification.</small></p>'
source=ROOT/"source/RaMiOS6-1.0.4-source.tar.gz"
if source.exists():body+='<p><a href="source/RaMiOS6-1.0.4-source.tar.gz">Corresponding source / ملفات المصدر</a></p>'
(ROOT/"index.html").write_text(page("RaM-iOS6",body),encoding="utf-8")
print("=== Bilingual descriptions and compatibility updated ===")
for pid in PACKAGES:
    if pid=="com.iramzi.tvpro.ios6" and not TVPRO_APPROVED: continue
    print(pid, "available" if pid in available else "not published")
