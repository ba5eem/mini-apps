import Foundation
import Testing
@testable import MiniReader

/// Moving codes: packets made by tools/beam.js are gathered in any order and untangled into the app.
struct BeamTests {
    /// Orbit Plus (2556 bytes, 8 blocks) as packets 8, 0, 9, 3, 2, 7, 5, 12: some plain blocks are missing,
    /// mixed packets fill the gap, and the last one is the one that finishes it. Made by tools/beam.js.
    static let packets = [
        "miniapp:/-N5900JF+800.Q6U2UMHB057VUG0DUJH8ZQF7J*V16T449I42TNB5MOK6.R34$JJ73RHK3B+GHK.DSGS205LZ$ODRDXO6Y7SKF3A$PP5EUXZX3VAC048661ST+$OGL4ELBU1Q+ZICCJ1DDLIG7QVLYZ*CMXNQA5P4*$$YOZ2BGMLZWNS+N0WB8XNS05UD3LZHR9A75IU96ZYU$S.4S8+KG7VT271JH400BYIHQEJMF7JLL2RT+20CCKV*.42R22IXNB376C533FA4Q7UE8*22T*T*VRLY+B$L5WKMEQDG0JEFOZXGNT2Q9K8NZT-TPXESMNC4H5UVF1VQ1H0MPXHH8U58*DKG6W5RCETX3NSQ6TC8FD1$9Y+WBG9+IDR6O*0RJN*ABEBJVMU+KTVO8CQ3SVU-XW7*RU8EIAT2DHOR0B6*WYC2BB3T19N22XC4K6V0FX+R*9CEDUIVQOMVADIX.KBBM1EWIEPL3GNYKF65-G$SDYUIWU*KT831F6NS8483OO80TR",
        "miniapp:/-N5900JF+000X64H*2.S6ONGI-7VO7049DAI*ZPMPQCRPYYKUA1KOF5*0E5CN3J3A+1XJ-5+CEM1P*UXQI9RZ6F1WB*NTSTA*F5QHBN*Q5UOMOQSLQ8Q9X3DRAO28$L+UI+N2KZZHM*0U*.D4YPQNT.1IPOLFV00N6F8FLOCAK1Y$+MLRM4X40*1-Y5.L+.3IX$FRBOTUO.LR03K.T8QH54APGCGJS$7IPPH2WF0IXUC4BIHOSF1MYV$T$IC0FSYWC+83AFPQ-P4DPI$RN8K$0JFP$MY7T-1P5$.CJ9I7ZGK614.XT1I1QK0AHO$19R84LQQ2E1G4*$8OMVI5-TE56N1CIC2GJMK0CP-++COI2C3MQUYRN7ISG9.ZEK751T+LZU96AV0U06AACNZNO35TIP0BCKUC20SIA7NLALZFV+-YI21E1EQEZII3N2S-74T6FNMI.PZUF4PJIEM9VEW3KFTUYHJPSX+RWF$UEFD+G0D.ZR4ZN9CLC.SWSYTP3RT4XB*0FZ",
        "miniapp:/-N5900JF+900Q+7QZQ1M4Y546VV636BX034ERH$5KX8*Z-9$U*SWXZG5*ASQ-.5L7UY17OXGD11AX+Q72QV6BI4K+*LCOI-ID3AOYNSUB5JM7IQP9VWDEC3Y-$LRXJWRX34VG5M3FHCSN7WYK$ZO1WOYG7MQRL4C2G*E*LP8Q+R*C1RVDUWW0Z8.03NHNZV228OZNK7VSR7Y9.*.U2X1T--B$JAZNPI8SDOOAU21RB.PIQS*F5TC5KR1A89G6G5DIPHD+DFX16DUMYYCCDC27BVPEJ$OVKAF8J6GD6DHNF7LAB$GDB.LK1AX+3G6S94L32NSMSXSJS7GE7REDQDTNGZ+5M47OYYMS3Z3GB*WR37VYTNCP5WSU$9BZABK5MESMK6A85.TMXC3238LDQVPLQSHMRFV1OY93+LQJ0D*QQV252EU119ZPRGA6421OSQ1AG40D8009SJV+HDTTBLNRM+0Y3MRZYCUIJXJEHFKTETC4374HMK.TGCS$N9GKP0Z6G6B9WE",
        "miniapp:/-N5900JF+300TNZNX+3+OIN+78T-HG0D*BE0U.XPPBTAB-15YRD9DW$F3NJATBG$4X.YQIQSRVYDZY92TKO$.OTPWUOOLTF24ABAHUZC**TCR1B44TM+JBQ1K4SPNB57JP9O9.9H45394QTTP8L3JAWAMET7RSSV7ZFN4M3U548IC7TDF5V940REDYX0$MEJGAF3NLLCW*LY4AIOVJ*H5TUNG07Z*FONAO4CLF9EQGR6MQF3QVA0QE+YXW3ERG25DLV$BM3IRKO0GR0EAYSTONY340DMJ9YEMSM*IYXZ$FWNWHHYLWBMK0RJJEPQN+NE**C2O7OD*I88JTL7QC5WOKM9VV38$.06F*-AED.DWK07KSPTQGO8Z-0V.O7TDFSLVGV2-BULL*4WTK6S.V-X*ON$9M6P6A6YDF644FV$JU4-13EE-IPW1J8Y5B2XJRX1GRMK2WULQ+79+QXMAG$BHSHRH92A6$WA$0XKRPSITCN$M3Q71XNL8LY*D*3EOUQ4ZDT*$24",
        "miniapp:/-N5900JF+200WEQD9596$F4QDHMGK73LO0X9$HGOV403HYF8JMQC-SHQ4L549-P5-Y8G6Z78Q$OQ9EJ.N1T2UC1TB9W24E5PVRL$OSLVZNHNGF7WW5G34SQ8ZQ93LYCRULP+3D732I+39PTQR8AGZVP4ZQG6EST4ZX5X*CP1FID5H9AJ5ZGRUZ4PQFF9MOSDDJYW1ITD2O9NE7H-HCPG8$0RX5N664E9D+WOMCKFWPP03SLF3CWU$MNE0GDEC8EIFILH1-+*WPO.7ZGHGTT1MCI9MC0YCYHEVNWHTRUQGJ.Y$AJBCD49B+6RJ$J99F8GIHTWFFPA+B0E59NLQFX3*9+UU2FSNA$AR3V*$P26YYGPE90AZZ*G5G16QMMB1MIHNHLQCSPUAU*PE3H-5+RSC.NKEBTCM+V3VIDJ*MF9ANTDMTJ23S$5S4JPIBEYMMUJK5TXV7ASLRA2X7KU67WTTVSKKP$8$VD5RSM+MVO5R8221CR$*ZXQZ1D$D5SISN571.KYWTY",
        "miniapp:/-N5900JF+700NTLYUU0GYLXJOF+3PBFUTL8AQXETW7E$WDB94VJ6*RU+58$$HB5FWURIXC-C5$XLCNSP3XUT0F3AEJLQBLP6$TJ1H5NLTQQMY3M38CQYEFF$56XSDJRIX8$SZB+5ADHCQTYCG3U5Q3G*65-YPNE$YG6PZNBS7$QGWLI.IARYF4AQEO3XTVY0G3RD.6EVZE038Z2VBR65DY+W9GO48FCS6IBM0-XW5ZM7SVECDAL3NNLUFI1SI$7MJWY1EQW81L1CTIS8AKH4.-F6PDL37GQW8KEMPDXXFWFNG7CE.9RRZ3A1A$I+92000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000O+D",
        "miniapp:/-N5900JF+500WURQ2R$XQ*E9IEAB1CTM7VOFP08-.H*NIL6D8M5SH0Y1KY7KM.M3Q2Q47TG7P0FVTQ30FJC4-ZKEPKSNHO3TC*7L-2MQD.GK9GTQIRF15BVGM7$OREYJIDQV8AF7X$-GSWYAGA07AHQZLIDT968-04OC3L068D+.QM*.O6V$4*7YHS4+992U5KDODY4XQTUZ4X*6RDPS3*M$0UC7-68XGNE$+LJD.1.8OF3LI$BRXER-U$JJUNOSBG3ZXE4*ZOQU.$8P5-NXFJVJ6FVS5ZAQ08YU30YPIRBRG32U49S43D0MW5RY5Q640DX2+PH+N8H$R2HUMUGM-VJ4N3QVUER70TBNFN0EV.QBYOQPA+ZFS7HYSCDXZ.X8LS994JRUX.MTUS5GQE.P5H$ZFV7D9XR0AGM9+MA+DJRMUF*WH9EU14*0$S411COJX095GBL0MX$..WXUK-1$IYS1PFF4RO$34HD5AMGCP2.EGQRVZ55I8YBL1FEHNL*UIUCPR1X",
        "miniapp:/-N5900JF+C00PK4WZC3J7FJL.FGKWK**XD7+SGSY1BXE6WYC1VRYPXJU01-1+$D-MV-4QFV48FH$-KDAPIQ22FFETD-7$4ODKEJ1FGE.*W1Z233.CRA2D--1$CM1$FR2GS-BXY++ESUFQ.HFD$KE$WNUDS8Y6OZ1VJ.22PHS1S72D$X*$X68G-U6KAJBNWB0V7O0C47-FX60330OEE$O1MF8BU81GXBZ5S-2F7DPCVYW74QGGRPWMTP9V3Y$9HDFQ8WAZ4D9RKWTQZKJF.H*-4D1E4I9I1QJSF5UZB1WP+BOWL44+ZEYA*O373$LOXYLSM8EC20G96G-NSQEZHX.$T9XJLZ8E084JAY4M.GZJ9QGJAX5N0PXDFJED51MWVK*27VTKJTB143LS1NI20WWST255Z$YZ*V*F6$$Z06O$NB0Z+7UNAUA+L0P6FEW0G8P6JI795M7ZXVZICT.1HGUH2UKIANAS45XFETCA24N$8.I9M1TXPYUIBNT*SFOUZGRC8HKG33",
    ]

