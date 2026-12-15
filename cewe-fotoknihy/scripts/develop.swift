// Offline, opt-in, full-size SDR proof. One recipe per photograph.
import CoreImage
import ImageIO
import UniformTypeIdentifiers
import Foundation

struct Problem: LocalizedError {
    let errorDescription: String?
    init(_ message: String) { errorDescription = message }
}

struct Curve {
    let black, white, lift, vibrance, amber, blue, neutral, warmth: Double
    let softRoll: Bool
    init(_ p: [String: Double]) {
        softRoll = p["softRoll"] == 1
        black = (p["blackPoint"] ?? 0)/255
        white = (p["whitePoint"] ?? 255)/255
        lift = p["lift"] ?? 0
        vibrance = p["vibrance"] ?? 0
        amber = p["amber"] ?? 0
        blue = p["blue"] ?? 0
        neutral = p["neutral"] ?? 0
        warmth = p["warmth"] ?? 0
    }
    func roll(_ v: Double) -> Double {
        guard softRoll else { return min(1, max(0, v)) }
        if v > 0.9 { return 1 - 0.1 * exp((0.9-v)*10) }
        if v < 0.08 { return 0.08 * exp((v-0.08)*12.5) }
        return v
    }
    func map(_ r: Double, _ g: Double, _ b: Double) -> (Double,Double,Double) {
        let y = 0.24*r + 0.68*g + 0.08*b
        let chroma = max(r,g,b)-min(r,g,b)
        let light = (y-black)/(white-black) + lift*y*pow(1-y,3)
        let warm = min(1,max(0,(r-b-0.17)*5)) * min(1,max(0,(r-g)*8))
        let cool = min(1,max(0,(b-r)*6))
        let grey = min(1,max(0,(0.28-chroma)*7)) * min(1,max(0,(y-0.45)*6))
        let sat = 1 + vibrance*(1-chroma) + warm*abs(amber)*0.32 + cool*blue - grey*neutral
        let hue = amber*warm
        let temp = warmth * y * (1-y)
        let red = light + (r-y)*sat + hue*0.042 + temp
        let green = light + (g-y)*sat - hue*0.085 + blue*cool*0.018
        let blueOut = light + (b-y)*sat - temp - hue*0.016
        return (roll(red),roll(green),roll(blueOut))
    }
}

struct Recipe {
    let settings: [String: Double]
    init(_ json: String) throws {
        let map = try JSONDecoder().decode([String: Double].self, from: Data(json.utf8))
        let limits: [String: ClosedRange<Double>] = [
            "ev": -2...2, "temperature": 4000...9000, "tint": -80...80,
            "shadows": 0...1, "highlights": 0...1, "contrast": 0.6...1.4,
            "saturation": 0...1.4, "sharpness": 0...1,
            "blackPoint": -10...90, "whitePoint": 145...275, "lift": -0.5...1.5,
            "vibrance": -0.5...1, "amber": -1...1, "blue": -0.4...1,
            "neutral": 0...1, "warmth": -0.4...0.4, "softRoll": 0...1
        ]
        for (key, value) in map where limits[key]?.contains(value) != true {
            throw Problem("Unknown or out-of-range control: \(key) = \(value)")
        }
        if let roll = map["softRoll"], roll != 0 && roll != 1 {
            throw Problem("softRoll must be 0 or 1")
        }
        settings = map
    }

    // The cube works in sRGB; the legacy soft shoulder is explicitly opt-in.
    func grade(_ image: CIImage) -> CIImage {
        let keys = ["blackPoint", "whitePoint", "lift", "vibrance", "amber", "blue", "neutral", "warmth", "softRoll"]
        guard keys.contains(where: { settings[$0] != nil }) else { return image }
        let n = 48
        let step = 1.0 / Double(n-1)
        var lut = [Float]()
        lut.reserveCapacity(n*n*n*4)
        let curve = Curve(settings)
        for b in 0..<n {
            for g in 0..<n {
                for r in 0..<n {
                    let rgb = curve.map(Double(r)*step,Double(g)*step,Double(b)*step)
                    lut.append(Float(rgb.0))
                    lut.append(Float(rgb.1))
                    lut.append(Float(rgb.2))
                    lut.append(1)
                }
            }
        }
        return image.applyingFilter("CIColorCubeWithColorSpace", parameters: [
            "inputCubeDimension":n, "inputCubeData":lut.withUnsafeBytes { Data($0) },
            "inputColorSpace":CGColorSpace(name: CGColorSpace.sRGB)!])
    }

