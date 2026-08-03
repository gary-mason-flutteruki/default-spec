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
    case policy      = "Policy"
    var id: String { rawValue }

    var filename: String {
        switch self {
        case .application: return "project-spec-template.md"
        case .skill:       return "skill-spec-template.md"
        case .policy:      return "policy-spec-template.md"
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

// MARK: - Document Management

class DocumentManager: ObservableObject {
    @Published var documents: [String: DocumentInfo] = [:]
    @Published var activeDocument: String?
    
    struct DocumentInfo {
        let content: String
        let size: Int
    }
    
    func addDocument(content: String, name: String) {
        documents[name] = DocumentInfo(content: content, size: content.count)
        if activeDocument == nil {
            activeDocument = name
        }
    }
    
    func removeDocument(_ name: String) {
        documents.removeValue(forKey: name)
        if activeDocument == name {
            activeDocument = documents.keys.first
        }
    }
    
    func getActiveContent() -> String {
        guard let active = activeDocument,
              let doc = documents[active] else { return "" }
        return doc.content
    }
    
    func getSummary(_ name: String) -> String {
        guard let doc = documents[name] else { return "" }
        let sizeKB = Double(doc.size) / 1024.0
        return "\(name) (\(String(format: "%.1f", sizeKB)) KB)"
    }
}

// Extract text from PDF or markdown
func extractTextFromDocument(url: URL) -> String? {
    let fileExtension = url.pathExtension.lowercased()
    
    switch fileExtension {
    case "pdf":
        // For now, return nil - PDF support would require additional libraries
        // In production, use PDFKit or similar
        return nil
    case "md", "markdown", "txt":
        return try? String(contentsOf: url, encoding: .utf8)
    default:
        return nil
    }
}