    @Test func gathersPacketsInAnyOrder() throws {
        let packets = Self.packets.compactMap { BeamPacket(text: $0) }
        #expect(packets.count == Self.packets.count)
        for order in [packets, packets.reversed(), packets.shuffled()] {
            var collector = try #require(BeamCollector(order[0]))
            #expect(collector.count == 8)
            for packet in order { collector.add(packet) }
            #expect(collector.isComplete)
            let data = try #require(collector.data())
            #expect(data.count == 2556)
            let app = try MiniApp(packed: data)
            #expect(app.title == "Orbit Plus")
            #expect(app.html.hasPrefix("<!DOCTYPE html>"))
        }
    }

    @Test func waitsUntilItHasEnough() throws {
        let packets = Self.packets.dropLast().compactMap { BeamPacket(text: $0) }
        var collector = try #require(BeamCollector(packets[0]))
        for packet in packets { collector.add(packet) }
        #expect(!collector.isComplete)
        #expect(collector.data() == nil)
        #expect(collector.progress == 0.875)
        // The same packet again tells it nothing new.
        #expect(!collector.add(packets[0]))
    }

    @Test func picksTheSameBlocksAsTheTool() {
        // From blocks(seed, count) in tools/beam.js.
        #expect(Beam.blocks(seed: 3, count: 8) == [false, false, false, true, false, false, false, false])
        #expect(Beam.blocks(seed: 100, count: 8).enumerated().filter(\.element).map(\.offset) == [0, 2, 3, 6, 7])
        #expect(Beam.blocks(seed: 70000, count: 50).enumerated().filter(\.element).map(\.offset) == [3, 5, 8, 10, 11, 12, 14, 15, 18, 19, 22, 24, 26, 28, 32, 35, 36, 37, 40, 41, 45, 46, 47, 48])
    }

