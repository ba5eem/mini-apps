import Foundation

/// Pure-Swift Reed-Solomon RS(255, 239) codec over GF(256) matching Python `reedsolo.RSCodec(16)`:
/// primitive polynomial 0x11d (x^8 + x^4 + x^3 + x^2 + 1), generator = 2, fcr = 0, nsym = 16.
/// Corrects up to t = 8 byte errors per 255-byte codeword.
public struct ReedSolomon255_239: Sendable {
    public static let n = 255
    public static let k = 239
    public static let nsym = 16

    private let expTable: [UInt8]
    private let logTable: [Int]
    private let generatorPoly: [UInt8]

    public init() {
        var exp = [UInt8](repeating: 0, count: 512)
        var log = [Int](repeating: 0, count: 256)
        var x = 1
        for i in 0..<255 {
            exp[i] = UInt8(x)
            log[x] = i
            x <<= 1
            if (x & 0x100) != 0 {
                x ^= 0x11D
            }
        }
        for i in 255..<512 {
            exp[i] = exp[i - 255]
        }
        self.expTable = exp
        self.logTable = log

        // Build generator polynomial prod_{i=0..nsym-1} (x - alpha^i)
        var g: [UInt8] = [1]
        for i in 0..<Self.nsym {
            let factor: [UInt8] = [1, exp[i]]
            var prod = [UInt8](repeating: 0, count: g.count + 1)
            for a in 0..<g.count {
                let ga = g[a]
                if ga == 0 { continue }
                for b in 0..<2 {
                    let fb = factor[b]
                    if fb == 0 { continue }
                    prod[a + b] ^= exp[log[Int(ga)] + log[Int(fb)]]
                }
            }
            g = prod
        }
        self.generatorPoly = g
    }

    @inline(__always)
    private func gfMul(_ a: UInt8, _ b: UInt8) -> UInt8 {
        if a == 0 || b == 0 { return 0 }
        return expTable[logTable[Int(a)] + logTable[Int(b)]]
    }

    @inline(__always)
    private func gfDiv(_ a: UInt8, _ b: UInt8) -> UInt8 {
        if a == 0 { return 0 }
        precondition(b != 0, "GF(256) division by zero")
        return expTable[(logTable[Int(a)] + 255 - logTable[Int(b)]) % 255]
    }

    @inline(__always)
    private func gfPow(_ a: UInt8, _ power: Int) -> UInt8 {
        if power == 0 { return 1 }
        if a == 0 { return 0 }
        var p = (logTable[Int(a)] * power) % 255
        if p < 0 { p += 255 }
        return expTable[p]
    }

    @inline(__always)
    private func gfPolyEval(_ poly: [UInt8], _ x: UInt8) -> UInt8 {
        var y = poly[0]
        for i in 1..<poly.count {
            y = gfMul(y, x) ^ poly[i]
        }
        return y
    }

    private func gfPolyAdd(_ p: [UInt8], _ q: [UInt8]) -> [UInt8] {
        let len = max(p.count, q.count)
        var r = [UInt8](repeating: 0, count: len)
        for i in 0..<p.count { r[i + len - p.count] = p[i] }
        for i in 0..<q.count { r[i + len - q.count] ^= q[i] }
        return r
    }

    private func gfPolyScale(_ p: [UInt8], _ x: UInt8) -> [UInt8] {
        p.map { gfMul($0, x) }
    }

    private func gfPolyMul(_ p: [UInt8], _ q: [UInt8]) -> [UInt8] {
        var r = [UInt8](repeating: 0, count: p.count + q.count - 1)
        for j in 0..<q.count {
            let qj = q[j]
            if qj == 0 { continue }
            for i in 0..<p.count {
                if p[i] != 0 {
                    r[i + j] ^= gfMul(p[i], qj)
                }
            }
        }
        return r
    }

    /// Systematic RS(255, 239) encode of a 239-byte message -> 255-byte codeword.
    public func encodeBlock(_ msg: [UInt8]) -> [UInt8] {
        precondition(msg.count == Self.k)
        var out = msg + [UInt8](repeating: 0, count: Self.nsym)
        for i in 0..<Self.k {
            let coef = out[i]
            if coef != 0 {
                for j in 1..<generatorPoly.count {
                    out[i + j] ^= gfMul(generatorPoly[j], coef)
                }
            }
        }
        for i in 0..<Self.k { out[i] = msg[i] }
        return out
    }

