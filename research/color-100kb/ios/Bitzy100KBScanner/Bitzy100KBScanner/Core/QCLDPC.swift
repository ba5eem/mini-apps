import Foundation

/// Systematic Quasi-Cyclic LDPC (3072, 2304), rate 0.75 (6x24 base matrix, lifting Z = 128).
/// Bit-exact match to `research/color-100kb/src/fec_codec.py`.
/// Uses multi-core GCD concurrent block decoding for sub-150 ms decoding on Apple Silicon / iPhone.
public struct QCLDPC: Sendable {
    public static let Z = 128
    public static let MB = 6
    public static let NB = 24
    public static let KB = 18
    public static let N = NB * Z   // 3072
    public static let K = KB * Z   // 2304

    /// Exact 6x24 girth>=6 IEEE-802.11n-style dual-diagonal base matrix from `fec_codec.py`.
    public static let hBase: [[Int]] = [
        [7, -1, 54, -1, 54, -1, 68, -1, 29, -1, 42, -1, 2, -1, 63, -1, 57, -1, 1, 0, -1, -1, -1, -1],
        [62, -1, -1, 59, -1, 112, 98, -1, -1, 113, -1, 24, 17, -1, -1, 38, -1, 8, -1, 0, 0, -1, -1, -1],
        [119, -1, 106, -1, -1, 51, -1, 109, 115, -1, -1, 25, -1, 85, 49, -1, -1, 64, 0, -1, 0, 0, -1, -1],
        [-1, 74, -1, 65, 47, -1, 78, -1, -1, 127, -1, 35, -1, 78, 6, -1, 8, -1, -1, -1, -1, 0, 0, -1],
        [-1, 116, 93, -1, 53, -1, -1, 26, -1, 122, 59, -1, 123, -1, -1, 89, -1, 95, -1, -1, -1, -1, 0, 0],
        [-1, 5, -1, 26, -1, 78, -1, 62, 67, -1, 72, -1, -1, 126, -1, 100, 61, -1, 1, -1, -1, -1, -1, 0],
    ]

    private struct Edge: Sendable {
        let row: Int
        let col: Int
        let shift: Int
    }

    private let edges: [Edge]
    private let rowEdges: [[Int]]
    private let colEdges: [[Int]]

    public init() {
        var eList: [Edge] = []
        var rEdges = [[Int]](repeating: [], count: Self.MB)
        var cEdges = [[Int]](repeating: [], count: Self.NB)
        for r in 0..<Self.MB {
            for c in 0..<Self.NB {
                let s = Self.hBase[r][c]
                if s >= 0 {
                    let idx = eList.count
                    eList.append(Edge(row: r, col: c, shift: s))
                    rEdges[r].append(idx)
                    cEdges[c].append(idx)
                }
            }
        }
        self.edges = eList
        self.rowEdges = rEdges
        self.colEdges = cEdges
    }

    /// Check zero syndrome H * c^T == 0 for a single 3072-bit hard decision codeword.
    private func checkSyndrome(_ hard: [UInt8]) -> Bool {
        let Z = Self.Z
        for r in 0..<Self.MB {
            var acc = [UInt8](repeating: 0, count: Z)
            for eIdx in rowEdges[r] {
                let e = edges[eIdx]
                let base = e.col * Z
                let s = e.shift
                for k in 0..<Z {
                    acc[k] ^= hard[base + ((k + s) & 127)]
                }
            }
            for k in 0..<Z where acc[k] != 0 {
                return false
            }
        }
        return true
    }

