import Accelerate
import Foundation

/// Pure-Swift Corner Bullseye Detector & 2-Pass 4x4 Interior Pilot Mesh Tracker (zero OpenCV!).
/// Matches `_detect_corners` and `_refine_mesh_4x4` in `bitzy_lattice.py`.
public struct FinderAndMesh: Sendable {
    public struct MeshStats: Sendable {
        public let pilotsLocked: Int
        public let pilotsTotal: Int
    }

    public init() {}

    // MARK: - 1. Corner Bullseye Detection (1:1:2:1:1 B-W-B-W-B Cross-Ratio)

    /// Detect the 4 corner 14x14 bullseyes (2:2:4:2:2 = 1:1:2:1:1 ratio) on an 8-bit grayscale frame
    /// and return oriented [TL, TR, BR, BL] centers in full-resolution pixel coordinates.
    public func detectCorners(
        gray: [UInt8],
        width: Int,
        height: Int,
        gridN: Int
    ) -> [OpticalGeometry.Point2D]? {
        // Downsample to ~800px short side for rapid O(1)-window adaptive threshold scan
        let scale = max(1, min(width, height) / 800)
        let sw = width / scale
        let sh = height / scale
        var small = [UInt8](repeating: 0, count: sw * sh)
        for y in 0..<sh {
            let sy = y * scale
            for x in 0..<sw {
                small[y * sw + x] = gray[sy * width + x * scale]
            }
        }

        // Integral image for fast adaptive mean thresholding (window ~ min(sw,sh)/18)
        var integral = [Int32](repeating: 0, count: (sw + 1) * (sh + 1))
        for y in 0..<sh {
            var rowSum: Int32 = 0
            let srcRow = y * sw
            let dstRow = (y + 1) * (sw + 1)
            let prevRow = y * (sw + 1)
            for x in 0..<sw {
                rowSum += Int32(small[srcRow + x])
                integral[dstRow + x + 1] = integral[prevRow + x + 1] + rowSum
            }
        }

        let rad = max(12, min(sw, sh) / 36)
        var bw = [UInt8](repeating: 0, count: sw * sh) // 1 = dark, 0 = light
        for y in 0..<sh {
            let y0 = max(0, y - rad), y1 = min(sh, y + rad + 1)
            let r0 = y0 * (sw + 1), r1 = y1 * (sw + 1)
            let dst = y * sw
            for x in 0..<sw {
                let x0 = max(0, x - rad), x1 = min(sw, x + rad + 1)
                let area = Int32((y1 - y0) * (x1 - x0))
                let sum = integral[r1 + x1] - integral[r1 + x0] - integral[r0 + x1] + integral[r0 + x0]
                let mean = sum / max(1, area)
                bw[dst + x] = Int32(small[dst + x]) < (mean - 6) ? 1 : 0
            }
        }

        // Helper: check 5-run B:W:B:W:B ratio against 1:1:2:1:1
        @inline(__always)
        func matchesRatio(_ r0: Int, _ r1: Int, _ r2: Int, _ r3: Int, _ r4: Int) -> Bool {
            let total = r0 + r1 + r2 + r3 + r4
            if total < 10 || total > min(sw, sh) / 3 { return false }
            let u = Float(total) / 6.0
            let tol = u * 0.55
            return abs(Float(r0) - u) < tol &&
                   abs(Float(r1) - u) < tol &&
                   abs(Float(r2) - 2.0 * u) < (2.0 * tol) &&
                   abs(Float(r3) - u) < tol &&
                   abs(Float(r4) - u) < tol
        }

        // Cross-check vertical 1:1:2:1:1 through candidate (cx, cy)
        func verifyVertical(cx: Int, cy: Int, estSpan: Float) -> (Float, Float)? {
            if cx < 0 || cx >= sw || cy < 0 || cy >= sh || bw[cy * sw + cx] != 1 { return nil }
            var up = cy
            while up >= 0 && bw[up * sw + cx] == 1 { up -= 1 }
            var dn = cy
            while dn < sh && bw[dn * sw + cx] == 1 { dn += 1 }
            let r2 = dn - up - 1
            if r2 < 2 { return nil }

            var u1 = up
            while u1 >= 0 && bw[u1 * sw + cx] == 0 { u1 -= 1 }
            let r1 = up - u1
            var u0 = u1
            while u0 >= 0 && bw[u0 * sw + cx] == 1 { u0 -= 1 }
            let r0 = u1 - u0

            var d3 = dn
            while d3 < sh && bw[d3 * sw + cx] == 0 { d3 += 1 }
            let r3 = d3 - dn
            var d4 = d3
            while d4 < sh && bw[d4 * sw + cx] == 1 { d4 += 1 }
            let r4 = d4 - d3

            guard matchesRatio(r0, r1, r2, r3, r4) else { return nil }
            let vSpan = Float(r0 + r1 + r2 + r3 + r4)
            if abs(vSpan - estSpan) > 0.45 * max(vSpan, estSpan) { return nil }
            let centerY = Float(up + dn) * 0.5
            return (centerY, vSpan)
        }

        struct Cluster {
            var sumX: Double
            var sumY: Double
            var sumSpan: Double
            var count: Int
            var cx: Double { sumX / Double(count) }
            var cy: Double { sumY / Double(count) }
            var span: Double { sumSpan / Double(count) }
        }

        var clusters: [Cluster] = []
        let rowStep = max(1, sh / 360)
        for y in stride(from: 2, to: sh - 2, by: rowStep) {
            let rowOff = y * sw
            var runs = [Int](repeating: 0, count: 5)
            var state = 0 // 0:B, 1:W, 2:B, 3:W, 4:B
            for x in 0..<sw {
                let isDark = bw[rowOff + x] == 1
                if (state % 2 == 0) == isDark {
                    runs[state] += 1
                } else {
                    if state == 4 {
                        if matchesRatio(runs[0], runs[1], runs[2], runs[3], runs[4]) {
                            let span = Float(runs[0] + runs[1] + runs[2] + runs[3] + runs[4])
                            let cx = x - runs[4] - runs[3] - runs[2] / 2
                            if let (vy, vSpan) = verifyVertical(cx: cx, cy: y, estSpan: span) {
                                let avgSpan = Double(0.5 * (span + vSpan))
                                var merged = false
                                for i in 0..<clusters.count {
                                    let dist = hypot(Double(cx) - clusters[i].cx, Double(vy) - clusters[i].cy)
                                    if dist < max(10.0, clusters[i].span * 0.7) {
                                        clusters[i].sumX += Double(cx)
                                        clusters[i].sumY += Double(vy)
                                        clusters[i].sumSpan += avgSpan
                                        clusters[i].count += 1
                                        merged = true
                                        break
                                    }
                                }
                                if !merged {
                                    clusters.append(Cluster(sumX: Double(cx), sumY: Double(vy), sumSpan: avgSpan, count: 1))
                                }
                            }
                        }
                        // Shift runs left by 2 (B2->B0, W3->W1, B4->B2)
                        runs[0] = runs[2]; runs[1] = runs[3]; runs[2] = runs[4]
                        runs[3] = 1; runs[4] = 0
                        state = 3
                    } else {
                        state += 1
                        runs[state] = 1
                    }
                }
            }
        }

        clusters.sort { $0.count > $1.count }
        guard clusters.count >= 4 else { return nil }
        let top = Array(clusters.prefix(min(10, clusters.count)))

        // Choose the 4-corner quadrilateral with largest area and consistent finder spans
        var bestQuad: [Cluster]? = nil
        var bestArea: Double = -1
        for a in 0..<top.count {
            for b in (a + 1)..<top.count {
                for c in (b + 1)..<top.count {
                    for d in (c + 1)..<top.count {
                        let q = [top[a], top[b], top[c], top[d]]
                        let spans = q.map(\.span)
                        guard let mn = spans.min(), let mx = spans.max(), mx / max(1.0, mn) < 2.2 else { continue }
                        let meanX = q.map(\.cx).reduce(0, +) * 0.25
                        let meanY = q.map(\.cy).reduce(0, +) * 0.25
                        let ordered = q.sorted { atan2($0.cy - meanY, $0.cx - meanX) < atan2($1.cy - meanY, $1.cx - meanX) }
                        // Shoelace area
                        var area = 0.0
                        for i in 0..<4 {
                            let j = (i + 1) % 4
                            area += ordered[i].cx * ordered[j].cy - ordered[j].cx * ordered[i].cy
                        }
                        area = abs(area) * 0.5
                        if area > bestArea {
                            bestArea = area
                            bestQuad = ordered
                        }
                    }
                }
            }
        }
        guard let quad = bestQuad else { return nil }

        // Map back to full-resolution pixel coordinates
        let pts = quad.map { OpticalGeometry.Point2D(x: $0.cx * Double(scale), y: $0.cy * Double(scale)) }

        // Orient [TL, TR, BR, BL] using the 6x6 white orientation beacon at canonical (19, 7)
        let geom = OpticalGeometry()
        let cOff = Double(LatticeProfile.finderSize) * 0.5
        let N = Double(gridN)
        let canonCorners = [
            OpticalGeometry.Point2D(x: cOff, y: cOff),
            OpticalGeometry.Point2D(x: N - cOff, y: cOff),
            OpticalGeometry.Point2D(x: N - cOff, y: N - cOff),
            OpticalGeometry.Point2D(x: cOff, y: N - cOff),
        ]
        let Hinv = geom.solveHomography(src: canonCorners, dst: pts)
        let beaconCanon = [
            OpticalGeometry.Point2D(x: 19.0, y: 7.0),
            OpticalGeometry.Point2D(x: N - 7.0, y: 19.0),
            OpticalGeometry.Point2D(x: N - 19.0, y: N - 7.0),
            OpticalGeometry.Point2D(x: 7.0, y: N - 19.0),
        ]
        var bestBeaconIdx = 0
        var bestBeaconMean: Double = -1
        for (i, bp) in beaconCanon.enumerated() {
            let w = Hinv[6] * bp.x + Hinv[7] * bp.y + Hinv[8]
            let bx = Int(round((Hinv[0] * bp.x + Hinv[1] * bp.y + Hinv[2]) / w))
            let by = Int(round((Hinv[3] * bp.x + Hinv[4] * bp.y + Hinv[5]) / w))
            var sum = 0.0, cnt = 0
            for dy in -4...4 {
                let yy = by + dy
                if yy < 0 || yy >= height { continue }
                for dx in -4...4 {
                    let xx = bx + dx
                    if xx < 0 || xx >= width { continue }
                    sum += Double(gray[yy * width + xx])
                    cnt += 1
                }
            }
            let mean = cnt > 0 ? sum / Double(cnt) : 0
            if mean > bestBeaconMean {
                bestBeaconMean = mean
                bestBeaconIdx = i
            }
        }
        return (0..<4).map { pts[($0 + bestBeaconIdx) % 4] }
    }

