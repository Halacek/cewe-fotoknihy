// Usage: swift proof.swift [--overview] [--faces-1to1] [--tiles] [--chronological] [--index INDEX.json] NEW_DIR [FILE ...]
import AppKit
import CoreML
import CoreText
import CryptoKit
import ImageIO
import UniformTypeIdentifiers
import Vision

struct Photo: Encodable {
    let file: String
    let previewOnly: Bool
    var sha256: String?
    var width: Int?
    var height: Int?
    var captured: String?
    var uuid: String?
    var burstID: String?
    var photosDate: String?
    var offset: String?
    var camera: String?
    var sourceProfile: String?
    var faceFiles: [String] = []
    var tones: [String: Double]?
    var faces: [[Double]] = []
    var warnings: [String] = []
    var error: String?
}

enum ProofError: LocalizedError {
    case image, details, sheet, save(String)

    var errorDescription: String? {
        switch self {
        case .image: "Unsupported or unreadable image"
        case .details: "Could not decode the full-resolution image"
        case .sheet: "Could not allocate a proof sheet"
        case .save(let file): "Could not write \(file)"
        }
    }
}

func diagnostic(_ message: String) {
    FileHandle.standardError.write(Data((message + "\n").utf8))
}

func digest(_ url: URL) throws -> String {
    let file = try FileHandle(forReadingFrom: url)
    defer { try? file.close() }
    var hash = SHA256()
    while let chunk = try file.read(upToCount: 1_048_576), !chunk.isEmpty {
        hash.update(data: chunk)
    }
    return hash.finalize().map { String(format: "%02x", Int($0)) }.joined()
}

func orientedImage(_ source: CGImageSource, maxSize: Int) -> CGImage? {
    CGImageSourceCreateThumbnailAtIndex(source, 0, [
        kCGImageSourceCreateThumbnailFromImageAlways: true,
        kCGImageSourceCreateThumbnailWithTransform: true,
        kCGImageSourceThumbnailMaxPixelSize: maxSize
    ] as CFDictionary)
}

// Sample the oriented proof in sRGB. Percentiles describe the scene, not correct exposure.
func levels(_ image: CGImage) -> [String: Double]? {
    let scale = min(1, 720 / CGFloat(max(image.width, image.height)))
    let w = max(1, Int(CGFloat(image.width) * scale))
    let h = max(1, Int(CGFloat(image.height) * scale))
    guard let space = CGColorSpace(name: CGColorSpace.sRGB),
          let canvas = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8,
                                bytesPerRow: w * 4, space: space,
                                bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue),
          let pixels = canvas.data?.assumingMemoryBound(to: UInt8.self) else { return nil }
    canvas.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
    var bins = Array(repeating: 0, count: 256)
    var bright = 0, dark = 0
    for i in stride(from: 0, to: w * h * 4, by: 4) {
        let r = Int(pixels[i]), g = Int(pixels[i+1]), b = Int(pixels[i+2])
        bins[(54*r + 183*g + 19*b) >> 8] += 1
        if max(r, g, b) >= 253 { bright += 1 }
        if max(r, g, b) <= 3 { dark += 1 }
    }
    func percentile(_ p: Int) -> Double {
        var n = 0
        for (index, value) in bins.enumerated() {
            n += value
            if n * 100 >= p * w * h { return Double(index) }
        }
        return 255
    }
    return ["p01": percentile(1), "p50": percentile(50), "p99": percentile(99),
            "nearBlackPct": 100 * Double(dark) / Double(w*h),
            "brightChannelPct": 100 * Double(bright) / Double(w*h)]
}

