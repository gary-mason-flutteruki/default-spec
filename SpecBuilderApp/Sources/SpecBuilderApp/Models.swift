import Foundation

// MARK: - Constants

let ollamaBaseURL = "http://localhost:11434"
let ollamaChatURL = "\(ollamaBaseURL)/api/chat"
let ollamaTagsURL = "\(ollamaBaseURL)/api/tags"
let defaultModel  = "gemma4:e2b"

// MARK: - Template paths (relative to the app bundle / package root)

/// Resolves a template/resource path. Checks (in order):
/// 1. Bundle.main.resourceURL — when running as a .app bundle
/// 2. Walk up from the executable — when running via `swift run` from the package root
func resolveTemplatePath(_ filename: String) -> URL {
    // Inside a .app bundle, resources live in Contents/Resources/
    if let resourceURL = Bundle.main.resourceURL {
        let candidate = resourceURL.appendingPathComponent(filename)
        if FileManager.default.fileExists(atPath: candidate.path) {
            return candidate
        }
    }
    // Walk up from the executable until we find the file or exhaust parents
    var dir = URL(fileURLWithPath: Bundle.main.bundlePath)
    for _ in 0..<8 {
        let candidate = dir.appendingPathComponent(filename)
        if FileManager.default.fileExists(atPath: candidate.path) {
            return candidate
        }
        dir = dir.deletingLastPathComponent()
    }
    // Fallback: current working directory
    return URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
        .appendingPathComponent(filename)
}

// MARK: - Data Models

enum TemplateType: String, CaseIterable, Identifiable {
    case application = "Application"
    case skill       = "Skill"
    var id: String { rawValue }

    var filename: String {
        switch self {
        case .application: return "project-spec-template.md"
        case .skill:       return "skill-spec-template.md"
        }
    }
}

struct ChatMessage: Identifiable, Equatable {
    let id   = UUID()
    var role : MessageRole
    var text : String
}

enum MessageRole: Equatable {
    case user, assistant, meta
}

// MARK: - Ollama API payloads

struct OllamaRequest: Encodable {
    let model    : String
    let messages : [OllamaMessage]
    let stream   : Bool
}

struct OllamaMessage: Codable {
    let role   : String
    let content: String
}

struct OllamaChatChunk: Decodable {
    struct Message: Decodable {
        let content: String
    }
    let message: Message?
    let done   : Bool
}

struct OllamaTagsResponse: Decodable {
    struct ModelEntry: Decodable {
        let name: String
    }
    let models: [ModelEntry]
}