    /// Decode a single 3072-LLR block using Normalized Min-Sum (alpha = 0.75, early-stop on zero syndrome).
    public func decodeSingleBlock(
        _ chLLR: ArraySlice<Float>,
        maxIter: Int = 25,
        alpha: Float = 0.75
    ) -> (infoBits: [UInt8], converged: Bool, iters: Int) {
        let Z = Self.Z
        let E = edges.count
        let Lch = Array(chLLR)
        var Lpost = Lch
        var c2v = [Float](repeating: 0, count: E * Z)
        var hard = [UInt8](repeating: 0, count: Self.N)

        for i in 0..<Self.N { hard[i] = Lpost[i] < 0 ? 1 : 0 }
        if checkSyndrome(hard) {
            return (Array(hard[0..<Self.K]), true, 0)
        }

        var v2cRow = [Float](repeating: 0, count: 16 * Z) // max row degree <= 12
        var itersUsed = 0

        for iter in 1...maxIter {
            itersUsed = iter
            // Check-node update per macro-row
            for r in 0..<Self.MB {
                let rList = rowEdges[r]
                let deg = rList.count
                for (ki, eIdx) in rList.enumerated() {
                    let e = edges[eIdx]
                    let colBase = e.col * Z
                    let eBase = eIdx * Z
                    let s = e.shift
                    let rowBase = ki * Z
                    for k in 0..<Z {
                        let idx = (k + s) & 127
                        v2cRow[rowBase + k] = Lpost[colBase + idx] - c2v[eBase + idx]
                    }
                }
                // Min1 / Min2 and parity product across the deg edges for each z in 0..<Z
                for k in 0..<Z {
                    var min1: Float = 1e9
                    var min2: Float = 1e9
                    var argmin = 0
                    var negParity = 0
                    for ki in 0..<deg {
                        let v = v2cRow[ki * Z + k]
                        if v < 0 { negParity ^= 1 }
                        let av = abs(v)
                        if av < min1 {
                            min2 = min1
                            min1 = av
                            argmin = ki
                        } else if av < min2 {
                            min2 = av
                        }
                    }
                    let sMin1 = alpha * min1
                    let sMin2 = alpha * min2
                    for (ki, eIdx) in rList.enumerated() {
                        let e = edges[eIdx]
                        let v = v2cRow[ki * Z + k]
                        let outNeg = negParity ^ (v < 0 ? 1 : 0)
                        let mag = (ki == argmin) ? sMin2 : sMin1
                        let outVal = outNeg == 1 ? -mag : mag
                        let dstIdx = (k + e.shift) & 127
                        c2v[eIdx * Z + dstIdx] = outVal
                    }
                }
            }

            // Variable-node posterior update
            for c in 0..<Self.NB {
                let colBase = c * Z
                let cList = colEdges[c]
                for k in 0..<Z {
                    var sum = Lch[colBase + k]
                    for eIdx in cList {
                        sum += c2v[eIdx * Z + k]
                    }
                    Lpost[colBase + k] = sum
                    hard[colBase + k] = sum < 0 ? 1 : 0
                }
            }

            if checkSyndrome(hard) {
                return (Array(hard[0..<Self.K]), true, iter)
            }
        }
        return (Array(hard[0..<Self.K]), false, itersUsed)
    }

    /// Decode a batch of B LDPC blocks in parallel across all available CPU cores.
    public func decodeBatch(
        _ flatLLRs: [Float],
        numBlocks: Int,
        maxIter: Int = 25,
        alpha: Float = 0.75
    ) -> (infoBits: [UInt8], blocksConverged: Int, maxItersUsed: Int) {
        var results = [[UInt8]](repeating: [], count: numBlocks)
        var convFlags = [Int](repeating: 0, count: numBlocks)
        var iterCounts = [Int](repeating: 0, count: numBlocks)

        DispatchQueue.concurrentPerform(iterations: numBlocks) { b in
            let start = b * Self.N
            let slice = flatLLRs[start..<(start + Self.N)]
            let (bits, ok, it) = decodeSingleBlock(slice, maxIter: maxIter, alpha: alpha)
            results[b] = bits
            convFlags[b] = ok ? 1 : 0
            iterCounts[b] = it
        }

        var flatInfo = [UInt8]()
        flatInfo.reserveCapacity(numBlocks * Self.K)
        for b in 0..<numBlocks { flatInfo.append(contentsOf: results[b]) }
        let converged = convFlags.reduce(0, +)
        let maxIt = iterCounts.max() ?? 0
        return (flatInfo, converged, maxIt)
    }
}
