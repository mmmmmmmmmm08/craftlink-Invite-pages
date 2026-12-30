set -x
cd "$W"; mkdir -p shots; sw_vers; system_profiler SPDisplaysDataType | head -30
shot() { screencapture -x "shots/$1.png"; sips -s format jpeg -s formatOptions 60 --resampleWidth 1000 "shots/$1.png" --out "shots/$1.jpg" >/dev/null; { set +x; } 2>/dev/null; echo "IMG $1 $(base64 -i "shots/$1.jpg" | tr -d "\n")"; set -x; }
(cd test/d; python3 -m http.server 8123 >/dev/null 2>&1 &)
sleep 2
open -a Safari http://127.0.0.1:8123/plain.html; sleep 25; shot aplain
for n in anim invite invite0; do open -a Safari http://127.0.0.1:8123/$n.html; sleep 8; shot b$n; done
open -a Safari https://www.apple.com/; sleep 12; shot capple
sleep 20; shot dapple
open -a Safari http://127.0.0.1:8123/invite.html; sleep 15; shot einvite
open -a Safari "https://mmmmmmmmmm08.github.io/craftlink-Invite-pages/"; sleep 10; shot flive
true