func faceBoxes(_ image: CGImage) throws -> [CGRect] {
    let request = VNDetectFaceRectanglesRequest()
    // Use the CPU so this works without access to the Neural Engine.
    if #available(macOS 14, *) {
        for (stage, devices) in try request.supportedComputeStageDevices {
            let cpu = devices.first { device in
                if case .cpu = device { return true }
                return false
            }
            if let cpu { request.setComputeDevice(cpu, for: stage) }
        }
    } else {
        request.usesCPUOnly = true
    }
    try VNImageRequestHandler(cgImage: image, orientation: .up).perform([request])
    return (request.results ?? []).map { face in
        let box = face.boundingBox
        return CGRect(x: box.minX, y: 1 - box.maxY, width: box.width, height: box.height)
            .intersection(CGRect(x: 0, y: 0, width: 1, height: 1))
    }.filter { !$0.isEmpty }.sorted {
        $0.minX == $1.minX ? $0.minY < $1.minY : $0.minX < $1.minX
    }
}

// Supplement whole-image detections. Prefer those boxes over partial tile detections.
func tiledFaces(_ image: CGImage, existing: [CGRect]) throws -> [CGRect] {
    let w = CGFloat(image.width), h = CGFloat(image.height)
    let side = 1600
    var found = existing
    for top in stride(from: 0, to: image.height, by: 1280) {
        for left in stride(from: 0, to: image.width, by: 1280) {
            let tile = CGRect(x: left, y: top, width: min(side, image.width-left),
                              height: min(side, image.height-top))
            if min(tile.width, tile.height) <= 320 { continue }
            guard let part = image.cropping(to: tile) else { throw ProofError.details }
            for box in try faceBoxes(part) {
                let full = CGRect(x: (tile.minX + box.minX*tile.width)/w,
                                  y: (tile.minY + box.minY*tile.height)/h,
                                  width: box.width*tile.width/w, height: box.height*tile.height/h)
                if found.contains(where: { sameDetection($0, full) }) { continue }
                found.append(full)
            }
        }
    }
    return found.sorted { $0.minX == $1.minX ? $0.minY < $1.minY : $0.minX < $1.minX }
}

func sameDetection(_ a: CGRect, _ b: CGRect) -> Bool {
    let overlap = a.intersection(b)
    return !overlap.isEmpty && overlap.width * overlap.height >
        0.5 * min(a.width*a.height, b.width*b.height)
}

func faceCrop(_ face: CGRect, from image: CGImage) -> CGImage? {
    let box = CGRect(x: face.minX * CGFloat(image.width), y: face.minY * CGFloat(image.height),
                     width: face.width * CGFloat(image.width), height: face.height * CGFloat(image.height))
    let padded = box.insetBy(dx: -box.width * 0.24, dy: -box.height * 0.24).integral
    return image.cropping(to: padded.intersection(
        CGRect(x: 0, y: 0, width: image.width, height: image.height)))
}

final class Sheets {
    private let directory: URL
    private let prefix: String
    private let rows: Int
    private let cellHeight: Int
    private let columns: Int
    private let cellWidth: Int
    private let margin: CGFloat = 18
    private var canvas: CGContext?
    private var page = 0
    private var used = 0

    init(_ directory: URL, _ prefix: String, rows: Int, cellHeight: Int, columns: Int = 2) {
        self.columns = columns
        self.cellWidth = 1640 / columns
        self.directory = directory
        self.prefix = prefix
        self.rows = rows
        self.cellHeight = cellHeight
    }

