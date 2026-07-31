import SwiftUI

/// Streaming Improve sheet — terminal-style output, Apply / Discard actions.
struct ImproveView: View {

    let model         : String
    let originalText  : String
    let onApply       : (String) -> Void

    @Environment(\.dismiss) private var dismiss

    @State private var streamedText = ""
    @State private var status       = "Connecting to Ollama…"
    @State private var isStreaming  = true
    @State private var errorMsg     : String?
    @State private var streamTask   : Task<Void, Never>?

    private let improveSystemPrompt = """
    You are an expert software engineering assistant that specialises in writing \
    precise, machine-readable project specification documents for use by AI coding agents.

    Your task is to IMPROVE the spec document the user provides. Apply ALL of the following rules:

    1. REQUIREMENTS — rewrite every requirement as an unambiguous, atomic statement.
       Each FR must begin "The system shall…" and describe exactly ONE behaviour.

    2. ACCEPTANCE CRITERIA — every FR must have at least one testable criterion in
       strict Given / When / Then format. No vague language (e.g. "appropriate", "good",
       "suitable" — replace with exact, measurable terms).

    3. ENVIRONMENT — fill in any `[choose one]` or `[VERSION]` placeholders with the most
       sensible concrete default (e.g. Python 3.12, venv, pip). If context clues exist, use them.

    4. PROJECT STRUCTURE — expand placeholder paths into a realistic, concrete directory tree
       that matches the stated tech stack and requirements.

    5. COMMANDS — every "run command" or "install" instruction must be a full, copy-paste-ready
       shell command (e.g. `python3 -m pytest tests/ -v`).

    6. OPEN QUESTIONS — convert any genuine ambiguity into a clearly stated open question with
       `[ ]`. Remove filler placeholder questions.

    7. OUT OF SCOPE — be explicit and specific. Replace generic placeholder text with items
       actually inferred from the document.

    8. RISKS — add any real risks implied by the tech stack or requirements that are missing.

    9. FORMATTING — preserve all markdown section headings and table structure. Do NOT add new
       top-level sections unless genuinely required. Do NOT remove existing sections.

    Return ONLY the improved markdown document. No commentary, no preamble, no code fences \
    wrapping the whole document.
    """

    var body: some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("✨ Improving Spec").font(.headline)
                    Text("Model: \(model)").font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                if isStreaming {
                    ProgressView().scaleEffect(0.7)
                } else if errorMsg != nil {
                    Image(systemName: "exclamationmark.triangle.fill")
                        .foregroundStyle(.red)
                } else {
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(.green)
                }
            }
            .padding()
            .background(Color(nsColor: .windowBackgroundColor))

            Divider()

            // Terminal output
            ScrollViewReader { proxy in
                ScrollView {
                    Text(streamedText.isEmpty ? status : streamedText)
                        .font(.system(.body, design: .monospaced))
                        .foregroundStyle(errorMsg != nil ? .red : Color(nsColor: .labelColor))
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(12)
                        .id("bottom")
                }
                .background(Color(nsColor: .textBackgroundColor))
                .onChange(of: streamedText) { _ in
                    withAnimation { proxy.scrollTo("bottom", anchor: .bottom) }
                }
            }

            Divider()

            // Button row
            HStack {
                Button("⛔  Cancel") {
                    streamTask?.cancel()
                    dismiss()
                }
                .disabled(!isStreaming)

                Spacer()

                Button("🗑  Discard") { dismiss() }
                    .disabled(isStreaming)

                Button("✅  Apply to Editor") {
                    var result = streamedText
                    // Strip accidental outer markdown code fence
                    if result.hasPrefix("```") {
                        let lines = result.components(separatedBy: "\n")
                        if lines.count > 2 {
                            let inner = lines.dropFirst().dropLast(lines.last == "```" ? 1 : 0)
                            result = inner.joined(separator: "\n")
                        }
                    }
                    onApply(result)
                    dismiss()
                }
                .buttonStyle(.borderedProminent)
                .disabled(isStreaming || streamedText.isEmpty)
            }
            .padding()
        }
        .frame(minWidth: 780, minHeight: 480)
        .onAppear { startImprove() }
        .onDisappear { streamTask?.cancel() }
    }

    private func startImprove() {
        let messages: [OllamaMessage] = [
            OllamaMessage(role: "system", content: improveSystemPrompt),
            OllamaMessage(role: "user",   content: originalText),
        ]
        streamTask = Task {
            do {
                _ = try await OllamaService.streamChat(
                    messages: messages,
                    model: model
                ) { token in
                    Task { @MainActor in
                        if streamedText.isEmpty { status = "Receiving…" }
                        streamedText += token
                    }
                }
                await MainActor.run {
                    isStreaming = false
                    status = "Complete"
                }
            } catch is CancellationError {
                await MainActor.run { isStreaming = false }
            } catch {
                await MainActor.run {
                    errorMsg    = error.localizedDescription
                    streamedText = "Error: \(error.localizedDescription)"
                    isStreaming  = false
                }
            }
        }
    }
}