    @Test func turnsDownDamagedPackets() throws {
        let good = Self.packets[0]
        #expect(BeamPacket(text: good) != nil)
        #expect(BeamPacket(text: String(good.dropLast(3)) + "000") == nil)
        #expect(BeamPacket(text: "miniapp:/") == nil)
        #expect(BeamPacket(text: "miniapp:ABC") == nil)
        // One frame alone, as the iPhone's Camera would hand it over, is explained and not run.
        #expect(throws: MiniAppError.beamPart) { try MiniApp(qrText: good) }
        #expect(ScanResult([good]) == .damaged)
    }

    @Test func turnsDownAnAppThatIsTooBig() throws {
        // A whole packet that says its app is 200,000 bytes long.
        let packet = try #require(BeamPacket(text: "miniapp:/C602J0PU9000HF1HF1+CI"))
        #expect(packet.length == 200_000)
        #expect(BeamCollector(packet) == nil)
    }

    // ---- Files (see BeamFile), and moving codes cut into chunks.

    /// "The quick brown fox. " two hundred times, 4,200 bytes, as the file fox.txt. It squeezes into one
    /// packet. Made by `fileStream({ name: 'fox.txt', data }).packet(0)` in tools/beam.js. The long run of
    /// noughts is the end of the packet's one block, which the file doesn't fill.
    static let fox = "miniapp:/G$59KJ63F000B608CY.QPV*Q58ZU-D7XU+VSPHS$9OH27-+YIM4V10E6P4.SG-Z000IK28510.G2374EIS8$8YVG006532$V7S+EQBC-5$C5HUAWX$XAY$295FUNTWY*6Q5U9WFXV*VS7NL5KAMF8BNL5KAMAVUA$I"
        + String(repeating: "0", count: 354) + "L1H"
    /// The same packet with one bit of the fingerprint in its header changed, and its check bytes put right.
    static let foxWithAWrongFingerprint = "miniapp:/HNO9KJ63F000B608CY-QPV*Q58ZU-D7XU+VSPHS$9OH27-+YIM4V10E6P4.SG-Z000IK28510.G2374EIS8$8YVG006532$V7S+EQBC-5$C5HUAWX$XAY$295FUNTWY*6Q5U9WFXV*VS7NL5KAMF8BNL5KAMAVUA$I"
        + String(repeating: "0", count: 354) + "+6J"

