// 聖誕・新年送禮文章封面背景（深色版）：松綠牆面＋金色柔焦光點＋燈串＋右上松枝＋胡桃木桌，左側留白放標題
// 用法（在 repo 根目錄）：swift build-src/covers/bg-evergreen.swift → build-src/covers/bg/holiday-evergreen.jpg
import AppKit

let W: CGFloat = 1672, H: CGFloat = 941
let HERE = URL(fileURLWithPath: CommandLine.arguments[0]).deletingLastPathComponent().path
func hex(_ s: String, _ a: CGFloat = 1) -> NSColor {
    var v: UInt64 = 0; Scanner(string: s.replacingOccurrences(of: "#", with: "")).scanHexInt64(&v)
    return NSColor(srgbRed: CGFloat((v >> 16) & 255) / 255, green: CGFloat((v >> 8) & 255) / 255, blue: CGFloat(v & 255) / 255, alpha: a)
}
// 固定亂數，每次產生的圖都一樣
var seed: UInt64 = 20261202
func rnd() -> CGFloat { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return CGFloat((seed >> 33) % 10000) / 10000 }

// 放射狀柔光（disc=true 時像相機柔焦的光點：中間平、邊緣柔）
func glow(_ c: CGPoint, _ r: CGFloat, _ col: NSColor, _ a: CGFloat, disc: Bool = false) {
    let cg = NSGraphicsContext.current!.cgContext
    let k = col.usingColorSpace(.sRGB)!
    let cs = [k.withAlphaComponent(a).cgColor, k.withAlphaComponent(a * (disc ? 0.85 : 0.45)).cgColor, k.withAlphaComponent(0).cgColor] as CFArray
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB), colors: cs, locations: [0, disc ? 0.7 : 0.45, 1])!
    cg.drawRadialGradient(g, startCenter: c, startRadius: 0, endCenter: c, endRadius: r, options: [])
}
func line(_ a: CGPoint, _ b: CGPoint, _ w: CGFloat, _ c: NSColor) {
    let p = NSBezierPath(); p.move(to: a); p.line(to: b); p.lineWidth = w; p.lineCapStyle = .round; c.setStroke(); p.stroke()
}
// 松枝：沿二次曲線長出兩側針葉；針葉由深到淺疊兩層，最後點綴紅色漿果
func branch(from p0: CGPoint, ctrl: CGPoint, to p1: CGPoint, needle: CGFloat, berries: Int) {
    func pt(_ t: CGFloat) -> CGPoint {
        let u = 1 - t
        return CGPoint(x: u * u * p0.x + 2 * u * t * ctrl.x + t * t * p1.x, y: u * u * p0.y + 2 * u * t * ctrl.y + t * t * p1.y)
    }
    let stem = NSBezierPath(); stem.move(to: p0); stem.curve(to: p1, controlPoint1: CGPoint(x: (p0.x + 2 * ctrl.x) / 3, y: (p0.y + 2 * ctrl.y) / 3), controlPoint2: CGPoint(x: (p1.x + 2 * ctrl.x) / 3, y: (p1.y + 2 * ctrl.y) / 3))
    stem.lineWidth = 5; hex("#3B2A1A", 0.9).setStroke(); stem.stroke()
    for layer in 0..<2 {
        let n = 90
        for i in 0..<n {
            let t = CGFloat(i) / CGFloat(n), a = pt(t), b = pt(min(1, t + 0.01))
            let ang = atan2(b.y - a.y, b.x - a.x)
            for side in [-1.0, 1.0] as [CGFloat] {
                for _ in 0..<2 {
                    let len = needle * (0.5 + 0.5 * sin(.pi * min(1, t * 1.15))) * (0.7 + 0.6 * rnd())
                    let d = ang + side * (0.45 + 0.8 * rnd())
                    let col = layer == 0 ? hex(["#0D2E21", "#123A2A", "#0F3325"][Int(rnd() * 3) % 3]) : hex(["#1F5C42", "#246A4B", "#2D7653"][Int(rnd() * 3) % 3], 0.9)
                    let s = CGPoint(x: a.x + (rnd() - 0.5) * 4, y: a.y + (rnd() - 0.5) * 4)
                    line(s, CGPoint(x: s.x + cos(d) * len, y: s.y + sin(d) * len), layer == 0 ? 2.6 : 1.8, col)
                }
            }
        }
    }
    for k in 0..<berries {
        let c = pt(0.35 + 0.5 * CGFloat(k) / CGFloat(max(1, berries - 1)))
        for j in 0..<3 {
            let bc = CGPoint(x: c.x + CGFloat(j - 1) * 13 + 6 * rnd(), y: c.y + 10 * rnd() - 4)
            hex("#9E2620").setFill(); NSBezierPath(ovalIn: CGRect(x: bc.x - 8, y: bc.y - 8, width: 16, height: 16)).fill()
            hex("#FFD9C9", 0.7).setFill(); NSBezierPath(ovalIn: CGRect(x: bc.x - 4, y: bc.y - 5, width: 4, height: 4)).fill()
        }
    }
}