    /// Decode a 255-byte codeword. Returns (239-byte message, bytesCorrected, success).
    public func decodeBlock(_ cw: [UInt8]) -> (message: [UInt8], corrected: Int, ok: Bool) {
        precondition(cw.count == Self.n)
        // 1. Compute syndromes S_i = cw(alpha^i), i = 0..nsym-1
        var synd = [UInt8](repeating: 0, count: Self.nsym)
        var hasError = false
        for i in 0..<Self.nsym {
            let s = gfPolyEval(cw, expTable[i])
            synd[i] = s
            if s != 0 { hasError = true }
        }
        if !hasError {
            return (Array(cw[0..<Self.k]), 0, true)
        }

        // 2. Berlekamp-Massey for error locator polynomial
        var errLoc: [UInt8] = [1]
        var oldLoc: [UInt8] = [1]
        for i in 0..<Self.nsym {
            var delta = synd[i]
            for j in 1..<errLoc.count {
                delta ^= gfMul(errLoc[errLoc.count - 1 - j], synd[i - j])
            }
            oldLoc.append(0)
            if delta != 0 {
                if oldLoc.count > errLoc.count {
                    let newLoc = gfPolyScale(oldLoc, delta)
                    oldLoc = gfPolyScale(errLoc, gfDiv(1, delta))
                    errLoc = newLoc
                }
                errLoc = gfPolyAdd(errLoc, gfPolyScale(oldLoc, delta))
            }
        }
        while errLoc.count > 1 && errLoc[0] == 0 { errLoc.removeFirst() }
        let numErrors = errLoc.count - 1
        if numErrors == 0 || numErrors > Self.nsym / 2 {
            return (Array(cw[0..<Self.k]), 0, false)
        }

        // 3. Chien search for error positions
        var errPos: [Int] = []
        for i in 0..<Self.n {
            if gfPolyEval(errLoc, expTable[i]) == 0 {
                errPos.append(Self.n - 1 - i)
            }
        }
        if errPos.count != numErrors {
            return (Array(cw[0..<Self.k]), 0, false)
        }

        // 4. Forney algorithm for error magnitudes
        // Evaluator polynomial Omega(x) = (S(x) * errLoc(x)) mod x^nsym
        let sRev = Array(synd.reversed())
        var omega = gfPolyMul(sRev, errLoc)
        if omega.count > Self.nsym {
            omega = Array(omega[(omega.count - Self.nsym)...])
        }

        var corrected = cw
        for pos in errPos {
            let xInv = expTable[Self.n - 1 - pos] // alpha^(-(n-1-pos))? Wait: root was alpha^i with pos = n-1-i => X = alpha^(n-1-pos), X^-1 = alpha^(255-(n-1-pos))
            let X = expTable[(Self.n - 1 - pos) % 255]
            let Xinv = gfDiv(1, X)
            // Formal derivative of errLoc evaluated at Xinv
            var denom: UInt8 = 1
            for otherPos in errPos where otherPos != pos {
                let Xj = expTable[(Self.n - 1 - otherPos) % 255]
                denom = gfMul(denom, 1 ^ gfMul(Xinv, Xj))
            }
            if denom == 0 {
                return (Array(cw[0..<Self.k]), 0, false)
            }
            // Note: fcr = 0 => magnitude = X * Omega(Xinv) / errLoc'(Xinv)
            let num = gfMul(X, gfPolyEval(omega, Xinv))
            let mag = gfDiv(num, denom)
            corrected[pos] ^= mag
            _ = xInv
        }

        // 5. Verify all syndromes are zero after correction
        for i in 0..<Self.nsym {
            if gfPolyEval(corrected, expTable[i]) != 0 {
                return (Array(cw[0..<Self.k]), 0, false)
            }
        }
        return (Array(corrected[0..<Self.k]), errPos.count, true)
    }

    /// De-interleave column-major RS blocks and decode back to `expectedLen` bytes.
    public func decodeInterleaved(_ interleaved: [UInt8], expectedLen: Int) -> (bytes: [UInt8], blocksTotal: Int, blocksOK: Int, bytesCorrected: Int) {
        let nBlocks = (expectedLen + Self.k - 1) / Self.k
        var out = [UInt8](repeating: 0, count: nBlocks * Self.k)
        var okCount = 0
        var correctedCount = 0
        var cw = [UInt8](repeating: 0, count: Self.n)

        for i in 0..<nBlocks {
            for col in 0..<Self.n {
                let idx = col * nBlocks + i
                cw[col] = idx < interleaved.count ? interleaved[idx] : 0
            }
            let (msg, corr, ok) = decodeBlock(cw)
            let base = i * Self.k
            for b in 0..<Self.k { out[base + b] = msg[b] }
            if ok {
                okCount += 1
                correctedCount += corr
            }
        }
        return (Array(out[0..<expectedLen]), nBlocks, okCount, correctedCount)
    }
}
