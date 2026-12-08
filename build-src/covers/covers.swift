// 選購指南文章封面：1200×675 JPEG，輸出到 build-src/src/img/post-<slug>.jpg
// 背景：build-src/covers/bg/（設計好的情境圖）；產品與草本實拍：先跑 sh build-src/covers/fetch.sh
// 用法（在 repo 根目錄）：swift build-src/covers/covers.swift [slug]   不加 slug = 全部重畫
import AppKit

let W: CGFloat = 1200, H: CGFloat = 675
let HERE = URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent().path
let SRC = "\(HERE)/src", BG = "\(HERE)/bg", OUT = "\(HERE)/../src/img"
let ONLY = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : nil

func hex(_ s: String, _ a: CGFloat = 1) -> NSColor {
    var v: UInt64 = 0; Scanner(string: s.replacingOccurrences(of: "#", with: "")).scanHexInt64(&v)
    return NSColor(srgbRed: CGFloat((v >> 16) & 255) / 255, green: CGFloat((v >> 8) & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: a)
}
func font(_ size: CGFloat, _ weight: String = "Semibold") -> NSFont {
    NSFont(name: "PingFangTC-\(weight)", size: size) ?? NSFont.systemFont(ofSize: size, weight: weight == "Regular" ? .regular : .semibold)
}

struct Palette { let accent, ink: NSColor }
let PAL: [String: Palette] = [
    "eye": Palette(accent: hex("#1A6B3A"), ink: hex("#08200F")), "skin": Palette(accent: hex("#006B6B"), ink: hex("#062A2A")),
    "sleep": Palette(accent: hex("#2A3A6B"), ink: hex("#141C38")), "vitality": Palette(accent: hex("#8B3A1A"), ink: hex("#3A1A0A")),
    "general": Palette(accent: hex("#1A6B3A"), ink: hex("#08200F")), "thanks": Palette(accent: hex("#8E3B16"), ink: hex("#3B1607")),
    "holiday": Palette(accent: hex("#A02C2C"), ink: hex("#3A1010")), "dental": Palette(accent: hex("#4B2080"), ink: hex("#1E0D38")),
]

// ── 繪圖小工具（座標原點在左上）
func fillRect(_ r: CGRect, _ c: NSColor, radius: CGFloat = 0) { c.setFill(); NSBezierPath(roundedRect: r, xRadius: radius, yRadius: radius).fill() }
func circle(_ c: CGPoint, _ rad: CGFloat, _ col: NSColor) { col.setFill(); NSBezierPath(ovalIn: CGRect(x: c.x - rad, y: c.y - rad, width: rad * 2, height: rad * 2)).fill() }
func withShadow(_ alpha: CGFloat = 0.2, blur: CGFloat = 28, dy: CGFloat = -12, _ body: () -> Void) {
    NSGraphicsContext.saveGraphicsState()
    let sh = NSShadow(); sh.shadowColor = NSColor(white: 0, alpha: alpha); sh.shadowBlurRadius = blur; sh.shadowOffset = NSSize(width: 0, height: dy); sh.set()
    body(); NSGraphicsContext.restoreGraphicsState()
}
@discardableResult
func text(_ s: String, _ f: NSFont, _ c: NSColor, _ r: CGRect, align: NSTextAlignment = .left, line: CGFloat = 1.18) -> CGFloat {
    let p = NSMutableParagraphStyle(); p.alignment = align; p.lineHeightMultiple = line; p.lineBreakMode = .byWordWrapping
    let a = NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: c, .paragraphStyle: p])
    let h = a.boundingRect(with: CGSize(width: r.width, height: 2000), options: [.usesLineFragmentOrigin, .usesFontLeading]).height
    a.draw(with: CGRect(x: r.minX, y: r.minY, width: r.width, height: h + 4), options: [.usesLineFragmentOrigin, .usesFontLeading])
    return h
}
func textWidth(_ s: String, _ f: NSFont) -> CGFloat { NSAttributedString(string: s, attributes: [.font: f]).size().width }
func label(_ s: String, centerX: CGFloat, y: CGFloat, size: CGFloat = 22, color: NSColor) {
    let f = font(size); let w = textWidth(s, f)
    text(s, f, color, CGRect(x: centerX - w / 2 - 2, y: y, width: w + 6, height: size * 1.6))
}
func chip(_ s: String, centerX: CGFloat, y: CGFloat, _ pal: Palette, size: CGFloat = 19) {
    let f = font(size); let w = textWidth(s, f) + 28
    withShadow(0.12, blur: 12, dy: -4) { fillRect(CGRect(x: centerX - w / 2, y: y, width: w, height: size + 19), .white, radius: (size + 19) / 2) }
    text(s, f, pal.accent, CGRect(x: centerX - w / 2 + 14, y: y + 7, width: w, height: size + 10))
}
func panel(_ r: CGRect, alpha: CGFloat = 0.78) { withShadow(0.14, blur: 30, dy: -10) { fillRect(r, NSColor(white: 1, alpha: alpha), radius: 24) } }
func load(_ path: String) -> NSImage {
    guard let i = NSImage(contentsOfFile: path) else { fatalError("缺少素材 \(path)；請先執行 sh build-src/covers/fetch.sh") }
    return i
}
// 等比縮放放進框內（不裁切），底部對齊，可加陰影
@discardableResult
func imageFit(_ name: String, _ r: CGRect, shadow: Bool = true, anchorBottom: Bool = true) -> CGRect {
    let img = load("\(SRC)/\(name).png"); let s = min(r.width / img.size.width, r.height / img.size.height)
    let w = img.size.width * s, h = img.size.height * s
    let dst = CGRect(x: r.midX - w / 2, y: anchorBottom ? r.maxY - h : r.midY - h / 2, width: w, height: h)
    let draw = { img.draw(in: dst, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: [.interpolation: NSImageInterpolation.high]) }
    if shadow { withShadow { draw() } } else { draw() }
    return dst
}
// 草本實拍是白底：放在白色卡片上，下方標名稱
func herbCard(_ name: String, _ title: String, _ r: CGRect, _ pal: Palette) {
    withShadow(0.16, blur: 26, dy: -10) { fillRect(r, .white, radius: 22) }
    imageFit(name, CGRect(x: r.minX + 14, y: r.minY + 14, width: r.width - 28, height: r.height - 64), shadow: false, anchorBottom: false)
    label(title, centerX: r.midX, y: r.maxY - 46, size: 24, color: pal.accent)
}

