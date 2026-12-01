// Native macOS PDF renderer; no LaTeX, browser, or third-party PDF generator.
// Dark tech / terminal-inspired theme: navy bands, cyan accents, monospace headings.
import Foundation
import CoreGraphics
import CoreText
import ImageIO

struct Block: Decodable {
    let type: String
    let text: String?
    let rows: [[String]]?
    let widths: [Double]?
    let source: String?
    let caption: String?
    let url: String?
    let evidence: [String]?
}
struct Document: Decodable {
    let title: String
    let subtitle: String
    let status: String
    let blocks: [Block]
}

final class Renderer {
    let width: CGFloat = 595.276
    let height: CGFloat = 841.89
    let margin: CGFloat = 47
    let context: CGContext
    let root: URL
    let status: String
    let totalPages: Int?
    var y: CGFloat = 70
    var page = 0
    var overflowWarnings: [String] = []
    var contentWidth: CGFloat { width - 2 * margin }

    let navy = CGColor(red: 0.145, green: 0.369, blue: 0.922, alpha: 1)      // #2563EB vivid blue
    let navySoft = CGColor(red: 0.937, green: 0.965, blue: 1.0, alpha: 1)    // #EFF6FF code panel
    let ink = CGColor(red: 0.059, green: 0.090, blue: 0.165, alpha: 1)       // #0F172A
    let cyan = CGColor(red: 0.031, green: 0.569, blue: 0.698, alpha: 1)      // #0891B2
    let cyanDim = CGColor(red: 0.031, green: 0.569, blue: 0.698, alpha: 0.16)
    let green = CGColor(red: 0.020, green: 0.588, blue: 0.412, alpha: 1)     // #059669
    let amber = CGColor(red: 0.93, green: 0.60, blue: 0.14, alpha: 1)        // #ED991F
    let slate = CGColor(red: 0.278, green: 0.333, blue: 0.412, alpha: 1)     // #475569
    let rowAlt = CGColor(red: 0.949, green: 0.969, blue: 0.992, alpha: 1)    // #F2F7FD
    let terminalText = CGColor(red: 0.016, green: 0.471, blue: 0.341, alpha: 1) // #047857
    let white = CGColor(gray: 1, alpha: 1)

    init(output: URL, root: URL, status: String, totalPages: Int?) {
        var box = CGRect(x: 0, y: 0, width: width, height: height)
        self.context = CGContext(output as CFURL, mediaBox: &box,
            [kCGPDFContextTitle: "Progressive Entity Matching — Focused Replication",
             kCGPDFContextCreator: "Native CoreText report renderer"] as CFDictionary)!
        self.root = root
        self.status = status
        self.totalPages = totalPages
    }

