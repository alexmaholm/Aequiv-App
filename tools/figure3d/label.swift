// Draws a review label (white text on a dark band) as a 720x720 transparent PNG: swift label.swift "text" out.png
import AppKit

let args = CommandLine.arguments
let text = args[1], out = args[2]
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 720, pixelsHigh: 720, bitsPerSample: 8,
                           samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                           colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
rep.size = NSSize(width: 720, height: 720)
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
let lines = CGFloat(text.split(separator: "\n").count)
let band = NSRect(x: 0, y: 720 - (28 + 22 * lines), width: 720, height: 28 + 22 * lines)
NSColor(white: 0, alpha: 0.55).setFill()
band.fill()
let attrs: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: 17, weight: .medium), .foregroundColor: NSColor.white]
NSString(string: text).draw(in: band.insetBy(dx: 14, dy: 12), withAttributes: attrs)
NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: out))
