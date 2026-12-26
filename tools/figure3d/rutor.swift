// Draws lettered boxes on a still so the owner can say "box B": swift rutor.swift in.png out.png "A 345 70 70 100" "B ..."
// Each box is "label x y w h" (underscores in the label become spaces) in pixels of the input image, origin top-left.
import AppKit

let args = CommandLine.arguments
let img = NSImage(contentsOfFile: args[1])!
let rep = NSBitmapImageRep(data: img.tiffRepresentation!)!
let w = rep.pixelsWide, h = rep.pixelsHigh
let out = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4,
                           hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: out)
img.draw(in: NSRect(x: 0, y: 0, width: w, height: h))
let red = NSColor(red: 0.9, green: 0.1, blue: 0.1, alpha: 0.95)
for spec in args[3...] {
    let p = spec.split(separator: " ")
    let x = Double(p[1])!, y = Double(p[2])!, bw = Double(p[3])!, bh = Double(p[4])!
    let r = NSRect(x: x, y: Double(h) - y - bh, width: bw, height: bh)
    red.setStroke()
    let path = NSBezierPath(rect: r)
    path.lineWidth = 2
    path.stroke()
    let text = NSString(string: p[0].replacingOccurrences(of: "_", with: " "))
    let style: [NSAttributedString.Key: Any] = [.font: NSFont.boldSystemFont(ofSize: 17), .foregroundColor: NSColor.white]
    let tag = NSRect(x: r.minX, y: r.maxY - 22, width: max(22, text.size(withAttributes: style).width + 8), height: 22)
    red.setFill()
    tag.fill()
    text.draw(in: tag.insetBy(dx: 4, dy: 1), withAttributes: style)
}
NSGraphicsContext.restoreGraphicsState()
try! out.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2]))
