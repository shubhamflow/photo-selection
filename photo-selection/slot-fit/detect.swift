// Finds faces, people, hands, the most eye-catching region and readable text in a photo, with Apple's Vision framework.
// Prints JSON; every box is [x, y, w, h] as fractions of the photo, measured from the top left.
// Build once: swiftc -O detect.swift -o detect      Run: ./detect photo.jpg
import Foundation
import Vision
import ImageIO

func box(_ r: CGRect) -> [Double] {  // Vision measures from the bottom left
    [Double(r.minX), Double(1 - r.maxY), Double(r.width), Double(r.height)].map { ($0 * 10000).rounded() / 10000 }
}

guard CommandLine.arguments.count == 2,
      let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: CommandLine.arguments[1]) as CFURL, nil),
      let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
    FileHandle.standardError.write("usage: detect photo.jpg (could not read the photo)\n".data(using: .utf8)!)
    exit(2)
}
let props = CGImageSourceCopyPropertiesAtIndex(src, 0, nil) as? [CFString: Any]
let orient = CGImagePropertyOrientation(rawValue: (props?[kCGImagePropertyOrientation] as? UInt32) ?? 1) ?? .up
let swapped = [.left, .right, .leftMirrored, .rightMirrored].contains(orient)

let faces = VNDetectFaceRectanglesRequest()
let people = VNDetectHumanRectanglesRequest()
people.upperBodyOnly = true  // stock photos rarely show whole bodies
let hands = VNDetectHumanHandPoseRequest()
hands.maximumHandCount = 8
let salient = VNGenerateAttentionBasedSaliencyImageRequest()
let text = VNRecognizeTextRequest()
text.recognitionLevel = .accurate
do {
    try VNImageRequestHandler(cgImage: img, orientation: orient).perform([faces, people, hands, salient, text])
} catch {
    FileHandle.standardError.write("Vision failed: \(error)\n".data(using: .utf8)!)
    exit(1)
}
let out: [String: Any] = [
    "width": swapped ? img.height : img.width,
    "height": swapped ? img.width : img.height,
    "faces": (faces.results ?? []).map { box($0.boundingBox) },
    "people": (people.results ?? []).map { box($0.boundingBox) },
    "hands": (hands.results ?? []).compactMap { h -> [Double]? in   // the box round each hand's confident points
        let pts = ((try? h.recognizedPoints(.all)) ?? [:]).values.filter { $0.confidence > 0.3 }
        guard pts.count >= 6 else { return nil }
        let xs = pts.map { $0.location.x }, ys = pts.map { $0.location.y }
        return box(CGRect(x: xs.min()!, y: ys.min()!, width: xs.max()! - xs.min()!, height: ys.max()! - ys.min()!))
    },
    "salient": ((salient.results?.first)?.salientObjects ?? []).map { box($0.boundingBox) },
    "text": (text.results ?? []).compactMap { o -> [String: Any]? in
        guard let c = o.topCandidates(1).first else { return nil }
        return ["string": c.string, "confidence": Double(c.confidence), "box": box(o.boundingBox)]
    },
]
print(String(data: try! JSONSerialization.data(withJSONObject: out, options: [.sortedKeys]), encoding: .utf8)!)
