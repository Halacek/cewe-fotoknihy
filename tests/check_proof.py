"""Pure metadata tests; no Photos library or images are read."""

from pathlib import Path
import subprocess
import tempfile

source = (
    Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts/proof.swift"
).read_text()
checks = r"""
func entry(_ n: Int, _ date: String?, _ burst: String?) -> ProofInput {
    let uid = String(format: "00000000-0000-0000-0000-%012d", n)
    return ProofInput(file: String(n), metadata: IndexedPhoto(uuid: uid, date: date, burst_id: burst, file: nil, preview: nil))
}
let face = CGRect(x: 0.2, y: 0.2, width: 0.1, height: 0.1)
assert(sameDetection(face,face.insetBy(dx: 0.01,dy: 0.01)))
assert(!sameDetection(face,face.offsetBy(dx: 0.09,dy: 0)))
let result = orderIndexed([
    entry(4, nil, nil), entry(3, "2026-01-01T12:03:00+01:00", "A"),
    entry(2, "2026-01-01T12:02:00+01:00", nil), entry(1, "2026-01-01T12:01:00+01:00", "A")])
assert(result.map { $0.file } == ["1", "3", "2", "4"])
assert(photoTime("2026-01-01T12:00:00+01:00") == photoTime("2026-01-01T11:00:00Z"))
let root = URL(fileURLWithPath: CommandLine.arguments[1])
let uid = "00000000-0000-0000-0000-000000000001"
let index = root.appendingPathComponent("index.json")
try Data("[{\"uuid\":\"\(uid)\",\"preview\":\"PREVIEW-\(uid).jpg\"}]".utf8).write(to: index)
let loaded = try indexedInputs(index.path)
assert(loaded.first!.file == root.appendingPathComponent("PREVIEW-\(uid).jpg").path)
try Data("[{\"uuid\":\"\(uid)\",\"file\":\"wrong/image.jpg\"}]".utf8).write(to: index)
do { _ = try indexedInputs(index.path); fatalError("UUID mismatch accepted") } catch {}
print("PASS corrected chronology, burst grouping, unknown last, timezone, UUID mapping")
"""
with tempfile.TemporaryDirectory() as directory:
    script = Path(directory) / "check.swift"
    script.write_text(source.split("func run() throws -> Int32 {")[0] + checks)
    subprocess.run(
        ["swift", "-module-cache-path", directory + "/modules", str(script), directory],
        check=True,
    )