    private func blank() throws -> CGContext {
        guard let colorSpace = CGColorSpace(name: CGColorSpace.sRGB),
              let context = CGContext(data: nil, width: columns * cellWidth, height: rows * cellHeight,
                                      bitsPerComponent: 8, bytesPerRow: 0, space: colorSpace,
                                      bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else {
            throw ProofError.sheet
        }
        context.setFillColor(gray: 0.11, alpha: 1)
        context.fill(CGRect(x: 0, y: 0, width: columns * cellWidth, height: rows * cellHeight))
        context.interpolationQuality = .high
        return context
    }

    private func drawLabel(_ label: String, at origin: CGPoint, in context: CGContext) {
        let attributes: [NSAttributedString.Key: Any] = [
            .font: NSFont.monospacedSystemFont(ofSize: 20, weight: .medium),
            .foregroundColor: NSColor.white
        ]
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: label, attributes: attributes))
        let ellipsis = CTLineCreateWithAttributedString(NSAttributedString(string: "…", attributes: attributes))
        let fitted = CTLineCreateTruncatedLine(line, CGFloat(cellWidth) - 2 * margin, .end, ellipsis)
        context.textPosition = origin
        CTLineDraw(fitted ?? line, context)
    }

    func add(_ image: CGImage, label: String, maxMagnification: CGFloat) throws {
        if canvas == nil { canvas = try blank() }
        guard let context = canvas else { throw ProofError.sheet }
        let left = CGFloat((used % columns) * cellWidth)
        let bottom = CGFloat((rows - 1 - used / columns) * cellHeight)
        let frame = CGRect(x: left + margin, y: bottom + 51,
                           width: CGFloat(cellWidth) - 2 * margin,
                           height: CGFloat(cellHeight) - 51 - margin)
        let scale = min(frame.width / CGFloat(image.width), frame.height / CGFloat(image.height),
                        maxMagnification)
        let width = CGFloat(image.width) * scale
        let height = CGFloat(image.height) * scale
        context.draw(image, in: CGRect(x: frame.midX - width / 2, y: frame.midY - height / 2,
                                       width: width, height: height))
        drawLabel(label, at: CGPoint(x: left + margin, y: bottom + 21), in: context)
        used += 1
        if used == rows * columns { try finish() }
    }

    func finish() throws {
        guard let canvas else { return }
        let name = String(format: "%@-%03d.png", prefix, page + 1)
        let url = directory.appendingPathComponent(name)
        guard let image = canvas.makeImage(),
              let target = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString,
                                                          1, nil) else { throw ProofError.save(name) }
        CGImageDestinationAddImage(target, image, nil)
        guard CGImageDestinationFinalize(target) else { throw ProofError.save(name) }
        self.canvas = nil
        used = 0
        page += 1
    }
}

func writeProof(_ file: String, number: Int, frames: Sheets, details: Sheets, quick: Bool, tiled: Bool, faceDirectory: URL?, metadata: IndexedPhoto? = nil) throws -> Photo {
    let url = URL(fileURLWithPath: file)
    var photo = Photo(file: url.standardizedFileURL.path, previewOnly: quick || url.lastPathComponent.hasPrefix("PREVIEW-"))
    photo.uuid = metadata?.uuid
    photo.burstID = metadata?.burst_id
    photo.photosDate = metadata?.date
    do { photo.sha256 = try digest(url) }
    catch {
        photo.error = error.localizedDescription
        return photo
    }
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
          let width = properties[kCGImagePropertyPixelWidth] as? Int,
          let height = properties[kCGImagePropertyPixelHeight] as? Int,
          let preview = orientedImage(source, maxSize: quick ? 640 : 2400) else {
        photo.error = ProofError.image.localizedDescription
        return photo
    }
    let rotated = (5...8).contains(properties[kCGImagePropertyOrientation] as? Int ?? 1)
    photo.width = rotated ? height : width
    photo.height = rotated ? width : height
    let exif = properties[kCGImagePropertyExifDictionary] as? [CFString: Any]
    photo.captured = exif?[kCGImagePropertyExifDateTimeOriginal] as? String
    photo.offset = exif?[kCGImagePropertyExifOffsetTimeOriginal] as? String
    let tiff = properties[kCGImagePropertyTIFFDictionary] as? [CFString: Any]
    photo.camera = tiff?[kCGImagePropertyTIFFModel] as? String
    photo.sourceProfile = properties[kCGImagePropertyProfileName] as? String ?? "unspecified"
    photo.tones = levels(preview)
    if photo.tones?["nearBlackPct"] == 100 {
        photo.error = "All-black sample. Verify the file and native ImageIO access before judging exposure."
        return photo
    }
    let filename = url.lastPathComponent.components(separatedBy: .controlCharacters).joined(separator: " ")
    let time = metadata?.date ?? photo.captured ?? "unknown time"
    let series = metadata?.burst_id.map { " #" + String($0.prefix(5)) } ?? ""
    let label = String(format: "%03d", number) + " " + String(time.prefix(19)) + series
    try frames.add(preview, label: "\(label)  \(filename)", maxMagnification: 1)
    if quick { return photo }

    try addFaceDetails(preview, from: source, maxSize: max(width, height),
                       label: label, filename: filename, to: details, photo: &photo, tiled: tiled, directory: faceDirectory, number: number)
    return photo
}