    @Test func tellsAFileFromANanoApp() throws {
        let app = try #require(BeamPacket(text: Self.packets[0])), file = try #require(BeamPacket(text: Self.fox))
        #expect(!app.isFile)
        #expect(app.length == 2556)
        #expect(file.isFile)
        #expect(file.length == 99)
        #expect(file.payload.count == 336)
    }

    @Test func opensAFileThatWasSqueezed() throws {
        var collector = try #require(BeamCollector(try #require(BeamPacket(text: Self.fox))))
        #expect(collector.isFile)
        #expect(collector.add(try #require(BeamPacket(text: Self.fox))))
        let file = try #require(BeamFile(sent: try #require(collector.data())))
        #expect(file.name == "fox.txt")
        #expect(file.data == Data(String(repeating: "The quick brown fox. ", count: 200).utf8))
        #expect(file.sizeText == "4.2 kB")
        // The same line the sender page shows.
        #expect(file.fingerprintText == "e136a87b b0c6e720 5bbaca4e bcf9baae 9f2d2e5a e57f1ddc 0048a52d be48ec22")
    }

    @Test func turnsDownAFileThatDoesNotMatchItsFingerprint() throws {
        let packet = try #require(BeamPacket(text: Self.foxWithAWrongFingerprint))
        var collector = try #require(BeamCollector(packet))
        collector.add(packet)
        #expect(BeamFile(sent: try #require(collector.data())) == nil)
        // And things that are no header at all.
        #expect(BeamFile(sent: Data()) == nil)
        #expect(BeamFile(sent: Data(repeating: 1, count: 20)) == nil)
    }