// ── 2026-12 新增：柔光、接觸陰影、旋轉、產品定位、蝴蝶結、禮盒、展示台、草本圓章、小圖示
func glowAt(_ c: CGPoint, _ r: CGFloat, _ col: NSColor, _ a: CGFloat) {
    let cg = NSGraphicsContext.current!.cgContext; let k = col.usingColorSpace(.sRGB)!
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: [k.withAlphaComponent(a).cgColor, k.withAlphaComponent(a * 0.4).cgColor, k.withAlphaComponent(0).cgColor] as CFArray, locations: [0, 0.5, 1])!
    cg.drawRadialGradient(g, startCenter: c, startRadius: 0, endCenter: c, endRadius: r, options: [])
}
func contactShadow(_ cx: CGFloat, _ y: CGFloat, _ w: CGFloat, _ a: CGFloat = 0.42) {
    let cg = NSGraphicsContext.current!.cgContext; cg.saveGState()
    cg.translateBy(x: cx, y: y); cg.scaleBy(x: 1, y: 0.14)
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: [NSColor(white: 0, alpha: a).cgColor, NSColor(white: 0, alpha: 0).cgColor] as CFArray, locations: [0, 1])!
    cg.drawRadialGradient(g, startCenter: .zero, startRadius: 0, endCenter: .zero, endRadius: w, options: [])
    cg.restoreGState()
}
func rotated(_ deg: CGFloat, around c: CGPoint, _ body: () -> Void) {
    let cg = NSGraphicsContext.current!.cgContext; cg.saveGState()
    cg.translateBy(x: c.x, y: c.y); cg.rotate(by: deg * .pi / 180); cg.translateBy(x: -c.x, y: -c.y)
    body(); cg.restoreGState()
}
// 產品去背圖的瓶身實際範圍（佔整張圖的比例：左、上、右、下），用來精準對齊中心、底部與高度
let DENTA = "products_dentaforte_dentaforte-bottle-front", SERUM = "products_herbal-lifting-revitalizing-serum_herbal-lifting-revitalizing-serum-bottle-front"
let BOX: [String: (CGFloat, CGFloat, CGFloat, CGFloat)] = [DENTA: (0.204, 0.006, 0.785, 0.998), SERUM: (0.258, 0.014, 0.742, 0.979)]
@discardableResult
func product(_ name: String, cx: CGFloat, bottom: CGFloat, h: CGFloat, shadow: CGFloat = 0.42) -> CGRect {
    let img = load("\(SRC)/\(name).png"); let b = BOX[name]!
    let fh = h / (b.3 - b.1), fw = fh * img.size.width / img.size.height, bw = (b.2 - b.0) * fw
    if shadow > 0 { contactShadow(cx, bottom - 2, bw * 0.75, shadow) }
    img.draw(in: CGRect(x: cx - (b.0 + b.2) / 2 * fw, y: bottom - b.3 * fh, width: fw, height: fh), from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: [.interpolation: NSImageInterpolation.high])
    return CGRect(x: cx - bw / 2, y: bottom - h, width: bw, height: h)
}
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
        withShadow(0.2, blur: 6, dy: -2) { col.setFill(); p.fill() }
        let f = NSBezierPath(); f.move(to: c)
        f.curve(to: CGPoint(x: c.x + side * s * 0.62, y: c.y - s * 0.42), controlPoint1: CGPoint(x: c.x + side * s * 0.25, y: c.y - s * 0.45), controlPoint2: CGPoint(x: c.x + side * s * 0.5, y: c.y - s * 0.55))
        f.lineWidth = s * 0.07; dark.withAlphaComponent(0.6).setStroke(); f.stroke()
    }
    fillRect(CGRect(x: c.x - s * 0.17, y: c.y - s * 0.2, width: s * 0.34, height: s * 0.36), dark, radius: s * 0.1)
}
func giftBox(_ r: CGRect, box: NSColor, ribbon: NSColor) {
    contactShadow(r.midX, r.maxY - 2, r.width * 0.62, 0.5)
    fillRect(r, box, radius: 6)
    NSGradient(colors: [NSColor(white: 0, alpha: 0), NSColor(white: 0, alpha: 0.18)], atLocations: [0.3, 1], colorSpace: .sRGB)!.draw(in: NSBezierPath(roundedRect: r, xRadius: 6, yRadius: 6), angle: 0)
    let lid = CGRect(x: r.minX - 8, y: r.minY - 4, width: r.width + 16, height: r.height * 0.24)
    withShadow(0.25, blur: 8, dy: -4) { fillRect(lid, box.blended(withFraction: 0.12, of: .white)!, radius: 5) }
    let band = r.width * 0.13
    fillRect(CGRect(x: r.midX - band / 2, y: lid.minY, width: band, height: r.maxY - lid.minY), ribbon)
    fillRect(CGRect(x: r.minX, y: lid.maxY + (r.maxY - lid.maxY) / 2 - band / 2, width: r.width, height: band), ribbon)
    bow(CGPoint(x: r.midX, y: lid.minY + 2), r.width * 0.34, ribbon, ribbon.blended(withFraction: 0.35, of: .black)!)
}
// 展示台：正面矩形＋上方梯形頂面
func pedestal(_ r: CGRect, face: NSColor, top: NSColor) {
    contactShadow(r.midX, r.maxY, r.width * 0.62, 0.32)
    fillRect(r, face, radius: 3)
    NSGradient(colors: [NSColor(white: 1, alpha: 0.18), NSColor(white: 0, alpha: 0.06)], atLocations: [0, 1], colorSpace: .sRGB)!.draw(in: r, angle: -90)
    let d: CGFloat = 22, p = NSBezierPath()
    p.move(to: CGPoint(x: r.minX, y: r.minY)); p.line(to: CGPoint(x: r.minX + 14, y: r.minY - d)); p.line(to: CGPoint(x: r.maxX - 14, y: r.minY - d)); p.line(to: CGPoint(x: r.maxX, y: r.minY)); p.close()
    top.setFill(); p.fill()
}
// 草本圓章：白底實拍裁成圓形＋系列色外框＋名稱
func herbCoin(_ name: String, _ title: String, c: CGPoint, r: CGFloat, ring: NSColor, ink: NSColor) {
    withShadow(0.16, blur: 14, dy: -5) { circle(c, r, .white) }
    NSGraphicsContext.saveGraphicsState()
    NSBezierPath(ovalIn: CGRect(x: c.x - r + 3, y: c.y - r + 3, width: 2 * r - 6, height: 2 * r - 6)).addClip()
    imageFit(name, CGRect(x: c.x - r * 1.08, y: c.y - r * 1.08, width: r * 2.16, height: r * 2.16), shadow: false, anchorBottom: false)
    NSGraphicsContext.restoreGraphicsState()
    let o = NSBezierPath(ovalIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r)); o.lineWidth = 3.5; ring.setStroke(); o.stroke()
    label(title, centerX: c.x, y: c.y + r + 6, size: 19, color: ink)
}
func pill(_ s: String, x: CGFloat, y: CGFloat, size: CGFloat, fill: NSColor, color: NSColor, stroke: NSColor? = nil) -> CGFloat {
    let f = font(size), w = textWidth(s, f) + size * 1.3, h = size + 16
    fillRect(CGRect(x: x, y: y, width: w, height: h), fill, radius: h / 2)
    if let st = stroke { let p = NSBezierPath(roundedRect: CGRect(x: x + 1, y: y + 1, width: w - 2, height: h - 2), xRadius: h / 2 - 1, yRadius: h / 2 - 1); p.lineWidth = 2; st.setStroke(); p.stroke() }
    text(s, f, color, CGRect(x: x + size * 0.65, y: y + (h - size * 1.45) / 2, width: w, height: h))
    return w
}
func droplet(_ c: CGPoint, _ s: CGFloat, _ col: NSColor) {
    let p = NSBezierPath(); p.move(to: CGPoint(x: c.x, y: c.y - s))
    p.curve(to: CGPoint(x: c.x + s * 0.62, y: c.y + s * 0.25), controlPoint1: CGPoint(x: c.x + s * 0.2, y: c.y - s * 0.55), controlPoint2: CGPoint(x: c.x + s * 0.62, y: c.y - s * 0.15))
    p.curve(to: CGPoint(x: c.x - s * 0.62, y: c.y + s * 0.25), controlPoint1: CGPoint(x: c.x + s * 0.62, y: c.y + s * 0.85), controlPoint2: CGPoint(x: c.x - s * 0.62, y: c.y + s * 0.85))
    p.curve(to: CGPoint(x: c.x, y: c.y - s), controlPoint1: CGPoint(x: c.x - s * 0.62, y: c.y - s * 0.15), controlPoint2: CGPoint(x: c.x - s * 0.2, y: c.y - s * 0.55))
    col.setFill(); p.fill()
}
func bricks(_ c: CGPoint, _ s: CGFloat, _ col: NSColor) {
    let bw = s * 0.62, bh = s * 0.36, g = s * 0.08
    for row in 0..<3 {
        let y = c.y - s * 0.6 + CGFloat(row) * (bh + g), off: CGFloat = row % 2 == 0 ? 0 : (bw + g) / 2
        for k in -1...2 {
            let x = c.x - s * 0.98 + off + CGFloat(k) * (bw + g)
            let r = CGRect(x: x, y: y, width: bw, height: bh).intersection(CGRect(x: c.x - s * 0.95, y: c.y - s, width: s * 1.9, height: s * 2))
            if r.width > 4 { fillRect(r, col, radius: 3) }
        }
    }
}
func beads(_ c: CGPoint, _ s: CGFloat, _ col: NSColor) {
    let pts = [CGPoint(x: c.x - s * 0.8, y: c.y + s * 0.3), CGPoint(x: c.x - s * 0.28, y: c.y - s * 0.32), CGPoint(x: c.x + s * 0.28, y: c.y + s * 0.32), CGPoint(x: c.x + s * 0.8, y: c.y - s * 0.3)]
    let l = NSBezierPath(); l.move(to: pts[0]); for p in pts.dropFirst() { l.line(to: p) }; l.lineWidth = s * 0.13; col.setStroke(); l.stroke()
    for p in pts { circle(p, s * 0.25, col) }
}

