import SwiftUI
import AppKit

/// Multi-turn AI assistant chat sheet.
/// Pre-initialises Ollama with spec-agent-context.md + the base template prompt.
struct AssistantView: View {

    let templateText : String
    let templateType : TemplateType
    let model        : String
    let onTransfer   : (String) -> Void
    var documentContent: String

    @Environment(\.dismiss) private var dismiss

    @State private var messages     : [ChatMessage] = []
    @State private var inputText    = ""
    @State private var isStreaming  = false
    @State private var proposedSpec = ""
    @State private var showBanner   = false
    @State private var statusText   = "connecting…"
    @State private var streamTask   : Task<Void, Never>?
    @State private var voiceText    = ""
    @StateObject private var voice  = VoiceService()

    @FocusState private var inputFocused: Bool

    private let specOpen  = "<SPEC>"
    private let specClose = "</SPEC>"

    // MARK: - Prompts

    private var agentContextText: String {
        let url = resolveTemplatePath("spec-agent-context.md")
        return (try? String(contentsOf: url, encoding: .utf8)) ?? ""
    }

    private var assistantSystemPrompt: String {
        // Policy mode with document
        if templateType == .policy && !documentContent.isEmpty {
            return """
            You are SpecBuilder Policy Assistant — an expert at creating precise compliance \
            implementation specifications from policy documents.

            Your job is to help the user create a compliance implementation spec for the uploaded policy \
            through structured conversation.

            CONTEXT: The user has uploaded a policy document. Your task is to:
            1. Understand the key requirements and pillars in the policy
            2. Help map those policy requirements to testable system requirements
            3. Plan realistic implementation phases
            4. Identify risks and compliance monitoring strategies

            CONVERSATION RULES:
            1. Open by greeting the user and briefly summarizing what policy they uploaded.
            2. Ask ONE focused question per turn to understand:
               - Which systems/teams need to be compliant
               - Current compliance state (starting point)
               - Implementation timeline and priorities
               - Available resources for implementation
               - Existing monitoring or audit mechanisms
            3. After gathering enough information (typically 4–7 exchanges), say:
               "I have everything I need — here is your compliance implementation spec:"
               Then output the spec wrapped EXACTLY like this (no extra text outside):
               <SPEC>
               [complete markdown spec here]
               </SPEC>

            CRITICAL REQUIREMENTS FOR OUTPUT:
            - Every compliance requirement from the policy → testable FR with Given/When/Then criteria
            - Implementation is organized into realistic phases
            - All policy sections are referenced with specific page numbers or section IDs
            - Risks are explicitly called out with mitigation strategies
            - Monitoring and audit approach is concrete and measurable

            POLICY DOCUMENT EXCERPT:
            \(documentContent.prefix(8000))

            BASE TEMPLATE TO FILL IN:
            \(templateText)
            """
        }
        
        // Standard or skill mode with document
        else if !documentContent.isEmpty {
            return """
            You are SpecBuilder Assistant — an expert at creating precise, machine-readable \
            project specification documents for AI coding agents.

            Your job is to help the user build a complete, filled-in \(templateType.rawValue) spec \
            through a short, focused conversation. You have access to an uploaded document that provides \
            additional context.

            DOCUMENT CONTEXT:
            \(documentContent.prefix(8000))

            CONVERSATION RULES:
            1. Open with a warm one-line greeting, then ask the user how the uploaded document \
               relates to their project or skill.
            2. Use the document content to inform your questions and fill in the spec:
               - Extract relevant requirements, standards, or patterns from the document
               - Ask clarifying questions about how to apply the document's guidance
               - Infer tech-stack, structure, and patterns where possible
            3. After gathering information (typically 3–5 exchanges), say:
               "I have everything I need — here is your completed spec:"
               Then output the finished spec wrapped EXACTLY like this (no extra text outside):
               <SPEC>
               [complete markdown spec here]
               </SPEC>
            4. Fill in ALL placeholder brackets [like this] with real content derived from \
               the conversation and document context.
            5. Requirements → "The system shall…" statements (one behaviour each).
            6. Acceptance criteria → strict Given / When / Then format.
            7. Every command → full, copy-paste-ready shell command.
            8. Preserve the exact section headings and table structure of the base template.

            TEMPLATE TYPE: \(templateType.rawValue)

            BASE TEMPLATE TO FILL IN:
            \(templateText)
            """
        }
        
        // Standard mode without document
        else {
            return """
            You are SpecBuilder Assistant — an expert at creating precise, machine-readable \
            project specification documents for AI coding agents.

            Your job is to help the user build a complete, filled-in \(templateType.rawValue) spec \
            through a short, focused conversation.

            CONVERSATION RULES:
            1. Open with a warm one-line greeting, then ask the user to describe their project \
               or skill in their own words.
            2. After their description, ask ONE concise clarifying question per turn — focus on \
               the most important gap first.
            3. Cover these areas (infer what you can; only ask what is genuinely unclear):
               - Name of the project or skill
               - Core purpose — what problem does it solve?
               - Key functional requirements (what must it do, step by step)
               - Tech-stack specifics (language version, key packages, frameworks)
               - Inputs, outputs, and any CLI/API interface
               - Known constraints, risks, or out-of-scope items
            4. After gathering enough information (typically 4–7 exchanges), say:
               "I have everything I need — here is your completed spec:"
               Then output the finished spec wrapped EXACTLY like this (no extra text outside):
               <SPEC>
               [complete markdown spec here]
               </SPEC>
            5. Fill in ALL placeholder brackets [like this] with real content derived from \
               the conversation.
            6. Requirements → "The system shall…" statements (one behaviour each).
            7. Acceptance criteria → strict Given / When / Then format.
            8. Every command → full, copy-paste-ready shell command.
            9. Preserve the exact section headings and table structure of the base template.

            TEMPLATE TYPE: \(templateType.rawValue)

            BASE TEMPLATE TO FILL IN:
            \(templateText)
            """
        }
    }

