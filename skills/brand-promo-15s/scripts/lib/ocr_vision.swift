// OCR via Apple Vision. usage: ocr_vision img1.png img2.png ... -> one JSON array on stdout.
// Each item: text, conf (0-1), x/y (top-left origin, 0-1), w/h (0-1).
import Foundation
import Vision
import ImageIO

func load(_ p: String) -> CGImage? {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

var out: [[String: Any]] = []
for p in CommandLine.arguments.dropFirst() {
    var items: [[String: Any]] = []
    if let img = load(p) {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.recognitionLanguages = ["zh-Hans", "en-US"]
        req.usesLanguageCorrection = false
        try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
        for o in req.results ?? [] {
            guard let c = o.topCandidates(1).first else { continue }
            let b = o.boundingBox
            items.append(["text": c.string, "conf": Double(c.confidence), "x": Double(b.minX), "y": Double(1 - b.maxY),
                          "w": Double(b.width), "h": Double(b.height)])
        }
    }
    out.append(["path": p, "items": items])
}
let data = try! JSONSerialization.data(withJSONObject: out, options: [])
print(String(data: data, encoding: .utf8)!)
