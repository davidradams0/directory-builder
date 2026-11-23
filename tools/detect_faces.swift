// detect_faces.swift — find faces in photos with Apple's Vision framework.
//
// Usage: detect_faces <image> [<image> ...]
// Prints one JSON object: { "<path>": [[x, y, w, h, confidence], ...], ... }
// Boxes are fractions of the *upright* image (EXIF orientation applied), with
// the origin at the top-left — the same space PIL sees after exif_transpose.
// An unreadable image maps to null.
//
// Built and called by src/faces.py; nothing else depends on it. macOS only.

import Foundation
import ImageIO
import Vision

func faces(in path: String) -> [[Double]]? {
    let url = URL(fileURLWithPath: path)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { return nil }

    var orientation = CGImagePropertyOrientation.up
    if let props = CGImageSourceCopyPropertiesAtIndex(src, 0, nil) as? [CFString: Any],
       let raw = props[kCGImagePropertyOrientation] as? UInt32,
       let o = CGImagePropertyOrientation(rawValue: raw) {
        orientation = o
    }

    let request = VNDetectFaceRectanglesRequest()
    let handler = VNImageRequestHandler(cgImage: img, orientation: orientation, options: [:])
    do { try handler.perform([request]) } catch { return nil }

    // Vision reports boxes in the oriented image, origin bottom-left.
    return (request.results ?? []).map { f in
        let b = f.boundingBox
        return [Double(b.minX), Double(1 - b.maxY), Double(b.width), Double(b.height),
                Double(f.confidence)]
    }
}

var out: [String: Any] = [:]
for path in CommandLine.arguments.dropFirst() {
    out[path] = faces(in: path) ?? NSNull()
}
let data = try! JSONSerialization.data(withJSONObject: out, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
