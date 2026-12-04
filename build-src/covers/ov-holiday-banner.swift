// 海外區塊（/tw-hk/、/intl/）年末活動主視覺：桌機 2400×800（3:1）、手機 1080×1350（4:5）
// 只放海外區塊有的產品：眼貼 6 盒、眼霜、精華液（主站那張有膠囊，海外頁不能用）。構圖比照主站：左文字、右展示台。
// 用法（在 repo 根目錄）：swift build-src/covers/ov-holiday-banner.swift
//   → build-src/src/img/holiday-sale-ov-wide-2400.jpg、holiday-sale-ov-mobile-1080.jpg，並用 sips 產生 1200／750 寬與 AVIF
// 產品去背圖：先跑 sh build-src/covers/fetch.sh
import AppKit

let HERE = URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent().path
let SRC = "\(HERE)/src", OUT = "\(HERE)/../src/img"
let SIX = "products_eye-patches_six-boxes", JAR = "products_herbal-soothing-repair-eye-cream_herbal-soothing-repair-eye-cream-jar-front"
let SERUM = "products_herbal-lifting-revitalizing-serum_herbal-lifting-revitalizing-serum-bottle-front"
// 圖上的文字（活動內容改了要一起改，並重跑本檔）
let PILL = "WiseQuest 年末限時活動", T1 = "聖誕・元旦", T2 = "限時優惠", SUB = "眼貼買 6 盒送眼霜・精華液第 2 瓶半價", CTA = "立即選購 →", ENDS = "活動至 1/5 止"

