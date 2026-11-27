// 聖誕・新年文章封面背景：暖色牆面＋木桌＋燈串與柔焦光點，左側留白放標題
// 用法（在 repo 根目錄）：swift build-src/covers/bg-holiday.swift → build-src/covers/bg/holiday-lights.jpg
import AppKit

let W: CGFloat = 1672, H: CGFloat = 941
let HERE = URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent().path
func hex(_ s: String, _ a: CGFloat = 1) -> NSColor {
    var v: UInt64 = 0; Scanner(string: s.replacingOccurrences(of: "#", with: "")).scanHexInt64(&v)
    return NSColor(srgbRed: CGFloat((v >> 16) & 255) / 255, green: CGFloat((v >> 8) & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: a)
}
// 固定亂數，每次產生的圖都一樣
var seed: UInt64 = 20261127
func rnd() -> CGFloat { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return CGFloat((seed >> 33) % 10000) / 10000 }

// 放射狀柔光（disc=true 時像相機柔焦的光點：中間平、邊緣柔）
func glow(_ c: CGPoint, _ r: CGFloat, _ col: NSColor, _ a: CGFloat, disc: Bool = false) {
    let cg = NSGraphicsContext.current!.cgContext
    let k = col.usingColorSpace(.sRGB)!
    let cs = [k.withAlphaComponent(a).cgColor, k.withAlphaComponent(a * (disc ? 0.85 : 0.45)).cgColor, k.withAlphaComponent(0).cgColor] as CFArray
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: cs, locations: [0, disc ? 0.7 : 0.45, 1])!
    cg.drawRadialGradient(g, startCenter: c, startRadius: 0, endCenter: c, endRadius: r, options: [])
}

let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
let ctx = NSGraphicsContext.current!.cgContext
ctx.translateBy(x: 0, y: H); ctx.scaleBy(x: 1, y: -1)  // 原點改到左上

// 牆面：上淺下暖
NSGradient(colors: [hex("#FBF5EC"), hex("#F3E6D4"), hex("#EAD5BD")], atLocations: [0, 0.6, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H), angle: 90)
// 右上暖光
glow(CGPoint(x: W * 0.82, y: H * 0.18), 620, hex("#FFE2B0"), 0.55)

// 柔焦光點（集中在右半部、桌面以上）
let cols = [hex("#F4C46A"), hex("#F7D9A0"), hex("#E06A55"), hex("#C9473F"), hex("#7FA37A"), hex("#FFFFFF")]
for _ in 0..<70 {
    let x = W * (0.48 + 0.52 * rnd()), y = H * (0.04 + 0.62 * rnd())
    let r = 14 + 58 * rnd() * rnd()
    glow(CGPoint(x: x, y: y), r, cols[Int(rnd() * CGFloat(cols.count)) % cols.count], 0.14 + 0.26 * rnd(), disc: true)
}

// 燈串：右上一段下垂的弧線，暖白小燈泡
let p0 = CGPoint(x: W * 0.5, y: H * 0.07), p1 = CGPoint(x: W * 1.02, y: H * 0.05), sag: CGFloat = 120
let wire = NSBezierPath(); wire.lineWidth = 2.2
for i in 0...60 {
    let t = CGFloat(i) / 60
    let pt = CGPoint(x: p0.x + (p1.x - p0.x) * t, y: p0.y + (p1.y - p0.y) * t + sag * 4 * t * (1 - t))
    if i == 0 { wire.move(to: pt) } else { wire.line(to: pt) }
}
hex("#6B4E36", 0.55).setStroke(); wire.stroke()
for i in 1..<14 {
    let t = CGFloat(i) / 14
    let pt = CGPoint(x: p0.x + (p1.x - p0.x) * t, y: p0.y + (p1.y - p0.y) * t + sag * 4 * t * (1 - t) + 10)
    let c = i % 3 == 0 ? hex("#F2A65A") : hex("#FFE7B8")
    glow(pt, 30, c, 0.55)
    c.setFill(); NSBezierPath(ovalIn: CGRect(x: pt.x - 6, y: pt.y - 8, width: 12, height: 16)).fill()
}

// 木桌
let top = H * 0.78
NSGradient(colors: [hex("#D7B48A"), hex("#C49A6C"), hex("#B0855A")], atLocations: [0, 0.4, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: top, width: W, height: H - top), angle: 90)
hex("#F1DCC0", 0.7).setFill(); NSBezierPath(rect: CGRect(x: 0, y: top, width: W, height: 3)).fill()
for i in 0..<9 { hex("#9C7149", 0.12).setFill(); NSBezierPath(rect: CGRect(x: 0, y: top + 18 + CGFloat(i) * 22 + 6 * rnd(), width: W, height: 1.5)).fill() }

// 桌面反光與暗角
glow(CGPoint(x: W * 0.78, y: top + 40), 380, hex("#FFE9C8"), 0.35)
NSGradient(colors: [NSColor(white: 0, alpha: 0), NSColor(white: 0, alpha: 0.08)], atLocations: [0.6, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H), relativeCenterPosition: .zero)

NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.9])!.write(to: URL(fileURLWithPath: "\(HERE)/bg/holiday-lights.jpg"))
print("寫入 bg/holiday-lights.jpg")
