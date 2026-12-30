import WebKit
import AppKit
let a = CommandLine.arguments
class D: NSObject, WKNavigationDelegate {
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
      let js = "(()=>{const v=[...document.querySelectorAll('button,h1,h2')].filter(e=>e.offsetParent&&getComputedStyle(e).opacity>0.9).map(e=>{const r=e.getBoundingClientRect();return e.textContent.trim().slice(0,16)+'@'+Math.round(r.x)+','+Math.round(r.y)+','+Math.round(r.width)+'x'+Math.round(r.height)});return navigator.userAgent.slice(-40)+' over='+(document.documentElement.scrollWidth-innerWidth)+'\\n'+v.join(' | ')})()"
      w.evaluateJavaScript(a.count > 4 ? a[4] : "0") { _, e in
        if let e = e { print("JSエラー", e) }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
          w.evaluateJavaScript(js) { r, e in print(r ?? e!)
            w.createPDF { r in
              if case .success(let d) = r { try! d.write(to: URL(fileURLWithPath: a[2])) } else { print("PDFなし") }
              exit(0) } } } } } }
  func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { print(e); exit(1) }
}
let app = NSApplication.shared
let w = WKWebView(frame: NSRect(x: 0, y: 0, width: Int(a[3])!, height: 760)), d = D()
let win = NSWindow(contentRect: w.frame, styleMask: [.titled], backing: .buffered, defer: false)
win.contentView = w; win.makeKeyAndOrderFront(nil); w.navigationDelegate = d
w.load(URLRequest(url: URL(string: a[1])!)); app.run()
