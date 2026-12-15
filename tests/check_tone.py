"""Synthetic Swift boundaries; never reads photographs."""

import pathlib
import subprocess
import tempfile
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
source = (ROOT / "cewe-fotoknihy/scripts/develop.swift").read_text()
checks = r"""
let neutral = try Recipe("{}")
let curve = Curve(["vibrance": 0.0001])
for step in 0...255 {
    let v = Double(step) / 255
    let result = curve.map(v, v, v)
    assert(abs(result.0 - v) * 255 <= 1)
    assert(abs(result.1 - v) * 255 <= 1)
    assert(abs(result.2 - v) * 255 <= 1)
}
assert(Curve(["softRoll": 1]).map(0, 0, 0).0 > 0.02)
assert(Curve(["softRoll": 1]).map(1, 1, 1).0 < 0.97)
do { _ = try Recipe("{\"softRoll\":0.5}"); fatalError("fraction accepted") }
catch {}
// Exercise the actual Core Image + JPEG path on a synthetic grey ramp.
let space = CGColorSpace(name: CGColorSpace.sRGB)!
var pixels = [UInt8]()
for _ in 0..<32 { for v in 0...255 { pixels += [UInt8(v), UInt8(v), UInt8(v), 255] } }
let input = CIImage(bitmapData: Data(pixels), bytesPerRow: 256 * 4,
                    size: CGSize(width: 256, height: 32), format: .RGBA8, colorSpace: space)
let jpeg: Data
do { jpeg = try encoded(neutral.render(input)) }
catch { print("FAIL renderer: \(error)"); exit(1) }
let file = CGImageSourceCreateWithData(jpeg as CFData, nil)!
let image = CGImageSourceCreateImageAtIndex(file, 0, nil)!
let context = CGContext(data: nil, width: 256, height: 32, bitsPerComponent: 8,
                        bytesPerRow: 1024, space: space,
                        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
context.draw(image, in: CGRect(x: 0, y: 0, width: 256, height: 32))
let data = context.data!.assumingMemoryBound(to: UInt8.self)
for x in 0...255 { for c in 0..<3 { assert(abs(Int(data[16 * 1024 + x * 4 + c]) - x) <= 1) } }
print("PASS neutral encoded grey ramp, explicit legacy shoulder, validation")
"""
if "--pure" in sys.argv:
    checks = (
        checks.split("// Exercise the actual")[0]
        + 'print("PASS pure neutral ramp, explicit legacy shoulder, validation")'
    )

with tempfile.TemporaryDirectory() as directory:
    script = pathlib.Path(directory) / "check.swift"
    script.write_text(source.split("do { try run(CommandLine.arguments) }")[0] + checks)
    subprocess.run(
        ["swift", "-module-cache-path", directory + "/modules", str(script)], check=True
    )
