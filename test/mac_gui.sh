# 普通の人と同じように、zipを開いてアプリを開く
set -x
LANG=ja_JP.UTF-8; defaults write -g AppleLanguages -array ja
mkdir -p ~/Downloads shots; cd ~/Downloads; unzip -q "$W/CraftLink-Mac.zip"; unzip -q "$W/CraftLink-Join-Mac.zip"; cd "$W"
sw_vers; uname -m
for n in "CraftLink" "CraftLink Join"; do codesign --verify --deep --strict -v ~/Downloads/"$n.app" || exit 1; done
shot() { screencapture -x "shots/$1.png"; sips -s format jpeg -s formatOptions 60 --resampleWidth 1100 "shots/$1.png" --out "shots/$1.jpg" >/dev/null; { set +x; } 2>/dev/null; echo "IMG $1 $(base64 -i "shots/$1.jpg" | tr -d "\n")"; set -x; }
windows() { osascript -e 'tell application "System Events" to get {name, title of windows} of (every process whose visible is true)' || true; }
open ~/Downloads/"CraftLink Join.app"; sleep 15; ps ax | grep -i craftlink | grep -v grep; windows; shot join
ls -d /Applications/CraftLink* ; [ -d "/Applications/CraftLink Join.app" ] || { log show --last 2m --predicate 'process CONTAINS "CraftLink"' | tail -40; ls ~/Library/Logs/DiagnosticReports; cat ~/Library/Logs/DiagnosticReports/CraftLink* | head -80; exit 1; }
pgrep -fl "/Applications/CraftLink Join.app" || exit 1
L=$(python3 -c "
import json,base64
print('craftlink://join?d='+base64.urlsafe_b64encode(json.dumps({'v':1,'s':'a'*32,'e':'b'*64,'t':'c'*32,'n':'リンクの試験'}).encode()).decode().rstrip('='))")
open "$L"; sleep 5; shot link; ls ~/Library/Application\ Support/mcsync-launcher
open ~/Downloads/"CraftLink.app"; sleep 15; windows; shot admin; pgrep -fl "/Applications/CraftLink.app" || exit 1; ls ~/CraftLink ~/CraftLink/サーバーデータ
osascript -e 'quit app "CraftLink"' & sleep 6; shot quit
pgrep -fl "/Applications/CraftLink.app" && { echo 終了できない; exit 1; }
osascript -e 'tell application "System Events" to tell process "CraftLink-Join" to click button 1 of window 1' ; sleep 5; shot close
# 警告の画面（説明書の図と見比べる）
mkdir q; cd q; unzip -q "$W/CraftLink-Join-Mac.zip"; xattr -w com.apple.quarantine "0083;$(printf %x $(date +%s));Safari;" "CraftLink Join.app"; (open "CraftLink Join.app" &) ; sleep 8; cd ..; shot warning
ls ~/Library/Logs/DiagnosticReports | grep -i craft && exit 1
echo すべてOK