func hex(_ s: String, _ a: CGFloat = 1) -> NSColor {
    var v: UInt64 = 0; Scanner(string: s.replacingOccurrences(of: "#", with: "")).scanHexInt64(&v)
    return NSColor(srgbRed: CGFloat((v >> 16) & 255) / 255, green: CGFloat((v >> 8) & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: a)
}
func font(_ size: CGFloat, _ weight: String = "Semibold") -> NSFont {
    NSFont(name: "PingFangTC-\(weight)", size: size) ?? NSFont.systemFont(ofSize: size, weight: .semibold)
}
// 固定亂數，每次產生的圖都一樣
var seed: UInt64 = 20261203
func rnd() -> CGFloat { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return CGFloat((seed >> 33) % 10000) / 10000 }

// ── 繪圖小工具（座標原點在左上）
func glow(_ c: CGPoint, _ r: CGFloat, _ col: NSColor, _ a: CGFloat, disc: Bool = false) {
    let cg = NSGraphicsContext.current!.cgContext; let k = col.usingColorSpace(.sRGB)!
    let cs = [k.withAlphaComponent(a).cgColor, k.withAlphaComponent(a * (disc ? 0.85 : 0.45)).cgColor, k.withAlphaComponent(0).cgColor] as CFArray
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: cs, locations: [0, disc ? 0.7 : 0.45, 1])!
    cg.drawRadialGradient(g, startCenter: c, startRadius: 0, endCenter: c, endRadius: r, options: [])
}
func line(_ a: CGPoint, _ b: CGPoint, _ w: CGFloat, _ c: NSColor) {
    let p = NSBezierPath(); p.move(to: a); p.line(to: b); p.lineWidth = w; p.lineCapStyle = .round; c.setStroke(); p.stroke()
}
func fillRect(_ r: CGRect, _ c: NSColor, radius: CGFloat = 0) { c.setFill(); NSBezierPath(roundedRect: r, xRadius: radius, yRadius: radius).fill() }
func withShadow(_ alpha: CGFloat = 0.25, blur: CGFloat = 30, dy: CGFloat = 12, _ body: () -> Void) {
    NSGraphicsContext.saveGraphicsState()
    let sh = NSShadow(); sh.shadowColor = NSColor(white: 0, alpha: alpha); sh.shadowBlurRadius = blur; sh.shadowOffset = NSSize(width: 0, height: dy); sh.set()
    body(); NSGraphicsContext.restoreGraphicsState()
}
func contactShadow(_ cx: CGFloat, _ y: CGFloat, _ w: CGFloat, _ a: CGFloat = 0.45) {
    let cg = NSGraphicsContext.current!.cgContext; cg.saveGState()
    cg.translateBy(x: cx, y: y); cg.scaleBy(x: 1, y: 0.16)
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: [NSColor(white: 0, alpha: a).cgColor, NSColor(white: 0, alpha: 0).cgColor] as CFArray, locations: [0, 1])!
    cg.drawRadialGradient(g, startCenter: .zero, startRadius: 0, endCenter: .zero, endRadius: w, options: [])
    cg.restoreGState()
}
func textWidth(_ s: String, _ f: NSFont, kern: CGFloat = 0) -> CGFloat { NSAttributedString(string: s, attributes: [.font: f, .kern: kern]).size().width }
// 單行文字：x 為左緣（align .center 時為中心）、y 為上緣
func draw(_ s: String, _ f: NSFont, _ c: NSColor, x: CGFloat, y: CGFloat, center: Bool = false, kern: CGFloat = 0, shadow: CGFloat = 0) {
    let a = NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: c, .kern: kern])
    let w = a.size().width, p = CGPoint(x: center ? x - w / 2 : x, y: y)
    if shadow > 0 { withShadow(shadow, blur: 10, dy: 4) { a.draw(at: p) } } else { a.draw(at: p) }
}
func load(_ name: String) -> NSImage {
    guard let i = NSImage(contentsOfFile: "\(SRC)/\(name).png") else { fatalError("缺少素材 \(name).png；請先執行 sh build-src/covers/fetch.sh") }
    return i
}
// 去背圖裡實際有內容的範圍（佔整張圖的比例：左、上、右、下），用來精準對齊底部、中心與高度
func alphaBox(_ img: NSImage) -> (CGFloat, CGFloat, CGFloat, CGFloat) {
    guard let rep = NSBitmapImageRep(data: img.tiffRepresentation!), rep.hasAlpha, let d = rep.bitmapData else { return (0, 0, 1, 1) }
    let w = rep.pixelsWide, h = rep.pixelsHigh, spp = rep.samplesPerPixel, bps = rep.bitsPerSample / 8, bpr = rep.bytesPerRow
    let ai = rep.bitmapFormat.contains(.alphaFirst) ? 0 : spp - 1
    var x0 = w, y0 = h, x1 = 0, y1 = 0
    for y in stride(from: 0, to: h, by: 2) { for x in stride(from: 0, to: w, by: 2) {
        let o = y * bpr + (x * spp + ai) * bps
        if max(d[o], d[o + bps - 1]) > 30 { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y) }
    } }
    return (CGFloat(x0) / CGFloat(w), CGFloat(y0) / CGFloat(h), CGFloat(x1 + 2) / CGFloat(w), CGFloat(y1 + 2) / CGFloat(h))
}
var BOXES: [String: (NSImage, (CGFloat, CGFloat, CGFloat, CGFloat))] = [:]
@discardableResult
func product(_ name: String, cx: CGFloat, bottom: CGFloat, h: CGFloat, shadow: CGFloat = 0.5) -> CGRect {
    if BOXES[name] == nil { let i = load(name); BOXES[name] = (i, alphaBox(i)) }
    let (img, b) = BOXES[name]!
    let fh = h / (b.3 - b.1), fw = fh * img.size.width / img.size.height, bw = (b.2 - b.0) * fw
    if shadow > 0 { contactShadow(cx, bottom - 2, bw * 0.72, shadow) }
    img.draw(in: CGRect(x: cx - (b.0 + b.2) / 2 * fw, y: bottom - b.3 * fh, width: fw, height: fh), from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: [.interpolation: NSImageInterpolation.high])
    return CGRect(x: cx - bw / 2, y: bottom - h, width: bw, height: h)
}
// 松枝：沿二次曲線長出兩側針葉，點綴紅色漿果（同 bg-evergreen.swift）
func branch(from p0: CGPoint, ctrl: CGPoint, to p1: CGPoint, needle: CGFloat, berries: Int) {
    func pt(_ t: CGFloat) -> CGPoint {
        let u = 1 - t
        return CGPoint(x: u * u * p0.x + 2 * u * t * ctrl.x + t * t * p1.x, y: u * u * p0.y + 2 * u * t * ctrl.y + t * t * p1.y)
    }
    let stem = NSBezierPath(); stem.move(to: p0); stem.curve(to: p1, controlPoint1: CGPoint(x: (p0.x + 2 * ctrl.x) / 3, y: (p0.y + 2 * ctrl.y) / 3), controlPoint2: CGPoint(x: (p1.x + 2 * ctrl.x) / 3, y: (p1.y + 2 * ctrl.y) / 3))
    stem.lineWidth = needle * 0.12; hex("#3B2A1A", 0.9).setStroke(); stem.stroke()
    for layer in 0..<2 {
        let n = 100
        for i in 0..<n {
            let t = CGFloat(i) / CGFloat(n), a = pt(t), b = pt(min(1, t + 0.01))
            let ang = atan2(b.y - a.y, b.x - a.x)
            for side in [-1.0, 1.0] as [CGFloat] {
                for _ in 0..<2 {
                    let len = needle * (0.5 + 0.5 * sin(.pi * min(1, t * 1.15))) * (0.7 + 0.6 * rnd())
                    let dd = ang + side * (0.45 + 0.8 * rnd())
                    let col = layer == 0 ? hex(["#0D2E21", "#123A2A", "#0F3325"][Int(rnd() * 3) % 3]) : hex(["#1F5C42", "#246A4B", "#2D7653"][Int(rnd() * 3) % 3], 0.9)
                    let s = CGPoint(x: a.x + (rnd() - 0.5) * 4, y: a.y + (rnd() - 0.5) * 4)
                    line(s, CGPoint(x: s.x + cos(dd) * len, y: s.y + sin(dd) * len), (layer == 0 ? 3.2 : 2.2) * needle / 46, col)
                }
            }
        }
    }
    for k in 0..<berries { berryCluster(pt(0.35 + 0.5 * CGFloat(k) / CGFloat(max(1, berries - 1))), needle * 0.2) }
}
func berryCluster(_ c: CGPoint, _ r: CGFloat) {
    for (dx, dy) in [(-1.1, 0.2), (0.0, -0.6), (1.1, 0.25), (0.1, 0.9)] as [(CGFloat, CGFloat)] {
        let bc = CGPoint(x: c.x + dx * r * 1.15, y: c.y + dy * r)
        withShadow(0.3, blur: 4, dy: 2) { hex("#A3231F").setFill(); NSBezierPath(ovalIn: CGRect(x: bc.x - r, y: bc.y - r, width: r * 2, height: r * 2)).fill() }
        hex("#FFD9C9", 0.75).setFill(); NSBezierPath(ovalIn: CGRect(x: bc.x - r * 0.5, y: bc.y - r * 0.6, width: r * 0.5, height: r * 0.5)).fill()
    }
}
// 金色聖誕球
func bauble(_ c: CGPoint, _ r: CGFloat) {
    contactShadow(c.x, c.y + r - 2, r * 1.3, 0.45)
    let cg = NSGraphicsContext.current!.cgContext
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: [hex("#FFF2C4").cgColor, hex("#E2B85E").cgColor, hex("#9C6B22").cgColor] as CFArray, locations: [0, 0.45, 1])!
    cg.saveGState(); cg.addEllipse(in: CGRect(x: c.x - r, y: c.y - r, width: r * 2, height: r * 2)); cg.clip()
    cg.drawRadialGradient(g, startCenter: CGPoint(x: c.x - r * 0.35, y: c.y - r * 0.4), startRadius: 0, endCenter: c, endRadius: r * 1.05, options: [.drawsAfterEndLocation])
    for _ in 0..<40 { let p = CGPoint(x: c.x + (rnd() - 0.5) * r * 1.8, y: c.y + (rnd() - 0.5) * r * 1.8); NSColor(white: 1, alpha: 0.35 * rnd()).setFill(); NSBezierPath(ovalIn: CGRect(x: p.x, y: p.y, width: 2.5, height: 2.5)).fill() }
    cg.restoreGState()
    fillRect(CGRect(x: c.x - r * 0.22, y: c.y - r * 1.12, width: r * 0.44, height: r * 0.24), hex("#C9A253"), radius: 3)
}
// 禮盒：酒紅盒＋金色緞帶與蝴蝶結
func bow(_ c: CGPoint, _ s: CGFloat, _ col: NSColor, _ dark: NSColor) {
    for side in [-1.0, 1.0] as [CGFloat] {
        let t = NSBezierPath(); t.move(to: c)
        t.line(to: CGPoint(x: c.x + side * s * 0.62, y: c.y + s * 0.95)); t.line(to: CGPoint(x: c.x + side * s * 0.42, y: c.y + s * 0.82))
        t.line(to: CGPoint(x: c.x + side * s * 0.26, y: c.y + s * 1.0)); t.close(); dark.setFill(); t.fill()
    }
    for side in [-1.0, 1.0] as [CGFloat] {
        let p = NSBezierPath(); p.move(to: c)
        p.curve(to: CGPoint(x: c.x + side * s, y: c.y - s * 0.5), controlPoint1: CGPoint(x: c.x + side * s * 0.2, y: c.y - s * 0.8), controlPoint2: CGPoint(x: c.x + side * s * 0.8, y: c.y - s * 0.95))
        p.curve(to: c, controlPoint1: CGPoint(x: c.x + side * s * 1.2, y: c.y - s * 0.05), controlPoint2: CGPoint(x: c.x + side * s * 0.45, y: c.y + s * 0.2))
        withShadow(0.25, blur: 8, dy: 3) { col.setFill(); p.fill() }
        let f = NSBezierPath(); f.move(to: c)
        f.curve(to: CGPoint(x: c.x + side * s * 0.62, y: c.y - s * 0.42), controlPoint1: CGPoint(x: c.x + side * s * 0.25, y: c.y - s * 0.45), controlPoint2: CGPoint(x: c.x + side * s * 0.5, y: c.y - s * 0.55))
        f.lineWidth = s * 0.07; dark.withAlphaComponent(0.6).setStroke(); f.stroke()
    }
    fillRect(CGRect(x: c.x - s * 0.17, y: c.y - s * 0.2, width: s * 0.34, height: s * 0.36), dark, radius: s * 0.1)
}
func giftBox(_ r: CGRect) {
    let box = hex("#8E1C24"), ribbon = hex("#D8B261")
    contactShadow(r.midX, r.maxY - 2, r.width * 0.62, 0.5)
    fillRect(r, box, radius: 6)
    NSGradient(colors: [NSColor(white: 1, alpha: 0.08), NSColor(white: 0, alpha: 0.28)], atLocations: [0, 1], colorSpace: .sRGB)!.draw(in: NSBezierPath(roundedRect: r, xRadius: 6, yRadius: 6), angle: 0)
    let lid = CGRect(x: r.minX - 10, y: r.minY - 6, width: r.width + 20, height: r.height * 0.22)
    withShadow(0.3, blur: 10, dy: 5) { fillRect(lid, box.blended(withFraction: 0.12, of: .white)!, radius: 5) }
    let band = r.width * 0.13
    fillRect(CGRect(x: r.midX - band / 2, y: lid.minY, width: band, height: r.maxY - lid.minY), ribbon)
    fillRect(CGRect(x: r.minX, y: lid.maxY + (r.maxY - lid.maxY) * 0.45 - band / 2, width: r.width, height: band), ribbon)
    bow(CGPoint(x: r.midX, y: lid.minY + 2), r.width * 0.36, ribbon, ribbon.blended(withFraction: 0.35, of: .black)!)
}
// 大理石圓台：側面＋頂面橢圓，頂面加幾道淡紋路
func pedestal(cx: CGFloat, top: CGFloat, w: CGFloat, eh: CGFloat, side: CGFloat) {
    contactShadow(cx, top + side + eh * 0.35, w * 0.6, 0.55)
    let bottomE = CGRect(x: cx - w / 2, y: top + side - eh / 2, width: w, height: eh)
    let body = NSBezierPath(rect: CGRect(x: cx - w / 2, y: top, width: w, height: side)); body.append(NSBezierPath(ovalIn: bottomE))
    NSGradient(colors: [hex("#B9A383"), hex("#DCCDB2"), hex("#E9DDC6"), hex("#C7B190"), hex("#9E8765")], atLocations: [0, 0.25, 0.5, 0.8, 1], colorSpace: .sRGB)!.draw(in: body, angle: 0)
    let topE = NSBezierPath(ovalIn: CGRect(x: cx - w / 2, y: top - eh / 2, width: w, height: eh))
    NSGradient(colors: [hex("#FBF6EC"), hex("#EDE3D1"), hex("#D9CAAE")], atLocations: [0, 0.55, 1], colorSpace: .sRGB)!.draw(in: topE, relativeCenterPosition: NSPoint(x: -0.2, y: 0.4))
    NSGraphicsContext.saveGraphicsState(); topE.addClip()
    for k in 0..<5 {
        let v = NSBezierPath(); let y0 = top - eh * 0.4 + CGFloat(k) * eh * 0.2
        v.move(to: CGPoint(x: cx - w * 0.55, y: y0 + eh * 0.1 * rnd()))
        v.curve(to: CGPoint(x: cx + w * 0.55, y: y0 + eh * 0.3 * rnd()), controlPoint1: CGPoint(x: cx - w * 0.15, y: y0 - eh * 0.3 * rnd()), controlPoint2: CGPoint(x: cx + w * 0.2, y: y0 + eh * 0.4 * rnd()))
        v.lineWidth = 1.5 + 2 * rnd(); hex("#B8A585", 0.25).setStroke(); v.stroke()
    }
    NSGraphicsContext.restoreGraphicsState()
    let rim = NSBezierPath(ovalIn: CGRect(x: cx - w / 2 + 2, y: top - eh / 2 + 2, width: w - 4, height: eh - 4)); rim.lineWidth = 3; NSColor(white: 1, alpha: 0.55).setStroke(); rim.stroke()
}
// 背景：松綠牆面、金色柔焦光點、細雪；area 是光點的範圍（比例）
func background(_ W: CGFloat, _ H: CGFloat, vertical: Bool, bokeh: CGRect, warm: CGPoint) {
    NSGradient(colors: [hex("#0A281E"), hex("#103A2C"), hex("#17493A")], atLocations: [0, 0.55, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H), angle: vertical ? 90 : 0)
    glow(warm, max(W, H) * 0.42, hex("#2F7D5C"), 0.55)
    glow(CGPoint(x: warm.x, y: warm.y + H * 0.08), max(W, H) * 0.22, hex("#FFF4DC"), 0.16)
    let cols = [hex("#E9C46A"), hex("#F6DC9C"), hex("#FFF1C9"), hex("#D9A441"), hex("#C8463D")]
    let s = max(W, H) / 1672
    for _ in 0..<70 {
        let x = W * (bokeh.minX + bokeh.width * rnd()), y = H * (bokeh.minY + bokeh.height * rnd())
        let r = (12 + 54 * rnd() * rnd()) * s
        glow(CGPoint(x: x, y: y), r, cols[Int(rnd() * CGFloat(cols.count)) % cols.count], (0.08 + 0.2 * rnd()) * (r > 40 * s ? 0.6 : 1), disc: true)
    }
    for _ in 0..<30 { glow(CGPoint(x: W * (bokeh.minX + bokeh.width * rnd()), y: H * (bokeh.minY + bokeh.height * rnd())), (9 + 6 * rnd()) * s, hex("#FFE9B0"), 0.5, disc: true) }
    for _ in 0..<160 {
        let x = W * rnd(), y = H * rnd(), r = (1 + 2.2 * rnd()) * s
        NSColor(white: 1, alpha: 0.1 + 0.25 * rnd()).setFill(); NSBezierPath(ovalIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)).fill()
    }
}
func lights(from p0: CGPoint, to p1: CGPoint, sag: CGFloat, n: Int, s: CGFloat) {
    let wire = NSBezierPath(); wire.lineWidth = 2.5 * s
    for i in 0...60 {
        let t = CGFloat(i) / 60, pt = CGPoint(x: p0.x + (p1.x - p0.x) * t, y: p0.y + (p1.y - p0.y) * t + sag * 4 * t * (1 - t))
        if i == 0 { wire.move(to: pt) } else { wire.line(to: pt) }
    }
    hex("#0A1F18", 0.8).setStroke(); wire.stroke()
    for i in 1..<n {
        let t = CGFloat(i) / CGFloat(n), pt = CGPoint(x: p0.x + (p1.x - p0.x) * t, y: p0.y + (p1.y - p0.y) * t + sag * 4 * t * (1 - t) + 12 * s)
        let c = i % 3 == 0 ? hex("#F2A65A") : hex("#FFE7B8")
        glow(pt, 40 * s, c, 0.6); c.setFill(); NSBezierPath(ovalIn: CGRect(x: pt.x - 7 * s, y: pt.y - 9 * s, width: 14 * s, height: 18 * s)).fill()
    }
}
// 活動名稱膠囊與「立即選購」按鈕
func pillOutline(_ s: String, x: CGFloat, y: CGFloat, size: CGFloat, center: Bool = false) {
    let f = font(size), w = textWidth(s, f, kern: size * 0.06) + size * 1.4, h = size * 1.75, x0 = center ? x - w / 2 : x
    let r = CGRect(x: x0, y: y, width: w, height: h)
    fillRect(r, hex("#E2B562", 0.12), radius: h / 2)
    let p = NSBezierPath(roundedRect: r.insetBy(dx: 1.5, dy: 1.5), xRadius: h / 2, yRadius: h / 2); p.lineWidth = 3; hex("#D9B46A", 0.85).setStroke(); p.stroke()
    draw(s, f, hex("#F6DFAE"), x: x0 + size * 0.7, y: y + (h - size * 1.42) / 2, kern: size * 0.06)
}
func ctaButton(x: CGFloat, y: CGFloat, size: CGFloat) -> CGFloat {
    let f = font(size), w = textWidth(CTA, f, kern: size * 0.06) + size * 2.2, h = size * 2.1
    let r = CGRect(x: x, y: y, width: w, height: h)
    withShadow(0.35, blur: 18, dy: 8) { fillRect(r, hex("#D7AF62"), radius: h / 2) }
    NSGradient(colors: [hex("#F4DB9E"), hex("#DDB467"), hex("#BF9142")], atLocations: [0, 0.5, 1], colorSpace: .sRGB)!.draw(in: NSBezierPath(roundedRect: r, xRadius: h / 2, yRadius: h / 2), angle: -90)
    draw(CTA, f, hex("#123826"), x: x + size * 1.1, y: y + (h - size * 1.42) / 2, kern: size * 0.06)
    return w
}