    func color(_ image: CIImage) -> CIImage {
        var result = image
        if settings["temperature"] != nil || settings["tint"] != nil {
            result = result.applyingFilter("CITemperatureAndTint", parameters: [
                "inputNeutral": CIVector(x: 6500, y: 0),
                "inputTargetNeutral": CIVector(x: settings["temperature"] ?? 6500,
                                                y: settings["tint"] ?? 0)])
        }
        if let ev = settings["ev"] {
            result = result.applyingFilter("CIExposureAdjust", parameters: ["inputEV": ev])
        }
        return result
    }

    func render(_ image: CIImage) -> CIImage {
        var result = color(image).clampedToExtent()
        if settings["highlights"] != nil || settings["shadows"] != nil {
            result = result.applyingFilter("CIHighlightShadowAdjust", parameters: [
                "inputShadowAmount": settings["shadows"] ?? 0,
                "inputHighlightAmount": 1 - (settings["highlights"] ?? 0)])
        }
        if settings["contrast"] != nil || settings["saturation"] != nil {
            result = result.applyingFilter("CIColorControls", parameters: [
                "inputContrast": settings["contrast"] ?? 1,
                "inputSaturation": settings["saturation"] ?? 1])
        }
        result = grade(result)
        if let detail = settings["sharpness"] {
            result = result.applyingFilter("CISharpenLuminance", parameters: ["inputSharpness": detail])
        }
        return result.cropped(to: image.extent)
    }
}

func encoded(_ image: CIImage) throws -> Data {
    let context = CIContext(options: [.useSoftwareRenderer: true, .cacheIntermediates: false])
    guard let space = CGColorSpace(name: CGColorSpace.sRGB),
          let output = context.createCGImage(image, from: image.extent, format: .RGBA8, colorSpace: space)
    else { throw Problem("Cannot render sRGB") }
    let data = NSMutableData()
    guard let destination = CGImageDestinationCreateWithData(data, UTType.jpeg.identifier as CFString, 1, nil)
    else { throw Problem("Cannot create JPEG") }
    CGImageDestinationAddImage(destination, output, [kCGImageDestinationLossyCompressionQuality: 0.97] as CFDictionary)
    guard CGImageDestinationFinalize(destination),
          let check = CGImageSourceCreateWithData(data, nil),
          let decoded = CGImageSourceCreateImageAtIndex(check, 0, nil),
          decoded.width == output.width, decoded.height == output.height
    else { throw Problem("Cannot verify encoded dimensions") }
    return data as Data
}

func run(_ args: [String]) throws {
    guard args.count == 4 else { throw Problem("swift develop.swift INPUT NEW.jpg JSON_RECIPE") }
    let source = URL(fileURLWithPath: args[1]), target = URL(fileURLWithPath: args[2])
    let recipe = try Recipe(args[3])
    guard ["jpg", "jpeg"].contains(target.pathExtension.lowercased()),
          !FileManager.default.fileExists(atPath: target.path) else { throw Problem("Choose a new .jpg") }
    guard let file = CGImageSourceCreateWithURL(source as CFURL, nil),
          let type = CGImageSourceGetType(file) as String?,
          [UTType.jpeg.identifier, UTType.heic.identifier].contains(type),
          let photo = CIImage(contentsOf: source, options: [.applyOrientationProperty: true])
    else { throw Problem("Expected a readable JPEG or HEIC") }
    let data = try encoded(recipe.render(photo))
    let dir = target.deletingLastPathComponent()
    let temp = dir.appendingPathComponent(".\(UUID().uuidString).jpg")
    try data.write(to: temp, options: .withoutOverwriting)
    defer { try? FileManager.default.removeItem(at: temp) }
    try FileManager.default.linkItem(at: temp, to: target)
    let properties = CGImageSourceCopyPropertiesAtIndex(file, 0, nil) as? [CFString: Any]
    let profile = properties?[kCGImagePropertyProfileName] as? String ?? "unspecified"
    print("Source ICC: \(profile); output: sRGB; softRoll: \(recipe.settings["softRoll"] ?? 0)")
    print("\(target.lastPathComponent)  \(Int(photo.extent.width)) x \(Int(photo.extent.height))  sRGB")
}

do { try run(CommandLine.arguments) }
catch {
    FileHandle.standardError.write(Data((error.localizedDescription + "\n").utf8))
    exit(1)
}