    // MARK: - 2. Canonical Grayscale Warp + 2-Pass 4x4 Pilot Mesh Refinement

    /// Warp grayscale image into canonical (N + 2*pad)*S space via H_inv for pilot template matching.
    public func warpCanonicalGray(
        gray: [UInt8],
        width: Int,
        height: Int,
        Hinv: [Double],
        gridN: Int
    ) -> (canon: [Float], size: Int) {
        let S = LatticeProfile.canonScale
        let pad = LatticeProfile.canonPad
        let size = (gridN + 2 * pad) * S
        var out = [Float](repeating: 0, count: size * size)
        DispatchQueue.concurrentPerform(iterations: size) { y in
            let dy = Double(y)
            let rowOff = y * size
            for x in 0..<size {
                let dx = Double(x)
                let w = Hinv[6] * dx + Hinv[7] * dy + Hinv[8]
                let u = Float((Hinv[0] * dx + Hinv[1] * dy + Hinv[2]) / w)
                let v = Float((Hinv[3] * dx + Hinv[4] * dy + Hinv[5]) / w)
                let cx = min(max(u, 0), Float(width - 1))
                let cy = min(max(v, 0), Float(height - 1))
                let x0 = Int(cx), y0 = Int(cy)
                let x1 = min(x0 + 1, width - 1), y1 = min(y0 + 1, height - 1)
                let fx = cx - Float(x0), fy = cy - Float(y0)
                let v00 = Float(gray[y0 * width + x0])
                let v01 = Float(gray[y0 * width + x1])
                let v10 = Float(gray[y1 * width + x0])
                let v11 = Float(gray[y1 * width + x1])
                out[rowOff + x] = (1 - fy) * ((1 - fx) * v00 + fx * v01) + fy * ((1 - fx) * v10 + fx * v11)
            }
        }
        return (out, size)
    }