func render(_ W: CGFloat, _ H: CGFloat, _ file: String, _ body: () -> Void) {
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    let g = NSGraphicsContext(bitmapImageRep: rep)!; let ctx = g.cgContext
    ctx.translateBy(x: 0, y: H); ctx.scaleBy(x: 1, y: -1)  // 原點改到左上
    NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: true)
    body()
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.88])!.write(to: URL(fileURLWithPath: "\(OUT)/\(file)"))
    print("寫入 build-src/src/img/\(file)")
}

// ── 桌機 2400×800：左文字、右展示台
render(2400, 800, "holiday-sale-ov-wide-2400.jpg") {
    let W: CGFloat = 2400, H: CGFloat = 800
    background(W, H, vertical: false, bokeh: CGRect(x: 0.46, y: 0.02, width: 0.54, height: 0.72), warm: CGPoint(x: 1730, y: 400))
    NSGradient(colors: [hex("#071E16", 0.55), hex("#071E16", 0)], atLocations: [0, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W * 0.5, height: H), angle: 0)
    lights(from: CGPoint(x: W * 0.47, y: 30), to: CGPoint(x: W * 0.80, y: 18), sag: 90, n: 12, s: 1.3)
    branch(from: CGPoint(x: W + 50, y: H * 0.14), ctrl: CGPoint(x: W * 0.93, y: H * 0.20), to: CGPoint(x: W * 0.81, y: H * 0.06), needle: 56, berries: 2)
    branch(from: CGPoint(x: W + 30, y: -30), ctrl: CGPoint(x: W * 0.955, y: H * 0.06), to: CGPoint(x: W * 0.885, y: H * 0.34), needle: 50, berries: 1)
    branch(from: CGPoint(x: 1090, y: 790), ctrl: CGPoint(x: 1130, y: 650), to: CGPoint(x: 1270, y: 600), needle: 46, berries: 1)
    branch(from: CGPoint(x: 2420, y: 700), ctrl: CGPoint(x: 2330, y: 590), to: CGPoint(x: 2200, y: 575), needle: 44, berries: 1)
    pedestal(cx: 1730, top: 610, w: 1080, eh: 130, side: 72)
    giftBox(CGRect(x: 2000, y: 352, width: 250, height: 240))
    product(SERUM, cx: 1395, bottom: 640, h: 390)
    product(SIX, cx: 1730, bottom: 655, h: 440)
    product(JAR, cx: 2045, bottom: 668, h: 150)
    bauble(CGPoint(x: 1225, y: 640), 34); bauble(CGPoint(x: 2215, y: 650), 30); bauble(CGPoint(x: 1570, y: 668), 20)
    berryCluster(CGPoint(x: 1268, y: 668), 11); berryCluster(CGPoint(x: 2160, y: 676), 10)
    // 文字
    let x: CGFloat = 150
    pillOutline(PILL, x: x, y: 96, size: 38)
    draw(T1, font(150), hex("#FFF6E8"), x: x - 6, y: 190, kern: 9, shadow: 0.25)
    draw(T2, font(150), hex("#EAC77F"), x: x - 6, y: 360, kern: 9, shadow: 0.25)
    draw(SUB, font(48, "Medium"), NSColor(white: 1, alpha: 0.92), x: x, y: 560, kern: 2)
    let cw = ctaButton(x: x, y: 648, size: 44)
    draw(ENDS, font(36, "Medium"), NSColor(white: 1, alpha: 0.85), x: x + cw + 40, y: 648 + (92.4 - 51) / 2)
}