    private func buildSystemMessages() -> [OllamaMessage] {
        var msgs: [OllamaMessage] = []
        if !agentContextText.isEmpty {
            msgs.append(OllamaMessage(role: "system", content: agentContextText))
        }
        msgs.append(OllamaMessage(role: "system", content: assistantSystemPrompt))
        return msgs
    }

    private func buildMessages(history: [ChatMessage]) -> [OllamaMessage] {
        var msgs = buildSystemMessages()
        for msg in history where msg.role == .user || msg.role == .assistant {
            let role = msg.role == .user ? "user" : "assistant"
            msgs.append(OllamaMessage(role: role, content: msg.text))
        }
        return msgs
    }

    // MARK: - View

    var body: some View {
        VStack(spacing: 0) {
            headerBar
            Divider()
            chatArea
            if showBanner { specBanner }
            Divider()
            inputArea
        }
        .frame(minWidth: 820, minHeight: 620)
        .onAppear {
            startConversation()
            // Delay slightly so the sheet animation completes before grabbing focus
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
                inputFocused = true
            }
        }
        .onDisappear {
            streamTask?.cancel()
            if voice.isRecording { voice.stopRecording() }
        }
    }

    // MARK: - Sub-views

    private var headerBar: some View {
        HStack {
            Text("💬 SpecBuilder Assistant · \(templateType.rawValue) · \(model)")
                .font(.headline)
                .foregroundStyle(.white)
            Spacer()
            Text(statusText)
                .font(.caption)
                .foregroundStyle(.white.opacity(0.8))
            if isStreaming { ProgressView().scaleEffect(0.6).tint(.white) }
            Button {
                streamTask?.cancel()
                if voice.isRecording { voice.stopRecording() }
                dismiss()
            } label: {
                Image(systemName: "xmark.circle.fill")
                    .foregroundStyle(.white.opacity(0.85))
                    .font(.system(size: 18))
            }
            .buttonStyle(.plain)
            .padding(.leading, 8)
            .keyboardShortcut(.escape, modifiers: [])
            .help("Close assistant")
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 10)
        .background(Color(hex: "#1a7f5a"))
    }

    private var chatArea: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 4) {
                    ForEach(messages) { msg in
                        ChatBubble(message: msg)
                            .id(msg.id)
                    }
                }
                .padding(12)
            }
            .background(Color(nsColor: .textBackgroundColor))
            .onChange(of: messages.count) { _ in
                if let last = messages.last {
                    withAnimation { proxy.scrollTo(last.id, anchor: .bottom) }
                }
            }
            .onChange(of: messages.last?.text) { _ in
                if let last = messages.last {
                    proxy.scrollTo(last.id, anchor: .bottom)
                }
            }
        }
    }

    private var specBanner: some View {
        HStack {
            Image(systemName: "checkmark.circle.fill").foregroundStyle(.green)
            Text("Spec is ready!").fontWeight(.bold)
            Spacer()
            Button("📋  Load into Editor") {
                onTransfer(proposedSpec)
                dismiss()
            }
            .buttonStyle(.borderedProminent)
            .tint(Color(hex: "#1a7f5a"))
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color(hex: "#d6f5d6"))
    }

    private var inputArea: some View {
        HStack(alignment: .bottom, spacing: 8) {
            TextEditor(text: $inputText)
                .focused($inputFocused)
                .frame(minHeight: 60, maxHeight: 80)
                .font(.system(size: 13))
                .overlay(
                    RoundedRectangle(cornerRadius: 6)
                        .stroke(Color.secondary.opacity(0.3))
                )

            VStack(spacing: 6) {
                Button("Send ↵") { sendMessage() }
                    .buttonStyle(.borderedProminent)
                    .tint(.blue)
                    .disabled(inputText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || isStreaming)
                    .frame(width: 140)

                Button(voice.isRecording ? "🔴  Stop" : "🎤  Voice") {
                    toggleVoice()
                }
                .buttonStyle(.bordered)
                .tint(voice.isRecording ? .red : Color(hex: "#6c3483"))
                .frame(width: 140)
                .disabled(isStreaming && !voice.isRecording)

                Button("📋  Transfer") {
                    let content = bestSpecContent()
                    guard !content.isEmpty else { return }
                    onTransfer(content)
                    appendMeta("✅ Transferred to editor — you can keep refining here.")
                }
                .buttonStyle(.bordered)
                .tint(Color(hex: "#1a7f5a"))
                .frame(width: 140)
                .disabled(messages.filter { $0.role == .assistant }.isEmpty)
            }
        }
        .padding(12)
        .background(Color(nsColor: .windowBackgroundColor))
    }

    // MARK: - Conversation

    private func startConversation() {
        statusText = "connecting to Ollama…"
        appendStreamingAssistant()
        let msgs = buildSystemMessages()
        fireWorker(messages: msgs)
    }

    private func sendMessage() {
        let text = inputText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty, !isStreaming else { return }
        inputText = ""
        messages.append(ChatMessage(role: .user, text: text))
        appendStreamingAssistant()
        fireWorker(messages: buildMessages(history: messages.dropLast()))
    }

    private func fireWorker(messages: [OllamaMessage]) {
        isStreaming = true
        statusText  = "assistant is thinking…"
        streamTask  = Task {
            do {
                let full = try await OllamaService.streamChat(
                    messages: messages,
                    model: model
                ) { token in
                    Task { @MainActor in
                        statusText = "receiving…"
                        appendToken(token)
                    }
                }
                await MainActor.run { onResponseDone(full) }
            } catch is CancellationError {
                await MainActor.run { isStreaming = false }
            } catch {
                await MainActor.run {
                    appendMeta("⚠ Error: \(error.localizedDescription)")
                    statusText  = "error — check Ollama is running"
                    isStreaming = false
                }
            }
        }
    }

    private func onResponseDone(_ full: String) {
        isStreaming = false
        // Finalise the last assistant bubble with the full text (strips <SPEC> tags from display)
        if let idx = messages.indices.last, messages[idx].role == .assistant {
            var visible = full
            visible = visible.replacingOccurrences(of: specOpen,  with: "")
            visible = visible.replacingOccurrences(of: specClose, with: "")
            messages[idx].text = visible.trimmingCharacters(in: .whitespacesAndNewlines)
        }

        // Extract <SPEC> block
        if full.contains(specOpen), full.contains(specClose),
           let start = full.range(of: specOpen),
           let end   = full.range(of: specClose) {
            var spec = String(full[start.upperBound..<end.lowerBound])
                .trimmingCharacters(in: .whitespacesAndNewlines)
            // Strip code fence if model wrapped it
            if spec.hasPrefix("```") {
                let lines = spec.components(separatedBy: "\n")
                spec = lines.dropFirst().dropLast(lines.last?.trimmingCharacters(in: .whitespaces) == "```" ? 1 : 0).joined(separator: "\n")
            }
            proposedSpec = spec
            showBanner   = true
            appendMeta("── Spec ready · use Transfer or the banner button above ──")
            statusText = "spec ready ✓"
        } else {
            statusText = "waiting for you…"
            // Return focus to input so user can type immediately
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
                inputFocused = true
            }
        }
    }

    // MARK: - Chat helpers

    private func appendStreamingAssistant() {
        messages.append(ChatMessage(role: .assistant, text: ""))
    }

    private func appendToken(_ token: String) {
        guard let idx = messages.indices.last, messages[idx].role == .assistant else { return }
        var visible = token
        visible = visible.replacingOccurrences(of: specOpen,  with: "")
        visible = visible.replacingOccurrences(of: specClose, with: "")
        messages[idx].text += visible
    }

    private func appendMeta(_ text: String) {
        messages.append(ChatMessage(role: .meta, text: text))
    }

    private func bestSpecContent() -> String {
        if !proposedSpec.isEmpty { return proposedSpec }
        return messages.last(where: { $0.role == .assistant })?.text ?? ""
    }

    // MARK: - Voice

    private func toggleVoice() {
        if voice.isRecording {
            voice.stopRecording()
        } else {
            Task {
                await voice.startRecording { partial in
                    inputText = partial
                }
            }
        }
    }
}

