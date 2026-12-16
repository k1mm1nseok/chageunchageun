import Foundation
import Vision
import AppKit

struct Line: Codable { let text:String; let confidence:Float; let box:[Double] }
struct Output: Codable { let engine:String; let languages:[String]; let lines:[Line] }
do {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    let supported = try req.supportedRecognitionLanguages()
    if CommandLine.arguments.count == 1 {
        print(String(data:try JSONEncoder().encode(supported),encoding:.utf8)!)
        exit(0)
    }
    guard supported.contains("ko-KR") else { throw NSError(domain:"KoreanOCRUnavailable",code:1) }
    req.recognitionLanguages = ["ko-KR", "en-US"].filter{supported.contains($0)}
    // A spelling guess must not silently change official names and numbers.
    req.usesLanguageCorrection = false
    let url=URL(fileURLWithPath:CommandLine.arguments[1])
    try VNImageRequestHandler(url:url,options:[:]).perform([req])
    let lines=(req.results ?? []).compactMap { o -> Line? in
        guard let c=o.topCandidates(1).first else{return nil}
        let b=o.boundingBox
        return Line(text:c.string,confidence:c.confidence,box:[b.minX,1-b.maxY,b.width,b.height])
    }.sorted { a,b in abs(a.box[1]-b.box[1])<min(a.box[3],b.box[3])*0.4 ? a.box[0]<b.box[0] : a.box[1]<b.box[1] }
    let out=Output(engine:"Apple Vision accurate",languages:req.recognitionLanguages,lines:lines)
    print(String(data:try JSONEncoder().encode(out),encoding:.utf8)!)
} catch {
    fputs("Local text recognition failed: \(error)\n",stderr)
    exit(1)
}