// ── 手機 1080×1350：上文字（置中）、下展示台
render(1080, 1350, "holiday-sale-ov-mobile-1080.jpg") {
    let W: CGFloat = 1080, H: CGFloat = 1350
    background(W, H, vertical: true, bokeh: CGRect(x: 0, y: 0.45, width: 1, height: 0.5), warm: CGPoint(x: 540, y: 1000))
    NSGradient(colors: [hex("#071E16", 0.5), hex("#071E16", 0)], atLocations: [0, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H * 0.62), angle: 90)
    branch(from: CGPoint(x: W + 40, y: H * 0.06), ctrl: CGPoint(x: W * 0.9, y: H * 0.1), to: CGPoint(x: W * 0.74, y: H * 0.02), needle: 42, berries: 1)
    branch(from: CGPoint(x: -40, y: H * 0.05), ctrl: CGPoint(x: W * 0.1, y: H * 0.09), to: CGPoint(x: W * 0.26, y: H * 0.015), needle: 40, berries: 1)
    lights(from: CGPoint(x: W * 0.06, y: H * 0.6), to: CGPoint(x: W * 0.94, y: H * 0.6), sag: 60, n: 11, s: 1.0)
    branch(from: CGPoint(x: -30, y: 1250), ctrl: CGPoint(x: 40, y: 1120), to: CGPoint(x: 190, y: 1090), needle: 42, berries: 1)
    branch(from: CGPoint(x: 1110, y: 1230), ctrl: CGPoint(x: 1040, y: 1110), to: CGPoint(x: 900, y: 1100), needle: 40, berries: 1)
    pedestal(cx: 540, top: 1190, w: 990, eh: 140, side: 74)
    giftBox(CGRect(x: 770, y: 925, width: 230, height: 225))
    product(SERUM, cx: 255, bottom: 1218, h: 390)
    product(SIX, cx: 545, bottom: 1232, h: 430)
    product(JAR, cx: 845, bottom: 1246, h: 140)
    bauble(CGPoint(x: 105, y: 1238), 32); bauble(CGPoint(x: 985, y: 1250), 28)
    berryCluster(CGPoint(x: 150, y: 1262), 10); berryCluster(CGPoint(x: 930, y: 1268), 9)
    let cx = W / 2
    pillOutline(PILL, x: cx, y: 70, size: 34, center: true)
    draw(T1, font(132), hex("#FFF6E8"), x: cx, y: 150, center: true, kern: 8, shadow: 0.25)
    draw(T2, font(132), hex("#EAC77F"), x: cx, y: 300, center: true, kern: 8, shadow: 0.25)
    draw(SUB, font(42, "Medium"), NSColor(white: 1, alpha: 0.92), x: cx, y: 478, center: true, kern: 1.5)
    let f = font(40), cw = textWidth(CTA, f, kern: 2.4) + 88, ew = textWidth(ENDS, font(32, "Medium")), gap: CGFloat = 30
    let x0 = cx - (cw + gap + ew) / 2
    _ = ctaButton(x: x0, y: 556, size: 40)
    draw(ENDS, font(32, "Medium"), NSColor(white: 1, alpha: 0.85), x: x0 + cw + gap, y: 556 + (84 - 45) / 2)
}

// 縮圖與 AVIF（網頁用 1200／750 寬，大圖給高解析螢幕）
func sips(_ args: [String]) { let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/sips"); p.arguments = args; p.standardOutput = FileHandle.nullDevice; try! p.run(); p.waitUntilExit() }
for (big, small, w) in [("holiday-sale-ov-wide-2400", "holiday-sale-ov-wide-1200", "1200"), ("holiday-sale-ov-mobile-1080", "holiday-sale-ov-mobile-750", "750")] {
    sips(["--resampleWidth", w, "-s", "formatOptions", "84", "\(OUT)/\(big).jpg", "--out", "\(OUT)/\(small).jpg"])
    for n in [big, small] { sips(["-s", "format", "avif", "-s", "formatOptions", "60", "\(OUT)/\(n).jpg", "--out", "\(OUT)/\(n).avif"]) }
}
print("縮圖與 AVIF 完成")
