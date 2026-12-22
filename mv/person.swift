// Personmask för film: läser BGRA-rutor (W x H) från stdin, skriver 8-bitars masker (w x h) till stdout.
// Bygg: swiftc -O person.swift -o person    Kör: ./person W H balanced|accurate   (maskens storlek skrivs på stderr)
import Vision; import CoreVideo; import Foundation
let a = CommandLine.arguments, W = Int(a[1])!, H = Int(a[2])!
let r = VNGeneratePersonSegmentationRequest()          // samma begäran hela tiden: minns förra rutan, ger mindre flimmer
r.qualityLevel = a[3] == "accurate" ? .accurate : .balanced; r.outputPixelFormat = kCVPixelFormatType_OneComponent8
let sek = VNSequenceRequestHandler(); var forsta = true
var pb: CVPixelBuffer?
// en enda buffert som återanvänds: en ny per ruta läckte 22 GB på 12 minuter film
CVPixelBufferCreate(nil, W, H, kCVPixelFormatType_32BGRA, [kCVPixelBufferIOSurfacePropertiesKey: [:]] as CFDictionary, &pb)
while true {
  let ok: Bool = autoreleasepool {
    CVPixelBufferLockBaseAddress(pb!, []); let p = CVPixelBufferGetBaseAddress(pb!)!, s = CVPixelBufferGetBytesPerRow(pb!)
    for y in 0..<H { if fread(p + y * s, 1, W * 4, stdin) < W * 4 { return false } }
    CVPixelBufferUnlockBaseAddress(pb!, []); try! sek.perform([r], on: pb!)
    let m = r.results!.first!.pixelBuffer; CVPixelBufferLockBaseAddress(m, .readOnly)
    let w = CVPixelBufferGetWidth(m), h = CVPixelBufferGetHeight(m), q = CVPixelBufferGetBaseAddress(m)!, t = CVPixelBufferGetBytesPerRow(m)
    if forsta { fputs("\(w) \(h)\n", stderr); forsta = false }
    for y in 0..<h { fwrite(q + y * t, 1, w, stdout) }
    fflush(stdout); CVPixelBufferUnlockBaseAddress(m, .readOnly); return true }
  if !ok { break }
}