// ── 版型：背景照片＋左側文字
struct Cover { let slug, pal, bg, pillText, title, sub: String; let titleSize, textWidth: CGFloat; var dark = false; let draw: (Palette) -> Void }

func base(_ c: Cover) {
    let pal = PAL[c.pal]!
    load(FileManager.default.fileExists(atPath: "\(BG)/\(c.bg).webp") ? "\(BG)/\(c.bg).webp" : "\(BG)/\(c.bg).jpg").draw(in: CGRect(x: 0, y: 0, width: W, height: H), from: .zero, operation: .copy, fraction: 1, respectFlipped: true, hints: [.interpolation: NSImageInterpolation.high])
    // 左側柔光（深色背景用暗色），讓標題清楚
    let wash = c.dark ? [NSColor(white: 0, alpha: 0.5), NSColor(white: 0, alpha: 0.25), NSColor(white: 0, alpha: 0)]
                      : [NSColor(white: 1, alpha: 0.82), NSColor(white: 1, alpha: 0.5), NSColor(white: 1, alpha: 0)]
    NSGradient(colors: wash, atLocations: [0, 0.42, 0.68], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H), angle: 0)
    let ink = c.dark ? NSColor.white : pal.ink
    let f = font(20); let pw = textWidth(c.pillText, f) + 34
    fillRect(CGRect(x: 72, y: 74, width: pw, height: 40), c.dark ? hex("#C9A15A") : pal.accent, radius: 20)
    text(c.pillText, f, .white, CGRect(x: 89, y: 82, width: pw, height: 30))
    let th = text(c.title, font(c.titleSize), ink, CGRect(x: 72, y: 134, width: c.textWidth, height: 400), line: 1.08)
    fillRect(CGRect(x: 74, y: 134 + th + 18, width: 56, height: 5), c.dark ? hex("#C9A15A") : pal.accent, radius: 2.5)
    text(c.sub, font(25, "Regular"), ink.withAlphaComponent(c.dark ? 0.88 : 0.8), CGRect(x: 72, y: 134 + th + 40, width: c.textWidth, height: 200), line: 1.25)
    text("優健堂 UHealthFit × WiseQuest", font(19), c.dark ? hex("#E8C98A") : pal.accent, CGRect(x: 72, y: H - 70, width: 500, height: 30))
    c.draw(pal)
}

