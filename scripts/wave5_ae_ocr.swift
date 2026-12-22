// Wave 5 AE: text lines with boxes. Input: JSON array of image paths on stdin. Output: one JSON line per image,
// [path, [[text, x0, y0, x1, y1, confidence], ...]] in fractions of the image, y measured from the top.
import Foundation
import Vision

let paths = try JSONDecoder().decode([String].self, from: FileHandle.standardInput.readDataToEndOfFile())
for path in paths {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
    var rows: [[Any]] = []
    for obs in request.results ?? [] {
        guard let c = obs.topCandidates(1).first else { continue }
        let b = obs.boundingBox
        rows.append([c.string, b.minX, 1 - b.maxY, b.maxX, 1 - b.minY, c.confidence])
    }
    var data = try JSONSerialization.data(withJSONObject: [path, rows])
    data.append(10)
    FileHandle.standardOutput.write(data)
}
