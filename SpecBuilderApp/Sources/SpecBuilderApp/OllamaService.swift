import Foundation

/// Streams tokens from the Ollama /api/chat endpoint and fetches available models.
actor OllamaService {

    // MARK: - Model list

    static func fetchModels() async -> [String] {
        guard let url = URL(string: ollamaTagsURL) else { return [defaultModel] }
        do {
            let (data, _) = try await URLSession.shared.data(from: url)
            let resp = try JSONDecoder().decode(OllamaTagsResponse.self, from: data)
            let names = resp.models.map(\.name)
            return names.isEmpty ? [defaultModel] : names
        } catch {
            return [defaultModel]
        }
    }

    static func isReachable() async -> Bool {
        guard let url = URL(string: ollamaTagsURL) else { return false }
        do {
            let (_, response) = try await URLSession.shared.data(from: url)
            return (response as? HTTPURLResponse)?.statusCode == 200
        } catch {
            return false
        }
    }

    // MARK: - Streaming chat

    /// Streams an Ollama chat request, calling `onToken` for each token and
    /// returning the full assembled response on completion.
    static func streamChat(
        messages : [OllamaMessage],
        model    : String,
        onToken  : @Sendable @escaping (String) -> Void
    ) async throws -> String {

        guard let url = URL(string: ollamaChatURL) else {
            throw OllamaError.badURL
        }

        let body = OllamaRequest(model: model, messages: messages, stream: true)
        let data = try JSONEncoder().encode(body)

        var request        = URLRequest(url: url)
        request.httpMethod = "POST"
        request.httpBody   = data
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        let (stream, response) = try await URLSession.shared.bytes(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            throw OllamaError.badStatus
        }

        var accumulated = ""
        for try await line in stream.lines {
            let trimmed = line.trimmingCharacters(in: .whitespaces)
            guard !trimmed.isEmpty else { continue }
            guard let lineData = trimmed.data(using: .utf8) else { continue }
            guard let chunk = try? JSONDecoder().decode(OllamaChatChunk.self, from: lineData) else { continue }
            if let text = chunk.message?.content, !text.isEmpty {
                onToken(text)
                accumulated += text
            }
            if chunk.done { break }
        }
        return accumulated.trimmingCharacters(in: .whitespacesAndNewlines)
    }
}

enum OllamaError: LocalizedError {
    case badURL
    case badStatus
    case cancelled

    var errorDescription: String? {
        switch self {
        case .badURL:    return "Invalid Ollama URL — check OLLAMA_URL constant."
        case .badStatus: return "Ollama returned an unexpected HTTP status."
        case .cancelled: return "Request cancelled."
        }
    }
}