    /// 10-term 2D cubic radial distortion polynomial basis.
    @inline(__always)
    private func poly3Row(_ x: Double, _ y: Double) -> [Double] {
        [1, x, y, x * x, x * y, y * y, x * x * x, x * x * y, x * y * y, y * y * y]
    }

    /// Robust Huber-IRLS fit of 10-term 2D cubic polynomial via LAPACK `dposv_`.
    private func fitRobustPoly3(xs: [Double], ys: [Double], vals: [Double]) -> [Double] {
        let M = xs.count
        var weights = [Double](repeating: 1.0, count: M)
        var coef = [Double](repeating: 0.0, count: 10)
        for _ in 0..<5 {
            var ata = [Double](repeating: 0, count: 100)
            var atb = [Double](repeating: 0, count: 10)
            for k in 0..<M {
                let row = poly3Row(xs[k], ys[k])
                let w = weights[k]
                let wk = w * w
                for i in 0..<10 {
                    atb[i] += wk * row[i] * vals[k]
                    for j in i..<10 {
                        ata[j * 10 + i] += wk * row[i] * row[j]
                    }
                }
            }
            for i in 0..<10 {
                ata[i * 10 + i] += 1e-6
                for j in (i + 1)..<10 { ata[i * 10 + j] = ata[j * 10 + i] }
            }
            var uplo: Int8 = Int8(UnicodeScalar("U").value)
            var n = __CLPK_integer(10), nrhs = __CLPK_integer(1)
            var lda = __CLPK_integer(10), ldb = __CLPK_integer(10), info: __CLPK_integer = 0
            dposv_(&uplo, &n, &nrhs, &ata, &lda, &atb, &ldb, &info)
            coef = atb

            var resid = [Double](repeating: 0, count: M)
            for k in 0..<M {
                let row = poly3Row(xs[k], ys[k])
                var pred = 0.0
                for i in 0..<10 { pred += row[i] * coef[i] }
                resid[k] = abs(pred - vals[k])
            }
            let sorted = resid.sorted()
            let mad = max(0.05, sorted[M / 2])
            for k in 0..<M {
                weights[k] = 1.0 / max(1.0, resid[k] / (2.0 * mad))
            }
        }
        return coef
    }