func addFaceDetails(_ preview: CGImage, from source: CGImageSource, maxSize: Int,
                    label: String, filename: String, to details: Sheets, photo: inout Photo, tiled: Bool, directory: URL?, number: Int) throws {
    var faces: [CGRect]
    do { faces = try faceBoxes(preview) }
    catch {
        photo.warnings.append("Face detection failed: \(error.localizedDescription)")
        return
    }
    photo.faces = faces.map { [$0.minX, $0.minY, $0.width, $0.height] }
    guard tiled || !faces.isEmpty else { return }

    guard let original = orientedImage(source, maxSize: maxSize) else {
        photo.warnings.append(ProofError.details.localizedDescription)
        return
    }
    if tiled && maxSize > 1600 {
        do {
            faces = try tiledFaces(original, existing: faces)
            photo.faces = faces.map { [$0.minX, $0.minY, $0.width, $0.height] }
        } catch {
            photo.warnings.append("Tile detection incomplete: \(error.localizedDescription)")
        }
    }
    for (index, face) in faces.enumerated() {
        guard let crop = faceCrop(face, from: original) else {
            photo.warnings.append("Could not crop face \(index + 1)")
            continue
        }
        if let directory {
            let name = String(format: "face-%03d-%02d.png", number, index + 1)
            let url = directory.appendingPathComponent(name)
            guard let destination = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else { throw ProofError.save(name) }
            CGImageDestinationAddImage(destination, crop, nil)
            guard CGImageDestinationFinalize(destination) else { throw ProofError.save(name) }
            photo.faceFiles.append(name)
        }
        try details.add(crop, label: "\(label)  Face \(index + 1)  \(filename)", maxMagnification: 2)
    }
}

// EXIF local times compare only after the operator reconciles camera clocks.
func captureTime(_ file: String) -> String {
    guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: file) as CFURL, nil),
          let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
          let exif = properties[kCGImagePropertyExifDictionary] as? [CFString: Any],
          let date = exif[kCGImagePropertyExifDateTimeOriginal] as? String else { return "~" }
    return date
}

struct IndexedPhoto: Decodable {
    let uuid: String
    let date: String?
    let burst_id: String?
    let file: String?
    let preview: String?
}

struct ProofInput {
    let file: String
    var metadata: IndexedPhoto? = nil
}

func photoTime(_ value: String?) -> Double {
    guard let value else { return .infinity }
    let parser = ISO8601DateFormatter()
    parser.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
    if let date = parser.date(from: value) { return date.timeIntervalSince1970 }
    parser.formatOptions = [.withInternetDateTime]
    return parser.date(from: value)?.timeIntervalSince1970 ?? .infinity
}

func indexedInputs(_ path: String) throws -> [ProofInput] {
    let url = URL(fileURLWithPath: path)
    let rows = try JSONDecoder().decode([IndexedPhoto].self, from: Data(contentsOf: url))
    var seen = Set<String>()
    var inputs: [ProofInput] = []
    for row in rows {
        guard UUID(uuidString: row.uuid) != nil, seen.insert(row.uuid.lowercased()).inserted else {
            throw ProofError.save("Invalid or duplicate UUID in index: \(row.uuid)")
        }
        guard let name = row.file ?? row.preview else {
            diagnostic("\(row.uuid): no exported file or preview; omitted")
            continue
        }
        let file = URL(fileURLWithPath: name, relativeTo: url.deletingLastPathComponent()).standardizedFileURL
        let identity = row.file == nil
            ? String(file.deletingPathExtension().lastPathComponent.dropFirst("PREVIEW-".count))
            : file.deletingLastPathComponent().lastPathComponent
        guard identity.lowercased() == row.uuid.lowercased(),
              row.file != nil || file.lastPathComponent.hasPrefix("PREVIEW-") else {
            throw ProofError.save("UUID/path mismatch: \(name)")
        }
        inputs.append(ProofInput(file: file.path, metadata: row))
    }
    return orderIndexed(inputs)
}