let covers: [Cover] = [
    Cover(slug: "eye-cream-buying-guide", pal: "eye", bg: "vanity-pink", pillText: "選購指南 · 護眼保健", title: "眼霜怎麼選？", sub: "白天的眼周保養：\n保濕、舒緩，擦了就能走", titleSize: 66, textWidth: 520) { pal in
        imageFit("products_herbal-soothing-repair-eye-cream_eye-cream-product-shot-wide", CGRect(x: 600, y: 95, width: 560, height: 470))
        for (i, s) in ["保濕", "舒緩", "米粒大小", "開封 6 個月內"].enumerated() { chip(s, centerX: CGFloat([672, 762, 872, 1028][i]), y: 590, pal) }
    },
    Cover(slug: "eye-patch-which-pack-to-buy", pal: "eye", bg: "eye-spa", pillText: "選購指南 · 護眼保健", title: "冷敷眼貼買哪一盒？", sub: "從兩晚體驗裝到 9 盒，每晚約 $2.6–$3", titleSize: 54, textWidth: 1000) { pal in
        panel(CGRect(x: 195, y: 318, width: 910, height: 270))
        let items: [(String, String, String, CGFloat)] = [("products_eye-patches_2-day-trial", "體驗裝", "2 晚", 100), ("products_eye-patches_eye-patches-box-front", "1 盒", "10 晚", 120),
                                                       ("products_eye-patches_3-boxes", "3 盒", "30 晚", 140), ("products_eye-patches_six-boxes", "6 盒", "60 晚", 155), ("products_eye-patches_9-boxes", "9 盒", "90 晚", 170)]
        for (i, it) in items.enumerated() {
            let cx = 300 + CGFloat(i) * 175
            imageFit(it.0, CGRect(x: cx - 80, y: 500 - it.3, width: 160, height: it.3))
            label(it.1, centerX: cx, y: 510, size: 22, color: pal.ink)
            label(it.2, centerX: cx, y: 542, size: 19, color: pal.accent)
        }
    },
    Cover(slug: "contact-lens-eye-drops-eye-patch-guide", pal: "eye", bg: "eye-spa", pillText: "使用教學 · 護眼保健", title: "隱形眼鏡、眼藥水、眼貼的睡前順序", sub: "五個步驟，一張圖看懂", titleSize: 50, textWidth: 1000) { pal in
        panel(CGRect(x: 60, y: 325, width: 1080, height: 262))
        let steps = [("👓", "洗手、\n取下鏡片"), ("🫧", "卸妝、\n洗臉"), ("💧", "需要的話\n點眼藥水"), ("⏱️", "等約\n30 分鐘"), ("🌙", "貼上\n冷敷眼貼")]
        for (i, s) in steps.enumerated() {
            let cx = 160 + CGFloat(i) * 220, cy: CGFloat = 410
            if i < 4 { fillRect(CGRect(x: cx + 62, y: cy - 2, width: 96, height: 4), pal.accent.withAlphaComponent(0.35), radius: 2) }
            withShadow(0.1, blur: 14, dy: -4) { circle(CGPoint(x: cx, y: cy), 62, .white) }
            text(s.0, NSFont(name: "Apple Color Emoji", size: 50) ?? font(50), .black, CGRect(x: cx - 34, y: cy - 36, width: 80, height: 70))
            circle(CGPoint(x: cx - 46, y: cy - 46), 18, pal.accent)
            label("\(i + 1)", centerX: cx - 46, y: cy - 60, size: 20, color: .white)
            text(s.1, font(21), pal.ink, CGRect(x: cx - 80, y: cy + 76, width: 160, height: 70), align: .center)
        }
    },
    Cover(slug: "herbal-skincare-which-cream-and-order", pal: "skin", bg: "vanity-pink", pillText: "選購指南 · 肌膚健康", title: "修護霜、淨顏霜、\n精華液怎麼選？", sub: "依膚況挑選，\n擦的順序也一次看懂", titleSize: 54, textWidth: 500) { pal in
        let items = [("products_herbal-soothing-repair-cream_herbal-soothing-repair-cream-jar-front", "乾燥・敏感"),
                     ("products_herbal-clarifying-cream_herbal-clarifying-cream-jar-front", "出油・易長痘"),
                     ("products_herbal-lifting-revitalizing-serum_herbal-lifting-revitalizing-serum-bottle-front", "疲倦・想要光澤")]
        for (i, it) in items.enumerated() {
            let cx = 680 + CGFloat(i) * 175
            imageFit(it.0, CGRect(x: cx - 82, y: 180, width: 164, height: 330))
            chip(it.1, centerX: cx, y: 532, pal)
        }
    },
    Cover(slug: "herbal-supplement-safety-checklist", pal: "general", bg: "green-desk", pillText: "安心清單 · 日常保健", title: "吃草本保健品前，\n先確認這 6 件事", sub: "服藥、孕期、手術前；\n看醫師時，帶上這張清單", titleSize: 54, textWidth: 520) { pal in
        let card = CGRect(x: 640, y: 70, width: 470, height: 535)
        withShadow(0.18, blur: 30, dy: -12) { fillRect(card, .white, radius: 22) }
        fillRect(CGRect(x: card.minX, y: card.minY, width: card.width, height: 76), pal.accent, radius: 22)
        fillRect(CGRect(x: card.minX, y: card.minY + 50, width: card.width, height: 26), pal.accent)
        text("服用前確認清單", font(26), .white, CGRect(x: card.minX + 30, y: card.minY + 20, width: 400, height: 40))
        for (i, r) in ["正在吃哪些藥", "懷孕、哺乳或準備懷孕", "近期要動手術", "年齡與用藥數量", "已在吃的其他保健品", "過敏史與體質"].enumerated() {
            let y = card.minY + 104 + CGFloat(i) * 70
            pal.accent.setStroke(); let b = NSBezierPath(roundedRect: CGRect(x: card.minX + 32, y: y, width: 30, height: 30), xRadius: 7, yRadius: 7); b.lineWidth = 3; b.stroke()
            text(r, font(23, "Regular"), pal.ink, CGRect(x: card.minX + 80, y: y - 2, width: 360, height: 40))
            if i < 5 { fillRect(CGRect(x: card.minX + 32, y: y + 50, width: card.width - 64, height: 1), hex("#E2E6D3")) }
        }
    },
    Cover(slug: "suanzaoren-calming-herbs-explained", pal: "sleep", bg: "bedroom-night", pillText: "成分百科 · 睡眠健康", title: "酸棗仁是什麼？", sub: "七味安神草本\n與「君臣佐使」一次看懂", titleSize: 62, textWidth: 520, dark: true) { pal in
        imageFit("products_calmoon_calmoon-ingredients-collage", CGRect(x: 560, y: 300, width: 360, height: 345))
        imageFit("products_calmoon_calmoon-bottle-front", CGRect(x: 880, y: 395, width: 230, height: 245))
    },
    Cover(slug: "cassia-chrysanthemum-goji-tea-or-capsule", pal: "eye", bg: "autumn-tea-window", pillText: "成分百科 · 護眼保健", title: "決明子、菊花、枸杞", sub: "泡茶和吃膠囊，怎麼選？", titleSize: 54, textWidth: 540) { pal in
        herbCard("ingredients_chrysanthemum", "菊花", CGRect(x: 600, y: 120, width: 200, height: 220), pal)
        herbCard("ingredients_goji", "枸杞", CGRect(x: 600, y: 360, width: 200, height: 220), pal)
        label("泡茶", centerX: 700, y: 590, size: 24, color: pal.ink)
        withShadow(0.18, blur: 14, dy: -4) { circle(CGPoint(x: 870, y: 350), 40, pal.accent) }
        label("VS", centerX: 870, y: 333, size: 24, color: .white)
        imageFit("products_lumiview_lumiview-bottle-front", CGRect(x: 925, y: 190, width: 240, height: 380))
        label("膠囊", centerX: 1045, y: 590, size: 24, color: pal.ink)
    },
    Cover(slug: "dendrobium-shihu-eye-cream-herb", pal: "eye", bg: "herbs-wood", pillText: "成分百科 · 護眼保健", title: "石斛是什麼？", sub: "眼霜裡的東方草本", titleSize: 66, textWidth: 520) { pal in
        herbCard("ingredients_dendrobium", "石斛", CGRect(x: 610, y: 90, width: 330, height: 380), pal)
        imageFit("products_herbal-soothing-repair-eye-cream_herbal-soothing-repair-eye-cream-jar-front", CGRect(x: 880, y: 350, width: 260, height: 270))
    },
    Cover(slug: "astragalus-huangqi-guide", pal: "vitality", bg: "herbs-wood", pillText: "成分百科 · 元氣活力", title: "黃芪是什麼？", sub: "日常調養常見草本入門", titleSize: 66, textWidth: 520) { pal in
        herbCard("ingredients_astragalus", "黃芪", CGRect(x: 610, y: 110, width: 340, height: 340), pal)
        imageFit("products_enerbalance_enerbalance-bottle-front", CGRect(x: 880, y: 300, width: 270, height: 330))
    },
    Cover(slug: "american-ginseng-cold-constitution", pal: "vitality", bg: "table-tea-notebook", pillText: "成分百科 · 元氣活力", title: "體質偏寒，可以吃西洋參嗎？", sub: "溫涼搭配的複方思路", titleSize: 54, textWidth: 1000) { pal in
        panel(CGRect(x: 110, y: 314, width: 980, height: 272), alpha: 1)
        let bar = CGRect(x: 150, y: 500, width: 900, height: 22)
        NSGradient(colors: [hex("#4F7FB8"), hex("#8FB7A0"), hex("#E0B060"), hex("#C2502A")])!.draw(in: NSBezierPath(roundedRect: bar, xRadius: 11, yRadius: 11), angle: 0)
        label("偏涼", centerX: bar.minX + 14, y: 530, size: 19, color: hex("#4F7FB8")); label("偏溫", centerX: bar.maxX - 14, y: 530, size: 19, color: hex("#C2502A"))
        for h in [("ingredients_panax-ginseng", "西洋參・偏涼", CGFloat(0.18)), ("ingredients_chinese-yam", "山藥・平", 0.5), ("ingredients_astragalus", "黃芪・溫", 0.82)] {
            let cx = bar.minX + bar.width * h.2
            imageFit(h.0, CGRect(x: cx - 95, y: 326, width: 190, height: 120), shadow: false, anchorBottom: false)
            circle(CGPoint(x: cx, y: bar.midY), 15, .white); circle(CGPoint(x: cx, y: bar.midY), 9, pal.accent)
            label(h.1, centerX: cx, y: 454, size: 22, color: pal.ink)
        }
    },
    Cover(slug: "poria-chinese-yam-everyday-herbs", pal: "vitality", bg: "autumn-tea-window", pillText: "成分百科 · 護眼＋元氣", title: "茯苓、山藥是什麼？", sub: "護眼和元氣配方裡\n都有的日常草本", titleSize: 56, textWidth: 520) { pal in
        herbCard("ingredients_poria", "茯苓", CGRect(x: 610, y: 150, width: 260, height: 300), pal)
        herbCard("ingredients_chinese-yam", "山藥", CGRect(x: 890, y: 150, width: 260, height: 300), pal)
    },
    Cover(slug: "holiday-gift-for-parents-herbal", pal: "holiday", bg: "holiday-lights", pillText: "聖誕・新年 · 送禮指南", title: "聖誕新年\n送爸媽什麼？", sub: "依日常需求，\n挑一份草本禮物", titleSize: 56, textWidth: 520) { pal in
        for it in [("products_eye-patches_eye-patches-box-front", CGRect(x: 735, y: 345, width: 100, height: 165)),
                   ("products_dentaforte_dentaforte-bottle-front", CGRect(x: 800, y: 362, width: 150, height: 150)),
                   ("products_enerbalance_enerbalance-bottle-front", CGRect(x: 875, y: 300, width: 205, height: 212)),
                   ("products_calmoon_calmoon-bottle-front", CGRect(x: 985, y: 362, width: 150, height: 150)),
                   ("products_herbal-soothing-repair-cream_herbal-soothing-repair-cream-jar-front", CGRect(x: 1110, y: 425, width: 88, height: 88))] { imageFit(it.0, it.1) }
    },
    Cover(slug: "holiday-parents-supplement-schedule", pal: "holiday", bg: "holiday-lights", pillText: "聖誕・新年 · 家庭保健", title: "幫爸媽排一張\n保健品時間表", sub: "年底回家這一趟，\n30 分鐘整理三步驟", titleSize: 56, textWidth: 480) { pal in
        let card = CGRect(x: 600, y: 64, width: 545, height: 545)
        withShadow(0.2, blur: 30, dy: -12) { fillRect(card, hex("#FFFDF8"), radius: 20) }
        text("爸媽的保健品時間表", font(26), pal.accent, CGRect(x: card.minX + 28, y: card.minY + 24, width: 480, height: 40))
        let colX: [CGFloat] = [258, 330, 402, 474]
        for (i, c) in ["早餐", "午餐", "晚餐", "睡前"].enumerated() { label(c, centerX: card.minX + colX[i], y: card.minY + 86, size: 19, color: pal.ink.withAlphaComponent(0.7)) }
        let rows: [(String, [Bool])] = [("明目膠囊", [true, false, true, false]), ("護齒膠囊", [true, false, true, false]), ("黑膏滋膠囊", [true, false, true, false]),
                                       ("通腹膠囊", [true, false, true, false]), ("助眠膠囊", [false, true, true, false])]
        for (r, row) in rows.enumerated() {
            let y = card.minY + 140 + CGFloat(r) * 76
            fillRect(CGRect(x: card.minX + 24, y: y - 12, width: card.width - 48, height: 1), hex("#EAD9C2"))
            text(row.0, font(22, "Regular"), pal.ink, CGRect(x: card.minX + 28, y: y + 10, width: 200, height: 34))
            for (i, on) in row.1.enumerated() {
                let c = CGPoint(x: card.minX + colX[i], y: y + 26)
                if on { circle(c, 15, pal.accent); label("3", centerX: c.x, y: c.y - 14, size: 17, color: .white) } else { circle(c, 5, hex("#D9C4A6")) }
            }
        }
        text("每格 3 粒・隨餐", font(17, "Regular"), pal.ink.withAlphaComponent(0.6), CGRect(x: card.minX + 28, y: card.maxY - 40, width: 400, height: 28))
    },
    Cover(slug: "holiday-feast-bloating-care", pal: "holiday", bg: "holiday-lights", pillText: "聖誕・新年 · 腸胃舒暢", title: "聖誕新年大餐\n吃太飽？", sub: "節日飽脹感的日常照顧：\n慢慢吃、飯後走一走", titleSize: 60, textWidth: 520) { pal in
        imageFit("products_herbalflow_plan-dietary-fiber", CGRect(x: 690, y: 215, width: 310, height: 310))
        imageFit("products_herbalflow_herbalflow-bottle-front", CGRect(x: 920, y: 320, width: 230, height: 300))
    },
    // ── 2026-12 護齒膠囊與煥顏精華液 6 篇
    Cover(slug: "holiday-gift-parents-gum-care", pal: "holiday", bg: "holiday-evergreen", pillText: "聖誕・新年 · 送禮指南", title: "聖誕新年\n送爸媽一份\n口腔保養", sub: "能陪爸媽好幾個月的禮物，\n也聊聊怎麼開口", titleSize: 56, textWidth: 470, dark: true) { pal in
        glowAt(CGPoint(x: 900, y: 430), 330, hex("#FFE7B0"), 0.32)
        product(DENTA, cx: 850, bottom: 510, h: 194); product(DENTA, cx: 990, bottom: 510, h: 194)
        product(DENTA, cx: 780, bottom: 548, h: 214); product(DENTA, cx: 920, bottom: 548, h: 214)
        bow(CGPoint(x: 780, y: 338), 44, hex("#B8322C"), hex("#7A1C17"))
        // 吊牌：細繩從瓶蓋拉到牌子
        let hole = CGPoint(x: 1112, y: 372)
        let cord = NSBezierPath(); cord.move(to: CGPoint(x: 1010, y: 322)); cord.curve(to: hole, controlPoint1: CGPoint(x: 1050, y: 300), controlPoint2: CGPoint(x: 1095, y: 330))
        cord.lineWidth = 2; hex("#E8C98A").setStroke(); cord.stroke()
        rotated(8, around: hole) {
            let t = CGRect(x: hole.x - 66, y: hole.y - 16, width: 132, height: 170)
            withShadow(0.35, blur: 16, dy: -6) { fillRect(t, hex("#FFF8EA"), radius: 12) }
            circle(CGPoint(x: hole.x, y: hole.y), 6, hex("#3A2618"))
            label("To 爸媽", centerX: t.midX, y: t.minY + 30, size: 22, color: pal.accent)
            fillRect(CGRect(x: t.midX - 24, y: t.minY + 70, width: 48, height: 2), hex("#E2C9A4"))
            text("今年\n我陪你\n去看牙", font(18, "Regular"), pal.ink, CGRect(x: t.minX, y: t.minY + 82, width: t.width, height: 90), align: .center, line: 1.15)
        }
    },
    Cover(slug: "dentaforte-which-pack-holiday-offer", pal: "holiday", bg: "holiday-lights", pillText: "聖誕・新年 · 怎麼買最划算", title: "護齒膠囊\n買幾瓶最划算？", sub: "1 瓶、2 瓶、買 3 送 1，\n價格與天數攤開算", titleSize: 54, textWidth: 520) { pal in
        let cream = hex("#FFFDF8"), creamTop = hex("#F1E3CF"), red = pal.accent
        let ps: [(CGRect, String, String, Bool)] = [(CGRect(x: 598, y: 520, width: 132, height: 70), "1 瓶", "約 30 天", false),
                                                   (CGRect(x: 746, y: 470, width: 172, height: 120), "2 瓶", "約 60 天", false),
                                                   (CGRect(x: 934, y: 420, width: 246, height: 170), "買 3 送 1", "4 瓶 · 約 120 天", true)]
        for p in ps { pedestal(p.0, face: p.3 ? red : cream, top: p.3 ? hex("#C04A3F") : creamTop) }
        product(DENTA, cx: 664, bottom: 511, h: 150, shadow: 0.3)
        product(DENTA, cx: 790, bottom: 461, h: 150, shadow: 0.3); product(DENTA, cx: 874, bottom: 461, h: 150, shadow: 0.3)
        product(DENTA, cx: 1035, bottom: 398, h: 132, shadow: 0.25); product(DENTA, cx: 1125, bottom: 398, h: 132, shadow: 0.25)
        product(DENTA, cx: 990, bottom: 414, h: 140, shadow: 0.3); product(DENTA, cx: 1080, bottom: 414, h: 140, shadow: 0.3)
        bow(CGPoint(x: 1125, y: 270), 30, hex("#C9A15A"), hex("#8C6A2E"))
        for p in ps {
            let ink = p.3 ? NSColor.white : pal.ink
            let top = p.0.minY + (p.0.height - (p.3 ? 74 : 58)) / 2
            label(p.1, centerX: p.0.midX, y: top, size: p.3 ? 28 : 23, color: ink)
            label(p.2, centerX: p.0.midX, y: top + (p.3 ? 42 : 32), size: p.3 ? 19 : 16, color: ink.withAlphaComponent(0.8))
        }
    },
    Cover(slug: "dentaforte-ten-herbs-explained", pal: "dental", bg: "herbs-wood", pillText: "成分百科 · 口腔保健", title: "護齒膠囊的\n十味草本", sub: "熟地黃、菟絲子、丹參\n各管什麼？", titleSize: 60, textWidth: 460) { pal in
        panel(CGRect(x: 548, y: 40, width: 622, height: 595), alpha: 0.86)
        let groups: [(String, String, NSColor, [(String, String)])] = [
            ("滋養", "4 味", hex("#9A5B2E"), [("ingredients_prepared-rehmannia", "熟地黃"), ("ingredients_dodder-seed", "菟絲子"), ("ingredients_goji", "枸杞"), ("ingredients_chinese-yam", "山藥")]),
            ("滋潤清涼", "3 味", hex("#2E7D74"), [("ingredients_raw-rehmannia", "生地黃"), ("ingredients_chrysanthemum", "野菊花"), ("ingredients_schisandra", "五味子")]),
            ("調和", "3 味", pal.accent, [("ingredients_salvia", "丹參"), ("ingredients_astragalus", "黃芪"), ("ingredients_poria", "茯苓")])]
        for (i, g) in groups.enumerated() {
            let cy = 130 + CGFloat(i) * 190
            let w = textWidth(g.0, font(19)) + 26
            _ = pill(g.0, x: 572 + (104 - w) / 2, y: cy - 30, size: 19, fill: g.2, color: .white)
            label(g.1, centerX: 624, y: cy + 10, size: 17, color: pal.ink.withAlphaComponent(0.55))
            for (k, h) in g.3.enumerated() { herbCoin(h.0, h.1, c: CGPoint(x: 734 + CGFloat(k) * 122, y: cy), r: 47, ring: g.2, ink: pal.ink) }
            if i < 2 { fillRect(CGRect(x: 580, y: cy + 92, width: 560, height: 1), hex("#E6DDEE")) }
        }
    },
    Cover(slug: "nasolabial-lines-serum-guide", pal: "skin", bg: "vanity-pink", pillText: "選購指南 · 肌膚健康", title: "法令紋保養\n怎麼看？", sub: "精華液做得到\n與做不到的事", titleSize: 62, textWidth: 470) { pal in
        glowAt(CGPoint(x: 1080, y: 420), 210, .white, 0.55)
        product(SERUM, cx: 1082, bottom: 578, h: 330, shadow: 0.3)
        text("法令紋的三個層次", font(21), pal.accent, CGRect(x: 604, y: 112, width: 380, height: 32))
        let rows: [(String, String, Bool, NSColor)] = [("表面", "乾紋與保濕", true, hex("#EAF4F3")), ("彈性", "光澤、緊緻與防曬", true, hex("#D3E9E7")), ("結構", "臉部支撐與輪廓", false, hex("#BCDDDA"))]
        for (i, r) in rows.enumerated() {
            let box = CGRect(x: 600, y: 152 + CGFloat(i) * 118, width: 392, height: 104)
            withShadow(0.12, blur: 18, dy: -6) { fillRect(box, r.3, radius: 18) }
            circle(CGPoint(x: box.minX + 44, y: box.midY), 23, pal.accent)
            label("\(i + 1)", centerX: box.minX + 44, y: box.midY - 15, size: 21, color: .white)
            text(r.0, font(27), pal.ink, CGRect(x: box.minX + 82, y: box.minY + 16, width: 160, height: 40))
            text(r.1, font(17, "Regular"), pal.ink.withAlphaComponent(0.7), CGRect(x: box.minX + 82, y: box.minY + 58, width: 190, height: 30))
            let tag = r.2 ? "精華液 ✓" : "皮膚科評估"
            let tw = textWidth(tag, font(17)) + 22
            _ = pill(tag, x: box.maxX - tw - 18, y: box.midY - 16, size: 17, fill: r.2 ? pal.accent : .white, color: r.2 ? .white : pal.accent, stroke: r.2 ? nil : pal.accent)
        }
        text("精華液照顧前兩層，結構交給皮膚科", font(18, "Regular"), pal.ink.withAlphaComponent(0.72), CGRect(x: 604, y: 516, width: 400, height: 30))
    },
    Cover(slug: "peptide-ceramide-hyaluronic-serum-guide", pal: "skin", bg: "eye-spa", pillText: "成分百科 · 肌膚健康", title: "胜肽、神經醯胺、\n玻尿酸", sub: "一瓶精華液裡，\n各管什麼？", titleSize: 52, textWidth: 470) { pal in
        glowAt(CGPoint(x: 1085, y: 420), 220, .white, 0.6)
        product(SERUM, cx: 1085, bottom: 584, h: 340, shadow: 0.3)
        let items: [(String, String, String, NSColor, Int)] = [("玻尿酸", "補水", "Sodium Hyaluronate", hex("#2F7FB8"), 0), ("神經醯胺", "屏障", "Ceramide NP", hex("#C27C3A"), 1), ("胜肽", "緊緻", "Palmitoyl Tripeptide-1、-7", pal.accent, 2)]
        for (i, it) in items.enumerated() {
            let box = CGRect(x: 600, y: 148 + CGFloat(i) * 126, width: 400, height: 110)
            withShadow(0.12, blur: 20, dy: -6) { fillRect(box, NSColor(white: 1, alpha: 0.93), radius: 20) }
            let ic = CGPoint(x: box.minX + 58, y: box.midY)
            circle(ic, 36, it.3)
            switch it.4 { case 0: droplet(ic, 20, .white); case 1: bricks(ic, 20, .white); default: beads(ic, 20, .white) }
            text(it.0, font(27), pal.ink, CGRect(x: box.minX + 112, y: box.minY + 18, width: 200, height: 40))
            _ = pill(it.1, x: box.minX + 112 + textWidth(it.0, font(27)) + 12, y: box.minY + 22, size: 16, fill: it.3.withAlphaComponent(0.14), color: it.3)
            text(it.2, NSFont(name: "Avenir Next Medium", size: 17) ?? font(17, "Regular"), pal.ink.withAlphaComponent(0.6), CGRect(x: box.minX + 112, y: box.minY + 64, width: 280, height: 28))
        }
        text("看懂 INCI 成分表，就看懂配方分工", font(18, "Regular"), pal.ink.withAlphaComponent(0.72), CGRect(x: 604, y: 532, width: 400, height: 30))
    },
    Cover(slug: "serum-second-half-price-gift-guide", pal: "holiday", bg: "holiday-evergreen", pillText: "聖誕・新年 · 送禮指南", title: "聖誕送禮\n選精華液？", sub: "第 2 瓶半價，兩瓶的 3 種分法", titleSize: 60, textWidth: 470, dark: true) { pal in
        glowAt(CGPoint(x: 900, y: 430), 330, hex("#FFE7B0"), 0.3)
        giftBox(CGRect(x: 985, y: 424, width: 160, height: 124), box: hex("#A8322D"), ribbon: hex("#D9B25F"))
        product(SERUM, cx: 790, bottom: 550, h: 290); product(SERUM, cx: 902, bottom: 550, h: 290)
        for (i, s) in ["自己留兩瓶，早晚不斷貨", "一瓶自己、一瓶送媽媽", "一瓶給另一半"].enumerated() {
            let y = 420 + CGFloat(i) * 48
            fillRect(CGRect(x: 72, y: y, width: textWidth(s, font(19, "Regular")) + 64, height: 38), NSColor(white: 1, alpha: 0.12), radius: 19)
            circle(CGPoint(x: 92, y: y + 19), 12, hex("#C9A15A"))
            label("\(i + 1)", centerX: 92, y: y + 6, size: 15, color: hex("#1B3A2C"))
            text(s, font(19, "Regular"), .white, CGRect(x: 114, y: y + 5, width: 400, height: 30))
        }
    },
    // ── 海外區塊（tw-hk／intl）的指南封面：標籤用「眼周保養／肌膚保養」，不放膠囊與淨顏霜（build-src/BRIEF_OV.md）
    Cover(slug: "ov-eye-patch-how-to-use-guide", pal: "eye", bg: "eye-spa", pillText: "使用教學 · 眼周保養", title: "冷敷眼貼怎麼貼？", sub: "位置、片數、時間，\n一次看懂", titleSize: 62, textWidth: 560) { pal in
        imageFit("products_eye-patches_eye-patches-box-front", CGRect(x: 760, y: 110, width: 300, height: 420))
        for (i, s) in ["內眼角", "外眼角", "下眼瞼下方", "30 分鐘或整晚"].enumerated() { chip(s, centerX: CGFloat([676, 786, 918, 1080][i]), y: 590, pal) }
    },
    Cover(slug: "ov-eye-patch-which-pack-to-buy", pal: "eye", bg: "eye-spa", pillText: "選購指南 · 眼周保養", title: "冷敷眼貼買哪一盒？", sub: "從兩晚體驗裝到 9 盒，每晚約 $2.6–$3", titleSize: 54, textWidth: 1000) { pal in
        panel(CGRect(x: 195, y: 318, width: 910, height: 270))
        let items: [(String, String, String, CGFloat)] = [("products_eye-patches_2-day-trial", "體驗裝", "2 晚", 100), ("products_eye-patches_eye-patches-box-front", "1 盒", "10 晚", 120),
                                                       ("products_eye-patches_3-boxes", "3 盒", "30 晚", 140), ("products_eye-patches_six-boxes", "6 盒", "60 晚", 155), ("products_eye-patches_9-boxes", "9 盒", "90 晚", 170)]
        for (i, it) in items.enumerated() {
            let cx = 300 + CGFloat(i) * 175
            imageFit(it.0, CGRect(x: cx - 80, y: 500 - it.3, width: 160, height: it.3))
            label(it.1, centerX: cx, y: 510, size: 22, color: pal.ink)
            label(it.2, centerX: cx, y: 542, size: 19, color: pal.accent)
        }
    },
    Cover(slug: "ov-eye-cream-buying-guide", pal: "eye", bg: "vanity-pink", pillText: "選購指南 · 眼周保養", title: "眼霜怎麼選？", sub: "白天的眼周保養：\n保濕、舒緩，擦了就能走", titleSize: 66, textWidth: 520) { pal in
        imageFit("products_herbal-soothing-repair-eye-cream_eye-cream-product-shot-wide", CGRect(x: 600, y: 95, width: 560, height: 470))
        for (i, s) in ["保濕", "舒緩", "米粒大小", "開封 6 個月內"].enumerated() { chip(s, centerX: CGFloat([672, 762, 872, 1028][i]), y: 590, pal) }
    },
    Cover(slug: "ov-eye-care-gift-for-parents", pal: "holiday", bg: "holiday-lights", pillText: "聖誕・新年 · 送禮指南", title: "送爸媽的\n眼周保養禮物", sub: "晚上眼貼、白天眼霜，\n一份每天用得到的禮物", titleSize: 56, textWidth: 520) { pal in
        glowAt(CGPoint(x: 900, y: 430), 330, hex("#FFE7B0"), 0.3)
        giftBox(CGRect(x: 1010, y: 400, width: 150, height: 116), box: hex("#A8322D"), ribbon: hex("#D9B25F"))
        imageFit("products_eye-patches_eye-patches-box-front", CGRect(x: 690, y: 250, width: 190, height: 266))
        imageFit("products_herbal-soothing-repair-eye-cream_herbal-soothing-repair-eye-cream-jar-front", CGRect(x: 865, y: 380, width: 150, height: 136))
    },
    Cover(slug: "ov-skincare-order-guide", pal: "skin", bg: "vanity-pink", pillText: "選購指南 · 肌膚保養", title: "修護霜、精華液、\n眼霜怎麼選？", sub: "依膚況挑選，\n擦的順序也一次看懂", titleSize: 54, textWidth: 500) { pal in
        let items = [("products_herbal-lifting-revitalizing-serum_herbal-lifting-revitalizing-serum-bottle-front", "想要光澤"),
                     ("products_herbal-soothing-repair-eye-cream_herbal-soothing-repair-eye-cream-jar-front", "眼周乾燥"),
                     ("products_herbal-soothing-repair-cream_herbal-soothing-repair-cream-jar-front", "乾燥・換季")]
        for (i, it) in items.enumerated() {
            let cx = 680 + CGFloat(i) * 175
            imageFit(it.0, CGRect(x: cx - 82, y: 180, width: 164, height: 330))
            chip(it.1, centerX: cx, y: 532, pal)
        }
    },
    Cover(slug: "ov-anti-fatigue-look-serum-guide", pal: "skin", bg: "vanity-pink", pillText: "選購指南 · 肌膚保養", title: "35 歲後\n精華液怎麼選？", sub: "不要看起來很累：\n光澤、水潤、緊緻感", titleSize: 58, textWidth: 520) { pal in
        product(SERUM, cx: 880, bottom: 560, h: 400)
        for (i, s) in ["光澤", "水潤", "緊緻感"].enumerated() { chip(s, centerX: CGFloat([770, 880, 1000][i]), y: 590, pal) }
    },
]

for c in covers where ONLY == nil || ONLY == c.slug {
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    let cg = NSGraphicsContext(bitmapImageRep: rep)!.cgContext
    cg.translateBy(x: 0, y: H); cg.scaleBy(x: 1, y: -1)
    NSGraphicsContext.current = NSGraphicsContext(cgContext: cg, flipped: true)
    base(c)
    NSGraphicsContext.current = nil
    let jpg = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.84])!
    try! jpg.write(to: URL(fileURLWithPath: "\(OUT)/post-\(c.slug).jpg"))
    print("✓ post-\(c.slug).jpg \(jpg.count / 1024) KB")
}