// MARK: - Chat bubble

struct ChatBubble: View {
    let message: ChatMessage

    var body: some View {
        switch message.role {
        case .user:
            VStack(alignment: .leading, spacing: 2) {
                Text("You ▸").font(.caption).fontWeight(.bold).foregroundStyle(Color(hex: "#0066cc"))
                Text(message.text).foregroundStyle(Color(hex: "#003380"))
            }
            .padding(.vertical, 4)

        case .assistant:
            VStack(alignment: .leading, spacing: 2) {
                Text("Assistant ▸").font(.caption).fontWeight(.bold).foregroundStyle(Color(hex: "#1a7f5a"))
                Text(message.text).foregroundStyle(Color(nsColor: .labelColor))
            }
            .padding(.vertical, 4)

        case .meta:
            Text(message.text)
                .font(.caption)
                .italic()
                .foregroundStyle(.secondary)
                .padding(.vertical, 2)
        }
    }
}

// MARK: - Hex colour convenience

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var int: UInt64 = 0
        Scanner(string: hex).scanHexInt64(&int)
        let r = Double((int >> 16) & 0xFF) / 255
        let g = Double((int >>  8) & 0xFF) / 255
        let b = Double( int        & 0xFF) / 255
        self.init(red: r, green: g, blue: b)
    }
}