    @Test func cutsABigCodeIntoChunksAsTheToolDoes() {
        // From chunks(count) in tools/beam.js.
        #expect(Beam.chunks(count: 1) == [0, 1])
        #expect(Beam.chunks(count: 1024) == [0, 1024])
        #expect(Beam.chunks(count: 1025) == [0, 341, 683, 1025])
        #expect(Beam.chunks(count: 8929).count == 19)
        #expect(Beam.chunks(count: 8929)[1] == 496)
        #expect(Beam.chunks(count: 8929).last == 8929)
    }

    /// 2,100 bytes sent two to a packet, which makes 1,074 blocks in three chunks: packets from number 500
    /// on with every fourth one missing, last first, until there were enough. Made by tools/beam.js with
    /// `fileStream({ name: 'notes.bin', data }, { room: 2, squeeze: false })`, where byte i of the data is
    /// (31 × i × i + 7 × i + 3) mod 251.
    @Test func gathersAFileCutIntoChunks() throws {
        let url = try #require(Bundle(for: BeamBundleToken.self).url(forResource: "beam-file-packets", withExtension: "txt"))
        let packets = try String(contentsOf: url, encoding: .utf8).split(separator: "\n").compactMap { BeamPacket(text: String($0)) }
        #expect(packets.count == 1084)
        var sent = Data()
        for index in 0..<2100 {
            let value: Int = 31 * index * index + 7 * index + 3
            sent.append(UInt8(value % 251))
        }
        for order in [packets, packets.reversed(), packets.shuffled()] {
            var collector = try #require(BeamCollector(order[0]))
            #expect(collector.count == 1074)
            #expect(collector.isFile)
            // A thousand packets can't be enough for 1,074 blocks. All 1,084 are.
            for packet in order.prefix(1000) { collector.add(packet) }
            #expect(!collector.isComplete)
            #expect(collector.data() == nil)
            for packet in order.dropFirst(1000) { collector.add(packet) }
            #expect(collector.isComplete)
            let file = try #require(BeamFile(sent: try #require(collector.data())))
            #expect(file.name == "notes.bin")
            #expect(file.data == sent)
            #expect(file.fingerprintText == "95f617a4 6982f5db e2ba41cc e4c77f83 60942dbf 5b5a9357 11c59fcb 42f0f165")
        }
    }

    @Test func takesAFileUpToItsLimitAndNoBigger() throws {
        // Whole packets that say a file of 5,000,000 bytes and one of 5,000,001.
        let fits = try #require(BeamPacket(text: "miniapp:/C60O4VPU9000EV0EV04K0")), tooBig = try #require(BeamPacket(text: "miniapp:/C60O4VZ$9000EV0EV0DKA"))
        #expect(fits.isFile && fits.length == 5_000_000)
        #expect(BeamCollector(fits) != nil)
        #expect(tooBig.isFile && tooBig.length == 5_000_001)
        #expect(BeamCollector(tooBig) == nil)
        #expect(!BeamCollector.takes(tooBig))
    }

    @Test func keepsOnlyTheNameOfAFile() {
        #expect(BeamFile.clean("../../etc/passwd") == "passwd")
        #expect(BeamFile.clean("C:\\Users\\me\\notes.txt") == "notes.txt")
        #expect(BeamFile.clean("..") == "file")
        #expect(BeamFile.clean("") == "file")
        #expect(BeamFile.clean(".hidden") == "hidden")
        #expect(BeamFile.clean("a\u{0}b\nc.txt") == "abc.txt")
        #expect(BeamFile.clean("report.pdf") == "report.pdf")
    }

    @Test func saysHowFarAndHowFast() {
        let half = BeamProgress(stream: 1, isFile: true, bytes: 2_600_000, fraction: 0.5, rate: 42_000)
        #expect(half.sizeText == "2.60 MB")
        #expect(half.speedText == "42 kB a second, 0:31 left")
        #expect(BeamProgress(stream: 1, isFile: true, bytes: 2_600_000, fraction: 0, rate: 0).speedText == nil)
    }
}

/// Only here so the tests can find their own bundle.
private final class BeamBundleToken {}