    /// 2-Pass 4x4 interior pilot NCC matcher + cubic radial polynomial + local residual mesh.
    public func refinePilotMesh(
        canonGray: [Float],
        canonSize: Int,
        profile: LatticeProfile
    ) -> (dxFull: [Float], dyFull: [Float], stats: MeshStats) {
        let N = profile.gridN
        let S = LatticeProfile.canonScale
        let padPx = LatticeProfile.canonPad * S
        let tw = 4 * S
        let halfT = tw / 2

        // Zero-mean 4x4 (2x2 White inside 4x4 Black) template
        var tmpl = [Float](repeating: -0.25, count: tw * tw)
        for y in S..<(3 * S) {
            for x in S..<(3 * S) {
                tmpl[y * tw + x] = 0.75
            }
        }
        var tmplNormSq: Float = 0
        for v in tmpl { tmplNormSq += v * v }
        let tmplNorm = sqrtf(tmplNormSq)

        let pCoords = Array(stride(from: LatticeProfile.pilotStride, through: N - LatticeProfile.pilotStride, by: LatticeProfile.pilotStride))
        let gn = pCoords.count
        let pilots = profile.pilotCenters()
        var pilotSet = Set<Int>()
        for (r, c) in pilots { pilotSet.insert(r * N + c) }

        func matchPass(searchR: Int, initDX: [Float]?, initDY: [Float]?, minCorr: Float) -> ([Float], [Float], [Bool]) {
            var dxG = [Float](repeating: 0, count: gn * gn)
            var dyG = [Float](repeating: 0, count: gn * gn)
            var okG = [Bool](repeating: false, count: gn * gn)

            DispatchQueue.concurrentPerform(iterations: gn) { gi in
                let pr = pCoords[gi]
                for gj in 0..<gn {
                    let pc = pCoords[gj]
                    if !pilotSet.contains(pr * N + pc) { continue }
                    let gIdx = gi * gn + gj
                    let ox0 = initDX?[gIdx] ?? 0
                    let oy0 = initDY?[gIdx] ?? 0
                    let ix = Int(round((Float(pc) + ox0) * Float(S) + Float(padPx)))
                    let iy = Int(round((Float(pr) + oy0) * Float(S) + Float(padPx)))
                    let x0 = ix - halfT - searchR
                    let y0 = iy - halfT - searchR
                    let span = 2 * searchR + 1
                    if x0 < 0 || y0 < 0 || x0 + tw + 2 * searchR >= canonSize || y0 + tw + 2 * searchR >= canonSize {
                        continue
                    }

                    var scores = [Float](repeating: -1, count: span * span)
                    var bestVal: Float = -1
                    var bestX = searchR, bestY = searchR
                    let invArea = 1.0 / Float(tw * tw)

                    for dy in 0..<span {
                        for dx in 0..<span {
                            let rx = x0 + dx, ry = y0 + dy
                            var sum: Float = 0
                            for ty in 0..<tw {
                                let rowBase = (ry + ty) * canonSize + rx
                                for tx in 0..<tw { sum += canonGray[rowBase + tx] }
                            }
                            let mean = sum * invArea
                            var dot: Float = 0, varSq: Float = 0
                            for ty in 0..<tw {
                                let rowBase = (ry + ty) * canonSize + rx
                                let tBase = ty * tw
                                for tx in 0..<tw {
                                    let diff = canonGray[rowBase + tx] - mean
                                    dot += diff * tmpl[tBase + tx]
                                    varSq += diff * diff
                                }
                            }
                            let denom = sqrtf(varSq) * tmplNorm
                            let corr = denom > 1e-5 ? (dot / denom) : -1
                            scores[dy * span + dx] = corr
                            if corr > bestVal {
                                bestVal = corr
                                bestX = dx; bestY = dy
                            }
                        }
                    }

                    if bestVal < minCorr { continue }
                    var subX = Float(bestX), subY = Float(bestY)
                    if bestX > 0 && bestX < span - 1 {
                        let v0 = scores[bestY * span + bestX - 1], v1 = scores[bestY * span + bestX], v2 = scores[bestY * span + bestX + 1]
                        let d = v0 - 2 * v1 + v2
                        if abs(d) > 1e-6 { subX += 0.5 * (v0 - v2) / d }
                    }
                    if bestY > 0 && bestY < span - 1 {
                        let v0 = scores[(bestY - 1) * span + bestX], v1 = scores[bestY * span + bestX], v2 = scores[(bestY + 1) * span + bestX]
                        let d = v0 - 2 * v1 + v2
                        if abs(d) > 1e-6 { subY += 0.5 * (v0 - v2) / d }
                    }
                    let foundCX = Float(x0) + subX + Float(halfT)
                    let foundCY = Float(y0) + subY + Float(halfT)
                    dxG[gIdx] = (foundCX - Float(padPx)) / Float(S) - Float(pc)
                    dyG[gIdx] = (foundCY - Float(padPx)) / Float(S) - Float(pr)
                    okG[gIdx] = true
                }
            }
            return (dxG, dyG, okG)
        }

        // Pass 1: wide search
        let (dx1, dy1, ok1) = matchPass(searchR: Int(round(4.5 * Double(S))), initDX: nil, initDY: nil, minCorr: 0.45)
        let validCount1 = ok1.filter { $0 }.count
        if validCount1 < 15 {
            return ([Float](repeating: 0, count: N * N), [Float](repeating: 0, count: N * N), MeshStats(pilotsLocked: validCount1, pilotsTotal: pilots.count))
        }

        func evalPolyOnGrid(_ cx: [Double], _ cy: [Double]) -> ([Float], [Float]) {
            var px = [Float](repeating: 0, count: gn * gn)
            var py = [Float](repeating: 0, count: gn * gn)
            for gi in 0..<gn {
                let yn = (Double(pCoords[gi]) / (Double(N) * 0.5)) - 1.0
                for gj in 0..<gn {
                    let xn = (Double(pCoords[gj]) / (Double(N) * 0.5)) - 1.0
                    let row = poly3Row(xn, yn)
                    var vx = 0.0, vy = 0.0
                    for k in 0..<10 { vx += row[k] * cx[k]; vy += row[k] * cy[k] }
                    px[gi * gn + gj] = Float(vx)
                    py[gi * gn + gj] = Float(vy)
                }
            }
            return (px, py)
        }

        var xs1: [Double] = [], ys1: [Double] = [], vx1: [Double] = [], vy1: [Double] = []
        for gi in 0..<gn {
            for gj in 0..<gn where ok1[gi * gn + gj] {
                xs1.append((Double(pCoords[gj]) / (Double(N) * 0.5)) - 1.0)
                ys1.append((Double(pCoords[gi]) / (Double(N) * 0.5)) - 1.0)
                vx1.append(Double(dx1[gi * gn + gj]))
                vy1.append(Double(dy1[gi * gn + gj]))
            }
        }
        var cxPoly = fitRobustPoly3(xs: xs1, ys: ys1, vals: vx1)
        var cyPoly = fitRobustPoly3(xs: xs1, ys: ys1, vals: vy1)
        var (dxPred, dyPred) = evalPolyOnGrid(cxPoly, cyPoly)

        // Pass 2: tight search guided by Pass-1 radial distortion polynomial
        let (dx2, dy2, ok2) = matchPass(searchR: Int(round(1.25 * Double(S))), initDX: dxPred, initDY: dyPred, minCorr: 0.35)
        let validCount2 = ok2.filter { $0 }.count
        if validCount2 >= 15 {
            var xs2: [Double] = [], ys2: [Double] = [], vx2: [Double] = [], vy2: [Double] = []
            for gi in 0..<gn {
                for gj in 0..<gn where ok2[gi * gn + gj] {
                    xs2.append((Double(pCoords[gj]) / (Double(N) * 0.5)) - 1.0)
                    ys2.append((Double(pCoords[gi]) / (Double(N) * 0.5)) - 1.0)
                    vx2.append(Double(dx2[gi * gn + gj]))
                    vy2.append(Double(dy2[gi * gn + gj]))
                }
            }
            cxPoly = fitRobustPoly3(xs: xs2, ys: ys2, vals: vx2)
            cyPoly = fitRobustPoly3(xs: xs2, ys: ys2, vals: vy2)
            (dxPred, dyPred) = evalPolyOnGrid(cxPoly, cyPoly)
        }

        // Local residual mesh
        var resX = [Float](repeating: 0, count: gn * gn)
        var resY = [Float](repeating: 0, count: gn * gn)
        for i in 0..<(gn * gn) where ok2[i] {
            let rx = dx2[i] - dxPred[i], ry = dy2[i] - dyPred[i]
            if abs(rx) < 0.45 { resX[i] = rx }
            if abs(ry) < 0.45 { resY[i] = ry }
        }

        // Evaluate full N x N displacement field (poly3 + bilinearly interpolated local residual)
        var dxFull = [Float](repeating: 0, count: N * N)
        var dyFull = [Float](repeating: 0, count: N * N)
        let strideF = Float(LatticeProfile.pilotStride)
        let maxG = Float(gn - 1)

        DispatchQueue.concurrentPerform(iterations: N) { r in
            let yn = (Double(r) / (Double(N) * 0.5)) - 1.0
            let gy = min(max((Float(r) - strideF) / strideF, 0), maxG)
            let gy0 = Int(gy), gy1 = min(gy0 + 1, gn - 1), fy = gy - Float(gy0)
            for c in 0..<N {
                let xn = (Double(c) / (Double(N) * 0.5)) - 1.0
                let row = poly3Row(xn, yn)
                var vx = 0.0, vy = 0.0
                for k in 0..<10 { vx += row[k] * cxPoly[k]; vy += row[k] * cyPoly[k] }

                let gx = min(max((Float(c) - strideF) / strideF, 0), maxG)
                let gx0 = Int(gx), gx1 = min(gx0 + 1, gn - 1), fx = gx - Float(gx0)
                let rx = (1 - fy) * ((1 - fx) * resX[gy0 * gn + gx0] + fx * resX[gy0 * gn + gx1]) +
                         fy * ((1 - fx) * resX[gy1 * gn + gx0] + fx * resX[gy1 * gn + gx1])
                let ry = (1 - fy) * ((1 - fx) * resY[gy0 * gn + gx0] + fx * resY[gy0 * gn + gx1]) +
                         fy * ((1 - fx) * resY[gy1 * gn + gx0] + fx * resY[gy1 * gn + gx1])

                let idx = r * N + c
                dxFull[idx] = Float(vx) + rx
                dyFull[idx] = Float(vy) + ry
            }
        }
        return (dxFull, dyFull, MeshStats(pilotsLocked: validCount2, pilotsTotal: pilots.count))
    }
}
