import Foundation

extension IntroStore {
    static let capMs = 5 * 60_000

    /// ao preparar o episódio seguinte (fora da thread principal): ouve o início dele e acha a abertura (a da temporada, ou o trecho comum com o anterior)
    static func learn(nextId: String, nextURL: URL, curId: String, curURL: URL?, busy: @escaping () -> Bool, gone: @escaping () -> Bool, log: @escaping (String) -> Void) {
        guard let season = seasonKey(nextId), range(nextId) == nil else { return }
        let t0 = Date()
        func took() -> Int { Int(Date().timeIntervalSince(t0)) }
        guard let next = listen(nextURL, busy, gone, log) else { return }
        if let known = intro(season) {
            if let m = IntroFinder.common(next, known, minFrames: min(IntroFinder.minIntroFrames, max(80, known.count * 6 / 10))) {
                putRange(nextId, Int(m.aStartS * 1000), Int(m.aEndS * 1000))
                log("abertura do próximo episódio: \(fmt(m.aStartS))-\(fmt(m.aEndS)) (abertura da temporada, \(took()) s)")
            } else { log("abertura do próximo episódio: não a encontrei nos primeiros \(capMs / 60000) min") }
            return
        }
        var prev: IntroFinder.Print? = nil, prevId = ""
        if let l = last(season), l.0 != nextId { prevId = l.0; prev = l.1 }
        else if let u = curURL, seasonKey(curId) == season { prevId = curId; if gone() { return }; prev = listen(u, busy, gone, log) }
        guard let p = prev else { putLast(season, nextId, next); return }
        guard let m = IntroFinder.common(p, next, minFrames: IntroFinder.minIntroFrames) else {
            putLast(season, nextId, next)
            log("abertura: sem trecho comum entre os dois episódios (\(took()) s)")
            return
        }
        putIntro(season, IntroFinder.slice(p, from: m.aStart, len: m.len))
        putRange(prevId, Int(m.aStartS * 1000), Int(m.aEndS * 1000))
        putRange(nextId, Int(m.bStartS * 1000), Int(m.bEndS * 1000))
        dropLast(season)
        log("abertura encontrada: \(m); o próximo episódio salta \(fmt(m.bStartS))-\(fmt(m.bEndS)) (\(took()) s)")
    }

    /// este episódio abriu-se sem se saber a abertura (o anterior não foi visto aqui): ouve o início dele e o de um vizinho, nas fontes mais leves que
    /// duram o mesmo que a que está a tocar (senão os tempos não batiam certo)
    static func learnHere(id: String, lengthMs: Int64, bases: [(name: String, base: String)], busy: @escaping () -> Bool, gone: @escaping () -> Bool, log: @escaping (String) -> Void) {
        guard let season = seasonKey(id), range(id) == nil, !bases.isEmpty, let e = EpisodeFlow.parseEpisodeId(id) else { return }
        DispatchQueue.global(qos: .utility).async {
            let t0 = Date()
            func hear(_ vid: String, _ length: Int64) -> IntroFinder.Print? {
                let small = SourceResolver.streams(bases: bases, type: "series", videoId: vid)
                    .filter { $0.size >= 40 << 20 && $0.size <= 1500 << 20 && SourceVersion.debridBonus($0) >= 60 }   // só as que o serviço já tem: pedir outra punha-a a descarregar na conta
                    .sorted { $0.size < $1.size }
                for s in small.prefix(5) {
                    if gone() || busy() { return nil }
                    guard let u = URL(string: s.url), case let r = SourceProbe.duration(key: s.url, url: s.url, total: 7), r > 0 else { continue }
                    if length > 0 ? abs(r - length) > 3000 : r < 10 * 60_000 { continue }
                    if let p = listen(u, busy, gone, log, ms: hereMs) { return p }
                }
                log("abertura: sem fonte leve com a mesma duração para \(vid) (\(small.count) leves)")
                return nil
            }
            guard let here = hear(id, lengthMs) else { return }
            var m: IntroFinder.Match?
            if let known = intro(season) { m = IntroFinder.common(here, known, minFrames: min(IntroFinder.minIntroFrames, max(80, known.count * 6 / 10))) }
            else {
                for n in [e.episode - 1, e.episode + 1] where n >= 1 && m == nil {
                    guard let other = hear("\(e.series):\(e.season):\(n)", 0) else { continue }
                    m = IntroFinder.common(here, other, minFrames: IntroFinder.minIntroFrames)
                    if let f = m { putIntro(season, IntroFinder.slice(here, from: f.aStart, len: f.len)) }
                }
            }
            guard let f = m else { log("abertura deste episódio: não a encontrei (\(Int(Date().timeIntervalSince(t0))) s)"); return }
            putRange(id, Int(f.aStartS * 1000), Int(f.aEndS * 1000))
            log("abertura deste episódio aprendida: \(fmt(f.aStartS))-\(fmt(f.aEndS)) (\(Int(Date().timeIntervalSince(t0))) s)")
        }
    }
    static let hereMs = 8 * 60_000   // há séries com a abertura depois dos 5 min

    /// pára e desiste se o filme atual engasgar ou o leitor fechar (é a mesma ligação que traz o filme), como no Android
    private static func listen(_ url: URL, _ busy: @escaping () -> Bool, _ gone: @escaping () -> Bool, _ log: (String) -> Void, ms: Int = capMs) -> IntroFinder.Print? {
        let f = FileManager.default.temporaryDirectory.appendingPathComponent("frameplay-abertura-\(abs(url.absoluteString.hashValue)).wav")
        defer { try? FileManager.default.removeItem(at: f) }
        let cap = AudioCap()
        let guardian = DispatchSource.makeTimerSource(queue: .global(qos: .utility))
        guardian.schedule(deadline: .now() + 0.5, repeating: 0.5)
        guardian.setEventHandler { if busy() || gone() { cap.cancel() } }
        guardian.resume()
        defer { guardian.cancel(); cap.close() }
        let o = cap.capture(url: url, startMs: 0, durMs: ms, out: f, timeoutS: 240)
        guard o.ok, o.pcmS >= Double(ms) / 1000 * 0.8 else { log("abertura: a escuta não chegou ao fim (\(o.end))"); return nil }
        return IntroFinder.print(AudioCap.readWav(f))
    }

    private static func fmt(_ s: Double) -> String { let v = Int(s.rounded()); return String(format: "%d:%02d", v / 60, v % 60) }
}
