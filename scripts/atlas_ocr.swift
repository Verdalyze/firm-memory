// Offline discovery OCR. Input is a JSON array of local manifest paths.
import Foundation
import Vision

let paths = try JSONDecoder().decode([String].self, from: FileHandle.standardInput.readDataToEndOfFile())
let lock = NSLock()
let workers = 5
DispatchQueue.concurrentPerform(iterations: workers) { worker in
    for i in stride(from: worker, to: paths.count, by: workers) {
        autoreleasepool {
            let request = VNRecognizeTextRequest()
            request.recognitionLevel = CommandLine.arguments.contains("--fast") ? .fast : .accurate
            request.usesLanguageCorrection = false
            do {
                try VNImageRequestHandler(url: URL(fileURLWithPath: paths[i])).perform([request])
                let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
                var data = try JSONEncoder().encode([paths[i], lines.joined(separator: "\n")])
                data.append(10)
                lock.lock()
                FileHandle.standardOutput.write(data)
                lock.unlock()
            } catch {
                FileHandle.standardError.write(Data("OCR failed for \(paths[i]): \(error)\n".utf8))
            }
        }
    }
}