func orderIndexed(_ inputs: [ProofInput]) -> [ProofInput] {
    func group(_ input: ProofInput) -> String {
        if let burst = input.metadata?.burst_id, !burst.isEmpty { return "burst:" + burst }
        return "photo:" + (input.metadata?.uuid ?? input.file)
    }
    let groups = Dictionary(grouping: inputs, by: group)
    let times = groups.mapValues { $0.map { photoTime($0.metadata?.date) }.min() ?? .infinity }
    return inputs.sorted { a, b in
        let ga = group(a), gb = group(b)
        if times[ga]! != times[gb]! { return times[ga]! < times[gb]! }
        if ga != gb { return ga < gb }
        let ta = photoTime(a.metadata?.date), tb = photoTime(b.metadata?.date)
        if ta != tb { return ta < tb }
        return (a.metadata?.uuid ?? a.file) < (b.metadata?.uuid ?? b.file)
    }
}

func run() throws -> Int32 {
    var args = CommandLine.arguments
    var indexPath: String?
    if let position = args.firstIndex(of: "--index") {
        guard position + 1 < args.count else { throw ProofError.save("--index requires a path") }
        indexPath = args[position + 1]
        args.removeSubrange(position...position + 1)
    }
    let quick = args.contains("--overview")
    let fullFaces = args.contains("--faces-1to1")
    let tiled = args.contains("--tiles")
    if quick && (tiled || fullFaces) { throw ProofError.save("Face options require the detail pass") }
    let chronological = args.contains("--chronological")
    args.removeAll { ["--overview", "--faces-1to1", "--tiles", "--chronological"].contains($0) }
    guard args.count >= (indexPath == nil ? 3 : 2) else {
        diagnostic("Usage: swift proof.swift [--overview] [--faces-1to1] [--tiles] [--chronological] [--index INDEX.json] NEW_DIR [FILE ...]")
        return 2
    }
    if indexPath != nil && args.count != 2 { throw ProofError.save("Use --index without FILE arguments") }
    var inputs = try indexPath.map { try indexedInputs($0) } ?? args.dropFirst(2).map { ProofInput(file: $0) }
    guard !inputs.isEmpty else { throw ProofError.save("No files to review") }
    let directory = URL(fileURLWithPath: args[1], isDirectory: true)
    guard mkdir(directory.path, 0o700) == 0 else {
        throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
    }
    let frames = quick ? Sheets(directory, "overview", rows: 5, cellHeight: 342, columns: 4)
                       : Sheets(directory, "frames", rows: 3, cellHeight: 560)
    let details = Sheets(directory, "faces", rows: 2, cellHeight: 710)
    var photos: [Photo] = []
    if chronological && indexPath == nil {
        let dates = inputs.map { captureTime($0.file) }
        let order = inputs.indices.sorted { a, b in
            dates[a] == dates[b] ? a < b : dates[a] < dates[b]
        }
        inputs = order.map { inputs[$0] }
    }
    for (index, input) in inputs.enumerated() {
        let file = input.file
        let photo = try autoreleasepool {
            try writeProof(file, number: index + 1, frames: frames, details: details, quick: quick, tiled: tiled, faceDirectory: fullFaces ? directory : nil, metadata: input.metadata)
        }
        for message in [photo.error].compactMap({ $0 }) + photo.warnings {
            diagnostic("\(file): \(message)")
        }
        photos.append(photo)
    }
    try frames.finish()
    try details.finish()
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
    try encoder.encode(photos).write(to: directory.appendingPathComponent("proof.json"), options: .atomic)
    return photos.contains { $0.error != nil } ? 1 : 0
}

do { exit(try run()) }
catch {
    diagnostic(error.localizedDescription)
    exit(1)
}
