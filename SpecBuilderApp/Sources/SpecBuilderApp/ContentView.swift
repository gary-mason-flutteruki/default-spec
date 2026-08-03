import SwiftUI
import AppKit
import UniformTypeIdentifiers

/// Main application window.
@MainActor
struct ContentView: View {

    // MARK: - State

    @State private var documentText   = ""
    @State private var isModified     = false
    @State private var currentFile    : URL?
    @State private var outputPath     = ""
    @State private var templateType   : TemplateType = .application
    @State private var availableModels: [String] = [defaultModel]
    @State private var selectedModel  = defaultModel
    @State private var ollamaAvailable = true
    @State private var showAssistant  = false
    @State private var showImprove    = false
    @State private var showDiffBanner = false
    @State private var statusText     = "Ready"
    @State private var pendingSwitch  : TemplateType?
    
    // Document upload
    @State private var uploadedDocumentContent = ""
    @State private var uploadedDocumentName = ""
    @State private var showDocumentPicker = false

    // Confirmation dialogs
    @State private var showDiscardAlert   = false
    @State private var showCloseAlert     = false
    @State private var discardAction      : (() -> Void)?

    // NSTextView reference for formatting toolbar actions
    @State private var textViewRef: NSTextView?

    // MARK: - Body

    var body: some View {
        VStack(spacing: 0) {
            controlArea
            Divider()
            formattingToolbar
            editorArea
            statusBar
        }
        .frame(minWidth: 960, minHeight: 720)
        .onAppear { onLaunch() }
        .sheet(isPresented: $showAssistant) { assistantSheet }
        .sheet(isPresented: $showImprove)   { improveSheet }
        .fileImporter(
            isPresented: $showDocumentPicker,
            allowedContentTypes: [.plainText, .text, .pdf],
            onCompletion: handleDocumentUpload
        )
        .alert("Unsaved Changes", isPresented: $showDiscardAlert) {
            Button("Discard", role: .destructive) { discardAction?() }
            Button("Cancel",  role: .cancel) {}
        } message: {
            Text("You have unsaved changes. Discard them?")
        }
    }

    // MARK: - Control area

