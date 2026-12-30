#!/bin/bash
set -euo pipefail
ROOT="${RAM_ROOT:-/Volumes/macminiX/RaM-WebKit6-Build}"
OUT="$ROOT/TVPro-iOS6-0.1"
SDK="$ROOT/sdk/iPhoneOS6.1.sdk"
TC="$ROOT/reverse-tc"
test -x "$TC/clang" && test -x "$TC/ld" && test -d "$SDK" || { echo "RaM ARMv7 toolchain not found"; exit 1; }
mkdir -p "$OUT/source" "$OUT/Payload/TVPro.app"
APP="$OUT/Payload/TVPro.app"
cat > "$OUT/source/main.m" <<'OBJC'
#import <UIKit/UIKit.h>
#import <MediaPlayer/MediaPlayer.h>
#import <Foundation/Foundation.h>
#import <dispatch/dispatch.h>

@interface TVList : UITableViewController <UIAlertViewDelegate, UISearchBarDelegate>
{
    NSMutableArray *channels;
    NSMutableArray *favorites;
    NSArray *visible;
    UISearchBar *search;
    UISegmentedControl *tabs;
    BOOL favOnly, loading;
}
@end

@implementation TVList
- (void)viewDidLoad {
    [super viewDidLoad];
    self.title=@"TV Pro";
    channels=[[NSMutableArray alloc] initWithArray:[[NSUserDefaults standardUserDefaults] arrayForKey:@"channels"] ?: @[]];
    favorites=[[NSMutableArray alloc] initWithArray:[[NSUserDefaults standardUserDefaults] arrayForKey:@"favorites"] ?: @[]];
    self.navigationItem.rightBarButtonItem=[[[UIBarButtonItem alloc] initWithBarButtonSystemItem:UIBarButtonSystemItemAdd target:self action:@selector(addPlaylist)] autorelease];
    self.navigationItem.leftBarButtonItem=[[[UIBarButtonItem alloc] initWithTitle:@"About" style:UIBarButtonItemStyleBordered target:self action:@selector(about)] autorelease];
    UIView *header=[[[UIView alloc] initWithFrame:CGRectMake(0,0,320,86)] autorelease];
    header.autoresizingMask=UIViewAutoresizingFlexibleWidth;
    tabs=[[UISegmentedControl alloc] initWithItems:@[@"Channels",@"Favorites"]];
    tabs.frame=CGRectMake(10,5,300,32);
    tabs.autoresizingMask=UIViewAutoresizingFlexibleWidth;
    tabs.segmentedControlStyle=UISegmentedControlStyleBar;
    tabs.selectedSegmentIndex=0;
    [tabs addTarget:self action:@selector(tabChanged:) forControlEvents:UIControlEventValueChanged];
    [header addSubview:tabs];
    search=[[UISearchBar alloc] initWithFrame:CGRectMake(0,43,320,44)];
    search.autoresizingMask=UIViewAutoresizingFlexibleWidth;
    search.placeholder=@"Search channels";
    search.delegate=self;
    [header addSubview:search];
    self.tableView.tableHeaderView=header;
    self.tableView.rowHeight=54;
    [self refresh];
}
- (void)about {
    UIAlertView *a=[[[UIAlertView alloc] initWithTitle:@"TV Pro • iOS 6" message:@"iRaMzi | Native ARMv7 beta\nImport your own authorized M3U playlist or H.264/HLS URL. Tap a channel to play; hold a row to toggle a favorite." delegate:nil cancelButtonTitle:@"OK" otherButtonTitles:nil] autorelease];
    [a show];
}
- (void)refresh {
    NSMutableArray *v=[NSMutableArray array];
    NSString *query=search.text ?: @"";
    for (NSDictionary *c in channels) {
        if(favOnly && ![favorites containsObject:[c objectForKey:@"url"]]) continue;
        if(query.length && [[c objectForKey:@"name"] rangeOfString:query options:NSCaseInsensitiveSearch].location==NSNotFound) continue;
        [v addObject:c];
    }
    [visible release]; visible=[v copy];
    [self.tableView reloadData];
    if(!channels.count) {
        UILabel *empty=[[[UILabel alloc] initWithFrame:self.tableView.bounds] autorelease];
        empty.text=@"Tap + to add your playlist";
        empty.textAlignment=NSTextAlignmentCenter;
        empty.textColor=[UIColor grayColor];
        empty.font=[UIFont systemFontOfSize:15];
        empty.backgroundColor=[UIColor clearColor];
        self.tableView.backgroundView=empty;
    } else self.tableView.backgroundView=nil;
}
- (void)tabChanged:(UISegmentedControl*)s { favOnly=s.selectedSegmentIndex==1; [self refresh]; }
- (void)searchBar:(UISearchBar*)s textDidChange:(NSString*)t { [self refresh]; }
- (void)searchBarSearchButtonClicked:(UISearchBar*)s { [s resignFirstResponder]; }
- (void)addPlaylist {
    if(loading)return;
    UIAlertView *a=[[[UIAlertView alloc] initWithTitle:@"Add playlist" message:@"M3U URL, direct stream URL, or paste M3U contents." delegate:self cancelButtonTitle:@"Cancel" otherButtonTitles:@"Import",nil] autorelease];
    a.alertViewStyle=UIAlertViewStylePlainTextInput;
    UITextField *f=[a textFieldAtIndex:0];
    f.placeholder=@"https://…";
    f.keyboardType=UIKeyboardTypeURL;
    f.autocapitalizationType=UITextAutocapitalizationTypeNone;
    f.autocorrectionType=UITextAutocorrectionTypeNo;
    a.tag=1;
    [a show];
}
- (void)error:(NSString*)message {
    UIAlertView *alert=[[[UIAlertView alloc] initWithTitle:@"TV Pro" message:message delegate:nil cancelButtonTitle:@"OK" otherButtonTitles:nil] autorelease];
    [alert show];
}
- (void)alertView:(UIAlertView*)a clickedButtonAtIndex:(NSInteger)index {
    if(a.tag!=1||index!=1)return;
    NSString *s=[[[a textFieldAtIndex:0].text stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]] copy];
    if(!s.length){[s release];return;}
    if([s hasPrefix:@"#EXTM3U"]||[s hasPrefix:@"#EXTINF"]){[self importText:s];[s release];return;}
    NSURL *url=[NSURL URLWithString:s];
    NSString *scheme=[[url scheme] lowercaseString];
    if(!([scheme isEqualToString:@"http"]||[scheme isEqualToString:@"https"])||!url.host){[self error:@"Enter a valid HTTP or HTTPS URL."];[s release];return;}
    NSString *path=[[url path] lowercaseString];
    // HLS playlists are media streams, not channel catalogs.
    if([path hasSuffix:@".m3u8"]||[path hasSuffix:@".mp4"]||[path hasSuffix:@".mov"]||[path hasSuffix:@".ts"]){
        [self addEntries:@[@{@"name":url.host ?: @"Video",@"url":s}]];
        [s release];return;
    }
    loading=YES;
    self.navigationItem.rightBarButtonItem.enabled=NO;
    self.title=@"Importing…";
    dispatch_async(dispatch_get_global_queue(DISPATCH_QUEUE_PRIORITY_DEFAULT,0), ^{
        NSAutoreleasePool *pool=[[NSAutoreleasePool alloc] init];
        NSURLRequest *r=[NSURLRequest requestWithURL:url cachePolicy:NSURLRequestReloadIgnoringLocalCacheData timeoutInterval:25];
        NSURLResponse *response=nil;NSError *err=nil;
        NSData *data=[NSURLConnection sendSynchronousRequest:r returningResponse:&response error:&err];
        NSString *body=nil;
        if(data && data.length<=8*1024*1024) body=[[[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding] autorelease];
        NSString *result=[body copy];
        dispatch_async(dispatch_get_main_queue(), ^{
            loading=NO;self.navigationItem.rightBarButtonItem.enabled=YES;self.title=@"TV Pro";
            if(result && [result rangeOfString:@"#EXT-X-"].location!=NSNotFound) [self addEntries:@[@{@"name":url.host ?: @"Stream",@"url":s}]];
            else if(result && ([result rangeOfString:@"#EXTINF"].location!=NSNotFound||[result rangeOfString:@"#EXTM3U"].location!=NSNotFound)) [self importText:result];
            else [self error:@"Could not read a channel playlist. Use a direct .m3u8 stream or a compatible HTTPS endpoint."];
            [result release]; [s release];
        });
        [pool drain];
    });
}
- (void)importText:(NSString*)body {
    NSMutableArray *list=[NSMutableArray array];
    NSString *name=nil;
    for(NSString *raw in [body componentsSeparatedByCharactersInSet:[NSCharacterSet newlineCharacterSet]]) {
        NSString *line=[raw stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
        if([line hasPrefix:@"#EXTINF"]){
            NSRange comma=[line rangeOfString:@"," options:NSBackwardsSearch];
            name=comma.location==NSNotFound?nil:[line substringFromIndex:comma.location+1];
        } else if([line hasPrefix:@"http://"]||[line hasPrefix:@"https://"]){
            NSURL *u=[NSURL URLWithString:line];
            if(u.host) [list addObject:@{@"name":name.length?name:u.host,@"url":line}];
            name=nil;
            if(list.count>=5000)break;
        }
    }
    if(!list.count){[self error:@"No supported HTTP streams found."];return;}
    [self addEntries:list];
}
- (void)addEntries:(NSArray*)entries {
    NSMutableSet *known=[NSMutableSet set];
    for(NSDictionary *c in channels)[known addObject:[c objectForKey:@"url"]];
    for(NSDictionary *c in entries)if(![known containsObject:[c objectForKey:@"url"]]){
        [channels addObject:c];[known addObject:[c objectForKey:@"url"]];
    }
    [[NSUserDefaults standardUserDefaults] setObject:channels forKey:@"channels"];
    [[NSUserDefaults standardUserDefaults] synchronize];
    [self refresh];
}
- (NSInteger)tableView:(UITableView*)t numberOfRowsInSection:(NSInteger)section { return visible.count; }
- (UITableViewCell*)tableView:(UITableView*)t cellForRowAtIndexPath:(NSIndexPath*)p {
    UITableViewCell *c=[t dequeueReusableCellWithIdentifier:@"TV"];
    if(!c){
        c=[[[UITableViewCell alloc] initWithStyle:UITableViewCellStyleSubtitle reuseIdentifier:@"TV"] autorelease];
        UILongPressGestureRecognizer *g=[[[UILongPressGestureRecognizer alloc] initWithTarget:self action:@selector(favoriteGesture:)] autorelease];
        [c addGestureRecognizer:g];
    }
    NSDictionary *d=[visible objectAtIndex:p.row];
    c.textLabel.text=[d objectForKey:@"name"];
    c.detailTextLabel.text=[favorites containsObject:[d objectForKey:@"url"]]?@"★ Favorite":@"Video stream";
    c.accessoryType=UITableViewCellAccessoryDisclosureIndicator;
    return c;
}
- (void)favoriteGesture:(UILongPressGestureRecognizer*)g {
    if(g.state!=UIGestureRecognizerStateBegan)return;
    NSIndexPath *p=[self.tableView indexPathForCell:(UITableViewCell*)g.view];
    if(!p)return;
    NSString *u=[[visible objectAtIndex:p.row] objectForKey:@"url"];
    if([favorites containsObject:u])[favorites removeObject:u];else [favorites addObject:u];
    [[NSUserDefaults standardUserDefaults] setObject:favorites forKey:@"favorites"];
    [[NSUserDefaults standardUserDefaults] synchronize];
    [self refresh];
}
- (void)tableView:(UITableView*)t didSelectRowAtIndexPath:(NSIndexPath*)p {
    [search resignFirstResponder];
    [t deselectRowAtIndexPath:p animated:YES];
    NSURL *u=[NSURL URLWithString:[[visible objectAtIndex:p.row] objectForKey:@"url"]];
    if(!u)return;
    MPMoviePlayerViewController *player=[[[MPMoviePlayerViewController alloc] initWithContentURL:u] autorelease];
    player.moviePlayer.controlStyle=MPMovieControlStyleFullscreen;
    player.moviePlayer.scalingMode=MPMovieScalingModeAspectFit;
    [self presentMoviePlayerViewControllerAnimated:player];
    [player.moviePlayer play];
}
- (void)dealloc { [channels release];[favorites release];[visible release];[search release];[tabs release];[super dealloc]; }
@end
@interface TVApp : UIResponder <UIApplicationDelegate>
@property(nonatomic,retain) UIWindow *window;
@end
@implementation TVApp
@synthesize window=_window;
- (BOOL)application:(UIApplication*)app didFinishLaunchingWithOptions:(NSDictionary*)opts {
    self.window=[[[UIWindow alloc] initWithFrame:[[UIScreen mainScreen] bounds]] autorelease];
    TVList *list=[[[TVList alloc] initWithStyle:UITableViewStylePlain] autorelease];
    UINavigationController *nav=[[[UINavigationController alloc] initWithRootViewController:list] autorelease];
    self.window.rootViewController=nav;
    [self.window makeKeyAndVisible];
    return YES;
}
- (void)dealloc { [_window release];[super dealloc];}
@end
int main(int argc,char **argv){NSAutoreleasePool *pool=[[NSAutoreleasePool alloc]init];int r=UIApplicationMain(argc,argv,nil,NSStringFromClass([TVApp class]));[pool drain];return r;}
OBJC
# iOS 6 supports these native UIKit, Foundation, and MediaPlayer APIs.
# Do not use modern AVPlayerViewController or SwiftUI.
"$TC/clang" -target armv7-apple-ios5.0 -B "$TC" -mlinker-version=253 -mcpu=cortex-a9 -isysroot "$SDK" -fblocks -fno-objc-arc -Os -c "$OUT/source/main.m" -o "$OUT/main.o"
(
 cd "$ROOT"
 env MallocNanoZone=0 "$TC/ld" -arch armv7 -no_pie -no_compact_unwind -iphoneos_version_min 5.0 -sdk_version 6.1 -syslibroot "sdk/iPhoneOS6.1.sdk" -search_paths_first -headerpad_max_install_names -o "TVPro-iOS6-0.1/Payload/TVPro.app/TVPro" "sdk/iPhoneOS6.1.sdk/usr/lib/crt1.3.1.o" "TVPro-iOS6-0.1/main.o" -framework UIKit -framework Foundation -framework MediaPlayer -framework CoreGraphics -lobjc -lSystem
)
"$TC/ldid" -S "$APP/TVPro"
file "$APP/TVPro" | grep -E 'Mach-O.*arm_v7'
python3 - "$APP" <<'PY'
import pathlib, plistlib,sys
p=pathlib.Path(sys.argv[1])
info={"CFBundleIdentifier":"com.iramzi.tvpro.ios6","CFBundleExecutable":"TVPro","CFBundleName":"TV Pro","CFBundleDisplayName":"TV Pro","CFBundleVersion":"1","CFBundleShortVersionString":"0.1.0","CFBundlePackageType":"APPL","MinimumOSVersion":"6.0","UIDeviceFamily":[1,2],"UIRequiredDeviceCapabilities":["armv7"],"UISupportedInterfaceOrientations":["UIInterfaceOrientationPortrait","UIInterfaceOrientationLandscapeLeft","UIInterfaceOrientationLandscapeRight"],"CFBundleDevelopmentRegion":"en"}
(p/"Info.plist").write_bytes(plistlib.dumps(info))
PY
# Produce unsigned/ad-hoc signed IPA for a jailbroken device.
rm -f "$OUT/TVPro-iOS6-0.1.ipa"
(cd "$OUT" && zip -qr "TVPro-iOS6-0.1.ipa" Payload)
python3 - "$OUT" <<'PY'
import gzip, io, pathlib, sys, tarfile
out=pathlib.Path(sys.argv[1])
control=b"Package: com.iramzi.tvpro.ios6\nName: TV Pro iOS 6\nVersion: 0.1.0\nArchitecture: iphoneos-arm\nMaintainer: iRaMzi\nSection: Multimedia\nDescription: Native IPTV client for user-provided streams.\n"
def maketar(items):
 b=io.BytesIO()
 with tarfile.open(fileobj=b,mode="w:gz",format=tarfile.USTAR_FORMAT) as t:
  for n,d,m in items:
   i=tarfile.TarInfo("./"+n);i.uid=i.gid=0;i.uname="root";i.gname="wheel";i.mode=m;i.size=len(d);t.addfile(i,io.BytesIO(d))
 return b.getvalue()
data=[("Applications/TVPro.app/"+p.name,p.read_bytes(),0o755 if p.name=="TVPro" else 0o644) for p in (out/"Payload/TVPro.app").iterdir() if p.is_file()]
post=b"#!/bin/sh\nif command -v uicache >/dev/null 2>&1; then su mobile -c uicache || true; fi\nexit 0\n"
with (out/"com.iramzi.tvpro.ios6_0.1.0_iphoneos-arm.deb").open("wb") as f:
 f.write(b"!<arch>\n")
 for n,d in [("debian-binary",b"2.0\n"),("control.tar.gz",maketar([("control",control,0o644),("postinst",post,0o755)])),("data.tar.gz",maketar(data))]:
  f.write(f"{n+'/':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(d):<10}`\n".encode());f.write(d)
  if len(d)%2:f.write(b"\n")
PY
echo "=== TV PRO iOS 6 BETA BUILD READY ==="
ls -lh "$OUT/"*.deb "$OUT/"*.ipa
echo "No files on iPhone were changed. Test with your authorized M3U or H.264/AAC HLS stream."