let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
let ctx = NSGraphicsContext.current!.cgContext
ctx.translateBy(x: 0, y: H); ctx.scaleBy(x: 1, y: -1)  // 原點改到左上
NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: true)

// 牆面：左深右亮的松綠，右側中段一道暖光（產品放這裡）
NSGradient(colors: [hex("#0C2C22"), hex("#123E30"), hex("#174B3A")], atLocations: [0, 0.55, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H), angle: 0)
glow(CGPoint(x: W * 0.70, y: H * 0.5), 820, hex("#2F7D5C"), 0.55)
glow(CGPoint(x: W * 0.72, y: H * 0.64), 420, hex("#FFF4DC"), 0.16)

// 金色柔焦光點（右半部、桌面以上）
let cols = [hex("#E9C46A"), hex("#F6DC9C"), hex("#FFF1C9"), hex("#D9A441"), hex("#C8463D")]
for _ in 0..<55 {
    let x = W * (0.42 + 0.58 * rnd()), y = H * (0.03 + 0.66 * rnd())
    let r = 10 + 46 * rnd() * rnd()
    glow(CGPoint(x: x, y: y), r, cols[Int(rnd() * CGFloat(cols.count)) % cols.count], (0.08 + 0.2 * rnd()) * (r > 34 ? 0.6 : 1), disc: true)
}
// 小亮點
for _ in 0..<26 {
    let c = CGPoint(x: W * (0.45 + 0.55 * rnd()), y: H * (0.05 + 0.6 * rnd()))
    glow(c, 9 + 6 * rnd(), hex("#FFE9B0"), 0.55, disc: true)
}
// 細雪
for _ in 0..<120 {
    let x = W * rnd(), y = H * 0.76 * rnd(), r = 1 + 2.2 * rnd()
    NSColor(white: 1, alpha: 0.12 + 0.3 * rnd() * (x / W)).setFill(); NSBezierPath(ovalIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)).fill()
}

// 燈串：上緣一段下垂的弧線
let p0 = CGPoint(x: W * 0.44, y: H * 0.05), p1 = CGPoint(x: W * 0.86, y: H * 0.02), sag: CGFloat = 110
let wire = NSBezierPath(); wire.lineWidth = 2
for i in 0...60 {
    let t = CGFloat(i) / 60
    let pt = CGPoint(x: p0.x + (p1.x - p0.x) * t, y: p0.y + (p1.y - p0.y) * t + sag * 4 * t * (1 - t))
    if i == 0 { wire.move(to: pt) } else { wire.line(to: pt) }
}
hex("#0A1F18", 0.8).setStroke(); wire.stroke()
for i in 1..<12 {
    let t = CGFloat(i) / 12
    let pt = CGPoint(x: p0.x + (p1.x - p0.x) * t, y: p0.y + (p1.y - p0.y) * t + sag * 4 * t * (1 - t) + 10)
    let c = i % 3 == 0 ? hex("#F2A65A") : hex("#FFE7B8")
    glow(pt, 34, c, 0.6)
    c.setFill(); NSBezierPath(ovalIn: CGRect(x: pt.x - 6, y: pt.y - 8, width: 12, height: 16)).fill()
}

// 右上角松枝
branch(from: CGPoint(x: W + 40, y: H * 0.10), ctrl: CGPoint(x: W * 0.93, y: H * 0.16), to: CGPoint(x: W * 0.80, y: H * 0.07), needle: 46, berries: 2)
branch(from: CGPoint(x: W + 30, y: -20), ctrl: CGPoint(x: W * 0.95, y: H * 0.05), to: CGPoint(x: W * 0.87, y: H * 0.24), needle: 40, berries: 1)

// 胡桃木桌
let top = H * 0.78
NSGradient(colors: [hex("#5A3B24"), hex("#43291A"), hex("#2E1C12")], atLocations: [0, 0.45, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: top, width: W, height: H - top), angle: 90)
hex("#E8C27A", 0.45).setFill(); NSBezierPath(rect: CGRect(x: 0, y: top, width: W, height: 2.5)).fill()
for i in 0..<9 { hex("#1E120A", 0.18).setFill(); NSBezierPath(rect: CGRect(x: 0, y: top + 16 + CGFloat(i) * 22 + 6 * rnd(), width: W, height: 1.5)).fill() }
glow(CGPoint(x: W * 0.72, y: top + 30), 460, hex("#F2CF8A"), 0.18)

// 暗角
NSGradient(colors: [NSColor(white: 0, alpha: 0), NSColor(white: 0, alpha: 0.28)], atLocations: [0.55, 1], colorSpace: .sRGB)!.draw(in: CGRect(x: 0, y: 0, width: W, height: H), relativeCenterPosition: NSPoint(x: 0.3, y: 0))

NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.9])!.write(to: URL(fileURLWithPath: "\(HERE)/bg/holiday-evergreen.jpg"))
print("寫入 bg/holiday-evergreen.jpg")