    private var controlArea: some View {
        VStack(spacing: 6) {
            // Template toggle row
            HStack(spacing: 8) {
                Text("Template:").foregroundStyle(.secondary)
                ForEach(TemplateType.allCases) { type in
                    let label = type == .application ? "📄  Application" : type == .skill ? "🔧  Skill" : "📋  Policy"
                    Button(label) {
                        switchTemplate(to: type)
                    }
                    .buttonStyle(ToggleButtonStyle(isActive: templateType == type))
                }
                Spacer()
                
                // Document upload button
                Button("📤  Upload Document") {
                    showDocumentPicker = true
                }
                .frame(width: 160)
            }

            // Output path row
            HStack(spacing: 6) {
                Text("Output file:").foregroundStyle(.secondary)
                TextField("e.g. ~/projects/my-project/my-project.spec.md",
                          text: $outputPath)
                Button("Browse…") { browseOutput() }
                    .frame(width: 80)
            }

            // Action buttons row
            HStack(spacing: 6) {
                Button("📄  New from Template") { loadTemplate(confirm: true) }
                Button("📂  Load")              { loadFile() }
                if showDiffBanner {
                    Button("🧹  Clear highlights") {
                        if let tv = textViewRef {
                            MarkdownEditorView.clearDiffHighlights(in: tv)
                        }
                        showDiffBanner = false
                    }
                }
                Spacer()
                if ollamaAvailable {
                    Text("Model:").foregroundStyle(.secondary)
                    Picker("", selection: $selectedModel) {
                        ForEach(availableModels, id: \.self) { Text($0) }
                    }
                    .frame(width: 160)
                    .labelsHidden()

                    Button("💬  Assist")  { showAssistant = true }
                        .buttonStyle(.borderedProminent)
                        .tint(.blue)

                    Button("✨  Improve") { showImprove = true }
                        .buttonStyle(.borderedProminent)
                        .tint(Color(hex: "#5b4fcf"))
                } else {
                    Label("Ollama offline — AI features unavailable", systemImage: "exclamationmark.triangle.fill")
                        .foregroundStyle(.orange)
                        .font(.caption)
                }

                Button("💾  Save") { saveFile() }
                    .keyboardShortcut("s", modifiers: .command)
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
    }

    // MARK: - Formatting toolbar

    private var formattingToolbar: some View {
        HStack(spacing: 2) {
            ForEach(["H1", "H2", "H3"], id: \.self) { h in
                Button(h) {
                    guard let tv = textViewRef else { return }
                    MarkdownEditorView.applyHeading(Int(h.dropFirst())!, to: tv)
                }
                .frame(width: 34)
            }
            Divider().frame(height: 18)
            Button("𝐁") { if let tv = textViewRef { MarkdownEditorView.applyBold(to: tv) } }
                .frame(width: 30).keyboardShortcut("b", modifiers: .command)
            Button("𝐼") { if let tv = textViewRef { MarkdownEditorView.applyItalic(to: tv) } }
                .frame(width: 30).keyboardShortcut("i", modifiers: .command)
            Button("𝙼") { if let tv = textViewRef { MarkdownEditorView.applyCode(to: tv) } }
                .frame(width: 30)
            Divider().frame(height: 18)
            Button("≡")  { if let tv = textViewRef { MarkdownEditorView.insertBulletList(to: tv) } }.frame(width: 30)
            Button("1.") { if let tv = textViewRef { MarkdownEditorView.insertNumberedList(to: tv) } }.frame(width: 34)
            Divider().frame(height: 18)
            Button("—")  { if let tv = textViewRef { MarkdownEditorView.insertHRule(to: tv) } }.frame(width: 30)
            Button("☐")  { if let tv = textViewRef { MarkdownEditorView.insertCheckbox(to: tv) } }.frame(width: 30)
            Spacer()
        }
        .buttonStyle(.borderless)
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(Color(nsColor: .controlBackgroundColor))
    }

    // MARK: - Editor

    private var editorArea: some View {
        MarkdownEditorView(text: $documentText, isModified: $isModified)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .onAppear {
                // Capture the NSTextView ref after the view is added to the hierarchy
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
                    textViewRef = findTextView()
                }
            }
    }

    // MARK: - Status bar

    private var statusBar: some View {
        HStack {
            Text(statusText).font(.caption).foregroundStyle(.secondary)
            Spacer()
            if isModified {
                Text("● Unsaved changes").font(.caption).foregroundStyle(.orange)
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 4)
        .background(Color(nsColor: .windowBackgroundColor))
    }

    // MARK: - Sheets

    private var assistantSheet: some View {
        let tplURL  = resolveTemplatePath(templateType.filename)
        let tplText = (try? String(contentsOf: tplURL, encoding: .utf8)) ?? ""
        return AssistantView(
            templateText: tplText,
            templateType: templateType,
            model: selectedModel,
            onTransfer: { spec in
                guardDiscard {
                    documentText  = spec
                    currentFile   = nil
                    outputPath    = ""
                    isModified    = true
                    updateTitle()
                    statusText    = "✅ Spec loaded from Assistant — review, edit, then save."
                }
            },
            documentContent: uploadedDocumentContent
        )
    }

    private var improveSheet: some View {
        ImproveView(
            model: selectedModel,
            originalText: documentText
        ) { improved in
            let oldLines = documentText.components(separatedBy: "\n")
            documentText = improved
            isModified   = true
            updateTitle()
            showDiffBanner = true
            statusText     = "✅ Spec improved — changed lines highlighted. Save when ready."
            // Apply diff highlights after a tick (editor needs to re-render first)
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) {
                applyDiffHighlights(oldLines: oldLines, newText: improved)
            }
        }
    }

    // MARK: - Launch

    private func onLaunch() {
        Task {
            ollamaAvailable = await OllamaService.isReachable()
            if ollamaAvailable {
                availableModels = await OllamaService.fetchModels()
                if availableModels.contains(defaultModel) {
                    selectedModel = defaultModel
                } else {
                    selectedModel = availableModels.first ?? defaultModel
                }
            }
        }
        loadTemplate(confirm: false)
    }

    // MARK: - Template

    private func switchTemplate(to type: TemplateType) {
        guard type != templateType else { return }
        if isModified {
            discardAction = {
                templateType = type
                loadTemplate(confirm: false)
            }
            showDiscardAlert = true
        } else {
            templateType = type
            loadTemplate(confirm: false)
        }
    }

    private func loadTemplate(confirm: Bool) {
        if confirm && isModified {
            discardAction = { doLoadTemplate() }
            showDiscardAlert = true
        } else {
            doLoadTemplate()
        }
    }

    private func doLoadTemplate() {
        let url = resolveTemplatePath(templateType.filename)
        if let text = try? String(contentsOf: url, encoding: .utf8) {
            documentText = text
            currentFile  = nil
            outputPath   = ""
            isModified   = false
            updateTitle()
            statusText   = "Loaded \(templateType.rawValue) template"
        } else {
            documentText = ""
            statusText   = "⚠️ Template not found — blank document"
        }
    }

    // MARK: - File operations

    private func loadFile() {
        if isModified {
            discardAction = { doLoadFile() }
            showDiscardAlert = true
        } else {
            doLoadFile()
        }
    }

    private func doLoadFile() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.init(filenameExtension: "md")!, .init(filenameExtension: "markdown")!]
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories    = false
        guard panel.runModal() == .OK, let url = panel.url else { return }
        do {
            documentText = try String(contentsOf: url, encoding: .utf8)
            currentFile  = url
            outputPath   = url.path
            isModified   = false
            updateTitle()
            statusText   = "Opened: \(url.lastPathComponent)"
        } catch {
            statusText = "⚠️ Could not open file: \(error.localizedDescription)"
        }
    }

    private func browseOutput() {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.init(filenameExtension: "md")!]
        panel.nameFieldStringValue = currentFile?.lastPathComponent ?? "spec.md"
        if panel.runModal() == .OK, let url = panel.url {
            outputPath = url.path
        }
    }

    private func saveFile() {
        let path = outputPath.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !path.isEmpty else {
            statusText = "⚠️ No output path set — use Browse… to choose a location."
            return
        }
        let url = URL(fileURLWithPath: (path as NSString).expandingTildeInPath)
        do {
            try FileManager.default.createDirectory(
                at: url.deletingLastPathComponent(),
                withIntermediateDirectories: true
            )
            try documentText.write(to: url, atomically: true, encoding: .utf8)
            currentFile = url
            isModified  = false
            updateTitle()
            statusText  = "Saved → \(url.lastPathComponent)"
        } catch {
            statusText = "⚠️ Save failed: \(error.localizedDescription)"
        }
    }

    // MARK: - Diff highlights

    private func applyDiffHighlights(oldLines: [String], newText: String) {
        guard let tv = textViewRef else { return }
        let newLines = newText.components(separatedBy: "\n")
        // Simple LCS diff to identify added/changed line indices
        var added   = IndexSet()
        var changed = IndexSet()

        let diff = newLines.difference(from: oldLines)
        var insertions = Set<Int>()
        var removals   = Set<Int>()
        for change in diff {
            switch change {
            case .insert(let offset, _, _): insertions.insert(offset)
            case .remove(let offset, _, _): removals.insert(offset)
            }
        }
        // Treat an insert adjacent to a removal as a change (replace)
        for i in insertions {
            if removals.contains(i) || (i > 0 && removals.contains(i - 1)) {
                changed.insert(i)
            } else {
                added.insert(i)
            }
        }
        MarkdownEditorView.applyDiffHighlights(added: added, changed: changed, to: tv)
    }

    // MARK: - Helpers

    private func guardDiscard(_ action: @escaping () -> Void) {
        if isModified {
            discardAction    = action
            showDiscardAlert = true
        } else {
            action()
        }
    }

    private func handleDocumentUpload(result: Result<URL, Error>) {
        switch result {
        case .success(let url):
            guard url.startAccessingSecurityScopedResource() else {
                statusText = "❌ Cannot access file"
                return
            }
            defer { url.stopAccessingSecurityScopedResource() }
            
            if let content = extractTextFromDocument(url: url) {
                uploadedDocumentName = url.deletingPathExtension().lastPathComponent
                uploadedDocumentContent = content
                let sizeKB = Double(content.count) / 1024.0
                statusText = "✅ Document loaded: \(uploadedDocumentName) (\(String(format: "%.1f", sizeKB)) KB)"
            } else {
                statusText = "❌ Failed to read document (MD/TXT only)"
            }
            
        case .failure(let error):
            statusText = "❌ Error: \(error.localizedDescription)"
        }
    }

    private func updateTitle() {
        let name = currentFile?.lastPathComponent ?? "New Spec"
        let dot  = isModified ? " •" : ""
        NSApp.mainWindow?.title = "SpecBuilder — \(name)\(dot)"
    }

    private func findTextView() -> NSTextView? {
        func search(_ view: NSView) -> NSTextView? {
            if let tv = view as? NSTextView { return tv }
            for sub in view.subviews { if let found = search(sub) { return found } }
            return nil
        }
        return NSApp.mainWindow.flatMap { search($0.contentView ?? NSView()) }
    }
}

// MARK: - Toggle button style

struct ToggleButtonStyle: ButtonStyle {
    let isActive: Bool
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .padding(.horizontal, 10)
            .padding(.vertical, 4)
            .background(isActive ? Color(hex: "#1a7f5a") : Color(nsColor: .controlBackgroundColor))
            .foregroundStyle(isActive ? .white : .primary)
            .cornerRadius(4)
            .fontWeight(isActive ? .bold : .regular)
    }
}
