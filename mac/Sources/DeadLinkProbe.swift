import Foundation

/// Pergunta ao servidor se o link do vídeo está MORTO de vez (e não só lento): resposta HTTP de erro (4xx/5xx, menos 429), ligação recusada, sem rota
/// ou nome que não existe. Pedido de 1 byte (Range 0-0). Tempo esgotado ou outro erro = desconhecido: fica a escada de recuperação de sempre
/// (retomar, pedir a posição, refazer), que serve para links lentos, pendurados ou em apagão.
enum DeadLinkProbe {
    enum Result: Equatable { case dead(String), alive, unknown }

    /// a decisão, sem rede (testável): status HTTP ou, sem resposta, o código de erro do URLSession
    static func classify(status: Int?, errorCode: Int?) -> Result {
        if let s = status {
            if s >= 400 && s != 429 { return .dead("HTTP \(s)") }
            return s >= 200 && s < 400 ? .alive : .unknown
        }
        switch errorCode {
        case NSURLErrorCannotConnectToHost?: return .dead("ligação recusada")
        case NSURLErrorCannotFindHost?, NSURLErrorDNSLookupFailed?: return .dead("nome não existe")
        case NSURLErrorTimedOut?: return .unknown
        default: return .unknown
        }
    }

    /// o ficheiro que veio não é o vídeo: uma página de erro, ou o vídeo de aviso do serviço (uns MB em vez dos GB anunciados). total <= 0 = não se sabe
    static func bogus(total: Int64, expected: Int64) -> Bool {
        return total > 0 && (total < 1 << 20 || expected >= 100 << 20 && total < 30 << 20 && total * 20 < expected)
    }

    /// das velocidades medidas (nil = não respondeu ou não é o vídeo), a primeira que ande a 70 % ou mais da melhor: a ordem de preferência só cede a uma bem mais rápida
    static func best(_ speeds: [Double?]) -> Int? {
        guard let top = speeds.compactMap({ $0 }).max(), top > 0 else { return nil }
        return speeds.firstIndex { ($0 ?? 0) >= top * 0.7 }
    }

    private static func total(_ r: URLResponse?) -> Int64 {
        guard let h = r as? HTTPURLResponse else { return 0 }
        if let c = h.allHeaderFields["Content-Range"] as? String, let t = c.split(separator: "/").last, let n = Int64(t) { return n }
        return h.statusCode == 200 ? h.expectedContentLength : 0
    }

    /// lê os primeiros MB durante uns segundos: bytes por segundo, a contar do pedido (a demora do serviço também conta); nil = morta, sem resposta ou não é o vídeo
    static func speed(_ url: URL, expected: Int64, seconds: Double = 4, mb: Int = 4, fromFirstByte: Bool = false) -> Double? {
        final class Meter: NSObject, URLSessionDataDelegate {
            var bytes = 0, bad = false, first: Date?
            let expected: Int64, want: Int, done = DispatchSemaphore(value: 0), lock = NSLock()
            init(_ e: Int64, _ w: Int) { expected = e; want = w }
            func urlSession(_ s: URLSession, dataTask: URLSessionDataTask, didReceive r: URLResponse, completionHandler ok: @escaping (URLSession.ResponseDisposition) -> Void) {
                let st = (r as? HTTPURLResponse)?.statusCode ?? 0
                if st < 200 || st >= 300 || DeadLinkProbe.bogus(total: DeadLinkProbe.total(r), expected: expected) { bad = true; ok(.cancel); done.signal(); return }
                ok(.allow)
            }
            func urlSession(_ s: URLSession, dataTask: URLSessionDataTask, didReceive d: Data) {
                lock.lock(); bytes += d.count; if first == nil { first = Date() }; let full = bytes >= want; lock.unlock()
                if full { dataTask.cancel(); done.signal() }
            }
            func urlSession(_ s: URLSession, task: URLSessionTask, didCompleteWithError e: Error?) { done.signal() }
        }
        var req = URLRequest(url: url, timeoutInterval: seconds)
        req.setValue("bytes=0-\((mb << 20) - 1)", forHTTPHeaderField: "Range")
        req.setValue("FramePlay", forHTTPHeaderField: "User-Agent")
        let m = Meter(expected, mb << 20), t0 = Date(), q = OperationQueue()
        q.maxConcurrentOperationCount = 1
        let ses = URLSession(configuration: .ephemeral, delegate: m, delegateQueue: q)
        ses.dataTask(with: req).resume()
        _ = m.done.wait(timeout: .now() + seconds)
        ses.invalidateAndCancel()
        m.lock.lock(); defer { m.lock.unlock() }
        return m.bad || m.bytes == 0 ? nil : Double(m.bytes) / max(0.05, Date().timeIntervalSince(fromFirstByte ? m.first ?? t0 : t0))
    }

    /// bloqueia até ~timeout s: chamar fora da thread principal
    static func check(_ url: URL, expected: Int64 = 0, timeout: Double = 3) -> Result {
        var req = URLRequest(url: url, timeoutInterval: timeout)
        req.setValue("bytes=0-0", forHTTPHeaderField: "Range")
        req.setValue("FramePlay", forHTTPHeaderField: "User-Agent")
        final class Box { var status: Int?; var code: Int?; var total: Int64 = 0 }
        let box = Box()
        let sem = DispatchSemaphore(value: 0)
        let task = URLSession.shared.dataTask(with: req) { _, resp, err in
            box.status = (resp as? HTTPURLResponse)?.statusCode
            box.code = (err as NSError?)?.code
            box.total = total(resp)
            sem.signal()
        }
        task.resume()
        if sem.wait(timeout: .now() + timeout + 1) == .timedOut { task.cancel(); return .unknown }
        let r = classify(status: box.status, errorCode: box.code)
        if r == .alive && bogus(total: box.total, expected: expected) { return .dead("o ficheiro só tem \(box.total >> 10) KB") }
        return r
    }
}