    func attributed(_ text: String, size: CGFloat, bold: Bool = false,
                    mono: Bool = false, color: CGColor? = nil) -> NSAttributedString {
        let name: String
        if mono { name = bold ? "Menlo-Bold" : "Menlo-Regular" }
        else { name = bold ? "HelveticaNeue-Bold" : "HelveticaNeue" }
        let font = CTFontCreateWithName(name as CFString, size, nil)
        var gap: CGFloat = mono ? 2.3 : 3.0
        let paragraph = withUnsafePointer(to: &gap) { pointer -> CTParagraphStyle in
            var setting = CTParagraphStyleSetting(spec: .lineSpacingAdjustment,
                valueSize: MemoryLayout<CGFloat>.size, value: pointer)
            return CTParagraphStyleCreate(&setting, 1)
        }
        return NSAttributedString(string: text, attributes: [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): color ?? ink,
            NSAttributedString.Key(kCTParagraphStyleAttributeName as String): paragraph
        ])
    }

    func textHeight(_ text: String, width: CGFloat, size: CGFloat,
                    bold: Bool = false, mono: Bool = false) -> CGFloat {
        let framesetter = CTFramesetterCreateWithAttributedString(attributed(text, size: size, bold: bold, mono: mono))
        return ceil(CTFramesetterSuggestFrameSizeWithConstraints(framesetter, CFRange(location: 0, length: 0),
            nil, CGSize(width: width, height: 100000), nil).height) + 4
    }

    @discardableResult
    func draw(_ text: String, x: CGFloat, top: CGFloat, width: CGFloat, size: CGFloat,
              bold: Bool = false, mono: Bool = false, color: CGColor? = nil) -> CGFloat {
        let value = attributed(text, size: size, bold: bold, mono: mono, color: color)
        let h = textHeight(text, width: width, size: size, bold: bold, mono: mono)
        let framesetter = CTFramesetterCreateWithAttributedString(value)
        let box = CGRect(x: x, y: height - top - h, width: width, height: h)
        let frame = CTFramesetterCreateFrame(framesetter, CFRange(location: 0, length: value.length),
            CGPath(rect: box, transform: nil), nil)
        context.textMatrix = .identity
        CTFrameDraw(frame, context)
        let visible = CTFrameGetVisibleStringRange(frame)
        if visible.length < value.length { overflowWarnings.append("Truncated text on page \(page)") }
        return h
    }

    func fillRect(_ x: CGFloat, _ top: CGFloat, _ w: CGFloat, _ h: CGFloat, _ color: CGColor,
                  corner: CGFloat = 0) {
        context.setFillColor(color)
        if corner > 0 {
            context.addPath(CGPath(roundedRect: CGRect(x: x, y: height - top - h, width: w, height: h),
                                   cornerWidth: corner, cornerHeight: corner, transform: nil))
            context.fillPath()
        } else {
            context.fill(CGRect(x: x, y: height - top - h, width: w, height: h))
        }
    }

    func newPage() {
        if page > 0 { context.endPDFPage() }
        context.beginPDFPage(nil)
        page += 1
        y = 68
        // Header: mono label + cyan rule
        _ = draw("DSC-5003 :: TRACK 2 :: RESEARCH PAPER REPLICATION", x: margin, top: 24,
                 width: contentWidth, size: 7.6, bold: true, mono: true, color: cyan)
        context.setStrokeColor(CGColor(red: 0.031, green: 0.569, blue: 0.698, alpha: 0.60))
        context.setLineWidth(0.9)
        context.move(to: CGPoint(x: margin, y: height - 46))
        context.addLine(to: CGPoint(x: width - margin, y: height - 46))
        context.strokePath()
        // Footer: status + page number
        _ = draw(status, x: margin, top: height - 30, width: contentWidth - 130, size: 7.2,
                 mono: true, color: slate)
        let pageLabel = totalPages.map { "PAGE \(String(format: "%02d", page)) / \(String(format: "%02d", $0))" } ?? "PAGE \(page)"
        _ = draw(pageLabel, x: width - margin - 95, top: height - 30, width: 95, size: 7.2,
                 mono: true, color: cyan)
        context.setFillColor(cyan)
        context.fill(CGRect(x: width - margin - 103, y: height - 28.5, width: 4.5, height: 4.5))
    }

    func ensure(_ h: CGFloat) {
        if y + h > height - 50 { newPage() }
        if h > height - 118 { overflowWarnings.append("Oversized block on page \(page)") }
    }

    func paragraph(_ text: String, size: CGFloat = 10.2, bold: Bool = false, mono: Bool = false,
                   gap: CGFloat = 9, url: String? = nil) {
        let h = textHeight(text, width: contentWidth, size: size, bold: bold, mono: mono)
        ensure(h + gap)
        if mono {
            fillRect(margin - 8, y - 2, contentWidth + 16, h + 6, navySoft, corner: 3)
            context.setFillColor(cyan)
            context.fill(CGRect(x: margin - 8, y: height - y + 2 - h - 4, width: 2.4, height: h + 4))
            _ = draw(text, x: margin + 4, top: y, width: contentWidth - 2, size: size, mono: true,
                     color: terminalText)
        } else if url != nil {
            _ = draw(text, x: margin, top: y, width: contentWidth, size: size, bold: true, mono: true,
                     color: cyan)
        } else {
            _ = draw(text, x: margin, top: y, width: contentWidth, size: size, bold: bold, mono: mono)
        }
        if let address = url, let target = URL(string: address) {
            context.setURL(target as CFURL, for: CGRect(x: margin, y: height - y - h, width: contentWidth, height: h))
        }
        y += h + gap
    }

    func table(_ rows: [[String]], widths: [Double]?) {
        guard let header = rows.first, !header.isEmpty else { return }
        let weights = widths ?? Array(repeating: 1.0, count: header.count)
        let total = weights.reduce(0, +)
        let columns = weights.map { CGFloat($0 / total) * contentWidth }
        func rowHeight(_ row: [String], header: Bool) -> CGFloat {
            return (row.enumerated().map { index, value in
                textHeight(value, width: columns[index] - 12, size: 8.65, bold: false, mono: header)
            }.max() ?? 14) + 11
        }
        func paint(_ row: [String], header: Bool, index: Int) {
            let h = rowHeight(row, header: header)
            context.setFillColor(header ? navy : (index % 2 == 0 ? rowAlt : white))
            context.fill(CGRect(x: margin, y: height - y - h, width: contentWidth, height: h))
            if header {
                context.setFillColor(cyan)
                context.fill(CGRect(x: margin, y: height - y - h, width: contentWidth, height: 1.6))
            }
            var x = margin
            for (i, value) in row.enumerated() {
                _ = draw(value, x: x + 6, top: y + 5, width: columns[i] - 12, size: 8.65,
                         bold: false, mono: header, color: header ? white : ink)
                x += columns[i]
            }
            y += h
            context.setStrokeColor(CGColor(red: 0.78, green: 0.84, blue: 0.90, alpha: 1))
            context.setLineWidth(0.3)
            context.move(to: CGPoint(x: margin, y: height - y))
            context.addLine(to: CGPoint(x: width - margin, y: height - y))
            context.strokePath()
        }
        let totalHeight = rows.enumerated().reduce(CGFloat(0)) { sum, entry in
            sum + rowHeight(entry.element, header: entry.offset == 0)
        } + 12
        if totalHeight <= height - 118 { ensure(totalHeight) }
        ensure(rowHeight(header, header: true) + (rows.count > 1 ? rowHeight(rows[1], header: false) : 0))
        paint(header, header: true, index: 0)
        for (index, row) in rows.dropFirst().enumerated() {
            let h = rowHeight(row, header: false)
            if y + h > height - 50 {
                newPage()
                paint(header, header: true, index: 0)
            }
            paint(row, header: false, index: index)
        }
        y += 12
    }

    func image(_ path: String, caption: String) {
        let url = root.appendingPathComponent(path)
        guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
            fatalError("Missing report figure: \(url.path)")
        }
        let captionH = textHeight(caption, width: contentWidth, size: 8.2, mono: true)
        let naturalH = contentWidth * CGFloat(image.height) / CGFloat(image.width)
        let h = min(naturalH, height - 150 - captionH)
        ensure(h + captionH + 18)
        let w = h * CGFloat(image.width) / CGFloat(image.height)
        let x = margin + (contentWidth - w) / 2
        fillRect(x - 5, y - 5, w + 10, h + 10, white)
        context.setStrokeColor(CGColor(red: 0.80, green: 0.85, blue: 0.91, alpha: 1))
        context.setLineWidth(0.6)
        context.stroke(CGRect(x: x - 5, y: height - y - h - 5, width: w + 10, height: h + 10))
        context.draw(image, in: CGRect(x: x, y: height - y - h, width: w, height: h))
        y += h + 9
        paragraph(caption, size: 8.2, mono: true, gap: 13)
    }

    func render(_ document: Document) {
        newPage()
        for (index, block) in document.blocks.enumerated() {
            var followingHeight: CGFloat = 45
            if index + 1 < document.blocks.count {
                let next = document.blocks[index + 1]
                if next.type == "paragraph", let text = next.text {
                    followingHeight = textHeight(text, width: contentWidth, size: 10.2) + 10
                } else if next.type == "table", let rows = next.rows, let first = rows.first {
                    let weights = next.widths ?? Array(repeating: 1.0, count: first.count)
                    let total = weights.reduce(0, +)
                    let columns = weights.map { CGFloat($0 / total) * contentWidth }
                    followingHeight = rows.enumerated().reduce(CGFloat(0)) { sum, item in
                        sum + (item.element.enumerated().map { column, value in
                            textHeight(value, width: columns[column] - 12, size: 8.65, bold: false, mono: item.offset == 0)
                        }.max() ?? 14) + 11
                    } + 12
                }
            }
            switch block.type {
            case "title":
                let text = (block.text ?? "").uppercased()
                let titleH = textHeight(text, width: contentWidth - 110, size: 20.5, bold: true, mono: true)
                let bandTop = y + 4
                let bandH = titleH + 30
                fillRect(0, bandTop, width, bandH, navy)
                context.setFillColor(cyan)
                context.fill(CGRect(x: margin, y: height - bandTop - bandH + 10, width: 4, height: bandH - 20))
                _ = draw(">_", x: width - margin - 62, top: bandTop + 6, width: 58, size: 40,
                         bold: true, mono: true, color: cyanDim)
                y = bandTop + 14
                _ = draw(text, x: margin + 14, top: y, width: contentWidth - 110, size: 20.5,
                         bold: true, mono: true, color: white)
                y = bandTop + bandH + 12
            case "subtitle": paragraph(block.text ?? "", size: 10, mono: true, gap: 14)
            case "heading":
                ensure(min(followingHeight + 38, height - 120))
                y += 8
                let text = (block.text ?? "").uppercased()
                let h = textHeight(text, width: contentWidth - 20, size: 12.6, bold: true, mono: true)
                context.setFillColor(cyan)
                context.fill(CGRect(x: margin - 6, y: height - y - 3, width: 3.4, height: h - 2))
                _ = draw(text, x: margin + 6, top: y, width: contentWidth - 20, size: 12.6,
                         bold: true, mono: true, color: navy)
                y += h + 1
                context.setStrokeColor(CGColor(red: 0.031, green: 0.569, blue: 0.698, alpha: 0.55))
                context.setLineWidth(0.8)
                context.move(to: CGPoint(x: margin + 6, y: height - y))
                context.addLine(to: CGPoint(x: width - margin, y: height - y))
                context.strokePath()
                y += 7
            case "subheading":
                ensure(min(followingHeight + 30, height - 120))
                paragraph(block.text ?? "", size: 11.2, bold: true, mono: true, gap: 6, url: nil)
                y -= 6
                context.setFillColor(green)
                context.fill(CGRect(x: margin, y: height - y - 2, width: contentWidth, height: 1.0))
                y += 9
            case "paragraph": paragraph(block.text ?? "", url: block.url)
            case "note":
                let h = textHeight(block.text ?? "", width: contentWidth - 14, size: 8.5, mono: true)
                ensure(h + 10)
                context.setFillColor(green)
                context.fill(CGRect(x: margin - 6, y: height - y - h + 1, width: 2.2, height: h + 2))
                _ = draw(block.text ?? "", x: margin + 4, top: y, width: contentWidth - 14, size: 8.5,
                         mono: true, color: slate)
                y += h + 10
            case "code": paragraph(block.text ?? "", size: 7.65, mono: true, gap: 12)
            case "table": table(block.rows ?? [], widths: block.widths)
            case "figure": image(block.source ?? "", caption: block.caption ?? "")
            case "pagebreak": if y > 75 { newPage() }
            default: fatalError("Unknown report block \(block.type)")
            }
        }
        context.endPDFPage()
        context.closePDF()
    }
}

guard CommandLine.arguments.count == 3 else {
    fatalError("Usage: swift render_pdf.swift report.json output.pdf")
}
let input = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
let document = try JSONDecoder().decode(Document.self, from: Data(contentsOf: input))
let temp = output.deletingLastPathComponent().appendingPathComponent(".render_temp.pdf")
let first = Renderer(output: temp, root: input.deletingLastPathComponent(), status: document.status, totalPages: nil)
first.render(document)
var total = 1
if let probe = CGPDFDocument(temp as CFURL) { total = probe.numberOfPages }
let renderer = Renderer(output: output, root: input.deletingLastPathComponent(), status: document.status, totalPages: total)
renderer.render(document)
try? FileManager.default.removeItem(at: temp)
let audit: [String: Any] = ["pages": total, "overflow_warnings": renderer.overflowWarnings,
                          "renderer": "CoreGraphics / CoreText", "page_size": "A4"]
let auditURL = output.deletingLastPathComponent().appendingPathComponent("layout_validation.json")
try JSONSerialization.data(withJSONObject: audit, options: [.prettyPrinted, .sortedKeys]).write(to: auditURL)
print("Rendered \(total) pages; overflow warnings: \(renderer.overflowWarnings.count)")
