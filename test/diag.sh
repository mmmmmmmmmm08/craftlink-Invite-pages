cd "$W"; sw_vers; mkdir -p shots
unzip -q CraftLink-Mac.zip -d /Applications; unzip -q CraftLink-Join-Mac.zip -d /Applications
swiftc -O test/look.swift -o look 2>&1 | grep error
export CRAFTLINK_BROWSER=1
look() { ./look "$2" "shots/$1.pdf" $3 "$4"; sips -s format jpeg --resampleWidth 800 "shots/$1.pdf" --out "shots/$1.jpg" >/dev/null; echo "IMG $1 $(base64 -i "shots/$1.jpg" | tr -d "\n")"; }
"/Applications/CraftLink Join.app/Contents/MacOS/CraftLink-Join" > j.log 2>&1 &
/Applications/CraftLink.app/Contents/MacOS/CraftLink > c.log 2>&1 &
sleep 12; J=$(grep -o 'http://127[^ ]*' j.log | head -1); C=$(grep -o 'http://127[^ ]*' c.log | head -1)
look join "$J" 545; look admin "$C" 1000
look cyber "$C" 1000 "document.querySelector('#design').click();setTimeout(()=>document.querySelector('.designs [data-theme=cyber]').closest('button').click(),500)"
(cd test/d; python3 -m http.server 8123 >/dev/null 2>&1 &) ; sleep 1
look invite "http://127.0.0.1:8123/invite.html#d=eyJ2IjoxLCJzIjoiMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEiLCJuIjoiVGVzdCIsImUiOiIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyIiwidCI6IjMzMzMzMzMzMzMzMzMzMzMzMzMzMzMzMzMzMzMzMzIn0" 900
true
