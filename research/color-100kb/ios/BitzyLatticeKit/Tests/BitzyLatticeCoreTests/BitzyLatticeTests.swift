import XCTest
@testable import BitzyLatticeCore

final class BitzyLatticeTests: XCTestCase {
    func testReedSolomonCorrectsEightByteErrors() {
        let rs = ReedSolomon255_239()
        var msg = [UInt8](repeating: 0, count: ReedSolomon255_239.k)
        for i in 0..<msg.count { msg[i] = UInt8((i * 73 + 19) & 0xFF) }

        var cw = rs.encodeBlock(msg)
        XCTAssertEqual(cw.count, ReedSolomon255_239.n)

        // Inject 8 worst-case byte corruptions across message and parity
        let errorPositions = [0, 17, 64, 120, 199, 238, 240, 254]
        for (idx, pos) in errorPositions.enumerated() {
            cw[pos] ^= UInt8(0x5A ^ (idx * 17))
        }

        let (decoded, corrected, ok) = rs.decodeBlock(cw)
        XCTAssertTrue(ok, "RS(255,239) must recover 8 corrupted bytes")
        XCTAssertEqual(corrected, 8)
        XCTAssertEqual(decoded, msg)
    }

    func testQCLDPCDecodesNoisyZeroCodeword() {
        let ldpc = QCLDPC()
        // All-zero codeword is a valid QC-LDPC codeword (LLR > 0 => bit 0)
        var llrs = [Float](repeating: 4.5, count: QCLDPC.N)
        // Flip 60 bits (~2% raw BER) to negative LLRs
        for i in stride(from: 5, to: 3000, by: 50) {
            llrs[i] = -1.2
        }
        let (info, converged, iters) = ldpc.decodeSingleBlock(llrs[...], maxIter: 25)
        XCTAssertTrue(converged, "QC-LDPC(3072,2304) must converge at ~2% raw BER")
        XCTAssertLessThanOrEqual(iters, 15)
        XCTAssertTrue(info.allSatisfy { $0 == 0 })
    }

    func testWhitenStreamDeterministicLength() {
        let s1 = ContainerFEC.whitenStream(length: 100)
        let s2 = ContainerFEC.whitenStream(length: 100)
        XCTAssertEqual(s1.count, 100)
        XCTAssertEqual(s1, s2)
    }

    func testHomographyRoundTrip() {
        let geom = OpticalGeometry()
        let src = [
            OpticalGeometry.Point2D(x: 10, y: 20),
            OpticalGeometry.Point2D(x: 510, y: 35),
            OpticalGeometry.Point2D(x: 495, y: 540),
            OpticalGeometry.Point2D(x: 25, y: 515),
        ]
        let dst = [
            OpticalGeometry.Point2D(x: 0, y: 0),
            OpticalGeometry.Point2D(x: 1000, y: 0),
            OpticalGeometry.Point2D(x: 1000, y: 1000),
            OpticalGeometry.Point2D(x: 0, y: 1000),
        ]
        let H = geom.solveHomography(src: src, dst: dst)
        let Hinv = geom.invert3x3(H)
        // Check Hinv maps dst[2] back to src[2]
        let X = dst[2].x, Y = dst[2].y
        let w = Hinv[6] * X + Hinv[7] * Y + Hinv[8]
        let rx = (Hinv[0] * X + Hinv[1] * Y + Hinv[2]) / w
        let ry = (Hinv[3] * X + Hinv[4] * Y + Hinv[5]) / w
        XCTAssertEqual(rx, src[2].x, accuracy: 1e-4)
        XCTAssertEqual(ry, src[2].y, accuracy: 1e-4)
    }
}
