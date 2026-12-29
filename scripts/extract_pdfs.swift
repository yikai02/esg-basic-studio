import Foundation
import PDFKit

let args = CommandLine.arguments
if args.count < 2 {
    fputs("Usage: swift extract_pdfs.swift <pdf_dir>\n", stderr)
    exit(1)
}

let dirUrl = URL(fileURLWithPath: args[1], isDirectory: true)
let fm = FileManager.default
guard let items = try? fm.contentsOfDirectory(at: dirUrl, includingPropertiesForKeys: nil) else {
    fputs("Failed to list directory\n", stderr)
    exit(1)
}

let pdfs = items.filter { $0.pathExtension.lowercased() == "pdf" }.sorted { $0.lastPathComponent < $1.lastPathComponent }
var count = 0
for pdfUrl in pdfs {
    guard let doc = PDFDocument(url: pdfUrl) else {
        fputs("[ERR] Cannot open PDF: \(pdfUrl.lastPathComponent)\n", stderr)
        exit(1)
    }
    var chunks: [String] = []
    for i in 0..<doc.pageCount {
        let text = doc.page(at: i)?.string ?? ""
        chunks.append("<<<PAGE \(i + 1)/\(doc.pageCount)>>>\n\(text)")
    }
    let outUrl = pdfUrl.deletingPathExtension().appendingPathExtension("txt")
    let full = chunks.joined(separator: "\n")
    try! full.write(to: outUrl, atomically: true, encoding: .utf8)
    print("[TXT] \(outUrl.lastPathComponent) pages=\(doc.pageCount) chars=\(full.count)")
    count += 1
}
print("Extracted \(count) PDFs")
